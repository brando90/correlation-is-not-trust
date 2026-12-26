"""Synthetic-only tests. Run python3 -m pytest -q scripts/test_analyze52.py."""
import json
from pathlib import Path
import sys

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import analyze52 as a


@pytest.fixture(scope="module")
def fake():
    rng = np.random.default_rng(520)
    rows, records = [], []
    for i in range(264):
        key = f"{i:020x}"
        fold = "dev" if i < 64 else "test"
        rows.append(dict(key=key, fold=fold, preference_strength=(-1)**i,
                         chars_1=int(rng.integers(5, 100)), chars_2=int(rng.integers(5, 100)),
                         helpfulness_1=i % 4, helpfulness_2=(i+1) % 4))
        for c in (a.RATINGS if fold == "dev" else a.CELLS):
            single = c.startswith("s")
            sha = a.digest((key+("000" if c == "rep" else c)).encode())
            records.append(dict(key=key, cell=c, sha=sha, n=2 if single else 5,
                                generated=0 if single else 3, verdict=None if single else "B",
                                logits=rng.normal(size=5 if single else 2).tolist()))
    return rows, records


def fake_log(monkeypatch, records, changes=None, raw=None):
    if raw is None:
        raw = b"".join(json.dumps(r).encode()+b"\n" for r in reversed(records))
    meta = dict(a.pinned(), sha=a.digest(raw), rows=2328, attempts=2328, seconds=7200, peak_bytes=1)
    meta.update(changes or {})
    root = Path("/synthetic-52")
    files = {root/"qwen.jsonl": raw, root/"qwen.meta.json": json.dumps(meta).encode()}
    real_read = Path.read_bytes
    monkeypatch.setattr(Path, "read_bytes", lambda p: files[p] if p.parent == root else real_read(p))
    return root


def pin_fake(monkeypatch, records):
    plan = sorted([r["key"], r["cell"], r["n"], r["sha"]] for r in records)
    monkeypatch.setattr(a, "PLAN", a.digest(json.dumps(plan, separators=(",", ":")).encode()))


def test_full_replay(fake, monkeypatch):
    rows, records = fake
    assert len(a.labels()) == 264  # Verifies public data, collectors and calibrator without a model log.
    root = fake_log(monkeypatch, records)
    with pytest.raises(ValueError, match="Input plan changed"):
        a.load_panel(root, rows)
    pin_fake(monkeypatch, records)
    monkeypatch.setattr(a, "labels", lambda: rows)
    saved = {}
    monkeypatch.setattr(Path, "write_text", lambda p, data: saved.update({p: json.loads(data)}))
    monkeypatch.setattr(sys, "argv", ["analyze52.py", "--root", str(root)])
    a.main()
    s = saved[root/"analysis52.json"]
    assert (s["draws"], s["seed"], s["refit_draws"], s["refit_seed"]) == (20000, 2026122652, 1000, 2026122653)
    assert s["family_size"] == 3 and s["tail"] == .025 / 3
    assert s["simultaneous95"]["generated_excess"] == [1, 1]
    audit, m, counts = s["audit"], s["metrics"], s["counts"]
    assert (audit["calls"], audit["distinct_inputs"], audit["rating_calls"], audit["comparison_calls"]) == (
        2328, 2128, 528, 1800)
    assert (audit["input_tokens"], audit["development_input_tokens"]) == (10056, 256)
    assert audit["input_tokens_by_cell"]["s2"] == 528
    assert (audit["generated_tokens"], audit["total_decode_steps"]) == (5400, 5928)
    assert counts["generated_valid"] == 1800 and counts["known_generated_pairs"] == 800
    assert counts["known_generated_switches"] == counts["known_generated_position_switches"] == 800
    assert counts["known_generated_instruction_switches"] == counts["known_generated_repeat_switches"] == 0
    assert s["test_policy_cost"]["margin"] == dict(expected_calls=400, expected_input_tokens=2000)
    assert set(s["refit_gain_rps"]) == {"gain_rps", "length_gain_rps", "over_length_rps"}
    assert np.isclose(m["over_length_rps"][0], m["gain_rps"][0]-m["length_gain_rps"][0])
    assert np.isclose(m["constant_rps"][0], (3/16+.25+3/16)/3)
    # Recreate ordered dev/test from the synthetic generator, despite reversed log order.
    modes = np.array([np.argmax(r["logits"]) for r in records if r["cell"] in a.RATINGS]).reshape(-1, 2)
    y = np.array([[r["helpfulness_1"], r["helpfulness_2"]] for r in rows])
    p = a.a44.calibration()["fit_predict"](modes[:64], y[:64], modes[64:], 4)
    residual = p.cumsum(1)[:, :3] - (y[64:].reshape(-1, 1) <= np.arange(3))
    baseline = np.array([.25, .5, .75]) - (y[64:].reshape(-1, 1) <= np.arange(3))
    gain = (baseline**2 - residual**2).reshape(200, 6).mean(1)
    rng = np.random.default_rng(2026122652)
    draws = gain[rng.integers(200, size=(20000, 200))].mean(1)
    np.testing.assert_allclose(s["simultaneous95"]["gain_rps"], np.quantile(draws, [.025/3, 1-.025/3]))
    np.testing.assert_allclose(m["gain_rps"], [gain.mean(), *np.quantile(draws, [.025, .975])])


