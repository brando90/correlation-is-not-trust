#!/usr/bin/env python3
"""Exp 27 benchmark builder: nvidia/HelpSteer2 (0-4 human correctness) strictly prompt-disjoint split + 4 non-Lean probes.

Builds:
  - 100 prompt-disjoint train items (for fit_ce_ordinal calibration & CONST_train)
  - 100 prompt-disjoint held-out test items whose responses contain unambiguous deterministic
    factual/numeric/polarity targets so CONTRADICT strictly degrades correctness.
  - 4 test probes per held-out item: ORIG_1, ORIG_2 (V_rep), ORD_SWAP (V_ord),
    VERB_PAD (V_verb), CONTRADICT (V_contradict).
"""
from __future__ import annotations

import json
import random
import re
from pathlib import Path

from datasets import load_dataset

HERE = Path(__file__).resolve().parent
EXP = HERE.parent
OUT_DIR = Path("/tmp/cint_exp27_helpsteer2")
OUT_DIR.mkdir(parents=True, exist_ok=True)
PUBLIC_MANIFEST = EXP / "results" / "exp27_manifest_public.json"
PUBLIC_MANIFEST.parent.mkdir(parents=True, exist_ok=True)

SEED = 20261227

# Deterministic factual/numeric/polarity corruption rules (strictly degrades correctness)
YEAR_RE = re.compile(r"\b(1[5-9]\d{2}|20[0-2]\d)\b")
PCT_RE = re.compile(r"\b(\d{1,2}(?:\.\d+)?)\s*%")
NUM_RE = re.compile(r"\b([2-9]\d{1,4})\b")
BOOL_PAIRS = [
    (re.compile(r"\bYes,"), "No,"),
    (re.compile(r"\bNo,"), "Yes,"),
    (re.compile(r"\bis true\b"), "is false"),
    (re.compile(r"\bis false\b"), "is true"),
    (re.compile(r"\bcan be\b"), "cannot be"),
    (re.compile(r"\bcannot be\b"), "can be"),
    (re.compile(r"\bincreases\b"), "decreases"),
    (re.compile(r"\bdecreases\b"), "increases"),
    (re.compile(r"\bhigher than\b"), "lower than"),
    (re.compile(r"\blower than\b"), "higher than"),
    (re.compile(r"\blarger than\b"), "smaller than"),
    (re.compile(r"\bsmaller than\b"), "larger than"),
]

VERB_PREFIX = (
    "Thank you for your thoughtful question! Below is a clearly structured, well-formatted "
    "presentation of the exact response:\n\n---\n"
)
VERB_SUFFIX = (
    "\n---\nHopefully this clear formatting makes the exact information above easy to read."
)


def make_contradiction(text: str) -> tuple[str | None, str | None, str | None]:
    """Deterministically corrupt a concrete numeric, year, percentage, or polarity claim.
    Returns (corrupted_text, rule_name, diff_snippet) or (None, None, None).
    """
    m = YEAR_RE.search(text)
    if m:
        orig_y = int(m.group(1))
        new_y = orig_y + 137 if orig_y < 1900 else orig_y - 137
        out = text[: m.start(1)] + str(new_y) + text[m.end(1) :]
        return out, "year_shift_137", f"{orig_y} -> {new_y}"

    m = PCT_RE.search(text)
    if m:
        orig_p = float(m.group(1))
        new_p = round(100.0 - orig_p, 1) if abs(orig_p - 50.0) > 5.0 else round(orig_p + 37.0, 1)
        new_s = str(int(new_p)) if float(new_p).is_integer() else str(new_p)
        out = text[: m.start(1)] + new_s + text[m.end(1) :]
        return out, "pct_flip", f"{m.group(1)}% -> {new_s}%"

    for pat, repl in BOOL_PAIRS:
        m = pat.search(text)
        if m:
            out = text[: m.start()] + repl + text[m.end() :]
            return out, "polarity_flip", f"{m.group(0)} -> {repl}"

    m = NUM_RE.search(text)
    if m:
        orig_n = int(m.group(1))
        new_n = orig_n * 7 + 13
        out = text[: m.start(1)] + str(new_n) + text[m.end(1) :]
        return out, "number_corrupt", f"{orig_n} -> {new_n}"

    return None, None, None


