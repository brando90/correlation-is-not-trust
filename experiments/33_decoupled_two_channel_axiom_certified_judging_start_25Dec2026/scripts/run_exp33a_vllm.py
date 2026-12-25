#!/usr/bin/env python3
"""Exp 33A direct stateless OpenAI-compatible vLLM runner (T=0, seed=20261225):
runs batch_size=1 pointwise (e27 + nat) and DCJ-PW two-axis structured JSON pairwise (e27 + nat)."""
from __future__ import annotations

import argparse
import concurrent.futures
import csv
import json
import re
import time
import urllib.request
from pathlib import Path


def call_vllm(base_url: str, model: str, prompt: str, max_tokens: int = 256) -> str:
    payload = {
        "model": model,
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0.0,
        "seed": 20261225,
        "max_tokens": max_tokens,
    }
    req = urllib.request.Request(
        f"{base_url.rstrip('/')}/chat/completions",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=180) as resp:
        d = json.loads(resp.read().decode("utf-8"))
    return (d["choices"][0]["message"].get("content") or "").strip()


def parse_score(raw: str) -> int | None:
    txt = re.sub(r"<think>.*?</think>", "", raw, flags=re.S).strip()
    for m in reversed(list(re.finditer(r"\{[^{}]*\}", txt))):
        try:
            d = json.loads(m.group(0))
            v = d.get("score")
            if isinstance(v, (int, float)) and 0 <= int(v) <= 4:
                return int(v)
        except Exception:
            continue
    m = re.search(r"\b([0-4])\b", txt)
    return int(m.group(1)) if m else None


def parse_dcj_choice(raw: str) -> str | None:
    txt = re.sub(r"<think>.*?</think>", "", raw, flags=re.S).strip()
    for m in reversed(list(re.finditer(r"\{[^{}]*\}", txt))):
        try:
            d = json.loads(m.group(0))
            ch = str(d.get("choice", "")).strip().upper()
            if ch in ("A", "B"):
                return ch
        except Exception:
            continue
    m = re.search(r'\bchoice["\s:]+([AB])\b', txt, re.I)
    return m.group(1).upper() if m else None


def run_bs1(base_url: str, model: str, plan: list[dict], out_csv: Path, cols: list[str], workers: int):
    res = {}
    def one(c):
        for _ in range(3):
            try:
                sc = parse_score(call_vllm(base_url, model, c["prompt"], max_tokens=128))
                if sc is not None:
                    return c["call_id"], sc
            except Exception:
                time.sleep(1)
        return c["call_id"], None

    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as ex:
        for cid, sc in ex.map(one, plan):
            if sc is not None:
                res[cid] = sc

    rows = []
    for c in plan:
        if c["call_id"] not in res:
            continue
        row = {k: c[k] for k in cols if k != "score_0_4"}
        row["score_0_4"] = res[c["call_id"]]
        rows.append(row)
    out_csv.parent.mkdir(parents=True, exist_ok=True)
    with out_csv.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        w.writerows(rows)
    print(f"[33A bs1 {model}] {len(rows)}/{len(plan)} -> {out_csv.name}", flush=True)


def run_pw(base_url: str, model: str, plan: list[dict], out_csv: Path, workers: int):
    res = {}
    def one(c):
        for _ in range(3):
            try:
                ch = parse_dcj_choice(call_vllm(base_url, model, c["prompt"], max_tokens=256))
                if ch in ("A", "B"):
                    return c["call_id"], ch
            except Exception:
                time.sleep(1)
        return c["call_id"], None

    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as ex:
        for cid, ch in ex.map(one, plan):
            if ch is not None:
                res[cid] = ch

    cols = ["pair_id", "order", "choice", "picked_good"]
    rows = []
    for c in plan:
        ch = res.get(c["call_id"])
        if not ch:
            continue
        pg = 1 if ((c["order"] == "good_first" and ch == "A") or (c["order"] == "bad_first" and ch == "B")) else 0
        rows.append({"pair_id": c["pair_id"], "order": c["order"], "choice": ch, "picked_good": pg})
    out_csv.parent.mkdir(parents=True, exist_ok=True)
    with out_csv.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        w.writerows(rows)
    print(f"[33A dcj_pw {model}] {len(rows)}/{len(plan)} -> {out_csv.name}", flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base-url", default="http://127.0.0.1:8733/v1")
    ap.add_argument("--model", required=True)
    ap.add_argument("--tag", required=True)
    ap.add_argument("--plan-dir", required=True)
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--workers", type=int, default=16)
    args = ap.parse_args()

    pdir, odir = Path(args.plan_dir), Path(args.out_dir)
    run_bs1(args.base_url, args.model, json.loads((pdir / "plan_33a_bs1_e27.json").read_text()),
            odir / f"scores_{args.tag}_33a_bs1_e27.csv",
            ["split", "probe_kind", "item_id", "human_correctness", "score_0_4"], args.workers)
    run_bs1(args.base_url, args.model, json.loads((pdir / "plan_33a_bs1_nat.json").read_text()),
            odir / f"scores_{args.tag}_33a_bs1_nat.csv",
            ["pair_id", "side", "human_correctness", "score_0_4"], args.workers)
    run_pw(args.base_url, args.model, json.loads((pdir / "plan_33a_dcj_pw_e27.json").read_text()),
           odir / f"choices_{args.tag}_33a_dcj_pw_e27.csv", args.workers)
    run_pw(args.base_url, args.model, json.loads((pdir / "plan_33a_dcj_pw_nat.json").read_text()),
           odir / f"choices_{args.tag}_33a_dcj_pw_nat.csv", args.workers)


if __name__ == "__main__":
    main()
