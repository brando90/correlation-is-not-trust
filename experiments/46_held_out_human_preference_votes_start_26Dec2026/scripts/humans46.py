"""Held-out preference votes. Build from public data or replay the numeric panel."""
from collections import Counter
import csv
import hashlib
import io
import json
import os
from pathlib import Path
import runpy
import sys

import numpy as np

HERE = Path(__file__).resolve().parents[1]
EXPS = HERE.parent if HERE.parent.name == "experiments" else Path.cwd() / "experiments"
OUT = HERE / "results"
SEED, DRAWS = 2026122646, 10000
PINS = {37: "e8c626f979a9eed94b1041e45eb91a000f2e110e0edd09070aadc71e5e6f8d99",
        43: "2ebce0ac0df3a4af02d2b752794f962c765b911a05cd74773882d59f0e76404f"}
PIN44_ITEMS = "e61a3f4ff0556d55024c22a19d1c728cc59d926b2bf094fac4c8f32da0e2466d"


def sha(data):
    return hashlib.sha256(data).hexdigest()


def earlier(data, freeze, norm):
    """Only historical exposure reconstruction uses 37's nonzero preference filter."""
    old = {}
    for n, digest in PINS.items():
        raw = next(EXPS.glob(f"{n}_*/results/manifest.json")).read_bytes()
        if sha(raw) != digest:
            raise ValueError(f"Unexpected source manifest for {n}")
        old[n] = json.loads(raw)["items"]
    _, panel = freeze(data, train_count=536)
    if panel[:224] + panel[536:] != old[37] or panel[224:272] != old[43]:
        raise ValueError("Historical selection changed")
    ext = [dict(r, fold="dev" if i < 64 else "test") for i, r in enumerate(panel[272:536])]
    if sha(json.dumps(ext, sort_keys=True).encode()) != PIN44_ITEMS:
        raise ValueError("Experiment 44 sample changed")
    with next(EXPS.glob("27_*/results/scores_astra_codex_exp27.csv")).open(newline="") as f:
        tr = {int(r["item_id"].split("_")[-1]) for r in csv.DictReader(f)}
    pairs = json.loads(next(EXPS.glob("31_*/results/manifest_exp31a.json")).read_text())["pair_ids"]
    va = {int(k) for pid in pairs for k in pid.split("_")[1:]}
    prompts = {norm(data["train"][i]["prompt"]) for i in tr}
    prompts.update(norm(data["validation"][i]["prompt"]) for i in va)
    if len(prompts) != 287:
        raise ValueError("Unexpected earlier prompt count")
    replies = set()
    for meta in panel:
        row = data["preference"][meta["row"]]
        prompts.add(norm(row["prompt"]))
        replies.update(norm(row[f"response_{j}"]) for j in (1, 2))
    if len(prompts) != 287 + 576:
        raise ValueError("Prior prompt overlaps")
    for source in ("train", "validation"):
        replies.update(norm(r["response"]) for r in data[source] if norm(r["prompt"]) in prompts)
    return prompts, replies


def build(root, *, include_exposed=False):
    prepare = runpy.run_path(str(next(EXPS.glob("37_*/scripts/prepare.py"))))
    norm = prepare["norm"]
    data = prepare["sources"](root)
    exposed_q, exposed_a = earlier(data, prepare["freeze"], norm)
    labels = {}
    for split, source in [("train", "train"), ("val", "validation")]:
        for item in data[source]:
            key = (split, item["prompt"], item["response"])
            labels.setdefault(key, set()).add(item["helpfulness"])
    rejected = Counter()
    ranked = []
    for i, row in enumerate(data["preference"]):
        split = row["split"]
        if split not in ("train", "val"):
            raise ValueError("Unknown source split")
        votes = [v["strength"] for v in row["all_preferences_unprocessed"]]
        if any(type(v) is not int or not -3 <= v <= 3 for v in votes):
            raise ValueError(f"Malformed vote in row {i}")
        if len(votes) < 2:
            rejected["fewer_than_two_votes"] += 1
            continue
        p, a, b = row["prompt"], row["response_1"], row["response_2"]
        q, u, v = map(norm, (p, a, b))
        if not all((q, u, v)) or u == v:
            rejected["empty_or_identical"] += 1
            continue
        if not include_exposed and (q in exposed_q or {u, v} & exposed_a):
            rejected["previously_exposed"] += 1
            continue
        targets = [labels.get((split, p, x), set()) for x in (a, b)]
        if not all(targets):
            rejected["unmatched_rating"] += 1
            continue
        if any(len(t) > 1 for t in targets):
            rejected["conflicting_rating"] += 1
            continue
        y1, y2 = (next(iter(t)) for t in targets)
        if y1 not in range(5) or y2 not in range(5):
            raise ValueError(f"Unexpected helpfulness rating in row {i}")
        key = sha(("20261226-exp46-" + q).encode())
        record = dict(key=key[:20], row=i, split=split, helpfulness_1=y1, helpfulness_2=y2,
                      chars_1=len(a), chars_2=len(b), votes_1=sum(x < 0 for x in votes),
                      votes_2=sum(x > 0 for x in votes), votes_tie=votes.count(0))
        ranked.append((key, i, q, u, v, record))
    seen, answers, panel = set(), set(), []
    for _, _, q, u, v, record in sorted(ranked):
        if q in seen or {u, v} & answers:
            rejected["duplicate_prompt_or_answer"] += 1
            continue
        seen.add(q)
        answers.update((u, v))
        panel.append(record)
    if len(panel) + sum(rejected.values()) != len(data["preference"]):
        raise ValueError("Sample accounting failed")
    audit = dict(inputs=prepare["SHA"], prior_manifest_sha256=PINS, prior44_items_sha256=PIN44_ITEMS,
                 prior_prompts=len(exposed_q), prior_responses=len(exposed_a),
                 source_rows=len(data["preference"]), excluded=dict(rejected), kept=len(panel),
                 aggregate_ties=sum(data["preference"][r["row"]]["preference_strength"] == 0
                                    for r in panel))
    return panel, audit


