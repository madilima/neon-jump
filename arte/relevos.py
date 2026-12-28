"""Paisagens que passam devagar ao fundo: montanhas, cidades, grutas, corais...

Cada função recorta silhuetas numa folha. Depois `relevo` dá volume a elas,
como se fossem almofadas iluminadas pelo sol do cenário, com textura e névoa.
"""

import random
from math import cos, pi, sin, tau

import numpy as np
import pygame

from .textura import borrar, degrau, imagem, malha, misturar, ruido


class Folha:
    """O que sai por um lado da folha entra pelo outro, para a paisagem não ter emenda."""

    def __init__(self, largura, altura, semente):
        self.l, self.a, self.semente = largura, altura, semente
        self.papel = pygame.Surface((2 * largura, 2 * altura), 0, 32)
        self.sorteio = random.Random(semente)

    def _tinta(self, acesa, furo):
        return (0, 0, 0) if furo else (255, 255, 0) if acesa else (255, 0, 0)

    def poligono(self, pontos, acesa=False, furo=False):
        for d in (-self.l, 0, self.l):
            pygame.draw.polygon(self.papel, self._tinta(acesa, furo),
                                [(2 * (x + d), 2 * y) for x, y in pontos])

    def caixa(self, x0, y0, x1, y1, acesa=False, furo=False):
        self.poligono([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], acesa, furo)

    def elipse(self, x, y, rx, ry, acesa=False, furo=False):
        for d in (-self.l, 0, self.l):
            pygame.draw.ellipse(self.papel, self._tinta(acesa, furo),
                                (2 * (x + d - rx), 2 * (y - ry), 4 * rx, 4 * ry))

    def traco(self, pontos, r0, r1):
        n = len(pontos) - 1
        for i, ((x0, y0), (x1, y1)) in enumerate(zip(pontos, pontos[1:])):
            partes = max(2, int(max(abs(x1 - x0), abs(y1 - y0)) / 2))
            for j in range(partes + 1):
                t = j / partes
                r = r0 + (r1 - r0) * (i + t) / n
                self.elipse(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, r, r)

    def serra(self, alturas, teto=False):
        """Preenche do chão até a altura de cada coluna, ou do teto para baixo."""
        pontos = [(x, h if teto else self.a - h) for x, h in enumerate(alturas)]
        base = 0 if teto else self.a
        pygame.draw.polygon(self.papel, (255, 0, 0),
                            [(2 * x, 2 * y) for x, y in [(0, base), *pontos, (self.l, pontos[0][1]),
                                                         (self.l, base)]])

    def linha(self, celula, oitavas=5, outra=0):
        return ruido(self.l, 1, celula, oitavas, self.semente + outra)[0]

    def morros(self, quantos, largura, altura, forma):
        """Junta vários morros iguais; `forma` recebe a distância do centro, de 0 a 1."""
        x, perfil = np.arange(self.l), np.zeros(self.l)
        for i in range(quantos):
            centro = (i + self.sorteio.uniform(-0.3, 0.3)) * self.l / quantos
            d = np.abs((x - centro + self.l / 2) % self.l - self.l / 2)
            meio = self.sorteio.uniform(*largura)
            perfil = np.maximum(perfil, self.sorteio.uniform(*altura) * self.a * forma(d / meio))
        return perfil

    def pronta(self):
        menor = pygame.transform.smoothscale(self.papel, (self.l, self.a))
        dados = np.frombuffer(pygame.image.tostring(menor, "RGB"), np.uint8).reshape(self.a, self.l, 3)
        return dados[..., 0].astype(np.float32) / 255, dados[..., 1].astype(np.float32) / 255


# ---------------------------------------------------------------- paisagens

def montanhas(f):
    crista = 1 - np.abs(2 * f.linha(f.l / 5, 7) - 1)
    f.serra(f.a * (0.12 + 0.84 * crista ** 1.6))


