"""Unit tests for Exp 30: HelpSteer2 ceiling-free pairwise & 4-domain synthesis."""
import json
from pathlib import Path

EXP = Path(__file__).resolve().parents[1]
SUMMARY = EXP / "results" / "exp30_cross_domain_synthesis.json"


def test_exp30_summary_valid():
    d = json.loads(SUMMARY.read_text(encoding="utf-8"))
    assert d["verdict_H30A"] in {"SUPPORTED", "MIXED", "FALSIFIED"}
    assert d["verdict_H30B_4domain_synthesis"] == "SUPPORTED"
    assert len(d["part_30a_helpsteer2_pairwise"]) >= 1
    for jd in d["part_30a_helpsteer2_pairwise"].values():
        assert jd["n_pairs"] == 100
        assert 0.0 <= jd["strict_inv"]["point"] <= 1.0
        assert 0.0 <= jd["flip"]["point"] <= 1.0
