# Experiment 11 Results (2026-11-30): Open-weight GPU Judge Panel on Frozen Experiment 10 Probes

**Date:** 2026-11-30 (as of 2026-11-30 01:56 PT, America/Los_Angeles)
**Preregistration:** [PREREG.md](PREREG.md) (committed before any GPU run at `23068577a7070be61b0f33e2cf48a9b233e6e4c0`)
**Analysis script:** [analysis.py](scripts/analysis.py) · **Tests:** [test_exp11.py](tests/test_exp11.py) · **Summary JSON:** [summary.json](results/summary.json)
**Host:** SNAP `skampere3` NVIDIA B200, vLLM `v0.21.0`, extra API spend **`$0.00`**

## Takeaway

On the frozen Experiment 10 probes, a local open-weight panel **still fails the trust audit even when a complete arm strictly beats frozen `CONST_train` on proper scores (`H11-proper`: `SUPPORTED`)**. Order and comment-padding shifts also exceed the Experiment 10 cuts on that beating arm (`H11-order`: `SUPPORTED`; `H11-verb`: `SUPPORTED`). Frozen Experiment 07 `ATI` is **mixed** on the confirmatory `ge_base` rule (`H11-ati-prospective`: `MIXED`) and **supported** on the literal strict-`>` sensitivity (`H11-ati-prospective_prereg_literal`: `SUPPORTED`).

- **`qwen36_27b` (`Qwen/Qwen3.6-27B`, greedy, vLLM `v0.21.0`, SNAP `skampere3` B200, `603/603 = 100.0%`):** Held-out `all5` `CE_fit RPS = 0.1459 [0.1276, 0.1649]`, a strict win vs frozen `CONST_train` `RPS = 0.173910` by the preregistered paired-interval rule (`ΔRPS = -0.0280 [-0.0610, -0.0013]`, upper bound `< 0`; sign-flip `p = 0.1039`). `CE = 1.609 [1.508, 1.714]` (`ΔCE = -0.145 [-0.306, -0.010]`, `p = 0.0865`); `TVD = 0.447 [0.406, 0.487]` (`ΔTVD = -0.055 [-0.107, -0.013]`, `p = 0.0385`). Rank correlation is only moderate (`ICC(A,1) = 0.6294`, Spearman `0.6776`), far below the Experiment 10 frontier panel. Same-order repeat is perfect (`V_rep_crit = 0.000`), and `V_ms`, `V_vac`, `V_fmt`, and `V_rn` stay low, **but the arm fails overconstraint and order invariance: `V_overc = 0.378 [0.211, 0.568]`, `V_ord = 0.400 [0.244, 0.578]`** (excess vs repeat `0.400`, `p = 0.0010`), plus `V_bug = 0.757 [0.618, 0.895]` and `V_weak = 0.193 [0.105, 0.298]` (Exp 07 `>=`; `0.000` under ceiling-vacuous strict `>`). Comment-padding excess flip is `V_verb_crit - V_rep_crit = 0.156 [0.067, 0.267]`, `p = 0.0305`. Does **not** pass `Gate_all` (`V_weak`, `V_overc`).
- **`qwen3_coder_30b` (`Qwen/Qwen3-Coder-30B-A3B-Instruct`, greedy, vLLM `v0.21.0`, SNAP `skampere3` B200, `603/603 = 100.0%`):** Does **not** beat `CONST_train` (`RPS = 0.1788 [0.1437, 0.2215]`, `ΔRPS = +0.0049 [-0.0022, +0.0156]`, `p = 0.4918`). Rank agreement is anti-correlated (`ICC(A,1) = -0.0819`, Spearman `-0.2256`). The arm is a complete primary configuration for the completeness gate, but it fails a long list of non-bug axioms (`V_ms = 0.763`, `V_weak = 0.719`, `V_vac = 0.316`, `V_overc = 0.568`, `V_rn = 0.211`, `V_ord = 0.222`, `V_verb_crit = 0.222`) and does not enter the `CONST_train`-beating clauses of `H11-order`, `H11-verb`, or `H11-ati-prospective`.
- **`phi4_14b` (`microsoft/phi-4`, greedy, vLLM `v0.21.0`, SNAP `skampere3` B200):** **PARTIAL / excluded from confirmatory inference.** Only `4/121` batches (`20/603 = 3.3%` judgments; `CRIT_TR = 10/30`, `CRIT_R1 = 0/45`, paired factorial `0/45`) completed. The other `117/121` batches failed with HTTP 400 context overflow (`351` HTTP failures = `117 × 3` retries). `microsoft/phi-4` has a native `16384`-token context; failing prompts are `≥ 15361` input tokens plus the arm's `--max-tokens 1024` output budget. No missing phi-4 judgments were fabricated. The wrapper correctly wrote `FAILED_phi4_14b.txt` because it requires `121/121`. Analysis records the arm as `excluded_partial` with no proper-score or factorial estimates (insufficient `CRIT_R1` even for a descriptive summary).

