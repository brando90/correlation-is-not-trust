"""Post hoc sensitivity to the support of the aggregate helpfulness rating.

No judge calls. Fit on development prompts only. All intervals are paired
prompt bootstrap percentiles conditional on those development fits.
"""
import csv
import hashlib
import json
from pathlib import Path

import numpy as np
from scipy.optimize import minimize
from scipy.special import expit

OUT = Path(__file__).resolve().parents[1] / "results"
PANEL_SHA256 = "2641e14e411fd9ebd109a171eb528392c62ede9f7ae76dcb7ff3637682fec6f3"
SEED, DRAWS = 20261225, 10000
FEATURES = {"qwen": ("s1", "s2"), "reward": ("reward_1", "reward_2"),
            "chars": ("chars_1", "chars_2")}


def fit_predict(x, y, new, classes):
    """Common nonnegative slope, increasing cutpoints and original L2 penalty."""
    z = np.asarray(x, dtype=float).ravel()
    target = np.asarray(y).ravel()
    if classes not in (4, 5) or len(z) != len(target) or not np.all((target >= 0) & (target < classes)):
        raise ValueError("Invalid training data or support")
    mu, sd = z.mean(), z.std() or 1.0
    z = (z - mu) / sd

    def objective(par):
        # Directly differentiate each observed category probability. Its only
        # nonzero derivatives in the cutpoints are at the adjacent endpoints.
        f = expit(par[:-1] - par[-1] * z[:, None])
        slope = f * (1 - f)
        weights = np.eye(classes)[target]
        direction = weights[:, :-1] - weights[:, 1:]
        p = weights[:, -1] + np.sum(direction * f, axis=1)
        grad = -direction * slope / np.maximum(1e-15, p[:, None])
        grad[p <= 1e-15] = 0.
        gradient = np.r_[grad.mean(axis=0), -(z * grad.sum(axis=1)).mean()]
        value = -np.log(np.maximum(p, 1e-15)).mean() + .01 * (par @ par)
        return value, gradient + .02 * par

    solution = minimize(objective, np.r_[np.arange(classes - 1) - 2., .5],
                        jac=True, method="SLSQP", bounds=[(None, None)] * (classes - 1) + [(0, None)],
                        constraints={"type": "ineq", "fun": lambda b: np.diff(b[:-1]) - 1e-6},
                        options={"ftol": 1e-11, "maxiter": 500})
    if not solution.success:
        raise ArithmeticError(solution.message)
    par = solution.x
    cdf = expit(par[:-1] - par[-1] * ((np.asarray(new).ravel() - mu) / sd)[:, None])
    p = np.diff(cdf, axis=1, prepend=0., append=1.)
    if not np.all(p >= 0) or not np.allclose(p.sum(axis=1), 1):
        raise ArithmeticError("Invalid probability forecast")
    return p


def prompt_losses(p, y):
    """One row per response. Average the two response losses within prompt."""
    y = y.ravel()
    thresholds = np.arange(p.shape[1] - 1)
    error = p.cumsum(axis=1)[:, :-1] - (y[:, None] <= thresholds)
    rps = (error ** 2).mean(axis=1)
    ce = -np.log(np.maximum(1e-15, p[np.arange(len(y)), y]))
    return tuple(x.reshape(-1, 2).mean(axis=1) for x in (rps, ce))


def constants(train_y, test_y, classes):
    hist = np.bincount(train_y.ravel(), minlength=classes).astype(float)
    # Empirical frequencies for RPS, half a count per category for CE.
    raw, smooth = hist / hist.sum(), (hist + .5) / (hist.sum() + .5 * classes)
    tile = lambda v: np.broadcast_to(v, (test_y.size, classes))
    return prompt_losses(tile(raw), test_y)[0], prompt_losses(tile(smooth), test_y)[1]


def intervals(folds, metrics):
    """Same matched 160/40 draws as the registered pooled analysis."""
    rng = np.random.default_rng(SEED)
    values = np.column_stack(list(metrics.values()))
    weights = np.empty((DRAWS, len(folds)), dtype=np.int16)
    for label in sorted(set(folds)):
        loc = np.flatnonzero(folds == label)
        n = len(loc)
        weights[:, loc] = rng.multinomial(n, np.full(n, 1 / n), size=DRAWS)
    means = weights.astype(float) @ values / len(folds)
    stats = np.vstack((values.mean(0), np.percentile(means, [2.5, 97.5], axis=0)))
    return dict(zip(metrics, stats.T.tolist()))


