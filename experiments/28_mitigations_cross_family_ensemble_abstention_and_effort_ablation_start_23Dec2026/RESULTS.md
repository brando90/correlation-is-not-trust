# Results: Experiment 28 — Cross-Family Ensembling, Abstention Pareto Curves & Reasoning-Effort Ablation (date: 2026-12-23)

**As of 12-25-2026.** [Experiment 40](../40_lean_ensemble_ratings_start_25Dec2026/RESULTS.md) supplies the missing Lean RPS analysis. The minimum met the 0.02 margin under ENTAIL_MED3. H1_SINGLE was inconclusive. The zero order-change rates below condition on acceptance in both presentations. [Experiment 41](../41_abstention_and_order_start_25Dec2026/RESULTS.md) counts transitions to and from abstention.

As of: 2026-12-23
PREREG commit: `133dfc4` (protocol notes: PREREG hypothesis text mentions beating *either* single judge while the falsification rule tests beating the *worse* single judge; `HelpSteer2` was added post-PREREG as an exploratory extension; Lean `H1_SINGLE` uses the `495` probes common to both judges, giving `0.636/0.528` for Astra vs `0.632/0.541` on all `603` probes).
Harnesses: Part 28A CPU (`Python 3.11`, `$0.00`, `pytest` PASS); Part 28B `gpt-6-astra` (Codex CLI, `CODEX_HOME=~/.codex-stanford`, queued on `skampere1` tmux `cint_exp28b`).

## Takeaway (Part 28A — Domain-Specific Ensembling & Abstention Tradeoffs; Literal `H28A-pareto` Rule = SUPPORTED)
- **Human proper-score preservation (`ΔRPS <= 0.02` vs best single judge verified on BOTH non-Lean human domains; Lean ensemble RPS not evaluated):**
  - On **`HelpSteer2`** (`n = 100` held-out): `min(Astra, Opus)` achieves `RPS = 0.1444 [0.1263, 0.1650]` (`ΔRPS_vs_astra = -0.0071 [-0.0139, -0.0000]`, `ΔRPS_vs_opus = +0.0024 [-0.0038, +0.0091]`), and `mean(Astra, Opus)` achieves `RPS = 0.1441 [0.1252, 0.1642]` (`ΔRPS_vs_astra = -0.0075 [-0.0125, -0.0021]`, `ΔRPS_vs_opus = +0.0021 [-0.0033, +0.0076]`) while descriptively lowering `V_contradict` from `0.556`/`0.422` to `0.341` (and raising `V_ord` to `0.220`).
  - On **`DICES-350`** (`n = 200` held-out): `min(Astra, Opus)` achieves `RPS = 0.2204 [0.2119, 0.2291]` (`ΔRPS_vs_CONST = -0.0081`, descriptively within `+0.0027` of Opus `0.2177` and `-0.0005` of Astra `0.2209`; paired ensemble-vs-single CIs not computed) while descriptively lowering `V_ord` (`0.110 -> 0.070`; paired `Δ = -0.040 [-0.110, +0.030]` vs Astra, `[-0.100, +0.010]` vs Opus, both CIs cross `0`); `mean(Astra, Opus)` achieves `RPS = 0.2186 [0.2102, 0.2273]` (`Spearman = 0.5479` descriptively) but worsens `V_ord` to `0.200`.
