# Exp 17 results: downstream-decision regret of judge-selection rules

**As of:** 2026-12-13 (America/Los_Angeles). **Status:** complete (all preregistered contrasts computed; Amendment 1 changes a metadata flag only). `scripts/analysis.py` was run after the PREREG commit `f5aa2d9`; an independent rerun of that exact script on SNAP skampere1 reproduced `results/summary.json` byte-for-byte (sha256 `68e04537...`). The committed `summary.json` comes from the Amendment 1 script and differs only in three `ce_fit_slope_positive` flags (full JSON diff). Tests: 6 passed. CPU only, no model calls, $0.

**Judge LLMs and harnesses (no new calls; scores reused from Exps 10/11/14/15):** `gpt-6-astra` (Codex CLI), `claude-opus-5-5` (Claude Code CLI), `Qwen/Qwen3.6-27B`, `Qwen/Qwen3-Coder-30B-A3B-Instruct`, `Qwen/Qwen3-14B`, `Qwen/Qwen3.5-9B`, `Qwen/Qwen2.5-7B-Instruct`, `microsoft/phi-4` (vLLM on SNAP B200). Analysis: Python 3 + numpy on the Grok Bot box.

> **Update (Exp 18, 2026-12-14):** resampling the human side (2000 draws) shows the fixed `CORR` and `RPS` picks below are unstable (the `RPS` pick is modal in only 36.5% of draws) and that every selection-rule regret contrast here becomes INCONCLUSIVE once that uncertainty is included. What survives: human metrics cannot separate gpt-6-astra from claude-opus-5-5 (paired `ΔRPS = 0.008 [-0.009, 0.054]`) while their Lean best-of-n loss differs by `0.286 [0.167, 0.408]`. See [Exp 18](../18_selection_uncertainty_of_human_metric_judge_picks_start_13Dec2026/RESULTS.md).

## Bottom line

1. **Picking a judge by human correlation costs eval decisions, and monotone recalibration does not help.** On the primary pool (`POOLED_H1`, 14 single-call H1-rubric configs, 19 tasks), the fixed full-sample correlation-picked judge (`e15_astra_codex_k3`, `gpt-6-astra` K=3, raw Spearman 0.844) has best-of-n regret 0.349 on the weakened-statement decision, versus 0.081 for the leave-kind-out property-audit pick (`Δ_corr = 0.268 [0.146, 0.384]`, bootstrap p = 0.0005). On the over-constrained decision the gap is not significant (`0.192 [-0.007, 0.331]`, p = 0.030 one-sided bootstrap tail but the interval includes 0), so `H17-regret` is **PARTIAL**. `CORR+CAL` is identical to `CORR` in every cell (the fitted map is strictly increasing, so the argmax, pairwise order and `tau_b` cannot change; this is an elementary invariance, not a finding).
2. **On `POOLED_H1`, the fixed full-sample `RPS` pick matches or beats the leave-kind-out property audit (`H17-rps` REFUTED), but that pick is fragile.** `RPS` picks `e10_opus55_claude` (`claude-opus-5-5`) and has regret 0.066 (weak) and 0.012 (over-constrained). `PROP_x` does not beat `RPS` on either decision and **loses** on the over-constrained one (`Δ_rps = -0.139 [-0.356, -0.019]`). The `RPS` pick rests on a 0.001 `RPS` margin over astra, has no selection variance (unlike split-half `PROP_x`), and in `P_15`, where opus is absent, `RPS` picks astra and `PROP_x` beats it on the weakened decision (`0.156 [0.027, 0.262]`). The preregistered `CE` and `TVD` sensitivities pick the same config as `RPS` in 6 of 7 panels (opus in `POOLED_H1`), so their regrets equal the `RPS` ones there. In `P_14` the proper scores disagree: `RPS` picks `e14_astra_codex_h1single` (weak-transfer regret 0.536) while `CE` and `TVD` pick `e14_opus55_claude_h1single` (0.290 [0.167, 0.411]); `PROP_x` beats `CE` there by 0.273 [0.127, 0.364] (weak) and 0.079 [0.000, 0.170] (over-constrained). Which proper score you use can flip the pick between these two judges. `CORR_cal` picks the same config as `CORR` in every panel. `RPS` beats `CORR` by 0.284 [0.171, 0.408] (weak) and 0.331 [0.214, 0.451] (over-constrained).
3. **The harm is ties, not inversions.** Under strict-inversion loss (a defect scored strictly above gold), every selected rule (`CORR`, `CORR+CAL`, `RPS`, `PROP_x`) has loss 0.000 in every panel, and every config has loss 0.000 on `D1s_weak_xfer` and `D1s_overc_xfer`. Only unselected non-beater configs invert on the all-kinds `D1s` (`Qwen3.5-9B` 0.045 in `POOLED_H1`; `Qwen2.5-7B` and `Qwen3.5-9B` 0.042 in `P_15`), which is why `RAND` is 0.003 to 0.012 there. On a 0..5 rubric a strict inversion is impossible whenever gold gets 5/5, so zero inversions partly reflects ceiling saturation. Correlation-picked judges give defective candidates the same top score as gold, so a best-of-n eval cannot tell them apart. Per PREREG, the write-up says "ties with gold", not "ranks a worse candidate above gold".
4. **The human metrics barely separate the two top judges, while the decisions separate them a lot.** `e10_astra_codex` (Exp 10, `gpt-6-astra` K=5, the `P_10_11` `CORR` pick) and `e10_opus55_claude` have held-out `RPS` 0.1334 [0.1138, 0.1545] vs 0.1324 [0.1128, 0.1539] and Spearman 0.839 vs 0.806 (Exp 10; `e15_astra_codex_k3`, the `POOLED_H1` `CORR` pick, has 0.844 and `RPS` 0.1337), yet their full-sample weakened-statement best-of-n loss is 0.531 vs 0.246 and their `V_weak` is 0.636 vs 0.182. Which human metric you use flips the pick; the `RPS` pick rests on a 0.001 `RPS` gap far inside either judge's interval.

