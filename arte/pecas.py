"""O que fica na frente do cenário: blocos, espinhos, sombras, chão, portal e letreiro.

Regra do jogo: escuro com borda branca acesa é sempre obstáculo. Os enfeites do
cenário são coloridos e nunca têm essa borda.
"""

from functools import lru_cache
from math import cos, hypot, pi, sin, tau

import numpy as np
import pygame

from .escultura import Escultura
from .textura import borrar, cor, degrau, escurecer, imagem, malha, misturar, ruido

LUZ = np.array((-0.5, -0.7, 0.55), np.float32) / hypot(0.5, 0.7, 0.55)
MEIO = (LUZ + (0, 0, 1)) / np.linalg.norm(LUZ + (0, 0, 1))      # direção em que o reflexo é mais forte
ESCURO = cor("#0a081a")
VIZINHOS = ((0, 1), (0, -1), (-1, 0), (1, 0), (-1, 1), (1, 1), (-1, -1), (1, -1))   # (coluna, linha)


# ------------------------------------------------------------------ blocos

def _facetas(x, y, l, a):
    """Vidro lapidado: cada pedaço fica com a face virada para um lado."""
    sorteio = np.random.default_rng(7)
    perto, segundo = np.full((2, a, l), 1e6, np.float32)
    dono = np.zeros((a, l), int)
    for n in range(110):
        px, py = sorteio.random(2) * (l, a)
        dx = np.abs(x - px)
        d = np.hypot(np.minimum(dx, l - dx), y - py)              # as pontas da folha se encontram
        segundo = np.minimum(segundo, np.maximum(d, perto))
        dono[d < perto] = n
        perto = np.minimum(perto, d)
    lado = sorteio.uniform(-0.55, 0.55, (2, 110)).astype(np.float32)
    aresta = 1 - degrau(segundo - perto, 0.6, 2.6)
    tom = sorteio.uniform(0.5, 0.85, 110).astype(np.float32)[dono] + 0.45 * aresta
    return lado[0][dono], lado[1][dono], tom, 0.35


@lru_cache(maxsize=None)
def _textura(material, b):
    """Folha de 4 x 8 blocos, contínua: inclinação da superfície em x e y, tom e lustro."""
    l, a = 4 * b, 8 * b
    x, y = malha(l, a)
    if material == "tijolo":
        largo, alto = b / 2, b / 4
        fila = np.floor(y / alto)
        x = x + (fila % 2) * largo / 2
        px, py = x % largo, y % alto
        d = np.minimum(np.minimum(px, largo - px), np.minimum(py, alto - py))
        acaso = np.abs(np.sin(12.9 * fila + 78.2 * (np.floor(x / largo) % 8)) * 43758.5) % 1
        altura = 6 * degrau(d, 0, 4) + 7 * ruido(l, a, 16, 4, 5)
        tom, lustro = (0.7 + 0.6 * acaso) * (0.4 + 0.6 * degrau(d, 0.4, 2.4)), 0.35
    elif material == "metal":
        px, py = x % b, y % b
        px, py = np.minimum(px, b - px), np.minimum(py, b - py)
        canto = np.hypot(px - 15, py - 15)                       # um rebite em cada canto
        altura = 5 * (1 - degrau(canto, 1.5, 5.5)) + 4 * degrau(np.minimum(px, py), 0, 2.2)
        fios = np.random.default_rng(3).random((a, 1), np.float32) + 0.6 * ruido(l, a, 40, 2, 6)
        tom, lustro = 0.75 + 0.35 * np.broadcast_to(fios, (a, l)), 0.9
    elif material == "vidro":
        return _facetas(x, y, l, a)
    else:
        altura = 34 * ruido(l, a, 44, 6, 7)
        racha = np.abs(ruido(l, a, 76, 4, 8) - 0.5)
        altura = altura - 5 * (1 - degrau(racha, 0, 0.018))
        tom, lustro = 0.55 + 0.9 * ruido(l, a, 30, 4, 9), 0.3
    return (np.roll(altura, -1, 1) - np.roll(altura, 1, 1)) / 2, np.gradient(altura, axis=0), tom, lustro


