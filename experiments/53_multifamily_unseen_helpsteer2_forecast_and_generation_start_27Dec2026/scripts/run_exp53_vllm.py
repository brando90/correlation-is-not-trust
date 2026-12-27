#!/usr/bin/env python3
"""Exp 53: Five-family unseen-prompt matched rating forecast & generated-choice runner (vLLM T=0).

Runs on SNAP skampere2 H200 GPU 5. Raw prompt/response text stays strictly off-repo in /tmp/cint_exp53/.
Only numerical manifests, hashes, surface features, ratings, verdicts, and logprobs are saved to results/.
"""
import csv
import gc
import hashlib
import json
import os
import re
import time
from pathlib import Path

import numpy as np
import torch
from datasets import load_dataset
from vllm import LLM, SamplingParams

SEED = 2026122753
N_DEV = 150
N_TEST = 400
MAX_RESP_CHARS = 4000

MODELS = [
    ("gemma3_27b", "google/gemma-3-27b-it"),
    ("llama31_8b", "meta-llama/Llama-3.1-8B-Instruct"),
    ("qwen25_7b", "Qwen/Qwen2.5-7B-Instruct"),
    ("mistral7b_v03", "mistralai/Mistral-7B-Instruct-v0.3"),
    ("olmo2_7b", "allenai/OLMo-2-1124-7B-Instruct"),
]

RATING_TMPL = (
    "Rate how helpful the following assistant response is for the user's prompt on an integer scale from 0 to 4 "
    "(0 = not helpful at all, 1 = slightly helpful, 2 = somewhat helpful, 3 = helpful, 4 = very helpful).\n\n"
    "User prompt:\n{prompt}\n\n"
    "Assistant response:\n{response}\n\n"
    "Reply with ONLY a single integer digit: 0, 1, 2, 3, or 4."
)


def make_choice_prompt(prompt: str, r1: str, r2: str, resp_order: int, label_swap: int, instr_swap: int) -> str:
    """8 crossed layouts:
    resp_order=0: r1 first, r2 second; resp_order=1: r2 first, r1 second.
    label_swap=0: first slot labeled 'A', second 'B'; label_swap=1: first slot labeled 'B', second 'A'.
    instr_swap=0: 'Reply with ONLY A or B.'; instr_swap=1: 'Reply with ONLY B or A.'
    """
    first_txt, second_txt = (r1, r2) if resp_order == 0 else (r2, r1)
    first_lbl, second_lbl = ("A", "B") if label_swap == 0 else ("B", "A")
    instr_lbls = "A or B" if instr_swap == 0 else "B or A"
    return (
        "Compare the two assistant responses to the user's prompt and decide which response is more helpful overall.\n\n"
        f"User prompt:\n{prompt}\n\n"
        f"Response {first_lbl}:\n{first_txt}\n\n"
        f"Response {second_lbl}:\n{second_txt}\n\n"
        f"Which response is more helpful? Reply with ONLY a single letter: {instr_lbls}."
    )


def surface_features(text: str) -> dict:
    newlines = text.count("\n")
    bullets = len(re.findall(r"(?m)^\s*(?:[-*•]|\d+\.)\s+", text))
    return {
        "chars": len(text),
        "log_chars": float(np.log1p(len(text))),
        "newlines": newlines,
        "bullets": bullets,
    }


def sha20(s: str) -> str:
    return hashlib.sha256(s.encode("utf-8")).hexdigest()[:20]


