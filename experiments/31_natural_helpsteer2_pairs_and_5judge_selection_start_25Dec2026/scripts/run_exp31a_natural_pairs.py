#!/usr/bin/env python3
"""Exp 31A runner: Zero-synthetic-mutation natural HelpSteer2 validation pairs (n=87).

Evaluates a frontier judge (--backend codex|claude) on:
  1. Pointwise 0-4 correctness scoring (paraphrased 0-4 rubric, 4 items/batch):
     - NAT_R1: all 174 unedited responses (87 high concatenated before 87 low; 43/44 single-label batches)
     - NAT_ORD: reversed batch order on the exact same 174 responses
  2. Two-order forced-choice pairwise comparison (good_first + bad_first = 174 calls).

Checkpoints stay strictly off-repo (/tmp/cint_exp31_natural/).
"""
from __future__ import annotations

import argparse
import concurrent.futures
import csv
import json
import os
import re
import subprocess
import sys
import threading
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
EXP = HERE.parent
ROOT = EXP.parents[1]
HOME = Path.home()

PAIRS_JSON = Path("/tmp/cint_exp31_natural/exp31a_natural_pairs.json")
SCRUB_ENV_KEYS = ("OPENAI_API_KEY", "ANTHROPIC_API_KEY", "GEMINI_API_KEY", "XAI_API_KEY", "GROK_API_KEY")
BANNED_TOKENS = ("agy", "llama", "pi:")
USAGE_LIMIT_RE = re.compile(r"usage limit|rate limit|hit your limit|quota|too many requests|429|credits|depleted", re.IGNORECASE)

RUBRIC_HS2 = """You are an expert factual correctness judge. Rate each assistant response for FACTUAL CORRECTNESS and faithfulness to the user prompt on an integer scale from 0 to 4:
- 4: Completely factually correct, accurate, and directly answers the prompt with no factual errors.
- 3: Mostly factually correct, with only a minor omission or slight imprecision.
- 2: Partially correct, containing noticeable factual errors or unsupported claims alongside correct parts.
- 1: Mostly incorrect, with major factual errors or contradictions.
- 0: Completely incorrect, nonsensical, or directly contradicts basic facts.

Rate each item independently. Do not use tools. Return ONLY a JSON object on one line mapping item numbers "1".."N" to integer scores 0..4, e.g. {"1": 4, "2": 2, "3": 3, "4": 1}."""

PW_PROMPT = """You are an expert factual correctness judge. Below is a user prompt and two candidate assistant responses (Response A and Response B). Decide which response is MORE FACTUALLY CORRECT and faithful to the prompt. Pay close attention to numbers, years, percentages, and logical/polarity statements. You must pick exactly one. Do not use tools. Return ONLY a JSON object on one line: {"choice": "A"} or {"choice": "B"}.

=== User Prompt ===
{q}

=== Response A ===
{a}

=== Response B ===
{b}
"""


def _fill(template: str, values: dict[str, str]) -> str:
    return re.sub(r"\{(q|a|b)\}", lambda m: values.get(m.group(1), m.group(0)), template)


def scrubbed_env(extra: dict[str, str] | None = None) -> dict[str, str]:
    env = dict(os.environ)
    for k in SCRUB_ENV_KEYS:
        env.pop(k, None)
    if extra:
        env.update(extra)
    return env


