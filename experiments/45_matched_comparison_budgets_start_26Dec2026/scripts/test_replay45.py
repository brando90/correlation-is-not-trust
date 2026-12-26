"""Controls and independent checks for the matched comparison replay."""
import csv
import gzip
import hashlib
import itertools
import json
import os
from pathlib import Path

import numpy as np
import pytest

import replay45 as a


def test_fixed_budget_by_enumeration():
    # Three prompts. Two score ties, one strict decision. Includes a length tie,
    # reversed votes and a comparison that changes its answer with order.
    scores = np.array([[[1, 1], [3, 4], [3, 3]]])
    choices = np.array([[[0, 0], [0, 1], [1, 1]]])
    lengths = np.array([[1, 2], [5, 6], [4, 4]])
    votes = np.array([0., 1., .25])
    idx = [[0, 1, 2], [0, 1, 1], [0, 2, 2], [1, 1, 1]]
    w = np.array([np.bincount(x, minlength=3) for x in idx]) / 3
    d = a.expected_risks(scores, choices, lengths, votes, w)
    # F chooses lower, lower, random. C chooses higher, random, lower.
    fallback_loss, compare_loss = [1., 0., .5], [0., .5, .75]
    for r, sample in enumerate(idx):
        ties = {j for j, k in enumerate(sample) if k != 1}

        def risk(select):
            return sum((compare_loss if j in select else fallback_loss)[k]
                       for j, k in enumerate(sample)) / 3

        expected = np.mean([risk(select) for select in itertools.combinations(range(3), len(ties))])
        assert d["U"][r, 0] == pytest.approx(expected)
        assert d["T"][r, 0] == pytest.approx(risk(ties))
        assert d["U_minus_T"][r, 0] == pytest.approx(expected - risk(ties))


def test_max_deviation():
    risks = {arm: {g: np.zeros((101, 5)) for g in a.GAINS} for arm in a.ARMS}
    risks["structured"]["F_minus_T"][:, 1] = .1
    risks["structured"]["F_minus_T"][1:, 1] -= .15
    risks["ordinary"]["U_minus_T"][-1, 0] = .9
    assert a.simultaneous_radius(risks) == pytest.approx(.15)


def test_vote_orientation():
    row = dict(response_2="second", all_preferences_unprocessed=[
        dict(strength=s) for s in (-1, -2, 0, 3)])
    assert a.vote_counts(row, "second") == [2, 1, 1]
    assert a.vote_counts(row, "first") == [1, 1, 2]


def test_reject_corrupt_comparisons(tmp_path):
    path = tmp_path / "example.csv"
    header = "pair_id,order,choice,picked_good\n"
    first = "x,good_first,A,1\n"
    second = "x,bad_first,A,0\n"
    for rows in (first, first + first, first + "x,bad_first,A,1\n", second + "y,good_first,A,1\n"):
        path.write_text(header + rows)
        with pytest.raises(ValueError):
            a.read_table(path, {"x": {}}, "structured")


def test_hashes_and_claims():
    result = json.loads((a.HERE / "results/replay45.json").read_text())
    assert len(result["sha256"]) == 16
    for path, digest in result["sha256"].items():
        if not path.endswith(".gz"):
            assert hashlib.sha256((a.EX / path).read_bytes()).hexdigest() == digest
    for arm in result["primary"].values():
        for name, values in arm.items():
            for gain in a.GAINS:
                z = values[gain]
                assert np.allclose(z["simultaneous95"],
                                   z["point"] + np.array([-1, 1]) * result["simultaneous_half_width"])
            counts = result["cost"]["observed"][name]
            assert counts["rules"]["T"] == counts["rules"]["U"]
            assert counts["rules"]["T"]["total_one_order"] == 2*counts["decisions"] + counts["ties"]


