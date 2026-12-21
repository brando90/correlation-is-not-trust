# PREREG 20 (2026-12-20): Reviewer 2 CPU Stress Tests (Exps 20A–20E)

- **Date:** 2026-12-20 (committed prior to executing any analysis script in `experiments/20_*/scripts/`)
- **Base commit:** `d9c4a22`
- **Compute & spend:** CPU only, `$0.00` API spend, zero new LLM calls. Private human ratings (`items.jsonl`, SHA-256 `ad9ed552fc2ffac6328e6010bf6be82215dd74f1eddd791622d433126877a96c`) are read in place on `skampere1` and never written to the repository.
- **Retrospective / prior-exposure disclosure (STRICT):** All five sub-studies reanalyze already-collected outputs from Exps 03, 07, 10, 11, 14, 15, 17, 18, and 19 whose point estimates were previously inspected. Accordingly, Exps 20A–20E are **registered retrospective stress tests**, not zero-exposure prospective replications.
- **Global conventions:** Deterministic seed `SEED = 20261220`, `B = 2000` bootstrap draws. Proper scoring rules (**RPS, CE, TVD**) are always reported before rank/linear correlation (Spearman/Pearson).

---

## Sub-study 20A — Same Weights, Different Rubric: Human-Metric Blindness via TOST (Exp 14)

- **Motivation:** Tests whether holding model weights fixed and changing the evaluation rubric/aggregation (`H1_SINGLE` $\to$ `ENTAIL_MED3` in Exp 14) leaves human-side proper score (**RPS**) equivalent within $\pm 0.02$ while materially reducing compiler-checked weakening decision loss.
- **Models:** The 3 models evaluated under both protocols in Exp 14: `gpt-6-astra`, `claude-opus-5-5`, `Qwen3.6-27B`.
- **Method:** Paired task-cluster bootstrap (`B = 2000`, `SEED = 20261220`) using Exp 18's exact human loader (`10` train tasks, `15` held-out tasks) and Exp 17's decision-loss builder (`D1_weak_xfer`, `D1_overc_xfer`, `D3_weak`).
- **Metrics (proper scores first):**
  - Paired human $\Delta\mathrm{RPS} = \mathrm{RPS}(\text{ENTAIL\_MED3}) - \mathrm{RPS}(\text{H1\_SINGLE})$, $\Delta\mathrm{CE}$, $\Delta\mathrm{TVD}$, and $\Delta\rho_{\text{raw}}$, with 90% CI (for TOST) and 95% CI.
  - Paired weakened-statement decision loss difference $\Delta L_{\text{weak}} = L_{\text{D1\_weak\_xfer}}(\text{H1\_SINGLE}) - L_{\text{D1\_weak\_xfer}}(\text{ENTAIL\_MED3})$ with 95% task-cluster CI.
  - Secondary: fraction of human-side bootstrap resamples in which human-RPS selection chooses the violating rubric (`H1_SINGLE`) over `ENTAIL_MED3`.
