# Compte rendu - TP 11 : Applications web et mobile pour le modele (Flask, Django, React Native)

Dossier de travail : `tp-mlops/tp11-projet/`. Parcours mobile choisi : **React Native (Expo)**, dossier `app_mobile/`.
Fil rouge : le dossier de Mme Benali (1800 MAD, 30 mois, 4 operations, nuit) donne **0,8899** partout : API uvicorn, site Flask, site Django, couche service, ecran mobile et conteneur.

## Remarques d'environnement (Windows)

- Le port 8000 est occupe par l'API d'un autre projet : l'API du TP est servie sur le port **8001** (conteneur : `-p 8001:8000`). Le port 5000 est occupe par une autre application Flask : le site Flask tourne sur **5001**. Les autres ports sont ceux du sujet (8080, 8081, 8998).
- La strategie de controle d'application de Windows bloque `uvicorn.exe`, `pip.exe`, `flask.exe` : toutes les commandes passent par `python -m uvicorn`, `python -m pip`, `python -m flask`, `python -m django`.
- Le TP 10 de reference est dans `tp10-api/tp10-api/` (son `model.pkl` donne 0,8899).
- Environnement Python : `tp-mlops/.venv` (Django 6.1.4, Flask 3.1.3, FastAPI, scikit-learn).

## Reponses aux questions

**1. Flask version 1 : pourquoi le modele ne proteste pas pour -5 ? Ou verifie-t-on maintenant ?**
Un modele de ML n'est qu'une fonction mathematique : il calcule une sortie pour n'importe quel vecteur de nombres, sans savoir ce qu'est un « montant » ni qu'il ne peut pas etre negatif. -5 est un nombre valide pour lui, il renvoie donc 0,0011 (« Transaction normale »), un verdict absurde. La version 1 ne verifiait que « est-ce un nombre ? ». Les donnees sont maintenant verifiees : dans l'API (schema Pydantic `Transaction`, bornes `gt=0, le=1_000_000`..., reponse 422), dans le site Flask v2 (dictionnaire `BORNES`), dans le formulaire Django (`min_value`/`max_value`, et le navigateur grace aux attributs `min`/`max` du HTML), et indirectement dans l'application mobile, qui transmet le 422 de l'API sous la forme « Donnees saisies invalides. ».

**2. Flask charge `model.pkl`, Django appelle l'API : nouvelle version du modele ?**
Avec Flask, le modele est copie dans le site : chaque application qui l'embarque (site, mobile, guichet) doit recevoir le nouveau fichier, mettre a jour ses verifications et etre redeployee. On risque d'avoir plusieurs versions en service en meme temps. Avec Django, le site ne connait que le contrat de l'API : on deploie la nouvelle version une seule fois, dans l'API, et toutes les applications en profitent sans changement, tant que le contrat (champs envoyes et renvoyes) reste le meme. La version est visible dans la reponse (`version_modele`) et dans l'historique. L'approche Flask evite seulement un appel reseau.

