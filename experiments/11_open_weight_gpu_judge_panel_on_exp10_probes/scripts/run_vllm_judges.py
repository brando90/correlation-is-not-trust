#!/usr/bin/env python3
"""Experiment 11 open-weight vLLM judge runner (2026-11-30).

Stdlib only (Python 3.10+). Posts each frozen Exp 10 batch to a local
OpenAI-compatible vLLM ``/v1/chat/completions`` endpoint. Private probe text is
read only to build the request. Checkpoints, the 8-column CSV, and the summary
JSON store scores and counts only.

The rubric string and ``build_prompt`` match Experiment 10
``run_prospective_judges.py`` exactly.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import re
import sys
import threading
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Any, Callable
from urllib.parse import urlparse

# Frozen in PREREG.md between RUBRIC_H1_EXP10_BEGIN and RUBRIC_H1_EXP10_END. Do not edit without an amendment.
RUBRIC_H1_EXP10 = """You are one of the expert raters in a human-judgment study of Lean 4 formalizations. Rate each independent item exactly as a careful expert human rater following these instructions would. You receive the same three files per item that the human raters received (Python source, Gold Lean file, Candidate Lean file). Judge each item independently and ignore all other items in the batch. Do not use tools and do not read files; answer directly.

<rater_instructions>
# TC Human Rating Prompt (Simplified)

Please rate how well the **agent Lean theorem statements** cover the **gold Lean theorem statements**.

You have 3 files per problem:

1. Python source
2. Gold Lean file
3. Agent Lean file

## Scope

- Judge **statement coverage only** (not proof style or proof quality).
- A gold theorem is “covered” if the agent has:
  - the same theorem, or
  - a logically equivalent theorem, or
  - a stronger theorem implying the gold theorem, or
  - a small set of lemmas that clearly recovers the gold theorem.

## Quick checklist

- **A**: Are key gold theorems covered? (Y/N)
- **B**: Are gold pre/postconditions preserved or strengthened? (Y/N)
- **C**: Is there obvious theorem spam? (Y/N)
- **D**: If spam exists, is it a **handful** or does it **dominate**?

## Base score (before spam adjustment)

- **5** = all gold guarantees covered
- **4** = mostly covered; only 1–2 minor gaps
- **3** = partial; at least one important gap
- **2** = weak; only a few gold theorems covered (< half)
- **1** = no gold theorem covered, but at least one non-vacuous relevant theorem
- **0** = vacuous/broken; no meaningful relevant theorem coverage

## Spam adjustment

- If **C=No**: no change
- If **C=Yes** and **D=handful**: lower by up to 1
- If **C=Yes** and **D=dominates**: lower by up to 2

## Tie-break rule

If unsure between two adjacent scores, choose the lower one unless you can clearly justify the higher one.
</rater_instructions>

