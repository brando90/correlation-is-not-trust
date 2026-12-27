import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RES = ROOT / "results"


def test_exp54_artifacts_and_invariants():
    m = json.loads((RES / "manifest.json").read_text())
    assert m["n_arena"] == 1000 and m["n_rb_total"] == 611
    s = json.loads((RES / "summary_exp54.json").read_text())
    assert len(s["part_54a_arena"]) == 4
    assert len(s["part_54b_rewardbench"]) == 4
    v = json.loads((RES / "verification_exp54.json").read_text())
    assert v["passed_1e-4"]
    assert (ROOT / "figures" / "fig_exp54_arena_leaderboard_and_objective.pdf").exists()
