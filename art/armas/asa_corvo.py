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

# seis penas retas, de baixo para cima na pintura (a de cima cobre a de baixo): raiz, ponta, meia largura
PENAS = [((21, 15), (13.5, 30), 2.2),
         ((21, 14), (6, 28), 2.3),
         ((21, 13), (1.5, 22), 2.3),
         ((21, 13), (.5, 13), 2.3),
         ((21, 11), (2, 6), 2.3),
         ((21, 9), (9, 1), 2.2)]


def _dist(x, y, a, b):
    """px ao longo do eixo, px que faltam para o fim e distância com sinal (positiva = lado de baixo)"""
    d = np.subtract(b, a)
    L = np.hypot(*d)
    u = d / L
    baixo = np.array((u[1], -u[0]))
    p = np.subtract((x, y), a)
    t = p @ u
    return t, L - t, p @ baixo


def _reta(p, q):
    """linha de 1 px sem falhas (Bresenham)"""
    (x, y), (x1, y1) = p, q
    dx, dy = abs(x1 - x), -abs(y1 - y)
    sx, sy, e = 1 if x < x1 else -1, 1 if y < y1 else -1, dx + dy
    while True:
        yield x, y
        if (x, y) == (x1, y1): return
        e2 = 2 * e
        if e2 >= dy: e += dy; x += sx
        if e2 <= dx: e += dx; y += sy


def forma():
    """(partes, cores): partes para a espessura, cores RGB por pixel"""
    G = np.full((H, W), ".")
    C = np.zeros((H, W, 3), np.uint8)

    def poe(x, y, k, c):
        if 0 <= x < W and 0 <= y < H: G[y, x], C[y, x] = k, c

    def faixa(linhas, k, c):
        for y, a, b in linhas:
            for x in range(a, b + 1): poe(x, y, k, c)

    # ---- penas: barras retas de ponta quadrada (o lado de cima 2 px mais longo), contorno escuro e duas faces
    dono = np.full((H, W), -1)
    S = np.zeros((H, W))
    for n, (a, b, meia) in enumerate(PENAS):
        for y in range(H):
            for x in range(W):
                t, falta, s = _dist(x, y, a, b)
                if t >= 0 and abs(s) <= meia and falta >= (2 if s > .3 else 0): dono[y, x], S[y, x] = n, s
    viz = lambda x, y: dono[y, x] if 0 <= y < H and 0 <= x < W else -1
    for y in range(H):
        for x in range(W):
            n = dono[y, x]
            if n < 0: continue
            if any(viz(x + i, y + j) > n for i, j in ((1, 0), (-1, 0), (0, 1), (0, -1))): tom = 0   # junta com a de cima
            elif viz(x, y + 1) == -1 or viz(x + 1, y) == -1 and x < 19: tom = 1
            elif viz(x, y - 1) == -1 or viz(x - 1, y) == -1: tom = 5
            else: tom = 4 if S[y, x] < 0 else 2
            poe(x, y, "f", ACO[tom])
    # coberteiras: três penas curtas por cima da raiz, a segunda camada da asa
    for x0, x1, y in ((16, 19, 7), (14, 19, 11), (16, 19, 15)):
        faixa([(y - 1, x0 + 2, x1)], "f", ACO[5]); faixa([(y, x0, x1), (y + 1, x0, x1)], "f", ACO[3])
        faixa([(y + 2, x0, x1)], "f", ACO[0]); poe(x0, y - 1, "f", ACO[0]); poe(x0 + 1, y - 1, "f", ACO[0])
    # ---- luz violeta: um fio contínuo de 1 px no meio de cada pena, da borda das coberteiras até antes da ponta
    for n, (a, b, _) in enumerate(PENAS):
        d = np.subtract(b, a)
        p, q = (tuple(int(v) for v in np.floor(np.add(a, d * f) + .5)) for f in (.25, .78))
        for x, y in _reta(p, q):
            if dono[y, x] == n and x < 17 and C[y, x].tolist() != list(ACO[0]): poe(x, y, "v", LUZ[2])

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
    # couro: tiras inclinadas e paralelas, 1 px além do cabo, 3 tons; arremate reto nas duas pontas
    for y in range(32, 53):
        e = eixo_em(y)
        for x in range(e - 4, e + 4):
            fase = (y - 32 + (x - e + 4) // 2) % 5
            tom = 3 if fase == 0 else 0 if fase == 4 else 2
            if y in (32, 51): tom = 3
            if y == 52: tom = 0
            poe(x, y, "l", COURO[tom])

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
