"""Pulo Neon: o gato corre sozinho e você só decide a hora de pular.

Uso:  sh jogar.sh
"""

import math
import random
from bisect import bisect_right
from collections import deque
from dataclasses import dataclass
from time import perf_counter

import pygame

from cenarios import Cenarios
from fisica import DT, Nivel, passo
from gato import QUADROS, Gato
from neon import degrade, halo
from nivel import SECOES

LARGURA, ALTURA = 1280, 720
BLOCO = 64                   # pixels por bloco
GATO_X = 380                 # onde o gato fica na tela
CHAO_Y = 560                 # onde o chão fica na tela
ESPERA_MORTE = 0.8           # segundos até a próxima tentativa
ESPERA_VITORIA = 1.0         # segundos até aceitar jogar de novo
ECOS = (24, 18, 12, 6)       # quantos passos da física cada eco do gato está atrasado

BRANCO = (255, 255, 255)
ESCURO = (10, 8, 26)
AMARELO = (255, 226, 80)
CIANO = (40, 225, 255)
ROSA = (255, 60, 200)
FAISCAS = (CIANO, ROSA, AMARELO)

TECLAS_PULO = (pygame.K_SPACE, pygame.K_UP, pygame.K_w)


def misturar(a, b, t):
    return tuple(round(p + (q - p) * t) for p, q in zip(a, b))


# ---------------------------------------------------------------- desenhos

