# Experiment 43. Counterbalanced choices (12-26-2026)

As of 12-26-2026 00:10 CST, before any Experiment 43 calls. We know the results of 37 and 42 and all three reviews of b899541. A preference for the last letter named could explain why Qwen chose B even with B first. We have not seen outputs for these 48 prompts.

## Hypothesis and falsifier

Qwen selects B more than half the time even after averaging equally over field order, instruction order and the order of allowed outputs. The primary outcome is the fraction of 384 judgments choosing B, grouped by 48 prompts. Support requires a two-sided 95% interval entirely above 0.50. An interval entirely below 0.50 reverses the prediction. Otherwise the result is inconclusive. This contrasts the two letters in this exact interface. It cannot explain the underlying decoding mechanism or any other model.

## Data and randomization

Use the next 48 eligible train prompts after the 224 in Experiment 37. Keep the filtering and hash order from 37, including the exclusion of normalized responses and prompts already selected, and the same three pinned NVIDIA files. Manifest SHA-256 2ebce0ac0df3a4af02d2b752794f962c765b911a05cd74773882d59f0e76404f. The goal is precision for large layout effects. With 48 independent prompts a binary proportion near 50% has a worst-case approximate 95% margin of 14 points. Modest policy gains will be poorly resolved.

Alternate which response appears first across hash-sorted prompts. Hold this placement fixed within each prompt. Independently cross three binary factors in all eight combinations. Bits in order correspond to input JSON keys, instruction (A or B versus B or A), and output schema enumeration. Zero is AB. One is BA. Repeat 000 once and obtain the two single scores separately. Interleave all 528 calls by sorting SHA-256 of 20261226-exp43- plus the request ID. No run may substitute an output from an earlier experiment. Exclude the extra repeat from primary and policy estimates.

## Diagnostics and comparators

Report paired marginal effects on B choice (AB minus BA per factor), the eight cell rates, and answer changes from flipping each factor relative to the identical repeat. Report the proportion selecting B when both instruction and enumeration end in A. These are secondary descriptive estimates. The same letter selects a different answer when only field order flips. Compare expected error against published aggregate preference under (i) one uniformly selected comparison, (ii) scores alone with random tie breaking, (iii) comparison on ties, (iv) length in characters on ties, and (v) length alone. Split length ties evenly. Report the paired difference between (iii) and all other policies and the calls each uses. Report the fraction of scores at 4 and of ties at 4.

Use percentile intervals from 10,000 draws of 48 prompts with replacement with NumPy default_rng(2026122643), keeping all calls together. Report marginal intervals without multiplicity adjustment. For zero events also report an exact independent-prompt upper bound for seeing any event within a prompt. With missing data give extreme-case bounds for B and withhold the decision.

## Model and cost

Same Apple Metal GPU, local Ollama 0.40.8 and Qwen3.5 9B Q4_K_M digest and chat settings as in 37 (seed 20261225, temperature 0, 8,192 context, 12 generated tokens, no thinking). Allow a single retry on technical failure per cell. Stop after four consecutive failures or two hours. No interim outcome analysis. Approximately 5 GB in GPU bursts for 30–60 minutes. No extra spend.
