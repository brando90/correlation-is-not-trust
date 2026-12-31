# Experiment 58: Larger-n Preference-Arm Native-Think Excess Follow-up

**Doc link:** <https://github.com/brando90/correlation-is-not-trust/blob/main/experiments/58_larger_n_preference_native_think_excess_start_30Dec2026/README.md>

**TLDR:** Disjoint `n=200` follow-up of Exp 57's remaining preference-arm native-think excess. Joint `H58` SUPPORTED: conservative excess `+7.75` pp, Bonferroni `m=2` `[+3.75, +14.00]` pp.

Date: 2026-12-30
Status: COMPLETE (`2,000/2,000` calls; `1,996` valid; `H58A` RETAINED; `H58B` SUPPORTED; joint `H58` SUPPORTED).

## How this tests the project goal
Tests whether Exp 57's remaining preference-arm native-think excess (`+6.5` pp at `n=100`) is stable on a new, Exp-57-disjoint `n=200` RewardBench preference cohort under the same shared prompt, weights, and harness.

## Layout
- `PREREG.md`: Frozen hypotheses, shared prompts, disjoint cohort rule, decoding, parser, and Bonferroni `m=2` rules committed before any Exp 58 model call.
- `scripts/build_exp58_plan.py`: Deterministic disjoint cohort and prompt-plan builder (raw text strictly off-repo in `/tmp/cint_exp58/`).
- `scripts/run_exp58_vllm.py`: Stateless `vLLM` `bfloat16` `T=0` runner for `bare_nothink` and `native_think`.
- `scripts/analyze_exp58.py`, `scripts/crosscheck_exp58.py`, `tests/test_exp58.py`: Analysis, independent point-estimate verification, and unit tests.
- `results.md`: Live ledger and scored verdict.
