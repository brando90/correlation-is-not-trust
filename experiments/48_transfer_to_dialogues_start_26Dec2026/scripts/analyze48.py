"""Experiment 48. Validate all three complete logs before estimating any effects.

Run python3 scripts/analyze48.py or supply --root /path/to/results. The
bootstrap pairs all cells and families by the same underlying dialogue.
"""
import argparse
import csv
import hashlib
import io
import json
import math
from pathlib import Path
import re

import numpy as np
from scipy.special import softmax

HERE = Path(__file__).resolve().parent
OUT = HERE.parent / "results"
N, SEED, DRAWS = 800, 2026122649, 20_000
LABEL_SHA = "3cbc6ed2aeee4bfda0d4ef3cb0c4b7874dcf710489b7611d8d2c32e200286153"
BLIND_SHA = "a4e3aa8bb19718b386b63eb16f7a6167e352fa907a5e7365a6fa9927fc3cb22b"
COLLECTOR_SHA = "bcbde7f067f8243017321e341bea0435a98ab23e4fdbe74e3210d0a170bdd672"
REQUESTS_SHA = "abeefe5c60e04f9d663d6ade8ae631010b7b0e9a4f0f90f9624591d032112d0e"
MODELS = {
    "qwen": ("Qwen/Qwen2.5-3B-Instruct", "aa8e72537993ba99e69dfaafa59ed015b17504d1"),
    "phi": ("microsoft/Phi-3.5-mini-instruct", "2fe192450127e6a83f7441aef6e3ca586c338b77"),
    "smol": ("HuggingFaceTB/SmolLM2-1.7B-Instruct", "31b70e2e869a7173562077fd711b654946d38674"),
}
TEMPLATES = {
    "qwen": "cd8e9439f0570856fd70470bf8889ebd8b5d1107207f67a5efb46e342330527f",
    "phi": "78d976a442bcde2f0be15aafbb8e3050e1104f86732266f68403251b89982a90",
    "smol": "872be49dbb638044ad01b60388f48d469ff2980e5f0dccdc22ec907db54d0788",
}
IDS = {"qwen": [32, 33, 15, 16, 17, 18, 19],
       "phi": [29909, 29933, 29900, 29896, 29906, 29941, 29946],
       "smol": [49, 50, 32, 33, 34, 35, 36]}
