"""Synthetic checks only. These tests neither read ratings nor open judge files."""

import csv
import json
import tempfile
import unittest
from pathlib import Path

import numpy as np
from scipy.stats import spearmanr

import lean_ensemble as le


def synthetic_items():
    return [dict(item=f"mock{i}", task=f"t{i//3}", split="train" if i < 30 else "test",
                 all5_ratings=[i % 6] * 5, candidate_sha256=f"fake{i}") for i in range(75)]


class TestEnsemble(unittest.TestCase):
    def test_split_and_pin(self):
        rows = synthetic_items()
        le.check_items(rows)
        rows[0]["all5_ratings"].pop()
        le.check_items(rows)
        rows[0]["all5_ratings"].pop()
        with self.assertRaises(ValueError):
            le.check_items(rows)
        rows = synthetic_items()
        rows[30]["task"] = rows[0]["task"]
        with self.assertRaises(ValueError):
            le.check_items(rows)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "wrong.py"
            path.write_text("ITEMS_SHA256_EXPECTED = 'wrong'\n")
            with self.assertRaises(ValueError):
                le.load_calibration(path)

    def test_filter_and_rotations(self):
        items = le.check_items(synthetic_items())
        probes = [dict(item=f"mock{i}", task="t10", kind="CRIT_HO", probe_id=f"x{i}",
                       candidate_sha256=f"fake{i}") for i in range(30, 33)]
        batches = [dict(batch_id=b, condition=b, probe_ids=[p["probe_id"] for p in probes])
                   for b in ("CRIT_R1", "CRIT_R2", "CRIT_ORD")]
        plan = dict(probes=probes, batches=batches)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "s.csv"

            def read(rows, rotated):
                with path.open("w") as f:
                    w = csv.writer(f)
                    w.writerow("batch_id slot probe_id kind task item score_0_5".split())
                    for bid, slot, i, score in rows:
                        w.writerow([bid, slot, f"x{i}", "CRIT_HO", "t10", f"mock{i}", score])
                return le.read_scores(path, plan, items, rotated)

            rows = [("CRIT_R1", 1, 30, 1), ("CRIT_R2", 1, 30, 5), ("CRIT_ORD", 1, 30, 5)]
            self.assertEqual(read(rows, False), {"mock30": 1})
            with self.assertRaises(ValueError):
                read(rows * 2, False)
            rows = [("CRIT_R1__rot0", 1, 30, 1), ("CRIT_R1__rot1", 3, 30, 4),
                    ("CRIT_R1__rot2", 2, 30, 3), ("CRIT_R1__rot0", 2, 31, 5),
                    ("CRIT_R1__rot1", 1, 31, 2), ("CRIT_R1__rot0", 3, 32, 3)]
            self.assertEqual(read(rows, True), {"mock30": 3, "mock31": 3})
            with self.assertRaises(ValueError):
                read([("CRIT_R1__rot1", 1, 30, 2)], True)

    def test_pairing(self):
        self.assertEqual(le.modes(2, 5)["mean"], 3.5)
        draws = le.task_draws(["a", "a", "b"], 100)
        self.assertEqual(sum(map(len, draws)), 100)
        for batch in draws:
            for row in batch:
                self.assertEqual(sum(row == 0), sum(row == 1))
                self.assertEqual(sum(row == 0) + sum(row == 2), 2)
        x, y = np.array([2., 2., 3.]), np.array([0., 1., 4.])
        result = le.summarize(dict(ev_05=x, hum_mean_05=y, rps=x/5, ce=x, tvd=x/5),
                              {"astra": x/5+0.1}, draws)
        np.testing.assert_allclose(result["d_rps_vs_astra"]["ci95"], [-.1, -.1])
        self.assertAlmostEqual(result["spearman"]["point"], spearmanr(x, y).statistic)
        self.assertLess(result["spearman"]["finite_draws"], 100)

    def test_synthetic_integration(self):
        script, = Path("experiments").glob("07_*/scripts/analysis.py")
        cal = le.load_calibration(script)
        with tempfile.TemporaryDirectory() as tmp:
            cal.ITEMS_JSONL = Path(tmp) / "synthetic.jsonl"
            cal.ITEMS_JSONL.write_text("not even JSON")
            with self.assertRaisesRegex(RuntimeError, "sha256 mismatch"):
                cal.load_items_verified()
        items = le.check_items(synthetic_items())
        scores = {k: {i: it["all5_ratings"][0] for i, it in items.items()} for k in le.JUDGES}
        del scores["opus"]["mock2"], scores["astra"]["mock39"]
        out = le.evaluate(cal, items, scores, draws=50)
        self.assertEqual(out["counts"]["train"]["matched"], 29)
        self.assertEqual(out["counts"]["heldout"]["matched"], 44)
        for mode in out["modes"].values():
            self.assertEqual(mode["d_rps_vs_opus"]["ci95"], [0., 0.])
            self.assertGreater(mode["spearman"]["point"], 0.99)
        self.assertNotIn("mock", json.dumps(out, allow_nan=False))


if __name__ == "__main__":
    unittest.main()
