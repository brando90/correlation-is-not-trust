# CKPT Exp 58 larger-n preference native-think excess

Created: 12-30-2026 23:09 CST
Last updated: 12-30-2026 23:42 CST

## Goal
Measure whether Exp 57's remaining preference-arm native-think excess (`+6.5` pp at `n=100`) is stable on a new Exp-57-disjoint `n=200` RewardBench preference cohort.

## What ran
- Wave 3 Exp 57 already landed at `bc94c98`. Joint `H57` NOT_SUPPORTED.
- Exp 58 `PREREG.md` committed at `e106014` before any model call.
- First mercury2 launch collided with Compel Exp 10 and was torn down before any scored call.
- Scored launch: tmux `cint_exp58` on mercury2, `Qwen/Qwen3-14B`, vLLM 0.17.1, TP=4, GPUs `0,1,3,5`. Finished `2,000/2,000` calls at 23:40 CST.

## Results
`1,996/2,000` valid. Native conservative excess `+7.75` pp, Bonferroni `m=2` `[+3.75, +14.00]`. `H58A` RETAINED, `H58B` SUPPORTED, joint `H58` SUPPORTED. Crosscheck `max_diff 0.0`. `pytest 4/4`. GPUs released.

## Stuck / blocked
nothing

## Next steps
1. Update paper, ranked README, ledger, mega report.
2. Light QA, push, agent-sync log, `[RUN DONE]`.

## Brando to-do
none

## Log
- 12-30-2026 23:09 CST -- Wave 4 start.
- 12-30-2026 23:12 CST -- First launch collided with Compel; torn down; no scored call.
- 12-30-2026 23:13 CST -- Relaunched on GPUs `0,1,3,5`; `[RUN START] cint-exp58` sent.
- 12-30-2026 23:40 CST -- Inference complete; GPUs `0,1,3,5` released.
- 12-30-2026 23:42 CST -- Analysis complete; joint `H58` SUPPORTED.
