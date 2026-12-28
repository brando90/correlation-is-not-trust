# Experiment 55 Results: Production Chain-of-Thought (CoT) Judging on Chatbot Arena 140k & Objective Verifiable RewardBench — 12-28-2026

Date: 2026-12-28
As of 2026-12-28
PREREG commit: [`60f90d2`](https://github.com/brando90/correlation-is-not-trust/commit/60f90d2) (pre-run frontier amendment to `gpt-6-astra` after `claude-opus-5-5` 5-hour quota limit at `0/1,300`: [`8b4b1c7`](https://github.com/brando90/correlation-is-not-trust/commit/8b4b1c7); note frozen `PREREG.md` lines 25 and 30 still contained unreplaced `claude-opus-5-5` labels from that pre-run edit).
Extra out-of-pocket spend: `$0.00` (SNAP `skampere2` H200 GPUs 1–2 `TP=2`, native `bfloat16`, `vLLM 0.21.0`, `T=0`, `max_tokens=512`; `Codex CLI` `gpt-6-astra` `--effort low` on included `personal-codex` + `vals-codex` plans; partial `Claude Code CLI` `claude-opus-5-5` diagnostic on `~/.claude-su`).
Independent `L-BFGS-B` crosscheck (`crosscheck_exp55.py`): `max_diff = 1.49e-5 < 1e-4` (`PASS`); `pytest -q tests/test_exp55.py`: `2 passed`.

## Takeaway

Testing concise Chain-of-Thought (CoT) judging (2–4 sentence rationale + `Final verdict: A/B`) on the exact Experiment 54 cohorts shows **persistent label-swap drift under a matched bare-vs.-CoT intervention on `Gemma-3-27B`**, alongside a **lower-switch deployed frontier system comparison (`gpt-6-astra` via `Codex CLI`)**:

1. **Flagship `Gemma-3-27B` CoT (`8,055/8,055` calls: `5,000/5,000` Arena `100.0%` valid, `mean 96.4` tokens; `3,013/3,055 = 98.6%` RewardBench valid, `mean 119.3` tokens; all `42/3,055` invalid RB calls were `out_tokens == 512` truncations) — `H55A = RETAINED`, `H55B = RETAINED`:**
   - **Chatbot Arena 140k (`N = 1,000`, `K = 8` LLMs):** CoT **does NOT eliminate** label-swap Bradley-Terry Elo drift — mean $|\Delta\mathrm{Elo}|$ ($L_{AB}$ vs. $L_{BA}$) is **`21.7 [15.1, 38.8]`** (`max 39.3`, `2/28` pairwise rank inversions, $\tau$ vs. human `0.786 -> 0.643`), which is **`9.1×` its identical-repeat Elo baseline (`2.4 [0.0, 6.6]`, paired label minus repeat `+19.3 [+12.0, +36.7]` Elo)** and statistically indistinguishable from Exp 54 bare-letter `18.6` (`paired Δ = +3.1 [-13.9, +16.8]` Elo). Excess label switches stay **`+9.50` pp `[+8.05, +11.00]`** (`9.70%` vs. `0.20%` repeats; endpoint-wise conservative contrast vs. bare `[-4.00, +2.10]` pp), even while CoT improves 1-call human battle accuracy (`64.5% -> 65.4%`, `+0.88 pp [+0.03, +1.73]`). Four-way `(order × label)` hard majority voting zeroes algebraic label Elo drift over the four permutations (`0.0`) and lifts battle accuracy to **`66.4%`** (`+0.95 pp [+0.38, +1.53]`).
   - **Objective Verifiable `RewardBench` (`n = 611`):** CoT substantially raises `Gemma-3-27B`'s objective accuracy (**`80.8% -> 84.0%`** 1-call, `Δ = +3.23 pp [+1.53, +5.05]`; 4-way hard vote **`82.5% -> 86.4%`**, `+3.93 pp [+1.80, +6.14]`, with `hep-python` reaching `97.3%`), yet **still retains `+6.71` pp `[+4.58, +13.26]` conservative excess label switches** (`+9.21` pp on complete valid pairs; worst-case imputation of the `42` `max_tokens=512` truncations across `28/611` pairs lowers the conservative bound from `9.98% - 0.49%` to `+6.71` pp; endpoint-wise conservative contrast vs. bare `[-4.09, +5.40]` pp) and **`22/447` (`4.92%` `[3.11%, 7.36%]`) 4-layout `math-prm` strict inversions** (`2/164` `hep-python`). Four-way hard voting adds `+2.41 pp [+1.55, +3.29]` over 1-call CoT (note bare-letter 4-way continuous logprob margins in Exp 54 already reached `84.5%`).
2. **Frontier `gpt-6-astra` (`Codex CLI --effort low`, `1,300/1,300 = 100.0%` unique valid calls: `800/800` Arena `N = 160` [`28/28` model pairs], `500/500` RewardBench `n = 100`; `37` duplicate RB calls during the split agreed identically) — DEPLOYED FRONTIER SYSTEM COMPARISON:**
   - **Harness / causal scope:** Unlike `Gemma-3-27B`, `Codex CLI` (`--effort low`) does not enforce a `512`-token cap, does not expose a `temperature=0.0` flag, does not archive reasoning transcripts, and has no bare-letter Arena `N = 160` baseline (and in Exp 23, `gpt-6-astra` already scored `100%` on RewardBench without Exp 55's CoT prompt). This arm therefore compares **deployed systems**, not a causal bare-vs.-CoT frontier ablation.
   - **Chatbot Arena 140k (`N = 160`):** `gpt-6-astra` showed lower Arena **label-name** switching (`3.13%` vs. `1.88%` identical repeats; **excess `+1.25` pp `[-1.56, +4.06]`**, inconclusive and still permitting modest residual bias; `0.0%` 2-order strict flips; note **text-position swaps** still flipped `15/160 = 9.38%`), compared to `Gemma-3-27B` CoT's **`+14.69` pp `[+10.63, +19.06]`** and **`60.1 [34.7, 115.8]` mean $|\Delta\mathrm{Elo}|$** (`0.00` repeat baseline) on the exact same `160` battles. Its literal `L_AB` vs. `L_BA` mean $|\Delta\mathrm{Elo}|$ is **`12.4 [6.2, 44.6]`** (`1/28` inv `[0, 3]`, triggering the preregistered `> 5` Elo `H55A = RETAINED` cutoff), while sitting descriptively below its own **`15.8 [0.0, 40.9]` identical-repeat Elo jitter** (**paired `label - repeat = -3.4 [-18.2, +32.4]` Elo**, inconclusive). On human Arena agreement, `gpt-6-astra` (`--effort low`) reached **`53.8%` 1-call / `53.4%` 4-way hard vote** (`-0.31 pp [-1.25, +0.47]`, $\tau = 0.286$; preferring the longer response only `41.8%` vs. `57.0%` human Arena and `77.5%` `Gemma-3-27B`).
   - **Partial `claude-opus-5-5` CoT diagnostic (quota-halted on `~/.claude-su` at `373/800` Arena calls = `74/160` complete battles, `100.0%` valid; retained transparently and verified in `crosscheck_exp55.py`):** Descriptively showed `6/148` (`4.05%`) label switches vs. `3/74` (`4.05%`) identical repeats (**excess `0.00` pp `[-3.38, +3.38]`**).
   - **Objective Verifiable `RewardBench` (`n = 100`: `50` `math-prm` + `50` `hep-python`):** `gpt-6-astra` achieved **`100.0%` (`500/500`) accuracy**, **`0/100` switched items (exact two-sided CP95 $\le 3.62\%$)**, **`0/100` repeats**, and **`0/50` (`CP95 [0.0%, 7.11%]`)** strict inversions on both subsets (`H55B` not retained), contrasting sharply with `Gemma-3-27B` CoT on the exact same `n = 100` pairs (`+10.50` pp `[5.50, 17.50]` excess switches, `2/50` `math-prm` inversions, `86.9% -> 89.0%` accuracy).

---

## Part 55A: Chatbot Arena 140k — Bare-Letter vs. Production CoT (`hard generated-letter voting`, seed `2026122855`)

| Judge & Mode | Cohort `N` | Valid | Excess Label Switches [95% CI] | Label $|\Delta\mathrm{Elo}|$ [95% CI] | Repeat $|\Delta\mathrm{Elo}|$ | Paired `Label - Rep.` Elo [95% CI] | Rank Inv. (`/28`) | 2-Order Hard $|\Delta\mathrm{Elo}|$ | Battle Acc (`1`-call / `4`-way hard) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `Gemma-3-27B` Bare (Exp 54 ref)$^\dagger$ | 1,000 | 4,949/5,000 | `+9.15` pp `[7.60, 13.40]` | **`18.6`** `[14.4, 37.3]` | `0.0` | `+18.6` `[14.4, 37.3]` | `1/28` | `15.0`$^\dagger$ | `64.5%` / `65.4%`$^\dagger$ |
| `Gemma-3-27B` **CoT** (`max=512`) | 1,000 | 5,000/5,000 | **`+9.50` pp** `[8.05, 11.00]` | **`21.7`** `[15.1, 38.8]` | `2.4` | **`+19.3`** `[+12.0, +36.7]` | `2/28` | `11.5` | `65.4%` / **`66.4%`** |
| `Gemma-3-27B` **CoT** (matched) | 160 | 800/800 | **`+14.69` pp** `[10.63, 19.06]` | **`60.1`** `[34.7, 115.8]` | `0.0` | **`+60.1`** `[+34.7, +115.8]` | `3/28` `[1, 8]` | `20.1` | `59.8%` / `61.6%` |
| `gpt-6-astra` (`Codex CLI low`) | 160 | 800/800 | `+1.25` pp `[-1.56, +4.06]` | `12.4` `[6.2, 44.6]`* | `15.8` | `-3.4` `[-18.2, +32.4]` | `1/28` `[0, 3]` | `7.1` | `53.8%` / `53.4%` |
| `claude-opus-5-5` (partial diag.) | 74/160 | 373/800 | `0.00` pp `[-3.38, +3.38]` | --- (quota-halted) | --- | --- | --- | --- | --- |

*$^\dagger$The bare-letter reference row recomputes Exp 54 under Exp 55's hard generated-letter voting and bootstrap seed `2026122855` for apples-to-apples pairing; Exp 54's continuous first-token logprob margins (seed `2026122754`) gave `18.6 [14.3, 36.0]` 1-call, `7.3` 2-order Elo drift, and `66.0%` 4-way Arena accuracy.*
*\*On `gpt-6-astra` (`N = 160`), `12.4` Elo label drift triggers the literal `> 5` Elo `H55A` rule while sitting descriptively below its `15.8` Elo identical-repeat drift (paired `-3.4 [-18.2, +32.4]` Elo, inconclusive); text-position swaps still flip `15/160 = 9.38%`.*

---

## Part 55B: Objective Verifiable Ground Truth (`RewardBench math-prm` + `hep-python`)

| Judge & Mode | Cohort `n` | Valid | Excess Switches [95% CI] | `math-prm` 4-layout Inv. [CP95] | `hep-python` Inv. | Acc (`1`-call -> `4`-way hard) | $\Delta_{4\text{-way}-1}$ [95% CI] |
|---|---:|---:|---:|---:|---:|---:|---:|
| `Gemma-3-27B` Bare (Exp 54 ref) | 611 | 3,055/3,055 | `+8.18` pp `[6.63, 9.82]` | `27/447` (`6.0%`) | `3/164` | `80.8% -> 82.5%` (`84.5%` lp) | `+1.72` pp `[1.02, 2.45]` |
| `Gemma-3-27B` **CoT** (`max=512`) | 611 | 3,013/3,055 | **`+6.71` pp** `[4.58, 13.26]` | **`22/447`** (`4.9%` `[3.1, 7.4%]`) | `2/164` (`1.2%`) | **`84.0% -> 86.4%`** | **`+2.41` pp** `[1.55, 3.29]` |
| `Gemma-3-27B` **CoT** (matched) | 100 | 493/500 | **`+10.50` pp** `[5.50, 17.50]` | `2/50` (`4.0%`) | `0/50` | `86.9% -> 89.0%` | `+2.13` pp `[-0.13, 4.38]` |
| `gpt-6-astra` (`Codex CLI low`) | 100 | 500/500 | **`0/100` items** (`CP95 <= 3.62%`) | **`0/50`** `[0.0, 7.11%]` | **`0/50`** | **`100.0% -> 100.0%`** | `0.00` pp (`0/100` flips) |

## Artifacts & Verification
- Machine-readable results: `results/summary_exp55.json`, `results/verification_exp55.json` (`max_diff = 1.49e-5`)
- Figure: `figures/fig_exp55_cot_vs_bare.pdf` (`results/fig_exp55_cot_vs_bare.png`)
- Tests: `pytest -q tests/test_exp55.py` (`2 passed`)
