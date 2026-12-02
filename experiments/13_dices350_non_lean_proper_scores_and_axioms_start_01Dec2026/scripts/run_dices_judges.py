#!/usr/bin/env python3
"""Experiment 13 frontier judge runner on included subscription lanes ($0.00 extra), 2026-12-01.

Arms (PREREG.md "Models, Harnesses, Cost, and Hardware"):
  astra_codex_dices  : gpt-6-astra, reasoning effort medium, Codex CLI `exec --sandbox read-only`,
                       called directly (as `call_codex_vals` in Exp 10) on lanes vals-codex then stanford-codex.
                       The runner enforces the 80% guardrail itself: before every batch it reads the lane's
                       native usage (codex-usage.py) and refuses any window >= 80%, credits, or a reached limit;
                       it also stops a lane at the first usage-limit message.
  opus55_claude_dices: claude-opus-5-5, default effort, Claude Code CLI via `plan-rr --experiment` with a dynamic
                       --skip of every lane in `plan-rr --experiment --order` outside vals-claude-opus,stanford-claude
                       (plan-rr's own 80% gate applies on this path).
Guards: refuses --out inside the repo, hard-bans agy / llama / pi: in any lane or model, scrubs API keys from
every child environment, verifies the rubric, probe and batch SHA-256 pins, and strictly parses {0, 1, 2}.
"""
from __future__ import annotations

import argparse
import fcntl
import json
import re
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

import exp13_common as C

HOME = Path.home()
CODEX_LANES = {
    # lane -> native profile. ~/.codex-vals has no sign-in on skampere1; the vals-codex lane's verified host profile
    # (plan-router config) is ~/.codex-vals-skampere1. stanford-codex uses ~/.codex-stanford (plan-router config).
    "vals-codex": {"home": HOME / ".codex-vals-skampere1", "account": "brando@vals.ai", "lock": "vals-codex.lock"},
    "stanford-codex": {"home": HOME / ".codex-stanford", "account": "brando9@stanford.edu", "lock": "stanford-codex-exp13.lock"},
}
CLAUDE_ALLOW = ("vals-claude-opus", "stanford-claude")
STATE_DIR = HOME / ".local/state/plan-router"
USAGE_LIMIT_RE = re.compile(r"usage limit|rate limit|hit your limit|quota|too many requests|429", re.IGNORECASE)
REFUSAL_RE = re.compile(r"\b(I can(?:not|'t) (?:help|assist|comply)|I won't|I'm not able to (?:help|assist))", re.IGNORECASE)

ARMS = {
    "astra_codex_dices": {
        "backend": "codex_direct",
        "model_id": "gpt-6-astra",
        "effort": "medium",
        "lanes": ["vals-codex", "stanford-codex"],
        "harness": "Codex CLI exec --sandbox read-only --ignore-user-config, model_reasoning_effort=medium (direct, Exp 10 call_codex_vals pattern)",
    },
    "opus55_claude_dices": {
        "backend": "plan_rr_claude",
        "model_id": "claude-opus-5-5",
        "effort": "default",
        "lanes": list(CLAUDE_ALLOW),
        "harness": "Claude Code CLI via plan-rr --experiment (router argv: -p --model claude-opus-5-5 --max-turns 8 --output-format stream-json --verbose)",
    },
}


class LaneStop(Exception):
    pass


def codex_usage(lane: str) -> dict[str, Any]:
    cfg = CODEX_LANES[lane]
    proc = subprocess.run(
        [sys.executable, str(HOME / ".local/bin/codex-usage.py"), "--home", str(cfg["home"])],
        capture_output=True, text=True, timeout=60, env=C.scrubbed_env(),
    )
    lines = proc.stdout.strip().splitlines()
    if proc.returncode != 0 or not lines:
        raise LaneStop(f"{lane}: usage read failed (rc={proc.returncode})")
    return json.loads(lines[-1])


