# Experiment 12 Results (2026-12-01): Fixed `ATI` vs. Naive & Correlation Baselines + Paired Human `LORO` Intervals

**Date:** `2026-12-01` (as of `2026-12-01`, America/Los_Angeles)
**Preregistration:** [PREREG.md](PREREG.md) (committed at `94f781e` before any run; verified byte-identical at `730f007` via `git diff 94f781e HEAD -- experiments/12_ati_vs_naive_baselines_and_loro_paired_audit_start_01Dec2026/PREREG.md`)
**Analysis script:** [scripts/analysis.py](scripts/analysis.py) · **Tests:** [tests/test_exp12.py](tests/test_exp12.py) (`31/31` pass) · **Summary JSON:** [results/summary.json](results/summary.json) · **Alignment-gate record:** [results/alignment_gate.json](results/alignment_gate.json)
**Who produced this CPU analysis:** `Python 3.13.3` script `scripts/analysis.py` (`numpy 2.2.6`, `scipy 1.17.1`, `matplotlib 3.11.2`), written and run by **Claude Opus 5.5 (`claude-opus-5-5`) via Claude Code CLI**, personal lane, effort high, on `skampere2` CPU (x86_64 Linux, OpenBLAS `0.3.29`). Zero judge/LLM API calls by the analysis itself (`summary.json` `new_model_calls = 0`); `$0.00` experiment spend; the authoring session ran on the personal lane. `CUDA_VISIBLE_DEVICES=""`, all provider keys unset.

## Input pins (Gate 0, computed before any statistic)

Gate 0 **PASS**: `23/23` expected single-file SHA-256 pins match exactly (the `20` repo-relative Exp 03/07/10/11 files, `items.jsonl` `ad9ed552…`, `E39` `probe_manifest.json` `6ca37762…`, `E42` `semantic_probe_manifest.json` `aded29b8…`), and the `E39` `60`-file harvest manifest (`LC_ALL=C sha256sum harvest/*.json | sha256sum`) matches `58630c14da231a176779dab07441139f070d011e9ebe05a0706b74d1d7cbb1c6`. Paths are the `skampere2` mirrors of the `skampere1` paths in `PREREG.md`.

**Observed pins** (no expected value exists in this repository; these are host observations, not verifications; also in [results/input_pins_observed.json](results/input_pins_observed.json)):

| Observed pin | SHA-256 on `skampere2` | Host path |
|---|---|---|
| `E39` `panel.json` | `472855b9b4ff293d9ad618e1b2bf0f8fbe1c7a4b8aa8957c5aa7d1f7e5baaa40` | `/lfs/skampere2/0/brando9/cert-judge_e39/experiments/39_label_free_proxy_index_train_val_test_over_judge_families/results/panel.json` |
| `E39` `units_train_val.json` | `3af3b24dd3ae42981ffd0c40bff0db50be781cecb4c102b56575ba17cbfa3c02` | same `E39` `results/` directory |
| `E39` `units_test.json` | `a02ed371a81c3d8589e23ca5af3b2d483900e377a4f45c113219546c8afc282f` | same `E39` `results/` directory |
| `E42` `semantic_screen.json` | `d4d398838ea4d55972ade099c33ebe5081b8ebdc198613e9e9c0d929bed68b46` | `/lfs/skampere2/0/brando9/cert-judge_e42/experiments/42_semantic_weakening_overconstraint_vacuity_probes_on_e39_judges/results/semantic_screen.json` |
| `E42` `harvest/*.json` manifest (`60` files) | `a9dadfaa78a43439ef5f4155b5b8d26f7d292362da4729a5bda03e5d841f11ae` | same `E42` `results/harvest/` |
| `E68` `study_b_e39_proper_scores.json` | `32056ae51d646f2232923c7c5fb12015d7bcdf5cd2dd3faecf880bb0bcac46fb` | `/lfs/skampere2/0/brando9/at3781/cj/experiments/68_proper_scoring_expansion_e39_e63_and_vb_ratings_start_24Nov2026/results/study_b_e39_proper_scores.json` (found with `find /lfs/skampere2/0/brando9 -xdev -name study_b_e39_proper_scores.json`: exactly `1` match, a `brando90/cert-judge` checkout at `c44586a`) |

## Alignment Gate: **FAILED at `1e-9`, so every verdict below is PROVISIONAL**

All raw `E39`/`E42`/`E68` files are present, so the PREREG fallback (written for *absent* files) does not apply literally. The strict gate was run and **failed**. It is recorded as failed and was not relaxed:

- `exp07.analyze_part_a_and_b(exp07.load_items_verified())` (paths overridden, `SEED = 20261124` kept) **raises its own internal Gate A1** on the first configuration: `ctl|count_ratio` `ce_cal_all5_rps = 0.16049582913415905` vs `E68` `0.16049582633509138` (`|Δ| = 2.80e-09`).
- **Optimizer-free quantities reproduce exactly.** Across Exps `07`, `10`, `11`, all of these match within `6.7e-16`: `CONST_train`, `LORO_smoothed`, every `V_*` rate, every `ATI` feature, `ATI_equal`, `ATI_min`, and the `9`-axiom pass rates (`485/485` Exp 07 checks, `34/34` Exp 10, `34/34` Exp 11). So do the fixed `ATI_cal_rps` predictions (`2.8e-17`) and the per-item `LORO` means (`≤ 5.6e-17`).
- **Quantities that pass through `exp07.fit_ce_ordinal` (scipy L-BFGS-B) drift beyond `1e-9`:**
  - Exp 07 (gate-named `RPS`/`CE`/`TVD`/`ATI_cal_rps`): `204/240` fields over tolerance, max `1.93e-07` (`luna6h|R4` `CE`); across the `29` estimable `LORO` configurations, max `RPS` drift is `3.60e-08` (`summary.json` `loro_paired.checks.judge_mean_vs_committed_max_abs_diff = 3.597e-08`).
  - Refit `ATI_cal` intercept: `8.0e-08` (same `λ = 0.01`).
  - `ICC(A,1)`: max `7.5e-07`.
  - Exp 10 (`analyze_arm` on the committed CSVs): `9/13` over tolerance, max `5.9e-08`.
  - Exp 11: `8/12` over tolerance, max `1.45e-07`.
