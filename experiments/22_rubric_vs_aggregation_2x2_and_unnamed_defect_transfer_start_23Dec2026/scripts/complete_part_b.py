"""Build only the missing Part B calls. Never overwrite original call plans."""
import argparse
import hashlib
import json
from pathlib import Path

EXP = Path(__file__).resolve().parents[1]
MANIFEST = next(EXP.parent.glob("10_*/results/probes_manifest_public.json"))


def completion(manifest):
    # 66 registered batches less 40 observed and nine original reversed
    # batches leaves 17 for renames. Balance their sizes, preserving task
    # separation by keeping the two variants of a task adjacent in the list.
    order = [dict(batch_id=b["batch_id"], probe_ids=b["probe_ids"])
             for b in manifest["batches"] if b["batch_id"].startswith("CRIT_ORD")]
    by_id = {r["probe_id"]:r for r in manifest["probes"]}
    renames = sorted((r["task"], k) for k,r in by_id.items() if r["kind"] in {"RN_b","RN_d"})
    names = [k for _, k in renames]
    assert len(names)==38 and len(order)==9
    plan = order + [dict(batch_id=f"UNNAMED_RN_{i:03d}", probe_ids=names[i::17])
                    for i in range(17)]
    for b in plan:
        tasks = [by_id[k]["task"] for k in b["probe_ids"]]
        assert 0 < len(tasks) == len(set(tasks)) <= 5
    assert sum(len(b["probe_ids"]) for b in plan)==83
    return plan


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", type=Path, help="New off-repository JSON file on the pinned host")
    args = ap.parse_args()
    plan = completion(json.loads(MANIFEST.read_text()))
    if args.out:
        dest = args.out.resolve()
        if dest.is_relative_to(EXP.parents[1]):
            raise ValueError("Private prompts must stay off-repository")
        import build_exp22_batches as base
        path = base.C14.PROBES_JSONL
        assert hashlib.sha256(path.read_bytes()).hexdigest() == (
            "7953f3ee7b850a2565e4b168badd27572eccddeb22310b56fecc621f8b5b11b6")
        probes = {r["probe_id"]:r for r in map(json.loads,path.read_text().splitlines())}
        rubric = base.C14.load_rubrics()["ENTAIL_MED3"]
        calls = []
        for b in plan:
            items = [probes[k] for k in b["probe_ids"]]
            prompt = base.build_prompt_with_rubric(rubric,items)
            rows = [dict(slot=i, probe_id=r["probe_id"], kind=r["kind"],
                         task=r["task"], item=r.get("item",""), level=int(r.get("level") or 0))
                    for i,r in enumerate(items,1)]
            calls.append(dict(call_id=b["batch_id"],batch_id=b["batch_id"],items=rows,
                              n_items=len(rows),prompt=prompt,prompt_sha256=base.sha256_text(prompt)))
        with dest.open("x",encoding="utf-8") as f:
            json.dump(calls,f)
    print("Missing plan: 26 batches, 45 reversed ratings, 38 renamings. No inference.")


if __name__=="__main__":
    main()
