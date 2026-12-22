# Entraînement du modèle (étape 3)

Entraînement : 480 textes. Validation : 120 textes.
Le jeu de test n'a pas été utilisé.

| Découpage TF-IDF | F1 macro | french | arabic | arabizi |
|---|---:|---:|---:|---:|
| mots (1 à 2 mots) | 0.675 | 0.773 | 0.561 | 0.671 |
| caractères (2 à 5) | 0.716 | 0.619 | 0.702 | 0.824 |

Modèle retenu : **caractères (2 à 5)** (meilleur F1 macro sur la validation).
Avec 40 textes de validation par écriture, une erreur de plus ou de moins change le score par écriture de plusieurs points : ces écarts restent indicatifs.
