---
title: "Sensibilidade dos parâmetros β e α do HistUS e do HistOS em fluxos de regressão desbalanceados"
subtitle: "Relatório do projeto — versão corrigida"
author: "Daniel Albuquerque, Ana e Ricardo Azevedo"
date: "IN1159 – Aprendizagem de Máquina em Ambientes Não Estacionários · CIn-UFPE · dezembro de 2026"
lang: pt-BR
---

**Resumo.** Este projeto avalia como os parâmetros β e α afetam o HistUS e o HistOS, os métodos de amostragem por histograma online de Aminian, Ribeiro e Gama (2025). Usamos cinco bases: a sintética do Apêndice A do artigo, recriada, e quatro bases reais da Tabela 7. Os aprendizes são o FIMT-DD e o TargetMean, e cada configuração foi executada 10 vezes. Com a configuração do artigo (β = 4, α = 1,02), o HistOS reduziu o RMSE$_\phi$ do FIMT-DD nas cinco bases, de 8% a 32%. Esse ganho não vem apenas de treinar mais vezes: um controle com o mesmo número de treinos, sem olhar a raridade, ficou pior nas cinco bases. O RMSE$_\phi$ foi melhor com β entre 1 e 4; a SERA e o RMSE preferiram β = 0,5. Valores menores de α aumentaram o ganho nos raros e o custo no erro geral. Ao contrário do que o artigo relata, o HistUS piorou as três métricas do FIMT-DD na maioria das bases. Quando a região rara muda de lugar no meio do fluxo, o histograma se ajusta devagar, porque nunca descarta contagens antigas. Esta versão substitui o relatório anterior, cujo cálculo da raridade não separava raros de frequentes (Seção 3).

# Introdução

Em regressão desbalanceada, os valores raros do alvo costumam ser os mais importantes, mas os modelos tendem a prever bem só a região frequente. Em fluxos de dados, o problema é maior: não há acesso à base completa para estimar o que é raro. O HistUS e o HistOS estimam a raridade com um histograma online do alvo, construído pelo PiD (Gama e Pinto, 2006), e a usam para decidir quantas vezes cada exemplo entra no treino.

O artigo fixa β = 4 nas bases e α = 1,02 (Seção 4.3.1). As Figuras 4 e 5 mostram o efeito dos dois parâmetros apenas sobre a probabilidade de amostragem e o número de repetições, sem medir o impacto em RMSE$_\phi$, SERA ou RMSE. Os autores observam que otimizar β poderia melhorar os resultados em cenários específicos (Seção 4.3.1) e apontam o ajuste dinâmico de β e α como trabalho futuro (Seção 5). Este projeto mede esse impacto e responde às perguntas da proposta:

- **Q1.** O desempenho do HistUS e do HistOS é sensível a β e α? Como RMSE$_\phi$, SERA e RMSE variam com esses parâmetros?
- **Q2.** Existe uma faixa de valores que equilibra o ganho nos casos raros e a perda no erro global? Os valores do artigo (β = 4, α = 1,02) estão nessa faixa?
- **Q3.** Os autores afirmam que o histograma online se adapta a mudanças na distribuição, mas não avaliam esse cenário (Seção 5). Num fluxo em que a região rara muda de lugar, essa adaptação acontece? A melhor configuração muda?

A hipótese da proposta, baseada nas Seções 4.2.1, 4.2.2 e 4.3.2 do artigo, era que β maior e α menor reduziriam o RMSE$_\phi$ e aumentariam o RMSE.

# Métodos do artigo

**Probabilidade de amostragem (Seção 3.1).** Para um exemplo cujo alvo $y_i$ cai no intervalo $j$ do histograma, o artigo define

$$P(i) = \exp(-\beta\,\rho_j) \quad \text{(Eq. 1)}, \qquad \rho_j = \frac{n_j}{\max_{l=1,\dots,k} n_l} \quad \text{(Eq. 2)},$$

em que $n_j$ é o número de exemplos no intervalo $j$. Intervalos cheios têm $\rho_j$ perto de 1 e probabilidade baixa; intervalos vazios têm $\rho_j$ perto de 0 e probabilidade perto de 1.

