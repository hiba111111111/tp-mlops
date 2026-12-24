# TP5, partie Orange (etapes 4 a 6) rejouee avec la bibliotheque Orange 3.40 :
# memes widgets (instancies sans affichage), memes reglages que workflows/fraude-tp5.ows.
import os, sys, pickle
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from AnyQt.QtWidgets import QApplication
app = QApplication([])
import numpy as np
import Orange
from Orange.data import Domain, ContinuousVariable, DiscreteVariable, Table
from Orange.widgets.data.owdatasampler import SampleRandomP
from Orange.widgets.model.owlogisticregression import OWLogisticRegression
from Orange.widgets.model.owknn import OWKNNLearner
from Orange.widgets.model.owtree import OWTreeLearner
from Orange.widgets.model.owrandomforest import OWRandomForest
from Orange.widgets.model.owgradientboosting import OWGradientBoosting
from Orange.preprocess import Normalize
from Orange.evaluation import TestOnTestData, scoring

# Etape 4 : File, cible fraude (categorical, target), nuit categorical
brut = Table.from_file("data/transactions.csv")
dom = Domain([ContinuousVariable("montant"), ContinuousVariable("anciennete"),
              ContinuousVariable("freq_24h"), DiscreteVariable("nuit", values=("0", "1"))],
             DiscreteVariable("fraude", values=("0", "1")))
data = brut.transform(dom)
print("File :", len(data), "instances,", len(dom.attributes), "features + cible", dom.class_var.name, dom.class_var.values)

# Etape 5 : Data Sampler 75 %, replicable (graine 42 du widget), stratifie
remaining, sample = SampleRandomP(0.75, stratified=True, random_state=42)(data)
train, test = data[sample], data[remaining]
print("Data Sampler :", len(train), "|", len(test), "- fraudes en test :", int(test.Y.sum()))

def learner(widget_cls, **reglages):
    w = widget_cls()
    for k, v in reglages.items():
        setattr(w, k, v)
    return w.create_learner()

def evaluer(titre, learners, noms):
    res = TestOnTestData(store_data=True)(train, test, learners)
    auc = scoring.AUC(res, target=1); ca = scoring.CA(res)
    f1 = scoring.F1(res, target=1); pr = scoring.Precision(res, target=1); rc = scoring.Recall(res, target=1)
    print("\n" + titre)
    print(f"{'Model':22s} {'AUC':>6s} {'CA':>6s} {'F1':>6s} {'Prec':>6s} {'Recall':>6s}")
    for i, n in enumerate(noms):
        print(f"{n:22s} {auc[i]:6.3f} {ca[i]:6.3f} {f1[i]:6.3f} {pr[i]:6.3f} {rc[i]:6.3f}")
    return res

noms = ["Logistic Regression", "kNN", "Tree", "Random Forest", "Gradient Boosting"]
avant = [learner(OWLogisticRegression), learner(OWKNNLearner), learner(OWTreeLearner),
         learner(OWRandomForest, use_random_state=True),            # 10 arbres (defaut), replicable
         learner(OWGradientBoosting)]
evaluer("Etape 5 - Test and Score (Test on test data, target = 1), reglages par defaut", avant, noms)

# Etape 6 : Preprocess (Normalize Features, mu=0 sigma=1) -> kNN ; Random Forest 100 arbres
# comme le lien Preprocess -> kNN (entree Preprocessor du widget) : Normalize Features, mu=0 sigma^2=1
w_knn = OWKNNLearner(); w_knn.set_preprocessor(Normalize())
knn_norm = w_knn.create_learner(); knn_norm.use_default_preprocessors = True  # comme update_learner() du widget
apres = [avant[0], knn_norm, avant[2],
         learner(OWRandomForest, use_random_state=True, n_estimators=100), avant[4]]
res = evaluer("Etape 6 - apres normalisation du kNN et Random Forest a 100 arbres", apres, noms)

# Confusion Matrix du Gradient Boosting
pred = res.predicted[4].astype(int); vrai = res.actual.astype(int)
cm = np.array([[np.sum((vrai == a) & (pred == p)) for p in (0, 1)] for a in (0, 1)])
print("\nConfusion Matrix - Gradient Boosting (1 250 lignes de test)")
print("          predit 0  predit 1  total")
for a in (0, 1):
    print(f"reel {a}   {cm[a,0]:8d}  {cm[a,1]:8d}  {cm[a].sum():5d}")
print(f"{cm[1,1]} fraudes detectees sur {cm[1].sum()} ; {cm[1,0]} fraudes manquees ; {cm[0,1]} fausses alertes")

# Save Model : Gradient Boosting entraine sur Data Sample -> models/fraude-gb.pkcls
modele = avant[4](train)
with open("models/fraude-gb.pkcls", "wb") as f:
    pickle.dump(modele, f)
print("\nSave Model : models/fraude-gb.pkcls,", round(os.path.getsize("models/fraude-gb.pkcls") / 1024), "Ko")
# Verification : le modele recharge predit comme Test and Score
recharge = pickle.load(open("models/fraude-gb.pkcls", "rb"))
print("rechargement : predictions identiques =", bool((recharge(test) == res.predicted[4]).all()))
