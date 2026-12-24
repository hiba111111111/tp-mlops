# Compte rendu – TP 4 : Versionner les données avec DVC

Traces utilisées : `.dvc/config` (stockage `local` = `C:\dvcstore`), `data/transactions.csv.dvc`, `dvc.yaml`,
`dvc.lock`, `params.yaml`, `reports/metrics.json`, les tags Git `v1` et `v2`, le contenu de `C:\dvcstore`
(commits `93627c7` « configuration dvc remote » et `eb2a933` « entraînement avec 100 estimateurs (f1=0.8306) »).

## Ce que montre le dépôt

- **Pipeline DVC** : `dvc.yaml` décrit les trois étapes (`preparer`, `entrainer`, `evaluer`). `dvc.lock` contient les
  empreintes de chaque entrée et sortie, et les paramètres réellement utilisés (`max_depth: 6`,
  `n_estimators: 100`). `reports/metrics.json` donne **F1 = 0.8306** (précision 0.9035, rappel 0.7687) : c'est
  exactement la valeur attendue à l'étape 6 après le passage de `max_depth` à 6.
- **Stockage DVC** : `C:\dvcstore` contient 5 objets : le CSV (`cf9f6f86…`, 85 902 octets), le dossier
  `data/prepare` (`b524f0ee….dir` avec `train.csv` et `test.csv`) et le modèle (`d4bfec01…`, 840 105 octets).
- **À compléter (étapes 1, 3, 4 et 7)** : les tags `v1` et `v2` pointent **tous deux sur le même commit** (`b4800d7`),
  avec le même pointeur `md5: cf9f6f86…`. La version 2 des données (montants × 1,3) n'a donc pas été commitée, et le
  stockage ne contient qu'une seule version du CSV. Le gros fichier de l'étape 1 n'apparaît pas dans l'historique
  (dépôt `.git` de 15 Mo), et aucune expérience `dvc exp` n'a été conservée. Les réponses 1 et 3 s'appuient donc sur
  les résultats attendus du sujet pour ces étapes.

---

## 1. Pourquoi la taille du dépôt `.git` ne redescend-elle pas après suppression du gros fichier ?

Parce que Git **ne supprime jamais un fichier déjà commité** : `git rm` puis un nouveau commit enlèvent le fichier du
**répertoire de travail** et de la **dernière version**, mais le commit précédent existe toujours, et il référence le
contenu du fichier. Ce contenu reste stocké dans `.git/objects`, compressé, pour que l'on puisse revenir à ce commit
(`git checkout`). Dans le sujet : `gros.csv` pèse 32 Mo, le dépôt passe à 35 Mo et y reste après la suppression.

Conséquence : chaque collègue qui clone le dépôt télécharge ce fichier, pour toujours. Seule une réécriture de
l'historique (`git filter-repo`, puis `push --force`) le ferait disparaître, ce qui casse les clones de toute l'équipe.
D'où la règle : **les gros fichiers ne doivent jamais entrer dans Git**. Ils vont dans DVC dès le départ.

## 2. Que contient le fichier `.dvc`, et où se trouvent réellement les données ?

Notre `data/transactions.csv.dvc` (102 octets) :

```
outs:
- md5: cf9f6f86c141e7df32c61715c493483f
  size: 85902
  hash: md5
  path: transactions.csv
```

Il ne contient **que des métadonnées** : l'empreinte md5 du contenu, sa taille, l'algorithme d'empreinte et le chemin.
C'est ce petit fichier que Git versionne.

Les données se trouvent :
1. dans le **répertoire de travail** (`data/transactions.csv`, ignoré par Git grâce à `data/.gitignore`) ;
2. dans le **cache local** `.dvc/cache/files/md5/cf/9f6f86…` ;
3. dans le **stockage distant** après `dvc push` : chez nous `C:\dvcstore\files\md5\cf\9f6f86c141e7df32c61715c493483f`
   (85 902 octets, vérifié). Les deux premiers caractères de l'empreinte forment le nom du sous-dossier.

C'est l'empreinte qui fait le lien : `dvc pull` ou `dvc checkout` lisent le md5 dans le `.dvc` et vont chercher le
fichier correspondant dans le cache ou le stockage.