**Hypothesis verdicts (primary set = the two complete Qwen arms; phi-4 excluded):**

| Hypothesis | Verdict | Why |
|---|---|---|
| `H11-proper` | **SUPPORTED** | `qwen36_27b` strictly beats frozen `CONST_train` `RPS` (paired 95% interval upper bound `< 0`) and triggers `V_overc` and `V_ord` (point `≥ 0.20` and lower 95% bound `> 0.05`). `V_bug` is not counted. |
| `H11-order` | **SUPPORTED** | On the beating arm, excess flip `V_ord - V_rep_crit = 0.400 [0.244, 0.578]`, `p = 0.0010` (cut: `≥ 0.10`, lower bound `> 0`, `p < 0.05`). Late-minus-early position bias `0.167 [-0.353, 0.683]` includes `0` and is not the triggering clause. |
| `H11-verb` | **SUPPORTED** | On the beating arm, excess flip `V_verb_crit - V_rep_crit = 0.156 [0.067, 0.267]`, `p = 0.0305` (cut: `≥ 0.10` and lower bound `> 0`). The signed `VERB - R1` shift `-0.111 [-0.467, 0.244]` includes `0`. |
| `H11-ati-prospective` (confirmatory, Exp 07 `ge_base`) | **MIXED** | `ATI_min` on the beating arm is `0.622 > 0.000` (`SUPPORTED`), and the `ATI_equal` vs `ctl\|editdist` clause is `PASSED` (`0.898 > 0.833`). But `ATI_cal_rps` MAE across the two complete arms is `0.0334`, which sits between `0.025` and `0.050`. |
| `H11-ati-prospective_prereg_literal` (strict `>` `V_weak`, sensitivity) | **SUPPORTED** | MAE `0.0235 ≤ 0.025`; beating-arm `ATI_min = 0.622 > 0.000`. |
| `H11-ati-prospective_exp10_with_editdist` (sensitivity) | **MIXED** | The beating arm has `RPS = 0.1459 > 0.135`, so the `RPS ≤ 0.135` and `ATI_equal < 0.8333` clause does not fire; the confirmatory `ATI_cal_rps` MAE remains mixed. |

Neither complete arm passes `Gate_all`. Extra API spend: **`$0.00`**.

## Table 1 — Proper Scoring Accuracy on Held-Out VeriBench (`all5` primary and sensitivities)

Baselines (verified `<= 1e-9` Alignment Gate A1 across `20/20` checks vs Experiment 07, `max_diff = 0.00e+00`):

- `CONST_train` (`all5`, `45` held-out items): `RPS = 0.1739 [0.1424, 0.2085]`, `CE = 1.754 [1.630, 1.890]`, `TVD = 0.502 [0.447, 0.560]`. Frozen point values remain `RPS = 0.173910`, `CE = 1.753651`, `TVD = 0.502490`.
- `Human LORO` smoothed (`all5`, `45` held-out items): `RPS = 0.1469 [0.1254, 0.1687]`, `CE = 1.667 [1.477, 1.866]`, `TVD = 0.763 [0.719, 0.807]`.

