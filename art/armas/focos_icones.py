"""Ícones 32x32 dos catalisadores, desenhados a partir dos concepts: a cabeça grande no alto à direita, o cabo saindo
pelo canto de baixo. Cada material tem 3 ou 4 tons; a luz vem do alto à esquerda (borda de cima/esquerda clara, de baixo/direita
escura) e a silhueta ganha contorno escuro de 1 px."""
import math
import numpy as np
from PIL import Image, ImageDraw

h = lambda s: [tuple(int(c[i:i + 2], 16) for i in (0, 2, 4)) for c in s.split()]
CONTORNO = (20, 14, 18)


class Tela:
    def __init__(self):
        self.m = np.zeros((32, 32), int)
        self.mats = [None]

    def _por(self, mascara, cores, plano=False):
        self.mats.append((h(cores), plano))
        self.m[mascara] = len(self.mats) - 1

    def _mask(self, desenha):
        im = Image.new("1", (32, 32))
        desenha(ImageDraw.Draw(im))
        return np.array(im, bool)

    def poli(self, pts, cores, plano=False): self._por(self._mask(lambda d: d.polygon(pts, fill=1, outline=1)), cores, plano)
    def linha(self, pts, cores, larg=1, plano=False): self._por(self._mask(lambda d: [d.line([a, b], fill=1, width=larg) for a, b in zip(pts, pts[1:])]), cores, plano)
    def disco(self, cx, cy, r, cores, plano=False):
        y, x = np.mgrid[0:32, 0:32]
        self._por(np.hypot(x - cx, y - cy) <= r, cores, plano)
    def apaga(self, cx, cy, r):
        y, x = np.mgrid[0:32, 0:32]
        self.m[np.hypot(x - cx, y - cy) <= r] = 0
    def pontos(self, pts, cor):
        mk = np.zeros((32, 32), bool)
        for x, y in pts:
            if 0 <= x < 32 and 0 <= y < 32: mk[y, x] = True
        self._por(mk, cor, True)

    def imagem(self, halo=()):
        out = np.zeros((32, 32, 4), np.uint8)
        M = self.m
        viz = lambda j, i: M[j, i] if 0 <= j < 32 and 0 <= i < 32 else 0
        for j in range(32):
            for i in range(32):
                k = M[j, i]
                if not k: continue
                cores, plano = self.mats[k]
                n = len(cores)
                if plano: c = cores[(i + j) % n] if n > 1 else cores[0]
                else:
                    claro = (viz(j - 1, i) != k) + (viz(j, i - 1) != k)
                    escuro = (viz(j + 1, i) != k) + (viz(j, i + 1) != k)
                    t = 1 if n < 4 else 2 if (i * 3 + j * 5) % 11 < 3 else 1      # textura leve no miolo
                    if claro > escuro: t = n - 1
                    elif escuro > claro: t = 0
                    c = cores[min(t, n - 1)]
                out[j, i] = (*c, 255)
        cheio = out[..., 3] > 0
        borda = np.zeros_like(cheio)
        borda[1:] |= cheio[:-1]; borda[:-1] |= cheio[1:]; borda[:, 1:] |= cheio[:, :-1]; borda[:, :-1] |= cheio[:, 1:]
        out[borda & ~cheio] = (*CONTORNO, 255)
        return Image.fromarray(out)


def cabo(t, cores, ate=(17, 15), de=(2, 29), larg=3):
    t.linha([de, ate], cores, larg)


def aprendiz():
    t = Tela(); madeira = "4a2f1c 75512f 9a7044 bd9461"
    cabo(t, madeira, (18, 14))
    t.linha([(18, 14), (15, 9), (16, 5), (20, 2)], madeira, 3)          # o galho que abraça a lasca
    t.linha([(19, 14), (24, 14), (27, 11)], madeira, 3)
    t.poli([(22, 1), (27, 5), (24, 13), (19, 10), (19, 5)], "3f6fa8 5fa8dc 8fd2f0 dff8ff")
    t.linha([(22, 3), (21, 8)], "ffffff", 1, True)
    t.linha([(15, 15), (20, 18)], "8a7a52 c2b189 e0d4ac", 2)
    t.linha([(13, 17), (17, 21)], "8a7a52 c2b189 e0d4ac", 2)
    t.linha([(6, 23), (9, 26)], "2e1c16 4c322a 6a4638", 2)
    t.pontos([(29, 4), (16, 2), (28, 16)], "8fd2f0")
    return t


