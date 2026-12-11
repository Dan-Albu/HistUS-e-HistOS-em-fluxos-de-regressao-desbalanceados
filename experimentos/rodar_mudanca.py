"""Q3 (proposta): a regiao rara muda de lugar no meio do fluxo. O histograma se adapta?

Base: sintetica do Apendice A com mudanca na metade (histstream.dados.sintetica_com_mudanca):
antes, o bloco central [350, 650] e raro e o bloco [150, 350] e frequente; depois, o
contrario. A relevancia de avaliacao e calculada separadamente em cada metade (cada
conceito tem a sua raridade). Escolhas da equipe: o artigo nao avalia este cenario.
Saidas: resultados/mudanca_segmentos.csv e resultados/mudanca_janelas.csv
"""
import os
import sys

import numpy as np
import pandas as pd

RAIZ = os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir))
sys.path.insert(0, RAIZ)

from histstream.dados import sintetica_com_mudanca          # noqa: E402
from histstream.amostragem import preparar_instancias, executar  # noqa: E402
from histstream.metricas import relevancia, rmse, rmse_phi, sera  # noqa: E402

N, JANELA, K, LIMIAR, N_REP = 20000, 1000, 100, 0.9, 10
CONFIGS = [("base", 0)] + [(m, b) for m in ("histus", "histos") for b in (1, 4, 16)]


def main():
    X, y, reg = sintetica_com_mudanca(n=N, ruido=10.0, semente=0)
    meio = N // 2
    phi = np.concatenate([relevancia(y[:meio], K), relevancia(y[meio:], K)])
    schema, insts = preparar_instancias(X, y)
    seg, jan = [], []
    for aprendiz in ("FIMT-DD", "TargetMean"):
        for metodo, beta in CONFIGS:
            for s in (range(1) if metodo == "base" else range(N_REP)):
                r = executar(insts, y, schema, aprendiz, metodo, beta=beta, semente=s,
                             guardar_p=(metodo != "base"))
                i0 = r["ini_teste"]
                t = np.arange(i0, N)
                yt, pt, ph = y[i0:], r["pred"], phi[i0:]
                for nome, m in (("antes", t < meio), ("depois", t >= meio)):
                    seg.append({"aprendiz": aprendiz, "metodo": metodo, "beta": beta, "semente": s,
                                "trecho": nome, "rmse": rmse(yt[m], pt[m]),
                                "rmse_phi": rmse_phi(yt[m], pt[m], ph[m], LIMIAR),
                                "sera_bruta": sera(yt[m], pt[m], ph[m], normalizar=False),
                                "passos": r["passos"]})
                for w0 in range(i0, N, JANELA):
                    m = (t >= w0) & (t < w0 + JANELA)
                    linha = {"aprendiz": aprendiz, "metodo": metodo, "beta": beta, "semente": s,
                             "inicio": w0, "rmse_phi": rmse_phi(yt[m], pt[m], ph[m], LIMIAR),
                             "rmse": rmse(yt[m], pt[m])}
                    if r["probs"] is not None:
                        pr = r["probs"][w0:w0 + JANELA]
                        rg = reg[w0:w0 + JANELA]
                        linha["p_central"] = float(np.nanmean(pr[rg == 2])) if (rg == 2).any() else np.nan
                        linha["p_bloco1"] = float(np.nanmean(pr[rg == 1])) if (rg == 1).any() else np.nan
                    jan.append(linha)
        print("ok", aprendiz, flush=True)
    pd.DataFrame(seg).to_csv(os.path.join(RAIZ, "resultados", "mudanca_segmentos.csv"), index=False)
    pd.DataFrame(jan).to_csv(os.path.join(RAIZ, "resultados", "mudanca_janelas.csv"), index=False)


if __name__ == "__main__":
    main()
