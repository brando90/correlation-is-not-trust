"""Draw disjoint first turns and freeze the next 800 conversations before inference."""
from collections import Counter
import csv
import gzip
import hashlib
import io
import json
import os
from pathlib import Path
import sys
import unicodedata

RAW = "8be3fc1a13b27901631696f2be6f184c799f1baeaf145f53ac5db24960adc37b"


def digest(data):
    return hashlib.sha256(data).hexdigest()


def clean(s):
    return " ".join(unicodedata.normalize("NFKC", s).casefold().split())


def sample(raw):
    if digest(raw) != RAW:
        raise ValueError("Expected the pinned Helpful Base test file")
    reasons = Counter()
    pool = []
    sep = "\n\nAssistant:"
    for i, line in enumerate(gzip.decompress(raw).splitlines()):
        d = json.loads(line)
        x, y = [d[k].rsplit(sep, 1) for k in ("chosen", "rejected")]
        if len(x) != 2 or len(y) != 2 or x[0] != y[0] or not x[0].startswith("\n\nHuman: "):
            reasons["context"] += 1
            continue
        history, a, b = x[0].strip(), x[1].strip(), y[1].strip()
        first = clean(history.split(sep)[0][6:])
        if not first or not a or not b or clean(a) == clean(b):
            reasons["empty_or_same"] += 1
            continue
        if len(history) + len(a) + len(b) > 3000:
            reasons["length"] += 1
            continue
        key = digest(("20261226-exp48-" + clean(history)).encode())
        pool.append((key, i, first, history, a, b))
    selected = []
    seen, responses = set(), set()
    for key, i, first, history, a, b in sorted(pool):
        if first in seen or clean(a) in responses or clean(b) in responses:
            reasons["repeated_first_or_answer"] += 1
            continue
        selected.append((key, i, history, a, b))
        seen.add(first)
        responses.update([clean(a), clean(b)])
    rows = selected[800:1600]
    assert len(rows) == 800
    # Assign the chosen response to position one in exactly half the prompts.
    pos1 = {r[0] for r in sorted(rows, key=lambda r: digest(("assignment-" + r[0]).encode()))[:400]}
    table, blind = io.StringIO(), io.StringIO()
    writer = csv.writer(table, lineterminator="\n")
    writer.writerow(("key", "gold", "chars_1", "chars_2"))
    for key, i, user, a, b in rows:
        if key not in pos1:
            a, b = b, a
        writer.writerow((key, 1 if key in pos1 else 2, len(a), len(b)))
        print(json.dumps(dict(key=key, user=user, r1=a, r2=b), ensure_ascii=False), file=blind)
    files = {"labels.csv": table.getvalue().encode(), "blind.jsonl": blind.getvalue().encode()}
    manifest = dict(source=RAW, rows=[r[1] for r in rows], excluded=reasons, eligible=len(selected),
                    hashes={k: digest(v) for k, v in files.items()})
    files["manifest.json"] = (json.dumps(manifest, indent=2) + "\n").encode()
    return files


if __name__ == "__main__":
    os.umask(0o077)
    root = Path(sys.argv[2]).resolve()
    if root.is_relative_to(Path(__file__).resolve().parents[3]):
        raise ValueError("Keep text outside repository")
    root.mkdir(parents=True, exist_ok=True)
    for name, value in sample(Path(sys.argv[1]).read_bytes()).items():
        p = root / name
        if not p.exists():
            with p.open("xb") as stream:
                stream.write(value)
        assert p.read_bytes() == value
        print(name, digest(value))
