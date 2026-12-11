"""Figuras do relatorio (PDF vetorial em figuras/)."""
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

RAIZ = os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir))
sys.path.insert(0, RAIZ)
from histstream.dados import sintetica_apendice_a, REGIOES  # noqa: E402
from histstream.pid import PiD                              # noqa: E402
from histstream.metricas import relevancia                 # noqa: E402

FIG = os.path.join(RAIZ, "figuras")
RES = os.path.join(RAIZ, "resultados")
AZUL, LARANJA, CINZA = "#257de0", "#f47230", "#8a8a8a"
CATEG = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac"]
TXT, TXT2 = "#191919", "#666666"
BASES = ["sintetica-apA", "energydata-complete", "california", "fried", "mv"]
NOME = {"sintetica-apA": "Sintética (Ap. A)", "energydata-complete": "energydata-complete",
        "california": "california", "fried": "fried", "mv": "mv"}
BETAS = [0.5, 1, 2, 4, 8, 16]
ALPHAS = [1.02, 1.10, 1.20, 1.40]

plt.rcParams.update({
    "font.size": 8.5, "axes.titlesize": 9, "axes.labelsize": 8.5, "xtick.labelsize": 7.5,
    "ytick.labelsize": 7.5, "legend.fontsize": 7.5, "axes.edgecolor": "#b5b5b5",
    "axes.labelcolor": TXT, "xtick.color": TXT2, "ytick.color": TXT2, "text.color": TXT,
    "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True,
    "grid.color": "#e6e6e6", "grid.linewidth": 0.6, "lines.linewidth": 1.6,
    "font.family": "DejaVu Sans", "pdf.fonttype": 42, "figure.dpi": 150})


def salvar(fig, nome):
    fig.savefig(os.path.join(FIG, nome), bbox_inches="tight")
    fig.savefig(os.path.join(FIG, nome.replace(".pdf", ".png")), bbox_inches="tight", dpi=170)
    plt.close(fig)


def regioes_raras(ax):
    for nome, (a, b), f, raro in REGIOES:
        if raro:
            ya, yb = sorted([f(a), f(b)])
            ax.axvspan(ya, yb, color="#f0f0f0", zorder=0, lw=0)


def fig_sintetica():
    x, y, reg = sintetica_apendice_a(n=20000, ruido=10.0, semente=0)
    raro = np.isin(reg, [0, 2, 4])
    phi = relevancia(y, 100)
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(7.2, 2.6))
    idx = np.random.default_rng(1).choice(len(y), 4000, replace=False)
    m = raro[idx]
    a1.scatter(x[idx][~m, 0], y[idx][~m], s=3, color=CINZA, alpha=0.5, lw=0, label="frequente (95%)")
    a1.scatter(x[idx][m, 0], y[idx][m], s=4, color=AZUL, lw=0, label="raro (5%)")
    a1.set_xlabel("x"); a1.set_ylabel("y")
    a1.set_title("(a) Cada região de y vem de uma faixa de x", loc="left")
    a1.legend(frameon=False, loc="upper left", markerscale=2.5)
    lo, hi = y.min(), y.max()
    bordas = np.linspace(lo, hi, 101)
    cont, _ = np.histogram(y, bordas)
    phi_bin = 1 - cont / cont.max()
    cores = [AZUL if p >= 0.9 else CINZA for p in phi_bin]
    a2.bar(bordas[:-1], cont, width=np.diff(bordas), align="edge", color=cores, lw=0)
    a2.set_xlabel("y"); a2.set_ylabel("exemplos por intervalo")
    a2.set_title("(b) Histograma de 100 intervalos: azul = ϕ ≥ 0,9", loc="left")
    a2.text(0.98, 0.95, f"{100 * np.mean(phi >= 0.9):.1f}% dos exemplos com ϕ ≥ 0,9".replace(".", ","),
            transform=a2.transAxes, ha="right", va="top", color=TXT2)
    fig.tight_layout()
    salvar(fig, "fig1_sintetica.pdf")


