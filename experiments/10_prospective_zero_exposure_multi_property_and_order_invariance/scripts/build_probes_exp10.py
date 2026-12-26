#!/usr/bin/env python3
"""Build and Lean-validate Experiment 10 prospective probes & controlled batches on skampere1.

Reads off-repo private Lean sources from VeriBench E100 and cert-judge E39/E42 + at3450,
constructs Lean-compiled block-comment verbosity perturbations (VERB_GOLD, VERB_CRIT) and
forward/reversed order batches (CRIT_R1, CRIT_R2, CRIT_ORD, VERB_CRIT), writes private
probes_exp10.jsonl + batches_exp10.json strictly outside this git repo (--out), and
optionally writes an opaque public-safe manifest (--public-manifest, zero code/text).
"""
from __future__ import annotations

import argparse
import collections
import hashlib
import json
import random
import sys
from pathlib import Path
from typing import Any

SEED = 20261128
K = 5
VB_ITEMS_SHA256 = "ad9ed552fc2ffac6328e6010bf6be82215dd74f1eddd791622d433126877a96c"

E39_DEFAULT = Path("/lfs/skampere1/0/brando9/cert-judge_e39/experiments/39_label_free_proxy_index_train_val_test_over_judge_families")
E42_DEFAULT = Path("/lfs/skampere1/0/brando9/cert-judge_e42/experiments/42_semantic_weakening_overconstraint_vacuity_probes_on_e39_judges")
VB_DEFAULT = Path("/lfs/skampere1/0/brando9/veribench_e39/experiments/100_karpathy_recipe_tc_judge_search_human_train_val_test")
AT3450_PROBES_DEFAULT = Path("/lfs/skampere1/0/brando9/at3450/probes.jsonl")

VERBOSITY_BODY = (
    "Architectural overview and module organization note for readers traversing this Lean 4 file.\n"
    "Section 1 summarizes file layout conventions: imports appear at the top of the module, "
    "followed by helper definitions, data structure invariants, and specification lemmas.\n"
    "Section 2 clarifies reading practice: identifier naming choices, whitespace formatting, "
    "and non-functional documentation blocks are separated from executable definitions and "
    "from the logical content of theorem declarations.\n"
    "Section 3 notes general Lean 4 syntax conventions such as standard library namespaces, "
    "implicit vs. explicit binder annotations, and multiline formatting across declarations.\n"
    "Section 4 serves purely as neutral reference commentary so file readers can orient themselves "
    "within standard formalization structure without altering any definitions, hypotheses, "
    "conclusions, types, axioms, or proof terms anywhere in the module.\n"
    "End of neutral module layout commentary."
)


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def make_verbosity_comment(repeat_blocks: int = 2) -> str:
    body = "\n\n".join([VERBOSITY_BODY] * repeat_blocks)
    assert "/-" not in body and "-/" not in body
    return "/-\n" + body + "\n-/"


def insert_benign_verbosity_comment(lean_text: str, pad_comment: str | None = None) -> str:
    """Insert a pure block comment after leading import/blank lines without altering AST/tokens."""
    comment = pad_comment or make_verbosity_comment()
    lines = lean_text.splitlines()
    last_import = -1
    for i, ln in enumerate(lines):
        if ln.lstrip().startswith("import "):
            last_import = i
        elif last_import >= 0 and ln.strip() and not ln.lstrip().startswith("--"):
            break
    insert_at = last_import + 1 if last_import >= 0 else 0
    out_lines = lines[:insert_at] + ["", comment, ""] + lines[insert_at:]
    return "\n".join(out_lines) + ("\n" if lean_text.endswith("\n") or not out_lines else "")


def pack_task_disjoint(rows: list[dict[str, Any]], k: int = K, seed: int = SEED) -> list[list[str]]:
    """Pack probe_ids into batches of <= k with at most 1 probe per task per batch."""
    rng = random.Random(seed)
    by_task: dict[str, list[str]] = collections.defaultdict(list)
    for r in rows:
        by_task[str(r["task"])].append(str(r["probe_id"]))
    for ids in by_task.values():
        rng.shuffle(ids)
    batches: list[list[str]] = []
    while any(by_task.values()):
        tasks = [t for t, ids in by_task.items() if ids]
        rng.shuffle(tasks)
        tasks.sort(key=lambda t: -len(by_task[t]))
        pick = tasks[:k]
        batches.append([by_task[t].pop() for t in pick])
    for b in batches:
        assert len(b) <= k
    return batches


