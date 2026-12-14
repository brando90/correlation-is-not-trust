#!/usr/bin/env python3
"""Exp 18: selection uncertainty of human-metric judge picks (CPU, no model calls). See ../PREREG.md.

Reads the private VeriBench human-study items.jsonl IN PLACE on skampere1 (sha256 asserted; never written out),
the public scores_*.csv of Exps 10/11/14/15, and reuses Exp 07 (CE_fit, losses) and Exp 17 (decision losses, PROP).
Run (repo root): python3 experiments/18_*/scripts/selection_uncertainty.py
Env: EXP18_B (draws, default 2000), EXP18_NPROC (default 16), EXP18_ITEMS (path), EXP18_RATER=1 (secondary rater resampling).
"""
import csv, glob, hashlib, importlib.util, json, os, sys, time
from collections import defaultdict
from multiprocessing import Pool
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
EXP = os.path.dirname(HERE)
ROOT = os.path.dirname(os.path.dirname(EXP))
OUT = os.path.join(EXP, "results")
SEED = 20261128
B = int(os.environ.get("EXP18_B", "2000"))
NPROC = int(os.environ.get("EXP18_NPROC", "16"))
RATER = os.environ.get("EXP18_RATER", "0") == "1"
ITEMS = os.environ.get("EXP18_ITEMS", "/lfs/skampere1/0/brando9/veribench_e39/experiments/100_karpathy_recipe_tc_judge_search_human_train_val_test/inputs/items.jsonl")
SHA = "ad9ed552fc2ffac6328e6010bf6be82215dd74f1eddd791622d433126877a96c"
TOL = 1e-12
PARITY_TOL = 1e-4
CONF = ("D1_weak_xfer", "D1_overc_xfer")
DECS = CONF + ("D1", "D2", "D3_weak", "D1s")
PANELS_REPORT = ("POOLED_H1", "P_10_11", "P_15", "POOLED_ALL17")


def g(pat):
    m = sorted(glob.glob(os.path.join(ROOT, pat)))
    assert len(m) == 1, (pat, m)
    return m[0]


def load_mod(name, pat):
    spec = importlib.util.spec_from_file_location(name, g(pat))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


os.chdir(ROOT)
e07 = load_mod("e07", "experiments/07_*/scripts/analysis.py")
e17 = load_mod("e17", "experiments/17_*/scripts/analysis.py")


def load_items():
    raw = open(ITEMS, "rb").read()
    assert hashlib.sha256(raw).hexdigest() == SHA, "items.jsonl sha256 mismatch"
    items = [json.loads(l) for l in raw.decode().splitlines() if l.strip()]
    for it in items:  # same reduction as Exp 07 load_items_verified
        it["all5_ratings"] = [int(round(float(it[p]))) for p in ("p1", "p2", "p3", "p4", "p5") if it[p] is not None]
    return {it["item"]: it for it in items}


def scores_path(name):
    exp, rest = name.split("_", 1)
    return g(f"experiments/{exp[1:]}_*/results/scores_{rest}.csv")


def load_crit(path):
    tr = defaultdict(list); r1 = defaultdict(list)
    with open(path) as f:
        for r in csv.DictReader(f):
            if r["score_0_5"] in ("", None):
                continue
            s = float(r["score_0_5"])
            if r["kind"] == "CRIT_TR":
                tr[r["item"]].append(s)
            elif r["kind"] == "CRIT_HO" and r["batch_id"].startswith("CRIT_R1"):
                r1[r["item"]].append(s)
    med = lambda d: {k: float(np.median(v)) for k, v in d.items()}
    return med(tr), med(r1)


