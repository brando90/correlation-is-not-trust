"""Synthetic metadata and verdict fixtures, plus a read-only inventory integration check."""

import ast
from contextlib import redirect_stderr, redirect_stdout
from dataclasses import replace
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import estimand
import preflight as pre


def fingerprint(index):
    return sha256(f"synthetic prompt {index}".encode()).hexdigest()


def metadata_row(family, index):
    return pre.Row(family, fingerprint(index), (100, 200, 200), True, (250, 320))


def full_fixture():
    pool, previous, comparator, rows = {}, {}, {}, {}
    for family_index, family in enumerate(pre.FAMILIES):
        for offset in range(105):
            index = family_index * 200 + offset
            pair_id = f"rb_{index}"
            pool[pair_id] = family
            rows[pair_id] = metadata_row(family, index)
            if offset == 104:
                previous[pair_id] = family
    previous["rb_900"] = "preference"
    rows["rb_900"] = metadata_row("preference", 900)
    for offset in range(200):
        pair_id = f"rb_{1000 + offset}"
        comparator[pair_id] = "preference"
        # 13 doubletons and 174 singleton prompt groups = 187 groups of 200 items.
        rows[pair_id] = metadata_row("preference", 1000 + (offset - 187 if offset >= 187 else offset))
    return pool, previous, comparator, rows


def encode(rows):
    lines = [",".join(pre.METADATA_COLUMNS)]
    for pair_id, row in rows.items():
        values = (pair_id, row.family, row.prompt, *row.chars, int(row.distinct_responses), *row.tokens)
        lines.append(",".join(map(str, values)))
    return "\n".join(lines) + "\n"


class InventoryTests(unittest.TestCase):
    def test_frozen_inventory_has_511_unused_ids(self):
        pool, p57, p58 = pre.frozen_inventory()
        report = pre.inventory_report(pool, p57, p58)
        self.assertEqual(report["prior_panel_pair_ids"], {"exp57": 200, "exp58": 200})
        self.assertEqual(report["prior_pair_id_overlap"], 0)
        self.assertEqual(len(pool | p57 | p58), 911)
        self.assertEqual([report["by_family"][family]["unused_ids_before_metadata_checks"]
                          for family in pre.FAMILIES], [114, 397])

    def test_matched_prompt_parser_layout_and_decoding_sources(self):
        def definitions(experiment, n):
            build = ast.parse(pre.source_text(experiment, f"scripts/build_exp{n}_plan.py"))
            run = ast.parse(pre.source_text(experiment, f"scripts/run_exp{n}_vllm.py"))
            names = {"make_bare_prompt", "make_cot_prompt", "pair_ok", "parse_bare_verdict",
                     "parse_cot_verdict", "parse_native_think_verdict", "run_task"}
            found = {node.name: ast.dump(node) for node in build.body + run.body
                     if isinstance(node, ast.FunctionDef) and node.name in names}
            self.assertEqual(set(found), names)
            layouts = next(node.value for node in build.body if isinstance(node, ast.Assign)
                           and any(isinstance(t, ast.Name) and t.id == "LAYOUTS" for t in node.targets))
            self.assertEqual(tuple(ast.literal_eval(layouts)), pre.LAYOUTS)
            regime_cfg = next(node.value for node in ast.walk(run) if isinstance(node, ast.Assign)
                              and any(isinstance(t, ast.Name) and t.id == "regime_cfg" for t in node.targets))
            regimes = ast.literal_eval(regime_cfg)
            self.assertEqual({name: cfg[2] for name, cfg in regimes.items()}, pre.OUTPUT_TOKENS)
            self.assertEqual({name: cfg[1] for name, cfg in regimes.items()},
                             {"bare_nothink": False, "native_think": True})
            return found

        self.assertEqual(definitions(pre.EXP57, 57), definitions(pre.EXP58, 58))

    def test_receipt_only_cli_is_blocked(self):
        output = StringIO()
        with patch.object(sys, "argv", ["preflight.py"]), redirect_stdout(output):
            self.assertEqual(pre.main(), 2)
        self.assertEqual(json.loads(output.getvalue())["status"], "BLOCKED_MISSING_METADATA")


