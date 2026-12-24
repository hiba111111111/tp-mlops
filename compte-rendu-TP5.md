# Compte rendu – TP 5 : Explorer les plateformes AutoML et low-code

TP terminé le 2026-12-24. Les étapes FLAML, Orange et KNIME ont été rejouées et mesurées. Livrables :

| Livrable du sujet | Fichier |
|---|---|
| `src/automl.py`, les trois exécutions MLflow, `reports/flaml.log` | `src/automl.py`, expérience `tp5-automl` de `mlflow.db`, `reports/flaml.log`, `src/inspecter_flaml.py` |
| Orange : workflow, modèle, résultats | `workflows/fraude-tp5.ows`, `models/fraude-gb.pkcls`, `reports/tp5/orange-etapes-4-6.txt` (script `src/orange_tp5.py`) |
| KNIME : workflow exporté, Scorers | `workflows/tp5-fraude.knwf`, dossier `workflows/knime/tp5-fraude` |
| Sortie AutoML KNIME (Workflow Writer) | `models/knime-automl` |
| Tableau comparatif | `reports/comparatif.md` |
| Traces | `reports/tp5/flaml-etapes-2-3.txt`, `mlflow-tp5-automl.txt`, `captures/mlflow-tp5-automl.png` |

## Résultats obtenus

### FLAML (étapes 1 à 3)

| Exécution (run MLflow) | Modèle retenu | F1 test | Durée | Attendu (sujet) |
|---|---|---|---|---|
| Référence `src/reference.py` (LR) | régression logistique | **0.7407** | < 1 s | 0.7407 ✅ |
| `flaml-10s` (`8a347833`) | lgbm | **0.8514** | 10,1 s | lgbm 0.855x |
| `flaml-60s` (`63390cf9`) | xgboost | **0.8359** | 60,7 s | lgbm 0.8636 |
| `flaml-120s` (`d2b587e1`) | lgbm | **0.8636** | 120,5 s | lgbm 0.864x |

Les trois runs sont journalisés dans l'expérience `tp5-automl` (`reports/tp5/captures/mlflow-tp5-automl.png`). Douze
fois plus de calcul (10 → 120 s) rapporte 0,012 de F1. Le budget intermédiaire fait même moins bien : la recherche
s'arrête au temps imparti, et à 60 s elle était tombée sur un xgboost un peu meilleur en validation, mais moins bon
sur le test. Le sujet prévient que les valeurs varient d'une machine à l'autre.

Étape 3 (`src/inspecter_flaml.py`, budget 60 s, `log_file_name='reports/flaml.log'`) :

- modèles essayés : `['lgbm', 'rf', 'xgboost', 'extra_tree', 'xgb_limitdepth', 'sgd', 'lrl1']` ;
- modèle retenu : xgboost ; temps du meilleur essai : 0,12 s ;
- `reports/flaml.log` compte 7 lignes : 6 essais (4 lgbm, puis 2 xgboost ; la perte de validation passe de 1,0 à
  0,1765), plus une ligne `curr_best_record_id: 5`.

Correction nécessaire : avec pandas 3.0.6, l'index des noms de colonnes est de type `str`, et FLAML 2.7 plante
(`TypeError: Cannot interpret '<StringDtype(na_value=nan)>' as a data type`). Une ligne a été ajoutée dans
`src/automl.py` : `X.columns = X.columns.astype(object)`. C'est pour cette raison qu'aucun run `tp5-automl`
n'existait auparavant.

### Orange (étapes 4 à 6)

Le workflow `workflows/fraude-tp5.ows` est une copie de `TP5_tp1pour_orange.ows`. Seul le chemin du widget Save
Model a été ajouté (`models/fraude-gb.pkcls`) ; il était vide. Le workflow a été rejoué avec la bibliothèque Orange
3.40, en instanciant les widgets eux-mêmes, sans affichage (`src/orange_tp5.py`) :

- File : `fraude` est la cible catégorielle, `nuit` est catégorielle ;
- Data Sampler : 75 %, réplicable (graine 42 du widget), stratifié ;
- les cinq learners, avec les réglages par défaut de leur widget ;
- Test and Score : *Test on test data*, classe cible 1.

Data Sampler donne 3 750 | 1 250 lignes, dont 142 fraudes en test.

