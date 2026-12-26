"""31B offline vLLM collector. Run check before run. Report requires no GPU."""
import argparse
from collections import Counter
import fcntl
import hashlib
import re
import importlib.metadata
import json
import os
from pathlib import Path
import socket
import sqlite3
import sys

import build31b as b

HERE = Path(__file__).resolve().parent
VERSIONS = {"vllm": "0.17.1", "torch": "2.10.0", "transformers": "4.57.6"}
SNAPSHOTS = {
    "Qwen/Qwen3.6-27B": ("1cda14dd71a3f47115850eb790f416f165da1cb5", 15),
    "Qwen/Qwen3-Coder-30B-A3B-Instruct": ("b2cff646eb4bb1d68355c01b18ae02e7cf42d120", 16),
    "Qwen/Qwen3-14B": ("40c069824f4251a91eefaf281ebe4c544efd3e18", 8),
}
HUB = Path("/lfs/skampere1/0/brando9/.cache/huggingface/hub")
ENGINE = dict(dtype="bfloat16", tensor_parallel_size=1, max_model_len=16384, max_num_seqs=1,
              enable_prefix_caching=False, seed=20261225, generation_config="vllm",
              load_format="safetensors", trust_remote_code=False)
SAMPLE = dict(n=1, temperature=0., top_p=1., seed=20261225, max_tokens=512)
require = b.require


def inputs(root):
    """Load prompt text only. Hash the answer index without decoding it until export."""
    amendment = HERE.parent if HERE.parent.parent.name == "experiments" else HERE
    b.checked(amendment / "AMENDMENT_31B.md", b.AMENDMENT)
    payload = b.checked(root / "requests.jsonl", b.REQUESTS_SHA256)
    index = b.checked(root / "index.jsonl", b.INDEX_SHA256)
    receipt = dict(status="inputs_only", amendment_sha256=b.AMENDMENT, sources_sha256=b.SOURCE,
                   models=list(SNAPSHOTS), host="skampere1", engine="vLLM", temperature=0.,
                   requests_per_model=b.REQUESTS, rows_per_model=b.ROWS,
                   requests_sha256=b.REQUESTS_SHA256, index_sha256=b.INDEX_SHA256)
    require((root / "receipt.json").read_bytes() == b.encode(receipt), "input receipt")
    prompts = [json.loads(line)["prompt"] for line in payload.splitlines()]
    require(len(prompts) == sum(b.REQUESTS.values()), "request count")
    return prompts, index


def shared_blob(f, dest, cache):
    """Accept the owner's deduplicated HF cache only with verified file content."""
    if not f.is_symlink():
        return False
    link = f.readlink()
    target = cache / "blobs" / link.name
    if not (link == Path("../../blobs") / link.name and re.fullmatch("[a-f0-9]{64}", link.name)
            and target.is_symlink() and target.resolve(strict=True) == dest
            and re.fullmatch("[a-f0-9]{64}", dest.name)
            and dest.parent == HUB.resolve() / "blobs" / dest.name[:2]
            and dest.stat().st_uid == os.getuid()):
        return False
    digest = hashlib.sha256()
    with dest.open("rb") as stream:
        for buf in iter(lambda: stream.read(8 << 20), b""):
            digest.update(buf)
    return digest.hexdigest() == link.name


def snapshot(model):
    rev, count = SNAPSHOTS[model]
    cache = HUB / ("models--" + model.replace("/", "--"))
    path = cache / "snapshots" / rev
    require(path.resolve(strict=True) == cache.resolve() / "snapshots" / rev, "unexpected snapshot path")
    inventory = {}
    for f in sorted(path.iterdir()):
        if f.suffix not in {".json", ".safetensors", ".jinja", ".txt", ".model", ".tiktoken"}:
            continue
        dest = f.resolve(strict=True)
        if dest.is_dir():
            continue
        require(dest.is_file() and dest.stat().st_size > 0 and
                (dest.parent == path.resolve() or dest.parent == (cache / "blobs").resolve()
                 or shared_blob(f, dest, cache)),
                "invalid snapshot file")
        inventory[f.name] = [dest.name, dest.stat().st_size, dest.stat().st_mtime_ns]
    require({"config.json", "tokenizer_config.json", "tokenizer.json", "model.safetensors.index.json"}
            <= inventory.keys(), "missing model or tokenizer files")
    files = set(json.loads((path / "model.safetensors.index.json").read_bytes())["weight_map"].values())
    require(len(files) == count and files == {k for k in inventory if k.endswith(".safetensors")},
            "incomplete weight shards")
    return path, b.sha(b.encode(inventory))