def setup():
    items = load_items()
    cfgs17 = e17.load_panel()
    names = sorted(cfgs17)
    human = {}
    for n in names:
        tr, r1 = load_crit(scores_path(n))
        tri = sorted(i for i in tr if i in items and items[i]["split"] == "train")
        hoi = sorted(i for i in r1 if i in items and items[i]["split"] in ("val", "test"))
        human[n] = dict(tr_s=np.array([tr[i] / 5.0 for i in tri]), tr_R=[items[i]["all5_ratings"] for i in tri],
                        tr_task=[items[i]["task"] for i in tri], tr_item=tri, ho_item=hoi,
                        ho_s=np.array([r1[i] / 5.0 for i in hoi]), ho_R=[items[i]["all5_ratings"] for i in hoi],
                        ho_task=[items[i]["task"] for i in hoi])
    tr_tasks = sorted({it["task"] for it in items.values() if it["split"] == "train"})
    ho_tasks = sorted({it["task"] for it in items.values() if it["split"] in ("val", "test")})
    panels = {
        "POOLED_H1": [n for n in names if cfgs17[n]["rubric"] == "H1"],
        "POOLED_ALL17": names,
        "P_10_11": [n for n in names if cfgs17[n]["sub"] == "P_10_11"],
        "P_15": [n for n in names if cfgs17[n]["sub"] == "P_15"],
    }
    dec = {}
    for p, pn in panels.items():
        tasks, L, V = e17.build(pn, cfgs17)
        dec[p] = dict(names=pn, tasks=tasks, L={d: L[d] for d in DECS}, V=V)
    return items, cfgs17, names, human, tr_tasks, ho_tasks, panels, dec


def stats_for(h, mtr, mho, rr=None):
    """Human-side metrics of one config under task multiplicities mtr/mho (dict task -> count)."""
    ix = np.repeat(np.arange(len(h["tr_task"])), [mtr.get(t, 0) for t in h["tr_task"]])
    jx = np.repeat(np.arange(len(h["ho_task"])), [mho.get(t, 0) for t in h["ho_task"]])
    if len(ix) < 3 or len(jx) < 3:
        return dict(spearman=np.nan, rps=np.nan, ce=np.nan, tvd=np.nan)
    trR = [h["tr_R"][i] for i in ix]; hoR = [h["ho_R"][j] for j in jx]
    if rr is not None:  # Amendment 2: one shared per-item rater resample per draw (paired across configs)
        trR = [rr[h["tr_item"][i]] for i in ix]
        hoR = [rr[h["ho_item"][j]] for j in jx]
    fit = e07.fit_ce_ordinal(h["tr_s"][ix], trR)
    L = e07.per_item_losses(fit(h["ho_s"][jx]), hoR)
    sp = e07.spearman_corr(list(h["ho_s"][jx] * 5.0), [float(np.mean(r)) for r in hoR])
    return dict(spearman=np.nan if sp is None else sp, rps=float(L["rps"].mean()), ce=float(L["ce"].mean()), tvd=float(L["tvd"].mean()))


def pick(vals, sign):
    v = sign * np.asarray(vals, float)
    v = np.where(np.isnan(v), -np.inf, v)
    return np.flatnonzero(np.abs(v - v.max()) <= TOL)


def eval_panel(P, S, names_all, w):
    """P: panel dict; S: name -> stats; w: per-task weights. Returns dec -> rule -> (loss, picks)."""
    pn = P["names"]
    sp = {"CORR": pick([S[n]["spearman"] for n in pn], 1), "RPS": pick([S[n]["rps"] for n in pn], -1),
          "CE": pick([S[n]["ce"] for n in pn], -1), "TVD": pick([S[n]["tvd"] for n in pn], -1)}
    out = {}
    for d in DECS:
        X = P["L"][d]
        ok = ~np.isnan(X).any(0) & (w > 0)
        if not ok.any():
            continue
        per = (np.nan_to_num(X[:, ok]) * w[ok]).sum(1) / w[ok].sum()
        prop_rule = e17.DECISIONS[d][1]
        pj, _ = e17.prop_pick(P["V"], w, e17.PROP_RULES[prop_rule])
        r = {k: float(per[v].mean()) for k, v in sp.items()}
        r["PROPx"] = float(per[pj].mean()); r["ORACLE"] = float(per.min()); r["RAND"] = float(per.mean())
        r["picks"] = {k: [pn[i] for i in v] for k, v in list(sp.items()) + [("PROPx", pj)]}
        r["per"] = {pn[i]: float(per[i]) for i in range(len(pn))}
        out[d] = r
    return out


