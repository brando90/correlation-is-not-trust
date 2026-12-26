"""Transfer the tie-only rule to the primary open-weight panel of Experiment 19."""
import json
import sys
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(next(HERE.parent.glob("34_*")) / "scripts"))
from analyze import HASHES, choices, ci, pt, put, rows, weights

MODELS = ["qwen36_27b", "qwen3_coder_30b", "phi4_14b", "qwen35_9b", "qwen3_14b", "qwen25_7b"]
SETS = {"BUG": ({"BUG"}, 37), "CORE": ({"WEAK", "VAC", "OVERC"}, 132)}


def read_model(m, kinds):
    first = m in MODELS[:2]
    data = rows(11 if first else 15, "scores_"+m+("" if first else "_k3"))
    scores = {}
    for r in data:
        if r["kind"] in kinds | {"ID1"} and r["score_0_5"]:
            s = int(r["score_0_5"])
            assert 0 <= s <= 5
            put(scores, r["probe_id"], (r["task"], s))
    records = [r for r in rows(19, "choices_"+m) if r["set"] == "lean" and r["kind"] in kinds]
    tasks = {r["pair_id"]:r["cluster"] for r in records}
    assert all(tasks[r["pair_id"]] == r["cluster"] for r in records)
    pair = choices(records)
    out = {}
    for key in sorted(pair):
        task = tasks[key]
        ref = "ID1__"+task+"__0"
        defect = key.removeprefix("lean__")
        if defect not in scores or ref not in scores:
            continue
        assert scores[ref][0] == task == scores[defect][0]
        p = pt(scores[ref][1], scores[defect][1])
        out[key] = (p, pair[key] if p == .5 else p, pair[key])
    return tasks, out


def summarize(data, w):
    p, r, a = data.mean(axis=0).T
    ties = data[:,:,0] == .5
    return dict(point=ci(p,w), routed=ci(r,w), always=ci(a,w), gain=ci(p-r,w),
                routed_minus_always=ci(r-a,w), ties=int(ties.sum()),
                routed_full_errors=int((data[:,:,1][ties]==1).sum()),
                routed_flips=int((data[:,:,1][ties]==.5).sum()),
                calls=2*int(ties.sum()), possible_calls=2*int(ties.size))


def main():
    output = {}
    for name,(kinds,n) in SETS.items():
        arms = {m:read_model(m, kinds) for m in MODELS}
        tasks = arms[MODELS[0]][0]
        assert len(tasks) == n and all(t==tasks for t,_ in arms.values())
        common = sorted(set.intersection(*(set(v) for t,v in arms.values())))
        clusters = [tasks[k] for k in common]
        w = weights(clusters)
        x = np.array([[v[k] for k in common] for t,v in arms.values()])
        stats = {m:summarize(x[j:j+1],w) for j,m in enumerate(MODELS)}
        stats["panel"] = summarize(x,w)
        output[name] = dict(planned=n, matched=len(common), tasks=len(set(clusters)),
                            missing={m:sorted(tasks.keys()-v.keys()) for m,(t,v) in arms.items()},
                            stats=stats)
        print(name,len(common),len(set(clusters)),stats["panel"])
        for m in MODELS:
            print(m,np.round(stats[m]["gain"],4),stats[m]["ties"])
    output["sha256"] = HASHES
    (HERE/"results").mkdir(exist_ok=True)
    (HERE/"results"/"transfer.json").write_text(json.dumps(output, sort_keys=True, indent=2, allow_nan=False)+"\n")


if __name__ == "__main__":
    main()
