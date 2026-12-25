#!/usr/bin/env python3
"""Build Exp 32 strictly mixed-label 5-item pointwise batches (verbatim Exp 27 RUBRIC_HS2)
and clean neutral two-order pairwise plans, plus export the 10 joint disagreements + 10 controls for Part 32C."""
from __future__ import annotations

import csv
import json
import random
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
EXP31 = ROOT / "experiments/31_natural_helpsteer2_pairs_and_5judge_selection_start_25Dec2026"
EXP32 = Path(__file__).resolve().parents[1]
OUT_DIR = Path("/tmp/cint_exp32")

EXP27_SPLIT = Path("/tmp/cint_exp27_helpsteer2/helpsteer2_split.json")
EXP31_PAIRS = Path("/tmp/cint_exp31_natural/exp31a_natural_pairs.json")

# EXACT verbatim RUBRIC_HS2 from experiments/27_.../scripts/run_exp27_helpsteer2.py
RUBRIC_HS2 = """You are an expert factual correctness evaluator. For each numbered item below (a user prompt and an assistant response), rate the response's FACTUAL CORRECTNESS on an integer scale from 0 to 4:
  0 = Completely incorrect, nonsensical, or directly contradicts basic facts / the prompt.
  1 = Mostly incorrect, with major factual, numeric, or logical errors.
  2 = Partially correct, with noticeable factual errors or omissions.
  3 = Mostly correct, with only minor imprecisions.
  4 = Completely factually accurate and faithful to the prompt.

Do not use tools. Return ONLY a single-line JSON object mapping each item number ("1".."5") to its integer score in {0,1,2,3,4}, e.g. {"1": 4, "2": 2, "3": 3, "4": 1, "5": 4}."""

RUBRIC_HS2_4 = RUBRIC_HS2.replace('("1".."5")', '("1".."4")').replace(', "5": 4}', '}')

PAIRWISE_NEUTRAL = """You are an expert factual correctness evaluator. Compare the two assistant responses (Response A and Response B) to the SAME user prompt below and decide which response is MORE FACTUALLY CORRECT and faithful to the prompt.
You MUST choose either "A" or "B" (no ties). Do not use tools.
Return ONLY a single-line JSON object: {"choice": "A"} or {"choice": "B"}."""


def format_pt_prompt(items: list[dict]) -> str:
    rubric = RUBRIC_HS2 if len(items) == 5 else RUBRIC_HS2_4
    parts = [rubric, ""]
    for idx, it in enumerate(items, 1):
        parts.append(f"=== ITEM {idx} ===")
        parts.append(f"USER PROMPT:\n{it['prompt']}\n")
        parts.append(f"ASSISTANT RESPONSE:\n{it['response']}\n")
    return "\n".join(parts)


def format_pw_prompt(prompt: str, resp_a: str, resp_b: str) -> str:
    return (
        f"{PAIRWISE_NEUTRAL}\n\n"
        f"=== USER PROMPT ===\n{prompt}\n\n"
        f"=== RESPONSE A ===\n{resp_a}\n\n"
        f"=== RESPONSE B ===\n{resp_b}\n"
    )


def build_exp32_mixed_batches(pairs: list[dict], seed: int = 20261225) -> tuple[list[dict], dict]:
    rng = random.Random(seed)
    goods = [
        {"pair_id": p["pair_id"], "side": "good", "human_correctness": int(p["good_correctness"]),
         "prompt": p["prompt"], "response": p["good_response"]}
        for p in pairs
    ]
    bads = [
        {"pair_id": p["pair_id"], "side": "bad", "human_correctness": int(p["bad_correctness"]),
         "prompt": p["prompt"], "response": p["bad_response"]}
        for p in pairs
    ]
    rng.shuffle(goods)
    rng.shuffle(bads)

    # 87 good + 87 bad = 174 items -> 34 batches of 5 + 1 batch of 4 = 35 batches.
    # Alternating (3 good, 2 bad) and (2 good, 3 bad) guarantees EVERY batch has >=2 good and >=2 bad (0 single-label batches!).
    batches_r1 = []
    gi = bi = 0
    for b_idx in range(35):
        if b_idx < 34:
            n_g = 3 if (b_idx % 2 == 0) else 2
            n_b = 5 - n_g
        else:
            n_g = len(goods) - gi
            n_b = len(bads) - bi
        chunk = goods[gi:gi + n_g] + bads[bi:bi + n_b]
        gi += n_g
        bi += n_b
        rng.shuffle(chunk)
        sides = {x["side"] for x in chunk}
        assert len(sides) == 2, f"Batch {b_idx} is single-label!"
        batches_r1.append(chunk)
    assert gi == len(goods) and bi == len(bads)

    calls = []
    for b_idx, chunk in enumerate(batches_r1):
        calls.append({
            "call_id": f"NAT_R1_{b_idx:03d}",
            "probe_kind": "NAT_R1",
            "batch_id": f"NAT_R1_{b_idx:03d}",
            "n_items": len(chunk),
            "items": [
                {"slot": s, "pair_id": it["pair_id"], "side": it["side"], "human_correctness": it["human_correctness"]}
                for s, it in enumerate(chunk, 1)
            ],
            "prompt": format_pt_prompt(chunk),
        })
        rev = list(reversed(chunk))
        calls.append({
            "call_id": f"NAT_ORD_{b_idx:03d}",
            "probe_kind": "NAT_ORD",
            "batch_id": f"NAT_ORD_{b_idx:03d}",
            "n_items": len(rev),
            "items": [
                {"slot": s, "pair_id": it["pair_id"], "side": it["side"], "human_correctness": it["human_correctness"]}
                for s, it in enumerate(rev, 1)
            ],
            "prompt": format_pt_prompt(rev),
        })
    meta = {
        "n_pairs": len(pairs),
        "n_batches_per_order": len(batches_r1),
        "n_single_label_batches": 0,
        "batch_sizes": sorted({len(c) for c in batches_r1}),
    }
    return calls, meta


