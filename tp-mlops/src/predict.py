import os

import mlflow
import pandas as pd

mlflow.set_tracking_uri(os.environ.get("MLFLOW_TRACKING_URI", "http://127.0.0.1:5000"))
model = mlflow.pyfunc.load_model("models:/fraud-detector@champion")

X = pd.DataFrame(
    [[5000.0, 2.0, 8.0, 1.0],
     [120.0, 90.0, 2.0, 0.0]],
    columns=["montant", "anciennete", "freq_24h", "nuit"])
print(model.predict(X))
