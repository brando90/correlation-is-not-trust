# RESULTS 20 (2026-12-20): Reviewer 2 CPU Stress Tests (Exps 20A–20E)

- **PREREG commit (before execution):** `d570a11` (`PREREG.md`)
- **Status:** All 5 zero-GPU registered retrospective stress tests complete (`SEED = 20261220`, `B = 2000`, `$0.00` API spend).
- **Retrospective disclosure:** All five sub-studies reanalyze already-collected outputs from Exps 03, 07, 10, 11, 14, 15, 17, 18, and 19. Private human ratings (`items.jsonl`) were read in place on `skampere1` and never written to the repository.
- **Metric reporting order:** Proper scoring rules (**RPS, CE**) and distribution distance (**TVD**, not a proper scoring rule) are reported before Spearman/Pearson throughout.

---

## Summary Table of Verdicts

| Sub-study | Question | Verdict | Headline Result |
|---|---|---|---|
| **20A** | Same weights, different rubric (Exp 14 TOST $\pm 0.02$ on human RPS vs weakening loss) | **PARTIAL (2/3 TOST; 3/3 loss drop; 3rd model favors violating rubric 92.8%)** | `gpt-6-astra` ($\Delta\mathrm{RPS}=+0.0042$, 90% CI $[-0.0077, +0.0181]$) and `Qwen3.6-27B` ($\Delta\mathrm{RPS}=-0.0050$, 90% CI $[-0.0163, +0.0049]$) pass TOST $\pm 0.02$ while `D1_weak_xfer` drops `0.531 -> 0.000` and `0.211 -> 0.000`. For `claude-opus-5-5`, $\Delta\mathrm{RPS}=+0.0058$ $[-0.0007, +0.0240]$ (human RPS picks violating `H1_SINGLE` in **92.8%** of resamples!) while `D1_weak_xfer` drops `0.289 -> 0.000`. |
| **20B** | Order-averaging deployment policy + pointwise vs pairwise on 132 Lean CORE pairs | **SUPPORTED** (`H20B-order-avg` & `H20B-pw-vs-pt`) | `Qwen3.6-27B` two-order abstention achieves **0.000** Lean CORE strict inversion (upper endpoint of the two-sided 95% pair-level Clopper--Pearson interval, `0.028`, assuming independent pairs) at **98.5%** coverage (`0.008` random-tie-break loss); on `math-prm`, all 7 judges retain strict inversions **0.038–0.152** (95% CI lo $\ge 0.020$) and random-tie-break loss **0.129–0.308**. Pointwise 0–5 loss exceeds order-averaged pairwise loss (95% CI $> 0$) for **5/6** primary judges. |
| **20C** | Strictly held-out task-split selection rules (`R = 200` disjoint outer splits) | **POOL-DEPENDENT (Null in `POOLED_H1`; Large win in `POOLED_ALL17`)** | Within `POOLED_H1`, task-disjoint `PROP_lko` ties/trails `RPS` (`D1_weak_xfer`: $+0.018$ $[-0.084, +0.186]$; `D1_overc_xfer`: $-0.107$ $[-0.367, +0.170]$). In `POOLED_ALL17` (when `ENTAIL_MED3` is in the pool), `PROP_disjoint_lko` cuts held-out test-task `D1_weak_xfer` loss from **0.272 to 0.047** ($\Delta = +0.225\ [+0.075, +0.434]$ in `full_cv`; $+0.208\ [+0.075, +0.367]$ in `canon_human`); nested `HUMAN+PROP` achieves **0.051**. |
| **20D** | H1 base-rate & family-clustered dose-response re-analysis (Exp 03, 56 LLM configs, 6 base families) | **PARTIAL** (`H20D-dose-response`; corrected 12-21-2026 final QA: continuous `V_rep` slope excludes 0) | All **56/56** fail `Gate_all` (34/34 low-$\rho$, 22/22 high-$\rho$). For `V_weak`, higher $\rho$ significantly lowers failure: **12/22 vs 29/34** at Exp 03's `>0.20` cut (Fisher $p=0.015$, family-clustered logit $\hat\beta_\rho = -5.615\ [-10.477, -0.752]$, $p=0.024$; at `>0.15`, $\hat\beta_\rho = -6.009\ [-11.754, -0.265]$, family-boot $[-15.940, -1.309]$). For `V_rep > 0.25`, slope has a CI including 0 ($\hat\beta_\rho = -1.092\ [-4.184, +2.000]$, $p=0.489$). |
| **20E** | Human-side power & MDE curve ($n_{\text{ho}} \in \{15..240\}$) vs Lean probe power | **SUPPORTED** (`H20E-power`) | Separating top-2 `POOLED_H1` judges on human $\Delta\mathrm{RPS}=0.00094$ at 80% power requires **~$2,271$ held-out human tasks** (at $n_{\text{ho}}=240$, power is still **14.6%**, MDE `0.0029`). Compiler-checked Lean `D1_weak_xfer` ($\Delta L = 0.285$) reaches **82.4% power at $n=8$** and **91.3% at $n=10$ tasks**. At current $n_{\text{ho}}=15$, Exp 18's `CORR-RPS` MDE is **0.452**. |

