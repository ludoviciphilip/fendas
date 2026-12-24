#!/usr/bin/env python3
"""Familiares (magia/familiares.ts) e servo de ossos. Clipes: idle, move (laços) e act. Frente = -Z.

Rodar: (ulimit -S -v 2500000; timeout 120 /usr/bin/python3 art/blockbench/build_familiares.py)
"""
import math
import sys

sys.dont_write_bytecode = True
import bandidos_kit as K
from build_dis_desbotados import hexc, rnd, tone

TAU = 2 * math.pi


def pelo(base, seed=0, topo=.16, baixo=-.28):
    """cor chapada com três tons em manchas de 2 px e borda inferior escura."""
    c = hexc(base)

    def p(f, u, v, W, H):
        col = tone(c, (0, .07, -.09, 0)[int(rnd(u // 2, v // 2, seed) * 4) % 4])
        if f == "up":
            return tone(col, topo)
        if f == "down" or v == H - 1 and H > 2:
            return tone(col, baixo)
        return col
    return p


def luz(a, b=None):
    a, b = hexc(a), hexc(b or a)

    def p(f, u, v, W, H):
        return (b if f == "up" or u == 0 and v == 0 else a, True)
    return p


def rosto(base, olho, seed=0, linha=1, cols=(1, 2)):
    """base com dois olhos acesos na face da frente, iguais dos dois lados."""
    corpo, cor = pelo(base, seed), hexc(olho)

    def p(f, u, v, W, H):
        if f == "north" and v in (linha, linha + 1) and (cols[0] <= u < cols[1] + 1 or W - cols[1] - 1 <= u < W - cols[0]):
            return (tone(cor, .55) if v == linha else cor, True)
        return corpo(f, u, v, W, H)
    return p


def clipe(m, nome, dura, laco, fn):
    m.clips[nome] = (dura, laco, [(t, fn(t / dura), {}) for t in K.times(dura)])


def pulso(k):
    """sobe rápido, segura, volta."""
    return 0.0 if k <= 0 or k >= 1 else min(1.0, k / .3) if k < .55 else 1 - (k - .55) / .45


# ================================================================ Cria da Penumbra
def lobo():
    m = K.Rig("fam_lobo")
    m.bone("root", None, (0, 0, 0))
    m.bone("body", "root", (0, 6, 0))
    m.bone("head", "body", (0, 8, -4))
    m.bone("tail", "body", (0, 8, 4.5))
    pernas = {"legFR": (1.9, -2.6), "legFL": (-1.9, -2.6), "legBR": (1.9, 3.2), "legBL": (-1.9, 3.2)}
    for n, (x, z) in pernas.items():
        m.bone(n, "body", (x, 5.5, z))
        m.box(n, n + "_coxa", (x - 1, 1.2, z - 1), (x + 1, 5.6, z + 1), pelo("322a52", 3))
        m.box(n, n + "_pata", (x - 1.15, 0, z - 1.6), (x + 1.15, 1.3, z + 1.1), pelo("8d86b8", 4))
    m.box("body", "tronco", (-2.8, 4.4, -1.5), (2.8, 9.0, 4.8), pelo("3b3162", 1))
    m.box("body", "peito", (-3.2, 4.1, -4.4), (3.2, 9.8, -1.0), pelo("453a73", 2))
    m.box("body", "gola", (-2.2, 4.0, -4.8), (2.2, 6.8, -3.9), pelo("a9a2d2", 5))
    for i, (z, y) in enumerate(((-2.6, 9.8), (-.4, 9.1), (1.8, 9.0))):
        m.box("body", f"crista{i}", (-.6, y - .2, z - .7), (.6, y + 1.3 - i * .3, z + .7), luz("7a4fe0", "c6a6ff"))
    m.box("head", "cranio", (-3, 7.4, -8.6), (3, 12.4, -3.6), rosto("4a3f7c", "d9a8ff", 6, linha=3, cols=(2, 3)))
    m.box("head", "focinho", (-1.4, 7.4, -10.8), (1.4, 9.6, -8.5), pelo("9b94c6", 7))
    m.box("head", "nariz", (-.7, 8.9, -11.1), (.7, 9.8, -10.6), pelo("17132a", 8))
    for n, s in (("d", 1), ("e", -1)):
        m.box("head", "orelha_" + n, (s * 2.2 - .9, 12.2, -6.2), (s * 2.2 + .9, 14.4, -5.0), pelo("2a2347", 9))
        m.box("head", "orelha_ponta_" + n, (s * 2.4 - .5, 14.3, -5.9), (s * 2.4 + .5, 15.5, -5.2), luz("7a4fe0", "c6a6ff"))
    m.box("tail", "rabo", (-1.1, 7.0, 4.4), (1.1, 9.2, 8.2), pelo("322a52", 10))
    m.box("tail", "rabo_ponta", (-.8, 7.4, 8.1), (.8, 8.9, 10.4), luz("8f66ee", "d6c0ff"))

    def idle(k):
        a = TAU * k
        return {"body": {"p": [0, .18 * math.sin(a), 0]}, "head": {"r": [3 * math.sin(a), 6 * math.sin(a), 0]},
                "tail": {"r": [8, 14 * math.sin(2 * a), 0]}}

    def move(k):
        a = TAU * k
        p = {n: {"r": [34 * math.sin(a + (0 if n in ("legFR", "legBL") else math.pi)), 0, 0]} for n in pernas}
        p["body"] = {"p": [0, .5 * abs(math.sin(a)), 0], "r": [2 * math.sin(2 * a), 0, 0]}
        p["tail"] = {"r": [22, 10 * math.sin(a), 0]}
        p["head"] = {"r": [-4 * math.sin(2 * a), 0, 0]}
        return p

    def act(k):
        e = pulso(k)
        return {"body": {"p": [0, 1.0 * e, -2.6 * e], "r": [-10 * e, 0, 0]}, "head": {"r": [-20 * e, 0, 0]},
                "legFR": {"r": [48 * e, 0, 0]}, "legFL": {"r": [48 * e, 0, 0]}, "tail": {"r": [30 * e, 0, 0]}}

    clipe(m, "idle", 2.0, "loop", idle)
    clipe(m, "move", .5, "loop", move)
    clipe(m, "act", .5, "hold", act)
    return m


# ================================================================ Lume do Orvalho
def lume():
    m = K.Rig("fam_lume")
    m.bone("root", None, (0, 0, 0))
    m.bone("body", "root", (0, 4, 0))
    m.bone("wingR", "body", (1.6, 5.5, .6))
    m.bone("wingL", "body", (-1.6, 5.5, .6))
    m.bone("cauda", "body", (0, 3.2, 1.5))
    m.box("body", "miolo", (-2.2, 2.2, -2.2), (2.2, 6.4, 2.2), rosto("bff5da", "17463c", 1, linha=3, cols=(1, 2)))
    m.box("body", "chapeu", (-2.8, 6.2, -2.8), (2.8, 7.4, 2.8), pelo("6e58b8", 2))
    m.box("body", "chapeu_topo", (-1.7, 7.3, -1.7), (1.7, 8.6, 1.7), pelo("8a72d6", 3))
    m.box("body", "talo", (-.4, 8.5, -.4), (.4, 10.0, .4), pelo("3f7a5c", 4))
    m.box("body", "gota", (-.8, 9.8, -.8), (.8, 11.2, .8), luz("8fe8ff", "ffffff"))
    for n, x, z in (("fd", 2.2, -2.4), ("fe", -2.2, -2.4), ("td", 2.2, 2.4), ("te", -2.2, 2.4)):
        m.box("body", "petala_" + n, (x - .6, 5.4, z - .4), (x + .6, 6.4, z + .4), pelo("b59cf0", 5))
    for n, s in (("wingR", 1), ("wingL", -1)):
        def asa(f, u, v, W, H, s=s):
            if f not in ("up", "down"):
                return None
            x, y = (u + .5) / W * 2 - 1, (v + .5) / H * 2 - 1
            if x * x + y * y > 1.05:
                return None
            return (hexc("e9fffb"), True) if abs(y - x * .3 * s) < .16 else hexc("8fd8cf")
        x0, x1 = sorted((s * 1.8, s * 8.2))
        m.box(n, n + "_folha", (x0, 5.4, -1.4), (x1, 5.6, 3.4), asa)
    m.box("cauda", "lanterna", (-1.3, .6, .2), (1.3, 2.4, 2.8), luz("ffe98a", "fffbe0"))
    m.box("cauda", "lanterna_ponta", (-.7, -.2, 1.2), (.7, .7, 2.4), luz("ffd24a", "ffe98a"))

    def base(k, batidas, abre, sobe):
        a = TAU * k
        flap = abre * math.sin(a * batidas)
        return {"body": {"p": [0, sobe * math.sin(a), 0]}, "wingR": {"r": [0, 0, 12 + flap]}, "wingL": {"r": [0, 0, -12 - flap]},
                "cauda": {"r": [8 * math.sin(a), 0, 0]}}

    def move(k):
        p = base(k, 4, 30, .5)
        p["body"]["r"] = [-16, 0, 0]
        return p

    def act(k):
        p = base(k, 6, 42, 0)
        e = pulso(k)
        p["body"] = {"p": [0, 2.4 * e, 0], "r": [0, 360 * min(1.0, k / .9) if k < .9 else 360, 0], "s": [1 + .25 * e] * 3}
        return p

    clipe(m, "idle", 1.5, "loop", lambda k: base(k, 3, 26, .8))
    clipe(m, "move", .75, "loop", move)
    clipe(m, "act", .75, "hold", act)
    return m


# ================================================================ Pequeno Vigia
def vigia():
    m = K.Rig("fam_vigia")
    m.bone("root", None, (0, 0, 0))
    m.bone("body", "root", (0, 4, 0))
    m.bone("head", "body", (0, 10, 0))
    m.bone("armR", "body", (4.2, 9, 0))
    m.bone("armL", "body", (-4.2, 9, 0))
    for n, s in (("rightLeg", 1), ("leftLeg", -1)):
        m.bone(n, "root", (s * 1.8, 4, 0))
        m.box(n, n + "_perna", (s * 1.8 - 1.1, 1.2, -1.1), (s * 1.8 + 1.1, 4.2, 1.1), pelo("6d6a66", 1))
        m.box(n, n + "_pe", (s * 1.9 - 1.5, 0, -2.2), (s * 1.9 + 1.5, 1.4, 1.4), pelo("8a8780", 2))
    m.box("body", "tronco", (-3.6, 3.8, -2.6), (3.6, 10.2, 2.6), pelo("7d7a74", 3))
    m.box("body", "cinta", (-3.8, 3.8, -2.8), (3.8, 5.0, 2.8), pelo("b06a3c", 4))
    m.box("body", "aro", (-2.0, 5.8, -3.0), (2.0, 9.4, -2.5), pelo("c9804a", 5))
    m.box("body", "coracao", (-1.1, 6.7, -3.4), (1.1, 8.9, -2.9), luz("49d6ff", "d8f8ff"))
    m.box("body", "musgo", (-4.0, 9.8, -1.8), (-1.6, 10.8, 2.0), pelo("4f7d3f", 6))
    m.box("head", "cabeca", (-2.9, 10.2, -2.4), (2.9, 14.2, 2.4), pelo("928e86", 7))

    def fenda(f, u, v, W, H):
        return (hexc("8ae8ff") if 0 < u < W - 1 else hexc("2b7fa0"), True)
    m.box("head", "viseira", (-2.2, 11.6, -2.7), (2.2, 12.8, -2.3), fenda)
    m.box("head", "elmo", (-3.1, 14.0, -2.6), (3.1, 15.0, 2.6), pelo("b06a3c", 8))
    m.box("head", "antena", (1.2, 14.9, -.4), (2.0, 16.8, .4), pelo("b06a3c", 9))
    m.box("head", "antena_luz", (1.0, 16.6, -.6), (2.2, 17.8, .6), luz("49d6ff", "d8f8ff"))
    for n, s in (("armR", 1), ("armL", -1)):
        m.box(n, n + "_ombro", (s * 5 - 1.4, 8.0, -1.4), (s * 5 + 1.4, 10.6, 1.4), pelo("b06a3c", 10))
        m.box(n, n + "_braco", (s * 5.2 - .9, 4.8, -.9), (s * 5.2 + .9, 8.2, .9), pelo("6d6a66", 11))
        m.box(n, n + "_punho", (s * 5.3 - 1.5, 2.4, -1.6), (s * 5.3 + 1.5, 5.0, 1.6), pelo("8a8780", 12))

    def idle(k):
        a = TAU * k
        return {"body": {"p": [0, .2 * math.sin(a), 0]}, "head": {"r": [0, 18 * math.sin(a), 0]},
                "armR": {"r": [3 * math.sin(a), 0, 3]}, "armL": {"r": [3 * math.sin(a), 0, -3]}}

    def move(k):
        s = math.sin(TAU * k)
        return {"rightLeg": {"r": [32 * s, 0, 0]}, "leftLeg": {"r": [-32 * s, 0, 0]},
                "armR": {"r": [-24 * s, 0, 4]}, "armL": {"r": [24 * s, 0, -4]},
                "body": {"p": [0, .4 * abs(s), 0], "r": [0, 0, 4 * s]}}

    def act(k):
        e = pulso(k)
        return {"armR": {"r": [92 * e, 0, 4]}, "armL": {"r": [92 * e, 0, -4]}, "body": {"p": [0, 0, -1.4 * e], "r": [-8 * e, 0, 0]},
                "head": {"r": [8 * e, 0, 0]}}

    clipe(m, "idle", 3.0, "loop", idle)
    clipe(m, "move", .75, "loop", move)
    clipe(m, "act", .75, "hold", act)
    return m


# ================================================================ Gralha do Vento
def gralha():
    m = K.Rig("fam_gralha")
    m.bone("root", None, (0, 0, 0))
    m.bone("body", "root", (0, 4, 0))
    m.bone("head", "body", (0, 6.5, -2.5))
    m.bone("wingR", "body", (2.2, 6, -.5))
    m.bone("wingL", "body", (-2.2, 6, -.5))
    m.bone("tail", "body", (0, 5, 3))
    m.box("body", "tronco", (-2.3, 2.6, -2.8), (2.3, 6.8, 3.2), pelo("dbe8f6", 1))
    m.box("body", "dorso", (-2.0, 6.5, -1.6), (2.0, 7.4, 3.0), pelo("6f8fc0", 2))
    m.box("body", "peito", (-1.7, 2.4, -3.2), (1.7, 5.2, -2.4), pelo("ffffff", 3))
    for s in (1, -1):
        m.box("body", f"pata{s}", (s * 1.1 - .35, .6, -.4), (s * 1.1 + .35, 2.8, .3), pelo("c9804a", 4))
        m.box("body", f"garra{s}", (s * 1.1 - .7, 0, -1.4), (s * 1.1 + .7, .7, .5), pelo("a86434", 5))
    m.box("head", "cabeca", (-2.1, 6.0, -5.0), (2.1, 10.0, -1.2), rosto("eaf3ff", "2a6fd0", 6, linha=2, cols=(1, 2)))
    m.box("head", "bico", (-.9, 6.8, -7.2), (.9, 8.2, -4.9), pelo("e3a14c", 7))
    m.box("head", "bico_ponta", (-.45, 6.4, -7.9), (.45, 7.5, -7.1), pelo("a86434", 8))
    m.box("head", "topete", (-.5, 9.8, -3.6), (.5, 11.4, -2.0), pelo("6f8fc0", 9))
    m.box("head", "topete2", (-.4, 10.4, -2.1), (.4, 12.2, -.9), luz("9fd8ff", "ffffff"))
    m.box("head", "aro", (-2.3, 6.3, -2.2), (2.3, 7.0, -1.4), pelo("d9914f", 10))
    for n, s in (("wingR", 1), ("wingL", -1)):
        for i, (a, b, z0, z1, cor) in enumerate(((2.1, 5.2, -2.0, 2.8, "9db8e0"), (5.0, 7.8, -1.4, 2.4, "6f8fc0"), (7.6, 9.8, -.6, 2.0, "34477a"))):
            x0, x1 = sorted((s * a, s * b))
            m.box(n, f"{n}_{i}", (x0, 5.6 - i * .08, z0), (x1, 6.4 - i * .08, z1), pelo(cor, 11 + i))
    m.box("tail", "cauda", (-1.6, 4.4, 3.0), (1.6, 5.4, 6.4), pelo("6f8fc0", 14))
    m.box("tail", "cauda_ponta", (-2.2, 4.5, 6.3), (2.2, 5.2, 8.6), pelo("34477a", 15))

    def voa(k, batidas, abre, sobe, inclina):
        a = TAU * k
        flap = abre * math.sin(a * batidas)
        return {"body": {"p": [0, sobe * math.sin(a), 0], "r": [inclina, 0, 0]}, "wingR": {"r": [0, 0, flap]},
                "wingL": {"r": [0, 0, -flap]}, "tail": {"r": [7 * math.sin(a), 0, 0]}, "head": {"r": [-inclina, 0, 0]}}

    def idle(k):
        p = voa(k, 2, 28, .9, 0)
        p["head"] = {"r": [0, 22 * math.sin(TAU * k), 0]}
        return p

    def act(k):
        p = voa(k, 3, 48, 0, 0)
        e = pulso(k)
        p["body"] = {"p": [0, 2.0 * e, 0], "r": [20 * e, 0, 0]}
        p["head"] = {"r": [-26 * e, 0, 0]}
        return p

    clipe(m, "idle", 1.5, "loop", idle)
    clipe(m, "move", .5, "loop", lambda k: voa(k, 1, 42, .5, -14))
    clipe(m, "act", .75, "hold", act)
    return m


# ================================================================ Servo de ossos
def servo():
    m = K.Rig("servo_ossos")
    m.bone("root", None, (0, 0, 0))
    m.bone("body", "root", (0, 10, 0))
    m.bone("head", "body", (0, 18, 0))
    m.bone("rightArm", "body", (3.6, 17, 0))
    m.bone("leftArm", "body", (-3.6, 17, 0))
    osso = lambda s: pelo("cfc9b4", s, .2, -.34)
    for n, s in (("rightLeg", 1), ("leftLeg", -1)):
        m.bone(n, "root", (s * 1.6, 10, 0))
        m.box(n, n + "_femur", (s * 1.6 - .7, 5.0, -.7), (s * 1.6 + .7, 10.2, .7), osso(1))
        m.box(n, n + "_joelho", (s * 1.6 - 1, 4.4, -1), (s * 1.6 + 1, 5.6, 1), osso(2))
        m.box(n, n + "_canela", (s * 1.6 - .6, .8, -.6), (s * 1.6 + .6, 4.6, .6), osso(3))
        m.box(n, n + "_pe", (s * 1.6 - 1, 0, -2.0), (s * 1.6 + 1, 1.0, .8), osso(4))
    m.box("body", "bacia", (-2.6, 9.6, -1.2), (2.6, 11.2, 1.2), osso(5))
    m.box("body", "espinha", (-.6, 11.0, .2), (.6, 18.0, 1.4), osso(6))
    for i, (y, w) in enumerate(((12.6, 2.4), (14.4, 3.0), (16.2, 3.2))):
        m.box("body", f"costela{i}", (-w, y, -1.6), (w, y + .9, 1.5), osso(7 + i))
    m.box("body", "clavicula", (-3.6, 17.3, -.8), (3.6, 18.2, 1.0), osso(10))
    m.box("body", "alma", (-.9, 13.6, -.8), (.9, 15.6, .2), luz("8a63e6", "d8c4ff"))
    m.box("body", "farrapo", (-2.8, 7.6, -1.4), (2.8, 9.8, 1.5), lambda f, u, v, W, H: None if f in ("up", "down") or v > H - 3 and (u // 2) % 2 else pelo("3a2f57", 11)(f, u, v, W, H))

    cranio = osso(12)

    def cara(f, u, v, W, H):
        if f == "north":
            if 3 <= v <= 4 and (1 <= u <= 2 or W - 3 <= u <= W - 2):
                return (hexc("b6ffcf"), True)
            if 2 <= v <= 5 and (1 <= u <= 3 or W - 4 <= u <= W - 2):
                return hexc("1d1830")
            if v == H - 2 and u % 2 and 1 < u < W - 2:
                return hexc("1d1830")
        return cranio(f, u, v, W, H)
    m.box("head", "cranio", (-3, 19.0, -3), (3, 24.0, 2.6), cara)
    m.box("head", "queixo", (-2, 18.0, -2.8), (2, 19.2, .4), osso(13))
    for n, s in (("rightArm", 1), ("leftArm", -1)):
        m.box(n, n + "_ombro", (s * 4.2 - 1.1, 16.6, -1.1), (s * 4.2 + 1.1, 18.4, 1.1), osso(14))
        m.box(n, n + "_braco", (s * 4.3 - .6, 12.2, -.6), (s * 4.3 + .6, 16.8, .6), osso(15))
        m.box(n, n + "_antebraco", (s * 4.4 - .5, 8.4, -.8), (s * 4.4 + .5, 12.4, .2), osso(16))
        m.box(n, n + "_mao", (s * 4.4 - .9, 7.0, -1.4), (s * 4.4 + .9, 8.6, .2), osso(17))
    m.box("rightArm", "cabo", (3.9, 7.4, -5.0), (4.9, 8.2, -.8), pelo("5a3b28", 18))
    m.box("rightArm", "lamina", (4.0, 7.2, -10.0), (4.8, 8.4, -5.0), pelo("9aa0ac", 19, .3))

    def idle(k):
        a = TAU * k
        return {"body": {"p": [0, .15 * math.sin(a), 0], "r": [-4 + 1.5 * math.sin(a), 0, 0]}, "head": {"r": [0, 8 * math.sin(a), 6 * math.sin(a)]},
                "rightArm": {"r": [10, 0, 5]}, "leftArm": {"r": [6, 0, -5]}}

    def move(k):
        s = math.sin(TAU * k)
        return {"rightLeg": {"r": [34 * s, 0, 0]}, "leftLeg": {"r": [-34 * s, 0, 0]}, "rightArm": {"r": [12 - 22 * s, 0, 5]},
                "leftArm": {"r": [8 + 28 * s, 0, -5]}, "body": {"p": [0, .5 * abs(s), 0], "r": [-8, 5 * s, 0]}}

    def act(k):
        sobe = min(1.0, k / .35) if k < .4 else 0
        bate = min(1.0, max(0.0, (k - .4) / .2))
        volta = max(0.0, (k - .7) / .3)
        x = 140 * sobe if k < .4 else 140 + (40 - 140) * bate + (10 - 40) * volta
        return {"rightArm": {"r": [x, 0, 5]}, "leftArm": {"r": [20 * bate * (1 - volta), 0, -5]},
                "body": {"r": [-18 * bate * (1 - volta) + 8 * sobe, -12 * sobe, 0]}, "rightLeg": {"r": [18 * bate * (1 - volta), 0, 0]}}

    clipe(m, "idle", 2.5, "loop", idle)
    clipe(m, "move", .75, "loop", move)
    clipe(m, "act", .75, "hold", act)
    return m


def main():
    for fn in (lobo, lume, vigia, gralha, servo):
        K.write(fn(), ("idle", "move", "act"))


if __name__ == "__main__":
    main()
