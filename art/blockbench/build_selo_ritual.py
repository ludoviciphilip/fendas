#!/usr/bin/env python3
"""Selo do ritual da Clériga Corrompida: estela flutuante de pedra noturna com o símbolo violeta aceso.

Clipes: idle (laço, flutua e gira devagar), hit (0,25) e quebra (0,6; racha em quatro e some).
Rodar: /usr/bin/python3 art/blockbench/build_selo_ritual.py
"""
import math
import sys

sys.dont_write_bytecode = True
import bandidos_kit as K
from build_dis_desbotados import hexc, rnd, tone

CY = 12.0  # centro da pedra (ela ocupa de y=2,5 a y=21,5: 1,2 bloco)
PEDRA, PRATA = hexc("2c2548"), hexc("9a94bc")
VIOLETA, CLARO = hexc("b04cff"), hexc("ecd0ff")


def simbolo(x, y):
    """olho do céu: losango, pupila, quatro raios e duas luas. Simétrico, sem parecer letra."""
    ax, ay = abs(x), abs(y - CY)
    if ax / 3.0 + ay / 4.2 <= .55:
        return CLARO                                   # pupila
    d = ax / 4.6 + ay / 6.4
    if .78 <= d <= 1.06:
        return VIOLETA                                 # losango
    if ax < .55 and 6.6 <= y - CY <= 8.6 or ax < .55 and 6.6 <= CY - y <= 8.6:
        return CLARO                                   # raios de cima e de baixo
    if ay < .55 and 4.9 <= ax <= 5.6:
        return CLARO                                   # pontas do lado
    if 3.6 <= ax <= 4.6 and 4.6 <= ay <= 6.6:
        return VIOLETA                                 # quatro estrelas nos cantos
    return None


