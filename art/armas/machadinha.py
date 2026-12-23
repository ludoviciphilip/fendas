#!/usr/bin/python3
"""Machadinha comum (concept docs/concept/armas2/escolhidas/tipo_machadinha.png) em pixels, nos sete materiais.
Lâmina barbada, fio à ESQUERDA. Escreve machadinha_<material>_{frente,costas}.png; rodar de novo desfaz retoques à mão."""
from pathlib import Path
import numpy as np
from PIL import Image
from materiais import M, h
from machado import MADEIRA

P = Path(__file__).parent
COURO = h("36241c 4a3126 5e3f2f 76523c")   # mais pardo que o do machado, como no concept
# W, H, coluna do eixo, linha do punho, punho->topo em unidades do modelo (razão do machado: 17.7 / 58.5), meia espessura
# partes: f fio, b lâmina, g pescoço, o olho (bloco), n nuca, c cabo, l couro, p pé do cabo
FORMATO = dict(W=26, H=52, eixo=17, punho=38, ponta=11.6,
               esp={"f": .6, "b": 1.1, "g": 1.4, "o": 2.8, "n": 2.0, "c": 1.6, "l": 2.1, "p": 1.8})


def forma():
    """devolve (partes, tons); tom é índice na rampa do material da parte"""
    W, H = FORMATO["W"], FORMATO["H"]
    G = [["."] * W for _ in range(H)]
    T = np.zeros((H, W), int)

    def cx(y0, y1, x0, x1, k, t):
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                G[y][x], T[y, x] = k, t

    # cabo (tons 0..3): luz à esquerda, veios em traços longos; topo aparece acima do olho
    for y in range(45):
        for x, t in zip(range(15, 20), (3, 2, 2, 1, 0)):
            G[y][x], T[y, x] = "c", t
    for x, y0, y1, t in ((16, 13, 18, 3), (17, 16, 23, 1), (18, 11, 15, 2), (16, 22, 24, 1), (18, 20, 24, 0), (17, 11, 12, 3)):
        cx(y0, y1, x, x, "c", t)
    cx(0, 0, 15, 19, "c", 3)

    # pé: entorta para o lado do fio, com o bico para a frente
    for y, a, b in ((45, 15, 19), (46, 15, 19), (47, 14, 18), (48, 14, 18), (49, 12, 18), (50, 12, 17), (51, 13, 16)):
        cx(y, y, a, b, "p", 2)
        T[y, a], T[y, b], T[y, b - 1] = 3, 0, 1
    cx(51, 51, 13, 15, "p", 1); T[51, 16] = 0

    # couro: faixas largas em diagonal, cada uma para um lado, a de baixo passando por cima (cruzam); bordas retas
    cx(25, 44, 14, 20, "l", 0)
    for n, y0 in enumerate((24, 28, 32, 36, 40)):
        for x in range(14, 21):
            y = y0 + ((x - 14) if n % 2 == 0 else (20 - x)) // 3
            for k, t in enumerate((3, 2, 2, 0)):
                if 25 <= y + k <= 44: G[y + k][x], T[y + k, x] = "l", t
    cx(44, 44, 14, 20, "l", 0)

    # lâmina barbada: (linha, primeira coluna, última)
    lam = [(2, 1, 8), (3, 0, 8), (4, 0, 11), (5, 0, 11), (6, 0, 11), (7, 0, 11), (8, 0, 11), (9, 0, 11), (10, 0, 11),
           (11, 0, 11), (12, 0, 10),
           (13, 0, 9), (14, 0, 7), (15, 1, 7), (16, 1, 6), (17, 1, 6), (18, 2, 6), (19, 3, 6),
           (20, 3, 6), (21, 4, 6), (22, 5, 6), (23, 6, 6)]
    for y, a, b in lam:
        cx(y, y, a, b, "b", 2)
        cx(y, y, a, min(b, a + 2), "f", 4)
        T[y, a] = 5 if y < 12 else 4
    cx(4, 10, 9, 11, "g", 2)
    # planos de luz e manchas em bloco, como no concept
    for y0, y1, x0, x1, t in ((3, 5, 3, 8, 3), (4, 5, 9, 11, 3), (8, 10, 5, 8, 1), (9, 10, 9, 11, 1), (6, 7, 6, 7, 3),
                              (11, 13, 3, 4, 3), (12, 14, 6, 7, 1), (16, 18, 4, 5, 1), (12, 13, 8, 9, 3), (19, 20, 4, 4, 3), (6, 8, 3, 4, 1), (15, 16, 3, 4, 3), (7, 8, 8, 8, 3), (3, 3, 5, 6, 4)):
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                if G[y][x] in "bg": T[y, x] = t
    for y, x0, x1 in ((2, 1, 8), (3, 2, 8), (4, 9, 11)):   # quina de cima acesa
        for x in range(x0, x1 + 1): T[y, x] = 4 if y == 2 or x >= 9 else T[y, x]
    for y, x in ((10, 1), (11, 1), (11, 2), (13, 1)): T[y, x] = 5 if y < 12 else 4
    for y in range(12, 24):                                # borda de trás da barba na sombra
        x = max(x for x in range(W) if G[y][x] in "fb")
        T[y, x] = 1
    T[23, 6] = 3; T[11, 11] = T[12, 10] = T[13, 9] = 1
    # desgaste: poucas covas em grupo, sombra em cima e a beirada de baixo pegando luz
    for y, x, n in ((6, 4, 2), (9, 6, 3), (14, 4, 2), (4, 7, 2), (18, 3, 2)):
        for i in range(n): T[y, x + i], T[y + 1, x + i] = 1, 3
        T[y - 1, x] = 1

    # bloco do olho e nuca
    cx(1, 10, 12, 22, "o", 2)
    cx(1, 1, 12, 22, "o", 4); cx(2, 9, 12, 12, "o", 3); cx(10, 10, 12, 22, "o", 0); cx(2, 9, 22, 22, "o", 1)
    cx(2, 4, 13, 16, "o", 3); cx(5, 7, 17, 19, "o", 1); cx(7, 9, 13, 14, "o", 1); cx(2, 3, 19, 21, "o", 3)
    cx(3, 8, 23, 25, "n", 2); cx(3, 3, 23, 25, "n", 4); cx(8, 8, 23, 25, "n", 0); cx(4, 7, 25, 25, "n", 1); cx(4, 5, 23, 24, "n", 3)
    for y, x in ((4, 20), (8, 15), (7, 21)):                # desgaste no bloco
        T[y, x] = T[y, x + 1] = 1; T[y + 1, x] = 3
    cx(2, 9, 11, 11, "g", 0)                               # junta entre a lâmina e o olho
    G[2][11] = G[9][11] = "g"
    return G, T


