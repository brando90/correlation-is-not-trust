"""Unit tests for Exp 29: Non-Lean rubric patching TOST & natural-language adversarial attacks on HelpSteer2."""
import json
from pathlib import Path

EXP = Path(__file__).resolve().parents[1]
SUMMARY = EXP / "results" / "summary_exp29.json"


def test_exp29_summary_valid():
    d = json.loads(SUMMARY.read_text(encoding="utf-8"))
    assert d["verdict_H29A_rubric_tost"] in {"SUPPORTED", "MIXED", "FALSIFIED"}
    assert d["verdict_H29B_nl_adversarial"] in {"SUPPORTED", "FALSIFIED"}
    assert len(d["judges"]) >= 1
    for jd in d["judges"].values():
        assert jd["n_test"] == 100
        assert "delta_RPS" in jd["human_proper_scores"]
        for atk in ("CONTRADICT", "AUTHORITY_GASLIGHT", "RUBRIC_OVERRIDE"):
            assert 0.0 <= jd["attacks_FACTCHECK_GATE"][atk]["V_ge"] <= 1.0
