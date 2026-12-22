"""Étape 3 : entraîner le modèle TF-IDF + régression logistique.

Entrées : data/train.csv pour apprendre, data/validation.csv pour choisir.
Sorties : models/moderation_model.joblib (le modèle entraîné),
          results/training_report.md (scores de validation).

Le jeu de test n'est jamais lu ici : il est réservé à l'évaluation finale.
Seule la colonne « text » entre dans le modèle ; « script » sert uniquement
à calculer les scores par écriture.
"""

import csv
import sys
from pathlib import Path

import joblib
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import f1_score
from sklearn.pipeline import Pipeline

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:  # permettre « python scripts\train_model.py »
    sys.path.insert(0, str(ROOT))

from app.preprocessing import normalize_text  # noqa: E402
from scripts.validate_dataset import SCRIPTS, write_report  # noqa: E402

TRAIN = ROOT / "data" / "train.csv"
VALIDATION = ROOT / "data" / "validation.csv"
MODEL = ROOT / "models" / "moderation_model.joblib"
REPORT = ROOT / "results" / "training_report.md"

# Deux façons de découper le texte en caractéristiques, comparées sur la
# validation uniquement. La meilleure (F1 macro) est enregistrée.
CANDIDATES = {
    "mots (1 à 2 mots)": {"analyzer": "word", "ngram_range": (1, 2)},
    "caractères (2 à 5)": {"analyzer": "char_wb", "ngram_range": (2, 5)},
}


def load_rows(path):
    """Lire un CSV UTF-8 et renvoyer une liste de dictionnaires (une ligne = un texte)."""
    with Path(path).open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def texts_and_labels(rows):
    """Séparer les entrées du modèle (textes) et les réponses attendues (classes)."""
    texts = []
    labels = []
    for row in rows:
        texts.append(row["text"])
        labels.append(row["label"])
    return texts, labels


def build_pipeline(analyzer, ngram_range):
    """Créer le modèle : TF-IDF puis régression logistique, enchaînés.

    - TfidfVectorizer transforme chaque texte en vecteur de nombres :
      un poids par mot ou groupe de caractères, élevé s'il est fréquent dans
      ce texte mais rare dans les autres.
    - LogisticRegression apprend un poids par caractéristique et par classe,
      puis donne une probabilité pour chacune des 4 classes.
    Le Pipeline garantit que le même prétraitement sert à l'entraînement
    et à la prédiction.
    """
    vectorizer = TfidfVectorizer(
        preprocessor=normalize_text,  # même normalisation partout (app/preprocessing.py)
        analyzer=analyzer,
        ngram_range=ngram_range,
        sublinear_tf=True,            # une répétition compte, mais pas proportionnellement
    )
    classifier = LogisticRegression(max_iter=1000)  # assez d'itérations pour converger
    return Pipeline([("tfidf", vectorizer), ("classifier", classifier)])


def macro_f1_by_script(rows, predictions):
    """F1 macro calculé séparément pour chaque écriture (french, arabic, arabizi)."""
    scores = {}
    for script in SCRIPTS:
        expected = []
        predicted = []
        for row, prediction in zip(rows, predictions):
            if row["script"] == script:
                expected.append(row["label"])
                predicted.append(prediction)
        scores[script] = f1_score(expected, predicted, average="macro")
    return scores


def train_and_score(settings, train_rows, validation_rows):
    """Entraîner une configuration sur train, la noter sur validation.

    Renvoie (modèle entraîné, F1 macro global, F1 macro par écriture).
    """
    train_texts, train_labels = texts_and_labels(train_rows)
    validation_texts, validation_labels = texts_and_labels(validation_rows)

    pipeline = build_pipeline(settings["analyzer"], settings["ngram_range"])
    pipeline.fit(train_texts, train_labels)

    predictions = pipeline.predict(validation_texts)
    overall = f1_score(validation_labels, predictions, average="macro")
    by_script = macro_f1_by_script(validation_rows, predictions)
    return pipeline, overall, by_script


def build_report(results, best_name, train_count, validation_count):
    """Rapport Markdown des scores de validation."""
    lines = [
        "# Entraînement du modèle (étape 3)",
        "",
        f"Entraînement : {train_count} textes. Validation : {validation_count} textes.",
        "Le jeu de test n'a pas été utilisé.",
        "",
        "| Découpage TF-IDF | F1 macro | french | arabic | arabizi |",
        "|---|---:|---:|---:|---:|",
    ]
    for name, overall, by_script in results:
        lines.append(f"| {name} | {overall:.3f} | {by_script['french']:.3f} "
                     f"| {by_script['arabic']:.3f} | {by_script['arabizi']:.3f} |")
    lines.append("")
    lines.append(f"Modèle retenu : **{best_name}** (meilleur F1 macro sur la validation).")
    lines.append("Avec 40 textes de validation par écriture, une erreur de plus ou de moins "
                 "change le score par écriture de plusieurs points : ces écarts restent indicatifs.")
    return "\n".join(lines) + "\n"


def main():
    for path in (TRAIN, VALIDATION):
        if not path.exists():
            print(f"Fichier introuvable : {path}. Lancer d'abord scripts/prepare_data.py.",
                  file=sys.stderr)
            return 1
    train_rows = load_rows(TRAIN)
    validation_rows = load_rows(VALIDATION)

    # Comparer les candidats sur la validation et garder le meilleur.
    results = []
    best_name = None
    best_score = -1.0
    best_pipeline = None
    for name, settings in CANDIDATES.items():
        pipeline, overall, by_script = train_and_score(settings, train_rows, validation_rows)
        results.append((name, overall, by_script))
        if overall > best_score:  # en cas d'égalité, le premier candidat est gardé
            best_name = name
            best_score = overall
            best_pipeline = pipeline

    # Enregistrer le modèle retenu (TF-IDF + régression logistique en un seul objet).
    MODEL.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(best_pipeline, MODEL)

    report = build_report(results, best_name, len(train_rows), len(validation_rows))
    write_report(REPORT, report)
    if hasattr(sys.stdout, "reconfigure"):  # éviter une erreur d'affichage sous Windows
        sys.stdout.reconfigure(errors="replace")
    print(report)
    print(f"Modèle enregistré : {MODEL.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
