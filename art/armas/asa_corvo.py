#!/usr/bin/python3
"""Asa do Corvo (concept docs/concept/armas2/escolhidas/esp_machadinha.png): cabeça de corvo em aço escuro com o bico para
TRÁS (direita) e a lâmina de penas de aço em leque à ESQUERDA, com luz violeta fina entre elas.
Desenhada pena a pena (extrair do concept fundia as penas numa mancha). Escreve asa_corvo_{frente,costas}.png.

Sugerido ao gerador:  W 38   H 61   eixo 22.5 (cabo de 6 px)  punho 45 (linha)   ponta 13.8 (modelo, razão 17.7/58.5)
Partes em `forma()`: meia espessura sugerida em FORMATO["esp"]."""
from pathlib import Path
import numpy as np
from PIL import Image

P = Path(__file__).parent
FORMATO = dict(W=38, H=61, eixo=22.5, punho=45, ponta=13.8,
               esp={"v": .7, "f": 1.0, "o": 2.8, "k": 1.8, "c": 1.6, "l": 2.1})   # violeta, pena, cabeça, bico, cabo, couro

h = lambda s: [tuple(int(c[i:i + 2], 16) for i in (0, 2, 4)) for c in s.split()]
ACO = h("1f222c 323744 454c5c 596174 737c90 959eb0")     # penas: 0 contorno .. 5 quina acesa
FERRO = h("191b23 2a2e39 3b404e 4e5566 687084 8b94a8")   # cabeça, um degrau abaixo das penas: separa as duas
LUZ = h("4f3690 7f55d6 b48cff ecd9ff")
MADEIRA = h("321f0f 482f19 5f4023 785533")
COURO = h("231b19 362b27 4c3d35 655245")

W, H = FORMATO["W"], FORMATO["H"]

# penas do leque, de baixo para cima na pintura (a de cima cobre a de baixo): raiz, ponta, meia largura
PENAS = [((21, 13), (12.5, 30.5), 2.2),
         ((20, 12), (5.8, 28), 2.2),
         ((20, 11), (1.5, 22.8), 2.2),
         ((19, 11), (.2, 16), 2.2),
         ((19, 10), (.4, 9), 2.2),
         ((19, 9), (2.2, 3), 2.2),
         ((20, 8), (8.5, .2), 2.0)]


def _dist(x, y, a, b):
    """t ao longo do eixo (0..1) e distância com sinal (negativa = lado de cima)"""
    ax, ay = a; dx, dy = b[0] - ax, b[1] - ay
    n = (dx * dx + dy * dy) ** .5
    t = ((x - ax) * dx + (y - ay) * dy) / (n * n)
    s = ((x - ax) * dy - (y - ay) * dx) / n               # eixo aponta para a esquerda: s > 0 é o lado de cima
    return t, -s


