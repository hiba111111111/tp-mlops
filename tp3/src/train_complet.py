
import sys
import json
import subprocess
import mlflow
import mlflow.sklearn
import pandas as pd
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import (
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
    ConfusionMatrixDisplay,
)

n_estimators = int(sys.argv[1])
max_depth = int(sys.argv[2])

mlflow.set_tracking_uri("http://127.0.0.1:5000")
mlflow.set_experiment("tp3-registre")

df = pd.read_csv("data/transactions.csv")
X = df.drop(columns="fraude")
y = df["fraude"]

Xtr, Xte, ytr, yte = train_test_split(
    X, y, test_size=0.25, random_state=42
)

with mlflow.start_run(
    run_name=f"rf-{n_estimators}-{max_depth}"
):
    m = RandomForestClassifier(
        n_estimators=n_estimators,
        max_depth=max_depth,
        random_state=42,
    ).fit(Xtr, ytr)


    pred = m.predict(Xte)
    proba = m.predict_proba(Xte)[:, 1]

    mlflow.log_params({
        "n_estimators": n_estimators,
        "max_depth": max_depth,
    })

    mlflow.log_metrics({
        "f1": f1_score(yte, pred),
        "precision": precision_score(yte, pred),
        "recall": recall_score(yte, pred),
        "roc_auc": roc_auc_score(yte, proba),
    })

    commit = subprocess.getoutput(
        "git rev-parse --short HEAD"
    )

    mlflow.set_tags({
        "auteur": "hiba111111111",
        "commit": commit,
        "jeu_de_donnees": "transactions v1 (md5 cf9f6f86)",
    })

    ConfusionMatrixDisplay.from_predictions(yte, pred)
    plt.savefig(
        "reports/confusion.png",
        dpi=110,
        bbox_inches="tight",
    )
    plt.close()

    mlflow.log_artifact("reports/confusion.png")

    imp = dict(
        zip(X.columns, m.feature_importances_.round(4))
    )

    with open("reports/importances.json", "w", encoding="utf-8") as f:
        json.dump(imp, f, indent=2)

    mlflow.log_artifact("reports/importances.json")

    mlflow.sklearn.log_model(
        m,
        name="model",
        input_example=Xte[:3],
        serialization_format="cloudpickle",  # MLflow 3.17 : skops refuse les arbres sklearn

    )


    print("F1 =", round(f1_score(yte, pred), 4))