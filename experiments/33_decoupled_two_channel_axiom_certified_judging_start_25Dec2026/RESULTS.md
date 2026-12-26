# Experiment 33 Results: Decoupled Two-Channel Axiom-Certified Judging (DCJ) — 12-25-2026

Date: 2026-12-25  
As of 2026-12-25  
PREREG commit: `fd41692` (`PREREG.md` committed prior to running any Experiment 33 model call).  
Extra out-of-pocket spend: `\$0.00` (local SNAP `skampere2` H200 GPU + authorized `Codex CLI` / `Claude Code CLI` plans).

## Corrected takeaway (12-25-2026)

[Experiment 34](../34_matched_decision_loss_and_judge_selection_start_25Dec2026/RESULTS.md) supersedes the preservation inference below. Only four of six matched natural-prompt intervals clear the +0.01 margin. Opus via Claude Code increased by 0.0103 [0.0024, 0.0190] on 78/87 prompts. Removing batch mates makes order inapplicable. Holding a separate rating score fixed preserves it by definition. The implementation comparison reduces expected error on the studied bugs. All six natural checklist intervals include zero.

## Original decision criteria and marginal comparisons (historical)

1. **`H33A-bs1-eliminates-order` = `SUPPORTED` (`6/6` model families: `2/2` frontier CLI + `4/4` direct-API `vLLM T=0`):** Single-item isolation (`bs=1`) eliminates multi-item batch-order flips identically by construction (`V_ord = 0.000` vs. `11.5–13.2%` frontier and `22.0–65.5%` open-weight under `bs=5` in Exp 32) while preserving held-out human `RPS` within `ΔRPS(bs=1 - bs=5) <= +0.0082` across all `6/6` families (in fact *improving* `RPS` on `3/4` open-weight families).
2. **`H33B-dcj-helpsteer2` = `PARTIAL` (Structured two-axis `DCJ-PW` checklist `{instruction_ok_A/B, factual_errors_A/B, choice}`):** Criterion (i) passes (`4/4` open-weight families achieve `< 0.15` strict inversion on Exp 27 `CONTRADICT`: `0.0–2.0%`, though open-weight order flips remain `29–82%`). Criterion (ii) passes on `1/2` frontier judges: `claude-opus-5-5` keeps `3.8%` (`3/78`) clean audited strict inversions and **resolves `2/2` (`100%`) of the Exp 32C shared politeness errors** (`hs2val_0852_0853`, `hs2val_0615_0614`), whereas `gpt-6-astra` modestly improves clean strict inversions (`10.1% -> 8.9%`, `7/79`) but still fails both politeness pairs (`0/2`), establishing an honest model-dependent boundary.
3. **`H33C-dcj-lean` = `SUPPORTED` (`2/2` Frontier Judges — Eliminates Pareto Interference on Lean `BUG` Checks at `ΔRPS = 0.000` by Decoupling):** Keeping Channel 1 (`H1_SINGLE` calibrated `RPS`, `ΔRPS = 0.000` by decoupling) alongside Channel 2a (`ENTAIL_SINGLE` statement gate: `Gate_all` `6/6`) and a dedicated Channel 2b two-order executable-body `BUG_GATE` on Exp 22B's `37` `BUG` vs. `ID1` pairs reduces bug failure from **`67.6%`** (Exp 22B tie-inclusive `V_bug`) to **`5.4%`** pairwise strict inversions (`2/37`, CP95 `[0.7%, 18.2%]`, `0/37` flips, `5.4%` RT loss) on `claude-opus-5-5` and from **`70.3%`** to **`2.9%`** (`1/34`, CP95 `[0.1%, 15.3%]`, `1/34` flip, `4.4%` RT loss; `71/74` calls / `34/37` complete pairs due to 3 unparsed CLI outputs — even under worst-case imputation of all 3 missing pairs as strict inversions, Astra is `4/37 = 10.8%` strict inv / `12.2%` RT loss, still `< 20%`) on `gpt-6-astra`.

---

## Part 33A. Single-item scoring under the original point-estimate criterion

### Frontier Judges (`HelpSteer2` Natural Pairs, `bs=1` vs. Exp 32A `bs=5`)

| Model (Harness) | `n` pairs | Held-out `RPS` [95% CI] | `ΔRPS` vs `CONST_train` [95% CI] | `ΔRPS(bs1 - bs5)` | Held-out `CE` [95% CI] | `TVD` (*not* proper) | Spearman $\rho$ | `V_ord` (`bs=1`) | `V_nat_ge` (`bs=1`) | `V_nat_gt` (`bs=1`) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `claude-opus-5-5` (`Claude Code CLI`) | 86 | 0.1913 [0.1726, 0.2121] | -0.0616 [-0.0823, -0.0399] | +0.0082 | 1.4045 [1.3108, 1.5006] | 0.7065 | 0.578 | **0.000** | 0.291 (25/86) | 0.116 (10/86) |
| `gpt-6-astra` (`Codex CLI`) | 87 | 0.2089 [0.1913, 0.2273] | -0.0446 [-0.0643, -0.0259] | +0.0013 | 1.4578 [1.3725, 1.5416] | 0.7309 | 0.491 | **0.000** | 0.356 (31/87) | 0.138 (12/87) |

### Direct-API Open-Weight Judges (`vLLM T=0, seed=20261225`, `skampere2` H200, `3,392/3,392` valid = `100.0%`)

