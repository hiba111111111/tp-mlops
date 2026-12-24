import joblib
import pandas as pd
from flask import Flask, jsonify, request

app = Flask(__name__)
modele = joblib.load("models/model.pkl")


@app.get("/health")
def health():
    return jsonify(statut="ok")


@app.post("/predict")
def predict():
    donnees = request.get_json()
    X = pd.DataFrame([donnees])[["montant", "anciennete", "freq_24h", "nuit"]]
    p = float(modele.predict_proba(X)[0, 1])
    return jsonify(fraude=p > 0.5, probabilite=round(p, 4))
