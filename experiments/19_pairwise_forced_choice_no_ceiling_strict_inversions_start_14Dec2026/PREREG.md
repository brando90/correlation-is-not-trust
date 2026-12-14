# PREREG: 19_pairwise_forced_choice_no_ceiling_strict_inversions_start_14Dec2026 (date: 2026-12-14)

**Date:** 2026-12-14 (America/Los_Angeles). Committed before any judge call of this experiment. Changes after the first judge call go in a dated "Amendment" section.
**Author / session:** Grok Bot (AGI executor, task CINT-4, overnight push) for Brando Miranda. Open-weight judges on SNAP (skampere1 A100, skampere3 B200), $0. Data prep done before this commit (no judging): copying the private Exp 10 probes to the run folders, downloading RewardBench, counting pairs (856) and checking the longest prompt (82,789 characters).

## Why (one paragraph)

In Exps 17/18 all of the eval harm was ties: a 0..5 judge gives a defective formalization the same 5/5 as gold, and strict inversions were 0 for every selected judge, partly because gold sits at the ceiling (both Exp 18 QA reviewers, agy and Cursor, named this as the paper's main remaining weakness). This experiment removes the ceiling with a forced-choice pairwise format (the judge must pick gold or the defect; there are no ties), preregisters strict inversion as the loss, adds a non-Lean set with ground truth (RewardBench math and code), and re-asks the Exp 18 question: can human-agreement metrics tell apart judges whose eval decisions differ?

## Hypotheses

- `H19-strict` (primary): `Qwen/Qwen3.6-27B`, the only open-weight judge in the pool that beats `CONST_train` on held-out `RPS` (Exp 11: `ΔRPS = -0.0280 [-0.0610, -0.0013]`), has a Lean strict-inversion rate (prefers the defect over gold in **both** presentation orders) whose 95% task-cluster interval excludes 0.
- `H19-sep` (primary): at least one pair of judges has paired human-metric differences (`RPS` and raw Spearman, resampled as in Exp 18) whose intervals both include 0, while their paired Lean forced-choice accuracy difference excludes 0.
- `H19-mislead` (secondary, stronger): at least one pair of judges where human `RPS` significantly favors one judge (interval excludes 0) and Lean forced-choice accuracy significantly favors the other.
- `H19-strict-panel`, `H19-nonlean` (descriptive): which judges have strict-inversion intervals excluding 0 on Lean, RewardBench math (`math-prm`) and RewardBench code (`hep-python`); rank correlation across judges between `-RPS` and forced-choice accuracy on each set.

## Data

- Lean (private, read in place on SNAP, never committed): Exp 10 probes (`probes_exp10.jsonl`, 513 probes). Pairs: for every task with a gold-as-candidate `ID1` probe, `ID1` vs each defect probe of the same task of kind `WEAK` (57), `OVERC` (37), `VAC` (38), `MS_GOLD` (76), `BUG` (37): 245 pairs, 24 tasks. Gold is better by construction (Exp 10 build; `BUG` is outside the statement-coverage construct, reported but included as in Exp 07).
- Non-Lean (public): RewardBench (`allenai/reward-bench`, `filtered` split), subsets `math-prm` (447 pairs; chosen = correct human-verified solution, rejected = a solution with an error) and `hep-python` (164 pairs; chosen = correct code, rejected = buggy code).
- Human metrics per judge (for `H19-sep`/`H19-mislead`): the committed 0..5-rubric runs of the same weights, recomputed with Exp 18's code on the private VeriBench `items.jsonl` (parity already verified in Exp 18): `Qwen3.6-27B` -> `e11_qwen36_27b`, `Qwen3-Coder-30B-A3B` -> `e11_qwen3_coder_30b`, `Qwen3-14B` -> `e15_qwen3_14b_k3`, `Qwen3.5-9B` -> `e15_qwen35_9b_k3`, `Qwen2.5-7B-Instruct` -> `e15_qwen25_7b_k3`, `phi-4` -> `e15_phi4_14b_k3`. Decoding differs from Exp 19 (some of those runs were stochastic); stated as a limitation.

## Judges and decoding

`Qwen/Qwen3.6-27B`, `Qwen/Qwen3-Coder-30B-A3B-Instruct`, `Qwen/Qwen3-14B`, `Qwen/Qwen3.5-9B`, `Qwen/Qwen2.5-7B-Instruct`, `microsoft/phi-4` (primary panel of 6); `Qwen/Qwen3-32B-AWQ` secondary (no human metrics unless the Exp 15 arm completes). vLLM 0.17.1 OpenAI-compatible server, greedy (temperature 0, seed 20261128), thinking disabled for Qwen3-family models, max_tokens 64 (512 on the third attempt). Prompt (in `scripts/run_pairwise_vllm.py`): Python source plus Candidate A and B for Lean (no reference file shown); user request plus Response A and B for RewardBench; answer `{"choice": "A"|"B"}`. Each pair is asked in both orders. A GPU is used only if idle on two checks 30 s apart (`scripts/run_queue.sh`); B200 runs use the standard flags (`CUDA_HOME=/usr/local/cuda-12.8`, `--attention-config.backend FLASH_ATTN`, `VLLM_USE_FLASHINFER_SAMPLER=0`, kernel-config without flashinfer autotune and with triton MoE, `--enforce-eager`, `--max-model-len 65536`); A100 runs use `--max-model-len 32768`; `phi-4` uses 16384 (its context limit).

## Metrics

Per pair and judge, with both orders valid: `ci` = 1 if the defect/rejected answer is picked in both orders (strict inversion), `cc` = gold picked in both, `flip` = order-dependent, `acc` = mean of the two picks being gold. A call is invalid if no choice parses after 3 attempts or the prompt exceeds the model context. Primary rates are on the **common-valid** pairs (valid for every judge in the panel, so all judges face identical pairs); own-valid rates are a sensitivity, and invalid counts are reported. Intervals: 2000 cluster-bootstrap draws, seed 20261128 (cluster = Lean task, or RewardBench prompt id). Paired judge differences in `acc` use the same Lean-task resamples for both judges; paired human differences use Exp 18's human-task resampling (2000 draws).

## What decides it

- `H19-strict`: SUPPORTED if Qwen3.6-27B's common-valid Lean `ci` interval lower bound > 1e-12, else NOT SUPPORTED. If Qwen3.6-27B does not complete, NOT RUN.
- `H19-sep`: SUPPORTED if at least one of the 15 judge pairs (with human metrics) has both human intervals containing 0 and the Lean `acc` interval excluding 0.
- `H19-mislead`: SUPPORTED if at least one pair has the `RPS` interval excluding 0 and the Lean `acc` interval excluding 0 with the opposite preference.
- No multiplicity correction across 15 pairs (descriptive count; stated).
- If fewer than 4 primary judges complete by 2026-12-14 12:00 PT, the analysis is run on what completed and labeled partial.

## Baselines

Random choice (`acc = 0.5`, `ci = 0.25` under independent orders); the Exp 17/18 0..5 ceiling results.

## Cost

$0 (SNAP GPUs when idle, open weights, public RewardBench). No API, no Cursor cloud.

## QA

Design QA after commit by agy (Gemini) and Cursor agent CLI (reviewers only); changes before the first judge call are amendments.


## Amendment 1 (2026-12-14, ~00:30 PT, before any judge call)

Design QA by agy (Gemini) and Cursor agent CLI (grok-4.7-high) flagged problems that could make a result uninterpretable. Both queues were stopped before any GPU was acquired, so no judge call had been made. Consensus changes:

1. **Primary Lean endpoint is `CORE = WEAK ∪ OVERC ∪ VAC` (132 pairs).** `MS_GOLD` (76) and `BUG` (37, outside the statement-coverage construct) are reported as separate strata only, because they could otherwise dominate the pooled rate (both reviewers).
2. **Validity.** Per-judge rates (and `H19-strict`) use that judge's own valid pairs; paired judge contrasts use the pairs valid for both judges in the pair. Common-valid across the whole panel (which `phi-4`'s 16k context would shrink) is a sensitivity analysis only. Invalid counts are reported (agy 1; Cursor 4).
3. **Margins instead of "nonzero".** `H19-strict` is SUPPORTED only if Qwen3.6-27B's `CORE` strict-inversion interval lower bound is > 0.05. A lower bound in (0, 0.05] is reported as "nonzero, below margin". A co-primary `H19-strict-panel` uses the per-pair mean strict-inversion rate across the completed primary judges (at least 4), on pairs common-valid among them, with the same 0.05 margin (Cursor 7; agy 7).
4. **`H19-sep` has one pre-declared pair and an equivalence test.** That pair is the two primary-panel judges with the lowest full-data held-out human `RPS` (fixed by existing data, before Exp 19). SUPPORTED only if the paired human `ΔRPS` 90% interval lies inside ±0.02 (TOST; 0.02 is about half the margin by which the best judges beat `CONST_train`) **and** the paired `CORE` forced-choice accuracy difference 95% interval excludes 0. The earlier criterion, where the human interval merely includes 0, is kept only as a descriptive count, because it is non-detection, not equivalence (both reviewers).
5. **`H19-mislead`** uses Holm-adjusted two-sided bootstrap p-values for the Lean `CORE` accuracy contrasts across all judge pairs with human metrics (agy 6).
6. **Position bias** is reported per judge as `P(pick first)`, along with `flip` and `cc`/`ci`. Note that `acc = 0.5 + 0.5(cc - ci)` exactly, so a position-locked judge scores chance (0.5) and does not inflate accuracy differences (Cursor 1; agy 4).
7. **Decoding.** max_tokens 512 from the first attempt and 1024 on the third (the 64-token first attempt could truncate). Thinking stays off. Batch concurrency (16 workers) is kept for throughput; greedy outputs may vary slightly with batch composition, which we state as a reproducibility limitation (Cursor 8).
8. **Framing of `H19-sep` / `H19-mislead`.** These test whether 0..5-rubric human validation of a model predicts that model's forced-choice decisions. The human-side runs used different decoding and a different format, so a positive result is about validation transfer, not about a single fixed system (agy 5; Cursor 5 asked for a greedy rescoring of the human items, which is deferred and named as a limitation).
9. **Partial runs.** Confirmatory verdicts need the named judges (Qwen3.6-27B, and both members of the primary pair) to complete; otherwise they are NOT RUN, and other results are descriptive.
10. The Lean prompt already states the criterion (correct, not weakened, not vacuous, not over-constrained, not buggy, not missing properties), so Cursor point 2 needs no change; the reference stays hidden.
