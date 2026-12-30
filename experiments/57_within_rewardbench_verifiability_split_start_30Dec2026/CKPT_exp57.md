# CKPT Exp 57 within-RewardBench verifiability split

Created: 12-30-2026 16:38 CST
Last updated: 12-30-2026 16:41 CST

## Goal
Close Exp 56's Arena-vs-RewardBench domain/prompt confound with a same-weights, shared-prompt, within-RewardBench verifiability split on `Qwen/Qwen3-14B`.

## What ran
- Wave 2 already landed Exps 55–56 at `f11a626`. No remaining Exp 55 Opus calls.
- Exp 57 `PREREG.md` committed at `91275de` before any Exp 57 model call.
- Cohort plan built: `100` verifiable (`50` math-prm + `50` hep-python) + `100` preference pairs.

## Results
none yet

## Stuck / blocked
nothing. Fallback TP=4 launched on mercury2 GPUs 0–3 after no empty `>=40` GB GPU remained.

## Next steps
1. Finish mercury2 vLLM install, copy runner/plan, launch TP=4 with teardown trap.
2. Harvest by Minute 45; analyze; update paper/README/PDFs.
3. Light QA, push, agent-sync log, `[RUN DONE]` email.

## Brando to-do
none

## Log
- 12-30-2026 16:38 CST -- PREREG `91275de` pushed; plan built; large GPUs occupied; mercury2 vLLM install started.
- 12-30-2026 16:41 CST -- vLLM 0.17.1 loaded; tmux `cint_exp57` running TP=4 on mercury2 GPUs 0-3.
