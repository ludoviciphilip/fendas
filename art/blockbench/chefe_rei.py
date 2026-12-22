#!/usr/bin/env python3
"""rei_sitiado: rei esqueleto curvado, coroa dourada quebrada, mantos carmesins rasgados,
espada dentada na direita e gancho de corrente na esquerda.
Alvo: docs/concept/ref_raw/enemy_sieged_king_1.webp. Frente = -Z, direita do chefe = +X."""
import math
import sys

sys.dont_write_bytecode = True
import chefes_kit as C
from chefes_kit import (Boss, add, bake, bevel, ease, euler, gait, lerp, mmul, mt, mv, rnd, rot, set_rot, sub,
                        tone, track, unit, hexc, wave, flat, lit, per)
import bandidos_kit as K


# ================================================================ pintura
def cloth(h, gold=None, rag=0, seed=0):
    """pano: dobras de 2 px, barra rasgada (recorte) e friso dourado gasto seguindo o rasgo."""
    c = hexc(h)
    g = hexc(gold) if gold else None

    def p(f, u, v, W, H, s):
        side = f not in ("up", "down")
        if f == "down" and rag:
            return None
        drop = 0
        if rag and side:
            k = u // 3
            drop = int(rag * rnd(s, k, seed, "r") ** 1.2) + (1 if (u % 3 == 2 and rnd(s, k) < .7) else 0)
            drop = max(0, min(drop, H - 3))
            if v >= H - drop:
                return None
            if H > 9 and W > 8 and rnd(s, u // 2, v // 3, "h") < .05 and v > H * .55:
                return None
        col = tone(c, (.12, .02, -.15, -.02, .07, -.22)[((u + s) // 2) % 6])
        if rnd(s, f, u // 2, v // 3) < .14:
            col = tone(col, -.18)
        if g is not None and side and v >= H - drop - 2:
            col = tone(g, -.22 if (u // 2) % 3 == 0 else .12 if v == H - drop - 2 else -.05)
            if rnd(s, u, v, "w") < .14:
                col = tone(c, -.25)
            return col
        if f == "up":
            col = tone(col, .14)
        elif side and H > 3 and v == 0:
            col = tone(col, .18)
        elif f in ("east", "west"):
            col = tone(col, -.08)
        return col
    return p


def cape(h, gold_=None, rag=0, holes=.04, side=0, seed=0):
    """capa: dobras largas contínuas entre os segmentos, bordas roídas, furos e sujeira."""
    c = hexc(h)
    g = hexc(gold_) if gold_ else None

    def p(f, u, v, W, H, s):
        if f in ("up", "down"):
            return None if rag or f == "down" else tone(c, -.2)
        if f in ("east", "west"):
            return None
        uu = W - 1 - u if f == "south" else u
        drop = 0
        if rag:
            drop = int(rag * rnd(s, uu // 3, "r") ** 1.1) + int(2 * rnd(s, uu // 2, "r2"))
            drop = max(0, min(drop, H - 3))
            if v >= H - drop:
                return None
        if side:  # borda externa roída
            edge = uu if side < 0 else W - 1 - uu
            if edge < int(2.6 * rnd(seed + side, v // 3, "e")):
                return None
        if rnd(s, uu // 2, v // 2, "h") < holes and v > 1:
            return None
        col = tone(c, (.1, .04, -.07, -.16, -.03, .02, .07, -.1)[(uu // 3 + seed * 3) % 8])
        r = rnd(s, uu // 3, v // 3)
        col = tone(col, -.2) if r < .14 else tone(col, .09) if r > .9 else col
        if g is not None and drop >= 0 and rag and v >= H - drop - 2:
            col = tone(g, -.2 if uu % 3 == 0 else .08)
            if rnd(s, uu, v, "w") < .2:
                col = tone(c, -.3)
        return col
    return p


def bone(h="c4beb0", crack=.6, sh=0.0):
    c = hexc(h)

    def p(f, u, v, W, H, s):
        r = rnd(s, f, u // 2, v // 2)
        col = tone(c, -.16 if r < .18 else .1 if r > .84 else -.05 if r < .34 else 0)
        if rnd(s, f, u // 3, v // 3, "d") < .06:
            col = tone(hexc("7a6450"), .05 * ((u + v) % 3))
        if crack and W > 4 and H > 3 and f in ("north", "up", "east", "west") and rnd(s, f, "c") < crack:
            x = int(W * (.2 + .6 * rnd(s, f, "x"))) + (v // 2) % 2
            if u == x and v < H * (.3 + .5 * rnd(s, f, "y")):
                col = tone(c, -.55)
        return tone(bevel(col, f, u, v, W, H, .3, -.34), sh)
    return p


def iron(h="8e8d92", rust=.08, sh=0.0):
    c = hexc(h)

    def p(f, u, v, W, H, s):
        r = rnd(s, f, u // 2, v // 2)
        col = tone(c, -.14 if r < .25 else .12 if r > .8 else 0)
        if rnd(s, f, u // 2, v // 2, "r") < rust:
            col = tone(hexc("8a5232"), .06 * ((u + v) % 3) - .08)
        return tone(bevel(col, f, u, v, W, H, .38, -.36), sh)
    return p


def gold(h="d3a945", sh=0.0):
    c = hexc(h)

    def p(f, u, v, W, H, s):
        r = rnd(s, f, u // 2, v // 2)
        col = tone(c, -.2 if r < .2 else .18 if r > .8 else 0)
        if (u + v * 2 + s) % 11 == 0:
            col = tone(col, .45)
        if rnd(s, f, u, v, "g") < .06:
            col = hexc("6e4c22")
        return tone(bevel(col, f, u, v, W, H, .4, -.4), sh)
    return p


def blade(h="cfd4da", teeth=True):
    """lâmina gasta: fio claro, sulco central, mossas recortadas e ferrugem."""
    c = hexc(h)

    def p(f, u, v, W, H, s):
        if f in ("north", "south") and teeth and W > 3:
            x = W - 1 - u if f == "south" else u
            if x == W - 1 and rnd(s, v // 2, "n") < .34:
                return None
        col = c
        if f in ("north", "south"):
            if u in (0, W - 1) or (teeth and u == W - 2):
                col = tone(c, .4)
            elif abs(u - (W - 1) / 2) < 1:
                col = tone(c, -.34)
        else:
            col = tone(c, -.1)
        if rnd(s, f, u // 2, v // 3, "r") < .1:
            col = tone(hexc("8a5a3c"), .1 * ((u + v) % 2))
        elif rnd(s, f, u, v // 2) < .12:
            col = tone(col, -.16)
        return col
    return p


CAPE = "842c38"
ROBE = "98374a"
DEEP = "5c1f2e"
GOLD = gold()
GOLD_D = gold("a5802f")
BONE = bone()
BONE_D = bone("9d968a", .4)
BONE_M = bone("b3ada0", .4)
IRON = iron()
IRON_D = iron("5d5b64", .18)
RUST = iron("8b7c72", .34)
LEATHER = flat("5e412e", .12, 2)
DARK = flat("17131a", .08)


def face_paint(base):
    """rosto da caveira: órbitas fundas, nariz em triângulo, maçãs e dentes de cima."""
    def p(f, u, v, W, H, s):
        col = base(f, u, v, W, H, s)
        if f != "north":
            return col
        x, y = (u + .5) / W, (v + .5) / H
        for cx in (.27, .73):
            dx, dy = abs(x - cx), abs(y - .45)
            if dx < .18 and dy < .2 and not (dx > .1 and dy > .12) and not (abs(x - .5) > .32 and y < .3):
                return hexc("14101a")
            if dx < .22 and dy < .25 and y < .45:
                col = tone(col, -.3)
        if .58 < y < .76 and abs(x - .5) < (y - .56) * .55:
            return hexc("1b1519")
        if y > .84:
            k = (u + 1) % 3
            return hexc("2a2226") if k == 0 or y < .87 else tone(hexc("d6cfbf"), -.08 * (k == 2))
        if y > .7 and abs(x - .5) > .36:
            col = tone(col, -.35)
        return col
    return p


def teeth_row(f, u, v, W, H, s):
    if f == "north" and v < max(1, H * .45):
        return hexc("2a2226") if u % 3 == 0 else hexc("cfc8b6")
    return bone("aaa397", 0)(f, u, v, W, H, s)


# ================================================================ modelo
BLADE_LEN = 27.0
CHAIN = ("chain1", "chain2", "hook")
CAPE_B = ("mantoA", "mantoB", "mantoC", "mantoD")
CAPE_H = (8.6, 8.8, 8.8, 9.0)


def build():
    m = Boss("rei_sitiado")
    m.skeleton(hip=(3.6, 23, .6), knee=(4.6, 13, -1.4), ankle=(5, 3.2, .4), neck=(0, 39, -1.5),
               shoulder=(8.0, 35.5, .4), elbow=(10.6, 27, 1.2), hand=(11.2, 18.5, -2.0))
    m.bone("jaw", "head", (0, 41.6, -1.5))
    m.bone("crown", "head", (0, 49, -3.5))
    y, z = 36.6, 4.0
    parent = "body"
    for n, h in zip(CAPE_B, CAPE_H):
        m.bone(n, parent, (0, y, z))
        parent, y = n, y - h
    m.bones["mantoD"]["len"] = CAPE_H[-1]
    m.bone("tabard", "body", (0, 23.5, -3.4))
    m.bone("sword", "rightForearm", (11.2, 18.5, -2.0))
    m.bone("chain1", "leftForearm", (-11.2, 18.0, -2.0))
    m.bone("chain2", "chain1", (-11.2, 14.8, -2.0))
    m.bone("hook", "chain2", (-11.2, 11.6, -2.0))
    m.bones["hook"]["len"] = 9.0
    m.bones["mantoD"]["len"] = 11.0

    # ---------------- pés e pernas de osso
    for side, s in (("right", 1), ("left", -1)):
        S, leg, shin, foot = side[0], f"{side}Leg", f"{side}Shin", f"{side}Foot"
        m.cb(foot, f"bota{S}", (5 * s, 1.9, -.6), (4.8, 3.8, 6.0), LEATHER)
        m.cb(foot, f"bota_bico{S}", (5 * s, 1.3, -4.4), (4.4, 2.6, 2.2), RUST)
        m.cb(foot, f"bota_cano{S}", (5 * s, 4.4, .4), (5.0, 1.8, 4.8), GOLD_D)
        m.seg(shin, f"tibia{S}", (4.6 * s, 13, -1.4), (5 * s, 3.6, .4), 2.8, 2.8, BONE_M)
        m.seg(shin, f"greva{S}", (4.75 * s, 10.4, -1.5), (4.95 * s, 5.0, -.4), 4.0, 3.4, RUST, ext=.3)
        m.cb(shin, f"rotula{S}", (4.6 * s, 13, -3.0), (3.6, 3.2, 1.8), BONE, [-8, 0, 0])
        m.seg(leg, f"femur{S}", (3.6 * s, 23, .6), (4.6 * s, 13.4, -1.4), 3.0, 3.0, BONE_D)
        m.seg(leg, f"calca{S}", (3.6 * s, 22.6, .6), (4.1 * s, 17.4, -.5), 4.6, 4.6, cloth("47404c", rag=5), ext=.4)

    # ---------------- bacia, cinto, tronco de costelas
    b = "body"
    m.cb(b, "bacia", (0, 22.4, .6), (9.0, 3.4, 5.6), BONE_D)
    m.cb(b, "cinto", (0, 24.2, .3), (10.4, 2.4, 7.0), LEATHER)
    m.cb(b, "fivela", (0, 24.2, -3.5), (3.4, 3.0, 1.0), GOLD)
    m.cb(b, "fivela_in", (0, 24.2, -4.1), (1.4, 1.2, .6), DARK)
    m.cb(b, "cavidade", (0, 30.2, 1.0), (6.0, 10.0, 3.0), DARK)
    for i, yy in enumerate((25.8, 27.6, 29.4, 31.2, 33.0)):
        m.cb(b, f"vertebra{i}", (0, yy, -.2 + i * .12), (2.2, 1.3, 2.2), BONE_D)
    for i, (yy, hw) in enumerate(((27.2, 4.0), (29.7, 4.9), (32.2, 5.5))):
        for s, S in ((1, "r"), (-1, "l")):
            m.cb(b, f"costela_f{S}{i}", (hw * .52 * s, yy, -2.6), (hw * .88, 1.05, 1.3), BONE, [0, -10 * s, 8 * s])
            m.cb(b, f"costela_l{S}{i}", (hw * .98 * s, yy + .2, .2), (1.3, 1.1, 5.2), BONE_M, [6, 0, 0])
    m.cb(b, "esterno", (0, 31.4, -3.2), (1.4, 5.6, 1.4), BONE_D)
    m.cb(b, "clavicula", (0, 35.0, -1.8), (12.0, 1.6, 2.0), BONE_M)
    m.cb(b, "pescoco", (0, 38.6, -.8), (3.0, 4.6, 3.0), BONE_D)

    # ---------------- manto de ombros, capuz baixo e broche
    m.cb(b, "manto_ombros", (0, 36.0, 1.0), (15.4, 3.6, 7.6), cloth(ROBE, "c9a045"))
    m.cb(b, "gola_t", (0, 39.2, 3.4), (11.0, 4.6, 3.4), cloth(DEEP), [-16, 0, 0])
    m.cb(b, "gola_tb", (0, 41.6, 4.4), (8.0, 2.2, 2.6), cloth(ROBE), [-22, 0, 0])
    for s, S in ((1, "r"), (-1, "l")):
        m.cb(b, f"gola_lado{S}", (5.4 * s, 38.4, .4), (3.4, 3.6, 7.0), cloth(ROBE, "c9a045"), [0, 0, 22 * s])
    # pano em diagonal no peito, do ombro direito ao broche no ombro esquerdo
    m.cb(b, "faixa_a", (2.6, 36.0, -3.6), (9.0, 2.8, 1.4), cloth(ROBE, rag=2), [0, 0, 14])
    m.cb(b, "faixa_b", (-3.4, 35.8, -3.8), (5.4, 3.4, 1.4), cloth(CAPE, "c9a045", rag=4), [0, 0, -20])
    m.cb(b, "broche", (-4.8, 36.0, -4.7), (2.8, 2.8, 1.0), GOLD, [0, 0, 45])
    m.cb(b, "broche_g", (-4.8, 36.0, -5.3), (1.1, 1.1, .6), lit("ff5a4a"), [0, 0, 45])
    # ombreiras de pano sobre os braços
    for side, s in (("right", 1), ("left", -1)):
        S, arm = side[0], f"{side}Arm"
        m.cb(arm, f"aba{S}", (8.8 * s, 35.4, .4), (6.0, 3.0, 8.0), cloth(ROBE, "d3ab4c"), [0, 0, -18 * s])
        m.cb(arm, f"aba_f{S}", (9.6 * s, 32.6, .4), (4.8, 4.6, 7.4), cloth(CAPE, "c9a045", rag=6), [0, 0, -12 * s])
        m.cb(arm, f"ombro_ouro{S}", (8.4 * s, 37.4, .4), (3.6, 1.4, 4.6), GOLD_D, [0, 0, -18 * s])

    # ---------------- braços
    for side, s in (("right", 1), ("left", -1)):
        S, arm, fore = side[0], f"{side}Arm", f"{side}Forearm"
        m.seg(arm, f"umero{S}", (8 * s, 35.5, .4), (10.6 * s, 27, 1.2), 2.8, 2.8, BONE_M)
        m.seg(arm, f"manga{S}", (8.3 * s, 34.6, .5), (9.6 * s, 30.4, .9), 4.0, 4.0, cloth(DEEP, rag=5), ext=.3)
        m.cb(fore, f"cotovelo{S}", (10.6 * s, 27, 1.3), (3.4, 3.4, 3.4), BONE_D)
        m.seg(fore, f"radio{S}", (10.6 * s, 27, 1.2), (11.2 * s, 19.5, -1.7), 2.4, 2.4, BONE)
        m.seg(fore, f"bracadeira{S}", (10.8 * s, 24.4, .2), (11.15 * s, 20.0, -1.5), 3.9, 3.9, RUST, ext=.4)
        m.seg(fore, f"braca_aro{S}", (10.8 * s, 24.8, .35), (10.85 * s, 23.6, -.1), 4.6, 4.6, GOLD_D, ext=.2)
        m.cb(fore, f"mao{S}", (11.2 * s, 18.2, -2.2), (3.8, 3.4, 3.6), BONE)
        for i, dx in enumerate((-1.25, 0, 1.25)):
            m.cb(fore, f"dedo{S}{i}", (11.2 * s + dx, 16.6, -3.6), (1.05, 2.8, 1.2), BONE_M)

    # ---------------- cabeça
    h = "head"
    m.cb(h, "cranio", (0, 45.4, -3.6), (11.4, 9.0, 9.2), face_paint(BONE))
    m.cb(h, "cranio_topo", (0, 50.4, -3.2), (9.4, 1.4, 7.6), BONE_M)
    m.cb(h, "cranio_nuca", (0, 45.6, 1.4), (9.0, 7.0, 1.4), BONE_D)
    m.cb(h, "sobrolho", (0, 48.0, -8.5), (11.0, 1.7, 1.2), BONE_M)
    for s, S in ((1, "r"), (-1, "l")):
        m.cb(h, f"olho{S}", (2.55 * s, 45.2, -8.35), (1.1, 1.15, .7), lit("cfe9ff", "ffffff"))
        m.cb(h, f"maca{S}", (4.7 * s, 42.4, -7.8), (2.2, 2.0, 1.8), BONE_M, [0, 0, 12 * s])
        m.cb(h, f"tempora{S}", (5.9 * s, 44.6, -2.6), (.8, 4.4, 4.6), BONE_D)
    m.cb("jaw", "mandibula", (0, 39.6, -5.0), (7.8, 2.6, 5.8), teeth_row)
    m.cb("jaw", "queixo", (0, 38.6, -7.4), (4.6, 1.6, 1.4), BONE_M)
    for s, S in ((1, "r"), (-1, "l")):
        m.cb("jaw", f"ramo{S}", (4.2 * s, 41.0, -2.4), (1.3, 3.8, 2.2), BONE_D)

    # ---------------- coroa torta: aro e pontas desiguais
    cr = "crown"
    piv = [0, 49, -3.5]
    tilt = [-5, 0, -7]

    def cq(name, c, size, paint):
        m.cb(cr, name, c, size, paint, tilt, piv)

    cq("aro_f", (0, 50.0, -8.8), (13.0, 3.0, 1.2), GOLD)
    cq("aro_t", (0, 50.0, 1.8), (13.0, 3.0, 1.2), GOLD_D)
    cq("aro_r", (6.0, 50.0, -3.5), (1.2, 3.0, 9.6), GOLD)
    cq("aro_l", (-6.0, 50.0, -3.5), (1.2, 3.0, 9.6), GOLD)
    cq("aro_filete", (0, 48.6, -9.2), (13.4, .9, .8), GOLD_D)
    for i, (x, z, ht, w) in enumerate(((-5.6, -8.8, 5.2, 2.2), (-2.6, -8.8, 3.0, 1.8), (0.4, -8.8, 6.4, 2.4),
                                       (3.1, -8.8, 2.4, 1.7), (5.6, -8.8, 7.0, 2.2), (6.0, -3.5, 4.0, 1.8),
                                       (-6.0, -3.0, 3.2, 1.8), (5.4, 1.8, 4.8, 2.0), (-5.4, 1.8, 6.0, 2.0),
                                       (0.0, 1.8, 3.4, 2.0))):
        cq(f"ponta{i}", (x, 51.4 + ht * .32, z), (w, ht * .64, 1.2), GOLD)
        cq(f"ponta_b{i}", (x + (.35 if i % 2 else -.35), 51.4 + ht * .82, z), (w * .55, ht * .42, 1.1), GOLD)
    cq("gema", (0, 50.1, -9.6), (2.0, 1.8, .6), lit("ff4438", "ffb0a0"))
    cq("gema_r", (4.2, 50.0, -9.5), (1.1, 1.1, .5), lit("7fd4ff"))
    cq("gema_l", (-4.2, 50.0, -9.5), (1.1, 1.1, .5), lit("7fd4ff"))

    # ---------------- capa em quatro segmentos, três tiras curvadas cada
    y = 36.6
    for i, (n, ht) in enumerate(zip(CAPE_B, CAPE_H)):
        w = 7.0 + i * 1.3
        rag = 10 if i == 3 else 0
        edge = "b98f3c" if i == 3 else None
        cy = y - ht / 2 - (.6 if i == 3 else 0)
        hh = ht + (1.4 if i < 3 else 2.6)
        m.cb(n, f"capa{i}c", (0, cy, 4.6 + i * .12), (w, hh, .7), cape(CAPE, edge, rag, .004 + .006 * i, 0, 1))
        for s, S in ((1, "r"), (-1, "l")):
            sw = 4.8 + i * .5
            # visto de trás/frente, a borda externa de cada tira é roída
            m.cb(n, f"capa{i}{S}", ((w / 2 + sw / 2 - .4) * s, cy - .3, 4.0 + i * .1), (sw, hh - (.2 if S == "l" else 1.2), .7),
                 cape(CAPE if S == "r" else "762533", edge, rag + (4 if i == 2 and S == "l" else 0), .006 + .01 * i, s,
                      2 if S == "r" else 5), [0, 16 * s, 0])
        if i in (1, 2):  # farrapos soltos
            sd = -1 if i == 1 else 1
            m.cb(n, f"capa_tira{i}", ((w / 2 + 4.6 + i * .5) * sd, cy - 3.4, 3.2), (2.2, ht, .6),
                 cape(DEEP, None, 7, .05, sd, 7), [0, 24 * sd, 4 * sd])
        y -= ht

    # ---------------- tabardo da frente e trapos do quadril
    t = "tabard"
    m.cb(t, "tabardo_a", (0, 19.6, -3.9), (7.0, 8.0, .8), cloth(ROBE, rag=0))
    for s, S in ((1, "r"), (-1, "l")):
        m.cb(t, f"tabardo_ouro{S}", (3.6 * s, 17.4, -4.2), (.9, 11.4, .8), GOLD_D)
    m.cb(t, "tabardo_b", (0, 13.0, -3.9), (6.6, 6.6, .8), cloth(ROBE, "c9a045", rag=8))
    m.cb(t, "tabardo_c", (-.8, 11.0, -3.4), (3.0, 7.0, .6), cloth(DEEP, rag=7))
    for s, S in ((1, "r"), (-1, "l")):
        m.cb(b, f"trapo_q{S}", (5.3 * s, 20.0, -.6), (1.0, 8.4, 4.6), cloth(CAPE, "b98f3c", rag=8), [0, 0, 10 * s])
        m.cb(b, f"trapo_f{S}", (4.2 * s, 21.0, -3.2), (2.6, 5.6, .8), cloth(DEEP, rag=5), [0, 0, 8 * s])

    # ---------------- espada dentada (ao longo de -Y a partir da mão direita)
    g = (11.2, 18.2, -2.2)

    def sb(name, y0, y1, w, d, paint, x=0.0, rz=0.0):
        m.cb("sword", name, (g[0] + x, g[1] - (y0 + y1) / 2, g[2]), (w, y1 - y0, d), paint,
             [0, 0, rz] if rz else None)

    sb("cabo", -3.6, 3.0, 1.5, 1.5, LEATHER)
    sb("pomo", -5.6, -3.4, 2.6, 2.6, IRON_D)
    sb("guarda", 2.6, 4.4, 7.2, 2.4, IRON_D)
    for s, S in ((1, "a"), (-1, "b")):
        sb(f"guarda_g{S}", 3.6, 6.8, 1.5, 1.8, IRON, x=3.6 * s, rz=-24 * s)
    sb("ricasso", 4.2, 8.0, 2.8, 1.3, IRON)
    sb("lamina_a", 7.6, 14.6, 4.6, .9, blade())
    sb("lamina_b", 14.0, 20.4, 3.8, .9, blade(), x=-.3)
    sb("lamina_c", 19.8, 23.4, 4.6, .8, blade())
    sb("ponta_a", 23.0, 25.8, 3.0, .8, blade(teeth=False), x=.6)
    sb("ponta_b", 25.4, 27.6, 1.4, .7, blade(teeth=False), x=1.4)
    sb("lasca", 17.2, 20.0, 1.4, .8, blade(teeth=False), x=2.4, rz=-35)

    # ---------------- corrente e gancho (ao longo de -Y a partir da mão esquerda)
    x, z = -11.2, -2.0

    def links(bn, top, n, tag):
        for i in range(n):
            yy = top - .8 - i * 1.6
            wide = (i + (0 if tag == "a" else 1)) % 2 == 0
            m.cb(bn, f"elo_{tag}{i}", (x, yy, z), (2.0 if wide else .7, 2.4, .7 if wide else 2.0), IRON)

    links("chain1", 18.0, 2, "a")
    links("chain2", 14.8, 2, "b")
    m.cb("hook", "gancho_olhal", (x, 10.8, z), (2.8, 2.2, 1.4), IRON_D)
    pts = [(x, 10.8), (x, 6.4), (x - 2.2, 3.8), (x - 5.6, 3.6), (x - 8.0, 6.0), (x - 8.0, 9.6)]
    for i, (a, bb) in enumerate(zip(pts, pts[1:])):
        w = (2.6, 3.0, 3.0, 2.6, 1.8)[i]
        m.seg("hook", f"gancho{i}", (a[0], a[1], z), (bb[0], bb[1], z), w, 1.8, IRON if i < 4 else blade(teeth=False),
              ext=.6)
    # ponta solta de corrente atrás da mão
    for i in range(4):
        m.cb("leftForearm", f"elo_solto{i}", (-12.8 - i * .25, 17.4 - i * 1.8, -.4), (1.8 if i % 2 else .7, 2.3,
                                                                                   .7 if i % 2 else 1.8), IRON_D)
    return m


# ================================================================ pose
BASE = dict(root_r=[0, 0, 0], root_p=[0, 0, 0], body_r=[-21, 0, 0], body_p=[0, -2.2, .8], head_r=[15, 0, 0], jaw=-4.0,
            rf=[3.0, 0, -4.2], lf=[-3.0, 0, 3.0], rfp=0, lfp=0, rfy=-10, lfy=12, rknee=[.25, 0, -1],
            lknee=[-.3, 0, -1], rh=[15.0, 22.5, -7.0], rp=[1, 0, .8], lh=[-15.0, 24.5, -9.0], lp=[-1, 0, .8],
            sa=[.62, -.5, -.6], sb=[.7, .7, 0], plant=0.0, cape=[.12, .22, .36, .62], cx=[0, -.05, -.14, -.34],
            c1=[0, -1, 0], c2=[0, -1, 0], hk=[0, -1, 0], hy=0.0, tab=0.0, cr=[0, 0, 0], cp=[0, 0, 0])


def drape(m, pose, prev, q):
    """capa e corrente penduradas; se algo passaria do chão, trailam para trás / deitam para a frente."""
    lean = max(0.0, -q["body_r"][0]) / 90
    for cxk, back in ((1, 0), (.7, .2), (.45, .45), (.25, .75), (.1, 1.2), (0, 2.0), (0, 3.5)):
        dirs = [[q["cx"][i] * cxk, -1.0, q["cape"][i] + lean * (.5 + .3 * i) + back * (.4 + .2 * i)] for i in range(4)]
        C.chain(m, pose, prev, CAPE_B, dirs, [0, -1, 0], floor=1.6)
        if C.low_of(m, pose, lambda c: c["bone"] in CAPE_B) >= -.05:
            break
    for up in (0, .15, .3, .5, .75, 1.0, 1.4, 2.0):
        dirs = [[d[0], d[1] + up * f, d[2] - up * f * .7] for d, f in ((q["c1"], .4), (q["c2"], .8), (q["hk"], 1.0))]
        C.chain(m, pose, prev, CHAIN, dirs, [0, -1, 0], floor=2.0, heading=-1.0)
        if C.low_of(m, pose, lambda c: c["bone"] in CHAIN) >= -.05:
            break


def hang_tabard(m, pose, prev, BM, tab):
    """tabardo na vertical; agachado, a barra escorrega para a frente em vez de furar o chão."""
    for extra in range(0, 96, 6):
        set_rot(m, pose, "tabard", mmul(mt(BM), rot(tab + extra, 0, 0)), prev)
        if C.low_of(m, pose, lambda c: c["bone"] == "tabard") >= -.05:
            break


def posefn(m):
    def f(q, prev):
        pose = K.body_pose(m, q, prev)
        for side, k, pole in (("right", "r", q["rp"]), ("left", "l", q["lp"])):
            K.arm_pose(m, pose, prev, side, q[k + "h"], pole, reach=3.0)
        pose["jaw"] = {"r": [q["jaw"], 0, 0]}
        pose["crown"] = {"r": list(q["cr"]), "p": list(q["cp"])}
        C.hold(m, pose, prev, "sword", "rightForearm", m.limbs["right"]["ha"], q["sa"], q["sb"], BLADE_LEN + 1,
               q["plant"], floor=2.7)
        drape(m, pose, prev, q)
        # o gancho gira em torno da própria haste conforme o corpo (hy), sem torcer a corrente
        w = m.world(pose)
        HM = w["hook"][0]
        PM = w["chain2"][0]
        set_rot(m, pose, "hook", mmul(mt(PM), HM), prev)
        # pano da frente pende na vertical, afastado das pernas
        BM = w["body"][0]
        hang_tabard(m, pose, prev, BM, q["tab"])
        return pose
    return f


def Q(**k):
    return {**BASE, **k}


GUARD = {}
# golpe: espada erguida atrás do ombro direito, tronco torcido
SL_HIGH = dict(rh=[14.0, 46.0, 1.0], rp=[1, -.6, -.3], lh=[-8, 30, -13], lp=[-1, -.3, .3], sa=[.45, .62, .64],
               sb=[0, 0, 1], body_r=[-4, -34, -6], body_p=[0, -1.0, 1.6], head_r=[6, 26, 4], jaw=-14,
               rf=[3.0, 0, -6.0], lf=[-3.0, 0, 4.0], cape=[.2, .3, .42, .6], c1=[-.2, -1, .1])
SL_MID = dict(rh=[11.0, 35.0, -17.0], rp=[.3, 0, 1], lh=[-12, 27, -6], sa=[.25, .28, -.93], sb=[.3, -1, -.2],
              body_r=[-17, 0, 0], body_p=[0, -2.6, -2.0], head_r=[10, 0, 0], jaw=-22, rf=[3.0, 0, -6.0],
              lf=[-3.0, 0, 4.0], cape=[.3, .5, .7, .9])
SL_HIT = dict(rh=[1.0, 24.0, -16.5], rp=[.3, -1, .3], lh=[-15, 27, 2], lp=[-1, 0, .6], sa=[-.62, -.55, -.56],
              sb=[.6, -.8, 0], body_r=[-24, 30, 5], body_p=[0, -4.0, -3.0], head_r=[14, -22, -4], jaw=-24,
              rf=[3.0, 0, -6.0], lf=[-3.0, 0, 4.0], cape=[.45, .7, .95, 1.2], cx=[.1, .18, .28, .4])
# invocação: gancho erguido ao céu, espada cravada à frente, cabeça baixa
SUM = dict(lh=[-15.0, 49.0, -4.0], lp=[-1, -.4, .3], rh=[4.0, 25.0, -13.0], rp=[1, 0, .4], sa=[0, -1, -.1],
           sb=[1, 0, 0], plant=1.0, body_r=[-4, 10, 4], head_r=[-12, -6, 0], jaw=-2, c1=[-.15, -1, 0],
           c2=[-.1, -1, 0], hk=[0, -1, 0], rf=[2.5, 0, 0], lf=[-2.5, 0, 0], cape=[.14, .24, .34, .5])
CAST = dict(lh=[-9.0, 20.0, -17.0], lp=[-1, .3, .3], rh=[16.0, 25.0, -8.0], sa=[.75, -.5, -.3], body_r=[-32, -16, -4],
            body_p=[0, -7.0, -2.5], head_r=[26, 14, 0], jaw=-30, c1=[0, -.55, -.83], c2=[0, -.6, -.8],
            hk=[.1, -.5, -.86], rf=[2.0, 0, 4.0], lf=[-2.0, 0, -8.0], cape=[.5, .75, .95, 1.2])
# grito: braços abertos em cruz, peito para fora, cabeça jogada para trás
SHOUT_W = dict(rh=[23.0, 39.0, 2.0], rp=[1, -.3, .4], lh=[-23.0, 39.0, 2.0], lp=[-1, -.3, .4], sa=[.93, .34, -.1],
               sb=[0, 0, 1], body_r=[14, 0, 0], body_p=[0, .2, 1.8], head_r=[20, 0, 0], jaw=-16,
               rf=[3.0, 0, -2.0], lf=[-3.0, 0, 2.0], c1=[-.3, -1, 0], cape=[.06, .12, .18, .3])
SHOUT = dict(rh=[18.0, 24.0, 7.0], rp=[1, .2, .8], lh=[-18.0, 24.0, 7.0], lp=[-1, .2, .8], sa=[.8, -.2, .56],
             sb=[0, 1, 0], body_r=[-30, 0, 0], body_p=[0, -5.0, -2.0], head_r=[34, 0, 0], jaw=-42,
             rf=[3.0, 0, -6.0], lf=[-3.0, 0, 4.0], cape=[.7, 1.0, 1.3, 1.6], c1=[-.5, -.6, .6], c2=[-.5, -.6, .6],
             hk=[-.3, -.5, .8])
# investida: agachado, espada em riste puxada atrás, pé esquerdo muito à frente
CH_W = dict(rh=[12.0, 25.0, 8.0], rp=[1, 0, 1], lh=[-7.0, 27.0, -18.0], lp=[-1, -.4, 0], sa=[-.04, .03, -1],
            sb=[0, -1, 0], body_r=[-30, -18, 0], body_p=[0, -8.5, 1.0], head_r=[28, 16, 0], jaw=-10,
            rf=[2.0, 0, 9.0], lf=[-2.0, 0, -10.0], cape=[.5, .75, 1.0, 1.3], c1=[0, -1, .3], tab=-10)
CH_HIT = dict(rh=[7.0, 29.0, -19.0], rp=[1, .3, .2], lh=[-16.0, 24.0, 6.0], lp=[-1, 0, .5], sa=[0, -.02, -1],
              sb=[0, -1, 0], body_r=[-38, 14, 0], body_p=[0, -7.5, -8.0], head_r=[32, -12, 0], jaw=-32,
              rf=[2.0, 0, 9.0], lf=[-2.0, 0, -15.0], cape=[1.1, 1.5, 1.8, 2.2], c1=[0, -.5, .86], c2=[0, -.6, .8],
              hk=[0, -.5, .86], tab=-20)


def keys(ks, lift=2.4):
    return lambda t: track(BASE, ks, t, step_lift=lift)


def shake(q, t, a, names=("rh", "lh")):
    s = 1 if int(round(t * 24)) % 2 else -1
    for n in names:
        q[n] = add(q[n], [a * s, 0, 0])
    return q


def clips(m):
    pf = posefn(m)
    C.rest_from(m, pf(Q(), {}), [f"{a}{b}" for a in ("right", "left") for b in ("Arm", "Forearm", "Leg", "Shin", "Foot")]
                + ["sword", "tabard"] + list(CHAIN) + list(CAPE_B))

    def idle(t):
        a = wave(t, 2.6)
        sw = .12 * wave(t, 2.6, -.2)
        return Q(body_p=[0, -2.2 + .5 * a, .8], body_r=[-21 - 1.4 * wave(t, 2.6, .1), 2 * wave(t, 2.6, .25), 0],
                 head_r=[15 + 1.5 * wave(t, 2.6, .2), 6 * wave(t, 2.6, .3), 2 * wave(t, 2.6)],
                 jaw=-4 - 4 * max(0, wave(t, 1.3)), rh=[15, 22.5 + .6 * wave(t, 2.6, -.1), -7],
                 lh=[-15, 24.5 + .7 * wave(t, 2.6, -.15), -8], c1=[sw * .6, -1, 0], c2=[sw, -1, 0], hk=[sw * 1.3, -1, 0],
                 cape=[.12 + .03 * wave(t, 2.6, -.1), .22 + .05 * wave(t, 2.6, -.2), .36 + .07 * wave(t, 2.6, -.3),
                       .62 + .09 * wave(t, 2.6, -.4)], cx=[0, -.05 + .02 * wave(t, 2.6, .1), -.14 + .04 * wave(t, 2.6), -.34 + .06 * wave(t, 2.6, -.1)],
                 tab=1.5 * wave(t, 2.6, -.2))

    def move(t):
        u = t / 1.1
        rz, ry = gait(u, 14.0, 3.6, .6)
        lz, ly = gait(u + .5, 14.0, 3.6, .6)
        s = math.sin(C.TAU * u)
        c2 = math.cos(2 * C.TAU * (u - .05))
        w = lambda ph: math.sin(2 * C.TAU * (u - ph))
        return Q(rf=[2.2, ry, rz], lf=[-2.2, ly, lz], rfp=-4 * ry, lfp=-4 * ly,
                 body_p=[.8 * s, -3.4 + .8 * c2, .8], body_r=[-24 + 2 * c2, 6 * s, 3 * s], head_r=[18, -5 * s, -3 * s],
                 jaw=-6 - 3 * w(.2), rh=[15, 23 + .8 * c2, -6 + 2.5 * s], lh=[-14.5, 25.5, -8 - 4.0 * s],
                 sa=[.55, -.5, -.66], c1=[0, -1, .12 + .18 * math.sin(C.TAU * (u - .2))],
                 c2=[0, -1, .12 + .26 * math.sin(C.TAU * (u - .3))], hk=[0, -1, .10 + .3 * math.sin(C.TAU * (u - .4))],
                 cape=[.3 + .06 * w(.1), .46 + .1 * w(.18), .62 + .14 * w(.26), .85 + .2 * w(.34)],
                 cx=[.02 * s, .05 * s, .08 * math.sin(C.TAU * (u - .15)), .12 * math.sin(C.TAU * (u - .25))],
                 tab=-4 + 6 * w(.15))

    def once(name, length, ks, fx=None, lift=2.4, after=None):
        base = keys(ks, lift)
        bake(m, name, length, "once", (lambda t: fx(t, base(t))) if fx else base, pf, after=after)

    bake(m, "idle", 2.6, "loop", idle, pf)
    bake(m, "move", 1.1, "loop", move, pf)

    SL_END = dict(SL_HIT, rh=[-1, 21, -15], body_p=[0, -4.6, -3.2])
    sl_end = dict(SL_HIGH, rh=[14.5, 46.5, 2.0], body_r=[-2, -38, -7])
    once("windup_slash", .6, [(0, GUARD), (5 / 24, dict(SL_HIGH, rh=[20, 33, -4], sa=[.9, 0, .2], body_r=[-10, -18, -3]), "io"),
                              (11 / 24, SL_HIGH, "out"), (.6, sl_end, "io")])
    once("attack_slash", .3, [(0, sl_end), (2 / 24, SL_MID, "lin"), (3 / 24, SL_HIT, "lin"),
                              (4 / 24, dict(SL_HIT, rh=[-1, 21, -15], body_p=[0, -4.6, -3.2]), "out"),
                              (.3, SL_END, "io")], after="windup_slash")
    once("recovery_slash", .4, [(0, SL_END), (4 / 24, dict(rh=[7, 21, -16], sa=[0, -.5, -.87], sb=[1, -.2, 0],
                                                         body_r=[-23, 10, 0]), "io"), (.4, GUARD, "io")], after="attack_slash")

    sum_end = dict(SUM, lh=[-15.5, 50.5, -4], body_r=[-1, 12, 5], head_r=[-15, -7, 0])
    once("windup_summon", 1.0, [(0, GUARD), (6 / 24, dict(SUM, lh=[-21, 33, -10], plant=.6, c1=[-.3, -1, -.2]), "io"),
                                (16 / 24, SUM, "out"), (1.0, sum_end, "io")],
         lambda t, q: shake(q, t, .35, ("lh",)) if .68 < t < .99 else q)
    CAST_END = dict(CAST, body_p=[0, -7.6, -2.8])
    once("cast_summon", .6, [(0, sum_end), (3 / 24, dict(SUM, lh=[-17, 40, -15], rh=[11, 27, -14], sa=[.5, -.85, -.2], body_r=[-12, 0, 0], c1=[0, -.3, -.95],
                                                         c2=[0, -.6, -.8], plant=.5), "in"),
                             (6 / 24, CAST, "in"), (9 / 24, CAST_END, "out"), (.6, CAST_END, "lin")], after="windup_summon")
    once("recovery_summon", .5, [(0, CAST_END), (5 / 24, dict(rh=[13, 25, -13], sa=[.6, -.75, -.3], lh=[-13, 23, -13],
                                                             body_r=[-27, -6, 0], body_p=[0, -4, -1]), "io"),
                                 (.5, GUARD, "io")], after="cast_summon")

    sh_end = dict(SHOUT_W, head_r=[26, 0, 0], body_r=[17, 0, 0], jaw=-22)
    once("windup_shout", 1.0, [(0, GUARD), (7 / 24, dict(SHOUT_W, rh=[17, 26, -9], lh=[-17, 26, -9], sa=[.8, -.3, -.5],
                                                         body_r=[-18, 0, 0], head_r=[0, 0, 0]), "io"),
                               (16 / 24, SHOUT_W, "out"), (1.0, sh_end, "io")],
         lambda t, q: shake(q, t, .35) if .68 < t < .99 else q)

    def roar(t, q):
        if .5 < t < 1.06:
            s = 1 if int(round(t * 24)) % 2 else -1
            q["head_r"] = add(q["head_r"], [2.0 * s, 3.5 * s, 0])
            q["cp"] = [.25 * s, 0, 0]
            q = shake(q, t, .4)
        return q
    SPENT = dict(SHOUT, rh=[16, 23, -2], lh=[-16, 24, -2], sa=[.7, -.45, -.3], body_r=[-28, 0, 0], head_r=[18, 0, 0],
                 jaw=-12, cape=[.3, .45, .6, .9], c1=[0, -1, .1], c2=[0, -1, .1], hk=[0, -1, 0])
    once("attack_shout", 1.4, [(0, sh_end), (6 / 24, dict(SHOUT_W, body_r=[0, 0, 0], body_p=[0, -1.5, 0], head_r=[24, 0, 0],
                                                          jaw=-28, rh=[25, 36, 0], lh=[-25, 36, 0]), "in"),
                               (12 / 24, SHOUT, "in"), (26 / 24, dict(SHOUT, body_r=[-32, 0, 0]), "lin"),
                               (1.4, SPENT, "io")], roar, after="windup_shout")
    once("recovery_shout", .4, [(0, SPENT), (.4, GUARD, "io")], after="attack_shout")

    ch_end = dict(CH_W, rh=[12.5, 24.5, 10.0], body_p=[0, -9.0, 1.8])
    once("windup_charge", 1.0, [(0, GUARD), (7 / 24, dict(CH_W, rh=[17, 28, -3], sa=[.3, 0, -.95], body_p=[0, -4, 0],
                                                          lf=[-2, 0, -5], rf=[2, 0, 4]), "io"),
                                (15 / 24, CH_W, "io"), (1.0, ch_end, "io")],
         lambda t, q: shake(q, t, .3, ("rh",)) if .66 < t < .99 else q)
    CH_END = dict(CH_HIT, body_p=[0, -7.8, -8.6])
    once("attack_charge", .5, [(0, ch_end), (2 / 24, dict(CH_HIT, rh=[11, 27, -8], body_p=[0, -8, -3]), "in"),
                               (5 / 24, CH_HIT, "lin"), (7 / 24, CH_END, "out"),
                               (.5, CH_END, "lin")], lift=1.4, after="windup_charge")
    once("recovery_charge", .4, [(0, CH_END), (.4, GUARD, "io")], after="attack_charge")

    UP = dict(rh=[9.0, 53.0, -5.0], rp=[1, -.2, .2], sa=[.05, 1, -.05], sb=[1, 0, 0], lh=[-20, 36, -6], lp=[-.3, -1, .3],
              body_r=[10, 0, 0], head_r=[18, 0, 0], jaw=-34, body_p=[0, 0, 1], rf=[3, 0, -1], lf=[-3, 0, 2],
              c1=[-.4, -1, 0], cr=[0, 0, 6], cp=[0, 1.2, 0])
    CURL = dict(rh=[5, 24, -12], lh=[-5, 25, -12], sa=[-.3, .3, -.9], body_r=[-32, 0, 0], body_p=[0, -6, 0],
                head_r=[2, 0, 0], jaw=0, rf=[3, 0, -1], lf=[-3, 0, 2], cr=[0, 0, -10])

    def jolt(t, q):
        if .46 < t < .74:
            s = 1 if int(round(t * 24)) % 2 else -1
            q["head_r"] = add(q["head_r"], [0, 6 * s, 0])
            q = shake(q, t, .35)
        return q
    once("enrage_phase2", 1.0, [(0, GUARD), (6 / 24, CURL, "io"), (11 / 24, UP, "out"), (18 / 24, UP, "lin"),
                                (1.0, GUARD, "io")], jolt)
    STAB = dict(rh=[8, 25, -16], lh=[-1, 27, -15], rp=[1, 0, .3], lp=[-1, 0, .3], sa=[0, -1, -.1], plant=1.0,
                body_r=[-26, 0, 0], body_p=[0, -10, -1], head_r=[-6, 0, 0], jaw=-4, rf=[3, 0, 5], lf=[-3, 0, -7],
                c1=[0, -1, .4], cape=[.4, .7, 1.0, 1.4])
    ROAR = dict(rh=[21, 37, -2], lh=[-21, 37, -2], rp=[.2, -1, .4], lp=[-.2, -1, .4], sa=[.8, .55, -.2], body_r=[8, 0, 0],
                head_r=[22, 0, 0], jaw=-42, rf=[4, 0, -1], lf=[-4, 0, 1], cr=[0, 0, -14], cp=[.6, .8, 0],
                cape=[.3, .5, .7, 1.0])
    once("enrage_phase3", 1.0, [(0, GUARD), (4 / 24, dict(UP, rh=[8, 46, -10], sa=[0, .9, -.45]), "out"),
                                (8 / 24, STAB, "in"), (11 / 24, STAB, "lin"), (16 / 24, ROAR, "out"),
                                (19 / 24, ROAR, "lin"), (1.0, GUARD, "io")], jolt)

    HURT = dict(body_r=[2, -14, -5], body_p=[0, -.6, 2.6], head_r=[-12, 18, 10], jaw=-24, rh=[16, 25, -1],
                lh=[-16, 26, -1], cr=[0, 0, -9], cp=[0, .5, 0], c1=[0, -1, -.3], cape=[.05, .1, .2, .3])
    once("hit", .25, [(0, GUARD), (2 / 24, HURT, "out"), (.25, GUARD, "io")])
    death(m, pf)


def death(m, pf):
    """cambaleia, cai de joelhos apoiado na espada, a coroa rola e o corpo desaba sobre ela."""
    REEL = dict(body_r=[10, -12, -6], body_p=[0, -1, 3], head_r=[-16, 14, 8], jaw=-28, rh=[17, 29, -4],
                lh=[-17, 30, -2], sa=[.7, -.3, -.6], c1=[-.3, -1, 0])
    KNEEL = dict(body_r=[-18, 0, 0], body_p=[0, -12.5, 0], head_r=[-4, 0, 0], jaw=-12, rh=[7, 17, -14],
                 lh=[-15, 8, -5], sa=[0, -1, -.15], plant=1.0, rf=[2, 0, 9], lf=[-2, 0, 11], rfp=-50, lfp=-50,
                 rknee=[.2, -.4, -1], lknee=[-.2, -.4, -1], c1=[-.4, -.9, -.2], c2=[-.8, -.5, -.3], hk=[-.9, -.1, -.4],
                 cape=[.2, .4, .8, 1.4])
    DOWN = dict(KNEEL, body_r=[-68, 0, 5], body_p=[0, -15.0, -1.5], head_r=[22, -20, 14], jaw=-26, rh=[18, 24, -12],
                lh=[-16, 24, -10], sa=[.75, -.3, -.55], plant=0.0, cape=[.3, .7, 1.2, 1.8])
    seq = keys([(0, GUARD), (6 / 24, REEL, "out"), (18 / 24, KNEEL, "in"), (21 / 24, dict(KNEEL, body_p=[0, -11.6, 0]), "out"),
                (28 / 24, dict(KNEEL, head_r=[-22, 6, 4], body_r=[-22, 0, 0]), "io"), (40 / 24, DOWN, "in"),
                (43 / 24, dict(DOWN, body_r=[-64, 0, 5]), "out"), (2.0, DOWN, "in")], lift=2.0)
    frames, prev = [], {}
    cubes = [c for c in m.cubes if c["bone"] == "crown"]
    piv = m.bones["crown"]["pivot"]
    start = None
    for t in C.K.times(2.0):
        q = seq(t)
        pose = pf(q, prev)
        C.on_floor(m, pose, ("crown", "sword") + CHAIN + CAPE_B)
        # capa, corrente e espada reassentadas depois do apoio
        drape(m, pose, prev, q)
        hang_tabard(m, pose, prev, m.world(pose)["body"][0], q["tab"])
        C.hold(m, pose, prev, "sword", "rightForearm", m.limbs["right"]["ha"], q["sa"], q["sb"], BLADE_LEN + 1,
               q["plant"], floor=2.7)
        # coroa solta-se em t=.9, voa para a frente, quica e para de lado
        k = min(1.0, max(0.0, (t - .875) / .75))
        if k > 0:
            if start is None:
                w = m.world(pose)
                M, tr = w["crown"]
                start = (add(mv(M, piv), tr), C.to_euler(M))
            P0, E0 = start
            E1 = [8.0, 35.0, 24.0]
            R1 = rot(*E1)
            low = min(mv(R1, sub(p, piv))[1] for c in cubes for p in m.corners(c))
            goal = [-13.0, -low, -23.0]
            kh = ease(k, "out")
            hop = 6.0 * max(0, math.sin(math.pi * min(1, k / .65))) if k < .65 else 2.0 * math.sin(math.pi * (k - .65) / .35)
            fall = min(1.0, (k / .65) ** 2)
            pos = [P0[0] + (goal[0] - P0[0]) * kh, P0[1] + (goal[1] - P0[1]) * fall + max(0, hop) * (.5 if k < .65 else 1),
                   P0[2] + (goal[2] - P0[2]) * kh]
            Rm = euler([a + (b - a) * ease(k, "io") for a, b in zip(E0, E1)])
            C.place(m, pose, prev, "crown", Rm, pos)
        frames.append((t, pose, q))
        prev = pose
    m.clips["death"] = (2.0, "once", frames)


ORDER = ("idle", "move", "windup_slash", "attack_slash", "recovery_slash", "windup_summon", "cast_summon",
         "recovery_summon", "windup_shout", "attack_shout", "recovery_shout", "windup_charge", "attack_charge",
         "recovery_charge", "enrage_phase2", "enrage_phase3", "hit", "death")
CHAINS = [("windup_slash", "attack_slash", "recovery_slash"), ("windup_summon", "cast_summon", "recovery_summon"),
          ("windup_shout", "attack_shout", "recovery_shout"), ("windup_charge", "attack_charge", "recovery_charge")]
JOINS = [("windup_slash", "attack_slash"), ("windup_summon", "cast_summon"), ("windup_shout", "attack_shout"),
         ("windup_charge", "attack_charge")]


def main(check=False):
    m = build()
    clips(m)
    C.save(m, ORDER, metals=("lamina", "ponta", "elo", "gancho", "guarda", "pomo", "aro", "ricasso"), visible=(6, 5, 2.0))
    if check:
        blade_ = lambda c: c["bone"] == "sword" and c["name"].startswith(("lamina", "ponta_a", "ponta_b"))
        solid = lambda c: c["bone"] in ("body", "head", "rightLeg", "leftLeg", "rightShin", "leftShin", "tabard")
        res = C.measure(m, feet=[(f"{s}Foot", m.limbs[s]["an"]) for s in ("right", "left")], weapon=blade_, body=solid,
                        joins=JOINS)
        C.report(m, res)
        C.euler_report(m, CHAINS, "windup_slash")
    return m


if __name__ == "__main__":
    main("--check" in sys.argv)
