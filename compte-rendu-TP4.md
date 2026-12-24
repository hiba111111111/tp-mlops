# Compte rendu – TP 4 : Versionner les données avec DVC

TP refait de bout en bout le 2026-12-24 dans un dépôt Git et DVC isolé, `MLOPS/tp4_dvc`. Ce dépôt n'affecte pas les
autres TP, qui continuent d'utiliser les données v1. Le projet en contient une copie dans `tp4/` :

| Livrable | Fichier |
|---|---|
| Dépôt avec `dvc.yaml`, `params.yaml`, `dvc.lock`, fichiers `.dvc` | `tp4/` |
| Historique Git complet (tags v1, v2, v3 et les 3 expériences) | `tp4/traces/tp4_dvc.bundle` (se clone avec `git clone tp4_dvc.bundle`) |
| Sortie des deux `dvc repro` consécutifs | `tp4/traces/etape5-pipeline.txt`, `tp4/traces/etape6-cache.txt` |
| Tableau `dvc exp show` | `tp4/traces/etape7-experiences.txt` |
| Clone + `dvc pull`, empreintes identiques | `tp4/traces/etape8-clone-collegue.txt` |
| Autres traces | `etape1-gros-fichier.txt` à `etape4-retour-arriere.txt`, `historique-git-dvc.txt` |

Stockage distant : `C:\dvcstore`, qui contient maintenant les deux versions du CSV, `data/prepare` et les modèles.
Sur ce poste, `dvc.exe` est bloqué par la politique de contrôle des applications de Windows (code retour 1, sans
message). Toutes les commandes `dvc` ont donc été lancées par `python -m dvc`, qui fonctionne à l'identique.

## Résultats obtenus

| Étape | Résultat mesuré | Attendu (sujet) |
|---|---|---|
| 1. Gros fichier | `gros.csv` 2 000 000 lignes, **32,8 Mo** ; `.git` 0,1 → **13,2 Mo** après le commit, et **13,2 Mo** après `git reset --hard` et la suppression | 32 Mo ; 35 Mo puis 35 Mo |
| 2. `dvc add` (v1) | pointeur `md5: cf9f6f86…`, `size: 85902`, **102 octets** ; tag `v1` = `165f74f` | pointeur de ~97 octets |
| 3. Données v2 | `dvc status` : `modified: data\transactions.csv` ; nouveau `md5: 21e20379…`, `size: 86374` ; tag `v2` = `d46f9cc` ; `1 file pushed` | idem |
| 4. Retour arrière | v1 : `493.42,4,3,0,0` ; v2 : `641.45,4,3,0,0` (493,42 × 1,3 = 641,45) | 339.34 / 441.14 (autre tirage du générateur) |
| 5. Premier `dvc repro` | les 3 étapes tournent, `dvc.lock` est créé ; F1 = 0.8626 (`max_depth` 12) ; `dvc dag` relie les étapes | idem |
| 6. Cache | 2ᵉ `dvc repro` : les 3 étapes `didn't change, skipping`. Après `max_depth` 12 → 6 : `preparer` sauté, `entrainer` et `evaluer` rejoués, **F1 = 0.8306** | F1 0.8306 ✅ |
| 7. `dvc exp` | voir tableau ci-dessous ; **6 commits avant, 6 après** | aucun commit créé ✅ |
| 8. Clone collègue | sans `dvc pull`, `data/` ne contient que `transactions.csv.dvc` ; `dvc pull` : `5 files fetched and 4 files added` ; md5 **identique** (`21e20379…`) ; `dvc repro` chez le collègue : `Data and pipelines are up to date.` | md5 identique ✅ |

Les tags `v1` et `v2` pointent maintenant sur deux commits différents, avec deux pointeurs différents. Dans la
première tentative, ils pointaient tous deux sur `b4800d7`.

**Tableau `dvc exp show --only-changed`** (expériences rattachées au commit `596a51e`, `max_depth` 6) :

| Expérience | n_estimators | max_depth | F1 | Précision | Rappel |
|---|---|---|---|---|---|
| main (référence) | 100 | 6 | 0.8306 | 0.9035 | 0.7687 |
| ready-goos | 100 | 8 | 0.8560 | 0.8943 | 0.8209 |
| **sassy-limb** | 100 | 16 | **0.8615** | 0.8889 | 0.8358 |
| seely-mash | 600 | 20 | 0.8593 | 0.8760 | 0.8433 |

`dvc metrics diff HEAD` (seely-mash face à main) : F1 +0.0287, précision −0.0275, rappel +0.0746. Passer de 100 à 600
arbres et à une profondeur de 20 ne bat pas une simple profondeur de 16.

