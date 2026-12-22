"""Contrôle de qualité du CSV réservé au test final. Aucun apprentissage."""

import csv
import sys
import unicodedata
from collections import Counter
from itertools import combinations
from pathlib import Path
from statistics import mean, median, pstdev
from tempfile import NamedTemporaryFile

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "test.csv"
REPORT = ROOT / "results" / "dataset_statistics.md"
COLUMNS = ["id", "text", "label", "script"]
LABELS = ("acceptable", "insult", "scam", "spam")
SCRIPTS = ("french", "arabic", "arabizi")
PER_CELL = 20
TOTAL = PER_CELL * len(LABELS) * len(SCRIPTS)
SIMILARITY = 0.55


def normalize(text):
    """Clé de comparaison uniquement. Conserver lettres, accents et chiffres."""
    folded = unicodedata.normalize("NFC", text).casefold()
    cleaned = "".join(" " if unicodedata.category(c).startswith("P") else c
                      for c in folded)
    return " ".join(cleaned.split())


def suspicious_encoding(value):
    markers = ("�", "Ã©", "Ã¨", "Ã§", "Â ", "Ø§", "Ù„", "ðŸ", "â€™", "\ufeff")
    return any(m in value for m in markers) or any(
        unicodedata.category(c) == "Cc" for c in value
    )


def check_text(uid, text, script, errors, warnings):
    """Examiner une vue du texte, sans réécrire la publication."""
    visible = [
        c for c in text
        if unicodedata.category(c)[0] not in "CMZ"
        and c not in "\u115f\u1160\u2800\u3164\uffa0"
    ]
    if not visible:
        if text.strip():  # Les champs vides sont déjà signalés à la lecture.
            errors.append(f"ID {uid} : texte invisible.")
        return
    if all(unicodedata.category(c).startswith("P") for c in visible):
        warnings.append(f"ID {uid} : ponctuation seule, vérifier le contexte.")
        return

    # Les prix, les émojis et les chiffres de l'Arabizi ne sont pas des lettres.
    letters = [unicodedata.name(c, "") for c in visible if c.isalpha()]
    if not letters:
        return
    if script == "arabic" and all(name.startswith("LATIN ") for name in letters):
        warnings.append(f"ID {uid} : lettres latines uniquement pour arabic.")
    elif script in ("french", "arabizi") and all(
        name.startswith("ARABIC ") for name in letters
    ):
        warnings.append(f"ID {uid} : lettres arabes uniquement pour {script}.")


def read_rows(path, errors):
    rows = []
    try:
        with path.open(encoding="utf-8-sig", newline="") as stream:
            reader = csv.reader(stream, strict=True)
            if next(reader, None) != COLUMNS:
                errors.append("Colonnes attendues dans cet ordre : id,text,label,script.")
                return None
            for fields in reader:
                line = reader.line_num
                if len(fields) != len(COLUMNS):
                    errors.append(f"Ligne {line} : nombre de champs incorrect.")
                    continue
                for name, value in zip(COLUMNS, fields):
                    if not value.strip():
                        errors.append(f"Ligne {line} : valeur manquante ({name}).")
                    if suspicious_encoding(value):
                        errors.append(f"Ligne {line} : encodage suspect ({name}).")
                rows.append(dict(zip(COLUMNS, fields)))
    except UnicodeDecodeError as exc:
        errors.append(f"UTF-8 invalide : {exc}.")
    except PermissionError as exc:
        errors.append(f"Lecture CSV refusée : {exc}.")
    except (csv.Error, OSError) as exc:
        errors.append(f"Lecture CSV impossible : {exc}.")
    else:
        return rows
    return None  # Ne pas calculer de statistiques sur une lecture interrompue.


def check_rows(rows, errors, warnings):
    ids, exact, normalized = set(), {}, {}
    for row in rows:
        uid, text = row["id"].strip(), row["text"]
        if uid in ids:
            errors.append(f"Identifiant répété : {uid}.")
        ids.add(uid)
        for field, allowed in (("label", LABELS), ("script", SCRIPTS)):
            if row[field] not in allowed:
                errors.append(f"ID {uid} : {field} invalide ({row[field]}).")
        check_text(uid, text, row["script"], errors, warnings)
        key = normalize(text)
        if text in exact:
            errors.append(f"Doublon exact : {exact[text]} et {uid}.")
        elif key and key in normalized:
            errors.append(f"Doublon normalisé : {normalized[key]} et {uid}.")
        exact.setdefault(text, uid)
        if key:
            normalized.setdefault(key, uid)
    return normalized


def similar_pairs(normalized):
    """Jaccard sur les ensembles de groupes de trois caractères consécutifs."""
    grams = {}
    for key in normalized:
        if len(key) >= 3:
            grams[key] = {key[i:i + 3] for i in range(len(key) - 2)}
    pairs = []
    for a, b in combinations(grams, 2):
        common = len(grams[a] & grams[b])
        score = common / (len(grams[a]) + len(grams[b]) - common)
        if score >= SIMILARITY:
            pairs.append((score, normalized[a], normalized[b]))
    return sorted(pairs, reverse=True)


