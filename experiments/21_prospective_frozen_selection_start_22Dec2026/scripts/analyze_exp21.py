#!/usr/bin/env python3
"""Analyze prospective Experiment 21 with joint VeriBench selection-uncertainty + Exp 21 task bootstrap."""
from __future__ import annotations

import csv
import json
import statistics
from pathlib import Path
import numpy as np

EXP_DIR = Path(__file__).resolve().parents[1]
REPO_ROOT = EXP_DIR.parents[1]
SUM20A = REPO_ROOT / "experiments/20_reviewer2_cpu_stress_tests_start_20Dec2026/results/summary_20a.json"
SEED = 20261222
B = 2000


def load_median_scores(csv_path: Path) -> dict[tuple[str, str], float]:
    by_tk: dict[tuple[str, str], list[int]] = {}
    with csv_path.open() as f:
        for r in csv.DictReader(f):
            by_tk.setdefault((r["task"], r["kind"]), []).append(int(r["score_0_5"]))
    return {k: float(statistics.median(v)) for k, v in by_tk.items()}


def loss_vec(sc: dict[tuple[str, str], float], tasks: list[str], defect: str) -> tuple[np.ndarray, float, float]:
    losses, invs, ties = [], [], []
    for t in tasks:
        g, d = sc[(t, "gold")], sc[(t, defect)]
        if d > g:
            losses.append(1.0); invs.append(1.0); ties.append(0.0)
        elif d == g:
            losses.append(0.5); invs.append(0.0); ties.append(1.0)
        else:
            losses.append(0.0); invs.append(0.0); ties.append(0.0)
    return np.array(losses), float(np.mean(invs)), float(np.mean(ties))


def ci95(arr: np.ndarray) -> list[float]:
    return [float(np.percentile(arr, 2.5)), float(np.percentile(arr, 97.5))]


def main() -> None:
    s20a = json.loads(SUM20A.read_text())
    p_rps_astra = float(s20a["models"]["gpt-6-astra"]["p_human_rps_picks_h1"])
    p_rps_opus = float(s20a["models"]["claude-opus-5-5"]["p_human_rps_picks_h1"])
    tasks = [f"T{i:02d}" for i in range(1, 21)]
    cfgs = {
        k: load_median_scores(EXP_DIR / "results" / f"scores_{k}.csv")
        for k in ("astra_h1", "astra_entail", "opus_h1", "opus_entail")
    }

    per_cfg = {}
    vecs = {}
    for k, sc in cfgs.items():
        lw, iw, tw = loss_vec(sc, tasks, "weak")
        lo, io, to = loss_vec(sc, tasks, "overc")
        lc = 0.5 * (lw + lo)
        vecs[k] = {"weak": lw, "overc": lo, "combined": lc}
        per_cfg[k] = {
            "weak_loss": float(lw.mean()), "weak_strict_inv": iw, "weak_tie": tw,
            "overc_loss": float(lo.mean()), "overc_strict_inv": io, "overc_tie": to,
            "combined_loss": float(lc.mean()),
        }

    rng = np.random.default_rng(SEED)
    def joint_boot(p_h1_picks: list[tuple[str, str, float]], prop_picks: list[str], metric: str) -> dict:
        # p_h1_picks: list of (h1_cfg, ent_cfg, p_h1) with equal weight across entries
        diffs, rps_vals, prop_vals = [], [], []
        for _ in range(B):
            idx = rng.integers(0, len(tasks), size=len(tasks))
            # Draw HUMAN_RPS pick under frozen VeriBench selection uncertainty
            h1_c, ent_c, p_h1 = p_h1_picks[rng.integers(0, len(p_h1_picks))]
            pick_rps = h1_c if rng.random() < p_h1 else ent_c
            # Draw PROP_AUDIT pick (uniform among frozen Gate_all-passing ENTAIL_MED3 configs)
            pick_prop = prop_picks[rng.integers(0, len(prop_picks))]
            lr = float(vecs[pick_rps][metric][idx].mean())
            lp = float(vecs[pick_prop][metric][idx].mean())
            rps_vals.append(lr); prop_vals.append(lp); diffs.append(lr - lp)
        da = np.array(diffs)
        return {
            "rps_mean": float(np.mean(rps_vals)),
            "prop_mean": float(np.mean(prop_vals)),
            "diff_rps_minus_prop": float(da.mean()),
            "ci95": ci95(da),
            "p_prop_beats_rps": float(np.mean(da > 0)),
        }

    contrasts = {}
    for metric in ("weak", "overc", "combined"):
        contrasts[metric] = {
            "pooled_4cfg": joint_boot(
                [("astra_h1", "astra_entail", p_rps_astra), ("opus_h1", "opus_entail", p_rps_opus)],
                ["astra_entail", "opus_entail"],
                metric,
            ),
            "within_gpt_6_astra": joint_boot([("astra_h1", "astra_entail", p_rps_astra)], ["astra_entail"], metric),
            "within_claude_opus_5_5": joint_boot([("opus_h1", "opus_entail", p_rps_opus)], ["opus_entail"], metric),
        }

    verdicts = {}
    for hyp, metric in (("H21-prospective-weak", "weak"), ("H21-prospective-overc", "overc"), ("H21-prospective-combined", "combined")):
        lo = contrasts[metric]["pooled_4cfg"]["ci95"][0]
        verdicts[hyp] = "SUPPORTED" if lo > 0.05 else ("MIXED" if lo > 0 else "NOT SUPPORTED")

    out = {
        "date": "2026-12-22",
        "seed": SEED,
        "B": B,
        "n_tasks": len(tasks),
        "frozen_selection_priors": {"p_rps_picks_h1_astra": p_rps_astra, "p_rps_picks_h1_opus": p_rps_opus},
        "per_config": per_cfg,
        "contrasts": contrasts,
        "verdicts": verdicts,
    }
    (EXP_DIR / "results/summary.json").write_text(json.dumps(out, indent=2) + "\n")
    print(json.dumps({"verdicts": verdicts, "per_config": per_cfg, "pooled": {m: contrasts[m]["pooled_4cfg"] for m in ("weak", "overc", "combined")}}, indent=2))


if __name__ == "__main__":
    main()
