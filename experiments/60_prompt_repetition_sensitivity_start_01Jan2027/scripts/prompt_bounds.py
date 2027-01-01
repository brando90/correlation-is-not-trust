"""Compute separate registered aggregate and post-hoc fixed-score prompt bounds."""

import argparse
import csv
import io
import json
import subprocess
from collections import Counter
from fractions import Fraction
from itertools import product
from pathlib import Path


RESULTS = Path(__file__).resolve().parents[1] / "results"
RECEIPT = RESULTS / "exp58_receipt_01-01-2027.json"
SOURCE = "08ea7768cb71eb9e76bf50426abf0d0c64d2c2cb"
EXP58 = "experiments/58_larger_n_preference_native_think_excess_start_30Dec2026/results"
LAYOUTS = {
    (0, 0, 0): "baseline", (0, 1, 0): "label_swap", (1, 0, 0): "reverse_order",
    (1, 1, 0): "reverse_order_label_swap", (0, 0, 1): "identical_repeat",
}


def retained_half_units(pairs, switches, repeat_upper, retained):
    """Sharp for unrestricted endpoint totals only, without failure constraints."""
    if not 1 <= retained <= pairs:
        raise ValueError("retained count must be between one and the pair count")
    if not 0 <= switches <= 2 * pairs or not 0 <= repeat_upper <= pairs:
        raise ValueError("endpoint counts exceed available comparisons")

    removed = pairs - retained
    switch_min = max(0, switches - 2 * removed)
    switch_max = min(switches, 2 * retained)
    repeat_min = max(0, repeat_upper - removed)
    repeat_max = min(repeat_upper, retained)
    return switch_min - 2 * repeat_max, switch_max - 2 * repeat_min


def layout_bounds(pairs, switches, repeats, failures, retained):
    """Exact endpoint-count bounds when each failed call belongs to a distinct pair."""
    baseline = failures["baseline"]
    repeat = failures["identical_repeat"]
    other = sum(failures.values()) - baseline - repeat
    complete = pairs - sum(failures.values())
    if complete == pairs:
        return retained_half_units(pairs, switches, repeats, retained)
    label_slots = 2 * pairs - baseline - other
    repeat_slots = pairs - baseline - repeat
    low, high = 2 * retained, -2 * retained
    # A missing baseline consumes a label slot AND forces a repeat penalty.
    # Count retained failures of each type before allocating observed switches.
    for b, r, o in product(range(baseline + 1), range(repeat + 1), range(other + 1)):
        if not 0 <= retained - b - r - o <= complete:
            continue
        label_kept = 2 * retained - b - o
        repeat_kept = retained - b - r
        forced = b + r
        lo = max(0, switches - (label_slots - label_kept)) - 2 * (forced + min(repeats, repeat_kept))
        hi = min(switches, label_kept) - 2 * (forced + max(0, repeats - (repeat_slots - repeat_kept)))
        low, high = min(low, lo), max(high, hi)
    return low, high


def mean_in_points(half_units, pairs):
    exact = Fraction(100 * half_units, 2 * pairs)
    return {"sum_half_units": half_units, "percentage_points": round(float(exact), 6)}


