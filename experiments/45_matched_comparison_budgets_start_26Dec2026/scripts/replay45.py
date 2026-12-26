"""Experiment 45. Use existing scores and choices without performing inference."""
import argparse
import csv
import gzip
import hashlib
import json
import os
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parents[1]
EX = HERE.parent if HERE.parent.name == "experiments" else Path.cwd() / "experiments"
MODELS = ("gemma3_27b", "llama31_8b", "mistral7b_v03", "qwen25_7b")
ARMS = ("ordinary", "structured")
SEED, DRAWS = 2026122645, 20_000
PINS = {
    "manifest_exp31a.json": "64e64a8408e32b1538d302cc49adb7950a2bf48bad1e2da094a9c810b5170a3e",
    "check.json": "f6ff91f27f577224a5dfa4a0e82401e7d62b173b9ea5c3922007e7066d236124",
    "validation.jsonl.gz": "610eeb5289494d613c4c0f70aade2df8df0b499f3a24e76d232f74e6909d010a",
    "preference.jsonl.gz": "a5cd48600fb7a330cf0ccc8f59051e24e8f236907c379f42eff1ba18da55204b",
}


def require(condition, msg):
    if not condition:
        raise ValueError(msg)


def source(hashes, name, number=None):
    if number:
        path, = EX.glob(f"{number}_*/results/{name}")
    else:
        path = Path(os.environ["HS2_DIR"]) / name
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    if name in PINS:
        require(digest == PINS[name], f"Digest mismatch {name}")
    hashes[str(path.relative_to(EX)) if number else name] = digest
    return path


def vote_counts(row, lower):
    """Return counts in order higher correctness, indifferent, lower correctness."""
    sign = 1 if row["response_2"] == lower else -1
    votes = [sign * v["strength"] for v in row["all_preferences_unprocessed"]]
    require(votes and all(v in range(-3, 4) for v in votes), "Invalid vote")
    return [sum(np.sign(v) == d for v in votes) for d in (-1, 0, 1)]


def human_data(hashes):
    ids = sorted(json.loads(source(hashes, "manifest_exp31a.json", 31).read_text())["pair_ids"])
    audit = json.loads(source(hashes, "check.json", 38).read_text())["items"]
    prior = {r["id"]: r for r in audit}
    require(len(ids) == len(prior) == len(audit) == 87 and sorted(prior) == ids, "Pair IDs")
    with gzip.open(source(hashes, "validation.jsonl.gz")) as f:
        val = list(map(json.loads, f))
    lookup = {}
    with gzip.open(source(hashes, "preference.jsonl.gz")) as f:
        for r in map(json.loads, f):
            if r["split"] == "val":
                key = (r["prompt"], frozenset((r["response_1"], r["response_2"])))
                lookup.setdefault(key, []).append(r)
    labels, votes, lengths, prompts = {}, [], [], set()
    for key in ids:
        hi, lo = [val[int(i)] for i in key.split("_")[1:]]
        q = hi["prompt"]
        a, b = hi["response"], lo["response"]
        require(q == lo["prompt"] and q not in prompts and a != b, "Invalid source pair")
        prompts.add(q)
        require(hi["correctness"] == 4 and lo["correctness"] in (0, 1), "Rating gap")
        labels[key] = {"good": 4, "bad": lo["correctness"]}
        lengths.append([len(a), len(b)])
        matches = lookup.get((q, frozenset((a, b))), [])
        old = prior[key]
        if not matches:
            require(all(old[k] is None for k in ("votes", "raw_preference", "orientation")),
                    "Unexpected missing votes")
            votes.append([0, 0, 0])
            continue
        require(len(matches) == 1, "Ambiguous preference match")
        row = matches[0]
        direction = np.sign(row["preference_strength"]) * (1 if row["response_2"] == b else -1)
        counts = vote_counts(row, b)
        total = sum(counts)
        require(total == old["votes"] and direction == old["orientation"] and
                (counts[2] + counts[1] / 2) / total == old["raw_preference"], "Vote mismatch")
        votes.append(counts)
    require(sum(sum(v) == 0 for v in votes) == 1, "Expected one missing preference")
    return labels, np.array(votes), np.array(lengths)


