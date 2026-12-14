import importlib.util, os, math, tempfile, csv
import numpy as np
spec = importlib.util.spec_from_file_location("a", os.path.join(os.path.dirname(__file__), "..", "scripts", "analysis.py"))
a = importlib.util.module_from_spec(spec); spec.loader.exec_module(a)

def test_pick_gold_ties():
    assert a.p_pick_gold(5, [4, 3]) == 1.0
    assert a.p_pick_gold(4, [5, 3]) == 0.0
    assert abs(a.p_pick_gold(5, [5, 5, 3]) - 1/3) < 1e-12

def test_tau_b():
    assert abs(a.kendall_tau_b([0, 1, 2], [-5, -4, -3]) - 1.0) < 1e-12
    assert math.isnan(a.kendall_tau_b([0, 1], [1, 1]))

def _write(path, rows):
    with open(path, "w", newline="") as f:
        w = csv.writer(f); w.writerow(["batch_id", "slot", "probe_id", "kind", "task", "item", "level", "score_0_5"]); w.writerows(rows)

def test_rotation_median_and_rep():
    d = tempfile.mkdtemp(); p = os.path.join(d, "s.csv")
    rows = []
    for rot, s in enumerate([3, 5, 4]):
        rows.append([f"PROP_000__rot{rot}", 1, "WEAK__x", "WEAK", "t", "i", 1, s])
        rows.append([f"CRIT_R1_000__rot{rot}", 1, "CRIT_HO__t__a", "CRIT_HO", "t", "i", 0, 4])
        rows.append([f"CRIT_R2_000__rot{rot}", 1, "CRIT_HO__t__a", "CRIT_HO", "t", "i", 0, [4, 2, 2][rot]])
    _write(p, rows)
    props, rep = a.load_scores(p, 3)
    assert props["WEAK__x"][3] == 4.0
    assert rep["t"] == [(4.0, 2.0)]

def _toy_cfgs():
    # two judges, two tasks; judge A ties weak with gold (V_weak), judge B is perfect
    def props(weak):
        out = {}
        for t in ("t1", "t2"):
            out[f"ID1_{t}"] = ("ID1", t, 0, 5.0)
            out[f"W1_{t}"] = ("WEAK", t, 1, weak)
            out[f"W2_{t}"] = ("WEAK", t, 2, weak - 1)
            out[f"W3_{t}"] = ("WEAK", t, 3, weak - 2)
            out[f"M1_{t}"] = ("MS_GOLD", t, 1, 4.0)
        return out
    base = dict(sub="X", rubric="H1", model="m", rep={}, cal_spearman=0.5, ce=1, tvd=0.5, beats_const=True, V_rep_committed=0)
    return {"A": dict(base, props=props(5.0), raw_spearman=0.9, rps=0.13), "B": dict(base, props=props(3.0), raw_spearman=0.7, rps=0.14)}

def test_build_and_prop_pick():
    c = _toy_cfgs(); names = ["A", "B"]
    tasks, L, V = a.build(names, c)
    assert tasks == ["t1", "t2"]
    assert abs(L["D1"][0, 0] - 0.5) < 1e-12 and L["D1"][1, 0] == 0.0
    assert V["V_weak"][0, 0, 0] == 1 and V["V_weak"][1, 0, 0] == 0
    assert list(a.prop_pick(V, np.ones(2), a.PROP_RULES["PROP"])[0]) == [1]
    sp = a.static_picks(names, c)
    assert list(sp["CORR"]) == [0] and list(sp["RPS"]) == [0]

def test_monotone_invariance():
    # strictly increasing recalibration leaves D1/D2/D3 unchanged (sanity check only; sister repo Exp 69)
    c = _toy_cfgs(); f = lambda x: 0.3 + 0.1 * x ** 2
    c2 = {k: dict(v, props={p: m[:3] + (f(m[3]),) for p, m in v["props"].items()}) for k, v in c.items()}
    _, L1, _ = a.build(["A", "B"], c); _, L2, _ = a.build(["A", "B"], c2)
    for d in L1:
        assert np.array_equal(np.isnan(L1[d]), np.isnan(L2[d]))
        assert np.allclose(np.nan_to_num(L1[d]), np.nan_to_num(L2[d]))

def test_strict_and_empty_kind():
    c = _toy_cfgs(); tasks, L, V = a.build(["A", "B"], c)
    assert L["D1s"][0, 0] == 0.0 and abs(L["D1"][0, 0] - 0.5) < 1e-12  # tie at max: strict loss 0, uniform loss 0.5
    # no VAC/OVERC/FMT probes in toy: those keys are dropped, PROP still decides on V_ms/V_weak
    picks, nonempty = a.prop_pick(V, np.ones(2), a.PROP_RULES["PROP"])
    assert list(picks) == [1]
