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
GREEN, GREEN_L, GREEN_D = "5e693f", "7b8855", "414a2f"
THORN, ROOT, ROOT_L = "1d1a17", "26231b", "454030"
PARCH = "c9b990"
GLOW = "a6ff9a"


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
            col = tone(c, -.34)
        elif rnd(u // 2, v // 2, seed) < .2:
            col = tone(c, -.1)
        elif rnd(u // 2, v // 2, seed, 2) > .85:
            col = tone(c, .12)
        return col
    return p


def glow(h=GLOW):
    c = hexc(h)
    return lambda f, u, v, W, H: (tone(c, .3 if f == "up" else -.2 if f == "down" else 0), True)


EYES = {"k": "120e16", "E": GLOW, "W": "f2ffea", "p": "2f7a3a", "m": "140c14", "t": "d9d2b4", "d": SKIN_D,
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
        if f == "south":
            u = W - 1 - u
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
        c = hexc("746e5c" if (u / W + v / H) < .95 else "62575c")
        return tone(c, -.14 if r < .2 else .09 if r > .82 else 0)
    return p


UPPER = [(0, 0), (.24, 0), (.36, .08), (.54, .14), (.7, .32), (.86, .46), (1, .7), (1, 1), (.8, .96), (.66, .82),
         (.46, .78), (.36, .66), (.18, .6), (.16, .44), (.02, .34), (.06, .18)]
UPPER_H = [(.19, .18, .085, .08), (.36, .44, .05, .06), (.56, .4, .08, .065), (.76, .72, .06, .07)]
UPPER_V = [[(1, .9), (.6, .6), (.14, .1)], [(.82, .8), (.66, .42)], [(.66, .66), (.3, .54)]]
LOWER = [(1, 0), (1, .62), (.8, .66), (.64, .88), (.44, .76), (.22, 1), (.14, .78), (0, .82), (.08, .56), (0, .36),
         (.2, .28), (.36, .12), (.56, .2), (.78, .02)]
LOWER_H = [(.25, .56, .085, .12), (.57, .48, .085, .11)]
LOWER_V = [[(1, .3), (.5, .4), (.08, .66)], [(.8, .34), (.44, .74)]]


def wings(m, root, w1, h1, w2, h2, lift=0, sweep=24, seed=0, spread=4):
    """par superior + par inferior; root = (x, y, z) da raiz da asa direita."""
    x, y, z = root
    for s, t, side in ((1, "r", "right"), (-1, "l", "left")):
        bone = f"{side}Wing"
        m.bone(bone, "body", (x * s, y, z), rest=(0, -sweep * s, 0))
        px = (x * s, y, z)
        x0, x1 = sorted((x * s - .6 * s, x * s + (w1 - .6) * s))
        m.box(bone, f"asa_sup_{t}", (x0, y - h1 * .12 + lift, z), (x1, y + h1 * .88 + lift, z + .4),
              wing(UPPER, UPPER_H, UPPER_V, seed, s < 0), rot=[0, 0, spread * s], pivot=px)
        x0, x1 = sorted((x * s - .5 * s, x * s + (w2 - .5) * s))
        m.box(bone, f"asa_inf_{t}", (x0, y - h2 * 1.05 + lift, z + .5), (x1, y - h2 * .05 + lift, z + .9),
              wing(LOWER, LOWER_H, LOWER_V, seed + 3, s < 0), rot=[0, 0, -7 * s], pivot=px)
        m.cbox(bone, f"asa_raiz_{t}", (x * s + .9 * s, y + .6, z - .1), (3.0, 1.2, 1.2), mott("4a3f4c", seed=seed + 5),
               rot=[0, 0, 32 * s])


def flap(k, fold=0, lift=0):
    """k = batida para trás/frente; fold = fecha para trás; lift = levanta as pontas."""
    return {"rightWing": R(0, -k - fold, lift), "leftWing": R(0, k + fold, -lift)}


# ================================================================ continuidade de ângulos
def nearest(e, ref):
    """representação de Euler (x,y,z ou a equivalente x+180, 180-y, z+180) mais próxima de `ref`."""
    cands = (e, (e[0] + 180, 180 - e[1], e[2] + 180))
    fit = [[v + 360 * round((r - v) / 360) for v, r in zip(c, ref)] for c in cands]
    return min(fit, key=lambda c: sum(abs(a - b) for a, b in zip(c, ref)))


def finish(m):
    """os clipes de combate se emendam sem giros: recovery termina no repouso, attack no começo do recovery."""
    idle = m.clips["idle"][2]
    for name, after in (("recovery", None), ("attack", "recovery"), ("windup", "attack")):
        for bone, ch in m.clips[name][2].items():
            if "r" not in ch:
                continue
            rest = m.bones[bone]["rest"]
            src = m.clips[after][2] if after else idle
            ref = src.get(bone, {}).get("r", [(0, (0, 0, 0))])[0][1]
            ref = [a + b for a, b in zip(ref, rest)]
            vals = ch["r"]
            for i in range(len(vals) - 1, -1, -1):
                t, v = vals[i]
                ref = nearest([a + b for a, b in zip(v, rest)], ref)
                vals[i] = (t, [round(a - b, 2) for a, b in zip(ref, rest)])
    B.write(m)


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
               flesh(SKIN, seed + 3))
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
    for side, kn, ft in (("right", (6.4, 6.8, -3.2), (8.4, 1.2, -1.8)), ("left", (-6.2, 6.0, -.8), (-8.0, 1.2, 3.2))):
        m.bones[f"{side}Leg"]["tip"] = list(kn)
        m.bones[f"{side}Shin"].update(pivot=list(kn), tip=list(ft))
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
    scrap(m, "body", "cinto", (-1.3, 13.2, -3.0), 2.2, 3.2, 2, -9)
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

    wings(m, (1.6, 20.4, 2.6), 12.0, 12.0, 10.5, 5.5, lift=-.8, sweep=32, seed=1, spread=2)

    # braços longos e adagas de espinho
    for side, s, t in (("right", 1, "r"), ("left", -1, "l")):
        sh, el = m.bones[f"{side}Arm"]["pivot"], m.bones[f"{side}Forearm"]["pivot"]
        ha = m.bones[f"{side}Forearm"]["tip"]
        a, fa = f"{side}Arm", f"{side}Forearm"
        m.seg(a, f"braco_{t}", sh, el, 1.9, 1.9, flesh(SKIN, 20 + s), .5)
        m.cbox(fa, f"cotovelo_{t}", tuple(el), (2.3, 2.3, 2.3), flesh(SKIN, 22 + s))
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
    finish(m)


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
                 {"rightWing": R(0, -30, -36), "leftWing": R(0, 30, 36)}, skirt(-24, -4, 24))
    clip(m, "death", 1.2, [
        (0, rest),
        (.2, merge({"body": RP((20, 0, 6), (0, 0, 1.0)), "head": R(-26, 0, 10)},
                   arms((.9, .2, .2), (.5, .8, -.3), (-.9, .2, .2), (-.5, .8, -.3), (.5, .5, -.7), (-.5, .5, -.7)),
                   flap(-20, 0, 24), skirt(-6, 6, 14))),
        (.6, merge({"body": R(-14, 0, -6), "head": R(-12, -10, -12)}, kneel,
                   arms((.6, -.8, -.1), (.35, -.7, -.6), (-.6, -.8, -.1), (-.35, -.7, -.6), (.7, -.05, -.72),
                        (-.7, -.05, -.72)), flap(6, 0, -8), skirt(-6, -8, 14))),
        (.95, merge(down, {"body": RP((-76, 6, -9), (0, -2.0, -.6))}, {"rightWing": R(0, -34, -44),
                                                                        "leftWing": R(0, 34, 44)})),
        (1.2, down)], "hold", ground=("asa", "saia", "manto", "perg", "prego", "adaga", "espinho"))


# ================================================================ 2. ARQUEIRO
BOW_HALF, BOW_DRAW = 10.5, 6.5


def arqueiro():
    m = B.Model("quebra_jura_arqueiro")
    B.skeleton(m, 20.0, 22.0, (0, 31.4, -.6), (4.6, 30.2, 0), (6.1, 22.8, .4), (7.0, 15.4, -1.0),
               (3.6, 10.8, -.8), (4.9, 1.2, .4))
    m.bone("skirtF", "body", (0, 22.4, -1.8))
    m.bone("skirtB", "body", (0, 22.4, 1.8))
    m.bone("skirtR", "body", (2.6, 22.4, 0))
    m.bone("skirtL", "body", (-2.6, 22.4, 0))

    m.box("body", "bacia", (-2.6, 19.6, -1.4), (2.6, 22.4, 1.4), flesh(SKIN_D, 1))
    ribs = pix(["........", ".dd..dd.", "...ll...", ".dd..dd.", "...ll...", "..d..d..", "...dd...", "........",
                "...dd...", "........", "........"], EYES, flesh(SKIN, 2))
    m.box("body", "ventre", (-1.9, 21.8, -1.3), (1.9, 27.0, 1.1), per(flesh(SKIN, 2), north=ribs))
    m.box("body", "peito", (-3.2, 26.4, -2.0), (3.2, 31.4, 1.6), flesh(SKIN, 3))
    for s, t in ((1, "r"), (-1, "l")):
        m.cbox("body", f"manto_ombro_{t}", (3.6 * s, 30.9, -.1), (3.2, 2.2, 4.4), cloth(GREEN_L, 2 + s, (0, 2, 1, 3)),
               rot=[0, 0, -14 * s])
        m.cbox("body", f"manto_tira_{t}", (2.5 * s, 28.0, -2.35), (2.2, 6.4, .7), cloth(GREEN, 4 + s, (1, 4, 0, 6, 2)),
               rot=[0, 0, -9 * s])
    m.box("body", "gola", (-2.4, 30.4, -2.5), (2.4, 32.0, .4), mott(GREEN_D, seed=3))
    m.box("body", "manto_costas", (-3.6, 24.6, 1.2), (3.6, 32.0, 2.4), cloth(GREEN_D, 6, (2, 7, 0, 4, 9, 1)),
          rot=[-7, 0, 0], pivot=[0, 32, 1.6])
    scrap(m, "body", "peito", (-2.0, 30.4, -2.85), 2.8, 3.8, 1, 5)
    m.box("body", "cinto", (-2.9, 21.6, -1.9), (2.9, 23.2, 1.9), mott("2e2620", seed=5))
    scrap(m, "body", "cinto", (2.0, 22.6, -2.45), 2.2, 3.6, 2, -7)
    scrap(m, "body", "costas", (-2.4, 22.6, 3.0), 2.2, 3.4, 4, 8, pin=False)
    m.box("skirtF", "saia_f_r", (.5, 12.4, -2.4), (3.1, 22.4, -1.7), cloth(GREEN, 1), rot=[6, 0, 6], pivot=[1.6, 22.4, -2])
    m.box("skirtF", "saia_f_l", (-3.1, 13.6, -2.3), (-.5, 22.4, -1.6), cloth(GREEN_L, 3, (4, 1, 8, 0, 3, 6)),
          rot=[6, 0, -6], pivot=[-1.6, 22.4, -2])
    m.box("skirtF", "saia_tira", (-.9, 15.0, -2.1), (.9, 22.0, -1.6), cloth(GREEN_D, 5, (1, 6, 2)))
    m.box("skirtB", "saia_b", (-3.1, 11.0, 1.4), (3.1, 22.6, 2.2), cloth(GREEN, 2, (2, 8, 0, 5, 11, 3, 1)),
          rot=[-7, 0, 0], pivot=[0, 22.4, 1.8])
    m.box("skirtB", "saia_b2", (-2.0, 14.0, 2.1), (2.0, 21.6, 2.8), cloth(GREEN_L, 7, (5, 1, 7, 0)),
          rot=[-9, 0, 0], pivot=[0, 22, 2.2])
    for s, t, bone in ((1, "r", "skirtR"), (-1, "l", "skirtL")):
        m.cbox(bone, f"saia_lado_{t}", (3.2 * s, 17.4, 0), (.8, 10.0, 3.6), cloth(GREEN_D, 3 + s, (1, 7, 0, 4, 9)),
               rot=[0, 0, 7 * s])

    smile = pix(["...........",
                 "....d......",
                 ".dd.....dd.",
                 "kkkk...kkkk",
                 "kEWk...kWEk",
                 "kEEk...kEEk",
                 "kkkk.d.kkkk",
                 ".....d.....",
                 "m.........m",
                 "mtmtmtmtmtm",
                 "mmtmtmtmtmm",
                 ".mmmmmmmmm."], EYES, flesh(SKIN_L, 6), glow="EW")
    m.box("head", "rosto", (-2.75, 32.0, -3.6), (2.75, 38.0, 1.4), per(flesh(SKIN, 7), north=smile))
    m.box("head", "queixo", (-1.6, 31.3, -3.4), (1.6, 32.2, -1.4), flesh(SKIN_D, 8))
    m.box("head", "pescoco", (-.9, 30.8, -1.2), (.9, 32.6, .6), flesh(SKIN_D, 9))
    for s, t in ((1, "r"), (-1, "l")):
        ear = ["o....", "ooo..", ".oppo", "..ooo"]
        x0, x1 = sorted((2.7 * s, 4.7 * s))
        m.box("head", f"orelha_{t}", (x0, 34.6, -1.2), (x1, 36.6, -.7), cut(ear, {"o": SKIN_L, "p": SKIN_D}, mirror=s < 0),
              rot=[0, -30 * s, 0], pivot=[2.7 * s, 35.6, -1])
    crown(m, 0, 37.4, -1.1, 5.5, 5.0, 2)

    wings(m, (1.4, 29.6, 2.4), 15.0, 12.0, 11.0, 6.0, lift=-.6, sweep=24, seed=2, spread=1)

    for side, s, t in (("right", 1, "r"), ("left", -1, "l")):
        sh, el = m.bones[f"{side}Arm"]["pivot"], m.bones[f"{side}Forearm"]["pivot"]
        ha = m.bones[f"{side}Forearm"]["tip"]
        a, fa = f"{side}Arm", f"{side}Forearm"
        m.seg(a, f"braco_{t}", sh, el, 1.6, 1.6, flesh(SKIN, 20 + s), .5)
        m.cbox(fa, f"cotovelo_{t}", tuple(el), (2.0, 2.0, 2.0), flesh(SKIN, 22 + s))
        m.seg(fa, f"antebraco_{t}", el, ha, 1.5, 1.5, flesh(SKIN_L, 24 + s), .4)
        hand(m, fa, t, ha, s, flesh(SKIN, 26 + s), fingers=s > 0, size=1.9)
        if s < 0:
            m.cbox(fa, f"dedos_{t}", (ha[0], ha[1], ha[2] - 1.0), (2.4, 1.6, .9), flesh(SKIN_L, 27))

    arc(m)
    legs(m, 1.6, 1.4, 2.2, 50)
    arqueiro_anims(m)
    finish(m)


def arc(m):
    """arco de sarça: eixo longo em +Y local, ventre para -Z, corda em +Z; duas meias cordas que se dobram."""
    hx, hy, hz = m.bones["leftForearm"]["tip"]
    # colunas desejadas: +Y local -> -Z do mundo (para a frente), +Z local -> +Y (corda em cima)
    M = B.mt([[1, 0, 0], [0, 0, -1], [0, 1, 0]])
    rest = B.to_euler(M)
    m.bone("bow", "leftForearm", (hx, hy, hz), rest=[round(v, 2) for v in rest], tip=(hx, hy, hz + 1))
    br, br2 = bark("1c1613", "57473a", 8), bark("2b211b", "6a5640", 9)
    m.box("bow", "arco_punho", (hx - .9, hy - 2.0, hz - 1.0), (hx + .9, hy + 2.0, hz + .8), br2)
    for k, t in ((1, "a"), (-1, "b")):
        pts = [(0, 1.6, -.2), (0, 5.0, -.4), (0, 8.2, 1.2), (0, BOW_HALF, 3.6)]
        for i in range(3):
            p0 = [hx, hy + k * pts[i][1], hz + pts[i][2]]
            p1 = [hx, hy + k * pts[i + 1][1], hz + pts[i + 1][2]]
            d = [b - a for a, b in zip(p0, p1)]
            mid = [(a + b) / 2 for a, b in zip(p0, p1)]
            w = (2.1, 1.7, 1.2)[i]
            m.cbox("bow", f"arco_{t}{i}", mid, (w, math.hypot(d[1], d[2]) + .7, w), br,
                   rot=[round(math.degrees(math.atan2(d[2], d[1])), 2), 0, 0])
        for n, (y, z, rx) in enumerate(((3.0, -1.4, 58), (6.6, .3, -48), (8.8, .6, 74), (4.8, .6, -70), (2.4, .8, -40), (7.4, 2.4, 52))):
            m.cbox("bow", f"arco_esp{n}{t}", (hx + (.35 if n % 2 else -.35), hy + k * y, hz + z), (.6, 2.8, .6), br,
                   rot=[k * rx, 0, (28 if n % 2 else -28)])
        m.cbox("bow", f"arco_voluta_{t}", (hx, hy + k * (BOW_HALF + .5), hz + 3.0), (.8, .8, 2.2), br2, rot=[k * 30, 0, 0])
        # meia corda: nasce na ponta e passa um pouco do meio (sobrepostas em repouso)
        tip = (hx, hy + k * BOW_HALF, hz + 3.6)
        length = math.hypot(BOW_HALF, BOW_DRAW)
        m.bone(f"string_{t}", "bow", tip)
        y0, y1 = sorted((tip[1], tip[1] - k * length))
        m.box(f"string_{t}", f"corda_{t}", (hx - .22, y0, tip[2] - .22), (hx + .22, y1, tip[2] + .22), mott("15110f", .5, 3))
    # flecha de espinho, guardada dentro do antebraço direito
    el, ha = m.bones["rightForearm"]["pivot"], m.bones["rightForearm"]["tip"]
    c = [(a + b) / 2 for a, b in zip(el, ha)]
    d = B.unit([b - a for a, b in zip(el, ha)])
    arest = B.to_euler(B.rot_between((0, 0, -1), d))
    m.bone("arrow", "rightForearm", c, rest=[round(v, 2) for v in arest])
    m.box("arrow", "flecha_haste", (c[0] - .22, c[1] - .22, c[2] - 3.7), (c[0] + .22, c[1] + .22, c[2] + 3.7),
          mott("2a231c", .5, 4))
    m.box("arrow", "flecha_ponta", (c[0] - .45, c[1] - .45, c[2] - 4.1), (c[0] + .45, c[1] + .45, c[2] - 3.0),
          bark(seed=3, hi="6a5c48"))
    m.box("arrow", "flecha_pena", (c[0] - .1, c[1] - .6, c[2] + 2.2), (c[0] + .1, c[1] + .6, c[2] + 3.6),
          mott(GREEN_D, seed=9))


def string(k):
    """k = 0 (solta) .. 1 (puxada até o fim)."""
    a = math.degrees(math.atan2(BOW_DRAW * k, BOW_HALF))
    return {"string_a": R(-a), "string_b": R(a)}


def arqueiro_anims(m):
    G = ("asa", "saia", "manto", "perg", "prego", "arco", "corda", "flecha", "espinho", "coroa")
    S = {s: m.bones[f"{s}Arm"]["pivot"] for s in ("right", "left")}
    L = {s: (math.dist(m.bones[f"{s}Arm"]["pivot"], m.bones[f"{s}Forearm"]["pivot"]),
             math.dist(m.bones[f"{s}Forearm"]["pivot"], m.bones[f"{s}Forearm"]["tip"])) for s in ("right", "left")}

    def arm(side, d1, d2):
        return {f"{side}Arm": A(*d1), f"{side}Forearm": A(*d2)}

    def bow(string_dir, up_dir):
        return {"bow": B.A2(string_dir, up_dir)}

    def carry(k=0, sw=0):
        """arco atravessado na horizontal ao lado do corpo, corda em cima."""
        return merge(arm("left", (-.3 - .02 * k, -.95, .04), (-.14, -.93, -.34 - .04 * k)),
                     arm("right", (.22 + .02 * k, -.97, .06), (.1, -.96, -.26 + sw)),
                     bow((.05, 1, 0), (.12, .06 + sw * .3, -1)))

    def at(spec, side, target, pole):
        """IK no mundo: põe a mão `side` em `target` com o tronco da pose."""
        pose = B.solve(m, {k: v for k, v in spec.items() if k in ("root", "body")}, None)
        sh = m.point(pose, "body", S[side])
        return arm(side, *ik(sh, target, *L[side], pole))

    def arrow(spec, nock=None):
        """sem nock: flecha escondida no antebraço. Com nock: cauda no ponto, apontando para a frente."""
        if nock is None:
            return {"arrow": RP((0, 0, 0), (0, 0, 0))}
        pose = B.solve(m, {k: v for k, v in spec.items() if k != "arrow"}, None)
        M, t = m.world(pose)["rightForearm"]
        piv = m.bones["arrow"]["pivot"]
        want = [nock[0], nock[1], nock[2] - 3.6]
        local = B.mv(B.mt(M), [a - b for a, b in zip(want, t)])
        e = B.to_euler(B.mt(M), m.bones["arrow"]["rest"])
        return {"arrow": RP(tuple(v - s for v, s in zip(e, m.bones["arrow"]["rest"])),
                            tuple(a - b for a, b in zip(local, piv)))}

    def idle(a):
        s = math.sin(a)
        sp = merge({"body": R(-2 - 1.8 * s), "head": R(3 * s, 12 * math.sin(a), 8 * math.sin(a + 1.6))},
                   carry(.5 + .5 * s, .03 * math.sin(a - .8)), flap(5 * math.sin(a), 0, 3 * math.sin(a - .5)),
                   skirt(1.5 * math.sin(a - .7), -2 * math.sin(a - .7), 1.5 + math.sin(a - 1)), string(0))
        return merge(sp, arrow(sp))
    B.clip(m, "idle", 3.2, loop(8, 3.2, idle), "loop", ground=G)
    rest = idle(0)

    def stride(a, s, c):
        sp = merge({"body": R(-7 + 1.5 * math.cos(2 * a), 5 * s, 0), "head": R(5, -4 * s, 3 * c)}, carry(.5, .1 * s),
                   flap(9 * math.cos(2 * a), 5), skirt(7 * abs(s) + 3, -10 - 5 * abs(c), 4), string(0))
        return merge(sp, arrow(sp))
    B.walk(m, 1.2, 26, stride, ground=G)

    # tiro: corpo de lado, braço esquerdo estendido, arco em pé, mão direita puxa até o rosto
    stance = {"rightLeg": R(-14, 0, 6), "rightShin": R(-10), "leftLeg": R(26, 0, -6), "leftShin": R(-24)}

    def shot(draw, pitch=0, body=(2, -38, 0), hand_l=(-1.6, 29.6, -10.5), hand_r=None, loose=False, armed=True,
             wing=(-10, 0, 6), sway=(5, -5, 4)):
        sp = merge({"body": R(*body), "head": R(-2, -body[1] * .92, 6)}, stance, flap(*wing), skirt(*sway))
        sp = merge(sp, at(sp, "left", hand_l, (-.5, -1, .2)))
        up = (0, math.cos(math.radians(pitch)), math.sin(math.radians(pitch)))
        sp = merge(sp, bow((0, -math.sin(math.radians(pitch)), math.cos(math.radians(pitch))), up), string(draw))
        # ponto de encaixe: meio da corda no mundo (antes de assentar no chão)
        pose = B.solve(m, sp, None)
        nock = m.point(pose, "bow", [p + d for p, d in zip(m.bones["bow"]["pivot"], (0, 0, 3.6 + BOW_DRAW * draw))])
        target = hand_r or [nock[0] + .5, nock[1] - .2, nock[2] + .5]
        sp = merge(sp, at(sp, "right", target, (1, .1, .6)))
        return merge(sp, arrow(sp, nock if armed else None))

    full = shot(1.0, body=(4, -40, 0), wing=(-22, 0, 14), sway=(8, -7, 6))
    nocked = shot(.12, body=(0, -30, 0), hand_l=(-2.0, 28.0, -10.0))
    B.clip(m, "windup", .9, [
        (0, rest),
        (.18, merge(shot(0, body=(-4, -14, 0), hand_l=(-4.5, 22.0, -8.0), hand_r=(4.0, 24.0, -4.0), armed=False,
                         wing=(4, 0, -2), sway=(2, -2, 2)))),
        (.34, nocked),
        (.62, shot(.8, body=(3, -38, 0), wing=(-18, 0, 10), sway=(7, -6, 5))),
        (.78, full), (.9, full)], ground=G, lag={"skirtF": .04, "skirtB": .05})
    loosed = shot(0, pitch=-20, body=(8, -36, 0), hand_l=(-1.8, 28.8, -11.0), hand_r=(4.4, 31.4, 5.0), armed=False,
                  wing=(28, 6, -6), sway=(-8, 9, 8))
    snap = shot(0, pitch=-6, body=(9, -38, 0), hand_r=(4.0, 32.0, 3.0), armed=False, wing=(16, 4, 0), sway=(0, 2, 7))
    B.clip(m, "attack", .2, [(0, full), (.05, snap), (.13, loosed), (.2, loosed)], ground=G)
    B.clip(m, "recovery", .6, [
        (0, loosed),
        (.18, shot(0, pitch=-30, body=(4, -30, 0), hand_l=(-2.6, 26.0, -10.0), hand_r=(5.5, 27.0, 3.0), armed=False,
                   wing=(-6, 0, 4), sway=(3, -3, 4))),
        (.42, merge({"body": R(-4, -10, 0), "head": R(4, 8, 4)}, carry(.6), flap(-4, 0, 2), skirt(-2, 3, 2), string(0),
                    {"arrow": RP((0, 0, 0), (0, 0, 0))})),
        (.6, rest)], ground=G, lag={"skirtF": .05, "skirtB": .06})
    flinch = merge({"body": RP((15, -10, 7), (0, 0, 1.6)), "head": R(-18, 14, 14), "rightLeg": R(10),
                    "rightShin": R(-16)},
                   arm("left", (-.7, -.7, .2), (-.5, -.3, -.8)), arm("right", (.8, -.55, .2), (.6, .4, -.7)),
                   bow((-.2, 1, .3), (.3, .3, -1)), flap(30, 8, -10), skirt(-10, 9, 7), string(0))
    B.clip(m, "hit", .3, [(0, rest), (.08, merge(flinch, arrow(flinch))), (.3, rest)], ground=G)

    kneel = {"rightLeg": R(20, 0, 7), "rightShin": R(-104), "leftLeg": R(54, 0, -7), "leftShin": R(-110)}
    down = merge({"body": RP((-74, 6, -6), (0, -2.6, -.6)), "head": R(56, 24, 14),
                  "rightLeg": R(58, 0, 12), "rightShin": R(-132), "leftLeg": R(72, 0, -12), "leftShin": R(-140)},
                 arm("right", (.8, -.5, -.3), (.35, -.05, -.93)), arm("left", (-.8, -.5, -.3), (-.45, -.05, -.89)),
                 bow((-.95, .25, -.1), (-.1, .03, -1)),
                 {"rightWing": R(0, -26, -46), "leftWing": R(0, 26, 46)}, skirt(-30, -4, 24), string(0))
    keys = [
        (0, rest),
        (.2, merge({"body": RP((18, 0, 6), (0, 0, 1.0)), "head": R(-26, 0, 10)},
                   arm("right", (.9, .1, .2), (.5, .8, -.3)), arm("left", (-.9, -.2, .1), (-.6, .3, -.6)),
                   bow((0, .6, 1), (-.4, .8, -.5)), flap(-22, 0, 22), skirt(-6, 6, 12), string(0))),
        (.6, merge({"body": R(-12, 0, -5), "head": R(-12, -10, -12)}, kneel,
                   arm("right", (.5, -.85, -.1), (.3, -.7, -.65)), arm("left", (-.6, -.8, -.1), (-.45, -.6, -.66)),
                   bow((-.4, 1, 0), (-.2, 0, -1)), flap(6, 0, -10), skirt(-10, -8, 14), string(0))),
        (.95, merge(down, {"body": RP((-80, 6, -7), (0, -2.6, -.6))}, {"rightWing": R(0, -30, -54),
                                                                        "leftWing": R(0, 30, 54)})),
        (1.2, down)]
    B.clip(m, "death", 1.2, [(t, merge(s, arrow(s))) for t, s in keys], "hold",
           ground=("asa", "saia", "manto", "perg", "prego", "arco", "corda", "flecha", "espinho"))


# ================================================================ 3. ENREDADEIRA
# raízes: (x, z) na saída da saia; (x, y, z) do meio; (x, y, z) da ponta (nós intermediários em zigue-zague)
ROOTS = (
    ((2.4, -1.4), (5.6, 7.6, -2.9), (9.9, 1.8, -3.7)),
    ((-2.4, -1.4), (-5.8, 7.2, -2.6), (-9.6, 2.4, -2.2)),
    ((0.9, -2.0), (1.8, 6.4, -3.7), (4.5, 0.7, -4.4)),
    ((-0.9, -2.0), (-2.5, 6.0, -3.3), (-3.8, 0.4, -3.1)),
    ((2.8, 0.2), (6.5, 9.2, 0.7), (9.9, 5.6, 1.1)),
    ((-2.8, 0.2), (-5.8, 6.8, 0.4), (-8.3, 0.9, 0.9)),
    ((1.6, 1.6), (3.8, 6.4, 3.3), (6.0, 0.9, 4.0)),
    ((-1.6, 1.6), (-3.4, 7.0, 3.3), (-5.8, 3.0, 4.8)),
    ((0, 0.2), (0.7, 6.2, 0.2), (-0.7, 0.4, 0.7)),
    ((0, 1.8), (-0.4, 6.6, 3.5), (2.0, 1.2, 5.3)),
)
ROOT_Y = 14.0


def enredadeira():
    m = B.Model("quebra_jura_enredadeira")
    m.bone("root", None, (0, 0, 0))
    m.bone("body", "root", (0, 17, 0))
    m.bone("head", "body", (0, 28.4, 0))
    for side, s in (("right", 1), ("left", -1)):
        sh = (3.4 * s, 27.0, .2)
        el, ha = ((6.6, 23.6, .4), (9.8, 20.4, -1.2)) if s > 0 else ((-5.6, 22.6, -.4), (-5.6, 23.6, -5.0))
        m.bone(f"{side}Arm", "body", sh, tip=el)
        m.bone(f"{side}Forearm", f"{side}Arm", el, tip=ha)
    m.bone("hairB", "body", (0, 33, 2.6))
    m.bone("skirtF", "body", (0, 19.6, -1.8))
    m.bone("skirtB", "body", (0, 19.6, 1.8))
    m.bone("skirtR", "body", (2.6, 19.6, 0))
    m.bone("skirtL", "body", (-2.6, 19.6, 0))
    m.bone("roots", "body", (0, ROOT_Y + 1, 0))

    # tronco
    m.box("body", "quadril", (-2.9, 17.6, -1.8), (2.9, 20.4, 1.8), flesh(SKIN_D, 1))
    m.box("body", "cintura", (-2.0, 19.8, -1.3), (2.0, 24.2, 1.2), flesh(SKIN, 2))
    m.box("body", "peito", (-2.8, 23.8, -1.8), (2.8, 28.0, 1.6), per(flesh(SKIN, 3), north=cloth(GREEN, 2, (0, 1, 0, 2))))
    m.box("body", "corpete", (-2.95, 23.2, -2.0), (2.95, 25.8, 1.8), cloth(GREEN, 4, (0, 2, 1, 1, 0, 3)))
    m.box("body", "gola", (-2.2, 27.0, -2.1), (2.2, 28.4, -.6), mott(GREEN_D, seed=3))
    for s, t in ((1, "r"), (-1, "l")):
        m.cbox("body", f"ombreira_{t}", (3.4 * s, 27.7, 0), (2.8, 1.8, 4.2), cloth(GREEN_L, 2 + s, (0, 1, 2)),
               rot=[0, 0, -18 * s])
        scrap(m, "body", f"ombro_{t}", (3.8 * s, 28.6, -2.6), 2.6, 3.6, 3 + s, 9 * s)
    m.box("body", "cinto", (-3.2, 18.8, -2.1), (3.2, 20.4, 2.1), mott("2e2620", seed=5))
    for i, (x, rz) in enumerate(((2.7, 12), (0, 0), (-2.7, -12))):
        scrap(m, "skirtF", f"saia{i}", (x * 1.05, 18.9, -4.2 + abs(x) * .12), 2.6, 4.2, 5 + i, rz)
    scrap(m, "skirtB", "costas", (1.6, 19.0, 3.2), 2.4, 3.2, 9, -6)
    # saia curta de folhas/trapos sobre as raízes
    m.box("skirtF", "saia_f", (-3.3, 12.8, -2.9), (3.3, 19.6, -2.1), cloth(GREEN, 1, (1, 5, 0, 7, 3, 4)),
          rot=[10, 0, 0], pivot=[0, 19.4, -2.2])
    m.box("skirtF", "saia_f2", (-2.0, 13.4, -3.3), (2.0, 19.2, -2.7), cloth(GREEN_L, 3, (2, 4, 0, 5)),
          rot=[9, 0, 0], pivot=[0, 19.2, -2.6])
    m.box("skirtB", "saia_b", (-3.3, 12.4, 2.0), (3.3, 19.8, 2.8), cloth(GREEN_D, 2, (2, 7, 0, 5, 3)),
          rot=[-11, 0, 0], pivot=[0, 19.4, 2.2])
    for s, t, bone in ((1, "r", "skirtR"), (-1, "l", "skirtL")):
        m.cbox(bone, f"saia_lado_{t}", (3.8 * s, 16.0, 0), (.9, 8.0, 4.8), cloth(GREEN, 3 + s, (1, 5, 0, 3, 6)),
               rot=[0, 0, 17 * s])
    # raízes: cepa central + dez cadeias de dois ossos
    m.box("roots", "cepa", (-2.2, 11.6, -1.5), (2.2, 18.0, 1.5), bark(ROOT, ROOT_L, 2))
    for i, (start, mid, end) in enumerate(ROOTS):
        p0 = (start[0] * .85, ROOT_Y - (i % 3) * .7, start[1])
        jit = lambda a, b, k: tuple((x + y) / 2 + d for x, y, d in zip(a, b, k))
        sg = 1 if i % 2 else -1
        a, b = f"root{i}a", f"root{i}b"
        ux, uz = B.unit([end[0], end[2] + .01])
        mid = (mid[0] - 1.5 * ux, mid[1] - .4, mid[2] - 1.5 * uz)  # joelho para dentro: ziguezague visível
        m.bone(a, "roots", p0, tip=mid)
        m.bone(b, a, mid, tip=end)
        br = bark(ROOT if i % 3 else THORN, ROOT_L, 10 + i)
        w = 1.65 if i % 3 else 1.4
        q1 = jit(p0, mid, (2.1 * sg * abs(uz) + 2.4 * ux, .2, -2.1 * sg * abs(ux) + 2.4 * uz))
        q2 = jit(mid, end, (-2.2 * sg * abs(uz), .5, 2.2 * sg * abs(ux)))
        if i < 5:  # quatro trechos, a ponta enrolada para cima
            hook = (end[0] + 1.8 * ux - .9 * sg * uz, end[1] + 1.5, end[2] + 1.8 * uz + .9 * sg * ux)
            chain_ = ((a, p0, q1, w), (a, q1, mid, w * .85), (b, mid, end, w * .65), (b, end, hook, w * .48))
        else:
            chain_ = ((a, p0, mid, w * .95), (b, mid, q2, w * .72), (b, q2, end, w * .52))
        for k, (bone, u0, u1, wk) in enumerate(chain_):
            m.seg(bone, f"raiz{i}_{k}", u0, u1, wk, wk, br, .42)

    # cabeça: rosto, cabelo escuro comprido, orelhas, coroa
    smile = pix(["hhhhh..hhhhh",
                 "hh.d....d.hh",
                 ".kkkk..kkkk.",
                 ".kEWk..kWEk.",
                 ".kEEk..kEEk.",
                 ".kkkk..kkkk.",
                 ".....dd.....",
                 ".m........m.",
                 ".mmmmmmmmmm.",
                 ".mtmtmtmtmm.",
                 "..mtmtmtmm.."], dict(EYES, h="181512"), flesh(SKIN_L, 6), glow="EW")
    hair = folds("24201c", 9, 1.3)
    hair_t = ragged(folds("2c2721", 5, 1.3), (3, 0, 6, 1, 4, 2))
    m.box("head", "rosto", (-3.0, 29.2, -3.0), (3.0, 34.8, 1.6), per(flesh(SKIN, 7), north=smile, up=hair))
    m.box("head", "pescoco", (-1.0, 27.6, -.9), (1.0, 29.6, .9), flesh(SKIN_D, 9))
    m.box("head", "cabelo_topo", (-3.3, 34.4, -3.3), (3.3, 35.6, 2.6), hair)
    m.box("head", "cabelo_nuca", (-3.2, 28.6, 1.4), (3.2, 35.0, 2.9), hair)
    for s, t in ((1, "r"), (-1, "l")):
        x0, x1 = sorted((2.9 * s, 3.8 * s))
        m.box("head", f"cabelo_lado_{t}", (x0, 27.0, -.9), (x1, 35.0, 1.8), hair_t)
        x0, x1 = sorted((3.15 * s, 3.95 * s))
        m.box("head", f"mecha_{t}", (x0, 24.4, -3.3), (x1, 34.6, -2.55), hair_t)
        ear = ["o....", "ooo..", ".oppo", "..ooo"]
        x0, x1 = sorted((3.4 * s, 5.4 * s))
        m.box("head", f"orelha_{t}", (x0, 31.4, -1.4), (x1, 33.4, -.9), cut(ear, {"o": SKIN_L, "p": SKIN_D}, mirror=s < 0),
              rot=[0, -26 * s, 0], pivot=[3.4 * s, 32.4, -1.2])
    m.box("hairB", "cabelo_longo", (-3.2, 22.6, 2.3), (3.2, 34.4, 3.4), ragged(folds("26221d", 1, 1.4), (2, 7, 0, 4, 9, 1, 5)),
          rot=[-4, 0, 0], pivot=[0, 33, 2.6])
    crown(m, 0, 34.9, -.4, 6.4, 5.8, 3)

    wings(m, (1.2, 24.0, 2.2), 7.4, 6.6, 6.4, 4.0, lift=0, sweep=22, seed=3, spread=-16)

    # braços: o direito aberto com garra; o esquerdo segura a flor
    for side, s, t in (("right", 1, "r"), ("left", -1, "l")):
        sh, el = m.bones[f"{side}Arm"]["pivot"], m.bones[f"{side}Forearm"]["pivot"]
        ha = m.bones[f"{side}Forearm"]["tip"]
        a, fa = f"{side}Arm", f"{side}Forearm"
        m.seg(a, f"braco_{t}", sh, el, 1.6, 1.6, flesh(SKIN, 20 + s), .5)
        m.cbox(fa, f"cotovelo_{t}", tuple(el), (1.9, 1.9, 1.9), flesh(SKIN, 22 + s))
        m.seg(fa, f"antebraco_{t}", el, ha, 1.5, 1.5, flesh(SKIN_L, 24 + s), .4)
        if s > 0:
            hand(m, fa, t, ha, s, flesh(SKIN, 26 + s), size=1.8)
        else:
            m.cbox(fa, f"mao_{t}", tuple(ha), (2.2, 2.2, 2.0), flesh(SKIN, 25))
            for n, dy in enumerate((-.7, .05, .8)):
                m.cbox(fa, f"dedo{n}_{t}", (ha[0], ha[1] + dy, ha[2] - 1.15), (2.5, .55, .6), flesh(SKIN_L, 40 + n))

    # flor podre + faíscas verdes
    fx, fy, fz = m.bones["leftForearm"]["tip"]
    m.bone("flower", "leftForearm", (fx, fy, fz))
    stem = bark("26301b", "55663a", 12)
    petal = mott("62405c", 1.3, 13)
    m.box("flower", "flor_talo", (fx - .35, fy - 4.6, fz - .35), (fx + .35, fy + 3.4, fz + .35), stem)
    m.cbox("flower", "flor_folha_a", (fx - 1.1, fy - 2.4, fz), (2.0, .5, 1.1), stem, rot=[0, 0, 32])
    m.cbox("flower", "flor_folha_b", (fx + .9, fy + 1.7, fz), (1.6, .5, 1.0), stem, rot=[0, 0, -34])
    m.box("flower", "flor_miolo", (fx - 1.3, fy + 3.0, fz - 1.3), (fx + 1.3, fy + 5.6, fz + 1.3), mott("3f2a3c", 1.2, 14))
    for i, (dx, dy, dz, rx, rz) in enumerate(((1.45, 4.1, 0, 0, -22), (-1.45, 4.0, 0, 0, 24), (0, 4.0, -1.45, -24, 0),
                                              (0, 4.1, 1.45, 22, 0), (.2, 5.9, -.1, 8, -10))):
        size = (1.0, 2.9, 2.4) if dx and abs(dx) > 1 else (2.4, 2.9, 1.0) if dz and abs(dz) > 1 else (2.2, 1.0, 2.2)
        m.cbox("flower", f"flor_petala{i}", (fx + dx, fy + dy, fz + dz), size, petal, rot=[rx, 0, rz])
    m.cbox("flower", "flor_brasa", (fx, fy + 5.0, fz - 1.4), (.9, .9, .5), glow("7ef06a"))
    m.bone("sparks", "flower", (fx, fy + 4.6, fz))
    for i, (dx, dy, dz, sz) in enumerate(((-3.0, 1.6, -.4, .8), (-1.8, 4.0, .6, .6), (2.4, 2.8, -1.0, .7),
                                          (-3.6, -1.6, .8, .5), (1.0, 5.2, .2, .5), (-2.6, -3.8, -.6, .6),
                                          (3.0, -.6, 1.0, .5))):
        m.cbox("sparks", f"faisca{i}", (fx + dx, fy + 4.6 + dy, fz + dz), (sz, sz, sz), glow())
    enredadeira_anims(m)
    finish(m)


def enredadeira_anims(m):
    n = len(ROOTS)

    def arms(ru, rf, lu, lf):
        return {"rightArm": A(*ru), "rightForearm": A(*rf), "leftArm": A(*lu), "leftForearm": A(*lf)}

    def flower(up=(0, 1, 0)):
        return {"flower": A(*up)}
    m.bones["flower"]["tip"] = [p + d for p, d in zip(m.bones["flower"]["pivot"], (0, 1, 0))]

    def roots(fn):
        """fn(i, x, z) -> ((rx, ry, rz) do 1º osso, do 2º)."""
        out = {}
        for i, (start, mid, end) in enumerate(ROOTS):
            ux, uz = B.unit([end[0], end[2] + .01])
            a, b = fn(i, ux, uz)
            out[f"root{i}a"], out[f"root{i}b"] = R(*a), R(*b)
        return out

    def spread(ux, uz, k):
        """k > 0 abre a raiz para fora (graus)."""
        return (-uz * k, 0, ux * k)

    def add(u, v):
        return tuple(a + b for a, b in zip(u, v))

    def writhe(a, amp, out=0.0, back=0.0):
        def fn(i, ux, uz):
            f = a + i * 2.17
            r0 = add(spread(ux, uz, out + amp * math.sin(f)), (-back, 6 * math.sin(f + 1), amp * .6 * math.cos(f)))
            r1 = add(spread(ux, uz, amp * 1.5 * math.sin(f - 1.3)), (-back * .7, 0, amp * math.cos(f - 1.3)))
            return r0, r1
        return roots(fn)

    hold = arms((.55, -.82, .08), (.52, -.7, -.34), (-.45, -.9, -.06), (.0, .22, -1))

    def sparks(a, lift=0, k=1.0):
        return {"sparks": RP((0, math.degrees(a) * k, 0), (0, lift + .5 * math.sin(2 * a), 0))}

    def flow(f=0, b=0, s=0, hair=0):
        return {"skirtF": R(f), "skirtB": R(b), "skirtR": R(0, 0, s), "skirtL": R(0, 0, -s), "hairB": R(hair)}

    def idle(a):
        s = math.sin(a)
        return merge({"root": P(0, 1.1 + .8 * s, 0), "body": R(-1 - 2 * math.sin(a - .5)),
                      "head": R(3 * math.sin(a - 1), 7 * s, 6 + 5 * math.sin(a + 1))},
                     arms((.55 + .05 * s, -.82, .08), (.52, -.7 + .08 * math.sin(a - 1), -.34), (-.45, -.9, -.06),
                          (.0, .22 + .06 * s, -1)),
                     flower((.04 * s, 1, -.05)), sparks(a), writhe(a, 9), flap(7 * math.sin(2 * a), 0, 3 * s),
                     flow(2 * math.sin(a - 1), -2 * math.sin(a - 1), 2 + 2 * math.sin(a - 1.5), -3 * math.sin(a - 1.2)))
    B.clip(m, "idle", 3.2, loop(8, 3.2, idle), "loop")
    rest = idle(0)

    def move(a):
        s = math.sin(a)
        return merge({"root": P(0, 1.1 + .6 * math.sin(2 * a), 0), "body": R(-13 + 2 * math.cos(a)), "head": R(10, -3 * s, 6)},
                     arms((.7, -.62, .34), (.62, -.6, .2 - .2 * s), (-.45, -.9, -.06), (.0, .22, -1)),
                     flower((0, 1, -.15)), sparks(a, .2, 2), writhe(2 * a, 13, 0, 24), flap(14 * math.sin(2 * a), 8),
                     flow(-4 + 4 * math.sin(a), -18 - 5 * math.sin(a - .6), 7 + 3 * s, -14 - 4 * math.sin(a - 1)))
    B.clip(m, "move", 1.6, loop(8, 1.6, move), "loop")

    def curl(k, k2, twist=0):
        return roots(lambda i, ux, uz: (add(spread(ux, uz, k + 5 * math.sin(i * 2.2)), (0, twist * (-1) ** i, 0)),
                                         spread(ux, uz, k2)))

    # windup: ergue a flor bem alto, raízes recolhem e se enroscam, sobe
    high = merge({"root": P(0, 3.4, 0), "body": RP((12, 0, 0), (0, 0, 1.0)), "head": R(14, 0, -10)},
                 arms((.85, .1, .35), (.55, .8, -.2), (-.42, .85, -.1), (.22, .97, -.12)), flower((.08, 1, .05)))
    start = merge(high, sparks(0, 1.8), curl(34, 52, 18), flap(-20, 0, 16), flow(8, -5, 14, 10),
                  {"sparks": RP((0, 540, 0), (0, 1.8, 0))})
    dip = merge({"root": P(0, .6, 0), "body": R(-10), "head": R(-6, 0, 10)},
                arms((.6, -.75, -.2), (.35, -.7, -.6), (-.4, -.9, -.2), (.1, -.25, -.95)), flower((0, 1, -.2)),
                sparks(1.0), curl(-6, -12), flap(8), flow(-3, 3, 0, -3))
    B.clip(m, "windup", 1.0, [
        (0, rest),
        (.2, dip),
        (.55, merge({"root": P(0, 2.4, 0), "body": R(7), "head": R(10, 0, -6)},
                    arms((.9, -.3, .2), (.7, .5, -.5), (-.5, .35, -.75), (.1, .8, -.6)), flower((0, 1, 0)),
                    {"sparks": RP((0, 300, 0), (0, 1.0, 0))}, curl(24, 30, 10), flap(-12, 0, 10), flow(5, -3, 9, 6))),
        (.85, merge(start, {"root": P(0, 3.2, 0)})), (1.0, start)], lag={"hairB": .06, "skirtF": .04, "skirtB": .05})

    # ataque: desce a flor à frente e as raízes chicoteiam no chão
    def slam_roots(i, ux, uz):
        front = -uz  # 1 = raiz da frente
        a = add(spread(ux, uz, 40), (48 + 30 * front, 0, 0))
        b = add(spread(ux, uz, 30), (26 + 20 * front, 0, 0))
        return a, b
    slam = merge({"root": P(0, -.4, -.5), "body": RP((-22, 0, 0), (0, 0, -2.2)), "head": R(18, 0, 4)},
                 arms((.9, -.2, .4), (.8, -.1, .5), (-.3, -.35, -.9), (.05, -.45, -.9)), flower((0, .15, -1)),
                 {"sparks": RP((0, 760, 0), (0, -1.0, -2.0))}, roots(slam_roots), flap(28, 12, -6),
                 flow(-14, -30, 16, -24))
    mid = merge({"root": P(0, 1.4, 0), "body": R(-8), "head": R(10, 0, -2)},
                arms((.95, -.1, .25), (.8, .2, -.2), (-.4, .2, -.9), (.05, .25, -.97)), flower((0, .9, -.45)),
                {"sparks": RP((0, 650, 0), (0, 0, -1))}, curl(36, 10), flap(6), flow(0, -14, 14, -6))
    B.clip(m, "attack", .4, [(0, start), (.12, mid), (.24, slam), (.3, merge(slam, {"root": P(0, -.9, -.6)})),
                             (.4, slam)], lag={"skirtB": .03, "hairB": .04})
    back = merge({"root": P(0, 1.4, 0), "body": R(-6), "head": R(5, 0, 6)}, hold, flower((0, 1, -.2)))
    B.clip(m, "recovery", .7, [
        (0, slam),
        (.2, merge(slam, {"body": RP((-19, 0, 0), (0, 0, -1.8)), "head": R(20, 0, -8)}, flap(6, 4, 0), flow(-6, -12, 8, -6),
                   {"sparks": RP((0, 840, 0), (0, -.6, -1.4))})),
        (.48, merge(back, {"sparks": RP((0, 990, 0), (0, 0, 0))}, writhe(-.9, 12), flap(-8, 0, 4), flow(4, 4, 0, 5))),
        (.7, merge(rest, {"sparks": RP((0, 1080, 0), (0, 0, 0))}))], lag={"skirtF": .05, "skirtB": .06, "hairB": .08})
    B.clip(m, "hit", .3, [
        (0, rest),
        (.08, merge({"root": P(0, .8, 1.2), "body": RP((18, -10, 6), (0, 0, 1.0)), "head": R(-20, 14, 16)},
                    arms((.95, -.1, .2), (.7, .5, -.4), (-.85, -.4, .2), (-.3, .35, -.9)), flower((-.35, 1, .2)),
                    sparks(.7, 1.2), curl(22, -26), flap(30, 8, -10), flow(-12, 10, 9, 12))),
        (.3, rest)])
    # morte: convulsiona, as raízes se abrem no chão, o tronco desaba sobre elas
    jolt = merge({"root": P(0, 3.0, 0), "body": R(18), "head": R(-26, 0, 14)},
                 arms((.9, .3, .1), (.5, .85, -.2), (-.9, .3, .1), (-.4, .85, -.3)), flower((-.5, .8, 0)),
                 sparks(2.0, 2.0), curl(44, -30, 24), flap(-22, 0, 22), flow(-8, 8, 16, 14))

    def flat(i, ux, uz):
        a = spread(ux, uz, 66 + 6 * math.sin(i * 1.7))
        return a, spread(ux, uz, 30)
    sink = merge({"root": P(0, -5.0, 0), "body": R(-14, 0, -6), "head": R(-22, 0, 12)},
                 arms((.6, -.8, -.1), (.4, -.75, -.5), (-.6, -.8, -.1), (-.3, -.75, -.6)), flower((-.8, .5, -.3)),
                 {"sparks": RP((0, 200, 0), (0, -3.0, 0))}, curl(40, 20), flap(6, 0, -10), flow(-14, -12, 24, -8))
    down = merge({"root": P(0, -9.5, 0), "body": RP((-62, 8, -10), (0, 0, 0)), "head": R(30, 20, 18)},
                 arms((.9, -.2, -.4), (.5, -.15, -.85), (-.85, -.25, -.45), (-.45, -.15, -.88)), flower((-.95, .05, -.3)),
                 {"sparks": RP((0, 240, 0), (0, -5.0, 0))}, roots(flat), {"rightWing": R(0, -30, -44),
                                                                            "leftWing": R(0, 30, 44)},
                 flow(-40, -8, 34, 14))
    B.clip(m, "death", 1.2, [(0, rest), (.2, jolt), (.6, sink), (.95, merge(down, {"body": R(-68, 8, -11)})),
                             (1.2, down)], "hold")
    ground_death(m)


def ground_death(m):
    """assenta corpo e raízes no chão: nas duas últimas chaves cada raiz sobe o que estiver abaixo de 0."""
    length, loop_, tracks = m.clips["death"]
    rootp = tracks["root"]["p"]
    for k in (-2, -1):
        pose = {b: {c: list(v[k][1]) for c, v in ch.items()} for b, ch in tracks.items()}
        low = m.min_y(pose, ("raiz", "asa", "saia", "perg", "prego", "flor", "faisca", "cepa", "cabelo", "mecha",
                             "espinho", "coroa"))
        t, v = rootp[k]
        rootp[k] = (t, [v[0], round(v[1] - low, 2), v[2]])
    # raízes: afasta do chão girando o 1º osso para cima até a ponta não atravessar
    for k in (-2, -1):
        for i, (start, mid, end) in enumerate(ROOTS):
            pose = {b: {c: list(v[k][1]) for c, v in ch.items()} for b, ch in tracks.items()}
            flatten_root(m, pose, i)
            for bone in (f"root{i}a", f"root{i}b"):
                t, _ = tracks[bone]["r"][k]
                tracks[bone]["r"][k] = (t, [round(v, 2) for v in pose[bone]["r"]])


def flatten_root(m, pose, i):
    """raiz deitada no chão: cada osso aponta para fora, descendo só o que houver de altura."""
    start, mid, end = ROOTS[i]
    for bone, a_, b_ in ((f"root{i}a", start, mid), (f"root{i}b", mid, end)):
        piv = m.point(pose, m.bones[bone]["parent"], m.bones[bone]["pivot"])
        ln = math.dist(m.bones[bone]["pivot"], m.bones[bone]["tip"])
        out = B.unit([end[0], end[2] - .5])
        dy = max(-1.0, min(.25, (.8 - piv[1]) / ln))
        h = math.sqrt(max(0, 1 - dy * dy))
        wig = .35 * math.sin(i * 2.3 + (bone[-1] == "b") * 2)
        d = [out[0] * h - out[1] * h * wig, dy, out[1] * h + out[0] * h * wig]
        pose.pop(bone, None)
        m.aim(pose, bone, d)


BUILDERS = {"quebra_jura_trapaceiro": trapaceiro, "quebra_jura_arqueiro": arqueiro,
            "quebra_jura_enredadeira": enredadeira}

if __name__ == "__main__":
    for name in (sys.argv[1:] or BUILDERS):
        BUILDERS[name]()
