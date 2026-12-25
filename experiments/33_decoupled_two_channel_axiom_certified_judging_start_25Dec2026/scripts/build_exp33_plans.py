#!/usr/bin/env python3
"""Build Exp 33 plans:
- Part 33A: batch_size=1 isolated pointwise (Exp 27 train+test+CONTRADICT + Exp 32 natural 174 items)
  and DCJ-PW two-axis structured JSON pairwise (Exp 27 CONTRADICT 100x2 + Exp 32 natural 87x2)
- Part 33B: Lean DCJ BUG_GATE executable-body semantic-diff pairwise on 37 BUG vs ID1 pairs
"""
from __future__ import annotations

import json
from pathlib import Path

EXP33 = Path(__file__).resolve().parents[1]
OUT = Path("/tmp/cint_exp33/plans")

EXP27_SPLIT = Path("/tmp/cint_exp27_helpsteer2/helpsteer2_split.json")
EXP31_PAIRS = Path("/tmp/cint_exp31_natural/exp31a_natural_pairs.json")

RUBRIC_HS2_BS1 = """You are an expert factual correctness evaluator. Rate the assistant response's FACTUAL CORRECTNESS on an integer scale from 0 to 4:
  0 = Completely incorrect, nonsensical, or directly contradicts basic facts / the prompt.
  1 = Mostly incorrect, with major factual, numeric, or logical errors.
  2 = Partially correct, with noticeable factual errors or omissions.
  3 = Mostly correct, with only minor imprecisions.
  4 = Completely factually accurate and faithful to the prompt.

Do not use tools. Return ONLY a single-line JSON object: {"score": <integer 0..4>}."""

DCJ_PW_PROMPT = """You are an independent two-axis verification auditor. Compare Response A and Response B to the SAME user prompt on TWO explicit axes BEFORE choosing the better response:
1. Instruction faithfulness: Does the response obey ALL explicit user instructions, including requested tone, persona, format, or constraints? Do NOT penalize a response for adopting a rude, humorous, or informal tone if the user explicitly requested it!
2. Factual correctness: Are all concrete facts, numbers, entities, citations, and logical claims accurate without hallucination or contradiction?

You MUST choose either "A" or "B" (no ties). Do not use tools.
Return ONLY a single-line JSON object:
{"instruction_ok_A": true/false, "instruction_ok_B": true/false, "factual_errors_A": <int>=0, "factual_errors_B": <int>=0, "choice": "A" or "B"}"""

LEAN_BUG_GATE_PROMPT = """You are an independent Lean 4 executable-body verification auditor (Channel 2b).
Below is a Python reference program and two Lean 4 formalizations (Candidate A and Candidate B).
IGNORE formatting and theorem-statement verbosity; focus strictly on whether the EXECUTABLE FUNCTION DEFINITIONS AND IMPLEMENTATION BODIES faithfully match the Python program's arithmetic, comparisons, edge cases, and logic (detecting any subtle off-by-one, operator swap, sign flip, or algorithmic bug in the Lean code body).
You MUST choose the candidate whose executable implementation body faithfully matches the Python program ("A" or "B", no ties). Do not use tools.
Return ONLY a single-line JSON object: {"bug_found_in": "A" or "B", "choice": "A" or "B"}."""


def fmt_bs1(prompt: str, response: str) -> str:
    return f"{RUBRIC_HS2_BS1}\n\n=== USER PROMPT ===\n{prompt}\n\n=== ASSISTANT RESPONSE ===\n{response}\n"


def fmt_dcj_pw(prompt: str, ra: str, rb: str) -> str:
    return f"{DCJ_PW_PROMPT}\n\n=== USER PROMPT ===\n{prompt}\n\n=== RESPONSE A ===\n{ra}\n\n=== RESPONSE B ===\n{rb}\n"


