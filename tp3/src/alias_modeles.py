import mlflow
from mlflow import MlflowClient

mlflow.set_tracking_uri("http://127.0.0.1:5000")
c = MlflowClient()
c.set_registered_model_alias("fraude", "staging", 2)  # v2 en pre-production
c.set_registered_model_alias("fraude", "production", 1)  # v1 en production
c.update_model_version("fraude", 1, description="validee par le metier le 12/03")
c.update_model_version("fraude", 2, description="candidate en pre-production")
c.update_model_version("fraude", 3, description="modele le plus leger, F1 le plus bas")
for a in ["staging", "production"]:
    v = c.get_model_version_by_alias("fraude", a)
    print(a, "-> version", v.version)
