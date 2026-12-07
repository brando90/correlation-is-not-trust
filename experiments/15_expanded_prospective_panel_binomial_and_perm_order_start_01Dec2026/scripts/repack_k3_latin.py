#!/usr/bin/env python3
"""Experiment 15 (2026-12-01): context-safe K <= 3 repack + 3 x 3 Latin-square design.

Builds the private batch plan for all 10 judge configurations from the sealed
Exp 10 probes (SHA-256 pinned). Writes ONLY off-repo (default
/lfs/skampere1/0/brando9/at3747_exp15_run/). The repo receives no prompt text.

Design (PREREG.md, seed = 20261201):
  * CRIT_TR: 30 train items / 10 tasks -> 10 task-disjoint triples (LPT minimax on
    cl100k_base tokens + deterministic swap refinement).
  * Held-out: 45 items / 15 tasks -> 15 task-disjoint triples (a, b, c), balanced on
    the VERB_CRIT (largest) rendering of each item, scored in 5 blocks:
    CRIT_R1 = [a,b,c], CRIT_R2 = [a,b,c], ORD_P2 = [b,c,a], ORD_P3 = [c,a,b],
    VERB_CRIT = [a,b,c] (padded candidates).
  * PROP: 393 property probes -> task-disjoint triples (LPT), split recursively
    K = 3 -> K = 2 + K = 1 -> K = 1 + K = 1 + K = 1 whenever the rendered prompt has
    more than 15,200 cl100k_base tokens.
  * Tokenizer gate (R9): --true-counts <json> (microsoft/phi-4 tokenizer + chat
    template counts per batch, produced on skampere3 by count_phi4_tokens.py, which
    also computes the true-tokenizer recursive split of any batch with input > 15,872).
    A K = 1 item still above the limit is listed in `phi4_excluded_batches` (never
    truncated) and is excluded from phi4_14b_k3 only.
"""
from __future__ import annotations

import argparse
import collections
import hashlib
import json
import random
import re
from pathlib import Path
from typing import Any

SEED = 20261201
K_MAX = 3
PROXY_SPLIT_THRESHOLD = 15_200  # cl100k_base rendered prompt tokens
PHI4_CTX = 16_384
PHI4_MAX_TOKENS = 512
TRUE_INPUT_LIMIT = PHI4_CTX - PHI4_MAX_TOKENS  # 15,872

EXP_DIR = Path(__file__).resolve().parents[1]
REPO_ROOT = EXP_DIR.parents[1]
EXP10_DIR = REPO_ROOT / "experiments/10_prospective_zero_exposure_multi_property_and_order_invariance"
EXP10_PREREG = EXP10_DIR / "PREREG.md"
DEFAULT_PROBES = Path("/lfs/skampere1/0/brando9/at3610_exp10/probes_exp10.jsonl")
DEFAULT_OUT = Path("/lfs/skampere1/0/brando9/at3747_exp15_run")

SHA_PINS = {
    "probes_exp10.jsonl": "7953f3ee7b850a2565e4b168badd27572eccddeb22310b56fecc621f8b5b11b6",
    "probes_manifest_public.json": "d267bd0c3c9817b8a07f50b0ff26a723078632c1d225bb9946529850100012d7",
    "items.jsonl": "ad9ed552fc2ffac6328e6010bf6be82215dd74f1eddd791622d433126877a96c",
    "exp07_summary.json": "fc4cb659a4362849456e8687fafe5326f7e278d4ecd2a45c5948dcc9652ac2eb",
}

