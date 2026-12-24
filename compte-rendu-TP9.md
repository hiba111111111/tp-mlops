# Compte rendu – TP 9 : Docker et Kubernetes

Dossier de travail : `tp-mlops/fraude-api/`. Toutes les mesures ci-dessous ont été rejouées le 24/12/2026 sur ce poste
(Docker Desktop, cluster `kind` « tp-mlops », Kubernetes v1.37.0). Les sorties brutes sont dans
`tp-mlops/fraude-api/traces-tp9.md`.

## Remarque préalable : un modèle qui ne donnait pas 0,8899

À la reprise du TP, l'image `fraude-api:1.0` répondait **0,772** pour Mme Benali au lieu de 0,8899.
Cause : `models/model.pkl` avait été copié depuis le pipeline DVC après l'étape 6 du TP 4
(`n_estimators: 100`, `max_depth: 6`, empreinte `d4bfec01…` dans `dvc.lock`), et non depuis le modèle de référence
(300 arbres, profondeur 12). Aucune erreur, aucun avertissement : la mauvaise réponse est passée inaperçue
(voir question 2).

Correction : le modèle de référence (empreinte `9e93293e…`, le même qu'aux TP 10 et 11) a été remis dans
`models/model.pkl`. Ce modèle a été entraîné avec **scikit-learn 1.6.1** : avec la 1.9.1 de `requirements.txt`,
uvicorn affichait `InconsistentVersionWarning: Trying to unpickle estimator RandomForestClassifier from version 1.6.1
when using version 1.9.1`. `requirements.txt` fixe donc maintenant `scikit-learn==1.6.1`, la version réelle
d'entraînement (comme au TP 10). Après reconstruction : **0,8899**, sans aucun avertissement.

---

## Question 1 – Image ou conteneur ?

- **Image** : un modèle figé (système, Python, bibliothèques, code et modèle). Elle ne change pas.
- **Conteneur** : une copie de l'image **en cours d'exécution**, avec son propre état.

À l'étape 1 :
- l'image `python:3.12-slim` est téléchargée **une seule fois** ;
- chaque `docker run` crée **un nouveau conteneur** à partir de cette image ;
- le conteneur `essai` (lancé sans `--rm`) reste visible dans `docker ps -a` jusqu'au `docker rm`, alors que l'image
  reste dans `docker images`.

**Après une modification de `api/main.py`**, le conteneur ne voit pas le changement, car le code est copié dans
l'image au moment du build. Il faut :
1. reconstruire l'image : `docker build -t fraude-api:1.1 .` ;
2. arrêter et supprimer l'ancien conteneur : `docker stop fraude` puis `docker rm fraude` ;
3. lancer un nouveau conteneur à partir de la nouvelle image : `docker run -d --name fraude -p 8000:8000 fraude-api:1.1`.

Vécu dans ce TP : changer le fichier `models/model.pkl` n'a eu aucun effet sur l'image `fraude-api:1.0` tant qu'elle
n'a pas été reconstruite (elle répondait toujours 0,772).

---

## Question 2 – Pourquoi `==` dans requirements.txt ?

`==` **fige la version exacte** de chaque bibliothèque : l'image construite aujourd'hui, demain ou sur une autre
machine contient exactement les mêmes versions.

Un modèle `.pkl` est un objet Python sérialisé : il ne se relit correctement qu'avec la version de scikit-learn qui
l'a produit. Sans version, `pip` installerait la dernière disponible, et on risquerait :
- un avertissement de version incompatible ;
- une erreur au chargement du modèle ;
- ou, pire, **une autre probabilité que 0,8899 sans aucun message d'erreur**.

Ce TP l'a montré concrètement : notre modèle avait été entraîné en **1.6.1**, et l'image installait la **1.9.1**.
Le service a démarré, mais avec un `InconsistentVersionWarning` dans le journal, et sans garantie que les résultats
restent justes. Le `==` n'est utile que s'il indique **la version réellement utilisée pour l'entraînement** : nous
l'avons donc corrigé en `scikit-learn==1.6.1`.

---

## Question 3 – Durées de reconstruction (étape 9)

Mesures après modification de `api/main.py` (ligne `# modification` ajoutée), sortie `docker build --progress=plain` :

| Dockerfile | Étapes refaites | Durée après modification du code |
|---|---|---|
| Bon ordre | `[3/6] COPY requirements.txt` et `[4/6] RUN pip install` : **CACHED** ; `COPY api/` 1,1 s | **≈ 1,3 s** |
| Mauvais ordre | `[3/4] COPY . .` 0,3 s ; `[4/4] RUN pip install` **105,2 s** ; export de l'image 14,1 s | **≈ 120 s** |

Le premier build du mauvais Dockerfile avait pris le même temps (`pip install` 95,6 s) : avec ce Dockerfile, chaque
modification du code coûte une réinstallation complète, soit **environ 90 fois plus long**.

**Explication :**
- Chaque instruction du Dockerfile crée une **couche**.
- Docker garde ces couches en **cache** et les réutilise si l'instruction et les fichiers qu'elle copie n'ont pas changé.
- Dès qu'une couche change, **toutes les couches suivantes sont refaites**.

- **Bon ordre** : on copie `requirements.txt`, on installe les bibliothèques, *puis* on copie le code. Modifier le code
  ne touche pas la couche du `pip install`, qui reste `CACHED` : seule la copie du code est refaite.
- **Mauvais ordre** : `COPY . .` copie tout (code compris) *avant* le `pip install`. Modifier le code change cette
  couche, donc le `pip install` qui la suit est refait entièrement (téléchargement et installation de scikit-learn,
  pandas, etc.).

**Règle :** mettre en premier ce qui change rarement (les dépendances), en dernier ce qui change souvent (le code).

---

## Question 4 – RUN ou CMD, `--host 0.0.0.0`, EXPOSE

- **RUN** : s'exécute **pendant la construction** de l'image, et son résultat est enregistré dans une couche
  (ex. : `RUN pip install -r requirements.txt`).
- **CMD** : la commande lancée **au démarrage de chaque conteneur** (ex. : `uvicorn api.main:app ...`). Elle n'est pas
  exécutée pendant le build.

- **`--host 0.0.0.0`** : uvicorn écoute sur toutes les interfaces réseau du conteneur. Avec la valeur par défaut
  (`127.0.0.1`), il n'accepterait que les connexions venant **de l'intérieur** du conteneur : ni la machine hôte, ni
  un autre pod ne pourraient le joindre.

- **EXPOSE 8000 ne suffit pas** : c'est une documentation (« ce conteneur écoute sur 8000 »), elle n'ouvre rien. Pour
  joindre le service depuis la machine, il faut publier le port avec **`-p 8000:8000`** dans `docker run` (et, dans
  Kubernetes, un Service et `kubectl port-forward`).

---

## Question 5 – Deployment, Service et étiquette

- **Deployment** : décrit l'état souhaité (« 2 pods de l'image fraude-api:1.0 ») et **le maintient** : il recrée un pod
  supprimé, change leur nombre (`kubectl scale`) et fait les mises à jour progressives.
