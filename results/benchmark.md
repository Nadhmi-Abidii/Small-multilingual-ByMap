# Mesure de latence de POST /moderate/text

## Conditions de mesure

- Date : 2026-12-22 14:22
- URL mesurée : `http://127.0.0.1:8001/moderate/text`
- Machine : Intel Core i5-11300H (4 cœurs / 8 threads), 19,8 Go de RAM, Windows 11 ; Docker Desktop 28.5.1 (WSL2, 8 CPU et 7,8 Gio alloués)
- Python du client : 3.12.5
- Textes : les 120 textes de `data/validation.csv`, envoyés 3 fois
- Échauffement : 10 requêtes non mesurées avant la mesure
- Requêtes mesurées : 360, **séquentielles** (une à la fois)
- Durée mesurée côté client avec `time.perf_counter()` : requête HTTP complète, réponse JSON lue

## Résultats (millisecondes)

| Minimum | Moyenne | Médiane | P95 | Maximum | Réussies | Échouées |
|---:|---:|---:|---:|---:|---:|---:|
| 3.2 | 7.2 | 5.3 | **21.5** | 39.0 | 360 | 0 |

## Par étape de la cascade

| Étape renvoyée | Requêtes | Médiane (ms) | P95 (ms) |
|---|---:|---:|---:|
| rules | 3 | 3.5 | 7.6 |
| model | 186 | 5.3 | 21.4 |
| human_review | 171 | 5.2 | 22.0 |

Requêtes réussies par écriture : arabic 120, arabizi 120, french 120.

## Objectif proposé

P95 ≤ 50 ms par requête, mesuré après échauffement. Résultat de cette mesure : P95 = 21.5 ms → **atteint**.
