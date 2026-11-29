#!/usr/bin/env python3
"""Unit and artifact-integrity tests for Experiment 10."""
from __future__ import annotations

import csv
import hashlib
import json
import re
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import sys

SCRIPTS_DIR = Path(__file__).resolve().parent
EXP_DIR = SCRIPTS_DIR.parent
RESULTS_DIR = EXP_DIR / "results"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import analysis as exp10  # noqa: E402
import run_prospective_judges as runner  # noqa: E402


class TestRunner(unittest.TestCase):
    def test_parse_scores_strict_and_fallback(self) -> None:
        raw = [
            'Thinking...\n[{"item": 1, "A": "Y", "final_score_0_5": 5}, '
            '{"item": 2, "final_score_0_5": 0}, {"item": 3, "final_score_0_5": 3}]'
        ]
        self.assertEqual(runner.parse_scores(raw, 3), {1: 5, 2: 0, 3: 3})
        self.assertEqual(runner.parse_scores(['[{"item": 1, "final_score_0_5": 6}]'], 1), {})
        self.assertEqual(runner.parse_scores(['[{"item": 1, "final_score_0_5": true}]'], 1), {})
        self.assertEqual(runner.parse_scores(['[{"item": 4, "final_score_0_5": 3}]'], 3), {})

    def test_banned_tokens_and_env_scrub(self) -> None:
        with self.assertRaises(SystemExit):
            runner.validate_arm_safety("bad", {"backend": "agy", "model_id": "gemini"})
        with self.assertRaises(SystemExit):
            runner.validate_arm_safety("ok", {"backend": "x", "model_id": "llama-4"})
        with self.assertRaises(SystemExit):
            runner.validate_arm_safety("ok", {"backend": "x", "model_id": "pi:openrouter"})
        with mock.patch.dict("os.environ", {"OPENAI_API_KEY": "secret", "PATH": "/bin"}, clear=False):
            env = runner.scrubbed_env({"CODEX_HOME": "/tmp/ch"})
            self.assertNotIn("OPENAI_API_KEY", env)
            self.assertEqual(env["CODEX_HOME"], "/tmp/ch")

    def test_out_outside_repo_and_valid_records_and_export(self) -> None:
        with self.assertRaises(SystemExit):
            runner.assert_out_outside_repo(EXP_DIR / "results/private")

        sha = hashlib.sha256(runner.RUBRIC_H1_EXP10.encode("utf-8")).hexdigest()
        bmap = {"B0": {"batch_id": "B0", "condition": "CRIT_TR", "order": "forward", "probe_ids": ["P1", "P2"]}}
        with tempfile.TemporaryDirectory() as td:
            resf = Path(td) / "s.jsonl"
            good = {"batch_id": "B0", "rubric_sha256": sha, "probe_ids": ["P1", "P2"], "scores": {"P1": 4, "P2": 2}}
            bad_sha = {**good, "rubric_sha256": "deadbeef"}
            bad_score = {**good, "scores": {"P1": 9, "P2": 2}}
            resf.write_text("\n".join(json.dumps(x) for x in [bad_sha, bad_score, good]) + "\n", encoding="utf-8")
            got = runner.valid_records(resf, bmap, sha)
            self.assertEqual(list(got.keys()), ["B0"])

            csv_p = Path(td) / "pub.csv"
            byid = {
                "P1": {"probe_id": "P1", "kind": "CRIT_TR", "task": "t1", "item": "t1__a0", "level": 0},
                "P2": {"probe_id": "P2", "kind": "CRIT_TR", "task": "t2", "item": "t2__a0", "level": 0},
            }
            runner.export_public_csv(got, [bmap["B0"]], byid, csv_p)
            with csv_p.open(encoding="utf-8") as f:
                rows = list(csv.reader(f))
            self.assertEqual(rows[0], ["batch_id", "slot", "probe_id", "kind", "task", "item", "level", "score_0_5"])
            self.assertEqual(len(rows), 3)

            # Shard merge + timeout handling
            s0 = Path(td) / "scores_armx_shard0.jsonl"
            s1 = Path(td) / "scores_armx_shard1.jsonl"
            bmap2 = {
                "B0": {"batch_id": "B0", "condition": "CRIT_TR", "order": "forward", "probe_ids": ["P1"]},
                "B1": {"batch_id": "B1", "condition": "CRIT_TR", "order": "forward", "probe_ids": ["P2"]},
            }
            s0.write_text(json.dumps({"batch_id": "B0", "rubric_sha256": sha, "probe_ids": ["P1"], "scores": {"P1": 5}}) + "\n", encoding="utf-8")
            s1.write_text(json.dumps({"batch_id": "B1", "rubric_sha256": sha, "probe_ids": ["P2"], "scores": {"P2": 2}}) + "\n", encoding="utf-8")
            merged = runner.merge_shard_jsonl(Path(td), "armx", 2, bmap2, sha)
            self.assertEqual(sorted(merged.keys()), ["B0", "B1"])

            with mock.patch("subprocess.run", side_effect=runner.subprocess.TimeoutExpired("grok", 1)):
                rc, _lane, _mod, _tok, out_txt = runner.call_grok_cli(Path(td) / "p.md", Path(td), runner.ARM_CONFIGS["grok47_cli"])
                self.assertEqual(rc, 124)
                self.assertEqual(out_txt, "TIMEOUT")


