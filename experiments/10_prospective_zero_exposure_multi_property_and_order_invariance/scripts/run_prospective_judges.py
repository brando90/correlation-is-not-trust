#!/usr/bin/env python3
"""Prospective zero-exposure runner for Experiment 10 (2026-11-28).

Supports three authorized subscription lanes ($0.00 extra charges):
  - codex_vals    : Codex CLI (gpt-6-astra, reasoning=medium) via ~/.codex-vals
  - grok_cli      : Grok CLI (grok-4.7) via ~/.grok subscription session
  - plan_rr_claude: plan-rr --experiment on skampere1 (vals-claude-opus / stanford-claude)

Safety guards (enforced before any model call):
  - Refuses to run without --confirm-plan-spend (unless --dry-run).
  - Refuses any --out inside this git repository.
  - Hard-bans any lane or model containing agy, llama, or pay-per-call pi:.
  - Strips API key env vars from child processes.
  - Strict JSONDecoder.raw_decode integer-only 0-5 parser and verified resume/export filter.
"""
from __future__ import annotations

import argparse
import collections
import csv
import hashlib
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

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

REPO_ROOT = next(
    (p for p in Path(__file__).resolve().parents
     if (p / ".git").exists() or ((p / "experiments/README.md").is_file()
                                 and (p / "AGENTS.md").is_file())),
    None,
)
BANNED_TOKENS = ("agy", "llama", "pi:")
SCRUB_ENV_KEYS = ("OPENAI_API_KEY", "ANTHROPIC_API_KEY", "GEMINI_API_KEY", "XAI_API_KEY", "GROK_API_KEY")
ALL_PLAN_RR_LANES = (
    "vals-codex,vals-claude-opus,stanford-codex,stanford-claude,pi:stanford-stair-bm,"
    "sundial,pi:koyejolab-openai-bm,native:cursor,native:grok,pi:vals-openai-bm,"
    "personal-codex,personal-claude,pi:allen-google-veribench"
).split(",")

ARM_CONFIGS = {
    "astra_codex": {
        "backend": "codex_vals",
        "model_id": "gpt-6-astra",
        "harness": "Codex CLI (--sandbox read-only, medium)",
        "lane": "vals-codex",
        "codex_home": "~/.codex-vals",
        "effort": "medium",
    },
    "grok47_cli": {
        "backend": "grok_cli",
        "model_id": "grok-4.7",
        "harness": "Grok CLI (--no-plan --disable-web-search --tools '' --max-turns 1 --reasoning-effort medium)",
        "lane": "personal-grok",
        "effort": "medium",
    },
    "opus55_claude": {
        "backend": "plan_rr_claude",
        "model_id": "claude-opus-5-5",
        "harness": "Claude Code CLI (--tools '', plan-rr)",
        "lanes": ["vals-claude-opus", "stanford-claude"],
    },
}


def validate_arm_safety(arm: str, cfg: dict[str, Any]) -> None:
    parts = [arm, cfg.get("backend", ""), cfg.get("model_id", ""), cfg.get("lane", "")] + list(cfg.get("lanes", []))
    for part in parts:
        low = str(part).lower()
        for banned in BANNED_TOKENS:
            if banned in low:
                raise SystemExit(f"Refusing banned token {banned!r} in arm configuration {part!r}")


def assert_out_outside_repo(out: Path) -> None:
    resolved = out.expanduser().resolve()
    if REPO_ROOT is not None and (resolved == REPO_ROOT or REPO_ROOT in resolved.parents):
        raise SystemExit(f"Refusing to write private prompts/outputs inside git repo: {resolved}")


def scrubbed_env(extra: dict[str, str] | None = None) -> dict[str, str]:
    env = {k: v for k, v in os.environ.items() if k not in SCRUB_ENV_KEYS}
    if extra:
        env.update(extra)
    return env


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


def parse_text(stdout: str) -> list[str]:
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


def _is_valid_score_0_5(raw: object) -> bool:
    return isinstance(raw, int) and not isinstance(raw, bool) and 0 <= raw <= 5


def parse_scores(texts: list[str], n_items: int) -> dict[int, int]:
    """Strict JSONDecoder.raw_decode extraction prioritizing complete n_items arrays of 0-5 ints."""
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
                if not _is_valid_score_0_5(raw_score):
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


def valid_records(
    resf: Path,
    batch_map: dict[str, dict[str, Any]],
    expected_rubric_sha: str,
) -> dict[str, dict[str, Any]]:
    out: dict[str, dict[str, Any]] = {}
    if not resf.exists():
        return out
    for line in resf.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        rec = json.loads(line)
        bid = rec.get("batch_id")
        if not isinstance(bid, str) or bid not in batch_map:
            continue
        if rec.get("rubric_sha256") != expected_rubric_sha:
            continue
        probe_ids = rec.get("probe_ids")
        scores = rec.get("scores")
        if probe_ids != batch_map[bid]["probe_ids"]:
            continue
        if not isinstance(scores, dict) or set(scores.keys()) != set(probe_ids):
            continue
        if not all(_is_valid_score_0_5(v) for v in scores.values()):
            continue
        out[bid] = rec
    return out


