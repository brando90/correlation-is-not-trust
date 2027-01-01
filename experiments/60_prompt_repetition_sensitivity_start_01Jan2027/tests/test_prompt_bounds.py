import json
import sys
import unittest
from collections import defaultdict
from fractions import Fraction
from itertools import combinations, product
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from prompt_bounds import RECEIPT, replay, retained_half_units


def partitions(size):
    """Generate each partition of range(size) into nonempty prompt groups once."""
    if size == 0:
        yield ()
        return
    for groups in partitions(size - 1):
        yield (*groups, (size - 1,))
        for index, group in enumerate(groups):
            yield (*groups[:index], (*group, size - 1), *groups[index + 1 :])


def representative_selections(size):
    """Enumerate the actual two-stage operations, including pre-exclusion choices."""
    for groups in partitions(size):
        indices = range(len(groups))
        for representatives in product(*groups):
            for shared in range(len(groups)):
                for excluded in combinations(indices, shared):
                    retained = tuple(representatives[i] for i in indices if i not in excluded)
                    yield len(groups), shared, retained


class PromptBoundsTests(unittest.TestCase):
    def setUp(self):
        self.receipt = json.loads(RECEIPT.read_text(encoding="utf-8"))

    def test_original_native_call_replay(self):
        result = replay(self.receipt)
        self.assertEqual(result["native_calls"], {"scheduled": 1000, "valid": 996, "truncated": 4})
        self.assertEqual(result["label_comparisons"], {
            "scheduled": 400, "unavailable": 3, "switches_lower": 43, "switches_upper": 46,
        })
        self.assertEqual(result["repeat_comparisons"], {
            "scheduled": 200, "unavailable": 2, "switches_lower": 4, "switches_upper": 6,
        })
        self.assertEqual(result["original_contrast_lower"]["percentage_points"], 7.75)
        self.assertEqual(result["original_contrast_upper"]["percentage_points"], 9.5)

    def test_reported_extrema_use_exact_numerators(self):
        result = replay(self.receipt)["point_estimate_sensitivity"]
        for scenario, expected in (
            ("one_pair_per_prompt", (187, 5, 43)),
            ("one_pair_per_prompt_excluding_exp57_shared", (179, -11, 43)),
        ):
            stage = result[scenario]
            actual = (stage["retained_pairs"], stage["minimum"]["sum_half_units"],
                      stage["maximum"]["sum_half_units"])
            self.assertEqual(actual, expected)

    def test_all_extrema_have_synthetic_call_level_witnesses(self):
        # Fictional response indices in layout order (00, 01, 10, 11, repeat).
        calls = (
            [(0, 1, 0, 1, 0)] * 21
            + [(0, 1, None, 0, 0)]
            + [(0, 0, 0, 0, 1)] * 4
            + [(None, 0, 0, 0, 0), (0, 0, 0, 0, None), (0, 0, None, 0, 0)]
            + [(0, 0, 0, 0, 0)] * 171
        )
        self.assertEqual(sum(choice is None for pair in calls for choice in pair), 4)
        self.assertEqual(sum(None in pair for pair in calls), 4)
        valid_only_scores = []
        contributions = []
        switches = repeat_observed = repeat_high = 0
        for a, b, c, d, repeat in calls:
            readable = [x != y for x, y in ((a, b), (c, d)) if x is not None and y is not None]
            valid_only_scores.append(Fraction(sum(readable), len(readable)))
            repeat_valid = a is not None and repeat is not None
            repeat_is_switch = repeat_valid and a != repeat
            repeat_upper = not repeat_valid or repeat_is_switch
            contributions.append(sum(readable) - 2 * repeat_upper)
            switches += sum(readable)
            repeat_observed += repeat_is_switch
            repeat_high += repeat_upper
        self.assertEqual(len(contributions), 200)
        self.assertEqual((switches, repeat_observed, repeat_high), (43, 4, 6))
        self.assertEqual(sum(valid_only_scores) / 200, Fraction(11, 100))

        for shared, minimum in ((0, 5), (8, -11)):
            for order, target in ((1, minimum), (-1, 43)):
                ranked = sorted(contributions, key=lambda value: order * value)
                representatives = ranked[:-13]
                # Group all 13 unchosen pairs with the first singleton representative.
                groups = [(representatives[0], *ranked[-13:])] + [(x,) for x in representatives[1:]]
                self.assertEqual(len(groups), 187)
                retained = [group[0] for group in groups[:187 - shared]]
                self.assertEqual(sum(retained), target)

    def test_exhaustive_small_cases(self):
        endpoint_types = tuple(product(range(3), range(2)))
        observations = cells = 0
        for size in range(1, 5):
            selections = tuple(representative_selections(size))
            observed = defaultdict(set)
            for endpoints in product(endpoint_types, repeat=size):
                switches = sum(switch for switch, _ in endpoints)
                repeats = sum(repeat for _, repeat in endpoints)
                contrast = tuple(switch - 2 * repeat for switch, repeat in endpoints)
                for prompts, shared, retained in selections:
                    observed[prompts, shared, switches, repeats].add(sum(contrast[i] for i in retained))
                    observations += 1
            for (prompts, shared, switches, repeats), sums in observed.items():
                low, high = retained_half_units(size, switches, repeats, prompts - shared)
                self.assertEqual((min(sums), max(sums)), (low, high))
            cells += len(observed)
        self.assertEqual(observations, 233034)
        self.assertEqual(cells, 669)

    def test_rejects_invalid_geometry(self):
        for args in ((2, 0, 0, 0), (2, 0, 0, 3), (2, 5, 0, 1), (2, 0, 3, 1)):
            with self.subTest(args=args), self.assertRaises(ValueError):
                retained_half_units(*args)
        self.receipt["prompts_shared_with_exp57"] = 187
        with self.assertRaisesRegex(ValueError, "nonempty"):
            replay(self.receipt)

    def test_rejects_dropped_or_concentrated_failures(self):
        for field, value, error in (
            ("native_calls", 996, "all five calls"),
            ("complete_valid_native_pairs", 197, "distinct pairs"),
            ("observed_label_switches", 398, "label comparisons"),
            ("observed_repeat_switches", 199, "repeat comparisons"),
        ):
            with self.subTest(field=field), self.assertRaisesRegex(ValueError, error):
                replay(dict(self.receipt, **{field: value}))


if __name__ == "__main__":
    unittest.main()
