"""Check the independent analysis, denominators and actual repeat batch assignment."""
import json
from pathlib import Path
import sys

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent / "results"
sys.path.insert(0, str(HERE))
import collect50
sys.path.pop(0)

PRIMARY = {"expected_minus_margin": "expected_minus_margin",
           "voting_minus_margin": "length_vote_minus_margin",
           "switch_reduction": "single_switch_minus_margin_instability",
           "generated_excess": "generated_switch_minus_repeat"}
METRICS = {"margin":"margin", "expected":"expected", "voting":"length_vote",
           "direct":"single", "switch_label":"single_switch", "repeat_switch":"single_repeat",
           "margin_switch_lower":"strict_opposite", "margin_either_zero":"either_sum_zero",
           "margin_switch_upper":"margin_instability"}


def compare():
    a = json.loads((ROOT / "analysis50.json").read_bytes())
    b = json.loads((ROOT / "verification50.json").read_bytes())
    assert a["test_prompts"] == b["dialogues"] == 800
    assert a["draws"] == b["draws"] == 20000
    assert a["seed"] == b["seed"] == 2026122651
    assert a["audit"]["sha256"] == b["log_sha256"]
    for k in ("input_tokens", "generated_tokens"):
        assert a["audit"][k] == b[k]
    assert a["verdict"]["joint"].lower() == b["margin_claim"]
    assert a["verdict"]["generated"].lower() == b["generated_claim"]
    for k, v in PRIMARY.items():
        other = b["metrics"][v]
        assert a["primary"][k].lower() == other["decision"]
        np.testing.assert_allclose(a["simultaneous95"][k], other["simultaneous95"], atol=1e-12, rtol=0)
    for k, v in {**METRICS, **PRIMARY}.items():
        other = b["metrics"][v]
        lo, hi = (k+"_lower", k+"_upper") if k == "generated_excess" else (k, k)
        low, high = a["metrics"][lo], a["metrics"][hi]
        np.testing.assert_allclose([low[0], high[0]], other["bounds"], atol=1e-12, rtol=0)
        np.testing.assert_allclose([low[1], high[2]], other["marginal95"], atol=1e-12, rtol=0)


def batches():
    rows = list(map(json.loads, (ROOT / "qwen.jsonl").read_text().splitlines()))
    meta = json.loads((ROOT / "qwen.meta.json").read_bytes())
    assert len(rows) == meta["attempts"] == 8800
    assert all(r["cell"].startswith("s") == (i < 1600) for i, r in enumerate(rows))
    plan = [({k: r[k] for k in ("key", "cell", "n", "sha")}, range(r["n"])) for r in rows[1600:]]
    assert plan == sorted(plan, key=lambda p: (p[0]["n"], collect50.sha(json.dumps(p[0]).encode())))
    seen, shapes = {}, {}
    for i, batch in enumerate(collect50.protocol.partition(plan, meta["max_padded_tokens"])):
        assert len({r["key"] for r, ids in batch}) == len(batch)
        for r, ids in batch:
            shapes[r["key"],r["cell"]] = (len(batch), max(len(x) for _, x in batch))
            seen.setdefault(r["key"], {})[r["cell"]] = i
    assert len(seen) == 800
    assert all(len(t) == 9 and t["000"] != t["rep"] for t in seen.values())
    table = {(r["key"],r["cell"]):r for r in rows[1600:]}
    def counts(repeat):
        result = {k:dict(total=0, restricted_changes=0, jointly_readable=0, generated_changes=0)
                  for k in ("same_shape","different_shape")}
        edges = [("000","rep")] if repeat else [(f"{i:03b}",f"{i+2:03b}") for i in (0,1,4,5)]
        for key in seen:
            for u, v in edges:
                a, b = table[key,u], table[key,v]
                same = shapes[key,u] == shapes[key,v]
                stat = result["same_shape" if same else "different_shape"]
                stat["total"] += 1
                first = a["logits"][1] > a["logits"][0]
                second = b["logits"][1] > b["logits"][0]
                # Equal letters select different answers on label exchange.
                stat["restricted_changes"] += (first != second) == repeat
                if a["verdict"] and b["verdict"]:
                    stat["jointly_readable"] += 1
                    stat["generated_changes"] += (a["verdict"] != b["verdict"]) == repeat
        return result
    out = {"repeat":counts(True), "label":counts(False)}
    expected = json.loads((ROOT / "analysis50.json").read_bytes())["counts"]
    for kind in ("repeat", "label"):
        tail = "repeats" if kind == "repeat" else "pairs"
        prefix = "repeat_" if kind == "repeat" else ""
        for name, target in (("restricted_changes",kind+"_switches"),
                             ("jointly_readable","known_generated_"+tail),
                             ("generated_changes","known_generated_"+prefix+"switches")):
            assert sum(d[name] for d in out[kind].values()) == expected[target]
    return out


if __name__ == "__main__":
    compare()
    (ROOT / "batch50.json").write_text(json.dumps(batches(), indent=2)+"\n")
    print("Both analyses agree on all four primary quantities and their intervals.")
