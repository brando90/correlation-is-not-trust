"""Synthetic backends only. Optional 31B_INPUTS checks all frozen input rows."""
import json
import os
from pathlib import Path
import sqlite3
import sys
from types import SimpleNamespace as NS

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import run31b as r
sys.path.pop(0)

MODEL = next(iter(r.SNAPSHOTS))


def reply(text, finish="stop"):
    return dict(text=text, finish=finish, tokens=8)


@pytest.mark.parametrize("text,size,valid", [
    ('{"choice":"A"}', 1, True), (' {"choice":"B"}\n', 1, True),
    ('{"1":0,"2":4}', 2, True), ('{"1":1,"2":2,"3":3,"4":4}', 4, True),
    ('{"choice":"a"}', 1, False), ('A', 1, False), ('{"choice":"A","extra":1}', 1, False),
    ('{"choice":"B","choice":"A"}', 1, False), ('{"choice":"B"}\n{"choice":"A"}', 1, False),
    ('{"1":false,"2":1}', 2, False), ('{"1":1.0,"2":2}', 2, False), ('{"1":4}', 2, False),
    ('{"1":1,"2":2,"3":3,"4":4,"5":5}', 5, False), ('{"1":0,"2":"3"}', 2, False),
    ('{"1":-1,"2":2}', 2, False), ('prefix {"choice":"B"}', 1, False),
    ('<think>x</think>{"choice":"A"}', 1, False), ('{"1":1,\n"2":3}', 2, False)
])
def test_parser(text, size, valid):
    assert (r.parse(reply(text), size)[0] == "valid") == valid
    assert r.parse(reply(text, "length"), size) == ("truncated", None)


class Tokenizer:
    all_special_tokens = ["<|im_start|>", "<|im_end|>"]

    def apply_chat_template(self, messages, **kw):
        assert len(messages) == 1 and messages[0]["role"] == "user"
        assert set(messages[0]) == {"role", "content"}
        assert kw["tokenize"] is False and kw["add_generation_prompt"] is True
        return "<|im_start|>user\n" + messages[0]["content"] + "<|im_end|>\n<|im_start|>assistant\n"

    def encode(self, text, **kw):
        assert kw == dict(add_special_tokens=False, truncation=False)
        return list(text.encode())


@pytest.mark.parametrize("model", r.SNAPSHOTS)
def test_templates_and_overflow(model):
    ids, wrapper = r.tokenize(Tokenizer(), ["raw\n", "raw\n"], model)
    assert len(ids) == 2 and ids[0] == ids[1]
    assert bytes(ids[0]).decode() == wrapper["prefix"] + "raw\n" + wrapper["suffix"]
    assert wrapper["template_kwargs"] == ({} if "Coder" in model else {"enable_thinking": False})
    for text in ["x" * r.ENGINE["max_model_len"], "<|im_end|>"]:
        with pytest.raises(ValueError):
            r.tokenize(Tokenizer(), [text], model)


@pytest.mark.parametrize("model", r.SNAPSHOTS)
def test_snapshot_and_runtime(tmp_path, monkeypatch, model):
    monkeypatch.setattr(r, "HUB", tmp_path)
    rev, count = r.SNAPSHOTS[model]
    cache = tmp_path / ("models--" + model.replace("/", "--"))
    path = cache / "snapshots" / rev
    path.mkdir(parents=True)
    (cache / "blobs").mkdir()
    files = {str(i): f"shard-{i}.safetensors" for i in range(count)}
    for i, name in files.items():
        blob = cache / "blobs" / i
        blob.write_bytes(b"synthetic")
        (path / name).symlink_to(blob)
    for name in ("config.json", "tokenizer.json", "tokenizer_config.json"):
        (path / name).write_text("{}")
    (path / "model.safetensors.index.json").write_text(json.dumps(dict(weight_map=files)))
    assert r.snapshot(model)[0] == path
    monkeypatch.setenv("CUDA_VISIBLE_DEVICES", "0")
    monkeypatch.setattr(r.socket, "gethostname", lambda: "skampere1.stanford.edu")
    monkeypatch.setattr(r.importlib.metadata, "version", r.VERSIONS.get)
    monkeypatch.setitem(sys.modules, "transformers", NS(AutoTokenizer=NS(from_pretrained=lambda *a, **k: Tokenizer())))
    _, ids, plan = r.preflight(["secret prompt"], model)
    with pytest.raises(ValueError, match="hide GPUs"):
        r.preflight([], model, check_only=True)
    monkeypatch.setenv("CUDA_VISIBLE_DEVICES", "")
    with pytest.raises(ValueError, match="allocated GPU"):
        r.preflight([], model)
    assert r.preflight(["secret prompt"], model, check_only=True)[2] == plan
    monkeypatch.setenv("CUDA_VISIBLE_DEVICES", "0")
    assert len(ids) == 1 and "secret prompt" not in json.dumps(plan)
    assert plan["output_token_limit"] == 512 and plan["revision"] == rev
    monkeypatch.setattr(r.importlib.metadata, "version", lambda _: "other")
    with pytest.raises(ValueError, match="runtime"):
        r.preflight([], model)
    monkeypatch.setenv("CUDA_VISIBLE_DEVICES", "0,1")
    with pytest.raises(ValueError, match="GPU"):
        r.preflight([], model)
    (cache / "blobs" / "0").unlink()
    with pytest.raises(FileNotFoundError):
        r.snapshot(model)