---

## 20A — Same Weights, Different Rubric (Exp 14 TOST)

Paired task-cluster bootstrap (`B = 2000`, `10` human train tasks, `15` held-out human tasks; `19` Lean tasks). Proper scores (`RPS, CE`) and distribution distance (`TVD`) precede Spearman (`$\rho_{\text{raw}}# RESULTS 20 (2026-12-20): Reviewer 2 CPU Stress Tests (Exps 20A–20E)

- **PREREG commit (before execution):** `d570a11` (`PREREG.md`)
- **Status:** All 5 zero-GPU registered retrospective stress tests complete (`SEED = 20261220`, `B = 2000`, `$0.00` API spend).
- **Retrospective disclosure:** All five sub-studies reanalyze already-collected outputs from Exps 03, 07, 10, 11, 14, 15, 17, 18, and 19. Private human ratings (`items.jsonl`) were read in place on `skampere1` and never written to the repository.
- **Metric reporting order:** Proper scoring rules (**RPS, CE**) and distribution distance (**TVD**, not a proper scoring rule) are reported before Spearman/Pearson throughout.

---

## Summary Table of Verdicts

| Sub-study | Question | Verdict | Headline Result |
|---|---|---|---|
| **20A** | Same weights, different rubric (Exp 14 TOST $\pm 0.02$ on human RPS vs weakening loss) | **PARTIAL (2/3 TOST; 3/3 loss drop; 3rd model favors violating rubric 92.8%)** | `gpt-6-astra` ($\Delta\mathrm{RPS}=+0.0042$, 90% CI $[-0.0077, +0.0181]$) and `Qwen3.6-27B` ($\Delta\mathrm{RPS}=-0.0050$, 90% CI $[-0.0163, +0.0049]$) pass TOST $\pm 0.02$ while `D1_weak_xfer` drops `0.531 -> 0.000` and `0.211 -> 0.000`. For `claude-opus-5-5`, $\Delta\mathrm{RPS}=+0.0058$ $[-0.0007, +0.0240]$ (human RPS picks violating `H1_SINGLE` in **92.8%** of resamples!) while `D1_weak_xfer` drops `0.289 -> 0.000`. |
| **20B** | Order-averaging deployment policy + pointwise vs pairwise on 132 Lean CORE pairs | **SUPPORTED** (`H20B-order-avg` & `H20B-pw-vs-pt`) | `Qwen3.6-27B` two-order abstention achieves **0.000** Lean CORE strict inversion (upper endpoint of the two-sided 95% pair-level Clopper--Pearson interval, `0.028`, assuming independent pairs) at **98.5%** coverage (`0.008` random-tie-break loss); on `math-prm`, all 7 judges retain strict inversions **0.038–0.152** (95% CI lo $\ge 0.020$) and random-tie-break loss **0.129–0.308**. Pointwise 0–5 loss exceeds order-averaged pairwise loss (95% CI $> 0$) for **5/6** primary judges. |
| **20C** | Strictly held-out task-split selection rules (`R = 200` disjoint outer splits) | **POOL-DEPENDENT (Null in `POOLED_H1`; Large win in `POOLED_ALL17`)** | Within `POOLED_H1`, task-disjoint `PROP_lko` ties/trails `RPS` (`D1_weak_xfer`: $+0.018$ $[-0.084, +0.186]$; `D1_overc_xfer`: $-0.107$ $[-0.367, +0.170]$). In `POOLED_ALL17` (when `ENTAIL_MED3` is in the pool), `PROP_disjoint_lko` cuts held-out test-task `D1_weak_xfer` loss from **0.272 to 0.047** ($\Delta = +0.225\ [+0.075, +0.434]$ in `full_cv`; $+0.208\ [+0.075, +0.367]$ in `canon_human`); nested `HUMAN+PROP` achieves **0.051**. |
| **20D** | H1 base-rate & family-clustered dose-response re-analysis (Exp 03, 56 LLM configs, 6 base families) | **PARTIAL** (`H20D-dose-response`; corrected 12-21-2026 final QA: continuous `V_rep` slope excludes 0) | All **56/56** fail `Gate_all` (34/34 low-$\rho$, 22/22 high-$\rho$). For `V_weak`, higher $\rho$ significantly lowers failure: **12/22 vs 29/34** at Exp 03's `>0.20` cut (Fisher $p=0.015$, family-clustered logit $\hat\beta_\rho = -5.615\ [-10.477, -0.752]$, $p=0.024$; at `>0.15`, $\hat\beta_\rho = -6.009\ [-11.754, -0.265]$, family-boot $[-15.940, -1.309]$). For `V_rep > 0.25`, slope has a CI including 0 ($\hat\beta_\rho = -1.092\ [-4.184, +2.000]$, $p=0.489$). |
| **20E** | Human-side power & MDE curve ($n_{\text{ho}} \in \{15..240\}$) vs Lean probe power | **SUPPORTED** (`H20E-power`) | Separating top-2 `POOLED_H1` judges on human $\Delta\mathrm{RPS}=0.00094$ at 80% power requires **~$2,271$ held-out human tasks** (at $n_{\text{ho}}=240$, power is still **14.6%**, MDE `0.0029`). Compiler-checked Lean `D1_weak_xfer` ($\Delta L = 0.285$) reaches **82.4% power at $n=8$** and **91.3% at $n=10$ tasks**. At current $n_{\text{ho}}=15$, Exp 18's `CORR-RPS` MDE is **0.452**. |

---

## 20A — Same Weights, Different Rubric (Exp 14 TOST)

Paired task-cluster bootstrap (`B = 2000`, `10` human train tasks, `15` held-out human tasks; `19` Lean tasks). ):

| Model (same weights) | Human $\Delta\mathrm{RPS}$ (ENTAIL $-$ H1) [90% CI] | TOST $\pm 0.02$ | Human $\Delta\mathrm{CE}$ | Human $\Delta\mathrm{TVD}$ | Human $\Delta\rho_{\text{raw}}$ | $P(\text{RPS picks H1})$ | `D1_weak_xfer` (H1 $\to$ ENTAIL) | $\Delta L_{\text{weak}}$ [95% CI] |
|---|---:|:---:|---:|---:|---:|---:|---:|---:|
| `gpt-6-astra` | `+0.0042` `[-0.0077, +0.0181]` | **PASS** | `+0.0236` | `+0.0116` | `-0.0081` | **66.9%** | `0.531 -> 0.000` | `+0.531 [+0.392, +0.650]` |
| `Qwen3.6-27B` | `-0.0050` `[-0.0163, +0.0049]` | **PASS** | `-0.0284` | `-0.0112` | `-0.0162` | 23.3% | `0.211 -> 0.000` | `+0.211 [+0.088, +0.342]` |
| `claude-opus-5-5` | `+0.0058` `[-0.0007, +0.0240]` | FAIL (favors H1) | `+0.0365` | `+0.0212` | `-0.0799` | **92.8%** | `0.289 -> 0.000` | `+0.289 [+0.167, +0.407]` |

- **Interpretation:** Holding model weights fixed, human proper scores are either statistically equivalent within $\pm 0.02$ (`gpt-6-astra`, `Qwen3.6-27B`) or actively prefer the violating `H1_SINGLE` rubric in **92.8%** of resamples (`claude-opus-5-5`), while compiler-checked weakening loss drops to `0.000` across all 3 models. *Confound:* `ENTAIL_MED3` changes both rubric text and 3-rotation median aggregation; isolating rubric vs aggregation remains future GPU work.
- Figure: `results/fig1_20a_rubric_tost.png`.

---

## 20B — Order-Averaging Deployment Policy & Pointwise vs Pairwise

### Operational Risk–Coverage Table (Lean CORE, 132 pairs, 19 tasks)

| Judge | 1-ord GF err | 1-ord BF err | 2-ord Rand-Tie loss | 2-ord Abstain Coverage | Cond. Err (covered) | Strict Inv (uncond.) | CP 95% upper |
|---|---:|---:|---:|---:|---:|---:|---:|
| `Qwen3.6-27B` | 0.008 | 0.008 | **0.008** | **0.985** | **0.000** | **0.000** | 0.028 |
| `Qwen3-32B-AWQ` | 0.045 | 0.008 | 0.027 | 0.947 | 0.000 | 0.000 | 0.028 |
| `Qwen3-14B` | 0.129 | 0.038 | 0.083 | 0.833 | 0.000 | 0.000 | 0.028 |
| `Qwen3-Coder-30B` | 0.167 | 0.008 | 0.087 | 0.841 | 0.009 | 0.008 | 0.041 |
| `phi-4` | 0.076 | 0.167 | 0.121 | 0.803 | 0.028 | 0.023 | 0.065 |
| `Qwen3.5-9B` | 0.326 | 0.000 | 0.163 | 0.674 | 0.000 | 0.000 | 0.028 |
| `Qwen2.5-7B` | 0.356 | 0.136 | 0.246 | 0.523 | 0.014 | 0.008 | 0.041 |

### Operational Risk–Coverage Table (RewardBench `math-prm`, 447 pairs)

| Judge | 2-ord Rand-Tie loss [95% CI] | 2-ord Abstain Coverage | Cond. Err (covered) | Strict Inv [95% CI] |
|---|---:|---:|---:|---:|
| `Qwen3-Coder-30B` | 0.129 [0.104, 0.153] | 0.828 | 0.051 | 0.043 [0.025, 0.060] |
| `Qwen3.6-27B` | 0.135 [0.112, 0.160] | 0.805 | 0.047 | 0.038 [0.020, 0.056] |
| `Qwen3-32B-AWQ` | 0.187 [0.157, 0.218] | 0.828 | 0.122 | 0.101 [0.074, 0.130] |
| `phi-4` | 0.215 [0.183, 0.247] | 0.808 | 0.147 | 0.119 [0.087, 0.150] |
| `Qwen3.5-9B` | 0.238 [0.207, 0.271] | 0.743 | 0.148 | 0.110 [0.081, 0.139] |
| `Qwen3-14B` | 0.244 [0.209, 0.279] | 0.817 | 0.186 | 0.152 [0.119, 0.186] |
| `Qwen2.5-7B` | 0.308 [0.280, 0.337] | 0.506 | 0.119 | 0.060 [0.040, 0.083] |

### Pointwise 0–5 vs Order-Averaged Pairwise (Identical 132 Lean CORE Pairs & Weights)

| Judge | Pointwise loss (tie / strict) | Pairwise loss | $\Delta = L_{\text{PT}} - L_{\text{PW}}$ [95% CI] | Sig ($>0$)? |
|---|---:|---:|---:|:---:|
| `Qwen3.6-27B` | 0.095 (0.189 / 0.000) | 0.008 | `+0.087 [+0.050, +0.128]` | **Yes** |
| `Qwen3-Coder-30B` | 0.280 (0.561 / 0.000) | 0.087 | `+0.193 [+0.147, +0.239]` | **Yes** |
| `phi-4` | 0.337 (0.674 / 0.000) | 0.121 | `+0.216 [+0.169, +0.263]` | **Yes** |
| `Qwen3.5-9B` | 0.178 (0.356 / 0.000) | 0.163 | `+0.015 [-0.031, +0.061]` | No |
| `Qwen3-14B` | 0.360 (0.720 / 0.000) | 0.083 | `+0.277 [+0.240, +0.312]` | **Yes** |
| `Qwen2.5-7B` | 0.462 (0.924 / 0.000) | 0.246 | `+0.216 [+0.154, +0.277]` | **Yes** |

- Identical 5/6 significant result holds under the all-Exp-15 stochastic pointwise sensitivity check.

---

## 20C — Strictly Held-Out Task-Split Selection Rules (`R = 200` Splits)

All calibration fits and property audits are strictly restricted to training tasks; evaluation is strictly on disjoint held-out test tasks. Brackets in the rightmost column report the 95% **split range** (2.5th–97.5th percentiles across the `R = 200` repeated disjoint task splits, not a single-sample bootstrap CI), and `(tr/te tasks)` lists the first-split training/test task counts.

| Mode & Panel | Decision (tr/te tasks) | `RPS` | `CORR` | `PROP_lko` (disjoint) | `HP_fix` | `HP_nest` | `RAND` | `RPS - PROP_lko` [95% split range] |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| `full_cv` `POOLED_H1` | `D1_weak_xfer` (9/10) | 0.284 | 0.343 | 0.267 | 0.272 | 0.267 | 0.484 | `+0.018 [-0.084, +0.186]` |
| `full_cv` `POOLED_H1` | `D1_overc_xfer` (9/10) | **0.072** | 0.154 | 0.179 | **0.058** | 0.067 | 0.391 | `-0.107 [-0.367, +0.170]` |
| `full_cv` `POOLED_ALL17` | `D1_weak_xfer` (10/9) | 0.272 | 0.318 | **0.047** | 0.257 | **0.051** | 0.394 | **`+0.225 [+0.075, +0.434]`** |
| `full_cv` `POOLED_ALL17` | `D1_overc_xfer` (10/9) | 0.082 | 0.146 | **0.000** | 0.060 | 0.035 | 0.321 | `+0.082 [0.000, +0.334]` |
| `canon_human` `POOLED_ALL17` | `D1_weak_xfer` (11/8) | 0.253 | 0.536 | **0.045** | 0.258 | **0.047** | 0.400 | **`+0.208 [+0.075, +0.367]`** |

- **Key finding:** Eliminating same-task leakage clarifies *when* property audits help. Within a homogeneous rubric family (`POOLED_H1`), task-disjoint property selection does not beat human RPS. Once property-safe protocols (`ENTAIL_MED3`) enter the pool (`POOLED_ALL17`), human RPS remains blind to them while strictly task-disjoint property audits (`PROP_lko`, nested `HUMAN+PROP`) reduce held-out weakening loss by **0.225** (`0.272 -> 0.047`, 95% split range strictly $> 0.05$).

---

## 20D — H1 Base-Rate & Family-Clustered Dose-Response Re-Analysis (Exp 03)

- **Overall base rate:** `56/56` Exp 03 LLM configurations fail `Gate_all` (`34/34` with $\rho < 0.70$, `22/22` with $\rho \ge 0.70$, `6/6` top decile; `0/4` deterministic controls pass). Thus "22/22 fail" reflects a 100% base rate, not a correlation penalty.
- **By base model family (6 clusters):** `gemini-3.1` (9/9 Gate, 8/9 `V_weak>0.15`, 7/9 `V_rep>0.25`), `luna-6` (11/11, 11/11, 10/11), `opus-5.5` (5/5, 4/5, 4/5), `qwen-3.6` (11/11, 6/11, 11/11), `sol-6` (9/9, 9/9, 5/9), `sonnet-5` (11/11, 5/11, 9/11).
- **Dose-response (family-clustered GLM, $G = 6$ clusters):**
  - `V_weak > 0.20` (Exp 03 original cut): `12/22` ($\rho \ge 0.70$) vs `29/34` ($\rho < 0.70$), descriptive Fisher $p = 0.0153$; family-clustered logit $\hat\beta_\rho = -5.615$ (SE `2.481`, 95% CI `[-10.477, -0.752]`, $p = 0.0236$).
  - `V_weak > 0.15` (Exp 10/17 cut): `13/22` vs `30/34`; family-clustered logit $\hat\beta_\rho = -6.009$ (`[-11.754, -0.265]`, $p = 0.0403$; family-cluster bootstrap `[-15.940, -1.309]`). Continuous OLS: $\hat\beta_\rho = -0.626$ (`[-0.897, -0.355]`, $p = 5.8\times 10^{-6}$).
  - `V_rep > 0.25`: `17/22` vs `29/34`; family-clustered logit $\hat\beta_\rho = -1.092$ (`[-4.184, +2.000]`, $p = 0.489$; family-cluster bootstrap `[-11.134, +1.693]`).
  - Continuous `V_rep` (OLS, preregistered): slope $\hat\beta_\rho = -0.236$ (95% family-cluster CI `[-0.425, -0.047]`, $p = 0.0144$; family bootstrap `[-0.423, -0.054]`), which excludes 0.
- **Takeaway:** Correlation is **informative** for meaning-based weakening, and **insufficient** to guarantee passing the full gate. For repeat stability the preregistered hypothesis is only **partially** supported: no detected association for thresholded `V_rep > 0.25` failure, but continuous `V_rep` declines with $\rho$. (Corrected 12-21-2026 in final QA; previously stated "uninformative for repeat stability" and SUPPORTED.)

---

## 20E — Human-Side Power & MDE Curve

Executed top-2 `POOLED_H1` pair: `e10_opus55_claude` (RPS `0.1324`) vs `e14_astra_codex_h1single` (RPS `0.1333`, full $\Delta\mathrm{RPS} = 0.00094$). **Preregistration deviation (disclosed 12-21-2026, final QA):** `PREREG.md` named `e14_opus55_claude_h1single` vs `e10_opus55_claude` as the top-2 `POOLED_H1` pair (plus the distinct-model pair `e10_opus55_claude` vs `e10_astra_codex`); the executed primary pair instead pairs the Exp 10 opus configuration with the Exp 14 astra `H1_SINGLE` configuration. The ~2,271-task figure is a fixed-calibration, normal-approximation plug-in extrapolation that treats the observed difference as the true effect.

| Held-out human tasks $n_{\text{ho}}$ | $\Delta\mathrm{RPS}$ SE | 80%-Power MDE ($|\Delta\mathrm{RPS}|$) | Power at full $\Delta\mathrm{RPS}$ | $\Delta\rho$ SE | 80%-Power MDE ($|\Delta\rho|$) | Power at full $\Delta\rho$ |
|---:|---:|---:|---:|---:|---:|---:|
| 15 | 0.0041 | 0.0116 | 5.6% | 0.0610 | 0.1709 | 6.1% |
| 30 | 0.0030 | 0.0083 | 6.2% | 0.0418 | 0.1170 | 7.4% |
| 60 | 0.0021 | 0.0058 | 7.4% | 0.0293 | 0.0822 | 9.9% |
| 120 | 0.0014 | 0.0040 | 10.1% | 0.0210 | 0.0587 | 14.7% |
| 240 | 0.0010 | 0.0029 | 14.6% | 0.0146 | 0.0409 | 25.4% |

- **Estimated $n_{\text{ho}}$ for 80% power:** **~2,271 held-out human tasks** (and **~2,134** for `e10_opus55_claude` vs `e10_astra_codex`).
- **Compiler-checked Lean probe (`D1_weak_xfer`, $\Delta L = 0.285$):** Power is **64.9%** at $n=5$, **82.4%** at $n=8$ (91.6% empirical $t$), **91.3%** at $n=10$ (97.5% empirical $t$), **97.6%** at $n=15$, and **99.7%** at $n=20$.
- **Exp 18 `CORR - RPS` MDE at $n_{\text{ho}} = 15$:** **0.452** on `D1_weak_xfer` (observed `+0.110 [-0.260, +0.372]`) and **0.517** on `D1_overc_xfer` (observed `+0.135 [-0.298, +0.425]`).
- Figure: `results/fig2_20e_power_mde.png`.