def read_table(path, labels, arm):
    """Columns are good/bad for scores or good_first/bad_first for comparisons."""
    score = arm == "scores"
    sides = ("good", "bad") if score else ("good_first", "bad_first")
    rows = {}
    with path.open(newline="", encoding="utf8") as stream:
        for r in csv.DictReader(stream):
            key, side = r["pair_id"], r["side" if score else "order"]
            require(key in labels and side in sides and (key, side) not in rows, "Row key")
            if score:
                value = int(r["score_0_4"])
                require(value in range(5) and int(r["human_correctness"]) == labels[key][side],
                        "Invalid score or mismatched label")
            else:
                require(r["choice"] in ("A", "B"), "Invalid choice")
                value = int((side == "good_first") != (r["choice"] == "A"))
                if arm == "ordinary":
                    require(r["preferred_side"] == ("bad" if value else "good"), "Choice side")
                    require(all(int(r[s + "_correctness"]) == y for s, y in labels[key].items()),
                            "Mismatched comparison labels")
                else:
                    require(int(r["picked_good"]) == 1 - value, "Choice orientation")
            rows[key, side] = value
    require(len(rows) == len(labels) * 2, "Incomplete table")
    return [[rows[k, s] for s in sides] for k in labels]


def inputs():
    hashes = {}
    labels, votes, lengths = human_data(hashes)
    panels = {}
    for arm, num, pattern in [
        ("scores", 33, "scores_{}_33a_bs1_nat.csv"),
        ("ordinary", 32, "choices_{}_exp32_pw_vllm.csv"),
        ("structured", 33, "choices_{}_33a_dcj_pw_nat.csv"),
    ]:
        panels[arm] = np.array([read_table(source(hashes, pattern.format(m), num), labels, arm)
                                for m in MODELS])
    return list(labels), votes, lengths, panels, hashes


def draws(n):
    frequencies = np.random.default_rng(SEED).multinomial(n, np.full(n, 1 / n), size=DRAWS)
    return np.vstack((np.ones(n), frequencies)) / n


def choose_lower(values):
    return (values[..., 0] < values[..., 1]) + .5 * (values[..., 0] == values[..., 1])


def expected_risks(scores, choices, lengths, p, w):
    """Return draw by model, plus the equally weighted panel in the final column."""
    score = choose_lower(scores)
    length = np.broadcast_to(choose_lower(lengths), score.shape)
    compare = choices.mean(axis=2)
    tie = score == .5
    rules = dict(S=score, L=length, C=compare, F=np.where(tie, length, score),
                 T=np.where(tie, compare, score))
    risks = {k: w @ (p * (1 - q) + (1 - p) * q).T for k, q in rules.items()}
    # Randomize k calls per model, recomputing the inclusion probability in each draw.
    fraction = w @ tie.T
    risks["U"] = fraction * risks["C"] + (1 - fraction) * risks["F"]
    risks["U_minus_T"] = risks["U"] - risks["T"]
    risks["F_minus_T"] = risks["F"] - risks["T"]
    risks["tie_rate"] = fraction
    risks["flip_rate"] = w @ (compare == .5).T
    return {k: np.column_stack((a, a.mean(axis=1))) for k, a in risks.items()}


GAINS = ("U_minus_T", "F_minus_T")


def simultaneous_radius(risks):
    contrasts = np.column_stack([risks[arm][g] for arm in ARMS for g in GAINS])
    deviations = np.abs(contrasts[1:] - contrasts[0]).max(axis=1)
    return float(np.quantile(deviations, .95))


def summarize(risks, radius=None):
    out = {}
    for arm, batch in risks.items():
        table = {k: {} for k in (*MODELS, "panel")}
        for metric, values in batch.items():
            intervals = np.quantile(values[1:], [.025, .975], axis=0).T
            for name, point, limits in zip(table, values[0], intervals):
                item = {"point": float(point), "ci95": limits.tolist()}
                if metric in GAINS and radius is not None:
                    item["simultaneous95"] = [float(point - radius), float(point + radius)]
                table[name][metric] = item
        out[arm] = table
    return out


def cost(n, ties):
    """Pair calls for one random order. Both orders double only comparison calls."""
    return {"decisions": n, "ties": ties, "rules": {
        name: {"score_calls": s, "one_order_comparisons": c, "both_order_comparisons": 2*c,
               "total_one_order": s+c, "total_both_orders": s+2*c}
        for name, s, c in [("S", 2*n, 0), ("L", 0, 0), ("F", 2*n, 0), ("C", 0, n),
                           ("T", 2*n, ties), ("U", 2*n, ties)]}}


def save_panel(path, ids, votes, lengths, data):
    with path.open("w", newline="", encoding="utf8") as f:
        out = csv.writer(f, lineterminator="\n")
        out.writerow("pair_id votes_hi votes_tie votes_lo chars_hi chars_lo model score_hi score_lo "
                     "ordinary_hi_first ordinary_lo_first structured_hi_first structured_lo_first".split())
        for j, k in enumerate(ids):
            for i, m in enumerate(MODELS):
                out.writerow([k, *votes[j], *lengths[j], m, *data["scores"][i, j],
                              *data["ordinary"][i, j], *data["structured"][i, j]])


