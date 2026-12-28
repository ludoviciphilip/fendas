"""Ícones 32x32 dos sete artefatos de história, desenhados dos concepts de docs/concept/v1553."""
import math
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parent.parent / "armas"))
from focos_icones import Tela

OURO = "7a5a1c b98d2b e8c255 fbe08a"
PANO = "24243a 3d3d5a 56567a 6e685c"
MADEIRA = "2a1d15 4a3426 6a4c36 8c939c"
ROSA = "a9556a e09aa6 f0b4ba fadcda"
CARTA = "2c2218 3d3020 5a4830 8a744a"
FERRO = "221d1f 3f3a3a 66575a 8a7678"
OSSO = "7a725e 9d9482 d8d0bc f2ecdc"


def tempo():
    t = Tela()
    t.poli([(8, 3), (24, 3), (23, 6), (9, 6)], OURO)
    t.poli([(8, 26), (24, 26), (23, 29), (9, 29)], OURO)
    t.poli([(11, 7), (21, 7), (20, 12), (17, 15), (15, 15), (12, 12)], "7fa8c0 b8d8e8 e8f6ff", True)
    t.poli([(15, 17), (17, 17), (20, 20), (21, 25), (11, 25), (12, 20)], "7fa8c0 b8d8e8 e8f6ff", True)
    t.poli([(13, 10), (19, 10), (16, 14)], "b97a22 e0a94a f7d478", True)
    t.poli([(12, 24), (20, 24), (18, 21), (14, 21)], "b97a22 e0a94a f7d478", True)
    t.linha([(16, 15), (16, 20)], "e0a94a", 1, True)
    for x in (9, 22):
        t.linha([(x, 6), (x, 13)], OURO, 2)
        t.linha([(x, 18), (x, 26)], OURO, 2)
    for x, y in ((20, 1), (26, 2), (28, 6), (4, 17), (27, 20), (3, 27)):
        t.disco(x, y, 1.1, OURO)
    return t.imagem()


def maldicao():
    t = Tela()
    t.poli([(11, 5), (21, 5), (21, 14), (11, 14)], PANO)
    t.poli([(12, 15), (20, 15), (20, 23), (12, 23)], PANO)
    t.linha([(12, 16), (7, 20)], PANO, 3)
    t.linha([(20, 16), (25, 20)], PANO, 3)
    t.linha([(13, 23), (11, 29)], PANO, 3)
    t.linha([(19, 23), (21, 29)], PANO, 3)
    t.disco(13.5, 9, 1.6, "4f78c8 8fb0ff", True)
    t.disco(18.5, 9, 1.3, "17131a")
    t.linha([(13, 12), (19, 12)], "17131a", 1, True)
    for x0, y0, x1, y1 in ((3, 4, 8, 9), (28, 3, 23, 8), (2, 15, 7, 15), (30, 16, 25, 15), (27, 26, 23, 23)):
        t.linha([(x0, y0), (x1, y1)], "7d848c c8cdd2", 1, True)
        t.disco(x0, y0, 1.6, "8a9096 c8cdd2 e8ecf0")
    return t.imagem()


def musica():
    t = Tela()
    t.poli([(7, 20), (23, 20), (23, 28), (7, 28)], MADEIRA)
    t.linha([(7, 23), (23, 23)], "8c939c", 1, True)
    t.poli([(2, 9), (6, 7), (9, 18), (6, 20)], MADEIRA)
    t.poli([(26, 14), (30, 16), (27, 22), (24, 19)], MADEIRA)
    t.disco(15, 19, 2.4, "3f8cc8 8fd0ff e8f8ff", True)
    t.linha([(16, 16), (16, 11)], "c6ccd4", 1, True)
    t.poli([(11, 12), (16, 9), (21, 12)], "6d7580 aab2bd e6ecf2", True)
    t.linha([(16, 9), (16, 6)], "c6ccd4", 2, True)
    t.disco(16, 4.5, 1.6, "aab2bd e6ecf2")
    t.linha([(17, 7), (21, 5), (20, 1)], "c6ccd4", 1, True)
    t.linha([(15, 7), (11, 8)], "c6ccd4", 1, True)
    return t.imagem()


