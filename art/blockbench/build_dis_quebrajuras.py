#!/usr/bin/env python3
"""Quebra-Juras (feéricos quebradores de juramento): 3 inimigos hostis com textura e clipes de combate.

Alvo: docs/concept/ref_raw/hostil_quebra_juras_1.webp e docs/concept/turnaround/hostil_quebra_juras_{0,1,2}.webp.
Frente = -Z, direita do personagem = +X, 2 px por unidade, atlas 256.
Corpos próprios; empacotador, pintura base, cinemática e gravação vêm de build_dis_desbotados.py.
Determinístico: regrava .bbmodel, manifesto e texturas.
Rodar: /usr/bin/python3 art/blockbench/build_dis_quebrajuras.py [id ...]
"""
import math
import sys

sys.dont_write_bytecode = True

from PIL import Image, ImageDraw  # noqa: E402

import build_dis_desbotados as B  # noqa: E402
from build_dis_desbotados import A, A2, P, R, RP, merge  # noqa: E402

hexc, tone, rnd, mott, folds, ragged, pix, per, cut = (
    B.hexc, B.tone, B.rnd, B.mott, B.folds, B.ragged, B.pix, B.per, B.cut)

# ================================================================ paleta e materiais
SKIN, SKIN_L, SKIN_D = "7e7086", "96879c", "564a60"
GREEN, GREEN_L, GREEN_D = "57613a", "737f50", "3a422a"
THORN, ROOT, ROOT_L = "1d1a17", "26231b", "454030"
PARCH = "b9a983"
GLOW = "8dff86"


