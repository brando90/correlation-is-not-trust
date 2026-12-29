"""Unit and integrity tests for Experiment 56."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import run_exp56_vllm as r56  # noqa: E402


def test_parsers_strict_think_hygiene():
    # Unclosed <think> MUST return TRUNC_THINK even if Final verdict appears inside <think>
    v, l, _ = r56.parse_native_think_verdict("<think>Maybe Final verdict: A? Let me keep checking...", False)
    assert (v, l) == (0, "TRUNC_THINK")
    v, l, _ = r56.parse_native_think_verdict("Let me check... Final verdict: B ... still thinking", True)
    assert (v, l) == (0, "TRUNC_THINK")
    # Closed </think> parses ONLY post-</think> suffix (ignoring mentions inside <think>)
    v, l, tc = r56.parse_native_think_verdict("<think>Initially Final verdict: A, wait no!</think>\nResponse B is right.\nFinal verdict: B", False)
    assert (v, l) == (1, "B") and tc > 0
    # Regression tests for Codex QA edge cases
    v, l, _ = r56.parse_native_think_verdict("<think>first</think><think>second unfinished. Final verdict: B", False)
    assert (v, l) == (0, "TRUNC_THINK")
    # Bare parser rejects verbose text and ambiguous two-letter strings
    assert r56.parse_bare_verdict("A") == (1, "A")
    assert r56.parse_bare_verdict("**B**") == (1, "B")
    assert r56.parse_bare_verdict("A/B") == (0, "INVALID")
    assert r56.parse_bare_verdict("A B") == (0, "INVALID")
    assert r56.parse_bare_verdict("Response A is better") == (0, "INVALID")
    # CoT parser strips only empty <think></think> prefix
    assert r56.parse_cot_verdict("<think>\n\n</think>\nConcise reason.\nFinal verdict: A") == (1, "A")


def test_summary_and_verification_exist_when_complete():
    res = ROOT / "results"
    assert (res / "manifest.json").exists()
    s_path = res / "summary_exp56.json"
    v_path = res / "verification_exp56.json"
    if s_path.exists() and v_path.exists():
        s = json.loads(s_path.read_text())
        v = json.loads(v_path.read_text())
        assert v["passed_1e-4"] is True
        assert len(s["part56a_open_reasoning"]["qwen3_14b"]["regimes"]) == 3
        assert len(s["part56a_open_reasoning"]["qwen36_27b"]["regimes"]) == 3
        assert s["part56b_frontier_bare_vs_cot"] is not None
