"""Ícones 32x32 das cinco armas a vapor e das três flechas, desenhados à mão (traço a traço), em diagonal como os do jogo:
punho embaixo à esquerda, ponta no alto à direita; contorno escuro de 1 px e luz do alto à esquerda."""
import numpy as np
from PIL import Image, ImageDraw
from materiais import h

PAL = {
    "K": "120c08",
    "n": "4a2a16", "N": "6e4324", "m": "9a6636",            # nogueira
    "l": "8a6a1e", "L": "c4a040", "y": "f0d878",            # latão
    "f": "34363a", "F": "63686f", "g": "a3aab0", "w": "dfe4e8",   # ferro e aço
    "b": "70381a", "B": "a8602c", "o": "de9c52",            # bronze
    "c": "7a2e1c", "s": "d8d0bc", "S": "a89c84",            # couro, corda
    "r": "d8401c", "O": "ff8c1c", "Y": "ffd848",            # fogo
    "i": "4f9cc4", "I": "9fdcf0", "W": "f4fdff",            # gelo
    "p": "6a6468", "P": "9a949a", "q": "c4bec2",            # fumaça
}


def grade(linhas):
    """32 linhas de 32; o contorno é posto sozinho em volta do desenho"""
    assert len(linhas) == 32 and all(len(l) == 32 for l in linhas), [(i, len(l)) for i, l in enumerate(linhas) if len(l) != 32] or len(linhas)
    a = np.zeros((32, 32, 4), np.uint8)
    for y, l in enumerate(linhas):
        for x, c in enumerate(l):
            if c != ".": a[y, x] = [*h(PAL[c])[0], 255]
    return a


class Tela:
    def __init__(self):
        self.im = Image.new("RGBA", (32, 32)); self.d = ImageDraw.Draw(self.im)

    def cor(self, c): return (*h(PAL[c])[0], 255)
    def linha(self, p0, p1, c, w=1): self.d.line([p0, p1], fill=self.cor(c), width=w)
    def poli(self, pts, c): self.d.polygon(pts, fill=self.cor(c))
    def ret(self, x0, y0, x1, y1, c): self.d.rectangle([x0, y0, x1, y1], fill=self.cor(c))
    def disco(self, x0, y0, x1, y1, c): self.d.ellipse([x0, y0, x1, y1], fill=self.cor(c))
    def aro(self, x0, y0, x1, y1, c, w=1): self.d.ellipse([x0, y0, x1, y1], outline=self.cor(c), width=w)
    def pt(self, c, *ps):
        for p in ps: self.d.point(p, fill=self.cor(c))

    def fim(self):
        a = np.asarray(self.im).copy(); m = a[..., 3] > 0
        v = m.copy()
        v[1:] |= m[:-1]; v[:-1] |= m[1:]; v[:, 1:] |= m[:, :-1]; v[:, :-1] |= m[:, 1:]
        a[v & ~m] = (*h(PAL["K"])[0], 255)
        return Image.fromarray(a)


def arco_roldanas():
    t = Tela()
    # corda dupla entre as duas rodas
    t.linha((8, 29), (29, 8), "s"); t.linha((6, 27), (27, 6), "S")
    # braços de nogueira em curva, com o punho de couro e as chapas
    for a, b in (((6, 24), (6, 17)), ((6, 17), (9, 12)), ((9, 12), (12, 9)), ((12, 9), (17, 6)), ((17, 6), (24, 6))):
        t.linha(a, b, "n", 3)
    for a, b in (((5, 23), (5, 17)), ((5, 17), (11, 9)), ((11, 9), (17, 5)), ((17, 5), (23, 5))):
        t.linha(a, b, "N")
    t.poli([(7, 12), (11, 8), (14, 11), (10, 15)], "c"); t.linha((8, 12), (11, 9), "m")
    t.linha((6, 17), (8, 15), "L", 2); t.linha((15, 7), (17, 6), "L", 2)
    t.pt("g", (12, 13), (13, 12)); t.pt("F", (13, 13))
    # rodas com raios
    for cx, cy in ((7, 25), (25, 7)):
        t.aro(cx - 5, cy - 5, cx + 5, cy + 5, "l", 2)
        t.linha((cx - 3, cy), (cx + 3, cy), "L"); t.linha((cx, cy - 3), (cx, cy + 3), "L")
        t.pt("y", (cx - 3, cy - 3), (cx - 2, cy - 4), (cx - 4, cy - 2), (cx, cy))
    return t.fim()


