#!/usr/bin/python3
"""Espada curta (concept armas2/tipo_espada_curta) em pixels, nos sete materiais: lâmina larga com sulco fundo,
guarda retangular grossa, cabo de couro e pomo quadrado. Escreve espada_curta_<material>_{frente,costas}.png;
rodar de novo desfaz retoques à mão."""
from pathlib import Path
import numpy as np
from PIL import Image
from materiais import M, h
from machado import COURO, FERRO

P = Path(__file__).parent
# largura, altura, coluna do eixo, linha do meio do cabo, px do punho à ponta, meia espessura de cada parte
# f fio, b lâmina, s sulco, g guarda, e bloco da ponta da guarda, l couro, p pomo
FORMATO = {"espada_curta": dict(W=19, H=63, eixo=9, punho=50, ponta=15.1,
                                esp={"f": .7, "b": 1.4, "s": .9, "g": 2.6, "e": 3.0, "l": 1.8, "p": 3.0})}
GUARDA_FERRO = h("303236 4a4c50 63666a 7f8286 9a9da1")


def desenho():
    """mapa de (parte, tom); tom 0 é o mais escuro. Na lâmina, "F" é o fio claro da netherite/diamante."""
    F = FORMATO["espada_curta"]
    G = [[None] * F["W"] for _ in range(F["H"])]

    def poe(y, x0, partes, tons):
        for k, t in enumerate(tons):
            G[y][x0 + k] = (partes if len(partes) == 1 else partes[k], int(t))

    # lâmina: 11 px (colunas 4..14), ponta triangular de 6 linhas
    for y in range(40):
        m = min(y, 5)
        for x in range(9 - m, 10 + m):
            d = x - 9
            if abs(d) == m:  # fio
                t = ("f", 1 if d <= 0 else 0)
            elif y < 6:      # as duas águas da ponta
                t = ("b", 3 if d < 0 else 2 if d == 0 else 1)
            else:
                t = ("b", 3 if d == -4 else 2 if d < 0 else 1)
            G[y][x] = t
    # sulco fundo: parede esquerda na sombra, fundo, parede direita que pega a luz
    poe(7, 8, "s", "000")
    for y in range(8, 40):
        poe(y, 8, "s", "011")
        G[y][11] = ("b", 3)
    # mossas do fio (as do concept): um pixel a menos e o corte escuro embaixo
    for y, x, dx in ((15, 14, -1), (17, 4, 1), (26, 14, -1), (35, 4, 1)):
        G[y][x] = None
        G[y][x + dx] = ("b", 0)
        G[y + 1][x] = ("f", 0)
    # guarda: barra de 19 x 6, blocos das pontas separados por uma junta
    for y, t in enumerate("322110"):
        poe(40 + y, 0, "g", t * 19)
        poe(40 + y, 0, "e", ("333", "322", "221", "221", "211", "000")[y])
        poe(40 + y, 16, "e", ("332", "221", "211", "210", "110", "000")[y])
        if y:
            G[40 + y][3] = ("g", 0)
            G[40 + y][15] = ("g", 0)
    poe(41, 4, "g", "33222222211")
    # cabo: tiras de couro enroladas em diagonal (linha de sombra entre as voltas)
    for y, t in enumerate(("11000", "33221", "22100", "00321", "32210", "21000", "03321", "32210", "21100", "10000")):
        poe(46 + y, 7, "l", t)
    # pomo quadrado, 9 x 7
    for y, t in enumerate(("333333332", "322222211", "322222211", "322221111", "222211111", "211111110", "100000000")):
        poe(56 + y, 5, "p", t)
    # manchas em blocos, como na textura do concept (tom abaixo, sem ruído solto)
    for y, x, a, l in ((10, 5, 3, 2), (19, 6, 2, 2), (23, 12, 3, 2), (30, 5, 3, 2), (33, 12, 2, 2), (12, 12, 2, 2),
                       (42, 6, 2, 3), (43, 12, 2, 2), (58, 7, 2, 3), (60, 11, 2, 2)):
        for j in range(y, y + a):
            for i in range(x, x + l):
                if G[j][i] and G[j][i][0] in "bgp" and G[j][i][1] > 0:
                    G[j][i] = (G[j][i][0], G[j][i][1] - 1)
    return G


def forma(arma="espada_curta"):
    """só a letra de cada parte ("." vazio), como hastes.forma: o gerador tira daí a espessura"""
    return [[q[0] if q else "." for q in linha] for linha in desenho()]


def pinta(nome, lam, fio, gua):
    G = desenho()
    F = FORMATO["espada_curta"]
    O = np.zeros((F["H"], F["W"], 4), np.uint8)
    for y, linha in enumerate(G):
        for x, q in enumerate(linha):
            if not q:
                continue
            k, t = q
            if k in "bs" and y >= 6:
                if nome == "madeira" and k == "b" and x in (5, 7, 12) and (y + x * 5) % 17 < 11:
                    t = max(0, t - 1)                                   # veios ao comprido
                if nome in ("diamante", "ouro") and k == "b" and (y + x) % 14 < 3:
                    t = min(3, t + 1)                                   # reflexo em diagonal
            if k == "f":
                c = fio[t]
                if nome == "netherite" and x < 9:
                    c = fio[1]                                          # fio claro: não some no escuro
            elif k in "bs":
                c = lam[t]
            elif k == "l":
                c = COURO[t]
            else:
                c = gua[t]
            if nome == "cobre" and k in "bgep" and any(0 <= y - a < m and 0 <= x - b < n for a, b, m, n in
                                                       ((13, 12, 3, 2), (28, 4, 2, 2), (37, 11, 3, 3), (43, 1, 2, 2), (59, 11, 3, 2))):
                c = (74, 140, 116) if t < 2 else (98, 166, 138)          # azinhavre
            O[y, x] = [*c, 255]
    Image.fromarray(O).save(P / f"espada_curta_{nome}_frente.png")
    Image.fromarray(O[:, ::-1]).save(P / f"espada_curta_{nome}_costas.png")


if __name__ == "__main__":
    pinta("ferro", FERRO[0][:4], FERRO[1], GUARDA_FERRO[:4])
    for n, (lam, gua) in M.items():
        pinta(n, lam[:4], h("857580 a596a0") if n == "netherite" else lam[-2:], gua)
