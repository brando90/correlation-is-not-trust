"""Numerical replay of Experiment 52 with frozen sibling methods. NumPy and SciPy only.

Run python3 scripts/analyze52.py [--root results] [--out analysis52.json].
No model, tokenizer, text payload or earlier model outcomes are needed.
"""
import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
EXPS = HERE.parents[1]
if EXPS.name != "experiments":
    EXPS = Path(os.environ.get("EXPS52", Path.cwd() / "experiments"))
SEED, DRAWS = 2026122652, 20000
REFIT_SEED, REFITS = 2026122653, 1000
PRIMARY = {"gain_rps": 0., "over_length_rps": 0., "generated_excess": .10}
RPS_GAINS = ("gain_rps", "length_gain_rps", "over_length_rps")
MANIFEST = "07c9fab4b5d86abd1a49a6a64a71840f244d5a8cee93bbb4c248131dffdc0209"
BLIND = "f83186c97820778e5ec1392da27c7f720c019d5b6611367f6d89cbe1938c0560"
BUILDER = "abeefe5c60e04f9d663d6ade8ae631010b7b0e9a4f0f90f9624591d032112d0e"
COLLECTOR = "a82ec1111cdc1fc9ec0e0bda9a3ba72d48b68acf521ceffe9046d545b7a32db7"
PLAN = "cacafc134b07a957a9dcfd736f186ee61dc92455593f16472eeec30b7188cb18"


def folder(number):
    path, = EXPS.glob(f"{number}_*")
    return path


