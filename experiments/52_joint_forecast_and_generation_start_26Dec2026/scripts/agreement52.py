"""Descriptive stratification by the archived rating gap and votes."""
import json
from pathlib import Path
import numpy as np
import analyze52 as analysis

ROOT = Path(__file__).resolve().parents[1] / "results"
SEED = 2026122654
DRAWS = 20000


def group(row):
    gap = int(row["helpfulness_2"]) - int(row["helpfulness_1"])
    d = int(row["preference_strength"])
    a, b, u = (int(row["votes_"+key]) for key in ("1","2","tie"))
    if d == 0 or (b-a)*d <= 0 or min(a,b,u) < 0:
        raise ValueError("Unexpected vote orientation")
    return min(a,b)==u==0 and abs(gap)>=2 and d*gap>0


def measurements(calls, truth):
    cells = calls[:, :8]
    actual = np.array([2 if c[0]==c[1] else 1 for c in analysis.CHOICES[:8]])
    selected = np.where(cells=="B",actual,3-actual)
    usable = (cells=="A") | (cells=="B")
    left, right = [0,1,4,5], [2,3,6,7]
    def limits(valid, changed):
        return np.column_stack(((valid & changed).mean(axis=1),(~valid | changed).mean(axis=1)))
    switch = limits(usable[:,left] & usable[:,right], selected[:,left] != selected[:,right])
    rep = calls[:,8:9]
    repeat = limits(usable[:,:1] & ((rep=="A") | (rep=="B")), cells[:,:1]!=rep)
    error = limits(usable,selected!=truth[:,None])
    return dict(label=switch, repeat=repeat, excess=switch-repeat[:,::-1], error=error)


def summarize(rows, calls):
    truth = np.array([2 if int(row["preference_strength"])>0 else 1 for row in rows])
    strata = np.array([group(row) for row in rows])
    assert len(rows)==200 and strata.sum()==63 and calls.shape == (200,9)
    values = measurements(calls,truth)
    rng = np.random.default_rng(SEED)
    results, samples = {}, {}
    def describe(v):
        return dict(bounds=v[0].tolist(), marginal95=[float(np.quantile(v[1:,0],.025)),
                                                      float(np.quantile(v[1:,1],.975))])
    for name, mask in (("strong",strata), ("other",~strata)):
        n = int(mask.sum())
        draws = rng.integers(n,size=(DRAWS,n))
        metrics = {}
        for key,v in values.items():
            x = v[mask]
            sample = np.vstack((x.mean(axis=0),x[draws].mean(axis=1)))
            samples[name,key] = sample
            m = metrics[key] = describe(sample)
            if key != "excess":
                unit = {"label":4,"repeat":1,"error":8}[key]
                m.update(counts=np.rint(x.sum(0)*unit).astype(int).tolist(), denominator=n*unit)
        if metrics["repeat"]["counts"]==[0,0]:
            metrics["repeat"]["exact_upper95_independent"] = 1.-.025**(1/n)
        results[name] = dict(n=n,metrics=metrics)
    diff = samples["strong","excess"]-samples["other","excess"][:,::-1]
    return dict(seed=SEED,draws=DRAWS,groups=results,excess_strong_minus_other=describe(diff))


if __name__ == "__main__":
    rows = analysis.labels()
    data, audit = analysis.load_panel(ROOT, rows)
    d = summarize(rows[analysis.DEV:], data["generated"])
    d.update(log_sha256=audit["sha256"],status="Exploratory. Marginal intervals only.")
    (ROOT/"agreement52.json").write_text(json.dumps(d,indent=2,allow_nan=False)+"\n")
