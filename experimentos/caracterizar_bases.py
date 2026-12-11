"""Tabela das bases e separacao da probabilidade (p medio dos raros e dos frequentes, beta = 4)."""
import os
import sys

import numpy as np
import pandas as pd

RAIZ = os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir))
sys.path.insert(0, RAIZ)
from histstream.dados import carregar, sintetica_apendice_a, RAROS_TABELA7  # noqa: E402
from histstream.metricas import relevancia  # noqa: E402
from histstream.pid import PiD  # noqa: E402

linhas = []
for b in ["sintetica-apA", "energydata-complete", "california", "fried", "mv"]:
    if b == "sintetica-apA":
        X, y, _ = sintetica_apendice_a(n=20000, ruido=10.0, semente=0)
    else:
        X, y = carregar(b)
    phi = relevancia(y, 100)
    pid, pr, pf = PiD(), [], []
    n_aq = int(0.15 * len(y))
    for t, v in enumerate(y):
        pid.update(v)
        if t >= n_aq:
            (pr if phi[t] >= 0.9 else pf).append(pid.probability(v, 4))
    pid._build_l2()
    l2 = np.array(pid.l2)
    off = np.bincount(np.clip(((y - pid.lo) / ((pid.hi - pid.lo) / 100)).astype(int), 0, 99), minlength=100)
    i0 = n_aq + int(0.20 * len(y))
    linhas.append({"base": b, "n": len(y), "atributos": X.shape[1],
                   "pct_raros": 100 * np.mean(phi >= 0.9), "tabela7": RAROS_TABELA7.get(b, np.nan),
                   "raros_teste": int((phi[i0:] >= 0.9).sum()), "p_raros": np.mean(pr), "p_freq": np.mean(pf),
                   "corr_camada2": np.corrcoef(l2, off)[0, 1], "intervalos_l1": len(pid.counts)})
d = pd.DataFrame(linhas)
d.to_csv(os.path.join(RAIZ, "resultados", "bases.csv"), index=False)
print(d.round(3).to_string())