def replay(receipt):
    """Run the original aggregate-only analysis without loading individual scores."""
    failures = receipt["truncated_calls_by_layout"]
    if set(failures) != set(LAYOUTS.values()):
        raise ValueError("expected all five failure layouts")
    counts = [value for key, value in receipt.items()
              if key not in {"source_commit", "truncated_calls_by_layout"}]
    if any(type(value) is not int or value < 0 for value in counts + list(failures.values())):
        raise ValueError("counts must be nonnegative integers")
    pairs = receipt["pairs"]
    prompts = receipt["distinct_prompts"]
    shared = receipt["prompts_shared_with_exp57"]
    if not 0 <= shared < prompts <= pairs:
        raise ValueError("prompt counts must leave a nonempty retained sample")

    truncated = sum(failures.values())
    scheduled = receipt["native_calls"]
    valid = receipt["valid_native_calls"]
    if scheduled != 5 * pairs or scheduled - valid != truncated:
        raise ValueError("the receipt must account for all five calls per pair")
    if pairs - receipt["complete_valid_native_pairs"] != truncated:
        raise ValueError("unavailable comparisons require failures on distinct pairs")

    missing_label = truncated - failures["identical_repeat"]
    missing_repeat = failures["baseline"] + failures["identical_repeat"]
    switches = receipt["observed_label_switches"]
    repeat_lower = receipt["observed_repeat_switches"]
    if not 0 <= switches <= 2 * pairs - missing_label:
        raise ValueError("observed switches exceed label comparisons with two valid calls")
    if not 0 <= repeat_lower <= pairs - missing_repeat:
        raise ValueError("observed repeat switches exceed repeat comparisons with two valid calls")
    repeat_upper = repeat_lower + missing_repeat

    sensitivity = {}
    for scenario, retained in (
        ("one_pair_per_prompt", prompts),
        ("one_pair_per_prompt_excluding_exp57_shared", prompts - shared),
    ):
        low, high = layout_bounds(pairs, switches, repeat_lower, failures, retained)
        sensitivity[scenario] = {
            "retained_pairs": retained,
            "removed_pairs": pairs - retained,
            "minimum": mean_in_points(low, retained),
            "maximum": mean_in_points(high, retained),
        }

    return {
        "source_commit": receipt["source_commit"],
        "native_calls": {"scheduled": scheduled, "valid": valid, "truncated": truncated},
        "label_comparisons": {
            "scheduled": 2 * pairs,
            "unavailable": missing_label,
            "switches_lower": switches,
            "switches_upper": switches + missing_label,
        },
        "repeat_comparisons": {
            "scheduled": pairs,
            "unavailable": missing_repeat,
            "switches_lower": repeat_lower,
            "switches_upper": repeat_upper,
        },
        "original_retained_pairs": pairs,
        "original_contrast_lower": mean_in_points(switches - 2 * repeat_upper, pairs),
        "original_contrast_upper": mean_in_points(
            switches + missing_label - 2 * repeat_lower, pairs
        ),
        "point_estimate_sensitivity": sensitivity,
    }


def published(filename):
    return subprocess.check_output(
        ["git", "--no-lazy-fetch", "--no-replace-objects", "show", f"{SOURCE}:{EXP58}/{filename}"],
        cwd=RESULTS, text=True, encoding="utf-8",
    )


def native_blocks(stream):
    """Project the five public numeric fields in the runner's original block order."""
    rows = csv.reader(stream)
    header = next(rows, [])
    fields = ("resp_order", "label_swap", "is_repeat", "valid", "winner_side")
    if any(header.count(name) != 1 for name in fields):
        raise ValueError("missing or duplicated native call columns")
    indices = [header.index(name) for name in fields]
    block = []
    order = tuple(LAYOUTS)
    for row in rows:
        if len(row) != len(header):
            raise ValueError("malformed native call")
        *layout, valid, winner = (int(row[i]) for i in indices)
        if tuple(layout) != order[len(block)]:
            raise ValueError("unexpected layout in five-call block")
        if (valid, winner) not in {(1, 1), (1, 2), (0, 0)}:
            raise ValueError("invalid winner/validity combination")
        block.append(winner)
        if len(block) == 5:
            yield tuple(block)
            block = []
    if block:
        raise ValueError("incomplete five-call block")


