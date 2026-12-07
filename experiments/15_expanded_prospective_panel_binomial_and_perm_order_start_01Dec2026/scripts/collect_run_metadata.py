#!/usr/bin/env python3
"""Experiment 15 (2026-12-01): export public 8-column CSVs + counts-only run metadata.

Reads the off-repo run directories (vLLM checkpoints / summaries, CLI JSONL records and
event logs) and writes into the repo ONLY:
  results/scores_<config>.csv       (batch_id,slot,probe_id,kind,task,item,level,score_0_5)
  results/run_metadata.json         (per config: launched, halt reason, lanes per batch,
                                     HTTP/parse failure counts, versions, host/GPU; no text)
Halt reasons that are not visible in the logs (e.g. weights not cached, arm not launched by
the smoke-gate rule) are passed with --note config=reason.
"""
from __future__ import annotations

import argparse
import collections
import csv
import json
from pathlib import Path
from typing import Any

import repack_k3_latin as R

EXP_DIR = Path(__file__).resolve().parents[1]
RESULTS = EXP_DIR / "results"
CSV_COLUMNS = ["batch_id", "slot", "probe_id", "kind", "task", "item", "level", "score_0_5"]
PRIVATE_MARKERS = ("```lean", "```python", "import Mathlib", "theorem ", "def ")
VLLM = ("qwen36_27b_stoch_k3", "qwen3_32b_awq_k3", "qwen3_coder_30b_k3", "qwen3_14b_k3", "qwen35_9b_k3", "qwen25_7b_k3", "phi4_14b_k3")
CLI = ("astra_codex_k3", "opus55_claude_k3", "grok47_cli_k3")


