#!/usr/bin/env python3
"""Carcereiros (carcereiros Ventano): 3 inimigos hostis com textura e clipes de combate.

Alvo: docs/concept/ref_raw/hostil_carcereiros_1.webp e docs/concept/turnaround/hostil_carcereiros_{0,1,2}.webp.
Frente = -Z, direita do personagem = +X, 2 px por unidade, atlas 256. Determinístico.
Empacotador, pintor, cinemática e gravação vêm de build_dis_desbotados.py.
Rodar: /usr/bin/python3 art/blockbench/build_dis_carcereiros.py [id ...]
Folhas de revisão: build_dis_carcereiros_sheets.py
"""
import math
import sys

sys.dont_write_bytecode = True
from build_dis_desbotados import (A, A2, Model, P, R, RP, clip, cut, folds, hexc, merge, mmul, mott, mt, mv, per, pix,
                                  ragged, rnd, rot_between, shade, sobre_parado, solve, tone, to_euler, write, FACES)

METALS = ("cu_", "ch_", "st_")


# ================================================================ materiais
def copper(h="a8653c", seed=0, green=.17, rivet=False):
    """cobre batido com manchas de azinhavre."""
    c = tone(hexc(h), -.13)
    green = min(.6, green * 1.05)

    def p(f, u, v, W, H):
        k = FACES.index(f)
        r = rnd(u // 2, v // 2, seed, k)
        col = tone(c, -.14 if r < .2 else -.06 if r < .4 else .1 if r > .85 else 0)
        g = rnd(u // 3, v // 3, seed + 31, k)
        low = v / max(1, H - 1)
        if g < green * (.4 + 1.2 * low) and f != "up":
            col = tone(hexc("4a806c"), -.12 if r < .4 else .06 if r > .8 else 0)
        if rivet and W >= 6 and H >= 6 and u in (1, W - 2) and v in (1, H - 2):
            return hexc("e3a86e")
        if f != "down" and v == 0 and H > 3:
            return tone(col, .2)
        return shade(col, f, u, v, W, H, True)
    return p


def links(seed=0, horiz=False, holes=True):
    """corrente enferrujada: elos claros/escuros com furos."""
    lit, mid, dk = hexc("a87052"), hexc("70402f"), hexc("2c1a16")

    def p(f, u, v, W, H):
        if f in ("up", "down"):
            return mid
        along, across, n = (u, v, H) if horiz else (v, u, W)
        k = (along + seed) % 4
        if k == 3:
            return dk
        if holes and k == 1 and n >= 3 and 0 < across < n - 1:
            return None
        if k == 0:
            return lit
        return lit if across == 0 else mid
    return p


def iron(seed=0):
    return mott("6f6a70", .9, seed)


def tattoo(base, seed=0):
    """traços angulares acesos (raios e divisas), nunca letras."""
    maps = (
        (".......", "....GG.", "...GG..", "..GGGGG", "...GG..", "..GG...", ".GG....", ".......",
         "...G...", "..GGG..", ".GG.GG.", "GG...GG", ".......", "......."),
        (".......", ".GG....", "..GG...", "...GG..", "GGGGG..", "...GG..", "....GG.", ".......",
         "G.....G", "GG...GG", ".GG.GG.", "..GGG..", "...G...", "......."),
    )

    def p(f, u, v, W, H):
        col = base(f, u, v, W, H)
        if f in ("up", "down"):
            return col
        rows = maps[(seed + (f in ("east", "west"))) % 2]
        ch = rows[min(len(rows) - 1, v * len(rows) // H)][min(6, u * 7 // W)]
        if ch == "G":
            return (hexc("9ce8ff" if v % 4 else "5cc4ff"), True)
        return col
    return p


def bands(base, h="3f251e", step=3):
    """tiras/placas horizontais."""
    d = hexc(h)

    def p(f, u, v, W, H):
        if f not in ("up", "down") and v % step == step - 1:
            return d
        return base(f, u, v, W, H)
    return p


def edged(base, h, n=1, sides=False):
    """friso na barra de baixo (e nas laterais)."""
    c = hexc(h)

    def p(f, u, v, W, H):
        if f not in ("up", "down") and (v >= H - n or (sides and u in (0, W - 1))):
            return tone(c, -.12 if (u // 2 + v) % 3 == 0 else 0)
        return base(f, u, v, W, H)
    return p


def cloth_(h, seed=0, depth=(2, 5, 1, 7, 0, 4, 3, 6, 1, 5), hi=None):
    """pano do manto: dobras e barra rasgada, com poeira de ferrugem na ponta."""
    base = ragged(folds(h, seed, 1.25), depth, seed)

    def p(f, u, v, W, H):
        col = base(f, u, v, W, H)
        if col is None or f == "up":
            return col
        if H > 14 and v > H * .72 and rnd(u // 2, v // 2, seed, 91) < .3:
            return tone(hexc("5a3f3a"), -.1)
        return col
    return p


LINK_S, LINK_M = 2.1, 1.7


def chain_run(m, bone, name, p0, p1, w=1.6, d=.8, seed=0):
    """corrente esticada entre dois pontos quaisquer."""
    m.seg(bone, f"ch_{name}", p0, p1, w, d, links(seed), .35)


# ================================================================ esqueleto e cinemática
def skeleton(m, hip, knee, foot, waist, neck, shoulder, elbow, hand):
    m.bone("root", None, (0, 0, 0))
    m.bone("body", "root", (0, waist, 0))
    m.bone("head", "body", neck)
    for side, s in (("right", 1), ("left", -1)):
        sh, el, ha = ((p[0] * s, p[1], p[2]) for p in (shoulder, elbow, hand))
        m.bone(f"{side}Arm", "body", sh, tip=el)
        m.bone(f"{side}Forearm", f"{side}Arm", el, tip=ha)
        hp, kn, ft = ((p[0] * s, p[1], p[2]) for p in (hip, knee, foot))
        m.bone(f"{side}Leg", "root", hp, tip=kn)
        m.bone(f"{side}Shin", f"{side}Leg", kn, tip=ft)


def vadd(a, b, k=1):
    return [x + k * y for x, y in zip(a, b)]


def norm(v):
    n = math.sqrt(sum(x * x for x in v)) or 1
    return [x / n for x in v]


def ik(m, spec, side, target, pole):
    """ombro->cotovelo->mão até `target` (mundo); `pole` indica para onde o cotovelo aponta."""
    pose = solve(m, {k: v for k, v in spec.items() if k in ("root", "body")}, None)
    arm, fore = m.bones[f"{side}Arm"], m.bones[f"{side}Forearm"]
    S = m.point(pose, "body", arm["pivot"])
    l1, l2 = math.dist(arm["pivot"], arm["tip"]), math.dist(fore["pivot"], fore["tip"])
    d = math.dist(S, target)
    d = max(abs(l1 - l2) + .05, min(l1 + l2 - .02, d))
    u = norm(vadd(target, S, -1))
    a = (l1 * l1 - l2 * l2 + d * d) / (2 * d)
    h = math.sqrt(max(0, l1 * l1 - a * a))
    dot = sum(x * y for x, y in zip(pole, u))
    perp = norm(vadd(pole, u, -dot))
    E = [S[i] + u[i] * a + perp[i] * h for i in range(3)]
    T = vadd(S, u, d)
    return {f"{side}Arm": A(*vadd(E, S, -1)), f"{side}Forearm": A(*vadd(T, E, -1))}


def hand_of(m, spec, side):
    pose = solve(m, spec, None)
    return m.point(pose, f"{side}Forearm", m.bones[f"{side}Forearm"]["tip"])


def leg_boxes(m, thigh, shin, knee_mat, boot, cap, w=3.6, bw=4.8):
    for side, s, t in (("right", 1, "r"), ("left", -1, "l")):
        hip, kn = m.bones[f"{side}Leg"]["pivot"], m.bones[f"{side}Shin"]["pivot"]
        ft = m.bones[f"{side}Shin"]["tip"]
        m.seg(f"{side}Leg", f"coxa_{t}", hip, kn, w, w + .2, thigh, .6)
        m.seg(f"{side}Shin", f"canela_{t}", kn, ft, w - .3, w - .2, shin, .5)
        m.cbox(f"{side}Shin", f"joelho_{t}", (kn[0], kn[1], kn[2] - .7), (w + .4, 2.6, w - .4), knee_mat)
        x, z = ft[0], ft[2]
        m.box(f"{side}Shin", f"bota_{t}", (x - bw / 2, 0, z - 2.4), (x + bw / 2, 3.2, z + 2.2), boot)
        m.box(f"{side}Shin", f"bota_bico_{t}", (x - bw / 2 + .3, 0, z - 4.0), (x + bw / 2 - .3, 2.0, z - 2.0), boot)
        m.box(f"{side}Shin", f"cu_bota_aro_{t}", (x - bw / 2 - .2, 3.0, z - 2.3), (x + bw / 2 + .2, 4.4, z + 2.4), cap)


def stance(rl=0, rs=0, ll=0, ls=0, spread=0):
    return {"rightLeg": R(rl, 0, spread), "rightShin": R(rs), "leftLeg": R(ll, 0, -spread), "leftShin": R(ls)}


def gait(a, swing):
    s, c = math.sin(a), math.cos(a)
    return stance(swing * s, -swing * 1.15 * max(0, c), -swing * s, -swing * 1.15 * max(0, -c))


# ================================================================ cozimento (20 quadros/s)
FPS = 20


def sample(keys, t):
    """catmull-rom sobre [(t, [x,y,z])]."""
    if t <= keys[0][0]:
        return list(keys[0][1])
    if t >= keys[-1][0]:
        return list(keys[-1][1])
    i = max(k for k in range(len(keys)) if keys[k][0] <= t)
    (t1, p1), (t2, p2) = keys[i], keys[i + 1]
    p0, p3 = keys[max(0, i - 1)][1], keys[min(len(keys) - 1, i + 2)][1]
    u = (t - t1) / (t2 - t1)
    return [.5 * (2 * b + (c - a) * u + (2 * a - 5 * b + 4 * c - d) * u * u + (3 * b - a - 3 * c + d) * u ** 3)
            for a, b, c, d in zip(p0, p1, p2, p3)]


def pose_at(tracks, t):
    return {b: {c: sample(v, t) for c, v in ch.items()} for b, ch in tracks.items()}


def subtree(m, bone):
    out = {bone}
    for n, b in m.bones.items():
        if b["parent"] in out:
            out.add(n)
    return out


def low_of(m, pose, bones):
    w = m.world(pose)
    low = 1e9
    for c in m.cubes:
        if c["bone"] in bones:
            M, t = w[c["bone"]]
            low = min(low, min(sum(M[1][k] * p[k] for k in range(3)) for p in m.corners(c)) + t[1])
    return low


def lift_weapon(m, pose, bone, prev):
    """arma abaixo do chão: deita o eixo dela (girando na mão) até apoiar."""
    if low_of(m, pose, {bone}) >= -.3:
        return
    w = m.world(pose)
    M, P_ = w[bone][0], w[m.bones[bone]["parent"]][0]
    axis = mv(M, (0, 1, 0))
    flat = norm((axis[0], 0, axis[2] if abs(axis[2]) > .2 else -1))
    rest = m.bones[bone]["rest"]
    for k in range(1, 21):
        new = norm([a + (f - a) * k / 20 for a, f in zip(axis, flat)])
        R_ = mmul(mt(P_), mmul(rot_between(axis, new), M))
        e = to_euler(R_, [a + b for a, b in zip(prev, rest)])
        pose.setdefault(bone, {})["r"] = [a - b for a, b in zip(e, rest)]
        if low_of(m, pose, {bone}) >= -.3:
            return


def drape(m, pose, bone):
    """pano/ferragem abaixo do chão: o menor giro que o faz assentar."""
    group = subtree(m, bone)
    if low_of(m, pose, group) >= -.35:
        return
    base = list(pose.get(bone, {}).get("r", (0, 0, 0)))
    best = (-1e9, base)
    for step in range(1, 26):
        for axis, sign in ((0, -1), (0, 1), (2, 1), (2, -1)):
            r = list(base)
            r[axis] += sign * 5 * step
            pose.setdefault(bone, {})["r"] = r
            low = low_of(m, pose, group)
            if low >= -.35:
                return
            if low > best[0]:
                best = (low, r)
    pose[bone]["r"] = best[1]


def bake(m, cloth_bones, ground, weapon=None, chain_fn=None, chain_bones=()):
    for name, (length, loop, tracks) in list(m.clips.items()):
        n = max(2, round(length * FPS))
        times = [round(length * i / n, 3) for i in range(n + 1)]
        dirs = []
        if chain_fn:
            kt = sorted({t for ch in tracks.values() for v in ch.values() for t, _ in v} | {0, length})
            for bone in chain_bones:
                keys = []
                for t in kt:
                    M = m.world(pose_at(tracks, t))[bone][0]
                    b = m.bones[bone]
                    keys.append((t, norm(mv(M, [a - c for a, c in zip(b["tip"], b["pivot"])]))))
                dirs.append(keys)
        frames, prev = [], {}
        for t in times:
            pose = pose_at(tracks, t)
            if chain_fn:
                body = {k: v for k, v in pose.items() if not k.startswith(("whip", "drape"))}
                # cada elo lê a forma um pouco mais tarde que o anterior (atraso em cadeia)
                k = math.sin(math.pi * t / length) if loop != "loop" else 0
                d = [norm(sample(v, max(0, t - .006 * i * k))) for i, v in enumerate(dirs)]
                pose = solve(m, chain_fn(m, body, d), prev)
            if name == "death":  # botas e mãos não entram no chão entre as chaves
                low = m.min_y(pose, ground)
                if low < -.1:
                    p = pose.setdefault("root", {}).get("p", [0, 0, 0])
                    pose["root"]["p"] = [p[0], p[1] - low, p[2]]
            if weapon:
                lift_weapon(m, pose, weapon, prev.get(weapon, {}).get("r", (0, 0, 0)))
            for bone in cloth_bones:
                drape(m, pose, bone)
            for bone, ch in pose.items():
                if "r" in ch:
                    before = prev.get(bone, {}).get("r")
                    if before:
                        ch["r"] = [v + 360 * round((b - v) / 360) for v, b in zip(ch["r"], before)]
            frames.append((t, pose))
            prev = pose
        out = {}
        for bone in m.bones:
            for c in ("r", "p"):
                vals = [(t, [round(v, 2) for v in ps.get(bone, {}).get(c, (0, 0, 0))]) for t, ps in frames]
                if any(v != [0, 0, 0] for _, v in vals):
                    out.setdefault(bone, {})[c] = vals
        m.clips[name] = (length, loop, out)


# ================================================================ 1. CORRENTE
SEG, NSEG = 4.6, 7
DRAPE = 9.0  # três trechos da corrente entre as mãos


def corrente():
    m = Model("carcereiro_corrente")
    skeleton(m, (3.0, 12.6, .2), (4.2, 7.4, -.6), (5.0, 2.6, .2), 16, (0, 26.6, -.6),
             (6.0, 25.0, 0), (8.0, 20.2, .6), (8.8, 15.6, -2.0))
    m.bone("skirtF", "body", (0, 16.6, -2.4))
    m.bone("skirtB", "body", (0, 16.6, 2.4))
    m.bone("skirtR", "body", (4.0, 16.6, 0))
    m.bone("skirtL", "body", (-4.0, 16.6, 0))
    m.bone("cape", "body", (0, 27, 2.6))
    m.bone("tabard", "body", (0, 26, -3.4))

    skin = mott("8a5138", .9, 5)
    blue, blue_d, blue_l = "283f68", "192441", "36537e"

    # tronco e cintura
    m.box("body", "tronco", (-4.6, 16.8, -2.6), (4.6, 27.0, 2.6), folds(blue_d, 2))
    m.box("body", "quadril", (-4.2, 11.6, -2.2), (4.2, 17.0, 2.2), mott("171a26", seed=3))
    m.box("body", "cinto", (-4.9, 16.2, -3.0), (4.9, 18.4, 3.0), bands(mott("7a4a30", seed=4)))
    m.box("body", "cu_fivela", (-1.4, 15.8, -3.5), (1.4, 18.6, -2.9), copper("b06c40", 7))
    # manto: peito e costas em tiras rasgadas, ombreiras de pano
    for s, t in ((1, "r"), (-1, "l")):
        x0, x1 = sorted((1.2 * s, 5.8 * s))
        m.box("tabard", f"manto_peito_{t}", (x0, 17.4, -3.8), (x1, 27.2, -2.6), cloth_(blue, 3 + s, (1, 4, 0, 6, 2, 3)))
        m.cbox("body", f"manto_ombro_{t}", (5.9 * s, 26.0, .1), (4.0, 2.4, 6.6), cloth_(blue_l, 5 + s, (0, 2, 1, 1)),
               rot=[0, 0, -20 * s])
        m.cbox("body", f"manto_aba_{t}", (7.0 * s, 23.8, .8), (1.0, 5.0, 5.2), cloth_(blue, 7 + s, (0, 3, 1, 2)),
               rot=[0, 0, 12 * s])
    m.box("tabard", "manto_peito_c", (-1.3, 19.0, -3.55), (1.3, 27.0, -2.7), cloth_(blue_d, 9, (0, 2, 4)))
    m.box("cape", "capa_alta", (-5.8, 19.6, 2.4), (5.8, 27.6, 3.6), cloth_(blue_l, 1, (0, 2, 1, 3, 0, 1)))
    m.box("cape", "capa_baixa", (-5.0, 14.4, 2.9), (5.0, 22.0, 3.9), cloth_(blue, 4, (1, 5, 0, 7, 2, 4)),
          rot=[-5, 0, 0], pivot=[0, 22, 3.4])
    # saia longa em camadas
    for s, t in ((1, "r"), (-1, "l")):
        m.box("skirtF", f"saia_f_{t}", (min(1.1 * s, 5.0 * s), 4.6, -3.2), (max(1.1 * s, 5.0 * s), 16.6, -2.0),
              edged_rag(blue_d, 3 + s), rot=[7, 0, 5 * s], pivot=[2.5 * s, 16.6, -2.6])
        m.box("skirtF", f"saia_f_cima_{t}", (min(.9 * s, 5.2 * s), 10.0, -3.9), (max(.9 * s, 5.2 * s), 16.4, -3.0),
              cloth_(blue, 6 + s, (1, 3, 0, 4)), rot=[9, 0, 6 * s], pivot=[2.5 * s, 16.4, -3.4])
        bone = "skirtR" if s > 0 else "skirtL"
        m.cbox(bone, f"saia_lado_{t}", (4.8 * s, 10.8, .1), (1.2, 11.6, 5.6), cloth_(blue, 2 + s), rot=[0, 0, 11 * s])
    m.box("skirtF", "saia_meio", (-1.3, 7.0, -2.6), (1.3, 16.0, -2.0), cloth_("241d22", 8, (1, 5, 3)))
    m.box("skirtB", "saia_b", (-5.2, 4.4, 2.0), (5.2, 16.8, 3.2), edged_rag(blue_d, 7),
          rot=[-9, 0, 0], pivot=[0, 16.8, 2.6])
    m.box("skirtB", "saia_b_cima", (-4.8, 9.6, 3.0), (4.8, 16.6, 3.9), cloth_(blue, 5, (1, 4, 0, 5, 2)),
          rot=[-11, 0, 0], pivot=[0, 16.6, 3.4])

    # gola de cobre em dois degraus
    m.box("body", "cu_gola_base", (-6.4, 25.4, -5.0), (6.4, 26.9, 4.2), edged(copper("b8774a", 2, .4), "e0a878"))
    m.box("body", "cu_gola_topo", (-4.6, 26.7, -4.3), (4.6, 28.2, 3.5), edged(copper("c48252", 3, .2), "e0a878"))
    m.box("body", "cu_gola_bico", (-3.0, 23.9, -4.9), (3.0, 25.6, -3.9), copper("9a5a36", 4, .3))

    # elmo-caixa de cobre com fendas em cruz e brilho fraco
    face = pix(["...........",
                "..k.....k..",
                "..kk...kk..",
                ".kkkk.kkkk.",
                ".kGkk.kkGk.",
                "..kk...kk..",
                "..kk...kk..",
                "..k.....k..",
                "..k.kkk.k..",
                "..kkkkkkk..",
                "..kkkkkkk..",
                "...........",
                "..........."], {"k": "120c10", "g": "2c6f96", "G": "7fd8ff"}, copper("b06c42", 11, .08), glow="gG")
    m.box("head", "cu_elmo", (-2.8, 26.6, -4.0), (2.8, 33.0, 1.6), per(copper("a8653c", 12), north=face))
    m.box("head", "cu_elmo_topo", (-3.0, 32.4, -4.2), (3.0, 34.0, 1.8), copper("bd7a4c", 13, .1, True))
    m.box("head", "cu_elmo_quina_r", (2.6, 26.8, -4.2), (3.1, 32.6, -3.4), copper("8a5032", 14))
    m.box("head", "cu_elmo_quina_l", (-3.1, 26.8, -4.2), (-2.6, 32.6, -3.4), copper("8a5032", 15))

    # braços nus tatuados, braçadeiras de corrente e punhos
    for side, s, t in (("right", 1, "r"), ("left", -1, "l")):
        sh, el = m.bones[f"{side}Arm"]["pivot"], m.bones[f"{side}Forearm"]["pivot"]
        ha = m.bones[f"{side}Forearm"]["tip"]
        a, fa = f"{side}Arm", f"{side}Forearm"
        m.seg(a, f"braco_{t}", sh, el, 3.5, 3.5, tattoo(skin, 0 if s > 0 else 1), .6)
        m.seg(fa, f"antebraco_{t}", el, ha, 3.3, 3.3, tattoo(skin, 1 if s > 0 else 0), .3)
        m.cbox(fa, f"cotovelo_{t}", tuple(el), (3.8, 2.4, 3.8), mott("7c452c", seed=20))
        for n, k in enumerate((.48, .66, .84)):
            c = vadd(el, vadd(ha, el, -1), k)
            m.cbox(fa, f"ch_volta{n}_{t}", c, (4.3 - .1 * n, 1.0, 4.3 - .1 * n), links(n + (s > 0), True, False),
                   rot=[25, 0, (9 - 9 * n) * s])
        m.cbox(fa, f"punho_{t}", (ha[0], ha[1] - .3, ha[2]), (3.6, 3.0, 3.4), mott("8c5034", seed=22 + s))
        m.cbox(fa, f"dedos_{t}", (ha[0], ha[1] - .8, ha[2] - 1.9), (3.2, 1.8, .9), mott("b4734a", seed=24 + s))

    # grilhão aberto pendurado na mão direita
    rx, ry, rz = m.bones["rightForearm"]["tip"]
    m.bone("shackle", "rightForearm", (rx, ry - .6, rz - 1.2), tip=(rx, ry - 8, rz - 1.2))
    z = rz - 1.2
    m.seg("shackle", "ch_grilhao_elo", (rx, ry - .4, z), (rx, ry - 6.0, z), 1.4, .8, links(1), .3)
    m.box("shackle", "st_grilhao_topo", (rx - 1.5, ry - 7.4, z - .7), (rx + 1.5, ry - 6.0, z + .7), iron(1))
    for s, t in ((1, "r"), (-1, "l")):
        m.cbox("shackle", f"st_garra_{t}", (rx + 1.9 * s, ry - 8.6, z), (1.2, 3.2, 1.4), iron(2 + s), rot=[0, 0, 24 * s])
        m.cbox("shackle", f"st_garra_ponta_{t}", (rx + 1.8 * s, ry - 10.6, z), (1.2, 2.2, 1.4), iron(4 + s), rot=[0, 0, -28 * s])

    # corrente dianteira entre as mãos (barriga) e chicote longo na mão esquerda
    lx, ly, lz = m.bones["leftForearm"]["tip"]
    parent = "rightForearm"
    for i in range(3):
        y = ry - DRAPE * i
        m.bone(f"drape{i}", parent, (rx, y, rz - 2.3), tip=(rx, y - DRAPE, rz - 2.3))
        m.box(f"drape{i}", f"ch_barriga{i}", (rx - .7, y - DRAPE - .4, rz - 2.7), (rx + .7, y + .4, rz - 1.9), links(i))
        parent = f"drape{i}"
    parent = "leftForearm"
    for i in range(NSEG):
        y = ly - SEG * i
        m.bone(f"whip{i}", parent, (lx, y, lz), tip=(lx, y - SEG, lz))
        w, d = (1.8, .9) if i % 2 == 0 else (.9, 1.8)
        m.box(f"whip{i}", f"ch_chicote{i}", (lx - w / 2, y - SEG - .35, lz - d / 2), (lx + w / 2, y + .35, lz + d / 2), links(i))
        parent = f"whip{i}"
    cy = ly - SEG * NSEG
    end = f"whip{NSEG - 1}"
    m.box(end, "st_algema_base", (lx - 1.7, cy - 1.4, lz - 1.5), (lx + 1.7, cy + .2, lz + 1.5), iron(6))
    for s, t in ((1, "r"), (-1, "l")):
        m.box(end, f"st_algema_{t}", (min(1.1 * s, 2.3 * s) + lx, cy - 3.8, lz - 1.3),
              (max(1.1 * s, 2.3 * s) + lx, cy - 1.2, lz + 1.3), iron(7 + s))
    m.box(end, "st_algema_fecho", (lx - 1.6, cy - 4.4, lz - 1.1), (lx + 1.6, cy - 3.4, lz + 1.1), iron(9))
    # pontas de corrente no cinto
    for n, (x, ln) in enumerate(((-2.6, 6.0), (3.0, 4.2))):
        m.bone(f"tail{n}", "body", (x, 16.8, -4.2), tip=(x, 8, -4.2))
        m.box(f"tail{n}", f"ch_cinto{n}", (x - .6, 16.8 - ln, -4.6), (x + .6, 17.4, -3.8), links(n))

    leg_boxes(m, mott("231d24", seed=31), mott("8c5236", seed=32), copper("9c5e3a", 33), mott("7a472e", seed=34),
              copper("b06c42", 35))
    # pose de repouso do modelo = corrente já caída (as animações são somadas sobre ela)
    pose = solve(m, whip_pose(m, {}, REST_W), None)
    for n, v in pose.items():
        if n.startswith(("whip", "drape")) and "r" in v:
            m.bones[n]["rest"] = [round(x, 2) for x in v["r"]]
    corrente_anims(m)
    bake(m, ("skirtF", "skirtB", "skirtR", "skirtL", "cape", "shackle", "tail0", "tail1"), CG, chain_fn=whip_pose,
         chain_bones=[f"whip{i}" for i in range(NSEG)])
    write(m, metals=METALS)


def edged_rag(h, seed):
    """barra da saia: rasgada, com a metade de baixo puxando para a ferrugem."""
    base = cloth_(h, seed, (3, 7, 1, 9, 4, 0, 6, 2, 8, 5))

    def p(f, u, v, W, H):
        col = base(f, u, v, W, H)
        if col is not None and f != "up" and v > H - 11 and rnd(u // 2, v // 2, seed, 12) < .35:
            return tone(hexc("4c3436"), -.05)
        return col
    return p


def chain_dirs(start, dirs, lens):
    """encurta a queda de cada elo para a corrente deitar no chão em vez de atravessá-lo."""
    p, out = list(start), []
    for n, (d, ln) in enumerate(zip(dirs, lens)):
        d = norm(d)
        floor = .9 if n < len(lens) - 2 else 2.2  # a algema da ponta tem volume
        if p[1] + d[1] * ln < floor:
            dy = max(-1, min(1, (floor - p[1]) / ln))
            h = math.hypot(d[0], d[2])
            k = math.sqrt(max(0, 1 - dy * dy))
            d = [d[0] / h * k, dy, d[2] / h * k] if h > 1e-4 else [k, dy, 0]
        out.append(d)
        p = vadd(p, d, ln)
    return out


# formas do chicote (direção de cada elo, mundo)
REST_W = [(.05, -1, -.1), (.12, -1, -.25), (.3, -.9, -.35), (.65, -.5, -.6), (1, -.15, -.45), (1, 0, -.05), (.95, 0, .3)]


def hang_chain(a, b, L):
    """três trechos de comprimento L pendurados entre a e b (FABRIK), sem atravessar o chão."""
    pts = [list(a)] + [[a[0] + (b[0] - a[0]) * k, min(a[1], b[1]) - L * .8, a[2] + (b[2] - a[2]) * k - 1.0]
                       for k in (1 / 3, 2 / 3)] + [list(b)]

    def pull(i, j):
        d = norm(vadd(pts[j], pts[i], -1))
        pts[j] = vadd(pts[i], d, L)
        if j in (1, 2) and pts[j][1] < .9:  # deita no chão sem encurtar o elo
            dy = max(-L, min(L, .9 - pts[i][1]))
            h = norm((d[0], 0, d[2] if abs(d[0]) + abs(d[2]) > 1e-3 else -1))
            k = math.sqrt(L * L - dy * dy)
            pts[j] = [pts[i][0] + h[0] * k, pts[i][1] + dy, pts[i][2] + h[2] * k]
    for _ in range(40):
        pts[3] = list(b)
        for i, j in ((3, 2), (2, 1)):
            pull(i, j)
        pts[0] = list(a)
        for i, j in ((0, 1), (1, 2), (2, 3)):
            pull(i, j)
    return pts


def whip_pose(m, spec, dirs):
    """aplica ao corpo posado: chicote (mão esq.), barriga (entre as mãos), grilhão e pontas."""
    out = dict(spec)
    hl = hand_of(m, spec, "left")
    d = chain_dirs(hl, dirs, [SEG] * NSEG)
    for i, v in enumerate(d):
        out[f"whip{i}"] = A(*v)
    pose = solve(m, spec, None)
    a = m.point(pose, "rightForearm", m.bones["drape0"]["pivot"])
    b = vadd(hl, (0, 0, -2.3))
    pts = hang_chain(a, b, DRAPE)
    for i in range(3):
        out[f"drape{i}"] = A(*vadd(pts[i + 1], pts[i], -1))
    out["shackle"] = A(.0, -1, -.04) if "shackle" not in spec else spec["shackle"]
    for n in (0, 1):
        out.setdefault(f"tail{n}", A(0, -1, -.05))
    return out


def lerp_dirs(a, b, k):
    return [norm([x + (y - x) * k for x, y in zip(norm(p), norm(q))]) for p, q in zip(a, b)]


def corrente_anims(m):
    def arms(spec, r, l, pr=(1, -.3, .8), pl=(-1, -.3, .8)):
        return merge(spec, ik(m, spec, "right", r, pr), ik(m, spec, "left", l, pl))

    def pose(body, r=(8.9, 15.8, -2.6), l=(-8.9, 15.8, -2.6), dirs=REST_W, pr=(1, -.3, .8), pl=(-1, -.3, .8), extra=None):
        spec = arms(merge(body, extra or {}), r, l, pr, pl)
        return whip_pose(m, spec, dirs)

    def skirt(f=0, b=0, s=0, cape=0, tab=0):
        return {"skirtF": R(f), "skirtB": R(b), "skirtR": R(0, 0, s), "skirtL": R(0, 0, -s), "cape": R(cape), "tabard": R(tab)}

    def wob(dirs, a, k=.1):
        return [(d[0] + k * math.sin(a - .7 * i) * (i / 6), d[1], d[2] + k * math.cos(a - .7 * i) * (i / 6))
                for i, d in enumerate(dirs)]

    sq = stance(4, -6, 4, -6, 4)
    keys = []
    for i in range(9):
        a = 2 * math.pi * i / 8
        br = math.sin(a)
        keys.append((round(3.2 * i / 8, 3), pose(
            merge({"body": R(-2 - 1.6 * br, 2.5 * math.sin(a - 1)), "head": R(1.5 * br, 8 * math.sin(a - .9))}, sq,
                  skirt(1.5 * br, -2 * br, 1 + br, -2 - 2 * math.sin(a - 1), 1.5 * br)),
            (8.9 + .2 * br, 15.8 + .5 * br, -2.6), (-8.9 - .2 * br, 15.8 + .5 * math.sin(a - .7), -2.6),
            wob(REST_W, a, .14), extra={"shackle": A(.09 * math.sin(a - 1), -1, -.05 + .06 * br),
                                        "tail0": A(.06 * br, -1, -.05), "tail1": A(-.06 * br, -1, -.05)})))
    clip(m, "idle", 3.2, keys, "loop", ground=CG)
    rest = keys[0][1]

    keys = []
    trail = [(-.05, -1, .1), (-.1, -1, .3), (-.1, -.8, .7), (.1, -.5, 1), (.25, -.3, 1), (.3, -.1, 1), (.25, 0, 1)]
    for i in range(9):
        a = 2 * math.pi * i / 8
        s = math.sin(a)
        keys.append((round(1.2 * i / 8, 3), pose(
            merge({"body": R(-9 + 2 * math.cos(2 * a), 6 * s), "head": R(6, -5 * s)}, gait(a, 27),
                  skirt(14 * abs(s) + 3, -16 - 6 * abs(math.cos(a)), 4, -18 - 6 * math.cos(2 * a), 6 * abs(s))),
            (8.9, 16.0 + .6 * abs(s), -2.0 + 2.8 * s), (-8.9, 16.0 + .6 * abs(s), -2.0 - 2.8 * s),
            wob(trail, a, .22), extra={"shackle": A(0, -1, .25 + .25 * s), "tail0": A(.1 * s, -1, .25),
                                       "tail1": A(-.1 * s, -1, .25)})))
    clip(m, "move", 1.2, keys, "loop", ground=CG)

    # chicotada: a mão esquerda leva o chicote para trás/cima e varre de um lado ao outro pela frente
    brace = stance(-24, -18, 34, -40, 7)
    back = [(-.5, .25, .83), (-.8, .2, .6), (-.95, .15, .25), (-1, 0, -.1), (-.9, -.15, -.4), (-.7, -.3, -.6), (-.4, -.4, -.8)]
    high = [(-.2, .85, .5), (.05, .75, .65), (.35, .5, .8), (.65, .25, .7), (.9, 0, .45), (1, -.2, .15), (.95, -.35, -.2)]
    wind = pose(merge({"body": RP((8, 40, 0), (0, -.4, .8)), "head": R(-6, -34)}, brace, skirt(10, -10, 7, -8, 6)),
                (5.0, 19.5, -8.0), (-9.0, 27.5, 5.0), high, pl=(-1, -.6, .1), extra={"shackle": A(.1, -1, -.25)})
    early = pose(merge({"body": R(-6, 12), "head": R(3, -10)}, stance(-10, -10, 16, -20, 5), skirt(3, -3, 2, 2, 0)),
                 (8.0, 16.5, -6.0), (-10.0, 19.0, -1.0), back)
    half = pose(merge({"body": R(1, 30), "head": R(-3, -24)}, brace, skirt(7, -8, 5, -5, 4)),
                (6.0, 19.0, -7.5), (-10.5, 25.0, 3.0), lerp_dirs(back, high, .55), pl=(-1, -.5, .2))
    top = pose(merge({"body": RP((10, 46, 0), (0, -.5, 1.0)), "head": R(-8, -40)}, brace, skirt(12, -12, 9, -10, 8)),
               (4.6, 20.0, -8.2), (-8.6, 28.4, 5.8), lerp_dirs(high, [(x, y + .25, z + .15) for x, y, z in high], 1),
               pl=(-1, -.6, .1), extra={"shackle": A(.15, -1, -.3)})
    clip(m, "windup", .8, [(0, rest), (.18, early), (.42, half), (.62, top), (.8, wind)], ground=CG,
         lag={"skirtF": .04, "skirtB": .05, "cape": .06})

    lunge = stance(-30, -8, 46, -48, 8)
    # alvo do chicote no golpe: fora à esquerda -> frente -> fora à direita
    f_side = [(-.95, .05, -.3)] * 7
    f_front = [(.1, -.12, -1)] * 7
    f_cross = [(.95, -.2, -.45)] * 7
    swing = [high, [(-1, .25, -.05), (-1, .3, .2), (-.95, .3, .45), (-.8, .25, .65), (-.6, .2, .8), (-.45, .15, .9), (-.3, .1, 1)],
             [(-.65, .05, -.75), (-.85, .05, -.55), (-1, .05, -.3), (-1, .02, -.05), (-.95, 0, .25), (-.8, -.02, .55), (-.65, -.05, .75)],
             [(.2, -.1, -1), (.05, -.08, -1), (-.2, -.05, -1), (-.45, -.05, -.9), (-.7, -.05, -.7), (-.85, -.05, -.45), (-.95, -.05, -.25)],
             [(.75, -.2, -.65), (.8, -.18, -.6), (.7, -.15, -.7), (.5, -.12, -.85), (.25, -.12, -1), (0, -.12, -1), (-.25, -.12, -1)],
             [(.85, -.3, -.2), (1, -.3, -.2), (1, -.3, -.3), (1, -.25, -.45), (.9, -.25, -.55), (.75, -.25, -.65), (.55, -.25, -.8)]]
    a1 = pose(merge({"body": RP((0, 14, 0), (0, -.6, -.6)), "head": R(0, -12)}, lunge, skirt(20, -18, 8, -18, 12)),
              (8.0, 18.0, -5.0), (-11.0, 24.0, -1.5), swing[2], pl=(-1, -.4, .5))
    a2 = pose(merge({"body": RP((-14, -12, 0), (0, -1.0, -1.8)), "head": R(9, 8)}, lunge, skirt(28, -28, 10, -30, 18)),
              (10.0, 17.0, -1.0), (-6.0, 21.0, -9.0), swing[3], pl=(-1, -.5, 0))
    a3 = pose(merge({"body": RP((-19, -30, 0), (0, -1.3, -2.4)), "head": R(12, 24)}, lunge, skirt(32, -34, 12, -38, 22)),
              (10.0, 17.0, 2.0), (-1.0, 19.0, -10.0), swing[4], pl=(-1, -.3, .1), extra={"shackle": A(.3, -.8, .5)})
    hit_end = pose(merge({"body": RP((-20, -40, 0), (0, -1.4, -2.4)), "head": R(13, 32)}, lunge, skirt(28, -30, 9, -30, 16)),
                   (9.6, 17.0, 3.4), (2.5, 17.0, -9.0), swing[5], pl=(-1, -.2, -.1), extra={"shackle": A(.2, -.9, .4)})
    clip(m, "attack", .3, [(0, wind), (.07, a1), (.13, a2), (.2, a3), (.3, hit_end)], ground=CG,
         lag={"skirtB": .03, "cape": .04})

    over = [(.75, -.45, .1), (.9, -.45, 0), (1, -.4, -.1), (1, -.3, -.25), (1, -.2, -.35), (.95, -.2, -.45), (.85, -.2, -.6)]
    r1 = pose(merge({"body": RP((-19, -42, 0), (0, -1.3, -2.2)), "head": R(12, 33)}, lunge, skirt(14, -10, 5, -8, 6)),
              (9.4, 16.8, 3.6), (4.0, 14.5, -7.4), over, pl=(-1, -.2, -.1))
    r2 = pose(merge({"body": RP((-8, -16, 0), (0, -.4, -.8)), "head": R(6, 12)}, stance(-12, -8, 18, -20, 6),
                    skirt(-4, 4, 0, 5, -3)),
              (9.4, 15.6, -.6), (-5.0, 14.0, -6.6), lerp_dirs(over, REST_W, .6))
    clip(m, "recovery", .7, [(0, hit_end), (.16, r1), (.42, r2), (.7, rest)], ground=CG,
         lag={"skirtF": .05, "skirtB": .06, "cape": .08})

    flinch = pose(merge({"body": RP((15, 9, -6), (0, -.4, 1.4)), "head": R(-20, -12, -8)}, stance(10, -18, -4, -10, 6),
                        skirt(-12, 12, 8, 12, -8)),
                  (10.5, 19.5, -1.0), (-10.5, 20.0, 0), wob(REST_W, 2, .5), extra={"shackle": A(.3, -1, .4)})
    clip(m, "hit", .3, [(0, rest), (.08, flinch), (.3, rest)], ground=CG)

    kneel = stance(14, -100, 52, -104, 9)
    flat = [(-.5, -.7, -.5), (-.6, -.3, -.75), (-.3, -.1, -1), (.2, 0, -1), (.7, 0, -.7), (1, 0, -.2), (1, 0, .2)]
    jolt = pose(merge({"body": RP((18, -6, 5), (0, 0, 1.2)), "head": R(-26, 8)}, stance(8, -14, -6, -8, 6),
                      skirt(-8, 8, 8, 10, -6)),
                (11.0, 24.0, -2.0), (-11.0, 24.5, -1.0), wob(high, 1, .2), extra={"shackle": A(.5, -.6, .3)})
    drop = pose(merge({"body": R(-12, 0, -4), "head": R(-18, -8)}, kneel, skirt(26, -14, 14, -6, 10)),
                (10.0, 9.0, -3.5), (-10.0, 9.0, -4.0), flat)
    down_body = merge({"body": RP((-70, 6, -10), (0, -5.6, -.6)), "head": R(30, -26, 6)}, kneel,
                      skirt(-6, -8, 30, 24, -4))
    lie = [(-.3, -.5, -1), (-.4, -.1, -1), (0, 0, -1), (.4, 0, -.9), (.8, 0, -.6), (1, 0, -.1), (1, 0, .3)]
    end = pose(down_body, (11.0, 2.2, -9.0), (-10.5, 2.2, -10.0), lie, pr=(1, .6, .3), pl=(-1, .6, .3),
               extra={"shackle": A(.5, -.05, -1), "tail0": A(0, -.2, -1), "tail1": A(0, -.2, -1)})
    near = pose(merge(down_body, {"body": RP((-76, 6, -10), (0, -5.6, -.6))}), (11.0, 2.4, -9.0), (-10.5, 2.4, -10.0), lie,
                pr=(1, .6, .3), pl=(-1, .6, .3), extra={"shackle": A(.5, -.05, -1), "tail0": A(0, -.2, -1),
                                                        "tail1": A(0, -.2, -1)})
    clip(m, "death", 1.2, [(0, rest), (.2, jolt), (.55, drop), (.95, near), (1.2, end)], "hold", ground=CG)


# prefixos que NÃO apoiam o chão (pano, corrente, arma)
CG = ("ch_", "st_", "saia", "capa", "manto")


# ================================================================ 2. ESCUDO
def escudo():
    m = Model("carcereiro_escudo")
    skeleton(m, (3.4, 12.6, .4), (4.4, 7.4, -.6), (5.0, 2.6, .4), 14.5, (0, 29.6, -1.4),
             (6.6, 26.2, .2), (9.2, 20.4, .6), (9.0, 15.4, -2.6))
    m.bone("cape", "body", (0, 29, 3.4))
    m.bone("capeLow", "cape", (0, 16, 4.4))
    m.bone("skirtF", "body", (0, 15, -3.0))
    m.bone("flapR", "body", (6.4, 27, 1))
    m.bone("flapL", "body", (-6.4, 27, 1))

    plate, plate_d, plate_l = "6e5840", "4a3b30", "8a6c48"
    blue, blue_d, blue_l = "263a60", "172340", "324a74"

    # tronco maciço
    m.box("body", "quadril", (-4.6, 11.4, -2.6), (4.6, 15.4, 3.0), mott("2a2320", seed=1))
    m.box("body", "ventre", (-4.8, 15.0, -3.0), (4.8, 20.4, 3.2), bands(mott(plate_d, seed=2), "241c18", 4))
    m.box("body", "peito", (-6.2, 19.8, -3.8), (6.2, 29.0, 3.6), mott(plate, seed=3))
    m.box("body", "cinto", (-5.2, 14.6, -3.4), (5.2, 16.6, 3.5), bands(mott("3a2a22", seed=4)))
    m.box("skirtF", "tabardo", (-2.6, 6.8, -3.7), (2.6, 15.0, -2.9), cloth_(blue, 2, (1, 4, 0, 5, 2)))
    for s, t in ((1, "r"), (-1, "l")):
        m.cbox("body", f"coxote_{t}", (4.6 * s, 12.6, -.4), (2.6, 4.8, 5.4), mott(plate_l, seed=5 + s), rot=[0, 0, 9 * s])

    # capelão: pelerine larga em degraus sobre os ombros
    m.box("body", "manto_gola", (-4.8, 28.2, -4.2), (4.8, 30.6, 4.4), mott(blue_l, seed=6))
    m.box("body", "manto_topo", (-7.4, 26.8, -3.2), (7.4, 29.4, 4.8), folds(blue_l, 3))
    m.box("body", "manto_peito", (-6.0, 24.0, -4.7), (1.0, 28.4, -3.6), cloth_(blue, 4, (0, 2, 3, 1, 4)),
          rot=[0, 0, -12], pivot=[-2, 27, -4])
    for s, t in ((1, "r"), (-1, "l")):
        m.cbox(f"flap{t.upper()}", f"manto_ombro_{t}", (8.0 * s, 26.6, .6), (4.2, 3.0, 7.6),
               cloth_(blue, 5 + s, (0, 2, 1, 2)), rot=[0, 0, -26 * s])
        m.cbox(f"flap{t.upper()}", f"manto_queda_{t}", (8.9 * s, 23.6, 2.2), (1.6, 5.6, 6.0),
               cloth_(blue_d, 7 + s, (0, 4, 1, 3)), rot=[0, 0, -10 * s])
    m.box("cape", "capa_alta", (-7.8, 20.0, 3.6), (7.8, 28.4, 5.4), cloth_(blue, 1, (0, 1, 2, 1)))
    m.box("cape", "capa_meio", (-7.2, 14.0, 4.0), (7.2, 21.0, 5.6), cloth_(blue_d, 8, (0, 2, 1, 3, 1)))
    for n, (x0, x1, y0, dz, h) in enumerate(((-8.2, -2.8, 3.0, .4, blue), (-3.0, 3.0, 2.0, 0, blue_d), (2.8, 8.2, 3.6, .5, blue))):
        m.box("capeLow", f"capa_tira{n}", (x0, y0, 3.9 + dz), (x1, 16.4, 5.1 + dz), cloth_(h, 9 + n * 2),
              rot=[-7, 0, 0], pivot=[0, 16.4, 4.6])
    for s, t in ((1, "r"), (-1, "l")):
        m.cbox("capeLow", f"capa_lado_{t}", (7.0 * s, 10.4, 2.0), (1.4, 14.0, 5.0), cloth_(blue_d, 12 + s),
               rot=[0, 0, 5 * s])

    # correntes cruzadas no peito e nas costas, e voltas no tronco
    chain_run(m, "body", "peito_a", (-6.4, 29.2, -4.9), (5.4, 18.0, -4.2), 1.5, .9, 0)
    chain_run(m, "body", "peito_b", (6.4, 29.2, -3.9), (1.0, 23.4, -5.0), 1.5, .9, 2)
    m.box("body", "ch_cintura_f", (-5.6, 18.2, -4.1), (5.6, 19.8, -3.3), links(1, True, False))
    m.box("body", "ch_cintura_f2", (-5.4, 16.6, -3.9), (5.4, 18.0, -3.1), links(3, True, False))
    chain_run(m, "cape", "costas_a", (-6.8, 28.2, 5.8), (6.4, 15.6, 6.0), 1.6, .9, 1)
    chain_run(m, "cape", "costas_b", (6.8, 28.2, 5.9), (-6.4, 15.6, 6.1), 1.6, .9, 3)

    # elmo-caixa com fenda única
    face = pix(["..........",
                "..........",
                "..........",
                "..........",
                ".kkkkkkkk.",
                ".kgGggGgk.",
                "..........",
                "..........",
                "..........",
                "..........",
                "..........",
                ".........."], {"k": "0e0a0e", "g": "1f5070", "G": "6cc8f4"}, copper("aa683e", 21, .08, True), glow="gG")
    m.box("head", "cu_elmo", (-2.6, 29.6, -5.0), (2.6, 35.2, .6), per(copper("9c5e3a", 22), north=face))
    m.box("head", "cu_elmo_topo", (-2.8, 34.6, -5.2), (2.8, 36.0, .8), copper("bd7a4c", 23, .1))
    m.box("head", "cu_elmo_testa", (-2.8, 33.4, -5.4), (2.8, 34.4, -4.8), copper("c08050", 24, .05))
    m.box("head", "cu_elmo_queixo", (-1.8, 29.4, -5.5), (1.8, 31.4, -4.8), copper("8c5234", 25, .25))

    # braços: placas grossas, corrente enrolada e manopla
    for side, s, t in (("right", 1, "r"), ("left", -1, "l")):
        sh, el = m.bones[f"{side}Arm"]["pivot"], m.bones[f"{side}Forearm"]["pivot"]
        ha = m.bones[f"{side}Forearm"]["tip"]
        a, fa = f"{side}Arm", f"{side}Forearm"
        m.seg(a, f"braco_{t}", sh, el, 3.8, 4.0, mott(plate_d, seed=30 + s), .6)
        m.seg(a, f"cu_ombreira_{t}", sh, vadd(sh, vadd(el, sh, -1), .55), 4.8, 5.0, bands(mott(plate_l, seed=32 + s)), .4)
        m.seg(fa, f"antebraco_{t}", el, ha, 4.2, 4.4, bands(mott(plate, seed=34 + s), "2c221c", 5), .3)
        m.cbox(fa, f"cotovelo_{t}", tuple(el), (4.6, 2.8, 4.8), mott(plate_l, seed=36 + s))
        for n, k in enumerate((.45, .68)):
            c = vadd(el, vadd(ha, el, -1), k)
            m.cbox(fa, f"ch_volta{n}_{t}", c, (5.1, 1.2, 5.3), links(n + (s > 0), True, False), rot=[28, 0, (8 - 14 * n) * s])
        m.cbox(fa, f"manopla_{t}", (ha[0], ha[1] - .3, ha[2]), (4.0, 3.4, 4.0), mott("54524a", seed=38 + s))
        m.cbox(fa, f"nos_{t}", (ha[0], ha[1] - .5, ha[2] - 2.2), (3.6, 2.0, 1.0), mott("77746a", seed=40 + s))

    # escudo: porta de cela. Modelado em pé, centrado na empunhadura (mão esquerda), à frente dela.
    hx, hy, hz = m.bones["leftForearm"]["tip"]
    m.bone("shield", "leftForearm", (hx, hy, hz), tip=(hx, hy + 10, hz))
    W, ylo, yhi = 6.6, hy - 14.6, hy + 16.4
    zf = hz - 3.0
    sx = hx + 1.4

    def planks(f, u, v, Wp, Hp):
        if f in ("up", "down", "east", "west"):
            return mott("5e3424", seed=50)(f, u, v, Wp, Hp)
        k = u // 5
        col = tone(hexc(("8a4c2e", "7a4028", "94552f", "82472b")[k % 4]), -.1 if rnd(u, v // 4, 51) < .2 else 0)
        if u % 5 == 4:
            col = hexc("3c2018")
        if rnd(u // 3, v // 4, 52) < .13 * (.3 + 1.7 * v / Hp):
            col = tone(hexc("4a7a66"), -.08 if (u + v) % 2 else .05)
        return col
    m.box("shield", "porta", (sx - W + .4, ylo + .4, zf), (sx + W - .4, yhi - .4, zf + 1.4), planks)
    frame = copper("b0704a", 53, .22, False)

    def studs(horiz):
        def p(f, u, v, Wp, Hp):
            a, b, n = (u, v, Hp) if horiz else (v, u, Wp)
            if f in ("north", "south") and a % 9 in (2, 3) and abs(b - (n - 1) / 2) <= .9:
                return hexc("ecb67a" if a % 9 == 2 and b <= (n - 1) / 2 else "6a3c28")
            return frame(f, u, v, Wp, Hp)
        return p
    for n, (x, y0, y1) in enumerate(((sx - W, ylo, yhi), (sx + W - 1.7, ylo, yhi))):
        m.box("shield", f"cu_aro_v{n}", (x, y0, zf - .6), (x + 1.7, y1, zf + 1.8), studs(False))
    for n, y in enumerate((ylo, hy + 3.4, yhi - 1.7)):
        m.box("shield", f"cu_aro_h{n}", (sx - W + 1.5, y, zf - .5), (sx + W - 1.5, y + 1.7, zf + 1.7), studs(True))
    # janela gradeada
    wy = hy + 8.0
    m.box("shield", "janela", (sx - 2.4, wy, zf - .2), (sx + 2.4, wy + 5.6, zf + .2), mott("0d0b10", .4, 54))
    for n, x in enumerate((-1.4, 0, 1.4)):
        m.box("shield", f"st_grade{n}", (sx + x - .3, wy, zf - .7), (sx + x + .3, wy + 5.6, zf - .1), mott("9a979c", seed=55 + n))
    for n, (x0, x1, y0, y1) in enumerate(((-3.4, 3.4, -1.0, 0), (-3.4, 3.4, 5.6, 6.6), (-3.4, -2.3, 0, 5.6), (2.3, 3.4, 0, 5.6))):
        m.box("shield", f"cu_janela{n}", (sx + x0, wy + y0, zf - .8), (sx + x1, wy + y1, zf + .1), copper("c08050", 58 + n, .1))
    # correntes em X na metade de baixo e amarras nas bordas
    chain_run(m, "shield", "porta_x_a", (sx - W, hy + 1.6, zf - .9), (sx + W, hy - 9.4, zf - .9), 1.5, .8, 0)
    chain_run(m, "shield", "porta_x_b", (sx + W, hy + 1.6, zf - 1.3), (sx - W, hy - 9.4, zf - 1.3), 1.5, .8, 2)
    for n, (x, y) in enumerate(((-W, hy + 1.6), (W, hy + 1.6), (-W, hy - 9.4), (W, hy - 9.4))):
        m.box("shield", f"ch_amarra{n}", (sx + x - .9, y - .8, zf - 1.2), (sx + x + .9, y + .8, zf + 2.2), links(n, True, False))
    # ferragens das costas e alça
    for n, y in enumerate((hy - 9.0, hy + 9.0)):
        m.box("shield", f"cu_tranca{n}", (sx - W + 1.4, y, zf + 1.3), (sx + W - 1.4, y + 1.4, zf + 2.0), copper("8a5434", 62 + n, .3))
    m.box("shield", "st_alca", (hx - 1.0, hy - 2.6, zf + 1.3), (hx + 1.0, hy + 2.0, hz - .4), iron(64))
    m.box("shield", "st_alca_punho", (hx - 2.2, hy - .8, hz - .9), (hx + 2.2, hy + .2, hz + .2), iron(65))

    leg_boxes(m, mott("2c2522", seed=41), bands(mott(plate_d, seed=42), "211a16", 5), copper("8c5c3a", 43, .2, True),
              mott("3c3834", seed=44), mott(plate_l, seed=45), 4.4, 5.4)
    escudo_anims(m)
    bake(m, ("skirtF", "flapR", "flapL", "capeLow", "cape"), SG, weapon="shield")
    sobre_parado(m)
    write(m, metals=METALS)


SG = ("ch_", "st_", "cu_aro", "cu_janela", "cu_tranca", "porta", "janela", "capa", "manto", "tabardo")


def escudo_anims(m):
    def pose(body, lh=(-6.6, 15.4, -5.6), face=(0, 0, -1), rh=(9.2, 15.6, -2.4), up=(0, 1, 0), pl=(-1, -.3, .6),
             pr=(1, -.2, .8), extra=None):
        spec = merge(body, extra or {})
        spec = merge(spec, ik(m, spec, "left", lh, pl), ik(m, spec, "right", rh, pr))
        # o escudo é orientado pelo eixo vertical (up) e pela normal da frente (face)
        n, u = norm(face), norm(up)
        k = sum(a * b for a, b in zip(n, u))
        n = norm(vadd(n, u, -k))
        spec["shield"] = A2(u, (-n[0], -n[1], -n[2]))
        return spec

    m.bones["shield"]["tip"] = [m.bones["shield"]["pivot"][0], m.bones["shield"]["pivot"][1] + 10, m.bones["shield"]["pivot"][2]]

    def cloth(cape=0, low=0, tab=0, flap=0):
        return {"cape": R(cape), "capeLow": R(low), "skirtF": R(tab), "flapR": R(0, 0, flap), "flapL": R(0, 0, -flap)}

    sq = stance(4, -8, 4, -8, 6)
    FACE = (.16, 0, -1)
    keys = []
    for i in range(9):
        a = 2 * math.pi * i / 8
        br = math.sin(a)
        keys.append((round(3.6 * i / 8, 3), pose(
            merge({"body": R(-3 - 1.4 * br, 1.5 * math.sin(a - 1)), "head": R(2 * br, 10 * math.sin(a - 1.2))}, sq,
                  cloth(-1.5 - 1.5 * math.sin(a - .8), -2 * math.sin(a - 1.5), 1.5 * br, 2 * br)),
            (-6.6, 15.4 + .25 * br, -5.6), FACE, (9.2 + .2 * br, 15.6 + .6 * br, -2.4))))
    clip(m, "idle", 3.6, keys, "loop", ground=SG)
    rest = keys[0][1]

    keys = []
    for i in range(9):
        a = 2 * math.pi * i / 8
        s = math.sin(a)
        keys.append((round(1.4 * i / 8, 3), pose(
            merge({"body": R(-9 + 1.5 * math.cos(2 * a), 4 * s, 2.5 * s), "head": R(6, -3 * s, -2 * s)}, gait(a, 24),
                  cloth(-9 - 3 * math.cos(2 * a), -14 - 5 * math.cos(2 * a - 1), 16 * abs(s), 3 * abs(s))),
            (-6.4, 16.4 + .7 * abs(math.cos(a)), -6.6), (.1, -.03, -1), (9.4, 16.0 + .4 * abs(s), -1.6 + 3.0 * s))))
    clip(m, "move", 1.4, keys, "loop", ground=SG)

    brace = stance(-26, -20, 36, -44, 8)
    # windup: puxa o escudo para junto do corpo e baixa o ombro
    wind = pose(merge({"body": RP((8, -34, 0), (0, -1.8, 3.0)), "head": R(-6, 30)}, brace, cloth(-4, 4, 8, -3)),
                (-5.2, 20.6, -2.4), (-.36, .24, -1), (7.6, 20.0, 4.4), up=(0, 1, .28), pl=(-1, -.2, .3), pr=(1, -.2, .9))
    early = pose(merge({"body": R(-8, -8), "head": R(3, 6)}, stance(-10, -12, 16, -22, 7), cloth(0, 0, 2, 0)),
                 (-6.4, 16.0, -6.2), (0, 0, -1), (9.4, 16.0, -1.0))
    top = pose(merge({"body": RP((12, -40, 0), (0, -2.2, 3.6)), "head": R(-8, 34)}, brace, cloth(-7, 7, 10, -5)),
               (-5.0, 22.0, -1.6), (-.44, .3, -1), (7.4, 20.6, 5.2), up=(0, 1, .36), pl=(-1, -.2, .3), pr=(1, -.2, .9))
    clip(m, "windup", .9, [(0, rest), (.25, early), (.55, wind), (.75, top), (.9, wind)], ground=SG,
         lag={"cape": .05, "capeLow": .1})
    lunge = stance(-34, -10, 50, -54, 8)
    mid = pose(merge({"body": RP((-11, 0, 0), (0, -1.2, -1.6)), "head": R(7, 0)}, lunge, cloth(-8, -5, 20, 4)),
               (-4.0, 18.0, -9.6), (.04, -.03, -1), (9.6, 16.6, 1.0), up=(0, 1, -.08), pl=(-1, -.4, .3))
    bash = pose(merge({"body": RP((-17, 22, 0), (0, -1.4, -5.0)), "head": R(13, -18)}, lunge, cloth(-12, -8, 30, 9)),
                (-2.8, 18.4, -14.0), (.18, -.05, -1), (9.6, 18.0, 3.4), up=(0, 1, -.15), pl=(-1, -.5, .2))
    end = pose(merge({"body": RP((-16, 24, 0), (0, -1.4, -5.0)), "head": R(12, -20)}, lunge, cloth(-8, -5, 22, 5)),
               (-2.8, 17.6, -13.6), (.2, -.04, -1), (9.4, 17.0, 3.0), up=(0, 1, -.12), pl=(-1, -.5, .2))
    clip(m, "attack", .35, [(0, wind), (.1, mid), (.21, bash), (.35, end)], ground=SG, lag={"capeLow": .04})
    r1 = pose(merge({"body": RP((-20, 20, 0), (0, -1.6, -4.6)), "head": R(13, -16)}, lunge, cloth(-4, 6, 8, -3)),
              (-3.0, 16.2, -12.6), (.2, 0, -1), (9.2, 16.0, 2.0), up=(0, 1, -.1), pl=(-1, -.5, .2))
    r2 = pose(merge({"body": R(-9, 8), "head": R(6, -6)}, stance(-12, -10, 20, -24, 7), cloth(4, 5, 0, 2)),
              (-5.6, 15.8, -7.6), (.18, 0, -1), (9.2, 15.4, -.8))
    clip(m, "recovery", .9, [(0, end), (.22, r1), (.58, r2), (.9, rest)], ground=SG, lag={"cape": .05, "capeLow": .1})
    flinch = pose(merge({"body": RP((10, 8, -4), (0, -.4, 1.2)), "head": R(-18, -10, -7)}, stance(9, -16, -4, -10, 7),
                        cloth(8, 12, -6, 8)),
                  (-7.4, 17.0, -3.6), (.35, .15, -1), (10.8, 19.0, .4), up=(-.1, 1, .15))
    clip(m, "hit", .3, [(0, rest), (.08, flinch), (.3, rest)], ground=SG)

    # morte: recua, cai de joelhos apoiado na porta e tomba junto com ela
    kneel = stance(14, -98, 50, -102, 9)
    jolt = pose(merge({"body": RP((13, 0, 4), (0, 0, 1.2)), "head": R(-22, 6)}, stance(8, -14, -4, -8, 7),
                      cloth(6, 12, -4, 8)),
                (-9.0, 18.0, -3.0), (.4, .2, -1), (11.0, 23.0, -1.0), up=(-.1, 1, .1))
    sag = pose(merge({"body": R(-10, 0, -3), "head": R(-20, -10)}, kneel, cloth(0, 10, 40, 4)),
               (-7.6, 15.6, -9.0), (.1, .1, -1), (10.0, 9.0, -2.0), up=(.02, 1, -.22), pl=(-1, -.1, .5))
    body_end = merge({"body": RP((-58, 8, -8), (0, -4.6, -1.0)), "head": R(14, -30, 8)}, kneel, cloth(22, 44, -5, 14))
    fall = pose(body_end, (-8.0, 6.2, -11.0), (.05, .93, -.36), (11.0, 3.0, -8.0), up=(.02, .36, -.93), pl=(-1, .5, .4),
                pr=(1, .6, .3))
    end_d = pose(body_end, (-8.4, 4.9, -11.6), (0, 1, -.01), (11.0, 2.6, -8.4), up=(0, .03, -1), pl=(-1, .7, .4),
                 pr=(1, .6, .3))
    tip_ = pose(merge({"body": RP((-36, 4, -5), (0, -2.6, -.6)), "head": R(-4, -20)}, kneel, cloth(14, 28, 16, 8)),
                (-8.0, 12.0, -11.0), (.08, .6, -.8), (10.6, 6.0, -5.0), up=(.02, .72, -.7), pl=(-1, .2, .5))
    clip(m, "death", 1.2, [(0, rest), (.2, jolt), (.55, sag), (.76, tip_), (.95, fall), (1.2, end_d)], "hold", ground=SG)


# ================================================================ 3. DIRETOR
def diretor():
    m = Model("carcereiro_diretor")
    skeleton(m, (2.6, 14.0, .2), (3.2, 8.0, -.4), (3.6, 2.6, .2), 16, (0, 29.6, -.4),
             (5.4, 27.4, .2), (7.8, 22.4, .8), (10.4, 20.0, -2.8))
    # braço esquerdo em repouso, pendurado e um pouco aberto
    m.bones["leftArm"]["tip"] = [-7.6, 22.2, .4]
    m.bones["leftForearm"]["pivot"] = [-7.6, 22.2, .4]
    m.bones["leftForearm"]["tip"] = [-8.6, 17.2, -1.4]
    m.bone("capeA", "body", (0, 29.0, 2.6))
    m.bone("capeB", "capeA", (0, 17.0, 4.2))
    m.bone("capeR", "body", (5.6, 27.0, .8))
    m.bone("capeL", "body", (-5.6, 27.0, .8))
    m.bone("skirtF", "body", (0, 16.6, -2.4))
    m.bone("skirtB", "body", (0, 16.6, 2.2))
    for side, s in (("R", 1), ("L", -1)):
        m.bone(f"keys{side}", "body", (3.2 * s, 26.4, -4.4), tip=(3.2 * s, 20, -4.4))
    m.bone("keysB", "body", (4.2, 17.6, -3.2), tip=(4.2, 11, -3.2))

    blue, blue_d, blue_l = "233659", "16223c", "304a72"
    indigo, indigo_d = "2a2350", "1b1736"
    skin = mott("865038", .9, 6)

    # túnica
    m.box("body", "tronco", (-4.2, 17.6, -2.4), (4.2, 29.0, 2.4), folds(indigo, 3))
    m.box("body", "faixa", (-4.4, 16.0, -2.8), (4.4, 19.2, 2.8), bands(mott("3b3470", seed=2), "1c1838", 3))
    m.box("body", "quadril", (-3.8, 13.0, -2.0), (3.8, 16.4, 2.0), mott(indigo_d, seed=3))
    for s, t in ((1, "r"), (-1, "l")):
        x0, x1 = sorted((.4 * s, 4.4 * s))
        m.box("skirtF", f"saia_f_{t}", (x0, 4.0, -3.0), (x1, 16.6, -1.9), edged_robe(indigo, 4 + s),
              rot=[5, 0, 4 * s], pivot=[2 * s, 16.6, -2.4])
        m.box("skirtF", f"saia_lado_{t}", (min(3.6 * s, 4.8 * s), 5.0, -2.4), (max(3.6 * s, 4.8 * s), 16.6, 2.2),
              edged_robe(indigo_d, 7 + s), rot=[0, 0, 7 * s], pivot=[4 * s, 16.6, 0])
    m.box("skirtF", "saia_tira", (-1.5, 6.6, -3.5), (1.5, 16.8, -2.9), edged_robe("34295e", 9))
    m.box("skirtB", "saia_b", (-4.6, 4.0, 1.6), (4.6, 16.6, 2.8), edged_robe(indigo_d, 11),
          rot=[-6, 0, 0], pivot=[0, 16.6, 2.2])

    # casaco aberto, gola alta e capa longa
    for s, t in ((1, "r"), (-1, "l")):
        x0, x1 = sorted((2.6 * s, 5.2 * s))
        m.box("body", f"casaco_{t}", (x0, 17.0, -3.5), (x1, 29.2, -2.2), edged(folds(blue, 2 + s), "4a6894", 1, True))
        m.box("skirtF", f"manto_aba_{t}", (min(3.4 * s, 6.4 * s), 7.0, -3.8), (max(3.4 * s, 6.4 * s), 17.4, -2.8),
              cloth_(blue, 3 + s), rot=[4, 0, 9 * s], pivot=[4 * s, 17.4, -3.3])
        m.cbox("body", f"manto_gola_{t}", (3.9 * s, 30.2, -.4), (1.6, 4.4, 5.8), edged(folds(blue_l, 5 + s), "4a6894"),
               rot=[0, 0, -12 * s])
    m.box("body", "manto_gola_nuca", (-3.8, 28.4, 1.6), (3.8, 33.0, 3.4), folds(blue_l, 8))
    m.box("body", "manto_ombros", (-6.0, 26.4, -2.6), (6.0, 29.0, 4.2), folds(blue, 6))
    m.box("capeA", "capa_capuz", (-5.0, 22.4, 3.8), (5.0, 29.0, 5.2), cloth_(blue_l, 2, (0, 1, 3, 4, 2)))
    m.box("capeA", "capa_alta", (-6.6, 16.0, 2.9), (6.6, 28.0, 4.2), cloth_(blue, 4, (0, 1, 0, 2)))
    for n, (x0, x1, y0, dz, h) in enumerate(((-8.8, -2.8, 5.0, .35, blue), (-3.0, 3.0, 4.0, 0, blue_d), (2.8, 8.8, 5.6, .45, blue))):
        m.box("capeB", f"capa_tira{n}", (x0, y0, 3.3 + dz), (x1, 18.0, 4.5 + dz), cloth_(h, 6 + 3 * n),
              rot=[-8, 0, 0], pivot=[0, 18, 4])
    for s, t in ((1, "r"), (-1, "l")):
        m.cbox(f"cape{t.upper()}", f"capa_lado_{t}", (6.8 * s, 18.0, 2.2), (1.2, 17.0, 4.2), cloth_(blue, 14 + s),
               rot=[0, -18 * s, 8 * s])
        m.cbox("capeB", f"capa_ponta_{t}", (8.6 * s, 10.0, 4.6), (3.4, 11.0, 1.1), cloth_(blue_d, 17 + s),
               rot=[0, 0, 20 * s])

    # ombreiras de cobre com franja
    for s, t in ((1, "r"), (-1, "l")):
        m.cbox("body", f"cu_ombreira_{t}", (5.6 * s, 28.8, 0), (4.6, 1.8, 6.0), copper("a8683e", 3 + s, .18, True),
               rot=[0, 0, -13 * s])
        m.cbox("body", f"cu_ombreira_topo_{t}", (5.3 * s, 30.0, 0), (3.2, 1.2, 4.6), copper("c08252", 5 + s, .1),
               rot=[0, 0, -13 * s])
        m.cbox("body", f"franja_{t}", (6.4 * s, 27.3, -.2), (3.4, 1.8, 5.8), ragged(mott("8a5a3a", seed=7 + s), (0, 1, 1, 0)),
               rot=[0, 0, -13 * s])
    # correntes no peito e molhos de chaves
    chain_run(m, "body", "peito_r", (5.6, 27.6, -3.9), (0, 23.6, -4.0), 1.2, .7, 0)
    chain_run(m, "body", "peito_l", (-5.6, 27.6, -3.9), (0, 23.6, -4.0), 1.2, .7, 2)
    m.box("body", "ch_peito_alto", (-5.0, 25.6, -4.0), (5.0, 26.7, -3.4), links(1, True))
    m.box("body", "cu_broche", (-1.1, 22.8, -4.4), (1.1, 25.0, -3.7), copper("c08252", 9, .2, False))
    m.box("body", "ch_cintura", (-4.7, 17.4, -3.1), (4.7, 18.5, -2.5), links(3, True, False))
    chain_run(m, "capeA", "costas_r", (5.6, 28.2, 5.0), (0, 24.6, 5.7), 1.2, .8, 0)
    chain_run(m, "capeA", "costas_l", (-5.6, 28.2, 5.0), (0, 24.6, 5.7), 1.2, .8, 2)

    def key(bone, name, x, top, z, ln):
        m.box(bone, f"ch_{name}_elo", (x - .5, top - ln + 3.0, z - .3), (x + .5, top + .3, z + .3), links(1))
        y = top - ln
        m.box(bone, f"cu_{name}_argola", (x - 1.0, y + 2.0, z - .4), (x + 1.0, y + 3.4, z + .4), copper("c89058", 11, .1))
        m.box(bone, f"cu_{name}_haste", (x - .4, y - 1.2, z - .35), (x + .4, y + 2.2, z + .35), copper("b87c48", 12, .1))
        m.box(bone, f"cu_{name}_dente", (x + .3, y - 1.2, z - .35), (x + 1.3, y - .2, z + .35), copper("b87c48", 13, .1))
    key("keysR", "chave_r", 3.2, 26.4, -4.5, 5.2)
    key("keysL", "chave_l", -3.2, 26.4, -4.5, 4.4)
    key("keysB", "chave_c", 4.2, 17.6, -3.5, 4.6)

    # máscara com fendas inclinadas e coroa de engrenagem
    face = pix(["........",
                "........",
                "k......k",
                "kkk..kkk",
                ".kGkkGk.",
                "........",
                "...kk...",
                "...kk...",
                "...kk...",
                "...kk...",
                "..kkkk..",
                "........"], {"k": "100a0e", "G": "7fd8ff"}, copper("b47046", 21, .05), glow="G")
    m.box("head", "cu_mascara", (-2.3, 28.4, -3.8), (2.3, 33.6, 1.4), per(copper("96593a", 22), north=face))
    m.box("head", "cu_mascara_sobrancelha", (-2.5, 32.4, -4.15), (2.5, 33.2, -3.7), copper("c4875a", 23, 0))
    m.box("head", "cu_elmo_lado_r", (2.1, 29.2, -3.4), (2.8, 33.4, 1.0), copper("a8653c", 24))
    m.box("head", "cu_elmo_lado_l", (-2.8, 29.2, -3.4), (-2.1, 33.4, 1.0), copper("a8653c", 25))
    m.box("head", "cu_coroa_aro", (-3.3, 33.1, -4.1), (3.3, 34.4, 2.0), copper("bd7a4c", 26, .28, True))
    gear = ["......gwwg......",
            "......gggg......",
            ".ww...gddg...ww.",
            ".gg..gggggg..gg.",
            "gggggggddggggggg",
            "wggwggdBBdggwggw",
            "..ggdgdBBdgdgg..",
            "..gggggddggggg..",
            "gggdgggggggdgggg",
            "wwwwwwwwwwwwwwww"]
    pal = {"g": "b07046", "d": "432418", "w": "e8b47c", "B": "8fe4ff"}
    m.box("head", "cu_coroa_frente", (-4.0, 34.0, -3.6), (4.0, 39.0, -2.4), crown(gear, pal))
    m.box("head", "cu_coroa_miolo", (-2.4, 34.3, -2.5), (2.4, 36.2, .8), copper("8c5234", 27, .3))
    m.box("head", "cu_coroa_tras", (-3.0, 34.2, .7), (3.0, 38.0, 1.6), crown(gear, {**pal, "B": "6e3f28"}))

    # braços: braçadeiras de cobre, tatuagens acesas
    for side, s, t in (("right", 1, "r"), ("left", -1, "l")):
        sh, el = m.bones[f"{side}Arm"]["pivot"], m.bones[f"{side}Forearm"]["pivot"]
        ha = m.bones[f"{side}Forearm"]["tip"]
        a, fa = f"{side}Arm", f"{side}Forearm"
        m.seg(a, f"braco_{t}", sh, el, 2.9, 3.0, tattoo(skin, 0 if s > 0 else 1), .6)
        m.seg(a, f"manto_manga_{t}", sh, vadd(sh, vadd(el, sh, -1), .5), 3.8, 4.0, ragged(folds(blue, 4 + s), (0, 3, 1, 2)), .6)
        m.seg(fa, f"antebraco_{t}", el, ha, 3.0, 3.0, tattoo(skin, 1 if s > 0 else 0), .3)
        wr = vadd(el, vadd(ha, el, -1), .58)
        m.seg(fa, f"cu_bracadeira_{t}", wr, vadd(el, vadd(ha, el, -1), .86), 3.8, 3.8, copper("a8653c", 30 + s, .15, True), .2)
        m.cbox(fa, f"punho_{t}", (ha[0], ha[1], ha[2]), (3.2, 2.8, 3.2), mott("8c5034", seed=32 + s))
        m.cbox(fa, f"dedos_{t}", (ha[0], ha[1] - .3, ha[2] - 1.8), (2.9, 2.0, .9), mott("b4734a", seed=34 + s))

    # alabarda-chave: cabo, lâmina, bico e dentes de chave em cima e embaixo
    hx, hy, hz = m.bones["rightForearm"]["tip"]
    m.bone("halberd", "rightForearm", (hx, hy, hz), tip=(hx, hy + 10, hz))
    z = hz

    def part(name, x0, x1, y0, y1, paint, d=1.2):
        m.box("halberd", name, (hx + x0, hy + y0, z - d / 2), (hx + x1, hy + y1, z + d / 2), paint)
    part("st_cabo", -.55, .55, -19.0, 16.4, mott("5c5660", .8, 40, False), 1.1)
    part("cu_virola_alta", -1.0, 1.0, 9.4, 11.0, copper("b4744a", 41), 2.0)
    part("cu_virola_baixa", -1.0, 1.0, -13.0, -11.4, copper("b4744a", 42), 2.0)
    part("cu_punho", -.85, .85, -2.0, 2.2, bands(mott("6e4630", seed=43), "3a2418", 2), 1.7)
    part("cu_soquete", -1.1, 1.1, 14.4, 17.4, copper("a8653c", 44, .3, True), 2.2)
    blade = ["...ll...", "...lll..", "..lllm..", "..llmm..", ".lllmm..", ".llmmmd.", ".llmmmd.", "llmmmmd.",
             "llmmmmd.", ".lmmmmd.", ".lmmmd..", "..lmmd..", "..mmd...", "..dmd..."]
    m.box("halberd", "st_lamina", (hx - 2.0, hy + 17.0, z - .35), (hx + 2.0, hy + 24.4, z + .35),
          cut(blade, {"l": "e0e6ea", "m": "a4aab4", "d": "676d7a"}))
    beak = ["ll....", "llll..", ".mmmm.", "..mmmm", "...mmm", "....dd"]
    m.box("halberd", "st_bico", (hx - 4.6, hy + 13.6, z - .35), (hx - .9, hy + 17.0, z + .35),
          cut(beak, {"l": "d4dae0", "m": "9298a4", "d": "676d7a"}, mirror=True))
    for tag, y0 in (("alta", 9.6), ("baixa", -18.6)):
        part(f"cu_chave_{tag}_braco", .4, 3.4, y0 + 2.6, y0 + 4.4, copper("b4744a", 45, .25))
        part(f"cu_chave_{tag}_palheta", 3.0, 5.0, y0, y0 + 7.0, copper("a8653c", 46, .3))
        part(f"cu_chave_{tag}_dente_c", 4.8, 6.6, y0 + 5.4, y0 + 7.0, copper("b4744a", 47, .2))
        part(f"cu_chave_{tag}_dente_b", 4.8, 6.6, y0, y0 + 1.6, copper("b4744a", 48, .2))
        part(f"cu_chave_{tag}_dente_m", 1.4, 3.2, y0 + .2, y0 + 1.6, copper("96593a", 49, .3))
    part("cu_ponteira", -.9, .9, -20.0, -18.6, copper("8c5234", 50, .3), 1.8)

    leg_boxes(m, mott(indigo_d, seed=51), mott("3a2a2a", seed=52), copper("8c5c3a", 53, .2), mott("34283a", seed=54),
              copper("9c6440", 55), 3.2, 4.4)
    diretor_anims(m)
    bake(m, ("skirtF", "skirtB", "capeB", "capeA", "capeR", "capeL", "keysR", "keysL", "keysB"), DG, weapon="halberd")
    sobre_parado(m)
    write(m, metals=METALS)


def crown(rows, pal):
    base = copper("a8653c", 28, .2)

    def p(f, u, v, W, H):
        if f in ("north", "south"):
            if f == "south":
                u = W - 1 - u
            ch = rows[min(len(rows) - 1, v * len(rows) // H)][min(len(rows[0]) - 1, u * len(rows[0]) // W)]
            if ch == ".":
                return None
            return (hexc(pal[ch]), True) if ch == "B" and pal["B"] == "8fe4ff" else hexc(pal[ch])
        # laterais só onde o desenho toca a borda, para os recortes não virarem caixa
        if v < H * .55:
            return None
        return base(f, u, v, W, H)
    return p


def edged_robe(h, seed):
    base = cloth_(h, seed, (1, 4, 0, 5, 2, 3))

    def p(f, u, v, W, H):
        col = base(f, u, v, W, H)
        if col is None or f in ("up", "down"):
            return col
        if H > 14 and v >= H - 11 and base(f, u, min(H - 1, v + 3), W, H) is None:
            return tone(hexc("7a4a3a"), -.1 if (u // 2) % 2 else .03)
        return col
    return p


DG = ("ch_", "st_", "cu_chave", "cu_virola", "cu_ponteira", "cu_punho", "cu_soquete", "saia", "capa", "manto")


def diretor_anims(m):
    def pose(body, rh=(10.4, 20.0, -2.8), hd=(.02, 1, 0), lh=(-8.6, 17.2, -1.4), roll=(0, 0, 1), two=None,
             pr=(1, -.4, .6), pl=(-1, -.2, .8), extra=None):
        """rh/lh = mãos (mundo); hd = direção do cabo; two = distância da mão esquerda abaixo da direita."""
        spec = merge(body, extra or {})
        r = ik(m, spec, "right", rh, pr)
        spec = merge(spec, r)
        if two is not None:
            h = hand_of(m, spec, "right")
            lh = vadd(h, norm(hd), -two)
        spec = merge(spec, ik(m, spec, "left", lh, pl))
        spec["halberd"] = A2(tuple(norm(hd)), roll)
        return spec

    def cloth(a=0, b=0, s=0, f=0, bk=0):
        return {"capeA": R(a), "capeB": R(b), "capeR": R(0, 0, s), "capeL": R(0, 0, -s), "skirtF": R(f), "skirtB": R(bk)}

    def keys_(sw=0, fw=0):
        return {"keysR": A(.012 * sw, -1, -.05 - .012 * fw), "keysL": A(.012 * sw * .8, -1, -.05 - .01 * fw),
                "keysB": A(.012 * sw, -1, -.05 - .012 * fw)}

    sq = stance(2, -3, 2, -3, 3)
    ks = []
    for i in range(9):
        a = 2 * math.pi * i / 8
        br = math.sin(a)
        ks.append((round(4.0 * i / 8, 3), pose(
            merge({"body": R(-1 - 1.3 * br, 2 * math.sin(a - 1)), "head": R(1.2 * br, 9 * math.sin(a - 1.1))}, sq,
                  cloth(-2 - 1.5 * math.sin(a - .8), -2.5 * math.sin(a - 1.6), 1 + br, br, -br),
                  keys_(5 * math.sin(a - 1.2), 3 * br)),
            (10.4, 20.0 + .35 * br, -2.8), (.02, 1, .0), (-8.6 - .2 * br, 17.2 + .5 * br, -1.4))))
    clip(m, "idle", 4.0, ks, "loop", ground=DG)
    rest = ks[0][1]

    ks = []
    for i in range(9):
        a = 2 * math.pi * i / 8
        s = math.sin(a)
        ks.append((round(1.4 * i / 8, 3), pose(
            merge({"body": R(-7 + 1.5 * math.cos(2 * a), 5 * s), "head": R(4, -4 * s)}, gait(a, 23),
                  cloth(-13 - 3 * math.cos(2 * a), -16 - 6 * math.cos(2 * a - 1), 5 + 2 * abs(s), 16 * abs(s), -14),
                  keys_(12 * math.sin(a - .8), 10 + 5 * math.cos(2 * a))),
            (10.2, 20.8 + .7 * abs(math.cos(a)), -3.4 - 1.6 * s), (.03, 1, -.12 - .06 * s),
            (-8.8, 17.4 + .4 * abs(s), -.8 - 2.8 * s))))
    clip(m, "move", 1.4, ks, "loop", ground=DG)

    brace = stance(-20, -18, 30, -36, 6)
    # windup: as duas mãos sobem a alabarda acima da coroa, cabo jogado para trás
    lift = pose(merge({"body": R(0, -6), "head": R(2, 4)}, stance(-8, -8, 12, -14, 5), cloth(-4, -3, 3, 3, -3),
                      keys_(4, -4)),
                (7.0, 26.0, -8.0), (-.1, 1, .1), two=6.0, roll=(0, 0, 1), pr=(1, -.5, .2), pl=(-1, -.5, .2))
    wind = pose(merge({"body": RP((13, -8, 0), (0, -.4, 1.0)), "head": R(-6, 6)}, brace, cloth(8, 8, 8, 10, -8),
                      keys_(-6, -10)),
                (4.0, 35.5, -3.4), (-.14, .45, .88), two=5.0, roll=(0, -1, .3), pr=(1, -.1, -.4), pl=(-1, -.1, -.4))
    top = pose(merge({"body": RP((18, -10, 0), (0, -.6, 1.5)), "head": R(-9, 8)}, brace, cloth(12, 12, 10, 13, -10),
                     keys_(-9, -14)),
               (4.0, 36.0, -2.2), (-.16, .2, .98), two=5.0, roll=(0, -1, .2), pr=(1, -.1, -.4), pl=(-1, -.1, -.4))
    clip(m, "windup", 1.1, [(0, rest), (.35, lift), (.72, wind), (.94, top), (1.1, wind)], ground=DG,
         lag={"capeB": .09, "keysR": .08, "keysL": .1, "keysB": .09})
    lunge = stance(-34, -12, 46, -50, 7)
    mid = pose(merge({"body": RP((-4, 0, 0), (0, -.8, -1.0)), "head": R(3)}, lunge, cloth(-12, -8, 8, 18, -16), keys_(2, 8)),
               (3.6, 33.0, -10.0), (-.12, .72, -.68), two=5.5, roll=(0, .7, .7), pr=(1, -.3, .3), pl=(-1, -.3, .3))
    slam = pose(merge({"body": RP((-33, 6, 0), (0, -2.2, -3.0)), "head": R(22, -5)}, lunge, cloth(-14, -11, 14, 29, -30),
                      keys_(6, 26)),
                (4.0, 16.0, -13.0), (-.08, -.46, -.88), two=5.5, roll=(0, .88, -.46), pr=(1, -.2, .6), pl=(-1, -.2, .6))
    settle = pose(merge({"body": RP((-30, 6, 0), (0, -2.2, -3.0)), "head": R(20, -5)}, lunge, cloth(-9, -7, 9, 26, -22),
                        keys_(2, 14)),
                  (4.0, 16.4, -13.0), (-.08, -.44, -.89), two=5.5, roll=(0, .89, -.44), pr=(1, -.2, .6), pl=(-1, -.2, .6))
    clip(m, "attack", .4, [(0, wind), (.13, mid), (.24, slam), (.4, settle)], ground=DG,
         lag={"capeB": .05, "keysR": .03, "keysL": .04})
    r1 = pose(merge({"body": RP((-33, 6, 0), (0, -2.4, -3.0)), "head": R(20, -5)}, lunge, cloth(-4, 4, 3, 14, -10),
                    keys_(-5, -12)),
              (4.0, 15.6, -12.8), (-.08, -.46, -.88), two=5.5, roll=(0, .88, -.46), pr=(1, -.2, .6), pl=(-1, -.2, .6))
    r2 = pose(merge({"body": R(-12, 2), "head": R(8, -2)}, stance(-14, -12, 20, -24, 5), cloth(5, 6, 4, 4, -2),
                    keys_(4, -5)),
              (10.0, 21.0, -8.0), (.02, .8, -.6), (-7.6, 17.0, -4.0), roll=(0, .6, .8))
    clip(m, "recovery", .8, [(0, settle), (.2, r1), (.52, r2), (.8, rest)], ground=DG,
         lag={"capeA": .04, "capeB": .09, "keysR": .06, "keysL": .08})
    flinch = pose(merge({"body": RP((12, 8, -5), (0, -.3, 1.2)), "head": R(-19, -10, -7)}, stance(9, -15, -4, -9, 5),
                        cloth(8, 12, 8, -8, 8), keys_(14, -12)),
                  (11.6, 21.0, -1.4), (.18, 1, .14), (-10.6, 21.0, .6))
    clip(m, "hit", .3, [(0, rest), (.08, flinch), (.3, rest)], ground=DG)

    kneel = stance(12, -98, 48, -102, 7)
    jolt = pose(merge({"body": RP((15, -5, 4), (0, 0, 1.0)), "head": R(-24, 8)}, stance(7, -12, -4, -8, 5),
                      cloth(8, 12, 8, -5, 10), keys_(-10, -16)),
                (11.6, 24.0, -3.0), (.2, 1, .25), (-11.0, 25.0, -1.0))
    # ajoelha apoiado na alabarda
    lean = pose(merge({"body": R(-14, 6, -3), "head": R(-20, -6)}, kneel, cloth(16, 24, 8, -4, -6), keys_(4, 8)),
                (8.6, 16.5, -10.0), (.04, .72, -.69), (-9.0, 9.0, -3.0))
    body_end = merge({"body": RP((-72, 6, -8), (0, -6.6, -.8)), "head": R(32, -30, 8)}, kneel,
                     cloth(20, 46, 16, -6, -8))
    keys_end = {"keysR": A(.2, -.1, -1), "keysL": A(-.2, -.1, -1), "keysB": A(.6, -.3, -.7)}
    fall = pose(body_end, (11.0, 6.0, -11.0), (.1, .26, -.96), (-10.0, 3.6, -8.0), roll=(0, .86, .5), pr=(1, .6, .3),
                pl=(-1, .6, .3), extra=keys_end)
    end_d = pose(body_end, (11.0, 2.2, -11.0), (.1, .0, -1), (-10.0, 2.2, -8.4), roll=(0, 1, 0), pr=(1, .7, .3),
                 pl=(-1, .7, .3), extra=keys_end)
    tip_ = pose(merge({"body": RP((-45, 6, -6), (0, -3.8, -.8)), "head": R(4, -20)}, kneel, cloth(14, 34, 12, -5, -7),
                      keys_(2, 18)),
                (10.0, 11.0, -11.5), (.08, .45, -.89), (-9.6, 6.0, -5.0), roll=(0, .89, .45), extra={})
    clip(m, "death", 1.2, [(0, rest), (.2, jolt), (.55, lean), (.76, tip_), (.95, fall), (1.2, end_d)], "hold", ground=DG)


BUILDERS = {"carcereiro_corrente": corrente, "carcereiro_escudo": escudo, "carcereiro_diretor": diretor}

if __name__ == "__main__":
    for name in (sys.argv[1:] or BUILDERS):
        BUILDERS[name]()
