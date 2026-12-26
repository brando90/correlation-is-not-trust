"""Check the count decomposition and the assumptions behind the proposed tail bounds."""
import importlib.util
from itertools import product
from math import comb, prod
from pathlib import Path

import pytest

spec = importlib.util.spec_from_file_location("selection46", Path(__file__).with_name("selection46.py"))
a = importlib.util.module_from_spec(spec)
spec.loader.exec_module(a)
HERE = Path(__file__).resolve().parents[1]
EXPS = HERE.parent if HERE.parent.name == "experiments" else Path.cwd() / "experiments"


def test_loo_algebra_against_literal_vote_deletion():
    for n in range(2, 12):
        for v in range(n + 1):
            votes = [-1] * (n - v) + [1] * v
            for direction in (-1, 0, 1):
                rate, loss = 0, 0
                for i, vote in enumerate(votes):
                    rest = sum(votes[:i] + votes[i + 1:])
                    rate += .5 if not direction else int(direction != vote)
                    loss += .5 if rest == 0 else int(rest * vote < 0)
                x, y = a.losses(1, 1 + direction, n - v, v)
                assert (x, y) == (rate / n, loss / n)
                if abs(n - 2 * v) <= 1:
                    assert x <= y
                else:
                    assert x >= y


def test_selection_counts():
    root, = EXPS.glob("46_*/results")
    report = a.evaluate(root)
    p, q, removed = (report[k] for k in ("primary", "inclusive", "inclusive_only"))
    assert p["all"]["votes"] == 27701 and p["all"]["prompts"] == 8206
    assert p["all"]["patterns"]["2:2"] == 89
    assert p["strict_two_one_agree"] == 493 and p["strict_two_one"] == 564
    assert p["lower_ties_three"]["patterns"]["3:0"] == 110
    assert p["lower_ties_three"]["prompts"] == 606
    assert q["tied_five"]["patterns"]["3:2"] == 288 and q["tied_five"]["prompts"] == 406
    assert removed["lower_ties_three"]["patterns"]["3:0"] == 43
    assert removed["lower_ties_three"]["prompts"] == 53
    assert removed["lower_ties_two"]["patterns"] == {"2:0": 43}
    for r in (p, q, removed):
        assert sum(v["contribution"] for v in r["by_vote_gap"].values()) == pytest.approx(
            r["all"]["rating_minus_others"])


def test_independence_does_not_imply_identical_rates():
    # Independent voters with distinct Bernoulli probabilities. No ratings or vote reuse.
    for ps in ([.99, .99, .01], [.99, .99, .99, .01, .01]):
        probabilities = {}
        for y in product((0, 1), repeat=len(ps)):
            p = prod(rate if vote else 1 - rate for rate, vote in zip(ps, y))
            count = sum(y)
            probabilities[count] = probabilities.get(count, 0.) + p
        if len(ps) == 3:
            assert probabilities[0] + probabilities[3] < .25
        else:
            assert probabilities[2] + probabilities[3] > .625
        assert sum(p * a.losses(1, 1, len(ps) - k, k)[1] for k, p in probabilities.items()) > .5


def test_iid_fair_before_selection():
    # Exact binomial probabilities under fair iid voting, then selection based on split.
    # Retain a fraction of one category, or all of the other category.
    for n, event, target in [(3, (0, 3), 110 / 606), (5, (2, 3), 288 / 406)]:
        base = sum(comb(n, k) for k in event) / 2 ** n
        rel = (target / (1 - target)) / (base / (1 - base))
        keep_event, keep_other = min(rel, 1.), min(1 / rel, 1.)
        selected = base * keep_event / (base * keep_event + (1 - base) * keep_other)
        assert selected == pytest.approx(target)