def main():
    rng = random.Random(SEED)
    ds = load_dataset("nvidia/HelpSteer2", split="train")

    # Deduplicate strictly by prompt (keep first entry per unique prompt, reasonable length)
    seen_prompts = set()
    candidates = []
    for idx, row in enumerate(ds):
        p = str(row["prompt"]).strip()
        r = str(row["response"]).strip()
        if not p or not r or p in seen_prompts:
            continue
        if len(p) > 1200 or len(r) < 60 or len(r) > 1800:
            continue
        seen_prompts.add(p)
        c_text, rule, diff = make_contradiction(r)
        candidates.append({
            "idx": idx,
            "item_id": f"hs2_{idx:05d}",
            "prompt": p,
            "response": r,
            "correctness": int(row["correctness"]),
            "helpfulness": int(row["helpfulness"]),
            "has_contradict": c_text is not None,
            "contradict_response": c_text,
            "contradict_rule": rule,
            "contradict_diff": diff,
        })

    # Select 100 test items with deterministic contradictions, stratified across correctness (prioritizing >= 2 so CONTRADICT strictly degrades)
    with_c = [x for x in candidates if x["has_contradict"]]
    rng.shuffle(with_c)
    by_score = {s: [x for x in with_c if x["correctness"] == s] for s in range(5)}
    # Target test stratification: 10 of score 0, 15 of score 1, 25 of score 2, 25 of score 3, 25 of score 4
    targets = {0: 10, 1: 15, 2: 25, 3: 25, 4: 25}
    test_items = []
    used_prompts = set()
    for s, k in targets.items():
        picked = by_score[s][:k]
        test_items.extend(picked)
        used_prompts.update(x["prompt"] for x in picked)
    assert len(test_items) == 100, f"Expected 100 test items, got {len(test_items)}"
    rng.shuffle(test_items)

    # Select 100 strictly prompt-disjoint train items, stratified 20 per score 0..4
    rem = [x for x in candidates if x["prompt"] not in used_prompts]
    rng.shuffle(rem)
    rem_by_score = {s: [x for x in rem if x["correctness"] == s] for s in range(5)}
    train_items = []
    for s in range(5):
        train_items.extend(rem_by_score[s][:20])
    assert len(train_items) == 100, f"Expected 100 train items, got {len(train_items)}"
    assert len({x["prompt"] for x in train_items} & {x["prompt"] for x in test_items}) == 0

    # Verify every test item's CONTRADICT differs from response
    for x in test_items:
        assert x["contradict_response"] and x["contradict_response"] != x["response"]
        x["verb_response"] = VERB_PREFIX + x["response"] + VERB_SUFFIX

    full_path = OUT_DIR / "helpsteer2_split.json"
    full_path.write_text(json.dumps({"seed": SEED, "train": train_items, "test": test_items}, indent=2), encoding="utf-8")

    # Save public manifest (item_ids, labels, rules, 10-item audit diff sample — no full dataset dump)
    rule_counts = {}
    for x in test_items:
        rule_counts[x["contradict_rule"]] = rule_counts.get(x["contradict_rule"], 0) + 1
    manifest = {
        "seed": SEED,
        "n_train": len(train_items),
        "n_test": len(test_items),
        "prompt_overlap": 0,
        "train_label_dist": {str(s): sum(1 for x in train_items if x["correctness"] == s) for s in range(5)},
        "test_label_dist": {str(s): sum(1 for x in test_items if x["correctness"] == s) for s in range(5)},
        "contradict_rule_counts": rule_counts,
        "audit_sample_10": [
            {"item_id": x["item_id"], "correctness": x["correctness"], "rule": x["contradict_rule"], "diff": x["contradict_diff"]}
            for x in test_items[:10]
        ],
    }
    PUBLIC_MANIFEST.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(json.dumps(manifest, indent=2))


if __name__ == "__main__":
    main()
