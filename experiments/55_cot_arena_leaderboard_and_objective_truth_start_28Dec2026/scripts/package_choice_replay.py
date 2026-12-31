"""Repackage the anonymous deterministic numerical replay supplement (Exps 44-58) into choice_replay.zip."""
import csv
import hashlib
import io
import json
import re
from pathlib import Path
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "paper_latex_and_notes/ICML_2027_CorrelationIsNotTrust/choice_replay.zip"

FILES = {
    37: ("support37",),
    44: ("collect44", "analyze44"),
    45: ("replay45", "audit45", "audit_batches"),
    46: ("humans46", "sensitivity46", "selection46"),
    47: ("collect47", "analyze47"),
    48: ("collect48", "analyze48", "sample48", "audit48"),
    49: ("collect49", "analyze49"),
    50: ("analyze50", "collect50", "sample50", "verify50", "crosscheck50"),
    51: ("analyze51",),
    52: ("analyze52", "collect52", "verify52", "crosscheck52", "agreement52"),
    53: ("analyze_exp53", "crosscheck_exp53"),
    54: ("analyze_exp54", "crosscheck_exp54"),
    55: ("analyze_exp55", "crosscheck_exp55"),
    56: ("analyze_exp56", "crosscheck_exp56"),
    57: ("analyze_exp57", "crosscheck_exp57"),
    58: ("analyze_exp58", "crosscheck_exp58"),
}

EXPECTED_JSONS = {
    "analysis44.json", "summary47.json", "analysis48.json", "summary49.json",
    "summary.json", "sensitivity.json", "audit45.json", "batch_checks.json",
    "selection46.json", "posthoc48.json", "analysis50.json", "verification50.json",
    "batch50.json", "summary51.json", "analysis52.json", "verification52.json",
    "agreement52.json", "summary_exp53.json", "verification_exp53.json",
    "summary_exp54.json", "verification_exp54.json", "summary_exp55.json",
    "verification_exp55.json", "summary_exp56.json",
    "verification_exp56.json", "summary_exp57.json", "verification_exp57.json",
    "summary_exp58.json", "verification_exp58.json",
}

README = """# Numerical reproduction for the choice, leaderboard, CoT, and reasoning-ablation experiments (12-30-2026)

Run `bash replay.sh` from this directory with Python 3.11+, NumPy, SciPy, and Matplotlib.
No network, model inference, credentials, or raw prompt/response text downloads are needed.
The scripts recompute all numerical estimates and independent crosschecks for Experiments 44--58
from stored candidate logits, parsed decisions, and numeric annotations.
No private Lean probes, human response text, or author/institution identifiers are included.

Experiments 44--52 cover three-family logit/generated readouts, matched tie-routing budgets,
linked-panel voter-removal bounds, and Helpful Base dialogue transfer.
Experiment 53 covers the five-family strictly unseen HelpSteer2 matched forecast and generation audit (n=400).
Experiment 54 covers Chatbot Arena 140k Bradley-Terry Elo label-swap drift (N=1,000 battles, K=8 LLMs)
and RewardBench objective verifiable math/code pairs (n=611).
Experiment 55 covers production Chain-of-Thought (CoT, max_tokens=512) judging on the exact Exp 54 cohorts
(Gemma-3-27B full + two complete frontier judges gpt-6-astra and claude-opus-5-5) with paired CoT vs. bare-letter contrasts.
Experiment 56 covers the controlled same-weights 3-regime reasoning ablation (bare_nothink, cot_nothink, native_think)
on Qwen3-14B and Qwen3.6-27B (Arena N=400, RewardBench n=200) and matched gpt-6-astra bare-letter vs. CoT (Arena N=160).
Experiment 57 covers the within-RewardBench verifiability split under one shared preference-style prompt
on Qwen3-14B (verifiable n=100, preference n=100, bare_nothink and native_think, 2,000 calls).
Experiment 58 covers the larger-n preference-arm native-think excess follow-up on a new Exp-57-disjoint
n=200 RewardBench preference cohort (bare_nothink and native_think, 2,000 calls).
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
python3 -B experiments/53_*/scripts/analyze_exp53.py
python3 -B experiments/53_*/scripts/crosscheck_exp53.py
python3 -B experiments/54_*/scripts/analyze_exp54.py
python3 -B experiments/54_*/scripts/crosscheck_exp54.py
python3 -B experiments/55_*/scripts/analyze_exp55.py
python3 -B experiments/55_*/scripts/crosscheck_exp55.py
python3 -B experiments/56_*/scripts/analyze_exp56.py
python3 -B experiments/56_*/scripts/crosscheck_exp56.py
python3 -B experiments/57_*/scripts/analyze_exp57.py
python3 -B experiments/57_*/scripts/crosscheck_exp57.py
python3 -B experiments/58_*/scripts/analyze_exp58.py
python3 -B experiments/58_*/scripts/crosscheck_exp58.py
python3 -B verify.py
python3 -B compare.py
"""