def erudito():
    t = Tela()
    cabo(t, "6f685a 989080 bdb5a2", (14, 18))
    t.linha([(5, 24), (8, 27)], "4a5258 6c767c 98a09f", 2)
    t.linha([(10, 19), (13, 22)], "4a5258 6c767c 98a09f", 2)
    capa = "1e232a 39424c 586470"
    t.poli([(1, 6), (15, 11), (15, 25), (2, 19)], capa)                  # capas abertas em V
    t.poli([(15, 11), (30, 6), (29, 19), (15, 25)], capa)
    pag = "8f9189 c3c5ba e2e4d8"
    t.poli([(3, 6), (14, 11), (14, 22), (4, 17)], pag)
    t.poli([(17, 11), (28, 6), (27, 17), (17, 22)], pag)
    for y in (0, 3, 6):
        t.linha([(5, 9 + y), (11, 12 + y)], "4b5055", 1, True)
        t.linha([(20, 12 + y), (25, 10 + y)], "4b5055", 1, True)
    t.linha([(15, 0), (15, 22)], "2a48d0 4d7cf0", 3, True)               # a coluna de luz
    t.linha([(15, 1), (15, 21)], "bff0ff 8fe0ff", 1, True)
    t.pontos([(11, 2), (12, 2), (11, 3), (19, 4), (20, 4), (20, 5), (10, 6), (19, 0), (19, 1), (22, 1)], "8fe0ff")
    return t


def tormenta():
    t = Tela(); lenho = "2a1d14 58422f 8a6e52"
    cabo(t, lenho, (14, 18))
    t.linha([(12, 19), (7, 16), (6, 10), (8, 5), (6, 1)], lenho, 3)       # galho de cima/esquerda
    t.linha([(13, 20), (19, 22), (26, 20), (29, 14), (28, 10)], lenho, 3)  # galho de baixo/direita
    t.linha([(7, 8), (3, 6), (2, 3)], lenho, 2)
    t.linha([(26, 20), (30, 22)], lenho, 2)
    for p in ((5, 24), (11, 20)): t.linha([p, (p[0] + 4, p[1] + 3)], "2f6a55 4a9878 7cc4a0", 2)
    raio = [(8, 7), (15, 11), (13, 14), (20, 11), (19, 16), (27, 11)]
    t.linha(raio, "e8b020 ffe372", 4, True)
    t.linha(raio, "ffffff fffbe0", 2, True)
    t.linha([(20, 11), (23, 4), (21, 3), (26, 1)], "ffe372 fff8c4", 2, True)
    t.pontos([(14, 6), (15, 7), (23, 18), (24, 17), (12, 2), (30, 5), (16, 17)], "fff09a")
    return t


def ventania():
    t = Tela(); madeira = "3f2a18 6e5030 9a7448"
    cabo(t, madeira, (17, 16))
    t.linha([(4, 25), (7, 28)], "7c8258 b4ba86", 2)
    t.linha([(8, 21), (11, 24)], "7c8258 b4ba86", 2)
    t.linha([(18, 20), (20, 24), (24, 25), (25, 29), (29, 30)], "1d4a48 2f726c 4a9890", 3)   # fitas
    t.linha([(22, 20), (27, 21), (28, 25), (31, 25)], "a89c6c cfc496 efe6bc", 2)
    bronze = "4e3620 80592f a87c44"
    t.linha([(3, 18), (29, 18)], bronze, 2)                              # a flecha do cata-vento
    t.poli([(0, 18), (5, 14), (5, 22)], "7a4028 b0653c d99060")
    t.poli([(26, 17), (31, 13), (31, 17)], "2c5547 4f9078 78bea0")
    verde = "24503f 47866e 6fb496"
    t.poli([(13, 10), (16, 3), (23, 0), (22, 3), (26, 3), (23, 6), (25, 8), (20, 11)], verde)   # asa de trás
    t.poli([(4, 9), (8, 6), (12, 8), (15, 11), (23, 14), (30, 13), (28, 16), (20, 17), (11, 17), (6, 13)], bronze)   # corpo
    t.poli([(12, 12), (19, 8), (30, 5), (28, 8), (31, 9), (26, 11), (27, 13), (20, 14)], "8a6234 bc8c4c e4b870")  # asa da frente
    t.linha([(16, 11), (26, 7)], verde, 2); t.linha([(18, 13), (24, 11)], verde, 1)
    t.poli([(4, 9), (0, 11), (5, 12)], "8a5a20 d9a040 ffd070")              # bico
    t.pontos([(8, 9), (9, 9), (8, 10), (9, 10)], "ffffff")                  # o olho aceso
    t.pontos([(7, 9), (7, 10), (10, 9), (10, 10), (8, 8), (9, 8), (8, 11), (9, 11)], "4ff0c8")
    t.pontos([(1, 6), (2, 6), (3, 6), (2, 3), (3, 3), (4, 3), (5, 4)], "a8f7dc")
    return t


