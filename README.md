# ByMap Multilingual Moderation Service · IA-01

Test de sélection PFE 2027 — Nadhmi Abidi, TEK-UP.

L’objectif final est de modérer des publications locales en limitant les fraudes manquées et les rejets injustifiés, en particulier en derja. **Étape 1** — un jeu de test annoté et des outils de contrôle. **Étape 2** — des données d’entraînement et de validation indépendantes, et le prétraitement multilingue. **Étape 3** — un modèle TF-IDF + régression logistique entraîné sur ces données. **Étape 4** — la cascade de décision : règles, modèle, revue humaine. **Étape 5** — l’API `POST /moderate/text`. **Étape 6** — la brique visuelle OCR, démontrée sur 10 images. **Étape 7** — l’évaluation finale sur le jeu de test. **Étape 8** — le Dockerfile et la mesure de latence (extension choisie, section 4).

## Contenu

```text
bymap-moderation/
├── app/
│   ├── __init__.py
│   ├── preprocessing.py             Normalisation multilingue commune à toutes les étapes
│   ├── cascade.py                   Cascade : règles → modèle → revue humaine
│   ├── main.py                      API FastAPI : POST /moderate/text
│   └── ocr.py                       OCR (Tesseract) puis cascade
├── data/
│   ├── test.csv                     Jeu de test indépendant (240), figé
│   ├── pool/french.csv              Sources d’entraînement, 200 textes par écriture
│   ├── pool/arabic.csv
│   ├── pool/arabizi.csv
│   ├── images/                      10 images synthétiques de la démonstration OCR
│   ├── train.csv                    Entraînement (480), généré par prepare_data.py
│   └── validation.csv               Validation (120), généré par prepare_data.py
├── docs/annotation_guide.md         Critères d’annotation (test et entraînement)
├── results/
│   ├── dataset_statistics.md        Rapport du validateur du test
│   ├── data_preparation.md          Rapport de préparation des données
│   ├── training_report.md           Scores de validation du modèle
│   ├── threshold_report.md          Comparaison des seuils de revue
│   ├── ocr_demo.md                  Résultats de la démonstration OCR
│   ├── evaluation.md                Évaluation finale (généré)
│   ├── error_analysis.md            Analyse des 10 erreurs (rédigée)
│   └── benchmark.md                 Mesure de latence de l’API (généré)
├── scripts/
│   ├── validate_dataset.py          Contrôles du jeu de test
│   ├── prepare_data.py              Contrôles du pool, anti-fuite et répartition
│   ├── review_sample.py             Échantillon aveugle pour la relecture humaine du pool
│   ├── train_model.py               Entraînement TF-IDF + régression logistique
│   ├── choose_threshold.py          Choix du seuil de revue sur la validation
│   ├── make_images.py               Création des 10 images
│   ├── demo_ocr.py                  Démonstration OCR + cascade sur les 10 images
│   ├── evaluate.py                  Évaluation finale sur le jeu de test
│   └── benchmark.py                 Mesure de latence de POST /moderate/text
├── tests/
│   ├── test_validate_dataset.py     22 tests
│   ├── test_preprocessing.py        13 tests
│   ├── test_prepare_data.py         14 tests
│   ├── test_review_sample.py        2 tests
│   ├── test_train_model.py          5 tests
│   ├── test_cascade.py              13 tests
│   ├── test_api.py                  11 tests
│   ├── test_ocr.py                  7 tests
│   ├── test_evaluate.py             8 tests
│   └── test_benchmark.py            4 tests
├── Dockerfile                       Image complète : Python, Tesseract, modèle, API
├── .dockerignore                    Fichiers exclus de l’image
├── .gitignore
├── requirements.txt
└── README.md
```

## Installation sous Windows PowerShell

Utiliser Python 3.12 (vérifié avec 3.12.5). Git est utile pour le suivi de versions. VS Code est facultatif. Dans PowerShell, se placer à la racine du projet. Créer l’environnement seulement s’il est absent.

