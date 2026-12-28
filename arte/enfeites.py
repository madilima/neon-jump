"""As vinte figuras esculpidas que flutuam pelos cenários, uma para cada.

Todas recebem `luzes`, com as cores da luz do cenário, e devolvem a imagem.
"""

import random
from math import cos, pi, sin, sqrt, tau

import numpy as np

from .escultura import Escultura
from .textura import cor, degrau, misturar

BRANCO, PRETO = cor("#ffffff"), cor("#0a0814")


def _pintas(base, tom, centros, acesa=0.0, anel=False):
    """Pintas redondas na superfície. Cada centro é (u, v, raio), com u e v de -1 a 1."""
    def pintar(u, v, w):
        soma = np.zeros(np.broadcast(u, v, w).shape, np.float32)
        for cu, cv, r in centros:
            perto = u * cu + v * cv + w * sqrt(max(0, 1 - cu * cu - cv * cv))
            pinta = degrau(perto, cos(r) - 0.012, cos(r) + 0.012)
            if anel:
                pinta = pinta - degrau(perto, cos(r * 0.62) - 0.008, cos(r * 0.62) + 0.008)
            soma = np.maximum(soma, pinta)
        return misturar(base, tom, soma), acesa * soma
    return pintar


def _degrade(alto, baixo, acesa=0.0):
    return lambda u, v, w: (misturar(alto, baixo, degrau(v + 0 * u, -0.9, 0.9)), acesa)


def cogumelo(luzes):
    e = Escultura(280, 330)
    creme, chapeu = cor("#cdb8e6"), cor("#d42a78")
    e.tubo([(136, 350), (147, 240), (140, 140)], 34, 22, cor=creme, lustro=0.2)
    e.bola(141, 172, 6, 38, 9, 38, cor=creme * 0.95, lustro=0.2)                      # anel do pé
    e.bola(140, 137, 0, 103, 24, 66, lustro=0.0, pintura=lambda u, v, w: (
        misturar(cor("#5a2468"), cor("#ffd0f0"), 0.5 + 0.5 * np.cos(60 * np.arctan2(u, w + 0.3))), 0.25))
    centros = [(-0.55, -0.45, 0.2), (0.05, -0.72, 0.24), (0.55, -0.35, 0.17), (-0.05, -0.2, 0.14),
               (-0.82, -0.08, 0.13), (0.86, -0.02, 0.12), (0.3, -0.05, 0.09), (-0.35, -0.02, 0.1)]
    e.bola(140, 128, 0, 116, 98, 92, lustro=0.9, corte=lambda u, v, w: v < 0.1,
           pintura=_pintas(chapeu, cor("#fff0c8"), centros, 0.35))
    return e.foto(**luzes)


def agua_viva(luzes):
    e = Escultura(230, 300)
    rosa, lilas = cor("#ff78d2"), cor("#8c50ff")
    for n in range(7):
        x = 58 + 19 * n
        pontos = [(x + 12 * sin(j * 0.8 + n * 1.3), 110 + 22 * j) for j in range(8)]
        e.tubo(pontos, 3.6, 1.0, cor=misturar(rosa, lilas, n / 6), lustro=0.4, acesa=0.35, alfa=0.8)
    for n in range(3):                                                               # babados
        pontos = [(90 + 25 * n + 9 * sin(j * 1.5 + n), 112 + 17 * j) for j in range(8)]
        e.tubo(pontos, 11, 3, cor=cor("#ffc8f0"), lustro=0.3, acesa=0.25, alfa=0.72)

    def sino(u, v, w):
        risco = 0.5 + 0.5 * np.cos(14 * np.arctan2(u, w + 0.15))
        miolo = degrau(w, 0.35, 1) * 0.8
        return misturar(misturar(lilas, rosa, 0.6 * risco + 0.3), BRANCO, 0.2 * miolo), 0.08 + 0.3 * miolo

    e.bola(115, 104, 0, 84, 80, 70, lustro=1.3, pintura=sino, corte=lambda u, v, w: v < 0.14 + 0.05 * np.cos(
        22 * np.arctan2(u, w + 0.15)), alfa=lambda u, v, w: 0.68 + 0.32 * (1 - w) ** 1.5)
    return e.foto(**luzes)


