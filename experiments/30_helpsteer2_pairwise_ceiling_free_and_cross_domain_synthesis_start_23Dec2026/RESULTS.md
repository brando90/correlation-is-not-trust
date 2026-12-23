# Results: Experiment 30 — Ceiling-Free HelpSteer2 Pairwise Comparison & Unified 4-Domain Synthesis (date: 2026-12-23)

As of: 2026-12-23
PREREG commit: `d73525c`
Harnesses: `claude-opus-5-5` (Claude Code CLI, `/Users/brandomiranda/.claude-su`, `$0.00`, `200/200` calls, `0` failed); `gpt-6-astra` (Codex CLI, `/Users/brandomiranda/.codex-vals`, `$0.00`, `200/200` calls, `0` failed).

## Takeaway (`2/2` Frontier Judges COMPLETE — `H30A` = SUPPORTED, `H30B` = SUPPORTED)
- **Part 30A (Ceiling-Free Pairwise vs. Pointwise on HelpSteer2 `CONTRADICT` vs. `ORIG`, `n = 100` pairs, `400` total frontier calls):**
  - **`claude-opus-5-5`:** Eliminating the 0–4 pointwise ceiling slashes decision loss **25×**, from `0.250 [0.195, 0.300]` (`n=100`; `0.217 [0.167, 0.272]` on `n=90` `ORIG_1>0`) down to **`0.010 [0.000, 0.030]`** (`99.0%` acc, `0/100` order flips, `1/100 = 1.0% [0.0%, 3.0%]` strict inversion, `CP95 = [0.03%, 5.45%]`, `P(first) = 0.500`). Paired `PT - PW = +0.240 [+0.185, +0.295]` (`+0.206 [+0.156, +0.261]` on `n=90`).
  - **`gpt-6-astra`:** Slashes decision loss **12.2×**, from `0.305 [0.255, 0.355]` (`n=100`; `0.283 [0.233, 0.339]` on `n=90`) down to **`0.025 [0.000, 0.060]`** (`97.5%` acc, `1/100 = 1.0%` order flip, `2/100 = 2.0% [0.0%, 5.0%]` strict inversions, `CP95 = [0.24%, 7.04%]`, `P(first) = 0.495`). Paired `PT - PW = +0.280 [+0.225, +0.335]` (`+0.267 [+0.206, +0.322]` on `n=90`).
  - **Cross-family agreement (`Astra ∩ Opus`):** Both frontier judges agree across both presentation orders on `98/100` (`98.0%`) pairs (`97/98` both correct, `1/98 = 1.02%` joint strict inversion).
  - **Direct empirical confirmation of Theorem 2 (`Exp 25`):** Most of the `42.2%–55.6%` pointwise `V_contradict` violation in Exp 27 is a discrete-ceiling tie artifact (`strict >` was only `1.1%`); forced-choice pairwise comparison removes the ceiling and cuts loss by `12×–25×`, while leaving a small non-zero residual (`1%–2%` strict inversion).
- **Part 30B (Unified 4-Domain Synthesis — `4/4` data-driven checks PASS):**
  - Across **Lean 4** (`Exp 10/14/22`), **DICES-350** (`Exp 13`), **HelpSteer2** (`Exp 27`), and **RewardBench `math-prm`** (`Exp 19/23/24C`), every domain confirms the core dissociation: proper-scoring winners fail pointwise trust axioms (`>= 10%` across Lean/DICES/HelpSteer2; `8.28%` 7-open-weight majority on RewardBench), whereas frontier forced-choice pairwise achieves near-zero inversion on verifiable tasks (`0.00%–0.45%` on RewardBench, `1.0%–2.0%` on HelpSteer2).

## Part 30A Summary Table (`2/2` Frontier Judges)
| Judge LLM (Harness) | $n$ pairs | Pointwise Loss (Exp 27) | Pairwise 2-Order RT Loss (30A) | Paired `PT - PW` [95% CI] | Strict Inv (`k/n`) | Order Flips | `P(first)` |
|---|---:|---:|---:|---:|---:|---:|---:|
| `claude-opus-5-5` (Claude Code CLI) | `100` | `0.250 [0.195, 0.300]` | **`0.010 [0.000, 0.030]`** | **`+0.240 [+0.185, +0.295]`** | `1/100` (`1.0%`) | `0/100` (`0.0%`) | `0.500` |
| `gpt-6-astra` (Codex CLI) | `100` | `0.305 [0.255, 0.355]` | **`0.025 [0.000, 0.060]`** | **`+0.280 [+0.225, +0.335]`** | `2/100` (`2.0%`) | `1/100` (`1.0%`) | `0.495` |
| *Cross-family agree (`Astra ∩ Opus`)* | `98/100` (`98.0%`) | — | — | — | `1/98` (`1.02%`) | — | — |

## Artifacts
- Pairwise choices CSVs: `results/choices_opus55_claude_exp30a.csv` (`200` calls, `0` invalid), `results/choices_astra_codex_exp30a.csv` (`200` calls, `0` invalid)
- Summary JSON: `results/exp30_cross_domain_synthesis.json`
- Master Figure (`ax.grid(True)`): `figures/fig_exp30_cross_domain_synthesis.pdf` (`results/fig_exp30_cross_domain_synthesis.png`)
