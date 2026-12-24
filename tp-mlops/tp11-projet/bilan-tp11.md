# TP 11 - Bilan
Parcours mobile : **React Native** (app_mobile/)     Appareil : **navigateur** (Expo web, port 8081, format telephone 390 x 844)

Adaptations du poste : API sur le port **8001** (8000 occupe par un autre projet), conteneur publie en `-p 8001:8000`,
site Flask sur **5001** (5000 occupe). Toutes les commandes Python passent par `python -m ...` (executables bloques par Windows).

## Contrat (etape 3)
| Champ envoye | Type  | Bornes                    |   | Champ renvoye  | Type  |
|--------------|-------|---------------------------|---|----------------|-------|
| montant      | float | > 0 et <= 1 000 000 (MAD) |   | fraude         | bool  |
| anciennete   | int   | 0 a 600 (mois)            |   | probabilite    | float |
| freq_24h     | int   | 0 a 500                   |   | version_modele | str   |
| nuit         | int   | 0 ou 1                    |   | id_requete     | str   |

Tout champ inconnu est refuse (`extra="forbid"`). Cle dans l'en-tete `X-API-Key`.
Codes : **200** prediction ; **401** cle absente ou invalide ; **422** donnees invalides ; **429** plus de 60 requetes/minute par cle.
(`/docs` n'affiche que 200 et 422 : 401 et 429 viennent des dependances `verifier_cle` et `limiter_debit`.)

Adresse du poste (Wi-Fi) : **10.22.57.98** -> l'API y repond (journal : `10.22.57.98:60186 - "GET / HTTP/1.1"`).
| L'application tourne...                 | Adresse de l'API          |
|-----------------------------------------|---------------------------|
| Site Flask ou Django (sur le poste)     | http://localhost:8001     |
| Navigateur du poste (Expo web 8081)     | http://localhost:8001     |
| Emulateur Android                       | http://10.0.2.2:8001      |
| Telephone reel, meme wifi (Expo Go)     | http://10.22.57.98:8001   |

## Flask et Django (etapes 4 a 9)
| Test                      | Flask v1                                  | Flask v2                      | Django                                                      |
|---------------------------|-------------------------------------------|-------------------------------|-------------------------------------------------------------|
| Mme Benali                | Fraude probable : probabilite 0.8899      | Fraude probable : 0.8899      | Fraude probable : 0,8899 - modele 1.0.0, reference 01ce89ea |
| montant = -5              | Transaction normale : probabilite 0.0011  | Valeur hors bornes : montant  | Assurez-vous que cette valeur est superieure ou egale a 0.01. |
| montant = abc             | Tous les champs doivent etre des nombres. | (idem)                        | (refuse par le navigateur : champ numerique)                |
| API arretee               | (sans objet : le modele est dans le site) |                               | Service de prediction indisponible, reessayez plus tard.    |

Autres dossiers Django : (250, 84, 1, jour) -> Transaction normale : 0,0 (ref. e0696b78) ;
(12000, 2, 15, nuit) -> Fraude probable : 1,0 (ref. 697d765a).

Historique (administration Django, table Verification) :
| Date             | Montant | Anciennete | Freq 24h | Nuit | Probabilite | Fraude | Id requete |
|------------------|---------|------------|----------|------|-------------|--------|------------|
| 04/12/2026 12:23 | 12000   | 2          | 15       | oui  | 1,0         | oui    | e0b38ed3   |
| 04/12/2026 12:23 | 250     | 84         | 1        | non  | 0,0         | non    | b6e6bd6a   |
| 04/12/2026 12:23 | 1800    | 30         | 4        | oui  | 0,8899      | oui    | 6bec0f43   |
| 04/12/2026 12:07 | 12000   | 2          | 15       | oui  | 1,0         | oui    | 697d765a   |
| 04/12/2026 12:07 | 250     | 84         | 1        | non  | 0,0         | non    | e0696b78   |
| 04/12/2026 12:07 | 1800    | 30         | 4        | oui  | 0,8899      | oui    | 01ce89ea   |
(12:07 : API uvicorn ; 12:23 : API en conteneur, site Django inchange.) Les tests -5 n'apparaissent
ni dans l'historique ni dans le journal de l'API : Django les refuse sans appeler l'API.

Captures des sites web (rejouees le 24/12/2026, API dans le conteneur `fraude-tp11`, port 8001) :
| Capture                         | Site       | Resultat affiche                                                     |
|---------------------------------|------------|----------------------------------------------------------------------|
| flask-1-benali.png              | Flask v2   | Fraude probable : probabilite 0.8899                                 |
| flask-2-montant-5-v1.png        | Flask v1   | Transaction normale : probabilite 0.0011 (verdict absurde)           |
| flask-3-montant-5-v2.png        | Flask v2   | Valeur hors bornes : montant                                         |
| flask-4-montant-abc.png         | Flask v2   | Tous les champs doivent etre des nombres.                            |
| django-1-benali.png             | Django     | Fraude probable : 0,8899 - modele 1.0.0, reference f208bb46          |
| django-2-montant-5.png          | Django     | Assurez-vous que cette valeur est superieure ou egale a 0.01.        |
| django-3-250-jour.png           | Django     | Transaction normale : 0,0 - reference a1cfb0c2                       |
| django-4-12000-nuit.png         | Django     | Fraude probable : 1,0 - reference 64e5a8ec                           |
| django-5-api-arretee.png        | Django     | Service de prediction indisponible, reessayez plus tard.             |
| django-6-admin-historique.png   | Django     | administration : 9 verifications, dont f208bb46, a1cfb0c2, 64e5a8ec  |

Journal de l'API pour ces essais (`docker logs fraude-tp11`) : `prediction id=f208bb46 ... proba=0.8899`,
`id=a1cfb0c2 ... proba=0.0000`, `id=64e5a8ec ... proba=1.0000` ; aucune ligne pour le test -5.

## Couche service sans ecran (etape 12, `node --no-warnings essai.mjs`)
| Cas                 | Message                                                         | Duree   |
|---------------------|-----------------------------------------------------------------|---------|
| 1. dossier Benali   | fraude=true probabilite=0.8899 version=1.0.0 ref=9d59dd6f       | 187 ms  |
| 2. montant = -5     | Donnees saisies invalides.                                      | 38 ms   |
| 3. mauvaise cle     | Application non autorisee.                                      | 8 ms    |
| 4. API arretee      | Pas de connexion au service.                                    | 9 ms    |
| 5. API muette (3 s) | Le service ne repond pas, reessayez.                            | 3021 ms |

## Ecran a quatre etats (etapes 13 et 14) - captures dans captures/
| Etat            | Capture                | Contenu                                                    |
|-----------------|------------------------|------------------------------------------------------------|
| 1. saisie       | etat1-initial.png      | formulaire prerempli (Mme Benali), bouton Verifier actif   |
| 2. chargement   | etat2-chargement.png   | bouton grise + indicateur d'activite (latence simulee 3 s) |
| 3. resultat     | etat3-benali.png       | Fraude probable, 0.8899, modele 1.0.0 - ref. 3d288938      |
| 4. erreur       | etat4-montant-5.png    | Donnees saisies invalides.                                 |

## Plan de tests (etape 17) - API dans le conteneur fraude-tp11
| # | Test                  | Message attendu                         | Obtenu                                                                                          | Capture                  |
|---|-----------------------|-----------------------------------------|-------------------------------------------------------------------------------------------------|--------------------------|
| 1 | Mme Benali            | verdict, 0.8899, version, reference     | Fraude probable, 0.8899, modele 1.0.0 - ref. b9e0f284                                           | t1-conteneur-benali.png  |
| 2 | montant = -5          | Donnees saisies invalides.              | Donnees saisies invalides.                                                                      | t2-montant-5.png         |
| 3 | mauvaise cle          | Application non autorisee.              | Application non autorisee. (journal : POST /v1/predict 401)                                     | t3-mauvaise-cle.png      |
| 4 | conteneur arrete      | Pas de connexion / Service indisponible | application : Pas de connexion au service. ; Django : Service de prediction indisponible, reessayez plus tard. | t4-conteneur-arrete.png |
| 5 | API muette            | Le service ne repond pas, reessayez.    | Le service ne repond pas, reessayez. (apres le delai de 8 s)                                    | t5-api-muette.png        |
| 6 | sans CORS (web)       | Pas de connexion au service.            | Pas de connexion au service. + console : "blocked by CORS policy: Response to preflight request doesn't pass access control check" ; docker logs : `origines web autorisees (CORS) : AUCUNE`, `OPTIONS /v1/predict 400` | t6-sans-cors.png |
| 7 | Django, montant -5    | refuse, aucune ligne dans le journal    | Assurez-vous que cette valeur est superieure ou egale a 0.01. ; aucune ligne prediction         | -                        |
| 8 | mode avion (tel.)     | Pas de connexion au service.            | non joue : application testee dans le navigateur du poste (pas de telephone)                    | -                        |

Aucun test ne produit d'ecran blanc, de trace technique ou de bouton bloque.

Observation (test 6) : rejoue juste apres un appel reussi, le navigateur n'a PAS envoye de pre-verification :
la reponse OPTIONS precedente etait en cache (`Access-Control-Max-Age: 600` de CORSMiddleware). Le POST est
parti directement, l'API a calcule la prediction (journal : `prediction id=875ff348 ... 200 OK`) mais le
navigateur a bloque la lecture de la reponse. CORS protege donc la page, pas l'API : l'API doit toujours
verifier la cle et les donnees elle-meme. Avec un navigateur neuf, on retrouve le resultat du sujet (OPTIONS 400).

## Trace (etape 16)
Reference application : **b9e0f284**   Reference Django : **6bec0f43** (aussi dans l'administration)
Lignes du journal (`docker logs fraude-tp11`) :
    2026-12-04 12:22:31,976 INFO origines web autorisees (CORS) : ['http://localhost:8081', 'http://localhost:8082']
    INFO:     172.17.0.1:42772 - "OPTIONS /v1/predict HTTP/1.1" 200 OK          <- pre-verification CORS (application web)
    INFO:     172.17.0.1:42772 - "POST /v1/predict HTTP/1.1" 200 OK
    2026-12-04 12:22:44,533 INFO prediction id=b9e0f284 version=1.0.0 proba=0.8899 duree_ms=74.6   <- application
    2026-12-04 12:23:07,247 INFO prediction id=6bec0f43 version=1.0.0 proba=0.8899 duree_ms=131.9  <- Django (pas d'OPTIONS)
Le journal ne contient que l'identifiant, la version, la probabilite et la duree : aucune donnee personnelle.
