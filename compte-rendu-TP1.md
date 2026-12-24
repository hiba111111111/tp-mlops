# Compte rendu – TP 1 : Découvrir la boîte à outils MLOps

Traces utilisées : expérimentation MLflow `tp1-decouverte` (base `tp3/mlflow.db`, où le serveur MLflow
des TP 1 à 3 a tourné), modèle enregistré `fraude-tp1`, pointeur `data/transactions.csv.dvc` et script
`run_tp1.ps1` de ce dépôt (commit `bb5ea15`, tag `tp1`).

## Résultats obtenus

Deux séries de cinq exécutions (la seconde lancée par `run_tp1.ps1`), mêmes F1 à chaque fois :

| Exécution | n_estimators | max_depth | F1 test | Durée (2e série) | Taille de `model.pkl` |
|---|---|---|---|---|---|
| rf-100-4 | 100 | 4 | 0.6634 | 17,6 s* | 0,28 Mo |
| rf-200-8 | 200 | 8 | 0.8549 | 5,5 s | 3,43 Mo |
| rf-300-12 | 300 | 12 | 0.8636 | 5,0 s | 8,12 Mo |
| rf-500-16 | 500 | 16 | **0.8669** | 5,8 s | 13,98 Mo |
| rf-600-24 | 600 | 24 | 0.8636 | 6,2 s | 16,80 Mo |

\* la première exécution de chaque série inclut le démarrage (import de MLflow et scikit-learn, connexion au
serveur) : sa durée ne reflète pas le coût du modèle. Dans la 1re série, rf-300-12 a même pris 31,9 s pour la même
raison.

Le gain s'écrase après 300 arbres : +0,0033 de F1 en passant de 300 à 500 arbres, puis une baisse à 600.
Le registre contient `fraude-tp1` version 1, alias `@production`, rechargée par `models:/fraude-tp1@production`
(prédiction `[1]` pour la transaction de 8 500 MAD, client de 3 mois, 9 opérations, nuit).

---

## 1. Différence entre un paramètre et une métrique dans MLflow

- Un **paramètre** est un **réglage d'entrée**, fixé avant l'entraînement, qui ne change pas pendant l'exécution.
  On l'enregistre une fois. Exemple dans nos exécutions : `n_estimators = 500`, `max_depth = 16` (capturés par
  `autolog`), ou `random_state = 42`.
- Une **métrique** est un **résultat mesuré** pendant ou après l'entraînement. C'est un nombre que l'on compare
  entre exécutions, et qui peut être enregistré plusieurs fois (par exemple à chaque époque). Exemple :
  `f1_test = 0.8669` pour rf-500-16, ou `training_f1_score` calculé par `autolog`.

Autrement dit, le paramètre décrit **ce qu'on a essayé**, la métrique dit **ce que ça a donné**. C'est pour cela que
l'écran Compare met les paramètres en abscisse et les métriques en ordonnée.

## 2. Deux exécutions au F1 très proche mais aux durées très différentes : laquelle promouvoir ?

On promeut **la plus rapide et la plus légère**, sauf si l'écart de F1 est significatif.

Nos chiffres : rf-300-12 (F1 0.8636, 5,0 s, 8,1 Mo) contre rf-500-16 (F1 0.8669, 5,8 s, 14,0 Mo) et rf-600-24
(F1 0.8636, 6,2 s, 16,8 Mo).
- L'écart de 0,0033 entre rf-300-12 et rf-500-16 porte sur un jeu de test de 1 250 lignes, qui ne contient que
  134 fraudes : il correspond à environ une transaction classée différemment. Il est inférieur au bruit d'un autre
  découpage (au TP 2, la stratification seule a fait varier le F1 de 0,08).
- En production, le coût est permanent : plus d'arbres, c'est plus de temps de prédiction à chaque paiement, plus de
  mémoire et une image plus lourde (le modèle de 600 arbres pèse deux fois celui de 300).

