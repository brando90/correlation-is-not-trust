"""Unit tests for Experiment 14 (2026-12-01). Run: python3 -m pytest -q tests/test_exp14.py"""
from __future__ import annotations

import csv
import importlib.util
import json
import sys
from pathlib import Path

import numpy as np
import pytest

EXP = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(EXP / "scripts"))

import analysis as A  # noqa: E402
import exp14_common as C  # noqa: E402

MANIFEST = EXP / "results" / "batches_manifest_public.json"
needs_lfs = pytest.mark.skipif(not C.PROBES_JSONL.exists(), reason="off-repo skampere1 inputs not present")
needs_manifest = pytest.mark.skipif(not MANIFEST.exists(), reason="build_exp14_batches.py not run yet")


# ------------------------------------------------------------------ gate 0, rubrics
@needs_lfs
def test_five_pins_verify():
    got = C.verify_pins()
    assert set(got) == set(C.PINS) and len(got) == 5


def test_pin_mismatch_aborts(tmp_path):
    f = tmp_path / "x.txt"
    f.write_text("x")
    with pytest.raises(SystemExit):
        C.verify_pins({"x": (f, "0" * 64)})
    with pytest.raises(SystemExit):
        C.verify_pins({"missing": (tmp_path / "nope", "0" * 64)})


def test_exp07_items_override_points_to_skampere1():
    assert A.exp07.ITEMS_JSONL == A.ITEMS_JSONL_SKAMPERE1 == C.ITEMS_JSONL


