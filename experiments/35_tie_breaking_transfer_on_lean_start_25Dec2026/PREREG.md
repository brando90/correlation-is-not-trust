# Experiment 35 — Does tie breaking transfer across Lean judges? (12-25-2026)

As of 12-25-2026. Registered retrospective transfer test. The policy arose after inspection of Experiment 34. Earlier analyses of the same tasks and standalone methods are known. This is a test on other models and an additional defect set, with no fresh tasks.

## Hypothesis
Calling a pairwise judge in both orders only on pointwise ties reduces loss against random tie breaking, while using fewer calls than comparing every pair. A more stringent question is whether the policy preserves the performance of always comparing.

## Properties and metrics
Reuse the six primary judges and pointwise sources of Experiment 20B. Freeze all 37 BUG comparisons and all 132 CORE comparisons (weakening, vacuity and overconstraint) separately. A higher score for the defective variant costs one, a tie costs half and a lower score costs zero. Pairwise loss is the fraction of orders choosing the defective variant. For ties only, substitute that fraction. Report losses, number of ties, incremental two-order calls and paired differences. Missing pairs count toward the planned denominator and preclude complete-panel claims.

## Data
Read only the committed per-item score logs in Experiments 11 and 15 and both-order Experiment 19 choices. Match on probe ID and task. No raw text or additional inference. Apply 10,000 paired task bootstrap draws with replacement, seed 20261225, percentile 95% intervals. In the panel resample the same tasks jointly across the six fixed judges, weighting judges equally. These are conditional intervals over tasks, with no model-population inference.

## Baselines and falsification
For each set require the panel interval for pointwise minus tie breaking to lie above zero and the number of extra calls to fall below two per pair. Claim improvement across sets only if both pass. Also report tie breaking minus always comparing and model-specific estimates. Do not infer equivalence from a null difference. A perfect tie break on the frontier sample fails to transfer if any routed tie incurs loss.

## Models and harnesses
vLLM with Qwen3.6-27B and Qwen3-Coder-30B-A3B from Experiment 11, Phi-4, Qwen3.5-9B, Qwen3-14B and Qwen2.5-7B from Experiment 15, each paired with the same model's ordinary Experiment 19 choices. Exclude the secondary quantized model without a matched pointwise arm. This changes the judge prompt and decoding settings from Experiment 34.

## Cost estimate
Local CPU, one thread, under ten minutes. Zero inference calls and zero dollars. Call counts describe hypothetical use of the stored judgments.