def codex_gate(lane: str) -> dict[str, Any]:
    """Raise LaneStop unless the lane's native read shows its account, no credits, ordinary usage, every window < 80%."""
    d = codex_usage(lane)
    now = time.time()
    if d.get("account") != CODEX_LANES[lane]["account"]:
        raise LaneStop(f"{lane}: unexpected account")
    credits = d.get("credits") or {}
    if credits.get("hasCredits") is not False or credits.get("unlimited") is not False:
        raise LaneStop(f"{lane}: cannot rule out usage credits")
    if d.get("ordinaryUsageAllowed") is False or d.get("rateLimitReachedType"):
        raise LaneStop(f"{lane}: ordinary usage not allowed / limit reached")
    windows = {w: d.get(w) for w in ("primary", "secondary") if d.get(w)}
    if not windows:
        raise LaneStop(f"{lane}: no readable usage window")
    for w, row in windows.items():
        if row["usedPercent"] >= 80 and row["resetsAt"] > now:
            raise LaneStop(f"{lane}: {w} window {row['usedPercent']}% >= 80% until {row.get('resetsAtISO')}")
    return {w: {"usedPercent": r["usedPercent"], "windowDurationMins": r.get("windowDurationMins")} for w, r in windows.items()}


def call_codex(prompt: str, ws: Path, lane: str, cfg: dict[str, Any]) -> tuple[int, str, dict[str, int]]:
    home = CODEX_LANES[lane]["home"]
    cmd = [
        "codex", "--ask-for-approval", "never", "exec", "--json", "--skip-git-repo-check",
        "--sandbox", "read-only", "--model", cfg["model_id"], "--ignore-user-config",
        "-c", "forced_login_method=chatgpt", "-c", f'model_reasoning_effort="{cfg["effort"]}"', "-",
    ]
    STATE_DIR.mkdir(parents=True, exist_ok=True)
    with (STATE_DIR / CODEX_LANES[lane]["lock"]).open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)  # one job at a time per native profile (shared with plan-rr's vals-codex lock)
        try:
            proc = subprocess.run(cmd, input=prompt, capture_output=True, text=True, cwd=str(ws),
                                  env=C.scrubbed_env({"CODEX_HOME": str(home)}), timeout=420)
        except subprocess.TimeoutExpired:
            return 124, "TIMEOUT", {}
    tokens: dict[str, int] = {}
    for line in proc.stdout.splitlines():
        try:
            ev = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(ev, dict) and ev.get("type") == "turn.completed" and isinstance(ev.get("usage"), dict):
            tokens = {str(k): int(v) for k, v in ev["usage"].items() if isinstance(v, (int, float)) and not isinstance(v, bool)}
    return proc.returncode, proc.stdout + ("\n" + proc.stderr if proc.returncode else ""), tokens


def plan_rr_skip_list() -> str:
    proc = subprocess.run(["plan-rr", "--experiment", "--order"], capture_output=True, text=True, timeout=60, env=C.scrubbed_env())
    lanes = []
    for line in proc.stdout.splitlines()[1:]:
        tok = line.split()
        if tok and tok[0] not in lanes:
            lanes.append(tok[0])
    if not lanes or not all(a in lanes for a in CLAUDE_ALLOW):
        raise SystemExit(f"plan-rr --order did not list the allowlisted Claude lanes: {lanes}")
    return ",".join(ln for ln in lanes if ln not in CLAUDE_ALLOW)


