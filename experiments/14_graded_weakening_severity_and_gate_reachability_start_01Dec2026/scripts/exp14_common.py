#!/usr/bin/env python3
"""Shared constants and helpers for Experiment 14 (2026-12-01).

Rubrics are never copied into code: both are read verbatim at run time from the fenced blocks in
experiments/10_.../PREREG.md (RUBRIC_H1_EXP10) and experiments/14_.../PREREG.md (RUBRIC_ENTAIL_GATE).
The item block layout, output schema line and strict score parser are the Exp 10 ones
(experiments/10_.../scripts/run_prospective_judges.py: build_prompt, parse_text, parse_scores).
"""
from __future__ import annotations

import csv
import hashlib
import json
import os
import re
from pathlib import Path
from typing import Any

EXP_DIR = Path(__file__).resolve().parents[1]
REPO_ROOT = EXP_DIR.parents[1]
EXP10_PREREG = REPO_ROOT / "experiments/10_prospective_zero_exposure_multi_property_and_order_invariance/PREREG.md"
EXP14_PREREG = EXP_DIR / "PREREG.md"
EXP07_SUMMARY = REPO_ROOT / "experiments/07_proper_scores_are_not_trust_and_amortized_property_certification/results/summary.json"
PUBLIC_MANIFEST = EXP_DIR / "results" / "batches_manifest_public.json"

RUN_DIR_DEFAULT = Path("/lfs/skampere1/0/brando9/at3747_exp14_run")
PROBES_JSONL = Path("/lfs/skampere1/0/brando9/at3610_exp10/probes_exp10.jsonl")
ITEMS_JSONL = Path(
    "/lfs/skampere1/0/brando9/veribench_e39/experiments/100_karpathy_recipe_tc_judge_search_human_train_val_test/inputs/items.jsonl"
)
E39_MANIFEST = Path(
    "/lfs/skampere1/0/brando9/cert-judge_e39/experiments/39_label_free_proxy_index_train_val_test_over_judge_families/results/probe_manifest.json"
)
E42_MANIFEST = Path(
    "/lfs/skampere1/0/brando9/cert-judge_e42/experiments/42_semantic_weakening_overconstraint_vacuity_probes_on_e39_judges/results/semantic_probe_manifest.json"
)

# The 5 SHA-256 pins of PREREG.md ("SHA-256 pinned inputs on skampere1").
PINS: dict[str, tuple[Path, str]] = {
    "probes_exp10.jsonl": (PROBES_JSONL, "7953f3ee7b850a2565e4b168badd27572eccddeb22310b56fecc621f8b5b11b6"),
    "items.jsonl": (ITEMS_JSONL, "ad9ed552fc2ffac6328e6010bf6be82215dd74f1eddd791622d433126877a96c"),
    "e39_probe_manifest.json": (E39_MANIFEST, "6ca37762d012fc7cb5046c49e7b4ddd208e0ecb5325235b0615d5daa60bd4c7c"),
    "e42_semantic_probe_manifest.json": (E42_MANIFEST, "aded29b8dea6fa3e8cb3515e670bac04de672fbdf345df4d62400af7c7e3c09b"),
    "exp07_summary.json": (EXP07_SUMMARY, "fc4cb659a4362849456e8687fafe5326f7e278d4ecd2a45c5948dcc9652ac2eb"),
}

SEED = 20261201
K_MAX = 4
N_ROT = 3
CONDITIONS = ("H1_SINGLE", "ENTAIL_MED3")
# Expected design counts (PREREG.md "Fresh Batch Packing").
EXPECTED = {
    "n_unique_probes": 369,
    "n_judgments": 414,
    "n_batches": 106,
    "n_crit_batches": 32,
    "n_prop_batches": 74,
    "cond_judgments": {"CRIT_TR": 30, "CRIT_R1": 45, "CRIT_R2": 45, "PROP": 294},
    "cond_batches": {"CRIT_TR": 8, "CRIT_R1": 12, "CRIT_R2": 12, "PROP": 74},
    "prop_kinds": {"ID1": 24, "ID2": 24, "WEAK": 57, "MS_GOLD": 76, "OVERC": 37, "VAC": 38, "FMT": 38},
}

BANNED_TOKENS = ("agy", "llama", "pi:")
SCRUB_ENV_KEYS = ("OPENAI_API_KEY", "ANTHROPIC_API_KEY", "GEMINI_API_KEY", "XAI_API_KEY", "GROK_API_KEY")
CSV_COLUMNS = ["batch_id", "slot", "probe_id", "kind", "task", "item", "level", "score_0_5"]


def sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with Path(path).open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def sha256_text(s: str) -> str:
    return sha256_bytes(s.encode("utf-8"))


def verify_pins(pins: dict[str, tuple[Path, str]] | None = None) -> dict[str, str]:
    """Abort (SystemExit) on any missing file or SHA-256 mismatch; return {label: observed sha}."""
    out: dict[str, str] = {}
    for label, (path, expected) in (pins or PINS).items():
        if not Path(path).is_file():
            raise SystemExit(f"PIN ABORT: missing {label}: {path}")
        got = sha256_file(path)
        if got != expected:
            raise SystemExit(f"PIN ABORT: {label} sha256 {got} != expected {expected}")
        out[label] = got
    return out