def ossos():
    t = Tela(); osso = "8a7a54 c8b88c e8dcb4 fbf4da"; junta = "5e5238 8f8060 b0a482"
    cabo(t, osso, (13, 19))
    for x, y in ((3, 28), (13, 20)):
        t.disco(x - 1, y, 1.6, osso); t.disco(x, y + 1, 1.6, osso)
    for p in ((6, 22), (8, 20)): t.linha([p, (p[0] + 4, p[1] + 4)], "17181a 333438 55575c", 2)
    t.disco(17, 10, 6.6, "4f8a6c 7cc4a0 b4ecc8 e4fff0")                  # a lua, verde-fantasma, menor que a mão
    for x, y, r in ((14, 8, 1.5), (19, 12, 1.8), (19, 6, 1.0)): t.disco(x, y, r, "5f9c7c 7cb898 96d0ae")
    for dedo in ([(12, 20), (6, 17), (3, 11), (4, 5), (8, 2)], [(19, 21), (25, 19), (29, 13), (28, 6), (24, 2)], [(16, 20), (19, 17), (25, 15), (25, 11)]):
        t.linha(dedo, "241c14", 4, True)                                  # separa o osso da lua
        t.linha(dedo, osso, 2)
        for x, y in dedo[1:-1]: t.disco(x, y, 1.3, junta)
    t.poli([(11, 21), (14, 17), (20, 20), (15, 24)], osso)                # a palma
    t.pontos([(17, 0), (17, 1), (30, 2), (1, 1), (30, 23), (12, 14), (13, 14)], "8ff6da")
    return t


def familiares():
    t = Tela()
    cabo(t, "2e2014 55402a 7a5c3c", (9, 24), larg=4)
    t.linha([(4, 28), (8, 24)], "34521f 5a7c2c 82a83c", 2)
    chifre = "55402a 8a6e4a bc9e72"
    for s in (-1, 1):                                                     # galhada
        t.linha([(16 + s * 5, 23), (16 + s * 10, 22), (16 + s * 13, 16)], chifre, 2)
        t.linha([(16 + s * 10, 22), (16 + s * 14, 23)], chifre, 2)
    cervo = "4a3520 7a5a37 a4804f"; raposa = "8a3a12 cc6224 f08c40"; coruja = "3c3820 6e6638 9c9254"
    t.poli([(11, 22), (21, 22), (20, 28), (17, 31), (15, 31), (12, 28)], cervo)
    t.poli([(14, 26), (18, 26), (17, 30), (15, 30)], "8a6c48 bd9d72 dcc298")
    t.poli([(10, 13), (13, 16), (19, 16), (22, 13), (22, 20), (16, 23), (10, 20)], raposa)
    t.poli([(11, 19), (16, 21), (21, 19), (16, 23)], "bfa888 e8d8b8 fff4d8")
    t.linha([(9, 12), (23, 12)], "34521f 5a7c2c 82a83c", 2)
    t.poli([(10, 1), (13, 3), (19, 3), (22, 1), (22, 11), (10, 11)], coruja)
    for x in (13, 19):
        t.disco(x, 6, 2.3, "a89464 d8c48c f0e0a8")
    for y, xs in ((6, (13, 19)), (17, (13, 19)), (24, (13, 19))):
        for x in xs:
            t.pontos([(x - 1, y), (x, y)], "ffd23a"); t.pontos([(x, y + 1), (x - 1, y + 1)], "ff9a10")
    t.pontos([(15, 8), (16, 8), (16, 9), (15, 19), (16, 19), (15, 28), (16, 28)], "1a100a")
    t.pontos([(4, 6), (27, 4), (26, 10), (5, 17), (29, 27)], "ffc636")
    return t


