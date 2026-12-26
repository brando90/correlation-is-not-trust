"""Experiment 44. Validate all three families before computing any outcome.

Run python3 scripts/analyze44.py from the experiment directory or use
--root /path/to/results. Estimates in error contrasts are policy minus control.
"""
import argparse
import csv
import hashlib
import io
import json
from pathlib import Path
import re
import runpy

import numpy as np
from scipy.special import softmax

HERE = Path(__file__).resolve().parent
OUT = HERE.parent / "results"
EXPS = HERE.parents[1]
if EXPS.name != "experiments":
    EXPS = Path.cwd() / "experiments"
FAMILIES = ("qwen", "phi", "smol")
CELLS = tuple(f"{i:03b}" for i in range(8))
RATINGS = ("s1", "s2")
DEV, TEST = 64, 200
SEED, DRAWS = 2026122644, 20000
REFIT_SEED, REFITS = 2026122647, 1000
LABEL_SHA = "6f347c05d470af58e08d198bd9233c662e764d3f5017775be5eaf72bf6af2f1b"
SUPPORT_SHA = "17468ad22a8d577b8c79bcc67dfb01ad65637a6cef485adcc392dea62a88dafd"
PRIMARY = ("excess_label", "gain_rps")
POLICIES = ("scores", "length_ties", "compare_ties", "length", "direct", "uniform_budget",
            "expected_rating", "margin_label", "margin_position", "vote_label", "vote_position")


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def calibration():
    path = next(EXPS.glob("37_*/scripts/support37.py"))
    if digest(path.read_bytes()) != SUPPORT_SHA:
        raise ValueError("Unexpected Experiment 37 calibration code")
    return runpy.run_path(str(path))


def labels(root):
    raw = (root / "labels.csv").read_bytes()
    if digest(raw) != LABEL_SHA:
        raise ValueError("Unexpected Experiment 44 labels or split")
    rows = list(csv.DictReader(io.StringIO(raw.decode("utf-8"))))
    if [r["fold"] for r in rows] != ["dev"] * DEV + ["test"] * TEST:
        raise ValueError("Invalid split")
    if len({r["key"] for r in rows}) != len(rows):
        raise ValueError("Duplicate key")
    return rows


def unique_fields(pairs):
    record = dict(pairs)
    if len(record) != len(pairs):
        raise ValueError("Duplicate JSON field")
    return record


def load_panel(path, rows):
    """Bind by key and cell, never by file order. Keep all duplicate-input controls."""
    expected = {(r["key"], c) for r in rows for c in
                (RATINGS if r["fold"] == "dev" else RATINGS + CELLS + ("rep",))}
    raw = path.read_bytes()
    data, hashes = {}, set()
    for num, line in enumerate(raw.decode("utf-8").splitlines(), 1):
        r = json.loads(line, object_pairs_hook=unique_fields)
        if not isinstance(r, dict) or set(r) != {"key", "cell", "logits", "n", "sha"}:
            raise ValueError(f"{path.name}:{num} invalid record")
        loc = r["key"], r["cell"]
        if not all(isinstance(s, str) for s in loc) or loc not in expected or loc in data:
            raise ValueError(f"{path.name}:{num} duplicate or unexpected key/cell")
        z = r["logits"]
        if (not isinstance(z, list) or len(z) != (5 if loc[1] in RATINGS else 2)
                or any(type(v) not in (int, float) or not np.isfinite(float(v)) for v in z)):
            raise ValueError(f"{path.name}:{num} invalid logits")
        if type(r["n"]) is not int or r["n"] <= 0:
            raise ValueError(f"{path.name}:{num} invalid token count")
        h = r["sha"]
        if not isinstance(h, str) or not re.fullmatch("[0-9a-f]{64}", h):
            raise ValueError(f"{path.name}:{num} invalid input hash")
        if loc[1] != "rep":
            if h in hashes:
                raise ValueError(f"{path.name}:{num} repeated input hash outside repeat control")
            hashes.add(h)
        data[loc] = r
    if data.keys() != expected:
        raise ValueError(f"{path.name}: incomplete ({len(data)}/{len(expected)} valid)")
    for r in rows:
        if r["fold"] == "test":
            a, b = data[r["key"], "000"], data[r["key"], "rep"]
            if a["sha"] != b["sha"] or a["n"] != b["n"]:
                raise ValueError(f"{path.name}: literal repeat differs from 000")

    def matrix(rs, cells, field):
        return np.asarray([[data[r["key"], c][field] for c in cells] for r in rs], dtype=float)

    test = [r for r in rows if r["fold"] == "test"]
    return dict(rating=matrix(rows, RATINGS, "logits"), rating_tokens=matrix(rows, RATINGS, "n"),
                choices=matrix(test, CELLS, "logits"), choice_tokens=matrix(test, CELLS, "n"),
                repeat=matrix(test, ["rep"], "logits")[:, 0, :],
                audit=dict(sha256=digest(raw), calls=len(data), distinct_inputs=len(hashes),
                           input_tokens=sum(r["n"] for r in data.values()),
                           development_input_tokens=int(matrix(rows, RATINGS, "n")[:DEV].sum())))


