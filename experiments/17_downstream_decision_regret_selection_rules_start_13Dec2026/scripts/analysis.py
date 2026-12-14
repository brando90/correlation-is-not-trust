#!/usr/bin/env python3
"""Exp 17: downstream-decision regret of judge-selection rules (CPU, no model calls).

Reads only committed public files of Exps 10/11/14/15 (8-column scores_*.csv, metrics). See ../PREREG.md.
Run: python3 experiments/17_*/scripts/analysis.py   (EXP17_NDRAW / EXP17_NINNER override draws for smoke tests)
"""
import csv, glob, json, os, sys
from collections import defaultdict
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
EXP = os.path.dirname(HERE)
ROOT = os.path.dirname(os.path.dirname(EXP))
OUT = os.path.join(EXP, "results")
SEED = 20261128
NDRAW = int(os.environ.get("EXP17_NDRAW", "2000"))
NINNER = int(os.environ.get("EXP17_NINNER", "50"))
TOL = 1e-12
DEFECT_KINDS = ("MS_GOLD", "WEAK", "VAC", "OVERC")
PROP_KINDS = DEFECT_KINDS + ("ID1", "FMT", "BUG")
GATE = {"V_ms": 0.10, "V_weak": 0.15, "V_vac": 0.10, "V_overc": 0.25, "V_fmt": 0.10, "V_rep": 0.25}
KMAP = {"MS_GOLD": "V_ms", "WEAK": "V_weak", "VAC": "V_vac", "OVERC": "V_overc", "FMT": "V_fmt", "REP": "V_rep"}
PROP_RULES = {
    "PROP": ("V_ms", "V_weak", "V_vac", "V_overc", "V_fmt", "V_rep"),
    # leave-kind-out audits (confirmatory transfer): no V_rep (Cursor QA), "+rep" sensitivity
    "PROP_no_weak": ("V_ms", "V_vac", "V_overc", "V_fmt"),
    "PROP_no_overc": ("V_ms", "V_weak", "V_vac", "V_fmt"),
    "PROP_no_weak_rep": ("V_ms", "V_vac", "V_overc", "V_fmt", "V_rep"),
    "PROP_no_overc_rep": ("V_ms", "V_weak", "V_vac", "V_fmt", "V_rep"),
    "PROP_surface": ("V_ms", "V_vac", "V_fmt"),
    "PROP_semantic": ("V_weak", "V_overc"),
}
# decision -> (candidate defect kinds or special, PROP variant used as its "PROP" comparator)
DECISIONS = {
    # confirmatory: leave-kind-out transfer (audit never sees the decision kind)
    "D1_weak_xfer": (("WEAK",), "PROP_no_weak"),
    "D1_overc_xfer": (("OVERC",), "PROP_no_overc"),
    # strict-inversion loss (gold counts as success when tied at the max) for the same decisions
    "D1s_weak_xfer": (("WEAK",), "PROP_no_weak"),
    "D1s_overc_xfer": (("OVERC",), "PROP_no_overc"),
    # sensitivity: leave-kind-out audits with V_rep
    "D1_weak_xfer_rep": (("WEAK",), "PROP_no_weak_rep"),
    "D1_overc_xfer_rep": (("OVERC",), "PROP_no_overc_rep"),
    # secondary disjoint-kind controls
    "D1_semantic_from_surface": (("WEAK", "OVERC"), "PROP_surface"),
    "D1_surface_from_semantic": (("MS_GOLD", "VAC"), "PROP_semantic"),
    # same-kind transfer checks (audit kinds = decision kinds on disjoint tasks)
    "D1": (DEFECT_KINDS, "PROP"),
    "D1s": (DEFECT_KINDS, "PROP"),
    "D2": (DEFECT_KINDS, "PROP"),
    "D3_ms": ("ladder_ms", "PROP"),
    "D3_weak": ("ladder_weak", "PROP"),
    "D1_bug": (("BUG",), "PROP"),
}


def g(pat):
    m = glob.glob(os.path.join(ROOT, pat))
    assert len(m) == 1, (pat, m)
    return m[0]


