# Fiche modele - detection-fraude (foret du TP 3)
## Usage prevu
Signaler une transaction pour verification humaine. Le client recoit une raison et un contrefactuel.
## Usages exclus
Blocage definitif sans revue humaine (loi 09-08, art. 11). Octroi de credit.
## Donnees
transactions.csv, 5 000 lignes, 11,4 % de fraudes, version DVC du TP 4.
## Performances (test, 1 250 transactions)
F1 0.8636 - precision 0.8769 - rappel 0.8507.
## Explicabilite
SHAP (TreeExplainer) par decision ; graphiques globaux journalises dans MLflow.
Variables les plus influentes : montant, puis anciennete, nuit, freq_24h.
## Equite (groupe A/B fictif du TP)
Fausses alertes : A 1,08 % ; B 2,13 %. Variable proxy identifiee : anciennete.
## Alternatives interpretables mesurees
Logistique + log(montant) : F1 0.8593. EBM : F1 0.8538.
## Limites connues
- Le groupe A/B est fictif : l'equite n'a pas ete mesuree sur de vrais groupes de clients.
- La variable anciennete sert de proxy : les clients recents subissent plus de fausses alertes (B : 2,13 % contre 1,08 % pour A).
- Les explications LIME sont instables pour anciennete et freq_24h : seuls montant et nuit sont communiques au client.
- Modele entraine sur 5 000 transactions seulement, dont 11,4 % de fraudes : performances a revalider sur des donnees reelles.
- Les contrefactuels supposent que les autres variables restent inchangees.
- Une fuite de donnees (colonne connue apres coup) peut gonfler le F1 : controle automatique de l'importance a chaque reentrainement.
## Revue
Auteurs : Prenom Nom, Prenom Nom - revue prevue dans 6 mois.
