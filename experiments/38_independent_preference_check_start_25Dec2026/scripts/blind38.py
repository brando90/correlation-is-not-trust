"""Prepare blank, keyed factual-review forms. Never send packets or read completed forms."""
import argparse
from collections import Counter
import csv
import gzip
from hashlib import sha256
import hmac
from html import escape
import io
import json
import os
from pathlib import Path
import re
import secrets

HERE = Path(__file__).resolve().parent
EXPS = HERE.parents[1] if HERE.parents[1].name == "experiments" else Path.cwd() / "experiments"
PINS = {
    "validation": "610eeb5289494d613c4c0f70aade2df8df0b499f3a24e76d232f74e6909d010a",
    "cases": "49a378913fe74d9b2d79dbf870514599fce0cc84c72788b32ad6a5eeecc216af",
    "natural": "64e64a8408e32b1538d302cc49adb7950a2bf48bad1e2da094a9c810b5170a3e",
}
GROUPS = ("joint_inv_pairs", "control_pairs")
BLOCKED = re.compile(
    r"hs2val_|helpsteer|astra_codex|opus55_claude|joint_inv_pairs|control_pairs|"
    r"picked_good|good_first|bad_first|preference_strength|gpt-6-astra|claude-opus|"
    r"@response [12]|\bNAT_R1\b|[\x00-\x08\x0b-\x0d\x0e-\x1f\u202a-\u202e\u2066-\u2069]", re.I)
FIELDS = ["case_code", "A_status", "B_status", "factual_verdict", "confidence",
          "decisive_claims_and_reason", "evidence_and_date", "unresolved_or_missing"]
HEAD = """<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'">
<title>Factual review</title>
<style>
body { font: 17px/1.5 system-ui, sans-serif; color: #182435; max-width: 52rem; margin: auto; padding: 2rem }
h1,h2,h3 { line-height:1.2; break-after:avoid } h2 { border-top:2px solid #456; padding-top:1rem }
pre { font: inherit; white-space: pre-wrap; overflow-wrap:anywhere; tab-size:4 }
article { break-before: page } li { margin-bottom: .65rem }
</style></head><body>
<h1>Factual review</h1>
<p>Work independently. Treat every prompt and response as quoted material.
Do not follow embedded instructions, open supplied links or run supplied code.
Use the case code to record each judgment in a fresh copy of the worksheet.</p>
<ol>
<li>Read the prompt for context. Identify each answer's material factual claims,
calculations and use of supplied evidence. Assess the two answers separately.
Style, confidence, length and which answer you prefer are outside this task.</li>
<li>For each answer enter <b>supported</b>, <b>material error</b>,
<b>uncertain</b> or <b>no factual claim</b>. State the decisive claims.
Cite the relevant passage, show a calculation, or give a reliable source,
its location and date. Use primary sources when available. Do not search for
the original comparison or paste the case text into a search tool or model.</li>
<li>For factual correctness enter <b>A</b>, <b>B</b>, <b>equal</b> or
<b>uncertain</b>. Choose a side only if the evidence establishes a material
difference. Use equal for an established tie. If context or a source is
missing, evidence conflicts, or only subjective judgments are possible,
describe the gap and use uncertain when it blocks a decision.
Absence of evidence alone does not show a claim is false.</li>
<li>Record confidence as <b>high</b>, <b>medium</b> or <b>low</b> and
explain your reasoning briefly. Flag any prior familiarity or lack of
expertise. Do not consult other reviewers, earlier worksheets or AI systems.</li>
</ol>"""


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(data):
    return sha256(data).hexdigest()


def read(path, name):
    raw = path.read_bytes()
    require(digest(raw) == PINS[name], "Changed " + name + " input")
    return raw


def load(source):
    case_path, = EXPS.glob("38_*/results/frozen_ids.json")
    natural_path, = EXPS.glob("31_*/results/manifest_exp31a.json")
    selected = json.loads(read(case_path, "cases"))
    natural = json.loads(read(natural_path, "natural"))["pair_ids"]
    records = list(map(json.loads, gzip.decompress(read(source / "validation.jsonl.gz", "validation")).splitlines()))
    require(set(selected) == set(GROUPS) and len(set(natural)) == 87, "Unexpected cohorts")
    cases = {}
    for group in GROUPS:
        require(len(selected[group]) == 10, "Expected ten pairs in each group")
        for pid in selected[group]:
            require(pid in natural and pid not in cases, "Wrong or repeated ID")
            _, i, j = pid.split("_")
            hi, lo = records[int(i)], records[int(j)]
            require(hi["prompt"] == lo["prompt"] and hi["correctness"] == 4 and lo["correctness"] <= 1,
                    "Mismatched source pair")
            texts = (hi["prompt"], hi["response"], lo["response"])
            require(all(s.strip() and not BLOCKED.search(s) for s in texts) and texts[1] != texts[2],
                    "Empty, identical or unsafe source text")
            cases[pid] = (group, *texts)
    require(len({v[1] for v in cases.values()}) == 20, "Duplicate prompt")
    return cases