def write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    with path.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=CSV_COLUMNS, lineterminator="\n", extrasaction="raise")
        w.writeheader()
        for r in rows:
            w.writerow({k: r[k] for k in CSV_COLUMNS})
    text = path.read_text()
    for m in PRIVATE_MARKERS:
        assert m not in text, f"private marker {m!r} in {path}"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-dir", default="/lfs/skampere1/0/brando9/at3747_exp15_run")
    ap.add_argument("--phi4-dir", default="", help="local copy of skampere3 run dir (vllm/ + logs/)")
    ap.add_argument("--probes", default=str(R.DEFAULT_PROBES))
    ap.add_argument("--note", action="append", default=[], help="config=halt reason")
    args = ap.parse_args()
    run = Path(args.run_dir)
    plan = json.loads((run / "batches_exp15.json").read_text())
    assert R.sha256_file(run / "batches_exp15.json") == "2097e240c163f1eb15172e03b33fae9bdb889ee6e815ff511f36ae6f13b5dfa6"
    byid = {p["probe_id"]: p for p in (json.loads(l) for l in Path(args.probes).read_text().splitlines() if l.strip())}
    notes = dict(n.split("=", 1) for n in args.note)
    meta: dict[str, Any] = {}

    def rows_for(bid: str, scores_by_pid: dict[str, int]) -> list[dict[str, Any]]:
        b = next(x for x in plan["batches"] if x["batch_id"] == bid)
        return [{"batch_id": bid, "slot": s, "probe_id": pid, "kind": byid[pid]["kind"], "task": byid[pid]["task"],
                 "item": byid[pid]["item"] or "", "level": int(byid[pid]["level"]), "score_0_5": int(scores_by_pid[pid])}
                for s, pid in enumerate(b["probe_ids"], 1)]

    for cfg in VLLM:
        base = Path(args.phi4_dir) if (cfg == "phi4_14b_k3" and args.phi4_dir) else run
        ck = base / "vllm" / f"batches_{cfg}"
        summ = base / "vllm" / f"summary_{cfg}.json"
        recs = {}
        if ck.exists():
            for f in ck.glob("*.json"):
                o = json.loads(f.read_text())
                if o.get("ok") and o.get("rubric_sha256") == R.RUBRIC_SHA256:
                    recs[o["batch_id"]] = o
        rows = []
        for b in plan["batches"]:
            if b["batch_id"] in recs:
                assert recs[b["batch_id"]]["probe_ids"] == b["probe_ids"]
                rows += [{k: r[k] for k in CSV_COLUMNS} for r in recs[b["batch_id"]]["rows"]]
        m: dict[str, Any] = {"launched": bool(recs) or summ.exists(), "n_batches_plan": len(plan["batches"]), "n_batches_ok": len(recs), "n_judgments": len(rows)}
        if summ.exists():
            s = json.loads(summ.read_text())
            invs = s.get("previous_invocations", []) + [s.get("this_invocation")]
            invs = [i for i in invs if i]
            m.update({"model": s["model"], "decoding": s["decoding"], "vllm_version": s["vllm_version"], "host": s["host"], "gpu": s["gpu"],
                      "harness": s["harness"], "request_seed_rule": s["request_seed_rule"], "n_invocations": len(invs),
                      "attempts_total": sum(i["attempts"] for i in invs), "parse_failures_total": sum(i["parse_failures"] for i in invs),
                      "http_failures_total": sum(i["http_failures"] for i in invs), "http_400_total": sum(i["http_400"] for i in invs),
                      "context_overflow_400_total": sum(i["context_overflow_400"] for i in invs),
                      "failed_batches_last_invocation": sorted((s.get("this_invocation") or {}).get("failed_batches", {}).keys()),
                      "max_prompt_tokens_served": s.get("max_prompt_tokens_served"),
                      "attempt_hist": dict(collections.Counter(r["attempt"] for r in recs.values()))})
        if cfg in notes:
            m["halt_reason"] = notes[cfg]
        meta[cfg] = m
        if rows:
            write_csv(RESULTS / f"scores_{cfg}.csv", rows)

    for cfg in CLI:
        resf = run / "cli" / f"scores_{cfg}.jsonl"
        recs = {}
        if resf.exists():
            bmap = {b["batch_id"]: b for b in plan["batches"]}
            for line in resf.read_text().splitlines():
                if not line.strip():
                    continue
                o = json.loads(line)
                b = bmap.get(o.get("batch_id"))
                if b and o.get("rubric_sha256") == R.RUBRIC_SHA256 and o.get("probe_ids") == b["probe_ids"] and set(o["scores"]) == set(b["probe_ids"]):
                    recs[o["batch_id"]] = o
        rows = []
        for b in plan["batches"]:
            if b["batch_id"] in recs:
                rows += rows_for(b["batch_id"], recs[b["batch_id"]]["scores"])
        evf = run / "cli" / f"events_{cfg}.jsonl"
        events = [json.loads(l) for l in evf.read_text().splitlines() if l.strip()] if evf.exists() else []
        stops = [e.get("stop_reason") for e in events if e.get("event") == "end" and e.get("stop_reason")]
        guard = [e for e in events if e.get("event") == "guard_stop"]
        tok = collections.Counter()
        for r in recs.values():
            for k, v in (r.get("tokens") or {}).items():
                tok[k] += int(v)
        m = {"launched": bool(recs), "n_batches_plan": len(plan["batches"]), "n_batches_ok": len(recs), "n_judgments": len(rows),
             "lanes_per_batch": dict(collections.Counter(str(r.get("lane")) for r in recs.values())),
             "models_observed": sorted({str(r.get("model")) for r in recs.values()}),
             "attempt_hist": dict(collections.Counter(r.get("attempt") for r in recs.values())),
             "n_tool_use_events": sum(int(r.get("n_tool_use") or 0) for r in recs.values()),
             "tokens_total": dict(tok), "stop_reasons": stops, "guard_stops": [g.get("reason") for g in guard],
             "n_attempt_fail_events": sum(1 for e in events if e.get("event") == "attempt_fail"),
             "n_no_route_events": sum(1 for e in events if e.get("event") == "no_route"),
             "first_batch_at": min((r.get("finished_at") for r in recs.values()), default=None),
             "last_batch_at": max((r.get("finished_at") for r in recs.values()), default=None),
             "lane_by_batch": {bid: r.get("lane") for bid, r in sorted(recs.items())}}
        if cfg in notes:
            m["halt_reason"] = notes[cfg]
        elif stops:
            m["halt_reason"] = stops[-1]
        meta[cfg] = m
        if rows:
            write_csv(RESULTS / f"scores_{cfg}.csv", rows)
    (RESULTS / "run_metadata.json").write_text(json.dumps(meta, indent=1) + "\n")
    for c, m in meta.items():
        print(c, m["n_judgments"], "/648", m.get("halt_reason", ""))


if __name__ == "__main__":
    main()
