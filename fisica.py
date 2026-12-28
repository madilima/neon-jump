"""Regras do jogo, sem nada de gráficos: movimento, salto e colisões.

Tudo é medido em blocos e segundos. Para a física o gato é um quadrado de
1 x 1 bloco, e (x, y) é o canto inferior esquerdo dele. O chão fica em y = 0.
"""

from math import floor

DT = 1 / 120              # duração de um passo da simulação
VELOCIDADE = 10.4         # blocos por segundo
ALTURA_SALTO = 2.2        # blocos
TEMPO_SALTO = 0.42        # segundos no ar, saltando no plano
GRAVIDADE = 8 * ALTURA_SALTO / TEMPO_SALTO ** 2
IMPULSO = GRAVIDADE * TEMPO_SALTO / 2
QUEDA_MAXIMA = 26.0

TOLERANCIA_POUSO = 0.3    # quanto o gato pode "raspar" a quina e ainda pousar
FOLGA_BLOCO = 0.15        # margem perdoada ao bater em blocos
ESPINHO_X = (0.35, 0.65)  # a área que mata é menor que o desenho do espinho
ESPINHO_ALTURA = 0.5


class Nivel:
    def __init__(self, secoes):
        self.blocos = set()
        self.espinhos = set()
        self.inicios = []     # coluna em que cada seção começa
        coluna = 0
        for secao in secoes:
            linhas = secao.strip("\n").split("\n")
            self.inicios.append(coluna)
            for altura, linha in enumerate(reversed(linhas)):
                for i, simbolo in enumerate(linha):
                    if simbolo == "#":
                        self.blocos.add((coluna + i, altura))
                    elif simbolo == "^":
                        self.espinhos.add((coluna + i, altura))
                    elif simbolo != ".":
                        raise ValueError(f"Símbolo desconhecido no nível: {simbolo!r}")
            coluna += max(len(linha) for linha in linhas)
        self.fim = coluna
        self.altura = 1 + max(l for _, l in self.blocos | self.espinhos)


def passo(nivel, x, y, vy, no_chao, segurando):
    """Avança um passo. Devolve (x, y, vy, no_chao, evento)."""
    evento = None
    if segurando and no_chao:
        vy = IMPULSO
        evento = "pulou"

    x += VELOCIDADE * DT
    y += vy * DT - GRAVIDADE * DT * DT / 2
    vy = max(vy - GRAVIDADE * DT, -QUEDA_MAXIMA)

    colunas = range(floor(x), floor(x + 1) + 1)
    linhas = range(floor(y) - 1, floor(y + 1) + 1)

    # Pouso: no chão ou no topo de um bloco
    apoio = 0.0 if y <= 0 else None
    if vy <= 0:
        for c in colunas:
            if c >= x + 1:
                continue
            for l in linhas:
                topo = l + 1
                if (c, l) in nivel.blocos and topo - TOLERANCIA_POUSO <= y <= topo:
                    apoio = topo if apoio is None else max(apoio, topo)
    pousou = apoio is not None
    if pousou:
        y, vy = float(apoio), 0.0

    # Batidas
    f = FOLGA_BLOCO
    for c in colunas:
        for l in linhas:
            if (c, l) in nivel.blocos:
                if x + f < c + 1 and x + 1 - f > c and y + f < l + 1 and y + 1 - f > l:
                    return x, y, vy, pousou, "morreu"
            elif (c, l) in nivel.espinhos:
                if (x < c + ESPINHO_X[1] and x + 1 > c + ESPINHO_X[0]
                        and y < l + ESPINHO_ALTURA and y + 1 > l):
                    return x, y, vy, pousou, "morreu"

    if x >= nivel.fim:
        return x, y, vy, pousou, "venceu"
    if pousou and not no_chao:
        evento = "pousou"
    return x, y, vy, pousou, evento
