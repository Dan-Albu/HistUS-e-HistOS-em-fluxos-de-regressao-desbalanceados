"""PiD - Partition Incremental Discretization (Gama e Pinto, 2006), com as duas camadas.

Camada 1: discretizacao fina, iniciada com larguras iguais e refinada por divisoes.
    Regras do artigo original (Update-Layer1):
    - se (1 + n_k) / (N + 2) > alpha, o intervalo k e dividido e a contagem e repartida
      ao meio; no meio do dominio, divide-se no ponto medio; numa borda, cria-se um
      intervalo de mesma largura (step) alem dela;
    - o minimo e o maximo observados sao registrados.
    Diferenca em relacao ao original: no PiD de Gama e Pinto, um valor fora da faixa vai
    para o intervalo da borda. Aqui, como o artigo de Aminian et al. descreve na Secao 2.2
    ("se um novo valor fica fora da estrutura atual, o PiD ajusta os limites"), a camada 1
    ganha novos intervalos ate cobrir o valor. Isso evita acumular toda a cauda num unico
    intervalo da borda.
Camada 2: histograma final de LARGURAS IGUAIS sobre [minimo, maximo] observados,
    obtido somando as contagens da camada 1.

A raridade usada pelo HistUS/HistOS (Eq. 2 do artigo de Aminian et al.) e calculada
sobre a camada 2: rho_j = n_j / max_l n_l. Com larguras iguais, a contagem e
proporcional a densidade, e rho passa a medir raridade.

Escolhas da equipe (nao especificadas no artigo nem no PiD), declaradas no relatorio:
    n_init      faixa indicativa da camada 1 = [min, max] dos primeiros n_init valores
    n_bins_l1   numero inicial de intervalos da camada 1 (o artigo do PiD usou 200)
    alpha_split limiar de divisao da camada 1
    n_bins_l2   numero de intervalos da camada 2 (100, o mesmo k da relevancia)
    max_ext     maximo de intervalos criados de uma vez ao estender a camada 1
    largura minima: um intervalo da camada 1 so e dividido se for mais largo que step/1024.
                Sem isso, um valor repetido muitas vezes (alvo discreto) gera divisoes sem
                fim em torno do mesmo ponto.
    refresh     a camada 2 e reconstruida a partir da camada 1 quando a faixa observada
                muda e a cada `refresh` valores; entre reconstrucoes, cada novo valor
                soma 1 ao seu intervalo da camada 2
"""
import bisect
import math


