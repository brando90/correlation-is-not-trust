# Results 24 (2026-12-23): Non-Lean DICES-350 Selection, Power/MDE & Cross-Domain CPU Stress Tests

**Status:** COMPLETE (finished 2026-12-23 00:46 CST)
**Last updated:** 2026-12-23 01:02 CST
**Preregistration:** [PREREG.md](PREREG.md) (`1716eaa`) · **Tests:** [`tests/test_exp24.py`](tests/test_exp24.py) (`2/2` PASS)
**Retrospective disclosure:** Re-analyzes already-committed outputs from Exps 10, 13, 14, 18, 19, and 20 (`SEED = 20261223`, `B = 2000`, `R = 200`, `$0.00` spend, CPU only). Private Lean `items.jsonl` and public `dices_350.csv` / RewardBench parquet were read in place on `skampere1` and never written to the repository. Proper scoring rules (`RPS`, `CE`) and distribution distance (`TVD`, not a proper scoring rule) are reported before `Spearman`/`Pearson`.

## Phase & Verdict Summary

| Sub-study | Scope | Status | Verdict | Headline Result |
|---|---|---|---|---|
| **24A (Selection)** | DICES-350 strictly conversation-disjoint selection (`R = 200`, 50/50 axiom split) | DONE | Descriptive tradeoff | `HUMAN+PROP` cuts held-out mean 4-axiom rate `0.1216 -> 0.0835` (split range `[0.0499, 0.1751]`) at `+0.0005` RPS cost by shifting 92.5% of picks to `gpt-6-astra`, while raising excess order flips (`V_ord - V_rep`: `-0.0026 -> +0.0941`). |
| **24A (Decoding TOST)** | Same-weights `Qwen3.6-27B` greedy (`temp=0.0`) vs stochastic (`temp=0.6`) | DONE | **`H24A-decoding-tost` FALSIFIED** | Human `ΔRPS = -0.00047` (90% CI `[-0.00112, +0.00014]`) passes TOST ±0.005 & ±0.01 (`ΔCE = -0.00111`, `ΔTVD = -0.00201`, `ΔSpearman = +0.1076`), while `ΔV_ord = -0.070 [-0.160, +0.020]` has 95% CI covering `0` on `n = 100`. |
| **24B (Power/MDE)** | DICES-350 (`n_ho=200`) power curve + complete Exp 20E all-3-pairs resolution | DONE | Complete resolution | On DICES-350 (`200` convs × `123` raters), human `ΔRPS = +0.00318` has `31.1%` power (`~731` convs for 80%) vs `~184` for `Δ(V_ord - V_rep)`. All 3 Lean Exp 20E top-2 `POOLED_H1` pairs require `~1,897–2,402` human tasks (prereg `~1,897`; distinct-model `~2,064` vs `n=8` Lean; executed `~2,402`). |
| **24C (math-prm)** | RewardBench `math-prm` (`n=447`) 7-judge strict-inversion anatomy & majority vote | DONE | **`H24C-ensemble-nonzero` SUPPORTED** | Even a **7-judge majority vote** strictly inverts **`37/447 = 8.28% [5.82%, 10.96%]`** of `math-prm` pairs (6-primary majority `20/447 = 4.47% [2.68%, 6.49%]`). `124/447` (`27.7%`) inverted by `>=1` judge, `25/447` by `>=4`, `3/447` by `7/7`; Fleiss' $\kappa = 0.3407$, mean Jaccard `0.2416`. |

## 24A — DICES-350 Strictly Disjoint Selection (`R = 200`)

Intervals below are **2.5–97.5% repeated-split ranges** across `R = 200` disjoint 50/50 axiom conversation splits (not population CIs).