- **Service** : donne **une adresse unique et stable** (`http://fraude-api`, ici `10.96.250.214:80`) et **répartit les
  requêtes** entre les pods prêts. Mesuré à l'étape 15 : **76 / 75** réponses entre les deux pods.
- **Étiquette `app: fraude-api`** : c'est **le lien** entre les deux. Le Deployment crée des pods qui portent cette
  étiquette ; le Service envoie le trafic aux pods qui la portent.

**Si le selector du Service indiquait `app: fraude`**, aucun pod ne porterait cette étiquette : le Service n'aurait
aucun point de destination (`kubectl get endpoints fraude-api` vide). Les pods tourneraient normalement, en 1/1, mais
**toutes les requêtes vers `http://fraude-api` échoueraient** (connexion refusée). C'est une panne silencieuse :
`kubectl get pods` n'affiche aucune anomalie.

---

## Question 6 – Pourquoi 0/1 puis 1/1 ? Et sans readinessProbe ?

Mesuré à l'étape 13 : `ContainerCreating` à 15:37:01, `0/1 Running` à 15:37:03, puis **1/1 à 15:37:12**, soit environ
**11 s**. `kubectl describe pod` montre `Readiness probe failed: ... connect: connection refused (x2)` pendant ce délai.

- **0/1** : le conteneur a démarré, mais `/health` ne répond pas encore (Python démarre, scikit-learn s'importe, le
  modèle se charge). Le pod **ne reçoit aucune requête**.
