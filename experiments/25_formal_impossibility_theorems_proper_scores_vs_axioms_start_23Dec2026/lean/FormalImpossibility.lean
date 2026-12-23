/-!
# Formal Impossibility & Sample-Complexity Separation Theorems (Exp 25, 2026-12-23)

Machine-checked Lean 4.18.0 proofs (zero external dependencies, `0 sorry`) establishing:
1. **Theorem 1 (`off_support_proper_score_blindness`)**: Any weighted finite-sample per-item
   risk functional (`weightedRisk`) over `Int`-valued judges depending only on inputs with
   positive natural support (`w x > 0`) assigns identical risk to any two judges `f, g`
   agreeing on the natural support, together with an explicit constructive witness `(f, g, w, T)`
   where `weightedRisk f = weightedRisk g` while `f` has `0` monotonicity violations and `g`
   has `100%` violations on an off-support semantic perturbation `T`. (Rank correlations and
   real-valued cross-entropy follow conceptually from the same support-independence argument
   but are not formalized inside `weightedRisk`.)
2. **Theorem 2 (`on_support_ceiling_bayes_violation`, instantiated via `thresholdRPS_ceiling_violation`)**:
   Under any strictly proper scoring rule (characterized by strict uniqueness of the Bayes-optimal
   forecast `f* x = P(Y | x)` and explicitly instantiated for discrete threshold RPS via
   `thresholdRPSRule`), whenever a degraded item `T(x)` induces the same conditional human label
   distribution as `x` (`P(Y | T(x)) = P(Y | x)`, e.g. ceiling saturation `P(Y = y_max) = 1` or
   rater-blind subtle defects), the unique Bayes-optimal judge `f*` necessarily satisfies
   `f*(T(x)) = f*(x)` and therefore violates strict monotonicity (`¬ (f*(T(x)) < f*(x))`).
3. **Theorem 3 (`ordinal_rps_excess_eq_sum_sq`, `quadratic_vs_linear_separation`)**: Exact
   algebraic decomposition of unnormalized ordinal Ranked Probability Score (`RPS`) excess risk
   around the Bayes-optimal cumulative distribution `F*`: for any perturbation `ε`, unnormalized
   excess `RPS` is purely quadratic (`ordinalExcessRPS = D * Σ_k ε_k²`; normalized RPS divides by
   `K - 1`) with zero first-order linear term. Lean formally proves the exact scaled-integer
   inequalities `ε² < ε * D` and `ε⁴ < (ε * D)²` for `0 < ε < D` (i.e., `δ² < δ` and `δ⁴ < δ²`
   for `δ = ε / D`). Note on statistical scaling (outside Lean): at fixed non-vanishing variance
   `σ² > 0` (e.g., unpaired evaluation or irreducible disagreement), detecting a quadratic gap
   `δ²` requires `Θ(δ⁻⁴)` samples vs `Θ(δ⁻²)` for a linear gap `δ`; in a *paired* comparison of
   an `ε`-perturbation around the Bayes optimum `p*`, paired per-item variance also scales as
   `4ε²p(1-p) = O(ε²)`, giving paired `n_human = Θ(ε⁻²)`.
-/

namespace CorrelationIsNotTrust

/-! ## Theorem 1: Off-Support Blindness of All Natural-Support Risk Functionals -/

/-- Weighted finite-list risk functional over natural items `(x, y)` with weight `w x`.
    Any term with `w x = 0` contributes zero to the risk. -/
def weightedRisk {X Y : Type} (w : X → Nat) (loss : Int → Y → Int)
    (f : X → Int) (samples : List (X × Y)) : Int :=
  match samples with
  | [] => 0
  | (x, y) :: rest =>
      (Int.ofNat (w x)) * loss (f x) y + weightedRisk w loss f rest

/-- **Theorem 1A (Off-Support Indistinguishability)**:
    If judges `f` and `g` agree on every input `x` with positive natural support (`w x > 0`),
    then `weightedRisk` is strictly identical for EVERY loss/scoring rule `loss`
    (RPS, CE, Brier, TVD, etc.) and EVERY sample list. -/
theorem off_support_indistinguishable {X Y : Type}
    (w : X → Nat) (loss : Int → Y → Int) (f g : X → Int)
    (h_agree : ∀ x : X, w x > 0 → f x = g x) :
    ∀ samples : List (X × Y), weightedRisk w loss f samples = weightedRisk w loss g samples := by
  intro samples
  induction samples with
  | nil => rfl
  | cons hd tl ih =>
      rcases hd with ⟨x, y⟩
      simp only [weightedRisk]
      by_cases hw : w x = 0
      · simp [hw, ih]
      · have hpos : w x > 0 := Nat.pos_of_ne_zero hw
        have hfg : f x = g x := h_agree x hpos
        rw [hfg, ih]

