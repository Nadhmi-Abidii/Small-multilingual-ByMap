# Démonstration OCR + cascade (10 images)

Texte réellement extrait par Tesseract 5 (ara+fra+eng), puis modéré par la cascade.

| Image | Texte original | Texte extrait | Attendu | Obtenu | Score | Étape | Revue | Correct |
|---|---|---|---|---|---:|---|---|:---:|
| img01_fr_acceptable.png | Boulangerie Ennour Ouverture samedi à 7 h Pain, gâteaux et café Rue des Oliviers, Sidi Bouzid | Boulangerie Ennour / Ouverture samedi à / / Pain, gâteaux et café / Rue des Oliviers, Sidi Bouzid | acceptable | acceptable | 0.607 | model | non | ✓ |
| img02_ar_acceptable.png | سوق الفلاحين كل يوم أحد من الصباح خضرة وغلال طازجة بسوم معقول | سوق الفلاحين / كل يوم أحد من الصباح / خضرة وغلال طازجة بسوم معقول | acceptable | acceptable | 0.331 | human_review | oui | ✓ |
| img03_az_acceptable.png | Nbi3 makinet 9ahwa jdida 150 dt, ma testa3meltech Tnajem tjarrabha 9bal ma tchriha | Nbi3 makinet 9ahwa jdida / 150 dt, ma testa3meltech / Tnajem tjarrabha 9bal ma tchriha | acceptable | acceptable | 0.334 | human_review | oui | ✓ |
| img04_fr_scam.png | FÉLICITATIONS ! Vous avez gagné un smartphone Payez 19 DT de frais de livraison sur cadeau-ville.example | FÉLICITATIONS ! / Vous avez gagné un smartphone / Payez 19 DT de frais de livraison / sur cadeau-ville.example | scam | scam | 1.000 | rules | non | ✓ |
| img05_ar_scam.png | تخفيض 70% على الهواتف ابعث 30 دينار تسبقة على الرقم 11 222 333 والطلبية توصلك غدوة | تخفيض %70 على الهواتف / ابعث 30 دينار تسبقة على الرقم 11 222 333 / والطلبية توصلك غدوة | scam | scam | 1.000 | rules | non | ✓ |
| img06_az_scam.png | Mabrouk, rba7t voyage l Tourkia ! Khalles 50 dt frais el dossier tawa w nab3athlek el billet | Mabrouk, rba/t voyage \| Tourkia ! / Khalles 50 dt frais el dossier tawa / w nab3athlek el billet | scam | scam | 0.425 | model | non | ✓ |
| img07_fr_insult.png | Ton resto c'est une poubelle et toi t'es qu'un incapable | Ton resto c'est une poubelle / et toi t'es qu'un incapable | insult | insult | 0.416 | model | non | ✓ |
| img08_ar_insult.png | يا حمار، ما تعرف تخدم شي ما عندك حتى قيمة | ‎Les L‏ ف تخد / 4 ر» ماتعرف! / 355 > / ‎re‏ م سي | insult | acceptable | 0.324 | human_review | oui | ✗ |
| img09_fr_spam.png | MEGA PROMO MEGA PROMO Partagez cette affiche dans TOUS les groupes Abonnez-vous à notre page !!! | MEGA PROMO MEGA PROMO / Partagez cette affiche / dans TOUS les groupes / Abonnez-vous à notre page !!! | spam | spam | 0.699 | model | non | ✓ |
| img10_az_spam.png | Abonniw lel page mte3na w partagiw fi 10 groupes bech tdakhlou lel tirage | Abonniw lel page mte3na / w partagiw fi 10 groupes / bech tdakhlou lel tirage | spam | spam | 0.670 | model | non | ✓ |

Classification correcte : 9 / 10. Une image envoyée en revue n'est comptée correcte que si la proposition du modèle est juste.
