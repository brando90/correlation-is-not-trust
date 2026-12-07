#!/usr/bin/env python3
"""Experiment 15 frontier subscription judge runner (K <= 3 plan, 2026-12-01).

Routes (as in the Exp 10 runner `run_prospective_judges.py`; $0.00 extra spend):
  astra_codex_k3   : gpt-6-astra, Codex CLI `codex exec --sandbox read-only`, effort medium,
                     DIRECT call on the vals-codex lane (CODEX_HOME=~/.codex-vals-skampere1,
                     the home plan-rr itself maps to vals-codex on skampere1). Self-enforced
                     guardrail: codex-usage.py read before every batch; stop at >= 80% on any
                     window, rate-limit flag, or ordinaryUsageAllowed=false. Holds plan-rr's
                     vals-codex.lock during each call (one job at a time on that profile).
  opus55_claude_k3 : claude-opus-5-5 via `plan-rr --experiment` restricted to
                     vals-claude-opus,stanford-claude (skip list built from the live
                     `plan-rr --order`, so pi:*, personal-*, agy and every other lane are
                     skipped). plan-rr enforces the 80% five-hour guardrail.
  grok47_cli_k3    : grok-4.7, Grok CLI `--no-plan --disable-web-search --tools '' --max-turns 1`,
                     effort medium, DIRECT call on personal-grok (~/.grok session). Stops at the
                     provider's usage-limit message.
API keys (OPENAI/ANTHROPIC/GEMINI/XAI/GROK) are scrubbed from every child env. Any lane or
model containing agy, llama or pi: aborts the run.
"""
from __future__ import annotations

import argparse
import fcntl
import hashlib
import importlib.util
import json
import os
import re
import subprocess
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
import repack_k3_latin as R  # noqa: E402

EXP_DIR = Path(__file__).resolve().parents[1]
REPO_ROOT = EXP_DIR.parents[1]
EXP10_RUNNER = REPO_ROOT / "experiments/10_prospective_zero_exposure_multi_property_and_order_invariance/scripts/run_prospective_judges.py"


def _load_exp10() -> Any:
    spec = importlib.util.spec_from_file_location("exp10_runner", EXP10_RUNNER)
    mod = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(mod)
    return mod


exp10 = _load_exp10()
assert exp10.RUBRIC_H1_EXP10 == R.RUBRIC_H1_EXP10, "Exp 10 runner rubric differs from the PREREG fence"

H = os.path.expanduser("~")
BANNED_TOKENS = ("agy", "llama", "pi:")
SCRUB_ENV_KEYS = ("OPENAI_API_KEY", "ANTHROPIC_API_KEY", "GEMINI_API_KEY", "XAI_API_KEY", "GROK_API_KEY")
STATE_DIR = H + "/.local/state/plan-router"
VALS_CODEX_LOCK = STATE_DIR + "/vals-codex.lock"
GUARD_PCT = 80.0
LIMIT_PATTERNS = re.compile(r"usage limit|rate.?limit|reached your|quota|additional usage|insufficient credits|out of credits|upgrade", re.IGNORECASE)

CONFIGS: dict[str, dict[str, Any]] = {
    "astra_codex_k3": {
        "backend": "codex", "model_id": "gpt-6-astra", "effort": "medium", "lane": "vals-codex",
        "codex_home": H + "/.codex-vals-skampere1",
        "harness": "Codex CLI (codex exec --sandbox read-only --skip-git-repo-check --json, model_reasoning_effort=medium), direct call",
    },
    "opus55_claude_k3": {
        "backend": "plan_rr_claude", "model_id": "claude-opus-5-5", "effort": "default",
        "lanes": ["vals-claude-opus", "stanford-claude"],
        "harness": "Claude Code CLI via plan-rr --experiment (router lane argv: claude -p --permission-mode bypassPermissions --model claude-opus-5-5 --max-turns 8 --output-format stream-json)",
    },
    "grok47_cli_k3": {
        "backend": "grok", "model_id": "grok-4.7", "effort": "medium", "lane": "personal-grok",
        "harness": "Grok CLI (--no-plan --disable-web-search --tools '' --max-turns 1 --reasoning-effort medium --no-memory --no-subagents --output-format json), direct call",
    },
}


