# Compte rendu – TP 3 : Enregistrer modèles et artefacts dans MLflow

Dossier de travail : `tp3/`. TP refait le 2026-12-24 sur le jeu de données commun du module
(`data/transactions.csv`, 5 000 lignes, md5 `cf9f6f86…`).

| Livrable | Fichier |
|---|---|
| Script d'entraînement | `tp3/src/train_complet.py` |
| Registre, alias, retour arrière, service | `tp3/src/registrer_modeles.py`, `alias_modeles.py`, `retour_arriere.py`, `servir.py` |
| Traces de chaque étape | `tp3/traces/etape1-…` à `etape6-7-appels-http.txt`, `runs-et-tags.txt` |
| Capture de l'onglet Artifacts | `tp3/captures/artifacts-run-rf-500-16.png`, `modele-packager-rf-500-16.png` |
| Capture de l'onglet Models | `tp3/captures/registre-fraude-versions-alias.png` |
| Base MLflow et artefacts | `tp3/mlflow.db`, `tp3/mlartifacts/` |

Une première tentative avait été faite sur un autre générateur de 10 000 lignes, avec un F1 de 0,2581 pour les trois
modèles, des alias tous les deux sur la v3 et un tag `auteur=votre-nom`. Elle reste consultable dans l'historique
Git et dans `MLOPS/tp3_mlops`.

## Résultats obtenus

**Étape 1 : trois exécutions complètes** (`traces/etape1-entrainements.txt`, `traces/runs-et-tags.txt`)

| Exécution | run_id | F1 | Précision | Rappel | ROC AUC | Attendu |
|---|---|---|---|---|---|---|
| rf-200-8 | `8f252409` | **0.8549** | 0.9008 | 0.8134 | 0.9885 | 0.8549 ✅ |
| rf-300-12 | `fad0eb60` | **0.8636** | 0.8769 | 0.8507 | 0.9884 | 0.8636 ✅ |
| rf-500-16 | `e882387b` | **0.8669** | 0.8837 | 0.8507 | 0.9872 | 0.8669 ✅ |

Chaque exécution porte :

- les paramètres et les quatre métriques ;
- les tags `auteur=hiba111111111`, `commit=6bb076f` (un vrai identifiant de commit) et
  `jeu_de_donnees=transactions v1 (md5 cf9f6f86)` ;
- les artefacts `confusion.png` et `importances.json`, plus le modèle packagé.

**Étape 2 : modèle packagé** (`traces/etape2-modele-packager.txt`). Le dossier contient `MLmodel`,
`model.pkl`, `conda.yaml`, `python_env.yaml`, `requirements.txt`, `input_example.json` et
`serving_input_example.json`. La signature est `montant: double`, `anciennete`, `freq_24h` et `nuit: long`, toutes
requises.

**Étape 3 : registre** (`traces/etape3-registre.txt`) : `version 1 - F1 0.8669`, `version 2 - F1 0.8636`,
`version 3 - F1 0.8549`, exactement le résultat attendu.

**Étape 4 : alias** (`traces/etape4-alias.txt`) : `staging -> version 2`, `production -> version 1`. Chaque
version a une description, dont « validee par le metier le 12/03 » pour la v1.

**Étape 5 : retour arrière** (`traces/etape5-retour-arriere.txt`) :

```
production = version 2 | servi : [1]
production = version 1 | servi : [1]
```

Le code client n'a pas changé entre les deux appels : seul l'alias a bougé.

**Étapes 6 et 7 : service HTTP** (`traces/etape6-7-appels-http.txt`) :

```
POST /invocations  {"dataframe_records": [{"montant": 8500.0, "anciennete": 3, "freq_24h": 9, "nuit": 1}]}
-> {"predictions": [1]}                                   HTTP 200

POST /invocations  {"dataframe_records": [{"montant": 8500.0, "anciennete": 3, "freq_24h": 9}]}
-> "Failed to enforce schema ... Error: Model is missing inputs ['nuit']."
   error_class SCHEMA_ENFORCEMENT_FAILED                  HTTP 400
```

