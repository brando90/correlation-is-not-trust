# Experiment 34 — Matched decisions and selection on saved judgments (12-25-2026)

As of 12-25-2026. Registered retrospective analysis of known aggregate results at a491ed5. The hypotheses follow inspection of earlier reports. This is neither new data nor the five-judge replication in Experiment 31B.

## Hypothesis

A separate verification prompt reduces wrong decisions under a common loss. Test separately whether isolated scoring retains the predictive accuracy of batched scores and whether property-based selection helps on new prompts.

## Properties and metrics

1. Lean. Join all 37 BUG comparisons in Experiment 22B to Experiment 33 by task and probe. Compare the pointwise bug versus ID1 loss (one if bug higher, half if tied, zero otherwise) with the mean wrong-choice indicator over both orders. Primary contrast is old minus new on complete pairs, resampling whole tasks and weighting pairs equally. Report both strict errors, ties or flips, task counts and bounds on the full denominator for missing decisions. This comparison changes prompt, evidence and mode jointly.
2. Natural HelpSteer2. Use all 87 human-gap pairs, including disputed labels. Compare ordinary two-order choice with structured two-order choice on matched complete pairs, with the same per-order loss as above. Report strict, flip and abstention coverage, full-panel missing bounds and a sensitivity excluding the eight disputed labels in Experiment 32C. No relabeling. A fixed first-position rule must score 0.5 loss even when its strict error is zero.
3. On the same natural prompts match both sides of the first presentation (NAT_R1) to isolated scores. Compare isolated minus batched ranked probability score (RPS) against the Experiment 33 margin +0.01. Reuse Experiment 27 ordinal calibration on training only as in Experiments 32 and 33, separate by condition for open weights. Include the original held-out Experiment 27 items for open weights. Report cross-entropy, total variation distance, raw correlations and absolute agreement. Keep all training fits fixed during resampling.
4. Selection stress test. Use the intersection of complete natural prompts for all six batched judges. Draw 200 seeded random half splits without replacement, floor half for selection. Choose lowest calibrated RPS, highest raw Spearman correlation, lowest pointwise decision loss or lowest loss among those within 0.01 of the best RPS. Break ties lexically by judge ID. Evaluate pointwise decision loss on the complement and compare to RPS selection. Report selection counts and central 95% split ranges, never population intervals. This tests selection between fixed judges conditional on logged batch context. No generalization beyond the selected high-gap subset is assumed.

## Data

Use the saved score and choice tables of Experiments 22, 27, 31, 32 and 33. Verify unique keys, score bounds, agreement of human labels, and choice orientation. Keep missing orders out of complete-case contrasts. For each contrast show mean and two-sided percentile 95% intervals, 10,000 paired draws over tasks or prompts, seed 20261225. No null significance tests. Intervals are marginal and conditional on the recorded calls, fixed calibration and batches. Additional controls are exploratory.

## Baselines and falsification

Require a positive lower endpoint for a reduction for each judge separately. Claim a general improvement only if every judge in that contrast clears it. For isolated RPS require an upper endpoint below +0.01 for each judge to claim preservation across judges. Otherwise report inconclusive or contrary evidence. For selection describe instability when the paired split range spans zero. No reranking of hypotheses.

## Models and harnesses

GPT-6 Astra via Codex and Claude Opus 5.5 via Claude Code on both domains. HelpSteer2 also uses vLLM greedy Gemma 3 27B, Qwen2.5 7B, Llama 3.1 8B and Mistral 7B Instruct v0.3.

## Cost estimate

Zero model calls, zero dollars. One local CPU thread, under ten minutes for these small tables. No accelerator required.
