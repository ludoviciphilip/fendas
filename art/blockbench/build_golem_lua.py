#!/usr/bin/env python3
"""Golem de gelo da Lua de Sangue (fendas:golem_lua), de docs/concept/golem_gelo/. Frente = -Z, direita = +X.

Clipes: idle e move (laços), act e queda (seguram), o mesmo contrato dos familiares.
Rodar: (ulimit -S -v 3000000; timeout 300 /usr/bin/python3 art/blockbench/build_golem_lua.py)
"""
import math
import sys

sys.dont_write_bytecode = True
import bandidos_kit as K
import build_dis_desbotados as D
import build_familiares as F
from build_dis_desbotados import hexc, rnd, tone

TAU = 2 * math.pi
S, C = math.sin, math.cos
CLIPES = ("idle", "move", "act", "queda")
DUR = {"idle": 4.0, "move": .875, "act": 1.25, "queda": .875}
IMPACTO = .25


# ================================================================ pintura
def mistura(a, b, k):
    k = max(0.0, min(1.0, k))
    return tuple(round(i + (j - i) * k) for i, j in zip(a, b))


def dist_seg(p, a, b):
    ax, ay, bx, by = a[0], a[1], b[0], b[1]
    dx, dy = bx - ax, by - ay
    k = max(0.0, min(1.0, ((p[0] - ax) * dx + (p[1] - ay) * dy) / (dx * dx + dy * dy or 1)))
    return math.hypot(p[0] - ax - k * dx, p[1] - ay - k * dy)


def gelo(veios=None, tom=0.0, vira=False, borda=True, junta="", faixa=(0.0, 1.0)):
    """gelo azul-escuro: um plano grande de luz e um de sombra por face, chanfro de 1 px; `veios` = {face: [linhas]}
    em coordenadas 0..1 da face, miolo aceso e margem vermelha escura."""
    base = {"up": "4f7fae", "north": "2a4170", "south": "283d6a", "east": "22345e", "west": "22345e", "down": "131c38"}
    veios = veios or {}

    def p(f, u, v, W, H):
        c = tone(hexc(base[f]), tom)
        x, y = (u + .5) / W, (v + .5) / H
        if f not in ("up", "down"):
            s = (1 - x if vira else x) * .9 + faixa[0] + y * (faixa[1] - faixa[0])
            if s < .62:
                c = tone(c, .13)
            elif s < .74:
                c = tone(c, .06)
            elif s > 1.45:
                c = tone(c, -.2)
        elif f == "up" and x + y > 1.25:
            c = tone(c, -.13)
        if borda and W > 2 and H > 2:
            if v == 0 and junta != "cima":
                c = mistura(c, hexc("86bede"), .55 if f != "down" else .1)
            elif v == H - 1 and junta != "baixo" or u == W - 1:
                c = mistura(c, hexc("0b1026"), .55)
            elif u == 0:
                c = mistura(c, hexc("5f93bf"), .3)
        for linha in veios.get(f, ()):
            pts = [(a * W, b * H) for a, b in linha]
            d = min(dist_seg((u + .5, v + .5), a, b) for a, b in zip(pts, pts[1:]))
            if d < .5:
                return (hexc("ff3440" if y < .55 else "e8202f"), True)
            if d < 1.15:
                c = mistura(c, hexc("6a1232"), .8)
        return c
    return p


