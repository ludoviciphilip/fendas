#!/usr/bin/python3
"""Tridente comum (concept armas2 tipo_tridente) em pixels, na escala da lança: ferro cinza com um leve tom de mar.
Escreve tridente_{frente,costas}.png; rodar de novo desfaz retoques à mão."""
import numpy as np
from pathlib import Path
from PIL import Image
from materiais import h
from machado import COURO, MADEIRA

P = Path(__file__).parent
# punho = linha do punho; ponta = px do modelo do punho à ponta, na mesma razão px/linha da lança (26.1 / 84.5)
# esp = metade da espessura de cada parte: f fio, b lâmina, s sulco, h chifre, a anel, g ferragem, c cabo, l couro, p pomo, r/R rebite
FORMATO = {"tridente": dict(W=31, H=117, eixo=15, punho=90, ponta=27.9,
                            esp={"f": .7, "b": 1.4, "s": 1.0, "h": 1.3, "a": 2.0, "g": 2.4, "t": 1.7, "o": 2.8, "c": 1.7, "l": 2.1, "p": 2.6, "r": 2.8, "R": 2.8})}

LAMINA = (h("494f52 666d70 858d8f a8afb0 c6cccc"), h("d9dedf f0f4f3"))   # ferro cinza, um fio de verde-azulado; fio
FERRAGEM = h("454a4d 62696c 858c8e adb4b5")
CONTORNO = (40, 43, 46)
REBITE = [(205, 211, 211), (78, 84, 86)]

# chifre da esquerda: blocos empilhados (y0, y1, x0, x1), de cima para baixo; cada um tem luz própria, como os degraus do concept
CHIFRE = [(10, 11, 0, 2), (12, 14, 1, 4), (15, 18, 2, 6), (19, 22, 3, 8), (23, 26, 4, 8), (27, 29, 2, 7), (30, 33, 0, 5), (34, 36, 1, 7), (37, 39, 4, 10)]

# couro (10 linhas x 5): voltas que descem ora para um lado, ora para o outro; 3 luz, 2 couro, 1 sombra, 0 vinco
CRUZ = ["00111", "33001", "22300", "12223", "11122", "11100", "10033", "00322", "32221", "22111"]


def forma(arma="tridente", blocos=None):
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
    for n, (y0, y1, x0, x1) in enumerate(CHIFRE):
        par(y0, y1, x0, x1, "h")
        if blocos is not None:
            for y in range(y0, y1 + 1):
                for x in range(x0, x1 + 1): blocos[y, x], blocos[y, 2 * E - x] = n, n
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
    cx(85, 105, 13, 17, "l")                                  # couro: largura igual de cima a baixo
    cx(108, 109, 13, 17, "p"); cx(110, 116, 11, 19, "p"); cx(115, 116, 12, 18, "p"); G[116][12] = G[116][18] = "."
    for y, x in ((35, E - 1), (79, E - 1), (112, E - 1)):
        G[y][x], G[y][x + 1], G[y + 1][x], G[y + 1][x + 1] = "r", "r", "r", "R"
    return G


def pinta(arma="tridente"):
    blocos = {}
    G = forma(arma, blocos)
    H, W, E = len(G), len(G[0]), FORMATO[arma]["eixo"]
    O = np.zeros((H, W, 4), np.uint8)
    em = lambda x, y: G[y][x] if 0 <= y < H and 0 <= x < W else "."
    for y in range(H):
        for x in range(W):
            k = G[y][x]
            if k == ".": continue
            sobe, desce, esq, dir_ = (em(x, y - 1) != k, em(x, y + 1) != k, em(x - 1, y) != k, em(x + 1, y) != k)
            if k == "c":
                c = MADEIRA[3 if x == 14 else 1 if x == 16 else 2]
                if (y * 3 + x * 7) % 23 == 0 or y in (50, 83, 106): c = MADEIRA[0]
            elif k == "l": c = COURO[int(CRUZ[(y - 85) % 10][x - 13])]
            elif k in "rR": c = REBITE[k == "R"]
            elif k == "f": c = LAMINA[1][0] if x < E else LAMINA[0][2]
            elif k == "s": c = LAMINA[0][1]
            elif k == "b":
                c = LAMINA[0][3 if x < E else 2]
                if sobe: c = LAMINA[1][0]
                if desce: c = LAMINA[0][0]
            elif k == "h":                                    # três tons em faixas verticais; só o degrau exposto pega luz
                a = x
                while em(a - 1, y) == "h": a -= 1
                z = x
                while em(z + 1, y) == "h": z += 1
                c = LAMINA[0][3 if x - a < 2 else 1 if z - x < 2 else 2]
                if em(x, y - 1) == ".": c = LAMINA[0][4]
                elif em(x, y + 1) == ".": c = LAMINA[0][0]
                elif blocos.get((y - 1, x), blocos[y, x]) != blocos[y, x] and x - a < 3: c = LAMINA[0][4]   # quina do bloco de baixo
                elif blocos.get((y + 1, x), blocos[y, x]) != blocos[y, x] and z - x < 3: c = LAMINA[0][0]   # sombra sob o degrau
            else:                                             # ferro: luz em cima e à esquerda, contorno escuro embaixo e à direita
                t = 1
                if sobe or esq: t = 2
                if desce or dir_: t = 0
                c = FERRAGEM[t]
                if desce and dir_: c = CONTORNO
                if k == "a" and (sobe or desce): c = CONTORNO if desce else FERRAGEM[3]
                if k == "a" and (esq or dir_): c = CONTORNO
                if k == "o": c = CONTORNO if desce or dir_ else FERRAGEM[3] if sobe or esq else FERRAGEM[2]
                if k == "g" and (desce or dir_): c = CONTORNO
                if k == "t": c = FERRAGEM[0] if desce or dir_ or em(x, y - 1) in "go" else FERRAGEM[2 if sobe or esq else 1]
            O[y, x] = [*c, 255]
    Image.fromarray(O).save(P / f"{arma}_frente.png")
    Image.fromarray(O[:, ::-1]).save(P / f"{arma}_costas.png")


if __name__ == "__main__":
    pinta()
