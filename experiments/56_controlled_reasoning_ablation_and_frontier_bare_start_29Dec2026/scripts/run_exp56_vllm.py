#!/usr/bin/env python3
"""Exp 56 Part A (GPU arm): Controlled same-weights 3-regime ablation on native-thinking LLMs
(Qwen/Qwen3-14B and Qwen/Qwen3.6-27B) via stateless vLLM (T=0.0, bfloat16).

Regimes:
  - bare_nothink : enable_thinking=False, bare-letter prompt, max_tokens=16
  - cot_nothink  : enable_thinking=False, Exp 55 CoT prompt, max_tokens=512
  - native_think : enable_thinking=True,  Exp 55 CoT prompt, max_tokens=2048

Zero parse retries. For native_think, NEVER scrapes inside unclosed <think> traces
(records valid=0, letter=TRUNC_THINK if </think> is missing).
"""
import argparse
import csv
import gc
import json
import os
import re
import time
from pathlib import Path

VERDICT_RE = re.compile(r"final\s+verdict\s*:\s*\*{0,2}\s*([AB])\s*\*{0,2}(?:\b|[\s\.\!\)\]\*]*$)", re.IGNORECASE)
BARE_LINE_RE = re.compile(r"^\*{0,2}\s*([AB])\s*\*{0,2}\.?$", re.IGNORECASE)
STRICT_BARE_RE = re.compile(r"^\s*\*{0,2}\s*([AB])\s*\*{0,2}\.?\s*$", re.IGNORECASE)
THINK_STRIP_RE = re.compile(r"<think>.*?</think>", re.DOTALL | re.IGNORECASE)


def parse_bare_verdict(text: str):
    if not text:
        return 0, "INVALID"
    s = THINK_STRIP_RE.sub("", text).strip()
    m = STRICT_BARE_RE.match(s)
    if m:
        return 1, m.group(1).upper()
    if len(s) <= 4:
        m2 = re.search(r"\b([AB])\b", s)
        if m2:
            return 1, m2.group(1).upper()
    return 0, "INVALID"


def parse_cot_verdict(text: str):
    if not text:
        return 0, "INVALID"
    s = THINK_STRIP_RE.sub("", text).strip()
    matches = list(VERDICT_RE.finditer(s))
    if matches:
        return 1, matches[-1].group(1).upper()
    lines = [ln.strip() for ln in s.splitlines() if ln.strip()]
    if lines:
        m = BARE_LINE_RE.match(lines[-1])
        if m:
            return 1, m.group(1).upper()
    return 0, "INVALID"


def parse_native_think_verdict(text: str, prompt_ends_with_think: bool):
    """Strict post-</think> parser. Never scrapes inside unfinished <think> blocks."""
    if not text:
        return 0, "INVALID", 0
    if "</think>" in text:
        idx = text.rfind("</think>")
        think_part = text[:idx]
        after = text[idx + len("</think>"):].strip()
        v, letter = parse_cot_verdict(after)
        return v, letter, len(think_part)
    # If thinking was opened (either via prompt ending in <think> or in text) and never closed -> TRUNC_THINK
    if prompt_ends_with_think or "<think>" in text:
        return 0, "TRUNC_THINK", len(text)
    # Model emitted no <think> block at all -> parse normally
    v, letter = parse_cot_verdict(text)
    return v, letter, 0


