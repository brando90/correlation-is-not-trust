# Experiment 10 (2026-11-28): Prospective Zero-Exposure Multi-Property, Order-Invariance, & Fixed Exp 07 `ATI` Validation

**Date:** 2026-11-28 (as of 2026-11-28)
**Verdicts:** `H10-proper = SUPPORTED` · `H10-order = MIXED` · `H10-verb = MIXED` · `H10-ati-prospective_prereg_literal = SUPPORTED` (`MAE = 0.0100`, strict `>`) / `H10-ati-prospective_exp07_aligned = MIXED` (`ATI_cal_rps` `MAE = 0.0067` `SUPPORTED`; `ATI_min` `SUPPORTED`; `gpt-6-astra` `ATI_equal < ctl|editdist` `FALSIFIED` clause triggered)

Prospective out-of-lab test of Exp 07 & Exp 09's core predictions on brand-new Lean 4 / VeriBench evaluation runs across independent model families under identical discrete `0–5` 3-file rubric `H1` (`$0.00` extra spend across existing subscriptions):

- **Design:** [`PREREG.md`](PREREG.md) — `121` task-disjoint batches (`K <= 5`, `603` judgments): VeriBench criterion split (`CRIT_TR=30`, `CRIT_R1=45`), controlled held-out factorial (`CRIT_R2=45` same-order repeat, `CRIT_ORD=45` exact reversed `[5..1]` order, `VERB_CRIT=45` `LeanCompiler`-verified `+1,913`-char block-comment padding), and full axiomatic property suite (`393` probes: `ID1/ID2`, `MS_GOLD`, `BUG`, `WEAK`, `VAC`, `OVERC`, `FMT`, `RN_b/RN_d`, `VERB_GOLD`).
- **Results, Figures, & QA:** [`RESULTS.md`](RESULTS.md) · [`QA_MEGA_2026-11-28.md`](QA_MEGA_2026-11-28.md) · [`results/summary.json`](results/summary.json) · [`results/arm_metrics.csv`](results/arm_metrics.csv) · [`results/factorial_order_verb.csv`](results/factorial_order_verb.csv) · [`results/ati_prospective.csv`](results/ati_prospective.csv) · [`results/run_metadata.json`](results/run_metadata.json)
- **Scripts:**
  - Off-repo Lean probe builder (runs on `skampere1`): [`scripts/build_probes_exp10.py`](scripts/build_probes_exp10.py)
  - Multi-lab CLI runner: [`scripts/run_prospective_judges.py`](scripts/run_prospective_judges.py)
  - Public analysis & plotting (`<= 1e-9` Alignment Gate A1 vs. Exp 07): [`scripts/analysis.py`](scripts/analysis.py)
  - Unit & artifact-integrity suite (`python3 -m unittest discover -s experiments/10_prospective_zero_exposure_multi_property_and_order_invariance/scripts -v`): [`scripts/test_analysis.py`](scripts/test_analysis.py)
- **Reproduce analysis from committed CSVs (requires local SHA-pinned off-repo `items.jsonl`):**
  ```bash
  python3 experiments/10_prospective_zero_exposure_multi_property_and_order_invariance/scripts/analysis.py
  python3 -m unittest discover -s experiments/10_prospective_zero_exposure_multi_property_and_order_invariance/scripts -v
  ```
