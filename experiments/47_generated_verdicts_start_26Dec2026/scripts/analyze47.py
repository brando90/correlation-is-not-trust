"""Paired, partially identified comparisons of the readouts in 44 and 47."""
import csv
import hashlib
import io
import json
import math
from pathlib import Path
import re

import numpy as np


HERE = Path(__file__).resolve().parents[1]
PIN = "07c9fab4b5d86abd1a49a6a64a71840f244d5a8cee93bbb4c248131dffdc0209"
BLIND = "f83186c97820778e5ec1392da27c7f720c019d5b6611367f6d89cbe1938c0560"
MODELS = {
    "qwen": ["Qwen/Qwen2.5-3B-Instruct", "aa8e72537993ba99e69dfaafa59ed015b17504d1"],
    "phi": ["microsoft/Phi-3.5-mini-instruct", "2fe192450127e6a83f7441aef6e3ca586c338b77"],
    "smol": ["HuggingFaceTB/SmolLM2-1.7B-Instruct", "31b70e2e869a7173562077fd711b654946d38674"],
}
CELLS = tuple(f"{i:03b}" for i in range(8)) + ("rep",)
SEED, DRAWS = 2026122648, 20_000


def require(value, msg):
    if not value:
        raise ValueError(msg)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def logged(path, hashes):
    raw = path.read_bytes()
    hashes["/".join(path.parts[-3:])] = sha(raw)
    return raw


def panel(old, hashes):
    manifest = logged(old / "results/manifest.json", hashes)
    require(sha(manifest) == PIN, "Changed 44 manifest")
    spec = json.loads(manifest)
    labels = logged(old / "results/labels.csv", hashes)
    require(spec["hashes"] == {"blind.jsonl": BLIND, "labels.csv": sha(labels)}
            and spec["positive_preference_favors"] == 2, "Changed labels or orientation")
    rows = list(csv.DictReader(io.StringIO(labels.decode())))
    require(len(rows) == len(spec["items"]) == len({r["key"] for r in rows}) == 264, "Label IDs")
    for i, (row, item) in enumerate(zip(rows, spec["items"])):
        require(all(row[k] == str(v) for k, v in item.items())
                and row["fold"] == ("dev" if i < 64 else "test"), "Manifest mismatch")
    test = rows[64:]
    strength = np.array([int(r["preference_strength"]) for r in test])
    require(np.all((1 <= np.abs(strength)) & (np.abs(strength) <= 3)), "Invalid preference")
    return [r["key"] for r in rows], strength > 0


def model_log(folder, tag, generated, keys, hashes):
    path = folder / "results"
    metadata = json.loads(logged(path / f"{tag}.meta.json", hashes))
    raw = logged(path / f"{tag}.jsonl", hashes)
    collector = logged(folder / "scripts" / ("collect47.py" if generated else "collect44.py"), hashes)
    count = 1800 if generated else 2328
    require(metadata["model"] == MODELS[tag] and metadata["blind"] == BLIND
            and metadata["collector"] == sha(collector) and metadata["sha"] == sha(raw)
            and metadata["rows"] == count and metadata["dtype"] == "torch.bfloat16"
            and re.fullmatch("[0-9a-f]{64}", metadata["template"]), "Run metadata mismatch")
    expected = {(k, c) for k in keys[64:] for c in CELLS}
    if not generated:
        expected.update((k, c) for k in keys for c in ("s1", "s2"))
    table = {}
    for line in raw.splitlines():
        r = json.loads(line)
        uid = (r["key"], r["cell"])
        require(uid in expected and uid not in table, "Unexpected or duplicate request")
        require(type(r["n"]) is int and r["n"] > 0 and re.fullmatch("[0-9a-f]{64}", r["sha"]),
                "Invalid input length or digest")
        if generated:
            require(r["decision"] in ("A", "B", "?") and type(r["generated"]) is int
                    and 1 <= r["generated"] <= 16, "Malformed generation record")
            value = {"A": 0, "B": 1, "?": -1}[r["decision"]]
        else:
            v = r["logits"]
            length = 2 if r["cell"] in CELLS else 5
            require(isinstance(v, list) and len(v) == length and
                    all(type(x) in (int, float) and math.isfinite(x) for x in v), "Invalid logits")
            # First maximum wins ties. Single-item predictions are never used.
            value = int(v[1] > v[0]) if length == 2 else None
        table[uid] = (r["sha"], r["n"], value)
    require(len(table) == count and table.keys() == expected, "Missing requests, verdict withheld")
    for k in keys[64:]:
        require(table[k, "rep"][:2] == table[k, "000"][:2], "Repeat changed")
    return table, metadata


def pair(old, new, tag, keys, hashes):
    x, mx = model_log(old, tag, False, keys, hashes)
    y, my = model_log(new, tag, True, keys, hashes)
    require(mx["template"] == my["template"], "Chat template mismatch")
    require(my["requests"] == mx["collector"], "Request builder mismatch")
    require(all(x[key][:2] == y[key][:2] for key in y), "Token sequence or length mismatch")
    return tuple(np.array([[log[k, c][2] for c in CELLS] for k in keys[64:]]) for log in (x, y))


