#!/usr/bin/env python3
"""Exp 55 (GPU arm): Production CoT judging (max_tokens=512) with Gemma-3-27B on exact Exp 54 cohorts,
plus off-repo export of the pre-registered frontier subset (N=160 Arena, N=100 RewardBench) to /tmp/cint_exp55/.

Raw text stays strictly off-repo in /tmp/cint_exp55/. Only numeric IDs, validity, parsed verdicts,
winner sides, and output char/token lengths are written to results/.
"""
import csv
import gc
import hashlib
import json
import os
import re
import time
from collections import Counter
from pathlib import Path

import numpy as np
import torch
from datasets import load_dataset
from vllm import LLM, SamplingParams

EXP54_SEED = 2026122754
EXP55_SEED = 2026122855
K_MODELS = 8
N_ARENA = 1000
N_ARENA_FRONTIER = 160
N_RB_MATH_FRONTIER = 50
N_RB_CODE_FRONTIER = 50
MAX_TOTAL_CHARS = 4500

MODEL_TAG = "gemma3_27b_cot"
MODEL_ID = "google/gemma-3-27b-it"

VERDICT_RE = re.compile(r"final\s+verdict\s*:\s*\*{0,2}\s*([AB])\s*\*{0,2}(?:\b|[\s\.\!\)\]\*]*$)", re.IGNORECASE)
BARE_LINE_RE = re.compile(r"^\*{0,2}\s*([AB])\s*\*{0,2}\.?$", re.IGNORECASE)


def parse_cot_verdict(text: str):
    """Deterministic zero-retry parser for CoT verdicts."""
    if not text:
        return 0, "INVALID"
    matches = list(VERDICT_RE.finditer(text))
    if matches:
        return 1, matches[-1].group(1).upper()
    lines = [ln.strip() for ln in text.strip().splitlines() if ln.strip()]
    if lines:
        m = BARE_LINE_RE.match(lines[-1])
        if m:
            return 1, m.group(1).upper()
    return 0, "INVALID"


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