def fig_probabilidade():
    x, y, reg = sintetica_apendice_a(n=20000, ruido=10.0, semente=0)
    pid = PiD()
    for v in y:
        pid.update(v)
    pid._build_l2()
    grade = np.linspace(pid.lo, pid.hi, 800)
    rho = np.array([pid.relative_density(v) for v in grade])
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(7.2, 2.6))
    for a in (a1, a2):
        regioes_raras(a)
    for i, b in enumerate(BETAS):
        a1.plot(grade, np.exp(-b * rho), color=AZUL, alpha=0.25 + 0.75 * i / 5, lw=1.2,
                label=f"β = {b:g}".replace(".", ","))
    a1.set_xlabel("y"); a1.set_ylabel("P(i) = exp(−β·ρ)")
    a1.set_title("(a) Probabilidade por β (compare com a Fig. 4)", loc="left")
    a1.legend(frameon=False, ncol=3, fontsize=6.8, loc="upper center", bbox_to_anchor=(0.5, -0.30))
    p4 = np.exp(-4 * rho)
    for i, al in enumerate(ALPHAS):
        esp = np.zeros_like(p4)
        prod = np.ones_like(p4)
        for k in range(400):
            prod = prod * p4 / al ** k
            esp += prod
        a2.plot(grade, esp, color=AZUL, alpha=1 - 0.22 * i, lw=1.2, label=f"α = {al:.2f}".replace(".", ","))
    a2.set_xlabel("y"); a2.set_ylabel("repetições esperadas por exemplo")
    a2.set_title("(b) Repetições do HistOS, β = 4 (compare com a Fig. 5)", loc="left")
    a2.legend(frameon=False, ncol=2, fontsize=6.8, loc="upper center", bbox_to_anchor=(0.5, -0.30))
    fig.tight_layout()
    salvar(fig, "fig2_probabilidade.pdf")


def fig_beta(resumo, aprendiz, metodos, nome, log=False):
    mets = [("rmse_phi", "RMSE$_\\phi$"), ("sera", "SERA"), ("rmse", "RMSE")]
    cores = {"histus": (LARANJA, "HistUS"), "histos": (AZUL, "HistOS")}
    fig, eixos = plt.subplots(3, 5, figsize=(7.4, 5.0), sharex=True)
    virg = matplotlib.ticker.FuncFormatter(lambda v, _: f"{v:g}".replace(".", ","))
    for j, base in enumerate(BASES):
        for i, (m, rot) in enumerate(mets):
            ax = eixos[i, j]
            ax.axhline(1, color=CINZA, ls="--", lw=0.9)
            for met in metodos:
                cor, rotm = cores[met]
                g = resumo[(resumo.base == base) & (resumo.aprendiz == aprendiz) & (resumo.metodo == met)
                           & ((resumo.alpha == 1.02) | resumo.alpha.isna())].sort_values("beta")
                ax.plot(g.beta, g[m + "_razao"], color=cor, lw=1.4, label=rotm)
                sig = g[m + "_sig"] != 0
                ax.scatter(g.beta[sig], g[m + "_razao"][sig], s=14, color=cor, zorder=3)
                ax.scatter(g.beta[~sig], g[m + "_razao"][~sig], s=14, facecolor="white", edgecolor=cor, zorder=3)
            ax.set_xscale("log", base=2)
            ax.set_xticks(BETAS)
            ax.set_xticklabels(["0,5", "1", "2", "4", "8", "16"])
            ax.xaxis.set_minor_locator(matplotlib.ticker.NullLocator())
            if log:
                ax.set_yscale("log")
                lo_, hi_ = ax.get_ylim()
                subs = (1, 2, 5) if hi_ / lo_ > 6 else (1, 1.2, 1.5, 2, 2.5, 3, 4, 5, 6, 7, 8, 9)
                ax.yaxis.set_major_locator(matplotlib.ticker.LogLocator(base=10, subs=subs))
                ax.yaxis.set_minor_locator(matplotlib.ticker.NullLocator())
            else:
                ax.yaxis.set_major_locator(matplotlib.ticker.MaxNLocator(4))
            ax.yaxis.set_major_formatter(virg)
            if i == 0:
                ax.set_title(NOME[base], fontsize=8)
            if j == 0:
                ax.set_ylabel(f"{rot}\n(razão ao Baseline)")
            if i == 2:
                ax.set_xlabel("β")
    if len(metodos) > 1:
        h, l = eixos[0, 0].get_legend_handles_labels()
        fig.legend(h, l, frameon=False, fontsize=7.5, loc="upper center", ncol=2, bbox_to_anchor=(0.5, 1.03))
    fig.text(0.5, -0.01, "Abaixo de 1 = melhor que o Baseline. Ponto cheio: diferença significativa "
             "(Wilcoxon, 5%); vazio: não significativa. α = 1,02." + (" Eixo vertical em escala log." if log else ""),
             ha="center", color=TXT2, fontsize=7.5)
    fig.tight_layout()
    salvar(fig, nome)