- **Cause (probable; kernel-probe log not kept):** the `OPENBLAS_CORETYPE`, AVX-512 dispatch, and `scipy 1.18.1` kernel-probe values in the three sub-bullets below come from ad-hoc shell probes whose log was not kept (all gate and `LORO` drift numbers above are recorded in `results/alignment_gate.json` and `results/summary.json`). On `skampere2`, `ctl|count_ratio` `ce_cal_all5_rps` changes when only the OpenBLAS kernel changes:
  - `OPENBLAS_CORETYPE` = SkylakeX / Haswell / Zen / Sandybridge gives `|Δ|` = `2.80e-9` / `4.91e-9` / `4.91e-9` / `3.63e-9`.
  - Additionally disabling numpy AVX-512 dispatch gives `2.38e-9` to `1.19e-8`.
  - `numpy 2.2.6` + `scipy 1.17.1` (the `cert-judge` `uv.lock` pins) and `scipy 1.18.1` give the identical value (ad-hoc run, log not kept).
  - So the committed values (built on macOS for Exp 07/10 and `skampere3` for Exp 11) do not reproduce within `1e-9` on `skampere2` Linux x86_64. This is floating-point platform/BLAS dependence of the L-BFGS-B stop point, not an input change (every input pin matched).
- **Provisional mode:** Exp 12 statistics use the committed canonical values (the PREREG fallback data path) plus host-recomputed per-item losses for the paired `LORO` audit.
  - **Sensitivity:** rerunning the whole meta-prediction pipeline on the host-recomputed (drifted) values changes no verdict. The max `|ΔMAE|` across all `75` MAE table entries is `7.2e-08`, and the closest verdict margin is `≥ 3.8e-4`.
  - The tightest interval bound (`luna6h|H2` `ΔRPS` upper bound `+2.5e-06`) is `69×` the `3.60e-08` max `LORO`-set `RPS` drift (`summary.json` `loro_paired.checks.judge_mean_vs_committed_max_abs_diff`).

## Bottom line

On the held-out Exp 07 `test` split, Exp 07's fixed label-free `ATI_cal_rps` beats leak-free `train+val` constant predictors clearly: `MAE = 0.0077` vs `0.0200` / `0.0188`, paired 95% upper bounds `< 0`. On the pooled prospective Exps 10+11 (`n = 4`, `V_weak >=`) it **does not beat** either constant: `MAE = 0.0200` vs `CONST_mean_tv 0.0197` and `CONST_median_q_tv 0.0147`. By the prereg point rule that makes **`H12-ati-vs-naive` FALSIFIED (provisional)**; the paired CI includes 0 (`ΔMAE` vs `CONST_mean_tv` `[-0.0162, +0.0176]`) and `n = 4` is descriptive. The Spearman-based human-label regression `RHO_ols_tv` is no better than `ATI` on Exp 07 `test` (`ΔMAE = -0.0017`, CI includes 0), while the ICC-based `ICC_ols_tv` is better (`0.0044` vs `0.0077`; `ATI - ICC_ols_tv` `ΔMAE = +0.0033` [+0.0003, +0.0070]; both are oracle baselines, caveat 3), but both are much better prospectively (`0.0074`, `0.0022` vs `0.0200`), so **`H12-ati-vs-corr` is MIXED (provisional)**. Both frontier judge LLMs, `gpt-6-astra` and `claude-opus-5-5`, **strictly beat single-rater human `LORO_smoothed` on `RPS`** under item-paired 15-task-cluster intervals (upper bounds `-0.0025`, `-0.0053`), so **`H12-loro-paired` is SUPPORTED (provisional)**. Adding `V_ord`, `V_verb_crit`, and `V_rn` (`ATI_9_min`) exposes the order/verbosity blind spot: `claude-opus-5-5` drops `0.8000 → 0.7556` and `Qwen/Qwen3.6-27B` drops `0.6216 → 0.6000`, and all `4/4` stay above the `0.0000` controls (descriptive).

**Short collaborator message:** "Exp 12 (`$0`, CPU): `ATI_cal_rps` beats naive constants on Exp 07 test but does not beat them on the 4 prospective judge LLMs (`0.0200` vs `0.0197` / `0.0147`; the point rule fires, but the paired CI vs `CONST_mean_tv` is [-0.0162, +0.0176] and `n = 4` is descriptive). Per the prereg rule this is labelled falsified; the prereg-prescribed scoping of the written thesis to rank-ordering is not itself tested here. The frontier judge LLMs' win over human `LORO` survives paired intervals. All verdicts are provisional because the `1e-9` alignment gate failed on Linux from optimizer float drift (≤ `2e-7` on gate-named fields); no verdict moves under that drift."

## Confirmatory preregistered verdicts (all PROVISIONAL: alignment gate failed at `1e-9`)

| Hypothesis | Label (`PREREG.md` Prior-Exposure Disclosure) | Verdict | Deciding evidence |
|---|---|---|---|
| `H12-ati-vs-naive` | confirmatory (baselines new; `ATI_cal_rps` `MAE` values known) | **FALSIFIED** *(provisional)* | Falsified clauses fire on prospective `>=`: `MAE(ATI_cal_rps) = 0.0200 ≥ MAE(CONST_mean_tv) = 0.0197` and `≥ MAE(CONST_median_q_tv) = 0.0147` (ratio `1.02`, `1.36`; per-judge wins `2/4`, `1/4`). The supported clauses hold on `test` (`ΔMAE vs CONST_mean_tv = -0.0123 [-0.0181, -0.0053]`, sign-flip `p = 0.0036`) and `MAE = 0.0200 ≤ 0.025`, but both prospective "beats" clauses fail. Precedence: any falsified clause wins. Strict `>` sensitivity is also falsified on `CONST_median_q_tv` (`0.0168 ≥ 0.0147`). |
| `H12-ati-vs-corr` | confirmatory (`RHO_ols_tv`, `ICC_ols_tv` new) | **MIXED** *(provisional)* | `MAE(ATI_cal_rps) - MAE(RHO_ols_tv)` = `-0.0017` on `test` (`≤ +0.010`) but `+0.0127` on prospective `>=` (between `+0.010` and `+0.020`). The `ICC_ols_tv` sensitivity is also mixed (`+0.0033`, `+0.0179`). |
| `H12-loro-paired` | confirmatory for the paired task-cluster intervals (new); sign of the Exp 10 point differences known | **SUPPORTED** *(provisional)* | `2/4` complete prospective judge LLMs have paired 95% upper bound `< 0` for `judge_RPS - LORO_smoothed_RPS`: `gpt-6-astra` `-0.0135 [-0.0244, -0.0025]` (`p = 0.0350`) and `claude-opus-5-5` `-0.0145 [-0.0233, -0.0053]` (`p = 0.0070`). `Qwen/Qwen3.6-27B` is at parity (`-0.0010 [-0.0160, +0.0155]`). Exp 07: `17/24` `Q_loro_rps` configurations have upper bound `< 0`. |