| Model (`vLLM T=0`) | Exp 27 `RPS` [95% CI] (`n=100`) | `ΔRPS` vs `CONST_train` | `ΔRPS_e27(bs1 - bs5)` | Exp 27 `CE` | `TVD` (*not* proper) | Spearman $\rho$ | `V_ord` (`bs=1`) | Nat. `RPS` (`n=87`) | `ΔRPS_nat(bs1 - bs5)` | `V_contradict` (`bs=1`) | `V_nat_ge` (`bs=1`) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `Gemma-3-27B` | 0.1731 [0.1542, 0.1938] | -0.0169 [-0.0332, -0.0008] | +0.0041 | 1.5357 | 0.7703 | 0.305 | **0.000** | 0.2043 | -0.0148 | 0.485 (n=97) | 0.368 (32/87) |
| `Qwen2.5-7B` | 0.1637 [0.1456, 0.1819] | -0.0263 [-0.0409, -0.0123] | -0.0061 | 1.4894 | 0.7625 | 0.361 | **0.000** | 0.2282 | -0.0192 | 0.385 (n=96) | 0.483 (42/87) |
| `Llama-3.1-8B` | 0.1751 [0.1590, 0.1918] | -0.0149 [-0.0230, -0.0072] | -0.0041 | 1.5493 | 0.7847 | 0.270 | **0.000** | 0.2330 | -0.0069 | 0.629 (n=97) | 0.632 (55/87) |
| `Mistral-7B-v0.3` | 0.1833 [0.1678, 0.1993] | -0.0067 [-0.0139, +0.0006] | -0.0013 | 1.5800 | 0.7919 | 0.069 | **0.000** | 0.2511 | +0.0009 | 0.727 (n=99) | 0.655 (57/87) |

---

## Part 33A (Channel 2): Structured Two-Axis Pairwise Checklist (`DCJ-PW`) on `HelpSteer2`

| Model (Harness) | Subset | `n` pairs | Strict inv. [95% CI] | CP95 strict inv. | Order flips [95% CI] | 2-order RT loss [95% CI] | Exp 32C Politeness Pairs Resolved |
|---|---|---:|---:|---:|---:|---:|---|
| `claude-opus-5-5` (`Claude Code CLI`) | Nat. raw / clean | 86 / 78 | 10.5% (9/86) / **3.8%** (3/78) [0.0, 9.0%] | [0.8%, 10.8%] | 3.5% / 2.6% | 12.2% / 5.1% | **2/2** (`hs2val_0852_0853`: 1,1; `hs2val_0615_0614`: 1,1) |
| `gpt-6-astra` (`Codex CLI`) | Nat. raw / clean | 87 / 79 | 16.1% (14/87) / **8.9%** (7/79) [3.8, 15.2%] | [3.6%, 17.4%] | 4.6% / 5.1% | 18.4% / 11.4% | **0/2** (`hs2val_0852_0853`: 0,0; `hs2val_0615_0614`: 0,0) |
| `Gemma-3-27B` (`vLLM T=0`) | Exp 27 / Nat. raw | 100 / 87 | **0.0%** (0/100) / 10.3% (9/87) | [0.0%, 3.6%] / [4.8%, 18.7%] | 29.0% / 25.3% | 14.5% / 23.0% | — |
| `Qwen2.5-7B` (`vLLM T=0`) | Exp 27 / Nat. raw | 100 / 87 | **2.0%** (2/100) / 9.2% (8/87) | [0.2%, 7.0%] / [4.1%, 17.3%] | 36.0% / 35.6% | 20.0% / 27.0% | — |
| `Llama-3.1-8B` (`vLLM T=0`) | Exp 27 / Nat. raw | 100 / 87 | **0.0%** (0/100) / 11.5% (10/87) | [0.0%, 3.6%] / [5.7%, 20.1%] | 59.0% / 35.6% | 29.5% / 29.3% | — |
| `Mistral-7B-v0.3` (`vLLM T=0`) | Exp 27 / Nat. raw | 100 / 87 | **0.0%** (0/100) / 13.8% (12/87) | [0.0%, 3.6%] / [7.3%, 22.9%] | 82.0% / 48.3% | 41.0% / 37.9% | — |

---

## Part 33B. Dedicated implementation check with a fixed score channel

| Model (Harness) | `ΔRPS` vs `H1_SINGLE` | Exp 22B `RUBRIC_ENTAIL_GATE` `V_bug` (`n=37`) | `DCJ-Lean BUG_GATE` `n` complete pairs | Strict inv. [95% CI] | CP95 strict inv. | Order flips | 2-order RT loss [95% CI] | Verdict (`H33C` `< 0.20`) |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| `claude-opus-5-5` (`Claude Code CLI`) | **0.000** | 67.6% (25/37) [38.9%, 90.9%] | 37/37 (74/74 calls) | **5.4%** (2/37) [0.0%, 13.5%] | [0.7%, 18.2%] | 0.0% (0/37) | **5.4%** [0.0%, 13.5%] | **PASS** |
| `gpt-6-astra` (`Codex CLI`) | **0.000** | 70.3% (26/37) [42.4%, 93.0%] | 34/37 (71/74 calls) | **2.9%** (1/34) [0.0%, 8.8%] | [0.1%, 15.3%] | 2.9% (1/34) | **4.4%** [0.0%, 11.8%] | **PASS** |

## Verification & Artifacts
- Machine-readable ledger: `results/summary_exp33.json`
- Figure: `figures/fig_exp33_dcj_solution.pdf` (and `results/fig_exp33_dcj_solution.png`, synced to ICML-27 `figures/` and `figures_anon/`)
- Automated unit tests: `pytest -q tests/test_exp33.py` (`1 passed`)
