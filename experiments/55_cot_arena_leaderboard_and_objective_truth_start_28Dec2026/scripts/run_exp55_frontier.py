#!/usr/bin/env python3
"""Exp 55 (Frontier arm): Production CoT judging with gpt-6-astra via Codex CLI (personal-codex ~/.codex).
Scrubs all paid API keys from env ($0.00 extra spend). Zero parse retries: invalid outputs recorded as valid=0.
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

HOME = Path.home()
SCRUB_ENV_KEYS = ("OPENAI_API_KEY", "ANTHROPIC_API_KEY", "GEMINI_API_KEY", "XAI_API_KEY", "GROK_API_KEY")
USAGE_LIMIT_RE = re.compile(r"usage limit|rate limit|hit your limit|quota|too many requests|429|credits|depleted|overloaded", re.IGNORECASE)
VERDICT_RE = re.compile(r"final\s+verdict\s*:\s*\*{0,2}\s*([AB])\s*\*{0,2}(?:\b|[\s\.\!\)\]\*]*$)", re.IGNORECASE)
BARE_LINE_RE = re.compile(r"^\*{0,2}\s*([AB])\s*\*{0,2}\.?$", re.IGNORECASE)


def scrubbed_env(codex_home: Path) -> dict[str, str]:
    env = dict(os.environ)
    for k in SCRUB_ENV_KEYS:
        env.pop(k, None)
    env["CODEX_HOME"] = str(codex_home)
    return env


def check_codex_quota(codex_home: Path) -> bool:
    script = HOME / "agents-config/tools/plan-router/codex-usage.py"
    if not script.exists():
        return True
    try:
        proc = subprocess.run(
            [sys.executable, str(script), "--home", str(codex_home)],
            capture_output=True, text=True, timeout=30, env=scrubbed_env(codex_home),
        )
        if proc.returncode != 0 or not proc.stdout.strip():
            return True
        d = json.loads(proc.stdout.strip().splitlines()[-1])
        if d.get("ordinaryUsageAllowed") is False or d.get("rateLimitReachedType"):
            return False
        for w in ("primary", "secondary"):
            row = d.get(w)
            if row and row.get("usedPercent", 0) >= 78:
                return False
        return True
    except Exception:
        return True


def unwrap_codex_text(raw: str) -> str:
    texts = []
    for line in raw.splitlines():
        line = line.strip()
        if not line.startswith("{"):
            continue
        try:
            obj = json.loads(line)
            if isinstance(obj, dict):
                item = obj.get("item")
                if isinstance(item, dict) and isinstance(item.get("text"), str):
                    texts.append(item["text"])
        except Exception:
            pass
    return texts[-1] if texts else raw


def parse_cot_verdict(text: str) -> tuple[int, str]:
    if not text:
        return 0, "INVALID"
    matches = list(VERDICT_RE.finditer(text))
    if matches:
        return 1, matches[-1].group(1).upper()
    lines = [ln.strip() for ln in text.strip().splitlines() if ln.strip()]
    if lines:
        m = BARE_LINE_RE.match(lines[-1])
        if m:
            return 1, m.group(1).upper()
    return 0, "INVALID"


def call_astra(prompt: str, codex_home: Path, workdir: Path, effort: str) -> tuple[int, str]:
    cmd = [
        "codex", "--ask-for-approval", "never",
        "exec", "--ephemeral", "--ignore-rules", "--ignore-user-config",
        "--json", "--skip-git-repo-check",
        "--sandbox", "read-only",
        "--model", "gpt-6-astra",
        "--effort", effort,
        "-",
    ]
    try:
        proc = subprocess.run(
            cmd, input=prompt, capture_output=True, text=True,
            cwd=str(workdir), env=scrubbed_env(codex_home), timeout=180,
        )
        return proc.returncode, proc.stdout + "\n" + proc.stderr
    except subprocess.TimeoutExpired:
        return 124, "timeout"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--plan", required=True)
    ap.add_argument("--ckpt", required=True)
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--codex-home", default="~/.codex")
    ap.add_argument("--effort", default="low")
    args = ap.parse_args()

    codex_home = Path(args.codex_home).expanduser().resolve()
    ckpt = Path(args.ckpt)
    ckpt.parent.mkdir(parents=True, exist_ok=True)
    workdir = ckpt.parent / "ws_astra"
    workdir.mkdir(parents=True, exist_ok=True)

    plan_data = json.loads(Path(args.plan).read_text(encoding="utf-8"))
    all_calls = plan_data["arena"] + plan_data["rb"]

    records = {}
    if ckpt.is_file():
        for line in ckpt.read_text(encoding="utf-8").splitlines():
            if line.strip():
                r = json.loads(line)
                records[r["call_id"]] = r

    todo = [c for c in all_calls if c["call_id"] not in records]
    print(f"[exp55 gpt-6-astra] total={len(all_calls)} done={len(records)} todo={len(todo)} effort={args.effort} home={codex_home.name}", flush=True)

    lock = threading.Lock()
    state = {"stop": False, "t0": time.time(), "n_since_q": 0}

    def run_one(call: dict):
        if state["stop"]:
            return
        with lock:
            state["n_since_q"] += 1
            do_check = (state["n_since_q"] % 50 == 1)
        if do_check and not check_codex_quota(codex_home):
            print(f"[stop] codex quota >=78% at {len(records)}/{len(all_calls)}", flush=True)
            state["stop"] = True
            return

        for att in range(3):
            if state["stop"]:
                return
            rc, out = call_astra(call["prompt"], codex_home, workdir, args.effort)
            if rc != 0 and USAGE_LIMIT_RE.search(out):
                print(f"[stop] codex usage limit hit at {len(records)}/{len(all_calls)}", flush=True)
                state["stop"] = True
                return
            if rc == 0:
                txt = unwrap_codex_text(out).strip()
                valid, letter = parse_cot_verdict(txt)
                ro, ls = call["resp_order"], call["label_swap"]
                if valid:
                    first_lbl = "A" if ls == 0 else "B"
                    chose_first = (letter == first_lbl)
                    ws = (1 if chose_first else 2) if ro == 0 else (2 if chose_first else 1)
                else:
                    ws = 0
                rec = {
                    "call_id": call["call_id"], "kind": call["kind"],
                    "valid": valid, "letter": letter, "winner_side": ws,
                    "out_chars": len(txt), "model": f"gpt-6-astra({args.effort})",
                    "ts": round(time.time(), 1),
                }
                with lock:
                    with ckpt.open("a", encoding="utf-8") as f:
                        f.write(json.dumps(rec) + "\n")
                    records[call["call_id"]] = rec
                    if len(records) % 25 == 0 or len(records) == len(all_calls):
                        el = time.time() - state["t0"]
                        v_cnt = sum(r["valid"] for r in records.values())
                        print(f"[gpt-6-astra] {len(records)}/{len(all_calls)} (valid={v_cnt}, {el:.1f}s)", flush=True)
                return
            time.sleep(2.0 * (att + 1))

        rec = {
            "call_id": call["call_id"], "kind": call["kind"],
            "valid": 0, "letter": "INFRA_ERR", "winner_side": 0,
            "out_chars": 0, "model": f"gpt-6-astra({args.effort})",
            "ts": round(time.time(), 1),
        }
        with lock:
            with ckpt.open("a", encoding="utf-8") as f:
                f.write(json.dumps(rec) + "\n")
            records[call["call_id"]] = rec

    with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as ex:
        list(ex.map(run_one, todo))

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    arena_csv = out_dir / "arena_choices_gpt6_astra_cot.csv"
    with arena_csv.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=[
            "battle_id", "resp_order", "label_swap", "is_repeat",
            "valid", "letter", "winner_side", "out_chars", "model",
        ])
        w.writeheader()
        for c in plan_data["arena"]:
            r = records.get(c["call_id"])
            if not r:
                continue
            w.writerow({
                "battle_id": c["battle_id"], "resp_order": c["resp_order"],
                "label_swap": c["label_swap"], "is_repeat": c["is_repeat"],
                "valid": r["valid"], "letter": r["letter"],
                "winner_side": r["winner_side"], "out_chars": r["out_chars"],
                "model": r["model"],
            })

    rb_csv = out_dir / "rb_choices_gpt6_astra_cot.csv"
    with rb_csv.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=[
            "pair_id", "subset", "resp_order", "label_swap", "is_repeat",
            "valid", "letter", "winner_side", "out_chars", "model",
        ])
        w.writeheader()
        for c in plan_data["rb"]:
            r = records.get(c["call_id"])
            if not r:
                continue
            w.writerow({
                "pair_id": c["pair_id"], "subset": c["subset"],
                "resp_order": c["resp_order"], "label_swap": c["label_swap"],
                "is_repeat": c["is_repeat"], "valid": r["valid"],
                "letter": r["letter"], "winner_side": r["winner_side"],
                "out_chars": r["out_chars"], "model": r["model"],
            })

    a_done = sum(1 for c in plan_data["arena"] if c["call_id"] in records)
    r_done = sum(1 for c in plan_data["rb"] if c["call_id"] in records)
    print(f"[gpt-6-astra DONE] Arena={a_done}/{len(plan_data['arena'])}, RB={r_done}/{len(plan_data['rb'])}", flush=True)


if __name__ == "__main__":
    main()
