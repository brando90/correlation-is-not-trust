# CKPT Exp 57 within-RewardBench verifiability split

Created: 12-30-2026 16:38 CST
Last updated: 12-30-2026 17:15 CST

## Goal
Close Exp 56's Arena-vs-RewardBench domain/prompt confound with a same-weights, shared-prompt, within-RewardBench verifiability split on `Qwen/Qwen3-14B`.

## What ran
- Wave 2 already landed Exps 55–56 at `f11a626`. No remaining Exp 55 Opus calls.
- Exp 57 `PREREG.md` committed at `91275de` before any Exp 57 model call.
- Cohort plan built: `100` verifiable (`50` math-prm + `50` hep-python) + `100` preference pairs.

## Results
Harvest at 17:15 CST: `1,772/2,000` cells. Bare arms `1,000/1,000` valid. Verifiable `native_think` `483/500` valid. Preference `native_think` `272/500`. Primary hypotheses unscored.

## Stuck / blocked
nothing. Fallback TP=4 launched on mercury2 GPUs 0–3 after no empty `>=40` GB GPU remained.

## Next steps
1. Harvest remaining preference `native_think` CSV: `scp brando9@mercury2.stanford.edu:/lfs/mercury2/0/brando9/cint_exp57/results/preference_qwen3_14b_native_think.csv experiments/57_within_rewardbench_verifiability_split_start_30Dec2026/results/`
2. Confirm teardown: `ssh brando9@mercury2.stanford.edu 'nvidia-smi --query-gpu=index,memory.used --format=csv'`
3. Analyze, update paper/README/PDFs, Light QA, push, log, email.

## Brando to-do
none

## Log
- 12-30-2026 16:38 CST -- PREREG `91275de` pushed; plan built; large GPUs occupied; mercury2 vLLM install started.
- 12-30-2026 16:41 CST -- vLLM 0.17.1 loaded; tmux `cint_exp57` running TP=4 on mercury2 GPUs 0-3.
- 12-30-2026 17:13 CST -- Minute-45 harvest: 1,660/2,000; job still running PIDs 2190904/2192716.
- 12-30-2026 17:15 CST -- Follow-up harvest: preference native_think 272/500; job still running.