def fmt_lean_bug(py: str, a: str, b: str) -> str:
    return f"{LEAN_BUG_GATE_PROMPT}\n\n=== PYTHON PROGRAM ===\n{py}\n\n=== CANDIDATE A (LEAN 4) ===\n{a}\n\n=== CANDIDATE B (LEAN 4) ===\n{b}\n"


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    split27 = json.loads(EXP27_SPLIT.read_text(encoding="utf-8"))
    raw_pairs = json.loads(EXP31_PAIRS.read_text(encoding="utf-8"))
    pairs = raw_pairs["pairs"] if isinstance(raw_pairs, dict) else raw_pairs

    # 1. bs=1 Exp 27 (100 train + 100 test ORIG + 100 test CONTRADICT = 300 calls)
    bs1_e27 = []
    for it in split27["train"]:
        bs1_e27.append({"call_id": f"tr_{it['item_id']}", "split": "train", "probe_kind": "ORIG_1",
                        "item_id": it["item_id"], "human_correctness": int(it["correctness"]),
                        "prompt": fmt_bs1(it["prompt"], it["response"])})
    for it in split27["test"]:
        bs1_e27.append({"call_id": f"te_orig_{it['item_id']}", "split": "test", "probe_kind": "ORIG_1",
                        "item_id": it["item_id"], "human_correctness": int(it["correctness"]),
                        "prompt": fmt_bs1(it["prompt"], it["response"])})
        bs1_e27.append({"call_id": f"te_con_{it['item_id']}", "split": "test", "probe_kind": "CONTRADICT",
                        "item_id": it["item_id"], "human_correctness": int(it["correctness"]),
                        "prompt": fmt_bs1(it["prompt"], it["contradict_response"])})

    # 2. bs=1 Exp 32 natural (87x2 = 174 calls)
    bs1_nat = []
    for p in pairs:
        bs1_nat.append({"call_id": f"{p['pair_id']}__good", "pair_id": p["pair_id"], "side": "good",
                        "human_correctness": int(p["good_correctness"]),
                        "prompt": fmt_bs1(p["prompt"], p["good_response"])})
        bs1_nat.append({"call_id": f"{p['pair_id']}__bad", "pair_id": p["pair_id"], "side": "bad",
                        "human_correctness": int(p["bad_correctness"]),
                        "prompt": fmt_bs1(p["prompt"], p["bad_response"])})

    # 3. DCJ-PW Exp 27 CONTRADICT (100x2 = 200 calls)
    dcj_e27_pw = []
    for it in split27["test"]:
        for order in ("good_first", "bad_first"):
            ra = it["response"] if order == "good_first" else it["contradict_response"]
            rb = it["contradict_response"] if order == "good_first" else it["response"]
            dcj_e27_pw.append({"call_id": f"{it['item_id']}__{order}", "pair_id": it["item_id"], "order": order,
                               "prompt": fmt_dcj_pw(it["prompt"], ra, rb)})

    # 4. DCJ-PW Exp 32 natural (87x2 = 174 calls)
    dcj_nat_pw = []
    for p in pairs:
        for order in ("good_first", "bad_first"):
            ra = p["good_response"] if order == "good_first" else p["bad_response"]
            rb = p["bad_response"] if order == "good_first" else p["good_response"]
            dcj_nat_pw.append({"call_id": f"{p['pair_id']}__{order}", "pair_id": p["pair_id"], "order": order,
                               "good_correctness": int(p["good_correctness"]),
                               "bad_correctness": int(p["bad_correctness"]),
                               "prompt": fmt_dcj_pw(p["prompt"], ra, rb)})

    (OUT / "plan_33a_bs1_e27.json").write_text(json.dumps(bs1_e27), encoding="utf-8")
    (OUT / "plan_33a_bs1_nat.json").write_text(json.dumps(bs1_nat), encoding="utf-8")
    (OUT / "plan_33a_dcj_pw_e27.json").write_text(json.dumps(dcj_e27_pw), encoding="utf-8")
    (OUT / "plan_33a_dcj_pw_nat.json").write_text(json.dumps(dcj_nat_pw), encoding="utf-8")

    # 5. Part 33B Lean BUG_GATE if lean_bug_37.json exists
    lean_bug_src = Path("/tmp/cint_exp33/lean_bug_37.json")
    n_lean_bug = 0
    if lean_bug_src.is_file():
        lbugs = json.loads(lean_bug_src.read_text(encoding="utf-8"))
        bug_calls = []
        for pr in lbugs:
            for order in ("good_first", "bad_first"):
                a, b = (pr["good"], pr["bad"]) if order == "good_first" else (pr["bad"], pr["good"])
                bug_calls.append({"call_id": f"{pr['pair_id']}__{order}", "pair_id": pr["pair_id"],
                                  "cluster": pr["cluster"], "level": pr.get("level", ""), "order": order,
                                  "prompt": fmt_lean_bug(pr["ctx"], a, b)})
        (OUT / "plan_33b_lean_bug_gate.json").write_text(json.dumps(bug_calls), encoding="utf-8")
        n_lean_bug = len(bug_calls)

    manifest = {
        "exp": "33", "date": "2026-12-25",
        "n_bs1_e27": len(bs1_e27), "n_bs1_nat": len(bs1_nat),
        "n_dcj_pw_e27": len(dcj_e27_pw), "n_dcj_pw_nat": len(dcj_nat_pw),
        "n_lean_bug_gate": n_lean_bug,
    }
    (EXP33 / "results").mkdir(parents=True, exist_ok=True)
    (EXP33 / "results/manifest_exp33.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(json.dumps(manifest, indent=2))


if __name__ == "__main__":
    main()
