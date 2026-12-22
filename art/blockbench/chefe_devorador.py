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
            vb=V_BACK, vr=V_R, vl=V_L, st=1.0, lift_v=0.0)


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
                Ml, _ = C.limb(m, pose, prev, up, lo, S, target, pole, mid, end, reach=2.5)
                set_rot(m, pose, paw, mmul(mt(Ml), rot(pitch, 0, 0)), prev)
        for base, key in (("vineBack", "vb"), ("vineR", "vr"), ("vineL", "vl")):
            st = q["st"] if base != "vineBack" else 1.0 + (q["st"] - 1.0) * .35
            C.chain(m, pose, prev, chain_names(base), pairs(q[key]), [0, 1, 0], floor=2.6, stretch=st)
        lift_head(m, pose)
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


ORDER = ("windup", "attack", "recovery", "hit", "death", "idle", "move")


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
