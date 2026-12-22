"""Mesurer la latence de POST /moderate/text (extension de la section 4).

Le script envoie de vraies requêtes HTTP à une API déjà lancée, l'une après
l'autre (exécution séquentielle), et mesure la durée de chaque requête
côté client : envoi, traitement par l'API, réception de la réponse.

Textes envoyés : les 120 textes de data/validation.csv (40 par écriture,
4 classes). Le jeu de test reste réservé à l'évaluation.

Usage (l'API doit tourner, par défaut le conteneur Docker sur le port 8001) :
    python scripts/benchmark.py
    python scripts/benchmark.py --url http://127.0.0.1:8000/moderate/text
"""

import argparse
import csv
import json
import math
import os
import platform
import statistics
import sys
import time
import urllib.request
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TEXTS = ROOT / "data" / "validation.csv"
REPORT = ROOT / "results" / "benchmark.md"

DEFAULT_URL = "http://127.0.0.1:8001/moderate/text"
WARMUP_REQUESTS = 10  # non mesurées : chargement du modèle, connexions...
ROUNDS = 3  # 3 passages sur les 120 textes = 360 requêtes mesurées
TIMEOUT_SECONDS = 10
# Objectif proposé à partir des mesures de cette étape (justification : README).
TARGET_P95_MS = 50


def load_texts():
    """Lire les textes de validation : liste de (écriture, texte)."""
    texts = []
    with TEXTS.open(encoding="utf-8", newline="") as stream:
        for row in csv.DictReader(stream):
            texts.append((row["script"], row["text"]))
    return texts


def send_request(url, text):
    """Envoyer un texte à l'API.

    Renvoie (durée en millisecondes, réponse JSON) ; la réponse vaut None
    si la requête a échoué (API absente, erreur HTTP, délai dépassé).
    """
    body = json.dumps({"text": text}).encode("utf-8")
    request = urllib.request.Request(
        url, data=body, method="POST", headers={"Content-Type": "application/json"}
    )
    start = time.perf_counter()
    try:
        with urllib.request.urlopen(request, timeout=TIMEOUT_SECONDS) as response:
            answer = json.loads(response.read().decode("utf-8"))
    except (OSError, ValueError):
        # OSError : API absente, erreur HTTP, délai dépassé, connexion coupée.
        # ValueError : réponse qui n'est pas du JSON.
        answer = None
    duration_ms = (time.perf_counter() - start) * 1000
    return duration_ms, answer


def percentile(values, percent):
    """Percentile par la méthode du rang le plus proche.

    P95 = la plus petite valeur telle qu'au moins 95 % des mesures lui sont
    inférieures ou égales. Exemple : 100 mesures triées → la 95ᵉ.
    """
    ordered = sorted(values)
    rank = math.ceil(percent / 100 * len(ordered))
    return ordered[rank - 1]


def summarize(latencies):
    """Statistiques demandées, en millisecondes."""
    return {
        "min": min(latencies),
        "mean": statistics.mean(latencies),
        "median": statistics.median(latencies),
        "p95": percentile(latencies, 95),
        "max": max(latencies),
    }


def machine_description():
    """Description automatique de la machine qui envoie les requêtes."""
    return f"{platform.platform()}, {platform.processor()}, {os.cpu_count()} processeurs logiques"


def build_report(url, machine, summary, successes, failures, latencies_by_stage, counts_by_script):
    """Rapport Markdown de la mesure."""
    measured = successes + failures
    lines = ["# Mesure de latence de POST /moderate/text", ""]
    lines.append("## Conditions de mesure")
    lines.append("")
    lines.append(f"- Date : {datetime.now().strftime('%Y-%m-%d %H:%M')}")
    lines.append(f"- URL mesurée : `{url}`")
    lines.append(f"- Machine : {machine}")
    lines.append(f"- Python du client : {platform.python_version()}")
    lines.append(f"- Textes : les 120 textes de `data/validation.csv`, envoyés {ROUNDS} fois")
    lines.append(f"- Échauffement : {WARMUP_REQUESTS} requêtes non mesurées avant la mesure")
    lines.append(f"- Requêtes mesurées : {measured}, **séquentielles** (une à la fois)")
    lines.append("- Durée mesurée côté client avec `time.perf_counter()` : "
                 "requête HTTP complète, réponse JSON lue")
    lines.append("")
    lines.append("## Résultats (millisecondes)")
    lines.append("")
    lines.append("| Minimum | Moyenne | Médiane | P95 | Maximum | Réussies | Échouées |")
    lines.append("|---:|---:|---:|---:|---:|---:|---:|")
    lines.append(f"| {summary['min']:.1f} | {summary['mean']:.1f} | {summary['median']:.1f} "
                 f"| **{summary['p95']:.1f}** | {summary['max']:.1f} | {successes} | {failures} |")
    lines.append("")
    lines.append("## Par étape de la cascade")
    lines.append("")
    lines.append("| Étape renvoyée | Requêtes | Médiane (ms) | P95 (ms) |")
    lines.append("|---|---:|---:|---:|")
    for stage in ["rules", "model", "human_review"]:
        values = latencies_by_stage.get(stage, [])
        if values:
            lines.append(f"| {stage} | {len(values)} | {statistics.median(values):.1f} "
                         f"| {percentile(values, 95):.1f} |")
        else:
            lines.append(f"| {stage} | 0 | - | - |")
    lines.append("")
    script_parts = []
    for script, count in counts_by_script.items():
        script_parts.append(f"{script} {count}")
    lines.append("Requêtes réussies par écriture : " + ", ".join(script_parts) + ".")
    lines.append("")
    lines.append("## Objectif proposé")
    lines.append("")
    if summary["p95"] <= TARGET_P95_MS:
        verdict = "atteint"
    else:
        verdict = "non atteint"
    lines.append(f"P95 ≤ {TARGET_P95_MS} ms par requête, mesuré après échauffement. "
                 f"Résultat de cette mesure : P95 = {summary['p95']:.1f} ms → **{verdict}**.")
    lines.append("")
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description="Latence de POST /moderate/text.")
    parser.add_argument("--url", default=DEFAULT_URL, help="adresse de l'endpoint")
    parser.add_argument("--machine", default=machine_description(),
                        help="description de la machine, écrite dans le rapport")
    args = parser.parse_args()

    texts = load_texts()

    # 1. Échauffement : ces requêtes ne sont pas comptées.
    for script, text in texts[:WARMUP_REQUESTS]:
        send_request(args.url, text)

    # 2. Mesure : requêtes séquentielles.
    latencies = []
    latencies_by_stage = {}
    counts_by_script = {}
    failures = 0
    for round_number in range(ROUNDS):
        for script, text in texts:
            duration_ms, answer = send_request(args.url, text)
            if answer is None or "stage" not in answer:
                failures += 1
                continue
            latencies.append(duration_ms)
            stage = answer["stage"]
            if stage not in latencies_by_stage:
                latencies_by_stage[stage] = []
            latencies_by_stage[stage].append(duration_ms)
            counts_by_script[script] = counts_by_script.get(script, 0) + 1

    if not latencies:
        print(f"Aucune réponse de {args.url} : l'API est-elle lancée ?")
        return 1

    summary = summarize(latencies)
    report = build_report(args.url, args.machine, summary, len(latencies), failures,
                          latencies_by_stage, counts_by_script)
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text(report, encoding="utf-8")
    print(report)
    print(f"Rapport écrit : {REPORT.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