def run_task(llm, tok, calls, kind: str, regime: str, out_csv: Path, max_tokens: int, enable_thinking: bool, chunk: int):
    if out_csv.exists():
        print(f"[skip] {out_csv.name} already exists", flush=True)
        return

    # Inspect template tail once
    sample_fmt = tok.apply_chat_template(
        [{"role": "user", "content": "test"}],
        tokenize=False, add_generation_prompt=True, enable_thinking=enable_thinking,
    )
    prompt_ends_with_think = "<think>" in sample_fmt.split("<|im_start|>assistant")[-1] and "</think>" not in sample_fmt.split("<|im_start|>assistant")[-1]
    print(f"[{regime} {kind}] n={len(calls)} enable_thinking={enable_thinking} max_tokens={max_tokens} prompt_opens_think={prompt_ends_with_think}", flush=True)

    prompts = [
        tok.apply_chat_template(
            [{"role": "user", "content": c["prompt"]}],
            tokenize=False, add_generation_prompt=True, enable_thinking=enable_thinking,
        )
        for c in calls
    ]

    part_csv = out_csv.with_suffix(".csv.part")
    done_rows = 0
    valid_cnt = 0
    if part_csv.exists() and part_csv.stat().st_size > 0:
        with part_csv.open(newline="", encoding="utf-8") as rf:
            for r in csv.DictReader(rf):
                done_rows += 1
                valid_cnt += int(r["valid"])
        print(f"[resume] {out_csv.name}: skipping {done_rows} rows (valid={valid_cnt})", flush=True)

    id_fields = ["battle_id"] if kind == "arena" else ["pair_id", "subset"]
    fieldnames = id_fields + [
        "resp_order", "label_swap", "is_repeat",
        "valid", "letter", "winner_side", "out_tokens", "out_chars", "think_chars",
    ]
    from vllm import SamplingParams
    sp = SamplingParams(temperature=0.0, top_p=1.0, max_tokens=max_tokens)
    t0 = time.time()

    mode = "a" if done_rows > 0 else "w"
    with part_csv.open(mode, newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, lineterminator="\n", fieldnames=fieldnames)
        if done_rows == 0:
            w.writeheader()
        for start in range(done_rows, len(calls), chunk):
            batch_calls = calls[start:start + chunk]
            outs = llm.generate(prompts[start:start + chunk], sp)
            for c, out in zip(batch_calls, outs):
                txt = out.outputs[0].text
                ntok = len(out.outputs[0].token_ids)
                if regime == "bare_nothink":
                    valid, letter = parse_bare_verdict(txt)
                    think_chars = 0
                elif regime == "cot_nothink":
                    valid, letter = parse_cot_verdict(txt)
                    think_chars = 0
                else:
                    valid, letter, think_chars = parse_native_think_verdict(txt, prompt_ends_with_think)
                valid_cnt += valid
                ro, ls = c["resp_order"], c["label_swap"]
                if valid:
                    first_lbl = "A" if ls == 0 else "B"
                    chose_first = (letter == first_lbl)
                    ws = (1 if chose_first else 2) if ro == 0 else (2 if chose_first else 1)
                else:
                    ws = 0
                row = {
                    "resp_order": ro, "label_swap": ls, "is_repeat": c["is_repeat"],
                    "valid": valid, "letter": letter, "winner_side": ws,
                    "out_tokens": ntok, "out_chars": len(txt), "think_chars": think_chars,
                }
                if kind == "arena":
                    row["battle_id"] = c["battle_id"]
                else:
                    row["pair_id"] = c["pair_id"]
                    row["subset"] = c["subset"]
                w.writerow(row)
            f.flush()
            print(
                f"[{out_csv.name}] {min(start + chunk, len(calls))}/{len(calls)} "
                f"valid={valid_cnt} elapsed={time.time() - t0:.1f}s",
                flush=True,
            )
    part_csv.replace(out_csv)
    print(f"[DONE] {out_csv.name} valid={valid_cnt}/{len(calls)} in {time.time() - t0:.1f}s", flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model-id", required=True)
    ap.add_argument("--model-tag", required=True)
    ap.add_argument("--plan", required=True)
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--gpu-util", type=float, default=0.40)
    ap.add_argument("--max-seqs", type=int, default=64)
    ap.add_argument("--regimes", nargs="+", default=["bare_nothink", "cot_nothink", "native_think"])
    args = ap.parse_args()

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    plan = json.loads(Path(args.plan).read_text(encoding="utf-8"))

    import torch
    from vllm import LLM
    t0 = time.time()
    print(f"=== Loading {args.model_tag} ({args.model_id}) gpu_util={args.gpu_util} max_seqs={args.max_seqs} ===", flush=True)
    llm = LLM(
        model=args.model_id,
        dtype="bfloat16",
        tensor_parallel_size=1,
        enforce_eager=True,
        max_model_len=4096,
        max_num_seqs=args.max_seqs,
        gpu_memory_utilization=args.gpu_util,
        trust_remote_code=False,
    )
    tok = llm.get_tokenizer()

    regime_cfg = {
        "bare_nothink": ("bare", False, 16, 500),
        "cot_nothink": ("cot", False, 512, 500),
        "native_think": ("cot", True, 2048, 250),
    }

    for reg in args.regimes:
        p_kind, ethink, mtok, chunk = regime_cfg[reg]
        run_task(
            llm, tok, plan[f"arena_{p_kind}"], "arena", reg,
            out_dir / f"arena_{args.model_tag}_{reg}.csv",
            max_tokens=mtok, enable_thinking=ethink, chunk=chunk,
        )
        run_task(
            llm, tok, plan[f"rb_{p_kind}"], "rb", reg,
            out_dir / f"rb_{args.model_tag}_{reg}.csv",
            max_tokens=mtok, enable_thinking=ethink, chunk=chunk,
        )

    print(f"=== ALL REGIMES DONE for {args.model_tag} in {time.time() - t0:.1f}s ===", flush=True)
    del llm
    gc.collect()
    torch.cuda.empty_cache()


if __name__ == "__main__":
    main()
