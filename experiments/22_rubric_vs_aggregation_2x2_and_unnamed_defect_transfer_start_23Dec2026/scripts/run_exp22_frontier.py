#!/usr/bin/env python3
"""Exp 22 frontier judge runner (Codex CLI / Claude Code CLI, $0.00 extra spend).
Codex enforces pre-call <80% native meter check; Claude enforces reactive usage-limit failover across profiles.

Hard bans: agy, llama, pi:. Scrubs all 5 API keys from child environments.
Resumable JSONL checkpointing off-repo; exports ONLY clean 8-column score CSV to results/.
"""
from __future__ import annotations

import argparse
import csv
import fcntl
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
EXP = HERE.parent
ROOT = EXP.parents[1]
sys.path.insert(0, str(ROOT / "experiments/10_prospective_zero_exposure_multi_property_and_order_invariance/scripts"))
sys.path.insert(0, str(ROOT / "experiments/14_graded_weakening_severity_and_gate_reachability_start_01Dec2026/scripts"))
import exp14_common as C14  # noqa: E402
import run_prospective_judges as RPJ10  # noqa: E402

HOME = Path.home()
USAGE_LIMIT_RE = re.compile(r"usage limit|rate limit|hit your limit|quota|too many requests|429|credits|depleted", re.IGNORECASE)
CSV_COLS = ["batch_id", "slot", "probe_id", "kind", "task", "item", "level", "score_0_5"]


def scrubbed_env(extra: dict[str, str] | None = None) -> dict[str, str]:
    env = dict(os.environ)
    for k in C14.SCRUB_ENV_KEYS:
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
            env=scrubbed_env({"CODEX_HOME": str(codex_home)}), timeout=600,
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
            env=scrubbed_env({"CLAUDE_CONFIG_DIR": str(claude_dir)}), timeout=600,
        )
        return proc.returncode, proc.stdout + "\n" + proc.stderr
    except subprocess.TimeoutExpired:
        return 124, "timeout"


def export_csv(records: dict[str, dict], plan: list[dict], out_csv: Path) -> int:
    rows = []
    for call in plan:
        rec = records.get(call["call_id"])
        if not rec or not rec.get("scores"):
            continue
        scores = rec["scores"]
        for it in call["items"]:
            sc = scores.get(str(it["slot"]))
            if sc is None:
                sc = scores.get(it["slot"])
            if sc is None:
                continue
            rows.append({
                "batch_id": call["batch_id"],
                "slot": it["slot"],
                "probe_id": it["probe_id"],
                "kind": it["kind"],
                "task": it["task"],
                "item": it["item"],
                "level": it["level"],
                "score_0_5": int(sc),
            })
    out_csv.parent.mkdir(parents=True, exist_ok=True)
    with out_csv.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=CSV_COLS)
        w.writeheader()
        w.writerows(rows)
    return len(rows)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--plan", required=True)
    ap.add_argument("--backend", choices=["codex", "claude"], required=True)
    ap.add_argument("--profile-dirs", required=True, help="Comma-separated profile dirs in priority order")
    ap.add_argument("--ckpt", required=True, help="Off-repo JSONL checkpoint path")
    ap.add_argument("--out-csv", required=True, help="Public score CSV output path")
    ap.add_argument("--max-calls", type=int, default=0)
    args = ap.parse_args()

    C14.assert_no_banned(args.backend, args.profile_dirs)
    ckpt = Path(args.ckpt)
    assert not str(ckpt.resolve()).startswith(str(ROOT.resolve())), "Checkpoint must stay off-repo!"
    ckpt.parent.mkdir(parents=True, exist_ok=True)
    workdir = ckpt.parent / "empty_ws"
    workdir.mkdir(parents=True, exist_ok=True)

    plan = json.loads(Path(args.plan).read_text(encoding="utf-8"))
    profiles = [Path(p.strip()).expanduser() for p in args.profile_dirs.split(",") if p.strip()]

    records: dict[str, dict] = {}
    if ckpt.is_file():
        with ckpt.open(encoding="utf-8") as f:
            for line in f:
                if line.strip():
                    rec = json.loads(line)
                    if rec.get("ok"):
                        records[rec["call_id"]] = rec

    done_before = len(records)
    print(f"[{args.backend}] Plan={len(plan)} calls, already_done={done_before}", flush=True)

    n_ran = 0
    for call in plan:
        cid = call["call_id"]
        if cid in records:
            continue
        if args.max_calls and n_ran >= args.max_calls:
            break

        parsed = None
        used_profile = None
        waited = 0
        max_wait = 6 * 3600
        attempt = 0
        while attempt < 3:
            prof_ok = False
            min_wait = 300
            for prof in profiles:
                if not prof.exists():
                    continue
                if args.backend == "codex":
                    ok, wait_s = check_codex_quota(prof)
                    if not ok:
                        min_wait = min(min_wait, wait_s)
                        print(f"[quota-skip] {prof} (wait={wait_s}s)", flush=True)
                        continue
                prof_ok = True
                if args.backend == "codex":
                    rc, out = call_codex(call["prompt"], prof, workdir)
                else:
                    rc, out = call_claude(call["prompt"], prof, workdir)
                if rc != 0 and USAGE_LIMIT_RE.search(out):
                    print(f"[limit-failover] {prof} on {cid}: {out[:160].strip()}", flush=True)
                    prof_ok = False
                    min_wait = max(min_wait, 300)
                    continue
                texts = RPJ10.parse_text(out)
                scores = RPJ10.parse_scores(texts, call["n_items"])
                if scores and len(scores) == call["n_items"]:
                    parsed = {str(k): int(v) for k, v in scores.items()}
                    used_profile = str(prof)
                    break
                print(f"[parse-retry {attempt + 1}/3] {cid} on {prof} rc={rc}", flush=True)
            if parsed:
                break
            if not prof_ok:
                if waited >= max_wait:
                    print(f"[quota-timeout] {cid} waited {waited}s; stopping.", flush=True)
                    break
                print(f"[all-profiles-gated] Pausing {min_wait}s before retry ({cid})", flush=True)
                time.sleep(min_wait)
                waited += min_wait
            else:
                attempt += 1
                if attempt < 3:
                    time.sleep(5 * attempt)

        if parsed:
            rec = {"call_id": cid, "ok": True, "profile": used_profile, "scores": parsed, "ts": time.time()}
            with ckpt.open("a", encoding="utf-8") as f:
                f.write(json.dumps(rec) + "\n")
            records[cid] = rec
            n_ran += 1
            if len(records) % 10 == 0 or len(records) == len(plan):
                nrows = export_csv(records, plan, Path(args.out_csv))
                print(f"[{args.backend}] Progress {len(records)}/{len(plan)} calls ({nrows} rows exported)", flush=True)
        else:
            print(f"[FAILED] {cid} after 3 attempts; stopping to preserve quota.", flush=True)
            break

    nrows = export_csv(records, plan, Path(args.out_csv))
    print(f"[{args.backend}] Done: {len(records)}/{len(plan)} calls, {nrows} rows -> {args.out_csv}", flush=True)


if __name__ == "__main__":
    main()