## 3. Un collègue lance `git checkout v1` mais oublie `dvc checkout`. Que risque-t-il concrètement ?

Git restaure le **code** et le **pointeur** `.dvc` de la version 1, mais **pas le contenu** du CSV : le fichier
`data/transactions.csv` reste celui de la version courante (v2, montants × 1,3). Le collègue a donc le code v1 avec
les données v2, un couple qui n'a jamais existé. Concrètement :
- s'il réentraîne, il obtient un modèle différent de celui de la v1 en croyant le reproduire. Les montants sont
  30 % plus élevés, le modèle apprend d'autres seuils, et le F1 ne correspond pas à celui enregistré dans MLflow
  pour la v1 ;
- s'il compare les données (`Get-Content data/transactions.csv -TotalCount 2`), il lit `441.14` au lieu de
  `339.34` sans s'en apercevoir s'il ne vérifie pas ;
- il n'y a **aucune erreur** : seul `dvc status` signale que le fichier ne correspond plus au pointeur
  (`modified: data/transactions.csv`).

Le TP 9 a montré ce type de piège en vrai : un modèle produit avec d'autres réglages que ceux attendus donnait 0,772 au
lieu de 0,8899, sans aucun message. D'où la règle : `git checkout` et `dvc checkout` vont **toujours par paire**
(ou un hook Git `post-checkout` qui lance `dvc checkout` automatiquement).

## 4. Vous modifiez uniquement `max_depth`. Pourquoi l'étape de préparation n'est-elle pas rejouée ?

Parce que DVC ne rejoue une étape que si **l'une de ses dépendances déclarées a changé**. Il compare les empreintes
actuelles avec celles enregistrées dans `dvc.lock` :
- `preparer` dépend de `src/preparer.py`, `data/transactions.csv` et du paramètre `preparation.test_size`. Aucun
  n'a changé : `Stage 'preparer' didn't change, skipping`, et `data/prepare` (empreinte `b524f0ee….dir`) est réutilisé
  depuis le cache ;
- `entrainer` déclare `entrainement.max_depth` dans ses `params` : il est rejoué ;
- `evaluer` dépend de `models/model.pkl`, qui vient de changer : il est rejoué aussi, en cascade.

C'est ce qu'enregistre notre `dvc.lock` : seuls les paramètres `max_depth: 6` et `n_estimators: 100` de `entrainer` ont
changé, le modèle a une nouvelle empreinte (`d4bfec01…`), et `metrics.json` donne F1 = 0,8306, alors que la
préparation garde la même empreinte. Sur un gros jeu de données, c'est autant de temps gagné (TP 2, question 5).

## 5. DVC et MLflow se recouvrent-ils ? Ce que chacun apporte, et pourquoi utiliser les deux

Ils se recouvrent un peu (tous deux peuvent stocker des fichiers et des métriques), mais leurs rôles sont différents :

| | DVC | MLflow |
|---|---|---|
| Unité de travail | les **fichiers** (données, modèle) et le **pipeline** | les **exécutions** (runs) et les **modèles** |
| Versionne | les données et les sorties, liées aux **commits Git** (`.dvc`, `dvc.lock`) | paramètres, métriques, artefacts et environnement de chaque exécution |
| Apporte | reproductibilité (`git checkout` + `dvc checkout`), partage (`dvc push` / `pull`), cache et ré-exécution ciblée (`dvc repro`) | comparaison visuelle des exécutions, registre avec versions et alias, service HTTP (`mlflow models serve`) |
| Question à laquelle il répond | « avec **quelles données** et **quel code** ce résultat a-t-il été obtenu ? » | « **quel essai** a été le meilleur, et **quel modèle** est en production ? » |

On utilise les deux parce qu'aucun ne couvre seul toute la chaîne. DVC ne sait pas comparer des dizaines d'essais
dans une interface, ni servir un modèle par alias. MLflow ne versionne pas un jeu de données de façon liée à Git, et
ne sait pas ne rejouer que les étapes nécessaires. Le lien se fait par les **tags** de l'exécution MLflow (commit Git
et empreinte DVC des données, TP 3, question 4) : depuis un modèle du registre, on retrouve son exécution, puis son
commit, puis ses données exactes.
