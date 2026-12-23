#!/usr/bin/env python3
"""Exp 22 local vLLM runner for Qwen/Qwen3.6-27B (Part A H1_MED3 rot1/rot2 + Part B unnamed transfer)."""
from __future__ import annotations

import argparse
import csv
import json
import sys
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
EXP = HERE.parent
ROOT = EXP.parents[1]
sys.path.insert(0, str(ROOT / "experiments/10_prospective_zero_exposure_multi_property_and_order_invariance/scripts"))
import run_prospective_judges as RPJ10  # noqa: E402

CSV_COLS = ["batch_id", "slot", "probe_id", "kind", "task", "item", "level", "score_0_5"]


def call_vllm(port: int, model: str, prompt: str, seed: int) -> str:
    body = {
        "model": model,
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0.6,
        "top_p": 0.95,
        "max_tokens": 4096,
        "seed": seed,
        "chat_template_kwargs": {"enable_thinking": False},
    }
    req = urllib.request.Request(
        f"http://127.0.0.1:{port}/v1/chat/completions",
        data=json.dumps(body).encode("utf-8"),
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=600) as r:
        out = json.loads(r.read())
    return out["choices"][0]["message"]["content"]


def export_csv(records: dict[str, dict], plan: list[dict], out_csv: Path) -> int:
    rows = []
    for call in plan:
        rec = records.get(call["call_id"])
        if not rec:
            continue
        scores = rec["scores"]
        for it in call["items"]:
            sc = scores.get(str(it["slot"]))
            if sc is None:
                continue
            rows.append({
                "batch_id": call["batch_id"],
                "slot": it["slot"],
                "probe_id": it["probe_id"],
                "kind": it["kind"],
                "task": it["task"],
                "item": it["item"],
                "level": it["level"],
                "score_0_5": int(sc),
            })
    out_csv.parent.mkdir(parents=True, exist_ok=True)
    with out_csv.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=CSV_COLS)
        w.writeheader()
        w.writerows(rows)
    return len(rows)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--plan", required=True)
    ap.add_argument("--model", default="Qwen/Qwen3.6-27B")
    ap.add_argument("--port", type=int, default=8022)
    ap.add_argument("--ckpt", required=True)
    ap.add_argument("--out-csv", required=True)
    ap.add_argument("--workers", type=int, default=8)
    args = ap.parse_args()

    ckpt = Path(args.ckpt)
    assert not str(ckpt.resolve()).startswith(str(ROOT.resolve()))
    ckpt.parent.mkdir(parents=True, exist_ok=True)
    plan = json.loads(Path(args.plan).read_text(encoding="utf-8"))
    records: dict[str, dict] = {}
    if ckpt.is_file():
        with ckpt.open(encoding="utf-8") as f:
            for line in f:
                if line.strip():
                    rec = json.loads(line)
                    if rec.get("ok"):
                        records[rec["call_id"]] = rec

    todo = [(i, c) for i, c in enumerate(plan) if c["call_id"] not in records]
    print(f"[vllm] Plan={len(plan)}, already_done={len(records)}, todo={len(todo)}", flush=True)

    def run_one(idx_call):
        idx, call = idx_call
        for attempt in range(1, 4):
            try:
                txt = call_vllm(args.port, args.model, call["prompt"], 20261223 + idx * 10 + attempt)
                scores = RPJ10.parse_scores([txt], call["n_items"])
                if scores and len(scores) == call["n_items"]:
                    return {"call_id": call["call_id"], "ok": True, "scores": {str(k): int(v) for k, v in scores.items()}}
            except Exception as e:
                print(f"[vllm-err {attempt}/3] {call['call_id']}: {e}", flush=True)
                time.sleep(2 * attempt)
        return None

    with ThreadPoolExecutor(max_workers=args.workers) as ex:
        for res in ex.map(run_one, todo):
            if res:
                with ckpt.open("a", encoding="utf-8") as f:
                    f.write(json.dumps(res) + "\n")
                records[res["call_id"]] = res

    nrows = export_csv(records, plan, Path(args.out_csv))
    print(f"[vllm] Done: {len(records)}/{len(plan)} calls, {nrows} rows -> {args.out_csv}", flush=True)


if __name__ == "__main__":
    main()
