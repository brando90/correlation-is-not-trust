"""Purely synthetic tests. No human labels, model weights or logged outcomes."""
import importlib.util
import itertools
import json
from pathlib import Path

import numpy as np
import pytest

spec = importlib.util.spec_from_file_location("analyze48", Path(__file__).with_name("analyze48.py"))
a = importlib.util.module_from_spec(spec)
spec.loader.exec_module(a)


def simulated(choices):
    # Two dialogues. The first ties on the modal scores but not on expected digits.
    rating = np.zeros((2, 2, 5))
    rating[:, 0, 0] = 1
    rating[0, 1, 0] = 1
    rating[0, 1, 4] = .9
    rating[1, 0, 4] = 3
    return a.metrics(rating=rating, choices=np.array([choices, choices], dtype=float),
                     truth=np.array([True, False]), chars=np.array([[9, 1], [2, 3]]),
                     rating_tokens=np.array([[4, 5], [8, 9]]),
                     choice_tokens=np.array([[7, 13, 99, 7], [17, 23, 77, 17]]))


def test_tie_resolution_and_modal_scores():
    v = simulated([[0, 0]] * 4)
    assert v["b_direct"].tolist() == [0., 0.]
    assert v["two_000"].sum() == v["two_rep"].sum() == 0
    assert v["two_010"].sum() == v["two_100"].sum() == 2
    assert v["switch_label"].sum() == v["switch_position"].sum() == 2
    assert v["scores"].tolist() == [.5, 0.]
    assert v["expected_rating"].tolist() == [0., 0.]
    assert v["margin_position"].tolist() == [.5, .5]
    assert v["margin_zero"].sum() == 2


def test_identity_switch_repeat_and_controls_excluded():
    # B, A, A, B all denote the second response. A changed repeat should subtract one.
    same = simulated([[0, 1], [1, 0], [1, 0], [0, 1]])
    assert same["two_direct"].tolist() == [1., 1.]
    assert same["switch_label"].sum() == same["repeat_switch"].sum() == 0
    assert same["margin_position"].tolist() == same["direct"].tolist() == [0., 1.]
    changed = simulated([[0, 1], [1, 0], [1, 0], [1, 0]])
    assert changed["excess_label"].tolist() == [-1., -1.]
    controls = simulated([[0, 1], [1, 0], [0, 50], [50, 0]])
    assert controls["switch_label"].sum() == controls["repeat_switch"].sum() == 2
    for k in a.POLICIES:
        if k != "uniform_budget":
            assert np.array_equal(controls[k], same[k])


def test_signed_margins_and_costs():
    # B wins both orders. The larger 000 margin selects response two.
    v = simulated([[0, 3], [0, 1], [1, 0], [0, 3]])
    assert v["margin_position"].tolist() == [0., 1.]
    assert v["direct"].tolist() == [.5, .5]
    assert v["direct_minus_margin_position"].tolist() == [.5, -.5]
    assert v["length_ties_minus_compare_ties"].tolist() == [.5, 0.]
    assert v["margin_position_minus_length"].tolist() == [-1., 0.]
    assert v["margin_position_minus_expected_rating"].tolist() == [0., 1.]
    reverse = simulated([[0, 1], [0, 3], [1, 0], [0, 1]])
    assert reverse["margin_position"].tolist() == [1., 0.]
    result = a.aggregates(v, np.array([[1, 1], [0, 2], [2, 0]]))
    assert result["calls_uniform_budget"].tolist() == result["calls_compare_ties"].tolist() == [2.5, 2., 3.]
    assert result["tokens_margin_position"].tolist() == [30., 40., 20.]
    assert result["tokens_compare_ties"].tolist() == [18., 17., 19.]
    assert result["tokens_uniform_budget"].tolist() == [20.5, 17., 19.]
    assert result["uniform_budget_minus_compare_ties"].tolist() == [.25, 0., 0.]


