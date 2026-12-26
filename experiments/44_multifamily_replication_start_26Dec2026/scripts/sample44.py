"""Build the next 264 prompt pairs from the frozen public source files.

Set HS2_DIR, then run python3 -B sample44.py /path/outside/repository.
Only manifest.json and labels.csv are numerical. Keep blind.jsonl local.
"""
import csv
import hashlib
import io
import json
import os
from pathlib import Path
import re
import runpy
import sys

EXPS = Path(__file__).resolve().parents[2]
if EXPS.name != "experiments":
    EXPS = Path.cwd() / "experiments"
PINS = {37: "e8c626f979a9eed94b1041e45eb91a000f2e110e0edd09070aadc71e5e6f8d99",
        43: "2ebce0ac0df3a4af02d2b752794f962c765b911a05cd74773882d59f0e76404f"}


def prior(number):
    blob = next(EXPS.glob(f"{number}_*/results/manifest.json")).read_bytes()
    if hashlib.sha256(blob).hexdigest() != PINS[number]:
        raise ValueError(f"Unexpected manifest {number}")
    return json.loads(blob)


def build(root):
    prepare = runpy.run_path(str(next(EXPS.glob("37_*/scripts/prepare.py"))))
    data = prepare["sources"](root)
    counts, panel = prepare["freeze"](data, train_count=536)
    old = prior(37)
    if (old["inputs"] != prepare["SHA"] or panel[:224] + panel[536:] != old["items"]
            or panel[224:272] != prior(43)["items"]):
        raise ValueError("Prior exposure mismatch")
    items = [dict(item, fold="dev" if j < 64 else "test")
             for j, item in enumerate(panel[272:536])]
    ratings = {(r["prompt"], r["response"]): r["helpfulness"] for r in data["train"]}
    labels, blind = [], []
    issues = {"raw_vote_tie": [], "raw_vote_opposes": [], "selected_vote_differs": [],
              "statement_differs": []}
    votes = statements = selected = 0
    for item in items:
        row = data["preference"][item["row"]]
        p, a, b = row["prompt"], row["response_1"], row["response_2"]
        strength = row["preference_strength"]
        if row["split"] != "train" or not 1 <= abs(strength) <= 3:
            raise ValueError("Source split or aggregate strength mismatch")
        key = item["key"]
        raw = [v["strength"] for v in row["all_preferences_unprocessed"]]
        if not raw or any(v not in range(-3, 4) for v in raw):
            raise ValueError("Invalid raw vote")
        votes += len(raw)
        first = sum(v < 0 for v in raw)
        second = sum(v > 0 for v in raw)
        if first == second:
            issues["raw_vote_tie"].append(key)
        elif (second - first) * strength < 0:
            issues["raw_vote_opposes"].append(key)
        for record in row["three_most_similar_preferences"]:
            selected += 1
            if record["strength"] * strength <= 0:
                issues["selected_vote_differs"].append(key)
            match = re.match(r"@?Response ([12]) is (?:slightly |much |significantly |clearly )?better",
                             record["statement"], re.I)
            if match:
                statements += 1
                if int(match[1]) != (2 if strength > 0 else 1):
                    issues["statement_differs"].append(key)
        labels.append(dict(**item, preference_strength=strength, chars_1=len(a), chars_2=len(b),
                           helpfulness_1=ratings[p, a], helpfulness_2=ratings[p, b],
                           votes_1=first, votes_2=second, votes_tie=raw.count(0)))
        blind.append(dict(key=key, user=p, r1=a, r2=b))
    stream = io.StringIO(newline="")
    writer = csv.DictWriter(stream, fieldnames=list(labels[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(labels)
    files = {"labels.csv": stream.getvalue().encode(),
             "blind.jsonl": "".join(json.dumps(t, ensure_ascii=False) + "\n" for t in blind).encode()}
    result = dict(inputs=prepare["SHA"], prior_manifests=PINS, eligible=counts, items=items,
                  train_slice=[272, 536], positive_preference_favors=2,
                  votes=votes, selected_votes=selected, matched_statements=statements,
                  exceptions=issues, hashes={f: hashlib.sha256(v).hexdigest() for f, v in files.items()})
    files["manifest.json"] = (json.dumps(result, indent=2) + "\n").encode()
    return files


def main(dest):
    dest = dest.resolve()
    if dest.is_relative_to(EXPS.parent.resolve()):
        raise ValueError("Use a local output directory outside the repository")
    os.umask(0o077)
    dest.mkdir(parents=True, exist_ok=True)
    files = build(Path(os.environ["HS2_DIR"]))
    for name, value in files.items():
        path = dest / name
        if path.exists():
            if path.read_bytes() != value:
                raise ValueError(f"Existing freeze differs for {name}")
        else:
            with path.open("xb") as stream:
                stream.write(value)
        print(name, hashlib.sha256(value).hexdigest())
    result = json.loads(files["manifest.json"])
    print({k: result[k] for k in ("eligible", "votes", "selected_votes", "matched_statements", "exceptions")})


if __name__ == "__main__":
    main(Path(sys.argv[1]))
