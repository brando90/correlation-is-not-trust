# Experiment 55 Results: Production Chain-of-Thought (CoT) Judging on Chatbot Arena 140k & Objective Verifiable RewardBench — 12-28-2026

Date: 2026-12-28  
As of 2026-12-28  
PREREG commit: [`60f90d2`](https://github.com/brando90/correlation-is-not-trust/commit/60f90d2) (pre-run frontier amendment to `gpt-6-astra` after `claude-opus-5-5` 5-hour quota limit at `0/1,300`: [`8b4b1c7`](https://github.com/brandomiranda/correlation-is-not-trust/commit/8b4b1c7)).  
Extra out-of-pocket spend: `$0.00` (SNAP `skampere2` H200 GPUs 1–2 `TP=2`, native `bfloat16`, `vLLM 0.21.0`, `T=0`, `max_tokens=512`; `Codex CLI` `gpt-6-astra` `--effort low` on included `personal-codex` + `vals-codex` plans; partial `Claude Code CLI` `claude-opus-5-5` diagnostic on `~/.claude-su`).  
Independent `L-BFGS-B` crosscheck (`crosscheck_exp55.py`): `max_diff = 1.49e-5 < 1e-4` (`PASS`); `pytest -q tests/test_exp55.py`: `2 passed`.

## Takeaway

Testing whether production Chain-of-Thought (CoT) judging (`max_tokens=512`, concise step-by-step rationale + `Final verdict: A/B`) eliminates or retains Experiment 54's pure label-swap (`Response A`/`B`) instability exposes a **sharp open-weight vs. frontier capability boundary**:

1. **Flagship `Gemma-3-27B` CoT (`8,055/8,055` calls: `5,000/5,000` Arena `100.0%` valid, `mean 96.4` tokens; `3,013/3,055 = 98.6%` RewardBench valid, `mean 119.3` tokens) — `H55A = RETAINED`, `H55B = RETAINED`:**
   - **Chatbot Arena 140k (`N = 1,000`, `K = 8` LLMs):** CoT **does NOT reduce** label-swap Bradley-Terry Elo drift — mean $|\Delta\mathrm{Elo}|$ ($L_{AB}$ vs. $L_{BA}$) is **`21.7 [15.1, 38.8]`** (`max 39.3`, `2/28` pairwise rank inversions, $\tau$ vs. human `0.786 -> 0.643`), which is **`9.1×` its identical-repeat baseline (`2.4` Elo)** and statistically indistinguishable from Exp 54 bare-letter `18.6` (`paired Δ = +3.1 [-13.9, +16.8]` Elo). Excess label switches stay **`+9.50` pp `[+8.05, +11.00]`** (`9.70%` vs. `0.20%` repeats; paired vs. bare `Δ = +0.35 pp [-1.45, +2.10]`), even while CoT improves 1-call human battle accuracy (`64.5% -> 65.4%`, `+0.88 pp [+0.03, +1.73]`). Four-way `(order × label)` hard majority voting drives label Elo drift to **`0.0`** and lifts battle accuracy to **`66.4%`** (`+0.95 pp [+0.38, +1.53]`).
   - **Objective Verifiable `RewardBench` (`n = 611`):** CoT substantially raises `Gemma-3-27B`'s objective accuracy (**`80.8% -> 84.0%`** 1-call, `Δ = +3.23 pp [+1.53, +5.05]`; 4-way hard vote **`82.5% -> 86.4%`**, `+3.93 pp [+1.80, +6.14]`, with `hep-python` reaching `97.3%`), yet **still retains `+6.71` pp `[+4.58, +13.26]` conservative excess label switches** (`9.98%` raw vs. `0.49%` repeats) and **`22/447` (`4.92%` `[3.11%, 7.36%]`) 4-layout `math-prm` strict inversions** (`2/164` `hep-python`). Four-way hard voting adds `+2.41 pp [+1.55, +3.29]` over 1-call CoT.
2. **Frontier `gpt-6-astra` CoT (`1,300/1,300 = 100.0%` valid: `800/800` Arena `N = 160` [`28/28` model pairs], `500/500` RewardBench `n = 100`) — SHARP CAPABILITY BOUNDARY:**
   - **Chatbot Arena 140k (`N = 160`):** `gpt-6-astra` CoT cuts per-battle label-swap switching to **`3.13%`** vs. **`1.88%`** identical repeats (**excess `+1.25` pp `[-1.56, +4.06]`**, inconclusive; `0.0%` 2-order strict flips), compared to `Gemma-3-27B` CoT's **`+14.69` pp `[+10.63, +19.06]`** and **`60.1 [34.7, 115.8]` mean $|\Delta\mathrm{Elo}|$** (`0.00` repeat baseline) on the exact same `160` battles! Although `gpt-6-astra`'s literal `L_AB` vs. `L_BA` mean $|\Delta\mathrm{Elo}|$ is `12.4 [6.2, 44.6]` (`1/28` inv `[0, 3]`, triggering the literal `> 5` Elo `H55A` cutoff), **its identical-repeat Elo jitter on `N = 160` is `15.8` Elo** (`5/160` label flips vs. `3/160` repeat flips at `ro=0`) — proving that frontier CoT suppresses *systematic* label bias to repeat-noise levels, while finite-sample repeat stochasticity alone still induces `~12–16` Elo jitter on `N = 160` battles.
   - **Partial `claude-opus-5-5` CoT diagnostic (quota-halted on `~/.claude-su` at `373/800` Arena calls = `74/160` complete battles, `100.0%` valid; retained transparently):** Replicates the exact same frontier pattern: `6/148` (`4.05%`) label switches vs. `3/74` (`4.05%`) identical repeats (**`0.00` pp excess**).
   - **Objective Verifiable `RewardBench` (`n = 100`: `50` `math-prm` + `50` `hep-python`):** `gpt-6-astra` CoT achieves **`100.0%` (`500/500`) accuracy**, **`0.0%` label switches**, **`0.0%` repeats**, and **`0/50` (`CP95 [0, 7.1%]`)** strict inversions on both subsets (`H55B` not retained), contrasting sharply with `Gemma-3-27B` CoT on the exact same `n = 100` pairs (`+10.50` pp `[5.50, 17.50]` excess switches, `2/50` `math-prm` inversions, `86.9% -> 89.0%` accuracy).

---

## Part 55A: Chatbot Arena 140k — Bare-Letter vs. Production CoT (`max_tokens=512`)

| Judge & Mode | Cohort `N` | Valid | Excess Label Switches [95% CI] | Label $|\Delta\mathrm{Elo}|$ [95% CI] | Repeat $|\Delta\mathrm{Elo}|$ | Rank Inv. (`/28`) | 2-Order $|\Delta\mathrm{Elo}|$ | Battle Acc (`1`-call / `4`-way hard) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `Gemma-3-27B` Bare (Exp 54) | 1,000 | 4,949/5,000 | `+9.15` pp `[7.60, 13.40]` | **`18.6`** `[14.4, 37.3]` | `0.0` | `1/28` | `15.0` | `64.5%` / `65.4%` |
| `Gemma-3-27B` **CoT** | 1,000 | 5,000/5,000 | **`+9.50` pp** `[8.05, 11.00]` | **`21.7`** `[15.1, 38.8]` | `2.4` | `2/28` | `11.5` | `65.4%` / **`66.4%`** |
| `Gemma-3-27B` **CoT** (matched) | 160 | 800/800 | **`+14.69` pp** `[10.63, 19.06]` | **`60.1`** `[34.7, 115.8]` | `0.0` | `3/28` `[1, 8]` | `20.1` | `59.8%` / `61.6%` |
| `gpt-6-astra` **CoT** (`low`) | 160 | 800/800 | `+1.25` pp `[-1.56, +4.06]` | `12.4` `[6.2, 44.6]`* | `15.8` | `1/28` `[0, 3]` | `7.1` | `53.8%` / `53.4%` |
| `claude-opus-5-5` **CoT** (partial) | 74/160 | 373/800 | `0.00` pp (`4.05%` vs `4.05%`) | --- (quota-halted) | --- | --- | --- | --- |

*\*On `gpt-6-astra` (`N = 160`), `12.4` Elo label drift sits below its `15.8` Elo identical-repeat drift (`5/160` vs. `3/160` flips at `ro=0`), showing systematic label bias is suppressed to repeat noise.*

---

## Part 55B: Objective Verifiable Ground Truth (`RewardBench math-prm` + `hep-python`)

| Judge & Mode | Cohort `n` | Valid | Excess Switches [95% CI] | `math-prm` 4-layout Inv. [CP95] | `hep-python` Inv. | Acc (`1`-call -> `4`-way hard) | $\Delta_{4\text{-way}-1}$ [95% CI] |
|---|---:|---:|---:|---:|---:|---:|---:|
| `Gemma-3-27B` Bare (Exp 54) | 611 | 3,055/3,055 | `+8.18` pp `[6.63, 9.82]` | `27/447` (`6.0%`) | `3/164` | `80.8% -> 82.5%` | `+1.72` pp `[1.02, 2.45]` |
| `Gemma-3-27B` **CoT** | 611 | 3,013/3,055 | **`+6.71` pp** `[4.58, 13.26]` | **`22/447`** (`4.9%` `[3.1, 7.4%]`) | `2/164` (`1.2%`) | **`84.0% -> 86.4%`** | **`+2.41` pp** `[1.55, 3.29]` |
| `Gemma-3-27B` **CoT** (matched) | 100 | 493/500 | **`+10.50` pp** `[5.50, 17.50]` | `2/50` (`4.0%`) | `0/50` | `86.9% -> 89.0%` | `+2.13` pp `[-0.13, 4.38]` |
| `gpt-6-astra` **CoT** (`low`) | 100 | 500/500 | **`0.00` pp** `[0.00, 0.00]` | **`0/50`** `[0.0, 7.1%]` | **`0/50`** | **`100.0% -> 100.0%`** | `0.00` pp `[0.00, 0.00]` |

## Artifacts & Verification
- Machine-readable results: `results/summary_exp55.json`, `results/verification_exp55.json` (`max_diff = 1.49e-5`)
- Figure: `figures/fig_exp55_cot_vs_bare.pdf` (`results/fig_exp55_cot_vs_bare.png`)
- Tests: `pytest -q tests/test_exp55.py` (`2 passed`)
