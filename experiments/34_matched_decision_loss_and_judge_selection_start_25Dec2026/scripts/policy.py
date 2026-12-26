"""Exploratory analysis after viewing the matched contrasts. No label changes."""
from analyze import (MODELS, FRONT, OUT, ci, choices, compare, json, np, pt, rows,
                     scores, weights)


def evaluate(point, pair, tasks=None):
    keys = sorted(point.keys() & pair.keys())
    route = {k: pair[k] if point[k] == .5 else point[k] for k in keys}
    old = {k: point[k] for k in keys}
    new = {k: pair[k] for k in keys}
    result = compare(old, route, set(keys), tasks)
    result["pair_minus_route"] = compare(new, route, set(keys), tasks)["old_minus_new"]
    groups = [tasks[k] if tasks else k for k in keys]
    delta = np.array([old[k]-new[k] for k in keys])
    result["all_pair_leave_one_group_out"] = [fn(float(delta[np.array(groups)!=g].mean())
                                                for g in set(groups)) for fn in (min, max)]
    result["all_pair_equal_group"] = ci([delta[np.array(groups)==g].mean()
                                         for g in sorted(set(groups))], weights(sorted(set(groups))))
    result["calls_if_routed"] = 2 * list(old.values()).count(.5)
    result["calls_if_all"] = 2 * len(keys)
    result["correct_to_wrong_or_flip"] = sum(old[k] == 0 and new[k] > 0 for k in keys)
    result["tie_to_correct"] = sum(old[k] == .5 and new[k] == 0 for k in keys)
    result["tie_to_wrong"] = sum(old[k] == .5 and new[k] == 1 for k in keys)
    return result


def main():
    out = {"Lean": {}, "natural": {}, "ordinary": {}}
    for m in MODELS:
        if m in FRONT:
            data = rows(22, f"scores_{m}_unnamed_entail")
            ref = {r["task"]: int(r["score_0_5"]) for r in data if r["kind"] == "ID1"}
            bugs = {r["task"]+"__"+r["probe_id"]: r for r in data if r["kind"] == "BUG"}
            loss = {k: pt(ref[r["task"]], int(r["score_0_5"])) for k,r in bugs.items()}
            gate = choices(rows(33, f"choices_{m}_33b_lean_bug_gate"))
            out["Lean"][m] = evaluate(loss, gate, {k:r["task"] for k,r in bugs.items()})
        # Use isolated scores here to avoid a shared batch between validation and test.
        v = scores(rows(33, f"scores_{m}_33a_bs1_nat"), True)
        loss = {k:pt(good[0],bad[0]) for k,(bad,good) in v.items()}
        ordinary = rows(31, f"choices_{m}_exp31a_pw") if m in FRONT else rows(32, f"choices_{m}_exp32_pw_vllm")
        check = choices(rows(33, f"choices_{m}_33a_dcj_pw_nat"))
        plain = choices(ordinary)
        common = loss.keys() & check.keys() & plain.keys()
        for name, arm in [("natural",check), ("ordinary",plain)]:
            out[name][m] = evaluate({k:loss[k] for k in common}, arm)
    (OUT/"routing.json").write_text(json.dumps(out, indent=2, sort_keys=True, allow_nan=False)+"\n")
    for g,group in out.items():
        for m,v in group.items():
            print(g,m,v["matched"],v["calls_if_routed"],np.round(v["old_minus_new"],4),
                  np.round(v["pair_minus_route"],4),np.round(v["all_pair_leave_one_group_out"],4))


if __name__ == "__main__":
    main()
