# Comparing two imperfect responses against human preferences (12-25-2026)

As of 12-25-2026. Prospective inference on previously collected human data. No judging calls or joint outcomes on this sample before registration. [Frozen manifest](results/manifest.json) has SHA-256 e8c626f979a9eed94b1041e45eb91a000f2e110e0edd09070aadc71e5e6f8d99. Freeze all methods and judge selections below before opening test outcomes.

## Hypothesis

In the absence of a gold file or a perfect human rating, retaining strict scores and comparing ties preserves direct preference accuracy to within one percentage point. Transfer from Experiment 36 would support this on real response pairs.

## Data

Use [NVIDIA HelpSteer2 and HelpSteer2-Preference](https://huggingface.co/datasets/nvidia/HelpSteer2/tree/990b2711a36180dd19d9c94b8627844866f8982a), CC BY 4.0, Wang et al. [ratings](https://arxiv.org/abs/2406.08673) and [preferences](https://arxiv.org/abs/2410.01257). Both candidate helpfulness ratings must be 0–3 on the 0–4 scale. Require a nonzero aggregate preference, distinct responses, and at most 4,500 combined characters. Positive preference strength favors response 2. The labels are separate annotation types, with no assumption of disjoint rater identities. Humans may disagree. No fresh annotations or evidence of absence from pretraining.

Exclude the 287 normalized prompts in Experiments 27 and 31 and both original responses to those prompts. Do not reuse a normalized prompt or response. Use NFKC, case folding, whitespace normalization and SHA-256 order as frozen in scripts/prepare.py. Of 1,057 eligible train and 55 validation prompts, take the first 64 train for development, the next 160 train plus the first 40 validation as a fixed 200-prompt test. Report both test strata separately. The human labels, item names and other replies are withheld from the single-response judge. Neither judge sees a gold answer. Judgment order is hashed. Public outputs contain IDs, numerical labels, hashes and predictions only.

## Models and harnesses

Primary judge LLM Qwen3.5 9B Q4_K_M via Ollama 0.40.8 on the Mac. Model digest in prepare.py. Temperature zero, seed 20261225, thinking off, one user message, fresh context, no tools, structured enum output, 8,192 tokens, 12 generation tokens. Prompts in prepare.py. One isolated helpfulness score for each response and both orders of direct preference, 1,056 scheduled calls. At most two attempts per cell on failure, 120 seconds each. Stop after four consecutive technical failures or three hours. Keep valid predictions unchanged. If incomplete, retain the full denominator, report bounds and do not declare preservation. This quantized local model differs from prior vLLM panels.

Secondary selection baseline OpenAssistant/reward-model-deberta-v3-large-v2, revision c355404efa9ad2ad069f3a197cae0523c14244fc, Transformers 4.57.2, PyTorch 2.7.0, CPU float32 eval, (prompt, response) pair encoding, longest-first truncation to 512 tokens. Freeze 528 scalar predictions before test analysis. Report the fraction truncated. Use as an alternative score function only. The Qwen comparison rule remains fixed.

## Properties, metrics and tests

Primary loss is zero for agreement with direct preference, one for disagreement, half for random tie breaking or order disagreement. Compare scores alone, one uniformly random order (expected loss equals the two-order average), and the rule that retains strict scores and compares ties. Primary estimand is ties-only loss minus always-comparing loss averaged over the 200 test prompts. Report the paired 95% percentile interval resampling prompts within the 160 and 40 strata, 10,000 draws, seed 20261225. Upper bound below +0.01 supports preservation. Lower bound above +0.01 refutes it. Otherwise inconclusive. For every method report both comparison counts after scoring and total calls. Report the exact expected loss of allocating the same number of comparisons uniformly within each test stratum. On strict decisions report pointwise errors retained and expected pairwise errors avoided. One-order risk is an expectation, not a measured call-saving deployment.

Descriptive checks include the two test strata, strong preferences (absolute strength at least 2), response length, the fraction of decisions inconsistent across orders, and sensitivity to disagreement with the ordinal helpfulness scores. On all raw individual preference votes, use half loss for indifference and weight each prompt equally. Do not equate preference with correctness. No secondary significance tests.

## Judge selection

Compare Qwen scores, DeBERTa reward, and response length in characters. Select among the two learned systems only. On development data choose by highest pooled Spearman against helpfulness, lowest ranked probability score (RPS), or lowest pointwise decision loss against direct preferences. Break exact ties by Qwen first. Use the raw scalar for decisions, no test fitting. Fit a proportional-odds ordinal predictor by estimating four logistic cumulative probabilities jointly with a common nonnegative slope and increasing thresholds, penalized by 0.01 times squared slope and squared thresholds on a standardized score, minimizing mean negative log likelihood plus penalty. For development RPS use four contiguous 16-prompt held-out folds, then refit on all 64 prompts for test estimates. Report test RPS versus the empirical development distribution, cross-entropy with 0.5 pseudocount per class for the constant, and raw rank correlations. RPS averages squared cumulative errors over four thresholds. Use the unsmoothed empirical distribution for constant RPS. Report forecast uncertainty conditional on development fits. Compare fixed development choices on the paired test set. State explicitly if picks coincide. A two-model comparison cannot establish general judge selection superiority.

## Budget

No provider calls, no charges. One local Apple GPU, about 7–10 GiB of unified memory for the single quantized judge. Bursty prompt processing, short constrained decoding, roughly 20–90 minutes, first few calls as the device baseline. One CPU scorer, about 3–5 GiB, up to 60 minutes. No shared GPU allocations. The model scripts are attended through completion.