def metrics(rating, choices, repeat, truth, chars, rating_tokens, choice_tokens):
    """Rows are test prompts. Columns are text order, field order, instruction order in binary."""
    index = np.arange(8)
    b_is_two = ((index & 4) != 0) == ((index & 2) != 0)
    b = choices.argmax(-1).astype(bool)
    two = b == b_is_two
    margin = (choices[..., 1] - choices[..., 0]) * np.where(b_is_two, 1., -1.)
    repeated_b = repeat.argmax(-1).astype(bool)
    changed = b[:, 0] != repeated_b
    err = (two != truth[:, None]).astype(float)
    out = {"repeat_switch": changed, "b": b.mean(1), "two": two.mean(1),
           "b_rep": repeated_b, "two_rep": repeated_b, "error_rep": repeated_b != truth,
           "logit_tie_share": (margin == 0).mean(1)}
    for i, c in enumerate(CELLS):
        out["b_" + c], out["two_" + c], out["error_" + c] = b[:, i], two[:, i], err[:, i]
    for name, mask in (("position", 4), ("label", 2), ("instruction", 1)):
        # Each of the four unordered edges contributes one quarter.
        left = index[(index & mask) == 0]
        switch = (two[:, left] != two[:, left ^ mask]).mean(1)
        out["switch_" + name] = switch
        out["excess_" + name] = switch - changed

    def loss(delta):
        return np.where(delta == 0, .5, (delta > 0) != truth)

    scores = rating.argmax(-1)
    delta = scores[:, 1] - scores[:, 0]
    tie = delta == 0
    expected = softmax(rating, axis=-1) @ np.arange(5)
    direct = err.mean(1)
    long = loss(chars[:, 1] - chars[:, 0])
    point = loss(delta)
    out.update(tie=tie, scores=point, length=long, direct=direct,
               length_ties=np.where(tie, long, point), compare_ties=np.where(tie, direct, point),
               expected_rating=loss(expected[:, 1] - expected[:, 0]))
    for name, mask in (("label", 2), ("position", 4)):
        # A tie in one logit vector selects A. A zero *combined* margin gets half credit.
        summed = margin + margin[:, index ^ mask]
        out["margin_" + name] = np.where(summed == 0, .5, (summed > 0) != truth[:, None]).mean(1)
        votes = two.astype(int) + two[:, index ^ mask].astype(int) - 1
        out["vote_" + name] = np.where(votes == 0, .5, (votes > 0) != truth[:, None]).mean(1)
        if not np.array_equal(out["vote_" + name], direct):
            raise ArithmeticError("Opposed-layout hard votes must average to direct loss")

    # Deployment costs per prompt, excluding development and repeat-control overhead.
    score_n, compare_n = rating_tokens.sum(1), choice_tokens.mean(1)
    zeros, ones = np.zeros(len(tie)), np.ones(len(tie))
    for name in POLICIES:
        if name == "uniform_budget":
            continue
        if name == "length":
            calls, tokens = zeros, zeros
        elif name == "direct":
            calls, tokens = ones, compare_n
        elif name == "compare_ties":
            calls, tokens = 2 + tie.astype(int), score_n + tie * compare_n
        elif name.startswith(("margin_", "vote_")):
            calls, tokens = 2 * ones, 2 * compare_n
        else:
            calls, tokens = 2 * ones, score_n
        out["calls_" + name], out["tokens_" + name] = calls, tokens
    return out


def aggregates(values, weights):
    """First row is the sample. Other rows use one shared vector of prompt multiplicities."""
    means = weights @ np.column_stack(list(values.values())) / weights.shape[1]
    result = dict(zip(values, means.T))
    # A uniform subset without replacement includes each prompt with probability k/n.
    # Integrate over the random allocation conditional on each resampled number of ties.
    frac = result["tie"]
    result["uniform_budget"] = (1 - frac) * result["length_ties"] + frac * result["direct"]
    result["tokens_uniform_budget"] = result["tokens_scores"] + frac * result["tokens_direct"]
    result["calls_uniform_budget"] = 2 + frac
    for name in POLICIES:
        if name != "compare_ties":
            result["compare_ties_minus_" + name] = result["compare_ties"] - result[name]
    for name in ("margin_label", "margin_position"):
        for other in ("direct", "expected_rating"):
            result[name + "_minus_" + other] = result[name] - result[other]
    return result


def forecast(support, x, y, dev):
    p = support["fit_predict"](x[dev], y[dev], x[DEV:], 4)
    return support["prompt_losses"](p, y[DEV:])


def gains(support, x, y, dev, constant):
    rps, ce = forecast(support, x, y, dev)
    return dict(rps=rps, ce=ce, gain_rps=constant[0] - rps, gain_ce=constant[1] - ce)


