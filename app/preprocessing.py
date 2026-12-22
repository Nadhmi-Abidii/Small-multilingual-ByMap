"""Prétraitement multilingue commun à l'entraînement, aux règles et à l'API.

La fonction principale, normalize_text, produit une vue du texte destinée aux
calculs. Le texte original n'est jamais modifié sur le disque.

Principes :
- garder les chiffres, car en Arabizi 3, 5, 7 et 9 sont des lettres ;
- garder les émojis, qui portent du sens (🤫, 🎁, 🔥) ;
- remplacer les liens, adresses et numéros par des jetons, car leur présence
  compte, pas leur valeur exacte ;
- réduire les variantes d'écriture qui ne changent pas le sens.
"""

import re
import unicodedata

PLACEHOLDERS = ("<url>", "<email>", "<phone>")

# Chiffres arabes orientaux et persans vers les chiffres occidentaux.
ARABIC_DIGITS = str.maketrans("٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹", "01234567890123456789")

# Variantes de lettres arabes non couvertes par la suppression des diacritiques.
ARABIC_LETTERS = str.maketrans({
    "ٱ": "ا",  # alif wasla
    "ى": "ي",  # alif maqsura, souvent confondue avec ya
    "ة": "ه",  # ta marbuta, souvent écrite ha en derja
    "ی": "ي",  # ya persan (claviers persans)
    "ک": "ك",  # kaf persan
    "ـ": None,  # tatweel, simple allongement graphique
})

EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")

# --- Liens : trois formes simples, essayées l'une après l'autre ---------------
# 1. Avec protocole ou www : https://promo.tn/x, www.promo.tn
URL_WITH_PROTOCOL = r"(?:https?://|www\.)\S+"
# 2. Domaine suivi d'un chemin, quelle que soit l'extension : goo.gl/xyz,
#    bymap.app/offre. Le « / » évite les faux positifs comme « fin.Merci ».
URL_WITH_PATH = r"\b[\w-]+(?:\.[\w-]+)*\.[a-z]{2,}/\S*"
# 3. Domaine seul avec une extension connue : promo.tn, colis.example
URL_KNOWN_DOMAIN = (
    r"\b[\w-]+(?:\.[\w-]+)*\.(?:com|net|org|tn|fr|ly|me|io|info|biz|xyz|link"
    r"|site|online|shop|app|example)\b"
)
URL = re.compile(
    URL_WITH_PROTOCOL + "|" + URL_WITH_PATH + "|" + URL_KNOWN_DOMAIN,
    re.IGNORECASE,
)

# --- Téléphones tunisiens (8 chiffres) ----------------------------------------
# Indicatif facultatif : +216, 00216 ou 216, suivi ou non d'un séparateur.
PHONE_PREFIX = r"(?:(?:\+|00)?216[\s.-]?)?"
# Format 2-3-3 : 98 123 456, 98.123.456 ou 98123456 (séparateurs facultatifs).
PHONE_2_3_3 = r"\d{2}[\s.-]?\d{3}[\s.-]?\d{3}"
# Format 2-2-2-2 : 98 12 34 56 ou 98-12-34-56 (séparateurs obligatoires).
PHONE_2_2_2_2 = r"\d{2}[\s.-]\d{2}[\s.-]\d{2}[\s.-]\d{2}"
# Un nombre suivi d'une devise est un montant, pas un numéro.
CURRENCY = r"(?:dt|tnd|dinars?|millimes?|دينار|د\.ت)"
PHONE = re.compile(
    r"(?<![\w+])"                  # ne commence pas au milieu d'un mot ou d'un nombre
    + PHONE_PREFIX
    + "(?:" + PHONE_2_2_2_2 + "|" + PHONE_2_3_3 + ")"
    + r"(?!\w)"                    # se termine à la fin du nombre
    + r"(?!\s*" + CURRENCY + ")",  # et n'est pas suivi d'une devise
    re.IGNORECASE,
)
# Trois répétitions ou plus d'une lettre, d'un signe ou d'un émoji.
# Les chiffres sont exclus pour ne pas transformer 1000 en 100.
ELONGATION = re.compile(r"([^\W\d_]|[^\w\s])\1{2,}")


def remove_invisible(text):
    """Supprimer les caractères de formatage invisibles (catégorie Unicode Cf)."""
    return "".join(c for c in text if unicodedata.category(c) != "Cf")


def mask_entities(text):
    """Remplacer adresses électroniques, liens et numéros par des jetons."""
    text = EMAIL.sub(" <email> ", text)  # avant URL : une adresse contient un domaine
    text = URL.sub(" <url> ", text)
    return PHONE.sub(" <phone> ", text)


def strip_marks(text):
    """Supprimer accents français et diacritiques arabes en une seule passe.

    La décomposition NFD sépare la lettre de sa marque : é devient e + accent,
    أ devient ا + hamza. On retire ensuite les marques (catégorie Mn).
    """
    decomposed = unicodedata.normalize("NFD", text)
    kept = "".join(c for c in decomposed if unicodedata.category(c) != "Mn")
    return unicodedata.normalize("NFC", kept)


def reduce_elongation(text):
    """Limiter les répétitions à deux : barchaaaa → barchaa, !!!!! → !!."""
    return ELONGATION.sub(r"\1\1", text)


def normalize_text(text):
    """Vue normalisée d'une publication, identique pour toutes les étapes."""
    text = unicodedata.normalize("NFKC", text)  # formes de présentation arabes, pleine chasse
    text = remove_invisible(text)
    text = text.translate(ARABIC_DIGITS)
    text = mask_entities(text)
    text = text.casefold()
    text = strip_marks(text)
    text = text.translate(ARABIC_LETTERS)
    text = reduce_elongation(text)
    return " ".join(text.split())
