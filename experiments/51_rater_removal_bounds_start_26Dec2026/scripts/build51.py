"""Offline exact join for Experiment 51. Export rating histograms and counts only."""
import argparse
import csv
from collections import Counter, defaultdict
import gzip
from hashlib import sha256
import io
import json
from pathlib import Path

HERE = Path(__file__).resolve()
SOURCE = {"train": "c0d7e91d738d42e8a08070db26c4c09a9c7631308e1f0fd380ff43d130c9f713",
          "validation": "610eeb5289494d613c4c0f70aade2df8df0b499f3a24e76d232f74e6909d010a",
          "preference": "a5cd48600fb7a330cf0ccc8f59051e24e8f236907c379f42eff1ba18da55204b",
          "disagreements": "53435e0e2926620bf08ce91f278d7368ee6903f416a47764fe8839f3b71b3ab4"}
PANELS = {"panel.csv": "e48e1fc7c330f8ce7e661abe959cc19617c82869dc4f72dc12e52d12511f5a39",
          "inclusive_panel.csv": "d09b5728c59df0a47ad11678b25ddfca56fdf8d18c23563204cdfd71ff4f9cb5"}


def checked(path, pin):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != pin:
        raise ValueError(f"Unexpected source digest for {path.name}")
    return raw


def load(source, name):
    data = checked(source / (name + ".jsonl.gz"), SOURCE[name])
    return map(json.loads, gzip.decompress(data).splitlines())


def history(folder, name):
    data = checked(folder / name, PANELS[name])
    return {int(row["row"]): row for row in csv.DictReader(data.decode().splitlines())}


def join(source):
    # The disagreements file has no split. Reconstruct it only by unique
    # exact membership in the published train and validation rating files.
    split, published, ratings = {}, defaultdict(set), defaultdict(set)
    for name, label in (("train", "train"), ("validation", "val")):
        for r in load(source, name):
            pair = (r["prompt"], r["response"])
            if split.setdefault(pair, label) != label:
                raise ValueError("Ambiguous source split")
            published[(label, *pair)].add(r["helpfulness"])
    status = Counter()
    for r in load(source, "disagreements"):
        pair = (r["prompt"], r["response"])
        if pair not in split:
            status["no_source_membership"] += 1
            continue
        status["unique_split"] += 1
        values = r["helpfulness"]
        if not values or any(type(v) is not int or v not in range(5) for v in values):
            raise ValueError("Malformed rating list")
        ratings[(split[pair], *pair)].add(tuple(sorted(values)))
    return published, ratings, status


def histogram(multisets):
    if len(multisets) != 1:
        return [1 if not multisets else 2] + [0] * 5
    values, = multisets
    return [0] + [values.count(k) for k in range(5)]


def build(source, previous):
    primary, inclusive = [history(previous, name) for name in PANELS]
    if (len(primary), len(inclusive)) != (8206, 9039) or any(inclusive.get(k) != v for k, v in primary.items()):
        raise ValueError("Historical panels differ")
    published, ratings, status = join(source)
    table = {}
    for i, row in enumerate(load(source, "preference")):
        if i not in inclusive:
            continue
        ref = inclusive[i]
        votes = [v["strength"] for v in row["all_preferences_unprocessed"]]
        counts = [sum(v < 0 for v in votes), sum(v > 0 for v in votes)]
        if (row["split"] != ref["split"] or counts != [int(ref["votes_1"]), int(ref["votes_2"])]
                or sum(counts) != len(votes) or int(ref["votes_tie"]) != 0):
            raise ValueError("Vote or split mismatch")
        item = [i, int(i in primary), int(row["split"] == "val"), *counts]
        for side in ("1", "2"):
            key = (ref["split"], row["prompt"], row["response_" + side])
            value = int(ref["helpfulness_" + side])
            if published[key] != {value}:
                raise ValueError("Published rating mismatch")
            item.extend([value, *histogram(ratings[key])])
        table[i] = item
    if table.keys() != inclusive.keys() or [k for k in inclusive if k in primary] != list(primary):
        raise ValueError("Coverage or ordering changed")
    buf = io.StringIO()
    writer = csv.writer(buf, lineterminator="\n")
    fields = ["row", "primary", "validation", "votes_1", "votes_2"]
    for j in (1, 2):
        fields.extend([f"published_{j}", f"status_{j}", *(f"count_{j}_{k}" for k in range(5))])
    writer.writerow(fields)
    writer.writerows(table[i] for i in inclusive)
    return buf.getvalue().encode(), status


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", required=True, type=Path)
    parser.add_argument("--experiments", type=Path, default=HERE.parents[2])
    parser.add_argument("--out", type=Path, default=HERE.parents[1] / "results" / "ratings51.csv")
    args = parser.parse_args()
    prior, = args.experiments.glob("46_*/results")
    raw, counts = build(args.source, prior)
    if args.out.exists():
        if args.out.read_bytes() != raw:
            raise ValueError("Existing CSV differs")
    else:
        with args.out.open("xb") as stream:
            stream.write(raw)
    print(dict(counts), sha256(raw).hexdigest())
