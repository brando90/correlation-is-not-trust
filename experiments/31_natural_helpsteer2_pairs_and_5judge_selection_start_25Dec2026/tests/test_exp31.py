"""Unit tests for Exp 31A: Zero-synthetic-mutation natural HelpSteer2 validation pairs (n=87)."""
import csv
import json
from pathlib import Path

EXP = Path(__file__).resolve().parents[1]
SUMMARY = EXP / "results" / "summary_exp31.json"


def _recompute_pt_counts(csv_path: Path):
    by_pair = {}
    with csv_path.open("r", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if r["probe_kind"] == "NAT_R1":
                by_pair.setdefault(r["pair_id"], {})[r["side"]] = int(r["score_0_4"])
    complete = [v for v in by_pair.values() if "good" in v and "bad" in v]
    k_ge = sum(1 for v in complete if v["bad"] >= v["good"])
    k_gt = sum(1 for v in complete if v["bad"] > v["good"])
    return len(complete), k_ge, k_gt


def test_exp31a_summary_valid():
    d = json.loads(SUMMARY.read_text(encoding="utf-8"))
    assert d["verdict_H31A_natural_monotone"] == "SUPPORTED"
    assert d["verdict_H31A_natural_pw_beats_pt"] == "NOT_SUPPORTED"
    assert len(d["protocol_deviations_disclosed"]) >= 3
    assert len(d["judges"]) == 2
    assert d["cross_family_pairwise_agreement"]["n_pairs"] >= 80
    for jd in d["judges"].values():
        assert jd["n_pairs"] >= 80
        hp = jd["human_proper_scores"]
        assert hp["delta_RPS_vs_CONST_train"]["ci95"][1] < 0.0
        assert hp["delta_CE_vs_CONST_train"]["ci95"][1] < 0.0
        assert hp["delta_TVD_vs_CONST_train"]["ci95"][1] < 0.0
        assert jd["pointwise"]["V_nat_ge"]["point"] >= 0.10
        assert 0.0 <= jd["pairwise"]["strict_inv"]["point"] <= 1.0


def test_exp31a_csv_recomputation_matches_summary():
    d = json.loads(SUMMARY.read_text(encoding="utf-8"))
    mapping = {
        "claude-opus-5-5 (Claude Code CLI)": EXP / "results" / "scores_opus55_claude_exp31a_pt.csv",
        "gpt-6-astra (Codex CLI)": EXP / "results" / "scores_astra_codex_exp31a_pt.csv",
    }
    for label, csv_path in mapping.items():
        n_complete, k_ge, k_gt = _recompute_pt_counts(csv_path)
        pt = d["judges"][label]["pointwise"]
        # n_pairs in summary may be <= n_complete if PW had an extra refusal, so check exact k_ge/k_gt on complete PT>=n_pairs
        assert n_complete >= d["judges"][label]["n_pairs"]
        if n_complete == d["judges"][label]["n_pairs"]:
            assert pt["k_ge"] == k_ge
            assert pt["k_gt"] == k_gt
