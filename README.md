# Pulo Neon

Jogo de reflexos feito em Python com Pygame. Um gato neon corre sozinho por vinte cenários alucinógenos e você só decide a hora de pular.

> **Atenção:** o jogo é rápido e muito colorido. As cores do fundo mudam devagar, mas quem tem epilepsia fotossensível deve evitar jogar.

## Como jogar

```bash
sh jogar.sh
```

Na primeira vez, o script instala o Pygame e o numpy dentro da própria pasta, em `.venv`. Testado no macOS com Python 3.9.

| Comando | Ação |
|---|---|
| Espaço, seta para cima, W ou clique | Pular (segure para pular de novo ao pousar) |
| Setas para os lados | No menu, escolher em qual cenário começar |
| Esc | Pausar |
| R | Recomeçar |
| M | Voltar ao menu, na pausa ou no fim |

Quando a partida começa no meio do nível ela é um treino e não conta para o recorde.

## Como mudar o nível

O nível é um desenho em texto dentro de `nivel.py`: `#` é bloco, `^` é espinho e `.` é vazio.
Depois de editar, confira se ainda dá para chegar ao fim:

```bash
.venv/bin/python testar_nivel.py
```

O teste também mostra quais são os saltos mais difíceis.

## Como mudar os cenários

A tabela `CENARIOS`, em `arte/cenarios.py`, tem um cenário para cada seção do nível: o céu e suas cores, o sol, as paisagens do fundo, o enfeite, as partículas do ar e o material dos blocos.

Todas as imagens são criadas pelo próprio código quando o jogo abre, sem nenhum arquivo de imagem.

## Arquivos

- `jogo.py`: tela, comandos, partículas e tentativas
- `fisica.py`: movimento, salto e colisões
- `nivel.py`: o desenho do nível
- `testar_nivel.py`: verifica se o nível é possível
- `arte/cenarios.py`: a tabela dos vinte cenários e como eles são montados
- `arte/fundos.py`: os céus que fluem
- `arte/relevos.py`: montanhas, cidades, corais e outras paisagens
- `arte/enfeites.py`: as vinte figuras em 3D
- `arte/gato.py`: o gato e suas poses
- `arte/pecas.py`: blocos, espinhos, sombras, reflexo do chão e brilho
- `arte/escultura.py`: o escultor 3D, com luz, sombra e contraluz
- `arte/textura.py`: ruído, borrão e cores