| Selector | Held-Out `V_mean4` [95% split range] | `V_ord` | `V_ord - V_rep` | Held-Out `RPS` | Modal Pick (Share) |
|---|---:|---:|---:|---:|---|
| `RPS` / `CE` / `TVD` / `CORR` | `0.1216 [0.0799, 0.1751]` | `0.1081` | `-0.0026` | `0.2191` | `claude-opus-5-5` (100%) |
| `PROP_disjoint` | `0.0934 [0.0650, 0.1308]` | `0.1446` | `+0.1238` | `0.2236` | `gpt-6-astra` (58.5%) |
| `HUMAN+PROP` | **`0.0835 [0.0499, 0.1751]`** | `0.1147` | `+0.0941` | `0.2196` | `gpt-6-astra` (92.5%) |
| `RAND` | `0.1092 [0.0500, 0.2101]` | `0.1463` | `+0.0841` | `0.2255` | uniform (~20% each) |

- Figure: `results/fig1_24a_dices_selection_and_decoding.png`.

## 24B — DICES-350 Power/MDE & Complete Exp 20E All-3-Pairs Resolution

| Domain & Pair | `c1` RPS | `c2` RPS | Full `ΔRPS` | Plug-In `n` (80% Power) | Axiom / Lean Contrast | Axiom / Lean Power |
|---|---:|---:|---:|---:|---:|---:|
| **DICES-350:** `opus55` vs `astra` | `0.2177` | `0.2209` | `+0.00318` | `~731` convs (`31.1%` @ `n=200`) | `Δ(V_ord - V_rep) = +0.100` | `54.3%` @ `n=100` (`~184` for 80%) |
| **Lean (Prereg top-2):** `e10_opus` vs `e14_opus_h1` | `0.13241` | `0.13357` | `+0.00117` | `~1,897` tasks | `ΔD1_weak = +0.0439` | `9.7%` @ `n=10` (same model) |
| **Lean (Distinct models):** `e10_opus` vs `e10_astra` | `0.13241` | `0.13339` | `+0.00098` | `~2,064` tasks | `ΔD1_weak = +0.2851` | **`81.7%` @ `n=8`**, **`90.7%` @ `n=10`** |
| **Lean (Executed top-2):** `e10_opus` vs `e14_astra_h1` | `0.13241` | `0.13335` | `+0.00094` | `~2,402` tasks | `ΔD1_weak = +0.2851` | **`82.6%` @ `n=8`**, **`90.9%` @ `n=10`** |

- Figure: `results/fig2_24b_power_dices_and_exp20e.png`.

## 24C — RewardBench `math-prm` 7-Judge Strict-Inversion Anatomy (`n = 447` pairs)

- Overlap histogram (`0..7` judges strictly inverting a pair): `[323, 58, 28, 13, 13, 2, 7, 3]` (`124/447` by `>=1`; `66` by `>=2`; `25` by `>=4`; `3` by `7/7`).
- Cross-judge agreement: Fleiss' $\kappa = 0.3407$ (all 7), `0.3335` (6 primary); mean pairwise Jaccard `0.2416` (`0.1579–0.3765`).
- Majority-vote ensembles: 7-judge majority `37/447 = 0.0828 [0.0582, 0.1096]` (`2-order RT loss = 0.1678 [0.1398, 0.1969]`, `flip = 0.1700`); 6-primary majority `20/447 = 0.0447 [0.0268, 0.0649]`.
- Length-bias check (`412/447` pairs have `len(rejected) > len(chosen)`): positive logit slope on `log((len_rej+1)/(len_chosen+1))` for all 7 judges (`+0.052` to `+0.486`; 7-judge majority `+0.272 [-0.176, +0.720]`; `Qwen3-14B` `+0.360 [+0.010, +0.710]`).
- Figure: `results/fig3_24c_math_prm_anatomy.png`.

**TLDR-end:** [correlation-is-not-trust: Exp 24 complete] Completed all three non-Lean / cross-domain CPU stress tests (24A–24C, `pytest` 2/2 PASS): DICES-350 human RPS has 31.1% power at `n=200`, all 3 Exp 20E Lean pairs need `~1,897–2,402` human tasks, and a 7-judge majority vote still strictly inverts `8.28% [5.82%, 10.96%]` of RewardBench `math-prm` pairs.
