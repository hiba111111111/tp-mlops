# Etape 3 du TP5 : inspecter ce que l'AutoML a reellement fait
import pandas as pd
from flaml import AutoML
from sklearn.model_selection import train_test_split
df = pd.read_csv('data/transactions.csv')
X, y = df.drop(columns='fraude'), df['fraude']
X.columns = X.columns.astype(object)  # pandas 3 : FLAML 2.7 refuse un index de colonnes de type str
Xtr, Xte, ytr, yte = train_test_split(X, y, test_size=0.25, random_state=42)
a = AutoML(); a.fit(Xtr, ytr, task='classification', metric='f1',
                    time_budget=60, verbose=0, log_file_name='reports/flaml.log')
print('modeles essayes :', a.estimator_list)
print('meilleure config :', a.best_config)
print('modele retenu :', a.best_estimator)
print('temps du meilleur essai :', round(a.best_config_train_time, 2), 's')