**HistUS e HistOS (Algoritmos 1 e 2).** Na fase de aquecimento, só o histograma é atualizado. Depois, a cada exemplo, o histograma é atualizado e $p = P(i)$ é calculada. O HistUS treina o modelo com o exemplo se um sorteio $r \sim U(0,1)$ satisfaz $r \le p$. O HistOS treina sempre uma vez e repete o treino enquanto $r \le p$, dividindo $p$ por α a cada repetição. Assim, β controla quanto a probabilidade cai nas regiões frequentes (Seção 4.2.1), e α controla quantas repetições um exemplo raro recebe (Seção 4.2.2).

**PiD (Gama e Pinto, 2006).** O PiD tem duas camadas. A primeira começa com intervalos de larguras iguais e divide ao meio todo intervalo que passa de uma fração α$_\text{div}$ do total, repartindo a contagem. A segunda monta o histograma final, de larguras iguais ou de frequências iguais, somando as contagens da primeira. O artigo não diz qual camada alimenta a Eq. 2 (Seção 3.1). Usamos a segunda, com larguras iguais, por dois motivos. Primeiro, a Eq. 2 compara contagens, e contagem só mede raridade quando os intervalos têm a mesma largura. Segundo, a relevância de avaliação do artigo usa um histograma de larguras iguais (Seção 4.1). Na versão anterior, a Eq. 2 era aplicada direto na primeira camada, e esse foi o principal erro (Seção 3).

**Relevância e métricas (Seções 2.1, 4.1 e 4.3.1).** A relevância de um valor é $\phi(y_i) = 1 - \rho_j$ (Eq. 3), calculada num histograma de larguras iguais do alvo. Casos com $\phi \ge 0{,}9$ são raros. O RMSE$_\phi$ usa só esses casos, multiplicando cada erro pela relevância. A SERA (Ribeiro e Moniz, 2020) é a área sob a curva $\text{SER}_t$, a soma dos erros quadráticos dos casos com $\phi \ge t$, para $t$ de 0 a 1. O RMSE comum mede o erro geral.

**Protocolo (Seção 4.3.1).** Avaliação prequencial: cada exemplo é previsto e depois usado no treino. O fluxo é dividido em 15% de aquecimento, 20% de treino e 65% de teste, e só o teste entra nas métricas. Cada experimento é repetido 10 vezes. As vitórias são testadas com Wilcoxon a 95%, e os postos médios são comparados com o teste de Nemenyi (Demšar, 2006).

# O que mudou em relação à versão anterior

A versão anterior chegava à conclusão errada porque o histograma não distinguia raros de frequentes: com β = 4, a probabilidade média era 0,27 nos raros e 0,16 nos frequentes. Todas as correções abaixo foram aplicadas.

| Problema na versão anterior | Correção nesta versão |
|---|---|
| ρ calculado na 1ª camada do PiD, com intervalos de larguras de 0,012 a 6,0; raros e frequentes com quase a mesma probabilidade | Eq. 2 aplicada na 2ª camada, de larguras iguais; com β = 4, probabilidade média de 0,77 a 0,87 nos raros e de 0,11 a 0,35 nos frequentes (Tabela 2) |
| Base sintética própria: raro decidido por sorteio independente de x e só na cauda superior | Sintética do Apêndice A (raros nas duas caudas e no centro, previsíveis por x) e 4 bases reais da Tabela 7 |
| Regressão linear por SGD, fora do artigo | FIMT-DD e TargetMean, dois dos aprendizes do artigo, pelo CapyMOA |
| Avaliação em 100% do fluxo, sem aquecimento | Protocolo 15/20/65 dos Algoritmos 1 e 2 |
| Raro definido pelo rótulo do gerador; só RMSE | Raro com $\phi \ge 0{,}9$; RMSE$_\phi$, SERA e RMSE |
| Uma execução, sem teste estatístico | 10 execuções, Wilcoxon, Friedman e Nemenyi |
| O mesmo gerador aleatório para os dados e para os sorteios | Um gerador por execução, separado dos dados |
| Grade de α de 1,005 a 1,10, medida só no erro dos raros | Grades das Figuras 4 e 5 do artigo, com as três métricas e o número de treinos |
| Ganho do HistOS sem controle para o número de treinos | Controle que treina o mesmo número de vezes sem olhar a raridade |
| Scripts dependentes de um módulo inexistente (`house`) e com erro de parâmetro (`seed`) | Pacote executável, com instruções na Seção 8 |
| Tabela de complexidade com K negativo e divisão O(1) | Tabela removida; o custo medido é o número de treinos |