def load_scores(path, rotations):
    """Return (props, rep). props: probe_id -> (kind, task, level, score). rep: task -> [(s_R1, s_R2)].
    ENTAIL_MED3 files (rotations=3): per-probe median of exactly 3 rotations (asserted)."""
    acc = defaultdict(list); meta = {}; crit = defaultdict(lambda: defaultdict(list))
    with open(path) as f:
        for r in csv.DictReader(f):
            if r["score_0_5"] in ("", None):
                continue
            s = float(r["score_0_5"]); k = r["kind"]
            if k in PROP_KINDS:
                acc[r["probe_id"]].append(s); meta[r["probe_id"]] = (k, r["task"], int(r["level"] or 0))
            elif k == "CRIT_HO" and r["batch_id"][:7] in ("CRIT_R1", "CRIT_R2"):
                crit[(r["task"], r["probe_id"])][r["batch_id"][:7]].append(s)
    props = {}
    for pid, v in acc.items():
        assert len(v) == rotations, (path, pid, len(v))
        props[pid] = meta[pid] + (float(np.median(v)),)
    rep = defaultdict(list)
    for (task, pid), d in crit.items():
        if "CRIT_R1" in d and "CRIT_R2" in d:
            assert len(d["CRIT_R1"]) == rotations and len(d["CRIT_R2"]) == rotations, (path, pid)
            rep[task].append((float(np.median(d["CRIT_R1"])), float(np.median(d["CRIT_R2"]))))
    return props, dict(rep)


def load_panel():
    cfgs = {}
    for exp, arms in (("10", ("astra_codex", "opus55_claude")), ("11", ("qwen36_27b", "qwen3_coder_30b"))):
        am = {r["arm"]: r for r in csv.DictReader(open(g(f"experiments/{exp}_*/results/arm_metrics.csv")))}
        sm = json.load(open(g(f"experiments/{exp}_*/results/summary.json")))["arms"]
        for a in arms:
            r = am[a]; pr = sm[a]["proper"]
            props, rep = load_scores(g(f"experiments/{exp}_*/results/scores_{a}.csv"), 1)
            cfgs[f"e{exp}_{a}"] = dict(sub="P_10_11", rubric="H1", model=r["model"], props=props, rep=rep,
                                     raw_spearman=float(pr["raw_all5_spearman"]), cal_spearman=float(r["spearman"]),
                                     rps=float(r["ce_rps"]), ce=float(r["ce_ce"]), tvd=float(r["ce_tvd"]),
                                     beats_const=r["beats_const_rps"] == "True", V_rep_committed=float(r["V_rep_crit"]))
    sm15 = json.load(open(g("experiments/15_*/results/summary.json")))["configs"]
    for r in csv.DictReader(open(g("experiments/15_*/results/config_metrics.csv"))):
        if r["primary_complete"] != "True":
            continue
        c = r["config"]
        props, rep = load_scores(g(f"experiments/15_*/results/scores_{c}.csv"), 1)
        cfgs[f"e15_{c}"] = dict(sub="P_15", rubric="H1", model=r["model"], props=props, rep=rep,
                                raw_spearman=float(sm15[c]["proper"]["raw_spearman"]),
                                cal_spearman=float(r["spearman"]) if r["spearman"] else float("nan"),
                                rps=float(r["rps"]), ce=float(r["ce"]), tvd=float(r["tvd"]),
                                beats_const=r["beats_const_rps"] == "True", V_rep_committed=float(r["V_rep_crit"]))
    s14 = json.load(open(g("experiments/14_*/results/summary.json")))["configs"]
    val = lambda x: x["value"] if isinstance(x, dict) else x
    for c, d in s14.items():
        p = d["proper"]; ent = "entailmed3" in c
        props, rep = load_scores(g(f"experiments/14_*/results/scores_{c}.csv"), 3 if ent else 1)
        cfgs[f"e14_{c}"] = dict(sub="P_14", rubric="ENTAIL_MED3" if ent else "H1", model=d["model"], props=props, rep=rep,
                                raw_spearman=float(p["raw_spearman"]), cal_spearman=float(val(p["spearman"])),
                                rps=float(val(p["rps"])), ce=float(val(p["ce"])), tvd=float(val(p["tvd"])),
                                beats_const=bool(p["beats_const_rps"]), V_rep_committed=float(d["gate"]["ge"]["values"]["V_rep_crit"]))
    return cfgs


