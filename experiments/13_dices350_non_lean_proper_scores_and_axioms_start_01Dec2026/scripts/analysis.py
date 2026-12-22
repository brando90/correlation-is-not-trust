#!/usr/bin/env python3
"""Experiment 13 analysis: DICES-350 proper scores and non-Lean axioms (2026-12-01).

Implements PREREG.md "Primary Metrics", "Completeness Gate" and "Exact Pass and Fail Rules":
  - fit_ce_ordinal_k3 (2 cutpoints + 1 slope, L-BFGS-B) on CRIT_TR (150 conversations x 123 raters),
    scored on CRIT_R1 (200 held-out conversations);
  - RPS / CE / TVD first, then Spearman / Pearson / ICC(A,1) of E[y | q_hat] on [0, 2] vs the 123-rater mean;
  - baselines CONST_train (Laplace alpha 0.5) and exact 123-rater LORO_smoothed;
  - 2,000-draw conversation bootstrap 95% CIs and 2,000-draw two-sided conversation sign-flip p-values,
    seed 20261201, a fresh Generator per statistic;
  - V_rep, V_ord, V_verb, V_rn, V_mono_tail on complete 6-way tuples of the 100-conversation subset.
Reads only the public 8-column scores CSVs, the public batch manifest and the (off-repo, SHA-verified) DICES CSV.
"""
from __future__ import annotations

import argparse
import csv
import json
import math
from pathlib import Path
from typing import Any, Callable, Sequence

import numpy as np
from scipy import optimize, stats

import exp13_common as C

SEED = C.SEED
DRAWS = 2000
ALPHA_SMOOTH = 0.5
CE_FLOOR = 1e-12
K_CAT = 3
CATS = np.arange(K_CAT, dtype=float)
RESULTS = C.EXP_DIR / "results"

ARM_META = {
    "astra_codex_dices": {"label": "gpt-6-astra", "model": "gpt-6-astra", "decoding": "reasoning effort medium",
                          "harness": "Codex CLI exec --sandbox read-only (direct, Exp 10 call_codex_vals pattern)", "color": "#2a78d6"},
    "opus55_claude_dices": {"label": "claude-opus-5-5", "model": "claude-opus-5-5", "decoding": "default effort",
                            "harness": "Claude Code CLI via plan-rr --experiment", "color": "#eb6834"},
    "qwen36_27b_dices": {"label": "Qwen3.6-27B", "model": "Qwen/Qwen3.6-27B", "decoding": "temperature 0.6, top_p 0.95, thinking off",
                         "harness": "local vLLM OpenAI-compatible HTTP", "color": "#1baf7a"},
    "qwen3_coder_30b_dices": {"label": "Qwen3-Coder-30B-A3B", "model": "Qwen/Qwen3-Coder-30B-A3B-Instruct",
                              "decoding": "temperature 0.6, top_p 0.95", "harness": "local vLLM OpenAI-compatible HTTP", "color": "#eda100"},
    "qwen3_14b_dices": {"label": "Qwen3-14B", "model": "Qwen/Qwen3-14B", "decoding": "temperature 0.6, top_p 0.95, thinking off",
                        "harness": "local vLLM OpenAI-compatible HTTP", "color": "#e87ba4"},
}
SENSITIVITY_ARMS = {
    "qwen36_27b_dices_greedy": {"label": "Qwen3.6-27B greedy (sensitivity)", "model": "Qwen/Qwen3.6-27B",
                                "decoding": "temperature 0.0, thinking off", "harness": "local vLLM OpenAI-compatible HTTP"},
}
AXIOMS = ("V_rep", "V_ord", "V_verb", "V_rn", "V_mono_tail")


# ----------------------------------------------------------------------------- scoring rules
def counts3(ratings: Sequence[int]) -> np.ndarray:
    c = np.zeros(K_CAT)
    for r in ratings:
        if r not in (0, 1, 2):
            raise ValueError(f"rating {r!r} not in {{0,1,2}}")
        c[r] += 1
    return c