Table: Correções em relação ao relatório anterior.

# Configuração experimental

**Bases.** A Tabela 2 resume as bases. A sintética segue o Apêndice A: um atributo $x$, alvo em [0, 1000], 95% de frequentes em [150, 350] e [650, 850] com relação quadrática, e 5% de raros nas caudas e no centro com relações cúbicas (Fig. 1). As quatro bases reais vêm da Tabela 7 do artigo: energydata-complete (Candanedo et al., 2017), california (Pace e Barry, 1997), fried (Friedman, 1991) e mv. Seguindo a Seção 4.3.1, não houve pré-processamento; só a coluna de data da energydata-complete foi retirada, por não ser numérica. A proposta previa também a Range Queries Aggregates (Seção 4.2), que ficou fora desta versão. As linhas foram mantidas na ordem original.

{{TAB_BASES}}

Table: Bases usadas. "% raros" é a fração com $\phi \ge 0{,}9$ calculada com 100 intervalos; a Tabela 7 do artigo é dada como referência. "P(i) média" é a probabilidade média com β = 4 dada pelo PiD durante o fluxo.

**Aprendizes.** FIMT-DD (Ikonomovska et al., 2011) e TargetMean, ambos do MOA, usados pelo CapyMOA 0.15.1 com os parâmetros padrão (a semente do FIMT-DD foi fixada em 1). O FIMT-DD é o aprendiz que o artigo usa na base sintética. O TargetMean prevê a média corrente do alvo e mostra o efeito puro da amostragem, sem atributos.

**Configurações.** Baseline sem amostragem; HistUS e HistOS com β ∈ {0,5; 1; 2; 4; 8; 16} e α = 1,02 (valores da Figura 4 do artigo); HistOS com α ∈ {1,02; 1,10; 1,20; 1,40} e β = 4 (valores da Figura 5 do artigo). Cada configuração com sorteio foi executada com 10 sementes; o Baseline é determinístico. Como controle, proposto pela equipe, um aprendiz treina cada exemplo o mesmo número médio de vezes que o HistOS (com β = 4 e β = 0,5), sem olhar a raridade. Ao todo, foram 1.710 execuções.

**Escolhas da equipe.** O artigo não especifica os itens abaixo. Cada escolha foi fixada antes de rodar a grade de experimentos.

| Item | Escolha | Motivo |
|---|---|---|
| Intervalos da relevância e da 2ª camada | 100 | Testamos de 5 a 200 intervalos; com 95, 100 e 110, a fração de raros fica mais perto da Tabela 7 (diferença média de 0,9 ponto percentual com 100) |
| 1ª camada do PiD | 200 intervalos iniciais sobre os 100 primeiros valores; divisão acima de 1% do total | 200 intervalos é o valor usado por Gama e Pinto (2006) |
| Valor fora da 1ª camada | Novos intervalos até cobri-lo | O artigo diz que o PiD ajusta os limites nesse caso (Seção 2.2) |
| Largura mínima para dividir | 1/1024 da largura inicial | Alvos discretos (energydata-complete) geravam divisões sem fim no mesmo ponto |
| 2ª camada | Reconstruída quando a faixa muda e a cada 500 valores | Custo; entre reconstruções, cada valor soma 1 ao seu intervalo |
| Denominador do RMSE$_\phi$ | Número de casos com $\phi \ge 0{,}9$ | O artigo não o informa |
| Normalização da SERA | Dividida pelo erro total do Baseline | Ver Seção 6 |
| Base sintética | 20.000 exemplos, ruído normal com desvio 10, faixas de x contíguas | O Apêndice A não dá o tamanho nem todas as constantes |

Table: Escolhas da equipe.