def metal(nome):
    """seis tons, do escuro ao brilho"""
    if nome == "ferro":
        return h("505357 6c6f73 85888b 9ea2a5 bcc2c5 dde3e4")
    lam = M[nome][0]
    brilho = h("a596a0")[0] if nome == "netherite" else tuple(min(255, c + 22) for c in lam[-1])
    return [*lam, brilho]


def pinta(nome):
    G, T = forma()
    H, W = T.shape
    O = np.zeros((H, W, 4), np.uint8)
    rampas = {"c": MADEIRA, "p": MADEIRA, "l": COURO}
    aco = metal(nome)
    for y in range(H):
        for x in range(W):
            k = G[y][x]
            if k == ".": continue
            c = rampas.get(k, aco)[T[y, x]]
            if nome == "cobre" and k in "bon" and (y, x) in AZINHAVRE:
                c = (74, 140, 116) if AZINHAVRE[y, x] else (98, 166, 138)
            O[y, x] = [*c, 255]
    Image.fromarray(O).save(P / f"machadinha_{nome}_frente.png")
    Image.fromarray(O[:, ::-1]).save(P / f"machadinha_{nome}_costas.png")


# poucas manchas juntas, sempre no mesmo lugar
AZINHAVRE = {(8, 7): 1, (9, 7): 0, (9, 8): 0, (10, 8): 1, (9, 20): 1, (9, 21): 0, (8, 21): 0, (7, 25): 0, (17, 5): 1, (18, 5): 0}

if __name__ == "__main__":
    for n in ("ferro", *M):
        pinta(n)
