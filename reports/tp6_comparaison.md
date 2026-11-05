| Critere | Manuel (TP 3) | H2O AutoML | FLAML |
|-------------------------|-------------------|--------------------------------|-------------------|
| F1 sur le jeu test | 0.8669[cite: 7] | 0.8464[cite: 7] | 0.8359[cite: 5, 7] |
| Modele retenu | foret 300[cite: 7] | Stacked Ensemble[cite: 7] | LightGBM[cite: 7] |
| Latence mediane | 12 ms | 351.8 ms | 14.6 ms |
| Taille du modele | 7.8 Mo[cite: 7] | ~4.7 Mo[cite: 7] | 44 Ko[cite: 7] |
| Dependances en prod | Python[cite: 7] | Python + Java <br>+ serveur H2O[cite: 7] | Python[cite: 7] |
| Explicabilite | Moyenne (arbres) | Faible (ensemble complexe) | Bonne (LightGBM simple) |
