"""Carrilhão, corte masculino (folha_bardos_novos.jpg, 4): casaco de placas até abaixo do joelho, arcos de bronze, correntes,
ombreira rachada e o campanário sobre a cabeça."""
import math
from bardos_kit import *
from carrilhao_f import pulseira

FAIXAS = ((9.8, 8.6), (5.6, 4.4))


def aba(y0=3.0, y1=12.6):
    def t(faces, ombro=False):
        def p(f, u, v, W, H):
            if f not in faces: return hexc(VDE) if f in ("north", "south", "east", "west") else hexc(BR)
            y = y1 - (v + .5) / H * (y1 - y0)
            for a1, a0 in FAIXAS + ((y0 + 1.2, y0),):
                if a0 <= y <= a1:
                    if y > a1 - .5: return hexc(BRC)
                    if y < a0 + .5: return hexc(BRE)
                    return hexc(VD) if u % 4 == 1 else hexc(BR)
            if W > 5 and u == W // 2: return hexc(FEC) if v % 3 else hexc(FE)
            if u in (0, W - 1): return hexc(VDE)
            r = acaso("ab", u // 3, v // 3, W)
            return hexc("7a5526") if r < .1 else hexc("2a5248") if r < .35 else hexc(ESC) if u % 5 == 4 else hexc(VD) if (u // 3) % 2 else hexc(ES)
        return p
    return t


def peitoral(x, y):
    a = abs(x)
    if y > 21.4 and a < (y - 21.4) * .9: return hexc(ES)
    if a < .45 and y > 13.6: return hexc(BRC) if int(y * 2) % 4 == 0 else hexc(BR)
    if .9 < a < 2.0 and y > 14.0: return hexc(VD) if a > 1.4 else hexc(VDC)
    if 18.0 < y < 19.2: return hexc(BRC) if y > 18.7 else hexc(BR)
    if 14.0 < y < 18.0 and 2.6 < a < 3.6: return elo(a, y, 3.1)


def monta(A):
    c, p = A.caixa, A.par
    capacete(A)
    campanario(A)
    c("peito", "body", (-4.45, 12.6, -2.6), (4.45, 24.3, 2.6), mundo(-4.45, 4.45, 12.6, 24.3, escuro, peitoral, ("north", "south")))
    c("peito", "body", (-4.8, 22.6, -2.95), (4.8, 24.1, 2.95), verde)
    c("peito", "body", (-1.1, 15.4, -3.1), (1.1, 17.4, -2.65), bronze)
    ombreira(A)
    p("peito", "rightArm", (-8.33, 15.6, -2.33), (-3.7, 23.0, 2.33), escuro)
    p("peito", "rightArm", (-8.6, 18.6, -2.6), (-3.7, 19.8, 2.6), bronze)
    c("peito", "rightArm", (-8.75, 14.2, -2.7), (-3.62, 17.4, 2.7), verde)
    c("peito", "rightArm", (-8.95, 15.2, -2.9), (-3.55, 16.2, 2.9), bronze)
    c("peito", "leftArm", (3.62, 14.2, -2.6), (8.6, 17.4, 2.6), verde)
    pulseira(A)

    p("calca", "rightLeg", (-4.2, .4, -2.3), (.16, 12.3, 2.3), escuro)
    c("calca", "body", (-4.75, 11.6, -2.9), (4.75, 13.0, 2.9), bronze)
    c("calca", "body", (-1.0, 11.2, -3.45), (1.0, 13.3, -2.9), verde)
    pano = aba()
    for osso, s in (("saia_r", -1), ("saia_l", 1)):
        x0, x1 = sorted((s * .05, s * 5.1))
        c("calca", osso, (x0, 3.0, 2.5), (x1, 12.6, 3.0), pano(("south",)), [7, 0, 0], [0, 12.6, 2.6])
        x0, x1 = sorted((s * 4.45, s * 4.95))
        c("calca", osso, (x0, 3.0, -2.7), (x1, 12.6, 2.95), pano(("east", "west")), [0, 0, s * 8], [s * 4.45, 12.6, 0])
        x0, x1 = sorted((s * 1.3, s * 5.0))
        c("calca", osso, (x0, 3.0, -3.1), (x1, 12.6, -2.65), pano(("north",)), [-5, 0, 0], [0, 12.6, -2.7])

    p("bota", "rightLeg", (-4.4, .15, -2.6), (-.28, 6.0, 2.6), verde)
    p("bota", "rightLeg", (-4.55, 5.2, -2.75), (-.2, 6.4, 2.75), bronze)
    p("bota", "rightLeg", (-4.5, 1.8, -2.7), (-.22, 2.6, 2.7), bronze)
    p("bota", "rightLeg", (-4.3, 0, -3.3), (-.4, 1.6, 2.6), escuro)
    descola(A)
