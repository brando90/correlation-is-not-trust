# Experiment 53 Results: Five-Family Unseen-Prompt Matched Rating Forecast vs. Generated-Choice Instability — 12-27-2026

Date: 2026-12-27  
As of 2026-12-27  
PREREG commit: [`ac8532e`](https://github.com/brando90/correlation-is-not-trust/commit/ac8532e) (`PREREG.md` committed prior to any model call).  
Extra out-of-pocket spend: `\$0.00` (SNAP `skampere2` H200, native `bfloat16`, `vLLM 0.21.0`, `temperature=0.0`).  
Independent crosscheck (`crosscheck_exp53.py`): `max_diff = 0.0 < 1e-6` (`PASS`); `pytest -q tests/test_exp53.py`: `1 passed`.

## Takeaway

Directly resolving Gaps 1 & 2 of `ICML_READINESS.md` (12-26-2026) on **550 strictly unseen, zero-overlap `HelpSteer2` prompts** (`150` dev + `400` test, `overlap = 0` with all `576` prior prompt keys and the validation split):

- **`H53-joint-multifamily` = `PARTIAL` (`2/5` clear all three simultaneous 95% Bonferroni cutoffs on modal digits: flagship `Gemma-3-27B` + `Qwen2.5-7B`; `3/5` clear all three on expected ratings: `Gemma-3-27B` + `Qwen2.5-7B` + `Llama-3.1-8B`):**
  - **Flagship `Gemma-3-27B`** (`google/gemma-3-27b-it`, `3,525/3,600 = 97.9%` valid) strictly beats **all three baselines** (`CONST_train`: `+0.0214 [+0.0130, +0.0302]`, `LENGTH_train`: `+0.0199 [+0.0117, +0.0283]`, `SURFACE_train`: `+0.0215 [+0.0138, +0.0294]`; refit-in-the-loop `vs. LENGTH`: `[+0.0121, +0.0282]`), yet switches its generated choice on **`+19.69` pp `[+16.06, +29.56]`** more label exchanges than identical repeats (`0.0%`).
  - **`Qwen2.5-7B`** (`Qwen/Qwen2.5-7B-Instruct`, `3,600/3,600 = 100.0%` valid) resolves Exp 52's unresolved length contrast on `n=400` unseen prompts: beats `CONST_train` (`+0.0126 [+0.0037, +0.0214]`), `LENGTH_train` (`+0.0111 [+0.0025, +0.0195]`; refit `[+0.0026, +0.0182]`), and `SURFACE_train` (`+0.0127 [+0.0050, +0.0204]`), while switching **`+13.06` pp `[+10.94, +15.31]`** on label exchanges (`0.0%` repeats) and retaining `43/392` (`11.0%`) 2-order margin label flips.
  - **`Llama-3.1-8B`** (`meta-llama/Llama-3.1-8B-Instruct`, `3,600/3,600 = 100.0%` valid) clears all three simultaneous cutoffs on expected ratings (`+0.0119` vs `CONST`, `+0.0104 [+0.0027, +0.0175]` vs `LENGTH`, `+0.0120` vs `SURFACE`, `+65.38` pp `[+62.31, +68.38]` label switches), while modal-digit `vs. LENGTH` crosses zero (`+0.0053 [-0.0017, +0.0121]`).
  - **`Mistral-7B-v0.3`** (`2,548/3,600` valid) and **`OLMo-2-7B`** (`3,600/3,600` valid) do **not** beat `LENGTH_train` on unseen `HelpSteer2` (`-0.0004`, `-0.0000`), documenting an honest model-family boundary while still switching on `58.0%` and `71.4%` of raw label exchanges.

---

## Matched Results on `n = 400` Unseen `HelpSteer2` Prompts (`800` Responses, `150` Dev Calibration)

Baselines on `n = 400` test prompts: `CONST_train` `RPS = 0.1669 [0.1582, 0.1761]` (`CE = 1.4110`, `TVD = 0.7290` [*not* proper]); `LENGTH_train` `RPS = 0.1654 [0.1569, 0.1744]` (`CE = 1.4052`); `SURFACE_train` `RPS = 0.1671 [0.1577, 0.1767]`.

| Model (`vLLM T=0, bfloat16`) | Valid choices | Modal `RPS` [95% CI] | `CE` / `TVD` (*not* proper) / $\rho$ | `ΔCONST` [sim. 95% CI] | `ΔLENGTH` [sim. 95% CI] | `ΔSURFACE` [marg. 95% CI] | Excess Label Switches [sim. 95% CI] | 2-Order Label Flips | Joint Pass (Modal / Exp.) |
|---|---:|---:|---|---:|---:|---:|---:|---:|---|
| `Gemma-3-27B` | 3,525/3,600 | **`0.1455`** `[0.1376, 0.1540]` | `1.323` / `0.699` / `0.359` | **`+0.0214`** `[+0.0130, +0.0302]` | **`+0.0199`** `[+0.0117, +0.0283]` | **`+0.0215`** `[+0.0138, +0.0294]` | **`+19.69` pp** `[16.06, 29.56]` | `16/400` (`4.0%`) | **PASS / PASS** |
| `Qwen2.5-7B` | 3,600/3,600 | **`0.1543`** `[0.1457, 0.1634]` | `1.360` / `0.710` / `0.292` | **`+0.0126`** `[+0.0037, +0.0214]` | **`+0.0111`** `[+0.0025, +0.0195]` | **`+0.0127`** `[+0.0050, +0.0204]` | **`+13.06` pp** `[10.94, 15.31]` | `43/392` (`11.0%`) | **PASS / PASS** |
| `Llama-3.1-8B` | 3,600/3,600 | `0.1601` `[0.1509, 0.1699]` | `1.385` / `0.716` / `0.182` | `+0.0068` `[-0.0007, +0.0139]` | `+0.0053` `[-0.0017, +0.0121]` | `+0.0069` `[+0.0004, +0.0133]` | **`+65.38` pp** `[62.31, 68.38]` | `23/394` (`5.8%`) | FAIL / **PASS** |
| `Mistral-7B-v0.3` | 2,548/3,600 | `0.1659` `[0.1570, 0.1753]` | `1.407` / `0.725` / `0.067` | `+0.0011` `[-0.0031, +0.0052]` | `-0.0004` `[-0.0047, +0.0036]` | `+0.0012` `[-0.0037, +0.0060]` | `+12.44` pp* `[4.06, 85.94]` | `40/208` (`19.2%`) | FAIL / FAIL |
| `OLMo-2-7B` | 3,600/3,600 | `0.1654` `[0.1569, 0.1745]` | `1.406` / `0.728` / `0.043` | `+0.0015` `[-0.0009, +0.0039]` | `-0.0000` `[-0.0023, +0.0022]` | `+0.0016` `[-0.0027, +0.0060]` | **`+71.44` pp** `[67.62, 75.12]` | `51/399` (`12.8%`) | FAIL / FAIL |

*(Expected-rating `RPS` for `Llama-3.1-8B`: `0.1550 [0.1458, 0.1649]`, `ΔCONST = +0.0119 [+0.0038, +0.0195]`, `ΔLENGTH = +0.0104 [+0.0027, +0.0175]`. Identical repeat switch rate = `0.0%` across all `5/5` models.)*

## Artifacts & Verification
- Machine-readable results: `results/summary_exp53.json`, `results/verification_exp53.json` (`max_diff = 0.0`)
- Figure: `figures/fig_exp53_multifamily_joint.pdf` (`results/fig_exp53_multifamily_joint.png`)
- Tests: `pytest -q tests/test_exp53.py` (`1 passed`)
