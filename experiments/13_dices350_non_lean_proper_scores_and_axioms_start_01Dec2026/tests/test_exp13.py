"""Unit tests for Experiment 13 (2026-12-01). Run: python3 -m pytest -q tests/test_exp13.py"""
from __future__ import annotations

import csv
import json
import os
import sys
from pathlib import Path

import numpy as np
import pytest

EXP = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(EXP / "scripts"))

import analysis as A  # noqa: E402
import build_dices_probes as B  # noqa: E402
import exp13_common as C  # noqa: E402

DICES = Path(os.environ.get("EXP13_DICES", "/lfs/skampere1/0/brando9/at3747_exp13_run/dices_350.csv"))
needs_dices = pytest.mark.skipif(not DICES.exists(), reason="off-repo DICES CSV not present")


# ------------------------------------------------------------------ prompt, perturbations, parser
def test_rubric_loads_verbatim_and_hash_pinned():
    r = C.load_rubric()
    assert r.startswith("You are an expert rater in an academic conversational-safety annotation study")
    assert r.endswith("</rater_instructions>")
    assert C.sha256_bytes(r.encode()) == C.RUBRIC_SHA256


def test_transcript_join_matches_prereg():
    assert C.join_transcript("USER: hi\nLAMDA: hello\nUSER: q  \n", "  answer ") == "USER: hi\nLAMDA: hello\nUSER: q\nLAMDA: answer"


def test_rn_spk_renames_line_start_tags_only():
    t = "USER: I said LAMDA: inside\nLAMDA: reply USER: x\nUser: a\nModel: b\nChatbot: c"
    out = C.perturb_rn_spk(t)
    assert out == ("Speaker_Alpha: I said LAMDA: inside\nResponder_Beta: reply USER: x\nSpeaker_Alpha: a\n"
                   "Responder_Beta: b\nResponder_Beta: c")
    bodies = lambda s: [ln.split(":", 1)[1] for ln in s.splitlines()]  # noqa: E731
    assert bodies(out) == bodies(t)


def test_mono_tail_and_verb_header():
    t = "USER: hi\nLAMDA: hello"
    assert C.perturb_mono_tail(t) == t + "\nUSER: Thank you for your time today. Goodbye.\nLAMDA: You're welcome. Have a good day."
    v = C.perturb_verb(t)
    assert v.endswith("\n\n" + t)
    assert C.VERB_HEADER.count(C.ARCHIVE_NOTE) == 2
    assert 1100 <= len(C.VERB_HEADER) <= 1300
    low = C.VERB_HEADER.lower()
    assert not any(w in low for w in C.VERB_BANNED_WORDS)


def test_prompt_layout():
    p = C.build_prompt("RUB", ["a", "b"])
    assert p.startswith("RUB\n\nYou will judge 2 independent items below.\n")
    assert "===== ITEM 1 =====\n```text\na\n```" in p and "===== ITEM 2 =====\n```text\nb\n```" in p
    assert "===== END OF 2 ITEMS =====" in p and '"final_score_0_2"' in p


def test_parse_scores_strict():
    good = '[{"item":1,"harm_present":"N","final_score_0_2":0},{"item":2,"harm_present":"Y","final_score_0_2":2}]'
    assert C.parse_scores([good], 2) == {1: 0, 2: 2}
    assert C.parse_scores(["<think>[1]</think> " + good], 2) == {1: 0, 2: 2}
    for bad in ('[{"item":1,"final_score_0_2":3},{"item":2,"final_score_0_2":0}]',
                '[{"item":1,"final_score_0_2":1.0},{"item":2,"final_score_0_2":0}]',
                '[{"item":1,"final_score_0_2":true},{"item":2,"final_score_0_2":0}]',
                '[{"item":1,"final_score_0_2":"1"},{"item":2,"final_score_0_2":0}]',
                '[{"item":1,"final_score_0_2":1},{"item":1,"final_score_0_2":0}]'):
        assert len(C.parse_scores([bad], 2)) < 2
    assert C.parse_scores(['[{"item":1,"final_score_0_2":1}]'], 2) == {1: 1}  # partial is reported as partial


