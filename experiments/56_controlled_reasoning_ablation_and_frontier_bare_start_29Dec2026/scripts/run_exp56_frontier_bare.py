#!/usr/bin/env python3
"""Exp 56 Part B: Matched bare-letter Arena arm (N=160, 800 isolated calls) on gpt-6-astra
via Codex CLI (--effort low, --sandbox read-only, included vals-codex ~/.codex-vals, all paid API keys scrubbed).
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
STRICT_BARE_RE = re.compile(r"^\s*\*{0,2}\s*([AB])\s*\*{0,2}\.?\s*$", re.IGNORECASE)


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
        except Exception:
            continue
        if obj.get("type") == "item.completed":
            item = obj.get("item", {})
            if item.get("type") == "agent_message" and item.get("text"):
                texts.append(str(item["text"]))
        elif isinstance(obj.get("text"), str) and obj.get("type") in ("message", "output_text"):
            texts.append(obj["text"])
    return "\n".join(texts).strip()


def parse_bare_verdict(text: str) -> tuple[int, str]:
    if not text:
        return 0, "INVALID"
    s = text.strip()
    m = STRICT_BARE_RE.match(s)
    if m:
        return 1, m.group(1).upper()
    if len(s) <= 4:
        m2 = re.search(r"\b([AB])\b", s)
        if m2:
            return 1, m2.group(1).upper()
    return 0, "INVALID"


def call_codex(prompt: str, codex_home: Path, workdir: Path, effort: str) -> tuple[int, str]:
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
    ap.add_argument("--out-csv", required=True)
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--effort", default="low")
    ap.add_argument("--codex-homes", nargs="+", default=["~/.codex-vals", "~/.codex"])
    args = ap.parse_args()

    homes = [Path(h).expanduser().resolve() for h in args.codex_homes]
    ckpt = Path(args.ckpt)
    ckpt.parent.mkdir(parents=True, exist_ok=True)
    workdir = ckpt.parent / "ws_astra_bare"
    workdir.mkdir(parents=True, exist_ok=True)

    calls = json.loads(Path(args.plan).read_text(encoding="utf-8"))["arena"]
    records = {}
    if ckpt.is_file():
        for line in ckpt.read_text(encoding="utf-8").splitlines():
            if line.strip():
                r = json.loads(line)
                if r.get("letter") != "INFRA_ERR":
                    records[r["call_id"]] = r

    todo = [c for c in calls if c["call_id"] not in records]
    print(f"[exp56 gpt-6-astra bare] total={len(calls)} done={len(records)} todo={len(todo)} homes={[h.name for h in homes]}", flush=True)

    lock = threading.Lock()
    state = {"hidx": 0, "stop": False, "t0": time.time(), "calls_since_quota": 0}

    def run_one(call: dict):
        if state["stop"]:
            return
        for att in range(3):
            with lock:
                if state["stop"]:
                    return
                hidx = state["hidx"]
                home = homes[hidx]
                state["calls_since_quota"] += 1
                do_q = (state["calls_since_quota"] % 80 == 0)
            if do_q and not check_codex_quota(home):
                with lock:
                    if state["hidx"] == hidx:
                        if hidx + 1 < len(homes):
                            state["hidx"] += 1
                            print(f"[quota-switch] {home.name} -> {homes[state['hidx']].name}", flush=True)
                        else:
                            print(f"[quota-stop] all codex homes >=78% at {len(records)}/{len(calls)}", flush=True)
                            state["stop"] = True
                            return
                continue
            rc, out = call_codex(call["prompt"], home, workdir, args.effort)
            if rc != 0 and USAGE_LIMIT_RE.search(out):
                with lock:
                    if state["hidx"] == hidx:
                        if hidx + 1 < len(homes):
                            state["hidx"] += 1
                            print(f"[failover] {home.name} -> {homes[state['hidx']].name}", flush=True)
                        else:
                            state["stop"] = True
                            return
                time.sleep(1.0)
                continue
            txt = unwrap_codex_text(out)
            if rc == 0 and txt:
                valid, letter = parse_bare_verdict(txt)
                ro, ls = call["resp_order"], call["label_swap"]
                if valid:
                    first_lbl = "A" if ls == 0 else "B"
                    chose_first = (letter == first_lbl)
                    ws = (1 if chose_first else 2) if ro == 0 else (2 if chose_first else 1)
                else:
                    ws = 0
                rec = {
                    "call_id": call["call_id"], "valid": valid, "letter": letter,
                    "winner_side": ws, "out_chars": len(txt), "profile": home.name,
                    "ts": round(time.time(), 1),
                }
                with lock:
                    with ckpt.open("a", encoding="utf-8") as f:
                        f.write(json.dumps(rec) + "\n")
                    records[call["call_id"]] = rec
                    if len(records) % 50 == 0 or len(records) == len(calls):
                        v_cnt = sum(r["valid"] for r in records.values())
                        print(f"[gpt-6-astra bare] {len(records)}/{len(calls)} valid={v_cnt} ({home.name}, {time.time()-state['t0']:.1f}s)", flush=True)
                return
            time.sleep(2.0 * (att + 1))

        rec = {
            "call_id": call["call_id"], "valid": 0, "letter": "INFRA_ERR",
            "winner_side": 0, "out_chars": 0, "profile": homes[state["hidx"]].name,
            "ts": round(time.time(), 1),
        }
        with lock:
            with ckpt.open("a", encoding="utf-8") as f:
                f.write(json.dumps(rec) + "\n")
            records[call["call_id"]] = rec

    with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as ex:
        list(ex.map(run_one, todo))

    out_csv = Path(args.out_csv)
    out_csv.parent.mkdir(parents=True, exist_ok=True)
    with out_csv.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, lineterminator="\n", fieldnames=[
            "battle_id", "resp_order", "label_swap", "is_repeat",
            "valid", "letter", "winner_side", "out_chars", "profile",
        ])
        w.writeheader()
        for c in calls:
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
    print(f"[gpt-6-astra bare DONE] {sum(1 for c in calls if c['call_id'] in records)}/{len(calls)} -> {out_csv}", flush=True)


if __name__ == "__main__":
    main()
