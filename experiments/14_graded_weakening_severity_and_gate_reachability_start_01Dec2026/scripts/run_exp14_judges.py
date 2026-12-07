#!/usr/bin/env python3
"""Experiment 14 frontier judge runner on included subscription lanes ($0.00 extra), 2026-12-01.

Configurations = model arm x condition:
  astra_codex   : gpt-6-astra, reasoning effort medium, Codex CLI `exec --sandbox read-only`, called directly
                  (Exp 10 call_codex_vals pattern) on lane vals-codex (profile ~/.codex-vals-skampere1, the lane's
                  skampere1 host profile; ~/.codex-vals has no sign-in here). stanford-codex (~/.codex-stanford) is
                  used only as the PREREG fallback when vals-codex is gated. 80% guardrail self-enforced: before
                  every call the lane's native usage read (codex-usage.py) must show the expected account, no
                  credits, ordinary usage allowed and every window < 80%; otherwise the arm pauses until reset.
  opus55_claude : claude-opus-5-5, default effort, Claude Code CLI via `plan-rr --experiment` with a dynamic
                  --skip of every lane in `plan-rr --experiment --order` outside vals-claude-opus,stanford-claude
                  (plan-rr's own 80% gate applies). The model actually run is read from the stream-json init event.
Conditions: H1_SINGLE (RUBRIC_H1_EXP10, rot_0 only, 106 calls) and ENTAIL_MED3 (RUBRIC_ENTAIL_GATE, rot_0..rot_2,
318 calls, ordered rot_0 for all batches, then rot_1, then rot_2). Up to 3 attempts per call.
Guards: refuses --out inside the repo, hard-bans agy / llama / pi: in any lane or model, scrubs the 5 API keys from
every child environment, re-checks every prompt's SHA-256 against the build plan.
"""
from __future__ import annotations

import argparse
import calendar
import fcntl
import json
import re
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
import exp14_common as C  # noqa: E402

HOME = Path.home()
CODEX_LANES = {
    "vals-codex": {"home": HOME / ".codex-vals-skampere1", "account": "brando@vals.ai", "lock": "vals-codex.lock"},
    "stanford-codex": {"home": HOME / ".codex-stanford", "account": "brando9@stanford.edu", "lock": "stanford-codex-exp14.lock"},
}
CLAUDE_ALLOW = ("vals-claude-opus", "stanford-claude")
STATE_DIR = HOME / ".local/state/plan-router"
USAGE_LIMIT_RE = re.compile(r"usage limit|rate limit|hit your limit|quota|too many requests|429", re.IGNORECASE)
MAX_PAUSE_S = 6 * 3600  # one pause may wait at most 6 h for a window reset; then the arm halts (partial)

ARMS = {
    "astra_codex": {
        "backend": "codex_direct",
        "model_id": "gpt-6-astra",
        "effort": "medium",
        "lanes": ["vals-codex", "stanford-codex"],
        "harness": "Codex CLI exec --sandbox read-only --ignore-user-config, model_reasoning_effort=medium (direct)",
    },
    "opus55_claude": {
        "backend": "plan_rr_claude",
        "model_id": "claude-opus-5-5",
        "effort": "default",
        "lanes": list(CLAUDE_ALLOW),
        "harness": "Claude Code CLI via plan-rr --experiment (router argv -p --model claude-opus-5-5 --max-turns 8 --output-format stream-json)",
    },
}
COND_SHORT = {"H1_SINGLE": "h1single", "ENTAIL_MED3": "entailmed3"}


def config_name(arm: str, condition: str) -> str:
    return f"{arm}_{COND_SHORT[condition]}"


class LaneStop(Exception):
    def __init__(self, msg: str, until: float | None = None):
        super().__init__(msg)
        self.until = until


def codex_usage(lane: str) -> dict[str, Any]:
    cfg = CODEX_LANES[lane]
    proc = subprocess.run(
        [sys.executable, str(HOME / ".local/bin/codex-usage.py"), "--home", str(cfg["home"])],
        capture_output=True, text=True, timeout=90, env=C.scrubbed_env(),
    )
    lines = proc.stdout.strip().splitlines()
    if proc.returncode != 0 or not lines:
        raise LaneStop(f"{lane}: usage read failed (rc={proc.returncode})", time.time() + 600)
    return json.loads(lines[-1])


