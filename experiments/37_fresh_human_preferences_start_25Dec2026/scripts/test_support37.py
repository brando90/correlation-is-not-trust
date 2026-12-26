"""Independent checks on ordinal support, constants, predictions and paired draws."""
import csv

import numpy as np
import pytest
from scipy.optimize import minimize
from scipy.special import expit

from support37 import OUT, constants, evaluate, fit_predict, prompt_losses


def test_scale_and_impossible_mass():
    # Worst possible 0 versus 3 mistakes have RPS 1 on the 0..3 scale.
    y = np.array([[0, 3]])
    p = np.eye(4)[[3, 0]]
    np.testing.assert_allclose(prompt_losses(p, y)[0], [1])
    np.testing.assert_allclose(prompt_losses(np.c_[p, np.zeros(2)], y)[0], [.75])
    # Giving 20% mass to an impossible class costs -log(.8) on either label.
    q = np.c_[.8 * np.eye(4)[y.ravel()], [.2, .2]]
    rps, ce = prompt_losses(q, y)
    np.testing.assert_allclose(ce, [-np.log(.8)])
    np.testing.assert_allclose(rps, [.04 * (4 + 1) / 8])
    train = np.array([[0, 0], [0, 1]])
    raw, smoothed = constants(train, y, 4)
    np.testing.assert_allclose(raw, [(.25**2 + .75**2 + 1 + 1) / 6])
    np.testing.assert_allclose(smoothed, [-.5 * np.log(3.5 * .5 / 6**2)])


def test_slope_bound_and_support():
    x = np.arange(32).reshape(-1, 2)
    y = np.repeat([3, 2, 1, 0], 8).reshape(-1, 2)
    p = fit_predict(x, y, x, 4)
    np.testing.assert_allclose(p, np.tile(p[:1], (len(p), 1)), atol=2e-7)
    with pytest.raises(ValueError):
        fit_predict(x, y + 1, x, 4)


def reference(x, y, test, k):
    """Second fit via finite differences and positive exponentiated cutpoint gaps."""
    center, sd = x.mean(), x.std()

    def forecast(b, values):
        cuts = np.cumsum(np.r_[b[0], np.exp(b[1:-1]) + 1e-6])
        f = expit(cuts - b[-1] * (values.reshape(-1, 1) - center) / sd)
        return np.diff(np.c_[np.zeros(len(f)), f, np.ones(len(f))]), cuts

    def objective(b):
        p, cuts = forecast(b, x)
        nll = -np.log(p[np.arange(y.size), y.ravel()]).mean()
        return nll + .01 * (np.sum(cuts**2) + b[-1]**2)

    result = minimize(objective, np.r_[-1., np.zeros(k - 2), .3], method="L-BFGS-B",
                      bounds=[(None, None)] * (k - 1) + [(0, None)],
                      options={"ftol": 1e-14, "gtol": 1e-8})
    assert result.success
    return forecast(result.x, test)[0]


def test_panel_from_independent_fit():
    path = OUT / "panel.csv"
    actual = evaluate(path)
    with path.open(newline="") as stream:
        panel = list(csv.DictReader(stream))
    assert len(panel) == 264
    assert [r["fold"] for r in panel] == ["dev"] * 64 + ["test"] * 160 + ["validation"] * 40
    y = np.array([[int(r["rating_1"]), int(r["rating_2"])] for r in panel])
    assert actual["dev_counts"] == [13, 26, 33, 56, 0]
    assert actual["test_counts"] == [51, 82, 88, 179, 0]
    truth = y[64:].ravel()
    rng = np.random.default_rng(20261225)
    draws = np.column_stack([rng.multinomial(n, [1/n] * n, size=10000) for n in (160, 40)])

    def check(name, vector):
        pair = (vector[::2] + vector[1::2]) / 2
        boot = draws @ pair / 200
        expected = [pair.mean(), *np.quantile(boot, [.025, .975])]
        np.testing.assert_allclose(report["pooled"][name], expected, rtol=0, atol=4e-6)

    for k, key in [(4, "sensitivity_4"), (5, "registered_5")]:
        report = actual[key]
        assert report["dev_pick"] == "qwen"
        assert report["thresholds"] == k - 1
        frequency = np.bincount(y[:64].ravel(), minlength=k)
        constant_ce = -np.log((frequency[truth] + .5) / (128 + k / 2))
        empirical = np.tile(frequency / 128, (400, 1))

        def cumulative_cost(prob):
            return sum((prob[:, :t].sum(1) - (truth < t)) ** 2 for t in range(1, k))

        base = cumulative_cost(empirical)
        check("constant_ce", constant_ce)
        check("constant_rps", base / (k - 1))
        for m, cols in (("qwen", ("s1", "s2")), ("reward", ("reward_1", "reward_2")),
                        ("chars", ("chars_1", "chars_2"))):
            x = np.array([[float(r[c]) for c in cols] for r in panel])
            p = reference(x[:64], y[:64], x[64:], k)
            model_ce = -np.log(p[np.arange(400), truth])
            model = cumulative_cost(p)
            check(m + "_delta_ce", model_ce - constant_ce)
            check(m + "_delta_rps", (model - base) / (k - 1))
            check(m + "_rps", model / (k - 1))
            check(m + "_ce", model_ce)
            if k == 4:
                check(m + "_rps_div4", model / 4)
                check(m + "_delta_rps_div4", (model - base) / 4)
            else:
                check(m + "_p4_mean", p[:, -1])
                check(m + "_last_threshold_rps", np.square(p[:, -1]) / 4)
                assert report["p4_max"][m] == pytest.approx(max(p[:, -1]), abs=4e-6)
                normalized = p[:, :-1] / p[:, :-1].sum(1, keepdims=True)
                check(m + "_ce_cost_vs_renormalized",
                      model_ce + np.log(normalized[np.arange(400), truth]))