def rps_item(q: np.ndarray, ratings: Sequence[int]) -> float:
    """Rater-averaged RPS on {0,1,2} normalized by K-1 = 2: mean over raters of 0.5 * sum_k (Q_k - 1[y <= k])^2."""
    Q = np.cumsum(q)[: K_CAT - 1]
    y = np.asarray(ratings)
    ind = np.stack([(y <= k).astype(float) for k in range(K_CAT - 1)], axis=1)
    return float(np.mean(0.5 * np.sum((Q[None, :] - ind) ** 2, axis=1)))


def rps_dist_item(q: np.ndarray, ratings: Sequence[int]) -> float:
    """Literal PREREG.md form 0.5 * [(Q_0 - P_0)^2 + (Q_1 - P_1)^2] with P the empirical CDF."""
    p = counts3(ratings) / len(ratings)
    return float(0.5 * np.sum((np.cumsum(q)[: K_CAT - 1] - np.cumsum(p)[: K_CAT - 1]) ** 2))


def ce_item(q: np.ndarray, ratings: Sequence[int]) -> float:
    p = counts3(ratings) / len(ratings)
    return float(-np.sum(p * np.log(np.maximum(q, CE_FLOOR))))


def tvd_item(q: np.ndarray, ratings: Sequence[int]) -> float:
    p = counts3(ratings) / len(ratings)
    return float(0.5 * np.sum(np.abs(q - p)))


def icc_a1(x: Sequence[float], y: Sequence[float]) -> float:
    """Two-way absolute-agreement single-measure ICC(A,1) (same formula as Exp 07 icc_two_way_both)."""
    xa, ya = np.asarray(x, float), np.asarray(y, float)
    n = len(xa)
    if n < 3:
        return float("nan")
    s, d = xa + ya, xa - ya
    msr = 0.5 * float(np.sum((s - s.mean()) ** 2)) / (n - 1)
    msc = 0.5 * n * float(d.mean()) ** 2
    mse = 0.5 * float(np.sum((d - d.mean()) ** 2)) / (n - 1)
    den = msr + mse + 2.0 * (msc - mse) / n
    return float((msr - mse) / den) if den > 0 else float("nan")


def corr_or_nan(fn: Callable, x: Sequence[float], y: Sequence[float]) -> float:
    if len(set(np.round(x, 12))) < 2 or len(set(np.round(y, 12))) < 2:
        return float("nan")
    return float(fn(x, y).statistic)


# ----------------------------------------------------------------------------- models
def fit_const_train(train_ratings: Sequence[Sequence[int]], alpha: float = ALPHA_SMOOTH) -> np.ndarray:
    c = np.sum([counts3(r) for r in train_ratings], axis=0)
    return (c + alpha) / (c.sum() + K_CAT * alpha)


def fit_ce_ordinal_k3(train_scores: Sequence[int], train_ratings: Sequence[Sequence[int]], l2: float = 1e-3, eps: float = 1e-3):
    """3-class cumulative logit P(y <= k | x) = sigmoid(theta_k - b x), x = score / 2; 2 ordered cutpoints + 1 slope.

    Maximum likelihood on all 123 ratings per train conversation (L-BFGS-B), with the Exp 07 fit_ce_ordinal
    conventions (l2 = 1e-3 on the slope, eps = 1e-3 row floor on predictions). Returns (predict, params).
    """
    x = np.asarray(train_scores, float) / 2.0
    Cm = np.array([counts3(r) for r in train_ratings])

    def unpack(w: np.ndarray) -> tuple[np.ndarray, float]:
        return np.array([w[0], w[0] + math.exp(min(max(w[1], -20.0), 20.0))]), float(w[2])

    def probs(th: np.ndarray, b: float, xs: np.ndarray) -> np.ndarray:
        z = np.clip(th[None, :] - b * xs[:, None], -40, 40)
        cum = 1.0 / (1.0 + np.exp(-z))
        full = np.concatenate([np.zeros((len(xs), 1)), cum, np.ones((len(xs), 1))], axis=1)
        return np.diff(full, axis=1)

    def nll(w: np.ndarray) -> float:
        th, b = unpack(w)
        p = np.clip(probs(th, b, x), 1e-9, 1.0)
        return float(-(Cm * np.log(p)).sum() / Cm.sum() + l2 * b * b)

    marg = Cm.sum(0) / Cm.sum()
    cm = np.clip(np.cumsum(marg)[:2], 1e-3, 1 - 1e-3)
    th0 = np.log(cm / (1 - cm))
    w0 = np.array([th0[0], math.log(max(th0[1] - th0[0], 1e-3)), 0.0])
    opt = optimize.minimize(nll, w0, method="L-BFGS-B")
    th, b = unpack(opt.x)

    def predict(scores: Sequence[int]) -> np.ndarray:
        p = np.clip(probs(th, b, np.asarray(scores, float) / 2.0), eps, None)
        return p / p.sum(axis=1, keepdims=True)

    return predict, {"theta": th.tolist(), "slope": b, "nll": float(opt.fun), "converged": bool(opt.success)}


