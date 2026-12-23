# Results: Experiment 25 — Formal Impossibility Theorems & Quadratic-vs-Linear Sample-Complexity Separation (date: 2026-12-23)

As of: 2026-12-23  
PREREG commit: `133dfc4`  
Harnesses: local Lean 4.18.0 (`/Users/brandomiranda/.elan/bin/lean`, CPU, `$0.00`) + Python 3.11 empirical verification (`pytest` `2/2` PASS).

## Takeaway
- **`H25-lean` = SUPPORTED (`0 sorry`, `7` theorems + `1` concrete `thresholdRPSRule` instance in Lean 4.18.0; `6` top-level declarations verified via `#print axioms` using standard axioms only):** We formally proved off-support blindness of every natural-support risk functional (`off_support_indistinguishable`, `off_support_proper_score_blindness`), on-support ceiling/rater-blindness Bayes-optimal violation under ANY strictly proper scoring rule (`on_support_ceiling_bayes_violation`, instantiated concretely for discrete threshold Ranked Probability Score `thresholdRPSRule`), exact orthogonal quadratic decomposition of ordinal `RPS` excess risk (`ordinal_rps_excess_eq_sum_sq`: $\Delta\mathrm{RPS} = \sum_k \varepsilon_k^2$), and the exact scaled-integer inequalities $\delta^2 < \delta$ and $\delta^4 < \delta^2$ (`quadratic_vs_linear_separation`, $\delta = \varepsilon/D \in (0,1)$), which at fixed variance yield the $n_{\text{human}} = \Theta(\varepsilon^{-4})$ vs $n_{\text{axiom}} = \Theta(\varepsilon^{-2})$ sample-complexity separation.
- **`H25-scaling` = SUPPORTED:** Across all `8/8` committed matched contrasts with $|\Delta V| \ge 0.15$ (Exp 20A, Exp 22A0, Exp 24B), $|\Delta\mathrm{RPS}|$ is at most **2.95%** of $|\Delta V|$ (`max |ΔRPS|/|ΔV| = 0.0295`). Empirical sample-complexity ratios match the theoretical separation: **4.0×** on DICES-350 (`731` vs `184` conversations) and **280×–290×** on Lean (`2,239–2,317` vs `8` tasks).

## Machine-Checked Lean 4.18.0 Verification (`lean/FormalImpossibility.lean`)
| Theorem | Result | Axioms (`#print axioms`) |
|---|---|---|
| `off_support_indistinguishable` | Checked (`0 sorry`) | `[propext]` |
| `off_support_proper_score_blindness` | Checked (`0 sorry`) | `[propext]` |
| `on_support_ceiling_bayes_violation` | Checked (`0 sorry`) | `[propext, Classical.choice, Quot.sound]` |
| `ordinal_rps_excess_eq_sum_sq` | Checked (`0 sorry`) | `[propext, Quot.sound]` |
| `quadratic_vs_linear_separation` | Checked (`0 sorry`) | `[propext]` |
| `thresholdRPSRule` | Checked (`0 sorry`) | `[propext, Quot.sound]` |

## Empirical Quadratic-vs-Linear Contrast Table
| Matched Contrast | Domain | $|\Delta\mathrm{RPS}|$ | $|\Delta V|$ | $|\Delta\mathrm{RPS}| / |\Delta V|$ |
|---|---|---:|---:|---:|
| Exp 20A: `gpt-6-astra` (`ENTAIL_MED3` vs `H1`) | Lean | `0.0042` | `0.5307` | `0.0079` |
| Exp 20A: `claude-opus-5-5` (`ENTAIL_MED3` vs `H1`) | Lean | `0.0058` | `0.2895` | `0.0202` |
| Exp 20A: `Qwen3.6-27B` (`ENTAIL_MED3` vs `H1`) | Lean | `0.0050` | `0.2105` | `0.0239` |
| Exp 22A0: `gpt-6-astra` (`ENTAIL_SINGLE` vs `H1`) | Lean | `0.0029` | `0.5088` | `0.0057` |
| Exp 22A0: `claude-opus-5-5` (`ENTAIL_SINGLE` vs `H1`) | Lean | `0.0074` | `0.2895` | `0.0255` |
| Exp 22A0: `Qwen3.6-27B` (`ENTAIL_SINGLE` vs `H1`) | Lean | `0.0054` | `0.1842` | `0.0295` |
| Exp 24A: `Qwen3.6-27B` (greedy vs `temp=0.6`) | DICES-350 | `0.0005` | `0.0700` | `0.0067` |
| Exp 24B: `Opus` vs `Astra` (Exp 10 distinct) | Lean | `0.0010` | `0.2851` | `0.0034` |
| Exp 24B: `Opus` vs `Astra` (executed top-2) | Lean | `0.0009` | `0.2851` | `0.0033` |

## Artifacts
- Lean source: `lean/FormalImpossibility.lean`
- Summary JSON: `results/exp25_scaling_summary.json`
- Figure (`ax.grid(True)`): `figures/fig_exp25_quadratic_vs_linear.pdf` (`results/fig_exp25_quadratic_vs_linear.png`)
