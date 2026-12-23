"""Unit tests for Exp 30: HelpSteer2 ceiling-free pairwise & 4-domain synthesis."""
import json
from pathlib import Path

EXP = Path(__file__).resolve().parents[1]
SUMMARY = EXP / "results" / "exp30_cross_domain_synthesis.json"


def test_exp30_summary_valid():
    d = json.loads(SUMMARY.read_text(encoding="utf-8"))
    assert d["verdict_H30A"] == "SUPPORTED"
    assert d["verdict_H30B_4domain_synthesis"] == "NOT_SUPPORTED"
    assert d["domain_checks"]["rewardbench_openwt_maj_ge_010"] is False
    assert len(d["part_30a_helpsteer2_pairwise"]) == 2
    assert d["part_30a_cross_family_agreement"]["n_pairs"] == 100
    assert d["part_30a_cross_family_agreement_audited_n99"]["n_pairs"] == 99
    assert d["part_30a_cross_family_agreement_audited_n99"]["n_joint_strict_inv"] == 0
    for jd in d["part_30a_helpsteer2_pairwise"].values():
        assert jd["n_pairs"] == 100
        assert 0.0 <= jd["strict_inv"]["point"] <= 1.0
        assert 0.0 <= jd["flip"]["point"] <= 1.0
        assert jd["pt_minus_pw"]["ci95"][0] > 0.0
