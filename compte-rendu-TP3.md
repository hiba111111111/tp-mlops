# Compte rendu – TP 3 : Enregistrer modèles et artefacts dans MLflow

Dossier de travail : `tp3/` (copie de `MLOPS/tp3_mlops`) (scripts `src/train_complet.py`, `src/registrer_modeles.py`,
`src/alias_modeles.py`, `src/test_production.py`, base `mlflow.db`, artefacts `mlartifacts/`).

## Résultats obtenus, et deux écarts à signaler

| Version de `fraude` | Exécution | F1 | ROC AUC | Alias |
|---|---|---|---|---|
| 1 | rf-500-16 (`e8153db6`) | 0.2581 | 0.7257 | – |
| 2 | rf-300-12 (`dfee4531`) | 0.2581 | 0.7444 | – |
| 3 | rf-200-8 (`00da7afe`) | 0.2581 | 0.7854 | `staging`, `production` |

Chaque exécution contient les paramètres, les métriques (f1, precision, recall, roc_auc), les tags et les artefacts
`confusion.png`, `importances.json` et le dossier `model`.

- **Écart 1, les données** : le TP a été fait dans un dossier séparé avec un autre générateur
  (`src/generer_donnees.py` : 10 000 lignes, graine 42, `montant` entier). Ce n'est pas le jeu commun du module
  (5 000 lignes, graine 7). D'où un F1 de **0,2581** au lieu de 0,8549 / 0,8636 / 0,8669, identique pour les trois
  modèles. L'ordre « version 1 = meilleur F1 » de l'étape 3 n'a donc pas de sens ici : les trois versions sont à
  égalité de F1 et se départagent par l'AUC.
- **Écart 2, les alias** : `alias_modeles.py` place `staging` et `production` sur la version 3, au lieu de
  `staging` sur la 2 et `production` sur la 1 comme demandé. Les descriptions de version sont vides, et le tag
  `auteur` vaut encore `votre-nom`.

Ces deux écarts n'empêchent pas de répondre aux questions : ils les illustrent (questions 3 et 4).

---

## 1. Trois éléments du dossier `model`, en plus du fichier sérialisé, et leur utilité

Contenu réel du dossier du modèle de la version 3 (`mlartifacts/1/models/m-0605eb1b…/artifacts/`) :
`MLmodel`, `model.pkl`, `conda.yaml`, `python_env.yaml`, `requirements.txt`, `input_example.json`,
`serving_input_example.json`.

1. **`MLmodel`** : la carte d'identité du modèle. Elle décrit les *flavors* (`python_function` et `sklearn`), donc
   comment le charger (`loader_module: mlflow.sklearn`, `predict_fn: predict`), les versions utilisées
   (`sklearn_version: 1.9.1`, `python_version: 3.12.10`, `mlflow_version: 3.17.0`), l'identifiant de l'exécution
   (`run_id: 00da7afe…`) et la **signature**. C'est ce qui permet à `mlflow models serve` de servir le modèle sans
   écrire de code.
2. **`requirements.txt`, `python_env.yaml` et `conda.yaml`** : l'environnement d'exécution (versions de Python et des
   bibliothèques). Ils permettent de recréer le même environnement ailleurs. Sans eux, on retombe dans le problème
   rencontré au TP 9 (modèle entraîné en 1.6.1, servi en 1.9.1).
3. **`input_example.json` et `serving_input_example.json`** : un exemple réel d'entrée (trois lignes de `Xte`), et le
   même exemple au format attendu par le point de terminaison `/invocations`. Ils documentent comment appeler le
   modèle et servent à le tester juste après le chargement.

## 2. Différence entre une version et un alias ; pourquoi le service utilise un alias

- Une **version** est **immuable** : `fraude` version 3, c'est pour toujours le modèle de l'exécution `00da7afe`.
  Le numéro augmente à chaque enregistrement (1, 2, 3 ici).
- Un **alias** est une **étiquette mobile** qui pointe vers une version et que l'on peut déplacer : chez nous,
  `production` et `staging` pointent tous deux vers la version 3.