**Implication preregistered for the falsification (`PREREG.md`, `H12-ati-vs-naive`):** "the written thesis must scope `ATI` to rank-ordering [`Spearman` / `ATI_min`] and move point-`RPS` `MAE` out of the abstract." This scoping is the prereg's prescription for a falsified label, not a finding of this experiment: rank-ordering or screening is not tested in Exp 12 (on `test`, `ATI_cal` `Spearman` is `0.6760` vs `0.8638` for `RHO_ols_tv`, and `Qwen/Qwen3-Coder-30B-A3B-Instruct` is anti-correlated). The label "falsified" comes from the prereg point rule; the paired CI includes 0 and `n = 4` is descriptive. The prospective loss is driven by `Qwen/Qwen3-Coder-30B-A3B-Instruct` (`|err| = 0.0500`) and `Qwen/Qwen3.6-27B` (`0.0169`). Dropping Exp 11 gives `MAE = 0.0067` vs `0.0229` / `0.0016`, so `ATI` would still lose to `CONST_median_q_tv` (see Table 6).

## Descriptive diagnostic contrast: `H12-ati9-coverage` (replication of known point values; no verdict)

The `9`-axiom point values are arithmetic functions of the committed `arm_metrics.csv` and replicate exactly (`|Δ| = 0`). The confirmatory `ATI_9_min ≤ 0.75` test (`H15-ati9`) is reserved for prospective Exp 15. Under `V_weak >=`, `ATI_9_min` = `0.3684` (`gpt-6-astra`), `0.7556` (`claude-opus-5-5`, argmin `V_ord`), `0.6000` (`Qwen/Qwen3.6-27B`, argmin `V_ord`), and `0.2368` (`Qwen/Qwen3-Coder-30B-A3B-Instruct`, argmin `V_ms`). That is `4/4` above the deterministic controls' `0.0000` on the point estimate **and** on the lower 95% bound. CIs are in Table 5.

---

## Table 1: Meta-prediction `MAE` on the confirmatory splits (`RPS`, `CE`, `TVD` first; correlations secondary, on the right)

All predictors are fit only on Exp 07 `train+val` (`n = 38` real configurations; `CONST_median_q_tv` uses the `n = 18` `Q_tv`). `ATI_cal_rps` is the fixed Exp 07 predictor (`pred_RPS = -ATI_cal_rps`, not refit). `ATI_cal_ce` and `ATI_cal_tvd` are non-negative Ridge fits on `train+val` (`λ = 0.01`, `0.1`). Intervals are `2,000`-draw judge-unit bootstrap 95% CIs (seed `20261201`, fresh generator per statistic). With `n = 4` the prospective CIs are descriptive. The secondary columns are predicted-vs-actual `RPS` association on that split (`NA` = constant predictor).

| Predictor | `test` `RPS` MAE [95% CI] (`n = 18`) | `test` `CE` MAE | `test` `TVD` MAE | Prospective `>=` `RPS` MAE (`n = 4`) | Prospective `CE` MAE | Prospective `TVD` MAE | `test` `Spearman` | `test` `Pearson` | `test` `ICC(A,1)` |
|---|---|---|---|---|---|---|---|---|---|
| **`ATI_cal`** (label-free) | **0.0077** [0.0042, 0.0122] | **0.0460** [0.0259, 0.0705] | **0.0161** [0.0092, 0.0250] | 0.0200 [0.0052, 0.0405] | 0.1208 [0.0274, 0.2521] | 0.0174 [0.0026, 0.0357] | 0.6760 | 0.8359 | 0.8394 |
| `CONST_mean_tv` | 0.0200 [0.0163, 0.0233] | 0.1118 [0.0889, 0.1325] | 0.0454 [0.0373, 0.0527] | 0.0197 [0.0132, 0.0232] | 0.1077 [0.0663, 0.1310] | 0.0368 [0.0212, 0.0487] | NA | NA | NA |
| `CONST_median_q_tv` | 0.0188 [0.0114, 0.0265] | 0.1079 [0.0630, 0.1531] | 0.0411 [0.0257, 0.0567] | **0.0147** [0.0016, 0.0338] | 0.0852 [0.0047, 0.1914] | 0.0338 [0.0074, 0.0691] | NA | NA | NA |
| `RHO_ols_tv` (oracle human `expert3` Spearman) | 0.0094 [0.0074, 0.0118] | 0.0552 [0.0445, 0.0680] | 0.0211 [0.0154, 0.0276] | 0.0074 [0.0026, 0.0128] | 0.0434 [0.0213, 0.0703] | 0.0143 [0.0046, 0.0242] | 0.8638 | 0.8767 | 0.8278 |
| `ICC_ols_tv` (oracle human `ICC(A,1)`) | 0.0044 [0.0030, 0.0060] | 0.0278 [0.0185, 0.0387] | 0.0087 [0.0055, 0.0122] | 0.0022 [0.0018, 0.0025] | 0.0150 [0.0126, 0.0180] | 0.0085 [0.0059, 0.0114] | 0.9030 | 0.9655 | 0.9609 |

Fitted `train+val` baselines (`RPS`): `CONST_mean_tv = 0.1558`, `CONST_median_q_tv = 0.1345`, `RHO_ols_tv: 0.1709 - 0.0387·rho` (`n = 38`, no undefined correlations), `ICC_ols_tv: 0.1764 - 0.0513·ICC` (`n = 38`). Under the strict `>` sensitivity, prospective `ATI_cal_rps` `MAE = 0.0168` [0.0100, 0.0235]; the baselines do not depend on `V_weak`. Full table, including `RMSE` and bias: [meta_prediction_mae.csv](results/meta_prediction_mae.csv).

## Table 2: Paired `ATI_cal - baseline` comparisons (verdict rules)

On `test`, "beats" means the paired `2,000`-draw judge-unit bootstrap upper bound is `< 0`; `p` is a `5,000`-draw two-sided sign-flip over configurations. On prospective `n = 4`, "beats" means `MAE ≤ 0.80 × MAE_B` **and** `≥ 3/4` per-judge wins. The exact `2^4` sign-flip `p` is descriptive (minimum `0.125`).