def evaluate(path):
    path = Path(path)
    if hashlib.sha256(path.read_bytes()).hexdigest() != PANEL_SHA256:
        raise ValueError("Unexpected panel digest")
    with path.open(encoding="utf-8", newline="") as stream:
        rows = list(csv.DictReader(stream))
    folds = np.array([r["fold"] for r in rows])
    if list(folds) != ["dev"] * 64 + ["test"] * 160 + ["validation"] * 40:
        raise ValueError("Unexpected split or row order")
    if len({r["key"] for r in rows}) != 264:
        raise ValueError("Duplicate prompt key")
    dev = folds == "dev"
    y = np.array([[int(r["rating_1"]), int(r["rating_2"])] for r in rows])
    if not np.all((0 <= y) & (y <= 3)):
        raise ValueError("The four-class sensitivity assumes aggregate ratings in 0 through 3")
    result = dict(panel_sha256=PANEL_SHA256, seed=SEED, draws=DRAWS,
                  analysis="Post hoc rating support sensitivity. Registered results unchanged.",
                  dev_counts=np.bincount(y[dev].ravel(), minlength=5).tolist(),
                  test_counts=np.bincount(y[~dev].ravel(), minlength=5).tolist(),
                  interval=["mean", "paired_prompt_p025", "paired_prompt_p975"])
    for k in (5, 4):
        base_rps, base_ce = constants(y[dev], y[~dev], k)
        metrics = {"constant_rps": base_rps, "constant_ce": base_ce}
        if k == 4:
            metrics["constant_rps_div4"] = base_rps * .75
        report = {"thresholds": k - 1, "dev_cv_rps": {}, "p4_max": {},
                  "constant_p4_ce": (.5 / (128 + 2.5) if k == 5 else 0.),
                  "constant_p4_rps": 0.}
        for name, fields in FEATURES.items():
            x = np.array([[float(r[c]) for c in fields] for r in rows])
            oof = np.empty(64)
            for sub in np.split(np.arange(64), 4):
                train = dev.copy()
                train[sub] = False
                p = fit_predict(x[train], y[train], x[sub], k)
                oof[sub] = prompt_losses(p, y[sub])[0]
            report["dev_cv_rps"][name] = float(oof.mean())
            p = fit_predict(x[dev], y[dev], x[~dev], k)
            rps, ce = prompt_losses(p, y[~dev])
            m = {"rps": rps, "ce": ce, "delta_rps": rps - base_rps, "delta_ce": ce - base_ce}
            if k == 5:
                # Last cumulative event always occurs. Its contribution to
                # five-class RPS is p(4)^2 / 4, not the entire effect of refitting.
                mass = p[:, 4].reshape(-1, 2)
                m["p4_mean"] = mass.mean(axis=1)
                m["last_threshold_rps"] = (mass ** 2).mean(axis=1) / 4
                m["ce_cost_vs_renormalized"] = -np.log1p(-mass).mean(axis=1)
                report["p4_max"][name] = float(mass.max())
            else:
                # Appending an exact zero at 4 adds a zero-error threshold.
                m["rps_div4"] = .75 * rps
                m["delta_rps_div4"] = .75 * (rps - base_rps)
            metrics.update({name + "_" + key: value for key, value in m.items()})
        report["dev_pick"] = min(("qwen", "reward"), key=report["dev_cv_rps"].get)
        for split, mask in (("pooled", ~dev), ("test", folds == "test"),
                            ("validation", folds == "validation")):
            report[split] = intervals(folds[mask], {n: v[mask[~dev]] for n, v in metrics.items()})
        result["registered_5" if k == 5 else "sensitivity_4"] = report
    return result


if __name__ == "__main__":
    result = evaluate(OUT / "panel.csv")
    (OUT / "support37.json").write_text(json.dumps(result, indent=2, sort_keys=True,
                                                   allow_nan=False) + "\n", encoding="utf-8")
    print("Post hoc analysis saved to support37.json")