def cristal(luzes):
    e = Escultura(230, 280)
    claro, fundo = cor("#5ad2ff"), cor("#6a28e6")
    for x, giro, alto, largo, z in ((62, -0.42, 128, 20, 0), (172, 0.4, 140, 21, 1), (92, -0.18, 190, 26, 10),
                                    (146, 0.16, 172, 24, 11), (118, 0.0, 232, 32, 20)):
        def p(lado, sobe):
            return (x + lado * largo * cos(giro) + sobe * alto * sin(giro),
                    262 + lado * largo * sin(giro) - sobe * alto * cos(giro))

        for a, b, luz in ((-1, -0.42, 0.95), (-0.42, 0.45, 0.62), (0.45, 1, 0.3)):
            tom, meio = misturar(fundo, claro, luz), (a + b) / 2
            normal = meio * cos(giro), meio * sin(giro), 0.75
            for baixo, cima in ((0, 0.28), (0.28, 0.54), (0.54, 0.8)):
                e.placa([p(a, baixo), p(b, baixo), p(b, cima), p(a, cima)], z, normal,
                        cor=tom * (0.6 + 0.6 * cima), lustro=0.8, acesa=0.05 + 0.2 * cima, alfa=0.94)
            e.placa([p(a, 0.8), p(b, 0.8), p(0.08, 1)], z, (meio, -0.8, 0.6), cor=misturar(tom, BRANCO, 0.2),
                    lustro=1.0, acesa=0.15)
        for a in (-0.42, 0.45):
            e.tubo([p(a, 0), p(a, 0.8), p(0.08, 1)], 0.9, 0.7, cor=BRANCO, acesa=0.7)
    return e.foto(**luzes)


def olho(luzes):
    e = Escultura(260, 220)
    pele = cor("#8a2f8e")

    def globo(u, v, w):
        a, r = np.arctan2(v, u), np.hypot(u, v)
        veia = np.abs(np.sin(7 * a + 3 * np.sin(5 * r + 2 * a))) < 0.07 * degrau(r, 0.35, 1)
        return misturar(cor("#f6eef8"), cor("#e6557a"), 0.7 * veia), 0.12

    e.bola(130, 115, 0, 93, 81, 77, pintura=globo, lustro=1.4)
    e.bola(130, 115, 0, 97, 86, 84, lustro=0.6,
           corte=lambda u, v, w: np.abs(v + 0.04) > 0.62 * np.maximum(1 - u * u, 0) ** 0.8,
           pintura=lambda u, v, w: (misturar(pele, cor("#ff9ae0"), degrau(-np.abs(v), -0.75, -0.4) * 0.5), 0.0))
    for n in range(7):
        a = pi * (1.18 + 0.107 * n)
        e.tubo([(130 + 90 * cos(a), 115 + 66 * sin(a), 40), (130 + 106 * cos(a), 112 + 88 * sin(a), 50),
                (130 + 124 * cos(a), 116 + 104 * sin(a), 48)], 4, 1, cor=PRETO, lustro=1)
    return e.foto(**luzes)


def iris(luzes):
    """A parte que se mexe do olho, para ele acompanhar o gato."""
    e = Escultura(80, 80)

    def fibras(u, v, w):
        a, r = np.arctan2(v, u), np.hypot(u, v)
        raio = 0.5 + 0.5 * np.sin(26 * a + 4 * np.sin(6 * a))
        tom = misturar(cor("#12c8a0"), cor("#ffe65a"), degrau(-r, -0.75, -0.4) * (0.5 + 0.5 * raio))
        tom = misturar(tom * (0.7 + 0.4 * raio)[..., None], PRETO, degrau(r, 0.84, 1))
        pupila = 1 - degrau(r, 0.42, 0.48)
        return misturar(tom, PRETO, pupila), 0.55 * (1 - pupila)

    e.bola(40, 40, 0, 32, 32, 12, pintura=fibras, lustro=2.6)
    return e.foto(**{**luzes, "forca": 0.0, "beira": 0.0})


