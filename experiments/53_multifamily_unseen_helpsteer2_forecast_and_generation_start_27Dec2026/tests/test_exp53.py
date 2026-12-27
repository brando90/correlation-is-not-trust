import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RES = ROOT / "results"


def test_exp53_artifacts_and_invariants():
    m = json.loads((RES / "manifest.json").read_text())
    assert m["n_dev"] == 150 and m["n_test"] == 400
    assert m["overlap_with_prior"] == 0
    s = json.loads((RES / "summary_exp53.json").read_text())
    assert len(s["models"]) == 5
    for lbl, info in s["models"].items():
        assert 0.0 <= info["modal_rating"]["RPS"] <= 1.0
        assert info["choice_valid_rate"] >= 0.0
    v = json.loads((RES / "verification_exp53.json").read_text())
    assert v["passed_1e-6"]
    assert (ROOT / "figures" / "fig_exp53_multifamily_joint.pdf").exists()