def scrubbed_env(extra: dict[str, str] | None = None) -> dict[str, str]:
    env = {k: v for k, v in os.environ.items() if k not in SCRUB_ENV_KEYS}
    if extra:
        env.update(extra)
    return env


def assert_not_banned(*fields: Any) -> None:
    for f in fields:
        low = str(f or "").lower()
        for b in BANNED_TOKENS:
            if b in low:
                raise SystemExit(f"Refusing banned token {b!r} in {f!r}")


def plan_rr_skip(allowed: list[str]) -> str:
    """Every lane printed by `plan-rr --order` (all difficulties) except the allowed ones."""
    lanes: set[str] = set()
    for diff in ("light", "medium", "heavy"):
        out = subprocess.run(["plan-rr", "--order", "--difficulty", diff], capture_output=True, text=True, env=scrubbed_env()).stdout
        for line in out.splitlines()[1:]:
            if line.strip():
                lanes.add(line.split()[0])
    lanes |= set(exp10.ALL_PLAN_RR_LANES) | {"personal-agy", "personal-grok", "personal-cursor", "native:grok", "native:cursor"}
    skip = sorted(l for l in lanes if l not in allowed)
    for a in allowed:
        assert a not in skip
    return ",".join(skip)


def codex_usage(home: str) -> dict[str, Any]:
    r = subprocess.run([sys.executable, H + "/.local/bin/codex-usage.py", "--home", home], capture_output=True, text=True, timeout=60, env=scrubbed_env())
    return json.loads(r.stdout.strip().splitlines()[-1])


def codex_guard(home: str) -> tuple[bool, str, dict[str, Any]]:
    try:
        u = codex_usage(home)
    except Exception as e:  # unreadable -> cannot confirm the guardrail
        return False, f"usage unreadable: {type(e).__name__}", {}
    used = [u[w]["usedPercent"] for w in ("primary", "secondary") if u.get(w)]
    if (u.get("credits") or {}).get("hasCredits"):
        return False, "account has credits (could bill)", u
    if u.get("ordinaryUsageAllowed") is False or u.get("rateLimitReachedType"):
        return False, "rate limit reached / ordinary usage not allowed", u
    if used and max(used) >= GUARD_PCT:
        return False, f"usage {max(used)}% >= {GUARD_PCT}%", u
    return True, f"usage max {max(used) if used else 'n/a'}%", u


def call_codex(prompt: str, ws: Path, cfg: dict[str, Any]) -> tuple[int, str, str, dict[str, int], str]:
    cmd = ["codex", "exec", "--sandbox", "read-only", "--skip-git-repo-check", "--json", "-m", cfg["model_id"],
           "-c", f'model_reasoning_effort="{cfg["effort"]}"', "-"]
    with open(VALS_CODEX_LOCK, "a") as lockf:
        fcntl.flock(lockf, fcntl.LOCK_EX)
        try:
            proc = subprocess.run(cmd, input=prompt, capture_output=True, text=True, cwd=str(ws),
                                  env=scrubbed_env({"CODEX_HOME": cfg["codex_home"]}), timeout=600)
        except subprocess.TimeoutExpired:
            return 124, cfg["lane"], cfg["model_id"], {}, "TIMEOUT"
        finally:
            fcntl.flock(lockf, fcntl.LOCK_UN)
    tokens: dict[str, int] = {}
    model = cfg["model_id"]
    for line in proc.stdout.splitlines():
        try:
            ev = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(ev, dict) and ev.get("type") == "turn.completed" and isinstance(ev.get("usage"), dict):
            tokens = {str(k): int(v) for k, v in ev["usage"].items() if isinstance(v, (int, float)) and not isinstance(v, bool)}
    return proc.returncode, cfg["lane"], model, tokens, proc.stdout + ("\n" + proc.stderr[-2000:] if proc.returncode else "")


