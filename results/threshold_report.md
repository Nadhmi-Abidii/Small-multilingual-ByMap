# Choix du seuil de revue humaine

Validation : 120 textes, dont 30 acceptables. Le jeu de test n'a pas été utilisé.

| Seuil | En revue | Propositions fausses en revue | Décisions automatiques | Erreurs automatiques | Acceptables bloqués |
|---:|---:|---:|---:|---:|---:|
| 0.30 | 18 (15 %) | 9 | 102 | 25 (25 %) | 10 / 30 |
| 0.35 | 57 (48 %) | 27 | 63 | 7 (11 %) | 4 / 30 |
| 0.40 | 86 (72 %) | 32 | 34 | 2 (6 %) | 1 / 30 |
| 0.45 | 97 (81 %) | 33 | 23 | 1 (4 %) | 1 / 30 |
| 0.50 | 110 (92 %) | 34 | 10 | 0 (0 %) | 0 / 30 |

Critère : au plus 50% des messages en revue, puis le moins possible de messages acceptables bloqués, puis le moins de revue.
Seuil recommandé par ce critère : **0.35**. Seuil utilisé dans app/cascade.py : **0.35**.
Les décisions des règles ne dépendent pas du seuil (1 sur la validation).
