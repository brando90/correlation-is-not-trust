# Experiment 58: Larger-n Preference-Arm Native-Think Excess Follow-up

Date: 2026-12-30
Status: PREREG frozen; no Experiment 58 model call yet.

## How this tests the project goal
Tests whether Exp 57's remaining preference-arm native-think excess (`+6.5` pp at `n=100`) is stable on a new, Exp-57-disjoint `n=200` RewardBench preference cohort under the same shared prompt, weights, and harness.

## Layout
- `PREREG.md`: Frozen hypotheses, shared prompts, disjoint cohort rule, decoding, parser, and Bonferroni `m=2` rules committed before any Exp 58 model call.
- `scripts/build_exp58_plan.py`: Deterministic disjoint cohort and prompt-plan builder (raw text strictly off-repo in `/tmp/cint_exp58/`).
- `scripts/run_exp58_vllm.py`: Stateless `vLLM` `bfloat16` `T=0` runner for `bare_nothink` and `native_think`.
- `scripts/analyze_exp58.py`, `scripts/crosscheck_exp58.py`, `tests/test_exp58.py`: Analysis, independent point-estimate verification, and unit tests.
