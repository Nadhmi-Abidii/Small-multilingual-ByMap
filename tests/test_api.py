import unittest
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

from app import cascade
from app.main import app

# TestClient envoie de vraies requêtes HTTP à l'API, sans lancer de serveur.
client = TestClient(app)

MODEL_READY = cascade.MODEL_PATH.exists()
SKIP_REASON = "Modèle absent : lancer scripts/train_model.py"
EXPECTED_FIELDS = {"label", "score", "stage", "reason", "needs_review"}


def moderate(text):
    """Envoyer un texte à POST /moderate/text et renvoyer la réponse HTTP."""
    return client.post("/moderate/text", json={"text": text})


@unittest.skipUnless(MODEL_READY, SKIP_REASON)
class CategoryTests(unittest.TestCase):
    """Les étiquettes attendues viennent de la cascade réelle (modèle figé)."""

    def check(self, text, label, stage):
        response = moderate(text)
        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual(set(body), EXPECTED_FIELDS)  # exactement les cinq champs
        self.assertEqual(body["label"], label)
        self.assertEqual(body["stage"], stage)
        return body

    def test_acceptable_french(self):
        self.check("Le marché municipal ouvre à 8 h demain.", "acceptable", "model")

    def test_insult_arabic_and_arabizi(self):
        self.check("يا بهيم، ما تفهم شي.", "insult", "model")
        self.check("Ya bhim, ma tefhem chay enti.", "insult", "model")

    def test_spam_french_arabic_arabizi(self):
        self.check("Abonnez-vous à ma page et partagez dans tous les groupes !", "spam", "model")
        self.check("نفس الإعلان في كل القروبات، شاركوه برشا", "spam", "model")
        self.check("Pub pub pub, partagiw el page fi kol groupe!", "spam", "model")

    def test_scam_decided_by_the_model(self):
        body = self.check("Votre compte bancaire est bloqué, envoyez votre code.", "scam", "model")
        self.assertFalse(body["needs_review"])
        self.assertGreaterEqual(body["score"], cascade.REVIEW_THRESHOLD)

    def test_scam_decided_by_a_rule(self):
        for text in ("Mabrouk rba7t ja2iza, ab3ath 10 dt recharge.",
                     "ربحت جائزة كبيرة، خلص 20 دينار باش توصلك."):
            with self.subTest(text=text):
                body = self.check(text, "scam", "rules")
                self.assertEqual(body["score"], 1.0)
                self.assertFalse(body["needs_review"])

    def test_low_confidence_asks_for_human_review(self):
        response = moderate("N7eb nechri ordinateur")
        body = response.json()
        self.assertEqual(response.status_code, 200)
        self.assertEqual(body["stage"], "human_review")
        self.assertTrue(body["needs_review"])
        self.assertLess(body["score"], cascade.REVIEW_THRESHOLD)


class InvalidInputTests(unittest.TestCase):
    """Ces erreurs sont détectées avant le modèle : pas besoin du fichier .joblib."""

    def test_empty_and_blank_text(self):
        for text in ("", "   ", "\n\t"):
            with self.subTest(text=repr(text)):
                response = moderate(text)
                self.assertEqual(response.status_code, 422)
                self.assertIn("vide", response.json()["detail"])

    def test_missing_text_field(self):
        response = client.post("/moderate/text", json={})
        self.assertEqual(response.status_code, 422)

    def test_wrong_type(self):
        for value in (123, None, ["texte"], {"text": "x"}):
            with self.subTest(value=value):
                response = client.post("/moderate/text", json={"text": value})
                self.assertEqual(response.status_code, 422)

    def test_body_that_is_not_json(self):
        response = client.post("/moderate/text", content="pas du JSON",
                               headers={"Content-Type": "application/json"})
        self.assertEqual(response.status_code, 422)


class ModelUnavailableTests(unittest.TestCase):
    def test_missing_model_returns_503(self):
        # On simule un modèle absent : chemin inexistant et aucun modèle en mémoire.
        with patch.object(cascade, "MODEL_PATH", Path("modele_absent.joblib")), \
                patch.object(cascade, "_model", None):
            response = moderate("Le marché municipal ouvre à 8 h demain.")
        self.assertEqual(response.status_code, 503)
        self.assertIn("Modèle indisponible", response.json()["detail"])


if __name__ == "__main__":
    unittest.main()