| Modèle | AUC | CA | F1 | Prec | Recall | | F1 après étape 6 |
|---|---|---|---|---|---|---|---|
| Logistic Regression | 0.979 | 0.952 | **0.781** | 0.811 | 0.754 | | 0.781 |
| kNN | 0.825 | 0.904 | **0.478** | 0.625 | 0.387 | → Normalize Features | **0.780** |
| Tree | 0.845 | 0.950 | **0.756** | 0.857 | 0.676 | | 0.756 |
| Random Forest (10 arbres) | 0.977 | 0.958 | **0.813** | 0.831 | 0.796 | → 100 arbres | **0.833** |
| Gradient Boosting | 0.989 | 0.965 | **0.837** | 0.883 | 0.796 | | 0.837 |

Ces valeurs sont **identiques, à la troisième décimale, à celles du sujet**. La matrice de confusion du Gradient
Boosting l'est aussi : réel 0 → 1093 / 15, réel 1 → 29 / 113, soit 113 fraudes détectées sur 142. Le modèle
`models/fraude-gb.pkcls` (138 Ko) est rechargé et redonne exactement les mêmes prédictions.

Les **captures d'écran** de l'interface d'Orange n'ont pas été prises : Orange était ouvert sur le poste, et ces
captures demandent de manipuler la fenêtre. Les tableaux ci-dessus en donnent le contenu exact
(`reports/tp5/orange-etapes-4-6.txt`).

### KNIME (étapes 7 à 10)

Le workflow `tp5-fraude` suit le schéma du sujet :

- CSV Reader → Number to String (colonne `fraude` seule) → Table Partitioner (75 %, stratifié sur `fraude`,
  graine 42) ;
- trois couples Learner / Predictor : LR, RF (100 modèles, graine 42) et GBT (100 modèles) ;
- trois Scorers.

Le partitionnement est conforme : 1 250 lignes de test, dont 142 fraudes.

**Correction des Scorers.** Les Scorers #12 (LR) et #13 (GBT) avaient `First column = Prediction (fraude)` au lieu de
`fraude`. Leurs matrices étaient donc transposées, et la précision et le rappel permutés (le F1, symétrique, était
juste). Dans la copie `workflows/knime/tp5-fraude` et dans `workflows/tp5-fraude.knwf`, les colonnes sont
corrigées et ces deux nœuds sont repassés à l'état « configuré ». Ils se recalculent à la prochaine exécution
(Shift+F7). Le tableau ci-dessous est remis à l'endroit, à partir des comptages des Scorers :

| Modèle KNIME | Réel 0 → prédit 0 / 1 | Réel 1 → prédit 0 / 1 | Précision | Rappel | F1 classe 1 | Exactitude |
|---|---|---|---|---|---|---|
| Logistic Regression | 1054 / 54 | 83 / 59 | 0.522 | 0.415 | **0.4627** | 0.890 |
| Random Forest | 1107 / 1 | 137 / 5 | 0.833 | 0.035 | **0.0676** | 0.890 |
| Gradient Boosted Trees | 1093 / 15 | 91 / 51 | 0.773 | 0.359 | **0.4904** | 0.915 |

Ces F1 restent très inférieurs à la fourchette attendue (0,75 à 0,85). Le jeu de données n'est pas en cause :
scikit-learn, sur le même fichier (même md5) et un partage stratifié de 25 %, donne LR 0.7016, RF 0.7923 et
GB 0.8203. Les causes probables, lues dans les réglages, n'ont pas pu être vérifiées en réexécutant KNIME (voir
plus bas) :

- **LR** : solveur SAG, 100 époques, pas fixe de 0,1, sur un `montant` non normalisé. L'optimisation ne converge
  probablement pas.
- **RF et GBT** : échantillonnage des colonnes `SquareRoot` avec *Use different attributes at each node* décoché.
  Chaque arbre ne voit alors que 2 des 4 variables pour toute sa construction.

**Étape 10.** Le composant AutoML a été exécuté le 29/10 à 16 h 32. Son workflow de déploiement est rangé dans
`models/knime-automl` : Normalizer Apply (PMML), Missing Value (Apply), **Gradient Boosted Trees Predictor** et
Denormalizer, entre un Workflow Input et un Workflow Output. `tp5-fraude` a été enregistré avant l'AutoML : le
composant n'y figure pas, et son score n'est pas conservé.

**Export.** `workflows/tp5-fraude.knwf` (18 Mo) est l'archive du workflow, avec le dossier racine `tp5-fraude/`
attendu par KNIME (File → Import KNIME Workflow).

