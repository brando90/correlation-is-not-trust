"""Post hoc checks from numeric records only. No imports from either experiment."""
import argparse
import csv
from hashlib import sha256
import json
from pathlib import Path

import numpy as np

SEED, DRAWS = 2026122650, 20_000
JUDGES = ("qwen", "phi", "smol")
SHA = {
    44: {
        "labels.csv": "6f347c05d470af58e08d198bd9233c662e764d3f5017775be5eaf72bf6af2f1b",
        "qwen.jsonl": "6fb0478d5f702f9958eb799b43e35b63559643331de3b558969644cefc9c827c",
        "phi.jsonl": "4a7ec4a9f64a6fd7692881b5e171aa97de3ef171a92ef6e7e83ced362bf8161c",
        "smol.jsonl": "68a7d20cf70f8d133008687f71a2b2856a4ea2dfd365237fbfed9ea67431866a",
    },
    48: {
        "labels.csv": "3cbc6ed2aeee4bfda0d4ef3cb0c4b7874dcf710489b7611d8d2c32e200286153",
        "qwen.jsonl": "c57c4243b92e9998b118ec6a33f37fd636da0d228fb2ac869754cc3d71bab51e",
        "phi.jsonl": "a9a3d184e6b466a17d2fd74f90c2bdbbd4461c7457ab496c29d1fd8863283590",
        "smol.jsonl": "70979bee2da2ced14e44ac22bd07eb7527b83498d1ba8f4349faad9fe911aae7",
    },
}


def directory(experiments, number):
    path, = experiments.glob(f"{number}_*/results")
    return path


def checked(path, expected):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != expected:
        raise ValueError(f"Input digest mismatch for {path.name}")
    return raw.splitlines()


def read_panel(folder, number):
    pins = SHA[number]
    rows = list(csv.DictReader(line.decode() for line in checked(folder / "labels.csv", pins["labels.csv"])))
    test = [r for r in rows if r.get("fold", "test") == "test"]
    n = 200 if number == 44 else 800
    if len(test) != n or len({r["key"] for r in test}) != n:
        raise ValueError("Missing or duplicated test prompt")
    cells = [f"{i:03b}" for i in range(8)] if number == 44 else ["000", "100"]
    keys = {(r["key"], c) for r in test for c in cells}
    panel = {}
    for tag in JUDGES:
        name = tag + ".jsonl"
        logits = {}
        for line in checked(folder / name, pins[name]):
            record = json.loads(line)
            key = (record["key"], record["cell"])
            if key in keys:
                if key in logits:
                    raise ValueError("Duplicated comparison")
                a, b = record["logits"]
                logits[key] = b - a
        if logits.keys() != keys:
            raise ValueError("Missing comparison")
        panel[tag] = {c: np.array([logits[r["key"], c] for r in test]) for c in cells}
    return test, panel


def label_diagnostic(diff):
    """Each row represents one prompt with two matched instruction orders."""
    opposite, zero = [], []
    for instruction in "01":
        # With A first, B favors response two only in the original text order.
        # Reversing field names reverses this orientation, not the text.
        ab = diff["00" + instruction] - diff["10" + instruction]
        ba = diff["11" + instruction] - diff["01" + instruction]
        opposite.append(np.sign(ab) * np.sign(ba) == -1)
        zero.append((ab == 0) | (ba == 0))
    return dict(strict_opposite=np.sum(opposite, axis=0), either_zero=np.sum(zero, axis=0))


def fallback_diagnostic(diff, gold, length_delta):
    """Directions favoring response two are positive. Resolve exact logit ties with A."""
    chosen = np.where(gold == 2, 1, -1)
    initial = np.where(diff["000"] > 0, 1, -1)
    reversed_order = np.where(diff["100"] > 0, -1, 1)
    disagree = initial != reversed_order
    fallback = np.where(disagree, np.sign(length_delta), initial)
    margin = np.sign(diff["000"] - diff["100"])

    def loss(action):
        return (1 - chosen * action) / 2  # Split zero margins and unresolved length ties.

    direct = (loss(initial) + loss(reversed_order)) / 2
    m, f = loss(margin), loss(fallback)
    return dict(direct=direct, margin=m, length_fallback=f, order_disagreement=disagree,
                equal_length_disagreement=disagree & (length_delta == 0),
                direct_minus_margin=direct - m, direct_minus_fallback=direct - f,
                margin_minus_fallback=m - f)


def summarize(values, per_prompt):
    """Resample prompt clusters, retaining both instruction orders and all three judges."""
    names = list(values[JUDGES[0]])
    x = np.stack([np.column_stack([values[j][k] for k in names]) for j in JUDGES], axis=1).astype(float)
    n, judges, columns = x.shape
    # Add a panel of totals. The same index stream applies to all columns.
    x = np.concatenate((x, x.sum(axis=1, keepdims=True)), axis=1)
    denom = np.array([1] * judges + [judges]) * (n * per_prompt)
    sims = np.empty((DRAWS, judges + 1, columns))
    rng = np.random.default_rng(SEED)
    for start in range(0, DRAWS, 250):
        batch = min(250, DRAWS - start)
        idx = rng.integers(n, size=(batch, n))
        weights = np.array([np.bincount(row, minlength=n) for row in idx], dtype=float)
        sims[start:start + batch] = (weights @ x.reshape(n, -1)).reshape(batch, judges + 1, columns)
    totals = x.sum(0)
    bounds = np.percentile(sims / denom[None, :, None], [2.5, 97.5], axis=0)
    return {
        tag: dict(denominator=int(denom[i]), metrics={
            key: dict(total=float(totals[i, j]), estimate=float(totals[i, j] / denom[i]),
                      ci95=bounds[:, i, j].tolist()) for j, key in enumerate(names)})
        for i, tag in enumerate((*JUDGES, "panel"))
    }


def evaluate(experiments):
    _, crossed = read_panel(directory(experiments, 44), 44)
    rows, dialogue = read_panel(directory(experiments, 48), 48)
    gold = np.array([int(r["gold"]) for r in rows])
    lengths = np.array([int(r["chars_2"]) - int(r["chars_1"]) for r in rows])
    return dict(
        status="Post hoc diagnostics. No adjustment for selection or multiple contrasts.",
        seed_per_experiment=SEED, draws=DRAWS,
        intervals="Marginal 95% percentiles. Resample whole prompts jointly across judges and policies.",
        experiment44=dict(prompts=200, comparisons_per_prompt_per_judge=2,
                          rule="Opposite signs after swapping field names. Retain zeros in the denominator.",
                          results=summarize({tag: label_diagnostic(d) for tag, d in crossed.items()}, 2)),
        experiment48=dict(prompts=800, outcomes_per_prompt_per_judge=1, two_order_calls_per_prompt_per_judge=2,
                          rule="Keep agreeing two-order votes. On disagreement choose longer, split equal lengths. "
                               "Positive margin_minus_fallback indicates higher error for margins.",
                          results=summarize({tag: fallback_diagnostic(d, gold, lengths)
                                             for tag, d in dialogue.items()}, 1)))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--experiments", type=Path, default=Path(__file__).resolve().parents[2])
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    result = evaluate(args.experiments)
    path = args.out or directory(args.experiments, 48) / "posthoc48.json"
    path.write_text(json.dumps(result, indent=2, sort_keys=True, allow_nan=False) + "\n")
    print("Post hoc numerical replay complete.")
