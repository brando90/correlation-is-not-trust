#!/usr/bin/env python3
"""Experiment 14 open-weight judge runner: local vLLM OpenAI-compatible HTTP client (2026-12-01).

Stdlib only. Judge LLM Qwen/Qwen3.6-27B, temperature 0.6, top_p 0.95, thinking disabled
(chat_template_kwargs.enable_thinking = false), max_tokens 4096 (Exp 11 setting). Posts every call of one condition
(H1_SINGLE: 106 rot_0 calls; ENTAIL_MED3: 318 calls over rot_0..rot_2) to a local `vllm serve` endpoint, reading the
prebuilt off-repo prompt and re-checking its SHA-256. Each request carries a deterministic per-(call, attempt) seed,
so CRIT_R1 and CRIT_R2 (identical prompts) are independent yet reproducible draws. Up to 3 attempts per call.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

sys.path.insert(0, str(Path(__file__).resolve().parent))
import exp14_common as C  # noqa: E402

MODEL = "Qwen/Qwen3.6-27B"
TEMPERATURE = 0.6
TOP_P = 0.95
MAX_TOKENS = 4096
LOCAL_HOSTS = ("127.0.0.1", "localhost", "::1")
COND_SHORT = {"H1_SINGLE": "h1single", "ENTAIL_MED3": "entailmed3"}


def request_seed(cid: str, attempt: int) -> int:
    return int(hashlib.sha256(f"{C.SEED}:{cid}:{attempt}".encode()).hexdigest()[:8], 16)


def build_payload(prompt: str, cid: str, attempt: int) -> dict[str, Any]:
    return {
        "model": MODEL,
        "messages": [{"role": "user", "content": prompt}],
        "temperature": TEMPERATURE,
        "top_p": TOP_P,
        "max_tokens": MAX_TOKENS,
        "seed": request_seed(cid, attempt),
        "chat_template_kwargs": {"enable_thinking": False},
    }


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
    return msg.get("content") or ""


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--condition", required=True, choices=C.CONDITIONS)
    ap.add_argument("--run-dir", type=Path, default=C.RUN_DIR_DEFAULT)
    ap.add_argument("--base-url", default="http://127.0.0.1:8003")
    ap.add_argument("--export-csv", default="")
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--timeout", type=float, default=900.0)
    ap.add_argument("--max-calls", type=int, default=10**9)
    ap.add_argument("--tag", default="")
    ap.add_argument("--export-only", action="store_true")
    args = ap.parse_args()

    C.assert_no_banned(MODEL)
    host = (urlparse(args.base_url).hostname or "").lower()
    if host not in LOCAL_HOSTS:
        raise SystemExit(f"Refusing non-local vLLM host {host!r}")
    base_url = args.base_url.rstrip("/")
    C.assert_out_outside_repo(args.run_dir)
    rubrics = C.load_rubrics()
    rsha = C.rubric_sha(rubrics[args.condition])
    byid, batches, plan = C.load_plan(args.run_dir)
    if plan["rubric_sha256"][args.condition] != rsha:
        raise SystemExit("Rubric changed since build")
    calls = C.calls_for(args.condition, batches)
    call_map = {c["call_id"]: c for c in calls}
    name = f"qwen36_27b_{COND_SHORT[args.condition]}" + (f"_{args.tag}" if args.tag else "")
    out = args.run_dir / "judges" / name
    out.mkdir(parents=True, exist_ok=True)
    resf = out / "scores.jsonl"
    done = C.valid_records(resf, call_map, rsha)
    if args.export_only:
        n = C.export_public_csv(done, calls, byid, Path(args.export_csv))
        print(f"[{name}] exported {n} scores from {len(done)}/{len(calls)} calls")
        return

    served = json.loads(urllib.request.urlopen(base_url + "/v1/models", timeout=30).read().decode())
    served_ids = [m.get("id") for m in served.get("data", [])]
    if MODEL not in served_ids:
        raise SystemExit(f"vLLM serves {served_ids}, not {MODEL}")
    todo = [c for c in calls if c["call_id"] not in done][: args.max_calls]
    stats = {"http_err": 0, "parse_fail": 0}

    def run_call(c: dict[str, Any]) -> tuple[dict[str, Any], dict[str, Any] | None, str]:
        cid = c["call_id"]
        prompt = (args.run_dir / "prompts" / args.condition / f"{cid}.md").read_text(encoding="utf-8")
        if C.sha256_text(prompt) != plan["prompt_sha256"][args.condition][cid]:
            raise SystemExit(f"Prompt sha mismatch for {cid}")
        raw = ""
        for attempt in (1, 2, 3):
            payload = build_payload(prompt, cid, attempt)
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
            scores = C.parse_scores([raw], len(c["probe_ids"]))
            if len(scores) == len(c["probe_ids"]):
                rec = {
                    "config": name, "call_id": cid, "batch_id": c["batch_id"], "rot": c["rot"], "condition": c["condition"],
                    "rubric_sha256": rsha, "probe_ids": c["probe_ids"],
                    "scores": {c["probe_ids"][s - 1]: v for s, v in scores.items()},
                    "lane": "local-vllm", "model": resp.get("model"), "attempt": attempt, "seed": payload["seed"],
                    "temperature": TEMPERATURE, "top_p": TOP_P, "usage": resp.get("usage"),
                }
                return c, rec, raw
            stats["parse_fail"] += 1
        return c, None, raw

    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        futs = [pool.submit(run_call, c) for c in todo]
        for fut in as_completed(futs):
            c, rec, raw = fut.result()
            if rec:
                with resf.open("a", encoding="utf-8") as fh:
                    fh.write(json.dumps(rec) + "\n")
                done[c["call_id"]] = rec
                print(f"[{name}] {c['call_id']} OK attempt={rec['attempt']} ({len(done)}/{len(calls)})", flush=True)
            else:
                (out / f"fail_{c['call_id']}.txt").write_text(raw[-2000:], encoding="utf-8")
                print(f"[{name}] {c['call_id']} FAILED after 3 attempts", file=sys.stderr, flush=True)
    (out / "run_stats.json").write_text(json.dumps({**stats, "done": len(done), "total": len(calls)}) + "\n", encoding="utf-8")
    if args.export_csv:
        n = C.export_public_csv(done, calls, byid, Path(args.export_csv))
        print(f"[{name}] exported {n} scores to {args.export_csv}")


if __name__ == "__main__":
    main()
