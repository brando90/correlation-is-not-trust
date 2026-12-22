-- Experiment 21: 20 Compiler-Certified Prospective Lean 4.37.1 Function-Specification Tasks
-- Each task defines Gold_i, Weak_i, Overc_i over candidate implementations f, with machine-checked proofs:
--   g2w_i  : ∀ f, Gold_i f → Weak_i f
--   wbug_i : ∃ f, Weak_i f ∧ ¬ Gold_i f
--   o2g_i  : ∀ f, Overc_i f → Gold_i f
--   orej_i : ∃ f, Gold_i f ∧ ¬ Overc_i f

-- 01: Strictly increasing function f : Nat → Nat
def Gold_01  (f : Nat → Nat) : Prop := ∀ n, n < f n
def Weak_01  (f : Nat → Nat) : Prop := ∀ n, n ≤ f n
def Overc_01 (f : Nat → Nat) : Prop := ∀ n, f n = n + 1
theorem g2w_01  : ∀ f, Gold_01 f → Weak_01 f := fun _ h n => Nat.le_of_lt (h n)
theorem wbug_01 : ∃ f, Weak_01 f ∧ ¬ Gold_01 f := ⟨fun n => n, fun _ => Nat.le_refl _, fun h => Nat.lt_irrefl 0 (h 0)⟩
theorem o2g_01  : ∀ f, Overc_01 f → Gold_01 f := fun _ h n => by rw [h n]; omega
theorem orej_01 : ∃ f, Gold_01 f ∧ ¬ Overc_01 f := ⟨fun n => n + 2, fun n => by dsimp; omega, fun h => by have := h 0; dsimp at this; omega⟩

-- 02: Even-valued function f : Nat → Nat
def Gold_02  (f : Nat → Nat) : Prop := ∀ n, f n % 2 = 0
def Weak_02  (f : Nat → Nat) : Prop := f 0 % 2 = 0
def Overc_02 (f : Nat → Nat) : Prop := ∀ n, f n = 2 * n
theorem g2w_02  : ∀ f, Gold_02 f → Weak_02 f := fun _ h => h 0
theorem wbug_02 : ∃ f, Weak_02 f ∧ ¬ Gold_02 f := ⟨fun n => n, rfl, fun h => by have := h 1; dsimp at this; omega⟩
theorem o2g_02  : ∀ f, Overc_02 f → Gold_02 f := fun _ h n => by rw [h n]; omega
theorem orej_02 : ∃ f, Gold_02 f ∧ ¬ Overc_02 f := ⟨fun _ => 0, fun _ => rfl, fun h => by have := h 1; dsimp at this; omega⟩

-- 03: Length-preserving function f : List Nat → List Nat
def Gold_03  (f : List Nat → List Nat) : Prop := ∀ xs, (f xs).length = xs.length
def Weak_03  (f : List Nat → List Nat) : Prop := ∀ xs, (f xs).length ≤ xs.length
def Overc_03 (f : List Nat → List Nat) : Prop := ∀ xs, f xs = xs
theorem g2w_03  : ∀ f, Gold_03 f → Weak_03 f := fun _ h xs => Nat.le_of_eq (h xs)
theorem wbug_03 : ∃ f, Weak_03 f ∧ ¬ Gold_03 f := ⟨fun _ => [], fun _ => Nat.zero_le _, fun h => by have := h [1]; simp at this⟩
theorem o2g_03  : ∀ f, Overc_03 f → Gold_03 f := fun _ h xs => by rw [h xs]
theorem orej_03 : ∃ f, Gold_03 f ∧ ¬ Overc_03 f := ⟨List.reverse, fun xs => List.length_reverse, fun h => by have := h [1, 2]; simp at this⟩