def cristal(t0, t1, vira=False):
    """trecho t0..t1 (0 = raiz) de um cristal: vermelho aceso na base, azul-claro na ponta, duas facetas."""
    paradas = ((0, "ff2a38"), (.2, "d8182f"), (.34, "861838"), (.47, "45285a"), (.6, "2a4278"), (.76, "3a66a0"), (.9, "68a8cc"), (1.0, "b8ecf6"))

    def cor(t):
        for (a, x), (b, y) in zip(paradas, paradas[1:]):
            if t <= b:
                return mistura(hexc(x), hexc(y), (t - a) / (b - a))
        return hexc(paradas[-1][1])

    def p(f, u, v, W, H):
        if f == "down":
            return (cor(t0), True) if t0 < .3 else tone(cor(t0), -.35)
        if f == "up":
            return (tone(cor(t1), .2), True) if t1 > .94 else tone(cor(t1), .2)
        t = t1 - (v + .5) / H * (t1 - t0)
        t = round((t + (.025 if (u // 2) % 2 else -.025)) * 22) / 22  # degraus em dentes, como no desenho
        c = cor(max(0, min(1, t)))
        claro = (u < W / 2) != vira
        c = tone(c, {"north": .0, "south": .02, "east": -.16, "west": -.1}[f] + (.13 if claro else -.08))
        if u == 0 and W > 3:
            c = mistura(c, hexc("9ad4ea"), .4 * max(0, t - .25))
        elif u == W - 1 and W > 3:
            c = mistura(c, hexc("0b1026"), .45)
        return (c, True) if t < .3 or t > .94 else c
    return p


def rosto():
    linhas = ("LLLLLLLLLLLLL",
              "lbbbbbbbbbbbd",
              "lbbbbbbbbbbbd",
              "ooooooooooooo",
              "oRRRRoooRRRRo",
              "orrRRRoRRRrro",
              "boooorRroooob",
              "bbbbdoRodbbbb",
              "bbbbdoRodbbbb",
              "bbbbdoRodbbbb",
              "bbbbdoRodbbbb",
              "lbbbdorodbbbd",
              "lbbbdooodbbbd",
              "dddddoooddddd")
    pal = {"L": "86bede", "l": "46719e", "b": "2a4170", "d": "16213f", "o": "0a0e20", "R": "ff3a44", "r": "a81830"}
    resto = gelo(tom=-.05)

    def p(f, u, v, W, H):
        if f != "north":
            return resto(f, u, v, W, H)
        ch = linhas[min(len(linhas) - 1, v * len(linhas) // H)][min(12, u * 13 // W)]
        return (hexc(pal[ch]), True) if ch in "Rr" else hexc(pal[ch])
    return p


def brasa():
    def p(f, u, v, W, H):
        meio = abs(u - (W - 1) / 2) <= W * .22 and abs(v - (H - 1) / 2) <= H * .22
        borda = u in (0, W - 1) or v in (0, H - 1)
        return (hexc("ffb0a0" if meio else "b8142c" if borda else "ff3440"), True)
    return p


# ================================================================ modelo
# (nome, base x/y/z, ângulo lateral, inclinação para trás, comprimento, grossura)
CRISTAIS = [("c0", (0, 25.5, 5.0), 0, 8, 21.5, 3.8)]
for _s, _n in ((1, "d"), (-1, "e")):
    CRISTAIS += [(f"{_n}1", (_s * 2.6, 25.0, 6.8), _s * 15, 27, 18.5, 3.0),
                 (f"{_n}2", (_s * 3.4, 25.0, 4.6), _s * 27, 11, 20.0, 3.4),
                 (f"{_n}3", (_s * 4.6, 24.0, 6.4), _s * 45, 24, 15.5, 2.9),
                 (f"{_n}4", (_s * 5.4, 23.0, 5.2), _s * 68, 9, 12.5, 2.6),
                 (f"{_n}5", (_s * 4.0, 21.5, 6.6), _s * 100, 40, 8.5, 2.2),
                 (f"{_n}b", (_s * 2.2, 23.0, 7.4), _s * 40, 62, 9.5, 2.5)]
CRISTAIS += [("t1", (0, 23.5, 7.2), 0, 43, 14.0, 3.6), ("t2", (0, 20.5, 6.8), 0, 98, 7.0, 2.4)]
RY = 21  # escudos abertos: a ponta de trás sai para fora, a face rachada aparece de frente


def golem():
    m = K.Rig("golem_lua")
    m.bone("root", None, (0, 0, 0))
    m.bone("body", "root", (0, 13, 0))
    m.bone("chest", "body", (0, 18.5, 0))
    m.bone("head", "chest", (0, 26.5, -4))
    m.bone("fan", "chest", (0, 23.5, 5.5))
    m.bone("core", "chest", (0, 22.6, -6.2))

    def lados():
        return (("right", 1), ("left", -1))

    def bx(bone, nome, s, xa, xb, y0, y1, z0, z1, paint, **kw):
        x0, x1 = sorted((s * xa, s * xb))
        m.box(bone, nome, (x0, y0, z0), (x1, y1, z1), paint, **kw)

    # ---------------- pernas curtas, dobradas e afastadas
    for n, s in lados():
        m.bone(n + "Leg", "root", (s * 4.2, 12.5, 0))
        m.bone(n + "Shin", n + "Leg", (s * 6.0, 7.2, -.8))
        m.bone(n + "Foot", n + "Shin", (s * 6.4, 2.6, 0))
        v = {"north": [[(.6, 0), (.4, .4), (.62, .65), (.45, 1)]], "east": [[(.3, .1), (.6, .55), (.4, .9)]], "west": [[(.3, .1), (.6, .55), (.4, .9)]],
             "south": [[(.45, 0), (.6, .5), (.4, 1)]]}
        bx(n + "Leg", n + "_coxa", s, 2.5, 7.4, 7.2, 13.0, -2.8, 2.4, gelo(v, vira=s < 0), rot=[0, 0, s * 15], pivot=[s * 4.6, 10.2, 0])
        bx(n + "Shin", n + "_joelho", s, 3.8, 8.9, 5.7, 8.7, -3.9, 1.4, gelo(tom=.1, vira=s < 0))
        bx(n + "Shin", n + "_canela", s, 4.1, 8.4, 2.3, 6.6, -2.3, 2.2, gelo(v, -.04, s < 0))
        bx(n + "Foot", n + "_pe", s, 3.5, 9.5, 0, 2.8, -4.6, 3.4, gelo(tom=-.02, vira=s < 0))
        bx(n + "Foot", n + "_bico", s, 4.1, 8.9, .12, 1.9, -6.2, -4.4, gelo(tom=.08))
        bx(n + "Foot", n + "_calcanhar", s, 4.6, 8.2, .18, 2.2, 3.3, 4.6, gelo(tom=-.1))

    # ---------------- quadril e abdômen
    m.box("body", "quadril", (-5.6, 10.6, -3.4), (5.6, 14.2, 3.4), gelo({"north": [[(.5, 0), (.5, .5), (.3, 1)], [(.5, .5), (.72, 1)]]}, -.08))
    m.box("body", "tanga", (-2.4, 8.8, -4.3), (2.4, 12.6, -3.1), gelo({"north": [[(.55, 0), (.4, .5), (.55, .85)]]}, .06))
    m.box("body", "tanga_tras", (-2.8, 9.4, 3.0), (2.8, 12.8, 4.0), gelo(tom=-.08))
    for n, s in lados():
        bx("body", "anca_" + n, s, 5.2, 7.2, 10.4, 14.6, -2.6, 2.6, gelo(tom=.04, vira=s < 0))
    ventre = {"north": [[(.5, 0), (.5, .45), (.3, .7), (.34, 1)], [(.5, .45), (.7, .66), (.66, 1)]], "south": [[(.5, 0), (.45, .5), (.55, 1)]]}
    m.box("body", "abdomen", (-4.9, 13.8, -3.2), (4.9, 19.4, 3.2), gelo(ventre, -.1))
    m.box("body", "cinta", (-5.8, 15.6, -3.9), (5.8, 18.2, 3.8), gelo(ventre))

    # ---------------- tórax fundo
    costas = {"south": [[(.5, .5), (.2, .25), (.05, .3)], [(.5, .5), (.8, .25), (.95, .3)], [(.5, .5), (.45, .8), (.55, 1)]],
              "east": [[(.5, 0), (.6, .4), (.35, .75)]], "west": [[(.5, 0), (.6, .4), (.35, .75)]]}
    m.box("chest", "torax", (-7.6, 18.6, -4.6), (7.6, 27.2, 4.8), gelo(costas, -.06))
    for n, s in lados():
        # veios espelhados saindo do centro do peito
        def esp(l, s=s):
            return [[(a if s > 0 else 1 - a, b) for a, b in linha] for linha in l]
        # face norte vista de fora: u = 0 é o lado +X
        pv = {"north": esp([[(1, .0), (.95, .5), (1, 1)], [(.96, .34), (.74, .3), (.6, .36), (.38, .3), (.24, .16)], [(.98, .66), (.82, .72), (.68, .66), (.5, .74)],
                            [(.96, .9), (.84, .98)]])}
        bx("chest", "peitoral_" + n, s, .25, 8.3, 20.6, 26.6, -6.0, -4.4, gelo(pv, .03, s < 0))
        bx("chest", "costela_" + n, s, .25, 6.4, 18.3, 20.7, -5.5, -4.4, gelo(tom=-.03, vira=s < 0))
        bx("chest", "trapezio_" + n, s, 3.4, 8.2, 26.6, 29.0, -2.8, 4.4, gelo(tom=.05, vira=s < 0), rot=[0, 0, s * -12], pivot=[s * 5.8, 27.8, 0])
    m.box("chest", "corcova", (-5.6, 20.4, 4.4), (5.6, 27.6, 7.2), gelo(costas, -.02))
    m.box("chest", "gola", (-4.4, 26.8, -1.6), (4.4, 29.0, 4.6), gelo(tom=-.1))
    m.box("core", "nucleo", (-.55, 21.2, -6.6), (.55, 24.8, -5.7), brasa())

    # ---------------- cabeça enterrada nos ombros
    m.box("head", "cabeca", (-3.2, 25.4, -8.2), (3.2, 32.4, -2.6), rosto())
    m.box("head", "coroa", (-2.6, 32.2, -7.7), (2.6, 33.5, -3.2), gelo(tom=.1))
    m.box("head", "crista", (-.9, 31.4, -8.7), (.9, 34.1, -6.4), gelo(tom=.16))
    for n, s in lados():
        bx("head", "tempora_" + n, s, 3.0, 4.2, 27.2, 31.8, -7.4, -3.2, gelo(tom=.02, vira=s < 0))
    m.box("head", "queixo", (-2.2, 24.6, -7.6), (2.2, 25.7, -4.2), gelo(tom=-.12))

    # ---------------- braços e escudos
    for n, s in lados():
        a, f, e, e2 = n + "Arm", n + "Forearm", n + "Shield", n + "ShieldTop"
        m.bone(a, "chest", (s * 9.0, 25.6, .4))
        m.bone(f, a, (s * 10.2, 17.6, .4))
        m.bone(e, f, (s * 13.4, 12.0, -1.6))
        m.bone(e2, e, (s * 13.4, 14.0, -1.6))
        om = {"up": [[(.1, .5), (.5, .45), (.9, .7)]], "north": [[(.2, 0), (.5, .45), (.4, 1)]], "east": [[(.6, 0), (.4, .5), (.6, 1)]], "west": [[(.6, 0), (.4, .5), (.6, 1)]],
              "south": [[(.2, 0), (.5, .45), (.4, 1)]]}
        bx(a, n + "_ombreira", s, 7.4, 12.8, 23.2, 29.0, -3.8, 4.2, gelo(om, .04, s < 0), rot=[0, 0, s * -10], pivot=[s * 10, 26, 0])
        bx(a, n + "_ombro_topo", s, 8.6, 12.0, 28.6, 30.6, -2.6, 3.0, gelo(tom=.1, vira=s < 0), rot=[0, 0, s * -10], pivot=[s * 10, 26, 0])
        bx(a, n + "_aba", s, 8.0, 13.2, 21.8, 23.6, -3.4, 3.8, gelo(tom=-.1))
        bx(a, n + "_braco", s, 8.4, 11.8, 16.8, 22.2, -1.6, 2.4, gelo(om, -.08, s < 0))
        bx(f, n + "_cotovelo", s, 8.7, 12.4, 15.6, 18.2, -2.0, 3.2, gelo(tom=.02))
        bx(f, n + "_antebraco", s, 8.2, 12.5, 9.2, 16.0, -3.0, 2.2, gelo(om, 0, s < 0))
        bx(f, n + "_pulso", s, 8.0, 12.7, 9.0, 11.0, -3.3, 2.5, gelo(tom=.1))
        bx(f, n + "_punho", s, 8.4, 12.3, 5.6, 9.2, -3.6, 1.4, gelo(tom=-.06, vira=s < 0))

        cx, cz = s * 13.4, -1.6
        gira = dict(rot=[0, s * RY, 0], pivot=[cx, 12, cz])

        def lj(bone, nome, x0, x1, y0, y1, z0, z1, paint, s=s, cx=cx, cz=cz, gira=gira):
            """x = espessura (positivo para fora), z = comprimento."""
            a0, a1 = sorted((cx + s * x0, cx + s * x1))
            m.box(bone, nome, (a0, y0, cz + z0), (a1, y1, cz + z1), paint, **gira)

        fora = "east" if s > 0 else "west"
        dentro = "west" if s > 0 else "east"
        alto = {fora: [[(.5, .42), (.5, 1)], [(.5, .75), (.3, 1)]], dentro: [[(.45, .3), (.6, .7), (.5, 1)]]}
        baixo = {fora: [[(.5, 0), (.52, .3), (.36, .52), (.4, .8), (.3, .95)], [(.52, .3), (.74, .5), (.7, .78)], [(.36, .52), (.12, .6)], [(.74, .5), (.92, .44)]],
                 dentro: [[(.5, 0), (.4, .4), (.55, .7)]]}
        lj(e, n + "_laje_baixo", -1.2, 1.2, 1.0, 13.0, -6.4, 6.4, gelo(baixo, .07, s < 0, junta="cima", faixa=(.48, 1.0)))
        lj(e2, n + "_laje_alto", -1.15, 1.15, 13.0, 23.6, -6.4, 6.4, gelo(alto, .07, s < 0, junta="baixo", faixa=(0.0, .48)))
        lj(e, n + "_quina_baixo", -1.35, 1.35, .8, 13.0, -7.3, -6.2, gelo(tom=.24, junta="cima"))
        lj(e2, n + "_quina_alto", -1.5, 1.5, 13.0, 25.0, -7.5, -6.2, gelo(tom=.26, junta="baixo"))
        lj(e, n + "_dorso_baixo", -1.3, 1.3, .8, 13.0, 6.2, 7.1, gelo(tom=.1, junta="cima"))
        lj(e2, n + "_dorso_alto", -1.3, 1.3, 13.0, 24.4, 6.2, 7.1, gelo(tom=.14, junta="baixo"))
        lj(e2, n + "_ameia", -1.2, 1.2, 23.4, 24.6, -6.4, -3.0, gelo(tom=.14))
        lj(e2, n + "_fecho", 1.0, 2.3, 17.0, 25.4, -2.0, 2.0, gelo({fora: [[(.5, .72), (.5, 1)]]}, .14, s < 0))

    # ---------------- leque de cristais
    for nome, base, ang, tras, comp, g in CRISTAIS:
        b = "cr_" + nome
        m.bone(b, "fan", base)
        x, y, z = base
        g *= 1.1
        kw = dict(rot=[tras, 0, -ang], pivot=list(base))
        corpo = comp * (.84 if comp > 10 else .76)
        meio = comp * .93
        v = nome[0] == "e"
        g *= 1.16
        kw = dict(rot=[tras, 0, -ang], pivot=list(base))
        m.box(b, nome + "_haste", (x - g / 2, y, z - g / 2), (x + g / 2, y + corpo, z + g / 2), cristal(0, corpo / comp, v), **kw)
        if comp > 10:
            m.box(b, nome + "_quina", (x - g * .5 + .05, y + corpo, z - g * .34), (x + g * .24, y + meio, z + g * .34), cristal(corpo / comp, .93, v), **kw)
            m.box(b, nome + "_ponta", (x - g * .44, y + meio, z - g * .2), (x - g * .04, y + comp, z + g * .2), cristal(.93, .98, v), **kw)
            m.box(b, nome + "_fio", (x - g * .36, y + comp, z - g * .1), (x - g * .14, y + comp + 1.1, z + g * .1), cristal(.98, 1.0, v), **kw)
        else:
            m.box(b, nome + "_ponta", (x - g * .4, y + corpo, z - g * .3), (x + g * .18, y + comp, z + g * .3), cristal(corpo / comp, .95, v), **kw)
    F.desencosta(m)
    clipes(m)
    return m


# ================================================================ clipes
def clipes(m):
    T = F.trecho
    pernas = lambda c: c["bone"].endswith(("Leg", "Shin", "Foot"))
    grandes = [("cr_" + c[0], c[2]) for c in CRISTAIS]

    def idle(k):
        a = TAU * k
        s, s2 = S(a), S(a - .8)
        p = {"chest": {"p": [0, .65 * s, 0], "r": [2.2 * s, 0, 0]}, "head": {"r": [-1.4 * s2, 5 * T(k, (.5, 0), (.62, 1), (.78, 1), (.9, 0)), 0]},
             "core": {"s": [1 + .28 * S(2 * a)] * 3}, "fan": {"r": [-1.2 * s2, 0, 0]}}
        for i, (n, ang) in enumerate(grandes):
            e = max(0, S(2 * a - abs(ang) / 30))  # pulso que sobe do meio para as pontas
            p[n] = {"s": [1 + .05 * e, 1 + .035 * e, 1 + .05 * e]}
        for n, sg in (("right", 1), ("left", -1)):
            p[n + "Arm"] = {"r": [1.3 * s2, 0, 0], "p": [sg * .2 * (1 + s), .1 * s, 0]}
            p[n + "Shield"] = {"r": [-1.3 * s2, 0, 0], "p": [0, .25, 0]}
        return p

    def passo(k):
        """um ciclo: dois passos. A perna direita avança em k = 0..0,5; o braço direito vai no sentido contrário."""
        a = TAU * k
        p = {}
        for n, sg, fase in (("right", 1, 0.0), ("left", -1, math.pi)):
            s, c = S(a + fase), C(a + fase)
            coxa = 30 * s
            joelho = -44 * max(0, c) ** 1.3  # dobra só no voo
            p[n + "Leg"] = {"r": [coxa, 0, 0]}
            p[n + "Shin"] = {"r": [joelho, 0, 0]}
            p[n + "Foot"] = {"r": [-coxa - joelho, 0, 0]}
            p[n + "Arm"] = {"r": [-15 * s, 0, sg * 3]}
            p[n + "Forearm"] = {"r": [-5 * s + 4, 0, 0]}
            p[n + "Shield"] = {"r": [13 * s, 0, 0], "p": [0, 1.9 + .5 * max(0, -s), 0]}
        s = S(a)
        p["root"] = {"p": [0, 0, 0]}
        p["body"] = {"r": [-4, 6 * s, 0], "p": [.7 * C(a), 0, 0]}
        p["chest"] = {"r": [-3 - 3 * abs(C(a)), -9 * s, -3.5 * C(a)], "p": [0, -.5 * abs(C(a)) ** 4, 0]}
        p["head"] = {"r": [4 + 2 * abs(C(a)), 4 * s, 2.5 * C(a)]}
        p["fan"] = {"r": [3 * S(2 * a - 1), 0, 2 * C(a)]}
        p["core"] = {"s": [1 + .2 * S(2 * a)] * 3}
        K.ground(m, p, pernas)
        p["root"]["p"] = [0, p["root"]["p"][1], 0]
        return p

    def act(t):
        # .12 arma o escudo direito atrás e alto; .25 bate de chapa à frente; segura até .6; recolhe
        arma = T(t, (0, 0), (.125, 1), (IMPACTO, 0))
        bate = T(t, (.125, 0), (IMPACTO, 1), (.62, 1), (1.12, 0), (DUR["act"], 0))
        treme = S(t * 90) * max(0, 1 - abs(t - .34) / .12)
        solto = T(t, (IMPACTO, 0), (.34, 1), (.55, 0))
        p = {"root": {"p": [0, 0, -2.6 * bate + 1.0 * arma]},
             "body": {"r": [-7 * bate + 2 * arma, 10 * bate - 12 * arma, 0], "p": [0, -1.6 * bate - .7 * arma, 0]},
             "chest": {"r": [-15 * bate + 7 * arma - 2 * solto, 16 * bate - 20 * arma, 0]},
             "head": {"r": [13 * bate - 4 * arma + 1.5 * treme, -20 * bate + 24 * arma, 0]},
             "fan": {"r": [-9 * bate + 6 * arma + 6 * solto + 2 * treme, 0, 0]},
             "rightArm": {"r": [18 * bate - 30 * arma, -6 * bate, 8 * arma]},
             "rightForearm": {"r": [-2 * bate + 34 * arma, 0, 0]},
             "leftArm": {"r": [-26 * bate + 16 * arma, 0, -9 * bate]}, "leftForearm": {"r": [12 * bate, 0, 0]},
             "leftShield": {"r": [20 * bate - 12 * arma, 0, -6 * bate], "p": [0, 2.2 * bate + .5 * arma, 0]},
             "core": {"s": [1 + .7 * solto] * 3}}
        for i, (n, ang) in enumerate(grandes):
            p[n] = {"s": [1 + .12 * solto, 1 + .07 * solto, 1 + .12 * solto]}
        for n, sg in (("right", 1), ("left", -1)):
            coxa = (26 if n == "left" else -18) * bate
            joelho = (-18 if n == "left" else -12) * bate - 16 * arma
            p[n + "Leg"] = {"r": [coxa + 8 * arma, 0, sg * 3 * bate]}
            p[n + "Shin"] = {"r": [joelho, 0, 0]}
            p[n + "Foot"] = {"r": [-coxa - 8 * arma - joelho, 0, -sg * 3 * bate]}
        K.ground(m, p, pernas)
        return p

    # o escudo que bate é colocado direto no mundo: fica de pé, de chapa para a frente, qualquer que seja o braço
    piv = m.bones["rightShield"]["pivot"]

    def act_escudo(t, p, prev):
        arma = T(t, (0, 0), (.125, 1), (IMPACTO, 0))
        bate = T(t, (.125, 0), (IMPACTO, 1), (.62, 1), (1.12, 0), (DUR["act"], 0))
        if arma < 1e-3 and bate < 1e-3:
            return
        treme = S(t * 90) * max(0, 1 - abs(t - .34) / .12)
        alvo = [piv[0] + 1.5 * arma - 8.0 * bate, piv[1] + .2 + 5.0 * arma + .9 * bate + abs(treme) * .6, piv[2] + 3.5 * arma - 15.5 * bate]
        M = K.rot(8 * arma - 9 * bate + 2 * treme, 58 * bate - 8 * arma, 0)
        K.place(m, p, prev, "rightShield", M, alvo)
        low = K.low_of(m, p, lambda c: c["bone"].startswith("rightShield"))
        if low < .2:
            alvo[1] += .2 - low
            K.place(m, p, prev, "rightShield", M, alvo)

    for nome, fn, laco in (("idle", lambda t: idle(t / DUR["idle"]), "loop"), ("move", lambda t: passo(t / DUR["move"]), "loop")):
        dura = DUR[nome]
        m.clips[nome] = (dura, laco, [(t, fn(t), {}) for t in K.times(dura)])

    frames, prev = [], {}
    for t in K.times(DUR["act"]):
        p = act(t)
        act_escudo(t, p, prev)
        frames.append((t, p, {}))
        prev = p
    m.clips["act"] = (DUR["act"], "hold", frames)
    queda(m)


def queda(m):
    """estala e desmonta: cada osso vira um caco solto, cai com peso, quica e fica deitado no chão."""
    ordem = [n for n in m.bones if n not in ("root", "fan")]
    rest = m.world({})
    info = {}
    for n in ordem:
        cs = [c for c in m.cubes if c["bone"] == n]
        pts = [[K.add(K.mv(rest[n][0], q), rest[n][1]) for q in m.corners(c)] for c in cs]
        flat = [q for l in pts for q in l]
        centro = [(min(q[i] for q in flat) + max(q[i] for q in flat)) / 2 for i in range(3)]
        info[n] = (centro, [K.sub(q, centro) for q in flat])

    def final(n):
        """(giro xyz, x, z) do caco no chão."""
        c = info[n][0]
        s = 1 if c[0] > 0 else -1
        h = lambda i: rnd(sum(map(ord, n)), len(n), i)
        lado = "right" if n.startswith("right") else "left"
        sg = 1 if lado == "right" else -1
        if n.startswith("cr_"):
            nome = n[3:]
            _, base, ang, tras, comp, g = next(q for q in CRISTAIS if q[0] == nome)
            # deita: a ponta aponta para onde o cristal saía, abrindo em roda atrás do corpo
            giro = math.radians(ang * 1.25 + (h(1) - .5) * 30)
            dire = [S(giro), 0, C(giro)]
            a, b = math.radians(ang), math.radians(tras)
            eixo = [S(a) * C(b), C(a) * C(b), S(b)]
            R = D.rot_between(eixo, dire)
            raio = 8 + 9 * h(2) + abs(ang) * .03
            return D.to_euler(R), dire[0] * (raio + 3), 5 + dire[2] * raio + (h(3) - .5) * 4
        if n.endswith("Shield"):
            return (0, sg * 40, -sg * 90), sg * 17.5, -3.0 - 2 * h(1)
        if n.endswith("ShieldTop"):
            return (-90, sg * 24, 0), sg * 13.0, -16.0 + 2 * h(1)
        tab = {"body": ((8, 12, 0), 0, 1.0), "chest": ((-82, 14, 8), -1.0, -6.5), "head": ((12, -34, 96), 4.0, -18.0),
               "core": ((0, 30, 0), -2.0, -13.0)}
        if n in tab:
            return tab[n]
        por = {"Arm": ((-20, 0, -sg * 84), 10.0, 1.0), "Forearm": ((88, sg * 35, 0), 8.0, -10.0),
               "Leg": ((-88, sg * 20, 0), 6.0, 5.0), "Shin": ((0, sg * 25, -sg * 90), 9.0, 2.0), "Foot": ((0, sg * 24, 0), 7.5, -3.0)}
        r, x, z = por[n[len(lado):]]
        return r, sg * x, z

    alvo = {}
    for n in ordem:
        giro, x, z = final(n)
        M = K.rot(*giro)
        low = min(K.mv(M, q)[1] for q in info[n][1])
        alvo[n] = (giro, [x, -low, z])

    frames, prev = [], {}
    dura = DUR["queda"]
    for t in K.times(dura):
        p = {}
        estala = max(0, 1 - abs(t - .08) / .09)
        for i, n in enumerate(ordem):
            giro, fim = alvo[n]
            centro = info[n][0]
            h = rnd(sum(map(ord, n)), 5)
            ini = .10 + .10 * h + (.08 if n in ("body", "chest") else 0)
            fimt = min(.72, ini + .30 + centro[1] * .0055)
            k = max(0.0, min(1.0, (t - ini) / (fimt - ini)))
            quica = math.sin(math.pi * max(0.0, min(1.0, (t - fimt) / .13))) * (1.6 if n.startswith("cr_") else 1.0)
            r = [a * F.suave(k) for a in giro]
            M = K.rot(*r)
            sai = 1 - (1 - k) ** 1.8
            pos = [centro[0] + (fim[0] - centro[0]) * sai, centro[1] + (fim[1] - centro[1]) * k * k + quica,
                   centro[2] + (fim[2] - centro[2]) * sai]
            treme = S(t * 130 + i * 2.1) * estala * .45
            abre = estala * .06
            pos = [pos[0] + treme + centro[0] * abre, pos[1] + quica * 0, pos[2] - treme * .5]
            low = min(K.mv(M, q)[1] for q in info[n][1])
            pos[1] = max(pos[1], -low)
            piv = K.add(rest[n][1], K.mv(rest[n][0], m.bones[n]["pivot"]))
            P = K.add(pos, K.mv(M, K.sub(piv, centro)))
            K.place(m, p, prev, n, M, P)
        frames.append((t, p, {}))
        prev = p
    m.clips["queda"] = (dura, "hold", frames)


def montado():
    K.SIZE = D.SIZE = 256
    D.PPU = 1.85
    return golem()


def medidas(m):
    for nome, (dura, laco, frames) in m.clips.items():
        low = min(K.low_of(m, p, lambda c: True) for _, p, _ in frames)
        giro, onde = 0, ""
        for (_, a, _), (t, b, _) in zip(frames, frames[1:]):
            for bone in m.bones:
                g = K.angle(K.rot(*a.get(bone, {}).get("r", (0, 0, 0))), K.rot(*b.get(bone, {}).get("r", (0, 0, 0))))
                if g > giro:
                    giro, onde = g, f"{bone}@{t}"
        fim = frames[-1][1]
        alto = max(sum(m.world(fim)[c["bone"]][0][1][k] * q[k] for k in range(3)) + m.world(fim)[c["bone"]][1][1] for c in m.cubes for q in m.corners(c))
        print(f"  {nome}: {dura}s, chão mín {low:.2f}, topo no fim {alto:.1f}, maior giro/quadro {giro:.0f} {onde}")


if __name__ == "__main__":
    modelo = montado()
    K.write(modelo, CLIPES)
    medidas(modelo)
