"""Regression and integrity checks. Run python3 analyse.py once to cache the public ZIP."""

import unittest
from analyse import (
    read_rows,
    audit,
    allocate,
    expected_hits,
    learn,
    compare,
    details,
    PRIOR,
    LEAK,
)


class CampaignTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = read_rows()
        cls.cut = len(cls.rows) * 7 // 10
        cls.groups = learn(cls.rows, cls.cut)
        cls.report = details(cls.rows, cls.cut, cls.groups, audit(cls.rows))

    def test_source_and_examples(self):
        q = self.report["audit"]
        self.assertEqual(
            (q["records"], q["fields"], q["yes"], q["repeats"]), (41188, 21, 4640, 12)
        )
        for r in self.report["examples"]:
            original = self.rows[r["row"] - 1]
            self.assertEqual(
                (r["prior"], r["seconds"], r["y"]),
                (original["poutcome"], int(original["duration"]), original["y"]),
            )
        for field, value in [("duration", "-1"), ("poutcome", "unknown"), ("y", "")]:
            with self.assertRaises(ValueError):
                audit([{**self.rows[0], field: value}])

    def test_future_answers_never_change_scores(self):
        changed = self.rows[: self.cut] + [
            dict(r, y="yes" if r["y"] == "no" else "no") for r in self.rows[self.cut :]
        ]
        altered = learn(changed, self.cut)
        self.assertNotEqual(self.groups, altered)
        for original, new in zip(self.groups, altered):
            for key in ("strategy", "segment", "score"):
                self.assertEqual(original[key], new[key])

    def test_pre_call_scores_ignore_duration(self):
        altered = learn([dict(r, duration="15") for r in self.rows], self.cut)
        self.assertEqual(
            [r for r in altered if r["strategy"] == PRIOR], self.report["history"]
        )

    def test_ties_and_empty_groups(self):
        cells = [
            dict(segment=str(i), score=0.5, test_n=n, test_yes=y)
            for i, (n, y) in enumerate([(0, 0), (2, 2), (6, 0)])
        ]
        self.assertEqual(expected_hits(cells, 4), 1)
        self.assertEqual(expected_hits(cells[::-1], 4), 1)
        self.assertEqual(expected_hits(cells, 0), 0)
        with self.assertRaises(ValueError):
            allocate(cells, 9)

    def test_totals_and_time_blocks(self):
        for cells in (
            self.report["duration"],
            self.report["history"],
            [s for s in self.groups if s["strategy"] == LEAK],
        ):
            self.assertEqual(
                [
                    sum(c[k] for c in cells)
                    for k in ("train_n", "test_n", "train_yes", "test_yes")
                ],
                [28831, 12357, 1606, 3034],
            )
        blocks = self.report["blocks"]
        self.assertEqual(sum(b["n"] for b in blocks[:7]), self.cut)
        self.assertEqual(sum(b["yes"] for b in blocks[7:]), 3034)
        self.assertEqual([b["history_pct"] for b in blocks[7:]], [11.92, 17.68, 72.67])

    def test_each_capacity(self):
        last = [0] * 3
        for pct in range(1, 101):
            results = list(compare(self.groups, 12357, 3034, pct))
            for i, r in enumerate(results):
                self.assertEqual(r["calls"], 12357 * pct // 100)
                self.assertLessEqual(last[i], r["expected_subscriptions"])
                self.assertLessEqual(r["expected_subscriptions"], min(3034, r["calls"]))
                last[i] = r["expected_subscriptions"]
            if pct == 20:
                self.assertEqual(last, [606.70, 1077.99, 1483.23])
                self.assertEqual(
                    [r["conversion_pct"] for r in results], [24.55, 43.63, 60.03]
                )
                self.assertEqual(
                    [r["selected"] for r in allocate(self.report["history"], 2471)],
                    [1323, 1148, 0],
                )
        self.assertEqual(last, [3034] * 3)


if __name__ == "__main__":
    unittest.main()
