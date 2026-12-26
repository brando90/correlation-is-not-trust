# Are ties worth a comparison? (12-26-2026)

As of 12-26-2026. **The joint result is inconclusive.** Comparing tied answers reduced disagreement with individual human votes by 9.48 percentage points compared with taking the longer answer on ties. At the same comparison budget, the estimated gain over uniform allocation was 5.84 points, with a simultaneous 95% interval from −3.12 to +14.79. The [protocol](PREREG.md) required both intervals to exclude zero in favor of comparing ties.

This retrospective replay used four fixed vLLM judges and 325 votes on 86 of the original 87 prompts. We averaged disagreement within each prompt before averaging over prompts and models. Of the votes, 294 favored the response with higher published correctness, 31 favored the other response and none expressed indifference. Each judge rated each response separately and compared the pair in both orders. We use the expected error of one uniformly random order. A change in winner across orders costs half an error.

## Expected disagreement and cost

Lower percentages are better. Brackets show marginal 95% prompt intervals. The 344 decisions comprise four judges on the same 86 prompts. Calls count hypothetical replay policies. No new inference ran.

| Policy | Ordinary comparison | Structured comparison | Comparisons after scoring, one / both orders | Total calls from scratch, one / both orders |
|---|---:|---:|---:|---:|
| Compare ties | 28.26% [23.46, 33.20] | 30.12% [25.15, 35.29] | 146 / 292 | 834 / 980 |
| Compare uniformly, use length on remaining ties | 34.09% [28.83, 39.24] | 34.75% [29.44, 39.90] | 146 / 292 | 834 / 980 |
| Length on ties | 37.73% [31.13, 44.39] | 37.73% [31.13, 44.39] | 0 / 0 | 688 / 688 |
| Random score ties | 33.78% [29.74, 37.73] | 33.78% [29.74, 37.73] | 0 / 0 | 688 / 688 |
| Length alone | 48.43% [39.07, 57.85] | 48.43% [39.07, 57.85] | 0 / 0 | 0 / 0 |
| Compare every pair directly | 30.07% [24.75, 35.52] | 31.10% [26.28, 36.10] | 344 / 688 | 344 / 688 |

The first two policies both use 688 isolated score calls and 146 comparisons for a single order. With scores in hand, comparing ties uses fewer additional calls than always comparing. Starting from scratch it costs 834 calls versus 344 for direct comparison. Length alone was close to random on this sample. Breaking score ties randomly had lower estimated disagreement than taking the longer answer. The registered primary tests cannot establish superiority over either random score ties or direct comparison.

## Paired gains

A positive gain is a reduction in disagreement from comparing ties. The ordinary prompt asks for factual correctness and fidelity. The secondary structured prompt also requires an instruction-following and factual checklist. Each judge ran via vLLM with greedy decoding. All gains are in percentage points with simultaneous 95% intervals across the 20 contrasts.

| Comparison | Judge | Score ties | Gain over uniform allocation | Gain over length on ties |
|---|---|---:|---:|---:|
| Ordinary | Four-judge mean | 146/344 | +5.84 [−3.12, +14.79] | +9.48 [+0.52, +18.43] |
| Ordinary | Gemma 3 27B | 26/86 | +6.51 [−2.44, +15.46] | +6.86 [−2.09, +15.81] |
| Ordinary | Llama 3.1 8B | 51/86 | +7.75 [−1.20, +16.70] | +15.23 [+6.28, +24.19] |
| Ordinary | Mistral 7B Instruct v0.3 | 38/86 | +1.45 [−7.50, +10.41] | +5.00 [−3.95, +13.95] |
| Ordinary | Qwen2.5 7B | 31/86 | +7.63 [−1.33, +16.58] | +10.81 [+1.86, +19.77] |
| Structured | Four-judge mean | 146/344 | +4.63 [−4.32, +13.59] | +7.62 [−1.34, +16.57] |
| Structured | Gemma 3 27B | 26/86 | +5.12 [−3.83, +14.08] | +5.93 [−3.02, +14.88] |
| Structured | Llama 3.1 8B | 51/86 | +5.94 [−3.01, +14.89] | +10.70 [+1.74, +19.65] |
| Structured | Mistral 7B Instruct v0.3 | 38/86 | +2.45 [−6.50, +11.40] | +6.05 [−2.91, +15.00] |
| Structured | Qwen2.5 7B | 31/86 | +5.02 [−3.93, +13.98] | +7.79 [−1.16, +16.74] |

The matched allocation uses exactly the observed number of ties per judge, spread uniformly without replacement. For each prompt the chance of comparison equals that judge's tie fraction. We recomputed this fraction in each of 20,000 paired prompt bootstrap draws (seed 2026122645). The 95th percentile of the maximum absolute deviation across all 20 gains gave a common half-width of 8.95 points. The ordinary panel's marginal intervals were [+2.71, +8.83] against uniform allocation and [+4.56, +14.71] against length on ties. The wider simultaneous intervals govern the verdict. No null tests were run.

Changing the presentation order changed the chosen response on 100/344 ordinary comparisons (29.07% [23.84, 34.59]) and 125/344 structured comparisons (36.34% [29.94, 43.02]). These comparisons move answer content and change its associated letter together. They do not distinguish a position effect from a label effect.

## Missing preferences and scope

The public preference file lacks one pair, `hs2val_0477_0476`. Assigning every missing vote to either answer and recomputing the allocation on all 87 prompts bounds the ordinary gains at +5.55 to +6.07 points versus uniform allocation and +9.08 to +9.66 versus length on ties. Structured gains range from +4.35 to +4.87 and +7.24 to +7.82. These bounds describe missing votes only.

Using the original correctness ordering for all 87 prompts instead gives the following gains in points. These marginal 95% intervals are a sensitivity check.

| Comparison | Gain over uniform allocation | Gain over length on ties |
|---|---:|---:|
| Ordinary | +6.96 [+3.51, +10.14] | +10.92 [+5.46, +16.52] |
| Structured | +5.27 [+2.11, +8.22] | +8.91 [+3.88, +14.08] |

The sample selected pairs in which one response had correctness 4 of 4 and the other 0 or 1. This vote analysis reuses prompts and model outputs from earlier experiments. It does not test previously unseen prompts, prove factual accuracy, establish distinct rater identities or measure within-person consistency. The intervals quantify sampling variation across prompts for the recorded panel. The comparison budget matches calls, with no measurement of tokens or elapsed deployment time.

## Verification

[Registration](https://github.com/brando90/correlation-is-not-trust/commit/f89e297690050c92076823044c1bfd3cc594fc21) preceded analysis. [Numerical replay](results/panel45.csv) and [full estimates](results/replay45.json) include the model-specific intervals, source hashes and call counts. The [tests](scripts/test_replay45.py) independently average individual ballot disagreements and reconstruct all 20 paired gains and simultaneous intervals. See [replay instructions](README.md).

## Review checks (12-26-2026)

The 9.48-point advantage over length is an average. The individual simultaneous intervals include zero for Gemma and Mistral. The longer answer was the higher-correctness answer on 43/86 matched pairs. On score ties the longer answer incurred 59.43% error [47.92, 70.31] against individual preferences, averaging judges equally. That interval includes chance. Using random tie breaking as fallback for uniform allocation gave 31.89% error [27.85, 36.02] and reduced the estimated gain from 5.84 to 3.64 points [1.99, 5.23]. The fallback change alone contributed 2.20 points [−0.46, 4.68]. These are post hoc marginal 95% intervals over 20,000 paired prompt draws with seed 2026122652. The [sensitivity analysis](results/audit45.json) leaves the original joint decision inconclusive.
