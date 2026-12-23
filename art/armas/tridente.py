#!/usr/bin/python3
"""Tridente comum (concept armas2 tipo_tridente) em pixels, na escala da lança: ferro com leve tom de mar.
Escreve tridente_{frente,costas}.png; rodar de novo desfaz retoques à mão."""
import numpy as np
from pathlib import Path
from PIL import Image
from materiais import h, rampa
from machado import COURO, MADEIRA

P = Path(__file__).parent
# punho = linha do punho; ponta = px do modelo do punho à ponta, na mesma razão px/linha da lança (26.1 / 84.5)
# esp = metade da espessura de cada parte: f fio, b lâmina, s sulco, h chifre, a anel, g ferragem, c cabo, l couro, p pomo, r/R rebite
FORMATO = {"tridente": dict(W=31, H=117, eixo=15, punho=90, ponta=27.9,
                            esp={"f": .7, "b": 1.4, "s": 1.0, "h": 1.3, "a": 2.0, "g": 2.4, "t": 1.7, "o": 2.8, "c": 1.7, "l": 2.1, "p": 2.6, "r": 2.8, "R": 2.8})}

LAMINA = (h("45544f 61726c 7f928b 9db0a8 bccdc5"), h("d3e0da eaf4ef"))   # aço esverdeado; fio
FERRAGEM = h("34413e 4f5e59 6b7c76 8d9f98")
CONTORNO = (38, 48, 46)
REBITE = [(196, 214, 206), (74, 88, 84)]

# chifre da esquerda, linha a linha: (x0, x1); o bico vira para fora e os degraus vêm do concept
CHIFRE = {
    10: (0, 2), 11: (0, 4), 12: (1, 5), 13: (2, 5), 14: (2, 5), 15: (2, 6), 16: (2, 6), 17: (3, 7), 18: (3, 7), 19: (4, 8), 20: (3, 8),
    21: (3, 8), 22: (4, 8), 23: (4, 8), 24: (4, 8), 25: (4, 8), 26: (4, 8), 27: (3, 7), 28: (3, 7), 29: (2, 6), 30: (1, 6), 31: (0, 5),
    32: (0, 5), 33: (0, 5), 34: (0, 6), 35: (1, 7), 36: (2, 8), 37: (3, 9), 38: (4, 10), 39: (5, 10),
}


def forma(arma="tridente"):
    F = FORMATO[arma]
    W, H, E = F["W"], F["H"], F["eixo"]
    G = [["."] * W for _ in range(H)]

    def cx(y0, y1, x0, x1, k):
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1): G[y][x] = k

    def par(y0, y1, x0, x1, k):   # à esquerda e o espelho
        cx(y0, y1, x0, x1, k); cx(y0, y1, 2 * E - x1, 2 * E - x0, k)

    # lâmina central: bico em degraus, sete de largura, sulco no meio
    for y in range(34):
        m = 0 if y < 2 else 1 if y < 5 else 2 if y < 9 else 3
        for x in range(E - m, E + m + 1): G[y][x] = "f" if m and abs(x - E) == m else "b"
        if y > 8: G[y][E] = "s"
    for y, (a, b) in CHIFRE.items():
        par(y, y, a, b, "h")
    par(34, 37, 9, 10, "t")                                   # travessa
    for y in range(32, 40):                                   # anel inclinado abraçando a raiz do chifre
        x = 5 + (y - 31) // 3
        par(y, y, x, x + 3, "a")
    cx(31, 40, 11, 19, "g")                                   # colar em bloco, com o bloco do rebite saliente
    cx(33, 37, 13, 17, "o")
    cx(41, 46, 13, 17, "t")                                   # pescoço
    par(42, 46, 9, 10, "g"); par(45, 46, 11, 12, "g")         # ganchos para cima
    cx(47, 50, 12, 18, "g")
    cx(51, 109, 14, 16, "c")
    cx(77, 82, 12, 18, "g")                                   # braçadeira
    cx(85, 105, 13, 17, "l")
    for y in (88, 94, 100):                                   # voltas salientes do couro
        cx(y, y + 1, 12, 17, "l"); cx(y + 2, y + 2, 13, 18, "l")
    cx(108, 109, 13, 17, "p"); cx(110, 116, 11, 19, "p"); cx(115, 116, 12, 18, "p"); G[116][12] = G[116][18] = "."
    for y, x in ((35, E - 1), (79, E - 1), (112, E - 1)):
        G[y][x], G[y][x + 1], G[y + 1][x], G[y + 1][x + 1] = "r", "r", "r", "R"
    return G


def pinta(arma="tridente"):
    G = forma(arma)
    H, W, E = len(G), len(G[0]), FORMATO[arma]["eixo"]
    O = np.zeros((H, W, 4), np.uint8)
    for y in range(H):
        for x in range(W):
            k = G[y][x]
            if k == ".": continue
            em = lambda dx, dy: G[y + dy][x + dx] if 0 <= y + dy < H and 0 <= x + dx < W else "."
            sobe, desce, esq, dir_ = (em(0, -1) != k, em(0, 1) != k, em(-1, 0) != k, em(1, 0) != k)
            if k == "c":
                c = MADEIRA[3 if x == 14 else 1 if x == 16 else 2]
                if (y * 3 + x * 7) % 23 == 0 or y in (50, 76 + 7, 106): c = MADEIRA[0]
            elif k == "l":                                    # tiras cruzadas: cada volta desce para um lado, com vinco escuro
                volta, v = divmod(y - 85, 6)
                q = (v - ((x - 13) if volta % 2 else (17 - x)) // 2) % 6
                c = COURO[0] if q == 0 else COURO[3] if q == 1 else COURO[2] if q < 4 else COURO[1]
                if dir_: c = COURO[0]
            elif k in "rR": c = REBITE[k == "R"]
            elif k == "f": c = LAMINA[1][0] if x < E else LAMINA[0][2]
            elif k == "s": c = LAMINA[0][1]
            elif k == "b":
                c = LAMINA[0][3 if x < E else 2]
                if sobe: c = LAMINA[1][0]
                if desce: c = LAMINA[0][0]
            else:                                             # ferro: luz em cima e à esquerda, contorno escuro embaixo e à direita
                cor = LAMINA[0] if k == "h" else FERRAGEM
                t = len(cor) - 3                              # tom médio
                if sobe or esq: t += 1
                if desce or dir_: t = 0 if k != "h" else 1
                if k == "h" and (em(1, 0) == "." and x > E or em(-1, 0) == "." and x > E): t = 1
                c = cor[t]
                if desce and dir_: c = CONTORNO
                if k == "a" and (sobe or desce): c = CONTORNO if desce else FERRAGEM[3]
                if k == "a" and (esq or dir_): c = CONTORNO
                if k == "o": c = CONTORNO if desce or dir_ else FERRAGEM[3] if sobe or esq else FERRAGEM[2]
                if k == "g" and (desce or dir_): c = CONTORNO
                if k == "t": c = FERRAGEM[0] if desce or dir_ or em(0, -1) in "go" else FERRAGEM[2 if sobe or esq else 1]
            O[y, x] = [*c, 255]
    Image.fromarray(O).save(P / f"{arma}_frente.png")
    Image.fromarray(O[:, ::-1]).save(P / f"{arma}_costas.png")


if __name__ == "__main__":
    pinta()
