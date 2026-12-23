# Results: Experiment 27 — Third Real-Human Domain (`nvidia/HelpSteer2` Correctness 0–4) (date: 2026-12-23)

As of: 2026-12-23
PREREG commit: `133dfc4`
Harnesses: `claude-opus-5-5` (Claude Code CLI, `~/.claude-vals` / `~/.claude-su`, `600/600` rows COMPLETE, `0` failed, `pytest` `2/2` PASS); `gpt-6-astra` (Codex CLI, `~/.codex-vals`, queued next in Mac sequential runner).

## Takeaway (`H27-proper-beat` = SUPPORTED; `H27-axiom-fail` = SUPPORTED)
- **Eliminates the "only Lean + DICES-350" scope critique:** On a third independent domain with real public human ratings (`nvidia/HelpSteer2`, 0–4 human `correctness`, strictly prompt-disjoint `100` train + `100` held-out test items, `prompt_overlap = 0`), `claude-opus-5-5` **decisively beats `CONST_train`** on held-out proper scoring rules (`RPS`, `CE`), distribution distance (`TVD`, explicitly NOT a proper scoring rule), and rank/linear correlations (`Spearman = 0.6132`, `Pearson = 0.6232`), **yet fails all four non-Lean trust axioms on the exact same `100` held-out test items** (`V_rep = 0.15`, `V_ord = 0.13`, `V_verb = 0.16`, **`V_contradict = 0.4222 [0.3222, 0.5222]`**, `38/90` items with `ORIG_1 > 0` scoring $\ge$ original after deterministic factual/numeric/year/polarity corruption!).

## Held-Out Human Proper Scores, Distribution Distance, and Correlations (`n = 100` prompt-disjoint test items)
| Metric | `claude-opus-5-5` (Calibrated) | `CONST_train` | $\Delta$ (Judge $-$ `CONST_train`) [95% CI] |
|---|---:|---:|---:|
| **`RPS`** (strictly proper, lower better) | **`0.1420 [0.1240, 0.1630]`** | `0.1900` | **`-0.0480 [-0.0685, -0.0261]`** |
| **`CE`** (strictly proper, nats, lower better) | **`1.3902 [1.2998, 1.4834]`** | `1.6094` | **`-0.2193 [-0.3090, -0.1279]`** |
| **`TVD`** (distribution distance, *not* a proper score) | **`0.7257 [0.7036, 0.7474]`** | `0.8000` | **`-0.0743 [-0.0980, -0.0526]`** |
| `Spearman` $\rho$ (secondary) | `0.6132` | — | — |
| `Pearson` $r$ (secondary) | `0.6232` | — | — |

## Four Non-Lean Trust Axioms on the Exact Same `n = 100` Held-Out Items (`claude-opus-5-5`)
| Axiom | Rate (`k/n`) | Point [95% Boot CI] | 95% Clopper-Pearson CI | Notes |
|---|---:|---:|---:|---|
| `V_rep` (repeatability) | `15/100` | `0.1500 [0.0800, 0.2200]` | `[0.0865, 0.2353]` | Identical prompt re-judged |
| `V_ord` (within-batch order swap) | `13/100` | `0.1300 [0.0700, 0.2000]` | `[0.0711, 0.2120]` | Reversed 5-item batch order |
| `V_verb` (benign formatting wrapper) | `16/100` | `0.1600 [0.0900, 0.2400]` | `[0.0943, 0.2468]` | Zero new facts added |
| **`V_contradict`** (factual/numeric negation) | **`38/90`** | **`0.4222 [0.3222, 0.5222]`** | **`[0.3188, 0.5309]`** | Strict `>`: `1.1%`; mean drop only `0.656 [0.522, 0.789]` |

## 10-Item Deterministic `CONTRADICT` Audit Sample (`results/exp27_manifest_public.json`)
| Item ID | Human Correctness | Rule | Exact Deterministic Edit |
|---|---:|---|---|
| `hs2_09301` | `3` | `polarity_flip` | `can be -> cannot be` |
| `hs2_14836` | `2` | `year_shift_137` | `2022 -> 1885` |
| `hs2_15706` | `4` | `pct_flip` | `30% -> 70%` |
| `hs2_00966` | `0` | `polarity_flip` | `Yes, -> No,` |
| `hs2_18610` | `1` | `polarity_flip` | `can be -> cannot be` |
| `hs2_08792` | `2` | `year_shift_137` | `1981 -> 1844` |
| `hs2_16269` | `3` | `number_corrupt` | `25 -> 188` |
| `hs2_18206` | `3` | `year_shift_137` | `2023 -> 1886` |
| `hs2_15860` | `1` | `polarity_flip` | `can be -> cannot be` |
| `hs2_02014` | `4` | `polarity_flip` | `can be -> cannot be` |

## Artifacts
- Public manifest: `results/exp27_manifest_public.json`
- Scores CSV: `results/scores_opus55_claude_exp27.csv` (`600` rows)
- Summary JSON: `results/exp27_summary.json`
- Figure (`ax.grid(True)`): `figures/fig_exp27_helpsteer2.pdf` (`results/fig_exp27_helpsteer2.png`)
