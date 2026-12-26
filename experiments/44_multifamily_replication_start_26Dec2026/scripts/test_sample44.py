"""Independent 44 split, label and blind-input replay from local source files."""
import csv
import gzip
import hashlib
import io
import json
import os
from pathlib import Path
import re
import runpy
import unittest

HERE = Path(__file__).resolve().parent
EXPS = HERE.parents[1] if HERE.name == "scripts" else Path.cwd() / "experiments"
PIN = "07c9fab4b5d86abd1a49a6a64a71840f244d5a8cee93bbb4c248131dffdc0209"


class TestSample44(unittest.TestCase):
    @unittest.skipUnless(os.getenv("HS2_DIR"), "requires public HelpSteer2 files")
    def test_sources(self):
        root = Path(os.environ["HS2_DIR"])
        files = runpy.run_path(str(HERE / "sample44.py"))["build"](root)
        self.assertEqual(hashlib.sha256(files["manifest.json"]).hexdigest(), PIN)
        panel = json.loads(files["manifest.json"])
        for name, digest in panel["hashes"].items():
            self.assertEqual(hashlib.sha256(files[name]).hexdigest(), digest)
        old = {}
        for number, sha in panel["prior_manifests"].items():
            raw = next(EXPS.glob(f"{number}_*/results/manifest.json")).read_bytes()
            self.assertEqual(hashlib.sha256(raw).hexdigest(), sha)
            old[number] = json.loads(raw)["items"]
        source = {}
        for name, digest in panel["inputs"].items():
            path = root / f"{name}.jsonl.gz"
            self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(), digest)
            with gzip.open(path) as stream:
                source[name] = list(map(json.loads, stream))
        train, val, prefs = (source[n] for n in ("train", "validation", "preference"))
        # Independent reimplementation used for the original panel's raw source audit.
        helpers = runpy.run_path(str(next(EXPS.glob("37_*/scripts/test_inputs.py"))))
        norm = helpers["normalized"]
        prompts, replies = helpers["original_exposures"](train, val)
        self.assertEqual(len(prompts), 287)
        ratings = {(r["prompt"], r["response"]): r["helpfulness"] for r in train + val}
        pools = helpers["eligible_rows"](prefs, ratings, prompts, replies)
        self.assertEqual({k: len(v) for k, v in pools.items()}, {"train": 1057, "val": 55})
        prior = old["37"] + old["43"]
        self.assertEqual([(r["key"], r["row"]) for r in prior],
                         pools["train"][:224] + pools["val"][:40] + pools["train"][224:272])
        for item in prior:
            p = prefs[item["row"]]
            prompts.add(norm(p["prompt"]))
            replies.update([norm(p["response_1"]), norm(p["response_2"])])
        expected = [dict(key=key, row=row, fold="dev" if i < 64 else "test")
                    for i, (key, row) in enumerate(pools["train"][272:536])]
        self.assertEqual(panel["items"], expected)
        self.assertEqual(len({r["key"] for r in prior + expected}), 576)
        text = list(map(json.loads, files["blind.jsonl"].splitlines()))
        labels = list(csv.DictReader(io.StringIO(files["labels.csv"].decode())))
        train_scores = {(r["prompt"], r["response"]): r["helpfulness"] for r in train}
        self.assertEqual((len(text), len(labels)), (264, 264))
        counts = [0, 0, 0]
        contrary = []
        for meta, row, blind in zip(expected, labels, text):
            source_row = prefs[meta["row"]]
            user = source_row["prompt"]
            self.assertEqual(source_row["split"], "train")
            self.assertTrue(norm(user) not in prompts)
            prompts.add(norm(user))
            self.assertEqual(set(blind), {"key", "user", "r1", "r2"})
            self.assertTrue(blind["user"] == user and blind["key"] == meta["key"])
            for name in meta:
                self.assertEqual(str(meta[name]), row[name])
            for i in (1, 2):
                answer = source_row[f"response_{i}"]
                self.assertTrue(answer == blind[f"r{i}"] and norm(answer) not in replies)
                replies.add(norm(answer))
                self.assertEqual(len(answer), int(row[f"chars_{i}"]))
                self.assertEqual(train_scores[user, answer], int(row[f"helpfulness_{i}"]))
                self.assertIn(train_scores[user, answer], range(4))

            sign = int(row["preference_strength"])
            self.assertEqual(source_row["preference_strength"], sign)
            raw = [r["strength"] for r in source_row["all_preferences_unprocessed"]]
            counts[0] += len(raw)
            negative, positive = sum(v < 0 for v in raw), sum(v > 0 for v in raw)
            self.assertEqual([negative, positive, raw.count(0)],
                             [int(row[n]) for n in ("votes_1", "votes_2", "votes_tie")])
            self.assertGreater(sign * (positive - negative), 0)
            for v in source_row["three_most_similar_preferences"]:
                counts[1] += 1
                self.assertGreater(sign * v["strength"], 0)
                m = re.match(r"@?Response ([12]) is (?:(?:slightly|much|significantly|clearly) )?better",
                             v["statement"], re.I)
                if m:
                    counts[2] += 1
                    if int(m[1]) != (2 if sign > 0 else 1):
                        contrary.append((row["key"], row["fold"]))
        self.assertEqual(counts, [893, 691, 628])
        self.assertEqual(contrary, [("4b825e2ee4571cc63f36", "dev"), ("4c1b1e71d521a8bb2266", "dev"),
                                    ("654c815a886a88ebe3ac", "test")])
        self.assertEqual(panel["exceptions"]["statement_differs"], [c[0] for c in contrary])


if __name__ == "__main__":
    unittest.main()