def analyze(ids, votes, lengths, data, hashes):
    observed = votes.sum(axis=1) > 0
    n = int(observed.sum())
    p = (votes[observed, 2] + .5 * votes[observed, 1]) / votes[observed].sum(axis=1)
    scores = data["scores"]
    weights = draws(n)
    primary = {a: expected_risks(scores[:, observed], data[a][:, observed],
                                 lengths[observed], p, weights) for a in ARMS}
    radius = simultaneous_radius(primary)
    summary = summarize(primary, radius)
    bounds = {}
    w = draws(len(ids))
    for arm in ARMS:
        endpoints = []
        for value in (0., 1.):
            full = np.full(len(ids), value)
            full[observed] = p
            endpoints.append(expected_risks(scores, data[arm], lengths, full, w[:1]))
        bounds[arm] = {name: {g: sorted(float(d[g][0, j]) for d in endpoints) for g in GAINS}
                       for j, name in enumerate((*MODELS, "panel"))}
    correctness = {a: expected_risks(scores, data[a], lengths, np.zeros(len(ids)), w) for a in ARMS}
    costs = {}
    for label, mask in (("observed", observed), ("all", np.ones(len(ids), dtype=bool))):
        ties = (choose_lower(scores[:, mask]) == .5).sum(axis=1)
        costs[label] = {m: cost(int(mask.sum()), int(k)) for m, k in zip(MODELS, ties)}
        costs[label]["panel"] = cost(int(mask.sum()) * len(MODELS), int(ties.sum()))
    decision = [summary["ordinary"]["panel"][g]["simultaneous95"] for g in GAINS]
    verdict = ("supported" if all(lo > 0 for lo, hi in decision) else
               "contradicted" if any(hi < 0 for lo, hi in decision) else "inconclusive")
    return dict(seed=SEED, draws=DRAWS, numpy=np.__version__, sha256=hashes,
                prompts=n, missing=[k for k, flag in zip(ids, observed) if not flag],
                votes=dict(zip(("higher", "tie", "lower"), votes.sum(axis=0).tolist())),
                total_votes=int(votes.sum()), cost=costs, primary=summary,
                simultaneous_half_width=radius, verdict=verdict,
                full_gain_bounds=bounds, correctness=summarize(correctness))


def numerical_inputs(path):
    """Read the frozen numeric table with no access to raw labels, text or collectors."""
    pin = "050476162e73e9d30e0c102a0179f8f560a488e1d356905662c122cb1e75be99"
    require(hashlib.sha256(path.read_bytes()).hexdigest() == pin, "Numerical panel changed")
    with path.open(newline="", encoding="utf8") as f:
        records = list(csv.DictReader(f))
    ids = sorted({r["pair_id"] for r in records})
    require(len(ids) == 87 and len(records) == 87 * len(MODELS), "Panel size")
    by_id = {(r["pair_id"], r["model"]): r for r in records}

    def columns(*names):
        return np.array([[[int(by_id[k, m][col]) for col in names] for k in ids] for m in MODELS])

    votes = columns("votes_hi", "votes_tie", "votes_lo")
    lengths = columns("chars_hi", "chars_lo")
    require(np.all(votes == votes[0]) and np.all(lengths == lengths[0]), "Inconsistent metadata")
    data = {a: columns(a + "_hi_first", a + "_lo_first") for a in ARMS}
    data["scores"] = columns("score_hi", "score_lo")
    return ids, votes[0], lengths[0], data, {}


def verify():
    """Replay every numerical result, allowing only floating-point roundoff."""
    result = analyze(*numerical_inputs(HERE / "results/panel45.csv"))
    original = json.loads((HERE / "results/replay45.json").read_text())

    def check(x, y):
        if isinstance(x, dict):
            require(x.keys() == y.keys(), "Changed output fields")
            for k in x:
                check(x[k], y[k])
        elif isinstance(x, float) or isinstance(x, list) and x and isinstance(x[0], float):
            np.testing.assert_allclose(x, y, atol=1e-12, rtol=0)
        else:
            require(x == y, "Changed replay output")
    for k in ("numpy", "sha256"):
        result.pop(k)
        original.pop(k)
    check(result, original)
    print("All point estimates, intervals, bounds and counts reproduced.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verify", action="store_true", help="Check results using only panel45.csv")
    if parser.parse_args().verify:
        verify()
    else:
        args = inputs()
        result = analyze(*args)
        destination = HERE / "results" / "replay45.json"
        destination.parent.mkdir(exist_ok=True)
        save_panel(destination.with_name("panel45.csv"), *args[:4])
        destination.write_text(json.dumps(result, indent=2, sort_keys=True, allow_nan=False) + "\n")
        print(result["verdict"], destination)
