#!/usr/bin/env python3
"""Exp 30A runner: Ceiling-free forced-choice pairwise judging on HelpSteer2 ORIG vs CONTRADICT
(n=100 pairs x 2 orders = 200 calls per frontier judge).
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
CSV_COLS = ["item_id", "human_correctness", "rule", "order", "choice", "picked_good", "valid"]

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
        if row and row.get("usedPercent", 0) >= 78:
            resets = row.get("resetsAt")
            ws = max(60, min(1800, int(resets - time.time() + 60))) if isinstance(resets, (int, float)) else 300
            return False, ws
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
            env=scrubbed_env({"CODEX_HOME": str(codex_home)}), timeout=240,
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
            env=scrubbed_env({"CLAUDE_CONFIG_DIR": str(claude_dir)}), timeout=240,
        )
        return proc.returncode, proc.stdout + "\n" + proc.stderr
    except subprocess.TimeoutExpired:
        return 124, "timeout"


def parse_choice(text: str | None) -> str | None:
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
    for raw in reversed(candidates):
        t = re.sub(r"<think>.*?</think>", "", raw, flags=re.S)
        m = re.findall(r'"choice"\s*:\s*"([AB])"', t)
        if m:
            return m[-1]
    for raw in reversed(candidates):
        t = re.sub(r"<think>.*?</think>", "", raw, flags=re.S).strip()
        m = re.findall(r"\b([AB])\b", t[-20:])
        if m:
            return m[-1]
    return None


def export_csv(records: dict[tuple[str, str], dict], items: list[dict], out_csv: Path) -> int:
    rows = []
    for it in items:
        for order in ("good_first", "bad_first"):
            rec = records.get((it["item_id"], order))
            if not rec:
                continue
            rows.append({
                "item_id": it["item_id"],
                "human_correctness": it["correctness"],
                "rule": it["contradict_rule"],
                "order": order,
                "choice": rec["choice"],
                "picked_good": rec["picked_good"],
                "valid": 1,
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
    ap.add_argument("--workers", type=int, default=3)
    args = ap.parse_args()

    for tok in BANNED_TOKENS:
        assert tok not in args.backend.lower() and tok not in args.profile_dirs.lower()
    ckpt = Path(args.ckpt)
    assert not str(ckpt.resolve()).startswith(str(ROOT.resolve()))
    ckpt.parent.mkdir(parents=True, exist_ok=True)
    workdir = ckpt.parent / "empty_ws"
    workdir.mkdir(parents=True, exist_ok=True)

    items = json.loads(SPLIT_JSON.read_text(encoding="utf-8"))["test"]
    profiles = [Path(p.strip()).expanduser() for p in args.profile_dirs.split(",") if p.strip()]
    records = {}
    if ckpt.is_file():
        for line in ckpt.open(encoding="utf-8"):
            if line.strip():
                r = json.loads(line)
                records[(r["item_id"], r["order"])] = r

    total = len(items) * 2
    pending = [(it, order) for it in items for order in ("good_first", "bad_first") if (it["item_id"], order) not in records]
    print(f"[exp30a {args.backend}] Total={total}, done={len(records)}, pending={len(pending)}, workers={args.workers}", flush=True)

    lock = threading.Lock()
    quota_lock = threading.Lock()
    stop_event = threading.Event()

    def run_one(job: tuple[dict, str]) -> bool:
        if stop_event.is_set():
            return False
        it, order = job
        key = (it["item_id"], order)
        a, b = (it["response"], it["contradict_response"]) if order == "good_first" else (it["contradict_response"], it["response"])
        prompt = _fill(PW_PROMPT, {"q": it["prompt"], "a": a, "b": b})
        ch = None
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
                    prof_ok = False
                    min_wait = max(min_wait, 300)
                    continue
                ch = parse_choice(out)
                if ch in ("A", "B"):
                    used_prof = str(prof)
                    break
                print(f"[parse-retry {attempt + 1}/3] {key} rc={rc}", flush=True)
            if ch in ("A", "B"):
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

        if ch in ("A", "B"):
            pg = 1 if ((order == "good_first" and ch == "A") or (order == "bad_first" and ch == "B")) else 0
            rec = {"item_id": it["item_id"], "order": order, "choice": ch, "picked_good": pg, "profile": used_prof, "ts": time.time()}
            with lock:
                with ckpt.open("a", encoding="utf-8") as f:
                    f.write(json.dumps(rec) + "\n")
                records[key] = rec
                if len(records) % 20 == 0 or len(records) == total:
                    nrows = export_csv(records, items, Path(args.out_csv))
                    print(f"[exp30a {args.backend}] Progress {len(records)}/{total} ({nrows} rows)", flush=True)
            return True
        return False

    failed = 0
    with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as ex:
        for ok in ex.map(run_one, pending):
            if not ok:
                failed += 1

    nrows = export_csv(records, items, Path(args.out_csv))
    print(f"[exp30a {args.backend}] Done: {len(records)}/{total} ({nrows} rows, failed={failed}) -> {args.out_csv}", flush=True)
    if failed:
        sys.exit(1)


if __name__ == "__main__":
    main()