- **Preregistered Hypothesis (`H20A-TOST`):** For each of the 3 models, (i) the 90% percentile CI of $\Delta\mathrm{RPS}$ falls strictly inside `[-0.02, +0.02]` (TOST equivalence at $\alpha = 0.05$, matching Exp 19's margin), AND (ii) the 95% CI of $\Delta L_{\text{weak}}$ lies strictly above `0`.
- **Confound disclosure:** `ENTAIL_MED3` changes both rubric instructions and 3-rotation median aggregation relative to `H1_SINGLE`; 20A tests the joint intervention with identical weights.

---

## Sub-study 20B — Order-Averaging as a Deployment Policy & Pointwise vs Pairwise (Exp 19 + Exps 11/15)

- **Motivation:** Evaluates order-averaging operationally (exact risk–coverage trade-off) and directly compares pointwise 0–5 scoring vs order-averaged forced-choice judging on the exact same 132 Lean CORE pairs and identical model weights.
- **Data:** All 7 Exp 19 `choices_*.csv` files (`11,984` rows: `lean_core` 132 pairs / 19 tasks, `lean_ms` 61, `lean_bug` 52, `hep-python` 164, `math-prm` 447) plus Exp 11/15 pointwise `scores_*.csv` for the 6 primary judges (`Qwen3.6-27B`, `Qwen3-Coder-30B`, `phi-4`, `Qwen3.5-9B`, `Qwen3-14B`, `Qwen2.5-7B`).
- **Policies compared (per stratum, task-cluster 95% CIs, Clopper–Pearson exact upper bounds on zero-event cells):**
  1. Single-order forced choice (`good_first` error, `bad_first` error, and expected random-order error $= \text{inv} + \frac{1}{2}\text{flip}$).
  2. Two-order voting with random tie-break (exact expected loss $= \text{inv} + \frac{1}{2}\text{flip}$).
  3. Two-order voting with abstention on flips (**coverage** $= 1 - \text{flip}$, **conditional error** $= \text{inv}/(1 - \text{flip})$, **unconditional strict error** $= \text{inv}$).
- **Pointwise vs pairwise comparison (132 Lean CORE pairs, 6 primary judges):**
  - Pointwise loss per pair: $1$ if $s_{\text{defect}} > s_{\text{gold}}$, $0.5$ if $s_{\text{defect}} = s_{\text{gold}}$, $0$ if $s_{\text{gold}} > s_{\text{defect}}$, using the same Exp 11/15 runs as Exp 19's human side (plus matched Exp 15 stochastic runs as sensitivity).
  - Order-averaged pairwise loss per pair: $1$ if both orders pick defect, $0.5$ if orders flip, $0$ if both orders pick gold.
- **Preregistered Hypotheses:**
  - `H20B-order-avg`: For primary `Qwen3.6-27B`, two-order abstention achieves Lean CORE unconditional strict error `< 0.05` at coverage `>= 0.95`; on `math-prm`, both strict inversion rate and two-order random-tie-break loss have 95% CI lower bounds `> 0` for all 7 judges.
  - `H20B-pw-vs-pt`: On Lean CORE, $L_{\text{pointwise}} - L_{\text{pairwise}} > 0$ with 95% task-cluster CI excluding `0` for at least `4` of the `6` primary judges.

---

## Sub-study 20C — Strictly Held-Out Task-Split Selection Rules (Exps 10–18)

- **Motivation:** Eliminates the same-task circularity of Exp 17/18's `PROP_x` comparator by enforcing strict task-disjoint outer splits for both property audits and human-side calibration/selection.
- **Protocol:** `R = 200` repeated random task splits (`SEED = 20261220`):
  - **Lean probe tasks:** On each split, partition Lean tasks 50/50 into disjoint `audit_train` and `eval_test` tasks (all candidates, gold references, and perturbations of a task stay on the same side).
  - **Human tasks:** Evaluate both (i) **full-split CV** (random 10-train / 15-val splits of the 25 human tasks, refitting ordinal-logit calibration strictly on each split's 10 train tasks) and (ii) **canonical human split** (fixed 10 train / 15 val, paired with random 50/50 disjoint Lean audit/test task splits).
  - **Panels:** `POOLED_H1` (14 H1 configs) and `POOLED_ALL17` (17 configs, including `ENTAIL_MED3`).
  - **Selection rules:** `RPS`, `CE`, `CORR` (raw Spearman), `PROP_disjoint` (leave-kind-out AND full-audit property violation on `audit_train` tasks only), `HUMAN_PLUS_PROP_fixed` ($0.5\,\tilde{\mathrm{RPS}} + 0.5\,\tilde{V}_{\text{train}}$, min–max normalized on selection split), `HUMAN_PLUS_PROP_nested` ($\lambda \in \{0, 0.25, 0.5, 0.75, 1\}$ chosen by inner 5-fold CV strictly inside `audit_train` tasks), `FIXED_DEFAULT` (`e10_astra_codex`), and `RANDOM` (panel mean).
- **Preregistered Hypothesis (`H20C-disjoint`):** On strictly held-out `eval_test` tasks, test whether `PROP_disjoint` or `HUMAN_PLUS_PROP` reduces `D1_weak_xfer` (and `D1_overc_xfer`) loss by `>= 0.05` relative to `RPS` and `CORR`. Report paired regret differences, 95% empirical intervals across splits, win rates, selection frequencies, and exact train/test task counts.

---

## Sub-study 20D — H1 Base-Rate & Family-Clustered Dose-Response Re-Analysis (Exp 03)

- **Motivation:** Addresses the 100% overall base rate (56/56 Exp 03 LLM configurations fail `Gate_all`; 34/34 low-$\rho$ vs 22/22 high-$\rho$) and non-independence across the 6 base model families.
- **Data:** `experiments/03_human_corr_vs_axiomatic_properties_cert_judge/results/judge_table.csv` (56 LLM configurations across 6 base families + 4 deterministic controls).
- **Method:**
  - Tabulate failure rates (`Gate_all`, `V_weak > 0.15`, `V_rep > 0.25`, `V_bug > 0.15`, etc.) overall, by $\rho \ge 0.70$ vs $\rho < 0.70$, top decile vs rest, and by base family, with exact Clopper–Pearson intervals.
  - Fit family-clustered logistic GLMs (cluster-robust sandwich SEs by base family AND 2,000-draw family-cluster bootstrap for finite-cluster inference with $G = 6$ families) and continuous OLS/fractional-logit models predicting `fail_V_weak` / `V_weak` and `fail_V_rep` / `V_rep` from `rho_heldout` (with and without harness covariate).
- **Preregistered Hypothesis (`H20D-dose-response`):** The `rho_heldout` slope for `V_weak` failure (and continuous `V_weak`) is negative with 95% family-cluster CI excluding `0`, whereas the slope for `V_rep` failure (and continuous `V_rep`) has a 95% family-cluster CI including `0`.

---

## Sub-study 20E — Human-Side Power & Minimum Detectable Effect (MDE) Curve

- **Motivation:** Quantifies the exact human-annotation sample size required to separate top judges by proper scores (**RPS**) and Spearman, contrasting it with compiler-checked Lean probe power.
- **Method:** Task-cluster bootstrap (`B = 2000`, `SEED = 20261220`) on `skampere1` private human data, scaling held-out human tasks $n_{\text{ho}} \in \{15, 30, 60, 120, 240\}$ (both with calibration fixed on the 10 train tasks and with $n_{\text{tr}} = \mathrm{round}(\frac{2}{3} n_{\text{ho}})$ scaled jointly).
- **Quantities reported (proper scores first):**
  1. Power and 80%-power MDE for separating the top-2 `POOLED_H1` judges (`e14_opus55_claude_h1single` vs `e10_opus55_claude` and top-2 distinct-model pair `e10_opus55_claude` vs `e10_astra_codex`) on human $\Delta\mathrm{RPS}$, $\Delta\mathrm{CE}$, $\Delta\mathrm{TVD}$, and $\Delta\rho_{\text{raw}}$ across $n_{\text{ho}} \in \{15, 30, 60, 120, 240\}$.
  2. Power for detecting the compiler-checked Lean decision-loss gap ($\Delta L \approx 0.286$ on `D1_weak_xfer`) across $n_{\text{lean}} \in \{5, 8, 10, 15, 20\}$ Lean tasks.
  3. 80%-power MDE of the Exp 18 `CORR - RPS` regret contrast at current $n_{\text{ho}} = 15$.
- **Preregistered Hypothesis (`H20E-power`):** (i) Achieving 80% power to detect the top-2 judges' human $\Delta\mathrm{RPS}$ ($\approx 0.0013$) requires `>= 150` held-out human tasks, whereas (ii) the compiler-checked Lean loss difference ($\approx 0.286$) reaches 80% power with `<= 10` Lean tasks.
