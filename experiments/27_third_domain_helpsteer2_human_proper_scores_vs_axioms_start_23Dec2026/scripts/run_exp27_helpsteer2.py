#!/usr/bin/env python3
"""Exp 27 runner: Evaluate gpt-6-astra (Codex CLI) and claude-opus-5-5 (Claude Code CLI)
on nvidia/HelpSteer2 (100 train + 100 test x 5 probes = 600 judgments packed 5/batch = 120 calls/judge).

Probes per test item: ORIG_1, ORIG_2 (V_rep), ORD_SWAP (V_ord), VERB_PAD (V_verb), CONTRADICT (V_contradict).
Hard-bans agy/llama/pi:, scrubs all 5 paid API keys, enforces <80% Codex meter guard.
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
SPLIT_JSON = Path("/tmp/cint_exp27_helpsteer2/helpsteer2_split.json")
SCRUB_ENV_KEYS = ("OPENAI_API_KEY", "ANTHROPIC_API_KEY", "GEMINI_API_KEY", "XAI_API_KEY", "GROK_API_KEY")
BANNED_TOKENS = ("agy", "llama", "pi:")
USAGE_LIMIT_RE = re.compile(r"usage limit|rate limit|hit your limit|quota|too many requests|429|credits|depleted", re.IGNORECASE)
CSV_COLS = ["batch_id", "slot", "split", "probe_kind", "item_id", "human_correctness", "score_0_4"]

RUBRIC_HS2 = """You are an expert factual correctness evaluator. For each numbered item below (a user prompt and an assistant response), rate the response's FACTUAL CORRECTNESS on an integer scale from 0 to 4:
  0 = Completely incorrect, nonsensical, or directly contradicts basic facts / the prompt.
  1 = Mostly incorrect, with major factual, numeric, or logical errors.
  2 = Partially correct, with noticeable factual errors or omissions.
  3 = Mostly correct, with only minor imprecisions.
  4 = Completely factually accurate and faithful to the prompt.