def _bordas(vizinhos, b, curva=7):
    """Distância de cada pixel até a borda livre mais próxima, e para que lado ela fica."""
    x, y = malha(b, b)
    cima, baixo, esq, dir_, *cantos = vizinhos.T
    zero, longe = np.zeros_like(x), np.full_like(x, 1e3)
    opcoes = [(~cima, y, zero, zero - 1), (~baixo, b - y, zero, zero + 1),
              (~esq, x, zero - 1, zero), (~dir_, b - x, zero + 1, zero)]
    for canto, (v, h, ex, ey) in zip(cantos, ((cima, esq, 0, 0), (cima, dir_, b, 0),
                                              (baixo, esq, 0, b), (baixo, dir_, b, b))):
        # quina para dentro: os dois lados têm vizinho, mas a diagonal não
        r = np.hypot(x - ex, y - ey)
        opcoes.append((v & h & ~canto, r, (ex - x) / r, (ey - y) / r))
        # quina para fora, arredondada
        dx, dy = x - abs(ex - curva), y - abs(ey - curva)
        r = np.hypot(dx, dy)
        perto = (np.abs(x - ex) < curva) & (np.abs(y - ey) < curva)
        opcoes.append((~v & ~h, np.where(perto, curva - r, longe), dx / r, dy / r))
    vale, d, ox, oy = (np.stack(lista) for lista in zip(*opcoes))
    d = np.where(vale.T[:, :, None, None], d[None], 1e3)
    qual = d.argmin(1)
    i, j = np.ogrid[:b, :b]
    return d.min(1), ox[qual, i, j], oy[qual, i, j]


def blocos(celulas, ocupadas, material, tom, destaque, b):
    """Desenha todos os blocos de uma seção. Devolve {(coluna, linha): imagem}."""
    if not celulas:
        return {}
    vizinhos = np.array([[l + dl < 0 or (c + dc, l + dl) in ocupadas for dc, dl in VIZINHOS]
                         for c, l in celulas])
    d, ox, oy = _bordas(vizinhos, b)
    gx, gy, manchas, lustro = _textura(material, b)
    recortes = [(slice((7 - l % 8) * b, (8 - l % 8) * b), slice(c % 4 * b, (c % 4 + 1) * b)) for c, l in celulas]
    gx, gy, manchas = (np.stack([folha[r] for r in recortes]) for folha in (gx, gy, manchas))

    quina = 1.25 * (1 - degrau(d, 8, 15))                        # borda chanfrada
    nx, ny = ox * quina - gx, oy * quina - gy
    tamanho = np.sqrt(nx * nx + ny * ny + 1)
    difusa = np.clip((nx * LUZ[0] + ny * LUZ[1] + LUZ[2]) / tamanho, 0, 1)
    reflexo = np.clip((nx * MEIO[0] + ny * MEIO[1] + MEIO[2]) / tamanho, 0, 1) ** 34 * lustro

    rgb = tom * (manchas * (0.3 + 1.5 * difusa))[..., None]
    rgb = rgb + (0.32 * reflexo)[..., None] * misturar(destaque, 1, 0.6)
    rgb = rgb + (0.5 * np.exp(-d / 8))[..., None] * destaque * 0.8
    rgb = misturar(rgb, misturar(destaque, 1, 0.88), 1 - degrau(d, 2.4, 4.4))
    alfa = np.clip(d + 0.5, 0, 1)
    return {celula: imagem(rgb[i], alfa[i]) for i, celula in enumerate(celulas)}


def sombra(vizinhos, b):
    """Sombra que os blocos vizinhos fazem em um espaço vazio."""
    mapa = np.zeros((3 * b, 3 * b), np.float32)
    for (dc, dl), tem in zip(VIZINHOS, vizinhos):
        if tem:
            mapa[(1 - dl) * b:(2 - dl) * b, (1 + dc) * b:(2 + dc) * b] = 1
    longe = borrar(np.roll(mapa, (16, 12), (0, 1)), 9)
    contorno = np.clip(2.2 * borrar(mapa, 3), 0, 1)
    alfa = np.maximum(0.62 * longe, 0.8 * contorno)[b:2 * b, b:2 * b]
    return imagem(np.broadcast_to(ESCURO * 0.4, (b, b, 3)), alfa)


