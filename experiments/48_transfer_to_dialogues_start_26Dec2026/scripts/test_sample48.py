"""Source-only audit. Set HH48_GZ to the pinned Helpful Base test gzip."""
import csv
import gzip
import hashlib
import json
import os
from pathlib import Path
import unicodedata
from unittest import SkipTest


def normalized(text):
    return " ".join(unicodedata.normalize("NFKC", text).casefold().split())


def digest(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def test_sample48():
    source = Path(os.environ.get("HH48_GZ", Path(__file__).with_name("hh48.gz")))
    if not source.exists() and "HH48_GZ" not in os.environ:
        raise SkipTest("Set HH48_GZ to the unmodified Helpful Base test gzip")
    root = Path(__file__).resolve().parents[1] / "results"
    if Path(__file__).parent.name != "scripts":
        root, = Path("experiments").glob("48_*/results")
    manifest = (root / "manifest.json").read_bytes()
    assert hashlib.sha256(manifest).hexdigest() == "18d2c81771a6d6b340319a1c3fe1a1ad856bb2194faac367eb4739e5a96d4b7e"
    frozen = json.loads(manifest)
    assert hashlib.sha256(source.read_bytes()).hexdigest() == frozen["source"]
    table = (root / "labels.csv").read_bytes()
    assert hashlib.sha256(table).hexdigest() == frozen["hashes"]["labels.csv"]
    labels = list(csv.DictReader(table.decode().splitlines()))

    # The dialogue prefix must be identical before stripping or normalizing it.
    marker = "\n\nAssistant:"
    pool = []
    with gzip.open(source, "rt", encoding="utf-8") as stream:
        for index, record in enumerate(map(json.loads, stream)):
            left, _, best = record["chosen"].rpartition(marker)
            right, _, other = record["rejected"].rpartition(marker)
            if left != right or not left.startswith("\n\nHuman: "):
                continue
            history, best, other = map(str.strip, (left, best, other))
            question = normalized(history.partition(marker)[0].removeprefix("Human:"))
            if not all((question, best, other)) or normalized(best) == normalized(other):
                continue
            if len(history + best + other) <= 3000:
                key = digest("20261226-exp48-" + normalized(history))
                pool.append((key, index, question, history, best, other))

    seen_questions, seen_replies, eligible = set(), set(), []
    for item in sorted(pool):
        replies = set(map(normalized, item[4:]))
        if item[2] not in seen_questions and replies.isdisjoint(seen_replies):
            eligible.append(item)
            seen_questions.add(item[2])
            seen_replies.update(replies)
    assert len(eligible) == frozen["eligible"] == 2098
    selected = eligible[:800]
    assert len(labels) == len({r["key"] for r in labels}) == 800
    assert [r[1] for r in selected] == frozen["rows"]
    assignments = sorted(digest("assignment-" + r[0]) for r in selected)
    blind = hashlib.sha256()
    for r, (key, _, _, history, best, other) in zip(labels, selected):
        first = digest("assignment-" + key) < assignments[400]
        assert r["key"] == key and r["gold"] == ("1" if first else "2")
        pair = [best, other] if first else [other, best]
        assert [len(s) for s in pair] == [int(r["chars_1"]), int(r["chars_2"])]
        entry = dict(key=key, user=history, r1=pair[0], r2=pair[1])
        blind.update((json.dumps(entry, ensure_ascii=False) + "\n").encode())
    assert sum(r["gold"] == "1" for r in labels) == 400
    assert blind.hexdigest() == frozen["hashes"]["blind.jsonl"]