def refit(support, features, y):
    """Resample whole development pairs, recomputing the constant and every calibration.

    Also show draws adding independent test-prompt resampling. No test scores enter a fit.
    """
    rng = np.random.default_rng(REFIT_SEED)
    draws = rng.integers(DEV, size=(REFITS, DEV))
    tests = rng.integers(TEST, size=(REFITS, TEST))
    result = {key: np.empty((REFITS, 2)) for key in features}
    for i, dev in enumerate(draws):
        const = support["constants"](y[dev], y[DEV:], 4)[0]
        for name, x in features.items():
            gain = const - forecast(support, x, y, dev)[0]
            result[name][i] = [gain.mean(), gain[tests[i]].mean()]
    return {name: dict(development_only95=np.percentile(r[:, 0], [2.5, 97.5]).tolist(),
                       development_and_test95=np.percentile(r[:, 1], [2.5, 97.5]).tolist())
            for name, r in result.items()}


def bootstrap_weights():
    sampled = np.random.default_rng(SEED).integers(TEST, size=(DRAWS, TEST))
    counts = np.stack([np.bincount(x, minlength=TEST) for x in sampled])
    return np.vstack((np.ones(TEST), counts))


def summarize(result):
    values = np.column_stack(list(result.values()))
    bounds = np.percentile(values[1:], [2.5, 97.5], axis=0)
    m = {k: [float(values[0, j]), *bounds[:, j].tolist()] for j, k in enumerate(result)}
    simultaneous = {k: np.percentile(result[k][1:], [2.5 / 6, 100 - 2.5 / 6]).tolist()
                    for k in PRIMARY}
    return m, simultaneous


def decide(families):
    bounds = [r["simultaneous95"]["excess_label"] for r in families.values()]
    if len(bounds) != len(FAMILIES):
        raise ValueError("All three models required")
    if all(lo > .10 for lo, hi in bounds):
        return "SUPPORTED"
    if any(hi < .10 for lo, hi in bounds):
        return "CONTRADICTED"
    return "UNRESOLVED"


def evaluate(root):
    rows = labels(root)
    panels = {f: load_panel(root / (f + ".jsonl"), rows) for f in FAMILIES}
    support = calibration()
    weights = bootstrap_weights()
    dev = np.arange(DEV)
    truth = np.array([int(r["preference_strength"]) > 0 for r in rows[DEV:]])
    def matrix(name):
        return np.array([[int(r[name + suffix]) for suffix in ("_1", "_2")] for r in rows])
    chars, y = matrix("chars"), matrix("helpfulness")
    constant = support["constants"](y[dev], y[DEV:], 4)
    length = gains(support, chars, y, dev, constant)
    features = {f: d["rating"].argmax(-1) for f, d in panels.items()}
    families = {}
    for name, data in panels.items():
        v = metrics(data["rating"][DEV:], data["choices"], data["repeat"], truth,
                    chars[DEV:], data["rating_tokens"][DEV:], data["choice_tokens"])
        v.update(gains(support, features[name], y, dev, constant))
        v.update({"constant_rps": constant[0], "constant_ce": constant[1]})
        v.update({"length_" + k: a for k, a in length.items()})
        v.update({"over_length_" + k: length[k] - v[k] for k in ("rps", "ce")})
        stats, sim = summarize(aggregates(v, weights))
        costs = {k: {"calls": round(TEST * stats["calls_" + k][0]),
                     "expected_input_tokens": TEST * stats["tokens_" + k][0]} for k in POLICIES}
        count = int(v["repeat_switch"].sum())
        families[name] = dict(audit=data["audit"], metrics=stats, simultaneous95=sim,
                              test_policy_cost=costs, repeats_changed=count,
                              exact_repeat95=[0., 1 - .025 ** (1 / TEST)] if count == 0 else None,
                              ties=int(v["tie"].sum()),
                              coexistence_supported=sim["excess_label"][0] > .10 and sim["gain_rps"][0] > 0)
    return dict(test_prompts=TEST, development_prompts=DEV, labels_sha256=LABEL_SHA,
                support37_sha256=SUPPORT_SHA, seed=SEED, draws=DRAWS, refit_seed=REFIT_SEED, refits=REFITS,
                interval_format=["estimate", "marginal_lower95", "marginal_upper95"],
                family_size=6, contrast="Policy error minus comparator error. Positive gain favors calibration.",
                costs="Metrics are per test prompt. test_policy_cost totals include no development or repeat calls.",
                families=families, verdict=decide(families),
                refit_gain_rps=refit(support, dict(features, length=chars), y))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=OUT, help="Directory with labels.csv and three JSONL files")
    parser.add_argument("--out", type=Path, help="Default is ROOT/analysis44.json")
    args = parser.parse_args()
    destination = args.out or args.root / "analysis44.json"
    result = evaluate(args.root)
    blob = json.dumps(result, allow_nan=False, indent=2, sort_keys=True) + "\n"
    destination.write_text(blob, encoding="utf-8")
    print(result["verdict"])
    for f, d in result["families"].items():
        print(f, d["simultaneous95"], "coexistence", d["coexistence_supported"])


if __name__ == "__main__":
    main()