CHECK = """import json, math
from pathlib import Path

SKIP_KEYS = {"elapsed_sec", "elapsed_s"}

def check(a, b, path=""):
    if isinstance(a, dict):
        ka = set(a.keys()) - SKIP_KEYS
        kb = set(b.keys()) - SKIP_KEYS
        assert ka == kb, (path, ka ^ kb)
        for k in sorted(ka):
            check(a[k], b[k], f"{path}.{k}")
    elif isinstance(a, list):
        assert len(a) == len(b), (path, len(a), len(b))
        for i, (x, y) in enumerate(zip(a, b)):
            check(x, y, f"{path}[{i}]")
    elif isinstance(a, float):
        assert math.isclose(a, b, abs_tol=1e-4, rel_tol=1e-4), (path, a, b)
    else:
        assert a == b, (path, a, b)

for p in sorted(Path("expected").rglob("*.json")):
    target = p.relative_to("expected")
    check(json.loads(p.read_text()), json.loads(target.read_text()), str(target))
print("Numerical reproduction complete (Exps 44-58).")
"""


def build():
    verify_src = ROOT / "experiments/48_transfer_to_dialogues_start_26Dec2026/scripts/verify_panels.py"
    files = {
        "README.md": README.encode(),
        "replay.sh": RUN.encode(),
        "compare.py": CHECK.encode(),
        "verify.py": verify_src.read_bytes(),
    }
    for n, names in FILES.items():
        (folder,) = (ROOT / "experiments").glob(f"{n}_*")
        paths = [folder / "scripts" / (name + ".py") for name in names]
        if n != 37:
            paths += [
                p for p in sorted((folder / "results").iterdir())
                if p.suffix in {".csv", ".json", ".jsonl"}
            ]
        for path in paths:
            rel = path.relative_to(ROOT).as_posix()
            data = path.read_bytes()
            if path.suffix == ".csv":
                text = data.decode("utf-8")
                reader = csv.DictReader(io.StringIO(text))
                if reader.fieldnames and "profile" in reader.fieldnames:
                    keep = [c for c in reader.fieldnames if c != "profile"]
                    buf = io.StringIO()
                    writer = csv.DictWriter(buf, fieldnames=keep, lineterminator="\n")
                    writer.writeheader()
                    for row in reader:
                        writer.writerow({k: row[k] for k in keep})
                    data = buf.getvalue().encode("utf-8")
            files[rel] = data
            if path.name in EXPECTED_JSONS:
                files["expected/" + rel] = files.pop(rel)

    with ZipFile(OUT, "w") as z:
        for name, data in sorted(files.items()):
            assert not re.search(
                rb"brando|\bmiranda\b|sanmi|koyejo|stanford|claude-su|codex-vals|claude-vals|vals\.ai|vals-ai|vals-codex|vals-claude|valkyrie|veribench|skampere|/Users/|/dfs/|@gmail|BEGIN PRIVATE",
                data, re.I,
            ), f"Leak in {name}"
            if name.endswith(".jsonl"):
                for line in data.splitlines():
                    assert set(json.loads(line)) <= {
                        "key", "n", "sha", "cell", "logits", "decision", "generated", "verdict", "old_n", "old_sha"
                    }
            info = ZipInfo(name, (2026, 12, 30, 0, 0, 0))
            info.external_attr = 0o644 << 16
            z.writestr(info, data, compress_type=ZIP_DEFLATED)

    print(f"Packaged {len(files)} files -> {OUT} ({OUT.stat().st_size} bytes, sha256={hashlib.sha256(OUT.read_bytes()).hexdigest()})")


if __name__ == "__main__":
    build()
