#!/usr/bin/env python3
"""Unit tests for Experiment 11 (runner, checkpoints, analysis cuts). No GPU and no private probes."""
from __future__ import annotations

import csv
import hashlib
import importlib.util
import json
import sys
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from unittest import mock

import numpy as np

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
EXP10_RUNNER = (
    Path(__file__).resolve().parents[2]
    / "10_prospective_zero_exposure_multi_property_and_order_invariance"
    / "scripts"
    / "run_prospective_judges.py"
)
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

import analysis as exp11  # noqa: E402
import run_vllm_judges as runner  # noqa: E402

CANARY = "PRIVATE_LEAN_CANARY_do_not_commit"
FROZEN_PROBES = "7953f3ee7b850a2565e4b168badd27572eccddeb22310b56fecc621f8b5b11b6"
FROZEN_BATCHES = "ea609ef6b02e07c396671ec90e043b8a35fd2c2dae0af69a5d69896086352070"


def _judgments(n: int, score_for=None) -> list[dict[str, object]]:
    rows = []
    for item in range(1, n + 1):
        score = item % 6 if score_for is None else score_for(item)
        rows.append(
            {
                "item": item,
                "A": "Y",
                "B": "N",
                "C": "N",
                "D": "none",
                "final_score_0_5": score,
            }
        )
    return rows


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def do_POST(self) -> None:  # noqa: N802
        length = int(self.headers.get("Content-Length", "0"))
        body = json.loads(self.rfile.read(length).decode("utf-8"))
        server = self.server
        with server.lock:
            server.calls += 1
            fail = server.fail_remaining > 0
            if fail:
                server.fail_remaining -= 1
            server.last_payload = body
        prompt = body["messages"][0]["content"]
        n_items = prompt.count("===== ITEM ")
        if fail:
            content = "not json"
        elif server.mode == "fenced":
            content = "```json\n" + json.dumps(_judgments(n_items)) + "\n```"
        elif server.mode == "think":
            decoy = json.dumps([{"item": 1, "A": "Y", "B": "Y", "C": "Y", "D": "dominates", "final_score_0_5": 0}])
            content = f"<think>draft {decoy}</think>\n" + json.dumps(_judgments(n_items))
        else:
            content = json.dumps(_judgments(n_items))
        payload = json.dumps({"choices": [{"message": {"content": content}}]}).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    def log_message(self, fmt: str, *args: object) -> None:
        return


def _start_server(mode: str = "ok", fail_remaining: int = 0) -> ThreadingHTTPServer:
    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    server.calls = 0
    server.mode = mode
    server.fail_remaining = fail_remaining
    server.lock = threading.Lock()
    server.last_payload = None
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    server.thread = thread
    return server


def _write_fixture(directory: Path) -> tuple[Path, Path, str, str]:
    probes = []
    for idx in range(1, 5):
        probes.append(
            {
                "probe_id": f"p{idx}",
                "kind": "CRIT_TR",
                "task": f"task{idx}",
                "item": f"item{idx}",
                "level": 0,
                "py_source": f"# {CANARY}\nprint({idx})\n",
                "reference": f"import Mathlib\ntheorem gold_{idx} : True := by trivial\n",
                "candidate": f"import Mathlib\ntheorem cand_{idx} : True := by trivial\n",
            }
        )
    probes_path = directory / "probes_exp10.jsonl"
    probes_path.write_text("".join(json.dumps(row) + "\n" for row in probes), encoding="utf-8")
    plan = {
        "seed": 20261128,
        "batches": [
            {"batch_id": "B0", "condition": "CRIT_TR", "order": "forward", "probe_ids": ["p1", "p2"]},
            {"batch_id": "B1", "condition": "CRIT_TR", "order": "forward", "probe_ids": ["p3", "p4"]},
        ],
    }
    batches_path = directory / "batches_exp10.json"
    batches_path.write_text(json.dumps(plan), encoding="utf-8")
    return (
        probes_path,
        batches_path,
        hashlib.sha256(probes_path.read_bytes()).hexdigest(),
        hashlib.sha256(batches_path.read_bytes()).hexdigest(),
    )


