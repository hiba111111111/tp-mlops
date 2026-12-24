import mlflow, pandas as pd
from mlflow import MlflowClient

mlflow.set_tracking_uri("http://127.0.0.1:5000")
c = MlflowClient()
# montant en double : la signature refuse un entier (int64 -> float64)
X = pd.DataFrame([{"montant": 8500.0, "anciennete": 3, "freq_24h": 9, "nuit": 1}])

def servi():
    v = c.get_model_version_by_alias("fraude", "production").version
    p = mlflow.pyfunc.load_model("models:/fraude@production").predict(X)
    print("production = version", v, "| servi :", p)

c.set_registered_model_alias("fraude", "production", 2)  # on promeut la v2
servi()
c.set_registered_model_alias("fraude", "production", 1)  # retour arriere immediat
servi()
