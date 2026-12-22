import unittest
from pathlib import Path

from scripts import train_model

# Petit jeu factice : deux textes par classe, suffisant pour vérifier la mécanique.
TINY_TEXTS = [
    "Le marché ouvre à huit heures", "Bonne fête à tous les voisins",
    "Espèce d'idiot, tais-toi", "T'es qu'un imbécile",
    "Paie les frais avant de recevoir ton lot", "Envoie une recharge pour débloquer le colis",
    "PROMO PROMO PROMO partagez partout", "Abonnez-vous à ma page, partagez partout",
]
TINY_LABELS = ["acceptable", "acceptable", "insult", "insult",
               "scam", "scam", "spam", "spam"]


def tiny_model():
    model = train_model.build_pipeline("char_wb", (2, 5))
    model.fit(TINY_TEXTS, TINY_LABELS)
    return model


class TrainModelTests(unittest.TestCase):
    def test_model_takes_raw_text_and_returns_one_of_four_classes(self):
        # Seul le texte entre dans le modèle : ni identifiant, ni écriture.
        model = tiny_model()
        self.assertEqual(list(model.classes_), ["acceptable", "insult", "scam", "spam"])
        prediction = model.predict(["Paie les frais avant de recevoir le colis"])[0]
        self.assertIn(prediction, model.classes_)

    def test_probabilities_sum_to_one(self):
        probabilities = tiny_model().predict_proba(["Bonjour les voisins"])[0]
        self.assertEqual(len(probabilities), 4)
        self.assertAlmostEqual(sum(probabilities), 1.0)

    def test_training_is_reproducible(self):
        first = tiny_model().predict_proba(TINY_TEXTS)
        second = tiny_model().predict_proba(TINY_TEXTS)
        self.assertEqual(first.tolist(), second.tolist())

    def test_macro_f1_by_script(self):
        rows = [
            {"script": "french", "label": "spam"}, {"script": "french", "label": "scam"},
            {"script": "arabic", "label": "spam"}, {"script": "arabic", "label": "scam"},
            {"script": "arabizi", "label": "spam"}, {"script": "arabizi", "label": "scam"},
        ]
        predictions = ["spam", "scam", "spam", "spam", "spam", "scam"]
        scores = train_model.macro_f1_by_script(rows, predictions)
        self.assertEqual(scores["french"], 1.0)   # tout juste
        self.assertEqual(scores["arabizi"], 1.0)
        self.assertLess(scores["arabic"], 1.0)    # une erreur sur deux

    def test_training_script_never_reads_the_test_set(self):
        # Garde-fou simple : le script d'entraînement ne mentionne pas test.csv.
        source = Path(train_model.__file__).read_text(encoding="utf-8")
        self.assertNotIn("test.csv", source)


if __name__ == "__main__":
    unittest.main()
