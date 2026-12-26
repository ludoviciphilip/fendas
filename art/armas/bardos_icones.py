"""Ícones 32x32 dos instrumentos, no estilo de focos_icones.py."""
from focos_icones import Tela

CORPO, BORDA, PRATA, RAIO = "1c0e2c 34204e 55347c", "3c2466 7048aa b08ce0", "6a7088 b4bace f0f2fc", "a860f8 d8b0ff ffffff"


def violino():
    t = Tela()
    t.linha([(27, 3), (17, 15)], "0f0b18 1a1426 2a2238", 3)
    t.disco(29, 3, 2.0, BORDA)
    for x, y in ((22, 6), (27, 11)): t.disco(x, y, 1.0, PRATA)
    t.disco(17, 16, 5.2, CORPO); t.disco(10, 23, 7.0, CORPO); t.apaga(18, 24, 2.6); t.apaga(9, 15, 2.6)
    t.linha([(8, 25), (20, 13)], RAIO, 1, True)
    t.linha([(3, 14), (14, 3)], "3c2466 7048aa", 2)
    t.linha([(4, 16), (16, 4)], "dcd8ee ffffff", 1, True)
    t.pontos([(28, 22), (26, 24), (27, 24), (25, 27), (2, 6), (3, 5)], "c894ff")
    return t


def tambores():
    t = Tela()
    for cx, cy in ((9, 21), (22, 15)):
        t.poli([(cx - 7, cy - 2), (cx + 7, cy - 2), (cx + 6, cy + 6), (cx - 6, cy + 6)], "0c0814 1c1428 2e2444")
        t.linha([(cx - 6, cy + 6), (cx + 6, cy + 6)], PRATA, 2)
        t.poli([(cx - 6, cy - 4), (cx - 2, cy - 6), (cx + 2, cy - 6), (cx + 6, cy - 4), (cx + 6, cy - 2), (cx + 2, cy), (cx - 2, cy), (cx - 6, cy - 2)], "b4aecb d6d1e6 f4f1ff")
        t.linha([(cx - 3, cy - 4), (cx, cy - 3), (cx - 1, cy - 2), (cx + 3, cy - 2)], "8a40e0 b878ff", 1, True)
        t.linha([(cx - 1, cy + 1), (cx + 1, cy + 3), (cx - 1, cy + 4)], RAIO, 1, True)
    t.linha([(2, 6), (8, 13)], BORDA, 2); t.linha([(29, 2), (24, 8)], BORDA, 2)
    t.disco(8, 13, 1.8, RAIO); t.disco(24, 8, 1.8, RAIO)
    return t


def sinos():
    t = Tela(); br = "6a4618 ab7a32 e0b860"
    t.linha([(6, 26), (3, 18), (6, 10), (15, 4), (24, 7), (29, 15), (27, 24)], "45403a 68615a 948c80", 1, True)
    for cx, cy, r in ((5, 13, 3), (15, 7, 5), (26, 11, 3), (7, 24, 3), (25, 23, 3)):
        t.poli([(cx - 1, cy), (cx + 1, cy), (cx + r - 1, cy + r), (cx + r, cy + r + 2), (cx - r, cy + r + 2), (cx - r + 1, cy + r)], br)
        t.linha([(cx - r + 1, cy + r), (cx + r - 1, cy + r)], "27564a 417f6c", 1, True)
        t.pontos([(cx, cy + r + 3)], "948c80")
    return t


def harpa():
    t = Tela(); md = "3a1a0c 6e381f 96592f"
    for x in (11, 14, 17, 20, 23):
        t.linha([(x, 7), (x, int(29 - (25 - x) * .0 - (25 - x) * 1.05) if False else int(8 + (x - 5) * 1.0))], "e2d5b6 fdf6e2", 1, True)
    t.linha([(26, 3), (25, 29)], md, 3)
    t.linha([(25, 28), (5, 8)], "26110a 4a2313 6e381f", 4)
    t.linha([(5, 7), (10, 3), (17, 6), (21, 6), (27, 2)], md, 3)
    t.linha([(5, 11), (5, 19)], "e2d5b6 fdf6e2", 1, True); t.linha([(7, 14), (7, 22)], "e2d5b6 fdf6e2", 1, True)
    t.pontos([(5, 20), (5, 21), (7, 23), (7, 24), (25, 14), (26, 14)], "93351d")
    return t


ICONES = {"violino_tempestade": violino, "tambores_tempestade": tambores, "sinos_carrilhao": sinos, "harpa_fiandeira": harpa}


def icone(nome): return ICONES[nome]().imagem()
