"""Checks independent of private sources and saved results."""
import unittest
from collections import Counter
from itertools import product

import scope


class ScopeTests(unittest.TestCase):
    def test_balanced_and_crossed(self):
        accounts, directories = map(set, zip(*scope.VISITORS))
        self.assertEqual((len(accounts), len(directories)), (2, 2))
        self.assertCountEqual(map(tuple, scope.VISITORS), product(accounts, directories))
        seen = set()
        for family, cases in scope.DESIGN["fixtures"].items():
            self.assertEqual(len(cases), 4)
            self.assertFalse(seen.intersection(cases))
            seen.update(cases)
            for answers in cases.values():
                self.assertEqual(len(answers), 4)
                self.assertEqual(len(set(answers)) == 1, family == "invariant")
                for (account, directory), answer in zip(scope.VISITORS, answers):
                    self.assertTrue(answer)
                    if family != "invariant":
                        self.assertEqual(account in answer, family == "explicit_account")
                        self.assertEqual(directory in answer, family == "explicit_directory")
        self.assertEqual(len(seen), 16)
        self.assertEqual(scope.CONTRACT, {"sample-format", "sample-edition"})
        self.assertTrue(scope.CONTRACT <= scope.DESIGN["fixtures"]["invariant"].keys())

    def test_literal_boundaries(self):
        for text in ("(user_alfa)", "/desk/roomA/card"):
            self.assertTrue(scope.names_context(*scope.VISITORS[0], text))
        for text in ("xuser_alfa", "user_alfa-2", "_user_alfa", "USER_ALFA", "user_alfa1"):
            self.assertFalse(scope.names_context(*scope.VISITORS[0], text))

    def test_literal_collapse_and_first_answer(self):
        store = scope.Store("literal")
        a, b, c, d = scope.VISITORS
        store.record(*a, "test", "user_alfa")
        self.assertIsNone(store.lookup(*b, "test"))
        self.assertIsNone(store.lookup(*c, "test"))
        store.record(*c, "test", "green")
        store.record(*d, "test", "yellow")
        for pair in scope.VISITORS:
            self.assertEqual(store.lookup(*pair, "test"), "green")
            self.assertIsNone(store.lookup(*pair, "other"))

    def test_unknown_defaults_to_exact(self):
        store = scope.Store("static_allowlist")
        a, b, c, d = scope.VISITORS
        for label in ("sample-format-extra", "new"):
            store.record(*a, label, "indigo")
            self.assertEqual(store.lookup(*a, label), "indigo")
            for pair in (b, c, d):
                self.assertIsNone(store.lookup(*pair, label))

    def test_all_orders(self):
        self.assertEqual(len(set(scope.ORDERS)), 24)
        # Independently derive counts from the first visitor and the length of
        # the initial run of alfa visitors before the curator credit is shared.
        expected = {policy: Counter() for policy in scope.POLICIES}
        for order in scope.ORDERS:
            indirect_errors = 2 * (2 + (3 if order[0] == 0 else 1) + 2 + 3)
            leading = next(i for i, visitor in enumerate(order) if visitor >= 2)
            for policy, misses, wrong in (
                ("exact", 64, 0), ("static_allowlist", 14 * 4 + 2, 0),
                ("command_only", 16, indirect_errors + 8 * 2 * 2),
                ("literal", 8 * 4 + 8 + leading, indirect_errors),
            ):
                expected[policy][misses, wrong] += 24
        result = scope.run()
        self.assertEqual(result["schedules"], 576)
        for policy, rows in result["policies"].items():
            totals = rows["schedule_totals"]
            observed = {(r["generation_misses"], r["wrong_hits"]): r["schedules"]
                        for r in totals}
            self.assertEqual(observed, expected[policy])
            self.assertEqual(rows["all"]["requests"], 576 * 128)
            self.assertEqual(rows["by_pass"]["return"]["hits"], 576 * 64)
            for field in ("requests", "hits", "correct_hits", "wrong_hits",
                          "generation_misses", "correct"):
                count = rows["all"][field]
                self.assertEqual(count, sum(r[field] * r["schedules"] for r in totals))
                for group in ("by_pass", "by_family", "by_identifier"):
                    self.assertEqual(count, sum(r[field] for r in rows[group].values()))
            for r in [rows["all"], *totals, *rows["by_pass"].values()]:
                self.assertEqual(r["hits"] + r["generation_misses"], r["requests"])
                self.assertEqual(r["hits"], r["correct_hits"] + r["wrong_hits"])
                self.assertEqual(r["accuracy"], 1 - r["wrong_hits"] / r["requests"])
                self.assertEqual(r["hit_rate"], r["hits"] / r["requests"])
                self.assertEqual(r["hit_accuracy"],
                                 r["correct_hits"] / r["hits"] if r["hits"] else None)


if __name__ == "__main__":
    unittest.main()
