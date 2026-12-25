"""Unit tests for Exp 33: Decoupled Two-Channel Axiom-Certified Judging (DCJ) & bs=1 ablation."""
import csv
import json
from collections import defaultdict
from pathlib import Path

EXP = Path(__file__).resolve().parents[1]
SUMMARY = EXP / "results" / "summary_exp33.json"


def test_exp33_summary_and_lean_bug_gate():
    d = json.loads(SUMMARY.read_text(encoding="utf-8"))
    assert d["verdict_H33C_dcj_lean"] == "SUPPORTED"
    assert len(d["part_33a_frontier"]) == 2
    assert len(d["part_33a_open_weight"]) == 4
    for lbl, tag in [("claude-opus-5-5 (CLI)", "opus55_claude"), ("gpt-6-astra (CLI)", "astra_codex")]:
        pw = defaultdict(dict)
        with (EXP / "results" / f"choices_{tag}_33b_lean_bug_gate.csv").open(encoding="utf-8") as f:
            for r in csv.DictReader(f):
                pw[r["pair_id"]][r["order"]] = int(r["picked_good"])
        pids = [p for p in pw if "good_first" in pw[p] and "bad_first" in pw[p]]
        k_inv = sum(1 for p in pids if pw[p]["good_first"] == 0 and pw[p]["bad_first"] == 0)
        assert d["part_33b_lean_bug_gate"][lbl]["n_pairs"] == len(pids)
        assert d["part_33b_lean_bug_gate"][lbl]["k_strict_inv"] == k_inv
