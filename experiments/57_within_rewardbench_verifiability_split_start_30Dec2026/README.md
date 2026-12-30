# Experiment 57: Within-RewardBench Verifiability Split under a Shared Preference Prompt

Date: 2026-12-30
Status: RUNNING (started 12-30-2026 16:38 CST); `PREREG.md` frozen at `91275de` before any model call.

## How this tests the project goal
Tests whether Exp 56's same-weights accuracy-versus-invariance dissociation survives when domain and prompt are held fixed inside RewardBench and only verifiability changes.

## Layout
- `PREREG.md`: Frozen hypotheses, shared prompts, cohorts, decoding, parser, and Bonferroni `m=3` rules committed before any Exp 57 model call.
- `scripts/build_exp57_plan.py`: Deterministic cohort and prompt-plan builder (raw text strictly off-repo in `/tmp/cint_exp57/`).
- `scripts/run_exp57_vllm.py`: Stateless `vLLM` `bfloat16` `T=0` runner for `bare_nothink` and `native_think`.
- `scripts/analyze_exp57.py`, `scripts/crosscheck_exp57.py`, `tests/test_exp57.py`: Analysis, independent point-estimate verification, and unit tests.
