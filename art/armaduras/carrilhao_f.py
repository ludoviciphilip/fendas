"""Carrilhão, corte feminino (folha_bardos_novos.jpg, 1): cobre esverdeado e bronze, saia em sino de placas com correntes,
ombreira rachada, campanário com um sino sobre a cabeça e uma corrente de sininhos no pulso."""
import math
from bardos_kit import *

FAIXAS = ((10.6, 9.6), (7.3, 6.3), (3.9, 2.9), (1.2, .2))     # arcos de bronze do sino


def saia_tinta(lado, s, y, meia):
    a = abs(s)
    for i, (y1, y0) in enumerate(FAIXAS):
        if y0 <= y <= y1:
            if y > y1 - .5: return hexc(BRC)
            if y < y0 + .5: return hexc(BRE)
            if int((s + 40) * PPU) % 5 == 0: return hexc(BRC)                    # rebites
            return hexc(VD) if acaso("f", int(s + 40), i) < .3 else hexc(BR)
    for x0 in (-4.6, -2.0, 2.0, 4.6):                                            # correntes que descem pelas placas
        q = elo(s, y, x0 * (1 + (12.9 - y) * .035))
        if q and y > 1.4: return q
    k = (s + 40) % 2.6                                                           # placas verticais de cobre velho
    if k < .5: return hexc(VDE)
    if k > 2.1: return hexc(VDC)
    r = acaso("pl", int((s + 40) / 2.6), int(y * 1.4))
    return hexc("7a5526") if r < .12 else hexc("2a5248") if r < .34 else hexc(VD)


def peitoral(x, y):
    a = abs(x)
    if 19.0 < y < 20.4: return hexc(BRC) if y > 19.9 else hexc(BR)
    if 13.6 < y < 19.0 and .9 < a < 1.8: return elo(a, y, 1.35)
    if 15.4 < y < 16.6 and a < 1.1: return (hexc(BRC) if y > 16.0 else hexc(BR))
    if y < 15.0 and a > 3.0: return hexc(VD)


def pulseira(A, osso_braco="leftArm"):
    """corrente de sininhos enrolada no pulso"""
    A.caixa("peito", osso_braco, (3.6, 14.3, -2.75), (8.75, 15.5, 2.75), bronze)
    for x, z, y in ((8.9, -1.8, 14.5), (8.9, 1.2, 14.2), (5.0, -3.0, 14.4), (7.4, -3.0, 13.9), (6.2, 3.0, 14.3)):
        sino(A, "peito", osso_braco, x, y, z, .75)


def monta(A):
    c, p = A.caixa, A.par
    capacete(A)
    campanario(A)
    # ---- peito: roupa escura, lenço, arreios de bronze
    c("peito", "body", (-4.45, 12.6, -2.6), (4.45, 24.3, 2.6), mundo(-4.45, 4.45, 12.6, 24.3, escuro, peitoral, ("north", "south")))
    p("peito", "body", (-4.2, 18.9, -3.3), (-.15, 21.9, -2.55), por(escuro, up=lambda *a: None))
    c("peito", "body", (-4.9, 22.4, -3.0), (4.9, 24.1, 3.0), lambda f, u, v, W, H: tom(hexc("2e2a27"), .12) if v == 0 else hexc("2e2a27") if (u + v) % 4 else hexc("1c1a18"))
    c("peito", "body", (-3.2, 20.4, -3.55), (3.2, 22.6, -3.0), lambda f, u, v, W, H: None if v >= H - 2 - min(u, W - 1 - u) * -1 and abs(u - (W - 1) / 2) > (H - v) * 2.2 else hexc("2e2a27"))
    ombreira(A)
    p("peito", "rightArm", (-8.33, 15.6, -2.33), (-3.7, 23.0, 2.33), escuro)
    c("peito", "rightArm", (-8.75, 14.2, -2.7), (-3.62, 18.4, 2.7), bronze)
    c("peito", "rightArm", (-8.95, 15.8, -2.9), (-3.55, 16.8, 2.9), verde)
    c("peito", "leftArm", (3.62, 14.2, -2.6), (8.6, 17.2, 2.6), verde)
    pulseira(A)

    # ---- calça: o sino de placas
    p("calca", "rightLeg", (-4.2, .4, -2.3), (.16, 12.3, 2.3), escuro)
    c("calca", "body", (-4.75, 11.7, -2.9), (4.75, 13.2, 2.9), bronze)
    c("calca", "body", (-1.0, 11.3, -3.4), (1.0, 13.4, -2.9), verde)
    cone(A, "calca", (4.7, 2.95, 2.95), (8.0, 6.2, 6.4), saia_tinta, 12.9, .2)
    # a boca do sino: um aro grosso que abre um pouco mais
    cone(A, "calca", (7.6, 5.75, 5.95), (8.55, 6.75, 6.95), lambda lado, s, y, m: hexc(BRC) if y > 2.0 else hexc(BRE) if y < .7 else hexc(VD) if int((s + 40) * PPU) % 6 < 2 else hexc(BR), 2.4, .15)

    # ---- botas
    p("bota", "rightLeg", (-4.35, .15, -2.55), (-.3, 5.0, 2.55), escuro)
    p("bota", "rightLeg", (-4.45, 4.4, -2.65), (-.25, 5.6, 2.65), bronze)
    p("bota", "rightLeg", (-4.3, 0, -3.3), (-.4, 1.6, 2.6), verde)
    descola(A)