def tokenize(tokenizer, prompts, model):
    options = {} if "Coder" in model else {"enable_thinking": False}

    def render(text):
        return tokenizer.apply_chat_template([{"role": "user", "content": text}], tokenize=False,
                                             add_generation_prompt=True, **options)

    marker = "CINT_31B_PAYLOAD"
    prefix, suffix = render(marker).split(marker)
    require(prefix.endswith("<|im_start|>user\n") and suffix.startswith("<|im_end|>")
            and "<|im_start|>assistant\n" in suffix, "unexpected chat roles")
    tokens = []
    for text in prompts:
        require(not any(t in text for t in tokenizer.all_special_tokens if t), "reserved token in data")
        wrapped = render(text)
        if model == "Qwen/Qwen3.6-27B" and wrapped == prefix + text.rstrip() + suffix:
            # Preserve all original trailing whitespace in the native wrapper.
            wrapped = prefix + text + suffix
        require(wrapped == prefix + text + suffix, "template rewrote user content")
        ids = tokenizer.encode(wrapped, add_special_tokens=False, truncation=False)
        require(0 < len(ids) <= ENGINE["max_model_len"] - SAMPLE["max_tokens"], "context overflow")
        tokens.append(ids)
    return tokens, dict(prefix=prefix, suffix=suffix, template_kwargs=options)


def preflight(prompts, model, *, check_only=False):
    require(socket.gethostname().split(".")[0] == "skampere1", "wrong host")
    if check_only:
        require(os.environ.get("CUDA_VISIBLE_DEVICES") == "", "hide GPUs for tokenizer check")
    else:
        require(os.environ.get("CUDA_VISIBLE_DEVICES") in tuple("01234567"), "select one allocated GPU")
    require({k: importlib.metadata.version(k) for k in VERSIONS} == VERSIONS, "runtime version")
    path, inventory = snapshot(model)
    from transformers import AutoTokenizer
    tok = AutoTokenizer.from_pretrained(str(path), local_files_only=True, trust_remote_code=False)
    ids, wrapper = tokenize(tok, prompts, model)
    manifest = dict(model=model, revision=SNAPSHOTS[model][0], inventory=inventory, versions=VERSIONS,
                    host="skampere1", engine=ENGINE, sample=SAMPLE, wrapper=wrapper,
                    collector=b.sha(Path(__file__).read_bytes()), builder=b.sha(Path(b.__file__).read_bytes()),
                    prompts=b.REQUESTS_SHA256, index=b.INDEX_SHA256, amendment=b.AMENDMENT,
                    calls=len(ids), input_tokens=sum(map(len, ids)), longest=max(map(len, ids)),
                    output_token_limit=len(ids) * SAMPLE["max_tokens"], tokens_sha256=b.sha(b.encode(ids)))
    return path, ids, manifest


def backend(path):
    from vllm import LLM, SamplingParams
    llm = LLM(model=str(path), tokenizer=str(path), **ENGINE)
    config = llm.llm_engine.model_config
    require(Path(config.model).resolve() == path.resolve() and str(config.dtype) == "torch.bfloat16"
            and config.max_model_len == ENGINE["max_model_len"], "engine model, precision or context")
    params = SamplingParams(**SAMPLE)

    def one(ids):
        output, = llm.generate([{"prompt_token_ids": ids}], sampling_params=params, use_tqdm=False)
        require(list(output.prompt_token_ids) == ids and output.finished, "changed prompt or unfinished")
        candidate, = output.outputs
        return dict(text=candidate.text, finish=candidate.finish_reason, tokens=len(candidate.token_ids))
    return one