def fig_alpha(resumo, aprendiz="FIMT-DD"):
    fig, eixos = plt.subplots(1, 3, figsize=(7.2, 2.5))
    for k, base in enumerate(BASES):
        g = resumo[(resumo.base == base) & (resumo.aprendiz == aprendiz) & (resumo.metodo == "histos")
                   & (resumo.beta == 4)].sort_values("alpha")
        for ax, col in zip(eixos, ["rmse_phi_razao", "rmse_razao", "passos_ex"]):
            ax.plot(g.alpha, g[col], color=CATEG[k], marker="o", ms=3.5, lw=1.4, label=NOME[base])
    for ax, rot in zip(eixos, ["RMSE$_\\phi$ (razão ao Baseline)", "RMSE (razão ao Baseline)",
                                "treinos por exemplo"]):
        ax.set_xlabel("α"); ax.set_title(rot, loc="left", fontsize=8.5)
        ax.set_xticks(ALPHAS); ax.set_xticklabels(["1,02", "1,10", "1,20", "1,40"])
    for ax in eixos[:2]:
        ax.axhline(1, color=CINZA, ls="--", lw=0.9)
    h, l = eixos[0].get_legend_handles_labels()
    fig.tight_layout()
    fig.legend(h, l, frameon=False, fontsize=7, loc="upper center", ncol=5, bbox_to_anchor=(0.5, 0.0))
    fig.text(0.5, -0.17, "HistOS com FIMT-DD e β = 4; média de 10 execuções.", ha="center", color=TXT2, fontsize=7.5)
    salvar(fig, "fig4_alpha.pdf")


