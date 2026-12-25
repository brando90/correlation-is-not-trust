# Experiment 31 — Zero-Synthetic-Mutation Natural HelpSteer2 Pairs & 5-Judge Disjoint Selection (date: 2026-12-25)

- **PREREG:** [PREREG.md](PREREG.md)
- **Part 31A:** Exhaustive `n = 87` strictly train-disjoint official `nvidia/HelpSteer2` `validation` natural same-prompt pairs (`correctness == 4` vs `correctness <= 1`, `Δ_human >= 3`, zero synthetic edits), evaluated pointwise (`0–4`) and two-order forced-choice pairwise.
- **Part 31B:** Open-weight vLLM expansion (`Qwen3.6-27B`, `Qwen3-Coder-30B-A3B-Instruct`, `Qwen3-14B`) on frozen Exp 27 / Exp 30A / Exp 31A HelpSteer2 benchmarks + `R = 200` prompt-disjoint 5-judge selection analysis.
