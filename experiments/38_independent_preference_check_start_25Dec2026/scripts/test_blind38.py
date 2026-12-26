"""Exercise blank materials only. Never read returned worksheets."""
from collections import Counter
from copy import deepcopy
import csv
import gzip
from html.parser import HTMLParser
import importlib.util
import json
import os
from pathlib import Path
import re

import pytest

spec = importlib.util.spec_from_file_location("blind38", Path(__file__).with_name("blind38.py"))
a = importlib.util.module_from_spec(spec)
spec.loader.exec_module(a)


def example():
    return {f"hs2val_{i:04d}_{i+1:04d}": (a.GROUPS[i // 10], f"Question {i}",
            f"\nExample {i} <script>bad()</script> & text", "Other\n\nresponse") for i in range(20)}


class Inspect(HTMLParser):
    def __init__(self):
        super().__init__()
        self.body = []
        self.inside = False
        self.codes = []

    def handle_starttag(self, tag, attrs):
        assert tag in {"html", "head", "meta", "title", "style", "body", "h1", "p", "ol",
                       "li", "b", "article", "h2", "h3", "pre", "span"}
        if tag not in ("html", "meta"):
            assert not attrs
        if tag == "span":
            self.inside = True
            self.body.append("")

    def handle_endtag(self, tag):
        if tag == "span":
            self.inside = False

    def handle_comment(self, data):
        pytest.fail("Unexpected hidden HTML comment")

    def handle_data(self, text):
        if self.inside:
            self.body[-1] += text
        elif text.startswith("Case "):
            self.codes.append(text[5:])


def inspect(cases, files, table):
    assert len(files) == 8 and len({r["code"] for r in table}) == 48
    assert len({r["pid"] for r in table if r["repeat"]}) == 4
    for pid in cases:
        original = [r for r in table if r["pid"] == pid and not r["repeat"]]
        assert sorted(r["higher"] for r in original) == ["A", "B"]
        assert original[0]["position"] != original[1]["position"]
    for form in (1, 2):
        first = {}
        for rnd in (1, 2):
            names = f"packets/form-{form}/round-{rnd}/"
            sheet = list(csv.reader(files[names + "worksheet.csv"].decode().splitlines()))
            page = files[names + "packet.html"].decode()
            assert not re.search("hs2val_|joint_inv_pairs|control_pairs|picked_good|higher|"
                                 "good_first|bad_first|confidence_score|preference_strength|"
                                 "astra_codex|opus55_claude|<script|<!--", page, re.I)
            render = Inspect()
            render.feed(page)
            assert len(sheet) == 13 and sheet[0] == a.FIELDS
            assert all(re.fullmatch("C[0-9A-F]{16}", r[0]) and r[1:] == [""]*7 for r in sheet[1:])
            rows = [r for r in table if r["form"] == form and r["round"] == rnd]
            assert [r["code"] for r in rows] == render.codes == [r[0] for r in sheet[1:]]
            assert len(rows) == len(set(r["pid"] for r in rows)) == 12
            assert sorted(Counter((r["group"], r["higher"]) for r in rows).values()) == [3]*4
            assert len(render.body) == 36
            for pos, r in enumerate(rows):
                g, q, h, l = cases[r["pid"]]
                actual = render.body[3*pos:3*pos+3]
                expected = [q, h, l] if r["higher"] == "A" else [q, l, h]
                assert actual == expected and g == r["group"]
                if r["pid"] in first:
                    assert rnd == 2 and r["repeat"] and first[r["pid"]] != r["higher"]
                else:
                    assert not r["repeat"]
                    first[r["pid"]] = r["higher"]
        assert len(first) == 20


def test_deterministic_and_balanced():
    cases = example()
    first = a.prepare(cases, bytes(32))
    assert first == a.prepare(dict(reversed(list(cases.items()))), bytes(32))
    for i in range(1, 12):
        files, table = a.prepare(cases, bytes([i])*32)
        assert (files, table) != first
        inspect(cases, files, table)


@pytest.mark.parametrize("bad", ["collision", "repeat", "side", "group", "row"])
def test_wrong_layout(bad):
    cases = example()
    rows = deepcopy(a.schedule(cases, bytes(32)))
    if bad == "collision":
        rows[0]["code"] = rows[1]["code"]
    elif bad == "repeat":
        rows[0]["repeat"] = True
    elif bad == "side":
        rows[0]["higher"] = "B" if rows[0]["higher"] == "A" else "A"
    elif bad == "group":
        rows[0]["group"] = "other"
    else:
        rows.pop()
    with pytest.raises(ValueError):
        a.validate(cases, rows)


@pytest.mark.parametrize("leak", ["hs2val_0000_0001", "picked_good", "joint_inv_pairs",
                                  "control_pairs", "preference_strength", "good_first", "\u202e"])
def test_accidental_metadata_disclosure(leak):
    with pytest.raises(ValueError):
        a.render([("C" + "F"*16, "question", leak, "other")])


def test_private_files_and_no_overwrite(tmp_path):
    cases = example()
    dest = tmp_path / "private"
    seed = os.urandom(32)
    report = a.write(dest, cases, seed)
    assert len(report["files_sha256"]) == 8 and seed.hex() not in json.dumps(report)
    assert (dest / "organizer" / "seed.bin").read_bytes() == seed
    assert all(p.stat().st_mode & 0o077 == 0 for p in dest.rglob("*") if p.is_file())
    assert sorted(p.name for p in (dest / "packets").rglob("*") if p.is_file()) == (
        ["packet.html"] * 4 + ["worksheet.csv"] * 4)
    with pytest.raises(FileExistsError):
        a.write(dest, cases, seed)
    with pytest.raises(ValueError):
        a.prepare(cases, b"too short")
    (tmp_path / ".git").mkdir()
    with pytest.raises(ValueError):
        a.write(tmp_path / "wrong", cases, seed)


def test_wrong_digest(tmp_path):
    p = tmp_path / "bad"
    p.write_bytes(b"wrong")
    with pytest.raises(ValueError):
        a.read(p, "cases")


@pytest.mark.skipif(not os.environ.get("HS2_DIR"), reason="Set HS2_DIR for the pinned validation source")
def test_pinned_cases():
    path = Path(os.environ["HS2_DIR"])
    cases = a.load(path)
    with gzip.open(path / "validation.jsonl.gz") as stream:
        source = list(map(json.loads, stream))
    for pid, (_, q, h, l) in cases.items():
        i, j = map(int, pid.split("_")[1:])
        assert q == source[i]["prompt"] == source[j]["prompt"]
        assert h == source[i]["response"] and l == source[j]["response"]
    inspect(cases, *a.prepare(cases, os.urandom(32)))