def measure(blocks):
    """Count conservative half-units. Zero denotes a missing side, one the chosen side."""
    histogram = Counter()
    failures = dict.fromkeys(LAYOUTS.values(), 0)
    label = repeat = valid_wins = hard_half_wins = inversions = 0
    valid_only = Fraction()
    for block in blocks:
        if block.count(0) > 1:
            raise ValueError("expected failures on distinct pairs")
        for name, side in zip(LAYOUTS.values(), block):
            failures[name] += side == 0
        a, b, c, d, rep = block
        available = [x != y for x, y in ((a, b), (c, d)) if x and y]
        s = sum(available)
        valid_only += Fraction(s, len(available))
        changed = bool(a and rep and a != rep)
        label += s
        repeat += changed
        histogram[s - 2 * (changed or not a or not rep)] += 1
        wins, losses = block[:4].count(1), block[:4].count(2)
        valid_wins += wins
        hard_half_wins += 2 * (wins > losses) + (wins == losses)
        inversions += losses == 4
    return histogram, failures, label, repeat, valid_only, valid_wins, hard_half_wins, inversions


def fixed_bounds(histogram, retained):
    """Extremize a retained sum without reallocating observed switches."""
    if any(type(k) is not int or not -2 <= k <= 2 or type(n) is not int or n < 0
           for k, n in histogram.items()):
        raise ValueError("invalid contribution histogram")
    scores = sorted(Counter(histogram).elements())
    if not 1 <= retained <= len(scores):
        raise ValueError("invalid retained count")
    return sum(scores[:retained]), sum(scores[-retained:])


def supplement(receipt, stream, native):
    """Check the published calls and separate the realized and reallocated contrasts."""
    result = replay(receipt)
    if receipt["source_commit"] != SOURCE:
        raise ValueError("wrong Experiment 58 revision")
    hist, failures, label, repeat, diagnostic, wins, hard, inversions = measure(native_blocks(stream))
    n = receipt["pairs"]
    if (sum(hist.values()) != n or failures != receipt["truncated_calls_by_layout"]
            or label != receipt["observed_label_switches"] or repeat != receipt["observed_repeat_switches"]
            or sum(k * v for k, v in hist.items()) != result["original_contrast_lower"]["sum_half_units"]):
        raise ValueError("five-call replay disagrees with the aggregate receipt")
    incomplete = result["label_comparisons"]["unavailable"]
    rates = {
        "acc_1call": Fraction(2 * wins + incomplete, 8 * n),
        "acc_4way_hard": Fraction(hard, 2 * n),
        "label_exchange_rate": diagnostic / n,
        "identical_repeat_rate": Fraction(repeat, n),
    }
    if (any(value != Fraction(str(native[key])) for key, value in rates.items())
            or native["strict_inv"] != f"{inversions}/{n}"):
        raise ValueError("accuracy, inversion or switch diagnostics differ from Experiment 58")

    result["native_diagnostics"] = {
        "valid_nonrepeat_wins": wins, "hard_vote_half_wins": hard,
        "strict_inversions": inversions, **{k: float(v) for k, v in rates.items()},
    }
    result["aggregate_relaxation"] = result.pop("point_estimate_sensitivity")
    result["observed_half_unit_histogram"] = {str(k): hist[k] for k in range(-2, 3)}
    fixed = {}
    for name, scenario in result["aggregate_relaxation"].items():
        m = scenario["retained_pairs"]
        lo, hi = fixed_bounds(hist, m)
        fixed[name] = {
            "retained_pairs": m, "removed_pairs": n - m,
            "minimum": mean_in_points(lo, m), "maximum": mean_in_points(hi, m),
            "minimum_above_three_points": 100 * lo > 3 * 2 * m,
        }
    result["posthoc_fixed_scores"] = fixed
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--aggregate-only", action="store_true",
                        help="Reproduce the registered analysis using only the aggregate receipt")
    receipt = json.loads(RECEIPT.read_text(encoding="utf-8"))
    if parser.parse_args().aggregate_only:
        report = replay(receipt)
    else:
        native = json.loads(published("summary_exp58.json"))["arms"]["native_think"]
        report = supplement(receipt, io.StringIO(published("preference_qwen3_14b_native_think.csv")), native)
    print(json.dumps(report, indent=2))
