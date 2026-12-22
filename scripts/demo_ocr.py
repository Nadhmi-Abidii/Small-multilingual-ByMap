"""Démonstration de la brique visuelle : OCR + cascade sur les 10 images.

Pour chaque image de data/images/, le texte est réellement extrait par
Tesseract (app/ocr.py), puis seul ce texte est envoyé à la cascade.
Sortie : results/ocr_demo.md (tableau complet).
"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:  # permettre « python scripts\demo_ocr.py »
    sys.path.insert(0, str(ROOT))

from app.ocr import moderate_image  # noqa: E402
from scripts.make_images import IMAGES, OUTPUT_DIR, original_text  # noqa: E402
from scripts.validate_dataset import write_report  # noqa: E402

REPORT = ROOT / "results" / "ocr_demo.md"


def one_line(text):
    """Texte sur une ligne, sûr dans un tableau Markdown."""
    parts = []
    for line in text.splitlines():
        if line.strip():
            parts.append(line.strip())
    return " / ".join(parts).replace("|", "\\|")


def run_image(image):
    """OCR + cascade sur une image ; renvoie une ligne du tableau."""
    path = OUTPUT_DIR / image["file"]
    try:
        result = moderate_image(path)
    except (ValueError, RuntimeError, FileNotFoundError) as error:
        # Image sans texte lisible, Tesseract absent... : on l'écrit tel quel.
        return (f"| {image['file']} | {original_text(image)} | (erreur : {error}) "
                f"| {image['expected']} | — | — | — | — | ✗ |"), False

    correct = result["label"] == image["expected"]
    mark = "✓" if correct else "✗"
    review = "oui" if result["needs_review"] else "non"
    row = (f"| {image['file']} | {original_text(image)} | {one_line(result['extracted_text'])} "
           f"| {image['expected']} | {result['label']} | {result['score']:.3f} "
           f"| {result['stage']} | {review} | {mark} |")
    return row, correct


def main():
    lines = [
        "# Démonstration OCR + cascade (10 images)",
        "",
        "Texte réellement extrait par Tesseract 5 (ara+fra+eng), puis modéré par la cascade.",
        "",
        "| Image | Texte original | Texte extrait | Attendu | Obtenu | Score | Étape "
        "| Revue | Correct |",
        "|---|---|---|---|---|---:|---|---|:---:|",
    ]
    correct_count = 0
    for image in IMAGES:
        row, correct = run_image(image)
        lines.append(row)
        if correct:
            correct_count += 1
    lines.append("")
    lines.append(f"Classification correcte : {correct_count} / {len(IMAGES)}. "
                 "Une image envoyée en revue n'est comptée correcte que si la proposition "
                 "du modèle est juste.")
    report = "\n".join(lines) + "\n"
    write_report(REPORT, report)
    if hasattr(sys.stdout, "reconfigure"):  # éviter une erreur d'affichage sous Windows
        sys.stdout.reconfigure(errors="replace")
    print(report)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
