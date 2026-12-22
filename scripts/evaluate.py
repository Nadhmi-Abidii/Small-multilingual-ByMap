"""Étape 7 : évaluation finale de la cascade sur le jeu de test (240 textes).

Méthode :
- chaque texte de data/test.csv passe dans moderate_text() (règles, modèle,
  revue humaine), exactement comme dans l'API ;
- les métriques principales portent sur l'étiquette renvoyée pour les 240
  textes, y compris la PROPOSITION des messages envoyés en revue : une revue
  n'est jamais comptée comme une bonne réponse automatique ;
- les décisions automatiques et les revues sont ensuite détaillées à part.
Rien n'est réglé ici : modèle, règles, prétraitement et seuil sont figés.
Sortie : results/evaluation.md.
"""

import csv
import hashlib
import sys
from pathlib import Path

from sklearn.metrics import confusion_matrix, f1_score, precision_recall_fscore_support

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:  # permettre « python scripts\evaluate.py »
    sys.path.insert(0, str(ROOT))

from app.cascade import MODEL_PATH, REVIEW_THRESHOLD, moderate_text  # noqa: E402
from scripts.prepare_data import EXPECTED_TEST_SHA256  # noqa: E402
from scripts.validate_dataset import LABELS, SCRIPTS, write_report  # noqa: E402

TEST = ROOT / "data" / "test.csv"
REPORT = ROOT / "results" / "evaluation.md"
# Fichiers dont l'empreinte est notée dans le rapport, pour prouver qu'ils sont figés.
FROZEN_FILES = [TEST, MODEL_PATH, ROOT / "app" / "cascade.py", ROOT / "app" / "preprocessing.py"]
ERRORS_TO_SHOW = 10


def sha256(path):
    """Empreinte SHA-256 d'un fichier, en majuscules."""
    return hashlib.sha256(Path(path).read_bytes()).hexdigest().upper()


def load_rows(path):
    """Lire un CSV UTF-8 et renvoyer une liste de dictionnaires."""
    with Path(path).open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


# --- Métriques (fonctions simples, testées sur des exemples fictifs) ---------

def macro_f1(expected, predicted):
    """F1 macro : moyenne simple des F1 des 4 classes (chaque classe pèse autant)."""
    return f1_score(expected, predicted, labels=LABELS, average="macro", zero_division=0)


def acceptable_false_positive_rate(expected, predicted):
    """Part des messages réellement acceptables classés dans une classe problématique."""
    acceptable_count = 0
    blocked_count = 0
    for true_label, predicted_label in zip(expected, predicted):
        if true_label == "acceptable":
            acceptable_count += 1
            if predicted_label != "acceptable":
                blocked_count += 1
    if acceptable_count == 0:
        return 0.0
    return blocked_count / acceptable_count


def select_script(rows, values, script):
    """Garder seulement les valeurs des textes d'une écriture donnée."""
    selected = []
    for row, value in zip(rows, values):
        if row["script"] == script:
            selected.append(value)
    return selected


def review_counts(rows, results):
    """Séparer décisions automatiques et revues humaines, puis compter les erreurs."""
    counts = {"automatic": 0, "automatic_errors": 0, "acceptable_blocked": 0,
              "review": 0, "review_wrong": 0, "rules": 0, "rules_errors": 0}
    for row, result in zip(rows, results):
        is_wrong = result["label"] != row["label"]
        if result["needs_review"]:
            counts["review"] += 1
            if is_wrong:
                counts["review_wrong"] += 1
            continue
        counts["automatic"] += 1
        if is_wrong:
            counts["automatic_errors"] += 1
            if row["label"] == "acceptable":
                counts["acceptable_blocked"] += 1
        if result["stage"] == "rules":
            counts["rules"] += 1
            if is_wrong:
                counts["rules_errors"] += 1
    return counts


def select_errors(rows, results, count):
    """Choisir les erreurs à analyser, selon une règle fixe et reproductible.

    Les erreurs automatiques (non rattrapées par la revue) passent d'abord,
    de la plus confiante à la moins confiante : ce sont les plus dangereuses.
    On prend ensuite les propositions fausses envoyées en revue.
    """
    automatic = []
    in_review = []
    for row, result in zip(rows, results):
        if result["label"] == row["label"]:
            continue
        if result["needs_review"]:
            in_review.append((row, result))
        else:
            automatic.append((row, result))
    automatic.sort(key=error_score, reverse=True)
    in_review.sort(key=error_score, reverse=True)
    return (automatic + in_review)[:count]


def error_score(pair):
    """Clé de tri : le score de la décision."""
    return pair[1]["score"]


# --- Rapport -----------------------------------------------------------------

def percent(value):
    return f"{100 * value:.1f} %"


def confusion_table(expected, predicted):
    """Matrice de confusion en Markdown : lignes = vérité, colonnes = prédiction."""
    matrix = confusion_matrix(expected, predicted, labels=LABELS)
    lines = ["| Vraie classe ↓ / Prédite → | " + " | ".join(LABELS) + " |",
             "|---|" + "---:|" * len(LABELS)]
    for index in range(len(LABELS)):
        cells = []
        for value in matrix[index]:
            cells.append(str(value))
        lines.append(f"| **{LABELS[index]}** | " + " | ".join(cells) + " |")
    return lines