def vida():
    t = Tela()
    t.poli([(16, 3), (22, 9), (23, 18), (19, 26), (13, 26), (9, 18), (10, 9)], ROSA)
    t.poli([(16, 2), (19, 7), (16, 11), (13, 7)], "7a2a26 b0443c d8695c", True)
    t.linha([(13, 10), (13, 22)], "a9556a", 1, True)
    t.linha([(19, 10), (19, 22)], "a9556a", 1, True)
    raiz = "23220f 3c3a24 57552f"
    for pts in ([(15, 30), (8, 25), (6, 17), (8, 12)], [(17, 30), (24, 25), (26, 17), (23, 11)], [(16, 30), (12, 23), (16, 17)], [(7, 21), (14, 26), (25, 20)]):
        t.linha(pts, raiz, 2)
    t.pontos([(16, 0), (27, 6), (5, 7)], "ffb8c8")
    return t.imagem()


def destino():
    t = Tela()
    for i in (3, 2, 1, 0):
        t.poli([(5, 9 + i * 3), (21, 4 + i * 3), (27, 15 + i * 3), (11, 21 + i * 3)], CARTA)
    for p in ([(16, 7), (17, 11), (21, 12), (17, 14), (16, 18), (14, 14), (10, 13), (14, 11)],):
        t.poli(p, "8a6a1c d8b450 ffe08a", True)
    t.linha([(9, 7), (21, 26)], "6d675b 8f887a aaa394", 2)
    t.linha([(21, 26), (20, 30)], "6d675b 8f887a", 2)
    for x, c in ((3, "ff5a1f"), (8, "4fc4ff"), (29, "c87aff"), (27, "7aff9a"), (25, "ffd83a")):
        t.pontos([(x, 3 if x > 20 else 26)], c)
    return t.imagem()


def almas():
    t = Tela()
    t.linha([(14, 4), (14, 1), (18, 1), (18, 4)], FERRO, 1, True)
    t.poli([(7, 8), (12, 4), (20, 4), (25, 8), (25, 10), (7, 10)], FERRO)
    t.poli([(7, 25), (25, 25), (25, 27), (21, 30), (11, 30), (7, 27)], FERRO)
    t.linha([(7, 11), (7, 17)], FERRO, 2)
    t.linha([(25, 16), (25, 24)], FERRO, 2)
    t.linha([(4, 14), (4, 22)], FERRO, 2)
    t.poli([(16, 10), (18, 14), (20, 18), (20, 22), (18, 24), (14, 24), (12, 22), (12, 18), (14, 16)], "3fb8c4 8ff0ee dffffb", True)
    t.pontos([(14, 19), (14, 20), (18, 19), (18, 20), (15, 23), (16, 22), (17, 23)], "10343a")
    return t.imagem()


def mascara():
    t = Tela()
    t.poli([(9, 5), (23, 5), (24, 13), (21, 22), (16, 28), (11, 22), (8, 13)], OSSO)
    t.poli([(10, 12), (14, 11), (14, 13), (11, 15)], "1c1418", True)
    t.poli([(22, 12), (18, 11), (18, 13), (21, 15)], "1c1418", True)
    t.linha([(16, 12), (16, 18)], "9d9482", 1, True)
    t.linha([(13, 22), (15, 20), (17, 20), (19, 22)], "1c1418", 1, True)
    t.linha([(20, 5), (18, 8), (20, 10)], "5a4a44", 1, True)
    for p in ([(2, 6), (5, 4), (6, 11), (3, 13)], [(27, 7), (30, 9), (28, 13)], [(3, 21), (6, 19), (9, 27), (6, 28)], [(26, 20), (29, 22), (24, 28), (22, 26)]):
        t.poli(p, OSSO)
    return t.imagem()


ICONES = {"tempo": tempo, "maldicao": maldicao, "musica": musica, "vida": vida, "destino": destino, "almas": almas, "mascara": mascara}