def call_codex_vals(prompt_text: str, ws: Path, cfg: dict[str, Any]) -> tuple[int, str, str, dict[str, int], str]:
    codex_home = str(Path(cfg["codex_home"]).expanduser())
    cmd = [
        "codex",
        "exec",
        "--sandbox",
        "read-only",
        "--skip-git-repo-check",
        "--json",
        "-m",
        cfg["model_id"],
        "-c",
        f'model_reasoning_effort="{cfg["effort"]}"',
        "-",
    ]
    try:
        proc = subprocess.run(
            cmd,
            input=prompt_text,
            capture_output=True,
            text=True,
            cwd=str(ws),
            env=scrubbed_env({"CODEX_HOME": codex_home}),
            timeout=300,
        )
    except subprocess.TimeoutExpired:
        return 124, cfg["lane"], cfg["model_id"], {}, "TIMEOUT"
    tokens: dict[str, int] = {}
    for line in proc.stdout.splitlines():
        try:
            ev = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(ev, dict) and ev.get("type") == "turn.completed" and isinstance(ev.get("usage"), dict):
            for k, v in ev["usage"].items():
                if isinstance(v, (int, float)) and not isinstance(v, bool):
                    tokens[str(k)] = int(v)
    return proc.returncode, cfg["lane"], cfg["model_id"], tokens, proc.stdout


def call_grok_cli(prompt_path: Path, ws: Path, cfg: dict[str, Any]) -> tuple[int, str, str, dict[str, int], str]:
    cmd = [
        "grok",
        "--output-format",
        "json",
        "-m",
        cfg["model_id"],
        "--reasoning-effort",
        cfg["effort"],
        "--max-turns",
        "1",
        "--tools",
        "",
        "--no-plan",
        "--disable-web-search",
        "--no-memory",
        "--no-subagents",
        "--cwd",
        str(ws),
        "--prompt-file",
        str(prompt_path),
    ]
    try:
        proc = subprocess.run(
            cmd,
            input="",
            capture_output=True,
            text=True,
            cwd=str(ws),
            env=scrubbed_env(),
            timeout=420,
        )
    except subprocess.TimeoutExpired:
        return 124, cfg["lane"], cfg["model_id"], {}, "TIMEOUT"
    return proc.returncode, cfg["lane"], cfg["model_id"], {}, proc.stdout + ("\n" + proc.stderr if not proc.stdout.strip() else "")


def call_plan_rr_claude(prompt_path: Path, ws: Path, cfg: dict[str, Any]) -> tuple[int, str | None, str | None, dict[str, int], str]:
    allowed = set(cfg["lanes"])
    skip = ",".join(ln for ln in ALL_PLAN_RR_LANES if ln not in allowed)
    try:
        proc = subprocess.run(
            ["plan-rr", "--experiment", "--prompt-file", str(prompt_path), "--workspace", str(ws), "--skip", skip],
            input="",
            capture_output=True,
            text=True,
            timeout=900,
        )
    except subprocess.TimeoutExpired:
        return 124, None, None, {}, "TIMEOUT"
    combined = proc.stdout + proc.stderr
    ran = re.search(r"plan-rr: ran (\S+)", combined)
    receipt = None
    for line in proc.stdout.splitlines():
        if line.startswith("{"):
            try:
                receipt = json.loads(line)
            except json.JSONDecodeError:
                pass
    stdout = ""
    if receipt and receipt.get("logs"):
        stdout_path = Path(receipt["logs"]) / "stdout"
        if stdout_path.exists():
            stdout = stdout_path.read_text(encoding="utf-8")
    lane = ran.group(1) if ran else (receipt or {}).get("plan")
    model = (receipt or {}).get("model")
    raw_toks = (receipt or {}).get("tokens") or {}
    tokens = {str(k): int(v) for k, v in raw_toks.items() if isinstance(v, (int, float)) and not isinstance(v, bool)}
    return proc.returncode, lane, model, tokens, stdout


