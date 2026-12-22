"""Cascade de décision : règles, puis modèle, puis revue humaine.

1. Règles : quelques combinaisons d'indices très typiques de la fraude.
   Un indice seul (un numéro, un prix, un lien) ne suffit jamais.
2. Modèle : TF-IDF + régression logistique (models/moderation_model.joblib).
3. Revue humaine : si la probabilité du modèle est sous le seuil, le message
   est marqué « à revoir » ; l'étiquette renvoyée n'est qu'une proposition.

Fonction principale : moderate_text(text).
"""

import re
from pathlib import Path

import joblib

from app.preprocessing import URL, normalize_text

ROOT = Path(__file__).resolve().parents[1]
MODEL_PATH = ROOT / "models" / "moderation_model.joblib"

# Seuil de revue humaine, choisi sur data/validation.csv uniquement
# (voir scripts/choose_threshold.py et results/threshold_report.md).
REVIEW_THRESHOLD = 0.35

# Explication courte de chaque classe, pour le champ « reason ».
LABEL_NAMES = {
    "acceptable": "message acceptable",
    "insult": "propos insultant ou haineux",
    "scam": "suspicion d'arnaque ou de fraude",
    "spam": "spam ou diffusion abusive",
}


def normalize_keywords(words):
    """Normaliser les mots-clés comme les textes (minuscules, sans accents...)."""
    normalized = []
    for word in words:
        normalized.append(normalize_text(word))
    return normalized


# --- Vocabulaire des règles, en français, en derja (lettres arabes) et en arabizi ---

# Demande explicite d'envoyer ou de payer de l'argent (verbes à l'impératif).
PAYMENT_WORDS = normalize_keywords([
    "envoie", "envoyez", "payez", "réglez", "versez",
    "ab3ath", "7awel", "khalles", "5alles",
    "ابعث", "حول", "خلص",
])
# Frais à payer, typiques d'un faux gain (« payez les frais de livraison du lot »).
FEE_WORDS = normalize_keywords(["frais", "رسوم", "معلوم"])
# Promesse de gain.
GAIN_WORDS = normalize_keywords([
    "gagné", "gagnant", "félicitations", "remporté",
    "rba7t", "rbe7t", "ja2iza", "mon7a",
    "ربحت", "جائزة", "منحة",
])
# Demande de données sensibles.
CREDENTIAL_WORDS = normalize_keywords([
    "mot de passe", "carte bancaire", "code secret",
    "كلمة السر", "الكود السري",
])
# Mise en garde : celui qui prévient contre une arnaque n'en commet pas une.
# On y ajoute les conseils à la forme négative (« ne payez pas »).
WARNING_WORDS = normalize_keywords([
    "arnaque", "méfiez", "ne payez", "n'envoyez", "ne donnez",
    "ta7ayol", "radd belek", "rod belek", "ma tab3athch",
    "تحيل", "رد بالك", "ردو بالكم", "حذاري", "ما تبعثش",
])


def find_keyword(normalized_text, keywords):
    """Renvoyer le premier mot-clé présent dans le texte, ou None."""
    for keyword in keywords:
        if keyword in normalized_text:
            return keyword
    return None


def find_warning(normalized_text):
    """Renvoyer le premier mot de mise en garde trouvé au DÉBUT d'un mot, ou None.

    « \\b » est une frontière de mot : « ne payez » est trouvé dans
    « ne payez rien » mais pas dans « smartphone payez » (fin de « smartphone »).
    """
    for keyword in WARNING_WORDS:
        if re.search(r"\b" + re.escape(keyword), normalized_text):
            return keyword
    return None


def find_links(raw_text):
    """Liens du texte BRUT : le texte normalisé les a remplacés par <url>."""
    return URL.findall(raw_text)


def make_result(label, score, stage, reason, needs_review):
    """Les cinq informations demandées par ByMap."""
    return {
        "label": label,
        "score": round(score, 3),
        "stage": stage,
        "reason": reason,
        "needs_review": needs_review,
    }


def apply_rules(raw_text, normalized_text):
    """Étape 1 : renvoyer une décision si une règle s'applique, sinon None.

    Chaque règle exige DEUX indices. Le score vaut 1.0 : ce n'est pas une
    probabilité, il signifie « condition de la règle remplie ».
    """
    # Une mise en garde contient souvent les mêmes mots qu'une arnaque :
    # on laisse alors le modèle décider.
    if find_warning(normalized_text):
        return None

    has_phone = "<phone>" in normalized_text
    payment = find_keyword(normalized_text, PAYMENT_WORDS)
    fee = find_keyword(normalized_text, FEE_WORDS)
    gain = find_keyword(normalized_text, GAIN_WORDS)
    credential = find_keyword(normalized_text, CREDENTIAL_WORDS)
    links = find_links(raw_text)

    # Règle 1 : numéro de téléphone + demande d'envoyer de l'argent.
    if has_phone and payment:
        return make_result("scam", 1.0, "rules",
                           f"Règle : numéro de téléphone + demande de paiement (« {payment} »).",
                           False)

    # Règle 2 : promesse de gain + paiement ou frais à régler.
    if gain and (payment or fee):
        money_word = payment if payment else fee
        return make_result("scam", 1.0, "rules",
                           f"Règle : promesse de gain (« {gain} ») + paiement (« {money_word} »).",
                           False)

    # Règle 3 : lien + promesse de gain ou demande de données sensibles.
    if links and (gain or credential):
        bait = gain if gain else credential
        return make_result("scam", 1.0, "rules",
                           f"Règle : lien ({links[0]}) + appât (« {bait} »).",
                           False)

    return None


# Le modèle est chargé une seule fois, au premier appel, puis gardé en mémoire.
_model = None


def get_model():
    """Charger le pipeline entraîné à l'étape 3 (sans le réentraîner)."""
    global _model
    if _model is None:
        if not MODEL_PATH.exists():
            raise FileNotFoundError(
                f"Modèle introuvable : {MODEL_PATH}. Lancer scripts/train_model.py.")
        _model = joblib.load(MODEL_PATH)
    return _model


def model_decision(raw_text, threshold):
    """Étapes 2 et 3 : décision du modèle, ou renvoi en revue humaine."""
    model = get_model()
    # Le pipeline applique lui-même normalize_text : on lui donne le texte brut.
    probabilities = model.predict_proba([raw_text])[0]

    # Chercher la classe la plus probable.
    best_index = 0
    for index in range(len(probabilities)):
        if probabilities[index] > probabilities[best_index]:
            best_index = index
    label = str(model.classes_[best_index])    # str : texte Python simple, prêt pour JSON
    score = float(probabilities[best_index])   # float : nombre Python simple

    if score < threshold:
        return make_result(label, score, "human_review",
                           f"Confiance faible ({score:.2f} < {threshold:.2f}) : "
                           f"{LABEL_NAMES[label]} à confirmer par un humain.",
                           True)
    return make_result(label, score, "model",
                       f"Modèle : {LABEL_NAMES[label]} (probabilité {score:.2f}).",
                       False)


def moderate_text(text, threshold=REVIEW_THRESHOLD):
    """Modérer un texte court : règles, puis modèle, puis revue humaine.

    Renvoie un dictionnaire : label, score, stage, reason, needs_review.
    Lève ValueError si le texte est vide.
    """
    if not isinstance(text, str):
        raise ValueError("Le texte doit être une chaîne de caractères.")
    normalized_text = normalize_text(text)
    if normalized_text == "":
        raise ValueError("Le texte est vide.")

    rule_result = apply_rules(text, normalized_text)
    if rule_result is not None:
        return rule_result
    return model_decision(text, threshold)