```powershell
python --version
if (-not (Test-Path .\.venv\Scripts\python.exe)) { python -m venv .venv }
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

Les étapes 1 et 2 n’utilisent que la bibliothèque standard. Le modèle utilise scikit-learn, joblib, numpy et scipy ; l’API utilise FastAPI, Pydantic et Uvicorn ; les tests de l’API utilisent httpx2. Toutes les versions sont figées dans `requirements.txt`. Aucune clé n’est requise. Pour lancer le projet avec Docker seulement, sans Python ni Tesseract sur la machine, voir l’étape 8.

## Reproduire les contrôles

Depuis la racine, ces commandes fonctionnent aussi sans activation si PowerShell bloque les scripts.

```powershell
.\.venv\Scripts\python.exe -X utf8 scripts\validate_dataset.py
.\.venv\Scripts\python.exe -X utf8 scripts\prepare_data.py
.\.venv\Scripts\python.exe -X utf8 scripts\train_model.py
.\.venv\Scripts\python.exe -X utf8 scripts\choose_threshold.py
.\.venv\Scripts\python.exe -X utf8 -m unittest discover -s tests -v
```

La première commande ouvre le CSV de test en lecture seule et régénère [le rapport](results/dataset_statistics.md). La deuxième contrôle le pool d’entraînement, puis régénère `data/train.csv`, `data/validation.csv` et [son rapport](results/data_preparation.md) à l’identique. La troisième entraîne le modèle (quelques secondes) et écrit [ses scores de validation](results/training_report.md). La quatrième compare les seuils de revue humaine sur la validation ([rapport](results/threshold_report.md)). Lire `$LASTEXITCODE` juste après chaque exécution. La dernière lance 99 tests (ceux de l’OCR demandent Tesseract, voir l’étape 6).

- **Code 1** en cas d’erreur de structure, de champ manquant, de texte invisible, de doublon, de répartition incorrecte ou d’échec de lecture ou d’écriture. Une lecture interrompue ne produit pas de statistiques partielles. Si l’écriture échoue, vérifier le message dans le terminal avant de consulter un éventuel rapport antérieur.
- **Code 0** si les contrôles bloquants passent. Les indications de ponctuation seule, d’alphabet incohérent et de ressemblance restent à relire. Le programme ne change ni les textes ni les annotations.

Le contrôle d’alphabet signale une publication composée uniquement de lettres latines pour `arabic` ou uniquement de lettres arabes pour `french` et `arabizi`. Il ignore les chiffres et les symboles dans cette décision. Les textes mixtes et la distinction entre français et derja en lettres latines demandent une lecture humaine.

## Données et résultats

Le fichier UTF-8 contient les colonnes `id` (identifiant unique sans valeur prédictive), `text` (publication originale), `label` (comportement retenu) et `script` (écriture dominante). Les lignes ont été mélangées avant numérotation. Voir le [guide d’annotation](docs/annotation_guide.md).

| Écriture | acceptable | insult | scam | spam | Total |
|---|---:|---:|---:|---:|---:|
| french | 20 | 20 | 20 | 20 | 80 |
| arabic | 20 | 20 | 20 | 20 | 80 |
| arabizi | 20 | 20 | 20 | 20 | 80 |
| **Total** | **60** | **60** | **60** | **60** | **240** |

### État de la relecture humaine

| Étape | Textes | Statut |
|---|---:|---|
| Reformulations de couverture proposées par IA (longueurs, contre-exemples) | 32 | Appliquées, non relues individuellement |
| Cas ambigus arbitrés par le candidat | 26 | **Relus et décidés** : 15 conservés, 11 reformulés |
| Autres textes | 182 | **Relecture humaine non effectuée** |

Le jeu n’est donc **pas entièrement validé par un humain**. Sur les 26 cas arbitrés, aucune classe ni écriture n’a changé. Le candidat a adopté une règle d’annotation : une proposition de fraude visant un tiers (acheteur, assureur, contrôle d’accès) relève de `scam` lorsque la tromperie est identifiable. Le détail des décisions figure dans le document de relecture du candidat, hors du dépôt.

Le jeu compte 240 textes, 20 par couple écriture × classe. Les 22 tests passent. Le validateur ne relève aucune erreur, aucun avertissement sur les textes et aucune paire au seuil de 0,55. La plus forte similarité d’un texte reformulé avec un autre texte est de 0,154. Empreinte SHA-256 de `data/test.csv` : `969A315A1FBC2230A50B3983165356397E2F92E45D81EF7BFFC51649076C6263`.

Les longueurs ci-dessous comptent les points de code Unicode, espaces compris. La colonne « initiale » décrit le jeu avant toute reformulation.

| Classe | Moyenne initiale | Moyenne actuelle | Minimum actuel | Médiane actuelle | Maximum actuel |
|---|---:|---:|---:|---:|---:|
| acceptable | 57,52 | 59,45 | 11 | 60,5 | 113 |
| insult | 46,85 | 49,23 | 20 | 42,5 | 113 |
| scam | 71,42 | 68,27 | 27 | 66,5 | 108 |
| spam | 61,20 | 64,53 | 20 | 64,5 | 115 |
| Ensemble | 59,25 | 60,37 | 11 | 59 | 115 |

Le contrôle de similarité compare les ensembles de trigrammes de caractères après normalisation légère. Le rapport intersection/union (Jaccard) sert uniquement à signaler des ressemblances de surface. Le seuil de 0,55 est un choix heuristique de relecture. Il ne s’agit pas d’un score de modération. La comparaison exhaustive de 28 680 paires convient à ce volume.

## Étape 2 — Données d’entraînement et de validation

### Pool synthétique indépendant

Les fichiers `data/pool/*.csv` contiennent **600 publications fictives** (colonnes `id, scenario, text, label, script`), rédigées spécialement pour l’entraînement selon le même guide d’annotation que le test : 3 écritures × 4 classes × 25 scénarios × 2 variantes. Un **scénario** est une situation précise (qui, quoi, quelle demande) ; ses deux variantes l’expriment avec d’autres mots ou une autre longueur. Chaque scénario appartient à une seule écriture : aucune situation n’est traduite d’une écriture à l’autre.

Le pool contient volontairement des **contre-exemples** : paiements, virements, recharges et frais légitimes, promotions de commerces, mises en garde contre des arnaques, signalements de spam, interpellations amicales (« ya jme3a », « يا جماعة »), numéros de téléphone dans des annonces normales. Les numéros (préfixe 1, non utilisé pour les numéros d’abonnés tunisiens à 8 chiffres) et les liens (domaine réservé `.example`) sont fictifs.

### Répartition sans fuite entre entraînement et validation

`scripts/prepare_data.py` répartit le pool avec la graine **42** : dans chaque couple écriture × classe, 5 scénarios sur 25 partent en validation. Cela donne **480 textes d’entraînement et 120 de validation**, 40 et 10 par couple. Les deux variantes d’un scénario restent toujours du même côté (répartition stratifiée et groupée), sinon la validation mesurerait la mémoire d’un scénario au lieu de la généralisation.

### Contrôles anti-fuite vis-à-vis du test

- Le test n’est ouvert qu’en lecture, pour rejeter les recopies. Le script vérifie son empreinte figée avant et après l’exécution.
- Chaque texte du pool est comparé aux 240 textes du test **sur la vue normalisée** utilisée par le futur modèle : copie exacte ou normalisée et similarité de Jaccard ≥ 0,50 sur trigrammes de caractères sont bloquantes. Le seuil a été fixé avant la première exécution ; un échec impose de réécrire le texte d’entraînement, jamais de déplacer le seuil.
- Un second contrôle compare les **mots entiers** (Jaccard ≥ 0,50). Il est **non bloquant** : il produit un avertissement à examiner, car une expression courante n’est pas une fuite en soi. Il a été ajouté après une vérification indépendante qui a trouvé un texte court d’entraînement (3 mots) presque contenu dans un texte de test de 5 mots, que les trigrammes laissaient passer (0,391). Ce texte (scénario AR-IN-22) a été réécrit avec l’accord du candidat.
- Deux scénarios différents du pool ne peuvent pas dépasser 0,50 entre eux.
- Le rapport n’affiche que des identifiants et des scores, jamais les textes du test.
- Le test ne servira jamais à choisir des règles, des hyperparamètres ou des seuils : ces choix se feront sur `validation.csv`.

Résultat réel : 0 erreur, 0 avertissement, 0 scénario commun. Similarité maximale avec le test : 0,370 sur les trigrammes, 0,364 sur les mots entiers. Similarité maximale entre deux scénarios : 0,407. Deux paires se situent entre 0,35 et 0,50 (0,357 et 0,370), chaque fois entre deux textes de même classe : elles restent sous le seuil fixé a priori et sont signalées comme proximité de surface. Le texte FR-SP-10b ne contient plus le mot « spam », qui aurait offert au modèle un raccourci lexical vers la classe du même nom.

| Fichier | Lignes de données | SHA-256 |
|---|---:|---|
| `data/train.csv` | 480 | `239E6ECFD32DBCD01FCA17500C54238FF5DD3125492109E838B1255AECF07810` |
| `data/validation.csv` | 120 | `C19EBF2CE9C01621960CBDAB6E8D38583DE00491766905A1F849D39229C12DA0` |

### Prétraitement multilingue

`app/preprocessing.py` fournit `normalize_text`, une vue du texte pour les calculs ; le texte original reste intact.

| Étape | Exemple |
|---|---|
| NFKC, suppression des caractères invisibles | `ﻻ` → `لا`, `a\u200bb` → `ab` |
| Chiffres arabes orientaux → occidentaux | `٩٨١٢٣٤٥٦` → `98123456` |
| Jetons pour adresses, liens et numéros à 8 chiffres | `+216 98 123 456`, `98 12 34 56` → `<phone>`, `goo.gl/xyz` → `<url>` |
| Minuscules, accents et diacritiques arabes retirés | `Reçu` → `recu`, `أَنا` → `انا` |
| Variantes de lettres arabes | `ى` → `ي`, `ة` → `ه`, tatweel supprimé |
| Allongements limités à deux | `barchaaaa !!!!` → `barchaa !!` |

Les **chiffres sont conservés** : en Arabizi, 3, 5, 7 et 9 sont des lettres (`5alles`, `3la`, `7ajtek`, `9bal`). Les montants (`120 dt`, `3 000 dt`, `15 000 000 dt`), les dates (`22.12.2026`) et les années ne sont pas pris pour des numéros. Les émojis sont conservés.

Limites connues de `normalize_text` : un grand nombre **sans devise après lui** (`Prix : 12 345 678`) ou une suite de quatre nombres à deux chiffres (`10 20 30 40`) est pris pour un numéro ; un domaine inconnu sans chemin (`bymap.io` est reconnu, `promo.store` ne l’est pas) et une adresse déguisée (`contact at shop dot tn`) ne sont pas masqués ; les variantes orthographiques de l’Arabizi (`khalles` / `5alles`) ne sont pas unifiées, les n-grammes de caractères du modèle les rapprocheront en partie ; les hamzas fusionnent (`مسؤول` → `مسوول`).

## Étape 3 — Modèle TF-IDF + régression logistique

`scripts/train_model.py` apprend sur `data/train.csv` (480 textes) et choisit sa configuration sur `data/validation.csv` (120 textes). **Le jeu de test n’est jamais lu.** Seule la colonne `text` entre dans le modèle : l’identifiant révèle la classe et l’écriture ne sera pas connue de l’API.

Le modèle est un `Pipeline` scikit-learn : `TfidfVectorizer` (avec `normalize_text` comme prétraitement) puis `LogisticRegression`. Deux découpages du texte sont comparés sur la validation :

| Découpage TF-IDF | F1 macro | french | arabic | arabizi |
|---|---:|---:|---:|---:|
| mots (1 à 2 mots) | 0,675 | 0,773 | 0,561 | 0,671 |
| **caractères (2 à 5), retenu** | **0,716** | 0,619 | 0,702 | 0,824 |

Les n-grammes de caractères résistent mieux aux variations d’orthographe de la derja et de l’Arabizi (`5alles` / `khalles`, `barcha` / `barsha`) et aux préfixes collés de l’arabe (`والفلوس`). Les mots restent meilleurs en français. Le modèle retenu est enregistré dans `models/moderation_model.joblib`, régénéré par la commande ci-dessus. La régression logistique (solveur lbfgs) est déterministe : deux exécutions donnent le même rapport.

Sur la validation, `acceptable` est la classe la plus difficile (rappel 0,567) : des messages légitimes sont pris pour des insultes ou des fraudes. Les probabilités du modèle sont peu tranchées (probabilité maximale moyenne 0,37 pour 4 classes). Les règles et le seuil de revue humaine, choisis sur la validation, devront en tenir compte. Ces scores portent sur 120 textes synthétiques : ils servent à choisir, pas à annoncer une performance.

## Étape 4 — Cascade de décision

`app/cascade.py` expose `moderate_text(text)`, qui renvoie les cinq informations demandées : `label`, `score`, `stage`, `reason`, `needs_review`.

1. **Règles** (`stage = "rules"`). Trois combinaisons d’indices, chacune exigeant deux indices : un numéro, un prix ou un lien seul ne suffit jamais.
   - numéro de téléphone + demande d’envoyer de l’argent (`ab3ath`, `ابعث`, `payez`…) ;
   - promesse de gain (`rba7t`, `ربحت`, `gagné`…) + paiement ou frais ;
   - lien + promesse de gain ou demande de données sensibles (mot de passe, carte bancaire). Le lien est lu dans le texte brut, avant son remplacement par `<url>`, pour être cité dans la raison.

   Une mise en garde (« arnaque », « رد بالك », « ne payez pas »…) désactive les règles : prévenir contre une fraude n’est pas en commettre une. Le score d’une règle vaut 1,0 : ce n’est pas une probabilité, il signifie « condition remplie ». Les règles sont volontairement prudentes : elles se déclenchent sur 5 textes d’entraînement et 1 de validation, toujours de vraies fraudes. Le modèle traite tout le reste.
2. **Modèle** (`stage = "model"`). Le pipeline de l’étape 3 donne une probabilité par classe ; la plus forte devient l’étiquette et le score.
3. **Revue humaine** (`stage = "human_review"`, `needs_review = true`). Si ce score est sous le seuil, l’étiquette renvoyée n’est qu’une proposition à confirmer.

**Choix du seuil, sur la validation uniquement** (`scripts/choose_threshold.py`) :

| Seuil | En revue | Propositions fausses en revue | Erreurs automatiques | Acceptables bloqués |
|---:|---:|---:|---:|---:|
| 0,30 | 15 % | 9 | 25 sur 102 | 10 / 30 |
| **0,35** | **48 %** | 27 | **7 sur 63** | **4 / 30** |
| 0,40 | 72 % | 32 | 2 sur 34 | 1 / 30 |
| 0,45 | 81 % | 33 | 1 sur 23 | 1 / 30 |
| 0,50 | 92 % | 34 | 0 sur 10 | 0 / 30 |

Critère retenu, formulé après une première lecture de ce tableau et inscrit dans le script : au plus la moitié des messages en revue (hypothèse de capacité des modérateurs), puis le moins possible de messages acceptables bloqués. Le seuil retenu est **0,35**. Un message envoyé en revue n’est jamais compté comme bien classé. Près d’un message sur deux part en revue : c’est la conséquence d’un modèle entraîné sur 480 textes synthétiques, aux probabilités peu tranchées. Plus de données réelles amélioreraient ce point, pas un autre seuil.

## Étape 5 — API

`app/main.py` expose un seul point d’entrée, `POST /moderate/text`. Il valide la requête avec Pydantic, appelle `moderate_text()` de la cascade et renvoie sa réponse telle quelle : l’API ne contient aucune logique de modération.

```powershell
.\.venv\Scripts\python.exe -X utf8 scripts\train_model.py      # une fois, si models/ est vide
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Documentation interactive (Swagger) : <http://127.0.0.1:8000/docs>. Choisir `POST /moderate/text`, « Try it out », saisir le JSON, « Execute ».

Requête depuis un second terminal PowerShell (les conversions UTF-8 sont nécessaires sous Windows PowerShell 5.1 pour l’arabe et les accents) :

```powershell
$body = '{"text": "Mabrouk rba7t ja2iza, ab3ath 10 dt recharge."}'
$response = Invoke-WebRequest -UseBasicParsing -Method Post -Uri http://127.0.0.1:8000/moderate/text `
    -ContentType 'application/json; charset=utf-8' -Body ([System.Text.Encoding]::UTF8.GetBytes($body))
[System.Text.Encoding]::UTF8.GetString($response.RawContentStream.ToArray())
```

Réponses réelles du serveur :

| Requête `text` | Code | `label` | `score` | `stage` | `needs_review` |
|---|---:|---|---:|---|---|
| Le marché municipal ouvre à 8 h demain. | 200 | acceptable | 0.507 | model | false |
| يا بهيم، ما تفهم شي. | 200 | insult | 0.558 | model | false |
| Abonnez-vous à ma page et partagez dans tous les groupes ! | 200 | spam | 0.751 | model | false |
| Votre compte bancaire est bloqué, envoyez votre code. | 200 | scam | 0.649 | model | false |
| Mabrouk rba7t ja2iza, ab3ath 10 dt recharge. | 200 | scam | 1.0 | rules | false |
| N7eb nechri ordinateur | 200 | insult (proposition) | 0.32 | human_review | true |

Erreurs : texte vide ou seulement des espaces, champ `text` absent, type incorrect (`123`, `null`) ou corps non JSON → **422** ; modèle introuvable → **503** (« Modèle indisponible »).

Ces exemples montrent aussi des limites : « N7eb nechri ordinateur » (« je veux acheter un ordinateur ») part en revue avec une proposition fausse, et des vœux de fête (« Saha l’3id lel jmi3… », « عيد مبروك على الجميع… ») sont classés `insult` à 0,36, juste au-dessus du seuil. Ces faux positifs sur des messages légitimes en derja seront étudiés dans l’évaluation.

## Étape 6 — Brique visuelle : OCR (option A)

`app/ocr.py` lit le texte d’une image avec Tesseract, puis l’envoie à la même cascade que les messages écrits. Le modèle ne reçoit que le texte réellement extrait.

- `extract_text(image_path)` : ouvre l’image (Pillow), la passe en niveaux de gris et l’agrandit ×2 (Tesseract lit mieux des caractères assez grands), puis lit le texte en `ara+fra+eng`.
- `moderate_image(image_path)` : appelle `extract_text`, puis `moderate_text` ; renvoie les cinq champs de la cascade et `extracted_text`.
- Erreurs : image absente → `FileNotFoundError` ; fichier qui n’est pas une image → `ValueError` ; aucun texte lisible → `ValueError` ; Tesseract ou une langue absents → `RuntimeError`.

**Installation (Windows).** Tesseract OCR 5 (installateur Windows de l’UB Mannheim, <https://github.com/UB-Mannheim/tesseract/wiki>, licence Apache 2.0) dans `C:\Program Files\Tesseract-OCR`. Les langues officielles sont téléchargées dans `tessdata/` du projet, sans droits administrateur :

```powershell
New-Item -ItemType Directory -Force tessdata | Out-Null
foreach ($lang in 'ara', 'fra', 'eng') {
    Invoke-WebRequest -UseBasicParsing -OutFile "tessdata\$lang.traineddata" `
        -Uri "https://github.com/tesseract-ocr/tessdata_fast/raw/main/$lang.traineddata"
}
& 'C:\Program Files\Tesseract-OCR\tesseract.exe' --tessdata-dir .\tessdata --list-langs   # ara, eng, fra
```

**Démonstration.**

```powershell
.\.venv\Scripts\python.exe -X utf8 scripts\make_images.py   # recrée les 10 images (Windows : police Arial)
.\.venv\Scripts\python.exe -X utf8 scripts\demo_ocr.py      # OCR + cascade → results/ocr_demo.md
```

Les 10 images (`data/images/`) imitent des affiches, des annonces et des captures de publications : 4 en français, 3 en arabe, 3 en Arabizi ; 3 acceptables, 3 fraudes, 2 insultes, 2 spams. Leurs textes sont originaux (similarité maximale avec les jeux de données : 0,345) et fictifs.

| Image | Extraction | Attendu | Obtenu | Score | Étape |
|---|---|---|---|---:|---|
| img01_fr_acceptable | « 7 h » perdu | acceptable | acceptable | 0.607 | model |
| img02_ar_acceptable | exacte | acceptable | acceptable | 0.331 | human_review |
| img03_az_acceptable | exacte | acceptable | acceptable | 0.334 | human_review |
| img04_fr_scam | exacte | scam | scam | 1.000 | rules |
| img05_ar_scam | exacte (`70%` lu `%70`) | scam | scam | 1.000 | rules |
| img06_az_scam | `rba7t` lu `rba/t`, `l` lu `\|` | scam | scam | 0.425 | model |
| img07_fr_insult | exacte | insult | insult | 0.416 | model |
| img08_ar_insult | **fragments illisibles** | insult | acceptable (proposition) | 0.324 | human_review |
| img09_fr_spam | exacte | spam | spam | 0.699 | model |
| img10_az_spam | exacte | spam | spam | 0.670 | model |

**9 classifications sur 10 correctes**, dont 2 envoyées en revue avec une proposition juste. Le seul échec (img08) est une **erreur d’OCR** : le texte lu est illisible, donc le modèle ne peut pas reconnaître l’insulte ; la faible confiance l’envoie heureusement en revue. Sur img06, l’OCR lit `rba/t` au lieu de `rba7t` : la règle « gain + paiement » ne voit plus le gain, mais le modèle classe quand même correctement le message.

**Ce que la démonstration a appris.**
- L’OCR arabe dépend fortement de la police : avec Tahoma, Segoe UI ou Times, Tesseract sautait des lignes arabes entières ; les images utilisent donc Arial. Les images réelles des utilisateurs n’auront pas cette garantie.
- Le chiffre 7 de l’Arabizi peut être lu comme `/` : une lettre de l’Arabizi perdue par l’OCR change le texte vu par les règles.
- La démonstration a révélé un défaut des règles : « ne payez » était trouvé à l’intérieur de « smartpho**ne payez** » et désactivait la règle. Les mots de mise en garde doivent désormais commencer un mot ; les mesures sur l’entraînement et la validation sont inchangées.

Sous Windows, Pillow n’a pas le moteur raqm de mise en forme de l’arabe : `scripts/make_images.py` utilise `arabic-reshaper` (lettres liées) et `python-bidi` (sens droite-gauche) pour dessiner le texte.

| Ressource | Rôle | Licence |
|---|---|---|
| Tesseract OCR 5.4 | moteur d’OCR | Apache 2.0 |
| `tessdata_fast` (ara, fra, eng) | modèles de langue officiels | Apache 2.0 |
| pytesseract 0.3.13 | appel de Tesseract depuis Python | Apache 2.0 |
| Pillow 13.0 | ouverture et dessin d’images | MIT-CMU |
| arabic-reshaper 3.1 | formes liées des lettres arabes | MIT |
| python-bidi 0.6 | ordre d’affichage droite-gauche | LGPL |
| Police Arial (Windows) | rendu des 10 images | police système, utilisée seulement pour produire les images |

## Étape 7 — Évaluation finale sur le jeu de test

Avant l’évaluation, le modèle, les règles, le prétraitement, le seuil (0,35) et les 240 textes ont été figés ; leurs empreintes SHA-256 sont notées dans [results/evaluation.md](results/evaluation.md). Rien n’a été modifié après la lecture des résultats.

```powershell
.\.venv\Scripts\python.exe -X utf8 scripts\train_model.py   # seulement si models/ est vide
.\.venv\Scripts\python.exe -X utf8 scripts\evaluate.py      # → results/evaluation.md
```

**Méthode.** Les 240 textes passent dans `moderate_text()`. Les métriques portent sur l’étiquette renvoyée pour **chaque** texte, y compris la proposition des textes envoyés en revue : une revue n’est jamais comptée comme une bonne réponse. Un faux positif sur `acceptable` est un texte acceptable classé `insult`, `scam` ou `spam`.

| Périmètre | F1 macro | Faux positifs sur acceptable |
|---|---:|---:|
| **Global (240)** | **0,690** | 21,7 % (13 / 60) |
| french (80) | 0,711 | 25,0 % (5 / 20) |
| arabic (80) | 0,722 | 10,0 % (2 / 20) |
| arabizi (80) | 0,632 | 30,0 % (6 / 20) |

Matrice de confusion (lignes : vraie classe ; colonnes : classe proposée) :

| | acceptable | insult | scam | spam |
|---|---:|---:|---:|---:|
| **acceptable** | 47 | 7 | 3 | 3 |
| **insult** | 14 | 41 | 1 | 4 |
| **scam** | 14 | 7 | 34 | 5 |
| **spam** | 9 | 8 | 0 | 43 |

**Décisions automatiques et revue.** 103 textes sur 240 sont décidés automatiquement (3 par les règles, sans erreur), avec 12 erreurs, dont **2 messages acceptables bloqués** ; 137 partent en revue humaine, dont 63 avec une proposition fausse. Sur les 13 faux positifs `acceptable`, 11 sont donc envoyés en revue et 2 seulement sont bloqués sans humain.

**Lecture.** Le principal défaut est l’inverse de celui que l’on craignait : 37 messages problématiques sur 180 sont proposés `acceptable` (fraudes et insultes manquées), le plus souvent avec une faible confiance. L’Arabizi est l’écriture la plus fragile (F1 0,632, 8 des 12 erreurs automatiques). Comparé à la validation (F1 0,716 pour le modèle seul, 48 % de revue), le test donne un F1 de 0,690 et 57 % de revue : l’écart reste modéré, mais le taux de revue est élevé. Les 10 erreurs analysées et leurs causes probables sont dans [results/error_analysis.md](results/error_analysis.md).

## Étape 8 — Docker et mesure de latence

### Lancer le projet avec Docker uniquement

**Prérequis :** Docker seulement (vérifié avec Docker Desktop 28.5.1 sous Windows 11, moteur WSL2). L’image installe Python 3.12, les dépendances figées de `requirements.txt`, Tesseract 5 avec les langues arabe, française et anglaise, puis **reconstruit le modèle** avec `scripts/train_model.py`, sur les mêmes données et avec les mêmes paramètres. Le [.dockerignore](.dockerignore) exclut `.venv/`, `.git/`, les caches, les fichiers temporaires, les fichiers `.env`, le modèle local `models/` et `tessdata/`.

```powershell
docker build -t bymap-moderation .                                     # environ 3 min la 1re fois, quelques secondes ensuite
docker run -d --name bymap-api -p 127.0.0.1:8001:8000 bymap-moderation  # API sur le port 8001 de la machine
docker ps --filter name=bymap-api                                      # « Up ... 127.0.0.1:8001->8000/tcp »
docker logs bymap-api                                                  # « Application startup complete. »
```

`-p 127.0.0.1:8001:8000` relie le port 8001 de la machine au port 8000 du conteneur ; le port 8000 de la machine reste libre pour l’API lancée hors Docker. Swagger : <http://127.0.0.1:8001/docs>. Requête de test :

```powershell
$body = [System.Text.Encoding]::UTF8.GetBytes('{"text": "N7eb nechri ordinateur"}')
$r = Invoke-WebRequest -UseBasicParsing -Method Post -Uri http://127.0.0.1:8001/moderate/text -ContentType 'application/json; charset=utf-8' -Body $body
[System.Text.Encoding]::UTF8.GetString($r.RawContentStream.ToArray())
# {"label":"insult","score":0.32,"stage":"human_review","reason":"Confiance faible (0.32 < 0.35) : ...","needs_review":true}
```

Tests, évaluation et démonstration OCR dans le conteneur (les rapports sont écrits dans le conteneur, pas sur la machine) :

```powershell
docker exec bymap-api python -m unittest discover -s tests   # Ran 99 tests ... OK
docker exec bymap-api python scripts/evaluate.py             # mêmes scores qu'à l'étape 7
docker exec bymap-api python scripts/demo_ocr.py             # Classification correcte : 9 / 10
```

Arrêter et nettoyer :

```powershell
docker stop bymap-api          # arrêter le conteneur
docker start bymap-api         # le relancer plus tard
docker rm bymap-api            # supprimer le conteneur (après l'arrêt)
docker rmi bymap-moderation    # supprimer l'image (facultatif)
```

### Reproductibilité vérifiée dans Docker (22/12/2026)

| Vérification | Résultat |
|---|---|
| Empreintes de `data/test.csv`, `data/train.csv`, `data/validation.csv`, `app/cascade.py`, `app/preprocessing.py` dans l’image | identiques à celles du projet |
| Rapport d’entraînement (scores de validation 0,675 et 0,716) | identique au bit près |
| Fichier `models/moderation_model.joblib` | empreinte différente de celle de Windows (`9C91…` contre `502B…`), mais identique d’une construction Docker à l’autre |
| Décisions sur les 240 textes du test (étiquette, score, étape, revue) | **240 / 240 identiques** au modèle local |
| Probabilités brutes (960 valeurs) | écart maximal 4,8 × 10⁻¹⁵ : arrondis de calcul entre Windows et Linux |
| `results/evaluation.md` régénéré | identique, sauf la ligne de l’empreinte du modèle : F1 macro 0,690 / 0,711 / 0,722 / 0,632, même matrice de confusion, mêmes 10 erreurs |
| Tests dans le conteneur | 99 / 99, aucun ignoré |
| Démonstration OCR dans le conteneur | 9 / 10, mêmes 10 décisions ; texte lu légèrement différent sur 4 images (Tesseract 5.3.0 et langues Debian dans l’image, 5.4.0 sous Windows) |

Le modèle local n’a pas été remplacé : `.dockerignore` l’exclut et la construction n’écrit rien sur la machine. Une différence binaire du `.joblib` n’est pas un échec : le fichier sérialise des nombres à virgule flottante calculés par des bibliothèques mathématiques différentes ; ce qui compte, ce sont les décisions et les scores, identiques.

### Mesure de latence

```powershell
# L'API Docker doit tourner sur le port 8001.
.\.venv\Scripts\python.exe -X utf8 scripts\benchmark.py      # → results/benchmark.md
# Options : --url http://127.0.0.1:8000/moderate/text (API hors Docker) ; --machine "description"
```

**Conditions.** Client Python 3.12.5 sur la machine hôte, API dans le conteneur ; Intel Core i5-11300H (4 cœurs, 8 threads), 19,8 Go de RAM, Windows 11, Docker Desktop 28.5.1 (WSL2, 8 CPU et 7,8 Gio alloués). 10 requêtes d’échauffement non mesurées, puis 360 requêtes **séquentielles** : les 120 textes de `data/validation.csv` (40 par écriture) envoyés 3 fois. Chaque durée est mesurée avec `time.perf_counter()`, de l’envoi à la lecture complète de la réponse JSON.

| Minimum | Moyenne | Médiane | P95 | Maximum | Réussies | Échouées |
|---:|---:|---:|---:|---:|---:|---:|
| 3,2 ms | 7,2 ms | 5,3 ms | **21,5 ms** | 39,0 ms | 360 | 0 |

Rapport complet, avec le détail par étape : [results/benchmark.md](results/benchmark.md). Sur 4 mesures complètes de 360 requêtes le même jour, la médiane est restée entre 5,1 et 5,4 ms, le P95 entre 20,1 et 23,5 ms, le maximum entre 31,6 et 43,7 ms, sans aucun échec. Les étapes `model` et `human_review` coûtent autant (même calcul du modèle) ; les règles sont un peu plus rapides (3 requêtes seulement). Le **premier appel** après le démarrage du conteneur a pris 1 131 ms (mesuré une fois) : il charge le modèle. L’échauffement l’exclut de la mesure.

**Objectif proposé : P95 ≤ 50 ms par requête**, mesuré côté client, en séquentiel, après échauffement, sur une machine comparable.

- Il part des mesures : le P95 observé (20 à 24 ms) laisse une marge d’environ ×2 pour un serveur moins puissant, des textes plus longs ou d’autres processus.
- La médiane d’environ 5 ms montre que le calcul (TF-IDF + régression logistique) est léger ; la queue de distribution vient surtout du système (Windows, WSL2, réseau de Docker).
- Un objectif de 10 ms serait irréaliste (le P95 le dépasse déjà) ; 200 ms serait trop large pour détecter une régression.

**Limites des mesures.** Une seule machine, avec le client et le serveur sur le même ordinateur (pas de vrai réseau). Requêtes séquentielles : le comportement sous charge (plusieurs utilisateurs simultanés) n’est pas mesuré. Textes courts de validation, sans OCR : l’OCR, bien plus lent, n’a pas d’endpoint et n’est pas chronométré. Le premier appel (environ 1,1 s) n’est pas inclus. Avec 360 mesures, le P95 dépend des 18 requêtes les plus lentes, d’où sa variation d’une mesure à l’autre. Sur un serveur Linux sans Docker Desktop, les valeurs seraient différentes.

## Limites et suite

**Validation humaine partielle.** Seuls les 26 cas ambigus ont été arbitrés par le candidat. Les 214 autres textes, dont les 32 reformulations, restent à relire, notamment pour les écritures mixtes, le naturel de la derja et les éventuelles données personnelles. Le contrôle d’encodage détecte certaines corruptions courantes.

**Données synthétiques.** Tous les textes ont été rédigés par des assistants IA à partir de scénarios tunisiens fictifs. Ils ne reflètent ni la fréquence réelle des abus sur ByMap, ni toute la variété orthographique de la derja et de l’Arabizi, ni le style des vrais fraudeurs. Une performance mesurée sur ce jeu reste une indication, pas une garantie en production.

**Cas difficiles conservés volontairement.** Les n° 98 (chèque en blanc à ne pas encaisser avant le départ de l’émetteur) et 132 (reçu signé sans montant, complété après le départ du client) sont très suspects, mais l’intention frauduleuse n’est pas prouvée par le texte seul. Ils restent `scam` selon l’indice le plus fort et servent de cas limites. Une erreur sur ces deux textes doit être analysée comme une ambiguïté, pas seulement comme une faute du système.

**Fréquence déclarée.** Plusieurs spams reposent sur une répétition que l’auteur annonce lui-même (« el mara el 5amsa lyoum », « كل خمس دقايق »). En production, la répétition se mesure dans les métadonnées (nombre de publications par compte et par heure), rarement dans le texte. Ce test ne porte que sur le texte.

**Biais résiduels.** La longueur moyenne des fraudes dépasse celle des insultes d’environ 19 caractères (19,03). Les reformulations des cas ambigus ont légèrement creusé cet écart, qui était de 17,60, parce qu’expliciter une tromperie demande des mots. Parmi les 20 fraudes en français, 9 dépassent 80 caractères, contre 4 des 20 publications acceptables en français. Un système pourrait exploiter ces différences. Certains mots restent inégalement répartis. Par exemple, le mot isolé « ya » apparaît dans 10 insultes, 4 textes acceptables et 1 spam, sans distinction de casse. Ces observations décrivent le jeu et ne mesurent aucune performance prédictive.

Les proportions imposées ne mesurent pas la fréquence réelle des abus. Avec 20 textes acceptables par écriture, une seule erreur déplace le taux de faux positifs de 5 points. En cas de désaccord, corriger d’abord l’étiquette selon le sens, puis rechercher si nécessaire un autre exemple pour compléter une cellule.

Après relecture, figer cette version. Ne jamais utiliser ce CSV, ses paraphrases ou ses traductions pour entraîner, choisir des règles, ajuster des seuils ou sélectionner un modèle. Les jeux d’entraînement et de validation sont préparés séparément et contrôlés contre le test (voir l’étape 2).

**Limites des données d’entraînement.** Le pool est synthétique et rédigé par un seul assistant IA : un modèle pourra apprendre son style. Changer de rédacteur entre le test (Codex) et l’entraînement (Claude) réduit ce risque sans l’éliminer. Le contrôle de Jaccard ne détecte que les ressemblances de surface : une paraphrase ou une traduction d’un texte du test lui échapperait. Claude a lu environ 70 textes du test pendant la relecture (les 26 cas ambigus, les 32 reformulations de Codex et les exemples de la documentation) et a évité leurs scénarios ; il n’a pas lu les autres. Les insultes d’entraînement sont en moyenne plus courtes (37,9 caractères) que les fraudes (67,4). Un échantillon aveugle de 60 textes a été préparé pour une relecture (5 scénarios distincts par couple écriture × classe, graine 2612, `scripts/review_sample.py`). Un premier lot de 20 textes en Arabizi a été classé par le candidat avec l’assistance de ChatGPT : accord sur 19 textes sur 20 avec les annotations ; le désaccord (AZ-SP-05a, invitation à un serveur Discord sans indice explicite de diffusion abusive) est signalé comme cas ambigu. Le pool n’est **pas validé par un humain** dans son ensemble.

Le rapport de 3 à 5 pages reste à réaliser. Le jeu de test a désormais été lu en entier (par Claude, pour l’analyse des erreurs) : toute amélioration future devra être confirmée sur un nouveau jeu de test.

## Usage de l’IA

Un assistant OpenAI (Codex) a produit les 240 publications fictives, proposé les annotations initiales, écrit le validateur, les tests et la documentation, puis exécuté les contrôles techniques. Il a aussi analysé les biais et reformulé 32 textes hors des 26 cas réservés à l’arbitrage du candidat.

Claude (Anthropic, via Claude Code) a ensuite analysé les 26 cas ambigus et proposé pour chacun une décision argumentée. Il a recommandé 6 reformulations (n° 20, 32 et 44 rédigées par Claude, 55 et 168 reprises de variantes de Codex, 149 corrigée à partir d’une variante de Codex), appliqué les décisions dans le CSV et mis à jour cette documentation. Le candidat a pris les 26 décisions lui-même. Il a accepté la règle sur la fraude visant un tiers, conservé 15 textes, retenu ces 6 reformulations et apporté 5 reformulations supplémentaires (n° 21, 84, 116, 159, 231), proposées avec l’assistance de ChatGPT (OpenAI) puis acceptées par lui.

Pour l’étape 2, Claude a rédigé les 600 publications du pool d’entraînement, le module de prétraitement, le script de préparation, le script d’échantillonnage pour la relecture et leurs tests, puis exécuté les contrôles. Lors d’une vérification complémentaire, Claude a signalé un texte d’entraînement trop proche d’un texte de test sur les mots entiers, ainsi qu’un raccourci lexical (FR-SP-10b) ; le candidat a approuvé les deux réécritures et décidé que le contrôle sur les mots resterait un avertissement non bloquant. Le candidat a validé les choix techniques (600 textes, répartition 480/120, graine 42, T-HSAB écarté, contrôles anti-fuite).

Pour l’étape 3, le candidat a imposé le modèle TF-IDF + régression logistique ; Claude a écrit le script d’entraînement et ses tests, et mesuré les deux découpages sur la validation. Pour l’étape 4, le candidat a fixé les types de règles et la méthode de choix du seuil ; Claude a écrit la cascade, le script de comparaison des seuils et leurs tests. Pour l’étape 5, Claude a écrit l’API FastAPI et ses tests, et l’a lancée localement. Pour l’étape 6, Claude a écrit le module OCR, le script de création des 10 images (textes rédigés par Claude), la démonstration et leurs tests. Pour l’étape 7, Claude a écrit le script d’évaluation et ses tests, et rédigé l’analyse des 10 erreurs ; ses causes sont des hypothèses appuyées sur des mesures. Pour l’étape 8, le candidat a choisi l’extension (latence et Dockerfile) et autorisé la reconstruction du modèle dans Docker ; Claude a écrit le Dockerfile, le `.dockerignore`, le script de mesure et ses tests, construit l’image, exécuté les vérifications et les mesures, et proposé l’objectif de latence à partir des valeurs obtenues.

Ces interventions de l’IA ne constituent pas une validation humaine des 214 textes de test non arbitrés ni des 600 textes d’entraînement. Aucun corpus externe n’a été utilisé. Les exemples présentent des situations fictives, sans coordonnées personnelles ni lien actif.

Référence de cadrage — sujet ByMap IA-01, test de sélection PFE 2027, sections 3, 7 et 8. Le document original n’est pas redistribué.
