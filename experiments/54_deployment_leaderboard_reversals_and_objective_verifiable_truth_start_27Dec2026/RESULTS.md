# Experiment 54 Results: Deployment Leaderboard Ranking Reversals (Chatbot Arena 140k) & Objective Verifiable Ground Truth (RewardBench) — 12-27-2026

Date: 2026-12-27  
As of 2026-12-27  
PREREG commit: [`ac8532e`](https://github.com/brando90/correlation-is-not-trust/commit/ac8532e) (`PREREG.md` committed prior to any model call).  
Extra out-of-pocket spend: `\$0.00` (SNAP `skampere2` H200, native `bfloat16`, `vLLM 0.21.0`, `temperature=0.0`).  
Independent crosscheck (`crosscheck_exp54.py`): `max_diff = 0.0 < 1e-6` (`PASS`); `pytest -q tests/test_exp54.py`: `1 passed`.

## Takeaway

1. **`H54A-leaderboard-harm` = `PARTIAL` (`4/4` families suffer statistically significant Bradley-Terry Elo distortion `> 5` Elo points; `2/4` strictly clear the conservative `> 10` pp switch-excess cutoff):** On **`N = 1,000` unseen real Chatbot Arena battles** across **`K = 8` frontier LLMs** (`claude-opus-4-20250514`, `claude-sonnet-4-20250514`, `mistral-medium-2505`, `qwen3-235b-a22b-no-thinking`, `claude-3-7-sonnet` [thinking & base], `claude-3-5-sonnet`, `claude-3-5-haiku`), **purely swapping field labels `Response A`/`Response B` (holding text and presentation order fixed!)** distorts Bradley-Terry leaderboards by **`18.6`–`44.3` mean $|\Delta\mathrm{Elo}|$** (up to **`84.3` max $|\Delta\mathrm{Elo}|$** on `Llama-3.1-8B` and **`3/28` pairwise rank inversions** on `Qwen2.5-7B`, dropping Kendall's $\tau$ vs. human Arena from `0.786 -> 0.571`). Even **2-order response-swap combining** still retains `7.3`–`32.6` mean $|\Delta\mathrm{Elo}|$ and `1–2/28` rank inversions (`Qwen2.5-7B`, `Mistral-7B-v0.3`), whereas **4-way `(order × label)` symmetrization** drives label-induced Elo drift to **`0.0` identically**.
2. **`H54B-objective-truth` = `SUPPORTED` (`3/4` distinct model families):** On **`611` verifiable objective pairs** (`447` `math-prm` + `164` `hep-python`, ZERO human subjectivity or shared-rater confound), `Gemma-3-27B`, `Llama-3.1-8B`, and `Qwen2.5-7B` (`3,055/3,055 = 100.0%` valid each; `0.0%` identical repeats) exhibit **`+8.18` pp**, **`+66.69` pp**, and **`+38.05` pp** generated label-exchange switch excess alongside nonzero 4-layout strict inversions on `math-prm` (`27/447`, `8/447`, `21/447`). Applying **4-way `(order × label)` symmetrization** boosts objective accuracy across **all `4/4` families** by **`+1.7` to `+7.7` pp under hard generated-letter voting** (`+3.7` to `+14.0` pp using continuous first-token logprob margins; **`+4.1` to `+25.2` pp** on `hep-python`: `Llama-3.1-8B` `68.1% -> 93.3%`, `Qwen2.5-7B` `79.9% -> 96.3%`, `Gemma-3-27B` `91.0% -> 95.1%`).

---

## Part 54A: Chatbot Arena 140k Deployment Leaderboard Reversals (`N = 1,000` Battles, `K = 8` Real LLMs)

| Judge (`vLLM T=0, bfloat16`) | Valid calls | Excess label switches [95% CI] | 2-order label flips | Mean $|\Delta\mathrm{Elo}|$ $L_{AB}$ vs $L_{BA}$ [95% CI] | Max $|\Delta\mathrm{Elo}|$ | Rank inv. (`/28`) | 2-order Mean $|\Delta\mathrm{Elo}|$ (inv.) | Battle Acc (`1`-call / `4`-way) | $\tau$ vs Human (`AB` / `BA` / `4`-way) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `Gemma-3-27B` | 4,949/5,000 | `+9.15` pp `[7.60, 13.40]` | `3.8%` | **`18.6`** `[14.3, 36.0]` | `35.2` | `1/28` | `7.3` (`0/28`) | `64.5%` / `66.0%` | `0.786` / `0.714` / `0.786` |
| `Llama-3.1-8B` | 4,848/5,000 | **`+25.75` pp** `[23.30, 34.25]` | `6.3%` | **`44.3`** `[29.6, 68.6]` | `84.3` | `0/28` | `21.8` (`0/28`) | `59.1%` / `63.1%` | `0.714` / `0.714` / `0.786` |
| `Qwen2.5-7B` | 5,000/5,000 | **`+11.60` pp** `[10.25, 13.05]` | `13.5%` | **`31.6`** `[22.6, 43.8]` | `51.5` | **`3/28`** | `32.6` (`1/28`) | `53.9%` / `63.0%` | `0.786` / `0.571` / `0.714` |
| `Mistral-7B-v0.3` | 2,197/5,000 | `-45.75` pp* `[-49.65, +77.80]` | `7.1%` | **`20.5`** `[13.5, 33.2]` | `30.8` | `0/28` | `8.9` (`2/28`) | `53.2%` / `54.8%` | `0.643` / `0.643` / `0.643` |

*\*Mistral-7B-v0.3 produced `2,197/5,000` (`43.9%`) strict bare-letter outputs (`13.85%` raw label switches vs. `0.0%` repeats); conservative worst-case imputation of unreadable calls yields `-45.75` pp, keeping `H54A` honestly `PARTIAL`.*

---

## Part 54B: Verifiable Objective Ground Truth (`RewardBench math-prm` `n=447` + `hep-python` `n=164`, ZERO Human Subjectivity)

| Judge (`vLLM T=0, bfloat16`) | Valid calls | Combined `611` Excess Switches [95% CI] | `math-prm` 4-layout Strict Inv. [CP95] | `hep-python` 4-layout Strict Inv. | Combined Acc (`1`-call / `2`-ord / `4`-way) | `math-prm` Acc (`1`-call -> `4`-way) | `hep-python` Acc (`1`-call -> `4`-way) |
|---|---:|---:|---:|---:|---:|---:|---:|
| `Gemma-3-27B` | 3,055/3,055 | **`+8.18` pp** `[6.63, 9.82]` | **`27/447` (`6.0%`)** `[4.0, 8.7%]` | `3/164` (`1.8%`) | `80.8%` / `84.7%` / **`84.5%`** | `77.0% -> 80.5%` | `91.0% -> 95.1%` |
| `Llama-3.1-8B` | 3,055/3,055 | **`+66.69` pp** `[63.75, 69.48]` | **`8/447` (`1.8%`)** `[0.8, 3.5%]` | `0/164` (`0.0%`) | `57.7%` / `70.1%` / **`71.8%`** | `53.9% -> 63.9%` | `68.1% -> 93.3%` |
| `Qwen2.5-7B` | 3,055/3,055 | **`+38.05` pp** `[35.52, 40.59]` | **`21/447` (`4.7%`)** `[2.9, 7.1%]` | `0/164` (`0.0%`) | `64.2%` / `71.4%` / **`75.8%`** | `58.4% -> 68.2%` | `79.9% -> 96.3%` |
| `Mistral-7B-v0.3` | 1,204/3,055 | `-36.42` pp* `[-42.31, +87.64]` | `2/447` (`0.4%`) `[0.1, 1.6%]` | `0/164` (`0.0%`) | `55.6%` / `65.3%` / **`68.2%`** | `52.7% -> 62.4%` | `63.4% -> 83.8%` |

## Artifacts & Verification
- Machine-readable results: `results/summary_exp54.json`, `results/verification_exp54.json` (`max_diff = 0.0`)
- Figure: `figures/fig_exp54_arena_leaderboard_and_objective.pdf` (`results/fig_exp54_arena_leaderboard_and_objective.png`)
- Tests: `pytest -q tests/test_exp54.py` (`1 passed`)
