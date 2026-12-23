#!/usr/bin/python3
"""Machado Rúnico (concept R2), desenhado em pixels na escala das outras armas. O fio principal fica à ESQUERDA.
Escreve machado_runico_{frente,costas}.png; rodar de novo desfaz retoques à mão."""
import numpy as np
from pathlib import Path
from PIL import Image
from materiais import h, rampa

P = Path(__file__).parent
W, H, EIXO, MEIO = 33, 76, 20, 18
ACO, FIO = h("262b35 333a46 434d5a 546170"), h("62707f 7d8c9b 9fb0bd c4d0d8")
PEDRA, BRONZE = h("4a4b4a 62635f 7a7b75 93948c"), h("4f3820 6e5030 8d6a42 ab8658")
MADEIRA, COURO = h("2e2118 402e20 543d2a 684d36"), h("3c1f18 552d22 6e3c2d")
RUNA = h("1f8fae 35cfe6 a6f6fb")
FORA = [0, 0, 0, 0, 0, 1, 1, 1, 2, 2, 3, 4, 4, 5, 6, 8, 9, 11]      # borda de fora da lâmina grande, por distância do meio
DENTRO = [14, 14, 14, 14, 14, 13, 11, 10, 9, 9, 9, 9, 10, 11, 12, 12, 12, 12]
# metade de cima das runas (dx a partir da borda da pedra, dy a partir do meio); espelhada para baixo
RUNAS = [(14, 3), (13, 3), (12, 3), (11, 4), (10, 4), (9, 5), (8, 5), (7, 6), (7, 7), (6, 8), (7, 9), (8, 4), (7, 3), (6, 2), (5, 1), (4, 0), (9, 1), (8, 0), (10, 2), (4, 5), (4, 6),
         (26, 3), (27, 3), (28, 4), (28, 0), (29, 1)]
RACHAS = [(15, -3), (16, -3), (17, -3), (18, -2), (19, -1), (19, 0), (20, 0), (21, -1), (21, -2), (22, -3), (22, -4), (23, -5), (23, -6), (18, -4), (17, -5), (17, -6),
          (18, 1), (18, 2), (17, 3), (16, 3), (15, 3), (20, 1), (21, 2), (22, 2), (23, 3), (24, 3), (25, 3), (18, 4), (18, 5), (18, 6), (22, 4), (22, 5), (24, -3), (25, -3)]


def forma():
    G = [["."] * W for _ in range(H)]
    def cx(y0, y1, x0, x1, k):
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1): G[y][x] = k
    for d, (a, b) in enumerate(zip(FORA, DENTRO)):
        for y in {MEIO - d, MEIO + d}:
            for x in range(a, b + 1): G[y][x] = "f" if x < a + 3 or d >= 14 else "b"
    for d in range(10):
        a, b = (26, 32) if d <= 3 else (26 if d == 4 else 27, 31) if d <= 6 else (28, 30 if d < 9 else 29)
        for y in {MEIO - d, MEIO + d}:
            for x in range(a, b + 1): G[y][x] = "F" if x > b - 2 or d >= 8 else "B"
    cx(8, 9, 18, 22, "z"); cx(10, 10, 16, 24, "z"); cx(11, 25, 15, 25, "o"); cx(26, 27, 16, 24, "z")
    cx(28, 68, 17, 23, "c"); cx(46, 57, 17, 23, "l")
    for y in (32, 42, 58): cx(y, y + 3, 16, 24, "z"); cx(y + 1, y + 2, 15, 25, "z")
    cx(68, 74, 16, 24, "p"); cx(70, 72, 15, 25, "p"); cx(75, 75, 17, 23, "p")
    for x, d in RUNAS:
        for y in (MEIO - d, MEIO + d): G[y][x] = "r"
    for x, d in RACHAS: G[MEIO + d][x] = "R"
    return G


def main():
    G, rng = forma(), np.random.default_rng(7)
    O = np.zeros((H, W, 4), np.uint8)
    for y in range(H):
        for x in range(W):
            k = G[y][x]
            if k == ".": continue
            mesmo = lambda dx, dy: 0 <= y + dy < H and 0 <= x + dx < W and G[y + dy][x + dx] == k
            luz = .45 + .25 * (not mesmo(0, -1)) - .25 * (not mesmo(0, 1)) + rng.choice([-.14, 0, 0, .14])
            if k in "fF":
                borda = x == 0 or G[y][x - 1] == "." if k == "f" else x == W - 1 or G[y][x + 1] == "."
                c = rampa(FIO, .85 if borda else .3 + .3 * ((x + y // 3) % 3 == 0) + (.12 if y < MEIO else -.1))
            elif k in "bB": c = rampa(ACO, luz)
            elif k == "o": c = rampa(PEDRA, luz + .1 * (y < MEIO) - (.35 if x in (15, 25) or y in (11, 25) else 0) + .12)
            elif k in "zp":
                c = rampa(BRONZE, luz - (.2 if x in (15, 16, 24, 25) else 0))
                if x == 20 and (k == "p" and y in (71, 72) or k == "z" and y in (33, 34, 43, 44, 59, 60)): c = BRONZE[3] if y % 2 else BRONZE[0]
            elif k == "c": c = rampa(MADEIRA, .5 + .35 * np.sin(x * 2.4 + y * .11) - (.35 if x in (17, 23) else 0))
            elif k == "l": c = rampa(COURO, (((y * 2 + (x if (y // 4) % 2 else -x)) // 3) % 3) / 2)
            else:
                perto = abs(x - 19.5) + abs(y - MEIO)
                c = RUNA[2] if perto < 4 or k == "r" and (x + y) % 3 == 0 else RUNA[1]
            O[y, x] = [*c, 255]
    Image.fromarray(O).save(P / "machado_runico_frente.png"); Image.fromarray(O[:, ::-1]).save(P / "machado_runico_costas.png")


if __name__ == "__main__":
    main()
