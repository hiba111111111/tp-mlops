# TP 11 - Projet fraude : modele + API REST + applications web et mobile

> Sur ce poste, l'API ecoute sur le port **8001** (le port 8000 est pris par un autre projet)
> et le site Flask sur le port **5001** (5000 est pris). Commandes pour Windows / PowerShell,
> environnement `tp-mlops\.venv` active. Windows bloque `uvicorn.exe`, `pip.exe`, `flask.exe` :
> on passe toujours par `python -m ...`.

## API (dossier api/, port 8001)
    cd api
    python -m uvicorn api.main:app --host 0.0.0.0 --port 8001 --env-file .env
ou dans un conteneur (le port 8000 du conteneur est publie sur le port 8001 du poste) :
    docker build -t fraude-api:tp11 api
    docker run -d --name fraude-tp11 -p 8001:8000 --env-file api/.env fraude-api:tp11
Le fichier api/.env (non commite) contient API_KEY et ORIGINES_WEB : les pages web
autorisees a appeler l'API, separees par des virgules (8081 Expo, 8082 Flutter web).
    API_KEY=cle-app-mobile-tp11
    ORIGINES_WEB=http://localhost:8081,http://localhost:8082
Apres toute modification de .env : redemarrer l'API. Verification : python verifier_cors.py

## Applications web (depuis ce dossier)
    Flask  (modele dans le site) : python -m flask --app web_flask/app run --port 5001
    Django (appelle l'API)       : cd web_django ; python manage.py migrate
                                   python manage.py runserver 8080
    Historique Django            : http://localhost:8080/admin/ (python manage.py createsuperuser)

## Application mobile
Parcours choisi : React Native (app_mobile/)
Adresse et cle de l'API : app_mobile/src/config.js
    React Native : cd app_mobile ; npm install ; npm run web   (port 8081, ou npx expo start + Expo Go)
    Essai de la couche service sans ecran : node --no-warnings essai.mjs
      (le cas 5 a besoin du serveur muet : python muet.py, port 8998)

## Contrat
POST /v1/predict, en-tete X-API-Key
envoi   : {montant, anciennete, freq_24h, nuit}
reponse : {fraude, probabilite, version_modele, id_requete}
codes   : 200 prediction, 401 cle absente ou invalide, 422 donnees invalides, 429 trop de requetes
Test : Mme Benali (1800, 30, 4, 1) -> probabilite 0.8899

## Ports
8001 API   5001 Flask   8080 Django   8081 Expo web   8082 Flutter web   8998 serveur muet
