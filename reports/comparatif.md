| Approche                | F1 cl. 1 | Temps humain | Temps machine | Cout  | Explicabilite                          | Export                  |
|-------------------------|----------|--------------|---------------|-------|----------------------------------------|-------------------------|
| Reference LR (etape 1)  | 0.7407   | 5 min        | < 1 s         | 0 MAD | totale (coefficients)                  | aucun (script)          |
| Manuel (TP 3)           | 0.8669   | ~2 h         | 5 min         | 0 MAD | totale                                 | MLflow                  |
| FLAML 10 s              | 0.8496   | 5 min        | 10 s          | 0 MAD | bonne (config + flaml.log)             | MLflow (a relancer)     |
| FLAML 60 s              | 0.8421   | 5 min        | 60 s          | 0 MAD | bonne (config + flaml.log)             | MLflow (a relancer)     |
| Orange, Grad. Boosting  | non mesure (0.837 attendu) | ~45 min (prevu) | quelques s | 0 MAD | moyenne (matrice, ROC, pas de trace) | .pkcls non enregistre |
| KNIME, meilleur modele  | 0.4904 (GBT) | ~45 min (prevu) | quelques s    | 0 MAD | moyenne (Scorer, pas d'historique)     | .knwf non exporte       |
| KNIME, composant AutoML | non releve (GBT retenu) | ~10 min (prevu) | plusieurs min (sujet) | 0 MAD | moyenne (vue du composant)     | workflow models/knime-automl |

Notes sur les mesures :

- FLAML : relance le 2026-12-24 avec le partage de `src/automl.py` (25 %, random_state 42, non stratifie, 134 fraudes en test) et seed=1. Les deux budgets choisissent xgboost : 113 fraudes detectees sur 134 a 10 s, 112 a 60 s. Le budget le plus long ne fait pas mieux, ce qui illustre le rendement decroissant. Le `reports/flaml.log` d'origine (8 essais, meilleur lgbm a 30,5 s, perte de validation 0,1726, soit un F1 de validation de 0,827) est conserve.
- Orange : le workflow `workflows/TP5_tp1pour_orange.ows` ne stocke pas les scores. La valeur 0.837 est celle de l'enonce, non remesuree ici.
- KNIME : F1 lus dans les tables de sortie des Scorers du workflow `tp5-fraude` (1 250 lignes de test, 142 fraudes). LR 0.4627, RF 0.0676, GBT 0.4904. Ces F1 sont tres en dessous de la fourchette attendue (0.75 a 0.85), voir le compte rendu.

Recommandation, en cinq lignes :

1. Manuel / scikit-learn : quand la performance et la tracabilite priment (production, audit), pour une equipe qui code.
2. FLAML : pour obtenir vite une base solide et une configuration rejouable, a journaliser dans MLflow ; 10 s suffisent sur ce jeu.
3. Orange : pour explorer, enseigner ou montrer a un metier l'effet d'une normalisation ou d'un seuil, pas pour deployer.
4. KNIME : pour des analystes qui construisent des chaines de traitement repetables sans code, avec le Business Hub si l'on veut servir le modele.
5. Dans tous les cas, controler les pieges que les outils low-code ne signalent pas : type de la cible, graine, colonnes du Scorer, desequilibre des classes.
