"""O gato neon. Cabe numa caixa de 100 x 100, com os pés em y = 100, olhando para a direita."""

from math import cos, pi, sin, tau

import pygame

from neon import area, circulo, figura, traco

QUADROS = 8                                    # quadros da animação de corrida
CONTORNO = ((40, 225, 255), (255, 60, 200))    # cor no rabo e no focinho
MIOLO = (38, 14, 78)
OLHO = (205, 255, 70)
ROSA = (255, 130, 215)
ECOS = ((40, 225, 255), (70, 130, 255), (160, 90, 255), (255, 60, 200))  # do mais longe ao mais perto

QUADRIS = ((24, 68), (33, 70), (62, 70), (71, 68))    # de onde sai cada perna
CHAO = 95.5                                           # altura do centro do pé apoiado


def _poses():
    """Para cada (pose, quadro): posição dos pés, pontos do rabo e balanço do corpo."""
    poses = {}
    for q in range(QUADROS):
        f = tau * q / QUADROS
        rabo = [(14, 56), (3, 51 + 3 * sin(f)), (-8, 40 + 5 * sin(f - 0.8)),
                (-14 + 3 * cos(f), 25 + 4 * sin(f - 1.6)), (-9 + 6 * cos(f), 11 + 3 * sin(f - 2.2))]
        # o pé vai para trás apoiado no chão e volta para a frente no ar
        pes = [(x + 22 * sin(f + atraso), CHAO - 11 * max(0, cos(f + atraso)))
               for (x, _), atraso in zip(QUADRIS, (pi, pi + 0.7, 0, 0.7))]
        poses["corrida", q] = pes, rabo, 2 * sin(2 * f)
        poses["parado", q] = [(x, CHAO) for x, _ in QUADRIS], rabo, 0
    poses["subindo", 0] = ([(-2, 90), (8, 95), (92, 82), (99, 74)],
                           [(14, 56), (0, 60), (-14, 59), (-26, 52), (-34, 42)], 0)
    poses["descendo", 0] = ([(14, 90), (28, 94), (82, 95), (93, 90)],
                            [(14, 54), (2, 42), (-4, 28), (-4, 14), (-12, 2)], 0)
    return poses


def _formas(pes, rabo, balanco):
    def p(x, y):
        return x, y - balanco

    formas = [
        traco([p(28, 62), p(66, 60)], 17, 16),          # corpo
        circulo(*p(84, 42), 21),                        # cabeça
        area([p(67, 32), p(69, 7), p(84, 22)], 2),      # orelhas
        area([p(86, 22), p(100, 6), p(102, 32)], 2),
        traco(rabo, 5, 3.5),
    ]
    for n, (quadril, pe) in enumerate(zip(QUADRIS, pes)):
        joelho = (quadril[0] + pe[0]) / 2 + (-4 if n < 2 else 4), (quadril[1] + pe[1]) / 2
        formas.append(traco([p(*quadril), joelho, pe], 6.5, 4.5))
    return formas


def _rosto(balanco):
    def p(x, y):
        return x, y - balanco

    bigode = (200, 190, 255)
    return [
        (traco([p(72, 20), p(74, 26)], 2.2), ROSA),
        (traco([p(97, 18), p(96, 25)], 2.2), ROSA),
        (traco([p(80, 39), p(80, 43)], 4.6), OLHO),
        (traco([p(95, 39), p(95, 43)], 4.6), OLHO),
        (traco([p(81, 38), p(81, 44)], 1.6), MIOLO),
        (traco([p(96, 38), p(96, 44)], 1.6), MIOLO),
        (circulo(*p(89, 51), 2.2), ROSA),
        (traco([p(99, 51), p(112, 48)], 0.8), bigode),
        (traco([p(99, 54), p(112, 56)], 0.8), bigode),
        (traco([p(77, 51), p(65, 49)], 0.8), bigode),
        (traco([p(77, 54), p(65, 57)], 0.8), bigode),
    ]


class Gato:
    """Imagens prontas do gato e dos ecos coloridos que ficam para trás."""

    def __init__(self, bloco):
        medidas = {"unidade": bloco / 100, "origem": (-75, -75)}
        tamanho = round(2.5 * bloco), round(2.5 * bloco)      # sobra espaço para o brilho
        self.imagens, self.ecos = {}, {}
        for pose, (pes, rabo, balanco) in _poses().items():
            formas = _formas(pes, rabo, balanco)
            self.imagens[pose] = figura(tamanho, formas, CONTORNO, MIOLO, _rosto(balanco),
                                        espessura=6, tubo=True, **medidas)
            self.ecos[pose] = [figura(tamanho, formas, (cor, cor), espessura=3, **medidas)
                               for cor in ECOS]

    def desenhar(self, tela, centro, pose, angulo):
        self._colar(tela, self.imagens[pose], centro, angulo, 255)

    def desenhar_eco(self, tela, n, centro, pose, angulo):
        self._colar(tela, self.ecos[pose][n], centro, angulo, 50 + 25 * n)

    @staticmethod
    def _colar(tela, imagem, centro, angulo, forca):
        girada = pygame.transform.rotozoom(imagem, angulo, 1)
        girada.set_alpha(forca)
        tela.blit(girada, girada.get_rect(center=centro))