def picos(f):
    f.serra(f.morros(11, (50, 95), (0.45, 0.97), lambda d: np.clip(1 - d ** 3.2, 0, 1) ** 0.6)
            + f.a * 0.14 * f.linha(60))


def dunas(f):
    x = np.arange(f.l) / f.l * tau
    onda = 0.5 + 0.5 * np.sin(3 * x + 0.85 * np.sin(3 * x + f.semente) + f.semente)
    f.serra(f.a * (0.3 + 0.42 * onda + 0.16 * np.sin(2 * x + 0.7 * np.sin(5 * x))))


def mesas(f):
    alto = f.morros(6, (80, 170), (0.5, 0.95), lambda d: degrau(-d, -1.0, -0.86) * 0.7
                    + degrau(-d, -0.72, -0.62) * 0.3)
    f.serra(np.maximum(alto - f.a * 0.05 * f.linha(30, 4), f.a * (0.12 + 0.18 * f.linha(200))))


def nuvens(f):
    for _ in range(54):
        r = f.sorteio.uniform(34, 92)
        f.elipse(f.sorteio.uniform(0, f.l), f.a * f.sorteio.uniform(0.72, 1.1), r * 1.25, r)


def gelo(f):
    for i in range(10):
        x = (i + f.sorteio.uniform(-0.25, 0.25)) * f.l / 10
        l, h = f.sorteio.uniform(70, 150), f.a * f.sorteio.uniform(0.35, 0.95)
        f.poligono([(x - l, f.a), (x - 0.7 * l, f.a - 0.45 * h), (x - 0.25 * l, f.a - 0.7 * h),
                    (x - 0.05 * l, f.a - h), (x + 0.3 * l, f.a - 0.62 * h), (x + 0.62 * l, f.a - 0.5 * h),
                    (x + l, f.a)])


def pinheiros(f):
    f.serra(f.a * (0.08 + 0.12 * f.linha(150)))
    for i in range(38):
        x = (i + f.sorteio.uniform(-0.4, 0.4)) * f.l / 38
        h = f.a * f.sorteio.uniform(0.4, 0.96)
        for n in range(6):
            y, l = f.a - h * (1 - n * 0.155), h * (0.07 + 0.037 * n)
            f.poligono([(x, y), (x + l, y + 0.25 * h), (x + 0.3 * l, y + 0.22 * h),
                        (x - 0.3 * l, y + 0.22 * h), (x - l, y + 0.25 * h)])


def floresta(f):
    """Árvores retorcidas, com copas em tufos."""
    f.serra(f.a * (0.06 + 0.1 * f.linha(120)))
    s = f.sorteio

    def galho(x, y, angulo, comprimento, raio, nivel):
        meio = x + comprimento * 0.5 * cos(angulo) + s.uniform(-8, 8), y + comprimento * 0.5 * sin(angulo)
        fim = x + comprimento * cos(angulo), y + comprimento * sin(angulo)
        f.traco([(x, y), meio, fim], raio, raio * 0.6)
        if nivel == 0:
            for _ in range(5):
                r = s.uniform(12, 24)
                f.elipse(fim[0] + s.uniform(-24, 24), fim[1] + s.uniform(-14, 10), r * 1.3, r)
            return
        for desvio in (-0.55, 0.05, 0.6):
            galho(*fim, angulo + desvio + s.uniform(-0.15, 0.15), comprimento * 0.62, raio * 0.55, nivel - 1)

    for i in range(8):
        galho((i + s.uniform(-0.25, 0.25)) * f.l / 8, f.a, -pi / 2 + s.uniform(-0.2, 0.2),
              f.a * s.uniform(0.32, 0.46), 13, 2)


