| Critere                 | Manuel (TP 1 / TP 3)          | H2O AutoML                              | FLAML                  |
|-------------------------|-------------------------------|-----------------------------------------|------------------------|
| F1 sur le jeu test      | 0.8669                        | 0.8613 (run MLflow h2o-automl-10-modeles) | 0.8359 (run flaml-25-essais) |
| Modele retenu           | foret aleatoire 500 arbres, profondeur 16 | StackedEnsemble_AllModels_1_AutoML_1_20261029_164635 | LightGBM (lgbm)        |
| Latence mediane         | 12 ms                         | 351.8 ms                                | 14.6 ms                |
| Taille du modele        | 13.98 Mo (8.12 Mo pour 300 arbres, F1 0.8636) | 5.41 Mo (dossier MLflow, model.h2o)     | 44 Ko (model_flaml.pkl) |
| Dependances en prod     | Python                        | Python + Java 17 + serveur H2O 3.46.0.12 | Python                 |
| Explicabilite           | Moyenne (500 arbres, importances) | Faible (ensemble de 10 modeles + meta-modele) | Bonne (LightGBM, peu d'arbres) |
