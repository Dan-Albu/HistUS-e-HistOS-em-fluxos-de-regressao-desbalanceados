"""Bases usadas no projeto.

Sintetica do Apendice A (recriacao aproximada): 1 atributo x, alvo y em [0, 1000];
95% frequentes em [150, 350] e [650, 850], com relacao quadratica (y = 0,001 x^2 + c);
5% raros na cauda inferior [0, 150], no centro [350, 650] e na cauda superior [850, 1000],
com relacoes cubicas. O artigo da as formas das funcoes (Eqs. 4 a 6), mas nao todas as
constantes, as faixas de x nem o tamanho da base: os valores abaixo sao escolhas da equipe,
feitas para que cada regiao de y venha de uma faixa propria de x (o raro e previsivel
pelo x, como no Apendice A) e para que as curvas sejam continuas.

Bases reais (Tabela 7 do artigo): energydata-complete, california, fried
(FriedmanArtificialDomain) e mv. Nenhum pre-processamento alem de retirar a coluna de
data da energydata-complete, que nao e numerica (Secao 4.3.1: atributos na forma original).
"""
import os
import numpy as np
import pandas as pd

AQUI = os.path.dirname(os.path.abspath(__file__))
PASTA_DADOS = os.path.join(AQUI, os.pardir, "dados")

# regioes do Apendice A: (nome, faixa de x, funcao de x, raro?)
_X1 = (150 / 1e-4) ** (1 / 3)            # 114,47: fim da cauda inferior (y = 1e-4 x^3 = 150)
_C1 = 150 - 1e-3 * _X1 ** 2              # continuidade em y = 150
_X2 = np.sqrt((350 - _C1) / 1e-3)        # fim do 1o bloco frequente (y = 350)
_H = (150 / 1e-5) ** (1 / 3)             # meia-largura do bloco raro central (246,6)
_XM = _X2 + _H                           # centro do bloco raro central
_X3 = _XM + _H                           # fim do bloco raro central (y = 650)
_C2 = 650 - 1e-3 * _X3 ** 2
_X4 = np.sqrt((850 - _C2) / 1e-3)        # fim do 2o bloco frequente (y = 850)
_X5 = _X4 + _X1                          # fim da cauda superior (y = 1000)

REGIOES = [
    ("rara_inferior", (0.0, _X1), lambda x: 1e-4 * x ** 3, True),
    ("frequente_1", (_X1, _X2), lambda x: 1e-3 * x ** 2 + _C1, False),
    ("rara_central", (_X2, _X3), lambda x: 1e-5 * (x - _XM) ** 3 + 500.0, True),
    ("frequente_2", (_X3, _X4), lambda x: 1e-3 * x ** 2 + _C2, False),
    ("rara_superior", (_X4, _X5), lambda x: 850.0 + 1e-4 * (x - _X4) ** 3, True),
]
PESOS_PADRAO = [0.05 / 3, 0.475, 0.05 / 3, 0.475, 0.05 / 3]


def sintetica_apendice_a(n=20000, ruido=10.0, semente=0, pesos=None):
    rng = np.random.default_rng(semente)
    pesos = np.asarray(PESOS_PADRAO if pesos is None else pesos, float)
    reg = rng.choice(len(REGIOES), size=n, p=pesos / pesos.sum())
    x = np.empty(n)
    y = np.empty(n)
    for r, (_, (a, b), f, _) in enumerate(REGIOES):
        m = reg == r
        x[m] = rng.uniform(a, b, m.sum())
        y[m] = f(x[m])
    y = y + rng.normal(0.0, ruido, n)
    return x.reshape(-1, 1), y, reg


def sintetica_com_mudanca(n=20000, ruido=10.0, semente=0):
    """Q3: na metade do fluxo, o bloco central deixa de ser raro e o 1o bloco frequente
    passa a ser raro (a regiao rara muda de lugar). Escolha da equipe."""
    p_antes = PESOS_PADRAO
    p_depois = [0.05 / 3, 0.05 / 3, 0.475, 0.475, 0.05 / 3]
    x1, y1, r1 = sintetica_apendice_a(n // 2, ruido, semente, p_antes)
    x2, y2, r2 = sintetica_apendice_a(n - n // 2, ruido, semente + 1, p_depois)
    return np.vstack([x1, x2]), np.concatenate([y1, y2]), np.concatenate([r1, r2])


def carregar(nome):
    """Devolve (X, y) de uma base real, na ordem original das linhas."""
    if nome == "energydata-complete":
        d = pd.read_csv(os.path.join(PASTA_DADOS, "energydata_complete.csv"))
        y = d["Appliances"].to_numpy(float)
        X = d.drop(columns=["date", "Appliances"]).to_numpy(float)
    elif nome == "california":
        d = pd.read_csv(os.path.join(PASTA_DADOS, "california.csv"))
        y = d.iloc[:, 0].to_numpy(float)
        X = d.iloc[:, 1:].to_numpy(float)
    elif nome in ("fried", "mv"):
        d = pd.read_csv(os.path.join(PASTA_DADOS, f"{nome}.tsv"), sep="\t")
        y = d["target"].to_numpy(float)
        X = d.drop(columns=["target"]).to_numpy(float)
    else:
        raise ValueError(nome)
    return X, y


BASES_REAIS = ["energydata-complete", "california", "fried", "mv"]
RAROS_TABELA7 = {"energydata-complete": 17.77, "california": 6.16, "fried": 1.98, "mv": 11.24}