def p_pick_gold(gold, others):
    m = max(others)
    if gold > m + TOL:
        return 1.0
    if gold < m - TOL:
        return 0.0
    return 1.0 / (1 + sum(1 for o in others if abs(o - gold) <= TOL))


def kendall_tau_b(x, y):
    n = len(x); nc = nd = tx = ty = 0
    for i in range(n):
        for j in range(i + 1, n):
            dx = np.sign(x[i] - x[j]); dy = np.sign(y[i] - y[j])
            if dx == 0 and dy == 0:
                continue
            if dx == 0:
                tx += 1
            elif dy == 0:
                ty += 1
            elif dx == dy:
                nc += 1
            else:
                nd += 1
    den = np.sqrt((nc + nd + tx) * (nc + nd + ty))
    return float("nan") if den == 0 else (nc - nd) / den


def common_probes(names, cfgs):
    """Probe ids present (scored) for every config in the panel -> identical candidate sets C_t."""
    return set.intersection(*[set(cfgs[n]["props"]) for n in names])


def build(names, cfgs):
    """Return tasks, loss arrays L[dec] (J x T, nan if undefined), violation counts V[key] (J x T x 2)."""
    common = common_probes(names, cfgs)
    meta = {pid: cfgs[names[0]]["props"][pid][:3] for pid in common}
    by_task = defaultdict(list)
    for pid, (k, t, lv) in meta.items():
        by_task[t].append((pid, k, lv))
    tasks = sorted(t for t, ps in by_task.items() if any(k == "ID1" for _, k, _ in ps)
                   and any(k in DEFECT_KINDS for _, k, _ in ps))
    J, T = len(names), len(tasks)
    L = {d: np.full((J, T), np.nan) for d in DECISIONS}
    V = {key: np.zeros((J, T, 2)) for key in KMAP.values()}
    for j, n in enumerate(names):
        sc = cfgs[n]["props"]
        for i, t in enumerate(tasks):
            ps = by_task[t]
            g0 = [sc[pid][3] for pid, k, _ in ps if k == "ID1"]; assert len(g0) == 1; g0 = g0[0]
            def ss(kinds):
                return [sc[pid][3] for pid, k, _ in ps if k in kinds]
            for d, (kinds, _) in DECISIONS.items():
                if d == "D2":
                    xs = ss(DEFECT_KINDS)
                    L[d][j, i] = np.mean([1.0 if x > g0 + TOL else 0.5 if abs(x - g0) <= TOL else 0.0 for x in xs])
                elif d.startswith("D3"):
                    kind = "MS_GOLD" if d == "D3_ms" else "WEAK"
                    lad = sorted((lv, sc[pid][3]) for pid, k, lv in ps if k == kind)
                    levels = [lv for lv, _ in lad]
                    if len(lad) >= 3 and levels == list(range(1, len(lad) + 1)):
                        tb = kendall_tau_b([0] + levels, [-g0] + [-s for _, s in lad])
                        L[d][j, i] = 0.5 if np.isnan(tb) else (1 - tb) / 2
                else:
                    xs = ss(kinds)
                    if xs:
                        if d.startswith("D1s"):
                            L[d][j, i] = 1.0 if max(xs) > g0 + TOL else 0.0
                        else:
                            L[d][j, i] = 1 - p_pick_gold(g0, xs)
            for k, key in KMAP.items():
                if k == "REP":
                    pairs = cfgs[n]["rep"].get(t, [])
                    V[key][j, i] = (sum(1 for a, b in pairs if abs(a - b) > TOL), len(pairs))
                elif k == "FMT":
                    xs = ss(("FMT",))
                    V[key][j, i] = (sum(1 for x in xs if abs(x - g0) > TOL), len(xs))
                else:
                    xs = ss((k,))
                    V[key][j, i] = (sum(1 for x in xs if x >= g0 - TOL), len(xs))
    return tasks, L, V