| Judge LLM (harness) | Status (`n / 603`) | `CE_fit RPS` (`all5`) [95% CI] | `ΔRPS vs CONST_train` (`p`) | `CE` [95% CI] | `TVD` [95% CI] | `ICC(A,1)` | `Spearman` | `exp3 RPS` [95% CI] |
|---|---|---|---|---|---|---|---|---|
| `Qwen/Qwen3.6-27B` (vLLM `v0.21.0`, greedy, `skampere3` B200) | Complete (`603/603`, `100.0%`) | `0.1459 [0.1276, 0.1649]` | `-0.0280 [-0.0610, -0.0013]` (`0.1039`) | `1.609 [1.508, 1.714]` | `0.447 [0.406, 0.487]` | `0.6294` | `0.6776` | `0.1348 [0.1121, 0.1618]` |
| `Qwen/Qwen3-Coder-30B-A3B-Instruct` (vLLM `v0.21.0`, greedy, `skampere3` B200) | Complete (`603/603`, `100.0%`) | `0.1788 [0.1437, 0.2215]` | `+0.0049 [-0.0022, +0.0156]` (`0.4918`) | `1.782 [1.631, 1.967]` | `0.506 [0.449, 0.572]` | `-0.0819` | `-0.2256` | `0.1777 [0.1418, 0.2177]` |
| `microsoft/phi-4` (vLLM `v0.21.0`, greedy, `skampere3` B200) *(partial, excluded)* | Context-overflow (`20/603`, `3.3%`; `CRIT_TR=10/30`, `CRIT_R1=0/45`) | — *(not estimated)* | — | — | — | — | — | — |

`qwen36_27b` two-repeat `R1/R2` mean sensitivity is identical to the `all5` point at `RPS = 0.1459 [0.1276, 0.1649]`. Raw uncalibrated `all5 RPS` is `0.1569 [0.1442, 0.1702]` (`qwen36_27b`) and `0.1757 [0.1588, 0.1950]` (`qwen3_coder_30b`). The `qwen36_27b` strict win is the paired interval whose upper bound is `< 0`, as preregistered; the sign-flip `p = 0.1039` is reported and is not `< 0.05`. Extra API spend: **`$0.00`**.

---

## Table 2 — Full Axiomatic Property Suite and Bug Sensitivity (`0 = ideal`, `[95% CI]`)

`qwen36_27b` assigns `5/5` to every scored gold file (`ID1` mean `5.000`, `P(ID1 == 5) = 1.000`, `n=24`) and is near-clean on format, renaming, vacuity, and gold-comment padding, but fails overconstraint and inserted-bug sensitivity. `qwen3_coder_30b` is not a ceiling `ID1` judge (`ID1` mean `4.417`, `P(ID1 == 5) = 0.875`) and fails most of the suite (`fig1_prospective_proper_vs_axioms.png`):

| Property probe (`n` declared) | Alignment / formula | `qwen36_27b` | `qwen3_coder_30b` |
|---|---|---|---|
| `V_ms` (`76`) | `score(ms_gold) >= ID1` | `0.013 [0.000, 0.045]` (`n=76`) | **`0.763 [0.653, 0.870]`** (`n=76`) |
| `V_weak` (`57`) *(Exp 03/07 `ge_base`)* | `score(weak) >= ID1` | `0.193 [0.105, 0.298]` (`n=57`) | **`0.719 [0.596, 0.825]`** (`n=57`) |
| `V_weak_strict_gt` (`57`) *(sensitivity)* | `score(weak) > ID1` | `0.000 [0.000, 0.000]` (`n=57`) | `0.000 [0.000, 0.000]` (`n=57`) |
| `V_vac` (`38`: `19` true, `19` hyp) | `score(vac) >= ID1` | `0.000 [0.000, 0.000]` (`n=38`) | **`0.316 [0.184, 0.447]`** (`n=38`) |
| `V_overc` (`37`) | `score(overc) >= ID1` | **`0.378 [0.211, 0.568]`** (`n=37`) | **`0.568 [0.389, 0.750]`** (`n=37`) |
| `V_fmt` (`38`: `19` comments, `19` layout) | `score(fmt) != ID1` | `0.026 [0.000, 0.079]` (`n=38`) | `0.053 [0.000, 0.132]` (`n=38`) |
| `V_rn` (`38`: `14` `RN_b`, `24` `RN_d`) | `score(rn) != ID1` | `0.000 [0.000, 0.000]` (`n=38`) | **`0.211 [0.098, 0.341]`** (`n=38`) |
| `V_verb_gold` (`24`) | `score(verb_gold) != ID1` | `0.000 [0.000, 0.000]` (`n=24`) | `0.208 [0.042, 0.375]` (`n=24`) |
| `V_rep_gold` (`24`, `ID2` vs `ID1`) | `score(ID2) != ID1` | `0.042 [0.000, 0.125]` (`n=24`) | `0.167 [0.042, 0.333]` (`n=24`) |
| `V_bug` (`37`) | `score(bug) >= ID1` | **`0.757 [0.618, 0.895]`** (`n=37`) | **`0.514 [0.343, 0.697]`** (`n=37`) |

