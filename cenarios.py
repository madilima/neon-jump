"""Os cenários alucinógenos, um para cada seção do nível.

Em cada desenho de fundo o pixel guarda uma "fase" de 0 a 255, e não uma cor.
Girando a paleta de cores, o desenho inteiro flui: a espiral gira, o túnel
avança, as ondas correm. É leve porque o desenho é calculado uma vez só.

As cores correm devagar de propósito. Nada deve piscar rápido, para não fazer
mal a quem tem fotossensibilidade: mantenha as velocidades abaixo de 0.5.
"""

from math import atan2, cos, exp, floor, hypot, log2, pi, sin, sqrt, tau

import pygame

from neon import area, circulo, figura, traco

REDUCAO = 4       # o fundo é calculado menor e depois esticado
MARGEM = 40       # sobra em volta da tela, para o fundo poder balançar
BORDA = 32        # sobra em volta dos enfeites, para o brilho não ser cortado
TONS = 1024


# ------------------------------------------------------- desenhos de fundo
# Recebem a posição (y vai de -1 em cima a 1 embaixo) e devolvem a fase em ciclos.

def _degrau(v):
    """Alterna entre duas metades da paleta, com uma passagem suave na borda."""
    return 0.25 * max(-1, min(1, v))


def espiral(x, y):
    return 3 * atan2(y, x) / tau + 1.3 * log2(hypot(x, y) + 0.08)


def ondas(x, y):
    return 1.5 * y + 0.3 * sin(2.9 * x) + 0.16 * sin(5.3 * x + 4 * y)


def caleidoscopio(x, y):
    r, setor = hypot(x, y), tau / 10
    a = abs(atan2(y, x) % setor - setor / 2)
    x, y = r * cos(a), r * sin(a)
    return 0.4 * (sin(6 * x) + sin(11 * y + 1) + sin(5 * (x + y))) + 0.6 * r


def tunel(x, y):
    r = hypot(x, y)
    return 0.6 / sqrt(r * r + 0.035) + _degrau(10 * r * sin(6 * atan2(y, x)))


def mandala(x, y):
    r, a = hypot(x, y), atan2(y, x)
    return 2 * r + min(1, 3 * r) * (0.24 * cos(8 * a) + 0.12 * cos(16 * a + 6 * r))


def lava(x, y):
    return 0.33 * (sin(3 * x + 1) + sin(4 * y + 2 * sin(2 * x)) + sin(2.5 * (x + y))
                   + sin(5 * hypot(x - 0.6, y + 0.3)))


def aneis(x, y):
    return 2 * hypot(x - 0.75, y) * hypot(x + 0.75, y)


def xadrez(x, y):
    r = hypot(x, y)
    a = atan2(y, x) + 2.2 * exp(-1.3 * r)
    return 0.4 * r + _degrau(8 * sin(3 * pi * r * cos(a)) * sin(3 * pi * r * sin(a)))


def galaxia(x, y):
    r, a = hypot(x, y), atan2(y, x)
    return 2 * a / tau + 1.5 * r + 0.25 * sin(7 * r - 3 * a)


def raios(x, y):
    y -= 0.55
    return 9 * atan2(y, x) / tau + 0.35 * sin(3.5 * hypot(x, y))


# ---------------------------------------------------------------- enfeites
# Figuras grandes que passam devagar ao fundo. Devolvem a imagem e, no caso do
# olho, também a íris, que se mexe para acompanhar o gato.

def _enfeite(tamanho, formas, contorno, miolo, detalhes):
    l, a = tamanho
    return figura((l + 2 * BORDA, a + 2 * BORDA), formas, contorno, miolo, detalhes,
                  origem=(-BORDA, -BORDA))


def _arco(cx, cy, rx, ry, inicio, fim, partes=24):
    return [(cx + rx * cos(inicio + (fim - inicio) * i / partes),
             cy + ry * sin(inicio + (fim - inicio) * i / partes)) for i in range(partes + 1)]


def cogumelo(cores, miolo):
    chapeu = _arco(140, 130, 104, 92, pi, tau) + _arco(140, 130, 104, 16, 0, pi)
    claro = (*cores[1], 200)
    pintas = [circulo(92, 92, 15), circulo(145, 70, 20), circulo(196, 100, 13), circulo(128, 118, 8)]
    pe = traco([(136, 330 + 2 * BORDA), (144, 230), (140, 150)], 32, 22)
    return _enfeite((280, 330), [pe, area(chapeu, 4)], cores, miolo,
                    [(p, claro) for p in pintas]), None


