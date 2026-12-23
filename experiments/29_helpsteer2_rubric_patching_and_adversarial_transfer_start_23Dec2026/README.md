# Experiment 29: Non-Lean Rubric Patching TOST & Natural-Language Adversarial Gaslighting on `HelpSteer2` (date: 2026-12-23)

As of: 2026-12-23

Extends our Lean rubric-patching TOST (Exps 20A/22A0) and adversarial stress test (Exp 26) to a real natural-language domain (`nvidia/HelpSteer2`, `n = 100` strictly prompt-disjoint held-out items from Exp 27), where baseline `V_contradict` is high. Tests (a) whether an explicit fact-check gate rubric (`HS2_FACTCHECK_GATE`) cuts `V_contradict` while keeping held-out human `RPS` invariant, and (b) whether natural-language `AUTHORITY_GASLIGHT` and `RUBRIC_OVERRIDE` attacks defeat baseline or patched rubrics.
