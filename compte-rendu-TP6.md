# Compte rendu – TP 6 : Créer et déployer un modèle AutoML

Traces utilisées : expérimentation MLflow `tp6-automl-deploiement` (`mlflow.db` de ce dépôt), modèles
`fraude-h2o` et `fraude-flaml` (version 1, alias `production`), scripts `src/h2o_automl.py`,
`src/flaml_automl.py`, `src/client.py`, `src/promote_flaml.py`, journal `reports/flaml.log` et tableau
`reports/tp6_comparaison.md`.

## Résultats obtenus

| Critère | Manuel (TP 1) | H2O AutoML | FLAML |
|---|---|---|---|
| F1 test | 0.8669 | **0.8613** | 0.8359 |
| Modèle retenu | forêt 500 arbres, profondeur 16 | `StackedEnsemble_AllModels_1_AutoML_1_20261029_164635` | LightGBM |
| Latence médiane (`client.py`, 50 appels) | 12 ms | **351,8 ms** | **14,6 ms** |
| Taille | 13,98 Mo | 5,41 Mo (`model.h2o`) | 44 Ko |
| Dépendances | Python | Python + Java 17 + serveur H2O 3.46.0.12 | Python |

Réglages : H2O `max_models=10`, `seed=42`, `exclude_algos=['DeepLearning']` ; FLAML `max_iter=25`, `seed=42`,
`time_budget=-1`. Le F1 H2O enregistré dans MLflow (0,8613) diffère de celui annoncé par le sujet (0,8464).

---

## 1. Qu'est-ce qu'un Stacked Ensemble, et qu'est-ce que cela change pour expliquer une décision ?

Un **Stacked Ensemble** (empilement) combine plusieurs modèles. H2O entraîne d'abord des modèles de base (ici
10 : surtout des GBM et des XGBoost, plus des forêts et un GLM selon les algorithmes autorisés), en validation croisée à 5 plis. Il entraîne ensuite un
**méta-modèle** (un GLM) qui apprend à pondérer leurs prédictions. `StackedEnsemble_AllModels` utilise tous les
modèles de base. Il gagne quelques millièmes d'AUC sur le meilleur modèle seul, parce que les erreurs des modèles se
compensent en partie.

Pour le client dont la carte a été bloquée, c'est un problème :
- la décision ne vient pas d'**un** modèle mais d'une **moyenne pondérée de dix**, chacun avec ses centaines d'arbres.
  Pour répondre à « pourquoi ma carte est bloquée ? », il faudrait remonter dans chacun des dix modèles puis dans les
  poids du méta-modèle ;