def agua_viva(cores, miolo):
    sino = _arco(110, 100, 76, 76, pi, tau) + _arco(110, 100, 76, 14, 0, pi)
    fios = [traco([(52 + 29 * n + 11 * sin(j * 0.9 + n), 104 + 17 * j) for j in range(9)], 5, 2)
            for n in range(5)]
    luzes = [circulo(82, 74, 9), circulo(112, 58, 12), circulo(140, 78, 8)]
    return _enfeite((220, 270), [area(sino, 4), *fios], cores, miolo,
                    [(p, (*cores[1], 190)) for p in luzes]), None


def cristal(cores, miolo):
    faces = [[(80, 24), (80, 88), (52, 232)], [(80, 88), (108, 232)], [(28, 88), (80, 88), (132, 88)]]
    lados = area([(80, 24), (132, 88), (108, 232), (52, 232), (28, 88)], 3)
    return _enfeite((160, 260), [lados], cores, miolo,
                    [(traco(f, 1.6), (*cores[0], 200)) for f in faces]), None


def olho(cores, miolo):
    alto, baixo = _arco(130, 100, 100, 58, pi, tau), _arco(130, 100, 100, 58, 0, pi)
    cilios = [traco([(130 + 88 * cos(a), 100 + 50 * sin(a)), (130 + 118 * cos(a), 100 + 86 * sin(a))],
                    4, 2) for a in (pi * n / 12 for n in (14, 16, 18, 20, 22))]
    globo = _enfeite((260, 180), [area(alto + baixo, 3), *cilios], cores, miolo,
                     [(area(_arco(130, 100, 92, 50, 0, tau), 2), (236, 226, 255, 215))])
    iris = _enfeite((90, 90), [circulo(45, 45, 28)], cores, (*cores[1], 255),
                    [(circulo(45, 45, 15), (12, 8, 30)), (circulo(37, 36, 5), (255, 255, 255))])
    return globo, iris


def flor(cores, miolo):
    petalas = [circulo(120 + 58 * cos(tau * n / 8), 120 + 58 * sin(tau * n / 8), 30)
               for n in range(8)]
    centro = [(circulo(120, 120, 34), (*cores[1], 210)), (circulo(120, 120, 18), (*cores[0], 230))]
    return _enfeite((240, 240), petalas, cores, miolo, centro), None


def planeta(cores, miolo):
    def anel(inicio, fim):
        return traco([(x, y - 0.28 * (x - 130)) for x, y in _arco(130, 105, 108, 26, inicio, fim)], 4)

    faixas = [traco([(82, 84), (130, 76), (178, 70)], 5), traco([(76, 122), (130, 122), (184, 108)], 7)]
    detalhes = [(f, (*cores[0], 120)) for f in faixas] + [(anel(0, pi), (*cores[1], 255))]
    return _enfeite((260, 210), [circulo(130, 105, 60), anel(0, tau)], cores, miolo, detalhes), None


# ---------------------------------------------------------------- cenários
# (desenho, quatro cores do fundo, ciclos por segundo, enfeite, cores do enfeite)
# Cores do enfeite: contorno à esquerda, contorno à direita e miolo. O miolo é
# sempre colorido, porque escuro com borda branca quer dizer obstáculo.

CENARIOS = [
    (espiral, [(52, 20, 140), (150, 40, 235), (240, 60, 190), (50, 90, 235)], -0.22,
     cogumelo, ((90, 255, 220), (255, 240, 120), (0, 140, 150))),
    (ondas, [(0, 70, 150), (0, 175, 195), (90, 225, 160), (40, 80, 220)], 0.24,
     agua_viva, ((255, 130, 220), (255, 190, 240), (175, 45, 185))),
    (caleidoscopio, [(235, 40, 130), (245, 140, 40), (120, 40, 210), (30, 170, 210)], 0.20,
     cristal, ((190, 255, 250), (255, 210, 250), (60, 120, 215))),
    (tunel, [(40, 15, 90), (225, 35, 110), (70, 20, 130), (40, 175, 225)], 0.30,
     olho, ((255, 220, 90), (90, 240, 200), (130, 40, 160))),
    (mandala, [(20, 120, 80), (150, 210, 60), (240, 80, 150), (110, 40, 170)], -0.24,
     flor, ((255, 210, 120), (255, 245, 150), (225, 95, 35))),
    (lava, [(140, 15, 60), (235, 65, 40), (245, 170, 55), (205, 35, 130)], 0.18,
     cogumelo, ((120, 200, 255), (130, 255, 240), (70, 50, 185))),
    (aneis, [(15, 95, 140), (50, 205, 180), (150, 60, 230), (235, 75, 170)], -0.24,
     agua_viva, ((255, 235, 120), (255, 250, 190), (215, 120, 30))),
    (xadrez, [(65, 30, 170), (100, 90, 240), (20, 165, 205), (185, 55, 225)], 0.22,
     olho, ((255, 130, 200), (255, 190, 70), (190, 45, 120))),
    (galaxia, [(40, 15, 90), (195, 35, 95), (240, 125, 60), (105, 30, 140)], -0.24,
     planeta, ((170, 220, 255), (120, 240, 255), (35, 95, 190))),
    (raios, [(245, 170, 60), (240, 80, 150), (140, 60, 235), (60, 175, 235)], 0.26,
     flor, ((130, 255, 240), (255, 170, 225), (15, 135, 145))),
]