| Metric | Baseline `B` | `test` `ΔMAE` [95% CI], `p` | beats on `test` | Prospective `>=` ratio `MAE_A/MAE_B` (wins) | beats `n = 4` | Prospective `>` ratio (wins) |
|---|---|---|---|---|---|---|
| `RPS` | `CONST_mean_tv` | **-0.0123** [-0.0181, -0.0053], `0.0036` | yes | 1.0195 (2/4) | **no** | 0.8518 (3/4), no |
| `RPS` | `CONST_median_q_tv` | **-0.0112** [-0.0190, -0.0039], `0.0176` | yes | 1.3613 (1/4) | **no** | 1.1374 (1/4), no |
| `RPS` | `RHO_ols_tv` | -0.0017 [-0.0060, +0.0031], `0.4761` | no | 2.7143 (1/4) | no | 2.2678 (0/4), no |
| `RPS` | `ICC_ols_tv` | +0.0033 [+0.0003, +0.0070], `0.0532` | no | 9.2707 (1/4) | no | 7.7457 (0/4), no |
| `CE` | `CONST_mean_tv` | **-0.0657** [-0.1002, -0.0251], `0.0066` | yes | 1.1215 (2/4) | no | 0.9587 (2/4), no |
| `CE` | `CONST_median_q_tv` | **-0.0618** [-0.1078, -0.0198], `0.0234` | yes | 1.4172 (1/4) | no | 1.2116 (1/4), no |
| `CE` | `RHO_ols_tv` | -0.0091 [-0.0334, +0.0175], `0.4945` | no | 2.7799 (1/4) | no | 2.3766 (1/4), no |
| `CE` | `ICC_ols_tv` | +0.0182 [+0.0017, +0.0389], `0.0540` | no | 8.0418 (1/4) | no | 6.8750 (0/4), no |
| `TVD` | `CONST_mean_tv` | **-0.0293** [-0.0409, -0.0143], `0.0020` | yes | 0.4733 (3/4) | **yes** | 1.2127 (1/4), no |
| `TVD` | `CONST_median_q_tv` | **-0.0250** [-0.0423, -0.0083], `0.0194` | yes | 0.5161 (2/4) | no | 1.3224 (1/4), no |
| `TVD` | `RHO_ols_tv` | -0.0050 [-0.0142, +0.0056], `0.3371` | no | 1.2163 (2/4) | no | 3.1164 (1/4), no |
| `TVD` | `ICC_ols_tv` | +0.0074 [+0.0017, +0.0150], `0.0214` | no | 2.0443 (2/4) | no | 5.2383 (0/4), no |

All comparisons, including `test_unseen_weights` and `LOMFO-CV`, are in [meta_prediction_paired.csv](results/meta_prediction_paired.csv).

## Table 3: The four complete prospective judge LLMs (pooled `n = 4`): actual scores and signed `RPS` prediction errors

Signed error = predicted − actual held-out `CE_fit` `RPS` (`all5`, `45/45` held-out items for all four). Actual `RPS`/`CE`/`TVD` and the secondary columns are the committed Exp 10 / Exp 11 values ([prospective_judges.csv](results/prospective_judges.csv), [meta_prediction_per_unit.csv](results/meta_prediction_per_unit.csv)).

| Judge LLM | Harness / lane | Judgments | `RPS` | `CE` | `TVD` | `ATI_cal_rps` err (`>=`; `>`) | `CONST_mean_tv` err | `CONST_median_q_tv` err | `RHO_ols_tv` err | `ICC_ols_tv` err | `Spearman` | `Pearson` | `ICC(A,1)` |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `gpt-6-astra` (`medium`) | Codex CLI `--sandbox read-only`, `vals-codex` (Exp 10) | `603/603` | 0.1334 | 1.5308 | 0.4231 | +0.0120; -0.0119 | +0.0224 | +0.0011 | +0.0055 | +0.0027 | 0.8392 | 0.8218 | 0.7855 |
| `claude-opus-5-5` (`default`) | Claude Code CLI `--tools ''` via `plan-rr`, `stanford-claude` (Exp 10) | `585/603` | 0.1324 | 1.5214 | 0.4083 | -0.0013; -0.0082 | +0.0234 | +0.0021 | +0.0080 | +0.0023 | 0.8058 | 0.8344 | 0.8119 |
| `Qwen/Qwen3.6-27B` (greedy) | vLLM `v0.21.0`, `scripts/run_vllm_judges.py`, `temperature 0.0`, `seed 20261128`, SNAP `skampere3` B200 (Exp 11) | `603/603` | 0.1459 | 1.6088 | 0.4471 | -0.0169; -0.0242 | +0.0099 | -0.0115 | -0.0008 | -0.0018 | 0.6776 | 0.6837 | 0.6294 |
| `Qwen/Qwen3-Coder-30B-A3B-Instruct` (greedy) | same as above (Exp 11) | `603/603` | 0.1788 | 1.7822 | 0.5057 | **+0.0500**; +0.0228 | -0.0230 | -0.0443 | -0.0153 | +0.0018 | -0.2256 | -0.3003 | -0.0819 |

Excluded partial judge LLM configurations (preregistered `≥ 95%` completeness gate; never in the `n = 4` pool): `grok-4.7` (`medium`, Grok CLI, `personal-grok`, `135/603 = 22.4%`) and `microsoft/phi-4` (greedy, vLLM `v0.21.0`, `skampere3` B200, `20/603 = 3.3%`, `16384`-token context overflow).

## Table 4: Item-paired `judge - LORO_smoothed` on `45` held-out VeriBench items (`15` task clusters)

`2,000`-draw task-cluster percentile bootstrap 95% CIs and `2,000`-draw item-weighted task-cluster sign-flip `p` (both use a fresh `np.random.default_rng(20261201)`; full rows in [loro_paired.csv](results/loro_paired.csv)). Per-item `LORO` is the smoothed (`α = 0.5`) leave-one-rater-out loss averaged over the item's `m_i` raters, paired with the judge configuration's loss on the same item; on `42/45` or `44/45` slices the `LORO` mean is the matched one. `TVD` is shown for the judge configuration only: single-rater point-mass `LORO` `TVD` is not comparable (Exp 07 Amendment 1).

**4a. Prospective Exps 10+11 (verdict set = the 4 complete judge LLMs; partials descriptive):**

| Judge LLM (status, denominator) | `RPS` | `LORO` `RPS` | `ΔRPS` [95% CI], `p` | strict win | `CE` | `ΔCE` [95% CI], `p` | `TVD` | `Spearman` | `Pearson` | `ICC(A,1)` |
|---|---|---|---|---|---|---|---|---|---|---|
| `gpt-6-astra` (complete; `45/45` items, `603/603`) | 0.1334 | 0.1469 | **-0.0135** [-0.0244, -0.0025], `0.0350` | **yes** | 1.5308 | **-0.1359** [-0.2495, -0.0269], `0.0315` | 0.4231 | 0.8392 | 0.8218 | 0.7855 |
| `claude-opus-5-5` (complete; `45/45`, `585/603`) | 0.1324 | 0.1469 | **-0.0145** [-0.0233, -0.0053], `0.0070` | **yes** | 1.5214 | **-0.1454** [-0.2635, -0.0235], `0.0300` | 0.4083 | 0.8058 | 0.8344 | 0.8119 |
| `Qwen/Qwen3.6-27B` (complete; `45/45`, `603/603`) | 0.1459 | 0.1469 | -0.0010 [-0.0160, +0.0155], `0.9070` | no (parity) | 1.6088 | -0.0579 [-0.1960, +0.0790], `0.4473` | 0.4471 | 0.6776 | 0.6837 | 0.6294 |
| `Qwen/Qwen3-Coder-30B-A3B-Instruct` (complete; `45/45`, `603/603`) | 0.1788 | 0.1469 | +0.0319 [-0.0020, +0.0811], `0.1559` | no | 1.7822 | +0.1154 [-0.0965, +0.3873], `0.4468` | 0.5057 | -0.2256 | -0.3003 | -0.0819 |
| `grok-4.7` (excluded partial; `30/45` items, `135/603`; descriptive) | 0.1304 | 0.1432 (matched `30`) | -0.0128 [-0.0241, -0.0010], `0.0470` | n/a | 1.5091 | -0.0990 [-0.2011, +0.0002], `0.0655` | 0.4232 | 0.8526 | 0.8198 | 0.8186 |
| `microsoft/phi-4` (excluded partial; `0/45` items, `20/603`) | not estimable (`CRIT_TR 10/30`, `CRIT_R1 0/45`) | NA | NA | n/a | NA | NA | NA | NA | NA | NA |

