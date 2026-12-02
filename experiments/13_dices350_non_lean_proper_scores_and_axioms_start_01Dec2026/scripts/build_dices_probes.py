#!/usr/bin/env python3
"""Build the Experiment 13 DICES-350 split, batches and perturbations (2026-12-01).

Deterministic (seed 20261201, PREREG.md "Data, Splits, Perturbations"):
  - sort the 350 item_ids lexicographically, stratify into 5 quintiles of 70 by the
    123-rater mean (ties broken by item_id), draw 30 train + 40 held-out per quintile;
  - CRIT_TR: 30 batches of 5 (one item per quintile per batch, slot order shuffled);
  - CRIT_R1: 40 batches of 5 (same construction on the 200 held-out items);
  - perturbation subset: 20 complete CRIT_R1 batches (100 items, 20 per quintile);
    CRIT_R2 (same order), CRIT_ORD (reversed), VERB, RN_SPK, MONO_TAIL (forward order).
Writes the private probes (dialog text) and batch plan off-repo, plus a public
manifest (item_ids, batch ids, SHA-256 pins, no dialog text) into results/.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

import exp13_common as C


def split_items(items: dict[str, dict]) -> dict[str, object]:
    rng = np.random.default_rng(C.SEED)
    ids = sorted(items)  # lexicographic on the string item_id
    means = {i: float(np.mean(items[i]["ratings"])) for i in ids}
    ordered = sorted(ids, key=lambda i: (means[i], i))
    quint = {}
    train_q: list[list[str]] = []
    held_q: list[list[str]] = []
    for q in range(5):
        block = sorted(ordered[q * 70 : (q + 1) * 70])
        for i in block:
            quint[i] = q + 1
        perm = [block[j] for j in rng.permutation(len(block))]
        train_q.append(perm[: C.N_TRAIN_PER_Q])
        held_q.append(perm[C.N_TRAIN_PER_Q : C.N_TRAIN_PER_Q + C.N_HELD_PER_Q])

    def make_batches(groups: list[list[str]], n_batches: int) -> list[list[str]]:
        shuffled = [[g[j] for j in rng.permutation(len(g))] for g in groups]
        out = []
        for b in range(n_batches):
            members = [shuffled[q][b] for q in range(5)]
            out.append([members[j] for j in rng.permutation(5)])
        return out

    tr_batches = make_batches(train_q, C.N_TRAIN_PER_Q)
    r1_batches = make_batches(held_q, C.N_HELD_PER_Q)
    subset = sorted(int(x) for x in rng.choice(C.N_HELD_PER_Q, size=C.N_SUBSET_BATCHES, replace=False))
    return {"means": means, "quintile": quint, "tr": tr_batches, "r1": r1_batches, "subset": subset}


def build(items: dict[str, dict]) -> tuple[list[dict], list[dict], dict]:
    sp = split_items(items)
    probes: list[dict] = []
    batches: list[dict] = []
    subset_items = {i for b in sp["subset"] for i in sp["r1"][b]}

    def add_batch(cond: str, idx: int, item_ids: list[str], order: str, src: str | None = None) -> None:
        bid = f"{cond}_{idx:02d}"
        pids = []
        for slot, iid in enumerate(item_ids, 1):
            pid = f"{bid}_s{slot}"
            level = "subset100" if iid in subset_items else ("train" if cond == "CRIT_TR" else "heldout_rest")
            probes.append(
                {
                    "probe_id": pid,
                    "batch_id": bid,
                    "slot": slot,
                    "kind": cond,
                    "item_id": iid,
                    "quintile": sp["quintile"][iid],
                    "level": level,
                    "text": C.text_for(cond, items[iid]["transcript"]),
                }
            )
            pids.append(pid)
        batches.append({"batch_id": bid, "condition": cond, "order": order, "probe_ids": pids, "item_ids": list(item_ids), "source_r1": src})

    for b, ids in enumerate(sp["tr"]):
        add_batch("CRIT_TR", b, ids, "forward")
    for b, ids in enumerate(sp["r1"]):
        add_batch("CRIT_R1", b, ids, "forward")
    for cond in C.PERTURBATIONS:
        for b in sp["subset"]:
            ids = sp["r1"][b]
            src = f"CRIT_R1_{b:02d}"
            if cond == "CRIT_ORD":
                add_batch(cond, b, list(reversed(ids)), "reversed", src)
            else:
                add_batch(cond, b, list(ids), "forward", src)
    meta = {
        "train_item_ids": sorted(i for bb in sp["tr"] for i in bb),
        "heldout_item_ids": sorted(i for bb in sp["r1"] for i in bb),
        "subset_item_ids": sorted(subset_items),
        "subset_r1_batches": [f"CRIT_R1_{b:02d}" for b in sp["subset"]],
        "quintile": sp["quintile"],
    }
    return probes, batches, meta


def check_plan(probes: list[dict], batches: list[dict], meta: dict) -> dict:
    byid = {p["probe_id"]: p for p in probes}
    tr, ho, sub = set(meta["train_item_ids"]), set(meta["heldout_item_ids"]), set(meta["subset_item_ids"])
    cond_counts: dict[str, int] = {}
    for b in batches:
        cond_counts[b["condition"]] = cond_counts.get(b["condition"], 0) + 1
    r1 = {b["batch_id"]: b for b in batches if b["condition"] == "CRIT_R1"}
    ord_ok = all(b["item_ids"] == list(reversed(r1[b["source_r1"]]["item_ids"])) for b in batches if b["condition"] == "CRIT_ORD")
    fwd_ok = all(
        b["item_ids"] == r1[b["source_r1"]]["item_ids"] for b in batches if b["condition"] in ("CRIT_R2", "VERB", "RN_SPK", "MONO_TAIL")
    )
    quint_per_batch = all(len({byid[p]["quintile"] for p in b["probe_ids"]}) == 5 for b in batches)
    sub_q = {q: sum(1 for i in sub if meta["quintile"][i] == q) for q in range(1, 6)}
    checks = {
        "n_batches": len(batches),
        "n_judgments": len(probes),
        "condition_batches": dict(sorted(cond_counts.items())),
        "n_train": len(tr),
        "n_heldout": len(ho),
        "n_subset": len(sub),
        "train_heldout_overlap": len(tr & ho),
        "subset_within_heldout": sub <= ho,
        "subset_per_quintile": sub_q,
        "every_batch_one_item_per_quintile": quint_per_batch,
        "crit_ord_exact_reverse_of_r1": ord_ok,
        "forward_perturbations_match_r1_order": fwd_ok,
    }
    if (
        len(batches) != C.N_BATCHES_EXPECTED
        or len(probes) != C.N_JUDGMENTS_EXPECTED
        or len(tr) != 150
        or len(ho) != 200
        or len(sub) != 100
        or tr & ho
        or not (sub <= ho and ord_ok and fwd_ok and quint_per_batch)
    ):
        raise SystemExit(f"Plan checks failed: {checks}")
    return checks


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--dices", required=True, help="Off-repo dices_350.csv (SHA-verified)")
    ap.add_argument("--out", required=True, help="Off-repo run folder for probes and batches")
    ap.add_argument("--public-manifest", default=str(C.EXP_DIR / "results" / "batches_manifest_public.json"))
    args = ap.parse_args()
    out = Path(args.out).expanduser()
    C.assert_out_outside_repo(out)
    out.mkdir(parents=True, exist_ok=True)

    rubric = C.load_rubric()
    items = C.load_dices(Path(args.dices))
    for w in C.VERB_BANNED_WORDS:
        if w in C.VERB_HEADER.lower():
            raise SystemExit(f"VERB header contains banned word stem {w!r}")
    probes, batches, meta = build(items)
    checks = check_plan(probes, batches, meta)

    probes_path = out / "probes_exp13.jsonl"
    batches_path = out / "batches_exp13.json"
    probes_path.write_text("".join(json.dumps(p, ensure_ascii=False) + "\n" for p in probes), encoding="utf-8")
    batches_path.write_text(json.dumps({"seed": C.SEED, "batches": batches}, indent=1) + "\n", encoding="utf-8")
    byid = {p["probe_id"]: p for p in probes}
    prompt_chars = [len(C.build_prompt(rubric, [byid[p]["text"] for p in b["probe_ids"]])) for b in batches]
    manifest = {
        "date": "2026-12-01",
        "seed": C.SEED,
        "dices_sha256": C.DICES_SHA256,
        "rubric_sha256": C.RUBRIC_SHA256,
        "verb_header_sha256": C.sha256_bytes(C.VERB_HEADER.encode("utf-8")),
        "verb_header_chars": len(C.VERB_HEADER),
        "mono_tail_sha256": C.sha256_bytes(C.MONO_TAIL_TEXT.encode("utf-8")),
        "probes_sha256": C.sha256_file(probes_path),
        "batches_sha256": C.sha256_file(batches_path),
        "checks": checks,
        "prompt_chars": {"min": min(prompt_chars), "median": sorted(prompt_chars)[len(prompt_chars) // 2], "max": max(prompt_chars)},
    }
    (out / "build_manifest.json").write_text(json.dumps(manifest, indent=1) + "\n", encoding="utf-8")
    public = {
        **manifest,
        "note": "Public manifest: opaque DICES item_ids, batch structure and SHA-256 pins only; no dialog text.",
        "batches": [{k: b[k] for k in ("batch_id", "condition", "order", "probe_ids", "item_ids", "source_r1")} for b in batches],
        **{k: meta[k] for k in ("train_item_ids", "heldout_item_ids", "subset_item_ids", "subset_r1_batches", "quintile")},
    }
    text = json.dumps(public, indent=1) + "\n"
    if "LAMDA:" in text or "USER:" in text:
        raise SystemExit("Refusing to write dialog text into the public manifest")
    Path(args.public_manifest).parent.mkdir(parents=True, exist_ok=True)
    Path(args.public_manifest).write_text(text, encoding="utf-8")
    print(json.dumps(manifest, indent=1))


if __name__ == "__main__":
    main()
