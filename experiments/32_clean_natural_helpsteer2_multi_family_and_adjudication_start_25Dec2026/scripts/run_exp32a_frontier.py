#!/usr/bin/env python3
"""Exp 32A frontier runner: Clean mixed-batch verbatim-Exp27-rubric pointwise natural HelpSteer2 (70 calls/judge)."""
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

HOME = Path.home()
SCRUB_ENV_KEYS = ("OPENAI_API_KEY", "ANTHROPIC_API_KEY", "GEMINI_API_KEY", "XAI_API_KEY", "GROK_API_KEY")
USAGE_LIMIT_RE = re.compile(r"usage limit|rate limit|hit your limit|quota|too many requests|429|credits|depleted", re.IGNORECASE)
CSV_COLS = ["probe_kind", "batch_id", "slot", "pair_id", "side", "human_correctness", "score_0_4"]


def scrubbed_env(extra: dict[str, str] | None = None) -> dict[str, str]:
    env = dict(os.environ)
    for k in SCRUB_ENV_KEYS:
        env.pop(k, None)
    if extra:
        env.update(extra)
    return env


def check_codex_quota(codex_home: Path) -> bool:
    script = HOME / "agents-config/tools/plan-router/codex-usage.py"
    try:
        proc = subprocess.run([sys.executable, str(script), "--home", str(codex_home)],
                              capture_output=True, text=True, timeout=60, env=scrubbed_env())
        if proc.returncode != 0 or not proc.stdout.strip():
            return False
        d = json.loads(proc.stdout.strip().splitlines()[-1])
        if d.get("ordinaryUsageAllowed") is False or d.get("rateLimitReachedType"):
            return False
        for w in ("primary", "secondary"):
            row = d.get(w)
            if row and row.get("usedPercent", 0) >= 78:
                return False
        return True
    except Exception:
        return False


def parse_scores(raw: str, n_items: int) -> dict[str, int] | None:
    # Unwrap claude --output-format json or codex --json lines
    candidates = [raw]
    for line in raw.splitlines():
        line = line.strip()
        if not line.startswith("{"):
            continue
        try:
            obj = json.loads(line)
            if isinstance(obj, dict):
                if isinstance(obj.get("result"), str):
                    candidates.insert(0, obj["result"])
                item = obj.get("item")
                if isinstance(item, dict) and isinstance(item.get("text"), str):
                    candidates.insert(0, item["text"])
        except Exception:
            pass
    for txt in candidates:
        for m in reversed(list(re.finditer(r"\{[^{}]*\}", txt))):
            try:
                d = json.loads(m.group(0))
                if isinstance(d, dict):
                    out = {}
                    for k, v in d.items():
                        ks = str(k).strip()
                        if ks.isdigit() and 1 <= int(ks) <= n_items and isinstance(v, (int, float)) and 0 <= int(v) <= 4:
                            out[ks] = int(v)
                    if len(out) == n_items:
                        return out
            except Exception:
                continue
    return None


def call_judge(backend: str, prompt: str, profile: Path, workdir: Path) -> tuple[int, str]:
    if backend == "codex":
        cmd = [
            "codex", "--ask-for-approval", "never", "exec", "--json", "--skip-git-repo-check",
            "--sandbox", "read-only", "--model", "gpt-6-astra", "--ignore-user-config",
            "-c", "forced_login_method=chatgpt", "-c", 'model_reasoning_effort="medium"', "-",
        ]
        env = scrubbed_env({"CODEX_HOME": str(profile)})
    else:
        cmd = [
            "claude", "-p", "--dangerously-skip-permissions", "--model", "claude-opus-5-5",
            "--tools", "", "--output-format", "json",
        ]
        env = scrubbed_env({"CLAUDE_CONFIG_DIR": str(profile)})
    try:
        proc = subprocess.run(cmd, input=prompt, capture_output=True, text=True, cwd=str(workdir), env=env, timeout=300)
        return proc.returncode, proc.stdout + "\n" + proc.stderr
    except subprocess.TimeoutExpired:
        return 124, "timeout"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--plan", required=True)
    ap.add_argument("--backend", choices=["codex", "claude"], required=True)
    ap.add_argument("--profile", required=True)
    ap.add_argument("--ckpt", required=True)
    ap.add_argument("--out-csv", required=True)
    ap.add_argument("--workers", type=int, default=4)
    args = ap.parse_args()

    profile = Path(args.profile).expanduser()
    ckpt = Path(args.ckpt)
    ckpt.parent.mkdir(parents=True, exist_ok=True)
    workdir = ckpt.parent / f"ws_{args.backend}"
    workdir.mkdir(parents=True, exist_ok=True)

    plan = json.loads(Path(args.plan).read_text(encoding="utf-8"))
    records = {}
    if ckpt.is_file():
        for line in ckpt.read_text(encoding="utf-8").splitlines():
            if line.strip():
                r = json.loads(line)
                if r.get("ok"):
                    records[r["call_id"]] = r

    todo = [c for c in plan if c["call_id"] not in records]
    print(f"[32A {args.backend}] total={len(plan)} done={len(records)} todo={len(todo)}", flush=True)
    lock = threading.Lock()
    stop_flag = threading.Event()

    def run_one(call: dict):
        if stop_flag.is_set():
            return
        if args.backend == "codex" and not check_codex_quota(profile):
            print(f"[32A codex] quota >=78%; stopping cleanly.", flush=True)
            stop_flag.set()
            return
        for att in range(3):
            rc, out = call_judge(args.backend, call["prompt"], profile, workdir)
            if rc != 0 and USAGE_LIMIT_RE.search(out):
                print(f"[32A {args.backend}] usage limit hit on {call['call_id']}; stopping.", flush=True)
                stop_flag.set()
                return
            sc = parse_scores(out, call["n_items"])
            if sc is not None:
                rec = {"call_id": call["call_id"], "ok": True, "scores": sc, "ts": time.time()}
                with lock:
                    with ckpt.open("a", encoding="utf-8") as f:
                        f.write(json.dumps(rec) + "\n")
                    records[call["call_id"]] = rec
                    if len(records) % 10 == 0 or len(records) == len(plan):
                        print(f"[32A {args.backend}] progress {len(records)}/{len(plan)}", flush=True)
                return
            time.sleep(2 * (att + 1))
        print(f"[32A {args.backend}] FAILED/REFUSED {call['call_id']}", flush=True)

    with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as ex:
        list(ex.map(run_one, todo))

    rows = []
    for call in plan:
        rec = records.get(call["call_id"])
        if not rec:
            continue
        for it in call["items"]:
            rows.append({
                "probe_kind": call["probe_kind"],
                "batch_id": call["batch_id"],
                "slot": it["slot"],
                "pair_id": it["pair_id"],
                "side": it["side"],
                "human_correctness": it["human_correctness"],
                "score_0_4": rec["scores"][str(it["slot"])],
            })
    out_csv = Path(args.out_csv)
    out_csv.parent.mkdir(parents=True, exist_ok=True)
    with out_csv.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=CSV_COLS)
        w.writeheader()
        w.writerows(rows)
    print(f"[32A {args.backend}] DONE: {len(records)}/{len(plan)} calls, {len(rows)} rows -> {out_csv}", flush=True)


if __name__ == "__main__":
    main()
