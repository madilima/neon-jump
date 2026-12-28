"""Os vinte cenários, um para cada seção do nível.

Cada cenário junta um céu que flui, dois relevos ao fundo, um enfeite esculpido
em 3D e partículas soltas no ar. Para mudar um deles, edite a tabela CENARIOS.
"""

import os
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass
from math import floor, hypot, sin
from typing import Callable, Optional

import numpy as np
import pygame

from . import enfeites as e, fundos as f, relevos as r
from .textura import cor, degrau, imagem, malha, misturar, ponto_de_luz


@dataclass(frozen=True)
class Cenario:
    nome: str
    ceu: Callable              # uma função de fundos.py
    cores: str                 # as quatro cores do céu
    velocidade: float          # das cores do céu; mantenha entre -0.3 e 0.3
    sol: Optional[tuple]       # (x, y, raio, cor), com x e y de 0 a 1
    nevoa: str
    longe: tuple               # (função de relevos.py, cor, altura)
    perto: tuple
    enfeite: Callable          # uma função de enfeites.py
    lugar: str                 # onde fica o enfeite: "chao", "ar" ou "teto"
    ar: str                    # partículas: um nome da tabela AR
    destaque: str              # cor do brilho dos blocos e das partículas
    material: str              # dos blocos: "pedra", "metal", "vidro" ou "tijolo"
    pedra: str                 # cor dos blocos
    teto: Optional[tuple] = None
    estrelas: bool = False