def unique(items):
    result = dict(items)
    require(len(result) == len(items), "duplicate field")
    return result


def parse(record, size):
    if record is None:
        return "interrupted", None
    if "error" in record:
        return "engine_error", None
    if record["finish"] != "stop":
        return "truncated" if record["finish"] == "length" else "unfinished", None
    text = record["text"].strip(" \n\r\t")
    if "\n" in text or "\r" in text:
        return "multiline", None
    try:
        obj = json.loads(text, object_pairs_hook=unique)
    except (ValueError, RecursionError):
        return "invalid_json", None
    expected = {"choice"} if size == 1 else {str(i) for i in range(1, size + 1)}
    if not isinstance(obj, dict) or obj.keys() != expected:
        return "wrong_fields", None
    if size == 1 and obj["choice"] not in ("A", "B"):
        return "invalid_choice", None
    if size > 1 and not all(type(x) is int and 0 <= x <= 4 for x in obj.values()):
        return "invalid_score", None
    return "valid", obj


def stamp(seal, i, output):
    return b.sha(b.encode([seal, i, output]))


def replay(db, seal, total):
    records = []
    for i, raw, signature in db.execute("SELECT i, result, signature FROM calls ORDER BY i"):
        require(i == len(records) < total and signature == stamp(seal, i, raw), "invalid checkpoint")
        records.append(json.loads(raw) if raw is not None else None)
    require(db.execute("SELECT seal, used FROM progress").fetchall() == [(seal, len(records))],
            "missing checkpoint records")
    return records


def collect(db, seal, tokens, one):
    start = len(replay(db, seal, len(tokens)))
    for i in range(start, len(tokens)):
        # Commit the sole attempt before dispatch. An orphaned reservation stays consumed.
        with db:
            db.execute("INSERT INTO calls VALUES (?,NULL,?)", (i, stamp(seal, i, None)))
            db.execute("UPDATE progress SET used=used+1")
        try:
            result = one(tokens[i])
            require(isinstance(result["text"], str) and isinstance(result["finish"], str)
                    and type(result["tokens"]) is int and 0 <= result["tokens"] <= SAMPLE["max_tokens"],
                    "invalid engine output")
        except Exception as exc:
            result = {"error": type(exc).__name__}
        raw = b.encode(result).decode()
        with db:
            db.execute("UPDATE calls SET result=?,signature=? WHERE i=? AND result IS NULL",
                       (raw, stamp(seal, i, raw), i))
        if "error" in result:
            raise RuntimeError("engine failure, attempted call consumed")


def export(folder, index, records, seal):
    rows, failures, counts = [], [], Counter()
    for i, line in enumerate(index.splitlines()):
        item = json.loads(line)
        status, answer = (parse(records[i], len(item["rows"])) if i < len(records)
                          else ("not_started", None))
        counts[status] += 1
        if status != "valid":
            failures.append(dict(key=item["key"], reason=status, rows=len(item["rows"])))
        for entry in item["rows"]:
            row = dict(entry, kind=item["kind"], key=item["key"], status=status)
            if "slot" in entry:
                row["score_0_4"] = answer[str(entry["slot"])] if answer else None
            else:
                row["choice"] = answer["choice"] if answer else None
                row["picked_good"] = int((row["choice"] == "A") == (entry["order"] == "good_first")) if answer else None
            rows.append(b.encode(row))
    require(len(rows) == sum(b.ROWS.values()) and sum(counts.values()) == sum(b.REQUESTS.values()), "coverage")
    data = b"".join(rows)
    report = dict(seal=seal, complete=not failures, attempted=len(records), counts=counts,
                  rows=len(rows), valid_rows=len(rows) - sum(f["rows"] for f in failures),
                  rows_sha256=b.sha(data), failures=failures)
    for name, content in [("rows.jsonl", data), ("status.json", b.encode(report))]:
        tmp = folder / (name + ".tmp")
        tmp.write_bytes(content)
        tmp.replace(folder / name)
    return report