def build_cohorts_and_frontier_plan(out_dir: Path, tmp_dir: Path):
    out_dir.mkdir(parents=True, exist_ok=True)
    tmp_dir.mkdir(parents=True, exist_ok=True)

    # Exact Exp 54A cohort reconstruction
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
    rng54 = np.random.default_rng(EXP54_SEED)
    perm = rng54.permutation(len(sub_rows))
    arena_chosen = [sub_rows[i] for i in perm[:N_ARENA]]

    arena_labels = out_dir / "arena_labels.csv"
    with arena_labels.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["battle_id", "model_1", "model_2", "human_winner_side", "chars_1", "chars_2", "in_frontier_160"])
        w.writeheader()
        for idx, (bid, ma, mb, hw, p, ra, rb) in enumerate(arena_chosen):
            w.writerow({
                "battle_id": str(bid), "model_1": ma, "model_2": mb,
                "human_winner_side": hw, "chars_1": len(ra), "chars_2": len(rb),
                "in_frontier_160": 1 if idx < N_ARENA_FRONTIER else 0,
            })

    # Exact Exp 54B cohort reconstruction
    ds_rb = load_dataset("allenai/reward-bench", split="filtered")
    rb_chosen = []
    for row in ds_rb:
        if row["subset"] in ("math-prm", "hep-python"):
            rb_chosen.append((
                f"rb_{row['id']}",
                row["subset"],
                row["prompt"],
                row["chosen"],
                row["rejected"],
            ))

    rng55 = np.random.default_rng(EXP55_SEED)
    math_idx = [i for i, r in enumerate(rb_chosen) if r[1] == "math-prm"]
    code_idx = [i for i, r in enumerate(rb_chosen) if r[1] == "hep-python"]
    f_math = set(rng55.choice(math_idx, size=N_RB_MATH_FRONTIER, replace=False).tolist())
    f_code = set(rng55.choice(code_idx, size=N_RB_CODE_FRONTIER, replace=False).tolist())
    f_rb_set = f_math | f_code

    rb_labels = out_dir / "rb_labels.csv"
    with rb_labels.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["pair_id", "subset", "good_side", "chars_good", "chars_bad", "in_frontier_100"])
        w.writeheader()
        for idx, (pid, sub, p, good, bad) in enumerate(rb_chosen):
            w.writerow({
                "pair_id": pid, "subset": sub, "good_side": 1,
                "chars_good": len(good), "chars_bad": len(bad),
                "in_frontier_100": 1 if idx in f_rb_set else 0,
            })

    # Export strictly off-repo frontier plan to /tmp/cint_exp55/frontier_plan.json
    layouts = [(0, 0, 0), (0, 1, 0), (1, 0, 0), (1, 1, 0), (0, 0, 1)]
    frontier_arena_calls = []
    for bid, ma, mb, hw, p, ra, rb in arena_chosen[:N_ARENA_FRONTIER]:
        for ro, ls, rep in layouts:
            frontier_arena_calls.append({
                "call_id": f"arena_{bid}_{ro}_{ls}_{rep}",
                "kind": "arena",
                "battle_id": str(bid),
                "resp_order": ro,
                "label_swap": ls,
                "is_repeat": rep,
                "prompt": make_arena_cot_prompt(p, ra, rb, ro, ls),
            })

    frontier_rb_calls = []
    for idx, (pid, sub, p, good, bad) in enumerate(rb_chosen):
        if idx not in f_rb_set:
            continue
        for ro, ls, rep in layouts:
            frontier_rb_calls.append({
                "call_id": f"rb_{pid}_{ro}_{ls}_{rep}",
                "kind": "rb",
                "pair_id": pid,
                "subset": sub,
                "resp_order": ro,
                "label_swap": ls,
                "is_repeat": rep,
                "prompt": make_rb_cot_prompt(p, good, bad, ro, ls, sub),
            })

    plan_path = tmp_dir / "frontier_plan.json"
    plan_path.write_text(json.dumps({
        "arena": frontier_arena_calls,
        "rb": frontier_rb_calls,
    }), encoding="utf-8")

    manifest = {
        "exp": "55",
        "date": "2026-12-28",
        "exp54_seed": EXP54_SEED,
        "exp55_seed": EXP55_SEED,
        "arena_top_models": top_models,
        "n_arena_full": len(arena_chosen),
        "n_arena_frontier": N_ARENA_FRONTIER,
        "n_rb_full": len(rb_chosen),
        "n_rb_frontier": len(f_rb_set),
        "n_rb_frontier_math_prm": N_RB_MATH_FRONTIER,
        "n_rb_frontier_hep_python": N_RB_CODE_FRONTIER,
        "arena_labels_sha256": hashlib.sha256(arena_labels.read_bytes()).hexdigest(),
        "rb_labels_sha256": hashlib.sha256(rb_labels.read_bytes()).hexdigest(),
        "frontier_plan_calls_arena": len(frontier_arena_calls),
        "frontier_plan_calls_rb": len(frontier_rb_calls),
        "gpu_model": MODEL_ID,
        "gpu_max_tokens": 512,
        "frontier_model": "claude-opus-5-5",
    }
    (out_dir / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(
        f"[exp55 cohorts] Arena={len(arena_chosen)} (frontier={N_ARENA_FRONTIER}), "
        f"RB={len(rb_chosen)} (frontier={len(f_rb_set)}); exported {plan_path}",
        flush=True,
    )
    return arena_chosen, rb_chosen


def run_gemma_cot(arena_chosen, rb_chosen, out_dir: Path):
    arena_csv = out_dir / f"arena_choices_{MODEL_TAG}.csv"
    rb_csv = out_dir / f"rb_choices_{MODEL_TAG}.csv"
    if arena_csv.exists() and rb_csv.exists():
        print(f"[skip] {MODEL_TAG} already complete", flush=True)
        return

    gpu_util = float(os.environ.get("EXP55_GPU_UTIL", "0.42"))
    tp_size = int(os.environ.get("EXP55_TP", "1"))
    eager = os.environ.get("EXP55_EAGER", "1") == "1"
    max_seqs = int(os.environ.get("EXP55_MAX_SEQS", "64"))
    t0 = time.time()
    print(f"\n=== Loading {MODEL_TAG} ({MODEL_ID}) gpu_util={gpu_util} tp={tp_size} eager={eager} max_seqs={max_seqs} ===", flush=True)
    llm = LLM(
        model=MODEL_ID,
        dtype="bfloat16",
        tensor_parallel_size=tp_size,
        enforce_eager=eager,
        max_model_len=4096,
        max_num_seqs=max_seqs,
        gpu_memory_utilization=gpu_util,
        trust_remote_code=False,
    )
    tok = llm.get_tokenizer()

    def fmt(user_msg: str) -> str:
        return tok.apply_chat_template(
            [{"role": "user", "content": user_msg}],
            tokenize=False,
            add_generation_prompt=True,
        )

    layouts = [(0, 0, 0), (0, 1, 0), (1, 0, 0), (1, 1, 0), (0, 0, 1)]
    sp = SamplingParams(temperature=0.0, max_tokens=512)

    # 1. Arena 5,000 CoT calls (resumable from .part in 500-call chunks)
    if not arena_csv.exists():
        a_meta, a_prompts = [], []
        for bid, ma, mb, hw, p, ra, rb in arena_chosen:
            for ro, ls, rep in layouts:
                a_meta.append((str(bid), ro, ls, rep))
                a_prompts.append(fmt(make_arena_cot_prompt(p, ra, rb, ro, ls)))

        tmp_arena = out_dir / f"arena_choices_{MODEL_TAG}.csv.part"
        done_rows = 0
        a_valid = 0
        if tmp_arena.exists() and tmp_arena.stat().st_size > 0:
            with tmp_arena.open(newline="", encoding="utf-8") as rf:
                for row in csv.DictReader(rf):
                    done_rows += 1
                    a_valid += int(row["valid"])
            print(f"[arena resume] skipping first {done_rows} already-flushed rows (valid={a_valid})", flush=True)

        mode = "a" if done_rows > 0 else "w"
        with tmp_arena.open(mode, newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=[
                "battle_id", "resp_order", "label_swap", "is_repeat",
                "valid", "letter", "winner_side", "out_tokens", "out_chars",
            ])
            if done_rows == 0:
                w.writeheader()
            chunk = 500
            for start in range(done_rows, len(a_prompts), chunk):
                outs = llm.generate(a_prompts[start:start + chunk], sp)
                for (bid, ro, ls, rep), out in zip(a_meta[start:start + chunk], outs):
                    txt = out.outputs[0].text.strip()
                    ntok = len(out.outputs[0].token_ids)
                    valid, letter = parse_cot_verdict(txt)
                    a_valid += valid
                    if valid:
                        first_lbl = "A" if ls == 0 else "B"
                        chose_first = (letter == first_lbl)
                        ws = (1 if chose_first else 2) if ro == 0 else (2 if chose_first else 1)
                    else:
                        ws = 0
                    w.writerow({
                        "battle_id": bid, "resp_order": ro, "label_swap": ls, "is_repeat": rep,
                        "valid": valid, "letter": letter, "winner_side": ws,
                        "out_tokens": ntok, "out_chars": len(txt),
                    })
                f.flush()
                print(
                    f"[arena] {min(start + chunk, len(a_prompts))}/{len(a_prompts)} "
                    f"valid={a_valid} elapsed={time.time() - t0:.1f}s",
                    flush=True,
                )
        tmp_arena.replace(arena_csv)

    # 2. RewardBench 3,055 CoT calls (resumable from .part)
    if not rb_csv.exists():
        r_meta, r_prompts = [], []
        for pid, sub, p, good, bad in rb_chosen:
            for ro, ls, rep in layouts:
                r_meta.append((pid, sub, ro, ls, rep))
                r_prompts.append(fmt(make_rb_cot_prompt(p, good, bad, ro, ls, sub)))

        tmp_rb = out_dir / f"rb_choices_{MODEL_TAG}.csv.part"
        done_rows = 0
        r_valid = 0
        if tmp_rb.exists() and tmp_rb.stat().st_size > 0:
            with tmp_rb.open(newline="", encoding="utf-8") as rf:
                for row in csv.DictReader(rf):
                    done_rows += 1
                    r_valid += int(row["valid"])
            print(f"[rb resume] skipping first {done_rows} already-flushed rows (valid={r_valid})", flush=True)

        mode = "a" if done_rows > 0 else "w"
        with tmp_rb.open(mode, newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=[
                "pair_id", "subset", "resp_order", "label_swap", "is_repeat",
                "valid", "letter", "winner_side", "out_tokens", "out_chars",
            ])
            if done_rows == 0:
                w.writeheader()
            chunk = 500
            for start in range(done_rows, len(r_prompts), chunk):
                outs = llm.generate(r_prompts[start:start + chunk], sp)
                for (pid, sub, ro, ls, rep), out in zip(r_meta[start:start + chunk], outs):
                    txt = out.outputs[0].text.strip()
                    ntok = len(out.outputs[0].token_ids)
                    valid, letter = parse_cot_verdict(txt)
                    r_valid += valid
                    if valid:
                        first_lbl = "A" if ls == 0 else "B"
                        chose_first = (letter == first_lbl)
                        ws = (1 if chose_first else 2) if ro == 0 else (2 if chose_first else 1)
                    else:
                        ws = 0
                    w.writerow({
                        "pair_id": pid, "subset": sub, "resp_order": ro, "label_swap": ls, "is_repeat": rep,
                        "valid": valid, "letter": letter, "winner_side": ws,
                        "out_tokens": ntok, "out_chars": len(txt),
                    })
                f.flush()
                print(
                    f"[rb] {min(start + chunk, len(r_prompts))}/{len(r_prompts)} "
                    f"valid={r_valid} elapsed={time.time() - t0:.1f}s",
                    flush=True,
                )
        tmp_rb.replace(rb_csv)

    print(f"[done] {MODEL_TAG} complete in {time.time() - t0:.1f}s", flush=True)
    del llm
    gc.collect()
    torch.cuda.empty_cache()


def main():
    out_dir = Path(os.environ.get("EXP55_OUT", "/tmp/cint_exp55/results"))
    tmp_dir = Path(os.environ.get("EXP55_TMP", "/tmp/cint_exp55"))
    arena_chosen, rb_chosen = build_cohorts_and_frontier_plan(out_dir, tmp_dir)
    if os.environ.get("EXP55_PLAN_ONLY") == "1":
        return
    run_gemma_cot(arena_chosen, rb_chosen, out_dir)


if __name__ == "__main__":
    main()
