#!/usr/bin/env python3
"""Check the frozen Experiment 59 design using only local, outcome-free metadata."""

import argparse
import csv
from collections import Counter, defaultdict
from dataclasses import dataclass
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path
import re
from statistics import NormalDist
import subprocess
import sys

SOURCE = "4bf0b764c8b71abf80e00fd1327396cc38844d8a"
REPO = Path(__file__).resolve().parents[3]
EXP54 = "54_deployment_leaderboard_reversals_and_objective_verifiable_truth_start_27Dec2026"
EXP57 = "57_within_rewardbench_verifiability_split_start_30Dec2026"
EXP58 = "58_larger_n_preference_native_think_excess_start_30Dec2026"
FAMILIES = ("hep-python", "math-prm")
QUOTA = 100
SEED = 2026123159
LOW_TAIL = 0.025 / 3
MIN_POWER = 0.80
DESIGN_GAP = 0.085
LAYOUTS = ((0, 0, 0), (0, 1, 0), (1, 0, 0), (1, 1, 0), (0, 0, 1))
MAX_CONTEXT = 4096
OUTPUT_TOKENS = {"bare_nothink": 16, "native_think": 2048}
METADATA_COLUMNS = (
    "pair_id", "subset", "prompt_fingerprint", "prompt_chars", "chosen_chars",
    "rejected_chars", "distinct_responses", "bare_input_tokens", "native_input_tokens",
)


@dataclass(frozen=True)
class Row:
    family: str
    prompt: str
    chars: tuple[int, int, int]
    distinct_responses: bool
    tokens: tuple[int, int]

    def length_eligible(self):
        return all(self.chars) and self.distinct_responses and sum(self.chars) <= 4500

    def context_eligible(self):
        return all(
            0 < count <= MAX_CONTEXT - budget
            for count, budget in zip(self.tokens, OUTPUT_TOKENS.values())
        )


def source_text(experiment, relative_path):
    path = f"experiments/{experiment}/{relative_path}"
    return subprocess.run(
        ["git", "show", f"{SOURCE}:{path}"], cwd=REPO, check=True,
        capture_output=True, text=True,
    ).stdout


def receipt(experiment, filename):
    contents = source_text(experiment, f"results/{filename}")
    rows = list(csv.DictReader(StringIO(contents)))
    index = {row["pair_id"]: row["subset"] for row in rows}
    if len(index) != len(rows):
        raise ValueError(f"duplicate IDs in frozen receipt {filename}")
    return index


def frozen_inventory():
    pool = receipt(EXP54, "rb_labels.csv")
    old_verifiable = receipt(EXP57, "verifiable_labels_100.csv")
    old_preference = receipt(EXP57, "preference_labels_100.csv")
    prior57 = old_verifiable | old_preference
    prior58 = receipt(EXP58, "preference_labels_200.csv")
    if (
        Counter(pool.values()) != {"math-prm": 447, "hep-python": 164}
        or Counter(old_verifiable.values()) != dict.fromkeys(FAMILIES, 50)
        or len(old_preference) != 100 or len(prior57) != 200 or len(prior58) != 200
        or prior57.keys() & prior58.keys()
        or any(pool.get(pair_id) != family for pair_id, family in old_verifiable.items())
        or pool.keys() & (old_preference.keys() | prior58.keys())
    ):
        raise ValueError("frozen cohort inventory does not match the preregistration")
    return pool, prior57, prior58


def inventory_report(pool, prior57, prior58):
    by_family = {}
    for family in FAMILIES:
        items = {pair_id for pair_id, group in pool.items() if group == family}
        by_family[family] = {
            "receipt_items": len(items),
            "excluded_exp57_ids": len(items & prior57.keys()),
            "excluded_exp58_ids": len(items & prior58.keys()),
            "unused_ids_before_metadata_checks": len(items - prior57.keys() - prior58.keys()),
        }
    return {
        "prior_panel_pair_ids": {"exp57": len(prior57), "exp58": len(prior58)},
        "prior_pair_id_overlap": len(prior57.keys() & prior58.keys()),
        "families_with_unused_ids": sum(counts["unused_ids_before_metadata_checks"] > 0
                                        for counts in by_family.values()),
        "unused_item_ids": len(pool.keys() - prior57.keys() - prior58.keys()),
        "by_family": by_family,
    }


def read_metadata(contents):
    reader = csv.DictReader(StringIO(contents))
    if tuple(reader.fieldnames or ()) != METADATA_COLUMNS:
        raise ValueError("metadata header does not match the registered metadata-only schema")
    rows = {}
    for row in reader:
        pair_id = row["pair_id"]
        if (
            None in row or None in row.values()
            or not re.fullmatch(r"rb_(0|[1-9][0-9]*)", pair_id)
            or not re.fullmatch(r"[0-9a-f]{64}", row["prompt_fingerprint"])
            or row["distinct_responses"] not in {"0", "1"}
            or pair_id in rows
        ):
            raise ValueError(f"malformed or duplicate metadata row at line {reader.line_num}")
        fields = METADATA_COLUMNS[3:6] + METADATA_COLUMNS[7:]
        if any(not re.fullmatch(r"[0-9]+", row[field]) for field in fields):
            raise ValueError(f"invalid metadata count at line {reader.line_num}")
        rows[pair_id] = Row(
            row["subset"], row["prompt_fingerprint"],
            tuple(int(row[field]) for field in fields[:3]),
            row["distinct_responses"] == "1",
            tuple(int(row[field]) for field in fields[3:]),
        )
    return rows


