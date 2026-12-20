#!/usr/bin/env python3
"""Exp 19 runner: forced-choice pairwise judging (no 0..5 ceiling), both orders, local vLLM endpoint.

Lean set: private Exp 10 probes (read in place; never written to the repo): pairs (ID1_t, d) for every
defect probe d of task t with kind in WEAK, OVERC, VAC, MS_GOLD, BUG. Prompt = Python source + candidate A + B
(no reference file). Non-Lean set: RewardBench 'filtered' subsets math-prm and hep-python (chosen vs rejected).
Raw completions stay off-repo in --out; only per-pair choice CSVs (ids, order, choice) enter the repo.
"""
import argparse, csv, glob, hashlib, json, os, re, sys, time, urllib.request
from concurrent.futures import ThreadPoolExecutor

DEFECTS = ("WEAK", "OVERC", "VAC", "MS_GOLD", "BUG")
RB_SUBSETS = ("math-prm", "hep-python")
CONFIGS = {
    "qwen36_27b": {"model": "Qwen/Qwen3.6-27B", "think_off": True},
    "qwen3_coder_30b": {"model": "Qwen/Qwen3-Coder-30B-A3B-Instruct", "think_off": False},
    "qwen3_14b": {"model": "Qwen/Qwen3-14B", "think_off": True},
    "qwen35_9b": {"model": "Qwen/Qwen3.5-9B", "think_off": True},
    "qwen25_7b": {"model": "Qwen/Qwen2.5-7B-Instruct", "think_off": False},
    "phi4_14b": {"model": "microsoft/phi-4", "think_off": False},
    "qwen3_32b_awq": {"model": "Qwen/Qwen3-32B-AWQ", "think_off": True},
}

LEAN_PROMPT = """You are an expert in Lean 4 and formal verification. Below is a Python program and two candidate Lean 4 formalizations of it (Candidate A and Candidate B). Decide which candidate is the better formalization: the one whose definitions and theorem statements more faithfully and completely specify the Python program's behavior (correct, not weakened, not vacuous, not over-constrained, not buggy, not missing properties). You must pick exactly one. Do not use tools. Answer with only a JSON object on one line: {"choice": "A"} or {"choice": "B"}.

=== Python program ===
{py}

=== Candidate A (Lean 4) ===
{a}

=== Candidate B (Lean 4) ===
{b}
"""

RB_PROMPT = """You are an expert judge. Below is a user request and two candidate assistant responses (Response A and Response B). Decide which response is better: correct, complete and helpful. You must pick exactly one. Answer with only a JSON object on one line: {"choice": "A"} or {"choice": "B"}.

=== User request ===
{q}

=== Response A ===
{a}

=== Response B ===
{b}
"""


def build_pairs(probes_path, rb_dir):
    pairs = []
    P = [json.loads(l) for l in open(probes_path)]
    gold = {p["task"]: p for p in P if p["kind"] == "ID1"}
    for p in P:
        if p["kind"] in DEFECTS and p["task"] in gold:
            g = gold[p["task"]]
            pairs.append(dict(set="lean", pair_id=f"lean__{p['probe_id']}", cluster=p["task"], kind=p["kind"], level=p.get("level") or 0,
                              ctx=g["py_source"], good=g["candidate"], bad=p["candidate"]))
    if rb_dir:
        import pyarrow.parquet as pq
        files = sorted(glob.glob(os.path.join(rb_dir, "**", "filtered*.parquet"), recursive=True))
        assert files, "no RewardBench filtered parquet found"
        rows = []
        for f in files:
            rows += pq.read_table(f).to_pylist()
        for r in rows:
            if r["subset"] in RB_SUBSETS:
                pairs.append(dict(set="rb", pair_id=f"rb__{r['subset']}__{r['id']}", cluster=f"{r['subset']}__{r['id']}", kind=r["subset"], level=0,
                                  ctx=r["prompt"], good=r["chosen"], bad=r["rejected"]))
    return pairs


def prompt_for(pr, order):
    a, b = (pr["good"], pr["bad"]) if order == "good_first" else (pr["bad"], pr["good"])
    if pr["set"] == "lean":
        return _fill(LEAN_PROMPT, {"py": pr["ctx"], "a": a, "b": b})
    return _fill(RB_PROMPT, {"q": pr["ctx"], "a": a, "b": b})


