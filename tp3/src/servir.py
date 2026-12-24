# Equivalent de : mlflow models serve -m 'models:/fraude@production' -p 8000 --env-manager local
# Sur ce poste, Windows bloque l'executable uvicorn.exe que lance `mlflow models serve` :
# on lance donc le MEME serveur d'inference MLflow (mlflow.pyfunc.scoring_server) via python -m uvicorn.
import os, mlflow, uvicorn
from mlflow.pyfunc import scoring_server

mlflow.set_tracking_uri("http://127.0.0.1:5000")
chemin = mlflow.artifacts.download_artifacts("models:/fraude@production")  # resolu par l'alias
os.environ[scoring_server._SERVER_MODEL_PATH] = chemin
print("modele servi :", chemin)
uvicorn.run("mlflow.pyfunc.scoring_server.app:app", host="127.0.0.1", port=8000, workers=1)