def besta_manivela():
    t = Tela()
    # arco de ferro atravessado na ponta, corda em V
    t.linha((14, 4), (20, 6), "F", 2); t.linha((20, 6), (25, 11), "F", 3); t.linha((25, 11), (27, 17), "F", 2)
    t.linha((14, 3), (20, 5), "g"); t.linha((14, 4), (17, 14), "S"); t.linha((27, 17), (17, 14), "S")
    # trilho e coronha
    t.linha((9, 22), (26, 5), "N", 4); t.linha((10, 19), (25, 4), "m")
    t.poli([(1, 27), (5, 23), (9, 20), (12, 23), (8, 27), (5, 31)], "N"); t.linha((2, 26), (8, 21), "m"); t.linha((1, 27), (5, 31), "g", 2)
    t.linha((24, 3), (28, 7), "g", 2); t.pt("g", (29, 4), (28, 3))
    # pente alto
    t.poli([(10, 13), (14, 9), (19, 14), (15, 18)], "N"); t.linha((10, 13), (14, 9), "g", 2); t.linha((11, 13), (15, 17), "n"); t.linha((13, 11), (17, 15), "F")
    # roda da manivela
    t.disco(12, 19, 21, 28, "l"); t.disco(14, 21, 19, 26, "n"); t.linha((14, 21), (19, 26), "L"); t.linha((19, 21), (14, 26), "L")
    t.pt("y", (13, 21), (14, 20), (15, 19), (16, 23)); t.linha((17, 24), (23, 28), "F", 2); t.ret(23, 27, 25, 29, "m")
    return t.fim()


def revolver_engrenagens():
    t = Tela()
    # punho curvo
    t.poli([(2, 27), (5, 20), (9, 18), (13, 21), (10, 25), (8, 30), (4, 30)], "n"); t.linha((5, 21), (3, 27), "m", 2); t.linha((8, 23), (6, 28), "N", 2); t.pt("L", (7, 24))
    # armação de latão e guarda-mato
    t.poli([(8, 17), (13, 13), (20, 14), (18, 18), (13, 22)], "L"); t.linha((9, 17), (13, 13), "y")
    t.linha((14, 22), (17, 22), "l"); t.linha((17, 22), (19, 18), "l"); t.pt("g", (15, 20), (14, 20))
    # cano longo oitavado, vareta e mira
    t.linha((17, 13), (28, 3), "F", 3); t.linha((17, 11), (27, 2), "g"); t.linha((20, 15), (26, 9), "f", 1); t.pt("y", (28, 1), (29, 2))
    t.pt("K", (30, 3))
    # tambor grande com a engrenagem aparente
    t.disco(10, 9, 20, 19, "f"); t.linha((12, 10), (17, 9), "F")
    t.disco(10, 11, 18, 19, "l"); t.disco(11, 12, 17, 18, "L")
    t.pt("L", (14, 9), (14, 20), (9, 15), (19, 15), (10, 11), (18, 11), (10, 19), (18, 19))
    t.ret(13, 14, 15, 16, "n"); t.pt("y", (12, 13), (13, 12), (14, 15))
    # cão
    t.linha((9, 13), (6, 11), "F", 2); t.pt("g", (6, 10), (5, 10))
    return t.fim()


def arpao_vapor():
    t = Tela()
    # punho com tiras e caldeira de latão atrás
    t.poli([(2, 28), (4, 23), (8, 21), (11, 24), (8, 27), (6, 31)], "n"); t.linha((3, 26), (7, 29), "c"); t.linha((4, 24), (9, 26), "c")
    t.linha((6, 21), (11, 16), "L", 6); t.linha((5, 19), (10, 14), "y"); t.linha((5, 18), (10, 23), "f"); t.linha((8, 15), (13, 20), "f")
    t.linha((6, 15), (4, 12), "l"); t.ret(2, 10, 5, 11, "L")
    # couro, cano de ferro escuro e aros
    t.linha((11, 17), (14, 14), "c", 5); t.linha((13, 15), (25, 4), "f", 4); t.linha((13, 13), (23, 3), "F")
    for x, y in ((15, 13), (19, 9), (23, 6)):
        t.linha((x - 2, y - 2), (x + 1, y + 1), "L", 2)
    # arpão farpado na ponta
    t.linha((24, 6), (28, 2), "g", 1); t.poli([(30, 0), (30, 6), (28, 3), (24, 1)], "g"); t.pt("w", (30, 0), (29, 1), (28, 1))
    # carretel com a corrente
    t.disco(13, 16, 24, 27, "l"); t.disco(15, 18, 22, 25, "f"); t.pt("g", (16, 19), (18, 18), (21, 20), (21, 23), (18, 24), (16, 22))
    t.linha((14, 17), (23, 26), "n"); t.linha((23, 17), (14, 26), "n"); t.ret(17, 20, 19, 22, "L"); t.pt("y", (14, 19), (15, 17), (16, 16), (17, 16))
    return t.fim()