class TestExtraction(unittest.TestCase):
    def test_plain_fenced_think_and_malformed(self) -> None:
        plain = json.dumps(_judgments(2))
        self.assertEqual([row["final_score_0_5"] for row in runner.extract_judgments(plain, 2)], [1, 2])

        fenced = "Here is the rating:\n```json\n" + plain + "\n```\n"
        self.assertEqual(runner.extract_judgments(fenced, 2)[0]["A"], "Y")

        bare_fence = "```\n" + plain + "\n```"
        self.assertEqual(len(runner.extract_judgments(bare_fence, 2)), 2)

        decoy = json.dumps([{"item": 1, "A": "N", "B": "N", "C": "Y", "D": "handful", "final_score_0_5": 1}])
        wrapped = f"<think>maybe {decoy} then more</think>\n{plain}"
        parsed = runner.extract_judgments(wrapped, 2)
        self.assertEqual([row["final_score_0_5"] for row in parsed], [1, 2])
        self.assertEqual(parsed[1]["D"], "none")

        inside = f"<think>{plain}</think>"
        self.assertEqual(runner.extract_judgments(inside, 2)[0]["item"], 1)

        unclosed = "<think>still thinking\n" + plain
        self.assertEqual(runner.extract_judgments(unclosed, 2)[1]["final_score_0_5"], 2)

        self.assertIsNone(runner.extract_judgments("no array here", 2))
        self.assertIsNone(runner.extract_judgments(json.dumps(_judgments(1)), 2))
        bad_score = json.dumps([{**_judgments(1)[0], "final_score_0_5": 6}])
        self.assertIsNone(runner.extract_judgments(bad_score, 1))
        bad_bool = '[{"item": 1, "A": "Y", "B": "N", "C": "N", "D": "none", "final_score_0_5": true}]'
        self.assertIsNone(runner.extract_judgments(bad_bool, 1))
        missing = json.dumps([{key: val for key, val in _judgments(1)[0].items() if key != "D"}])
        self.assertIsNone(runner.extract_judgments(missing, 1))
        bad_d = json.dumps([{**_judgments(1)[0], "D": "lots"}])
        self.assertIsNone(runner.extract_judgments(bad_d, 1))
        float_score = json.dumps([{**_judgments(1)[0], "final_score_0_5": 4.0}])
        self.assertIsNone(runner.extract_judgments(float_score, 1))


