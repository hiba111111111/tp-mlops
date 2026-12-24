import os

import mlflow
from mlflow.tracking import MlflowClient

URI = os.environ.get("MLFLOW_TRACKING_URI", "http://127.0.0.1:5000")
EXPERIMENT = "fraude-detection"
NAME = "fraud-detector"

mlflow.set_tracking_uri(URI)
client = MlflowClient()
exp = client.get_experiment_by_name(EXPERIMENT)
if exp is None:
    raise SystemExit("Experience introuvable : lance d'abord src/train.py")

runs = client.search_runs(
    [exp.experiment_id],
    filter_string="attributes.status = 'FINISHED'",
    order_by=["metrics.f1 DESC"],
    max_results=1,
)
if not runs:
    raise SystemExit("Aucun run termine trouve")

best = runs[0]
print("Meilleur run :", best.info.run_name, "| f1 =", round(best.data.metrics["f1"], 4))

mv = mlflow.register_model("runs:/%s/model" % best.info.run_id, NAME)
client.set_registered_model_alias(NAME, "champion", mv.version)
print("Modele %s version %s enregistre, alias 'champion' pose." % (NAME, mv.version))