### Trois adaptations nécessaires sur ce poste

1. **Format de sérialisation.** MLflow 3.17 enregistre par défaut les modèles scikit-learn au format `skops`, et
   refuse alors les arbres (`UntrustedTypesFoundException: sklearn.tree._tree.Tree`). `train_complet.py` passe
   donc `serialization_format="cloudpickle"`, ce qui donne le `model.pkl` décrit par le sujet.
2. **Type de `montant`.** Le sujet envoie `montant = 8500`, un entier. La signature exige un `double`, et MLflow
   refuse la conversion (`Can not safely convert int64 to float64`). On envoie donc `8500.0`. La signature agit
   avant même l'étape 7 (voir la question 5).
3. **Lancement du service.** `mlflow models serve` lance `uvicorn.exe`, que la politique de contrôle des
   applications de Windows bloque sur ce poste : code retour 1, sans message. `src/servir.py` lance le **même**
   serveur d'inférence MLflow (`mlflow.pyfunc.scoring_server`) avec `python -m uvicorn`, sur le modèle résolu par
   l'alias `models:/fraude@production`. Le point de terminaison `/invocations` et ses réponses sont identiques.

---

## 1. Trois éléments du dossier `model`, en plus du fichier sérialisé, et leur utilité

Le dossier du modèle de rf-300-12 (`mlartifacts/1/models/m-056cedcd…/artifacts/`) contient `MLmodel`,
`model.pkl`, `conda.yaml`, `python_env.yaml`, `requirements.txt`, `input_example.json` et
`serving_input_example.json`.

1. **`MLmodel`** est la carte d'identité du modèle. Il décrit :
   - les *flavors* (`python_function` et `sklearn`), donc la manière de charger le modèle
     (`loader_module: mlflow.sklearn`, `predict_fn: predict`) ;
   - le format (`serialization_format: cloudpickle`) ;
   - les versions utilisées (`sklearn_version: 1.6.1`, `python_version: 3.12.10`, `mlflow_version: 3.17.0`) ;
   - l'exécution d'origine (`run_id: fad0eb60…`), la taille (`model_size_bytes: 8118769`) et la **signature**.

   C'est ce fichier qui permet de servir le modèle sans écrire de code.
2. **`requirements.txt`, `python_env.yaml` et `conda.yaml`** décrivent l'environnement d'exécution : versions de
   Python et des bibliothèques. Ils permettent de recréer le même environnement ailleurs. Sans eux, on retombe dans
   le problème du TP 9 : un modèle entraîné en 1.6.1, servi en 1.9.1, avec un `InconsistentVersionWarning`.
3. **`input_example.json` et `serving_input_example.json`** contiennent un vrai exemple d'entrée (trois lignes de
   `Xte`), puis le même au format attendu par `/invocations`. Ils documentent la façon d'appeler le modèle et
   servent à le tester juste après le chargement.

## 2. Différence entre une version et un alias ; pourquoi le service utilise un alias

- Une **version** est **immuable**. `fraude` version 1, c'est pour toujours le modèle de l'exécution `e882387b`
  (rf-500-16). Le numéro augmente à chaque enregistrement.
- Un **alias** est une **étiquette mobile** qui pointe vers une version, et que l'on déplace. Ici, `staging` pointe
  vers la v2 et `production` vers la v1.

Le service charge `models:/fraude@production`, dans `retour_arriere.py` comme dans `servir.py`. Promouvoir un
modèle ou revenir en arrière consiste à déplacer l'alias. C'est ce que montre l'étape 5 : `production` passe de v2
à v1, et le même code sert la nouvelle version **sans changer une ligne**, sans rien reconstruire ni redéployer.
Avec un numéro de version écrit dans le code, chaque changement de modèle demanderait une modification et un
redéploiement du service.

## 3. Expliquer une décision prise il y a six mois : quelles informations mobiliser ?

On part de la décision (date, transaction) et on remonte la chaîne :

