# Experiment 12 (as of 2026-12-01): Fixed `ATI` vs. Naive & Correlation Baselines + Paired Human `LORO` Intervals

**Date:** `2026-12-01` (as of `2026-12-01`)
**Status:** done, provisional (`H12-ati-vs-naive` falsified, `H12-ati-vs-corr` mixed, `H12-loro-paired` supported; `1e-9` alignment gate failed on `skampere2` Linux from L-BFGS-B float drift `<= 1.93e-7` on gate-named fields, with no verdict change under host-recomputed values)

## Overview
Zero judge/LLM-call (`$0.00` experiment spend) CPU study on SHA-pinned outputs from Experiments `03`, `07`, `10`, and `11` plus off-repo `items.jsonl` (`ad9ed552...`), `E39` `probe_manifest.json` (`6ca37762...`), the `60`-file `E39` `results/harvest/*.json` manifest (`58630c14...`), and the other raw files `exp07.analyze_part_a_and_b` reads (`E39` `panel.json`, `units_train_val.json`, `units_test.json`; `E42` `semantic_probe_manifest.json`, `semantic_screen.json`, `60` harvest files; `E68` `study_b_e39_proper_scores.json`; `28` single-file pins in total, `5` of them observed pins whose expected values are not verified in this repository, so the helper must check them before launch):
1. Tests whether not-refit `Exp 07` `ATI_cal_rps` beats leak-free `train+val` naive constant predictors (`CONST_mean_tv`, `CONST_median_q_tv`) and human-label correlation predictors (`RHO_ols_tv`, `ICC_ols_tv`) on `RPS`, `CE`, and `TVD` `MAE` across `Exp 07` `test` (`n = 18`) and pooled prospective `Exps 10+11` (`n = 4`) (verdict rules), plus `test_unseen_weights` (`n = 16`) and `LOMFO-CV` (`n = 56`, secondary and descriptive; baselines and `ATI_cal` are refit inside each fold on the other five base-weight families so no held-out family fits its own baseline).
2. Reports `9`-axiom `ATI_9_equal` and `ATI_9_min` (adding `1 - V_ord`, `1 - V_verb_crit`, `1 - V_rn`) as a descriptive diagnostic contrast on the `4` complete prospective judge LLMs (replication of known point values; confirmatory `ATI_9_min <= 0.75` testing is reserved for prospective `Exp 15`, on configurations whose `ATI_9_min` is not yet known).
3. Computes exact item-paired `15`-task cluster 95% confidence intervals for `judge - LORO_smoothed` on `RPS` and `CE` across `Exps 07`, `10`, and `11`.

- **Preregistration:** [`PREREG.md`](PREREG.md) (committed at `94f781e` before any run)
- **Results & artifacts:** [`results.md`](results.md) · [`scripts/analysis.py`](scripts/analysis.py) · [`tests/test_exp12.py`](tests/test_exp12.py) · [`results/summary.json`](results/summary.json) · [`results/alignment_gate.json`](results/alignment_gate.json)