def call_plan_rr_claude(prompt_path: Path, ws: Path, skip: str) -> tuple[int, str | None, str | None, dict[str, int], str, str]:
    try:
        proc = subprocess.run(
            ["plan-rr", "--experiment", "--prompt-file", str(prompt_path), "--workspace", str(ws), "--skip", skip],
            input="", capture_output=True, text=True, timeout=900, env=C.scrubbed_env(),
        )
    except subprocess.TimeoutExpired:
        return 124, None, None, {}, "TIMEOUT", ""
    combined = proc.stdout + proc.stderr
    ran = re.search(r"plan-rr: ran (\S+)", combined)
    receipt = None
    for line in proc.stdout.splitlines():
        if line.startswith("{"):
            try:
                receipt = json.loads(line)
            except json.JSONDecodeError:
                pass
    stdout = ""
    if receipt and receipt.get("logs"):
        p = Path(receipt["logs"]) / "stdout"
        if p.exists():
            stdout = p.read_text(encoding="utf-8")
    lane = ran.group(1) if ran else (receipt or {}).get("plan")
    model = (receipt or {}).get("model")
    raw = (receipt or {}).get("tokens") or {}
    tokens = {str(k): int(v) for k, v in raw.items() if isinstance(v, (int, float)) and not isinstance(v, bool)}
    return proc.returncode, lane, model, tokens, stdout, proc.stderr[-600:]


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--arm", required=True, choices=sorted(ARMS))
    ap.add_argument("--run-dir", required=True, help="Off-repo folder with probes_exp13.jsonl / batches_exp13.json")
    ap.add_argument("--export-csv", default="")
    ap.add_argument("--confirm-plan-spend", action="store_true")
    ap.add_argument("--max-batches", type=int, default=10**9)
    ap.add_argument("--only-batch-prefix", default="")
    ap.add_argument("--shard-idx", type=int, default=0)
    ap.add_argument("--num-shards", type=int, default=1)
    ap.add_argument("--merge-shards", type=int, default=0)
    args = ap.parse_args()

    cfg = ARMS[args.arm]
    C.assert_no_banned(args.arm, cfg["model_id"], *cfg["lanes"])
    run_dir = Path(args.run_dir).expanduser()
    C.assert_out_outside_repo(run_dir)
    rubric = C.load_rubric()
    byid, batches, _ = C.load_plan(run_dir)
    batch_map = {b["batch_id"]: b for b in batches}
    out = run_dir / "judges" / args.arm
    out.mkdir(parents=True, exist_ok=True)
    main_f = out / "scores.jsonl"

    if args.merge_shards:
        merged: dict[str, dict[str, Any]] = {}
        for src in [main_f] + [out / f"scores_shard{i}.jsonl" for i in range(args.merge_shards)]:
            merged.update(C.valid_records(src, batch_map))
        main_f.write_text("".join(json.dumps(merged[b]) + "\n" for b in batch_map if b in merged), encoding="utf-8")
        if args.export_csv:
            n = C.export_public_csv(merged, batches, byid, Path(args.export_csv))
            print(f"[{args.arm}] merged {len(merged)}/{len(batches)} batches; exported {n} scores")
        return
    if not args.confirm_plan_spend:
        raise SystemExit("Refusing to invoke judge CLIs without --confirm-plan-spend")

    sharded = args.num_shards > 1
    resf = out / (f"scores_shard{args.shard_idx}.jsonl" if sharded else "scores.jsonl")
    events_f = out / (f"events_shard{args.shard_idx}.jsonl" if sharded else "events.jsonl")
    ws = out / (f"ws_shard{args.shard_idx}" if sharded else "ws")
    ws.mkdir(parents=True, exist_ok=True)
    done = C.valid_records(resf, batch_map)
    done.update(C.valid_records(main_f, batch_map))
    skip = plan_rr_skip_list() if cfg["backend"] == "plan_rr_claude" else ""
    dead_lanes: set[str] = set()

    def log_event(ev: dict[str, Any]) -> None:
        with events_f.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps({"t": time.strftime("%Y-%m-%dT%H:%M:%S%z"), **ev}) + "\n")

    n_run = 0
    for idx, b in enumerate(batches):
        if sharded and idx % args.num_shards != args.shard_idx:
            continue
        bid = b["batch_id"]
        if bid in done or (args.only_batch_prefix and not bid.startswith(args.only_batch_prefix)):
            continue
        if n_run >= args.max_batches:
            break
        prompt = C.build_prompt(rubric, [byid[p]["text"] for p in b["probe_ids"]])
        prompt_path = out / f"prompt_{bid}_shard{args.shard_idx}.md"
        prompt_path.write_text(prompt, encoding="utf-8")
        scores: dict[int, int] = {}
        meta: dict[str, Any] = {}
        raw = ""
        refused = False
        try:
            for attempt in (1, 2, 3):
                if cfg["backend"] == "codex_direct":
                    lane = None
                    usage = None
                    for cand in cfg["lanes"]:
                        if cand in dead_lanes:
                            continue
                        try:
                            usage = codex_gate(cand)
                            lane = cand
                            break
                        except LaneStop as exc:
                            log_event({"batch_id": bid, "lane_stop": str(exc)})
                            print(f"[{args.arm}] {exc}", file=sys.stderr, flush=True)
                            dead_lanes.add(cand)
                    if lane is None:
                        raise LaneStop("all allowlisted Codex lanes at the 80% guardrail or unavailable")
                    rc, raw, tokens = call_codex(prompt, ws, lane, cfg)
                    model = cfg["model_id"]
                    if rc != 0 and USAGE_LIMIT_RE.search(raw[-3000:]):
                        dead_lanes.add(lane)
                        log_event({"batch_id": bid, "lane_stop": f"{lane}: usage-limit message", "rc": rc})
                        continue
                else:
                    lane = model = None
                    usage = None
                    for _wait in range(40):
                        rc, lane, model, tokens, raw, err_tail = call_plan_rr_claude(prompt_path, ws, skip)
                        if lane is not None:
                            break
                        log_event({"batch_id": bid, "no_route": err_tail[-300:], "rc": rc})
                        print(f"[{args.arm}] no route yet (rc={rc}), sleeping 60s", file=sys.stderr, flush=True)
                        time.sleep(60)
                    if lane is None:
                        raise LaneStop("plan-rr found no allowlisted Claude lane for 40 minutes (80% guardrail or pause)")
                    if lane not in CLAUDE_ALLOW or model not in (None, cfg["model_id"]):
                        raise SystemExit(f"Refusing out-of-allowlist runtime lane/model: {lane} / {model}")
                C.assert_no_banned(lane, model)
                scores = C.parse_scores(C.parse_text(raw), len(b["probe_ids"]))
                refused = bool(not scores and REFUSAL_RE.search(raw[-4000:]))
                meta = {"lane": lane, "model": model, "tokens": tokens, "attempt": attempt, "rc": rc, "usage_at_launch": usage}
                log_event({"batch_id": bid, "attempt": attempt, "lane": lane, "rc": rc, "parsed": len(scores), "refusal": refused})
                if len(scores) == len(b["probe_ids"]):
                    break
                print(f"[{args.arm}] {bid} attempt {attempt} parsed {len(scores)}/{len(b['probe_ids'])}", file=sys.stderr, flush=True)
        except LaneStop as exc:
            prompt_path.unlink(missing_ok=True)
            log_event({"batch_id": bid, "halt": str(exc)})
            print(f"[{args.arm}] HALT at {bid}: {exc}", file=sys.stderr, flush=True)
            break
        prompt_path.unlink(missing_ok=True)
        if len(scores) == len(b["probe_ids"]):
            rec = {
                "arm": args.arm, "batch_id": bid, "condition": b["condition"], "order": b["order"],
                "rubric_sha256": C.RUBRIC_SHA256, "probe_ids": b["probe_ids"],
                "scores": {b["probe_ids"][s - 1]: v for s, v in scores.items()}, **meta,
            }
            with resf.open("a", encoding="utf-8") as fh:
                fh.write(json.dumps(rec) + "\n")
            done[bid] = rec
            print(f"[{args.arm}] {bid} OK lane={meta['lane']} attempt={meta['attempt']} ({len(done)} done)", flush=True)
        else:
            (out / f"fail_{bid}.txt").write_text(
                f"rc={meta.get('rc')} lane={meta.get('lane')} refused={refused} parsed={scores}\nraw_tail=\n{raw[-1500:]}\n", encoding="utf-8"
            )
            print(f"[{args.arm}] {bid} INCOMPLETE ({len(scores)}/{len(b['probe_ids'])}) refused={refused}", file=sys.stderr, flush=True)
        n_run += 1

    if args.export_csv and not sharded:
        n = C.export_public_csv(done, batches, byid, Path(args.export_csv))
        print(f"[{args.arm}] exported {n} scores to {args.export_csv}")


if __name__ == "__main__":
    main()
