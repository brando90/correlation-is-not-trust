"""Make an anonymous deterministic numerical supplement from explicitly listed files."""
import hashlib
import json
from pathlib import Path
import re
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / 'paper_latex_and_notes/ICML_2027_CorrelationIsNotTrust/choice_replay.zip'
FILES = {
    37: ('support37',),
    44: ('collect44', 'analyze44'),
    45: ('replay45', 'audit45', 'audit_batches'),
    46: ('humans46', 'sensitivity46', 'selection46'),
    47: ('collect47', 'analyze47'),
    48: ('collect48', 'analyze48', 'sample48', 'audit48'),
    49: ('collect49', 'analyze49'),
    50: ('analyze50', 'collect50', 'sample50', 'verify50', 'crosscheck50'),
    51: ('analyze51',),
    52: ('analyze52', 'collect52', 'verify52', 'crosscheck52', 'agreement52'),
}
README = """# Numerical reproduction for the choice experiments (12-26-2026)

Run `bash replay.sh` from this directory with Python 3.11, NumPy and SciPy.
No network, model inference, credentials or text downloads are needed. The scripts
recompute estimates from candidate logits, decisions and numeric annotations.
Experiment 44 refits the calibration 1,000 times, so allow several minutes.
The verifier is independent of the analysis scripts. It recomputes the main
measurements for Experiments 44–48. The script for the separate prefix follow-up
compares matched original and prefixed requests and validates both sets of IDs.
Experiment 45 verifies its summary in place against a reconstruction from panel45.csv.
Other reference analyses remain under expected/. Small numerical
differences are possible across optimizers and platforms.

Experiments 44, 47 and 49 reuse the same evaluation prompts. Experiment 45
uses archived judgments on 86 matched prompts and a missing-label sensitivity.
Experiment 46 compares ratings and votes from linked annotation tasks. Experiment
51 bounds the effect of removing a voter under all possible rater assignments.
Experiment 52 returns to the same 200 test prompts as 44 with a 7B model.
The replay solves the ordinal calibration two ways and stratifies switch
counts by a joint rating-gap and vote criterion. This stratification is
exploratory. Experiment 48 uses a separate dialogue sample. Experiment 50 crosses all field,
text and instruction orders on a disjoint slice of that data source. Two independent
implementations must agree on each primary endpoint and interval. The additional
scripts audit batching, residual changes after combining orders, and tie-breaking baselines. The model collectors
document input and decoding formats. They are not needed for replay and
their raw language inputs are excluded. No private Lean data are included.

Numerical labels are derived from NVIDIA HelpSteer2 and HelpSteer2-Preference
(Wang et al., 2024, CC BY 4.0, https://huggingface.co/datasets/nvidia/HelpSteer2)
and Anthropic HH-RLHF Helpful Base (Bai et al., 2022, MIT,
https://huggingface.co/datasets/Anthropic/hh-rlhf). Changes include filtering,
reordering, lengths, vote counts and hashed identifiers.
"""
RUN = """set -eu
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
python3 -B experiments/44_*/scripts/analyze44.py
python3 -B experiments/45_*/scripts/replay45.py --verify
python3 -B experiments/46_*/scripts/humans46.py --replay
python3 -B experiments/46_*/scripts/sensitivity46.py --replay
python3 -B experiments/47_*/scripts/analyze47.py
python3 -B experiments/48_*/scripts/analyze48.py
python3 -B experiments/49_*/scripts/analyze49.py
python3 -B experiments/45_*/scripts/audit45.py
python3 -B experiments/45_*/scripts/audit_batches.py
python3 -B experiments/46_*/scripts/selection46.py
python3 -B experiments/48_*/scripts/audit48.py
python3 -B experiments/50_*/scripts/analyze50.py
python3 -B experiments/50_*/scripts/verify50.py --out experiments/50_crossed_dialogue_choices_start_26Dec2026/results/verification50.json
python3 -B experiments/50_*/scripts/crosscheck50.py
python3 -B experiments/51_*/scripts/analyze51.py
python3 -B experiments/52_*/scripts/analyze52.py
python3 -B experiments/52_*/scripts/verify52.py --out experiments/52_joint_forecast_and_generation_start_26Dec2026/results/verification52.json
python3 -B experiments/52_*/scripts/crosscheck52.py
python3 -B experiments/52_*/scripts/agreement52.py
python3 -B verify.py
python3 -B compare.py
"""
CHECK = """import json, math
from pathlib import Path

def check(a,b):
    if isinstance(a,dict):
        assert a.keys()==b.keys()
        for k in a: check(a[k],b[k])
    elif isinstance(a,list):
        assert len(a)==len(b)
        for x,y in zip(a,b): check(x,y)
    elif isinstance(a,float):
        assert math.isclose(a,b,abs_tol=1e-6,rel_tol=1e-6),(a,b)
    else:
        assert a==b,(a,b)

for p in Path('expected').rglob('*.json'):
    check(json.loads(p.read_text()),json.loads(p.relative_to('expected').read_text()))
print('Numerical reproduction complete.')
"""


def build():
    files = {'README.md': README.encode(), 'replay.sh': RUN.encode(), 'compare.py': CHECK.encode(),
             'verify.py': Path(__file__).with_name('verify_panels.py').read_bytes()}
    for n, names in FILES.items():
        folder, = (ROOT / 'experiments').glob(f'{n}_*')
        paths = [folder/'scripts'/(name+'.py') for name in names]
        if n != 37:
            paths += [p for p in sorted((folder/'results').iterdir())
                      if p.suffix in {'.csv', '.json', '.jsonl'}]
        for path in paths:
            name = path.relative_to(ROOT).as_posix()
            files[name] = path.read_bytes()
            if path.name in {'analysis44.json', 'summary47.json', 'analysis48.json', 'summary49.json',
                             'summary.json', 'sensitivity.json', 'audit45.json',
                             'batch_checks.json', 'selection46.json', 'posthoc48.json', 'analysis50.json', 'verification50.json', 'batch50.json', 'summary51.json',
                             'analysis52.json', 'verification52.json', 'agreement52.json'}:
                files['expected/'+name] = files.pop(name)
    with ZipFile(OUT, 'w') as z:
        for name, data in sorted(files.items()):
            assert not re.search(rb'brando|stanford|skampere|/Users/|/dfs/|@gmail|BEGIN PRIVATE', data, re.I), name
            if name.endswith('.jsonl'):
                for line in data.splitlines():
                    assert set(json.loads(line)) <= {'key','n','sha','cell','logits','decision','generated','verdict','old_n','old_sha'}
            info = ZipInfo(name, (2026, 12, 26, 0, 0, 0))
            info.external_attr = 0o644 << 16
            z.writestr(info, data, compress_type=ZIP_DEFLATED)
    print(len(files), hashlib.sha256(OUT.read_bytes()).hexdigest())


if __name__ == '__main__':
    build()
