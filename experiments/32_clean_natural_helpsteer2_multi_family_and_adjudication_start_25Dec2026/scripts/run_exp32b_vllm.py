#!/usr/bin/env python3
"""Exp 32B direct stateless OpenAI-compatible vLLM runner (temperature=0.0, seed=20261225).
Runs Exp 27 (120 batches) + Exp 32 clean mixed-batch natural PT (70 batches) + Exp 32 neutral PW (174 calls)
with ZERO CLI wrapper and ZERO sampling temperature noise."""
from __future__ import annotations

import argparse
import concurrent.futures
import csv
import json
import re
import time
import urllib.request
from pathlib import Path


def call_vllm(base_url: str, model: str, prompt: str, max_tokens: int = 512) -> str:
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
    msg = d["choices"][0]["message"]
    return (msg.get("content") or "").strip()


def strip_think(txt: str) -> str:
    return re.sub(r"<think>.*?</think>", "", txt, flags=re.DOTALL).strip()


def parse_scores(raw: str, n_items: int) -> dict[str, int] | None:
    txt = strip_think(raw)
    for m in reversed(list(re.finditer(r"\{[^{}]*\}", txt))):
        try:
            d = json.loads(m.group(0))
            if isinstance(d, dict):
                out = {}
                for k, v in d.items():
                    ks = str(k).strip()
                    if ks.isdigit() and 1 <= int(ks) <= n_items and isinstance(v, (int, float)) and 0 <= int(v) <= 4:
                        out[ks] = int(v)
                if len(out) == n_items:
                    return out
        except Exception:
            continue
    return None


def parse_choice(raw: str) -> str | None:
    txt = strip_think(raw)
    for m in reversed(list(re.finditer(r"\{[^{}]*\}", txt))):
        try:
            d = json.loads(m.group(0))
            ch = str(d.get("choice", "")).strip().upper()
            if ch in ("A", "B"):
                return ch
        except Exception:
            continue
    m = re.search(r'\bchoice["\s:]+([AB])\b', txt, re.I)
    if m:
        return m.group(1).upper()
    if txt.strip().upper() in ("A", "B"):
        return txt.strip().upper()
    return None


def run_pt_plan(base_url: str, model: str, plan: list[dict], out_csv: Path, cols: list[str], workers: int, max_tokens: int):
    results = {}
    def one(c):
        for att in range(3):
            try:
                raw = call_vllm(base_url, model, c["prompt"], max_tokens=max_tokens)
                sc = parse_scores(raw, c["n_items"])
                if sc is not None:
                    return c["call_id"], sc
            except Exception as e:
                if att == 2:
                    print(f"[vllm PT err] {c['call_id']}: {e}", flush=True)
            time.sleep(1)
        return c["call_id"], None

    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as ex:
        for cid, sc in ex.map(one, plan):
            if sc is not None:
                results[cid] = sc

    rows = []
    for c in plan:
        sc = results.get(c["call_id"])
        if not sc:
            continue
        for it in c["items"]:
            row = {k: it.get(k, c.get(k)) for k in cols if k != "score_0_4"}
            row["score_0_4"] = sc[str(it["slot"])]
            rows.append(row)
    out_csv.parent.mkdir(parents=True, exist_ok=True)
    with out_csv.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        w.writerows(rows)
    print(f"[vllm PT {model}] {len(results)}/{len(plan)} batches, {len(rows)} rows -> {out_csv}", flush=True)


def run_pw_plan(base_url: str, model: str, plan: list[dict], out_csv: Path, workers: int, max_tokens: int):
    results = {}
    def one(c):
        for att in range(3):
            try:
                raw = call_vllm(base_url, model, c["prompt"], max_tokens=max_tokens)
                ch = parse_choice(raw)
                if ch is not None:
                    return c["call_id"], ch
            except Exception as e:
                if att == 2:
                    print(f"[vllm PW err] {c['call_id']}: {e}", flush=True)
            time.sleep(1)
        return c["call_id"], None

    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as ex:
        for cid, ch in ex.map(one, plan):
            if ch is not None:
                results[cid] = ch

    cols = ["pair_id", "order", "choice", "preferred_side", "good_correctness", "bad_correctness"]
    rows = []
    for c in plan:
        ch = results.get(c["call_id"])
        if not ch:
            continue
        pref = "good" if ((c["order"] == "good_first" and ch == "A") or (c["order"] == "bad_first" and ch == "B")) else "bad"
        rows.append({
            "pair_id": c["pair_id"],
            "order": c["order"],
            "choice": ch,
            "preferred_side": pref,
            "good_correctness": c["good_correctness"],
            "bad_correctness": c["bad_correctness"],
        })
    out_csv.parent.mkdir(parents=True, exist_ok=True)
    with out_csv.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        w.writerows(rows)
    print(f"[vllm PW {model}] {len(results)}/{len(plan)} calls, {len(rows)} rows -> {out_csv}", flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base-url", default="http://127.0.0.1:8000/v1")
    ap.add_argument("--model", required=True)
    ap.add_argument("--tag", required=True)
    ap.add_argument("--plan-dir", required=True)
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--workers", type=int, default=12)
    ap.add_argument("--max-tokens", type=int, default=512)
    args = ap.parse_args()

    pdir = Path(args.plan_dir)
    odir = Path(args.out_dir)
    e27_plan = json.loads((pdir / "plan_exp27_vllm.json").read_text(encoding="utf-8"))
    pt32_plan = json.loads((pdir / "plan_exp32a_pt_mixed.json").read_text(encoding="utf-8"))
    pw32_plan = json.loads((pdir / "plan_exp32_pw_neutral.json").read_text(encoding="utf-8"))

    run_pt_plan(
        args.base_url, args.model, e27_plan,
        odir / f"scores_{args.tag}_exp27_vllm.csv",
        ["batch_id", "slot", "split", "probe_kind", "item_id", "human_correctness", "score_0_4"],
        args.workers, args.max_tokens,
    )
    run_pt_plan(
        args.base_url, args.model, pt32_plan,
        odir / f"scores_{args.tag}_exp32_pt_vllm.csv",
        ["probe_kind", "batch_id", "slot", "pair_id", "side", "human_correctness", "score_0_4"],
        args.workers, args.max_tokens,
    )
    run_pw_plan(
        args.base_url, args.model, pw32_plan,
        odir / f"choices_{args.tag}_exp32_pw_vllm.csv",
        args.workers, args.max_tokens,
    )


if __name__ == "__main__":
    main()
