"""Relevancia e metricas do artigo (Secoes 2.1, 4.1 e 4.3.1).

relevancia: phi(y) = 1 - rho_j, com rho_j da Eq. 2 num histograma de larguras iguais
    sobre o dominio do alvo (Secao 4.1). O numero de intervalos k nao e dado no artigo;
    a equipe escolheu k comparando a porcentagem de raros com a Tabela 7.
rmse_phi: so os casos com phi >= limiar (0,9 no artigo), cada erro multiplicado pela
    relevancia (Secao 2.1). O artigo nao da o denominador; usamos o numero desses casos.
sera: area sob SER_t = soma dos erros quadraticos dos casos com phi >= t, t de 0 a 1
    (Ribeiro e Moniz, 2020). Normalizada como na Secao 4.3.1: SER_t / SER_0.
"""
import numpy as np


def relevancia(y, k):
    y = np.asarray(y, dtype=float)
    lo, hi = y.min(), y.max()
    w = (hi - lo) / k if hi > lo else 1.0
    idx = np.clip(((y - lo) / w).astype(int), 0, k - 1)
    cont = np.bincount(idx, minlength=k).astype(float)
    return 1.0 - cont[idx] / cont.max()


def rmse(y, p):
    y, p = np.asarray(y, float), np.asarray(p, float)
    return float(np.sqrt(np.mean((p - y) ** 2)))


def rmse_phi(y, p, phi, limiar=0.9):
    y, p, phi = np.asarray(y, float), np.asarray(p, float), np.asarray(phi, float)
    m = phi >= limiar
    if not m.any():
        return float("nan")
    return float(np.sqrt(np.mean(phi[m] * (p[m] - y[m]) ** 2)))


def sera(y, p, phi, passos=1000, normalizar=True):
    y, p, phi = np.asarray(y, float), np.asarray(p, float), np.asarray(phi, float)
    e = (p - y) ** 2
    ordem = np.argsort(phi)
    phi_ord, e_ord = phi[ordem], e[ordem]
    sufixo = np.concatenate([np.cumsum(e_ord[::-1])[::-1], [0.0]])  # soma de e com phi >= phi_ord[i]
    t = np.linspace(0.0, 1.0, passos + 1)
    ser = sufixo[np.searchsorted(phi_ord, t, side="left")]
    if normalizar:
        ser = ser / ser[0] if ser[0] > 0 else ser
    return float(np.sum((ser[:-1] + ser[1:]) / 2.0) / passos)