class EligibilityTests(unittest.TestCase):
    def setUp(self):
        self.pool, self.p57, self.p58, self.rows = full_fixture()

    def audit(self):
        return pre.audit_metadata(self.pool, self.p57, self.p58, self.rows)

    def test_balanced_plan_ignores_input_order(self):
        result = self.audit()
        self.rows = dict(reversed(list(self.rows.items())))
        self.assertTrue(result["preflight_pass"])
        self.assertEqual(result, self.audit())
        self.assertEqual(result["planned_calls"], 2000)
        chosen = result["selected_pair_ids"]
        self.assertEqual({family: len(ids) for family, ids in chosen.items()}, dict.fromkeys(pre.FAMILIES, 100))
        ids = set().union(*chosen.values())
        self.assertFalse(ids & (self.p57.keys() | self.p58.keys()))
        self.assertEqual(len({self.rows[pair_id].prompt for pair_id in ids}), 200)

    def test_removes_prompt_overlaps_against_both_prior_panels(self):
        self.rows["rb_0"] = replace(self.rows["rb_0"], prompt=self.rows["rb_900"].prompt)
        self.rows["rb_1"] = replace(self.rows["rb_1"], prompt=self.rows["rb_1000"].prompt)
        result = self.audit()
        code = result["by_family"]["hep-python"]
        self.assertEqual(code["removed_prior_prompt_overlap"], 2)
        self.assertEqual(code["unused_ids_overlapping_exp57_prompts"], 1)
        self.assertEqual(code["unused_ids_overlapping_exp58_prompts"], 1)
        self.assertFalse({"rb_0", "rb_1"}.intersection(result["selected_pair_ids"]["hep-python"]))

    def test_length_and_context_boundaries(self):
        self.rows["rb_0"] = replace(self.rows["rb_0"], chars=(1, 2249, 2250), tokens=(4080, 2048))
        self.rows["rb_1"] = replace(self.rows["rb_1"], chars=(1, 2250, 2250))
        self.rows["rb_2"] = replace(self.rows["rb_2"], tokens=(4081, 2048))
        self.rows["rb_3"] = replace(self.rows["rb_3"], tokens=(4080, 2049))
        self.rows["rb_4"] = replace(self.rows["rb_4"], tokens=(10, 0))
        self.assertTrue(self.rows["rb_0"].length_eligible() and self.rows["rb_0"].context_eligible())
        code = self.audit()["by_family"]["hep-python"]
        self.assertEqual(code["removed_length_or_content"], 1)
        self.assertEqual(code["removed_context_overflow_or_unknown"], 3)

    def test_empty_and_identical_responses_are_ineligible(self):
        self.rows["rb_0"] = replace(self.rows["rb_0"], chars=(0, 200, 200))
        self.rows["rb_1"] = replace(self.rows["rb_1"], distinct_responses=False)
        self.assertEqual(self.audit()["by_family"]["hep-python"]["removed_length_or_content"], 2)

    def test_shortfall_cannot_be_filled_from_other_family(self):
        for index in range(5):
            self.rows[f"rb_{index}"] = replace(self.rows[f"rb_{index}"], distinct_responses=False)
        result = self.audit()
        self.assertEqual(result["selectable_items_by_family"], {"hep-python": 99, "math-prm": 100})
        self.assertFalse(result["preflight_pass"])
        self.assertNotIn("selected_pair_ids", result)

    def test_deduplicates_groups_within_and_between_families(self):
        self.rows["rb_1"] = replace(self.rows["rb_1"], prompt=self.rows["rb_0"].prompt)
        self.rows["rb_200"] = replace(self.rows["rb_200"], prompt=self.rows["rb_0"].prompt)
        result = self.audit()
        code = result["by_family"]["hep-python"]
        self.assertEqual((code["eligible_ids"], code["eligible_prompt_groups"]), (104, 103))
        self.assertEqual(result["eligible_distinct_prompt_groups"], 206)
        selected = set().union(*result["selected_pair_ids"].values())
        self.assertLessEqual(len(selected & {"rb_0", "rb_1", "rb_200"}), 1)

    def test_family_exclusive_groups_reserve_shared_groups(self):
        candidates = {"hep-python": {"shared": ["rb_0"], "code-only": ["rb_1"]},
                      "math-prm": {"shared": ["rb_2"]}}
        self.assertEqual(pre.select_panel(candidates, 1), {"hep-python": ["rb_1"], "math-prm": ["rb_2"]})

    def test_missing_prior_metadata_closes_gate(self):
        del self.rows["rb_1000"]
        with self.assertRaisesRegex(ValueError, "1 missing"):
            self.audit()

    def test_unexpected_id_and_subset_mismatch_rejected(self):
        self.rows["rb_999"] = metadata_row("math-prm", 999)
        with self.assertRaisesRegex(ValueError, "1 unexpected"):
            self.audit()
        del self.rows["rb_999"]
        self.rows["rb_0"] = replace(self.rows["rb_0"], family="math-prm")
        with self.assertRaisesRegex(ValueError, "metadata subset"):
            self.audit()

    def test_metadata_parser_rejects_duplicates_malformed_values_and_extra_fields(self):
        content = encode({"rb_0": self.rows["rb_0"]})
        self.assertEqual(pre.read_metadata(content), {"rb_0": self.rows["rb_0"]})
        for bad in (content + content.splitlines()[1] + "\n", content.replace(",100,", ",-1,"),
                    content.replace("pair_id,", "other_field,pair_id,")):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                pre.read_metadata(bad)

    def test_design_power_gate_with_187_groups(self):
        power = self.audit()["power"]
        self.assertEqual(power["preference_prompt_clusters"], 187)
        self.assertAlmostEqual(power["preference_effective_n"], 200**2 / 226)
        self.assertAlmostEqual(power["approximate_power"]["design"], 0.8310183474, places=5)
        self.assertLess(power["approximate_power"]["smaller_gap"], pre.MIN_POWER)
        self.assertLess(power["approximate_power"]["higher_variance"], pre.MIN_POWER)
        self.assertTrue(power["pass"])

    def test_large_duplicate_cluster_can_fail_power_despite_full_cohort(self):
        for offset in range(187, 200):
            pair_id = f"rb_{1000 + offset}"
            self.rows[pair_id] = replace(self.rows[pair_id], prompt=self.rows["rb_1000"].prompt)
        result = self.audit()
        self.assertEqual(result["power"]["preference_prompt_clusters"], 187)
        self.assertEqual(result["power"]["preference_effective_n"], 200**2 / 382)
        self.assertTrue(result["cohort_pass"])
        self.assertFalse(result["preflight_pass"])
        self.assertNotIn("selected_pair_ids", result)

    def test_metadata_cli_passes_synthetic_export_and_emits_its_digest(self):
        contents = encode(self.rows)
        with TemporaryDirectory(dir=Path(__file__).resolve().parent) as tmp, redirect_stdout(StringIO()) as output:
            path = Path(tmp) / "metadata.csv"
            path.write_text(contents, encoding="utf-8")
            with patch.object(sys, "argv", ["preflight.py", "--metadata", str(path)]), \
                    patch.object(pre, "frozen_inventory", return_value=(self.pool, self.p57, self.p58)):
                self.assertEqual(pre.main(), 0)
        result = json.loads(output.getvalue())
        self.assertEqual(result["status"], "PREFLIGHT_PASS")
        self.assertEqual(result["metadata_sha256"], sha256(contents.encode()).hexdigest())

    def test_missing_metadata_file_errors(self):
        with TemporaryDirectory(dir=Path(__file__).resolve().parent) as tmp, redirect_stderr(StringIO()) as errors:
            with patch.object(sys, "argv", ["preflight.py", "--metadata", f"{tmp}/missing.csv"]):
                self.assertEqual(pre.main(), 1)
        self.assertIn("preflight input error", errors.getvalue())