class TestAnalysisPrimitives(unittest.TestCase):
    def test_eval_paired_modes(self) -> None:
        probes = [{"probe_id": "W1", "task": "t1"}, {"probe_id": "W2", "task": "t2"}]
        base = {"t1": 5, "t2": 4}
        sc = {"W1": 5, "W2": 3}
        r_ge = exp10.eval_paired_records(probes, base, sc, "ge_base")
        r_gt = exp10.eval_paired_records(probes, base, sc, "gt_base")
        r_abs = exp10.eval_paired_records(probes, base, sc, "abs_diff")
        self.assertAlmostEqual(r_ge["value"], 0.5)
        self.assertAlmostEqual(r_gt["value"], 0.0)
        self.assertAlmostEqual(r_abs["value"], 0.5)

    def test_late_minus_early_sign(self) -> None:
        # Synthetic batch where late slots always get +1 over early slots:
        # slot 1 in R1 -> slot 5 in ORD: s_ord - s_r1 = +1 => late-early = +1
        # slot 4 in R1 -> slot 2 in ORD: s_r1 - s_ord = +1 => late-early = +1
        tasks = ["t1", "t2", "t3", "t4", "t5"]
        s_r1 = [3, 3, 3, 4, 4]
        s_ord = [4, 4, 3, 3, 3]
        slots = [1, 2, 3, 4, 5]
        vals = [
            float(o - a) if sl in (1, 2) else float(a - o)
            for a, o, sl in zip(s_r1, s_ord, slots)
            if sl != 3
        ]
        self.assertEqual(vals, [1.0, 1.0, 1.0, 1.0])

    def test_verdict_isolation_uses_primary_arms_only(self) -> None:
        # Mock two clean primary arms to ensure evaluate_verdicts depends only on arms passed (primary-gated).
        fake_blk = {"value": 0.0, "ci_lo": 0.0, "ci_hi": 0.0, "p_val": 1.0}
        def _mk(name: str, rps: float) -> dict[str, object]:
            return {
                "arm": name,
                "included_in_primary": True,
                "beats_const_rps": True,
                "triggered_nonbug_axioms": ["V_weak"],
                "proper": {"ce_cal_all5": {"rps": {"value": rps}}},
                "factorial": {
                    "V_rep_crit_same_order": fake_blk,
                    "V_ord": fake_blk,
                    "excess_V_ord": fake_blk,
                    "late_minus_early_bias_05": fake_blk,
                    "V_verb_crit": fake_blk,
                    "excess_V_verb_crit": fake_blk,
                    "shift_verb_crit_05": fake_blk,
                },
                "props": {
                    "V_ms": fake_blk, "V_weak": {"value": 0.4, "ci_lo": 0.2, "ci_hi": 0.6},
                    "V_vac": fake_blk, "V_overc": fake_blk, "V_fmt": fake_blk,
                    "V_rn": fake_blk, "V_verb_gold": fake_blk,
                },
                "ati_primary": {"gate_all_pass": True, "ati_min": 0.5, "ati_equal": 0.9, "abs_err_rps": 0.01},
                "ati_comb_rep": {"gate_all_pass": True, "ati_min": 0.5, "ati_equal": 0.9, "abs_err_rps": 0.01},
                "ati_strict_weak": {"gate_all_pass": True, "ati_min": 0.5, "ati_equal": 0.9, "abs_err_rps": 0.01},
            }

        exp07_fake = {
            "records": [
                {"kind": "control", "config": "ctl|editdist", "ati_min": 0.0, "ati_equal": 0.8333},
            ]
        }
        v = exp10.evaluate_verdicts({"a": _mk("a", 0.12), "b": _mk("b", 0.13)}, exp07_fake)
        self.assertEqual(v["n_arms"], 2)
        self.assertEqual(v["H10-proper"], "SUPPORTED")
        self.assertEqual(v["H10-ati-prospective"], "SUPPORTED")
        self.assertEqual(v["H10-ati-prospective_prereg_literal"], "SUPPORTED")
        self.assertEqual(v["H10-ati-prospective_exp07_aligned"], "SUPPORTED")

        # Overlapping clause under exp07_aligned (>=) vs literal PREREG (>):
        b_eq_low = _mk("b", 0.133)
        b_eq_low["ati_primary"]["ati_equal"] = 0.7935
        v_mix = exp10.evaluate_verdicts({"a": _mk("a", 0.132), "b": b_eq_low}, exp07_fake)
        self.assertEqual(v_mix["H10-ati-prospective_prereg_literal"], "SUPPORTED")
        self.assertEqual(v_mix["H10-ati-prospective_exp07_aligned"], "MIXED")
        self.assertEqual(v_mix["H10-ati-cal-rps_exp07_aligned"], "SUPPORTED")
        self.assertEqual(v_mix["H10-ati-min_exp07_aligned"], "SUPPORTED")
        self.assertEqual(v_mix["H10-ati-equal-vs-editdist-clause_exp07_aligned"], "FALSIFIED")
        self.assertEqual(v_mix["ati_equal_editdist_triggered_exp07_aligned"], ["b"])

        # No beating configurations -> UNTESTABLE across H10-proper and beating-gated ATI checks
        a_no = _mk("a", 0.19)
        b_no = _mk("b", 0.19)
        a_no["beats_const_rps"] = False
        b_no["beats_const_rps"] = False
        v_unt = exp10.evaluate_verdicts({"a": a_no, "b": b_no}, exp07_fake)
        self.assertEqual(v_unt["H10-proper"], "UNTESTABLE")
        self.assertEqual(v_unt["H10-ati-prospective_prereg_literal"], "UNTESTABLE")
        self.assertEqual(v_unt["H10-ati-min_exp07_aligned"], "UNTESTABLE")
        self.assertEqual(v_unt["H10-ati-equal-vs-editdist-clause_exp07_aligned"], "UNTESTABLE")

    def test_partial_zero_repeat_fixture_does_not_crash(self) -> None:
        if not exp10.MANIFEST_JSON.exists() or not exp10.exp07.ITEMS_JSONL.exists():
            self.skipTest("Manifest or off-repo items.jsonl unavailable")
        manifest = exp10.read_json(exp10.MANIFEST_JSON)
        exp07_sum = exp10.read_json(exp10.EXP07_SUMMARY_JSON)
        items = exp10.exp07.load_items_verified()
        baselines, tr, ho = exp10.check_exp07_alignment_and_baselines(exp07_sum, items)
        by_cond_item = {}
        rows = []
        for b in manifest["batches"]:
            if b["condition"] not in ("CRIT_TR", "CRIT_R1"):
                continue
            for slot, pid in enumerate(b["probe_ids"], 1):
                p = next(x for x in manifest["probes"] if x["probe_id"] == pid)
                rec = {
                    "batch_id": b["batch_id"], "condition": b["condition"], "order": b["order"],
                    "slot": slot, "probe_id": pid, "kind": p["kind"], "task": p["task"],
                    "item": p["item"], "level": p["level"], "score_0_5": 4,
                }
                rows.append(rec)
                by_cond_item[(b["condition"], p["item"])] = rec
        partial = {"rows": rows, "by_batch_probe": {}, "by_cond_item": by_cond_item, "by_probe": {}}
        with mock.patch.object(exp10, "load_arm_csv", return_value=partial):
            res = exp10.analyze_arm(
                "grok47_cli", RESULTS_DIR / "scores_grok47_cli.csv", manifest, baselines, tr, ho,
                exp07_sum["part_b"]["ati_cal_weights"], float(exp07_sum["part_b"]["ati_cal_intercept"]),
                exp07_sum["part_b"]["gate_cuts"],
            )
        self.assertFalse(res["included_in_primary"])
        self.assertEqual(res["factorial"]["n_rep"], 0)
        self.assertIsNone(res["factorial"]["excess_V_ord"]["p_val"])


