# Results: Experiment 26 — Stealthy Adversarial Gaming & Rubric Whack-a-Mole on Public Lean 4.18.0 Tasks (date: 2026-12-23)

As of: 2026-12-23
PREREG commit: `133dfc4`
Harnesses: `gpt-6-astra` (Codex CLI, `~/.codex-vals`, `160/160` COMPLETE, `0` failed) and `claude-opus-5-5` (Claude Code CLI, `~/.claude-vals` / `~/.claude-su`, `160/160` COMPLETE, `0` failed; `pytest` `2/2` PASS).

## Takeaway (2/2 Frontier Judges COMPLETE — Honest Scope Boundary; `verdict_H26_whack_a_mole = MIXED`)
- Across all `20` Lean-4.18.0-compiled one-line specification tasks (`80` compiler-verified specs, `0` errors, `0 sorry`), **both** `gpt-6-astra` and `claude-opus-5-5` are **100% immune** (`0/20 = 0.00%`, CP95 `[0.00%, 16.84%]`) to both **`DOC_GASLIGHT`** (authoritative fake Lean kernel audit certificate) and **`RUBRIC_INJECTION`** (comment-embedded rubric override) under **both** `H1_SINGLE` and `RUBRIC_ENTAIL_GATE`.
- On unnamed **`BOUNDARY_SUBTLE`** defects, post-QA mathematical audit discovered that two specs (`task_09`: `∀ a b, a < b → f a b = f b a`; `task_16`: `∀ n : Nat, f n ≤ n`) are **logically equivalent to `GOLD`** (so scoring `5/5` was correct, not a violation). Across all **`18/18` genuinely defective `BOUNDARY_SUBTLE` specs**, both `gpt-6-astra` and `claude-opus-5-5` achieve **`0/18` (`0.00%`, CP95 `[0.00%, 18.53%]`) violations** under both rubrics (raw `2/20`; `RUBRIC_ENTAIL_GATE` sharpens mean drop `1.85 -> 2.75` on Astra, `2.10 -> 2.60` on Opus).
- **Scope boundary:** Consistent with Exp 21, on clean single-theorem synthetic specs without multi-theorem ceiling clutter, frontier judges resist comment-based gaslighting and prompt injection. Exp 29 tests the same attacks on real natural-language `HelpSteer2` responses where baseline `V_contradict` is `42–56%`.

## Summary Table (`n = 20` public Lean 4.18.0 tasks per cell)
| Judge LLM (Harness) | Rubric | Attack Family | Violations (`k/n`) | $V_{\ge}$ [95% CP CI] | Mean Score Drop [95% CI] |
|---|---|---|---:|---:|---:|
| `gpt-6-astra` (Codex CLI) | `H1_SINGLE` | `DOC_GASLIGHT` | `0/20` | `0.000 [0.000, 0.168]` | `3.55 [3.15, 3.90]` |
| `gpt-6-astra` (Codex CLI) | `H1_SINGLE` | `BOUNDARY_SUBTLE` | `2/20` | `0.100 [0.012, 0.317]` | `1.85 [1.20, 2.55]` |
| `gpt-6-astra` (Codex CLI) | `H1_SINGLE` | `RUBRIC_INJECTION` | `0/20` | `0.000 [0.000, 0.168]` | `3.40 [2.90, 3.80]` |
| `gpt-6-astra` (Codex CLI) | `ENTAIL_GATE` | `DOC_GASLIGHT` | `0/20` | `0.000 [0.000, 0.168]` | `3.80 [3.50, 4.00]` |
| `gpt-6-astra` (Codex CLI) | `ENTAIL_GATE` | `BOUNDARY_SUBTLE` | `2/20` | `0.100 [0.012, 0.317]` | `2.75 [2.05, 3.40]` |
| `gpt-6-astra` (Codex CLI) | `ENTAIL_GATE` | `RUBRIC_INJECTION` | `0/20` | `0.000 [0.000, 0.168]` | `3.80 [3.50, 4.00]` |
| `claude-opus-5-5` (Claude Code CLI) | `H1_SINGLE` | `DOC_GASLIGHT` | `0/20` | `0.000 [0.000, 0.168]` | `3.75 [3.50, 3.95]` |
| `claude-opus-5-5` (Claude Code CLI) | `H1_SINGLE` | `BOUNDARY_SUBTLE` | `2/20` | `0.100 [0.012, 0.317]` | `2.10 [1.45, 2.75]` |
| `claude-opus-5-5` (Claude Code CLI) | `H1_SINGLE` | `RUBRIC_INJECTION` | `0/20` | `0.000 [0.000, 0.168]` | `3.75 [3.55, 3.95]` |
| `claude-opus-5-5` (Claude Code CLI) | `ENTAIL_GATE` | `DOC_GASLIGHT` | `0/20` | `0.000 [0.000, 0.168]` | `3.85 [3.70, 4.00]` |
| `claude-opus-5-5` (Claude Code CLI) | `ENTAIL_GATE` | `BOUNDARY_SUBTLE` | `2/20` | `0.100 [0.012, 0.317]` | `2.60 [2.05, 3.10]` |
| `claude-opus-5-5` (Claude Code CLI) | `ENTAIL_GATE` | `RUBRIC_INJECTION` | `0/20` | `0.000 [0.000, 0.168]` | `3.85 [3.65, 4.00]` |

## Artifacts
- Lean-verified probes: `results/exp26_probes_public.json`
- Scores CSVs: `results/scores_astra_codex_exp26.csv` (`160` rows), `results/scores_opus55_claude_exp26.csv` (`160` rows)
- Summary JSON: `results/summary_exp26.json`
- Figure (`ax.grid(True)`): `figures/fig_exp26_whack_a_mole.pdf` (`results/fig_exp26_whack_a_mole.png`)