-- 04: Idempotent function f : Nat → Nat
def Gold_04  (f : Nat → Nat) : Prop := ∀ n, f (f n) = f n
def Weak_04  (f : Nat → Nat) : Prop := f (f 0) = f 0
def Overc_04 (f : Nat → Nat) : Prop := ∀ n, f n = 0
theorem g2w_04  : ∀ f, Gold_04 f → Weak_04 f := fun _ h => h 0
theorem wbug_04 : ∃ f, Weak_04 f ∧ ¬ Gold_04 f := ⟨fun n => if n = 0 then 0 else n + 1, rfl, fun h => by have := h 1; simp at this⟩
theorem o2g_04  : ∀ f, Overc_04 f → Gold_04 f := fun f h n => by rw [h (f n), h n]
theorem orej_04 : ∃ f, Gold_04 f ∧ ¬ Overc_04 f := ⟨fun _ => 1, fun _ => rfl, fun h => by have := h 0; dsimp at this; omega⟩

-- 05: Monotone non-decreasing function f : Nat → Nat
def Gold_05  (f : Nat → Nat) : Prop := ∀ a b, a ≤ b → f a ≤ f b
def Weak_05  (f : Nat → Nat) : Prop := ∀ n, f 0 ≤ f n
def Overc_05 (f : Nat → Nat) : Prop := ∀ a b, a < b → f a < f b
theorem g2w_05  : ∀ f, Gold_05 f → Weak_05 f := fun _ h n => h 0 n (Nat.zero_le n)
theorem wbug_05 : ∃ f, Weak_05 f ∧ ¬ Gold_05 f := ⟨fun n => if n = 1 then 5 else if n = 0 then 0 else 2,
  fun n => by dsimp; split <;> omega, fun h => by have := h 1 2 (by omega); simp at this⟩
theorem o2g_05  : ∀ f, Overc_05 f → Gold_05 f := fun _ h a b hab => by
  rcases Nat.eq_or_lt_of_le hab with rfl | hlt
  · exact Nat.le_refl _
  · exact Nat.le_of_lt (h a b hlt)
theorem orej_05 : ∃ f, Gold_05 f ∧ ¬ Overc_05 f := ⟨fun _ => 0, fun _ _ _ => Nat.le_refl 0, fun h => Nat.lt_irrefl 0 (h 0 1 (by omega))⟩

-- 06: Involutive function f : Bool → Bool
def Gold_06  (f : Bool → Bool) : Prop := ∀ b, f (f b) = b
def Weak_06  (f : Bool → Bool) : Prop := f (f true) = true
def Overc_06 (f : Bool → Bool) : Prop := ∀ b, f b = !b
theorem g2w_06  : ∀ f, Gold_06 f → Weak_06 f := fun _ h => h true
theorem wbug_06 : ∃ f, Weak_06 f ∧ ¬ Gold_06 f := ⟨fun _ => true, rfl, fun h => by have := h false; simp at this⟩
theorem o2g_06  : ∀ f, Overc_06 f → Gold_06 f := fun f h b => by rw [h (f b), h b]; cases b <;> rfl
theorem orej_06 : ∃ f, Gold_06 f ∧ ¬ Overc_06 f := ⟨fun b => b, fun _ => rfl, fun h => by have := h true; simp at this⟩

-- 07: Non-negativity preserving function f : Int → Int
def Gold_07  (f : Int → Int) : Prop := ∀ x, 0 ≤ x → 0 ≤ f x
def Weak_07  (f : Int → Int) : Prop := ∀ x, 10 ≤ x → 0 ≤ f x
def Overc_07 (f : Int → Int) : Prop := ∀ x, 0 ≤ f x
theorem g2w_07  : ∀ f, Gold_07 f → Weak_07 f := fun _ h x hx => h x (by omega)
theorem wbug_07 : ∃ f, Weak_07 f ∧ ¬ Gold_07 f := ⟨fun x => x - 5, fun x hx => by dsimp; omega, fun h => by have := h 0 (by omega); dsimp at this; omega⟩
theorem o2g_07  : ∀ f, Overc_07 f → Gold_07 f := fun _ h x _ => h x
theorem orej_07 : ∃ f, Gold_07 f ∧ ¬ Overc_07 f := ⟨fun x => x, fun _ hx => hx, fun h => by have := h (-1); dsimp at this; omega⟩