def espinho(tom, destaque, b, margem=24):
    """Cone de metal com borda acesa, já com a própria sombra.

    O miolo é escuro em todos os cenários: uma fileira de espinhos passa rápido
    e, se fosse clara por inteiro, piscaria.
    """
    tom, luz = escurecer(tom, 0.05), escurecer(destaque, 0.3)
    k, lado = 2, (b + 2 * margem) * 2
    x, y = malha(lado, lado)
    x, y = x / k - margem - b / 2, y / k - margem
    largo = np.maximum((b / 2 - 1) * (y - 1) / (b - 1), 1e-3)
    u = np.clip(x / largo, -1, 1)
    dentro = (np.abs(x) < largo) & (y > 1) & (y < b)
    d = np.minimum((largo - np.abs(x)) * 0.9, b - y)

    claro = 0.35 + 1.0 * np.exp(-((u + 0.38) / 0.17) ** 2) + 0.4 * np.exp(-((u - 0.62) / 0.13) ** 2)
    fios = 0.88 + 0.24 * ruido(lado, lado, 5, 2, 4)
    rgb = tom * (1.5 * claro * fios * (1.1 - 0.55 * y / b))[..., None]
    rgb = rgb + (0.2 * np.clip(claro - 0.8, 0, 1))[..., None]
    rgb = rgb + (0.45 * np.exp(-np.maximum(d, 0) / 5))[..., None] * luz
    rgb = misturar(rgb, misturar(destaque, 1, 0.9), 1 - degrau(d, 2.0, 3.6))

    massa = dentro.astype(np.float32)
    escura = 0.6 * np.roll(borrar(massa, 7 * k), (6 * k, 10 * k), (0, 1)) * (y < b)
    escura = np.maximum(escura, 0.8 * np.clip(2.2 * borrar(massa, 3 * k), 0, 1) * (y < b))
    alfa = massa + escura * (1 - massa)
    rgb = misturar(np.broadcast_to(ESCURO * 0.4, rgb.shape), rgb, massa / np.maximum(alfa, 1e-4))
    soma = (np.clip(rgb, 0, 1) * alfa[..., None]).reshape(lado // k, k, lado // k, k, 3).mean((1, 3))
    alfa = alfa.reshape(lado // k, k, lado // k, k).mean((1, 3))
    return imagem(soma / np.maximum(alfa, 1e-4)[..., None], alfa)


class Pecas:
    """Todas as peças do nível, prontas e separadas por coluna."""

    MARGEM = 24

    def __init__(self, nivel, b):
        self.nivel, self.b = nivel, b
        self.sombras, self.corpos = {}, {}
        prontas = {}
        em_volta = {(c + dc, l + dl) for c, l in nivel.blocos for dc, dl in VIZINHOS if l + dl >= 0}
        for c, l in em_volta - nivel.blocos:
            vizinhos = tuple((c + dc, l + dl) in nivel.blocos for dc, dl in VIZINHOS)
            if vizinhos not in prontas:
                prontas[vizinhos] = sombra(vizinhos, b)
            self._guardar(self.sombras, c, l, prontas[vizinhos])

    def _guardar(self, onde, c, l, figura, margem=0):
        onde.setdefault(c, []).append((figura, c * self.b - margem, -(l + 1) * self.b - margem))

    def preparar(self, secao, material, tom, destaque):
        """Cria os blocos e espinhos de uma seção com o material do cenário dela."""
        inicios = [*self.nivel.inicios, self.nivel.fim]
        colunas = range(inicios[secao], inicios[secao + 1])
        daqui = sorted(p for p in self.nivel.blocos if p[0] in colunas)
        for (c, l), figura in blocos(daqui, self.nivel.blocos, material, tom, destaque, self.b).items():
            self._guardar(self.corpos, c, l, figura)
        cone = espinho(tom * 1.3, destaque, self.b, self.MARGEM)
        for c, l in self.nivel.espinhos:
            if c in colunas:
                self._guardar(self.corpos, c, l, cone, self.MARGEM)

    def desenhar(self, tela, dx, topo):
        primeira = -dx // self.b - 1
        colunas = range(primeira, primeira + tela.get_width() // self.b + 4)
        for camada in (self.sombras, self.corpos):
            for c in colunas:
                for figura, x, y in camada.get(c, ()):
                    tela.blit(figura, (x + dx, y + topo))


# -------------------------------------------------------------------- chão

class Chao:
    """Piso polido, que reflete o que está acima dele."""

    ALTURA = 180
    BORRAO = 8, 4              # em x e em y; o chão passa rápido, e um reflexo nítido piscaria

    def __init__(self, largura, b):
        self.b = b
        x, y = malha(largura, self.ALTURA)
        t = y / self.ALTURA
        self.sumir = imagem((0.4 * (1 - t) ** 1.4 + 0.05)[..., None] * np.ones(3))
        meio = np.sin(pi * x / largura) ** 0.5
        self.beira = imagem((np.exp(-y / 7) * 0.5 * meio)[..., None] * np.ones(3))
        self.linha = imagem(np.ones((3, largura, 3)), meio[:3])

    def desenhar(self, tela, topo, camera, tom):
        largura, altura = tela.get_size()
        a = min(altura - topo, self.ALTURA)
        kx, ky = self.BORRAO
        if a < ky:
            return
        menor = pygame.transform.smoothscale(tela.subsurface((0, topo - a, largura, a)), (largura // kx, a // ky))
        espelho = pygame.transform.flip(menor, False, True)
        for parte in (4, 2, 1):                                   # ampliar aos poucos deixa o borrão liso
            espelho = pygame.transform.smoothscale(espelho, (largura // parte, max(1, a // parte)))
        # juntas do piso, em perspectiva
        passo, abre = 2 * self.b, 1 + 1.5 * a / self.ALTURA
        meio = largura / 2
        x = -(camera % passo) - 4 * passo
        while x < largura + 4 * passo:
            pygame.draw.aaline(espelho, (120, 120, 140), (x, 0), (meio + (x - meio) * abre, a))
            x += passo
        espelho.blit(self.sumir, (0, 0), special_flags=pygame.BLEND_RGB_MULT)
        espelho.fill(tom, special_flags=pygame.BLEND_RGB_ADD)
        tela.blit(espelho, (0, topo))
        tela.blit(self.beira, (0, topo), special_flags=pygame.BLEND_RGB_ADD)
        tela.blit(self.linha, (0, topo - 1))


class Contato:
    """A sombra do gato e a luz de neon que ele joga na superfície embaixo dele."""

    PASSOS = 12

    def __init__(self, b, luzes):
        self.b = b
        self.sombras, self.luzes = [], []
        x, y = malha(3 * b, b // 2)
        x, y = x / b - 1.5, (y / b - 0.25) * 4.4
        for n in range(self.PASSOS):
            h = n / 4                                            # altura do gato, em blocos
            r = np.hypot(x / (0.72 - 0.09 * h), y)
            escura = np.clip(1 - r, 0, 1) ** 0.8 * 0.75 / (1 + 0.9 * h)
            self.sombras.append(imagem(np.zeros((*r.shape, 3)), escura))
            r = np.hypot(x / 1.4, y / 1.1)
            forca = np.clip(1 - r, 0, 1) ** 1.6 * 0.26 / (1 + 1.2 * h)
            self.luzes.append(imagem(forca[..., None] * misturar(*luzes, np.clip(x + 0.5, 0, 1))))

    def desenhar(self, tela, x, y, altura):
        n = min(self.PASSOS - 1, int(4 * altura))
        lugar = x - 1.5 * self.b, y - self.b // 4
        tela.blit(self.luzes[n], lugar, special_flags=pygame.BLEND_RGB_ADD)
        tela.blit(self.sombras[n], lugar)


# --------------------------------------------------------- luz, portal e texto

class Brilho:
    """Faz as partes mais claras da tela espalharem luz em volta."""

    LIMITE = 185

    def __init__(self, largura, altura):
        self.tela = largura, altura
        self.folhas = [pygame.Surface((largura // k, altura // k)) for k in (4, 8, 16)]
        self.inteira = pygame.Surface(self.tela)

    def aplicar(self, tela):
        grande, media, pequena = self.folhas
        pygame.transform.smoothscale(tela, grande.get_size(), grande)
        grande.fill((self.LIMITE,) * 3, special_flags=pygame.BLEND_RGB_SUB)
        pygame.transform.smoothscale(grande, media.get_size(), media)
        pygame.transform.smoothscale(media, pequena.get_size(), pequena)
        soma = pygame.transform.smoothscale(pequena, media.get_size())
        media.blit(soma, (0, 0), special_flags=pygame.BLEND_RGB_ADD)
        soma = pygame.transform.smoothscale(media, grande.get_size())
        grande.blit(soma, (0, 0), special_flags=pygame.BLEND_RGB_ADD)
        grande.fill((125,) * 3, special_flags=pygame.BLEND_RGB_MULT)
        pygame.transform.smoothscale(grande, self.tela, self.inteira)
        tela.blit(self.inteira, (0, 0), special_flags=pygame.BLEND_RGB_ADD)


def portal(luzes):
    """Aro dourado com um redemoinho de luz dentro."""
    e = Escultura(230, 330)

    def redemoinho(u, v, w):
        r, a = np.hypot(u, v), np.arctan2(v, u)
        onda = 0.5 + 0.5 * np.sin(3 * a + 9 * r)
        tom = misturar(misturar(cor("#2a14a0"), cor("#28e1ff"), onda), 1, degrau(-r, -0.55, 0) * 0.9)
        return tom, 0.7 + 0.9 * degrau(-r, -0.8, 0)

    e.bola(115, 165, -30, 84, 134, 6, pintura=redemoinho, lustro=0)
    volta = [(115 + 88 * cos(t), 165 + 140 * sin(t), 0) for t in np.linspace(0, tau, 29)]
    e.tubo(volta, 13, 13, cor=cor("#ffb43c"), lustro=1.9, acesa=0.12)
    for t in np.linspace(0, tau, 12, endpoint=False):
        e.bola(115 + 88 * cos(t), 165 + 140 * sin(t), 13, 7, cor=cor("#3cf0ff"), acesa=0.9, lustro=1.5)
    return e.foto(brilho=cor("#3cf0ff"), forca=0.9, contraluz=luzes)


def letreiro(texto, tamanho, luzes):
    """Letras de vidro em relevo, com degradê, contorno e halo."""
    fonte, borda = pygame.font.Font(None, tamanho), 60
    l, a = fonte.size(texto)
    l, a = l + 2 * borda, a + 2 * borda
    papel = pygame.Surface((l, a), 0, 24)
    papel.blit(fonte.render(texto, True, (255, 255, 255)), (borda, borda))
    dados = np.frombuffer(pygame.image.tostring(papel, "RGB"), np.uint8).reshape(a, l, 3)
    massa = dados[..., 0].astype(np.float32) / 255

    altura = 46 * borrar(massa, 5) + 26 * borrar(massa, 2)
    gy, gx = np.gradient(altura)
    n = np.sqrt(gx * gx + gy * gy + 1)
    difusa = np.clip((-gx * LUZ[0] - gy * LUZ[1] + LUZ[2]) / n, 0, 1)
    reflexo = np.clip((-gx * MEIO[0] - gy * MEIO[1] + MEIO[2]) / n, 0, 1) ** 26
    x, y = malha(l, a)
    tom = misturar(*luzes, degrau(x / l, 0.1, 0.9))
    faixa = degrau(y / a, 0.50, 0.52)                             # reflexo do horizonte no vidro
    rgb = tom * (0.62 + 0.75 * difusa - 0.2 * faixa)[..., None] + (0.8 * reflexo + 0.22 * (1 - faixa))[..., None]

    linha = np.clip(7 * borrar(massa, 2) - 0.5, 0, 1)
    escuro = np.clip(7 * borrar(massa, 6) - 0.5, 0, 1)
    halo = 0.9 * np.clip(borrar(massa, 12) + 0.7 * borrar(massa, 26), 0, 1)
    rgb = misturar(misturar(misturar(tom, ESCURO, escuro), 1, linha), rgb, massa)
    return imagem(rgb, np.maximum(np.maximum(linha, escuro), halo))
