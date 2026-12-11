"""Resume resultados/execucoes.csv: tabelas (markdown) e testes estatisticos.

SERA: reportamos a SERA bruta dividida pelo erro total (SER em t = 0) do Baseline da mesma
base e aprendiz. Assim ela fica sem escala (Secao 4.3.1) e a comparacao entre metodos e a
mesma da SERA original de Ribeiro e Moniz (2020).
Testes: Wilcoxon de postos sinalizados (bicaudal, 5%) das 10 execucoes contra o valor do
Baseline (deterministico); Friedman e Nemenyi sobre os postos medios em 10 blocos
(5 bases x 2 aprendizes), como na Secao 4 do artigo.
"""
import json
import os

import numpy as np
import pandas as pd
from scipy import stats

RAIZ = os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir))
RES = os.path.join(RAIZ, "resultados")
TAB = os.path.join(RES, "tabelas")
BASES = ["sintetica-apA", "energydata-complete", "california", "fried", "mv"]
NOME_BASE = {"sintetica-apA": "Sintética (Ap. A)", "energydata-complete": "energydata-complete",
             "california": "california", "fried": "fried", "mv": "mv"}
APRENDIZES = ["FIMT-DD", "TargetMean"]
METRICAS = ["rmse_phi", "sera", "rmse"]
NOME_MET = {"rmse_phi": "RMSE$_\\phi$", "sera": "SERA", "rmse": "RMSE"}
Q_NEMENYI = {2: 1.960, 3: 2.343, 4: 2.569, 5: 2.728, 6: 2.850, 7: 2.949, 8: 3.031, 9: 3.102, 10: 3.164}


def fmt(v, casas=3):
    if not np.isfinite(v):
        return "–"
    a = abs(v)
    if a >= 1000:
        s = f"{v:,.0f}"
    elif a >= 100:
        s = f"{v:.1f}"
    elif a >= 10:
        s = f"{v:.2f}"
    else:
        s = f"{v:.{casas}f}"
    return s.replace(",", "X").replace(".", ",").replace("X", ".")


def casas(v):
    a = abs(v)
    return 0 if a >= 1000 else 1 if a >= 100 else 2 if a >= 10 else 3


def fmt_par(m, dp):
    """Media e desvio com o mesmo numero de casas decimais."""
    c = casas(m)
    um = lambda v: (f"{v:,.{c}f}").replace(",", "X").replace(".", ",").replace("X", ".")
    return f"{um(m)} ± {um(dp)}"


def carregar():
    d = pd.read_csv(os.path.join(RES, "execucoes.csv"))
    base = d[d.metodo == "base"].set_index(["base", "aprendiz"])
    ser0 = (base.n_teste * base.rmse ** 2)
    d["sera"] = d.apply(lambda r: r.sera_bruta / ser0.loc[(r.base, r.aprendiz)], axis=1)
    d["passos_ex"] = d.passos / (d.n - (0.15 * d.n).astype(int))
    return d


def teste(valores, ref):
    """Wilcoxon bicaudal das execucoes contra o valor do Baseline: +1 melhor, -1 pior, 0 empate."""
    v = np.asarray(valores, float)
    dif = v - ref
    if np.allclose(dif, 0):
        return 0, 1.0
    p = stats.wilcoxon(dif).pvalue
    if p < 0.05:
        return (1 if np.median(dif) < 0 else -1), p
    return 0, p


def resumo(d):
    """Media, desvio, razao ao Baseline e teste por (base, aprendiz, metodo, beta, alpha)."""
    linhas = []
    b = d[d.metodo == "base"].set_index(["base", "aprendiz"])
    for (base, ap, met, beta, alpha), g in d[d.metodo != "base"].groupby(
            ["base", "aprendiz", "metodo", "beta", "alpha"], dropna=False):
        lin = {"base": base, "aprendiz": ap, "metodo": met, "beta": beta, "alpha": alpha,
               "passos_ex": g.passos_ex.mean()}
        for m in METRICAS:
            ref = b.loc[(base, ap), m]
            lin[m] = g[m].mean()
            lin[m + "_dp"] = g[m].std()
            lin[m + "_razao"] = g[m].mean() / ref
            lin[m + "_sig"], lin[m + "_p"] = teste(g[m], ref)
        linhas.append(lin)
    return pd.DataFrame(linhas)


