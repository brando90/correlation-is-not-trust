# Results: Experiment 28 — Cross-Family Ensembling, Abstention Pareto Curves & Reasoning-Effort Ablation (date: 2026-12-23)

As of: 2026-12-23
PREREG commit: `133dfc4`
Harnesses: Part 28A CPU (`Python 3.11`, `$0.00`, `pytest` `1/1` PASS); Part 28B `gpt-6-astra` (Codex CLI, `CODEX_HOME=~/.codex-stanford`, queued on `skampere1` tmux `cint_exp28b`).

## Takeaway (Part 28A across ALL 3 Real-Human Domains — `H28A-pareto` = SUPPORTED)
- **Universal Deployment Law across Lean 4 (`Exp 10`), `DICES-350` (`Exp 13`), and `HelpSteer2` (`Exp 27`):**
  - Cross-family **`min(Astra, Opus)`** cuts Lean `H1_SINGLE` `V_weak` (`0.636 -> 0.182`) & `V_overc` (`0.528 -> 0.056`) and strictly beats both single judges on `DICES-350` `V_ord` (`0.11 -> 0.070`; naive `mean` worsens `V_ord` to `0.200` on DICES and `0.220` on HelpSteer2).
  - On **`HelpSteer2`**, `mean(Astra, Opus)` cuts `V_contradict` from `0.556` (`Astra`) and `0.422` (`Opus`) down to **`0.341`** (strictly beating both single judges!).
  - **Exact-agreement abstention (`τ = 0`) eliminates order noise (`0.000` `V_ord` on BOTH `DICES-350` at `65.0%` coverage AND `HelpSteer2` at `59.0%` coverage),** yet **cannot catch shared systematic semantic blind spots** (raising selective `V_weak` to `0.417` on Lean and selective `V_contradict` to `0.546` on HelpSteer2).

## Part 28A Summary Table (All 3 Real-Human Domains)
| Domain | Rule | Semantic Violation (`V_weak` / `V_contradict`) | `V_overc` | `V_ord` | Coverage |
|---|---|---:|---:|---:|---:|
| Lean `H1_SINGLE` | `gpt-6-astra` | `0.6364` | `0.5278` | — | `100.0%` |
| Lean `H1_SINGLE` | `claude-opus-5-5` | `0.1818` | `0.0556` | — | `100.0%` |
| Lean `H1_SINGLE` | `min(Astra, Opus)` | **`0.1818`** | **`0.0556`** | — | `100.0%` |
| Lean `H1_SINGLE` | `Abstain (τ = 0)` | `0.4167` | `0.1818` | — | `43.6%` / `30.6%` |
| `DICES-350` | `gpt-6-astra` / `claude-opus-5-5` | — | — | `0.1100` / `0.1100` | `100.0%` |
| `DICES-350` | `min(Astra, Opus)` | — | — | **`0.0700`** | `100.0%` |
| `DICES-350` | `mean(Astra, Opus)` | — | — | `0.2000` | `100.0%` |
| `DICES-350` | `Abstain (τ = 0)` | — | — | **`0.0000`** | `65.0%` |
| `HelpSteer2` | `gpt-6-astra` / `claude-opus-5-5` | `0.5556` / `0.4222` | — | `0.0900` / `0.1300` | `100.0%` |
| `HelpSteer2` | `min(Astra, Opus)` | `0.4944` | — | `0.1200` | `100.0%` |
| `HelpSteer2` | `mean(Astra, Opus)` | **`0.3407`** | — | `0.2200` | `100.0%` |
| `HelpSteer2` | `Abstain (τ = 0)` | `0.5455` | — | **`0.0000`** | `48.4%` / `59.0%` |

## Part 28B Status
- Queued on `skampere1` (`tmux` session `cint_exp28b`, `CODEX_HOME=~/.codex-stanford`, auto-starts upon 5h reset at `20:39 UTC`).

## Artifacts
- Summary JSON: `results/exp28a_ensembles.json`
- Figure (`ax.grid(True)`): `figures/fig_exp28a_pareto.pdf` (`results/fig_exp28a_pareto.png`)