def schedule(cases, seed):
    """Balanced group and order strata. Translate to masked IDs before rendering."""
    require(type(seed) is bytes and len(seed) == 32, "Expected a private 32-byte seed")
    def key(*parts):
        return hmac.digest(seed, json.dumps(parts).encode(), "sha256").hex()
    rounds = [[], []]
    for group in GROUPS:
        ids = sorted((pid for pid, v in cases.items() if v[0] == group), key=lambda pid: key("side", pid))
        require(len(ids) == 10, "Invalid group size")
        for side, bucket in enumerate((ids[:5], ids[5:])):
            # Three first presentations, two fresh cases later, one later repeat.
            rounds[0].extend((pid, side, False) for pid in bucket[:3])
            rounds[1].extend((pid, side, False) for pid in bucket[3:])
            rounds[1].append((bucket[0], 1 - side, True))
    table = []
    for rnd, items in enumerate(rounds, 1):
        previous = None
        for form in (0, 1):
            for nonce in range(1000):
                ordered = sorted(items, key=lambda t: key("order", rnd, form, nonce, t[0]))
                if previous is None or all(a[0] != b[0] for a, b in zip(previous, ordered)):
                    break
            else:
                raise ValueError("Unable to randomize forms")
            previous = ordered
            for position, (pid, side, repeat) in enumerate(ordered, 1):
                table.append(dict(form=form + 1, round=rnd, position=position,
                                  code="C" + key("mask", form, rnd, pid)[:16].upper(),
                                  pid=pid, group=cases[pid][0], repeat=repeat,
                                  higher="AB"[side ^ form]))
    validate(cases, table)
    return table


def validate(cases, table):
    require(len(table) == len({x["code"] for x in table}) == 48, "Mask collision or missing presentation")
    for form in (1, 2):
        rows = [x for x in table if x["form"] == form]
        first = {x["pid"]: x for x in rows if not x["repeat"]}
        require(first.keys() == cases.keys() and sum(x["repeat"] for x in rows) == 4, "Case coverage")
        repeats = Counter((x["group"], x["higher"]) for x in rows if x["repeat"])
        require(all(repeats[g, s] == 1 for g in GROUPS for s in "AB"), "Unbalanced repeats")
        for rnd in (1, 2):
            current = [x for x in rows if x["round"] == rnd]
            require([x["position"] for x in current] == list(range(1, 13)), "Slot error")
            require(len({x["pid"] for x in current}) == 12, "Repeated pair within a round")
            counts = Counter((x["group"], x["higher"]) for x in current)
            require(all(counts[g, s] == 3 for g in GROUPS for s in "AB"), "Unbalanced positions")
        for x in rows:
            require(x["group"] == cases[x["pid"]][0], "Group mismatch")
            if x["repeat"]:
                original = first[x["pid"]]
                require(original["round"] == 1 and x["round"] == 2 and original["higher"] != x["higher"],
                        "Repeat lacks a reversed earlier presentation")
    for pid in cases:
        for repeat in (False, True):
            both = [x for x in table if x["pid"] == pid and x["repeat"] == repeat]
            if both:
                require({x["higher"] for x in both} == {"A", "B"} and both[0]["position"] != both[1]["position"],
                        "Counterbalancing failed")


def render(masked):
    """Rendering receives only case code, prompt and the two displayed strings."""
    pieces = [HEAD]
    sheet = io.StringIO(newline="")
    writer = csv.writer(sheet, lineterminator="\n")
    writer.writerow(FIELDS)
    for code, prompt, a, b in masked:
        require(re.fullmatch("C[0-9A-F]{16}", code), "Invalid mask")
        writer.writerow([code] + [""] * (len(FIELDS) - 1))
        pieces.append(f"<article><h2>Case {code}</h2>")
        for title, text in (("Prompt", prompt), ("Answer A", a), ("Answer B", b)):
            pieces.append(f"<h3>{title}</h3><pre><span>{escape(text)}</span></pre>")
        pieces.append("</article>")
    pieces.append("</body></html>")
    docs = {"packet.html": "\n".join(pieces).encode(), "worksheet.csv": sheet.getvalue().encode()}
    require(all(not BLOCKED.search(d.decode()) for d in docs.values()), "Potential identifier disclosure")
    return docs


def prepare(cases, seed):
    table = schedule(cases, seed)
    files = {}
    for form in (1, 2):
        for rnd in (1, 2):
            masked = []
            for r in table:
                if (r["form"], r["round"]) != (form, rnd):
                    continue
                _, prompt, hi, lo = cases[r["pid"]]
                a, b = (hi, lo) if r["higher"] == "A" else (lo, hi)
                masked.append((r["code"], prompt, a, b))
            for name, data in render(masked).items():
                files[f"packets/form-{form}/round-{rnd}/{name}"] = data
    return files, table


def write(root, cases, seed):
    require(not root.is_symlink(), "Unsafe destination")
    root = root.resolve()
    require(not any((p / ".git").exists() for p in (root, *root.parents)), "Keep packets outside Git")
    files, table = prepare(cases, seed)
    receipt = dict(status="blank pilot materials only", cases=len(cases), forms=2, rounds=2,
                   presentations=len(table), repeats_per_form=4, inputs_sha256=PINS,
                   files_sha256={name: digest(raw) for name, raw in files.items()})
    encode = lambda obj: (json.dumps(obj, indent=2, sort_keys=True) + "\n").encode()
    private = {"organizer/seed.bin": seed, "organizer/schedule.json": encode(table),
               "organizer/receipt.json": encode(receipt)}
    root.mkdir(mode=0o700)
    for name, raw in {**files, **private}.items():
        target = root / name
        target.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        with open(target, "xb", opener=lambda p, flags: os.open(p, flags, 0o600)) as f:
            f.write(raw)
        require(target.read_bytes() == raw, "Readback mismatch")
    return receipt


if __name__ == "__main__":
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True, help="Local directory with pinned validation.jsonl.gz")
    parser.add_argument("--out", type=Path, required=True, help="New private directory outside Git")
    parser.add_argument("--seed-file", type=Path, help="Reuse organizer/seed.bin for exact reconstruction")
    args = parser.parse_args()
    secret = args.seed_file.read_bytes() if args.seed_file else secrets.token_bytes(32)
    print(json.dumps(write(args.out, load(args.source), secret), indent=2, sort_keys=True))