def sign(x):
    return int(x > 0) - int(x < 0)


def errors(row):
    """Count each vote once. Subtract its own sign before forming a majority."""
    a, b, t = (int(row[field]) for field in ("votes_1", "votes_2", "votes_tie"))
    n = a + b + t
    if min(a, b, t) < 0 or n < 2:
        raise ValueError("Invalid vote counts")
    y1, y2 = (int(row["helpfulness_" + k]) for k in ("1", "2"))
    h = sign(y2 - y1)
    length = h or sign(int(row["chars_2"]) - int(row["chars_1"]))
    score = .5 - .5 * h * (b - a) / n
    longer = .5 - .5 * length * (b - a) / n
    majority = tied = 0.
    for vote, count in ((-1, a), (0, t), (1, b)):
        prediction = sign(b - a - vote)
        majority += count * (.5 - .5 * vote * prediction) / n
        tied += count * (prediction == 0) / n
    return dict(ratings=score, others=majority, length_ties=longer, random=.5,
                ratings_minus_others=score - majority, length_minus_others=longer - majority,
                length_minus_ratings=longer - score, tied_ratings=float(h == 0),
                ceiling_tie=float(y1 == y2 == 4), below_ceiling=float(max(y1, y2) < 4),
                tied_majority=tied, contribution_ties=(score - majority) * (h == 0),
                contribution_strict=(score - majority) * (h != 0))


def summarize(rows, draws=DRAWS):
    if not rows:
        return None
    values = [errors(r) for r in rows]
    x = np.array([list(v.values()) for v in values])
    rng = np.random.default_rng(SEED)
    boot = np.zeros((draws, x.shape[1]))
    groups = np.array([r["split"] for r in rows])
    if not set(groups) <= {"train", "val"}:
        raise ValueError("Unknown source split")
    for split in ("train", "val"):
        g = x[groups == split]
        n = len(g)
        if not n:
            continue
        # Each sampled index brings along all of that prompt's votes and methods.
        # Batch the multiplicities to bound memory on the full public sample.
        for start in range(0, draws, 64):
            size = min(64, draws - start)
            ids = rng.integers(n, size=(size, n)) + n * np.arange(size)[:, None]
            mult = np.bincount(ids.ravel(), minlength=n * size).reshape(size, n)
            boot[start:start+size] += mult.astype(float) @ g
    stats = np.vstack([x.mean(axis=0), np.percentile(boot / len(rows), [2.5, 97.5], axis=0)])
    counts = {k: sum(int(r[k]) for r in rows) for k in ("votes_1", "votes_2", "votes_tie")}
    return dict(prompts=len(rows), votes=sum(counts.values()), **counts,
                metrics=dict(zip(values[0], stats.T.tolist())))


def analyze(panel):
    if len(set(r["key"] for r in panel)) != len(panel) or not panel:
        raise ValueError("Empty panel or duplicate keys")
    y = np.array([[int(r["helpfulness_1"]), int(r["helpfulness_2"])] for r in panel])
    if y.min() < 0 or y.max() > 4:
        raise ValueError("Rating out of range")
    folds = np.array([r["split"] for r in panel])
    ties = y[:, 0] == y[:, 1]
    below = y.max(axis=1) < 4
    out = {"draws": DRAWS, "seed": SEED, "interval": ["mean", "lower_95", "upper_95"]}
    for name, mask in (("all", np.ones(len(panel), bool)), ("train", folds == "train"),
                       ("validation", folds == "val"), ("strict", ~ties), ("ties", ties),
                       ("ceiling_ties", ties & ~below), ("lower_ties", ties & below),
                       ("both_below_ceiling", below)):
        out[name] = summarize([r for r, keep in zip(panel, mask) if keep])
    _, lo, hi = out["all"]["metrics"]["ratings_minus_others"]
    out["verdict"] = "supported" if lo > 0 else "refuted" if hi < 0 else "inconclusive"
    return out


def frozen(path, content):
    if path.exists():
        if path.read_bytes() != content:
            raise ValueError(f"Freeze mismatch at {path.name}")
    else:
        path.write_bytes(content)


def main(replay):
    panel_file = OUT / "panel.csv"
    audit_file = OUT / "source.json"
    if not replay:
        panel, audit = build(Path(os.environ["HS2_DIR"]))
        stream = io.StringIO(newline="")
        writer = csv.DictWriter(stream, fieldnames=list(panel[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(panel)
        content = stream.getvalue().encode()
        audit["panel_sha256"] = sha(content)
        frozen(panel_file, content)
        frozen(audit_file, (json.dumps(audit, indent=2, sort_keys=True) + "\n").encode())
    audit = json.loads(audit_file.read_text())
    if sha(panel_file.read_bytes()) != audit["panel_sha256"]:
        raise ValueError("Panel digest mismatch")
    with panel_file.open(newline="") as stream:
        panel = list(csv.DictReader(stream))
    result = analyze(panel)
    (OUT / "summary.json").write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")
    print(result["verdict"], result["all"]["prompts"], result["all"]["metrics"]["ratings_minus_others"])


if __name__ == "__main__":
    main(sys.argv[1:] == ["--replay"])