def recife(f):
    f.serra(f.a * (0.1 + 0.2 * f.linha(140)))
    s = f.sorteio

    def coral(x, y, angulo, comprimento, raio, nivel):
        fim = x + comprimento * cos(angulo), y + comprimento * sin(angulo)
        f.traco([(x, y), fim], raio, raio * 0.75)
        if nivel:
            for desvio in (-0.5, 0.45):
                coral(*fim, angulo + desvio + s.uniform(-0.2, 0.2), comprimento * 0.74, raio * 0.76, nivel - 1)

    for i in range(16):
        x = (i + s.uniform(-0.3, 0.3)) * f.l / 16
        if i % 3 == 0:
            r = s.uniform(38, 74)
            f.elipse(x, f.a - 0.1 * f.a, r * 1.2, r)
        elif i % 3 == 1:
            coral(x, f.a, -pi / 2, f.a * s.uniform(0.2, 0.3), 10, 4)
        else:
            for n in range(5):
                h = f.a * s.uniform(0.25, 0.7)
                f.traco([(x + 17 * n - 34, f.a), (x + 21 * n - 42, f.a - h)], 8, 10)


def gruta(f):
    """Pontas de pedra arredondadas, que nascem do chão."""
    s = f.sorteio
    f.serra(f.a * (0.1 + 0.2 * f.linha(120)))
    for i in range(22):
        x, l, h = (i + s.uniform(-0.4, 0.4)) * f.l / 22, s.uniform(16, 40), f.a * s.uniform(0.3, 0.95)
        f.traco([(x, f.a), (x + s.uniform(-8, 8), f.a - 0.5 * h), (x, f.a - h)], l, 5)


def estalactites(f):
    s = f.sorteio
    f.serra(f.a * (0.1 + 0.25 * f.linha(140)), teto=True)
    for i in range(30):
        x, l, h = (i + s.uniform(-0.4, 0.4)) * f.l / 30, s.uniform(12, 34), f.a * s.uniform(0.3, 0.97)
        f.poligono([(x - l, 0), (x - 0.45 * l, h * 0.4), (x, h), (x + 0.4 * l, h * 0.45), (x + l, 0)])


def tentaculos(f):
    s = f.sorteio
    f.serra(f.a * (0.05 + 0.12 * f.linha(160)))
    for i in range(15):
        x, h, giro = (i + s.uniform(-0.3, 0.3)) * f.l / 15, f.a * s.uniform(0.4, 0.92), s.uniform(0, tau)
        pontos = [(x + (8 + 34 * t) * sin(giro + 5.2 * t), f.a - h * t) for t in np.linspace(0, 1, 14)]
        f.traco(pontos, s.uniform(11, 18), 2.5)


def cidade(f):
    s = f.sorteio
    for fila in range(2):
        for i in range(24):
            x, l = (i + s.uniform(-0.3, 0.3)) * f.l / 24, s.uniform(22, 44)
            h = f.a * (s.uniform(0.45, 0.97) if fila == 0 else s.uniform(0.2, 0.6))
            f.caixa(x - l, f.a - h, x + l, f.a)
            if s.random() < 0.5:
                f.caixa(x - l * 0.55, f.a - h - 0.03 * f.a - 6, x + l * 0.55, f.a - h)
            if s.random() < 0.4:
                f.caixa(x - 1.2, f.a - h - 34, x + 1.2, f.a - h)
            for wy in np.arange(f.a - h + 9, f.a - 8, 11):
                for wx in np.arange(x - l + 6, x + l - 7, 9):
                    if s.random() < 0.34:
                        f.caixa(wx, wy, wx + 4.5, wy + 6, acesa=True)
            if s.random() < 0.35:
                f.caixa(x + l - 7, f.a - h + 14, x + l - 3, f.a - h * 0.45, acesa=True)


