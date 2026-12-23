"""Unit tests for Exp 28A: cross-family frontier ensembling and abstention Pareto curves."""
import json
from pathlib import Path

EXP = Path(__file__).resolve().parents[1]
SUMMARY = EXP / "results" / "exp28a_ensembles.json"


def test_exp28a_summary_exists_and_valid():
    data = json.loads(SUMMARY.read_text(encoding="utf-8"))
    assert data["verdict_H28A_pareto"] == "SUPPORTED"
    assert data["verdict_H28A_checks"]["helpsteer2_min_and_mean_preserve_RPS_le_002"] is True
    h1 = data["lean_h1"]["modes"]
    assert h1["min"]["V_weak"]["point"] < h1["astra"]["V_weak"]["point"]
    assert h1["min"]["V_overc"]["point"] < h1["astra"]["V_overc"]["point"]
    assert 0.0 <= data["dices350"]["abstention"]["tau_0"]["ord_coverage"]["point"] <= 1.0
    assert "human_proper_scores" in data["dices350"]
    assert "human_proper_scores" in data["helpsteer2"]["modes"]["mean"]
    assert data["rewardbench"]["astra_and_opus_common_pairs"] == 611
    assert data["rewardbench"]["math-prm"]["n_joint_strict_inv"] == 0
