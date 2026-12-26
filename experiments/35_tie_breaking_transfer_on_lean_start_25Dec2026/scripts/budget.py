"""Post hoc checks for tie routing at equal comparison counts and across tasks."""
import json
import numpy as np
from transfer import HERE, MODELS, SETS, read_model, weights


def interval(x):
    return [float(x[0]), *np.percentile(x[1:], [2.5,97.5]).tolist()]


def check_reference(m, kinds, keys, tasks, w):
    # RN_d is a new reference for the pointwise comparison only. There is no
    # paired choice log for the renamed references, so do not transplant one.
    from analyze import rows, put
    first = m in MODELS[:2]
    data = rows(11 if first else 15, "scores_"+m+("" if first else "_k3"))
    score = {}
    for row in data:
        if row["kind"] in kinds | {"ID1", "RN_d"} and row["score_0_5"]:
            put(score, row["probe_id"], int(row["score_0_5"]))
    ref = np.array([score["ID1__"+tasks[k]+"__0"] for k in keys])
    alt = np.array([score["RN_d__"+tasks[k]+"__1"] for k in keys])
    bad = np.array([score[k.removeprefix("lean__")] for k in keys])
    return dict(reference_at_max=int(sum(ref==5)), renamed_at_max=int(sum(alt==5)),
                renamed_strict_errors=int(sum(bad>alt)), n=len(keys),
                renamed_strict_rate=interval(w @ (bad>alt)))


def main():
    out = {}
    for name,(kinds,n) in SETS.items():
        runs = [read_model(m,kinds) for m in MODELS]
        tasks = runs[0][0]
        keys = sorted(tasks)
        assert len(keys)==n and all(set(data)==set(keys) for _,data in runs)
        groups = np.array([tasks[k] for k in keys])
        x = np.array([[data[k] for k in keys] for _,data in runs])
        p,r,a = x.transpose(2,0,1)
        ties = p == .5
        # Each judge compares exactly as many randomly selected pairs as it has
        # ties. Conditional on its recorded calls every pair has inclusion k/n.
        w = np.vstack((np.full(n,1/n),weights(groups)))
        k = w @ ties.T
        uniform = (1-k)*(w @ p.T) + k*(w @ a.T)
        diff = (uniform-w @ r.T).mean(axis=1)
        # External correctness labels for pointwise non-ties are never used
        # by the policy. They explain when keeping a strict choice can hurt.
        from_strict = np.where(ties,0,a-p)
        np.testing.assert_allclose(a-r,from_strict)
        by_task = [(p[:,groups!=g]-r[:,groups!=g]).mean() for g in np.unique(groups)]
        out[name] = dict(random_loss=interval(uniform.mean(axis=1)),
                         random_minus_routed=interval(diff),
                         strict_point_errors=int((p==1).sum()),
                         strict_point_calls=int((~ties).sum()),
                         strict_to_flip=int(((p==0)&(a==.5)).sum()),
                         strict_to_wrong=int(((p==0)&(a==1)).sum()),
                         leave_one_task_out_gain=[float(min(by_task)),float(max(by_task))])
        out[name]["reference_check"] = {
            m:check_reference(m,kinds,keys,tasks,w) for m in MODELS}
        # The first three judges have greedy scoring and comparison logs.
        # This changes panel membership, so it cannot identify a temperature effect.
        from transfer import summarize
        out[name]["greedy_subset"] = dict(models=MODELS[:3], **summarize(x[:3],w[1:]))
        print(name,out[name]["greedy_subset"])
    (HERE/"results"/"budget.json").write_text(json.dumps(out,indent=2,sort_keys=True)+"\n")


if __name__ == "__main__":
    main()
