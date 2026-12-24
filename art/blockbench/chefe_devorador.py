#!/usr/bin/env python3
"""devorador_selva: fera-planta de quatro patas — flor carnívora como cabeça, mandíbulas com presas,
casca e musgo no corpo, raízes nas pernas e três cipós com espinhos.
Alvo: docs/concept/ref_raw/enemy_jungle_devourer_1.webp. Frente = -Z, direita do bicho = +X."""
import math
import sys

sys.dont_write_bytecode = True
import chefes_kit as C
from chefes_kit import (Boss, add, bake, bevel, ease, euler, lerp, mmul, mt, mv, rnd, rot, set_rot, sub, tone,
                        track, unit, hexc, wave, flat, lit, sphere)
import bandidos_kit as K


# ================================================================ pintura
def bark(h="55664a", moss=.3, sh=0.0):
    """casca: sulcos verticais em 3 valores, quina clara e musgo que escorre do topo."""
    c, mo = hexc(h), hexc("82a83c")

    def p(f, u, v, W, H, s):
        k = (u + (1 if rnd(s, f, u // 2, v // 4) < .3 else 0) + s) % 4
        col = tone(c, (.08, .02, -.03, -.16)[k])
        if rnd(s, f, u // 2, v // 3) < .14:
            col = tone(col, -.18)
        drip = int(H * moss * (.15 + .85 * rnd(s, f, u // 2, "m")) * .8) if moss else 0
        if moss and (f == "up" or (f != "down" and v < drip)):
            if f != "up" or rnd(s, u // 2, v // 2, "t") < moss + .25:
                col = tone(mo, (-.2, .0, .16, -.08)[int(rnd(s, f, u, v // 2) * 4)])
                if f != "up" and v == drip - 1:
                    col = tone(mo, -.35)
        return tone(bevel(col, f, u, v, W, H, .24, -.32), sh)
    return p


def leaves(h="6f9a34", ragged=True):
    """tufo de folhas: aglomerados 2x2 claros e escuros, borda recortada."""
    c = hexc(h)

    def p(f, u, v, W, H, s):
        if ragged and f == "down":
            return None
        if ragged and f != "up" and H > 3:
            d = int(H * .6 * rnd(s, f, u // 2, "d"))
            if v >= H - d - (u % 2):
                return None
        r = rnd(s, f, (u + v // 2) // 2, v // 2)
        col = tone(c, -.3 if r < .2 else -.12 if r < .42 else .2 if r > .8 else .06)
        if (u + v) % 3 == 0:
            col = tone(col, -.12)
        if f == "up":
            col = tone(col, .1)
        return col
    return p


def root(h="8d6a44"):
    c = hexc(h)

    def p(f, u, v, W, H, s):
        k = (u + v // 2 + s) % 3
        col = tone(c, (.18, -.05, -.3)[k])
        if rnd(s, f, u, v // 2) < .12:
            col = tone(hexc("7d9a42"), -.05)
        return tone(col, .1 if f == "up" else -.3 if f == "down" else 0)
    return p


def vine(h="648a38"):
    """cipó: anéis de casca verde com ventre mais claro."""
    c = hexc(h)

    def p(f, u, v, W, H, s):
        col = tone(c, -.2 if v % 5 == 4 else .08 if v % 5 == 0 else 0)
        if rnd(s, f, u // 2, v // 2) < .2:
            col = tone(col, -.2)
        if f == "south":
            col = tone(col, .12)
        if u == 0 and W > 2:
            col = tone(col, .2)
        elif u == W - 1 and W > 2:
            col = tone(col, -.24)
        return col
    return p


def horn(h="e6c6a0", base="9a5a50"):
    """espinho/presa: raiz avermelhada, ponta clara."""
    a, b = hexc(base), hexc(h)

    def p(f, u, v, W, H, s):
        t = v / max(1, H - 1)
        col = tuple(round(x) for x in lerp(list(b), list(a), max(0, t - .35) / .65))
        if u == 0:
            col = tone(col, .25)
        elif u == W - 1 and W > 1:
            col = tone(col, -.22)
        return col
    return p


def fang(up):
    """presa: clara na ponta, rosada na raiz (up = ponta para cima)."""
    a, b = hexc("b06a62"), hexc("f6ead0")

    def p(f, u, v, W, H, s):
        t = v / max(1, H - 1)
        if not up:
            t = 1 - t
        col = tuple(round(x) for x in lerp(list(b), list(a), max(0, t - .5) * 2))
        return tone(col, .15 if u == 0 else -.2 if u == W - 1 and W > 1 else 0)
    return p


def flesh(h="a82c48", dark="5a1428", glow=0.0):
    """carne da boca: sulcos radiais e gotas claras."""
    c, d = hexc(h), hexc(dark)

    def p(f, u, v, W, H, s):
        r = rnd(s, f, u // 2, v // 2)
        col = d if (u + s) % 4 == 3 else tone(c, -.15 if r < .25 else .16 if r > .82 else 0)
        col = bevel(col, f, u, v, W, H, .2, -.3)
        if glow and r > 1 - glow and (u + s) % 4 != 3:
            return (tone(hexc("ff5a78"), .12 * (u % 2)), True)
        return col
    return p


def petal(part=(0.0, 1.0)):
    """pétala serrilhada em degraus: miolo vermelho-rosado, veias, borda verde musgo."""
    red, pink, deep, edge = hexc("b8304e"), hexc("e0607a"), hexc("6e1a34"), hexc("8aa54a")

    def half(t):  # meia largura (0..1) ao longo da pétala, t = 0 base, 1 ponta
        keys = ((0, .42), (.14, .58), (.3, .86), (.42, .78), (.52, 1.0), (.66, .9), (.74, .64), (.84, .56),
                (.9, .34), (1.0, .14))
        for (a, x), (b, y) in zip(keys, keys[1:]):
            if t <= b:
                return y if t > (a + b) / 2 else x
        return keys[-1][1]

    def p(f, u, v, W, H, s):
        if f not in ("north", "south"):
            return None
        uu = W - 1 - u if f == "south" else u
        t = part[0] + (part[1] - part[0]) * (1 - (v + .5) / H)
        x = abs((uu + .5) / W * 2 - 1)
        h = half(t)
        if x > h:
            return None
        rim = h - x < 3.6 / W or t > .9
        if f == "south":
            col = tone(hexc("5c7a38"), .14 if x < .1 else -.2 if rnd(s, uu // 2, v // 2) < .25 else 0)
            return tone(edge, .1) if rim else col
        if rim:
            return tone(edge, (.15, -.05, -.22)[int(rnd(s, uu // 2, v // 2) * 3)])
        if h - x < 6.6 / W or t > .8:
            return tone(deep, .12 * ((uu + v) % 2))
        col = red
        if x < .09 or abs(x - (.12 + t * .42)) < .07:
            col = pink
        elif rnd(s, uu // 2, v // 2) < .22:
            col = tone(red, -.24)
        elif t < .3:
            col = tone(red, -.12)
        elif rnd(s, uu // 2, v // 2, "l") > .86:
            col = pink
        return col
    return p


BARK = bark("5a5e42", .3)
BARK_M = bark("68684a", .65)
BARK_D = bark("413f30", .12)
BARK_L = bark("7d7a58", .35)
ROOT = root()
ROOT_D = root("6a4c34")


# ================================================================ modelo
F = (0.0, 27.0, -17.0)  # centro da flor
PETALS = (0, 50, 102, 154, 206, 258, 310)
VINE_N = 6
VINES = {"vineBack": dict(at=(0.0, 30.0, 11.0), parent="body", seg=7.6, w=4.2),
         "vineR": dict(at=(7.5, 28.0, -1.0), parent="chest", seg=7.4, w=3.4),
         "vineL": dict(at=(-7.5, 28.0, -1.0), parent="chest", seg=7.4, w=3.4)}
FRONT = dict(sh=(9.5, 32.5, -4.0), el=(16.5, 19.5, -.5), an=(16.0, 4.0, -12.5))
HIND = dict(hp=(7.0, 27.5, 11.0), kn=(12.5, 17.5, 7.5), an=(12.5, 4.5, 20.0))
LIFT = 7.5                  # tronco, cabeça e cipós sobem sobre as pernas
HEAD = 1.24                 # a flor é a silhueta: cabeça ampliada em torno do pescoço


def chain_names(base):
    return [base] + [f"{base}{i}" for i in range(1, VINE_N)]


def build():
    m = Boss("devorador_selva")
    m.bone("root", None, (0, 0, 0))
    m.bone("body", "root", (0, 21, 8))
    m.bone("chest", "body", (0, 23, 2))
    m.bone("mouth", "chest", (0, 27, -10))
    m.bone("jawLower", "mouth", (0, 24.5, -14))
    for i, a in enumerate(PETALS):
        m.bone(f"petal{i}", "mouth", F, rest=(-13, 0, a))
    for side, s in (("right", 1), ("left", -1)):
        mir = lambda p: (p[0] * s, p[1], p[2])
        m.bone(f"{side}Arm", "root", mir(FRONT["sh"]))
        m.bone(f"{side}Forearm", f"{side}Arm", mir(FRONT["el"]))
        m.bone(f"{side}Paw", f"{side}Forearm", mir(FRONT["an"]))
        m.bone(f"{side}Leg", "root", mir(HIND["hp"]))
        m.bone(f"{side}Shin", f"{side}Leg", mir(HIND["kn"]))
        m.bone(f"{side}Foot", f"{side}Shin", mir(HIND["an"]))
    for base, v in VINES.items():
        parent = v["parent"]
        x, y, z = v["at"]
        for i, n in enumerate(chain_names(base)):
            m.bone(n, parent, (x, y + i * v["seg"], z))
            parent = n
        m.bones[parent]["len"] = v["seg"]

    # ---------------- tronco: massa de casca em blocos tortos, ombros mais altos que a anca
    c = "chest"
    m.cb(c, "peito", (0, 24.0, -2.0), (16.0, 13.0, 12.0), BARK_D, k=.7)
    m.cb(c, "corcova", (0, 31.6, -.4), (13.0, 5.0, 10.0), BARK, [-8, 0, 0])
    m.cb(c, "esterno", (0, 18.4, -4.0), (10.0, 4.0, 7.6), ROOT_D, [10, 0, 0])
    for s, S in ((1, "r"), (-1, "l")):
        m.cb(c, f"ombro{S}", (8.8 * s, 27.0, -3.2), (7.6, 10.0, 10.0), BARK_M, [6, 8 * s, -12 * s])
        m.cb(c, f"ombro_topo{S}", (7.6 * s, 33.0, -1.8), (7.0, 3.6, 7.6), BARK_L, [-4, -10 * s, -18 * s])
        m.cb(c, f"flanco{S}", (7.8 * s, 21.6, 1.8), (3.6, 7.6, 7.0), BARK, [0, -10 * s, 8 * s])
        m.cb(c, f"ombro_folhas{S}", (10.0 * s, 31.2, -3.6), (8.6, 6.0, 9.2), leaves(), [0, 6 * s, -24 * s], k=.8)
    m.cb(c, "dorso_folhas", (0, 34.6, .4), (11.0, 3.6, 8.6), leaves("7ca83a"), [-6, 0, 0])
    b = "body"
    m.cb(b, "cintura", (0, 21.4, 6.4), (10.6, 9.0, 8.0), BARK_D)
    m.cb(b, "anca", (0, 21.6, 12.4), (13.0, 10.6, 9.0), BARK, [4, 0, 0])
    m.cb(b, "lombo", (0, 27.2, 9.2), (9.6, 3.6, 9.0), BARK_M, [8, 0, 0])
    m.cb(b, "garupa", (0, 26.0, 15.2), (8.0, 4.0, 5.0), BARK_L, [-18, 0, 0])
    m.cb(b, "rabicho", (0, 21.0, 18.2), (5.0, 5.0, 4.0), ROOT_D, [-30, 0, 0])
    m.cb(b, "lombo_folhas", (0, 29.4, 8.0), (10.6, 3.4, 8.4), leaves("6f9a34"), [6, 0, 0])
    for s, S in ((1, "r"), (-1, "l")):
        m.cb(b, f"anca_lado{S}", (6.6 * s, 22.4, 11.4), (3.4, 8.4, 7.4), BARK_M, [0, 8 * s, -10 * s])
        m.cb(b, f"lombo_folhas{S}", (5.6 * s, 26.6, 10.4), (5.0, 5.0, 7.6), leaves("5f8a30"), [0, 0, -30 * s])
    # samambaias eriçadas no dorso
    for i, (bone, x, y, z, tx, ty, tz) in enumerate((("chest", 3, 34, 2, 6.5, 42, 5.5), ("chest", -4, 34, 0, -8, 41, 2),
                                                   ("chest", 0, 35, 3, -1, 40.5, 8), ("body", -3.5, 29, 9, -7, 35, 13),
                                                   ("body", 3.5, 29, 12, 6, 34, 17.5))):
        m.seg(bone, f"samambaia{i}", (x, y - 1, z), (tx, ty, tz), 5.0, .8, leaves("8ab83e"), ext=.4)
    # raízes enroladas no corpo e fios pendurados
    for i, (bone, p0, p1) in enumerate((("chest", (9.5, 32, -6), (12.6, 25, 1)), ("chest", (12.6, 25, 1), (9, 18, 3)),
                                       ("chest", (-6, 34, -5), (-12.8, 28, -2)), ("chest", (-12.8, 28, -2), (-10, 19, -6)),
                                       ("chest", (-8, 22, -8.4), (3, 17.6, -8.6)), ("chest", (4, 34.6, -5.6), (9.6, 31, -7.6)),
                                       ("body", (7, 27, 6), (8.6, 19, 13)), ("body", (-4, 29.6, 5), (-8.4, 22, 9)),
                                       ("body", (-8.4, 22, 9), (-6, 17, 15)))):
        m.seg(bone, f"raiz{i}", p0, p1, 1.5, 1.5, ROOT if i % 2 else ROOT_D, ext=.5, k=.75)
    for i, (bone, x, y, z, ln) in enumerate((("chest", 6, 18.4, -6, 7), ("chest", -5, 18.0, -3, 8.5), ("chest", -9, 20, 2, 6),
                                           ("body", 4, 17, 8, 6.5), ("body", -5, 17, 12, 5.5))):
        m.cb(bone, f"cipo_solto{i}", (x, y - ln / 2, z), (2.2, ln, .5), leaves("5c7c30"), [0, 20 * (i % 3), 0])

    # ---------------- pescoço
    m.seg("mouth", "pescoco", (0, 26.5, -6), (0, 27, -15), 9.6, 9.6, BARK_D, ext=.6)
    m.cb("mouth", "pescoco_folhas", (0, 32.0, -9.4), (9.0, 3.0, 5.0), leaves(), [-20, 0, 0])
    for s, S in ((1, "r"), (-1, "l")):
        m.seg("mouth", f"pescoco_raiz{S}", (5.6 * s, 31, -6), (4.4 * s, 22, -15), 1.6, 1.6, ROOT, ext=.4)

    # ---------------- flor: sete pétalas em volta da boca (cada uma no seu osso)
    fx, fy, fz = F
    for i, a in enumerate(PETALS):
        n = f"petal{i}"
        big = 1.0 if i == 0 else .92 if i in (1, 6) else .96
        ln, w = 19.6 * big, 13.4 * big
        z = fz + .2 + (i % 2) * .5
        y0 = fy + 4.6
        cut_ = .5
        m.cb(n, f"petala{i}", (fx, y0 + ln * cut_ / 2, z), (w, ln * cut_, 1.1), petal((0, cut_)), k=1.2)
        m.cb(n, f"petala_ponta{i}", (fx, y0 + ln * (cut_ + (1 - cut_) / 2) - .2, z - 1.6), (w, ln * (1 - cut_) + .6, 1.1),
             petal((cut_, 1.0)), [-24, 0, 0], [fx, y0 + ln * cut_, z], k=1.15)
        m.cb(n, f"petala_dorso{i}", (fx, y0 + ln * .3, z + 1.0), (w * .34, ln * .46, 1.2), BARK_D, k=.5)
        m.cb(n, f"petala_base{i}", (fx, fy + 6.6, fz + 1.2 + (i % 2) * .4), (w * .56, 5.6, 1.4), BARK_M)
        m.cb(n, f"petala_nervura{i}", (fx, fy + 8.0, fz - .5), (1.3, 7.6, .9), flesh("c84060", "8c2442"))

    # ---------------- cabeça: mandíbula de cima, garganta acesa
    h = "mouth"
    m.cb(h, "goela_fundo", (0, 27.0, -15.8), (11.0, 11.0, 2.4), flesh("6e1830", "3a0a1c"), k=.6)
    m.cb(h, "goela_luz", (0, 26.6, -17.6), (7.4, 6.8, 1.4), lit("ff4a6c", "ffd0d8"))
    m.cb(h, "goela_halo", (0, 26.6, -17.0), (9.6, 9.0, 1.0), flesh("c22c50", "7a1832", .6))
    for s, S in ((1, "r"), (-1, "l")):
        m.cb(h, f"goela_lado{S}", (5.4 * s, 26.6, -18.6), (2.0, 8.4, 4.4), flesh("8e2040", "4a0e22"), [0, -18 * s, 0])
    # capuz superior inclinado (boca escancarada)
    up = [21, 0, 0]
    piv = [0, 30, -14]
    m.cb(h, "maxila", (0, 33.4, -20.0), (11.6, 4.8, 11.6), BARK_M, up, piv)
    m.cb(h, "maxila_topo", (0, 36.4, -18.6), (8.6, 2.0, 8.4), BARK_L, up, piv)
    m.cb(h, "maxila_bico", (0, 32.4, -26.4), (8.6, 3.6, 2.0), bark("8a4a50", .7), up, piv)
    m.cb(h, "maxila_ceu", (0, 30.6, -20.4), (10.0, 1.4, 11.0), flesh(), up, piv)
    m.cb(h, "maxila_labio", (0, 31.0, -26.9), (11.0, 1.6, 1.2), flesh("d04668", "90203c"), up, piv)
    for i, (x, ln, z) in enumerate(((-4.5, 5.2, -26.4), (-2.2, 3.2, -26.8), (0.0, 2.6, -26.9), (2.2, 3.2, -26.8),
                                   (4.5, 5.2, -26.4), (-5.1, 3.4, -23.4), (5.1, 3.4, -23.4), (-5.1, 2.8, -20.4),
                                   (5.1, 2.8, -20.4))):
        m.cb(h, f"presa_s{i}", (x, 29.6 - ln * .3, z), (1.5, ln * .6, 1.4), fang(False), up, piv)
        m.cb(h, f"presa_sp{i}", (x, 29.6 - ln * .78, z), (.8, ln * .4, .8), fang(False), up, piv)
    for s, S in ((1, "r"), (-1, "l")):
        m.cb(h, f"bochecha{S}", (6.6 * s, 31.4, -17.6), (2.6, 6.0, 6.6), BARK, [0, 0, -18 * s])

    j = "jawLower"
    m.cb(j, "mandibula", (0, 20.6, -20.0), (10.6, 3.8, 11.0), BARK_M)
    m.cb(j, "queixo", (0, 18.4, -19.0), (7.6, 1.8, 8.0), BARK_D)
    m.cb(j, "lingua_base", (0, 22.9, -19.6), (9.2, 1.2, 10.4), flesh())
    m.cb(j, "lingua", (0, 23.8, -20.2), (3.8, .9, 8.6), flesh("e0607a", "a82c48"))
    m.cb(j, "labio", (0, 22.6, -25.6), (10.4, 1.8, 1.2), flesh("d04668", "90203c"))
    for i, (x, ln, z) in enumerate(((-4.1, 5.0, -24.9), (-1.9, 3.0, -25.3), (1.9, 3.0, -25.3), (4.1, 5.0, -24.9),
                                   (-4.6, 3.2, -21.8), (4.6, 3.2, -21.8), (-4.6, 2.6, -18.8), (4.6, 2.6, -18.8))):
        m.cb(j, f"presa_i{i}", (x, 23.0 + ln * .3, z), (1.5, ln * .6, 1.4), fang(True))
        m.cb(j, f"presa_ip{i}", (x, 23.0 + ln * .78, z), (.8, ln * .4, .8), fang(True))
    for s, S in ((1, "r"), (-1, "l")):
        m.seg(j, f"mand_raiz{S}", (5.6 * s, 22.4, -15), (4.6 * s, 18.6, -24), 1.3, 1.3, ROOT_D, ext=.3)
    m.bones["jawLower"]["rest"] = [-20, 0, 0]

    # ---------------- pernas: blocos de casca em degraus, raízes em volta, garras
    for side, s in (("right", 1), ("left", -1)):
        S = side[0]
        sh, el, an = [(p[0] * s, p[1], p[2]) for p in (FRONT["sh"], FRONT["el"], FRONT["an"])]
        arm, fore, paw = f"{side}Arm", f"{side}Forearm", f"{side}Paw"
        m.seg(arm, f"braco{S}", sh, el, 5.0, 5.4, BARK_D)
        m.seg(arm, f"braco_casca{S}", lerp(sh, el, .15), lerp(sh, el, .72), 6.6, 6.8, BARK_M, ext=.3, roll=8 * s)
        m.cb(arm, f"cotovelo{S}", (el[0] + .6 * s, el[1] + .4, el[2] + 1.6), (6.6, 6.0, 5.0), BARK, [24, 0, 0])
        m.seg(fore, f"antebraco{S}", el, an, 4.6, 4.8, BARK_D)
        m.seg(fore, f"antebraco_casca{S}", lerp(el, an, .28), lerp(el, an, .58), 6.2, 6.2, BARK, ext=.3, roll=-10 * s)
        m.seg(fore, f"antebraco_bloco{S}", lerp(el, an, .66), lerp(el, an, .94), 8.6, 8.2, BARK_L, ext=.5)
        m.seg(arm, f"raiz_b{S}a", (sh[0] + 4.4 * s, sh[1] + 1, sh[2] - 3), (el[0] - 2 * s, el[1] + 1, el[2] - 4.2), 1.5, 1.5,
              ROOT, ext=.4, k=.7)
        m.seg(fore, f"raiz_b{S}b", (el[0] - 2 * s, el[1] + 1, el[2] - 4.0), (an[0] + 4.2 * s, 9.4, an[2] - .4), 1.5, 1.5,
              ROOT, ext=.4)
        m.seg(fore, f"raiz_b{S}c", (el[0] + 3.4 * s, el[1] - 1, el[2] - 1.0), (an[0] - 2.6 * s, 8.0, an[2] - 4.2), 1.3, 1.3,
              ROOT_D, ext=.4)
        m.seg(fore, f"raiz_b{S}d", (an[0] + 4.3 * s, 10, an[2] - .2), (an[0] + 3.6 * s, 3.6, an[2] - 4.0), 1.2, 1.2,
              ROOT, ext=.3)
        m.cb(paw, f"pata_f{S}", (an[0], 2.6, an[2] - .8), (8.4, 5.2, 7.6), BARK)
        m.cb(paw, f"pata_f_topo{S}", (an[0], 5.4, an[2] - 1.6), (6.4, 1.6, 5.0), BARK_L, [-10, 0, 0])
        for i, dx in enumerate((-3.1, 0, 3.1)):
            x = an[0] + dx
            m.cb(paw, f"dedo_f{S}{i}", (x, 2.0, an[2] - 5.6), (2.5, 3.0, 3.6), BARK_L, [12, -dx * 4, 0])
            m.cb(paw, f"garra_f{S}{i}", (x + dx * .14, .8, an[2] - 8.0), (1.6, 1.6, 2.2), ROOT, [0, -dx * 5, 0])

        hp, kn, ha = [(p[0] * s, p[1], p[2]) for p in (HIND["hp"], HIND["kn"], HIND["an"])]
        leg, shin, foot = f"{side}Leg", f"{side}Shin", f"{side}Foot"
        m.seg(leg, f"coxa{S}", hp, kn, 5.2, 6.0, BARK_D)
        m.seg(leg, f"coxa_casca{S}", lerp(hp, kn, .06), lerp(hp, kn, .72), 6.4, 7.2, BARK_M, ext=.3, roll=6 * s)
        m.seg(shin, f"canela{S}", kn, ha, 4.0, 4.2, BARK_D)
        m.seg(shin, f"canela_casca{S}", lerp(kn, ha, .45), lerp(kn, ha, .92), 6.6, 6.6, BARK_L, ext=.4)
        m.seg(leg, f"raiz_t{S}a", (hp[0] + 4.0 * s, hp[1] + 1, hp[2] - 3), (kn[0] + 2.0 * s, kn[1], kn[2] - 3.6), 1.4, 1.4,
              ROOT, ext=.4)
        m.seg(shin, f"raiz_t{S}b", (kn[0] + 2.0 * s, kn[1], kn[2] - 3.4), (ha[0] + 3.4 * s, 6.0, ha[2] - 1), 1.3, 1.3,
              ROOT_D, ext=.4)
        m.cb(foot, f"pata_t{S}", (ha[0], 2.4, ha[2] - .8), (6.8, 4.8, 6.6), BARK)
        for i, dx in enumerate((-2.4, 0, 2.4)):
            x = ha[0] + dx
            m.cb(foot, f"dedo_t{S}{i}", (x, 1.7, ha[2] - 4.8), (1.9, 2.6, 2.8), BARK_L, [12, -dx * 4, 0])
            m.cb(foot, f"garra_t{S}{i}", (x, .7, ha[2] - 6.8), (1.3, 1.4, 1.8), ROOT)

    # ---------------- cipós com espinhos (construídos para cima; as chaves dão a curva)
    for base, v in VINES.items():
        x, y, z = v["at"]
        L = v["seg"]
        for i, n in enumerate(chain_names(base)):
            w = v["w"] * (1 - .11 * i)
            y0 = y + i * L
            m.cb(n, f"{base}_seg{i}", (x, y0 + L / 2, z), (w, L + 1.4, w), vine("5f8434" if i % 2 else "6e963c"))
            for k in range(2 if i in (1, 3) else 1):
                side = (i + k) % 4
                dx, dz = ((1, 0), (0, 1), (-1, 0), (0, -1))[side]
                ty = y0 + L * (.3 + .45 * k)
                base_pt = (x + dx * w * .45, ty, z + dz * w * .45)
                tip = (x + dx * (w * .5 + 2.6), ty + 1.6, z + dz * (w * .5 + 2.6))
                m.seg(n, f"{base}_espinho{i}_{k}", base_pt, tip, 1.3, 1.3, horn(), ext=.2, k=.8)
        n = chain_names(base)[-1]
        end = y + VINE_N * L
        for k, dx in enumerate((1.0, -1.0)):
            m.seg(n, f"{base}_ponta{k}", (x, end - 2.0, z), (x + dx * 2.6, end - 3.2, z), 1.2, 1.2, horn(), ext=.3)
        m.seg(n, f"{base}_bico_a", (x, end - .4, z), (x, end + 3.2, z + .6), 2.2, 2.2, horn("d8a888", "7c4038"), ext=.4)
        m.seg(n, f"{base}_bico_b", (x, end + 3.0, z + .5), (x, end + 5.8, z + 2.4), 1.2, 1.2, horn("f4e0bc", "b06858"), ext=.3)
    # ---------------- cabeça grande e tronco alto
    head = ("mouth", "jawLower") + tuple(f"petal{i}" for i in range(len(PETALS)))
    upper = ("body", "chest") + head + tuple(n for base in VINES for n in chain_names(base))
    center = (0.0, 27.0, -11.0)

    def moved(p, k, d):
        return [center[i] + (p[i] - center[i]) * k + d[i] for i in range(3)]

    for bone in upper:
        k, d = (HEAD, (0, LIFT + .5, -1.0)) if bone in head else (1.0, (0, LIFT, 0))
        for c_ in m.cubes:
            if c_["bone"] == bone:
                c_["frm"], c_["to"] = moved(c_["frm"], k, d), moved(c_["to"], k, d)
                if c_["pivot"]:
                    c_["pivot"] = moved(c_["pivot"], k, d)
        m.bones[bone]["pivot"] = moved(m.bones[bone]["pivot"], k, d)

    return m


# ================================================================ pose
def vine_keys(pairs):
    return [float(v) for p in pairs for v in p]


# (yaw, pitch) por segmento. yaw 0 = frente, +90 = +X, 180 = atrás
V_BACK = vine_keys(((180, 30), (180, 46), (180, 66), (180, 100), (180, 142), (180, 188)))
V_R = vine_keys(((96, 14), (84, -2), (62, -12), (40, -10), (22, 4), (-4, 28)))
V_L = vine_keys(((-112, 40), (-132, 24), (-146, 4), (-160, 6), (-170, 30), (-182, 62)))

BASE = dict(root_r=[0, 0, 0], root_p=[0, 0, 0], body_r=[0, 0, 0], body_p=[0, 0, 0], chest_r=[0, 0, 0],
            head_r=[-2, 0, 0], head_p=[0, 0, 0], jaw=0.0, pet=0.0, petl=0.0, petz=0.0, core=1.0,
            fr=[0, 0, 0], fl=[0, 0, 0], br=[0, 0, 0], bl=[0, 0, 0], frp=0.0, flp=0.0, brp=0.0, blp=0.0,
            vb=V_BACK, vr=V_R, vl=V_L, st=1.0, lift_v=0.0,
            # só dos golpes novos (neutros nos clipes antigos)
            sb=1.0, sc=1.0, sh=1.0, xr=1.0, xl=1.0, vfl=2.6, gnd=0.0, hgnd=0.0, frr=0.0, flr=0.0, brr=0.0, blr=0.0, pu=0.0, piso=0.0)


def Q(**k):
    return {**BASE, **k}


def pairs(v):
    return [sphere(v[i], v[i + 1]) for i in range(0, len(v), 2)]


HEADS = ("mouth", "jawLower") + tuple(f"petal{i}" for i in range(len(PETALS)))


def lift_head(m, pose):
    """a flor nunca fura o chão: sobe a cabeça o quanto for preciso."""
    low = C.low_of(m, pose, lambda c: c["bone"] in HEADS)
    if low < 0:
        PM = m.world(pose)["chest"][0]
        p = pose["mouth"].get("p", [0, 0, 0])
        pose["mouth"]["p"] = add(p, mv(mt(PM), [0, -low, 0]))


def swell(pose, q):
    """incha/encolhe: sb = barriga (tronco), sc = peito, sh = cabeça (totais; os filhos compensam o pai)."""
    b, c, h = q["sb"], q["sc"], q["sh"]
    if abs(b - 1) < 1e-4 and abs(c - 1) < 1e-4 and abs(h - 1) < 1e-4:
        return
    v = lambda k: [k, k, 1 + (k - 1) * .65]
    B, K_, H = v(b), v(c), v(h)
    pose["body"]["s"] = B
    pose["chest"]["s"] = [a / x for a, x in zip(K_, B)]
    pose["mouth"]["s"] = [a / x for a, x in zip(H, K_)]
    for base, par in (("vineBack", B), ("vineR", K_), ("vineL", K_)):
        old = pose[base].get("s", [1.0, 1.0, 1.0])
        pose[base]["s"] = [a / x for a, x in zip(old, par)]


def world_s(m, pose):
    """como Model.world, mas com a escala (herdada pelos filhos, como no jogo)."""
    out = {}

    def get(n):
        if n in out:
            return out[n]
        b = m.bones[n]
        M, t = get(b["parent"]) if b["parent"] else (C.I3, [0, 0, 0])
        a = pose.get(n, {})
        R = euler([r + s for r, s in zip(b["rest"], a.get("r", (0, 0, 0)))])
        sc = a.get("s", (1, 1, 1))
        R = [[R[i][j] * sc[j] for j in range(3)] for i in range(3)]
        piv, pos = b["pivot"], a.get("p", (0, 0, 0))
        rp = mv(R, piv)
        out[n] = (mmul(M, R), add(mv(M, [piv[i] + pos[i] - rp[i] for i in range(3)]), t))
        return out[n]
    for n in m.bones:
        get(n)
    return out


def low_s(m, pose, bones):
    w = world_s(m, pose)
    return min(add(mv(w[c["bone"]][0], p), w[c["bone"]][1])[1] for c in m.cubes if c["bone"] in bones for p in m.corners(c))


def rest_head(m, pose, k):
    low = low_s(m, pose, HEADS)
    PM = m.world(pose)["chest"][0]
    pose["mouth"]["p"] = add(pose["mouth"].get("p", [0, 0, 0]), mv(mt(PM), [0, -low * k, 0]))


def posefn(m):
    def f(q, prev):
        pose = {"root": {"r": list(q["root_r"]), "p": list(q["root_p"])},
                "body": {"r": list(q["body_r"]), "p": list(q["body_p"])}, "chest": {"r": list(q["chest_r"])},
                "mouth": {"r": list(q["head_r"]), "p": list(q["head_p"])}, "jawLower": {"r": [q["jaw"], 0, 0]}}
        for i, a in enumerate(PETALS):
            low = .5 - .5 * math.cos(math.radians(a))  # 0 no alto, 1 embaixo
            pose[f"petal{i}"] = {"r": [q["pet"] + q["petl"] * low, 0, q["petz"] * (1 if i % 2 else -1)]}
        pose["mouth_core"] = {}
        pose.pop("mouth_core")
        if q["gnd"]:  # deitado: o tronco assenta no chão antes de as pernas serem resolvidas
            tmp = {k: dict(v) for k, v in pose.items()}
            for base in VINES:
                tmp.setdefault(base, {})
            swell(tmp, q)  # o tronco inchado também assenta
            low = low_s(m, tmp, ("body", "chest"))
            pose["body"]["p"] = add(pose["body"]["p"], [0, -low * q["gnd"], 0])
        # pernas: ombro/anca acompanham o tronco, patas no alvo
        for side, s, k, hk in (("right", 1, "fr", "br"), ("left", -1, "fl", "bl")):
            mir = lambda p: [p[0] * s, p[1], p[2]]
            for bone, parent, up, lo, paw, mid, end, off, pitch, pole in (
                    (f"{side}Arm", "chest", f"{side}Arm", f"{side}Forearm", f"{side}Paw", mir(FRONT["el"]), mir(FRONT["an"]),
                     q[k], q[k + "p"], [.8 * s, .1, 1]),
                    (f"{side}Leg", "body", f"{side}Leg", f"{side}Shin", f"{side}Foot", mir(HIND["kn"]), mir(HIND["an"]),
                     q[hk], q[hk + "p"], [.35 * s, 0, -1])):
                w = m.world(pose)
                M, t = w[parent]
                S = add(mv(M, m.bones[up]["pivot"]), t)
                target = add(end, off)
                if q["pu"]:  # deitado: cotovelos e joelhos dobram para cima, não para dentro do chão
                    pole = lerp(pole, [0, 1, .5 if bone.endswith("Arm") else -.5], q["pu"])
                Ml, _ = C.limb(m, pose, prev, up, lo, S, target, pole, mid, end, reach=2.5)
                set_rot(m, pose, paw, mmul(mt(Ml), rot(pitch, 0, q[(k if bone.endswith("Arm") else hk) + "r"])), prev)
        for base, key in (("vineBack", "vb"), ("vineR", "vr"), ("vineL", "vl")):
            st = q["st"] if base != "vineBack" else 1.0 + (q["st"] - 1.0) * .35
            st *= q["xr"] if base == "vineR" else q["xl"] if base == "vineL" else 1.0
            C.chain(m, pose, prev, chain_names(base), pairs(q[key]), [0, 1, 0], floor=q["vfl"], stretch=st)
        swell(pose, q)
        if q["hgnd"]:  # cabeça pousada no chão
            rest_head(m, pose, q["hgnd"])
        lift_head(m, pose)
        if q["piso"] and low_s(m, pose, HEADS) < 0:  # golpes novos: a conta considera a escala
            rest_head(m, pose, 1.0)
        return pose
    return f


def keys(ks, lift=2.6):
    return lambda t: C.track4(BASE, ks, t, ("fr", "fl", "br", "bl"), lift)


def shake(t, a):
    return a if int(round(t * 24)) % 2 else -a


GUARD = {}
# preparo: recua, ergue a cabeça, flor escancarada e os três cipós armados lá no alto, para trás
W_BACK = vine_keys(((180, 62), (180, 88), (180, 112), (180, 135), (180, 120), (180, 80)))
W_R = vine_keys(((122, 45), (144, 62), (168, 74), (188, 86), (175, 118), (150, 150)))
W_L = vine_keys(((-122, 45), (-144, 62), (-168, 74), (-188, 86), (-175, 118), (-150, 150)))
WIND = dict(body_p=[0, -1.0, 4.0], body_r=[6, 0, 0], chest_r=[12, 0, 0], head_r=[2, 0, 0], head_p=[0, 1.0, 1.5],
            jaw=-26, pet=17, petl=4, vb=W_BACK, vr=W_R, vl=W_L, br=[0, 0, 2.0], bl=[0, 0, 2.0])
# bote: cipós retos à frente, esticados até o alvo
L_BACK = vine_keys(((0, 66), (0, 45), (0, 24), (0, 6), (0, -6), (0, -14)))
L_R = vine_keys(((22, 4), (-3, -3), (-8, -4), (-10, -3), (-12, -2), (-20, -2)))
L_L = vine_keys(((-22, 4), (3, -3), (8, -4), (10, -3), (12, -2), (20, -2)))
LASH = dict(body_p=[0, -3.0, -4.0], body_r=[-4, 0, 0], chest_r=[-6, 0, 0], head_r=[-3, 0, 0], head_p=[0, -1, -2],
            jaw=-32, pet=6, petl=0, vb=L_BACK, vr=L_R, vl=L_L, st=2.35, fr=[0, 0, -4.0], fl=[0, 0, -2.0])
PULL = dict(LASH, body_p=[0, -2.0, 2.0], body_r=[4, 0, 0], chest_r=[6, 0, 0], head_r=[8, 0, 0], jaw=-34, st=1.0,
            vr=vine_keys(((55, 16), (20, 12), (-14, 2), (-44, -4), (-80, 6), (-120, 18))),
            vl=vine_keys(((-55, 16), (-20, 12), (14, 2), (44, -4), (80, 6), (120, 18))),
            vb=vine_keys(((180, 66), (180, 92), (180, 122), (180, 156), (180, 192), (180, 226))), pet=12)
BITE = dict(body_p=[0, -4.0, -3.5], body_r=[-5, 0, 0], chest_r=[-9, 0, 0], head_r=[-7, 0, 0], head_p=[0, -1.5, -3.5],
            jaw=17, pet=-44, petl=0, fr=[0, 0, -4.0], fl=[0, 0, -2.0], core=.8,
            vr=vine_keys(((70, 8), (44, -4), (18, -10), (-10, -10), (-34, 0), (-62, 10))),
            vl=vine_keys(((-70, 8), (-44, -4), (-18, -10), (10, -10), (34, 0), (62, 10))))
TIRED = dict(body_p=[0, -5.0, -1.0], body_r=[-3, 0, 0], chest_r=[-8, 0, 0], head_r=[-10, 0, 0], head_p=[0, -2, -1],
             jaw=-14, pet=10, petl=28, fr=[1.5, 0, -2.0], fl=[-1.5, 0, -1.0],
             vb=vine_keys(((180, 26), (180, 24), (180, 8), (180, -14), (180, -22), (180, 2))),
             vr=vine_keys(((96, -6), (76, -26), (48, -30), (26, -12), (8, -2), (-14, 4))),
             vl=vine_keys(((-116, -4), (-134, -24), (-150, -30), (-162, -10), (-174, 0), (-186, 8))))


def sway(v, t, T, amp, ph):
    """onda que corre pelo cipó: cresce em direção à ponta."""
    out = list(v)
    for i in range(VINE_N):
        k = (i + 1) / VINE_N
        out[2 * i] += amp * k * wave(t, T, ph - .09 * i)
        out[2 * i + 1] += amp * .7 * k * wave(t, T, ph + .23 - .09 * i)
    return out


def clips(m):
    pf = posefn(m)
    C.rest_from(m, pf(Q(), {}), [f"{a}{b}" for a in ("right", "left") for b in ("Arm", "Forearm", "Paw", "Leg", "Shin", "Foot")]
                + [n for base in VINES for n in chain_names(base)])

    def idle(t):
        a = wave(t, 2.6)
        return Q(body_p=[0, .6 * a - .5, 0], chest_r=[1.4 * wave(t, 2.6, .12), 0, 0],
                 head_r=[-2 + 2 * wave(t, 2.6, .25), 5 * wave(t, 2.6, .4), 3 * wave(t, 2.6, .1)],
                 jaw=-4 + 4 * wave(t, 1.3), pet=3 * wave(t, 2.6, .3), petz=2 * wave(t, 1.3),
                 vb=sway(V_BACK, t, 2.6, 11, 0), vr=sway(V_R, t, 2.6, 12, .33), vl=sway(V_L, t, 2.6, 12, .66))

    def move(t):
        u = t / 1.0
        feet = {}
        for name, ph in (("fr", 0), ("bl", .06), ("fl", .5), ("br", .56)):
            dz, dy = C.gait(u + ph, 11.0, 4.2 if name[0] == "f" else 3.6, .64)
            feet[name] = [0, dy, dz]
            feet[name + "p"] = -5 * dy
        s = math.sin(C.TAU * u)
        c2 = math.cos(2 * C.TAU * (u - .03))
        return Q(body_p=[.9 * s, -2.0 + .9 * c2, 0], body_r=[1.5 * c2, 0, 2.5 * s], chest_r=[-1.5 * c2, 5 * s, -2 * s],
                 head_r=[-4 + 3 * math.cos(2 * C.TAU * (u - .2)), -5 * s, -2 * s], jaw=-5 - 4 * c2, pet=4 * math.cos(2 * C.TAU * (u - .3)),
                 vb=sway(V_BACK, t, 1.0, 14, 0), vr=sway(V_R, t, 1.0, 13, .25), vl=sway(V_L, t, 1.0, 13, .75), **feet)

    def windup(t):
        q = keys([(0, GUARD),
                  (8 / 24, dict(body_p=[0, -3.0, 2.0], chest_r=[-4, 0, 0], head_r=[-8, 0, 0], jaw=8, pet=-30,
                                vr=vine_keys(((110, 34), (104, 36), (96, 36), (80, 34), (60, 30), (40, 30))),
                                vl=vine_keys(((-110, 40), (-120, 44), (-130, 48), (-142, 50), (-156, 56), (-168, 66)))), "io"),
                  (17 / 24, WIND, "io"), (.9, dict(WIND, body_p=[0, -1.0, 5.0], head_r=[4, 0, 0], jaw=-30, pet=20), "out")])(t)
        if .6 < t < .89:
            q["petz"] = shake(t, 4.0)
            q["head_r"] = add(q["head_r"], [0, 0, shake(t, 2.0)])
        return q

    w_end = dict(WIND, body_p=[0, -1.0, 5.0], head_r=[4, 0, 0], jaw=-30, pet=20)
    bake(m, "idle", 2.6, "loop", idle, pf)
    bake(m, "move", 1.0, "loop", move, pf)
    bake(m, "windup", .9, "once", windup, pf)
    # impacto (início do puxão) em 40% = .15 s; os cipós recolhem até o fim
    OVER = vine_keys(((70, 60), (60, 62), (40, 52), (24, 40), (6, 30), (-14, 26)))
    OVERL = [(-v if i % 2 == 0 else v) for i, v in enumerate(OVER)]
    bake(m, "attack", .37, "once", keys([(0, w_end), (2 / 24, dict(LASH, vr=OVER, vl=OVERL, st=1.35, body_p=[0, -2, 0],
                                                                   vb=vine_keys(((180, 88), (0, 90), (0, 70), (0, 50), (0, 36), (0, 24))),), "lin"),
                                          (4 / 24, LASH, "out"), (5 / 24, dict(LASH, st=2.3), "lin"),
                                          (.37, PULL, "io")]), pf, after="windup")

    def recovery(t):
        q = keys([(0, PULL), (2 / 24, BITE, "in"), (6 / 24, dict(BITE, head_r=[-5, 14, 16], jaw=14), "out"),
                  (10 / 24, dict(BITE, head_r=[-5, -13, -15], jaw=15), "io"), (15 / 24, TIRED, "io"),
                  (24 / 24, dict(TIRED, body_p=[0, -5.6, -1]), "io"), (1.4, GUARD, "io")])(t)
        if .66 < t < 1.0:
            q["body_p"] = add(q["body_p"], [0, .5 * wave(t, .34), 0])
        return q
    bake(m, "recovery", 1.4, "once", recovery, pf, after="attack")
    HURT = dict(body_p=[0, -1.0, 3.0], body_r=[3, 0, -5], chest_r=[7, -8, 0], head_r=[10, 14, 12], jaw=-20, pet=24,
                vr=sway(V_R, .2, 1.0, 40, 0), vl=sway(V_L, .2, 1.0, 40, .5), vb=sway(V_BACK, .2, 1.0, 34, .2))
    bake(m, "hit", .25, "once", keys([(0, GUARD), (2 / 24, HURT, "out"), (.25, GUARD, "io")]), pf)
    death(m, pf)
    golpes_novos(m, pf)


def death(m, pf):
    """empina em agonia, as patas cedem, a flor murcha e tomba, os cipós caem."""
    REAR = dict(body_p=[0, -1.0, 3.0], body_r=[10, 0, 0], chest_r=[14, 0, -6], head_r=[14, 0, 14], jaw=-34, pet=26,
                vr=W_R, vl=W_L, vb=W_BACK)
    FALL = dict(body_p=[0, -11.0, 0], body_r=[-3, 0, 9], chest_r=[-8, 0, 6], head_r=[-10, 6, 16], head_p=[0, -3, 0],
                jaw=-8, pet=30, petl=34, fr=[4, 0, -5], fl=[-4, 0, -2], br=[4, 0, 2], bl=[-4, 0, 3],
                vr=TIRED["vr"], vl=TIRED["vl"], vb=TIRED["vb"])
    DEAD = dict(FALL, body_p=[0, -13.5, 0], body_r=[-4, 0, 13], chest_r=[-9, 0, 8], head_r=[-11, 10, 22],
                head_p=[0, -11, 0], jaw=8, pet=38, petl=44,
                vr=vine_keys(((100, -40), (86, -8), (62, 0), (40, 0), (20, 0), (4, 0))),
                vl=vine_keys(((-118, -40), (-132, -8), (-146, 0), (-164, 0), (-178, 0), (-196, 0))),
                vb=vine_keys(((180, 4), (176, -30), (172, -40), (164, -6), (150, 0), (132, 0))))
    seq = keys([(0, GUARD), (5 / 24, REAR, "out"), (14 / 24, FALL, "in"), (16 / 24, dict(FALL, body_p=[0, -10, 0]), "out"),
                (22 / 24, DEAD, "in"), (24 / 24, dict(DEAD, head_p=[0, -6, 0]), "out"), (1.1, DEAD, "in")], lift=1.5)
    frames, prev = [], {}
    vines = tuple(n for base in VINES for n in chain_names(base))
    for t in C.K.times(1.1):
        q = seq(t)
        pose = pf(q, prev)
        C.on_floor(m, pose, vines + HEADS)
        lift_head(m, pose)
        for base, key in (("vineBack", "vb"), ("vineR", "vr"), ("vineL", "vl")):
            C.chain(m, pose, prev, chain_names(base), pairs(q[key]), [0, 1, 0], floor=2.8)
        frames.append((t, pose, q))
        prev = pose
    m.clips["death"] = (1.1, "once", frames)


# ================================================================ golpes da luta grande (ações 6 a 18)
# instantes do contrato (s): chave própria em cada um, mesmo fora da grade de 1/24
CONTATO = {"morde": 14 / 120, "chicote": .15, "bote": .55, "engole": .2, "cospe": .35, "raizes": .4}


def V(*p):
    """cipó: 6 pares (rumo, altura)."""
    return vine_keys(p)


def seq(ks, lift=2.6):
    """chaves [(t, mudanças, easing)]; cada uma herda a anterior."""
    full, cur = [], {}
    for k in ks:
        cur = {**cur, **k[1]}
        full.append((k[0], dict(cur), *k[2:]))
    return lambda t: C.track4(BASE, full, t, ("fr", "fl", "br", "bl"), lift)


def wob(t, T, ph=0.0):
    return math.sin(C.TAU * (t / T + ph))


def golpes_novos(m, pf):
    def clip(name, length, fn, loop="once", after=None):
        ts = sorted(set(C.K.times(length)) | ({round(CONTATO[name], 4)} if name in CONTATO else set()))
        prev = m.clips[after][2][-1][1] if after else {}
        frames = []
        for t in ts:
            q = {**fn(t), "piso": 1.0}
            prev = pf(q, prev)
            frames.append((t, prev, q))
        m.clips[name] = (length, loop, frames)

    g = {}
    # ---------- 6/7. mordida curta: arma a cabeça de lado e dá o bote de boca (fecha em 0,12)
    cocked = dict(body_p=[0, -3.2, 5.0], body_r=[6, -9, 4], chest_r=[10, -13, 0], head_r=[13, -22, -20], head_p=[0, 2.5, 3.0],
                  jaw=-32, pet=6, petl=0, fl=[-1.0, 6.0, -2.0], flp=30.0, fr=[.6, 0, .6],
                  vr=sway(V_R, .65, 2.6, 16, .1), vl=V((-118, 46), (-138, 36), (-152, 22), (-164, 24), (-172, 46), (-184, 76)))
    wm = seq([(0, g), (5 / 24, dict(cocked, jaw=-18, pet=4), "io"), (10 / 24, cocked, "out"),
              (.5, dict(body_p=[0, -3.6, 5.8], head_r=[14, -24, -23], jaw=-42, pet=8), "out")])
    clip("windup_morde", .5, wm)
    snap = dict(body_p=[0, -3.4, -5.5], body_r=[-5, 3, -2], chest_r=[-9, 6, 0], head_r=[-6, 8, 12], head_p=[0, -1.0, -6.5],
                jaw=18, pet=-46, petl=0, fr=[0, 0, -3.5], fl=[-.6, 0, -6.0], flp=0.0,
                vr=V((124, 24), (134, 16), (146, 8), (158, 8), (168, 20), (176, 42)),
                vl=V((-124, 30), (-138, 20), (-150, 10), (-162, 10), (-172, 24), (-184, 50)))
    morde = seq([(0, wm(.5)), (CONTATO["morde"], snap, "in"), (5 / 24, dict(head_r=[-8, -9, -13], head_p=[0, -1.6, -5.0]), "out"),
                 (7 / 24, dict(head_r=[-10, 6, 9], body_p=[0, -5.0, -3.0]), "io"),
                 (.5, dict(body_p=[0, -3.6, -1.0], body_r=[-2, 0, 0], chest_r=[-4, 0, 0], head_r=[-8, 0, 3], head_p=[0, -1, -1],
                           jaw=2, pet=-12, fr=[0, 0, -2.0], fl=[0, 0, -3.0],
                           vr=sway(V_R, .2, 2.6, 8, 0), vl=sway(V_L, .2, 2.6, 8, .5)), "io")])
    clip("morde", .5, morde, after="windup_morde")

    # ---------- 8/9. chicote: o cipó direito e o das costas armam à direita e varrem a frente (0,15)
    R_ARM = V((118, 30), (132, 34), (148, 34), (164, 30), (178, 34), (196, 46))
    B_ARM = V((150, 62), (140, 66), (130, 58), (126, 44), (136, 32), (156, 30))
    L_COUNTER = V((-100, 34), (-96, 24), (-92, 12), (-86, 8), (-78, 16), (-66, 36))
    armed = dict(body_p=[0, -2.4, 1.6], body_r=[2, -10, 4], chest_r=[4, -26, 5], head_r=[2, 12, -9], head_p=[0, 0, 1.0],
                 jaw=-24, pet=12, vr=R_ARM, vb=B_ARM, vl=L_COUNTER, xr=1.12, fr=[1.6, 0, 2.6], fl=[-.6, 0, -1.6])
    wc = seq([(0, g), (7 / 24, dict(armed, chest_r=[2, -14, 3], vr=V((106, 24), (110, 26), (116, 26), (124, 22), (134, 28), (150, 42))), "io"),
              (13 / 24, armed, "out"),
              (.6, dict(chest_r=[5, -30, 6], head_r=[3, 15, -11], xr=1.18,
                        vr=V((122, 34), (140, 38), (158, 40), (176, 36), (192, 38), (210, 50))), "out")])
    clip("windup_chicote", .6, wc)
    # no golpe o cipó fica quase reto (só assim o esticamento alcança) e a flor fecha e se abaixa para o lado
    def rod(yaw, pitch, bend=0.0, drop=0.0):
        return V(*[(yaw - bend * i, pitch - drop * i) for i in range(VINE_N)])
    duck = dict(head_p=[-4.0, -5.0, 0], pet=-46, petl=0, jaw=8, sh=.92)
    lash_f = dict(duck, body_p=[0, -3.4, -3.2], body_r=[-3, 8, -3], chest_r=[-7, 14, -4], head_r=[-14, 30, 14],
                  vr=rod(14, 4, 3.0, 2.0), xr=2.2, fr=[1.0, 0, -2.0], fl=[-1.0, 0, -2.0],
                  vb=V((110, 66), (80, 50), (52, 30), (30, 14), (8, 6), (-12, 10)),
                  vl=V((-112, 30), (-130, 18), (-146, 8), (-160, 6), (-174, 14), (-190, 30)))
    lash = seq([(0, wc(.6)), (2 / 24, dict(duck, vr=rod(78, 18, 2.0, 1.0), xr=1.9, chest_r=[0, -6, 0], head_r=[-8, 24, 4],
                                           vb=V((130, 70), (114, 62), (96, 50), (82, 36), (72, 26), (66, 24))), "in"),
                (.15, lash_f, "lin"),
                (6 / 24, dict(vr=rod(-42, 2, 4.0, 1.0), xr=2.1, chest_r=[-7, 30, -6], body_r=[-3, 14, -5], head_r=[-14, 26, 16],
                              vb=V((70, 58), (30, 30), (-4, 10), (-36, 2), (-64, 6), (-88, 18))), "lin"),
                (9 / 24, dict(vr=rod(-86, 2, 6.0, 1.0), xr=1.5, chest_r=[-6, 34, -6], jaw=-4,
                              vb=V((20, 36), (-30, 16), (-66, 4), (-96, 4), (-120, 12), (-140, 28))), "out"),
                (.6, dict(body_p=[0, -4.6, -1.4], body_r=[-2, 8, -3], chest_r=[-7, 18, -4], head_r=[-12, -4, 6], head_p=[0, -1, 0],
                          jaw=-10, pet=-12, petl=6, sh=1.0, xr=1.0,
                          vr=V((44, -6), (10, -14), (-26, -16), (-58, -10), (-84, -2), (-108, 12)),
                          vb=V((40, 40), (60, 24), (100, 14), (140, 8), (168, 6), (190, 14))), "io")])
    clip("chicote", .6, lash, after="windup_chicote")

    # ---------- 10/11. bote: encolhe como mola e salta; patas tocam em 0,55
    def feet(y, fz, bz, fx=0.0, bx=0.0, fp=0.0, bp=0.0, fy=0.0, by=0.0):
        return dict(fr=[fx, y + fy, fz], fl=[-fx, y + fy * .6, fz + 1.0], br=[bx, y + by, bz], bl=[-bx, y + by * .8, bz - .8],
                    frp=fp, flp=fp, brp=bp, blp=bp)
    coil = dict(body_p=[0, -9.0, 4.5], body_r=[-5, 0, 2], chest_r=[-7, 0, 0], head_r=[9, -5, -6], head_p=[0, -1, 3.0], jaw=-10,
                pet=-18, petl=0, sc=.94, fr=[2.4, 0, -2.0], fl=[-2.0, 0, -.6], br=[1.6, 0, 1.4], bl=[-1.6, 0, 2.6],
                vb=V((180, 34), (180, 30), (180, 20), (180, 12), (180, 30), (180, 70)),
                vr=V((112, 20), (130, 14), (148, 8), (164, 14), (174, 34), (184, 66)),
                vl=V((-112, 20), (-130, 14), (-148, 8), (-164, 14), (-174, 34), (-184, 66)))
    wb = seq([(0, g), (10 / 24, dict(coil, body_p=[0, -6.5, 3.0], jaw=-4), "io"), (17 / 24, coil, "io"),
              (.8, dict(body_p=[0, -10.0, 5.2], head_r=[12, -5, -7], jaw=-18, pet=-10), "out")])

    def windup_bote(t):
        q = wb(t)
        if t > .5:  # o rabo do bote: treme antes de soltar
            k = min(1.0, (t - .5) / .2) * (1.0 if t < .76 else 0.0)
            q["body_r"] = add(q["body_r"], [0, 3.0 * k * wob(t, .13), 0])
            q["petz"] = 4.0 * k * wob(t, 2 / 24, .25)
        return q
    clip("windup_bote", .8, windup_bote)
    TRAIL = dict(vb=V((180, 30), (180, 18), (180, 10), (180, 6), (180, 12), (180, 26)),
                 vr=V((128, 30), (146, 26), (160, 22), (170, 22), (176, 30), (182, 44)),
                 vl=V((-128, 30), (-146, 26), (-160, 22), (-170, 22), (-176, 30), (-182, 44)))
    ks = [(0, wb(.8)),
          (3 / 24, dict(root_p=[0, 4, 0], body_p=[0, 0, -3], body_r=[13, 0, 0], chest_r=[9, 0, 0], head_r=[-4, 0, -4],
                        head_p=[0, 0, -2], jaw=-24, pet=10, sc=1.0, **feet(4, -4.0, 3.0, 1.0, 1.0, 20, -28, fy=3.0, by=-2.0)), "in"),
          (7 / 24, dict(root_p=[0, 22, 0], body_p=[0, 0, -3], body_r=[4, 0, 2], chest_r=[5, 0, 0], head_r=[2, 4, 5], jaw=-40, pet=22,
                        **TRAIL, **feet(22, -8.0, 7.0, 2.6, 1.0, 26, -36, fy=6.0, by=3.0)), "out"),
          (10 / 24, dict(root_p=[0, 20, 0], body_r=[-5, 0, 1], chest_r=[-2, 0, 0], jaw=-44, pet=28,
                         **feet(20, -10.0, 1.0, 3.0, 1.6, 6, -10, fy=1.0, by=5.0)), "io"),
          (.55, dict(root_p=[0, 0, 0], body_p=[0, -5.0, -3.0], body_r=[-9, 0, -2], chest_r=[-8, 0, 0], head_r=[-4, -3, -5], jaw=-30,
                     pet=12, **feet(0, -7.0, -1.0, 2.6, 1.6)), "in"),
          (15 / 24, dict(body_p=[0, -11.0, -3.6], body_r=[-6, 0, -4], chest_r=[-11, 0, 0], head_r=[-10, -5, -9], head_p=[0, -3, -2],
                         jaw=4, pet=-20, petl=18, sc=1.04,
                         vb=V((180, 60), (0, 80), (0, 46), (0, 20), (0, 4), (0, -6)),
                         vr=V((100, 8), (82, -8), (58, -14), (34, -8), (14, 4), (-4, 24)),
                         vl=V((-100, 8), (-82, -8), (-58, -14), (-34, -8), (-14, 4), (4, 24))), "out"),
          (.7, dict(body_p=[0, -8.0, -3.0], body_r=[-4, 0, -2], chest_r=[-7, 0, 0], head_r=[-8, -2, -4], jaw=-10, pet=6, petl=14, sc=1.0,
                    vb=V((180, 40), (180, 34), (180, 16), (180, -6), (180, -16), (180, 4))), "io")]
    clip("bote", .7, seq(ks, 0.0), after="windup_bote")

    # ---------- 12/13. engole: empina, a flor incha e abre inteira (inconfundível); fecha em 0,20
    CROWN_R = V((100, 34), (104, 50), (108, 66), (112, 70), (100, 52), (84, 30))
    CROWN_L = V((-100, 34), (-104, 50), (-108, 66), (-112, 70), (-100, 52), (-84, 30))
    gape = dict(body_p=[0, -3.0, 6.0], body_r=[10, 0, 0], chest_r=[13, 0, 0], head_r=[15, 0, 0], head_p=[0, 2.0, 1.0], jaw=-64,
                pet=30, petl=-4, sh=1.24, sc=1.08, fr=[3.0, 7.0, -2.0], fl=[-2.6, 4.5, -3.0], frp=34.0, flp=26.0,
                br=[1.0, 0, 1.0], bl=[-1.0, 0, 2.0],
                vb=V((180, 60), (180, 78), (180, 92), (180, 100), (180, 110), (180, 128)), vr=CROWN_R, vl=CROWN_L)
    we_ = seq([(0, g),  # primeiro fecha a flor num botão: a abertura depois não se confunde com os outros preparos
               (8 / 24, dict(body_p=[0, -5.0, 0], chest_r=[-7, 0, 0], head_r=[-12, 0, 0], jaw=16, pet=-52, sh=.92, sc=.96,
                             vr=V((96, -4), (86, -12), (68, -14), (46, -10), (28, 2), (12, 24)),
                             vl=V((-96, -4), (-86, -12), (-68, -14), (-46, -10), (-28, 2), (-12, 24))), "io"),
               (12 / 24, dict(head_r=[-14, 0, 0], pet=-56), "io"), (21 / 24, gape, "out"),
               (1.1, dict(head_r=[18, 0, 0], jaw=-70, pet=34, sh=1.3, body_p=[0, -3.0, 7.0]), "out")])

    def windup_engole(t):
        q = we_(t)
        if t > .8:
            k = min(1.0, (t - .8) / .1) * (1.0 if t < 1.07 else 0.0)
            q["petz"] = 5.0 * k * (1 if int(round(t * 24)) % 2 else -1)
            q["sc"] += .03 * k * wob(t, .16)
        return q
    clip("windup_engole", 1.1, windup_engole)
    SHUT = dict(body_p=[0, -5.0, -7.0], body_r=[-7, 0, 0], chest_r=[-10, 0, 0], head_r=[-5, 0, 0], head_p=[0, -1.0, -6.0], jaw=19,
                pet=-58, petl=0, sh=1.08, sc=1.0, fr=[1.6, 0, -4.0], fl=[-1.6, 0, -4.0], frp=0.0, flp=0.0,
                vb=V((180, 50), (180, 30), (180, 16), (180, 12), (180, 24), (180, 50)),
                vr=V((104, 10), (118, 2), (134, -4), (150, 0), (164, 14), (176, 38)),
                vl=V((-104, 10), (-118, 2), (-134, -4), (-150, 0), (-164, 14), (-176, 38)))
    DIG = dict(body_p=[0, -5.0, 0], body_r=[-3, 0, 0], chest_r=[-7, 0, 0], head_r=[-8, 0, 0], head_p=[0, 0.5, -2.5], jaw=15,
               pet=-48, petl=6, sh=1.0, sc=1.17, sb=1.14, fr=[2.0, 0, -1.0], fl=[-2.0, 0, -1.0], br=[2.0, 0, 1.0], bl=[-2.0, 0, 1.0],
               vb=V((180, 36), (180, 30), (180, 14), (180, -8), (180, -18), (180, 2)),
               vr=V((100, -2), (86, -20), (64, -26), (42, -14), (24, 0), (6, 16)),
               vl=V((-100, -2), (-86, -20), (-64, -26), (-42, -14), (-24, 0), (-6, 16)))
    eng = seq([(0, windup_engole(1.1)), (.2, SHUT, "in"),
               (7 / 24, dict(head_r=[4, 0, -4], head_p=[0, 1.0, -3.0], sh=1.12), "out"),
               (11 / 24, dict(head_r=[12, 0, 3], chest_r=[1, 0, 0], body_p=[0, -3.0, -2.0], sc=1.0), "io"),  # joga a presa para trás
               (15 / 24, dict(head_r=[-2, 0, -2], chest_r=[-7, 0, 0], sc=1.22, sh=1.0, jaw=17), "in"),  # o bolo desce
               (.8, DIG, "io")])
    clip("engole", .8, eng, after="windup_engole")

    # ---------- 14. digere (laço de 2 s): inchado e pesado; o passo vem do clipe "move", somado pelo jogo
    def digere(t):
        q = {**BASE, **DIG}
        a = (1 - math.cos(C.TAU * t)) / 2          # dois pulsos
        b = (1 - math.cos(C.TAU * (t - .22))) / 2 - (1 - math.cos(C.TAU * -.22)) / 2  # o bolo passa atrasado para a barriga
        s = math.sin(math.pi * t)
        q["sc"] = DIG["sc"] - .05 + .24 * a
        q["sb"] = DIG["sb"] - .04 + .22 * b
        q["body_p"] = [1.2 * s, -5.0 - 1.6 * a, 0]
        q["body_r"] = [-3, 0, 2.4 * s]
        q["chest_r"] = [-7 + 2 * a, 2.0 * s, -1.6 * s]
        q["head_r"] = [-9 - 3 * a, 5.0 * s, 3.0 * math.sin(math.pi * t - .9) - 3.0 * math.sin(-.9)]
        q["jaw"] = 15 - 5 * max(0.0, math.sin(C.TAU * 2 * t))
        q["pet"] = -48 + 5 * a
        for k, ph in (("vr", .3), ("vl", .65), ("vb", 0.0)):
            q[k] = [v + (4.0 * wob(t, 2.0, ph - .06 * (i // 2)) if i % 2 == 0 else 0) * ((i // 2 + 1) / VINE_N)
                    for i, v in enumerate(DIG[k])]
        return q
    clip("digere", 2.0, digere, loop="loop")

    # ---------- 15. cospe: duas convulsões e a expulsão em 0,35
    heave = dict(body_p=[0, -3.0, 3.5], body_r=[4, 0, -5], chest_r=[5, -6, 6], head_r=[2, 10, 14], jaw=12, sc=1.24, sb=1.1,
                 pet=-50, fr=[2.0, 0, 0], fl=[-2.0, 0, 0])
    spit = dict(body_p=[0, -4.5, -6.0], body_r=[-5, 0, 0], chest_r=[-9, 0, 0], head_r=[1, 0, 0], head_p=[0, -1.0, -5.5], jaw=-62,
                pet=36, petl=0, sh=1.12, sc=.9, sb=.95, fr=[2.0, 0, -4.0], fl=[-2.0, 0, -4.0],
                vb=V((180, 56), (180, 70), (180, 84), (180, 96), (180, 108), (180, 124)),
                vr=V((114, 26), (132, 24), (150, 20), (162, 22), (172, 36), (182, 60)),
                vl=V((-114, 26), (-132, 24), (-150, 20), (-162, 22), (-172, 36), (-182, 60)))
    cp = seq([(0, {**DIG}), (4 / 24, heave, "out"),
              (6 / 24, dict(body_p=[0, -6.0, 0], chest_r=[-10, 8, -7], head_r=[-12, -12, -15], sc=1.06, jaw=16), "io"),
              (.3, dict(body_p=[0, -2.0, 5.0], chest_r=[10, 0, 3], head_r=[12, 0, 6], head_p=[0, 1.0, 3.0], sc=1.26, sb=1.06, jaw=8), "out"),
              (CONTATO["cospe"], spit, "in"),
              (11 / 24, dict(body_p=[0, -3.0, 1.0], chest_r=[-3, 0, 0], head_p=[0, 0, -1.5], head_r=[6, 0, -3], jaw=-48, pet=30), "out"),
              (15 / 24, dict(body_p=[0, -5.4, -.5], chest_r=[-8, 0, 0], head_r=[-10, 6, 8], head_p=[0, -2, -1], jaw=-28, pet=16,
                             petl=26, sh=1.0, sc=1.0, sb=1.0, vb=V((180, 34), (180, 30), (180, 14), (180, -8), (180, -18), (180, 2)),
                             vr=V((96, -4), (78, -22), (52, -26), (30, -12), (12, 0), (-8, 8)),
                             vl=V((-96, -4), (-78, -22), (-52, -26), (-30, -12), (-12, 0), (8, 8))), "io"),
              (.9, dict(body_p=[0, -4.0, 0], head_r=[-7, -3, -3], jaw=-20, petl=20), "io")])
    clip("cospe", .9, cp, after="digere")

    # ---------- 16. raízes: empina e crava patas e cipós no chão (contato em 0,40) e segura
    up = dict(body_p=[0, -1.0, 4.0], body_r=[11, 0, 0], chest_r=[13, 0, -3], head_r=[6, 0, 8], jaw=-30, pet=18,
              fr=[3.0, 14.0, -1.0], fl=[-2.0, 11.0, -3.0], frp=40.0, flp=30.0,
              vb=V((180, 70), (180, 92), (180, 104), (180, 100), (180, 80), (180, 56)),
              vr=V((106, 40), (108, 62), (110, 80), (100, 66), (86, 40), (70, 14)),
              vl=V((-106, 40), (-108, 62), (-110, 80), (-100, 66), (-86, 40), (-70, 14)))
    STAB_R = V((96, 36), (92, 16), (84, -24), (74, -60), (62, -82), (50, -88))
    STAB_L = V((-108, 34), (-104, 12), (-98, -28), (-92, -62), (-84, -82), (-76, -88))
    planted = dict(body_p=[0, -8.5, -2.0], body_r=[-6, 0, 0], chest_r=[-9, 0, 0], head_r=[-7, 0, 4], head_p=[0, -1.5, -1.0], jaw=-6,
                   pet=-6, petl=16, fr=[5.0, .1, -5.0], fl=[-5.0, .1, -3.0], br=[2.6, 0, 2.0], bl=[-2.6, 0, 3.0],
                   frp=-5.0, flp=-5.0, vfl=-.6, vr=STAB_R, vl=STAB_L,
                   vb=V((180, 40), (180, 6), (180, -34), (180, -66), (180, -84), (180, -88)))
    rz = seq([(0, g), (6 / 24, up, "out"), (CONTATO["raizes"], planted, "in"),
              (12 / 24, dict(body_p=[0, -10.0, -2.0], chest_r=[-11, 0, 0], head_r=[-11, 0, 5]), "out"),
              (18 / 24, dict(body_p=[0, -8.6, -2.0], chest_r=[-9, 0, 0], head_r=[-4, 0, 0], jaw=-20, pet=8), "io"),
              (1.6, dict(body_p=[0, -9.0, -2.2], head_r=[-6, 0, -3]), "io")], 1.0)

    def raizes(t):
        q = rz(t)
        if .55 < t < 1.45:  # o esforço corre pelas raízes
            k = min(1.0, (t - .55) / .15) * min(1.0, (1.45 - t) / .2)
            q["chest_r"] = add(q["chest_r"], [1.4 * k * wob(t, .2), 0, 1.0 * k * wob(t, .16)])
            q["sc"] = 1.0 + .05 * k * wob(t, .4)
        return q
    clip("raizes", 1.6, raizes)

    # ---------- 17. grito de fase: enrola e estoura para o alto, torto, a flor vibrando
    fold = dict(body_p=[0, -8.0, 1.0], body_r=[-5, 0, 0], chest_r=[-12, 6, 0], head_r=[-16, 12, 14], head_p=[0, -2, 0], jaw=14,
                pet=-46, sc=.93, fr=[1.0, 0, -1.0], fl=[-1.0, 0, -1.0],
                vr=V((100, -6), (88, -18), (68, -20), (46, -12), (28, 2), (10, 22)),
                vl=V((-100, -6), (-88, -18), (-68, -20), (-46, -12), (-28, 2), (-10, 22)),
                vb=V((180, 30), (180, 18), (180, 0), (180, -14), (180, -4), (180, 30)))
    roar = dict(body_p=[0, -1.0, 5.0], body_r=[10, 0, -3], chest_r=[15, -5, -4], head_r=[20, -8, -14], head_p=[0, 2, 1], jaw=-66,
                pet=32, sc=1.12, sh=1.14, fr=[4.0, 12.0, -3.0], frp=38.0, fl=[-3.0, 0, -2.0],
                vb=V((180, 78), (180, 90), (172, 96), (160, 92), (150, 74), (146, 50)),
                vr=V((104, 40), (100, 56), (80, 72), (70, 84), (110, 78), (128, 56)),
                vl=V((-100, 36), (-102, 44), (-104, 50), (-108, 62), (-104, 48), (-96, 26)))
    gr = seq([(0, g), (7 / 24, fold, "io"), (11 / 24, roar, "in"),
              (21 / 24, dict(head_r=[21, 9, 13], chest_r=[15, 5, 3], body_r=[10, 0, 3]), "io"),
              (1.2, dict(body_p=[0, -4.0, 1.0], body_r=[1, 0, 0], chest_r=[0, 0, 0], head_r=[-4, 0, 2], head_p=[0, 0, 0], jaw=-22,
                         pet=12, sc=1.0, sh=1.0, fr=[1.0, 0, -1.0], frp=0.0, vr=sway(V_R, .2, 2.6, 18, 0),
                         vl=sway(V_L, .2, 2.6, 18, .5), vb=sway(V_BACK, .2, 2.6, 16, .2)), "io")], 1.0)

    def grito(t):
        q = gr(t)
        if .46 < t < .96:
            k = min(1.0, (t - .46) / .06) * min(1.0, (.96 - t) / .12)
            odd = 1 if int(round(t * 24)) % 2 else -1
            q["petz"] = 7.0 * k * odd
            q["head_r"] = add(q["head_r"], [1.6 * k * odd, 2.0 * k * wob(t, .21), 0])
            for key, ph in (("vr", 0), ("vl", .4), ("vb", .7)):
                q[key] = sway(q[key], t, .3, 10 * k, ph)
        return q
    clip("grito", 1.2, grito)

    # ---------- 18. ofegante (laço): tombado de lado, pernas frouxas, boca aberta
    def ofegante(t):
        br = (1 - math.cos(C.TAU * t * 1.5)) / 2    # três arfadas em 2 s
        s = math.sin(math.pi * t)
        q = dict(BASE, gnd=1.0, hgnd=1.0, pu=1.0, body_p=[-9.0, -12.0, 0], body_r=[0, 34, 76], chest_r=[0, -12, 6],
                 head_r=[-10 + 3 * br, -30 + 2 * s, 4 + 2 * s], head_p=[0, 0, 0], jaw=-48 - 10 * br, pet=22 + 4 * br, petl=14,
                 sh=.9, sc=1.0 + .11 * br, sb=1.0 + .05 * br,
                 fr=[3.0, 4.0 + .8 * br, -5.0], fl=[11.0, 2.0, -10.0], br=[0.0, 6.0, 6.0], bl=[10.0, 1.5, 5.0],
                 frp=24.0, flp=8.0, brp=-16.0, blp=-8.0, frr=60.0, flr=50.0, brr=60.0, blr=50.0,
                 vb=V((-90, 40), (-96, 14), (-110, -10), (-128, -14), (-146, -6), (-162, 2)),
                 vr=V((100, 40), (96, 10), (82, -28), (66, -30), (48, -6), (30, 0)),
                 vl=V((-60, -4), (-44, -10), (-26, -8), (-10, -4), (8, -2), (28, 4)))
        for k, ph in (("vr", .2), ("vl", .55)):
            q[k] = [v + 5.0 * wob(t, 2.0, ph - .07 * (i // 2)) * ((i // 2 + 1) / VINE_N) for i, v in enumerate(q[k])]
        return q
    clip("ofegante", 2.0, ofegante, loop="loop")


NOVOS = ("windup_morde", "morde", "windup_chicote", "chicote", "windup_bote", "bote", "windup_engole", "engole",
         "digere", "cospe", "raizes", "grito", "ofegante")
ORDER = ("windup", "attack", "recovery", "hit", "death", "idle", "move") + NOVOS


def main(check=False):
    m = build()
    clips(m)
    C.save(m, ORDER, metals=(), visible=(16, 5, 1.8))
    if check:
        vines = lambda c: c["bone"].startswith("vine")
        res = C.measure(m, feet=[(f"{s}Paw", m.bones[f"{s}Paw"]["pivot"]) for s in ("right", "left")]
                        + [(f"{s}Foot", m.bones[f"{s}Foot"]["pivot"]) for s in ("right", "left")], stretchy=vines,
                        joins=[("windup", "attack"), ("attack", "recovery")])
        C.report(m, res)
        C.euler_report(m, [("windup", "attack", "recovery")], "windup")
        for n, (_, _, fr) in m.clips.items():
            low = min(C.low_of(m, p, vines) for _, p, _ in fr)
            print(f"  cipos {n}: y_min={low:.2f}")
        tip = m.clips["attack"][2]
        for t, p, q in tip[3:6]:
            end = C.world_of(m, p, "vineR5", add(m.bones["vineR5"]["pivot"], [0, VINES["vineR"]["seg"], 0]))
            print(f"  alcance t={t}: esticamento={q['st']:.2f}")
    return m


if __name__ == "__main__":
    main("--check" in sys.argv)