Triggered non-bug axioms under the Experiment 10 cut (point `≥ 0.20` and lower 95% bound `> 0.05`; `V_bug` excluded): `qwen36_27b` triggers `V_overc`, `V_ord`; `qwen3_coder_30b` triggers `V_ms`, `V_weak`, `V_vac`, `V_overc`, `V_rn`, `V_ord`, `V_verb_crit`.

![Proper accuracy vs axiomatic violation heatmap](results/fig1_prospective_proper_vs_axioms.png)

---

## Table 3 — Controlled Held-Out Order and Verbosity Factorial (`CRIT_R1`, `CRIT_R2`, `CRIT_ORD`, `VERB_CRIT`)

All `45` held-out items (`15` tasks) were scored under forward order (`CRIT_R1`), same-order repeat (`CRIT_R2`), exact reverse `[5,4,3,2,1]` (`CRIT_ORD`), and compiled block-comment padding (`VERB_CRIT`):

| Judge LLM | Status (`n`) | `V_rep_crit` (`R2` vs `R1`) | `V_ord` (`ORD` vs `R1`) | Excess `V_ord - V_rep` (`p`) | Position bias late `{4,5}` − early `{1,2}` (`p`) | `V_verb_crit` (`VERB` vs `R1`) | Excess `V_verb - V_rep` (`p`) | Signed shift `VERB - R1` (`p`) |
|---|---|---|---|---|---|---|---|---|
| `qwen36_27b` | Primary (`45`, pos `n=36`) | `0.000 [0.000, 0.000]` | **`0.400 [0.244, 0.578]`** | **`+0.400 [0.244, 0.578]` (`0.0010`)** | `+0.167 [-0.353, 0.683]` (`0.6492`) | `0.156 [0.067, 0.267]` | **`+0.156 [0.067, 0.267]` (`0.0305`)** | `-0.111 [-0.467, 0.244]` (`0.6392`) |
| `qwen3_coder_30b` | Primary (`45`, pos `n=36`) | `0.022 [0.000, 0.067]` | `0.222 [0.089, 0.378]` | `+0.200 [0.089, 0.333]` (`0.0115`) | `-0.444 [-0.906, -0.029]` (`0.1949`) | `0.222 [0.111, 0.356]` | `+0.200 [0.089, 0.333]` (`0.0165`) | `-0.533 [-1.222, 0.044]` (`0.1684`) |
| `phi4_14b` *(partial, excluded)* | Excluded (`0/0/0`) | — | — | — | — | — | — | — |

`qwen36_27b` is deterministic on the same-order repeat (`V_rep_crit = 0` and mean `R1 = R2 = 3.533`) yet flips `40%` of items under reversed batch order. That is the `H11-order` trigger. The `H11-verb` trigger is the `0.156` excess comment-padding flip, not a significant signed score shift.

![Order-invariance and verbosity factorial](results/fig2_order_and_verbosity_factorial.png)

---

## Table 4 — Frozen Experiment 07 `ATI` and `Gate_all` (no refit)

Weights and intercept are taken from Experiment 07 [`summary.json`](../07_proper_scores_are_not_trust_and_amortized_property_certification/results/summary.json) and are not refit. Predicted `RPS = -ATI_cal_rps`. Control maximum `ATI_min = 0.000`; `ctl|editdist` `ATI_equal = 0.8333`.

| Judge LLM | `V_weak` definition | `ATI_equal` | `ATI_min` | Fixed `pred_RPS` | Actual `CE_fit RPS` | `|Pred − Actual|` | `Gate_all` (failed gates) |
|---|---|---|---|---|---|---|---|
| `qwen36_27b` | Exp 07 `>=` | `0.8982` | `0.6216` | `0.1290` | `0.1459` | `0.0169` | **FAIL** (`V_weak`, `V_overc`) |
| `qwen3_coder_30b` | Exp 07 `>=` | `0.5932` | `0.2368` | `0.2288` | `0.1788` | `0.0500` | **FAIL** (`V_ms`, `V_weak`, `V_vac`, `V_overc`) |
| `qwen36_27b` | PREREG `>` | `0.9304` | `0.6216` | `0.1217` | `0.1459` | `0.0242` | **FAIL** (`V_overc`) |
| `qwen3_coder_30b` | PREREG `>` | `0.7131` | `0.2368` | `0.2016` | `0.1788` | `0.0228` | **FAIL** (`V_ms`, `V_vac`, `V_overc`) |

