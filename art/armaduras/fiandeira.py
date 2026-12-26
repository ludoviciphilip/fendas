"""Fiandeira de Cordas, corte masculino (folha_bardos_novos.jpg, 6): túnica de linho cru com ferrugem e franjas, calça escura,
tear de madeira nas costas e fios sobre os olhos."""
import math
from bardos_kit import *


def peito_arte(x, y):
    a = abs(x)
    v = .3 + max(0, y - 17.0) * .42
    if a < v: return hexc(FRE) if a < .4 else hexc(FR)
    if a < v + .6: return hexc(LIC)
    for dx in (-1, 1):                                   # fios cruzados no peito
        if trilho(x, y, [(dx * 4.4, 22.6), (-dx * 3.2, 15.0)], .18): return hexc(FRC) if dx > 0 else hexc(LIC)


def aba(y0=4.4, y1=12.6):
    def t(faces):
        def p(f, u, v, W, H):
            if f not in faces: return hexc(LIE) if f in ("north", "south", "east", "west") else hexc(LI)
            y = y1 - (v + .5) / H * (y1 - y0)
            if y < y0 + 1.7:
                if u % 2: return None
                if y < y0 + acaso("fa", u, W) * 1.0: return None
                return hexc(LIC) if u % 4 == 0 else hexc(FRC)
            if y < y0 + 3.2: return hexc(FR) if (u + v) % 3 else hexc(FRE)
            if y < y0 + 3.7: return hexc(LIC)
            if y < y0 + 4.4 and u % 2: return hexc(FRE)
            if u in (0, W - 1): return hexc(FR)
            return hexc(LIE) if u % 5 == 3 else hexc(LIC) if u % 5 == 1 else hexc(LI)
        return p
    return t


def monta(A):
    c, p = A.caixa, A.par
    fios_dos_olhos(A)
    c("peito", "body", (-4.45, 12.6, -2.6), (4.45, 24.3, 2.6), mundo(-4.45, 4.45, 12.6, 24.3, linho(), peito_arte, ("north", "south")))
    c("peito", "body", (-4.6, 12.4, -2.8), (4.6, 14.4, 2.8), lambda f, u, v, W, H: hexc(COE) if f == "down" or v == H - 1 else hexc("4c382c") if v == 0 else hexc(CO))
    c("peito", "body", (1.2, 7.6, -3.3), (2.1, 13.0, -3.0), lambda f, u, v, W, H: hexc(FRC) if v > H - 3 else hexc(CO))
    tear(A)
    p("peito", "rightArm", (-8.33, 17.2, -2.33), (-3.7, 24.35, 2.33), mundo(-8.33, -3.7, 17.2, 24.35, linho(), lambda x, y: hexc(FR) if 20.2 < y < 21.4 else None, ("north", "south")))
    p("peito", "rightArm", (-8.6, 15.4, -2.55), (-3.72, 18.0, 2.55), ferrugem)
    p("peito", "rightArm", (-8.75, 14.2, -2.7), (-3.68, 16.0, 2.7), lambda f, u, v, W, H: None if f == "down" or (f != "up" and v > 0 and u % 2) else hexc(LIC) if u % 4 == 0 else hexc(LIE))

    p("calca", "rightLeg", (-4.2, .4, -2.3), (.16, 12.3, 2.3), lambda f, u, v, W, H: hexc(COE) if u % 4 == 0 else hexc(CO))
    c("calca", "body", (-4.6, 11.6, -2.75), (4.6, 12.7, 2.75), linho(LIE))
    pano = aba()
    for osso, s in (("saia_r", -1), ("saia_l", 1)):
        x0, x1 = sorted((s * .05, s * 4.9))
        c("calca", osso, (x0, 4.4, 2.5), (x1, 12.6, 2.95), pano(("south",)), [6, 0, 0], [0, 12.6, 2.6])
        x0, x1 = sorted((s * 4.45, s * 4.9))
        c("calca", osso, (x0, 4.4, -2.65), (x1, 12.6, 2.9), pano(("east", "west")), [0, 0, s * 7], [s * 4.45, 12.6, 0])
        x0, x1 = sorted((s * 1.0, s * 4.8))
        c("calca", osso, (x0, 4.4, -3.05), (x1, 12.6, -2.65), pano(("north",)), [-4, 0, 0], [0, 12.6, -2.7])

    p("bota", "rightLeg", (-4.35, .15, -2.55), (-.3, 5.4, 2.55), lambda f, u, v, W, H: hexc("4c382c") if v == 0 or (v % 3 == 1 and u % 2) else hexc(CO))
    p("bota", "rightLeg", (-4.45, 4.8, -2.65), (-.25, 5.8, 2.65), ferrugem)
    p("bota", "rightLeg", (-4.3, 0, -3.3), (-.4, 1.5, 2.6), lambda *a: hexc(COE))
    descola(A)
