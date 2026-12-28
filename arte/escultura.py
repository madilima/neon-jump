"""Escultor: monta figuras 3D com formas redondas e tira uma "foto" iluminada delas.

Para cada pixel fica guardada a superfície mais perto de quem olha: a
profundidade, para onde ela aponta e o material. Com isso dá para calcular luz,
sombra, brilho e contraluz, uma vez só, ao abrir o jogo.

x cresce para a direita, y para baixo e z na direção de quem olha.

Material de cada forma:
    cor      três números de 0 a 1
    lustro   quanto a superfície brilha
    acesa    quanto ela emite luz própria
    alfa     1 é sólido; pode ser uma função de (u, v, w), para partes transparentes
    pintura  função de (u, v, w), com valores de -1 a 1, que devolve (cor, acesa)
"""

from math import cos, hypot, sin

import numpy as np

from .textura import borrar, imagem, misturar

VAZIO = -1e6


def _curva(pontos, partes=6):
    """Passa uma curva suave pelos pontos (Catmull-Rom)."""
    p = np.array([(*q, 0)[:3] for q in pontos], np.float32)
    p = np.concatenate([[2 * p[0] - p[1]], p, [2 * p[-1] - p[-2]]])
    t = np.linspace(0, 1, partes, endpoint=False)[:, None]
    trechos = [0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2
                      + (3 * b - a - 3 * c + d) * t ** 3)
               for a, b, c, d in zip(p, p[1:], p[2:], p[3:])]
    return np.concatenate([*trechos, [p[-2]]])


