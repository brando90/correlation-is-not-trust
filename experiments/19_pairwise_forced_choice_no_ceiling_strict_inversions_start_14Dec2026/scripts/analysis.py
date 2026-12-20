#!/usr/bin/env python3
"""Exp 19 analysis (CPU). Reads public choices_*.csv (results/) and, for the human side, the private
items.jsonl via Exp 18's code (skampere1 only). Writes results/summary.json. See ../PREREG.md."""
import csv, glob, importlib.util, itertools, json, os, sys
from collections import defaultdict
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); EXP = os.path.dirname(HERE); ROOT = os.path.dirname(os.path.dirname(EXP))
RES = os.path.join(EXP, "results"); SEED = 20261128; B = int(os.environ.get("EXP19_B", "2000"))
HUMAN = {"qwen36_27b": "e11_qwen36_27b", "qwen3_coder_30b": "e11_qwen3_coder_30b", "qwen3_14b": "e15_qwen3_14b_k3",
         "qwen35_9b": "e15_qwen35_9b_k3", "qwen25_7b": "e15_qwen25_7b_k3", "phi4_14b": "e15_phi4_14b_k3"}
PRIMARY_BEATER = "qwen36_27b"


def load_choices():
    J = {}
    for f in sorted(glob.glob(os.path.join(RES, "choices_*.csv"))):
        cfg = os.path.basename(f)[8:-4]
        d = defaultdict(dict); meta = {}; firsts = []
        for r in csv.DictReader(open(f)):
            meta[r["pair_id"]] = (r["set"], r["cluster"], r["kind"])
            if r["picked_good"] != "":
                d[r["pair_id"]][r["order"]] = int(r["picked_good"])
                firsts.append(int(r["choice"] == "A"))
        out = {}
        for pid, o in d.items():
            if len(o) == 2:
                g = o["good_first"] + o["bad_first"]
                out[pid] = dict(set=meta[pid][0], cluster=meta[pid][1], kind=meta[pid][2], cc=int(g == 2), ci=int(g == 0), flip=int(g == 1), acc=g / 2.0)
        J[cfg] = dict(pairs=out, n_rows=sum(1 for _ in open(f)) - 1, p_first=float(np.mean(firsts)) if firsts else None, n_meta=len(meta))
    return J


def boot_mean(vals, clusters, rng_seed=SEED, B=B):
    vals = np.asarray(vals, float); cl = np.asarray(clusters)
    keys = sorted(set(cl)); idx = {k: np.flatnonzero(cl == k) for k in keys}
    rng = np.random.default_rng(rng_seed); bs = []
    for _ in range(B):
        pick = rng.choice(len(keys), len(keys), replace=True)
        ii = np.concatenate([idx[keys[p]] for p in pick])
        bs.append(vals[ii].mean())
    return dict(point=float(vals.mean()), ci_lo=float(np.percentile(bs, 2.5)), ci_hi=float(np.percentile(bs, 97.5)), n=int(len(vals)), n_clusters=len(keys))


def subset(J, cfgs, setname, kinds=None):
    common = set.intersection(*[{p for p, v in J[c]["pairs"].items() if v["set"] == setname and (kinds is None or v["kind"] in kinds)} for c in cfgs])
    return sorted(common)


CORE = {"WEAK", "OVERC", "VAC"}  # Amendment 1: primary Lean endpoint
PRIMARY_PANEL = ["qwen36_27b", "qwen3_coder_30b", "qwen3_14b", "qwen35_9b", "qwen25_7b", "phi4_14b"]
MARGIN_CI = 0.05; TOST = 0.02


def ids_for(J, c, setname, kinds=None):
    return {p for p, v in J[c]["pairs"].items() if v["set"] == setname and (kinds is None or v["kind"] in kinds)}


def ci_of(a, lo=2.5, hi=97.5):
    a = np.asarray(a, float); a = a[np.isfinite(a)]
    return dict(point=float(a.mean()), ci_lo=float(np.percentile(a, lo)), ci_hi=float(np.percentile(a, hi)),
                p_two=float(min(1.0, 2 * min((a <= 0).mean(), (a >= 0).mean()))))


def holm(ps):
    order = sorted(range(len(ps)), key=lambda i: ps[i]); adj = [0.0] * len(ps); run = 0.0
    for r, i in enumerate(order):
        run = max(run, min(1.0, (len(ps) - r) * ps[i])); adj[i] = run
    return adj


