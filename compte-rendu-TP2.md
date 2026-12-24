# Compte rendu – TP 2 : Mettre en œuvre un pipeline MLOps simple

Traces utilisées : expérimentation MLflow `tp2-pipeline` (base `tp3/mlflow.db`), modèle `fraude-tp2`,
fichiers `params.yaml`, `pipeline.py`, `MLproject`, `src/preparer.py`, `src/entrainer.py`, `src/evaluer.py`,
`src/mesurer.py`, `reports/mesures.json` de ce dépôt (commits `fd4a94b` « TP2 » et `b4800d7` « Défi 1 »).

## Résultats obtenus

| Lancement | Statut | F1 | Précision | Rappel | Durées des étapes enfants |
|---|---|---|---|---|---|
| 3 premiers essais | FAILED | – | – | – | `preparer` en échec en 0,07 s |
| `python pipeline.py` (300 arbres, profondeur 12) | FINISHED, version 1 de `fraude-tp2` | **0.8636** | 0.8769 | 0.8507 | preparer 1,1 s ; entrainer 1,8 s ; evaluer 1,7 s |
| `max_depth: 2` (garde-fou) | FAILED, tag `statut=refuse`, aucune version | **0.2013** | 1.0 | 0.1119 | preparer 1,1 s ; entrainer 1,6 s ; evaluer 1,6 s |
| `mlflow run .` | FINISHED, version 2 de `fraude-tp2` | **0.8636** | 0.8769 | 0.8507 | preparer 1,1 s ; entrainer 1,8 s ; evaluer 1,5 s |

Défi 1, mesure du modèle de base (`reports/mesures.json`) : **8,15 Mo** et **23,7 ms** pour les 1 250 lignes, d'où
la contrainte `latence_max_ms: 7.9` (le tiers) ajoutée à `params.yaml`.

---

## 1. Pourquoi l'étape d'entraînement ne doit-elle jamais refaire elle-même le découpage train / test ?

Parce que l'évaluation doit porter **toujours sur les mêmes lignes**, que le modèle n'a jamais vues :
- `preparer.py` fait le découpage **une seule fois** et écrit `data/prepare/train.csv` (3 750 lignes) et
  `data/prepare/test.csv` (1 250 lignes). `entrainer.py` ne lit que `train.csv`, et `evaluer.py` ne lit que `test.csv`.
- Si l'entraînement refaisait son propre découpage, rien ne garantirait qu'il utilise la même graine et les mêmes
  réglages que l'évaluation. Des lignes du test pourraient se retrouver dans l'entraînement : le modèle serait évalué
  sur des données déjà vues, et le F1 serait **trop optimiste**. C'est une fuite de données silencieuse.
- On ne pourrait plus comparer deux modèles : leurs F1 porteraient sur des jeux de test différents. La question 6
  montre l'ampleur de l'effet : un autre découpage fait passer le F1 de 0,8636 à 0,7849 avec le même modèle.
- Chaque étape a une seule responsabilité, avec des entrées et sorties connues. C'est ce qui permet au TP 4 de ne
  rejouer que l'entraînement quand seul `max_depth` change.

## 2. Quel intérêt de structurer les exécutions en parent et enfants ?

- **Localiser une panne** : nos trois premiers lancements ont échoué. Dans MLflow, on voit immédiatement que c'est
  l'enfant `preparer` qui a échoué, en 0,07 s, avant tout entraînement. Avec une seule exécution, on aurait juste vu
  « FAILED ».
- **Mesurer chaque étape** : les enfants donnent la durée de chacune (préparation 1,1 s, entraînement 1,8 s,
  évaluation 1,7 s), ce qui indique où optimiser (question 5).
- **Regrouper ce qui va ensemble** : le parent porte la vue d'ensemble (paramètres de `params.yaml`, F1 final, tag
  `statut=refuse`) ; chaque enfant porte ses propres détails et artefacts. On compare des pipelines entre eux au
  niveau parent, sans noyer l'interface sous des dizaines de lignes.
- **Préparer l'orchestration** : chaque enfant correspond à une tâche que Prefect (TP 7) pourra relancer seule.

## 3. Le seuil de validation est fixé à 0,82. Comment le choisir dans un vrai projet ?

Pas au hasard, et pas seulement à partir du F1 :
1. **Partir du besoin métier** : ce que coûte une erreur. Le défi 2 le chiffre : une fraude manquée coûte 1 000 MAD,
   une fausse alerte 50 MAD. On fixe alors un plancher de **rappel** (« on doit détecter au moins X % des fraudes ») et
   un plafond de **fausses alertes par jour** que l'équipe peut traiter, plutôt qu'un F1 seul. Notre modèle refusé le
   montre : précision 1,0 mais rappel 0,11, il laisse passer neuf fraudes sur dix.
