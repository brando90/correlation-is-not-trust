"""Numeric equality plus accounting for the actual comparison and rating requests."""
from collections import Counter
import json
from pathlib import Path
import sys

import pytest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import crosscheck52
import collect52
sys.path.pop(0)
ROOT = HERE.parent / "results"


@pytest.mark.skipif(not (ROOT/"analysis52.json").exists(),reason="Awaiting complete numerical export")
def test_replay():
    assert len(crosscheck52.replay()) == 3
    a,b = (json.loads((ROOT / name).read_bytes()) for name in ("analysis52.json","verification52.json"))
    b["primary"]["length_minus_model_rps"]["bounds"][0] += .01
    with pytest.raises(AssertionError):
        crosscheck52.compare(a,b)


def test_builder_and_parser():
    examples = dict(key="pair",user="prompt",r1="early",r2="late")
    dev = dict(collect52.protocol.requests(examples, False))
    test = dict(collect52.protocol.requests(examples, True))
    assert set(dev) == {"s1","s2"} and dev.items() <= test.items()
    assert len(test) == 11 and test["000"] == test["rep"]
    assert collect52.parse(" A ") == "A"
    assert collect52.parse(" B.") is None
    assert collect52.parse("A or B") is None
    assert collect52.parse("") is None


@pytest.mark.skipif(not (ROOT/"qwen.jsonl").exists(),reason="Awaiting complete numerical export")
def test_input_identity():
    old, = ROOT.parents[1].glob("44_*/results/qwen.jsonl")
    def identities(path):
        d = list(map(json.loads,path.read_text().splitlines()))
        counts = Counter(r["cell"] for r in d)
        assert len(d) == 2328 and counts["s1"] == counts["s2"] == 264 and counts["rep"] == 200
        return {(r["key"],r["cell"],r["n"],r["sha"]) for r in d}
    current = identities(ROOT/"qwen.jsonl")
    assert len(current)==2328 and current==identities(old)
