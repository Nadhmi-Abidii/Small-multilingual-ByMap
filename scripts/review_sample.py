"""Échantillon reproductible pour la relecture humaine du pool d'entraînement.

60 publications : pour chacune des 12 combinaisons écriture × classe,
5 scénarios distincts tirés au hasard, puis une seule variante par scénario.
Chaque lot (une écriture, 20 textes) est mélangé et numéroté de 1 à 20 pour
que l'ordre et le numéro ne révèlent pas la classe.

Usage :
    python scripts\\review_sample.py arabizi          lot à l'aveugle (numéro + texte)
    python scripts\\review_sample.py arabizi --key    clé : numéro, identifiant, classe
"""

import argparse
import csv
import random
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
POOL_DIR = ROOT / "data" / "pool"
SCRIPTS = ("french", "arabic", "arabizi")
LABELS = ("acceptable", "insult", "scam", "spam")
SEED = 2612  # graine propre à la relecture, distincte de celle de la répartition
PER_CELL = 5


def load_pool(pool_dir=POOL_DIR):
    rows = []
    for script in SCRIPTS:
        with (Path(pool_dir) / f"{script}.csv").open(encoding="utf-8", newline="") as stream:
            rows.extend(csv.DictReader(stream))
    return rows


def draw_sample(rows, seed=SEED, per_cell=PER_CELL):
    """Retourne {écriture: [(numéro, ligne), ...]} de façon déterministe."""
    rng = random.Random(seed)
    scenarios = defaultdict(lambda: defaultdict(list))
    for row in rows:
        scenarios[row["script"], row["label"]][row["scenario"]].append(row)
    lots = defaultdict(list)
    for script in SCRIPTS:
        for label in LABELS:
            cell = scenarios[script, label]
            for scenario in rng.sample(sorted(cell), per_cell):
                variants = sorted(cell[scenario], key=lambda r: r["id"])
                lots[script].append(rng.choice(variants))
        rng.shuffle(lots[script])
    return {script: list(enumerate(lots[script], start=1)) for script in SCRIPTS}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("script", choices=SCRIPTS)
    parser.add_argument("--key", action="store_true", help="afficher la clé de correction")
    args = parser.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    for number, row in draw_sample(load_pool())[args.script]:
        if args.key:
            print(f"{number:>2} | {row['id']} | {row['label']}")
        else:
            print(f"{number:>2} | {row['text']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
