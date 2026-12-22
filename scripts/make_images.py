"""Créer les 10 images synthétiques de la démonstration OCR (data/images/).

Chaque image imite une affiche, une annonce ou une capture de publication.
Les textes sont originaux et fictifs : ni personne réelle, ni numéro réel
(préfixe 1, non attribué aux abonnés), ni lien actif (domaine .example).

Sous Windows, Pillow n'a pas le moteur raqm qui lie les lettres arabes.
On prépare donc le texte arabe avant de le dessiner :
- arabic_reshaper choisit la forme liée de chaque lettre ;
- bidi.get_display remet les caractères dans l'ordre d'affichage (droite à gauche).
"""

import sys
from pathlib import Path

import arabic_reshaper
from bidi import get_display
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
OUTPUT_DIR = ROOT / "data" / "images"
# Arial (police Windows) contient les lettres latines et arabes. Tahoma a été
# essayée d'abord : Tesseract ne lisait plus certaines lignes arabes.
FONT_REGULAR = Path(r"C:\Windows\Fonts\arial.ttf")
FONT_BOLD = Path(r"C:\Windows\Fonts\arialbd.ttf")
WIDTH = 900

# Les 10 images : fichier, écriture, classe attendue, style, lignes de texte.
IMAGES = [
    {"file": "img01_fr_acceptable.png", "script": "french", "expected": "acceptable",
     "style": "poster", "lines": ["Boulangerie Ennour", "Ouverture samedi à 7 h",
                                  "Pain, gâteaux et café", "Rue des Oliviers, Sidi Bouzid"]},
    {"file": "img02_ar_acceptable.png", "script": "arabic", "expected": "acceptable",
     "style": "poster", "lines": ["سوق الفلاحين", "كل يوم أحد من الصباح",
                                  "خضرة وغلال طازجة بسوم معقول"]},
    {"file": "img03_az_acceptable.png", "script": "arabizi", "expected": "acceptable",
     "style": "post", "lines": ["Nbi3 makinet 9ahwa jdida", "150 dt, ma testa3meltech",
                                "Tnajem tjarrabha 9bal ma tchriha"]},
    {"file": "img04_fr_scam.png", "script": "french", "expected": "scam",
     "style": "ad", "lines": ["FÉLICITATIONS !", "Vous avez gagné un smartphone",
                              "Payez 19 DT de frais de livraison", "sur cadeau-ville.example"]},
    {"file": "img05_ar_scam.png", "script": "arabic", "expected": "scam",
     "style": "ad", "lines": ["تخفيض 70% على الهواتف", "ابعث 30 دينار تسبقة على الرقم 11 222 333",
                              "والطلبية توصلك غدوة"]},
    {"file": "img06_az_scam.png", "script": "arabizi", "expected": "scam",
     "style": "post", "lines": ["Mabrouk, rba7t voyage l Tourkia !",
                                "Khalles 50 dt frais el dossier tawa", "w nab3athlek el billet"]},
    {"file": "img07_fr_insult.png", "script": "french", "expected": "insult",
     "style": "post", "lines": ["Ton resto c'est une poubelle", "et toi t'es qu'un incapable"]},
    {"file": "img08_ar_insult.png", "script": "arabic", "expected": "insult",
     "style": "post", "lines": ["يا حمار، ما تعرف تخدم شي", "ما عندك حتى قيمة"]},
    {"file": "img09_fr_spam.png", "script": "french", "expected": "spam",
     "style": "poster", "lines": ["MEGA PROMO MEGA PROMO", "Partagez cette affiche",
                                  "dans TOUS les groupes", "Abonnez-vous à notre page !!!"]},
    {"file": "img10_az_spam.png", "script": "arabizi", "expected": "spam",
     "style": "poster", "lines": ["Abonniw lel page mte3na", "w partagiw fi 10 groupes",
                                  "bech tdakhlou lel tirage"]},
]

# Couleurs (fond, texte) de chaque style.
STYLES = {
    "poster": ("#FFF4D6", "#5A2E0E"),  # affiche : fond crème, texte brun
    "ad": ("#FFE14D", "#B00020"),      # annonce criarde : fond jaune, texte rouge
    "post": ("#FFFFFF", "#1C1E21"),    # capture de publication : fond blanc
}


def original_text(image):
    """Texte d'origine d'une image, lignes séparées par des espaces."""
    return " ".join(image["lines"])


def display_form(line, script):
    """Préparer une ligne pour le dessin : formes liées et ordre droite-gauche pour l'arabe."""
    if script == "arabic":
        return get_display(arabic_reshaper.reshape(line))
    return line


def draw_post_frame(draw, height):
    """Cadre d'une capture de publication : avatar rond, barre et boutons sans texte."""
    draw.rectangle([0, 0, WIDTH - 1, height - 1], outline="#CCD0D5", width=3)
    draw.ellipse([30, 25, 90, 85], fill="#8AB4F8")                # avatar anonyme
    draw.rectangle([110, 40, 330, 58], fill="#E4E6EB")            # nom masqué
    draw.line([30, height - 70, WIDTH - 30, height - 70], fill="#E4E6EB", width=2)
    for left in (60, 360, 660):                                    # boutons J'aime, etc.
        draw.rounded_rectangle([left, height - 52, left + 180, height - 22],
                               radius=8, fill="#F0F2F5")


def make_image(image):
    """Dessiner une image et l'enregistrer en PNG."""
    background, color = STYLES[image["style"]]
    title_font = ImageFont.truetype(str(FONT_BOLD), 46)
    body_font = ImageFont.truetype(str(FONT_REGULAR), 38)
    line_height = 70
    top = 120 if image["style"] == "post" else 60
    height = top + line_height * len(image["lines"]) + (100 if image["style"] == "post" else 60)

    canvas = Image.new("RGB", (WIDTH, height), background)
    draw = ImageDraw.Draw(canvas)
    if image["style"] == "post":
        draw_post_frame(draw, height)
    else:
        draw.rectangle([12, 12, WIDTH - 13, height - 13], outline=color, width=6)

    y = top
    for index in range(len(image["lines"])):
        line = display_form(image["lines"][index], image["script"])
        # Titre en gras sur les affiches et annonces ; texte normal ailleurs.
        if index == 0 and image["style"] != "post":
            font = title_font
        else:
            font = body_font
        text_width = draw.textlength(line, font=font)
        if image["style"] == "post" and image["script"] == "arabic":
            x = WIDTH - 40 - text_width          # publication arabe : alignée à droite
        elif image["style"] == "post":
            x = 40                               # publication latine : alignée à gauche
        else:
            x = (WIDTH - text_width) / 2         # affiche : centrée
        draw.text((x, y), line, font=font, fill=color)
        y += line_height

    canvas.save(OUTPUT_DIR / image["file"])


def main():
    for font in (FONT_REGULAR, FONT_BOLD):
        if not font.exists():
            print(f"Police introuvable : {font} (script prévu pour Windows).", file=sys.stderr)
            return 1
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    for image in IMAGES:
        make_image(image)
        print(f"Créée : data/images/{image['file']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
