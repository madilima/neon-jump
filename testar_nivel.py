"""Confere se o nível tem solução, começando de cada seção, e mostra os saltos mais difíceis.

Uso:  .venv/bin/python testar_nivel.py
"""

from bisect import bisect_right

from fisica import DT, VELOCIDADE, Nivel, passo
from nivel import SECOES

INICIO = (0.0, 0.0, True)      # y, vy, no_chao


def resolver(nivel, secao=0):
    """Explora todas as jogadas possíveis, passo a passo, a partir do começo da seção.

    Devolve (lista de True/False por passo, janelas) ou (None, x alcançado).
    """
    camadas = [{INICIO: None}]
    x = partida = float(nivel.inicios[secao])
    venceu = False
    while not venceu:
        proxima, ligacoes = {}, {}
        for estado in camadas[-1]:
            opcoes = [None, None]
            for pular in ((False, True) if estado[2] else (False,)):
                nx, y, vy, chao, evento = passo(nivel, x, *estado, pular)
                if evento == "morreu":
                    continue
                venceu = venceu or evento == "venceu"
                novo = (round(y, 6), round(vy, 6), chao)
                opcoes[pular] = novo
                proxima[novo] = None
            ligacoes[estado] = opcoes
        camadas[-1] = ligacoes
        if not proxima:
            return None, x
        camadas.append(proxima)
        x = nx

    # De trás para a frente: quais estados ainda conseguem chegar ao fim?
    vivos = [set() for _ in camadas]
    vivos[-1] = set(camadas[-1])
    for t in range(len(camadas) - 2, -1, -1):
        vivos[t] = {e for e, ops in camadas[t].items()
                    if any(o in vivos[t + 1] for o in ops if o)}

    # Pula só quando é preciso, no meio da janela de tempo disponível
    jogadas, janelas = [], []
    estado, t = INICIO, 0
    while t < len(camadas) - 1:
        caminho, bons = [], []
        e, k = estado, t
        while k < len(camadas) - 1:
            caminho.append(e)
            parado, pulando = camadas[k][e]
            if pulando in vivos[k + 1]:
                bons = bons + [k] if bons and bons[-1] == k - 1 else [k]
            if parado not in vivos[k + 1]:
                break
            e, k = parado, k + 1
        else:
            jogadas += [False] * (k - t)
            break
        salto = bons[len(bons) // 2]
        janelas.append((len(bons) * DT * 1000, partida + salto * DT * VELOCIDADE))
        jogadas += [False] * (salto - t) + [True]
        estado = camadas[salto][caminho[salto - t]][1]
        t = salto + 1
    return jogadas, janelas


def main():
    nivel = Nivel(SECOES)

    def local(x):
        s = bisect_right(nivel.inicios, x)
        return f"seção {s}, coluna {int(x) - nivel.inicios[s - 1]}"

    jogadas, resultado = resolver(nivel)
    if jogadas is None:
        raise SystemExit(f"IMPOSSÍVEL: ninguém passa de {local(resultado)}.")
    for secao in range(1, len(SECOES)):
        chegou, limite = resolver(nivel, secao)
        if chegou is None:
            raise SystemExit(f"IMPOSSÍVEL começando da seção {secao + 1}: ninguém passa de {local(limite)}.")
    print(f"Dá para completar: {nivel.fim} blocos, {len(jogadas) * DT:.0f} s, "
          f"{len(resultado)} saltos necessários.")
    print(f"Também dá para começar de qualquer uma das {len(SECOES)} seções.")
    print("Saltos mais apertados (tempo que o jogador tem para acertar):")
    for ms, x in sorted(resultado)[:8]:
        print(f"  {ms:4.0f} ms  {local(x)}")


if __name__ == "__main__":
    main()