class Cenario:
    def __init__(self, tamanho, desenho, cores, velocidade, enfeite, cores_enfeite):
        l, a = tamanho
        escala = 2 * REDUCAO / (a * REDUCAO - 2 * MARGEM)
        fases = bytes(int(desenho((i - l / 2) * escala, (j - a / 2) * escala) * 256) & 255
                      for j in range(a) for i in range(l))
        self.desenho = pygame.image.frombuffer(fases, tamanho, "P")
        self.velocidade = velocidade

        passos = TONS // len(cores)
        paleta = [tuple(round(p + (q - p) * n / passos) for p, q in zip(c1, c2))
                  for c1, c2 in zip(cores, cores[1:] + cores[:1]) for n in range(passos)]
        self.paleta = paleta * 2

        *contorno, miolo = cores_enfeite
        self.enfeite, self.iris = enfeite(contorno, (*miolo, 215))
        self.no_chao = enfeite is cogumelo

    def colorir(self, tempo):
        inicio = int(self.velocidade * tempo * TONS) % TONS
        self.desenho.set_palette(self.paleta[inicio:inicio + TONS:TONS // 256])
        return self.desenho


class Cenarios:
    ESPACO = 400           # distância entre os enfeites, em pixels
    PROFUNDIDADE = 0.2     # velocidade dos enfeites em relação ao chão

    def __init__(self, tamanho):
        self.tamanho = tamanho
        esticado = tamanho[0] + 2 * MARGEM, tamanho[1] + 2 * MARGEM
        pequeno = esticado[0] // REDUCAO, esticado[1] // REDUCAO
        self.lista = [Cenario(pequeno, *dados) for dados in CENARIOS]
        self.pequeno = pygame.Surface(pequeno)
        self.por_cima = pygame.Surface(pequeno)
        self.esticado = pygame.Surface(esticado)

    def desenhar(self, tela, secao, mudanca, tempo, camera, horizonte, gato):
        """`mudanca` vai de 0 a 1 enquanto um cenário se transforma no seguinte."""
        atual = self.lista[secao % len(self.lista)]
        anterior = self.lista[(secao - 1) % len(self.lista)]
        self.pequeno.blit(atual.colorir(tempo), (0, 0))
        if mudanca < 1:
            self.por_cima.blit(anterior.colorir(tempo), (0, 0))
            self.por_cima.set_alpha(round(255 * (1 - mudanca)))
            self.pequeno.blit(self.por_cima, (0, 0))
        pygame.transform.smoothscale(self.pequeno, self.esticado.get_size(), self.esticado)
        tela.blit(self.esticado, (MARGEM * (sin(0.37 * tempo) - 1), MARGEM * (sin(0.51 * tempo) - 1)))

        if mudanca < 1:
            self._enfeitar(tela, anterior, 1 - mudanca, tempo, camera, horizonte, gato)
        self._enfeitar(tela, atual, mudanca, tempo, camera, horizonte, gato)

    def _enfeitar(self, tela, cenario, forca, tempo, camera, horizonte, gato):
        l, a = cenario.enfeite.get_size()
        cenario.enfeite.set_alpha(round(255 * forca))
        andou = camera * self.PROFUNDIDADE
        primeiro = floor((andou - l) / self.ESPACO)
        for n in range(primeiro, primeiro + self.tamanho[0] // self.ESPACO + 3):
            sorte = n * 0.618 % 1
            x = n * self.ESPACO + 120 * sorte - andou
            if cenario.no_chao:
                y = horizonte - a + BORDA + 110 * sorte
            else:
                y = 40 - BORDA + 190 * sorte + 14 * sin(1.3 * tempo + 2 * n)
            tela.blit(cenario.enfeite, (x, y), (0, 0, l, horizonte - y))
            if cenario.iris:
                cx, cy = x + l / 2, y + BORDA + 100
                longe = hypot(gato[0] - cx, gato[1] - cy) or 1
                cenario.iris.set_alpha(round(255 * forca))
                tela.blit(cenario.iris, cenario.iris.get_rect(
                    center=(cx + 34 * (gato[0] - cx) / longe, cy + 16 * (gato[1] - cy) / longe)))