**Limite sur ce poste.** Le mode batch de KNIME (`-application org.knime.product.KNIME_BATCH_APPLICATION`) répond
`KNIME Batch Executor is not installed`. Le workflow ne peut donc pas être réexécuté hors de l'interface : les
Scorers corrigés, la vue du composant AutoML et les captures doivent être faits dans KNIME.

---

## 1. kNN : 0,904 d'exactitude mais 0,478 de F1. Pourquoi, et pourquoi la normalisation le fait passer à 0,780 ?

**L'exactitude (CA)** compte toutes les bonnes réponses, classe 0 comprise. Le jeu est déséquilibré : 11,4 % de
fraudes (568 sur 5 000, 142 sur les 1 250 lignes de test). Un modèle qui répond toujours « 0 » obtient déjà
1108 / 1250 = **0,886** d'exactitude, sans détecter une seule fraude. Un 0,904 n'est donc qu'à peine mieux que
ce modèle trivial.

**Le F1 de la classe 1** ne regarde que les fraudes : c'est la moyenne harmonique de la précision (part des alertes
qui sont de vraies fraudes) et du rappel (part des fraudes trouvées). Un F1 de 0,478 signifie que le kNN rate une
grande partie des fraudes ou lève beaucoup de fausses alertes.

**Effet de la normalisation.** Le kNN classe un point d'après ses voisins les plus proches en distance
euclidienne. Les variables n'ont pas la même échelle :

- `montant` va jusqu'à plusieurs milliers ;
- `anciennete` s'exprime en dizaines de mois ;
- `freq_24h` et `nuit` valent quelques unités, voire 0 ou 1.

Sans normalisation, la distance est presque entièrement dictée par `montant`, et `nuit` ou `freq_24h` ne comptent
pas. Le widget Preprocess (*Normalize Features*) ramène chaque variable à moyenne 0 et écart-type 1 : toutes
pèsent alors dans la distance, et le F1 monte à 0,780.

Dans notre `.ows`, Preprocess est placé devant le seul kNN. C'est correct : les arbres (Tree, RF, Gradient
Boosting) découpent variable par variable et ne dépendent pas de l'échelle. La LR y est un peu sensible, car son
optimisation converge plus vite sur des variables à la même échelle. C'est probablement ce qui arrive à la LR de
KNIME : sans normalisation, avec le solveur SAG, elle plafonne à F1 0,46 (hypothèse non testée).

Mesuré ici avec les widgets d'Orange : kNN **0,478 → 0,780** avec Normalize Features, comme dans le sujet. Les autres
modèles ne bougent pas.

## 2. Sans « Replicable training », le F1 de la forêt change à chaque exécution. Pourquoi est-ce un problème en MLOps ? Réglage équivalent dans KNIME et scikit-learn / FLAML ?

Une forêt aléatoire tire au hasard les lignes (bootstrap) et les variables candidates de chaque arbre. Sans graine
fixe, deux exécutions identiques donnent deux modèles différents : le sujet cite un F1 de 0,806 puis 0,821.
En MLOps, cela pose quatre problèmes :

- **Reproductibilité** : on ne peut plus reconstruire le modèle déployé à partir du code, des données et des
  paramètres. Or c'est la promesse de MLflow et de DVC (TP 1 à 4) : `dvc repro` doit redonner le même résultat.
- **Comparaison faussée** : un écart de 0,015 entre deux réglages peut venir du hasard et non du réglage. On
  risque de promouvoir un modèle pour une mauvaise raison.
- **Garde-fous instables** : un seuil de promotion (par exemple F1 ≥ 0,80, TP 2) peut passer ou échouer selon le
  tirage.
- **Audit et débogage** : impossible de rejouer une prédiction contestée avec le même modèle.

Réglages équivalents :

| Outil | Réglage | Dans nos fichiers |
|---|---|---|
| Orange | *Replicable training* (Random Forest), *Replicable* (Data Sampler) | `use_random_state: True`, `use_seed: True` |
| KNIME | *Use static random seed* (Random Forest / GBT Learner), *Fixed random seed* (Table Partitioner) | RF `seed = 42`, Partitioner `seed = 42` |
| scikit-learn | `random_state=42` (`train_test_split`, `RandomForestClassifier`) | `src/reference.py`, `src/automl.py` |
| FLAML | `AutoML().fit(..., seed=42)` | absent de `src/automl.py` (seed par défaut) : à 60 s, xgboost 0.8359 ; à 10 s et 120 s, lgbm |

Pour FLAML, la graine ne suffit pas : avec un `time_budget` en secondes, le nombre d'essais dépend de la vitesse de
la machine. Pour un résultat exactement rejouable, il faut fixer `max_iter` et `time_budget=-1`, comme au TP 6
(`max_iter=25`, `seed=42`).

