"""Brique visuelle, option A : lire le texte d'une image puis le modérer.

extract_text(image_path)   → texte lu par Tesseract
moderate_image(image_path) → décision de la cascade sur ce texte

L'image ne passe jamais directement dans le modèle : seul le texte extrait
est envoyé à moderate_text(), exactement comme un message écrit.
"""

import os
import shutil
from pathlib import Path

import pytesseract
from PIL import Image, UnidentifiedImageError

from app.cascade import moderate_text

ROOT = Path(__file__).resolve().parents[1]
# Modèles de langue officiels (ara, fra, eng) téléchargés dans le projet.
LOCAL_TESSDATA = ROOT / "tessdata"
# Emplacement par défaut de Tesseract sous Windows, s'il n'est pas dans le PATH.
WINDOWS_TESSERACT = Path(r"C:\Program Files\Tesseract-OCR\tesseract.exe")
# Arabe + français + anglais (l'anglais aide pour les lettres latines de l'Arabizi).
LANGUAGES = "ara+fra+eng"


def configure_tesseract():
    """Indiquer à pytesseract où trouver le programme et les langues."""
    if shutil.which("tesseract") is None and WINDOWS_TESSERACT.exists():
        pytesseract.pytesseract.tesseract_cmd = str(WINDOWS_TESSERACT)
    if LOCAL_TESSDATA.exists():
        # Variable d'environnement lue par Tesseract pour trouver *.traineddata.
        os.environ["TESSDATA_PREFIX"] = str(LOCAL_TESSDATA)


def prepare_for_ocr(image):
    """Niveaux de gris puis agrandissement ×2.

    Tesseract lit mieux des caractères assez grands (environ 300 DPI). Sur les
    10 images de démonstration, ce réglage générique a rendu lisibles le titre
    de l'affiche arabe et le « 70% » de l'annonce arabe.
    """
    gray = image.convert("L")
    return gray.resize((gray.width * 2, gray.height * 2), Image.LANCZOS)


def extract_text(image_path):
    """Lire le texte d'une image avec Tesseract.

    Exemple : extract_text("data/images/img04_fr_scam.png")
              → "FÉLICITATIONS !\nVous avez gagné ..."
    Lève FileNotFoundError (image absente), ValueError (fichier qui n'est pas
    une image) ou RuntimeError (Tesseract ou une langue indisponible).
    """
    path = Path(image_path)
    if not path.is_file():
        raise FileNotFoundError(f"Image introuvable : {path}")
    try:
        with Image.open(path) as original:
            image = prepare_for_ocr(original)
    except (UnidentifiedImageError, OSError):
        raise ValueError(f"Fichier illisible comme image : {path.name}")

    configure_tesseract()
    try:
        text = pytesseract.image_to_string(image, lang=LANGUAGES)
    except pytesseract.TesseractNotFoundError:
        raise RuntimeError("Tesseract indisponible : installer Tesseract OCR.")
    except pytesseract.TesseractError as error:
        raise RuntimeError(f"Erreur Tesseract (langue manquante ?) : {error}")
    return text.strip()


def moderate_image(image_path):
    """Extraire le texte de l'image, puis appliquer la cascade existante.

    Renvoie le résultat de moderate_text() (label, score, stage, reason,
    needs_review) complété par « extracted_text », le texte réellement lu.
    Lève ValueError si aucun texte lisible n'est trouvé.
    """
    text = extract_text(image_path)
    if text == "":
        raise ValueError(f"Aucun texte lisible dans l'image : {Path(image_path).name}")
    result = moderate_text(text)
    result["extracted_text"] = text
    return result