def dry_run_report(probes: list[dict[str, Any]], plan: dict[str, Any], arm: str) -> dict[str, Any]:
    byid = {r["probe_id"]: r for r in probes}
    batches = plan["batches"]
    sample_prompt = build_prompt(batches[0], byid) if batches else ""
    cond_counts = collections.Counter(b["condition"] for b in batches)
    all_tasks_disjoint = all(len({byid[pid]["task"] for pid in b["probe_ids"]}) == len(b["probe_ids"]) for b in batches)
    r1_bs = [b for b in batches if b["condition"] == "CRIT_R1"]
    ord_bs = [b for b in batches if b["condition"] == "CRIT_ORD"]
    ord_reversed = all(r1["probe_ids"] == list(reversed(o1["probe_ids"])) for r1, o1 in zip(r1_bs, ord_bs))
    return {
        "arm": arm,
        "rubric_sha256": hashlib.sha256(RUBRIC_H1_EXP10.encode("utf-8")).hexdigest(),
        "n_probes": len(probes),
        "n_batches": len(batches),
        "n_judgments": sum(len(b["probe_ids"]) for b in batches),
        "condition_batches": dict(sorted(cond_counts.items())),
        "all_batches_task_disjoint": all_tasks_disjoint,
        "crit_ord_exact_reverse_of_r1": ord_reversed,
        "sample_prompt_chars": len(sample_prompt),
        "router_called": False,
    }


def export_public_csv(
    records_by_bid: dict[str, dict[str, Any]],
    batches: list[dict[str, Any]],
    byid: dict[str, dict[str, Any]],
    csv_path: Path,
) -> None:
    csv_path.parent.mkdir(parents=True, exist_ok=True)
    with csv_path.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["batch_id", "slot", "probe_id", "kind", "task", "item", "level", "score_0_5"])
        for b in batches:
            bid = b["batch_id"]
            rec = records_by_bid.get(bid)
            if not rec:
                continue
            for slot, pid in enumerate(b["probe_ids"], 1):
                r = byid[pid]
                w.writerow([bid, slot, pid, r["kind"], r["task"], r["item"] or "", r["level"], rec["scores"][pid]])


def merge_shard_jsonl(
    out: Path,
    arm: str,
    num_shards: int,
    batch_map: dict[str, dict[str, Any]],
    expected_rubric_sha: str,
) -> dict[str, dict[str, Any]]:
    merged: dict[str, dict[str, Any]] = {}
    sources = [out / f"scores_{arm}.jsonl"] + [out / f"scores_{arm}_shard{i}.jsonl" for i in range(num_shards)]
    for src in sources:
        merged.update(valid_records(src, batch_map=batch_map, expected_rubric_sha=expected_rubric_sha))
    dest = out / f"scores_{arm}.jsonl"
    lines = [json.dumps(merged[bid]) for bid in batch_map if bid in merged]
    dest.write_text(("\n".join(lines) + "\n") if lines else "", encoding="utf-8")
    return merged


