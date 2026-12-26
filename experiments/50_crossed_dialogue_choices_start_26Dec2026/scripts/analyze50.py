"""Experiment 50. Text-free audit of the full comparison panel and rating controls.

Run python3 scripts/analyze50.py [--root results] [--out analysis50.json].
Only NumPy and the standard library are required. No fitting or inference.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import math
from pathlib import Path
import re

import numpy as np

HERE = Path(__file__).resolve().parent
N, DRAWS, SEED = 800, 20_000, 2026122651
LABEL_SHA = "55826a26fb1e53b1155e242f77d43a3fb02d83fcab127ace6348ede44c44fdd3"
BLIND_SHA = "f717f5cda49835e3d35d8a2c0d96146405afe7eabea443bc36734a702cc3310c"
MANIFEST_SHA = "9fee3e4063e27ccb718045cb710564a7649036ff738c75682d4e1f46450fae52"
REQUESTS_SHA = "bcbde7f067f8243017321e341bea0435a98ab23e4fdbe74e3210d0a170bdd672"
COLLECTOR_SHA = "3cc7d50619926e6972800d82480e312c751bb1c122cd61add94bac4368887902"
TEMPLATE_SHA = "cd8e9439f0570856fd70470bf8889ebd8b5d1107207f67a5efb46e342330527f"
PAD, EOS, MAX_PADDED_TOKENS = 151643, [151645, 151643], 3072
MODEL = ["Qwen/Qwen2.5-7B-Instruct", "a09a35458c702b33eeacc393d103063234e8bc28"]
RATINGS = ("s1", "s2")
LAYOUTS = tuple(f"{i:03b}" for i in range(8))
CHOICES = LAYOUTS + ("rep",)
CELLS = RATINGS + CHOICES
PRIMARY = {"expected_minus_margin": 0., "voting_minus_margin": 0.,
           "switch_reduction": .10, "generated_excess": .10}
POLICIES = {"length": 0, "scores": 2, "expected": 2, "direct": 1, "voting": 2, "margin": 2}


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def require(ok, message):
    if not ok:
        raise ValueError(message)


def unique_fields(pairs):
    result = dict(pairs)
    require(len(result) == len(pairs), "Duplicate JSON field")
    return result


def number(x):
    return type(x) in (int, float) and abs(x) < 1e100 and math.isfinite(x)


def hash_string(x):
    return type(x) is str and re.fullmatch("[0-9a-f]{64}", x) is not None


def labels(root):
    raw = (root / "labels.csv").read_bytes()
    require(digest(raw) == LABEL_SHA, "Unrecognized labels")
    manifest = root / "manifest.json"
    if manifest.is_file():
        require(digest(manifest.read_bytes()) == MANIFEST_SHA, "Manifest changed")
    reader = csv.DictReader(io.StringIO(raw.decode("utf-8")))
    require(reader.fieldnames == ["key", "gold", "chars_1", "chars_2"], "Incorrect label header")
    rows = list(reader)
    require(len(rows) == N and len({r["key"] for r in rows}) == N, "Incorrect or duplicate keys")
    for r in rows:
        require(None not in r and None not in r.values() and hash_string(r["key"])
                and r["gold"] in ("1", "2"), "Invalid key or preference")
        require(all(re.fullmatch("[1-9][0-9]{0,3}", r[k]) for k in ("chars_1", "chars_2"))
                and int(r["chars_1"]) + int(r["chars_2"]) < 3000, "Invalid character counts")
    require(sum(r["gold"] == "1" for r in rows) == N // 2, "Assignment imbalance")
    return rows


def pinned():
    return dict(model=MODEL, gpu="NVIDIA RTX A4000", torch="2.7.0+cu126", transformers="4.55.4",
                cuda="12.6", dtype="torch.bfloat16", template=TEMPLATE_SHA, collector=COLLECTOR_SHA,
                blind=BLIND_SHA, requests=REQUESTS_SHA, pad=PAD, eos=EOS, max_padded_tokens=MAX_PADDED_TOKENS,
                candidate_ids=dict(zip("AB01234", [32, 33, 15, 16, 17, 18, 19])))


def validate_meta(meta, raw):
    config = pinned()
    require(isinstance(meta, dict) and set(meta) == set(config) | {"rows", "sha", "seconds", "peak_bytes", "attempts"},
            "Unexpected metadata fields")
    require(type(meta["max_padded_tokens"]) is int and meta["max_padded_tokens"] in (3072, 1536),
            "Invalid initial or recovery batch cap")
    config["max_padded_tokens"] = meta["max_padded_tokens"]
    for k, v in config.items():
        require(json.dumps(v, sort_keys=True) == json.dumps(meta[k], sort_keys=True), f"Invalid {k}")
    require(meta["sha"] == digest(raw), "Log digest mismatch")
    calls = N * len(CELLS)
    require(all(type(meta[k]) is int for k in ("rows", "attempts", "peak_bytes"))
            and meta["rows"] == calls <= meta["attempts"] <= 2*calls and meta["peak_bytes"] > 0
            and number(meta["seconds"]) and 0 < meta["seconds"] <= 7200, "Invalid counts or time")


def load_panel(root, rows):
    source = HERE / "collect50.py"
    if source.is_file():
        require(digest(source.read_bytes()) == COLLECTOR_SHA, "Collector changed")
    raw = (root / "qwen.jsonl").read_bytes()
    meta_raw = (root / "qwen.meta.json").read_bytes()
    meta = json.loads(meta_raw, object_pairs_hook=unique_fields)
    validate_meta(meta, raw)
    expected = {(r["key"], c) for r in rows for c in CELLS}
    require(raw.endswith(b"\n"), "Truncated journal")
    data, hashes = {}, set()
    for line_num, line in enumerate(raw.splitlines(), 1):
        r = json.loads(line, object_pairs_hook=unique_fields)
        loc = f"Record {line_num}"
        require(isinstance(r, dict) and set(r) == {"key", "cell", "n", "sha", "logits", "verdict", "generated"},
                f"{loc} fields")
        key = (r["key"], r["cell"])
        require(all(type(x) is str for x in key) and key in expected and key not in data,
                f"{loc} duplicate or unexpected key/cell")
        single = r["cell"] in RATINGS
        z, g, v = r["logits"], r["generated"], r["verdict"]
        require(type(z) is list and len(z) == (5 if single else 2)
                and all(number(x) and abs(x) <= float(np.finfo(np.float32).max) for x in z), f"{loc} logits")
        require(type(g) is int and ((g == 0 and v is None) if single
                else (1 <= g <= 16 and v in (None, "A", "B"))), f"{loc} generation")
        require(type(r["n"]) is int and 0 < r["n"] <= MAX_PADDED_TOKENS and hash_string(r["sha"]),
                f"{loc} invalid input")
        if r["cell"] != "rep":
            require(r["sha"] not in hashes, f"{loc} duplicated input outside 000/rep")
            hashes.add(r["sha"])
        data[key] = r
    require(data.keys() == expected, f"Incomplete log ({len(data)}/{len(expected)})")
    for row in rows:
        orig, rep = (data[row["key"], c] for c in ("000", "rep"))
        require(orig["sha"] == rep["sha"] and orig["n"] == rep["n"], "Repeat changed")

    def matrix(cells, field, dtype=float):
        return np.array([[data[r["key"], c][field] for c in cells] for r in rows], dtype=dtype)

    inputs, outputs = matrix(CELLS, "n", int), matrix(CELLS, "generated", int)
    audit = dict(metadata=meta, sha256=digest(raw), meta_sha256=digest(meta_raw), calls=len(data),
                 attempts=meta["attempts"],
                 distinct_inputs=len(hashes), rating_calls=2*N, comparison_calls=9*N,
                 input_tokens=int(inputs.sum()), generated_tokens=int(outputs.sum()),
                 rating_tokens_discarded=2*N, total_decode_steps=int(outputs.sum())+2*N,
                 input_tokens_by_cell=dict(zip(CELLS, inputs.sum(axis=0).tolist())),
                 generated_tokens_by_cell=dict(zip(CELLS, outputs.sum(axis=0).tolist())))
    return dict(rating=matrix(RATINGS, "logits"), choices=matrix(CHOICES, "logits"),
                generated=matrix(CHOICES, "verdict", object), tokens=inputs, output_tokens=outputs), audit


def metrics(rating, choices, generated, tokens, output_tokens, truth, chars):
    """Average within prompt. Axes after prompt are order, field, instruction."""
    n = len(truth)
    truth = np.asarray(truth, bool)
    first, second = np.asarray(chars, dtype=int).T
    def loss(d):
        return np.where(d == 0, .5, (d > 0) != truth)
    def avg(x):
        return x.reshape(n, -1).mean(axis=1)

    # B refers to the second response iff text order and field order coincide.
    sign = np.array([1 if c[0] == c[1] else -1 for c in LAYOUTS]).reshape(2, 2, 2)
    pair = np.asarray(choices, float)[:, :8].reshape(n, 2, 2, 2, 2)
    d = pair[..., 1] - pair[..., 0]
    b = d > 0  # A wins a tie.
    two = b == (sign > 0)
    error = two != truth[:, None, None, None]
    repeat = (choices[:, 8, 1] > choices[:, 8, 0]) != two[:, 0, 0, 0]
    combined = (sign*d).sum(axis=1)
    zero = combined == 0
    uncertain = zero.any(axis=1)
    changed = two[:, :, 0] != two[:, :, 1]
    opposite = (np.sign(combined[:, 0])*np.sign(combined[:, 1])) < 0
    agree = two[:, 0] == two[:, 1]
    length = loss(second-first)
    rating = np.asarray(rating, float)
    weights = np.exp(rating - rating.max(axis=-1, keepdims=True))
    means = (weights / weights.sum(axis=-1, keepdims=True)) @ np.arange(5)
    modes = rating.argmax(axis=-1)
    v = dict(length=length, scores=loss(modes[:, 1] - modes[:, 0]),
             expected=loss(means[:, 1] - means[:, 0]), expected_tie=means[:, 1] == means[:, 0],
             direct=avg(error), voting=avg(np.where(agree, error[:, 0], length[:, None, None])),
             margin=avg(np.where(zero, .5, (combined > 0) != truth[:, None, None])),
             disagreement=avg(~agree), switch_label=avg(changed), repeat_switch=repeat,
             switch_instruction=avg(two[..., 0] != two[..., 1]),
             switch_position=avg(two[:, 0] != two[:, 1]),
             margin_switch_lower=avg(opposite), margin_switch_upper=avg(opposite | uncertain),
             margin_zero=avg(zero), margin_either_zero=avg(uncertain), margin_any_zero=zero.any(axis=(1, 2)),
             direct_logit_tie=avg(d == 0), b_all_layouts=avg(b), two_all_layouts=avg(two))
    v.update(expected_minus_margin=v["expected"]-v["margin"], voting_minus_margin=v["voting"]-v["margin"],
             direct_minus_margin=v["direct"]-v["margin"], excess_label=v["switch_label"]-repeat,
             switch_reduction=v["switch_label"]-v["margin_switch_upper"])
    for i, cell in enumerate(CHOICES):
        v["b_"+cell] = choices[:, i, 1] > choices[:, i, 0]

    # Missing parses only widen the bounds. Never delete a prompt or renormalize the primary.
    gb = generated == "B"
    valid = (generated == "A") | gb
    usable, g_b = (x[:, :8].reshape(n, 2, 2, 2) for x in (valid, gb))
    observed = usable[:, :, 0] & usable[:, :, 1]
    gtwo = g_b == (sign > 0)
    gchange = gtwo[:, :, 0] != gtwo[:, :, 1]
    rep_known = valid[:, 0] & valid[:, 8]
    rep_change = gb[:, 0] != gb[:, 8]
    v.update(generated_coverage=avg(usable), generated_all_valid=valid.all(axis=1),
             generated_pair_coverage=avg(observed), generated_repeat_coverage=rep_known,
             generated_switch_lower=avg(gchange & observed), generated_switch_upper=avg(gchange | ~observed),
             generated_repeat_lower=rep_change & rep_known, generated_repeat_upper=rep_change | ~rep_known,
             generated_b_lower=avg(g_b), generated_b_upper=avg(g_b | ~usable),
             generated_diff_lower=avg((g_b != b) & usable), generated_diff_upper=avg((g_b != b) | ~usable))
    for i, cell in enumerate(CHOICES):
        v["generated_coverage_"+cell] = valid[:, i]
        v["generated_b_lower_"+cell] = gb[:, i]
        v["generated_b_upper_"+cell] = gb[:, i] | ~valid[:, i]
    v["generated_excess_lower"] = v["generated_switch_lower"] - v["generated_repeat_upper"]
    v["generated_excess_upper"] = v["generated_switch_upper"] - v["generated_repeat_lower"]
    require(np.all(v["generated_excess_lower"] <= v["generated_excess_upper"]), "Inverted bounds")

    # Policy costs refer to one random context per dialogue, separate from physical collection.
    single = tokens[:, :2].sum(axis=1)
    one = tokens[:, 2:10].mean(axis=1)
    v.update(tokens_length=np.zeros(n), tokens_scores=single, tokens_expected=single, tokens_direct=one,
             tokens_voting=2*one, tokens_margin=2*one, generated_tokens_direct=output_tokens[:, 2:10].mean(axis=1))
    return v


def bootstrap(v):
    """One NumPy stream over complete prompts, sharing draws for all endpoints."""
    x = np.column_stack(list(v.values())).astype(float)
    n = len(x)
    rng = np.random.default_rng(SEED)
    stats = np.empty((DRAWS+1, len(v)))
    stats[0] = x.mean(axis=0)
    for start in range(1, DRAWS+1, 500):
        size = min(500, DRAWS+1-start)
        rows = rng.integers(n, size=(size, n))
        weights = np.asarray([np.bincount(r, minlength=n) for r in rows], dtype=float)
        stats[start:start+size] = (weights @ x) / n
    return dict(zip(v, stats.T))


def decision(samples):
    """Simultaneous two-sided percentile bounds for all four primary questions."""
    tail = .025 / len(PRIMARY)
    bounds, verdicts = {}, {}
    for name, threshold in PRIMARY.items():
        low, high = ((name+"_lower", name+"_upper") if name == "generated_excess" else (name, name))
        lo = float(np.quantile(samples[low][1:], tail))
        hi = float(np.quantile(samples[high][1:], 1-tail))
        bounds[name] = [lo, hi]
        verdicts[name] = ("SUPPORTED" if lo > threshold else "CONTRADICTED" if hi < threshold else "UNRESOLVED")
    first = [verdicts[k] for k in PRIMARY if k != "generated_excess"]
    joint = ("SUPPORTED" if all(v == "SUPPORTED" for v in first) else
             "CONTRADICTED" if "CONTRADICTED" in first else "UNRESOLVED")
    return bounds, verdicts, dict(joint=joint, generated=verdicts["generated_excess"])


def evaluate(root):
    root = Path(root)
    rows = labels(root)
    panel, audit = load_panel(root, rows)
    truth = np.array([r["gold"] == "2" for r in rows])
    chars = np.array([[int(r["chars_1"]), int(r["chars_2"])] for r in rows])
    v = metrics(**panel, truth=truth, chars=chars)
    samples = bootstrap(v)
    bounds, primary, verdict = decision(samples)
    marginal = {k: [float(x[0]), *np.quantile(x[1:], [.025, .975]).tolist()] for k, x in samples.items()}
    costs = {name: dict(expected_calls=N*calls, expected_input_tokens=float(v["tokens_"+name].sum()))
             for name, calls in POLICIES.items()}
    generated = panel["generated"]
    counts = dict(label_switches=int(v["switch_label"].sum()*4), label_pairs=4*N,
                  repeat_switches=int(v["repeat_switch"].sum()), repeat_pairs=N,
                  strict_margin_switches=int(v["margin_switch_lower"].sum()*2),
                  uncertain_margin_switches=int(v["margin_either_zero"].sum()*2), margin_pairs=2*N,
                  margin_zero=int(v["margin_zero"].sum()*4), contexts=4*N,
                  known_generated_pairs=int(v["generated_pair_coverage"].sum()*4),
                  known_generated_switches=int(v["generated_switch_lower"].sum()*4),
                  known_generated_repeats=int(v["generated_repeat_coverage"].sum()),
                  known_generated_repeat_switches=int(v["generated_repeat_lower"].sum()),
                  by_cell={c: dict(logit_B=int(v["b_"+c].sum()), generated_A=int((generated[:, i]=="A").sum()),
                                   generated_B=int((generated[:, i]=="B").sum()),
                                   invalid=sum(x is None for x in generated[:, i])) for i,c in enumerate(CHOICES)})
    return dict(test_prompts=N, draws=DRAWS, seed=SEED, labels_sha256=LABEL_SHA, metadata=audit.pop("metadata"),
                costs="Test policy totals average over contexts. Physical input and output counts cover "
                      "successful requests without padding. Generated tokens cover paired comparisons "
                      "through EOS. Rating calls discard one generated token each.",
                family_size=len(PRIMARY), tail=.025/len(PRIMARY), primary_thresholds=PRIMARY,
                interval_format=["estimate", "marginal_lower95", "marginal_upper95"],
                metrics=marginal, simultaneous95=bounds, primary=primary, verdict=verdict,
                counts=counts, audit=audit, test_policy_cost=costs)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root", type=Path, default=HERE.parent / "results")
    p.add_argument("--out", type=Path)
    args = p.parse_args()
    data = evaluate(args.root)
    target = args.out or args.root / "analysis50.json"
    target.write_text(json.dumps(data, allow_nan=False, indent=2, sort_keys=True)+"\n")
    print(json.dumps({k: data[k] for k in ("verdict", "simultaneous95")}))


if __name__ == "__main__":
    main()
