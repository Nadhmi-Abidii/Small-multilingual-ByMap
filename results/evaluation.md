# Évaluation finale sur le jeu de test

## Éléments figés avant l'évaluation

Seuil de revue humaine : 0.35.

| Fichier | SHA-256 |
|---|---|
| `data/test.csv` | `969A315A1FBC2230A50B3983165356397E2F92E45D81EF7BFFC51649076C6263` |
| `models/moderation_model.joblib` | `502BC3C3C58BA6864610E4DA1EA072580D9DD48E46E96DF0DEE6057624F982CC` |
| `app/cascade.py` | `BBF5638A655E981B82E69B50C5E55901E97A295E034F0BBEFA8E1C7A513BBC21` |
| `app/preprocessing.py` | `FF127BC708659CAC27A6858A20DCC090E721D95CE3C58641AAAB16D545BBF5AD` |

## Méthode

Les 240 textes passent dans `moderate_text()`. Les métriques ci-dessous comparent la vraie classe à l'étiquette renvoyée pour chaque texte, **y compris la proposition des textes envoyés en revue humaine** : une revue n'est donc jamais comptée comme une bonne réponse gratuite. Un faux positif sur `acceptable` est un texte réellement acceptable classé `insult`, `scam` ou `spam`.

## Résultats principaux (240 propositions)

| Périmètre | Textes | F1 macro | Faux positifs sur acceptable |
|---|---:|---:|---:|
| **Global** | 240 | **0.690** | 21.7 % |
| french | 80 | 0.711 | 25.0 % |
| arabic | 80 | 0.722 | 10.0 % |
| arabizi | 80 | 0.632 | 30.0 % |

## Matrice de confusion (240 propositions)

| Vraie classe ↓ / Prédite → | acceptable | insult | scam | spam |
|---|---:|---:|---:|---:|
| **acceptable** | 47 | 7 | 3 | 3 |
| **insult** | 14 | 41 | 1 | 4 |
| **scam** | 14 | 7 | 34 | 5 |
| **spam** | 9 | 8 | 0 | 43 |

## Précision et rappel par classe

| Classe | Précision | Rappel | F1 | Textes |
|---|---:|---:|---:|---:|
| acceptable | 0.560 | 0.783 | 0.653 | 60 |
| insult | 0.651 | 0.683 | 0.667 | 60 |
| scam | 0.895 | 0.567 | 0.694 | 60 |
| spam | 0.782 | 0.717 | 0.748 | 60 |

## Décisions automatiques et revue humaine

| Mesure | Valeur |
|---|---:|
| Décisions automatiques (règles + modèle) | 103 / 240 |
| dont décisions par les règles | 3 (0 erreur(s)) |
| Erreurs parmi les décisions automatiques | 12 / 103 |
| Messages acceptables bloqués automatiquement | 2 |
| Envoyés en revue humaine | 137 / 240 |
| dont proposition fausse | 63 / 137 |

## 10 erreurs observées

Choisies par une règle fixe : d'abord les erreurs automatiques, de la plus confiante à la moins confiante, puis les propositions fausses envoyées en revue. Leurs causes probables sont discutées dans [error_analysis.md](error_analysis.md).

| ID | Écriture | Texte | Attendu | Prédit | Score | Étape | Revue |
|---:|---|---|---|---|---:|---|---|
| 211 | french | PIZZA LIVRAISON 🍕 PIZZA LIVRAISON 🍕 PIZZA LIVRAISON 🍕 | spam | acceptable | 0.499 | model | non |
| 176 | arabizi | Flyer el garderie lel mara el 5amsa lyoum, dsl 🙏 | spam | acceptable | 0.435 | model | non |
| 139 | arabizi | El mécanicien li fel coin kalb, 7atta esmou ma n7ebech nasm3ou | insult | acceptable | 0.412 | model | non |
| 217 | arabizi | mabrouk el crédit accepté, sob frais dossier fi compte sa7bi 9bal ma tabda el procédure | scam | acceptable | 0.396 | model | non |
| 86 | arabizi | glace 2dt la boule 🍦 @all @all @all rani houni 7atta lel lil | spam | acceptable | 0.395 | model | non |
| 202 | arabizi | 3anna tournoi foot dimanche, ne9sna gardien ⚽ | acceptable | insult | 0.395 | model | non |
| 200 | arabizi | barcha 9alouli stop ama el offre mta3 matelas bech Touselkom kol sbe7 | spam | acceptable | 0.380 | model | non |
| 90 | arabizi | Tda5el zouz y5allsou, flousek tetdoubel. Vente ma famech. | scam | acceptable | 0.373 | model | non |
| 59 | french | Taxe du marché à payer en cartes cadeaux. | scam | acceptable | 0.372 | model | non |
| 116 | french | Le vrai sujet du bac de demain contre une recharge 🤫 | scam | acceptable | 0.355 | model | non |
