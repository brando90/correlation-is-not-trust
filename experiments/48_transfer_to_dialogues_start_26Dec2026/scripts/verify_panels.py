"""Independent replay of 44–48 from numeric records. Run python3 verify.py from the bundle root."""
import csv
import hashlib
import json
import re
from pathlib import Path

import numpy as np
from scipy.optimize import minimize
from scipy.special import expit

if not __debug__:
    raise RuntimeError("Run without -O so integrity assertions remain active.")


def folder(number):
    path, = Path("experiments").glob(f"{number}_*/results")
    return path


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def panel(path, checksum):
    assert sha(path) == checksum, path
    return list(csv.DictReader(path.read_text().splitlines()))


def check(got, saved, tol=1e-12):
    assert np.shape(got) == np.shape(saved)
    np.testing.assert_allclose(got, saved, atol=tol, rtol=0, equal_nan=False)


def votes(row, sides):
    # First answer = −1, second = +1, tied vote = 0.
    return [v for v, side in zip((-1, 1, 0), (*sides, "tie"))
            for _ in range(int(row["votes_" + side]))]


def choose(row, field, sides):
    a, b = [int(row[field + "_" + side]) for side in sides]
    return (b > a) - (b < a)


def loss(pred, vote):
    return .5 if not pred or not vote else float(pred != vote)


def verify45():
    path = folder(45)
    rows = panel(path / "panel45.csv", "050476162e73e9d30e0c102a0179f8f560a488e1d356905662c122cb1e75be99")
    saved = json.loads((path / "replay45.json").read_text())["primary"]
    sides = ("hi", "lo")
    for arm in ("ordinary", "structured"):
        models = {}
        for tag in sorted({r["model"] for r in rows}):
            losses, ballots = [], 0
            for r in rows:
                targets = votes(r, sides)
                if r["model"] != tag or not targets:
                    continue
                ballots += len(targets)
                s, length = [choose(r, f, sides) for f in ("score", "chars")]
                c = [2 * int(r[f"{arm}_{side}_first"]) - 1 for side in sides]
                actions = [[s], [length], c, [s or length], [s] if s else c]
                losses.append([np.mean([loss(a, v) for a in rule for v in targets]) for rule in actions]
                              + [s == 0, c[0] != c[1]])
            assert len(losses) == 86 and ballots == 325
            m = dict(zip("S L C F T tie_rate flip_rate".split(), np.mean(losses, axis=0)))
            m["U"] = m["F"] + m["tie_rate"] * (m["C"] - m["F"])
            models[tag] = dict(m, F_minus_T=m["F"]-m["T"], U_minus_T=m["U"]-m["T"])
        models["panel"] = {k: np.mean([x[k] for x in models.values()]) for k in next(iter(models.values()))}
        for tag, stats in models.items():
            for name, point in stats.items():
                check(point, saved[arm][tag][name]["point"])
        print("45", arm, "U-T, F-T", *(float(models["panel"][k]) for k in ("U_minus_T", "F_minus_T")))


def verify46():
    path = folder(46)
    rows = panel(path / "panel.csv", "e48e1fc7c330f8ce7e661abe959cc19617c82869dc4f72dc12e52d12511f5a39")
    saved = json.loads((path / "summary.json").read_text())["all"]
    errors, n = [], 0
    for row in rows:
        ballots = votes(row, ("1", "2"))
        n += len(ballots)
        r, length = [choose(row, f, ("1", "2")) for f in ("helpfulness", "chars")]
        heldout = []
        for j, v in enumerate(ballots):
            others = np.sign(sum(ballots[:j] + ballots[j+1:]))
            heldout.append([loss(r, v), loss(r or length, v), loss(others, v)])
        errors.append(np.mean(heldout, axis=0))
    assert n == saved["votes"] == 27701 and len(errors) == saved["prompts"] == 8206
    r, length, other = np.mean(errors, axis=0)
    for name, val in dict(ratings=r, others=other, length_ties=length, ratings_minus_others=r-other,
                          length_minus_others=length-other, length_minus_ratings=length-r).items():
        check(val, saved["metrics"][name][0])
    print("46 ratings minus other votes", float(r-other))


