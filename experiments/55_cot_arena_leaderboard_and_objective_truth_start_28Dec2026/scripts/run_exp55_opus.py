#!/usr/bin/env python3
"""Exp 55 (Frontier Claude arm): Stateless production CoT judging with claude-opus-5-5
via ~/.claude-su (failover ~/.claude-vals). NEVER touches personal ~/.claude.
Uses --setting-sources "" --no-session-persistence --tools "" for zero hook/CLAUDE.md contamination.
"""
from __future__ import annotations

import argparse
import concurrent.futures
import csv
import json
import os
import re
import subprocess
import threading
import time
from pathlib import Path

SCRUB_ENV_KEYS = ("OPENAI_API_KEY", "ANTHROPIC_API_KEY", "GEMINI_API_KEY", "XAI_API_KEY", "GROK_API_KEY")
USAGE_LIMIT_RE = re.compile(r"usage_limit_reached|hit your 5-hour limit|usage limit|rate_limit_error|429|overloaded", re.IGNORECASE)
VERDICT_RE = re.compile(r"final\s+verdict\s*:\s*\*{0,2}\s*([AB])\s*\*{0,2}(?:\b|[\s\.\!\)\]\*]*$)", re.IGNORECASE)
BARE_LINE_RE = re.compile(r"^\*{0,2}\s*([AB])\s*\*{0,2}\.?$", re.IGNORECASE)


def scrubbed_env(profile: Path) -> dict[str, str]:
    env = dict(os.environ)
    for k in SCRUB_ENV_KEYS:
        env.pop(k, None)
    env["CLAUDE_CONFIG_DIR"] = str(profile)
    return env


def unwrap_claude_result(raw: str) -> tuple[bool, str]:
    """Return (is_api_error, text)."""
    for line in reversed(raw.splitlines()):
        line = line.strip()
        if not line.startswith("{"):
            continue
        try:
            obj = json.loads(line)
            if isinstance(obj, dict) and "result" in obj:
                return bool(obj.get("is_error")), str(obj.get("result", ""))
        except Exception:
            pass
    return True, raw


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


def call_opus(prompt: str, profile: Path, workdir: Path) -> tuple[int, str]:
    cmd = [
        "claude", "-p", "--dangerously-skip-permissions",
        "--model", "claude-opus-5-5",
        "--tools", "",
        "--setting-sources", "",
        "--no-session-persistence",
        "--output-format", "json",
    ]
    try:
        proc = subprocess.run(
            cmd, input=prompt, capture_output=True, text=True,
            cwd=str(workdir), env=scrubbed_env(profile), timeout=120,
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
    ap.add_argument("--profiles", nargs="+", default=["~/.claude-su", "~/.claude-vals"])
    args = ap.parse_args()

    profiles = [Path(p).expanduser().resolve() for p in args.profiles]
    for p in profiles:
        assert p.name != ".claude", "Refusing to use personal ~/.claude!"

    ckpt = Path(args.ckpt)
    ckpt.parent.mkdir(parents=True, exist_ok=True)
    workdir = ckpt.parent / "ws_opus55"
    workdir.mkdir(parents=True, exist_ok=True)

    plan_data = json.loads(Path(args.plan).read_text(encoding="utf-8"))
    all_calls = plan_data["arena"] + plan_data["rb"]

    records = {}
    if ckpt.is_file():
        for line in ckpt.read_text(encoding="utf-8").splitlines():
            if line.strip():
                r = json.loads(line)
                if r.get("letter") != "INFRA_ERR":
                    records[r["call_id"]] = r

    todo = [c for c in all_calls if c["call_id"] not in records]
    print(f"[exp55 claude-opus-5-5] total={len(all_calls)} done={len(records)} todo={len(todo)} profiles={[p.name for p in profiles]}", flush=True)

    lock = threading.Lock()
    state = {"prof_idx": 0, "stop": False, "t0": time.time()}

    def run_one(call: dict):
        if state["stop"]:
            return
        for att in range(3):
            with lock:
                if state["stop"]:
                    return
                pidx = state["prof_idx"]
                prof = profiles[pidx]
            rc, out = call_opus(call["prompt"], prof, workdir)
            is_err, txt = unwrap_claude_result(out)
            if (rc != 0 or is_err) and USAGE_LIMIT_RE.search(out):
                with lock:
                    if state["prof_idx"] == pidx:
                        if pidx + 1 < len(profiles):
                            state["prof_idx"] += 1
                            print(f"[failover] {prof.name} hit limit; switching to {profiles[state['prof_idx']].name}", flush=True)
                        else:
                            print(f"[stop] all profiles hit limit at {len(records)}/{len(all_calls)}", flush=True)
                            state["stop"] = True
                            return
                time.sleep(1.0)
                continue
            if rc == 0 and not is_err:
                txt = txt.strip()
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
                    "out_chars": len(txt), "profile": prof.name,
                    "ts": round(time.time(), 1),
                }
                with lock:
                    with ckpt.open("a", encoding="utf-8") as f:
                        f.write(json.dumps(rec) + "\n")
                    records[call["call_id"]] = rec
                    if len(records) % 50 == 0 or len(records) == len(all_calls):
                        el = time.time() - state["t0"]
                        v_cnt = sum(r["valid"] for r in records.values())
                        print(f"[claude-opus-5-5] {len(records)}/{len(all_calls)} (valid={v_cnt}, {prof.name}, {el:.1f}s)", flush=True)
                return
            time.sleep(2.0 * (att + 1))

        rec = {
            "call_id": call["call_id"], "kind": call["kind"],
            "valid": 0, "letter": "INFRA_ERR", "winner_side": 0,
            "out_chars": 0, "profile": profiles[state["prof_idx"]].name,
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
    arena_csv = out_dir / "arena_choices_claude_opus55_cot.csv"
    with arena_csv.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=[
            "battle_id", "resp_order", "label_swap", "is_repeat",
            "valid", "letter", "winner_side", "out_chars", "profile",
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
                "profile": r["profile"],
            })

    rb_csv = out_dir / "rb_choices_claude_opus55_cot.csv"
    with rb_csv.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=[
            "pair_id", "subset", "resp_order", "label_swap", "is_repeat",
            "valid", "letter", "winner_side", "out_chars", "profile",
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
                "out_chars": r["out_chars"], "profile": r["profile"],
            })

    a_done = sum(1 for c in plan_data["arena"] if c["call_id"] in records)
    r_done = sum(1 for c in plan_data["rb"] if c["call_id"] in records)
    print(f"[claude-opus-5-5 DONE] Arena={a_done}/{len(plan_data['arena'])}, RB={r_done}/{len(plan_data['rb'])}", flush=True)


if __name__ == "__main__":
    main()