def fig_compromisso(resumo, aprendiz="FIMT-DD"):
    fig, ax = plt.subplots(figsize=(5.6, 3.6))
    ax.axhline(1, color=CINZA, ls="--", lw=0.9)
    ax.axvline(1, color=CINZA, ls="--", lw=0.9)
    ax.axvspan(0, 1, ymin=0, ymax=1, color="#f4f8fe", zorder=0)
    for k, base in enumerate(BASES):
        g = resumo[(resumo.base == base) & (resumo.aprendiz == aprendiz) & (resumo.metodo == "histos")
                   & (resumo.alpha == 1.02)].sort_values("beta")
        ax.plot(g.rmse_razao, g.rmse_phi_razao, color=CATEG[k], lw=1.3, label=NOME[base], zorder=2)
        ax.scatter(g.rmse_razao, g.rmse_phi_razao, s=[6, 10, 16, 26, 38, 52], color=CATEG[k], zorder=3, lw=0)
        r4 = g[g.beta == 4].iloc[0]
        ax.scatter([r4.rmse_razao], [r4.rmse_phi_razao], s=46, marker="D", facecolor=CATEG[k],
                   edgecolor=TXT, lw=0.9, zorder=4)
    ax.set_xlim(0.45, 1.45); ax.set_ylim(0.5, 1.42)
    ax.set_xlabel("RMSE (razão ao Baseline)"); ax.set_ylabel("RMSE$_\\phi$ (razão ao Baseline)")
    virg = matplotlib.ticker.FuncFormatter(lambda v, _: f"{v:.1f}".replace(".", ","))
    ax.xaxis.set_major_formatter(virg); ax.yaxis.set_major_formatter(virg)
    ax.text(0.47, 1.38, "melhor nos dois", color=TXT2, fontsize=7, va="top")
    ax.text(1.43, 1.38, "acima da linha tracejada:\npior nos raros", color=TXT2, fontsize=7, ha="right", va="top")
    ax.legend(frameon=False, fontsize=7, loc="lower right")
    fig.text(0.5, -0.02, "HistOS com FIMT-DD e α = 1,02. O ponto cresce com β (0,5; 1; 2; 4; 8; 16); "
             "o losango marca β = 4, o valor do artigo.",
             ha="center", color=TXT2, fontsize=7.5)
    fig.tight_layout()
    salvar(fig, "fig5_compromisso.pdf")


def fig_mudanca():
    j = pd.read_csv(os.path.join(RES, "mudanca_janelas.csv"))
    j = j[j.aprendiz == "FIMT-DD"]
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(7.2, 2.6))
    for met, beta, cor, rot in (("base", 0, CINZA, "Baseline"), ("histus", 4, LARANJA, "HistUS, β = 4"),
                                ("histos", 4, AZUL, "HistOS, β = 4")):
        g = j[(j.metodo == met) & (j.beta == beta)].groupby("inicio").rmse_phi.mean()
        a1.plot(g.index + 500, g.values, color=cor, marker="o", ms=3, label=rot)
    g = j[(j.metodo == "histos") & (j.beta == 4)].groupby("inicio")[["p_central", "p_bloco1"]].mean()
    a2.plot(g.index + 500, g.p_central, color=AZUL, marker="o", ms=3, label="bloco central [350, 650]")
    a2.plot(g.index + 500, g.p_bloco1, color=LARANJA, marker="o", ms=3, label="bloco [150, 350]")
    for a in (a1, a2):
        a.axvline(10000, color=TXT2, lw=0.9)
        a.set_xlabel("exemplo do fluxo (janelas de 1.000)")
    a1.text(10150, a1.get_ylim()[1] * 0.97, "mudança", color=TXT2, fontsize=7, va="top")
    a1.set_ylabel("RMSE$_\\phi$ na janela"); a1.set_title("(a) Erro nos raros (FIMT-DD)", loc="left")
    a1.legend(frameon=False, fontsize=7)
    a2.set_ylabel("P(i) média na janela"); a2.set_ylim(0, 1)
    a2.set_title("(b) Probabilidade dada pelo PiD (HistOS, β = 4)", loc="left")
    a2.legend(frameon=False, fontsize=7, loc="center right")
    fig.tight_layout()
    salvar(fig, "fig6_mudanca.pdf")


def main():
    os.makedirs(FIG, exist_ok=True)
    resumo = pd.read_csv(os.path.join(RES, "resumo_configuracoes.csv"))
    fig_sintetica()
    fig_probabilidade()
    fig_beta(resumo, "FIMT-DD", ["histos"], "fig3_beta_histos.pdf")
    fig_beta(resumo, "FIMT-DD", ["histus"], "fig3b_beta_histus.pdf", log=True)
    fig_beta(resumo, "TargetMean", ["histus", "histos"], "figA_beta_targetmean.pdf")
    fig_alpha(resumo)
    fig_compromisso(resumo)
    fig_mudanca()
    print("figuras ok")


if __name__ == "__main__":
    main()