def session(folder, seal, index, model, mode, manifest=None, tokens=None, factory=None):
    require(b.sha(index) == b.INDEX_SHA256, "index altered")
    if mode == "run":
        raw = b.encode(manifest)
        require(b.sha(raw) == seal, "seal mismatch")
        folder.mkdir(mode=0o700)  # Refuse to restart over a prior run.
        (folder / "plan.json").write_bytes(raw)
        with sqlite3.connect(folder / "journal.sqlite") as db:
            db.execute("CREATE TABLE calls (i INTEGER PRIMARY KEY, result TEXT, signature TEXT NOT NULL)")
            db.execute("CREATE TABLE progress (seal TEXT NOT NULL, used INTEGER NOT NULL)")
            db.execute("INSERT INTO progress VALUES (?,0)", (seal,))
        db.close()
    require(folder.is_dir() and not folder.is_symlink() and folder.stat().st_uid == os.getuid()
            and not folder.stat().st_mode & 0o077, "unsafe checkpoint directory")
    for name in ("plan.json", "journal.sqlite"):
        require((folder / name).is_file() and not (folder / name).is_symlink(), "missing checkpoint")
    plan = json.loads(b.checked(folder / "plan.json", seal))
    require(plan["model"] == model and plan["prompts"] == b.REQUESTS_SHA256 and plan["index"] == b.INDEX_SHA256
            and plan["amendment"] == b.AMENDMENT and plan["collector"] == b.sha(Path(__file__).read_bytes())
            and plan["calls"] == sum(b.REQUESTS.values()), "wrong plan")
    with (folder / "lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        db = sqlite3.connect((folder / "journal.sqlite").as_uri() + "?mode=rw", uri=True)
        try:
            db.execute("PRAGMA synchronous=FULL")
            require(db.execute("PRAGMA integrity_check").fetchall() == [("ok",)], "journal corrupted")
            records = replay(db, seal, plan["calls"])
            if mode != "report" and len(records) < plan["calls"]:
                require(plan == manifest and len(tokens) == plan["calls"]
                        and b.sha(b.encode(tokens)) == plan["tokens_sha256"], "changed inputs")
                try:
                    collect(db, seal, tokens, factory())
                finally:
                    report = export(folder, index, replay(db, seal, plan["calls"]), seal)
                return report
            return export(folder, index, records, seal)
        finally:
            db.close()


def main():
    os.umask(0o077)
    os.environ.update(HF_HUB_OFFLINE="1", TRANSFORMERS_OFFLINE="1", HF_HUB_DISABLE_TELEMETRY="1",
                      VLLM_NO_USAGE_STATS="1", DO_NOT_TRACK="1")
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("mode", choices=("check", "run", "resume", "report"))
    ap.add_argument("--inputs", type=Path, required=True)
    ap.add_argument("--model", choices=SNAPSHOTS, required=True)
    ap.add_argument("--seal")
    args = ap.parse_args()
    root = args.inputs.resolve(strict=True)
    require(not any((p / ".git").exists() for p in [root, *root.parents]), "private files only outside Git")
    prompts, index = inputs(root)
    folder = root.with_name(root.name + "-" + args.model.split("/")[-1] + "-31b")
    options = {}
    if args.mode != "report":
        path, tokens, manifest = preflight(prompts, args.model, check_only=args.mode == "check")
        seal = b.sha(b.encode(manifest))
        if args.mode == "check":
            print(json.dumps(dict(seal=seal, plan=manifest), indent=2))
            return
        require(args.seal == seal, "run check and use the matching seal")
        options = dict(manifest=manifest, tokens=tokens, factory=lambda: backend(path))
    require(bool(args.seal), "missing seal")
    report = session(folder, args.seal, index, args.model, args.mode, **options)
    print(json.dumps({k: v for k, v in report.items() if k != "failures"}))
    if not report["complete"]:
        sys.exit(2)


if __name__ == "__main__":
    main()
