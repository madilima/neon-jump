"""Pulo Neon: o gato corre sozinho por vinte cenários e você só decide a hora de pular.

Uso:  sh jogar.sh
"""

import math
import random
from bisect import bisect_right
from collections import deque
from dataclasses import dataclass
from functools import lru_cache, partial
from time import perf_counter

import pygame

from arte.cenarios import CENARIOS, Cenarios, preparar
from arte.gato import NEON, QUADROS, Gato
from arte.pecas import Brilho, Chao, Contato, Pecas, letreiro, portal
from arte.textura import cor, ponto_de_luz
from fisica import DT, Nivel, passo
from nivel import SECOES

LARGURA, ALTURA = 1280, 720
BLOCO = 64                   # pixels por bloco
GATO_X = 380                 # onde o gato fica na tela
CHAO_Y = 560                 # onde o chão fica na tela
ESPERA_MORTE = 0.8           # segundos até a próxima tentativa
ESPERA_VITORIA = 1.0         # segundos até aceitar jogar de novo
TROCA = 0.6                  # segundos para um cenário virar o seguinte
LEGENDA = 2.6                # segundos com o nome do cenário na tela
ECOS = (24, 18, 12, 6)       # quantos passos da física cada eco do gato está atrasado

BRANCO = (255, 255, 255)
ESCURO = (10, 8, 26)
AMARELO = (255, 226, 80)
FAISCAS = ("#28e1ff", "#ff3cc8", "#ffe250")

TECLAS_PULO = (pygame.K_SPACE, pygame.K_UP, pygame.K_w)
TECLAS_ESCOLHA = {pygame.K_LEFT: -1, pygame.K_a: -1, pygame.K_RIGHT: 1, pygame.K_d: 1}


# ---------------------------------------------------------------- desenhos

class Arte:
    """Imagens prontas, criadas uma única vez ao abrir o jogo."""

    def __init__(self, nivel, avisar=None):
        self.cenarios = Cenarios(LARGURA, ALTURA, CHAO_Y)
        self.pecas = Pecas(nivel, BLOCO)
        self.gato = Gato(BLOCO)
        self.chao = Chao(LARGURA, BLOCO)
        self.contato = Contato(BLOCO, NEON)
        self.brilho = Brilho(LARGURA, ALTURA)
        self.faiscas = [[ponto_de_luz(n + 3, cor(c), 0.45) for n in range(16)] for c in FAISCAS]
        self.veu = pygame.Surface((LARGURA, ALTURA))
        secoes = [partial(self._secao, n) for n in range(len(nivel.inicios))]
        preparar([*self.gato.tarefas(), self._figuras, *secoes, *self.cenarios.tarefas()], avisar)

    def _figuras(self):
        self.titulo = letreiro("PULO NEON", 200, NEON)
        self.portal = portal(NEON)

    def _secao(self, n):
        c = CENARIOS[n % len(CENARIOS)]
        self.pecas.preparar(n, c.material, cor(c.pedra), cor(c.destaque))

    def texto(self, tela, mensagem, tamanho, centro, cor=BRANCO, forca=1.0):
        figura = escrever(mensagem, tamanho, cor)
        figura.set_alpha(round(255 * forca))
        tela.blit(figura, figura.get_rect(center=centro))