## Preregistered verdicts (fixed-pick only; superseded for the eval-selection question by Exp 18)

| Hypothesis | Verdict | Deciding numbers (`POOLED_H1`; replication `P_10_11`, `P_15`) |
|---|---|---|
| `H17-regret` (`PROP_x` beats `CORR`; `CORR+CAL` does not close the gap) | **PARTIAL** | Weak: 0.268 [0.146, 0.384] win; over-constrained: 0.192 [-0.007, 0.331] null. `P_10_11`: 0.284 [0.171, 0.408], 0.246 [0.067, 0.380] (both win). `P_15`: 0.156 [0.027, 0.262] win, 0.018 [-0.089, 0.116] null. No loss anywhere. Ties with gold only (strict loss 0 everywhere). |
| `H17-rps` (`PROP_x` beats `RPS`) | **REFUTED** | Weak: -0.016 [-0.088, 0.036] null; over-constrained: -0.139 [-0.356, -0.019] **loss**. `P_10_11`: 0.000 [-0.008, 0.002] null, -0.094 [-0.232, -0.020] loss. `P_15` (opus absent, `RPS` = `CORR` = astra_k3): 0.156 [0.027, 0.262] win, 0.018 [-0.089, 0.116] null. |
| `CORR+CAL` = `CORR` (sanity, cf. sister repo Exp 69) | holds exactly | identical regrets in all 7 panels and all decisions |

Repo-level verdict rule from this PREREG gave **H1, EVALS part = PARTIAL** (by `H17-regret`), but only with the `CORR`/`RPS` picks held fixed. Exp 18 adds human-side selection uncertainty and every selection contrast becomes INCONCLUSIVE, so the current repo verdict for the eval-selection part of H1 is **INCONCLUSIVE** (see Exp 18). H1 descriptive part stays CONFIRMED (Exps 03/07/10/11/14/15; not retested). H2 not newly tested.

## Regret by selection arm (`POOLED_H1`, mean over 2000 splits; 95% task-cluster bootstrap, 2000 draws, seed 20261128)

Regret = eval-half loss minus `ORACLE` eval-half loss. Lower is better.

| Decision (tasks) | `ORACLE` loss | `CORR` | `CORR+CAL` | `RPS` | `PROP_x` | `RAND` |
|---|---|---|---|---|---|---|
| `D1_weak_xfer` (19), audit `PROP_no_weak` | 0.180 | 0.349 | 0.349 | 0.066 | 0.081 | 0.301 |
| `D1_overc_xfer` (19), audit `PROP_no_overc` | 0.040 | 0.344 | 0.344 | 0.012 | 0.151 | 0.349 |
| `D1` all defect kinds (22), audit `PROP` | 0.235 | 0.316 | 0.316 | 0.008 | 0.063 | 0.344 |
| `D2` pairwise (22) | 0.025 | 0.112 | 0.112 | 0.001 | 0.011 | 0.164 |
| `D3_weak` severity ladder (17) | 0.087 | 0.218 | 0.218 | 0.007 | 0.013 | 0.201 |
| `D3_ms` ladder (19) | 0.014 | 0.007 | 0.007 | 0.001 | 0.013 | 0.198 |
| strict `D1s*` (all) | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | ≤0.003 |