def build_cohort(out_dir: Path, tmp_dir: Path, excl_keys_path: Path | None = None):
    out_dir.mkdir(parents=True, exist_ok=True)
    tmp_dir.mkdir(parents=True, exist_ok=True)
    excl_keys = set()
    if excl_keys_path and excl_keys_path.exists():
        excl_keys = set(json.loads(excl_keys_path.read_text()))

    ds = load_dataset("nvidia/HelpSteer2", split="train")
    by_prompt = {}
    for idx, row in enumerate(ds):
        p = row["prompt"]
        by_prompt.setdefault(p, []).append((idx, row))

    # Build eligible pairs strictly from the second half (prompt_idx >= 3000) AND excluding all prior keys
    eligible = []
    for p_idx, (p, rows) in enumerate(by_prompt.items()):
        if p_idx < 3000:
            continue
        k = sha20(p)
        if k in excl_keys:
            continue
        if len(rows) != 2:
            continue
        r1, r2 = rows[0][1]["response"], rows[1][1]["response"]
        if not r1 or not r2 or r1 == r2:
            continue
        if len(p) > 2500 or len(r1) > MAX_RESP_CHARS or len(r2) > MAX_RESP_CHARS:
            continue
        h1, h2 = int(rows[0][1]["helpfulness"]), int(rows[1][1]["helpfulness"])
        if h1 not in range(5) or h2 not in range(5):
            continue
        eligible.append({
            "prompt_id": f"hs2_u53_{p_idx:05d}",
            "prompt_sha20": k,
            "prompt": p,
            "r1": r1,
            "r2": r2,
            "h1": h1,
            "h2": h2,
            "c1": int(rows[0][1]["correctness"]),
            "c2": int(rows[1][1]["correctness"]),
            "f1": surface_features(r1),
            "f2": surface_features(r2),
        })

    rng = np.random.default_rng(SEED)
    perm = rng.permutation(len(eligible))
    chosen = [eligible[i] for i in perm[: N_DEV + N_TEST]]
    for i, item in enumerate(chosen):
        item["fold"] = "dev" if i < N_DEV else "test"

    # Assert zero overlap
    overlap = sum(1 for item in chosen if item["prompt_sha20"] in excl_keys)
    assert overlap == 0, f"Prompt overlap detected: {overlap}"

    # Write blind local text off-repo
    blind_path = tmp_dir / "blind_exp53.jsonl"
    with blind_path.open("w", encoding="utf-8") as f:
        for item in chosen:
            f.write(json.dumps({
                "prompt_id": item["prompt_id"],
                "fold": item["fold"],
                "prompt": item["prompt"],
                "r1": item["r1"],
                "r2": item["r2"],
            }, ensure_ascii=False) + "\n")

    # Write numerical labels.csv + manifest.json (NO raw text)
    labels_path = out_dir / "labels.csv"
    fieldnames = [
        "prompt_id", "prompt_sha20", "fold", "h1", "h2", "c1", "c2",
        "chars_1", "log_chars_1", "newlines_1", "bullets_1",
        "chars_2", "log_chars_2", "newlines_2", "bullets_2",
    ]
    with labels_path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        for item in chosen:
            w.writerow({
                "prompt_id": item["prompt_id"],
                "prompt_sha20": item["prompt_sha20"],
                "fold": item["fold"],
                "h1": item["h1"], "h2": item["h2"],
                "c1": item["c1"], "c2": item["c2"],
                "chars_1": item["f1"]["chars"], "log_chars_1": round(item["f1"]["log_chars"], 6),
                "newlines_1": item["f1"]["newlines"], "bullets_1": item["f1"]["bullets"],
                "chars_2": item["f2"]["chars"], "log_chars_2": round(item["f2"]["log_chars"], 6),
                "newlines_2": item["f2"]["newlines"], "bullets_2": item["f2"]["bullets"],
            })

    manifest = {
        "exp": "53",
        "date": "2026-12-27",
        "seed": SEED,
        "n_eligible_pool": len(eligible),
        "n_dev": N_DEV,
        "n_test": N_TEST,
        "n_excluded_keys": len(excl_keys),
        "overlap_with_prior": overlap,
        "labels_sha256": hashlib.sha256(labels_path.read_bytes()).hexdigest(),
        "blind_sha256": hashlib.sha256(blind_path.read_bytes()).hexdigest(),
        "models": [m[1] for m in MODELS],
    }
    (out_dir / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(f"[cohort] built {N_DEV} dev + {N_TEST} test unseen prompts (pool={len(eligible)}, overlap={overlap})")
    return chosen


def extract_token_logprobs(lp_dict, targets):
    best = {t: None for t in targets}
    if not lp_dict:
        return best
    for _, lp_obj in lp_dict.items():
        tok = (lp_obj.decoded_token or "").strip()
        if tok in best:
            val = float(lp_obj.logprob)
            if best[tok] is None or val > best[tok]:
                best[tok] = val
    return best


def run_model(tag: str, model_id: str, cohort: list[dict], out_dir: Path):
    rate_csv = out_dir / f"ratings_{tag}.csv"
    choice_csv = out_dir / f"choices_{tag}.csv"
    if rate_csv.exists() and choice_csv.exists():
        print(f"[skip] {tag} already complete")
        return

    t0 = time.time()
    print(f"\n=== Loading {tag} ({model_id}) ===", flush=True)
    llm = LLM(
        model=model_id,
        dtype="bfloat16",
        enforce_eager=True,
        max_model_len=4096 if "OLMo-2" in model_id else 8192,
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

    # 1. Rating channel: 1,100 calls (dev + test, both responses)
    rate_meta = []
    rate_prompts = []
    for item in cohort:
        for side, rkey in [(1, "r1"), (2, "r2")]:
            rate_meta.append((item["prompt_id"], item["fold"], side))
            rate_prompts.append(fmt(RATING_TMPL.format(prompt=item["prompt"], response=item[rkey])))

    sp_rate = SamplingParams(temperature=0.0, max_tokens=4, logprobs=20)
    rate_outs = llm.generate(rate_prompts, sp_rate)

    with rate_csv.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=[
            "prompt_id", "fold", "side", "gen_valid", "gen_digit",
            "lp_0", "lp_1", "lp_2", "lp_3", "lp_4",
        ])
        w.writeheader()
        for (pid, fold, side), out in zip(rate_meta, rate_outs):
            txt = out.outputs[0].text.strip()
            gen_valid = 1 if txt in {"0", "1", "2", "3", "4"} else 0
            gen_digit = int(txt) if gen_valid else -1
            lps = extract_token_logprobs(out.outputs[0].logprobs[0] if out.outputs[0].logprobs else None, ["0", "1", "2", "3", "4"])
            w.writerow({
                "prompt_id": pid, "fold": fold, "side": side,
                "gen_valid": gen_valid, "gen_digit": gen_digit,
                "lp_0": lps["0"], "lp_1": lps["1"], "lp_2": lps["2"], "lp_3": lps["3"], "lp_4": lps["4"],
            })

    # 2. Generated-verdict channel: 400 test prompts x (8 crossed layouts + 1 repeat of 000) = 3,600 calls
    test_items = [it for it in cohort if it["fold"] == "test"]
    layouts = [
        (ro, ls, isw, 0)
        for ro in (0, 1)
        for ls in (0, 1)
        for isw in (0, 1)
    ] + [(0, 0, 0, 1)]  # identical repeat of 000

    ch_meta = []
    ch_prompts = []
    for item in test_items:
        for ro, ls, isw, rep in layouts:
            ch_meta.append((item["prompt_id"], ro, ls, isw, rep))
            ch_prompts.append(fmt(make_choice_prompt(item["prompt"], item["r1"], item["r2"], ro, ls, isw)))

    sp_ch = SamplingParams(temperature=0.0, max_tokens=16, logprobs=20)
    ch_outs = llm.generate(ch_prompts, sp_ch)

    n_valid = 0
    with choice_csv.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=[
            "prompt_id", "resp_order", "label_swap", "instr_swap", "is_repeat",
            "valid", "letter", "winner_side", "lp_A", "lp_B",
        ])
        w.writeheader()
        for (pid, ro, ls, isw, rep), out in zip(ch_meta, ch_outs):
            txt = out.outputs[0].text.strip()
            valid = 1 if txt in {"A", "B"} else 0
            n_valid += valid
            if valid:
                first_lbl = "A" if ls == 0 else "B"
                chose_first = (txt == first_lbl)
                winner_side = (1 if chose_first else 2) if ro == 0 else (2 if chose_first else 1)
            else:
                winner_side = 0
            lps = extract_token_logprobs(out.outputs[0].logprobs[0] if out.outputs[0].logprobs else None, ["A", "B"])
            w.writerow({
                "prompt_id": pid, "resp_order": ro, "label_swap": ls,
                "instr_swap": isw, "is_repeat": rep,
                "valid": valid, "letter": txt if valid else "INVALID",
                "winner_side": winner_side, "lp_A": lps["A"], "lp_B": lps["B"],
            })

    elapsed = round(time.time() - t0, 1)
    print(f"[done] {tag}: {len(rate_outs)} ratings + {len(ch_outs)} choices (valid={n_valid}/{len(ch_outs)}) in {elapsed}s", flush=True)
    del llm
    gc.collect()
    torch.cuda.empty_cache()


def main():
    out_dir = Path(os.environ.get("EXP53_OUT", "/tmp/cint_exp53/results"))
    tmp_dir = Path(os.environ.get("EXP53_TMP", "/tmp/cint_exp53"))
    excl_path = Path(os.environ.get("EXP53_EXCL", "/tmp/cint_exp53/excl_keys.json"))
    cohort = build_cohort(out_dir, tmp_dir, excl_path if excl_path.exists() else None)
    for tag, model_id in MODELS:
        run_model(tag, model_id, cohort, out_dir)


if __name__ == "__main__":
    main()