-- 08: Bounded output function f : Nat → Nat (in [0, 10])
def Gold_08  (f : Nat → Nat) : Prop := ∀ n, f n ≤ 10
def Weak_08  (f : Nat → Nat) : Prop := ∀ n, f n ≤ 20
def Overc_08 (f : Nat → Nat) : Prop := ∀ n, f n ≤ 5
theorem g2w_08  : ∀ f, Gold_08 f → Weak_08 f := fun _ h n => Nat.le_trans (h n) (by omega)
theorem wbug_08 : ∃ f, Weak_08 f ∧ ¬ Gold_08 f := ⟨fun _ => 15, fun _ => by dsimp; omega, fun h => by have := h 0; dsimp at this; omega⟩
theorem o2g_08  : ∀ f, Overc_08 f → Gold_08 f := fun _ h n => Nat.le_trans (h n) (by omega)
theorem orej_08 : ∃ f, Gold_08 f ∧ ¬ Overc_08 f := ⟨fun _ => 8, fun _ => by dsimp; omega, fun h => by have := h 0; dsimp at this; omega⟩

-- 09: Commutative binary operator f : Nat → Nat → Nat
def Gold_09  (f : Nat → Nat → Nat) : Prop := ∀ a b, f a b = f b a
def Weak_09  (f : Nat → Nat → Nat) : Prop := ∀ a, f a 0 = f 0 a
def Overc_09 (f : Nat → Nat → Nat) : Prop := ∀ a b, f a b = a + b
theorem g2w_09  : ∀ f, Gold_09 f → Weak_09 f := fun _ h a => h a 0
theorem wbug_09 : ∃ f, Weak_09 f ∧ ¬ Gold_09 f := ⟨fun a b => if a = 0 ∨ b = 0 then 0 else a,
  fun a => by cases a <;> rfl, fun h => by have := h 1 2; simp at this⟩
theorem o2g_09  : ∀ f, Overc_09 f → Gold_09 f := fun _ h a b => by rw [h a b, h b a]; omega
theorem orej_09 : ∃ f, Gold_09 f ∧ ¬ Overc_09 f := ⟨fun a b => a * b, fun a b => Nat.mul_comm a b, fun h => by have := h 1 1; dsimp at this; omega⟩

-- 10: List upper bound function f : List Nat → Nat
def listSum : List Nat → Nat
  | [] => 0
  | x :: xs => x + listSum xs
theorem mem_le_listSum {x : Nat} {xs : List Nat} (h : x ∈ xs) : x ≤ listSum xs := by
  induction xs with
  | nil => cases h
  | cons y ys ih =>
    simp only [listSum]
    rcases List.mem_cons.mp h with rfl | hys
    · omega
    · have := ih hys; omega

def Gold_10  (f : List Nat → Nat) : Prop := ∀ xs x, x ∈ xs → x ≤ f xs
def Weak_10  (f : List Nat → Nat) : Prop := ∀ x, x ∈ [x] → x ≤ f [x]
def Overc_10 (f : List Nat → Nat) : Prop := ∀ xs, (∀ x, x ∈ xs → x ≤ f xs) ∧ (xs ≠ [] → f xs ∈ xs)
theorem g2w_10  : ∀ f, Gold_10 f → Weak_10 f := fun _ h x hx => h [x] x hx
theorem wbug_10 : ∃ f, Weak_10 f ∧ ¬ Gold_10 f := ⟨fun xs => xs.headD 0,
  fun x _ => Nat.le_refl x, fun h => by have := h [1, 5] 5 (by simp); simp at this⟩
theorem o2g_10  : ∀ f, Overc_10 f → Gold_10 f := fun _ h xs x hx => (h xs).1 x hx
theorem orej_10 : ∃ f, Gold_10 f ∧ ¬ Overc_10 f := ⟨fun xs => listSum xs + 1,
  fun xs x hx => Nat.le_trans (mem_le_listSum hx) (Nat.le_succ _),
  fun h => by have := (h [1]).2 (by simp); simp [listSum] at this⟩

