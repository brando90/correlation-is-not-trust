# CKPT Exp 58 larger-n preference native-think excess

Created: 12-30-2026 23:09 CST
Last updated: 12-30-2026 23:16 CST

## Goal
Measure whether Exp 57's remaining preference-arm native-think excess (`+6.5` pp at `n=100`) is stable on a new Exp-57-disjoint `n=200` RewardBench preference cohort.

## What ran
- Wave 3 Exp 57 already landed at `bc94c98`. Joint `H57` NOT_SUPPORTED.
- Exp 58 `PREREG.md` committed at `e106014` before any model call.
- Plan and scripts landed at `4dfe2f5`.
- First mercury2 launch on GPUs `0,1,3,4` collided with Compel Exp 10 and was torn down before any scored call.
- Current launch: tmux `cint_exp58` on mercury2, `Qwen/Qwen3-14B`, vLLM 0.17.1, TP=4, GPUs `0,1,3,5`.

## Results
none yet. Bare regime started; `64/1000` valid at first progress line.

## Stuck / blocked
nothing. Minute-45 harvest cutoff ~23:50 CST.

## Next steps
1. Harvest completed CSVs by Minute 45; if incomplete, analyze complete pairs only.
2. Run `analyze_exp58.py`, `crosscheck_exp58.py`, `pytest -q tests/test_exp58.py`.
3. Update paper, ranked README, ledger, mega report; Light QA; push; log; `[RUN DONE]`.

## Harvest command
```bash
scp brando9@mercury2.stanford.edu:/lfs/mercury2/0/brando9/cint_exp58/results/preference_qwen3_14b_*.csv \
  /Users/brandomiranda/correlation-is-not-trust/experiments/58_larger_n_preference_native_think_excess_start_30Dec2026/results/
```

## Brando to-do
none

## Log
- 12-30-2026 23:09 CST -- Wave 4 start: origin/main at `bc94c98`; Exp 58 designated as the #1 blocker follow-up.
- 12-30-2026 23:12 CST -- First launch collided with Compel; torn down; no scored call.
- 12-30-2026 23:13 CST -- Relaunched on GPUs `0,1,3,5`; `[RUN START] cint-exp58` sent To `brando.science@gmail.com` only.
