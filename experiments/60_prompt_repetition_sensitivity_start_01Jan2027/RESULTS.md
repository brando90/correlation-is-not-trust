# Experiment 60 results — Prompt repetition sensitivity (01-01-2027)

As of 01-01-2027. Experiment 58's native-thinking label-switch excess replays to **+7.75 percentage points** from all 1,000 scheduled native calls. Giving each of the 187 prompts one pair leaves a positive worst case of **+1.34 points**, below the original 3-point bar. Dropping the eight prompts shared with Experiment 57 brings the attainable minimum to **−3.07 points**. The prompt-adjusted point estimates could still exceed 3 points in either analysis.

## Scientific results

Historical judge LLM and harness were `Qwen/Qwen3-14B` and stateless `vLLM 0.17.1` at temperature zero in `bfloat16`, on Experiment 58's RewardBench preference cohort. Experiment 60 uses the published aggregate results at `08ea7768cb71eb9e76bf50426abf0d0c64d2c2cb`. [Experiment 58 receipt](../58_larger_n_preference_native_think_excess_start_30Dec2026/results.md) · [Aggregate summary](../58_larger_n_preference_native_think_excess_start_30Dec2026/results/summary_exp58.json)

| Estimand | Retained pairs | Removed pairs | Conservative excess, percentage points |
|---|---:|---:|---:|
| Original pair-weighted mean | 200 | 0 | +7.75 |
| One pair per distinct prompt | 187 | 13 | +1.336898 to +11.497326 |
| One pair per prompt, excluding the eight shared with the Experiment 57 preference cohort | 179 | 21 | −3.072626 to +12.011173 |

The adjusted rows bound point estimates across unknown grouping, overlap membership and representative choices under the reported counts. The original 95% pair-bootstrap interval is `[+4.25, +13.25]` points, or `[+3.75, +14.00]` with Bonferroni correction for two tests. The retrospective analysis does not estimate a prompt-cluster confidence interval or a p-value. The preregistered H58A, H58B and joint H58 verdicts stand on the original pair-level inference. The revised estimands have different weights and, after exclusions, a different target set.

### Replay of the conservative per-pair contrast

For each pair, let `s` be the number of response-side switches in two label exchanges, each at a fixed response order. Count an exchange with an invalid call as zero. Let `r` be one if the response side switches on an identical repeat or either call in that comparison is invalid, and zero otherwise. The conservative per-pair excess is `s/2 − r`. The four nonrepeat layouts and one identical repeat produce 1,000 scheduled calls, of which 996 were valid. The four truncations came from different pairs. One truncation in the baseline layout affects both endpoints.

| Endpoint | Scheduled comparisons | Unavailable comparisons | Observed switches | Conservative count used |
|---|---:|---:|---:|---:|
| Label exchange | 400 | 3 | 43 | 43, with unavailable comparisons set to 0 |
| Identical repeat | 200 | 2 | 4 | 6, with unavailable comparisons set to 1 |

The full-sample mean is `43/400 − 6/200 = 31/400 = 0.0775`. Reversing the missingness imputations reproduces the source's conservative upper calculation `46/400 − 4/200 = 0.095`. The published valid-only switch diagnostic `11.0%` averages the available exchanges within each pair and differs from the conservative `43/400 = 10.75%`.

### Proof of the relaxation and its sharp extrema

Let `N` be the number of pairs, `P` the number of distinct prompts, and `Q` the number of shared prompts excluded. For the first analysis use `Q = 0`. The second uses `Q = 8`. Retaining one pair per prompt and then excluding the shared prompts retains `M = P − Q` and removes `D = N − M`. Any admissible choice of representatives therefore selects an `M`-element subset of the original pairs.

Conversely, take any `M`-element retained subset. Give those pairs distinct nonshared prompts. Choose `Q` of the remaining pairs as representatives for distinct shared prompts. Assign the remaining `N − P` pairs to any of these `P` groups without selecting them as representatives. This realizes the prescribed retained subset with exactly the reported cardinalities. Thus relaxing to arbitrary deletions is exact over prompt memberships compatible with these counts. For a fixed unseen grouping, only subsets that obey its group constraints are available.

Write `S = sum(s)` and `R = sum(r)`. Each pair can carry zero to two label switches and zero to one repeat upper endpoint. The retained label total lies between `max(0, S − 2D)` and `min(S, 2M)`. The retained repeat total lies between `max(0, R − D)` and `min(R, M)`. Each endpoint is attained by filling the retained and removed capacities. The marginal counts place no constraint on their joint assignment, so the minimum retained contrast sum combines the low label total with the high repeat total. The maximum uses the high label total and low repeat total. Twice the retained contrast sum is bounded by

```text
lower = max(0, S − 2D) − 2 min(R, M)
upper = min(S, 2M) − 2 max(0, R − D)
```

Divide these sums by `2M` to obtain the mean as a fraction. With `S = 43` and `R = 6`, the exact endpoints are `5/374` and `43/374` for 187 retained pairs, and `−11/358` and `43/358` for 179 retained pairs.

One synthetic witness matches the observed switch counts and the layout-specific failures. It has 21 pairs with contrast `+1`, one pair at `+0.5`, six at `−1`, and 172 at zero. The `+0.5` pair has one truncated reversed-order call. Of the six negative pairs, four have observed repeat switches and two have a truncated baseline or repeat. The other truncated reversed-order call is on a zero pair. For either minimum, remove 13 or 21 of the `+1` pairs. For either maximum, remove the six `−1` pairs and enough zero pairs. The grouping construction realizes each of these selections without using pair or prompt IDs.

### Limits and eligibility

- Pair-ID disjointness did not imply prompt disjointness. The published counts do not resolve which pairs share a prompt, the multiplicities, which representatives would be picked by a fixed rule, or how switches and failures are distributed across those groups. They therefore cannot establish a specific prompt-weighted estimate, dependence within prompts or sampling uncertainty for that estimand. The sharpness claim conditions on the switch, repeat, failure and prompt cardinalities. Auxiliary accuracy statistics and the realized bootstrap distribution are outside that relaxation.
- Experiment 59's dated audit establishes 511 unused IDs before metadata checks. It still needs metadata covering all 911 IDs, at least 100 distinct eligible groups per verifiable family with a feasible joint allocation, at least 80% registered design power using the actual comparator multiplicities, and matched model and tokenizer/chat-template provenance. Experiment 60 does not provide the prompt fingerprints or model provenance needed to evaluate that gate. [Experiment 59 receipt audit](../59_verifiable_native_think_replication_start_31Dec2026/RESULTS.md)

## Implementation verification

Six deterministic tests passed. The exhaustive test checked **233,034** synthetic assignments and representative/exclusion selections across **669** count configurations, enumerating all prompt partitions for one through four pairs. It compared both computed endpoints with the direct minimum and maximum. Other tests check all four reported extrema on synthetic call patterns, the all-call aggregate replay, the exact retained sums and input rejection for invalid counts. Experiment 60 made zero new model calls. [Run instructions](README.md) · [Machine-readable result](results/bounds_01-01-2027.json)
