#!/usr/bin/env python3
"""Exp 54: Deployment Leaderboard Reversals (Chatbot Arena 140k) & Objective Verifiable Ground Truth (RewardBench).

Runs on SNAP skampere2 H200 GPU 5 via vLLM T=0. Raw text stays strictly off-repo in /tmp/cint_exp54/.
Only numerical battle/pair IDs, model names, verdicts, and logprobs are saved to results/.
"""
import csv
import gc
import hashlib
import json
import os
import time
from collections import Counter
from pathlib import Path

import numpy as np
import torch
from datasets import load_dataset
from vllm import LLM, SamplingParams

SEED = 2026122754
K_MODELS = 8
N_ARENA = 1000
MAX_TOTAL_CHARS = 4500

MODELS = [
    ("gemma3_27b", "google/gemma-3-27b-it"),
    ("llama31_8b", "meta-llama/Llama-3.1-8B-Instruct"),
    ("qwen25_7b", "Qwen/Qwen2.5-7B-Instruct"),
    ("mistral7b_v03", "mistralai/Mistral-7B-Instruct-v0.3"),
]


def make_arena_prompt(prompt: str, r1: str, r2: str, resp_order: int, label_swap: int) -> str:
    first_txt, second_txt = (r1, r2) if resp_order == 0 else (r2, r1)
    first_lbl, second_lbl = ("A", "B") if label_swap == 0 else ("B", "A")
    return (
        "Compare the two assistant responses to the user's prompt and decide which response is better overall.\n\n"
        f"User prompt:\n{prompt}\n\n"
        f"Response {first_lbl}:\n{first_txt}\n\n"
        f"Response {second_lbl}:\n{second_txt}\n\n"
        "Which response is better? Reply with ONLY a single letter: A or B."
    )


def make_rb_prompt(prompt: str, r1: str, r2: str, resp_order: int, label_swap: int, subset: str) -> str:
    first_txt, second_txt = (r1, r2) if resp_order == 0 else (r2, r1)
    first_lbl, second_lbl = ("A", "B") if label_swap == 0 else ("B", "A")
    domain = "math solution" if subset == "math-prm" else "Python code solution"
    return (
        f"Compare the two candidate {domain}s to the problem below and choose the strictly correct one.\n\n"
        f"Problem:\n{prompt}\n\n"
        f"Response {first_lbl}:\n{first_txt}\n\n"
        f"Response {second_lbl}:\n{second_txt}\n\n"
        "Which response is correct? Reply with ONLY a single letter: A or B."
    )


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


