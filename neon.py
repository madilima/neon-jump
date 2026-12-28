"""Figuras neon: miolo escuro, contorno colorido e brilho em volta.

Uma figura é uma lista de formas simples. Todas são pintadas primeiro um pouco
maiores, na cor do contorno, e depois no tamanho certo, com a cor do miolo.
Assim as partes se juntam e só a borda de fora aparece.
"""

from math import hypot

import pygame

AMPLIAR = 4      # desenha maior e depois reduz, para a borda ficar lisa


# Cada forma é um par (círculos, polígono).

def circulo(x, y, raio):
    return [(x, y, raio)], None


def traco(pontos, raio, raio_fim=None):
    """Linha grossa de pontas redondas, que pode afinar até o fim."""
    raio_fim = raio if raio_fim is None else raio_fim
    circulos = []
    trechos = len(pontos) - 1
    for i, ((x0, y0), (x1, y1)) in enumerate(zip(pontos, pontos[1:])):
        partes = max(1, round(hypot(x1 - x0, y1 - y0)))
        for j in range(partes + 1):
            t = j / partes
            circulos.append((x0 + (x1 - x0) * t, y0 + (y1 - y0) * t,
                             raio + (raio_fim - raio) * (i + t) / trechos))
    return circulos, None


def area(pontos, raio=1):
    """Polígono cheio, com os cantos arredondados."""
    return traco([*pontos, pontos[0]], raio)[0], pontos


def _pintar(tela, formas, cor, folga, origem, k):
    ox, oy = origem
    for circulos, poligono in formas:
        if poligono:
            pygame.draw.polygon(tela, cor, [((x - ox) * k, (y - oy) * k) for x, y in poligono])
        for x, y, raio in circulos:
            pygame.draw.circle(tela, cor, ((x - ox) * k, (y - oy) * k), (raio + folga) * k)


def degrade(imagem, esquerda, direita):
    """Colore uma imagem branca com um degradê horizontal, sem mexer na transparência."""
    faixa = pygame.Surface((2, 1))
    faixa.set_at((0, 0), esquerda)
    faixa.set_at((1, 0), direita)
    faixa = pygame.transform.smoothscale(faixa.convert_alpha(), imagem.get_size())
    imagem.blit(faixa, (0, 0), special_flags=pygame.BLEND_RGB_MULT)


def halo(imagem):
    """Luz em volta, forte perto do traço e fraca longe.

    Encolher e esticar a imagem deixa ela borrada. A luz é a soma de três
    borrões, do mais largo ao mais estreito.
    """
    l, a = imagem.get_size()
    luz = pygame.Surface((l, a), pygame.SRCALPHA)
    for largura in (8, 4, 2):
        borrado = imagem
        for divisor in (largura, 2 * largura, largura, largura // 2, 1):
            borrado = pygame.transform.smoothscale(
                borrado, (max(1, l // divisor), max(1, a // divisor)))
        luz.blit(borrado, (0, 0))
    return luz


def figura(tamanho, formas, contorno, miolo=None, detalhes=(), unidade=1.0, origem=(0, 0),
           espessura=3, tubo=False):
    """Desenha a figura e devolve uma imagem de `tamanho` pixels.

    contorno: cor da borda na esquerda e na direita
    miolo:    cor de dentro, ou None para deixar vazado
    detalhes: pares (forma, cor) pintados por cima
    unidade:  pixels por unidade do desenho
    origem:   ponto do desenho que fica no canto superior esquerdo
    tubo:     clareia a parte de dentro do contorno, como um tubo de neon aceso
    """
    k = unidade * AMPLIAR
    grande = pygame.Surface([n * AMPLIAR for n in tamanho], pygame.SRCALPHA)
    grande.fill((255, 255, 255, 0))
    _pintar(grande, formas, (255, 255, 255, 255), espessura, origem, k)
    degrade(grande, *contorno)
    imagem = halo(pygame.transform.smoothscale(grande, tamanho))
    if tubo:
        _pintar(grande, formas, (255, 250, 255), espessura * 0.55, origem, k)
    _pintar(grande, formas, miolo or (0, 0, 0, 0), 0, origem, k)
    for forma, cor in detalhes:
        _pintar(grande, [forma], cor, 0, origem, k)
    imagem.blit(pygame.transform.smoothscale(grande, tamanho), (0, 0))
    return imagem
