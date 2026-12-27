#!/usr/bin/env python3
"""Irmã Hag do brejo (fendas:irma_hag_brejo), a segunda forma: criatura curvada de casca e musgo, cabelo de musgo sobre
o rosto, braços enormes e garrafas de vidro na cintura. 46 px (curvada).

fendas:estado -> a ordem de irmas_kit.CLIPES (0 idle ... 11 cai; 10 luto = o rugido de nascer).
Rodar: (ulimit -S -v 3000000; /usr/bin/python3 art/blockbench/build_irma_hag_brejo.py)
"""
import math
import sys

sys.dont_write_bytecode = True
import bandidos_kit as K
import irmas_kit as I
from irmas_kit import TAU, casca, liso, mapa, metal, per, rampa, tec

CASCA = rampa("231b14", "3d3125", "534436", "6b5948")
FUNDA = rampa("1a140e", "2c2219", "3e3125", "504031")
MUSGO = rampa("262d17", "3b4221", "51572c", "69693a")
CABELO = rampa("373a1d", "565a2a", "787838", "9a924c")
CARA = rampa("2c2118", "4e3e30", "6a5745", "867059")
TANGA = rampa("2a190e", "462c18", "613f23", "7b5430")
CORDA = rampa("5a4420", "8a6c36", "b49452", "d6bb78")
VIDRO = rampa("4a6770", "7fa4ac", "b4d2d6", "eafafa")
CALDO = rampa("3a240e", "5e3c17", "835621", "a67332")
ROLHA = rampa("4a2f17", "6e4a25", "946636", "b9874c")

DURA = {"idle": 4.0, "anda": 1.5, "observa": 4.0, "golpe1": 1.0, "golpe2": 1.2, "magia": 1.6, "solta": .6,
        "area": 1.6, "passo": .6, "cansada": 2.4, "luto": 2.0, "cai": 1.8}
RH, LH = [12.6, 15.0, -1.0], [-12.6, 15.0, -1.0]
DUROS = ("cranio", "corcova", "ventre", "bacia")
MAOS = ("palma", "antebraco")


# ================================================================ pintores
ROSTO = [
    "kkkkkkkkkkkkkkkk",
    "cccccccccccccccc",
    "dcccdccccccdcccd",
    "ccccccccccccccLc",
    "cLLLLLccccLLLLLc",
    "LLLLLLLccLLLLLLL",
    "dddddddccddddddd",
    "kkkkkkkccckkkkkk",
    "kkgGkkkccckkGgkk",
    "kkkkkkkccckkkkkk",
    "cdddddcccccddddc",
    "ccccccdccdcccccc",
    "cdccccccccccccdc",
    "ccdddddddddddccc",
    "ccdkkkkkkkkkkdcc",
    "cccLLLLLLLLLLccc",
    "cdccccccccccccdc",
    "ccccdccccccdcccc",
]
PAL = {"c": "6a5745", "d": "4e3e30", "k": "1d150f", "L": "867059", "g": "8fae3a", "G": "d8ee78"}


