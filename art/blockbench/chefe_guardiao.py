#!/usr/bin/env python3
"""guardiao_gelo: golem de gelo rachado com elmo de chifres, núcleo ciano e espadão de cristal.
Alvo: docs/concept/ref_raw/enemy_ice_guardian_1.webp. Frente = -Z, direita do chefe = +X."""
import math
import sys

sys.dont_write_bytecode = True
import chefes_kit as C
from chefes_kit import (Boss, add, bake, bevel, dot, ease, euler, flat, gait, lerp, lit, mmul, mt, mv, per, rnd,
                        rot, rot_between, set_rot, sub, tone, track, unit, hexc, wave)
import bandidos_kit as K
import chefe_guardiao_golpes as golpes


# ================================================================ pintura
def ice(h, crack="55708a", cells=60):
    """placa de gelo-pedra: facetas em 3 valores, rachaduras poligonais e quina acesa."""
    c, k = hexc(h), hexc(crack)

    def p(f, u, v, W, H, s):
        n = max(2, W * H // cells)
        pts = [(rnd(s, f, i, "x") * W, rnd(s, f, i, "y") * H, i) for i in range(n)]
        d = sorted((math.hypot(u + .5 - x, v + .5 - y), i) for x, y, i in pts)
        val = (-.07, .0, .09, -.02)[int(rnd(s, f, d[0][1], "t") * 4)]
        col = tone(c, val)
        if len(d) > 1 and d[1][0] - d[0][0] < .85 and W > 3 and H > 3 and rnd(s, f, d[0][1], d[1][1]) < .8:
            col = tone(k, .1 * rnd(s, u, v))
        elif len(d) > 1 and d[1][0] - d[0][0] < 1.8 and W > 3 and H > 3:
            col = tone(col, .16)
        return bevel(col, f, u, v, W, H, .42, -.34)
    return p


def crystal(h="bfeeff", deep="4fb4da", glow=.0):
    """cristal da lâmina: veios diagonais claros, núcleo mais fundo, fio branco."""
    c, d = hexc(h), hexc(deep)

    def p(f, u, v, W, H, s):
        k = (u * 2 + v + s) % 9
        col = lerp(list(d), list(c), min(1, abs(u - (W - 1) / 2) / max(1, W / 2) + .15))
        col = tuple(round(x) for x in col)
        if k < 2:
            col = tone(col, .35)
        elif k == 5:
            col = tone(col, -.22)
        if u == 0 or v == 0:
            col = tone(col, .5)
        elif u == W - 1:
            col = tone(col, -.2)
        if glow and abs(u - (W - 1) / 2) < max(.6, W * glow):
            return (tone(hexc("8ff4ff"), .25 if k < 3 else 0), True)
        return col
    return p


PLATE = ice("c2dbf2", "5a7ca2")
PLATE_L = ice("eaf6ff", "7ea3c8")
PLATE_M = ice("85a8cc", "385578")
PLATE_D = ice("58779c", "243a58")
JOINT = flat("26303f", .09, 2, .18, -.3)
HORN = ice("e6eef4", "90a6ba", 60)


# ================================================================ modelo
SIDES = (("r", "right", 1), ("l", "left", -1))


def build():
    m = Boss("guardiao_gelo")
    m.skeleton(hip=(5.4, 21, .5), knee=(7.2, 12.4, -2.2), ankle=(8, 4.2, .2), neck=(0, 39, -3),
               shoulder=(12.5, 36.5, .5), elbow=(16.5, 28, 1.5), hand=(16.5, 19, -3))
    m.bone("core", "body", (0, 32.5, -6))
    for _, side, s in SIDES:
        m.bone(f"pauldron_{side[0]}", "body", (12.5 * s, 38, 0))
    m.bone("spear", "rightForearm", (16.5, 19, -3))

    # ---------------- pés e pernas
    for _, side, s in SIDES:
        leg, shin, foot = f"{side}Leg", f"{side}Shin", f"{side}Foot"
        S = side[0]
        m.seg(leg, f"coxa_junta{S}", (5.4 * s, 21.5, .5), (7.2 * s, 12.4, -2.2), 4.6, 4.6, JOINT)
        m.seg(leg, f"coxa{S}", (5.8 * s, 20.0, .0), (7.0 * s, 13.8, -1.8), 7.4, 7.2, PLATE_M, ext=.2)
        m.cb(leg, f"coxa_placa{S}", (8.4 * s, 18.2, -2.6), (4.6, 6.2, 3.6), PLATE, [-14, 0, -12 * s])
        m.cb(shin, f"joelho{S}", (7.4 * s, 12.6, -5.2), (5.8, 5.4, 3.6), PLATE_L, [-6, 0, 8 * s])
        m.seg(shin, f"canela_junta{S}", (7.2 * s, 12.4, -2.2), (8 * s, 4.6, .2), 4.4, 4.4, JOINT)
        m.seg(shin, f"canela{S}", (7.3 * s, 11.0, -2.0), (8 * s, 4.4, -.2), 7.6, 7.4, PLATE, ext=.3)
        m.cb(shin, f"canela_aba{S}", (8 * s, 6.9, -.4), (9.0, 3.2, 8.2), PLATE_M)
        m.cb(shin, f"canela_tras{S}", (7.6 * s, 9.4, 3.0), (5.0, 5.0, 2.4), PLATE_D, [12, 0, 0])
        m.cb(foot, f"pe{S}", (8 * s, 2.0, -.8), (9.4, 4.0, 10.0), PLATE_M)
        m.cb(foot, f"pe_bico{S}a", (5.9 * s, 1.5, -7.0), (4.4, 3.0, 3.0), PLATE_L)
        m.cb(foot, f"pe_bico{S}b", (10.4 * s, 1.3, -6.6), (4.0, 2.6, 2.6), PLATE)
        m.cb(foot, f"pe_dorso{S}", (8 * s, 4.4, -2.4), (6.4, 2.0, 5.0), PLATE_L, [-8, 0, 0])

    # ---------------- quadril, cintura, abdome
    b = "body"
    m.cb(b, "quadril", (0, 21.2, .4), (11.0, 5.0, 7.6), JOINT)
    m.cb(b, "cinto", (0, 23.2, .2), (13.4, 2.6, 8.8), PLATE_D)
    m.cb(b, "cinto_fecho", (0, 23.2, -4.6), (4.6, 3.4, 1.6), PLATE_L)
    m.cb(b, "tassete_f", (0, 17.8, -4.4), (6.2, 8.0, 3.0), PLATE, [-6, 0, 0])
    m.cb(b, "tassete_fp", (0, 14.6, -5.0), (4.0, 2.6, 2.4), PLATE_M, [-6, 0, 0])
    for _, side, s in SIDES:
        S = side[0]
        m.cb(b, f"tassete{S}", (7.6 * s, 20.0, -1.4), (3.4, 6.4, 6.6), PLATE_M, [0, 0, 10 * s])
        m.cb(b, f"tassete_t{S}", (4.4 * s, 19.0, 4.4), (5.0, 6.4, 2.2), PLATE_D, [10, 0, 4 * s])
    m.cb(b, "ventre", (0, 26.6, .6), (10.6, 6.4, 8.0), JOINT)
    m.cb(b, "abdome_a", (0, 26.2, -3.9), (5.4, 3.4, 2.0), PLATE_M)
    for _, side, s in SIDES:
        S = side[0]
        m.cb(b, f"abdome{S}", (4.9 * s, 26.8, -2.8), (3.8, 4.4, 3.0), PLATE_D, [0, -18 * s, 8 * s])

    # ---------------- peito em placas em volta do núcleo
    m.cb(b, "tronco", (0, 34.0, 1.0), (18.0, 11.0, 9.0), PLATE_D)
    m.cb(b, "soquete", (0, 32.5, -4.2), (9.0, 9.0, 2.4), flat("1e3346", .1))
    for _, side, s in SIDES:
        S = side[0]
        m.cb(b, f"peito_sup{S}", (6.4 * s, 37.2, -4.8), (9.6, 6.6, 5.4), PLATE_L, [8, -10 * s, 9 * s])
        m.cb(b, f"peito_lat{S}", (8.0 * s, 31.6, -3.8), (6.2, 6.4, 4.6), PLATE, [0, -14 * s, -6 * s])
        m.cb(b, f"peito_inf{S}", (4.4 * s, 28.6, -4.8), (6.4, 4.2, 4.0), PLATE, [-6, -8 * s, 22 * s])
        m.cb(b, f"costela{S}", (9.6 * s, 28.6, .0), (3.2, 4.6, 6.6), PLATE_M, [0, 0, -14 * s])
        m.cb(b, f"trapezio{S}", (7.0 * s, 40.2, 1.0), (7.0, 3.4, 8.0), PLATE, [0, 0, -14 * s])
    m.cb(b, "peito_cima", (0, 37.8, -5.0), (3.6, 2.8, 3.2), PLATE_M)
    m.cb(b, "peito_baixo", (0, 27.8, -5.4), (3.4, 2.6, 2.6), PLATE_M)
    m.cb(b, "gola", (0, 40.2, -2.4), (9.4, 2.4, 8.4), PLATE_M)
    # costas
    m.cb(b, "costas", (0, 35.0, 6.0), (15.0, 10.4, 3.6), PLATE_M)
    m.cb(b, "costas_corcova", (0, 40.4, 5.0), (10.6, 4.6, 5.6), PLATE, [-16, 0, 0])
    m.cb(b, "costas_baixo", (0, 28.0, 5.2), (9.0, 5.0, 2.6), PLATE_D)
    for i, (x, y, tx, ty, tz, w) in enumerate(((0, 41, 0, 47, 12.0, 4.0), (5, 39, 7.5, 43, 11.5, 3.2),
                                             (-5, 39, -8.0, 42, 10.5, 3.2), (2.5, 33, 4, 36, 13.0, 3.0),
                                             (-3, 32, -5.5, 33, 12.0, 2.8))):
        m.spike(b, f"gelo_costas{i}", (x, y, 5.6), (tx, ty, tz), w, crystal("d6f4ff", "6fbfe0"))

    # núcleo: cristal aceso e lascas irradiando
    core_p = lit("2fd6ea", "e8ffff")
    m.cb("core", "nucleo", (0, 32.5, -6.6), (5.8, 5.8, 3.0), core_p, [0, 0, 45])
    m.cb("core", "nucleo_c", (0, 32.5, -8.3), (3.0, 3.0, 1.2), lit("9ff8ff", "ffffff"))
    for i, (a, ln) in enumerate(((20, 4.2), (90, 3.4), (160, 4.2), (215, 3.0), (270, 3.6), (325, 3.0))):
        ca, sa = math.cos(math.radians(a)), math.sin(math.radians(a))
        m.cb("core", f"fenda{i}", (ca * 5.0, 32.5 + sa * 5.0, -6.9), (ln, 1.3, 1.0), lit("35c8e4", "8ff4ff"),
             [0, 0, a])

    # ---------------- cabeça: elmo com fenda em T e chifres em U
    h = "head"
    m.cb(h, "cranio", (0, 43.4, -3.4), (8.4, 8.4, 7.6), flat("161e2b", .08))
    m.cb(h, "elmo_topo", (0, 48.0, -3.6), (10.8, 3.0, 9.6), PLATE_L)
    m.cb(h, "elmo_cimo", (0, 50.0, -3.0), (6.6, 1.8, 7.0), PLATE)
    m.cb(h, "elmo_crista", (0, 49.4, -6.6), (2.6, 4.0, 4.0), PLATE_L, [14, 0, 0])
    m.cb(h, "elmo_nuca", (0, 43.6, 1.0), (10.4, 8.6, 2.2), PLATE_M)
    m.cb(h, "elmo_queixo", (0, 38.8, -6.4), (5.8, 2.2, 3.4), PLATE)
    m.cb(h, "nasal", (0, 43.8, -8.2), (1.8, 5.4, 1.8), PLATE_L)
    for _, side, s in SIDES:
        S = side[0]
        m.cb(h, f"sobrolho{S}", (3.0 * s, 46.6, -8.2), (5.4, 2.2, 2.6), PLATE_L, [0, 0, 11 * s])
        m.cb(h, f"face{S}", (3.9 * s, 41.6, -7.6), (3.2, 6.2, 2.4), PLATE, [0, -10 * s, -6 * s])
        m.cb(h, f"elmo_lado{S}", (5.0 * s, 44.0, -3.4), (1.8, 7.6, 8.4), PLATE_M)
        m.cb(h, f"olho{S}", (2.6 * s, 44.3, -8.9), (3.0, 1.5, 1.0), lit("2fe0ff", "d0ffff"), [0, 0, 11 * s])
        horn = [(5.2 * s, 45.6, -3.4), (9.4 * s, 45.8, -3.8), (11.8 * s, 49.0, -4.2), (11.6 * s, 53.4, -4.6),
                (9.2 * s, 57.0, -5.0)]
        m.cb(h, f"chifre_base{S}", (6.0 * s, 45.8, -3.4), (2.6, 5.2, 5.2), PLATE_D)
        for i, w in enumerate((4.4, 3.8, 3.0, 1.9)):
            m.seg(h, f"chifre_{S}{i}", horn[i], horn[i + 1], w, w, HORN, ext=1.0 if i < 3 else .3)
    for c in m.cubes:  # cabeça projetada à frente dos ombros
        if c["bone"] == "head":
            d = (0, .8, -3.6)
            c["frm"] = [a + b for a, b in zip(c["frm"], d)]
            c["to"] = [a + b for a, b in zip(c["to"], d)]
            if c["pivot"]:
                c["pivot"] = [a + b for a, b in zip(c["pivot"], d)]

    # ---------------- ombreiras, braços e punhos
    for _, side, s in SIDES:
        S = side[0]
        pa, arm, fore = f"pauldron_{S}", f"{side}Arm", f"{side}Forearm"
        m.cb(pa, f"ombro{S}", (17.0 * s, 38.6, .4), (11.4, 9.6, 12.2), PLATE_L, [0, 0, -15 * s])
        m.cb(pa, f"ombro_cima{S}", (17.2 * s, 44.0, .2), (8.4, 4.0, 9.4), PLATE, [0, 12 * s, -22 * s])
        m.cb(pa, f"ombro_aba{S}", (21.0 * s, 34.2, .2), (4.6, 5.2, 10.0), PLATE_M, [0, 0, 8 * s])
        m.spike(pa, f"ombro_gelo{S}", (16.0 * s, 42.0, 3.8), (19.8 * s, 49.0, 7.4), 2.8, crystal("d6f4ff", "6fbfe0"))
        m.seg(arm, f"braco_junta{S}", (12.5 * s, 36.5, .5), (16.5 * s, 28, 1.5), 4.6, 4.6, JOINT)
        m.seg(arm, f"braco{S}", (13.8 * s, 33.8, .7), (15.9 * s, 29.4, 1.3), 7.0, 7.2, PLATE_M, ext=.6)
        m.cb(fore, f"cotovelo{S}", (17.0 * s, 28.2, 3.6), (4.4, 4.4, 3.2), PLATE_D, [20, 0, 0])
        m.seg(fore, f"ante_junta{S}", (16.5 * s, 28, 1.5), (16.5 * s, 19, -3), 4.6, 4.6, JOINT)
        m.seg(fore, f"ante{S}", (16.6 * s, 27.2, 1.0), (16.6 * s, 21.6, -1.8), 8.6, 8.8, PLATE, ext=.4)
        m.seg(fore, f"ante_punho{S}", (16.6 * s, 23.0, -1.0), (16.6 * s, 20.8, -2.2), 9.8, 10.0, PLATE_L, ext=.4)
        m.cb(fore, f"ante_placa{S}", (21.0 * s, 24.8, -.2), (1.8, 5.6, 5.4), PLATE_L, [26, 0, 0])
        m.cb(fore, f"mao{S}", (16.6 * s, 17.4, -3.6), (7.0, 5.4, 6.8), PLATE_M)
        for i, dx in enumerate((-2.4, 0, 2.4)):
            m.cb(fore, f"dedo{S}{i}", (16.6 * s + dx, 16.2, -7.2), (2.1, 4.2, 2.0), PLATE_L if i != 1 else PLATE)
        m.cb(fore, f"polegar{S}", (12.8 * s, 17.6, -4.8), (2.0, 2.6, 3.8), PLATE_D)

    # ---------------- espadão de cristal (ao longo de -Y a partir da mão; o repouso o inclina)
    g = (16.5, 19.0, -3.0)
    sp = "spear"

    def sb(name, y0, y1, w, d, paint, x=0.0, rz=0.0):
        """caixa na lâmina: y = distância a partir da mão; w no plano de corte (X)."""
        c = (g[0] + x * 1.25, g[1] - (y0 + y1) / 2, g[2])
        m.cb(sp, name, c, (w * (1.3 if y0 >= 6 else 1.0), y1 - y0, d * 1.2), paint, [0, 0, rz] if rz else None)

    sb("cabo", -5.0, 3.4, 1.8, 1.8, flat("27405a", .1))
    sb("pomo", -8.0, -4.6, 3.0, 3.0, crystal("9fe4f5", "2f8fbe", .2))
    sb("guarda", 3.6, 6.2, 9.4, 3.4, PLATE_D)
    for s, S in ((1, "a"), (-1, "b")):
        sb(f"guarda_ponta{S}", 4.6, 8.8, 2.6, 2.6, crystal("e2f8ff", "6fbfe0"), x=4.8 * s, rz=-28 * s)
    sb("lamina_a", 6.0, 14.0, 5.4, 2.2, crystal("cdf2ff", "54acd4", .1))
    sb("lamina_b", 13.0, 23.0, 6.8, 2.0, crystal("d8f6ff", "5fbade", .1))
    sb("lamina_c", 22.0, 28.0, 4.8, 1.8, crystal("e4faff", "70c6e6", .12))
    sb("ponta_a", 27.0, 31.0, 2.8, 1.5, crystal("f0fdff", "8fd8f0"))
    sb("ponta_b", 30.0, 33.6, 1.3, 1.1, crystal("ffffff", "bfeeff"))
    for i, (y, x, rz, ln, w) in enumerate(((9, 3.4, 140, 5.4, 2.4), (16, -4.4, 222, 6.4, 2.8), (20, 4.4, 138, 5.6, 2.4),
                                         (11, -3.4, 218, 4.0, 2.0), (25, -3.0, 215, 4.2, 1.8))):
        c = (g[0] + x * 1.35, g[1] - y + 1.0, g[2])
        m.cb(sp, f"farpa{i}", c, (w * 1.15, ln * 1.2, 1.6), crystal("ecfbff", "7accec"), [0, 0, rz])
    m.bones["spear"]["rest"] = [round(v, 2) for v in C.to_euler(rot_between([0, -1, 0], unit([.27, -.56, -.79])))]
    return m


# ================================================================ pose
BLADE = 32.0

BASE = dict(root_r=[0, 0, 0], root_p=[0, 0, 0], body_r=[-5, 0, 0], body_p=[0, 0, 0], head_r=[4, 0, 0],
            rf=[1.6, 0, -1.0], lf=[-1.6, 0, 1.0], rfp=0, lfp=0, rfy=-8, lfy=8, rknee=[.25, 0, -1], lknee=[-.25, 0, -1],
            rh=[17.5, 21.0, -6.0], rp=[1, 0, .7], lh=[-17.0, 19.5, -4.0], lp=[-1, 0, .7],
            sa=[.27, -.55, -.79], sb=[1, 0, 0], plant=1.0, core=1.0, pr=[0, 0, 0], pl=[0, 0, 0])


def posefn(m):
    def f(q, prev):
        pose = K.body_pose(m, q, prev)
        for side, k, pole in (("right", "r", q["rp"]), ("left", "l", q["lp"])):
            K.arm_pose(m, pose, prev, side, q[k + "h"], pole, reach=3.0)
        for side, key in (("r", "pr"), ("l", "pl")):
            pose[f"pauldron_{side}"] = {"r": list(q[key])}
        pose["core"] = {"s": [q["core"]] * 3}
        w = m.world(pose)
        BM = w["body"][0]
        FM, ft = w["rightForearm"]
        hand = add(mv(FM, m.limbs["right"]["ha"]), ft)
        a = unit(mv(BM, unit(q["sa"])))
        need = max(-.99, min(.99, (1.8 - q.get("sink", 0) - hand[1]) / BLADE))  # ponta não passa do chão; sink = fincada
        dy = a[1] + (need - a[1]) * q["plant"]
        dy = max(need, dy)
        hz = math.hypot(a[0], a[2]) or 1e-6
        k = math.sqrt(max(0, 1 - dy * dy)) / hz
        a = [a[0] * k, dy, a[2] * k]
        edge = mv(BM, q["sb"])
        Mw = K.orient([0, -1, 0], [1, 0, 0], a, edge)
        set_rot(m, pose, "spear", mmul(mt(FM), Mw), prev)
        return pose
    return f


def Q(**k):
    return {**BASE, **k}


GUARD = dict()
# preparo: os dois punhos no alto, o espadão apontando para o céu atrás da cabeça
GATHER = dict(rh=[13, 33, -17], rp=[1, -.4, .3], lh=[-7, 31, -17], lp=[-1, -.4, .3], sa=[0, .15, -1], plant=0,
              body_r=[-12, 0, 0], body_p=[0, -2.6, 0], head_r=[6, 0, 0], core=1.15)
HIGH = dict(rh=[6.5, 53.5, -3.0], rp=[1, -.1, 0], lh=[-.5, 51.5, -3.5], lp=[-1, -.1, 0], sa=[.16, .86, .5],
            plant=0, body_r=[9, 0, 0], body_p=[0, .6, 1.4], head_r=[-6, 0, 0], core=1.45, pr=[0, 0, 24],
            pl=[0, 0, -24], lf=[-1.6, 0, 4.0], rf=[1.6, 0, -5.0])
MID = dict(rh=[8.0, 40, -20], rp=[1, -.5, .2], lh=[-3, 38, -20], lp=[-1, -.5, .2], sa=[0, .35, -.94], plant=0,
           body_r=[-12, 0, 0], body_p=[0, -1.5, -1.5], core=1.45, pr=[0, 0, 10], pl=[0, 0, -10], lf=[-1.6, 0, 4.0],
           rf=[1.6, 0, -5.0])
SLAM = dict(rh=[7.0, 19.0, -18.5], rp=[1, .3, .4], lh=[-2.5, 19.0, -18.0], lp=[-1, .3, .4], sa=[-.04, -.4, -.92],
            plant=1, body_r=[-27, 0, 0], body_p=[0, -5.0, -3.0], head_r=[20, 0, 0], core=1.3, lf=[-1.6, 0, 4.0],
            rf=[1.6, 0, -5.0], pr=[-10, 0, 4], pl=[-10, 0, -4])


def keys(ks):
    return lambda t: track(BASE, ks, t, step_lift=1.6)


def clips(m):
    pf = posefn(m)

    def idle(t):
        a = wave(t, 2.2)
        return Q(body_p=[0, .5 * a - .4, 0], body_r=[-5 - 1.3 * wave(t, 2.2, .1), 0, 0],
                 head_r=[4 + wave(t, 2.2, .2), 4 * wave(t, 2.2, .25), 0], core=1.0 + .12 * max(0, wave(t, 1.1)),
                 rh=[17.5, 21 + .5 * wave(t, 2.2, -.1), -6], lh=[-17, 19.5 + .8 * wave(t, 2.2, -.15), -4],
                 pr=[0, 0, 1.5 * wave(t, 2.2, -.05)], pl=[0, 0, -1.5 * wave(t, 2.2, -.05)])

    def move(t):
        u = t / .9
        rz, ry = gait(u, 15.0, 4.6, .6)
        lz, ly = gait(u + .5, 15.0, 4.6, .6)
        s = math.sin(C.TAU * u)
        c2 = math.cos(2 * C.TAU * (u - .05))
        return Q(rf=[1.0, ry, rz], lf=[-1.0, ly, lz], rfp=-3.2 * ry, lfp=-3.2 * ly,
                 body_p=[.9 * s, -2.4 + .9 * c2, 0], body_r=[-9 + 1.5 * c2, 6 * s, 3 * s], head_r=[7, -5 * s, -2 * s],
                 rh=[18, 24.5 + 1.0 * c2, -7 + 2.0 * s], lh=[-17.5, 21, -4 - 6.0 * s], sa=[-.1, -.45, -.89], plant=0,
                 pr=[0, 0, 2.5 * c2], pl=[0, 0, -2.5 * c2], core=1.05)

    def windup(t):
        q = keys([(0, GUARD), (8 / 24, GATHER, "io"),
                  (13 / 24, dict(HIGH, rh=[15, 45, -12], lh=[0, 41, -14], sa=[.85, .6, -.4], body_r=[0, 0, 0]), "in"),
                  (18 / 24, HIGH, "out"),
                  (1.0, dict(HIGH, body_r=[13, 0, 0], body_p=[0, 1.0, 2.0], core=1.6), "out")])(t)
        if t > .74:
            sh = 1 if int(round(t * 24)) % 2 else -1
            q["rh"] = add(q["rh"], [.3 * sh, 0, 0])
            q["lh"] = add(q["lh"], [.3 * sh, 0, 0])
        return q

    END_HIGH = dict(HIGH, body_r=[13, 0, 0], body_p=[0, 1.0, 2.0], core=1.6, rh=[6.8, 53.5, -3.0],
                    lh=[-.2, 51.5, -3.5])

    def windup2(t):
        return windup(t) if t < .999 else Q(**END_HIGH)

    bake(m, "idle", 2.2, "loop", idle, pf)
    bake(m, "move", .9, "loop", move, pf)
    bake(m, "windup_cone", 1.0, "once", windup2, pf)
    DEEP = dict(SLAM, body_p=[0, -5.4, -3.2])
    bake(m, "attack_cone", .2, "once", keys([(0, END_HIGH), (1 / 24, MID, "lin"), (2 / 24, SLAM, "lin"),
                                             (3 / 24, DEEP, "out"), (.2, DEEP, "lin")]), pf, after="windup_cone")
    # fica cravado (janela para o jogador), arranca a lâmina e volta à guarda
    PULL = dict(SLAM, body_p=[0, -3.0, -1.5], body_r=[-18, 0, 0], head_r=[10, 0, 0], rh=[11, 25, -16], lh=[-10, 21, -14],
                sa=[.1, -.45, -.89], core=1.0)
    bake(m, "recovery_cone", .9, "once", keys([(0, DEEP), (8 / 24, dict(DEEP, body_p=[0, -5.0, -3.0], core=.9), "io"),
                                               (15 / 24, PULL, "io"), (.9, GUARD, "io")]), pf, after="attack_cone")
    HURT = dict(body_r=[9, -9, -4], body_p=[0, -.6, 2.4], head_r=[-12, 12, 6], rh=[19, 24, -2], lh=[-19, 25, 0],
                plant=0, sa=[0, -.4, -.9], core=.75, pr=[0, 0, 8], pl=[0, 0, -12])
    bake(m, "hit", .25, "once", keys([(0, GUARD), (2 / 24, HURT, "out"), (.25, GUARD, "io")]), pf)
    death(m, pf)


def death(m, pf):
    """1) cambaleia 2) cai de joelhos 3) o núcleo apaga e o tronco desaba; ombreiras rolam."""
    REEL = dict(body_r=[14, 0, -5], body_p=[0, -1.0, 2.6], head_r=[-20, 10, 0], rh=[20, 27, -4], lh=[-20, 29, -2],
                sa=[.3, -.5, -.8], plant=0, core=1.5, pr=[0, 0, 14], pl=[0, 0, -14])
    KNEEL = dict(body_r=[-14, 0, 0], body_p=[0, -12.0, -1.0], head_r=[22, -6, 0], rh=[19, 17, -13], lh=[-19, 17, -12],
                 sa=[.5, -.3, -.8], plant=1, rf=[2.0, 0, 7.0], lf=[-2.0, 0, 9.0], rfp=-35, lfp=-35, core=.7,
                 rknee=[.2, -.3, -1], lknee=[-.2, -.3, -1])
    DOWN = dict(KNEEL, body_r=[-62, 0, 6], body_p=[0, -14.5, -3.0], head_r=[30, -16, 8], core=.25,
                rh=[21, 22, -14], lh=[-21, 26, -10], sa=[.75, -.2, -.6])
    seq = keys([(0, GUARD), (4 / 24, REEL, "out"), (12 / 24, KNEEL, "in"), (15 / 24, dict(KNEEL, body_p=[0, -11.0, -1]), "out"),
                (24 / 24, DOWN, "in"), (26 / 24, dict(DOWN, body_r=[-58, 0, 6]), "out"), (1.3, DOWN, "in")])
    frames, prev = [], {}
    loose = {"pauldron_r": ((24, -6), [0, 20, -62], .45), "pauldron_l": ((-25, -2), [0, -30, 70], .55),
             "head": ((3, -26), [18, 24, 9], .8)}
    for t in C.K.times(1.3):
        q = seq(t)
        pose = pf(q, prev)
        # ombreiras soltam-se e caem no chão
        for bone, (xz, er, t0) in loose.items():
            k = min(1.0, max(0.0, (t - t0) / .5))
            if k <= 0:
                continue
            w = m.world(pose)
            M, tr = w[bone]
            piv = m.bones[bone]["pivot"]
            now = add(mv(M, piv), tr)
            R1 = rot(*er)
            cubes = [c for c in m.cubes if c["bone"] == bone]
            low = min(mv(R1, sub(p, piv))[1] for c in cubes for p in m.corners(c))
            goal = [xz[0], -low, xz[1]]
            kh = ease(k, "io")
            pos = [now[0] + (goal[0] - now[0]) * kh, now[1] + (goal[1] - now[1]) * k * k,
                   now[2] + (goal[2] - now[2]) * kh]
            src = C.to_euler(M)
            Rm = euler([a + (b - a) * kh for a, b in zip(src, er)])
            C.place(m, pose, prev, bone, Rm, pos)
        # nada atravessa o chão (menos a lâmina, assentada pelo próprio pf)
        low = C.low_of(m, pose, lambda c: c["bone"] not in ("spear", "head", "pauldron_r", "pauldron_l"))
        if low < 0:
            pose["root"]["p"] = [pose["root"]["p"][0], pose["root"]["p"][1] - low, pose["root"]["p"][2]]
            for bone, (xz, er, t0) in loose.items():
                if t > t0:
                    p = pose[bone].get("p", [0, 0, 0])
                    pose[bone]["p"] = sub(p, mv(mt(m.world(pose)["body"][0]), [0, -low, 0]))
        # espada reassentada depois do deslocamento da raiz
        FM, ft = m.world(pose)["rightForearm"]
        hand = add(mv(FM, m.limbs["right"]["ha"]), ft)
        blade = [c for c in m.cubes if c["bone"] == "spear"]
        low = C.low_of(m, pose, lambda c: c["bone"] == "spear")
        if low < 0:
            cur = C.euler([a + b for a, b in zip(m.bones["spear"]["rest"], pose["spear"]["r"])])
            a = mv(FM, mv(cur, [0, -1, 0]))
            edge = mv(FM, mv(cur, [1, 0, 0]))
            dy = a[1]
            hz = math.hypot(a[0], a[2]) or 1e-6
            while low < 0 and dy < .95:
                dy += .02
                k = math.sqrt(max(0, 1 - dy * dy)) / hz
                Mw = K.orient([0, -1, 0], [1, 0, 0], [a[0] * k, dy, a[2] * k], edge)
                set_rot(m, pose, "spear", mmul(mt(FM), Mw), prev)
                low = C.low_of(m, pose, lambda c: c["bone"] == "spear")
        frames.append((t, pose, q))
        prev = pose
    m.clips["death"] = (1.3, "hold", frames)


ORDER = ("windup_cone", "attack_cone", "recovery_cone", "hit", "death", "idle", "move")


def main(check=False):
    m = build()
    clips(m)
    novos = golpes.clips(m, posefn(m), BASE)
    C.save(m, ORDER + novos, metals=(), visible=(6, 5, 2.0))
    if check:
        blade = lambda c: c["bone"] == "spear" and c["name"].startswith(("lamina", "ponta", "farpa"))
        solid = lambda c: c["bone"] in ("body", "head", "rightLeg", "leftLeg", "rightShin", "leftShin")
        res = C.measure(m, feet=[(f"{s}Foot", m.limbs[s]["an"]) for s in ("right", "left")], weapon=blade, body=solid,
                        joins=[("windup_cone", "attack_cone")])
        C.report(m, res)
        C.euler_report(m, [("windup_cone", "attack_cone", "recovery_cone")], "windup_cone")
    return m


if __name__ == "__main__":
    main("--check" in sys.argv)