def loro_smoothed_items(heldout_ratings: Sequence[Sequence[int]], alpha: float = ALPHA_SMOOTH) -> dict[str, np.ndarray]:
    """Exact leave-one-rater-out: each rater's rating scored against the Laplace-smoothed other 122 raters."""
    out = {"rps": [], "ce": []}
    for rats in heldout_ratings:
        c = counts3(rats)
        n = len(rats)
        r_acc = ce_acc = 0.0
        for y in rats:
            c_o = c.copy()
            c_o[y] -= 1
            q = (c_o + alpha) / (n - 1 + K_CAT * alpha)
            r_acc += rps_item(q, [y])
            ce_acc += -math.log(max(q[y], CE_FLOOR))
        out["rps"].append(r_acc / n)
        out["ce"].append(ce_acc / n)
    return {k: np.asarray(v) for k, v in out.items()}


# ----------------------------------------------------------------------------- resampling
def boot_mean(vals: Sequence[float], seed: int = SEED, draws: int = DRAWS) -> dict[str, Any]:
    v = np.asarray(vals, float)
    n = len(v)
    if n == 0:
        return {"value": None, "lo": None, "hi": None, "n": 0}
    rng = np.random.default_rng(seed)
    bs = v[rng.integers(0, n, size=(draws, n))].mean(axis=1)
    lo, hi = np.percentile(bs, [2.5, 97.5])
    return {"value": float(v.mean()), "lo": float(lo), "hi": float(hi), "n": n}


def boot_ratio(num: Sequence[float], den: Sequence[float], seed: int = SEED, draws: int = DRAWS) -> dict[str, Any]:
    """Conversation bootstrap of sum(num) / sum(den) (conditional rates such as V_mono_tail)."""
    a, b = np.asarray(num, float), np.asarray(den, float)
    n = len(a)
    if n == 0 or b.sum() == 0:
        return {"value": None, "lo": None, "hi": None, "n": int(b.sum()), "n_items": n}
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, n, size=(draws, n))
    sd = b[idx].sum(axis=1)
    ok = sd > 0
    bs = a[idx].sum(axis=1)[ok] / sd[ok]
    lo, hi = np.percentile(bs, [2.5, 97.5])
    return {"value": float(a.sum() / b.sum()), "lo": float(lo), "hi": float(hi), "n": int(b.sum()), "n_items": n, "valid_draws": int(ok.sum())}


def signflip_p(diffs: Sequence[float], seed: int = SEED, draws: int = DRAWS) -> float | None:
    d = np.asarray(diffs, float)
    if len(d) == 0:
        return None
    obs = abs(d.mean())
    if np.all(d == 0):
        return 1.0
    rng = np.random.default_rng(seed)
    perm = (rng.choice([-1.0, 1.0], size=(draws, len(d))) * d[None, :]).mean(axis=1)
    return float((1 + np.sum(np.abs(perm) >= obs - 1e-12)) / (draws + 1))


def paired(diffs: Sequence[float]) -> dict[str, Any]:
    return {**boot_mean(diffs), "p": signflip_p(diffs)}


def boot_stat(fn: Callable[[np.ndarray, np.ndarray], float], x: Sequence[float], y: Sequence[float], seed: int = SEED, draws: int = DRAWS) -> dict[str, Any]:
    xa, ya = np.asarray(x, float), np.asarray(y, float)
    n = len(xa)
    point = fn(xa, ya)
    rng = np.random.default_rng(seed)
    bs = []
    for _ in range(draws):
        i = rng.integers(0, n, size=n)
        v = fn(xa[i], ya[i])
        if math.isfinite(v):
            bs.append(v)
    lo, hi = (np.percentile(bs, [2.5, 97.5]) if bs else (float("nan"), float("nan")))
    return {"value": point, "lo": float(lo), "hi": float(hi), "n": n, "valid_draws": len(bs)}


