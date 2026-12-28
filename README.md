# Pulo Neon

Jogo de reflexos feito em Python com Pygame. Um gato neon corre sozinho por dez cenários alucinógenos e você só decide a hora de pular.

> **Atenção:** o jogo é rápido e muito colorido. As cores do fundo mudam devagar, mas quem tem epilepsia fotossensível deve evitar jogar.

## Como jogar

```bash
sh jogar.sh
```

Na primeira vez, o script instala o Pygame dentro da própria pasta, em `.venv`. Testado no macOS com Python 3.9.

| Comando | Ação |
|---|---|
| Espaço, seta para cima, W ou clique | Pular (segure para pular de novo ao pousar) |
| Esc | Pausar |
| R | Recomeçar |

## Como mudar o nível

O nível é um desenho em texto dentro de `nivel.py`: `#` é bloco, `^` é espinho e `.` é vazio.
Depois de editar, confira se ainda dá para chegar ao fim:

```bash
.venv/bin/python testar_nivel.py
```

O teste também mostra quais são os saltos mais difíceis.

## Como mudar os cenários

A lista `CENARIOS`, em `cenarios.py`, tem uma linha para cada seção do nível: o desenho do fundo, as quatro cores, a velocidade e o enfeite que passa atrás.

## Arquivos

- `jogo.py`: tela, comandos, partículas e tentativas
- `gato.py`: o desenho e a animação do gato
- `cenarios.py`: os cenários e seus enfeites
- `neon.py`: o efeito de contorno aceso, usado pelo gato e pelos enfeites
- `fisica.py`: movimento, salto e colisões
- `nivel.py`: o desenho do nível
- `testar_nivel.py`: verifica se o nível é possível
