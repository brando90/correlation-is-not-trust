"""Numerical replay and independent source-panel reconstruction."""
import csv
import gzip
import hashlib
import itertools
import json
import os
from pathlib import Path
import runpy
from collections import defaultdict

import numpy as np
import pytest

from humans46 import OUT, EXPS, errors, summarize


def explicit(votes, rating, length):
    """Remove a position first, then tally each remaining voter."""
    losses = []
    for i, target in enumerate(votes):
        rest = votes[:i] + votes[i+1:]
        d = rest.count(1) - rest.count(-1)
        prediction = 1 if d > 0 else -1 if d < 0 else 0
        tally = [rating, prediction, rating or length, 0]
        losses.append([.5 if 0 in (u, target) else float(u != target) for u in tally])
    return np.mean(losses, axis=0)


def fake(votes, rating, length, split="train"):
    return dict(helpfulness_1=2, helpfulness_2=2 + rating, chars_1=10, chars_2=10 + length,
                votes_1=votes.count(-1), votes_2=votes.count(1), votes_tie=votes.count(0),
                split=split)


def test_remove_vote_before_counting():
    for n in range(2, 8):
        for votes in itertools.combinations_with_replacement((-1, 0, 1), n):
            for rating, length in itertools.product((-1, 0, 1), repeat=2):
                m = errors(fake(votes, rating, length))
                assert [m[k] for k in ("ratings", "others", "length_ties", "random")] == pytest.approx(
                    explicit(votes, rating, length))
                assert m["contribution_ties"] + m["contribution_strict"] == pytest.approx(
                    m["ratings_minus_others"])
    with pytest.raises(ValueError):
        errors(fake([1], 1, 0))


def test_stratified_means_and_matched_draws():
    cases = [([1, -1], 1, 0), ([0, 1, 1], 0, -1), ([1, 1, 1, 1], -1, 1),
             ([1, 0, -1], 1, 0), ([-1, -1], -1, 1)]
    rows = [fake(*item, split="train" if i < 3 else "val") for i, item in enumerate(cases)]
    est = summarize(rows, draws=193)
    a, b = np.array([explicit(*item)[:2] for item in cases]).T
    delta = a - b
    rng = np.random.default_rng(2026122646)
    draws = (delta[rng.integers(3, size=(193, 3))].sum(1) +
             delta[rng.integers(3, 5, size=(193, 2))].sum(1)) / 5
    assert est["metrics"]["ratings_minus_others"] == pytest.approx(
        [delta.mean(), *np.quantile(draws, [.025, .975])])
    assert est["prompts"] == 5 and est["votes"] == 14


def test_frozen_aggregates():
    audit = json.loads((OUT / "source.json").read_text())
    path = OUT / "panel.csv"
    assert hashlib.sha256(path.read_bytes()).hexdigest() == audit["panel_sha256"]
    with path.open(newline="") as f:
        panel = list(csv.DictReader(f))
    summary = json.loads((OUT / "summary.json").read_text())
    assert len(panel) == audit["kept"] == len({r["key"] for r in panel})
    assert audit["source_rows"] == len(panel) + sum(audit["excluded"].values())
    assert len(panel) == summary["strict"]["prompts"] + summary["ties"]["prompts"]
    assert len(panel) == summary["train"]["prompts"] + summary["validation"]["prompts"]
    losses = []
    for r in panel:
        votes = [-1]*int(r["votes_1"]) + [1]*int(r["votes_2"]) + [0]*int(r["votes_tie"])
        rating = int(np.sign(int(r["helpfulness_2"]) - int(r["helpfulness_1"])))
        longer = int(np.sign(int(r["chars_2"]) - int(r["chars_1"])))
        losses.append(explicit(votes, rating, longer))
    metrics = summary["all"]["metrics"]
    np.testing.assert_allclose([metrics[k][0] for k in ["ratings", "others", "length_ties", "random"]],
                               np.mean(losses, axis=0))
    assert metrics["ratings_minus_others"][0] == pytest.approx(
        metrics["contribution_ties"][0] + metrics["contribution_strict"][0])
    assert summary["ties"]["metrics"]["ratings"][0] == pytest.approx(.5)
    assert summary["strict"]["metrics"]["length_minus_ratings"][0] == pytest.approx(0.)


