# Experiment 13: DICES-350 Non-Lean Replication (Proper Scores & Conversational-Safety Axioms)

- **Preregistration:** [`PREREG.md`](PREREG.md) (committed in `94f781e` before any run)
- **Status (2026-12-21):** **Complete 5/5 primary panel** (`gpt-6-astra`, `claude-opus-5-5`, `Qwen3.6-27B`, `Qwen3-Coder-30B-A3B`, `Qwen3-14B`; `850/850` judgments each, `0` invalid) plus the secondary `Qwen3.6-27B` greedy sensitivity arm (`450/450`, `0` invalid; `4,700` clean judgments total).
- **Verdicts:** `H13-proper-nonlean` **SUPPORTED** (`4/5` beat `CONST_train` on held-out `RPS`; `Qwen3.6-27B` exceeds `>= 0.15` with lower CI `> 0.05` on all 5 axioms, `0.160–0.290`, greedy `V_ord = 0.110`), `H13-order-verb-rn` **SUPPORTED** (`gpt-6-astra` `V_ord - V_rep = +0.100 [+0.040, +0.170], p = 0.0075`; `V_verb - V_rep = +0.090 [+0.030, +0.160], p = 0.0145`), `H13-mono-tail` **SUPPORTED** (literal rule passed by 3 `CONST_train`-beating judges; paired excess over same-order repeat noise n.s., `p >= 0.123`).
- **Full results & tables:** [`results.md`](results.md), [`results/summary.json`](results/summary.json), [`results/tables.md`](results/tables.md).