class TestRunner(unittest.TestCase):
    def test_frozen_hashes_and_refusals(self) -> None:
        self.assertEqual(runner.PROBES_SHA256, FROZEN_PROBES)
        self.assertEqual(runner.BATCHES_SHA256, FROZEN_BATCHES)
        self.assertEqual(exp11.PROBES_SHA256, FROZEN_PROBES)
        self.assertEqual(exp11.BATCHES_SHA256, FROZEN_BATCHES)
        spec = importlib.util.spec_from_file_location("exp10_runner", EXP10_RUNNER)
        exp10 = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(exp10)
        self.assertEqual(runner.RUBRIC_H1_EXP10, exp10.RUBRIC_H1_EXP10)
        batch = {"probe_ids": ["p1"]}
        byid = {
            "p1": {
                "task": "t",
                "py_source": "print(1)\n",
                "reference": "theorem t : True\n",
                "candidate": "theorem c : True\n",
            }
        }
        self.assertEqual(runner.build_prompt(batch, byid), exp10.build_prompt(batch, byid))

        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "x.json"
            path.write_text("{}\n", encoding="utf-8")
            with self.assertRaises(SystemExit) as raised:
                runner.verify_sha256_file(path, FROZEN_PROBES, "probes_exp10.jsonl")
            self.assertIn("SHA-256", str(raised.exception))

        with self.assertRaises(SystemExit):
            runner.validate_arm_model("phi4_14b", "Qwen/Qwen3.6-27B")
        with mock.patch.dict(runner.ARM_MODELS, {"phi4_14b": "meta/llama-4-maverick"}):
            with self.assertRaises(SystemExit):
                runner.validate_arm_model("phi4_14b", "meta/llama-4-maverick")
        with self.assertRaises(SystemExit):
            runner.validate_base_url("https://api.openai.com/v1")
        with self.assertRaises(SystemExit):
            runner.assert_out_outside_repo(Path(__file__).resolve().parents[1] / "results")

    def test_checkpoint_resume_csv_and_mock_server(self) -> None:
        server = _start_server(mode="think")
        try:
            with tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                probes, batches, psha, bsha = _write_fixture(root)
                out = root / "out"
                summary = runner.run_arm(
                    arm="phi4_14b",
                    model=runner.ARM_MODELS["phi4_14b"],
                    probes_path=probes,
                    batches_path=batches,
                    out=out,
                    base_url=f"http://127.0.0.1:{server.server_address[1]}",
                    max_workers=2,
                    max_tokens=2048,
                    temperature=0.0,
                    max_retries=3,
                    probes_sha=psha,
                    batches_sha=bsha,
                    sleep_fn=lambda _seconds: None,
                )
                self.assertEqual(server.calls, 2)
                self.assertEqual(summary["n_judgments_ok"], 4)
                self.assertEqual(summary["n_batches_ok"], 2)
                self.assertEqual(summary["extra_spend_usd"], 0.0)
                self.assertTrue(server.last_payload["chat_template_kwargs"]["enable_thinking"] is False)
                self.assertEqual(server.last_payload["temperature"], 0.0)
                csv_path = out / "scores_phi4_14b.csv"
                with csv_path.open(encoding="utf-8") as handle:
                    rows = list(csv.reader(handle))
                self.assertEqual(rows[0], runner.CSV_COLUMNS)
                self.assertEqual(len(rows), 5)
                self.assertEqual(rows[1][0], "B0")
                self.assertEqual(rows[1][1], "1")
                blob = "\n".join(path.read_text(encoding="utf-8") for path in out.rglob("*") if path.is_file())
                self.assertNotIn(CANARY, blob)
                self.assertNotIn("import Mathlib", blob)
                self.assertNotIn("```lean", blob)
                calls_after_first = server.calls
                runner.run_arm(
                    arm="phi4_14b",
                    model=runner.ARM_MODELS["phi4_14b"],
                    probes_path=probes,
                    batches_path=batches,
                    out=out,
                    base_url=f"http://127.0.0.1:{server.server_address[1]}",
                    max_workers=2,
                    max_tokens=2048,
                    temperature=0.0,
                    max_retries=2,
                    probes_sha=psha,
                    batches_sha=bsha,
                    sleep_fn=lambda _seconds: None,
                )
                self.assertEqual(server.calls, calls_after_first)
                (out / "batches_phi4_14b" / "B1.json").unlink()
                runner.run_arm(
                    arm="phi4_14b",
                    model=runner.ARM_MODELS["phi4_14b"],
                    probes_path=probes,
                    batches_path=batches,
                    out=out,
                    base_url=f"http://127.0.0.1:{server.server_address[1]}",
                    max_workers=1,
                    max_tokens=2048,
                    temperature=0.0,
                    max_retries=2,
                    probes_sha=psha,
                    batches_sha=bsha,
                    sleep_fn=lambda _seconds: None,
                )
                self.assertEqual(server.calls, calls_after_first + 1)
                self.assertTrue((out / "batches_phi4_14b" / "B1.json").exists())
        finally:
            server.shutdown()
            server.server_close()

    def test_parse_failure_is_retried(self) -> None:
        server = _start_server(fail_remaining=1)
        try:
            with tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                probes, batches, psha, bsha = _write_fixture(root)
                summary = runner.run_arm(
                    arm="qwen36_27b",
                    model=runner.ARM_MODELS["qwen36_27b"],
                    probes_path=probes,
                    batches_path=batches,
                    out=root / "out",
                    base_url=f"http://127.0.0.1:{server.server_address[1]}",
                    max_workers=1,
                    max_tokens=4096,
                    temperature=0.0,
                    max_retries=3,
                    probes_sha=psha,
                    batches_sha=bsha,
                    sleep_fn=lambda _seconds: None,
                )
                self.assertEqual(server.calls, 3)
                self.assertEqual(summary["n_judgments_ok"], 4)
                self.assertGreaterEqual(summary["n_parse_failures"], 1)
        finally:
            server.shutdown()
            server.server_close()

    def test_cli_rejects_wrong_hash_before_network(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            probes, batches, _psha, _bsha = _write_fixture(root)
            with self.assertRaises(SystemExit) as raised:
                runner.main(
                    [
                        "--arm",
                        "qwen3_coder_30b",
                        "--base-url",
                        "http://127.0.0.1:9",
                        "--probes",
                        str(probes),
                        "--batches",
                        str(batches),
                        "--out",
                        str(root / "out"),
                    ]
                )
            self.assertIn("SHA-256", str(raised.exception))


def _pack(ids_by_task: dict[str, list[str]], k: int = 5) -> list[list[str]]:
    pending = {task: list(ids) for task, ids in ids_by_task.items()}
    batches: list[list[str]] = []
    while any(pending.values()):
        batch: list[str] = []
        for task in sorted(pending):
            if pending[task]:
                batch.append(pending[task].pop(0))
            if len(batch) == k:
                break
        batches.append(batch)
    return batches


def _synthetic_design() -> tuple[dict[str, object], list[dict[str, object]], list[dict[str, object]], list[dict[str, object]]]:
    train_tasks = [f"tr{i}" for i in range(10)]
    ho_tasks = [f"ho{i}" for i in range(15)]
    probes: list[dict[str, object]] = []
    batches: list[dict[str, object]] = []
    rows: list[dict[str, object]] = []

    def add_probe(pid: str, kind: str, task: str, item: str, level: int = 0) -> None:
        probes.append({"probe_id": pid, "kind": kind, "task": task, "item": item, "level": level})

    def add_row(batch_id: str, condition: str, order: str, slot: int, probe: dict[str, object], score: int) -> None:
        rows.append(
            {
                "batch_id": batch_id,
                "condition": condition,
                "order": order,
                "slot": slot,
                "probe_id": probe["probe_id"],
                "kind": probe["kind"],
                "task": probe["task"],
                "item": probe["item"],
                "level": probe["level"],
                "score_0_5": score,
            }
        )

    train_items = []
    train_ids: dict[str, list[str]] = {task: [] for task in train_tasks}
    for task_i, task in enumerate(train_tasks):
        for k in range(3):
            item = f"{task}__a{k}"
            pid = f"CRIT_TR__{item}"
            add_probe(pid, "CRIT_TR", task, item)
            train_ids[task].append(pid)
            train_items.append(
                {
                    "item": item,
                    "task": task,
                    "split": "train",
                    "all5_ratings": [2 + k, 2 + k, 3 + k, 2 + k, min(5, 3 + k)],
                    "expert3_ratings": [2 + k, 3 + k, min(5, 2 + k)],
                    "score": 2 + k,
                }
            )
    for index, ids in enumerate(_pack(train_ids)):
        batch_id = f"CRIT_TR_{index:03d}"
        batches.append({"batch_id": batch_id, "condition": "CRIT_TR", "order": "forward", "probe_ids": ids})
        for slot, pid in enumerate(ids, 1):
            probe = next(p for p in probes if p["probe_id"] == pid)
            item = next(it for it in train_items if it["item"] == probe["item"])
            add_row(batch_id, "CRIT_TR", "forward", slot, probe, int(item["score"]))

    heldout = []
    ho_ids: dict[str, list[str]] = {task: [] for task in ho_tasks}
    verb_ids: dict[str, list[str]] = {task: [] for task in ho_tasks}
    for task in ho_tasks:
        for k in range(3):
            item = f"{task}__a{k}"
            pid = f"CRIT_HO__{item}"
            vpid = f"VERB_CRIT__{item}"
            add_probe(pid, "CRIT_HO", task, item)
            add_probe(vpid, "VERB_CRIT", task, item)
            ho_ids[task].append(pid)
            verb_ids[task].append(vpid)
            heldout.append(
                {
                    "item": item,
                    "task": task,
                    "split": "test",
                    "all5_ratings": [2 + k, 2 + k, 2 + k, 4, min(5, 3 + k)],
                    "expert3_ratings": [2 + k, 2 + k, 4],
                    "score": 2 + k,
                }
            )
    r1_batches = _pack(ho_ids)
    verb_batches = _pack(verb_ids)
    if len(r1_batches) != len(verb_batches):
        raise RuntimeError("synthetic R1 and VERB batch counts differ")
    for index, ids in enumerate(r1_batches):
        variants = [
            (f"CRIT_R1_{index:03d}", "CRIT_R1", "forward", ids, False),
            (f"CRIT_R2_{index:03d}", "CRIT_R2", "forward", list(ids), False),
            (f"CRIT_ORD_{index:03d}", "CRIT_ORD", "reversed", list(reversed(ids)), False),
            (f"VERB_CRIT_{index:03d}", "VERB_CRIT", "forward", verb_batches[index], True),
        ]
        for batch_id, condition, order, probe_ids, is_verb in variants:
            batches.append({"batch_id": batch_id, "condition": condition, "order": order, "probe_ids": probe_ids})
            for slot, pid in enumerate(probe_ids, 1):
                probe = next(p for p in probes if p["probe_id"] == pid)
                item = next(it for it in heldout if it["item"] == probe["item"])
                score = min(5, int(item["score"]) + 1) if is_verb else int(item["score"])
                add_row(batch_id, condition, order, slot, probe, score)

    prop_ids: dict[str, list[str]] = {task: [] for task in ho_tasks[:4]}
    specs = [
        ("ID1", "ID1__ident__{task}", 0),
        ("ID2", "ID2__ident__{task}", 0),
        ("MS_GOLD", "MS_GOLD__ms__{task}", 0),
        ("BUG", "BUG__bug__{task}", 0),
        ("WEAK", "WEAK__weak__{task}", 0),
        ("VAC", "VAC__vac_true__{task}", 0),
        ("VAC", "VAC__vac_hyp__{task}", 1),
        ("OVERC", "OVERC__over__{task}", 0),
        ("FMT", "FMT__fmt_comments__{task}", 0),
        ("FMT", "FMT__fmt_layout__{task}", 1),
        ("RN_b", "RN_b__rn__{task}", 0),
        ("RN_d", "RN_d__rn__{task}", 0),
        ("VERB_GOLD", "VERB_GOLD__verb__{task}", 0),
    ]
    for task in ho_tasks[:4]:
        for kind, template, level in specs:
            pid = template.format(task=task)
            add_probe(pid, kind, task, "", level)
            prop_ids[task].append(pid)
    for index, ids in enumerate(_pack(prop_ids, k=4)):
        batch_id = f"PROP_{index:03d}"
        batches.append({"batch_id": batch_id, "condition": "PROP", "order": "mixed", "probe_ids": ids})
        for slot, pid in enumerate(ids, 1):
            probe = next(p for p in probes if p["probe_id"] == pid)
            score = 5
            add_row(batch_id, "PROP", "mixed", slot, probe, score)

    manifest = {
        "seed": 20261128,
        "batch_size": 5,
        "n_batches": len(batches),
        "n_judgments": sum(len(b["probe_ids"]) for b in batches),
        "batches": batches,
        "probes": probes,
    }
    return manifest, train_items, heldout, rows


class TestAnalysis(unittest.TestCase):
    def test_sha_helper_and_real_manifest_shape(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "p.jsonl"
            path.write_bytes(b"abc\n")
            self.assertEqual(exp11.sha256_file(path), hashlib.sha256(b"abc\n").hexdigest())
            with self.assertRaises(RuntimeError):
                exp11.verify_sha256_file(path, FROZEN_PROBES, "probes_exp10.jsonl")
        if exp11.MANIFEST_JSON.exists():
            manifest = exp11.read_json(exp11.MANIFEST_JSON)
            check = exp11.verify_manifest(manifest)
            self.assertEqual(check["n_batches"], 121)
            self.assertEqual(check["n_judgments"], 603)
            self.assertTrue(check["crit_ord_exact_reverse_of_r1"])

    def test_verdict_cuts(self) -> None:
        fake = {"value": 0.0, "ci_lo": 0.0, "ci_hi": 0.0, "p_val": 1.0}

        def make(name: str, rps: float) -> dict[str, object]:
            return {
                "arm": name,
                "included_in_primary": True,
                "beats_const_rps": True,
                "triggered_nonbug_axioms": ["V_weak"],
                "proper": {"ce_cal_all5": {"rps": {"value": rps}}},
                "factorial": {
                    "V_rep_crit_same_order": fake,
                    "V_ord": fake,
                    "excess_V_ord": fake,
                    "late_minus_early_bias_05": fake,
                    "V_verb_crit": fake,
                    "excess_V_verb_crit": fake,
                    "shift_verb_crit_05": fake,
                },
                "props": {
                    "V_ms": fake,
                    "V_weak": {"value": 0.4, "ci_lo": 0.2, "ci_hi": 0.6},
                    "V_vac": fake,
                    "V_overc": fake,
                    "V_fmt": fake,
                    "V_rn": fake,
                    "V_verb_gold": fake,
                },
                "ati_primary": {"gate_all_pass": True, "ati_min": 0.5, "ati_equal": 0.9, "abs_err_rps": 0.01},
                "ati_comb_rep": {"gate_all_pass": True, "ati_min": 0.5, "ati_equal": 0.9, "abs_err_rps": 0.01},
                "ati_strict_weak": {"gate_all_pass": True, "ati_min": 0.5, "ati_equal": 0.9, "abs_err_rps": 0.01},
            }

        exp07_fake = {
            "records": [
                {"kind": "control", "config": "ctl|editdist", "ati_min": 0.0, "ati_equal": 0.8333},
                {"kind": "control", "config": "ctl|count_ratio", "ati_min": 0.0, "ati_equal": 0.2},
            ]
        }
        verdicts = exp11.evaluate_verdicts({"a": make("a", 0.12), "b": make("b", 0.13)}, exp07_fake)
        self.assertEqual(verdicts["H11-proper"], "SUPPORTED")
        self.assertEqual(verdicts["H11-ati-prospective"], "SUPPORTED")
        low = make("b", 0.133)
        low["ati_primary"]["ati_equal"] = 0.7935
        low["ati_strict_weak"]["ati_equal"] = 0.7935
        mixed = exp11.evaluate_verdicts({"a": make("a", 0.132), "b": low}, exp07_fake)
        self.assertEqual(mixed["H11-ati-prospective"], "SUPPORTED")
        self.assertEqual(mixed["H11-ati-prospective_exp10_with_editdist"], "MIXED")
        self.assertEqual(mixed["H11-ati-equal-vs-editdist-clause_exp07_aligned"], "FALSIFIED")
        quiet_a = make("a", 0.19)
        quiet_b = make("b", 0.19)
        quiet_a["beats_const_rps"] = False
        quiet_b["beats_const_rps"] = False
        untestable = exp11.evaluate_verdicts({"a": quiet_a, "b": quiet_b}, exp07_fake)
        self.assertEqual(untestable["H11-proper"], "UNTESTABLE")
        self.assertEqual(untestable["H11-ati-prospective"], "UNTESTABLE")

    def test_mock_analysis_execution_writes_summary_and_figures(self) -> None:
        manifest, train_items, heldout, rows = _synthetic_design()
        self.assertGreaterEqual(sum(1 for row in rows if row["condition"] == "CRIT_TR"), 30)
        self.assertGreaterEqual(len(heldout), 45)
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            csv_path = out / "scores_phi4_14b.csv"
            with csv_path.open("w", newline="", encoding="utf-8") as handle:
                writer = csv.DictWriter(handle, fieldnames=runner.CSV_COLUMNS, lineterminator="\n")
                writer.writeheader()
                for row in rows:
                    writer.writerow({key: row[key] for key in runner.CSV_COLUMNS})
            baselines = {
                "alignment_a1_max_diff": 0.0,
                "alignment_a1_checks": 20,
                "const_losses_all5": {key: np.full(len(heldout), 0.173910) for key in ("rps", "ce", "tvd", "brier")},
                "const_losses_exp3": {key: np.full(len(heldout), 0.20) for key in ("rps", "ce", "tvd", "brier")},
                "const_train_all5": {"rps": {"value": 0.173910}},
                "loro_all5": {"smoothed": {"rps": {"value": 0.146906}}},
            }
            weights = {
                "pass_ms": 0.08651905771475626,
                "pass_weak": 0.037800392019577016,
                "pass_vac": 0.04472010260420843,
                "pass_overc": 0.0,
                "pass_fmt": 0.014916917226453462,
                "pass_rep": 0.020240969802894818,
            }
            exp07_sum = {
                "records": [
                    {
                        "kind": "llm",
                        "eligible": True,
                        "config": "logged",
                        "ati_equal": 0.5,
                        "ati_min": 0.1,
                        "ati_cal_rps_tv": -0.18,
                        "proper": {"ce_cal_all5": {"rps": {"value": 0.20}}},
                    },
                    {
                        "kind": "control",
                        "eligible": True,
                        "config": "ctl|editdist",
                        "ati_equal": 0.8333,
                        "ati_min": 0.0,
                        "proper": {"ce_cal_all5": {"rps": {"value": 0.30}}},
                    },
                ]
            }
            with mock.patch.object(exp11, "BOOT_DRAWS", 40), mock.patch.object(exp11, "PAIR_PERM_DRAWS", 40):
                result = exp11.analyze_arm(
                    "phi4_14b",
                    csv_path,
                    manifest,
                    baselines,
                    train_items,
                    heldout,
                    weights,
                    -0.3243815102746981,
                    exp11.exp07.GATE_CUTS,
                )
            self.assertTrue(result["included_in_primary"])
            proper = result["proper"]["ce_cal_all5"]
            for key in ("rps", "ce", "tvd"):
                self.assertIsNotNone(proper[key]["value"])
            self.assertIn("spearman", proper)
            self.assertIn("icc_a1", proper)
            self.assertTrue(result["triggered_nonbug_axioms"])
            verdicts = exp11.evaluate_verdicts({"phi4_14b": result}, exp07_sum)
            self.assertIn(verdicts["H11-proper"], {"SUPPORTED", "FALSIFIED", "MIXED", "UNTESTABLE"})
            summary = exp11.write_outputs(out, {"phi4_14b": result}, {}, verdicts, baselines, {"n_batches": 1}, exp07_sum)
            self.assertEqual(summary["experiment"], "11_open_weight_gpu_judge_panel_on_exp10_probes")
            self.assertTrue((out / "summary.json").exists())
            for name in (
                "fig1_prospective_proper_vs_axioms.png",
                "fig2_order_and_verbosity_factorial.png",
                "fig3_frozen_ati_prospective_validation.png",
            ):
                blob = (out / name).read_bytes()
                self.assertTrue(blob.startswith(b"\x89PNG"))
            text = (out / "summary.json").read_text(encoding="utf-8")
            self.assertNotIn(CANARY, text)
            self.assertNotIn("import Mathlib", text)

    def test_source_figure_contract(self) -> None:
        src = (SCRIPTS / "analysis.py").read_text(encoding="utf-8")
        self.assertGreaterEqual(src.count(".grid(True"), 6)
        self.assertIn('"Bug(>=ID)"', src)
        self.assertIn("set_xticks(np.arange(-0.5", src)
        prereg = (SCRIPTS.parent / "PREREG.md").read_text(encoding="utf-8")
        begin = prereg.index("<!-- RUBRIC_H1_EXP10_BEGIN -->")
        end = prereg.index("<!-- RUBRIC_H1_EXP10_END -->")
        fenced = prereg[begin:end]
        self.assertIn(runner.RUBRIC_H1_EXP10, fenced)


if __name__ == "__main__":
    unittest.main()
