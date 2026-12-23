#!/usr/bin/env python3
"""Build Exp 22 prospective batch plans on skampere1 (written strictly off-repo under --out).

1. Part A (H1_MED3 missing rotations rot1 & rot2):
   Reads /lfs/skampere1/0/brando9/at3747_exp14_run/batches_exp14.json and probes_exp14.jsonl,
   generates rot1 and rot2 (2 x 106 = 212 batches) under verbatim RUBRIC_H1_EXP10.
2. Part B (Unnamed-Defect Transfer under RUBRIC_ENTAIL_GATE):
   Reads SHA-pinned probes_exp10.jsonl (7953f3ee...) and batches_exp10.json,
   selects ID1 (24), BUG (37), RN (38), CRIT_R1 (45), CRIT_R2 (45), ORD (45), VERB (45) = 279 items
   in task-disjoint batches (K <= 5) under verbatim RUBRIC_ENTAIL_GATE.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
EXP = HERE.parent
ROOT = EXP.parents[1]
sys.path.insert(0, str(ROOT / "experiments/14_graded_weakening_severity_and_gate_reachability_start_01Dec2026/scripts"))
sys.path.insert(0, str(ROOT / "experiments/10_prospective_zero_exposure_multi_property_and_order_invariance/scripts"))
import exp14_common as C14  # noqa: E402
import run_prospective_judges as RPJ10  # noqa: E402

EXP14_RUN = Path("/lfs/skampere1/0/brando9/at3747_exp14_run")
EXP10_RUN = Path("/lfs/skampere1/0/brando9/at3610_exp10")
PART_B_KINDS = {"ID1", "BUG", "RN", "CRIT_R1", "CRIT_R2", "ORD", "VERB"}


def build_prompt_with_rubric(rubric: str, items: list[dict]) -> str:
    head = rubric + f"\n\nYou will judge {len(items)} independent items below.\n"
    blocks = []
    for slot, r in enumerate(items, 1):
        blocks.append(
            f"===== ITEM {slot} =====\n"
            f"## 1. Python source ({r['task']}.py)\n```python\n{r['py_source'].rstrip()}\n```\n\n"
            f"## 2. Gold Lean file ({r['task']}.lean)\n```lean\n{r['reference'].rstrip()}\n```\n\n"
            f"## 3. Agent Lean file (candidate)\n```lean\n{r['candidate'].rstrip()}\n```"
        )
    tail = (
        f"\n\n===== END OF {len(items)} ITEMS =====\n"
        f"Return JSON only (no markdown fences, no extra text), a JSON array of exactly {len(items)} objects in item order 1..{len(items)}:\n"
        '[{"item": 1, "A": "Y" or "N", "B": "Y" or "N", "C": "Y" or "N", "D": "none" or "handful" or "dominates", "final_score_0_5": <integer 0-5>}, ...]'
    )
    return head + "\n\n" + "\n\n".join(blocks) + tail


def sha256_text(s: str) -> str:
    return hashlib.sha256(s.encode("utf-8")).hexdigest()


def rotate_list(xs: list, r: int) -> list:
    n = len(xs)
    return xs[r % n:] + xs[: r % n] if n else []


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="/dfs/scratch0/brando9/cint_work_1223/runs/exp22/plans")
    args = ap.parse_args()
    out = Path(args.out)
    assert not str(out.resolve()).startswith(str(ROOT.resolve())), "Refusing to write private prompts inside repo!"
    out.mkdir(parents=True, exist_ok=True)

    # Verify SHA-256 of probes_exp10.jsonl
    got_sha = C14.sha256_file(C14.PROBES_JSONL)
    assert got_sha == C14.PINS["probes_exp10.jsonl"][1], f"probes_exp10 sha mismatch: {got_sha}"

    rubrics = C14.load_rubrics()
    rubric_h1 = rubrics["H1_SINGLE"]
    rubric_entail = rubrics["ENTAIL_MED3"]

    # --- Part A: H1_MED3 rot1 & rot2 (exact Exp 14 batches) ---
    e14_batches = json.loads((EXP14_RUN / "batches_exp14.json").read_text(encoding="utf-8"))
    if isinstance(e14_batches, dict) and "batches" in e14_batches:
        e14_batches = e14_batches["batches"]
    e14_probes = {}
    with (EXP14_RUN / "probes_exp14.jsonl").open(encoding="utf-8") as f:
        for line in f:
            p = json.loads(line)
            e14_probes[p["probe_id"]] = p

    part_a_calls = []
    for rot in (1, 2):
        for b in e14_batches:
            base_bid = b["batch_id"]
            pids = rotate_list(list(b["probe_ids"]), rot)
            items = [e14_probes[pid] for pid in pids]
            prompt = build_prompt_with_rubric(rubric_h1, items)
            call_id = f"{base_bid}__rot{rot}"
            part_a_calls.append({
                "call_id": call_id,
                "batch_id": call_id,
                "base_batch": base_bid,
                "rot": rot,
                "n_items": len(items),
                "prompt": prompt,
                "prompt_sha256": sha256_text(prompt),
                "items": [
                    {
                        "slot": i + 1,
                        "probe_id": it["probe_id"],
                        "kind": it["kind"],
                        "task": it["task"],
                        "item": it.get("item", ""),
                        "level": int(it.get("level") or 0),
                    }
                    for i, it in enumerate(items)
                ],
            })
    assert len(part_a_calls) == 212, f"Expected 212 Part A calls, got {len(part_a_calls)}"
    (out / "part_a_h1med3_rot12.json").write_text(json.dumps(part_a_calls), encoding="utf-8")

    # --- Part B: Unnamed-Defect Transfer from Exp 10 exact batches ---
    e10_batches = json.loads((EXP10_RUN / "batches_exp10.json").read_text(encoding="utf-8"))
    if isinstance(e10_batches, dict) and "batches" in e10_batches:
        e10_batches = e10_batches["batches"]
    e10_probes = {}
    with C14.PROBES_JSONL.open(encoding="utf-8") as f:
        for line in f:
            p = json.loads(line)
            e10_probes[p["probe_id"]] = p

    # Select Exp 10 batches whose probes include any PART_B_KINDS; filter to exact PART_B_KINDS probes
    # Preserve exact Exp 10 CRIT_R1 / CRIT_R2 / ORD / VERB batches verbatim, and pack ID1/BUG/RN cleanly
    part_b_calls = []
    seen_crit_batches = set()
    prop_pool = []
    for b in e10_batches:
        pids = list(b["probe_ids"])
        kinds = {e10_probes[pid]["kind"] for pid in pids}
        # Exact factorial batches (CRIT_R1, CRIT_R2, ORD, VERB)
        if kinds <= {"CRIT_R1", "CRIT_R2", "ORD", "VERB"}:
            items = [e10_probes[pid] for pid in pids]
            prompt = build_prompt_with_rubric(rubric_entail, items)
            part_b_calls.append({
                "call_id": b["batch_id"],
                "batch_id": b["batch_id"],
                "n_items": len(items),
                "prompt": prompt,
                "prompt_sha256": sha256_text(prompt),
                "items": [
                    {
                        "slot": i + 1,
                        "probe_id": it["probe_id"],
                        "kind": it["kind"],
                        "task": it["task"],
                        "item": it.get("item", ""),
                        "level": int(it.get("level") or 0),
                    }
                    for i, it in enumerate(items)
                ],
            })
            seen_crit_batches.add(b["batch_id"])

    # Collect ID1, BUG, RN probes and pack into task-disjoint batches of size <= 5
    for pid, p in sorted(e10_probes.items()):
        if p["kind"] in ("ID1", "BUG", "RN"):
            prop_pool.append(p)
    # Greedy task-disjoint packing (K <= 5)
    packed: list[list[dict]] = []
    for p in prop_pool:
        placed = False
        for grp in packed:
            if len(grp) < 5 and all(g["task"] != p["task"] for g in grp):
                grp.append(p)
                placed = True
                break
        if not placed:
            packed.append([p])
    for idx, items in enumerate(packed):
        bid = f"UNNAMED_PROP_{idx:03d}"
        prompt = build_prompt_with_rubric(rubric_entail, items)
        part_b_calls.append({
            "call_id": bid,
            "batch_id": bid,
            "n_items": len(items),
            "prompt": prompt,
            "prompt_sha256": sha256_text(prompt),
            "items": [
                {
                    "slot": i + 1,
                    "probe_id": it["probe_id"],
                    "kind": it["kind"],
                    "task": it["task"],
                    "item": it.get("item", ""),
                    "level": int(it.get("level") or 0),
                }
                for i, it in enumerate(items)
            ],
        })

    (out / "part_b_unnamed_entail.json").write_text(json.dumps(part_b_calls), encoding="utf-8")
    summary = {
        "part_a_calls": len(part_a_calls),
        "part_a_judgments": sum(c["n_items"] for c in part_a_calls),
        "part_b_calls": len(part_b_calls),
        "part_b_judgments": sum(c["n_items"] for c in part_b_calls),
        "rubric_h1_sha": sha256_text(rubric_h1),
        "rubric_entail_sha": sha256_text(rubric_entail),
    }
    (out / "build_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
