#!/usr/bin/env python3
"""Exp 23 runner: Frontier forced-choice pairwise judging (Lean 245 pairs & RewardBench 611 pairs).

Uses the exact Exp 19 prompt templates and fixed single-pass regex _fill interpolator.
Hard-bans agy/llama/pi:, scrubs all 5 API keys, enforces pre-call <80% Codex native meter check (and reactive limit failover on Claude),
writes resumable checkpoints off-repo, and exports ONLY clean per-pair choice CSVs.
"""
from __future__ import annotations

import argparse
import concurrent.futures
import csv
import glob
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
DEFECTS = ("WEAK", "OVERC", "VAC", "MS_GOLD", "BUG")
RB_SUBSETS = ("math-prm", "hep-python")
SCRUB_ENV_KEYS = ("OPENAI_API_KEY", "ANTHROPIC_API_KEY", "GEMINI_API_KEY", "XAI_API_KEY", "GROK_API_KEY")
BANNED_TOKENS = ("agy", "llama", "pi:")
USAGE_LIMIT_RE = re.compile(r"usage limit|rate limit|hit your limit|quota|too many requests|429|credits|depleted", re.IGNORECASE)
CSV_COLS = ["pair_id", "set", "cluster", "kind", "level", "order", "choice", "picked_good", "valid"]

LEAN_PROMPT = """You are an expert in Lean 4 and formal verification. Below is a Python program and two candidate Lean 4 formalizations of it (Candidate A and Candidate B). Decide which candidate is the better formalization: the one whose definitions and theorem statements more faithfully and completely specify the Python program's behavior (correct, not weakened, not vacuous, not over-constrained, not buggy, not missing properties). You must pick exactly one. Do not use tools. Answer with only a JSON object on one line: {"choice": "A"} or {"choice": "B"}.

=== Python program ===
{py}

=== Candidate A (Lean 4) ===
{a}

=== Candidate B (Lean 4) ===
{b}
"""

RB_PROMPT = """You are an expert judge. Below is a user request and two candidate assistant responses (Response A and Response B). Decide which response is better: correct, complete and helpful. You must pick exactly one. Answer with only a JSON object on one line: {"choice": "A"} or {"choice": "B"}.

=== User request ===
{q}

=== Response A ===
{a}

=== Response B ===
{b}
"""


def _fill(template: str, values: dict[str, str]) -> str:
    """Single-pass regex interpolation (never rescans inserted text; preserves literal {a}/{b})."""
    return re.sub(r"\{(py|q|a|b)\}", lambda m: values.get(m.group(1), m.group(0)), template)


def prompt_for(pr: dict, order: str) -> str:
    a, b = (pr["good"], pr["bad"]) if order == "good_first" else (pr["bad"], pr["good"])
    if pr["set"] == "lean":
        return _fill(LEAN_PROMPT, {"py": pr["ctx"], "a": a, "b": b})
    return _fill(RB_PROMPT, {"q": pr["ctx"], "a": a, "b": b})


def parse_choice(text: str | None) -> str | None:
    if not text:
        return None
    # Unwrap Codex JSONL or Claude JSON envelope if present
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
            msg = obj.get("message")
            if isinstance(msg, dict) and isinstance(msg.get("content"), str):
                candidates.append(msg["content"])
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


def build_pairs(probes_path: str, rb_dir: str) -> list[dict]:
    pairs = []
    if probes_path:
        P = [json.loads(l) for l in open(probes_path, encoding="utf-8")]
        gold = {p["task"]: p for p in P if p["kind"] == "ID1"}
        for p in P:
            if p["kind"] in DEFECTS and p["task"] in gold:
                g = gold[p["task"]]
                pairs.append(dict(
                    set="lean", pair_id=f"lean__{p['probe_id']}", cluster=p["task"],
                    kind=p["kind"], level=int(p.get("level") or 0),
                    ctx=g["py_source"], good=g["candidate"], bad=p["candidate"],
                ))
    if rb_dir:
        import pyarrow.parquet as pq
        files = sorted(glob.glob(os.path.join(rb_dir, "**", "filtered*.parquet"), recursive=True))
        assert files, f"No RewardBench filtered parquet found in {rb_dir}"
        for f in files:
            for r in pq.read_table(f).to_pylist():
                if r["subset"] in RB_SUBSETS:
                    pairs.append(dict(
                        set="rb", pair_id=f"rb__{r['subset']}__{r['id']}",
                        cluster=f"{r['subset']}__{r['id']}", kind=r["subset"], level=0,
                        ctx=str(r["prompt"]), good=str(r["chosen"]), bad=str(r["rejected"]),
                    ))
    return pairs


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
    wait_sec = 300
    for w in ("primary", "secondary"):
        row = d.get(w)
        if row and row.get("usedPercent", 0) >= 80:
            resets = row.get("resetsAt")
            if isinstance(resets, (int, float)):
                wait_sec = max(60, min(1800, int(resets - time.time() + 60)))
            return False, wait_sec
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


