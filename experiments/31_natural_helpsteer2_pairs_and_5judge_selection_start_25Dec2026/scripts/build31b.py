#!/usr/bin/env python3
"""Offline reconstruction of Experiment 31B inputs. Never launches a judge."""
import argparse
import ast
import contextlib
import csv
import gzip
import hashlib
import io
import json
import os
from pathlib import Path
import random
import re
import tempfile
from collections import Counter, defaultdict

HERE = Path(__file__).resolve().parent
EXPS = HERE.parents[1] if HERE.parents[1].name == "experiments" else Path.cwd() / "experiments"
SOURCE = {
    "train": "c0d7e91d738d42e8a08070db26c4c09a9c7631308e1f0fd380ff43d130c9f713",
    "validation": "610eeb5289494d613c4c0f70aade2df8df0b499f3a24e76d232f74e6909d010a",
}
PINS = {
    "27_*/scripts/build_helpsteer2_benchmark.py": "1a48d1a106b7ecde909b885712a05420ac60237940fbd5e32b854f355f116579",
    "27_*/scripts/run_exp27_helpsteer2.py": "3d78b50422a3108b27c594f31b31773f7177f73960bcff8b10b0f4c9841a8288",
    "30_*/scripts/run_exp30a_helpsteer2_pairwise.py": "f88b9714dcd15a79299023eaefbd72df343136aab3b927506cda776766e6aed3",
    "31_*/scripts/build_exp31_natural_pairs.py": "0e91618a97b650cdf152f6c104750fa24107d734710ca385e29969c2e744ab5f",
    "31_*/scripts/run_exp31a_natural_pairs.py": "a462d3415f0c31a84a62bcbed175198f307b522147906bf9554031b46f418876",
    "31_*/PREREG.md": "fb339c77574cbd535f163952a3bbc407c26d7275542fd0989b00c7ad383936c7",
    "27_*/results/exp27_manifest_public.json": "9dade9371cb2f7a5b0d0bc47a806350fff91078f81275f5fc8dd6d29f9440f21",
    "31_*/results/manifest_exp31a.json": "64e64a8408e32b1538d302cc49adb7950a2bf48bad1e2da094a9c810b5170a3e",
}
AMENDMENT = "a6e69ec4d1bf023e1821c4747fb3bdbe0c4da08ebf50339a7eb75f21f73cf7c8"
REQUESTS_SHA256 = "5df9dedd7e8354888f7601ea113bb3aa4847346f54832e88966b41429728d3fc"
INDEX_SHA256 = "382701ef6d34196483f36b02719c115c349eb312f8b5263ab72568169bf357a3"
MODELS = ["Qwen/Qwen3.6-27B", "Qwen/Qwen3-Coder-30B-A3B-Instruct", "Qwen/Qwen3-14B"]
CSV = {
    "27": "27_*/results/scores_{}_exp27.csv",
    "30A": "30_*/results/choices_{}_exp30a.csv",
    "31A_pt": "31_*/results/scores_{}_exp31a_pt.csv",
    "31A_pw": "31_*/results/choices_{}_exp31a_pw.csv",
}
REQUESTS = {"27": 120, "30A": 200, "31A_pt": 88, "31A_pw": 174}
ROWS = {"27": 600, "30A": 200, "31A_pt": 348, "31A_pw": 174}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def checked(path, digest):
    data = path.read_bytes()
    require(sha(data) == digest, f"Unexpected SHA-256 for {path.name}")
    return data


def unique(pattern):
    matches = list(EXPS.glob(pattern))
    require(len(matches) == 1, f"Expected one file matching {pattern}")
    return matches[0]


def frozen_files():
    amendment_dir = HERE.parent if HERE.parent.parent.name == "experiments" else HERE
    checked(amendment_dir / "AMENDMENT_31B.md", AMENDMENT)
    return {Path(p).name: checked(unique(p), h) for p, h in PINS.items()}


def definitions(files, script, names, **bindings):
    """Use only named definitions from hash-pinned code, omitting all launch and path setup."""
    tree = ast.parse(files[script], filename=script)
    wanted = set(names.split())
    tree.body = [n for n in tree.body if
                 (isinstance(n, ast.FunctionDef) and n.name in wanted) or
                 (isinstance(n, ast.Assign) and isinstance(n.targets[0], ast.Name)
                  and n.targets[0].id in wanted)]
    env = dict(re=re, random=random, hashlib=hashlib, json=json, defaultdict=defaultdict, **bindings)
    exec(compile(tree, script, "exec"), env)
    require(wanted <= env.keys(), f"Missing definitions in {script}")
    return env