### Un piège découvert à l'étape 8 : les fins de ligne Windows

Au premier essai du clone, `dvc pull` fonctionnait, mais le `dvc repro` du collègue **rejouait tout le pipeline**.
La cause : ce poste a `core.autocrlf=true`, donc Git écrit les scripts en CRLF au moment du clone.
`src/preparer.py` avait alors le md5 `a1f3f1ee…` au lieu de `577cb322…` (celui de `dvc.lock`), et DVC, qui calcule
l'empreinte sur les octets bruts, a cru le code modifié. Deux corrections ont réglé le problème :

- un `.gitattributes` avec `* text=auto eol=lf`, pour des fins de ligne identiques sur tous les postes ;
- `reports/metrics.json -text`, pour que cette sortie non cachée (`cache: false`) soit restituée octet pour octet.

Le tag `v3` est placé après ces corrections. Le collègue obtient alors `Data and pipelines are up to date.`

---

## 1. Pourquoi la taille du dépôt `.git` ne redescend-elle pas après suppression du gros fichier ?

Parce que Git **ne supprime jamais un fichier déjà commité** : `git rm` puis un nouveau commit enlèvent le fichier du
**répertoire de travail** et de la **dernière version**, mais le commit précédent existe toujours, et il référence le
contenu du fichier. Ce contenu reste stocké dans `.git/objects`, compressé, pour que l'on puisse revenir à ce commit
(`git checkout`). Mesure faite ici : `gros.csv` pèse 32,8 Mo, et `.git` passe de 0,1 à 13,2 Mo. Git compresse ce
fichier très répétitif (le même CSV copié 400 fois), d'où moins que les 35 Mo du sujet. Après `git reset --hard HEAD~1`
et la suppression du fichier, `.git` pèse **toujours 13,2 Mo** : le commit « test: gros fichier » (`ba26885`) reste
accessible par le reflog, et ses objets ne sont pas effacés.

Conséquence : chaque collègue qui clone le dépôt télécharge ce fichier, pour toujours. Seule une réécriture de
l'historique (`git filter-repo`, puis `push --force`) le ferait disparaître, ce qui casse les clones de toute l'équipe.
D'où la règle : **les gros fichiers ne doivent jamais entrer dans Git**. Ils vont dans DVC dès le départ.

## 2. Que contient le fichier `.dvc`, et où se trouvent réellement les données ?

Notre `data/transactions.csv.dvc` au tag `v1` (102 octets) :

```
outs:
- md5: cf9f6f86c141e7df32c61715c493483f
  size: 85902
  hash: md5
  path: transactions.csv
```

Il ne contient **que des métadonnées** : l'empreinte md5 du contenu, sa taille, l'algorithme d'empreinte et le chemin.
C'est ce petit fichier que Git versionne. Au tag `v2`, seules deux lignes changent : `md5: 21e20379…` et
`size: 86374`.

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
les données v2, un couple qui n'a jamais existé. Nous l'avons reproduit (`traces/etape4-retour-arriere.txt`) : après
`git checkout v1` sans `dvc checkout`, la première ligne du CSV reste `641.45,4,3,0,0`, la valeur de la v2, au lieu de
`493.42`. Concrètement :
- s'il réentraîne, il obtient un modèle différent de celui de la v1 en croyant le reproduire. Les montants sont
  30 % plus élevés, le modèle apprend d'autres seuils, et le F1 ne correspond pas à celui enregistré dans MLflow
  pour la v1 ;
- s'il regarde les données, il lit `641.45` au lieu de `493.42`, sans rien remarquer s'il ne vérifie pas ;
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

C'est exactement la sortie obtenue (`traces/etape6-cache.txt`) :

```
Stage 'preparer' didn't change, skipping
Running stage 'entrainer':
Running stage 'evaluer':
evaluation : {'f1': 0.8306, 'precision': 0.9035, 'recall': 0.7687}
```

Seul `max_depth` a changé dans `dvc.lock` ; le modèle a une nouvelle empreinte, et `data/prepare` garde la sienne.
Sur un gros jeu de données, c'est autant de temps gagné (TP 2, question 5). Les expériences `dvc exp run` de
l'étape 7 suivent la même règle : `Stage 'preparer' didn't change, skipping` à chaque fois.

Cette comparaison d'empreintes porte sur les **octets** des fichiers. L'étape 8 l'a montré : il a suffi que Git
réécrive les fins de ligne des scripts pour que DVC rejoue tout chez le collègue.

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
