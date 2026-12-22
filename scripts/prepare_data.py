"""Préparer les données d'entraînement et de validation. Aucun apprentissage.

Entrées : data/pool/{french,arabic,arabizi}.csv, 600 textes synthétiques
          rédigés en scénarios de deux variantes.
Sorties : data/train.csv (480), data/validation.csv (120),
          results/data_preparation.md.

Le jeu de test est ouvert en lecture seule pour une seule raison : rejeter
tout texte d'entraînement qui le recopierait. Le rapport n'affiche que des
identifiants et des scores, jamais les textes du test.
"""

import csv
import hashlib
import io
import random
import sys
from collections import Counter
from pathlib import Path
from statistics import mean

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:  # permettre « python scripts\prepare_data.py »
    sys.path.insert(0, str(ROOT))

from app.preprocessing import normalize_text  # noqa: E402
from scripts.validate_dataset import LABELS, SCRIPTS, check_text, write_report  # noqa: E402

# Un fichier par écriture, dans l'ordre de SCRIPTS (french, arabic, arabizi).
POOL_FILES = (
    ROOT / "data" / "pool" / "french.csv",
    ROOT / "data" / "pool" / "arabic.csv",
    ROOT / "data" / "pool" / "arabizi.csv",
)
TEST = ROOT / "data" / "test.csv"
TRAIN = ROOT / "data" / "train.csv"
VALIDATION = ROOT / "data" / "validation.csv"
REPORT = ROOT / "results" / "data_preparation.md"

POOL_COLUMNS = ["id", "scenario", "text", "label", "script"]
TEST_COLUMNS = ["id", "text", "label", "script"]
OUT_COLUMNS = ["id", "text", "label", "script", "scenario"]
SEED = 42
PER_CELL = 50       # textes par couple écriture × classe
VARIANTS = 2        # variantes par scénario
VAL_PER_CELL = 10   # textes de validation par couple, soit 5 scénarios
# Seuils fixés AVANT toute exécution, jamais ajustés pour faire passer un texte :
# en cas d'échec, on réécrit le texte d'entraînement.
TEST_SIMILARITY = 0.50   # plus strict que le seuil de relecture du test (0,55)
POOL_SIMILARITY = 0.50
NEAR_INFO = 0.35         # simple indicateur de proximité, non bloquant
# Mots entiers partagés : avertissement à examiner par un humain, non bloquant,
# car une expression courante (« يا جماعة », « svp ») n'est pas une fuite en soi.
TEST_WORD_WARNING = 0.50
# Version figée du jeu de test contre laquelle les données ont été contrôlées.
EXPECTED_TEST_SHA256 = "969A315A1FBC2230A50B3983165356397E2F92E45D81EF7BFFC51649076C6263"


# ---------------------------------------------------------------------------
# Petits outils
# ---------------------------------------------------------------------------

def sha256(path):
    """Empreinte SHA-256 d'un fichier, en majuscules (comme Get-FileHash)."""
    content = Path(path).read_bytes()
    return hashlib.sha256(content).hexdigest().upper()


def trigrams(text):
    """Ensemble des groupes de trois caractères consécutifs du texte normalisé.

    Exemple : "salut" → {"sal", "alu", "lut"}.
    On travaille sur la vue normalisée, celle que verra le modèle.
    """
    normalized = normalize_text(text)
    # Un texte de moins de 3 caractères forme à lui seul un unique « groupe ».
    if len(normalized) < 3:
        return {normalized}
    groups = set()
    for start in range(len(normalized) - 2):
        groups.add(normalized[start:start + 3])
    return groups


def words(text):
    """Ensemble des mots de la vue normalisée, séparés par les espaces."""
    return set(normalize_text(text).split())


def jaccard(first, second):
    """Indice de Jaccard : éléments communs / éléments distincts au total.

    Exemple : {a, b, c} et {b, c, d} → 2 communs / 4 au total = 0,5.
    Le résultat va de 0 (rien en commun) à 1 (ensembles identiques).
    """
    union_size = len(first | second)        # « | » : union de deux ensembles
    if union_size == 0:
        return 0.0
    common_size = len(first & second)       # « & » : intersection
    return common_size / union_size


def count_by_cell(rows):
    """Compter les textes de chaque couple (écriture, classe).

    Un Counter est un dictionnaire qui renvoie 0 pour une clé absente.
    """
    counts = Counter()
    for row in rows:
        cell = (row["script"], row["label"])
        counts[cell] += 1
    return counts


