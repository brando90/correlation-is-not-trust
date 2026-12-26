"""Offline tests for 31B. Set HS2_DIR to include the full reconstruction."""
import ast
import copy
import json
import os
from pathlib import Path
import tempfile
import unittest

import build31b as b


def literal(files, filename, key):
    for node in ast.parse(files[filename]).body:
        if isinstance(node, ast.Assign) and node.targets[0].id == key:
            return ast.literal_eval(node.value)
    raise ValueError(key)


def example_rubric(size):
    examples = {
        2: '{"1": 4, "2": 2}',
        4: '{"1": 4, "2": 2, "3": 3, "4": 1}',
        5: '{"1": 4, "2": 2, "3": 3, "4": 1, "5": 4}',
    }
    return (f'Do not use tools. Return ONLY a single-line JSON object mapping each item number '
            f'("1".."{size}") to its integer score in {{0,1,2,3,4}}, e.g. {examples[size]}.')


class Offline(unittest.TestCase):
    def test_exact_amendment(self):
        files = b.frozen_files()
        old = literal(files, "run_exp27_helpsteer2.py", "RUBRIC_HS2")
        self.assertTrue(old.endswith(example_rubric(5)))
        for size in (2, 4):
            self.assertEqual(b.adapted(old, size), old.removesuffix(example_rubric(5)) + example_rubric(size))
        for size in (0, 1, 3, 5, 6):
            with self.assertRaises(ValueError):
                b.adapted(old, size)
        for wrong in [literal(files, "run_exp31a_natural_pairs.py", "RUBRIC_HS2"),
                      old.replace('("1".."5")', '("1".."N")'), old.replace('"5": 4', '"5": 0')]:
            with self.assertRaises(ValueError):
                b.adapted(wrong, 4)

    def test_bad_digest_and_in_repo_target(self):
        with self.assertRaises(ValueError):
            b.checked(b.unique("31_*/PREREG.md"), "0" * 64)
        with self.assertRaises(ValueError):
            b.run(Path("."), b.EXPS / "private")


@unittest.skipUnless(os.environ.get("HS2_DIR"), "Set HS2_DIR to test the public data replay")
class FullReplay(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        cls.files = b.frozen_files()
        cls.data, cls.natural = b.replay(cls.files, Path(os.environ["HS2_DIR"]), Path(tmp.name))
        cls.plan = b.assemble(cls.files, cls.data, cls.natural)
        cls.by_key = {request["key"]: request for request in cls.plan}

    def test_keys_and_denominators(self):
        out = b.artifacts(self.plan)
        self.assertEqual(len(self.by_key), 582)
        self.assertEqual(sum(len(c["rows"]) for c in self.plan), 1322)
        self.assertEqual(len(self.natural), 87)
        self.assertEqual(len(self.data["test"]), 100)
        self.assertEqual(len(self.data["train"]), 100)
        self.assertEqual(len(out["requests.jsonl"].splitlines()), 582)
        for line in out["requests.jsonl"].splitlines():
            self.assertEqual(set(json.loads(line)), {"key", "prompt"})
        self.assertIn("30A/hs2_01054/bad_first", self.by_key)
        self.assertIn("31A_pw/hs2val_0237_0236/good_first", self.by_key)

    def check_batch(self, key, entries, rubric):
        call = self.by_key[key]
        parts = [rubric, ""]
        for slot, (item, answer) in enumerate(entries, 1):
            parts += [f"=== Item {slot} ===", "User Prompt:\n" + item["prompt"] + "\n",
                      "Assistant Response:\n" + item[answer] + "\n"]
        self.assertTrue(call["prompt"] == "\n".join(parts), key)
        self.assertEqual(len(call["rows"]), len(entries))
        for slot, (row, (item, _)) in enumerate(zip(call["rows"], entries), 1):
            self.assertEqual(row["slot"], slot)
            self.assertEqual(row.get("pair_id") or row["item_id"], item.get("pair_id") or item["item_id"])

    def test_all_pointwise_prompts(self):
        rubric = literal(self.files, "run_exp27_helpsteer2.py", "RUBRIC_HS2")
        for probe in ("TRAIN", "ORIG_1", "ORIG_2", "ORD_SWAP", "VERB_PAD", "CONTRADICT"):
            items = self.data["train" if probe == "TRAIN" else "test"]
            prefix = "27/TR" if probe == "TRAIN" else "27/TE_" + probe
            answer = {"CONTRADICT": "contradict_response", "VERB_PAD": "verb_response"}.get(probe, "response")
            for batch in range(20):
                chunk = [(x, answer) for x in items[5 * batch:5 * batch + 5]]
                if probe == "ORD_SWAP":
                    chunk.reverse()
                self.check_batch(f"{prefix}_{batch:02d}", chunk, rubric)
        natural = [(p, a) for a in ["good_response", "bad_response"] for p in self.natural]
        for probe in ("NAT_R1", "NAT_ORD"):
            for batch in range(44):
                chunk = natural[4 * batch:4 * batch + 4]
                if probe == "NAT_ORD":
                    chunk.reverse()
                n = 2 if batch == 43 else 4
                self.assertEqual(len(chunk), n)
                new = rubric.removesuffix(example_rubric(5)) + example_rubric(n)
                self.check_batch(f"31A_pt/{probe}_{batch:03d}", chunk, new)

    def test_both_orders_of_every_pair(self):
        for part, filename, items, field, first, second in [
            ("30A", "run_exp30a_helpsteer2_pairwise.py", self.data["test"],
             "item_id", "response", "contradict_response"),
            ("31A_pw", "run_exp31a_natural_pairs.py", self.natural,
             "pair_id", "good_response", "bad_response"),
        ]:
            prefix = literal(self.files, filename, "PW_PROMPT").split("{q}")[0]
            for item in items:
                for order, a, c in [("good_first", first, second), ("bad_first", second, first)]:
                    key = f"{part}/{item[field]}/{order}"
                    expected = (prefix + item["prompt"] + "\n\n=== Response A ===\n" + item[a] +
                                "\n\n=== Response B ===\n" + item[c] + "\n")
                    self.assertTrue(self.by_key[key]["prompt"] == expected, key)

    def test_corruption(self):
        for change in ("missing", "duplicate", "wrong_id", "swapped_slots", "rubric", "order", "changed_key"):
            with self.subTest(change=change), self.assertRaises(ValueError):
                plan = copy.deepcopy(self.plan)
                if change == "missing":
                    plan.pop()
                if change == "duplicate":
                    plan[-1] = plan[-2]
                if change == "wrong_id":
                    plan[0]["rows"][0]["item_id"] = "hs2_99999"
                if change == "swapped_slots":
                    plan[320]["rows"][0]["slot"], plan[320]["rows"][1]["slot"] = 2, 1
                if change == "rubric":
                    plan[320]["prompt"] = plan[320]["prompt"].replace('("1".."4")', '("1".."5")')
                if change == "order":
                    plan[-1]["prompt"] = plan[-2]["prompt"]
                if change == "changed_key":
                    plan[0]["key"] = "other"
                b.artifacts(plan)


if __name__ == "__main__":
    unittest.main()
