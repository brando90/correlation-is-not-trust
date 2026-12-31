# Experiment 59 receipt audit and offline checks (12-31-2026)

As of 12-31-2026. **WIP — no Experiment 59 scientific outcome has been measured.** The frozen receipts establish 511 unused pair IDs relative to Experiments 57 and 58. The metadata needed to certify prompt disjointness, final eligibility and planning power was unavailable in the scoped offline inputs.

## Scientific record from 12-30-2026

The stateless `vLLM 0.17.1` harness ran `Qwen/Qwen3-14B` at temperature `0.0` in `bfloat16`. Experiment 57's native-thinking preference-minus-verifiable switch excess was inconclusive at 100 pairs per arm, with adjusted 95% interval `[-6.50, +19.00]` percentage points (pair bootstrap with Bonferroni `m=3`, p-value unavailable). Experiment 58's 200-pair preference follow-up reported a conservative excess of `+7.75` percentage points with adjusted 95% interval `[+3.75, +14.00]` (pair bootstrap with Bonferroni `m=2`, p-value unavailable). Experiment 58 measured the preference arm only. Its receipt records 187 distinct prompts and eight prompts shared with Experiment 57 despite pair-ID disjointness. [Experiment 57 receipt](../57_within_rewardbench_verifiability_split_start_30Dec2026/results.md) · [Experiment 58 receipt](../58_larger_n_preference_native_think_excess_start_30Dec2026/results.md)

| RewardBench family | Experiment 54 frame | IDs in Experiment 57 | IDs in Experiment 58 | Unused IDs before metadata gates | Planned eligible prompt groups |
|---|---:|---:|---:|---:|---:|
| `math-prm` | 447 | 50 | 0 | 397 | 100 |
| `hep-python` | 164 | 50 | 0 | 114 | 100 |
| Total | 611 | 100 | 0 | 511 | 200 |

Both families contain unused pair IDs. Both families also appear in Experiment 57. These counts establish novelty relative to Experiments 57 and 58 by ID. The Experiment 54 frame was used in earlier work. The offline audit reads only the pair ID and subset columns of the [Experiment 54 verifiable frame](../54_deployment_leaderboard_reversals_and_objective_verifiable_truth_start_27Dec2026/results/rb_labels.csv), the two [Experiment 57 cohort receipts](../57_within_rewardbench_verifiability_split_start_30Dec2026/results/), and the [Experiment 58 preference receipt](../58_larger_n_preference_native_think_excess_start_30Dec2026/results/preference_labels_200.csv) at the registered Git commit. [Machine-readable receipt audit](results/receipt_inventory_12-31-2026.json)

## Implementation checks

**23 deterministic tests passed.** These include the ID audit and static source parity for the shared prompts, five layouts, thinking flags, output-token limits, parser, and per-call runner. Synthetic tests cover metadata schema, rejection of missing coverage and short families, cross-panel and within-panel prompt overlap, length and context boundaries, the full scheduled-call denominator, conservative paired excess and the prompt-cluster bootstrap.

| Synthetic case | Preference pairs / prompt groups | Effective preference count | Approximate design power | Gate |
|---|---:|---:|---:|---|
| 13 groups of size 2, 174 singletons | 200 / 187 | 176.99 | 83.10% | Pass |
| One group of size 14, 186 singletons | 200 / 187 | 104.71 | 64.27% | Block |

With 200 synthetic verifiable items, the first case has 33.65% approximate power at a 5-point gap and 67.49% at the higher-variance 8.5-point scenario. These are deterministic planning approximations under the assumptions in the preregistration.

## Remaining gate

The authorized metadata must cover all 911 required IDs, demonstrate at least 100 distinct eligible prompt groups in each family with a feasible joint allocation, and pass the 80% design-power gate using the archived comparator's actual prompt multiplicities. The code family can lose at most 14 of its 114 unused IDs before its quota becomes unreachable. The coordinator must also verify matched weight and chat-template provenance. The dated public receipts carry the counts above but lack prompt fingerprints, complete eligibility fields, and exact model/tokenizer identity records. See the [export contract and offline command](README.md).