def scenarios_of(rows):
    """Ensemble des scénarios présents dans une liste de lignes."""
    scenarios = set()
    for row in rows:
        scenarios.add(row["scenario"])
    return scenarios


def row_id(row):
    """Clé de tri : l'identifiant de la ligne."""
    return row["id"]


# ---------------------------------------------------------------------------
# Lecture
# ---------------------------------------------------------------------------

def read_csv(path, columns, errors):
    """Lire un CSV UTF-8 et renvoyer une liste de dictionnaires.

    Renvoie None si le fichier est illisible, vide ou si l'en-tête diffère.
    Les problèmes sont ajoutés à la liste errors au lieu d'arrêter le programme.
    """
    name = Path(path).name
    try:
        with Path(path).open(encoding="utf-8-sig", newline="") as stream:
            reader = csv.reader(stream, strict=True)
            header = next(reader, None)  # première ligne, ou None si le fichier est vide
            if header is None:
                errors.append(f"Lecture impossible de {name} : fichier vide.")
                return None
            if header[:len(columns)] != columns:
                errors.append(f"{name} : colonnes attendues {','.join(columns)}.")
                return None
            rows = []
            for fields in reader:
                if len(fields) != len(header):
                    errors.append(f"{name} ligne {reader.line_num} : nombre de champs incorrect.")
                    continue
                # zip associe chaque nom de colonne à sa valeur :
                # ["id", "text"] et ["7", "salam"] → {"id": "7", "text": "salam"}
                rows.append(dict(zip(header, fields)))
            return rows
    except (OSError, UnicodeDecodeError, csv.Error) as exc:
        errors.append(f"Lecture impossible de {name} : {exc}.")
        return None


# ---------------------------------------------------------------------------
# Contrôles
# ---------------------------------------------------------------------------

def check_pool(rows, errors, warnings, per_cell, variants):
    """Contrôles de structure : valeurs, scénarios, effectifs, doublons."""
    seen_ids = set()
    rows_by_scenario = {}      # scénario → liste de ses variantes
    first_id_by_text = {}      # texte exact → premier identifiant qui l'utilise
    first_id_by_key = {}       # texte normalisé → premier identifiant qui l'utilise

    for row in rows:
        uid = row["id"]
        text = row["text"]

        # 1. Identifiant unique, valeurs autorisées, texte lisible.
        if uid in seen_ids:
            errors.append(f"Identifiant répété : {uid}.")
        seen_ids.add(uid)
        if row["label"] not in LABELS or row["script"] not in SCRIPTS:
            errors.append(f"{uid} : label ou script invalide.")
        check_text(uid, text, row["script"], errors, warnings)

        # 2. Regrouper les variantes par scénario.
        if row["scenario"] not in rows_by_scenario:
            rows_by_scenario[row["scenario"]] = []
        rows_by_scenario[row["scenario"]].append(row)

        # 3. Doublons : même texte exact, ou même texte après normalisation.
        key = normalize_text(text)
        if text in first_id_by_text:
            errors.append(f"Doublon exact dans le pool : {first_id_by_text[text]} et {uid}.")
        elif key != "" and key in first_id_by_key:
            errors.append(f"Doublon normalisé dans le pool : {first_id_by_key[key]} et {uid}.")
        # On ne mémorise que la première apparition de chaque texte.
        if text not in first_id_by_text:
            first_id_by_text[text] = uid
        if key not in first_id_by_key:
            first_id_by_key[key] = uid

    # 4. Chaque scénario : une seule écriture, une seule classe, le bon nombre de variantes.
    for scenario in sorted(rows_by_scenario):
        members = rows_by_scenario[scenario]
        cells = set()
        for member in members:
            cells.add((member["script"], member["label"]))
        if len(cells) != 1:
            errors.append(f"Scénario {scenario} : variantes de classes "
                          "ou d'écritures différentes.")
        if len(members) != variants:
            errors.append(f"Scénario {scenario} : {len(members)} variante(s) "
                          f"au lieu de {variants}.")

    # 5. Effectif attendu dans chaque couple écriture × classe.
    counts = count_by_cell(rows)
    for script in SCRIPTS:
        for label in LABELS:
            count = counts[(script, label)]
            if count != per_cell:
                errors.append(f"{script} / {label} : {count} au lieu de {per_cell}.")