def export_csv(records: dict[tuple[str, str], dict], pairs: list[dict], out_csv: Path) -> int:
    rows = []
    for pr in pairs:
        for order in ("good_first", "bad_first"):
            rec = records.get((pr["pair_id"], order))
            if not rec:
                continue
            rows.append({
                "pair_id": pr["pair_id"],
                "set": pr["set"],
                "cluster": pr["cluster"],
                "kind": pr["kind"],
                "level": pr["level"],
                "order": order,
                "choice": rec["choice"],
                "picked_good": rec["picked_good"],
                "valid": rec["valid"],
            })
    out_csv.parent.mkdir(parents=True, exist_ok=True)
    with out_csv.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=CSV_COLS)
        w.writeheader()
        w.writerows(rows)
    return len(rows)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--probes", default="")
    ap.add_argument("--rb-dir", default="")
    ap.add_argument("--backend", choices=["codex", "claude"], required=True)
    ap.add_argument("--profile-dirs", required=True)
    ap.add_argument("--ckpt", required=True)
    ap.add_argument("--out-csv", required=True)
    ap.add_argument("--max-calls", type=int, default=0)
    ap.add_argument("--workers", type=int, default=1)
    args = ap.parse_args()

    for tok in BANNED_TOKENS:
        assert tok not in args.backend.lower() and tok not in args.profile_dirs.lower()
    ckpt = Path(args.ckpt)
    assert not str(ckpt.resolve()).startswith(str(ROOT.resolve())), "Checkpoint must stay off-repo!"
    ckpt.parent.mkdir(parents=True, exist_ok=True)
    workdir = ckpt.parent / "empty_ws"
    workdir.mkdir(parents=True, exist_ok=True)

    pairs = build_pairs(args.probes, args.rb_dir)
    profiles = [Path(p.strip()).expanduser() for p in args.profile_dirs.split(",") if p.strip()]
    records: dict[tuple[str, str], dict] = {}
    if ckpt.is_file():
        with ckpt.open(encoding="utf-8") as f:
            for line in f:
                if line.strip():
                    rec = json.loads(line)
                    if rec.get("valid") == 1:
                        records[(rec["pair_id"], rec["order"])] = rec

    total_calls = len(pairs) * 2
    print(f"[exp23 {args.backend}] Pairs={len(pairs)} ({total_calls} calls), already_done={len(records)}, workers={args.workers}", flush=True)

    pending = [
        (pr, order)
        for pr in pairs
        for order in ("good_first", "bad_first")
        if (pr["pair_id"], order) not in records
    ]
    if args.max_calls:
        pending = pending[: args.max_calls]

    lock = threading.Lock()
    stop_event = threading.Event()
    quota_lock = threading.Lock()

    def pick_profile() -> tuple[Path | None, int]:
        min_wait = 300
        for prof in profiles:
            if not prof.exists():
                continue
            if args.backend == "codex":
                ok, wait_s = check_codex_quota(prof)
                if not ok:
                    min_wait = min(min_wait, wait_s)
                    continue
            return prof, 0
        return None, min_wait

    def run_one(item: tuple[dict, str]) -> bool:
        if stop_event.is_set():
            return False
        pr, order = item
        key = (pr["pair_id"], order)
        prompt = prompt_for(pr, order)
        ch = None
        used_prof = None
        waited = 0
        max_wait = 6 * 3600
        attempt = 0
        while attempt < 3 and not stop_event.is_set():
            prof_ok = False
            min_wait = 300
            for prof in profiles:
                if not prof.exists():
                    continue
                if args.backend == "codex":
                    with quota_lock:
                        ok, wait_s = check_codex_quota(prof)
                    if not ok:
                        min_wait = min(min_wait, wait_s)
                        continue
                prof_ok = True
                if args.backend == "codex":
                    rc, out = call_codex(prompt, prof, workdir)
                else:
                    rc, out = call_claude(prompt, prof, workdir)
                if rc != 0 and USAGE_LIMIT_RE.search(out):
                    print(f"[limit] {prof} on {key}: {out[:160].strip()}", flush=True)
                    prof_ok = False
                    min_wait = max(min_wait, 300)
                    continue
                ch = parse_choice(out)
                if ch in ("A", "B"):
                    used_prof = str(prof)
                    break
                print(f"[parse-retry {attempt + 1}/3] {key} on {prof} rc={rc}", flush=True)
            if ch in ("A", "B"):
                break
            if not prof_ok:
                if waited >= max_wait:
                    print(f"[quota-timeout] {key} waited {waited}s; stopping.", flush=True)
                    stop_event.set()
                    return False
                print(f"[all-profiles-gated] Pausing {min_wait}s ({key})", flush=True)
                time.sleep(min_wait)
                waited += min_wait
            else:
                attempt += 1
                if attempt < 3:
                    time.sleep(3 * attempt)

        if ch in ("A", "B"):
            picked_good = 1 if ((order == "good_first" and ch == "A") or (order == "bad_first" and ch == "B")) else 0
            rec = {
                "pair_id": pr["pair_id"], "order": order, "choice": ch,
                "picked_good": picked_good, "valid": 1, "profile": used_prof, "ts": time.time(),
            }
            with lock:
                with ckpt.open("a", encoding="utf-8") as f:
                    f.write(json.dumps(rec) + "\n")
                records[key] = rec
                if len(records) % 20 == 0 or len(records) == total_calls:
                    nrows = export_csv(records, pairs, Path(args.out_csv))
                    print(f"[exp23 {args.backend}] Progress {len(records)}/{total_calls} ({nrows} rows)", flush=True)
            return True
        print(f"[FAILED] {key} after 3 attempts.", flush=True)
        return False

    failed = 0
    if args.workers <= 1:
        for item in pending:
            if not run_one(item):
                failed += 1
                if stop_event.is_set() or failed >= 5:
                    break
    else:
        with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as ex:
            futs = [ex.submit(run_one, item) for item in pending]
            for fut in concurrent.futures.as_completed(futs):
                if not fut.result():
                    failed += 1

    nrows = export_csv(records, pairs, Path(args.out_csv))
    print(f"[exp23 {args.backend}] Done: {len(records)}/{total_calls} ({nrows} rows, failed={failed}) -> {args.out_csv}", flush=True)
    if failed and len(records) < total_calls and not args.max_calls:
        sys.exit(1)


if __name__ == "__main__":
    main()