class Escultura:
    def __init__(self, largura, altura, escala=1.0, detalhe=2, margem=26):
        self.margem = margem                  # sobra em volta, para o brilho não ser cortado
        self.tamanho = round((largura + 2 * margem) * escala), round((altura + 2 * margem) * escala)
        self.detalhe = detalhe                # cada pixel final é a média de detalhe²
        self.k = escala * detalhe             # pixels por unidade
        forma = self.tamanho[1] * detalhe, self.tamanho[0] * detalhe
        self.z = np.full(forma, VAZIO, np.float32)
        self.normal = np.zeros((*forma, 3), np.float32)
        self.cor = np.zeros((*forma, 3), np.float32)
        self.lustro = np.zeros(forma, np.float32)
        self.acesa = np.zeros(forma, np.float32)
        self.alfa = np.zeros(forma, np.float32)

    # ---- formas

    def _recorte(self, x0, y0, x1, y1):
        """Parte da imagem coberta pelo retângulo: (área, x, y), ou None se ficar de fora."""
        (a, l), m, k = self.z.shape, self.margem, self.k
        i0, i1 = max(0, int((x0 + m) * k)), min(l, int((x1 + m) * k) + 2)
        j0, j1 = max(0, int((y0 + m) * k)), min(a, int((y1 + m) * k) + 2)
        if i0 >= i1 or j0 >= j1:
            return None
        x = (np.arange(i0, i1, dtype=np.float32) + 0.5) / k - m
        y = (np.arange(j0, j1, dtype=np.float32) + 0.5) / k - m
        return (slice(j0, j1), slice(i0, i1)), x, y[:, None]

    def _gravar(self, area, dentro, prof, normal, uvw, cor=(1, 1, 1), lustro=0.5, acesa=0.0, alfa=1.0,
                pintura=None):
        dentro = dentro & (prof > self.z[area])
        if pintura is not None:
            cor, acesa = pintura(*uvw)
        if callable(alfa):
            alfa = alfa(*uvw)
        tamanho = np.sqrt(sum(n * n for n in normal)) + 1e-9
        normal = np.stack([np.broadcast_to(n / tamanho, dentro.shape) for n in normal], -1)
        self.z[area][dentro] = np.broadcast_to(prof, dentro.shape)[dentro]
        for destino, valor in ((self.normal, normal), (self.cor, cor)):
            destino[area][dentro] = np.broadcast_to(valor, (*dentro.shape, 3))[dentro]
        for destino, valor in ((self.lustro, lustro), (self.acesa, acesa), (self.alfa, alfa)):
            destino[area][dentro] = np.broadcast_to(valor, dentro.shape)[dentro]

    def bola(self, x, y, z, rx, ry=None, rz=None, giro=0.0, corte=None, **material):
        """Elipsoide. `corte(u, v, w)` diz quais pontos existem."""
        ry = rx if ry is None else ry
        rz = min(rx, ry) if rz is None else rz
        c, s = cos(giro), sin(giro)
        ax, ay = hypot(rx * c, ry * s), hypot(rx * s, ry * c)
        recorte = self._recorte(x - ax, y - ay, x + ax, y + ay)
        if recorte is None:
            return
        area, dx, dy = recorte[0], recorte[1] - x, recorte[2] - y
        u, v = (dx * c + dy * s) / rx, (dy * c - dx * s) / ry
        resto = 1 - u * u - v * v
        w = np.sqrt(np.maximum(resto, 0))
        dentro = resto > 0
        if corte is not None:
            dentro &= corte(u, v, w)
        nu, nv, nw = u / rx, v / ry, w / rz
        self._gravar(area, dentro, z + rz * w, (nu * c - nv * s, nu * s + nv * c, nw), (u, v, w), **material)

    def tubo(self, pontos, r0, r1=None, achatar=1.0, **material):
        """Tubo que segue uma curva suave. Cada ponto é (x, y) ou (x, y, z)."""
        r1 = r0 if r1 is None else r1
        curva = _curva(pontos)
        andado = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(curva[:, :2], axis=0).T))])
        raios = r0 + (r1 - r0) * andado / max(andado[-1], 1e-6)
        for p, q, ra, rb in zip(curva, curva[1:], raios, raios[1:]):
            r = max(ra, rb)
            recorte = self._recorte(min(p[0], q[0]) - r, min(p[1], q[1]) - r,
                                    max(p[0], q[0]) + r, max(p[1], q[1]) + r)
            if recorte is None:
                continue
            area, dx, dy = recorte[0], recorte[1] - p[0], recorte[2] - p[1]
            ex, ey, ez = q - p
            comprimento = hypot(ex, ey) + 1e-6
            t = np.clip((dx * ex + dy * ey) / comprimento ** 2, 0, 1)
            raio = ra + (rb - ra) * t
            ox, oy = (dx - t * ex) / raio, (dy - t * ey) / raio
            resto = 1 - ox * ox - oy * oy
            w = np.sqrt(np.maximum(resto, 0))
            u = (ox * ey - oy * ex) / comprimento
            self._gravar(area, resto > 0, p[2] + ez * t + raio * w * achatar, (ox, oy, w / achatar),
                         (u, np.zeros_like(u), w), **material)

    def torno(self, x, perfil, z=0, **material):
        """Peça redonda feita no torno. `perfil` é uma lista de (y, raio)."""
        ys, raios = zip(*perfil)
        area, dx, y = self._recorte(x - max(raios), ys[0], x + max(raios), ys[-1])
        dx = dx - x
        r = np.interp(y, ys, raios).astype(np.float32)
        queda = (np.interp(y + 1, ys, raios) - np.interp(y - 1, ys, raios)).astype(np.float32) / 2
        u = dx / r
        w = np.sqrt(np.maximum(1 - u * u, 0))
        dentro = (np.abs(u) < 1) & (y >= ys[0]) & (y <= ys[-1])
        v = np.broadcast_to(2 * (y - ys[0]) / (ys[-1] - ys[0]) - 1, dentro.shape)
        self._gravar(area, dentro, z + r * w, (u, -queda, w), (u, v, w), **material)

    def placa(self, pontos, z, normal, **material):
        """Face plana e convexa, com uma direção só. Serve para cristais."""
        p = np.array(pontos, np.float32)
        area, x, y = self._recorte(*p.min(0), *p.max(0))
        lados = [(bx - ax) * (y - ay) - (by - ay) * (x - ax)
                 for (ax, ay), (bx, by) in zip(p, np.roll(p, -1, 0))]
        dentro = np.all([d >= 0 for d in lados], 0) | np.all([d <= 0 for d in lados], 0)
        zero = np.zeros(dentro.shape, np.float32)
        self._gravar(area, dentro, zero + z, [zero + n for n in normal], (zero, zero, zero), **material)

    # ---- fotografia

    def _sombra_propria(self, luz):
        """Um ponto está na sombra se houver outra parte da figura entre ele e a luz."""
        a, l = self.z.shape
        sombra = np.zeros((a, l), np.float32)
        alcance = 0.3 * max(a, l) / self.k
        for t in np.linspace(alcance / 12, alcance, 12):
            dx, dy = round(t * luz[0] * self.k), round(t * luz[1] * self.k)
            de = slice(max(0, dy), min(a, a + dy)), slice(max(0, dx), min(l, l + dx))
            para = slice(max(0, -dy), min(a, a - dy)), slice(max(0, -dx), min(l, l - dx))
            falta = self.z[de] - self.z[para] - t * luz[2]
            sombra[para] = np.maximum(sombra[para], np.clip(falta / (0.35 * t + 1), 0, 1))
        return borrar(sombra, self.detalhe)

    def revelar(self, luz=(-0.5, -0.7, 0.55), tom_luz=(1.0, 0.95, 0.88), ambiente=(0.27, 0.25, 0.38),
                contraluz=((0.3, 0.9, 1.0), (1.0, 0.35, 0.8)), beira=0.8):
        """Ilumina a figura e devolve (rgb, alfa) no tamanho final."""
        luz = np.array(luz, np.float32) / np.linalg.norm(luz)
        cheio = self.z > VAZIO / 2
        peso = borrar(cheio.astype(np.float32), 1) + 1e-6
        nx, ny, nz = (borrar(self.normal[..., i], 1) / peso for i in range(3))
        tamanho = np.sqrt(nx * nx + ny * ny + nz * nz) + 1e-6
        nx, ny, nz = nx / tamanho, ny / tamanho, nz / tamanho

        sombra = self._sombra_propria(luz)
        fundo = np.where(cheio, self.z, self.z[cheio].min() if cheio.any() else 0)
        canto = borrar(fundo, 0.035 * max(self.z.shape)) - fundo      # partes escondidas
        canto = np.clip(canto * self.k / (0.09 * max(self.z.shape)), 0, 0.6)

        difusa = np.clip((nx * luz[0] + ny * luz[1] + nz * luz[2] + 0.2) / 1.2, 0, 1) * (1 - 0.8 * sombra)
        meio = luz + np.array((0, 0, 1), np.float32)
        meio /= np.linalg.norm(meio)
        reflexo = np.clip(nx * meio[0] + ny * meio[1] + nz * meio[2], 0, 1)
        reflexo = self.lustro * (1 - sombra) * (reflexo ** 48 + 0.14 * reflexo ** 9)
        ceu = (0.75 - 0.45 * ny) * (1 - canto)
        contra = (1 - np.clip(nz, 0, 1)) ** 2.6 * beira
        lado = np.clip(0.5 + 0.8 * nx, 0, 1)

        canais = []
        for i in range(3):
            claro = ceu * ambiente[i] + difusa * (tom_luz[i] * 1.15) + 1.5 * self.acesa
            tom = contraluz[0][i] + (contraluz[1][i] - contraluz[0][i]) * lado
            canais.append(1 - np.exp(-1.9 * (self.cor[..., i] * claro + reflexo + tom * contra)))
        rgb = np.stack(canais, -1)
        cinza = rgb.mean(-1, keepdims=True)
        rgb = np.clip(cinza + (rgb - cinza) * 1.3, 0, 1)

        d, (l, a) = self.detalhe, self.tamanho
        alfa = self.alfa * cheio
        soma = (rgb * alfa[..., None]).reshape(a, d, l, d, 3).mean((1, 3))
        alfa = alfa.reshape(a, d, l, d).mean((1, 3))
        return soma / np.maximum(alfa, 1e-4)[..., None], alfa

    def foto(self, brilho=None, forca=0.5, **luzes):
        """Devolve a imagem pronta. `brilho` é a cor de um halo em volta."""
        rgb, alfa = self.revelar(**luzes)
        if brilho is not None and forca > 0:
            halo = np.clip(0.6 * borrar(alfa, 4) + 0.5 * borrar(alfa, 10), 0, 1) * forca
            total = alfa + halo * (1 - alfa)
            rgb = misturar(np.array(brilho, np.float32), rgb, alfa / np.maximum(total, 1e-4))
            alfa = total
        return imagem(rgb, alfa)
