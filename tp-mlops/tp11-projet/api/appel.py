"""Appelle l'API et affiche le code HTTP puis la reponse."""
import sys

import requests

methode, url, args = sys.argv[1].upper(), sys.argv[2], sys.argv[3:]
entetes = {}
if "--cle" in args:
    i = args.index("--cle")
    entetes["X-API-Key"] = args[i + 1]
    args = args[:i] + args[i + 2:]


def valeur(texte):
    for conversion in (int, float):
        try:
            return conversion(texte)
        except ValueError:
            pass
    return texte


corps = {"montant": 1800, "anciennete": 30, "freq_24h": 4, "nuit": 1}
for a in args:
    champ, texte = a.split("=", 1)
    corps[champ] = valeur(texte)

r = requests.request(methode, url, headers=entetes, timeout=10, verify="certs/client.pem",
                     json=corps if methode == "POST" else None)
print(r.status_code, r.reason)
print(r.text[:400])
