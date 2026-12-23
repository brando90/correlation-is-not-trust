# Results: Experiment 30 — Ceiling-Free `HelpSteer2` Forced-Choice Pairwise & Unified 4-Domain Synthesis (date: 2026-12-23)

As of: 2026-12-23
PREREG commit: `d73525c`
Harness: `claude-opus-5-5` (Claude Code CLI, `~/.claude-vals` / `~/.claude-su`, `200/200` calls COMPLETE, `0` failed, `pytest` `1/1` PASS).

## Takeaway (`H30A` = SUPPORTED; `H30B-4domain-synthesis` = SUPPORTED)
- **Ceiling-free forced-choice pairwise judging collapses `HelpSteer2` contradiction loss:** Across all `n = 100` `HelpSteer2` `ORIG` vs `CONTRADICT` pairs (`200` calls, both orders), `claude-opus-5-5` achieves **`99.0%` accuracy (`rt_loss = 0.010 [0.000, 0.030]`)**, **`0/100` (`0.00%`) order flips**, and **`1/100` (`1.0%`, CP95 `[0.03%, 5.45%]`) strict inversion** (`P(first) = 0.5000`), slashing decision loss by **`PT - PW = +0.240 [+0.185, +0.295]`** on `n = 100` (`+0.206 [+0.156, +0.261]` on the `n = 90` `ORIG_1 > 0` subset where pointwise loss is `0.217 [0.167, 0.272]`). Note: pairwise format shows original and corrupted responses side by side, so this gain reflects both ceiling removal and direct edit contrast.
- **Unified 4-Domain Synthesis (`H30B` SUPPORTED):** Across all four independent domains (`Lean 4`, `DICES-350`, `HelpSteer2`, `RewardBench math-prm/hep-python`), proper-score/correlation winners fail trust axioms in pointwise ordinal scoring, while removing the rating ceiling via two-order forced-choice pairwise judging (Exps 19/20B/23/30A) and cross-family `min`/abstention mitigations (Exp 28A) systematically reduce decision loss.

## Part 30A Table (`claude-opus-5-5`, `n = 100` `HelpSteer2` pairs)
| Mode | Loss [95% CI] | Strict Inv (`k/n`) | Order Flips | Accuracy | `PT - PW` [95% CI] |
|---|---:|---:|---:|---:|---:|
| Pointwise `0–4` (Exp 27) | `0.250 [0.195, 0.300]` | — (`V_ge = 0.422`) | — | — | — |
| Two-Order Forced-Choice Pairwise (Exp 30A) | **`0.010 [0.000, 0.030]`** | `1/100` (`0.010`) | **`0/100` (`0.000`)** | **`99.0%`** | **`+0.240 [+0.185, +0.295]`** |

## Artifacts
- Pairwise choices CSV: `results/choices_opus55_claude_exp30a.csv` (`200` rows)
- Summary JSON: `results/exp30_cross_domain_synthesis.json`
- Master 4-Domain Figure (`ax.grid(True)`): `figures/fig_exp30_cross_domain_synthesis.pdf` (`results/fig_exp30_cross_domain_synthesis.png`)