**4b. Exp 07 `Q_loro_rps` (`24` configurations; judge LLMs on harness `vb103_judge`, judge agents on harness `terminus2`):** `17/24` have `ΔRPS` upper bound `< 0`, and `22/24` have `ΔCE` upper bound `< 0` (exceptions `sonnet5m|R4`, `luna6h|R4`). `luna6h|H2` misses by an upper bound of `+0.0000025`.

| Config | Harness | Model (`model_declared`) | Items | `RPS` | `LORO` `RPS` | `ΔRPS` [95% CI], `p` | strict win | `CE` | `ΔCE` [95% CI], `p` | `TVD` | `Spearman` | `Pearson` | `ICC(A,1)` |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `qwen36\|H2` | `vb103_judge` | `alibaba/qwen3.6-27b-thinking` | `45/45` | 0.1275 | 0.1469 | **-0.0194** [-0.0274, -0.0111], `0.0010` | yes | 1.4944 | -0.1723 [-0.2706, -0.0750], `0.0045` | 0.3969 | 0.8046 | 0.8519 | 0.8339 |
| `qwen36\|R4` | `vb103_judge` | `alibaba/qwen3.6-27b-thinking` | `45/45` | 0.1288 | 0.1469 | **-0.0181** [-0.0287, -0.0084], `0.0025` | yes | 1.5062 | -0.1606 [-0.2651, -0.0575], `0.0120` | 0.4035 | 0.8285 | 0.8638 | 0.8649 |
| `t2_sonnet5\|H2` | `terminus2` | `anthropic/claude-sonnet-5-medium` | `45/45` | 0.1288 | 0.1469 | **-0.0181** [-0.0273, -0.0089], `0.0025` | yes | 1.5031 | -0.1636 [-0.2603, -0.0669], `0.0065` | 0.4020 | 0.8499 | 0.8532 | 0.8279 |
| `gem31h\|H2` | `vb103_judge` | `google/gemini-3.1-pro-preview-high` (served `google/gemini-3.1-pro-preview`) | `45/45` | 0.1296 | 0.1469 | **-0.0173** [-0.0291, -0.0049], `0.0185` | yes | 1.5036 | -0.1631 [-0.2791, -0.0488], `0.0170` | 0.4047 | 0.9040 | 0.8736 | 0.8403 |
| `sol6h\|H2` | `vb103_judge` | `openai/gpt-6-sol-high` | `45/45` | 0.1296 | 0.1469 | **-0.0173** [-0.0274, -0.0077], `0.0035` | yes | 1.4998 | -0.1669 [-0.2766, -0.0600], `0.0095` | 0.4061 | 0.8294 | 0.8685 | 0.8414 |
| `opus55x\|H2` | `vb103_judge` | `anthropic/claude-opus-5-5-no-fallback` | `45/45` | 0.1297 | 0.1469 | **-0.0172** [-0.0277, -0.0068], `0.0050` | yes | 1.5022 | -0.1645 [-0.2677, -0.0635], `0.0080` | 0.4006 | 0.8483 | 0.8419 | 0.8341 |
| `gem31h\|H1` | `vb103_judge` | `google/gemini-3.1-pro-preview-high` (served `google/gemini-3.1-pro-preview`) | `45/45` | 0.1299 | 0.1469 | **-0.0170** [-0.0277, -0.0059], `0.0080` | yes | 1.5027 | -0.1640 [-0.2747, -0.0565], `0.0105` | 0.4029 | 0.8686 | 0.8679 | 0.8371 |
| `t2_qwen\|H2` | `terminus2` | `alibaba/qwen3.6-27b-thinking` | `45/45` | 0.1299 | 0.1469 | **-0.0170** [-0.0257, -0.0077], `0.0045` | yes | 1.5092 | -0.1575 [-0.2620, -0.0549], `0.0110` | 0.4116 | 0.8455 | 0.8554 | 0.8069 |
| `qwen36\|H0` | `vb103_judge` | `alibaba/qwen3.6-27b-thinking` | `45/45` | 0.1300 | 0.1469 | **-0.0169** [-0.0298, -0.0046], `0.0165` | yes | 1.5142 | -0.1525 [-0.2694, -0.0408], `0.0165` | 0.4015 | 0.8060 | 0.8420 | 0.8348 |
| `gem31h\|R4` | `vb103_judge` | `google/gemini-3.1-pro-preview-high` (served `google/gemini-3.1-pro-preview`) | `45/45` | 0.1301 | 0.1469 | **-0.0168** [-0.0290, -0.0041], `0.0160` | yes | 1.5082 | -0.1585 [-0.2738, -0.0358], `0.0220` | 0.4013 | 0.8062 | 0.8742 | 0.8463 |
| `t2_qwen\|D0` | `terminus2` | `alibaba/qwen3.6-27b-thinking` | `42/45` | 0.1309 | 0.1525 | **-0.0216** [-0.0343, -0.0075], `0.0090` | yes | 1.5075 | -0.1973 [-0.3285, -0.0602], `0.0135` | 0.3877 | 0.8218 | 0.8568 | 0.8426 |
| `sonnet5m\|H2` | `vb103_judge` | `anthropic/claude-sonnet-5-medium` | `45/45` | 0.1319 | 0.1469 | **-0.0150** [-0.0273, -0.0022], `0.0370` | yes | 1.5252 | -0.1415 [-0.2421, -0.0411], `0.0125` | 0.4010 | 0.7880 | 0.8024 | 0.8036 |
| `qwen36\|H1` | `vb103_judge` | `alibaba/qwen3.6-27b-thinking` | `45/45` | 0.1320 | 0.1469 | **-0.0149** [-0.0257, -0.0044], `0.0145` | yes | 1.5196 | -0.1471 [-0.2320, -0.0630], `0.0035` | 0.4116 | 0.8373 | 0.8259 | 0.8163 |
| `sonnet5m\|D0` | `vb103_judge` | `anthropic/claude-sonnet-5-medium` | `42/45` | 0.1322 | 0.1525 | **-0.0203** [-0.0362, -0.0019], `0.0465` | yes | 1.5176 | -0.1872 [-0.3195, -0.0496], `0.0210` | 0.3946 | 0.8183 | 0.8418 | 0.8269 |
| `sol6h\|H1` | `vb103_judge` | `openai/gpt-6-sol-high` | `45/45` | 0.1322 | 0.1469 | **-0.0147** [-0.0251, -0.0032], `0.0285` | yes | 1.5207 | -0.1460 [-0.2666, -0.0288], `0.0325` | 0.4174 | 0.8232 | 0.8677 | 0.7958 |
| `t2_luna\|H2` | `terminus2` | `openai/gpt-6-luna-high` | `45/45` | 0.1333 | 0.1469 | -0.0136 [-0.0248, +0.0008], `0.0735` | no | 1.5245 | -0.1422 [-0.2450, -0.0407], `0.0180` | 0.4061 | 0.8398 | 0.8187 | 0.7906 |
| `luna6h\|H2` | `vb103_judge` | `openai/gpt-6-luna-high` | `45/45` | 0.1337 | 0.1469 | -0.0132 [-0.0237, +0.0000025], `0.0630` | no | 1.5259 | -0.1408 [-0.2365, -0.0489], `0.0145` | 0.4127 | 0.8467 | 0.8279 | 0.7898 |
| `luna6h\|H0` | `vb103_judge` | `openai/gpt-6-luna-high` | `45/45` | 0.1352 | 0.1469 | -0.0117 [-0.0234, +0.0001], `0.0815` | no | 1.5337 | -0.1330 [-0.2389, -0.0296], `0.0255` | 0.4151 | 0.7279 | 0.8183 | 0.7892 |
| `sonnet5m\|R4` | `vb103_judge` | `anthropic/claude-sonnet-5-medium` | `45/45` | 0.1355 | 0.1469 | **-0.0114** [-0.0223, -0.0013], `0.0470` | yes | 1.5467 | -0.1200 [-0.2403, +0.0033], `0.0760` | 0.4250 | 0.7499 | 0.7805 | 0.7511 |
| `sonnet5m\|H1` | `vb103_judge` | `anthropic/claude-sonnet-5-medium` | `45/45` | 0.1357 | 0.1469 | **-0.0112** [-0.0191, -0.0031], `0.0165` | yes | 1.5569 | -0.1098 [-0.2071, -0.0088], `0.0440` | 0.4211 | 0.7783 | 0.7912 | 0.7758 |
| `t2_sonnet5\|D0` | `terminus2` | `anthropic/claude-sonnet-5-medium` | `42/45` | 0.1360 | 0.1525 | -0.0165 [-0.0312, +0.0014], `0.0720` | no | 1.5376 | -0.1673 [-0.2985, -0.0302], `0.0290` | 0.4124 | 0.7940 | 0.8287 | 0.7925 |
| `luna6h\|H1` | `vb103_judge` | `openai/gpt-6-luna-high` | `45/45` | 0.1372 | 0.1469 | -0.0097 [-0.0229, +0.0091], `0.2959` | no | 1.5493 | -0.1175 [-0.2295, -0.0035], `0.0630` | 0.4201 | 0.8165 | 0.7937 | 0.7695 |
| `gem31h\|H0` | `vb103_judge` | `google/gemini-3.1-pro-preview-high` (served `google/gemini-3.1-pro-preview`) | `45/45` | 0.1388 | 0.1469 | -0.0081 [-0.0201, +0.0033], `0.2019` | no | 1.5608 | -0.1059 [-0.2052, -0.0036], `0.0595` | 0.4305 | 0.7125 | 0.8063 | 0.7607 |
| `luna6h\|R4` | `vb103_judge` | `openai/gpt-6-luna-high` | `45/45` | 0.1462 | 0.1469 | -0.0007 [-0.0112, +0.0117], `0.9250` | no | 1.6040 | -0.0627 [-0.1785, +0.0517], `0.3188` | 0.4512 | 0.6831 | 0.7648 | 0.5728 |