## 3. Gradient Boosting (Orange) : 29 fraudes manquées, 15 fausses alertes. Laquelle coûte le plus cher ? Quel réglage déplace l'équilibre ?

Matrice mesurée (identique à celle du sujet) sur les 1 250 lignes de test :

| | prédit 0 | prédit 1 | total |
|---|---|---|---|
| réel 0 | 1093 | 15 | 1108 |
| réel 1 | 29 | 113 | 142 |

**Les 29 faux négatifs (fraudes manquées) coûtent le plus cher.** Chaque fraude non détectée représente une perte
directe : le montant volé est remboursé au client, et s'y ajoutent les frais de litige et une perte de confiance.
Une fausse alerte coûte seulement un appel ou un SMS de vérification, et un peu de gêne pour le client : quelques
dirhams contre plusieurs centaines ou milliers.

À noter : la matrice du GBT de KNIME montre exactement les mêmes 15 fausses alertes (1093 / 15). En revanche,
elle compte 91 fraudes manquées au lieu de 29.

**Réglage qui déplace l'équilibre** : le **seuil de décision**. Par défaut, une transaction est classée fraude si
la probabilité dépasse 0,5. En abaissant le seuil (par exemple à 0,3), on détecte plus de fraudes (rappel en
hausse, moins de faux négatifs) au prix de plus de fausses alertes (précision en baisse).

| Outil | Comment changer le seuil |
|---|---|
| Orange | courbe ROC Analysis (point de fonctionnement selon les coûts FP / FN), puis widget *Calibrated Learner* ou *Predictions* avec un seuil |
| KNIME | colonne de confiance `P (fraude=1)` du Predictor, puis *Rule Engine* ou *Numeric Binner* avec un seuil choisi |
| Python | `predict_proba(X)[:, 1] >= seuil` |

On peut aussi pondérer les classes à l'entraînement (`class_weight='balanced'`, *sample weights*), ou optimiser
une métrique qui favorise le rappel (F2) au lieu du F1. Le seuil se choisit sur un jeu de validation, en
minimisant le coût total : coût FN × nombre de FN + coût FP × nombre de FP.

## 4. Pourquoi KNIME exige-t-il Number to String ? Équivalent dans Orange ? Que se passe-t-il si on l'oublie ?

Dans KNIME, le type de la colonne décide du rôle qu'elle peut jouer. Les Learners de classification exigent une
cible **nominale** (des catégories, de type chaîne). `fraude` est lue comme un entier (`IntCell`). KNIME y voit
une quantité, et la colonne n'apparaît pas dans la liste *Target column*. Notre workflow le confirme :

- après le CSV Reader : `fraude` en `IntCell` ;
- après Number to String : `fraude` en `StringCell`, les autres colonnes restant `DoubleCell` / `IntCell` (filtre
  `Wildcard` sur le motif `fraude`).

**Geste équivalent dans Orange** : dans le widget File, passer la colonne `fraude` de *numeric* à
**categorical** et lui donner le rôle **target**. C'est le cas dans notre `.ows`.

**Si on l'oublie :**

- **KNIME** : le Learner reste au feu rouge, ou ne propose pas `fraude` comme cible. L'erreur est bloquante, donc
  visible.
- **Orange** : `fraude` reste numérique. Orange considère alors le problème comme une **régression** : les
  modèles prédisent des valeurs continues comme 0,13, et Test and Score affiche MSE, RMSE et R² au lieu de CA, F1
  et AUC. Pas de matrice de confusion ni de classe cible 1. Rien ne plante : le piège est silencieux, ce qui le rend
  plus dangereux.
- **Python** : scikit-learn devine le type de problème à partir des valeurs de `y`. Le problème ne se pose pas
  ici, mais une cible codée en flottants (0.0 / 1.0 mélangés à des NaN) peut aussi surprendre.

## 5. Composant AutoML de KNIME et FLAML : qu'est-ce qui est automatisé, qu'est-ce qui reste à votre charge, quelle trace chacun laisse-t-il ?

Pour KNIME, la comparaison s'appuie sur le workflow de déploiement produit par le composant
(`models/knime-automl`, modèle GBT) et sur la documentation du composant. Pour FLAML, elle s'appuie sur nos
exécutions.