Contrasts (`POOLED_H1`):

| Decision | `Δ_corr = CORR − PROP_x` | `Δ_rps = RPS − PROP_x` | `CORR − RPS` |
|---|---|---|---|
| `D1_weak_xfer` | 0.268 [0.146, 0.384] (p = 0.0005) | -0.016 [-0.088, 0.036] | 0.284 [0.171, 0.408] |
| `D1_weak_xfer_rep` | 0.248 [0.134, 0.368] | -0.036 [-0.119, 0.051] | |
| `D1_overc_xfer` | 0.192 [-0.007, 0.331] (p = 0.030) | **-0.139 [-0.356, -0.019]** | 0.331 [0.214, 0.451] |
| `D1_overc_xfer_rep` | 0.140 [0.023, 0.303] | -0.191 [-0.292, -0.043] | |
| `D1` | 0.253 [0.143, 0.373] | -0.055 [-0.130, 0.013] | 0.308 [0.191, 0.436] |
| `D2` | 0.101 [0.058, 0.154] | -0.011 [-0.024, -0.001] | 0.112 [0.068, 0.165] |
| `D3_weak` | 0.206 [0.109, 0.283] | -0.006 [-0.046, 0.010] | 0.211 [0.129, 0.290] |
| `D3_ms` | -0.006 [-0.066, 0.010] | -0.012 [-0.068, 0.002] | |
| `D1_semantic_from_surface` | 0.150 [0.077, 0.209] | -0.180 [-0.288, -0.100] | |
| `D1_surface_from_semantic` (negative control) | 0.023 [0.000, 0.073] | 0.000 [0.000, 0.000] | |

Replication and secondary panels (`Δ_corr` / `Δ_rps`, confirmatory decisions):

| Panel (configs) | `CORR` pick / `RPS` pick | `D1_weak_xfer` | `D1_overc_xfer` |
|---|---|---|---|
| `P_10_11` (4) | astra / opus | 0.284 [0.171, 0.408] / 0.000 [-0.008, 0.002] | 0.246 [0.067, 0.380] / -0.094 [-0.232, -0.020] |
| `P_15` (7) | astra_k3 / astra_k3 | 0.156 [0.027, 0.262] / same | 0.018 [-0.089, 0.116] / same |
| `P_14` (6, incl. `ENTAIL_MED3`) | astra_h1 / astra_h1 | 0.520 [0.340, 0.622] / same | 0.422 [0.305, 0.536] / same |
| `POOLED_ALL17` (17, incl. `ENTAIL_MED3`) | astra_k3 / opus | 0.490 [0.310, 0.569] / 0.207 [0.061, 0.270] | 0.384 [0.251, 0.497] / 0.053 [-0.017, 0.123] |
| `BEATERS_H1` (8) | as `POOLED_H1` | 0.268 [0.146, 0.384] / -0.016 [-0.088, 0.036] | 0.192 [-0.007, 0.331] / -0.139 [-0.356, -0.019] |
| `BEATERS_ALL` (11) | as `POOLED_ALL17` | 0.490 [0.310, 0.569] / 0.207 [0.061, 0.270] | 0.384 [0.251, 0.497] / 0.053 [-0.017, 0.123] |

In `POOLED_ALL17` the property audit beats `RPS` on the weakened decision, but only by picking the `ENTAIL_MED3` rubric that was written to name the audited perturbations (Exp 14 Caveat 1). That is "a property audit picks the property-aware rubric", not pure judge selection, and PREREG labels it secondary. `P_14` contains the same `ENTAIL_MED3` configs and shares this caveat.

Pick agreement (`POOLED_H1`): `CORR` never agrees with any `PROP` variant (0.0% of splits). `RPS` agrees with `PROP_no_weak` in 51.9% and with `PROP_no_overc` in 36.9% of splits. A non-empty `Gate_all` exists in 26.9% of splits for the six-property `PROP`, 100% for `PROP_no_weak`, 55.0% for `PROP_no_overc`.