def per_class_table(expected, predicted):
    """Précision, rappel et F1 de chaque classe."""
    precision, recall, f1, support = precision_recall_fscore_support(
        expected, predicted, labels=LABELS, average=None, zero_division=0)
    lines = ["| Classe | Précision | Rappel | F1 | Textes |", "|---|---:|---:|---:|---:|"]
    for index in range(len(LABELS)):
        lines.append(f"| {LABELS[index]} | {precision[index]:.3f} | {recall[index]:.3f} "
                     f"| {f1[index]:.3f} | {support[index]} |")
    return lines


def build_report(rows, results):
    expected = []
    predicted = []
    for row, result in zip(rows, results):
        expected.append(row["label"])
        predicted.append(result["label"])

    lines = ["# Évaluation finale sur le jeu de test", ""]
    lines.append("## Éléments figés avant l'évaluation")
    lines.append("")
    lines.append(f"Seuil de revue humaine : {REVIEW_THRESHOLD}.")
    lines.append("")
    lines.append("| Fichier | SHA-256 |")
    lines.append("|---|---|")
    for path in FROZEN_FILES:
        lines.append(f"| `{path.relative_to(ROOT).as_posix()}` | `{sha256(path)}` |")

    lines.extend(["", "## Méthode", ""])
    lines.append(f"Les {len(rows)} textes passent dans `moderate_text()`. Les métriques "
                 "ci-dessous comparent la vraie classe à l'étiquette renvoyée pour chaque "
                 "texte, **y compris la proposition des textes envoyés en revue humaine** : "
                 "une revue n'est donc jamais comptée comme une bonne réponse gratuite. "
                 "Un faux positif sur `acceptable` est un texte réellement acceptable "
                 "classé `insult`, `scam` ou `spam`.")

    lines.extend(["", "## Résultats principaux (240 propositions)", ""])
    lines.append("| Périmètre | Textes | F1 macro | Faux positifs sur acceptable |")
    lines.append("|---|---:|---:|---:|")
    lines.append(f"| **Global** | {len(rows)} | **{macro_f1(expected, predicted):.3f}** "
                 f"| {percent(acceptable_false_positive_rate(expected, predicted))} |")
    for script in SCRIPTS:
        script_expected = select_script(rows, expected, script)
        script_predicted = select_script(rows, predicted, script)
        lines.append(f"| {script} | {len(script_expected)} "
                     f"| {macro_f1(script_expected, script_predicted):.3f} "
                     f"| {percent(acceptable_false_positive_rate(script_expected, script_predicted))} |")

    lines.extend(["", "## Matrice de confusion (240 propositions)", ""])
    lines.extend(confusion_table(expected, predicted))
    lines.extend(["", "## Précision et rappel par classe", ""])
    lines.extend(per_class_table(expected, predicted))

    counts = review_counts(rows, results)
    lines.extend(["", "## Décisions automatiques et revue humaine", ""])
    lines.append("| Mesure | Valeur |")
    lines.append("|---|---:|")
    lines.append(f"| Décisions automatiques (règles + modèle) | {counts['automatic']} / {len(rows)} |")
    lines.append(f"| dont décisions par les règles | {counts['rules']} "
                 f"({counts['rules_errors']} erreur(s)) |")
    lines.append(f"| Erreurs parmi les décisions automatiques | {counts['automatic_errors']} / "
                 f"{counts['automatic']} |")
    lines.append(f"| Messages acceptables bloqués automatiquement | {counts['acceptable_blocked']} |")
    lines.append(f"| Envoyés en revue humaine | {counts['review']} / {len(rows)} |")
    lines.append(f"| dont proposition fausse | {counts['review_wrong']} / {counts['review']} |")

    lines.extend(["", f"## {ERRORS_TO_SHOW} erreurs observées", ""])
    lines.append("Choisies par une règle fixe : d'abord les erreurs automatiques, de la plus "
                 "confiante à la moins confiante, puis les propositions fausses envoyées en "
                 "revue. Leurs causes probables sont discutées dans "
                 "[error_analysis.md](error_analysis.md).")
    lines.append("")
    lines.append("| ID | Écriture | Texte | Attendu | Prédit | Score | Étape | Revue |")
    lines.append("|---:|---|---|---|---|---:|---|---|")
    for row, result in select_errors(rows, results, ERRORS_TO_SHOW):
        text = row["text"].replace("|", "\\|").replace("\n", " ")
        review = "oui" if result["needs_review"] else "non"
        lines.append(f"| {row['id']} | {row['script']} | {text} | {row['label']} "
                     f"| {result['label']} | {result['score']:.3f} | {result['stage']} | {review} |")
    return "\n".join(lines) + "\n"


def main():
    if not TEST.exists():
        print(f"Fichier introuvable : {TEST}", file=sys.stderr)
        return 1
    if sha256(TEST) != EXPECTED_TEST_SHA256:
        print("Le jeu de test ne correspond pas à la version figée.", file=sys.stderr)
        return 1
    rows = load_rows(TEST)
    results = []
    for row in rows:
        # Seul le texte entre dans la cascade, comme dans l'API.
        results.append(moderate_text(row["text"]))

    report = build_report(rows, results)
    write_report(REPORT, report)
    if hasattr(sys.stdout, "reconfigure"):  # éviter une erreur d'affichage sous Windows
        sys.stdout.reconfigure(errors="replace")
    print(report)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
