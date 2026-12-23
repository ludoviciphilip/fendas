#!/usr/bin/python3
"""Adaga, alabarda e lança (concept arma_armas_ferro_a) em pixels, nos sete materiais, na mesma escala da espada e do machado.
O fio da alabarda fica à ESQUERDA. Escreve <arma>_<material>_{frente,costas}.png; rodar de novo desfaz retoques à mão."""
import numpy as np
from pathlib import Path
from PIL import Image
from materiais import M, h, rampa
from machado import COURO, FERRO, MADEIRA, REBITE

P = Path(__file__).parent
GUARDA_FERRO = h("4a4c50 5f6266 76797d 8f9396")
# por arma: largura, altura, coluna do eixo, linha do punho, px do punho à ponta, espessura (metade) de cada parte
FORMATO = {
    "adaga": dict(W=15, H=45, eixo=7, punho=35, ponta=10.8, esp={"f": .7, "b": 1.4, "s": 1.0, "g": 2.2, "l": 1.8, "p": 2.6}),
    "alabarda": dict(W=29, H=118, eixo=16, punho=82, ponta=25.5,
                     esp={"f": .7, "b": 1.4, "s": 1.0, "o": 3.0, "n": 1.7, "c": 1.9, "l": 2.1, "g": 2.7, "p": 2.8, "r": 2.7, "R": 2.7}),
    "lanca": dict(W=9, H=118, eixo=4, punho=84, ponta=26.1, esp={"f": .7, "b": 1.4, "s": 1.0, "g": 2.4, "c": 1.7, "l": 2.0, "p": 2.5, "r": 2.7, "R": 2.7}),
    "katana": dict(W=15, H=98, eixo=6, punho=77, ponta=24.0, esp={"f": .7, "b": 1.3, "n": 1.6, "g": 2.4, "w": 2.0, "p": 2.4}),
}

F_DIR = {"katana": -1, "alabarda": 18, "lanca": 5, "adaga": -1}  # coluna do cabo que fica na sombra


def forma(arma):
    """f fio, b lâmina, s sulco, g guarda/ferragem, o olho, n gancho, c cabo, l couro, p pomo, r/R rebite"""
    F = FORMATO[arma]
    G = [["."] * F["W"] for _ in range(F["H"])]

    def cx(y0, y1, x0, x1, k):
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                if 0 <= x < F["W"]: G[y][x] = k
    if arma == "adaga":
        for y, m in enumerate([0, 0, 1, 1, 1, 2, 2, 2] + [3] * 20):
            for x in range(7 - m, 8 + m): G[y][x] = "f" if abs(x - 7) == m and m else "b"
            if y > 6: G[y][7] = "s"
        G[13][10] = G[19][4] = "."                        # falhas do fio
        cx(28, 30, 2, 12, "g"); cx(27, 29, 0, 2, "g"); cx(27, 29, 12, 14, "g")
        cx(31, 40, 5, 9, "l"); cx(41, 44, 4, 10, "p")
    elif arma == "katana":
        # fio à esquerda (duas colunas claras: a linha da têmpera), dorso à direita; a curva foge para o lado do dorso
        for y in range(60):
            e = 4 + round(5 * ((59 - y) / 59) ** 1.8)
            for k in range(5):
                if k < 4 - y: continue                    # ponta em chanfro
                G[y][e + k] = "f" if k < 2 or k == 4 - y else "n" if k == 4 else "b"
        G[23][4 + round(5 * (36 / 59) ** 1.8)] = "."      # uma falha no fio
        cx(58, 61, 4, 8, "g"); cx(62, 64, 1, 11, "g"); cx(63, 63, 0, 12, "g")
        cx(65, 93, 4, 8, "w"); cx(94, 97, 4, 8, "p")
    elif arma == "lanca":
        for y, m in enumerate([0, 0, 0, 1, 1, 1, 1, 2, 2, 2, 2, 3, 3, 3, 3, 3, 3, 3, 3, 3, 2, 2, 2, 2]):   # folha
            for x in range(4 - m, 5 + m): G[y][x] = "f" if abs(x - 4) == m and m else "b"
            if y > 6: G[y][4] = "s"
        G[15][7] = G[18][1] = "."                         # falhas do fio
        cx(24, 38, 2, 6, "g"); cx(26, 28, 0, 8, "g"); cx(25, 25, 0, 0, "g"); cx(25, 25, 8, 8, "g")
        cx(39, 113, 3, 5, "c"); cx(76, 92, 3, 5, "l"); cx(74, 75, 2, 6, "g"); cx(93, 94, 2, 6, "g"); cx(112, 117, 2, 6, "p")
        for y in (32, 36): G[y][4], G[y + 1][4] = "r", "R"
    else:
        for y, m in enumerate([0, 0, 0, 1, 1, 1, 1] + [2] * 8 + [3] * 7):
            for x in range(16 - m, 17 + m): G[y][x] = "f" if abs(x - 16) == m and m else "b"
            if y > 5: G[y][16] = "s"
        cx(22, 33, 13, 19, "o")
        fora = [6, 4, 3, 2, 1, 1, 0, 0, 0, 0, 1, 1, 2, 3, 4, 6]   # lua do machado, de y = 18 a 33
        dentro = [8, 8, 9, 9, 10, 12, 12, 12, 12, 12, 12, 10, 9, 9, 8, 8]
        for k, (a, b) in enumerate(zip(fora, dentro)):
            for x in range(a, b + 1): G[18 + k][x] = "f" if x < a + 2 or k in (0, 15) else "b"
        for k, (y0, y1) in enumerate([(24, 29), (24, 29), (25, 29), (25, 29), (26, 29), (26, 30), (27, 30), (28, 31), (29, 31)]):
            cx(y0, y1, 20 + k, 20 + k, "n")
        cx(34, 111, 14, 18, "c"); cx(34, 48, 14, 18, "g"); cx(74, 91, 14, 18, "l"); cx(112, 117, 13, 19, "p")
        for y in (26, 38, 45): G[y][16], G[y + 1][16] = "r", "R"
    return G


