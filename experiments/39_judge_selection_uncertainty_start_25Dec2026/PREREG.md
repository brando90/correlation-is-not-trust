# Does selection by direct preferences reduce decision error? (12-25-2026)

As of 12-25-2026. Planned after seeing Experiment 37 throughput but before opening model predictions. This is a secondary analysis of the very same panel. It adds uncertainty from choosing judges. It supplies no independent replication.

## Hypothesis and falsifier

The selection criterion can matter even when both candidates are useful forecasters. Selecting the judge by lowest direct preference error on development prompts will reduce test preference error relative to selecting by highest pooled Spearman correlation with helpfulness. Report the paired difference, direct minus correlation. An upper 95% bootstrap endpoint below zero favors the claim. A lower endpoint above zero contradicts it. Otherwise call this comparison inconclusive. A zero interval from identical choices does not establish equivalence. Comparison against ranked probability score (RPS) is descriptive.

## Data, models and harnesses

Use the frozen Experiment 37 manifest e8c626f979a9eed94b1041e45eb91a000f2e110e0edd09070aadc71e5e6f8d99 and its complete numerical predictions, with 64 development pairs and 160 + 40 held-out pairs. Require all 264 pairs. If an infrastructure continuation is necessary, label the analysis secondary throughout. Use only Qwen3.5 9B Q4_K_M via Ollama and the OpenAssistant DeBERTa-v3-large-v2 reward model via Transformers. No new inference. Always compare raw scores within prompt, count ties as half error and give each prompt equal weight. Selection ties favor Qwen. No length contestant.

## Procedure

Use Experiment 37's three point estimates and its four fixed 16-prompt development folds. Repeat selection in 2,000 joint draws. For each, resample paired prompts with replacement independently inside each development fold and each test stratum, preserving the fixed counts. Generate the four development index arrays first in order and then the 160 and 40 test arrays, by numpy default_rng(2026122539).integers with shape (2000, stratum size). Preserve both responses and all judgments for each selected prompt. This keeps duplicate copies in the same development fold and prevents self-prediction during cross-validation. In each resample, refit the two four-fold proportional-odds RPS models exactly as in 37 and recompute both other criteria. Never fit to test outcomes. If either correlation is undefined or an optimizer fails, stop and disclose. Use the same test draw for all three selected judges.

Report original test losses and differences, empirical selection frequencies, frequencies of distinct winners and paired percentile intervals (2.5th, 97.5th) including reselection. Also give the bootstrap mean loss of each procedure, clearly separated from the original estimate. This descriptive distribution is conditional on the two candidates, the development fold assignment and the test mixture. Discrete selection at near ties can invalidate nominal bootstrap coverage. Do not infer superiority among judges outside this pair or ascribe a causal effect to a scoring rule.

## Cost

Local numerical analysis with one CPU process, under 30 minutes, no paid calls or GPU use.
