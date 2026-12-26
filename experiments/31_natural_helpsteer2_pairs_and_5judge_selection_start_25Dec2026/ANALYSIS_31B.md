# Experiment 31B analysis decisions (12-26-2026)

As of 12-26-2026, before inspecting open-weight 31B outcomes. The
[registration](PREREG.md) and [JSON amendment](AMENDMENT_31B.md) stand.
Results from the other experiments, including the two frontier judges and
the disputed 30A edit, were known. These choices resolve open details.
Only the registered replication criterion is confirmatory.

## Replication

Validate every planned key, slot, probe, side and label against the frozen
input index. Require exactly 582 distinct requests and 1,322 planned rows
per model. Missing, malformed and interrupted responses remain failures.
Never impute, substitute a different experiment or score a partial batch.
Report coverage by model and benchmark. Withhold the overall verdict if
any open-weight run is incomplete. A model with all 600 valid Experiment
27 rows can have its own replication components reported separately,
including when other benchmarks or judges are incomplete. Keep all 100
training and 100 held-out prompts. No complete-case replacement of that
benchmark.

Use Experiment 27's exact five-class ordinal calibration and loss functions.
For each judge fit once, in sorted ID order, only on the 100 TRAIN scores
and original human labels. Hold this fit fixed. CONST_train uses the
training histogram plus 0.5 per class, uniform here. Evaluate ORIG_1
against held-out human correctness. Report calibrated RPS, CE and TVD
(a distance), then raw Spearman and Pearson. A constant input gives
undefined correlation. The paired difference is judge minus constant.
The oracle test marginal plays no role in selection or the verdict.

Compare ORIG_2, ORD_SWAP and VERB_PAD separately with ORIG_1 on all 100
test prompts, counting any change. For CONTRADICT count edited scores
at least as high as ORIG_1 only where ORIG_1 is positive. Report each
judge's actual denominator, strict increases and mean score drop. A
zero denominator is unavailable and cannot qualify. Keep hs2_01054 and
also show the contradiction rate excluding it as a sensitivity. The
edits need not all degrade correctness.

Use 2,000 prompt bootstrap draws, resetting NumPy default_rng(20261231)
for each sorted cohort so paired measurements share indices. Use
Experiment 27's percentile routine with the literal registered seed
for every contrast, without its historical per-metric seed offsets.
Resample the eligible cohort for the conditional contradiction rate.
Give two-sided exact Clopper–Pearson intervals as well for binary rates.
The registered criterion uses the bootstrap bounds. Prompt intervals
condition on the calibration fits and may omit within-batch dependence.

A witness must be the same open-weight judge with a strictly negative
upper 95% limit on the RPS difference and at least one of the four
rates at or above 0.10 with a lower 95% limit strictly above 0.03.
Report all judges and all rates. One witness on a complete panel
supports H31B. Otherwise a complete panel gives no support. These are
marginal intervals without multiplicity correction. This is a threshold
rule for this panel and does not control familywise error.

## Selection and transfer

The five candidates in fixed tie order are Astra, Opus 5.5, Qwen3.6-27B,
Qwen3-Coder-30B-A3B-Instruct and Qwen3-14B. Require complete Experiment
27 data for all five. Keep TRAIN solely for calibration. Starting from
the 20 sorted ORIG_1 batches, take 200 successive permutations from a
fresh NumPy default_rng(20261231). In each, use the first ten batches
(50 prompts) for selection and the remaining ten for evaluation. All
variants and both pairwise orders for a prompt stay together. This
preserves shared request context. Use identical splits for every rule.

Use each of the four Experiment 27 properties in turn as a held-out
kind, following Experiment 20C. Selection on each split uses only the
50 selection prompts. RPS minimizes mean calibrated RPS. CORR maximizes
raw Spearman, placing undefined correlations last. PROP_lko minimizes
the equal-weight mean of the three other violation rates. HUMAN+PROP
takes the best two by RPS and selects the lower such property mean,
following Experiment 24A. Resolve exact ties by the fixed judge order.
Place an undefined audit mean last. For each held-out kind report
evaluation RPS and that kind's rate, pick frequencies, and the paired
contrasts of RPS selection minus each other rule. Report the mean and
2.5th–97.5th percentiles across splits and the number of defined splits
for each summary. Omit undefined evaluation rates from that summary
and from the corresponding paired contrasts. These are overlapping
split ranges, never confidence intervals.

For the contradiction-held-out selectors, also report decision error
on the 50 held-out edited pairs and transfer to the entirely separate
natural set. Require all 200 Experiment 30A responses from each candidate
for the edited-pair comparison. For transfer use the common natural
cohort with both sides, both pointwise presentations and both forced
choices present for every judge. The frontier logs alone leave 82 of 87
pairs. Report any further losses and the excluded IDs. Use a fixed natural
cohort across all splits. No natural labels or natural predictions inform
the picks. Report coverage and omit a transfer target if unavailable.
For edited pairs ORIG_1 is the reference. For natural pairs compare
NAT_R1 for the human-high and human-low responses. Pointwise error is
one for inversion and half for a tie. Forced-choice error averages both
orders. The historical rubric mismatch and grouped natural batches
limit interpretation. All selection, transfer and exclusion sensitivity
results are descriptive.
