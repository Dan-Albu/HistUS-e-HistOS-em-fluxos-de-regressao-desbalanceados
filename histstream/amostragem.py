"""HistUS e HistOS (Algoritmos 1 e 2 do artigo) com avaliacao prequencial 15/20/65.

Fases (Secao 4.3.1 e Algoritmos 1 e 2):
    aquecimento (15%): so atualiza o histograma (PiD);
    treino (20%):      atualiza o PiD e treina com a amostragem, sem avaliar;
    teste (65%):       preve primeiro (avaliacao), depois atualiza o PiD e treina.
Metodos:
    "base"    treina uma vez com todo exemplo (Baseline do artigo);
    "histus"  treina se r <= p, com p = exp(-beta * rho);
    "histos"  treina uma vez e repete enquanto r <= p, fazendo p <- p / alpha;
    "repete"  controle da equipe: treina cada exemplo `reps` vezes em media (parte inteira
              sempre, parte fracionaria por sorteio), sem olhar a raridade. Serve para
              separar o efeito de "treinar mais" do efeito de "escolher os raros".
Cada execucao usa o seu proprio gerador aleatorio (random.Random(semente)), separado da
geracao dos dados.
"""
import math
import random
import time

import numpy as np

from .pid import PiD


def preparar_instancias(X, y):
    """Converte (X, y) em instancias do CapyMOA uma unica vez (reaproveitadas)."""
    from capymoa.stream import NumpyStream
    s = NumpyStream(np.asarray(X, float), np.asarray(y, float), target_type="numeric")
    insts = []
    while s.has_more_instances():
        insts.append(s.next_instance())
    return s.get_schema(), insts


def criar_aprendiz(nome, schema):
    from capymoa.regressor import FIMTDD, TargetMean
    if nome == "FIMT-DD":
        return FIMTDD(schema, random_seed=1)
    if nome == "TargetMean":
        return TargetMean(schema)
    raise ValueError(nome)


def executar(insts, y, schema, aprendiz, metodo, beta=4.0, alpha=1.02, semente=0, reps=1.0,
             frac_aquec=0.15, frac_treino=0.20, pid_kw=None, guardar_p=False):
    rng = random.Random(semente)
    modelo = criar_aprendiz(aprendiz, schema)
    pid = PiD(**(pid_kw or {}))
    n = len(insts)
    n_aq = int(frac_aquec * n)
    ini_teste = n_aq + int(frac_treino * n)
    pred = np.empty(n - ini_teste)
    probs = np.full(n, np.nan) if guardar_p else None
    passos = 0
    t0 = time.time()
    for t in range(n):
        inst, yt = insts[t], y[t]
        if t >= ini_teste:
            pred[t - ini_teste] = modelo.predict(inst)
        pid.update(yt)
        if t < n_aq:
            continue
        if metodo == "base":
            modelo.train(inst)
            passos += 1
            continue
        if metodo == "repete":
            k = int(reps) + (1 if rng.random() < reps - int(reps) else 0)
            for _ in range(k):
                modelo.train(inst)
            passos += k
            continue
        p = pid.probability(yt, beta)
        if guardar_p:
            probs[t] = p
        if metodo == "histus":
            if rng.random() <= p:
                modelo.train(inst)
                passos += 1
        elif metodo == "histos":
            modelo.train(inst)
            passos += 1
            while rng.random() <= p:
                modelo.train(inst)
                passos += 1
                p /= alpha
        else:
            raise ValueError(metodo)
    return {"pred": pred, "ini_teste": ini_teste, "passos": passos,
            "segundos": time.time() - t0, "probs": probs}