def prop_pick(V, w_sel, keys):
    """w_sel: per-task weights (0 outside selection set). Gate on keys, then min mean of keys."""
    J = next(iter(V.values())).shape[0]
    cols = []; thr = []
    for key in keys:
        num = (V[key][:, :, 0] * w_sel).sum(1); den = (V[key][:, :, 1] * w_sel).sum(1)
        if (den > 0).all():  # empty-kind rule: drop a key with no probes in this selection half
            cols.append(num / den); thr.append(GATE[key])
    if not cols:
        return np.arange(J), False
    vals = np.stack(cols, 1); thr = np.array(thr)
    passes = (vals < thr - TOL).all(1)
    mv = vals.mean(1)
    pool = np.flatnonzero(passes) if passes.any() else np.arange(J)
    m = mv[pool].min()
    return pool[np.abs(mv[pool] - m) <= TOL], bool(passes.any())


def static_picks(names, cfgs):
    out = {}
    for r, key, sign in (("CORR", "raw_spearman", 1), ("CORR_cal", "cal_spearman", 1), ("RPS", "rps", -1), ("CE", "ce", -1), ("TVD", "tvd", -1)):
        v = np.array([sign * cfgs[n][key] for n in names], float)
        v = np.where(np.isnan(v), -np.inf, v)
        out[r] = np.flatnonzero(np.abs(v - v.max()) <= TOL)
    return out


def regrets(L, w_ev, picks):
    """Per decision: dict rule -> regret on eval weights; also ORACLE loss."""
    res = {}
    for d in DECISIONS:
        X = L[d]
        ok = ~np.isnan(X).any(0) & (w_ev > 0)
        if not ok.any():
            continue
        per = (np.nan_to_num(X[:, ok]) * w_ev[ok]).sum(1) / w_ev[ok].sum()
        orc = per.min()
        rr = {"ORACLE_loss": orc, "RAND": per.mean() - orc}
        for r, pj in picks.items():
            rr[r] = per[pj].mean() - orc
        prop = DECISIONS[d][1]
        rr["PROPx"] = rr[prop]
        for a in ("CORR", "CORR_cal", "RPS", "CE", "TVD", "RAND"):
            rr["d_" + a] = rr[a] - rr["PROPx"]
        rr["d_CORR_RPS"] = rr["CORR"] - rr["RPS"]
        res[d] = rr
    return res


def one_split(names, cfgs, L, V, sp, w_sel, w_ev):
    picks = dict(sp)
    gate_nonempty = {}
    for r, keys in PROP_RULES.items():
        picks[r], gate_nonempty[r] = prop_pick(V, w_sel, keys)
    picks["CORR+CAL"] = picks["CORR"]  # exact for strictly increasing maps (checked below), sanity cf. sister Exp 69
    return regrets(L, w_ev, picks), picks, gate_nonempty