def lotus(luzes):
    e = Escultura(290, 230)
    ponta, base = cor("#ff4fa8"), cor("#fff0dc")
    e.bola(145, 188, -40, 128, 22, 90, cor=cor("#1f9a5a"), lustro=0.8)
    petala = _degrade(ponta, base, 0.12)
    for quantas, abre, tamanho, z in ((7, 1.32, 118, -30), (6, 1.05, 104, -5), (5, 0.8, 84, 22), (4, 0.42, 62, 40)):
        for n in range(quantas):
            a = abre * (2 * n / (quantas - 1) - 1)
            e.bola(145 + 0.5 * tamanho * sin(a), 186 - 0.5 * tamanho * cos(a), z + 6 * cos(a), 21, tamanho * 0.53,
                   13, giro=a, pintura=petala, lustro=0.7)
    return e.foto(**luzes)


def rocha(luzes):
    """Pedra flutuante rachada, com lava por dentro."""
    e = Escultura(280, 240)
    s = random.Random(4)

    def pedra(u, v, w):
        racha = np.abs(np.sin(4.2 * u + 2.6 * np.sin(3.4 * v + 1)) + 0.8 * np.sin(4.8 * v + 2 * np.sin(4 * u)))
        lava = 1 - degrau(racha, 0.05, 0.26)
        grao = 0.75 + 0.25 * np.sin(31 * u + 9 * np.sin(23 * v))
        return misturar(cor("#4a3440") * grao[..., None], cor("#ff7a1e"), lava), 1.5 * lava

    e.bola(140, 92, 0, 112, 38, 62, pintura=pedra, lustro=0.3)
    for _ in range(13):
        r, t = s.uniform(24, 40), s.random()
        e.bola(140 + s.uniform(-78, 78) * (1 - 0.8 * t), 96 + 84 * t, s.uniform(-10, 26), r * (1 - 0.35 * t), r,
               pintura=pedra, lustro=0.3)
    for x, h in ((92, 34), (150, 48), (188, 26)):
        e.torno(x, [(76 - h, 7), (80, 0.72 * h)], 18, cor=cor("#3a2630"), lustro=0.2)
        e.bola(x, 77 - h, 18, 8, 3, 8, cor=cor("#ff8c28"), acesa=1.0)
    return e.foto(**luzes)


def carro(luzes):
    """Carro voador da cidade neon."""
    e = Escultura(300, 160)
    lata, neon = cor("#e63c8c"), cor("#3cf0ff")
    e.bola(150, 92, 0, 122, 27, 48, lustro=1.8, pintura=lambda u, v, w: (
        misturar(lata, cor("#2a1a4a"), degrau(v, 0.05, 0.2)), 1.5 * (np.abs(v - 0.12) < 0.05)))
    e.bola(142, 72, 4, 62, 31, 36, lustro=2.4, pintura=lambda u, v, w: (
        misturar(cor("#123a5a"), cor("#a0f0ff"), degrau(-v, 0.2, 0.9)), 0.15))
    e.bola(262, 90, 24, 9, 6, 6, cor=cor("#fff6d2"), acesa=1.8)
    e.bola(38, 88, 20, 8, 7, 8, cor=cor("#ff3c50"), acesa=1.6)
    e.tubo([(52, 74, 0), (34, 52, 0), (22, 48, 0)], 7, 4, achatar=0.4, cor=lata, lustro=1.5)
    for x in (82, 214):
        e.bola(x, 113, 16, 31, 10, 24, cor=cor("#30304a"), lustro=1.2)
        e.bola(x, 121, 16, 26, 6, 20, cor=neon, acesa=1.7)
    return e.foto(**luzes)


def peao(luzes):
    e = Escultura(200, 310)

    def marfim(u, v, w):
        veio = degrau(np.abs(np.sin(3 * u + 5 * v + 2 * np.sin(4 * u))), 0, 0.25)
        return misturar(cor("#c89a6a"), cor("#fff2dc"), veio), 0.0

    e.torno(100, [(278, 82), (292, 84), (298, 78)], cor=cor("#fff2dc"), lustro=1.4)
    e.torno(100, [(118, 30), (128, 44), (136, 44), (144, 26), (190, 31), (236, 50), (256, 66), (264, 74),
                  (278, 74)], cor=cor("#fff2dc"), lustro=1.4)
    e.bola(100, 82, 0, 46, 45, 46, pintura=marfim, lustro=1.6)
    for y, r in ((131, 46), (262, 76)):
        e.torno(100, [(y, r), (y + 5, r)], 1, cor=cor("#ffc83c"), lustro=1.8, acesa=0.25)
    return e.foto(**luzes)