Je promeus donc **rf-300-12**. Remarque honnête sur notre registre : la version 1 de `fraude-tp1` vient de
**rf-600-24** (run `783f34d4`), c'est-à-dire du F1 de rf-300-12 avec le double de taille et de durée. C'est le moins
bon choix des trois. Il aurait fallu enregistrer rf-300-12 (ou rf-500-16 si l'on retient strictement le meilleur F1).

## 3. À quoi sert l'alias `production` plutôt que le numéro de version ?

Le service d'inférence charge `models:/fraude-tp1@production` : il ne connaît ni le chemin du fichier, ni le
numéro de version.
- **Changer le modèle servi ne demande aucune modification du code** : on déplace l'alias vers une autre version
  dans le registre, puis on recharge le service. Avec un numéro écrit dans le code (`models:/fraude-tp1/1`), chaque
  nouvelle version obligerait à modifier, relire, retester et redéployer le service.
- **Retour arrière immédiat** : si la nouvelle version se comporte mal, on remet l'alias sur l'ancienne version.
- **Traçabilité** : le registre indique à tout moment quelle version est « la production », et qui l'a promue.

Dans notre cas, c'est justement l'alias qui permettrait de corriger le mauvais choix décrit à la question 2 :
enregistrer rf-300-12 en version 2, puis déplacer `@production` dessus, sans toucher au code du service.

## 4. Que contient exactement le fichier `.dvc`, et pourquoi Git ne doit-il pas suivre le CSV ?

Notre `data/transactions.csv.dvc` fait **102 octets** :

```
outs:
- md5: cf9f6f86c141e7df32c61715c493483f
  size: 85902
  hash: md5
  path: transactions.csv
```

Il contient l'**empreinte md5** du contenu, sa **taille** en octets (85 902), l'**algorithme** d'empreinte et le
**chemin** du fichier. Il ne contient aucune donnée : c'est un pointeur. Le contenu lui-même est rangé dans le cache
DVC (`.dvc/cache`) puis dans le stockage distant (`C:\dvcstore\files\md5\cf\9f6f86…`), et `data/.gitignore`
empêche Git de voir le CSV.

Git ne doit pas suivre le CSV parce que :
- Git garde **toutes les versions de tous les fichiers pour toujours** : un jeu de données de plusieurs centaines de
  Mo, modifié à chaque collecte, ferait grossir le dépôt sans limite. Chaque clone téléchargerait tout l'historique
  (mesuré au TP 4 : le dépôt ne redescend pas après suppression d'un gros fichier) ;
- Git est fait pour comparer du texte ligne à ligne, pas pour stocker de gros fichiers ;
- avec le pointeur, Git versionne quand même **quelle version des données** va avec quel commit du code :
  `git checkout` puis `dvc checkout` restaurent un couple code et données cohérent.

## 5. Deux informations à journaliser en plus pour qu'une exécution soit vraiment reproductible

Nos exécutions `tp1-decouverte` contiennent les paramètres, les métriques et le modèle, mais pas :
1. **Le commit Git du code** (`git rev-parse HEAD`) : sans lui, on ne sait pas quelle version de `src/train.py` a
   produit le modèle. Au TP 3, ce tag a d'ailleurs été enregistré avec un message d'erreur (`'git' n'est pas reconnu…`)
   car Git n'était pas dans le PATH de la fenêtre PowerShell : il faut vérifier sa valeur, pas seulement le journaliser.
2. **La version exacte des données** : l'empreinte md5 du CSV (`cf9f6f86…`), ou le tag DVC correspondant. Le même
   script sur un autre fichier `transactions.csv` donne un autre modèle. C'est ce qui s'est produit au TP 3, fait sur
   un autre jeu de 10 000 lignes (F1 0,2581 au lieu de 0,8549).

On peut ajouter aussi les **versions des bibliothèques** (scikit-learn 1.6.1 sur ce poste, contre 1.9.1 attendue par
le sujet : cette différence a causé un avertissement au TP 9) et la **graine** de toutes les sources d'aléa
(`random_state` du découpage et du modèle).