def test_paired_bootstrap_against_literal_resamples_and_uniform_subsets(monkeypatch):
    monkeypatch.setattr(a, "N", 2)
    monkeypatch.setattr(a, "DRAWS", 1101)
    weights = a.bootstrap_weights()
    idx = np.random.default_rng(2026122649).integers(2, size=(1101, 2))
    assert np.array_equal(weights[1:], [np.bincount(row, minlength=2) for row in idx])
    responses = [simulated([[0, 3], [0, 1], [0, 1], [0, 3]]),
                 simulated([[0, 1], [0, 3], [1, 0], [0, 1]]),
                 simulated([[0, 1], [1, 0], [1, 0], [0, 1]])]
    # Give the third model a different number of ties.
    responses[-1]["tie"][:] = False
    responses[-1]["compare_ties"] = responses[-1]["length_ties"].copy()
    responses[-1]["length_ties_minus_compare_ties"][:] = 0.
    _, panel = a.combine(dict(zip(a.MODELS, responses)), weights)
    for k in a.PRIMARY:
        raw = np.array([v[k] for v in responses])
        assert np.allclose(panel[k][1:], raw[:, idx].mean((0, 2)))
    for j in range(50):
        risks = []
        for v in responses:
            sample = idx[j]
            k = int(v["tie"][sample].sum())
            risks.append(np.mean([np.mean([v["direct" if i in subset else "length_ties"][p]
                                            for i, p in enumerate(sample)])
                                  for subset in itertools.combinations(range(2), k)]))
        assert panel["uniform_budget"][j + 1] == pytest.approx(np.mean(risks))


def test_intervals_and_strict_boundaries():
    draw = np.r_[.33, np.arange(1201) / 1200]
    values = {k: draw for k in a.PRIMARY}
    bounds, _ = a.decisions(values)
    assert np.allclose(bounds["excess_label"], [.025 / 3, 1 - .025 / 3])
    assert np.allclose(a.describe({**values, **{s + k: draw for s in ("calls_", "tokens_")
                                              for k in a.POLICIES}})["metrics"]["excess_label"],
                       [.33, .025, .975])
    for delta, outcome in ((.001, "SUPPORTED"), (0., "UNRESOLVED"), (-.001, "CONTRADICTED")):
        sample = {k: np.full(100, threshold + delta) for k, threshold in a.PRIMARY.items()}
        assert set(a.decisions(sample)[1].values()) == {outcome}
    mixed = dict(excess_label=np.full(3, .11), direct_minus_margin_position=np.full(3, -.1),
                 length_ties_minus_compare_ties=np.zeros(3))
    assert list(a.decisions(mixed)[1].values()) == ["SUPPORTED", "CONTRADICTED", "UNRESOLVED"]


def label_data(n):
    table = "key,gold,chars_1,chars_2\n"
    return (table + "".join(f"{i:064x},{1 + (i % 2)},5,7\n" for i in range(n))).encode()


def fake(tag, n):
    rows = []
    for i in range(n):
        key = f"{i:064x}"
        for c in a.CELLS:
            sha = a.digest((key + ("000" if c == "rep" else c)).encode())
            logits = [0., 1., 2., 3., 4.] if c in a.RATINGS else [0., 1.]
            rows.append(dict(key=key, cell=c, logits=logits, n=7, sha=sha))
    meta = dict(model=list(a.MODELS[tag]), gpu="NVIDIA RTX A4000", torch="2.7.0", transformers="4.55.4",
                cuda="12.6", dtype="torch.bfloat16", candidate_ids=dict(zip("AB01234", a.IDS[tag])),
                collector=a.COLLECTOR_SHA, requests=a.REQUESTS_SHA, template=a.TEMPLATES[tag],
                blind=a.BLIND_SHA, rows=len(rows), seconds=4., peak_bytes=100, attempts=len(rows))
    return rows, meta


def write_log(root, tag, rows, meta):
    raw = "".join(json.dumps(row) + "\n" for row in reversed(rows)).encode()
    (root / f"{tag}.jsonl").write_bytes(raw)
    meta.setdefault("sha", a.digest(raw))
    (root / f"{tag}.meta.json").write_text(json.dumps(meta))


@pytest.mark.parametrize("field,bad", [
    ("model", ["different", "revision"]), ("template", "f" * 64), ("collector", "a" * 64),
    ("requests", "b" * 64), ("blind", "c" * 64), ("sha", "d" * 64), ("candidate_ids", {"A": 4}),
    ("rows", 12.), ("attempts", 11), ("attempts", 25), ("peak_bytes", -1), ("peak_bytes", True),
    ("seconds", float("nan")), ("seconds", 0), ("seconds", 7201), ("seconds", True),
    ("transformers", "4.55.5"), ("gpu", "other"), ("dtype", "torch.float32")
])
def test_bad_meta(tmp_path, monkeypatch, field, bad):
    monkeypatch.setattr(a, "N", 2)
    rows, meta = fake("qwen", 2)
    meta[field] = bad
    write_log(tmp_path, "qwen", rows, meta)
    labels = [{"key": f"{i:064x}"} for i in range(2)]
    with pytest.raises(ValueError):
        a.load_panel(tmp_path, "qwen", labels, a.COLLECTOR_SHA)