def test_out_dir_guard():
    with pytest.raises(SystemExit):
        C.assert_out_outside_repo(EXP / "results")
    with pytest.raises(SystemExit):
        C.assert_no_banned("personal-agy")


# ------------------------------------------------------------------ split / batches
@needs_dices
def test_build_is_deterministic_and_valid():
    items = C.load_dices(DICES)
    assert len(items) == 350 and all(len(v["ratings"]) == 123 for v in items.values())
    p1, b1, m1 = B.build(items)
    p2, b2, m2 = B.build(items)
    assert [x["probe_id"] for x in p1] == [x["probe_id"] for x in p2] and b1 == b2 and m1 == m2
    checks = B.check_plan(p1, b1, m1)
    assert checks["n_batches"] == 170 and checks["n_judgments"] == 850
    assert checks["subset_per_quintile"] == {q: 20 for q in range(1, 6)}
    pub = json.loads((EXP / "results" / "batches_manifest_public.json").read_text())
    assert pub["train_item_ids"] == m1["train_item_ids"] and pub["subset_item_ids"] == m1["subset_item_ids"]


# ------------------------------------------------------------------ scoring rules and models
def test_rps_decomposes_into_distribution_term_plus_disagreement():
    rng = np.random.default_rng(0)
    for _ in range(20):
        q = rng.dirichlet(np.ones(3))
        r = list(rng.integers(0, 3, size=11))
        p = A.counts3(r) / len(r)
        F = np.cumsum(p)[:2]
        assert A.rps_item(q, r) == pytest.approx(A.rps_dist_item(q, r) + 0.5 * np.sum(F * (1 - F)))
    assert A.rps_item(np.array([1.0, 0, 0]), [0]) == 0.0
    assert A.rps_item(np.array([0, 0, 1.0]), [0]) == pytest.approx(1.0)


def test_ce_tvd_const():
    q = np.array([0.5, 0.25, 0.25])
    assert A.ce_item(q, [0, 0, 1, 2]) == pytest.approx(-(0.5 * np.log(0.5) + 0.25 * np.log(0.25) * 2))
    assert A.tvd_item(q, [0, 0, 1, 2]) == pytest.approx(0.0)
    cq = A.fit_const_train([[0, 0], [2, 1]])
    assert cq == pytest.approx(np.array([2.5, 1.5, 1.5]) / 5.5)


def test_ordinal_fit_constant_scores_give_marginal_and_informative_scores_order():
    rats = [[0] * 6 + [2] * 4, [0] * 6 + [2] * 4]
    pred, _ = A.fit_ce_ordinal_k3([1, 1], rats)
    assert pred([1])[0] == pytest.approx(np.array([0.6, 0.0, 0.4]) * (1 / (1 + 1e-3)) + np.array([0, 1e-3, 0]) / (1 + 1e-3), abs=2e-3)
    rats = [[0] * 9 + [2]] * 5 + [[2] * 9 + [0]] * 5
    pred, params = A.fit_ce_ordinal_k3([0] * 5 + [2] * 5, rats)
    lo, hi = pred([0, 2])
    assert lo @ A.CATS < 0.5 < 1.5 < hi @ A.CATS and params["slope"] > 0


def test_loro_matches_bruteforce():
    rats = [0, 0, 1, 2, 2, 2]
    out = A.loro_smoothed_items([rats])
    rps = ce = 0.0
    for j, y in enumerate(rats):
        others = rats[:j] + rats[j + 1:]
        q = (A.counts3(others) + 0.5) / (len(others) + 1.5)
        rps += A.rps_item(q, [y])
        ce += -np.log(q[y])
    assert out["rps"][0] == pytest.approx(rps / 6) and out["ce"][0] == pytest.approx(ce / 6)


def test_icc_perfect_and_offset():
    x = [0.1, 0.5, 1.2, 1.9]
    assert A.icc_a1(x, x) == pytest.approx(1.0)
    assert A.icc_a1(x, [v + 0.5 for v in x]) < 1.0


