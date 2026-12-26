"""Synthetic checks only. Run pytest -q scripts/test_analyze50.py."""
import itertools
import json
import math
from pathlib import Path
import sys

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import analyze50 as a


def sample(n):
    rng = np.random.default_rng(471)
    rating = rng.normal(size=(n, 2, 5))*10
    rating[0, 0] = rating[0, 1]
    return dict(rating=rating, choices=rng.integers(-2, 3, size=(n, 9, 2)).astype(float),
                generated=rng.choice(np.array(["A", "B", None], dtype=object), size=(n, 9)),
                truth=rng.integers(2, size=n).astype(bool), chars=rng.integers(1, 4, size=(n, 2)),
                tokens=rng.integers(10, 1000, size=(n, 11)), output_tokens=np.ones((n, 11)))


def oracle(rating, choices, generated, truth, chars, **unused):
    """Explicit content-label maps for one prompt, no vectorized comparisons."""
    gold = int(truth) + 1
    def err(response):
        return .5 if response is None else int(response != gold)
    def larger(x, y):
        return 1 if x > y else 2 if y > x else None
    def expected(logits):
        w = [math.exp(z-max(logits)) for z in logits]
        return sum(i*v for i,v in enumerate(w))/sum(w)
    selected, parsed, margin = {}, {}, {}
    for i, code in enumerate([format(j, "03b") for j in range(8)] + ["rep"]):
        layout = "000" if code == "rep" else code
        responses = [1, 2] if layout[0] == "0" else [2, 1]
        labels = "AB" if layout[1] == "0" else "BA"
        by_letter = dict(zip(labels, responses))
        by_response = {by_letter["A"]: choices[i][0], by_letter["B"]: choices[i][1]}
        selected[code] = by_letter["A" if choices[i][0] >= choices[i][1] else "B"]
        parsed[code] = by_letter.get(generated[i])
        margin[code] = by_response[2]-by_response[1]
    vote, combined = {}, {}
    for suffix in ["00", "01", "10", "11"]:
        x, y = "0"+suffix, "1"+suffix
        combined[suffix] = larger(0, margin[x]+margin[y])
        vote[suffix] = selected[x] if selected[x] == selected[y] else larger(*chars)
    changes, known, unknown, strict, either = 0, 0, 0, 0, 0
    for order, instruction in itertools.product("01", repeat=2):
        l, r = order+"0"+instruction, order+"1"+instruction
        changes += int(selected[l] != selected[r])
        if parsed[l] is None or parsed[r] is None:
            unknown += 1
        else:
            known += int(parsed[l] != parsed[r])
    for instruction in "01":
        l, r = combined["0"+instruction], combined["1"+instruction]
        if l is None or r is None:
            either += 1
        else:
            strict += int(l != r)
    valid_rep = parsed["000"] is not None and parsed["rep"] is not None
    rep = int(valid_rep and parsed["000"] != parsed["rep"])
    return dict(expected=err(larger(*map(expected, rating))),
                margin=sum(map(err, combined.values()))/4, voting=sum(map(err, vote.values()))/4,
                direct=sum(err(selected[x]) for x in selected if x != "rep")/8,
                switch_label=changes/4, repeat_switch=int(selected["000"] != selected["rep"]),
                margin_switch_lower=strict/2, margin_switch_upper=(strict+either)/2,
                switch_reduction=changes/4-(strict+either)/2,
                generated_excess_lower=known/4-rep-int(not valid_rep),
                generated_excess_upper=(known+unknown)/4-rep)


def test_independent_scalar_oracle():
    x = sample(500)
    v = a.metrics(**x)
    for i in range(500):
        want = oracle(**{k: arr[i] for k, arr in x.items()})
        for k, z in want.items():
            assert v[k][i] == z, (k, i)
    np.testing.assert_array_equal(v["voting_minus_margin"], v["voting"]-v["margin"])
    np.testing.assert_array_equal(v["expected_minus_margin"], v["expected"]-v["margin"])
    np.testing.assert_array_equal(v["tokens_voting"], x["tokens"][:, 2:10].sum(1)/4)
    np.testing.assert_array_equal(v["tokens_margin"], v["tokens_voting"])
    np.testing.assert_array_equal(v["tokens_expected"], x["tokens"][:, :2].sum(1))