def check_pool_similarity(rows, errors, threshold):
    """Deux scénarios différents ne doivent pas se ressembler en surface.

    Sinon, une quasi-copie pourrait se retrouver d'un côté en entraînement et
    de l'autre en validation, ce qui gonflerait les scores de validation.
    Renvoie la similarité maximale observée.
    """
    # Calculer les trigrammes une seule fois par texte.
    all_trigrams = []
    for row in rows:
        all_trigrams.append(trigrams(row["text"]))

    best = 0.0
    # Comparer chaque paire une seule fois : i < j.
    for i in range(len(rows)):
        for j in range(i + 1, len(rows)):
            first = rows[i]
            second = rows[j]
            if first["scenario"] == second["scenario"]:
                continue  # les variantes d'un scénario restent toujours ensemble
            score = jaccard(all_trigrams[i], all_trigrams[j])
            best = max(best, score)
            if score >= threshold:
                errors.append(f"Scénarios trop proches : {first['id']} et {second['id']} "
                              f"({score:.3f}).")
    return best


def check_against_test(rows, test_rows, errors, warnings, threshold, near, word_warning):
    """Comparer chaque texte du pool à chaque texte du test.

    - copie normalisée, ou trigrammes >= threshold : erreur bloquante ;
    - mots entiers >= word_warning : avertissement à examiner par un humain.
    Renvoie (meilleur score trigrammes, paire correspondante,
    nombre de paires proches, meilleur score sur les mots).
    """
    # Préparer une seule fois les trois vues de chaque texte de test.
    test_entries = []
    for test_row in test_rows:
        test_entries.append({
            "id": test_row["id"],
            "normalized": normalize_text(test_row["text"]),
            "trigrams": trigrams(test_row["text"]),
            "words": words(test_row["text"]),
        })

    best_score = 0.0
    best_pair = None
    near_pairs = 0
    best_word_score = 0.0

    for row in rows:
        row_normalized = normalize_text(row["text"])
        row_trigrams = trigrams(row["text"])
        row_words = words(row["text"])

        for test in test_entries:
            # 1. Copie après normalisation : erreur, inutile d'aller plus loin.
            if row_normalized == test["normalized"]:
                errors.append(f"{row['id']} recopie le test n° {test['id']} (normalisé).")
                continue

            # 2. Ressemblance de surface sur les trigrammes : bloquante au seuil.
            score = jaccard(row_trigrams, test["trigrams"])
            if score > best_score:
                best_score = score
                best_pair = (row["id"], test["id"])
            if score >= threshold:
                errors.append(f"{row['id']} trop proche du test n° {test['id']} ({score:.3f}).")
            elif score >= near:
                near_pairs += 1

            # 3. Second regard, sur les mots entiers : il repère un texte court
            #    presque contenu dans un texte de test plus long. Non bloquant.
            word_score = jaccard(row_words, test["words"])
            best_word_score = max(best_word_score, word_score)
            if word_score >= word_warning:
                warnings.append(f"{row['id']} partage beaucoup de mots avec le test "
                                f"n° {test['id']} ({word_score:.3f}) : à examiner.")

    return best_score, best_pair, near_pairs, best_word_score


# ---------------------------------------------------------------------------
# Répartition entraînement / validation
# ---------------------------------------------------------------------------

def split(rows, seed, variants, val_per_cell):
    """Répartition stratifiée par couple et groupée par scénario.

    Pour chaque couple écriture × classe, on mélange la liste triée des
    scénarios avec un générateur initialisé par la graine, puis on envoie les
    premiers en validation. Les deux variantes d'un scénario partent donc
    toujours du même côté.
    """
    rng = random.Random(seed)  # générateur indépendant : même graine → même tirage

    # 1. Lister les scénarios de chaque couple écriture × classe.
    scenarios_by_cell = {}
    for row in rows:
        cell = (row["script"], row["label"])
        if cell not in scenarios_by_cell:
            scenarios_by_cell[cell] = set()
        scenarios_by_cell[cell].add(row["scenario"])

    # 2. Tirer les scénarios de validation, couple par couple.
    #    On trie avant de mélanger : un ensemble n'a pas d'ordre garanti, et
    #    le tirage doit être identique sur toutes les machines.
    scenarios_per_cell = val_per_cell // variants
    validation_scenarios = set()
    for cell in sorted(scenarios_by_cell):
        ordered = sorted(scenarios_by_cell[cell])
        rng.shuffle(ordered)
        for scenario in ordered[:scenarios_per_cell]:
            validation_scenarios.add(scenario)

    # 3. Envoyer chaque texte du côté de son scénario.
    train = []
    validation = []
    for row in rows:
        if row["scenario"] in validation_scenarios:
            validation.append(row)
        else:
            train.append(row)

    # Trier par identifiant pour obtenir des fichiers stables d'une exécution à l'autre.
    train.sort(key=row_id)
    validation.sort(key=row_id)
    return train, validation


