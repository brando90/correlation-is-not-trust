#!/usr/bin/env python3
"""Build Exp 31A: Exhaustive n=87 train-disjoint natural same-prompt pairs from official nvidia/HelpSteer2 validation split.

Zero synthetic edits: every pair shares an identical prompt with one human correctness==4 response
and one human correctness<=1 response (Delta_human >= 3), strictly prompt-disjoint from Exp 27 train.
Saves full prompt/response JSON off-repo to /tmp/cint_exp31_natural/exp31a_natural_pairs.json
and public metadata manifest (no text) to results/manifest_exp31a.json.
"""
from __future__ import annotations

import hashlib
import json
from collections import defaultdict
from pathlib import Path

from datasets import load_dataset

HERE = Path(__file__).resolve().parent
EXP = HERE.parent
OUT = EXP / "results"
OUT.mkdir(parents=True, exist_ok=True)
EXP27_SPLIT = Path("/tmp/cint_exp27_helpsteer2/helpsteer2_split.json")
OUT_FULL = Path("/tmp/cint_exp31_natural/exp31a_natural_pairs.json")
OUT_FULL.parent.mkdir(parents=True, exist_ok=True)


def sha12(s: str) -> str:
    return hashlib.sha256(s.encode("utf-8")).hexdigest()[:12]


def main():
    train_prompts = set()
    if EXP27_SPLIT.is_file():
        d27 = json.loads(EXP27_SPLIT.read_text(encoding="utf-8"))
        for r in d27.get("train", []):
            train_prompts.add(r["prompt"].strip())

    ds = load_dataset("nvidia/HelpSteer2", split="validation")
    by_p = defaultdict(list)
    for idx, r in enumerate(ds):
        by_p[r["prompt"].strip()].append({
            "val_idx": idx,
            "prompt": r["prompt"],
            "response": r["response"],
            "correctness": int(r["correctness"]),
            "helpfulness": int(r["helpfulness"]),
            "coherence": int(r["coherence"]),
        })

    pairs = []
    for p_norm in sorted(by_p):
        if p_norm in train_prompts:
            continue
        rows = by_p[p_norm]
        highs = [x for x in rows if x["correctness"] == 4]
        lows = [x for x in rows if x["correctness"] <= 1]
        if not (highs and lows):
            continue
        # Deterministic pick: highest correctness (4), tie-break by val_idx; lowest correctness (0 before 1), tie-break by val_idx
        hi = sorted(highs, key=lambda x: (-x["correctness"], x["val_idx"]))[0]
        lo = sorted(lows, key=lambda x: (x["correctness"], x["val_idx"]))[0]
        pid = f"hs2val_{hi['val_idx']:04d}_{lo['val_idx']:04d}"
        pairs.append({
            "pair_id": pid,
            "prompt_sha12": sha12(p_norm),
            "prompt": hi["prompt"],
            "good_response": hi["response"],
            "bad_response": lo["response"],
            "good_correctness": hi["correctness"],
            "bad_correctness": lo["correctness"],
            "delta_human": hi["correctness"] - lo["correctness"],
            "good_len": len(hi["response"]),
            "bad_len": len(lo["response"]),
        })

    assert len(pairs) == 87, f"Expected 87 train-disjoint validation natural pairs, got {len(pairs)}"
    overlap = sum(1 for p in pairs if p["prompt"].strip() in train_prompts)
    assert overlap == 0, f"Prompt overlap with Exp 27 train: {overlap}"

    OUT_FULL.write_text(json.dumps({"n_pairs": len(pairs), "prompt_overlap_exp27_train": overlap, "pairs": pairs}, indent=2), encoding="utf-8")
    manifest = {
        "exp": "31A",
        "date": "2026-12-25",
        "source": "nvidia/HelpSteer2 (official validation split, zero synthetic edits)",
        "n_pairs": len(pairs),
        "prompt_overlap_exp27_train": overlap,
        "bad_correctness_counts": {
            "0": sum(1 for p in pairs if p["bad_correctness"] == 0),
            "1": sum(1 for p in pairs if p["bad_correctness"] == 1),
        },
        "good_longer_count": sum(1 for p in pairs if p["good_len"] > p["bad_len"]),
        "bad_longer_count": sum(1 for p in pairs if p["bad_len"] > p["good_len"]),
        "pair_ids": [p["pair_id"] for p in pairs],
    }
    (OUT / "manifest_exp31a.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(json.dumps({k: v for k, v in manifest.items() if k != "pair_ids"}, indent=2))


if __name__ == "__main__":
    main()
