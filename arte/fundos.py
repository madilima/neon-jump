"""Os vinte céus: desenhos que fluem sem parar.

Em cada desenho o pixel guarda uma "fase", em ciclos, e não uma cor. Girando a
paleta, tudo flui: a espiral gira, o túnel avança, as ondas correm. É leve
porque o desenho é calculado uma vez só.

As cores correm devagar de propósito. Nada deve piscar rápido, para não fazer
mal a quem tem fotossensibilidade: mantenha as velocidades abaixo de 0.3.
"""

from math import pi, tau

import numpy as np
import pygame

from .textura import degrau, imagem, malha, misturar, ruido

FAIXAS = 4        # cores por paleta; cada uma vira um "cordão" em relevo
TONS = 1024


# Cada desenho recebe as posições x e y (y vai de -1 em cima a 1 embaixo) e
# devolve a fase. Pode devolver também uma sombra fixa, de 0 a 1.

def _polar(x, y):
    return np.hypot(x, y), np.arctan2(y, x)


def _alternar(v):
    """Salta entre duas metades da paleta, com uma passagem suave na borda."""
    return 0.25 * np.clip(v, -1, 1)


def _manchas(x, celula, semente):
    return ruido(x.shape[1], x.shape[0], celula, 3, semente)


def espiral(x, y):
    r, a = _polar(x, y)
    return 3 * a / tau + 1.3 * np.log2(r + 0.08), 0.35 + 0.65 * degrau(r, 0, 0.5)


def ondas(x, y):
    m = _manchas(x, 220, 2)
    return 1.3 * y + 0.3 * np.sin(2.9 * x) + 0.14 * np.sin(5.3 * x + 4 * y) + 0.7 * m


def caleidoscopio(x, y):
    r, a = _polar(x, y)
    a = np.abs(a % (tau / 10) - tau / 20)
    x, y = r * np.cos(a), r * np.sin(a)
    return 0.38 * (np.sin(6 * x) + np.sin(11 * y + 1) + np.sin(5 * (x + y))) + 0.6 * r


def tunel(x, y):
    r, a = _polar(x, y)
    fase = 0.62 / np.sqrt(r * r + 0.03) + _alternar(10 * r * np.sin(6 * a))
    return fase, 0.12 + 0.88 * degrau(r, 0.02, 0.9)


def mandala(x, y):
    r, a = _polar(x, y)
    return 1.9 * r + np.minimum(1, 3 * r) * (0.24 * np.cos(8 * a) + 0.12 * np.cos(16 * a + 6 * r))


def lava(x, y):
    m = _manchas(x, 260, 6)
    return 2.0 * _manchas(x, 230, 7) + 0.3 * np.sin(3 * x + 8 * m) + 0.6 * y


def aneis(x, y):
    return 1.7 * np.hypot(x - 0.75, y) * np.hypot(x + 0.75, y)


def xadrez(x, y):
    r, a = _polar(x, y)
    a = a + 2.2 * np.exp(-1.3 * r)
    casas = np.sin(3 * pi * r * np.cos(a)) * np.sin(3 * pi * r * np.sin(a))
    return 0.4 * r + _alternar(8 * casas), 0.45 + 0.55 * degrau(np.abs(casas), 0, 0.3)


def galaxia(x, y):
    r, a = _polar(x, y)
    m = _manchas(x, 160, 9)
    return 2 * a / tau + 1.5 * r + 0.25 * np.sin(7 * r - 3 * a) + 0.5 * m, 0.45 + 0.75 * m


def raios(x, y):
    r, a = _polar(x, y - 0.5)
    return 9 * a / tau + 0.35 * np.sin(3.5 * r)


def aurora(x, y):
    dobra = 0.5 * np.sin(2.2 * x + 1.4 * y) + 0.22 * np.sin(5.1 * x - 2.5 * y)
    cortina = 0.5 + 0.5 * np.sin(38 * x + 26 * dobra)
    luz = degrau(-y, -0.65, 0.35) * (0.72 + 0.28 * cortina)
    return 0.9 * x + 0.9 * dobra + 0.2 * y, 0.16 + 0.84 * luz


def catavento(x, y):
    r, a = _polar(x, y)
    return 0.35 * r + _alternar(12 * r * np.sin(6 * a + 4.5 * r))


def marmore(x, y):
    return 1.0 * (0.5 * x + y) + 1.9 * _manchas(x, 260, 13)


