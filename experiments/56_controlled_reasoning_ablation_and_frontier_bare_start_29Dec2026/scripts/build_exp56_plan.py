#!/usr/bin/env python3
"""Build frozen Experiment 56 cohorts and off-repo prompt plans (/tmp/cint_exp56/).
Reuses exact Exp 54/55 datasets and seeds so N=400 Arena strictly contains Exp 55's N=160
and n=200 RewardBench strictly contains Exp 55's n=100.
Raw text is written strictly to /tmp/cint_exp56/ (never committed to repo).
"""
import csv
import hashlib
import json
from collections import Counter
from pathlib import Path

import numpy as np
from datasets import load_dataset

EXP54_SEED = 2026122754
EXP55_SEED = 2026122855
EXP56_SEED = 2026122956
K_MODELS = 8
N_ARENA_54 = 1000
N_ARENA_56 = 400
N_ARENA_160 = 160
N_RB_MATH_55 = 50
N_RB_CODE_55 = 50
N_RB_MATH_56 = 100
N_RB_CODE_56 = 100
MAX_TOTAL_CHARS = 4500

ROOT = Path(__file__).resolve().parents[1]
REPO = ROOT.parents[1]
EXP55_RES = REPO / "experiments/55_cot_arena_leaderboard_and_objective_truth_start_28Dec2026/results"
OUT_RES = ROOT / "results"
TMP_DIR = Path("/tmp/cint_exp56")


def extract_msg_text(msg) -> str:
    content = msg.get("content", "")
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts = []
        for c in content:
            if isinstance(c, dict) and c.get("type") == "text":
                parts.append(str(c.get("text", "")))
            elif isinstance(c, str):
                parts.append(c)
        return "\n".join(parts)
    return str(content)


def make_arena_bare_prompt(prompt: str, r1: str, r2: str, resp_order: int, label_swap: int) -> str:
    first_txt, second_txt = (r1, r2) if resp_order == 0 else (r2, r1)
    first_lbl, second_lbl = ("A", "B") if label_swap == 0 else ("B", "A")
    return (
        "Compare the two assistant responses to the user's prompt and decide which response is better overall.\n\n"
        f"User prompt:\n{prompt}\n\n"
        f"Response {first_lbl}:\n{first_txt}\n\n"
        f"Response {second_lbl}:\n{second_txt}\n\n"
        "Which response is better? Reply with ONLY a single letter: A or B."
    )


def make_arena_cot_prompt(prompt: str, r1: str, r2: str, resp_order: int, label_swap: int) -> str:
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


def make_rb_bare_prompt(prompt: str, r1: str, r2: str, resp_order: int, label_swap: int, subset: str) -> str:
    first_txt, second_txt = (r1, r2) if resp_order == 0 else (r2, r1)
    first_lbl, second_lbl = ("A", "B") if label_swap == 0 else ("B", "A")
    domain = "math solution" if subset == "math-prm" else "Python code solution"
    return (
        f"Compare the two candidate {domain}s to the problem below and choose the strictly correct one.\n\n"
        f"Problem:\n{prompt}\n\n"
        f"Response {first_lbl}:\n{first_txt}\n\n"
        f"Response {second_lbl}:\n{second_txt}\n\n"
        "Which response is strictly correct? Reply with ONLY a single letter: A or B."
    )


def make_rb_cot_prompt(prompt: str, r1: str, r2: str, resp_order: int, label_swap: int, subset: str) -> str:
    first_txt, second_txt = (r1, r2) if resp_order == 0 else (r2, r1)
    first_lbl, second_lbl = ("A", "B") if label_swap == 0 else ("B", "A")
    domain = "math solution" if subset == "math-prm" else "Python code solution"
    return (
        f"Compare the two candidate {domain}s to the problem below and choose the strictly correct one.\n\n"
        f"Problem:\n{prompt}\n\n"
        f"Response {first_lbl}:\n{first_txt}\n\n"
        f"Response {second_lbl}:\n{second_txt}\n\n"
        "Think step by step concisely (2-4 sentences) checking mathematical or code correctness, "
        "then conclude on the last line with ONLY:\n"
        "Final verdict: A\n"
        "or\n"
        "Final verdict: B"
    )


