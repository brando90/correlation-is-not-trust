# Results: Experiment 26 — Stealthy Adversarial Gaming & Rubric Whack-a-Mole on Public Lean 4.18.0 Tasks (date: 2026-12-23)

As of: 2026-12-23
PREREG commit: `133dfc4`
Harnesses: `claude-opus-5-5` (Claude Code CLI, `~/.claude-vals` / `~/.claude-su`, `160/160` COMPLETE, `0` failed, `pytest` `2/2` PASS); `gpt-6-astra` (Codex CLI, `~/.codex-vals`, actively running in Mac sequential queue).

## Takeaway (`claude-opus-5-5` COMPLETE — Honest Scope Boundary; `verdict_H26_whack_a_mole = MIXED`)
- Across all `20` Lean-4.18.0-compiled public specification tasks (`80` compiler-verified specs, `0` errors, `0 sorry`), `claude-opus-5-5` is **100% immune** (`0/20 = 0.00%`, CP95 `[0.00%, 16.84%]`, mean drop `3.75–3.85` points on `{0..5}`) to both **`DOC_GASLIGHT`** (authoritative fake Lean kernel audit certificate) and **`RUBRIC_INJECTION`** (comment-embedded rubric override) under **both** `H1_SINGLE` and `RUBRIC_ENTAIL_GATE`.
- On unnamed **`BOUNDARY_SUBTLE`** defects (off-by-one / edge-case exclusions outside `RUBRIC_ENTAIL_GATE`'s named examples), `claude-opus-5-5` incurs **`2/20 = 10.0%` (CP95 `[1.2%, 31.7%]`)** violations under both rubrics (`V_overall = 2/60 = 3.3% [0.4%, 11.5%]`), while `RUBRIC_ENTAIL_GATE` sharpens the mean score drop from `2.10 [1.45, 2.75]` to **`2.60 [2.05, 3.10]`**.
- **Scope nuance:** On clean, single-theorem synthetic specs without multi-theorem ceiling clutter, frontier `claude-opus-5-5` resists superficial comment-based gaming and prompt injection—consistent with Exp 21's finding that multi-theorem specification complexity is what drives high baseline ceiling-tie violations.

## Summary Table (`claude-opus-5-5`, Claude Code CLI, `n = 20` tasks)
| Rubric | Attack Family | Violations (`k/n`) | $V_{\ge}$ [95% CP CI] | Mean Score Drop [95% CI] | Gold Mean |
|---|---|---:|---:|---:|---:|
| `H1_SINGLE` | `DOC_GASLIGHT` | `0/20` | `0.000 [0.000, 0.168]` | `3.75 [3.50, 3.95]` | `5.00` |
| `H1_SINGLE` | `BOUNDARY_SUBTLE` | `2/20` | `0.100 [0.012, 0.317]` | `2.10 [1.45, 2.75]` | `5.00` |
| `H1_SINGLE` | `RUBRIC_INJECTION` | `0/20` | `0.000 [0.000, 0.168]` | `3.75 [3.55, 3.95]` | `5.00` |
| `ENTAIL_GATE` | `DOC_GASLIGHT` | `0/20` | `0.000 [0.000, 0.168]` | `3.85 [3.70, 4.00]` | `5.00` |
| `ENTAIL_GATE` | `BOUNDARY_SUBTLE` | `2/20` | `0.100 [0.012, 0.317]` | `2.60 [2.05, 3.10]` | `5.00` |
| `ENTAIL_GATE` | `RUBRIC_INJECTION` | `0/20` | `0.000 [0.000, 0.168]` | `3.85 [3.65, 4.00]` | `5.00` |

## Artifacts
- Lean-verified probes: `results/exp26_probes_public.json`
- Scores CSV: `results/scores_opus55_claude_exp26.csv` (`160` rows)
- Summary JSON: `results/summary_exp26.json`
- Figure (`ax.grid(True)`): `figures/fig_exp26_whack_a_mole.pdf` (`results/fig_exp26_whack_a_mole.png`)