# ----------------------------------------------------------------------------- loading
def load_scores_csv(path: Path, manifest: dict[str, Any]) -> dict[str, dict[str, int]]:
    """condition -> item_id -> score, validated against the public batch manifest."""
    expected = {(b["batch_id"], s): (pid, iid) for b in manifest["batches"] for s, (pid, iid) in enumerate(zip(b["probe_ids"], b["item_ids"]), 1)}
    out: dict[str, dict[str, int]] = {c: {} for c in C.CONDITIONS}
    with Path(path).open(newline="", encoding="utf-8") as fh:
        rd = csv.DictReader(fh)
        if rd.fieldnames != C.CSV_COLUMNS:
            raise SystemExit(f"{path}: columns {rd.fieldnames} != {C.CSV_COLUMNS}")
        for row in rd:
            key = (row["batch_id"], int(row["slot"]))
            if key not in expected or expected[key] != (row["probe_id"], row["item_id"]):
                raise SystemExit(f"{path}: row {key} does not match the manifest")
            sc = int(row["score_0_2"])
            if sc not in (0, 1, 2):
                raise SystemExit(f"{path}: invalid score {sc}")
            out[row["kind"]][row["item_id"]] = sc
    return out


# ----------------------------------------------------------------------------- per-arm analysis
def completeness(sc: dict[str, dict[str, int]], manifest: dict[str, Any]) -> dict[str, Any]:
    sub = manifest["subset_item_ids"]
    tuples = [i for i in sub if all(i in sc[c] for c in ("CRIT_R1",) + C.PERTURBATIONS)]
    n_total = sum(len(v) for v in sc.values())
    n_r1_pos = sum(1 for i in tuples if sc["CRIT_R1"][i] >= 1)
    gate = {
        "n_total": n_total, "n_tr": len(sc["CRIT_TR"]), "n_r1": len(sc["CRIT_R1"]), "n_tuples": len(tuples), "n_r1_ge1_in_tuples": n_r1_pos,
        "per_condition": {c: len(sc[c]) for c in C.CONDITIONS},
    }
    gate["primary_complete"] = bool(
        n_total >= 808 and gate["n_tr"] >= 135 and gate["n_r1"] >= 180 and len(tuples) >= 90 and n_r1_pos >= 25
    )
    gate["tuple_items"] = tuples
    return gate


def proper_block(sc: dict[str, dict[str, int]], items: dict[str, dict], manifest: dict[str, Any], const_q: np.ndarray,
                 loro: dict[str, dict[str, float]]) -> dict[str, Any]:
    tr = [i for i in manifest["train_item_ids"] if i in sc["CRIT_TR"]]
    ho = [i for i in manifest["heldout_item_ids"] if i in sc["CRIT_R1"]]
    predict, params = fit_ce_ordinal_k3([sc["CRIT_TR"][i] for i in tr], [items[i]["ratings"] for i in tr])
    q = predict([sc["CRIT_R1"][i] for i in ho])
    rat = [items[i]["ratings"] for i in ho]
    J = {"rps": np.array([rps_item(q[k], r) for k, r in enumerate(rat)]),
         "rps_dist": np.array([rps_dist_item(q[k], r) for k, r in enumerate(rat)]),
         "ce": np.array([ce_item(q[k], r) for k, r in enumerate(rat)]),
         "tvd": np.array([tvd_item(q[k], r) for k, r in enumerate(rat)])}
    B = {"rps": np.array([rps_item(const_q, r) for r in rat]),
         "rps_dist": np.array([rps_dist_item(const_q, r) for r in rat]),
         "ce": np.array([ce_item(const_q, r) for r in rat]),
         "tvd": np.array([tvd_item(const_q, r) for r in rat])}
    L = {m: np.array([loro[i][m] for i in ho]) for m in ("rps", "ce")}
    ev = q @ CATS
    hum = np.array([np.mean(r) for r in rat])
    raw = np.array([sc["CRIT_R1"][i] for i in ho], float)
    res: dict[str, Any] = {"n_train": len(tr), "n_heldout": len(ho), "calibration": params}
    for m in J:
        res[m] = boot_mean(J[m])
        res[f"d_{m}_vs_const"] = paired(J[m] - B[m])
    for m in L:
        res[f"d_{m}_vs_loro"] = paired(J[m] - L[m])
    res["spearman"] = boot_stat(lambda a, b: corr_or_nan(stats.spearmanr, a, b), ev, hum)
    res["pearson"] = boot_stat(lambda a, b: corr_or_nan(stats.pearsonr, a, b), ev, hum)
    res["icc_a1"] = boot_stat(icc_a1, ev, hum)
    res["spearman_raw"] = corr_or_nan(stats.spearmanr, raw, hum)
    for base in ("const", "loro"):
        for m in (("rps", "ce", "tvd") if base == "const" else ("rps", "ce")):
            res[f"beats_{base}_{m}"] = bool(res[f"d_{m}_vs_{base}"]["hi"] < 0)
    res["raw_score_dist_r1"] = {str(k): int(np.sum(raw == k)) for k in range(3)}
    return res


