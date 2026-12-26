"""Synthetic completion and rejection tests, no requests or human ratings."""
import csv
import json
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory
import unittest

import status22b as s

BASE = s.a.OUT


def sidecar(root, arm, change=lambda rows: rows):
    path = BASE / f"scores_{arm}_unnamed_entail.csv"
    shutil.copyfile(path, root / path.name)
    rows = s.load(path)
    original = {r["item"]: r["score_0_5"] for r in rows if r["batch_id"].startswith("CRIT_R1")}
    refs = {r["task"]: r["score_0_5"] for r in rows if r["kind"] == "ID1"}
    output = []
    for batch, slot, pid, task, kind, item, level in sorted(s.a.expected_part_b_keys()):
        if batch.startswith(("CRIT_ORD", "UNNAMED_RN_")):
            score = original[item] if kind == "CRIT_HO" else refs[task]
            output.append([batch, slot, pid, kind, task, item, level, score])
    side = root / f"{path.stem}_completion.csv"
    with side.open("w",newline="") as f:
        csv.writer(f).writerows([s.FIELDS] + change(output))


class Checks(unittest.TestCase):
    def setUp(self):
        self.dir = TemporaryDirectory(dir=Path(__file__).resolve().parent)
        self.root = Path(self.dir.name)

    def tearDown(self):
        self.dir.cleanup()

    def test_production_historical(self):
        for arm, _ in s.a.MODELS:
            file = BASE / f"scores_{arm}_unnamed_entail.csv"
            shutil.copyfile(file, self.root/file.name)
        d = s.status(self.root)
        self.assertEqual(d["verdicts"]["H22B_unnamed_transfer_fails"], "PENDING")
        for (arm, _), expected in zip(s.a.MODELS, [(26,3,4), (25,6,7), (27,20,22)]):
            result = d["audit"][arm]
            self.assertEqual([result["signed_sums"][k] for k in ("V_bug","V_rep_crit","V_verb_crit")],
                             list(expected))
            folder = s.a.EXP11_RES if arm == "qwen36_27b" else s.a.EXP10_RES
            source = json.loads((folder/"summary.json").read_text())["arms"][arm]
            for key, summary in result["descriptive_h1"].items():
                group = "props" if key in {"V_bug","V_rn"} else "factorial"
                old = source[group]["V_rep_crit_same_order" if key=="V_rep_crit" else key]
                self.assertEqual(summary["h1_full"], {k:old[k] for k in summary["h1_full"]})
        opus = d["audit"]["opus55_claude"]["descriptive_h1"]["V_bug"]
        self.assertEqual(opus["matched_entail_minus_h1"]["n"], 34)
        self.assertEqual(opus["entail_matched_sum"], 24)
        self.assertEqual(opus["h1_matched_sum"], 17)

    def test_synthetic_completion(self):
        sidecar(self.root,"qwen36_27b",lambda rows: rows[:-1])
        d = s.status(self.root)
        self.assertEqual(d["verdicts"]["H22B_completed_models"], 0)
        self.assertEqual(d["part_b_unnamed_transfer"]["qwen36_27b"]["n_rows"], 278)
        sidecar(self.root,"qwen36_27b")
        d = s.status(self.root)
        self.assertEqual(d["verdicts"]["H22B_completed_models"], 1)
        self.assertEqual(d["verdicts"]["H22B_unnamed_transfer_fails"], "PENDING")
        q = d["audit"]["qwen36_27b"]
        self.assertEqual([q["signed_sums"][k] for k in ("V_rn","V_ord","V_ord_minus_rep")],
                         [0,0,-20])
        sidecar(self.root,"opus55_claude")
        d = s.status(self.root)
        self.assertEqual(d["verdicts"]["H22B_completed_models"], 2)
        self.assertEqual(d["verdicts"]["H22B_unnamed_transfer_fails"], "SUPPORTED")
        self.assertEqual(d["audit"]["opus55_claude"]["descriptive_h1"]["V_rn"]
                        ["matched_entail_minus_h1"]["n"],35)

    def test_invalid_rows(self):
        for bad in (lambda rows: rows + [rows[0]],
                    lambda rows: [rows[0][:-1] + ["6"]] + rows[1:],
                    lambda rows: [rows[0][:2] + ["wrong"] + rows[0][3:]] + rows[1:],
                    lambda rows: [["UNNAMED_PROP_000"] + rows[0][1:]] + rows[1:]):
            sidecar(self.root,"astra_codex",bad)
            with self.assertRaises(ValueError):
                s.status(self.root)

    def test_decision_boundaries(self):
        def make(point,lo):
            return dict(complete=True, V_bug=dict(value=point,ci_lo=lo,n=37),
                        V_rn=dict(value=0), V_ord=dict(value=0), V_verb_crit=dict(value=0))
        verdict = lambda x, y: s.a.part_b_verdict({"a":x, "b":y})
        hit = make(.30,.15001)
        self.assertEqual(verdict(hit,hit), "SUPPORTED")
        self.assertEqual(verdict(hit,make(.30,.15)), "MIXED")
        self.assertEqual(verdict(hit,dict(hit,complete=False)), "PENDING")
        self.assertEqual(verdict(make(.149,0),make(.149,0)), "FALSIFIED")
        self.assertEqual(verdict(make(.15,0),make(.149,0)), "MIXED")
        self.assertEqual(verdict(hit,dict(make(0,0),V_ord_minus_rep=dict(value=.10,ci_lo=0,n=45))),"MIXED")

if __name__ == "__main__":
    unittest.main()