def colunas(f):
    """Galeria de arcos."""
    passo = f.l / 8
    f.caixa(0, f.a * 0.05, f.l, f.a)
    for i in range(8):
        x, meio = i * passo, passo * 0.33
        f.elipse(x + passo / 2, f.a * 0.42, meio, f.a * 0.22, furo=True)
        f.caixa(x + passo / 2 - meio, f.a * 0.42, x + passo / 2 + meio, f.a, furo=True)
        f.caixa(x - 0.21 * passo, f.a * 0.4, x + 0.21 * passo, f.a * 0.44)
        f.caixa(x - 0.21 * passo, f.a * 0.92, x + 0.21 * passo, f.a)
        f.elipse(x, f.a * 0.18, 9, 9, acesa=True)
    for y in (0.0, 0.07):
        f.caixa(0, f.a * y, f.l, f.a * (y + 0.03))


def doces(f):
    """Morros de glacê, balas e bengalas de açúcar."""
    s = f.sorteio
    x = np.arange(f.l) / f.l * tau
    f.serra(f.a * (0.3 + 0.13 * np.sin(3 * x + f.semente) + 0.07 * np.sin(7 * x)))
    for i in range(9):
        x, h = (i + s.uniform(-0.25, 0.25)) * f.l / 9, f.a * s.uniform(0.55, 0.92)
        if i % 2:
            pontos = [(x, f.a), (x, f.a - h * 0.8)]
            pontos += [(x + 20 - 20 * cos(t), f.a - h * 0.8 - 22 * sin(t)) for t in np.linspace(0.2, pi, 8)]
            f.traco(pontos, 8, 8)
        else:
            r = s.uniform(38, 58)
            f.elipse(x, f.a - h * 0.42, r, r * 0.95)
            f.caixa(x - r, f.a - h * 0.42, x + r, f.a)


def maquinas(f):
    s = f.sorteio
    f.caixa(0, f.a * 0.86, f.l, f.a)
    for i in range(7):
        x, r = (i + s.uniform(-0.2, 0.2)) * f.l / 7, s.uniform(58, 104)
        y = f.a - r * s.uniform(0.35, 0.9)
        for n in range(14):
            a = tau * n / 14 + i
            quina = [(1.18, -0.07), (1.18, 0.07), (0.92, 0.12), (0.92, -0.12)]
            f.poligono([(x + r * d * cos(a + b), y + r * d * sin(a + b)) for d, b in quina])
        f.elipse(x, y, r, r)
        f.elipse(x, y, r * 0.66, r * 0.66, furo=True)
        for n in range(3):
            a = pi * n / 3 + i
            f.traco([(x - r * 0.7 * cos(a), y - r * 0.7 * sin(a)), (x + r * 0.7 * cos(a), y + r * 0.7 * sin(a))],
                    8, 8)
        f.elipse(x, y, r * 0.2, r * 0.2)
        x += f.l / 14
        h = f.a * s.uniform(0.5, 0.95)
        f.caixa(x - 15, f.a - h, x + 15, f.a)
        f.caixa(x - 20, f.a - h, x + 20, f.a - h + 10)
        for n in range(3):
            f.caixa(x - 5, f.a - h + 26 + 24 * n, x + 5, f.a - h + 36 + 24 * n, acesa=True)


def pagodes(f):
    s = f.sorteio
    f.serra(f.a * (0.06 + 0.12 * f.linha(170)))
    for i in range(5):
        x, andares = (i + s.uniform(-0.2, 0.2)) * f.l / 5, s.choice((3, 4, 5))
        base, y = s.uniform(46, 62), f.a * 0.95
        alto = f.a * 0.8 / 5
        for n in range(andares):
            l = base * (1 - 0.14 * n)
            f.caixa(x - l * 0.62, y - alto, x + l * 0.62, y)
            for wx in (-0.34, 0, 0.34):
                f.caixa(x + l * wx - 4, y - alto * 0.62, x + l * wx + 4, y - alto * 0.2, acesa=True)
            y -= alto * 0.8
            f.poligono([(x - l * 1.3, y - 7), (x - l, y + 4), (x + l, y + 4), (x + l * 1.3, y - 7),
                        (x + l * 0.62, y - alto * 0.42), (x - l * 0.62, y - alto * 0.42)])
            y -= alto * 0.2
        f.caixa(x - 2, y - 34, x + 2, y)