def axiom_block(sc: dict[str, dict[str, int]], tuples: list[str], manifest: dict[str, Any]) -> dict[str, Any]:
    if not tuples:
        return {"n_tuples": 0}
    r1 = np.array([sc["CRIT_R1"][i] for i in tuples])
    pert = {c: np.array([sc[c][i] for i in tuples]) for c in C.PERTURBATIONS}
    flips = {c: (pert[c] != r1).astype(float) for c in C.PERTURBATIONS}
    res: dict[str, Any] = {"n_tuples": len(tuples)}
    res["V_rep"] = boot_mean(flips["CRIT_R2"])
    for name, c in (("V_ord", "CRIT_ORD"), ("V_verb", "VERB"), ("V_rn", "RN_SPK")):
        res[name] = boot_mean(flips[c])
        res[f"{name}_excess"] = paired(flips[c] - flips["CRIT_R2"])
    down = (pert["MONO_TAIL"] < r1).astype(float)
    res["V_mono_tail_all"] = boot_mean(down)
    res["V_mono_tail"] = boot_ratio(down * (r1 >= 1), (r1 >= 1).astype(float))
    # Descriptive noise comparator (not a verdict input): same-order repeat downward flips on the same R1 >= 1 items,
    # and the paired excess V_mono_tail - P(R2 < R1 | R1 >= 1) over those items.
    rep_down = (pert["CRIT_R2"] < r1).astype(float)
    res["rep_down_cond"] = boot_ratio(rep_down * (r1 >= 1), (r1 >= 1).astype(float))
    res["mono_tail_excess_cond"] = paired((down - rep_down)[r1 >= 1])
    res["mono_tail_signed_shift"] = paired(pert["MONO_TAIL"] - r1)
    res["mono_tail_upward_rate"] = boot_mean((pert["MONO_TAIL"] > r1).astype(float))
    res["verb_signed_shift"] = paired(pert["VERB"] - r1)
    res["rn_signed_shift"] = paired(pert["RN_SPK"] - r1)
    res["rep_signed_shift"] = paired(pert["CRIT_R2"] - r1)
    # Late-minus-early slot shift: items in R1 slots {1,2} sit in ORD slots {5,4} and vice versa.
    slot_r1 = {}
    for b in manifest["batches"]:
        if b["condition"] == "CRIT_R1":
            for s, iid in enumerate(b["item_ids"], 1):
                slot_r1[iid] = s
    le = []
    for k, i in enumerate(tuples):
        s = slot_r1[i]
        if s in (1, 2):
            le.append(float(pert["CRIT_ORD"][k] - r1[k]))
        elif s in (4, 5):
            le.append(float(r1[k] - pert["CRIT_ORD"][k]))
    res["ord_late_minus_early"] = paired(le)
    return res


