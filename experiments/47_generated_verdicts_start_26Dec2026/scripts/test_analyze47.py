"""Synthetic tests only. Never open a real prediction or label file."""
import csv
import itertools
import json
from unittest.mock import patch

import numpy as np
import pytest

import analyze47 as a


def letters(fn):
    # Enumerate displays without using the analyzer's integer bit decoding.
    out = []
    for texts, names, instruction in itertools.product(((1, 2), (2, 1)), ("AB", "BA"), ("AB", "BA")):
        out.append("AB".index(fn(dict(zip(names, texts)), instruction)))
    return np.array([out + out[:1]])


@pytest.mark.parametrize("fn,label,position,error", [
    (lambda d, i: "B", 1, 1, .5),
    (lambda d, i: next(iter(d)), 0, 1, .5),
    (lambda d, i: next(k for k, v in d.items() if v == 2), 0, 0, 0),
    (lambda d, i: next(k for k, v in d.items() if v == 1), 0, 0, 1),
    (lambda d, i: i[0], 1, 1, .5),
])
def test_orientation(fn, label, position, error):
    v = a.events(letters(fn), np.array([True]))
    assert v["label_switch"].tolist() == [[label]*4]
    assert v["position_switch"].tolist() == [[position]*4]
    assert v["repeat_switch"].tolist() == [[0]]
    assert v["preference_error"].mean() == error


def test_unknown_edges_and_repeat_exclusion():
    # A constant B changes answer on every field swap. Two missing endpoints
    # of the same edge obscure one field switch and two position switches.
    x = np.ones((2, 9), dtype=int)
    y = x.copy()
    y[0, [0, 2]] = -1
    y[1, 8] = 0
    w = np.array([[2, 0], [1, 1], [0, 2]])
    result = a.summarize(x, y, np.array([0, 1]), w)
    event = result["label_switch"]
    assert event["generated"]["bounds"] == [.875, 1.]
    assert event["generated"]["unknown"] == 1
    assert event["generated"]["point"] is None
    assert event["difference"]["bounds"] == [0, .125]
    assert event["difference"]["complete_edge_mean"] == 0
    assert event["difference"]["complete_prompts"] == 1
    assert result["position_switch"]["generated"]["unknown"] == 2
    assert result["repeat_switch"]["generated"]["bounds"] == [.5, 1.]
    assert result["repeat_switch"]["difference"]["bounds"] == [-1., -.5]
    assert result["b_rate"]["generated"]["bounds"] == [.875, 1.]
    assert result["parse_failure"]["generated"]["point"] == .125
    assert result["parse_failure_all"]["generated"]["point"] == pytest.approx(2/18)
    assert result["interface_disagreement"]["bounds"] == [0., .125]


def test_all_unknown():
    x = np.zeros((1, 9), dtype=int)
    r = a.summarize(x, x-1, np.array([1]), np.ones((5, 1)))
    for name in ("b_rate", "label_switch", "position_switch", "repeat_switch", "preference_error"):
        m = r[name]["generated"]
        assert m["bounds"] == m["ci95"] == [0., 1.]
        assert m["complete_edge_mean"] is None and m["complete_prompt_mean"] is None
    assert r["label_switch"]["difference"]["simultaneous95"] == [0., 1.]
    assert r["interface_disagreement"]["bounds"] == [0., 1.]
    assert r["parse_failure"]["generated"]["point"] == 1.


def test_intervals_by_explicit_resampling():
    rng = np.random.default_rng(123)
    x = rng.integers(2, size=(40, 9))
    y = rng.integers(-1, 2, size=x.shape)
    # Direct map to dataset response IDs and compare unordered pairs independently.
    lower, upper = [], []
    for old, new in zip(x, y):
        lo = hi = 0
        for i in (0, 1, 4, 5):
            # A letter that stays fixed across this edge selects different answers.
            before = int(old[i] == old[i+2])
            if new[i] < 0 or new[i+2] < 0:
                lo += before - 1
                hi += before
            else:
                lo += before - int(new[i] == new[i+2])
                hi += before - int(new[i] == new[i+2])
        lower.append(lo/4)
        upper.append(hi/4)
    w = a.bootstrap(40)
    result = a.summarize(x, y, np.zeros(40, int), w)["label_switch"]["difference"]
    sample = np.random.default_rng(2026122648).integers(0, 40, size=(20_000, 40))
    assert result["bounds"] == [np.mean(lower), np.mean(upper)]
    for key, alpha in (("simultaneous95", .025/3), ("ci95", .025)):
        lo = np.quantile(np.array(lower)[sample].mean(axis=1), alpha)
        hi = np.quantile(np.array(upper)[sample].mean(axis=1), 1-alpha)
        assert result[key] == pytest.approx([lo, hi])


