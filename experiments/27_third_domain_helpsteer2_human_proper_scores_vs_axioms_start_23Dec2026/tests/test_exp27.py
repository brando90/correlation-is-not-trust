"""Unit tests for Exp 27: HelpSteer2 third real-human domain."""
import json
from pathlib import Path

EXP = Path(__file__).resolve().parents[1]
MANIFEST = EXP / "results" / "exp27_manifest_public.json"
SUMMARY = EXP / "results" / "exp27_summary.json"


def test_exp27_manifest_prompt_disjoint():
    m = json.loads(MANIFEST.read_text(encoding="utf-8"))
    assert m["n_train"] == 100
    assert m["n_test"] == 100
    assert m["prompt_overlap"] == 0
    assert len(m["audit_sample_10"]) == 10


def test_exp27_summary_valid():
    s = json.loads(SUMMARY.read_text(encoding="utf-8"))
    assert s["verdict_H27_proper_beat"] in {"SUPPORTED", "MIXED"}
    assert s["verdict_H27_axiom_fail"] in {"SUPPORTED", "FALSIFIED"}
    assert len(s["judges"]) >= 1
    for j in s["judges"].values():
        assert j["n_train"] == 100
        assert j["n_test"] == 100
        assert "RPS" in j["human_proper_scores_and_dist"]
        assert "CE" in j["human_proper_scores_and_dist"]
        assert "TVD_not_proper" in j["human_proper_scores_and_dist"]
        for ax in ("V_rep", "V_ord", "V_verb", "V_contradict"):
            assert 0.0 <= j["axioms"][ax]["point"] <= 1.0