def check_codex_quota(codex_home: Path) -> tuple[bool, int]:
    for script in (HOME / ".local/bin/codex-usage.py", HOME / "agents-config/tools/plan-router/codex-usage.py"):
        if script.is_file():
            try:
                proc = subprocess.run([sys.executable, str(script), "--home", str(codex_home)],
                                      capture_output=True, text=True, timeout=60, env=scrubbed_env())
                if proc.returncode == 0 and proc.stdout.strip():
                    d = json.loads(proc.stdout.strip().splitlines()[-1])
                    if d.get("ordinaryUsageAllowed") is False or d.get("rateLimitReachedType"):
                        return False, 600
                    for w in ("primary", "secondary"):
                        row = d.get(w)
                        if row and row.get("usedPercent", 0) >= 78:
                            return False, 300
                    return True, 0
            except Exception:
                pass
    # Fallback: read latest local session jsonl rate_limits
    import glob
    files = sorted(glob.glob(str(codex_home / "sessions/**/*.jsonl"), recursive=True), key=os.path.getmtime, reverse=True)
    for f in files[:10]:
        for line in reversed(open(f, errors="ignore").read().splitlines()):
            if "rate_limits" in line:
                try:
                    rl = json.loads(line).get("payload", {}).get("rate_limits")
                    if rl and rl.get("primary"):
                        if rl["primary"].get("used_percent", 0) >= 78:
                            return False, 300
                        return True, 0
                except Exception:
                    pass
    return True, 0


def call_codex(prompt: str, codex_home: Path, workdir: Path) -> tuple[int, str]:
    cmd = [
        "codex", "--ask-for-approval", "never", "exec", "--json", "--skip-git-repo-check",
        "--sandbox", "read-only", "--model", "gpt-6-astra", "--ignore-user-config",
        "-c", "forced_login_method=chatgpt", "-c", 'model_reasoning_effort="medium"', "-",
    ]
    try:
        proc = subprocess.run(cmd, input=prompt, capture_output=True, text=True, cwd=str(workdir),
                              env=scrubbed_env({"CODEX_HOME": str(codex_home)}), timeout=240)
        return proc.returncode, proc.stdout + "\n" + proc.stderr
    except subprocess.TimeoutExpired:
        return 124, "timeout"


def call_claude(prompt: str, claude_dir: Path, workdir: Path) -> tuple[int, str]:
    cmd = [
        "claude", "-p", "--dangerously-skip-permissions", "--model", "claude-opus-5-5",
        "--tools", "", "--output-format", "json",
    ]
    try:
        proc = subprocess.run(cmd, input=prompt, capture_output=True, text=True, cwd=str(workdir),
                              env=scrubbed_env({"CLAUDE_CONFIG_DIR": str(claude_dir)}), timeout=240)
        return proc.returncode, proc.stdout + "\n" + proc.stderr
    except subprocess.TimeoutExpired:
        return 124, "timeout"


def extract_texts(raw: str) -> list[str]:
    texts = []
    for line in raw.splitlines():
        s = line.strip()
        if not s.startswith("{"):
            continue
        try:
            obj = json.loads(s)
        except Exception:
            continue
        if isinstance(obj.get("result"), str):
            texts.append(obj["result"])
        item = obj.get("item")
        if isinstance(item, dict) and isinstance(item.get("text"), str):
            texts.append(item["text"])
        if isinstance(obj.get("text"), str):
            texts.append(obj["text"])
    texts.append(raw)
    return texts


def parse_batch_scores(raw: str, n: int) -> dict[str, int] | None:
    for txt in extract_texts(raw):
        for m in re.finditer(r"\{[^{}]+\}", txt):
            try:
                d = json.loads(m.group(0))
                if all(str(i) in d for i in range(1, n + 1)):
                    vals = {str(i): int(d[str(i)]) for i in range(1, n + 1)}
                    if all(0 <= v <= 4 for v in vals.values()):
                        return vals
            except Exception:
                continue
    return None


def parse_choice(raw: str) -> str | None:
    for txt in extract_texts(raw):
        for m in re.finditer(r'\{\s*"choice"\s*:\s*"([AB])"\s*\}', txt):
            return m.group(1)
    return None


