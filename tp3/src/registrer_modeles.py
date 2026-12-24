import mlflow
from mlflow.tracking import MlflowClient

mlflow.set_tracking_uri("http://127.0.0.1:5000")

client = MlflowClient()
experiment = client.get_experiment_by_name("tp3-registre")

if experiment is None:
    raise RuntimeError("Expérience tp3-registre introuvable")

runs = mlflow.search_runs(
    experiment_ids=[experiment.experiment_id]
)

# Garder uniquement les trois configurations attendues
noms = ["rf-200-8", "rf-300-12", "rf-500-16"]
runs = runs[runs["tags.mlflow.runName"].isin(noms)]
runs = runs.drop_duplicates(subset=["tags.mlflow.runName"])

if len(runs) != 3:
    raise RuntimeError(
        f"3 configurations attendues, {len(runs)} trouvées"
    )

for _, run in runs.iterrows():
    model_uri = f"runs:/{run['run_id']}/model"
    version = mlflow.register_model(model_uri, "fraude")
    print(
        f"{run['tags.mlflow.runName']} "
        f"enregistré : version {version.version}"
    )