| | Composant AutoML KNIME | FLAML |
|---|---|---|
| **Automatisé** | préparation des données (valeurs manquantes, encodage, normalisation), partage 80 / 20 stratifié, entraînement de plusieurs familles (LR, arbre, RF, GBT, XGBoost…), réglage par validation croisée, choix du meilleur, **workflow de déploiement** (prétraitement + modèle) | choix de la famille (lgbm, xgboost, rf, extra_tree, lrl1…) et des hyperparamètres dans un budget de temps, sélection selon la métrique (`metric='f1'`), réentraînement du meilleur sur tout l'apprentissage |
| **À notre charge** | conversion de la cible (Number to String), choix de la cible, de la classe positive et de la métrique, liste des modèles, installation des extensions, lecture du classement, écriture du modèle (Workflow Writer), mise en service | chargement et partage des données, encodage si nécessaire (le plantage pandas / StringDtype en est un exemple), budget, graine, journalisation MLflow (`mlflow.log_params` et `log_metrics` dans `src/automl.py`), sauvegarde et service du modèle, choix du seuil |
| **Trace de la recherche** | la vue interactive du composant (classement des modèles et scores). Elle vit dans le workflow : pas d'historique entre exécutions, pas de journal texte, sauf à écrire la table de résultats avec un nœud | `reports/flaml.log`, un JSON par essai : `record_id`, `learner`, `config`, `validation_loss`, `wall_clock_time`, `sample_size`. Ici, 6 essais : lgbm passe de 1,0 à 0,2028 de perte, puis xgboost atteint 0,1765 (essai 5, retenu). S'y ajoutent `best_config`, et les trois runs MLflow `flaml-10s`, `flaml-60s` et `flaml-120s` |

En résumé, le composant KNIME automatise davantage : préparation des données et workflow de déploiement. Mais sa
trace est une vue graphique, difficile à versionner ou à comparer d'une exécution à l'autre. FLAML automatise
uniquement la recherche de modèle. En échange, sa trace est un fichier texte qu'on peut versionner, relire et
rejouer, et qui s'intègre à MLflow : c'est ce qu'attend une chaîne MLOps.

## 6. Comment versionner `fraude-tp5.ows`, `tp5-fraude.knwf` et `fraude-gb.pkcls` (TP 4 et 4 bis) ? Que manque-t-il à Orange et à KNIME Analytics Platform pour servir le modèle ?

**Versionnement**, en appliquant la règle du TP 4 : le code et les petits fichiers texte vont dans Git, les
artefacts binaires ou volumineux dans DVC.

| Fichier | Nature | Outil | Commandes |
|---|---|---|---|
| `workflows/fraude-tp5.ows` | XML texte, quelques dizaines de Ko | **Git** (les diffs sont lisibles) | `git add workflows/fraude-tp5.ows` puis `git commit` |
| `tp5-fraude.knwf` | archive ZIP (workflow + réglages, voire données) | **DVC** (binaire, diff illisible ; peut contenir les données si exporté avec) | `dvc add models/tp5-fraude.knwf`, `git add models/tp5-fraude.knwf.dvc`, `dvc push` |
| `models/fraude-gb.pkcls` | modèle Orange sérialisé (pickle, environ 320 Ko) | **DVC**, ou registre MLflow (`mlflow.log_artifact`) | `dvc add models/fraude-gb.pkcls`, `git add models/fraude-gb.pkcls.dvc .gitignore`, `dvc push` vers `C:\dvcstore` |

On pose ensuite un tag Git (par exemple `tp5-v1`) pour lier le workflow, le modèle et la version des données
(`data/transactions.csv.dvc`, md5 `cf9f6f86…`). On note aussi les versions d'Orange et de KNIME : le `.pkcls` est un
pickle, qui ne se recharge de façon sûre qu'avec la même version d'Orange et de scikit-learn. Le TP 9 a montré ce
problème avec un `InconsistentVersionWarning`.

Les trois fichiers existent maintenant : `workflows/fraude-tp5.ows` (17 Ko, XML lisible), `models/fraude-gb.pkcls`
(138 Ko) et `workflows/tp5-fraude.knwf` (18 Mo, car il contient les tables des nœuds). Le `.knwf` dépasse ce qu'on
veut voir grossir dans Git à chaque version : c'est le candidat naturel pour `dvc add`.

**Ce qui manque pour la production** : les deux outils construisent et exécutent un modèle sur le poste, mais
aucun ne le **sert**.