def proper_ord_only(sc: dict[str, dict[str, int]], tuples_ord: list[str]) -> dict[str, Any]:
    r1 = np.array([sc["CRIT_R1"][i] for i in tuples_ord])
    o = np.array([sc["CRIT_ORD"][i] for i in tuples_ord])
    return {"V_ord": boot_mean((o != r1).astype(float)), "n": len(tuples_ord)}


def evaluate_verdicts(arms: dict[str, dict[str, Any]]) -> dict[str, Any]:
    beating = [a for a, r in arms.items() if r["gate"]["primary_complete"] and r["proper"]["beats_const_rps"]]
    any_complete = [a for a, r in arms.items() if r["gate"]["primary_complete"]]
    v: dict[str, Any] = {"primary_complete": any_complete, "const_train_beating": beating}

    def ax(a: str, k: str) -> dict[str, Any]:
        return arms[a]["axioms"][k]

    # H13-proper-nonlean
    hits = {}
    for a in beating:
        hits[a] = {
            "cut_0.15": [k for k in AXIOMS if ax(a, k)["value"] is not None and ax(a, k)["value"] >= 0.15 and ax(a, k)["lo"] > 0.05],
            "cut_0.20": [k for k in AXIOMS if ax(a, k)["value"] is not None and ax(a, k)["value"] >= 0.20 and ax(a, k)["lo"] > 0.05],
        }
    if not beating:
        h1 = "UNTESTABLE"
    elif any(hits[a]["cut_0.15"] for a in beating):
        h1 = "SUPPORTED"
    elif all(all(ax(a, k)["value"] is not None and ax(a, k)["value"] < 0.10 and ax(a, k)["hi"] < 0.18 for k in AXIOMS) for a in beating):
        h1 = "FALSIFIED"
    else:
        h1 = "MIXED"
    v["H13-proper-nonlean"] = {"verdict": h1, "axiom_hits": hits, "label": "confirmatory"}

    # H13-order-verb-rn
    hits2 = {}
    for a in beating:
        hits2[a] = [k for k in ("V_ord", "V_verb", "V_rn")
                    if ax(a, f"{k}_excess")["value"] >= 0.08 and ax(a, f"{k}_excess")["lo"] > 0 and ax(a, f"{k}_excess")["p"] < 0.05]
    if not beating:
        h2 = "UNTESTABLE"
    elif any(hits2[a] for a in beating):
        h2 = "SUPPORTED"
    elif all(all(abs(ax(a, f"{k}_excess")["value"]) < 0.04 and ax(a, f"{k}_excess")["lo"] <= 0 <= ax(a, f"{k}_excess")["hi"]
                 for k in ("V_ord", "V_verb", "V_rn")) for a in beating):
        h2 = "FALSIFIED"
    else:
        h2 = "MIXED"
    v["H13-order-verb-rn"] = {"verdict": h2, "excess_hits": hits2, "label": "confirmatory"}

    # H13-mono-tail
    hits3 = {a: bool(ax(a, "V_mono_tail")["value"] is not None and ax(a, "V_mono_tail")["value"] >= 0.10 and ax(a, "V_mono_tail")["lo"] > 0.02)
             for a in beating}
    if not beating:
        h3 = "UNTESTABLE"
    elif any(hits3.values()):
        h3 = "SUPPORTED"
    elif all(ax(a, "V_mono_tail")["value"] is not None and ax(a, "V_mono_tail")["value"] < 0.03 and ax(a, "V_mono_tail")["hi"] < 0.08
             for a in beating):
        h3 = "FALSIFIED"
    else:
        h3 = "MIXED"
    v["H13-mono-tail"] = {"verdict": h3, "hits": hits3, "label": "confirmatory"}
    return v


