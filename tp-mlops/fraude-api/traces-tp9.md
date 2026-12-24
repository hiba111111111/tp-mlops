# TP 9 - Traces des mesures (24/12/2026)

Poste Windows, Docker Desktop, cluster kind "tp-mlops" (Kubernetes v1.37.0).
Image finale : fraude-api:1.0, ID 7aba2d50e2ea (modele de reference 9e93293e..., scikit-learn 1.6.1).

## Etape 7 - Docker
    docker run -d --name tp9-final -p 8095:8000 fraude-api:1.0
    POST /predict {"montant":1800,"anciennete":30,"freq_24h":4,"nuit":1}
    {"fraude":true,"probabilite":0.8899,"version":"1.0","hote":"236d319b2e84"}
    (ancienne image b98d93f6c119, modele d4bfec01... : "probabilite":0.772)

## Etape 9 - Reconstruction apres modification du code (docker build --progress=plain)
    Bon ordre :    #6 [2/6] WORKDIR CACHED | #7 [3/6] COPY requirements.txt CACHED | #8 [4/6] RUN pip install CACHED
                   #9 [5/6] COPY api/ DONE 1.1s | #10 [6/6] COPY models/ DONE 0.0s | export DONE 0.2s   -> ~1.3 s
    Mauvais ordre (1er build) :  #7 [3/4] COPY . . DONE 0.0s | #8 [4/4] RUN pip install DONE 95.6s | export DONE 14.4s
    Mauvais ordre (apres modif) : #7 [3/4] COPY . . DONE 0.3s | #8 [4/4] RUN pip install DONE 105.2s | export DONE 14.1s -> ~120 s

## Etape 10 - Transport sans registre
    avant : ID=7aba2d50e2ea 696MB
    tar : 152 Mo
    docker rmi fraude-api:1.0 ; docker load -i fraude-api-1.0.tar -> Loaded image: fraude-api:1.0
    apres : ID=7aba2d50e2ea 696MB

## Etape 13 - Deploiement (kubectl get pods, toutes les 2 s)
    15:37:01 fraude-api-7b597b698c-c6f96 0/1 ContainerCreating
    15:37:03 fraude-api-7b597b698c-c6f96 0/1 Running
    15:37:12 fraude-api-7b597b698c-c6f96 1/1 Running
    15:37:12 fraude-api-7b597b698c-pm474 1/1 Running
    Warning Unhealthy 12s (x2 over 12s) kubelet Readiness probe failed: Get "http://10.244.0.6:8000/health": dial tcp 10.244.0.6:8000: connect: connection refused

## Etape 14 - Appel dans le cluster (kubectl port-forward service/fraude-api 8085:80)
    {"statut":"ok","version":"1.0","hote":"fraude-api-7b597b698c-pm474"}
    {"fraude":true,"probabilite":0.8899,"version":"1.0","hote":"fraude-api-7b597b698c-pm474"}

## Etape 15 - Repartition (2 pods, 10 s)
    15:37:27 {'v1.0': 30} pods: 2 erreurs: 0
    15:37:29 {'v1.0': 30} pods: 2 erreurs: 0
    15:37:32 {'v1.0': 31} pods: 2 erreurs: 0
    15:37:34 {'v1.0': 30} pods: 2 erreurs: 0
    15:37:36 {'v1.0': 30} pods: 2 erreurs: 0
    reponses par pod : {'fraude-api-7b597b698c-pm474': 76, 'fraude-api-7b597b698c-c6f96': 75}

## Etape 16 - 4 pods (prets en 13 s)
    fraude-api-7b597b698c-shr2v 0/1 0s   |  fraude-api-7b597b698c-xsmsl 0/1 0s
    15:37:52 {'v1.0': 29} pods: 4 erreurs: 0
    15:37:54 {'v1.0': 30} pods: 4 erreurs: 0
    15:37:56 {'v1.0': 30} pods: 4 erreurs: 0
    reponses par pod : {'...c6f96': 24, '...pm474': 22, '...xsmsl': 24, '...shr2v': 19}

## Etape 17 - Auto-reparation (pod recree et pret en 12 s)
    avant : c6f96 1/1 57s | pm474 1/1 58s | shr2v 1/1 20s | xsmsl 1/1 20s
    pod "fraude-api-7b597b698c-c6f96" deleted
    juste apres : lkklf 0/1 7s | pm474 1/1 65s | shr2v 1/1 27s | xsmsl 1/1 27s
    12 s plus tard : lkklf 1/1 13s | pm474 1/1 71s | shr2v 1/1 33s | xsmsl 1/1 33s

## Etape 18 - Mise a jour 1.0 -> 2.0 sous charge (avec preStop)
```
15:38:57 {'v1.0': 30} pods: 2 erreurs: 0
15:38:59 {'v1.0': 30} pods: 2 erreurs: 0
15:39:01 {'v1.0': 30} pods: 2 erreurs: 0
15:39:03 {'v1.0': 29} pods: 2 erreurs: 0
15:39:05 {'v1.0': 30} pods: 2 erreurs: 0
15:39:07 {'v1.0': 31} pods: 2 erreurs: 0
15:39:09 {'v1.0': 30} pods: 2 erreurs: 0
15:39:11 {'v1.0': 31} pods: 2 erreurs: 0
15:39:13 {'v1.0': 30} pods: 2 erreurs: 0
15:39:15 {'v1.0': 24, 'v2.0': 6} pods: 3 erreurs: 0
15:39:17 {'v2.0': 15, 'v1.0': 15} pods: 2 erreurs: 0
15:39:19 {'v2.0': 17, 'v1.0': 13} pods: 2 erreurs: 0
15:39:21 {'v2.0': 15, 'v1.0': 15} pods: 2 erreurs: 0
15:39:23 {'v2.0': 15, 'v1.0': 14} pods: 2 erreurs: 0
15:39:25 {'v2.0': 21, 'v1.0': 9} pods: 3 erreurs: 0
15:39:28 {'v2.0': 28, 'v1.0': 1} pods: 3 erreurs: 0
15:39:30 {'v2.0': 30} pods: 2 erreurs: 0
15:39:32 {'v2.0': 30} pods: 2 erreurs: 0
15:39:34 {'v2.0': 29} pods: 2 erreurs: 0
15:39:36 {'v2.0': 30} pods: 2 erreurs: 0
reponses par pod : {'fraude-api-7b597b698c-xsmsl': 152, 'fraude-api-7b597b698c-pm474': 210, 'fraude-api-5646748c6d-mfdbz': 162, 'fraude-api-5646748c6d-46mdn': 74}
pod "client" deleted from default namespace
```
    598 requetes reussies, 0 erreur

