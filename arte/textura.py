"""Ferramentas para criar imagens com numpy: ruído, borrão e conversão para o Pygame.

As imagens são matrizes [linha, coluna], com valores entre 0 e 1.
"""

import numpy as np
import pygame


def cor(texto):
    """Converte "#ff8800" em três números de 0 a 1."""
    return np.array([int(texto[i:i + 2], 16) / 255 for i in (1, 3, 5)], np.float32)


def misturar(a, b, t):
    """Vai de `a` (t = 0) até `b` (t = 1). `t` pode ser um número ou uma imagem."""
    t = np.asarray(t, np.float32)
    return a + (b - a) * (t[..., None] if t.ndim else t)


def escurecer(tom, maximo):
    """Escurece a cor até ela emitir no máximo essa luz (0 é preto, 1 é branco)."""
    luz = float(np.dot(np.asarray(tom) ** 2.2, (0.2126, 0.7152, 0.0722)))
    return tom * min(1, (maximo / max(luz, 1e-6)) ** (1 / 2.2))


def degrau(v, inicio, fim):
    """Passagem suave de 0 a 1 enquanto `v` vai de `inicio` a `fim`."""
    t = np.clip((v - inicio) / (fim - inicio), 0, 1)
    return t * t * (3 - 2 * t)


def malha(largura, altura):
    """Posições x e y do centro de cada pixel."""
    y, x = np.mgrid[0:altura, 0:largura].astype(np.float32) + 0.5
    return x, y


def ruido(largura, altura, celula, oitavas=4, semente=0):
    """Manchas suaves entre 0 e 1, que se repetem na horizontal sem emenda."""
    sorteio = np.random.default_rng(semente)
    total, peso, soma = np.zeros((altura, largura), np.float32), 1.0, 0.0
    for _ in range(oitavas):
        nx, ny = max(1, round(largura / celula)), max(1, round(altura / celula))
        grade = sorteio.random((ny + 2, nx), dtype=np.float32)
        x = np.arange(largura, dtype=np.float32) * nx / largura
        y = np.arange(altura, dtype=np.float32) * ny / altura
        i, j = x.astype(int), y.astype(int)
        fx, fy = degrau(x - i, 0, 1), degrau(y - j, 0, 1)[:, None]
        linhas = grade[:, i] * (1 - fx) + grade[:, (i + 1) % nx] * fx
        total += peso * (linhas[j] * (1 - fy) + linhas[j + 1] * fy)
        soma, peso, celula = soma + peso, peso / 2, max(1, celula / 2)
    return total / soma


def borrar(m, raio, volta=False):
    """Desfoca a imagem. Com `volta`, o lado direito continua no esquerdo."""
    raio = int(raio)
    if raio < 1:
        return m
    n = 2 * raio + 1
    for _ in range(2):
        soma = np.cumsum(np.pad(m, ((raio + 1, raio), (0, 0)), mode="edge"), axis=0)
        m = (soma[n:] - soma[:-n]) / n
        soma = np.cumsum(np.pad(m, ((0, 0), (raio + 1, raio)), mode="wrap" if volta else "edge"), axis=1)
        m = (soma[:, n:] - soma[:, :-n]) / n
    return m.astype(np.float32)


def imagem(rgb, alfa=None):
    """Transforma a matriz em uma Surface do Pygame."""
    a, l = rgb.shape[:2]
    dados = np.empty((a, l, 3 if alfa is None else 4), np.uint8)
    dados[..., :3] = np.clip(rgb, 0, 1) * 255 + 0.5
    if alfa is None:
        return pygame.image.frombuffer(dados.tobytes(), (l, a), "RGB").convert()
    dados[..., 3] = np.clip(alfa, 0, 1) * 255 + 0.5
    return pygame.image.frombuffer(dados.tobytes(), (l, a), "RGBA").convert_alpha()


def ponto_de_luz(raio, tom, miolo=0.25):
    """Bolinha de luz para somar à tela (fundo preto)."""
    y, x = np.mgrid[-raio:raio, -raio:raio].astype(np.float32) + 0.5
    r = np.hypot(x, y) / raio
    forca = np.clip(1 - r, 0, 1) ** 2.2
    claro = degrau(-r, -miolo, -miolo * 0.4)
    return imagem(forca[..., None] * np.asarray(tom) + claro[..., None] * 0.7)