CENARIOS = [
    Cenario("Floresta dos cogumelos", f.espiral, "#2a1466 #8a2be2 #e23fb5 #3558e0", -0.16,
            (0.27, 0.27, 26, "#ffd6f5"), "#b06ae0", (r.montanhas, "#5a3aa0", 300), (r.floresta, "#1c5a6e", 250),
            e.cogumelo, "chao", "vagalumes", "#5affdc", "pedra", "#3a3468"),
    Cenario("Recife das águas-vivas", f.ondas, "#05306e #0a8fae #4fd6b0 #2452c8", 0.18,
            (0.36, 0.02, 8, "#b4fff0"), "#2fa8c0", (r.recife, "#14648c", 330), (r.recife, "#a0407e", 200),
            e.agua_viva, "ar", "bolhas", "#ff96e1", "pedra", "#1a4668"),
    Cenario("Gruta de cristais", f.caleidoscopio, "#5a1a6e #d9468a #2f1f7a #1f86c8", 0.14,
            None, "#8a4cc8", (r.gruta, "#54308c", 330), (r.gruta, "#2c3c8c", 170),
            e.cristal, "chao", "cintilas", "#aef5ff", "vidro", "#2a4a8c", teto=(r.estalactites, "#3a2470", 190)),
    Cenario("Túnel dos olhos", f.tunel, "#1a0a3c #b8205e #3c1470 #2388b8", 0.2,
            None, "#a03470", (r.tentaculos, "#6a1e5a", 340), (r.tentaculos, "#2a5a7a", 190),
            e.olho, "ar", "poeira", "#ffdc5a", "pedra", "#4a2450"),
    Cenario("Lago dos lótus", f.mandala, "#0f5a46 #7aa83a #c8508c #5a2a8a", -0.15,
            (0.3, 0.33, 40, "#ffe0b4"), "#e696b4", (r.picos, "#2a7a6e", 330), (r.picos, "#3a4a8c", 150),
            e.lotus, "chao", "vagalumes", "#ffb4e6", "tijolo", "#2a5a54"),
    Cenario("Boca do vulcão", f.lava, "#2a0a1e #b42814 #f08228 #641428", 0.12,
            None, "#d8501e", (r.montanhas, "#64202a", 360), (r.montanhas, "#3a1428", 190),
            e.rocha, "ar", "brasas", "#ffa03c", "pedra", "#4a2824"),
    Cenario("Cidade neon", f.aneis, "#0a1446 #1e6ec8 #b428c8 #14a0b4", -0.15,
            (0.25, 0.17, 26, "#dcf0ff"), "#7a34b8", (r.cidade, "#3a3c90", 380), (r.cidade, "#28245c", 220),
            e.carro, "ar", "chuva", "#3cf0ff", "metal", "#2c3560", estrelas=True),
    Cenario("Palácio do xadrez", f.xadrez, "#2a1464 #6450d2 #14829e #9632b4", 0.15,
            (0.5, 0.42, 10, "#ffe6b4"), "#8c64c8", (r.colunas, "#5a4a9c", 420), (r.colunas, "#8a5a78", 200),
            e.peao, "chao", "poeira", "#ffd25a", "tijolo", "#4a3c70"),
    Cenario("Anéis de Saturno", f.galaxia, "#140a32 #6e1e78 #c85a3c #3c28a0", -0.14,
            (0.2, 0.2, 14, "#c8e6ff"), "#64409c", (r.mesas, "#6a3a64", 300), (r.mesas, "#3a2a5c", 160),
            e.planeta, "ar", "estrelas", "#8cdcff", "pedra", "#40305c", estrelas=True),
    Cenario("Vale dos balões", f.raios, "#d8883a #d0487e #7438c8 #3890c8", 0.14,
            (0.5, 0.725, 60, "#ffe6a0"), "#ffc48c", (r.dunas, "#a84a6e", 270), (r.dunas, "#6a3a8c", 150),
            e.balao, "ar", "polen", "#fff08c", "tijolo", "#6a3a50"),
    Cenario("Aurora polar", f.aurora, "#0a1e46 #14a078 #3cdcb4 #7846c8", 0.13,
            (0.24, 0.16, 20, "#dcfff5"), "#78c0d2", (r.gelo, "#4a8cb0", 330), (r.pinheiros, "#14465a", 190),
            e.baleia, "ar", "neve", "#96ffe6", "vidro", "#24587c", estrelas=True),
    Cenario("Terra dos doces", f.catavento, "#c8447e #d890b0 #4aa8b8 #d2a84a", -0.13,
            None, "#ffb4d2", (r.doces, "#d86a9c", 330), (r.doces, "#8a5ac0", 190),
            e.pirulito, "chao", "confete", "#fff0a0", "tijolo", "#5a3028"),
    Cenario("Deserto de mármore", f.marmore, "#6e3214 #d2783c #1e6e6e #aa3c50", 0.12,
            (0.29, 0.26, 36, "#ffe6b4"), "#eaa468", (r.mesas, "#a04c34", 320), (r.dunas, "#c07840", 140),
            e.cacto, "chao", "areia", "#a0ff8c", "tijolo", "#6a3c2c"),
    Cenario("Jardim das borboletas", f.fractal, "#3c0f50 #b43282 #1e5a96 #3cc8be", 0.14,
            None, "#a064be", (r.picos, "#5a3a94", 320), (r.floresta, "#1e6a5a", 230),
            e.borboleta, "ar", "vagalumes", "#ff8cf0", "pedra", "#3c4a48"),
    Cenario("Fábrica do tempo", f.engrenagens, "#3c1e14 #a0642d #c89440 #1e505a", 0.12,
            (0.5, 0.5, 14, "#ffdc96"), "#c08444", (r.maquinas, "#7a4a2c", 340), (r.maquinas, "#2c4c54", 180),
            e.engrenagem, "ar", "faiscas", "#ffc864", "metal", "#5a4030"),
    Cenario("Templo das cerejeiras", f.escamas, "#8c1e46 #d86a80 #3c2878 #e0a080", 0.12,
            (0.28, 0.27, 50, "#ffb49c"), "#f0a4b8", (r.montanhas, "#8c4a7c", 300), (r.pagodes, "#5a2448", 250),
            e.lanterna, "teto", "petalas", "#ffb4d2", "tijolo", "#5c2c40"),
    Cenario("Abismo do polvo", f.abismo, "#02142d #0a5078 #0fa08c #1e2878", -0.14,
            None, "#14708c", (r.tentaculos, "#0f4c70", 360), (r.recife, "#5a2c78", 190),
            e.polvo, "ar", "bolhas", "#50ffd2", "pedra", "#143c54"),
    Cenario("Colmeia dourada", f.colmeia, "#5a2805 #c88414 #e6b834 #a04b14", 0.13,
            None, "#eaa838", (r.favos, "#a8641c", 330), (r.favos, "#6e3a14", 170),
            e.abelha, "ar", "polen", "#fff5a0", "vidro", "#7a4410", teto=(r.mel, "#d08818", 170)),
    Cenario("Visita dos discos", f.gotas, "#0f0a32 #46148c #1ea05a #1e5ab4", 0.14,
            (0.22, 0.18, 16, "#dcffd2"), "#4aa078", (r.montanhas, "#2c5a6e", 320), (r.pinheiros, "#143c3c", 190),
            e.disco, "ar", "estrelas", "#a0ff64", "metal", "#2c4448", estrelas=True),
    Cenario("Lua do gato", f.infinito, "#1e0f50 #6e28b4 #dc5aa0 #e09a5a", 0.13,
            None, "#e8a4d0", (r.nuvens, "#b878c8", 300), (r.nuvens, "#8a5ab8", 170),
            e.lua_gato, "ar", "cintilas", "#fff0b4", "vidro", "#4c3484", estrelas=True),
]