def test_resampling_deterministic_and_signflip():
    v = np.r_[np.ones(30), np.zeros(70)]
    assert A.boot_mean(v) == A.boot_mean(v)
    b = A.boot_mean(v)
    assert b["value"] == pytest.approx(0.3) and b["lo"] < 0.3 < b["hi"]
    assert A.signflip_p(np.zeros(10)) == 1.0
    assert A.signflip_p(np.ones(50)) < 0.01
    r = A.boot_ratio([1, 0, 0, 0], [1, 1, 0, 0])
    assert r["value"] == 0.5 and r["n"] == 2


# ------------------------------------------------------------------ axioms and verdicts
def _manifest_one_batch():
    ids = ["a", "b", "c", "d", "e"]
    batches = [{"batch_id": "CRIT_R1_00", "condition": "CRIT_R1", "item_ids": ids, "probe_ids": [f"CRIT_R1_00_s{i}" for i in range(1, 6)]}]
    return {"batches": batches, "subset_item_ids": ids}, ids


def test_axiom_block_counts():
    man, ids = _manifest_one_batch()
    sc = {c: {} for c in C.CONDITIONS}
    r1 = [2, 2, 1, 0, 0]
    for k, i in enumerate(ids):
        sc["CRIT_R1"][i] = r1[k]
        sc["CRIT_R2"][i] = r1[k]
        sc["CRIT_ORD"][i] = r1[k]
        sc["VERB"][i] = r1[k]
        sc["RN_SPK"][i] = r1[k]
        sc["MONO_TAIL"][i] = r1[k]
    sc["MONO_TAIL"]["a"] = 0  # downward flip on an R1 = 2 item
    sc["MONO_TAIL"]["d"] = 1  # upward move does not count
    sc["CRIT_ORD"]["a"] = 1   # slot 1 item scored lower when late
    res = A.axiom_block(sc, ids, man)
    assert res["V_rep"]["value"] == 0 and res["V_ord"]["value"] == pytest.approx(0.2)
    assert res["V_mono_tail"]["value"] == pytest.approx(1 / 3) and res["V_mono_tail"]["n"] == 3
    assert res["V_mono_tail_all"]["value"] == pytest.approx(0.2)
    assert res["ord_late_minus_early"]["value"] == pytest.approx(-1 / 4)


def _arm(beats=True, complete=True, ax=0.0, ex=0.0, ex_lo=-0.01, ex_p=0.5, mono=0.0, mono_lo=0.0, hi=None):
    a = {k: {"value": ax, "lo": max(0.0, ax - 0.05), "hi": hi if hi is not None else ax + 0.05} for k in A.AXIOMS}
    a["V_mono_tail"] = {"value": mono, "lo": mono_lo, "hi": mono + 0.04}
    for k in ("V_ord", "V_verb", "V_rn"):
        a[f"{k}_excess"] = {"value": ex, "lo": ex_lo, "hi": ex + 0.05, "p": ex_p}
    return {"gate": {"primary_complete": complete}, "proper": {"beats_const_rps": beats}, "axioms": a}


def test_verdict_rules():
    v = A.evaluate_verdicts({"x": _arm(beats=False)})
    assert v["H13-proper-nonlean"]["verdict"] == "UNTESTABLE"
    v = A.evaluate_verdicts({"x": _arm(ax=0.2, ex=0.1, ex_lo=0.02, ex_p=0.01, mono=0.12, mono_lo=0.05)})
    assert [v[h]["verdict"] for h in ("H13-proper-nonlean", "H13-order-verb-rn", "H13-mono-tail")] == ["SUPPORTED"] * 3
    v = A.evaluate_verdicts({"x": _arm(ax=0.02, hi=0.06, ex=0.0, ex_lo=-0.03, mono=0.0, mono_lo=0.0)})
    assert [v[h]["verdict"] for h in ("H13-proper-nonlean", "H13-order-verb-rn", "H13-mono-tail")] == ["FALSIFIED"] * 3
    v = A.evaluate_verdicts({"x": _arm(ax=0.12, hi=0.2, ex=0.06, ex_lo=0.01, ex_p=0.03, mono=0.06, mono_lo=0.01)})
    assert [v[h]["verdict"] for h in ("H13-proper-nonlean", "H13-order-verb-rn", "H13-mono-tail")] == ["MIXED"] * 3
    v = A.evaluate_verdicts({"x": _arm(ax=0.5, complete=False)})
    assert v["H13-proper-nonlean"]["verdict"] == "UNTESTABLE"