def selo_sagrado():
    t = Tela(); bronze = "5e4c28 8f783c b89c50 dcc470"
    for pts in ([(15, 11), (7, 1)], [(17, 11), (25, 1)]): t.linha(pts, "3c241c 66443a 8c604e", 2)
    t.disco(16, 13, 3.0, bronze); t.apaga(16, 13, 1.2)
    t.poli([(12, 14), (20, 14), (20, 18), (27, 18), (27, 25), (20, 25), (20, 30), (12, 30), (12, 25), (5, 25), (5, 18), (12, 18)], "37382a 5a573b 7c7850")
    t.disco(16, 22, 8.0, bronze)
    t.disco(16, 22, 5.6, "3c3a26 55523a 6e6a48")
    t.disco(16, 22, 4.4, "8f783c c4a850 e8d488")
    t.linha([(16, 18), (16, 26)], "fff2b8 fffbe0", 2, True)
    t.linha([(13, 21), (19, 21)], "fff2b8 fffbe0", 2, True)
    t.pontos([(16, 15), (9, 22), (23, 22), (16, 29)], "f4e4a4")
    return t


def aurora():
    t = Tela(); ouro = "8a5c12 c4902a e8b83c ffdc6c"
    for pts in ([(15, 6), (9, 1)], [(17, 6), (23, 1)]): t.linha(pts, "3c2f18 6a542a 93783c", 2)
    for a in (-90, -126, -54, -158, -22):
        c, v = math.cos(math.radians(a)), math.sin(math.radians(a))
        meio = a in (-126, -54)
        p = lambda r: (round(min(29, max(2, 16 + c * r))), round(25 + v * r))
        t.linha([p(9), p(18 if a == -90 else 17)], "b89a62 e8d8aa fff6d4" if meio else "a8761e e8b83c ffe488", 2 if meio else 3)
    t.disco(16, 25, 8.6, ouro)
    t.disco(16, 25, 5.8, "d8a020 ffd254 fff0a0")
    t.disco(16, 25, 2.8, "fff0a0 fffbe0")
    t.m[25:, :] = 0
    t.poli([(1, 25), (30, 25), (30, 27), (1, 27)], "a8905c d8c494 f6ecc8")
    t.poli([(3, 28), (28, 28), (27, 30), (4, 30)], "4f3812 7a5a1c a07c30")
    return t


def eclipse():
    t = Tela()
    for p in ((15, 1), (15, 5)): t.poli([(p[0], p[1]), (p[0] + 2, p[1]), (p[0] + 2, p[1] + 3), (p[0], p[1] + 3)], "1c181e 3a3440 5b5364")
    y, x = np.mgrid[0:32, 0:32]
    d = lambda cx, cy: np.hypot(x - cx, y - cy)
    t.disco(16, 20, 7.0, "3a1060 5c1c98 7a2cc0")
    t.disco(16, 20, 4.2, "0c0810 120c18")
    t._por((d(14, 19) <= 11.2) & (d(17.6, 20.4) > 8.4) & ~((x > 19) & (y > 22)), "6b5320 a8883a d4b654 f4e290")
    t._por((d(18, 21) <= 11.2) & (d(14.4, 19.6) > 8.4) & ~((x < 13) & (y < 18)), "0e0b10 29232e 4e4458")
    t.pontos([(15, 19), (16, 19), (17, 20), (16, 21), (15, 20), (16, 20)], "f0d0ff")
    t.pontos([(14, 18), (18, 18), (18, 22), (14, 22), (16, 17), (13, 20), (19, 20), (16, 23)], "ac50f6")
    t.pontos([(2, 9), (29, 10), (27, 5), (5, 30), (30, 30)], "c884ff")
    return t


ICONES = {"cajado_aprendiz": aprendiz, "selo_sagrado": selo_sagrado, "cajado_erudito": erudito, "cajado_tormenta": tormenta,
          "cajado_ventania": ventania, "cajado_ossos": ossos, "cajado_familiares": familiares, "selo_aurora": aurora, "selo_eclipse": eclipse}


def icone(nome): return ICONES[nome]().imagem()


if __name__ == "__main__":
    import sys
    S = Image.new("RGB", (9 * 140, 200), (40, 40, 40))
    for i, n in enumerate(ICONES):
        im = icone(n)
        g = im.resize((128, 128), 0); S.paste(g, (i * 140 + 6, 6), g)
        S.paste((139, 139, 139), (i * 140 + 52, 150, i * 140 + 88, 186)); S.paste(im, (i * 140 + 54, 152), im)
    S.save(sys.argv[1])