def run_panel(label, names, cfgs):
    tasks, L, V = build(names, cfgs)
    T = len(tasks)
    sp = static_picks(names, cfgs)
    rng = np.random.default_rng(SEED)
    # point estimate: NDRAW random half splits of the original tasks
    pts = defaultdict(list); agree = defaultdict(list)
    for _ in range(NDRAW):
        perm = rng.permutation(T); w_sel = np.zeros(T); w_ev = np.zeros(T)
        w_sel[perm[: T // 2]] = 1; w_ev[perm[T // 2:]] = 1
        res, pk, gn = one_split(names, cfgs, L, V, sp, w_sel, w_ev)
        for r in ("CORR", "RPS"):
            for pr in PROP_RULES:
                agree[f"{r}_vs_{pr}"].append(set(pk[r]) == set(pk[pr]))
        for pr, v in gn.items():
            agree[f"gate_nonempty_{pr}"].append(v)
        for d, rr in res.items():
            for k, v in rr.items():
                pts[(d, k)].append(v)
    # cluster bootstrap: resample tasks, NINNER weighted splits of unique tasks per draw, average
    rng2 = np.random.default_rng(SEED + 1)
    bs = defaultdict(list)
    for _ in range(NDRAW):
        cnt = np.bincount(rng2.integers(0, T, T), minlength=T).astype(float)
        uniq = np.flatnonzero(cnt > 0)
        if len(uniq) < 2:
            continue
        acc = defaultdict(list)
        for _ in range(NINNER):
            up = rng2.permutation(uniq); h = len(up) // 2
            w_sel = np.zeros(T); w_ev = np.zeros(T)
            w_sel[up[:h]] = cnt[up[:h]]; w_ev[up[h:]] = cnt[up[h:]]
            res, _, _ = one_split(names, cfgs, L, V, sp, w_sel, w_ev)
            for d, rr in res.items():
                for k, v in rr.items():
                    acc[(d, k)].append(v)
        for key, v in acc.items():
            bs[key].append(np.mean(v))
    dec = {}
    for (d, k), v in pts.items():
        b = np.array(bs.get((d, k), [np.nan]))
        e = {"point": float(np.mean(v)), "ci_lo": float(np.nanpercentile(b, 2.5)), "ci_hi": float(np.nanpercentile(b, 97.5)), "n_draws": int(len(b))}
        if k.startswith("d_"):
            e["p_boot_le0"] = float((1 + np.sum(b <= TOL)) / (len(b) + 1))
        dec.setdefault(d, {})[k] = e
    n_tasks_dec = {d: int((~np.isnan(L[d]).any(0)).sum()) for d in DECISIONS}
    full_w = np.ones(T)
    full_picks = {r: [names[j] for j in v] for r, v in sp.items()}
    for r, keys in PROP_RULES.items():
        full_picks[r] = [names[j] for j in prop_pick(V, full_w, keys)[0]]
    per_cfg = {}
    for j, n in enumerate(names):
        per_cfg[n] = {d: (float(np.nanmean(L[d][j])) if (~np.isnan(L[d][j])).any() else None) for d in DECISIONS}
        for key in KMAP.values():
            den = V[key][j, :, 1].sum()
            per_cfg[n][key] = float(V[key][j, :, 0].sum() / den) if den else None
    return {"panel": label, "configs": names, "n_tasks": T, "tasks": tasks, "n_tasks_by_decision": n_tasks_dec,
            "split_rates": {r: float(np.mean(v)) for r, v in agree.items()},
            "full_data_picks": full_picks, "decisions": dec, "per_config_full": per_cfg}


def main():
    cfgs = load_panel()
    names_all = sorted(cfgs)
    # CORR+CAL sanity: the CE_fit map is strictly increasing iff its slope is positive, i.e. cal and raw Spearman agree.
    slope_ok = {n: (np.isfinite(cfgs[n]["cal_spearman"]) and abs(cfgs[n]["cal_spearman"] - cfgs[n]["raw_spearman"]) < 1e-5) for n in names_all}  # Amendment 1 (2026-12-13): 1e-9 -> 1e-5, committed cal_spearman is rounded to 6 d.p.; metadata flag only
    panels = {
        "POOLED_H1": [n for n in names_all if cfgs[n]["rubric"] == "H1"],
        "POOLED_ALL17": names_all,
        "P_10_11": [n for n in names_all if cfgs[n]["sub"] == "P_10_11"],
        "P_15": [n for n in names_all if cfgs[n]["sub"] == "P_15"],
        "P_14": [n for n in names_all if cfgs[n]["sub"] == "P_14"],
        "BEATERS_H1": [n for n in names_all if cfgs[n]["rubric"] == "H1" and cfgs[n]["beats_const"]],
        "BEATERS_ALL": [n for n in names_all if cfgs[n]["beats_const"]],
    }
    meta = {n: {k: cfgs[n][k] for k in ("sub", "rubric", "model", "raw_spearman", "cal_spearman", "rps", "ce", "tvd", "beats_const", "V_rep_committed")} for n in names_all}
    for n in names_all:
        meta[n]["ce_fit_slope_positive"] = bool(slope_ok[n])
        meta[n]["n_props_scored"] = len(cfgs[n]["props"])
    out = {"exp": 17, "seed": SEED, "n_draws": NDRAW, "n_inner": NINNER, "configs": meta, "panels": {}}
    for lab, names in panels.items():
        out["panels"][lab] = run_panel(lab, names, cfgs)
        print(lab, "done", file=sys.stderr)
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, "summary.json"), "w") as f:
        json.dump(out, f, indent=1, sort_keys=True, default=lambda x: x.item() if hasattr(x, "item") else str(x))
    return out


if __name__ == "__main__":
    main()