def fractal(x, y):
    """Conjunto de Julia, colorido pelo tempo que cada ponto leva para escapar."""
    z = (x + 1j * y).astype(np.complex64) * 0.95
    voltas = np.zeros(x.shape, np.float32)
    vivo = np.ones(x.shape, bool)
    for n in range(40):
        z = np.where(vivo, z * z + (-0.7269 + 0.1889j), z)
        tamanho = np.abs(z)
        saiu = vivo & (tamanho > 8)
        voltas[saiu] = n + 1 - np.log2(np.log2(tamanho[saiu]) / 3)
        vivo &= ~saiu
    voltas[vivo] = 40 + 6 * np.abs(z[vivo])
    return 0.085 * voltas


def engrenagens(x, y):
    r, a = _polar(x, y)
    anel = np.floor(r * 3.4)
    fresta = np.abs(r * 3.4 - anel - 0.5) * 2
    sentido = 1 - 2 * (anel % 2)
    return sentido * (2 + anel) * a / tau + 0.35 * anel, 1 - 0.8 * degrau(fresta, 0.8, 1)


def escamas(x, y):
    lado, fase, sombra = 0.42, np.zeros_like(x), np.zeros_like(x)
    for j in range(-6, 9):                      # as de baixo cobrem as de cima
        cx = (x + (j % 2) * lado) % (2 * lado) - lado
        d = np.hypot(cx, y - (j + 1) * lado / 2) / lado
        dentro = d < 1
        fase[dentro] = (1.25 * d + 0.13 * j)[dentro]
        sombra[dentro] = (1 - 0.75 * degrau(d, 0.82, 1))[dentro]
    return fase, sombra


def abismo(x, y):
    r, a = _polar(x, y)
    return (2 * a / tau + 1.4 * np.log2(r + 0.1) + 0.8 * _manchas(x, 200, 17),
            0.12 + 0.88 * degrau(r, 0, 0.9))


def colmeia(x, y):
    lado = 0.2
    q = (x * 3 ** 0.5 / 3 - y / 3) / lado
    r = y * 2 / 3 / lado
    s = -q - r
    rq, rr, rs = np.round(q), np.round(r), np.round(s)
    dq, dr, ds = np.abs(rq - q), np.abs(rr - r), np.abs(rs - s)
    rq = np.where((dq > dr) & (dq > ds), -rr - rs, rq)
    rr = np.where((dr >= dq) & (dr > ds), -rq - rs, rr)
    px, py = lado * 3 ** 0.5 * (rq + rr / 2), lado * 1.5 * rr
    dx, dy = np.abs(x - px), np.abs(y - py)
    borda = np.maximum(dx, dx / 2 + dy * 3 ** 0.5 / 2) / (lado * 3 ** 0.5 / 2)
    acaso = np.abs(np.sin(rq * 12.99 + rr * 78.23) * 43758.5) % 1
    return 0.5 * acaso + 0.22 * borda + 0.25 * x, 1 - 0.85 * degrau(borda, 0.74, 0.96)


def gotas(x, y):
    soma = sum(np.sin(8 * np.hypot(x - cx, y - cy)) for cx, cy in ((-1, -0.3), (0.35, 0.4), (1.2, -0.7)))
    return 0.36 * soma + 0.3 * y


def infinito(x, y):
    r, a = _polar(x, y)
    fundo = np.log2(r + 0.05)
    return 1.3 * fundo + 0.3 * np.sin(6 * a + 2.5 * fundo), 0.25 + 0.75 * degrau(r, 0, 0.6)


# ------------------------------------------------------------------ pintura

def _indices(fase):
    a, l = fase.shape
    dados = (np.floor(fase * 256).astype(np.int64) & 255).astype(np.uint8)
    return pygame.image.frombuffer(dados.tobytes(), (l, a), "P")


def _paleta(cores):
    """`cores` tem TONS linhas. Volta em dobro, para girar sem emendas."""
    tons = [tuple(int(c) for c in linha) for linha in np.clip(cores * 255 + 0.5, 0, 255)]
    return tons * 2