def planeta(luzes):
    e = Escultura(320, 230)

    def faixas(u, v, w):
        lat = v + 0.22 * u + 0.03 * np.sin(9 * u + 14 * v)
        onda = 0.5 + 0.5 * np.sin(15 * lat + 1.6 * np.sin(5 * lat))
        mancha = np.exp(-((u - 0.35) / 0.2) ** 2 - ((v - 0.28) / 0.1) ** 2)
        tom = misturar(cor("#c86a3c"), cor("#ffe0a8"), onda)
        return misturar(tom, cor("#b4283c"), mancha), 0.0

    e.bola(160, 115, 0, 80, 80, 80, pintura=faixas, lustro=0.35)
    for raio, tom, r in ((112, "#b4a0ff", 4.5), (123, "#8cdcff", 5.5), (136, "#ffe6c8", 4)):
        volta = [(160 + raio * cos(t), 115 + 0.24 * raio * sin(t) - 0.26 * raio * cos(t), raio * sin(t))
                 for t in np.linspace(0, tau, 33)]
        e.tubo(volta, r, r, achatar=0.4, cor=cor(tom), lustro=0.8, acesa=0.12)
    return e.foto(**luzes)


def balao(luzes):
    e = Escultura(230, 330)
    tons = [cor(c) for c in ("#ff5a5a", "#ffd23c", "#3cc8b4", "#7a5aff")]

    def gomos(u, v, w):
        g = np.arctan2(u, w + 1e-3) / pi * 8 + 0.5
        i = np.floor(g).astype(int) % 4
        costura = degrau(np.abs(g % 1 - 0.5), 0.42, 0.5)
        zigue = np.abs(v + 0.05) < 0.1 + 0.05 * np.cos(tau * g)
        tom = np.where(zigue[..., None], BRANCO, np.stack(tons)[i])
        return tom * (1 - 0.35 * costura)[..., None], 0.1

    e.bola(115, 112, 0, 92, 96, 92, pintura=gomos, lustro=0.8, corte=lambda u, v, w: v < 0.62)
    e.torno(115, [(170, 73.5), (182, 66), (204, 45), (226, 26)], lustro=0.8,
            pintura=lambda u, v, w: gomos(u, 0 * u + 0.7, w))
    for x, z in ((-19, 8), (19, 8), (-9, 16), (9, 16)):
        e.tubo([(115 + x * 1.25, 224, z), (115 + x, 268, z)], 1.1, 1.1, cor=cor("#7a4a28"))
    e.bola(115, 233, 4, 7, 11, 7, cor=cor("#ffdc78"), acesa=1.8)
    e.torno(115, [(266, 25), (270, 25), (300, 20)], pintura=lambda u, v, w: (
        misturar(cor("#8a5428"), cor("#d29a5a"), 0.5 + 0.5 * np.sin(16 * u)), 0.0), lustro=0.2)
    e.torno(115, [(264, 27), (269, 27)], cor=cor("#5a3218"), lustro=0.4)
    return e.foto(**luzes)