# Resultados

## Validação da implementação

A Fig. 1 mostra a base sintética: cada região do alvo vem de uma faixa própria de $x$, e os intervalos com $\phi \ge 0{,}9$ coincidem com as regiões raras. A segunda camada do PiD reproduziu o histograma calculado com a base inteira, com correlação acima de 0,999 nas cinco bases. Com β = 4, a probabilidade média dada pelo PiD ficou entre 0,77 e 0,87 nos raros e entre 0,11 e 0,35 nos frequentes (Tabela 2).

![Base sintética do Apêndice A, recriada. (a) Relação entre x e y; (b) histograma do alvo com os intervalos de $\phi \ge 0{,}9$ em azul.](../figuras/fig1_sintetica.pdf){width=100%}

A Fig. 2 refaz as Figuras 4 e 5 do artigo com a nossa implementação. Como no artigo, β maior derruba a probabilidade nas regiões frequentes e quase não muda as raras, e α menor aumenta as repetições dos raros. Com α = 1,02, um exemplo raro recebe até 8 ou 9 repetições esperadas.

![Probabilidade de amostragem e repetições na base sintética, com o histograma do fim do fluxo. As faixas cinza são as regiões raras.](../figuras/fig2_probabilidade.pdf){width=100%}

\needspace{14\baselineskip}

## Configuração do artigo: β = 4 e α = 1,02

{{TAB_PRINCIPAL_FIMTDD}}

Table: FIMT-DD com β = 4 e α = 1,02: média ± desvio de 10 execuções. ▲ melhor e ▼ pior que o Baseline (Wilcoxon, 5%). SERA dividida pelo erro total do Baseline. Menor é melhor nas três métricas.

O HistOS reduziu o RMSE$_\phi$ nas cinco bases, com diferença significativa em todas: −32% na sintética, −8% na energydata-complete e na california, −24% na fried e −20% na mv. Na SERA, ganhou em três bases e perdeu nas duas em que o RMSE subiu (energydata-complete, +33%, e california, +5%). Isso confirma, para o FIMT-DD, o padrão da Seção 4.3.2 do artigo: ganho nos raros, às vezes com perda no erro geral.

O HistUS não confirmou o artigo. Com o FIMT-DD, piorou a SERA e o RMSE nas cinco bases e o RMSE$_\phi$ em três, sem nenhuma vitória. Com β = 4, ele treinou com apenas 12% a 39% dos exemplos, e a árvore cresce mais devagar com menos dados. Com o TargetMean, o HistUS melhorou o RMSE$_\phi$ em três bases (Apêndice A).

## Q1: sensibilidade a β

![HistOS com FIMT-DD: razão de cada métrica em relação ao Baseline, para cada β.](../figuras/fig3_beta_histos.pdf){width=100%}

O desempenho é sensível a β (Fig. 3). No HistOS, o RMSE$_\phi$ tem o mínimo entre β = 0,5 e β = 4 e piora com β alto em todas as bases; na mv, β = 16 fica pior que o Baseline. A SERA e o RMSE, em geral, também pioram com β maior. A causa está no número de treinos: com β = 0,5, o HistOS treina de 3,6 a 5,6 vezes cada exemplo, também os frequentes; com β = 16, de 1,0 a 1,4 vezes. Com β alto, quase só os raros são repetidos e o ganho geral some.

![HistUS com FIMT-DD (escala logarítmica).](../figuras/fig3b_beta_histus.pdf){width=100%}

No HistUS (Fig. 4), β maior descarta mais exemplos, e as três métricas pioram. O RMSE$_\phi$ só melhora na energydata-complete (β = 8) e na california (β = 8 e 16), de 2% a 5%, e nesses casos o RMSE sobe de 33% a 90%.

{{TAB_FRIEDMAN}}

Table: Postos médios (1 = melhor) em 10 blocos (5 bases × 2 aprendizes), α = 1,02. Diferença crítica de Nemenyi a 5%: {{CD}}. p do teste de Friedman na última linha.

