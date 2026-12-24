# TP 10 - Bilan

Mesures faites sur `http://127.0.0.1:8010` (le port 8000 etait occupe par un autre programme).
Mme Benali : probabilite 0,8899 sur toutes les versions.

## Mesures (etapes 6 et 7)
| Mesure                          | req/s | mediane    | p95        |
|---------------------------------|-------|------------|------------|
| Modele charge une seule fois    | 11    | 89.1 ms    | 132.6 ms   |
| Modele recharge a chaque appel  | 4     | 223.4 ms   | 280.7 ms   |
| 1 processus, 20 clients         | 10    | 1970.1 ms  | 2856.5 ms  |
| 2 processus, 20 clients         | 16    | 1158.2 ms  | 1789.9 ms  |

Recharger le modele a chaque appel multiplie la mediane par ~2,5. Passer a 2 processus augmente le debit de ~60 % et divise la mediane par ~1,7.

## Securite (etapes 9 a 16)
| Pratique             | Attaque            | Brouillon                                         | Version securisee                                      |
|----------------------|--------------------|---------------------------------------------------|--------------------------------------------------------|
| 1 HTTPS              | espion             | cle `admin` et dossier client lus en clair        | octets chiffres illisibles (TLS), reponse 200 normale  |
| 2 Cle d'API          | dictionnaire       | cle trouvee en 11 essais (`admin`)                | 14 essais -> 401, echec                                |
| 3 Secrets            | docker history     | `ENV API_KEY=k3y-ex3mple-2026` visible + printenv | aucune ligne, printenv vide ; cle fournie par --env-file |
| 4 Validation         | entrees piegees    | 3 x 200 absurdes (montant -5000, nuit=7, role) + 3 x 500 | 6 x 422 avant d'appeler le modele                |
| 5 Limite de debit    | 100 requetes       | 100 x 200                                         | 60 x 200 puis 40 x 429                                 |
| 6 Erreurs discretes  | montant = abc      | 500 + 5457 caracteres de trace (chemin, ligne, libs) ; apres debug=False : 21 caracteres | 422 propre (151 caracteres) |
| 7 Sans privileges    | touch dans models/ | `root`, modele_pirate.pkl cree                     | `app`, Permission denied                               |
| 8 Journal            | lecture des logs   | `cle=admin donnees={...}` ecrits en clair         | id, version, proba, duree ; 14 x 401, 7 x 422, 42 x 429 visibles, cle absente |
