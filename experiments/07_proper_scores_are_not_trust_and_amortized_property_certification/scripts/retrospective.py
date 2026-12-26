"""Reconstruct the Lean contingency table from the public 03 and 07 summaries.

No calibration refit, inference or access to item data. Intervals are the
archived marginal task intervals for each experiment, not simultaneous bounds.
"""
import argparse
import hashlib
import json
from pathlib import Path

PINS = {
    "03": "e1ddbfda6b3790537ea5f68ccd7622fbbad74fecbac7b378a5ea6d35d026f011",
    "07": "fc4cb659a4362849456e8687fafe5326f7e278d4ecd2a45c5948dcc9652ac2eb",
}
ROOT = Path(__file__).resolve().parents[2]


def require(ok, message):
    if not ok:
        raise ValueError(message)


def read(root, number, field):
    path, = root.glob(f"{number}_*/results/summary.json")
    raw = path.read_bytes()
    require(hashlib.sha256(raw).hexdigest() == PINS[number], "Unexpected summary " + number)
    rows = json.loads(raw)[field]
    llms = {r["config"]: r for r in rows if r["kind"] == "llm"}
    require(len(rows) == len({r["config"] for r in rows}) == 60 and len(llms) == 56,
            "Duplicate or missing configuration")
    return llms


def weakening_counts(summary):
    """Recover integer numerators. The 03 tolerance is one-sided on nonnegative differences."""
    n = summary["n_scored"]
    require(summary["computable"] and type(n) is int and n > 0, "Missing comparisons")
    def count(field):
        value = summary.get(field)
        require(type(value) in (int, float) and 0 <= value <= 1, "Missing or invalid " + field)
        scaled = value * n
        require(abs(scaled - round(scaled)) < 1e-9, "Fractional count")
        return round(scaled)
    ties, strict = count("tie_eq"), count("strict_gt")
    require(ties + strict == count("value"), "Incomplete weakening decomposition")
    return n, ties, strict


def failure(rate, lower, tolerance=0.0):
    return rate >= .20 - tolerance and lower > .05 + tolerance


def contingency(flags):
    return dict(selected=len(flags), weakening_only=flags.count((True, False)),
                both=flags.count((True, True)), repetition_only=flags.count((False, True)),
                neither=flags.count((False, False)))


def replay(root):
    old = read(root, "03", "units")
    new = read(root, "07", "records")
    require(old.keys() == new.keys() and all(r["eligible"] for r in new.values()), "Incompatible panels")
    high, qualified, point, joint, loro = set(), set(), set(), set(), set()
    counts, flags03, flags07, heldout = {}, {}, {}, {}
    for key, r in new.items():
        s = old[key]
        raw = r["props_raw"]
        require(s["rho_heldout"] == r["rho_heldout_exp3"], "Correlation mismatch")
        for name in ("V_weak", "V_rep"):
            require(s[name]["value"] == raw[name]["value"], "Property rate mismatch")
        counts[key] = weakening_counts(s["V_weak"])
        require(counts[key][0] == raw["V_weak"]["n_scored"] and
                s["V_rep"]["n_scored"] == r["rep_all"]["n_scored"], "Denominator mismatch")
        # Keep each experiment's own confidence bounds. 07 uses a numerical tolerance.
        flags03[key] = tuple(failure(s[k]["value"], s[k]["ci_lo"]) for k in ("V_weak","V_rep"))
        flags07[key] = tuple(failure(raw[k]["value"], raw[k]["ci_lo"], 1e-12) for k in ("V_weak","V_rep"))
        rep = r["rep_heldout"]
        heldout[key] = (flags07[key][0], failure(rep["v_rep"], rep["v_rep_ci_lo"], 1e-12))
        if s["rho_heldout_coverage"] >= .90 and s["rho_heldout"] >= .70:
            high.add(key)
        loss = r["proper"]["ce_cal_all5"]
        if loss["d_rps_vs_const"]["value"] < 0:
            point.add(key)
        if loss["d_rps_vs_const"]["ci_hi"] < 0:
            qualified.add(key)
            if all(loss["d_"+k+"_vs_const"]["ci_hi"] < 0 for k in ("ce","tvd")):
                joint.add(key)
            if all(loss[k]["value"] <= loss["matched_loro_"+k]+1e-12 for k in ("rps","ce")):
                loro.add(key)

    n, ties, strict = (sum(counts[k][j] for k in qualified) for j in range(3))
    def group(index, keys):
        return contingency([index[k] for k in keys])

    return dict(summary_sha256=PINS, configurations=len(new), rps_point_improvement=len(point),
                high_correlation=group(flags03,high), rps_qualified=group(flags07,qualified),
                overlap=len(qualified & high), rps_unqualified=group(flags07,new.keys()-qualified),
                qualified_on_rps_ce_tvd=len(joint), qualified_matching_loro_rps_ce=len(loro),
                qualified_heldout_repetition=group(heldout,qualified),
                changed_repetition_flags=sum(heldout[k]!=flags07[k] for k in qualified),
                unchanged_weakening_after_calibration=sum(
                    new[k]["cal_axioms"]["V_weak_cal"]["value"]==old[k]["V_weak"]["value"] for k in qualified),
                qualified_weakening=dict(comparisons=n, ties=ties, strict_increases=strict,
                    unit="Configuration by scored probe. Ties include differences in [0, 1e-12]."),
                scope="Repetition is raw within-item variation. Repeatability of median forecasts was not tested.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--experiments", type=Path, default=ROOT)
    parser.add_argument("--out", type=Path, default=Path(__file__).resolve().parents[1]/"results"/"retrospective.json")
    args = parser.parse_args()
    result = replay(args.experiments)
    args.out.write_text(json.dumps(result, indent=2, sort_keys=True, allow_nan=False)+"\n")
    print(result["rps_qualified"], result["qualified_weakening"])