`D1_bug` (only `P_10_11` and `P_15` have `BUG` probes; about 11 tasks): `P_10_11` `Δ_corr = 0.169 [0.011, 0.287]`, `CORR − RPS = 0.210 [0.071, 0.350]`; `P_15` null.

## Caveats (read before citing)

1. **Tiny human-metric margins drive the `CORR` and `RPS` picks.** The `RPS` pick (opus) beats astra by 0.001 `RPS`, well inside both intervals; the `CORR` pick wins by 0.033 to 0.038 Spearman. The bootstrap intervals hold these full-sample picks fixed and do not cover human-rater or `CRIT` item-sampling uncertainty (stated in PREREG). That selection-uncertainty analysis is Exp 18 (done 2026-12-14 on SNAP): it makes every selection contrast here INCONCLUSIVE. There is also a selection-variance asymmetry: `CORR` and `RPS` are fixed full-sample picks (and 14 of 24 decision tasks are also `CRIT_HO` tasks), whereas `PROP_x` re-selects on about 9-task halves (`Gate_all` is empty in 45% of `PROP_no_overc` splits), which inflates `PROP_x` regret relative to `RPS`. So `RPS` beating `CORR` here is fragile, and `RPS` vs `PROP` is not a stable ordering; the robust statement is "human-agreement metrics cannot reliably separate judges whose eval decisions differ a lot".
2. **Ties, not inversions** (Bottom line 3). The uniform tie-break loss treats a judge that gives 5/5 to both gold and a defect as a coin flip. That is a real eval harm (best-of-n cannot pick gold), but it is not a judge preferring the worse candidate.
3. **Small task pool.** 17 to 24 Lean tasks from one frozen probe build (Exp 10). Intervals are wide and the leave-kind-out decisions use 19 tasks.
4. **Prior exposure.** Full-sample aggregate metrics were public and read before PREREG (disclosed there). Split-sample transfer contrasts were not computed before the commit.
5. In the first run, `ce_fit_slope_positive = False` for the four Exp 10/11 configs was a rounding artifact: the committed calibrated Spearman is rounded to 6 decimals, so it differs from the raw value by less than 5e-7 and failed the 1e-9 equality check. PREREG Amendment 1 widens the tolerance to 1e-5 (metadata flag only; every loss, pick and interval is unchanged, verified by diffing `summary.json`). The signs agree (positive) for every config except `Qwen3-Coder-30B` (Exp 11, -0.226 vs +0.226), which no rule picks in any panel. `CORR+CAL = CORR` therefore holds for every pick.
6. `CORR+CAL` is the sister repo's strong baseline in name only here: for argmax, pairwise and ladder decisions any strictly increasing recalibration is a no-op (sister repo brando90/corr-vs-ce-llm-judges-need-proper-scores-evals Exp 69 proves the related correlation-argmax result in Lean; its Exp 59 is a different estimand, calibrated proper risk on NLI/DICES).

## What this means for the paper (read with Exp 18)

- Fixed-pick only, not robust (Exp 18 makes it INCONCLUSIVE): `H17-regret` PARTIAL: under fixed full-sample rankings on this 19-task Lean pool, maximizing raw Spearman picks a judge with +0.268 [0.146, 0.384] higher tie-induced best-of-n regret than leave-kind-out property-audit selection on weakened statements (null on over-constrained, +0.192 [-0.007, 0.331]; +0.284 and +0.331 relative to the `RPS` pick), and strictly increasing recalibration cannot change rank decisions.
- Not supported for evals: **"proper scores are not enough, you need property audits."** On this pool the fixed full-sample `RPS` pick (opus, ahead of astra by 0.001 `RPS`) matched or beat the property audit, though `PROP_x` beats `RPS` when opus is absent (`P_15`) and human-sampling uncertainty is not modeled. The defensible version is weaker: the top two judges are statistically indistinguishable on human proper scores and correlation (Exp 18) but differ by about 0.29 in Lean decision loss, entirely through ties with gold. Note that on the full sample the property audit and `RPS` pick the same judge (`e10_opus55_claude`; weakened loss 0.246, over-constrained 0.053 = `ORACLE`), so the property audit is not shown to be a better selector; what differs between the two judges is their violation rates (`V_weak` 0.636 vs 0.182) and their decision loss.