def codex_gate(lane: str) -> dict[str, Any]:
    d = codex_usage(lane)
    now = time.time()
    if d.get("account") != CODEX_LANES[lane]["account"]:
        raise LaneStop(f"{lane}: unexpected account")
    credits = d.get("credits") or {}
    if credits.get("hasCredits") is not False or credits.get("unlimited") is not False:
        raise LaneStop(f"{lane}: cannot rule out usage credits")
    windows = {w: d.get(w) for w in ("primary", "secondary") if d.get(w)}
    if not windows:
        raise LaneStop(f"{lane}: no readable usage window", now + 600)
    until = None
    for w, row in windows.items():
        if row["usedPercent"] >= 80 and row["resetsAt"] > now:
            until = max(until or 0, row["resetsAt"])
    if d.get("ordinaryUsageAllowed") is False or d.get("rateLimitReachedType"):
        raise LaneStop(f"{lane}: ordinary usage not allowed / limit reached", until or now + 1800)
    if until:
        raise LaneStop(f"{lane}: a window is >= 80% until {time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime(until))}", until)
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
                                  env=C.scrubbed_env({"CODEX_HOME": str(home)}), timeout=900)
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
    lanes: list[str] = []
    for line in proc.stdout.splitlines()[1:]:
        tok = line.split()
        if tok and tok[0] not in lanes:
            lanes.append(tok[0])
    if not lanes or not all(a in lanes for a in CLAUDE_ALLOW):
        raise SystemExit(f"plan-rr --order did not list the allowlisted Claude lanes: {lanes}")
    return ",".join(ln for ln in lanes if ln not in CLAUDE_ALLOW)


def stream_model(stdout: str) -> str | None:
    for line in stdout.splitlines():
        try:
            ev = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(ev, dict) and ev.get("type") == "system" and ev.get("subtype") == "init" and ev.get("model"):
            return str(ev["model"])
    return None