- **Orange** s'arrête au fichier `.pkcls`. Pas d'API REST, pas de serveur. Il faut écrire du Python
  (`pickle.load` puis FastAPI, comme aux TP 7 et 10) et installer Orange côté serveur. Il manque aussi la gestion
  des versions, la surveillance, l'authentification et la mise à l'échelle.
- **KNIME Analytics Platform** produit un workflow de déploiement (Workflow Writer), mais l'exposer en service
  REST, le planifier, gérer ses versions et ses droits relève de **KNIME Business Hub**, l'offre serveur payante.
  Sinon, il faut exporter en PMML ou ONNX quand c'est possible, et le servir avec un autre outil.
- **Dans les deux cas** : pas de registre de modèles avec alias (`@production`), pas de journalisation
  automatique des métriques, pas d'intégration CI/CD ni de tests, pas de conteneurisation. C'est tout ce que
  MLflow, DVC, Docker et Kubernetes ont apporté aux TP 1 à 4 et 7 à 9.

## 7. Le réglage manuel (0,8669) et FLAML (0,8636) battent Orange et KNIME. Cela remet-il en cause le low-code ? Pour quel public et quel usage ?

Nos mesures confirment l'écart :

| Approche | F1 |
|---|---|
| Réglage manuel (TP 3, rf-500-16) | 0.8669 |
| FLAML 120 s | 0.8636 (10 s : 0.8514 ; 60 s : 0.8359) |
| Orange, Gradient Boosting | 0.837 |
| KNIME, meilleur modèle (GBT) | 0.4904 |

L'écart Orange / FLAML (environ 0,01 à 0,03) n'est **pas significatif** : les protocoles diffèrent (partage
stratifié ou non, 142 contre 134 fraudes en test), et le sujet rappelle qu'un ou deux centièmes ne comptent pas.
Orange atteint ce score avec des réglages **par défaut** et sans une ligne de code.

L'écart KNIME, lui, est un **défaut de configuration** et non une limite de l'outil. Les réglages en cause
(solveur LR sans normalisation, échantillonnage des colonnes par arbre, colonnes du Scorer inversées) produisent
des F1 de 0,07 à 0,49, sans aucun avertissement. C'est le vrai risque du low-code : les pièges silencieux. Le
sujet en cite trois (cible, graine, déséquilibre), et nous en avons rencontré un quatrième.

Cela ne remet donc pas en cause l'intérêt du low-code, mais en précise le domaine :

- **Pour qui** : analystes métier, data analysts, enseignants et étudiants, équipes sans développeur ML.
  Pour quoi : explorer un jeu de données, prototyper en une heure, comparer des familles de modèles, montrer à un
  décideur l'effet d'une normalisation ou d'un seuil (matrice de confusion et ROC interactives).
- **KNIME** convient en plus aux chaînes de préparation de données répétables (ETL), et à la production si
  l'entreprise paie le Business Hub.
- **Pas pour** : un modèle critique en production qui exige le dernier point de F1, une traçabilité fine (MLflow),
  des tests automatisés, un versionnement par diff et un service à faible latence. Là, le code (scikit-learn +
  FLAML + MLflow + FastAPI) reste préférable.

Une bonne pratique consiste à combiner les deux : prototyper dans Orange ou KNIME pour comprendre les données et
fixer une cible de performance, puis industrialiser en Python. Le prototype low-code sert alors de **référence**,
et le pipeline codé doit au moins l'égaler.

---

## État des livrables

| Livrable du sujet | État |
|---|---|
| `src/automl.py` + trois exécutions journalisées dans MLflow | ✅ corrigé pour pandas 3 ; runs `flaml-10s`, `flaml-60s`, `flaml-120s` dans `tp5-automl` |
| `reports/flaml.log` | ✅ regénéré à l'étape 3 (6 essais) |
| `workflows/fraude-tp5.ows` | ✅ |
| `models/fraude-gb.pkcls` | ✅ 138 Ko, rechargement vérifié |
| Résultats Orange (Test and Score avant / après, matrice) | ✅ mesurés (`reports/tp5/orange-etapes-4-6.txt`) ; ❌ captures de l'interface à faire dans Orange |
| `tp5-fraude.knwf` | ✅ `workflows/tp5-fraude.knwf` |
| Scorers KNIME | ✅ Scorers #12 et #13 corrigés ; ❌ à réexécuter et capturer dans KNIME (mode batch non installé) |
| Composant AutoML + Workflow Writer | ✅ `models/knime-automl` (GBT) ; ❌ vue du composant et score non conservés |
| `reports/comparatif.md` | ✅ |
| Compte rendu | ✅ ce fichier |