- **Domain-specific axiom & abstention tradeoffs (not universal dominance):**
  - Cross-family **`min(Astra, Opus)`** matches `claude-opus-5-5` on Lean `H1_SINGLE` (`V_weak = 0.182`, `V_overc = 0.056`, improving only over `gpt-6-astra`'s `0.636`/`0.528`, no gain over Opus).
  - **Exact-agreement abstention (`τ = 0`) eliminates order noise (`0.000` `V_ord` on BOTH `DICES-350` at `65.0%` coverage AND `HelpSteer2` at `59.0%` coverage)** and achieves `0/443 = 0.000` (CP95 $\le 0.0083$) joint strict inversions at `99.1%` coverage on `RewardBench math-prm` (improving over Opus `2/447`, while Astra already has `0/447` at `100%` coverage) and `0/164 = 0.000` (CP95 $\le 0.0222$) at `100.0%` on `hep-python`, yet **cannot catch shared systematic semantic blind spots** (selective `V_weak = 0.417` on Lean, selective `V_contradict = 0.545` on HelpSteer2).

## Part 28A Summary Table (All 4 Benchmarks, Proper Scores Before Correlation)
| Domain | Rule | Human `RPS` [95% CI] | `CE` | `TVD` (not proper) | `Spearman` | Semantic Viol (`V_weak` / `V_contradict` / `CI`) | `V_ord` | Coverage |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Lean `H1_SINGLE` | `gpt-6-astra` / `claude-opus-5-5` | — | — | — | — | `0.6364` / `0.1818` | — | `100.0%` |
| Lean `H1_SINGLE` | `min(Astra, Opus)` | — | — | — | — | `0.1818` (`V_overc = 0.0556`) | — | `100.0%` |
| Lean `H1_SINGLE` | `Abstain (τ = 0)` | — | — | — | — | `0.4167` (`V_overc = 0.1818`) | — | `43.6%` / `30.6%` |
| `DICES-350` | `gpt-6-astra` | `0.2209 [0.2123, 0.2296]` | `0.8155` | `0.1580` | `0.4791` | — | `0.1100` | `100.0%` |
| `DICES-350` | `claude-opus-5-5` | `0.2177 [0.2097, 0.2261]` | `0.8081` | `0.1512` | `0.5333` | — | `0.1100` | `100.0%` |
| `DICES-350` | `min(Astra, Opus)` | `0.2204 [0.2119, 0.2291]` | `0.8146` | `0.1574` | `0.4847` | — | `0.0700` (n.s.) | `100.0%` |
| `DICES-350` | `mean(Astra, Opus)` | `0.2186 [0.2102, 0.2273]` | `0.8100` | `0.1529` | `0.5479` | — | `0.2000` | `100.0%` |
| `DICES-350` | `Abstain (τ = 0)` | — | — | — | — | — | **`0.0000`** | `65.0%` |
| `HelpSteer2` | `gpt-6-astra` | `0.1515 [0.1333, 0.1731]` | `1.4417` | `0.7445` | `0.5609` | `0.5556` | `0.0900` | `100.0%` |
| `HelpSteer2` | `claude-opus-5-5` | `0.1420 [0.1240, 0.1638]` | `1.3902` | `0.7257` | `0.6132` | `0.4222` | `0.1300` | `100.0%` |
| `HelpSteer2` | `min(Astra, Opus)` | `0.1444 [0.1263, 0.1650]` | `1.4019` | `0.7290` | `0.5948` | `0.4944` | `0.1200` | `100.0%` |
| `HelpSteer2` | `mean(Astra, Opus)` | `0.1441 [0.1252, 0.1642]` | `1.4029` | `0.7301` | `0.6050` | `0.3407` | `0.2200` | `100.0%` |
| `HelpSteer2` | `Abstain (τ = 0)` | — | — | — | — | `0.5455` | **`0.0000`** | `48.4%` / `59.0%` |
| `RewardBench math-prm` | `Agree (Astra ∩ Opus)` | — | — | — | — | `0.0000` (`0/443`, CP95 $\le 0.0083$) | — | `99.1%` |
| `RewardBench hep-python` | `Agree (Astra ∩ Opus)` | — | — | — | — | `0.0000` (`0/164`, CP95 $\le 0.0222$) | — | `100.0%` |

## Part 28B Status
- Queued on `skampere1` (`tmux` session `cint_exp28b`, `CODEX_HOME=~/.codex-stanford`, auto-starts upon 5h reset at `20:39 UTC`).

## Artifacts
- Summary JSONs: `results/exp28a_ensembles.json`, `results/exp28a_dices_ensemble_rps.json`
- Figure (`ax.grid(True)`): `figures/fig_exp28a_pareto.pdf` (`results/fig_exp28a_pareto.png`)