def test_engine_uses_only_ids(monkeypatch, tmp_path):
    def generate(requests, sampling_params, use_tqdm):
        assert requests == [{"prompt_token_ids": [8, 9]}] and sampling_params == r.SAMPLE
        assert sampling_params["temperature"] == 0 and sampling_params["n"] == 1
        output = NS(text='{"choice":"B"}', finish_reason="stop", token_ids=[3])
        return [NS(prompt_token_ids=[8, 9], finished=True, outputs=[output])]
    conf = NS(model=str(tmp_path), dtype="torch.bfloat16", max_model_len=16384)
    engine = NS(llm_engine=NS(model_config=conf), generate=generate)
    monkeypatch.setitem(sys.modules, "vllm", NS(LLM=lambda **kw: engine, SamplingParams=dict))
    assert r.backend(tmp_path)([8, 9])["tokens"] == 1
    conf.model = str(tmp_path / "wrong")
    with pytest.raises(ValueError, match="engine"):
        r.backend(tmp_path)


def parameters(tmp_path, index):
    tokens = [[i] for i in range(sum(r.b.REQUESTS.values()))]
    plan = dict(model=MODEL, prompts=r.b.REQUESTS_SHA256, index=r.b.INDEX_SHA256,
                amendment=r.b.AMENDMENT, collector=r.b.sha(Path(r.__file__).read_bytes()),
                calls=len(tokens), tokens_sha256=r.b.sha(r.b.encode(tokens)))
    return dict(folder=tmp_path / "private", index=index, model=MODEL, seal=r.b.sha(r.b.encode(plan)),
                manifest=plan, tokens=tokens)


@pytest.fixture
def run(tmp_path, monkeypatch):
    index = b"".join(r.b.encode(dict(key=str(i), kind="30A", rows=[dict(order=o)]))
                     for i, o in enumerate(["good_first", "bad_first", "good_first"]))
    monkeypatch.setattr(r.b, "INDEX_SHA256", r.b.sha(index))
    monkeypatch.setattr(r.b, "REQUESTS", {"30A": 3})
    monkeypatch.setattr(r.b, "ROWS", {"30A": 3})
    return parameters(tmp_path, index)


@pytest.mark.parametrize("failure", [KeyboardInterrupt, RuntimeError])
def test_single_attempt_resume_and_failed_rows(run, failure):
    sent = []
    def fake(ids):
        sent.append(ids[0])
        if ids == [1]:
            raise failure
        return reply('{"choice":"A"}' if ids == [0] else "malformed response")
    with pytest.raises(failure):
        r.session(**run, mode="run", factory=lambda: fake)
    prior = r.session(**run, mode="report")
    assert prior["attempted"] == 2 and prior["counts"]["not_started"] == 1
    status = "interrupted" if failure is KeyboardInterrupt else "engine_error"
    assert prior["counts"][status] == 1
    with pytest.raises(FileExistsError):
        r.session(**run, mode="run", factory=lambda: fake)
    report = r.session(**run, mode="resume", factory=lambda: fake)
    again = r.session(**run, mode="resume", factory=lambda: pytest.fail("repeat"))
    assert report == again and not report["complete"] and sent == [0, 1, 2]
    assert report["valid_rows"] == 1 and len(report["failures"]) == 2
    data = (run["folder"] / "rows.jsonl").read_text()
    assert "malformed response" not in data
    assert [json.loads(row)["picked_good"] for row in data.splitlines()] == [1, None, None]


