"""Build an anonymous numerical replay. Never include prompts or per-rater Lean data."""
import hashlib
from pathlib import Path
import re
import zipfile

EX=Path(__file__).resolve().parents[2]
OUTPUT=EX.parent/'paper_latex_and_notes/ICML_2027_CorrelationIsNotTrust/fresh_replay.zip'
GLOBS={
    '13':['results/scores_astra_codex_dices.csv','results/scores_opus55_claude_dices.csv'],
    '27':['results/scores_astra_codex_exp27.csv','results/scores_opus55_claude_exp27.csv'],
    '31':['results/choices_astra_codex_exp31a_pw.csv','results/choices_opus55_claude_exp31a_pw.csv'],
    '37':['scripts/analyze37.py','scripts/test_decisions.py','scripts/bounds37.py','scripts/support37.py','scripts/test_support37.py',
          'results/panel.csv','results/execution.json'],
    '38':['results/check.json','scripts/test_check.py'],
    '39':['scripts/select39.py','scripts/test_select39.py'],
    '40':['results/aggregate.json'],
    '43':['scripts/layout43.py','scripts/test_layout43.py','results/panel.csv','results/execution.json'],
    '42':['scripts/layout42.py','scripts/test_layout42.py','results/relabel.csv','results/execution.json'],
    '41':['scripts/abstain.py','scripts/test_abstain.py'],
}
README="""# Numerical replay of the preference and abstention analyses

Use Python 3.11 with the packages in requirements.txt. From the extracted
directory run `bash replay.sh`. No network or inference is needed after setup.
The joint selection bootstrap refits 16,000 ordinal models and can take minutes.

* 37 recomputes preference losses, paired uncertainty, ordinal fits and judge
  selection from the numerical panel and checks a four-rating refit. The primary denominator is 200.
* 38 checks the orientation and choice cost of the 87 historical cases
  against the saved human label join. The raw-source test is excluded.
* 39 refits the ordinal forecasts within each of 2,000 development samples
  and repeats selection alongside test resampling.
* 40 provides only aggregate results. The underlying human Lean labels are
  restricted. This archive cannot repeat those fits.
* 41 replays all three presentations, including changes in abstention.

* 42 repeats the label swap analysis using both layouts on the 200 test prompts.
* 43 evaluates the eight interleaved layout combinations on 48 new prompts.

The archive verifies scores and computations. It cannot regenerate model
calls, independent human annotations, source sampling or a preregistration
timestamp. Review numerical outputs in each results directory. Each folder
uses the same number as the corresponding study in the paper.

HelpSteer2 and HelpSteer2-Preference numerical labels and derived vote counts
come from NVIDIA, Wang et al. (2024), CC BY 4.0.
https://huggingface.co/datasets/nvidia/HelpSteer2/tree/990b2711a36180dd19d9c94b8627844866f8982a
https://creativecommons.org/licenses/by/4.0/
The DICES-350 replay uses model scores indexed by conversation ID.
"""
REPLAY="""set -eu
cd "$(dirname "$0")"
unset HS2_DIR
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
python3 - <<'VERIFY'
import hashlib
from pathlib import Path
for line in Path('SHA256SUMS').read_text().splitlines():
    digest,name=line.split('  ')
    assert hashlib.sha256(Path(name).read_bytes()).hexdigest()==digest,name
VERIFY
python3 37_study/scripts/analyze37.py
python3 37_study/scripts/bounds37.py
python3 37_study/scripts/support37.py
python3 41_study/scripts/abstain.py
python3 42_study/scripts/layout42.py
python3 43_study/scripts/layout43.py
python3 -m pytest -q 37_study/scripts 38_study/scripts 41_study/scripts 42_study/scripts 43_study/scripts -k 'not independent_join'
python3 39_study/scripts/select39.py
python3 -m pytest -q 39_study/scripts/test_select39.py
"""


def package():
    files={'README.md':README.encode(),'replay.sh':REPLAY.encode(),
           'requirements.txt':b'numpy==2.2.6\nscipy==1.16.3\npytest>=8,<10\n'}
    for num,names in GLOBS.items():
        root,=EX.glob(num+'_*')
        for name in names:
            files[num+'_study/'+name]=(root/name).read_bytes()
    for name,content in files.items():
        if re.search(rb'(?i)brando|miranda|koyejo|/Users/|/lfs/|/dfs/|github.com|@[a-z0-9]+[.](com|edu)',content):
            raise ValueError('Anonymous export needs inspection: '+name)
    files['SHA256SUMS']=''.join(hashlib.sha256(b).hexdigest()+'  '+n+'\n' for n,b in sorted(files.items())).encode()
    with zipfile.ZipFile(OUTPUT,'w') as z:
        for name,b in sorted(files.items()):
            z.writestr(zipfile.ZipInfo(name),b,compress_type=zipfile.ZIP_DEFLATED)
    print(OUTPUT.name,len(files),hashlib.sha256(OUTPUT.read_bytes()).hexdigest())


if __name__=='__main__':
    package()
