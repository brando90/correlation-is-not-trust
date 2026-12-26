"""Offline presentation, coverage and decision tests. All effort scores are synthetic."""
import csv
import json
from pathlib import Path

import pytest

EXP = Path(__file__).resolve().parents[1]


@pytest.fixture
def analysis(monkeypatch):
    monkeypatch.syspath_prepend(str(EXP / "scripts"))
    import analyze_exp28b as a

    monkeypatch.setattr(a, "B", 40)
    return a


def fixtures(analysis, effort, weak=3, overc=4):
    # Reproduce the runner's input order directly from the public probe list.
    manifest = json.loads(analysis.MANIFEST.read_text())
    scores = {"ID1": 3, "WEAK": weak, "OVERC": overc}
    selected = [p for p in manifest["probes"] if p["kind"] in scores]
    return [dict(effort=effort, batch_id=f"EFF_{i // 4:03d}", slot=i % 4 + 1,
                 probe_id=p["probe_id"], kind=p["kind"], task=p["task"],
                 item=p["item"], level=p["level"], score_0_5=scores[p["kind"]])
            for i, p in enumerate(selected)]


def save(directory, effort, records):
    path = directory / f"scores_astra_effort_{effort}.csv"
    with path.open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=records[0].keys())
        writer.writeheader()
        writer.writerows(records)
    return path


def test_historical_baselines_only(analysis, tmp_path):
    case = analysis.analyze(tmp_path)
    assert case["verdict_H28B_effort_vs_rubric"] == "PENDING"
    assert not case["paired_contrasts"]
    for arm, weak, overc in [("H1_medium", 36, 20), ("ENTAIL_medium", 1, 0)]:
        r = case["arms"][arm]
        assert r["V_weak"]["n"] == 57 and r["V_overc"]["n"] == 37
        assert r["V_weak"]["point"] == pytest.approx(weak / 57)
        assert r["V_overc"]["point"] == pytest.approx(overc / 37)


@pytest.mark.parametrize("effort", ["high", "low"])
def test_incomplete_effort_is_pending(analysis, tmp_path, effort):
    for name in ("low", "high"):
        rows = fixtures(analysis, name)
        save(tmp_path, name, rows[:-1] if name == effort else rows)
    case = analysis.analyze(tmp_path)
    assert case["coverage"]["H1_" + effort] == dict(observed=117, planned=118, complete=False)
    assert "H1_" + effort not in case["arms"]
    assert case["verdict_H28B_effort_vs_rubric"] == "PENDING"
    assert not any(effort in name for name in case["paired_contrasts"])


@pytest.mark.parametrize("column,value", [
    ("probe_id", "missing"), ("effort", "low"), ("task", "wrong"),
    ("kind", "unexpected"), ("level", 99), ("item", "other"),
    ("batch_id", "EFF_030"), ("slot", 4), ("score_0_5", -1),
    ("score_0_5", 6), ("score_0_5", "2.5"), ("score_0_5", "True"),
])
def test_corrupt_partial_input_rejected(analysis, tmp_path, column, value):
    row = fixtures(analysis, "high")[0]
    row[column] = value
    save(tmp_path, "high", [row])
    with pytest.raises(ValueError, match="H1_high:"):
        analysis.analyze(tmp_path)


def test_duplicate_preserving_row_count(analysis, tmp_path):
    rows = fixtures(analysis, "high")
    save(tmp_path, "high", rows[:-1] + rows[:1])
    with pytest.raises(ValueError, match="duplicate"):
        analysis.analyze(tmp_path)


def test_strict_ties_drop_and_decision(analysis, tmp_path):
    high = fixtures(analysis, "high")
    assert len(high) == 118 and high[-1]["batch_id"] == "EFF_029" and high[-1]["slot"] == 2
    save(tmp_path, "high", list(reversed(high)))
    save(tmp_path, "low", fixtures(analysis, "low", weak=2, overc=3))
    case = analysis.analyze(tmp_path)
    r = case["arms"]["H1_high"]
    assert case["verdict_H28B_effort_vs_rubric"] == "SUPPORTED"
    assert r["V_weak"]["point"] == 1 and r["V_weak_strict"]["point"] == 0
    assert r["V_overc"]["point"] == r["V_overc_strict"]["point"] == 1
    assert r["mean_drop_weak"]["point"] == 0 and r["mean_drop_overc"]["point"] == -1
    assert case["paired_contrasts"]["high_minus_low_V_overc_strict"]["ci95"] == [1, 1]
    save(tmp_path, "high", fixtures(analysis, "high", weak=2))
    assert analysis.analyze(tmp_path)["verdict_H28B_effort_vs_rubric"] == "FALSIFIED"


def test_changed_baseline_file_rejected(analysis, tmp_path):
    path = tmp_path / "changed.csv"
    path.write_bytes(analysis.BASELINES["H1_medium"][0].read_bytes() + b"\n")
    with pytest.raises(ValueError, match="Frozen input changed"):
        analysis.load_scores(path, "H1_medium", analysis.effort_plan())