def power_check(preference_prompts, verifiable_n):
    # Kish effective N under perfect within-prompt correlation in the preference arm.
    sizes = Counter(preference_prompts).values()
    n = sum(sizes)
    effective_n = n * n / sum(size * size for size in sizes)
    normal = NormalDist()
    critical = normal.inv_cdf(1 - LOW_TAIL)
    scenarios = {}
    for name, gap, preference_sd, verifiable_sd in (
        ("smaller_gap", 0.05, 0.28, 0.20),
        ("design", DESIGN_GAP, 0.28, 0.20),
        ("higher_variance", DESIGN_GAP, 0.32, 0.25),
    ):
        se = (preference_sd**2 / effective_n + verifiable_sd**2 / verifiable_n)**0.5
        scenarios[name] = normal.cdf(gap / se - critical)
    return {
        "preference_pairs": n, "preference_prompt_clusters": len(sizes),
        "preference_effective_n": effective_n, "verifiable_pairs": verifiable_n,
        "approximate_power": scenarios, "minimum_design_power": MIN_POWER,
        "pass": scenarios["design"] >= MIN_POWER,
    }


def select_panel(candidates, quota):
    """Allocate unique prompt groups, using family-exclusive groups first."""
    shared = set(candidates[FAMILIES[0]]) & set(candidates[FAMILIES[1]])
    selected = {}
    used = set()
    for family in FAMILIES:
        options = candidates[family]
        keys = sorted(options, key=lambda key: (key in shared, priority(key)))
        keys = [key for key in keys if key not in used][:quota]
        selected[family] = [min(options[key], key=priority) for key in keys]
        used.update(keys)
    return selected


def priority(value):
    return sha256(f"{SEED}:{value}".encode()).hexdigest(), value


def audit_metadata(pool, prior57, prior58, rows, quota=QUOTA):
    required = pool | prior57 | prior58
    if rows.keys() != required.keys():
        missing = len(required.keys() - rows.keys())
        unexpected = len(rows.keys() - required.keys())
        raise ValueError(f"metadata coverage mismatch: {missing} missing, {unexpected} unexpected")
    if any(rows[pair_id].family != family for pair_id, family in required.items()):
        raise ValueError("metadata subset does not match the frozen receipts")
    for panel in (prior57, prior58):
        if any(not rows[pair_id].length_eligible() for pair_id in panel):
            raise ValueError("metadata contradicts the frozen prior-panel length filter")

    prior57_prompts = {rows[pair_id].prompt for pair_id in prior57}
    prior58_prompts = {rows[pair_id].prompt for pair_id in prior58}
    unused_ids = pool.keys() - prior57.keys() - prior58.keys()
    candidates = {family: defaultdict(list) for family in FAMILIES}
    audit = inventory_report(pool, prior57, prior58)
    audit["prior_panel_prompt_groups"] = {"exp57": len(prior57_prompts), "exp58": len(prior58_prompts)}
    audit["prior_prompt_group_overlap"] = len(prior57_prompts & prior58_prompts)
    for family, counts in audit["by_family"].items():
        unused = {pair_id: rows[pair_id] for pair_id in unused_ids if pool[pair_id] == family}
        counts.update({
            "unused_id_prompt_groups": len({row.prompt for row in unused.values()}),
            "unused_ids_overlapping_exp57_prompts": sum(row.prompt in prior57_prompts for row in unused.values()),
            "unused_ids_overlapping_exp58_prompts": sum(row.prompt in prior58_prompts for row in unused.values()),
            "removed_prior_prompt_overlap": 0, "removed_length_or_content": 0,
            "removed_context_overflow_or_unknown": 0,
        })
        for pair_id, row in unused.items():
            if row.prompt in prior57_prompts or row.prompt in prior58_prompts:
                counts["removed_prior_prompt_overlap"] += 1
            elif not row.length_eligible():
                counts["removed_length_or_content"] += 1
            elif not row.context_eligible():
                counts["removed_context_overflow_or_unknown"] += 1
            else:
                candidates[family][row.prompt].append(pair_id)
        counts["eligible_ids"] = sum(map(len, candidates[family].values()))
        counts["eligible_prompt_groups"] = len(candidates[family])
    selected = select_panel(candidates, quota)
    audit["eligible_distinct_prompt_groups"] = len(set().union(*candidates.values()))
    audit["eligible_families"] = sum(bool(groups) for groups in candidates.values())
    audit["selectable_items_by_family"] = {family: len(ids) for family, ids in selected.items()}
    audit["cohort_pass"] = all(len(ids) == quota for ids in selected.values())
    audit["power"] = power_check([rows[pair_id].prompt for pair_id in prior58], len(FAMILIES) * quota)
    audit["preflight_pass"] = audit["cohort_pass"] and audit["power"]["pass"]
    if audit["preflight_pass"]:
        audit["selected_pair_ids"] = selected
        audit["planned_calls"] = len(FAMILIES) * quota * len(LAYOUTS) * len(OUTPUT_TOKENS)
    return audit


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--metadata", type=Path, help="authorized local metadata CSV")
    args = parser.parse_args()
    try:
        pool, prior57, prior58 = frozen_inventory()
        if args.metadata is None:
            result = inventory_report(pool, prior57, prior58)
            result.update({"preflight_pass": False, "status": "BLOCKED_MISSING_METADATA"})
        else:
            contents = args.metadata.read_bytes()
            result = audit_metadata(pool, prior57, prior58, read_metadata(contents.decode("utf-8")))
            result["metadata_sha256"] = sha256(contents).hexdigest()
            result["status"] = "PREFLIGHT_PASS" if result["preflight_pass"] else "BLOCKED_DESIGN_GATE"
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        print(f"preflight input error: {error}", file=sys.stderr)
        return 1
    result["source_commit"] = SOURCE
    print(json.dumps(result, sort_keys=True, indent=2))
    return 0 if result["preflight_pass"] else 2


if __name__ == "__main__":
    sys.exit(main())