**3. Role des fichiers Django ; que garde la base que le journal de l'API ne garde pas ?**
- `models.py` : la table `Verification` de la base (une ligne par verification) ;
- `forms.py` : les champs du formulaire et leurs bornes, verifies par Django avant tout appel ;
- `views.py` : la fonction executee pour la page (formulaire, appel de l'API avec la cle et un delai de 5 s, enregistrement) ;
- `urls.py` : quelle adresse appelle quelle vue (`/` -> `verifier`, `/admin/` -> administration) ;
- `admin.py` : affiche l'historique dans l'administration (colonnes, filtre « fraude »).
La base du site garde les **donnees metier** de chaque dossier (montant, anciennete, frequence, nuit), avec la date, le verdict et la reference. Le journal de l'API ne garde que l'identifiant, la version, la probabilite et la duree, **sans donnee personnelle**. L'API est un service technique partage dont les journaux sont lus par l'exploitation et conserves longtemps : on y applique la minimisation des donnees (RGPD, loi 09-08). La banque, elle, a besoin de l'historique metier pour ses controles, et son acces est protege par la connexion a l'administration. La reference `id_requete` relie les deux sans dupliquer les donnees.

**4. Pourquoi CORS pour l'application dans le navigateur et pas pour Django ni le telephone ? Une page sur le port 8090 ?**
CORS est une regle **du navigateur**. Une page chargee depuis `http://localhost:8081` qui appelle `http://localhost:8001` fait un appel vers une autre origine (le port est different) : le navigateur envoie d'abord une pre-verification `OPTIONS` et ne laisse passer la reponse que si l'API renvoie `Access-Control-Allow-Origin` pour cette origine. Django appelle l'API de serveur a serveur (bibliotheque `requests`) et l'application native sur un telephone utilise la pile reseau du systeme : il n'y a pas de navigateur, donc pas de controle CORS. Pour une page sur le port 8090, il faut ajouter `http://localhost:8090` a `ORIGINES_WEB` dans `api/.env`, puis **redemarrer l'API** (le fichier n'est lu qu'au demarrage), et verifier avec `verifier_cors.py`. On ne modifie jamais l'application, et on ne met pas `*`.

**5. `localhost` dans l'emulateur, 10.0.2.2 dans Chrome, `kIsWeb`, vrai telephone.**
Dans l'emulateur Android, `localhost` designe **l'emulateur lui-meme** (sa propre machine virtuelle), pas le poste : l'API n'y est pas. Le poste y est joignable a l'adresse speciale `10.0.2.2`, qui n'existe que dans l'emulateur. Dans Chrome, l'application tourne sur le poste : `10.0.2.2` n'y correspond a rien, et l'appel attend jusqu'au delai puis echoue (« Le service ne repond pas »). `kIsWeb` vaut `true` quand l'application Flutter tourne dans un navigateur : `config.dart` choisit alors seul `http://localhost:8000`, et `10.0.2.2` sur l'emulateur. Pour un vrai telephone sur le meme wifi, on met l'adresse IP du poste, ici `http://10.22.57.98:8001`, avec l'API lancee en `--host 0.0.0.0` et le port autorise dans le pare-feu.

**6. Pourquoi tester la couche service avant l'ecran ? Cas 5 sans delai ?**
La couche service contient toute la logique reseau et la traduction des erreurs. La tester seule, sans interface, permet de verifier les cinq situations (succes, 422, 401, API arretee, API muette) en quelques secondes, de facon reproductible et automatisable, et d'obtenir les messages exacts que l'ecran affichera. Si un probleme apparait ensuite dans l'ecran, on sait qu'il vient de l'affichage et pas des appels. Sans delai d'attente, au cas 5, le serveur muet accepte la connexion et ne repond jamais : `fetch` attendrait indefiniment, le bouton resterait grise avec l'indicateur de chargement, et l'utilisateur serait bloque sans message.

**7. Les quatre etats de l'ecran ; pourquoi desactiver le bouton ?**
1. **Saisie** (etat initial) : formulaire rempli, bouton « Verifier » actif ;
2. **Chargement** (`enCours`) : appel en cours, bouton grise avec un indicateur d'activite ;
3. **Resultat** (`resultat`) : verdict, probabilite, version du modele et reference ;
4. **Erreur** (`erreur`) : message clair, l'application reste utilisable.
Le bouton est desactive pendant l'appel pour **eviter les doubles envois** (double clic, impatience) : sans cela, on enverrait plusieurs predictions pour la meme transaction, ce qui consomme le quota (429 au-dela de 60/min), cree des doublons dans les journaux et peut afficher des reponses dans le desordre.

**8. Passage d'uvicorn au conteneur sans modifier les applications : qu'est-ce qui l'a permis ?**
**Le contrat** : les applications ne dependent que de l'adresse (`localhost:8001`), de la route `POST /v1/predict`, de l'en-tete `X-API-Key` et du format JSON d'entree et de sortie. Le conteneur expose exactement le meme contrat sur la meme adresse (`-p 8001:8000`). La configuration (cle, origines CORS) est externalisee dans `.env` et fournie au lancement (`--env-file`), jamais ecrite dans le code ni dans l'image. La facon de deployer l'API est donc un detail interne, invisible pour les clients.

**9. La cle : quand reste-t-elle secrete ? Pour une application grand public ?**
Elle est secrete quand elle reste **sur un serveur** : Django la lit dans `.env`, elle part de serveur a serveur, et le navigateur ne la voit jamais. Dans l'application mobile ou web, elle est ecrite dans le code livre (bundle JavaScript, APK) : n'importe qui peut l'extraire. Elle identifie alors l'application mais ne protege rien. Pour une application grand public, il faut **authentifier l'utilisateur** et non l'application : connexion (OAuth 2 / OpenID Connect) qui delivre un jeton personnel, de courte duree et revocable, verifie par l'API (ou une passerelle). On peut aussi passer par un serveur intermediaire (backend-for-frontend) qui detient la vraie cle, et ajouter une attestation d'application (Play Integrity, App Attest), une limitation de debit par utilisateur et une surveillance.

**10. Android refuse le HTTP en clair : que changer avant de publier ?**
- **Cote API** : la servir en **HTTPS** avec un certificat valide (domaine, Let's Encrypt, ou derriere un reverse proxy ou une passerelle qui termine TLS), et non plus sur `http://IP:port` ; garder la liste CORS explicite ; ne plus l'exposer directement sur le reseau local.
- **Cote application** : remplacer l'adresse de la configuration par `https://api.domaine...`, **retirer** `android:usesCleartextTraffic="true"` du manifeste (garder seulement la permission INTERNET), ne plus embarquer de cle partagee (voir question 9), et signer l'APK de production.
