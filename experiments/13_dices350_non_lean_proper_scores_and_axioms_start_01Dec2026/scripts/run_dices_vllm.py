#!/usr/bin/env python3
"""Experiment 13 open-weight judge runner: local vLLM OpenAI-compatible HTTP client (2026-12-01).

Stdlib only. Posts each Exp 13 batch to a local `vllm serve` endpoint with temperature 0.6, top_p 0.95 and
thinking disabled (chat_template_kwargs.enable_thinking=false), or temperature 0.0 for the preregistered
Qwen3.6-27B greedy sensitivity arm (CRIT_TR, CRIT_R1, CRIT_ORD only). Each request carries a deterministic
per-(batch, attempt) seed so CRIT_R1 and CRIT_R2 are independent draws yet reproducible.
Checkpoints stay off-repo; only the 8-column scores CSV is exported.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

import exp13_common as C

ARMS = {
    "qwen36_27b_dices": {"model": "Qwen/Qwen3.6-27B", "temperature": 0.6, "thinking_flag": True, "prefixes": None},
    "qwen3_coder_30b_dices": {"model": "Qwen/Qwen3-Coder-30B-A3B-Instruct", "temperature": 0.6, "thinking_flag": False, "prefixes": None},
    "qwen3_14b_dices": {"model": "Qwen/Qwen3-14B", "temperature": 0.6, "thinking_flag": True, "prefixes": None},
    "qwen36_27b_dices_greedy": {
        "model": "Qwen/Qwen3.6-27B", "temperature": 0.0, "thinking_flag": True, "prefixes": None if os.environ.get("FULL_GREEDY") == "1" else ("CRIT_TR", "CRIT_R1", "CRIT_ORD"),
    },
}
TOP_P = 0.95
MAX_TOKENS = 1024
LOCAL_HOSTS = ("127.0.0.1", "localhost", "::1")


def request_seed(batch_id: str, attempt: int) -> int:
    return int(hashlib.sha256(f"{C.SEED}:{batch_id}:{attempt}".encode()).hexdigest()[:8], 16)


def build_payload(arm: str, prompt: str, batch_id: str, attempt: int) -> dict[str, Any]:
    cfg = ARMS[arm]
    payload: dict[str, Any] = {
        "model": cfg["model"],
        "messages": [{"role": "user", "content": prompt}],
        "temperature": cfg["temperature"],
        "top_p": TOP_P if cfg["temperature"] > 0 else 1.0,
        "max_tokens": MAX_TOKENS,
        "seed": request_seed(batch_id, attempt),
    }
    if cfg["thinking_flag"]:
        payload["chat_template_kwargs"] = {"enable_thinking": False}
    return payload


def post_json(base_url: str, payload: dict[str, Any], timeout: float) -> dict[str, Any]:
    req = urllib.request.Request(
        base_url + "/v1/chat/completions", data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"}, method="POST",
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def response_text(resp: dict[str, Any]) -> str:
    try:
        msg = resp["choices"][0]["message"]
    except (KeyError, IndexError, TypeError):
        return ""
    parts = [msg.get("content") or ""]
    for key in ("reasoning_content", "reasoning"):
        if isinstance(msg.get(key), str):
            parts.append(msg[key])
    return "\n".join(p for p in parts if isinstance(p, str))


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--arm", required=True, choices=sorted(ARMS))
    ap.add_argument("--run-dir", required=True)
    ap.add_argument("--base-url", default="http://127.0.0.1:8002")
    ap.add_argument("--export-csv", default="")
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--timeout", type=float, default=600.0)
    ap.add_argument("--max-batches", type=int, default=10**9)
    args = ap.parse_args()

    cfg = ARMS[args.arm]
    C.assert_no_banned(args.arm, cfg["model"])
    host = (urlparse(args.base_url).hostname or "").lower()
    if host not in LOCAL_HOSTS:
        raise SystemExit(f"Refusing non-local vLLM host {host!r}")
    base_url = args.base_url.rstrip("/")
    run_dir = Path(args.run_dir).expanduser()
    C.assert_out_outside_repo(run_dir)
    rubric = C.load_rubric()
    byid, batches, _ = C.load_plan(run_dir)
    if cfg["prefixes"]:
        batches = [b for b in batches if b["batch_id"].startswith(cfg["prefixes"])]
    batch_map = {b["batch_id"]: b for b in batches}
    served = json.loads(urllib.request.urlopen(base_url + "/v1/models", timeout=30).read().decode())
    served_ids = [m.get("id") for m in served.get("data", [])]
    if cfg["model"] not in served_ids:
        raise SystemExit(f"vLLM serves {served_ids}, not {cfg['model']}")

    out = run_dir / "judges" / args.arm
    out.mkdir(parents=True, exist_ok=True)
    resf = out / "scores.jsonl"
    done = C.valid_records(resf, batch_map)
    todo = [b for b in batches if b["batch_id"] not in done][: args.max_batches]
    stats = {"http_err": 0, "parse_fail": 0}

    def run_batch(b: dict[str, Any]) -> tuple[dict[str, Any], dict[str, Any] | None, str]:
        prompt = C.build_prompt(rubric, [byid[p]["text"] for p in b["probe_ids"]])
        raw = ""
        for attempt in (1, 2, 3):
            payload = build_payload(args.arm, prompt, b["batch_id"], attempt)
            try:
                resp = post_json(base_url, payload, args.timeout)
            except (urllib.error.URLError, TimeoutError, OSError) as exc:
                stats["http_err"] += 1
                raw = f"HTTP_ERROR {type(exc).__name__}: {str(exc)[:300]}"
                if isinstance(exc, urllib.error.HTTPError):
                    try:
                        raw += " " + exc.read().decode()[:500]
                    except Exception:
                        pass
                time.sleep(5)
                continue
            raw = response_text(resp)
            scores = C.parse_scores([raw], len(b["probe_ids"]))
            if len(scores) == len(b["probe_ids"]):
                rec = {
                    "arm": args.arm, "batch_id": b["batch_id"], "condition": b["condition"], "order": b["order"],
                    "rubric_sha256": C.RUBRIC_SHA256, "probe_ids": b["probe_ids"],
                    "scores": {b["probe_ids"][s - 1]: v for s, v in scores.items()},
                    "lane": "local-vllm", "model": resp.get("model"), "attempt": attempt,
                    "seed": payload["seed"], "temperature": payload["temperature"], "usage": resp.get("usage"),
                }
                return b, rec, raw
            stats["parse_fail"] += 1
        return b, None, raw

    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        futs = [pool.submit(run_batch, b) for b in todo]
        for fut in as_completed(futs):
            b, rec, raw = fut.result()
            if rec:
                with resf.open("a", encoding="utf-8") as fh:
                    fh.write(json.dumps(rec) + "\n")
                done[b["batch_id"]] = rec
                print(f"[{args.arm}] {b['batch_id']} OK attempt={rec['attempt']} ({len(done)}/{len(batches)})", flush=True)
            else:
                (out / f"fail_{b['batch_id']}.txt").write_text(raw[-2000:], encoding="utf-8")
                print(f"[{args.arm}] {b['batch_id']} FAILED after 3 attempts", file=sys.stderr, flush=True)
    (out / "run_stats.json").write_text(json.dumps({**stats, "done": len(done), "total": len(batches)}) + "\n", encoding="utf-8")
    if args.export_csv:
        n = C.export_public_csv(done, batches, byid, Path(args.export_csv))
        print(f"[{args.arm}] exported {n} scores to {args.export_csv}")


if __name__ == "__main__":
    main()
