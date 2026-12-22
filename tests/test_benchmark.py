import unittest

from scripts import benchmark


class PercentileTests(unittest.TestCase):
    def test_p95_of_1_to_100_is_95(self):
        # 100 mesures triées : la 95ᵉ est le P95.
        values = list(range(1, 101))
        self.assertEqual(benchmark.percentile(values, 95), 95)

    def test_percentile_does_not_need_sorted_values(self):
        # 3 mesures : rang ceil(0,5 × 3) = 2 → 20 ; rang ceil(0,95 × 3) = 3 → 30.
        self.assertEqual(benchmark.percentile([30, 10, 20], 50), 20)
        self.assertEqual(benchmark.percentile([30, 10, 20], 95), 30)


class SummaryTests(unittest.TestCase):
    def test_one_slow_request_moves_the_mean_not_the_median(self):
        summary = benchmark.summarize([1, 2, 3, 4, 100])
        self.assertEqual(summary["min"], 1)
        self.assertEqual(summary["mean"], 22)  # (1 + 2 + 3 + 4 + 100) / 5
        self.assertEqual(summary["median"], 3)
        self.assertEqual(summary["p95"], 100)
        self.assertEqual(summary["max"], 100)


class TextTests(unittest.TestCase):
    def test_validation_texts_cover_the_three_scripts(self):
        texts = benchmark.load_texts()
        self.assertEqual(len(texts), 120)
        scripts = set()
        for script, text in texts:
            scripts.add(script)
        self.assertEqual(scripts, {"french", "arabic", "arabizi"})


if __name__ == "__main__":
    unittest.main()
