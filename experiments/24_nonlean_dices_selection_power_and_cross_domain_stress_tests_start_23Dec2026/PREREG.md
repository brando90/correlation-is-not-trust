# PREREG: 24_nonlean_dices_selection_power_and_cross_domain_stress_tests_start_23Dec2026 (date: 2026-12-23)

Commit this file before any run. Do not change it after the first run; add a dated "Amendment" section instead.

## Retrospective Disclosure
All three sub-studies (24A–24C) are registered retrospective CPU re-analyses of already-committed outputs from Exps 10, 13, 14, 18, 19, and 20 (`SEED = 20261223`, `B = 2000`, `R = 200`, `$0.00` spend). Proper scoring rules (`RPS`, `CE`) and distribution distance (`TVD`, not a proper scoring rule) are reported before `Spearman`/`Pearson` throughout.

## Hypothesis (one sentence)
Outside Lean on `DICES-350` (`200` conversations × `123` raters), strictly conversation-disjoint property selection and same-weights decoding changes (`temp = 0.6 -> 0.0`) separate stability behavior that human `RPS` misses or weakly detects, while RewardBench `math-prm` strict inversions reflect both shared hard items and judge-specific length/position biases that 7-judge majority voting reduces but does not eliminate.

## Properties and metrics
1. **24A (`DICES-350` Strictly Conversation-Disjoint Selection & Same-Weights Decoding TOST):**
   - *Disjoint selection (`R = 200` splits):* Split the `100` axiom-probed held-out `DICES-350` conversations into `50` train-audit / `50` test-eval conversations (keeping `fit_ce_ordinal_k3` calibration on the disjoint `150` `CRIT_TR` conversations and human-metric scoring on the `100` non-axiom + `50` train-audit conversations, strictly disjoint from the `50` test-eval conversations). Compare `RPS`, `CE`, `TVD`, `CORR`, `PROP_disjoint` (selecting lowest mean/max axiom rate on train-audit conversations), `HUMAN+PROP` (top-2 by RPS, tie-broken by `PROP_disjoint`), and `RAND` across the 5 Exp 13 judges (`gpt-6-astra`, `claude-opus-5-5`, `Qwen3.6-27B`, `Qwen3-Coder-30B-A3B`, `Qwen3-14B`). Report 2.5–97.5% intervals explicitly as **repeated-split ranges** (not population CIs).
   - *Same-weights decoding TOST (`Qwen3.6-27B` greedy `temp = 0.0` vs stochastic `temp = 0.6`):* Paired conversation-cluster bootstrap (`B = 2000`) for `ΔRPS`, `ΔCE`, `ΔTVD`, `ΔSpearman` (90% CI TOST at ±0.005 and ±0.01) vs `ΔV_ord` (`95% CI`).
2. **24B (`DICES-350` Power/MDE Curve + Complete `Exp 20E` All-Pairs Resolution):**
   - On `DICES-350`, compute 80%-power MDE and power curve (`n_ho in {25, 50, 100, 200, 400}`) separating the top-2 DICES judges (`claude-opus-5-5` vs `gpt-6-astra`) on human `ΔRPS` vs excess `V_ord - V_rep`.
   - On Lean (reading `items.jsonl` in place on `skampere1`, reusing Exp 20E exact math), compute the complete power/MDE table for **all three** top-2 `POOLED_H1` pairs: (i) preregistered `e14_opus55_claude_h1single` vs `e10_opus55_claude`, (ii) distinct-model `e10_opus55_claude` vs `e10_astra_codex`, and (iii) executed `e10_opus55_claude` vs `e14_astra_codex_h1single`.
3. **24C (RewardBench `math-prm` Cross-Judge Strict-Inversion Anatomy):**
   - Across all 7 Exp 19 judges (`447` `math-prm` pairs, post-rerun 0 invalid): pairwise Jaccard overlap and Fleiss' $\kappa$ of strict-inversion indicators; distribution of how many judges invert each pair (`>=1`, `>=2`, `>=4`, `7/7`); 7-judge majority-vote strict-inversion rate & 2-order RT loss (`95%` prompt-cluster bootstrap CI); length-bias check (`P(invert | len(rejected) > len(chosen))` vs `<=`, logistic slope of `log((len_rej+1)/(len_chosen+1))` on strict inversion); position bias `P(pick first)`.

## Data
- Exp 13 committed CSVs (`experiments/13_.../results/scores_*.csv`) + `dices_350.csv` (`/lfs/skampere1/0/brando9/at3747_exp13_run/dices_350.csv`).
- Exp 18/20 Lean `items.jsonl` (`/lfs/skampere1/0/brando9/veribench_e39/.../items.jsonl`, SHA `ad9ed552...`, read in place on `skampere1`).
- Exp 19 committed CSVs (`experiments/19_.../results/choices_*.csv`) + RewardBench parquet (`/lfs/skampere1/0/brando9/cint_exp19/reward-bench/data/filtered-00000-of-00001.parquet`, reading character lengths only; never writing raw text to repo).
- No new model calls.

## Baselines
- `CONST_train`, `LORO_smoothed`, `RAND` selection, Exp 20E Lean power curve.

## What would falsify it
- `H24A-decoding-tost`: Falsified if greedy vs stochastic `Qwen3.6-27B` `ΔRPS` 90% CI lies outside ±0.01 OR `ΔV_ord` 95% CI includes 0.
- `H24C-ensemble-nonzero`: Falsified if 7-judge majority vote achieves `0/447` strict inversions on `math-prm`.

## Models and harnesses
- CPU-only analysis (`python3`, `numpy`, `scipy`, `matplotlib`) on `skampere1` / Mac. No judge LLM calls.

## Cost estimate
- `$0.00` (CPU only).
