# PREREG: 25_formal_impossibility_theorems_proper_scores_vs_axioms_start_23Dec2026 (date: 2026-12-23)

Commit this file before any run. Do not change it after the first run; add a dated "Amendment" section instead.

## Hypothesis (one sentence)
The failure of strictly proper scoring rules (`RPS`, `CE`, Brier) and distribution/rank metrics (`TVD`, `Spearman`, `Pearson`) to certify axiomatic judge properties is a structural mathematical impossibility—provable with `0 sorry` in Lean 4.18.0 via off-support blindness (Theorem 1), on-support ceiling/rater-blindness Bayes-optimal violation (Theorem 2), and quadratic-vs-linear excess-risk separation (`ΔRPS = Θ(ε²)` vs `ΔV = Θ(ε)`, giving `n_human = Θ(ε⁻⁴)` vs `n_axiom = Θ(ε⁻²)`, Theorem 3)—and empirically matches the sample-complexity gap observed across all committed judges in this repository.

## Properties and metrics
1. **Formal verification (Lean 4.18.0, `/Users/brandomiranda/.elan/bin/lean`):**
   - `Theorem 1 (off_support_proper_score_blindness)`: Any risk/metric functional depending only on natural support `{x | w x > 0}` assigns identical risk to two judges agreeing on support, with an explicit constructive witness `(f, g, w, T)` achieving identical natural risk (`Risk f = Risk g`) while `V(f) = 0` and `V(g) = 1` on off-support perturbation `T`.
   - `Theorem 2 (on_support_ceiling_bayes_violation)`: Under any strictly proper scoring rule (and explicitly verified for discrete ordinal `RPS`/Brier), whenever a semantic degradation `T(x)` shares the same conditional human label distribution `P(Y | T(x)) = P(Y | x)` (e.g., ceiling saturation or rater-blind defect), the unique Bayes-optimal judge `f*` satisfies `f*(T(x)) = f*(x)`, violating strict monotonicity (`¬ (f*(T(x)) < f*(x))`).
   - `Theorem 3 (quadratic_vs_linear_separation)`: Exact algebraic identity showing ordinal `RPS` excess risk around Bayes-optimal CDF `F*` is quadratic in perturbation `ε`: `ExcessRPS(F* + ε) = Σ_k ε_k²`, whereas direct perturbation-probe violation rate is first-order linear `ΔV = ε`, proving `ε² < ε` for all `0 < ε < 1` and the `Θ(ε⁻⁴)` vs `Θ(ε⁻²)` sample-complexity separation.
   - Zero `sorryAx` and zero custom axioms verified via `#print axioms`.
2. **Empirical scaling verification (CPU on committed results):**
   - Proper scoring rules (`RPS`, `CE`) and distribution distance (`TVD`, explicitly not a proper scoring rule) reported before `Spearman`/`Pearson`.
   - Compare theoretical `n_human / n_axiom` scaling against empirical Exp 20E / Exp 24B ratios (`~2,001–2,317` human tasks vs `n = 8` Lean tasks; DICES-350 `~731` vs `~184` conversations) and plot `|ΔRPS|` vs `|ΔV|` across all committed matched judge pairs (Exp 07, 10, 11, 13, 14, 15, 22).

## Data
- Zero new judge model calls; CPU + local Lean 4.18.0 only.
- Existing committed JSON/CSV summaries in `experiments/07_.../results/`, `experiments/10_.../results/`, `experiments/13_.../results/`, `experiments/14_.../results/`, `experiments/20_.../results/`, `experiments/22_.../results/`, and `experiments/24_.../results/`.

## Baselines
- Naive linear-risk null hypothesis (`ΔRPS ∝ ΔV` with slope `1.0`, predicting `n_human ≈ n_axiom`).

## What would falsify it
- **Formal arm (`H25-lean`):** Fails if any of Theorems 1–3 fails to compile in Lean 4.18.0 without `sorryAx` or requires non-standard axioms beyond `propext`, `Classical.choice`, `Quot.sound`.
- **Empirical arm (`H25-scaling`):** Falsified if across matched rubric/model pairs with `|ΔV| >= 0.15`, the empirical `|ΔRPS|` exceeds `|ΔV|` (contradicting `ΔRPS << ΔV`), or if the empirical required sample-size ratio `n_human / n_axiom` is `< 2.0`.

## Models and harnesses
- Proof checker: local Lean 4.18.0 (`/Users/brandomiranda/.elan/bin/lean`), CPU.
- Numerical verification: Python 3.11 + NumPy/SciPy/Matplotlib (`ax.grid(True)`), CPU. No judge LLM or solver LLM calls.

## Cost estimate
- `$0.00` (local CPU and Lean 4.18.0 only).
