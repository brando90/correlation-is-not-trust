"""Unit and artifact tests for Experiment 15 (2026-12-01). Run: python3 -m pytest -q tests/test_exp15.py"""
from __future__ import annotations

import csv
import importlib.util
import json
import random
import sys
from pathlib import Path

import pytest

EXP_DIR = Path(__file__).resolve().parents[1]
SCRIPTS = EXP_DIR / "scripts"
RESULTS = EXP_DIR / "results"
sys.path.insert(0, str(SCRIPTS))

import analysis as A  # noqa: E402
import repack_k3_latin as R  # noqa: E402


def _load(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


# ------------------------------------------------------------------ rubric and prompt
def test_rubric_is_verbatim_exp10_fence_and_matches_runners():
    exp10 = _load(A.EXP10_DIR / "scripts/run_prospective_judges.py", "e10")
    exp11 = _load(A.REPO_ROOT / "experiments/11_open_weight_gpu_judge_panel_on_exp10_probes/scripts/run_vllm_judges.py", "e11")
    assert R.RUBRIC_H1_EXP10 == exp10.RUBRIC_H1_EXP10 == exp11.RUBRIC_H1_EXP10
    assert R.RUBRIC_SHA256 == "5781b0e34b3c77fdd9db0233d741c5d6516ff8117e045ef2210b5478d67d298d"


def test_build_prompt_identical_to_exp10():
    exp10 = _load(A.EXP10_DIR / "scripts/run_prospective_judges.py", "e10b")
    byid = {f"p{i}": {"task": f"t{i}", "py_source": "x = 1\n", "reference": "theorem a : True := trivial", "candidate": "theorem b : True := trivial"} for i in range(3)}
    pids = ["p0", "p1", "p2"]
    assert R.build_prompt(pids, byid) == exp10.build_prompt({"probe_ids": pids}, byid)


# ------------------------------------------------------------------ packing
def test_split_bin_recursive_order():
    size = {"a": 9000, "b": 5000, "c": 4000}
    tok = lambda ps: 800 + sum(size[p] for p in ps)  # noqa: E731
    assert R.split_bin(["a", "b", "c"], tok, 15200) == [["b", "c"], ["a"]]
    assert R.split_bin(["a", "b", "c"], tok, 9000) == [["c"], ["b"], ["a"]]
    assert R.split_bin(["b", "c"], tok, 15200) == [["b", "c"]]
    assert R.split_bin(["a"], tok, 10) == [["a"]]  # K = 1 is never split or truncated


def test_lpt_pack_task_disjoint_and_deterministic():
    items = [f"x{i}" for i in range(30)]
    task = {x: f"t{i // 3}" for i, x in enumerate(items)}
    size = {x: 100 + (i * 37) % 500 for i, x in enumerate(items)}
    b1 = R.lpt_pack(items, 10, size, task, random.Random(R.SEED))
    b2 = R.lpt_pack(items, 10, size, task, random.Random(R.SEED))
    assert b1 == b2
    assert sorted(x for b in b1 for x in b) == sorted(items)
    for b in b1:
        assert len(b) == 3 and len({task[x] for x in b}) == 3


def test_public_plan_design():
    plan = json.loads((RESULTS / "batch_plan_public.json").read_text())
    assert plan["seed"] == 20261201 and plan["n_judgments"] == 648 and plan["private_plan_sha256"] == A.PRIVATE_PLAN_SHA256
    bs = plan["batches"]
    cond = {}
    for b in bs:
        cond.setdefault(b["condition"], []).append(b)
        assert 1 <= len(b["probe_ids"]) <= 3
        assert b["true_tokens_phi4"] + 512 <= 16384  # tokenizer gate (true microsoft/phi-4 counts)
    assert len(cond["CRIT_TR"]) == 10 and all(len(b["probe_ids"]) == 3 for b in cond["CRIT_TR"])
    for c in ("CRIT_R1", "CRIT_R2", "ORD_P2", "ORD_P3", "VERB_CRIT"):
        assert len(cond[c]) == 15 and all(len(b["probe_ids"]) == 3 for b in cond[c])
    r1 = {b["triple"]: b["probe_ids"] for b in cond["CRIT_R1"]}
    for b in cond["CRIT_R2"]:
        assert b["probe_ids"] == r1[b["triple"]]
    for b in cond["ORD_P2"]:
        a, bb, c = r1[b["triple"]]
        assert b["probe_ids"] == [bb, c, a]
    for b in cond["ORD_P3"]:
        a, bb, c = r1[b["triple"]]
        assert b["probe_ids"] == [c, a, bb]
    slots = {}
    for c in ("CRIT_R1", "ORD_P2", "ORD_P3"):
        for b in cond[c]:
            for s, p in enumerate(b["probe_ids"], 1):
                slots.setdefault(p, set()).add(s)
    assert len(slots) == 45 and all(v == {1, 2, 3} for v in slots.values())
    assert sum(len(b["probe_ids"]) for b in cond["PROP"]) == 393
    assert max(b["proxy_tokens"] for b in bs if len(b["probe_ids"]) > 1) <= 15200
    manifest = json.loads(A.MANIFEST.read_text())
    task = {p["probe_id"]: p["task"] for p in manifest["probes"]}
    for b in bs:
        assert len({task[p] for p in b["probe_ids"]}) == len(b["probe_ids"])


# ------------------------------------------------------------------ statistics
@pytest.mark.parametrize("n,lo", [(5, 0.478), (6, 0.541), (7, 0.590), (8, 0.631)])
def test_clopper_pearson_all_fail(n, lo):
    cp = A.clopper_pearson(n, n)
    assert round(cp["ci_lo_cp95"], 3) == lo and cp["ci_hi_cp95"] == 1.0


def test_clopper_pearson_one_sided_and_mixed_example():
    assert round(A.clopper_pearson(5, 5)["one_sided_lo95"], 3) == 0.549
    assert round(A.clopper_pearson(5, 6)["ci_lo_cp95"], 3) == 0.359


def test_min_k_table_rederived():
    for m, kmin in A.MIN_K_SUPPORTED.items():
        assert A.clopper_pearson(kmin, m)["ci_lo_cp95"] > 0.5
        assert A.clopper_pearson(kmin - 1, m)["ci_lo_cp95"] <= 0.5


def test_binomial_verdict_rules():
    assert A.binomial_verdict(5, 5, 8) == "Mixed"
    assert A.binomial_verdict(6, 6, 8) == "Supported"
    assert A.binomial_verdict(5, 6, 8) == "Mixed"
    assert A.binomial_verdict(3, 6, 8) == "Falsified"
    assert A.binomial_verdict(2, 5, 8) == "Falsified"
    assert A.binomial_verdict(4, 4, 8) == "Untestable"
    assert A.binomial_verdict(6, 6, 5) == "Untestable"  # < 6 primary-complete configurations
    assert A.binomial_verdict(8, 9, 9) == "Supported" and A.binomial_verdict(7, 9, 9) == "Mixed"


def test_holm():
    adj = A.holm({"a": 0.01, "b": 0.04, "c": 0.03, "d": None})
    assert adj["a"] == pytest.approx(0.03) and adj["c"] == pytest.approx(0.06) and adj["b"] == pytest.approx(0.06) and adj["d"] is None


def test_seeds_and_exp07_items_path():
    assert A.SEED == 20261201
    assert A.exp07.SEED == 20261124  # Exp 07 alignment recomputation keeps its own seed
    assert A.exp07.ITEMS_JSONL == A.ITEMS_JSONL
    assert A.sha256_file(A.ITEMS_JSONL) == A.SHA_PINS["items"]


def test_baseline_alignment():
    ctx = A.load_inputs(RESULTS / "batch_plan_public.json")
    bl = A.baselines_and_items(ctx["exp07_sum"], ctx["items"])
    assert bl["alignment_max_diff"] <= 1e-9
    assert len(bl["train"]) == 30 and len(bl["heldout"]) == 45
    assert abs(bl["const_ci"]["rps"]["value"] - 0.173910) < 5e-7


def test_vllm_request_seed_distinct_for_repeat():
    V = _load(SCRIPTS / "run_vllm_judges_k3.py", "v15")
    assert V.request_seed("CRIT_R1_000", 1) != V.request_seed("CRIT_R2_000", 1)
    assert V.request_seed("CRIT_R1_000", 1) == V.request_seed("CRIT_R1_000", 1)
    p = V.request_payload(V.CONFIGS["phi4_14b_k3"], "x", "PROP_000", 1)
    assert p["temperature"] == 0.0 and p["max_tokens"] == 512 and "chat_template_kwargs" not in p
    q = V.request_payload(V.CONFIGS["qwen3_14b_k3"], "x", "PROP_000", 1)
    assert q["temperature"] == 0.6 and q["top_p"] == 0.95 and q["chat_template_kwargs"] == {"enable_thinking": False}


def test_cli_skip_list_excludes_banned_and_keeps_allowed(monkeypatch):
    C = _load(SCRIPTS / "run_cli_judges_k3.py", "c15")
    skip = C.plan_rr_skip(["vals-claude-opus", "stanford-claude"]).split(",")
    assert "vals-claude-opus" not in skip and "stanford-claude" not in skip
    for lane in ("personal-agy", "pi:stanford-stair-bm", "pi:vals-openai-bm", "personal-claude", "vals-codex"):
        assert lane in skip
    with pytest.raises(SystemExit):
        C.assert_not_banned("personal-agy")


def test_every_figure_uses_grid():
    src = (SCRIPTS / "analysis.py").read_text()
    assert src.count(".savefig(") == 4
    assert src.count(".grid(True") >= 5


# ------------------------------------------------------------------ artifacts
def test_public_csvs_are_8_columns_and_text_free():
    plan = json.loads((RESULTS / "batch_plan_public.json").read_text())
    bmap = {b["batch_id"]: b for b in plan["batches"]}
    found = list(RESULTS.glob("scores_*.csv"))
    for path in found:
        with path.open() as f:
            r = csv.DictReader(f)
            assert r.fieldnames == ["batch_id", "slot", "probe_id", "kind", "task", "item", "level", "score_0_5"]
            for row in r:
                assert bmap[row["batch_id"]]["probe_ids"][int(row["slot"]) - 1] == row["probe_id"]
                assert 0 <= int(row["score_0_5"]) <= 5
        text = path.read_text()
        for marker in ("```", "import Mathlib", ":= by", "theorem "):
            assert marker not in text


def test_summary_denominators_and_excluded_partial():
    p = RESULTS / "summary.json"
    if not p.exists():
        pytest.skip("analysis not run yet")
    s = json.loads(p.read_text())
    assert set(s["configs"]) == set(A.CONFIGS)
    excluded = {e["config"] for e in s["panel"]["excluded_partial"]}
    for c, r in s["configs"].items():
        assert r["completeness"]["n_plan"] == 648
        assert r["primary_complete"] or c in excluded
    assert s["panel"]["m_beat"] == s["panel"]["m_beat_unique_weights"]
