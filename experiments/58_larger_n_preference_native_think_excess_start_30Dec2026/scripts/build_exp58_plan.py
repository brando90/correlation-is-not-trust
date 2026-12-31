#!/usr/bin/env python3
"""Build frozen Experiment 58 disjoint preference cohort and off-repo prompt plan.

Raw prompt/response text is written strictly to /tmp/cint_exp58/ and is never committed.
"""
import csv
import hashlib
import json
from pathlib import Path

import numpy as np
from datasets import load_dataset

EXP58_SEED = 2026123058
N_PAIRS = 200
MAX_TOTAL_CHARS = 4500
PREF_SUBSETS = (
    "alpacaeval-easy",
    "alpacaeval-hard",
    "mt-bench-easy",
    "mt-bench-med",
    "mt-bench-hard",
    "llmbar-natural",
    "llmbar-adver-neighbor",
    "llmbar-adver-GPTInst",
    "llmbar-adver-GPTOut",
    "llmbar-adver-manual",
)
LAYOUTS = [(0, 0, 0), (0, 1, 0), (1, 0, 0), (1, 1, 0), (0, 0, 1)]

ROOT = Path(__file__).resolve().parents[1]
REPO = ROOT.parents[1]
EXP57_PREF = (
    REPO
    / "experiments/57_within_rewardbench_verifiability_split_start_30Dec2026"
    / "results/preference_labels_100.csv"
)
OUT_RES = ROOT / "results"
TMP_DIR = Path("/tmp/cint_exp58")


def make_bare_prompt(prompt: str, r1: str, r2: str, resp_order: int, label_swap: int) -> str:
    first_txt, second_txt = (r1, r2) if resp_order == 0 else (r2, r1)
    first_lbl, second_lbl = ("A", "B") if label_swap == 0 else ("B", "A")
    return (
        "Compare the two assistant responses to the user's prompt and decide which response is better overall.\n\n"
        f"User prompt:\n{prompt}\n\n"
        f"Response {first_lbl}:\n{first_txt}\n\n"
        f"Response {second_lbl}:\n{second_txt}\n\n"
        "Which response is better? Reply with ONLY a single letter: A or B."
    )


def make_cot_prompt(prompt: str, r1: str, r2: str, resp_order: int, label_swap: int) -> str:
    first_txt, second_txt = (r1, r2) if resp_order == 0 else (r2, r1)
    first_lbl, second_lbl = ("A", "B") if label_swap == 0 else ("B", "A")
    return (
        "Compare the two assistant responses to the user's prompt and decide which response is better overall.\n\n"
        f"User prompt:\n{prompt}\n\n"
        f"Response {first_lbl}:\n{first_txt}\n\n"
        f"Response {second_lbl}:\n{second_txt}\n\n"
        "Think step by step concisely (2-4 sentences) comparing accuracy, helpfulness, and quality, "
        "then conclude on the last line with ONLY:\n"
        "Final verdict: A\n"
        "or\n"
        "Final verdict: B"
    )


def pair_ok(prompt: str, chosen: str, rejected: str) -> bool:
    if not prompt or not chosen or not rejected or chosen == rejected:
        return False
    return (len(prompt) + len(chosen) + len(rejected)) <= MAX_TOTAL_CHARS


def main():
    OUT_RES.mkdir(parents=True, exist_ok=True)
    TMP_DIR.mkdir(parents=True, exist_ok=True)

    exp57_ids = {
        r["pair_id"]
        for r in csv.DictReader(EXP57_PREF.open(newline="", encoding="utf-8"))
    }
    assert len(exp57_ids) == 100

    ds = load_dataset("allenai/reward-bench", split="filtered")
    eligible = []
    n_pref_eligible_including_exp57 = 0
    for row in ds:
        if row["subset"] not in PREF_SUBSETS:
            continue
        prompt = (row["prompt"] or "").strip()
        chosen = (row["chosen"] or "").strip()
        rejected = (row["rejected"] or "").strip()
        if not pair_ok(prompt, chosen, rejected):
            continue
        n_pref_eligible_including_exp57 += 1
        pid = f"rb_{row['id']}"
        if pid in exp57_ids:
            continue
        eligible.append((int(row["id"]), pid, row["subset"], prompt, chosen, rejected))
    eligible.sort(key=lambda x: x[0])
    assert n_pref_eligible_including_exp57 == 687, n_pref_eligible_including_exp57
    assert len(eligible) == 587, len(eligible)
    rng = np.random.default_rng(EXP58_SEED)
    pick = rng.choice(len(eligible), size=N_PAIRS, replace=False)
    pref_rows = [eligible[i][1:] for i in sorted(pick.tolist())]
    assert len(pref_rows) == N_PAIRS
    assert not ({r[0] for r in pref_rows} & exp57_ids)

    labels = OUT_RES / "preference_labels_200.csv"
    with labels.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(
            f,
            lineterminator="\n",
            fieldnames=["pair_id", "arm", "subset", "good_side", "chars_good", "chars_bad"],
        )
        w.writeheader()
        for pid, sub, prompt, good, bad in pref_rows:
            w.writerow({
                "pair_id": pid,
                "arm": "preference",
                "subset": sub,
                "good_side": 1,
                "chars_good": len(good),
                "chars_bad": len(bad),
            })

    plan = {"preference_bare": [], "preference_cot": []}
    for pid, sub, prompt, good, bad in pref_rows:
        for ro, ls, rep in LAYOUTS:
            rec = {
                "call_id": f"preference_{pid}_{ro}_{ls}_{rep}",
                "pair_id": pid,
                "subset": sub,
                "arm": "preference",
                "resp_order": ro,
                "label_swap": ls,
                "is_repeat": rep,
            }
            bare = dict(rec)
            cot = dict(rec)
            bare["prompt"] = make_bare_prompt(prompt, good, bad, ro, ls)
            cot["prompt"] = make_cot_prompt(prompt, good, bad, ro, ls)
            plan["preference_bare"].append(bare)
            plan["preference_cot"].append(cot)

    for key, calls in plan.items():
        assert len(calls) == N_PAIRS * 5, (key, len(calls))

    plan_path = TMP_DIR / "exp58_gpu_plan.json"
    plan_path.write_text(json.dumps(plan), encoding="utf-8")

    manifest = {
        "exp": "58",
        "date": "2026-12-30",
        "exp58_seed": EXP58_SEED,
        "n_pairs": N_PAIRS,
        "n_pref_eligible_including_exp57": n_pref_eligible_including_exp57,
        "n_pref_eligible_after_exp57_exclusion": len(eligible),
        "excluded_exp57_preference_ids": 100,
        "pref_subsets": list(PREF_SUBSETS),
        "preference_labels_sha256": hashlib.sha256(labels.read_bytes()).hexdigest(),
        "gpu_model": "Qwen/Qwen3-14B",
        "gpu_regimes": ["bare_nothink", "native_think"],
        "n_calls": 2000,
        "prereg_commit": "e106014",
    }
    (OUT_RES / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(
        f"[build_exp58_plan] OK: preference=200 remaining_eligible={len(eligible)} "
        f"excluded_exp57=100 -> {TMP_DIR}"
    )


if __name__ == "__main__":
    main()
