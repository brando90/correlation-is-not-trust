# Experiment 33: Decoupled Two-Channel Axiom-Certified Judging (DCJ) and Single-Item (bs=1) Ablation (date: 2026-12-25)

As of: 2026-12-25

## Purpose
Constructive solution to the proper-score-vs.-axiom Pareto clash diagnosed across Exps 03–32:
- **Part 33A (`HelpSteer2`, 6 model families):**
  1. `batch_size=1` isolated pointwise ablation (`T=0` on 4 direct-API open-weight families + 2 frontier judges): tests whether removing multi-item batching eliminates deterministic batch-order flips (`V_ord = 0.000` by construction vs. `22.0–65.5%` under `batch_size=5`) while preserving or improving held-out human `RPS`/`CE`.
  2. Structured Two-Axis Claim-and-Instruction Audit (`DCJ-PW`): before picking `"A"` or `"B"`, the decoupled verification channel outputs an explicit JSON checklist (`instruction_ok_A`, `instruction_ok_B`, `factual_errors_A`, `factual_errors_B`, `choice`) so politeness/formality bias cannot override explicit prompt instructions while Channel 1 preserves exact calibrated human `RPS` ($\Delta\mathrm{RPS} = 0.000$ by construction, solving Exp 29's Pareto clash!).
- **Part 33B (`Lean 4`, 2 frontier judges):**
  Decoupled Dual-Gate Judging (`DCJ-Lean`): combines Channel 1 (`H1_SINGLE` calibrated `RPS`, $\Delta\mathrm{RPS} = 0.000$) + Channel 2a (`ENTAIL_SINGLE` statement gate: `0%` `V_weak`/`V_overc`, passes `Gate_all` `6/6`) + Channel 2b (independent executable-body semantic-diff gate `BUG_GATE` on Exp 22B's `37` `BUG` vs. `ID1` pairs), testing whether `DCJ-Lean` simultaneously preserves human `RPS`, passes `Gate_all` `6/6`, and slashes `V_bug` from `67.6–70.3%` down to `< 0.20`.
