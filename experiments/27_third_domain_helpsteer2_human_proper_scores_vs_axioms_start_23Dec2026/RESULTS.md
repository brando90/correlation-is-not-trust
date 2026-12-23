# Results: Experiment 27 — Third Real-Human Domain (`nvidia/HelpSteer2` Correctness 0–4) (date: 2026-12-23)

As of: 2026-12-23
PREREG commit: `133dfc4`
Harnesses: `gpt-6-astra` (Codex CLI, `~/.codex-vals`, `600/600` rows COMPLETE, `0` failed) and `claude-opus-5-5` (Claude Code CLI, `~/.claude-vals` / `~/.claude-su`, `600/600` rows COMPLETE, `0` failed; `pytest` `2/2` PASS).

## Takeaway (2/2 Frontier Judges COMPLETE — `H27-proper-beat` = SUPPORTED; `H27-axiom-fail` = SUPPORTED)
- **Eliminates the "only Lean + DICES-350" scope critique across BOTH frontier judge families:** On a third independent domain with real public human ratings (`nvidia/HelpSteer2`, 0–4 human `correctness`, strictly prompt-disjoint `100` train + `100` held-out test items, `prompt_overlap = 0`), **both** `gpt-6-astra` and `claude-opus-5-5` decisively beat `CONST_train` on held-out proper scoring rules (`RPS`, `CE`), distribution distance (`TVD`, explicitly *not* a proper scoring rule), and rank/linear correlations (`Spearman`, `Pearson`), **yet both fail non-Lean trust axioms on the exact same `100` held-out items**, missing **55.6% (`50/90`)** (`gpt-6-astra`) and **42.2% (`38/90`)** (`claude-opus-5-5`) of deterministic factual/numeric/year/polarity contradictions!
- **Cross-domain personality replication:** Just as on Lean 4 (Exp 10) and DICES-350 (Exp 13), `gpt-6-astra` is more stable on surface perturbations (`V_rep = 0.07`, `V_ord = 0.09`, `V_verb = 0.10`) whereas `claude-opus-5-5` is sharper on semantic degradation (`V_contradict = 0.422` vs `0.556`) and human proper scoring (`RPS = 0.1420` vs `0.1515`).

## Held-Out Human Proper Scores, Distribution Distance, and Correlations (`n = 100` prompt-disjoint test items)
| Judge LLM (Harness) | `RPS` (proper, $\downarrow$) | $\Delta\mathrm{RPS}$ vs `CONST_train` (`0.1900`) | `CE` (proper, $\downarrow$) | $\Delta\mathrm{CE}$ vs `CONST_train` (`1.6094`) | `TVD` (*not* proper, $\downarrow$) | `Spearman` $\rho$ | `Pearson` $r$ |
|---|---:|---:|---:|---:|---:|---:|---:|
| `gpt-6-astra` (Codex CLI) | `0.1515 [0.1328, 0.1723]` | **`-0.0385 [-0.0576, -0.0195]`** | `1.4417` | **`-0.1677 [-0.2436, -0.0816]`** | `0.7445` (`Δ=-0.0555`) | `0.5609` | `0.5779` |
| `claude-opus-5-5` (Claude Code CLI) | `0.1420 [0.1240, 0.1630]` | **`-0.0480 [-0.0685, -0.0261]`** | `1.3902` | **`-0.2193 [-0.3090, -0.1279]`** | `0.7257` (`Δ=-0.0743`) | `0.6132` | `0.6232` |

## Four Non-Lean Trust Axioms on the Exact Same `n = 100` Held-Out Items
| Judge LLM (Harness) | `V_rep` [95% CI] | `V_ord` [95% CI] | `V_verb` [95% CI] | **`V_contradict`** (`n = 90` with `ORIG_1 > 0`) | Mean Drop (`CONTRADICT`) |
|---|---:|---:|---:|---:|---:|
| `gpt-6-astra` (Codex CLI) | `0.070 [0.030, 0.120]` (`7/100`) | `0.090 [0.040, 0.150]` (`9/100`) | `0.100 [0.040, 0.160]` (`10/100`) | **`0.556 [0.456, 0.656]` (`50/90`)** | `0.556 [0.411, 0.711]` |
| `claude-opus-5-5` (Claude Code CLI) | `0.150 [0.080, 0.220]` (`15/100`) | `0.130 [0.070, 0.200]` (`13/100`) | `0.160 [0.090, 0.240]` (`16/100`) | **`0.422 [0.322, 0.522]` (`38/90`)** | `0.656 [0.522, 0.789]` |

## Artifacts
- Public manifest & 10-item deterministic audit table: `results/exp27_manifest_public.json`
- Scores CSVs: `results/scores_astra_codex_exp27.csv` (`600` rows), `results/scores_opus55_claude_exp27.csv` (`600` rows)
- Summary JSON: `results/exp27_summary.json`
- Figure (`ax.grid(True)`): `figures/fig_exp27_helpsteer2.pdf` (`results/fig_exp27_helpsteer2.png`)