def morteiro_mao():
    t = Tela()
    # coronha grossa com cintas de couro e a soleira
    t.poli([(1, 24), (6, 19), (10, 21), (13, 20), (15, 23), (11, 27), (7, 31)], "n"); t.linha((2, 23), (8, 29), "c", 2); t.linha((6, 20), (11, 26), "c", 2)
    t.linha((1, 24), (7, 31), "F", 2); t.linha((4, 21), (9, 22), "N")
    # caixa do mecanismo, engrenagens e guarda-mato
    t.linha((11, 21), (18, 14), "N", 6); t.linha((13, 25), (16, 25), "F"); t.linha((16, 25), (18, 22), "F")
    for x, y in ((13, 20), (17, 17)):
        t.ret(x - 1, y - 1, x + 1, y + 1, "L"); t.pt("L", (x - 2, y), (x + 2, y), (x, y - 2), (x, y + 2)); t.pt("n", (x, y))
    t.linha((9, 17), (11, 19), "F", 2); t.pt("g", (8, 16), (9, 15))
    # cano de bronze com cintas
    t.linha((15, 15), (22, 8), "B", 8); t.linha((13, 12), (19, 6), "o", 2)
    for x, y in ((15, 14), (20, 9)):
        t.linha((x - 3, y - 4), (x + 3, y + 2), "b")
    # cabeça de fera com a boca aberta
    t.poli([(17, 6), (23, 1), (28, 0), (31, 3), (27, 6), (24, 9), (22, 11), (19, 8)], "B"); t.linha((19, 4), (28, 0), "o", 2)
    t.poli([(22, 11), (25, 9), (28, 7), (31, 10), (29, 13), (25, 14)], "B"); t.linha((25, 13), (30, 10), "b", 2)
    t.poli([(24, 9), (30, 4), (30, 8), (27, 9)], "f")
    t.pt("w", (25, 8), (27, 7), (29, 5), (28, 9), (30, 9)); t.pt("K", (23, 4), (30, 2)); t.pt("Y", (22, 5))
    return t.fim()


def _flecha(ponta, pena_c, pena_e, haste=("n", "N")):
    t = Tela()
    t.linha((5, 26), (23, 8), haste[0], 2); t.linha((5, 25), (22, 8), haste[1])
    # duas penas em cada lado do cabo
    t.poli([(4, 27), (1, 23), (6, 19), (10, 22)], pena_c); t.poli([(5, 28), (9, 31), (13, 26), (10, 22)], pena_e)
    t.linha((2, 23), (6, 27), pena_e); t.linha((6, 20), (10, 24), pena_e); t.linha((9, 30), (7, 26), pena_c); t.linha((12, 26), (10, 23), pena_c)
    ponta(t)
    return t.fim()


def flecha_fogo():
    def p(t):
        # cesto de ferro com a brasa e a labareda para trás
        t.poli([(19, 8), (24, 3), (29, 8), (24, 13)], "f"); t.poli([(22, 8), (24, 6), (27, 8), (24, 11)], "O"); t.pt("Y", (24, 8), (25, 8), (24, 9))
        t.linha((19, 8), (24, 13), "F"); t.linha((24, 3), (29, 8), "F"); t.linha((21, 6), (26, 11), "f")
        t.poli([(19, 6), (21, 1), (22, 5), (25, 0), (24, 4), (20, 8)], "O"); t.pt("Y", (21, 4), (22, 4), (23, 3)); t.pt("r", (18, 4), (25, 0), (16, 8), (27, 2))
    return _flecha(p, "s", "S")


def flecha_gelo():
    def p(t):
        t.poli([(19, 9), (22, 3), (31, 0), (28, 9), (22, 12)], "I"); t.poli([(22, 8), (29, 1), (25, 9)], "W")
        t.linha((22, 12), (28, 9), "i"); t.linha((19, 9), (30, 1), "W")
        t.linha((21, 4), (17, 3), "I"); t.linha((27, 11), (28, 15), "I"); t.pt("W", (17, 3), (28, 15), (16, 8), (24, 15))
    return _flecha(p, "W", "I", ("f", "F"))


def flecha_fumaca():
    def p(t):
        # pote de cobre com bocal, soltando fumaça
        t.linha((19, 12), (25, 6), "B", 7); t.linha((17, 10), (22, 5), "o"); t.linha((18, 9), (24, 15), "n"); t.linha((22, 5), (28, 11), "n")
        t.linha((26, 5), (28, 3), "B", 3); t.pt("K", (29, 2))
        t.disco(11, 2, 17, 8, "P"); t.disco(15, 0, 21, 5, "q"); t.disco(8, 7, 12, 11, "p"); t.pt("q", (12, 3), (13, 3), (16, 1)); t.pt("p", (15, 7), (21, 3))
    return _flecha(p, "f", "K")


ICONES = {f.__name__: f for f in (arco_roldanas, besta_manivela, revolver_engrenagens, arpao_vapor, morteiro_mao, flecha_fogo, flecha_gelo, flecha_fumaca)}


def icone(nome):
    return ICONES[nome]()