def rps(x, y):
    """Ordinal likelihood with two positive threshold gaps and numerical derivatives."""
    z = (x - x[:128].mean()) / (x[:128].std() or 1)
    def forecast(p):
        cuts = p[:3].cumsum()
        return expit(cuts - z[:, None]*p[3]), cuts
    def objective(p):
        cdf, cuts = forecast(p)
        prob = np.diff(cdf[:128], axis=1, prepend=0., append=1.)
        return -np.log(prob[np.arange(128), y[:128]].clip(1e-15)).mean() + .01*(cuts@cuts+p[3]**2)
    fit = minimize(objective, [-1., 1., 1., 0.], method="L-BFGS-B",
                   bounds=[(None, None), (1e-6, None), (1e-6, None), (0, None)],
                   options={"ftol": 1e-14, "gtol": 1e-8})
    assert fit.success, fit.message
    # Two responses per prompt, each with three cumulative probability errors.
    observed = y[:, None] <= np.arange(3)
    def score(cdf):
        return ((cdf-observed[128:])**2).reshape(-1, 6).mean(1)
    return score(forecast(fit.x)[0][128:]), score(observed[:128].mean(0))


CELLS = [f"{i:03b}" for i in range(8)] + ["rep"]
REVISIONS = {"qwen": "aa8e72537993ba99e69dfaafa59ed015b17504d1",
             "phi": "2fe192450127e6a83f7441aef6e3ca586c338b77",
             "smol": "31b70e2e869a7173562077fd711b654946d38674"}


def journal(num, tag, keys, blind):
    path = folder(num)
    log = path / f"{tag}.jsonl"
    meta = json.loads((path / f"{tag}.meta.json").read_text())
    assert meta["sha"] == sha(log) and meta["blind"] == blind and meta["model"][1] == REVISIONS[tag]
    assert meta["dtype"] == "torch.bfloat16" and re.fullmatch("[0-9a-f]{64}", meta["template"])
    assert meta["collector"] == sha(path.parent / "scripts" / f"collect{num}.py")
    test = keys if num == 48 else keys[64:]
    cells = ("000", "100", "010", "rep") if num == 48 else CELLS
    expected = {(k, c) for k in test for c in cells}
    if num != 47:
        expected.update((k, c) for k in keys for c in ("s1", "s2"))
    data, inputs = {}, {}
    for row in map(json.loads, log.read_text().splitlines()):
        key = row["key"], row["cell"]
        assert key in expected and key not in data and type(row["n"]) is int and row["n"] > 0
        assert re.fullmatch("[0-9a-f]{64}", row["sha"])
        inputs[key] = row["sha"], row["n"]
        if num != 47:
            v = row["logits"]
            assert len(v) == (2 if key[1] in cells else 5) and np.isfinite(v).all()
            j = v.index(max(v))
            if num == 48:
                data[key] = v
            else:
                data[key] = "AB"[j] if key[1] in cells else j
        else:
            assert type(row["generated"]) is int
            assert row["decision"] in ("A", "B", "?") and 1 <= row["generated"] <= 16
            data[key] = row["decision"]
    assert len(data) == len(expected) == meta["rows"]
    assert all(inputs[k, "000"] == inputs[k, "rep"] for k in test)
    assert len({h for h, n in inputs.values()}) == len(data)-len(test)
    return data, inputs, meta


def measures(data, keys, truth):
    letters = np.array([[data[k,c] for c in CELLS] for k in keys[64:]])
    winners = letters.copy()
    for col, code in enumerate(CELLS[:8]+["000"]):
        text = "12" if code[0] == "0" else "21"
        labels = "AB" if code[1] == "0" else "BA"
        winners[:,col] = [text[labels.index(v)] if v != "?" else "?" for v in letters[:,col]]
    def switches(a, b):
        return compare(winners[:,a], winners[:,b])
    return winners[:,:8], dict(label_switch=switches([0,1,4,5], [2,3,6,7]),
        position_switch=switches([0,1,2,3], [4,5,6,7]), repeat_switch=switches([0],[8]),
        b_rate=compare(letters[:,:8], "A"), preference_error=compare(winners[:,:8], truth[:,None]),
        parse_failure=letters[:,:8]=="?", parse_failure_all=letters=="?")


def compare(a, b):
    return np.where((a=="?") | (b=="?"), np.nan, a!=b)


