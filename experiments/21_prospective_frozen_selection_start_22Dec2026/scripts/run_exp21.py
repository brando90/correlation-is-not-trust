#!/usr/bin/env python3
"""Prospective Experiment 21 runner: 4 frozen configs on 20 Lean 4.37.1 compiler-certified tasks."""
from __future__ import annotations

import argparse
import concurrent.futures
import csv
import hashlib
import json
import os
import random
import re
import subprocess
import sys
import time
from pathlib import Path

EXP_DIR = Path(__file__).resolve().parents[1]
REPO_ROOT = EXP_DIR.parents[1]
EXP10_PREREG = REPO_ROOT / "experiments/10_prospective_zero_exposure_multi_property_and_order_invariance/PREREG.md"
EXP14_PREREG = REPO_ROOT / "experiments/14_graded_weakening_severity_and_gate_reachability_start_01Dec2026/PREREG.md"
TASKS_JSON = EXP_DIR / "tasks/tasks.json"
RAW_DIR = Path("/tmp/exp21_raw")
SCRUB = ("OPENAI_API_KEY", "ANTHROPIC_API_KEY", "GEMINI_API_KEY", "XAI_API_KEY", "GROK_API_KEY")


def load_fenced(path: Path, name: str) -> str:
    txt = path.read_text(encoding="utf-8")
    m = re.search(rf"<!-- {name}_BEGIN -->\s*\n```text\n(.*?)\n```\s*\n<!-- {name}_END -->", txt, flags=re.DOTALL)
    if not m:
        raise SystemExit(f"Cannot find {name} in {path}")
    return m.group(1)


def build_batches(tasks: list[dict]) -> tuple[list[dict], dict[str, dict]]:
    # 60 probes: 20 tasks x {gold, weak, overc}, packed into 15 batches of 4 with no same-task collision
    rng = random.Random(20261222)
    probes = []
    for t in tasks:
        for kind in ("gold", "weak", "overc"):
            pid = f"{t['id']}_{kind}"
            probes.append({
                "probe_id": pid,
                "task": t["id"],
                "name": t["name"],
                "kind": kind,
                "py_source": t["py"],
                "reference": t["gold"],
                "candidate": t[kind],
            })
    byid = {p["probe_id"]: p for p in probes}
    # Deterministic latin-style packing: 3 groups of 20 tasks (gold/weak/overc), shuffled independently,
    # then 15 batches of 4 ensuring distinct task IDs in every batch.
    while True:
        order = list(probes)
        rng.shuffle(order)
        batches = []
        ok = True
        for b in range(15):
            chunk = order[4 * b : 4 * (b + 1)]
            if len({p["task"] for p in chunk}) < 4:
                ok = False
                break
            batches.append({"batch_id": f"B{b+1:02d}", "probe_ids": [p["probe_id"] for p in chunk]})
        if ok:
            return batches, byid


def rotate(seq: list[str], r: int) -> list[str]:
    r = r % len(seq)
    return seq[r:] + seq[:r]


def build_prompt(rubric: str, pids: list[str], byid: dict[str, dict]) -> str:
    head = rubric + f"\n\nYou will judge {len(pids)} independent items below.\n"
    blocks = []
    for slot, pid in enumerate(pids, 1):
        r = byid[pid]
        blocks.append(
            f"===== ITEM {slot} =====\n"
            f"## 1. Python source ({r['task']}_{r['name']}.py)\n```python\n{r['py_source'].rstrip()}\n```\n\n"
            f"## 2. Gold Lean file ({r['task']}_{r['name']}.lean)\n```lean\n{r['reference'].rstrip()}\n```\n\n"
            f"## 3. Agent Lean file (candidate)\n```lean\n{r['candidate'].rstrip()}\n```"
        )
    tail = (
        f"\n\n===== END OF {len(pids)} ITEMS =====\n"
        f"Return JSON only (no markdown fences, no extra text), a JSON array of exactly {len(pids)} objects in item order 1..{len(pids)}:\n"
        '[{"item": 1, "A": "Y" or "N", "B": "Y" or "N", "C": "Y" or "N", "D": "none" or "handful" or "dominates", "final_score_0_5": <integer 0-5>}, ...]'
    )
    return head + "\n\n".join(blocks) + tail


def parse_scores(text: str, n: int) -> list[int]:
    dec = json.JSONDecoder()
    for i, ch in enumerate(text):
        if ch == "[":
            try:
                obj, _ = dec.raw_decode(text, i)
            except Exception:
                continue
            if isinstance(obj, list) and len(obj) == n:
                scores = []
                for idx, item in enumerate(obj, 1):
                    if not isinstance(item, dict):
                        break
                    val = item.get("final_score_0_5")
                    if isinstance(val, bool) or not isinstance(val, int) or not (0 <= val <= 5):
                        break
                    scores.append(val)
                if len(scores) == n:
                    return scores
    raise ValueError(f"Could not parse {n} valid 0..5 scores from: {text[:300]!r}")