def baleia(luzes):
    """Baleia-cósmica, com estrelas nas costas."""
    e = Escultura(340, 220)
    dorso, barriga = cor("#1e4a9a"), cor("#d2ecff")

    def pele(u, v, w):
        lado = degrau(v + 0.12 * u, 0.12, 0.3)
        prega = 0.85 + 0.15 * np.cos(46 * v)
        estrela = (np.abs(np.sin(17 * u + 5 * np.sin(11 * v)) * np.sin(23 * v + 7 * u)) > 0.985) * (1 - lado)
        tom = misturar(dorso, barriga * np.where(lado > 0.5, prega, 1)[..., None], lado)
        return misturar(tom, cor("#a0ffff"), estrela), 1.5 * estrela

    e.tubo([(118, 108, 0), (72, 102, 0), (40, 80, 0), (24, 56, 0)], 34, 6, cor=dorso, lustro=0.9)
    e.bola(188, 112, 0, 112, 54, 52, pintura=pele, lustro=1.0)
    e.bola(10, 50, 6, 24, 9, 5, giro=0.5, cor=dorso, lustro=0.9)
    e.bola(36, 42, 4, 24, 9, 5, giro=-0.6, cor=dorso, lustro=0.9)
    e.bola(178, 160, 40, 42, 13, 7, giro=1.0, cor=dorso * 1.25, lustro=0.9)
    e.bola(252, 116, 40, 5.5, 6, 5, cor=PRETO, lustro=2.5)
    e.tubo([(296, 122, 22), (272, 130, 38), (246, 132, 46)], 1.6, 0.8, cor=dorso * 0.4)
    for n in range(5):
        a = -pi / 2 + 0.28 * (n - 2)
        e.tubo([(214, 58, 0), (214 + 20 * cos(a), 58 + 34 * sin(a), 0), (214 + 46 * cos(a), 58 + 46 * sin(a), 0)],
               3, 1.2, cor=cor("#b4f0ff"), acesa=0.6, alfa=0.85)
    return e.foto(**luzes)


def pirulito(luzes):
    e = Escultura(230, 340)
    tons = np.stack([cor(c) for c in ("#ff3c78", "#fff0f5", "#ffc83c", "#fff0f5", "#3cc8dc", "#fff0f5")])

    def espiral(u, v, w):
        g = (np.arctan2(v, u) / tau * 6 + 2.6 * np.hypot(u, v)) % 6
        i = g.astype(int)
        return misturar(tons[i], tons[(i + 1) % 6], degrau(g - i, 0.8, 1)), 0.08

    e.tubo([(115, 180, -4), (115, 335, -4)], 7, 7, cor=cor("#fff5f0"), lustro=1)
    e.bola(115, 110, 0, 95, 95, 30, pintura=espiral, lustro=1.7)
    e.bola(93, 214, 12, 24, 13, 8, giro=0.35, cor=cor("#ff5aa0"), lustro=1.1)
    e.bola(137, 214, 12, 24, 13, 8, giro=-0.35, cor=cor("#ff5aa0"), lustro=1.1)
    e.bola(115, 214, 18, 9, 9, 7, cor=cor("#d2286e"), lustro=1.1)
    return e.foto(**luzes)


def cacto(luzes):
    e = Escultura(240, 330)

    def gomos(u, v, w):
        g = np.cos(11 * np.arctan2(u, w + 0.05))
        return misturar(cor("#0f6e4a"), cor("#5ad28c"), degrau(g, -0.8, 0.8)), 0.0

    e.tubo([(120, 350, 0), (122, 200, 0), (118, 62, 0)], 36, 30, pintura=gomos, lustro=0.4)
    e.tubo([(122, 240, 0), (62, 232, 6), (44, 190, 10), (46, 132, 10)], 18, 17, pintura=gomos, lustro=0.4)
    e.tubo([(122, 206, 0), (182, 200, 4), (200, 160, 8), (196, 104, 8)], 17, 16, pintura=gomos, lustro=0.4)
    for x, y, z in ((118, 30, 10), (46, 112, 16), (196, 86, 14)):
        for n in range(6):
            a = tau * n / 6
            e.bola(x + 9 * cos(a), y + 7 * sin(a), z, 7, 6, 4, cor=cor("#ff5aa8"), acesa=0.25, lustro=0.6)
        e.bola(x, y, z + 4, 4.5, cor=cor("#ffe65a"), acesa=0.8)
    return e.foto(**luzes)


