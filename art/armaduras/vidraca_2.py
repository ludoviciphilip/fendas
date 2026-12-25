"""Vidraça Partida, corte masculino (visual 2): manto preto fechado até o tornozelo, pedra lavrada com pátina, rosácea atrás
do elmo, roseta de vidro no peito e um estandarte de vitral do cinto à barra."""
import math
from kit import *
from vidraca_f import mundo, cor_do_caco, descola, tecido, VIDRO, CHUMBO
from vidraca import vitral
from vidraca_2_f import disco, vidro

PANO, PANO2, VAO = "252220", "181615", "070508"
P, P2, PC, PATINA = "4d4941", "302d28", "726d60", "3f5a52"


def pedra(sem=0):
    return placa(P, PATINA, .13, sem)


def dentes(base, fundo=7, sem=0):
    """barra em farrapos: línguas compridas de larguras desiguais, só nas faces em pé"""
    def t(f, u, v, W, H):
        if f == "down": return None
        if f != "up":
            k = (u + sem) // 3
            corte = acaso("d", sem, k, f) * fundo + abs((u + sem) % 3 - 1) * 1.5
            if v >= H - corte: return None
        return base(f, u, v, W, H)
    return t


def lavrada(sem=0):
    """bloco de pedra entalhado: moldura clara, miolo afundado com losangos em relevo"""
    def t(f, u, v, W, H):
        if f == "down": return hexc(P2)
        verde = acaso("p", sem, u // 3, v // 2, f) < .16
        base = hexc(PATINA) if verde else hexc(P)
        if u == 0 or v == 0: return tom(hexc(PC), 0 if not verde else -.15)
        if u == W - 1 or v == H - 1: return hexc(P2)
        if f != "up" and W > 4 and H > 4:
            if u in (1, W - 2) or v in (1, H - 2): return tom(base, -.45)
            k, j = (u + v) % 4, (u - v) % 4
            return hexc(PC) if k == 0 else tom(base, -.3) if j == 2 else base
        return base
    return t


def monta(A):
    c, p = A.caixa, A.par

    # ---- elmo: cela de pedra com o vão em forma de capuz, tampa, tira da testa e a rosácea
    cela = desenho(["llllllllllllllllll", "pppppppppppppppppp", "ppppppppppppppppp.", "ppppbkkkkkkkkbpppp", "pppbkkkkkkkkkkbppp",
                    "pppbkkkkkkkkkkbppp", "pppbkkkkkkkkkkbppp", "pppbkkkkkkkkkkbppp", "pppbkkkkkkkkkkbppp", "pppbkkkkkkkkkkbppp",
                    "pppbkkkkkkkkkkbppp", "ppppbkkkkkkkkbpppp", "pppppbkkkkkkbppppp", "ppppppbkkkkbpppppp", "pppppppbkkbppppppp",
                    "pppppppppppppppppp", "dddddddddddddddddd"],
                   {"l": PC, "p": P, "k": VAO, "d": P2, "b": "2a2723"}, base=liso(P))
    c("elmo", "head", (-4.6, 23.7, -5.0), (4.6, 32.4, 4.8), por(pedra(2), north=cela))
    c("elmo", "head", (-5.1, 31.9, -5.4), (5.1, 33.0, 5.1), lavrada(1))
    c("elmo", "head", (-4.0, 32.9, -4.4), (4.0, 34.0, 4.0), pedra(5))
    c("elmo", "head", (-1.0, 30.2, -5.75), (1.0, 34.3, -5.2), por(liso(P2), north=desenho(["cccc", "cppc", "cppc", "cppc", "cppc", "cppc", "cppc", "cccc"], {"c": PC, "p": P2})))
    p("elmo", "head", (-5.35, 23.6, -2.2), (-4.55, 29.0, 3.4), pedra(8))
    c("elmo", "head", (-10.2, 20.0, 5.6), (10.2, 40.4, 6.1), disco(10.4, 0, 30.2, (PC, PATINA)))
    c("elmo", "head", (-1.0, 27.0, 4.7), (1.0, 29.4, 5.7), pedra(3))                    # haste

    # ---- peito: túnica, gola de correntes de pedra, roseta no peito e cinto
    c("peito", "body", (-4.4, 13.0, -2.5), (4.4, 24.2, 2.5), mundo(-4.4, 4.4, 13.0, 24.2, tecido(2, PANO)))
    cx, cy = 0, 19.6

    def roseta(f, x, y):
        """quatro vidraças grandes e um âmbar no meio"""
        if x is None or f != "north": return hexc(P2)
        dx, dy = x - cx, y - cy
        d = abs(dx) + abs(dy) * .95                    # losango
        if d > 4.3: return None
        if d > 3.75: return hexc(PC if dy > 0 else P)
        if d > 3.4 or abs(dx) < .28 or abs(dy) < .28:
            if d > 1.5: return hexc(CHUMBO)
        if d < 1.2: return (hexc("ffd66e"), True) if d < .6 else hexc("d08c2e")
        if d < 1.6: return hexc(CHUMBO)
        cor = "rubi" if (dx > 0) == (dy > 0) else "safira"
        return vidro(cor, x, y, cx + math.copysign(1.4, dx), cy + math.copysign(1.4, dy))
    c("peito", "body", (-4.3, 15.6, -3.2), (4.3, 23.6, -2.6), mundo(-4.3, 4.3, 15.6, 23.6, roseta))
    gola = desenho(["cpcpcpcpcpcpcpcpcp", "pkpkpkpkpkpkpkpkpk", "  cpcpcpcpcpcpcp  ", "     cpcpcpcp     "], {"c": PC, "p": P, "k": P2})
    c("peito", "body", (-4.7, 22.5, -3.6), (4.7, 24.5, -3.05), por(liso(P2), north=gola))
    c("peito", "body", (-4.6, 23.4, -3.1), (4.6, 24.8, 3.2), pedra(9))
    c("peito", "body", (-3.6, 16.6, 2.4), (3.6, 23.2, 3.0), lavrada(4))
    c("peito", "body", (-4.85, 13.7, -3.45), (4.85, 16.1, 3.3), lavrada(6))
    c("peito", "body", (-1.7, 13.4, -4.1), (1.7, 16.5, -3.4), por(pedra(1), north=desenho(
        ["cccccc", "cppppc", "cpkkpc", "cpkkpc", "cppppc", "cccccc"], {"c": PC, "p": P, "k": VAO})))

    # ---- ombros em blocos lavrados com tiras penduradas, mangas, braçadeiras e luvas
    p("peito", "rightArm", (-10.6, 22.4, -3.3), (-4.0, 25.2, 3.3), lavrada(2))
    p("peito", "rightArm", (-9.9, 25.0, -2.6), (-4.9, 27.0, 2.6), lavrada(7))
    p("peito", "rightArm", (-10.9, 21.8, -3.6), (-4.05, 22.7, 3.6), pedra(4))
    p("peito", "rightArm", (-10.3, 18.6, -2.9), (-8.4, 22.0, 2.9), rasgado(pedra(6), 4, 3, 2))
    p("peito", "rightArm", (-8.35, 12.8, -2.32), (-3.7, 23.0, 2.32), couro(PANO2))
    p("peito", "rightArm", (-8.8, 19.0, -2.7), (-3.72, 22.0, 2.7), rasgado(mundo(-8.8, -3.72, 19.0, 22.0, tecido(5, PANO)), 3, 9, 2))
    p("peito", "rightArm", (-9.3, 14.2, -2.9), (-3.74, 18.3, 2.9), lavrada(9))
    p("peito", "rightArm", (-9.5, 17.9, -3.1), (-3.76, 18.9, 3.1), pedra(2))
    p("peito", "rightArm", (-8.6, 11.5, -2.55), (-3.72, 13.8, 2.55), couro("2c231d"))

    # ---- calça: manto em duas metades (peça única no quadril), estandarte de vitral e pedra nos lados
    p("calca", "rightLeg", (-4.25, .4, -2.32), (.16, 12.3, 2.32), liso(PANO2, False))
    c("calca", "body", (-4.6, 11.4, -2.8), (4.6, 13.6, 2.8), couro(PANO))
    base = tecido(0, PANO)

    def manto(f, x, y):
        if x is not None and y < 3.4 and y > 2.0: return hexc(PC if y > 3.0 else P if int((x + 20) * 2) % 4 else PATINA)
        return base(f, x, y)
    aneis = [(12.8, 10.2, 4.7, 3.0, 3.1), (10.4, 7.8, 5.05, 3.7, 3.9), (8.0, 5.4, 5.45, 4.8, 4.9),
             (5.6, 3.0, 5.9, 6.1, 6.2), (3.2, .5, 6.5, 7.6, 7.5)]
    for i, (y1, y0, m, fr, co) in enumerate(aneis):
        g = .03 * (i % 2)
        ef = max(.7, fr - (aneis[i - 1][3] if i else fr) + .5)
        ec = max(.7, co - (aneis[i - 1][4] if i else co) + .5)

        def corta(t, sem, i=i):
            return dentes(t, 7, sem) if i == 4 else t
        for osso, x0, x1 in (("saia_r", -m, .75), ("saia_l", -.75, m)):
            z = -fr - g - (.06 if osso == "saia_l" else 0)
            c("calca", osso, (x0, y0, z), (x1, y1, z + ef), corta(mundo(x0, x1, y0, y1, manto), 3))
            a, b = (x0 + .12, .7) if osso == "saia_r" else (-.7, x1 - .12)
            zc = co + g + (.16 if osso == "saia_l" else .1)
            c("calca", osso, (a, y0 + .02, zc - ec), (b, y1 - .02, zc), corta(mundo(a, b, y0, y1, manto), 11))
        for osso, s in (("saia_r", -1), ("saia_l", 1)) if i else ():          # no quadril quem fecha o flanco é a pedra lavrada
            a, b = sorted((s * (m + .05), s * (m - .9)))
            c("calca", osso, (a - g, y0 + .04, -fr + .55), (b + g, y1 - .04, co - .4), corta(mundo(a, b, y0, y1, manto, -fr, co), 7))
    # estandarte: a metade direita na saia_r, a esquerda na saia_l, o mesmo desenho atravessando as duas
    va = vitral([(-1.4, 11.2, "rubi"), (1.7, 10.4, "safira"), (-.9, 7.6, "safira"), (1.4, 6.6, "rubi", True), (-.8, 3.8, "vinho"), (2.6, 3.6, "ambar"),
                 (-2.6, 9.4, "vinho"), (.6, 8.8, "ambar", True), (2.8, 8.4, "safira"), (-2.4, 5.6, "rubi"), (.9, 4.4, "safira")])

    def estandarte(f, x, y):
        if x is None: return hexc(P2)
        if f != "north": return hexc(PANO)
        ax = abs(x)
        baixo = 2.6 + ax * .72                                   # termina em bico
        if y < baixo: return None
        if y < baixo + .7 or ax > 3.35: return hexc(PC if y > 7 else P)
        if y < baixo + 1.05 or ax > 3.05: return hexc(CHUMBO)
        return va(x, y)
    for osso, x0, x1 in (("saia_r", -3.8, .05), ("saia_l", -.05, 3.8)):
        for y0, y1, z in ((2.4, 3.2, -7.95), (3.2, 5.6, -6.55), (5.6, 8.0, -5.25), (8.0, 10.4, -4.15), (10.4, 13.3, -3.55)):   # colado na frente de cada anel
            c("calca", osso, (x0, y0, z - (.03 if osso == "saia_l" else 0)), (x1, y1, z + .45), mundo(x0, x1, y0, y1, estandarte))
    p("calca", "saia_r", (-5.9, 9.6, -3.5), (-3.9, 12.8, 3.2), lavrada(3), [0, 0, -5], [-4.8, 12.8, 0])

    # pano pendurado atrás, do cinto ao manto, terminando em bico
    def atras(f, x, y):
        if x is None: return hexc(P2)
        if f != "south": return hexc(PANO2)
        baixo = 3.6 + abs(x) * .8
        if y < baixo: return None
        if y < baixo + .7 or abs(x) > 2.1: return hexc(PC if y > 8 else P)
        return hexc(PANO2) if abs(x) > .4 else hexc("2c2a26")
    for osso, x0, x1 in (("saia_r", -2.7, .05), ("saia_l", -.05, 2.7)):
        for y0, y1, z in ((3.4, 5.6, 6.3), (5.6, 8.0, 5.0), (8.0, 10.4, 4.0), (10.4, 13.4, 3.3)):
            z += .06 if osso == "saia_l" else 0
            c("calca", osso, (x0, y0, z), (x1, y1, z + .4), mundo(x0, x1, y0, y1, atras))

    # ---- botas
    p("bota", "rightLeg", (-4.4, .1, -2.55), (-.35, 5.0, 2.55), couro("33261d"))
    p("bota", "rightLeg", (-4.6, 4.2, -2.75), (-.3, 5.2, 2.75), pedra(7))
    p("bota", "rightLeg", (-4.5, 0, -4.2), (-.45, 1.8, 2.7), couro("3a2a20"))
    descola(A)
