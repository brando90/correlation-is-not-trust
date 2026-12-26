"""Synthetic controls only. No Experiment 44 judge predictions are opened here."""
import importlib.util
import json
from pathlib import Path
import shutil

import numpy as np
import pytest

spec = importlib.util.spec_from_file_location("analyze44", Path(__file__).with_name("analyze44.py"))
a = importlib.util.module_from_spec(spec)
spec.loader.exec_module(a)


def rec(key, cell):
    h = a.digest((key + ("000" if cell == "rep" else cell)).encode())
    return dict(key=key, cell=cell, n=10, logits=[0, 1, 2, 3, 4] if cell in a.RATINGS else [0, 1], sha=h)


def encode(rows):
    return "".join(json.dumps(r) + "\n" for r in rows)


@pytest.mark.parametrize("corruption", ["missing", "duplicate", "unknown", "wrong_cell", "nan", "short",
                                        "bool", "negative_n", "hash_reuse", "hash_changed", "n_changed"])
def test_validator(tmp_path, corruption):
    labels = [dict(key="a", fold="dev"), dict(key="b", fold="test")]
    records = [rec("a", c) for c in a.RATINGS] + [rec("b", c) for c in (*a.RATINGS, *a.CELLS, "rep")]
    p = tmp_path / "synthetic.jsonl"
    p.write_text(encode(reversed(records)))
    assert a.load_panel(p, labels)["audit"]["distinct_inputs"] == 12
    if corruption == "missing":
        records.pop()
    elif corruption == "duplicate":
        records[1] = records[0]
    elif corruption == "unknown":
        records[1]["key"] = "z"
    elif corruption == "wrong_cell":
        records[0]["cell"] = "000"
    elif corruption == "nan":
        records[0]["logits"][1] = float("nan")
    elif corruption == "short":
        records[0]["logits"].pop()
    elif corruption == "bool":
        records[-1]["logits"][0] = True
    elif corruption == "negative_n":
        records[3]["n"] = -1
    elif corruption == "hash_reuse":
        records[3]["sha"] = records[2]["sha"]
    elif corruption == "hash_changed":
        records[-1]["sha"] = "e" * 64
    else:
        records[-1]["n"] += 1
    p.write_text(encode(records))
    with pytest.raises(ValueError):
        a.load_panel(p, labels)


def synthetic(z, repeat=None):
    # Two prompts. First score ties, length favors response 1. Second score favors response 1.
    rating = np.zeros((2, 2, 5))
    rating[1, 0, 4] = 2
    logits = np.array([z, z], dtype=float)
    return a.metrics(rating, logits, logits[:, 0] if repeat is None else repeat,
                     np.array([True, False]), np.array([[9, 1], [2, 3]]),
                     np.array([[4, 5], [8, 9]]), np.tile([10, 20], (8, 1)).T)


def test_bias_and_ties():
    d = synthetic([[0, 0]] * 8)
    assert d["b"].tolist() == [0., 0.]  # first logit wins exact ties
    for k in ("switch_label", "switch_position"):
        assert d[k].tolist() == [1., 1.]
    assert d["switch_instruction"].sum() == 0
    assert d["two_000"].sum() == d["two_110"].sum() == 0
    assert d["two_010"].sum() == d["two_100"].sum() == 2
    assert d["scores"].tolist() == [0.5, 0.]
    assert d["expected_rating"].tolist() == [0.5, 0.]
    assert d["margin_position"].tolist() == d["margin_label"].tolist() == [.5, .5]
    assert d["logit_tie_share"].sum() == 2


