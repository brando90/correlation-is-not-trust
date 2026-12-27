#!/usr/bin/env python3
"""Independent second-implementation crosscheck for Exp 53 (verifies CONST/LENGTH/model RPS & switch excess)."""
import csv
import json
from collections import defaultdict
from pathlib import Path

import numpy as np
from scipy.optimize import minimize

ROOT = Path(__file__).resolve().parents[1]
RES = ROOT / "results"
K = 5


def fit_lbfgs(X, y, l2=1e-2):
    mu = X.mean(axis=0)
    sd = np.where(X.std(axis=0) > 1e-8, X.std(axis=0), 1.0)
    Xs = (X - mu) / sd
    d = X.shape[1]

    def loss(p):
        b = p[:d]
        t = np.cumsum(np.concatenate([[p[d]], np.exp(np.clip(p[d + 1:], -10, 10))]))
        z = np.clip(t[None, :] - (Xs @ b)[:, None], -40, 40)
        cdfs = 1.0 / (1.0 + np.exp(-z))
        probs = np.diff(np.column_stack([np.zeros(len(y)), cdfs, np.ones(len(y))]), axis=1)
        probs = np.clip(probs, 1e-12, 1.0)
        return -float(np.mean(np.log(probs[np.arange(len(y)), y]))) + 0.5 * l2 * float(np.sum(b ** 2))

    res = minimize(loss, np.zeros(d + K - 1), method="L-BFGS-B")
    b = res.x[:d]
    t = np.cumsum(np.concatenate([[res.x[d]], np.exp(np.clip(res.x[d + 1:], -10, 10))]))
    return b, t, mu, sd


def pred_rps(b, t, mu, sd, X, y):
    Xs = (X - mu) / sd
    z = np.clip(t[None, :] - (Xs @ b)[:, None], -40, 40)
    cdfs = 1.0 / (1.0 + np.exp(-z))
    ind = (y[:, None] <= np.arange(K - 1)[None, :]).astype(float)
    return float(np.mean((cdfs - ind) ** 2))


def main():
    s = json.loads((RES / "summary_exp53.json").read_text())
    labels = {}
    dev_pids, test_pids = [], []
    with (RES / "labels.csv").open(newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            labels[r["prompt_id"]] = r
            (dev_pids if r["fold"] == "dev" else test_pids).append(r["prompt_id"])

    y_dev = np.array([int(labels[p][f"h{side}"]) for p in dev_pids for side in (1, 2)])
    y_test = np.array([int(labels[p][f"h{side}"]) for p in test_pids for side in (1, 2)])
    emp = np.bincount(y_dev, minlength=K).astype(float) + 1e-6
    emp /= emp.sum()
    c_cdf = np.cumsum(emp)[:-1]
    rps_const = float(np.mean((c_cdf[None, :] - (y_test[:, None] <= np.arange(K - 1)[None, :])) ** 2))
    max_diff = abs(rps_const - s["baselines"]["CONST_train"]["RPS"])

    Xl_d = np.array([[float(labels[p][f"chars_{side}"])] for p in dev_pids for side in (1, 2)])
    Xl_t = np.array([[float(labels[p][f"chars_{side}"])] for p in test_pids for side in (1, 2)])
    rps_len = pred_rps(*fit_lbfgs(Xl_d, y_dev), Xl_t, y_test)
    max_diff = max(max_diff, abs(rps_len - s["baselines"]["LENGTH_train"]["RPS"]))

    checks = {"CONST_RPS_diff": abs(rps_const - s["baselines"]["CONST_train"]["RPS"]),
              "LENGTH_RPS_diff": abs(rps_len - s["baselines"]["LENGTH_train"]["RPS"])}

    for lbl, info in s["models"].items():
        tag = info["tag"]
        rm = {(r["prompt_id"], int(r["side"])): r for r in csv.DictReader((RES / f"ratings_{tag}.csv").open(encoding="utf-8"))}
        def mod(r):
            if int(r["gen_valid"]) == 1:
                return float(r["gen_digit"])
            vals = [float(r[f"lp_{k}"]) if r[f"lp_{k}"] not in ("", "None", None) else -1e9 for k in range(K)]
            return float(int(np.argmax(vals)))
        Xd = np.array([[mod(rm[(p, side)])] for p in dev_pids for side in (1, 2)])
        Xt = np.array([[mod(rm[(p, side)])] for p in test_pids for side in (1, 2)])
        rps_m = pred_rps(*fit_lbfgs(Xd, y_dev), Xt, y_test)
        rps_diff = abs(rps_m - info["modal_rating"]["RPS"])
        max_diff = max(max_diff, rps_diff)

        ch = defaultdict(dict)
        for r in csv.DictReader((RES / f"choices_{tag}.csv").open(encoding="utf-8")):
            ch[r["prompt_id"]][(int(r["resp_order"]), int(r["label_swap"]), int(r["instr_swap"]), int(r["is_repeat"]))] = r
        lo_vals = []
        for pid in test_pids:
            d = ch[pid]
            r0, r1 = d[(0, 0, 0, 0)], d[(0, 0, 0, 1)]
            rep_hi = (1.0 if int(r0["winner_side"]) != int(r1["winner_side"]) else 0.0) if (int(r0["valid"]) and int(r1["valid"])) else 1.0
            ex = [(1.0 if int(d[(ro, 0, isw, 0)]["winner_side"]) != int(d[(ro, 1, isw, 0)]["winner_side"]) else 0.0)
                  if (int(d[(ro, 0, isw, 0)]["valid"]) and int(d[(ro, 1, isw, 0)]["valid"])) else 0.0
                  for ro in (0, 1) for isw in (0, 1)]
            lo_vals.append(sum(ex) / 4.0 - rep_hi)
        sw_diff = abs(float(np.mean(lo_vals)) - info["generated_switches"]["excess_label_minus_repeat_lo"])
        max_diff = max(max_diff, sw_diff)
        checks[lbl] = {"rps_diff": rps_diff, "sw_diff": sw_diff}

    out = {"max_diff": max_diff, "passed_1e-5": max_diff < 1e-5, "checks": checks}
    (RES / "verification_exp53.json").write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(out, indent=2))
    assert out["passed_1e-5"], f"Crosscheck diff {max_diff} >= 1e-5"


if __name__ == "__main__":
    main()
