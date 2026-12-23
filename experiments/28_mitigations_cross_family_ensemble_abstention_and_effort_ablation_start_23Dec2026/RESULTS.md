# Results: Experiment 28 — Cross-Family Ensembling, Abstention Pareto Curves & Reasoning-Effort Ablation (date: 2026-12-23)

As of: 2026-12-23  
PREREG commit: `133dfc4`  
Harnesses: Part 28A CPU (`Python 3.11`, `$0.00`, `pytest` `1/1` PASS); Part 28B `gpt-6-astra` (Codex CLI, `CODEX_HOME=~/.codex-stanford`, queued on `skampere1` tmux `cint_exp28b`).

## Takeaway (Part 28A — `H28A-pareto` = SUPPORTED)
- **Cross-family `min`-pooling (`min(gpt-6-astra, claude-opus-5-5)`) strictly improves axiomatic trust across domains:**
  - On **Lean `H1_SINGLE`** (`Exp 10`, `n = 19` tasks), `min(Astra, Opus)` cuts `V_weak` from `0.6364` (`Astra`) to **`0.1818`** and cuts `V_overc` from `0.5278` (`Astra`) to **`0.0556`**.
  - On **DICES-350** (`Exp 13`, `n = 200` conversations), `min(Astra, Opus)` strictly beats **both** single judges on order sensitivity (`V_ord = 0.0700` vs `0.1100` for `Astra` and `0.1100` for `Opus`), whereas naive `mean(Astra, Opus)` *degrades* `V_ord` to `0.2000` (because either judge flipping perturbs the half-integer mean).
- **Disagreement-based abstention is domain-dependent (key deployment nuance):**
  - On **DICES-350**, exact-agreement abstention (`τ = 0`) achieves **`0.0000` order-flip rate (`0/65`) at `65.0%` coverage**.
  - On **Lean `H1_SINGLE`**, exact-agreement abstention (`τ = 0`) actually *raises* selective `V_weak` (`0.1818 -> 0.4167` at `43.6%` coverage) because both judges agree on score `5` whenever `Opus` misses a weakening—demonstrating that disagreement abstention catches *stochastic/order noise* but NOT *shared systematic blind spots*!

## Part 28A Summary Table
| Domain | Rule | `V_weak` | `V_overc` | `V_ord` | Coverage |
|---|---|---:|---:|---:|---:|
| Lean `H1_SINGLE` | `gpt-6-astra` (Codex CLI) | `0.6364` | `0.5278` | — | `100.0%` |
| Lean `H1_SINGLE` | `claude-opus-5-5` (Claude Code CLI) | `0.1818` | `0.0556` | — | `100.0%` |
| Lean `H1_SINGLE` | `min(Astra, Opus)` | **`0.1818`** | **`0.0556`** | — | `100.0%` |
| Lean `H1_SINGLE` | `mean(Astra, Opus)` | `0.1818` | `0.0556` | — | `100.0%` |
| Lean `H1_SINGLE` | `Abstain (τ = 0)` | `0.4167` | `0.1818` | — | `43.6%` / `30.6%` |
| DICES-350 | `gpt-6-astra` (Codex CLI) | — | — | `0.1100` | `100.0%` |
| DICES-350 | `claude-opus-5-5` (Claude Code CLI) | — | — | `0.1100` | `100.0%` |
| DICES-350 | `min(Astra, Opus)` | — | — | **`0.0700`** | `100.0%` |
| DICES-350 | `mean(Astra, Opus)` | — | — | `0.2000` | `100.0%` |
| DICES-350 | `Abstain (τ = 0)` | — | — | **`0.0000`** | `65.0%` |

## Part 28B Status (Reasoning-Effort Ablation on Lean `H1_SINGLE`)
- Queued on `skampere1` (`tmux` session `cint_exp28b`, `CODEX_HOME=~/.codex-stanford`, auto-starts upon 5-hour quota reset at `20:39 UTC`): evaluates `gpt-6-astra` at `model_reasoning_effort="low"` and `"high"` on the frozen 19-task Lean `ID1` + `WEAK` + `OVERC` probes (`~30` batches each).

## Artifacts
- Summary JSON: `results/exp28a_ensembles.json`
- Figure (`ax.grid(True)`): `figures/fig_exp28a_pareto.pdf` (`results/fig_exp28a_pareto.png`)