class Arte:
    """Imagens prontas, criadas uma única vez ao abrir o jogo."""

    def __init__(self):
        self.gato = Gato(BLOCO)
        self.cenarios = Cenarios((LARGURA, ALTURA))
        self.titulo = self._titulo()
        self.espinho = self._espinho()
        self.penumbra = self._penumbra()
        self.vidro = pygame.Surface((LARGURA, ALTURA))
        self.vidro.fill(ESCURO)
        self.vidro.set_alpha(175)
        self.chao = self._chao()
        self.linha_chao = self._linha_chao()
        self.portal = self._portal()
        self._blocos = {}
        self._fontes = {}

    def _titulo(self):
        fonte, texto, borda = pygame.font.Font(None, 190), "PULO NEON", 40
        l, a = fonte.size(texto)
        letras = pygame.Surface((l + 2 * borda, a + 2 * borda), pygame.SRCALPHA)
        letras.fill((255, 255, 255, 0))
        letras.blit(fonte.render(texto, True, BRANCO), (borda, borda))
        degrade(letras, CIANO, ROSA)
        s = halo(letras)
        sombra = fonte.render(texto, True, ESCURO)
        for x, y in ((-5, 0), (5, 0), (0, -5), (0, 5), (-4, -4), (4, 4), (-4, 4), (4, -4)):
            s.blit(sombra, (borda + x, borda + y))
        s.blit(letras, (0, 0))
        return s

    def _espinho(self):
        s = pygame.Surface((256, 256), pygame.SRCALPHA)
        pygame.draw.polygon(s, ESCURO, [(128, 0), (255, 255), (0, 255)])
        pygame.draw.polygon(s, BRANCO, [(128, 22), (241, 249), (15, 249)])
        pygame.draw.polygon(s, ESCURO, [(128, 58), (217, 236), (39, 236)])
        pygame.draw.polygon(s, (60, 48, 104), [(128, 140), (180, 236), (76, 236)])
        return pygame.transform.smoothscale(s, (BLOCO, BLOCO))

    def bloco(self, vizinhos):
        """Bloco com borda clara só nos lados sem vizinho (cima, baixo, esq, dir)."""
        if vizinhos not in self._blocos:
            s = pygame.Surface((BLOCO, BLOCO), pygame.SRCALPHA)
            s.fill((*ESCURO, 240))
            pygame.draw.rect(s, (255, 255, 255, 22), (0, 0, BLOCO, BLOCO), 1)
            u = BLOCO - 1
            for i in range(14):
                brilho = 255 if i < 3 else 95 - i * 6
                linhas = [((0, i), (u, i)), ((0, u - i), (u, u - i)),
                          ((i, 0), (i, u)), ((u - i, 0), (u - i, u))]
                for tem_vizinho, (a, b) in zip(vizinhos, linhas):
                    if not tem_vizinho:
                        faixa = pygame.Surface((abs(b[0] - a[0]) + 1, abs(b[1] - a[1]) + 1),
                                               pygame.SRCALPHA)
                        faixa.fill((255, 255, 255, brilho))
                        s.blit(faixa, a)
            self._blocos[vizinhos] = s
        return self._blocos[vizinhos]

    def _penumbra(self):
        """Escurece o cenário perto do chão, para os obstáculos se destacarem."""
        s = pygame.Surface((LARGURA, ALTURA))
        for y in range(ALTURA):
            v = round(255 - 125 * min(1, y / CHAO_Y))
            pygame.draw.line(s, (v, v, v), (0, y), (LARGURA, y))
        return s

    def _chao(self):
        lado = 2 * BLOCO
        s = pygame.Surface((LARGURA + lado, ALTURA - CHAO_Y), pygame.SRCALPHA)
        for x in range(0, LARGURA + lado, lado):
            for y in range(s.get_height()):
                claro = max(0, 34 - y // 4)
                pygame.draw.line(s, (255, 255, 255, claro), (x + 3, y), (x + lado - 3, y))
        return s

    def _linha_chao(self):
        s = pygame.Surface((LARGURA, 3), pygame.SRCALPHA)
        for x in range(LARGURA):
            claro = round(255 * math.sin(math.pi * x / LARGURA) ** 0.6)
            pygame.draw.line(s, (255, 255, 255, claro), (x, 0), (x, 2))
        return s

    def _portal(self):
        largura = 160
        s = pygame.Surface((largura, ALTURA), pygame.SRCALPHA)
        for x in range(largura):
            perto = 1 - abs(x - largura / 2) / (largura / 2)
            cor = misturar(CIANO, BRANCO, perto ** 4)
            pygame.draw.line(s, (*cor, round(255 * perto ** 2)), (x, 0), (x, ALTURA))
        return s

    def texto(self, tela, mensagem, tamanho, centro, cor=BRANCO):
        if tamanho not in self._fontes:
            self._fontes[tamanho] = pygame.font.Font(None, tamanho)
        fonte = self._fontes[tamanho]
        sombra = fonte.render(mensagem, True, ESCURO)
        frente = fonte.render(mensagem, True, cor)
        lugar = frente.get_rect(center=centro)
        d = max(2, tamanho // 24)
        for x, y in ((-d, 0), (d, 0), (0, -d), (0, d), (d, d)):
            tela.blit(sombra, lugar.move(x, y))
        tela.blit(frente, lugar)


# --------------------------------------------------------------- partículas

@dataclass
class Particula:
    x: float
    y: float
    vx: float
    vy: float
    vida: float
    duracao: float
    tamanho: float
    cor: tuple
    peso: float


class Particulas:
    def __init__(self):
        self.lista = []

    def soltar(self, x, y, quantidade, cores, velocidade, duracao, tamanho,
               angulos=(0, 360), peso=12):
        """Posição e velocidade em blocos, tamanho em pixels, ângulos em graus."""
        for _ in range(quantidade):
            a = math.radians(random.uniform(*angulos))
            v = random.uniform(0.2, 1) * velocidade
            d = random.uniform(0.5, 1) * duracao
            self.lista.append(Particula(
                x, y, v * math.cos(a), v * math.sin(a), d, d,
                random.uniform(0.5, 1) * tamanho, random.choice(cores), peso))

    def atualizar(self, dt):
        for p in self.lista:
            p.vida -= dt
            p.vy -= p.peso * dt
            p.x += p.vx * dt
            p.y += p.vy * dt
            if p.y < 0:
                p.y, p.vy = 0, -p.vy * 0.4
        self.lista = [p for p in self.lista if p.vida > 0]


# --------------------------------------------------------------------- jogo

class Jogo:
    def __init__(self, arte):
        self.arte = arte
        self.nivel = Nivel(SECOES)
        self.aberto = True
        self.apertados = set()       # teclas e botões de pulo apertados agora
        self.recorde = 0
        self.tentativas = 0
        self.saltos = 0
        self.tempo = 0.0
        self.nova_tentativa()
        self.estado = "menu"         # menu, jogando, pausado, morto, vitoria

    def nova_tentativa(self):
        self.estado = "jogando"
        self.tentativas += 1
        self.x = self.x_antes = 0.0
        self.y = self.y_antes = 0.0
        self.vy = 0.0
        self.no_chao = True
        self.angulo = 0.0            # positivo levanta o focinho
        self.passada = 0.0           # em que ponto da corrida o gato está
        self.passado = deque(maxlen=max(ECOS) + 2)
        self.cam_x = self.cam_y = 0.0
        self.acumulador = 0.0
        self.toque = False           # garante que um toque rápido não se perca
        self.espera = 0.0
        self.rastro = 0.0
        self.novo_recorde = False
        self.particulas = Particulas()

    @property
    def progresso(self):
        return min(1.0, self.x / self.nivel.fim)

    @property
    def pose(self):
        if not self.no_chao:
            return ("subindo" if self.vy > 0 else "descendo"), 0
        quadro = int(self.passada * QUADROS) % QUADROS
        return ("parado" if self.estado == "menu" else "corrida"), quadro

    # ---- comandos

    def tratar(self, evento):
        if evento.type == pygame.QUIT:
            self.aberto = False
        elif evento.type == pygame.WINDOWFOCUSLOST:
            self.pausar()
        elif evento.type == pygame.KEYDOWN:
            if evento.key in TECLAS_PULO:
                self.apertar(evento.key)
            elif evento.key == pygame.K_ESCAPE:
                self.escape()
            elif evento.key == pygame.K_r and self.estado in ("jogando", "pausado"):
                self.nova_tentativa()
            elif evento.key == pygame.K_q and self.estado == "pausado":
                self.aberto = False
        elif evento.type == pygame.KEYUP:
            self.apertados.discard(evento.key)
        elif evento.type == pygame.MOUSEBUTTONDOWN and evento.button == 1:
            self.apertar("mouse")
        elif evento.type == pygame.MOUSEBUTTONUP and evento.button == 1:
            self.apertados.discard("mouse")

    def apertar(self, botao):
        if self.estado in ("menu", "pausado"):
            self.estado = "jogando"
        elif self.estado == "vitoria":
            if self.espera >= ESPERA_VITORIA:
                self.tentativas = self.saltos = 0
                self.nova_tentativa()
        else:
            self.apertados.add(botao)
            self.toque = self.estado == "jogando"

    def escape(self):
        if self.estado == "jogando":
            self.pausar()
        elif self.estado == "pausado":
            self.estado = "jogando"
        else:
            self.aberto = False

    def pausar(self):
        self.apertados.clear()
        if self.estado == "jogando":
            self.estado = "pausado"

    # ---- simulação

    def atualizar(self, dt):
        if self.estado == "pausado":
            return
        self.tempo += dt
        self.particulas.atualizar(dt)
        if self.estado == "jogando":
            self.acumulador += dt
            while self.acumulador >= DT and self.estado == "jogando":
                self.acumulador -= DT
                self.avancar()
            self.animar(dt)
        elif self.estado == "menu":
            self.passada += 0.6 * dt
        elif self.estado == "morto":
            self.espera += dt
            if self.espera >= ESPERA_MORTE:
                self.nova_tentativa()
        elif self.estado == "vitoria":
            antes = self.espera
            self.espera += dt
            if int(antes / 0.35) != int(self.espera / 0.35):
                self.particulas.soltar(
                    self.cam_x + random.uniform(2, 18), random.uniform(3, 7.5), 40,
                    FAISCAS, 8, 1.1, 14, peso=6)

    def avancar(self):
        """Um passo da física. O ritmo fixo deixa o jogo igual em qualquer tela."""
        self.x_antes, self.y_antes = self.x, self.y
        segurando = self.toque or bool(self.apertados)
        self.toque = False
        self.x, self.y, self.vy, self.no_chao, evento = passo(
            self.nivel, self.x, self.y, self.vy, self.no_chao, segurando)

        self.passado.append((self.x, self.y, self.angulo, self.pose))

        if evento == "pulou":
            self.saltos += 1
            self.particulas.soltar(self.x + 0.3, self.y, 8, FAISCAS, 4, 0.35, 10,
                                   (100, 180))
        elif evento == "pousou":
            self.particulas.soltar(self.x + 0.5, self.y + 0.05, 10, FAISCAS, 5, 0.35,
                                   10, (10, 170))
        elif evento == "morreu":
            self.morrer()
        elif evento == "venceu":
            self.vencer()

    def morrer(self):
        self.estado = "morto"
        self.x_antes, self.y_antes = self.x, self.y
        porcento = int(self.progresso * 100)
        if porcento > self.recorde:
            self.recorde = porcento
            self.novo_recorde = True
        self.particulas.soltar(self.x + 0.5, self.y + 0.5, 60, FAISCAS, 13,
                               0.8, 18)

    def vencer(self):
        self.estado = "vitoria"
        self.x_antes, self.y_antes = self.x, self.y
        self.recorde = 100
        self.particulas.soltar(self.x + 0.5, self.y + 0.5, 90, FAISCAS, 15,
                               1.2, 18)

    def animar(self, dt):
        if self.no_chao:
            inclinar = 0
            self.passada += 2.7 * dt
            self.rastro += dt
            while self.rastro > 0.03:
                self.rastro -= 0.03
                self.particulas.soltar(self.x + 0.1, self.y + 0.08, 1, FAISCAS, 3, 0.45, 9,
                                       (40, 150), peso=4)
        else:
            inclinar = max(-26, min(26, 1.4 * self.vy))
        self.angulo += (inclinar - self.angulo) * min(1, 16 * dt)
        self.cam_y += (max(0, self.y - 4.5) - self.cam_y) * min(1, 6 * dt)

    # ---- tela

    def desenhar(self, tela):
        parte = self.acumulador / DT
        x = self.x_antes + (self.x - self.x_antes) * parte
        y = self.y_antes + (self.y - self.y_antes) * parte
        self.cam_x = min(x - GATO_X / BLOCO, self.nivel.fim - 14)

        tremor = 0
        if self.estado == "morto":
            tremor = max(0, 10 * (1 - self.espera / 0.3))
        dx = -self.cam_x * BLOCO + random.uniform(-tremor, tremor)
        dy = CHAO_Y + self.cam_y * BLOCO + random.uniform(-tremor, tremor)

        centro = ((x + 0.5) * BLOCO + dx, dy - (y + 0.5) * BLOCO)
        self.desenhar_cenario(tela, x, dy, centro)
        if self.estado in ("jogando", "morto"):
            self.arte.texto(tela, f"Tentativa {self.tentativas}", 84, (9 * BLOCO + dx, dy - 330))
        if self.estado in ("jogando", "pausado"):
            self.desenhar_ecos(tela, parte, dx, dy)
        self.desenhar_nivel(tela, dx, dy)
        for p in self.particulas.lista:
            lado = max(1, round(p.tamanho * p.vida / p.duracao))
            pygame.draw.rect(tela, p.cor, (p.x * BLOCO + dx - lado / 2,
                                           dy - p.y * BLOCO - lado / 2, lado, lado))

        if self.estado in ("morto", "vitoria"):
            if self.espera < 0.35:
                raio = 40 + 420 * self.espera
                pygame.draw.circle(tela, BRANCO, centro, raio, max(1, round(14 - 38 * self.espera)))
        else:
            self.arte.gato.desenhar(tela, centro, self.pose, self.angulo)
        self.desenhar_avisos(tela)

    def desenhar_cenario(self, tela, x, dy, gato):
        secao = max(0, bisect_right(self.nivel.inicios, x) - 1)
        mudanca = min(1, (x - self.nivel.inicios[secao]) / 6) if secao else 1
        camera = self.cam_x * BLOCO
        self.arte.cenarios.desenhar(tela, secao, mudanca, self.tempo, camera, dy, gato)
        tela.blit(self.arte.penumbra, (0, 0), special_flags=pygame.BLEND_MULT)

        topo = round(dy)
        ladrilho = -int(camera) % (2 * BLOCO)
        tela.blit(self.arte.vidro, (0, topo))
        tela.blit(self.arte.chao, (ladrilho - 2 * BLOCO, topo))
        tela.blit(self.arte.linha_chao, (0, topo - 1))

    def desenhar_ecos(self, tela, parte, dx, dy):
        """Cópias coloridas do gato, onde ele estava há alguns instantes."""
        for n, atraso in enumerate(ECOS):
            if len(self.passado) < atraso + 2:
                continue
            x0, y0, _, _ = self.passado[-2 - atraso]
            x1, y1, angulo, pose = self.passado[-1 - atraso]
            x, y = x0 + (x1 - x0) * parte, y0 + (y1 - y0) * parte
            centro = ((x + 0.5) * BLOCO + dx, dy - (y + 0.5) * BLOCO)
            self.arte.gato.desenhar_eco(tela, n, centro, pose, angulo)

    def desenhar_nivel(self, tela, dx, dy):
        blocos, espinhos = self.nivel.blocos, self.nivel.espinhos
        primeira = math.floor(self.cam_x) - 1
        visiveis = [(c, l, round(c * BLOCO + dx), round(dy - (l + 1) * BLOCO))
                    for c in range(primeira, primeira + LARGURA // BLOCO + 3)
                    for l in range(self.nivel.altura) if (c, l) in blocos or (c, l) in espinhos]
        for c, l, px, py in visiveis:         # borda escura em volta dos blocos
            if (c, l) in blocos:
                pygame.draw.rect(tela, ESCURO, (px - 4, py - 4, BLOCO + 8, BLOCO + 8))
        for c, l, px, py in visiveis:
            if (c, l) in blocos:
                vizinhos = ((c, l + 1) in blocos, l == 0 or (c, l - 1) in blocos,
                            (c - 1, l) in blocos, (c + 1, l) in blocos)
                tela.blit(self.arte.bloco(vizinhos), (px, py))
            else:
                tela.blit(self.arte.espinho, (px, py))
        px = (self.nivel.fim + 0.5) * BLOCO + dx - self.arte.portal.get_width() / 2
        if px < LARGURA:
            tela.blit(self.arte.portal, (px, dy - ALTURA))

    def desenhar_avisos(self, tela):
        texto = self.arte.texto
        meio = LARGURA // 2
        if self.estado == "menu":
            tela.blit(self.arte.titulo, self.arte.titulo.get_rect(center=(meio, 170)))
            if self.tempo % 1.2 < 0.85:
                texto(tela, "Aperte ESPAÇO para começar", 54, (meio, 300))
            texto(tela, "Pular: espaço, seta para cima ou clique     Pausar: Esc", 34, (meio, 640))
            return

        barra = pygame.Rect(meio - 220, 20, 440, 16)
        pygame.draw.rect(tela, ESCURO, barra.inflate(6, 6), border_radius=11)
        pygame.draw.rect(tela, AMARELO, (*barra.topleft, barra.w * self.progresso, barra.h),
                         border_radius=8)
        texto(tela, f"{int(self.progresso * 100)}%", 34, (barra.right + 40, barra.centery + 1))

        if self.estado == "morto" and self.novo_recorde:
            texto(tela, f"Novo recorde: {self.recorde}%", 90, (meio, 180), AMARELO)
        elif self.estado == "pausado":
            self.escurecer(tela)
            texto(tela, "PAUSADO", 130, (meio, 250))
            texto(tela, f"Tentativa {self.tentativas}     Recorde: {self.recorde}%", 44, (meio, 340),
                  AMARELO)
            texto(tela, "Espaço: continuar     R: recomeçar     Q: sair", 38, (meio, 420))
        elif self.estado == "vitoria":
            self.escurecer(tela, min(1, self.espera / 0.6))
            texto(tela, "NÍVEL COMPLETO!", 140, (meio, 230), AMARELO)
            texto(tela, f"Tentativas: {self.tentativas}     Saltos: {self.saltos}", 56, (meio, 340))
            if self.espera >= ESPERA_VITORIA:
                texto(tela, "Espaço: jogar de novo     Esc: sair", 38, (meio, 420))

    def escurecer(self, tela, quanto=1.0):
        veu = pygame.Surface((LARGURA, ALTURA))
        veu.set_alpha(round(150 * quanto))
        tela.blit(veu, (0, 0))


def main():
    pygame.init()
    pygame.display.set_caption("Pulo Neon")
    tela = pygame.display.set_mode((LARGURA, ALTURA), pygame.SCALED | pygame.RESIZABLE, vsync=1)
    jogo = Jogo(Arte())
    pygame.display.set_icon(jogo.arte.gato.imagens["parado", 0])
    relogio = pygame.time.Clock()
    antes = perf_counter()
    while jogo.aberto:
        for evento in pygame.event.get():
            jogo.tratar(evento)
        agora = perf_counter()
        jogo.atualizar(min(agora - antes, 0.05))
        antes = agora
        jogo.desenhar(tela)
        pygame.display.flip()
        relogio.tick(120)
    pygame.quit()


if __name__ == "__main__":
    main()
