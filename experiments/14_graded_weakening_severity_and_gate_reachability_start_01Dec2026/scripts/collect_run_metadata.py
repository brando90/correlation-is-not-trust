#!/usr/bin/env python3
"""Summarize off-repo Exp 14 run logs into public results/run_metadata.json (2026-12-01).

Per configuration: calls completed, lanes and models observed, attempt histogram, token totals, tool-use count,
throttle (HTTP 429) and guardrail-pause events, halts and calls that failed all 3 attempts. No prompt or answer text.
"""
from __future__ import annotations

import collections
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import exp14_common as C  # noqa: E402

CONFIGS = [f"{a}_{c}" for a in ("qwen36_27b", "astra_codex", "opus55_claude") for c in ("h1single", "entailmed3")]


def main() -> None:
    run = C.RUN_DIR_DEFAULT
    plan = json.loads((run / "batches_exp14.json").read_text())
    out: dict = {"as_of": "2026-12-01", "run_dir": "off-repo (skampere1)", "probes_exp14_sha256": plan["probes_exp14_sha256"],
                 "pins": plan["pins"], "rubric_sha256": plan["rubric_sha256"], "configs": {}, "smoke": {}}
    for name in CONFIGS + [f"{a}_h1single_smoke" for a in ("astra_codex", "opus55_claude")]:
        d = run / "judges" / name
        n_calls = 318 if "entailmed3" in name else 106
        recs = []
        if (d / "scores.jsonl").exists():
            recs = [json.loads(l) for l in (d / "scores.jsonl").read_text().splitlines() if l.strip()]
        ev = []
        if (d / "events.jsonl").exists():
            ev = [json.loads(l) for l in (d / "events.jsonl").read_text().splitlines() if l.strip()]
        tok = collections.Counter()
        for r in recs:
            for k, v in (r.get("tokens") or r.get("usage") or {}).items():
                if isinstance(v, (int, float)):
                    tok[k] += int(v)
        failed = sorted({e["call_id"] for e in ev if e.get("failed_after_3")} - {r["call_id"] for r in recs})
        failed += sorted(p.name[5:-4] for p in d.glob("fail_*.txt") if p.name[5:-4] not in failed and p.name[5:-4] not in {r["call_id"] for r in recs}) if d.exists() else []
        times = [e["t"] for e in ev if "t" in e]
        info = {
            "calls_completed": f"{len({r['call_id'] for r in recs})}/{n_calls}",
            "lanes_observed": dict(collections.Counter(r.get("lane") for r in recs)),
            "models_observed": dict(collections.Counter(str(r.get("model")) for r in recs)),
            "attempts": dict(collections.Counter(r.get("attempt") for r in recs)),
            "tokens_total": dict(tok),
            "tool_uses_total": sum(int(r.get("tool_uses") or 0) for r in recs),
            "throttle_events_429": sum(1 for e in ev if e.get("throttle")),
            "guardrail_or_limit_pause_events": sum(1 for e in ev if e.get("pause_80pct")),
            "lane_gate_events": sum(1 for e in ev if e.get("lane_gate")),
            "halts": [e["halt"] for e in ev if e.get("halt")],
            "calls_failed_all_3_attempts": failed,
            "first_event_utc": min(times) if times else None,
            "last_event_utc": max(times) if times else None,
            "extra_spend_usd": 0.0,
        }
        (out["smoke"] if name.endswith("_smoke") else out["configs"])[name] = info
    dest = C.EXP_DIR / "results" / "run_metadata.json"
    dest.write_text(json.dumps(out, indent=1), encoding="utf-8")
    print(json.dumps({k: v["calls_completed"] for k, v in out["configs"].items()}))


if __name__ == "__main__":
    main()