def call_plan_rr_claude(prompt_path: Path, ws: Path, skip: str) -> tuple[int, str | None, str | None, dict[str, int], str, str]:
    try:
        proc = subprocess.run(
            ["plan-rr", "--experiment", "--prompt-file", str(prompt_path), "--workspace", str(ws), "--skip", skip],
            input="", capture_output=True, text=True, timeout=1500, env=C.scrubbed_env(),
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
    model = stream_model(stdout) or (receipt or {}).get("model")
    raw = (receipt or {}).get("tokens") or {}
    tokens = {str(k): int(v) for k, v in raw.items() if isinstance(v, (int, float)) and not isinstance(v, bool)}
    return proc.returncode, lane, model, tokens, stdout, proc.stderr[-800:]


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--arm", required=True, choices=sorted(ARMS))
    ap.add_argument("--condition", required=True, choices=C.CONDITIONS)
    ap.add_argument("--run-dir", type=Path, default=C.RUN_DIR_DEFAULT)
    ap.add_argument("--export-csv", default="")
    ap.add_argument("--confirm-plan-spend", action="store_true")
    ap.add_argument("--max-calls", type=int, default=10**9)
    ap.add_argument("--only-call", default="", help="Run exactly this call_id (smoke batch)")
    ap.add_argument("--tag", default="", help="Output subfolder suffix (e.g. smoke)")
    ap.add_argument("--export-only", action="store_true")
    args = ap.parse_args()

    cfg = ARMS[args.arm]
    C.assert_no_banned(args.arm, cfg["model_id"], *cfg["lanes"])
    C.assert_out_outside_repo(args.run_dir)
    rubrics = C.load_rubrics()
    rsha = C.rubric_sha(rubrics[args.condition])
    byid, batches, plan = C.load_plan(args.run_dir)
    if plan["rubric_sha256"][args.condition] != rsha:
        raise SystemExit("Rubric changed since build")
    calls = C.calls_for(args.condition, batches)
    call_map = {c["call_id"]: c for c in calls}
    name = config_name(args.arm, args.condition) + (f"_{args.tag}" if args.tag else "")
    out = args.run_dir / "judges" / name
    out.mkdir(parents=True, exist_ok=True)
    resf = out / "scores.jsonl"
    events_f = out / "events.jsonl"
    done = C.valid_records(resf, call_map, rsha)

    if args.export_only:
        n = C.export_public_csv(done, calls, byid, Path(args.export_csv))
        print(f"[{name}] exported {n} scores from {len(done)}/{len(calls)} calls")
        return
    if not args.confirm_plan_spend:
        raise SystemExit("Refusing to invoke judge CLIs without --confirm-plan-spend")

    ws = out / "ws"
    ws.mkdir(parents=True, exist_ok=True)
    skip = plan_rr_skip_list() if cfg["backend"] == "plan_rr_claude" else ""
    cooldown: dict[str, float] = {}
    strikes: dict[str, int] = {}

    def log_event(ev: dict[str, Any]) -> None:
        with events_f.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps({"t": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "config": name, **ev}) + "\n")

    log_event({"start": True, "n_done": len(done), "n_calls": len(calls), "skip": skip})
    n_run = 0
    halted = None
    for c in calls:
        cid = c["call_id"]
        if cid in done or (args.only_call and cid != args.only_call):
            continue
        if n_run >= args.max_calls:
            break
        prompt_path = args.run_dir / "prompts" / args.condition / f"{cid}.md"
        prompt = prompt_path.read_text(encoding="utf-8")
        if C.sha256_text(prompt) != plan["prompt_sha256"][args.condition][cid]:
            raise SystemExit(f"Prompt sha mismatch for {cid}")
        n_items = len(c["probe_ids"])
        scores: dict[int, int] = {}
        meta: dict[str, Any] = {}
        raw = ""
        try:
            attempt = 0
            n_throttle = 0
            while attempt < 3:
                attempt += 1
                usage = None
                tool_uses = None
                if cfg["backend"] == "codex_direct":
                    lane = None
                    pause_start = time.time()
                    while lane is None:
                        soonest = None
                        for cand in cfg["lanes"]:
                            if cooldown.get(cand, 0) > time.time():
                                soonest = cooldown[cand] if soonest is None else min(soonest, cooldown[cand])
                                continue
                            try:
                                usage = codex_gate(cand)
                                lane = cand
                                break
                            except LaneStop as exc:
                                log_event({"call_id": cid, "lane_gate": str(exc)})
                                if exc.until:
                                    soonest = exc.until if soonest is None else min(soonest, exc.until)
                        if lane is None:
                            if soonest is None or soonest - pause_start > MAX_PAUSE_S:
                                raise LaneStop("all allowlisted Codex lanes gated (80% guardrail / 429 cooldown / no entitlement) beyond the pause cap")
                            wait = max(60.0, min(soonest - time.time() + 60, 1800.0))
                            log_event({"call_id": cid, "pause_80pct": True, "sleep_s": round(wait)})
                            print(f"[{name}] PAUSE (80% guardrail or 429 cooldown on every lane) sleeping {wait:.0f}s", file=sys.stderr, flush=True)
                            time.sleep(wait)
                    rc, raw, tokens = call_codex(prompt, ws, lane, cfg)
                    model = cfg["model_id"]
                    if rc != 0 and USAGE_LIMIT_RE.search(raw[-3000:]):
                        # HTTP 429 / usage-limit: not a judge failure. Cool the lane down (2 min, doubling, cap 10 min),
                        # do not consume an attempt, and retry on the next eligible allowlisted lane.
                        strikes[lane] = strikes.get(lane, 0) + 1
                        cd = min(120 * 2 ** (strikes[lane] - 1), 600)
                        cooldown[lane] = time.time() + cd
                        msg = re.findall(r'"message":"([^"]{0,160})', raw)
                        log_event({"call_id": cid, "throttle": lane, "rc": rc, "cooldown_s": cd, "msg": (msg[-1] if msg else raw[-160:])})
                        print(f"[{name}] {cid} {lane} throttled (429/limit); cooldown {cd}s", file=sys.stderr, flush=True)
                        attempt -= 1  # a throttle does not consume one of the 3 attempts
                        n_throttle += 1
                        if n_throttle > 30:
                            raise LaneStop("more than 30 throttle events (429 / usage limit) on one call")
                        continue
                    strikes[lane] = 0
                else:
                    lane = model = None
                    wait_start = time.time()
                    while True:
                        rc, lane, model, tokens, raw, err_tail = call_plan_rr_claude(prompt_path, ws, skip)
                        if lane is not None:
                            break
                        # plan-rr found no allowlisted lane (80% guardrail, five-hour limit, or attestation pause).
                        until = [calendar.timegm(time.strptime(u[:19], "%Y-%m-%dT%H:%M:%S"))
                                 for u in re.findall(r"until (\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d)", err_tail)]
                        wait = min(max(120.0, (min(until) - time.time() + 90) if until else 600.0), 1800.0)
                        if time.time() + wait - wait_start > MAX_PAUSE_S:
                            raise LaneStop("plan-rr found no allowlisted Claude lane within the 6 h pause cap (80% guardrail / limit)")
                        log_event({"call_id": cid, "no_route": err_tail[-300:], "rc": rc, "pause_80pct": True, "sleep_s": round(wait)})
                        print(f"[{name}] no route (rc={rc}); plan-rr guardrail/limit; sleeping {wait:.0f}s", file=sys.stderr, flush=True)
                        time.sleep(wait)
                    if lane not in CLAUDE_ALLOW:
                        raise SystemExit(f"Refusing out-of-allowlist runtime lane: {lane}")
                    if model is not None and not str(model).startswith(cfg["model_id"]):
                        raise SystemExit(f"Refusing unexpected runtime model {model} (want {cfg['model_id']})")
                    tool_uses = C.count_tool_uses(raw)
                C.assert_no_banned(lane, model)
                scores = C.parse_scores(C.parse_text(raw), n_items)
                meta = {"lane": lane, "model": model, "tokens": tokens, "attempt": attempt, "rc": rc,
                        "usage_at_launch": usage, "tool_uses": tool_uses}
                log_event({"call_id": cid, "attempt": attempt, "lane": lane, "model": model, "rc": rc,
                           "parsed": len(scores), "tool_uses": tool_uses})
                if len(scores) == n_items:
                    break
                print(f"[{name}] {cid} attempt {attempt} parsed {len(scores)}/{n_items}", file=sys.stderr, flush=True)
        except LaneStop as exc:
            halted = str(exc)
            log_event({"call_id": cid, "halt": halted})
            print(f"[{name}] HALT at {cid}: {exc}", file=sys.stderr, flush=True)
            break
        if len(scores) == n_items:
            rec = {
                "config": name, "call_id": cid, "batch_id": c["batch_id"], "rot": c["rot"], "condition": c["condition"],
                "rubric_sha256": rsha, "probe_ids": c["probe_ids"],
                "scores": {c["probe_ids"][s - 1]: v for s, v in scores.items()}, **meta,
            }
            with resf.open("a", encoding="utf-8") as fh:
                fh.write(json.dumps(rec) + "\n")
            done[cid] = rec
            print(f"[{name}] {cid} OK lane={meta['lane']} attempt={meta['attempt']} ({len(done)}/{len(calls)})", flush=True)
        else:
            log_event({"call_id": cid, "failed_after_3": True})
            (out / f"fail_{cid}.txt").write_text(
                f"rc={meta.get('rc')} lane={meta.get('lane')} parsed={scores}\nraw_tail=\n{raw[-1500:]}\n", encoding="utf-8"
            )
            print(f"[{name}] {cid} FAILED after 3 attempts ({len(scores)}/{n_items})", file=sys.stderr, flush=True)
        n_run += 1

    log_event({"end": True, "n_done": len(done), "n_calls": len(calls), "halt": halted})
    if args.export_csv:
        n = C.export_public_csv(done, calls, byid, Path(args.export_csv))
        print(f"[{name}] exported {n} scores from {len(done)}/{len(calls)} calls to {args.export_csv}")


if __name__ == "__main__":
    main()