Le service charge `models:/fraude@production` (voir `test_production.py`). Promouvoir une nouvelle version, ou
revenir en arrière, consiste à déplacer l'alias (`set_registered_model_alias('fraude', 'production', 2)`) : **le
code du client ne change pas d'une ligne**, rien n'est reconstruit ni redéployé. C'est le retour arrière de
l'étape 5. Avec un numéro de version dans le code, chaque changement de modèle demanderait une modification et un
redéploiement du service.

## 3. Expliquer une décision prise il y a six mois : quelles informations mobiliser ?

On part de la décision (date, transaction) et on remonte la chaîne :
1. **Quelle version servait ce jour-là** : l'historique de l'alias `production` dans le registre (quelle version,
   depuis quand, et la description de la version, par exemple « validée par le métier le 12/03 »).
2. **L'exécution qui a produit cette version** : le `run_id` dans le registre, qui donne les **paramètres**
   (`n_estimators`, `max_depth`), les **métriques** obtenues à l'époque, et les **artefacts** : matrice de confusion,
   `importances.json` (chez nous : montant 0,68, ancienneté 0,20, freq_24h 0,09, nuit 0,03), et le modèle lui-même,
   que l'on recharge pour rejouer la prédiction sur la transaction.
3. **Les tags de traçabilité** : `commit` (la version exacte du code), `jeu_de_donnees` (la version des données) et
   `auteur` (la personne à interroger).
4. **L'environnement** : `MLmodel` et `requirements.txt`, pour recharger le modèle avec les mêmes bibliothèques et
   obtenir exactement la même probabilité.

Notre TP montre la limite : pour nos exécutions, `auteur` vaut `votre-nom` et `commit` contient un message
d'erreur. Six mois plus tard, on saurait quel modèle a décidé, mais pas qui l'a entraîné, ni avec quel code.

## 4. Pourquoi journaliser le commit Git et la version du jeu de données comme tags ?

Parce qu'un modèle est le produit de **trois choses** : le code, les données et les paramètres. MLflow enregistre
les paramètres, mais pas les deux autres :
- **le commit** relie le modèle à la version exacte de `train_complet.py` (prétraitement, découpage, graine). On peut
  ainsi le reconstruire avec `git checkout <commit>` ;
- **la version des données** (`transactions v1`, ou mieux l'empreinte md5 / le tag DVC) dit sur quelles lignes il a
  été entraîné. Le même code sur d'autres données donne un autre modèle : c'est exactement notre écart 1 (F1 0,2581
  au lieu de 0,8549, sur un autre `transactions.csv`) ;
- en **tags**, ces informations sont attachées à l'exécution et donc à la version du registre : on peut filtrer et
  chercher (« tous les modèles entraînés sur les données v2 »).

Notre tag `commit` vaut `'git' n'est pas reconnu en tant que commande interne ou externe…` : Git n'était pas dans le
PATH de la fenêtre PowerShell, et `subprocess.getoutput` a renvoyé le message d'erreur au lieu d'échouer. Leçon :
il faut **vérifier** la valeur (le script devrait s'arrêter si elle ne ressemble pas à un identifiant de commit), et
non se contenter de la journaliser.

## 5. Intérêt de la signature du modèle pour l'équipe qui développera l'API au TP 10

La signature enregistrée dans `MLmodel` est le **contrat d'entrée et de sortie** du modèle :

```
inputs:  montant (long), anciennete (long), freq_24h (long), nuit (long), tous requis
outputs: long
```

Pour l'équipe de l'API :
- elle sait **sans lire le code d'entraînement** quelles colonnes envoyer, avec quels noms et quels types, et ce
  qu'elle recevra. Elle peut écrire directement son schéma de validation (le modèle Pydantic `Transaction` du TP 10) ;
- une requête mal formée est **refusée tout de suite avec un message clair** qui nomme les colonnes attendues (c'est ce que vérifie l'étape 7),
  au lieu d'une erreur incompréhensible au fond de scikit-learn ;
- elle détecte les **incohérences** avant la production. Chez nous, la signature dit `montant: long`, parce que
  notre générateur produisait des montants entiers. Une API qui envoie 1800.50 entrerait en conflit avec ce contrat :
  c'est la signature qui révèle ce choix fait à l'entraînement ;
- si une nouvelle version change de colonnes, la comparaison des signatures montre que l'API doit être adaptée avant
  de déplacer l'alias.