def tabela_principal(d, r, ap):
    """Configuracao do artigo (beta = 4, alpha = 1,02): Baseline, HistUS e HistOS."""
    b = d[d.metodo == "base"].set_index(["base", "aprendiz"])
    cab = ("| Base | Métrica | Baseline | HistUS | HistOS |\n|---|---|---:|---:|---:|\n")
    corpo = []
    for base in BASES:
        for i, m in enumerate(METRICAS):
            cel = [NOME_BASE[base] if i == 0 else "", NOME_MET[m], fmt(b.loc[(base, ap), m])]
            for met in ("histus", "histos"):
                x = r[(r.base == base) & (r.aprendiz == ap) & (r.metodo == met) & (r.beta == 4)
                      & ((r.alpha == 1.02) | r.alpha.isna())].iloc[0]
                marca = {1: " ▲", -1: " ▼", 0: ""}[x[m + "_sig"]]
                cel.append(f"{fmt_par(x[m], x[m + '_dp'])}{marca}")
            corpo.append("| " + " | ".join(cel) + " |")
    return cab + "\n".join(corpo) + "\n"


def vitorias(r):
    """Contagem de vitorias e derrotas significativas na configuracao do artigo."""
    out = {}
    for ap in APRENDIZES:
        for met in ("histus", "histos"):
            x = r[(r.aprendiz == ap) & (r.metodo == met) & (r.beta == 4) & ((r.alpha == 1.02) | r.alpha.isna())]
            out[f"{ap}/{met}"] = {m: [int((x[m + "_sig"] == 1).sum()), int((x[m + "_sig"] == -1).sum())]
                                  for m in METRICAS}
    return out


def friedman(d, metodo):
    """Postos medios do Baseline e de cada beta (alpha = 1,02), em 10 blocos."""
    cols = ["Baseline"] + [f"β={b:g}" for b in [0.5, 1, 2, 4, 8, 16]]
    res = {}
    for m in METRICAS:
        blocos = []
        for base in BASES:
            for ap in APRENDIZES:
                g = d[(d.base == base) & (d.aprendiz == ap)]
                v = [g[g.metodo == "base"][m].iloc[0]]
                for beta in [0.5, 1, 2, 4, 8, 16]:
                    v.append(g[(g.metodo == metodo) & (g.beta == beta) & ((g.alpha == 1.02) | g.alpha.isna())][m].mean())
                blocos.append(v)
        M = np.array(blocos)
        postos = np.apply_along_axis(stats.rankdata, 1, M)
        chi = stats.friedmanchisquare(*M.T)
        k, n = M.shape[1], M.shape[0]
        cd = Q_NEMENYI[k] * np.sqrt(k * (k + 1) / (6 * n))
        res[m] = {"postos": dict(zip(cols, postos.mean(0).round(2))), "p": float(chi.pvalue), "cd": float(cd)}
    return res


def controle(d):
    """HistOS contra o controle que treina o mesmo numero de vezes sem olhar a raridade."""
    linhas = []
    for base in BASES:
        for ap in APRENDIZES:
            for beta in (4, 0.5):
                g = d[(d.base == base) & (d.aprendiz == ap)]
                os_ = g[(g.metodo == "histos") & (g.beta == beta) & (g.alpha == 1.02)].sort_values("semente")
                rp = g[(g.metodo == "repete") & (g.beta == beta)].sort_values("semente")
                lin = {"base": base, "aprendiz": ap, "beta": beta, "passos_ex": rp.reps.iloc[0]}
                for m in METRICAS:
                    dif = os_[m].to_numpy() - rp[m].to_numpy()
                    p = stats.wilcoxon(dif).pvalue if not np.allclose(dif, 0) else 1.0
                    lin[m + "_os"], lin[m + "_rep"] = os_[m].mean(), rp[m].mean()
                    lin[m + "_sig"] = (1 if np.median(dif) < 0 else -1) if p < 0.05 else 0
                linhas.append(lin)
    return pd.DataFrame(linhas)


