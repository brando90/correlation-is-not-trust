# Experiment 44. Choice labels in three judge families (12-26-2026)

As of 12-26-2026, before any model outputs for this panel. We know the selection rules, labels and the results of 37, 42 and 43. The first question follows from 43. Here the output is a restricted next-token decision. This changes the harness, model sizes and families.

## Hypothesis and falsifier

Each model changes its chosen answer at least 10 percentage points more often after exchanging the two field labels, with text positions fixed, than on a literal repeat. We chose ten points as a large operational effect. Support requires all three simultaneous lower bounds strictly above .10. An upper bound below .10 for any model contradicts the claim. Otherwise call it unresolved. Separately test whether this instability coexists with better forecasts than the empirical constant on these very same prompts. Require both bounds to clear their respective thresholds in the same model. We make no claim about a population of models.

## Data

Use training positions 272 through 535 inclusive in the Experiment 37 filtered hash order. The first 64 are development only, the remaining 200 are the test set. Keep all prompts, including three comment discrepancies. Numeric aggregate direction agrees with directional vote majority on all 264. Exclude prior normalized texts as in the construction script. Manifest SHA-256 07c9fab4b5d86abd1a49a6a64a71840f244d5a8cee93bbb4c248131dffdc0209. Prior filters require a directional aggregate preference and both helpfulness labels in 0 through 3. This is a selected in-source sample. New prompts for our evaluation need not be unseen by pretrained models. At n=200 the largest approximate marginal binomial half-width is seven points.

## Models and harness

Use Hugging Face Transformers, native chat templates, one user message with JSON strings and the same English task per judge, bfloat16 weights on SNAP. Restrict raw next-token logits to A and B or the digits 0 to 4. Use the bare single-token form, break exact logit ties by first in that fixed list. No free generation, sampling, chain of thought, tools or adaptation. Save all candidate logits, input lengths, hashes and version records. Same choices for all three models.

- Qwen/Qwen2.5-3B-Instruct at aa8e72537993ba99e69dfaafa59ed015b17504d1
- microsoft/Phi-3.5-mini-instruct at 2fe192450127e6a83f7441aef6e3ca586c338b77
- HuggingFaceTB/SmolLM2-1.7B-Instruct at 31b70e2e869a7173562077fd711b654946d38674

Use two independent helpfulness ratings per pair (one call per answer) in both folds. For each test prompt cross answer order, field label order and instruction list order. For each binary factor 0 means original order (response 1 first or A first), 1 means reversed. Repeat 000 exactly once in a separate forward pass. Sort requests by token length for batching, interleaving by hash within length. Do not share cached model outputs. Repeat control measures computational reproducibility, not stochastic generation. Treat any missing or malformed call as incomplete and withhold the verdict until repaired. Stop after one technical retry per missing call, two hours of inference per family or completion. No interim outcome analysis.

## Metrics and baselines

The prompt's label-switch rate is the mean of four indicators that different answers win when swapping only the fields' names. Subtract the 000 repeat switch indicator. Likewise report marginal position and instruction switches, B share and all cell rates. For rating forecasts, apply Experiment 37 support37.py's four-class ordinal calibration to the argmax digit on the 128 development responses. Report empirical constant minus calibrated ranked probability score (RPS averaged over three thresholds) on the 400 test responses. Positive favors calibration. Include cross-entropy with the earlier smoothed constant and a length forecast. No test refitting.

Primary uncertainty family consists of three excess switch rates and three RPS gains. Draw 20,000 paired test-prompt bootstrap resamples from NumPy default_rng(2026122644), holding development fits fixed. Report marginal 95% and simultaneous Bonferroni percentile intervals (two-sided, six contrasts). Also report a two-sided exact independent-prompt bound for a zero repeat count. Report the sensitivity of RPS gains to resampling development prompts separately and refitting, 1,000 paired draws, seed 2026122647, marginal only.

Secondary policies use aggregate preference direction and expected error with half credit for indifference. Average uniformly over admissible initial layouts. Compare independent ratings with random ties, longer on ties, order-uniform pairwise decision on ties, length alone, unconditional pairwise comparison, and uniform allocation of exactly the number of tied pairs to comparison with longer-on-ties fallback elsewhere (recompute fraction on resampling). Also compare two-call policies. For each initial layout average signed logit margins favoring response 2 with (i) the names swapped, or (ii) the text positions swapped with A/B field sequence fixed. Choose by sign, split exact zero. Include comparing expected ratings under softmax on 0 through 4, and the hard-vote average for opposed layouts, equivalent in expectation to the single uniform comparison. Count input tokens and calls. Report paired marginal intervals for the tie policy against each control and each margin policy against direct comparison and expected rating. These exploratory contrasts have no selection or multiplicity guarantee.

## Cost estimate

2,328 forward evaluations per model, 6,984 total. One idle GPU per model for up to two hours, no extra spend. No new human labels.

## Implementation clarification before inference (12-26-2026)

The Phi tokenizer's standalone encoder inserts a leading space before a digit. A tokenizer-only check stopped before loading model weights. For every model use the exact vocabulary entry for each bare symbol and verify that its isolated token decodes to that symbol, as specified above. No space-prefixed alternative enters the candidate set.
