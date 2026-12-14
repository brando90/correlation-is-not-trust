#!/usr/bin/env python3
"""Post-hoc re-score of Experiment 07 Part C ('H2-new') on the Mon 12-14-2026 13:01 PST rating snapshot.

Zero model calls ($0.00), CPU only. Re-uses `analysis.analyze_part_c_human_regimes()` UNCHANGED (same estimators,
same task-cluster bootstrap, same seed 20261124, same verdict rule); only the new-set ratings file is swapped:

  old snapshot : 247 new-set ratings  (data_11-24-2026/human_ratings_new_11-24-2026.csv, what RESULTS.md used)
  new snapshot : 318 new-set ratings  (data_12-14-2026/human_ratings_new_11-24-2026.csv)

The old-set (195 ratings) file is identical in both snapshots (checked by byte comparison in the driver).
Part A / Part B are untouched (they do not read human ratings from this file).

Usage:
  python3 rescore_part_c_n318_12-14-2026.py --old-new-csv <247 csv> --new-new-csv <318 csv> --old-csv <old-set csv> --out <results dir>

Writes (never overwrites the frozen 11-26 outputs):
  part_c_human_regimes_N247_11-24-2026_recomputed.csv    (sanity: must equal results/part_c_human_regimes.csv)
  part_c_human_regimes_N318_12-14-2026.csv
  part_c_rescore_N318_12-14-2026.json
"""
from __future__ import annotations

import argparse
import csv
import json
import filecmp
from pathlib import Path

import analysis as A

METRICS = (
    "rating_weighted_p_eq_5", "rating_weighted_p_ge_4", "item_weighted_p_eq_5", "item_weighted_p_ge_4",
    "unanimous_range_0", "range_ge_1", "range_ge_2", "mean_range", "mean_sd", "pairwise_exact_agree",
    "irreducible_rps_floor", "non_ceiling_range_ge_1", "non_ceiling_range_ge_2", "non_ceiling_mean_range",
    "non_ceiling_pairwise_exact",
)


def write_csv(path: Path, part_c: dict) -> None:
    fields = ["dataset", "metric", "value", "ci_lo", "ci_hi", "n", "n_tasks"]
    with path.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields, lineterminator="\n")
        w.writeheader()
        for ds_name, ds in part_c["datasets"].items():
            names = list(METRICS) + ["loro_smoothed_" + m for m in ("rps", "ce", "tvd")]
            for m in names:
                b = ds[m]
                w.writerow({"dataset": ds_name, "metric": m, "value": b["value"], "ci_lo": b["ci_lo"],
                            "ci_hi": b["ci_hi"], "n": b["n"], "n_tasks": b["n_tasks"]})


def run(old_csv: Path, new_csv: Path) -> dict:
    A.OLD_RATINGS_CSV = old_csv
    A.NEW_RATINGS_CSV = new_csv
    return A.analyze_part_c_human_regimes()


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--old-csv", required=True, help="old-set ratings CSV (identical in both snapshots)")
    ap.add_argument("--old-new-csv", required=True, help="new-set ratings, 247-rating snapshot (11-24-2026)")
    ap.add_argument("--new-new-csv", required=True, help="new-set ratings, 318-rating snapshot (12-14-2026)")
    ap.add_argument("--old-csv-1214", default=None, help="old-set CSV from the 12-14 snapshot dir (identity check)")
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    old_csv = Path(args.old_csv)
    if args.old_csv_1214:
        assert filecmp.cmp(old_csv, args.old_csv_1214, shallow=False), "old-set file differs between snapshots"

    pc247 = run(old_csv, Path(args.old_new_csv))
    pc318 = run(old_csv, Path(args.new_new_csv))
    write_csv(out / "part_c_human_regimes_N247_11-24-2026_recomputed.csv", pc247)
    write_csv(out / "part_c_human_regimes_N318_12-14-2026.csv", pc318)

    def headline(pc: dict) -> dict:
        n = pc["datasets"]["new_vb"]
        return {
            "n_items": n["n_items"], "n_tasks": n["n_tasks"], "n_ratings": n["n_ratings_total"],
            "n_ratings_eq_5": n["rating_histogram_0_to_5"][5], "rating_histogram_0_to_5": n["rating_histogram_0_to_5"],
            "raw_p_eq_5": n["raw_p_eq_5"],
            "rating_weighted_p_eq_5": n["rating_weighted_p_eq_5"],
            "item_weighted_p_eq_5": n["item_weighted_p_eq_5"],
            "rating_weighted_p_ge_4": n["rating_weighted_p_ge_4"],
            "unanimous_range_0": n["unanimous_range_0"],
            "non_ceiling_n_items": n["non_ceiling_n_items"],
            "non_ceiling_range_ge_1": n["non_ceiling_range_ge_1"],
            "loro_smoothed_rps": n["loro_smoothed_rps"],
            "verdict_h2_new": pc["verdict_h2_new"],
        }

    res = {
        "note": "post-hoc re-score on a later rating snapshot, not preregistered; zero model calls",
        "snapshot_old": "247 new-set ratings (11-24-2026 file, used by RESULTS.md 11-26-2026)",
        "snapshot_new": "318 new-set ratings (Mon 12-14-2026 13:01 PST)",
        "h2_new_N247": headline(pc247),
        "h2_new_N318": headline(pc318),
        "old_vb_unchanged": pc247["datasets"]["old_vb"] == pc318["datasets"]["old_vb"],
        "full_N247": pc247,
        "full_N318": pc318,
    }
    (out / "part_c_rescore_N318_12-14-2026.json").write_text(json.dumps(res, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    for tag in ("N247", "N318"):
        h = res[f"h2_new_{tag}"]
        print(f"H2_NEW_{tag} verdict={h['verdict_h2_new']} n={h['n_ratings']} items={h['n_items']} tasks={h['n_tasks']} "
              f"P(r==5)_rating={A.fmt_ci(h['rating_weighted_p_eq_5'])} P(r==5)_item={A.fmt_ci(h['item_weighted_p_eq_5'])} "
              f"raw={h['n_ratings_eq_5']}/{h['n_ratings']}={h['raw_p_eq_5']:.3f} "
              f"nonceil={A.fmt_ci(h['non_ceiling_range_ge_1'])} n_nonceil={h['non_ceiling_n_items']}/{h['n_items']} "
              f"unanimous={A.fmt_ci(h['unanimous_range_0'])}")
    print("old_vb unchanged:", res["old_vb_unchanged"])


if __name__ == "__main__":
    main()