# ---------------------------------------------------------------------------
# Sorties
# ---------------------------------------------------------------------------

def to_csv(rows):
    """Contenu CSV (texte) des lignes, colonnes dans l'ordre OUT_COLUMNS."""
    buffer = io.StringIO()  # « fichier » en mémoire : on écrit le disque plus tard
    writer = csv.writer(buffer, lineterminator="\n")
    writer.writerow(OUT_COLUMNS)
    for row in rows:
        values = []
        for column in OUT_COLUMNS:
            values.append(row[column])
        writer.writerow(values)
    return buffer.getvalue()


def cell_table(train, validation):
    """Tableau Markdown des effectifs par couple écriture × classe."""
    train_counts = count_by_cell(train)
    validation_counts = count_by_cell(validation)
    table = ["| Écriture | Classe | Entraînement | Validation |", "|---|---|---:|---:|"]
    for script in SCRIPTS:
        for label in LABELS:
            cell = (script, label)
            table.append(f"| {script} | {label} | {train_counts[cell]} "
                         f"| {validation_counts[cell]} |")
    table.append(f"| **Total** | | **{len(train)}** | **{len(validation)}** |")
    return table


def lengths_table(train):
    """Tableau Markdown des longueurs de texte par classe (entraînement)."""
    table = ["| Classe | Moyenne | Minimum | Maximum |", "|---|---:|---:|---:|"]
    for label in LABELS:
        sizes = []
        for row in train:
            if row["label"] == label:
                sizes.append(len(row["text"]))
        if sizes:
            table.append(f"| {label} | {mean(sizes):.2f} | {min(sizes)} | {max(sizes)} |")
    return table


def message_section(title, messages, empty_text):
    """Section Markdown listant des messages, ou empty_text s'il n'y en a aucun."""
    lines = ["", f"## {title}", ""]
    for message in messages:
        lines.append(f"- {message}")
    if not messages:
        lines.append(empty_text)
    return lines


# ---------------------------------------------------------------------------
# Programme principal
# ---------------------------------------------------------------------------