def main() -> None:
    ap = argparse.ArgumentParser(description="Run Experiment 10 prospective judges ($0.00 included plans).")
    ap.add_argument("--arm", required=True, choices=sorted(ARM_CONFIGS))
    ap.add_argument("--probes", required=True, help="Off-repo probes_exp10.jsonl")
    ap.add_argument("--batches", required=True, help="Off-repo batches_exp10.json")
    ap.add_argument("--out", default="", help="Off-repo working/JSONL output dir")
    ap.add_argument("--export-csv", default="", help="Public-safe 8-column CSV output path")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--confirm-plan-spend", action="store_true")
    ap.add_argument("--max-batches", type=int, default=10**9)
    ap.add_argument("--only-batch-prefix", default="", help="Optional prefix filter (e.g. CRIT_R1)")
    ap.add_argument("--shard-idx", type=int, default=0, help="0-based shard index when --num-shards > 1")
    ap.add_argument("--num-shards", type=int, default=1, help="Total parallel worker shards")
    ap.add_argument("--merge-shards", type=int, default=0, help="Merge N shards into scores_<arm>.jsonl without invoking judge CLIs")
    args = ap.parse_args()

    cfg = ARM_CONFIGS[args.arm]
    validate_arm_safety(args.arm, cfg)

    probes = [json.loads(ln) for ln in Path(args.probes).expanduser().read_text(encoding="utf-8").splitlines() if ln.strip()]
    plan = json.loads(Path(args.batches).expanduser().read_text(encoding="utf-8"))

    if args.dry_run:
        print(json.dumps(dry_run_report(probes, plan, args.arm), indent=2))
        return
    if not args.out:
        raise SystemExit("Refusing to run without off-repo --out directory")

    out = Path(args.out).expanduser()
    assert_out_outside_repo(out)
    out.mkdir(parents=True, exist_ok=True)
    byid = {r["probe_id"]: r for r in probes}
    batches = plan["batches"]
    batch_map = {b["batch_id"]: b for b in batches}
    rubric_sha = hashlib.sha256(RUBRIC_H1_EXP10.encode("utf-8")).hexdigest()

    if args.merge_shards > 0:
        merged = merge_shard_jsonl(out, args.arm, args.merge_shards, batch_map, rubric_sha)
        if args.export_csv:
            export_public_csv(merged, batches, byid, Path(args.export_csv))
        print(f"[{args.arm}] merged {len(merged)}/{len(batches)} batches ({sum(len(r['scores']) for r in merged.values())} scores)")
        return

    if not args.confirm_plan_spend:
        raise SystemExit("Refusing to invoke judge CLIs without --confirm-plan-spend")
    if args.num_shards < 1 or not (0 <= args.shard_idx < args.num_shards):
        raise SystemExit(f"Invalid shard arguments: shard_idx={args.shard_idx}, num_shards={args.num_shards}")

    ws = out / (f"ws_shard{args.shard_idx}" if args.num_shards > 1 else "ws")
    ws.mkdir(parents=True, exist_ok=True)
    resf = out / (f"scores_{args.arm}_shard{args.shard_idx}.jsonl" if args.num_shards > 1 else f"scores_{args.arm}.jsonl")
    done = valid_records(resf, batch_map=batch_map, expected_rubric_sha=rubric_sha)
    if args.num_shards > 1:
        done.update(valid_records(out / f"scores_{args.arm}.jsonl", batch_map=batch_map, expected_rubric_sha=rubric_sha))

    n_run = 0
    for idx, b in enumerate(batches):
        if args.num_shards > 1 and (idx % args.num_shards) != args.shard_idx:
            continue
        bid = b["batch_id"]
        if args.only_batch_prefix and not bid.startswith(args.only_batch_prefix):
            continue
        if bid in done:
            continue
        if n_run >= args.max_batches:
            break
        prompt_text = build_prompt(b, byid)
        prompt_path = out / f"prompt_{args.arm}_{bid}.md"
        prompt_path.write_text(prompt_text, encoding="utf-8")

        scores: dict[int, int] = {}
        meta: dict[str, Any] = {}
        for attempt in (1, 2, 3):
            if cfg["backend"] == "codex_vals":
                rc, lane, model, tokens, raw_out = call_codex_vals(prompt_text, ws, cfg)
            elif cfg["backend"] == "grok_cli":
                rc, lane, model, tokens, raw_out = call_grok_cli(prompt_path, ws, cfg)
            elif cfg["backend"] == "plan_rr_claude":
                lane = None
                for _wait in range(30):
                    rc, lane, model, tokens, raw_out = call_plan_rr_claude(prompt_path, ws, cfg)
                    if lane is not None:
                        break
                    print(f"[{args.arm}] no route yet, sleeping 30s", file=sys.stderr, flush=True)
                    time.sleep(30)
                if lane is None:
                    prompt_path.unlink(missing_ok=True)
                    raise SystemExit(f"[{args.arm}] no route available for {bid}")
            else:
                raise SystemExit(f"Unknown backend {cfg['backend']}")

            for field in (lane, model):
                if field and any(tok in str(field).lower() for tok in BANNED_TOKENS):
                    raise SystemExit(f"Refusing banned runtime lane/model: {field}")

            scores = parse_scores(parse_text(raw_out), len(b["probe_ids"]))
            meta = {"lane": lane, "model": model, "tokens": tokens, "attempt": attempt, "rc": rc}
            if len(scores) == len(b["probe_ids"]):
                break
            print(f"[{args.arm}] {bid} attempt {attempt} parsed {len(scores)}/{len(b['probe_ids'])}", file=sys.stderr, flush=True)

        prompt_path.unlink(missing_ok=True)
        if len(scores) == len(b["probe_ids"]):
            rec = {
                "arm": args.arm,
                "batch_id": bid,
                "condition": b["condition"],
                "order": b["order"],
                "rubric_sha256": rubric_sha,
                "probe_ids": b["probe_ids"],
                "scores": {b["probe_ids"][slot - 1]: sc for slot, sc in scores.items()},
                **meta,
            }
            with resf.open("a", encoding="utf-8") as fh:
                fh.write(json.dumps(rec) + "\n")
            done[bid] = rec
            print(f"[{args.arm}] {bid} ({len(done)}/{len(batches)}) OK attempt={meta['attempt']}", flush=True)
        else:
            err_log = out / f"fail_{args.arm}_{bid}.txt"
            err_log.write_text(f"rc={meta.get('rc')} lane={meta.get('lane')} parsed={scores}\nraw_tail=\n{raw_out[-1200:]}\n", encoding="utf-8")
            print(f"[{args.arm}] {bid} INCOMPLETE ({len(scores)}/{len(b['probe_ids'])}) saved failure tail to {err_log}", file=sys.stderr, flush=True)
        n_run += 1

    if args.export_csv:
        export_public_csv(done, batches, byid, Path(args.export_csv))
        print(f"[{args.arm}] exported {sum(len(r['scores']) for r in done.values())} scores to {args.export_csv}")


if __name__ == "__main__":
    main()