HELDOUT_BLOCKS = (
    ("CRIT_R1", (0, 1, 2), "CRIT_HO"),
    ("CRIT_R2", (0, 1, 2), "CRIT_HO"),
    ("ORD_P2", (1, 2, 0), "CRIT_HO"),
    ("ORD_P3", (2, 0, 1), "CRIT_HO"),
    ("VERB_CRIT", (0, 1, 2), "VERB_CRIT"),
)
PROP_KINDS = ("ID1", "ID2", "MS_GOLD", "BUG", "WEAK", "VAC", "OVERC", "FMT", "RN_b", "RN_d", "VERB_GOLD")


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def load_rubric(prereg: Path = EXP10_PREREG) -> str:
    """Verbatim fenced RUBRIC_H1_EXP10 between the BEGIN/END markers of the Exp 10 PREREG."""
    text = prereg.read_text(encoding="utf-8")
    m = re.search(r"<!-- RUBRIC_H1_EXP10_BEGIN -->\s*```text\n(.*?)\n```\s*<!-- RUBRIC_H1_EXP10_END -->", text, re.DOTALL)
    if not m:
        raise SystemExit("RUBRIC_H1_EXP10 fence not found in Exp 10 PREREG")
    return m.group(1)


RUBRIC_H1_EXP10 = load_rubric()
RUBRIC_SHA256 = hashlib.sha256(RUBRIC_H1_EXP10.encode("utf-8")).hexdigest()


def build_prompt(probe_ids: list[str], byid: dict[str, dict[str, Any]]) -> str:
    """Identical to Exp 10 run_prospective_judges.build_prompt (and Exp 11 run_vllm_judges.build_prompt)."""
    pids = probe_ids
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


class Counter_:
    """cl100k_base rendered-prompt token counter (proxy)."""

    def __init__(self, byid: dict[str, dict[str, Any]]):
        import tiktoken

        self.enc = tiktoken.get_encoding("cl100k_base")
        self.byid = byid
        self._cache: dict[tuple[str, ...], int] = {}

    def prompt_tokens(self, pids: list[str]) -> int:
        key = tuple(pids)
        if key not in self._cache:
            self._cache[key] = len(self.enc.encode(build_prompt(list(pids), self.byid), disallowed_special=()))
        return self._cache[key]

    def item_tokens(self, pid: str) -> int:
        # Marginal size of one item block: rendered(K=1) minus the fixed header/tail overhead.
        return self.prompt_tokens([pid])


def lpt_pack(items: list[str], n_bins: int, size: dict[str, int], task: dict[str, str], rng: random.Random, cap: int = K_MAX) -> list[list[str]]:
    """Task-disjoint LPT minimax packing + deterministic pairwise-swap refinement.

    Retries with seeded tie-break perturbations if greedy LPT dead-ends on the
    task-disjoint constraint. Fully deterministic given `rng`.
    """
    for _attempt in range(500):
        tieb = {x: rng.random() for x in items}
        order = sorted(items, key=lambda x: (-size[x], tieb[x]))
        bins: list[list[str]] = [[] for _ in range(n_bins)]
        load = [0] * n_bins
        ok = True
        for x in order:
            cands = [b for b in range(n_bins) if len(bins[b]) < cap and task[x] not in {task[y] for y in bins[b]}]
            if not cands:
                ok = False
                break
            b = min(cands, key=lambda b: (load[b], len(bins[b]), b))
            bins[b].append(x)
            load[b] += size[x]
        if ok:
            return refine_swaps(bins, size, task)
    raise SystemExit("LPT could not find a task-disjoint packing after 500 seeded attempts")