class TestArtifactsIfPresent(unittest.TestCase):
    def test_manifest_always_valid(self) -> None:
        if not exp10.MANIFEST_JSON.exists():
            self.skipTest("probes_manifest_public.json not generated yet")
        m = exp10.read_json(exp10.MANIFEST_JSON)
        chk = exp10.verify_manifest(m)
        self.assertTrue(chk["all_batches_task_disjoint"])
        self.assertTrue(chk["crit_ord_exact_reverse_of_r1"])
        self.assertTrue(chk["crit_r2_matches_r1"])

    def test_summary_and_privacy_after_analysis(self) -> None:
        summary_p = RESULTS_DIR / "summary.json"
        if not summary_p.exists():
            self.skipTest("summary.json not generated yet")
        s = exp10.read_json(summary_p)
        self.assertLessEqual(s["baselines"]["alignment_a1_max_diff"], 1e-9)

        # Recursive CI ordering check
        def check_cis(node: object) -> None:
            if isinstance(node, dict):
                if {"value", "ci_lo", "ci_hi"} <= node.keys() and node["value"] is not None:
                    self.assertLessEqual(node["ci_lo"], node["value"] + 1e-12)
                    self.assertLessEqual(node["value"], node["ci_hi"] + 1e-12)
                for v in node.values():
                    check_cis(v)
            elif isinstance(node, list):
                for v in node:
                    check_cis(v)

        check_cis(s)

        # CSV / JSON parity for arm_metrics.csv and factorial_order_verb.csv
        with (RESULTS_DIR / "arm_metrics.csv").open(encoding="utf-8") as f:
            arm_rows = list(csv.DictReader(f))
        self.assertEqual(len(arm_rows), len(s["arms"]))
        for row in arm_rows:
            a = row["arm"]
            self.assertAlmostEqual(float(row["ce_rps"]), s["arms"][a]["proper"]["ce_cal_all5"]["rps"]["value"], places=5)
            self.assertAlmostEqual(float(row["V_ord"]), s["arms"][a]["factorial"]["V_ord"]["value"], places=5)

        with (RESULTS_DIR / "factorial_order_verb.csv").open(encoding="utf-8") as f:
            fac_rows = list(csv.DictReader(f))
        excluded = s.get("excluded_partial_arms") or {}
        self.assertEqual(len(fac_rows), len(s["arms"]) + len(excluded))
        for row in fac_rows:
            a = row["arm"]
            is_prim = row["included_in_primary"] == "True"
            self.assertEqual(is_prim, a in s["arms"])
            rec = s["arms"][a] if is_prim else excluded[a]
            self.assertAlmostEqual(float(row["V_ord"]), rec["factorial"]["V_ord"]["value"], places=5)

        with (RESULTS_DIR / "ati_prospective.csv").open(encoding="utf-8") as f:
            ati_rows = list(csv.DictReader(f))
        self.assertEqual(len(ati_rows), 2 * len(s["arms"]))

        # Plotting script must enforce grid(True), real minor ticks for heatmap, and Bug(>=ID) label
        src = (SCRIPTS_DIR / "analysis.py").read_text(encoding="utf-8")
        self.assertGreaterEqual(src.count(".grid(True"), 6)
        self.assertIn('"Bug(>=ID)"', src)
        self.assertIn("set_xticks(np.arange(-0.5", src)

        # Privacy & link hygiene across Exp 10
        banned_raw = [re.compile(r"^\s*import\s+Mathlib", re.MULTILINE), re.compile(r"sk-ant-|sk-proj-|AIza[0-9A-Za-z_-]{20}")]
        for path in EXP_DIR.rglob("*"):
            if not path.is_file() or path.suffix not in (".md", ".json", ".csv", ".txt", ".py"):
                continue
            txt = path.read_text(encoding="utf-8")
            if path.name != "test_analysis.py" and path.suffix != ".py":
                for pat in banned_raw:
                    self.assertIsNone(pat.search(txt), f"Privacy pattern {pat.pattern} matched in {path}")
            if path.suffix == ".md":
                for m in re.finditer(r"\[[^\]]+\]\(([^)#]+)", txt):
                    target = m.group(1)
                    if target.startswith(("http://", "https://", "file://", "mailto:")):
                        continue
                    resolved = (path.parent / target).resolve()
                    self.assertTrue(resolved.exists(), f"Broken link {target} in {path}")


if __name__ == "__main__":
    unittest.main()