def call_grok(prompt_path: Path, ws: Path, cfg: dict[str, Any]) -> tuple[int, str, str, dict[str, int], str]:
    cmd = ["grok", "--output-format", "json", "-m", cfg["model_id"], "--reasoning-effort", cfg["effort"], "--max-turns", "1",
           "--tools", "", "--no-plan", "--disable-web-search", "--no-memory", "--no-subagents", "--cwd", str(ws),
           "--prompt-file", str(prompt_path)]
    try:
        proc = subprocess.run(cmd, input="", capture_output=True, text=True, cwd=str(ws), env=scrubbed_env(), timeout=600)
    except subprocess.TimeoutExpired:
        return 124, cfg["lane"], cfg["model_id"], {}, "TIMEOUT"
    return proc.returncode, cfg["lane"], cfg["model_id"], {}, proc.stdout + ("\n" + proc.stderr if not proc.stdout.strip() else "")


def call_plan_rr_claude(prompt_path: Path, ws: Path, cfg: dict[str, Any], skip: str) -> tuple[int, str | None, str | None, dict[str, int], str, int]:
    try:
        proc = subprocess.run(["plan-rr", "--experiment", "--prompt-file", str(prompt_path), "--workspace", str(ws), "--skip", skip],
                              input="", capture_output=True, text=True, timeout=1200, env=scrubbed_env())
    except subprocess.TimeoutExpired:
        return 124, None, None, {}, "TIMEOUT", 0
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
    n_tool_use = 0
    for line in stdout.splitlines():
        try:
            ev = json.loads(line)
        except json.JSONDecodeError:
            continue
        msg = ev.get("message") if isinstance(ev, dict) else None
        if isinstance(msg, dict) and isinstance(msg.get("content"), list):
            n_tool_use += sum(1 for c in msg["content"] if isinstance(c, dict) and c.get("type") == "tool_use")
    lane = ran.group(1) if ran else (receipt or {}).get("plan")
    model = (receipt or {}).get("model")
    raw = (receipt or {}).get("tokens") or {}
    tokens = {str(k): int(v) for k, v in raw.items() if isinstance(v, (int, float)) and not isinstance(v, bool)}
    return proc.returncode, lane, model, tokens, stdout if stdout else combined[-3000:], n_tool_use


