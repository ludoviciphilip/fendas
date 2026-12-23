#!/usr/bin/python3
"""Rei Partido, espada curta especial (concept armas2/esp_espada_curta), desenhada pixel a pixel: embaixo, aço e ouro
velho quebrados; em cima, a lâmina fantasma ciano que completa a espada. Escreve rei_partido_{frente,costas}.png;
rodar de novo desfaz retoques à mão.

Sugestão para o gerador: W=29, H=74, eixo=14, punho=60, ponta=18.0.
Partes: fantasma nas linhas 0..31 e nos braços da guarda (colunas 0..8 e 20..28); aço 24..45; guarda 44..53;
cabo 54..66; pomo 67..73."""
from pathlib import Path
import numpy as np
from PIL import Image

P = Path(__file__).parent
FORMATO = dict(W=29, H=74, eixo=14, punho=60, ponta=18.0)

CORES = {
    # fantasma: q borda funda, a sombra, b corpo, c luz, d brilho
    "q": "62aebe", "a": "93d6da", "b": "bcecea", "c": "dcf9f5", "d": "fbfffe",
    # aço velho: 0 contorno e rachas
    "0": "26222a", "1": "49464c", "2": "6c6768", "3": "928c86", "4": "bab3a7",
    # couro e ferro queimado
    "x": "2e211e", "y": "50362a", "z": "755039",
    # aço queimado (tom quente, onde a ferrugem pegou) e o fundo da gema
    "m": "54433d", "n": "7d695c", "o": "a8927c", "e": "367a92",
    # ouro velho
    "G": "664620", "H": "96692a", "I": "c2943e", "J": "ecc870",
}
CORES = {k: tuple(int(v[i:i + 2], 16) for i in (0, 2, 4)) for k, v in CORES.items()}

# (linha, coluna inicial, pixels); as camadas vêm na ordem, "." não pinta
FANTASMA = [
    (0, 14, "d"), (1, 13, "ddc"), (2, 13, "cdb"), (3, 12, "cddbb"), (4, 12, "ccdba"), (5, 11, "ccbdbaa"),
    (6, 10, "ccbbdbbaq"), (7, 10, "cbbbdbbaq"), (8, 11, "cbbdbaq"), (9, 12, "cbdaq"), (10, 12, "cbdaq"),
    (11, 11, "ccbdbaq"), (12, 10, "ccbbdbbaq"), (13, 10, "cbbcdcbaq"), (14, 10, "cbcbdbcaq"),
    (15, 10, "cbcbdbcaq"), (16, 11, "ccbdbcq"), (17, 11, "cbcbdca"), (18, 10, "ccbcbdcaq"),
    (19, 10, "cbcbbdcaq"), (20, 10, "cbcbbdbcaq"), (21, 10, "cbcbadbcaq"), (22, 11, "cbbadbaq"),
    (23, 10, "ccbbadbaq"), (24, 10, "cbcbadbaq"), (25, 10, "cbcbbadaq"), (26, 10, "cbcbbadbaq"),
    (27, 10, "cbcbbadbaq"), (28, 10, "cbbbbadaq"), (29, 10, "cbbbbadaq"), (30, 10, "cbbbbabaq"),
    (31, 10, "cbbbbabaq"), (32, 10, "cbbbbabaq"), (33, 10, "cbbbbabaq"),
    # fiapos que sobem da lâmina (sempre em blocos, nunca um ponto)
    (9, 9, "a"), (10, 9, "ba"), (11, 8, "ba"), (12, 8, "a"),
    (15, 21, "a"), (16, 20, "ba"), (17, 20, "a"),
    (20, 7, "a"), (21, 7, "ab"), (22, 8, "b"),
    (24, 21, "a"), (25, 21, "ba"), (26, 22, "a"),
]