def forma():
    """(partes, cores): partes para a espessura, cores RGB por pixel"""
    G = np.full((H, W), ".")
    C = np.zeros((H, W, 3), np.uint8)

    def poe(x, y, k, c):
        if 0 <= x < W and 0 <= y < H: G[y, x], C[y, x] = k, c

    def faixa(linhas, k, c):
        for y, a, b in linhas:
            for x in range(a, b + 1): poe(x, y, k, c)

    # ---- penas: cada uma com quina acesa em cima, corpo, sombra embaixo; ponta afilada
    dono = np.full((H, W), -1)
    T, S = np.zeros((H, W)), np.zeros((H, W))
    for n, (a, b, meia) in enumerate(PENAS):
        for y in range(H):
            for x in range(W):
                t, s = _dist(x, y, a, b)
                if not 0 <= t <= 1.0: continue
                larg = meia if t < .76 else meia * (.68 if t < .9 else .4)     # ponta em degraus, como blocos
                if abs(s) <= larg: dono[y, x], T[y, x], S[y, x] = n, t, s / larg
    for y in range(H):
        for x in range(W):
            n = dono[y, x]
            if n < 0: continue
            s, t = S[y, x], T[y, x]
            tom = 4 if s < -.3 else 3 if s < .35 else 2
            viz = lambda dx, dy: dono[y + dy, x + dx] if 0 <= y + dy < H and 0 <= x + dx < W else -1
            if viz(0, 1) > n or viz(1, 0) > n or viz(0, -1) > n: tom = 0 if t > .35 else 1     # fresta sob a pena de cima
            elif viz(0, 1) == -1 and t > .3: tom = 1
            elif viz(0, -1) == -1 and t > .3: tom = 4
            if t > .86 and tom >= 3: tom = min(5, tom + 1)
            if t < .3: tom = max(1, tom - 1)
            poe(x, y, "f", ACO[tom])
    # rêmiges curtas sobrepostas na raiz (a "ombreira" da asa)
    faixa([(6, 17, 19), (7, 15, 19), (8, 14, 19), (9, 16, 19), (10, 13, 19), (11, 15, 19), (12, 14, 19), (13, 17, 19), (14, 18, 19)], "f", ACO[2])
    for x, y, q in ((15, 7, 5), (13, 10, 5), (14, 12, 4)):                                       # três penas pequenas
        for i in range(q):
            poe(x + i, y + i // 3, "f", ACO[4]); poe(x + i, y + 1 + i // 3, "f", ACO[1])
    # ---- luz violeta: um fio reto de 1 px em cada pena, rente à fresta de baixo, do meio até antes da ponta
    for n, (a, b, meia) in enumerate(PENAS[:6]):
        d = np.subtract(b, a)
        baixo = np.array((d[1], -d[0])) / np.hypot(*d)          # normal que aponta para o lado de baixo da pena
        ini = np.add(a, d * .42) + baixo * .7
        d = d * (.80 - .42)
        passos = int(np.ceil(np.abs(d).max()))
        for q in range(passos + 1):
            f = q / passos
            x, y = (int(v) for v in np.floor(ini + d * f + .5))
            if 0 <= x < W and 0 <= y < H and G[y, x] == "f":
                poe(x, y, "v", LUZ[3] if q == passos // 2 else LUZ[2] if .25 < f < .75 else LUZ[1] if f < .9 else LUZ[0])

    # ---- cabo: madeira com curva que foge para o lado do fio embaixo
    def eixo_em(y):
        return 23 if y < 31 else 24 if y < 37 else 23 if y < 46 else 22 if y < 51 else 21 if y < 55 else 20 if y < 58 else 19
    for y in range(0, H):
        e = eixo_em(y)
        for x, t in zip(range(e - 3, e + 3), (3, 3, 2, 2, 1, 0)):
            poe(x, y, "c", MADEIRA[t])
        for dx, a, b, t in ((-1, 2, 6, 1), (0, 24, 29, 3), (-2, 27, 31, 1), (1, 26, 28, 0), (-1, 56, 59, 1)):
            if a <= y <= b: poe(e + dx, y, "c", MADEIRA[t])
    for x in (16, 17): poe(x, H - 1, ".", (0, 0, 0))
    # couro: cinco voltas inclinadas e desencontradas
    for n, y0 in enumerate((32, 36, 40, 44, 48)):
        e = eixo_em(y0 + 2)
        for x in range(e - 4, e + 4):
            d = x - (e - 4)
            y = y0 + (d // 4 if n % 2 == 0 else (7 - d) // 4)
            for k, t in enumerate((3, 2, 1) if x % 5 else (2, 1, 0)):       # sobra uma linha de madeira entre as voltas
                poe(x, y + k, "l", COURO[max(0, t - (d >= 6))])

    # ---- cabeça do corvo: bloco no olho do machado, crista, bico em gancho e gola de penas em ponta
    cab = [(3, 19, 28), (4, 19, 28), (5, 19, 29), (6, 19, 29), (7, 19, 29), (8, 19, 29), (9, 19, 29), (10, 19, 29),
           (11, 19, 29), (12, 19, 28), (13, 19, 28), (14, 19, 28), (15, 20, 27), (16, 20, 27), (17, 20, 27), (18, 20, 27),
           (19, 20, 27), (20, 21, 26), (21, 21, 26), (22, 23, 25), (23, 23, 25), (24, 24, 24)]
    faixa(cab, "o", FERRO[2])
    for y, a, b in cab:
        poe(a, y, "o", FERRO[3]); poe(b, y, "o", FERRO[1])
    faixa([(3, 19, 28)], "o", FERRO[4])
    faixa([(4, 20, 26)], "o", FERRO[3])
    # sobrancelha pesada sobre o olho
    faixa([(5, 21, 29)], "o", FERRO[4]); faixa([(6, 21, 29)], "o", FERRO[1]); faixa([(5, 20, 20), (4, 27, 29)], "o", FERRO[5])
    faixa([(7, 24, 28), (8, 24, 28)], "o", FERRO[0])
    for x, y, c in ((25, 7, LUZ[2]), (26, 7, LUZ[3]), (25, 8, LUZ[1]), (26, 8, LUZ[2])): poe(x, y, "v", c)
    # placa da face e penas da nuca descendo em V
    for x, y in ((23, 7), (23, 8), (23, 9), (24, 10), (25, 11), (26, 11), (27, 11)): poe(x, y, "o", FERRO[4])
    for x, y in ((22, 8), (22, 9), (22, 10), (23, 11), (24, 12), (25, 13), (26, 13), (27, 13), (28, 12)): poe(x, y, "o", FERRO[0])
    faixa([(10, 19, 20), (11, 20, 21), (12, 21, 22), (13, 22, 23)], "o", FERRO[0])
    faixa([(9, 19, 20), (10, 21, 21), (11, 22, 22)], "o", FERRO[3])
    # gola: três penas pontudas penduradas
    for x0, y0, y1 in ((21, 13, 19), (24, 15, 22), (26, 14, 18)):
        for y in range(y0, y1 + 1):
            poe(x0, y, "o", FERRO[4] if y < y0 + 4 else FERRO[3]); poe(x0 + 1, y, "o", FERRO[1])
    faixa([(14, 23, 23), (15, 23, 23), (16, 23, 23)], "o", FERRO[0])
    # bico: mandíbula de cima longa com gancho, a de baixo curta, boca escura entre as duas
    faixa([(6, 30, 32), (7, 30, 34), (8, 30, 36), (9, 30, 37)], "k", FERRO[3])
    faixa([(6, 30, 32), (7, 33, 34), (8, 35, 36)], "k", FERRO[5])
    faixa([(9, 33, 37), (10, 35, 37), (11, 36, 37), (12, 36, 36)], "k", FERRO[2])
    faixa([(10, 30, 34)], "k", FERRO[0])
    faixa([(11, 30, 33)], "k", FERRO[4]); faixa([(12, 30, 31)], "k", FERRO[2])
    for x, y in ((31, 8), (32, 8)): poe(x, y, "k", FERRO[0])      # narina
    return G, C


def pinta():
    G, C = forma()
    O = np.zeros((H, W, 4), np.uint8)
    m = G != "."
    O[m] = np.concatenate([C[m], np.full((m.sum(), 1), 255)], 1)
    viz = np.pad(m, 1)
    so = m & ~(viz[:-2, 1:-1] | viz[2:, 1:-1] | viz[1:-1, :-2] | viz[1:-1, 2:])
    O[so] = 0
    Image.fromarray(O).save(P / "asa_corvo_frente.png"); Image.fromarray(O[:, ::-1]).save(P / "asa_corvo_costas.png")
    print("cores", len({tuple(c) for c in O[O[..., 3] > 0]}), "soltos", int(so.sum()), "caixa", Image.fromarray(O).getbbox())


if __name__ == "__main__":
    pinta()