def flesh(h=SKIN, seed=0, cracks=.0):
    """pele violácea: manchas escuras, veios e (opcional) fendas que brilham em verde."""
    base = mott(h, .8, seed)

    def p(f, u, v, W, H):
        col = base(f, u, v, W, H)
        r = rnd(u // 2, v // 3, seed, B.FACES.index(f), 11)
        if r < .13:
            col = tone(col, -.24)
        if cracks and f in ("north", "south") and W >= 6 and H >= 6:
            cx = int(W * (.3 + .4 * rnd(seed, 5))) + (0, 1, 1, 0, -1, -1)[(v + seed) % 6]
            if u == cx and H * .25 < v < H * .25 + max(3, H * cracks):
                return (hexc("5fd66a"), True)
        return col
    return p


def bark(h=THORN, hi="4a4236", seed=0):
    """espinho/raiz: casca quase preta com fio claro numa aresta (lê à noite)."""
    c, l = hexc(h), hexc(hi)

    def p(f, u, v, W, H):
        r = rnd(u, v // 2, seed, B.FACES.index(f))
        if f == "up":
            return tone(l, .05)
        if u == 0 and r > .25:
            return l
        return tone(c, .1 if r > .8 else -.2 if r < .2 else 0)
    return p


def cloth(h=GREEN, seed=0, teeth=(2, 6, 1, 8, 4, 0, 7, 3, 5)):
    """pano de musgo rasgado, com remendos."""
    base = folds(h, seed, 1.0)

    def patched(f, u, v, W, H):
        col = base(f, u, v, W, H)
        r = rnd(u // 3, v // 4, seed, 3)
        if r < .17:
            col = tone(col, -.22)
        elif r > .86:
            col = tone(col, .12)
        return col
    return ragged(patched, teeth, seed)


def parchment(seed=0, torn=True):
    """retalho de pergaminho em branco: borda suja, mancha e barra rasgada (sem letras)."""
    c = hexc(PARCH)

    def p(f, u, v, W, H):
        if f not in ("north", "south"):
            return tone(c, -.35)
        if torn and v >= H - 1 and (u + seed) % 3 == 0:
            return None
        col = c
        if u in (0, W - 1) or v == 0 or v >= H - 2:
            col = tone(c, -.22)
        elif rnd(u // 2, v // 2, seed) < .2:
            col = tone(c, -.1)
        elif rnd(u // 2, v // 2, seed, 2) > .85:
            col = tone(c, .12)
        return col
    return p


def glow(h=GLOW):
    c = hexc(h)
    return lambda f, u, v, W, H: (tone(c, .3 if f == "up" else -.2 if f == "down" else 0), True)


EYES = {"k": "120e16", "E": GLOW, "W": "e4ffd8", "p": "2f7a3a", "m": "140c14", "t": "d9d2b4", "d": SKIN_D,
        "l": SKIN_L}


# ================================================================ asas
def wing(shape, holes, veins, seed=0, mirror=False):
    """placa recortada (north/south) a partir de um desenho em coordenadas 0..1; ponta à esquerda (asa direita)."""
    cache = {}

    def build(W, H):
        k = 4
        im = Image.new("L", (W * k, H * k), 0)
        d = ImageDraw.Draw(im)
        xy = lambda p: (p[0] * (W * k - 1), p[1] * (H * k - 1))
        d.polygon([xy(p) for p in shape], fill=255)
        for x, y, rx, ry in holes:
            cx, cy = xy((x, y))
            d.ellipse((cx - rx * W * k, cy - ry * H * k, cx + rx * W * k, cy + ry * H * k), fill=0)
        a = im.resize((W, H), Image.BOX)
        mask = [[a.getpixel((u, v)) > 110 for u in range(W)] for v in range(H)]
        vm = Image.new("L", (W, H), 0)
        dv = ImageDraw.Draw(vm)
        for line in veins:
            dv.line([(p[0] * (W - 1), p[1] * (H - 1)) for p in line], fill=255, width=1)
        return mask, vm

    def p(f, u, v, W, H):
        if f not in ("north", "south"):
            return None
        if mirror:
            u = W - 1 - u
        if (W, H) not in cache:
            cache[(W, H)] = build(W, H)
        mask, vm = cache[(W, H)]
        if not mask[v][u]:
            return None
        inside = lambda x, y: 0 <= x < W and 0 <= y < H and mask[y][x]
        if not all(inside(u + a, v + b) for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1))):
            return hexc("463c40")
        if vm.getpixel((u, v)):
            return hexc("4a4047")
        r = rnd(u // 2, v // 2, seed)
        c = hexc("7a6e62" if (u / W + v / H) < .95 else "685c60")
        return tone(c, -.14 if r < .2 else .09 if r > .82 else 0)
    return p


UPPER = [(0, 0), (.28, 0), (.4, .06), (.6, .08), (.76, .22), (.9, .44), (1, .7), (1, 1), (.72, 1),
         (.58, .9), (.38, .92), (.3, .74), (.12, .7), (.1, .52), (0, .4), (.04, .2)]
UPPER_H = [(.22, .22, .09, .075), (.3, .52, .045, .055), (.6, .34, .075, .055), (.72, .7, .055, .075)]
UPPER_V = [[(1, .94), (.6, .6), (.16, .1)], [(.84, .82), (.72, .42)], [(.62, .64), (.3, .62)]]
LOWER = [(1, .1), (1, .76), (.82, .78), (.68, 1), (.46, .9), (.24, 1), (.14, .8), (0, .72), (.06, .48), (0, .24),
         (.2, .1), (.38, 0), (.56, .08), (.8, 0)]
LOWER_H = [(.26, .52, .085, .12), (.56, .6, .075, .11)]
LOWER_V = [[(1, .36), (.5, .32), (.08, .3)], [(.8, .42), (.42, .84)]]


def wings(m, root, w1, h1, w2, h2, lift=0, sweep=24, seed=0):
    """par superior + par inferior; root = (x, y, z) da raiz da asa direita."""
    x, y, z = root
    for s, t, side in ((1, "r", "right"), (-1, "l", "left")):
        bone = f"{side}Wing"
        m.bone(bone, "body", (x * s, y, z), rest=(0, -sweep * s, 0))
        px = (x * s, y, z)
        x0, x1 = sorted((x * s - .6 * s, x * s + (w1 - .6) * s))
        m.box(bone, f"asa_sup_{t}", (x0, y - h1 * .2 + lift, z), (x1, y + h1 * .8 + lift, z + .4),
              wing(UPPER, UPPER_H, UPPER_V, seed, s < 0), rot=[0, 0, 4 * s], pivot=px)
        x0, x1 = sorted((x * s - .5 * s, x * s + (w2 - .5) * s))
        m.box(bone, f"asa_inf_{t}", (x0, y - h2 * .85 + lift, z + .5), (x1, y + h2 * .15 + lift, z + .9),
              wing(LOWER, LOWER_H, LOWER_V, seed + 3, s < 0), rot=[0, 0, -6 * s], pivot=px)
        m.cbox(bone, f"asa_raiz_{t}", (x * s + .9 * s, y + .6, z - .1), (3.0, 1.2, 1.2), mott("4a3f4c", seed=seed + 5),
               rot=[0, 0, 32 * s])


def flap(k, fold=0, lift=0):
    """k = batida para trás/frente; fold = fecha para trás; lift = levanta as pontas."""
    return {"rightWing": R(0, -k - fold, lift), "leftWing": R(0, k + fold, -lift)}


# ================================================================ peças comuns
def crown(m, cx, y, cz, w, d, seed=0, bone="head"):
    """coroa de espinhos: aro trançado e pontas tortas."""
    hw, hd = w / 2, d / 2
    br = bark(seed=seed)
    m.box(bone, "coroa_f", (cx - hw - .5, y, cz - hd - .5), (cx + hw + .5, y + 1.1, cz - hd + .4), br)
    m.box(bone, "coroa_b", (cx - hw - .5, y + .1, cz + hd - .4), (cx + hw + .5, y + 1.2, cz + hd + .5), br)
    m.box(bone, "coroa_r", (cx + hw - .4, y + .2, cz - hd), (cx + hw + .55, y + 1.0, cz + hd), br)
    m.box(bone, "coroa_l", (cx - hw - .55, y + .2, cz - hd), (cx - hw + .4, y + 1.0, cz + hd), br)
    pts = []
    for i in range(4):
        fx = -hw + .3 + (w - .6) * i / 3
        pts += [(fx, -hd - .2), (fx + .5 * (-1) ** i, hd + .2)]
    for i in range(2):
        fz = -hd + d * (i + 1) / 3
        pts += [(-hw - .2, fz), (hw + .2, fz)]
    for i, (px, pz) in enumerate(pts):
        h = .9 + 1.1 * rnd(seed, i)
        rz = -px / max(hw, 1) * 30 + (30 if i % 2 else -30)
        m.box(bone, f"espinho{i}", (cx + px - .4, y + .6, cz + pz - .4), (cx + px + .4, y + .8 + h, cz + pz + .4),
              br, rot=[pz / max(hd, 1) * 24, 0, rz], pivot=[cx + px, y + .8, cz + pz])
    for i, (fx, rz) in enumerate(((-hw * .5, 17), (hw * .45, -15))):
        m.cbox(bone, f"coroa_tranca{i}", (cx + fx, y + .8, cz - hd - .35), (w * .65, .6, .6), br, rot=[0, 0, rz])
        m.cbox(bone, f"coroa_trancab{i}", (cx - fx, y + .9, cz + hd + .35), (w * .65, .6, .6), br, rot=[0, 0, rz])


def hand(m, bone, tag, ha, s, paint, fingers=True, size=2.0):
    """punho ossudo com três dedos compridos."""
    m.cbox(bone, f"mao_{tag}", (ha[0], ha[1], ha[2]), (size, size, size), paint)
    if fingers:
        for n, dx in enumerate((-.7, .05, .8)):
            m.cbox(bone, f"dedo{n}_{tag}", (ha[0] + dx, ha[1] - size * .9, ha[2] - .7 - .1 * n),
                   (.6, 2.2, .7), flesh(SKIN_L, 40 + n), rot=[14, 0, dx * 10 * s])


def legs(m, thigh_w, shin_w, foot_len, seed=0):
    """pernas finas e nodosas, pés longos."""
    for side, s, t in ((("right", 1, "r"), ("left", -1, "l"))):
        hip, kn = m.bones[f"{side}Leg"]["pivot"], m.bones[f"{side}Shin"]["pivot"]
        ft = m.bones[f"{side}Shin"]["tip"]
        m.seg(f"{side}Leg", f"coxa_{t}", hip, kn, thigh_w, thigh_w, flesh(SKIN, seed + 1 + (s > 0)), .5)
        m.cbox(f"{side}Shin", f"joelho_{t}", tuple(kn), (thigh_w + .2, thigh_w + .1, thigh_w + .4),
               flesh(SKIN_D, seed + 3))
        ankle = (ft[0], ft[1], ft[2])
        m.seg(f"{side}Shin", f"canela_{t}", kn, ankle, shin_w, shin_w, flesh(SKIN_L, seed + 5 + (s > 0)), .35)
        x = ft[0]
        m.box(f"{side}Shin", f"pe_{t}", (x - 1.3, 0, ft[2] - foot_len), (x + 1.3, 1.6, ft[2] + 1.0),
              flesh(SKIN, seed + 7))
        m.box(f"{side}Shin", f"dedaopes_{t}", (x - .9, 0, ft[2] - foot_len - 1.0), (x + .9, 1.0, ft[2] - foot_len + .3),
              flesh(SKIN_D, seed + 8))


def scrap(m, bone, name, c, w, h, seed=0, rz=0, pin=True):
    """pergaminho preso por um prego de espinho."""
    x, y, z = c
    m.cbox(bone, f"perg_{name}", (x, y - h / 2, z), (w, h, .45), parchment(seed), rot=[0, 0, rz], pivot=[x, y, z])
    if pin:
        m.cbox(bone, f"prego_{name}", (x, y - .15, z - .45), (.8, 1.0, .8), bark(seed=seed), rot=[0, 0, 24 + rz],
               pivot=[x, y - .15, z - .45])


def ik(S, T, l1, l2, pole):
    """dois ossos: direções (braço, antebraço) para a mão em S chegar a T."""
    d = [b - a for a, b in zip(S, T)]
    n = min(max(math.sqrt(sum(v * v for v in d)), abs(l1 - l2) + .05), l1 + l2 - .02)
    u = B.unit(d)
    a = (l1 * l1 - l2 * l2 + n * n) / (2 * n)
    h = math.sqrt(max(0, l1 * l1 - a * a))
    dot = sum(p * q for p, q in zip(pole, u))
    q = B.unit([p - dot * v for p, v in zip(pole, u)])
    el = [s + v * a + w * h for s, v, w in zip(S, u, q)]
    end = [s + v * n for s, v in zip(S, u)]
    return [e - s for e, s in zip(el, S)], [t - e for t, e in zip(end, el)]


def loop(n, length, fn):
    """n amostras de fn(fase) num ciclo fechado."""
    return [(round(length * i / n, 3), fn(2 * math.pi * (i % n) / n)) for i in range(n + 1)]


# ================================================================ 1. TRAPACEIRO
def trapaceiro():
    m = B.Model("quebra_jura_trapaceiro")
    B.skeleton(m, 11.6, 12.4, (0, 20.8, -2.6), (4.6, 20.4, -1.7), (8.0, 15.4, -.4), (10.0, 10.6, -2.2),
               (5.6, 6.6, -2.6), (7.0, 1.2, .9))
    m.bone("skirtF", "body", (0, 13, -2.0))
    m.bone("skirtB", "body", (0, 13, 2.0))
    m.bone("skirtR", "body", (2.8, 13, 0))
    m.bone("skirtL", "body", (-2.8, 13, 0))

    # tronco magro e curvado
    m.box("body", "bacia", (-2.6, 10.8, -1.5), (2.6, 13.2, 1.7), flesh(SKIN_D, 1))
    ribs = pix(["..........", "..dddddd..", "....ll....", ".dd.ll.dd.", "....ll....", "..dd..dd..", "....dd....",
                "..........", "..........", ".........."], EYES, flesh(SKIN, 2))
    m.box("body", "ventre", (-2.2, 12.6, -2.0), (2.2, 17.0, .9), per(flesh(SKIN, 2), north=ribs),
          rot=[-12, 0, 0], pivot=[0, 13, 0])
    m.box("body", "peito", (-3.6, 16.0, -3.6), (3.6, 21.0, .6), per(flesh(SKIN, 3), north=flesh(SKIN, 3)),
          rot=[-16, 0, 0], pivot=[0, 16.5, -1])
    m.box("body", "corcunda", (-3.2, 17.4, -1.0), (3.2, 22.0, 1.8), flesh(SKIN_D, 4), rot=[-28, 0, 0], pivot=[0, 18, 0])
    # capelete de musgo em tiras
    for s, t in ((1, "r"), (-1, "l")):
        m.cbox("body", f"manto_ombro_{t}", (3.8 * s, 21.0, -1.6), (3.6, 2.2, 4.6), cloth(GREEN_L, 2 + s, (0, 2, 1, 3)),
               rot=[0, 0, -16 * s])
        m.cbox("body", f"manto_tira_{t}", (2.9 * s, 18.8, -4.3), (2.4, 5.6, .8), cloth(GREEN, 4 + s, (1, 4, 0, 5, 2)),
               rot=[-8, 0, -13 * s])
    m.box("body", "gola", (-2.6, 20.0, -4.2), (2.6, 21.8, -1.0), mott(GREEN_D, seed=3), rot=[-10, 0, 0])
    m.box("body", "manto_costas", (-4.2, 15.8, .2), (4.2, 22.4, 1.9), cloth(GREEN_D, 6, (2, 6, 0, 4, 7, 1)),
          rot=[-26, 0, 0], pivot=[0, 22, .8])
    scrap(m, "body", "peito", (-2.7, 20.2, -5.2), 2.8, 3.6, 1, 7)
    # cinto e saia de retalhos
    m.box("body", "cinto", (-2.9, 12.2, -2.4), (2.9, 13.7, 2.1), mott("2e2620", seed=5))
    scrap(m, "body", "cinto", (-1.3, 13.2, -3.9), 2.2, 3.2, 2, -9)
    m.box("skirtF", "saia_f_r", (.2, 6.0, -2.9), (3.6, 12.8, -2.2), cloth(GREEN, 1), rot=[10, 0, 8], pivot=[1.6, 12.8, -2.4])
    m.box("skirtF", "saia_f_l", (-3.6, 6.6, -2.8), (-.6, 12.8, -2.1), cloth(GREEN_L, 3, (4, 1, 6, 0, 3, 8)),
          rot=[10, 0, -8], pivot=[-1.6, 12.8, -2.4])
    m.box("skirtF", "saia_tira", (-.9, 7.4, -3.2), (.9, 12.6, -2.7), cloth(GREEN_D, 5, (1, 5, 2)), rot=[7, 0, 0])
    m.box("skirtB", "saia_b", (-3.6, 5.4, 1.7), (3.6, 13.0, 2.5), cloth(GREEN, 2, (2, 7, 0, 5, 9, 3, 1)),
          rot=[-12, 0, 0], pivot=[0, 12.8, 2])
    for s, t, bone in ((1, "r", "skirtR"), (-1, "l", "skirtL")):
        m.cbox(bone, f"saia_lado_{t}", (3.3 * s, 9.6, 0), (.8, 6.8, 4.2), cloth(GREEN_D, 3 + s, (1, 5, 0, 3, 6)),
               rot=[0, 0, 16 * s])

    # cabeça grande, sorriso largo, orelhas em ponta, coroa
    smile = pix(
        [".............",
         ".....d.......",
         "..dd.....dd..",
         ".kkkk...kkkk.",
         ".kEWk...kWEk.",
         ".kEEk...kEEk.",
         ".kkkk.d.kkkk.",
         "m.....d.....m",
         "mm.........mm",
         "mtmtmtmtmtmtm",
         "mmtmtmtmtmtmm",
         ".mmmmmmmmmmm."], EYES, flesh(SKIN_L, 6), glow="EW")
    m.box("head", "rosto", (-3.25, 21.0, -6.2), (3.25, 27.0, -.6), per(flesh(SKIN, 7), north=smile))
    m.box("head", "queixo", (-2.0, 20.2, -6.0), (2.0, 21.2, -3.6), flesh(SKIN_D, 8))
    m.box("head", "pescoco", (-1.1, 19.4, -2.8), (1.1, 22.0, -.8), flesh(SKIN_D, 9))
    for s, t in ((1, "r"), (-1, "l")):
        ear = ["o....", "ooo..", ".oppo", "..ooo"]
        x0, x1 = sorted((3.2 * s, 5.6 * s))
        m.box("head", f"orelha_{t}", (x0, 23.6, -3.6), (x1, 25.8, -3.1), cut(ear, {"o": SKIN_L, "p": SKIN_D}, mirror=s < 0),
              rot=[0, -28 * s, 0], pivot=[3.2 * s, 24.6, -3.3])
    crown(m, 0, 26.4, -3.4, 6.5, 5.6, 1)

    wings(m, (1.6, 20.4, 2.6), 12.0, 12.0, 10.5, 5.5, lift=.4, sweep=36, seed=1)

    # braços longos e adagas de espinho
    for side, s, t in (("right", 1, "r"), ("left", -1, "l")):
        sh, el = m.bones[f"{side}Arm"]["pivot"], m.bones[f"{side}Forearm"]["pivot"]
        ha = m.bones[f"{side}Forearm"]["tip"]
        a, fa = f"{side}Arm", f"{side}Forearm"
        m.seg(a, f"braco_{t}", sh, el, 1.9, 1.9, flesh(SKIN, 20 + s), .5)
        m.cbox(fa, f"cotovelo_{t}", tuple(el), (2.3, 2.3, 2.3), flesh(SKIN_D, 22 + s))
        m.seg(fa, f"antebraco_{t}", el, ha, 1.8, 1.8, flesh(SKIN_L, 24 + s), .4)
        hand(m, fa, t, ha, s, flesh(SKIN, 26 + s), fingers=False, size=2.4)
        m.cbox(fa, f"dedos_{t}", (ha[0] + .1 * s, ha[1] - .3, ha[2] - 1.3), (2.2, 1.8, .8), flesh(SKIN_L, 27))
        d = f"dagger_{t}"
        rest = B.to_euler(B.rot_between((0, -1, 0), (.42 * s, -.86, -.24)))
        hx, hy, hz = ha
        m.bone(d, fa, ha, rest=[round(v, 2) for v in rest], tip=(hx, hy - 9, hz))
        br = bark(seed=4 + s, hi="55503f")
        m.box(d, f"adaga_cabo_{t}", (hx - .55, hy - 1.2, hz - .55), (hx + .55, hy + 2.4, hz + .55), br)
        m.box(d, f"adaga_guarda_{t}", (hx - 1.7, hy - 2.0, hz - .6), (hx + 1.7, hy - 1.0, hz + .6), br)
        m.box(d, f"adaga_lamina_{t}", (hx - .8, hy - 7.6, hz - .4), (hx + .8, hy - 1.8, hz + .4), br)
        m.box(d, f"adaga_ponta_{t}", (hx - .4, hy - 10.4, hz - .3), (hx + .4, hy - 7.4, hz + .3), br)
        for n, (dy, side_, rz) in enumerate(((-3.4, 1, 42), (-5.4, -1, -42), (-7.2, 1, 38))):
            m.cbox(d, f"adaga_esp{n}_{t}", (hx + 1.0 * side_, hy + dy, hz), (.55, 2.0, .55), br, rot=[0, 0, -rz])
        m.cbox(d, f"adaga_pomo_{t}", (hx, hy + 2.8, hz), (.8, 1.4, .8), br, rot=[0, 0, 30 * s])

    legs(m, 2.0, 1.7, 2.4, 30)
    trapaceiro_anims(m)
    B.write(m)


def skirt(f=0, b=0, s=0):
    return B.cloth(f, b, s)


def trapaceiro_anims(m):
    G = ("asa", "saia", "manto", "perg", "prego", "adaga", "espinho", "coroa")

    def arms(ru, rf, lu, lf, dr=None, dl=None):
        d = {"rightArm": A(*ru), "rightForearm": A(*rf), "leftArm": A(*lu), "leftForearm": A(*lf)}
        if dr:
            d["dagger_r"] = A(*dr)
        if dl:
            d["dagger_l"] = A(*dl)
        return d

    DR, DL = (.42, -.86, -.24), (-.42, -.86, -.24)

    def guard(k=0, z=0):
        return arms((.42 + .04 * k, -.9, .22), (.3, -.85, -.42 - .05 * k + z), (-.42 - .04 * k, -.9, .22),
                    (-.3, -.85, -.42 - .05 * k - z), DR, DL)

    def idle(a):
        s, c = math.sin(a), math.cos(a)
        twitch = max(0, math.sin(2 * a - 1)) ** 6
        return merge({"body": R(-2 - 2 * s), "root": P(0, 0, 0),
                      "head": R(3 * s, 9 * math.sin(a), 7 * math.sin(a + 1.3) + 8 * twitch)},
                     guard(.5 + .5 * s), flap(4 * math.sin(2 * a) + 10 * twitch, 0, 3 * s),
                     skirt(2 * math.sin(a - .7), -2 * math.sin(a - .7), 2 + 1.5 * math.sin(a - 1)))
    clip = B.clip
    clip(m, "idle", 2.4, loop(8, 2.4, idle), "loop", ground=G)
    rest = idle(0)

    def stride(a, s, c):
        return merge({"body": R(-12 + 2 * math.cos(2 * a), 7 * s, 0), "head": R(9, -6 * s, 6 * c)},
                     arms((.6, -.78, .25 * s), (.4, -.8, -.45 + .3 * s), (-.6, -.78, -.25 * s), (-.4, -.8, -.45 - .3 * s),
                          (.55, -.5, .65), (-.55, -.5, .65)),
                     flap(10 * math.cos(2 * a), 6), skirt(10 * abs(s) + 4, -12 - 6 * abs(c), 5))
    B.walk(m, .8, 30, stride, ground=G)

    # windup: recolhe as duas adagas junto ao rosto/ombros, pontas à frente, agacha e abre as asas
    low = {"rightLeg": R(26, 0, 6), "rightShin": R(-46), "leftLeg": R(6, 0, -6), "leftShin": R(-36)}
    cocked = arms((.85, -.15, .55), (-.25, .7, -.66), (-.85, -.15, .55), (.25, .7, -.66), (.2, .1, -1), (-.2, .1, -1))
    start = merge({"body": R(10, 0, 0), "head": R(-12, 0, 14)}, low, cocked, flap(-22, 0, 14), skirt(10, -8, 9))
    clip(m, "windup", .5, [
        (0, rest),
        (.14, merge({"body": R(-12), "head": R(8)}, {k: {"r": [v * .7 for v in d["r"]]} for k, d in low.items()},
                    arms((.7, -.7, -.1), (.2, -.35, -.9), (-.7, -.7, -.1), (-.2, -.35, -.9), (.4, -.55, -.75),
                         (-.4, -.55, -.75)), flap(10, 0, -4), skirt(4, -3, 4))),
        (.34, merge(start, {"body": R(13), "head": R(-15, 0, 16)}, flap(-26, 0, 18))),
        (.5, start)], ground=G, lag={"skirtF": .04, "skirtB": .05})
    # ataque: estocada dupla (direita, depois esquerda)
    lunge = {"rightLeg": R(40, 0, 6), "rightShin": R(-48), "leftLeg": R(-20, 0, -6), "leftShin": R(-16)}
    stab_r = merge({"body": RP((-18, 26, 0), (0, -.4, -2.6)), "head": R(14, -22, 4)}, lunge,
                   arms((.2, -.12, -1), (-.2, -.02, -1), (-.8, -.3, .5), (.1, .6, -.8), (-.12, -.04, -1), (-.2, .1, -1)),
                   flap(20, 14, 8), skirt(26, -30, 10))
    back_ = merge({"body": RP((-12, 0, 0), (0, -.2, -2.0)), "head": R(8, 0, 6)}, lunge,
                  arms((.6, -.3, .1), (-.1, .2, -1), (-.6, -.3, .1), (.1, .2, -1), (.05, .05, -1), (-.05, .05, -1)),
                  flap(2, 8, 8), skirt(16, -20, 9))
    stab_l = merge({"body": RP((-22, -28, 0), (0, -.6, -3.2)), "head": R(18, 24, -6)}, lunge,
                   arms((.75, -.55, .35), (.25, -.3, -.9), (-.2, -.14, -1), (.2, -.04, -1), (.3, -.5, -.8), (.12, -.05, -1)),
                   flap(26, 16, 4), skirt(30, -36, 12))
    clip(m, "attack", .25, [(0, start), (.07, stab_r), (.12, back_), (.19, stab_l), (.25, stab_l)], ground=G,
         lag={"skirtB": .02})
    clip(m, "recovery", .6, [
        (0, stab_l),
        (.18, merge(stab_l, {"body": RP((-25, -30, 0), (0, -.8, -3.0)), "head": R(20, 26, -12)}, flap(8, 4, -8),
                    skirt(18, -16, 6))),
        (.42, merge({"body": R(-4, -6, 0), "head": R(4, 4, -2), "rightLeg": R(8), "rightShin": R(-10),
                     "leftShin": R(-8)}, guard(.6), flap(-8, 0, 4), skirt(-4, 5, 1))),
        (.6, rest)], ground=G, lag={"skirtF": .04, "skirtB": .05})
    flinch = merge({"body": RP((18, -12, 6), (0, 0, 1.6)), "head": R(-18, 14, 16), "rightLeg": R(12),
                    "rightShin": R(-22), "leftShin": R(-10)},
                   arms((.9, -.35, .2), (.6, .35, -.7), (-.9, -.35, .2), (-.6, .35, -.7), (.6, -.2, -.6), (-.6, -.2, -.6)),
                   flap(30, 8, -10), skirt(-12, 10, 8))
    clip(m, "hit", .3, [(0, rest), (.08, flinch), (.3, rest)], ground=G)
    # morte: recua, cai de joelhos e tomba de bruços com as asas murchas
    kneel = {"rightLeg": R(30, 0, 8), "rightShin": R(-100), "leftLeg": R(52, 0, -8), "leftShin": R(-118)}
    down = merge({"body": RP((-70, 6, -8), (0, -2.0, -.6)), "head": R(52, 22, 16),
                  "rightLeg": R(50, 0, 16), "rightShin": R(-118), "leftLeg": R(64, 0, -16), "leftShin": R(-126)},
                 arms((.85, -.45, -.2), (.5, -.1, -.86), (-.85, -.45, -.2), (-.5, -.1, -.86), (.55, 0, -.83),
                      (-.55, 0, -.83)),
                 {"rightWing": R(0, -30, -36), "leftWing": R(0, 30, 36)}, skirt(40, -4, 24))
    clip(m, "death", 1.2, [
        (0, rest),
        (.2, merge({"body": RP((20, 0, 6), (0, 0, 1.0)), "head": R(-26, 0, 10)},
                   arms((.9, .2, .2), (.5, .8, -.3), (-.9, .2, .2), (-.5, .8, -.3), (.5, .5, -.7), (-.5, .5, -.7)),
                   flap(-20, 0, 24), skirt(-6, 6, 14))),
        (.6, merge({"body": R(-14, 0, -6), "head": R(-12, -10, -12)}, kneel,
                   arms((.6, -.8, -.1), (.35, -.7, -.6), (-.6, -.8, -.1), (-.35, -.7, -.6), (.5, -.5, -.7),
                        (-.5, -.5, -.7)), flap(6, 0, -8), skirt(24, -8, 14))),
        (.95, merge(down, {"body": RP((-76, 6, -9), (0, -2.0, -.6))}, {"rightWing": R(0, -34, -44),
                                                                        "leftWing": R(0, 34, 44)})),
        (1.2, down)], "hold", ground=("asa", "saia", "manto", "perg", "prego", "adaga", "espinho"))


BUILDERS = {"quebra_jura_trapaceiro": trapaceiro}

if __name__ == "__main__":
    for name in (sys.argv[1:] or BUILDERS):
        BUILDERS[name]()
