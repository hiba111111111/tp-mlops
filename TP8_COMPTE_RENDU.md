# Compte rendu - TP 8 : Appliquer des techniques XAI

## Etape 15 - Synthese : le meme dossier, cinq outils

| Outil | P(fraude) Mme Benali | Deux causes principales | Forme de l'explication | Exact / approche | Niveau de code |
|---|---|---|---|---|---|
| Foret + SHAP (Python) | 0,890 | nuit +0,37, montant +0,36 | probabilite | exacte | code |
| Foret + LIME (Python) | 0,890 | montant +0,45, nuit +0,21 | regle (voisinage local) | approchee | code |
| EBM (InterpretML) | 0,984 | montant +5,69, nuit +4,37 | log-cote | exacte | code |
| Orange, Explain | 0,91 | montant +0,38, nuit +0,36 | probabilite (nuit scindee en 2 colonnes) | exacte (SHAP) | sans code |
| H2O GBM (XGBoost indisponible sous Windows) | 0,968 | montant +4,407, nuit +3,648 | log-cote | exacte (SHAP) | code court |

Lecture : tous les outils posent le meme diagnostic (montant et nuit), meme si les valeurs different (modeles, echelles et methodes differents).
Verification H2O : -5,846 + 4,407 + 1,327 - 0,128 + 3,648 = 3,408 et 1 / (1 + e^-3,408) = 0,968.

## Questions

### 1. Phrase pour Mme Benali et contrefactuel
Phrase : « Votre paiement de 1 800 MAD a ete signale parce que son montant est eleve et qu'il a ete effectue de nuit. »
Contrefactuel : « Le meme paiement effectue de jour (P = 0,098), ou d'un montant d'environ 530 MAD ou moins (P = 0,415), n'aurait pas ete signale. »
« Ayez 92 mois d'anciennete » n'est pas actionnable : la cliente ne peut ni modifier son passe ni attendre plus de cinq ans. Un contrefactuel doit porter sur ce que la personne controle (l'heure ou le montant du paiement).

### 2. MDI, permutation et SHAP global
Le classement n'est pas identique. Seul montant est en tete partout. Les rangs 2 a 4 (anciennete, freq_24h, nuit) sont tres proches et echangent leur place : les ecarts sont du meme ordre que l'ecart-type de la permutation (environ 0,02 a 0,03).
Pour nuit, le MDI (0,093) mesure la reduction d'impurete lors de l'entrainement. Une variable binaire n'offre qu'un seul seuil de coupure, donc elle est sous-estimee face aux variables continues. La permutation (0,193) mesure la chute du F1 sur le jeu de test quand on melange nuit : cette variable est decisive pour beaucoup de fraudes, donc la casser coute cher.

### 3. Stabilite de LIME
Stables : montant (+0,38 a +0,50) et nuit (+0,18 a +0,25). Instables : anciennete change de signe avec 500 voisins (-0,007 / +0,060) et freq_24h change de signe avec 2000 voisins (-0,037 / +0,012).
Regle : repeter l'explication avec plusieurs graines et un voisinage plus grand, et ne communiquer au client que les contributions dont le signe et l'ordre de grandeur sont stables. Pour une explication officielle, preferer une methode exacte (SHAP).

### 4. La fuite de donnees
L'importance par permutation a revele statut_enquete (0,754), tres au-dessus de toutes les autres. C'est une information connue apres l'enquete, donc indisponible au moment de la decision. Un F1 de 0,93 contre 0,86 etait trop beau pour une detection de fraude sur 5 000 lignes : un gain de 7 points apporte par une seule colonne doit declencher un controle des importances avant toute mise en production.

### 5. Logistique + log(montant) ou foret
F1 de 0,8593 contre 0,8636 : l'ecart (0,004) est negligeable. Je mettrais en production la logistique avec log(montant) pour bloquer des paiements : elle est lisible par construction (cote x 0,928 par mois d'anciennete, x 4,76 par transaction en 24 h), auditable, stable et facile a justifier au client et au regulateur (loi 09-08). La foret ne s'explique qu'apres coup, par des approximations ou SHAP. On peut garder la foret comme modele challenger.

### 6. Equite
Le modele ne voit pas le groupe, mais anciennete joue le role de proxy : le groupe B est plus frequent chez les clients recents, et le modele considere les clients recents comme plus risqueux. Le groupe B subit donc plus d'alertes, y compris a tort (fausses alertes 2,13 % contre 1,08 %). Le taux reel de fraude differe aussi (15,5 % contre 8,1 %).
Metrique choisie : l'ecart de taux de fausses alertes (egalite des fausses alertes), car ce sont les clients honnetes qui en subissent le prejudice. Le rappel est quasi egal (0,855 contre 0,846). La parite des taux d'alerte n'est pas adaptee, car les taux reels de fraude different.

### 7. Comparer des explications venant d'outils differents
Il faut comparer ce qui est comparable : le meme dossier, la meme classe cible, et des quantites sur la meme echelle (convertir les log-cotes en probabilites ou l'inverse) ; regrouper les colonnes eclatees (nuit=0 et nuit=1 dans Orange, soit +0,18 et +0,17) ; verifier l'additivite (valeur de base + contributions = prediction). Comme les modeles different (foret 300 arbres, Orange 100 arbres, GBM H2O), on compare les rangs et les signes, pas les valeurs brutes : le diagnostic (montant et nuit en tete) est le resultat a retenir.

### 8. Garde-fou si la colonne s'appelle montant_verifie
Le garde-fou 1 (liste de noms autorises) ne la verrait pas si le nom etait autorise. Le garde-fou 2 la detecterait : une seule variable ecrase les autres.
Part de la variable en tete : 0,754 / (0,754 + 0,285 + 0,056 + 0,046 + 0,045) = 0,754 / 1,186 = 64 %, soit plus que le seuil de 60 %. La marge est faible : un modele sain a 45 %.

### 9. Reconstituer la decision dans six mois
- Le run MLflow xai-foret-v1 : images SHAP, PDP/ICE, monotonie, metriques et MODEL_CARD.md.
- Le modele (models/model.pkl) et les donnees, versionnes avec DVC.
- Les scripts src/ commites dans Git (graines fixes, decoupage random_state=42).
- Le dossier de la cliente (1 800 MAD, de nuit, 30 mois, 4 transactions) et sa contribution SHAP.
- La fiche modele (limites, equite, usages exclus) et l'historique des runs Prefect.
- Les versions des bibliotheques (scikit-learn 1.6.1 contre 1.9.1 ici) : a figer dans requirements.txt.
