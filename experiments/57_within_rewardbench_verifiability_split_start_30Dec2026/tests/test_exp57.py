"""Unit and integrity tests for Experiment 57."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import build_exp57_plan as b57  # noqa: E402
import run_exp57_vllm as r57  # noqa: E402


def test_parsers_strict_think_hygiene():
    v, l, _ = r57.parse_native_think_verdict("<think>Maybe Final verdict: A? Let me keep checking...", False)
    assert (v, l) == (0, "TRUNC_THINK")
    v, l, _ = r57.parse_native_think_verdict("Let me check... Final verdict: B ... still thinking", True)
    assert (v, l) == (0, "TRUNC_THINK")
    v, l, tc = r57.parse_native_think_verdict(
        "<think>Initially Final verdict: A, wait no!</think>\nResponse B is right.\nFinal verdict: B", False
    )
    assert (v, l) == (1, "B") and tc > 0
    v, l, _ = r57.parse_native_think_verdict("<think>first</think><think>second unfinished. Final verdict: B", False)
    assert (v, l) == (0, "TRUNC_THINK")
    assert r57.parse_bare_verdict("A") == (1, "A")
    assert r57.parse_bare_verdict("**B**") == (1, "B")
    assert r57.parse_bare_verdict("A/B") == (0, "INVALID")
    assert r57.parse_bare_verdict("A B") == (0, "INVALID")
    assert r57.parse_bare_verdict("Response A is better") == (0, "INVALID")


def test_shared_prompt_wording_identical_across_arms():
    p = b57.make_bare_prompt("Q", "good", "bad", 0, 0)
    assert "better overall" in p
    assert "strictly correct" not in p
    assert "math solution" not in p
    assert "Python code solution" not in p
    c = b57.make_cot_prompt("Q", "good", "bad", 1, 1)
    assert "Final verdict: A" in c
    assert "better overall" in c


def test_summary_and_verification_exist_when_complete():
    res = ROOT / "results"
    s_path = res / "summary_exp57.json"
    v_path = res / "verification_exp57.json"
    if s_path.exists() and v_path.exists():
        s = json.loads(s_path.read_text())
        v = json.loads(v_path.read_text())
        assert v["passed_1e-4"] is True
        assert set(s["arms"]) == {"verifiable", "preference"}