def replay(files, source, tmp):
    def load_dataset(name, *, split):
        require(name == "nvidia/HelpSteer2" and split in SOURCE, "Unknown data source")
        raw = checked(source / f"{split}.jsonl.gz", SOURCE[split])
        return map(json.loads, gzip.decompress(raw).splitlines())

    split = tmp / "helpsteer2_split.json"
    pairs = tmp / "exp31a_natural_pairs.json"
    manifest = tmp / "exp27_manifest_public.json"
    b27 = definitions(files, "build_helpsteer2_benchmark.py",
                      "SEED YEAR_RE PCT_RE NUM_RE BOOL_PAIRS VERB_PREFIX VERB_SUFFIX make_contradiction main",
                      OUT_DIR=tmp, PUBLIC_MANIFEST=manifest, load_dataset=load_dataset)
    b31 = definitions(files, "build_exp31_natural_pairs.py", "sha12 main",
                      OUT=tmp, OUT_FULL=pairs, EXP27_SPLIT=split, load_dataset=load_dataset)
    with contextlib.redirect_stdout(io.StringIO()):
        b27["main"]()
        b31["main"]()
    for path in [manifest, tmp / "manifest_exp31a.json"]:
        require(path.read_bytes() == files[path.name], f"Reconstructed {path.name} differs")
    data = json.loads(split.read_bytes())
    natural = json.loads(pairs.read_bytes())["pairs"]
    prompts = [x["prompt"].strip() for x in data["train"] + data["test"] + natural]
    require(len(prompts) == len(set(prompts)) == 287, "Unexpected item count or prompt overlap")
    return data, natural


def adapted(rubric, size):
    """Amend just the key range and the example in the last sentence."""
    require(size in (2, 4), "Unexpected natural pointwise batch size")
    example = {"1": 4, "2": 2, "3": 3, "4": 1, "5": 4}
    old_range = '("1".."5")'
    old_example = json.dumps(example)
    require(rubric.count(old_range) == rubric.count(old_example) == 1 and
            rubric.endswith(old_example + "."), "Unexpected Exp 27 JSON instructions")
    short = json.dumps({str(k): example[str(k)] for k in range(1, size + 1)})
    return rubric.replace(old_range, f'("1".."{size}")').replace(old_example, short)


def pairwise(runner, kind, items):
    for item in items:
        if kind == "30A":
            uid = item["item_id"]
            row = dict(item_id=uid, human_correctness=item["correctness"], rule=item["contradict_rule"])
            high, low = item["response"], item["contradict_response"]
        else:
            uid = item["pair_id"]
            row = dict(pair_id=uid, good_correctness=item["good_correctness"],
                       bad_correctness=item["bad_correctness"])
            high, low = item["good_response"], item["bad_response"]
        for order, a, b in [("good_first", high, low), ("bad_first", low, high)]:
            prompt = runner["_fill"](runner["PW_PROMPT"], dict(q=item["prompt"], a=a, b=b))
            yield dict(kind=kind, key=f"{kind}/{uid}/{order}", prompt=prompt, rows=[dict(row, order=order)])


def assemble(files, data, natural):
    r27 = definitions(files, "run_exp27_helpsteer2.py", "RUBRIC_HS2 build_batches format_batch_prompt")
    r30 = definitions(files, "run_exp30a_helpsteer2_pairwise.py", "PW_PROMPT _fill")
    r31 = definitions(files, "run_exp31a_natural_pairs.py", "RUBRIC_HS2 PW_PROMPT _fill build_pointwise_batches")
    require(r30["PW_PROMPT"] == r31["PW_PROMPT"], "Unexpected pairwise template change")
    plan = []
    for batch in r27["build_batches"](data):
        rows = [dict(batch_id=batch["batch_id"], split=batch["split"], probe_kind=batch["probe_kind"],
                     slot=i["slot"], item_id=i["item_id"], human_correctness=i["human_correctness"])
                for i in batch["items"]]
        plan.append(dict(kind="27", key="27/" + batch["batch_id"],
                         prompt=r27["format_batch_prompt"](batch), rows=rows))
    plan.extend(pairwise(r30, "30A", data["test"]))
    historical = r31["RUBRIC_HS2"]
    for batch in r31["build_pointwise_batches"](natural):
        n = len(batch["items"])
        require(n == batch["n_items"] and batch["prompt"].startswith(historical + "\n\n"),
                "Unexpected historical 31A pointwise template")
        prompt = adapted(r27["RUBRIC_HS2"], n) + batch["prompt"][len(historical):]
        rows = [dict(batch_id=batch["batch_id"], probe_kind=batch["probe_kind"], **i)
                for i in batch["items"]]
        plan.append(dict(kind="31A_pt", key="31A_pt/" + batch["batch_id"], prompt=prompt, rows=rows))
    plan.extend(pairwise(r31, "31A_pw", natural))
    return plan


