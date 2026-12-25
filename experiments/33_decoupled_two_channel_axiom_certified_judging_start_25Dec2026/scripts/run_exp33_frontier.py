#!/usr/bin/env python3
"""Exp 33 frontier runner (Claude Code CLI + Codex CLI, $0.00 extra spend):
supports mode=dcj_pw (HelpSteer2 natural DCJ-PW), mode=bs1 (HelpSteer2 natural bs=1), mode=lean_bug_gate (37x2 Lean BUG_GATE)."""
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
        d = json.loads(proc.stdout.strip().splitlines()[-1])
        if d.get("ordinaryUsageAllowed") is False or d.get("rateLimitReachedType"):
            return False
        for w in ("primary", "secondary"):
            row = d.get(w)
            if row and row.get("usedPercent", 0) >= 75:
                return False
        return True
    except Exception:
        return False


def unwrap_text(raw: str) -> list[str]:
    cands = [raw]
    for line in raw.splitlines():
        line = line.strip()
        if not line.startswith("{"):
            continue
        try:
            obj = json.loads(line)
            if isinstance(obj, dict):
                if isinstance(obj.get("result"), str):
                    cands.insert(0, obj["result"])
                item = obj.get("item")
                if isinstance(item, dict) and isinstance(item.get("text"), str):
                    cands.insert(0, item["text"])
        except Exception:
            pass
    return cands


def parse_choice(raw: str) -> str | None:
    for txt in unwrap_text(raw):
        for m in reversed(list(re.finditer(r"\{[^{}]*\}", txt))):
            try:
                d = json.loads(m.group(0))
                ch = str(d.get("choice", "")).strip().upper()
                if ch in ("A", "B"):
                    return ch
            except Exception:
                continue
        m = re.search(r'\bchoice["\s:]+([AB])\b', txt, re.I)
        if m:
            return m.group(1).upper()
    return None


def parse_score(raw: str) -> int | None:
    for txt in unwrap_text(raw):
        for m in reversed(list(re.finditer(r"\{[^{}]*\}", txt))):
            try:
                d = json.loads(m.group(0))
                v = d.get("score")
                if isinstance(v, (int, float)) and 0 <= int(v) <= 4:
                    return int(v)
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
    ap.add_argument("--mode", choices=["dcj_pw", "bs1", "lean_bug_gate"], required=True)
    ap.add_argument("--backend", choices=["codex", "claude"], required=True)
    ap.add_argument("--profile", required=True)
    ap.add_argument("--ckpt", required=True)
    ap.add_argument("--out-csv", required=True)
    ap.add_argument("--workers", type=int, default=5)
    args = ap.parse_args()

    profile = Path(args.profile).expanduser()
    ckpt = Path(args.ckpt)
    ckpt.parent.mkdir(parents=True, exist_ok=True)
    workdir = ckpt.parent / f"ws_{args.backend}_{args.mode}"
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
    print(f"[33 {args.mode} {args.backend}] total={len(plan)} done={len(records)} todo={len(todo)}", flush=True)
    lock = threading.Lock()
    stop_flag = threading.Event()
    quota_ok_cache = [True, 0.0]

    def run_one(c: dict):
        if stop_flag.is_set():
            return
        if args.backend == "codex":
            with lock:
                if time.time() - quota_ok_cache[1] > 45:
                    quota_ok_cache[0] = check_codex_quota(profile)
                    quota_ok_cache[1] = time.time()
                ok_q = quota_ok_cache[0]
            if not ok_q:
                print(f"[33 {args.mode} codex] quota >=75%; stopping cleanly.", flush=True)
                stop_flag.set()
                return
        for att in range(3):
            rc, out = call_judge(args.backend, c["prompt"], profile, workdir)
            if rc != 0 and USAGE_LIMIT_RE.search(out):
                stop_flag.set()
                return
            val = parse_score(out) if args.mode == "bs1" else parse_choice(out)
            if val is not None:
                rec = {"call_id": c["call_id"], "ok": True, "val": val, "ts": time.time()}
                with lock:
                    with ckpt.open("a", encoding="utf-8") as f:
                        f.write(json.dumps(rec) + "\n")
                    records[c["call_id"]] = rec
                    if len(records) % 20 == 0 or len(records) == len(plan):
                        print(f"[33 {args.mode} {args.backend}] progress {len(records)}/{len(plan)}", flush=True)
                return
            time.sleep(2 * (att + 1))

    with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as ex:
        list(ex.map(run_one, todo))

    out_csv = Path(args.out_csv)
    out_csv.parent.mkdir(parents=True, exist_ok=True)
    if args.mode == "bs1":
        cols = ["pair_id", "side", "human_correctness", "score_0_4"]
        rows = [{"pair_id": c["pair_id"], "side": c["side"], "human_correctness": c["human_correctness"],
                 "score_0_4": records[c["call_id"]]["val"]} for c in plan if c["call_id"] in records]
    elif args.mode == "lean_bug_gate":
        cols = ["pair_id", "cluster", "level", "order", "choice", "picked_good"]
        rows = []
        for c in plan:
            if c["call_id"] not in records:
                continue
            ch = records[c["call_id"]]["val"]
            pg = 1 if ((c["order"] == "good_first" and ch == "A") or (c["order"] == "bad_first" and ch == "B")) else 0
            rows.append({"pair_id": c["pair_id"], "cluster": c["cluster"], "level": c["level"],
                         "order": c["order"], "choice": ch, "picked_good": pg})
    else:
        cols = ["pair_id", "order", "choice", "picked_good"]
        rows = []
        for c in plan:
            if c["call_id"] not in records:
                continue
            ch = records[c["call_id"]]["val"]
            pg = 1 if ((c["order"] == "good_first" and ch == "A") or (c["order"] == "bad_first" and ch == "B")) else 0
            rows.append({"pair_id": c["pair_id"], "order": c["order"], "choice": ch, "picked_good": pg})

    with out_csv.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        w.writerows(rows)
    print(f"[33 {args.mode} {args.backend}] DONE: {len(rows)}/{len(plan)} -> {out_csv}", flush=True)


if __name__ == "__main__":
    main()
