# Generated verdicts (12-26-2026)

**Qwen still switched answers in 312 of 800 label exchanges with unrestricted greedy generation.** SmolLM2 switched in at least 458. Phi produced too few parseable decisions to pin down its switch rate. The [registered prediction](PREREG.md) that restricted next-token decisions exaggerate label sensitivity in all three models is inconclusive. This is not an equivalence test.

We ran all 5,400 requests once using the same Instruct checkpoints as [Experiment 44](../44_multifamily_replication_start_26Dec2026/RESULTS.md) through Transformers 4.55.4, PyTorch 2.7.0+cu126, bfloat16 and NVIDIA RTX A4000 GPUs. The unpadded token hash and length matched for each request. We allowed up to 16 tokens. After ignoring special tokens and trimming whitespace, only a single uppercase A or B counted as a decision. We made no repairs and retained no generated strings. Missing choices are unknowns, including completions that might explain a choice in other words.

## Label exchanges

Each model sees 200 prompts in eight layouts plus one repeat. A switch means that a different answer won after changing only the two letters. Any comparison that includes a missing choice contributes anywhere from zero to one switch. The estimated excess equals the restricted rate minus the generated rate. The last column gives simultaneous 95% percentile bounds on the excess in percentage points, using 20,000 paired prompt resamples and Bonferroni correction across models.

| Model | Unknown main calls / 1,600 | Both choices known / 800 | Generated switches / 800 | Restricted / 800 | Excess interval, points |
|---|---:|---:|---:|---:|---:|
| Qwen2.5 3B | 0 | 800 | 312 | 317 | [-1.000, 2.250] |
| Phi 3.5 Mini | 1349 | 92 | 71–779 | 498 | [-39.750, 59.000] |
| SmolLM2 1.7B | 2 | 798 | 458–460 | 477 | [-0.625, 5.125] |

Only four of 200 Phi prompts had complete label comparisons. Restricting to 92 fully observed comparisons would favor easier-to-parse cases. The difference is unidentified across most of the range. No statement about long-form reasoning follows from this short-generation experiment. Changing batch padding or numerical precision can also affect tied logits. The test differs from position-bias studies such as [Villuri et al.](https://arxiv.org/abs/2610.00054) because the main manipulation preserves text positions.

## Sensitivity and preference errors

Values are percentages, with ranges for missing choices and marginal 95% endpoints in brackets. The aggregate preference target was fixed before inference. Repeat changes use only the 200 matched repeats, while the position and label comparisons use 800 pairs each. The final row includes all repeats.

| Generated measurement | Qwen | Phi | SmolLM2 |
|---|---:|---:|---:|
| Switched by label | 39.00 [35.25, 42.88] | 8.88–97.38 [6.62, 98.75] | 57.25–57.50 [53.00, 61.75] |
| Switched by position | 57.00 [52.75, 61.38] | 9.12–98.75 [6.50, 99.50] | 70.88–71.12 [67.00, 75.00] |
| Switched on identical repeat | 0.00 [0.00, 0.00] | 0.00–97.00 [0.00, 99.00] | 4.00 [1.50, 7.00] |
| B selected | 54.00 [51.94, 56.12] | 14.06–98.38 [11.25, 99.12] | 54.94–55.06 [51.31, 58.56] |
| Preference error | 43.00 [39.75, 46.25] | 7.62–91.94 [5.94, 93.69] | 46.06–46.19 [43.44, 48.75] |
| Unknown, main | 0.00 [0.00, 0.00] | 84.31 [80.88, 87.50] | 0.12 [0.00, 0.31] |
| Unknown, all | 0.00 [0.00, 0.00] | 85.72 [82.50, 88.72] | 0.11 [0.00, 0.28] |

[All observed counts, complete-case estimates, paired differences and input hashes](results/summary47.json).

## Review check (12-26-2026)

Among the 251 readable main choices from Phi, all seven disagreements went from restricted A to generated B. Two occurred even at a B minus A logit difference of −1.5. Selection on readability and differences in padding and tokenization prevent identifying the mechanism. The [batch diagnostic](../45_matched_comparison_budgets_start_26Dec2026/results/batch_checks.json) retains the full denominator of 1,600 main choices.
