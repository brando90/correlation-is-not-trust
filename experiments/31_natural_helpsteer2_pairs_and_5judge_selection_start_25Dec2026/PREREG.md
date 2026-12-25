# Preregistration: Experiment 31 — Zero-Synthetic-Mutation Natural HelpSteer2 Pairs & 5-Judge Disjoint Selection (date: 2026-12-25)

**Date:** 2026-12-25
**Status:** Preregistered before any Exp 31 judge calls.
**Repository:** `brando90/correlation-is-not-trust`
**Spend:** `$0.00` extra spend (included frontier subscriptions + local SNAP GPU vLLM only).

## Motivation & Research Questions
Experiments 27, 29, and 30 evaluated frontier judges on `nvidia/HelpSteer2` (`0–4` human `correctness`) using deterministic factual-contradiction mutations (`CONTRADICT`). Post-QA audit of Exp 30A revealed `1/100` mutated pairs (`hs2_01054`) where the original response contained a false claim and polarity negation corrected it rather than degrading it. To eliminate any dependence on synthetic text mutations and expand HelpSteer2 from 2 frontier judges to a full 5-judge multi-family panel (matching Exp 13 DICES-350):

- **Part 31A (Zero-Synthetic-Mutation Natural Human-Rated Pairs):** Extract **all** `n = 87` exhaustive prompts from the official `nvidia/HelpSteer2` `validation` split that contain both a high-correctness human-rated response (`correctness == 4`) and a low-correctness human-rated response (`correctness <= 1`, human gap `Δ_human >= 3`), strictly prompt-disjoint from Exp 27 `train` (`prompt_overlap == 0`, excluding `1` overlapping validation prompt). Zero synthetic edits are applied.
  - Evaluate `gpt-6-astra` (Codex CLI) and `claude-opus-5-5` (Claude Code CLI) — plus open-weight vLLM judges in Part 31B — on:
    1. Pointwise `0–4` scoring (`RUBRIC_HS2` verbatim from Exp 27, packed in 4-item batches, in both `NAT_R1` and reversed-order `NAT_ORD` batches).
    2. Two-order forced-choice pairwise comparison (`good_first` and `bad_first`, `174` calls per judge).
- **Part 31B (5-Judge Multi-Family HelpSteer2 Panel & Prompt-Disjoint Selection):** Score three open-weight judges (`Qwen/Qwen3.6-27B`, `Qwen/Qwen3-Coder-30B-A3B-Instruct`, `Qwen/Qwen3-14B` via local vLLM `temp=0.0` greedy on SNAP `skampere1`) on the frozen Exp 27 (`600` rows each), Exp 30A (`200` calls each), and Exp 31A (`348` pointwise + `174` pairwise calls each) benchmarks, then run `R = 200` strictly prompt-disjoint train/test selection splits comparing `RPS`, `CORR`, `PROP_lko`, and `HUMAN+PROP` across all 5 judges on HelpSteer2.

## Preregistered Hypotheses & Decision Rules
1. **`H31A-natural-monotone` (confirmatory):** At least one frontier judge that beats `CONST_train` on Exp 27 held-out `RPS` still incurs natural monotonicity violations `V_nat_ge = P(s_low >= s_high) >= 0.10` with 95% bootstrap lower CI `> 0.03` on the `n = 87` unedited natural pairs (reporting both tie-inclusive `V_nat_ge` and strict `V_nat_gt = P(s_low > s_high)`).
2. **`H31A-natural-pw-beats-pt` (confirmatory):** Two-order forced-choice pairwise judging significantly lowers decision loss relative to pointwise `0–4` scoring (`pt_loss = 1[s_low > s_high] + 0.5 * 1[s_low == s_high]`) on the exact same `n = 87` natural pairs for both frontier judges (`PT - PW` 95% bootstrap lower CI `> 0.0`).
3. **`H31B-openwt-replicate` (confirmatory if GPU run completes):** At least one open-weight judge beats `CONST_train` on Exp 27 held-out `RPS` (95% CI upper `< 0`) while violating at least one Exp 27 axiom (`>= 0.10`, lower CI `> 0.03`). Selection comparisons (`R = 200` splits) are reported descriptively with 2.5–97.5% split ranges.

## Statistical Protocol
- Proper scoring rules (`RPS`, `CE`) and distribution distance (`TVD`, explicitly *not* proper) are always reported before `Spearman`/`Pearson`.
- Calibration uses Exp 27's train-only `fit_ce_ordinal` fit (`n = 100` train items, strictly prompt-disjoint from validation).
- Bootstrap CIs: `B = 2,000` prompt-clustered draws, `seed = 20261231`, plus exact two-sided Clopper-Pearson 95% intervals (`cp95`).
- All matplotlib figures call `ax.grid(True)`.