def test_strict_thresholds():
    assert a.verdict([[.01, .3]]*3) == "supported"
    assert a.verdict([[.01, .3]]*2 + [[0, .4]]) == "inconclusive"
    assert a.verdict([[.01, .3]]*2 + [[-.2, 0]]) == "inconclusive"
    assert a.verdict([[.01, .3]]*2 + [[-.2, -.001]]) == "contradicted"
    with pytest.raises(ValueError):
        a.verdict([[.1, .3]]*2)


def fake_log(folder, keys, generated, edit=None):
    """A synthetic full-sized single-model input with a matched repeat."""
    (folder / "scripts").mkdir(parents=True, exist_ok=True)
    result = folder / "results"
    result.mkdir(exist_ok=True)
    collector = "collect47.py" if generated else "collect44.py"
    (folder / "scripts" / collector).write_bytes(collector.encode())
    rows = []
    for i, key in enumerate(keys):
        cells = [] if generated else ["s1", "s2"]
        if i >= 64:
            cells.extend(a.CELLS)
        for cell in cells:
            digest = a.sha((key + ("000" if cell == "rep" else cell)).encode())
            row = dict(key=key, cell=cell, n=100, sha=digest)
            if generated:
                row.update(decision="A", generated=2)
            else:
                row.update(logits=[1.0] * (5 if cell.startswith("s") else 2))
            rows.append(row)
    if edit is not None:
        edit(rows)
    raw = "".join(json.dumps(r) + "\n" for r in rows).encode()
    meta = dict(model=a.MODELS["qwen"], blind=a.BLIND, template="b"*64,
                collector=a.sha(collector.encode()), requests=a.sha(b"collect44.py"), sha=a.sha(raw), dtype="torch.bfloat16",
                rows=1800 if generated else 2328)
    (result / "qwen.jsonl").write_bytes(raw)
    (result / "qwen.meta.json").write_text(json.dumps(meta))


def test_input_integrity(tmp_path):
    old, new = tmp_path / "old", tmp_path / "new"
    keys = [f"k{i}" for i in range(264)]
    fake_log(old, keys, False)
    fake_log(new, keys, True)
    x, y = a.pair(old, new, "qwen", keys, {})
    assert x.shape == y.shape == (200, 9)
    assert not np.any(x) and not np.any(y)  # A on exact ties in 44.
    for edit in (lambda rows: rows.pop(),
                 lambda rows: rows.append(rows[0]),
                 lambda rows: rows[0].update(decision="a"),
                 lambda rows: rows[0].update(generated=17),
                 lambda rows: rows[1].update(sha="a"*64),
                 lambda rows: rows[2].update(n=99),
                 lambda rows: rows[8].update(sha="b"*64)):
        fake_log(new, keys, True, edit)
        with pytest.raises(ValueError):
            a.pair(old, new, "qwen", keys, {})
    fake_log(new, keys, True)
    with (new / "results/qwen.jsonl").open("a") as f:
        f.write("\n")
    with pytest.raises(ValueError, match="metadata"):
        a.pair(old, new, "qwen", keys, {})


def test_heldout_labels(tmp_path):
    root = tmp_path / "results"
    root.mkdir()
    items = [dict(key=f"k{i}", fold="dev" if i < 64 else "test", row=i) for i in range(264)]
    path = root / "labels.csv"
    with path.open("w") as out:
        writer = csv.DictWriter(out, fieldnames=["key", "fold", "row", "preference_strength"])
        writer.writeheader()
        for i, row in enumerate(items):
            writer.writerow(dict(row, preference_strength=1 if i == 64 else -1))
    manifest = dict(items=items, positive_preference_favors=2,
                    hashes={"blind.jsonl": a.BLIND, "labels.csv": a.sha(path.read_bytes())})
    blob = json.dumps(manifest).encode()
    (root / "manifest.json").write_bytes(blob)
    with patch.object(a, "PIN", a.sha(blob)):
        keys, winner = a.panel(tmp_path, {})
        assert len(keys) == 264 and len(winner) == 200 and np.flatnonzero(winner).tolist() == [0]
        path.write_bytes(path.read_bytes() + b"\n")
        with pytest.raises(ValueError, match="labels"):
            a.panel(tmp_path, {})
