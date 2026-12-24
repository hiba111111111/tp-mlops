import numpy as np, pandas as pd
rng = np.random.default_rng(42)
n = 10000
montant = np.clip(rng.lognormal(5.5, 1.2, n), 5, 20000).astype(int)
anciennete = rng.integers(0, 61, n)          # mois
freq_24h = rng.poisson(2, n)
nuit = rng.integers(0, 2, n)
score = -6 + 0.0006*montant - 0.04*anciennete + 0.5*freq_24h + 1.2*nuit
p = 1 / (1 + np.exp(-score))
fraude = (rng.random(n) < p).astype(int)
df = pd.DataFrame({'montant': montant, 'anciennete': anciennete,
                   'freq_24h': freq_24h, 'nuit': nuit, 'fraude': fraude})
df.to_csv('data/transactions.csv', index=False)
print(df.shape, '| taux de fraude =', round(df.fraude.mean(), 4))