Na Tabela 5, os postos do HistOS confirmam o quadro. No RMSE$_\phi$, β = 2 e β = 4 empatam no melhor posto (2,7) e são os únicos significativamente melhores que o Baseline (5,9). Na SERA, β = 0,5 é o melhor (1,3). No RMSE, β = 4 é o pior (5,9), significativamente pior que o Baseline e que β = 0,5. No HistUS, o RMSE$_\phi$ não varia de forma significativa com β (p = {{P_US_RMSEPHI}}), e a SERA e o RMSE pioram a cada aumento de β.

\needspace{14\baselineskip}

## Q1: sensibilidade a α

{{TAB_ALPHA_FIMTDD}}

Table: HistOS com FIMT-DD e β = 4, para cada α: treinos por exemplo e razão das métricas em relação ao Baseline. ▲/▼: diferença significativa a 5%.

![HistOS com FIMT-DD e β = 4: efeito de α.](../figuras/fig4_alpha.pdf){width=100%}

α menor dá mais repetições aos raros, como na Figura 5 do artigo, e isso se traduz em mais ganho nos raros e mais custo no erro geral (Tabela 6 e Fig. 5). De α = 1,40 para α = 1,02, a razão do RMSE$_\phi$ cai de 0,815 para 0,676 na sintética e de 0,962 para 0,924 na california. Na energydata-complete, a razão do RMSE sobe de 1,142 para 1,326. Na mv, a variação entre execuções é grande e a tendência não é monótona. α = 1,02, o valor do artigo, deu o maior ganho no RMSE$_\phi$ em quatro das cinco bases e empatou na quinta (energydata-complete).

## Q2: equilíbrio entre raros e erro geral

![Compromisso do HistOS com FIMT-DD: RMSE contra RMSE$_\phi$ para cada β.](../figuras/fig5_compromisso.pdf){width=82%}

A Fig. 6 coloca o ganho nos raros contra o custo no erro geral. Na sintética, na fried e na mv, existe uma faixa de β em que o HistOS melhora as duas coisas: todos os β na sintética, β de 0,5 a 1 na fried e de 0,5 a 4 na mv. Na energydata-complete e na california, nenhum β melhorou o RMSE: o ganho no RMSE$_\phi$ veio com RMSE igual ou maior. Não há um β único melhor: o que minimiza o RMSE$_\phi$ do HistOS com FIMT-DD foi 2 na sintética, 0,5 na energydata-complete, 4 na california e 1 na fried e na mv.

Os valores do artigo estão na faixa boa para os raros, mas não no ponto de equilíbrio. β = 4 empata com β = 2 no melhor posto do RMSE$_\phi$, mas tem o pior posto no RMSE (Tabela 5). β = 2 dá o mesmo ganho nos raros com menos custo geral (postos 3,7 contra 5,3 na SERA e 4,0 contra 5,9 no RMSE). Essas diferenças estão dentro da diferença crítica, então indicam uma tendência, não um resultado estatisticamente estabelecido. Para α, 1,02 maximiza o ganho nos raros; quem precisa limitar o custo no erro geral pode usar α entre 1,20 e 1,40.

\needspace{14\baselineskip}

## Controle: o ganho vem de escolher os raros?

{{TAB_CONTROLE_FIMTDD}}

Table: HistOS contra um controle que treina o mesmo número médio de vezes por exemplo, sem olhar a raridade (FIMT-DD, α = 1,02). ▲/▼: HistOS significativamente melhor/pior que o controle.

Com β = 4, o HistOS teve RMSE$_\phi$ menor que o controle nas cinco bases (Tabela 7). Portanto, o ganho nos raros vem da escolha dos exemplos raros, não só de treinar mais. O preço aparece no RMSE: o controle, que repete também os frequentes, teve RMSE menor na energydata-complete, na california e na fried. Com o TargetMean, repetir todos os exemplos igualmente não muda a média, e o controle reproduz o Baseline; mesmo assim, o HistOS melhorou o RMSE$_\phi$ em três bases (Apêndice A).

\needspace{14\baselineskip}

## Q3: mudança da região rara

{{TAB_MUDANCA}}

Table: Fluxo sintético em que, no exemplo 10.000, o bloco central [350, 650] passa de raro a frequente e o bloco [150, 350] passa de frequente a raro. A relevância é calculada separadamente em cada metade. FIMT-DD, média de 10 execuções.