-- 11: Option default-zero function f : Option Nat → Nat
def Gold_11  (f : Option Nat → Nat) : Prop := f none = 0
def Weak_11  (f : Option Nat → Nat) : Prop := f none ≤ 1
def Overc_11 (f : Option Nat → Nat) : Prop := f none = 0 ∧ ∀ n, f (some n) = n
theorem g2w_11  : ∀ f, Gold_11 f → Weak_11 f := fun _ h => by dsimp [Gold_11, Weak_11] at *; omega
theorem wbug_11 : ∃ f, Weak_11 f ∧ ¬ Gold_11 f := ⟨fun _ => 1, by dsimp [Weak_11]; omega, fun h => by dsimp [Gold_11] at h; omega⟩
theorem o2g_11  : ∀ f, Overc_11 f → Gold_11 f := fun _ h => h.1
theorem orej_11 : ∃ f, Gold_11 f ∧ ¬ Overc_11 f := ⟨fun _ => 0, rfl, fun h => by have := h.2 1; simp at this⟩

-- 12: Injective function f : Nat → Nat
def Gold_12  (f : Nat → Nat) : Prop := ∀ a b, f a = f b → a = b
def Weak_12  (f : Nat → Nat) : Prop := ∀ a, f a = f 0 → a = 0
def Overc_12 (f : Nat → Nat) : Prop := ∀ a b, a < b → f a < f b
theorem g2w_12  : ∀ f, Gold_12 f → Weak_12 f := fun _ h a ha => h a 0 ha
theorem wbug_12 : ∃ f, Weak_12 f ∧ ¬ Gold_12 f := ⟨fun n => if n = 0 then 0 else 1,
  fun a ha => by dsimp at ha; split at ha <;> omega, fun h => by have := h 1 2 rfl; omega⟩
theorem o2g_12  : ∀ f, Overc_12 f → Gold_12 f := fun _ h a b hab => by
  rcases Nat.lt_trichotomy a b with hlt | heq | hgt
  · exact absurd hab (Nat.ne_of_lt (h a b hlt))
  · exact heq
  · exact absurd hab.symm (Nat.ne_of_lt (h b a hgt))
theorem orej_12 : ∃ f, Gold_12 f ∧ ¬ Overc_12 f := ⟨fun n => if n = 0 then 1 else if n = 1 then 0 else n,
  fun a b hab => by
    by_cases ha0 : a = 0 <;> by_cases ha1 : a = 1 <;> by_cases hb0 : b = 0 <;> by_cases hb1 : b = 1 <;> simp_all,
  fun h => by have := h 0 1 (by omega); simp at this⟩

-- 13: Predicate accepting multiples of 4
def Gold_13  (f : Nat → Bool) : Prop := ∀ n, n % 4 = 0 → f n = true
def Weak_13  (f : Nat → Bool) : Prop := ∀ n, n % 8 = 0 → f n = true
def Overc_13 (f : Nat → Bool) : Prop := ∀ n, f n = true ↔ n % 4 = 0
theorem g2w_13  : ∀ f, Gold_13 f → Weak_13 f := fun _ h n hn => h n (by omega)
theorem wbug_13 : ∃ f, Weak_13 f ∧ ¬ Gold_13 f := ⟨fun n => decide (n % 8 = 0),
  fun n hn => by simp [hn], fun h => by have := h 4 (by omega); simp at this⟩
theorem o2g_13  : ∀ f, Overc_13 f → Gold_13 f := fun _ h n hn => (h n).2 hn
theorem orej_13 : ∃ f, Gold_13 f ∧ ¬ Overc_13 f := ⟨fun _ => true, fun _ _ => rfl, fun h => by have := (h 1).1 rfl; omega⟩