def borboleta(luzes):
    e = Escultura(300, 250)

    def asa(claro, escuro):
        def pintar(u, v, w):
            r, a = np.hypot(u, v), np.arctan2(v, u)
            nervura = degrau(np.abs(np.sin(4.5 * a)), 0.0, 0.14)
            tom = misturar(claro, escuro, degrau(r, 0.15, 0.8)) * (0.35 + 0.65 * nervura)[..., None]
            ponto = degrau(np.cos(18 * a), 0.45, 0.7) * degrau(r, 0.8, 0.83) * (1 - degrau(r, 0.9, 0.93))
            tom = misturar(tom, PRETO, degrau(r, 0.72, 0.8) * (1 - ponto))
            return misturar(tom, cor("#e6ffff"), ponto), 0.45 * (1 - degrau(r, 0.7, 0.8)) + 1.2 * ponto
        return pintar

    for lado in (-1, 1):
        e.bola(150 + 70 * lado, 92, 0, 76, 52, 14, giro=-0.55 * lado, pintura=asa(cor("#5affff"), cor("#1e50ff")),
               lustro=0.8)
        e.bola(150 + 52 * lado, 172, -4, 52, 40, 11, giro=0.7 * lado, pintura=asa(cor("#ff96f0"), cor("#8c28ff")),
               lustro=0.8)
        e.tubo([(150 + 4 * lado, 74, 18), (150 + 14 * lado, 46, 20), (150 + 34 * lado, 28, 20)], 1.5, 1.2,
               cor=PRETO, lustro=1)
        e.bola(150 + 35 * lado, 27, 20, 3.4, cor=cor("#ffe65a"), acesa=1)
    e.tubo([(150, 84, 14), (150, 130, 16), (150, 196, 10)], 9.5, 4, cor=cor("#2a1a3c"), lustro=1.1)
    e.bola(150, 78, 16, 10.5, cor=cor("#2a1a3c"), lustro=1.1)
    return e.foto(**luzes)


def engrenagem(luzes):
    e = Escultura(270, 270)
    latao, cobre = cor("#d29a3c"), cor("#a0522a")
    roda = [(135 + 98 * cos(t), 135 + 98 * sin(t)) for t in np.linspace(0, tau, 60, endpoint=False)]
    for n in range(14):
        a = tau * n / 14
        cantos = [(92, -0.115), (124, -0.075), (124, 0.075), (92, 0.115)]
        e.placa([(135 + r * cos(a + b), 135 + r * sin(a + b)) for r, b in cantos], 0, (0, 0, 1), cor=latao * 0.85)
        e.tubo([(135 + r * cos(a + b), 135 + r * sin(a + b), 0) for r, b in cantos], 3, 3, cor=latao, lustro=1.7)
    e.placa(roda, 1, (0.05, -0.1, 1), cor=latao * 0.75, lustro=1)
    for r, grosso in ((97, 6), (66, 5), (30, 7)):
        e.tubo([(135 + r * cos(t), 135 + r * sin(t), 3) for t in np.linspace(0, tau, 41)], grosso, grosso, cor=latao,
               lustro=1.8)
    for n in range(6):
        a = tau * n / 6
        e.placa([(135 + (47 + 14 * cos(t)) * cos(a) - 13 * sin(t) * sin(a),
                  135 + (47 + 14 * cos(t)) * sin(a) + 13 * sin(t) * cos(a))
                 for t in np.linspace(0, tau, 20, endpoint=False)], 3, (0, 0, 1), cor=PRETO, lustro=0.1)
        e.bola(135 + 82 * cos(a + 0.5), 135 + 82 * sin(a + 0.5), 4, 6, 6, 5, cor=cobre, lustro=1.8)
    e.bola(135, 135, 4, 23, 23, 15, cor=cobre, lustro=1.8)
    e.bola(135, 135, 14, 10, 10, 10, cor=cor("#ffb43c"), lustro=1, acesa=0.9)
    return e.foto(**luzes)


