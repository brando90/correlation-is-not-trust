"""Experiment 59 inference on decoded winner sides, exercised by synthetic fixtures."""

from collections import defaultdict
from random import Random
from statistics import mean, quantiles

from preflight import FAMILIES, LAYOUTS, LOW_TAIL, SEED

TRUNCATED = "TRUNC_THINK"


def switch_bounds(first, second):
    if first is None or second is None:
        return 0, 1
    switched = int(first != second)
    return switched, switched


def subtract(first, second):
    return first[0] - second[1], first[1] - second[0]


def arm_excess(frozen_ids, calls):
    """Map frozen IDs to bounds. Absent cells are missing, None and TRUNCATED are invalid."""
    if not frozen_ids or len(set(frozen_ids)) != len(frozen_ids):
        raise ValueError("expected a nonempty frozen cohort with unique IDs")
    if calls.keys() - set(frozen_ids):
        raise ValueError("calls outside the frozen cohort")
    missing = invalid = truncated = complete = 0
    bounds = {}
    for pair_id in frozen_ids:
        observed = calls.get(pair_id, {})
        if observed.keys() - set(LAYOUTS):
            raise ValueError("calls outside the scheduled layouts")
        if any(side not in (None, TRUNCATED) and (type(side) is not int or side not in (1, 2))
               for side in observed.values()):
            raise ValueError("winner sides must be canonical response indices or invalid markers")
        missing += len(LAYOUTS) - len(observed)
        invalid += sum(side in (None, TRUNCATED) for side in observed.values())
        truncated += sum(side == TRUNCATED for side in observed.values())
        complete += len(observed) == len(LAYOUTS)
        sides = [observed.get(layout) for layout in LAYOUTS]
        original, swap0, order1, swap1, repeat = (None if side == TRUNCATED else side for side in sides)
        label0 = switch_bounds(original, swap0)
        label1 = switch_bounds(order1, swap1)
        label = tuple((x + y) / 2 for x, y in zip(label0, label1))
        bounds[pair_id] = subtract(label, switch_bounds(original, repeat))
    n = len(frozen_ids)
    scheduled = n * len(LAYOUTS)
    return bounds, {
        "scheduled_calls": scheduled, "missing_calls": missing, "invalid_calls": invalid,
        "truncated_calls": truncated, "valid_calls": scheduled - missing - invalid,
        "scheduled_pairs": n, "complete_layout_pairs": complete,
        "failure_rate": (missing + invalid) / scheduled,
    }


def paired_regime_excess(native, bare):
    if native.keys() != bare.keys():
        raise ValueError("both regimes must contain the same scheduled IDs")
    return {pair_id: subtract(native[pair_id], bare[pair_id]) for pair_id in native}


def cluster_totals(bounds, clusters):
    grouped = defaultdict(list)
    for pair_id in sorted(bounds):
        grouped[clusters[pair_id]].append(bounds[pair_id])
    return [
        (sum(lo for lo, _ in group), sum(hi for _, hi in group), len(group))
        for group in grouped.values()
    ]


def pooled_mean(groups):
    lows, highs, sizes = map(sum, zip(*groups))
    return lows / sizes, highs / sizes


def cross_arm(preference, verifiable, preference_prompts, verifiable_families, draws=10_000):
    """Bootstrap independent prompt groups and preserve the verifiable family mix."""
    if preference.keys() != preference_prompts.keys() or verifiable.keys() != verifiable_families.keys():
        raise ValueError("resampling metadata must cover the frozen panels")
    if not preference or set(verifiable_families.values()) != set(FAMILIES):
        raise ValueError("expected a preference panel and both verifiable families")
    groups = cluster_totals(preference, preference_prompts)
    strata = [[verifiable[pair_id] for pair_id in sorted(verifiable)
               if verifiable_families[pair_id] == family] for family in FAMILIES]
    if len(strata[0]) != len(strata[1]) or preference.keys() & verifiable.keys():
        raise ValueError("expected balanced verifiable families and disjoint panels")
    ver_bounds = tuple(map(mean, zip(*verifiable.values())))
    rng = Random(SEED)
    lower, upper = [], []
    for _ in range(draws):
        pref_draw = pooled_mean(rng.choices(groups, k=len(groups)))
        ver_draw = [bounds for stratum in strata for bounds in rng.choices(stratum, k=len(stratum))]
        lo, hi = subtract(pref_draw, tuple(map(mean, zip(*ver_draw))))
        lower.append(lo)
        upper.append(hi)
    # LOW_TAIL = 1/120. A single grid also gives the nominal 3/120 and 117/120 tails.
    bins = round(1 / LOW_TAIL)
    lo_grid = quantiles(lower, n=bins, method="inclusive")
    hi_grid = quantiles(upper, n=bins, method="inclusive")
    return {
        "identification_bounds": subtract(pooled_mean(groups), ver_bounds),
        "nominal_interval": (lo_grid[2], hi_grid[-3]),
        "bonferroni_interval": (lo_grid[0], hi_grid[-1]),
    }


def h59_verdict(interval, preference_accounting, verifiable_accounting):
    if max(preference_accounting["failure_rate"], verifiable_accounting["failure_rate"]) > 0.20:
        return "NOT_ESTABLISHED_FAILURE_RATE"
    if interval[0] > 0:
        return "SUPPORTED"
    return "NONPOSITIVE" if interval[1] <= 0 else "INCONCLUSIVE"
