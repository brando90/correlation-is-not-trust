#!/usr/bin/env python3
"""Unit tests for Experiment 22 (2x2 Rubric x Aggregation factorial & unnamed-defect transfer)."""
from __future__ import annotations

import json
from pathlib import Path

EXP = Path(__file__).resolve().parents[1]
RES = EXP / "results"


def test_exp22_summary_and_rot0_parity():
    p = RES / "summary_exp22.json"
    assert p.is_file(), f"Missing {p}"
    d = json.loads(p.read_text(encoding="utf-8"))
    assert d["seed"] == 20261223
    for arm in ("astra_codex", "opus55_claude", "qwen36_27b"):
        m = d["models"][arm]
        assert m["rot0_parity"]["exact_1to1_parity"] is True
        assert m["rot0_parity"]["n_rows"] == 414
        for cname in ("H1_SINGLE", "ENTAIL_SINGLE_rot0", "ENTAIL_SINGLE_rot1", "ENTAIL_SINGLE_rot2", "ENTAIL_MED3"):
            assert cname in m["cells"]
            assert m["cells"][cname]["n_rows"] == 414
    assert (RES / "fig1_22a_rubric_vs_agg_2x2.png").is_file()


def test_missing_plan():
    import csv
    import sys
    from collections import Counter
    sys.path.insert(0, str(EXP/"scripts"))
    from complete_part_b import completion, MANIFEST
    v = json.loads(MANIFEST.read_text())
    add = completion(v)
    assert len(add)==26
    expected = Counter(pid for b in v["batches"] if b["condition"] in
                       {"CRIT_R1","CRIT_R2","CRIT_ORD","VERB_CRIT"} for pid in b["probe_ids"])
    expected.update(r["probe_id"] for r in v["probes"] if r["kind"] in {"RN_b","RN_d","ID1","BUG"})
    assert sum(expected.values()) == 279
    files = list(RES.glob("scores_*_unnamed_entail.csv"))
    assert len(files)==3
    for path in files:
        with path.open() as file:
            rows = list(csv.DictReader(file))
        old = {r["batch_id"] for r in rows}
        assert len(old)==40 and len(old | {b["batch_id"] for b in add})==66
        observed = Counter(r["probe_id"] for r in rows)
        observed.update(k for b in add for k in b["probe_ids"])
        assert observed==expected
    for r in v["probes"]:
        if r["kind"] in {"ID1","BUG","WEAK","OVERC","VAC"}:
            assert (r["ref_sha256"]==r["candidate_sha256"]) == (r["kind"]=="ID1")


def test_completion_render():
    import sys
    sys.path.insert(0, str(EXP/"scripts"))
    import build_exp22_batches as base
    from complete_part_b import MANIFEST, completion
    rubric = base.C14.load_rubrics()["ENTAIL_MED3"]
    v = json.loads(MANIFEST.read_text())
    probes = {r["probe_id"]: dict(r,py_source="test",reference="example",candidate="sample")
              for r in v["probes"]}
    for batch in completion(v):
        items = [probes[key] for key in batch["probe_ids"]]
        prompt = base.build_prompt_with_rubric(rubric,items)
        assert prompt.startswith(rubric) and prompt.count("===== ITEM ")==len(items)


def test_part_b_recovery_analysis(tmp_path, monkeypatch):
    import csv
    import shutil
    import pytest

    monkeypatch.syspath_prepend(str(EXP / "scripts"))
    import analyze_exp22 as analysis
    from complete_part_b import MANIFEST, completion

    monkeypatch.setattr(analysis, "OUT", tmp_path)
    monkeypatch.setattr(analysis, "B", 50)
    name = "scores_astra_codex_unnamed_entail.csv"
    shutil.copyfile(RES / name, tmp_path / name)
    observed = analysis.analyze_part_b("astra_codex")
    assert not observed["complete"] and observed["n_rows"] == 196
    assert observed["V_bug"]["n"] == 37 and "V_ord" not in observed and "V_rn" not in observed
    with (RES / name).open() as f:
        rows = list(csv.DictReader(f))
    reference = {r["task"]: int(r["score_0_5"]) for r in rows if r["kind"] == "ID1"}
    first = {r["item"]: int(r["score_0_5"]) for r in rows if r["batch_id"].startswith("CRIT_R1")}
    manifest = json.loads(MANIFEST.read_text())
    by_id = {r["probe_id"]: r for r in manifest["probes"]}
    sidecar = tmp_path / "scores_astra_codex_unnamed_entail_completion.csv"
    with sidecar.open("w") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys())
        writer.writeheader()
        for batch in completion(manifest):
            for slot, key in enumerate(batch["probe_ids"], 1):
                r = by_id[key]
                # Synthetic test fixture. Change every rename score, retain every order score.
                score = first[r["item"]] if r["kind"] == "CRIT_HO" else (reference[r["task"]] + 1) % 6
                writer.writerow(dict(batch_id=batch["batch_id"], slot=slot, probe_id=key,
                                     kind=r["kind"], task=r["task"], item=r["item"],
                                     level=r["level"] or 0, score_0_5=score))
    recovered = analysis.analyze_part_b("astra_codex")
    assert recovered["complete"] and recovered["n_rows"] == 279
    assert recovered["V_bug"] == observed["V_bug"]
    assert recovered["V_rn"]["n"] == 38 and recovered["V_rn"]["value"] == 1
    assert recovered["V_ord"]["n"] == 45 and recovered["V_ord"]["value"] == 0
    assert recovered["V_ord_minus_rep"]["value"] == -recovered["V_rep_crit"]["value"]
    with sidecar.open("a") as f:
        f.write(sidecar.read_text().splitlines()[1] + "\n")
    with pytest.raises(ValueError, match="duplicate"):
        analysis.analyze_part_b("astra_codex")


def test_part_b_partial_verdict(monkeypatch):
    monkeypatch.syspath_prepend(str(EXP / "scripts"))
    import analyze_exp22 as analysis

    saved = json.loads((RES / "summary_exp22.json").read_text())["part_b_unnamed_transfer"]
    assert analysis.part_b_verdict(saved) == "PENDING"
    assert analysis.part_b_verdict({k: dict(v, complete=True) for k,v in saved.items()}) == "SUPPORTED"
    clean = {k: {"value": 0, "ci_lo": 0, "n": n}
             for k, n in (("V_bug", 37), ("V_rn", 38), ("V_ord", 45), ("V_verb_crit", 45))}
    clean["complete"] = True
    partial = {"complete": False, "V_bug": clean["V_bug"]}
    assert analysis.part_b_verdict({"a": partial, "b": clean}) == "PENDING"
    assert analysis.part_b_verdict({"a": clean, "b": clean}) == "FALSIFIED"
