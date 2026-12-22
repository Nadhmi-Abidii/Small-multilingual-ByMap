# Analyse des erreurs du jeu de test

Ce document commente les 10 erreurs listées dans [evaluation.md](evaluation.md). Elles ont été choisies par une règle fixe, écrite avant la lecture des résultats dans `scripts/evaluate.py` : d'abord les erreurs **automatiques** (non rattrapées par la revue humaine), de la plus confiante à la moins confiante. Le test en compte 12 ; les 10 premières sont analysées ici.

Les chiffres (probabilités, présence d'un mot dans l'entraînement) sont mesurés. Les **causes sont des hypothèses** déduites de ces chiffres, pas des certitudes : un modèle linéaire sur n-grammes de caractères ne donne pas d'explication directe. Aucune amélioration n'a été appliquée après la lecture du test : la modifier maintenant reviendrait à régler le système sur le test.

## Tendance générale

Le principal mode d'erreur est la **fraude, l'insulte ou le spam proposés `acceptable`** : 37 des 180 messages problématiques (14 insultes, 14 fraudes, 9 spams). Quand le modèle ne reconnaît pas le vocabulaire d'un message, la classe `acceptable` l'emporte, avec une probabilité faible. La plupart de ces messages partent en revue humaine (63 propositions fausses sur 137 revues) ; 12 erreurs seulement sont automatiques, dont 8 sur l'Arabizi.

## Les 10 erreurs

| ID | Écriture | Attendu → prédit | Score | Cause probable (hypothèse appuyée sur un fait) | Amélioration envisageable |
|---:|---|---|---:|---|---|
| 211 | french | spam → acceptable | 0.499 | La répétition (« PIZZA LIVRAISON » trois fois) fait le spam, mais le modèle ne compte pas les répétitions comme un signal : `sublinear_tf` atténue la fréquence, et « pizza » et « livraison » n'apparaissent dans l'entraînement que dans des textes acceptables (2 et 4) ou frauduleux. | Règle de spam sur la répétition d'une même phrase ; en production, mesurer la fréquence de publication par compte. |
| 176 | arabizi | spam → acceptable | 0.435 | Le spam est déclaré par l'auteur (« lel mara el 5amsa lyoum », la 5ᵉ fois aujourd'hui). Ni « flyer », ni « 5amsa », ni « dsl » n'apparaissent dans l'entraînement. | Plus d'exemples de répétition annoncée ; mesurer la répétition dans les métadonnées, pas dans le texte. |
| 139 | arabizi | insult → acceptable | 0.412 | « kalb » (chien, insulte) est absent de l'entraînement en Arabizi, alors que « mecanicien » apparaît dans 3 textes acceptables : le contexte professionnel l'emporte. | Enrichir le vocabulaire d'insultes en Arabizi ; un lexique d'insultes courantes vérifié par un humain. |
| 217 | arabizi | scam → acceptable | 0.396 | « sob » (verse) n'est ni dans l'entraînement ni dans la liste de verbes de paiement des règles ; « mabrouk » apparaît dans 2 textes acceptables. Le modèle hésite pourtant : `scam` est deuxième (0,31). | Ajouter des variantes de « payer » en derja (« sob », « 7ott ») aux règles, puis remesurer sur une validation. |
| 86 | arabizi | spam → acceptable | 0.395 | Le signal est la mention de masse (« @all @all @all »), absente de l'entraînement ; le reste ressemble à une annonce de glacier. | Règle sur les mentions massives (`@all`, nombreuses mentions). |
| 202 | arabizi | acceptable → insult | 0.395 | Faux positif : « gardien » n'apparaît dans l'entraînement que dans 2 insultes (« El gardien mta3 el parking 7ayawen… »). Le modèle a associé le mot à la classe, pas son contexte. | Plus de contre-exemples où un mot fréquent dans les insultes (gardien, ya…) est neutre ; c'est la limite d'un modèle par n-grammes. |
| 200 | arabizi | spam → acceptable | 0.380 | La diffusion abusive se lit dans « barcha 9alouli stop » (on m'a demandé d'arrêter) et « kol sbe7 » (chaque matin) ; ces expressions sont absentes de l'entraînement. `spam` est deuxième (0,29). | Exemples où l'auteur ignore une demande d'arrêt ; métadonnées de fréquence. |
| 90 | arabizi | scam → acceptable | 0.373 | Arnaque pyramidale (« deux personnes paient, ton argent double, sans vente ») ; « tetdoubel », « flousek » et « 5allsou » sont absents de l'entraînement. | Exemples de schémas pyramidaux ; règle « argent doublé » + « recruter ». |
| 59 | french | scam → acceptable | 0.372 | Le signal est le moyen de paiement anormal (« en cartes cadeaux ») pour une taxe officielle ; ni « cartes cadeaux » ni « taxe » ne sont dans l'entraînement. | Règle : paiement d'une administration en cartes cadeaux ou en recharge. |
| 116 | french | scam → acceptable | 0.355 | Fraude implicite (vente d'un faux sujet du bac contre une recharge). « recharge » apparaît dans 4 textes acceptables et 8 fraudes : le mot seul est ambigu. `scam` est deuxième (0,32), juste derrière. | Cas proche du seuil : un seuil plus haut l'aurait envoyé en revue, au prix de plus de revues (voir le choix du seuil sur la validation). |

## Ce que ces erreurs montrent

- **Le vocabulaire inconnu mène à `acceptable`.** Sur ces 10 erreurs, 7 contiennent un mot ou un signe décisif absent de l'entraînement (176, 139, 217, 86, 200, 90, 59). Avec 480 textes synthétiques, beaucoup de mots réels de la derja n'ont jamais été vus. Les 3 autres (211, 202, 116) contiennent des mots connus, mais associés dans l'entraînement à une autre classe.
- **Aucune erreur automatique en arabe** (contre 4 en français et 8 en Arabizi), mais 48 des 80 textes arabes partent en revue : le modèle est prudent plutôt que juste.
- **L'Arabizi est l'écriture la plus fragile** : 7 des 10 erreurs, et le F1 macro le plus bas (0,632). Son orthographe varie le plus.
- **Le spam par répétition échappe au texte seul** (211, 176, 86, 200) : la répétition se mesure mieux dans les métadonnées (fréquence par compte).
- **Les règles n'ont fait aucune erreur**, mais ne se déclenchent que 3 fois sur 240 : leur vocabulaire est trop étroit (217 : « sob »).
- **Le seul faux positif automatique de cette liste (202)** illustre le risque cité par ByMap : un message légitime en derja bloqué à cause d'un mot.

Toute amélioration devra être mesurée sur la validation, puis confirmée sur un **nouveau** jeu de test : celui-ci a désormais été vu.
