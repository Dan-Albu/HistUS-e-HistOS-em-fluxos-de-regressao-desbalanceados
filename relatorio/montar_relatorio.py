"""Preenche o modelo do relatorio com as tabelas geradas e compila PDF e DOCX (pandoc)."""
import json
import os
import subprocess

import numpy as np
import pandas as pd

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.abspath(os.path.join(AQUI, os.pardir))
RES = os.path.join(RAIZ, "resultados")
TAB = os.path.join(RES, "tabelas")
NOME = {"sintetica-apA": "Sintética (Ap. A)", "energydata-complete": "energydata-complete",
        "california": "california", "fried": "fried", "mv": "mv"}


def br(v, c):
    return f"{v:,.{c}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def tab_bases():
    d = pd.read_csv(os.path.join(RES, "bases.csv"))
    linhas = ["| Base | Exemplos | Atributos | % raros | % raros (Tabela 7) | Raros no teste | P(i) média nos raros | P(i) média nos frequentes |",
              "|---|---:|---:|---:|---:|---:|---:|---:|"]
    for _, r in d.iterrows():
        t7 = "–" if np.isnan(r.tabela7) else br(r.tabela7, 2)
        linhas.append(f"| {NOME[r.base]} | {br(r.n, 0)} | {r.atributos} | {br(r.pct_raros, 2)} | {t7} | "
                      f"{br(r.raros_teste, 0)} | {br(r.p_raros, 2)} | {br(r.p_freq, 2)} |")
    return "\n".join(linhas) + "\n"


def tab_friedman(info):
    cols = ["Baseline", "β=0.5", "β=1", "β=2", "β=4", "β=8", "β=16"]
    rot = {"Baseline": "Baseline", "β=0.5": "β = 0,5", "β=1": "β = 1", "β=2": "β = 2", "β=4": "β = 4",
           "β=8": "β = 8", "β=16": "β = 16"}
    mets = [("rmse_phi", "RMSE$_\\phi$"), ("sera", "SERA"), ("rmse", "RMSE")]
    cab = "| Configuração | " + " | ".join(f"{m} HistOS" for _, m in mets) + " | " + \
          " | ".join(f"{m} HistUS" for _, m in mets) + " |"
    linhas = [cab, "|---|" + "---:|" * 6]
    melhores = {}
    for met in ("histos", "histus"):
        for k, _ in mets:
            p = info[f"friedman_{met}"][k]["postos"]
            melhores[(met, k)] = min(p.values())
    for c in cols:
        cel = [rot[c]]
        for met in ("histos", "histus"):
            for k, _ in mets:
                v = info[f"friedman_{met}"][k]["postos"][c]
                s = br(v, 1)
                cel.append(f"**{s}**" if np.isclose(v, melhores[(met, k)]) else s)
        linhas.append("| " + " | ".join(cel) + " |")
    pl = ["p (Friedman)"]
    for met in ("histos", "histus"):
        for k, _ in mets:
            p = info[f"friedman_{met}"][k]["p"]
            pl.append("< 0,001" if p < 0.001 else br(p, 3))
    linhas.append("| " + " | ".join(pl) + " |")
    return "\n".join(linhas) + "\n"


def tab_mudanca():
    s = pd.read_csv(os.path.join(RES, "mudanca_segmentos.csv"))
    s = s[s.aprendiz == "FIMT-DD"]
    g = s.groupby(["metodo", "beta", "trecho"])[["rmse_phi", "rmse"]].mean()
    linhas = ["| Configuração | RMSE$_\\phi$ antes | RMSE$_\\phi$ depois | RMSE antes | RMSE depois |",
              "|---|---:|---:|---:|---:|"]
    ordem = [("base", 0, "Baseline")] + [("histus", b, f"HistUS, β = {b}") for b in (1, 4, 16)] + \
            [("histos", b, f"HistOS, β = {b}") for b in (1, 4, 16)]
    depois_min = min(g.loc[(m, b, "depois"), "rmse_phi"] for m, b, _ in ordem)
    antes_min = min(g.loc[(m, b, "antes"), "rmse_phi"] for m, b, _ in ordem)
    for m, b, nome in ordem:
        a, d = g.loc[(m, b, "antes")], g.loc[(m, b, "depois")]
        fa = f"**{br(a.rmse_phi, 2)}**" if np.isclose(a.rmse_phi, antes_min) else br(a.rmse_phi, 2)
        fd = f"**{br(d.rmse_phi, 2)}**" if np.isclose(d.rmse_phi, depois_min) else br(d.rmse_phi, 2)
        linhas.append(f"| {nome} | {fa} | {fd} | {br(a.rmse, 2)} | {br(d.rmse, 2)} |")
    return "\n".join(linhas) + "\n"