def load_fenced(path: Path, name: str) -> str:
    """Return the ```text fenced block between <!-- NAME_BEGIN --> and <!-- NAME_END --> verbatim."""
    txt = Path(path).read_text(encoding="utf-8")
    m = re.search(
        rf"<!-- {name}_BEGIN -->\s*\n```text\n(.*?)\n```\s*\n<!-- {name}_END -->", txt, flags=re.DOTALL
    )
    if not m:
        raise SystemExit(f"Cannot find fenced {name} in {path}")
    return m.group(1)


def load_rubrics() -> dict[str, str]:
    return {
        "H1_SINGLE": load_fenced(EXP10_PREREG, "RUBRIC_H1_EXP10"),
        "ENTAIL_MED3": load_fenced(EXP14_PREREG, "RUBRIC_ENTAIL_GATE"),
    }


def rubric_sha(rubric: str) -> str:
    return sha256_text(rubric)


def assert_no_banned(*parts: Any) -> None:
    for part in parts:
        low = str(part or "").lower()
        for banned in BANNED_TOKENS:
            if banned in low:
                raise SystemExit(f"Refusing banned token {banned!r} in {part!r}")


def assert_out_outside_repo(out: Path) -> None:
    resolved = Path(out).expanduser().resolve()
    if resolved == REPO_ROOT or REPO_ROOT in resolved.parents:
        raise SystemExit(f"Refusing to write private prompts/outputs inside git repo: {resolved}")


def scrubbed_env(extra: dict[str, str] | None = None) -> dict[str, str]:
    env = {k: v for k, v in os.environ.items() if k not in SCRUB_ENV_KEYS}
    if extra:
        env.update(extra)
    return env


def rotate(seq: list[str], r: int) -> list[str]:
    """Cyclic slot rotation rot_r: slot order starts at original index r."""
    n = len(seq)
    return [seq[(i + r) % n] for i in range(n)] if n else []


def call_id(batch_id: str, rot: int) -> str:
    return f"{batch_id}__rot{rot}"