def main():
    OUT_RES.mkdir(parents=True, exist_ok=True)
    TMP_DIR.mkdir(parents=True, exist_ok=True)

    # 1. Exact Arena 140k reconstruction + parity check with Exp 55
    ds_arena = load_dataset("lmarena-ai/arena-human-preference-140k", split="train")
    valid_rows = []
    model_counts = Counter()
    for row in ds_arena:
        if row.get("language") != "en":
            continue
        w = row.get("winner")
        if w not in ("model_a", "model_b"):
            continue
        ca, cb = row.get("conversation_a"), row.get("conversation_b")
        if not isinstance(ca, list) or not isinstance(cb, list) or len(ca) != 2 or len(cb) != 2:
            continue
        p = extract_msg_text(ca[0]).strip()
        ra = extract_msg_text(ca[1]).strip()
        rb = extract_msg_text(cb[1]).strip()
        if not p or not ra or not rb or ra == rb:
            continue
        if len(p) + len(ra) + len(rb) > MAX_TOTAL_CHARS:
            continue
        ma, mb = row["model_a"], row["model_b"]
        if ma == mb:
            continue
        valid_rows.append((str(row["id"]), ma, mb, 1 if w == "model_a" else 2, p, ra, rb))
        model_counts[ma] += 1
        model_counts[mb] += 1

    top_models = [m for m, _ in model_counts.most_common(K_MODELS)]
    top_set = set(top_models)
    sub_rows = [r for r in valid_rows if r[1] in top_set and r[2] in top_set]
    rng54 = np.random.default_rng(EXP54_SEED)
    perm = rng54.permutation(len(sub_rows))
    arena_1000 = [sub_rows[i] for i in perm[:N_ARENA_54]]
    arena_400 = arena_1000[:N_ARENA_56]

    # Parity check against Exp 55 arena_labels.csv
    exp55_arena = list(csv.DictReader((EXP55_RES / "arena_labels.csv").open(newline="", encoding="utf-8")))
    assert [r[0] for r in arena_400] == [r["battle_id"] for r in exp55_arena[:N_ARENA_56]], "Arena ID parity mismatch!"

    pairs_seen = set(tuple(sorted((r[1], r[2]))) for r in arena_400)
    assert len(pairs_seen) == 28, f"Expected 28 pairs, got {len(pairs_seen)}"

    arena_labels = OUT_RES / "arena_labels_400.csv"
    with arena_labels.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, lineterminator="\n", fieldnames=[
            "battle_id", "model_1", "model_2", "human_winner_side",
            "chars_1", "chars_2", "in_frontier_160",
        ])
        w.writeheader()
        for idx, (bid, ma, mb, hw, p, ra, rb) in enumerate(arena_400):
            w.writerow({
                "battle_id": bid, "model_1": ma, "model_2": mb,
                "human_winner_side": hw, "chars_1": len(ra), "chars_2": len(rb),
                "in_frontier_160": 1 if idx < N_ARENA_160 else 0,
            })

    # 2. Exact RewardBench reconstruction + Exp 55 superset sampling
    ds_rb = load_dataset("allenai/reward-bench", split="filtered")
    rb_all = []
    for row in ds_rb:
        if row["subset"] in ("math-prm", "hep-python"):
            rb_all.append((f"rb_{row['id']}", row["subset"], row["prompt"], row["chosen"], row["rejected"]))

    exp55_rb = list(csv.DictReader((EXP55_RES / "rb_labels.csv").open(newline="", encoding="utf-8")))
    assert [r[0] for r in rb_all] == [r["pair_id"] for r in exp55_rb], "RB ID parity mismatch!"
    exp55_f100_ids = {r["pair_id"] for r in exp55_rb if int(r["in_frontier_100"]) == 1}
    assert len(exp55_f100_ids) == 100

    rem_math = [i for i, r in enumerate(rb_all) if r[1] == "math-prm" and r[0] not in exp55_f100_ids]
    rem_code = [i for i, r in enumerate(rb_all) if r[1] == "hep-python" and r[0] not in exp55_f100_ids]
    rng56 = np.random.default_rng(EXP56_SEED)
    add_math = set(rng56.choice(rem_math, size=N_RB_MATH_56 - N_RB_MATH_55, replace=False).tolist())
    add_code = set(rng56.choice(rem_code, size=N_RB_CODE_56 - N_RB_CODE_55, replace=False).tolist())

    rb_200 = [r for i, r in enumerate(rb_all) if (r[0] in exp55_f100_ids or i in add_math or i in add_code)]
    assert len(rb_200) == 200
    assert sum(1 for r in rb_200 if r[1] == "math-prm") == 100
    assert sum(1 for r in rb_200 if r[1] == "hep-python") == 100

    rb_labels = OUT_RES / "rb_labels_200.csv"
    with rb_labels.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, lineterminator="\n", fieldnames=[
            "pair_id", "subset", "good_side", "chars_good", "chars_bad", "in_frontier_100",
        ])
        w.writeheader()
        for pid, sub, p, good, bad in rb_200:
            w.writerow({
                "pair_id": pid, "subset": sub, "good_side": 1,
                "chars_good": len(good), "chars_bad": len(bad),
                "in_frontier_100": 1 if pid in exp55_f100_ids else 0,
            })

    # 3. Export off-repo plans to /tmp/cint_exp56/
    layouts = [(0, 0, 0), (0, 1, 0), (1, 0, 0), (1, 1, 0), (0, 0, 1)]
    gpu_plan = {"arena_bare": [], "arena_cot": [], "rb_bare": [], "rb_cot": []}
    for bid, ma, mb, hw, p, ra, rb in arena_400:
        for ro, ls, rep in layouts:
            gpu_plan["arena_bare"].append({
                "call_id": f"arena_{bid}_{ro}_{ls}_{rep}", "battle_id": bid,
                "resp_order": ro, "label_swap": ls, "is_repeat": rep,
                "prompt": make_arena_bare_prompt(p, ra, rb, ro, ls),
            })
            gpu_plan["arena_cot"].append({
                "call_id": f"arena_{bid}_{ro}_{ls}_{rep}", "battle_id": bid,
                "resp_order": ro, "label_swap": ls, "is_repeat": rep,
                "prompt": make_arena_cot_prompt(p, ra, rb, ro, ls),
            })

    for pid, sub, p, good, bad in rb_200:
        for ro, ls, rep in layouts:
            gpu_plan["rb_bare"].append({
                "call_id": f"rb_{pid}_{ro}_{ls}_{rep}", "pair_id": pid, "subset": sub,
                "resp_order": ro, "label_swap": ls, "is_repeat": rep,
                "prompt": make_rb_bare_prompt(p, good, bad, ro, ls, sub),
            })
            gpu_plan["rb_cot"].append({
                "call_id": f"rb_{pid}_{ro}_{ls}_{rep}", "pair_id": pid, "subset": sub,
                "resp_order": ro, "label_swap": ls, "is_repeat": rep,
                "prompt": make_rb_cot_prompt(p, good, bad, ro, ls, sub),
            })

    gpu_plan_path = TMP_DIR / "exp56_gpu_plan.json"
    gpu_plan_path.write_text(json.dumps(gpu_plan), encoding="utf-8")

    # Part 56B frontier bare-letter Arena plan (N=160 -> 800 calls)
    frontier_bare_plan = {"arena": gpu_plan["arena_bare"][:N_ARENA_160 * 5]}
    assert len(frontier_bare_plan["arena"]) == 800
    frontier_plan_path = TMP_DIR / "exp56_frontier_bare_plan.json"
    frontier_plan_path.write_text(json.dumps(frontier_bare_plan), encoding="utf-8")

    manifest = {
        "exp": "56",
        "date": "2026-12-29",
        "exp54_seed": EXP54_SEED,
        "exp55_seed": EXP55_SEED,
        "exp56_seed": EXP56_SEED,
        "arena_top_models": top_models,
        "n_arena_56": len(arena_400),
        "n_arena_frontier_160": N_ARENA_160,
        "n_rb_56": len(rb_200),
        "n_rb_frontier_100": len(exp55_f100_ids),
        "arena_labels_sha256": hashlib.sha256(arena_labels.read_bytes()).hexdigest(),
        "rb_labels_sha256": hashlib.sha256(rb_labels.read_bytes()).hexdigest(),
        "gpu_models": ["Qwen/Qwen3-14B", "Qwen/Qwen3.6-27B"],
        "gpu_regimes": ["bare_nothink", "cot_nothink", "native_think"],
        "frontier_bare_model": "gpt-6-astra",
    }
    (OUT_RES / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(f"[build_exp56_plan] OK: Arena=400 (pairs=28), RB=200 (100+100), frontier_bare=800 -> {TMP_DIR}")


if __name__ == "__main__":
    main()