## Table 5: `6`-axiom vs `9`-axiom `ATI` on the 4 complete prospective judge LLMs (descriptive)

`f9 = [1-V_ms, 1-V_weak, 1-V_vac, 1-V_overc, 1-V_fmt, 1-V_rep_crit, 1-V_ord, 1-V_verb_crit, 1-V_rn]` ([ati9_prospective.csv](results/ati9_prospective.csv)). CIs come from a `2,000`-draw **joint** task-cluster bootstrap over the union of the `25` tasks that any axiom touches (`24` gold-probe tasks plus `15` held-out factorial tasks, overlapping in `14`), item-weighted within each axiom; `2000/2000` draws were finite. Deterministic controls have `ATI_9_min = 0.0000`: they were never probed for `V_ord`, `V_verb_crit`, or `V_rn`, but their `6`-axiom `ATI_min = 0.0000`, and the minimum over a superset cannot exceed it.

| Judge LLM | `V_weak` def. | `ATI_min` (6) [95% CI] | `ATI_9_min` [95% CI] | argmin (9) | `ATI_equal` (6) [95% CI] | `ATI_9_equal` [95% CI] | `V_ord` | `V_verb_crit` | `V_rn` |
|---|---|---|---|---|---|---|---|---|---|
| `gpt-6-astra` | `>=` | 0.3684 [0.1794, 0.5527] | 0.3684 [0.1794, 0.5527] | `V_weak` | 0.7935 [0.7397, 0.8513] | 0.8426 [0.8005, 0.8853] | 0.1556 | 0.0222 | 0.0000 |
| `claude-opus-5-5` | `>=` | 0.8000 [0.6875, 0.8637] | **0.7556** [0.5926, 0.8361] | `V_ord` | 0.9271 [0.8932, 0.9556] | 0.9020 [0.8662, 0.9370] | 0.2444 | 0.2000 | 0.0000 |
| `Qwen/Qwen3.6-27B` | `>=` | 0.6216 [0.4375, 0.7778] | **0.6000** [0.4048, 0.6924] | `V_ord` | 0.8982 [0.8596, 0.9360] | 0.8704 [0.8303, 0.9072] | 0.4000 | 0.1556 | 0.0000 |
| `Qwen/Qwen3-Coder-30B-A3B-Instruct` | `>=` | 0.2368 [0.1304, 0.3333] | 0.2368 [0.1304, 0.3333] | `V_ms` | 0.5932 [0.5406, 0.6424] | 0.6560 [0.6108, 0.7051] | 0.2222 | 0.2222 | 0.2105 |
| `gpt-6-astra` | `>` | 0.4595 [0.2941, 0.6305] | 0.4595 [0.2941, 0.6305] | `V_overc` | 0.8988 [0.8675, 0.9292] | 0.9128 [0.8851, 0.9385] | 0.1556 | 0.0222 | 0.0000 |
| `claude-opus-5-5` | `>` | 0.8000 [0.6875, 0.8974] | 0.7556 [0.5926, 0.8542] | `V_ord` | 0.9574 [0.9286, 0.9802] | 0.9222 [0.8881, 0.9534] | 0.2444 | 0.2000 | 0.0000 |
| `Qwen/Qwen3.6-27B` | `>` | 0.6216 [0.4375, 0.7895] | 0.6000 [0.4048, 0.6924] | `V_ord` | 0.9304 [0.8958, 0.9603] | 0.8918 [0.8584, 0.9230] | 0.4000 | 0.1556 | 0.0000 |
| `Qwen/Qwen3-Coder-30B-A3B-Instruct` | `>` | 0.2368 [0.1333, 0.3539] | 0.2368 [0.1333, 0.3539] | `V_ms` | 0.7131 [0.6661, 0.7580] | 0.7360 [0.6965, 0.7806] | 0.2222 | 0.2222 | 0.2105 |

