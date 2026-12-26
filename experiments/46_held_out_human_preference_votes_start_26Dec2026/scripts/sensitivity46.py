"""Post hoc checks after the primary contrast was negative. No new judgments."""
import csv
import io
import json
import os
from pathlib import Path
import sys

from humans46 import DRAWS, SEED, OUT, build, frozen, sha, summarize


def stratify(rows):
    def size(r):
        return sum(int(r["votes_" + suffix]) for suffix in ("1", "2", "tie"))

    groups = {str(n): [r for r in rows if size(r) == n] for n in sorted({size(r) for r in rows})}
    groups["odd"] = [r for r in rows if size(r) % 2 == 1]
    groups["even"] = [r for r in rows if size(r) % 2 == 0]
    keep = ("ratings", "others", "ratings_minus_others", "tied_majority", "length_ties")
    table = {}
    for key, group in groups.items():
        stats = summarize(group)
        if stats:
            stats["metrics"] = {k: stats["metrics"][k] for k in keep}
        table[key] = stats
    return table


def load(name):
    source = json.loads((OUT / (name + "source.json")).read_text())
    file = OUT / (name + "panel.csv")
    if sha(file.read_bytes()) != source["panel_sha256"]:
        raise ValueError("Panel digest mismatch")
    with file.open(newline="") as stream:
        return list(csv.DictReader(stream))


def main(replay):
    if not replay:
        rows, audit = build(Path(os.environ["HS2_DIR"]), include_exposed=True)
        stream = io.StringIO(newline="")
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
        blob = stream.getvalue().encode()
        audit.update(panel_sha256=sha(blob), post_hoc=True, prior_exposure_filter=False)
        frozen(OUT / "inclusive_panel.csv", blob)
        frozen(OUT / "inclusive_source.json", (json.dumps(audit, sort_keys=True, indent=2) + "\n").encode())
    main_panel, expanded = load(""), load("inclusive_")
    a, b = ({r["key"] for r in pool} for pool in (main_panel, expanded))
    out = dict(post_hoc=True, draws=DRAWS, seed=SEED, shared=len(a & b),
               primary_only=len(a - b), inclusive_only=len(b - a),
               inclusive=summarize(expanded), primary_by_votes=stratify(main_panel),
               inclusive_by_votes=stratify(expanded))
    (OUT / "sensitivity.json").write_text(json.dumps(out, indent=2, allow_nan=False) + "\n")
    print("Post hoc", out["inclusive"]["prompts"], out["inclusive"]["metrics"]["ratings_minus_others"])


if __name__ == "__main__":
    main(sys.argv[1:] == ["--replay"])