def bounds47(values, saved, draws, baseline=None, primary=False):
    known = np.isfinite(values)
    assert [known.size, known.sum(), (~known).sum()] == [saved[k] for k in ("denominator","known","unknown")]
    measured = values.astype(float) if baseline is None else baseline.astype(float) - values
    full = known.all(1)
    assert saved["complete_prompts"] == full.sum()
    for field, subset in (("point", measured if known.all() else []),
                          ("complete_edge_mean", measured[known]), ("complete_prompt_mean", measured[full])):
        if len(subset):
            check(np.mean(subset), saved[field])
        else:
            assert saved[field] is None
    ends = []
    for fill in (0, 1):
        complete = np.where(known, values, fill).astype(float)
        ends.append((complete if baseline is None else baseline-complete).mean(1))
    lo, hi = ends if baseline is None else ends[::-1]
    check([lo.mean(), hi.mean()], saved["bounds"])
    left, right = lo[draws].mean(1), hi[draws].mean(1)
    check([np.quantile(left,.025), np.quantile(right,.975)], saved["ci95"])
    if primary:
        ci = [np.quantile(left,.025/3), np.quantile(right,1-.025/3)]
        check(ci, saved["simultaneous95"])
        return ci


def paired():
    path = folder(44)
    manifest = path / "manifest.json"
    assert sha(manifest) == "07c9fab4b5d86abd1a49a6a64a71840f244d5a8cee93bbb4c248131dffdc0209"
    hashes = json.loads(manifest.read_text())["hashes"]
    rows = panel(path / "labels.csv", hashes["labels.csv"])
    keys = [r["key"] for r in rows]
    assert len(set(keys)) == 264 and [r["fold"] for r in rows] == ["dev"]*64 + ["test"]*200
    truth = np.array(["2" if int(r["preference_strength"]) > 0 else "1" for r in rows[64:]])
    y = np.array([int(r["helpfulness_"+i]) for r in rows for i in "12"])
    a = json.loads((path / "analysis44.json").read_text())
    b = json.loads((folder(47) / "summary47.json").read_text())
    d44, d47 = [np.random.default_rng(s).integers(200, size=(20000,200)) for s in (2026122644,2026122648)]
    assert a["seed"] == 2026122644 and b["seed"] == 2026122648 and a["draws"] == b["draws"] == 20000
    limits44, limits47 = [], []
    for tag in REVISIONS:
        old, inputs, m = journal(44, tag, keys, hashes["blind.jsonl"])
        new, other, n = journal(47, tag, keys, hashes["blind.jsonl"])
        assert all(inputs[k] == value for k, value in other.items())
        assert m["template"] == n["template"] and m["model"] == n["model"] and m["collector"] == n["requests"]
        u, x = measures(old, keys, truth)
        v, z = measures(new, keys, truth)
        saved = a["families"][tag]
        score, const = rps(np.array([old[k,c] for k in keys for c in ("s1","s2")]), y)
        label, repeat = x["label_switch"].mean(1), x["repeat_switch"].mean(1)
        stats = dict(switch_label=label, switch_position=x["position_switch"].mean(1),
                     switch_instruction=(u[:,::2]!=u[:,1::2]).mean(1), repeat_switch=repeat,
                     b=x["b_rate"].mean(1), direct=x["preference_error"].mean(1),
                     excess_label=label-repeat, rps=score, constant_rps=const, gain_rps=const-score)
        for name, metric in stats.items():
            tol = 2e-7 if name in ("gain_rps","rps") else 1e-12
            check(metric.mean(), saved["metrics"][name][0], tol)
            if name in ("excess_label","gain_rps"):
                ci = np.quantile(metric[d44].mean(1), [.025/6, 1-.025/6])
                check(ci, saved["simultaneous95"][name], tol)
                if name == "excess_label":
                    limits44.append(ci)
        report = b["models"][tag]
        bounds47(compare(u,v), report["interface_disagreement"], d47)
        for key in x:
            bounds47(x[key], report[key]["restricted"], d47)
            bounds47(z[key], report[key]["generated"], d47)
            ci = bounds47(z[key], report[key]["difference"], d47, x[key], key=="label_switch")
            if ci is not None:
                limits47.append(ci)
                print(tag, "44 excess, RPS gain", (label-repeat).mean(), (const-score).mean(),
                      "47 simultaneous CI", list(map(float,ci)))
    for bounds, threshold, result, default in ((limits44, .10, a, "unresolved"), (limits47, 0, b, "inconclusive")):
        assert len(bounds) == 3
        verdict = "supported" if all(lo > threshold for lo, _ in bounds) else default
        if any(hi < threshold for _, hi in bounds):
            verdict = "contradicted"
        assert verdict == result["verdict"].lower()