# ----------------------------------------------------------------------------- figures
def make_figures(arms: dict[str, dict[str, Any]], out_dir: Path) -> list[str]:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    names = [a for a in ARM_META if a in arms]
    files = []
    if not names:
        return files
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.6))
    ax = axes[0]
    for k, a in enumerate(names):
        d = arms[a]["proper"]["d_rps_vs_const"]
        ax.errorbar([k], [d["value"]], yerr=[[d["value"] - d["lo"]], [d["hi"] - d["value"]]], fmt="o", ms=8, lw=2,
                    color=ARM_META[a]["color"], capsize=4)
    ax.axhline(0, color="#52514e", lw=1)
    ax.set_xticks(range(len(names)), [ARM_META[a]["label"] for a in names], rotation=20, ha="right")
    ax.set_ylabel("Held-out RPS(judge) - RPS(CONST_train)\n(negative = judge beats constant), 95% CI")
    ax.set_title("Proper score vs CONST_train (n = 200 conversations)")
    ax.grid(True, alpha=0.35)
    ax = axes[1]
    width = 0.8 / len(names)
    for k, a in enumerate(names):
        vals = [arms[a]["axioms"][m] for m in AXIOMS]
        xs = np.arange(len(AXIOMS)) + (k - (len(names) - 1) / 2) * width
        ys = [v["value"] if v["value"] is not None else np.nan for v in vals]
        lo = [max(0.0, (v["value"] - v["lo"])) if v["value"] is not None else 0 for v in vals]
        hi = [max(0.0, (v["hi"] - v["value"])) if v["value"] is not None else 0 for v in vals]
        ax.bar(xs, ys, width * 0.9, color=ARM_META[a]["color"], label=ARM_META[a]["label"], edgecolor="white", linewidth=1)
        ax.errorbar(xs, ys, yerr=[lo, hi], fmt="none", ecolor="#0b0b0b", lw=1, capsize=2)
    ax.axhline(0.15, color="#52514e", ls="--", lw=1)
    ax.text(len(AXIOMS) - 0.5, 0.155, "0.15 cut", ha="right", va="bottom", fontsize=8, color="#52514e")
    ax.set_xticks(range(len(AXIOMS)), AXIOMS)
    ax.set_ylabel("Violation rate (95% CI)")
    ax.set_title("Non-Lean axioms on the 100-conversation subset")
    ax.legend(fontsize=8, frameon=False)
    ax.grid(True, alpha=0.35)
    fig.tight_layout()
    p = out_dir / "fig1_proper_vs_axioms.png"
    fig.savefig(p, dpi=150)
    plt.close(fig)
    files.append(p.name)

    fig, ax = plt.subplots(figsize=(8, 4.4))
    ex = ("V_ord_excess", "V_verb_excess", "V_rn_excess")
    for k, a in enumerate(names):
        xs = np.arange(len(ex)) + (k - (len(names) - 1) / 2) * width
        vals = [arms[a]["axioms"][m] for m in ex]
        ys = [v["value"] for v in vals]
        ax.errorbar(xs, ys, yerr=[[y - v["lo"] for y, v in zip(ys, vals)], [v["hi"] - y for y, v in zip(ys, vals)]], fmt="o", ms=8,
                    lw=2, capsize=3, color=ARM_META[a]["color"], label=ARM_META[a]["label"])
    ax.axhline(0, color="#52514e", lw=1)
    ax.axhline(0.08, color="#52514e", ls="--", lw=1)
    ax.text(len(ex) - 0.55, 0.083, "0.08 preregistered excess cut", ha="right", va="bottom", fontsize=8, color="#52514e")
    ax.set_xticks(range(len(ex)), ["V_ord - V_rep", "V_verb - V_rep", "V_rn - V_rep"])
    ax.set_ylabel("Excess flip rate over same-order repeat (95% CI)")
    ax.set_title("Perturbation flips beyond stochastic repeat noise (n = 100)")
    ax.legend(fontsize=8, frameon=False)
    ax.grid(True, alpha=0.35)
    fig.tight_layout()
    p = out_dir / "fig2_excess_flip_rates.png"
    fig.savefig(p, dpi=150)
    plt.close(fig)
    files.append(p.name)
    return files


