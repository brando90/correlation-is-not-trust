#!/usr/bin/env python3
"""Experiment 15 tokenizer gate (R9), run on SNAP skampere3 (2026-12-01).

Recounts every batch of the cl100k_base proxy plan with the true
`AutoTokenizer.from_pretrained('microsoft/phi-4')` tokenizer INCLUDING the chat
template (add_generation_prompt=True), exactly as vLLM's /v1/chat/completions
renders a single user message. Any batch with input + 512 > 16,384 (input > 15,872)
is split recursively (K = 3 -> K = 2 + K = 1 -> K = 1 + K = 1 + K = 1, largest item
alone first) using true counts; a K = 1 item still above the limit is listed in
`excluded_k1` (never truncated). Output: counts JSON (no prompt text).
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

import repack_k3_latin as R


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--probes", required=True)
    ap.add_argument("--plan", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--model", default="microsoft/phi-4")
    args = ap.parse_args()

    if R.sha256_file(Path(args.probes)) != R.SHA_PINS["probes_exp10.jsonl"]:
        raise SystemExit("probes SHA mismatch")
    from transformers import AutoTokenizer

    tok = AutoTokenizer.from_pretrained(args.model)
    probes = [json.loads(l) for l in Path(args.probes).read_text(encoding="utf-8").splitlines() if l.strip()]
    byid = {p["probe_id"]: p for p in probes}
    plan = json.loads(Path(args.plan).read_text(encoding="utf-8"))
    if plan["rubric_sha256"] != R.RUBRIC_SHA256:
        raise SystemExit("rubric SHA mismatch between plan and local rubric")

    cache: dict[tuple[str, ...], int] = {}

    def n_true(pids: list[str]) -> int:
        key = tuple(pids)
        if key not in cache:
            msgs = [{"role": "user", "content": R.build_prompt(list(pids), byid)}]
            ids = tok.apply_chat_template(msgs, add_generation_prompt=True, tokenize=True)
            if isinstance(ids, dict):
                ids = ids["input_ids"]
            cache[key] = len(ids)
        return cache[key]

    counts: dict[str, int] = {}
    splits: dict[str, list[list[str]]] = {}
    excluded: list[str] = []
    for b in plan["batches"]:
        n = n_true(b["probe_ids"])
        counts[b["batch_id"]] = n
        if n > R.TRUE_INPUT_LIMIT:
            if len(b["probe_ids"]) == 1:
                excluded.append(b["batch_id"])
                continue
            parts = R.split_bin(b["probe_ids"], n_true, R.TRUE_INPUT_LIMIT)
            splits[b["batch_id"]] = parts
            for j, part in enumerate(parts):
                sub = f"{b['batch_id']}_g{j}"
                counts[sub] = n_true(part)
                if len(part) == 1 and counts[sub] > R.TRUE_INPUT_LIMIT:
                    excluded.append(sub)
    final_ids = []
    for b in plan["batches"]:
        if b["batch_id"] in splits:
            final_ids += [f"{b['batch_id']}_g{j}" for j in range(len(splits[b["batch_id"]]))]
        else:
            final_ids.append(b["batch_id"])
    final_counts = [counts[i] for i in final_ids if i not in excluded]
    proxy = plan["proxy_tokens"]
    by_cond: dict[str, int] = {}
    for b in plan["batches"]:
        by_cond[b["condition"]] = max(by_cond.get(b["condition"], 0), counts[b["batch_id"]])
    out = {
        "tokenizer": args.model,
        "tokenizer_class": type(tok).__name__,
        "chat_template_sha256": hashlib.sha256((tok.chat_template or "").encode()).hexdigest(),
        "plan_sha256": R.sha256_file(Path(args.plan)),
        "true_input_limit": R.TRUE_INPUT_LIMIT,
        "n_batches_plan": len(plan["batches"]),
        "n_batches_over_limit": len(splits) + sum(1 for b in plan["batches"] if b["batch_id"] in excluded),
        "true_max_input_tokens_final": max(final_counts),
        "true_max_input_by_condition_plan": by_cond,
        "true_max_k1": max(counts[b["batch_id"]] for b in plan["batches"] if len(b["probe_ids"]) == 1),
        "proxy_max_overall": max(proxy.values()),
        "max_true_minus_proxy": max(counts[k] - proxy[k] for k in proxy),
        "min_true_minus_proxy": min(counts[k] - proxy[k] for k in proxy),
        "splits": splits,
        "excluded_k1": excluded,
        "counts": counts,
    }
    Path(args.out).write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8")
    print(json.dumps({k: v for k, v in out.items() if k not in ("counts",)}, indent=1))


if __name__ == "__main__":
    main()