def changed(x, y):
    """Missing decisions (-1) leave either value of a binary event possible."""
    return np.where((x < 0) | (y < 0), -1, (x != y).astype(int))


def events(letters, preference_2):
    require(letters.shape == (len(preference_2), 9) and np.isin(letters, [-1, 0, 1]).all(),
            "Expected eight cells and one repeat")
    # For a given field sequence, A names the first (AB) or second (BA) displayed
    # text. The order bit determines which text is dataset response 2.
    code = np.array([*range(8), 0])
    a_names_second = (code >> 2) ^ ((code >> 1) & 1)
    winners = np.where(letters < 0, -1, letters ^ a_names_second)
    label = np.array([0, 1, 4, 5])
    return {
        "label_switch": changed(winners[:, label], winners[:, label + 2]),
        "position_switch": changed(winners[:, :4], winners[:, 4:8]),
        "repeat_switch": changed(winners[:, :1], winners[:, 8:]),
        "b_rate": letters[:, :8],
        "preference_error": changed(winners[:, :8], preference_2[:, None]),
        "parse_failure": (letters[:, :8] < 0).astype(int),
        "parse_failure_all": (letters < 0).astype(int),
    }


def bounds(x):
    # Preserve the planned denominator, including prompts with no known edges.
    return np.stack([(x == 1).mean(axis=1), (x != 0).mean(axis=1)], axis=1)


def interval(values, level):
    lo = np.quantile(values[:, 0], level)
    hi = np.quantile(values[:, 1], 1 - level)
    return [float(lo), float(hi)]


def report(prompt_bounds, weights, complete, known, primary=False):
    point = prompt_bounds.mean(axis=0)
    sampled = (weights @ prompt_bounds) / weights.sum(axis=1, keepdims=True)
    obs = complete[known]
    full = known.all(axis=1)
    result = dict(
        denominator=int(known.size), known=int(known.sum()), unknown=int((~known).sum()),
        point=float(point[0]) if point[0] == point[1] else None,
        bounds=point.tolist(), ci95=interval(sampled, .025),
        complete_edge_mean=float(obs.mean()) if obs.size else None,
        complete_prompts=int(full.sum()),
        complete_prompt_mean=float(complete[full].mean()) if full.any() else None,
    )
    if primary:
        result["simultaneous95"] = interval(sampled, .025 / 3)
    return result


def summarize(restricted, generated, preference_2, weights):
    require(not (restricted < 0).any(), "Restricted results are incomplete")
    x, y = (events(v, preference_2) for v in (restricted, generated))
    out = {}
    for name, a in x.items():
        b = y[name]
        lo_hi_a, lo_hi_b = bounds(a), bounds(b)
        valid = b >= 0
        out[name] = {
            "restricted": report(lo_hi_a, weights, a, a >= 0),
            "generated": report(lo_hi_b, weights, b, valid),
            "difference": report(lo_hi_a - lo_hi_b[:, ::-1], weights, a - b, valid,
                                 primary=name == "label_switch"),
        }
    disagreement = changed(restricted[:, :8], generated[:, :8])
    out["interface_disagreement"] = report(bounds(disagreement), weights, disagreement,
                                           disagreement >= 0)
    return out


def bootstrap(n):
    sample = np.random.default_rng(SEED).integers(0, n, size=(DRAWS, n))
    # Store prompt multiplicities to apply identical resamples to both interfaces
    # and to all models, including both endpoints of partially identified rates.
    return np.array([np.bincount(row, minlength=n) for row in sample])


def verdict(intervals):
    require(len(intervals) == 3, "Missing model, verdict withheld")
    if all(lo > 0 for lo, _ in intervals):
        return "supported"
    if any(hi < 0 for _, hi in intervals):
        return "contradicted"
    return "inconclusive"


def analyze(old, new):
    hashes = {}
    keys, preference_2 = panel(old, hashes)
    arrays = {tag: pair(old, new, tag, keys, hashes) for tag in MODELS}
    w = bootstrap(len(preference_2))
    metrics = {m: summarize(x, y, preference_2, w) for m, (x, y) in arrays.items()}
    primary = [v["label_switch"]["difference"]["simultaneous95"] for v in metrics.values()]
    return dict(seed=SEED, draws=DRAWS, prompts=len(preference_2), direction="restricted - generated",
                verdict=verdict(primary), sha256=hashes, models=metrics)


if __name__ == "__main__":
    previous, = HERE.parent.glob("44_*")
    result = analyze(previous, HERE)
    out = HERE / "results/summary47.json"
    out.write_text(json.dumps(result, indent=2, sort_keys=True, allow_nan=False) + "\n")
    print(result["verdict"], out)