class PiD:
    def __init__(self, n_bins_l1=200, alpha_split=0.01, n_bins_l2=100, n_init=100, refresh=500,
                 max_ext=50):
        self.max_ext = max_ext
        self.n_bins_l1 = n_bins_l1
        self.alpha_split = alpha_split
        self.k2 = n_bins_l2
        self.n_init = n_init
        self.refresh = refresh
        self._buffer = []
        self.ready = False
        self.n = 0
        self.breaks, self.counts = [], []
        self.lo, self.hi = math.inf, -math.inf
        self.l2, self.w2 = [0.0] * n_bins_l2, 1.0
        self._since = 0

    # ---------------- camada 1 ----------------
    def _init_layer1(self):
        lo, hi = min(self._buffer), max(self._buffer)
        if hi <= lo:
            lo, hi = lo - 0.5, hi + 0.5
        self.step = (hi - lo) / self.n_bins_l1
        self.breaks = [lo + i * self.step for i in range(self.n_bins_l1 + 1)]
        self.counts = [0.0] * self.n_bins_l1
        self.ready = True
        for v in self._buffer:
            self.lo, self.hi = min(self.lo, v), max(self.hi, v)
            self._update_l1(v)
        self._buffer = []
        self._build_l2()

    def _estender(self, x):
        """Valor fora da camada 1: novos intervalos de largura `step` ate cobri-lo
        (no maximo `max_ext` por vez; se faltar mais, eles dividem a distancia)."""
        if x < self.breaks[0]:
            gap = self.breaks[0] - x
            m = math.ceil(gap / self.step)
            w = self.step if m <= self.max_ext else gap / self.max_ext
            m = min(m, self.max_ext)
            self.breaks = [self.breaks[0] - w * i for i in range(m, 0, -1)] + self.breaks
            self.counts = [0.0] * m + self.counts
        elif x > self.breaks[-1]:
            gap = x - self.breaks[-1]
            m = math.ceil(gap / self.step)
            w = self.step if m <= self.max_ext else gap / self.max_ext
            m = min(m, self.max_ext)
            self.breaks = self.breaks + [self.breaks[-1] + w * i for i in range(1, m + 1)]
            self.counts = self.counts + [0.0] * m

    def _update_l1(self, x):
        if x < self.breaks[0] or x > self.breaks[-1]:
            self._estender(x)
        nb = len(self.counts)
        if x <= self.breaks[0]:
            k = 0
        elif x >= self.breaks[-1]:
            k = nb - 1
        else:
            k = min(bisect.bisect_right(self.breaks, x) - 1, nb - 1)
        self.counts[k] += 1
        self.n += 1
        largura = self.breaks[k + 1] - self.breaks[k]
        if (1 + self.counts[k]) / (self.n + 2) > self.alpha_split and largura > self.step / 1024:
            val = self.counts[k] / 2.0
            self.counts[k] = val
            if k == 0:
                self.breaks.insert(0, self.breaks[0] - self.step)
                self.counts.insert(0, val)
            elif k == nb - 1:
                self.breaks.append(self.breaks[-1] + self.step)
                self.counts.append(val)
            else:
                mid = (self.breaks[k] + self.breaks[k + 1]) / 2.0
                self.breaks.insert(k + 1, mid)
                self.counts.insert(k + 1, val)

    # ---------------- camada 2 ----------------
    def _l2_bin(self, y):
        j = int((y - self.lo) / self.w2)
        return 0 if j < 0 else (self.k2 - 1 if j >= self.k2 else j)

    def _build_l2(self):
        """Larguras iguais sobre [lo, hi]; cada intervalo da camada 1 reparte sua contagem
        entre os intervalos da camada 2 que ele cobre, em proporcao a sobreposicao.
        Os intervalos das bordas da camada 1 vao ate o minimo/maximo observados."""
        k2, lo, hi = self.k2, self.lo, self.hi
        self.w2 = (hi - lo) / k2 if hi > lo else 1.0
        l2 = [0.0] * k2
        nb = len(self.counts)
        for i, c in enumerate(self.counts):
            if c == 0:
                continue
            a = min(self.breaks[i], lo) if i == 0 else self.breaks[i]
            b = max(self.breaks[i + 1], hi) if i == nb - 1 else self.breaks[i + 1]
            a2, b2 = max(a, lo), min(b, hi)
            if b2 <= a2:  # alem dos dados (divisao de borda) ou intervalo degenerado
                l2[0 if b <= lo else (k2 - 1 if a >= hi else self._l2_bin(a2))] += c
                continue
            j0, j1 = self._l2_bin(a2), self._l2_bin(b2)
            if j0 == j1:
                l2[j0] += c
                continue
            span = b2 - a2
            for j in range(j0, j1 + 1):
                ja, jb = lo + j * self.w2, lo + (j + 1) * self.w2
                ov = min(b2, jb) - max(a2, ja)
                if ov > 0:
                    l2[j] += c * ov / span
        self.l2 = l2
        self._since = 0

    # ---------------- interface ----------------
    def update(self, y):
        if not self.ready:
            self._buffer.append(y)
            if len(self._buffer) >= self.n_init:
                self._init_layer1()
            return
        changed = False
        if y < self.lo:
            self.lo, changed = y, True
        if y > self.hi:
            self.hi, changed = y, True
        self._update_l1(y)
        self._since += 1
        if changed or self._since >= self.refresh:
            self._build_l2()
        else:
            self.l2[self._l2_bin(y)] += 1.0

    def relative_density(self, y):
        """rho_j da Eq. 2, calculado na camada 2."""
        if not self.ready:
            return 0.0
        top = max(self.l2)
        return self.l2[self._l2_bin(y)] / top if top > 0 else 0.0

    def probability(self, y, beta):
        """Eq. 1: P(i) = exp(-beta * rho_j)."""
        return math.exp(-beta * self.relative_density(y))
