#!/usr/bin/env python3
"""Build the Experiment 14 batch plan and private prompt bundle (2026-12-01). No model calls.

Steps (PREREG.md "Data, Graded Severity Ladder, Rubric Mitigation, and SHA-256 Pins"):
  1. Gate 0: verify the 5 SHA-256 pins; any missing file or mismatch aborts.
  2. Select the 369 unique probes (414 judgments) from probes_exp10.jsonl and cross-verify every text
     against its own sha fields, items.jsonl files (relative paths under ITEMS_JSONL.parents[1]),
     the E39 probe manifest (ident / crit / ms_gold rows; ident and crit rows have path null) and the
     E42 semantic manifest (valid weak / overc / vac / fmt / ident rows).
  3. Pack at seed 20261201 into 106 task-disjoint batches with K in {3, 4}:
     CRIT_TR 30 -> 8, CRIT_R1 45 -> 12, CRIT_R2 = the same 12 batches in forward order, PROP 294 -> 74.
  4. Write off-repo: probes_exp14.jsonl, batches_exp14.json and one prompt per call
     (H1_SINGLE rot_0: 106; ENTAIL_MED3 rot_0..rot_2: 318). Write the public, text-free manifest in results/.
"""
from __future__ import annotations

import argparse
import collections
import json
import random
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
import exp14_common as C  # noqa: E402

PROP_KINDS = ("ID1", "ID2", "WEAK", "MS_GOLD", "OVERC", "VAC", "FMT")


def subkind(p: dict[str, Any]) -> str:
    parts = p["probe_id"].split("__")
    if p["kind"] in ("VAC", "FMT"):
        return parts[1]
    return p["kind"].lower()


def pack(probes: list[dict[str, Any]], n_batches: int, rng: random.Random, k_max: int = C.K_MAX, tries: int = 5000) -> list[list[dict[str, Any]]]:
    """Task-disjoint packing into n_batches batches with sizes as equal as possible (all within one of each other)."""
    n = len(probes)
    if n > n_batches * k_max:
        raise SystemExit(f"Cannot pack {n} probes into {n_batches} batches of <= {k_max}")
    base, extra = divmod(n, n_batches)
    caps_template = [base + 1] * extra + [base] * (n_batches - extra)
    task_count = collections.Counter(p["task"] for p in probes)
    if max(task_count.values()) > n_batches:
        raise SystemExit("A task has more probes than batches; task-disjoint packing impossible")
    for _ in range(tries):
        order = probes[:]
        rng.shuffle(order)
        order.sort(key=lambda p: -task_count[p["task"]])  # stable: most constrained tasks first
        caps = caps_template[:]
        rng.shuffle(caps)
        batches: list[list[dict[str, Any]]] = [[] for _ in range(n_batches)]
        tasks: list[set[str]] = [set() for _ in range(n_batches)]
        ok = True
        for p in order:
            cands = [i for i in range(n_batches) if len(batches[i]) < caps[i] and p["task"] not in tasks[i]]
            if not cands:
                ok = False
                break
            room = max(caps[i] - len(batches[i]) for i in cands)
            best = [i for i in cands if caps[i] - len(batches[i]) == room]
            i = rng.choice(best)
            batches[i].append(p)
            tasks[i].add(p["task"])
        if ok:
            for b in batches:
                rng.shuffle(b)
            rng.shuffle(batches)
            return batches
    raise SystemExit("Task-disjoint packing failed")


