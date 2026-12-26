"""31B tests use published frontier records, a text-free input index and synthetic completions."""
import importlib.util
import json
import os
from pathlib import Path
import shutil
import sys

import numpy as np
import pytest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import analyze31b as a
sys.path.pop(0)
SOURCE = Path(os.environ.get("INPUTS_31B", HERE))
if not (SOURCE / "index.jsonl").exists():
    SOURCE = HERE.parent / "results" / "31b"


@pytest.fixture(scope="module")
def index():
    return a.index_at(SOURCE)


@pytest.fixture(scope="module")
def runner():
    path = a.file("31_*/scripts/run31b.py")
    sys.path.insert(0, str(path.parent))
    spec = importlib.util.spec_from_file_location("collector31", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    sys.path.pop(0)
    return module


@pytest.fixture(autouse=True)
def simulate_seals(monkeypatch):
    monkeypatch.setattr(a, "SEALS", a.SEALS.copy())


def simulate(runner, root, index, model, invalid=None, flat=False):
    if not (root / "index.jsonl").is_file():
        shutil.copy(SOURCE / "index.jsonl", root / "index.jsonl")
    folder = root / model.split("/")[-1]
    folder.mkdir()
    plan = dict(model=model, revision=a.OPEN[model], host="skampere1", versions=runner.VERSIONS,
                sample=runner.SAMPLE, engine=runner.ENGINE, output_token_limit=582*512,
                prompts=a.PROMPTS, index=a.INDEX, amendment=a.AMENDMENT, calls=582,
                collector=a.sha(a.file("31_*/scripts/run31b.py").read_bytes()),
                builder=a.sha(a.file("31_*/scripts/build31b.py").read_bytes()),
                inventory="1"*64, tokens_sha256="2"*64, longest=10, input_tokens=5820,
                wrapper=dict(prefix="<|im_start|>user\n", suffix="<|im_end|>\n<|im_start|>assistant\n",
                             template_kwargs={} if "Coder" in model else dict(enable_thinking=False)))
    raw = runner.b.encode(plan)
    a.SEALS[model] = a.sha(raw)
    (folder / "plan.json").write_bytes(raw)
    records = []
    for i, call in enumerate(index):
        answer = {}
        for r in call["rows"]:
            if "slot" in r:
                score = r["human_correctness"]
                if flat and r.get("split") == "test":
                    score = 0
                answer[str(r["slot"])] = score
            else:
                answer["choice"] = "A" if r["order"] == "good_first" else "B"
        records.append(dict(finish="stop", text=json.dumps(answer) if invalid != i else "malformed"))
    runner.export(folder, (root / "index.jsonl").read_bytes(), records, a.sha(raw))
    return folder


@pytest.mark.parametrize("name,n,k", [("astra_codex", 87, 50), ("opus55_claude", 82, 38)])
def test_reference27(index, name, n, k):
    ref = a.reference()
    rows = a.historical(name, index)
    source = a.file(f"27_*/results/scores_{name}_exp27.csv")
    exact = ref.analyze_judge(source, 20261227)
    result, data = a.replication(ref, rows)
    assert len(a.transfer(rows, data)) == n
    old = exact["human_proper_scores_and_dist"]
    for m in ("RPS", "CE", "TVD_not_proper"):
        assert result["metrics"][m]["point"] == old[m]["point"]
    assert result["metrics"]["delta_RPS"]["point"] == old["delta_RPS_vs_CONST"]["point"]
    for knd, x in result["axioms"].items():
        assert all(x[key] == exact["axioms"][knd][key] for key in ("n", "k", "cp95", "point"))
    assert result["axioms"]["V_contradict"]["k"] == k
    assert result["axioms"]["V_contradict"]["n"] == 90
    idx = np.random.default_rng(20261231).integers(100, size=(2000, 100))
    delta = data["rps"] - ref.item_rps(np.full((100, 5), .2), data["truth"])
    np.testing.assert_allclose(result["metrics"]["delta_RPS"]["ci95"],
                               np.quantile(delta[idx].mean(1), [.025, .975]))


def test_strict_thresholds_and_same_model():
    def ok(delta, point, lower):
        return a.qualifies({"ci95": [-.1, delta]}, {"probe": {"point": point, "ci95": [lower, .9]}})
    assert ok(-.01, .1, .031)
    assert not ok(0., .8, .04)
    assert not ok(-.01, .0999, .04)
    assert not ok(-.01, .1, .03)
    assert not a.qualifies({"ci95": [-.1, -.01]}, {"probe": None})


def test_empty_qualifying_denominator(index, tmp_path, runner):
    folder = simulate(runner, tmp_path, index, next(iter(a.OPEN)), flat=True)
    _, rows, _ = a.exported(folder, index)
    stats, _ = a.replication(a.reference(), rows)
    assert stats["axioms"]["V_contradict"] is None and stats["contradiction"]["eligible"] == 0
    assert stats["metrics"]["Spearman"] is None
    assert stats["metrics"]["Pearson"] is None
    json.dumps(stats, allow_nan=False)


def test_split_and_kind_isolation():
    batches = np.repeat(np.arange(20), 5)
    seen = []
    for tr, te in a.split_ids(batches):
        assert len(tr) == len(te) == 50 and not set(batches[tr]) & set(batches[te])
        seen.append(tuple(tr))
    assert len(seen) == 200
    assert seen == [tuple(i) for i, _ in a.split_ids(batches)]
    values = np.tile(np.arange(5, 0, -1)[:, None], (1, 4)).astype(float)
    rps, corr = np.array([4., 1., 2., 3., 5.]), np.array([0., 0., .6, .9, 0.])
    for k in range(4):
        expected = [1, 3, 4, 2]
        assert a.choose(rps, corr, values, k) == expected
        replaced = values.copy()
        replaced[:, k] = np.nan
        assert a.choose(rps, corr, replaced, k) == expected
    # Equal property means among the two best RPS judges break in fixed order.
    assert a.choose(np.array([1., 0., 3., 3., 3.]), np.ones(5), np.ones((5, 4)), 3) == [1, 0, 0, 0]


def test_full_replay(tmp_path, index, runner):
    for model in a.OPEN:
        simulate(runner, tmp_path, index, model)
    result = a.evaluate(tmp_path)
    json.dumps(result, allow_nan=False)
    assert result["verdict"] == "SUPPORTED"
    assert result["qualified_open_components"] == list(a.OPEN)
    splits = result["descriptive_selection"]
    assert splits["common_natural_prompts"] == 82 and len(splits["excluded_natural_ids"]) == 5
    for k in a.AXIOMS:
        for rule in a.RULES:
            table = splits["by_held_out_kind"][k]["rules"][rule]
            assert sum(table["picks"].values()) == 200
            assert table["outcomes"][k]["defined"] == 200
    for model in a.OPEN:
        assert result["experiment27"][model]["axioms"]["V_contradict"]["n"] == 90
        assert result["experiment27"][model]["axioms"]["V_contradict"]["k"] == 90


@pytest.mark.parametrize("invalid", [0, 120, 320, 408])
def test_incomplete_withholds_verdict(tmp_path, index, runner, invalid):
    for i, model in enumerate(a.OPEN):
        simulate(runner, tmp_path, index, model, invalid=invalid if i == 0 else None)
    result = a.evaluate(tmp_path)
    assert result["verdict"] == "WITHHELD_INCOMPLETE"
    first = next(iter(a.OPEN))
    assert (first in result["experiment27"]) == (invalid != 0)
    splits = result["descriptive_selection"]
    assert splits["available"] == (invalid != 0)
    if invalid:
        assert splits["edited_transfer_available"] == (invalid != 120)
        assert (splits["common_natural_prompts"] < 82) == (invalid >= 320)


def test_missing_model(tmp_path, index, runner):
    model = next(iter(a.OPEN))
    simulate(runner, tmp_path, index, model)
    result = a.evaluate(tmp_path)
    assert result["verdict"] == "WITHHELD_INCOMPLETE"
    assert result["qualified_open_components"] == [model]
    assert not result["descriptive_selection"]["available"]


@pytest.mark.parametrize("bad", ["plan", "status", "id", "label", "swap", "score", "orientation", "short"])
def test_corruption_even_with_recomputed_checksums(tmp_path, index, runner, bad):
    folder = simulate(runner, tmp_path, index, next(iter(a.OPEN)))
    rows = list(map(json.loads, (folder / "rows.jsonl").read_bytes().splitlines()))
    plan = json.loads((folder / "plan.json").read_bytes())
    status = json.loads((folder / "status.json").read_bytes())
    if bad == "plan":
        plan["sample"]["temperature"] = .5
    elif bad == "status":
        status["valid_rows"] -= 1
    elif bad == "id":
        rows[0]["item_id"] = "unknown"
    elif bad == "label":
        rows[0]["human_correctness"] = 9
    elif bad == "swap":
        rows[0], rows[1] = rows[1], rows[0]
    elif bad == "score":
        rows[0]["score_0_4"] = True
    elif bad == "orientation":
        rows[600]["picked_good"] ^= 1
    elif bad == "short":
        rows.pop()
    raw = b"".join(map(runner.b.encode, rows))
    status["rows_sha256"], status["seal"] = a.sha(raw), a.sha(runner.b.encode(plan))
    (folder / "rows.jsonl").write_bytes(raw)
    (folder / "plan.json").write_bytes(runner.b.encode(plan))
    (folder / "status.json").write_bytes(runner.b.encode(status))
    with pytest.raises(ValueError):
        a.exported(folder, index)


def test_mismatched_seal(tmp_path, index, runner):
    model = next(iter(a.OPEN))
    simulate(runner, tmp_path, index, model)
    a.SEALS[model] = "0" * 64
    with pytest.raises(ValueError, match="preflight"):
        a.evaluate(tmp_path)


def test_empty_root_has_no_verdict(tmp_path):
    shutil.copy(SOURCE / "index.jsonl", tmp_path / "index.jsonl")
    with pytest.raises(ValueError, match="No model exports"):
        a.evaluate(tmp_path)
