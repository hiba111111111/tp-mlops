# Compte rendu - TP 10 : Construire, deployer et securiser l'API REST du modele

Dossier de travail : `tp10-api/tp10-api/`. Fil rouge : le dossier de Mme Benali donne bien une probabilite de **0,8899** sur toutes les versions (FastAPI, `main.py`, `main_lent.py`, `main_securisee.py`, conteneur securise).

## Remarques d'environnement (Windows)

- Le port 8000 etait deja occupe par un autre programme : l'API de la partie B a ete servie sur le port **8010**.
- Sous Windows, `localhost` est d'abord resolu en IPv6 (`::1`) alors que uvicorn n'ecoute que sur `127.0.0.1` : chaque nouvelle connexion perdait ~2 s. Les mesures ont donc ete faites avec `http://127.0.0.1:...`.
- `requirements.txt` reprend les versions reellement installees (scikit-learn 1.6.1, fastapi 0.143.0, pandas 3.0.6), pour que `model.pkl` se recharge sans ecart dans l'image Docker.

## Reponses aux questions

**1. Flask 500 contre FastAPI 422.**
FastAPI aide le developpeur de l'application cliente : le code 422 dit « c'est votre requete qui est fausse » (et non le serveur), et le corps JSON indique precisement le champ fautif (`loc: ["body","montant"]`), le type d'erreur (`float_parsing`) et la valeur recue (`abc`). Flask renvoie 500, qui fait croire a une panne du serveur, avec une page HTML generique : le client ne sait ni quel champ corriger, ni meme que l'erreur vient de lui.

**2. 404, 405 et 422 (etape 4).**
- **404 Not Found** : l'adresse n'existe pas (`/predict` a ete remplacee par `/v1/predict`).
- **405 Method Not Allowed** : l'adresse existe, mais pas avec cette methode (GET sur une route qui n'accepte que POST).
- **422 Unprocessable Content** : bonne adresse et bonne methode, mais le corps ne respecte pas le schema `Transaction` (montant negatif, champ inconnu `pays`...).

**3. Mediane modele charge une fois / recharge a chaque appel.**
Mesures (200 requetes, 1 client) : **89,1 ms** contre **223,4 ms**, soit un rapport d'environ **2,5**. Les 5 tests passent quand meme avec `main_lent.py`, car ils ne verifient que la *justesse* (codes HTTP, probabilite 0,8899), qui est identique : seul le *temps* change. Il aurait fallu un **test de performance / de charge** (par exemple une assertion sur la latence mediane ou p95 avec `charge.py`, ou un test qui verifie que `joblib.load` n'est appele qu'une fois).

**4. Debits avec 1 et 2 processus (400 requetes, 20 clients).**
1 processus : **10 req/s** (mediane 1970 ms) ; 2 processus : **16 req/s** (mediane 1158 ms). Avec `--workers 2`, la limite de 60 requetes/minute **n'est plus respectee exactement** : le compteur `appels` est un dictionnaire en memoire, propre a chaque processus. Chaque worker compte separement, donc un client peut obtenir jusqu'a 2 x 60 = 120 reponses par minute selon la repartition des connexions. Il faut un compteur partage (Redis) ou une passerelle devant l'API.

**5. Une cle longue en HTTP ?**
Non. L'espion lit l'en-tete `X-API-Key` en clair, quelle que soit sa longueur : une cle de 43 caracteres aleatoires est volee au premier appel, exactement comme `admin`. Il faut toujours **combiner une cle forte ET le chiffrement HTTPS** (la cle empeche de deviner, HTTPS empeche d'intercepter).

**6. Les 401 ne sont pas comptes par `limiter_debit`.**
Protection proposee : limiter **aussi les echecs d'authentification, par adresse IP** (et non par cle, puisque la cle est justement inconnue). Par exemple : compter les 401 par IP dans une fenetre glissante, bloquer temporairement l'IP au-dela de N echecs (5-10 par minute) avec un delai croissant, et lever une alerte. En production : regle de limitation sur la passerelle/WAF (Nginx `limit_req`, API Gateway) avec un stockage partage (Redis), voire fail2ban.

**7. `.env` dans `.gitignore` et `.dockerignore`.**
Ce sont deux chemins de fuite differents : `.gitignore` empeche la cle de partir dans le depot Git (historique, GitHub, copies des collegues) ; `.dockerignore` empeche `COPY` de l'embarquer dans l'image, qui sera poussee dans un registre et copiee sur d'autres machines. En production, la cle vient d'un **coffre a secrets** (HashiCorp Vault, AWS Secrets Manager, Azure Key Vault, secrets Kubernetes) et est injectee au lancement comme variable d'environnement, jamais ecrite dans le code ni dans l'image.

**8. Pourquoi une probabilite pour `nuit = 7` est plus dangereuse qu'une erreur 500.**
Une erreur 500 se voit : le client sait que la requete a echoue, et l'equipe est alertee. Une reponse 200 avec une probabilite plausible (0,8899) est une **erreur silencieuse** : le modele n'a jamais vu `nuit = 7`, le resultat n'a aucun sens, mais il est accepte et utilise pour une decision (bloquer ou valider un paiement), sans que personne ne s'en apercoive. Cela ouvre aussi la porte a la manipulation du modele par des entrees hors domaine.

**9. Pratiques assurees par le code ou par le deploiement.**
- **Par le code de l'API** : 2 cle d'API (`APIKeyHeader`, `compare_digest`), 4 validation (schema `Transaction`), 5 limite de debit (`limiter_debit`), 6 erreurs discretes (`debug=False`, 422 propres), 8 journal sans donnees personnelles.
- **Par le deploiement** : 1 HTTPS (certificat sur uvicorn, ou plutot Nginx/passerelle en production), 3 secrets (`.env`, `--env-file`, coffre a secrets, `.dockerignore`), 7 conteneur sans privileges (`USER app` dans le Dockerfile).
- Les pratiques 3 et 5 sont mixtes : le code lit la cle dans l'environnement, mais c'est le deploiement qui la fournit ; la limite est codee, mais en production elle doit etre tenue par une passerelle ou Redis (cf. question 4).