CABECALHO = r"""---
mainfont: DejaVu Serif
mainfontoptions: "Scale=0.88"
monofont: DejaVu Sans Mono
monofontoptions: "Scale=0.8"
geometry: "a4paper, margin=2.2cm"
linestretch: 1.12
numbersections: true
colorlinks: true
header-includes: |
  \usepackage{float}
  \floatplacement{figure}{H}
  \usepackage{needspace}
  \usepackage{etoolbox}
  \AtBeginEnvironment{longtable}{\footnotesize}
  \usepackage[font=small,labelfont=bf]{caption}
  \setlength{\LTpre}{6pt}
  \setlength{\LTpost}{6pt}
---
"""


def main():
    info = json.load(open(os.path.join(RES, "estatisticas.json")))
    s = open(os.path.join(AQUI, "relatorio_modelo.md")).read()
    lidas = {f"TAB_{n.upper()}": open(os.path.join(TAB, f"{n}.md")).read()
             for n in ["principal_fimtdd", "principal_targetmean", "alpha_fimtdd", "controle_fimtdd",
                       "controle_targetmean"]}
    subs = {**lidas, "TAB_BASES": tab_bases(), "TAB_FRIEDMAN": tab_friedman(info), "TAB_MUDANCA": tab_mudanca(),
            "CD": br(info["friedman_histos"]["rmse"]["cd"], 2),
            "P_US_RMSEPHI": br(info["friedman_histus"]["rmse_phi"]["p"], 2)}
    for k, v in subs.items():
        s = s.replace("{{" + k + "}}", v.strip())
    assert "{{" not in s, s[s.index("{{"):s.index("{{") + 40]
    s = s.replace("\n---\n", "\n" + CABECALHO.split("---\n", 1)[1].rsplit("---", 1)[0] + "---\n", 1)
    md = os.path.join(AQUI, "relatorio.md")
    open(md, "w").write(s)
    subprocess.run(["pandoc", md, "-o", os.path.join(AQUI, "relatorio.pdf"), "--pdf-engine=xelatex",
                    "--resource-path", AQUI], check=True, cwd=AQUI)
    # DOCX editavel: as mesmas figuras em PNG e a matematica em texto simples (abre igual no
    # Word, no LibreOffice e no Google Docs)
    s_docx = s.replace(".pdf)", ".png)")
    s_docx = s_docx.replace(
        "$$P(i) = \\exp(-\\beta\\,\\rho_j) \\quad \\text{(Eq. 1)}, \\qquad \\rho_j = \\frac{n_j}{\\max_{l=1,\\dots,k} n_l} \\quad \\text{(Eq. 2)},$$",
        "P(i) = exp(−β · ρ~j~)   (Eq. 1),      ρ~j~ = n~j~ / max~l~ n~l~   (Eq. 2),")
    for a, b in [("$\\phi(y_i) = 1 - \\rho_j$", "ϕ(y~i~) = 1 − ρ~j~"), ("$\\phi \\ge 0{,}9$", "ϕ ≥ 0,9"),
                 ("$\\phi \\ge t$", "ϕ ≥ *t*"), ("$r \\sim U(0,1)$", "*r* ∼ U(0, 1)"), ("$r \\le p$", "*r* ≤ *p*"),
                 ("$p = P(i)$", "*p* = P(i)"), ("$\\text{SER}_t$", "SER~t~"), ("$_\\text{div}$", "~div~"),
                 ("$_\\phi$", "~ϕ~"), ("$\\rho_j$", "ρ~j~"), ("$y_i$", "y~i~"), ("$n_j$", "n~j~"),
                 ("$x$", "*x*"), ("$j$", "*j*"), ("$t$", "*t*"), ("$p$", "*p*")]:
        s_docx = s_docx.replace(a, b)
    assert "$" not in s_docx.split("---", 2)[2], "matematica restante no DOCX"
    md2 = os.path.join(AQUI, "relatorio_docx.md")
    open(md2, "w").write(s_docx)
    subprocess.run(["pandoc", md2, "-o", os.path.join(AQUI, "relatorio.docx"), "--resource-path", AQUI],
                   check=True, cwd=AQUI)
    os.remove(md2)
    print("relatorio.pdf e relatorio.docx gerados")


if __name__ == "__main__":
    main()