1. **Quelle version servait ce jour-là.** L'alias `production` et la description de la version (« validee par le
   metier le 12/03 ») le disent. Pour un historique fiable, il faut aussi garder la trace des déplacements de l'alias
   (journal de déploiement, ou un tag daté sur la version).
2. **L'exécution qui a produit cette version.** Le registre donne son `run_id`, qui mène à :
   - les **paramètres** (`n_estimators=500`, `max_depth=16`) ;
   - les **métriques** de l'époque (F1 0.8669, rappel 0.8507) ;
   - les **artefacts** : la matrice de confusion, `importances.json` et le modèle lui-même, que l'on recharge pour
     rejouer la prédiction sur la transaction.
3. **Les tags de traçabilité** : `commit=6bb076f` (le code exact), `jeu_de_donnees=transactions v1 (md5
   cf9f6f86)` (les données exactes) et `auteur=hiba111111111` (la personne à interroger).
4. **L'environnement.** `MLmodel` et `requirements.txt` permettent de recharger le modèle avec les mêmes
   bibliothèques, et d'obtenir exactement la même probabilité.

La première tentative montre ce qui arrive sans ces tags : avec `auteur=votre-nom` et un tag `commit` qui
contenait un message d'erreur, on saurait quel modèle a décidé, mais ni qui l'a entraîné, ni avec quel code.

## 4. Pourquoi journaliser le commit Git et la version du jeu de données comme tags ?

Un modèle est le produit de **trois choses** : le code, les données et les paramètres. MLflow enregistre les
paramètres, mais pas les deux autres :

- **le commit** relie le modèle à la version exacte de `train_complet.py` (prétraitement, découpage, graine). On peut
  le reconstruire avec `git checkout 6bb076f` ;
- **la version des données** dit sur quelles lignes le modèle a été entraîné. L'empreinte md5 `cf9f6f86` est la
  même que dans le pointeur DVC du TP 4. Le même code sur d'autres données donne un autre modèle : la première
  tentative du TP, sur un autre `transactions.csv`, obtenait un F1 de 0,2581 au lieu de 0,8549 ;
- **sous forme de tags**, ces informations sont attachées à l'exécution, donc à la version du registre. On peut
  filtrer et chercher, par exemple « tous les modèles entraînés sur les données md5 cf9f6f86 ».

Il faut aussi **vérifier** la valeur avant de la journaliser. Dans la première tentative, Git n'était pas dans le
PATH de PowerShell, et `subprocess.getoutput` a renvoyé le message « 'git' n'est pas reconnu… » au lieu d'échouer.
Le tag était donc faux sans que rien ne le signale.

## 5. Intérêt de la signature du modèle pour l'équipe qui développera l'API au TP 10

La signature enregistrée dans `MLmodel` est le **contrat d'entrée et de sortie** du modèle :

```
inputs:  montant (double), anciennete (long), freq_24h (long), nuit (long), tous requis
outputs: long
```

Pour l'équipe de l'API :

- **Elle connaît le contrat sans lire le code d'entraînement** : quelles colonnes envoyer, sous quels noms et quels
  types, et ce qu'elle recevra. Elle peut écrire directement son schéma de validation (le modèle Pydantic
  `Transaction` du TP 10).
- **Une requête mal formée est refusée tout de suite, avec un message clair.** À l'étape 7, il manque `nuit` :
  HTTP 400, `SCHEMA_ENFORCEMENT_FAILED`, `Model is missing inputs ['nuit']`. Sans signature, l'erreur serait
  arrivée plus loin dans scikit-learn, avec un message incompréhensible.
- **Elle révèle les incohérences de type.** `montant = 8500`, envoyé comme entier, a été refusé
  (`Can not safely convert int64 to float64`) parce que le modèle a été entraîné sur des montants décimaux. L'API
  doit donc convertir `montant` en `float` avant l'appel. C'est exactement ce que fait le champ `montant: float` du
  modèle Pydantic du TP 10.
- **Elle sert de garde-fou lors d'un changement de modèle.** Si une nouvelle version change de colonnes, comparer
  les signatures montre qu'il faut adapter l'API avant de déplacer l'alias `production`.
