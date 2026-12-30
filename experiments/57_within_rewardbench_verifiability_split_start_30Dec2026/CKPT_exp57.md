# CKPT Exp 57 within-RewardBench verifiability split

Created: 12-30-2026 16:38 CST
Last updated: 12-30-2026 17:36 CST

## Goal
Close Exp 56's Arena-vs-RewardBench domain/prompt confound with a same-weights, shared-prompt, within-RewardBench verifiability split on `Qwen/Qwen3-14B`.

## What ran
- Wave 2 already landed Exps 55–56 at `f11a626`. No remaining Exp 55 Opus calls.
- Exp 57 `PREREG.md` committed at `91275de` before any Exp 57 model call.
- Inference finished 17:20 CST: `2,000/2,000` calls, `1,982` valid. GPUs released.

## Results
`H57B` SUPPORTED (`+14.75` pp, Bonferroni `[+8.25, +21.96]`). `H57A` ELIMINATED_OR_NOT_ESTABLISHED (Bonferroni lower `+1.66` pp). `H57C` and joint `H57` NOT_SUPPORTED. Crosscheck `0.0`. `pytest` `3/3`.

## Stuck / blocked
nothing

## Next steps
1. Rebuild ICML PDFs, `choice_replay.zip`, and `mega_tech_report.pdf` after Light QA wording fixes.
2. Push, log, email.

## Brando to-do
none

## Log
- 12-30-2026 16:38 CST -- PREREG `91275de` pushed; plan built; large GPUs occupied; mercury2 vLLM install started.
- 12-30-2026 16:41 CST -- vLLM 0.17.1 loaded; tmux `cint_exp57` running TP=4 on mercury2 GPUs 0-3.
- 12-30-2026 17:13 CST -- Minute-45 harvest: 1,660/2,000; job still running PIDs 2190904/2192716.
- 12-30-2026 17:20 CST -- ALL REGIMES DONE; GPUs 0-9 at 1 MiB.
- 12-30-2026 17:22 CST -- Analysis complete; joint H57 NOT_SUPPORTED.
- 12-30-2026 17:32 CST -- Light QA `1 model, 1 stage` via personal-codex `gpt-6.3-astra`: PASS_WITH_FIXES, 0 critical. stanford-claude 5-hour quota blocked. QA 99-prompt collision claim was false on the frozen plan (`100` unique preference prompts).
