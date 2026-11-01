 # TP 7 : Synthèse comparative (Prefect, Node-RED, intégration continue)

## Tableau comparatif

| Critère | Prefect | Node-RED | Intégration continue (GitHub Actions, GitLab CI) |
|---|---|---|---|
| Ce qui déclenche l'exécution | Une planification (cron `0 6 * * 1`), un clic dans l'interface, un appel à l'API | Un événement : bouton, minuterie (toutes les 10 s), erreur d'un nœud, appel HTTP | Une modification du code : push, pull request |
| Qui peut la modifier | Un développeur Python, en modifiant `flow_mlops.py` | Un profil métier ou technique, dans l'interface graphique, sans code | Un développeur, en modifiant le fichier de configuration du pipeline (YAML) |
| Ce qui se passe en cas d'échec | La tâche échoue, l'exécution passe en rouge (Failed), la tâche fautive est identifiée, journaux par tâche, réessais configurables | L'erreur est interceptée par un nœud `catch` : l'alerte et le journal (`reports/alertes.log`) sont à construire soi-même | Le pipeline échoue, la fusion du code peut être bloquée, notification à l'équipe |
| Comment on la versionne | Le workflow est un fichier Python (`flow_mlops.py`) commité dans Git | Export JSON des flux (`nodered/flows.json`), à exporter et commiter à la main | Le pipeline est un fichier YAML commité dans Git |
| Tâche pour laquelle il est adapté | Traitements récurrents écrits en Python : réentraînement, validation, notification | Branchement sur des événements sans code : bouton de relance, surveillance d'un service, alerte de panne | Validation du code à chaque modification : tests, qualité, construction |

## Ce qui a été réalisé dans ce TP

- **Prefect** : le pipeline DVC du TP 4 est devenu un workflow de quatre tâches (`rejouer_pipeline`, `lire_metriques`, `valider`, `notifier`), planifié chaque lundi à 6 h, exécuté par un worker du pool `pool-tp`. Une règle de qualité (F1 supérieur ou égal au seuil de 0,82) arrête le workflow : avec `max_depth: 2`, le F1 tombe à 0,2013 et le modèle est refusé.
- **Node-RED, flux 1** : un bouton qui appelle l'API de Prefect (`create_flow_run`) pour relancer le réentraînement sans terminal.
- **Node-RED, flux 2** : une surveillance du modèle en service toutes les 10 secondes, qui affiche une alerte si une fraude est prédite et journalise toute panne du service dans `reports/alertes.log`.
- **Versionnement** : `flow_mlops.py` et `nodered/flows.json` sont commités dans Git.

## Point d'attention : la règle « otherwise » du switch

Lors des tests, une règle « sinon » (otherwise) aurait classé une panne du service comme une « Transaction normale », car le nœud `http request` transmet aussi un message contenant le texte de l'erreur. La règle 2 du switch est donc `== 0` et non « otherwise ». Une surveillance qui prend une panne pour un cas normal est pire que pas de surveillance : il faut toujours tester le cas de panne.

## Conclusion

Prefect exécute et surveille des traitements récurrents écrits en Python ; Node-RED branche ces traitements sur des événements (un bouton, une minuterie, une erreur) sans code ; une chaîne d'intégration continue valide le code à chaque modification. Les trois sont complémentaires.