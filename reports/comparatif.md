| Approche                | F1 cl. 1 | Temps humain    | Temps machine        | Cout  | Explicabilite                            | Export                        |
|-------------------------|----------|-----------------|----------------------|-------|------------------------------------------|-------------------------------|
| Reference LR (etape 1)  | 0.7407   | 5 min           | < 1 s                | 0 MAD | totale (coefficients)                    | aucun (script)                |
| Manuel (TP 3)           | 0.8669   | ~2 h            | 5 min                | 0 MAD | totale                                   | MLflow                        |
| FLAML 10 s              | 0.8514   | 5 min           | 10 s                 | 0 MAD | bonne (config + flaml.log)               | MLflow (run flaml-10s)        |
| FLAML 60 s              | 0.8359   | 5 min           | 61 s                 | 0 MAD | bonne (config + flaml.log)               | MLflow (run flaml-60s)        |
| FLAML 120 s             | 0.8636   | 5 min           | 121 s                | 0 MAD | bonne (config + flaml.log)               | MLflow (run flaml-120s)       |
| Orange, Grad. Boosting  | 0.837    | ~45 min (prevu) | quelques s           | 0 MAD | moyenne (matrice, ROC, pas de trace)     | .pkcls (models/fraude-gb.pkcls) |
| KNIME, meilleur modele  | 0.4904 (GBT) | ~45 min (prevu) | quelques s       | 0 MAD | moyenne (Scorer, pas d'historique)       | .knwf (workflows/tp5-fraude.knwf) |
| KNIME, composant AutoML | non releve (GBT retenu) | ~10 min (prevu) | plusieurs min (sujet) | 0 MAD | moyenne (vue du composant) | workflow models/knime-automl  |

Notes sur les mesures (2026-12-24) :

- FLAML : `src/automl.py` (partage 25 %, random_state 42, non stratifie, 134 fraudes en test), runs journalises dans l'experience MLflow `tp5-automl`. 10 s et 120 s retiennent lgbm, 60 s retient xgboost. Douze fois plus de calcul pour +0,012 de F1, et le budget intermediaire fait moins bien : le rendement est decroissant et bruite.
- Orange : workflow `workflows/fraude-tp5.ows` rejoue avec les widgets d'Orange 3.40 (`src/orange_tp5.py`). Les valeurs sont identiques a celles du sujet : LR 0.781, kNN 0.478 puis 0.780 normalise, Tree 0.756, RF 0.813 puis 0.833 a 100 arbres, GB 0.837.
- KNIME : F1 lus dans les Scorers du workflow `tp5-fraude` (1 250 lignes de test, 142 fraudes) : LR 0.4627, RF 0.0676, GBT 0.4904. Ils sont tres en dessous de la fourchette attendue (0.75 a 0.85) a cause des reglages des Learners (voir le compte rendu). Les Scorers #12 et #13 avaient en plus leurs colonnes inversees ; elles sont corrigees.

Recommandation, en cinq lignes :

1. Manuel / scikit-learn : quand la performance et la tracabilite priment (production, audit), pour une equipe qui code.
2. FLAML : pour obtenir vite une base solide et une configuration rejouable, a journaliser dans MLflow ; un petit budget suffit sur ce jeu.
3. Orange : pour explorer, enseigner ou montrer a un metier l'effet d'une normalisation ou d'un seuil. Il atteint 0.837 avec les reglages par defaut, mais il ne sert pas a deployer.
4. KNIME : pour des analystes qui construisent des chaines de traitement repetables sans code, avec le Business Hub si l'on veut servir le modele. Il faut verifier chaque reglage, car un mauvais reglage ne declenche aucun avertissement.
5. Dans tous les cas, controler les pieges que les outils low-code ne signalent pas : type de la cible, graine, colonnes du Scorer, desequilibre des classes.