def test_rubrics_verbatim():
    r = C.load_rubrics()
    spec = importlib.util.spec_from_file_location("r10", C.REPO_ROOT / "experiments/10_prospective_zero_exposure_multi_property_and_order_invariance/scripts/run_prospective_judges.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    assert r["H1_SINGLE"] == m.RUBRIC_H1_EXP10
    e = r["ENTAIL_MED3"]
    assert e.startswith("You are one of the expert raters in a human-judgment study of Lean 4 formalizations.")
    assert "<entailment_gate_rules>" in e and e.endswith("</entailment_gate_rules>")
    assert "cap `final_score_0_5 <= 3`" in e


def test_prompt_layout_matches_exp10():
    spec = importlib.util.spec_from_file_location("r10", C.REPO_ROOT / "experiments/10_prospective_zero_exposure_multi_property_and_order_invariance/scripts/run_prospective_judges.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    rows = [{"probe_id": f"p{i}", "task": f"t{i}", "py_source": "x=1\n", "reference": "theorem a : True := trivial\n", "candidate": "theorem b : True := trivial"} for i in range(3)]
    ours = C.build_prompt(m.RUBRIC_H1_EXP10, rows)
    theirs = m.build_prompt({"probe_ids": ["p0", "p1", "p2"]}, {r["probe_id"]: r for r in rows})
    assert ours == theirs


# ------------------------------------------------------------------ parser
def test_parse_scores_strict():
    good = '[{"item": 1, "final_score_0_5": 5}, {"item": 2, "final_score_0_5": 0}]'
    assert C.parse_scores([good], 2) == {1: 5, 2: 0}
    for bad in ('[{"item": 1, "final_score_0_5": 5.0}]', '[{"item": 1, "final_score_0_5": true}]',
                '[{"item": 1, "final_score_0_5": 6}]', '[{"item": 1, "final_score_0_5": 2}, {"item": 1, "final_score_0_5": 3}]'):
        assert C.parse_scores([bad], 1) == {} or len(C.parse_scores([bad], 2)) < 2
    assert C.parse_scores(["noise " + good + " trailing"], 2) == {1: 5, 2: 0}


# ------------------------------------------------------------------ design
@needs_manifest
def test_design_counts_and_task_disjoint():
    m = json.loads(MANIFEST.read_text())
    byid = {p["probe_id"]: p for p in m["probes"]}
    assert m["seed"] == 20261201 and m["n_judgments"] == 414 and m["n_batches"] == 106 and len(byid) == 369
    assert m["condition_batches"] == {"CRIT_TR": 8, "CRIT_R1": 12, "CRIT_R2": 12, "PROP": 74}
    assert m["condition_judgments"] == {"CRIT_TR": 30, "CRIT_R1": 45, "CRIT_R2": 45, "PROP": 294}
    for b in m["batches"]:
        assert 3 <= len(b["probe_ids"]) <= 4
        assert len({byid[p]["task"] for p in b["probe_ids"]}) == len(b["probe_ids"])
    r1 = [b for b in m["batches"] if b["condition"] == "CRIT_R1"]
    r2 = [b for b in m["batches"] if b["condition"] == "CRIT_R2"]
    assert [b["probe_ids"] for b in r1] == [b["probe_ids"] for b in r2]
    kinds = {}
    for b in m["batches"]:
        if b["condition"] == "PROP":
            for p in b["probe_ids"]:
                kinds[byid[p]["kind"]] = kinds.get(byid[p]["kind"], 0) + 1
    assert kinds == {"ID1": 24, "ID2": 24, "WEAK": 57, "MS_GOLD": 76, "OVERC": 37, "VAC": 38, "FMT": 38}
    assert {k: len(v) for k, v in {n: A.ladder_tasks(byid, n) for n in A.LADDERS}.items()} == {"WEAK5": 19, "MS5": 14, "MS4": 19}


@needs_manifest
def test_rotations():
    m = json.loads(MANIFEST.read_text())
    assert len(C.calls_for("H1_SINGLE", m["batches"])) == 106
    calls = C.calls_for("ENTAIL_MED3", m["batches"])
    assert len(calls) == 318
    for b in m["batches"]:
        rots = [c["probe_ids"] for c in calls if c["batch_id"] == b["batch_id"]]
        assert len(rots) == 3 and len({tuple(r) for r in rots}) == 3  # K in {3, 4}: all 3 rotations distinct
        assert all(sorted(r) == sorted(b["probe_ids"]) for r in rots)
        assert rots[0] == b["probe_ids"]
    assert C.rotate(["a", "b", "c", "d"], 1) == ["b", "c", "d", "a"]


def test_no_private_text_in_public_files():
    for f in list((EXP / "results").glob("scores_*.csv")) + ([MANIFEST] if MANIFEST.exists() else []):
        t = f.read_text()
        for needle in ("theorem ", ":= by", "def ", "import Std", "```"):
            assert needle not in t, (f, needle)
    for f in (EXP / "results").glob("scores_*.csv"):
        with f.open() as fh:
            assert next(csv.reader(fh)) == C.CSV_COLUMNS


# ------------------------------------------------------------------ aggregation and metrics
def test_median_rules():
    assert A.median_score([5, 1, 3]) == 3
    assert A.median_score([4, 5]) == 4  # 2/3 rotations: mean rounded down
    assert A.median_score([2, 3]) == 2
    assert A.median_score([4]) is None


def test_kendall_tau_b():
    assert A.kendall_tau_b([0, 1, 2, 3, 4], [5, 4, 3, 2, 0]) == pytest.approx(1.0)
    assert A.kendall_tau_b([0, 1, 2, 3, 4], [0, 1, 2, 3, 4]) == pytest.approx(-1.0)
    assert A.kendall_tau_b([0, 1, 2, 3, 4], [5, 5, 5, 5, 5]) is None
    assert -1 < A.kendall_tau_b([0, 1, 2, 3, 4], [5, 5, 4, 4, 0]) < 1


def _m(**vals):
    base = {k: {"value": 0.0} for k in ("V_ms", "V_ms_gt", "V_weak", "V_weak_gt", "V_vac", "V_vac_gt", "V_overc", "V_overc_gt", "V_fmt", "V_rep_crit")}
    for k, v in vals.items():
        base[k] = {"value": v}
    return base


def test_gate_rules():
    cuts = {"V_ms": 0.1, "V_weak": 0.15, "V_vac": 0.1, "V_overc": 0.25, "V_fmt": 0.1, "V_rep": 0.25}
    m = _m(V_weak=0.20, V_weak_gt=0.0)
    assert A.gate(m, cuts, "ge")["failed"] == ["V_weak"]
    assert A.gate(m, cuts, "gt_weak")["passes"]
    assert not A.gate(_m(V_rep_crit=0.25), cuts, "ge")["passes"]  # cut is strict <
    assert A.gate(_m(V_overc=0.30, V_overc_gt=0.0), cuts, "gt_all")["passes"]
    assert not A.gate(_m(V_overc=0.30, V_overc_gt=0.0), cuts, "gt_weak")["passes"]


def test_step_metrics_conditioning():
    S = {("weak", "t1", 1): 4, ("weak", "t1", 2): 4,   # non-ceiling tie -> ge viol
         ("weak", "t2", 1): 5, ("weak", "t2", 2): 5,   # ceiling: excluded from conditional
         ("weak", "t3", 1): 3, ("weak", "t3", 2): 4,   # strict inversion
         ("weak", "t4", 1): 4, ("weak", "t4", 2): 2}
    st = A.step_metrics(S)["weak_L1_L2"]
    assert st["n_pairs_cond"] == 3 and st["n_pairs_uncond"] == 4
    assert st["ge_cond"]["value"] == pytest.approx(2 / 3)
    assert st["gt_cond"]["value"] == pytest.approx(1 / 3)
    assert st["ge_uncond"]["value"] == pytest.approx(3 / 4)


@needs_manifest
def test_load_scores_median_and_slot_check(tmp_path):
    man = A.load_manifest(MANIFEST)
    calls = C.calls_for("ENTAIL_MED3", man["batches"])
    rng = np.random.default_rng(0)
    truth: dict[tuple[str, str], list[int]] = {}
    rows = []
    for c in calls:
        if c["rot"] == 2 and c["batch_id"] == "PROP_000":
            continue  # PROP_000 has only 2/3 rotations
        for slot, pid in enumerate(c["probe_ids"], 1):
            s = int(rng.integers(0, 6))
            truth.setdefault((c["condition"], pid), []).append(s)
            p = man["byid"][pid]
            rows.append([c["call_id"], slot, pid, p["kind"], p["task"], p["item"] or "", p["level"], s])
    f = tmp_path / "s.csv"
    with f.open("w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(C.CSV_COLUMNS)
        w.writerows(rows)
    L = A.load_scores(f, man, "ENTAIL_MED3")
    n0 = len(man["batch_map"]["PROP_000"]["probe_ids"])
    assert L["rot_counts"] == {"3/3": 414 - n0, "2/3": n0, "1/3": 0, "0/3": 0}
    for k, v in truth.items():
        assert L["agg"][k] == A.median_score(v)
    rows[0][1] = 2  # wrong slot
    with f.open("w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(C.CSV_COLUMNS)
        w.writerows(rows)
    with pytest.raises(ValueError):
        A.load_scores(f, man, "ENTAIL_MED3")


@needs_lfs
def test_baselines_match_exp07_and_prereg():
    exp07_sum = json.loads(A.EXP07_SUMMARY.read_text())
    base = A.baselines(A.exp07.load_items_verified(), exp07_sum)
    assert base["max_diff"] <= 1e-9
    assert base["const"]["rps"]["value"] == pytest.approx(0.173910, abs=5e-6)
    assert len(base["train"]) == 30 and len(base["held"]) == 45