@pytest.mark.parametrize("bad", ["missing", "duplicate", "unknown", "short", "nonfinite", "bool",
                                   "count", "malformed", "reused", "rep", "rep_n", "wrong_cell"])
def test_bad_records(tmp_path, monkeypatch, bad):
    monkeypatch.setattr(a, "N", 2)
    rows, meta = fake("qwen", 2)
    labels = [{"key": f"{i:064x}"} for i in range(2)]
    if bad == "missing":
        rows.pop()
    elif bad == "duplicate":
        rows[1] = rows[0]
    elif bad == "unknown":
        rows[1]["key"] = "f" * 64
    elif bad == "short":
        rows[1]["logits"].pop()
    elif bad == "nonfinite":
        rows[1]["logits"][0] = float("inf")
    elif bad == "bool":
        rows[1]["logits"][0] = True
    elif bad == "count":
        rows[1]["n"] = -1
    elif bad == "malformed":
        rows[1]["sha"] = "g" * 64
    elif bad == "reused":
        rows[1]["sha"] = rows[0]["sha"]
    elif bad == "rep":
        rows[-1]["sha"] = "a" * 64
    elif bad == "rep_n":
        rows[-1]["n"] += 1
    elif bad == "wrong_cell":
        rows[-1]["cell"] = "001"
    write_log(tmp_path, "qwen", rows, meta)
    with pytest.raises(ValueError):
        a.load_panel(tmp_path, "qwen", labels, a.COLLECTOR_SHA)


def test_full_synthetic_replay_and_incomplete_panel(tmp_path, monkeypatch):
    raw = label_data(800)
    monkeypatch.setattr(a, "LABEL_SHA", a.digest(raw))
    (tmp_path / "labels.csv").write_bytes(raw)
    for tag in a.MODELS:
        write_log(tmp_path, tag, *fake(tag, 800))
    report = a.evaluate(tmp_path)
    json.dumps(report, allow_nan=False)
    assert report["test_prompts"] == 800 and report["draws"] == 20_000 and report["seed"] == 2026122649
    assert list(report["verdict"].values()) == ["SUPPORTED", "UNRESOLVED", "UNRESOLVED"]
    assert report["panel"]["simultaneous95"]["excess_label"] == [1., 1.]
    for family in report["families"].values():
        assert family["audit"]["calls"] == 4800 and family["audit"]["distinct_inputs"] == 4000
        assert family["test_policy_cost"]["compare_ties"]["expected_calls"] == 2400
        assert family["test_policy_cost"]["margin_position"]["expected_input_tokens"] == 11200
    monkeypatch.setattr(a, "metrics", lambda **kwargs: pytest.fail("Scored an incomplete panel"))
    rows, meta = fake("smol", 800)
    write_log(tmp_path, "smol", rows[:-1], meta)
    with pytest.raises(ValueError, match="incomplete"):
        a.evaluate(tmp_path)
    (tmp_path / "labels.csv").write_bytes(raw + b"\n")
    with pytest.raises(ValueError, match="labels"):
        a.evaluate(tmp_path)


@pytest.mark.parametrize("bad", ["duplicate", "wrong_gold", "missing", "extra", "fractional_length",
                                   "zero_length", "unbalanced", "header", "bad_key"])
def test_wrong_labels_even_with_matching_sha(tmp_path, monkeypatch, bad):
    raw = label_data(4).decode()
    if bad == "duplicate":
        raw = raw.replace(f"{2:064x}", f"{1:064x}")
    elif bad == "wrong_gold":
        raw = raw.replace(",1,5,7", ",3,5,7")
    elif bad == "missing":
        raw = raw.splitlines(keepends=True)[0]
    elif bad == "extra":
        raw = raw + f"{4:064x},1,5,7\n"
    elif bad == "fractional_length":
        raw = raw.replace(",5,7", ",5.1,7")
    elif bad == "zero_length":
        raw = raw.replace(",5,7", ",5,0")
    elif bad == "unbalanced":
        raw = raw.replace(",1,5,7", ",2,5,7")
    elif bad == "header":
        raw = raw.replace("gold", "answer")
    else:
        raw = raw.replace(f"{1:064x}", "badkey")
    monkeypatch.setattr(a, "N", 4)
    monkeypatch.setattr(a, "LABEL_SHA", a.digest(raw.encode()))
    (tmp_path / "labels.csv").write_text(raw)
    with pytest.raises(ValueError):
        a.labels(tmp_path)


def test_duplicate_json_fields():
    with pytest.raises(ValueError, match="Duplicate JSON"):
        json.loads('{"key":"a","key":"b"}', object_pairs_hook=a.unique_fields)