def test_ties_missing_and_repeat():
    x = sample(4)
    x["rating"].fill(10000)
    x["choices"].fill(1)
    x["generated"].fill(None)
    x["chars"][:] = [[1,1], [1,1], [3,1], [1,3]]
    x["truth"][:] = True
    v = a.metrics(**x)
    for k, point in dict(margin=.5, expected=.5, direct=.5, direct_logit_tie=1., margin_any_zero=1.,
                         b_all_layouts=0., switch_label=1., switch_reduction=0., margin_switch_lower=0.,
                         margin_switch_upper=1., generated_excess_lower=-1., generated_excess_upper=1.,
                         generated_coverage=0., repeat_switch=0.).items():
        assert (v[k] == point).all(), k
    assert v["voting"].tolist() == [.5,.5,1,0]
    x["generated"].fill("B")
    x["generated"][1,8] = None
    x["generated"][2,0] = None
    x["generated"][3,8] = "A"
    x["choices"][:, 8, 1] += 1
    w = a.metrics(**x)
    assert w["generated_excess_lower"].tolist() == [1,0,-.25,0]
    assert w["generated_excess_upper"].tolist() == [1,1,1,0]
    assert (w["repeat_switch"] == 1).all()
    for k in a.POLICIES:
        np.testing.assert_array_equal(w[k], v[k])


def test_identical_content_and_one_zero():
    x = sample(1)
    x["truth"][:] = True
    x["choices"][0] = [[0,1], [0,1], [1,0], [1,0], [1,0], [1,0], [0,1], [0,1], [0,1]]
    x["generated"][0] = list("BBAAAABBB")
    v = a.metrics(**x)
    for k in ("switch_label", "repeat_switch", "switch_position", "switch_instruction", "margin", "voting",
              "margin_switch_upper", "generated_excess_lower", "generated_excess_upper"):
        assert v[k][0] == 0
    x["choices"][0,0] = [1,0]
    v = a.metrics(**x)
    assert v["margin_switch_lower"][0] == 0 and v["margin_switch_upper"][0] == .5
    assert v["switch_label"][0] == .25 and v["switch_reduction"][0] == -.25
    assert v["margin_zero"][0] == .25 and v["margin"][0] == .125


def test_expected_digit_vs_modal():
    x = sample(1)
    x["rating"][0] = [[10000, 0, 0, 0, 9999.9], [0, 10000, 0, 0, 0]]
    x["truth"][0] = False
    v = a.metrics(**x)
    assert v["expected"][0] == 0 and v["scores"][0] == 1


def test_joint_resampling_and_percentiles():
    v = a.metrics(**sample(13))
    sim = a.bootstrap(v)
    rows = np.random.default_rng(2026122651).integers(13, size=(20000,13))
    for name in ("expected_minus_margin", "voting_minus_margin", "switch_reduction",
                 "generated_excess_lower", "generated_excess_upper"):
        np.testing.assert_array_equal(sim[name][1:], v[name][rows].mean(1))
        assert sim[name][0] == v[name].mean()
    bounds, _, _ = a.decision(sim)
    for k, (lo, hi) in bounds.items():
        l, h = (k+"_lower",k+"_upper") if k=="generated_excess" else (k,k)
        assert lo == np.percentile(sim[l][1:], .625)
        assert hi == np.percentile(sim[h][1:], 99.375)


def test_boundaries_joint_and_independent_generation():
    raw = dict(expected_minus_margin=.01, voting_minus_margin=.03, switch_reduction=.11,
               generated_excess_lower=.11, generated_excess_upper=.9)
    def decide(**kw):
        return a.decision({k:np.array([-10.,v,v,v]) for k,v in dict(raw, **kw).items()})[-1]
    assert decide() == dict(joint="SUPPORTED", generated="SUPPORTED")
    assert decide(expected_minus_margin=0, generated_excess_lower=.1) == dict(joint="UNRESOLVED", generated="UNRESOLVED")
    assert decide(voting_minus_margin=-.01, switch_reduction=.1)["joint"] == "CONTRADICTED"
    assert decide(switch_reduction=.1)["joint"] == "UNRESOLVED"
    assert decide(generated_excess_lower=-1., generated_excess_upper=.09) == dict(joint="SUPPORTED",generated="CONTRADICTED")
    assert decide(generated_excess_lower=-1., generated_excess_upper=.1)["generated"] == "UNRESOLVED"


