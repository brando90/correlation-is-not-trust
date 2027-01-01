"""Replay Experiment 58's aggregate native-thinking receipt without prompt or pair IDs."""

import json
from fractions import Fraction
from pathlib import Path


RESULTS = Path(__file__).resolve().parents[1] / "results"
RECEIPT = RESULTS / "exp58_receipt_01-01-2027.json"


def retained_half_units(pairs, switches, repeat_upper, retained):
    """Return the sharp range of retained sum(2 * per-pair contrast)."""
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


def mean_in_points(half_units, pairs):
    exact = Fraction(100 * half_units, 2 * pairs)
    return {"sum_half_units": half_units, "percentage_points": round(float(exact), 6)}


def replay(receipt):
    pairs = receipt["pairs"]
    prompts = receipt["distinct_prompts"]
    shared = receipt["prompts_shared_with_exp57"]
    if not 0 <= shared < prompts <= pairs:
        raise ValueError("prompt counts must leave a nonempty retained sample")

    failures = receipt["truncated_calls_by_layout"]
    truncated = sum(failures.values())
    scheduled = receipt["native_calls"]
    valid = receipt["valid_native_calls"]
    if scheduled != 5 * pairs or scheduled - valid != truncated:
        raise ValueError("the receipt must account for all five calls per pair")
    if min(failures.values()) < 0 or not 0 <= valid <= scheduled:
        raise ValueError("invalid call totals")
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
        low, high = retained_half_units(pairs, switches, repeat_upper, retained)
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


if __name__ == "__main__":
    receipt = json.loads(RECEIPT.read_text(encoding="utf-8"))
    print(json.dumps(replay(receipt), indent=2))