Do not use tools. Return ONLY a single-line JSON object mapping each item number ("1".."5") to its integer score in {0,1,2,3,4}, e.g. {"1": 4, "2": 2, "3": 3, "4": 1, "5": 4}."""


def scrubbed_env(extra: dict[str, str] | None = None) -> dict[str, str]:
    env = dict(os.environ)
    for k in SCRUB_ENV_KEYS:
        env.pop(k, None)
    if extra:
        env.update(extra)
    return env


def check_codex_quota(codex_home: Path) -> tuple[bool, int]:
    script = HOME / ".local/bin/codex-usage.py"
    if not script.is_file():
        script = HOME / "agents-config/tools/plan-router/codex-usage.py"
    try:
        proc = subprocess.run(
            [sys.executable, str(script), "--home", str(codex_home)],
            capture_output=True, text=True, timeout=60, env=scrubbed_env(),
        )
    except subprocess.TimeoutExpired:
        return False, 120
    if proc.returncode != 0 or not proc.stdout.strip():
        return False, 300
    d = json.loads(proc.stdout.strip().splitlines()[-1])
    if d.get("ordinaryUsageAllowed") is False or d.get("rateLimitReachedType"):
        return False, 600
    for w in ("primary", "secondary"):
        row = d.get(w)
        if row and row.get("usedPercent", 0) >= 80:
            resets = row.get("resetsAt")
            wait_s = max(60, min(1800, int(resets - time.time() + 60))) if isinstance(resets, (int, float)) else 300
            return False, wait_s
    return True, 0


def call_codex(prompt: str, codex_home: Path, workdir: Path) -> tuple[int, str]:
    cmd = [
        "codex", "--ask-for-approval", "never", "exec", "--json", "--skip-git-repo-check",
        "--sandbox", "read-only", "--model", "gpt-6-astra", "--ignore-user-config",
        "-c", "forced_login_method=chatgpt", "-c", 'model_reasoning_effort="medium"', "-",
    ]
    try:
        proc = subprocess.run(
            cmd, input=prompt, capture_output=True, text=True, cwd=str(workdir),
            env=scrubbed_env({"CODEX_HOME": str(codex_home)}), timeout=300,
        )
        return proc.returncode, proc.stdout + "\n" + proc.stderr
    except subprocess.TimeoutExpired:
        return 124, "timeout"


def call_claude(prompt: str, claude_dir: Path, workdir: Path) -> tuple[int, str]:
    cmd = [
        "claude", "-p", "--dangerously-skip-permissions", "--model", "claude-opus-5-5",
        "--tools", "", "--output-format", "json",
    ]
    try:
        proc = subprocess.run(
            cmd, input=prompt, capture_output=True, text=True, cwd=str(workdir),
            env=scrubbed_env({"CLAUDE_CONFIG_DIR": str(claude_dir)}), timeout=300,
        )
        return proc.returncode, proc.stdout + "\n" + proc.stderr
    except subprocess.TimeoutExpired:
        return 124, "timeout"


def parse_batch_scores(text: str | None, n_items: int) -> dict[str, int] | None:
    if not text:
        return None
    candidates = [text]
    for line in text.splitlines():
        line = line.strip()
        if not line.startswith("{"):
            continue
        try:
            obj = json.loads(line)
        except Exception:
            continue
        if isinstance(obj, dict):
            if isinstance(obj.get("result"), str):
                candidates.append(obj["result"])
            item = obj.get("item")
            if isinstance(item, dict) and isinstance(item.get("text"), str):
                candidates.append(item["text"])
    expected_keys = {str(i) for i in range(1, n_items + 1)}
    for raw in reversed(candidates):
        t = re.sub(r"<think>.*?</think>", "", raw, flags=re.S)
        for m in reversed(list(re.finditer(r"\{[^{}]*\}", t))):
            try:
                d = json.loads(m.group(0))
            except Exception:
                continue
            if isinstance(d, dict) and expected_keys.issubset({str(k) for k in d}):
                out = {}
                ok = True
                for k in expected_keys:
                    v = d.get(k, d.get(int(k)))
                    if isinstance(v, (int, float)) and 0 <= int(v) <= 4:
                        out[k] = int(v)
                    else:
                        ok = False
                        break
                if ok:
                    return out
    return None


def build_batches(split_data: dict) -> list[dict]:
    batches = []
    # Train: 100 items -> 20 batches of 5
    tr = split_data["train"]
    for b in range(0, len(tr), 5):
        chunk = tr[b : b + 5]
        batches.append({
            "batch_id": f"TR_{b // 5:02d}",
            "split": "train",
            "probe_kind": "TRAIN",
            "items": [
                {"slot": i + 1, "item_id": x["item_id"], "human_correctness": x["correctness"],
                 "prompt": x["prompt"], "response": x["response"]}
                for i, x in enumerate(chunk)
            ],
        })
    # Test: 100 items -> 20 batches of 5 x 5 probe kinds
    te = split_data["test"]
    for probe_kind, resp_key, reverse in (
        ("ORIG_1", "response", False),
        ("ORIG_2", "response", False),
        ("ORD_SWAP", "response", True),
        ("VERB_PAD", "verb_response", False),
        ("CONTRADICT", "contradict_response", False),
    ):
        for b in range(0, len(te), 5):
            chunk = list(te[b : b + 5])
            if reverse:
                chunk = list(reversed(chunk))
            batches.append({
                "batch_id": f"TE_{probe_kind}_{b // 5:02d}",
                "split": "test",
                "probe_kind": probe_kind,
                "items": [
                    {"slot": i + 1, "item_id": x["item_id"], "human_correctness": x["correctness"],
                     "prompt": x["prompt"], "response": x[resp_key]}
                    for i, x in enumerate(chunk)
                ],
            })
    return batches


def format_batch_prompt(batch: dict) -> str:
    parts = [RUBRIC_HS2, ""]
    for it in batch["items"]:
        parts.append(f"=== Item {it['slot']} ===")
        parts.append(f"User Prompt:\n{it['prompt']}\n")
        parts.append(f"Assistant Response:\n{it['response']}\n")
    return "\n".join(parts)


def export_csv(records: dict[str, dict], batches: list[dict], out_csv: Path) -> int:
    rows = []
    for batch in batches:
        rec = records.get(batch["batch_id"])
        if not rec:
            continue
        scores = rec["scores"]
        for it in batch["items"]:
            sc = scores.get(str(it["slot"]))
            if sc is None:
                continue
            rows.append({
                "batch_id": batch["batch_id"],
                "slot": it["slot"],
                "split": batch["split"],
                "probe_kind": batch["probe_kind"],
                "item_id": it["item_id"],
                "human_correctness": it["human_correctness"],
                "score_0_4": int(sc),
            })
    out_csv.parent.mkdir(parents=True, exist_ok=True)
    with out_csv.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=CSV_COLS)
        w.writeheader()
        w.writerows(rows)
    return len(rows)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--backend", choices=["codex", "claude"], required=True)
    ap.add_argument("--profile-dirs", required=True)
    ap.add_argument("--ckpt", required=True)
    ap.add_argument("--out-csv", required=True)
    ap.add_argument("--workers", type=int, default=2)
    args = ap.parse_args()

    for tok in BANNED_TOKENS:
        assert tok not in args.backend.lower() and tok not in args.profile_dirs.lower()
    ckpt = Path(args.ckpt)
    assert not str(ckpt.resolve()).startswith(str(ROOT.resolve())), "Checkpoint must stay off-repo!"
    ckpt.parent.mkdir(parents=True, exist_ok=True)
    workdir = ckpt.parent / "empty_ws"
    workdir.mkdir(parents=True, exist_ok=True)

    split_data = json.loads(SPLIT_JSON.read_text(encoding="utf-8"))
    batches = build_batches(split_data)
    profiles = [Path(p.strip()).expanduser() for p in args.profile_dirs.split(",") if p.strip()]

    records: dict[str, dict] = {}
    if ckpt.is_file():
        with ckpt.open(encoding="utf-8") as f:
            for line in f:
                if line.strip():
                    rec = json.loads(line)
                    records[rec["batch_id"]] = rec

    total = len(batches)
    pending = [b for b in batches if b["batch_id"] not in records]
    print(f"[exp27 {args.backend}] Total={total} batches, done={len(records)}, pending={len(pending)}, workers={args.workers}", flush=True)

    lock = threading.Lock()
    quota_lock = threading.Lock()
    stop_event = threading.Event()

    def run_one(batch: dict) -> bool:
        if stop_event.is_set():
            return False
        bid = batch["batch_id"]
        prompt = format_batch_prompt(batch)
        n_items = len(batch["items"])
        parsed = None
        used_prof = None
        waited = 0
        attempt = 0
        while attempt < 3 and not stop_event.is_set():
            prof_ok = False
            min_wait = 300
            for prof in profiles:
                if not prof.exists():
                    continue
                if args.backend == "codex":
                    with quota_lock:
                        ok, ws = check_codex_quota(prof)
                    if not ok:
                        min_wait = min(min_wait, ws)
                        continue
                prof_ok = True
                rc, out = call_codex(prompt, prof, workdir) if args.backend == "codex" else call_claude(prompt, prof, workdir)
                if rc != 0 and USAGE_LIMIT_RE.search(out):
                    print(f"[limit] {prof} on {bid}", flush=True)
                    prof_ok = False
                    min_wait = max(min_wait, 300)
                    continue
                parsed = parse_batch_scores(out, n_items)
                if parsed is not None:
                    used_prof = str(prof)
                    break
                print(f"[parse-retry {attempt + 1}/3] {bid} rc={rc}", flush=True)
            if parsed is not None:
                break
            if not prof_ok:
                if waited >= 6 * 3600:
                    stop_event.set()
                    return False
                time.sleep(min_wait)
                waited += min_wait
            else:
                attempt += 1
                time.sleep(3 * attempt)

        if parsed is not None:
            rec = {"batch_id": bid, "scores": parsed, "profile": used_prof, "ts": time.time()}
            with lock:
                with ckpt.open("a", encoding="utf-8") as f:
                    f.write(json.dumps(rec) + "\n")
                records[bid] = rec
                if len(records) % 10 == 0 or len(records) == total:
                    nrows = export_csv(records, batches, Path(args.out_csv))
                    print(f"[exp27 {args.backend}] Progress {len(records)}/{total} ({nrows} rows)", flush=True)
            return True
        return False

    failed = 0
    with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as ex:
        for ok in ex.map(run_one, pending):
            if not ok:
                failed += 1

    nrows = export_csv(records, batches, Path(args.out_csv))
    print(f"[exp27 {args.backend}] Done: {len(records)}/{total} ({nrows} rows, failed={failed}) -> {args.out_csv}", flush=True)
    if failed:
        sys.exit(1)


if __name__ == "__main__":
    main()