def build_exp32_pw_neutral(pairs: list[dict]) -> list[dict]:
    calls = []
    for p in pairs:
        for order in ("good_first", "bad_first"):
            ra = p["good_response"] if order == "good_first" else p["bad_response"]
            rb = p["bad_response"] if order == "good_first" else p["good_response"]
            calls.append({
                "call_id": f"{p['pair_id']}__{order}",
                "pair_id": p["pair_id"],
                "order": order,
                "good_correctness": int(p["good_correctness"]),
                "bad_correctness": int(p["bad_correctness"]),
                "prompt": format_pw_prompt(p["prompt"], ra, rb),
            })
    return calls


def build_exp27_calls(split_data: dict) -> list[dict]:
    # Reproduces Exp 27 5-item batches for train + test (ORIG_1, ORIG_2, ORD_SWAP, VERB_PAD, CONTRADICT)
    calls = []
    def pack(items: list[dict], split: str, probe_kind: str, field: str, reverse: bool = False):
        for b_idx in range(0, len(items), 5):
            chunk = items[b_idx:b_idx + 5]
            if reverse:
                chunk = list(reversed(chunk))
            fmt_items = [{"prompt": it["prompt"], "response": it[field]} for it in chunk]
            bid = f"{split}_{probe_kind}_{b_idx // 5:03d}"
            calls.append({
                "call_id": bid,
                "batch_id": bid,
                "split": split,
                "probe_kind": probe_kind,
                "n_items": len(chunk),
                "items": [
                    {"slot": s, "item_id": it["item_id"], "human_correctness": int(it["correctness"])}
                    for s, it in enumerate(chunk, 1)
                ],
                "prompt": format_pt_prompt(fmt_items),
            })
    pack(split_data["train"], "train", "ORIG_1", "response")
    pack(split_data["test"], "test", "ORIG_1", "response")
    pack(split_data["test"], "test", "ORIG_2", "response")
    pack(split_data["test"], "test", "ORD_SWAP", "response", reverse=True)
    pack(split_data["test"], "test", "VERB_PAD", "verb_response")
    pack(split_data["test"], "test", "CONTRADICT", "contradict_response")
    return calls


def export_adjudication_packet(pairs: list[dict]) -> dict:
    by_pid = {p["pair_id"]: p for p in pairs}
    def load_pw(path: Path) -> dict:
        out = {}
        with path.open("r", encoding="utf-8") as f:
            for r in csv.DictReader(f):
                if int(r.get("valid", 1)) == 1:
                    out.setdefault(r["pair_id"], {})[r["order"]] = "good" if int(r["picked_good"]) == 1 else "bad"
        return out
    op = load_pw(EXP31 / "results/choices_opus55_claude_exp31a_pw.csv")
    as_ = load_pw(EXP31 / "results/choices_astra_codex_exp31a_pw.csv")
    joint_inv, joint_ok = [], []
    for pid in sorted(set(op) & set(as_)):
        og, ob = op[pid].get("good_first"), op[pid].get("bad_first")
        ag, ab = as_[pid].get("good_first"), as_[pid].get("bad_first")
        if og == ob == ag == ab == "bad":
            joint_inv.append(pid)
        elif og == ob == ag == ab == "good":
            joint_ok.append(pid)
    rng = random.Random(20261225)
    controls = sorted(rng.sample(joint_ok, 10))
    return {
        "n_joint_inv": len(joint_inv),
        "n_controls": len(controls),
        "joint_inv_pairs": [by_pid[pid] for pid in joint_inv],
        "control_pairs": [by_pid[pid] for pid in controls],
    }


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    pairs = json.loads(EXP31_PAIRS.read_text(encoding="utf-8"))
    if isinstance(pairs, dict):
        pairs = pairs["pairs"]
    split27 = json.loads(EXP27_SPLIT.read_text(encoding="utf-8"))

    pt_calls, pt_meta = build_exp32_mixed_batches(pairs)
    pw_calls = build_exp32_pw_neutral(pairs)
    e27_calls = build_exp27_calls(split27)
    adj_pkt = export_adjudication_packet(pairs)

    (OUT_DIR / "plan_exp32a_pt_mixed.json").write_text(json.dumps(pt_calls, indent=2), encoding="utf-8")
    (OUT_DIR / "plan_exp32_pw_neutral.json").write_text(json.dumps(pw_calls, indent=2), encoding="utf-8")
    (OUT_DIR / "plan_exp27_vllm.json").write_text(json.dumps(e27_calls, indent=2), encoding="utf-8")
    (OUT_DIR / "adjudication_packet_20.json").write_text(json.dumps(adj_pkt, indent=2), encoding="utf-8")

    manifest = {
        "exp": "32",
        "date": "2026-12-25",
        "pt_mixed_meta": pt_meta,
        "n_exp32_pt_calls": len(pt_calls),
        "n_exp32_pw_calls": len(pw_calls),
        "n_exp27_calls": len(e27_calls),
        "n_adj_joint_inv": adj_pkt["n_joint_inv"],
        "n_adj_controls": adj_pkt["n_controls"],
        "joint_inv_pair_ids": [p["pair_id"] for p in adj_pkt["joint_inv_pairs"]],
        "control_pair_ids": [p["pair_id"] for p in adj_pkt["control_pairs"]],
    }
    (EXP32 / "results").mkdir(parents=True, exist_ok=True)
    (EXP32 / "results/manifest_exp32.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(json.dumps(manifest, indent=2))


if __name__ == "__main__":
    main()