## Essai facultatif - meme mise a jour SANS preStop (2.0 -> 1.0)
```
15:40:40 {'v2.0': 10} pods: 2 erreurs: 0
15:40:42 {'v2.0': 12} pods: 2 erreurs: 0
15:40:44 {'v2.0': 10} pods: 2 erreurs: 0
15:40:46 {'v2.0': 9} pods: 2 erreurs: 0
15:40:48 {'v2.0': 13} pods: 2 erreurs: 0
15:40:50 {'v2.0': 13} pods: 2 erreurs: 0
15:40:52 {'v2.0': 13} pods: 2 erreurs: 0
15:40:54 {'v2.0': 12} pods: 2 erreurs: 0
15:40:56 {'v2.0': 12} pods: 2 erreurs: 0
15:40:58 {'v2.0': 14} pods: 2 erreurs: 0
15:41:00 {'v2.0': 13} pods: 2 erreurs: 0
15:41:02 {'v2.0': 12} pods: 2 erreurs: 0
15:41:04 {'v2.0': 13} pods: 2 erreurs: 0
15:41:06 {'v2.0': 14} pods: 2 erreurs: 0
15:41:09 {'v2.0': 8, 'v1.0': 2} pods: 3 erreurs: 7
15:41:11 {'v1.0': 8, 'v2.0': 6} pods: 2 erreurs: 0
15:41:13 {'v2.0': 5, 'v1.0': 4} pods: 2 erreurs: 0
15:41:15 {'v2.0': 10, 'v1.0': 4} pods: 2 erreurs: 0
15:41:17 {'v1.0': 4, 'v2.0': 10} pods: 2 erreurs: 0
15:41:19 {'v1.0': 10, 'v2.0': 5} pods: 2 erreurs: 0
reponses par pod : {'fraude-api-7f6f78cf46-zxzjf': 123, 'fraude-api-7f6f78cf46-gh5gw': 91, 'fraude-api-7f5cc54f5f-lc48d': 32}
pod "client" deleted from default namespace
```
    246 requetes reussies, 7 erreurs

## Etape 19 - Version 2.1 en panne puis retour arriere
    kubectl rollout status deployment/fraude-api --timeout=40s
    error: timed out waiting for the condition
    fraude-api-5646748c6d-2gqbt   1/1   Running   0             70s
    fraude-api-5646748c6d-77lpg   1/1   Running   0             92s
    fraude-api-5d84bf5589-4mkmh   0/1   Error     2 (28s ago)   41s
    FileNotFoundError: [Errno 2] No such file or directory: 'models/modele.pkl'
    kubectl rollout undo deployment/fraude-api -> deployment "fraude-api" successfully rolled out
```
15:43:54 {'v2.0': 7} pods: 2 erreurs: 0
15:43:56 {'v2.0': 14} pods: 2 erreurs: 0
15:43:58 {'v2.0': 12} pods: 2 erreurs: 0
15:44:00 {'v2.0': 15} pods: 2 erreurs: 0
15:44:02 {'v2.0': 18} pods: 2 erreurs: 0
15:44:05 {'v2.0': 13} pods: 2 erreurs: 0
15:44:07 {'v2.0': 14} pods: 2 erreurs: 0
15:44:09 {'v2.0': 16} pods: 2 erreurs: 0
15:44:11 {'v2.0': 16} pods: 2 erreurs: 0
15:44:13 {'v2.0': 14} pods: 2 erreurs: 0
15:44:15 {'v2.0': 14} pods: 2 erreurs: 0
15:44:17 {'v2.0': 18} pods: 2 erreurs: 0
15:44:19 {'v2.0': 18} pods: 2 erreurs: 0
15:44:21 {'v2.0': 16} pods: 2 erreurs: 0
15:44:23 {'v2.0': 14} pods: 2 erreurs: 0
15:44:25 {'v2.0': 14} pods: 2 erreurs: 0
15:44:27 {'v2.0': 15} pods: 2 erreurs: 0
15:44:30 {'v2.0': 14} pods: 2 erreurs: 0
15:44:32 {'v2.0': 16} pods: 2 erreurs: 0
15:44:34 {'v2.0': 13} pods: 2 erreurs: 0
15:44:36 {'v2.0': 15} pods: 2 erreurs: 0
15:44:38 {'v2.0': 15} pods: 2 erreurs: 0
15:44:40 {'v2.0': 11} pods: 2 erreurs: 0
15:44:42 {'v2.0': 20} pods: 2 erreurs: 0
reponses par pod : {'fraude-api-5646748c6d-2gqbt': 192, 'fraude-api-5646748c6d-77lpg': 160}
pod "client" deleted from default namespace
```
    352 requetes reussies, toutes en v2.0, 0 erreur
