#!/usr/bin/env python3
"""Experiment 15 open-weight vLLM judge runner (K <= 3 plan, 2026-12-01).

Posts every batch of the private Exp 15 plan (repack_k3_latin.py) to a local
OpenAI-compatible vLLM /v1/chat/completions endpoint. Prompt text is identical to
Exp 10/11 (`build_prompt`), parsing reuses Exp 11's schema-strict
`extract_judgments` / `content_for_parsing`. Up to 3 attempts per batch.

Stochastic Qwen configurations (temp 0.6, top_p 0.95) get a per-batch request seed
derived from (20261201, batch_id, attempt), so CRIT_R1 and CRIT_R2 (identical
prompts, different batch ids) are independent samples and the run is reproducible.
phi4_14b_k3 is greedy (temp 0.0, max_tokens 512, 16,384 context).

Private checkpoints live off-repo; only the 8-column CSV and a counts-only summary
JSON may enter the repo.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import os
import socket
import sys
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
import repack_k3_latin as R  # noqa: E402

EXP_DIR = Path(__file__).resolve().parents[1]
REPO_ROOT = EXP_DIR.parents[1]
EXP11_RUNNER = REPO_ROOT / "experiments/11_open_weight_gpu_judge_panel_on_exp10_probes/scripts/run_vllm_judges.py"


def _load_exp11() -> Any:
    spec = importlib.util.spec_from_file_location("exp11_runner", EXP11_RUNNER)
    mod = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(mod)
    return mod


exp11 = _load_exp11()
assert exp11.RUBRIC_H1_EXP10 == R.RUBRIC_H1_EXP10, "Exp 11 runner rubric differs from the Exp 10 PREREG fence"

SEED = R.SEED
CSV_COLUMNS = exp11.CSV_COLUMNS
SCRUB_ENV_KEYS = ("OPENAI_API_KEY", "ANTHROPIC_API_KEY", "GEMINI_API_KEY", "XAI_API_KEY", "GROK_API_KEY")

CONFIGS: dict[str, dict[str, Any]] = {
    "qwen36_27b_stoch_k3": {"model": "Qwen/Qwen3.6-27B", "temperature": 0.6, "top_p": 0.95, "max_tokens": 4096, "disable_thinking": True},
    "qwen3_32b_awq_k3": {"model": "Qwen/Qwen3-32B-AWQ", "temperature": 0.6, "top_p": 0.95, "max_tokens": 4096, "disable_thinking": True},
    "qwen3_coder_30b_k3": {"model": "Qwen/Qwen3-Coder-30B-A3B-Instruct", "temperature": 0.6, "top_p": 0.95, "max_tokens": 4096, "disable_thinking": True},
    "qwen3_14b_k3": {"model": "Qwen/Qwen3-14B", "temperature": 0.6, "top_p": 0.95, "max_tokens": 4096, "disable_thinking": True},
    "qwen35_9b_k3": {"model": "Qwen/Qwen3.5-9B", "temperature": 0.6, "top_p": 0.95, "max_tokens": 4096, "disable_thinking": True},
    "qwen25_7b_k3": {"model": "Qwen/Qwen2.5-7B-Instruct", "temperature": 0.6, "top_p": 0.95, "max_tokens": 4096, "disable_thinking": False},
    "phi4_14b_k3": {"model": "microsoft/phi-4", "temperature": 0.0, "top_p": 1.0, "max_tokens": 512, "disable_thinking": False},
}


def request_seed(batch_id: str, attempt: int) -> int:
    h = hashlib.sha256(f"{SEED}|{batch_id}|{attempt}".encode()).hexdigest()
    return int(h[:8], 16) % (2**31 - 1)


def request_payload(cfg: dict[str, Any], prompt: str, batch_id: str, attempt: int) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "model": cfg["model"],
        "messages": [{"role": "user", "content": prompt}],
        "temperature": cfg["temperature"],
        "top_p": cfg["top_p"],
        "max_tokens": cfg["max_tokens"],
        "seed": request_seed(batch_id, attempt),
    }
    if cfg["disable_thinking"]:
        payload["chat_template_kwargs"] = {"enable_thinking": False}
    return payload


def post_json(base_url: str, payload: dict[str, Any], timeout: float) -> tuple[int, dict[str, Any] | None, str]:
    """Returns (http_status, parsed_json_or_None, error_text). Status 0 = connection/timeout error."""
    url = exp11.validate_base_url(base_url) + "/v1/chat/completions"
    req = urllib.request.Request(url, data=json.dumps(payload).encode(), headers={"Content-Type": "application/json"}, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read()
            return int(resp.status), json.loads(raw.decode("utf-8")), ""
    except urllib.error.HTTPError as exc:
        body = ""
        try:
            body = exc.read().decode("utf-8", "replace")[:400]
        except Exception:
            pass
        return int(exc.code), None, body
    except (urllib.error.URLError, TimeoutError, socket.timeout, ConnectionError) as exc:
        return 0, None, type(exc).__name__
    except json.JSONDecodeError:
        return 200, None, "non-JSON response"


def judge_batch(batch: dict[str, Any], byid: dict[str, Any], cfg: dict[str, Any], base_url: str, timeout: float, max_attempts: int = 3, poster=post_json) -> tuple[dict[str, Any] | None, dict[str, Any]]:
    prompt = R.build_prompt(batch["probe_ids"], byid)
    n = len(batch["probe_ids"])
    stats: dict[str, Any] = {"attempts": 0, "parse_failures": 0, "http_failures": 0, "http_400": 0, "context_overflow_400": 0, "http_codes": []}
    for attempt in range(1, max_attempts + 1):
        stats["attempts"] += 1
        status, resp, err = poster(base_url, request_payload(cfg, prompt, batch["batch_id"], attempt), timeout)
        if resp is None:
            stats["http_failures"] += 1
            stats["http_codes"].append(status)
            if status == 400:
                stats["http_400"] += 1
                low = err.lower()
                if "context" in low or "maximum" in low or "too long" in low or "max_model_len" in low or "tokens" in low:
                    stats["context_overflow_400"] += 1
            time.sleep(min(8.0, 0.5 * 2 ** (attempt - 1)))
            continue
        text = exp11.content_for_parsing(resp, n)
        judgments = exp11.extract_judgments(text, n)
        if judgments is None:
            stats["parse_failures"] += 1
            continue
        usage = resp.get("usage") or {}
        rec = {
            "ok": True,
            "batch_id": batch["batch_id"],
            "condition": batch["condition"],
            "order": batch["order"],
            "probe_ids": list(batch["probe_ids"]),
            "rubric_sha256": R.RUBRIC_SHA256,
            "n_items": n,
            "attempt": attempt,
            "request_seed": request_seed(batch["batch_id"], attempt),
            "model": cfg["model"],
            "served_model": resp.get("model"),
            "prompt_tokens": usage.get("prompt_tokens"),
            "completion_tokens": usage.get("completion_tokens"),
            "rows": exp11.public_rows(batch, byid, judgments),
        }
        return rec, stats
    return None, stats


def load_ok(path: Path, batch: dict[str, Any]) -> dict[str, Any] | None:
    if not path.exists():
        return None
    try:
        obj = json.loads(path.read_text())
    except json.JSONDecodeError:
        return None
    if obj.get("ok") is not True or obj.get("probe_ids") != batch["probe_ids"] or obj.get("rubric_sha256") != R.RUBRIC_SHA256:
        return None
    return obj


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--config", required=True, choices=sorted(CONFIGS))
    ap.add_argument("--probes", required=True)
    ap.add_argument("--plan", required=True)
    ap.add_argument("--out", required=True, help="off-repo run dir")
    ap.add_argument("--base-url", default="http://127.0.0.1:8004")
    ap.add_argument("--workers", type=int, default=16)
    ap.add_argument("--timeout", type=float, default=900.0)
    ap.add_argument("--export-csv", default="")
    ap.add_argument("--host-label", default=socket.gethostname())
    ap.add_argument("--gpu-label", default="")
    ap.add_argument("--vllm-version", default="")
    ap.add_argument("--max-batches", type=int, default=10**9)
    args = ap.parse_args()
    for k in SCRUB_ENV_KEYS:
        os.environ.pop(k, None)

    cfg = CONFIGS[args.config]
    for banned in ("agy", "llama", "pi:"):
        if banned in cfg["model"].lower():
            raise SystemExit(f"banned token {banned} in model")
    out = Path(args.out).resolve()
    if out == REPO_ROOT or REPO_ROOT in out.parents:
        raise SystemExit("refusing to write checkpoints in the repo")
    if R.sha256_file(Path(args.probes)) != R.SHA_PINS["probes_exp10.jsonl"]:
        raise SystemExit("probes SHA mismatch")
    plan = json.loads(Path(args.plan).read_text())
    plan_sha = R.sha256_file(Path(args.plan))
    if plan["rubric_sha256"] != R.RUBRIC_SHA256 or plan["n_judgments"] != 648:
        raise SystemExit("plan rubric/judgment mismatch")
    probes = [json.loads(l) for l in Path(args.probes).read_text().splitlines() if l.strip()]
    byid = {p["probe_id"]: p for p in probes}
    batches = plan["batches"]
    skip_ids = set(plan.get("phi4_excluded_batches", [])) if args.config == "phi4_14b_k3" else set()
    ckdir = out / f"batches_{args.config}"
    ckdir.mkdir(parents=True, exist_ok=True)

    done: dict[str, dict[str, Any]] = {}
    for b in batches:
        rec = load_ok(ckdir / f"{b['batch_id']}.json", b)
        if rec:
            done[b["batch_id"]] = rec
    todo = [b for b in batches if b["batch_id"] not in done and b["batch_id"] not in skip_ids][: args.max_batches]
    agg = {"attempts": 0, "parse_failures": 0, "http_failures": 0, "http_400": 0, "context_overflow_400": 0}
    failed: dict[str, Any] = {}
    t0 = time.time()
    print(f"[{args.config}] {len(done)} done, {len(todo)} to run, workers={args.workers}", flush=True)
    with ThreadPoolExecutor(max_workers=args.workers) as ex:
        futs = {ex.submit(judge_batch, b, byid, cfg, args.base_url, args.timeout): b for b in todo}
        for i, fut in enumerate(as_completed(futs), 1):
            b = futs[fut]
            rec, st = fut.result()
            for k in agg:
                agg[k] += st[k]
            if rec:
                exp11.atomic_write_json(ckdir / f"{b['batch_id']}.json", rec)
                done[b["batch_id"]] = rec
            else:
                failed[b["batch_id"]] = st
            if i % 20 == 0 or i == len(todo):
                print(f"[{args.config}] {i}/{len(todo)} finished; ok={len(done)}/{len(batches)} failed={len(failed)} {time.time()-t0:.0f}s", flush=True)

    n_judg = sum(len(r["rows"]) for r in done.values())
    summary = {
        "config": args.config,
        "model": cfg["model"],
        "decoding": {k: cfg[k] for k in ("temperature", "top_p", "max_tokens", "disable_thinking")},
        "request_seed_rule": "sha256('20261201|batch_id|attempt')[:8] mod (2^31-1)",
        "harness": "vLLM OpenAI-compatible HTTP /v1/chat/completions (scripts/run_vllm_judges_k3.py)",
        "vllm_version": args.vllm_version,
        "host": args.host_label,
        "gpu": args.gpu_label,
        "plan_sha256": plan_sha,
        "probes_sha256": R.SHA_PINS["probes_exp10.jsonl"],
        "rubric_sha256": R.RUBRIC_SHA256,
        "n_batches_plan": len(batches),
        "n_batches_ok": len(done),
        "n_batches_skipped_tokenizer_gate": len(skip_ids),
        "n_judgments_ok": n_judg,
        "n_judgments_plan": plan["n_judgments"],
        "this_invocation": agg | {"n_failed_batches": len(failed), "failed_batches": failed, "wall_s": round(time.time() - t0, 1)},
        "max_prompt_tokens_served": max((r.get("prompt_tokens") or 0) for r in done.values()) if done else None,
    }
    prev_path = out / f"summary_{args.config}.json"
    if prev_path.exists():
        prev = json.loads(prev_path.read_text())
        summary["previous_invocations"] = prev.get("previous_invocations", []) + [prev.get("this_invocation")]
    exp11.atomic_write_json(prev_path, summary)
    if args.export_csv:
        n_rows = exp11.write_scores_csv(Path(args.export_csv), batches, done)
        print(f"[{args.config}] exported {n_rows} rows to {args.export_csv}")
    print(json.dumps({k: v for k, v in summary.items() if k not in ("this_invocation",)} | {"agg": agg, "n_failed": len(failed)}, indent=1))


if __name__ == "__main__":
    main()