def refine_swaps(bins: list[list[str]], size: dict[str, int], task: dict[str, str]) -> list[list[str]]:
    """Lower the maximum bin load by item swaps between the max bin and any other bin."""
    def load(b: list[str]) -> int:
        return sum(size[x] for x in b)

    improved = True
    while improved:
        improved = False
        loads = [load(b) for b in bins]
        imax = max(range(len(bins)), key=lambda i: (loads[i], -i))
        best = None
        for j in range(len(bins)):
            if j == imax:
                continue
            for xi in bins[imax]:
                for xj in bins[j]:
                    d = size[xi] - size[xj]
                    if d <= 0:
                        continue
                    ni, nj = loads[imax] - d, loads[j] + d
                    if max(ni, nj) >= loads[imax]:
                        continue
                    ti = {task[y] for y in bins[imax] if y != xi}
                    tj = {task[y] for y in bins[j] if y != xj}
                    if task[xj] in ti or task[xi] in tj:
                        continue
                    cand = (max(ni, nj), j, xi, xj)
                    if best is None or cand < best:
                        best = cand
        if best is not None:
            _, j, xi, xj = best
            bins[imax][bins[imax].index(xi)] = xj
            bins[j][bins[j].index(xj)] = xi
            improved = True
    return bins


def split_bin(pids: list[str], tokens_of, limit: int) -> list[list[str]]:
    """Recursive split K=3 -> K=2 + K=1 -> K=1+K=1+K=1 while rendered tokens exceed `limit`.

    The largest item is split off alone first; the remaining items keep their slot order.
    """
    if len(pids) == 1 or tokens_of(pids) <= limit:
        return [list(pids)]
    largest = max(pids, key=lambda p: (tokens_of([p]), p))
    rest = [p for p in pids if p != largest]
    return split_bin(rest, tokens_of, limit) + [[largest]]


def seeded_slot_order(pids: list[str], rng: random.Random) -> list[str]:
    out = list(pids)
    rng.shuffle(out)
    return out