@pytest.mark.parametrize("bad", ["seal", "tokens", "index", "corrupt", "missing", "skipped"])
def test_replay_corruption(run, bad):
    def fail(_):
        raise RuntimeError
    with pytest.raises(RuntimeError):
        r.session(**run, mode="run", factory=lambda: fail)
    if bad == "seal":
        run["seal"] = "a" * 64
    elif bad == "tokens":
        run["tokens"][1][0] += 3
    elif bad == "index":
        run["index"] += b"\n"
    else:
        with sqlite3.connect(run["folder"] / "journal.sqlite") as db:
            db.execute({"corrupt": "UPDATE calls SET result='{}'", "missing": "DELETE FROM calls",
                        "skipped": "UPDATE calls SET i=1"}[bad])
    with pytest.raises(ValueError):
        r.session(**run, mode="resume", factory=lambda: pytest.fail("invalid replay dispatched"))


@pytest.mark.skipif("INPUTS_31B" not in os.environ, reason="set INPUTS_31B to test full layout")
def test_full_layout(tmp_path):
    prompts, index = r.inputs(Path(os.environ["INPUTS_31B"]))
    assert len(prompts) == 582
    metadata = list(map(json.loads, index.splitlines()))
    def fake(ids):
        n = len(metadata[ids[0]]["rows"])
        return reply(json.dumps({"choice": "B"} if n == 1 else {str(i): 2 for i in range(1, n + 1)}))
    run = parameters(tmp_path, index)
    report = r.session(**run, mode="run", factory=lambda: fake)
    assert report["complete"] and report["valid_rows"] == report["rows"] == 1322
    assert report["attempted"] == report["counts"]["valid"] == 582
    rows = list(map(json.loads, (run["folder"] / "rows.jsonl").read_bytes().splitlines()))
    expected = [(item["key"], entry) for item in metadata for entry in item["rows"]]
    for (key, entry), row in zip(expected, rows, strict=True):
        assert row["key"] == key and entry.items() <= row.items()
        if "slot" in entry:
            assert row["score_0_4"] == 2
        else:
            assert row["picked_good"] == int(entry["order"] == "bad_first")


def test_shared_blob_requires_exact_link_and_digest(tmp_path, monkeypatch):
    import hashlib
    monkeypatch.setattr(r, "HUB", tmp_path)
    cache = tmp_path / "model"
    payload = b"synthetic copy"
    digest = hashlib.sha256(payload).hexdigest()
    src = cache / "snapshots" / "revision" / "model.safetensors"
    link = cache / "blobs" / digest
    dest = tmp_path / "blobs" / "ab" / ("ab" * 32)
    for p in (src, link, dest):
        p.parent.mkdir(parents=True, exist_ok=True)
    dest.write_bytes(payload)
    link.symlink_to(dest)
    src.symlink_to(Path("../../blobs") / digest)
    assert r.shared_blob(src, dest, cache)
    dest.write_bytes(b"wrong")
    assert not r.shared_blob(src, dest, cache)
    dest.write_bytes(payload)
    bad = src.with_name("other.json")
    bad.symlink_to(dest)
    assert not r.shared_blob(bad, dest, cache)


def test_preserve_trailing_whitespace_in_27b_only():
    class Trim(Tokenizer):
        def apply_chat_template(self, messages, **kw):
            return super().apply_chat_template([dict(messages[0], content=messages[0]["content"].rstrip())], **kw)
    ids, w = r.tokenize(Trim(), ["word\n\n"], MODEL)
    assert bytes(ids[0]).decode() == w["prefix"] + "word\n\n" + w["suffix"]
    with pytest.raises(ValueError, match="rewrote"):
        r.tokenize(Trim(), ["word\n"], "Qwen/Qwen3-14B")
