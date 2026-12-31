"""Unit and integrity tests for Experiment 58."""
import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPO = ROOT.parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import build_exp58_plan as b58  # noqa: E402
import run_exp58_vllm as r58  # noqa: E402


def test_parsers_strict_think_hygiene():
    v, l, _ = r58.parse_native_think_verdict("<think>Maybe Final verdict: A? Let me keep checking...", False)
    assert (v, l) == (0, "TRUNC_THINK")
    v, l, _ = r58.parse_native_think_verdict("Let me check... Final verdict: B ... still thinking", True)
    assert (v, l) == (0, "TRUNC_THINK")
    v, l, tc = r58.parse_native_think_verdict(
        "<think>Initially Final verdict: A, wait no!</think>\nResponse B is right.\nFinal verdict: B", False
    )
    assert (v, l) == (1, "B") and tc > 0
    v, l, _ = r58.parse_native_think_verdict("<think>first</think><think>second unfinished. Final verdict: B", False)
    assert (v, l) == (0, "TRUNC_THINK")
    assert r58.parse_bare_verdict("A") == (1, "A")
    assert r58.parse_bare_verdict("**B**") == (1, "B")
    assert r58.parse_bare_verdict("A/B") == (0, "INVALID")
    assert r58.parse_bare_verdict("A B") == (0, "INVALID")
    assert r58.parse_bare_verdict("Response A is better") == (0, "INVALID")


def test_shared_prompt_wording_matches_exp57():
    p = b58.make_bare_prompt("Q", "good", "bad", 0, 0)
    assert "better overall" in p
    assert "strictly correct" not in p
    c = b58.make_cot_prompt("Q", "good", "bad", 1, 1)
    assert "Final verdict: A" in c
    assert "better overall" in c


def test_labels_disjoint_from_exp57_when_present():
    labels = ROOT / "results" / "preference_labels_200.csv"
    exp57 = (
        REPO
        / "experiments/57_within_rewardbench_verifiability_split_start_30Dec2026"
        / "results/preference_labels_100.csv"
    )
    if labels.exists():
        new_ids = {r["pair_id"] for r in csv.DictReader(labels.open(newline="", encoding="utf-8"))}
        old_ids = {r["pair_id"] for r in csv.DictReader(exp57.open(newline="", encoding="utf-8"))}
        assert len(new_ids) == 200
        assert not (new_ids & old_ids)


def test_summary_and_verification_exist_when_complete():
    res = ROOT / "results"
    s_path = res / "summary_exp58.json"
    v_path = res / "verification_exp58.json"
    if s_path.exists() and v_path.exists():
        s = json.loads(s_path.read_text())
        v = json.loads(v_path.read_text())
        assert v["passed_1e-4"] is True
        assert s["n_pairs"] == 200