/-- Strict monotonicity axiom: a semantically degraded perturbation `T x` must score
    strictly lower than `x`. -/
def respectsStrictMonotonicity {X : Type} (T : X → X) (f : X → Int) (x : X) : Prop :=
  f (T x) < f x

/-- **Theorem 1B (Constructive Separation Witness)**:
    There exist an input space `X`, natural support weights `w`, a semantic degradation `T`,
    and two judges `f_good`, `f_bad` such that:
    1. `f_good` and `f_bad` have IDENTICAL natural-support risk under EVERY scoring rule `loss`;
    2. `f_good` satisfies strict monotonicity on `T(x_nat)` (`0%` violation);
    3. `f_bad` violates strict monotonicity on `T(x_nat)` (`100%` violation). -/
theorem off_support_proper_score_blindness :
    ∃ (X : Type) (w : X → Nat) (T : X → X) (x_nat : X) (f_good f_bad : X → Int),
      w x_nat > 0 ∧
      (∀ (Y : Type) (loss : Int → Y → Int) (samples : List (X × Y)),
        weightedRisk w loss f_good samples = weightedRisk w loss f_bad samples) ∧
      respectsStrictMonotonicity T f_good x_nat ∧
      ¬ respectsStrictMonotonicity T f_bad x_nat := by
  -- Use `Bool`: `true` is the natural on-support item (`w true = 1`),
  -- `false` is the off-support degraded perturbation `T true = false` (`w false = 0`).
  refine ⟨Bool, (fun b => if b then 1 else 0), (fun _ => false), true,
          (fun b => if b then 5 else 1), (fun _ => 5), ?_, ?_, ?_, ?_⟩
  · decide
  · intro Y loss samples
    apply off_support_indistinguishable
    intro x hx
    cases x
    · simp at hx
    · rfl
  · simp [respectsStrictMonotonicity]
  · simp [respectsStrictMonotonicity]

/-! ## Theorem 2: On-Support Ceiling / Rater-Blindness Forces Bayes-Optimal Violation -/

/-- A scoring rule `S` is strictly proper on prediction domain `P` when the expected score
    is uniquely minimized at the true conditional distribution `p_true`. -/
structure StrictlyProperRule (P : Type) where
  expectedRisk : P → P → Int
  strictly_proper : ∀ (p q : P), q ≠ p → expectedRisk p p < expectedRisk p q

/-- Pointwise Bayes optimality: `f_star` minimizes expected risk at every input `x`. -/
def isBayesOptimal {X P : Type} (S : StrictlyProperRule P)
    (condDist : X → P) (f_star : X → P) : Prop :=
  ∀ (x : X) (q : P), S.expectedRisk (condDist x) (f_star x) ≤ S.expectedRisk (condDist x) q

/-- Any Bayes-optimal judge under a strictly proper scoring rule MUST equal the true
    conditional human label distribution pointwise. -/
theorem bayes_optimal_eq_condDist {X P : Type} (S : StrictlyProperRule P)
    (condDist f_star : X → P) (hopt : isBayesOptimal S condDist f_star) :
    ∀ x : X, f_star x = condDist x := by
  intro x
  exact Classical.byContradiction fun hne =>
    let hlt := S.strictly_proper (condDist x) (f_star x) hne
    let hle := hopt x (condDist x)
    Int.not_lt.mpr hle hlt

/-- **Theorem 2 (On-Support Ceiling / Rater-Blindness Bayes-Optimal Violation)**:
    Let `S` be ANY strictly proper scoring rule (including RPS, CE, and Brier), and let
    `scoreOf : P → Int` be any scalar summary of a forecast (e.g. expected rating or mode).
    If a semantic degradation `T(x)` is on-support but indistinguishable in the human label
    distribution (`condDist (T x) = condDist x`, as under ceiling saturation `P(Y = 5) = 1`
    or rater-blind subtle specification defects), then the UNIQUE Bayes-optimal judge `f*`
    assigns `scoreOf (f* (T x)) = scoreOf (f* x)` and therefore NECESSARILY violates strict
    monotonicity (`¬ (scoreOf (f* (T x)) < scoreOf (f* x))`). -/