def one_draw(b):
    rng = np.random.default_rng([SEED, b])
    rr = None
    if RATER:
        rng_r = np.random.default_rng([SEED, b, 7])
        rr = {k: list(rng_r.choice(v, size=len(v), replace=True)) for k, v in sorted(G["ratings"].items())}
    mtr = defaultdict(int); mho = defaultdict(int)
    for t in rng.choice(len(G["tr_tasks"]), len(G["tr_tasks"]), replace=True):
        mtr[G["tr_tasks"][t]] += 1
    for t in rng.choice(len(G["ho_tasks"]), len(G["ho_tasks"]), replace=True):
        mho[G["ho_tasks"][t]] += 1
    S = {n: stats_for(G["human"][n], mtr, mho, rr) for n in G["names"]}
    res = {"S": S}
    for p, P in G["dec"].items():
        T = len(P["tasks"])
        w = np.bincount(rng.choice(T, T, replace=True), minlength=T).astype(float)
        res[p] = eval_panel(P, S, G["names"], w)
    return res


G = {}


def init(state):
    G.update(state)


def ci(a):
    a = np.asarray(a, float); a = a[np.isfinite(a)]
    if not len(a):
        return None
    return dict(point=float(a.mean()), ci_lo=float(np.percentile(a, 2.5)), ci_hi=float(np.percentile(a, 97.5)),
                p_le0=float((1 + (a <= 0).sum()) / (len(a) + 1)), n=int(len(a)))


def verdict(c_by_panel, key):
    def st(c):
        if c is None:
            return "na"
        return "win" if c["ci_lo"] > TOL else "loss" if c["ci_hi"] < -TOL else "null"
    prim = [st(c_by_panel["POOLED_H1"][d][key]) for d in CONF]
    rep = [st(c_by_panel[p][d][key]) for p in ("P_10_11", "P_15") for d in CONF]
    if "loss" in prim:
        v = "REFUTED"
    elif prim.count("win") == 2 and "loss" not in rep:
        v = "CONFIRMED"
    elif prim.count("win") == 1:  # Amendment 2: PREREG says exactly one
        v = "PARTIAL"
    else:
        v = "INCONCLUSIVE"
    return dict(verdict=v, primary=dict(zip(CONF, prim)), replication=rep)