- **1/1** : `/health` répond, le pod est **prêt** et le Service lui envoie du trafic.

**Sans readinessProbe, avec la version 2.1 (en panne) :**
- le pod 2.1 serait considéré comme prêt dès le démarrage de son conteneur ;
- le Service lui enverrait des requêtes alors qu'il plante au chargement de `models/modele.pkl` : **des erreurs pour
  les clients** ;
- Kubernetes jugerait la mise à jour en bonne voie et arrêterait les anciens pods 2.0 l'un après l'autre : on pouvait
  aller jusqu'à **un service complètement en panne**.

Avec la sonde (étape 19, mesurée) : le pod 2.1 est resté en `Error` / `CrashLoopBackOff` (2 redémarrages), il n'a
jamais été prêt, la mise à jour s'est bloquée (`timed out waiting for the condition`), et le client a reçu
**352 réponses, toutes en v2.0, 0 erreur**. `kubectl rollout undo` a ensuite remis la 2.0.

---

## Question 7 – Erreurs pendant la mise à jour et rôle de preStop

| Mise à jour 1.0 → 2.0 sous charge (client de 40 s) | Requêtes réussies | Erreurs |
|---|---|---|
| Avec `preStop: sleep 5` (étape 18) | **598** (152 + 210 + 162 + 74) | **0** |
| Sans `preStop` (essai facultatif, 2.0 → 1.0) | **246** (123 + 91 + 32) | **7** (toutes dans la même tranche de 2 s, à l'arrêt d'un pod) |

Pendant l'étape 18, v1.0 et v2.0 ont répondu ensemble pendant environ 13 s (de 15:39:15 à 15:39:28), puis seule la
v2.0 a répondu.

**Rôle de `preStop: sleep 5` :**
Quand Kubernetes arrête un pod, deux choses se passent en parallèle : le pod est retiré des destinations du Service, et
le conteneur reçoit le signal d'arrêt. Le retrait n'est pas instantané : pendant une fraction de seconde, des requêtes
sont encore envoyées vers un pod qui s'éteint, d'où les 7 erreurs de l'essai. La pause de 5 s est exécutée **avant** le
signal d'arrêt : le pod continue de répondre le temps que le Service cesse de lui envoyer du trafic et que les
requêtes en cours se terminent. Résultat mesuré : 0 erreur.

---

## Question 8 – Tableau avantage / mesure obtenue

| Avantage | Mesure obtenue |
|---|---|
| **Cohérence** | Probabilité **0,8899** pour Mme Benali sur le poste (modèle de référence des TP 10 et 11), dans **Docker** (`fraude-api:1.0`, port 8095) et dans **Kubernetes** (`kubectl port-forward`, pod `fraude-api-7b597b698c-pm474`). À l'inverse, l'ancienne image donnait 0,772 : la cohérence dépend de l'image, pas de la machine. |
| **Portabilité** | Image enregistrée dans un fichier `.tar` de **152 Mo** (696 Mo une fois chargée), supprimée (`docker rmi`) puis rechargée (`docker load`) : **même ID** avant et après (`7aba2d50e2ea`). C'est ce que fait `kind load` pour envoyer l'image au cluster. |
| **Évolutivité** | Répartition par le Service : **76 / 75** réponses sur 2 pods (étape 15), puis **24 / 22 / 24 / 19** sur 4 pods (étape 16). Passage de 2 à 4 pods prêts en **13 s**. Pod supprimé **recréé automatiquement** et prêt en **12 s** (étape 17), sans intervention. **0 erreur** côté client pendant ces trois étapes. |

---

## Traces à joindre

Les sorties complètes sont dans `tp-mlops/fraude-api/traces-tp9.md` :

- [x] Réponse 0,8899 dans Docker (étape 7)
- [x] Réponse 0,8899 dans Kubernetes (étape 14)
- [x] `kubectl get pods` avant et après suppression d'un pod (étape 17)
- [x] Sortie du client pendant la mise à jour (étape 18)
- [x] Sortie du client pendant la version en panne (étape 19)
- [x] Les deux durées de reconstruction (étape 9)
