# TP 7 : Réponses aux questions du compte rendu

## 1. Orchestrateur, low-code, intégration continue : quelle différence de rôle ?

- **Prefect (orchestrateur)** : exécute et surveille des traitements récurrents écrits en Python (planification, réessais, journaux).
- **Node-RED (low-code)** : relie ces traitements à des événements (bouton, minuterie, erreur), sans code.
- **Intégration continue (GitHub Actions, GitLab CI)** : valide le code à chaque modification (tests, qualité).

Les trois sont complémentaires.

## 2. Le workflow échoue à 6 h un lundi : comment l'équipe l'apprend-elle ? Que doit-elle trouver ? Comment Node-RED peut-il aider ?

- **Comment l'apprendre** : l'exécution passe en rouge (Failed) dans l'interface Prefect, mais personne n'est prévenu si personne ne regarde.
- **Ce qu'elle doit trouver** : la tâche en échec, son message d'erreur dans les journaux, et les réessais effectués.
- **Aide de Node-RED** : surveiller l'état des exécutions via l'API de Prefect, puis envoyer une alerte (e-mail, message) et écrire l'incident horodaté dans un journal.

## 3. Pourquoi deux réessais sur la tâche de pipeline, mais aucun sur la validation ?

- Le pipeline peut échouer pour une cause **temporaire** (fichier verrouillé, ressource occupée) : rejouer peut réussir.
- La validation échoue pour une cause **définitive** : un F1 trop bas le restera à chaque essai. Réessayer ne servirait à rien et un modèle refusé est un résultat voulu, pas un incident technique.

## 4. Le bouton du flux 1 permet à n'importe qui de relancer le réentraînement : quels risques, quelles protections ?

- **Risques** : réentraînements non voulus ou répétés, saturation du worker, coût de calcul, aucun contrôle de qui déclenche.
- **Protections** : authentification sur Node-RED, limite de concurrence sur le déploiement, confirmation ou validation avant lancement, journal des déclenchements.

## 5. L'incident de la règle « otherwise » : quelle leçon ?

- **Ce qui s'est passé** : quand le service est tombé, le nœud `http request` a transmis un message contenant le texte de l'erreur. Il est parti dans « otherwise » et s'est affiché comme « Transaction normale ».
- **Pourquoi c'est grave** : une panne a été prise pour un cas normal. Une surveillance qui dit « tout va bien » pendant la panne est pire que pas de surveillance.
- **Leçon** : tester explicitement les valeurs attendues (`== 1`, `== 0`) plutôt qu'un « sinon », et toujours tester le cas de panne.

## 6. Interface graphique contre fichier versionné : avantages, risques, l'export JSON règle-t-il tout ?

- **Avantages** : rapide à construire, lisible visuellement, accessible sans coder.
- **Risques** : modifications sans trace ni relecture, flux perdu s'il n'est pas exporté, réglages cachés dans les fenêtres des nœuds.
- **Export JSON** : non, il ne règle pas tout. Il faut penser à l'exporter et à le commiter à la main, il contient des éléments propres à la machine (identifiant du déploiement, chemin du fichier), les secrets sont à part, et il ne garantit pas que le flux fonctionne.

## 7. Quel événement, autre qu'une date ou un clic, pourrait déclencher le réentraînement ? Comment le détecter ?

- **Dérive du modèle** : la qualité du modèle baisse ou la distribution des données change.
  - *Détection* : surveiller régulièrement une mesure (F1 sur des données récentes, taux de fraude prédit) et lancer une exécution Prefect quand un seuil est franchi.
- **Nouvelles données** : un nouveau fichier de données arrive (changement détecté par DVC) ou un nombre suffisant de nouvelles transactions est étiqueté.