2. **Se comparer à l'existant** : le nouveau modèle doit faire au moins aussi bien que le modèle en production (ou
   que les règles actuelles) sur le **même** jeu de test. Le seuil peut être relatif (« pas plus de 0,01 de baisse »).
3. **Tenir compte de l'incertitude** : avec 134 fraudes dans le test, le F1 varie de plusieurs centièmes d'un
   découpage à l'autre (question 6). On choisit le seuil à partir de la variabilité mesurée (validation croisée,
   bootstrap), pour qu'un bon modèle ne soit pas refusé par malchance.
4. **Le décider avec le métier et l'écrire** dans `params.yaml`, versionné, pour savoir quand et pourquoi il a changé.

## 4. Deux étudiants lancent le pipeline avec des `params.yaml` différents sans le versionner

Ils obtiennent **deux modèles différents** sans pouvoir expliquer pourquoi :
- les F1 ne sont pas comparables, et chacun pense que l'autre s'est trompé ;
- on ne peut plus dire quel réglage a produit le modèle enregistré, donc on ne peut pas le reconstruire ;
- MLflow enregistre bien les paramètres de chaque exécution, mais rien ne relie le fichier au commit du code : le
  dépôt Git ne contient qu'une des deux versions, ou aucune.

Ce dépôt en donne deux exemples réels :
- `params.yaml` contient aujourd'hui `max_depth: 6` et `n_estimators: 100` (réglages laissés par le TP 4) au lieu de
  12 et 300. Le modèle copié au TP 9 avec ces réglages donnait **0,772** au lieu de 0,8899 pour Mme Benali, sans
  aucune erreur ; il a fallu remonter jusqu'à `dvc.lock` pour comprendre ;
- le fichier a aussi une modification non commitée (un identifiant ajouté au commentaire de `seuil_f1`) : un collègue
  qui clone le dépôt n'a pas la même version que ce poste.

Il faut commiter `params.yaml` avec le code. C'est aussi ce que permet `dvc.lock` au TP 4.

## 5. Quelle étape serait la plus coûteuse sur un vrai jeu de données, et que cela implique-t-il ?

L'**entraînement**. Sur nos 5 000 lignes, il est déjà l'étape la plus longue (1,8 s contre 1,1 s pour la préparation
et 1,7 s pour l'évaluation, qui recharge le modèle). Son coût croît avec le nombre de lignes, d'arbres et de
réglages essayés : sur des millions de transactions, il se compte en minutes ou en heures. La préparation peut
devenir lourde à son tour si elle lit de gros volumes (jointures, nettoyage).

Conséquences :
- **ne pas rejouer ce qui n'a pas changé** : il faut un cache des sorties de chaque étape, piloté par des empreintes
  (c'est ce que fait `dvc repro` au TP 4 : changer `max_depth` ne relance pas la préparation) ;
- **séparer les étapes** pour pouvoir relancer seule celle qui a échoué ;
- **prévoir les ressources** (machine plus puissante, parallélisme, `n_jobs`) et un budget de recherche des
  hyperparamètres ;
- **planifier** les réentraînements (TP 7) plutôt que de les lancer à la main.

## 6. Avec `stratify=df['fraude']`, le F1 passe de 0,8636 à 0,7849. Le modèle est-il moins bon ?

Pas forcément. **On ne mesure pas le même examen** :
- `stratify` change **quelles lignes** vont dans le test (même taux de fraude dans les deux parties). Le modèle est
  entraîné et évalué sur d'autres lignes : les deux F1 portent sur deux jeux de test différents.
- Le test ne contient qu'environ 134 fraudes : quelques fraudes « difficiles » qui changent de côté suffisent à
  faire bouger le F1 de 0,08. Cet écart mesure surtout **la variabilité due au découpage**, pas une dégradation du
  modèle.
- Le F1 d'un seul découpage est une **estimation bruitée** de la performance réelle. La stratification est même la
  meilleure pratique sur des classes déséquilibrées (11,4 % de fraudes), car elle évite un test trop riche ou trop
  pauvre en fraudes par hasard.

Pour conclure honnêtement, il faut comparer les modèles **sur le même jeu de test**, et estimer la variabilité par
validation croisée stratifiée (moyenne et écart-type du F1 sur 5 découpages). Le sujet a retiré `stratify` seulement
pour garder un découpage identique d'un TP à l'autre, donc des résultats comparables, pas parce qu'il serait
meilleur. Conséquence pratique : avec le seuil fixe de 0,82, ce même modèle aurait été **refusé** à cause du
découpage, ce qui confirme la question 3.
