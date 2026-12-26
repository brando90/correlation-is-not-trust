"""No model dependency. Reconstruct the blind cohort and simulate interrupted journals."""
import csv
import importlib.util
import io
import json
import os
from pathlib import Path
import sys

import pytest

HERE = Path(__file__).resolve().parent
EXPERIMENTS = HERE.parents[1]
sys.path.insert(0, str(HERE))
import collect50 as c
import sample50 as s
sys.path.pop(0)


def test_disjoint_assignment():
    def rows(n):
        with next(EXPERIMENTS.glob(f"{n}_*/results/labels.csv")).open() as f:
            entries = list(csv.DictReader(f))
        assert len(entries) == len({r['key'] for r in entries}) == 800
        assert sum(r['gold'] == "1" for r in entries) == 400
        return {r['key'] for r in entries}
    assert rows(50).isdisjoint(rows(48))


@pytest.mark.skipif(not os.getenv("HH48_GZ"), reason="Supply pinned Helpful Base test gzip")
def test_blind_from_source():
    prev = next(EXPERIMENTS.glob("48_*/scripts/sample48.py"))
    spec = importlib.util.spec_from_file_location("prior_dialogues", prev)
    prior = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(prior)
    raw = Path(os.environ["HH48_GZ"]).read_bytes()
    files = s.sample(raw)
    assert c.sha(files['blind.jsonl']) == c.BLIND
    for name in ("manifest.json", "labels.csv"):
        assert files[name] == (HERE.parent / "results" / name).read_bytes()
    seen, texts = set(), set()
    for group in (prior.sample(raw), files):
        labels = list(csv.DictReader(io.StringIO(group['labels.csv'].decode())))
        for row, label in zip(map(json.loads, group["blind.jsonl"].splitlines()), labels, strict=True):
            first = s.clean(row['user'].split("\n\nAssistant:")[0][6:])
            assert first and first not in seen
            seen.add(first)
            assert label["key"] == row["key"] and set(row) == {"key","user","r1","r2"}
            for num in (1, 2):
                reply = row[f"r{num}"]
                assert len(reply) == int(label[f"chars_{num}"])
                assert s.clean(reply) not in texts
                texts.add(s.clean(reply))
    assert (len(seen),len(texts)) == (1600,3200)


def test_text_and_field_orders():
    d = {"user":"history","r1":"early","r2":"late"}
    calls = dict(c.protocol.requests(d, True))
    assert calls["000"] == calls["rep"] and len(calls) == 11
    for i in range(8):
        bits = f"{i:03b}"
        head, raw = calls[bits].split("\n", 1)
        row = json.loads(raw)
        assert list(row)[1:] == list("BA" if i & 2 else "AB")
        assert list(row.values())[1:] == (["late","early"] if i & 4 else ["early","late"])
        assert head.endswith("B or A." if i & 1 else "A or B.")
    assert c.parse(" A\n") == "A" and c.parse("\tB ") == "B"
    for invalid in ("A.", "B because", "A B", "b", "", "1"):
        assert c.parse(invalid) is None


def test_restart_cannot_reissue_or_exceed_limits(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    plan = [({'key':'key', 'cell':code}, []) for code in ('000','rep')]
    config = {'max_padded_tokens':3072, 'model':'frozen'}
    assert c.remaining(plan,config) == plan
    Path("qwen.attempts").write_text("key000\nkeyrep\n")
    Path("qwen.jsonl").write_text(json.dumps(plan[0][0])+'\n')
    with pytest.raises(ValueError):
        c.remaining(plan,config)
    monkeypatch.setenv('RESUME','1')
    assert c.remaining(plan,config) == plan[1:]
    with pytest.raises(ValueError):
        c.remaining(plan,dict(config,model="changed"))
    with Path("qwen.attempts").open("a") as f:
        print("keyrep",file=f)
    with pytest.raises(ValueError, match="limit"):
        c.remaining(plan,config)