def prepare(pool_files, test_path, expected_test_hash=EXPECTED_TEST_SHA256, seed=SEED,
            per_cell=PER_CELL, variants=VARIANTS, val_per_cell=VAL_PER_CELL):
    """Tout calculer en mémoire, sans rien écrire.

    Renvoie (train, validation, rapport, erreurs).
    """
    errors = []
    warnings = []
    if val_per_cell % variants != 0:
        errors.append("VAL_PER_CELL doit être un multiple de VARIANTS.")

    # Le test doit être exactement la version figée.
    test_hash = None
    if Path(test_path).exists():
        test_hash = sha256(test_path)
    if expected_test_hash and test_hash != expected_test_hash:
        errors.append("Le jeu de test ne correspond pas à la version figée attendue.")

    # Lecture du pool (trois fichiers) et du test.
    rows = []
    for path in pool_files:
        part = read_csv(path, POOL_COLUMNS, errors)
        if part is not None:
            rows.extend(part)
    test_rows = read_csv(test_path, TEST_COLUMNS, errors)
    if test_rows is None:
        test_rows = []

    header = ["# Préparation des données d'entraînement et de validation", ""]
    if errors and not rows:
        # Rien à contrôler : rapport réduit à la liste des erreurs.
        lines = list(header)
        for error in errors:
            lines.append(f"- {error}")
        return [], [], "\n".join(lines) + "\n", errors

    # Contrôles, puis répartition.
    check_pool(rows, errors, warnings, per_cell, variants)
    pool_best = check_pool_similarity(rows, errors, POOL_SIMILARITY)
    test_best, test_pair, near_pairs, word_best = check_against_test(
        rows, test_rows, errors, warnings, TEST_SIMILARITY, NEAR_INFO, TEST_WORD_WARNING)
    train, validation = split(rows, seed, variants, val_per_cell)
    overlap = scenarios_of(train) & scenarios_of(validation)
    if overlap:
        errors.append(f"Scénarios présents des deux côtés : {sorted(overlap)}.")

    # Rapport Markdown, section par section.
    if errors:
        status = "ÉCHEC"
    else:
        status = "OK"
    if test_pair is None:
        pair_text = "."
    else:
        pair_text = f" ({test_pair[0]} / test n° {test_pair[1]})."
    pair_count = len(rows) * len(test_rows)

    lines = list(header)
    lines.append("Données synthétiques rédigées par IA, indépendantes du jeu de test.")
    lines.append("Aucun texte de test n'est affiché ici : "
                 "seulement des identifiants et des scores.")
    lines.append("")
    lines.append(f"**Contrôles : {status}** — {len(errors)} erreur(s), "
                 f"{len(warnings)} avertissement(s).")
    lines.append(f"Pool : {len(rows)} textes, {len(scenarios_of(rows))} scénarios "
                 f"de {variants} variantes.")
    lines.append(f"Graine : {seed}. Validation : {val_per_cell // variants} scénarios "
                 "par couple écriture × classe.")

    lines.extend(["", "## Répartition", ""])
    lines.extend(cell_table(train, validation))
    lines.append("")
    lines.append(f"Scénarios communs à l'entraînement et à la validation : {len(overlap)}.")

    lines.extend(["", "## Indépendance vis-à-vis du jeu de test", ""])
    lines.append(f"Empreinte du test contrôlé : `{test_hash}`.")
    lines.append(f"Comparaisons : {len(rows)} × {len(test_rows)} = {pair_count} paires,"
                 " sur la vue normalisée (prétraitement du modèle).")
    lines.append("Copies exactes ou normalisées : contrôlées, bloquantes.")
    lines.append(f"Similarité maximale (Jaccard, trigrammes) : {test_best:.3f}{pair_text}")
    lines.append(f"Seuil bloquant fixé a priori : {TEST_SIMILARITY:.2f}. "
                 f"Paires entre {NEAR_INFO:.2f} et ce seuil (information) : {near_pairs}.")
    lines.append(f"Similarité maximale (Jaccard, mots entiers) : {word_best:.3f}. "
                 f"Seuil d'avertissement, non bloquant : {TEST_WORD_WARNING:.2f}"
                 " (voir la section Avertissements).")

    lines.extend(["", "## Ressemblances internes au pool", ""])
    lines.append(f"Similarité maximale entre deux scénarios différents : {pool_best:.3f} "
                 f"(seuil bloquant {POOL_SIMILARITY:.2f}).")

    lines.extend(["", "## Longueurs moyennes en caractères (entraînement)", ""])
    lines.extend(lengths_table(train))
    lines.extend(message_section("Avertissements", warnings, "Aucun."))
    lines.extend(message_section("Erreurs", errors, "Aucune."))

    report = "\n".join(lines).rstrip() + "\n"
    return train, validation, report, errors


def run(pool_files=POOL_FILES, test_path=TEST, train_path=TRAIN, validation_path=VALIDATION,
        report_path=REPORT, **options):
    """Préparer puis écrire.

    En cas d'erreur, seul le rapport est écrit, pas les fichiers de données.

    **options transmet tels quels les réglages facultatifs de prepare()
    (seed, per_cell, ...) : les tests s'en servent avec de petits jeux factices.
    Renvoie le code de sortie : 0 si tout va bien, 1 sinon.
    """
    # Empreinte du test AVANT : on vérifiera à la fin qu'il n'a pas bougé.
    test_hash_before = None
    if Path(test_path).exists():
        test_hash_before = sha256(test_path)

    train, validation, report, errors = prepare(pool_files, test_path, **options)
    try:
        if not errors:
            write_report(Path(train_path), to_csv(train))
            write_report(Path(validation_path), to_csv(validation))
        write_report(Path(report_path), report)
    except OSError as exc:
        print(f"Écriture impossible : {exc}", file=sys.stderr)
        return 1

    # Garde-fou : le jeu de test ne doit jamais changer.
    if test_hash_before is not None and sha256(test_path) != test_hash_before:
        print("ERREUR : le jeu de test a été modifié pendant l'exécution.", file=sys.stderr)
        return 1

    # Certaines consoles Windows n'affichent pas l'arabe : remplacer plutôt que planter.
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="replace")
    print(report)
    if errors:
        return 1
    print(f"Entraînement : {Path(train_path).name} ({len(train)}) · "
          f"Validation : {Path(validation_path).name} ({len(validation)})")
    return 0


if __name__ == "__main__":
    raise SystemExit(run())
