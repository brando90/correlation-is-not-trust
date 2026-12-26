"""Build and test the score-only anonymous reproduction archive for studies 34–36."""
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[3]
EX = ROOT/"experiments"
A, B, C = (next(EX.glob(f"{n}_*")) for n in (34,35,36))


def build(dest):
    files = {}
    for study, receipt in [(A,"matched"),(B,"transfer"),(C,"comparison")]:
        src = json.loads((study/"results"/(receipt+".json")).read_text())["sha256"]
        for name, digest in src.items():
            data = (EX/name).read_bytes()
            if hashlib.sha256(data).hexdigest()!=digest:
                raise ValueError(f"Input drift: {name}")
            if name.endswith("adjudication_exp32c.json"):
                # Only the categories and identifiers enter the sensitivity test.
                z = json.loads(data)
                data = json.dumps({"pairs":[{k:r[k] for k in ("pair_id","category")}
                                             for r in z["pairs"]]}).encode()
            elif not name.endswith(".csv"):
                raise ValueError(name)
            files["experiments/"+name] = data
        for path in (study/"scripts").glob("*.py"):
            if path.name != "package_replay.py":
                files[str(path.relative_to(ROOT))] = path.read_bytes()
    path = next(EX.glob("27_*/scripts/analyze_exp27.py"))
    files[str(path.relative_to(ROOT))] = path.read_bytes()
    files["LICENSE"] = (ROOT/"LICENSE").read_bytes()
    files["requirements.txt"] = b"numpy==2.2.6\nscipy==1.16.3\nmatplotlib\npytest\n"
    files["replay.sh"] = b"""#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
python3 experiments/34_*/scripts/analyze.py
python3 experiments/34_*/scripts/policy.py
python3 experiments/35_*/scripts/transfer.py
python3 experiments/35_*/scripts/budget.py
python3 experiments/36_*/scripts/compare.py
python3 -m pytest -q experiments/{34,35,36}_*/scripts/test*.py
"""
    files["README.md"] = b"""# Matched decision replay (12-25-2026)

From the extracted directory use Python 3.11 with the packages in requirements.txt.
Run `bash replay.sh`. The scripts print the matched tables and write JSON summaries
in each study's results directory. Run time is CPU only. No model or network is needed
after dependency installation. A tied score or a change of choice across orders
incurs half an error. Study 34 uses ordinary and structured choices on natural pairs and
a separate implementation check on Lean. Study 35 replays comparisons only on ties
using the six fixed open-weight judges, with a post hoc equal-budget control.

Study 36 repeats the comparison on edited and natural responses with no gold file.
This archive covers studies 34 through 36 only. It contains saved numerical judgments,
identifiers and the disputed-pair categories. It omits response text, individual
rater records and prompts. It cannot reproduce inference or independent annotations.
Differences in numerical optimization across platforms can affect the last digits.
"""
    files["SHA256SUMS"] = "".join(f"{hashlib.sha256(data).hexdigest()}  {name}\n"
                                  for name,data in sorted(files.items())).encode()
    tmp = dest.with_suffix(".tmp")
    with zipfile.ZipFile(tmp, "w") as archive:
        for name, data in sorted(files.items()):
            if re.search(rb"/Users/|brando90|brandomiranda|@stanford|/dfs/|/lfs/|github.com/brando|BEGIN PRIVATE KEY",
                         name.encode()+data, re.I):
                raise ValueError(f"Review anonymous packaging of {name}")
            archive.writestr(zipfile.ZipInfo(name),data,compress_type=zipfile.ZIP_DEFLATED)
    with tempfile.TemporaryDirectory() as td:
        with zipfile.ZipFile(tmp) as archive:
            archive.extractall(td)
        subprocess.run(["bash","replay.sh"],cwd=td,check=True,timeout=600)
        for study,name in [(A,"matched"),(A,"routing"),(B,"transfer"),(C,"comparison"),(B,"budget")]:
            path = (study/"results"/(name+".json")).relative_to(ROOT)
            expected, replay = [json.loads((root/path).read_text()) for root in [ROOT,Path(td)]]
            for receipt in [expected,replay]:
                receipt.pop("sha256",None)
            if expected != replay:
                raise ValueError(f"Replay mismatch: {name}")
    os.replace(tmp,dest)
    print("Reproduced all five outputs. Files:",len(files))


if __name__ == "__main__":
    build(Path(sys.argv[1]).resolve())