def synthetic(n):
    records = []
    labels = "key,gold,chars_1,chars_2\n"
    for i in range(n):
        key = a.digest(str(i).encode())
        labels += f"{key},{1+i%2},4,5\n"
        for c in a.CELLS:
            base = "000" if c == "rep" else c
            single = c.startswith("s")
            records.append(dict(key=key, cell=c, n=20, sha=a.digest((key+base).encode()),
                                logits=[0,1,2,3,4] if single else [0,1],
                                verdict=None if single else "B", generated=0 if single else 1))
    return labels.encode(), records


def fixture(root, monkeypatch, n=2):
    monkeypatch.setattr(a, "N", n)
    raw, records = synthetic(n)
    monkeypatch.setattr(a, "LABEL_SHA", a.digest(raw))
    (root / "labels.csv").write_bytes(raw)
    return records


def write(root, rec, **changes):
    data = b"".join(json.dumps(r).encode()+b"\n" for r in reversed(rec))
    meta = dict(a.pinned(), rows=a.N*11, attempts=a.N*11, peak_bytes=100, sha=a.digest(data), seconds=2)
    meta.update(changes)
    (root / "qwen.jsonl").write_bytes(data)
    (root / "qwen.meta.json").write_text(json.dumps(meta))


def test_full_synthetic_end_to_end(tmp_path, monkeypatch):
    write(tmp_path, fixture(tmp_path, monkeypatch, 800))
    d = a.evaluate(tmp_path)
    assert d["audit"]["calls"] == 8800
    assert d["audit"]["distinct_inputs"] == 8000
    assert d["audit"]["generated_tokens"] == 7200
    assert d["test_policy_cost"]["margin"] == dict(expected_calls=1600, expected_input_tokens=32000)
    assert d["counts"]["known_generated_switches"] == 3200
    # Constant literal B switches content every time. All summed margins are zero,
    # so worst-case instability is also one and the reduction is exactly zero.
    assert d["metrics"]["switch_reduction"] == [0., 0., 0.]
    assert d["verdict"] == dict(joint="CONTRADICTED", generated="SUPPORTED")
    assert d["audit"]["total_decode_steps"] == 8800
    assert d["metrics"]["margin_switch_upper"] == [1.,1.,1.]
    json.dumps(d, allow_nan=False)


@pytest.mark.parametrize("bad", ["absent","duplicate","bad_repeat","bad_token","duplicate_sha","hash",
                                "bool","float_n","infinite","unknown_cell","width","unexpected_field",
                                "generated_single","verdict_single","verdict_pair","length_pair","missing_key"])
def test_invalid_records(tmp_path, monkeypatch, bad):
    rows = fixture(tmp_path, monkeypatch)
    r = rows[2]
    if bad == "absent": rows.pop()
    elif bad == "duplicate": rows[-1] = rows[0]
    elif bad == "bad_repeat": rows[10]["sha"] = "a"*64
    elif bad == "bad_token": rows[10]["n"] += 1
    elif bad == "duplicate_sha": r["sha"] = rows[1]["sha"]
    elif bad == "hash": r["sha"] = "g"*64
    elif bad == "bool": r["logits"][0] = False
    elif bad == "float_n": r["n"] = 10.
    elif bad == "infinite": r["logits"][0] = float("inf")
    elif bad == "unknown_cell": r["cell"] = "1111"
    elif bad == "width": r["logits"].append(3)
    elif bad == "unexpected_field": r["extra"] = 2
    elif bad == "generated_single": rows[0]["generated"] = 1
    elif bad == "verdict_single": rows[0]["verdict"] = "B"
    elif bad == "verdict_pair": r["verdict"] = " B"
    elif bad == "length_pair": r["generated"] = 17
    elif bad == "missing_key": del r["verdict"]
    write(tmp_path,rows)
    with pytest.raises(ValueError):
        a.evaluate(tmp_path)


@pytest.mark.parametrize("field,value", [("model",[]), ("gpu","other"), ("requests","0"*64),
    ("blind","0"*64), ("template","0"*64), ("collector","0"*64), ("sha","0"*64), ("eos",[151645]),
    ("pad",0), ("candidate_ids",{}), ("max_padded_tokens",3000), ("attempts",45), ("rows",21),
    ("seconds",7201), ("seconds",False), ("peak_bytes",0), ("extra",None)])
