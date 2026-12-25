"""Ícones 32x32 dos artefatos flutuantes, desenhados a partir dos concepts (docs/concept/artefatos), com a Tela dos catalisadores."""
import math
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parent.parent / "armas"))
from focos_icones import Tela

PEDRA = "2e201f 4a3c3a 6c5850 8a7066"
FERRUGEM = "4e2a20 7e4a32 9a5430 b86c40"
PRATA = "5c656e 8d949a c6cccf f0f3f3"
COBRE = "4e2c22 80462f bd754b dc9a66"
NEGRA = "0e0e16 1d1e27 2e2c42 4a4668"


def fogo():
    """braseiro aberto, tampa solta com argola, chama no vão e pedras em volta"""
    t = Tela()
    t.poli([(11, 29), (20, 29), (19, 27), (12, 27)], PEDRA)                                   # pé
    t.poli([(12, 26), (19, 26), (24, 21), (24, 17), (7, 17), (7, 21)], PEDRA)                 # vaso
    t.poli([(8, 20), (12, 19), (13, 23), (10, 23)], FERRUGEM)
    t.poli([(19, 21), (23, 19), (22, 23), (19, 24)], FERRUGEM)
    t.poli([(7, 16), (9, 14), (11, 17), (20, 17), (22, 14), (24, 16), (24, 18), (7, 18)], PEDRA)   # boca dentada
    t.poli([(11, 16), (13, 12), (15, 14), (16, 10), (18, 13), (20, 12), (20, 16)], "c8400a f2702a ffa818 ffc830", True)
    t.poli([(13, 16), (15, 13), (16, 14), (17, 12), (18, 16)], "ffd84a fff2a8", True)
    t.pontos([(15, 15), (16, 15), (16, 16), (15, 16)], "fffbe6")
    t.poli([(8, 10), (10, 8), (21, 6), (23, 8), (23, 9), (8, 12)], PEDRA)                     # tampa, inclinada
    t.poli([(11, 7), (13, 5), (19, 4), (20, 6)], FERRUGEM)
    t.poli([(14, 4), (18, 3), (18, 4), (14, 5)], PEDRA)
    t.linha([(14, 3), (14, 1), (18, 1), (18, 2)], PEDRA, 1, True)
    for x, y, r in ((3, 13, 1.8), (28, 11, 1.5), (3, 24, 1.2), (28, 23, 2.0), (26, 4, 1.0), (4, 5, 1.0)):
        t.disco(x, y, r, FERRUGEM)
    return t.imagem()


def gelo():
    """gota azul-clara dentro de aros de prata partidos"""
    t = Tela()
    y0, x0 = 16, 15.5
    t.disco(x0, y0, 14.6, PRATA); t.apaga(x0, y0, 12.4)
    for p in ([(13, 0), (19, 0), (18, 5), (14, 5)], [(0, 18), (6, 17), (6, 22), (0, 23)], [(24, 25), (31, 28), (25, 31), (21, 27)]):
        for x, y in _dentro(p): t.m[y, x] = 0                                                  # vãos do aro de fora
    t.linha([(5, 12), (7, 8), (11, 6)], PRATA, 2)                                              # aro de dentro, em dois arcos
    t.linha([(26, 17), (24, 23), (19, 26), (14, 26)], PRATA, 2)
    t.poli([(16, 5), (19, 11), (22, 16), (22, 20), (19, 23), (13, 23), (10, 20), (10, 16), (13, 11)], "5fa0c4 9fd4e8 d0f0f8 ffffff")
    t.poli([(18, 14), (21, 17), (21, 20), (18, 22), (16, 22), (19, 18)], "5fa0c4 7cb8d4 9fd4e8", True)
    t.pontos([(13, 15), (13, 16), (14, 13), (13, 17), (14, 14)], "ffffff")
    for x, y in ((2, 4), (29, 8), (3, 28)):
        t.pontos([(x, y)], "d0f0f8")
    return t.imagem()


def _dentro(poli):
    from PIL import Image, ImageDraw
    im = Image.new("1", (32, 32)); ImageDraw.Draw(im).polygon(poli, fill=1, outline=1)
    return [(x, y) for y in range(32) for x in range(32) if im.getpixel((x, y))]