class Arm:
    def __init__(self, config: str, out: Path, plan: dict[str, Any], byid: dict[str, Any]):
        self.config = config
        self.cfg = CONFIGS[config]
        self.out = out
        self.byid = byid
        self.batches = plan["batches"]
        self.bmap = {b["batch_id"]: b for b in self.batches}
        self.resf = out / f"scores_{config}.jsonl"
        self.events = out / f"events_{config}.jsonl"
        self.lock = threading.Lock()
        self.stop_reason: str | None = None
        self.skip = plan_rr_skip(self.cfg["lanes"]) if self.cfg["backend"] == "plan_rr_claude" else ""

    def log(self, **kw: Any) -> None:
        kw["t"] = time.strftime("%Y-%m-%dT%H:%M:%S%z")
        with self.lock, self.events.open("a") as f:
            f.write(json.dumps(kw) + "\n")

    def done(self) -> dict[str, dict[str, Any]]:
        out: dict[str, dict[str, Any]] = {}
        if not self.resf.exists():
            return out
        for line in self.resf.read_text().splitlines():
            if not line.strip():
                continue
            rec = json.loads(line)
            b = self.bmap.get(rec.get("batch_id"))
            if not b or rec.get("rubric_sha256") != R.RUBRIC_SHA256 or rec.get("probe_ids") != b["probe_ids"]:
                continue
            sc = rec.get("scores")
            if not isinstance(sc, dict) or set(sc) != set(b["probe_ids"]) or not all(exp10._is_valid_score_0_5(v) for v in sc.values()):
                continue
            out[rec["batch_id"]] = rec
        return out

    def guard(self) -> bool:
        if self.stop_reason:
            return False
        if self.cfg["backend"] == "codex":
            ok, why, u = codex_guard(self.cfg["codex_home"])
            if not ok:
                self.stop_reason = f"codex guardrail: {why}"
                self.log(event="guard_stop", reason=why, usage={k: u.get(k) for k in ("plan", "primary", "secondary", "ordinaryUsageAllowed", "rateLimitReachedType")})
                return False
        return True

    def run_batch(self, b: dict[str, Any], wsname: str) -> bool:
        if not self.guard():
            return False
        ws = self.out / f"ws_{self.config}_{wsname}"
        ws.mkdir(parents=True, exist_ok=True)
        prompt = R.build_prompt(b["probe_ids"], self.byid)
        ppath = self.out / f"prompt_{self.config}_{b['batch_id']}.md"
        ppath.write_text(prompt, encoding="utf-8")
        scores: dict[int, int] = {}
        meta: dict[str, Any] = {}
        raw = ""
        try:
            for attempt in (1, 2, 3):
                if self.stop_reason:
                    break
                n_tool = 0
                if self.cfg["backend"] == "codex":
                    rc, lane, model, tokens, raw = call_codex(prompt, ws, self.cfg)
                elif self.cfg["backend"] == "grok":
                    rc, lane, model, tokens, raw = call_grok(ppath, ws, self.cfg)
                else:
                    lane = None
                    for _w in range(20):
                        rc, lane, model, tokens, raw, n_tool = call_plan_rr_claude(ppath, ws, self.cfg, self.skip)
                        if lane is not None:
                            break
                        self.log(event="no_route", batch_id=b["batch_id"], rc=rc, tail=raw[-300:])
                        time.sleep(60)
                    if lane is None:
                        self.stop_reason = "plan-rr: no route (allowed Claude lanes paused/over guardrail)"
                        break
                    if lane not in self.cfg["lanes"] or model != self.cfg["model_id"]:
                        self.stop_reason = f"unexpected lane/model {lane}/{model}"
                        self.log(event="route_violation", batch_id=b["batch_id"], lane=lane, model=model)
                        break
                assert_not_banned(lane, model)
                scores = exp10.parse_scores(exp10.parse_text(raw), len(b["probe_ids"]))
                meta = {"lane": lane, "model": model, "tokens": tokens, "attempt": attempt, "rc": rc, "n_tool_use": n_tool}
                if len(scores) == len(b["probe_ids"]):
                    break
                self.log(event="attempt_fail", batch_id=b["batch_id"], attempt=attempt, rc=rc, parsed=len(scores), lane=lane, tail=raw[-400:])
                if self.cfg["backend"] in ("grok", "codex") and LIMIT_PATTERNS.search(raw[-3000:] if raw else ""):
                    self.stop_reason = f"provider usage-limit message on {b['batch_id']}"
                    break
        finally:
            ppath.unlink(missing_ok=True)
        if len(scores) == len(b["probe_ids"]):
            rec = {"config": self.config, "batch_id": b["batch_id"], "condition": b["condition"], "order": b["order"],
                   "rubric_sha256": R.RUBRIC_SHA256, "probe_ids": b["probe_ids"],
                   "scores": {b["probe_ids"][s - 1]: v for s, v in scores.items()}, **meta,
                   "finished_at": time.strftime("%Y-%m-%dT%H:%M:%S%z")}
            with self.lock, self.resf.open("a") as f:
                f.write(json.dumps(rec) + "\n")
            return True
        (self.out / f"fail_{self.config}_{b['batch_id']}.txt").write_text(f"meta={json.dumps(meta)}\nraw_tail=\n{raw[-1500:]}\n")
        return False


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--config", required=True, choices=sorted(CONFIGS))
    ap.add_argument("--probes", required=True)
    ap.add_argument("--plan", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--workers", type=int, default=1)
    ap.add_argument("--smoke", action="store_true", help="run exactly one K=3 batch (CRIT_TR_000) through the route")
    ap.add_argument("--only-prefix", default="")
    ap.add_argument("--max-batches", type=int, default=10**9)
    ap.add_argument("--export-csv", default="")
    ap.add_argument("--confirm-plan-spend", action="store_true")
    args = ap.parse_args()
    for k in SCRUB_ENV_KEYS:
        os.environ.pop(k, None)
    cfg = CONFIGS[args.config]
    assert_not_banned(args.config, cfg.get("lane"), cfg["model_id"], *cfg.get("lanes", []))
    out = Path(args.out).resolve()
    if out == REPO_ROOT or REPO_ROOT in out.parents:
        raise SystemExit("refusing to write private prompts/outputs in the repo")
    out.mkdir(parents=True, exist_ok=True)
    if R.sha256_file(Path(args.probes)) != R.SHA_PINS["probes_exp10.jsonl"]:
        raise SystemExit("probes SHA mismatch")
    plan = json.loads(Path(args.plan).read_text())
    if plan["rubric_sha256"] != R.RUBRIC_SHA256:
        raise SystemExit("plan rubric mismatch")
    probes = [json.loads(l) for l in Path(args.probes).read_text().splitlines() if l.strip()]
    byid = {p["probe_id"]: p for p in probes}
    arm = Arm(args.config, out, plan, byid)

    if args.export_csv:
        done = arm.done()
        recs = {bid: {"rows": [{"batch_id": bid, "slot": s, "probe_id": pid, "kind": byid[pid]["kind"], "task": byid[pid]["task"],
                                "item": byid[pid]["item"] or "", "level": int(byid[pid]["level"]), "score_0_5": int(r["scores"][pid])}
                               for s, pid in enumerate(arm.bmap[bid]["probe_ids"], 1)]} for bid, r in done.items()}
        import csv
        Path(args.export_csv).parent.mkdir(parents=True, exist_ok=True)
        with open(args.export_csv, "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=R.__dict__.get("CSV_COLUMNS", ["batch_id", "slot", "probe_id", "kind", "task", "item", "level", "score_0_5"]), lineterminator="\n")
            w.writeheader()
            for b in plan["batches"]:
                for row in recs.get(b["batch_id"], {}).get("rows", []):
                    w.writerow(row)
        print(f"[{args.config}] exported {sum(len(v['rows']) for v in recs.values())} rows / {len(done)} batches")
        return

    if not args.confirm_plan_spend:
        raise SystemExit("Refusing to invoke judge CLIs without --confirm-plan-spend")
    done = arm.done()
    if args.smoke:
        todo = [arm.bmap["CRIT_TR_000"]] if "CRIT_TR_000" not in done else []
    else:
        todo = [b for b in plan["batches"] if b["batch_id"] not in done and b["batch_id"].startswith(args.only_prefix)][: args.max_batches]
    arm.log(event="start", n_done=len(done), n_todo=len(todo), workers=args.workers, smoke=args.smoke)
    print(f"[{args.config}] done={len(done)} todo={len(todo)} workers={args.workers}", flush=True)
    n_ok = 0
    with ThreadPoolExecutor(max_workers=args.workers) as ex:
        futs = {ex.submit(arm.run_batch, b, f"w{i % args.workers}"): b for i, b in enumerate(todo)}
        for i, fut in enumerate(as_completed(futs), 1):
            ok = fut.result()
            n_ok += int(ok)
            if i % 10 == 0 or i == len(todo) or not ok:
                print(f"[{args.config}] {i}/{len(todo)} ok_this_run={n_ok} total_ok={len(arm.done())} stop={arm.stop_reason}", flush=True)
            if arm.stop_reason:
                for f in futs:
                    f.cancel()
    final = arm.done()
    arm.log(event="end", n_ok_batches=len(final), n_judgments=sum(len(r["scores"]) for r in final.values()), stop_reason=arm.stop_reason)
    print(json.dumps({"config": args.config, "ok_batches": len(final), "judgments": sum(len(r["scores"]) for r in final.values()),
                      "stop_reason": arm.stop_reason, "lanes": sorted({str(r.get("lane")) for r in final.values()})}))


if __name__ == "__main__":
    main()
