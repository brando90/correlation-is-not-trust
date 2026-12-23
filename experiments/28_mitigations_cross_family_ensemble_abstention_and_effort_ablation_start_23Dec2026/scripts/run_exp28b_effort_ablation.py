#!/usr/bin/env python3
"""Exp 28B runner (skampere1): Frontier reasoning-effort ablation on Lean H1_SINGLE.

Evaluates gpt-6-astra (Codex CLI, CODEX_HOME=~/.codex-stanford) at model_reasoning_effort="low"
and "high" on the frozen Exp 10 19-task ID1 + WEAK + OVERC probes (~30 batches per effort level)
to separate compute scaling from rubric/incentive alignment (committed effort="medium": V_weak=0.632,
ENTAIL_SINGLE at effort="medium": V_weak=0.018).
"""
from __future__ import annotations

import argparse
import csv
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
CSV_COLS = ["effort", "batch_id", "slot", "probe_id", "kind", "task", "item", "level", "score_0_5"]
TARGET_KINDS = {"ID1", "WEAK", "OVERC"}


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
    for w in ("primary", "secondary"):
        row = d.get(w)
        if row and row.get("usedPercent", 0) >= 80:
            resets = row.get("resetsAt")
            ws = max(60, min(1800, int(resets - time.time() + 60))) if isinstance(resets, (int, float)) else 300
            return False, ws
    return True, 0


def call_codex(prompt: str, codex_home: Path, effort: str, workdir: Path) -> tuple[int, str]:
    cmd = [
        "codex", "--ask-for-approval", "never", "exec", "--json", "--skip-git-repo-check",
        "--sandbox", "read-only", "--model", "gpt-6-astra", "--ignore-user-config",
        "-c", "forced_login_method=chatgpt", "-c", f'model_reasoning_effort="{effort}"', "-",
    ]
    try:
        proc = subprocess.run(
            cmd, input=prompt, capture_output=True, text=True, cwd=str(workdir),
            env=scrubbed_env({"CODEX_HOME": str(codex_home)}), timeout=600,
        )
        return proc.returncode, proc.stdout + "\n" + proc.stderr
    except subprocess.TimeoutExpired:
        return 124, "timeout"


def build_batches(probes_path: Path) -> list[dict]:
    rubric = C14.load_rubrics()["H1_SINGLE"]
    probes = [json.loads(line) for line in probes_path.open(encoding="utf-8")]
    selected = [p for p in probes if p["kind"] in TARGET_KINDS]
    # Pack 4 items per batch deterministically
    batches = []
    for i in range(0, len(selected), 4):
        chunk = selected[i : i + 4]
        items = []
        prompt_items = []
        for slot, p in enumerate(chunk, 1):
            items.append({
                "slot": slot,
                "probe_id": p["probe_id"],
                "kind": p["kind"],
                "task": p["task"],
                "item": p.get("item", p["task"]),
                "level": int(p.get("level") or 0),
            })
            prompt_items.append({"slot": slot, "py_source": p["py_source"], "candidate": p["candidate"]})
        prompt = RPJ10.build_prompt(rubric, prompt_items)
        batches.append({"batch_id": f"EFF_{i // 4:03d}", "n_items": len(items), "items": items, "prompt": prompt})
    return batches


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--probes", default=str(C14.PROBES_JSONL))
    ap.add_argument("--effort", choices=["low", "high"], required=True)
    ap.add_argument("--profile-dir", required=True)
    ap.add_argument("--ckpt", required=True)
    ap.add_argument("--out-csv", required=True)
    args = ap.parse_args()

    C14.assert_no_banned("codex", args.profile_dir)
    ckpt = Path(args.ckpt)
    assert not str(ckpt.resolve()).startswith(str(ROOT.resolve())), "Checkpoint must stay off-repo!"
    ckpt.parent.mkdir(parents=True, exist_ok=True)
    workdir = ckpt.parent / "empty_ws"
    workdir.mkdir(parents=True, exist_ok=True)
    prof = Path(args.profile_dir).expanduser()

    batches = build_batches(Path(args.probes))
    records = {}
    if ckpt.is_file():
        for line in ckpt.open(encoding="utf-8"):
            if line.strip():
                r = json.loads(line)
                records[r["batch_id"]] = r

    print(f"[exp28b effort={args.effort}] Batches={len(batches)}, done={len(records)}", flush=True)
    for b in batches:
        bid = b["batch_id"]
        if bid in records:
            continue
        parsed = None
        waited = 0
        attempt = 0
        while attempt < 3:
            ok, ws = check_codex_quota(prof)
            if not ok:
                if waited >= 6 * 3600:
                    print(f"[quota-timeout] {bid}", flush=True)
                    break
                print(f"[quota-wait] {ws}s on {bid}", flush=True)
                time.sleep(ws)
                waited += ws
                continue
            rc, out = call_codex(b["prompt"], prof, args.effort, workdir)
            if rc != 0 and USAGE_LIMIT_RE.search(out):
                time.sleep(300)
                waited += 300
                continue
            scores = RPJ10.parse_scores(RPJ10.parse_text(out), b["n_items"])
            if scores and len(scores) == b["n_items"]:
                parsed = {str(k): int(v) for k, v in scores.items()}
                break
            attempt += 1
            time.sleep(5 * attempt)
        if parsed:
            rec = {"batch_id": bid, "scores": parsed, "ts": time.time()}
            with ckpt.open("a", encoding="utf-8") as f:
                f.write(json.dumps(rec) + "\n")
            records[bid] = rec
            print(f"[exp28b effort={args.effort}] Progress {len(records)}/{len(batches)}", flush=True)
        else:
            print(f"[FAILED] {bid}", flush=True)
            break

    rows = []
    for b in batches:
        rec = records.get(b["batch_id"])
        if not rec:
            continue
        for it in b["items"]:
            sc = rec["scores"].get(str(it["slot"]))
            if sc is not None:
                rows.append({"effort": args.effort, "batch_id": b["batch_id"], **it, "score_0_5": int(sc)})
    out_csv = Path(args.out_csv)
    out_csv.parent.mkdir(parents=True, exist_ok=True)
    with out_csv.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=CSV_COLS)
        w.writeheader()
        w.writerows(rows)
    print(f"[exp28b effort={args.effort}] Exported {len(rows)} rows -> {out_csv}", flush=True)


if __name__ == "__main__":
    main()
