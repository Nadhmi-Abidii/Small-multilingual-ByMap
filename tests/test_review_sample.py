import unittest
from collections import Counter

from scripts.review_sample import LABELS, SCRIPTS, draw_sample, load_pool


class ReviewSampleTests(unittest.TestCase):
    def setUp(self):
        self.rows = load_pool()

    def test_five_distinct_scenarios_per_cell(self):
        lots = draw_sample(self.rows)
        picked = [row for lot in lots.values() for _, row in lot]
        self.assertEqual(len(picked), 60)
        cells = Counter((r["script"], r["label"]) for r in picked)
        self.assertEqual(cells, Counter({(s, l): 5 for s in SCRIPTS for l in LABELS}))
        self.assertEqual(len({r["scenario"] for r in picked}), 60)  # une variante par scénario
        for lot in lots.values():
            self.assertEqual([n for n, _ in lot], list(range(1, 21)))

    def test_sample_is_reproducible(self):
        first = draw_sample(self.rows)
        second = draw_sample(self.rows)
        ids = lambda lots: {s: [r["id"] for _, r in lot] for s, lot in lots.items()}
        self.assertEqual(ids(first), ids(second))
        self.assertNotEqual(ids(first), ids(draw_sample(self.rows, seed=1)))


if __name__ == "__main__":
    unittest.main()