def sibling(number, sha):
    path = folder(number) / "scripts" / f"analyze{number}.py"
    if hashlib.sha256(path.read_bytes()).hexdigest() != sha:
        raise ValueError(f"Changed Experiment {number} analysis")
    spec = importlib.util.spec_from_file_location(path.stem, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


a44 = sibling(44, "7e22e3fc86febc1a91d5e03c4f4cd96fbc50a6deff2d12ababd047c053192549")
a50 = sibling(50, "07229b50b57756d8a0ae4df96572935daab741a9c87a058ce3f0684803f991d7")
DEV, TEST = a44.DEV, a44.TEST
RATINGS, CHOICES, CELLS = a50.RATINGS, a50.CHOICES, a50.CELLS
CALLS = DEV * len(RATINGS) + TEST * len(CELLS)
digest, require = a50.digest, a50.require


def labels():
    root = folder(44) / "results"
    require(digest((root / "manifest.json").read_bytes()) == MANIFEST, "Manifest changed")
    require(digest((folder(44) / "scripts/collect44.py").read_bytes()) == BUILDER, "Request builder changed")
    require(digest((folder(52) / "scripts/collect52.py").read_bytes()) == COLLECTOR, "Collector changed")
    return a44.labels(root)


def pinned():
    return dict(a50.pinned(), requests=BUILDER, collector=COLLECTOR, blind=BLIND)


def validate_meta(meta, raw):
    cfg = pinned()
    require(isinstance(meta, dict) and set(meta) == set(cfg) | {"rows", "sha", "seconds", "peak_bytes", "attempts"},
            "Unexpected metadata fields")
    cap = meta["max_padded_tokens"]
    require(type(cap) is int and cap in (3072, 1536), "Invalid batch cap")
    cfg["max_padded_tokens"] = cap
    for k, v in cfg.items():
        require(json.dumps(v, sort_keys=True) == json.dumps(meta[k], sort_keys=True), f"Invalid {k}")
    require(meta["sha"] == digest(raw), "Log digest mismatch")
    require(all(type(meta[k]) is int for k in ("rows", "attempts", "peak_bytes"))
            and meta["rows"] == CALLS <= meta["attempts"] <= 2*CALLS and meta["peak_bytes"] > 0
            and a50.number(meta["seconds"]) and 0 < meta["seconds"] <= 7200, "Invalid counts or time")


def load_panel(root, rows):
    raw = (root / "qwen.jsonl").read_bytes()
    meta_raw = (root / "qwen.meta.json").read_bytes()
    meta = json.loads(meta_raw, object_pairs_hook=a50.unique_fields)
    validate_meta(meta, raw)
    require(raw.endswith(b"\n"), "Truncated journal")
    expected = {(r["key"], c) for r in rows for c in (RATINGS if r["fold"] == "dev" else CELLS)}
    data, hashes = {}, set()
    for i, line in enumerate(raw.splitlines(), 1):
        r = json.loads(line, object_pairs_hook=a50.unique_fields)
        loc = f"Record {i}"
        require(isinstance(r, dict) and set(r) == {"key", "cell", "n", "sha", "logits", "verdict", "generated"},
                f"{loc} fields")
        key = r["key"], r["cell"]
        require(all(type(x) is str for x in key) and key in expected and key not in data,
                f"{loc} duplicate or unexpected key/cell")
        single = r["cell"] in RATINGS
        z, g, v = r["logits"], r["generated"], r["verdict"]
        require(type(z) is list and len(z) == (5 if single else 2)
                and all(a50.number(x) and abs(x) <= float(np.finfo(np.float32).max) for x in z), f"{loc} logits")
        require(type(g) is int and ((g == 0 and v is None) if single
                else (1 <= g <= 16 and v in (None, "A", "B"))), f"{loc} generation")
        require(type(r["n"]) is int and 0 < r["n"] <= 1536 and a50.hash_string(r["sha"]), f"{loc} input")
        if r["cell"] != "rep":
            require(r["sha"] not in hashes, f"{loc} repeated input outside 000/rep")
            hashes.add(r["sha"])
        data[key] = r
    require(data.keys() == expected, f"Incomplete log ({len(data)}/{len(expected)})")
    test = rows[DEV:]
    for row in test:
        orig, rep = (data[row["key"], c] for c in ("000", "rep"))
        require(orig["sha"] == rep["sha"] and orig["n"] == rep["n"], "Repeat changed")
    ids = sorted((key, cell, r["n"], r["sha"]) for (key, cell), r in data.items())
    require(digest(json.dumps(ids, separators=(",", ":")).encode()) == PLAN, "Input plan changed")

    def matrix(rs, cells, field, dtype=float):
        return np.array([[data[r["key"], c][field] for c in cells] for r in rs], dtype=dtype)

    inputs, outputs = matrix(test, CELLS, "n", int), matrix(test, CELLS, "generated", int)
    dev_tokens = matrix(rows[:DEV], RATINGS, "n", int)
    singles = 2*len(rows)
    per_cell = inputs.sum(0)
    per_cell[:2] += dev_tokens.sum(0)
    audit = dict(metadata=meta, sha256=digest(raw), meta_sha256=digest(meta_raw), plan_sha256=PLAN,
                 calls=len(data), attempts=meta["attempts"], distinct_inputs=len(hashes),
                 rating_calls=singles, comparison_calls=9*TEST, development_input_tokens=int(dev_tokens.sum()),
                 input_tokens=int(per_cell.sum()), generated_tokens=int(outputs.sum()),
                 rating_tokens_discarded=singles, total_decode_steps=int(outputs.sum())+singles,
                 input_tokens_by_cell=dict(zip(CELLS, per_cell.tolist())),
                 generated_tokens_by_cell=dict(zip(CELLS, outputs.sum(0).tolist())))
    return dict(rating=matrix(rows, RATINGS, "logits"), choices=matrix(test, CHOICES, "logits"),
                generated=matrix(test, CHOICES, "verdict", object), tokens=inputs, output_tokens=outputs), audit


def forecasts(support, modes, chars, y, dev):
    """Every feature and the empirical constant see the same resampled development pairs."""
    constant = support["constants"](y[dev], y[DEV:], 4)
    model = a44.gains(support, modes, y, dev, constant)
    length = a44.gains(support, chars, y, dev, constant)
    return dict(model, **{"length_"+k: x for k, x in length.items()},
                constant_rps=constant[0], constant_ce=constant[1],
                over_length_rps=length["rps"] - model["rps"], over_length_ce=length["ce"] - model["ce"])


def refit(support, modes, chars, y):
    rng = np.random.default_rng(REFIT_SEED)
    devs = rng.integers(DEV, size=(REFITS, DEV))
    tests = rng.integers(TEST, size=(REFITS, TEST))
    draws = {name: np.empty((REFITS, 2)) for name in RPS_GAINS}
    for i, dev in enumerate(devs):
        values = forecasts(support, modes, chars, y, dev)
        for name in RPS_GAINS:
            gain = values[name]
            draws[name][i] = gain.mean(), gain[tests[i]].mean()
    return {k: dict(development_only95=np.percentile(x[:, 0], [2.5, 97.5]).tolist(),
                    development_and_test95=np.percentile(x[:, 1], [2.5, 97.5]).tolist())
            for k, x in draws.items()}


def policies(rating, choices, generated, tokens, output_tokens, truth, chars):
    """Test data only. Repeat is the ninth comparison, and never a ninth primary layout."""
    v = a50.metrics(rating, choices, generated, tokens, output_tokens, truth, chars)
    other = a44.metrics(rating, choices[:, :8], choices[:, 8], truth, chars, tokens[:, :2], tokens[:, 2:10])
    for key in v.keys() & other.keys():
        require(np.array_equal(v[key], other[key]), f"Policy disagreement for {key}")
    v.update(other)
    require(np.array_equal(v["margin"], v["margin_position"]), "Order margins disagree")
    require(np.array_equal(v["expected"], v["expected_rating"]), "Expected rating decisions disagree")
    for k, calls in a50.POLICIES.items():
        v["calls_"+k] = np.full(len(truth), calls)
    idx = np.arange(8)
    known = (generated[:, :8] == "A") | (generated[:, :8] == "B")
    b_is_two = ((idx & 4) != 0) == ((idx & 2) != 0)
    two = (generated[:, :8] == "B") == b_is_two
    for name, mask in (("position", 4), ("label", 2), ("instruction", 1)):
        left = idx[(idx & mask) == 0]
        right = left ^ mask
        observed = known[:, left] & known[:, right]
        changed = two[:, left] != two[:, right]
        prefix = "generated_" + ("" if name == "label" else name + "_")
        values = dict(pair_coverage=observed.mean(1), switch_lower=(changed & observed).mean(1),
                      switch_upper=(changed | ~observed).mean(1))
        values["excess_lower"] = values["switch_lower"] - v["generated_repeat_upper"]
        values["excess_upper"] = values["switch_upper"] - v["generated_repeat_lower"]
        for key, x in values.items():
            if name == "label":
                require(np.array_equal(v[prefix+key], x), "Field orientation mismatch")
            else:
                v[prefix+key] = x
    return v


def bootstrap(v):
    rng = np.random.default_rng(SEED)
    samples = rng.integers(TEST, size=(DRAWS, TEST))
    counts = np.stack([np.bincount(row, minlength=TEST) for row in samples])
    return a44.aggregates(v, np.vstack((np.ones(TEST), counts)))


def decision(samples):
    """First row is the estimate. All three registered questions form one family."""
    tail = .025 / len(PRIMARY)
    bounds, status = {}, {}
    for key, threshold in PRIMARY.items():
        low, high = ((key+"_lower", key+"_upper") if key == "generated_excess" else (key, key))
        lo = float(np.quantile(samples[low][1:], tail))
        hi = float(np.quantile(samples[high][1:], 1-tail))
        require(lo <= hi, "Invalid interval")
        bounds[key] = [lo, hi]
        status[key] = "SUPPORTED" if lo > threshold else "CONTRADICTED" if hi < threshold else "UNRESOLVED"
    joint = ("SUPPORTED" if all(x == "SUPPORTED" for x in status.values()) else
             "CONTRADICTED" if "CONTRADICTED" in status.values() else "UNRESOLVED")
    return bounds, status, joint


def counts(v, generated):
    by_cell = {c: dict(logit_B=int(v["b_"+c].sum()), generated_A=int((generated[:, i]=="A").sum()),
                       generated_B=int((generated[:, i]=="B").sum()), invalid=sum(x is None for x in generated[:, i]))
               for i, c in enumerate(CHOICES)}
    out = dict(by_cell=by_cell, generated_total=generated.size,
               generated_valid=int(((generated == "A") | (generated == "B")).sum()),
               repeat_switches=int(v["repeat_switch"].sum()), repeat_pairs=TEST,
               known_generated_repeats=int(v["generated_repeat_coverage"].sum()),
               known_generated_repeat_switches=int(v["generated_repeat_lower"].sum()),
               strict_margin_switches=int(v["margin_switch_lower"].sum()*2),
               uncertain_margin_switches=int(v["margin_either_zero"].sum()*2), margin_pairs=2*TEST,
               margin_zero=int(v["margin_zero"].sum()*4), contexts=4*TEST, rating_ties=int(v["tie"].sum()))
    for name in ("label", "position", "instruction"):
        prefix = "generated_" + ("" if name == "label" else name + "_")
        out[name+"_switches"] = int(v["switch_"+name].sum()*4)
        out[name+"_pairs"] = 4*TEST
        out["known_"+prefix+"pairs"] = int(v[prefix+"pair_coverage"].sum()*4)
        out["known_"+prefix+"switches"] = int(v[prefix+"switch_lower"].sum()*4)
    return out


def evaluate(root):
    rows = labels()
    panel, audit = load_panel(Path(root), rows)
    support = a44.calibration()
    def matrix(name):
        return np.array([[int(r[name+s]) for s in ("_1", "_2")] for r in rows])
    chars, y = matrix("chars"), matrix("helpfulness")
    truth = np.array([int(r["preference_strength"]) > 0 for r in rows[DEV:]])
    rating = panel.pop("rating")
    modes = rating.argmax(axis=-1)
    v = policies(rating[DEV:], **panel, truth=truth, chars=chars[DEV:])
    v.update(forecasts(support, modes, chars, y, np.arange(DEV)))
    samples = bootstrap(v)
    bounds, primary, verdict = decision(samples)
    marginal = {k: [float(x[0]), *np.quantile(x[1:], [.025, .975]).tolist()] for k, x in samples.items()}
    costs = {name: dict(expected_calls=float(samples["calls_"+name][0]*TEST),
                        expected_input_tokens=float(samples["tokens_"+name][0]*TEST))
             for name in sorted(set(a44.POLICIES) | set(a50.POLICIES))}
    return dict(development_prompts=DEV, test_prompts=TEST, draws=DRAWS, seed=SEED,
                refit_draws=REFITS, refit_seed=REFIT_SEED, refit_gain_rps=refit(support, modes, chars, y),
                labels_sha256=a44.LABEL_SHA, manifest_sha256=MANIFEST, metadata=audit.pop("metadata"),
                costs="Policy costs average over test contexts. Physical token counts cover successful "
                      "requests including development, excluding padding. Comparison tokens include EOS "
                      "if present. Each rating call discards one generated token.",
                family_size=len(PRIMARY), tail=.025/len(PRIMARY), primary_thresholds=PRIMARY,
                interval_format=["estimate", "marginal_lower95", "marginal_upper95"],
                metrics=marginal, simultaneous95=bounds, primary=primary, verdict=verdict,
                counts=counts(v, panel["generated"]), audit=audit, test_policy_cost=costs)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root", type=Path, default=folder(52) / "results")
    p.add_argument("--out", type=Path)
    args = p.parse_args()
    data = evaluate(args.root)
    target = args.out or args.root / "analysis52.json"
    target.write_text(json.dumps(data, allow_nan=False, indent=2, sort_keys=True)+"\n")
    print(json.dumps({k: data[k] for k in ("verdict", "simultaneous95")}))


if __name__ == "__main__":
    main()
