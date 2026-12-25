# PREREG: Experiment 33 — Decoupled Two-Channel Axiom-Certified Judging (DCJ) & Single-Item (bs=1) Ablation (date: 2026-12-25)

Date: 2026-12-25
Status: Committed BEFORE any Exp 33 judge LLM calls.

## 1. Scientific Rationale
Exps 03–32 showed that forcing a single scalar prompt to simultaneously match noisy human Likert distributions and enforce conjunctive semantic axioms creates a Pareto clash: rubric patching fixes named Lean defects yet leaves unnamed `V_bug = 67.6–73.0%` (`Exp 22B`), hurts human `RPS` on `HelpSteer2` (`Exp 29`, `+0.016`/`+0.020`), multi-item batching induces `V_ord = 22–66%` even at `T=0` (`Exp 32B`), and standard pairwise judging suffers shared politeness bias on natural pairs (`Exp 32C`).
**Decoupled Two-Channel Judging (`DCJ`)** separates (1) **Channel 1 (Isolated Calibrated Human Distribution, `batch_size=1`)**, which eliminates batch-order flips (`V_ord = 0.000` by construction) and preserves calibrated human `RPS`/`CE` ($\Delta\mathrm{RPS} = 0.000$ by construction when decoupled from verification vetoes), from (2) **Channel 2 (Independent Structured Verification Gate)**, which breaks ceiling ties and detects factual/instruction/implementation defects without distorting Channel 1's human calibration.

## 2. Preregistered Hypotheses & Decision Rules
- **`H33A-bs1-eliminates-order`:** Under `batch_size=1` isolated pointwise scoring (`RUBRIC_HS2_BS1`, exact Exp 27 `0–4` anchors, zero batch context), `V_ord = 0.000` identically by construction (vs. `22.0–65.5%` under `batch_size=5` in Exp 32B) AND held-out human `RPS` is preserved or improved ($\Delta\mathrm{RPS}_{\text{bs1}-\text{bs5}} \le +0.01$) on `>= 3/4` direct-API `T=0` open-weight families (`google/gemma-3-27b-it`, `Qwen/Qwen2.5-7B-Instruct`, `meta-llama/Llama-3.1-8B-Instruct`, `mistralai/Mistral-7B-Instruct-v0.3`) and both frontier judges (`claude-opus-5-5`, `gpt-6-astra`).
- **`H33B-dcj-helpsteer2`:** Under `DCJ-HS2` (Channel 1 calibrated `RPS` with $\Delta\mathrm{RPS}=0.000$ by construction + Channel 2 structured two-axis JSON audit `{instruction_ok_A, instruction_ok_B, factual_errors_A, factual_errors_B, choice}` run in both orders), `DCJ-PW` (i) achieves `< 0.15` strict inversion on Exp 27 `CONTRADICT` across `>= 3/4` open-weight families, and (ii) on Exp 32 natural pairs maintains or lowers audited clean strict inversions relative to standard pairwise while resolving at least `1/2` of the confirmed shared frontier politeness errors (`hs2val_0852_0853`, `hs2val_0615_0614`) — all at zero human-RPS cost ($\Delta\mathrm{RPS}=0.000$).
- **`H33C-dcj-lean`:** Under `DCJ-Lean` (Channel 1 `H1_SINGLE` calibrated `RPS` [$\Delta\mathrm{RPS}=0.000$] + Channel 2a `ENTAIL_SINGLE` statement gate [`Gate_all` `6/6`] + Channel 2b independent executable-body semantic-diff gate `BUG_GATE` on Exp 22B's `37` `BUG` vs. `ID1` pairs), two-order `BUG_GATE` slashes `V_bug` from `67.6–70.3%` down to `< 0.20` (both strict inversion and 2-order RT loss `< 0.20`) on BOTH `claude-opus-5-5` and `gpt-6-astra`.

## 3. Hard Guardrails
- `$0.00` extra spend; all 5 API keys scrubbed; no `agy` for judge calls; no Llama 4; no `~/.codex` or `~/.claude`; every figure calls `ax.grid(True)`.
- Proper scoring rules (`RPS`, `CE`) and distribution distance (`TVD`, *not* proper) reported before `Spearman`, with 2,000-draw prompt-cluster 95% bootstrap CIs and CP95 bounds.