def test_identity_mapping_control_and_repeat():
    # Always prefer response 2. B denotes response 2 in layouts 00x and 11x.
    z = [[0, 1], [0, 1], [1, 0], [1, 0], [1, 0], [1, 0], [0, 1], [0, 1]]
    d = synthetic(z, repeat=np.array([[1, 0], [0, 1]]))
    assert d["two"].tolist() == [1, 1]
    assert d["b"].tolist() == [.5, .5]
    assert d["excess_label"].tolist() == [-1., 0.]
    assert d["switch_position"].sum() == d["switch_instruction"].sum() == 0
    assert d["margin_label"].tolist() == d["direct"].tolist() == [0., 1.]


def test_opposed_margins_and_matched_randomization():
    # B always wins. Larger margins in 00x/11x mean label averaging favors answer 2.
    d = synthetic([[0, 3], [0, 3], [0, 1], [0, 1], [0, 1], [0, 1], [0, 3], [0, 3]])
    assert d["margin_label"].tolist() == [0., 1.]
    assert d["vote_label"].tolist() == d["direct"].tolist() == [.5, .5]
    r = a.aggregates(d, np.array([[1, 1], [0, 2], [2, 0]]))
    assert r["calls_uniform_budget"].tolist() == r["calls_compare_ties"].tolist() == [2.5, 2, 3]
    assert r["tokens_compare_ties"].tolist() == [18., 17., 19.]
    assert r["tokens_uniform_budget"].tolist() == [20.5, 17., 19.]
    assert r["uniform_budget"].tolist() == [.5, 0., .5]
    assert r["compare_ties_minus_uniform_budget"].tolist() == [-.25, 0., 0.]


def test_strict_thresholds_and_bonferroni():
    raw = np.r_[.3, np.arange(1001) / 1000]
    marginal, simultaneous = a.summarize(dict(excess_label=raw, gain_rps=raw))
    assert np.allclose(marginal["gain_rps"], [.3, .025, .975])
    assert np.allclose(simultaneous["gain_rps"], [.025 / 6, 1 - .025 / 6])
    families = {f: dict(simultaneous95=dict(excess_label=[.11, .2])) for f in a.FAMILIES}
    assert a.decide(families) == "SUPPORTED"
    for interval, expected in (([.1, .2], "UNRESOLVED"), ([.05, .1], "UNRESOLVED"),
                               ([.01, .0999], "CONTRADICTED")):
        families["phi"]["simultaneous95"]["excess_label"] = interval
        assert a.decide(families) == expected


def test_complete_synthetic_replay(tmp_path, monkeypatch):
    # Use only the frozen public labels to verify the complete input interface.
    source = next(a.EXPS.glob("44_*/results/labels.csv"))
    shutil.copy(source, tmp_path / "labels.csv")
    requests = []
    for r in a.labels(tmp_path):
        cells = a.RATINGS if r["fold"] == "dev" else (*a.RATINGS, *a.CELLS, "rep")
        requests.extend(rec(r["key"], c) for c in cells)
    for f in a.FAMILIES:
        (tmp_path / (f + ".jsonl")).write_text(encode(requests))
    monkeypatch.setattr(a, "DRAWS", 100)
    monkeypatch.setattr(a, "REFITS", 3)
    report = a.evaluate(tmp_path)
    json.dumps(report, allow_nan=False)
    assert report["verdict"] == "SUPPORTED"
    for name in a.FAMILIES:
        r = report["families"][name]
        assert r["audit"]["calls"] == 2328 and r["audit"]["distinct_inputs"] == 2128
        assert r["test_policy_cost"]["compare_ties"]["calls"] == 600
        assert r["ties"] == 200 and r["exact_repeat95"][1] == pytest.approx(1 - .025 ** .005)
        assert r["simultaneous95"]["excess_label"] == [1., 1.]
        assert len(report["refit_gain_rps"][name]["development_only95"]) == 2
    bad = tmp_path / "phi.jsonl"
    bad.write_text(encode(requests[:-1]))
    monkeypatch.setattr(a, "calibration", lambda: pytest.fail("Incomplete panel scored"))
    with pytest.raises(ValueError, match="incomplete"):
        a.evaluate(tmp_path)