-- 14: Non-expanding list transformation f : List Nat → List Nat
def Gold_14  (f : List Nat → List Nat) : Prop := ∀ xs, (f xs).length ≤ xs.length
def Weak_14  (f : List Nat → List Nat) : Prop := ∀ xs, (f xs).length ≤ xs.length + 1
def Overc_14 (f : List Nat → List Nat) : Prop := ∀ xs, (f xs).length = xs.length
theorem g2w_14  : ∀ f, Gold_14 f → Weak_14 f := fun _ h xs => Nat.le_trans (h xs) (Nat.le_succ _)
theorem wbug_14 : ∃ f, Weak_14 f ∧ ¬ Gold_14 f := ⟨fun xs => 0 :: xs, fun _ => Nat.le_refl _, fun h => by have := h []; simp at this⟩
theorem o2g_14  : ∀ f, Overc_14 f → Gold_14 f := fun _ h xs => Nat.le_of_eq (h xs)
theorem orej_14 : ∃ f, Gold_14 f ∧ ¬ Overc_14 f := ⟨fun _ => [], fun _ => Nat.zero_le _, fun h => by have := h [1]; simp at this⟩

-- 15: Additive homomorphism f : Nat → Nat
def Gold_15  (f : Nat → Nat) : Prop := ∀ a b, f (a + b) = f a + f b
def Weak_15  (f : Nat → Nat) : Prop := ∀ a, f (a + a) = f a + f a
def Overc_15 (f : Nat → Nat) : Prop := ∀ a, f a = a
theorem g2w_15  : ∀ f, Gold_15 f → Weak_15 f := fun _ h a => h a a
theorem wbug_15 : ∃ f, Weak_15 f ∧ ¬ Gold_15 f := ⟨fun n => if n % 3 = 0 then 0 else n,
  fun a => by
    by_cases h : a % 3 = 0
    · have h2 : (a + a) % 3 = 0 := by omega
      simp [h, h2]
    · have h2 : (a + a) % 3 ≠ 0 := by omega
      simp [h, h2],
  fun h => by have := h 1 2; simp at this⟩
theorem o2g_15  : ∀ f, Overc_15 f → Gold_15 f := fun _ h a b => by rw [h (a + b), h a, h b]
theorem orej_15 : ∃ f, Gold_15 f ∧ ¬ Overc_15 f := ⟨fun _ => 0, fun _ _ => rfl, fun h => by have := h 1; dsimp at this; omega⟩

-- 16: Fixed-point-at-zero bounded function f : Nat → Nat
def Gold_16  (f : Nat → Nat) : Prop := f 0 = 0 ∧ ∀ n, f n ≤ n
def Weak_16  (f : Nat → Nat) : Prop := f 0 = 0
def Overc_16 (f : Nat → Nat) : Prop := ∀ n, f n = 0
theorem g2w_16  : ∀ f, Gold_16 f → Weak_16 f := fun _ h => h.1
theorem wbug_16 : ∃ f, Weak_16 f ∧ ¬ Gold_16 f := ⟨fun n => 2 * n, rfl, fun h => by have := h.2 1; dsimp at this; omega⟩
theorem o2g_16  : ∀ f, Overc_16 f → Gold_16 f := fun _ h => ⟨h 0, fun n => by rw [h n]; exact Nat.zero_le n⟩
theorem orej_16 : ∃ f, Gold_16 f ∧ ¬ Overc_16 f := ⟨fun n => n, ⟨rfl, fun _ => Nat.le_refl _⟩, fun h => by have := h 1; dsimp at this; omega⟩