# --------------------------------------------------------- partículas do ar

def _pontos(raio, miolo=0.25):
    return lambda tom: [ponto_de_luz(raio, tom * forca, miolo * forca) for forca in (0.35, 0.65, 1.0)]


def _desenho(largura, altura, conta):
    """Cria um grão somando luz: `conta(x, y)` recebe valores de -1 a 1."""
    def criar(tom):
        x, y = malha(largura, altura)
        forca = conta(2 * x / largura - 1, 2 * y / altura - 1)
        return [imagem(np.clip(forca, 0, 1)[..., None] * np.asarray(tom))]
    return criar


def _bolha(x, y):
    raio = np.hypot(x, y)
    aro = np.exp(-((raio - 0.8) / 0.11) ** 2) * 0.75
    return aro + 0.9 * np.exp(-((x + 0.35) ** 2 + (y + 0.4) ** 2) / 0.025) + 0.1 * (raio < 0.8)


def _estrela(x, y):
    return np.exp(-9 * np.abs(x)) * np.exp(-22 * np.abs(y)) + np.exp(-9 * np.abs(y)) * np.exp(-22 * np.abs(x)) \
        + 0.7 * np.exp(-14 * np.hypot(x, y))


def _papeizinhos(cores, largura, altura, redondo):
    """Pétalas e confetes: coloridos, opacos e em várias posições de giro."""
    def criar(_):
        lista = []
        for n in range(12):
            s = pygame.Surface((64, 64), pygame.SRCALPHA)
            tom = tuple(int(255 * v) for v in cor(cores[n % len(cores)]))
            forma = pygame.draw.ellipse if redondo else pygame.draw.rect
            alto = altura * (0.35 + 0.65 * abs(sin(0.9 * n)))
            forma(s, tom, (32 - largura / 2, 32 - alto / 2, largura, alto))
            lista.append(pygame.transform.rotozoom(s, 37 * n, 0.25))
        return lista
    return criar


# nome: (quantos, velocidade em x, velocidade em y, balanço, soma luz?, função que cria os grãos)
# As velocidades são em pixels por segundo; y positivo desce.
AR = {
    "vagalumes": (30, 10, -9, 30, True, _pontos(11, 0.3)),
    "bolhas": (26, 4, -46, 12, True, _desenho(26, 26, _bolha)),
    "cintilas": (28, -4, 7, 8, True, _desenho(34, 34, _estrela)),
    "poeira": (44, 14, -5, 18, True, _pontos(6, 0.3)),
    "brasas": (46, 24, -78, 16, True, _pontos(8, 0.4)),
    "chuva": (60, -90, 820, 0, True, _desenho(4, 46, lambda x, y: 0.34 * (1 - x * x) * (1 + y) / 2)),
    "estrelas": (24, -7, 2, 0, True, _desenho(22, 22, _estrela)),
    "polen": (38, 20, -11, 26, True, _pontos(7, 0.4)),
    "neve": (70, -26, 62, 20, True, _pontos(7, 0.5)),
    "confete": (44, -14, 70, 22, False, _papeizinhos("#ff5a96 #ffe65a #5ae6dc #b478ff #ffffff".split(), 44, 26, False)),
    "areia": (50, -210, 16, 10, True, _desenho(54, 5, lambda x, y: 0.26 * (1 - x * x) * (1 - y * y))),
    "faiscas": (38, 34, 90, 10, True, _pontos(7, 0.6)),
    "petalas": (44, -46, 48, 34, False, _papeizinhos("#ffc8dc #ff96be #ffe6f0".split(), 52, 34, True)),
}


# ------------------------------------------------------------------- palco