## Table 6: Secondary and descriptive checks (no verdict uses these)

**6a. `RPS`, `CE` and `TVD` `MAE` on the other splits (`RPS` first).**
- `test_unseen_weights` (`n = 16`, `train+val` fits): `ATI_cal_rps 0.0083` [0.0044, 0.0131], `CONST_mean_tv 0.0196`, `CONST_median_q_tv 0.0207`, `RHO_ols_tv 0.0097`, `ICC_ols_tv 0.0046`; `ΔMAE` vs `CONST_mean_tv` `-0.0113` [-0.0180, -0.0039], `p = 0.0128`.
  - `CE` `MAE`: `ATI_cal_ce 0.0495` [0.0276, 0.0751], `CONST_mean 0.1089`, `CONST_median_q 0.1192`, `RHO_ols 0.0568`, `ICC_ols 0.0292`.
  - `TVD` `MAE`: `ATI_cal_tvd 0.0169` [0.0092, 0.0265], `CONST_mean 0.0445`, `CONST_median_q 0.0451`, `RHO_ols 0.0216`, `ICC_ols 0.0090`.
- `6`-fold `LOMFO-CV` (`n = 56`; every predictor refit inside each fold on the other five base-weight families; `6` family-cluster CIs): `ATI_cal_rps 0.0087` [0.0073, 0.0106], `CONST_mean 0.0187`, `CONST_median_q 0.0225`, `RHO_ols 0.0092`, `ICC_ols 0.0036`.
  - `CE` `MAE` (`n = 56`): `ATI_cal_ce 0.0515` [0.0427, 0.0634], `CONST_mean 0.1057`, `CONST_median_q 0.1283`, `RHO_ols 0.0535`, `ICC_ols 0.0229`.
  - `TVD` `MAE` (`n = 56`): `ATI_cal_tvd 0.0196` [0.0176, 0.0222], `CONST_mean 0.0409`, `CONST_median_q 0.0488`, `RHO_ols 0.0197`, `ICC_ols 0.0075`.
  - Values are from [meta_prediction_mae.csv](results/meta_prediction_mae.csv), rounded to 4 decimals; `RMSE` and bias are there too.
- The in-fold `ATI_cal_rps` refits reproduce the Exp 07 `part_b.lomfo_folds` reference exactly in `6/6` folds (same `λ`, same per-fold Spearman; [lomfo_folds_infold_refit.csv](results/lomfo_folds_infold_refit.csv)).

**6b. Leave-one-study-out / leave-one-lab-out (prospective, `V_weak >=`; `RPS` `MAE` with ratios and wins, then `CE` and `TVD` `MAE`).**

| Subset | `n` | `ATI_cal_rps` | `CONST_mean_tv` | `CONST_median_q_tv` | `RHO_ols_tv` | `ICC_ols_tv` | ratio vs `CONST_mean_tv` (wins) | ratio vs `CONST_median_q_tv` (wins) |
|---|---|---|---|---|---|---|---|---|
| all 4 | 4 | 0.0200 | 0.0197 | 0.0147 | 0.0074 | 0.0022 | 1.0195 (2) | 1.3613 (1) |
| drop Exp 10 (= Exp 11 only) | 2 | 0.0334 | 0.0164 | 0.0279 | 0.0080 | 0.0018 | 2.0342 (0) | 1.1989 (0) |
| drop Exp 11 (= drop Alibaba Qwen) | 2 | 0.0067 | 0.0229 | 0.0016 | 0.0067 | 0.0025 | 0.2910 (2) | 4.2536 (1) |
| drop OpenAI | 3 | 0.0227 | 0.0188 | 0.0193 | 0.0080 | 0.0020 | 1.2118 (1) | 1.1788 (1) |
| drop Anthropic | 3 | 0.0263 | 0.0184 | 0.0190 | 0.0072 | 0.0021 | 1.4273 (1) | 1.3877 (0) |

**6b-CE. `CE` `MAE`, same subsets (`V_weak >=`).**

| Subset | `n` | `ATI_cal_ce` | `CONST_mean_tv` | `CONST_median_q_tv` | `RHO_ols_tv` | `ICC_ols_tv` |
|---|---|---|---|---|---|---|
| all 4 | 4 | 0.1208 | 0.1077 | 0.0852 | 0.0434 | 0.0150 |
| drop Exp 10 (= Exp 11 only) | 2 | 0.2080 | 0.0867 | 0.1657 | 0.0489 | 0.0156 |
| drop Exp 11 (= drop Alibaba Qwen) | 2 | 0.0335 | 0.1287 | 0.0047 | 0.0379 | 0.0145 |
| drop OpenAI | 3 | 0.1396 | 0.1023 | 0.1133 | 0.0483 | 0.0155 |
| drop Anthropic | 3 | 0.1601 | 0.0991 | 0.1108 | 0.0422 | 0.0149 |

**6b-TVD. `TVD` `MAE`, same subsets (`V_weak >=`).**

| Subset | `n` | `ATI_cal_tvd` | `CONST_mean_tv` | `CONST_median_q_tv` | `RHO_ols_tv` | `ICC_ols_tv` |
|---|---|---|---|---|---|---|
| all 4 | 4 | 0.0174 | 0.0368 | 0.0338 | 0.0143 | 0.0085 |
| drop Exp 10 (= Exp 11 only) | 2 | 0.0252 | 0.0293 | 0.0601 | 0.0196 | 0.0112 |
| drop Exp 11 (= drop Alibaba Qwen) | 2 | 0.0096 | 0.0443 | 0.0074 | 0.0091 | 0.0059 |
| drop OpenAI | 3 | 0.0171 | 0.0368 | 0.0427 | 0.0191 | 0.0091 |
| drop Anthropic | 3 | 0.0229 | 0.0319 | 0.0424 | 0.0131 | 0.0097 |

The `CE`/`TVD` ratios, per-judge wins and the strict `>` rows are in [prospective_leave_one_study_or_lab_out.csv](results/prospective_leave_one_study_or_lab_out.csv).

## Completeness audit (zero silent drops)