def raio():
    """núcleo azul rachado de amarelo, três esferas de cobre em volta e arcos ciano"""
    t = Tela()
    t.linha([(15, 7), (11, 10), (13, 12), (9, 17), (8, 21)], "4fe2ff", 1, True)
    t.linha([(18, 7), (22, 11), (20, 13), (24, 17), (24, 21)], "4fe2ff", 1, True)
    t.linha([(10, 25), (14, 23), (16, 27), (22, 25)], "4fe2ff", 1, True)
    t.disco(16, 16, 6.4, "141c48 1e2d6a 31499a 4a68c8")
    t.linha([(10, 16), (13, 14), (15, 18), (17, 15), (19, 19), (22, 15)], "ffe436", 1, True)
    t.linha([(15, 18), (14, 21)], "ffe436", 1, True)
    for x, y, r in ((16.5, 4.5, 4.0), (6, 24, 4.4), (26, 24, 4.4)):
        t.disco(x, y, r, COBRE)
    t.disco(16.5, 4.5, 1.6, "24120c 24120c 3a1e12")
    t.pontos([(4, 23), (5, 22), (24, 22), (25, 22)], "eab080")
    t.pontos([(7, 26), (8, 25), (28, 25)], "6aa88c")
    for x, y, r in ((4, 10, 1.3), (28, 9, 1.3), (16, 29, 1.0)):
        t.disco(x, y, r, COBRE)
    t.pontos([(9, 4), (25, 3), (2, 16), (29, 16)], "ffe436")
    return t.imagem()


def sombra():
    """olho violeta de pupila em fenda entre pálpebras de pedra negra, quatro lascas nos cantos"""
    t = Tela()
    t.poli([(5, 16), (10, 11), (16, 9), (21, 11), (26, 16), (21, 21), (16, 23), (10, 21)], "4c2096 8a44e0 a860f8 c58aff")
    t.disco(15.5, 16, 4.6, "5a26b4 8d45ee c78cff", True)
    t.disco(15.5, 16, 3.0, "c58aff")
    t.poli([(15, 11), (16, 11), (17, 14), (17, 18), (16, 21), (15, 21), (14, 18), (14, 14)], "0a0414", True)
    t.pontos([(12, 13), (13, 13), (12, 14)], "f0dcff")
    t.poli([(2, 15), (8, 8), (16, 5), (23, 8), (29, 15), (24, 14), (20, 11), (16, 9), (11, 11), (7, 15)], NEGRA)   # pálpebra de cima
    t.poli([(4, 18), (7, 17), (11, 21), (16, 23), (20, 21), (24, 17), (27, 18), (22, 25), (16, 27), (9, 25)], NEGRA)
    for p in ([(1, 7), (5, 3), (8, 4), (5, 7), (3, 11)], [(30, 7), (26, 3), (23, 4), (26, 7), (28, 11)],
              [(2, 23), (4, 26), (8, 29), (5, 30), (1, 27)], [(29, 23), (27, 26), (23, 29), (26, 30), (30, 27)]):
        t.poli(p, NEGRA)
    t.pontos([(16, 1), (16, 30), (31, 16), (0, 16)], "8a44e0")
    return t.imagem()


def arcano():
    """cristal violeta entre dois aros de latão com cordão amarrado"""
    t = Tela()
    latao = "765720 bd9338 ecc96a"
    cordao = "2a201e 3a2e2a 5a4a40"

    def arco(cx, cy, a0, a1):
        return [(round(cx + 11.5 * math.cos(math.radians(a))), round(cy + 4.2 * math.sin(math.radians(a)))) for a in range(a0, a1 + 1, 20)]
    t.linha(arco(16, 6, 180, 360), latao, 2)                  # metade de trás dos aros
    t.linha(arco(16, 25, 180, 360), latao, 2)
    t.poli([(16, 7), (20, 11), (21, 19), (17, 24), (14, 24), (11, 19), (12, 11)], "6a2b9c 9747cc bd7ce8")
    t.poli([(16, 9), (18, 12), (16, 17), (13, 14), (14, 11)], "bd7ce8 dcaaf8 f4deff", True)
    t.poli([(17, 16), (20, 15), (20, 20), (17, 22)], "54207e 6a2b9c 7f38b4")
    t.linha(arco(16, 6, 0, 180), latao, 2)                    # metade da frente, por cima do cristal
    t.linha(arco(16, 25, 0, 180), latao, 2)
    for x, y in ((5, 6), (27, 7), (4, 25), (26, 26)):
        t.disco(x, y, 1.8, cordao)
    t.linha([(27, 9), (28, 14)], cordao, 1, True)
    t.linha([(25, 9), (25, 12)], cordao, 1, True)
    t.linha([(4, 27), (3, 30)], cordao, 1, True)
    t.linha([(6, 27), (7, 29)], cordao, 1, True)
    t.pontos([(13, 13), (13, 14), (14, 12)], "ffffff")
    return t.imagem()


ICONES = {"fogo": fogo, "gelo": gelo, "raio": raio, "sombra": sombra, "arcano": arcano}