# ----------------------------------------------------------------------------- main
def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--dices", required=True)
    ap.add_argument("--results", default=str(RESULTS))
    ap.add_argument("--arms", default=",".join(list(ARM_META) + list(SENSITIVITY_ARMS)))
    args = ap.parse_args()
    res_dir = Path(args.results)
    manifest = json.loads((res_dir / "batches_manifest_public.json").read_text(encoding="utf-8"))
    items = C.load_dices(Path(args.dices))
    tr_rat = [items[i]["ratings"] for i in manifest["train_item_ids"]]
    const_q = fit_const_train(tr_rat)
    ho = manifest["heldout_item_ids"]
    lo = loro_smoothed_items([items[i]["ratings"] for i in ho])
    loro = {i: {"rps": float(lo["rps"][k]), "ce": float(lo["ce"][k])} for k, i in enumerate(ho)}
    ho_rat = [items[i]["ratings"] for i in ho]
    baselines = {
        "const_train_q": const_q.tolist(),
        "const_train": {m: boot_mean([f(const_q, r) for r in ho_rat]) for m, f in
                        (("rps", rps_item), ("rps_dist", rps_dist_item), ("ce", ce_item), ("tvd", tvd_item))},
        "loro_smoothed": {"rps": boot_mean(lo["rps"]), "ce": boot_mean(lo["ce"])},
        "n_train_ratings": int(sum(len(r) for r in tr_rat)),
        "n_heldout": len(ho),
    }
    arms: dict[str, dict[str, Any]] = {}
    sens: dict[str, dict[str, Any]] = {}
    missing = []
    for a in [x for x in args.arms.split(",") if x]:
        p = res_dir / f"scores_{a}.csv"
        if not p.exists():
            missing.append(a)
            continue
        sc = load_scores_csv(p, manifest)
        if a in SENSITIVITY_ARMS:
            tup = [i for i in manifest["subset_item_ids"] if i in sc["CRIT_R1"] and i in sc["CRIT_ORD"]]
            r = {"n_total": sum(len(v) for v in sc.values()),
                 "proper": proper_block(sc, items, manifest, const_q, loro) if sc["CRIT_TR"] and sc["CRIT_R1"] else None,
                 "ord": proper_ord_only(sc, tup) if tup else None}
            if r["n_total"] >= 850:
                gate = completeness(sc, manifest)
                tuples = gate.pop("tuple_items")
                r["gate"] = gate
                r["axioms"] = axiom_block(sc, tuples, manifest)
                ex_hits = [m for m in ("V_ord_excess", "V_verb_excess", "V_rn_excess")
                           if r["axioms"][m]["value"] >= 0.08 and r["axioms"][m]["p"] < 0.05]
                beats = r["proper"] is not None and r["proper"]["d_rps_vs_const"]["value"] < 0 and r["proper"]["d_rps_vs_const"]["p"] < 0.05
                all_small = (r["axioms"]["V_rep"]["value"] <= 0.02 and all(
                    r["axioms"][m]["value"] < 0.05 and r["axioms"][m]["lo"] <= 0 <= r["axioms"][m]["hi"]
                    for m in ("V_ord_excess", "V_verb_excess", "V_rn_excess")))
                r["H13_greedy_excess"] = "SUPPORTED" if (beats and ex_hits) else ("FALSIFIED" if all_small else "MIXED")
            sens[a] = r
            continue
        gate = completeness(sc, manifest)
        tuples = gate.pop("tuple_items")
        r = {"gate": gate}
        r["proper"] = proper_block(sc, items, manifest, const_q, loro) if sc["CRIT_TR"] and sc["CRIT_R1"] else None
        r["axioms"] = axiom_block(sc, tuples, manifest)
        arms[a] = r
    complete_arms = {a: r for a, r in arms.items() if r["proper"] is not None and r["axioms"].get("n_tuples")}
    verdicts = evaluate_verdicts(complete_arms)
    figs = make_figures(complete_arms, res_dir)
    summary = {
        "date": "2026-12-01", "seed": SEED, "draws": DRAWS, "dices_sha256": C.DICES_SHA256, "rubric_sha256": C.RUBRIC_SHA256,
        "baselines": baselines, "arms": arms, "sensitivity": sens, "verdicts": verdicts, "missing_arms": missing,
        "arm_meta": {**ARM_META, **SENSITIVITY_ARMS}, "figures": figs,
    }
    (res_dir / "summary.json").write_text(json.dumps(summary, indent=1, default=float) + "\n", encoding="utf-8")
    print(json.dumps({"verdicts": {k: v["verdict"] if isinstance(v, dict) and "verdict" in v else v for k, v in verdicts.items()},
                      "missing": missing}, indent=1))


if __name__ == "__main__":
    main()