def contrasts48(row, records):
    """A first maximum selects A. Gold and predictions use -1 for response 1, +1 for 2."""
    key = row["key"]
    gold = 2 * int(row["gold"]) - 3
    winners = {}
    for code, answers in (("000", (-1, 1)), ("rep", (-1, 1)), ("010", (1, -1)), ("100", (1, -1))):
        logits = records[key, code]
        winners[code] = answers[logits.index(max(logits))]
    initial = winners["000"]
    switch, repeat = initial != winners["010"], initial != winners["rep"]
    single = (loss(initial, gold) + loss(winners["100"], gold)) / 2

    # Accumulate support for each response across orders, irrespective of its letter.
    a, b = records[key, "000"]
    c, d = records[key, "100"]
    margin = loss(np.sign((b+c) - (a+d)), gold)
    s1, s2 = (records[key, name] for name in ("s1", "s2"))
    rating = s2.index(max(s2)) - s1.index(max(s1))
    fallback = loss(np.sign(rating) if rating else choose(row, "chars", ("1", "2")), gold)
    compare_ties = loss(np.sign(rating), gold) if rating else single
    return dict(excess_label=switch-repeat, direct_minus_margin_position=single-margin,
                length_ties_minus_compare_ties=fallback-compare_ties, switch_label=switch,
                repeat_switch=repeat, direct=single, margin_position=margin,
                length_ties=fallback, compare_ties=compare_ties, tie=rating == 0)


def verify48():
    path = folder(48)
    manifest = path / "manifest.json"
    assert sha(manifest) == "18d2c81771a6d6b340319a1c3fe1a1ad856bb2194faac367eb4739e5a96d4b7e"
    hashes = json.loads(manifest.read_text())["hashes"]
    rows = panel(path / "labels.csv", hashes["labels.csv"])
    keys = [r["key"] for r in rows]
    assert len(rows) == len(set(keys)) == 800
    logs = {t: journal(48, t, keys, hashes["blind.jsonl"]) for t in REVISIONS}
    saved = json.loads((path / "analysis48.json").read_text())
    assert saved["seed"] == 2026122649 and saved["draws"] == 20000
    thresholds = dict(excess_label=.10, direct_minus_margin_position=0., length_ties_minus_compare_ties=0.)
    assert saved["primary_thresholds"] == thresholds
    for _, _, meta in logs.values():
        assert meta["requests"] == sha(folder(44).parent / "scripts" / "collect44.py")
    models = {t: [contrasts48(row, data) for row in rows] for t, (data, _, _) in logs.items()}
    indices = np.random.default_rng(2026122649).integers(800, size=(20000, 800))
    for name in models["qwen"][0]:
        effects = np.array([[r[name] for r in model] for model in models.values()])
        for tag, values in zip(models, effects):
            check(values.mean(), saved["families"][tag]["metrics"][name][0])
        report = saved["panel"]
        check(effects.mean(), report["metrics"][name][0])
        if name in thresholds:
            # Sum half-points first to preserve strict threshold comparisons.
            draws = effects.sum(axis=0)[indices].sum(axis=1) / (3 * 800)
            check(np.quantile(draws, [.025, .975]), report["metrics"][name][1:])
            lo, hi = np.quantile(draws, [.025/3, 1-.025/3])
            check([lo, hi], report["simultaneous95"][name])
            cutoff = thresholds[name]
            verdict = "SUPPORTED" if lo > cutoff else "CONTRADICTED" if hi < cutoff else "UNRESOLVED"
            assert verdict == saved["verdict"][name]
            print("48", name, effects.mean(), lo, hi, verdict)


if __name__ == "__main__":
    verify45()
    verify46()
    paired()
    verify48()
    print("Independent replay passed.")
