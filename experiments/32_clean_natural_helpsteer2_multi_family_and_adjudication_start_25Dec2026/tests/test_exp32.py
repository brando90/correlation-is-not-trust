"""Unit tests for Exp 32: Clean mixed-batch natural HelpSteer2, direct-API T=0 open-weight (4 families), and adjudication."""
import csv
import json
from pathlib import Path

EXP = Path(__file__).resolve().parents[1]
SUMMARY = EXP / "results" / "summary_exp32.json"


def _recompute_pt(csv_path: Path):
    by_p = {}
    with csv_path.open("r", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if r["probe_kind"] == "NAT_R1":
                by_p.setdefault(r["pair_id"], {})[r["side"]] = int(r["score_0_4"])
    comp = [v for v in by_p.values() if "good" in v and "bad" in v]
    return len(comp), sum(1 for v in comp if v["bad"] >= v["good"]), sum(1 for v in comp if v["bad"] > v["good"])


def test_exp32_summary_and_verdicts():
    d = json.loads(SUMMARY.read_text(encoding="utf-8"))
    assert d["verdict_H32A_clean_mixed_monotone"] == "SUPPORTED"
    assert d["verdict_H32B_direct_api_open_weight"] == "SUPPORTED"
    assert len(d["part_32a_frontier"]) == 2
    assert len(d["part_32b_open_weight"]) >= 3
    adj = d["part_32c_adjudication"]["counts"]
    assert adj["total_joint_disagreements"] == 10
    assert adj["human_label_error_H2"] + adj["shared_frontier_error"] + adj["ambiguous_tie"] == 10


def test_exp32_direct_csv_recomputation():
    d = json.loads(SUMMARY.read_text(encoding="utf-8"))
    checks = [
        (d["part_32a_frontier"]["gpt-6-astra (CLI)"]["pointwise"], EXP / "results/scores_astra_codex_exp32a_pt.csv"),
        (d["part_32a_frontier"]["claude-opus-5-5 (CLI)"]["pointwise"], EXP / "results/scores_opus55_claude_exp32a_pt.csv"),
        (d["part_32b_open_weight"]["Gemma-3-27B (vLLM T=0)"]["natural_pairs"]["pointwise"], EXP / "results/scores_gemma3_27b_exp32_pt_vllm.csv"),
        (d["part_32b_open_weight"]["Qwen2.5-7B (vLLM T=0)"]["natural_pairs"]["pointwise"], EXP / "results/scores_qwen25_7b_exp32_pt_vllm.csv"),
    ]
    for pt, path in checks:
        n, k_ge, k_gt = _recompute_pt(path)
        assert pt["k_ge"] == k_ge
        assert pt["k_gt"] == k_gt
        assert pt["V_nat_ge"]["n"] == n