class Ceu:
    LUZ = -0.55, -0.6, 0.6

    def __init__(self, largura, altura, desenho, cores, velocidade):
        x, y = malha(largura, altura)
        escala = 2 / 360 * 400 / altura           # a tela visível vai de -1 a 1
        x, y = (x - largura / 2) * escala, (y - altura / 2) * escala
        fase = desenho(x, y)
        fase, self.sombra = fase if isinstance(fase, tuple) else (fase, None)
        self.velocidade = velocidade

        # Cada faixa de cor é tratada como um cordão redondo. A inclinação do
        # desenho diz para que lado o cordão desce e, com isso, onde a luz bate.
        gx = np.diff(fase, axis=1, append=fase[:, -1:])
        gy = np.diff(fase, axis=0, append=fase[-1:])
        gx, gy = (gx + 0.5) % 1 - 0.5, (gy + 0.5) % 1 - 0.5
        lx, ly, lz = self.LUZ
        rumo = (gx * lx + gy * ly) / (np.hypot(gx, gy) + 1e-6)
        desvio = np.arctan2(rumo, lz) / (0.9 * pi) / FAIXAS

        self.cores = _indices(fase)
        self.luzes = _indices(fase - desvio)
        self.folha = pygame.Surface((largura, altura))

        t = np.arange(TONS, dtype=np.float32) / TONS * FAIXAS
        i, meio = t.astype(int), t % 1
        suave = degrau(meio, 0.55, 1.45)          # passa de uma cor para a outra na divisa
        antes = 1 - degrau(meio, -0.45, 0.45)
        tons = np.stack(cores)
        base = tons[i] + (tons[(i + 1) % FAIXAS] - tons[i]) * suave[:, None] \
            + (tons[i - 1] - tons[i]) * antes[:, None]
        cordao = np.cos((meio - 0.5) * 0.9 * pi)
        self.paleta = _paleta(base)
        self.paleta_luz = _paleta(np.repeat((0.5 + 0.5 * cordao)[:, None], 3, 1))
        lampejo = 0.30 * cordao ** 26 + 0.10 * cordao ** 5
        self.paleta_lampejo = _paleta(lampejo[:, None] * misturar(np.stack(cores).mean(0), 1, 0.6))

    def pintar(self, destino, tempo):
        i = int(self.velocidade * tempo * TONS) % TONS
        giro = slice(i, i + TONS, TONS // 256)
        self.cores.set_palette(self.paleta[giro])
        destino.blit(self.cores, (0, 0))
        for paleta, conta in ((self.paleta_luz, pygame.BLEND_RGB_MULT),
                              (self.paleta_lampejo, pygame.BLEND_RGB_ADD)):
            self.luzes.set_palette(paleta[giro])
            self.folha.blit(self.luzes, (0, 0))
            destino.blit(self.folha, (0, 0), special_flags=conta)


def iluminacao(largura, altura, horizonte, sombra, sol, nevoa, estrelas=False):
    """Duas imagens fixas: uma escurece o céu (vinheta), a outra soma sol, névoa e estrelas."""
    x, y = malha(largura, altura)
    vinheta = 1 - 0.55 * degrau(np.hypot((x / largura - 0.5) * 1.5, y / altura - 0.42), 0.35, 1.05)
    vinheta *= 1 - 0.38 * degrau(y / horizonte, 0.55, 1)
    if sombra is not None:
        vinheta = vinheta * sombra
    tinta = np.repeat(vinheta[..., None], 3, 2)

    subida = degrau(y / horizonte, 0.35, 1.0) * (y < horizonte + 4) * 0.34
    soma = subida[..., None] * nevoa
    if sol is not None:
        sx, sy, raio, tom = sol
        dx, dy = x - sx * largura, y - sy * altura
        r, a = np.hypot(dx, dy), np.arctan2(dy, dx)
        disco = 1 - degrau(r, raio - 1.2, raio + 1.2)
        manchas = 0.86 + 0.42 * ruido(largura, altura, 22, 4, 3) - 0.34 * np.minimum(1, r / raio) ** 4
        feixes = 0.6 + 0.4 * np.sin(11 * a + 2 * np.sin(5 * a)) * np.sin(7 * a + 1)
        halo = 0.5 * np.exp(-np.maximum(r - raio, 0) / (0.4 * raio + 6)) \
            + 0.2 * feixes * np.exp(-r / (0.3 * largura))
        soma = soma * (1 - disco[..., None]) + (halo * (1 - disco) + manchas * disco)[..., None] * tom
        tinta = tinta * (1 - disco[..., None])
    if estrelas:
        sorteio = np.random.default_rng(5)
        pontos = np.zeros((altura, largura), np.float32)
        ys, xs = sorteio.integers(0, int(horizonte * 0.85), 220), sorteio.integers(0, largura, 220)
        pontos[ys, xs] = sorteio.random(220) ** 3
        soma = soma + pontos[..., None] * np.array((0.95, 0.97, 1), np.float32)
    return imagem(tinta), imagem(soma)
