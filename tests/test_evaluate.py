import unittest

from scripts import evaluate

# Exemple fictif dont les résultats se calculent à la main.
EXPECTED = ["acceptable", "acceptable", "insult", "insult", "scam", "scam", "spam", "spam"]
PREDICTED = ["acceptable", "insult", "insult", "insult", "scam", "scam", "spam", "spam"]


def result(label, score, needs_review, stage="model"):
    return {"label": label, "score": score, "stage": stage, "reason": "", "needs_review": needs_review}


class MetricTests(unittest.TestCase):
    def test_perfect_predictions_give_macro_f1_of_one(self):
        self.assertEqual(evaluate.macro_f1(EXPECTED, EXPECTED), 1.0)

    def test_macro_f1_known_value(self):
        # acceptable : précision 1, rappel 1/2 → F1 2/3
        # insult     : précision 2/3, rappel 1 → F1 0,8
        # scam, spam : F1 1
        # F1 macro = (2/3 + 0,8 + 1 + 1) / 4 = 0,8667
        self.assertAlmostEqual(evaluate.macro_f1(EXPECTED, PREDICTED), (2 / 3 + 0.8 + 2) / 4)

    def test_acceptable_false_positive_rate(self):
        expected = ["acceptable", "acceptable", "acceptable", "acceptable", "scam"]
        predicted = ["acceptable", "spam", "acceptable", "insult", "acceptable"]
        # 2 acceptables bloqués sur 4 ; la fraude manquée n'est pas un faux positif.
        self.assertEqual(evaluate.acceptable_false_positive_rate(expected, predicted), 0.5)

    def test_false_positive_rate_without_acceptable_messages(self):
        self.assertEqual(evaluate.acceptable_false_positive_rate(["scam"], ["spam"]), 0.0)

    def test_select_script(self):
        rows = [{"script": "french"}, {"script": "arabic"}, {"script": "french"}]
        self.assertEqual(evaluate.select_script(rows, ["a", "b", "c"], "french"), ["a", "c"])

    def test_confusion_table_rows_are_true_classes(self):
        table = evaluate.confusion_table(EXPECTED, PREDICTED)
        self.assertEqual(table[2], "| **acceptable** | 1 | 1 | 0 | 0 |")
        self.assertEqual(table[3], "| **insult** | 0 | 2 | 0 | 0 |")


class ReviewTests(unittest.TestCase):
    def setUp(self):
        self.rows = [{"label": "acceptable"}, {"label": "acceptable"},
                     {"label": "scam"}, {"label": "spam"}]
        self.results = [
            result("acceptable", 0.6, False),              # automatique, juste
            result("insult", 0.5, False),                  # automatique, acceptable bloqué
            result("acceptable", 0.3, True),               # revue, proposition fausse
            result("spam", 1.0, False, stage="rules"),     # règle, juste
        ]

    def test_review_is_never_counted_as_correct(self):
        counts = evaluate.review_counts(self.rows, self.results)
        self.assertEqual(counts["automatic"], 3)
        self.assertEqual(counts["automatic_errors"], 1)
        self.assertEqual(counts["acceptable_blocked"], 1)
        self.assertEqual(counts["review"], 1)
        self.assertEqual(counts["review_wrong"], 1)
        self.assertEqual(counts["rules"], 1)

    def test_automatic_errors_come_first(self):
        errors = evaluate.select_errors(self.rows, self.results, 10)
        self.assertEqual(len(errors), 2)                  # seulement les vraies erreurs
        self.assertFalse(errors[0][1]["needs_review"])    # l'erreur automatique d'abord
        self.assertTrue(errors[1][1]["needs_review"])


if __name__ == "__main__":
    unittest.main()
