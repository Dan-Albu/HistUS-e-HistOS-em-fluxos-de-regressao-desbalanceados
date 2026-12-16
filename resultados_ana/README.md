# Reprodução computacional — HistUS e HistOS

**Responsável:** Ana Cláudia Lima Aleixo
**Instituição:** CIn/UFPE — Doutorado em Ciência da Computação
**Disciplina:** IN1159
**Data da validação:** 16/12/2026

## Objetivo

Verificar a reprodutibilidade computacional dos experimentos
de sensibilidade dos parâmetros beta e alfa dos métodos
HistUS e HistOS, sem modificar a implementação original.

## Ambiente computacional

- Windows
- Visual Studio Code
- Python
- Ambiente virtual venv
- OpenJDK 17
- CapyMOA

## Resultados

| Indicador | Resultado |
|---|---:|
| Execuções originais | 1710 |
| Execuções reproduzidas | 1710 |
| Correspondência experimental | 100% |
| Diferença máxima RMSE | 1.421085e-14 |
| Diferença máxima RMSE_phi | 7.105427e-15 |
| Diferença absoluta máxima SERA bruta | 0.5 |
| Diferença relativa máxima SERA bruta (%) | 5.554364e-13 |
| Diferença máxima SERA própria | 6.605827e-15 |
| Diferença nos passos de treinamento | 0 |
| Diferença nas contagens de exemplos | 0 |
| Valores ausentes nas métricas | 0 |

## Validação

A partir da raiz do repositório, execute:

python resultados_ana/comparar_resultados.py

## Conclusão

A reprodução independente apresentou correspondência integral
das 1710 execuções experimentais e equivalência numérica
das métricas de desempenho.

As diferenças observadas são compatíveis com a precisão
aritmética de ponto flutuante.

A validação confirma a reprodutibilidade computacional
da grade experimental, sem alterações na implementação original.

Os experimentos complementares e o tempo de processamento
não fazem parte desta validação.