![Mudança da região rara no exemplo 10.000 (linha vertical). (a) RMSE$_\phi$ por janela de 1.000 exemplos; (b) probabilidade média dada pelo PiD aos exemplos de cada bloco.](../figuras/fig6_mudanca.pdf){width=100%}

A adaptação acontece, mas devagar (Fig. 7). Depois da mudança, a probabilidade média dada ao bloco central, agora frequente, cai de cerca de 0,9 para 0,28 ao longo de 10.000 exemplos. A dada ao bloco [150, 350], agora raro, só sobe de 0,10 para 0,25. O motivo é que o PiD acumula contagens e nunca as descarta: as contagens antigas do bloco [150, 350] continuam altas. Mesmo assim, o HistOS continuou melhor que o Baseline depois da mudança, e a melhor configuração não mudou: β = 1 foi o melhor nos dois trechos (Tabela 8). O HistUS com β = 4 e β = 16 ficou muito pior que o Baseline nos dois trechos.

# Discussão

**Q1.** Os dois parâmetros importam. No HistOS, β regula o número de treinos e define o compromisso entre raros e erro geral; α regula as repetições dos raros. A hipótese da proposta se confirmou só em parte. α menor de fato reduziu o RMSE$_\phi$ e aumentou o RMSE. Já β maior não reduziu o RMSE$_\phi$ de forma monótona: o melhor β ficou entre 0,5 e 4 conforme a base, e os melhores postos médios foram de β = 2 e β = 4. Acima disso, a probabilidade dos frequentes cai a quase zero, e o modelo treina pouco mais que o Baseline.

**Q2.** A faixa de equilíbrio depende da base. Na média dos postos, β = 2 com α = 1,02 teve o melhor compromisso. O β = 4 do artigo está na faixa boa para os raros, mas com o maior custo no erro geral. Nos nossos dados, β entre 1 e 2 foi a escolha mais segura quando o erro geral também importa.

**Q3.** O histograma acompanha a mudança, mas leva milhares de exemplos para isso, e a nova região rara continua sub-representada até o fim do fluxo. Isso reforça a sugestão do artigo de incluir detecção de mudança (Seção 5). Uma alternativa simples, fora do escopo deste trabalho, seria um esquecimento das contagens antigas.

**Diferença em relação ao artigo.** O artigo relata que HistUS e HistOS superam o Baseline no RMSE$_\phi$ e na SERA (Seção 4.3.2). Com o FIMT-DD, só o HistOS confirmou isso. Três fatores podem explicar a diferença no HistUS: com β = 4, nosso HistUS usou de 12% a 39% dos exemplos; o artigo não informa o número de intervalos do histograma, que muda a fração descartada; e usamos 4 das 12 bases do artigo.

**SERA.** A Seção 4.3.1 do artigo normaliza a SERA dividindo os erros pelo erro total. Se cada modelo for dividido pelo seu próprio erro total, um modelo que piora nos frequentes ganha SERA menor sem prever melhor os raros. Por isso, dividimos todos os métodos pelo erro total do Baseline. Com essa escolha, comparar dois métodos pela SERA dá o mesmo resultado que comparar pela SERA original de Ribeiro e Moniz (2020). As duas versões estão nos arquivos de resultados.

# Limitações

- Usamos 4 das 12 bases da Tabela 7 e não incluímos a Range Queries Aggregates. Os números de atributos diferem um pouco da Tabela 7 (por exemplo, 8 na california contra 10 no artigo), provavelmente porque as cópias das bases são diferentes.
- Com 100 intervalos, a fração de raros difere da Tabela 7 em até 1,8 ponto percentual. O artigo não informa esse parâmetro.
- A base sintética recria o Apêndice A de forma aproximada.
- Usamos 2 dos 4 aprendizes do artigo. Os resultados do HistUS dependem muito do aprendiz.
- O teste de Nemenyi com 10 blocos tem pouco poder: diferenças de posto menores que {{CD}} não são conclusivas.
- A ordem dos dados é fixa; só os sorteios variam entre as execuções.