def lanterna(luzes):
    e = Escultura(200, 310)

    def papel(u, v, w):
        aro = 0.5 + 0.5 * np.cos(30 * v)
        flor = np.zeros(np.broadcast(u, v).shape, np.float32)
        for n in range(5):
            a = tau * n / 5 - pi / 2
            flor = np.maximum(flor, 1 - degrau(np.hypot(u - 0.2 * cos(a), v - 0.2 * sin(a)), 0.14, 0.17))
        tom = misturar(cor("#e6283c"), cor("#ff8c50"), degrau(w, 0.2, 1))
        return misturar(tom * (0.72 + 0.28 * aro)[..., None], cor("#fff0d2"), flor), 0.75 * w + 0.15

    e.tubo([(100, 0, 0), (100, 46, 0)], 1.4, 1.4, cor=PRETO)
    e.bola(100, 128, 0, 82, 74, 80, pintura=papel, lustro=0.5)
    for alto, baixo in ((46, 62), (194, 210)):
        e.torno(100, [(alto, 34), (baixo, 34)], 2, cor=cor("#3a1a14"), lustro=1.2)
        e.torno(100, [(alto + 6, 35.5), (alto + 10, 35.5)], 2, cor=cor("#ffc83c"), lustro=1.8, acesa=0.3)
    e.bola(100, 222, 4, 8, cor=cor("#ffc83c"), lustro=1.8)
    for n in range(7):
        e.tubo([(88 + 4 * n, 228, 4), (85 + 5 * n, 262, 4), (86 + 4.7 * n, 296, 4)], 2, 1.4, cor=cor("#e6283c"))
    return e.foto(**luzes)


def polvo(luzes):
    e = Escultura(300, 310)
    pele, ventosa = cor("#e65a28"), cor("#ffc8a0")
    s = random.Random(8)
    for n in range(8):
        lado, abre = (-1 if n < 4 else 1), 20 + 32 * (n % 4)
        fase = s.uniform(0, tau)
        pontos = [(150 + lado * (18 + abre * t ** 0.7 + 16 * t * sin(fase + 6 * t)), 150 + (150 - 18 * (n % 4)) * t,
                   30 - 12 * (n % 4)) for t in np.linspace(0, 1, 9)]
        e.tubo(pontos, 17, 3.2, cor=pele * (1 - 0.08 * (n % 4)), lustro=1.0)
        for j in range(1, 7):
            x, y, z = pontos[j]
            e.bola(x - 5 * lado, y + 2, z + 14 - 1.6 * j, 4.6 - 0.45 * j, cor=ventosa, lustro=0.9)
    aneis = [(-0.5, -0.5, 0.26), (0.1, -0.75, 0.24), (0.55, -0.42, 0.25), (-0.05, -0.32, 0.2), (-0.8, -0.05, 0.2),
             (0.85, 0.0, 0.18)]
    e.bola(150, 92, 20, 74, 82, 64, lustro=1.2, pintura=_pintas(pele, cor("#50ffff"), aneis, 1.4, anel=True))
    for lado in (-1, 1):
        x = 150 + 31 * lado
        e.bola(x, 128, 70, 17, 18, 13, cor=cor("#fff5e6"), lustro=1.6)
        e.bola(x + 3, 130, 79, 9.5, 6.5, 6, cor=PRETO, lustro=2.8)
    return e.foto(**luzes)


def abelha(luzes):
    e = Escultura(270, 220)
    asa = {"cor": cor("#d2f0ff"), "lustro": 1.8, "acesa": 0.12, "alfa": 0.62}
    e.bola(98, 58, -20, 25, 50, 5, giro=-0.55, **asa)
    e.bola(140, 52, -14, 24, 50, 5, giro=0.15, **asa)
    e.tubo([(56, 134, 0), (36, 138, 0)], 7, 1, cor=PRETO, lustro=1)
    e.bola(114, 128, 0, 68, 47, 47, lustro=0.8, pintura=lambda u, v, w: (
        misturar(cor("#ffbe14"), cor("#241408"), degrau(np.sin(9.5 * u + 0.6), 0.0, 0.25)), 0.0))
    e.bola(186, 118, 6, 32, 31, 30, cor=cor("#ffbe14"), lustro=0.8)
    for x, z in ((178, 30), (203, 26)):
        e.bola(x, 112, z, 10, 12.5, 9, cor=PRETO, lustro=2.8)
    e.tubo([(181, 131, 33), (190, 136, 35), (199, 130, 32)], 1.5, 1.5, cor=cor("#5a2814"))
    for x in (178, 198):
        e.tubo([(x, 91, 10), (x + 6, 70, 12), (x + 20, 60, 14)], 2, 1.6, cor=PRETO, lustro=1)
        e.bola(x + 21, 59, 14, 4.6, cor=cor("#ffd23c"), acesa=0.8)
    for x in (92, 116, 140):
        e.tubo([(x, 168, 22), (x + 5, 186, 24), (x - 2, 197, 24)], 3.2, 2, cor=PRETO, lustro=1)
    return e.foto(**luzes)


