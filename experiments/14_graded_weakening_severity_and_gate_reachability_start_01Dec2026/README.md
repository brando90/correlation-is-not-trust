# Experiment 14 (as of 2026-12-01): Graded Theorem-Weakening Severity Ladder & `Gate_all` Reachability (`ENTAIL_MED3` vs. `H1_SINGLE`)

**Date:** `2026-12-01` (as of `2026-12-01`)
**Status:** preregistered (`PREREG.md` written before any model call; awaiting Stage 1 QA & commit before execution)

## Overview
Resolves two core questions for the written thesis on fresh `K = 4` Lean-verified batches (`seed = 20261201`, `414` target items across `106` batches = `32` criterion + `74` property batches):
1. **Non-ceiling graded severity (`H14-nonceiling-weak`):** Evaluates strict (`>`) and weak (`>=`) monotonicity across Lean-kernel-verified intermediate rungs (`weak L1 -> L2`, `overc L1 -> L2`, `ms_gold L1 -> L2 -> L3 -> L4`, and strictly ordered `5`-rung Kendall `tau_b` on `(0=ID1, 1=weak_L1, 2=weak_L2, 3=weak_L3, 4=vac_true)` across `19` shared tasks plus `(0=ID1, 1=ms_gold_L1, 2=ms_gold_L2, 3=ms_gold_L3, 4=ms_gold_L4)` separately across `14` `L4`-complete shared tasks) where base scores sit below `5/5`.
2. **Reachability of `Gate_all` (`H14-gate-reachable`):** Tests whether pairing explicit theorem-implication checks (`RUBRIC_ENTAIL_GATE`) with `M = 3` cyclic batch-order median aggregation (`ENTAIL_MED3`) enables `Qwen/Qwen3.6-27B` (`skampere1` `GPU 3` `--port 8003` only if a live `nvidia-smi` re-check before launch shows it idle; builder-reported, not verified), `gpt-6-astra` (`Codex CLI`, called directly with a self-enforced `80%` five-hour guardrail), or `claude-opus-5-5` (`plan-rr --experiment`, `80%` guardrail enforced by `plan-rr`) to both beat `CONST_train` on `RPS`/`CE`/`TVD` (`Spearman`, `Pearson`, and `ICC(A,1)` secondary) and pass all `6/6` `Gate_all` cuts under `>=`.

**Labels:** `H14-gate-reachable` is confirmatory for `ENTAIL_MED3` (its matched `H1_SINGLE` failure is a replication of a known `K = 5` outcome); `H14-nonceiling-weak` is a replication of known point values (descriptive, not confirmatory); the `tau_b` ladders and `ENTAIL_MED3` vs. `H1_SINGLE` step contrasts are new and descriptive.

**Cost and time:** `$0.00` extra spend. Frontier arms need `106` (`H1_SINGLE`) + `318` (`ENTAIL_MED3`) = `424` calls per judge, `848` for two, before retries. Estimated `6-12 h` wall (`1` GPU + `2` plan lanes; expect `2` or more quota windows; frontier arms may be partial and are then reported in `excluded_partial`); this estimate is not verified, and `3` quota windows would mean roughly `10-15 h`.

- **Preregistration:** [`PREREG.md`](PREREG.md)
- **Planned outputs (Stage 2):** `scripts/build_exp14_batches.py`, `scripts/run_exp14_judges.py`, `scripts/analysis.py`, `tests/test_exp14.py`, `results/scores_<config>.csv`, `results/summary.json`, figures (`ax.grid(True)`), and `results.md`.
