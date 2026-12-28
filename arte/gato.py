"""O gato neon, esculpido em 3D.

As medidas usam uma caixa de 100 x 100, a mesma da física, com os pés em
y = 100. O gato fica de perfil, olhando para a direita, que é para onde corre.
"""

from functools import partial
from math import cos, pi, sin, tau

import numpy as np
import pygame

from .escultura import Escultura
from .textura import borrar, cor, imagem, malha, misturar

QUADROS = 10                           # quadros da animação de corrida
LADO = 260                             # tamanho do desenho; a sobra é para rabo e brilho
CANTO = 80                             # onde a caixa de 100 x 100 começa dentro dele

PELO = cor("#24163f")
NEON = cor("#28e1ff"), cor("#ff3cc8")  # luz do rabo e luz do focinho
OLHO = cor("#c8ff3c")
ROSA = cor("#ff78c8")
ECOS = [cor(c) for c in ("#28e1ff", "#4682ff", "#a05aff", "#ff3cc8")]    # do mais longe ao mais perto

QUADRIS = ((22, 68, -9), (30, 68, 9), (66, 68, -8), (72, 67, 8))         # de onde sai cada perna
CHAO = 95


def _poses():
    """Para cada (pose, quadro): posição dos pés, pontos do rabo e balanço do corpo."""
    poses = {}
    for q in range(QUADROS):
        f = tau * q / QUADROS
        rabo = [(12, 56), (0, 53 + 3 * sin(f)), (-13, 43 + 5 * sin(f - 0.8)),
                (-19 + 3 * cos(f), 27 + 4 * sin(f - 1.6)), (-12 + 6 * cos(f), 12 + 3 * sin(f - 2.2))]
        # o pé vai para trás apoiado no chão e volta para a frente no ar
        pes = [(x + 24 * sin(f + atraso), CHAO - 13 * max(0, cos(f + atraso)))
               for (x, _, _), atraso in zip(QUADRIS, (pi, pi + 0.7, 0, 0.7))]
        poses["corrida", q] = pes, rabo, 2 * sin(2 * f)
        if q % 2 == 0:
            poses["parado", q // 2] = [(x, CHAO) for x, _, _ in QUADRIS], rabo, 0
    poses["subindo", 0] = ([(-8, 88), (2, 94), (96, 78), (104, 70)],
                           [(12, 56), (-3, 61), (-18, 60), (-31, 53), (-40, 42)], 0)
    poses["descendo", 0] = ([(12, 88), (26, 92), (86, 95), (97, 88)],
                            [(12, 54), (0, 42), (-6, 28), (-6, 13), (-14, 0)], 0)
    return poses


def _listras(u, v, w):
    """Pelo escuro com três riscas de neon nas costas."""
    onda = np.cos(9 * u + 2.5 * v)
    risca = np.clip((onda - 0.88) * 14, 0, 1) * np.clip(-2.2 * v - 0.1, 0, 1)
    tom = misturar(NEON[0], NEON[1], np.clip(0.5 + 0.6 * u, 0, 1))
    return misturar(PELO, tom, risca), 0.7 * risca


def _iris(u, v, w):
    """Olho com a pupila puxada para a frente."""
    pupila = np.clip((1 - np.hypot((u - 0.34) / 0.34, v / 0.82)) * 5, 0, 1)
    borda = np.clip((u * u + v * v - 0.6) * 3, 0, 1)
    return misturar(misturar(OLHO, cor("#28b43c"), borda), np.zeros(3), pupila), 1.1 * (1 - pupila)


def _esculpir(pes, rabo, balanco, escala):
    e = Escultura(LADO, LADO, escala, margem=0)

    def bola(x, y, z, *raios, **material):
        e.bola(x + CANTO, y + CANTO - balanco, z, *raios, **{"cor": PELO, "lustro": 0.55, **material})

    def tubo(pontos, r0, r1, **material):
        e.tubo([(x + CANTO, y + CANTO, *z) for x, y, *z in pontos], r0, r1,
               **{"cor": PELO, "lustro": 0.55, **material})

    # rabo, com a ponta acesa
    tubo(rabo, 5.2, 3.6)
    tubo(rabo[-2:], 3.7, 4.2, cor=NEON[0], acesa=0.9)

    # pernas: as duas mais longe ficam atrás do corpo
    for (qx, qy, z), (px, py) in zip(QUADRIS, pes):
        traseira = qx < 50
        joelho = (qx + px) / 2 + (-6 if traseira else 5), (qy + py) / 2 - 1
        bola(qx, qy - 2, z * 0.8, *((12, 13, 8) if traseira else (9, 12, 7)))
        tubo([(qx, qy - balanco, z), (*joelho, z), (px, py, z)], 7, 4.3)
        bola(px + 2, py + 1.4 + balanco, z + 1, 6.2, 3.9, 5)

    # corpo
    bola(28, 60, 0, 19, 17, 15, pintura=_listras)
    bola(47, 61, 0, 25, 14.5, 14, pintura=_listras)
    bola(66, 59, 0, 16, 17.5, 15)
    bola(74, 50, 2, 12, 13, 11)
    tubo([(65, 48 - balanco, 13), (75, 58 - balanco, 15), (86, 60 - balanco, 13)], 2.1, 2.1,
         cor=NEON[1], acesa=1.0)                                            # coleira

    # orelhas: a de lá primeiro, mais escura
    for base, ponta, z, tom in (((90, 27), (92, 4), -7, PELO * 0.7), ((76, 28), (70, 3), 7, PELO)):
        meio = (base[0] + ponta[0]) / 2 + 1, (base[1] + ponta[1]) / 2
        tubo([(*base, z), (*meio, z), (*ponta, z)], 9.5, 1.3, achatar=0.5, cor=tom)
        if z > 0:
            tubo([(base[0] + 3, base[1] - 1, z + 4), (meio[0] + 1.5, meio[1], z + 3.5),
                  (ponta[0] + 1, ponta[1] + 7, z + 2)], 4.4, 0.8, achatar=0.4, cor=ROSA * 0.75, lustro=0.1, acesa=0.15)

    # cabeça de perfil, com o focinho curto apontado para a frente
    bola(81, 40, 2, 20, 18.5, 17)
    bola(91, 46.5, 2, 12, 9.5, 11)
    bola(93, 53, 2, 7.5, 4.6, 7, cor=PELO * 1.2)                            # queixo
    bola(96.5, 48, 5, 7, 5.6, 7, cor=PELO * 1.75)                           # focinho
    bola(102, 44.4, 5, 2.7, 2.1, 3.5, giro=0.5, cor=ROSA, lustro=1, acesa=0.25)      # nariz
    tubo([(102, 48.5 - balanco, 9), (98, 52.4 - balanco, 11), (91.5, 51.2 - balanco, 13)], 0.9, 0.6,
         cor=PELO * 0.25, lustro=0)                                         # boca
    bola(89.4, 37, 13.2, 6.9, 8.6, 5, cor=PELO * 0.35, lustro=0.2)
    bola(90, 37, 14.6, 5.7, 7.5, 5, pintura=_iris, lustro=1.6)
    for y, sobe in ((48, 0), (50, 6)):                                      # bigodes, para trás
        tubo([(95, y - balanco, 13), (87, y + 0.5 * sobe + 1 - balanco, 17), (75, y + 1.5 * sobe - balanco, 19)],
             0.6, 0.35, cor=(0.85, 0.85, 1), acesa=0.5)
    return e


class Gato:
    """Imagens prontas do gato e dos ecos coloridos que ficam para trás."""

    def __init__(self, bloco):
        self.escala = bloco / 100 * 1.12      # um pouco maior que a caixa da física
        self.desvio = (LADO / 2 - CANTO - 100) * self.escala + bloco / 2
        self.imagens, self.ecos = {}, {}
        self.aura = self._aura(3 * bloco)

    def tarefas(self):
        return [partial(self._preparar, pose, partes) for pose, partes in _poses().items()]

    def _preparar(self, pose, partes):
        rgb, alfa = _esculpir(*partes, self.escala).revelar(ambiente=(0.3, 0.26, 0.5), contraluz=NEON, beira=1.25)
        self.imagens[pose] = self._acender(rgb, alfa)
        fino = np.clip(borrar(alfa, 2) * 1.2, 0, 1) * (1 - 0.55 * borrar(alfa, 3))
        self.ecos[pose] = [imagem(np.broadcast_to(c, rgb.shape), fino) for c in ECOS]

    @staticmethod
    def _aura(lado):
        """Luz que o gato joga em volta, para se destacar em qualquer cenário."""
        x, y = malha(lado, lado)
        x, y = 2 * x / lado - 1, 2 * y / lado - 1
        forca = 0.28 * np.clip(1 - np.hypot(x, y), 0, 1) ** 1.5
        return imagem(forca[..., None] * misturar(*NEON, np.clip(0.5 + x, 0, 1)))

    @staticmethod
    def _acender(rgb, alfa):
        """Contorno de neon e halo de luz por trás do gato."""
        lado = np.linspace(-0.35, 1.25, alfa.shape[1], dtype=np.float32).clip(0, 1)
        tom = misturar(NEON[0], NEON[1], np.broadcast_to(lado, alfa.shape))
        linha = np.clip(borrar(alfa, 2) * 6 - 0.6, 0, 1)
        halo = np.clip(0.6 * borrar(alfa, 5) + 0.6 * borrar(alfa, 11), 0, 1) * 0.85
        fora = np.maximum(linha, halo)
        tom = misturar(tom, np.ones(3, np.float32), 0.3 * linha)
        total = alfa + fora * (1 - alfa)
        return imagem(misturar(tom, rgb, alfa / np.maximum(total, 1e-4)), total)

    def desenhar(self, tela, centro, pose, angulo):
        tela.blit(self.aura, self.aura.get_rect(center=centro), special_flags=pygame.BLEND_RGB_ADD)
        self._colar(tela, self.imagens[pose], centro, angulo, 255)

    def desenhar_eco(self, tela, n, centro, pose, angulo):
        self._colar(tela, self.ecos[pose][n], centro, angulo, 40 + 28 * n)

    def _colar(self, tela, figura, centro, angulo, forca):
        if abs(angulo) > 0.5:
            figura = pygame.transform.rotozoom(figura, angulo, 1)
        figura.set_alpha(forca)
        centro = centro[0] + self.desvio, centro[1] + self.desvio
        tela.blit(figura, figura.get_rect(center=centro))