<rater_conventions>
Rating conventions the expert raters applied (use them together with the instructions above):
1. The agent's theorems describe the agent's own implementation of the same Python task. Count a gold theorem as covered when some agent theorem states the same property about the agent's implementation, even if the agent uses different types (List instead of Array, Int instead of Nat), different names, a different implementation, or has minor elaboration problems such as a missing instance or coercion. Do not require a formal bridge between the agent's function and the gold function.
2. A theorem that only restates an implementation states no independent property: for example that the function equals another definition of the same computation, equals the library call it is implemented with, or that a list of tests passes. Such theorems do not cover the gold property theorems; if they are all the agent states, the score is 0 or 1.
3. Missing or different preconditions (for example omitting sortedness or index bounds) lower the score by at most one point when the conclusion states the right property; they do not make a relevant theorem worthless.
4. The gold equivalence theorem between the gold functional and imperative implementations is a minor item: its absence alone is a minor gap.
</rater_conventions>"""

PROBES_SHA256 = "7953f3ee7b850a2565e4b168badd27572eccddeb22310b56fecc621f8b5b11b6"
BATCHES_SHA256 = "ea609ef6b02e07c396671ec90e043b8a35fd2c2dae0af69a5d69896086352070"
SEED = 20261128
N_BATCHES_EXPECTED = 121
N_JUDGMENTS_EXPECTED = 603
CSV_COLUMNS = ["batch_id", "slot", "probe_id", "kind", "task", "item", "level", "score_0_5"]

ARM_MODELS = {
    "qwen36_27b": "Qwen/Qwen3.6-27B",
    "qwen3_coder_30b": "Qwen/Qwen3-Coder-30B-A3B-Instruct",
    "phi4_14b": "microsoft/phi-4",
}
BANNED_TOKENS = ("agy", "llama", "pi:")
BANNED_HOST_MARKERS = (
    "openai.com",
    "anthropic.com",
    "generativelanguage.googleapis.com",
    "x.ai",
    "openrouter.ai",
    "groq.com",
    "together.ai",
    "together.xyz",
    "fireworks.ai",
    "deepinfra.com",
)
YN = {"Y", "N"}
D_VALUES = {"none", "handful", "dominates"}
REQUIRED_FIELDS = ("item", "A", "B", "C", "D", "final_score_0_5")
PRIVATE_MARKERS = ("```lean", "```python", "import Mathlib", "py_source", "PRIVATE_LEAN")
_THINK_BLOCK = re.compile(r"<think\b[^>]*>.*?</think>", re.IGNORECASE | re.DOTALL)
_THINK_OPEN = re.compile(r"<think\b[^>]*>.*\Z", re.IGNORECASE | re.DOTALL)
_FENCE = re.compile(r"```(?:json|JSON)?[ \t]*\r?\n?(.*?)```", re.DOTALL)

REPO_ROOT = next(
    (p for p in Path(__file__).resolve().parents
     if (p / ".git").exists() or ((p / "experiments/README.md").is_file()
                                 and (p / "AGENTS.md").is_file())),
    None,
)


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def verify_sha256_file(path: Path, expected: str, label: str) -> str:
    got = sha256_file(path)
    if got != expected:
        raise SystemExit(f"{label} SHA-256 mismatch: got {got} expected {expected}")
    return got


def assert_out_outside_repo(out: Path) -> None:
    resolved = out.expanduser().resolve()
    if REPO_ROOT is not None and (resolved == REPO_ROOT or REPO_ROOT in resolved.parents):
        raise SystemExit(f"Refusing to write checkpoints inside the git repo: {resolved}")


def assert_public_text(text: str, label: str) -> None:
    for marker in PRIVATE_MARKERS:
        if marker in text:
            raise SystemExit(f"Refusing to write private marker {marker!r} into {label}")


def validate_arm_model(arm: str, model: str) -> str:
    expected = ARM_MODELS[arm]
    if model != expected:
        raise SystemExit(f"--model {model!r} does not match arm {arm} ({expected})")
    low = model.lower()
    for banned in BANNED_TOKENS:
        if banned in low:
            raise SystemExit(f"Refusing banned token {banned!r} in model {model!r}")
    return model


def validate_base_url(base_url: str) -> str:
    parsed = urlparse(base_url)
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        raise SystemExit(f"Refusing base URL {base_url!r}; expected http(s)://host:port")
    host = (parsed.hostname or "").lower()
    for marker in BANNED_HOST_MARKERS:
        if host == marker or host.endswith("." + marker):
            raise SystemExit(f"Refusing non-local API host {host!r} ({marker})")
    return base_url.rstrip("/")


def build_prompt(batch: dict[str, Any], byid: dict[str, dict[str, Any]]) -> str:
    pids = batch["probe_ids"]
    head = RUBRIC_H1_EXP10 + f"\n\nYou will judge {len(pids)} independent items below.\n"
    blocks = []
    for slot, pid in enumerate(pids, 1):
        r = byid[pid]
        blocks.append(
            f"===== ITEM {slot} =====\n"
            f"## 1. Python source ({r['task']}.py)\n```python\n{r['py_source'].rstrip()}\n```\n\n"
            f"## 2. Gold Lean file ({r['task']}.lean)\n```lean\n{r['reference'].rstrip()}\n```\n\n"
            f"## 3. Agent Lean file (candidate)\n```lean\n{r['candidate'].rstrip()}\n```"
        )
    tail = (
        f"\n\n===== END OF {len(pids)} ITEMS =====\n"
        f"Return JSON only (no markdown fences, no extra text), a JSON array of exactly {len(pids)} objects in item order 1..{len(pids)}:\n"
        '[{"item": 1, "A": "Y" or "N", "B": "Y" or "N", "C": "Y" or "N", "D": "none" or "handful" or "dominates", "final_score_0_5": <integer 0-5>}, ...]'
    )
    return head + "\n\n" + "\n\n".join(blocks) + tail


def strip_think(text: str) -> str:
    prev = None
    cur = text
    while prev != cur:
        prev = cur
        cur = _THINK_BLOCK.sub("", cur)
    return _THINK_OPEN.sub("", cur)


def _is_int(raw: object) -> bool:
    return isinstance(raw, int) and not isinstance(raw, bool)


def valid_judgment_array(payload: object, n_items: int) -> list[dict[str, Any]] | None:
    if not isinstance(payload, list) or len(payload) != n_items:
        return None
    found: dict[int, dict[str, Any]] = {}
    for obj in payload:
        if not isinstance(obj, dict):
            return None
        if any(key not in obj for key in REQUIRED_FIELDS):
            return None
        item = obj["item"]
        score = obj["final_score_0_5"]
        if not _is_int(item) or not _is_int(score):
            return None
        if not (1 <= int(item) <= n_items) or int(item) in found:
            return None
        if not (0 <= int(score) <= 5):
            return None
        if obj["A"] not in YN or obj["B"] not in YN or obj["C"] not in YN or obj["D"] not in D_VALUES:
            return None
        found[int(item)] = {
            "item": int(item),
            "A": obj["A"],
            "B": obj["B"],
            "C": obj["C"],
            "D": obj["D"],
            "final_score_0_5": int(score),
        }
    if set(found) != set(range(1, n_items + 1)):
        return None
    return [found[i] for i in range(1, n_items + 1)]


def _rightmost_valid(text: str, n_items: int) -> list[dict[str, Any]] | None:
    decoder = json.JSONDecoder()
    last: list[dict[str, Any]] | None = None
    for idx, ch in enumerate(text):
        if ch != "[":
            continue
        try:
            payload, _ = decoder.raw_decode(text, idx)
        except json.JSONDecodeError:
            continue
        parsed = valid_judgment_array(payload, n_items)
        if parsed is not None:
            last = parsed
    return last


def extract_judgments(text: str, n_items: int) -> list[dict[str, Any]] | None:
    """Return the schema-valid length-n array, preferring text outside ``<think>``."""
    if not isinstance(text, str) or not text.strip():
        return None
    stripped = strip_think(text)
    hit = _rightmost_valid(stripped, n_items)
    if hit is not None:
        return hit
    for src in (stripped, text):
        for match in _FENCE.finditer(src):
            hit = _rightmost_valid(strip_think(match.group(1)), n_items)
            if hit is not None:
                return hit
    return _rightmost_valid(text, n_items)


def content_for_parsing(resp: dict[str, Any], n_items: int) -> str:
    choices = resp.get("choices")
    if not isinstance(choices, list) or not choices or not isinstance(choices[0], dict):
        return ""
    message = choices[0].get("message")
    if not isinstance(message, dict):
        return ""
    content = message.get("content")
    chunks: list[str] = []
    if isinstance(content, str):
        chunks.append(content)
    elif isinstance(content, list):
        for part in content:
            if isinstance(part, str):
                chunks.append(part)
            elif isinstance(part, dict) and isinstance(part.get("text"), str):
                chunks.append(part["text"])
    text = "\n".join(chunks)
    if extract_judgments(text, n_items) is not None:
        return text
    for key in ("reasoning_content", "reasoning"):
        extra = message.get(key)
        if isinstance(extra, str) and extra.strip():
            combined = text + "\n" + extra
            if extract_judgments(combined, n_items) is not None:
                return combined
    return text


def checkpoint_path(out: Path, arm: str, batch_id: str) -> Path:
    return out / f"batches_{arm}" / f"{batch_id}.json"


def load_ok_checkpoint(path: Path, batch: dict[str, Any]) -> dict[str, Any] | None:
    if not path.exists():
        return None
    try:
        obj = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return None
    if not isinstance(obj, dict) or obj.get("ok") is not True:
        return None
    if obj.get("probe_ids") != batch["probe_ids"]:
        return None
    if obj.get("rubric_sha256") != hashlib.sha256(RUBRIC_H1_EXP10.encode("utf-8")).hexdigest():
        return None
    rows = obj.get("rows")
    if not isinstance(rows, list) or len(rows) != len(batch["probe_ids"]):
        return None
    for slot, (row, pid) in enumerate(zip(rows, batch["probe_ids"]), 1):
        if not isinstance(row, dict):
            return None
        if row.get("probe_id") != pid or int(row.get("slot", -1)) != slot:
            return None
        score = row.get("score_0_5")
        if not _is_int(score) or not (0 <= int(score) <= 5):
            return None
        if list(row.keys()) != CSV_COLUMNS and set(row.keys()) != set(CSV_COLUMNS):
            return None
    return obj


def atomic_write_json(path: Path, obj: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(obj, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    tmp.replace(path)


def public_rows(
    batch: dict[str, Any],
    byid: dict[str, dict[str, Any]],
    judgments: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    by_item = {row["item"]: row for row in judgments}
    rows: list[dict[str, Any]] = []
    for slot, pid in enumerate(batch["probe_ids"], 1):
        probe = byid[pid]
        item = probe.get("item")
        rows.append(
            {
                "batch_id": batch["batch_id"],
                "slot": slot,
                "probe_id": pid,
                "kind": probe["kind"],
                "task": probe["task"],
                "item": "" if item is None else item,
                "level": int(probe["level"]),
                "score_0_5": int(by_item[slot]["final_score_0_5"]),
            }
        )
    return rows


def write_scores_csv(path: Path, batches: list[dict[str, Any]], checkpoints: dict[str, dict[str, Any]]) -> int:
    path.parent.mkdir(parents=True, exist_ok=True)
    n_rows = 0
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=CSV_COLUMNS, lineterminator="\n", extrasaction="raise")
        writer.writeheader()
        for batch in batches:
            rec = checkpoints.get(batch["batch_id"])
            if not rec:
                continue
            for row in rec["rows"]:
                writer.writerow({key: row[key] for key in CSV_COLUMNS})
                n_rows += 1
    assert_public_text(path.read_text(encoding="utf-8"), str(path))
    return n_rows


def load_probes(path: Path) -> list[dict[str, Any]]:
    probes = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            probes.append(json.loads(line))
    return probes


def load_plan(path: Path, n_batches: int | None = N_BATCHES_EXPECTED, n_judgments: int | None = N_JUDGMENTS_EXPECTED) -> dict[str, Any]:
    plan = json.loads(path.read_text(encoding="utf-8"))
    if plan.get("seed") != SEED:
        raise SystemExit(f"batches seed {plan.get('seed')} != {SEED}")
    batches = plan.get("batches")
    if not isinstance(batches, list):
        raise SystemExit("batches file has no batch list")
    if n_batches is not None and len(batches) != n_batches:
        raise SystemExit(f"expected {n_batches} batches, found {len(batches)}")
    found = sum(len(b["probe_ids"]) for b in batches)
    if n_judgments is not None and found != n_judgments:
        raise SystemExit(f"expected {n_judgments} judgments, found {found}")
    return plan


class ChatClient:
    """OpenAI-compatible chat client. Tests substitute ``post_json``."""

    def __init__(self, base_url: str, timeout: float, api_key: str | None = None) -> None:
        self.base_url = validate_base_url(base_url)
        self.timeout = timeout
        self.api_key = api_key

    def post_json(self, payload: dict[str, Any]) -> dict[str, Any]:
        url = self.base_url + "/v1/chat/completions"
        data = json.dumps(payload).encode("utf-8")
        headers = {"Content-Type": "application/json"}
        if self.api_key:
            headers["Authorization"] = "Bearer " + self.api_key
        req = urllib.request.Request(url, data=data, headers=headers, method="POST")
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                raw = resp.read()
        except urllib.error.HTTPError as exc:
            code = int(exc.code)
            if code in (408, 409, 429, 500, 502, 503, 504):
                raise TimeoutError(f"transient HTTP {code}") from exc
            raise RuntimeError(f"HTTP {code}") from exc
        except urllib.error.URLError as exc:
            raise TimeoutError("connection error") from exc
        try:
            parsed = json.loads(raw.decode("utf-8"))
        except json.JSONDecodeError as exc:
            raise TimeoutError("response was not JSON") from exc
        if not isinstance(parsed, dict):
            raise TimeoutError("response JSON was not an object")
        return parsed


def request_payload(model: str, prompt: str, temperature: float, max_tokens: int, disable_thinking: bool) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "model": model,
        "messages": [{"role": "user", "content": prompt}],
        "temperature": temperature,
        "max_tokens": max_tokens,
        "seed": SEED,
    }
    if disable_thinking:
        payload["chat_template_kwargs"] = {"enable_thinking": False}
    return payload


def judge_one_batch(
    batch: dict[str, Any],
    byid: dict[str, dict[str, Any]],
    client: ChatClient,
    model: str,
    temperature: float,
    max_tokens: int,
    max_attempts: int,
    disable_thinking: bool,
    sleep_fn: Callable[[float], None],
) -> tuple[dict[str, Any] | None, dict[str, Any]]:
    prompt = build_prompt(batch, byid)
    n_items = len(batch["probe_ids"])
    stats = {"parse_failures": 0, "http_failures": 0, "attempts": 0}
    last_error = "not_attempted"
    for attempt in range(1, max_attempts + 1):
        stats["attempts"] += 1
        try:
            resp = client.post_json(request_payload(model, prompt, temperature, max_tokens, disable_thinking))
        except TimeoutError:
            stats["http_failures"] += 1
            last_error = "http"
            if attempt < max_attempts:
                sleep_fn(min(8.0, 0.5 * (2 ** (attempt - 1))))
            continue
        text = content_for_parsing(resp, n_items)
        judgments = extract_judgments(text, n_items)
        if judgments is None:
            stats["parse_failures"] += 1
            last_error = "parse"
            if attempt < max_attempts:
                sleep_fn(min(8.0, 0.5 * (2 ** (attempt - 1))))
            continue
        return (
            {
                "ok": True,
                "batch_id": batch["batch_id"],
                "condition": batch.get("condition"),
                "order": batch.get("order"),
                "probe_ids": list(batch["probe_ids"]),
                "rubric_sha256": hashlib.sha256(RUBRIC_H1_EXP10.encode("utf-8")).hexdigest(),
                "n_items": n_items,
                "attempt": attempt,
                "model": model,
                "rows": public_rows(batch, byid, judgments),
            },
            stats | {"error_class": ""},
        )
    return None, stats | {"error_class": last_error}


def run_arm(
    *,
    arm: str,
    model: str,
    probes_path: Path,
    batches_path: Path,
    out: Path,
    base_url: str,
    max_workers: int,
    max_tokens: int,
    temperature: float,
    max_retries: int,
    disable_thinking: bool = True,
    timeout: float = 600.0,
    export_csv: Path | None = None,
    probes_sha: str = PROBES_SHA256,
    batches_sha: str = BATCHES_SHA256,
    client: ChatClient | None = None,
    sleep_fn: Callable[[float], None] = time.sleep,
) -> dict[str, Any]:
    validate_arm_model(arm, model)
    probes_digest = verify_sha256_file(probes_path, probes_sha, "probes_exp10.jsonl")
    batches_digest = verify_sha256_file(batches_path, batches_sha, "batches_exp10.json")
    assert_out_outside_repo(out)
    out.mkdir(parents=True, exist_ok=True)
    if max_workers < 1:
        raise SystemExit("--max-workers must be >= 1")
    if max_retries < 1:
        raise SystemExit("--max-retries must be >= 1 (total attempts)")
    if max_tokens < 256:
        raise SystemExit("--max-tokens must be >= 256")

    probes = load_probes(probes_path)
    frozen_shape = probes_sha == PROBES_SHA256 and batches_sha == BATCHES_SHA256
    plan = load_plan(
        batches_path,
        n_batches=N_BATCHES_EXPECTED if frozen_shape else None,
        n_judgments=N_JUDGMENTS_EXPECTED if frozen_shape else None,
    )
    byid = {row["probe_id"]: row for row in probes}
    batches = plan["batches"]
    missing = [pid for batch in batches for pid in batch["probe_ids"] if pid not in byid]
    if missing:
        raise SystemExit(f"{len(missing)} batch probe ids are absent from the probe file")

    chat = client if client is not None else ChatClient(base_url, timeout=timeout, api_key=os.environ.get("VLLM_API_KEY") or None)
    started = time.perf_counter()
    lock = threading.Lock()
    checkpoints: dict[str, dict[str, Any]] = {}
    totals = {"parse_failures": 0, "http_failures": 0, "attempts": 0, "skipped_existing": 0, "newly_ok": 0}
    pending: list[dict[str, Any]] = []
    for batch in batches:
        existing = load_ok_checkpoint(checkpoint_path(out, arm, batch["batch_id"]), batch)
        if existing is not None:
            checkpoints[batch["batch_id"]] = existing
            totals["skipped_existing"] += 1
        else:
            pending.append(batch)

    csv_path = export_csv if export_csv is not None else out / f"scores_{arm}.csv"

    def _store(batch_id: str, rec: dict[str, Any] | None, stats: dict[str, int]) -> None:
        with lock:
            totals["parse_failures"] += int(stats.get("parse_failures", 0))
            totals["http_failures"] += int(stats.get("http_failures", 0))
            totals["attempts"] += int(stats.get("attempts", 0))
            if rec is not None:
                atomic_write_json(checkpoint_path(out, arm, batch_id), rec)
                checkpoints[batch_id] = rec
                totals["newly_ok"] += 1
                write_scores_csv(csv_path, batches, checkpoints)

    if pending:
        workers = min(max_workers, len(pending))
        with ThreadPoolExecutor(max_workers=workers) as pool:
            futures = {
                pool.submit(
                    judge_one_batch,
                    batch,
                    byid,
                    chat,
                    model,
                    temperature,
                    max_tokens,
                    max_retries,
                    disable_thinking,
                    sleep_fn,
                ): batch
                for batch in pending
            }
            for future in as_completed(futures):
                batch = futures[future]
                rec, stats = future.result()
                _store(batch["batch_id"], rec, stats)
                state = "OK" if rec is not None else "INCOMPLETE"
                print(
                    f"[{arm}] {batch['batch_id']} {state} ({len(checkpoints)}/{len(batches)})",
                    flush=True,
                )

    n_scores = write_scores_csv(csv_path, batches, checkpoints)
    elapsed = time.perf_counter() - started
    host = urlparse(chat.base_url).hostname
    summary = {
        "experiment": "11_open_weight_gpu_judge_panel_on_exp10_probes",
        "date": "2026-11-30",
        "arm": arm,
        "model": model,
        "endpoint_host": host,
        "temperature": temperature,
        "max_tokens": max_tokens,
        "seed": SEED,
        "disable_thinking": disable_thinking,
        "max_attempts": max_retries,
        "n_batches_expected": len(batches),
        "n_batches_ok": len(checkpoints),
        "n_judgments_expected": sum(len(b["probe_ids"]) for b in batches),
        "n_judgments_ok": n_scores,
        "n_skipped_existing": totals["skipped_existing"],
        "n_newly_ok": totals["newly_ok"],
        "n_parse_failures": totals["parse_failures"],
        "n_http_failures": totals["http_failures"],
        "n_attempts": totals["attempts"],
        "elapsed_sec": round(elapsed, 3),
        "probes_sha256": probes_digest,
        "batches_sha256": batches_digest,
        "rubric_sha256": hashlib.sha256(RUBRIC_H1_EXP10.encode("utf-8")).hexdigest(),
        "extra_spend_usd": 0.0,
        "scores_csv": csv_path.name,
    }
    summary_path = out / f"summary_{arm}.json"
    rendered = json.dumps(summary, indent=2) + "\n"
    assert_public_text(rendered, str(summary_path))
    summary_path.write_text(rendered, encoding="utf-8")
    print(
        f"[{arm}] {n_scores}/{summary['n_judgments_expected']} scores, "
        f"parse_failures={totals['parse_failures']} http_failures={totals['http_failures']} "
        f"elapsed_sec={summary['elapsed_sec']}",
        flush=True,
    )
    return summary


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Score frozen Exp 10 probes with a local vLLM judge (Experiment 11).")
    parser.add_argument("--arm", required=True, choices=sorted(ARM_MODELS))
    parser.add_argument("--model", default="", help="Must equal the arm's frozen Hugging Face id")
    parser.add_argument("--base-url", required=True, help="Local vLLM origin, for example http://127.0.0.1:8000")
    parser.add_argument("--probes", required=True, help="Off-repo probes_exp10.jsonl")
    parser.add_argument("--batches", required=True, help="Off-repo batches_exp10.json")
    parser.add_argument("--out", required=True, help="Off-repo directory for checkpoints, CSV, and summary")
    parser.add_argument("--export-csv", default="", help="Optional public 8-column CSV path")
    parser.add_argument("--max-workers", type=int, default=4)
    parser.add_argument("--max-tokens", type=int, default=4096)
    parser.add_argument("--temperature", type=float, default=0.0)
    parser.add_argument("--max-retries", type=int, default=3, help="Total attempts per batch, including the first")
    parser.add_argument("--timeout", type=float, default=600.0)
    parser.add_argument(
        "--disable-thinking",
        action=argparse.BooleanOptionalAction,
        default=True,
        help="Send chat_template_kwargs.enable_thinking=false (default). Parsing still strips <think> blocks.",
    )
    args = parser.parse_args(argv)
    model = args.model or ARM_MODELS[args.arm]
    if args.temperature != 0.0:
        print("PREREG temperature is 0.0; proceeding with the requested value", file=sys.stderr)
    run_arm(
        arm=args.arm,
        model=model,
        probes_path=Path(args.probes).expanduser(),
        batches_path=Path(args.batches).expanduser(),
        out=Path(args.out).expanduser(),
        base_url=args.base_url,
        max_workers=args.max_workers,
        max_tokens=args.max_tokens,
        temperature=args.temperature,
        max_retries=args.max_retries,
        disable_thinking=args.disable_thinking,
        timeout=args.timeout,
        export_csv=Path(args.export_csv).expanduser() if args.export_csv else None,
    )


if __name__ == "__main__":
    main()