@pytest.mark.parametrize("field,value", [
    ("max_padded_tokens", 4096), ("seconds", 7200.1), ("attempts", 4657),
    ("blind", "0"*64), ("collector", "0"*64), ("requests", "0"*64), ("template", "0"*64),
    ("sha", "0"*64), ("eos", [151645]), ("pad", 151643.), ("candidate_ids", {}), ("rows", 2327),
    ("model", ["another", a.a50.MODEL[1]]), ("gpu", "other"), ("unknown", True)])
def test_bad_metadata(monkeypatch, field, value):
    with pytest.raises(ValueError):
        a.load_panel(fake_log(monkeypatch, [], {field: value}), [])


@pytest.mark.parametrize("i,change,message", [
    (0, dict(generated=1), "generation"), (0, dict(verdict="B"), "generation"),
    (0, dict(cell="000"), "key/cell"), (0, dict(n=True), "input"),
    (0, dict(sha="a"*64), "Input plan"), (0, dict(n=15), "Input plan"),
    (0, dict(n=1537), "input"), (0, dict(logits=[True]*5), "logits"),
    (0, dict(logits=[1, 2]), "logits"), (0, dict(text=""), "fields"),
    (-1, dict(n=6), "Repeat changed"), (-1, dict(generated=0), "generation"),
    (-1, dict(generated=17), "generation"), (-1, dict(verdict="B "), "generation"),
    (-1, dict(logits=[0, float("nan")]), "logits"), (-1, dict(logits=[1e39, 0]), "logits")])
def test_bad_record(fake, monkeypatch, i, change, message):
    rows, records = fake
    pin_fake(monkeypatch, records)
    bad = records.copy()
    bad[i] = dict(bad[i], **change)
    with pytest.raises(ValueError, match=message):
        a.load_panel(fake_log(monkeypatch, bad), rows)


def test_incomplete_duplicate_and_malformed(fake, monkeypatch):
    rows, records = fake
    for bad in (records[1:], records+[records[9]], [dict(records[0], sha=records[1]["sha"])]+records[1:]):
        with pytest.raises(ValueError, match="Incomplete|duplicate|repeated"):
            a.load_panel(fake_log(monkeypatch, bad), rows)
    for raw in (b"{}", b'{"n":0,"n":0}\n'):
        with pytest.raises(ValueError, match="Truncated|Duplicate JSON"):
            a.load_panel(fake_log(monkeypatch, [], raw=raw), rows)


