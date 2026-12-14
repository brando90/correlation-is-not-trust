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
        d = defaultdict(dict); meta = {}
        for r in csv.DictReader(open(f)):
            meta[r["pair_id"]] = (r["set"], r["cluster"], r["kind"])
            if r["picked_good"] != "":
                d[r["pair_id"]][r["order"]] = int(r["picked_good"])
        out = {}
        for pid, o in d.items():
            if len(o) == 2:
                g = o["good_first"] + o["bad_first"]
                out[pid] = dict(set=meta[pid][0], cluster=meta[pid][1], kind=meta[pid][2], cc=int(g == 2), ci=int(g == 0), flip=int(g == 1), acc=g / 2.0)
        J[cfg] = dict(pairs=out, n_rows=sum(1 for _ in open(f)) - 1)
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


def main():
    J = load_choices(); cfgs = sorted(J)
    S = dict(exp=19, B=B, seed=SEED, configs=cfgs, valid={c: dict(rows=J[c]["n_rows"], valid_pairs=len(J[c]["pairs"])) for c in cfgs}, per_judge={}, pairs={}, verdicts={})
    sets = {"lean": ("lean", None), "rb_math": ("rb", {"math-prm"}), "rb_code": ("rb", {"hep-python"})}
    for k in ("WEAK", "OVERC", "VAC", "MS_GOLD", "BUG"):
        sets["lean_" + k] = ("lean", {k})
    common = {sn: subset(J, cfgs, st, kd) for sn, (st, kd) in sets.items()}
    for c in cfgs:
        S["per_judge"][c] = {}
        for sn, ids in common.items():
            if not ids:
                continue
            P = J[c]["pairs"]; cl = [P[i]["cluster"] for i in ids]
            S["per_judge"][c][sn] = {m: boot_mean([P[i][m] for i in ids], cl) for m in ("ci", "acc", "flip", "cc")}
        # own-valid (not common) strict inversion on lean, sensitivity
        own = [p for p, v in J[c]["pairs"].items() if v["set"] == "lean"]
        if own:
            S["per_judge"][c]["lean_ownvalid"] = {"ci": boot_mean([J[c]["pairs"][i]["ci"] for i in own], [J[c]["pairs"][i]["cluster"] for i in own])}
    S["common_n"] = {k: len(v) for k, v in common.items()}
    # human side (paired), via Exp 18 functions
    hum = {c: HUMAN[c] for c in cfgs if c in HUMAN}
    human_draws = None
    if hum and os.environ.get("EXP19_NO_HUMAN") != "1":
        spec = importlib.util.spec_from_file_location("e18", glob.glob(os.path.join(ROOT, "experiments/18_*/scripts/selection_uncertainty.py"))[0])
        e18 = importlib.util.module_from_spec(spec); spec.loader.exec_module(e18)
        items, cfgs17, names, human, tr_tasks, ho_tasks, panels, dec = e18.setup()
        rng = np.random.default_rng([SEED, 19]); human_draws = []
        full = {c: e18.stats_for(human[h], {t: 1 for t in tr_tasks}, {t: 1 for t in ho_tasks}) for c, h in hum.items()}
        S["human_full"] = full
        for b in range(B):
            mtr = defaultdict(int); mho = defaultdict(int)
            for t in rng.choice(len(tr_tasks), len(tr_tasks)): mtr[tr_tasks[t]] += 1
            for t in rng.choice(len(ho_tasks), len(ho_tasks)): mho[ho_tasks[t]] += 1
            human_draws.append({c: e18.stats_for(human[h], mtr, mho) for c, h in hum.items()})
    # paired judge comparisons
    ids = common["lean"]; rng = np.random.default_rng([SEED, 1919])
    tasks = sorted({J[cfgs[0]]["pairs"][i]["cluster"] for i in ids}) if ids else []
    tidx = {t: [i for i in ids if J[cfgs[0]]["pairs"][i]["cluster"] == t] for t in tasks}
    picks = [rng.choice(len(tasks), len(tasks)) for _ in range(B)]
    def ci(a):
        a = np.asarray(a, float); a = a[np.isfinite(a)]
        return dict(point=float(a.mean()), ci_lo=float(np.percentile(a, 2.5)), ci_hi=float(np.percentile(a, 97.5)))
    n_sep = n_mis = 0
    for a, b in itertools.combinations(cfgs, 2):
        if not ids:
            break
        da = []
        for pk in picks:
            ii = [i for p in pk for i in tidx[tasks[p]]]
            da.append(np.mean([J[a]["pairs"][i]["acc"] - J[b]["pairs"][i]["acc"] for i in ii]))
        rec = {"d_lean_acc": ci(da)}
        if human_draws and a in hum and b in hum:
            rec["d_rps"] = ci([d[a]["rps"] - d[b]["rps"] for d in human_draws])
            rec["d_spearman"] = ci([d[a]["spearman"] - d[b]["spearman"] for d in human_draws])
            inc0 = lambda c: c["ci_lo"] <= 0 <= c["ci_hi"]
            sep = inc0(rec["d_rps"]) and inc0(rec["d_spearman"]) and not inc0(rec["d_lean_acc"])
            # mislead: human RPS significantly favors one judge (lower RPS better) while Lean accuracy significantly favors the other
            mis = (not inc0(rec["d_rps"])) and (not inc0(rec["d_lean_acc"])) and (np.sign(rec["d_rps"]["point"]) == np.sign(rec["d_lean_acc"]["point"]))
            rec.update(separable_by_decisions_only=bool(sep), human_misleads=bool(mis)); n_sep += sep; n_mis += mis
        S["pairs"][f"{a}__vs__{b}"] = rec
    pj = S["per_judge"].get(PRIMARY_BEATER, {}).get("lean", {}).get("ci")
    S["verdicts"]["H19-strict"] = "NOT RUN" if pj is None else ("SUPPORTED" if pj["ci_lo"] > 1e-12 else "NOT SUPPORTED")
    S["verdicts"]["H19-strict-panel"] = {sn: [c for c in cfgs if S["per_judge"][c].get(sn, {}).get("ci", {}).get("ci_lo", 0) > 1e-12] for sn in ("lean", "rb_math", "rb_code")}
    S["verdicts"]["H19-sep"] = ("SUPPORTED" if n_sep >= 1 else "NOT SUPPORTED") + f" ({n_sep} pairs)"
    S["verdicts"]["H19-mislead"] = ("SUPPORTED" if n_mis >= 1 else "NOT SUPPORTED") + f" ({n_mis} pairs)"
    if human_draws:
        from scipy.stats import spearmanr
        hs = [c for c in cfgs if c in hum]
        for sn in ("lean", "rb_math", "rb_code"):
            if len(hs) >= 4 and all(sn in S["per_judge"][c] for c in hs):
                r = spearmanr([-S["human_full"][c]["rps"] for c in hs], [S["per_judge"][c][sn]["acc"]["point"] for c in hs])
                S["verdicts"][f"rank_corr_negRPS_vs_{sn}_acc"] = dict(rho=float(r.statistic), p=float(r.pvalue), n=len(hs))
    json.dump(S, open(os.path.join(RES, "summary.json"), "w"), indent=1, default=float)
    print(json.dumps(S["verdicts"], indent=1, default=float))


if __name__ == "__main__":
    main()
