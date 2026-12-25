# Experiment 32: Clean Mixed-Batch Natural HelpSteer2, Direct-API Multi-Family Open-Weight Judges (T=0), and Blinded Adjudication (date: 2026-12-25)

As of: 2026-12-25

## Purpose
Directly resolves four Reviewer 2 critiques identified in post-Exp 31A adversarial QA:
1. **Part 32A (Clean Mixed-Batch Verbatim-Rubric Frontier Replication):** Eliminates all 3 Exp 31A protocol deviations by scoring all `n = 87` natural `HelpSteer2` validation pairs under **verbatim Exp 27 `RUBRIC_HS2`** (`0->4` anchors, `5`-item batches) with **strictly interleaved mixed-label batches** (zero single-label batches), plus reversed-order batches `NAT_ORD`, on both frontier judges (`claude-opus-5-5` and `gpt-6-astra`).
2. **Part 32B (Direct Stateless API Open-Weight Multi-Family Expansion at `temperature=0.0`):** Eliminates the "CLI wrapper / uncontrolled sampling temperature" and "only 2 models on HelpSteer2" critiques by evaluating **3 distinct open-weight model families** (`google/gemma-3-27b-it`, `meta-llama/Llama-3.3-70B-Instruct`, `deepseek-ai/DeepSeek-R1-Distill-Qwen-14B` [or `Qwen/Qwen2.5-7B-Instruct` fallback if R1 fails JSON compliance]) via direct stateless OpenAI-compatible `vLLM` API (`temperature=0.0, seed=20261225`, `$0.00`) on BOTH Exp 27 (`100` train + `100` test + `CONTRADICT`/`ORD`/`VERB`) AND Exp 32 clean mixed-batch natural pairs (`NAT_R1`, `NAT_ORD`, and neutral two-order forced-choice pairwise with ZERO Exp 30A hint).
3. **Part 32C (Blinded Adjudication of Exp 31A's `10/76` Joint Frontier Disagreements + `10` Controls):** Independently audits every one of the `10` pairs where `gpt-6-astra` and `claude-opus-5-5` jointly disagreed with `HelpSteer2` human correctness labels (`Δ_human >= 3`) — combining (i) independent votes from the 3 new open-weight families under the neutral pairwise prompt and (ii) verifiable claim-by-claim factual/code/math checks — to separate confirmed `HelpSteer2` human label errors (`H2`) from shared frontier judge errors and genuine ambiguity.

## Files
- `PREREG.md`: Preregistration committed before any Exp 32 judge calls.
- `scripts/build_exp32_plans.py`: Builds deterministic strictly mixed-label 5-item batches (`NAT_R1`, `NAT_ORD`) and neutral pairwise prompts.
- `scripts/run_exp32a_frontier.py`: Clean mixed-batch frontier runner (`Claude Code CLI` + `Codex CLI`, `$0.00`).
- `scripts/run_exp32b_vllm.py`: Direct stateless OpenAI-compatible `vLLM` (`temperature=0.0`) runner on SNAP `skampere2` H200 GPU 2 (`$0.00`).
- `scripts/analyze_exp32.py`: Unified analysis, 95% prompt-cluster bootstrap CIs, CP95 bounds, adjudication summary, and publication figure (`ax.grid(True)`).
- `tests/test_exp32.py`: Automated verification with direct CSV recomputation.
- `RESULTS.md`: Verified ledger and summary tables.
