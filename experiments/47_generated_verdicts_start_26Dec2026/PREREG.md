# Experiment 47. Does the readout change the diagnosis? (12-26-2026)

As of 12-26-2026. We have seen the archival results of Experiments 45 and 46, and no predictions from 44 or 47. [Villuri et al.](https://arxiv.org/abs/2610.00054) report that first-token readouts can overstate position bias. We ask a different question about label sensitivity, using the same three models, tokenizers and inputs under two decoding rules. This is an interface comparison on the same sample, not an independent replication.

## Hypothesis and falsifier

Restricting the next token to A or B produces more changes of chosen answer under a pure exchange of field names than greedy generation does, in each model. Support requires all three simultaneous lower bounds on this excess to exceed zero. Any simultaneous upper bound below zero refutes the joint claim. Otherwise the result is inconclusive. This prediction makes no assertion about why two readouts differ.

## Data, models and harnesses

Use [Experiment 44](../44_multifamily_replication_start_26Dec2026/PREREG.md)'s 200 test prompts only, all eight choice layouts and the literal repeat. Use the three pinned Hugging Face checkpoints (Qwen2.5 3B Instruct, Phi 3.5 Mini Instruct and SmolLM2 1.7B Instruct), chat templates, messages, device class and bfloat16 precision of 44. Match every unpadded token sequence by hash. Use Transformers greedy generation without candidate restrictions or sampling. Stop at the model end token or 16 generated tokens. Ignore special tokens, strip whitespace, accept exactly one uppercase A or B, otherwise mark unknown. Do not repair completions, repeat valid requests or change parsing after observing outputs. Record counts and numerical decisions only. Run literal repeats in separate forward passes. Left padding for batched generation can introduce numerical differences from the other harness. This does not assess long reasoning or explanations.

## Metrics and baselines

Compare the four pairs of layouts per prompt differing only in which letter names the first text. A switch means different answers win, so a constant output letter here is a switch. The primary contrast is the restricted rate in 44 minus the generated rate. Count any edge with at least one unknown as [0,1] possible switches, retaining all 800 edges per model. Bound differences using opposite endpoints. These bounds can be conservative.

Draw 20,000 paired resamples of 200 test prompts with replacement (labels.csv order, NumPy default_rng(2026122648).integers(0, 200, size=(20000, 200))). Use the lower tail of the bootstrap lower endpoints and the upper tail of upper endpoints, tail probability 0.025/3 for simultaneous 95% intervals across the three models. Also give marginal 95% intervals. These approximate intervals describe prompt variation. They do not cover new models or changes of measurement.

Secondary diagnostics include winner changes when only the texts exchange positions, literal-repeat changes, B rates and aggregate preference errors under each interface, differences, unparseable completions and between-interface disagreement. Use all eight non-repeat cells for marginal choice measures and count each prompt equally. Use marginal 95% intervals and the same missingness bounds. Report complete-case estimates descriptively. Count parse failures on the 1,600 main calls and all 1,800 including repeats.

## Cost estimate

1,800 calls per model using local weights on one idle SNAP GPU each. Zero additional spend. Two hours per family and at most one technical retry of a missing call. Withhold the verdict if any requests are missing. No human annotation or interim outcome inspection.
