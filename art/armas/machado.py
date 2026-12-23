#!/usr/bin/python3
"""Machado de ferro desenhado em pixels a partir do concept aprovado (arma_armas_ferro_a), mesma escala da espada, e os outros materiais.
O fio fica à ESQUERDA. Rodar de novo desfaz retoques à mão em machado_*.png."""
import numpy as np
from pathlib import Path
from PIL import Image
from materiais import M, h, rampa

P = Path(__file__).parent
W, H, EIXO = 30, 78, 21
FERRO = (h("55585c 6c6f73 85888b 9ea2a5 b9bec1"), h("c3cacd d5dbdd e6ebec"))
MADEIRA, COURO = h("3f2a18 553921 6b4a2b 7f5b37"), h("33180f 47241a 5a3023 6c3c2c")
REBITE = [(176, 180, 182), (112, 115, 118)]


def forma():
    """mapa de partes: c cabo, l couro, p pomo, a placa, o olho (bloco), n nuca, g pescoço, b lâmina, f fio, r rebite"""
    G = [["."] * W for _ in range(H)]
    def cx(y0, y1, x0, x1, k):
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1): G[y][x] = k
    cx(1, 50, 19, 23, "c"); cx(51, 68, 19, 23, "l"); cx(69, 77, 18, 24, "p"); cx(15, 27, 19, 23, "a")
    cx(4, 14, 16, 26, "o"); cx(6, 12, 27, 29, "n"); cx(5, 13, 10, 15, "g")
    # lâmina barbada: desce em degraus, o fio acompanha
    esq = [3, 2, 2, 1, 1, 0, 0, 1, 0, 0, 0, 1, 1, 1, 2, 1, 2, 2, 3, 3, 4, 4, 5, 6, 7]
    dir_ = [5, 8, 9, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 9, 9, 9, 9, 9, 9, 9, 8, 8, 8, 8]
    for k, (a, b) in enumerate(zip(esq, dir_)):
        for x in range(a, b + 1): G[2 + k][x] = "f" if x < a + 3 else "b"
    for y, x in ((18, 21), (24, 21), (54, 21), (64, 21), (73, 21)):
        G[y][x] = "r"; G[y + 1][x] = "R"
    return G


def pinta(nome, lam, fio, gua):
    G, rng = forma(), np.random.default_rng(sum(map(ord, nome)))
    O = np.zeros((H, W, 4), np.uint8)
    for y in range(H):
        for x in range(W):
            k = G[y][x]
            if k == ".": continue
            viz = lambda dx, dy: 0 <= y + dy < H and 0 <= x + dx < W and G[y + dy][x + dx] == k
            luz = .5 + (.22 if not viz(0, -1) else 0) - (.25 if not viz(0, 1) else 0) + rng.choice([-.16, 0, 0, .14])
            if k == "c": c = rampa(MADEIRA, .5 + .35 * np.sin(x * 2.4 + y * .11) + rng.choice([-.1, 0, .1]) - (.3 if x == 23 else 0))
            elif k == "l": c = rampa(COURO, .15 + .7 * (((y * 2 + x) // 3) % 3) / 2)
            elif k == "p": c = rampa(MADEIRA, luz)
            elif k in "rR": c = REBITE[k == "R"]
            elif k == "f": c = rampa(fio, .6 + rng.choice([-.4, 0, 0, .4]) - .25 * (not viz(1, 0)))
            elif k == "a": c = rampa(gua, luz)
            else: c = rampa(lam, luz + {"o": .05, "n": -.1, "g": -.12, "b": -.05}[k] - (.2 if k == "o" and x in (16, 26) else 0))
            if nome == "cobre" and k in "obgan" and np.sin(y * .7 + x * 1.1) + np.sin(y * .4 - x * .8) > 1.45:
                c = [(74, 140, 116), (98, 166, 138)][(x + y) % 2]
            O[y, x] = [*c, 255]
    Image.fromarray(O).save(P / f"machado_{nome}_frente.png"); Image.fromarray(O[:, ::-1]).save(P / f"machado_{nome}_costas.png")


if __name__ == "__main__":
    pinta("ferro", FERRO[0], FERRO[1], h("4a4c50 5f6266 76797d 8f9396"))
    for n, (lam, gua) in M.items():
        pinta(n, lam[:-1], lam[-2:] if n not in ("netherite",) else h("857580 a596a0"), gua)