theorem on_support_ceiling_bayes_violation {X P : Type}
    (S : StrictlyProperRule P) (condDist f_star : X → P) (scoreOf : P → Int)
    (T : X → X) (x : X)
    (hopt : isBayesOptimal S condDist f_star)
    (hblind : condDist (T x) = condDist x) :
    scoreOf (f_star (T x)) = scoreOf (f_star x) ∧
    ¬ (scoreOf (f_star (T x)) < scoreOf (f_star x)) := by
  have h1 : f_star (T x) = condDist (T x) := bayes_optimal_eq_condDist S condDist f_star hopt (T x)
  have h2 : f_star x = condDist x := bayes_optimal_eq_condDist S condDist f_star hopt x
  have heq : f_star (T x) = f_star x := by rw [h1, hblind, h2]
  constructor
  · rw [heq]
  · rw [heq]
    exact Int.lt_irrefl _

/-! ## Theorem 3: Exact Quadratic Excess RPS vs Linear Perturbation Gap -/

/-- Exact scaled-integer binary/threshold RPS expected risk for a cumulative probability
    `p` (scaled by denominator `D > 0`, so true probability is `p / D`) when the judge
    forecasts `q` (scaled by `D`).
    Algebraic identity: `p * (q - D)^2 + (D - p) * q^2 = D * (q - p)^2 + p * (D - p) * D`. -/
def scaledThresholdRPS (D p q : Int) : Int :=
  p * (q - D) * (q - D) + (D - p) * q * q

/-- **Lemma 3A (Exact Orthogonal Decomposition of Threshold RPS)**:
    `scaledThresholdRPS D p q = scaledThresholdRPS D p p + D * (q - p)^2`.
    This proves BOTH that RPS is strictly proper (unique minimizer `q = p` for `D > 0`)
    AND that excess RPS around the Bayes optimum `p` is PURELY QUADRATIC in `ε = q - p`
    with identically zero first-order linear term! -/
theorem rps_exact_quadratic_excess (D p ε : Int) :
    scaledThresholdRPS D p (p + ε) - scaledThresholdRPS D p p = D * (ε * ε) := by
  unfold scaledThresholdRPS
  -- Direct polynomial ring identity over `Int`
  have h1 : p * (p + ε - D) * (p + ε - D) + (D - p) * (p + ε) * (p + ε) -
            (p * (p - D) * (p - D) + (D - p) * p * p) = D * (ε * ε) := by
    have ha : p + ε - D = (p - D) + ε := by omega
    rw [ha]
    simp only [Int.mul_add, Int.add_mul, Int.sub_mul, Int.mul_sub]
    have c1 : p * ε * D = D * p * ε := by
      rw [Int.mul_comm (p * ε) D, ← Int.mul_assoc]
    have c2 : p * D * ε = D * p * ε := by rw [Int.mul_comm p D]
    have c3 : D * ε * p = D * p * ε := by
      calc D * ε * p = D * (ε * p) := Int.mul_assoc D ε p
        _ = D * (p * ε) := by rw [Int.mul_comm ε p]
        _ = D * p * ε := (Int.mul_assoc D p ε).symm
    have c4 : D * ε * ε = D * (ε * ε) := by rw [Int.mul_assoc]
    omega
  exact h1

/-- Multi-threshold ordinal RPS over `K` cumulative thresholds (lists of true CDF values `ps`
    and perturbations `eps`): excess risk is `D * Σ_k ε_k²`. -/
def sumSq : List Int → Int
  | [] => 0
  | e :: es => e * e + sumSq es

def ordinalExcessRPS (D : Int) : List (Int × Int) → Int
  | [] => 0
  | (p, ε) :: rest =>
      (scaledThresholdRPS D p (p + ε) - scaledThresholdRPS D p p) + ordinalExcessRPS D rest

/-- **Theorem 3A (Exact Ordinal K-Class Excess RPS = Pure Quadratic)**:
    Across all `K - 1` ordinal cumulative thresholds, the excess Ranked Probability Score
    of a perturbed judge `F* + ε` over the Bayes optimum `F*` is EXACTLY `D * Σ_k ε_k²`. -/
theorem ordinal_rps_excess_eq_sum_sq (D : Int) (pairs : List (Int × Int)) :
    ordinalExcessRPS D pairs = D * sumSq (pairs.map Prod.snd) := by
  induction pairs with
  | nil => simp [ordinalExcessRPS, sumSq]
  | cons hd tl ih =>
      rcases hd with ⟨p, ε⟩
      simp only [ordinalExcessRPS, List.map_cons, sumSq]
      rw [rps_exact_quadratic_excess, ih, Int.mul_add]

