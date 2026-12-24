
import mlflow
import pandas as pd

mlflow.set_tracking_uri("http://127.0.0.1:5000")

model = mlflow.pyfunc.load_model("models:/fraude@production")

transactions = pd.DataFrame([
    {
        "montant": 1500,
        "anciennete": 12,
        "freq_24h": 3,
        "nuit": 1,
    },
    {
        "montant": 80,
        "anciennete": 48,
        "freq_24h": 0,
        "nuit": 0,
    },
])

predictions = model.predict(transactions)
print("Prédictions :", predictions)





