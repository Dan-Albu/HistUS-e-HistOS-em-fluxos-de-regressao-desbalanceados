# HistUS e HistOS: sensibilidade de β e α (IN1159, CIn-UFPE)

Projeto da disciplina IN1159 – Aprendizagem de Máquina em Ambientes Não Estacionários.
Equipe: Daniel Albuquerque, Ana Cláudia L. Aleixo e Ricardo Azevedo.

Artigo de referência: Aminian, E.; Ribeiro, R. P.; Gama, J. *Histogram approaches for
imbalanced data streams regression*. Machine Learning, v. 114, art. 274, 2025.

O relatório está em `relatorio/relatorio.pdf` (e em `relatorio/relatorio.docx`, editável).

## Estrutura

```
histstream/            implementação
  pid.py               PiD (Gama e Pinto, 2006) com as duas camadas; Eqs. 1 e 2 na 2a camada
  amostragem.py        HistUS, HistOS e controle de treinos; protocolo 15/20/65
  metricas.py          relevância (Eq. 3), RMSE, RMSE_phi e SERA
  dados.py             base sintética do Apêndice A e leitura das bases reais
experimentos/
  rodar_grade.py       grades de β e α, 10 repetições, controle (Q1, Q2)
  rodar_mudanca.py     região rara que muda de lugar (Q3)
  analisar.py          tabelas, Wilcoxon, Friedman e Nemenyi
  caracterizar_bases.py
  figuras.py
  testar_pid.py        teste rápido: a 2a camada reproduz o histograma da base inteira
dados/                 energydata_complete.csv, california.csv, fried.tsv, mv.tsv
resultados/            execucoes.csv (uma linha por execução) e resumos
figuras/               figuras do relatório (PDF e PNG)
relatorio/             modelo do texto, script de montagem, PDF e DOCX
```

## Como reproduzir

Requisitos: Python 3.10 ou mais recente e Java 11 ou mais recente (o CapyMOA roda o MOA).

```
pip install -r requirements.txt
python experimentos/testar_pid.py
python experimentos/rodar_grade.py        # cerca de 6 min com 2 processos
python experimentos/rodar_mudanca.py      # cerca de 1 min
python experimentos/analisar.py
python experimentos/caracterizar_bases.py
python experimentos/figuras.py
python relatorio/montar_relatorio.py      # precisa de pandoc e xelatex
```

`python experimentos/rodar_grade.py --rapido` roda só 2 repetições, para testar o ambiente.
Cada execução usa o próprio gerador aleatório (`random.Random(semente)`, sementes de 0 a 9),
separado da geração dos dados; a base sintética usa a semente 0.

## Origem das bases

- energydata-complete: cópia do repositório do autor da base (LuisM78/Appliances-energy-prediction-data).
- california: cópia usada no repositório Meta-IR (alvo na primeira coluna).
- fried e mv: PMLB (EpistasisLab/pmlb), 564_fried e 344_mv.
- Sintética: gerada por `histstream/dados.py` (recriação aproximada do Apêndice A).

Para incluir outra base, acrescente um caso em `histstream.dados.carregar` e o nome da base
na lista de `experimentos/rodar_grade.py`.