@lru_cache(maxsize=80)
def escrever(mensagem, tamanho, cor):
    """Texto com contorno escuro e sombra macia."""
    fonte, borda = pygame.font.Font(None, tamanho), 6 + tamanho // 6
    l, a = fonte.size(mensagem)
    figura = pygame.Surface((l + 2 * borda, a + 2 * borda), pygame.SRCALPHA)
    escuro = fonte.render(mensagem, True, ESCURO)
    figura.blit(escuro, (borda, borda + tamanho // 16))
    pequeno = pygame.transform.smoothscale(figura, (max(1, figura.get_width() // 6), max(1, figura.get_height() // 6)))
    figura = pygame.transform.smoothscale(pequeno, figura.get_size())
    d = max(1.5, tamanho / 26)
    for n in range(12):
        angulo = math.tau * n / 12
        figura.blit(escuro, (borda + d * math.cos(angulo), borda + d * math.sin(angulo)))
    figura.blit(fonte.render(mensagem, True, cor), (borda, borda))
    return figura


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
    luzes: list
    peso: float


class Particulas:
    def __init__(self, faiscas):
        self.faiscas = faiscas
        self.lista = []

    def soltar(self, x, y, quantidade, velocidade, duracao, tamanho, angulos=(0, 360), peso=12):
        """Posição e velocidade em blocos, tamanho em pixels, ângulos em graus."""
        for _ in range(quantidade):
            a = math.radians(random.uniform(*angulos))
            v = random.uniform(0.2, 1) * velocidade
            d = random.uniform(0.5, 1) * duracao
            self.lista.append(Particula(
                x, y, v * math.cos(a), v * math.sin(a), d, d,
                random.uniform(0.5, 1) * tamanho, random.choice(self.faiscas), peso))

    def atualizar(self, dt):
        for p in self.lista:
            p.vida -= dt
            p.vy -= p.peso * dt
            p.x += p.vx * dt
            p.y += p.vy * dt
            if p.y < 0:
                p.y, p.vy = 0, -p.vy * 0.4
        self.lista = [p for p in self.lista if p.vida > 0]

    def desenhar(self, tela, dx, topo):
        for p in self.lista:
            luz = p.luzes[min(len(p.luzes) - 1, int(p.tamanho * p.vida / p.duracao))]
            raio = luz.get_width() / 2
            tela.blit(luz, (p.x * BLOCO + dx - raio, topo - p.y * BLOCO - raio),
                      special_flags=pygame.BLEND_RGB_ADD)


# --------------------------------------------------------------------- jogo

class Jogo:
    def __init__(self, nivel, arte):
        self.nivel = nivel
        self.arte = arte
        self.aberto = True
        self.apertados = set()       # teclas e botões de pulo apertados agora
        self.recorde = 0
        self.tempo = 0.0
        self.inicio = 0              # cenário em que a partida começa
        self.cena = self.cena_antes = 0
        self.troca = 1.0             # de 0 a 1 enquanto um cenário vira o outro
        self.legenda = 0.0           # há quanto tempo o cenário atual apareceu
        self.abrir_menu()

    def abrir_menu(self):
        self.tentativas = self.saltos = 0
        self.nova_tentativa()
        self.estado = "menu"         # menu, jogando, pausado, morto, vitoria

    def nova_tentativa(self):
        self.estado = "jogando"
        self.tentativas += 1
        self.x = self.x_antes = float(self.nivel.inicios[self.inicio])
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
        self.particulas = Particulas(self.arte.faiscas)
        self.mudar_cena(self.inicio)

    def mudar_cena(self, nova):
        if nova != self.cena:
            self.cena_antes, self.cena = self.cena, nova
            self.troca = self.legenda = 0.0

    @property
    def treino(self):
        """Partidas que começam no meio do nível não contam para o recorde."""
        return self.inicio > 0

    @property
    def progresso(self):
        return min(1.0, self.x / self.nivel.fim)

    @property
    def pose(self):
        if not self.no_chao:
            return ("subindo" if self.vy > 0 else "descendo"), 0
        quadro = int(self.passada * QUADROS) % QUADROS
        return ("parado", quadro // 2) if self.estado == "menu" else ("corrida", quadro)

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
            elif evento.key in TECLAS_ESCOLHA and self.estado == "menu":
                self.inicio = (self.inicio + TECLAS_ESCOLHA[evento.key]) % len(self.nivel.inicios)
                self.abrir_menu()
            elif evento.key == pygame.K_r and self.estado in ("jogando", "pausado"):
                self.nova_tentativa()
            elif evento.key == pygame.K_m and self.estado in ("pausado", "vitoria"):
                self.abrir_menu()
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
            self.legenda = 0.0 if self.estado == "menu" else self.legenda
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
        self.troca = min(1.0, self.troca + dt / TROCA)
        self.legenda += dt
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
                self.particulas.soltar(self.cam_x + random.uniform(2, 18), random.uniform(3, 7.5), 40,
                                       8, 1.1, 14, peso=6)

    def avancar(self):
        """Um passo da física. O ritmo fixo deixa o jogo igual em qualquer tela."""
        self.x_antes, self.y_antes = self.x, self.y
        segurando = self.toque or bool(self.apertados)
        self.toque = False
        self.x, self.y, self.vy, self.no_chao, evento = passo(
            self.nivel, self.x, self.y, self.vy, self.no_chao, segurando)

        self.passado.append((self.x, self.y, self.angulo, self.pose))
        self.mudar_cena(bisect_right(self.nivel.inicios, self.x) - 1)

        if evento == "pulou":
            self.saltos += 1
            self.particulas.soltar(self.x + 0.3, self.y, 8, 4, 0.35, 10, (100, 180))
        elif evento == "pousou":
            self.particulas.soltar(self.x + 0.5, self.y + 0.05, 10, 5, 0.35, 10, (10, 170))
        elif evento == "morreu":
            self.morrer()
        elif evento == "venceu":
            self.vencer()

    def morrer(self):
        self.estado = "morto"
        self.x_antes, self.y_antes = self.x, self.y
        porcento = int(self.progresso * 100)
        if porcento > self.recorde and not self.treino:
            self.recorde = porcento
            self.novo_recorde = True
        self.particulas.soltar(self.x + 0.5, self.y + 0.5, 60, 13, 0.8, 18)

    def vencer(self):
        self.estado = "vitoria"
        self.x_antes, self.y_antes = self.x, self.y
        if not self.treino:
            self.recorde = 100
        self.particulas.soltar(self.x + 0.5, self.y + 0.5, 90, 15, 1.2, 18)

    def animar(self, dt):
        if self.no_chao:
            inclinar = 0
            self.passada += 2.7 * dt
            self.rastro += dt
            while self.rastro > 0.03:
                self.rastro -= 0.03
                self.particulas.soltar(self.x + 0.1, self.y + 0.08, 1, 3, 0.45, 9, (40, 150), peso=4)
        else:
            inclinar = max(-26, min(26, 1.4 * self.vy))
        self.angulo += (inclinar - self.angulo) * min(1, 16 * dt)
        self.cam_y += (max(0, self.y - 4.5) - self.cam_y) * min(1, 6 * dt)

    def apoio(self, x, y):
        """Altura da superfície que está embaixo do gato."""
        topos = [l + 1 for c in (math.floor(x + 0.2), math.floor(x + 0.8)) for l in range(math.floor(y + 0.1))
                 if (c, l) in self.nivel.blocos]
        return max(topos, default=0)

    # ---- tela

    def desenhar(self, tela):
        arte = self.arte
        parte = self.acumulador / DT
        x = self.x_antes + (self.x - self.x_antes) * parte
        y = self.y_antes + (self.y - self.y_antes) * parte
        self.cam_x = min(x - GATO_X / BLOCO, self.nivel.fim - 14)
        camera = self.cam_x * BLOCO

        tremor = max(0, 10 * (1 - self.espera / 0.3)) if self.estado == "morto" else 0
        dx = round(-camera + random.uniform(-tremor, tremor))
        topo = round(CHAO_Y + self.cam_y * BLOCO + random.uniform(-tremor, tremor))
        centro = ((x + 0.5) * BLOCO + dx, topo - (y + 0.5) * BLOCO)

        cenas = len(arte.cenarios.palcos)
        atual, anterior = self.cena % cenas, self.cena_antes % cenas
        arte.cenarios.desenhar(tela, atual, anterior, self.troca, self.tempo, camera, topo, centro)
        if self.estado in ("jogando", "morto"):
            lugar = (self.nivel.inicios[self.inicio] + 9) * BLOCO + dx
            if -400 < lugar < LARGURA + 400:
                arte.texto(tela, f"Tentativa {self.tentativas}", 84, (lugar, topo - 330))
        if self.estado in ("jogando", "pausado"):
            self.desenhar_ecos(tela, parte, dx, topo)
        arte.pecas.desenhar(tela, dx, topo)
        fim = (self.nivel.fim + 0.5) * BLOCO + dx
        if fim < LARGURA + 150:
            tela.blit(arte.portal, arte.portal.get_rect(midbottom=(fim, topo + 42)))

        if self.estado in ("morto", "vitoria"):
            if self.espera < 0.35:
                raio = 40 + 420 * self.espera
                pygame.draw.circle(tela, BRANCO, centro, raio, max(1, round(14 - 38 * self.espera)))
        else:
            base = self.apoio(x, y)
            arte.contato.desenhar(tela, centro[0], topo - base * BLOCO, max(0, y - base))
            arte.gato.desenhar(tela, centro, self.pose, self.angulo)
        self.particulas.desenhar(tela, dx, topo)

        tons = zip(arte.cenarios.palcos[anterior].tom_chao, arte.cenarios.palcos[atual].tom_chao)
        arte.chao.desenhar(tela, topo, camera, [round(a + (b - a) * self.troca) for a, b in tons])
        arte.brilho.aplicar(tela)
        self.desenhar_avisos(tela)

    def desenhar_ecos(self, tela, parte, dx, topo):
        """Cópias coloridas do gato, onde ele estava há alguns instantes."""
        for n, atraso in enumerate(ECOS):
            if len(self.passado) < atraso + 2:
                continue
            x0, y0, _, _ = self.passado[-2 - atraso]
            x1, y1, angulo, pose = self.passado[-1 - atraso]
            x, y = x0 + (x1 - x0) * parte, y0 + (y1 - y0) * parte
            centro = ((x + 0.5) * BLOCO + dx, topo - (y + 0.5) * BLOCO)
            self.arte.gato.desenhar_eco(tela, n, centro, pose, angulo)

    def desenhar_avisos(self, tela):
        texto = self.arte.texto
        meio = LARGURA // 2
        nome = f"{self.cena + 1}. {CENARIOS[self.cena % len(CENARIOS)].nome}"
        if self.estado == "menu":
            tela.blit(self.arte.titulo, self.arte.titulo.get_rect(center=(meio, 150)))
            if self.tempo % 1.2 < 0.85:
                texto(tela, "Aperte ESPAÇO para começar", 54, (meio, 290))
            texto(tela, nome, 50, (meio, 612), AMARELO)
            for lado in (-1, 1):
                x = meio + 330 * lado
                pontos = [(x + 16 * lado, 612), (x - 8 * lado, 594), (x - 8 * lado, 630)]
                pygame.draw.polygon(tela, ESCURO, [(px, py + 3) for px, py in pontos])
                pygame.draw.polygon(tela, BRANCO, pontos)
            texto(tela, "Setas: escolher o cenário     Espaço ou clique: pular     Esc: pausar", 32, (meio, 672))
            return

        self.desenhar_barra(tela, pygame.Rect(meio - 260, 20, 520, 16))
        if self.legenda < LEGENDA and self.estado == "jogando":
            forca = min(1, self.legenda / 0.3, (LEGENDA - self.legenda) / 0.6)
            texto(tela, nome, 46, (meio, 640), forca=forca)

        if self.estado == "morto" and self.novo_recorde:
            texto(tela, f"Novo recorde: {self.recorde}%", 90, (meio, 180), AMARELO)
        elif self.estado == "pausado":
            self.escurecer(tela)
            texto(tela, "PAUSADO", 130, (meio, 250))
            texto(tela, f"Tentativa {self.tentativas}     Recorde: {self.recorde}%", 44, (meio, 340), AMARELO)
            texto(tela, "Espaço: continuar     R: recomeçar     M: menu     Q: sair", 38, (meio, 420))
        elif self.estado == "vitoria":
            self.escurecer(tela, min(1, self.espera / 0.6))
            texto(tela, "TREINO COMPLETO!" if self.treino else "NÍVEL COMPLETO!", 140, (meio, 230), AMARELO)
            texto(tela, f"Tentativas: {self.tentativas}     Saltos: {self.saltos}", 56, (meio, 340))
            if self.espera >= ESPERA_VITORIA:
                texto(tela, "Espaço: jogar de novo     M: menu     Esc: sair", 38, (meio, 420))

    def desenhar_barra(self, tela, barra):
        """Barra de progresso, com uma marca no começo de cada cenário."""
        pygame.draw.rect(tela, ESCURO, barra.inflate(8, 8), border_radius=12)
        pygame.draw.rect(tela, (44, 38, 78), barra, border_radius=8)
        cheia = pygame.Rect(barra.x, barra.y, round(barra.w * self.progresso), barra.h)
        if cheia.w > 3:
            pygame.draw.rect(tela, (240, 176, 40), cheia, border_radius=8)
            pygame.draw.rect(tela, AMARELO, (cheia.x, cheia.y, cheia.w, 9), border_radius=8)
            pygame.draw.rect(tela, (255, 250, 214), (cheia.x + 4, cheia.y + 3, max(0, cheia.w - 8), 2))
        for inicio in self.nivel.inicios[1:]:
            x = barra.x + round(barra.w * inicio / self.nivel.fim)
            pygame.draw.line(tela, ESCURO, (x, barra.y), (x, barra.bottom - 1))
        self.arte.texto(tela, f"{int(self.progresso * 100)}%", 34, (barra.right + 44, barra.centery + 1))
        if self.treino:
            self.arte.texto(tela, "Treino", 34, (barra.x - 60, barra.centery + 1))

    def escurecer(self, tela, quanto=1.0):
        self.arte.veu.set_alpha(round(165 * quanto))
        tela.blit(self.arte.veu, (0, 0))


# --------------------------------------------------------------- programa

def tela_de_abertura(tela):
    """Devolve a função que desenha a barra enquanto as imagens são criadas."""
    ultima = 0.0

    def avisar(parte):
        nonlocal ultima
        if parte < 1 and perf_counter() - ultima < 0.04:
            return
        ultima = perf_counter()
        for evento in pygame.event.get():
            if evento.type == pygame.QUIT:
                raise SystemExit
        tela.fill((16, 9, 38))
        texto = escrever("Desenhando os cenários...", 46, BRANCO)
        tela.blit(texto, texto.get_rect(center=(LARGURA // 2, ALTURA // 2 - 50)))
        barra = pygame.Rect(LARGURA // 2 - 260, ALTURA // 2 + 10, 520, 14)
        pygame.draw.rect(tela, (58, 44, 104), barra, border_radius=7)
        pygame.draw.rect(tela, (255, 60, 200), (*barra.topleft, max(14, barra.w * parte), barra.h), border_radius=7)
        pygame.display.flip()

    avisar(0)
    return avisar


def main():
    pygame.init()
    pygame.display.set_caption("Pulo Neon")
    tela = pygame.display.set_mode((LARGURA, ALTURA), pygame.SCALED | pygame.RESIZABLE, vsync=1)
    nivel = Nivel(SECOES)
    jogo = Jogo(nivel, Arte(nivel, tela_de_abertura(tela)))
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