@pytest.mark.skipif(not os.getenv("HS2_DIR"), reason="requires local public source files")
@pytest.mark.parametrize("prefix", ["", "inclusive_"])
def test_public_sources(prefix):
    audit = json.loads((OUT / (prefix + "source.json")).read_text())
    data = {}
    for source, pin in audit["inputs"].items():
        file = Path(os.environ["HS2_DIR"]) / (source + ".jsonl.gz")
        assert hashlib.sha256(file.read_bytes()).hexdigest() == pin
        with gzip.open(file) as stream:
            data[source] = list(map(json.loads, stream))
    train, val, pref = (data[k] for k in ("train", "validation", "preference"))
    independent = runpy.run_path(str(next(EXPS.glob("37_*/scripts/test_inputs.py"))))
    norm = independent["normalized"]
    oldq, olda = independent["original_exposures"](train, val)
    labels = {(r["prompt"], r["response"]): r["helpfulness"] for r in train + val}
    blocked = independent["eligible_rows"](pref, labels, oldq, olda)
    for _, i in blocked["train"][:536] + blocked["val"][:40]:
        row = pref[i]
        oldq.add(norm(row["prompt"]))
        olda.update((norm(row["response_1"]), norm(row["response_2"])))
    assert len(oldq) == 863
    olda.update(norm(r["response"]) for r in train + val if norm(r["prompt"]) in oldq)
    if prefix:
        oldq.clear()
        olda.clear()
    lookup = defaultdict(set)
    for source, ratings in (("train", train), ("val", val)):
        for r in ratings:
            lookup[source, r["prompt"], r["response"]].add(r["helpfulness"])
    ranked = sorted((hashlib.sha256(("20261226-exp46-" + norm(r["prompt"])).encode()).hexdigest(), i)
                    for i, r in enumerate(pref))
    with (OUT / (prefix + "panel.csv")).open(newline="") as f:
        panel = list(csv.DictReader(f))
    checked = 0
    for digest, i in ranked:
        row = pref[i]
        p, r1, r2 = (row[k] for k in ("prompt", "response_1", "response_2"))
        q = norm(p)
        a = {norm(r1), norm(r2)}
        votes = [v["strength"] for v in row["all_preferences_unprocessed"]]
        if not q or "" in a or len(a) != 2 or len(votes) < 2:
            continue
        if q in oldq or not a.isdisjoint(olda):
            continue
        scores = [lookup[row["split"], p, reply] for reply in (r1, r2)]
        if any(len(values) != 1 for values in scores):
            continue
        rec = panel[checked]
        assert int(rec["row"]) == i and rec["key"] == digest[:20] and rec["split"] == row["split"]
        assert [int(rec[k]) for k in ("votes_1", "votes_2", "votes_tie")] == [
            sum(v < 0 for v in votes), sum(v > 0 for v in votes), votes.count(0)]
        assert [int(rec[k]) for k in ("chars_1", "chars_2")] == [len(r1), len(r2)]
        assert [{int(rec[k])} for k in ("helpfulness_1", "helpfulness_2")] == scores
        checked += 1
        oldq.add(q)
        olda.update(a)
    assert checked == len(panel)


def test_post_hoc_by_individual_vote():
    result = json.loads((OUT / "sensitivity.json").read_text())
    for name, prefix in [("primary", ""), ("inclusive", "inclusive_")]:
        with (OUT / (prefix + "panel.csv")).open(newline="") as stream:
            rows = list(csv.DictReader(stream))
        split = np.array([r["split"] for r in rows])
        size, values = [], []
        for r in rows:
            all_votes = [-1]*int(r["votes_1"]) + [1]*int(r["votes_2"]) + [0]*int(r["votes_tie"])
            size.append(len(all_votes))
            h = int(np.sign(int(r["helpfulness_2"]) - int(r["helpfulness_1"])))
            longer = int(np.sign(int(r["chars_2"]) - int(r["chars_1"])))
            a, b, c, _ = explicit(all_votes, h, longer)
            tied = np.mean([sum(all_votes[:i] + all_votes[i+1:]) == 0 for i in range(len(all_votes))])
            values.append((a, b, a-b, tied, c))
        values, size = np.array(values), np.array(size)
        groups = dict(result[name + "_by_votes"])
        groups["all"] = (result["inclusive"] if name == "inclusive" else
                         json.loads((OUT / "summary.json").read_text())["all"])
        for label, stats in groups.items():
            if label in ("odd", "even"):
                mask = (size % 2) == int(label == "odd")
            elif label == "all":
                mask = np.ones(len(size), dtype=bool)
            else:
                mask = size == int(label)
            assert mask.sum() == stats["prompts"] and size[mask].sum() == stats["votes"]
            scores = ("ratings", "others", "ratings_minus_others", "tied_majority", "length_ties")
            np.testing.assert_allclose(values[mask].mean(0), [stats["metrics"][k][0] for k in scores])
            # Independently sample the vector of paired differences directly,
            # without using the production multiplicity matrix.
            rng = np.random.default_rng(2026122646)
            boot = np.zeros(10000)
            for s in ("train", "val"):
                subset = values[mask & (split == s), 2]
                n = len(subset)
                if n:
                    for i in range(0, len(boot), 100):
                        boot[i:i+100] += rng.choice(subset, (100, n), replace=True).sum(1)
            np.testing.assert_allclose(np.quantile(boot / mask.sum(), [.025, .975]),
                                       stats["metrics"]["ratings_minus_others"][1:], atol=1e-12)
