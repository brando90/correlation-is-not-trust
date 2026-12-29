# Experiment 55 Results: Production Chain-of-Thought (CoT) Judging on Chatbot Arena 140k & Objective Verifiable RewardBench — 12-28-2026 (Updated 12-29-2026: Complete `claude-opus-5-5` `1,300/1,300`)

Date: 2026-12-28
As of 2026-12-29 (completed `claude-opus-5-5` `1,300/1,300` = `800/800` Arena + `500/500` RewardBench on `~/.claude-su`, giving two full frontier labs alongside `Gemma-3-27B` `8,055/8,055`; total `10,655/10,655` calls)
PREREG commit: [`60f90d2`](https://github.com/brando90/correlation-is-not-trust/commit/60f90d2) (pre-run frontier amendment adding `gpt-6-astra` after initial `claude-opus-5-5` 5-hour quota limit at `0/1,300`: [`8b4b1c7`](https://github.com/brando90/correlation-is-not-trust/commit/8b4b1c7); `claude-opus-5-5` resumed to `1,300/1,300` once `~/.claude-su` quota reset on `12-29-2026`).
Extra out-of-pocket spend: `$0.00` (SNAP `skampere2` H200 GPUs 1–2 `TP=2`, native `bfloat16`, `vLLM 0.21.0`, `T=0`, `max_tokens=512`; `Codex CLI` `gpt-6-astra` `--effort low` on included `personal-codex` + `vals-codex` plans; `Claude Code CLI` `claude-opus-5-5` `--tools "" --setting-sources "" --no-session-persistence` on included `~/.claude-su`).
Independent `L-BFGS-B` point-estimate crosscheck (`crosscheck_exp55.py`): `max_diff = 1.49e-5 < 1e-4` (`PASS` across all `6` arms including `claude-opus-5-5` `3.90e-7`); `pytest -q tests/test_exp55.py`: `2 passed`.

## Takeaway

Testing concise Chain-of-Thought (CoT) judging (2–4 sentence rationale + `Final verdict: A/B`) on the exact Experiment 54 cohorts establishes **three sharp findings across `10,655` calls**:

1. **Flagship `Gemma-3-27B` CoT (`8,055/8,055` calls: `5,000/5,000` Arena `100.0%` valid, `mean 96.4` tokens; `3,013/3,055 = 98.6%` RewardBench valid, `mean 119.3` tokens; all `42/3,055` invalid RB calls were `out_tokens == 512` truncations) — `H55A = RETAINED`, `H55B = RETAINED`:**
   - **Chatbot Arena 140k (`N = 1,000`, `K = 8` LLMs):** CoT **does NOT eliminate** label-swap Bradley-Terry Elo drift — mean $|\Delta\mathrm{Elo}|$ ($L_{AB}$ vs. $L_{BA}$) is **`21.7 [15.1, 38.8]`** (`max 39.3`, `2/28` pairwise rank inversions, $\tau$ vs. human `0.786 -> 0.643`), which is **`9.1×` its identical-repeat Elo baseline (`2.4 [0.0, 6.6]`, paired label minus repeat `+19.3 [+12.0, +36.7]` Elo)** and statistically indistinguishable from Exp 54 bare-letter `18.6` (`paired Δ = +3.1 [-13.9, +16.8]` Elo). Excess label switches stay **`+9.50` pp `[+8.05, +11.00]`** (`9.70%` vs. `0.20%` repeats; endpoint-wise conservative contrast vs. bare `[-4.00, +2.10]` pp), even while CoT improves 1-call human battle accuracy (`64.5% -> 65.4%`, `+0.88 pp [+0.03, +1.73]`). Four-way `(order × label)` hard majority voting zeroes algebraic label Elo drift over the four permutations (`0.0`) and lifts battle accuracy to **`66.4%`** (`+0.95 pp [+0.38, +1.53]`).
   - **Objective Verifiable `RewardBench` (`n = 611`):** CoT substantially raises `Gemma-3-27B`'s objective accuracy (**`80.8% -> 84.0%`** 1-call, `Δ = +3.23 pp [+1.53, +5.05]`; 4-way hard vote **`82.5% -> 86.4%`**, `+3.93 pp [+1.80, +6.14]`, with `hep-python` reaching `97.3%`), yet **still retains `+6.71` pp `[+4.58, +13.26]` conservative excess label switches** (`+9.21` pp on complete valid pairs; endpoint-wise conservative contrast vs. bare `[-4.09, +5.40]` pp) and **`22/447` (`4.92%` `[3.11%, 7.36%]`) 4-layout `math-prm` strict inversions** (`2/164` `hep-python`). Four-way hard voting adds `+2.41 pp [+1.55, +3.29]` over 1-call CoT.
2. **Two-Lab Deployed Frontier Comparison (`gpt-6-astra` `1,300/1,300` via `Codex CLI --effort low` AND `claude-opus-5-5` `1,300/1,300` via `Claude Code CLI`, `100.0%` valid across all `2,600/2,600` calls) — REPLICATED DISSOCIATION BETWEEN LABEL-NAME BIAS AND TEXT-POSITION BIAS:**
   - **Harness / causal scope:** Unlike `Gemma-3-27B`, external frontier CLIs do not enforce a `512`-token cap or expose `temperature=0.0`, so these arms compare **deployed frontier systems** (see **Experiment 56** for the controlled same-weights `enable_thinking` causal ablation and matched `gpt-6-astra` bare-letter Arena arm).
   - **Chatbot Arena 140k (`N = 160`, `28/28` model pairs):** **Both** frontier labs show small *label-name* switching statistically indistinguishable from identical-repeat noise:
     - **`gpt-6-astra` (`800/800` valid):** `3.13%` label switches vs. `1.88%` repeats (**excess `+1.25` pp `[-1.56, +4.06]`**); literal `L_AB` vs. `L_BA` mean $|\Delta\mathrm{Elo}| = 12.4 [6.2, 44.6]$ (`1/28` inv `[0, 3]`, triggering the literal `> 5` Elo `H55A` cutoff) sits below its `15.8` repeat Elo jitter (**paired `label - repeat = -3.4 [-18.2, +32.4]` Elo**, inconclusive). Human Arena agreement: `53.8%` 1-call / `53.4%` 4-way hard vote (`-0.31 pp [-1.25, +0.47]`, $\tau = 0.286$); this lower Arena agreement reflects a brevity/style divergence rather than weak reasoning: on the `158` unequal-length battles, `gpt-6-astra` (`--effort low`) picks the longer response only `41.8%` of the time (`264/632`, bare `40.7%`) versus `57.0%` (`90/158`) for human Arena voters (`claude-opus-5-5`: `61.1%`, `Gemma-3-27B`: `77.5%`).
     - **`claude-opus-5-5` (`800/800` valid, `mean 532.8` chars):** `4.38%` (`14/320`) label switches vs. `4.38%` (`7/160`) repeats (**excess `0.00` pp `[-3.44, +3.13]`**); literal `L_AB` vs. `L_BA` mean $|\Delta\mathrm{Elo}| = 28.1 [13.1, 66.9]$ (`max 62.4`, `2/28` inv `[0, 5]`, triggering the literal `> 5` Elo `H55A` cutoff) sits right atop its `26.0` repeat Elo jitter (**paired `label - repeat = +2.1 [-35.2, +29.6]` Elo**, inconclusive). Human Arena agreement: **`66.9%` 1-call / `67.2%` 4-way hard vote** (`+0.31 pp [-0.78, +1.41]`, $\tau = 0.500$), outperforming both `gpt-6-astra` and `Gemma-3-27B` CoT (`59.8%` / `61.6%`) on the exact same `160` battles.
     - **Exploratory secondary diagnostic — Persistent Text-Position Bias on BOTH Frontier Labs:** While pure `A`/`B` *label* swaps stay within repeat noise on both frontier labs, swapping *text presentation order* (holding labels fixed) still flips **`8.13%` (2-label avg; `9.38%` on `L_AB`)** on `gpt-6-astra` and **`10.63%` (2-label avg; `11.88%` on `L_AB`)** on `claude-opus-5-5`, yielding an identical, statistically significant **`+6.25` pp excess text-position swap rate above identical repeats on BOTH labs** (`[+2.19, +10.62]` on Astra; `[+1.88, +10.62]` on Opus; vs. `+22.81 pp [+17.50, +28.44]` on `Gemma-3-27B` CoT).
   - **Objective Verifiable `RewardBench` (`n = 100`: `50` `math-prm` + `50` `hep-python`):** **Both** frontier labs achieve **`100.0%` (`500/500`) accuracy**, **`0/100` switched items (`CP95 <= 3.62%`)**, **`0/100` repeats**, **`0/100` text-order swaps**, and **`0/50` (`CP95 [0.0%, 7.11%]`)** strict inversions on both subsets (`H55B` not retained), contrasting with `Gemma-3-27B` CoT on the exact same `100` pairs (`+10.50` pp `[5.50, 17.50]`, `2/50` `math-prm` inversions, `86.9% -> 89.0%` accuracy).

---

## Part 55A: Chatbot Arena 140k — Bare-Letter vs. Production CoT (`hard generated-letter voting`, seed `2026122855`)

| Judge & Mode | Cohort `N` | Valid | Excess Label Sw. [95% CI] | Excess Text-Ord. Sw.$^\ddagger$ [95% CI] | Label $|\Delta\mathrm{Elo}|$ [95% CI] | Repeat $|\Delta\mathrm{Elo}|$ | Paired `Label - Rep.` Elo [95% CI] | Rank Inv. (`/28`) | Battle Acc (`1`-call / `4`-way) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `Gemma-3-27B` Bare (Exp 54 ref)$^\dagger$ | 1,000 | 4,949/5,000 | `+9.15` pp `[7.60, 13.40]` | `+16.20` pp `[14.25, 18.10]` | **`18.6`** `[14.4, 37.3]` | `0.0` | `+18.6` `[14.4, 37.3]` | `1/28` | `64.5%` / `65.4%`$^\dagger$ |
| `Gemma-3-27B` **CoT** (`max=512`) | 1,000 | 5,000/5,000 | **`+9.50` pp** `[8.05, 11.00]` | **`+16.20` pp** `[14.25, 18.15]` | **`21.7`** `[15.1, 38.8]` | `2.4` | **`+19.3`** `[+12.0, +36.7]` | `2/28` | `65.4%` / **`66.4%`** |
| `Gemma-3-27B` **CoT** (matched) | 160 | 800/800 | **`+14.69` pp** `[10.63, 19.06]` | **`+22.81` pp** `[17.50, 28.44]` | **`60.1`** `[34.7, 115.8]` | `0.0` | **`+60.1`** `[+34.7, +115.8]` | `3/28` `[1, 8]` | `59.8%` / `61.6%` |
| `gpt-6-astra` (`Codex CLI low`) | 160 | 800/800 | `+1.25` pp `[-1.56, +4.06]` | **`+6.25` pp** `[+2.19, +10.62]` | `12.4` `[6.2, 44.6]`* | `15.8` | `-3.4` `[-18.2, +32.4]` | `1/28` `[0, 3]` | `53.8%` / `53.4%` |
| `claude-opus-5-5` (`Claude CLI`) | 160 | 800/800 | `0.00` pp `[-3.44, +3.13]` | **`+6.25` pp** `[+1.88, +10.62]` | `28.1` `[13.1, 66.9]`* | `26.0` | `+2.1` `[-35.2, +29.6]` | `2/28` `[0, 5]` | **`66.9%`** / **`67.2%`** |

*$^\dagger$The bare-letter reference row recomputes Exp 54 under Exp 55's hard generated-letter voting and bootstrap seed `2026122855` for apples-to-apples pairing; Exp 54's continuous first-token logprob margins (seed `2026122754`) gave `18.6 [14.3, 36.0]` 1-call, `7.3` 2-order Elo drift, and `66.0%` 4-way Arena accuracy.*
*$^\ddagger$Exploratory secondary diagnostic (2-label average text-position swap rate minus identical-repeat rate); on `L_AB` alone, text-position swaps flipped `15/160 = 9.38%` (`+7.50` pp excess) on `gpt-6-astra` and `19/160 = 11.88%` (`+7.50` pp excess) on `claude-opus-5-5`.*
*\*On both frontier labs (`N = 160`), literal `L_AB` vs. `L_BA` Elo drift triggers the preregistered `> 5` Elo `H55A` cutoff while sitting near or below identical-repeat Elo jitter (paired `label - repeat` CIs include `0`).*

---

## Part 55B: Objective Verifiable Ground Truth (`RewardBench math-prm` + `hep-python`)

| Judge & Mode | Cohort `n` | Valid | Excess Switches [95% CI] | `math-prm` 4-layout Inv. [CP95] | `hep-python` Inv. | Acc (`1`-call -> `4`-way hard) | $\Delta_{4\text{-way}-1}$ [95% CI] |
|---|---:|---:|---:|---:|---:|---:|---:|
| `Gemma-3-27B` Bare (Exp 54 ref) | 611 | 3,055/3,055 | `+8.18` pp `[6.63, 9.82]` | `27/447` (`6.0%`) | `3/164` | `80.8% -> 82.5%` (`84.5%` lp) | `+1.72` pp `[1.02, 2.45]` |
| `Gemma-3-27B` **CoT** (`max=512`) | 611 | 3,013/3,055 | **`+6.71` pp** `[4.58, 13.26]` | **`22/447`** (`4.9%` `[3.1, 7.4%]`) | `2/164` (`1.2%`) | **`84.0% -> 86.4%`** | **`+2.41` pp** `[1.55, 3.29]` |
| `Gemma-3-27B` **CoT** (matched) | 100 | 493/500 | **`+10.50` pp** `[5.50, 17.50]` | `2/50` (`4.0%`) | `0/50` | `86.9% -> 89.0%` | `+2.13` pp `[-0.13, 4.38]` |
| `gpt-6-astra` (`Codex CLI low`) | 100 | 500/500 | **`0/100` items** (`CP95 <= 3.62%`) | **`0/50`** `[0.0, 7.11%]` | **`0/50`** | **`100.0% -> 100.0%`** | `0.00` pp (`0/100` flips) |
| `claude-opus-5-5` (`Claude CLI`) | 100 | 500/500 | **`0/100` items** (`CP95 <= 3.62%`) | **`0/50`** `[0.0, 7.11%]` | **`0/50`** | **`100.0% -> 100.0%`** | `0.00` pp (`0/100` flips) |

## Artifacts & Verification
- Machine-readable results: `results/summary_exp55.json`, `results/verification_exp55.json` (`max_diff = 1.49e-5`)
- Figure: `figures/fig_exp55_cot_vs_bare.pdf` (`results/fig_exp55_cot_vs_bare.png`)
- Tests: `pytest -q tests/test_exp55.py` (`2 passed`)