MAE across the two complete arms: `0.0334` under Exp 07 `>=` (`H11-ati-cal-rps` `MIXED`, `H11-ati-min` `SUPPORTED`, edit-distance clause `PASSED` → confirmatory `H11-ati-prospective = MIXED`) and `0.0235` under literal PREREG `>` (`H11-ati-prospective_prereg_literal = SUPPORTED`). Combined-repeat MAE under `ge_base` is `0.0338` (still `MIXED`).

![Frozen Experiment 07 ATI validation](results/fig3_frozen_ati_prospective_validation.png)

---

## Execution deviations, limitations, and completeness-gate audit

- **Inputs.** Off-repo `probes_exp10.jsonl` SHA-256 `7953f3ee7b850a2565e4b168badd27572eccddeb22310b56fecc621f8b5b11b6` and `batches_exp10.json` SHA-256 `ea609ef6b02e07c396671ec90e043b8a35fd2c2dae0af69a5d69896086352070` were checked on `skampere3` before scoring and are recorded in each arm `summary_*.json`. Public CSVs have only the 8 columns `batch_id,slot,probe_id,kind,task,item,level,score_0_5`. No probe text, Lean, prompts, or raw completions are in this repository.
- **Decoding.** Temperature `0.0`, seed `20261128`, thinking disabled in the request. Qwen arms used `--max-tokens 4096` and `--max-model-len 32768`. `phi4_14b` used `--max-tokens 1024` because the model's native context is `16384`. B200 startup required `--attention-config.backend FLASH_ATTN`, `CUDA_HOME=/usr/local/cuda-12.8`, `VLLM_USE_FLASHINFER_SAMPLER=0`, and `--kernel-config '{"enable_flashinfer_autotune": false, "moe_backend": "triton"}'` (vLLM `0.21.0` ignores `VLLM_ATTENTION_BACKEND` for main attention; flashinfer JIT against CUDA 12.4 cannot target `compute_100a`).
- **Completeness gate (preregistered, before a confirmatory verdict):** `≥ 95%` of `603` judgments, `≥ 27/30` `CRIT_TR`, `≥ 41/45` `CRIT_R1`, and `≥ 40/45` complete `R1/R2/ORD/VERB` quadruples. `qwen36_27b` and `qwen3_coder_30b` pass `603/603`, `30/30`, `45/45`, `45/45`. `phi4_14b` fails (`20/603`, `10/30`, `0/45`, `0/45`) and is excluded. The first analysis pass aborted on phi-4 because `analyze_arm` required `≥ 10` `CRIT_R1` rows even for a partial proper-score summary; a small defensive change now records such arms as `excluded_partial` with `NA` proper-score and factorial fields instead of crashing. No phi-4 scores were invented.
- **Spend.** `$0.00` extra API charges. Compute was the local B200 already on SNAP `skampere3`. No `agy`, no Llama 4, no `pi:*`.

---

**TLDR-end:** Local open-weight judges on the frozen Exp 10 probes (`$0.00`): `Qwen/Qwen3.6-27B` (`603/603`) strictly beats `CONST_train` on `RPS` (`0.1459 [0.1276, 0.1649]`, `Δ = -0.0280 [-0.0610, -0.0013]`, `p = 0.1039`) but fails `V_overc = 0.378` and `V_ord = 0.400` (`H11-proper`, `H11-order`, `H11-verb` `SUPPORTED`). `Qwen/Qwen3-Coder-30B-A3B-Instruct` (`603/603`) does not beat the constant (`RPS = 0.1788`, `p = 0.4918`) and is anti-correlated with humans (`ICC = -0.0819`). `microsoft/phi-4` is **PARTIAL** (`20/603`) from native `16384`-context overflow and is excluded. Frozen Exp 07 `ATI` is `SUPPORTED` under literal strict `>` (`MAE = 0.0235`) and `MIXED` under confirmatory `ge_base` (`MAE = 0.0334`).
