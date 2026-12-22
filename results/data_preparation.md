# Préparation des données d'entraînement et de validation

Données synthétiques rédigées par IA, indépendantes du jeu de test.
Aucun texte de test n'est affiché ici : seulement des identifiants et des scores.

**Contrôles : OK** — 0 erreur(s), 0 avertissement(s).
Pool : 600 textes, 300 scénarios de 2 variantes.
Graine : 42. Validation : 5 scénarios par couple écriture × classe.

## Répartition

| Écriture | Classe | Entraînement | Validation |
|---|---|---:|---:|
| french | acceptable | 40 | 10 |
| french | insult | 40 | 10 |
| french | scam | 40 | 10 |
| french | spam | 40 | 10 |
| arabic | acceptable | 40 | 10 |
| arabic | insult | 40 | 10 |
| arabic | scam | 40 | 10 |
| arabic | spam | 40 | 10 |
| arabizi | acceptable | 40 | 10 |
| arabizi | insult | 40 | 10 |
| arabizi | scam | 40 | 10 |
| arabizi | spam | 40 | 10 |
| **Total** | | **480** | **120** |

Scénarios communs à l'entraînement et à la validation : 0.

## Indépendance vis-à-vis du jeu de test

Empreinte du test contrôlé : `969A315A1FBC2230A50B3983165356397E2F92E45D81EF7BFFC51649076C6263`.
Comparaisons : 600 × 240 = 144000 paires, sur la vue normalisée (prétraitement du modèle).
Copies exactes ou normalisées : contrôlées, bloquantes.
Similarité maximale (Jaccard, trigrammes) : 0.370 (FR-AC-17b / test n° 219).
Seuil bloquant fixé a priori : 0.50. Paires entre 0.35 et ce seuil (information) : 2.
Similarité maximale (Jaccard, mots entiers) : 0.364. Seuil d'avertissement, non bloquant : 0.50 (voir la section Avertissements).

## Ressemblances internes au pool

Similarité maximale entre deux scénarios différents : 0.407 (seuil bloquant 0.50).

## Longueurs moyennes en caractères (entraînement)

| Classe | Moyenne | Minimum | Maximum |
|---|---:|---:|---:|
| acceptable | 58.92 | 6 | 153 |
| insult | 38.19 | 6 | 138 |
| scam | 67.41 | 27 | 119 |
| spam | 57.55 | 16 | 105 |

## Avertissements

Aucun.

## Erreurs

Aucune.
