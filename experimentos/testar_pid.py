"""Teste rapido: a 2a camada do PiD reproduz o histograma de larguras iguais da base inteira,
e a probabilidade separa raros de frequentes."""
import os
import sys

import numpy as np

RAIZ = os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir))
sys.path.insert(0, RAIZ)
from histstream.dados import sintetica_apendice_a  # noqa: E402
from histstream.pid import PiD  # noqa: E402
from histstream.metricas import relevancia  # noqa: E402

x, y, reg = sintetica_apendice_a()
pid = PiD()
for v in y:
    pid.update(v)
pid._build_l2()
off = np.bincount(np.clip(((y - pid.lo) / ((pid.hi - pid.lo) / 100)).astype(int), 0, 99), minlength=100)
corr = np.corrcoef(pid.l2, off)[0, 1]
phi = relevancia(y, 100)
p = np.array([pid.probability(v, 4) for v in y])
print(f"correlacao 2a camada x histograma da base inteira: {corr:.4f}")
print(f"P(i) media com beta = 4: raros {p[phi >= 0.9].mean():.2f}, frequentes {p[phi < 0.9].mean():.2f}")
assert corr > 0.99 and p[phi >= 0.9].mean() > 3 * p[phi < 0.9].mean()
print("ok")