def pinta(arma, nome, lam, fio, gua):
    G, rng = forma(arma), np.random.default_rng(sum(map(ord, arma + nome)))
    H, W = len(G), len(G[0])
    O = np.zeros((H, W, 4), np.uint8)
    for y in range(H):
        for x in range(W):
            k = G[y][x]
            if k == ".": continue
            mesmo = lambda dx, dy: 0 <= y + dy < H and 0 <= x + dx < W and G[y + dy][x + dx] == k
            luz = .5 + .22 * (not mesmo(0, -1)) - .25 * (not mesmo(0, 1)) + rng.choice([-.15, 0, 0, .14])
            if k == "c": c = rampa(MADEIRA, .5 + .35 * np.sin(x * 2.4 + y * .11) + rng.choice([-.1, 0, .1]) - .3 * (x == F_DIR[arma]))
            elif k == "l": c = rampa(COURO, .15 + .7 * (((y * 2 + x) // 3) % 3) / 2)
            elif k == "w": c = rampa(COURO, .95 if abs((y - 65) % 6 - 3) + abs(x - 6) <= 1 else .1 + .3 * ((x + y) % 2))  # losangos do cordão
            elif k in "rR": c = REBITE[k == "R"]
            elif k == "f": c = rampa(fio, .6 + rng.choice([-.4, 0, 0, .4]))
            elif k == "s": c = rampa(lam, .06 + .1 * (y % 3 == 0))
            elif k in "gp": c = rampa(gua, luz)
            else: c = rampa(lam, luz + {"o": -.08, "n": -.05, "b": .02}[k])
            if nome == "cobre" and k in "bogn" and np.sin(y * .7 + x * 1.1) + np.sin(y * .4 - x * .8) > 1.45:
                c = [(74, 140, 116), (98, 166, 138)][(x + y) % 2]
            O[y, x] = [*c, 255]
    Image.fromarray(O).save(P / f"{arma}_{nome}_frente.png")
    Image.fromarray(O[:, ::-1]).save(P / f"{arma}_{nome}_costas.png")


if __name__ == "__main__":
    for arma in FORMATO:
        pinta(arma, "ferro", FERRO[0], FERRO[1], GUARDA_FERRO)
        for n, (lam, gua) in M.items():
            pinta(arma, n, lam[:-1], h("857580 a596a0") if n == "netherite" else lam[-2:], gua)