class Palco:
    """As imagens prontas de um cenário."""

    CEU = 680, 400             # o céu é pintado menor e depois ampliado
    FAIXA = 1600               # largura dos relevos, que se repetem sem emenda

    def __init__(self, numero, cenario, horizonte):
        self.numero, self.cenario, self.horizonte = numero, cenario, horizonte
        self.destaque = cor(cenario.destaque)
        self.nevoa = cor(cenario.nevoa)
        self.cores = [cor(c) for c in cenario.cores.split()]
        self.sol = None if cenario.sol is None else (*cenario.sol[:3], cor(cenario.sol[3]))
        self.tom_luz = misturar(self.sol[3] if self.sol else misturar(self.nevoa, self.destaque, 0.4), 1, 0.35)
        self.tom_chao = tuple(int(26 * v + 4) for v in misturar(self.nevoa, self.cores[0], 0.6))
        self.teto = None

    def tarefas(self):
        return [self._ceu, self._enfeite, self._ar, lambda: self._relevo("longe", 0.62),
                lambda: self._relevo("perto", 0.24), lambda: self._relevo("teto", 0.3)]

    def _ceu(self):
        c, (l, a) = self.cenario, self.CEU
        self.ceu = f.Ceu(l, a, c.ceu, self.cores, c.velocidade)
        self.tinta, self.soma = f.iluminacao(l, a, self.horizonte / 2 + 20, self.ceu.sombra, self.sol,
                                             self.nevoa, c.estrelas)

    def _relevo(self, camada, distancia):
        if getattr(self.cenario, camada) is None:
            return
        paisagem, tom, altura = getattr(self.cenario, camada)
        semente = 10 * self.numero + (camada == "perto")
        setattr(self, camada, r.relevo(paisagem, self.FAIXA, altura, semente, cor(tom), self.nevoa,
                                       self.tom_luz, misturar(self.destaque, cor("#ffd98c"), 0.6), distancia))

    def _enfeite(self):
        c = self.cenario
        luzes = {"tom_luz": misturar(self.tom_luz, 1, 0.4), "ambiente": 0.16 + 0.2 * self.nevoa,
                 "contraluz": (self.destaque, misturar(self.nevoa, 1, 0.2)), "brilho": self.nevoa, "forca": 0.35}
        self.enfeite = c.enfeite(luzes)
        self.pe = self.enfeite.get_bounding_rect(200).bottom
        self.iris = e.iris(luzes) if c.enfeite is e.olho else None
        l, a = self.enfeite.get_size()
        self.pequeno = pygame.transform.smoothscale(self.enfeite, (int(0.42 * l), int(0.42 * a)))
        self.pequeno.fill((150,) * 3, special_flags=pygame.BLEND_RGB_MULT)            # some na névoa
        self.pequeno.fill([int(95 * v) for v in self.nevoa], special_flags=pygame.BLEND_RGB_ADD)
        self.pe_pequeno = self.pequeno.get_bounding_rect(200).bottom
        self.feixe = self._feixe() if c.enfeite is e.disco else None

    def _feixe(self):
        x, y = malha(260, 420)
        t = y / 420
        largo = 22 + 100 * t
        forca = np.clip(1 - np.abs(x - 130) / largo, 0, 1) ** 0.7 * (1 - t) ** 0.8 * 0.55
        return imagem(forca[..., None] * misturar(self.destaque, 1, 0.3))

    def _ar(self):
        self.graos = AR[self.cenario.ar][5](misturar(self.destaque, 1, 0.25))


