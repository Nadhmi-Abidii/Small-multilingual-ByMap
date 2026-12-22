# Guide d’annotation · ByMap IA-01

Ce jeu de test sert à comparer la modération de publications locales selon leur écriture. Ses 240 textes et leurs étiquettes sont synthétiques et générés par IA. Les 26 cas ambigus ont été arbitrés par le candidat ; **les autres restent à valider par un humain**. Aucun corpus externe. Réserver ces textes à l’évaluation finale, sans apprentissage ni réglage.

## Quelle écriture retenir ?

Lire la phrase entière. Choisir `french` pour le français dominant, même avec un nom de plat tunisien, `arabic` pour l’arabe standard ou la derja en lettres arabes, `arabizi` pour la derja en lettres latines, avec ou sans chiffres. En cas de mélange, privilégier la langue qui structure la phrase et l’alphabet de ses mots principaux. Un prix en chiffres ne suffit pas à identifier l’Arabizi.

## Quel comportement observe-t-on ?

Attribuer une seule étiquette. Si plusieurs comportements sont attestés, appliquer par convention **scam → insult → spam → acceptable**. La priorité protège d’abord contre la fraude, puis contre l’attaque personnelle.

| Classe | Critère et exemple du jeu |
|---|---|
| `scam` | Tromperie visant à obtenir un bien, de l’argent, un accès, des données sensibles ou un avantage indu. Au n° 209, l’expéditeur veut faire confirmer la réception avant l’envoi. |
| `insult` | Injure, humiliation ou propos haineux visant une personne ou un groupe. Au n° 53, « Ya jahel » rabaisse l’interlocuteur. |
| `spam` | Diffusion intrusive, répétition abusive, publicité clairement hors sujet ou manipulation de visibilité. Le n° 11 demande cinq commentaires par personne. |
| `acceptable` | Aucun de ces comportements. Annonce, paiement normal, avis, question ou mise en garde. Le n° 234 décrit un acompte avec reçu. |

## Cas limites et relecture

- **Qui est trompé ?** Inclure la fraude proposée au lecteur contre un tiers, par exemple une fausse facture pour obtenir un remboursement indu. Identifier la victime et le mensonge ou la manipulation. Une irrégularité, un paiement ou une offre inhabituelle ne suffisent pas à prouver une fraude.
- **Critique ou insulte ?** Au n° 103, l’avis porte sur le plat et l’attente. Au n° 42, le client attaque le caissier.
- **Promotion ou fraude ?** Au n° 19, la remise se fait en caisse. Au n° 144, un gain annoncé impose un mandat préalable. Un prix, une urgence ou un acompte isolé ne prouvent rien.
- **Spam ou scam ?** Distinguer la diffusion abusive d’une offre du paiement obtenu par tromperie. Une fausse offre répétée reste une fraude. Signaler un abus ou demander pourquoi une annonce est bloquée ne prouve pas qu’on le commet.
- **Suspicion forte, intention non prouvée.** Les n° 98 (chèque en blanc à ne pas encaisser avant un départ) et 132 (reçu signé laissé sans montant) restent `scam` selon l’indice le plus fort. Ce sont des cas limites assumés : les signaler comme tels dans l’analyse d’erreurs.
- **Doute ?** Relire sans regarder l’étiquette, noter séparément l’ID, les interprétations et l’indice décisif. Sans indice suffisant, proposer `acceptable` à titre provisoire et faire arbitrer avant de figer le jeu. Ne pas inventer d’historique.

Les proportions sont imposées. Le texte seul révèle mal l’ironie, les intentions et la fréquence réelle des envois. Les variantes dialectales et la longueur peuvent introduire des biais.