class EstimandTests(unittest.TestCase):
    def test_two_swaps_minus_one_repeat_on_same_pair(self):
        calls = {"p": dict(zip(pre.LAYOUTS, [1, 2, 1, 1, 1]))}
        bounds, accounting = estimand.arm_excess(["p"], calls)
        self.assertEqual(bounds, {"p": (0.5, 0.5)})
        self.assertEqual(accounting["scheduled_calls"], 5)
        calls["p"][pre.LAYOUTS[-1]] = 2
        self.assertEqual(estimand.arm_excess(["p"], calls)[0], {"p": (-0.5, -0.5)})

    def test_failed_and_missing_calls_keep_full_denominator(self):
        calls = {"p": dict(zip(pre.LAYOUTS, [estimand.TRUNCATED, 1, 1, 2, 1]))}
        bounds, accounting = estimand.arm_excess(["p", "absent"], calls)
        self.assertEqual(bounds, {"p": (-0.5, 1.0), "absent": (-1.0, 1.0)})
        self.assertEqual(accounting, {"scheduled_calls": 10, "missing_calls": 5, "invalid_calls": 1,
                                     "truncated_calls": 1, "valid_calls": 4, "scheduled_pairs": 2,
                                     "complete_layout_pairs": 1, "failure_rate": 0.6})

    def test_rejects_unknown_pair_layout_and_invalid_winner(self):
        for calls in ({"q": {}}, {"p": {(1, 1, 1): 1}}, {"p": {pre.LAYOUTS[0]: 0}}):
            with self.subTest(calls=calls), self.assertRaises(ValueError):
                estimand.arm_excess(["p"], calls)

    def test_same_item_native_minus_bare_uses_endpoint_subtraction(self):
        self.assertEqual(estimand.paired_regime_excess({"p": (0.0, 0.5)}, {"p": (-0.5, 1.0)}),
                         {"p": (-1.0, 1.0)})
        with self.assertRaises(ValueError):
            estimand.paired_regime_excess({"p": (0.0, 0.5)}, {})

    def test_cross_arm_cluster_bootstrap_preserves_pair_weights_and_family_mix(self):
        args = ({"p1": (0.25, 0.5), "p2": (0.25, 0.5), "p3": (1.0, 1.0)},
                {"m": (0.0, 0.0), "c": (0.0, 0.5)},
                {"p1": "shared", "p2": "shared", "p3": "other"}, {"m": "math-prm", "c": "hep-python"})
        result = estimand.cross_arm(*args)
        self.assertEqual(result["identification_bounds"], (0.25, 2 / 3))
        self.assertEqual(result["nominal_interval"], (0.0, 1.0))
        self.assertEqual(result["bonferroni_interval"], (0.0, 1.0))
        self.assertEqual(result, estimand.cross_arm(*args))

    def test_native_failure_and_strict_positive_lower_limit(self):
        good = {"failure_rate": 0.2}
        failed = {"failure_rate": 0.201}
        self.assertEqual(estimand.h59_verdict((0.01, 0.12), good, good), "SUPPORTED")
        self.assertEqual(estimand.h59_verdict((0.0, 0.12), good, good), "INCONCLUSIVE")
        self.assertEqual(estimand.h59_verdict((-0.12, 0.0), good, good), "NONPOSITIVE")
        self.assertEqual(estimand.h59_verdict((0.01, 0.12), good, failed), "NOT_ESTABLISHED_FAILURE_RATE")


if __name__ == "__main__":
    unittest.main()