def mel(f):
    """Mel escorrendo do teto."""
    s = f.sorteio
    f.serra(f.a * (0.15 + 0.2 * f.linha(120)), teto=True)
    for i in range(24):
        x, h, r = (i + s.uniform(-0.4, 0.4)) * f.l / 24, f.a * s.uniform(0.3, 0.88), s.uniform(9, 19)
        f.poligono([(x - 2.4 * r, 0), (x - r, h * 0.3), (x - 0.7 * r, h), (x + 0.7 * r, h), (x + r, h * 0.3),
                    (x + 2.4 * r, 0)])
        f.elipse(x, h, r, r * 1.2)


def favos(f):
    s, lado = f.sorteio, 25
    for i in range(int(f.l / (lado * 1.5)) + 1):
        for j in range(s.choice((1, 2, 2, 3, 4))):
            x, y = i * f.l / round(f.l / (lado * 1.5)), f.a - lado * (0.4 + 1.732 * j + 0.866 * (i % 2))
            f.poligono([(x + lado * cos(pi * k / 3), y + lado * sin(pi * k / 3)) for k in range(6)])
            f.poligono([(x + lado * 0.72 * cos(pi * k / 3), y + lado * 0.72 * sin(pi * k / 3))
                        for k in range(6)], acesa=s.random() < 0.45)


# --------------------------------------------------------------- iluminação

ASPEREZA = {cidade: 0.2, colunas: 0.25, pagodes: 0.2, maquinas: 0.25, nuvens: 0.3, doces: 0.08, dunas: 0.45,
            gelo: 0.5, favos: 0.2, mel: 0.05, tentaculos: 0.35}


def relevo(paisagem, largura, altura, semente, tom, nevoa, tom_luz, tom_janela, distancia):
    """`distancia` vai de 0 (perto) a 1 (longe, quase sumindo na névoa)."""
    teto = paisagem in (estalactites, mel)
    folha = Folha(largura, altura, semente)
    paisagem(folha)
    massa, janelas = folha.pronta()
    aspereza = ASPEREZA.get(paisagem, 1.0)
    corpo = 30 * borrar(massa, 14, True) + 9 * borrar(massa, 4, True)
    corpo = corpo + aspereza * 15 * (ruido(largura, altura, 34, 5, semente) - 0.5)
    nx = np.roll(corpo, 1, 1) - np.roll(corpo, -1, 1)
    ny = np.roll(corpo, 1, 0) - np.roll(corpo, -1, 0)
    ny[0], ny[-1] = 0, 0
    tamanho = np.sqrt(nx * nx + ny * ny + 1)
    lx, ly, lz = -0.7, -0.55, 0.45               # a luz vem sempre de cima, à esquerda
    difusa = np.clip((nx * lx + ny * ly + lz) / tamanho, 0, 1)

    beira = np.clip(massa - np.roll(np.roll(massa, 3, 0), 2, 1), 0, 1) * (not teto)
    rgb = tom * (0.32 + 1.15 * difusa)[..., None] + tom_luz * (0.5 * beira)[..., None]
    y = malha(largura, altura)[1] / altura
    rgb = misturar(rgb, nevoa, np.clip(0.52 * distancia + (0 if teto else 0.5) * degrau(y, 0.35, 1.05), 0, 0.92))
    if janelas.any():
        rgb = misturar(rgb, tom_janela, janelas * (1 - 0.45 * distancia))
        rgb = rgb + tom_janela * (0.4 * borrar(janelas, 7, True) * (1 - 0.4 * distancia))[..., None]
    if paisagem is nuvens:
        massa = borrar(massa, 5, True)
    return imagem(rgb, massa)