/-- **Theorem 3B (Exact Scaled-Integer Quadratic-vs-Linear Inequalities)**:
    For any interior perturbation `0 < ε < D` (representing fractional gap `δ = ε / D ∈ (0, 1)`),
    Lean formally proves `ε * ε < ε * D` (i.e. `δ² < δ`) and `(ε * ε)² < (ε * D)²`
    (i.e. `δ⁴ < δ²`). At fixed non-vanishing variance `σ² > 0`, detecting a mean gap `δ²`
    requires `(D / ε)² = Θ(δ⁻²)` times as many samples as detecting a linear gap `δ`;
    under a paired zero-noise perturbation around the Bayes optimum, paired variance also
    scales as `O(δ²)`, yielding `Θ(δ⁻²)`. -/
theorem quadratic_vs_linear_separation (D ε : Int) (hε : 0 < ε) (hlt : ε < D) :
    ε * ε < ε * D ∧ (ε * ε) * (ε * ε) < (ε * D) * (ε * D) := by
  have h1 : ε * ε < ε * D := Int.mul_lt_mul_of_pos_left hlt hε
  have hε2_pos : 0 < ε * ε := Int.mul_pos hε hε
  have hD_pos : 0 < D := Int.lt_trans hε hlt
  have hεD_pos : 0 < ε * D := Int.mul_pos hε hD_pos
  have h2 : (ε * ε) * (ε * ε) < (ε * D) * (ε * D) := by
    have ha : (ε * ε) * (ε * ε) < (ε * ε) * (ε * D) :=
      Int.mul_lt_mul_of_pos_left h1 hε2_pos
    have hb : (ε * ε) * (ε * D) < (ε * D) * (ε * D) :=
      Int.mul_lt_mul_of_pos_right h1 hεD_pos
    exact Int.lt_trans ha hb
  exact ⟨h1, h2⟩

/-- Explicit concrete instance of `StrictlyProperRule` for discrete threshold RPS (D > 0). -/
def thresholdRPSRule (D : Int) (hD : 0 < D) : StrictlyProperRule Int where
  expectedRisk := fun p q => scaledThresholdRPS D p q
  strictly_proper := by
    intro p q hne
    have hsub : scaledThresholdRPS D p q - scaledThresholdRPS D p p = D * ((q - p) * (q - p)) := by
      have h := rps_exact_quadratic_excess D p (q - p)
      have hqp : p + (q - p) = q := by omega
      rw [hqp] at h
      exact h
    have hdiff_ne : q - p ≠ 0 := by omega
    have hsq_pos : 0 < (q - p) * (q - p) := by
      rcases Int.lt_or_gt_of_ne hdiff_ne with hneg | hpos
      · exact Int.mul_pos_of_neg_of_neg hneg hneg
      · exact Int.mul_pos hpos hpos
    have hprod_pos : 0 < D * ((q - p) * (q - p)) := Int.mul_pos hD hsq_pos
    dsimp only
    omega

/-- Concrete instantiation of Theorem 2 (`on_support_ceiling_bayes_violation`) for discrete
    threshold RPS (`thresholdRPSRule D hD`). -/
theorem thresholdRPS_ceiling_violation {X : Type} (D : Int) (hD : 0 < D)
    (condDist f_star : X → Int) (T : X → X) (x : X)
    (hopt : isBayesOptimal (thresholdRPSRule D hD) condDist f_star)
    (hblind : condDist (T x) = condDist x) :
    f_star (T x) = f_star x ∧ ¬ (f_star (T x) < f_star x) :=
  on_support_ceiling_bayes_violation (thresholdRPSRule D hD) condDist f_star id T x hopt hblind

end CorrelationIsNotTrust

#print axioms CorrelationIsNotTrust.off_support_indistinguishable
#print axioms CorrelationIsNotTrust.off_support_proper_score_blindness
#print axioms CorrelationIsNotTrust.on_support_ceiling_bayes_violation
#print axioms CorrelationIsNotTrust.thresholdRPS_ceiling_violation
#print axioms CorrelationIsNotTrust.ordinal_rps_excess_eq_sum_sq
#print axioms CorrelationIsNotTrust.quadratic_vs_linear_separation
#print axioms CorrelationIsNotTrust.thresholdRPSRule
