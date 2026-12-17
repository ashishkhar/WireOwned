"""Offline checks for the design, transformations and stored results."""
import json
import unittest
from itertools import product

import holdout as h


class HoldoutTests(unittest.TestCase):
    def test_design(self):
        h.verify()
        jobs = list(h.jobs())
        self.assertCountEqual([(j["fmt"], tuple(j["record"].values())) for j in jobs],
                              product(h.base.FORMATS, h.RECORDS))
        self.assertEqual(len({j["prompt"] for j in jobs}), 64)
        for j in jobs:
            self.assertEqual(set(j), {"fmt", "record", "prompt"})
            fmt, d = j["fmt"], j["record"]
            data = h.base.canonical(fmt, d)
            self.assertTrue(h.base.valid(fmt, data, d))
            for margin, methods in h.evaluate(dict(j, text=data.decode()), True):
                self.assertEqual(methods["structured"]["both"], 1)
                self.assertEqual(methods["whitespace"]["both"], 1)
                self.assertEqual(methods["raw"]["both"], int(margin == 0))

    def test_fences(self):
        self.assertEqual(h.unfence("```json\n {} \n```"), " {} ")
        self.assertEqual(h.unfence("~~~\r\na\r\nb\r\n~~~\r\n"), "a\r\nb")
        self.assertEqual(h.unfence("```\n```"), "")
        block = "```\nx\n```"
        for text in (block + "\n" + block, "~~~\n" + block + "\n~~~",
                     "prose\n" + block, block + "\nend", "  x  ", "```\nx", "```\nx\n~~~"):
            self.assertEqual(h.unfence(text), text)

    def test_overrun(self):
        j = next(h.jobs())
        data = h.base.canonical(j["fmt"], j["record"])
        row = dict(j, text=data.decode() + "\n")
        methods = h.policies(row, len(data))
        self.assertEqual(methods["whitespace"], (data + b"\n", len(data)))
        self.assertEqual(methods["before"], (data + b"\n", len(data) + 1))
        self.assertEqual(methods["structured"], (data, len(data)))
        counts = dict(h.evaluate(row, True))[0]["whitespace"]
        self.assertEqual((counts["content"], counts["correct_size"], counts["both"]), (1, 0, 0))

    @unittest.skipUnless(h.OUTPUTS.exists(), "generation pending")
    def test_saved(self):
        rows = list(h.inputs())
        result = h.score()
        self.assertEqual(json.loads(json.dumps(result)), json.loads((h.HERE / "results.json").read_text()))
        for mode, groups in result["summary"].items():
            for fmt, margin in product(h.base.FORMATS, h.MARGINS):
                group = groups[f"{fmt}_margin_{margin}"]
                selected = [r for r in rows if r["fmt"] == fmt]
                raw = sum(h.base.valid(fmt, r["text"].encode(), r["record"]) for r in selected)
                for counts in group.values():
                    self.assertEqual(counts["n"], 16)
                    self.assertEqual(counts["original_correct"], raw)
                    self.assertLessEqual(counts["both_if_original_correct"], raw)
                    self.assertLessEqual(counts["both_if_input_correct"], counts["input_correct"])
                    self.assertLessEqual(counts["both"], min(counts["correct_size"], counts["content"]))
                    if mode == "strict":
                        self.assertEqual(counts["input_correct"], raw)
                self.assertEqual(group["before"]["both"], group["before"]["input_correct"])
                self.assertEqual(group["script"]["both"], 16)
                self.assertEqual(group["structured"]["correct_size"], 16)
                self.assertEqual(group["fit"]["correct_size"], 16)
            for method, counts in groups["all"].items():
                for key, total in counts.items():
                    self.assertEqual(total, sum(groups[f][method][key] for f in h.base.FORMATS))
                    self.assertEqual(total, sum(groups[f"margin_{m}"][method][key] for m in h.MARGINS))


if __name__ == "__main__":
    unittest.main()