def test_corrupt_meta(tmp_path, monkeypatch, field, value):
    write(tmp_path, fixture(tmp_path, monkeypatch), **{field:value})
    with pytest.raises(ValueError):
        a.evaluate(tmp_path)


def test_caps_labels_and_duplicate_fields(tmp_path, monkeypatch):
    rows = fixture(tmp_path, monkeypatch)
    rows[0]["n"] = 3000
    write(tmp_path,rows, max_padded_tokens=1536, attempts=23)
    assert a.evaluate(tmp_path)["metadata"]["max_padded_tokens"] == 1536
    labels = tmp_path / "labels.csv"
    labels.write_bytes(labels.read_bytes() + b"\n")
    with pytest.raises(ValueError):
        a.evaluate(tmp_path)
    with pytest.raises(ValueError):
        json.loads('{"x":1,"x":2}', object_pairs_hook=a.unique_fields)


@pytest.mark.parametrize("bad", ["key", "duplicate", "balance", "gold", "length", "length_sum", "extra"])
def test_malformed_labels_even_if_hash_matches(tmp_path, monkeypatch, bad):
    fixture(tmp_path, monkeypatch)
    p = tmp_path / "labels.csv"
    header, first, second = p.read_text().splitlines()
    key = first.split(",")[0]
    if bad == "key": first = first[1:]
    if bad == "duplicate": second = key + second[64:]
    if bad == "balance": first = key + ",2,4,5"
    if bad == "gold": first = key + ",0,4,5"
    if bad == "length": first = key + ",1,0,5"
    if bad == "length_sum": first = key + ",1,2995,5"
    if bad == "extra": first += ",5"
    p.write_text("\n".join([header,first,second])+"\n")
    monkeypatch.setattr(a, "LABEL_SHA", a.digest(p.read_bytes()))
    with pytest.raises(ValueError):
        a.labels(tmp_path)


def test_generated_all_unreadable(tmp_path, monkeypatch):
    rows = fixture(tmp_path, monkeypatch)
    for row in rows:
        row["verdict"] = None
    write(tmp_path, rows)
    d = a.evaluate(tmp_path)
    assert d["metrics"]["generated_coverage"] == [0.,0.,0.]
    assert d["simultaneous95"]["generated_excess"] == [-1.,1.]
    assert d["verdict"]["generated"] == "UNRESOLVED"
    assert d["counts"]["known_generated_pairs"] == 0
    json.dumps(d,allow_nan=False)


def test_anonymous_cli_replay(tmp_path, monkeypatch):
    rows = fixture(tmp_path, monkeypatch)
    monkeypatch.setattr(a, "HERE", tmp_path)
    write(tmp_path, rows)
    monkeypatch.setattr(sys, "argv", ["analyze50.py", "--root", str(tmp_path)])
    a.main()
    raw = (tmp_path / "analysis50.json").read_bytes()
    assert json.loads(raw)["primary"]["switch_reduction"] == "CONTRADICTED"
    monkeypatch.setattr(sys, "argv", ["analyze50.py", "--root", str(tmp_path),
                                     "--out", str(tmp_path / "second.json")])
    a.main()
    assert raw == (tmp_path / "second.json").read_bytes()
    (tmp_path / "collect50.py").write_text("changed")
    with pytest.raises(ValueError):
        a.evaluate(tmp_path)


def test_whole_prompt_draws_all_layouts_and_full_size():
    x = sample(800)
    v = a.metrics(**x)
    names = ["expected_minus_margin", "voting_minus_margin", "switch_reduction",
             "generated_excess_lower", "generated_excess_upper"]
    boot = a.bootstrap({k:v[k] for k in names})
    # Direct indexing on differently chunked draws also checks that chunk boundaries
    # and integer multiplicities never alter the original 20,000-by-800 stream.
    rng = np.random.default_rng(2026122651)
    for i in range(0, 20_000, 137):
        rows = rng.integers(800, size=(min(137, 20_000-i), 800))
        for k in names:
            np.testing.assert_array_equal(boot[k][i+1:i+1+len(rows)], v[k][rows].mean(axis=1))