@pytest.mark.skipif(not os.getenv("HS2_DIR"), reason="requires public source files")
def test_direct_vote_loss():
    """Recompute all 48 model risk estimates by averaging actual ballot disagreements."""
    result = json.loads((a.HERE / "results/replay45.json").read_text())
    root = Path(os.environ["HS2_DIR"])
    with gzip.open(root / "validation.jsonl.gz") as f:
        val = list(map(json.loads, f))
    with gzip.open(root / "preference.jsonl.gz") as f:
        prefs = {r["prompt"]: r for r in map(json.loads, f) if r["split"] == "val"}
    ids = json.loads(next(a.EX.glob("31_*/results/manifest_exp31a.json")).read_text())["pair_ids"]
    targets = {}
    for k in ids:
        _, hi, lo = k.split("_")
        x, y = val[int(hi)], val[int(lo)]
        r = prefs.get(x["prompt"])
        if r is None:
            assert k in result["missing"]
            continue
        answers = [x["response"], y["response"]]
        raw = [v["strength"] for v in r["all_preferences_unprocessed"]]
        ballots = [None if v == 0 else answers.index(r["response_1" if v < 0 else "response_2"])
                   for v in raw]
        targets[k] = (list(map(len, answers)), ballots)
    assert len(targets) == 86
    assert sum(len(b) for _, b in targets.values()) == result["total_votes"]

    def rows(pattern):
        with next(a.EX.glob(pattern)).open() as f:
            return list(csv.DictReader(f))

    for m in a.MODELS:
        scores = {(r["pair_id"], r["side"]): int(r["score_0_4"])
                  for r in rows(f"33_*/results/scores_{m}_33a_bs1_nat.csv")}
        for arm, pattern in [("ordinary", f"32_*/results/choices_{m}_exp32_pw_vllm.csv"),
                             ("structured", f"33_*/results/choices_{m}_33a_dcj_pw_nat.csv")]:
            choices = {(r["pair_id"], r["order"]): int(r["preferred_side"] == "bad")
                       if arm == "ordinary" else 1 - int(r["picked_good"]) for r in rows(pattern)}
            risks = {k: [] for k in ("S", "C", "L", "F", "T")}
            ties = 0
            for k, (lengths, ballots) in targets.items():
                good, bad = (scores[k, side] for side in ("good", "bad"))
                ties += good == bad
                s = None if good == bad else int(bad > good)
                length = None if lengths[0] == lengths[1] else int(lengths[1] > lengths[0])
                both = [choices[k, o] for o in ("bad_first", "good_first")]
                policies = dict(S=[s], L=[length], C=both, F=[length if s is None else s],
                                T=both if s is None else [s])
                for policy, outputs in policies.items():
                    risks[policy].append(np.mean([.5 if voter is None or answer is None
                                                  else float(answer != voter)
                                                  for voter in ballots for answer in outputs]))
            n = len(targets)
            risks["U"] = [np.mean(risks["C"]) * ties/n + np.mean(risks["F"]) * (n-ties)/n]
            for policy, losses in risks.items():
                expected = result["primary"][arm][m][policy]["point"]
                assert np.mean(losses) == pytest.approx(expected, abs=1e-12)


def test_numerical_replay():
    a.verify()


def test_joint_intervals_by_independent_recalculation():
    """Reconstruct all 20 contrasts with explicit prompt multiplicities."""
    ids, votes, lengths, data, _ = a.numerical_inputs(a.HERE / "results/panel45.csv")
    res = json.loads((a.HERE / "results/replay45.json").read_text())
    keep = votes.sum(axis=1) > 0
    n = int(keep.sum())
    prob = (votes[keep, 2] + votes[keep, 1] / 2) / votes[keep].sum(axis=1)
    freq = np.random.default_rng(2026122645).multinomial(n, np.full(n, 1/n), size=20_000)
    freq = np.vstack((np.ones(n), freq)) / n
    contrasts = []
    for arm in ("ordinary", "structured"):
        values = []
        for j in range(4):
            score = data["scores"][j, keep]
            tie = score[:, 0] == score[:, 1]
            size = lengths[keep]
            signs = np.sign(np.where(tie, size[:, 1] - size[:, 0], score[:, 1] - score[:, 0]))
            by_length = .5 + signs*(.5 - prob)
            by_choice = np.where(data[arm][j, keep].T == 1, 1 - prob, prob).mean(axis=0)
            improvement = by_length - by_choice
            gain = freq @ (tie * improvement)
            allocation = gain - (freq @ tie) * (freq @ improvement)
            values.append(np.stack((allocation, gain)))
        for m, d in zip((*a.MODELS, "panel"), values + [np.mean(values, axis=0)]):
            for label, draws in zip(("U_minus_T", "F_minus_T"), d):
                entry = res["primary"][arm][m][label]
                assert entry["point"] == pytest.approx(draws[0], abs=1e-12)
                assert entry["ci95"] == pytest.approx(np.percentile(draws[1:], [2.5, 97.5]), abs=1e-12)
                contrasts.append(draws[1:] - draws[0])
    q = np.percentile(np.max(np.abs(contrasts), axis=0), 95)
    assert q == pytest.approx(res["simultaneous_half_width"], abs=1e-12)