def toco(seed=0, alt=.3, musgo=True, baixo=0):
    base = casca(CASCA, MUSGO if musgo else None, alt, seed)
    topo = casca(CASCA, None, alt, seed)

    def p(f, u, v, W, H):
        if f == "down" and baixo:
            return CASCA[1]
        if f == "up" and musgo and ((u + seed) // 4 + v // 3) % 3:
            return topo(f, u, v, W, H)
        col = base(f, u, v, W, H)
        if f not in ("up", "down") and (u // 3 * 7 + v // 4 * 5 + seed) % 17 == 3:
            return MUSGO[2]
        return col
    return p


def fio(seed=0, ponta=(5, 1, 8, 2, 6, 0, 4, 9)):
    """mecha de musgo: fios verticais de comprimento irregular."""
    def p(f, u, v, W, H):
        if f == "up":
            return CABELO[2 + (u + seed) % 2]
        cu = u if f not in ("south", "west") else W - 1 - u
        if f == "down":
            return None
        d = min(ponta[(cu + seed) % len(ponta)], H - 2)
        if v >= H - d:
            return None
        k = (cu * 3 + seed) % 7
        t = 1 if k in (0, 3) else 3 if k == 5 else 2
        if (v + cu * 4) % 11 > 7 and t > 1:
            t -= 1
        if v >= H - d - 2:
            t = 1
        return CABELO[t]
    return p


def musgo(seed=0, dentes=None):
    """placa de musgo com borda irregular escorrendo."""
    cai = dentes or (2, 0, 3, 1, 4, 0, 2, 5, 1, 3)

    def p(f, u, v, W, H):
        if f == "down":
            return None
        cu = u if f not in ("south", "west") else W - 1 - u
        if f == "up":
            return MUSGO[3 if (u // 2 + v // 3 + seed) % 4 == 0 else 2]
        d = min(cai[(cu // 2 + seed) % len(cai)], max(0, H - 2))
        if v >= H - d:
            return None
        if v >= H - d - 1:
            return MUSGO[0]
        return MUSGO[3 if v == 0 else 1 if (cu // 2 + v // 2 + seed) % 5 == 0 else 2]
    return p


def tanga(seed=0, dentes=(3, 1, 6, 0, 4, 2, 7, 1, 5)):
    return tec(TANGA, dentes=dentes, seed=seed, dobras=((.3, 0, 1), (.65, .2, 1)))


def corda(f, u, v, W, H):
    if f == "down":
        return CORDA[0]
    k = (u + v) % 4
    return CORDA[1 if k == 0 else 3 if k == 2 else 2]


def vidro(f, u, v, W, H):
    """frasco: aro claro de vidro e o caldo escuro dentro."""
    if f == "up":
        return VIDRO[2]
    if f == "down":
        return VIDRO[0]
    if u == 0 or u == W - 1 or v == H - 1:
        return VIDRO[2 if v < H - 1 else 1]
    if v == 0:
        return VIDRO[3]
    if u == 1 and 1 <= v <= H // 2:
        return VIDRO[3]
    if v < H * .34:
        return VIDRO[1]
    return CALDO[3 if v < H * .34 + 1 else 2 if u < W - 2 else 1]


# ================================================================ modelo
def modelo():
    m = I.Irma("irma_hag_brejo")
    m.duras, m.passada, m.apoio = DURA, 13.0, .64
    m.props = ("garrafa_mao",)
    m.skeleton((3.6, 18, 3.0), (4.6, 10.4, .6), (5.0, 3.2, 2.2), (0, 36.0, -4.0), (9.6, 36.5, .6), (12.0, 25.6, 1.8),
               (12.6, 15.0, -1.0))
    m.bone("quadril", "root", (0, 18, 3.0))

    for side, s, n in (("right", 1, "d"), ("left", -1, "e")):
        pe, canela, coxa = side + "Foot", side + "Shin", side + "Leg"
        m.L(pe, f"pe_{n}", s, 2.9, 7.6, 0, 2.6, -3.0, 4.2, toco(1, .25))
        for k, (x, larg) in enumerate(((2.7, 1.5), (4.45, 1.55), (6.3, 1.6))):
            m.L(pe, f"dedo_pe{k}_{n}", s, x, x + larg, 0, 1.7 + (.3 if k == 1 else 0), -5.2, -2.8, toco(k + 2, .2, False))
        m.L(pe, f"peito_pe_{n}", s, 3.2, 7.2, 2.4, 4.2, -.6, 4.0, toco(3, .25))
        m.barra(canela, f"canela_{n}", (s * 4.7, 10.8, .8), (s * 5.1, 3.0, 2.3), 3.8, 4.0, toco(4 + (s > 0), .2))
        m.barra(canela, f"joelho_{n}", (s * 4.55, 11.8, .5), (s * 4.75, 8.8, 1.0), 4.4, 4.5, toco(6, .45), ext=.1)
        m.barra(coxa, f"coxa_{n}", (s * 3.6, 19.0, 3.0), (s * 4.6, 10.4, .7), 3.9, 4.1, toco(2 + (s > 0), .15))

        arm, fore, hand = side + "Arm", side + "Forearm", side + "Hand"
        m.barra(arm, f"braco_{n}", (s * 10.0, 37.0, .6), (s * 12.0, 25.4, 1.8), 3.8, 4.4, toco(7 if s > 0 else 8, .3))
        m.L(arm, f"ombro_{n}", s, 7.4, 13.2, 32.4, 40.6, -3.0, 4.4, toco(1 if s > 0 else 5, .42),
            rot=(0, 0, 9), piv=(9.6, 36.5, .6))
        m.L(arm, f"ombro_musgo_{n}", s, 7.2, 13.5, 38.2, 41.4, -3.3, 4.7, musgo(3 if s > 0 else 6),
            rot=(0, 0, 9), piv=(9.6, 36.5, .6))
        m.barra(fore, f"antebraco_{n}", (s * 12.0, 26.6, 1.8), (s * 12.6, 15.4, -.9), 4.4, 4.8, toco(9 if s > 0 else 2, .35))
        m.barra(fore, f"cotovelo_{n}", (s * 11.95, 27.2, 1.8), (s * 12.1, 24.2, 1.3), 4.9, 5.2, toco(4, .5), ext=.1)
        m.bone(hand, fore, (s * 12.6, 15.2, -1.0))
        m.barra(hand, f"palma_{n}", (s * 12.6, 15.8, -1.0), (s * 12.8, 11.4, -1.4), 3.4, 4.8, toco(3, .2), ext=.3)
        for k, dz in enumerate((-1.75, -.2, 1.35)):
            base = (s * 12.9, 11.6, -1.4 + dz)
            meio = (s * 13.1, 9.0, -1.7 + dz * 1.1)
            m.barra(hand, f"dedo{k}_{n}", base, meio, 1.5, 1.35, toco(k + (s > 0), .15, False), ext=.2)
            m.barra(hand, f"ponta{k}_{n}", meio, (s * 12.6, 7.2 - (.4 if k == 1 else 0), -2.1 + dz * 1.1), 1.3, 1.15,
                    toco(k + 5, .1, False), ext=.2)
        m.barra(hand, f"polegar_{n}", (s * 11.6, 14.4, -3.0), (s * 11.0, 10.8, -4.2), 1.5, 1.5, toco(6, .15, False))

    # ---------------- tronco: cintura fina, corcova enorme tombada para a frente
    m.B("body", "bacia", -4.4, 4.4, 16.6, 22.4, .2, 6.4, toco(2, .2))
    m.box("body", "ventre", (-4.9, 21.0, .6), (4.9, 29.4, 6.4), toco(4, .1), (-8, 0, 0), (0, 21.0, 3.3))
    m.box("body", "corcova", (-7.4, 27.4, -4.2), (7.4, 44.4, 6.6), toco(0, .16, False, 1), (-22, 0, 0), (0, 29.0, 2.0))
    m.box("body", "corcova_alta", (-6.2, 43.6, -3.4), (6.2, 46.0, 5.4), toco(3, .3, False), (-22, 0, 0), (0, 29.0, 2.0))
    for s, n in ((1, "d"), (-1, "e")):
        m.L("body", f"musgo_corcova_{n}", s, 3.4, 7.7, 41.2, 46.3, -3.9, 6.9, musgo(1 if s > 0 else 4, (3, 1, 5, 0, 4, 2)),
            rot=(-22, 0, 0), piv=(0, 29.0, 2.0))
        m.L("body", f"costela_{n}", s, 6.6, 8.2, 29.0, 37.0, -3.4, 4.6, toco(5, .2), rot=(-22, 0, 0), piv=(0, 29.0, 2.0))
    m.box("body", "musgo_lombo", (-4.6, 30.0, 6.3), (1.4, 37.0, 7.1), musgo(7), (-22, 0, 0), (0, 29.0, 2.0))
    m.box("body", "no_costas", (1.0, 34.0, 6.2), (5.0, 38.4, 7.4), toco(8, .3), (-22, 0, 0), (0, 29.0, 2.0))

    for s, n in ((1, "d"), (-1, "e")):
        m.L("rightForearm" if s > 0 else "leftForearm", f"barba_braco_{n}", s, 13.2, 14.6, 17.0, 23.0, -.6, 2.4,
            musgo(5 if s > 0 else 8, (4, 1, 6, 2, 5, 0, 3)))
        m.L("rightHand" if s > 0 else "leftHand", f"no_mao_{n}", s, 13.6, 15.0, 11.6, 14.0, -2.8, .2, toco(7, .2, False))

    # ---------------- cinto de corda, tanga, garrafas
    m.B("body", "cinto", -5.0, 5.0, 21.6, 22.6, -.4, 7.2, corda)
    m.B("body", "cinto_baixo", -5.15, 5.15, 20.2, 20.9, -.55, 7.35, corda, rot=(0, 0, 5))
    m.B("body", "no_corda", 1.2, 3.4, 19.9, 22.2, -1.3, -.3, corda)
    m.B("body", "no_corda_tras", -1.2, 1.2, 20.4, 22.8, 7.0, 8.2, corda)
    m.pano_osso("corda_ponta", (2.3, 20.2, -1.0), "frente")
    m.B("corda_ponta", "ponta_a", 1.3, 2.0, 16.2, 20.4, -1.35, -.75, corda, rot=(0, 0, -9))
    m.B("corda_ponta", "ponta_b", 2.7, 3.4, 16.8, 20.4, -1.35, -.75, corda, rot=(0, 0, 12))
    m.pano_osso("aba_f", (0, 20.6, -.4), "frente")
    m.B("aba_f", "tanga_frente", -4.6, 4.6, 12.0, 20.8, -.75, -.05, tanga(0))
    m.B("aba_f", "tanga_bico", -1.9, 1.3, 8.4, 13.4, -.9, -.3, tanga(3, (1, 3, 0, 5, 2)))
    for s, n in ((1, "d"), (-1, "e")):
        m.pano_osso(f"aba_l{n}", (s * 4.8, 20.6, 3.2), "lado", s)
        m.L(f"aba_l{n}", f"tanga_lado_{n}", s, 4.4, 5.3, 13.6, 20.8, -.3, 6.6, tanga(2 + (s > 0)))
    m.pano_osso("aba_t", (0, 20.6, 6.8), "tras")
    m.B("aba_t", "tanga_tras", -4.6, 4.6, 12.6, 20.8, 6.4, 7.1, tanga(5))
    m.B("aba_t", "tanga_tras_bico", -.6, 2.8, 9.4, 14.0, 6.6, 7.25, tanga(1, (0, 3, 1, 4, 2)))

    for s, n, giro in ((1, "d", 14), (-1, "e", -14)):
        m.B("aba_t", f"ponta_tras_{n}", s * .7 - .35, s * .7 + .35, 16.6, 20.8, 7.3, 7.85, corda, rot=(0, 0, giro))

    for nome, x, z, t, lado in (("garrafa1", 6.3, .2, 1.0, 1), ("garrafa2", -4.0, -1.9, 1.12, -1),
                                ("garrafa3", -6.5, 2.0, .95, -1)):
        topo = 21.4
        m.pano_osso(nome, (x, topo, z), "pend", lado)
        m.B(nome, nome + "_alca", x - .35, x + .35, topo - 1.2, topo + .6, z - .35, z + .35, corda)
        m.B(nome, nome + "_rolha", x - .7 * t, x + .7 * t, topo - 1.7, topo - .7, z - .7 * t, z + .7 * t, liso(ROLHA, 2))
        m.B(nome, nome + "_gargalo", x - .95 * t, x + .95 * t, topo - 2.6, topo - 1.6, z - .95 * t, z + .95 * t, metal(VIDRO))
        m.B(nome, nome + "_frasco", x - 1.8 * t, x + 1.8 * t, topo - 2.5 - 4.0 * t, topo - 2.5, z - 1.5 * t, z + 1.5 * t,
            vidro, ppu=3)

    # frasco que ela arremessa: nasce escondido dentro da palma direita
    m.bone("garrafa_mao", "rightHand", (12.7, 13.6, -1.2))
    m.B("garrafa_mao", "arremesso_frasco", 11.0, 14.4, 11.4, 15.2, -2.7, .3, vidro)
    m.B("garrafa_mao", "arremesso_gargalo", 12.0, 13.4, 15.0, 16.4, -1.9, -.5, metal(VIDRO))

    # ---------------- cabeça baixa e à frente, sob o musgo
    m.B("head", "pescoco", -3.0, 3.0, 31.6, 37.6, -6.4, -2.6, casca(FUNDA, None, 0, 2))
    m.B("head", "cranio", -4.1, 4.1, 30.6, 40.6, -11.8, -5.4, per(casca(CARA, None, 0, 6), north=mapa(ROSTO, PAL, casca(CARA, None, 0, 6), "gG")))
    m.B("head", "sobrancelha", -3.9, 3.9, 36.0, 37.2, -12.55, -11.7, casca(CARA, None, 0, 1))
    m.B("head", "nariz", -1.05, 1.05, 32.9, 36.2, -13.4, -11.6, casca(CARA, None, 0, 3))
    m.B("head", "nariz_ponta", -1.3, 1.3, 32.6, 34.0, -13.8, -12.6, casca(CARA, None, 0, 5))
    m.B("head", "queixo", -2.6, 2.6, 29.4, 31.6, -12.7, -9.4, casca(CARA, None, 0, 7))
    for s, n in ((1, "d"), (-1, "e")):
        m.L("head", f"orelha_{n}", s, 4.0, 4.9, 33.4, 37.4, -8.8, -7.2, casca(CARA, None, 0, 4))
    m.B("head", "musgo_topo", -4.7, 4.7, 39.4, 42.0, -13.2, -4.6, fio(2, (1, 3, 0, 2, 1, 2)))
    for s, n in ((1, "d"), (-1, "e")):
        m.L("head", f"musgo_lado_{n}", s, 3.9, 4.6, 34.6, 40.0, -12.4, -5.0, fio(4 if s > 0 else 1, (3, 0, 5, 1, 4, 2)))
    for nome, x0, x1, y0, z0, z1, piv_z, seed in (("m1", 3.5, 5.1, 25.4, -13.0, -12.2, -12.6, 0),
                                                  ("m2", -5.1, -3.5, 27.0, -13.0, -12.2, -12.6, 3),
                                                  ("m3", 1.5, 2.8, 37.4, -13.1, -12.5, -12.8, 5),
                                                  ("m4", -2.9, -1.9, 36.6, -13.1, -12.5, -12.8, 1),
                                                  ("m5", 4.2, 5.2, 29.0, -10.6, -7.6, -9.0, 2),
                                                  ("m6", -5.2, -4.2, 27.6, -10.8, -7.4, -9.0, 6),
                                                  ("m7", 4.0, 5.0, 33.0, -7.4, -4.6, -6.0, 4),
                                                  ("m8", -5.0, -4.0, 32.0, -7.4, -4.6, -6.0, 7)):
        m.pano_osso(nome, ((x0 + x1) / 2, 40.0, piv_z), "cabelo", 1 if x0 > 0 else -1, pai="head")
        m.B(nome, "mecha_" + nome, x0, x1, y0, 40.2, z0, z1, fio(seed))
    return m


# ================================================================ clipes
BASE = I.guarda(RH, LH, head_r=[0, 0, 0], rp=[.9, 0, .5], lp=[-.9, 0, .5], rknee=[.25, 0, -1], lknee=[-.25, 0, -1],
                rfy=-10, lfy=10, sopro=1.4, frasco=0.0, fy=0.0)
CHAO_R, CHAO_L = [11.0, 7.6, -8.0], [-11.0, 7.6, -8.0]


def tr(keys, t):
    return K.track(BASE, keys, t)


def q_idle(t):
    k = TAU * t / DURA["idle"]
    r = math.sin(k)
    r2 = math.sin(k - .9) + math.sin(.9)
    return dict(BASE, body_r=[-1.6 * r, 0, 0], body_p=[0, .35 * r, 0], head_r=[2.0 * r2, 7 * (math.sin(k + .7) - math.sin(.7)), 0],
                rh=[RH[0] + .25 * r, RH[1] + .45 * r2, RH[2]], lh=[LH[0] - .25 * r, LH[1] + .45 * r2, LH[2]],
                rm=[5 * r2, 0, 0], lm=[5 * r2, 0, 0])


def q_anda(t):
    """pesada: o corpo cai a cada passo e os braços varrem rente ao chão."""
    u = t / DURA["anda"]
    k = TAU * u
    zr, yr, pr = K.gait(u, 13.0, 2.6, .64)
    zl, yl, pl = K.gait(u + .5, 13.0, 2.6, .64)
    b = math.sin(2 * k)
    return dict(BASE, root_p=[1.0 * math.sin(k), -1.3 + .9 * b, 0], body_r=[-9 - 3 * b, 9 * math.sin(k), 5 * math.sin(k)],
                head_r=[6 + 3 * b, -8 * math.sin(k), -3 * math.sin(k)], rf=[.4, yr, zr], lf=[-.4, yl, zl], rfp=pr,
                lfp=pl, rh=[13.0, 16.0 + .7 * b, -2.0 + 5.0 * math.sin(k)], lh=[-13.0, 16.0 + .7 * b, -2.0 - 5.0 * math.sin(k)],
                rm=[12 * math.sin(k), 0, 0], lm=[-12 * math.sin(k), 0, 0], vento=3 + 2 * b, sopro=.6)


def q_observa(t):
    """acocorada na pedra, os nós dos dedos no chão; só a cabeça vai e volta."""
    k = TAU * t / DURA["observa"]
    r = math.sin(k)
    bate = max(0.0, math.sin(4 * k)) * max(0.0, math.sin(k))
    return dict(BASE, root_p=[0, -4.0 + .2 * math.sin(2 * k), 0], body_r=[-6, 4 * r, 0], head_r=[6 + 3 * math.sin(2 * k), 24 * r, 6 * r],
                rf=[1.4, 0, .4], lf=[-1.4, 0, -.4], rknee=[.7, 0, -1], lknee=[-.7, 0, -1], w=1.0,
                rw=[11.0, 9.2, -8.0], lw=[-11.0, 9.2, -8.0], rm=[14 * bate, 0, 0], lm=[0, 0, 0])


def q_golpe1(t):
    """um punho só: o direito sobe atrás da corcova e esmaga o chão à frente."""
    junta = dict(body_r=[0, -12, 0], rh=[15.0, 30.0, -6.0], rp=[1, -.2, .3])
    alto = dict(root_p=[0, .3, .8], body_r=[12, -26, -6], head_r=[-4, 20, 0], rh=[15.0, 50.0, 0.0], rp=[1, 0, .1],
                rm=[30, 0, 0], lh=[-13.0, 20.0, -7.0], rf=[.4, 0, 1.4], lf=[-.4, 0, -1.8], abre=3)
    bate = dict(root_p=[0, -4.4, -2.0], body_r=[-23, 14, 5], head_r=[16, -10, 0], w=1.0, rw=[5.0, 7.2, -17.0],
                lw=[-13.5, 13.0, 2.0], rp=[1, .2, .4], rm=[55, 0, 0], rf=[.8, 0, 3.0], lf=[-.8, 0, -4.0],
                rknee=[.5, 0, -1], lknee=[-.5, 0, -1], abre=13)
    fica = dict(bate, root_p=[0, -4.8, -2.0], body_r=[-25, 15, 6], abre=6)
    return tr([(0, {}), (.18, junta, "io"), (.40, alto, "out"), (.48, alto), (.60, bate, "in"), (.78, fica, "out"),
               (1.0, {}, "io")], t)


def q_golpe2(t):
    """as costas da mão esquerda: o braço abre lá atrás, deitado, e ceifa de lado a lado à altura do joelho."""
    junta = dict(body_r=[-4, -14, 0], lh=[-6.0, 24.0, -11.0])
    carrega = dict(root_p=[0, -2.0, 0], body_r=[-8, -48, 8], head_r=[0, 38, 0], lh=[-21.0, 27.0, 9.0], lp=[-.2, -1, .3],
                   lm=[0, 0, -30], rh=[8.0, 17.0, -9.0], rf=[.6, 0, -2.4], lf=[-.6, 0, 2.6], abre=5)
    meio = dict(carrega, root_p=[0, -3.4, -1.0], body_r=[-13, -16, 3], head_r=[6, 12, 0], lh=[-22.0, 19.0, -8.0],
                lm=[0, 0, -10])
    bate = dict(root_p=[0, -4.0, -1.6], body_r=[-17, 14, -3], head_r=[10, -10, 0], lh=[-7.0, 17.0, -18.0],
                lp=[-.8, -.3, .5], lm=[20, 0, 20], rh=[14.0, 19.0, 5.0], rf=[.8, 0, 2.6], lf=[-.8, 0, -3.4],
                rknee=[.5, 0, -1], lknee=[-.5, 0, -1], abre=13)
    passa = dict(bate, body_r=[-13, 44, -7], head_r=[8, -36, 0], lh=[6.0, 22.0, -15.0], lm=[20, 0, 30], abre=10)
    return tr([(0, {}), (.20, junta, "io"), (.52, carrega, "out"), (.66, carrega), (.73, meio, "lin"),
               (.80, bate, "lin"), (.92, passa, "out"), (1.2, {}, "io")], t)


def q_magia(t):
    """as duas mãos cravadas no chão, a cabeça erguida e o corpo tremendo: chama o brejo."""
    k = TAU * t / DURA["magia"]
    a, b = math.sin(k), math.sin(2 * k)
    treme = math.sin(9 * k)
    return dict(BASE, root_p=[.25 * treme, -5.4 + .4 * a, -1.0], body_r=[-19 + 2.5 * a, 2 * b, 1.5 * treme],
                head_r=[30 + 4 * a, 6 * a, 3 * treme], rf=[2.0, 0, 1.0], lf=[-2.0, 0, -1.0], rknee=[.8, 0, -1],
                lknee=[-.8, 0, -1], w=1.0, rw=[8.0 + .2 * treme, 7.4, -13.5], lw=[-8.0 - .2 * treme, 7.4, -13.5],
                rp=[1, .2, .3], lp=[-1, .2, .3], rm=[48, 0, 14], lm=[48, 0, -14], abre=6 + 3 * b, sopro=3.0)


def q_solta(t):
    """arremessa um frasco por cima do ombro."""
    a = dict(BASE, body_r=[0, 0, 0])
    puxa = dict(body_r=[8, -34, -4], head_r=[0, 28, 0], rh=[12.0, 44.0, 9.0], rp=[1, -.3, .1], rm=[30, 0, 0],
                lh=[-10.0, 27.0, -10.0], rf=[.4, 0, 1.6], lf=[-.4, 0, -2.0], frasco=1.0)
    meio = dict(puxa, body_r=[0, -8, 0], head_r=[2, 4, 0], rh=[14.0, 49.0, -4.0], rm=[10, 0, 0], frasco=1.0)
    bate = dict(root_p=[0, -2.0, -1.6], body_r=[-17, 24, 4], head_r=[10, -18, 0], rh=[5.0, 34.0, -18.0], rp=[1, -.4, .2],
                rm=[50, 0, 0], lh=[-13.0, 18.0, 5.0], rf=[.5, 0, 2.4], lf=[-.5, 0, -3.0], frasco=1.0, abre=9, vento=6)
    fica = dict(bate, body_r=[-21, 30, 6], rh=[1.0, 20.0, -14.0], rm=[20, 0, 0], abre=5, vento=2)
    q = K.track(a, [(0, {}), (.13, puxa, "out"), (.19, meio, "lin"), (.25, bate, "lin"), (.40, fica, "out"),
                    (.6, dict(BASE), "io")], t)
    q["frasco"] = 1.0 if .05 < t <= .251 else 0.0
    return q


def q_area(t):
    """ergue-se inteira, os dois punhos no alto, e esmaga o chão."""
    encolhe = dict(root_p=[0, -5.0, 0], body_r=[-16, 0, 0], head_r=[12, 0, 0], rh=[9.0, 18.0, -9.0], lh=[-9.0, 18.0, -9.0])
    sobe = dict(body_r=[8, 0, 0], rh=[18.0, 36.0, -5.0], lh=[-18.0, 36.0, -5.0], rp=[.4, -1, .2], lp=[-.4, -1, .2])
    alto = dict(root_p=[0, 1.4, .6], body_r=[24, 0, 0], head_r=[2, 0, 0], rh=[12.0, 53.0, -8.0], lh=[-12.0, 53.0, -8.0],
                rp=[1, 0, .2], lp=[-1, 0, .2], rm=[40, 0, 0], lm=[40, 0, 0], abre=4)
    topo = dict(alto, body_r=[27, 0, 0], head_r=[6, 0, 0])
    bate = dict(root_p=[0, -7.0, -1.6], body_r=[-27, 0, 0], head_r=[24, 0, 0], w=1.0, rw=[6.0, 7.2, -17.0],
                lw=[-6.0, 7.2, -17.0], rp=[1, .2, .3], lp=[-1, .2, .3], rm=[55, 0, 0], lm=[55, 0, 0], rf=[2.4, 0, 1.0],
                lf=[-2.4, 0, -1.6], rknee=[.9, 0, -1], lknee=[-.9, 0, -1], abre=22)
    fica = dict(bate, root_p=[0, -6.6, -1.6], abre=10)
    return tr([(0, {}), (.26, encolhe, "io"), (.56, sobe, "io"), (.86, alto, "out"), (.98, topo), (1.10, bate, "in"),
               (1.36, fica, "out"), (1.6, {}, "io")], t)


def q_passo(t):
    junta = dict(root_p=[0, -4.4, 0], body_r=[-13, 0, 0], head_r=[10, 0, 0], rh=[14.0, 16.0, -3.0], lh=[-14.0, 16.0, -3.0])
    voa = dict(root_p=[0, 3.0, 1.6], body_r=[-22, 0, 0], head_r=[18, 0, 0], rh=[16.0, 22.0, 7.0], lh=[-16.0, 22.0, 7.0],
               rf=[.6, 6.0, 4.0], lf=[-.6, 3.6, -3.0], rfp=-26, lfp=14, vento=18, abre=11, rm=[-25, 0, 0], lm=[-25, 0, 0])
    cai = dict(root_p=[0, -5.4, .4], body_r=[-18, 0, 0], head_r=[14, 0, 0], w=1.0, rw=[11.0, 7.6, -8.0],
               lw=[-11.0, 7.6, -8.0], rf=[1.4, 0, 2.2], lf=[-1.4, 0, -1.8], vento=-7, abre=10)
    return tr([(0, {}), (.10, junta, "out"), (.25, voa, "out"), (.42, cai, "in"), (.6, {}, "io")], t)


def q_cansada(t):
    k = TAU * t / DURA["cansada"]
    a, b = math.sin(k), math.sin(2 * k)
    return dict(BASE, root_p=[.8 * a, -6.2 - .7 * b, 0], body_r=[-17 - 4 * b, 3 * a, -4 * a],
                head_r=[-9 - 6 * b, 8 * a, 11 + 3 * a], rf=[1.8, 0, .8], lf=[-1.8, 0, -1.2], rknee=[.9, 0, -1],
                lknee=[-.9, 0, -1], w=1.0, rw=[11.5, 9.0, -10.0], lw=[-11.5, 9.0, -8.0], rp=[1, .3, .4],
                lp=[-1, .3, .4], rm=[40, 0, 0], lm=[40, 0, 0], abre=6 + 4 * b, sopro=2.2)


def q_luto(t):
    """o rugido de nascer: sai do amontoado, ergue-se, abre os braços e ruge sacudindo a cabeça."""
    k = TAU * t
    bolo = dict(root_p=[0, -9.0, 0], body_r=[-34, 0, 0], head_r=[-20, 0, 0], rf=[2.0, 0, .6], lf=[-2.0, 0, -.6],
                rknee=[.9, 0, -1], lknee=[-.9, 0, -1], w=1.0, rw=[8.0, 7.0, -11.0], lw=[-8.0, 7.0, -11.0],
                rm=[40, 0, 0], lm=[40, 0, 0], sopro=0)
    apoia = dict(bolo, root_p=[0, -6.0, 0], body_r=[-24, 0, 0], head_r=[-6, 0, 0], rw=[10.0, 7.2, -12.0],
                 lw=[-10.0, 7.2, -12.0])
    ergue = dict(root_p=[0, .8, .6], body_r=[18, 0, 0], head_r=[22, 0, 0], rh=[22.0, 40.0, -5.0], lh=[-22.0, 40.0, -5.0],
                 rp=[.2, -1, .4], lp=[-.2, -1, .4], rm=[0, 0, 35], lm=[0, 0, -35], rf=[2.0, 0, 0], lf=[-2.0, 0, 0], abre=14)
    ruge = dict(ergue, body_r=[21, 0, 0], head_r=[30, 0, 0], rh=[23.0, 37.0, -6.0], lh=[-23.0, 37.0, -6.0], abre=20)
    q = tr([(0, bolo), (.30, apoia, "io"), (.44, bolo, "io"), (.82, ergue, "out"), (1.04, ruge, "io"), (1.56, ruge),
            (2.0, {}, "io")], t)
    peso = max(0.0, min(1.0, (t - .9) / .12)) * max(0.0, min(1.0, (1.62 - t) / .12))
    q["head_r"] = [q["head_r"][0] + 4 * math.sin(7 * k) * peso, q["head_r"][1] + 14 * math.sin(4 * k) * peso,
                   q["head_r"][2] + 7 * math.sin(5 * k) * peso]
    q["body_r"] = [q["body_r"][0], q["body_r"][1] + 3 * math.sin(6 * k) * peso, q["body_r"][2]]
    return q


def q_cai(t):
    tonto = dict(root_p=[0, .4, 1.8], body_r=[16, -10, 7], head_r=[18, 0, 12], rh=[18.0, 34.0, -4.0],
                 lh=[-16.0, 24.0, 4.0], rp=[.5, -1, .4], abre=10, rf=[1.0, 0, 1.8])
    joelho = dict(root_p=[0, -10.0, 0], body_r=[-10, 4, -4], head_r=[-14, 0, -8], rh=[13.0, 16.0, -4.0],
                  lh=[-13.0, 16.0, -4.0], rf=[2.4, 0, 5.0], lf=[-2.4, 0, 3.6], rfp=-30, lfp=-30, rknee=[1, -.1, -.7],
                  lknee=[-1, -.1, -.7], abre=24, sopro=0)
    tomba = dict(joelho, root_p=[0, -11.0, -1.0], body_r=[-40, 5, -5], head_r=[6, 8, -10], w=1.0, rw=[13.0, 6.4, -15.0],
                 lw=[-13.0, 6.4, -15.0], rm=[60, 0, 12], lm=[60, 0, -12], abre=40)
    fim = dict(tomba, root_p=[0, -12.4, -1.4], body_r=[-54, 6, -6], head_r=[16, 14, -14], rw=[14.0, 5.0, -16.0],
               lw=[-14.0, 5.0, -16.0], rm=[75, 0, 12], lm=[75, 0, -12], abre=52)
    return tr([(0, {}), (.28, tonto, "out"), (.38, tonto), (.84, joelho, "in"), (1.26, tomba, "in"),
               (1.58, fim, "out"), (1.8, fim)], t)


FUNCOES = dict(idle=q_idle, anda=q_anda, observa=q_observa, golpe1=q_golpe1, golpe2=q_golpe2, magia=q_magia,
               solta=q_solta, area=q_area, passo=q_passo, cansada=q_cansada, luto=q_luto, cai=q_cai)


def extra(m, pose, q, t, nome):
    """o frasco do arremesso só aparece enquanto está na mão."""
    if q.get("frasco", 0.0) > .5:
        pose["garrafa_mao"] = {"s": [1.25, 1.25, 1.25], "p": [-2.2, -1.6, -1.4]}
    else:
        pose["garrafa_mao"] = {"s": [.4, .4, .4], "p": [0, 0, 0]}


def pontas(m):
    return (("punho direito", "rightHand", [12.8, 10.5, -1.6]), ("punho esquerdo", "leftHand", [-12.8, 10.5, -1.6]),
            ("frasco", "garrafa_mao", [12.7, 13.6, -1.2]))


def montado():
    m = modelo()
    for nome in I.CLIPES:
        I.assar(m, nome, FUNCOES[nome], extra)
    return m


def main():
    m = montado()
    vel, k = I.andar(m)
    I.gravar(m, (), k)
    print("anda", vel, "blocos/s, fator", k)


if __name__ == "__main__":
    main()
