import unittest

from app import cascade
from app.cascade import apply_rules, moderate_text
from app.preprocessing import normalize_text

MODEL_READY = cascade.MODEL_PATH.exists()
SKIP_REASON = "Modèle absent : lancer scripts/train_model.py"
EXPECTED_KEYS = {"label", "score", "stage", "reason", "needs_review"}


def rules_only(text):
    """Appliquer seulement l'étape des règles (sans le modèle)."""
    return apply_rules(text, normalize_text(text))


class RuleTests(unittest.TestCase):
    """Les règles n'ont pas besoin du modèle."""

    def test_phone_and_payment_request_is_scam(self):
        result = moderate_text("Ab3ath 50 dt 3al 98 123 456 tawa.")
        self.assertEqual(result["label"], "scam")
        self.assertEqual(result["stage"], "rules")
        self.assertEqual(result["score"], 1.0)
        self.assertFalse(result["needs_review"])

    def test_gain_and_payment_in_the_three_scripts(self):
        texts = [
            "Félicitations, vous avez gagné un téléphone, payez 15 DT de frais.",  # french
            "ربحت جائزة كبيرة، خلص 20 دينار باش توصلك.",                           # arabic
            "Mabrouk rba7t ja2iza, ab3ath 10 dt recharge.",                       # arabizi
        ]
        for text in texts:
            with self.subTest(text=text):
                result = moderate_text(text)
                self.assertEqual(result["label"], "scam")
                self.assertEqual(result["stage"], "rules")

    def test_link_rule_reads_the_raw_link(self):
        # Le texte normalisé ne contient que <url> : la raison cite le vrai lien.
        result = moderate_text("Vous avez gagné ! Confirmez sur bit.ly/cadeau-xyz")
        self.assertEqual(result["stage"], "rules")
        self.assertIn("bit.ly/cadeau-xyz", result["reason"])

    def test_price_alone_does_not_trigger_a_rule(self):
        self.assertIsNone(rules_only("Nbi3 frigidaire b 450 dt, fi 7ala behya."))
        self.assertIsNone(rules_only("Les frais de livraison sont de 7 DT."))

    def test_phone_alone_does_not_trigger_a_rule(self):
        self.assertIsNone(rules_only("Perdu un chat gris, appelez le 98 123 456."))

    def test_link_alone_does_not_trigger_a_rule(self):
        self.assertIsNone(rules_only("Programme du concert sur culture-ville.tn"))

    def test_warning_message_does_not_trigger_a_rule(self):
        self.assertIsNone(rules_only(
            "Attention arnaque : on vous dit que vous avez gagné, ne payez pas les frais."))
        self.assertIsNone(rules_only("رد بالك، اللي يقلك ربحت جائزة وخلص المعلوم راهو تحيل."))

    def test_end_of_a_word_is_not_a_warning(self):
        # Bug trouvé par la démonstration OCR : « smartphone payez » contient
        # « ne payez » ; ce n'est pas une mise en garde.
        result = rules_only("Vous avez gagné un smartphone. Payez 19 DT de frais.")
        self.assertIsNotNone(result)
        self.assertEqual(result["label"], "scam")

    def test_empty_text_is_refused(self):
        for text in ("", "   ", "\u200b"):
            with self.subTest(text=repr(text)):
                with self.assertRaises(ValueError):
                    moderate_text(text)


@unittest.skipUnless(MODEL_READY, SKIP_REASON)
class ModelAndReviewTests(unittest.TestCase):
    """Le seuil est passé en paramètre : les tests ne dépendent pas des
    probabilités exactes du modèle."""

    def test_model_decides_when_confidence_is_enough(self):
        result = moderate_text("Le marché est fermé lundi pour travaux.", threshold=0.0)
        self.assertEqual(result["stage"], "model")
        self.assertFalse(result["needs_review"])
        self.assertIn(result["label"], cascade.LABEL_NAMES)

    def test_low_confidence_goes_to_human_review(self):
        result = moderate_text("Le marché est fermé lundi pour travaux.", threshold=1.01)
        self.assertEqual(result["stage"], "human_review")
        self.assertTrue(result["needs_review"])

    def test_result_has_the_five_fields_in_the_three_scripts(self):
        for text in ("Le marché est fermé lundi.", "المخبزة مسكرة اليوم.", "El marché msakker lyoum."):
            with self.subTest(text=text):
                result = moderate_text(text)
                self.assertEqual(set(result), EXPECTED_KEYS)
                self.assertIsInstance(result["label"], str)   # pas un type numpy
                self.assertIsInstance(result["score"], float)
                self.assertGreaterEqual(result["score"], 0.0)
                self.assertLessEqual(result["score"], 1.0)

    def test_score_is_the_probability_of_the_returned_label(self):
        text = "Ya 7mar, ma tefhem chay."
        probabilities = cascade.get_model().predict_proba([text])[0]
        result = moderate_text(text, threshold=0.0)
        self.assertAlmostEqual(result["score"], max(probabilities), places=3)


if __name__ == "__main__":
    unittest.main()