def build_plan(probes: list[dict[str, Any]], true_counts: dict[str, int] | None = None) -> dict[str, Any]:
    byid = {p["probe_id"]: p for p in probes}
    cnt = Counter_(byid)
    task = {p["probe_id"]: p["task"] for p in probes}
    rng = random.Random(SEED)

    # --- CRIT_TR: 30 -> 10 triples
    tr = sorted(p["probe_id"] for p in probes if p["kind"] == "CRIT_TR")
    tr_size = {x: cnt.item_tokens(x) for x in tr}
    tr_bins = lpt_pack(tr, 10, tr_size, task, rng)
    tr_bins = [seeded_slot_order(sorted(b), rng) for b in tr_bins]

    # --- Held-out: 45 items -> 15 triples balanced on the VERB_CRIT rendering (largest of the 5 blocks)
    ho = sorted(p["probe_id"] for p in probes if p["kind"] == "CRIT_HO")
    verb_by_item = {p["item"]: p["probe_id"] for p in probes if p["kind"] == "VERB_CRIT"}
    ho_item = {x: byid[x]["item"] for x in ho}
    ho_size = {x: max(cnt.item_tokens(x), cnt.item_tokens(verb_by_item[ho_item[x]])) for x in ho}
    ho_bins = lpt_pack(ho, 15, ho_size, task, rng)
    ho_triples = [seeded_slot_order(sorted(b), rng) for b in ho_bins]

    # --- PROP: 393 -> ceil(393/3) task-disjoint triples, then recursive split
    prop = sorted(p["probe_id"] for p in probes if p["kind"] in PROP_KINDS)
    prop_size = {x: cnt.item_tokens(x) for x in prop}
    n_prop_bins = -(-len(prop) // K_MAX)
    prop_bins = lpt_pack(prop, n_prop_bins, prop_size, task, rng)
    prop_bins = [seeded_slot_order(sorted(b), rng) for b in prop_bins]
    # deterministic bin order: by first probe id after sort
    prop_bins.sort(key=lambda b: sorted(b)[0])

    batches: list[dict[str, Any]] = []
    for i, b in enumerate(tr_bins):
        batches.append({"batch_id": f"CRIT_TR_{i:03d}", "condition": "CRIT_TR", "order": "forward", "triple": i, "probe_ids": b})
    for cond, perm, kind in HELDOUT_BLOCKS:
        for g, trip in enumerate(ho_triples):
            ids = [trip[k] for k in perm]
            if kind == "VERB_CRIT":
                ids = [verb_by_item[ho_item[x]] for x in ids]
            batches.append({"batch_id": f"{cond}_{g:03d}", "condition": cond, "order": "".join("abc"[k] for k in perm), "triple": g, "probe_ids": ids})
    n_proxy_splits = 0
    for i, b in enumerate(prop_bins):
        parts = split_bin(b, cnt.prompt_tokens, PROXY_SPLIT_THRESHOLD)
        if len(parts) > 1:
            n_proxy_splits += 1
        for j, part in enumerate(parts):
            suffix = "" if len(parts) == 1 else "abc"[j]
            batches.append({"batch_id": f"PROP_{i:03d}{suffix}", "condition": "PROP", "order": "forward", "triple": i, "probe_ids": part})

    # --- Tokenizer gate (true microsoft/phi-4 counts): apply the true-tokenizer recursive splits
    # computed on skampere3 by count_phi4_tokens.py (K=3 -> 2+1 -> 1+1+1 while input > 15,872).
    phi4_excluded: list[str] = []
    gate_splits: list[dict[str, Any]] = []
    if true_counts is not None:
        splits = true_counts.get("splits", {})
        new_batches = []
        for b in batches:
            n_true = true_counts["counts"].get(b["batch_id"])
            if n_true is None:
                raise SystemExit(f"true count missing for {b['batch_id']}")
            if b["batch_id"] not in splits:
                new_batches.append(b)
                continue
            if b["condition"] != "PROP":
                raise SystemExit(f"Held-out/train batch {b['batch_id']} exceeds the true limit ({n_true}); needs a dated amendment")
            parts = splits[b["batch_id"]]
            assert sorted(p for part in parts for p in part) == sorted(b["probe_ids"]), b["batch_id"]
            gate_splits.append({"batch_id": b["batch_id"], "true_tokens": n_true, "parts": [len(x) for x in parts]})
            for j, part in enumerate(parts):
                new_batches.append({**b, "batch_id": f"{b['batch_id']}_g{j}", "probe_ids": part})
        batches = new_batches
        phi4_excluded = list(true_counts.get("excluded_k1", []))

    proxy = {b["batch_id"]: cnt.prompt_tokens(b["probe_ids"]) for b in batches}
    by_cond: dict[str, int] = collections.defaultdict(int)
    for b in batches:
        by_cond[b["condition"]] = max(by_cond[b["condition"]], proxy[b["batch_id"]])
    k1 = [proxy[b["batch_id"]] for b in batches if len(b["probe_ids"]) == 1]
    plan = {
        "seed": SEED,
        "k_max": K_MAX,
        "proxy_tokenizer": "tiktoken cl100k_base",
        "proxy_split_threshold": PROXY_SPLIT_THRESHOLD,
        "true_input_limit": TRUE_INPUT_LIMIT,
        "rubric_sha256": RUBRIC_SHA256,
        "n_batches": len(batches),
        "n_judgments": sum(len(b["probe_ids"]) for b in batches),
        "condition_batches": dict(collections.Counter(b["condition"] for b in batches)),
        "batch_size_hist": dict(collections.Counter(len(b["probe_ids"]) for b in batches)),
        "n_prop_bins_before_split": n_prop_bins,
        "n_prop_bins_split_proxy": n_proxy_splits,
        "proxy_max_tokens_by_condition": dict(by_cond),
        "proxy_max_tokens_overall": max(proxy.values()),
        "proxy_max_tokens_k1": max(k1) if k1 else None,
        "true_counts_applied": true_counts is not None,
        "gate_splits": gate_splits,
        "phi4_excluded_batches": phi4_excluded,
        "proxy_tokens": proxy,
        "batches": batches,
    }
    validate_plan(plan, probes)
    return plan


def validate_plan(plan: dict[str, Any], probes: list[dict[str, Any]]) -> None:
    byid = {p["probe_id"]: p for p in probes}
    batches = plan["batches"]
    ids = [b["batch_id"] for b in batches]
    assert len(ids) == len(set(ids)), "duplicate batch ids"
    for b in batches:
        tasks = [byid[p]["task"] for p in b["probe_ids"]]
        assert len(tasks) == len(set(tasks)), f"batch {b['batch_id']} not task-disjoint"
        assert 1 <= len(b["probe_ids"]) <= K_MAX
    counts = collections.Counter(p for b in batches for p in b["probe_ids"])
    n_expected = {"CRIT_TR": 1, "CRIT_HO": 4, "VERB_CRIT": 1}
    for p in probes:
        exp = n_expected.get(p["kind"], 1)
        assert counts[p["probe_id"]] == exp, f"{p['probe_id']} appears {counts[p['probe_id']]} != {exp}"
    assert plan["n_judgments"] == 648, plan["n_judgments"]
    # Latin square: every held-out item exactly once in slots 1, 2, 3 across R1, P2, P3
    slots: dict[str, set[int]] = collections.defaultdict(set)
    for b in batches:
        if b["condition"] in ("CRIT_R1", "ORD_P2", "ORD_P3"):
            for s, p in enumerate(b["probe_ids"], 1):
                slots[p].add(s)
    assert len(slots) == 45 and all(v == {1, 2, 3} for v in slots.values()), "Latin square violated"
    r1 = {b["triple"]: b["probe_ids"] for b in batches if b["condition"] == "CRIT_R1"}
    r2 = {b["triple"]: b["probe_ids"] for b in batches if b["condition"] == "CRIT_R2"}
    assert r1 == r2, "CRIT_R2 must equal CRIT_R1"


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--probes", default=str(DEFAULT_PROBES))
    ap.add_argument("--out", default=str(DEFAULT_OUT))
    ap.add_argument("--true-counts", default="", help="JSON {batch_id: phi-4 true input tokens} from count_phi4_tokens.py")
    ap.add_argument("--name", default="batches_exp15.json")
    ap.add_argument("--public-plan", default="", help="also write a public plan (ids, conditions, token counts; no text)")
    args = ap.parse_args()

    out = Path(args.out).resolve()
    if out == REPO_ROOT or REPO_ROOT in out.parents:
        raise SystemExit(f"Refusing to write private batch files inside the repo: {out}")
    probes_path = Path(args.probes)
    got = sha256_file(probes_path)
    if got != SHA_PINS["probes_exp10.jsonl"]:
        raise SystemExit(f"probes SHA mismatch {got}")
    probes = [json.loads(l) for l in probes_path.read_text(encoding="utf-8").splitlines() if l.strip()]
    tc = json.loads(Path(args.true_counts).read_text()) if args.true_counts else None
    plan = build_plan(probes, tc)
    plan["probes_sha256"] = got
    out.mkdir(parents=True, exist_ok=True)
    dest = out / args.name
    dest.write_text(json.dumps(plan, indent=1) + "\n", encoding="utf-8")
    summary = {k: v for k, v in plan.items() if k not in ("batches", "proxy_tokens")}
    summary["plan_sha256"] = sha256_file(dest)
    summary["path"] = str(dest)
    if args.public_plan:
        true = (tc or {}).get("counts", {})
        pub = {k: v for k, v in plan.items() if k not in ("batches", "proxy_tokens")}
        pub["private_plan_sha256"] = summary["plan_sha256"]
        pub["true_tokenizer"] = (tc or {}).get("tokenizer")
        pub["true_max_input_tokens"] = max(true.values()) if true else None
        pub["batches"] = [{**b, "proxy_tokens": plan["proxy_tokens"][b["batch_id"]], "true_tokens_phi4": true.get(b["batch_id"])} for b in plan["batches"]]
        Path(args.public_plan).write_text(json.dumps(pub, indent=1) + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=1))


if __name__ == "__main__":
    main()
