#!/usr/bin/env python3
"""Bandidos do Overworld: bandido_raso, bandido_arqueiro e o chefe capitao_bandido.

Alvo: docs/concept/ref_raw/enemy_bandit_{grunt,archer,captain}_1.webp.
2 px por unidade, atlas 256, determinístico. Rodar: /usr/bin/python3 art/blockbench/build_bandidos.py [id ...]
"""
import json
import math
import os
import sys

sys.dont_write_bytecode = True
import bandidos_kit as K
import build_dis_desbotados as D
from bandidos_kit import add, arm_pose, bake, body_pose, gait, ground, held, rot, settle, sub, track, unit
from build_dis_desbotados import cut, folds, hexc, mail, mott, mt, mv, per, pix, ragged, rnd, shade, tone

METALS = ("fe_",)


# ================================================================ materiais
def leather(h, seed=0, stitch=None):
    """couro gasto: manchas, arranhões claros e costura na borda."""
    c = hexc(h)

    def p(f, u, v, W, H):
        k = K.FACES.index(f)
        r = rnd(u // 2, v // 2, seed, k)
        col = tone(c, -.2 if r < .14 else -.09 if r < .34 else .1 if r > .86 else 0)
        if rnd((u + v) // 3, (u - v) // 7, seed + 5, k) < .06:
            col = tone(col, .2)
        if stitch and f not in ("up", "down") and W > 5 and H > 5 and (u in (1, W - 2) or v == H - 2) and (u + v) % 3 == 0:
            return hexc(stitch)
        return shade(col, f, u, v, W, H, True)
    return p


def patch(base, rect, h, seed=0, thread="c9ab78"):
    """remendo quadrado com pontos, só nas faces norte/sul. rect = (u0, v0, w, h) em fração."""
    inner = leather(h, seed)

    def p(f, u, v, W, H):
        if f in ("north", "south"):
            u0, v0 = int(rect[0] * W), int(rect[1] * H)
            w, hh = max(3, round(rect[2] * W)), max(3, round(rect[3] * H))
            if u0 <= u < u0 + w and v0 <= v < v0 + hh:
                edge = u in (u0, u0 + w - 1) or v in (v0, v0 + hh - 1)
                if edge:
                    return hexc(thread) if (u + v) % 2 == 0 else tone(hexc(h), -.35)
                return inner(f, u, v, W, H)
        return base(f, u, v, W, H)
    return p


def hair(h="5c3820", seed=0):
    """mechas: faixas verticais de 2 px em três tons."""
    c = hexc(h)

    def p(f, u, v, W, H):
        k = K.FACES.index(f)
        r = rnd(u // 2, (v + (u // 2) % 3) // 3, seed, k)
        col = tone(c, -.28 if r < .22 else -.1 if r < .45 else .2 if r > .84 else .05 if r > .7 else 0)
        if f == "up":
            return tone(col, .08)
        return tone(col, -.3) if f == "down" else col
    return p


def wraps(h="c2ab84", seed=0):
    """ataduras enroladas em diagonal."""
    c = hexc(h)

    def p(f, u, v, W, H):
        k = (v * 2 + u + seed) % 7
        col = tone(c, -.4) if k == 0 else tone(c, -.14) if k == 1 else tone(c, .1) if k == 3 else c
        if rnd(u // 2, v // 2, seed, K.FACES.index(f)) < .16:
            col = tone(col, -.18)
        return shade(col, f, u, v, W, H, False)
    return p


def rope(h="b3925a"):
    c = hexc(h)

    def p(f, u, v, W, H):
        k = (u + v) % 4
        col = tone(c, .2) if k == 0 else tone(c, -.45) if k == 2 else c
        return shade(col, f, u, v, W, H, False)
    return p


def steel(h="8f8e92", seed=0, rust=.14, rivets=True, rim=True):
    """chapa batida: borda clara em cima, escura embaixo, rebites nos cantos e ferrugem."""
    c = hexc(h)

    def p(f, u, v, W, H):
        k = K.FACES.index(f)
        r = rnd(u // 2, v // 2, seed, k)
        col = tone(c, -.13 if r < .22 else .1 if r > .85 else 0)
        if rnd(u // 3, v // 4, seed + 9, k) < .6 * rust * (.3 + 1.4 * v / max(1, H)):
            col = tone(hexc("70493a"), -.14 if r < .5 else .02)
        if rnd((u - v) // 2, (u + v) // 6, seed + 3, k) < .05:
            col = tone(col, .18)
        if rim and f not in ("down",) and W > 3 and H > 3:
            if v == 0 or (u == 0 and f != "up"):
                col = tone(col, .3)
            elif v == H - 1 or u == W - 1:
                col = tone(col, -.38)
        if rivets and W >= 7 and H >= 6:
            for a, b in ((1, 1), (W - 3, 1), (1, H - 3), (W - 3, H - 3)):
                if 0 <= u - a < 2 and 0 <= v - b < 2:
                    return tone(c, .5) if (u - a, v - b) == (0, 0) else tone(c, -.35) if (u - a, v - b) == (1, 1) else tone(c, .15)
        if f == "up":
            return tone(col, .12)
        if f == "down":
            return tone(col, -.35)
        return col
    return p


def cloth(h, seed=0, depth=(0, 3, 1, 5, 2, 0, 4, 1, 6, 2), k=1.0):
    """pano com dobras e barra rasgada."""
    return ragged(folds(h, seed, k), depth, seed)


def flat(h):
    c = hexc(h)
    return lambda f, u, v, W, H: c


def studs(base, h="c8c4c0", step=4):
    """placas rebitadas (grevas)."""
    c = hexc(h)

    def p(f, u, v, W, H):
        if f not in ("up", "down") and u % step == 1 and v % step == 1:
            return c
        if f not in ("up", "down") and u % step == 2 and v % step == 2:
            return tone(c, -.55)
        return base(f, u, v, W, H)
    return p


# ================================================================ humanoide: parâmetros, pose, clipes
def rest_q(m, wa, we):
    q = dict(root_r=[0, 0, 0], root_p=[0, 0, 0], body_r=[0, 0, 0], body_p=[0, 0, 0], head_r=[0, 0, 0],
             cape=0.0, wa=list(wa), we=list(we), two=0.0, drop=0.0)
    for k, side in (("r", "right"), ("l", "left")):
        L = m.limbs[side]
        q.update({f"{k}f": [0, 0, 0], f"{k}fp": 0.0, f"{k}fy": 0.0, f"{k}knee": list(L["pl"]),
                  f"{k}h": list(L["ha"]), f"{k}p": list(L["pa"])})
    return q


def drape_cloth(m, pose, q):
    """abas da frente/de trás acompanham as coxas; a capa compensa o tronco inclinado."""
    fwd = []
    for side in ("right", "left"):
        M = m.world(pose)[f"{side}Leg"][0]
        L = m.limbs[side]
        d = mv(M, sub(L["kn"], L["hp"]))
        d0 = sub(L["kn"], L["hp"])
        fwd.append(math.degrees(math.atan2(-d[2], -d[1]) - math.atan2(-d0[2], -d0[1])))
    bx = q["body_r"][0]
    if "skirtF" in m.bones:
        pose["skirtF"] = {"r": [max(0.0, min(75, max(fwd) - bx)), 0, 0]}
        pose["skirtB"] = {"r": [min(0.0, max(-75, min(fwd) - bx)), 0, 0]}
    if "cape" in m.bones:
        pose["cape"] = {"r": [q["cape"] - max(0.0, bx), 0, 0]}


def raise_weapon(m, pose, prev, bone, weapon_pick):
    """arma que entraria no chão gira na mão até apoiar."""
    base = list(pose.get(bone, {}).get("r", (0, 0, 0)))
    if K.low_of(m, pose, weapon_pick) >= -.05:
        return
    for step in range(1, 40):
        for axis, sign in ((0, 1), (0, -1), (2, 1), (2, -1)):
            r = list(base)
            r[axis] += sign * 3 * step
            pose[bone]["r"] = r
            if K.low_of(m, pose, weapon_pick) >= -.05:
                return
    pose[bone]["r"] = base


CLOTH = ("cape", "skirt", "tab")


def is_cloth(c):
    return c["bone"].startswith(CLOTH)


def humanoid_clips(m, p, qfns):
    """qfns: {nome: (duração, loop, fn(t)->q)}. p: dict(weapon, axis, edge, pick, extra, drop)."""
    wpick = p["pick"]

    def posefn(dead):
        def build(q, prev):
            pose = body_pose(m, q, prev)
            arm_pose(m, pose, prev, "right", q["rh"], q["rp"])
            rM = K.euler([v for v in pose["rightArm"]["r"]])
            fore_r = K.mmul(rM, K.euler(pose["rightForearm"]["r"]))
            if p["weapon"] and m.bones[p["weapon"]]["parent"] == "rightForearm":
                held(m, pose, prev, p["weapon"], fore_r, p["axis"], p["edge"], q["wa"], q["we"])
            lh = q["lh"]
            if q["two"] > 0:  # mão esquerda no cabo, logo atrás da direita
                grip = add(q["rh"], unit(q["wa"]), -p["grip"])
                lh = K.lerp(q["lh"], grip, q["two"])
            arm_pose(m, pose, prev, "left", lh, q["lp"])
            lM = K.mmul(K.euler(pose["leftArm"]["r"]), K.euler(pose["leftForearm"]["r"]))
            if p.get("extra"):
                p["extra"](m, pose, prev, q, fore_r, lM)
            drape_cloth(m, pose, q)
            if dead:
                if abs(q["root_r"][0]) > 60:  # deitado: as abas assentam no corpo em vez de espetar para cima
                    for bone in ("skirtF", "skirtB"):
                        pose[bone] = {"r": [0, 0, 0]}
                ground(m, pose, lambda c: not is_cloth(c) and not wpick(c))
                if q["drop"] > 0 and p.get("drop"):
                    p["drop"](m, pose, prev, q)
                for bone in m.bones:
                    if bone.startswith(CLOTH):
                        settle(m, pose, bone)
            elif p["weapon"] and m.bones[p["weapon"]]["parent"] == "rightForearm":
                raise_weapon(m, pose, prev, p["weapon"], wpick)
            return pose
        return build

    antes = {n: n.replace("attack", "windup", 1) if n.startswith("attack") else n.replace("recovery", "attack", 1) for n in qfns
             if n.startswith(("attack", "recovery"))}
    for name, (length, loop, fn) in qfns.items():
        bake(m, name, length, loop, fn, posefn(name == "death"), antes.get(name))


def drop_to(bone, pivot_w, axis_w, edge_w, rest_axis, rest_edge, lowpick):
    """a arma sai da mão e deita no chão (q['drop'] de 0 a 1)."""
    def fn(m, pose, prev, q):
        k = q["drop"]
        M, t = m.world(pose)[bone]
        piv = m.bones[bone]["pivot"]
        held_p = K.xform((M, t), piv)
        a0, e0 = mv(M, rest_axis), mv(M, rest_edge)
        a = unit(K.lerp(a0, unit(axis_w), k))
        e = unit(K.lerp(e0, unit(edge_w), k))
        R = K.orient(rest_axis, rest_edge, a, e)
        P = K.lerp(held_p, pivot_w, k)
        K.place(m, pose, prev, bone, R, P)
        low = K.low_of(m, pose, lowpick)
        if low < 0 or k >= 1:
            P = [P[0], P[1] - low, P[2]]
            K.place(m, pose, prev, bone, R, P)
    return fn


def idle_q(base, length, amp=1.0, extra=None):
    def fn(t):
        a = 2 * math.pi * t / length
        br, s = (1 - math.cos(a)) / 2, math.sin(a)
        q = dict(base)
        q["body_p"] = [0, -.35 * br * amp, 0]
        q["body_r"] = [-1.6 * br * amp, 1.4 * s * amp, 0]
        q["head_r"] = [1.2 * br, 4.0 * s * amp, 0]
        q["rh"] = add(base["rh"], [.25 * br, .2 * br, -.2 * s])
        q["lh"] = add(base["lh"], [-.3 * br, .25 * br, .2 * s])
        q["cape"] = -2.5 * br
        if extra:
            extra(q, a)
        return q
    return fn


def move_q(base, length, stride, lift, duty, crouch, lean, over):
    def fn(t):
        u = (t / length) % 1.0
        a = 2 * math.pi * u
        q = dict(base)
        for k, off, side in (("r", 0.0, 1), ("l", .5, -1)):
            z, y, pitch = gait(u + off, stride, lift, duty)
            q[f"{k}f"] = [0, y, z]
            q[f"{k}fp"] = pitch
        q["body_p"] = [0, -crouch - .45 * math.cos(2 * a - 2 * math.pi * duty), 0]
        q["body_r"] = [-lean + 1.5 * math.cos(2 * a), 6 * math.cos(a), 0]
        q["head_r"] = [lean * .8, -5 * math.cos(a), 0]
        q["cape"] = -20 - 6 * math.sin(2 * a)
        over(q, a)
        return q
    return fn


# ================================================================ 1. RASO
SKIN = "d09c76"
HAIR = "6c4429"


def legs_common(m, pants, boot, cuff, w=3.8, patches=True):
    for side, s, t in (("right", 1, "r"), ("left", -1, "l")):
        L = m.limbs[side]
        hp, kn, an = L["hp"], L["kn"], L["an"]
        thigh = leather(pants, 11 + s)
        if patches:
            thigh = patch(thigh, (.2, .45, .6, .35), "a07a52" if s > 0 else "8c765c", 3)
        m.seg(f"{side}Leg", f"coxa_{t}", hp, kn, w, w + .2, thigh, .55)
        m.seg(f"{side}Shin", f"canela_{t}", kn, an, w - .25, w - .1, leather(pants, 21 + s), .4)
        x, z = an[0], an[2]
        m.cbox(f"{side}Shin", f"joelho_{t}", (kn[0], kn[1] - .2, kn[2] - .55), (w - .6, 2.2, w - 1.4),
               leather("4e3a2a", 31 + s, "a89068"), rot=[0, 0, 7 * s])
        m.box(f"{side}Shin", f"bota_cano_{t}", (x - w / 2 - .15, 1.8, z - w / 2 - .05), (x + w / 2 + .15, 5.6, z + w / 2 + .2), boot)
        m.box(f"{side}Shin", f"bota_dobra_{t}", (x - w / 2 - .4, 5.0, z - w / 2 - .3), (x + w / 2 + .4, 6.3, z + w / 2 + .45), cuff)
        m.box(f"{side}Shin", f"bota_tira_{t}", (x - w / 2 - .3, 3.0, z - w / 2 - .2), (x + w / 2 + .3, 3.8, z + w / 2 + .35),
              leather("2e1d14", 41))
        m.box(f"{side}Foot", f"pe_{t}", (x - w / 2 - .3, 0, z - 2.6), (x + w / 2 + .3, 2.4, z + 2.3), boot)
        m.box(f"{side}Foot", f"bico_{t}", (x - w / 2, 0, z - 3.7), (x + w / 2, 1.7, z - 2.4), boot)
        m.box(f"{side}Foot", f"sola_{t}", (x - w / 2 - .45, 0, z - 3.0), (x + w / 2 + .45, .7, z + 2.5), leather("24160f", 43))


def raso_model():
    m = K.Rig("bandido_raso")
    m.skeleton((2.2, 14.0, 0), (2.7, 8.0, -1.1), (3.0, 2.0, .2), (0, 22.8, 0), (5.4, 21.6, 0), (6.9, 17.3, .5), (7.5, 13.2, -.8))
    m.bone("skirtF", "body", (0, 15.0, -2.5))
    m.bone("skirtB", "body", (0, 15.0, 2.5))
    m.bone("cape", "body", (0, 22.6, 2.8))
    hand = m.limbs["right"]["ha"]
    m.bone("axe", "rightForearm", hand)

    skin = mott(SKIN, .55, 4)
    dark = "3b2a1f"
    # ---- tronco
    m.box("body", "quadril", (-3.9, 13.2, -2.25), (3.9, 16.0, 2.25), leather("4a3424", 1))
    m.box("body", "tronco", (-4.0, 15.4, -2.3), (4.0, 22.8, 2.3), folds("6a4b34", 1))
    for s, t in ((1, "r"), (-1, "l")):
        x0, x1 = sorted((.45 * s, 4.3 * s))
        vest = leather("96593a", 3 + s, "c9a672")
        if s > 0:
            vest = patch(vest, (.15, .08, .65, .38), "8a7a70", 9, "e2c690")
        m.box("body", f"colete_{t}", (x0, 15.6, -2.85), (x1, 22.3, -2.1), vest)
        m.box("body", f"colete_lado_{t}", (min(3.7 * s, 4.4 * s), 15.6, -2.3), (max(3.7 * s, 4.4 * s), 21.4, 2.5),
              leather("764a30", 6 + s))
        m.cbox("body", f"lapela_{t}", (1.9 * s, 21.2, -2.9), (1.3, 3.4, .5), leather("ac7448", 8), rot=[0, 0, -24 * s])
    m.box("body", "camisa", (-.6, 16.0, -2.5), (.6, 21.5, -2.2), flat("2a1c14"))
    m.cbox("body", "talabarte", (0, 19.0, -3.05), (.95, 9.4, .35), leather("5a3822", 12, "a88a5c"), rot=[0, 0, -42])
    m.cbox("body", "talabarte_costas", (0, 19.0, 2.85), (.95, 9.4, .35), leather("5a3822", 13), rot=[0, 0, 42])
    m.cbox("body", "fe_fivela", (1.5, 20.6, -3.3), (1.4, 1.3, .35), steel("a39c8c", 14, .2, False))
    m.box("body", "costas", (-4.25, 15.8, 2.1), (4.25, 22.4, 2.7), leather("76502f", 15, "a88a5c"))
    # corda na cintura
    m.box("body", "corda", (-4.55, 14.9, -3.0), (4.55, 16.1, 3.0), rope())
    m.cbox("body", "corda_volta", (0, 15.9, -3.1), (8.8, .8, .4), rope("a58450"), rot=[0, 0, 5])
    m.cbox("body", "corda_no", (-.4, 15.4, -3.45), (1.8, 1.7, .9), rope("c4a468"), rot=[0, 0, 40])
    m.cbox("body", "corda_ponta_a", (-1.2, 13.2, -3.4), (.75, 3.6, .6), rope(), rot=[6, 0, -12])
    m.cbox("body", "corda_ponta_b", (.45, 13.6, -3.45), (.75, 3.0, .6), rope("a58450"), rot=[6, 0, 10])
    m.box("body", "bolsa_tras", (1.2, 13.0, 2.6), (4.0, 15.6, 3.9), leather("6b4a2e", 17, "c9a672"))
    m.box("body", "bolsa_aba", (1.1, 14.6, 2.7), (4.1, 15.9, 4.1), leather("52361f", 18))
    m.box("body", "bolsa_lado", (-5.2, 13.2, -.6), (-4.0, 15.6, 1.8), leather("4e3320", 19, "a88a5c"))
    # abas rasgadas
    for n, (x0, x1, y0, h) in enumerate(((-4.3, -1.9, 9.4, "644530"), (-2.0, .1, 10.6, "523927"), (1.4, 4.3, 9.0, "6c4c34"))):
        m.box("skirtF", f"aba_f{n}", (x0, y0, -2.95), (x1, 15.2, -2.35), cloth(h, n, (0, 2, 1, 3, 0, 1)))
    m.box("skirtB", "aba_b", (-4.3, 9.6, 2.25), (4.3, 15.2, 2.85), cloth("63452e", 5))
    for s, t in ((1, "r"), (-1, "l")):
        m.box("body", f"aba_lado_{t}", (min(3.9 * s, 4.6 * s), 11.2, -2.0), (max(3.9 * s, 4.6 * s), 15.4, 2.0), cloth("573d2a", 7 + s))
    # manto curto rasgado nas costas
    m.box("cape", "manto_alto", (-4.8, 19.2, 2.75), (4.8, 23.0, 3.55), folds("6d5038", 3))
    m.cbox("cape", "manto_dobra_r", (2.0, 20.4, 3.6), (4.6, 1.1, .5), folds("82624a", 1), rot=[0, 0, 24])
    m.cbox("cape", "manto_dobra_l", (-2.0, 20.4, 3.6), (4.6, 1.1, .5), folds("82624a", 2), rot=[0, 0, -24])
    m.cbox("cape", "manto_dobra_v", (0, 18.6, 3.75), (1.3, 2.6, .4), folds("4a3525", 3), rot=[0, 0, 45])
    m.box("cape", "manto_meio", (-4.6, 14.8, 3.05), (4.6, 19.6, 3.75), cloth("664a33", 4, (0, 1, 0, 2, 1)))
    for n, (x0, x1, y0, dz) in enumerate(((-5.0, -2.2, 11.6, .1), (-2.3, .9, 12.8, 0), (.8, 2.9, 10.8, .15), (2.8, 5.0, 13.0, .05))):
        m.box("cape", f"manto_tira{n}", (x0, y0, 3.2 + dz), (x1, 16.2, 3.75 + dz), cloth("5a402d", 6 + n, (0, 3, 1, 4, 2)))

    # ---- cabeça
    face = pix(["HHHHHHHHHHHHHHHH",
                "HHHHHHHHHHHHHHHH",
                "HHHHhHHHHHHhHHHH",
                "HHssHssssshsssHH",
                "HssssssssssssssH",
                "HsBBBssssssBBBsH",
                "HsssBBBssBBBsssH",
                "HsWWWKsBBsKWWWsH",
                "HsWWKKssssKKWWsH",
                "HsSSSSsssSSSSSsH",
                "HsssssSsssSssssH",
                "sssssSSSSSssssss",
                "ssssssssssssssss",
                "ssssssssssssssss",
                "ssssssssssssssss"],
               {"H": "4e2e1b", "h": "6e4628", "s": SKIN, "S": "a87452", "B": "2c190e", "W": "fbf6ee", "K": "241410"}, skin)
    side_face = pix(["HHHHHHHH", "HHHHHHHH", "HHHHHHHH", "HHHHHHss", "HHHHHsss", "HHHHssSs", "HHHHssSs", "HHHHssss",
                     "HHHsssss", "HHssssss"], {"H": "4e2e1b", "s": SKIN, "S": "a87452"}, skin)
    m.box("head", "cranio", (-3.9, 22.8, -3.7), (3.9, 30.4, 3.6), per(skin, north=face, east=side_face, west=side_face,
                                                                   south=hair(HAIR, 2), up=hair(HAIR, 3)))
    m.box("head", "cabelo_topo", (-4.25, 29.4, -3.5), (4.25, 31.3, 4.1), hair(HAIR, 4))
    m.box("head", "cabelo_coroa", (-3.0, 30.9, -2.6), (2.6, 32.1, 3.0), hair("68422a", 5))
    m.box("head", "cabelo_nuca", (-4.15, 24.2, 3.2), (4.15, 29.8, 4.35), hair(HAIR, 6))
    m.box("head", "cabelo_nuca_baixo", (-3.0, 23.2, 3.3), (2.6, 25.0, 4.1), hair("4c2e1a", 7))
    for s, t in ((1, "r"), (-1, "l")):
        m.box("head", f"cabelo_lado_{t}", (min(3.6 * s, 4.35 * s), 27.2, -2.2), (max(3.6 * s, 4.35 * s), 30.0, 3.6), hair(HAIR, 8 + s))
        m.box("head", f"costeleta_{t}", (min(3.6 * s, 4.3 * s), 25.4, .4), (max(3.6 * s, 4.3 * s), 27.6, 3.4), hair("533319", 10 + s))
        m.box("head", f"orelha_{t}", (min(3.8 * s, 4.45 * s), 25.6, -1.3), (max(3.8 * s, 4.45 * s), 27.3, .2), mott("b47e5a", .5, 9))
    tufts = [(-3.2, 29.6, -3.9, 2.2, 1.9, 1.2, 0, 0, 24), (-1.2, 30.1, -4.05, 2.0, 2.0, 1.1, 0, 0, -18),
             (1.0, 29.8, -3.95, 2.3, 1.7, 1.2, 0, 0, 30), (3.0, 29.3, -3.8, 1.8, 2.3, 1.1, 0, 0, -26),
             (.1, 29.0, -3.95, 1.0, 1.6, .7, 0, 0, 34), (-3.9, 31.0, -1.0, 1.7, 1.7, 1.8, 20, 30, 38),
             (-1.4, 31.9, -1.4, 1.8, 1.6, 1.7, -24, 40, 18), (1.7, 31.8, .2, 1.9, 1.6, 1.8, 15, 20, -32),
             (3.9, 30.8, 1.2, 1.6, 1.7, 1.9, 30, 10, -40), (.2, 31.6, 2.6, 2.0, 1.5, 1.6, 36, 30, 8),
             (-2.9, 30.4, 3.8, 1.7, 1.8, 1.4, 34, 0, 30), (2.6, 29.8, 4.1, 1.7, 1.8, 1.3, 28, 0, -28),
             (-4.3, 28.6, 2.2, 1.0, 1.8, 1.8, 24, 0, 20), (4.35, 28.2, .2, 1.0, 1.9, 1.7, -20, 0, -18),
             (-1.6, 23.6, 4.0, 1.5, 1.9, .9, 0, 0, 22), (1.4, 23.9, 4.1, 1.6, 1.8, .9, 0, 0, -30)]
    for i, (x, y, z, w, h, d, rx, ry, rz) in enumerate(tufts):
        m.cbox("head", f"mecha{i}", (x, y, z), (w, h, d), hair(("5e3a22", "6e4628", "4e2e1b")[i % 3], 20 + i), rot=[rx, ry, rz])
    # lenço no rosto
    red = folds("93302c", 1, .9)
    m.box("head", "lenco", (-4.2, 22.6, -4.35), (4.2, 25.7, 4.05), per(red, north=leather("96302b", 2)))
    m.cbox("head", "lenco_nariz", (0, 25.55, -4.3), (2.6, 1.3, .7), leather("a23a32", 3), rot=[0, 0, 0])
    m.cbox("head", "lenco_prega_r", (1.9, 24.0, -4.5), (3.6, .9, .4), folds("76221f", 2), rot=[0, 0, 15])
    m.cbox("head", "lenco_prega_l", (-1.9, 23.6, -4.5), (3.6, .9, .4), folds("76221f", 3), rot=[0, 0, -18])
    m.cbox("head", "lenco_no", (0, 24.6, 4.35), (2.4, 1.7, .9), folds("7c2624", 4), rot=[0, 0, 8])
    m.box("body", "lenco_gola", (-4.4, 21.3, -3.7), (4.4, 23.3, 3.2), folds("8a2a28", 5))
    m.box("body", "lenco_peito", (-3.2, 19.9, -3.95), (2.4, 21.6, -3.0), cloth("93302c", 2, (0, 1, 0, 2), .8))
    m.cbox("body", "lenco_bico", (-.7, 19.2, -3.6), (2.4, 2.4, .6), folds("84272a", 1), rot=[0, 0, 45])
    m.cbox("body", "lenco_cauda", (-2.7, 18.2, -3.5), (1.9, 4.6, .6), cloth("7c2523", 3, (0, 2, 1)), rot=[4, 0, -9])

    # ---- braços
    for side, s, t in (("right", 1, "r"), ("left", -1, "l")):
        L = m.limbs[side]
        sh, el, ha = L["sh"], L["el"], L["ha"]
        a, fa = f"{side}Arm", f"{side}Forearm"
        m.seg(a, f"braco_{t}", sh, el, 3.0, 3.1, skin, .5)
        m.seg(a, f"manga_{t}", sh, add(sh, sub(el, sh), .62), 3.55, 3.7, cloth("6e503a", 4 + s, (0, 2, 1, 1, 3)), .9)
        m.seg(fa, f"antebraco_{t}", el, ha, 2.9, 3.0, skin, .3)
        m.seg(fa, f"atadura_{t}", add(el, sub(ha, el), .12), add(el, sub(ha, el), .76), 3.45, 3.55, wraps("c6b08a", 1 + s), .1)
        m.seg(fa, f"atadura_tira_{t}", add(el, sub(ha, el), .5), add(el, sub(ha, el), .66), 3.75, 3.85, wraps("a8926e", 4), .1)
        m.cbox(fa, f"punho_{t}", (ha[0], ha[1] - .2, ha[2]), (3.2, 2.9, 3.2), mott(SKIN, .6, 30 + s))
        m.cbox(fa, f"dedos_{t}", (ha[0], ha[1] - .5, ha[2] - 1.75), (3.0, 1.9, .7), mott("b07a56", .8, 32 + s))
    # ombreira de ferro (ombro esquerdo) e pano rasgado (direito)
    sx, sy, sz = m.limbs["left"]["sh"]
    m.cbox("leftArm", "fe_ombreira_topo", (sx - .7, sy + 2.2, sz), (5.4, 2.4, 5.6), steel("9a989c", 41, .2), rot=[0, 0, 17])
    m.cbox("leftArm", "fe_ombreira_aba", (sx - 2.1, sy + .1, sz), (2.8, 3.2, 6.0), steel("86848a", 42, .24), rot=[0, 0, -8])
    m.cbox("leftArm", "fe_ombreira_friso", (sx - 2.6, sy - 1.6, sz), (2.3, 1.1, 6.3), steel("6c6a70", 43, .3, False), rot=[0, 0, -8])
    m.cbox("leftArm", "fe_ombreira_crista", (sx - .3, sy + 3.5, sz), (3.6, .9, 3.6), steel("b0aeb0", 44, .1, False), rot=[0, 0, 17])
    sx, sy, sz = m.limbs["right"]["sh"]
    m.cbox("rightArm", "ombro_pano", (sx + .25, sy + 1.2, sz), (3.9, 2.0, 4.4), folds("6d503a", 9), rot=[0, 0, -14])
    m.cbox("rightArm", "ombro_retalho", (sx + 1.5, sy - .2, sz), (1.2, 2.6, 4.7), cloth("7a5a42", 11, (0, 2, 1)), rot=[0, 0, -6])

    legs_common(m, "5a422e", leather("71492e", 51, "b89a6c"), leather("8e6640", 52, "ccae7a"))

    # ---- machadinha (eixo: para a frente e para baixo na guarda)
    W_ROT = [-34, -6, 0]
    hx, hy, hz = hand

    def axe(name, x0, x1, y0, y1, z0, z1, paint):
        m.box("axe", name, (hx + x0, hy + y0, hz + z0), (hx + x1, hy + y1, hz + z1), paint, rot=W_ROT, pivot=hand)

    axe("cabo", -.45, .45, -.55, .55, -9.6, 2.4, leather("8a5c34", 61))
    axe("cabo_punho", -.6, .6, -.7, .7, -1.6, 1.4, wraps("5a3c26", 3))
    axe("cabo_pomo", -.65, .65, -.75, .75, 2.2, 3.2, leather("4a2e1c", 62))
    axe("fe_olho", -.8, .8, -.9, 1.1, -9.9, -7.0, steel("66646a", 63, .3, False))
    blade = cut_side(["..mmmm..", "..mmmm..", "..mmmm..", "..mmmmm.", ".mmmmmmm", "lmmmmmmm", "llmmmmml", ".lllllll", "...llll."],
                     {"l": "d8dce0", "m": "8d9098"})
    axe("fe_lamina", -.3, .3, -5.4, -.8, -11.2, -6.4, blade)
    axe("fe_lamina_corpo", -.5, .5, -1.9, -.7, -9.7, -7.4, steel("80828a", 64, .25, False))
    axe("fe_cunha", -.55, .55, 1.0, 2.0, -9.4, -7.6, steel("74727a", 65, .3, False))
    a = mv(rot(*W_ROT), (0, 0, -1))
    e = mv(rot(*W_ROT), (0, -1, 0))
    return m, a, e


def cut_side(rows, pal):
    """placa fina no plano YZ recortada por mapa (faces east/west; linha 0 junto do cabo)."""
    def p(f, u, v, W, H):
        if f not in ("east", "west"):
            return None
        if f == "west":
            u = W - 1 - u
        row = rows[min(len(rows) - 1, v * len(rows) // H)]
        ch = row[min(len(row) - 1, u * len(row) // W)]
        return None if ch == "." else hexc(pal[ch])
    return p


def raso():
    m, axis, edge = raso_model()
    base = rest_q(m, axis, edge)
    pick = lambda c: c["bone"] == "axe"
    params = dict(weapon="axe", axis=axis, edge=edge, pick=pick, grip=3.0,
                  drop=drop_to("axe", (12.8, .9, 16.0), (.2, 0, -.98), (.98, 0, .2), axis, edge, pick))

    def K_(**kw):
        return kw

    guard = K_()
    # preparo: machado bem atrás e acima da cabeça, tronco torcido, mão livre à frente
    ready = K_(body_r=[5, -34, -4], body_p=[0, -1.3, .9], head_r=[-4, 30, 3], rf=[1.0, 0, 3.4], lf=[-.6, 0, -3.0],
               rfy=-22.0, rh=[9.0, 27.6, 3.6], rp=[1.0, -.2, .15], wa=[.3, .55, .78], we=[.1, .78, -.62],
               lh=[-4.8, 20.2, -9.0], lp=[-1, -.5, .2], cape=-8.0)
    ready["lf"] = [-.6, 0, -4.6]
    deeper = K_(**{**ready, "body_r": [8, -40, -5], "rh": [9.2, 28.2, 4.2], "body_p": [0, -1.7, 1.1],
                   "head_r": [-6, 35, 3], "wa": [.3, .4, .87]})
    lift = K_(body_r=[2, -14, -2], body_p=[0, -.7, .3], rh=[10.2, 21.5, -3.0], rp=[1, -.4, .5], wa=[.3, .75, -.55],
              we=[0, -.55, -.75], lh=[-5.6, 17.0, -5.0])
    windup = lambda t: track(base, [(0, guard), (.2, lift), (.46, ready), (.7, deeper)], t, 1.6)

    strike = K_(body_r=[-10, -4, 0], body_p=[0, -1.8, -1.0], head_r=[6, 4, 0], rf=[1.0, 0, 3.4], lf=[-.6, 0, -4.6],
                rfy=-18.0, rh=[7.6, 26.0, -6.4], rp=[1, .1, .2], wa=[0, .8, -.6], we=[0, -.6, -.8], lh=[-8.0, 19.0, -4.0])
    impact = K_(body_r=[-24, 24, 3], body_p=[0, -2.4, -2.4], head_r=[16, -20, -2], rf=[1.0, 0, 3.4], lf=[-.6, 0, -4.6],
                rfy=-14.0, rh=[2.4, 17.6, -9.6], rp=[1, -.3, .2], wa=[-.28, -.34, -.9], we=[0, -.93, .36],
                lh=[-9.0, 18.0, -1.0], lp=[-1, -.3, .6], cape=-24.0)
    follow = K_(**{**impact, "body_r": [-28, 28, 4], "rh": [6.0, 15.2, -9.6], "wa": [-.02, -.45, -.89],
                   "we": [0, -.89, .45], "body_p": [0, -2.8, -2.4], "cape": -14.0})
    attack = lambda t: track(base, [(0, deeper), (1 / 24, strike, "in"), (2 / 24, impact, "lin"), (.25, follow, "out")], t)

    heavy = K_(**{**follow, "body_p": [0, -3.0, -2.3], "body_r": [-30, 32, 4]})
    back = K_(body_r=[-9, 10, 1], body_p=[0, -1.0, -.7], head_r=[5, -8, 0], rf=[.5, 0, 1.5], lf=[-.3, 0, -2.0],
              rh=[6.4, 14.6, -5.4], rp=[1, -.3, .6], wa=[.05, -.45, -.89], we=[0, -.89, .45], lh=[-7.8, 14.5, -.5])
    recovery = lambda t: track(base, [(0, follow), (.2, heavy), (.4, back), (.6, guard)], t, 1.2)

    flinch = K_(body_r=[13, 10, -5], body_p=[0, -.9, 1.4], head_r=[16, -12, -8], rh=[8.8, 16.0, 1.6], lh=[-9.0, 17.6, -2.6],
                wa=[.4, -.2, -.9], we=[0, -.97, .2], cape=-12.0)
    hit = lambda t: track(base, [(0, guard), (2 / 24, flinch, "out"), (.25, guard)], t)

    stagger = K_(body_r=[18, 6, -6], body_p=[0, -1.6, 1.0], head_r=[22, -8, -6], rh=[10.0, 18.0, .6], rp=[1, -.2, .6],
                 lh=[-10.6, 20.0, -1.4], lf=[-.5, 0, -1.2], cape=-10.0, wa=[.5, 0, -.87], we=[0, -1, 0])
    buckle = K_(root_r=[34, 0, -4], body_r=[8, -6, -4], body_p=[0, -3.6, .6], head_r=[10, -14, 0], rh=[11.0, 21.0, -2.0],
                lh=[-11.0, 22.0, -2.6], rf=[.8, 0, -1.6], lf=[-.8, 0, -2.6], drop=.35, wa=[.6, .1, -.8], we=[0, -1, 0])
    fall = K_(root_r=[88, 0, 0], body_r=[1, -4, 0], body_p=[0, -.4, 0], head_r=[-6, -28, 0], rh=[11.6, 17.6, .2],
              rp=[1, 0, .3], lh=[-11.2, 20.4, .4], lp=[-1, 0, .3], rf=[1.6, 1.4, -.6], lf=[-1.2, .4, -1.6],
              rfp=30.0, lfp=20.0, drop=1.0)
    bounce = K_(**{**fall, "root_r": [83, 0, 0], "head_r": [4, -28, 0]})
    death = lambda t: track(base, [(0, guard), (3 / 24, stagger, "out"), (7 / 24, buckle), (11 / 24, fall, "in"),
                                   (12 / 24, bounce, "out"), (.6, fall)], t)

    def idle_extra(q, a):
        q["wa"] = unit(add(axis, [0, .03 * math.sin(a - 1), 0]))

    def move_over(q, a):
        s = math.cos(a)  # direita à frente em u=0
        q["rh"] = [7.2, 14.6 + .5 * abs(s), -1.0 + 3.6 * s]
        q["lh"] = [-7.2, 14.6 + .5 * abs(s), -1.0 - 4.4 * s]
        q["rp"] = [.4, -.2, 1]
        q["lp"] = [-.4, -.2, 1]
        q["wa"] = [.28, -.35 + .12 * s, -.9]

    st, du, L = 10.0, .55, .8
    humanoid_clips(m, params, {
        "windup": (.7, "hold", windup), "attack": (.25, "hold", attack), "recovery": (.6, "once", recovery),
        "hit": (.25, "once", hit), "death": (.6, "hold", death),
        "idle": (2.4, "loop", idle_q(base, 2.4, extra=idle_extra)),
        "move": (L, "loop", move_q(base, L, st, 2.6, du, 1.5, 9, move_over))})
    K.write(m, ("windup", "attack", "recovery", "hit", "death", "idle", "move"), METALS)
    return m, K.measure(m, lambda c: c["name"] in ("fe_lamina", "cabo", "fe_olho"), solid_pick, st / (du * L))


def solid_pick(c):
    return c["name"].startswith(("cranio", "tronco", "coxa", "canela", "quadril", "elmo_casco", "peitoral", "capuz_topo"))


# ================================================================ 2. ARQUEIRO
BOW_H = 7.6      # meia corda
BOW_S = 2.7      # distância da corda ao punho


def arqueiro_model():
    m = K.Rig("bandido_arqueiro")
    m.skeleton((2.1, 14.0, 0), (2.5, 8.0, -1.1), (2.8, 2.0, .2), (0, 22.8, 0), (5.0, 21.6, 0), (6.8, 17.4, .5), (7.7, 13.2, -.9))
    m.bone("skirtF", "body", (0, 15.0, -2.4))
    m.bone("skirtB", "body", (0, 15.0, 2.4))
    m.bone("quiver", "body", (.9, 18.8, 4.3))
    qrot = [0, 0, -30]
    up = mv(rot(*qrot), (0, 1, 0))
    nock0 = [.9 + up[0] * 9.4, 18.8 + up[1] * 9.4, 4.4]
    m.bone("arrow", "body", nock0)
    hr, hl = m.limbs["right"]["ha"], m.limbs["left"]["ha"]
    bow_axis = unit([-.34, 1, .68])
    bow_side = unit(add([1, 0, 0], bow_axis, -bow_axis[0]))
    m.bone("bow", "leftForearm", hl, rest=D.to_euler(K.orient((0, 1, 0), (1, 0, 0), bow_axis, bow_side)))
    lx, ly, lz = hl
    m.bone("strUp", "bow", (lx + BOW_S, ly + BOW_H, lz))
    m.bone("strDown", "bow", (lx + BOW_S, ly - BOW_H, lz))

    skin = mott(SKIN, .55, 4)
    olive, hoodc = "6e744c", "836b52"
    # ---- tronco
    m.box("body", "quadril", (-3.7, 13.2, -2.1), (3.7, 16.0, 2.1), leather("57482f", 1))
    m.box("body", "tronco", (-3.9, 15.4, -2.25), (3.9, 22.8, 2.25), folds(olive, 1))
    m.box("body", "peito", (-4.05, 17.6, -2.65), (4.05, 22.2, -2.0),
          per(folds("7c8254", 3), north=patch(folds("7c8254", 3), (.62, .5, .26, .35), "7a6a48", 2, "d0b482")))
    m.box("body", "gola_v", (-.35, 18.6, -2.8), (.35, 22.0, -2.6), flat("2c2a1c"))
    m.cbox("body", "talabarte", (0, 19.1, -2.95), (1.15, 9.8, .4), leather("5e3b22", 12, "c2a26c"), rot=[0, 0, 40])
    m.cbox("body", "talabarte_costas", (0, 19.1, 2.55), (1.15, 9.8, .4), leather("5e3b22", 13), rot=[0, 0, -40])
    m.cbox("body", "fe_fivela", (-1.2, 20.5, -3.25), (1.5, 1.5, .35), steel("b09c72", 14, .15, False), rot=[0, 0, 40])
    m.box("body", "cinto", (-4.25, 15.2, -2.75), (4.25, 16.8, 2.75), leather("4e301c", 15, "b0905e"))
    m.box("body", "fe_cinto_fivela", (-1.0, 15.0, -3.05), (1.0, 17.0, -2.65), steel("b09c72", 16, .15, False))
    m.box("body", "bolsa", (2.0, 12.8, -3.35), (4.2, 15.4, -2.4), leather("684628", 17, "c9a672"))
    m.box("body", "bolsa_aba", (1.9, 14.4, -3.5), (4.3, 15.7, -2.35), leather("4e321c", 18))
    m.cbox("body", "faca_cabo", (-3.6, 16.2, -3.2), (.8, 2.4, .8), wraps("6a482c", 2), rot=[0, 0, 20])
    m.cbox("body", "faca_bainha", (-4.1, 13.9, -3.15), (1.3, 3.2, .7), leather("3c2718", 19), rot=[0, 0, 14])
    for n, (x0, x1, y0, h) in enumerate(((-4.3, -1.3, 9.8, "676e42"), (-1.4, 1.2, 11.0, "575d38"), (1.1, 4.3, 9.4, "70764a"))):
        m.box("skirtF", f"aba_f{n}", (x0, y0, -2.75), (x1, 15.6, -2.15), cloth(h, 2 + n, (0, 2, 1, 3, 0, 1)))
    m.box("skirtB", "aba_b", (-4.25, 10.0, 2.05), (4.25, 15.6, 2.65), cloth("62683c", 6))
    for s, t in ((1, "r"), (-1, "l")):
        m.box("body", f"aba_lado_{t}", (min(3.75 * s, 4.4 * s), 10.8, -1.9), (max(3.75 * s, 4.4 * s), 15.4, 1.9), cloth("585e3a", 7 + s))
    # pelerine rasgada
    for s, t in ((1, "r"), (-1, "l")):
        m.cbox("body", f"pelerine_ombro_{t}", (4.5 * s, 21.9, 0), (3.6, 1.7, 5.9), folds("877056", 3 + s), rot=[0, 0, -15 * s])
        m.cbox("body", f"pelerine_frente_{t}", (3.3 * s, 20.6, -2.9), (3.4, 2.9, .7), cloth("7e6850", 4 + s, (0, 1, 0, 2)), rot=[0, 0, -10 * s])
        m.cbox("body", f"pelerine_ponta_{t}", (5.6 * s, 20.2, .2), (1.1, 2.6, 5.4), cloth("735e47", 6 + s, (0, 2, 1)), rot=[0, 0, -10 * s])
    m.box("body", "pelerine_costas", (-4.9, 18.4, 2.2), (4.9, 22.9, 3.2), cloth("806a50", 8, (0, 2, 1, 3, 0, 1)))

    # ---- cabeça e capuz
    face = pix(["kkkkkkkkkkkkkkkk",
                "kkkkkkkkkkkkkkkk",
                "kkkkkkkkkkkkkkkk",
                "kkkkkkSSSSSSSSkk",
                "kSBBBBSssSBBBBSk",
                "kssSSBBssBBSSssk",
                "ksWWWKsssssKWWWk",
                "ksWWKKsssssKKWWk",
                "ksSSSSsssssSSSSk",
                "kssssssSsSsssssk",
                "ssssssssssssssss",
                "ssssssssssssssss",
                "ssssssssssssssss",
                "ssssssssssssssss",
                "ssssssssssssssss"],
               {"k": "2a1a12", "s": SKIN, "S": "9a684a", "B": "1e110a", "W": "f6f0e6", "K": "22120e"}, skin)
    hood = folds(hoodc, 2, .8)
    m.box("head", "cranio", (-3.7, 22.8, -3.6), (3.7, 30.0, 3.4), per(skin, north=face))
    m.box("head", "capuz_topo", (-4.55, 29.4, -4.2), (4.55, 31.4, 4.6), per(folds(hoodc, 1, .8), up=leather("8e755a", 3)))
    m.box("head", "capuz_cume", (-3.0, 31.0, -3.0), (3.0, 32.3, 3.8), folds("8e755a", 2, .7))
    m.box("head", "capuz_costas", (-4.5, 23.4, 3.0), (4.5, 29.8, 4.9), folds(hoodc, 5, .8))
    m.cbox("head", "capuz_bico", (0, 27.0, 5.2), (5.0, 4.4, 1.0), folds("735d46", 6, .8), rot=[18, 0, 0])
    m.cbox("head", "capuz_prega", (0, 25.0, 5.15), (3.2, 2.4, .6), folds("6a5640", 7), rot=[0, 0, 45])
    for s, t in ((1, "r"), (-1, "l")):
        m.box("head", f"capuz_lado_{t}", (min(3.65 * s, 4.7 * s), 24.6, -4.1), (max(3.65 * s, 4.7 * s), 29.8, 3.2), hood)
        m.box("head", f"capuz_queda_{t}", (min(3.5 * s, 4.5 * s), 22.6, -3.0), (max(3.5 * s, 4.5 * s), 25.0, 3.4), folds("735d46", 3, .8))
        m.cbox("head", f"capuz_aba_{t}", (3.35 * s, 29.0, -4.35), (1.3, 3.0, .7), folds("91775c", 4 + s, .6), rot=[0, 0, 26 * s])
    m.box("head", "capuz_aba", (-3.9, 29.3, -4.7), (3.9, 30.9, -3.9), cloth("91775c", 2, (0, 0, 1, 0, 1, 0, 0, 1), .6))
    m.cbox("head", "franja", (-1.7, 29.0, -3.75), (3.6, 1.1, .5), hair("2e1d12", 4), rot=[0, 0, 12])
    m.cbox("head", "franja_mecha", (-2.9, 27.9, -3.75), (1.1, 1.8, .45), hair("2e1d12", 5), rot=[0, 0, -10])
    m.box("head", "lenco", (-3.95, 22.6, -4.2), (3.95, 25.7, 3.0), per(folds("8c2a27", 1, .9), north=leather("932d29", 2)))
    m.cbox("head", "lenco_nariz", (0, 25.55, -4.1), (2.4, 1.3, .7), leather("9e3831", 3))
    m.cbox("head", "lenco_prega_r", (1.8, 24.0, -4.35), (3.4, .9, .4), folds("74211e", 2), rot=[0, 0, 15])
    m.cbox("head", "lenco_prega_l", (-1.8, 23.6, -4.35), (3.4, .9, .4), folds("74211e", 3), rot=[0, 0, -18])
    m.box("body", "lenco_gola", (-4.1, 21.5, -3.5), (4.1, 23.3, 3.0), folds("832725", 5))
    m.box("body", "lenco_peito", (-2.9, 20.2, -3.75), (2.5, 21.8, -2.9), cloth("8c2a27", 2, (0, 1, 0, 2), .8))
    m.cbox("body", "lenco_cauda", (-2.4, 18.8, -3.45), (1.8, 4.2, .55), cloth("76211f", 3, (0, 2, 1)), rot=[4, 0, -7])

    # ---- braços
    for side, s, t in (("right", 1, "r"), ("left", -1, "l")):
        L = m.limbs[side]
        sh, el, ha = L["sh"], L["el"], L["ha"]
        a, fa = f"{side}Arm", f"{side}Forearm"
        m.seg(a, f"braco_{t}", sh, el, 2.75, 2.85, folds(olive, 4 + s), .55)
        m.seg(a, f"manga_{t}", sh, add(sh, sub(el, sh), .5), 3.3, 3.45, cloth("7e6850", 4 + s, (0, 2, 1, 1, 3)), .9)
        m.seg(fa, f"antebraco_{t}", el, ha, 2.65, 2.75, skin, .3)
        m.seg(fa, f"bracadeira_{t}", add(el, sub(ha, el), .1), add(el, sub(ha, el), .8), 3.35, 3.45, leather("86582f", 30 + s, "caa870"), .1)
        for n, k in enumerate((.28, .6)):
            m.seg(fa, f"tira{n}_{t}", add(el, sub(ha, el), k), add(el, sub(ha, el), k + .1), 3.65, 3.75, leather("3a2416", 33 + n), .05)
        m.cbox(fa, f"punho_{t}", (ha[0], ha[1] - .2, ha[2]), (2.9, 2.6, 2.9), leather("6e4828", 40 + s))
        m.cbox(fa, f"dedos_{t}", (ha[0], ha[1] - .7, ha[2] - 1.5), (2.7, 1.5, .7), mott("b07a56", .8, 32 + s))
    legs_common(m, "a4936e", leather("75502f", 51, "b89a6c"), leather("8e6840", 52, "ccae7a"), 3.6, False)
    for side, s, t in (("right", 1, "r"), ("left", -1, "l")):
        L = m.limbs[side]
        kn = L["kn"]
        x = (L["hp"][0] + kn[0]) / 2
        m.cbox(f"{side}Leg", f"remendo_{t}", (x + .2 * s, 10.6 + s * .6, -2.45), (2.3, 2.5, .35),
               patch(leather("a4936e", 3), (0, 0, 1, 1), "c0ac84" if s > 0 else "85745a", 7, "3c3022"), rot=[-10, 0, 3 * s])

    # ---- aljava e flechas
    qc = (.9, 18.8, 4.3)

    def q(name, c, s, paint, extra=None):
        p = [qc[i] + c[i] for i in range(3)]
        if extra is None:
            x, y = c[0], c[1]
            r = mv(rot(*qrot), (x, y, c[2]))
            m.cbox("quiver", name, [qc[i] + r[i] for i in range(3)], s, paint, rot=qrot)
    q("aljava", (0, -.6, 0), (4.0, 10.6, 2.4), leather("8e5c34", 60, "caa870"))
    q("aljava_boca", (0, 4.8, 0), (4.5, 1.5, 2.9), leather("4a2e1a", 61, "b89a68"))
    q("aljava_fundo", (0, -5.9, 0), (4.4, 1.3, 2.8), leather("4a2e1a", 62))
    for n, (y, z) in enumerate(((1.0, 1.35), (-2.4, 1.35))):
        for k, a in enumerate((52, -52)):
            r = mv(rot(*qrot), (0, y, z))
            m.cbox("quiver", f"amarra{n}{k}", [qc[i] + r[i] for i in range(3)], (.65, 4.8, .25 + k * .1),
                   leather("3a2416", 63 + k), rot=[0, 0, qrot[2] + a])
    for n, (x, h, z) in enumerate(((-1.4, 9.0, -.4), (-.45, 10.2, .45), (.55, 9.4, -.45), (1.45, 8.4, .35))):
        q(f"haste{n}", (x, h - 3.0, z), (.45, 4.6, .45), leather("9a7448", 70 + n))
        q(f"pena{n}", (x, h - 1.0, z), (1.15, 2.4, .3), fletch())
    # flecha da mão (em repouso é a quinta flecha da aljava)
    d0 = [-v for v in up]
    end = add(nock0, d0, 14.8)
    m.seg("arrow", "flecha_haste", nock0, end, .75, .75, leather("b08a58", 75), 0)
    m.seg("arrow", "flecha_pena_a", nock0, add(nock0, d0, 2.6), 1.3, .25, fletch(), 0)
    m.seg("arrow", "flecha_pena_b", nock0, add(nock0, d0, 2.6), .25, 1.3, fletch(), 0)
    m.seg("arrow", "fe_flecha_ponta", add(nock0, d0, 13.2), end, 1.3, 1.3, steel("c0c4c8", 76, .1, False), .1)

    # ---- arco (plano XY na guarda; a corda fica do lado do corpo)
    wood, wood_d = leather("ae7640", 80, "dcb47c"), leather("7c5028", 81)
    pts = [(0, 1.6), (.5, 3.9), (1.45, 5.9), (2.7, BOW_H)]
    m.cbox("bow", "arco_punho", (lx, ly, lz), (1.35, 3.6, 1.35), wraps("4e2c1c", 5))
    for s, t in ((1, "a"), (-1, "b")):
        for i in range(3):
            (x0, y0), (x1, y1) = pts[i], pts[i + 1]
            m.seg("bow", f"arco{t}{i}", (lx + x0, ly + s * y0, lz), (lx + x1, ly + s * y1, lz), 1.55 - .25 * i, 1.55 - .2 * i,
                  wood if i < 2 else wood_d, .2)
        m.seg("bow", f"arco_ponta{t}", (lx + 2.7, ly + s * BOW_H, lz), (lx + 2.0, ly + s * (BOW_H + 1.3), lz), .7, .8, wood_d, .1)
    string = flat("d8d0bc")
    m.box("strUp", "corda_a", (lx + BOW_S - .2, ly, lz - .2), (lx + BOW_S + .2, ly + BOW_H, lz + .2), string)
    m.box("strDown", "corda_b", (lx + BOW_S - .2, ly - BOW_H, lz - .2), (lx + BOW_S + .2, ly, lz + .2), string)
    return m, nock0, d0, bow_axis, bow_side


def fletch():
    def p(f, u, v, W, H):
        col = hexc("e4ddcc") if (v + u) % 3 else hexc("8c847a")
        return tone(col, -.2) if f in ("east", "west", "down") else col
    return p


def arqueiro():
    m, nock0, d0, bax, bside = arqueiro_model()
    base = rest_q(m, bax, bside)     # wa = eixo do arco, we = lado da corda
    base.update(dr=0.0, an=0.0, al=0.0, ascale=1.0, aim=[0, 0, -1], fly=0.0)
    hl = m.limbs["left"]["ha"]

    def extra(m, pose, prev, q, fore_r, fore_l):
        held(m, pose, prev, "bow", fore_l, (0, 1, 0), (1, 0, 0), q["wa"], q["we"])
        # mãos em coordenadas do tronco
        def tip(side, M):
            L = m.limbs[side]
            a = K.euler(pose[f"{side}Arm"]["r"])
            E = add(add(L["sh"], pose[f"{side}Arm"]["p"]), mv(a, sub(L["el"], L["sh"])))
            return add(E, mv(M, sub(L["ha"], L["el"])))
        right, left = tip("right", fore_r), tip("left", fore_l)
        B = K.mmul(fore_l, K.euler(add(m.bones["bow"]["rest"], pose["bow"]["r"])))
        nock_l = add(mv(mt(B), sub(right, left)), hl)
        mid = [hl[0] + BOW_S, hl[1], hl[2]]
        nk = K.lerp(mid, nock_l, q["dr"])
        for bone, s in (("strUp", 1), ("strDown", -1)):
            tipp = m.bones[bone]["pivot"]
            v = sub(nk, tipp)
            K.set_rot(m, pose, bone, D.rot_between((0, -s, 0), v), prev)
            pose[bone]["s"] = [1.0, math.sqrt(K.dot(v, v)) / BOW_H, 1.0]
        # flecha: aljava -> mão -> apontada para o punho do arco
        nk = K.lerp(nock0, right, q["an"])
        aimed = unit(sub(left, right))
        d = unit(K.lerp(d0, aimed, q["al"]))
        K.set_rot(m, pose, "arrow", D.rot_between(d0, d), prev)
        pose["arrow"]["p"] = sub(nk, nock0)
        pose["arrow"]["s"] = [q["ascale"]] * 3

    pick = lambda c: c["bone"] in ("bow", "strUp", "strDown")
    params = dict(weapon="bow", axis=(0, 1, 0), edge=(1, 0, 0), pick=pick, grip=0, extra=extra,
                  drop=drop_to("bow", (-10.0, .7, -5.0), (.35, 0, -.93), (0, 1, 0), (0, 1, 0), (1, 0, 0), lambda c: c["bone"] == "bow"))
    params["weapon"] = None
    piv = m.bones["body"]["pivot"]

    def aimed(yaw, bow_w, hand_w, pitch=0.0, bp=(0, -1.0, 0), **kw):
        """alvos no mundo convertidos para o tronco torcido."""
        br = [pitch, yaw, 0]
        T = mt(rot(*br))
        tob = lambda p: add(mv(T, sub(sub(p, bp), piv)), piv)
        q = dict(body_r=br, body_p=list(bp), head_r=[-pitch, -yaw, 0], lh=tob(bow_w), rh=tob(hand_w),
                 wa=mv(T, (0, 1, 0)), we=mv(T, (0, 0, 1)), lp=mv(T, (-1, -.6, -.1)), rp=mv(T, (.5, .15, 1)),
                 rf=[0, 0, 3.0], lf=[.8, 0, -3.6], rfy=-60.0, lfy=-18.0)
        q.update(kw)
        return q

    guard = {}
    # pega a flecha na aljava
    pull = dict(body_r=[0, -28, 0], body_p=[0, -.6, 0], head_r=[2, 24, 0], rh=list(nock0), rp=[1, -.2, .2],
                lh=[-8.8, 18.5, -6.0], lp=[-1, -.5, .4], wa=[-.35, 1, .25], we=[.25, -.1, 1],
                rf=[0, 0, 1.8], lf=[.4, 0, -2.2], rfy=-35.0, lfy=-10.0, an=1.0)
    BOW_W, ANCH, NOCK = (-4.6, 23.6, -13.2), (-4.8, 23.7, -.6), (-4.7, 23.5, -9.6)
    nocked = aimed(-72, BOW_W, NOCK, an=1.0, al=1.0, dr=1.0, rp=[1, -.2, .2])
    full = aimed(-80, BOW_W, ANCH, an=1.0, al=1.0, dr=1.0, cape=0)
    held_ = aimed(-82, BOW_W, (-4.8, 23.7, .1), pitch=2.0, an=1.0, al=1.0, dr=1.0)

    reach = dict(body_r=[0, -14, 0], rh=[12.6, 20.0, 1.0], rp=[.7, -.3, .8], an=0.0)

    def windup(t):
        q = track(base, [(0, guard), (4 / 24, reach, "in"), (9 / 24, pull), (14 / 24, nocked), (18 / 24, full, "out"), (.8, held_)], t, 1.6)
        if t < 14 / 24 - 1e-6:
            q["dr"] = 0.0     # a corda só se move depois da flecha encaixada
        return q

    loose = aimed(-84, (-4.6, 23.0, -14.0), (-3.2, 24.8, 3.6), pitch=3.0, an=1.0, al=1.0, dr=0.0,
                  wa=mv(mt(rot(3, -84, 0)), (0, .97, -.24)), ascale=0.0)
    follow = aimed(-82, (-4.6, 21.8, -13.6), (-2.6, 24.6, 4.6), pitch=2.0, dr=0.0, ascale=0.0, an=0.0, al=0.0,
                   wa=mv(mt(rot(2, -82, 0)), (0, .85, -.52)))

    def attack(t):
        a0 = {**held_, "dr": 1.0}
        q = track(base, [(0, a0), (1 / 24, a0), (2 / 24, loose, "lin"), (.2, follow, "out")], t)
        if t >= 2 / 24 - 1e-6:
            q["ascale"], q["dr"], q["an"], q["al"] = 0.0, 0.0, 0.0, 0.0
        return q

    lower = dict(body_r=[-4, -40, 0], body_p=[0, -.8, 0], head_r=[4, 34, 0], rh=[6.0, 17.0, 3.0], lh=[-9.2, 17.5, -6.0],
                 lp=[-1, -.5, .4], rp=[1, -.4, .5], wa=[-.4, 1, .2], we=[.25, -.1, 1], rf=[0, 0, 2.0], lf=[.4, 0, -2.4],
                 rfy=-40.0, lfy=-12.0, ascale=0.0)

    def recovery(t):
        q = track(base, [(0, follow), (.25, lower), (.6, guard)], t, 1.4)
        q["dr"] = q["an"] = q["al"] = 0.0
        q["ascale"] = 0.0 if t < .42 else 1.0
        return q

    flinch = dict(body_r=[13, -10, 5], body_p=[0, -.9, 1.4], head_r=[15, 12, 8], rh=[8.8, 17.0, -1.0], lh=[-9.2, 16.2, 1.2],
                  wa=[-.5, .85, .25], we=[.3, -.1, 1], cape=-8.0)
    hit = lambda t: track(base, [(0, guard), (2 / 24, flinch, "out"), (.25, guard)], t)

    stagger = dict(body_r=[-10, 8, 5], body_p=[0, -1.6, -.6], head_r=[-14, -8, 6], rh=[8.6, 17.0, -3.0], lh=[-9.6, 17.0, -2.0])
    knees = dict(root_r=[-24, 0, 5], body_r=[-18, 6, 4], body_p=[0, -4.0, -.4], head_r=[-10, -12, 6], rh=[8.0, 15.0, -5.0],
                 lh=[-10.4, 17.0, -4.0], rf=[.8, 0, 2.0], lf=[-.8, 0, 1.4], drop=.3, wa=[-.4, .9, -.2], we=[.9, .4, 0])
    down = dict(root_r=[-88, 0, 0], body_r=[0, 4, 0], body_p=[0, -.2, 0], head_r=[16, 46, 0], rh=[9.8, 24.0, -1.0],
                rp=[1, 0, .4], lh=[-10.4, 20.0, -.6], lp=[-1, 0, .4], rf=[1.4, .4, 1.4], lf=[-1.0, 1.6, .6],
                rfp=-40.0, lfp=-30.0, drop=1.0)
    death = lambda t: track(base, [(0, guard), (3 / 24, stagger, "out"), (7 / 24, knees), (12 / 24, down, "in"), (.6, down)], t)

    def idle_extra(q, a):
        q["wa"] = unit(add(bax, [.03 * math.sin(a), 0, -.04 * (1 - math.cos(a)) / 2]))

    def move_over(q, a):
        s = math.cos(a)
        q["rh"] = [7.6, 14.6 + .5 * abs(s), -1.0 + 3.8 * s]
        q["lh"] = [-9.4, 16.0 + .4 * abs(s), -3.6 - 1.2 * s]
        q["rp"] = [.4, -.2, 1]
        q["lp"] = [-.6, -.3, 1]
        q["wa"] = unit([-.25, 1, .7 - .05 * s])
        q["we"] = [.2, .2, 1]

    st, du, Ln = 10.4, .54, .8
    humanoid_clips(m, params, {
        "windup": (.8, "hold", windup), "attack": (.2, "hold", attack), "recovery": (.6, "once", recovery),
        "hit": (.25, "once", hit), "death": (.6, "hold", death),
        "idle": (2.6, "loop", idle_q(base, 2.6, extra=idle_extra)),
        "move": (Ln, "loop", move_q(base, Ln, st, 2.8, du, 1.5, 11, move_over))})
    K.write(m, ("windup", "attack", "recovery", "hit", "death", "idle", "move"), METALS)
    return m, K.measure(m, lambda c: c["name"].startswith("arco"), solid_pick, st / (du * Ln))


# ================================================================ 3. CAPITÃO
def capitao_model():
    m = K.Rig("capitao_bandido")
    m.skeleton((3.7, 16.0, 0), (4.4, 9.4, -1.3), (4.8, 2.4, .3), (0, 29.0, 0), (8.2, 26.4, 0), (11.7, 20.8, -.4), (11.0, 20.0, -6.8))
    # braço esquerdo pendurado na guarda
    el, ha = [-11.2, 20.4, .8], [-11.4, 14.4, -1.2]
    m.bones["leftArm"]["tip"] = list(el)
    m.bones["leftForearm"]["pivot"] = list(el)
    m.bones["leftForearm"]["tip"] = list(ha)
    L = m.limbs["left"]
    L["el"], L["ha"], L["pa"] = el, ha, K.rest_pole(L["sh"], el, ha)
    m.bone("pauldronRight", "body", (8.0, 26.8, 0))
    m.bone("pauldronLeft", "body", (-8.0, 26.8, 0))
    m.bone("skirtF", "body", (0, 17.6, -3.6))
    m.bone("skirtB", "body", (0, 17.6, 3.4))
    m.bone("cape1", "body", (0, 28.6, 4.2))
    m.bone("cape2", "cape1", (0, 17.4, 5.2))
    hand = m.limbs["right"]["ha"]
    m.bone("sword", "rightForearm", hand)

    lt, dk = "86848a", "55535c"
    chain = mail("37353f", "5a5763", 3)
    brown = "6a4128"

    # ---- tronco
    m.box("body", "quadril", (-5.4, 14.6, -3.0), (5.4, 18.6, 3.0), chain)
    m.box("body", "ventre", (-5.6, 18.0, -3.3), (5.6, 21.8, 3.3), leather("4e3022", 1, "a8875c"))
    m.box("body", "tronco", (-6.6, 21.2, -3.6), (6.6, 29.0, 3.8), leather("5a3826", 2))
    m.box("body", "fe_peitoral", (-6.2, 22.6, -4.7), (6.2, 28.2, -3.4), steel(lt, 3, .14))
    m.box("body", "fe_peitoral_quilha", (-1.1, 22.2, -5.3), (1.1, 27.4, -4.5), steel("9a989e", 4, .08, False))
    for n, (y, w) in enumerate(((21.1, 5.7), (19.7, 5.4))):
        m.box("body", f"fe_lamina_ventre{n}", (-w, y, -4.4 + n * .2), (w, y + 1.7, -3.1), steel(("6e6c74", "5f5d66")[n], 5 + n, .2, False))
    m.box("body", "fe_costas", (-6.0, 21.8, 3.4), (6.0, 28.4, 4.3), steel(dk, 7, .2))
    for s, t in ((1, "r"), (-1, "l")):
        m.cbox("body", f"talabarte_{t}", (2.7 * s, 25.4, -5.0), (1.2, 8.0, .5), leather("4a2a1a", 8 + s, "b89a68"), rot=[0, 0, 30 * s])
        m.box("body", f"flanco_{t}", (min(5.9 * s, 7.0 * s), 21.6, -3.2), (max(5.9 * s, 7.0 * s), 25.8, 3.4), chain)
    m.box("body", "cinto", (-6.2, 17.4, -4.1), (6.2, 19.6, 3.9), leather(brown, 10, "caa870"))
    m.box("body", "fe_cinto_fivela", (-1.9, 16.9, -4.8), (1.9, 20.1, -4.0), steel("c2a878", 11, .15, False))
    m.box("body", "fe_fivela_miolo", (-.8, 17.9, -5.1), (.8, 19.1, -4.7), steel("5a5058", 12, .2, False))
    m.cbox("body", "cinto_caido", (.4, 18.6, -4.3), (12.2, 1.2, .5), leather("4c2e1c", 13, "b89a68"), rot=[0, 0, -9])
    m.box("body", "bolsa", (-6.9, 15.0, -3.4), (-4.6, 18.0, -1.2), leather("7a5230", 14, "d0b080"))
    # saiote: malha, faldões de placa, couro pendente
    m.box("skirtF", "malha_frente", (-2.3, 10.6, -3.9), (2.3, 17.8, -3.1), ragged(chain, (0, 2, 1, 3, 1, 0, 2), 1))
    m.box("skirtF", "couro_frente", (-1.1, 9.4, -4.3), (1.1, 17.4, -3.9), leather("58341f", 15, "b89a68"))
    m.box("skirtB", "saia_tras", (-5.6, 11.4, 2.7), (5.6, 17.8, 3.6), ragged(chain, (0, 2, 1, 3, 1, 0, 2), 4))
    for s, t in ((1, "r"), (-1, "l")):
        m.box("skirtF", f"fe_faldao_{t}", (min(2.2 * s, 6.4 * s), 14.0, -4.5), (max(2.2 * s, 6.4 * s), 17.8, -3.5), steel(lt, 16 + s, .18),
              rot=[-7, 0, 5 * s], pivot=[4 * s, 17.8, -4])
        m.box("skirtF", f"fe_faldao_baixo_{t}", (min(2.6 * s, 6.7 * s), 11.4, -4.9), (max(2.6 * s, 6.7 * s), 14.4, -4.0), steel(dk, 18 + s, .24),
              rot=[-9, 0, 7 * s], pivot=[4 * s, 14.4, -4.4])
        m.cbox("body", f"fe_faldao_lado_{t}", (6.2 * s, 15.6, .2), (1.2, 4.8, 5.6), steel("6c6a72", 20 + s, .22), rot=[0, 0, 13 * s])

    # ---- cabeça: elmo fechado com fenda, chifres
    face = pix(["..................",
                "..................",
                "..................",
                "..................",
                "..................",
                "..................",
                "kkkkkkkk..kkkkkkkk",
                "kkrrkkkk..kkkkrrkk",
                "kkkkkkkk..kkkkkkkk",
                ".......k..k.......",
                "......kk..kk......",
                "......kk..kk......",
                "..k..kkk..kkk..k..",
                "..k..kk....kk..k..",
                "..k..kk....kk..k..",
                ".................."],
               {"k": "0d0a10", "r": "c8481e"}, steel(lt, 21, .1), glow="r")
    m.box("head", "fe_elmo_casco", (-4.3, 29.2, -4.2), (4.3, 37.0, 4.0), per(steel("7a7880", 22, .1), north=face))
    m.box("head", "fe_elmo_cupula", (-3.5, 36.6, -3.4), (3.5, 38.0, 3.2), steel(lt, 23, .1))
    m.box("head", "fe_elmo_testa", (-4.7, 34.0, -4.9), (4.7, 35.4, -4.0), steel("a09ea4", 24, .08))
    m.box("head", "fe_elmo_crista", (-.8, 34.8, -4.8), (.8, 38.7, 4.4), steel("a4a2a8", 25, .08, False))
    m.box("head", "fe_elmo_nasal", (-.75, 30.0, -4.95), (.75, 34.2, -4.1), steel("a8a6ac", 26, .08, False))
    for s, t in ((1, "r"), (-1, "l")):
        m.cbox("head", f"fe_elmo_face_{t}", (3.3 * s, 30.9, -4.4), (2.3, 3.6, .8), steel("6c6a74", 27 + s, .2), rot=[0, 0, -8 * s])
        m.box("head", f"fe_elmo_lado_{t}", (min(4.1 * s, 4.9 * s), 29.6, -2.6), (max(4.1 * s, 4.9 * s), 35.6, 3.4), steel(dk, 29 + s, .2))
        m.cbox("head", f"fe_chifre_base_{t}", (4.9 * s, 34.2, -.2), (1.6, 3.2, 3.2), steel("6a5640", 31 + s, .1))
        horn = [(4.9 * s, 34.2, -.2), (7.6 * s, 35.0, -.4), (9.0 * s, 37.0, -.7), (9.2 * s, 39.4, -1.0), (8.4 * s, 41.4, -1.3)]
        for i, (w, col) in enumerate(((2.5, "b8a074"), (2.1, "d0bc8c"), (1.6, "e2d2a4"), (1.0, "f0e6c4"))):
            m.seg("head", f"chifre{i}_{t}", horn[i], horn[i + 1], w, w, mott(col, .5, 40 + i), .3)
    m.box("head", "fe_elmo_nuca", (-3.9, 28.4, 3.2), (3.9, 31.6, 4.8), steel(dk, 33, .2))
    m.box("body", "fe_gorjal", (-5.0, 27.8, -4.9), (5.0, 29.7, 4.4), steel("68666f", 34, .2))
    m.box("body", "malha_pescoco", (-4.4, 26.8, -5.3), (4.4, 28.1, -4.4), ragged(chain, (0, 1, 0, 1), 2))
    m.box("body", "gola_vermelha", (-5.6, 27.2, .6), (5.6, 29.9, 4.9), folds("9a2620", 3))

    # ---- ombreiras
    for s, t, Side in ((1, "r", "Right"), (-1, "l", "Left")):
        b = f"pauldron{Side}"
        m.cbox(b, f"fe_ombro_cupula_{t}", (9.4 * s, 29.0, 0), (6.4, 3.4, 8.0), steel(lt, 50 + s, .16), rot=[0, 0, -12 * s])
        m.cbox(b, f"fe_ombro_topo_{t}", (9.0 * s, 31.0, 0), (4.2, 1.4, 5.6), steel("9896a0", 52 + s, .1), rot=[0, 0, -12 * s])
        m.cbox(b, f"fe_ombro_lamina1_{t}", (10.9 * s, 26.6, 0), (4.6, 2.2, 8.6), steel("706e76", 54 + s, .22), rot=[0, 0, -18 * s])
        m.cbox(b, f"fe_ombro_lamina2_{t}", (11.8 * s, 24.8, 0), (3.4, 1.8, 7.8), steel(dk, 56 + s, .28), rot=[0, 0, -22 * s])
        m.cbox(b, f"ombro_forro_{t}", (11.9 * s, 23.6, 0), (2.8, 1.0, 7.0), leather("52301e", 58, "b89a68"), rot=[0, 0, -22 * s])
        for i, (x, z, h) in enumerate(((8.2, -2.0, 2.2), (10.6, .2, 2.8), (8.6, 2.4, 2.0))):
            m.cbox(b, f"fe_espigao{i}_{t}", (x * s, 31.6 - (x - 8) * .3, z), (1.6, h + .8, 1.6), steel("d0ced2", 60 + i, .05, False), rot=[0, 45, -16 * s])
            m.cbox(b, f"fe_espigao_base{i}_{t}", (x * s, 30.9 - (x - 8) * .3, z), (2.0, 1.0, 2.0), steel(dk, 63 + i, .1, False), rot=[0, 0, -12 * s])

    # ---- braços
    for side, s, t in (("right", 1, "r"), ("left", -1, "l")):
        L = m.limbs[side]
        sh, el, ha = L["sh"], L["el"], L["ha"]
        a, fa = f"{side}Arm", f"{side}Forearm"
        m.seg(a, f"braco_{t}", sh, el, 4.2, 4.3, chain, .5)
        m.seg(a, f"braco_couro_{t}", add(sh, sub(el, sh), .45), add(sh, sub(el, sh), .72), 4.8, 4.9, leather(brown, 70, "caa870"), .1)
        m.cbox(a, f"fe_cotovelo_{t}", tuple(el), (4.4, 3.0, 4.6), steel("716f77", 71 + s, .2))
        m.seg(fa, f"antebraco_{t}", el, ha, 3.9, 4.0, leather("4a2c1c", 72), .3)
        m.seg(fa, f"fe_bracal_{t}", add(el, sub(ha, el), .18), add(el, sub(ha, el), .82), 5.0, 5.1, studs(steel("6c6a72", 73 + s, .2)), .1)
        m.seg(fa, f"tira_{t}", add(el, sub(ha, el), .42), add(el, sub(ha, el), .56), 5.4, 5.5, leather("6a3e26", 75), .05)
        m.cbox(fa, f"fe_manopla_{t}", (ha[0], ha[1], ha[2]), (4.4, 3.8, 4.4), steel("64626b", 76 + s, .18))
        m.cbox(fa, f"fe_nos_{t}", (ha[0], ha[1] - .4, ha[2] - 2.35), (4.0, 2.2, .8), steel("8a888e", 78 + s, .1, False))
        m.cbox(fa, f"punho_couro_{t}", (ha[0] + (el[0] - ha[0]) * .28, ha[1] + (el[1] - ha[1]) * .28, ha[2] + (el[2] - ha[2]) * .28),
               (4.8, 1.6, 4.8), leather("7a4a2c", 80, "d0b080"), rot=[-70 if side == "right" else -20, 0, 0])

    # ---- pernas
    for side, s, t in (("right", 1, "r"), ("left", -1, "l")):
        L = m.limbs[side]
        hp, kn, an = L["hp"], L["kn"], L["an"]
        th, sn = f"{side}Leg", f"{side}Shin"
        m.seg(th, f"coxa_{t}", hp, kn, 4.9, 5.1, leather("40281c", 90 + s), .7)
        m.seg(th, f"fe_coxote_{t}", add(hp, sub(kn, hp), .25), add(hp, sub(kn, hp), .8), 5.6, 5.7, steel("706e76", 91 + s, .22), .1)
        m.seg(sn, f"canela_{t}", kn, an, 4.5, 4.7, leather("4a2c1c", 93), .4)
        m.cbox(sn, f"fe_joelheira_{t}", (kn[0], kn[1] - .1, kn[2] - 1.6), (5.6, 3.6, 2.6), steel("807e86", 94 + s, .16))
        m.cbox(sn, f"fe_joelho_bico_{t}", (kn[0], kn[1], kn[2] - 3.1), (1.7, 1.7, 1.4), steel("d0ced2", 96, .05, False), rot=[0, 0, 45])
        x, z = an[0], an[2]
        m.box(sn, f"greva_{t}", (x - 2.9, 3.2, z - 2.9), (x + 2.9, 7.4, z + 2.6), studs(leather("6e4228", 97 + s)))
        m.box(sn, f"fe_greva_aro_{t}", (x - 3.15, 6.9, z - 3.15), (x + 3.15, 8.1, z + 2.85), steel("706e76", 99, .25, False))
        m.box(f"{side}Foot", f"fe_pe_{t}", (x - 3.1, .6, z - 3.4), (x + 3.1, 3.2, z + 2.8), steel("68666f", 100 + s, .24))
        m.box(f"{side}Foot", f"fe_bico_{t}", (x - 2.6, .4, z - 5.0), (x + 2.6, 2.3, z - 3.2), steel("7a787f", 102 + s, .16))
        m.box(f"{side}Foot", f"sola_{t}", (x - 3.3, 0, z - 4.6), (x + 3.3, .8, z + 3.0), leather("24160f", 104))

    # ---- capa rasgada
    red, red_d = "96231e", "6a1418"
    m.box("cape1", "capa_alta", (-7.4, 23.0, 4.3), (7.4, 28.8, 5.3), folds(red, 1))
    m.box("cape1", "capa_meio", (-8.4, 16.4, 4.7), (8.4, 23.6, 5.6), folds(red, 4))
    for s, t in ((1, "r"), (-1, "l")):
        m.cbox("cape1", f"capa_dobra_{t}", (6.4 * s, 21.6, 5.7), (1.7, 11.0, .7), folds("ae2e26", 2 + s), rot=[0, 0, 7 * s])
    m.box("cape2", "capa_baixa", (-8.8, 10.8, 5.0), (8.8, 17.6, 5.8), folds(red_d, 6))
    depth = (0, 5, 2, 8, 1, 4, 10, 3, 6, 2, 9)
    for s, t in ((1, "r"), (-1, "l")):
        m.cbox("cape2", f"capa_aba_{t}", (9.6 * s, 11.4, 5.3), (4.2, 13.0, .7), cloth("801a1a", 20 + s, depth), rot=[0, 0, 13 * s])
        m.cbox("cape2", f"capa_vinco_{t}", (3.4 * s, 11.0, 6.1), (1.5, 11.0, .6), folds("4e0e14", 3), rot=[0, 0, 4 * s])
    for n, (x0, x1, y0, dz, h) in enumerate(((-9.6, -5.6, 3.6, .2, red), (-5.8, -2.0, 6.4, 0, red_d), (-2.2, 1.6, 2.4, .3, red),
                                             (1.4, 5.4, 5.2, .1, red_d), (5.2, 9.4, 3.0, .25, red))):
        m.box("cape2", f"capa_tira{n}", (x0, y0, 5.1 + dz), (x1, 12.6, 5.7 + dz), cloth(h, 7 + n, depth))

    # ---- montante (eixo local +Y, fio ±X), girado para a guarda
    wa = unit([.3, .94, .16])
    we = unit(add([.8, 0, -.6], wa, -(.8 * wa[0] - .6 * wa[2])))
    srot = [round(v, 3) for v in D.to_euler(K.orient((0, 1, 0), (1, 0, 0), wa, we))]
    hx, hy, hz = hand

    def sw(name, x0, x1, y0, y1, d, paint):
        m.box("sword", name, (hx + x0, hy + y0, hz - d / 2), (hx + x1, hy + y1, hz + d / 2), paint, rot=srot, pivot=hand)

    sw("fe_pomo", -1.2, 1.2, -7.0, -4.8, 2.0, steel("9a8a68", 110, .2, False))
    sw("cabo", -.7, .7, -5.0, 2.4, 1.4, wraps("6a3c26", 2))
    sw("fe_guarda", -4.8, 4.8, 2.2, 3.9, 1.8, steel("77757d", 111, .25, False))
    sw("fe_guarda_miolo", -1.6, 1.6, 1.9, 4.8, 2.2, steel("9c8c66", 112, .2, False))
    for s, t in ((1, "r"), (-1, "l")):
        sw(f"fe_guarda_ponta_{t}", min(4.4 * s, 5.8 * s), max(4.4 * s, 5.8 * s), 1.6, 4.5, 1.6, steel("b0aeb4", 113, .1, False))
    blade = ["......ll......", ".....llll.....", "....llmmll....", "...llmmmmll...", "..llmmmmmmll..", ".llmmmmmmmmll.",
             "llmmmmmmmmmmll", "llmmmmmmmmmmll", "llmmmmmmmmmmll", "..lmmmmmmmmmll", "....mmmmmmmmll", "..lmmmmmmmmmll",
             "llmmmmmmmmmmll", "llmmmmmmmmmmll", "llmmmmmmmmmmll", "llmmmmmmmmmm..", "llmmmmmmmmm...", "llmmmmmmmmmm..",
             "llmmmmmmmmmmll", "llmmmmmmmmmmll", "llmmmmmmmmmmll", "...mmmmmmmmmll", ".llmmmmmmmmmll", "llmmmmmmmmmmll",
             "llmmmmmmmmmmll", ".lmmmmmmmmmml.", "..mmmmmmmmmm.."]
    sw("fe_lamina", -3.5, 3.5, 3.6, 30.6, .6, cut(blade, {"l": "e6e8ec", "m": "a4a6ae"}))
    sw("fe_lamina_vinco", -1.0, 1.0, 3.8, 25.0, 1.2, steel("8a8c96", 114, .12, False, False))
    sw("fe_lamina_fio", -.4, .4, 25.0, 28.6, .9, steel("b8bac2", 115, .05, False, False))
    # panos grandes e peças cobertas usam menos pixels, para o atlas continuar 256
    for c in m.cubes:
        if c["name"].startswith(("capa_", "tronco", "ventre", "quadril", "saia_", "canela", "coxa", "antebraco_", "braco_l", "braco_r", "fe_costas")):
            c["ppu"] = 1.25
    # punhal de arremesso: fica escondido dentro do tronco; só o clipe "punhal" o leva à mão esquerda
    m.bone("punhal", "body", (0, 23.0, 0))
    m.box("punhal", "punhal_cabo", (-.45, 21.6, -.45), (.45, 24.0, .45), wraps("6a3c26", 5))
    m.box("punhal", "fe_punhal_guarda", (-1.4, 24.0, -.5), (1.4, 24.7, .5), steel("9c8c66", 120, .1, False, False))
    m.box("punhal", "fe_punhal_lamina", (-1.0, 24.7, -.3), (1.0, 29.4, .3), steel("d8dade", 121, .03, False, False))
    return m, wa, we


def capitao():
    m, wa, we = capitao_model()
    base = rest_q(m, wa, we)
    base.update(cape2=0.0)
    pick = lambda c: c["bone"] == "sword"
    piv = m.bones["body"]["pivot"]

    def extra(m, pose, prev, q, fore_r, fore_l):
        for side, Side in (("right", "Right"), ("left", "Left")):
            L = m.limbs[side]
            d0 = unit(sub(L["el"], L["sh"]))
            d1 = unit(mv(K.euler(pose[f"{side}Arm"]["r"]), d0))
            bent = unit(K.lerp(d0, d1, .3)) if K.dot(d0, d1) > -.9 else d0
            K.set_rot(m, pose, f"pauldron{Side}", D.rot_between(d0, bent), prev)
        bx = q["body_r"][0]
        pose["cape1"] = {"r": [q["cape"] - max(0.0, bx), 0, 0]}
        pose["cape2"] = {"r": [q["cape2"], 0, 0]}

    params = dict(weapon="sword", axis=wa, edge=we, pick=pick, grip=4.2, extra=extra,
                  drop=drop_to("sword", (16.0, 1.0, -4.0), (.1, 0, -1), (1, 0, .1), wa, we, pick))

    def Bk(**kw):
        return kw

    guard = {}
    H = lambda *a: unit(list(a))
    # ---- preparo do giro: silhueta LARGA, lâmina deitada atrás, base aberta e baixa
    gather = Bk(body_r=[-6, -30, 0], body_p=[0, -1.8, 0], head_r=[4, 26, 0], rh=[6.0, 21.0, -9.0], rp=[1, -.5, 0], wa=H(.8, .5, -.3),
                we=H(0, .4, .9), two=.7, lp=[-1, -.6, 0], rf=[1.6, 0, 2.4], lf=[-1.6, 0, -2.0], cape=-10.0)
    coil = Bk(body_r=[-9, -74, 4], body_p=[0, -3.4, .4], head_r=[8, 68, -3], rh=[3.4, 19.6, -9.4], rp=[1, -.6, -.2], wa=H(.58, -.02, -.81),
              we=H(0, 1, 0), two=1.0, lp=[-1, -.5, -.2], rf=[2.4, 0, 4.6], lf=[-2.4, 0, -3.4], rfy=-55.0, lfy=-12.0, cape=-22.0, cape2=-8.0)
    coil2 = Bk(**{**coil, "body_r": [-11, -82, 5], "body_p": [0, -3.9, .5], "head_r": [10, 75, -3], "wa": H(.5, .03, -.87), "cape": -26.0})
    windup_spin = lambda t: track(base, [(0, guard), (.25, gather), (.55, coil), (.82, coil2, "out"), (1.0, coil2)], t, 2.0)

    # ---- giro
    TOTAL = [-82, -30, 70, 165, 248, 312, 348, 360]
    TT = [i / 24 for i in range(7)] + [.3]
    ext = Bk(body_r=[-10, -30, 0], body_p=[0, -3.0, -1.0], head_r=[8, 26, 0], rh=[3.6, 21.6, -11.6], rp=[1, -.6, .1], wa=H(.93, -.05, -.36),
             we=H(.36, 0, .93), two=1.0, lp=[-1, -.5, 0], rf=[2.4, 0, 3.0], lf=[-2.4, 0, -3.0], cape=-28.0, cape2=-12.0)
    out_ = Bk(**{**ext, "body_r": [-14, 0, -4], "head_r": [10, 0, 2], "rh": [1.0, 21.0, -12.0], "wa": H(.2, -.08, -.98), "we": H(.98, 0, .2)})
    end_spin = Bk(body_r=[-14, 28, -5], body_p=[0, -3.6, -1.0], head_r=[10, -24, 2], rh=[-1.6, 19.0, -10.4], rp=[1, -.5, .1],
                  wa=H(-.86, -.18, -.48), we=H(.48, 0, -.87), two=1.0, lp=[-1, -.4, .3], rf=[2.4, 0, 3.0], lf=[-2.4, 0, -3.0], cape=-30.0, cape2=-18.0)

    def attack_spin(t):
        q = track(base, [(0, coil2), (2 / 24, ext, "lin"), (4 / 24, out_, "lin"), (.3, end_spin, "out")], t)
        i = max(k for k in range(len(TT)) if TT[k] <= t + 1e-4)
        total = TOTAL[i] if i == len(TT) - 1 else TOTAL[i] + (TOTAL[i + 1] - TOTAL[i]) * max(0, t - TT[i]) / (TT[i + 1] - TT[i])
        q["root_r"] = [0, total - q["body_r"][1], 0]
        hop = math.sin(math.pi * min(1, t / .3))
        q["root_p"] = [0, 1.6 * hop, 0]
        return q

    # ---- preparo da investida: silhueta ALTA, montante erguido sobre os chifres
    rise = Bk(body_r=[-10, 0, 0], body_p=[0, -2.6, .6], head_r=[8, 0, 0], rh=[5.0, 24.0, -10.0], rp=[1, -.5, 0], wa=H(.1, .98, -.15),
              we=H(1, -.1, 0), two=1.0, lp=[-1, -.4, -.2], rf=[1.2, 0, 3.4], lf=[-1.2, 0, -2.4], cape=-6.0)
    high = Bk(body_r=[9, -8, 0], body_p=[0, -1.4, 1.8], head_r=[-8, 8, 0], rh=[3.4, 39.0, -4.6], rp=[1, -.1, -.3], wa=H(.06, .93, .36),
              we=H(1, -.06, 0), two=1.0, lp=[-1, -.1, -.4], rf=[1.6, 0, 6.0], lf=[-1.2, 0, -3.6], rfy=-28.0, cape=-14.0, cape2=-6.0)
    high2 = Bk(**{**high, "body_r": [13, -10, 0], "body_p": [0, -1.0, 2.2], "rh": [3.4, 39.6, -3.4], "wa": H(.06, .84, .54), "head_r": [-12, 10, 0]})
    windup_charge = lambda t: track(base, [(0, guard), (.2, rise), (.46, high), (.7, high2, "out"), (.8, high2)], t, 2.2)

    mid = Bk(body_r=[-12, 0, 0], body_p=[0, -2.0, -3.0], head_r=[10, 0, 0], rh=[3.0, 33.0, -12.0], rp=[1, -.2, 0], wa=H(.03, .7, -.71),
             we=H(1, 0, 0), two=1.0, lp=[-1, -.2, 0], rf=[1.6, 2.0, 1.0], lf=[-1.2, 2.6, -7.0], cape=-18.0, cape2=-12.0)
    slam = Bk(body_r=[-31, 8, 0], body_p=[0, -4.6, -5.4], head_r=[24, -8, 0], rh=[2.6, 18.0, -13.6], rp=[1, -.3, .2], wa=H(-.05, -.34, -.94),
              we=H(1, -.05, 0), two=1.0, lp=[-1, -.3, .1], rf=[2.0, 0, 1.6], lf=[-1.6, 0, -9.0], cape=-12.0, cape2=-12.0)
    sunk = Bk(**{**slam, "body_r": [-35, 10, 0], "body_p": [0, -5.3, -5.4], "rh": [2.6, 16.6, -13.4], "wa": H(-.06, -.36, -.93), "cape": -4.0, "cape2": -5.0})
    attack_charge = lambda t: track(base, [(0, high2), (1 / 24, mid, "in"), (3 / 24, slam, "lin"), (.36, sunk, "out")], t)

    # ---- voltas à guarda: começam na pose exata em que o golpe parou
    solta = Bk(body_r=[-20, 6, 0], body_p=[0, -3.8, -3.0], head_r=[14, -6, 0], rh=[5.0, 19.0, -12.0], rp=[1, -.4, .1], wa=H(.18, .2, -.96),
               we=H(1, -.1, 0), two=.8, lp=[-1, -.4, .1], rf=[1.8, 0, 1.0], lf=[-1.4, 0, -5.0], cape=-10.0, cape2=-8.0)
    ergue = Bk(body_r=[-7, 2, 0], body_p=[0, -1.6, -.8], head_r=[4, -2, 0], rh=[9.0, 20.5, -9.0], rp=[1, -.3, .3], wa=H(.3, .75, -.55),
               we=H(.9, -.3, -.2), two=.2, rf=[.8, 0, .4], lf=[-.6, 0, -1.6], cape=-4.0, cape2=-2.0)
    recovery_charge = lambda t: track(base, [(0, sunk), (.125, sunk), (.3333, solta), (.5417, ergue), (.7, guard)], t, 1.8)
    freia = Bk(**{**end_spin, "body_r": [-17, 36, -6], "body_p": [0, -4.0, -.8], "head_r": [12, -30, 2], "cape": -16.0, "cape2": -10.0})

    def recovery_spin(t):
        q = track(base, [(0, end_spin), (.125, freia, "out"), (.3333, ergue), (.5, guard)], t, 1.6)
        q["root_r"] = [0, 360 - end_spin["body_r"][1] * (1 - K.ease(min(1, t / .3333), "io")), 0]
        return q

    # ---- fúria
    crouch = Bk(body_r=[-20, 0, 0], body_p=[0, -4.2, 0], head_r=[-6, 0, 0], rh=[8.0, 21.0, -10.0], lh=[-7.0, 18.0, -9.0], lp=[-1, 0, .4],
                rp=[1, 0, .4], wa=H(.5, .8, -.33), rf=[1.8, 0, 1.0], lf=[-1.8, 0, -1.0], cape=-6.0)
    roar = Bk(body_r=[14, 6, 0], body_p=[0, -1.0, 1.0], head_r=[24, -4, 0], rh=[12.6, 36.0, -2.0], rp=[1, -.2, .5], wa=H(.14, .98, -.1),
              we=H(1, -.14, 0), lh=[-16.0, 25.0, -5.0], lp=[-.4, -1, .3], rf=[2.6, 0, 2.0], lf=[-2.6, 0, -2.0], cape=-34.0, cape2=-22.0)
    shake = lambda k: {**roar, "body_r": [14 + 2 * k, 6 + 4 * k, 2 * k], "head_r": [24 - 3 * k, -4 - 5 * k, -3 * k],
                       "cape": -34.0 - 14 * k, "cape2": -22.0 + 8 * k}
    enrage = lambda t: track(base, [(0, guard), (.2083, crouch), (.5, roar), (.5417, shake(.5)), (.625, shake(-1)), (.7083, shake(1)),
                                    (.7917, roar), (1.0, guard)], t, 2.6)

    flinch = Bk(body_r=[10, 8, -4], body_p=[0, -.8, 1.4], head_r=[12, -10, -6], rh=[11.4, 20.6, -5.6], lh=[-12.8, 16.4, 1.0], cape=-10.0)
    hit = lambda t: track(base, [(0, guard), (2 / 24, flinch, "out"), (.25, guard)], t)

    stagger = Bk(body_r=[13, -6, 6], body_p=[0, -1.4, 1.6], head_r=[18, 10, 8], rh=[13.0, 22.0, -4.0], lh=[-14.0, 20.0, -2.0],
                 lf=[-.6, 0, -2.2], cape=-14.0, wa=H(.6, .75, .2))
    kneel = Bk(body_r=[-12, 4, -3], body_p=[0, -7.6, .6], head_r=[-16, -6, 4], rh=[9.0, 18.0, -10.0], rp=[1, -.2, .4], lh=[-11.6, 14.0, -5.0],
               wa=H(.35, .9, -.25), we=H(.9, -.4, -.1), rf=[.6, 0, 7.4], lf=[-1.0, 0, -3.6], rfp=-55.0, cape=-6.0)
    sag = Bk(**{**kneel, "body_r": [-19, 6, -5], "head_r": [-28, -8, 6], "body_p": [0, -8.2, .4], "rh": [10.0, 16.0, -11.0]})
    down = Bk(root_r=[-86, 0, 0], body_r=[0, 4, 0], body_p=[0, -.6, 0], head_r=[18, 44, 0], rh=[12.6, 30.0, -1.0], rp=[1, 0, .5],
              lh=[-13.4, 20.0, -.6], lp=[-1, 0, .5], rf=[1.8, .6, 2.4], lf=[-1.4, 2.0, 1.0], rfp=-40.0, lfp=-30.0, drop=1.0, cape=0.0)
    bounce = Bk(**{**down, "root_r": [-81, 0, 0]})
    death = lambda t: track(base, [(0, guard), (.2, stagger, "out"), (.46, kneel, "in"), (.7, sag), (.9583, down, "in"), (1.0417, bounce, "out"),
                                   (1.125, down, "in"), (1.2, down)], t)

    def idle_extra(q, a):
        br = (1 - math.cos(a)) / 2
        q["body_p"] = [0, -.55 * br, 0]
        q["wa"] = unit(add(wa, [.02 * math.sin(a), 0, .05 * br]))
        q["cape"] = -4.0 * br
        q["cape2"] = -3.0 * br + 1.5 * math.sin(a)

    def move_over(q, a):
        s = math.cos(a)
        q["rh"] = add(base["rh"], [0, .7 * abs(math.sin(a)), .5 * s])
        q["lh"] = [-11.8, 15.6 + .6 * abs(s), -1.0 - 5.0 * s]
        q["lp"] = [-.5, -.2, 1]
        q["cape"] = -13 - 4 * math.sin(2 * a)
        q["cape2"] = -5 - 5 * math.sin(2 * a - 1)

    st, du, Ln = 11.0, .58, .75
    humanoid_clips(m, params, {
        "windup_spin": (1.0, "hold", windup_spin), "attack_spin": (.3, "hold", attack_spin),
        "windup_charge": (.8, "hold", windup_charge), "attack_charge": (.36, "hold", attack_charge),
        "recovery_spin": (.5, "hold", recovery_spin), "recovery_charge": (.7, "hold", recovery_charge),
        "enrage": (1.0, "once", enrage), "hit": (.25, "once", hit), "death": (1.2, "hold", death),
        "idle": (2.6, "loop", idle_q(base, 2.6, amp=.8, extra=idle_extra)),
        "move": (Ln, "loop", move_q(base, Ln, st, 3.0, du, 1.8, 7, move_over))})
    capitao_duelo(m, base, params)
    K.write(m, ("windup_spin", "attack_spin", "windup_charge", "attack_charge", "enrage", "hit", "death", "idle", "move", "recovery_spin", "recovery_charge") + NOVOS, METALS)
    exporta_lamina(m, wa, {2: "attack_spin", 4: "attack_charge"})
    return m, K.measure(m, lambda c: c["bone"] == "sword", solid_pick, st / (du * Ln))


# ---------------------------------------------------------------- golpes de duelista (fendas:acao 10..20)
NOVOS = ("windup_combo", "attack_combo", "windup_finta", "attack_finta", "recuo", "windup_areia", "attack_areia",
         "assobio", "punhal", "ofegante", "aparar")
CONTRATO = (.1, .3, .35, .45, .95)  # instantes que precisam de chave exata (além da grade de 24 q/s)


def capitao_duelo(m, base, params):
    """Sabre numa mão só; alvos e direções dados no MUNDO e convertidos para o espaço do tronco."""
    piv = m.bones["body"]["pivot"]
    H = lambda *a: unit(list(a))

    def P(br=(0, 0, 0), bp=(0, 0, 0), rh=None, lh=None, wa=None, we=None, head=None, **kw):
        inv = K.mt(rot(*br))
        q = dict(body_r=list(br), body_p=list(bp), head_r=list(head) if head else [-br[0] * .7, -br[1] * .85, -br[2] * .7])
        for name, w in (("rh", rh), ("lh", lh)):
            if w is not None:
                q[name] = add(piv, mv(inv, sub(sub(w, piv), bp)))
        for name, v in (("wa", wa), ("we", we)):
            if v is not None:
                q[name] = mv(inv, unit(list(v)))
        q.update(kw)
        return q

    ini = dict(base, c1y=0.0, c2y=0.0, pk=0.0, pa=[0.0, 1.0, 0.0], manto=0.0, rp=list(base["rp"]), lp=list(base["lp"]))

    def seq(keys, lift=2.2):
        """as chaves herdam a anterior: cada uma só diz o que muda."""
        full, cur = [], {}
        for k in keys:
            cur = {**cur, **k[1]}
            full.append((k[0], dict(cur), *k[2:]))
        return lambda t: track(ini, full, t, lift)

    def arrasto(fn, length, loop=False):
        """capa atrasada: olha o corpo 0,1 s antes (torção, avanço, queda)."""
        def q_(t):
            q = dict(fn(t))
            old = fn((t - .1) % length if loop else max(0.0, t - .1))
            yaw = old["body_r"][1] - q["body_r"][1]
            adv = (old["body_p"][2] + old["root_p"][2]) - (q["body_p"][2] + q["root_p"][2])
            fall = (old["body_p"][1] + old["root_p"][1]) - (q["body_p"][1] + q["root_p"][1])
            c1y = max(-18.0, min(18.0, yaw * .3))
            flare = max(0.0, min(16.0, adv * 2.5)) + max(0.0, min(12.0, fall * 3.0)) + abs(c1y) * .4
            q["cape"] = q["cape"] - flare
            q["cape2"] = q["cape2"] - flare * .5
            q["c1y"], q["c2y"] = c1y, c1y * .55
            return q
        return q_

    # ---------- preparo do combo (e a mentira da finta)
    dip = P((-12, 6, 0), (0, -2.4, -.6), rh=(10, 21, -10), lh=(-9, 20, -8), wa=(.2, .75, -.6), we=(1, 0, 0),
            rf=[1.0, 0, 1.6], lf=[-1.0, 0, -1.8], cape=-4.0)
    meio = P((-9, -26, 2), (0, -3.0, .5), rh=(13.5, 23, -3), lh=(-7, 23, -10), wa=(.85, .5, .1), we=(0, 0, -1),
             rf=[1.6, 0, 3.6], lf=[-1.4, 0, -3.2], rfy=-30.0, cape=-12.0)
    armado = P((-10, -42, 4), (0, -3.6, 1.2), rh=(12.5, 25, 4.5), lh=(-4, 24, -12), rp=[1, -.6, .4], wa=(.56, .38, .74),
               we=(.8, 0, -.6), rf=[2.0, 0, 4.6], lf=[-1.6, 0, -4.0], rfy=-45.0, lfy=-8.0, cape=-16.0, cape2=-6.0)
    fundo = P((-13, -50, 5), (0, -4.4, 1.5), rh=(12.0, 24.5, 6.0), lh=(-3, 23, -12), wa=(.46, .34, .82))
    comum = [(0, {}), (.125, dip, "out"), (.25, meio), (.35, armado, "out")]
    w_combo = seq(comum + [(.5, fundo, "out")])
    tranco = P((-9, -30, 1), (0, -3.0, .6), rh=(13.0, 27.5, 2.0), head=(8, 31, 0))
    volta = P((-11, -44, 4), (0, -3.8, 1.3), rh=(12.5, 24.8, 4.8), head=(7, 38, -3))
    w_finta = seq(comum + [(.4167, tranco, "out"), (.4583, volta, "in"), (.5, volta)])

    # ---------- três cortes
    c1a = P((-13, -20, 2), (0, -4.2, -1.0), rh=(14, 24, -6), lh=(-11, 23, -8), rp=[1, -.6, .1], wa=(.9, .12, -.42), we=(-.4, 0, -.9),
            cape=-20.0)
    c1 = P((-16, 8, 0), (0, -4.4, -2.4), rh=(5.5, 23, -13.5), lh=(-12, 22, -2), wa=(-.06, -.04, -1), we=(-1, 0, 0),
           rfy=-20.0, lf=[-1.8, 0, -6.0])
    c1f = P((-14, 34, -4), (0, -4.2, -2.6), rh=(-3.5, 22.5, -12.5), lh=(-13, 21, 4), rp=[1, -.8, 0], wa=(-.93, -.06, -.36),
            we=(-.36, 0, .93), cape=-14.0, cape2=-8.0)
    c2arm = P((-11, 44, -5), (0, -3.8, -1.8), rh=(-5.0, 25.5, -9.5), lh=(-13.5, 22, 6), wa=(-.8, .3, .52), we=(0, 0, -1), cape=-18.0)
    c2a = P((-13, 20, -2), (0, -4.2, -2.6), rh=(-1.0, 24, -13.5), lh=(-13, 23, 2), rp=[1, -.7, .2], wa=(-.8, .06, -.6), we=(.6, 0, -.8))
    c2 = P((-15, -6, 1), (0, -4.4, -3.2), rh=(7.0, 24, -14), lh=(-13, 22, 0), rp=[1, -.6, .1], wa=(.08, .02, -1), we=(1, 0, 0),
           rf=[1.8, 0, -1.0])
    c2f = P((-9, -32, 4), (0, -3.6, -2.6), rh=(14.5, 27, -7), lh=(-9, 22, -10), wa=(.93, .24, -.27), we=(.27, 0, .96), cape=-22.0)
    sobe = P((2, -24, 3), (0, -2.4, -1.0), rh=(12.5, 34, -1), lh=(-9, 24, -11), rp=[1, -.2, .3], wa=(.42, .82, .38), we=(0, .4, -.9),
             cape=-10.0, cape2=-4.0)
    topo = P((11, -20, 2), (0, -1.0, .8), rh=(10.5, 38.5, 0), lh=(-9, 29, -12), rp=[1, -.1, -.1], wa=(.16, .6, .79), we=(0, .8, -.6),
             head=(-2, 17, 0), cape=-8.0)
    topo2 = P((13, -22, 2), (0, -.8, 1.0), rh=(10.5, 39, .8), wa=(.16, .48, .86), lf=[-1.8, 0, -8.5])
    desce = P((-6, -4, 0), (0, -2.8, -2.4), rh=(8.0, 35, -10), lh=(-12, 25, -5), wa=(.04, .8, -.6), we=(0, -.6, -.8))
    c3 = P((-22, 8, -1), (0, -4.6, -4.4), rh=(5.0, 26, -15), lh=(-13.5, 21, 3), rp=[1, -.5, 0], wa=(-.03, .02, -1), we=(0, -1, 0),
           head=(20, -7, 0), cape=-10.0, cape2=-8.0)
    fim = P((-25, 14, -3), (0, -6.0, -4.0), rh=(5.0, 17.5, -17), lh=(-14, 20, 6), wa=(-.08, -.46, -.88), we=(0, -.88, .46),
            head=(22, -12, 2), cape=-30.0, cape2=-20.0)
    assenta = P((-27, 15, -3), (0, -6.4, -4.0), rh=(5.0, 16.6, -17), wa=(-.09, -.48, -.87), cape=-6.0, cape2=-4.0)
    a_combo = seq([(0, fundo), (1 / 24, c1a, "in"), (.1, c1, "lin"), (4 / 24, c1f, "lin"), (.25, c2arm, "out"), (.3333, c2arm),
                   (9 / 24, c2a, "in"), (.45, c2, "lin"), (13 / 24, c2f, "lin"), (.6667, sobe, "io"), (.7917, topo, "out"),
                   (.875, topo2), (.9167, desce, "in"), (.95, c3, "lin"), (1.0417, fim, "out"), (1.2, assenta, "out")])

    # ---------- estocada da finta
    puxa = P((-12, -30, 3), (0, -4.0, -1.0), rh=(12.5, 24, .5), lh=(-6, 24, -11), wa=(.55, .12, -.82), we=(.8, 0, .55),
             rf=[1.8, 1.4, -3.0], lf=[-1.6, 1.6, -1.5], cape=-20.0)
    estoca = P((-24, 30, -5), (0, -5.6, -6.6), rh=(4.5, 24.5, -18), lh=(-14, 25, 8), rp=[1, -.7, 0], wa=(-.03, 0, -1), we=(0, -1, 0),
               head=(22, -26, 3), rf=[.4, 0, -11.5], lf=[-1.6, 0, 1.0], rfy=0.0, lfy=-35.0, cape=-14.0, cape2=-12.0)
    estica = P((-26, 34, -5), (0, -5.9, -7.2), rh=(4.0, 24.2, -19.5))
    crava = P((-25, 33, -5), (0, -5.8, -7.0), rh=(4.0, 24.0, -19.0), cape=-10.0, cape2=-6.0)
    a_finta = seq([(0, volta), (1 / 24, puxa, "in"), (.1, estoca, "lin"), (.1667, estica, "out"), (.3333, crava), (.45, crava)], 3.0)

    # ---------- salto para trás
    carga = P((-20, 0, 0), (0, -5.2, -.6), rh=(10.5, 19, -10), lh=(-11, 19, -8), wa=(.25, .2, -.95), we=(1, 0, 0),
              cape=-4.0)
    voo = P((-30, -8, 0), (0, -4.0, 2.4), rh=(11.5, 20, -11), lh=(-14, 24, -6), wa=(.35, .28, -.9), head=(30, 6, 0),
            rf=[2.0, 5.0, -4.5], lf=[-2.0, 3.6, -.5], rfp=-10.0, lfp=-30.0, root_p=[0, 4.0, 1.0], cape=-20.0, cape2=-8.0, manto=.85)
    queda = P((-34, -10, 0), (0, -6.6, 2.0), rh=(11.5, 17, -12), lh=(-13.5, 16, -6), wa=(.3, .18, -.94), head=(34, 8, 0),
              rf=[3.0, 0, -4.6], lf=[-3.0, 0, 4.6], rfp=0.0, lfp=0.0, root_p=[0, 0, 0], cape=-20.0, cape2=-10.0, manto=1.0)
    fica = P((-30, -10, 0), (0, -6.0, 1.6), rh=(11.5, 18, -12), cape=-18.0, cape2=-10.0, manto=.75)
    recuo = seq([(0, {}), (2 / 24, carga, "out"), (5 / 24, voo, "out"), (8 / 24, queda, "in"), (.45, fica, "out")], 0.0)

    # ---------- areia
    atras = dict(rh=(12.5, 18, 8), wa=(.3, .22, .93), we=(0, 1, -.2), rp=[1, -.2, .6])
    abaixa = P((-24, -8, 0), (0, -4.4, -1.0), lh=(-10, 13, -10), lp=[-1, 0, .3], rf=[2.0, 0, 3.6], lf=[-1.8, 0, -4.4], cape=-18.0,
               head=(24, 7, 0), **atras)
    pega = P((-42, -26, 9), (0, -7.4, -2.0), lh=(-14, 2.4, -11.5), head=(42, 12, -4), cape=-8.0,
             **{**atras, "rh": (12.5, 17, 7)})
    raspa = P((-43, -20, 10), (0, -7.6, -1.8), lh=(-15, 2.2, -7.0), head=(42, 6, -5), **{**atras, "rh": (12.5, 17, 7)})
    junta = P((-36, 14, 2), (0, -6.8, -.8), lh=(-16, 9, -2.0), head=(34, -12, 0), cape=-16.0, **atras)
    w_areia = seq([(0, {}), (.1667, abaixa, "out"), (.3333, pega, "in"), (.4167, raspa), (.5417, junta, "out"), (.6, junta)])
    lanca_b = P((-30, 2, 0), (0, -5.6, -2.0), lh=(-17, 13, -7), lp=[-1, -.3, .3], head=(28, -2, 0), **atras)
    lanca = P((-16, -26, -2), (0, -4.0, -4.6), lh=(-12, 23.5, -17), lp=[-1, -.5, 0], head=(14, 22, 2), lf=[-1.8, 0, -7.0],
              cape=-12.0, cape2=-6.0, **{**atras, "rh": (14, 20, 7)})
    leque = P((-12, -38, -3), (0, -3.6, -4.6), lh=(0.0, 30, -15), lp=[-.6, -1, 0], head=(10, 32, 3), **{**atras, "rh": (14.5, 21, 6)})
    fimleque = P((-12, -40, -3), (0, -3.8, -4.4), lh=(2.0, 27.5, -12), cape=-6.0, cape2=-4.0)
    a_areia = seq([(0, junta), (1 / 24, lanca_b, "in"), (.1, lanca, "lin"), (4 / 24, leque, "lin"), (.3, fimleque, "out"), (.4, fimleque)])

    # ---------- assobio
    def boca(br, bp, hr):
        """dedos na boca, na pose dada."""
        neck = m.bones["head"]["pivot"]
        local = add(neck, mv(rot(*hr), [-1.3, .3, -7.0]))
        return add(add(piv, mv(rot(*br), sub(local, piv))), bp)

    solto = dict(rh=(13, 18.5, -4), wa=(.55, -.3, -.78), we=(.8, .2, .55), rp=[1, -.2, .5])
    sobe_mao = P((-6, 8, 0), (0, -1.6, 0), lh=(-6, 28, -12), lp=[-1, -.8, 0], head=(4, -6, 0), rf=[1.4, 0, 1.2], lf=[-1.4, 0, -1.4],
                 cape=-6.0, **solto)
    nos_dedos = P((4, 12, -2), (0, -1.0, .6), lh=boca((4, 12, -2), (0, -1.0, .6), (24, -6, -4)), head=(24, -6, -4), **solto)
    sopra = P((13, 16, -3), (0, .2, 1.2), lh=boca((13, 16, -3), (0, .2, 1.2), (37, -10, -6)), head=(37, -10, -6), cape=-14.0,
              **{**solto, "rh": (14, 20, -1)})
    trina = P((11, 15, -3), (0, -.3, 1.1), lh=boca((11, 15, -3), (0, -.3, 1.1), (33, 4, -2)), head=(33, 4, -2), **{**solto, "rh": (14, 20, -1)})
    assobio = seq([(0, {}), (.125, sobe_mao), (.25, nos_dedos, "out"), (.375, sopra, "out"), (.5, trina), (.625, sopra),
                   (.75, trina), (.9, sopra)])

    # ---------- punhal
    cinto = P((-12, 4, 0), (0, -2.6, 0), lh=(-10, 19, -8), lp=[-1, 0, .6], rh=(12.5, 19, -6), wa=(.6, .15, -.78), we=(.8, 0, .6),
              head=(8, -3, 0), rf=[1.6, 0, 3.0], lf=[-1.4, 0, -3.0], cape=-6.0, pk=1.0, pa=(0, .2, -1))
    arma = P((6, 34, -4), (0, -2.0, 1.2), lh=(-13, 35, 3), lp=[-1, -.2, -.2], rh=(13, 18.5, -8), wa=(.6, -.2, -.77),
             head=(-4, -30, 3), rf=[1.8, 0, 3.6], lf=[-1.6, 0, -5.0], cape=-10.0, pa=(0, .75, .66))
    solta = P((-18, -30, 3), (0, -4.0, -3.6), lh=(-5.5, 28, -18.5), lp=[-1, -.6, 0], rh=(14, 21, 4), wa=(.5, .1, .86), we=(0, 1, 0),
              head=(17, 26, -2), lf=[-1.8, 0, -7.0], cape=-28.0, cape2=-16.0, pa=(0, -.05, -1))
    corta = P((-24, -38, 4), (0, -4.8, -4.0), lh=(1.0, 20, -15), lp=[-1, 0, -.2], head=(22, 32, -3), pk=0.0)
    para = P((-24, -38, 4), (0, -4.9, -4.0), lh=(1.0, 18.5, -13), head=(22, 32, -3), cape=-6.0, cape2=-4.0)
    punhal_fn = seq([(0, {}), (.125, cinto, "out"), (.2083, arma, "out"), (.25, arma), (.3, solta, "in"), (.375, corta, "out"),
                     (.55, para, "out")])

    def punhal_q(t):
        q = punhal_fn(t)
        q["pk"] = 1.0 if .07 <= t <= .3 + 1e-6 else 0.0  # aparece na mão e some ao soltar (o projétil é do script)
        return q

    # ---------- ofegante: sabre fincado, peito subindo (laço)
    ponta = [15.0, .4, -28.0]

    def ofegante(t):
        a = 2 * math.pi * t / .8  # duas respirações por ciclo
        br = (1 - math.cos(a)) / 2
        s = math.sin(2 * math.pi * t / 1.6)
        mao = [9.0 + .15 * s, 22.0 + .25 * br, -11.0]
        eixo = unit(sub(ponta, mao))
        q = P((-31 + 11 * br, 8 + 3 * s, -3), (0, -6.0 + 1.9 * br, -2.0 + .5 * br), rh=mao, lh=(-7.0, 13.0 + .8 * br, -8.5), wa=eixo,
              we=(1, 0, 0), head=(-6 + 22 * br, -7 - 6 * s, 3 * s), rp=[1, -.3, .3], lp=[-1, .1, .5], rf=[2.6, 0, 2.6], lf=[-2.6, 0, -3.0],
              rfy=-16.0, lfy=12.0, cape=-8.0 - 5 * br, cape2=-4.0 - 4 * br)
        return {**ini, **q}

    # ---------- aparar e empurrar
    def guarda_alta(rh, wa, **kw):
        meio_lamina = add(rh, unit(list(wa)), 13.0)
        return dict(rh=rh, wa=wa, lh=add(meio_lamina, [0, -.6, 2.2]), **kw)

    atravessa = P((-8, -10, 3), (0, -3.6, .6), **guarda_alta((9.5, 24, -12), (-.93, .36, -.08), we=(0, 0, -1), rp=[1, -.7, .2],
                  lp=[-1, -.7, 0]), head=(8, 9, -2), rf=[1.8, 0, 3.4], lf=[-1.6, 0, -3.6], cape=-14.0)
    cede = P((-2, -16, 4), (0, -4.6, 2.0), **guarda_alta((10, 23.5, -9.5), (-.92, .39, -.04)), head=(5, 14, -3), cape=-4.0)
    empurra = P((-22, 6, -2), (0, -4.0, -4.6), **guarda_alta((9.5, 25, -17.5), (-.95, .3, -.1)), head=(20, -5, 2),
                lf=[-1.8, 0, -8.0], cape=-12.0, cape2=-8.0)
    firma = P((-20, 5, -2), (0, -4.2, -4.2), **guarda_alta((9.5, 24.6, -16.5), (-.94, .32, -.1)), head=(18, -4, 2), cape=-8.0, cape2=-4.0)
    aparar = seq([(0, {}), (2 / 24, atravessa, "out"), (5 / 24, cede, "out"), (.25, cede), (.3, empurra, "in"), (.375, firma, "out"),
                  (.5, firma)])

    clipes = {"windup_combo": (.5, "hold", w_combo), "attack_combo": (1.2, "hold", a_combo), "windup_finta": (.5, "hold", w_finta),
              "attack_finta": (.45, "hold", a_finta), "recuo": (.45, "hold", recuo), "windup_areia": (.6, "hold", w_areia),
              "attack_areia": (.4, "hold", a_areia), "assobio": (.9, "hold", assobio), "punhal": (.55, "hold", punhal_q),
              "ofegante": (1.6, "loop", ofegante), "aparar": (.5, "hold", aparar)}
    assert tuple(clipes) == NOVOS

    antigo = params["extra"]

    def extra(m, pose, prev, q, fore_r, fore_l):
        if "sword" in prev:  # a lâmina tem dois fios: usa o lado que gira menos entre um quadro e outro
            rest = m.bones["sword"]["rest"]
            antes = K.euler(add(rest, prev["sword"]["r"]))
            a_, b_ = pose["sword"], {}
            held(m, b_, prev, "sword", fore_r, params["axis"], params["edge"], q["wa"], [-v for v in q["we"]])
            if K.angle(antes, K.euler(add(rest, b_["sword"]["r"]))) < K.angle(antes, K.euler(add(rest, a_["r"]))):
                pose["sword"] = b_["sword"]
        antigo(m, pose, prev, q, fore_r, fore_l)
        for bone, k in (("cape1", "c1y"), ("cape2", "c2y")):
            pose[bone]["r"] = [pose[bone]["r"][0], q.get(k, 0.0), 0]
        k = q.get("manto", 0.0)
        if k > 0:  # capa jogada para a frente pelo ombro esquerdo, como um biombo
            BM = rot(*q["body_r"])
            M1 = K.euler(pose["cape1"]["r"])
            desce = unit(K.lerp(mv(M1, [0, -1, 0]), mv(K.mt(BM), unit([-.62, -.3, -.72])), k))
            largo = unit(K.lerp(mv(M1, [1, 0, 0]), mv(K.mt(BM), [.2, 1, -.1]), k))
            K.set_rot(m, pose, "cape1", K.orient([0, -1, 0], [1, 0, 0], desce, largo), prev)
            pose["cape1"]["p"] = [-7.0 * k, -3.0 * k, -2.5 * k]
        for bone in ("cape2", "cape1") if k > 0 else ("cape1", "cape2"):
            settle(m, pose, bone)
        if q.get("pk", 0) > .5:
            M, t = m.world(pose)["leftForearm"]
            mao = K.xform((M, t), m.limbs["left"]["ha"])
            eixo = unit(q["pa"])
            K.place(m, pose, prev, "punhal", D.rot_between([0, 1, 0], eixo), add(mao, eixo, 2.2))

    grade = K.times
    K.times = lambda length: sorted(set(grade(length)) | {t for t in CONTRATO if t < length})
    try:
        for nome, (length, loop, fn) in clipes.items():
            # a volta de um laço e o sabre fincado não passam pelo "erguer a arma do chão"
            pick = (lambda c: False) if nome == "ofegante" else params["pick"]
            par = dict(params, extra=extra, pick=pick)
            lote = {nome: (length, loop, arrasto(fn, length, loop == "loop"))}
            humanoid_clips(m, par, lote)  # attack_x continua os ângulos de windup_x
    finally:
        K.times = grade


def exporta_lamina(m, wa, golpes):
    """Caminho da lâmina (meio e ponta) para o rastro no jogo, em blocos: [direita, cima, frente] de cada ponto."""
    piv = m.bones["sword"]["pivot"]
    out = {}
    for acao, clip in golpes.items():
        out[acao] = []
        for t, pose, q in m.clips[clip][2]:
            w = m.world(pose)
            pts = [K.xform(w["sword"], add(piv, wa, d)) for d in (12.0, 30.0)]
            out[acao].append([round(t, 4)] + [round(v / 16, 3) for p in pts for v in (p[0], p[1], -p[2])])
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "capitao_bandido.lamina.json"), "w") as f:
        json.dump(out, f)


BUILDERS = {"bandido_raso": raso, "bandido_arqueiro": arqueiro, "capitao_bandido": capitao}


def main():
    report = {}
    for name in (sys.argv[1:] or BUILDERS):
        m, meas = BUILDERS[name]()
        report[name] = meas
        for clip, v in meas.items():
            print(f"  {clip:14s}", json.dumps(v, ensure_ascii=False))
    out = os.environ.get("BANDIDOS_REPORT")
    if out:
        with open(out, "w") as f:
            json.dump(report, f, indent=1)


if __name__ == "__main__":
    main()
