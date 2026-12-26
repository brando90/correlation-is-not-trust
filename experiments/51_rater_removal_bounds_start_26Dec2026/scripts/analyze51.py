"""Experiment 51. Sharp prompt-level removal bounds under unknown within-pair alignment."""
import argparse
from collections import Counter
import csv
from functools import lru_cache
from hashlib import sha256
from itertools import combinations
import json
from pathlib import Path

import numpy as np
from scipy.optimize import linear_sum_assignment

SHA = "8a99ba5c85a65c799dc1729cd037848f18f5ed8a1e290e3dc67153709818ddb6"
SEED, DRAWS = 2026122653, 20_000
COLUMNS = ("majority", "published", "unrounded", "best", "worst", "published_minus_majority",
           "unrounded_minus_majority", "best_minus_majority", "worst_minus_majority")


def read(path):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != SHA:
        raise ValueError("Unexpected Experiment 51 input digest")
    rows = [{k: int(v) for k, v in r.items()} for r in csv.DictReader(raw.decode().splitlines())]
    if (len(rows) != len({r["row"] for r in rows}) or len(rows) != 9039
            or sum(r["primary"] for r in rows) != 8206):
        raise ValueError("Panel membership mismatch")
    return rows


def expand(r, side):
    return tuple(value for value in range(5) for _ in range(r[f"count_{side}_{value}"]))


@lru_cache(maxsize=None)
def extrema(x, y, negative):
    """Minimize and maximize the average loss over *jointly feasible* assignments.

    Fix a first-side rating at each position. Choose which positions carry
    negative votes. Equal-sign voters are interchangeable. The second
    side is now a square assignment problem with doubled integer costs.
    """
    n = len(x)
    if len(y) != n or n < 2 or not 0 <= negative <= n:
        raise ValueError("Invalid matched panel")
    delta = sum(y) - sum(x)
    # All leave-one-out denominators are n-1, so the sign suffices.
    pred = np.sign(delta + np.subtract.outer(x, y))
    best, worst = 2 * n, 0
    for positions in combinations(range(n), negative):
        signs = np.ones(n, dtype=int)
        signs[list(positions)] = -1
        cost = 1 - signs[:, None] * pred
        best = min(best, int(cost[linear_sum_assignment(cost)].sum()))
        worst = max(worst, int(cost[linear_sum_assignment(cost, maximize=True)].sum()))
    return best / (2 * n), worst / (2 * n)


def losses(r, x, y):
    a, b = r["votes_1"], r["votes_2"]
    if a < 0 or b < 0 or a + b != len(x):
        raise ValueError("Unexpected vote counts")
    votes = np.array([-1] * a + [1] * b)
    def error(direction):
        return float(np.mean((1 - votes * np.sign(direction)) / 2))
    majority = error(votes.sum() - votes)
    published = error(r["published_2"] - r["published_1"])
    unrounded = error(sum(y) - sum(x))
    best, worst = extrema(x, y, a)
    rates = np.array([published, unrounded, best, worst])
    return np.r_[majority, rates, rates - majority]


def eligible(rows):
    counts = Counter(dict(missing=0, conflicting=0, unequal_counts=0, fewer_than_two=0))
    sizes, splits, data = Counter(), [], []
    for r in rows:
        status = (r["status_1"], r["status_2"])
        n = r["votes_1"] + r["votes_2"]
        x, y = expand(r, 1), expand(r, 2)
        if 1 in status:
            counts["missing"] += 1
        elif 2 in status:
            counts["conflicting"] += 1
        elif n < 2:
            counts["fewer_than_two"] += 1
        elif (len(x), len(y)) != (n, n):
            counts["unequal_counts"] += 1
        else:
            data.append(losses(r, x, y))
            splits.append(r["validation"])
            sizes[n] += 1
    if len(rows) != len(data) + sum(counts.values()) or not data:
        raise ValueError("Coverage failure")
    audit = dict(source_prompts=len(rows), included=len(data), train=splits.count(0),
                 validation=splits.count(1), excluded=dict(counts), votes=sum(k*v for k,v in sizes.items()),
                 matched_by_n=dict(sorted(sizes.items())))
    return audit, np.array(data), np.array(splits)


def bootstrap(data, split):
    """One vector of prompt multiplicities per draw and stratum for all endpoints."""
    rng = np.random.default_rng(SEED)
    draws = np.zeros((DRAWS, data.shape[1]))
    for val in (0, 1):
        z = data[split == val]
        n = len(z)
        if not n:
            continue
        for start in range(0, DRAWS, 64):
            size = min(64, DRAWS - start)
            ix = rng.integers(n, size=(size, n)) + n * np.arange(size)[:, None]
            weights = np.bincount(ix.ravel(), minlength=n * size).reshape(size, n)
            draws[start:start + size] += weights.astype(float) @ z
    limits = np.percentile(draws / len(data), [2.5, 97.5], axis=0)
    return np.vstack([data.mean(0), limits]).T


def verdict(best, worst):
    decision = "SUPPORTED" if worst[2] < 0 else "CONTRADICTED" if worst[1] > 0 else "UNRESOLVED"
    return dict(hypothesis=decision, best_lower_positive=bool(best[1] > 0),
                possible_difference=[best[0], worst[0]], outer95=[best[1], worst[2]],
                point_sign_unidentified=bool(best[0] <= 0 <= worst[0]))


def analyze(rows):
    counts, data, split = eligible(rows)
    stats = dict(zip(COLUMNS, bootstrap(data, split).tolist()))
    return dict(counts=counts, metrics=stats,
                **verdict(stats["best_minus_majority"], stats["worst_minus_majority"]))


def evaluate(path):
    rows = read(path)
    return dict(csv_sha256=SHA, seed_per_panel=SEED, draws=DRAWS,
                intervals=["estimate", "lower95", "upper95"],
                scope="Conditional common raters and arbitrary within-prompt alignments. "
                      "Only the primary worst endpoint decides the hypothesis.",
                primary=analyze([r for r in rows if r["primary"]]),
                inclusive_descriptive=analyze(rows))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1] / "results")
    args = parser.parse_args()
    summary = evaluate(args.root / "ratings51.csv")
    (args.root / "summary51.json").write_text(json.dumps(summary, indent=2, sort_keys=True, allow_nan=False) + "\n")
    print(summary["primary"]["hypothesis"], summary["primary"]["possible_difference"], summary["primary"]["outer95"])
