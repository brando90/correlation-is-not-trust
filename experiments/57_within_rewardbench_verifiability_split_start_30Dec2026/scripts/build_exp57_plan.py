#!/usr/bin/env python3
"""Build frozen Experiment 57 cohorts and off-repo prompt plans (/tmp/cint_exp57/).

Raw prompt/response text is written strictly to /tmp/cint_exp57/ and is never committed.
"""
import csv
import hashlib
import json
from pathlib import Path

import numpy as np
from datasets import load_dataset

EXP57_SEED = 2026123057
N_PER_ARM = 100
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
EXP56_RB = (
    REPO
    / "experiments/56_controlled_reasoning_ablation_and_frontier_bare_start_29Dec2026"
    / "results/rb_labels_200.csv"
)
OUT_RES = ROOT / "results"
TMP_DIR = Path("/tmp/cint_exp57")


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

    ds = load_dataset("allenai/reward-bench", split="filtered")
    by_id = {f"rb_{row['id']}": row for row in ds}

    exp56 = list(csv.DictReader(EXP56_RB.open(newline="", encoding="utf-8")))
    ver_ids = [r["pair_id"] for r in exp56 if int(r["in_frontier_100"]) == 1]
    assert len(ver_ids) == N_PER_ARM
    ver_rows = []
    for pid in ver_ids:
        row = by_id[pid]
        prompt = (row["prompt"] or "").strip()
        chosen = (row["chosen"] or "").strip()
        rejected = (row["rejected"] or "").strip()
        assert pair_ok(prompt, chosen, rejected), pid
        assert row["subset"] in ("math-prm", "hep-python")
        ver_rows.append((pid, row["subset"], prompt, chosen, rejected))
    assert sum(1 for r in ver_rows if r[1] == "math-prm") == 50
    assert sum(1 for r in ver_rows if r[1] == "hep-python") == 50

    eligible = []
    for row in ds:
        if row["subset"] not in PREF_SUBSETS:
            continue
        prompt = (row["prompt"] or "").strip()
        chosen = (row["chosen"] or "").strip()
        rejected = (row["rejected"] or "").strip()
        if not pair_ok(prompt, chosen, rejected):
            continue
        eligible.append((int(row["id"]), f"rb_{row['id']}", row["subset"], prompt, chosen, rejected))
    eligible.sort(key=lambda x: x[0])
    assert len(eligible) >= N_PER_ARM
    rng = np.random.default_rng(EXP57_SEED)
    pick = rng.choice(len(eligible), size=N_PER_ARM, replace=False)
    pref_rows = [eligible[i][1:] for i in sorted(pick.tolist())]
    assert len(pref_rows) == N_PER_ARM

    def write_labels(path: Path, rows, arm: str):
        with path.open("w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(
                f,
                lineterminator="\n",
                fieldnames=["pair_id", "arm", "subset", "good_side", "chars_good", "chars_bad"],
            )
            w.writeheader()
            for pid, sub, prompt, good, bad in rows:
                w.writerow({
                    "pair_id": pid,
                    "arm": arm,
                    "subset": sub,
                    "good_side": 1,
                    "chars_good": len(good),
                    "chars_bad": len(bad),
                })

    ver_labels = OUT_RES / "verifiable_labels_100.csv"
    pref_labels = OUT_RES / "preference_labels_100.csv"
    write_labels(ver_labels, ver_rows, "verifiable")
    write_labels(pref_labels, pref_rows, "preference")

    plan = {
        "verifiable_bare": [],
        "verifiable_cot": [],
        "preference_bare": [],
        "preference_cot": [],
    }
    for arm, rows in (("verifiable", ver_rows), ("preference", pref_rows)):
        for pid, sub, prompt, good, bad in rows:
            for ro, ls, rep in LAYOUTS:
                rec = {
                    "call_id": f"{arm}_{pid}_{ro}_{ls}_{rep}",
                    "pair_id": pid,
                    "subset": sub,
                    "arm": arm,
                    "resp_order": ro,
                    "label_swap": ls,
                    "is_repeat": rep,
                }
                bare = dict(rec)
                cot = dict(rec)
                bare["prompt"] = make_bare_prompt(prompt, good, bad, ro, ls)
                cot["prompt"] = make_cot_prompt(prompt, good, bad, ro, ls)
                plan[f"{arm}_bare"].append(bare)
                plan[f"{arm}_cot"].append(cot)

    for key, calls in plan.items():
        assert len(calls) == N_PER_ARM * 5, (key, len(calls))

    plan_path = TMP_DIR / "exp57_gpu_plan.json"
    plan_path.write_text(json.dumps(plan), encoding="utf-8")

    manifest = {
        "exp": "57",
        "date": "2026-12-30",
        "exp57_seed": EXP57_SEED,
        "n_per_arm": N_PER_ARM,
        "n_pref_eligible": len(eligible),
        "pref_subsets": list(PREF_SUBSETS),
        "verifiable_labels_sha256": hashlib.sha256(ver_labels.read_bytes()).hexdigest(),
        "preference_labels_sha256": hashlib.sha256(pref_labels.read_bytes()).hexdigest(),
        "gpu_model": "Qwen/Qwen3-14B",
        "gpu_regimes": ["bare_nothink", "native_think"],
        "n_calls": 2000,
    }
    (OUT_RES / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(
        f"[build_exp57_plan] OK: verifiable=100 preference=100 eligible_pref={len(eligible)} -> {TMP_DIR}"
    )


if __name__ == "__main__":
    main()
