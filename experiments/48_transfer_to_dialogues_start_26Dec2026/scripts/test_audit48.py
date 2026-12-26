"""Independent scalar checks, fixed numeric examples and resampling tests for audit48."""
from collections import defaultdict
import csv
import importlib.util
import json
from pathlib import Path

import numpy as np
import pytest

spec = importlib.util.spec_from_file_location("audit48", Path(__file__).with_name("audit48.py"))
a = importlib.util.module_from_spec(spec)
spec.loader.exec_module(a)
EXPS = Path(__file__).resolve().parents[2]
if EXPS.name != "experiments":
    EXPS = Path.cwd() / "experiments"


def test_sign_changes_and_zero_denominator():
    d = {f"{i:03b}": np.zeros(2) for i in range(8)}
    # Prompt 0. Strict reversal for instruction 0 and equal signs for instruction 1.
    d["000"][0], d["010"][0], d["001"][0], d["111"][0] = 1., 2., 1., 1.
    # Prompt 1 has a zero combined margin in both instruction orders.
    d["000"][1], d["100"][1], d["011"][1] = 3., 3., 2.
    values = a.label_diagnostic(d)
    assert values["strict_opposite"].tolist() == [1, 0]
    assert values["either_zero"].tolist() == [0, 2]


def test_fallback_never_overrides_agreement_and_breaks_ties():
    test = {"000": np.array([1., -1., 0., 7., 1.]), "100": np.array([-1., 1., 0., 1., 7.])}
    results = a.fallback_diagnostic(test, np.full(5, 2), np.array([-1, 1, 0, -1, 1]))
    assert results["length_fallback"].tolist() == [0., 1., .5, 1., 0.]
    assert results["direct"].tolist() == [0., 1., .5, .5, .5]
    assert results["margin"].tolist() == [0., 1., .5, 0., 1.]
    assert results["margin_minus_fallback"].tolist() == [0., 0., 0., -1., 1.]


def test_hash_guard(tmp_path):
    path = tmp_path / "numeric.jsonl"
    path.write_bytes(b"{}\n")
    with pytest.raises(ValueError):
        a.checked(path, "a" * 64)


def test_bootstrap_matches_direct_indexing(monkeypatch):
    monkeypatch.setattr(a, "DRAWS", 1007)
    x = np.random.default_rng(1).integers(3, size=(17, 3))
    estimates = a.summarize({k: {"count": x[:, j]} for j, k in enumerate(a.JUDGES)}, 2)
    draws = np.random.default_rng(2026122650).integers(17, size=(1007, 17))
    expected = x[draws].mean(1) / 2
    for j, tag in enumerate((*a.JUDGES, "panel")):
        trial = expected[:, j] if j < 3 else expected.mean(1)
        assert estimates[tag]["denominator"] == (34 if j < 3 else 102)
        np.testing.assert_allclose(estimates[tag]["metrics"]["count"]["ci95"],
                                   np.quantile(trial, [.025, .975]))


def scalar_records(number, tag):
    folder, = EXPS.glob(f"{number}_*/results")
    with (folder / "labels.csv").open() as stream:
        rows = [r for r in csv.DictReader(stream) if r.get("fold") != "dev"]
    raw = defaultdict(dict)
    for line in (folder / f"{tag}.jsonl").read_text().splitlines():
        r = json.loads(line)
        if not r["cell"].isdigit():
            continue
        order, fields, _ = r["cell"]
        names = "BA" if fields == "1" else "AB"
        logits = dict(zip("AB", r["logits"]))
        # Assign each A/B logit to the underlying response using text and field order.
        if order == "1":
            names = names[::-1]
        raw[r["key"]][r["cell"]] = ([logits[c] for c in names], names.index(max(logits, key=logits.get)))
    for row in rows:
        yield row, raw[row["key"]]


def combined(cell, field, instruction):
    scores = [sum(cell[t + field + instruction][0][r] for t in "01") for r in (0, 1)]
    return None if scores[0] == scores[1] else scores.index(max(scores))


def test_independent_scalar_replay():
    result = a.evaluate(EXPS)
    for j, tag in enumerate(a.JUDGES):
        opposite = zero = 0
        for _, cell in scalar_records(44, tag):
            for i in "01":
                predictions = [combined(cell, f, i) for f in "01"]
                zero += None in predictions
                opposite += None not in predictions and len(set(predictions)) == 2
        stats = result["experiment44"]["results"][tag]["metrics"]
        assert stats["strict_opposite"]["total"] == opposite == (108, 106, 79)[j]
        assert stats["either_zero"]["total"] == zero == (15, 11, 138)[j]
        direct = margin = longer = 0
        for row, cell in scalar_records(48, tag):
            gold = int(row["gold"]) - 1
            def loss(which):
                return .5 if which is None else int(which != gold)
            x, y = [cell[k][1] for k in ("000", "100")]
            lengths = [int(row["chars_1"]), int(row["chars_2"])]
            by_length = None if lengths[0] == lengths[1] else lengths.index(max(lengths))
            direct += .5 * (loss(x) + loss(y))
            margin += loss(combined(cell, "0", "0"))
            longer += loss(x if x == y else by_length)
        stats = result["experiment48"]["results"][tag]["metrics"]
        assert stats["direct"]["total"] == direct
        assert stats["margin"]["total"] == margin
        assert stats["length_fallback"]["total"] == longer
    m = result["experiment48"]["results"]["panel"]["metrics"]
    assert [m[k]["total"] for k in ("direct", "margin", "length_fallback")] == [938., 866., 855.5]
    np.testing.assert_allclose(m["margin_minus_fallback"]["ci95"], [-35.5 / 2400, 57 / 2400])