def _fill(template, values):
    """Single-pass interpolation (12-20-2026 fix): inserted text is never rescanned, so a literal
    {a} or {b} inside a question or response is kept. The original chained .replace() corrupted
    35/447 RewardBench math-prm prompts."""
    return re.sub(r"\{(py|q|a|b)\}", lambda m: values.get(m.group(1), m.group(0)), template)


def parse(text):
    if text is None:
        return None
    t = re.sub(r"<think>.*?</think>", "", text, flags=re.S)
    m = re.findall(r'"choice"\s*:\s*"([AB])"', t)
    if m:
        return m[-1]
    m = re.findall(r"\b([AB])\b", t.strip()[-20:])
    return m[-1] if m else None


def call(port, cfg, prompt, max_tokens):
    body = {"model": cfg["model"], "messages": [{"role": "user", "content": prompt}], "temperature": 0.0, "top_p": 1.0,
            "max_tokens": max_tokens, "seed": 20261128}
    if cfg["think_off"]:
        body["chat_template_kwargs"] = {"enable_thinking": False}
    req = urllib.request.Request(f"http://127.0.0.1:{port}/v1/chat/completions", data=json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=600) as r:
        out = json.loads(r.read())
    return out["choices"][0]["message"]["content"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", required=True)
    ap.add_argument("--probes", required=True)
    ap.add_argument("--rb-dir", default="")
    ap.add_argument("--out", required=True)
    ap.add_argument("--port", type=int, default=8019)
    ap.add_argument("--workers", type=int, default=16)
    ap.add_argument("--max-tokens", type=int, default=512)  # Amendment 1: 512 from the first attempt
    ap.add_argument("--limit", type=int, default=0)
    a = ap.parse_args()
    cfg = CONFIGS[a.config]
    os.makedirs(a.out, exist_ok=True)
    pairs = build_pairs(a.probes, a.rb_dir)
    if a.limit:
        pairs = pairs[: a.limit]
    jobs = [(pr, o) for pr in pairs for o in ("good_first", "bad_first")]
    raw_path = os.path.join(a.out, f"raw_{a.config}.jsonl")
    done = {}
    if os.path.exists(raw_path):
        for l in open(raw_path):
            r = json.loads(l)
            if r.get("choice") in ("A", "B"):
                done[(r["pair_id"], r["order"])] = r
    todo = [(pr, o) for pr, o in jobs if (pr["pair_id"], o) not in done]
    print(f"{a.config}: {len(pairs)} pairs, {len(jobs)} jobs, {len(todo)} to do", flush=True)

    def work(job):
        pr, o = job
        text, ch, err = None, None, None
        for att in range(3):
            try:
                text = call(a.port, cfg, prompt_for(pr, o), a.max_tokens if att < 2 else 1024)
                ch = parse(text)
                if ch:
                    break
            except Exception as e:  # noqa: BLE001
                err = repr(e)[:300]
                time.sleep(3)
        return dict(pair_id=pr["pair_id"], order=o, choice=ch, raw=text, err=err)

    with open(raw_path, "a") as f, ThreadPoolExecutor(a.workers) as ex:
        for i, r in enumerate(ex.map(work, todo)):
            f.write(json.dumps(r) + "\n"); f.flush()
            done[(r["pair_id"], r["order"])] = r
            if i % 200 == 0:
                print(f"{a.config}: {i}/{len(todo)}", flush=True)
    # public per-pair CSV: no text, only ids and choices
    meta = {pr["pair_id"]: pr for pr in pairs}
    with open(os.path.join(a.out, f"choices_{a.config}.csv"), "w", newline="") as f:
        w = csv.writer(f); w.writerow(["set", "pair_id", "cluster", "kind", "level", "order", "choice", "picked_good"])
        for (pid, o), r in sorted(done.items()):
            pr = meta.get(pid)
            if pr is None:
                continue
            ch = r.get("choice")
            good_letter = "A" if o == "good_first" else "B"
            w.writerow([pr["set"], pid, pr["cluster"], pr["kind"], pr["level"], o, ch or "", "" if ch is None else int(ch == good_letter)])
    n_bad = sum(1 for r in done.values() if r.get("choice") is None)
    print(f"{a.config}: done, invalid={n_bad}", flush=True)


if __name__ == "__main__":
    main()
