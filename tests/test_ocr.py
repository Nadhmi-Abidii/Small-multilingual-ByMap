import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import pytesseract
from PIL import Image

from app import cascade, ocr

IMAGES = Path(__file__).resolve().parents[1] / "data" / "images"
MODEL_READY = cascade.MODEL_PATH.exists()


def tesseract_ready():
    """Vrai si Tesseract est installé et connaît l'arabe.

    Fonctionne sous Windows (dossier tessdata/ du projet) comme dans Docker
    (langues installées par apt) : on interroge directement Tesseract.
    """
    ocr.configure_tesseract()
    try:
        languages = pytesseract.get_languages()
    except pytesseract.TesseractNotFoundError:
        return False
    return "ara" in languages


TESSERACT_READY = tesseract_ready()


class InputErrorTests(unittest.TestCase):
    """Erreurs détectées avant Tesseract."""

    def test_missing_image(self):
        with self.assertRaises(FileNotFoundError):
            ocr.extract_text("image_absente.png")

    def test_file_that_is_not_an_image(self):
        with TemporaryDirectory() as folder:
            fake = Path(folder) / "faux.png"
            fake.write_text("ceci n'est pas une image", encoding="utf-8")
            with self.assertRaises(ValueError):
                ocr.extract_text(fake)


@unittest.skipUnless(TESSERACT_READY, "Tesseract ou tessdata/ara.traineddata absent")
class TesseractTests(unittest.TestCase):
    def test_blank_image_has_no_readable_text(self):
        with TemporaryDirectory() as folder:
            blank = Path(folder) / "blanc.png"
            Image.new("RGB", (400, 200), "white").save(blank)
            self.assertEqual(ocr.extract_text(blank), "")
            with self.assertRaises(ValueError):
                ocr.moderate_image(blank)

    def test_missing_tesseract_program(self):
        # On simule un Tesseract introuvable.
        with patch.object(ocr, "configure_tesseract"), \
                patch.object(pytesseract.pytesseract, "tesseract_cmd", "tesseract_absent"):
            with self.assertRaises(RuntimeError):
                ocr.extract_text(IMAGES / "img01_fr_acceptable.png")

    def test_french_text_is_extracted(self):
        text = ocr.extract_text(IMAGES / "img04_fr_scam.png")
        self.assertIn("Vous avez gagné un smartphone", text)

    def test_arabic_text_is_extracted_in_reading_order(self):
        text = ocr.extract_text(IMAGES / "img05_ar_scam.png")
        self.assertIn("ابعث 30 دينار", text)
        self.assertIn("11 222 333", text)

    @unittest.skipUnless(MODEL_READY, "Modèle absent : lancer scripts/train_model.py")
    def test_image_goes_through_the_same_cascade(self):
        result = ocr.moderate_image(IMAGES / "img04_fr_scam.png")
        # Les cinq champs de la cascade, plus le texte réellement lu.
        self.assertEqual(set(result), {"label", "score", "stage", "reason",
                                       "needs_review", "extracted_text"})
        self.assertEqual(result["label"], "scam")
        self.assertEqual(result["stage"], "rules")  # gain + paiement


if __name__ == "__main__":
    unittest.main()