RATINGS = ("s1", "s2")
CHOICES = ("000", "100", "010", "rep")
CELLS = RATINGS + CHOICES
PRIMARY = {"excess_label": .10, "direct_minus_margin_position": 0., "length_ties_minus_compare_ties": 0.}
POLICIES = ("scores", "expected_rating", "length", "length_ties", "compare_ties",
            "direct", "margin_position", "uniform_budget")


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def labels(root):
    raw = (root / "labels.csv").read_bytes()
    require(digest(raw) == LABEL_SHA, "Unexpected Experiment 48 labels")
    reader = csv.DictReader(io.StringIO(raw.decode("utf-8")))
    require(reader.fieldnames == ["key", "gold", "chars_1", "chars_2"], "Wrong labels header")
    rows = list(reader)
    require(len(rows) == N and len({r["key"] for r in rows}) == N, "Incorrect or duplicate keys")
    for r in rows:
        require(None not in r and None not in r.values() and re.fullmatch("[0-9a-f]{64}", r["key"])
                and r["gold"] in ("1", "2"), "Invalid key or label")
        require(all(re.fullmatch("[1-9][0-9]{0,3}", r[k]) for k in ("chars_1", "chars_2"))
                and int(r["chars_1"]) + int(r["chars_2"]) < 3000, "Invalid response length")
    require(sum(r["gold"] == "1" for r in rows) == N // 2, "Unbalanced assignment")
    return rows


def unique_fields(pairs):
    result = dict(pairs)
    require(len(result) == len(pairs), "Duplicate JSON field")
    return result


def numeric(x):
    return type(x) in (int, float) and abs(x) <= 1e100 and math.isfinite(x)


def validate_meta(meta, tag, raw, collector):
    required = {"model", "gpu", "torch", "transformers", "cuda", "dtype", "candidate_ids", "collector",
                "template", "blind", "requests", "rows", "sha", "seconds", "peak_bytes", "attempts"}
    require(isinstance(meta, dict) and set(meta) == required, f"{tag}: invalid metadata fields")
    require(meta["model"] == list(MODELS[tag]) and meta["dtype"] == "torch.bfloat16"
            and meta["gpu"] == "NVIDIA RTX A4000" and meta["transformers"] == "4.55.4"
            and meta["template"] == TEMPLATES[tag], f"{tag}: model, dtype or template mismatch")
    require(all(isinstance(meta[k], str) and meta[k].strip() for k in ("torch", "transformers", "cuda", "gpu")),
            f"{tag}: missing environment metadata")
    require(meta["sha"] == digest(raw) and meta["collector"] == collector and meta["blind"] == BLIND_SHA
            and meta["requests"] == REQUESTS_SHA, f"{tag}: log, collector, requests or input SHA mismatch")
    ids = meta["candidate_ids"]
    require(isinstance(ids, dict) and ids == dict(zip("AB01234", IDS[tag]))
            and all(type(t) is int for t in ids.values()), f"{tag}: candidate token mismatch")
    calls = N * len(CELLS)
    require(all(type(meta[k]) is int for k in ("rows", "peak_bytes", "attempts")) and
            meta["rows"] == calls and calls <= meta["attempts"] <= 2 * calls and meta["peak_bytes"] > 0
            and numeric(meta["seconds"]) and 0 < meta["seconds"] <= 7200, f"{tag}: invalid counts or runtime")


def load_panel(root, tag, rows, collector):
    """Bind by key and cell. Require exactly one literal repeat of 000 per prompt."""
    raw = (root / f"{tag}.jsonl").read_bytes()
    meta_bytes = (root / f"{tag}.meta.json").read_bytes()
    meta = json.loads(meta_bytes, object_pairs_hook=unique_fields)
    validate_meta(meta, tag, raw, collector)
    expected = {(r["key"], c) for r in rows for c in CELLS}
    data, hashes = {}, set()
    for line_num, line in enumerate(raw.splitlines(), 1):
        r = json.loads(line, object_pairs_hook=unique_fields)
        loc = f"{tag}:{line_num}"
        require(isinstance(r, dict) and set(r) == {"key", "cell", "logits", "n", "sha"},
                f"{loc} invalid record")
        key = (r["key"], r["cell"])
        require(all(isinstance(k, str) for k in key) and key in expected and key not in data,
                f"{loc} duplicate or unexpected key/cell")
        z = r["logits"]
        require(isinstance(z, list) and len(z) == (5 if r["cell"] in RATINGS else 2)
                and all(numeric(v) and abs(v) <= np.finfo(np.float32).max for v in z), f"{loc} invalid logits")
        h = r["sha"]
        require(isinstance(h, str) and re.fullmatch("[0-9a-f]{64}", h), f"{loc} invalid input hash")
        require(type(r["n"]) is int and 0 < r["n"] <= 131072, f"{loc} invalid token count")
        if r["cell"] != "rep":
            require(h not in hashes, f"{loc} duplicated input outside repeat control")
            hashes.add(h)
        data[key] = r
    require(data.keys() == expected, f"{tag}: incomplete ({len(data)}/{len(expected)} valid)")
    for row in rows:
        a, b = data[row["key"], "000"], data[row["key"], "rep"]
        require(a["sha"] == b["sha"] and a["n"] == b["n"], f"{tag}: repeat differs from 000")

    def matrix(cells, field):
        return np.asarray([[data[r["key"], c][field] for c in cells] for r in rows], dtype=float)

    audit = dict(sha256=digest(raw), meta_sha256=digest(meta_bytes), calls=len(data),
                 attempts=meta["attempts"], distinct_inputs=len(hashes),
                 input_tokens=sum(r["n"] for r in data.values()),
                 input_tokens_by_cell={c: int(matrix([c], "n").sum()) for c in CELLS})
    return dict(rating=matrix(RATINGS, "logits"), rating_tokens=matrix(RATINGS, "n"),
                choices=matrix(CHOICES, "logits"), choice_tokens=matrix(CHOICES, "n")), audit


def metrics(rating, choices, truth, chars, rating_tokens, choice_tokens):
    """Truth is True for response two. Columns follow 000, 100, 010, rep."""
    b = choices.argmax(axis=-1).astype(bool)  # First candidate A wins an exact tie.
    b_is_two = np.array([True, False, False, True])
    two = b == b_is_two
    error = (two != truth[:, None]).astype(float)
    repeat = (two[:, 0] != two[:, 3]).astype(float)
    switched = (two[:, 0] != two[:, 2]).astype(float)
    order = (two[:, 0] != two[:, 1]).astype(float)
    v = dict(repeat_switch=repeat, switch_label=switched, excess_label=switched - repeat,
             switch_position=order, excess_position=order - repeat, b_direct=b[:, :2].mean(1),
             b_all_layouts=b[:, :3].mean(1), two_direct=two[:, :2].mean(1),
             direct_logit_tie=(choices[:, :2, 0] == choices[:, :2, 1]).mean(1),
             error_100_minus_000=error[:, 1] - error[:, 0])
    for i, c in enumerate(CHOICES):
        v["b_" + c], v["two_" + c], v["error_" + c] = b[:, i], two[:, i], error[:, i]

    def loss(delta):
        return np.where(delta == 0, .5, (delta > 0) != truth)

    # Only 000 and 100 enter policy decisions. 010 and rep are diagnostic controls.
    margin = (choices[:, 0, 1] - choices[:, 0, 0]) + (choices[:, 1, 0] - choices[:, 1, 1])
    direct = error[:, :2].mean(1)
    scores = rating.argmax(axis=-1)
    delta = scores[:, 1] - scores[:, 0]
    tie = delta == 0
    point = loss(delta)
    length = loss(chars[:, 1] - chars[:, 0])
    expected = softmax(rating, axis=-1) @ np.arange(5)
    v.update(scores=point, expected_rating=loss(expected[:, 1] - expected[:, 0]),
             length=length, tie=tie, length_ties=np.where(tie, length, point),
             compare_ties=np.where(tie, direct, point), direct=direct,
             margin_position=loss(margin), margin_zero=margin == 0)
    # Store paired differences before averaging to avoid numerical cancellation.
    for comparator, policy in [("direct", "margin_position"), ("length_ties", "compare_ties"),
                               ("margin_position", "length"), ("margin_position", "expected_rating")]:
        v[comparator + "_minus_" + policy] = v[comparator] - v[policy]

    single = rating_tokens.sum(1)
    pair = choice_tokens[:, :2].mean(1)
    zeros, ones = np.zeros(len(tie)), np.ones(len(tie))
    for name in POLICIES:
        if name == "uniform_budget":
            continue
        if name == "length":
            calls, tokens = zeros, zeros
        elif name == "direct":
            calls, tokens = ones, pair
        elif name == "compare_ties":
            calls, tokens = 2 + tie.astype(int), single + tie * pair
        elif name == "margin_position":
            calls, tokens = 2 * ones, 2 * pair
        else:
            calls, tokens = 2 * ones, single
        v["calls_" + name], v["tokens_" + name] = calls, tokens
    return v


def bootstrap_weights():
    """Generate the same index stream as integers(N, size=(DRAWS,N)) in smaller chunks."""
    rng = np.random.default_rng(SEED)
    weights = np.ones((DRAWS + 1, N), dtype=float)
    for first in range(1, DRAWS + 1, 500):
        draw = rng.integers(N, size=(min(500, DRAWS + 1 - first), N))
        weights[first:first + len(draw)] = [np.bincount(row, minlength=N) for row in draw]
    return weights


def aggregates(values, weights):
    means = weights @ np.column_stack(list(values.values())) / weights.shape[1]
    result = dict(zip(values, means.T))
    # A uniformly chosen k-subset has inclusion probability k/n for every
    # occurrence within the resample. Re-evaluate k separately for each judge.
    frac = result["tie"]
    result["uniform_budget"] = (1 - frac) * result["length_ties"] + frac * result["direct"]
    result["uniform_budget_minus_compare_ties"] = result["uniform_budget"] - result["compare_ties"]
    result["calls_uniform_budget"] = 2 + frac
    result["tokens_uniform_budget"] = result["tokens_scores"] + frac * result["tokens_direct"]
    return result


def combine(samples, weights):
    """Equal weights on the three fixed models within each shared prompt draw."""
    require(samples.keys() == MODELS.keys(), "All three models required")
    by_family = {f: aggregates(v, weights) for f, v in samples.items()}
    panel = {k: np.mean([r[k] for r in by_family.values()], axis=0) for k in by_family["qwen"]}
    # Exact integer or half-integer numerators preserve the strict .10 boundary.
    for k in PRIMARY:
        sums = sum(v[k] for v in samples.values())
        panel[k] = (weights @ sums) / (len(samples) * weights.shape[1])
    return by_family, panel


def describe(draws):
    values = np.column_stack(list(draws.values()))
    bounds = np.percentile(values[1:], [2.5, 97.5], axis=0)
    stats = {k: [float(values[0, j]), *bounds[:, j].tolist()] for j, k in enumerate(draws)}
    costs = {k: dict(expected_calls=N * stats["calls_" + k][0],
                     expected_input_tokens=N * stats["tokens_" + k][0]) for k in POLICIES}
    return dict(metrics=stats, test_policy_cost=costs)


def decisions(panel):
    bounds, verdict = {}, {}
    tail = 2.5 / len(PRIMARY)
    for k, threshold in PRIMARY.items():
        lo, hi = np.percentile(panel[k][1:], [tail, 100 - tail]).tolist()
        bounds[k] = [lo, hi]
        verdict[k] = ("SUPPORTED" if lo > threshold else "CONTRADICTED" if hi < threshold else "UNRESOLVED")
    return bounds, verdict


def evaluate(root):
    rows = labels(root)
    collector = HERE / "collect48.py"
    if collector.exists():
        require(digest(collector.read_bytes()) == COLLECTOR_SHA, "Unexpected collector source")
    loaded = {tag: load_panel(root, tag, rows, COLLECTOR_SHA) for tag in MODELS}
    # No model is scored unless all three logs and their metadata pass validation.
    truth = np.array([r["gold"] == "2" for r in rows])
    chars = np.array([[int(r["chars_1"]), int(r["chars_2"])] for r in rows])
    samples = {f: metrics(**data, truth=truth, chars=chars) for f, (data, _) in loaded.items()}
    by_family, panel = combine(samples, bootstrap_weights())
    families = {}
    for f, draws in by_family.items():
        counts = {k: int(samples[f][k].sum()) for k in ("switch_label", "repeat_switch", "switch_position", "tie")}
        families[f] = dict(**describe(draws), audit=loaded[f][1], counts=counts)
    simultaneous, verdict = decisions(panel)
    return dict(test_prompts=N, labels_sha256=LABEL_SHA, blind_sha256=BLIND_SHA, collector_sha256=COLLECTOR_SHA,
                requests_sha256=REQUESTS_SHA, seed=SEED, draws=DRAWS, primary_thresholds=PRIMARY,
                family_size=len(PRIMARY), interval_format=["estimate", "marginal_lower95", "marginal_upper95"],
                contrast="X_minus_Y is error of X minus error of Y. Positive primary gains favor the proposal.",
                costs="Metrics are per dialogue. Policy totals integrate over random orders and allocations. "
                      "Panel totals are means across models. Physical calls and tokens are in each audit.",
                families=families, panel=dict(**describe(panel), simultaneous95=simultaneous), verdict=verdict)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=OUT, help="Directory with labels, three logs and metadata")
    parser.add_argument("--out", type=Path, help="Defaults to ROOT/analysis48.json")
    args = parser.parse_args()
    target = args.out or args.root / "analysis48.json"
    result = evaluate(args.root)
    target.write_text(json.dumps(result, allow_nan=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    for k, outcome in result["verdict"].items():
        print(k, result["panel"]["metrics"][k][0], result["panel"]["simultaneous95"][k], outcome)


if __name__ == "__main__":
    main()
