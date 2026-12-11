"""Grades de beta e alpha (Q1 e Q2), com 10 repeticoes e o controle de passos.

Uso:  python experimentos/rodar_grade.py            (todas as bases e aprendizes)
      python experimentos/rodar_grade.py --rapido   (2 repeticoes, para testar)

Configuracoes (proposta enviada ao professor):
    Baseline (sem amostragem);
    HistUS e HistOS com beta em {0,5; 1; 2; 4; 8; 16} e alpha = 1,02   (Fig. 4 do artigo);
    HistOS com alpha em {1,02; 1,10; 1,20; 1,40} e beta = 4           (Fig. 5 do artigo);
    controle "repete": o mesmo numero medio de passos de treino do HistOS (beta = 4 e
    beta = 0,5, alpha = 1,02), mas sem olhar a raridade (proposta da equipe).
Cada configuracao com amostragem roda com 10 sementes (Secao 4.3.1: 10 execucoes).
Saida: resultados/execucoes.csv (uma linha por execucao).
"""
import argparse
import multiprocessing as mp
import os
import sys

import numpy as np
import pandas as pd

RAIZ = os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir))
sys.path.insert(0, RAIZ)

BETAS = [0.5, 1, 2, 4, 8, 16]
ALPHAS = [1.02, 1.10, 1.20, 1.40]
K_RELEVANCIA = 100
LIMIAR = 0.9


def carregar_base(nome):
    from histstream.dados import sintetica_apendice_a, carregar
    if nome == "sintetica-apA":
        X, y, _ = sintetica_apendice_a(n=20000, ruido=10.0, semente=0)
        return X, y
    return carregar(nome)


def tarefa(args):
    base, aprendiz, n_rep = args
    from histstream.amostragem import preparar_instancias, executar
    from histstream.metricas import relevancia, rmse, rmse_phi, sera

    X, y = carregar_base(base)
    phi = relevancia(y, K_RELEVANCIA)
    schema, insts = preparar_instancias(X, y)
    linhas = []

    def medir(metodo, beta, alpha, semente, reps=1.0):
        r = executar(insts, y, schema, aprendiz, metodo, beta=beta, alpha=alpha,
                     semente=semente, reps=reps)
        i0 = r["ini_teste"]
        yt, pt, ph = y[i0:], r["pred"], phi[i0:]
        linhas.append({
            "base": base, "aprendiz": aprendiz, "metodo": metodo,
            "beta": beta if metodo in ("histus", "histos") else np.nan,
            "alpha": alpha if metodo == "histos" else np.nan,
            "reps": reps if metodo == "repete" else np.nan,
            "semente": semente, "rmse": rmse(yt, pt), "rmse_phi": rmse_phi(yt, pt, ph, LIMIAR),
            "sera_bruta": sera(yt, pt, ph, normalizar=False),
            "sera_propria": sera(yt, pt, ph, normalizar=True),
            "passos": r["passos"], "n": len(y), "n_teste": len(yt),
            "n_raros_teste": int((ph >= LIMIAR).sum()), "segundos": r["segundos"]})
        return r["passos"]

    medir("base", 0.0, 1.0, 0)
    passos_os = {}
    for s in range(n_rep):
        for b in BETAS:
            medir("histus", b, 1.02, s)
            p = medir("histos", b, 1.02, s)
            passos_os.setdefault(b, []).append(p)
        for a in ALPHAS[1:]:
            medir("histos", 4, a, s)
    n_treinaveis = len(y) - int(0.15 * len(y))
    for b in (4, 0.5):
        reps = float(np.mean(passos_os[b])) / n_treinaveis
        for s in range(n_rep):
            medir("repete", b, 1.02, s, reps=reps)
            linhas[-1]["beta"] = b  # beta do HistOS cujo numero de passos foi igualado
    print(f"ok {base} {aprendiz}: {len(linhas)} execucoes", flush=True)
    return linhas


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--rapido", action="store_true")
    ap.add_argument("--processos", type=int, default=2)
    ap.add_argument("--saida", default=os.path.join(RAIZ, "resultados", "execucoes.csv"))
    a = ap.parse_args()
    n_rep = 2 if a.rapido else 10
    bases = ["sintetica-apA", "energydata-complete", "california", "fried", "mv"]
    aprendizes = ["FIMT-DD", "TargetMean"]
    # tarefas maiores primeiro, para equilibrar os processos
    tarefas = [(b, ap_, n_rep) for b in ["fried", "mv", "california", "energydata-complete", "sintetica-apA"]
               for ap_ in aprendizes]
    ctx = mp.get_context("spawn")
    with ctx.Pool(a.processos) as pool:
        partes = pool.map(tarefa, tarefas, chunksize=1)
    df = pd.DataFrame([l for p in partes for l in p])
    os.makedirs(os.path.dirname(a.saida), exist_ok=True)
    df.to_csv(a.saida, index=False)
    print("salvo", a.saida, len(df))


if __name__ == "__main__":
    main()