# cacos de aço (colunas 8..20) com as duas nervuras de ouro; a borda de cima é a fratura, "0" são as rachas
ACO = [(25 + k, 8, s) for k, s in enumerate((
    "..3..........",
    "..42.........",
    ".143.........",
    ".14320.......",
    ".14321.......",
    ".13320I......",
    ".14320IH...2.",
    ".0332IHx..32.",
    ".1032Ixyx.321",
    ".1403IxzH3210",
    ".14320xzH3201",
    "143221xyH2021",
    "14322IxzH0321",
    ".1432IxzH3210",
    ".132JIxyHI210",
    ".1320IxzH3210",
    ".132JIxyHHG10",
    ".13JIxyzxHG10",
    ".1JIxxyzxxHG0",
    ".1IHxxyzxxHG0",
    ".12HxxyzxxH10",
))]

GUARDA = [
    (44, 13, "HJH"),
    (45, 12, "HJbIH"),
    (46, 7, "JJJJJJcdbIJIIIH"),
    (47, 7, "IxxIJbddbaHxxIH"),
    (48, 7, "IxxIJbcbaaHxxHG"),
    (49, 7, "HHHHHIbaqHHGGGG"),
    (50, 9, "0xxHIaqHGx0"),
    (51, 10, "21GIHGx10"),
    (52, 11, "32HG210"),
    (53, 11, "JIIIHHG"),
]

CABO = [
    (54, 12, "yzyxx"), (55, 12, "zyyxx"), (56, 12, "IHyxx"), (57, 12, "xyIHG"), (58, 12, "32yxx"),
    (59, 11, "0432yx"), (60, 12, "y3IHx"), (61, 12, "IHyxx"), (62, 12, "yzx2x"), (63, 12, "yyIHG"),
    (64, 12, "zyyxx"), (65, 11, "JJIIIHH"), (66, 11, "HGGGGGx"),
]

POMO = [  # aro quebrado em volta da gema, aberto embaixo
    (67, 12, "3HIH1"),
    (68, 11, "32HbH21"),
    (69, 10, "32HbddbH1"),
    (70, 10, "3IecddaH1"),
    (71, 10, "3HebcbeH1"),
    (72, 10, "21HeaeH10"),
    (73, 11, "21...10"),
]

# braço de fogo fantasma da esquerda; o da direita é o reflexo, um tom abaixo
BRACO = [
    (44, 2, "cc"), (45, 2, "cb"), (46, 1, "ccba"), (47, 0, "cdccbbb"), (48, 0, "ddcbbaa"), (49, 1, "cbaaqq"),
    (50, 2, "ba"), (50, 7, "cb"), (51, 2, "cbb"), (51, 7, "ba"), (52, 3, "ba"), (52, 7, "ba"),
    (53, 5, "cbaq"), (54, 5, "ba"),
]


def forma():
    G = [["."] * FORMATO["W"] for _ in range(FORMATO["H"])]

    def camada(linhas):
        for y, x0, s in linhas:
            for k, c in enumerate(s):
                if c != ".":
                    G[y][x0 + k] = c

    camada(FANTASMA)
    camada(ACO)
    camada(BRACO)
    sombra = str.maketrans("dcbaq", "cbaqq")
    camada([(y, FORMATO["W"] - x - len(s), s[::-1].translate(sombra)) for y, x, s in BRACO])
    camada(GUARDA)
    camada(CABO)
    camada(POMO)
    # ferrugem em manchas (bloco inteiro, nunca ponto): no pé dos cacos, no pomo e nas placas do cabo
    for y0, x0, a, l in ((31, 10, 3, 2), (37, 9, 2, 3), (42, 9, 4, 2), (35, 18, 3, 2), (41, 18, 3, 2), (58, 12, 2, 2), (62, 15, 2, 2), (70, 10, 3, 2)):
        for y in range(y0, y0 + a):
            for x in range(x0, x0 + l):
                G[y][x] = G[y][x].translate(str.maketrans("234", "mno"))
    return G


def main():
    O = np.zeros((FORMATO["H"], FORMATO["W"], 4), np.uint8)
    for y, linha in enumerate(forma()):
        for x, c in enumerate(linha):
            if c != ".":
                O[y, x] = [*CORES[c], 255]
    Image.fromarray(O).save(P / "rei_partido_frente.png")
    Image.fromarray(O[:, ::-1]).save(P / "rei_partido_costas.png")


if __name__ == "__main__":
    main()