def paired_lean(J, a, b, kinds, B=B, seed=(SEED, 1919)):
    ids = sorted(ids_for(J, a, "lean", kinds) & ids_for(J, b, "lean", kinds))
    if not ids:
        return None
    tasks = sorted({J[a]["pairs"][i]["cluster"] for i in ids}); tidx = {t: [i for i in ids if J[a]["pairs"][i]["cluster"] == t] for t in tasks}
    rng = np.random.default_rng(list(seed)); da = []
    for _ in range(B):
        ii = [i for p in rng.choice(len(tasks), len(tasks)) for i in tidx[tasks[p]]]
        da.append(np.mean([J[a]["pairs"][i]["acc"] - J[b]["pairs"][i]["acc"] for i in ii]))
    r = ci_of(da); r["n_pairs"] = len(ids); r["n_tasks"] = len(tasks); return r


def main():
    J = load_choices(); cfgs = sorted(J)
    S = dict(exp=19, amendment=1, B=B, seed=SEED, configs=cfgs, per_judge={}, pairs={}, verdicts={},
             valid={c: dict(rows=J[c]["n_rows"], pairs_total=J[c]["n_meta"], valid_pairs=len(J[c]["pairs"]), p_first=J[c]["p_first"]) for c in cfgs})
    sets = {"lean_core": ("lean", CORE), "lean_all": ("lean", None), "rb_math": ("rb", {"math-prm"}), "rb_code": ("rb", {"hep-python"})}
    for k in ("WEAK", "OVERC", "VAC", "MS_GOLD", "BUG"):
        sets["lean_" + k] = ("lean", {k})
    for c in cfgs:  # own-valid (primary per judge, Amendment 1)
        S["per_judge"][c] = {}
        for sn, (st, kd) in sets.items():
            ids = sorted(ids_for(J, c, st, kd))
            if ids:
                P = J[c]["pairs"]; cl = [P[i]["cluster"] for i in ids]
                S["per_judge"][c][sn] = {m: boot_mean([P[i][m] for i in ids], cl) for m in ("ci", "acc", "flip", "cc")}
    panel = [c for c in PRIMARY_PANEL if c in J]
    common = sorted(set.intersection(*[ids_for(J, c, "lean", CORE) for c in panel])) if panel else []
    S["common_valid_core_n"] = len(common)
    if common:  # sensitivity: common-valid per judge + panel mean
        for c in panel:
            S["per_judge"][c]["lean_core_commonvalid"] = {"ci": boot_mean([J[c]["pairs"][i]["ci"] for i in common], [J[c]["pairs"][i]["cluster"] for i in common])}
        pm = [np.mean([J[c]["pairs"][i]["ci"] for c in panel]) for i in common]
        S["panel_mean_ci_core"] = dict(boot_mean(pm, [J[panel[0]]["pairs"][i]["cluster"] for i in common]), judges=panel)
    hum = {c: HUMAN[c] for c in cfgs if c in HUMAN}; human_draws = None
    # Fix 12-20-2026 (mega-QA): the preregistered H19-sep pair is fixed by existing human data over the whole primary panel,
    # including judges whose Exp 19 run has not finished; their human metrics are loaded too.
    hum_all = {c: HUMAN[c] for c in PRIMARY_PANEL if c in HUMAN}
    if hum and os.environ.get("EXP19_NO_HUMAN") != "1":
        spec = importlib.util.spec_from_file_location("e18", glob.glob(os.path.join(ROOT, "experiments/18_*/scripts/selection_uncertainty.py"))[0])
        e18 = importlib.util.module_from_spec(spec); spec.loader.exec_module(e18)
        items, cfgs17, names, human, tr_tasks, ho_tasks, panels, dec = e18.setup()
        rng = np.random.default_rng([SEED, 19]); human_draws = []
        S["human_full"] = {c: e18.stats_for(human[h], {t: 1 for t in tr_tasks}, {t: 1 for t in ho_tasks}) for c, h in hum.items()}
        S["human_full_primary_panel"] = {c: e18.stats_for(human[h], {t: 1 for t in tr_tasks}, {t: 1 for t in ho_tasks}) for c, h in hum_all.items() if h in human}
        for b in range(B):
            mtr = defaultdict(int); mho = defaultdict(int)
            for t in rng.choice(len(tr_tasks), len(tr_tasks)): mtr[tr_tasks[t]] += 1
            for t in rng.choice(len(ho_tasks), len(ho_tasks)): mho[ho_tasks[t]] += 1
            human_draws.append({c: e18.stats_for(human[h], mtr, mho) for c, h in hum.items()})
    pair_keys = list(itertools.combinations(cfgs, 2)); recs = {}
    for a, b in pair_keys:
        r = paired_lean(J, a, b, CORE)
        if r is None:
            continue
        rec = {"d_lean_core_acc": r}
        if human_draws and a in hum and b in hum:
            rec["d_rps"] = ci_of([d[a]["rps"] - d[b]["rps"] for d in human_draws])
            rec["d_rps_90"] = ci_of([d[a]["rps"] - d[b]["rps"] for d in human_draws], 5, 95)
            rec["d_spearman"] = ci_of([d[a]["spearman"] - d[b]["spearman"] for d in human_draws])
        recs[(a, b)] = rec
    hp = [(k, v) for k, v in recs.items() if "d_rps" in v]
    adj = holm([v["d_lean_core_acc"]["p_two"] for _, v in hp])
    n_mis = 0; n_nondetect = 0
    inc0 = lambda c: c["ci_lo"] <= 0 <= c["ci_hi"]
    for (k, v), pa in zip(hp, adj):
        v["lean_p_holm"] = pa
        v["nondetect_human_but_lean_sep"] = bool(inc0(v["d_rps"]) and inc0(v["d_spearman"]) and not inc0(v["d_lean_core_acc"]))
        v["human_misleads_holm"] = bool((not inc0(v["d_rps"])) and pa < 0.05 and np.sign(v["d_rps"]["point"]) == np.sign(v["d_lean_core_acc"]["point"]))
        n_mis += v["human_misleads_holm"]; n_nondetect += v["nondetect_human_but_lean_sep"]
    for (a, b), v in recs.items():
        S["pairs"][f"{a}__vs__{b}"] = v
    # verdicts (Amendment 1)
    pj = S["per_judge"].get(PRIMARY_BEATER, {}).get("lean_core", {}).get("ci")
    S["verdicts"]["H19-strict"] = "NOT RUN" if pj is None else ("SUPPORTED" if pj["ci_lo"] > MARGIN_CI else ("NONZERO BELOW 0.05 MARGIN" if pj["ci_lo"] > 0 else "NOT SUPPORTED"))
    pm = S.get("panel_mean_ci_core")
    S["verdicts"]["H19-strict-panel"] = "NOT RUN (<4 primary judges)" if (pm is None or len(panel) < 4) else ("SUPPORTED" if pm["ci_lo"] > MARGIN_CI else ("NONZERO BELOW 0.05 MARGIN" if pm["ci_lo"] > 0 else "NOT SUPPORTED"))
    S["verdicts"]["strict_ci_lo_gt0_by_set"] = {sn: [c for c in cfgs if S["per_judge"][c].get(sn, {}).get("ci", {}).get("ci_lo", 0) > 0] for sn in ("lean_core", "lean_MS_GOLD", "lean_BUG", "rb_math", "rb_code")}
    if human_draws:
        top = sorted(S.get("human_full_primary_panel", hum), key=lambda c: S.get("human_full_primary_panel", S["human_full"])[c]["rps"])[:2]
        S["primary_pair"] = top
        missing = [c for c in top if c not in J]
        key = tuple(sorted(top)); v = recs.get(key)
        if v is None or missing:
            S["verdicts"]["H19-sep"] = "NOT RUN"
        else:
            eq = v["d_rps_90"]["ci_lo"] > -TOST and v["d_rps_90"]["ci_hi"] < TOST
            S["verdicts"]["H19-sep"] = ("SUPPORTED" if (eq and not inc0(v["d_lean_core_acc"])) else "NOT SUPPORTED") + f" (pair {key}; human RPS equivalent within ±{TOST}: {eq}; Lean core acc diff excludes 0: {not inc0(v['d_lean_core_acc'])})"
        S["verdicts"]["H19-mislead"] = ("SUPPORTED" if n_mis >= 1 else "NOT SUPPORTED") + f" ({n_mis} of {len(hp)} pairs, Holm-adjusted Lean contrasts)"
        S["verdicts"]["descriptive_nondetect_pairs"] = f"{n_nondetect} of {len(hp)}"
        from scipy.stats import spearmanr
        hs = [c for c in cfgs if c in hum]
        for sn in ("lean_core", "rb_math", "rb_code"):
            if len(hs) >= 4 and all(sn in S["per_judge"][c] for c in hs):
                r = spearmanr([-S["human_full"][c]["rps"] for c in hs], [S["per_judge"][c][sn]["acc"]["point"] for c in hs])
                S["verdicts"][f"rank_corr_negRPS_vs_{sn}_acc"] = dict(rho=float(r.statistic), p=float(r.pvalue), n=len(hs))
    json.dump(S, open(os.path.join(RES, "summary.json"), "w"), indent=1, default=float)
    print(json.dumps(S["verdicts"], indent=1, default=float))


if __name__ == "__main__":
    main()