def calls_for(condition: str, batches: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """H1_SINGLE: rot_0 only (106 calls). ENTAIL_MED3: rot_0, rot_1, rot_2 (318 calls)."""
    rots = (0,) if condition == "H1_SINGLE" else tuple(range(N_ROT))
    out = []
    for r in rots:
        for b in batches:
            out.append(
                {
                    "call_id": call_id(b["batch_id"], r),
                    "batch_id": b["batch_id"],
                    "rot": r,
                    "condition": b["condition"],
                    "probe_ids": rotate(b["probe_ids"], r),
                }
            )
    return out


def build_prompt(rubric: str, probe_rows: list[dict[str, Any]]) -> str:
    """Exp 10 build_prompt layout with the rubric passed in."""
    n = len(probe_rows)
    head = rubric + f"\n\nYou will judge {n} independent items below.\n"
    blocks = []
    for slot, r in enumerate(probe_rows, 1):
        blocks.append(
            f"===== ITEM {slot} =====\n"
            f"## 1. Python source ({r['task']}.py)\n```python\n{r['py_source'].rstrip()}\n```\n\n"
            f"## 2. Gold Lean file ({r['task']}.lean)\n```lean\n{r['reference'].rstrip()}\n```\n\n"
            f"## 3. Agent Lean file (candidate)\n```lean\n{r['candidate'].rstrip()}\n```"
        )
    tail = (
        f"\n\n===== END OF {n} ITEMS =====\n"
        f"Return JSON only (no markdown fences, no extra text), a JSON array of exactly {n} objects in item order 1..{n}:\n"
        '[{"item": 1, "A": "Y" or "N", "B": "Y" or "N", "C": "Y" or "N", "D": "none" or "handful" or "dominates", "final_score_0_5": <integer 0-5>}, ...]'
    )
    return head + "\n\n" + "\n\n".join(blocks) + tail


def parse_text(stdout: str) -> list[str]:
    """Exp 10 parse_text: candidate answer texts from CLI JSON / JSONL / plain output."""
    texts: list[str] = []
    stripped = stdout.strip()
    if stripped:
        try:
            obj = json.loads(stripped)
            if isinstance(obj, dict):
                for key in ("result", "response", "text", "output"):
                    if isinstance(obj.get(key), str):
                        texts.append(obj[key])
                msg = obj.get("message")
                if isinstance(msg, dict) and isinstance(msg.get("content"), str):
                    texts.append(msg["content"])
        except json.JSONDecodeError:
            pass
    for line in stdout.splitlines():
        s = line.strip()
        if not s:
            continue
        try:
            ev = json.loads(s)
        except json.JSONDecodeError:
            continue
        if not isinstance(ev, dict):
            continue
        it = ev.get("item")
        if isinstance(it, dict) and isinstance(it.get("text"), str):
            texts.append(it["text"])
        if isinstance(ev.get("result"), str):
            texts.append(ev["result"])
        if isinstance(ev.get("content"), str):
            texts.append(ev["content"])
        msg = ev.get("message")
        if isinstance(msg, dict):
            content = msg.get("content")
            if isinstance(content, str):
                texts.append(content)
            elif isinstance(content, list):
                for ch in content:
                    if isinstance(ch, dict) and isinstance(ch.get("text"), str):
                        texts.append(ch["text"])
    if not texts and stripped:
        texts.append(stripped)
    return texts


def is_valid_score_0_5(raw: object) -> bool:
    return isinstance(raw, int) and not isinstance(raw, bool) and 0 <= raw <= 5


def parse_scores(texts: list[str], n_items: int) -> dict[int, int]:
    """Exp 10 strict parser: prefer a complete n_items array of integer 0-5 scores."""
    decoder = json.JSONDecoder()
    best_partial: dict[int, int] | None = None
    for text in reversed(texts):
        positions = [idx for idx, ch in enumerate(text) if ch == "["]
        for pos in reversed(positions):
            try:
                payload, _ = decoder.raw_decode(text, pos)
            except json.JSONDecodeError:
                continue
            if not isinstance(payload, list) or not payload:
                continue
            found: dict[int, int] = {}
            bad = False
            for obj in payload:
                if not isinstance(obj, dict) or "item" not in obj:
                    bad = True
                    break
                raw_item = obj["item"]
                raw_score = obj["final_score_0_5"] if "final_score_0_5" in obj else obj.get("score")
                if isinstance(raw_item, bool) or not isinstance(raw_item, int):
                    bad = True
                    break
                if not is_valid_score_0_5(raw_score):
                    bad = True
                    break
                if not (1 <= raw_item <= n_items) or raw_item in found:
                    bad = True
                    break
                found[raw_item] = int(raw_score)
            if not bad and found:
                if len(found) == n_items:
                    return found
                if best_partial is None:
                    best_partial = found
    return best_partial or {}


def count_tool_uses(stdout: str) -> int:
    """Count tool_use blocks in Claude stream-json output (expected 0)."""
    n = 0
    for line in stdout.splitlines():
        try:
            ev = json.loads(line)
        except json.JSONDecodeError:
            continue
        msg = ev.get("message") if isinstance(ev, dict) else None
        if isinstance(msg, dict) and isinstance(msg.get("content"), list):
            n += sum(1 for ch in msg["content"] if isinstance(ch, dict) and ch.get("type") == "tool_use")
    return n


def load_plan(run_dir: Path) -> tuple[dict[str, dict[str, Any]], list[dict[str, Any]], dict[str, Any]]:
    """Load the private probe bundle and batch plan written by build_exp14_batches.py; re-check their hashes."""
    run_dir = Path(run_dir)
    plan = json.loads((run_dir / "batches_exp14.json").read_text(encoding="utf-8"))
    probes_path = run_dir / "probes_exp14.jsonl"
    got = sha256_file(probes_path)
    if got != plan["probes_exp14_sha256"]:
        raise SystemExit(f"probes_exp14.jsonl sha256 {got} != plan {plan['probes_exp14_sha256']}")
    byid = {}
    for line in probes_path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            r = json.loads(line)
            byid[r["probe_id"]] = r
    return byid, plan["batches"], plan


def valid_records(resf: Path, call_map: dict[str, dict[str, Any]], expected_rubric_sha: str) -> dict[str, dict[str, Any]]:
    """Resume filter: keep only complete, schema-valid records for known calls under the expected rubric."""
    out: dict[str, dict[str, Any]] = {}
    if not Path(resf).exists():
        return out
    for line in Path(resf).read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        try:
            rec = json.loads(line)
        except json.JSONDecodeError:
            continue
        cid = rec.get("call_id")
        if not isinstance(cid, str) or cid not in call_map:
            continue
        if rec.get("rubric_sha256") != expected_rubric_sha:
            continue
        pids = rec.get("probe_ids")
        scores = rec.get("scores")
        if pids != call_map[cid]["probe_ids"]:
            continue
        if not isinstance(scores, dict) or set(scores) != set(pids):
            continue
        if not all(is_valid_score_0_5(v) for v in scores.values()):
            continue
        out[cid] = rec
    return out


def export_public_csv(
    records: dict[str, dict[str, Any]], calls: list[dict[str, Any]], byid: dict[str, dict[str, Any]], csv_path: Path
) -> int:
    """8-column public CSV. batch_id carries the rotation (<batch_id>__rot<r>); slot is the presented slot."""
    csv_path = Path(csv_path)
    csv_path.parent.mkdir(parents=True, exist_ok=True)
    n = 0
    with csv_path.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(CSV_COLUMNS)
        for c in calls:
            rec = records.get(c["call_id"])
            if not rec:
                continue
            for slot, pid in enumerate(c["probe_ids"], 1):
                r = byid[pid]
                w.writerow([c["call_id"], slot, pid, r["kind"], r["task"], r["item"] or "", r["level"], rec["scores"][pid]])
                n += 1
    return n
