"""Check the aggregate envelope and the separate fixed-score replay for Experiment 60."""
import io
import json
import sys
import unittest
from collections import Counter, defaultdict
from fractions import Fraction
from itertools import combinations, product
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from prompt_bounds import (
    LAYOUTS, RECEIPT, RESULTS, fixed_bounds, layout_bounds, measure, native_blocks,
    published, replay, retained_half_units,
    supplement,
)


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

    def test_archive_replay_and_nested_selections(self):
        native = json.loads(published("summary_exp58.json"))["arms"]["native_think"]
        calls = published("preference_qwen3_14b_native_think.csv")
        report = supplement(self.receipt, io.StringIO(calls), native)
        self.assertEqual(report, json.loads((RESULTS / "bounds_01-01-2027.json").read_text()))
        self.assertEqual(replay(self.receipt),
                         json.loads((RESULTS / "aggregate_bounds_01-01-2027.json").read_text()))
        histogram = report["observed_half_unit_histogram"]
        self.assertEqual(histogram, {"-2": 2, "-1": 2, "0": 165, "1": 25, "2": 6})
        # Independently assign each nonzero pair to the 13 discarded, the
        # eight later excluded or the remaining 179. Zero pairs fill any gaps.
        states = {(0, 0, 0, 0)}
        for key, count in histogram.items():
            x = int(key)
            if x:
                for _ in range(count):
                    states |= ({(d + 1, q, u + x, v) for d, q, u, v in states if d < 13}
                               | {(d, q + 1, u, v + x) for d, q, u, v in states if q < 8})
        joint = {(31 - u, 31 - u - v) for d, q, u, v in states}
        self.assertEqual(len(joint), 504)
        self.assertEqual((min(joint), max(joint)), ((12, 4), (37, 37)))
        for stage, sums in zip(report["posthoc_fixed_scores"].values(), zip(*joint)):
            self.assertEqual((stage["minimum"]["sum_half_units"], stage["maximum"]["sum_half_units"]),
                             (min(sums), max(sums)))
        with self.assertRaisesRegex(ValueError, "accuracy"):
            supplement(self.receipt, io.StringIO(calls), dict(native, acc_4way_hard=1))

    def test_layout_validation_without_identifiers(self):
        header = "resp_order,label_swap,is_repeat,valid,winner_side\n"
        for rows in ("0,0,0,1,1\n", "0,0,0,0,1\n", "0,0,0,1,0\n", "0,1,0,1,1\n"):
            with self.subTest(rows=rows), self.assertRaises(ValueError):
                list(native_blocks(io.StringIO(header + rows)))

    def test_accuracy_constrained_witness(self):
        # Synthetic choices matching the additional accuracy totals. 0 means invalid.
        calls = (
            [(1, 2, 1, 2, 1)] * 16 + [(1, 2, 1, 1, 1)] * 10
            + [(1, 2, 0, 1, 1), (0, 2, 1, 1, 1), (1, 1, 0, 2, 1)]
            + [(2, 2, 2, 2, 2)] * 15 + [(1, 1, 2, 2, 1)] * 9
            + [(1, 1, 1, 1, 1)] * 142 + [(1, 1, 1, 1, 2)] * 4 + [(1, 1, 1, 1, 0)]
        )
        hist, failures, s, r, diag, wins, hard, inv = measure(calls)
        self.assertEqual(failures, self.receipt["truncated_calls_by_layout"])
        self.assertEqual((s, r, diag, wins, hard, inv), (43, 4, 22, 674, 345, 15))
        self.assertEqual(hist, {-2: 6, 0: 167, 1: 11, 2: 16})
        self.assertEqual(fixed_bounds(hist, 187), (5, 43))
        self.assertEqual(fixed_bounds(hist, 179), (-6, 43))
        # For complete nonrepeat blocks 4*hard_vote - wins is bounded by
        # the single-switch indicator. A missing side raises its upper bound to 2.
        for four in product((0, 1, 2), repeat=4):
            if four.count(0) <= 1:
                w, loss = four.count(1), four.count(2)
                delta = 4 * (w > loss) + 2 * (w == loss) - w
                single = (four[0] != four[1]) != (four[2] != four[3])
                self.assertLessEqual(delta, 2 if 0 in four else int(single))

    def test_layout_capacities_force_one_switch_in_each_pair(self):
        receipt = dict(self.receipt, pairs=2, distinct_prompts=1, prompts_shared_with_exp57=0,
                       native_calls=10, valid_native_calls=8, complete_valid_native_pairs=0,
                       observed_label_switches=2, observed_repeat_switches=0)
        receipt["truncated_calls_by_layout"].update(baseline=0, identical_repeat=0)
        stage = replay(receipt)["point_estimate_sensitivity"]["one_pair_per_prompt"]
        self.assertEqual(stage["minimum"], stage["maximum"])
        self.assertEqual(stage["minimum"]["percentage_points"], 50)

    def test_layout_bounds_against_three_pair_call_patterns(self):
        # Collapse only calls with the same failure and observed endpoints.
        types = set()
        for calls in product((0, 1, 2), repeat=5):
            if calls.count(0) <= 1:
                a, b, c, d, rep = calls
                missing = calls.index(0) if 0 in calls else -1
                s = int({a, b} == {1, 2}) + int({c, d} == {1, 2})
                r = int({a, rep} == {1, 2})
                types.add((missing, s, r, s - 2 * (r or missing in (0, 4))))
        cases = defaultdict(set)
        for blocks in product(types, repeat=3):
            failures, labels, repeats, units = zip(*blocks)
            key = tuple(sorted(failures)), sum(labels), sum(repeats)
            for m in (1, 2, 3):
                cases[key, m].update(map(sum, combinations(units, m)))
        for ((missing, switches, repeats), retained), sums in cases.items():
            counts = {name: missing.count(i) for i, name in enumerate(LAYOUTS.values())}
            self.assertEqual(layout_bounds(3, switches, repeats, counts, retained),
                             (min(sums), max(sums)))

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
                marked = set(range(179, 187))
                self.assertEqual(len(marked), 8)
                retained = [group[0] for i, group in enumerate(groups) if not shared or i not in marked]
                self.assertEqual(sum(retained), target)

    def test_fixed_scores_against_all_small_prompt_partitions(self):
        for size in range(1, 5):
            selections = tuple(representative_selections(size))
            for scores in product(range(-2, 3), repeat=size):
                observed = defaultdict(set)
                for prompts, shared, retained in selections:
                    observed[prompts, shared].add(sum(scores[i] for i in retained))
                for (prompts, shared), sums in observed.items():
                    self.assertEqual(fixed_bounds(Counter(scores), prompts - shared),
                                     (min(sums), max(sums)))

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