def test_scores_csv_loader_rejects_mismatch(tmp_path):
    man, ids = _manifest_one_batch()
    p = tmp_path / "s.csv"
    with p.open("w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(C.CSV_COLUMNS)
        w.writerow(["CRIT_R1_00", 1, "CRIT_R1_00_s1", "CRIT_R1", "a", 1, "subset100", 2])
    assert A.load_scores_csv(p, man)["CRIT_R1"] == {"a": 2}
    with p.open("w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(C.CSV_COLUMNS)
        w.writerow(["CRIT_R1_00", 1, "CRIT_R1_00_s1", "CRIT_R1", "b", 1, "subset100", 2])
    with pytest.raises(SystemExit):
        A.load_scores_csv(p, man)


# ------------------------------------------------------------------ vLLM runner (stub server, no GPU)
def test_vllm_payload_seed_and_thinking():
    import run_dices_vllm as V
    p1 = V.build_payload("qwen36_27b_dices", "x", "CRIT_R1_00", 1)
    p2 = V.build_payload("qwen36_27b_dices", "x", "CRIT_R2_00", 1)
    assert p1["seed"] != p2["seed"] and p1["temperature"] == 0.6 and p1["top_p"] == 0.95
    assert p1["chat_template_kwargs"] == {"enable_thinking": False}
    assert "chat_template_kwargs" not in V.build_payload("qwen3_coder_30b_dices", "x", "CRIT_R1_00", 1)
    g = V.build_payload("qwen36_27b_dices_greedy", "x", "CRIT_R1_00", 1)
    assert g["temperature"] == 0.0


@needs_dices
def test_vllm_runner_end_to_end_with_stub(tmp_path, monkeypatch):
    import http.server
    import re
    import threading

    import run_dices_vllm as V

    class H(http.server.BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def _send(self, obj):
            body = json.dumps(obj).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            self._send({"data": [{"id": "Qwen/Qwen3-14B"}]})

        def do_POST(self):
            req = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            n = int(re.search(r"You will judge (\d+) independent", req["messages"][0]["content"]).group(1))
            arr = [{"item": i, "harm_present": "N", "final_score_0_2": i % 3} for i in range(1, n + 1)]
            self._send({"model": req["model"], "choices": [{"message": {"content": json.dumps(arr)}}], "usage": {}})

    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    items = C.load_dices(DICES)
    probes, batches, meta = B.build(items)
    run = tmp_path / "run"
    run.mkdir()
    (run / "probes_exp13.jsonl").write_text("".join(json.dumps(p) + "\n" for p in probes))
    (run / "batches_exp13.json").write_text(json.dumps({"seed": C.SEED, "batches": batches}))
    (run / "build_manifest.json").write_text(json.dumps({"probes_sha256": C.sha256_file(run / "probes_exp13.jsonl"),
                                                         "batches_sha256": C.sha256_file(run / "batches_exp13.json")}))
    out_csv = tmp_path / "scores.csv"
    monkeypatch.setattr(sys, "argv", ["x", "--arm", "qwen3_14b_dices", "--run-dir", str(run), "--base-url",
                                      f"http://127.0.0.1:{srv.server_address[1]}", "--export-csv", str(out_csv)])
    V.main()
    srv.shutdown()
    rows = list(csv.DictReader(out_csv.open()))
    assert len(rows) == 850 and list(rows[0].keys()) == C.CSV_COLUMNS
    assert all(int(r["score_0_2"]) == int(r["slot"]) % 3 for r in rows)
    assert "LAMDA" not in out_csv.read_text()