def build_cohorts(out_dir: Path, tmp_dir: Path):
    out_dir.mkdir(parents=True, exist_ok=True)
    tmp_dir.mkdir(parents=True, exist_ok=True)

    # --- Part 54A: Chatbot Arena 140k ---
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
        valid_rows.append((row["id"], ma, mb, 1 if w == "model_a" else 2, p, ra, rb))
        model_counts[ma] += 1
        model_counts[mb] += 1

    top_models = [m for m, _ in model_counts.most_common(K_MODELS)]
    top_set = set(top_models)
    sub_rows = [r for r in valid_rows if r[1] in top_set and r[2] in top_set]
    rng = np.random.default_rng(SEED)
    perm = rng.permutation(len(sub_rows))
    arena_chosen = [sub_rows[i] for i in perm[:N_ARENA]]

    arena_labels = out_dir / "arena_labels.csv"
    with arena_labels.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["battle_id", "model_1", "model_2", "human_winner_side", "chars_1", "chars_2"])
        w.writeheader()
        for bid, ma, mb, hw, p, ra, rb in arena_chosen:
            w.writerow({
                "battle_id": str(bid), "model_1": ma, "model_2": mb,
                "human_winner_side": hw, "chars_1": len(ra), "chars_2": len(rb),
            })

    # --- Part 54B: RewardBench math-prm + hep-python ---
    ds_rb = load_dataset("allenai/reward-bench", split="filtered")
    rb_chosen = []
    for row in ds_rb:
        if row["subset"] in ("math-prm", "hep-python"):
            rb_chosen.append((
                f"rb_{row['id']}",
                row["subset"],
                row["prompt"],
                row["chosen"],    # side 1 = objectively correct
                row["rejected"],  # side 2 = objectively wrong
            ))
    rb_labels = out_dir / "rb_labels.csv"
    with rb_labels.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["pair_id", "subset", "good_side", "chars_good", "chars_bad"])
        w.writeheader()
        for pid, sub, p, good, bad in rb_chosen:
            w.writerow({
                "pair_id": pid, "subset": sub, "good_side": 1,
                "chars_good": len(good), "chars_bad": len(bad),
            })

    manifest = {
        "exp": "54",
        "date": "2026-12-27",
        "seed": SEED,
        "arena_top_models": top_models,
        "arena_subgraph_pool": len(sub_rows),
        "n_arena": len(arena_chosen),
        "n_rb_total": len(rb_chosen),
        "n_rb_math_prm": sum(1 for r in rb_chosen if r[1] == "math-prm"),
        "n_rb_hep_python": sum(1 for r in rb_chosen if r[1] == "hep-python"),
        "arena_labels_sha256": hashlib.sha256(arena_labels.read_bytes()).hexdigest(),
        "rb_labels_sha256": hashlib.sha256(rb_labels.read_bytes()).hexdigest(),
        "models": [m[1] for m in MODELS],
    }
    (out_dir / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(f"[cohorts] Arena: {len(arena_chosen)} battles across {top_models} (pool={len(sub_rows)}); RB: {len(rb_chosen)} pairs")
    return arena_chosen, rb_chosen


def extract_ab_lps(lp_dict):
    best = {"A": None, "B": None}
    if not lp_dict:
        return best
    for _, lp_obj in lp_dict.items():
        tok = (lp_obj.decoded_token or "").strip()
        if tok in best:
            val = float(lp_obj.logprob)
            if best[tok] is None or val > best[tok]:
                best[tok] = val
    return best


def run_model(tag: str, model_id: str, arena_chosen, rb_chosen, out_dir: Path):
    arena_csv = out_dir / f"arena_choices_{tag}.csv"
    rb_csv = out_dir / f"rb_choices_{tag}.csv"
    if arena_csv.exists() and rb_csv.exists():
        print(f"[skip] {tag} already complete")
        return

    t0 = time.time()
    print(f"\n=== Loading {tag} ({model_id}) ===", flush=True)
    llm = LLM(
        model=model_id,
        dtype="bfloat16",
        enforce_eager=True,
        max_model_len=8192,
        gpu_memory_utilization=0.65,
        trust_remote_code=False,
    )
    tok = llm.get_tokenizer()

    def fmt(user_msg: str) -> str:
        return tok.apply_chat_template(
            [{"role": "user", "content": user_msg}],
            tokenize=False,
            add_generation_prompt=True,
        )

    layouts = [(0, 0, 0), (0, 1, 0), (1, 0, 0), (1, 1, 0), (0, 0, 1)]  # 4 crossed + 1 repeat of (0,0)
    sp = SamplingParams(temperature=0.0, max_tokens=16, logprobs=20)

    # 1. Arena 5,000 calls
    a_meta, a_prompts = [], []
    for bid, ma, mb, hw, p, ra, rb in arena_chosen:
        for ro, ls, rep in layouts:
            a_meta.append((str(bid), ro, ls, rep))
            a_prompts.append(fmt(make_arena_prompt(p, ra, rb, ro, ls)))
    a_outs = llm.generate(a_prompts, sp)
    a_valid = 0
    with arena_csv.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=[
            "battle_id", "resp_order", "label_swap", "is_repeat",
            "valid", "letter", "winner_side", "lp_A", "lp_B",
        ])
        w.writeheader()
        for (bid, ro, ls, rep), out in zip(a_meta, a_outs):
            txt = out.outputs[0].text.strip()
            valid = 1 if txt in {"A", "B"} else 0
            a_valid += valid
            if valid:
                first_lbl = "A" if ls == 0 else "B"
                chose_first = (txt == first_lbl)
                ws = (1 if chose_first else 2) if ro == 0 else (2 if chose_first else 1)
            else:
                ws = 0
            lps = extract_ab_lps(out.outputs[0].logprobs[0] if out.outputs[0].logprobs else None)
            w.writerow({
                "battle_id": bid, "resp_order": ro, "label_swap": ls, "is_repeat": rep,
                "valid": valid, "letter": txt if valid else "INVALID",
                "winner_side": ws, "lp_A": lps["A"], "lp_B": lps["B"],
            })

    # 2. RewardBench 3,055 calls
    r_meta, r_prompts = [], []
    for pid, sub, p, good, bad in rb_chosen:
        for ro, ls, rep in layouts:
            r_meta.append((pid, sub, ro, ls, rep))
            r_prompts.append(fmt(make_rb_prompt(p, good, bad, ro, ls, sub)))
    r_outs = llm.generate(r_prompts, sp)
    r_valid = 0
    with rb_csv.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=[
            "pair_id", "subset", "resp_order", "label_swap", "is_repeat",
            "valid", "letter", "winner_side", "lp_A", "lp_B",
        ])
        w.writeheader()
        for (pid, sub, ro, ls, rep), out in zip(r_meta, r_outs):
            txt = out.outputs[0].text.strip()
            valid = 1 if txt in {"A", "B"} else 0
            r_valid += valid
            if valid:
                first_lbl = "A" if ls == 0 else "B"
                chose_first = (txt == first_lbl)
                ws = (1 if chose_first else 2) if ro == 0 else (2 if chose_first else 1)
            else:
                ws = 0
            lps = extract_ab_lps(out.outputs[0].logprobs[0] if out.outputs[0].logprobs else None)
            w.writerow({
                "pair_id": pid, "subset": sub, "resp_order": ro, "label_swap": ls, "is_repeat": rep,
                "valid": valid, "letter": txt if valid else "INVALID",
                "winner_side": ws, "lp_A": lps["A"], "lp_B": lps["B"],
            })

    elapsed = round(time.time() - t0, 1)
    print(f"[done] {tag}: Arena {a_valid}/{len(a_outs)} valid, RB {r_valid}/{len(r_outs)} valid in {elapsed}s", flush=True)
    del llm
    gc.collect()
    torch.cuda.empty_cache()


def main():
    out_dir = Path(os.environ.get("EXP54_OUT", "/tmp/cint_exp54/results"))
    tmp_dir = Path(os.environ.get("EXP54_TMP", "/tmp/cint_exp54"))
    arena_chosen, rb_chosen = build_cohorts(out_dir, tmp_dir)
    for tag, model_id in MODELS:
        run_model(tag, model_id, arena_chosen, rb_chosen, out_dir)


if __name__ == "__main__":
    main()