def tabela_controle(c, ap):
    cab = ("| Base | β | Passos por exemplo | RMSE$_\\phi$ HistOS | RMSE$_\\phi$ controle | "
           "RMSE HistOS | RMSE controle |\n|---|---:|---:|---:|---:|---:|---:|\n")
    corpo = []
    for _, x in c[c.aprendiz == ap].iterrows():
        mk = lambda s: {1: " ▲", -1: " ▼", 0: ""}[s]
        corpo.append(f"| {NOME_BASE[x.base]} | {fmt(x.beta, 1)} | {fmt(x.passos_ex, 2)} | "
                     f"{fmt(x.rmse_phi_os)}{mk(x.rmse_phi_sig)} | {fmt(x.rmse_phi_rep)} | "
                     f"{fmt(x.rmse_os)}{mk(x.rmse_sig)} | {fmt(x.rmse_rep)} |")
    return cab + "\n".join(corpo) + "\n"


def tabela_alpha(r, ap):
    cab = "| Base | α | Passos por exemplo | RMSE$_\\phi$ (razão) | SERA (razão) | RMSE (razão) |\n|---|---:|---:|---:|---:|---:|\n"
    corpo = []
    for base in BASES:
        for i, a in enumerate([1.02, 1.10, 1.20, 1.40]):
            x = r[(r.base == base) & (r.aprendiz == ap) & (r.metodo == "histos") & (r.beta == 4)
                  & (np.isclose(r.alpha, a))].iloc[0]
            mk = lambda s: {1: " ▲", -1: " ▼", 0: ""}[s]
            corpo.append(f"| {NOME_BASE[base] if i == 0 else ''} | {fmt(a, 2)} | {fmt(x.passos_ex, 2)} | "
                         f"{fmt(x.rmse_phi_razao)}{mk(x.rmse_phi_sig)} | {fmt(x.sera_razao)}{mk(x.sera_sig)} | "
                         f"{fmt(x.rmse_razao)}{mk(x.rmse_sig)} |")
    return cab + "\n".join(corpo) + "\n"


def melhores_beta(r):
    """Para cada base e aprendiz: beta que minimiza cada metrica (alpha = 1,02)."""
    out = []
    for base in BASES:
        for ap in APRENDIZES:
            for met in ("histus", "histos"):
                g = r[(r.base == base) & (r.aprendiz == ap) & (r.metodo == met)
                      & ((r.alpha == 1.02) | r.alpha.isna())]
                lin = {"base": base, "aprendiz": ap, "metodo": met}
                for m in METRICAS:
                    lin[m] = float(g.loc[g[m].idxmin(), "beta"])
                out.append(lin)
    return pd.DataFrame(out)


def main():
    os.makedirs(TAB, exist_ok=True)
    d = carregar()
    r = resumo(d)
    r.to_csv(os.path.join(RES, "resumo_configuracoes.csv"), index=False)
    for ap in APRENDIZES:
        tag = ap.replace("-", "").lower()
        open(os.path.join(TAB, f"principal_{tag}.md"), "w").write(tabela_principal(d, r, ap))
        open(os.path.join(TAB, f"alpha_{tag}.md"), "w").write(tabela_alpha(r, ap))
    c = controle(d)
    c.to_csv(os.path.join(RES, "controle.csv"), index=False)
    for ap in APRENDIZES:
        open(os.path.join(TAB, f"controle_{ap.replace('-', '').lower()}.md"), "w").write(tabela_controle(c, ap))
    mb = melhores_beta(r)
    mb.to_csv(os.path.join(RES, "melhor_beta.csv"), index=False)
    info = {"vitorias_beta4": vitorias(r), "friedman_histos": friedman(d, "histos"),
            "friedman_histus": friedman(d, "histus")}
    json.dump(info, open(os.path.join(RES, "estatisticas.json"), "w"), indent=1, ensure_ascii=False)
    print(json.dumps(info, indent=1, ensure_ascii=False))
    print(mb.to_string())


if __name__ == "__main__":
    main()