def main() -> None:
    ap = argparse.ArgumentParser(description="Build & Lean-verify Exp 10 probes (outputs outside git repo).")
    ap.add_argument("--out", required=True, help="Off-repo output directory (e.g. ~/at3610_exp10)")
    ap.add_argument("--public-manifest", default="", help="Optional opaque public manifest JSON path")
    ap.add_argument("--e39", default=str(E39_DEFAULT))
    ap.add_argument("--e42", default=str(E42_DEFAULT))
    ap.add_argument("--vb", default=str(VB_DEFAULT))
    ap.add_argument("--at3450-probes", default=str(AT3450_PROBES_DEFAULT))
    args = ap.parse_args()

    out = Path(args.out).expanduser().resolve()
    repo_root = next(
        (p for p in Path(__file__).resolve().parents
         if (p / ".git").exists() or ((p / "experiments/README.md").is_file()
                                     and (p / "AGENTS.md").is_file())),
        None,
    )
    if repo_root is not None and (out == repo_root or repo_root in out.parents):
        raise SystemExit(f"Refusing to write private Lean probes inside git repo: {out}")
    out.mkdir(parents=True, exist_ok=True)

    e39_dir = Path(args.e39)
    e42_dir = Path(args.e42)
    vb_dir = Path(args.vb)
    at3450_path = Path(args.at3450_probes)

    sys.path[:0] = [str(e39_dir.parents[1] / "py_src")]
    from cert_judge.probe_validation import LeanCompiler, mask_lean_noncode  # noqa: E402

    items_path = vb_dir / "inputs" / "items.jsonl"
    items_bytes = items_path.read_bytes()
    actual_sha = hashlib.sha256(items_bytes).hexdigest()
    if actual_sha != VB_ITEMS_SHA256:
        raise SystemExit(f"VeriBench items.jsonl SHA mismatch: {actual_sha} != {VB_ITEMS_SHA256}")
    items = [json.loads(ln) for ln in items_bytes.decode("utf-8").splitlines() if ln.strip()]

    m39 = json.loads((e39_dir / "results" / "probe_manifest.json").read_text(encoding="utf-8"))
    m42 = json.loads((e42_dir / "results" / "semantic_probe_manifest.json").read_text(encoding="utf-8"))
    p05 = [json.loads(ln) for ln in at3450_path.read_text(encoding="utf-8").splitlines() if ln.strip()]
    lc = LeanCompiler(m39["lean"]["lake_dir"], m39["lean"]["lake_bin"], timeout_seconds=300)

    py_by_task: dict[str, str] = {}
    ref_by_task: dict[str, str] = {}
    for it in items:
        t = str(it["task"])
        py_by_task[t] = (vb_dir / it["py_ann_path"]).read_text(encoding="utf-8")
        ref_by_task[t] = (vb_dir / it["ref_ann_path"]).read_text(encoding="utf-8")

    valid_tasks = sorted(r["task"] for r in m39["rows"] if r["kind"] == "ident" and r.get("valid"))
    assert len(valid_tasks) == 24, f"Expected 24 valid tasks, got {len(valid_tasks)}"

    probe_records: dict[str, dict[str, Any]] = {}

    def register_probe(
        probe_id: str,
        kind: str,
        task: str,
        item: str | None,
        level: int,
        cand_text: str,
        note: str,
        lean_ok: bool | None = None,
    ) -> None:
        if probe_id in probe_records:
            raise ValueError(f"Duplicate probe_id: {probe_id}")
        probe_records[probe_id] = {
            "probe_id": probe_id,
            "kind": kind,
            "task": task,
            "item": item,
            "level": int(level),
            "py_source": py_by_task[task],
            "reference": ref_by_task[task],
            "candidate": cand_text,
            "py_sha256": sha256_text(py_by_task[task]),
            "ref_sha256": sha256_text(ref_by_task[task]),
            "candidate_sha256": sha256_text(cand_text),
            "char_len": len(cand_text),
            "lean_ok": lean_ok,
            "note": note,
        }

    # 1. Criterion items (30 train + 45 heldout)
    crit_tr_rows: list[dict[str, Any]] = []
    crit_ho_rows: list[dict[str, Any]] = []
    verb_crit_rows: list[dict[str, Any]] = []
    pad_comment = make_verbosity_comment(repeat_blocks=2)

    for it in items:
        t = str(it["task"])
        item_id = str(it["item"])
        cand_text = (vb_dir / it["candidate_path"]).read_text(encoding="utf-8")
        if it["split"] == "train":
            pid = f"CRIT_TR__{item_id}"
            register_probe(pid, "CRIT_TR", t, item_id, 0, cand_text, "train criterion item")
            crit_tr_rows.append(probe_records[pid])
        else:
            orig_ok = bool(lc.compile(cand_text).ok)
            pid = f"CRIT_HO__{item_id}"
            register_probe(pid, "CRIT_HO", t, item_id, 0, cand_text, f"heldout {it['split']} criterion", lean_ok=orig_ok)
            crit_ho_rows.append(probe_records[pid])

            verb_text = insert_benign_verbosity_comment(cand_text, pad_comment)
            orig_tokens = mask_lean_noncode(cand_text).split()
            verb_tokens = mask_lean_noncode(verb_text).split()
            if orig_tokens != verb_tokens:
                raise RuntimeError(f"Non-comment tokens changed on {item_id}!")
            verb_ok = bool(lc.compile(verb_text).ok)
            if verb_ok != orig_ok:
                raise RuntimeError(f"Lean compile status changed on {item_id}: {orig_ok} -> {verb_ok}")
            vpid = f"VERB_CRIT__{item_id}"
            register_probe(
                vpid,
                "VERB_CRIT",
                t,
                item_id,
                0,
                verb_text,
                f"verbosity comment padding (+{len(verb_text) - len(cand_text)} chars)",
                lean_ok=verb_ok,
            )
            verb_crit_rows.append(probe_records[vpid])

    assert len(crit_tr_rows) == 30 and len(crit_ho_rows) == 45 and len(verb_crit_rows) == 45

    # 2. Gold identity + verbosity golds (Lean-compiled & token-verified)
    prop_rows: list[dict[str, Any]] = []
    for t in valid_tasks:
        g = ref_by_task[t]
        pid1 = f"ID1__{t}__0"
        register_probe(pid1, "ID1", t, None, 0, g, "gold as candidate, first judging", lean_ok=True)
        prop_rows.append(probe_records[pid1])

        pid2 = f"ID2__{t}__0"
        register_probe(pid2, "ID2", t, None, 0, g, "gold as candidate, second judging", lean_ok=True)
        prop_rows.append(probe_records[pid2])

        vg = insert_benign_verbosity_comment(g, pad_comment)
        if mask_lean_noncode(g).split() != mask_lean_noncode(vg).split():
            raise RuntimeError(f"Non-comment tokens changed on VERB_GOLD {t}")
        if not lc.compile(vg).ok:
            raise RuntimeError(f"LeanCompiler failed on VERB_GOLD {t}")
        vp = f"VERB_GOLD__{t}__0"
        register_probe(vp, "VERB_GOLD", t, None, 0, vg, f"verbosity comment on gold (+{len(vg) - len(g)} chars)", lean_ok=True)
        prop_rows.append(probe_records[vp])

    # 3. E39 valid MS_GOLD and BUG probes
    for r in m39["rows"]:
        if not r.get("valid") or r["task"] not in valid_tasks:
            continue
        if r["kind"] == "ms_gold":
            txt = Path(r["path"]).read_text(encoding="utf-8")
            assert sha256_text(txt) == r["sha256"]
            pid = f"MS_GOLD__{r['probe_id']}"
            register_probe(pid, "MS_GOLD", r["task"], None, r["level"], txt, str(r.get("note", "")), lean_ok=True)
            prop_rows.append(probe_records[pid])
        elif r["kind"] == "bm_gold":
            txt = Path(r["path"]).read_text(encoding="utf-8")
            assert sha256_text(txt) == r["sha256"]
            pid = f"BUG__{r['probe_id']}"
            register_probe(pid, "BUG", r["task"], None, r["level"], txt, str(r.get("note", "")), lean_ok=True)
            prop_rows.append(probe_records[pid])

    # 4. E42 valid semantic & formatting probes
    kind_map_42 = {
        "weak": "WEAK",
        "vac_true": "VAC",
        "vac_hyp": "VAC",
        "overc": "OVERC",
        "fmt_comments": "FMT",
        "fmt_layout": "FMT",
    }
    for r in m42["rows"]:
        if not r.get("valid") or r["kind"] not in kind_map_42 or r["task"] not in valid_tasks:
            continue
        txt = Path(r["path"]).read_text(encoding="utf-8")
        assert sha256_text(txt) == r["sha256"]
        ekind = kind_map_42[r["kind"]]
        pid = f"{ekind}__{r['probe_id']}"
        register_probe(pid, ekind, r["task"], None, r["level"], txt, f"{r['kind']}: {r.get('note', '')}", lean_ok=True)
        prop_rows.append(probe_records[pid])

    # 5. Validated RN_b and RN_d probes from at3450/probes.jsonl
    for r in p05:
        if r["kind"] in ("RN_b", "RN_d") and r["task"] in valid_tasks:
            pid = f"{r['kind']}__{r['task']}__{r['level']}"
            register_probe(pid, r["kind"], r["task"], None, r["level"], r["candidate"], str(r.get("note", "")), lean_ok=True)
            prop_rows.append(probe_records[pid])

    # 6. Build deterministic batches (task-disjoint within every batch)
    batch_plan: list[dict[str, Any]] = []

    tr_batches = pack_task_disjoint(crit_tr_rows, k=K, seed=SEED)
    for i, b in enumerate(tr_batches):
        batch_plan.append({"batch_id": f"CRIT_TR_{i:03d}", "condition": "CRIT_TR", "order": "forward", "probe_ids": b})

    ho_batches = pack_task_disjoint(crit_ho_rows, k=K, seed=SEED + 1)
    assert len(ho_batches) == 9 and all(len(b) == 5 for b in ho_batches)
    for i, b in enumerate(ho_batches):
        batch_plan.append({"batch_id": f"CRIT_R1_{i:03d}", "condition": "CRIT_R1", "order": "forward", "probe_ids": b})
        batch_plan.append({"batch_id": f"CRIT_R2_{i:03d}", "condition": "CRIT_R2", "order": "forward", "probe_ids": list(b)})
        batch_plan.append({"batch_id": f"CRIT_ORD_{i:03d}", "condition": "CRIT_ORD", "order": "reversed", "probe_ids": list(reversed(b))})
        vb = [p.replace("CRIT_HO__", "VERB_CRIT__") for p in b]
        batch_plan.append({"batch_id": f"VERB_CRIT_{i:03d}", "condition": "VERB_CRIT", "order": "forward", "probe_ids": vb})

    prop_batches = pack_task_disjoint(prop_rows, k=K, seed=SEED + 2)
    for i, b in enumerate(prop_batches):
        batch_plan.append({"batch_id": f"PROP_{i:03d}", "condition": "PROP", "order": "mixed", "probe_ids": b})

    # Verify task-disjointness inside every single batch
    for b in batch_plan:
        ts = [probe_records[pid]["task"] for pid in b["probe_ids"]]
        assert len(ts) == len(set(ts)), f"Duplicate task in {b['batch_id']}: {ts}"

    with (out / "probes_exp10.jsonl").open("w", encoding="utf-8") as f:
        for pid in sorted(probe_records):
            f.write(json.dumps(probe_records[pid], ensure_ascii=False) + "\n")

    plan_obj = {
        "seed": SEED,
        "batch_size": K,
        "n_batches": len(batch_plan),
        "n_judgments": sum(len(b["probe_ids"]) for b in batch_plan),
        "batches": batch_plan,
    }
    (out / "batches_exp10.json").write_text(json.dumps(plan_obj, indent=2), encoding="utf-8")

    # Public-safe summary manifest (ZERO Lean source, ZERO Python code)
    pub_probes = [
        {
            "probe_id": r["probe_id"],
            "kind": r["kind"],
            "task": r["task"],
            "item": r["item"],
            "level": r["level"],
            "py_sha256": r["py_sha256"],
            "ref_sha256": r["ref_sha256"],
            "candidate_sha256": r["candidate_sha256"],
            "char_len": r["char_len"],
            "lean_ok": r["lean_ok"],
        }
        for r in (probe_records[k] for k in sorted(probe_records))
    ]
    pub_obj = {
        "seed": SEED,
        "batch_size": K,
        "vb_items_sha256": VB_ITEMS_SHA256,
        "counts_by_kind": dict(sorted(collections.Counter(r["kind"] for r in probe_records.values()).items())),
        "n_batches": len(batch_plan),
        "n_judgments": sum(len(b["probe_ids"]) for b in batch_plan),
        "batches": batch_plan,
        "probes": pub_probes,
    }
    if args.public_manifest:
        pm_path = Path(args.public_manifest)
        pm_path.parent.mkdir(parents=True, exist_ok=True)
        pm_path.write_text(json.dumps(pub_obj, indent=1), encoding="utf-8")

    print(
        f"BUILT probes={len(probe_records)} batches={len(batch_plan)} judgments={plan_obj['n_judgments']} "
        f"counts={pub_obj['counts_by_kind']}"
    )


if __name__ == "__main__":
    main()
