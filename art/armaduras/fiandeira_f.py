"""Fiandeira de Cordas, corte feminino (folha_bardos_novos.jpg, 3): linho cru e ferrugem, faixas na diagonal, franjas,
tear de madeira nas costas e fios que descem sobre os olhos."""
import math
from bardos_kit import *


def diagonal(x, y):
    """as faixas do vestido: ferrugem em diagonal, do quadril direito até a barra esquerda"""
    d = y - (6.6 - x * .62)
    if -1.7 < d < 1.3: return hexc(FRC) if d > .8 else hexc(FRE) if d < -1.2 else (hexc(LI) if abs(d + .2) < .26 and int((x + 40) * 2) % 3 else hexc(FR))
    d2 = y - (2.9 - x * .5)
    if -.8 < d2 < .6: return hexc(FR) if int((x + 40) * 2) % 2 else hexc(FRE)


def saia_tinta(lado, s, y, meia):
    a = abs(s)
    x = s if lado != "s" else (meia if s < 0 else -meia)
    q = franja(s, y, .2, 2.0)
    if q is not False: return q
    if lado == "f" and y < 9.4 and -.3 - (9.4 - y) * .1 < s < 1.2 + (9.4 - y) * .16:        # a fenda escura com barra
        return hexc(CO) if int((s + 40) * 2) % 3 else hexc("241712")
    d = diagonal(x, y)
    if d: return d
    if y < 3.0 and y > 2.3: return hexc(FRE)
    k = (s + 40) % 2.4
    return hexc(LIE) if k < .5 else hexc(LIC) if k > 1.9 else hexc(LI)


def busto(x, y):
    a = abs(x)
    topo = 20.0 + min(a, 2.8) * .8
    if y > topo: return ""
    if y > topo - .6: return hexc(FR)


def corpete(x, y):
    d = y - (17.6 + x * .75)
    if -1.2 < d < 1.1: return hexc(FRC) if d > .6 else hexc(FR)
    if abs(x) < 1.0 and y > 19.0: return hexc(FRE) if abs(x) > .5 else hexc(FR)


def manga(f, u, v, W, H):
    y = 19.6 - (v + .5) / PPU
    if f == "down": return hexc(LIE)
    if f == "up": return hexc(LIC)
    if y < 15.6:
        if u % 2: return None
        return hexc(LIC) if u % 4 == 0 else hexc(FRC)
    if 16.3 < y < 17.3: return hexc(FR) if int(y * 2) % 2 else hexc(FRE)
    return linho()(f, u, v, W, H)


def monta(A):
    c, p = A.caixa, A.par
    fios_dos_olhos(A)
    # ---- peito
    c("peito", "body", (-4.3, 19.0, -2.32), (4.3, 24.3, 2.32), mundo(-4.3, 4.3, 19.0, 24.3, linho(), corpete, ("north", "south")))
    c("peito", "body", (-4.45, 12.8, -2.6), (4.45, 20.0, 2.6), mundo(-4.45, 4.45, 12.8, 20.0, linho(), corpete, ("north", "south")))
    p("peito", "body", (-4.3, 18.4, -3.45), (-.1, 21.8, -2.5), por(mundo(-4.3, -.1, 18.4, 21.8, linho(), lambda x, y: busto(x, y) or corpete(x, y), ("north",)), up=lambda *a: None))
    c("peito", "body", (-4.6, 12.4, -2.8), (4.6, 14.6, 2.8), lambda f, u, v, W, H: hexc(COE) if f == "down" or v == H - 1 else hexc("4c382c") if v == 0 else hexc(CO))
    for x, h in ((1.5, 5.4), (2.4, 6.8)):          # pontas do cinto
        c("peito", "body", (x, 13.0 - h, -3.25 - x * .04), (x + .7, 13.0, -2.95 - x * .04), lambda f, u, v, W, H: hexc(FRC) if v > H - 3 else hexc(CO))
    tear(A)
    p("peito", "rightArm", (-8.33, 18.4, -2.33), (-3.7, 24.35, 2.33), mundo(-8.33, -3.7, 18.4, 24.35, linho(), lambda x, y: hexc(FR) if 20.6 < y < 21.6 else None, ("north", "south")))
    p("peito", "rightArm", (-8.8, 13.0, -2.75), (-3.68, 19.6, 2.75), manga)
    p("peito", "rightArm", (-9.3, 12.0, -2.2), (-8.6, 18.0, 2.2), lambda f, u, v, W, H: None if f in ("up", "down") or (u % 2) else (hexc(LIC) if u % 4 == 0 else hexc(LIE)), [0, 0, -6], [-8.6, 18.0, 0])

    # ---- calça e saia
    p("calca", "rightLeg", (-4.2, .4, -2.3), (.16, 12.3, 2.3), lambda f, u, v, W, H: hexc(COE) if u % 3 == 0 else hexc(CO))
    c("calca", "body", (-4.6, 11.6, -2.75), (4.6, 12.7, 2.75), linho(LIE))
    cone(A, "calca", (4.7, 2.9, 2.85), (7.6, 5.0, 6.2), saia_tinta, 12.8, .2)
    # segundo pano, curto e inclinado, com franja: a sobressaia
    cone(A, "calca", (4.95, 3.15, 3.1), (6.7, 4.4, 5.2), lambda lado, s, y, m: (lambda q: q if q is not False else (hexc(FR) if y < 9.9 - s * .35 else hexc(LIC) if (s + 40) % 2 < .6 else hexc(LI)))(franja(s, y, 7.0 - s * .35, 1.6)) if y > 7.0 - s * .35 else None, 12.8, 5.0)

    p("bota", "rightLeg", (-4.35, .15, -2.55), (-.3, 4.6, 2.55), lambda f, u, v, W, H: hexc("4c382c") if v == 0 or (v % 3 == 1 and u % 2) else hexc(CO))
    p("bota", "rightLeg", (-4.45, 4.0, -2.65), (-.25, 4.9, 2.65), ferrugem)
    p("bota", "rightLeg", (-4.3, 0, -3.3), (-.4, 1.5, 2.6), lambda *a: hexc(COE))
    descola(A)