def pedra(x0, x1, y0, y1, seed=0):
    """faces da frente e de trás leem o símbolo pela posição no mundo: os quatro cacos formam um desenho só."""
    def p(f, u, v, W, H):
        if f in ("north", "south"):
            x = x1 - (u + .5) / 2 if f == "north" else x0 + (u + .5) / 2
            y = y1 - (v + .5) / 2
            s = simbolo(x, y)
            if s:
                return (s, True)
            if abs(x) > 5.0 or y > y1 - .5 and y1 > 18 or y < y0 + .5 and y0 < 6:
                return tone(PRATA, -.25 if rnd(u, v // 2, seed) < .3 else 0)     # aro de prata velha
        col = tone(PEDRA, (0, .1, -.12, .04)[(u // 2 + v // 3 + seed) % 4])
        if f == "up":
            return tone(col, .25)
        if f == "down":
            return tone(col, -.3)
        if f in ("east", "west") and W > 3 and u in (W // 2 - 1, W // 2) and 2 < v < H - 3 and v % 4 != 3:
            return (VIOLETA, True)                     # veio aceso na lateral
        return col
    return p


def prata(seed=0):
    def p(f, u, v, W, H):
        return tone(PRATA, .18 if f == "up" or v == 0 else -.35 if f == "down" else -.15 if rnd(u, v, seed) < .3 else 0)
    return p


def luz(a, b):
    def p(f, u, v, W, H):
        return (b if f == "up" or u == 0 else a, True)
    return p


def model():
    m = K.Rig("selo_ritual")
    m.bone("root", None, (0, 0, 0))
    m.bone("selo", "root", (0, CY, 0))
    for n, piv in (("cacoA", (3.0, 16.0, 0)), ("cacoB", (-3.0, 16.0, 0)), ("cacoC", (3.0, 8.0, 0)), ("cacoD", (-3.0, 8.0, 0))):
        m.bone(n, "selo", piv)
    m.bone("coroa", "selo", (0, CY, 0))

    def bloco(bone, nome, x0, x1, y0, y1, z=2.4, seed=0):
        m.box(bone, nome, (x0, y0, -z), (x1, y1, z), pedra(x0, x1, y0, y1, seed))

    for bone, sx, alto in (("cacoA", 1, True), ("cacoB", -1, True), ("cacoC", 1, False), ("cacoD", -1, False)):
        faixas = ((0, 6.0, CY, 18.0), (0, 4.0, 18.0, 20.0), (0, 2.0, 20.0, 21.5)) if alto else \
                 ((0, 6.0, 6.0, CY), (0, 4.0, 4.0, 6.0), (0, 2.0, 2.5, 4.0))
        for i, (a, b, y0, y1) in enumerate(faixas):
            x0, x1 = sorted((a * sx, b * sx))
            bloco(bone, f"{bone}_{i}", x0, x1, y0, y1, 2.4 if i == 0 else 2.2 - .4 * i, seed=i + (sx > 0))
        # cantoneira de prata
        y = 17.6 if alto else 6.4
        m.cbox(bone, f"{bone}_canto", (6.2 * sx, y, 0), (1.4, 1.4, 5.6), prata(int(y)), rot=[0, 0, 45])
    m.cbox("cacoA", "ponta_alta", (0, 22.2, 0), (1.7, 1.7, 1.7), luz(VIOLETA, CLARO), rot=[0, 0, 45])
    m.cbox("cacoC", "ponta_baixa", (0, 1.6, 0), (1.5, 1.5, 1.5), luz(VIOLETA, CLARO), rot=[0, 0, 45])
    # coroa partida: quatro lascas que giram ao contrário
    for i, (x, z) in enumerate(((8.8, 0), (-8.8, 0), (0, 7.0), (0, -7.0))):
        m.cbox("coroa", f"lasca{i}", (x, CY - (5.6 if i < 2 else 7.6), z), (1.3, 3.6, 1.3), luz(VIOLETA, CLARO), rot=[0, 45, 0])
        m.cbox("coroa", f"lasca_aro{i}", (x, CY - (5.6 if i < 2 else 7.6), z), (2.0, .8, 2.0), prata(20 + i), rot=[0, 45, 0])
    return m


def frames(length, fn):
    grade = sorted(set(K.times(length)))
    return [(t, fn(t), {}) for t in grade]


def smooth(keys, t):
    for (t0, a), (t1, b) in zip(keys, keys[1:]):
        if t <= t1 + 1e-9:
            k = max(0.0, min(1.0, (t - t0) / (t1 - t0)))
            k = k * k * (3 - 2 * k)
            return a + (b - a) * k
    return keys[-1][1]


def idle(t):
    a = 2 * math.pi * t / 8.0
    return {"selo": {"p": [0, 1.1 * math.sin(2 * a), 0], "r": [0, 45.0 * t, 0]},
            "coroa": {"r": [0, -90.0 * t, 0], "p": [0, .7 * math.sin(3 * a), 0]}}


def hit(t):
    k = smooth([(0, 0), (1 / 24, 1), (3 / 24, -.4), (5 / 24, .15), (.25, 0)], t)
    pose = {"selo": {"r": [16 * k, 0, 9 * k], "p": [0, -.6 * k, 1.6 * k], "s": [1 + .1 * abs(k)] * 3},
            "coroa": {"s": [1 + .35 * abs(k)] * 3}}
    for n, sx, sy in (("cacoA", 1, 1), ("cacoB", -1, 1), ("cacoC", 1, -1), ("cacoD", -1, -1)):
        pose[n] = {"p": [.7 * sx * abs(k), .7 * sy * abs(k), 0]}
    return pose


def quebra(t):
    racha = smooth([(0, 0), (3 / 24, 1)], t)                  # racha e acende
    voa = max(0.0, (t - 3 / 24) / (.6 - 3 / 24))
    some = 1.0 if t < .375 else max(.01, 1 - (t - .375) / (.6 - .375))
    treme = math.sin(t * 90) * (1 - min(1.0, t / (4 / 24)))
    pose = {"selo": {"r": [0, 0, 6 * treme], "s": [1 + .18 * math.sin(math.pi * min(1.0, t / (4 / 24)))] * 3},
            "coroa": {"s": [(1 + 1.3 * voa) * some] * 3, "r": [0, 200 * voa, 0]}}
    for n, sx, sy, g in (("cacoA", 1, 1, 1.0), ("cacoB", -1, 1, 1.2), ("cacoC", 1, -1, .9), ("cacoD", -1, -1, 1.1)):
        x = sx * (.8 * racha + 8.0 * voa * g)
        y = sy * .8 * racha + (6.0 * sy + 5.0) * voa - 14.0 * voa * voa * g
        pose[n] = {"p": [x, y, 3.0 * voa * sx * sy], "r": [70 * voa * sy, 50 * voa * sx, -95 * voa * sx * g], "s": [some] * 3}
    return pose


def main():
    m = model()
    m.clips = {"idle": (8.0, "loop", frames(8.0, idle)), "hit": (.25, "hold", frames(.25, hit)),
               "quebra": (.6, "hold", frames(.6, quebra))}
    K.write(m, ("idle", "hit", "quebra"), ("lasca_aro", "cacoA_canto", "cacoB_canto", "cacoC_canto", "cacoD_canto"))


if __name__ == "__main__":
    main()
