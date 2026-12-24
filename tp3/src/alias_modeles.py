
import mlflow
from mlflow.tracking import MlflowClient

mlflow.set_tracking_uri("http://127.0.0.1:5000")
client = MlflowClient()

# Version 3 : modèle rf-200-8
client.set_registered_model_alias("fraude", "staging", "3")
client.set_registered_model_alias("fraude", "production", "3")

print("Alias staging et production attribués à la version 3.")