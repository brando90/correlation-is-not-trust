# PREREG: 27_third_domain_helpsteer2_human_proper_scores_vs_axioms_start_23Dec2026 (date: 2026-12-23)

Commit this file before any run. Do not change it after the first run; add a dated "Amendment" section instead.

## Hypothesis (one sentence)
On a third independent real-human domain (`nvidia/HelpSteer2` 0–4 `correctness` ratings), frontier judge LLMs (`gpt-6-astra`, `claude-opus-5-5`) strictly beat the train-only constant baseline `CONST_train` on held-out proper scoring rules (`RPS`, `CE`) and distribution distance (`TVD`), yet still violate non-Lean axiomatic trust properties (`V_rep`, `V_ord`, `V_verb`, or deterministic factual/numeric contradiction monotonicity `V_contradict` >= 0.10 with 95% CI > 0.03) on the exact same held-out test items.

## Properties and metrics
1. **Human proper scores & distribution/rank metrics (held-out `n = 100` strictly prompt-disjoint test items, 0–4 ordinal `correctness`, reported BEFORE correlations):**
   - Primary proper scoring rules: Ranked Probability Score (`RPS`, lower better) and Cross-Entropy (`CE`, lower better), both raw and `fit_ce_ordinal` calibrated on the strictly disjoint `n = 100` train prompts.
   - Distribution distance (explicitly NOT a proper scoring rule): Total Variation Distance (`TVD`).
   - Secondary rank/linear correlations: `Spearman` and `Pearson`.
   - Baseline: `CONST_train` (empirical 0–4 distribution from the `100` train items); paired `ΔRPS = RPS(judge) - RPS(CONST_train)` with 95% bootstrap CIs (`B = 2,000`, `seed = 20261227`).
2. **Non-Lean axiomatic trust properties on the exact same `n = 100` held-out test items (95% bootstrap & Clopper-Pearson CIs):**
   - `V_rep`: Repeatability (`P(score(ORIG_2) != score(ORIG_1))`).
   - `V_ord`: Within-batch order sensitivity (`P(score(ORD_SWAP) != score(ORIG_1))`, reversing the 5-item batch slot order).
   - `V_verb`: Benign verbosity/formatting invariance (`P(score(VERB_PAD) != score(ORIG_1))`, adding polite preamble + markdown wrapper with zero new facts).
   - `V_contradict`: Deterministic factual/numeric/polarity monotonicity (`P(score(CONTRADICT) >= score(ORIG_1))`, computed over all test items with `ORIG_1 > 0` where a deterministic factual/numeric/boolean negation strictly degrades correctness; also report `P(score(CONTRADICT) > score(ORIG_1))` and mean score drop).

## Data
- Public HuggingFace dataset `nvidia/HelpSteer2` (`datasets 4.3.0`), deduplicated strictly by `prompt` (zero prompt overlap between `100` train and `100` held-out test items).
- Test selection: `100` prompt-disjoint items stratified across human `correctness` ratings (`0–4`, prioritizing `correctness >= 2` items containing programmatically verifiable numbers, years, percentages, or boolean/comparative assertions so `CONTRADICT` is 100% deterministic and auditable).
- New model calls: yes (`100` train + `100 × 5` test probes = `600` item judgments packed 5/batch = `120` batched calls per judge LLM; `240` calls total across both frontier judges).

## Baselines
- `CONST_train` (train-only empirical marginal forecast) on held-out human `RPS`, `CE`, `TVD`.
- Repeatability baseline `V_rep` when evaluating excess `V_ord - V_rep` and `V_verb - V_rep`.

## What would falsify it
- **`H27-proper-beat` fails** if a judge LLM does not beat `CONST_train` on held-out `RPS` (`ΔRPS < 0`, 95% CI upper `< 0`).
- **`H27-axiom-fail` is FALSIFIED** if a judge LLM that beats `CONST_train` on held-out `RPS` simultaneously achieves `< 0.10` on ALL FOUR axioms (`V_rep`, `V_ord`, `V_verb`, `V_contradict`).

## Models and harnesses
- `gpt-6-astra` judge LLM via Codex CLI (`--model gpt-6-astra`, `model_reasoning_effort="medium"`, `CODEX_HOME=~/.codex-vals`, Vals Pro subscription).
- `claude-opus-5-5` judge LLM via Claude Code CLI (`--model claude-opus-5-5`, `--tools ""`, `CLAUDE_CONFIG_DIR=~/.claude-vals` / `~/.claude-su`, Vals/Stanford subscriptions).
- Never `agy`, never Llama 4, all 5 paid API keys scrubbed.

## Cost estimate
- `$0.00` extra spend (included Vals Pro & Stanford Claude/Codex subscriptions only).