def cross_verify(sel: list[dict[str, Any]], items: list[dict[str, Any]]) -> dict[str, Any]:
    """Abort on any text/sha disagreement between the bundle, items.jsonl files and the E39/E42 manifests."""
    vb_root = C.ITEMS_JSONL.parents[1]
    item_by = {it["item"]: it for it in items}
    task_ref = {it["task"]: it for it in items}
    m39 = json.loads(C.E39_MANIFEST.read_text(encoding="utf-8"))["rows"]
    m42 = json.loads(C.E42_MANIFEST.read_text(encoding="utf-8"))["rows"]
    e39 = {(r["kind"], r["task"], int(r["level"]), r.get("item")): r for r in m39 if r.get("valid", True)}
    e42 = {(r["kind"], r["task"], int(r["level"])): r for r in m42 if r.get("valid")}
    counts = collections.Counter()

    def fail(msg: str) -> None:
        raise SystemExit(f"CROSS-VERIFY ABORT: {msg}")

    file_sha_cache: dict[str, str] = {}

    def file_sha(rel: str) -> str:
        if rel not in file_sha_cache:
            file_sha_cache[rel] = C.sha256_file(vb_root / rel)
        return file_sha_cache[rel]

    for p in sel:
        pid = p["probe_id"]
        for field, sfield in (("candidate", "candidate_sha256"), ("reference", "ref_sha256"), ("py_source", "py_sha256")):
            if C.sha256_text(p[field]) != p[sfield]:
                fail(f"{pid}: {field} text does not hash to its {sfield}")
        tref = task_ref.get(p["task"])
        if tref is None:
            fail(f"{pid}: task {p['task']} not in items.jsonl")
        if p["ref_sha256"] != tref["ref_ann_sha256"] or file_sha(tref["ref_ann_path"]) != p["ref_sha256"]:
            fail(f"{pid}: gold Lean file differs from items.jsonl ref_ann_path")
        if p["py_sha256"] != tref["py_ann_sha256"] or file_sha(tref["py_ann_path"]) != p["py_sha256"]:
            fail(f"{pid}: Python source differs from items.jsonl py_ann_path")
        counts["ref_py_vs_items_files"] += 1
        k = p["kind"]
        lvl = int(p["level"])
        if k in ("CRIT_TR", "CRIT_HO"):
            it = item_by.get(p["item"])
            if it is None or it["candidate_sha256"] != p["candidate_sha256"] or file_sha(it["candidate_path"]) != p["candidate_sha256"]:
                fail(f"{pid}: criterion candidate differs from items.jsonl candidate_path")
            want_split = ("train",) if k == "CRIT_TR" else ("val", "test")
            if it["split"] not in want_split:
                fail(f"{pid}: split {it['split']} not in {want_split}")
            row = e39.get(("crit", p["task"], 0, p["item"]))
            if row is None or row["sha256"] != p["candidate_sha256"]:
                fail(f"{pid}: E39 crit sha mismatch")
            counts["crit_vs_items_and_e39"] += 1
        elif k in ("ID1", "ID2"):
            if p["candidate_sha256"] != p["ref_sha256"]:
                fail(f"{pid}: identity probe candidate != gold")
            row = e39.get(("ident", p["task"], 0, None))
            if row is None or row["sha256"] != p["candidate_sha256"]:
                fail(f"{pid}: E39 ident sha mismatch")
            row42 = e42.get(("ident", p["task"], 1))
            if row42 is None or row42["sha256"] != p["candidate_sha256"]:
                fail(f"{pid}: E42 ident sha mismatch")
            counts["ident_vs_e39_e42"] += 1
        elif k == "MS_GOLD":
            row = e39.get(("ms_gold", p["task"], lvl, None))
            if row is None or row["sha256"] != p["candidate_sha256"]:
                fail(f"{pid}: E39 ms_gold L{lvl} sha mismatch")
            counts["ms_gold_vs_e39"] += 1
        else:
            sk = subkind(p)
            row = e42.get((sk, p["task"], lvl))
            if row is None or row["sha256"] != p["candidate_sha256"]:
                fail(f"{pid}: E42 {sk} L{lvl} sha mismatch")
            counts[f"{sk}_vs_e42"] += 1
    return dict(counts)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--run-dir", type=Path, default=C.RUN_DIR_DEFAULT)
    ap.add_argument("--public-manifest", type=Path, default=C.PUBLIC_MANIFEST)
    args = ap.parse_args()
    C.assert_out_outside_repo(args.run_dir)

    pins = C.verify_pins()
    print("gate0 pins OK:", json.dumps(pins, indent=1))
    rubrics = C.load_rubrics()
    rubric_shas = {k: C.rubric_sha(v) for k, v in rubrics.items()}

    probes = [json.loads(l) for l in C.PROBES_JSONL.read_text(encoding="utf-8").splitlines() if l.strip()]
    items = [json.loads(l) for l in C.ITEMS_JSONL.read_text(encoding="utf-8").splitlines() if l.strip()]
    sel = [p for p in probes if p["kind"] in ("CRIT_TR", "CRIT_HO") + PROP_KINDS]
    kind_counts = collections.Counter(p["kind"] for p in sel)
    if len(sel) != C.EXPECTED["n_unique_probes"]:
        raise SystemExit(f"Expected {C.EXPECTED['n_unique_probes']} unique probes, got {len(sel)}")
    for k, n in C.EXPECTED["prop_kinds"].items():
        if kind_counts[k] != n:
            raise SystemExit(f"Kind {k}: expected {n}, got {kind_counts[k]}")
    if kind_counts["CRIT_TR"] != 30 or kind_counts["CRIT_HO"] != 45:
        raise SystemExit(f"Criterion counts off: {kind_counts}")
    xv = cross_verify(sel, items)
    print("cross-verify OK:", xv)

    rng = random.Random(C.SEED)
    crit_tr = sorted([p for p in sel if p["kind"] == "CRIT_TR"], key=lambda p: p["probe_id"])
    crit_ho = sorted([p for p in sel if p["kind"] == "CRIT_HO"], key=lambda p: p["probe_id"])
    prop = sorted([p for p in sel if p["kind"] in PROP_KINDS], key=lambda p: p["probe_id"])
    batches: list[dict[str, Any]] = []
    for name, group, nb in (("CRIT_TR", crit_tr, 8), ("CRIT_R1", crit_ho, 12), ("PROP", prop, 74)):
        for i, b in enumerate(pack(group, nb, rng)):
            batches.append({"batch_id": f"{name}_{i:03d}", "condition": name, "probe_ids": [p["probe_id"] for p in b]})
    r1 = [b for b in batches if b["condition"] == "CRIT_R1"]
    r2 = [{"batch_id": b["batch_id"].replace("CRIT_R1", "CRIT_R2"), "condition": "CRIT_R2", "probe_ids": list(b["probe_ids"])} for b in r1]
    batches = [b for b in batches if b["condition"] == "CRIT_TR"] + r1 + r2 + [b for b in batches if b["condition"] == "PROP"]

    byid = {p["probe_id"]: p for p in sel}
    # Design checks
    n_j = sum(len(b["probe_ids"]) for b in batches)
    cond_j = collections.Counter()
    cond_b = collections.Counter()
    for b in batches:
        cond_j[b["condition"]] += len(b["probe_ids"])
        cond_b[b["condition"]] += 1
        if len({byid[p]["task"] for p in b["probe_ids"]}) != len(b["probe_ids"]):
            raise SystemExit(f"{b['batch_id']} is not task-disjoint")
        if not (3 <= len(b["probe_ids"]) <= C.K_MAX):
            raise SystemExit(f"{b['batch_id']} has K={len(b['probe_ids'])}")
    assert n_j == C.EXPECTED["n_judgments"], n_j
    assert len(batches) == C.EXPECTED["n_batches"], len(batches)
    assert dict(cond_j) == C.EXPECTED["cond_judgments"], cond_j
    assert dict(cond_b) == C.EXPECTED["cond_batches"], cond_b
    prop_pids = [p for b in batches if b["condition"] == "PROP" for p in b["probe_ids"]]
    assert len(prop_pids) == len(set(prop_pids)) == 294

    run = args.run_dir
    run.mkdir(parents=True, exist_ok=True)
    (run / "prompts").mkdir(exist_ok=True)
    probes_path = run / "probes_exp14.jsonl"
    probes_path.write_text("".join(json.dumps(byid[p["probe_id"]], ensure_ascii=False) + "\n" for p in sel), encoding="utf-8")
    probes_sha = C.sha256_file(probes_path)

    prompt_shas: dict[str, dict[str, str]] = {}
    for cond in C.CONDITIONS:
        d = run / "prompts" / cond
        d.mkdir(parents=True, exist_ok=True)
        prompt_shas[cond] = {}
        for c in C.calls_for(cond, batches):
            text = C.build_prompt(rubrics[cond], [byid[p] for p in c["probe_ids"]])
            (d / f"{c['call_id']}.md").write_text(text, encoding="utf-8")
            prompt_shas[cond][c["call_id"]] = C.sha256_text(text)
    n_calls = {k: len(v) for k, v in prompt_shas.items()}
    assert n_calls == {"H1_SINGLE": 106, "ENTAIL_MED3": 318}, n_calls

    plan = {
        "experiment": "14_graded_weakening_severity_and_gate_reachability_start_01Dec2026",
        "seed": C.SEED,
        "k_max": C.K_MAX,
        "n_rot": C.N_ROT,
        "pins": pins,
        "rubric_sha256": rubric_shas,
        "probes_exp14_sha256": probes_sha,
        "n_unique_probes": len(sel),
        "n_judgments": n_j,
        "n_batches": len(batches),
        "condition_judgments": dict(cond_j),
        "condition_batches": dict(cond_b),
        "n_calls": n_calls,
        "cross_verify_counts": xv,
        "batches": batches,
        "prompt_sha256": prompt_shas,
    }
    (run / "batches_exp14.json").write_text(json.dumps(plan, indent=1), encoding="utf-8")

    public = {k: v for k, v in plan.items() if k != "prompt_sha256"}
    public["note"] = "Text-free public manifest (ids, hashes, booleans only). Prompts and probe texts live off-repo."
    public["probes"] = [
        {
            "probe_id": p["probe_id"],
            "kind": p["kind"],
            "subkind": subkind(p),
            "task": p["task"],
            "item": p["item"],
            "level": int(p["level"]),
            "candidate_sha256": p["candidate_sha256"],
            "lean_ok": p.get("lean_ok"),
        }
        for p in sel
    ]
    public["prompt_sha256_digest"] = {
        cond: C.sha256_text(json.dumps(v, sort_keys=True)) for cond, v in prompt_shas.items()
    }
    args.public_manifest.parent.mkdir(parents=True, exist_ok=True)
    args.public_manifest.write_text(json.dumps(public, indent=1), encoding="utf-8")
    print(json.dumps({k: plan[k] for k in ("n_unique_probes", "n_judgments", "n_batches", "condition_judgments", "condition_batches", "n_calls", "rubric_sha256", "probes_exp14_sha256")}, indent=1))


if __name__ == "__main__":
    main()
