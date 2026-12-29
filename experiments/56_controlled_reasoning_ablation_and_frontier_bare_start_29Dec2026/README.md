# Experiment 56: Controlled Same-Weights Reasoning-Mode Causal Ablation (`Bare` vs. `No-Think CoT` vs. `Native <think>`) & Matched Frontier Bare-Letter Baseline

Date: 2026-12-29
Status: COMPLETE (`18,800/18,800` calls: `18,000` Part 56A `Qwen3-14B` + `Qwen3.6-27B` stateless `vLLM T=0 bf16` calls on SNAP `skampere3` + `800` Part 56B `gpt-6-astra` bare-letter Arena calls; `PREREG.md` committed at `4b6d2e5` prior to runs; `crosscheck_exp56.py` `max_diff = 1.96e-5`; `pytest` PASS).

## How this tests the project goal
Closes Exp 55's causal confound between model scale/family and test-time reasoning by toggling `bare_nothink` (`enable_thinking=False, max_tokens=16`), `cot_nothink` (`enable_thinking=False, max_tokens=512`), and `native_think` (`enable_thinking=True, max_tokens=2048`) on the exact same weights and stateless `vLLM` `T=0` harness, plus a matched `gpt-6-astra` bare-letter vs. CoT Arena ablation.

## Layout
- `PREREG.md`: Frozen hypotheses, exact prompts, decoding configs, parser, and Bonferroni `m=4` rules committed before any Exp 56 model call.
- `scripts/build_exp56_plan.py`: Deterministic cohort and prompt plan builder (raw text strictly off-repo in `/tmp/cint_exp56/`).
- `scripts/run_exp56_vllm.py`: Stateless `vLLM` `bfloat16` `T=0` runner for `bare_nothink`, `cot_nothink`, and `native_think` (resumable in chunks).
- `scripts/run_exp56_frontier_bare.py`: Matched `gpt-6-astra` bare-letter Arena runner (`vals-codex`, keys scrubbed).
- `scripts/analyze_exp56.py`, `scripts/crosscheck_exp56.py`, `tests/test_exp56.py`: Analysis, independent `L-BFGS-B` verification, and unit tests.