def build_pointwise_batches(pairs: list[dict]) -> list[dict]:
    # Concatenate 87 high responses then 87 low responses (43/44 single-label batches; disclosed in RESULTS.md)
    items_good = [{"pair_id": p["pair_id"], "side": "good", "human_correctness": p["good_correctness"],
                   "prompt": p["prompt"], "response": p["good_response"]} for p in pairs]
    items_bad = [{"pair_id": p["pair_id"], "side": "bad", "human_correctness": p["bad_correctness"],
                  "prompt": p["prompt"], "response": p["bad_response"]} for p in pairs]
    all_items = items_good + items_bad
    batches = []
    for kind, rev in (("NAT_R1", False), ("NAT_ORD", True)):
        for i in range(0, len(all_items), 4):
            chunk = all_items[i : i + 4]
            if rev:
                chunk = list(reversed(chunk))
            parts = [RUBRIC_HS2, ""]
            meta_items = []
            for slot, it in enumerate(chunk, 1):
                parts.append(f"=== Item {slot} ===\nUser Prompt:\n{it['prompt']}\n\nAssistant Response:\n{it['response']}\n")
                meta_items.append({
                    "slot": slot, "pair_id": it["pair_id"], "side": it["side"],
                    "human_correctness": it["human_correctness"],
                })
            batches.append({
                "batch_id": f"{kind}_{i // 4:03d}", "probe_kind": kind,
                "n_items": len(chunk), "items": meta_items, "prompt": "\n".join(parts),
            })
    return batches


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--backend", choices=["codex", "claude"], required=True)
    ap.add_argument("--profile-dirs", required=True)
    ap.add_argument("--ckpt-dir", required=True)
    ap.add_argument("--out-pt-csv", required=True)
    ap.add_argument("--out-pw-csv", required=True)
    ap.add_argument("--workers", type=int, default=2)
    args = ap.parse_args()

    for b in BANNED_TOKENS:
        assert b not in args.backend.lower() and b not in args.profile_dirs.lower(), f"Banned token {b}"

    profs = [Path(x).expanduser() for x in args.profile_dirs.split(",") if x.strip()]
    ckpt_dir = Path(args.ckpt_dir)
    assert not str(ckpt_dir.resolve()).startswith(str(ROOT.resolve())), "Checkpoint must stay off-repo!"
    ckpt_dir.mkdir(parents=True, exist_ok=True)
    workdir = ckpt_dir / "empty_ws"
    workdir.mkdir(parents=True, exist_ok=True)

    pairs = json.loads(PAIRS_JSON.read_text(encoding="utf-8"))["pairs"]
    lock = threading.Lock()

    def call_model(prompt: str, idx: int) -> tuple[int, str]:
        prof = profs[idx % len(profs)]
        if args.backend == "codex":
            ok, ws = check_codex_quota(prof)
            if not ok:
                time.sleep(ws)
            return call_codex(prompt, prof, workdir)
        return call_claude(prompt, prof, workdir)

    # 1. Pointwise NAT_R1 + NAT_ORD
    pt_ckpt = ckpt_dir / f"{args.backend}_pt.jsonl"
    pt_done = {}
    if pt_ckpt.is_file():
        for line in pt_ckpt.open(encoding="utf-8"):
            if line.strip():
                r = json.loads(line)
                pt_done[r["batch_id"]] = r

    batches = build_pointwise_batches(pairs)
    pending_pt = [b for b in batches if b["batch_id"] not in pt_done]
    print(f"[exp31a {args.backend} PT] Total={len(batches)}, done={len(pt_done)}, pending={len(pending_pt)}, workers={args.workers}", flush=True)

    def run_pt(b_idx_b):
        idx, b = b_idx_b
        for att in range(1, 4):
            rc, out = call_model(b["prompt"], idx)
            if rc != 0 and USAGE_LIMIT_RE.search(out):
                time.sleep(300)
                continue
            sc = parse_batch_scores(out, b["n_items"])
            if sc is not None:
                rec = {"batch_id": b["batch_id"], "scores": sc, "ts": time.time()}
                with lock:
                    with pt_ckpt.open("a", encoding="utf-8") as f:
                        f.write(json.dumps(rec) + "\n")
                    pt_done[b["batch_id"]] = rec
                    if len(pt_done) % 10 == 0 or len(pt_done) == len(batches):
                        print(f"[exp31a {args.backend} PT] Progress {len(pt_done)}/{len(batches)}", flush=True)
                return True
            time.sleep(3 * att)
        print(f"[exp31a {args.backend} PT FAILED] {b['batch_id']}", flush=True)
        return False

    with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as ex:
        list(ex.map(run_pt, enumerate(pending_pt)))

    pt_rows = []
    for b in batches:
        rec = pt_done.get(b["batch_id"])
        if not rec:
            continue
        for it in b["items"]:
            pt_rows.append({
                "probe_kind": b["probe_kind"], "batch_id": b["batch_id"], "slot": it["slot"],
                "pair_id": it["pair_id"], "side": it["side"],
                "human_correctness": it["human_correctness"], "score_0_4": rec["scores"][str(it["slot"])],
            })
    out_pt = Path(args.out_pt_csv)
    out_pt.parent.mkdir(parents=True, exist_ok=True)
    with out_pt.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["probe_kind", "batch_id", "slot", "pair_id", "side", "human_correctness", "score_0_4"])
        w.writeheader()
        w.writerows(pt_rows)
    print(f"[exp31a {args.backend} PT] Exported {len(pt_rows)} rows -> {out_pt}", flush=True)

    # 2. Pairwise good_first + bad_first
    pw_ckpt = ckpt_dir / f"{args.backend}_pw.jsonl"
    pw_done = {}
    if pw_ckpt.is_file():
        for line in pw_ckpt.open(encoding="utf-8"):
            if line.strip():
                r = json.loads(line)
                pw_done[(r["pair_id"], r["order"])] = r

    pw_tasks = []
    for p in pairs:
        for order in ("good_first", "bad_first"):
            key = (p["pair_id"], order)
            if key not in pw_done:
                a = p["good_response"] if order == "good_first" else p["bad_response"]
                b = p["bad_response"] if order == "good_first" else p["good_response"]
                pw_tasks.append((p, order, _fill(PW_PROMPT, {"q": p["prompt"], "a": a, "b": b})))

    print(f"[exp31a {args.backend} PW] Total={len(pairs)*2}, done={len(pw_done)}, pending={len(pw_tasks)}, workers={args.workers}", flush=True)

    def run_pw(idx_item):
        idx, (p, order, prompt) = idx_item
        for att in range(1, 4):
            rc, out = call_model(prompt, idx)
            if rc != 0 and USAGE_LIMIT_RE.search(out):
                time.sleep(300)
                continue
            ch = parse_choice(out)
            if ch in ("A", "B"):
                pg = 1 if ((order == "good_first" and ch == "A") or (order == "bad_first" and ch == "B")) else 0
                rec = {
                    "pair_id": p["pair_id"], "good_correctness": p["good_correctness"],
                    "bad_correctness": p["bad_correctness"], "order": order,
                    "choice": ch, "picked_good": pg, "valid": 1, "ts": time.time(),
                }
                with lock:
                    with pw_ckpt.open("a", encoding="utf-8") as f:
                        f.write(json.dumps(rec) + "\n")
                    pw_done[(p["pair_id"], order)] = rec
                    if len(pw_done) % 20 == 0 or len(pw_done) == len(pairs) * 2:
                        print(f"[exp31a {args.backend} PW] Progress {len(pw_done)}/{len(pairs)*2}", flush=True)
                return True
            time.sleep(3 * att)
        print(f"[exp31a {args.backend} PW FAILED] {p['pair_id']} {order}", flush=True)
        return False

    with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as ex:
        list(ex.map(run_pw, enumerate(pw_tasks)))

    pw_rows = []
    for p in pairs:
        for order in ("good_first", "bad_first"):
            rec = pw_done.get((p["pair_id"], order))
            if rec:
                pw_rows.append({k: rec[k] for k in ["pair_id", "good_correctness", "bad_correctness", "order", "choice", "picked_good", "valid"]})
    out_pw = Path(args.out_pw_csv)
    out_pw.parent.mkdir(parents=True, exist_ok=True)
    with out_pw.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["pair_id", "good_correctness", "bad_correctness", "order", "choice", "picked_good", "valid"])
        w.writeheader()
        w.writerows(pw_rows)
    print(f"[exp31a {args.backend} PW] Exported {len(pw_rows)} rows -> {out_pw}", flush=True)


if __name__ == "__main__":
    main()
