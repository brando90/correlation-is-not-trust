"""Independent deletion, enumeration and direct-index bootstrap checks for Experiment 51."""
import csv
from functools import lru_cache
import importlib.util
from itertools import permutations, product
import json
import os
from pathlib import Path

import numpy as np
import pytest

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent / "results" if HERE.name == "scripts" else HERE


def load(name):
    spec = importlib.util.spec_from_file_location(name, HERE / (name + ".py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


a = load("analyze51")


@lru_cache(maxsize=None)
def brute(x, y, neg):
    # Every distinct assignment to indexed targets is represented. Removing
    # one member explicitly leaves the sum of all the other assigned ratings.
    n = len(x)
    def remaining(values):
        return np.array([[sum(p[:j] + p[j+1:]) for j in range(n)] for p in set(permutations(values))])
    first, second = remaining(x), remaining(y)
    votes = np.array([-1] * neg + [1] * (n - neg))
    gap = second[None, :, :] - first[:, None, :]
    loss = np.where(gap == 0, .5, (gap * votes < 0)).mean(axis=2)
    return loss.min(), loss.max()


def test_small_and_degenerate_cases():
    for n in range(2, 5):
        values = [tuple(sorted(setup)) for setup in product((0, 2, 4), repeat=n)]
        for x, y in product(set(values), repeat=2):
            for neg in range(n + 1):
                assert a.extrema(x, y, neg) == brute(x, y, neg)
    # Per-target minima cannot be combined unless one assignment achieves all of them.
    assert a.extrema((0, 4), (2, 2), 2) == (.5, .5)
    for bad in [((2,), (2,), 1), ((2, 3), (2,), 1), ((2, 3), (1, 1), 3)]:
        with pytest.raises(ValueError):
            a.extrema(*bad)


def test_strict_verdict_thresholds():
    for best, worst, expected, positive in [
        ([-.2, -.3, -.1], [-.1, -.2, -.01], "SUPPORTED", False),
        ([-.2, -.3, -.1], [-.1, -.2, 0.], "UNRESOLVED", False),
        ([-.2, -.3, -.1], [.1, 0., .2], "UNRESOLVED", False),
        ([-.2, -.3, -.1], [.1, .01, .2], "CONTRADICTED", False),
        ([.1, .01, .2], [.2, .1, .3], "CONTRADICTED", True),
    ]:
        result = a.verdict(best, worst)
        assert result["hypothesis"] == expected and result["best_lower_positive"] == positive
        assert result["outer95"] == [best[1], worst[2]]


def test_numeric_coverage_and_invalid_sha(tmp_path):
    path = ROOT / "ratings51.csv"
    other = tmp_path / "altered.csv"
    other.write_bytes(path.read_bytes() + b"\n")
    with pytest.raises(ValueError):
        a.read(other)
    row = next(r for r in a.read(path) if len(a.expand(r, 1)) == len(a.expand(r, 2)) == r["votes_1"] + r["votes_2"])
    demo = [row, dict(row, status_1=1), dict(row, status_2=2), dict(row, votes_1=0, votes_2=1),
            dict(row, votes_2=row["votes_2"] + 1)]
    audit, _, _ = a.eligible(demo)
    assert audit["included"] == 1 and set(audit["excluded"].values()) == {1}


def reference(row):
    def ratings(j):
        return tuple(v for v in range(5) for _ in range(int(row[f"count_{j}_{v}"])))
    x, y = ratings(1), ratings(2)
    votes = [-1] * int(row["votes_1"]) + [1] * int(row["votes_2"])
    if len(x) != len(y) or len(x) != len(votes):
        return None
    best, worst = brute(x, y, votes.count(-1))
    assert (best, worst) == a.extrema(x, y, votes.count(-1))
    costs = []
    for i, vote in enumerate(votes):
        decisions = [sum(votes[:i] + votes[i+1:]), int(row["published_2"]) - int(row["published_1"]),
                     sum(y) - sum(x)]
        costs.append([.5 if d == 0 else float(vote * d < 0) for d in decisions])
    majority, original, full = np.mean(costs, axis=0)
    return (majority, original, full, best, worst, original - majority,
            full - majority, best - majority, worst - majority)


def test_all_assignments_and_every_saved_interval():
    # Full independent replay from the numerical export. Convert the losses to
    # integer units 1/120 before resampling (n = 2..6 including half costs).
    with (ROOT / "ratings51.csv").open() as f:
        pairs = [(r, reference(r)) for r in csv.DictReader(f)]
    saved = json.loads((ROOT / "summary51.json").read_bytes())
    for name, expected in [("primary", (7523, 25501, 7233, 290)),
                           ("inclusive_descriptive", (8202, 27911, 7802, 400))]:
        selected = [(r, score) for r, score in pairs if score and (name != "primary" or int(r["primary"]))]
        all_scores = np.array([s for _, s in selected])
        sizes = [sum(int(r["validation"]) == i for r, _ in selected) for i in (0, 1)]
        vote_n = sum(int(r["votes_1"]) + int(r["votes_2"]) for r, _ in selected)
        assert (len(selected), vote_n, *sizes) == expected
        checked = saved[name]
        assert [checked["counts"][k] for k in ("included", "votes", "train", "validation")] == list(expected)
        rng = np.random.default_rng(2026122653)
        draws = np.zeros((20000, len(a.COLUMNS)), dtype=np.int64)
        for i, count in enumerate(sizes):
            group = np.array([s for r, s in selected if int(r["validation"]) == i])
            scaled = np.rint(120 * group).astype(np.int16)
            np.testing.assert_allclose(group, scaled / 120, atol=1e-12)
            for start in range(0, 20000, 100):
                draws[start:start+100] += scaled[rng.integers(count, size=(100, count))].sum(axis=1)
        bounds = np.quantile(draws / (120 * len(selected)), [.025, .975], axis=0)
        target = np.column_stack([checked["metrics"][k] for k in a.COLUMNS])
        np.testing.assert_allclose(np.vstack([all_scores.mean(0), bounds]), target, atol=1e-12, rtol=0.)
        assert checked["outer95"] == [target[1, -2], target[2, -1]]
        assert checked["hypothesis"] == "CONTRADICTED" and checked["point_sign_unidentified"]


@pytest.mark.skipif(not os.environ.get("HS2_DIR"), reason="Set HS2_DIR for offline exact join")
def test_sources():
    builder = load("build51")
    exps = HERE.parents[1] if HERE.name == "scripts" else Path.cwd() / "experiments"
    prev, = exps.glob("46_*/results")
    data, status = builder.build(Path(os.environ["HS2_DIR"]), prev)
    assert data == (ROOT / "ratings51.csv").read_bytes()
    assert status == {"unique_split": 21362, "no_source_membership": 2290}
    assert builder.histogram(set())[0] == 1
    assert builder.histogram({(1, 2), (2, 2)})[0] == 2
