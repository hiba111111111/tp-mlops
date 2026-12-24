import argparse
import os


import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import mlflow
import mlflow.sklearn
import pandas as pd
import yaml
from mlflow.models import infer_signature
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (ConfusionMatrixDisplay, accuracy_score, f1_score,
                             precision_score, recall_score, roc_auc_score)
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

TRACKING_URI = os.environ.get("MLFLOW_TRACKING_URI", "http://127.0.0.1:5000")
EXPERIMENT = "fraude-detection"


def main():
    with open("params.yaml") as f:
        p = yaml.safe_load(f)

    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default=p["train"]["model"], choices=["rf", "logreg"])
    ap.add_argument("--n_estimators", type=int, default=p["train"]["n_estimators"])
    ap.add_argument("--max_depth", type=int, default=p["train"]["max_depth"])
    ap.add_argument("--C", type=float, default=p["train"]["C"])
    a = ap.parse_args()

    df = pd.read_csv(p["data"]["path"])
    X = df.drop(columns=["fraude"]).astype("float64")
    y = df["fraude"]
    Xtr, Xte, ytr, yte = train_test_split(
        X, y, test_size=p["data"]["test_size"],
        random_state=p["data"]["seed"], stratify=y)

    if a.model == "rf":
        clf = RandomForestClassifier(
            n_estimators=a.n_estimators, max_depth=a.max_depth,
            class_weight="balanced", random_state=p["data"]["seed"])
        params = {"model": "rf", "n_estimators": a.n_estimators, "max_depth": a.max_depth}
        run_name = "rf_n%d_d%d" % (a.n_estimators, a.max_depth)
    else:
        clf = Pipeline([
            ("scaler", StandardScaler()),
            ("lr", LogisticRegression(C=a.C, max_iter=1000, class_weight="balanced")),
        ])
        params = {"model": "logreg", "C": a.C}
        run_name = "logreg_C%s" % a.C

    mlflow.set_tracking_uri(TRACKING_URI)
    mlflow.set_experiment(EXPERIMENT)

    with mlflow.start_run(run_name=run_name) as run:
        mlflow.log_params(params)
        mlflow.log_param("test_size", p["data"]["test_size"])
        clf.fit(Xtr, ytr)
        pred = clf.predict(Xte)
        proba = clf.predict_proba(Xte)[:, 1]

        metrics = {
            "accuracy": accuracy_score(yte, pred),
            "precision": precision_score(yte, pred),
            "recall": recall_score(yte, pred),
            "f1": f1_score(yte, pred),
            "roc_auc": roc_auc_score(yte, proba),
        }
        mlflow.log_metrics(metrics)

        fig, ax = plt.subplots(figsize=(4, 4))
        ConfusionMatrixDisplay.from_predictions(yte, pred, ax=ax)
        mlflow.log_figure(fig, "confusion_matrix.png")
        plt.close(fig)

        signature = infer_signature(Xte, pred)
        mlflow.sklearn.log_model(clf, name="model", signature=signature,
                                 input_example=Xte.head(3),
                                 serialization_format="cloudpickle")

        print("run=%s | %s | f1=%.4f | auc=%.4f | recall=%.4f" % (
    run.info.run_id, run_name, metrics["f1"], metrics["roc_auc"], metrics["recall"]))
    import json
    os.makedirs("reports", exist_ok=True)
    with open("reports/metrics.json", "w") as f:
        json.dump(metrics, f)


if __name__ == "__main__":
    main()



