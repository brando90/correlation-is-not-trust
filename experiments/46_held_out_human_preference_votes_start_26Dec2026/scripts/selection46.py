"""Post hoc vote-pattern diagnostics for the released Experiment 46 panels."""
import argparse
from collections import Counter
import csv
import hashlib
import json
from math import fsum
from pathlib import Path

PANELS = {
    "panel.csv": "e48e1fc7c330f8ce7e661abe959cc19617c82869dc4f72dc12e52d12511f5a39",
    "inclusive_panel.csv": "d09b5728c59df0a47ad11678b25ddfca56fdf8d18c23563204cdfd71ff4f9cb5",
}
PRIOR = {
    37: "e8c626f979a9eed94b1041e45eb91a000f2e110e0edd09070aadc71e5e6f8d99",
    43: "2ebce0ac0df3a4af02d2b752794f962c765b911a05cd74773882d59f0e76404f",
    44: "07c9fab4b5d86abd1a49a6a64a71840f244d5a8cee93bbb4c248131dffdc0209",
}


def checked(path, sha):
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != sha:
        raise ValueError(f"Unexpected {path.name}")
    return raw


def panel(folder, name):
    raw = checked(folder / name, PANELS[name])
    rows = {}
    for row in csv.DictReader(raw.decode().splitlines()):
        key = int(row["row"])
        a, b, u, v, t = [int(row[k]) for k in
                         ("helpfulness_1", "helpfulness_2", "votes_1", "votes_2", "votes_tie")]
        if key in rows or min(u, v) < 0 or u + v < 2 or t != 0:
            raise ValueError("Requires unique rows with at least two directional votes only")
        rows[key] = (a, b, u, v)
    return rows


def losses(a, b, u, v):
    """Fixed rating direction versus the other-vote majority. No vote magnitudes."""
    m, l = max(u, v), min(u, v)
    n = m + l
    rating = .5 if a == b else (u if b > a else v) / n
    # When the vote margin is one, removing a majority vote produces a tie.
    loo = 1. if m == l else (l + .5 * m) / n if m == l + 1 else l / n
    return rating, loo


def describe(rows):
    count = len(rows)
    if not count:
        return None
    rating, loo = zip(*(losses(*r) for r in rows))
    patterns = Counter(f"{max(u,v)}:{min(u,v)}" for _, _, u, v in rows)
    return dict(prompts=count, votes=sum(u + v for _, _, u, v in rows), patterns=patterns,
                rating=fsum(rating) / count, others=fsum(loo) / count,
                rating_minus_others=(fsum(rating) - fsum(loo)) / count)


def examine(rows):
    lower = [r for r in rows if r[0] == r[1] < 4]
    tied5 = [r for r in rows if r[0] == r[1] and sum(r[2:]) == 5]
    strict21 = [r for r in rows if r[0] != r[1] and sorted(r[2:]) == [1, 2]]
    by_gap = {}
    for k in (0, 1, 2):
        group = [r for r in rows if min(2, abs(r[2] - r[3])) == k]
        if group:
            stats = describe(group)
            stats["contribution"] = stats["rating_minus_others"] * len(group) / len(rows)
            by_gap["2+" if k == 2 else str(k)] = stats
    return dict(all=describe(rows), lower_ties=describe(lower), tied_five=describe(tied5),
                lower_ties_three=describe([r for r in lower if sum(r[2:]) == 3]),
                lower_ties_two=describe([r for r in lower if sum(r[2:]) == 2]),
                strict_two_one=len(strict21), strict_two_one_agree=sum(
                    (a - b) * (u - v) > 0 for a, b, u, v in strict21), by_vote_gap=by_gap)


def evaluate(folder, prior_root=None):
    main, inclusive = [panel(folder, name) for name in PANELS]
    if not main.items() <= inclusive.items():
        raise ValueError("Primary and inclusive panels no longer nested")
    removed = {i: row for i, row in inclusive.items() if i not in main}
    result = dict(status="Post hoc descriptive counts and fixed-panel losses, no significance tests.",
                  primary=examine(list(main.values())), inclusive=examine(list(inclusive.values())),
                  inclusive_only=examine(list(removed.values())))
    if prior_root is not None:
        old = set()
        for n, pin in PRIOR.items():
            path, = prior_root.glob(f"{n}_*/results/manifest.json")
            old.update(r["row"] for r in json.loads(checked(path, pin))["items"])
        if old & main.keys():
            raise ValueError("Direct historical item in primary sample")
        result["inclusive_only_matching_37_43_44_by_row"] = examine(
            [r for i, r in removed.items() if i in old])
    return result


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1] / "results")
    p.add_argument("--prior-root", type=Path, help="Optional experiments folder with 37, 43 and 44 manifests")
    p.add_argument("--out", type=Path)
    args = p.parse_args()
    result = evaluate(args.root, args.prior_root)
    target = args.out or args.root / "selection46.json"
    target.write_text(json.dumps(result, indent=2, sort_keys=True, allow_nan=False) + "\n")