def test_decision_strict_and_simultaneous():
    x = {"gain_rps": np.array([-90., .1, .1]), "over_length_rps": np.array([-90., .2, .2]),
         "generated_excess_lower": np.array([-90., .2, .2]), "generated_excess_upper": np.array([-90., .4, .4])}
    bounds, _, joint = a.decision(x)
    assert bounds["generated_excess"] == [.2, .4] and joint == "SUPPORTED"
    x["generated_excess_lower"][1:] = .1
    assert a.decision(x)[2] == "UNRESOLVED"
    x["generated_excess_lower"][1:] = -.4
    x["generated_excess_upper"][1:] = .1
    assert a.decision(x)[2] == "UNRESOLVED"
    x["generated_excess_upper"][1:] = .099
    assert a.decision(x)[2] == "CONTRADICTED"
    x["generated_excess_upper"][1:] = .8
    x["gain_rps"][1:] = 0.
    assert a.decision(x)[2] == "UNRESOLVED"
    x["over_length_rps"][1:] = -.01
    assert a.decision(x)[2] == "CONTRADICTED"


def test_unknowns_orientation_and_cost_matched_ties():
    generated = np.array([list("BBAAAABBB"), ["A"]*8+[None], [None]*9, ["A", None]+["A"]*7], object)
    rating = np.zeros((4, 2, 5))
    choices = np.zeros((4, 9, 2))
    choices[0, :2, 1] = 2
    choices[0, 6:8, 1] = 2
    v = a.policies(rating, choices, generated, np.ones((4, 11)), np.ones((4, 11)),
                   np.ones(4, bool), np.array([[1, 2], [1, 2], [2, 1], [1, 1]]))
    assert v["generated_excess_lower"].tolist() == [0, 0, -1, .75]
    assert v["generated_excess_upper"].tolist() == [0, 1, 1, 1]
    assert v["generated_position_switch_lower"][0] == v["generated_instruction_switch_lower"][0] == 0
    assert v["generated_pair_coverage"].tolist() == [1, 1, 0, .75]
    assert v["margin"].tolist() == [0, .5, .5, .5]
    assert v["voting"].tolist() == [0, 0, 1, .5]
    assert v["length_ties"].tolist() == [0, 0, 1, .5]
    assert v["scores"].tolist() == v["expected"].tolist() == [.5]*4
    assert v["switch_label"].tolist() == [0, 1, 1, 1]
    assert v["b_000"].tolist() == [True, False, False, False]


def test_refit_draws_paired_and_development_only(monkeypatch):
    # Artificial scores encode the sampled prompt and feature. Spy on every fit.
    n = 25
    monkeypatch.setattr(a, "REFITS", n)
    rng = np.random.default_rng(2026122653)
    dev = rng.integers(64, size=(n, 64))
    test = rng.integers(200, size=(n, 200))
    y = np.arange(528).reshape(264, 2)
    calls = []
    def constants(train, target, k):
        i = len(calls)
        assert k == 4 and np.array_equal(train, y[dev[i]]) and np.array_equal(target, y[64:])
        calls.append([])
        return train.mean() + np.arange(200), np.zeros(200)
    def fit(x, train, target, k):
        offset = (1, 2)[len(calls[-1])]
        calls[-1].append(offset)
        assert k == 4 and np.array_equal(train, y[dev[len(calls)-1]])
        assert np.array_equal(x, train+offset) and np.array_equal(target, y[64:]+offset)
        return offset * (train.mean()+.25*np.arange(200))
    support = dict(constants=constants, fit_predict=fit, prompt_losses=lambda p, target: (p, np.zeros(200)))
    out = a.refit(support, y+1, y+2, y)
    assert calls == [[1, 2]]*n
    mu = y[dev].mean(axis=(1, 2))
    for mode, t in (("development_only95", np.full(n, 99.5)), ("development_and_test95", test.mean(1))):
        for k, x in (("gain_rps", .75*t), ("length_gain_rps", .5*t-mu), ("over_length_rps", mu+.25*t)):
            np.testing.assert_allclose(out[k][mode], np.quantile(x, [.025, .975]))
