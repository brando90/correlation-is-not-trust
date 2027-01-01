# Experiment 60 results — Prompt repetition sensitivity (01-01-2027)

As of 01-01-2027. **Holding the published pair scores fixed, the excess stays above 3 points with one pair per prompt. After excluding the eight prompts shared with Experiment 57, it stays positive but can fall below 3 points.** These are bounds on point estimates. They cannot replace Experiment 58's pair-bootstrap confidence intervals.

## Scientific results

The historical judge LLM was `Qwen/Qwen3-14B` with native thinking in stateless `vLLM 0.17.1`, temperature zero and `bfloat16`. All 1,000 scheduled calls on the 200 RewardBench preference pairs count, including four failures. The source revision is `08ea7768cb71eb9e76bf50426abf0d0c64d2c2cb`. [Experiment 58 receipt](../58_larger_n_preference_native_think_excess_start_30Dec2026/results.md) · [Aggregate summary](../58_larger_n_preference_native_think_excess_start_30Dec2026/results/summary_exp58.json)

| Pairs retained | Removed | Observed pair scores fixed, points | Switch, repeat, failure and prompt counts only, points |
|---|---:|---:|---:|
| 200 original pairs | 0 | +7.75 | +7.75 |
| 187, one per prompt | 13 | +3.208556 to +9.893048 | +1.336898 to +11.497326 |
| 179, excluding shared prompts | 21 | +1.117318 to +10.335196 | −3.072626 to +12.011173 |

The [registered analysis](PREREG.md) permits reallocating switches between pairs. Its bounds appear in the right column. The [post-hoc supplement](POSTHOC.md) fixes the observed contributions and varies only the unknown prompt groups, representatives and shared membership. The earlier −3.07-point minimum cannot occur for these observed contributions. Under either analysis, the bounds are conditional on the stated information. A particular grouping could narrow them.

The original 95% pair-bootstrap interval is `[+4.25, +13.25]` points, or `[+3.75, +14.00]` with Bonferroni correction for two tests. The retrospective analysis does not estimate a prompt-cluster confidence interval or a p-value. The preregistered H58A, H58B and joint H58 verdicts stand on the original pair-level inference. The revised estimands have different weights and, after exclusions, a different target set.

### Replay of the conservative per-pair contrast

For each pair, let `s` be the number of response-side switches in two label exchanges, each at a fixed response order. Count an exchange with an invalid call as zero. Let `r` be one if the response side switches on an identical repeat or either call in that comparison is invalid, and zero otherwise. The conservative per-pair excess is `s/2 − r`. The four nonrepeat layouts and one identical repeat produce 1,000 scheduled calls, of which 996 were valid. The four truncations came from different pairs. One truncation in the baseline layout affects both endpoints.

| Endpoint | Scheduled comparisons | Unavailable comparisons | Observed switches | Conservative count used |
|---|---:|---:|---:|---:|
| Label exchange | 400 | 3 | 43 | 43, with unavailable comparisons set to 0 |
| Identical repeat | 200 | 2 | 4 | 6, with unavailable comparisons set to 1 |

The full-sample mean is `43/400 − 6/200 = 31/400 = 0.0775`. Reversing the missingness imputations reproduces the source's conservative upper calculation `46/400 − 4/200 = 0.095`. The published valid-only switch diagnostic `11.0%` averages the available exchanges within each pair and differs from the conservative `43/400 = 10.75%`.

The supplementary replay reads the published [native calls](../58_larger_n_preference_native_think_excess_start_30Dec2026/results/preference_qwen3_14b_native_think.csv) in the consecutive five-layout blocks specified by the [Experiment 58 scheduler](../58_larger_n_preference_native_think_excess_start_30Dec2026/scripts/build_exp58_plan.py). It checks each layout, validity flag and winner side. It uses no pair or prompt IDs. The failure counts in baseline, swapped, reversed, reversed-swapped and repeat order are 1, 0, 2, 0 and 1. Twice the lower contrast is the integer `x = s − 2r`.

| Half-units x | −2 | −1 | 0 | +1 | +2 | Total |
|---|---:|---:|---:|---:|---:|---:|
| Observed pair count | 2 | 2 | 165 | 25 | 6 | 200 |

### Exact deletion argument

For `N` pairs and `P` prompts, let `Q` be the number of shared groups **excluded**. The number of shared groups is eight in both analyses. Every choice leaves `M = P − Q` representatives and removes `D = N − M` pairs.

Conversely, take any subset of `M` pairs. When `Q = 0`, give the 187 representatives distinct prompts and mark any eight of those prompts as shared, keeping them all. When `Q = 8`, give the 179 retained pairs distinct nonshared prompts, then select eight excluded pairs to represent distinct shared prompts. In either case, assign the remaining 13 pairs to arbitrary groups without selecting them. Every retained subset is therefore feasible under the known prompt counts. The same construction realizes any 179-subset nested inside a 187-subset by marking their eight differences as shared.

