"""Tests for Experiment 12 (2026-12-01). Run:

python3 -m unittest discover -s experiments/12_ati_vs_naive_baselines_and_loro_paired_audit_start_01Dec2026/tests -v

Artifact tests read results/ written by scripts/analysis.py; unit tests exercise its statistics and verdict helpers.
"""
from __future__ import annotations

import csv
import importlib.util
import json
import math
import re
import unittest
from pathlib import Path

import numpy as np

EXP_DIR = Path(__file__).resolve().parents[1]
REPO_ROOT = EXP_DIR.parents[1]
RES = EXP_DIR / "results"


def _load_analysis():
    spec = importlib.util.spec_from_file_location("exp12_analysis", EXP_DIR / "scripts/analysis.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


A = _load_analysis()


def _read_csv(name: str) -> tuple[list[str], list[dict[str, str]]]:
    with (RES / name).open(newline="", encoding="utf-8") as f:
        r = csv.DictReader(f)
        return list(r.fieldnames or []), list(r)


def _summary() -> dict:
    return json.loads((RES / "summary.json").read_text(encoding="utf-8"))


class TestGate0Pins(unittest.TestCase):
    def test_observed_pins_written(self):
        obs = json.loads((RES / "input_pins_observed.json").read_text())
        self.assertEqual(len(obs["observed_pins"]), 5)
        for p in obs["observed_pins"]:
            self.assertTrue(p["exists"], p["role"])
            self.assertRegex(p["observed"], r"^[0-9a-f]{64}$")
        self.assertRegex(obs["e42_harvest_manifest"]["observed"], r"^[0-9a-f]{64}$")
        self.assertEqual(obs["e42_harvest_manifest"]["n_files"], 60)
        self.assertEqual(obs["gate0_status"], "PASS")

    def test_expected_pins_all_match(self):
        pins = json.loads((RES / "input_pins_all.json").read_text())
        self.assertEqual(pins["status"], "PASS")
        self.assertEqual(pins["n_single_file_pins"], 28)
        self.assertEqual(pins["n_expected_single_file_pins"], 23)
        self.assertEqual(pins["n_expected_single_file_pins_matched"], 23)
        e39 = next(m for m in pins["harvest_manifests"] if m["name"] == "E39")
        self.assertTrue(e39["match"])
        self.assertEqual(e39["observed"], "58630c14da231a176779dab07441139f070d011e9ebe05a0706b74d1d7cbb1c6")

    def test_repo_pins_recomputed_now(self):
        for role, path, expected in A.PIN_EXPECTED:
            if str(path).startswith(str(REPO_ROOT)):
                self.assertEqual(A.sha256_file(path), expected, role)

    @unittest.skipUnless(A.HARVEST_DIRS["E39"].is_dir(), "E39 harvest not on host")
    def test_harvest_manifest_matches_shell_recipe(self):
        sha, n = A.harvest_manifest_sha(A.HARVEST_DIRS["E39"])
        self.assertEqual(n, 60)
        self.assertEqual(sha, A.HARVEST_EXPECTED["E39"])


class TestAlignmentGateAndLabels(unittest.TestCase):
    def test_gate_recorded_and_labels_consistent(self):
        g = json.loads((RES / "alignment_gate.json").read_text())
        s = _summary()
        self.assertIn(g["status"], ("PASS", "FAILED"))
        self.assertEqual(g["tolerance"], 1e-9)
        for h in ("H12-ati-vs-naive", "H12-ati-vs-corr", "H12-loro-paired"):
            v = s["verdicts"][h]
            self.assertIn(v["verdict"], ("supported", "falsified", "mixed"))
            if g["status"] == "PASS":
                self.assertEqual(v["status"], "confirmatory")
            else:
                self.assertNotEqual(v["status"], "confirmatory")
                self.assertIn("PROVISIONAL", v["verdict_display"])

    def test_optimizer_free_quantities_exact(self):
        g = json.loads((RES / "alignment_gate.json").read_text())
        if g["raw_set_present"]:
            self.assertTrue(g["exp07"]["optimizer_free_fields"]["pass"])
            self.assertLessEqual(g["exp07"]["optimizer_free_fields"]["max_abs_diff"], 1e-9)
        for st in ("exp10", "exp11"):
            self.assertTrue(g[st]["optimizer_free_fields"]["pass"])
            self.assertLessEqual(g[st]["check_exp07_alignment_and_baselines"]["max_diff"], 1e-9)

    def test_failed_gate_is_explained(self):
        g = json.loads((RES / "alignment_gate.json").read_text())
        if g["status"] == "FAILED" and g["raw_set_present"]:
            self.assertTrue(g["exp07"]["analyze_part_a_and_b"]["raised"] or not g["exp07"]["optimizer_dependent_fields"]["pass"])
            self.assertGreater(g["exp07"]["optimizer_dependent_fields"]["n_over_tol"], 0)

    def test_sensitivity_verdicts_identical(self):
        s = _summary()
        sens = s["sensitivity_host_recompute"]
        if sens:
            self.assertTrue(sens["verdicts_identical"])
            self.assertEqual(sens["H12-ati-vs-naive"], s["verdicts"]["H12-ati-vs-naive"]["verdict"])
            self.assertEqual(sens["H12-ati-vs-corr"], s["verdicts"]["H12-ati-vs-corr"]["verdict"])


class TestSummaryInvariants(unittest.TestCase):
    def test_cost_seed_sizes(self):
        s = _summary()
        self.assertEqual(s["cost_usd"], 0.0)
        self.assertEqual(s["new_model_calls"], 0)
        self.assertEqual(s["seed"], 20261201)
        self.assertEqual(s["exp07_seed_inside_alignment"], 20261124)
        self.assertEqual(s["boot_draws"], 2000)
        self.assertEqual(s["meta_prediction"]["split_sizes"],
                         {"train_val": 38, "q_tv": 18, "test": 18, "test_unseen_weights": 16, "lomfo": 56, "prospective": 4})

    def test_fixed_ati_not_refit(self):
        s = _summary()
        self.assertLessEqual(s["fixed_ati_cal_rps_check"]["exp07_max_abs_diff_vs_committed_ati_cal_rps_tv"], 1e-12)
        self.assertLessEqual(s["fixed_ati_cal_rps_check"]["prospective_max_abs_diff_vs_committed_pred_rps"], 1e-12)
        self.assertTrue(s["meta_prediction"]["fits_train_val"]["rps"]["ATI_cal"]["fixed_exp07"])
        rc = s["meta_prediction"]["ati_cal_rps_refit_check"]
        self.assertLessEqual(rc["max_abs_weight_diff"], 1e-9)
        self.assertEqual(rc["lambda_refit"], rc["lambda_committed"])

    def test_prospective_mae_matches_committed_errors(self):
        errs = []
        for e in (A.EXP10_DIR, A.EXP11_DIR):
            sj = json.loads((e / "results/summary.json").read_text())
            errs += [a["ati_primary"]["abs_err_rps"] for a in sj["arms"].values()]
        s = _summary()
        mae = next(r["MAE"] for r in s["meta_prediction"]["mae_rows"] if r["split"] == "prospective_exps10_11_ge" and r["predictor"] == "ATI_cal_rps")
        self.assertEqual(len(errs), 4)
        self.assertAlmostEqual(mae, float(np.mean(errs)), places=12)

    def test_lomfo_infold_refit_matches_exp07_reference(self):
        for f in _summary()["meta_prediction"]["lomfo_folds"]:
            self.assertEqual(f["lambda_rps_refit"], f["lambda_rps_exp07_reference"])
            self.assertAlmostEqual(f["spearman_ATI_cal_rps_refit"], f["spearman_ATI_cal_rps_exp07_reference"], places=9)
            self.assertEqual(f["n_train"] + f["n_heldout"], 56)


class TestKnownPointValues(unittest.TestCase):
    def test_ati9_known_values(self):
        rows = {r["model"]: r for r in _summary()["ati9"]["rows"] if r["v_weak_def"] == "ge"}
        known9 = {"gpt-6-astra": 0.3684, "claude-opus-5-5": 0.7556, "Qwen/Qwen3.6-27B": 0.6000, "Qwen/Qwen3-Coder-30B-A3B-Instruct": 0.2368}
        known6 = {"gpt-6-astra": 0.3684, "claude-opus-5-5": 0.8000, "Qwen/Qwen3.6-27B": 0.6216, "Qwen/Qwen3-Coder-30B-A3B-Instruct": 0.2368}
        for m in known9:
            self.assertAlmostEqual(rows[m]["ATI_9_min"], known9[m], delta=5e-5)
            self.assertAlmostEqual(rows[m]["ATI_min_6"], known6[m], delta=5e-5)
            self.assertLessEqual(rows[m]["ATI_9_min_ci_lo"], rows[m]["ATI_9_min"] + 1e-12)
            self.assertGreaterEqual(rows[m]["ATI_9_min_ci_hi"], rows[m]["ATI_9_min"] - 1e-12)
            self.assertTrue(rows[m]["above_controls_point"])
            self.assertEqual(rows[m]["finite_draws"], 2000)
        self.assertEqual(_summary()["ati9"]["point_check_max_abs_diff_vs_committed"], 0.0)

    def test_ati9_is_descriptive(self):
        v = _summary()["verdicts"]["H12-ati9-coverage"]
        self.assertEqual(v["verdict"], "descriptive (no verdict)")
        self.assertIn("replication of known point values", v["label"])

    def test_loro_checks(self):
        lp = _summary()["loro_paired"]
        self.assertLessEqual(lp["checks"]["loro_mean_rps_45_vs_committed"], 1e-12)
        self.assertLessEqual(lp["checks"]["loro_mean_ce_45_vs_committed"], 1e-12)
        self.assertLessEqual(lp["checks"]["matched_subset_max_abs_diff"], 1e-12)
        e07 = [r for r in lp["rows"] if r["source"] == "exp07"]
        self.assertEqual(len(e07), 24)
        for r in lp["rows"]:
            if r.get("n_items"):
                self.assertEqual(r["n_tasks"], 15 if r["n_items"] >= 42 else r["n_tasks"])
                self.assertLessEqual(r["d_rps_ci_lo"], r["d_rps"])
                self.assertGreaterEqual(r["d_rps_ci_hi"], r["d_rps"])


class TestVerdictLogic(unittest.TestCase):
    def _meta(self, a_t, cm_t, cq_t, rho_t, icc_t, a_p, cm_p, cq_p, rho_p, icc_p, test_ci_hi, pro_beats_mean, pro_beats_med):
        mae = []
        for split, vals in (("exp07_test", (a_t, cm_t, cq_t, rho_t, icc_t)), ("prospective_exps10_11_ge", (a_p, cm_p, cq_p, rho_p, icc_p))):
            for p, v in zip(("ATI_cal", "CONST_mean", "CONST_median_q", "RHO_ols", "ICC_ols"), vals):
                mae.append({"split": split, "metric": "RPS", "predictor": f"{p}_rps", "MAE": v})
        pairs = [
            {"split": "exp07_test", "metric": "RPS", "B": "CONST_mean_rps", "beats_ci_rule": test_ci_hi < 0, "beats_prospective_rule": None},
            {"split": "prospective_exps10_11_ge", "metric": "RPS", "B": "CONST_mean_rps", "beats_ci_rule": False, "beats_prospective_rule": pro_beats_mean},
            {"split": "prospective_exps10_11_ge", "metric": "RPS", "B": "CONST_median_q_rps", "beats_ci_rule": False, "beats_prospective_rule": pro_beats_med},
        ]
        return {"mae_rows": mae, "paired_rows": pairs}

    def test_naive_supported(self):
        v = A.verdicts_meta(self._meta(0.007, 0.02, 0.019, 0.009, 0.004, 0.010, 0.02, 0.015, 0.008, 0.002, -0.005, True, True))
        self.assertEqual(v["H12-ati-vs-naive"]["verdict"], "supported")

    def test_naive_falsified_on_prospective(self):
        v = A.verdicts_meta(self._meta(0.007, 0.02, 0.019, 0.009, 0.004, 0.0200, 0.0197, 0.0147, 0.0074, 0.0022, -0.005, False, False))
        self.assertEqual(v["H12-ati-vs-naive"]["verdict"], "falsified")

    def test_naive_mixed(self):
        v = A.verdicts_meta(self._meta(0.007, 0.02, 0.019, 0.009, 0.004, 0.030, 0.04, 0.035, 0.008, 0.002, -0.005, True, True))
        self.assertEqual(v["H12-ati-vs-naive"]["verdict"], "mixed")  # beats both but MAE > 0.025

    def test_corr_rules(self):
        base = (0.007, 0.02, 0.019)
        self.assertEqual(A.verdicts_meta(self._meta(*base, 0.009, 0.004, 0.010, 0.02, 0.015, 0.005, 0.002, -1, True, True))["H12-ati-vs-corr"]["verdict"], "supported")
        self.assertEqual(A.verdicts_meta(self._meta(*base, 0.009, 0.004, 0.0200, 0.02, 0.015, 0.0074, 0.002, -1, True, True))["H12-ati-vs-corr"]["verdict"], "mixed")
        self.assertEqual(A.verdicts_meta(self._meta(*base, 0.009, 0.004, 0.030, 0.04, 0.015, 0.005, 0.002, -1, True, True))["H12-ati-vs-corr"]["verdict"], "falsified")

    def test_loro_rules(self):
        mk = lambda src, st, win, name: {"source": src, "status": st, "strict_win_rps": win, "model": name, "unit": name, "d_rps": -0.01}  # noqa: E731
        self.assertEqual(A.verdict_loro([mk("exp10", "complete", True, "a"), mk("exp07", "complete", False, "b")])["verdict"], "supported")
        self.assertEqual(A.verdict_loro([mk("exp10", "complete", False, "a"), mk("exp07", "complete", True, "b")])["verdict"], "mixed")
        self.assertEqual(A.verdict_loro([mk("exp10", "complete", False, "a"), mk("exp07", "complete", False, "b")])["verdict"], "falsified")
        # Excluded partial arms never count toward the verdict.
        self.assertEqual(A.verdict_loro([mk("exp10", "excluded_partial", True, "g")])["verdict"], "falsified")

    def test_committed_verdicts_follow_rules(self):
        s = _summary()
        lp = s["verdicts"]["H12-loro-paired"]
        rows = s["loro_paired"]["rows"]
        self.assertEqual(lp["verdict"], A.verdict_loro(rows)["verdict"])


class TestStatsHelpers(unittest.TestCase):
    def test_signflip_exact_small_n(self):
        out = A.signflip_p([1.0, 1.0, 1.0, 1.0])
        self.assertEqual(out["method"], "exact_2^4")
        self.assertAlmostEqual(out["p_val"], 2 / 16)

    def test_fresh_rng_per_statistic(self):
        v = np.linspace(0, 1, 18)
        self.assertEqual(A.boot_mean_ci(v), A.boot_mean_ci(v))
        self.assertEqual(A.signflip_p(v - 0.4), A.signflip_p(v - 0.4))

    def test_joint_bootstrap_synthetic(self):
        pairs = {a: [("t1", 0.0), ("t2", 1.0)] for a in A.ATI9_AXIOMS}
        out = A.ati_joint_bootstrap(pairs, A.ATI9_AXIOMS, "min")
        self.assertAlmostEqual(out["value"], 0.5)
        self.assertEqual(out["n_tasks_union"], 2)
        self.assertEqual(out["finite_draws"], 2000)

    def test_ols(self):
        a, b, n = A.ols_fit([0.0, 1.0, 2.0, 3.0], [1.0, 3.0, 5.0, 7.0])
        self.assertAlmostEqual(a, 1.0)
        self.assertAlmostEqual(b, 2.0)
        self.assertEqual(n, 4)


class TestTablesAndDenominators(unittest.TestCase):
    def test_metric_columns_before_correlations(self):
        cols, _ = _read_csv("meta_prediction_mae.csv")
        self.assertLess(cols.index("MAE"), cols.index("Spearman_pred_vs_actual"))
        self.assertLess(cols.index("Spearman_pred_vs_actual"), cols.index("Pearson_pred_vs_actual"))
        self.assertLess(cols.index("Pearson_pred_vs_actual"), cols.index("ICC_A1_pred_vs_actual"))
        cols, _ = _read_csv("loro_paired.csv")
        order = [cols.index(c) for c in ("judge_rps", "judge_ce", "judge_tvd", "spearman", "pearson", "icc")]
        self.assertEqual(order, sorted(order))
        cols, _ = _read_csv("prospective_judges.csv")
        order = [cols.index(c) for c in ("rps", "ce", "tvd", "spearman", "pearson", "icc")]
        self.assertEqual(order, sorted(order))

    def test_metric_order_rps_ce_tvd_in_rows(self):
        _, rows = _read_csv("meta_prediction_mae.csv")
        seen = []
        for r in rows:
            if r["split"] == "exp07_test" and r["metric"] not in seen:
                seen.append(r["metric"])
        self.assertEqual(seen, ["RPS", "CE", "TVD"])

    def test_full_denominators(self):
        _, rows = _read_csv("completeness_audit.csv")
        by = {r["unit"]: r for r in rows}
        self.assertEqual(by["grok47_cli"]["judgments"], "135/603")
        self.assertEqual(by["phi4_14b"]["judgments"], "20/603")
        self.assertEqual(by["opus55_claude"]["judgments"], "585/603")
        self.assertEqual(by["astra_codex"]["judgments"], "603/603")
        self.assertEqual(by["qwen36_27b"]["judgments"], "603/603")
        self.assertEqual(by["qwen3_coder_30b"]["judgments"], "603/603")
        self.assertEqual(by["qwen36|LEX"]["heldout_items"], "44/45")
        d0 = [r for r in rows if r["heldout_items"] == "42/45" and r["kind"] == "llm"]
        self.assertEqual(len(d0), 9)  # the 9 real D0 configurations on 42/45
        self.assertTrue(all(r["unit"].endswith("|D0") for r in d0))
        self.assertEqual(len(rows), 60 + 6)
        _, lrows = _read_csv("loro_paired.csv")
        self.assertIn("phi4_14b", {r["unit"] for r in lrows})
        self.assertIn("grok47_cli", {r["unit"] for r in lrows})

    def test_no_raw_lean_or_rating_rows(self):
        pat = re.compile(r"(theorem\s+\w+|:=\s*by\b|import\s+Mathlib|all5_ratings|expert3_ratings|\"p1\"|ratings_sorted)")
        for p in RES.iterdir():
            if p.suffix in (".json", ".csv", ".md"):
                self.assertIsNone(pat.search(p.read_text(encoding="utf-8")), p.name)


class TestFigures(unittest.TestCase):
    def test_figures_exist(self):
        for name in ("fig1_meta_prediction_mae.png", "fig2_prospective_pred_vs_actual.png", "fig3_loro_paired_forest.png", "fig4_ati9_vs_ati6.png"):
            data = (RES / name).read_bytes()
            self.assertTrue(data.startswith(b"\x89PNG"), name)

    def test_every_subplot_has_grid(self):
        import matplotlib.pyplot as plt

        captured = []
        orig = plt.subplots

        def spy(*a, **k):
            fig, axes = orig(*a, **k)
            captured.append(np.atleast_1d(axes).ravel().tolist())
            return fig, axes

        A.plt.subplots = spy
        orig_close = A.plt.close
        A.plt.close = lambda fig=None: None
        try:
            s = _summary()
            meta = s["meta_prediction"]
            _, per_unit = _read_csv("meta_prediction_per_unit.csv")
            for u in per_unit:
                for k in list(u):
                    if k.startswith(("actual_", "pred_")):
                        u[k] = float(u[k])
            meta["per_unit_predictions"] = per_unit
            import tempfile

            with tempfile.TemporaryDirectory() as td:
                A.fig_mae(Path(td) / "a.png", meta)
                A.fig_prospective(Path(td) / "b.png", meta, [])
                A.fig_loro(Path(td) / "c.png", s["loro_paired"]["rows"])
                A.fig_ati9(Path(td) / "d.png", s["ati9"]["rows"])
            for axes in captured:
                for ax in axes:
                    gl = ax.xaxis.get_gridlines() + ax.yaxis.get_gridlines()
                    self.assertTrue(any(line.get_visible() for line in gl))
        finally:
            A.plt.subplots = orig
            A.plt.close = orig_close
            orig_close("all")


if __name__ == "__main__":
    unittest.main()