def main():
    t0 = time.time()
    items, cfgs17, names, human, tr_tasks, ho_tasks, panels, dec = setup()
    state = dict(names=names, human=human, tr_tasks=tr_tasks, ho_tasks=ho_tasks, dec=dec,
                 ratings={k: v["all5_ratings"] for k, v in items.items()})
    init(state)
    # parity gate (full sample)
    full_m_tr = {t: 1 for t in tr_tasks}; full_m_ho = {t: 1 for t in ho_tasks}
    full = {n: stats_for(human[n], full_m_tr, full_m_ho) for n in names}
    parity = {}
    for n in names:
        c = cfgs17[n]
        diffs = {"spearman": abs(full[n]["spearman"] - c["raw_spearman"]), "rps": abs(full[n]["rps"] - c["rps"]),
                 "ce": abs(full[n]["ce"] - c["ce"]), "tvd": abs(full[n]["tvd"] - c["tvd"])}
        parity[n] = dict(recomputed=full[n], committed=dict(spearman=c["raw_spearman"], rps=c["rps"], ce=c["ce"], tvd=c["tvd"]),
                         absdiff=diffs, n_tr=len(human[n]["tr_task"]), n_ho=len(human[n]["ho_task"]),
                         ok=bool(all(np.isfinite(v) and v <= PARITY_TOL for v in diffs.values())))
        print(n, "parity", parity[n]["ok"], {k: round(v, 6) for k, v in diffs.items()}, flush=True)
    os.makedirs(OUT, exist_ok=True)
    tag = "_rater" if RATER else ""
    if os.environ.get("EXP18_PARITY_ONLY") == "1":
        json.dump(dict(parity=parity), open(os.path.join(OUT, f"parity{tag}.json"), "w"), indent=1, default=float)
        return
    bad_h1 = [n for n in panels["POOLED_H1"] if not parity[n]["ok"]]
    full_dec = {p: eval_panel(P, full, names, np.ones(len(P["tasks"]))) for p, P in dec.items()}
    with Pool(NPROC, initializer=init, initargs=(state,)) as pool:
        draws = pool.map(one_draw, range(B), chunksize=4)
    summ = dict(exp=18, B=B, seed=SEED, rater_resampling=RATER, parity=parity, parity_fail_pooled_h1=bad_h1,
                primary_aborted=bool(bad_h1), n_tr_tasks=len(tr_tasks), n_ho_tasks=len(ho_tasks), panels={})
    for p in dec:
        pn = dec[p]["names"]
        ps = {"n_configs": len(pn), "n_tasks": len(dec[p]["tasks"]), "decisions": {}}
        for rule, key, sign in (("CORR", "spearman", 1), ("RPS", "rps", -1), ("CE", "ce", -1), ("TVD", "tvd", -1)):
            cnt = defaultdict(float)
            for dr in draws:
                pj = pick([dr["S"][n][key] for n in pn], sign)
                for j in pj:
                    cnt[pn[j]] += 1.0 / len(pj)
            ps.setdefault("pick_prob", {})[rule] = {k: v / B for k, v in sorted(cnt.items(), key=lambda kv: -kv[1])}
        ps["full_sample"] = {d: {k: v for k, v in r.items() if k != "per"} for d, r in full_dec[p].items()}
        for d in DECS:
            rows = [dr[p][d] for dr in draws if d in dr[p]]
            if not rows:
                continue
            dd = {k: ci([r[k] for r in rows]) for k in ("CORR", "RPS", "CE", "TVD", "PROPx", "ORACLE", "RAND")}
            dd["CORR_minus_RPS"] = ci([r["CORR"] - r["RPS"] for r in rows])
            dd["CORR_minus_PROPx"] = ci([r["CORR"] - r["PROPx"] for r in rows])
            dd["RPS_minus_PROPx"] = ci([r["RPS"] - r["PROPx"] for r in rows])
            pcnt = defaultdict(float)
            for r in rows:
                for j in r["picks"]["PROPx"]:
                    pcnt[j] += 1.0 / len(r["picks"]["PROPx"]) / len(rows)
            dd["PROPx_pick_prob"] = dict(sorted(pcnt.items(), key=lambda kv: -kv[1]))
            ps["decisions"][d] = dd
        summ["panels"][p] = ps
    # paired human-metric and decision-loss differences, top pairs
    pairs = [("e15_astra_codex_k3", "e10_opus55_claude"), ("e10_astra_codex", "e10_opus55_claude")]
    summ["pairs"] = {}
    for a, b2 in pairs:
        k = f"{a}__minus__{b2}"
        summ["pairs"][k] = {m: ci([dr["S"][a][m] - dr["S"][b2][m] for dr in draws]) for m in ("rps", "ce", "tvd", "spearman")}
        for d in CONF:
            summ["pairs"][k]["loss_" + d] = ci([dr["POOLED_H1"][d]["per"][a] - dr["POOLED_H1"][d]["per"][b2] for dr in draws if d in dr["POOLED_H1"]])
    C = {p: summ["panels"][p]["decisions"] for p in summ["panels"]}
    summ["verdicts"] = {"H18-corr-vs-rps": verdict(C, "CORR_minus_RPS"), "H18-human-vs-prop (CORR)": verdict(C, "CORR_minus_PROPx"),
                        "H18-human-vs-prop (RPS)": verdict(C, "RPS_minus_PROPx")}
    pp = summ["panels"]["POOLED_H1"]["pick_prob"]["RPS"]
    summ["verdicts"]["H18-rps-fragile"] = dict(verdict="SUPPORTED" if max(pp.values()) < 0.80 else "NOT SUPPORTED", modal=max(pp.items(), key=lambda kv: kv[1]))
    pr = summ["pairs"]["e15_astra_codex_k3__minus__e10_opus55_claude"]
    inc0 = lambda c: c["ci_lo"] <= 0 <= c["ci_hi"]
    summ["verdicts"]["H18-indistinguishable"] = dict(
        verdict="SUPPORTED" if inc0(pr["rps"]) and inc0(pr["spearman"]) and not inc0(pr["loss_D1_weak_xfer"]) else "NOT SUPPORTED",
        rps_includes_0=inc0(pr["rps"]), spearman_includes_0=inc0(pr["spearman"]), loss_weak_includes_0=inc0(pr["loss_D1_weak_xfer"]))
    if bad_h1:
        summ["verdicts"]["NOTE"] = f"primary aborted per PREREG parity gate: {bad_h1}"
    summ["runtime_s"] = time.time() - t0
    json.dump(summ, open(os.path.join(OUT, f"summary{tag}.json"), "w"), indent=1, default=float)
    print(json.dumps(summ["verdicts"], indent=1, default=float))


if __name__ == "__main__":
    main()