For fixed scores, replacing a retained score with a smaller omitted one can only lower the sum. Thus the smallest and largest `M` scores attain the endpoints. The original sum is 31 half-units. The largest 13 sum to 19 and the largest 21 to 27. The smallest 13 and smallest 21 each sum to −6. Dividing the retained sums by twice the retained count gives **12/374 to 37/374**, then **4/358 to 37/358**. The two minima can occur under one nested selection, as can the two maxima.

### Registered aggregate relaxation

Write `S = sum(s)` and `R = sum(r)`. Each pair can carry zero to two label switches and zero to one repeat upper endpoint. The retained label total lies between `max(0, S − 2D)` and `min(S, 2M)`. The retained repeat total lies between `max(0, R − D)` and `min(R, M)`. Each endpoint is attained by filling the retained and removed capacities. Before conditioning on the failures, the marginal counts place no constraint on their joint assignment, so the minimum retained contrast sum combines the low label total with the high repeat total. The maximum uses the high label total and low repeat total. Twice the retained contrast sum is bounded by

```text
lower = max(0, S − 2D) − 2 min(R, M)
upper = min(S, 2M) − 2 max(0, R − D)
```

Divide these sums by `2M` to obtain the mean as a fraction. With `S = 43` and `R = 6`, the exact endpoints are `5/374` and `43/374` for 187 retained pairs, and `−11/358` and `43/358` for 179 retained pairs.

One synthetic witness matches the observed switch counts and the layout-specific failures. It has 21 pairs with contrast `+1`, one pair at `+0.5`, six at `−1`, and 172 at zero. The `+0.5` pair has one truncated reversed-order call. Of the six negative pairs, four have observed repeat switches and two have a truncated baseline or repeat. The other truncated reversed-order call is on a zero pair. For either minimum, remove 13 or 21 of the `+1` pairs. For either maximum, remove the six `−1` pairs and enough zero pairs. The grouping construction realizes each of these selections without using pair or prompt IDs.

The unrestricted formula alone can overstate the range for other failure layouts. For example, with two pairs and one failed reversed call on each, two observed switches must split one per pair. With no repeat penalty, either representative scores exactly 50 points. The code now enumerates retained numbers of baseline, repeat and other failures. A failed baseline removes one label slot and forces the repeat penalty. Other nonrepeat failures remove one label slot. A failed repeat forces only the repeat penalty. All failures are on distinct pairs. For each allocation, fill the remaining valid label and repeat slots up to their capacities on each side. Each available switch can be set independently by choosing the corresponding other side given the baseline. The minimum and maximum over allocations are sharp. The historical aggregate endpoints remain unchanged.

### Why accuracy narrows the aggregate relaxation

The [Experiment 58 scoring rule](../58_larger_n_preference_native_think_excess_start_30Dec2026/scripts/analyze_exp58.py) gives 674 wins among 797 valid nonrepeat calls, with half credit on three invalid calls. This yields `(674 + 1.5) / 800 = 84.4375%`. The four-way vote gives 172.5 wins over 200 pairs (86.25%), with 15 strict inversions. The replay verifies all three totals.

Four times the four-way wins minus the valid nonrepeat wins is `4 × 172.5 − 674 = 16`. A complete four-call block contributes at most one to that difference, and a positive contribution requires exactly one label switch. Each of the three incomplete blocks can contribute at most two. Thus at least ten complete blocks have one switch, leaving at most 16 double-switch pairs among 43 total switches. Removing 21 pairs can remove at most `2 × 16 + 5 = 37` half-units. With the two accuracy totals added, the minimum becomes `(31 − 37) / 358 = −1.675978` points.

A synthetic [accuracy witness](tests/test_prompt_bounds.py) has 16 pairs at +2 half-units, 11 at +1, six at −2 and 167 at zero. It matches both accuracy totals, the 15 strict inversions, the failure layouts and switch diagnostics. It attains that tighter minimum, the original aggregate minimum for 187 representatives and both aggregate maxima. This intermediate check still allows different pair scores from the published calls.

### Limits and eligibility

- The counts leave actual group membership, multiplicities, dependence and the rule for selecting representatives unknown. The archived scores cannot identify the actual prompt-adjusted mean. No prompt fingerprints were recovered or inferred.
- Experiment 59's dated audit establishes 511 unused IDs before metadata checks. It still needs metadata covering all 911 IDs, at least 100 distinct eligible groups per verifiable family with a feasible joint allocation, at least 80% registered design power using the actual comparator multiplicities, and matched model and tokenizer/chat-template provenance. Experiment 60 does not provide the prompt fingerprints or model provenance needed to evaluate that gate. [Experiment 59 receipt audit](../59_verifiable_native_think_replication_start_31Dec2026/RESULTS.md)

## Implementation verification

All 12 deterministic tests passed. The unrestricted endpoint test enumerates 233,034 assignments and selections across 669 count configurations. Separate tests check all failure types on three pairs, fixed scores under every prompt partition through four pairs and a nested sum enumeration on the full observed histogram. That independent enumeration finds 504 attainable pairs of retained sums, including (12, 4) and (37, 37). The registered receipt still reproduces byte for byte. The analysis used no internet, new model calls or new scoring. [Replay](README.md) · [Combined results](results/bounds_01-01-2027.json) · [Original aggregate result](results/aggregate_bounds_01-01-2027.json)
