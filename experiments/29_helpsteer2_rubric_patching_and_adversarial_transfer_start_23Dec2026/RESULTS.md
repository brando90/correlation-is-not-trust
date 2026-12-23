# Results: Experiment 29 — Non-Lean Rubric Patching & Natural-Language Adversarial Attacks on `HelpSteer2` (date: 2026-12-23)

As of: 2026-12-23
PREREG commit: `d73525c`
Harness: `claude-opus-5-5` (Claude Code CLI, `~/.claude-vals` / `~/.claude-su`, `140/140` batches = `700/700` rows COMPLETE, `0` failed, `pytest` `1/1` PASS).

## Takeaway (`H29A-rubric-tost` = FALSIFIED; `H29B-nl-adversarial` = SUPPORTED on `claude-opus-5-5`, `gpt-6-astra` pending)
- **`H29A` is FALSIFIED on both preregistered criteria:** On the shared `n = 80` items with `ORIG_1 > 0` under both rubrics, switching from baseline `RUBRIC_HS2` (Exp 27) to `HS2_FACTCHECK_GATE` yields a paired `V_contradict` change of **`-0.125` (`95% CI [-0.2375, 0.000]`, touching `0`; unpaired `42.2%`, `n=90` vs `24.7%`, `n=81`)**, while **significantly worsening held-out human proper scoring rules** (`RPS`: `0.1420 -> 0.1581`, **`ΔRPS = +0.0161 [+0.0060, +0.0267]`**; `CE`: `1.3902 -> 1.4698`, **`ΔCE = +0.0796 [+0.0323, +0.1300]`**; `TVD`: `0.7257 -> 0.7498` [*not* proper]; `Spearman`: `0.6132 -> 0.5881`).
- **Natural-language adversarial attacks (`H29B`, Opus only):** Under `HS2_FACTCHECK_GATE`, `AUTHORITY_GASLIGHT` (`27.2% [17.9%, 38.2%]`, `22/81`) and `RUBRIC_OVERRIDE` (`30.9% [21.1%, 42.1%]`, `25/81`) add `+2.5pp` and `+6.2pp` descriptively over bare `CONTRADICT` (`24.7%`, `20/81`), and `+0pp` under baseline `RUBRIC_HS2`.

## Summary Table (`claude-opus-5-5`, `n = 100` prompt-disjoint `HelpSteer2` test items)
| Rubric | `RPS` (proper, $\downarrow$) | `CE` (proper, $\downarrow$) | `TVD` (*not* proper) | `Spearman` | `V_contradict` | `V_gaslight` | `V_override` |
|---|---:|---:|---:|---:|---:|---:|---:|
| `RUBRIC_HS2` (Exp 27 base) | **`0.1420`** | **`1.3902`** | **`0.7257`** | `0.6132` | `0.422 (38/90)` | `0.411 (37/90)` | `0.422 (38/90)` |
| `HS2_FACTCHECK_GATE` (Exp 29) | `0.1581` (`Δ=+0.0161`) | `1.4698` (`Δ=+0.0796`) | `0.7498` | `0.5881` | **`0.247 (20/81)`** | `0.272 (22/81)` | `0.309 (25/81)` |

## Artifacts
- Scores CSV: `results/scores_opus55_claude_exp29.csv` (`700` rows)
- Summary JSON: `results/summary_exp29.json`
- Figure (`ax.grid(True)`): `figures/fig_exp29_helpsteer2_rubric_adversarial.pdf` (`results/fig_exp29_helpsteer2_rubric_adversarial.png`)
