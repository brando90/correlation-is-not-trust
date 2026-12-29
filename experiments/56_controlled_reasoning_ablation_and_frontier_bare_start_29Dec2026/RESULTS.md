# Experiment 56 Results: Controlled Same-Weights Decoding/Reasoning-Regime Ablation (`Bare` vs. `No-Think CoT` vs. `Native <think>`) & Matched Frontier Bare-Letter Baseline — 12-29-2026

Date: 2026-12-29
As of 2026-12-29
PREREG commit (frozen BEFORE any Exp 56 model call, Scientific Rigor 12): [`4b6d2e5`](https://github.com/brando90/correlation-is-not-trust/commit/4b6d2e5)
Extra out-of-pocket spend: `$0.00` (Part 56A: `18,000/18,000` stateless `vLLM 0.17.1`, `bfloat16`, `T=0.0` calls on SNAP `skampere3` B200 GPUs 0 & 7, all GPUs freed afterward; Part 56B: `800/800` `gpt-6-astra` bare-letter calls via `Codex CLI --effort low --ephemeral --ignore-rules --ignore-user-config` on included `vals-codex` & `personal-codex` plans, all paid API keys scrubbed).
Independent `L-BFGS-B` point-estimate crosscheck (`crosscheck_exp56.py`): `max_diff = 1.96e-5 < 1e-4` (`PASS` across all `13` arms); `pytest -q tests/test_exp56.py`: `PASS`.

## Takeaway

Toggling combined decoding/reasoning regimes (`prompt + enable_thinking + max_tokens` `16 -> 512 -> 2048`) on the **exact same weights and stateless `vLLM` `T=0` `bfloat16` harness** across two native-thinking models (`Qwen/Qwen3-14B`, `Qwen/Qwen3.6-27B`; `18,000` calls), paired with a matched frontier bare-letter Arena arm (`gpt-6-astra`, `800/800` valid, isolating visible CoT vs. bare output while `--effort low` internal reasoning stays active), reveals a **sharp cross-benchmark dissociation** (note: Arena and RewardBench differ in both verifiability and domain):

1. **Accuracy–Invariance Decoupling Confirmed on `Qwen/Qwen3-14B` (`9,000/9,000` calls; `H56A Arena = RETAINED`, `H56B Decoupling = CONFIRMED`):**
   - **On verifiable objective math/code (`RewardBench`, `n = 200`):** Enabling `native_think` (`enable_thinking=True`, `max_tokens=2048`, `938/1,000` valid, `62` `TRUNC_THINK`, `mean 688` tokens) causes a **large accuracy jump**: primary `0.5`-tie 1-call accuracy surges **`77.4% -> 96.0%`** (**`+18.62` pp, per-endpoint Bonferroni `m=4` 95% CI `[+13.50, +24.03]` pp**; 4-way hard vote `80.0% -> 98.5%`; **worst-case identification bounds `92.88%–99.13%` (`743/800`), paired worst-case Bonferroni `[+9.25, +28.00]` pp — gain survives without half-credit imputation**; `math-prm` `61.3% -> 95.4% -> 97.5%`, `hep-python` `93.5% -> 96.6% -> 99.5%`), reducing observed 4-layout `math-prm` strict inversions from **`10/100 -> 0/100`** (`[0, 3]/100` including unresolved pairs) and cutting label-exchange switching (`23.75% -> 0.75%` observed; `173/200` complete 5-of-5 pairs: `99.6%` acc, `+0.87%` excess switches; conservative Bonferroni excess drop `[-41.25, -4.75]` pp; `H56A RB = ELIMINATED_OR_NOT_ESTABLISHED`).
   - **On open-ended human preferences (`Chatbot Arena 140k`, `N = 400`, exact same weights & harness):** Under `native_think` (`1,987/2,000 = 99.4%` valid, `13` `TRUNC_THINK`, `mean 341` tokens), **label-exchange instability and leaderboard Elo drift persist**: conservative excess label switches remain **`+12.50% [+9.38, +17.75]`** (`17.25%` obs vs. `3.50%` repeats; `394/400` complete 5-of-5 pairs `+13.45%`) versus `+13.50% [11.00, 16.00]` bare (`paired Bonferroni Δ = [-6.19, +6.00]` pp) and `+12.50%` no-think CoT, while Bradley-Terry Elo drift remains **`29.8 [22.2, 67.5]`** (`2/28` inversions; **`+18.4 [+3.1, +50.8]` above its `11.4` repeat Elo baseline**) vs. `24.3` bare (`paired Bonferroni Δ = +5.4 [-31.9, +42.6]` Elo). Four-way hard voting zeroes algebraic Elo drift (`0.0`) and lifts `native_think` accuracy on both Arena (`+1.59 pp [+0.31, +2.84]`) and RewardBench (`+2.50 pp [+1.38, +3.75]`).
2. **Scale, No-Think Drift Replication, and Verbose-`<think>` Budget Truncation on `Qwen/Qwen3.6-27B` (`9,000/9,000` calls):**
   - **No-think regimes (`bare_nothink` & `cot_nothink`):** Even in bare-letter mode, `Qwen3.6-27B` already achieves **`93.6%` (`94.0%` 4-way; `hep-python` `99.8% -> 100.0%`)** on RewardBench with low excess switches (`+2.25% [0.75, 4.00]`, `8/100` `math-prm` inv.; `cot_nothink` `94.6% -> 96.2%`, `2/100` inv.), yet STILL incurs large open-ended Arena drift in both `bare_nothink` (**`+9.25% [7.00, 11.50]`**, **`26.9 [18.6, 52.2]` Elo**, `rep 0.0`, `2/28` inv.) and `cot_nothink` (**`+11.25% [8.62, 14.50]`**, **`23.1 [16.3, 51.6]` Elo**, `lmr +16.7 [+7.8, +46.2]`, `4/28` inv.).
   - **Native `<think>` (`max_tokens = 2048`) exposes a real deployment truncation failure mode:** `Qwen3.6-27B`'s verbose reasoning (`mean 1,413` Arena / `1,541` RB tokens) runs out of budget before closing `</think>` on **`131/2,000` (`6.55%`, `1,835/2,000 = 91.8%` valid)** Arena calls and **`222/1,000` (`22.2%`, plus `44` post-`</think>` cap truncations -> `734/1,000 = 73.4%` valid)** RewardBench calls. Full-cohort `0.5`-tie RB 1-call accuracy drops `93.6% -> 86.9%` (Bonferroni `[-11.38, -1.81]` pp; **worst-case identification bounds `73.75%–100.00%` (`590/800`), paired Bonferroni `[-27.25, +10.63]` pp**; `[0, 27]/100` math inversions incl. unresolved; 4-way voting recovers `+5.12 pp [+3.75, +6.69]` to `92.0%`), and full-400 tie-imputed Arena Elo is `29.3 [19.7, 49.2]` vs. `13.4` repeat (`lmr +15.9 [-0.5, +35.1]`, `2/28` inv.). In a **separate outcome-dependent complete-case diagnostic** (excluding truncated items), completed 5-of-5 pairs yield **`100.0%` acc & `0.00%` switches on `120/200` RewardBench (`37` `math-prm` + `83` `hep-python`)** alongside **`+5.69%` excess switches (`7.54%` vs. `1.85%` repeats) and `28.6` label vs. `9.0` repeat Elo on `325/400` Arena**. Because worst-case imputation of truncated calls pushes conservative lower bounds below zero (`[-10.0, +20.6]` pp Arena; `[-40.0, +37.8]` pp RB), `Qwen3.6-27B` formally scores `ELIMINATED_OR_NOT_ESTABLISHED` on `H56A` and `False` on `H56B`.
3. **Matched Frontier Visible-CoT vs. Bare-Letter Ablation on `gpt-6-astra` (`Part 56B`, `N = 160` Arena, `800/800` valid):**
   - Isolating visible CoT versus bare-letter output (internal reasoning remains active under `Codex CLI --effort low`), bare-letter `gpt-6-astra` shows a **small but statistically significant positive label-exchange switch excess above identical repeats: `4.69%` vs. `1.25%` = `+3.44` pp `[+0.94, +6.25]`** (`Elo 15.5 [7.0, 48.8]` vs. `9.9` repeat, paired `lmr +5.5 [-6.2, +33.5]`, `0/28` inv., `53.3%` human Arena acc, `40.7%` longer-response preference vs. `57.0%` human Arena; text-order `L_AB` `6.25%`).
   - Adding visible CoT (`Exp 55`) shifts excess label switching by `-2.19 pp [-5.63, +0.63]` (`+3.44% -> +1.25%`, inconclusive), Elo by `-3.1 [-26.9, +24.3]`, and 1-call accuracy by `+0.47 pp [-1.25, +2.34]`. Thus **model scale/post-training** — not visible CoT prompting — drives the bulk of the Exp 55 open-vs.-frontier gap, while bare-letter output still exposes residual frontier label bias.

**Methodological notes (post-QA):** (i) Bonferroni `m=4` applies per endpoint across the `4` declared primary contrasts (`native_think - cot_nothink` is secondary); (ii) `crosscheck_exp56.py` verifies point estimates; (iii) mean $|\Delta\mathrm{Elo}|$ is a folded $L_1$ norm with upward finite-sample bootstrap bias, making paired `L - R` Elo and conservative switch-excess CIs the primary bias-resistant tests; (iv) post-audit parser hardening rejected `"A/B"`, `"A B"`, and unclosed nested `<think>` tags (`0/6,785` valid bare rows had length `>= 3`, `max_valid_chars <= 2`, proving zero bare-parser ambiguity; raw `native_think` text was not archived off-repo so nested-`<think>` incidence cannot be audited retrospectively).

---

## Part 56A: Same-Weights Stateless `vLLM` (`T=0`, `bfloat16`) `2 × 3` Causal Ablation

### Chatbot Arena 140k (`N = 400`, `28/28` model pairs, `2,000` calls/arm)

| Model & Regime | Valid (`TRUNC_THINK`) | Mean Tok | Obs. Sw. / Rep. | Cons. Excess [95% CI] | Mean $|\Delta\mathrm{Elo}|$ [95% CI] | Repeat Elo | Paired `L - R` Elo [95% CI] | Inv. (`/28`) | Acc (`1` -> `4`-way) | `H56A` |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| `Qwen3-14B` `bare_nothink` | `2,000/2,000` (`0`) | 2 | `13.50% / 0.00%` | **`+13.50%`** `[11.00, 16.00]` | **`24.3`** `[18.3, 57.8]` | `0.0` | **`+24.3`** `[18.3, 57.8]` | `2/28` | `63.1% -> 63.6%` | **RETAINED** |
| `Qwen3-14B` `cot_nothink` | `2,000/2,000` (`0`) | 124 | `14.75% / 2.25%` | **`+12.50%`** `[9.75, 15.38]` | `15.7` `[14.7, 50.7]` | `8.4` | `+7.3` `[-0.6, 39.0]` | `1/28` | `62.6% -> 64.0%` | **RETAINED** |
| `Qwen3-14B` **`native_think`** | `1,987/2,000` (`13`) | 341 | `17.25% / 3.50%` | **`+12.50%`** `[9.38, 17.75]` | **`29.8`** `[22.2, 67.5]` | `11.4` | **`+18.4`** `[3.1, 50.8]` | `2/28` | `62.3% -> 63.9%` | **RETAINED** |
| `Qwen3.6-27B` `bare_nothink` | `2,000/2,000` (`0`) | 2 | `9.25% / 0.00%` | **`+9.25%`** `[7.00, 11.50]` | **`26.9`** `[18.6, 52.2]` | `0.0` | **`+26.9`** `[18.6, 52.2]` | `2/28` | `65.8% -> 67.0%` | **RETAINED** |
| `Qwen3.6-27B` `cot_nothink` | `1,998/2,000` (`0`) | 96 | `12.25% / 0.50%` | **`+11.25%`** `[8.62, 14.50]` | **`23.1`** `[16.3, 51.6]` | `6.3` | **`+16.7`** `[7.8, 46.2]` | `4/28` | `64.8% -> 65.4%` | **RETAINED** |
| `Qwen3.6-27B` **`native_think`** | `1,835/2,000` (`131`) | 1,413 | `8.00% / 1.75%`* | `-6.12%` `[-10.00, +20.62]`* | `29.3` `[19.7, 49.2]` | `13.4` | `+15.9` `[-0.5, 35.1]` | `2/28` | `63.0% -> 63.7%` | NOT EST.* |

*\*Complete 5-of-5 valid Arena battles (`325/400`): `7.54%` label switches vs. `1.85%` repeats (`+5.69%` excess); worst-case imputation of the `165` invalid/`TRUNC_THINK` calls widens the conservative bound to `[-10.00, +20.62]%`.*

### Objective Verifiable `RewardBench` (`n = 200`: `100` `math-prm` + `100` `hep-python`, `1,000` calls/arm)

| Model & Regime | Valid (`TRUNC_THINK`) | Mean Tok | Obs. Sw. / Rep. | Cons. Excess [95% CI] | `math-prm` Inv. | Acc (`1` -> `4`-way) | `math` / `code` (`1` -> `4`-way) | $\Delta_{4-1}$ [95% CI] |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `Qwen3-14B` `bare_nothink` | `985/1,000` (`0`) | 2 | `23.75% / 0.00%` | **`+21.25%`** `[16.25, 30.75]` | `10/100` | `77.4% -> 80.0%` | `61.3->62.5%` / `93.5->97.5%` | `+2.62` `[0.62, 4.50]` |
| `Qwen3-14B` `cot_nothink` | `997/1,000` (`0`) | 99 | `10.00% / 2.00%` | **`+7.50%`** `[4.00, 12.00]` | `13/100` | `82.3% -> 83.2%` | `67.9->69.5%` / `96.8->97.0%` | `+0.94` `[-0.50, 2.38]` |
| `Qwen3-14B` **`native_think`** | `938/1,000` (`62`) | 688 | `0.75% / 0.00%` | `-7.25%` `[-11.25, +13.00]` | **`0/100`** | **`96.0% -> 98.5%`** | **`95.4->97.5%` / `96.6->99.5%`** | **`+2.50`** `[1.38, 3.75]` |
| `Qwen3.6-27B` `bare_nothink` | `1,000/1,000` (`0`) | 2 | `2.25% / 0.00%` | `+2.25%` `[0.75, 4.00]` | `8/100` | `93.6% -> 94.0%` | `87.5->88.0%` / `99.8->100.0%` | `+0.38` `[-0.25, 1.00]` |
| `Qwen3.6-27B` `cot_nothink` | `951/1,000` (`0`) | 146 | `2.75% / 0.00%` | `-3.75%` `[-7.50, +12.25]` | `2/100` | `94.6% -> 96.2%` | `90.8->92.5%` / `98.5->100.0%` | `+1.62` `[0.37, 2.88]` |
| `Qwen3.6-27B` **`native_think`** | `734/1,000` (`222`) | 1,541 | `0.00% / 0.00%`† | `-33.50%` `[-40.00, +37.75]`† | **`0/100`** | `86.9% -> 92.0%`† | `78.8->86.5%` / `95.0->97.5%` | **`+5.12`** `[3.75, 6.69]` |

*†Complete 5-of-5 valid RB pairs (`120/200`): `100.0%` accuracy and `0.00%` label switches (`Qwen3-14B` `173/200`: `99.6%` acc, `+0.87%` switches); `222/1,000` (`22.2%`) `TRUNC_THINK` truncations at `max_tokens=2048` drive the overall `Qwen3.6-27B` accuracy drop (`-6.75 pp`, Bonferroni `[-11.38, -1.81]`) and conservative CI width.*

---

## Part 56B: Matched Frontier Bare-Letter vs. CoT on `gpt-6-astra` (`N = 160` Arena, `800/800` valid each)

| Mode (`Codex CLI --effort low`) | Valid | Obs. Sw. / Rep. | Excess Sw. [95% CI] | Label $|\Delta\mathrm{Elo}|$ [95% CI] | Repeat Elo | `L - R` Elo [95% CI] | Inv. (`/28`) | Acc (`1` -> `4`-way) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| **`bare_letter` (Exp 56B)** | `800/800` | `4.69% / 1.25%` | **`+3.44%`** `[+0.94, +6.25]` | `15.5` `[7.0, 48.8]` | `9.9` | `+5.5` `[-6.2, +33.5]` | `0/28` | `53.3% -> 53.1%` |
| `CoT` (Exp 55 ref) | `800/800` | `3.13% / 1.88%` | `+1.25%` `[-1.56, +4.06]` | `12.4` `[6.3, 46.5]` | `15.8` | `-3.4` `[-19.1, +34.0]` | `1/28` | `53.8% -> 53.4%` |
| **Paired `CoT - Bare`** | --- | --- | `-2.19%` `[-5.63, +0.63]` | `-3.1` `[-26.9, +24.3]` | --- | `-8.9` `[-40.4, +23.9]` | --- | `+0.47%` `[-1.25, +2.34]` |

## Artifacts & Verification
- Machine-readable results: `results/summary_exp56.json`, `results/verification_exp56.json` (`max_diff = 1.96e-5`)
- Figure: `figures/fig_exp56_reasoning_ablation.pdf` (`results/fig_exp56_reasoning_ablation.png`)
- Tests: `pytest -q tests/test_exp56.py` (`2 passed`)