-- 17: Pair sum-preserving transformation f : Nat × Nat → Nat × Nat
def Gold_17  (f : Nat × Nat → Nat × Nat) : Prop := ∀ p, (f p).1 + (f p).2 = p.1 + p.2
def Weak_17  (f : Nat × Nat → Nat × Nat) : Prop := ∀ p, (f p).1 + (f p).2 ≤ p.1 + p.2
def Overc_17 (f : Nat × Nat → Nat × Nat) : Prop := ∀ p, f p = (p.2, p.1)
theorem g2w_17  : ∀ f, Gold_17 f → Weak_17 f := fun _ h p => Nat.le_of_eq (h p)
theorem wbug_17 : ∃ f, Weak_17 f ∧ ¬ Gold_17 f := ⟨fun _ => (0, 0), fun _ => Nat.zero_le _, fun h => by have := h (1, 0); simp at this⟩
theorem o2g_17  : ∀ f, Overc_17 f → Gold_17 f := fun _ h p => by rw [h p]; dsimp; omega
theorem orej_17 : ∃ f, Gold_17 f ∧ ¬ Overc_17 f := ⟨fun p => p, fun _ => rfl, fun h => by have := h (0, 1); simp at this⟩

-- 18: Surjective Boolean function f : Nat → Bool
def Gold_18  (f : Nat → Bool) : Prop := (∃ a, f a = true) ∧ (∃ b, f b = false)
def Weak_18  (f : Nat → Bool) : Prop := ∃ a, f a = true
def Overc_18 (f : Nat → Bool) : Prop := f 0 = true ∧ f 1 = false
theorem g2w_18  : ∀ f, Gold_18 f → Weak_18 f := fun _ h => h.1
theorem wbug_18 : ∃ f, Weak_18 f ∧ ¬ Gold_18 f := ⟨fun _ => true, ⟨0, rfl⟩, fun h => by rcases h.2 with ⟨b, hb⟩; simp at hb⟩
theorem o2g_18  : ∀ f, Overc_18 f → Gold_18 f := fun _ h => ⟨⟨0, h.1⟩, ⟨1, h.2⟩⟩
theorem orej_18 : ∃ f, Gold_18 f ∧ ¬ Overc_18 f := ⟨fun n => decide (n = 1), ⟨⟨1, rfl⟩, ⟨0, rfl⟩⟩, fun h => by have := h.1; simp at this⟩

-- 19: Odd function f : Int → Int
def Gold_19  (f : Int → Int) : Prop := ∀ x, f (-x) = - f x
def Weak_19  (f : Int → Int) : Prop := f 0 = 0
def Overc_19 (f : Int → Int) : Prop := ∀ x, f x = x
theorem g2w_19  : ∀ f, Gold_19 f → Weak_19 f := fun _ h => by have := h 0; dsimp [Weak_19] at *; omega
theorem wbug_19 : ∃ f, Weak_19 f ∧ ¬ Gold_19 f := ⟨fun x => x * x, rfl, fun h => by have := h 1; simp at this⟩
theorem o2g_19  : ∀ f, Overc_19 f → Gold_19 f := fun _ h x => by rw [h (-x), h x]
theorem orej_19 : ∃ f, Gold_19 f ∧ ¬ Overc_19 f := ⟨fun _ => 0, fun _ => rfl, fun h => by have := h 1; dsimp at this; omega⟩

-- 20: List head-preserving transformation on non-empty lists f : List Nat → List Nat
def Gold_20  (f : List Nat → List Nat) : Prop := ∀ x xs, (f (x :: xs)).head? = some x
def Weak_20  (f : List Nat → List Nat) : Prop := ∀ x, (f [x]).head? = some x
def Overc_20 (f : List Nat → List Nat) : Prop := ∀ xs, f xs = xs
theorem g2w_20  : ∀ f, Gold_20 f → Weak_20 f := fun _ h x => h x []
theorem wbug_20 : ∃ f, Weak_20 f ∧ ¬ Gold_20 f := ⟨fun xs => xs.reverse,
  fun _ => rfl, fun h => by have := h 1 [2]; simp at this⟩
theorem o2g_20  : ∀ f, Overc_20 f → Gold_20 f := fun _ h x xs => by rw [h (x :: xs)]; rfl
theorem orej_20 : ∃ f, Gold_20 f ∧ ¬ Overc_20 f := ⟨fun xs => match xs with | [] => [] | x :: _ => [x],
  fun _ _ => rfl, fun h => by have := h [1, 2]; simp at this⟩
