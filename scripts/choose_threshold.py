"""Comparer quelques seuils de revue humaine sur data/validation.csv.

Le jeu de test n'est jamais lu ici. Pour chaque seuil, la cascade complète
(règles, modèle, revue) est appliquée aux 120 textes de validation, puis on
mesure :
- la part des messages envoyés en revue humaine ;
- les messages acceptables bloqués automatiquement (faux positifs) ;
- les erreurs restantes parmi les décisions automatiques.
Un message envoyé en revue n'est jamais compté comme bien classé : on indique
aussi combien de propositions envoyées en revue étaient fausses.
Sortie : results/threshold_report.md.
"""

import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:  # permettre « python scripts\choose_threshold.py »
    sys.path.insert(0, str(ROOT))

from app.cascade import REVIEW_THRESHOLD, moderate_text  # noqa: E402
from scripts.validate_dataset import write_report  # noqa: E402

VALIDATION = ROOT / "data" / "validation.csv"
REPORT = ROOT / "results" / "threshold_report.md"

# Seuils simples autour de la probabilité maximale moyenne observée (0,37).
# Avec 4 classes, une probabilité de 0,25 correspond à une réponse au hasard.
CANDIDATE_THRESHOLDS = [0.30, 0.35, 0.40, 0.45, 0.50]
# Hypothèse de capacité : au plus la moitié des messages peut partir en revue,
# sinon le service ne trie presque plus rien.
MAX_REVIEW_SHARE = 0.50


def load_rows(path):
    """Lire un CSV UTF-8 et renvoyer une liste de dictionnaires."""
    with Path(path).open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def measure(rows, threshold):
    """Appliquer la cascade avec ce seuil et compter les résultats."""
    counts = {
        "review": 0,              # messages envoyés en revue humaine
        "wrong_in_review": 0,     # dont la proposition du modèle était fausse
        "automatic": 0,           # décisions prises sans humain
        "automatic_errors": 0,    # dont fausses
        "acceptable_blocked": 0,  # acceptables classés autrement, sans humain
        "rules": 0,               # décisions prises par les règles
    }
    for row in rows:
        result = moderate_text(row["text"], threshold=threshold)
        is_wrong = result["label"] != row["label"]
        if result["needs_review"]:
            counts["review"] += 1
            if is_wrong:
                counts["wrong_in_review"] += 1
            continue
        counts["automatic"] += 1
        if result["stage"] == "rules":
            counts["rules"] += 1
        if is_wrong:
            counts["automatic_errors"] += 1
            if row["label"] == "acceptable":
                counts["acceptable_blocked"] += 1
    return counts


def recommend(all_counts, total):
    """Critère de choix, écrit pour rendre la décision reproductible
    (formulé après une première lecture du tableau, sur la validation) :
    parmi les seuils qui envoient au plus MAX_REVIEW_SHARE des messages en revue,
    garder celui qui bloque le moins de messages acceptables (le risque cité
    par ByMap) ; en cas d'égalité, celui qui envoie le moins en revue.
    """
    best_threshold = None
    best_counts = None
    for threshold, counts in all_counts:
        if counts["review"] > MAX_REVIEW_SHARE * total:
            continue  # trop de travail pour les modérateurs
        if best_counts is None:
            better = True
        elif counts["acceptable_blocked"] < best_counts["acceptable_blocked"]:
            better = True
        elif (counts["acceptable_blocked"] == best_counts["acceptable_blocked"]
              and counts["review"] < best_counts["review"]):
            better = True
        else:
            better = False
        if better:
            best_threshold = threshold
            best_counts = counts
    return best_threshold


def build_report(rows, all_counts):
    """Rapport Markdown : un tableau, une ligne par seuil."""
    total = len(rows)
    acceptable_total = 0
    for row in rows:
        if row["label"] == "acceptable":
            acceptable_total += 1

    lines = [
        "# Choix du seuil de revue humaine",
        "",
        f"Validation : {total} textes, dont {acceptable_total} acceptables. "
        "Le jeu de test n'a pas été utilisé.",
        "",
        "| Seuil | En revue | Propositions fausses en revue | Décisions automatiques "
        "| Erreurs automatiques | Acceptables bloqués |",
        "|---:|---:|---:|---:|---:|---:|",
    ]
    for threshold, counts in all_counts:
        review_share = 100 * counts["review"] / total
        if counts["automatic"] > 0:
            error_share = 100 * counts["automatic_errors"] / counts["automatic"]
        else:
            error_share = 0.0
        lines.append(
            f"| {threshold:.2f} | {counts['review']} ({review_share:.0f} %) "
            f"| {counts['wrong_in_review']} | {counts['automatic']} "
            f"| {counts['automatic_errors']} ({error_share:.0f} %) "
            f"| {counts['acceptable_blocked']} / {acceptable_total} |")
    lines.append("")
    lines.append(f"Critère : au plus {MAX_REVIEW_SHARE:.0%} des messages en revue, puis le moins "
                 "possible de messages acceptables bloqués, puis le moins de revue.")
    lines.append(f"Seuil recommandé par ce critère : **{recommend(all_counts, total):.2f}**. "
                 f"Seuil utilisé dans app/cascade.py : **{REVIEW_THRESHOLD:.2f}**.")
    lines.append("Les décisions des règles ne dépendent pas du seuil "
                 f"({all_counts[0][1]['rules']} sur la validation).")
    return "\n".join(lines) + "\n"


def main():
    if not VALIDATION.exists():
        print(f"Fichier introuvable : {VALIDATION}.", file=sys.stderr)
        return 1
    rows = load_rows(VALIDATION)
    all_counts = []
    for threshold in CANDIDATE_THRESHOLDS:
        all_counts.append((threshold, measure(rows, threshold)))
    report = build_report(rows, all_counts)
    write_report(REPORT, report)
    if hasattr(sys.stdout, "reconfigure"):  # éviter une erreur d'affichage sous Windows
        sys.stdout.reconfigure(errors="replace")
    print(report)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
