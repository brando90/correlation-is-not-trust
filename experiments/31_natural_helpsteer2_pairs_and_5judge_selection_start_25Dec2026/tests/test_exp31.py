"""Unit tests for Exp 31A: Zero-synthetic-mutation natural HelpSteer2 validation pairs (n=87)."""
import json
from pathlib import Path

EXP = Path(__file__).resolve().parents[1]
SUMMARY = EXP / "results" / "summary_exp31.json"


def test_exp31a_summary_valid():
    d = json.loads(SUMMARY.read_text(encoding="utf-8"))
    assert d["verdict_H31A_natural_monotone"] == "SUPPORTED"
    assert d["verdict_H31A_natural_pw_beats_pt"] == "FALSIFIED"
    assert len(d["judges"]) == 2
    assert d["cross_family_pairwise_agreement"]["n_pairs"] >= 80
    for jd in d["judges"].values():
        assert jd["n_pairs"] >= 80
        assert jd["human_proper_scores"]["delta_RPS_vs_CONST_train"]["ci95"][1] < 0.0
        assert jd["pointwise"]["V_nat_ge"]["point"] >= 0.10
        assert 0.0 <= jd["pairwise"]["strict_inv"]["point"] <= 1.0