def distribution(rows, errors):
    counts = Counter((r["script"], r["label"]) for r in rows)
    table = ["| Écriture | " + " | ".join(LABELS) + " | Total |",
             "|---|" + "---:|" * (len(LABELS) + 1)]
    if len(rows) != TOTAL:
        errors.append(f"Effectif incorrect : {len(rows)} au lieu de {TOTAL}.")
    for script in SCRIPTS:
        values = []
        for label in LABELS:
            n = counts[script, label]
            if n != PER_CELL:
                errors.append(f"{script} / {label} : {n} au lieu de {PER_CELL}.")
            values.append(n)
        table.append(f"| {script} | " + " | ".join(map(str, values)) + f" | {sum(values)} |")
    totals = [sum(counts[s, label] for s in SCRIPTS) for label in LABELS]
    table.append("| Total | " + " | ".join(map(str, totals)) + f" | {sum(totals)} |")
    return table


def validate(path):
    errors = []
    warnings = []
    rows = read_rows(path, errors)
    if rows is None:
        message = "# Contrôle du jeu de test ByMap IA-01\n\nÉCHEC de lecture. Statistiques indisponibles.\n\n"
        return message + "".join(f"- {e}\n" for e in errors), errors
    normalized = check_rows(rows, errors, warnings)
    pairs = similar_pairs(normalized)
    table = distribution(rows, errors)
    status = "ÉCHEC" if errors else "OK"
    lines = [
        "# Contrôle du jeu de test ByMap IA-01", "",
        "Données synthétiques générées par IA. Validation humaine en attente.",
        "Test final uniquement. Exclure de tout entraînement et réglage.", "",
        f"**Contrôles techniques : {status}** — {len(errors)} erreur(s).",
        f"Avertissements sur les textes : {len(warnings)}. Paires à relire : {len(pairs)}.",
        f"Enregistrements lus avec quatre champs : {len(rows)} / {TOTAL}.", "",
        "## Répartition des couples valides", "", *table, "",
        "## Longueurs en caractères Unicode (espaces compris)", "",
        "| Classe | Minimum | Moyenne | Médiane | Maximum | Écart-type (population) |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for label in (*LABELS, "Ensemble"):
        sizes = [len(r["text"]) for r in rows if label == "Ensemble" or r["label"] == label]
        if sizes:
            lines.append(
                f"| {label} | {min(sizes)} | {mean(sizes):.2f} | {median(sizes):.1f} "
                f"| {max(sizes)} | {pstdev(sizes):.2f} |"
            )
    lines.extend(["", "## Avertissements sur les textes", ""])
    lines.extend(f"- {warning}" for warning in warnings)
    if not warnings:
        lines.append("Aucune ponctuation isolée ni incohérence manifeste d’alphabet détectée.")
    lines.append("Les textes mixtes et le choix entre français et Arabizi demandent une relecture.")
    lines.extend([
        "", "## Anomalies", "",
        "Schéma, champs vides, encodage, identifiants, valeurs autorisées, effectifs et doublons.",
        "Comparaison exacte puis NFC, casse, ponctuation et espaces.", "",
    ])
    lines.extend(f"- {error}" for error in errors)
    if not errors:
        lines.append("Aucune anomalie technique détectée.")
    lines.extend([
        "", "## Paires à relire", "",
        f"Jaccard sur trigrammes de caractères normalisés ≥ {SIMILARITY:.2f} : {len(pairs)} paire(s).",
        "Les doublons sont déjà traités séparément. Les paraphrases et traductions peuvent échapper au contrôle.",
        "Relire aussi les étiquettes, les écritures mixtes et les différences de longueur entre classes.", "",
    ])
    lines.extend(f"- ID {a} et {b} — {score:.3f}" for score, a, b in pairs)
    return "\n".join(lines).rstrip() + "\n", errors


def write_report(path, report):
    """Remplacer le rapport seulement après écriture complète dans le même dossier."""
    path.parent.mkdir(parents=True, exist_ok=True)
    stream = NamedTemporaryFile(
        mode="w", encoding="utf-8", newline="\n", dir=path.parent,
        suffix=".tmp", delete=False,
    )
    temporary = Path(stream.name)
    try:
        with stream:
            stream.write(report)
        temporary.replace(path)
    finally:
        temporary.unlink(missing_ok=True)


def main():
    report, errors = validate(DATA)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="replace")
    print(report)
    try:
        write_report(REPORT, report)
    except PermissionError as exc:
        print(f"Écriture du rapport refusée. Vérifiez les droits et les fichiers ouverts. {exc}", file=sys.stderr)
        return 1
    except OSError as exc:
        print(f"Écriture du rapport impossible. Vérifiez le chemin et le disque. {exc}", file=sys.stderr)
        return 1
    print("Rapport : results/dataset_statistics.md")
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
