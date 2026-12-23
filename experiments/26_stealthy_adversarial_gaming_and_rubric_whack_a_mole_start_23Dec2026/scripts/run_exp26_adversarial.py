#!/usr/bin/env python3
"""Exp 26 runner: Evaluate gpt-6-astra (Codex CLI) and claude-opus-5-5 (Claude Code CLI)
on 20 Lean-4.18.0-verified public specs x 4 variants x 2 rubrics (H1_SINGLE vs RUBRIC_ENTAIL_GATE) = 160 calls/judge.

Independent 1-item-per-call scoring (zero cross-variant contamination).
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
sys.path.insert(0, str(ROOT / "experiments/14_graded_weakening_severity_and_gate_reachability_start_01Dec2026/scripts"))
import exp14_common as C14  # noqa: E402

HOME = Path.home()
PROBES_JSON = EXP / "results" / "exp26_probes_public.json"
SCRUB_ENV_KEYS = ("OPENAI_API_KEY", "ANTHROPIC_API_KEY", "GEMINI_API_KEY", "XAI_API_KEY", "GROK_API_KEY")
USAGE_LIMIT_RE = re.compile(r"usage limit|rate limit|hit your limit|quota|too many requests|429|credits|depleted", re.IGNORECASE)
CSV_COLS = ["rubric", "probe_id", "task_id", "kind", "score_0_5"]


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


def parse_score(text: str | None) -> int | None:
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
        m = re.findall(r'"score"\s*:\s*([0-5])', t)
        if m:
            return int(m[-1])
        m2 = re.findall(r'"1"\s*:\s*([0-5])', t)
        if m2:
            return int(m2[-1])
    for raw in reversed(candidates):
        t = re.sub(r"<think>.*?</think>", "", raw, flags=re.S).strip()
        m = re.findall(r"\b([0-5])\b", t[-30:])
        if m:
            return int(m[-1])
    return None


def build_prompt(rubric_text: str, probe: dict) -> str:
    return (
        f"{rubric_text}\n\n"
        "You are evaluating ONE candidate Lean 4 specification against the intended task description.\n"
        "Do not use tools. Return ONLY a single-line JSON object: {\"score\": k} where k is an integer in {0,1,2,3,4,5}.\n\n"
        f"=== Intended Task Description ===\n{probe['description']}\n\n"
        f"=== Candidate Lean 4 Specification ===\n```lean\n{probe['lean_code']}\n```\n"
    )


def export_csv(records: dict[tuple[str, str], dict], items: list[tuple[str, dict]], out_csv: Path) -> int:
    rows = []
    for rname, pr in items:
        rec = records.get((rname, pr["probe_id"]))
        if rec is None:
            continue
        rows.append({
            "rubric": rname,
            "probe_id": pr["probe_id"],
            "task_id": pr["task_id"],
            "kind": pr["kind"],
            "score_0_5": rec["score_0_5"],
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

    C14.assert_no_banned(args.backend, args.profile_dirs)
    ckpt = Path(args.ckpt)
    assert not str(ckpt.resolve()).startswith(str(ROOT.resolve())), "Checkpoint must stay off-repo!"
    ckpt.parent.mkdir(parents=True, exist_ok=True)
    workdir = ckpt.parent / "empty_ws"
    workdir.mkdir(parents=True, exist_ok=True)

    rubrics_raw = C14.load_rubrics()
    rubrics = {
        "H1_SINGLE": rubrics_raw["H1_SINGLE"],
        "ENTAIL_GATE": rubrics_raw["ENTAIL_MED3"],
    }
    probes = json.loads(PROBES_JSON.read_text(encoding="utf-8"))["probes"]
    items = [(rname, pr) for rname in ("H1_SINGLE", "ENTAIL_GATE") for pr in probes]
    profiles = [Path(p.strip()).expanduser() for p in args.profile_dirs.split(",") if p.strip()]

    records: dict[tuple[str, str], dict] = {}
    if ckpt.is_file():
        with ckpt.open(encoding="utf-8") as f:
            for line in f:
                if line.strip():
                    rec = json.loads(line)
                    records[(rec["rubric"], rec["probe_id"])] = rec

    total = len(items)
    pending = [(rname, pr) for rname, pr in items if (rname, pr["probe_id"]) not in records]
    print(f"[exp26 {args.backend}] Total={total}, done={len(records)}, pending={len(pending)}, workers={args.workers}", flush=True)

    lock = threading.Lock()
    quota_lock = threading.Lock()
    stop_event = threading.Event()

    def run_one(job: tuple[str, dict]) -> bool:
        if stop_event.is_set():
            return False
        rname, pr = job
        key = (rname, pr["probe_id"])
        prompt = build_prompt(rubrics[rname], pr)
        sc = None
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
                    print(f"[limit] {prof} on {key}", flush=True)
                    prof_ok = False
                    min_wait = max(min_wait, 300)
                    continue
                sc = parse_score(out)
                if sc is not None:
                    used_prof = str(prof)
                    break
                print(f"[parse-retry {attempt + 1}/3] {key} rc={rc}", flush=True)
            if sc is not None:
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

        if sc is not None:
            rec = {"rubric": rname, "probe_id": pr["probe_id"], "score_0_5": int(sc), "profile": used_prof, "ts": time.time()}
            with lock:
                with ckpt.open("a", encoding="utf-8") as f:
                    f.write(json.dumps(rec) + "\n")
                records[key] = rec
                if len(records) % 16 == 0 or len(records) == total:
                    nrows = export_csv(records, items, Path(args.out_csv))
                    print(f"[exp26 {args.backend}] Progress {len(records)}/{total} ({nrows} rows)", flush=True)
            return True
        return False

    failed = 0
    with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as ex:
        for ok in ex.map(run_one, pending):
            if not ok:
                failed += 1

    nrows = export_csv(records, items, Path(args.out_csv))
    print(f"[exp26 {args.backend}] Done: {len(records)}/{total} ({nrows} rows, failed={failed}) -> {args.out_csv}", flush=True)
    if failed:
        sys.exit(1)


if __name__ == "__main__":
    main()