- les importances de variables de chaque modèle de base peuvent se contredire. Il faut une méthode globale
  post-hoc (SHAP sur l'ensemble, TP 8), plus lente et plus fragile ;
- la banque doit pouvoir **justifier** une décision automatique défavorable (droit d'explication) : un modèle
  unique et simple (le XGBoost_2 ou le LightGBM de FLAML) est bien plus défendable, pour un écart de performance
  minime.

## 2. Pourquoi fixer `max_models`, `seed` et exclure Deep Learning ? Que perdrait-on avec `max_runtime_secs=60` ?

Pour que la recherche soit **reproductible** : relancer le script doit donner le même classement et le même modèle.
- **`max_models=10`** : le budget est un **nombre de modèles**. Le résultat ne dépend pas de la vitesse de la machine.
- **`seed=42`** : fixe l'aléa (découpage de la validation croisée, échantillonnage, initialisations). Le journal
  d'événements de H2O Flow le confirme (`Build control seed: 42`).
- **Deep Learning exclu** : son entraînement est multi-thread et **non déterministe** par défaut. Même avec une graine,
  deux exécutions donnent deux scores (la leçon « deux exécutions, deux scores » de la partie 5).

Avec **`max_runtime_secs=60`**, le budget devient du **temps** : le nombre de modèles essayés dépend de la charge du
poste. Sur une machine lente ou occupée, l'AutoML s'arrête plus tôt, avec moins de modèles et un autre leader. On
perdrait la **reproductibilité** (le même script donne un autre modèle d'un poste ou d'un jour à l'autre) et la
**comparabilité** entre binômes. On ne pourrait plus expliquer pourquoi le modèle en production a changé.

## 3. La latence H2O est très supérieure à celle de FLAML. D'où vient l'écart, et quel modèle pour un paiement en temps réel ?

Nos mesures : **351,8 ms** pour H2O contre **14,6 ms** pour FLAML, soit environ **24 fois** plus (le sujet annonce
environ 50 fois, avec un FLAML à 6–8 ms sur le poste de préparation). L'écart vient de :
- **l'architecture** : le point de terminaison MLflow ne calcule rien lui-même. Pour chaque requête, il convertit les
  données en `H2OFrame`, les **envoie au serveur Java H2O** (port 54321) par HTTP, attend la prédiction, puis la
  reconvertit. Ce sont deux sauts réseau et deux conversions de format à chaque appel ;
- **le modèle** : un Stacked Ensemble calcule les prédictions des 10 modèles de base, puis celle du méta-modèle.
  LightGBM, lui, parcourt quelques arbres peu profonds, directement en mémoire dans le même processus Python.

Pour **autoriser un paiement en temps réel**, je choisis **FLAML (LightGBM)** :
- la décision doit tomber en quelques dizaines de millisecondes au maximum ; 350 ms, à multiplier par la charge, ne
  tiennent pas ce budget ;
- l'écart de F1 (0,8359 contre 0,8613) est faible au regard du gain en latence, de taille (44 Ko contre 5,4 Mo) et
  de robustesse (pas de serveur Java dont dépendre, question 4) ;
- c'est aussi le modèle le plus facile à expliquer.

Si l'on veut récupérer le F1 perdu, la forêt manuelle (0,8669, 12 ms) ou un LightGBM mieux réglé sont de meilleurs
candidats que l'ensemble H2O.

## 4. Que révèle le message « Object … not found » sur l'architecture du service H2O ? Comment détecter la panne ?

À l'étape 7, après le redémarrage de H2O, le port 8100 répond par une erreur 400 :
`H2OKeyNotFoundArgumentException: Object 'StackedEnsemble_AllModels_1_AutoML_1_…' not found in function: predict`.

Cela révèle que **le service n'est pas autonome** : le modèle ne vit pas dans le processus MLflow, mais **dans la
mémoire du serveur Java H2O**. Au chargement, MLflow l'a envoyé au serveur H2O, puis il ne garde qu'une référence (un
nom). Quand H2O redémarre, sa mémoire est vidée et la référence ne pointe plus vers rien. Le point de terminaison
continue de tourner et de répondre : **il est vivant, mais il ne sait plus prédire**. Le service FLAML (port 8101), qui
garde son modèle dans son propre processus, n'est pas concerné. Il faut redémarrer `mlflow models serve` pour
recharger le modèle.

Détection automatique (TP 7) :
- une **sonde de santé fonctionnelle**, et pas un simple « le port répond » : toutes les minutes, Prefect ou Node-RED
  envoie une **vraie prédiction** sur une transaction de référence (8 500 MAD, nuit) et vérifie le **code 200** et la
  forme de la réponse (`predict` vaut 0 ou 1). Un code 400 ou un contenu inattendu déclenche une alerte ;
- surtout, tester **explicitement** les valeurs attendues (leçon de la règle « otherwise » du TP 7) : un message
  d'erreur ne doit jamais être interprété comme « transaction normale » ;
- réaction automatique possible : relancer le service de modèle après tout redémarrage du serveur H2O (dépendance de
  démarrage), et journaliser l'incident.

## 5. Le réglage manuel a le meilleur F1. Quel modèle déployer, et sur quels critères autres que le F1 ?

Le F1 n'est qu'un critère parmi d'autres, et les écarts sont faibles (0,8669 / 0,8613 / 0,8359 sur un test de
134 fraudes, alors qu'un autre découpage fait varier le F1 de 0,08 au TP 2). Je compare donc aussi :

| Critère | Forêt manuelle | H2O | FLAML |
|---|---|---|---|
| Latence | 12 ms | 351,8 ms | 14,6 ms |
| Taille | 13,98 Mo | 5,41 Mo | 44 Ko |
| Dépendances | Python | Java + serveur H2O (point de panne, question 4) | Python |
| Robustesse | autonome | dépend d'un serveur externe | autonome |
| Explicabilité | moyenne | faible | bonne |
| Reproductibilité | graine fixe, scikit-learn | version exacte d'H2O et de Java | graine fixe, LightGBM |

Je déploierais la **forêt manuelle** : meilleur F1, latence compatible avec le temps réel, aucune dépendance externe,
et un modèle que l'équipe connaît (TP 1 à 4) et sait expliquer (TP 8). Je la réduirais toutefois à 300 arbres
(F1 0,8636 pour 8 Mo au lieu de 14). **FLAML** est un excellent second choix si la taille ou la latence priment,
par exemple sur un terminal de paiement. **H2O est écarté pour la production** malgré son F1 : latence, dépendance au
serveur Java et faible explicabilité. Il reste utile pour **explorer** rapidement les familles de modèles qui
marchent le mieux.

## 6. Que conserver pour reconstruire à l'identique le modèle H2O dans deux ans ?

Le modèle `model.h2o` est un format binaire lisible **uniquement par la même version d'H2O**, et l'export autonome
(MOJO) a été refusé par la version open source. Il faut donc conserver :
1. **le code** : `src/h2o_automl.py` au commit Git correspondant (réglages `max_models=10`, `seed=42`,
   `exclude_algos=['DeepLearning']`, découpage `test_size=0.25, random_state=42`) ;
2. **les données exactes** : `data/transactions.csv` versionné par DVC (`md5: cf9f6f86…`), avec son stockage
   (`C:\dvcstore` ou un stockage distant sauvegardé) ;
3. **les versions exactes** : **H2O 3.46.0.12** (le fichier `h2o.jar` lui-même, car le paquet peut disparaître de
   PyPI), **Java 17.0.12**, Python 3.12, MLflow 3.17.0, pandas 3.0.6, numpy 2.4.6. Elles figurent dans le
   `requirements.txt` et le `MLmodel` de l'artefact ;
4. **l'exécution MLflow** `h2o-automl-10-modeles` (`28c891db`) avec le modèle enregistré, le nom du leader et le F1,
   pour vérifier que la reconstruction redonne bien 0,8613 ;
5. idéalement le **leaderboard** et l'**event log** de l'AutoML (classement des 12 modèles, méthode de validation,
   graine), et une **image Docker** figeant Java, H2O et Python ensemble (TP 9), le moyen le plus sûr de retrouver
   l'environnement dans deux ans.