class Cenarios:
    """Prepara e desenha os vinte cenários."""

    BALANCO = 40               # quanto o céu pode deslizar, em pixels
    PENUMBRA = 170

    def __init__(self, largura, altura, horizonte):
        self.largura, self.altura = largura, altura
        self.palcos = [Palco(i, c, horizonte) for i, c in enumerate(CENARIOS)]
        self.menor = pygame.Surface(Palco.CEU)
        self.maior = pygame.Surface((largura + 2 * self.BALANCO, altura + 2 * self.BALANCO))
        self.outro = pygame.Surface((largura, altura))
        # escurece o fundo rente ao chão: os espinhos se destacam e a fileira deles não pisca
        y = malha(largura, self.PENUMBRA)[1] / self.PENUMBRA
        self.penumbra = imagem((1 - 0.48 * degrau(y, 0, 0.75))[..., None] * np.ones(3))

    def tarefas(self):
        return [t for palco in self.palcos for t in palco.tarefas()]

    def desenhar(self, tela, atual, anterior, mudanca, tempo, camera, horizonte, gato):
        """`mudanca` vai de 0 a 1 enquanto o cenário anterior se transforma no atual."""
        self._pintar(tela, self.palcos[atual], tempo, camera, horizonte, gato)
        if mudanca < 1:
            self._pintar(self.outro, self.palcos[anterior], tempo, camera, horizonte, gato)
            self.outro.set_alpha(round(255 * (1 - degrau(mudanca, 0, 1))))
            tela.blit(self.outro, (0, 0))

    def _pintar(self, tela, p, tempo, camera, horizonte, gato):
        p.ceu.pintar(self.menor, tempo)
        self.menor.blit(p.tinta, (0, 0), special_flags=pygame.BLEND_RGB_MULT)
        self.menor.blit(p.soma, (0, 0), special_flags=pygame.BLEND_RGB_ADD)
        pygame.transform.smoothscale(self.menor, self.maior.get_size(), self.maior)
        b = self.BALANCO
        tela.blit(self.maior, (b * (0.6 * sin(0.21 * tempo) - 1), b * (0.6 * sin(0.17 * tempo) - 1)))

        self._faixa(tela, p.longe, 0.07 * camera, horizonte - p.longe.get_height())
        self._enfeitar(tela, p, p.pequeno, p.pe_pequeno, 0.11 * camera, 470, tempo, horizonte, None)
        self._faixa(tela, p.perto, 0.16 * camera, horizonte - p.perto.get_height())
        if p.teto:
            self._faixa(tela, p.teto, 0.13 * camera, -4)
        self._enfeitar(tela, p, p.enfeite, p.pe, 0.21 * camera, 640, tempo, horizonte, gato)
        tela.blit(self.penumbra, (0, horizonte - self.PENUMBRA), special_flags=pygame.BLEND_RGB_MULT)
        self._soltar(tela, p, tempo, 0.35 * camera, horizonte)

    def _faixa(self, tela, relevo, andou, y):
        x = -(andou % Palco.FAIXA)
        while x < self.largura:
            tela.blit(relevo, (x, y))
            x += Palco.FAIXA

    def _enfeitar(self, tela, p, figura, pe, andou, espaco, tempo, horizonte, gato):
        l, a = figura.get_size()
        lugar, tipo = p.cenario.lugar, p.cenario.enfeite
        primeiro = floor((andou - l) / espaco)
        for n in range(primeiro, primeiro + self.largura // espaco + 3):
            sorte = (n * 0.618 + 0.37 * p.numero) % 1
            x = n * espaco + 0.45 * espaco * sorte - andou
            balanco = sin(0.9 * tempo + 2.4 * n)
            if lugar == "chao":
                y = horizonte - pe + 6
            elif lugar == "teto":
                x, y = x + 7 * balanco, -20 - 90 * sorte + (0 if gato else 40)
            else:
                y = 10 + (140 if gato else 230) * sorte + 12 * balanco
            desenho = figura
            if tipo is e.engrenagem:
                desenho = pygame.transform.rotozoom(figura, (12 if n % 2 else -12) * tempo, 1)
            elif tipo is e.borboleta:
                desenho = pygame.transform.scale(figura, (int(l * (0.72 + 0.28 * sin(5 * tempo + n))), a))
            if gato and p.feixe:
                tela.blit(p.feixe, (x + l / 2 - 130, y + 0.76 * a), special_flags=pygame.BLEND_RGB_ADD)
            tela.blit(desenho, desenho.get_rect(center=(x + l / 2, y + a / 2)))
            if gato and p.iris:
                cx, cy = x + l / 2, y + a / 2 + 5
                longe = hypot(gato[0] - cx, gato[1] - cy) or 1
                tela.blit(p.iris, p.iris.get_rect(center=(cx + 36 * (gato[0] - cx) / longe,
                                                          cy + 17 * (gato[1] - cy) / longe)))

    def _soltar(self, tela, p, tempo, andou, horizonte):
        quantos, vx, vy, balanco, soma, _ = AR[p.cenario.ar]
        conta = pygame.BLEND_RGB_ADD if soma else 0
        largo, alto = self.largura + 80, horizonte + 80
        for n in range(quantos):
            a, b, c = n * 0.618 % 1, n * 0.414 % 1, n * 0.732 % 1
            passo = 0.6 + 0.8 * c                                 # uns passam mais perto que outros
            x = (a * largo + passo * (vx * tempo - andou) + balanco * sin(1.1 * tempo + 7 * c)) % largo - 40
            y = (b * alto + passo * vy * tempo) % alto - 60
            if len(p.graos) == 3:                                 # pontos de luz que respiram devagar
                grao = p.graos[int(1.5 + 1.49 * sin(1.3 * tempo + 9 * a))]
            else:
                grao = p.graos[n % len(p.graos)]
            tela.blit(grao, (x, y), special_flags=conta)


def preparar(tarefas, avisar=None):
    """Executa as tarefas em paralelo. `avisar` recebe a parte pronta, de 0 a 1."""
    with ThreadPoolExecutor(min(4, os.cpu_count() or 2)) as grupo:
        futuros = [grupo.submit(t) for t in tarefas]
        try:
            for n, futuro in enumerate(as_completed(futuros), 1):
                futuro.result()
                if avisar:
                    avisar(n / len(futuros))
        except BaseException:                  # erro, ou a janela foi fechada
            for futuro in futuros:
                futuro.cancel()
            raise