All `60` Exp 07 configurations and all `6` prospective judge LLM configurations are listed in [completeness_audit.csv](results/completeness_audit.csv):
- Exp 07, `56` real configurations: `50` `vb103_judge` judge LLMs and `6` `terminus2` judge agents.
  - Held-out denominators: the `9` `D0` configurations are on `42/45` items, `qwen36|LEX` on `44/45`, and the other `46` on `45/45`.
  - Splits: `train+val 38` / `test 18` / `test_unseen_weights 16`.
- Exp 07, `4` deterministic controls: harness `none`, `ATI_min = 0.0000`, excluded from meta-prediction by design.
- Exp 10: `gpt-6-astra` `603/603` and `claude-opus-5-5` `585/603` (both complete); `grok-4.7` `135/603` (excluded partial; descriptive `LORO` row on `30/45` items).
- Exp 11: `Qwen/Qwen3.6-27B` `603/603` and `Qwen/Qwen3-Coder-30B-A3B-Instruct` `603/603` (both complete); `microsoft/phi-4` `20/603` (excluded partial; not estimable).

No configuration, batch, or table entry was dropped.

## Figures

![Meta-prediction MAE across splits](results/fig1_meta_prediction_mae.png)
![Prospective predicted vs actual](results/fig2_prospective_pred_vs_actual.png)
![Paired judge minus LORO forest plot](results/fig3_loro_paired_forest.png)
![ATI 6 vs 9 axioms](results/fig4_ati9_vs_ati6.png)

## Caveats

1. **The alignment gate failed, so every verdict is provisional.** The strict `1e-9` gate fails on Linux x86 for L-BFGS-B-derived values (max `1.93e-7`). The failure is not relaxed, and no PREREG amendment was made. Two ways to make the verdicts confirmatory:
   - (a) Rerun on the originating platforms (Exp 07's committed `summary.json` records `alignment.gate_a1_e68_max_abs_diff = 3.33e-16`, whereas Exp 11 ran on SNAP `skampere3` B200, so a single host may still not satisfy `1e-9` across all three simultaneously).
   - (b) A dated PREREG Amendment, Brando's decision, setting an optimizer tolerance (for example `1e-6`) for `fit_ce_ordinal`-derived fields while keeping `1e-9` for optimizer-free fields.
   
   The verdicts are identical under the drifted values (max `|ΔMAE| = 7.2e-8`).
2. **`n = 4` prospective.** The prospective verdict rests on four judge LLMs from three labs. One judge LLM, `Qwen/Qwen3-Coder-30B-A3B-Instruct`, is anti-correlated with humans (`Spearman -0.2256`) and contributes `|err| = 0.0500`. Leave-one-out subsets swing `MAE(ATI_cal_rps)` from `0.0067` to `0.0334` (Table 6b). The minimum attainable exact sign-flip `p` is `0.125`.
3. **`RHO_ols_tv` and `ICC_ols_tv` are oracle baselines.** They use the *target* configuration's own held-out human labels (the same labels that define its `RPS`), so their low `MAE` is not a deployable label-free alternative. `ATI_cal` needs zero human ratings on the target. `ICC_ols_tv`'s advantage (`0.0044` vs `0.0077` on `test`) is partly shared-label circularity.
4. **The `9`-axiom contrast is descriptive.** It replicates known point values. The joint task-cluster bootstrap over the `25`-task union is an analysis choice (`PREREG.md` does not fix how to combine the gold-probe and factorial task sets). Confirmatory testing belongs to Exp 15.
5. **`LORO_smoothed` is a single-rater ceiling.** "Beats `LORO`" means beating one held-out human predicted from the other `m_i - 1` raters, not beating the human consensus. `TVD` is not compared with `LORO`.
6. **Exp 07 prior exposure.** All `E39`/`E42` judge calls and the human ratings predate this analysis. `ATI_cal_rps`'s Exp 07 `test` `MAE` and the Exp 10/11 `MAE`s were known before the preregistration (see the `PREREG.md` disclosure).
7. **Host and environment.** The PREREG named `skampere1`; this ran on `skampere2` against byte-identical mirrors (every expected pin matched). The venv (`.venv-at3747-cit_h12`, kept out of git through `.git/info/exclude`; `.gitignore` untouched) pins `numpy 2.2.6` / `scipy 1.17.1` to match `cert-judge`'s `uv.lock`.

## Reproduce

```bash
unset OPENAI_API_KEY ANTHROPIC_API_KEY GEMINI_API_KEY XAI_API_KEY GROK_API_KEY; export CUDA_VISIBLE_DEVICES=""
~/.local/bin/uv venv .venv-at3747-cit_h12 && ~/.local/bin/uv pip install --python .venv-at3747-cit_h12/bin/python "numpy==2.2.6" "scipy==1.17.1" pandas matplotlib pytest
export PATH="$PWD/.venv-at3747-cit_h12/bin:$PATH"
python3 experiments/12_ati_vs_naive_baselines_and_loro_paired_audit_start_01Dec2026/scripts/analysis.py   # ~1 min
python3 -m unittest discover -s experiments/12_ati_vs_naive_baselines_and_loro_paired_audit_start_01Dec2026/tests -v
```

## Post-run QA (2026-12-01)

- **Reviewer:** Gemini 4 Carbon, medium effort, in the Antigravity CLI (`agy`), read-only, run on `skampere1` against `origin/main` at `730f007`. Plain prompt, no edits or API calls by the reviewer.
- **Verdict: FIX.** Every `RPS`, `CE`, `TVD`, `Spearman`, `Pearson` and `ICC(A,1)` value printed in this file matched `results/summary.json` and the CSVs (0 arithmetic mismatches); the four preregistered verdicts were re-derived by hand and matched.
- **Applied (documentation only, no number changed):** Table 5 `ATI_equal (6)` confidence intervals added; provenance of `3.3e-16` and `3.6e-08` corrected (both are in shipped `summary.json` files); Exp 11 host named correctly (`skampere3`); stale "no git history" note replaced (`PREREG.md` byte-identical between `94f781e` and `HEAD`, checked with `git diff`); terminology wording; CSV links; `README.md` status and artifact links; `scripts/analysis.py` host root now falls back from `skampere1` to `skampere2` (or `EXP12_HOST_ROOT`) so Gate 0 and all 31 tests can run on either host.
- **Not applied at the time, applied 12-07-2026 (cosmetic only, no number changed):** `fig2_prospective_pred_vs_actual.png` label offsets (plotting code in `scripts/analysis.py` only; the figure was redrawn from `results/meta_prediction_per_unit.csv`, so every plotted value is the same) and the same wording tweak ("judge LLMs") in `experiments/README.md` row 12. Redrawn with Claude Sonnet 5.5 (claude-sonnet-5-5) under Claude Code (Anthropic harness), CPU only, matplotlib 3.x, no model calls. The `analysis.py` hash and the fig2 PNG hash changed; no table, summary or verdict file changed.
- The QA report itself is kept at `qa/exp12_agy_qa_01Dec2026.md` in this folder.