def check_metadata(plan):
    require(Counter(c["kind"] for c in plan) == REQUESTS, "Request counts changed")
    require(len(set(c["key"] for c in plan)) == len(plan), "Duplicate request key")
    for kind, pattern in CSV.items():
        rows = [row for c in plan if c["kind"] == kind for row in c["rows"]]
        require(len(rows) == ROWS[kind], f"Incorrect row count in {kind}")
        for judge in ("astra_codex", "opus55_claude"):
            expected = []
            for row in rows:
                if judge == "opus55_claude" and (
                    row.get("batch_id") in {"NAT_R1_005", "NAT_R1_027", "NAT_ORD_005", "NAT_ORD_027"}
                    or (kind == "31A_pw" and row["pair_id"] == "hs2val_0237_0236")
                ):
                    continue  # Historical refusals affect this cross-check only.
                expected.append({k: str(v) for k, v in row.items()})
            with unique(pattern.format(judge)).open(encoding="utf-8", newline="") as f:
                reader = csv.DictReader(f)
                actual = [{k: r[k] for k in rows[0]} for r in reader]
            require(actual == expected, f"Input metadata mismatch in {kind} for {judge}")


def encode(obj):
    return (json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode()


def artifacts(plan):
    check_metadata(plan)
    # Keep the prompt-only payload separate from the answer key. Only 'prompt' goes to the model.
    requests = b"".join(encode(dict(key=c["key"], prompt=c["prompt"])) for c in plan)
    index = b"".join(encode(dict(key=c["key"], kind=c["kind"], rows=c["rows"],
                                prompt_sha256=sha(c["prompt"].encode()))) for c in plan)
    require(sha(requests) == REQUESTS_SHA256, "Request payloads or order changed")
    require(sha(index) == INDEX_SHA256, "Request metadata changed")
    receipt = dict(status="inputs_only", amendment_sha256=AMENDMENT, sources_sha256=SOURCE,
                   models=MODELS, host="skampere1", engine="vLLM", temperature=0.0,
                   requests_per_model=REQUESTS, rows_per_model=ROWS,
                   requests_sha256=sha(requests), index_sha256=sha(index))
    return {"requests.jsonl": requests, "index.jsonl": index, "receipt.json": encode(receipt)}


def run(source, target, verify=False):
    target = target.resolve()
    require(not target.is_relative_to(EXPS.parent.resolve()), "Use a new directory outside this repository")
    require(not any((p / ".git").exists() for p in (target, *target.parents)), "Use a non-Git directory")
    files = frozen_files()
    with tempfile.TemporaryDirectory(dir=target.parent) as scratch:
        data, natural = replay(files, source, Path(scratch))
    output = artifacts(assemble(files, data, natural))
    if not verify:
        target.mkdir(mode=0o700)
        for name, body in output.items():
            with (target / name).open("xb") as f:
                f.write(body)
    require({p.name for p in target.iterdir()} == set(output), "Unexpected or missing artifact")
    for name, body in output.items():
        path = target / name
        require(not path.is_symlink() and path.is_file() and path.read_bytes() == body,
                f"Inconsistent {name}")
    return output["receipt.json"].decode().strip()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=os.environ.get("HS2_DIR"),
                        required=not os.environ.get("HS2_DIR"))
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--out", type=Path, help="new private directory outside any checkout")
    group.add_argument("--verify", type=Path, help="verify an existing input directory byte for byte")
    args = parser.parse_args()
    print(run(args.source, args.out or args.verify, verify=args.verify is not None))
