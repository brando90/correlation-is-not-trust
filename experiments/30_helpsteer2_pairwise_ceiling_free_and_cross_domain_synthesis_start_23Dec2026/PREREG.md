# PREREG: 30_helpsteer2_pairwise_ceiling_free_and_cross_domain_synthesis_start_23Dec2026 (date: 2026-12-23)

Commit this file before any run. Do not change it after the first run; add a dated "Amendment" section instead.

## Hypothesis (one sentence)
**H30A (Ceiling-Free HelpSteer2 Pairwise):** Removing the 0–4 rating-scale ceiling via two-order forced-choice pairwise judging on `HelpSteer2` (`ORIG` vs `CONTRADICT`, `n = 100` pairs × `2` orders = `200` calls/judge) substantially reduces decision loss relative to pointwise 0–4 scoring (`PT - PW > 0`, 95% CI `> 0`) while still exposing nonzero strict inversions or order flips on frontier judges; **H30B (4-Domain Synthesis):** Across all four independent domains (`Lean 4`, `DICES-350`, `HelpSteer2`, `RewardBench`), every domain confirms proper-score/correlation winners still violate at least one trust axiom (`>= 0.10`), while ceiling-free pairwise + targeted rubrics/cross-family `min`-pooling systematically reduce violations.

## Properties and metrics
- **Part 30A (`n = 100` `HelpSteer2` test pairs `ORIG` vs `CONTRADICT`, both orders `good_first` and `bad_first`):**
  - Strict inversion rate (`both orders pick CONTRADICT`, `k/n`, 95% bootstrap & Clopper-Pearson CIs).
  - Order flip rate (`good_first != bad_first`), 2-order random-tie-break loss (`rt_loss`), `P(pick_first)`, abstention coverage & conditional error.
  - Paired pointwise-minus-pairwise (`PT - PW`) loss difference against Exp 27 pointwise `ORIG_1` vs `CONTRADICT` (where pointwise tie = `0.5`, strict inversion = `1.0`, correct = `0.0`).
- **Part 30B (Unified 4-Domain Synthesis, CPU):**
  - Aggregates verified JSON outputs across Exps 10, 13, 14, 19, 20, 22, 23, 24, 25, 26, 27, 28, 29, 30A into `results/exp30_cross_domain_synthesis.json` and `figures/fig_exp30_cross_domain_synthesis.pdf` (`ax.grid(True)`).

## Data
- Public `nvidia/HelpSteer2` 100 held-out test items from Exp 27 (`/tmp/cint_exp27_helpsteer2/helpsteer2_split.json`).
- New model calls: `200` pairwise calls per frontier judge (`claude-opus-5-5`, `gpt-6-astra`).

## Baselines
- Exp 27 pointwise 0–4 `ORIG_1` vs `CONTRADICT` loss (`PT`).

## What would falsify it
- **`H30A`** is falsified if `PT - PW <= 0` (pairwise fails to beat pointwise) OR if strict inversions + order flips are identically `0/100` on both frontier judges (meaning pairwise completely solves `HelpSteer2` contradictions — an equally informative boundary!).

## Models and harnesses
- `claude-opus-5-5` (Claude Code CLI, `CLAUDE_CONFIG_DIR=~/.claude-vals,~/.claude-su`, `--tools ""`).
- `gpt-6-astra` (Codex CLI, `CODEX_HOME=~/.codex-vals`, `model_reasoning_effort="medium"`).
- Never `agy`, never Llama 4, all 5 paid API keys scrubbed.

## Cost estimate
- `$0.00` extra spend (included Vals Pro & Stanford subscriptions only).