# Reprodutibilidade

O código está na pasta `projeto/` entregue com este relatório:

```
histstream/pid.py          PiD com as duas camadas (Eqs. 1 e 2 na 2a camada)
histstream/amostragem.py   HistUS, HistOS e controle, com o protocolo 15/20/65
histstream/metricas.py     relevância (Eq. 3), RMSE, RMSE_phi e SERA
histstream/dados.py        base sintética do Apêndice A e leitura das bases reais
experimentos/              grades, cenário de mudança, análise e figuras
dados/  resultados/  figuras/
```

Requisitos: Python 3.10 ou mais recente, Java 11 ou mais recente (para o CapyMOA) e os pacotes de `requirements.txt`. Para reproduzir tudo:

```
pip install -r requirements.txt
python experimentos/testar_pid.py         # teste rápido do PiD
python experimentos/rodar_grade.py        # cerca de 6 min com 2 processos
python experimentos/rodar_mudanca.py      # cerca de 1 min
python experimentos/analisar.py
python experimentos/caracterizar_bases.py
python experimentos/figuras.py
python relatorio/montar_relatorio.py
```

Cada execução usa um gerador aleatório próprio (`random.Random(semente)`), com sementes de 0 a 9, e a base sintética usa a semente 0. Com isso, os números deste relatório se repetem exatamente.

# Referências {-}

AMINIAN, E.; RIBEIRO, R. P.; GAMA, J. Histogram approaches for imbalanced data streams regression. *Machine Learning*, v. 114, art. 274, 2025. arXiv:2501.17568.

CANDANEDO, L. M.; FELDHEIM, V.; DERAMAIX, D. Data driven prediction models of energy use of appliances in a low-energy house. *Energy and Buildings*, v. 140, p. 81–97, 2017.

CAPYMOA. *CapyMOA: machine learning for data streams in Python*, versão 0.15.1. Disponível em: https://capymoa.org.

DEMŠAR, J. Statistical comparisons of classifiers over multiple data sets. *Journal of Machine Learning Research*, v. 7, p. 1–30, 2006.

FRIEDMAN, J. H. Multivariate adaptive regression splines. *The Annals of Statistics*, v. 19, n. 1, p. 1–67, 1991.

GAMA, J.; PINTO, C. Discretization from data streams: applications to histograms and data mining. In: *ACM Symposium on Applied Computing (SAC)*, 2006, p. 662–667.

GAMA, J.; SEBASTIÃO, R.; RODRIGUES, P. P. On evaluating stream learning algorithms. *Machine Learning*, v. 90, p. 317–346, 2013.

IKONOMOVSKA, E.; GAMA, J.; DŽEROSKI, S. Learning model trees from evolving data streams. *Data Mining and Knowledge Discovery*, v. 23, p. 128–168, 2011.

PACE, R. K.; BARRY, R. Sparse spatial autoregressions. *Statistics & Probability Letters*, v. 33, n. 3, p. 291–297, 1997.

RIBEIRO, R. P.; MONIZ, N. Imbalanced regression and extreme value prediction. *Machine Learning*, v. 109, p. 1803–1835, 2020.

ROMANO, J. D. et al. PMLB v1.0: an open-source dataset collection for benchmarking machine learning methods. *Bioinformatics*, v. 38, n. 3, p. 878–880, 2022.

# Apêndice A: resultados com o TargetMean {-}

{{TAB_PRINCIPAL_TARGETMEAN}}

Table: TargetMean com β = 4 e α = 1,02 (mesmas convenções da Tabela 4).

![HistUS e HistOS com TargetMean: razão de cada métrica em relação ao Baseline, para cada β.](../figuras/figA_beta_targetmean.pdf){width=100%}

{{TAB_CONTROLE_TARGETMEAN}}

Table: Controle de treinos com o TargetMean (mesmas convenções da Tabela 7).

Com o TargetMean, o HistOS melhorou o RMSE$_\phi$ na energydata-complete, na california e na mv, e piorou o RMSE nas cinco bases. Na sintética e na fried, os raros ficam dos dois lados da média, e repetir os raros quase não move a previsão.
