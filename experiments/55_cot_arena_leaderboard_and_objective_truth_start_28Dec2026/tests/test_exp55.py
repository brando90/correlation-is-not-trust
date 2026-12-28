import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from run_exp55_frontier import parse_cot_verdict


def test_parse_cot_verdict():
    assert parse_cot_verdict("Response A is clearer.\nFinal verdict: A") == (1, "A")
    assert parse_cot_verdict("Both have merits, but B is correct.\n**Final verdict: **B**") == (1, "B")
    assert parse_cot_verdict("Final verdict: A\nActually let me reconsider.\nFinal verdict: B.") == (1, "B")
    assert parse_cot_verdict("Detailed rationale.\nA") == (1, "A")
    assert parse_cot_verdict("I cannot decide between them.") == (0, "INVALID")
    assert parse_cot_verdict("") == (0, "INVALID")


def test_exp55_outputs():
    res = ROOT / "results"
    summary_p = res / "summary_exp55.json"
    verif_p = res / "verification_exp55.json"
    assert summary_p.exists() and verif_p.exists()
    verif = json.loads(verif_p.read_text())
    assert verif["passed_1e-4"] is True
    s = json.loads(summary_p.read_text())
    assert s["gemma3_27b_cot"]["arena_1000"]["n_battles"] == 1000
    assert s["gemma3_27b_cot"]["rb_611"]["n_pairs"] == 611
    assert s["gemma3_27b_cot"]["arena_1000"]["bt_4way_hard_label_drift"] == 0.0
    if s.get("frontier_cot"):
        assert s["frontier_cot"]["arena_160"]["n_battles"] == 160
        assert s["frontier_cot"]["rb_100"]["n_pairs"] == 100
        assert s["frontier_cot"]["arena_160"]["bt_4way_hard_label_drift"] == 0.0