def disco(luzes):
    e = Escultura(320, 190)
    e.bola(160, 74, 0, 58, 52, 52, lustro=2.6, corte=lambda u, v, w: v < 0.35, pintura=lambda u, v, w: (
        misturar(cor("#0f5a50"), cor("#8cffd2"), degrau(-v, -0.1, 0.9)), 0.25))
    e.bola(160, 104, 0, 142, 30, 120, lustro=1.8, pintura=lambda u, v, w: (
        misturar(cor("#8c96b4"), cor("#dce6ff"), 0.5 + 0.5 * np.cos(36 * np.arctan2(u, w + 1e-3))), 0.0))
    e.bola(160, 126, 0, 74, 19, 62, cor=cor("#505a78"), lustro=1.8)
    e.bola(160, 138, 0, 40, 12, 36, cor=cor("#b4ff78"), acesa=1.5)
    for n, t in enumerate(np.linspace(0.12, pi - 0.12, 11)):
        tom = cor(("#ff5a78", "#ffe65a", "#5affc8")[n % 3])
        e.bola(160 + 126 * cos(t), 107 + 11 * sin(t), 112 * sin(t) + 6, 7, 6, 6, cor=tom, acesa=1.7)
    e.tubo([(160, 28, 0), (160, 10, 0)], 2, 1.4, cor=cor("#dce6ff"), lustro=2)
    e.bola(160, 9, 0, 5, cor=cor("#ff5a78"), acesa=1.7)
    return e.foto(**luzes)


def lua_gato(luzes):
    """Lua cheia com cara de gato dormindo."""
    e = Escultura(280, 280)
    lua = cor("#f0c878")
    for lado in (-1, 1):
        base, ponta = (140 + 62 * lado, 84, 0), (140 + 86 * lado, 16, 0)
        meio = tuple((a + b) / 2 for a, b in zip(base, ponta))
        e.tubo([base, meio, ponta], 36, 5, achatar=0.5, cor=lua, lustro=0.3, acesa=0.08)
        e.tubo([(base[0], base[1], 18), (meio[0], meio[1] + 4, 14), (ponta[0], ponta[1] + 22, 8)], 20, 3, achatar=0.4,
               cor=cor("#f07896"), lustro=0.2, acesa=0.1)
    crateras = [(-0.6, -0.45, 0.2), (0.62, 0.42, 0.24), (0.1, -0.72, 0.14), (-0.72, 0.3, 0.13), (0.72, -0.28, 0.12),
                (-0.25, 0.78, 0.17), (0.3, 0.72, 0.1)]
    e.bola(140, 158, 0, 106, 102, 90, lustro=0.35, pintura=_pintas(lua, cor("#b4824a"), crateras))
    for lado in (-1, 1):
        x = 140 + 40 * lado
        e.tubo([(x - 19, 146, 82), (x, 158, 88), (x + 19, 146, 82)], 3.4, 3.4, cor=cor("#5a2850"))
        e.bola(x + 14 * lado, 178, 78, 12, 7, 4, cor=cor("#ff8ca0"), acesa=0.3, lustro=0.1)
        for dy in (0, 13):
            e.tubo([(140 + 52 * lado, 172 + dy, 80), (140 + 118 * lado, 164 + 1.6 * dy, 60)], 1.6, 0.9,
                   cor=cor("#fffaf0"), acesa=0.7)
        e.tubo([(140, 180, 92), (140 + 10 * lado, 189, 91), (140 + 21 * lado, 183, 88)], 2.4, 1.8, cor=cor("#5a2850"))
    e.bola(140, 172, 92, 8, 5.5, 5, cor=cor("#ff6e96"), acesa=0.3, lustro=1)
    return e.foto(**luzes)
