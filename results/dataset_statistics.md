# Contrôle du jeu de test ByMap IA-01

Données synthétiques générées par IA. Validation humaine en attente.
Test final uniquement. Exclure de tout entraînement et réglage.

**Contrôles techniques : OK** — 0 erreur(s).
Avertissements sur les textes : 0. Paires à relire : 0.
Enregistrements lus avec quatre champs : 240 / 240.

## Répartition des couples valides

| Écriture | acceptable | insult | scam | spam | Total |
|---|---:|---:|---:|---:|---:|
| french | 20 | 20 | 20 | 20 | 80 |
| arabic | 20 | 20 | 20 | 20 | 80 |
| arabizi | 20 | 20 | 20 | 20 | 80 |
| Total | 60 | 60 | 60 | 60 | 240 |

## Longueurs en caractères Unicode (espaces compris)

| Classe | Minimum | Moyenne | Médiane | Maximum | Écart-type (population) |
|---|---:|---:|---:|---:|---:|
| acceptable | 11 | 59.45 | 60.5 | 113 | 24.59 |
| insult | 20 | 49.23 | 42.5 | 113 | 22.57 |
| scam | 27 | 68.27 | 66.5 | 108 | 21.22 |
| spam | 20 | 64.53 | 64.5 | 115 | 17.06 |
| Ensemble | 11 | 60.37 | 59.0 | 115 | 22.70 |

## Avertissements sur les textes

Aucune ponctuation isolée ni incohérence manifeste d’alphabet détectée.
Les textes mixtes et le choix entre français et Arabizi demandent une relecture.

## Anomalies

Schéma, champs vides, encodage, identifiants, valeurs autorisées, effectifs et doublons.
Comparaison exacte puis NFC, casse, ponctuation et espaces.

Aucune anomalie technique détectée.

## Paires à relire

Jaccard sur trigrammes de caractères normalisés ≥ 0.55 : 0 paire(s).
Les doublons sont déjà traités séparément. Les paraphrases et traductions peuvent échapper au contrôle.
Relire aussi les étiquettes, les écritures mixtes et les différences de longueur entre classes.