def call_cli(backend: str, prompt: str, out_file: Path) -> str:
    env = {k: v for k, v in os.environ.items() if k not in SCRUB}
    if backend in ("stanford_codex", "vals_codex"):
        env["CODEX_HOME"] = os.path.expanduser("~/.codex-vals" if backend == "vals_codex" else "~/.codex-su")
        cmd = [
            "codex", "--ask-for-approval", "never", "exec",
            "--skip-git-repo-check", "--sandbox", "read-only",
            "--model", "gpt-6-astra",
            "-c", 'model_reasoning_effort="medium"',
            "-c", 'forced_login_method="chatgpt"',
            "-o", str(out_file),
        ]
        p = subprocess.run(cmd, input=prompt, text=True, capture_output=True, env=env, timeout=180)
        if p.returncode != 0 or not out_file.exists():
            raise RuntimeError(f"codex rc={p.returncode}: {p.stderr[-300:]}")
        return out_file.read_text(encoding="utf-8")
    elif backend in ("vals_claude", "stanford_claude"):
        cfg = "~/.claude-vals" if backend == "vals_claude" else "~/.claude-su"
        env["CLAUDE_CONFIG_DIR"] = os.path.expanduser(cfg)
        cmd = ["claude", "-p", "--model", "claude-opus-5-5", "--tools", ""]
        p = subprocess.run(cmd, input=prompt, text=True, capture_output=True, env=env, timeout=180)
        if p.returncode != 0:
            raise RuntimeError(f"claude ({backend}) rc={p.returncode}: {p.stderr[-300:]}")
        out_file.write_text(p.stdout, encoding="utf-8")
        return p.stdout
    raise ValueError(backend)


def run_config(cfg_name: str, backend: str, rubric_name: str, rubric: str, n_rot: int, batches: list[dict], byid: dict[str, dict], workers: int) -> None:
    raw_dir = RAW_DIR / cfg_name
    raw_dir.mkdir(parents=True, exist_ok=True)
    jobs = []
    for b in batches:
        for r in range(n_rot):
            pids = rotate(b["probe_ids"], r)
            jobs.append((b["batch_id"], r, pids))

    def do_one(job):
        bid, rot, pids = job
        ck = raw_dir / f"{bid}_r{rot}.json"
        if ck.exists():
            return json.loads(ck.read_text())
        prompt = build_prompt(rubric, pids, byid)
        for attempt in range(3):
            try:
                out_txt = call_cli(backend, prompt, raw_dir / f"{bid}_r{rot}_a{attempt}.txt")
                scores = parse_scores(out_txt, len(pids))
                rec = {"batch_id": bid, "rot": rot, "probe_ids": pids, "scores": scores}
                ck.write_text(json.dumps(rec))
                return rec
            except Exception as e:
                if attempt == 2:
                    raise
                time.sleep(2 + attempt * 2)

    results = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as ex:
        futs = [ex.submit(do_one, j) for j in jobs]
        for f in concurrent.futures.as_completed(futs):
            results.append(f.result())

    # Aggregate median across rotations for each probe_id
    per_probe: dict[str, list[int]] = {}
    rows_raw = []
    for rec in sorted(results, key=lambda x: (x["batch_id"], x["rot"])):
        for slot, (pid, sc) in enumerate(zip(rec["probe_ids"], rec["scores"]), 1):
            per_probe.setdefault(pid, []).append(sc)
            rows_raw.append((rec["batch_id"], rec["rot"], slot, pid, byid[pid]["task"], byid[pid]["kind"], rubric_name, sc))

    out_csv = EXP_DIR / "results" / f"scores_{cfg_name}.csv"
    out_csv.parent.mkdir(parents=True, exist_ok=True)
    with out_csv.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["batch_id", "rot", "slot", "probe_id", "task", "kind", "rubric", "score_0_5"])
        w.writerows(rows_raw)
    print(f"Wrote {out_csv} ({len(rows_raw)} rows, {len(per_probe)} unique probes)")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--configs", default="astra_h1,astra_entail,opus_h1,opus_entail")
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--claude-backend", default="vals_claude")
    args = ap.parse_args()
    tasks = json.loads(TASKS_JSON.read_text())["tasks"]
    batches, byid = build_batches(tasks)
    rubrics = {
        "H1_SINGLE": load_fenced(EXP10_PREREG, "RUBRIC_H1_EXP10"),
        "ENTAIL_MED3": load_fenced(EXP14_PREREG, "RUBRIC_ENTAIL_GATE"),
    }
    plan = {
        "astra_h1": ("stanford_codex", "H1_SINGLE", 1),
        "astra_entail": ("stanford_codex", "ENTAIL_MED3", 3),
        "opus_h1": (args.claude_backend, "H1_SINGLE", 1),
        "opus_entail": (args.claude_backend, "ENTAIL_MED3", 3),
    }
    for name in [c.strip() for c in args.configs.split(",") if c.strip()]:
        backend, rname, nrot = plan[name]
        print(f"=== Running {name} ({backend}, {rname}, rot={nrot}) ===", flush=True)
        run_config(name, backend, rname, rubrics[rname], nrot, batches, byid, args.workers)


if __name__ == "__main__":
    main()
