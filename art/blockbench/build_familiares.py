#!/usr/bin/env python3
"""Familiares (magia/familiares.ts) e servo de ossos, dos concepts docs/concept/familiares/. Frente = -Z, direita = +X.

Clipes: idle e move (laços), act e queda (seguram). O controlador toca um de cada vez, então cada clipe anima tudo o
que é vivo (juba, raízes, anel, chama). Rodar: (ulimit -S -v 2500000; timeout 120 /usr/bin/python3 art/blockbench/build_familiares.py)
"""
import math
import sys

sys.dont_write_bytecode = True
import bandidos_kit as K
from build_dis_desbotados import FACES, hexc, mott, rnd, tone

TAU = 2 * math.pi
S, C = math.sin, math.cos
CLIPES = ("idle", "move", "act", "queda")


# ================================================================ pintura
def luz(a, b=None, seed=0):
    """aceso: cor `a` com manchas `b` de 2 px; topo mais claro."""
    a, b = hexc(a), hexc(b or a)

    def p(f, u, v, W, H):
        return (b if f == "up" or rnd(u // 2, v // 2, seed, FACES.index(f)) < .25 else a, True)
    return p


def coluna(f, u, W):
    """coluna de 2 px igual nas duas faces opostas de uma placa fina (o recorte não desencontra)."""
    eixo = 0 if f in ("north", "south") else 1
    return eixo, (u if f in ("north", "east") else W - 1 - u) // 2


def trapo(base, seed=0, fundo=8):
    """barra esfarrapada: dentes de 2 px de altura variada, recortados embaixo."""
    def p(f, u, v, W, H):
        if f == "down":
            return None
        if f == "up":
            return base(f, u, v, W, H)
        eixo, col = coluna(f, u, W)
        d = int(rnd(col, eixo, seed, 3) * (min(fundo, H - 2) + 1))
        if v >= H - d:
            return None
        c = base(f, u, v, W, H)
        if v >= H - d - 2 and len(c) == 3:
            c = tone(c, -.22)
        return c
    return p


def mechas(h, seed=0):
    """pelo comprido: faixas verticais de 2 px em três tons."""
    c = hexc(h)

    def p(f, u, v, W, H):
        if f == "up":
            return tone(c, (.12, .05, .18)[int(rnd(u // 2, v // 2, seed, 1) * 3)])
        eixo, col = coluna(f, u, W) if f != "down" else (0, u // 2)
        k = (.06, -.1, 0, .11, -.16, .02)[(col + seed + eixo * 2) % 6]
        if rnd(col, v // 4, seed) < .16:
            k -= .1
        return tone(c, k - (.3 if f == "down" else 0))
    return p


def estrelas(base, seed=0, quantas=.095):
    """céu dentro do pano: pontos de 1 unidade acesos, alguns em cruz."""
    def p(f, u, v, W, H):
        c = base(f, u, v, W, H)
        if c is None or f == "down":
            return c
        x, y, i = u // 2, v // 2, FACES.index(f)
        r = rnd(x, y, seed, i, 11)
        # a maioria é um ponto de meio px de jogo; poucas são cheias
        if r < quantas:
            return (hexc(("ffffff", "bfe6ff", "fff2c9", "8fc8ff")[int(rnd(x, y, seed, i) * 4)]), True)
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            if rnd(x + dx, y + dy, seed, i, 11) < quantas * .2 and (u % 2 == (dx < 0) if dx else v % 2 == (dy < 0)):
                return (hexc("6f8fe0"), True)
        return c
    return p


def patina(h="a9663f", verde="4f8f74", seed=0, quanto=.3):
    """cobre velho: placa com borda clara e manchas verdes."""
    base, g = hexc(h), hexc(verde)

    def p(f, u, v, W, H):
        r = rnd(u // 2, v // 2, seed, FACES.index(f))
        c = g if r < quanto else base
        c = tone(c, (-.1, .0, .07, -.04)[int(rnd(u // 2, v // 2, seed + 5) * 4)])
        if f == "up":
            return tone(c, .14)
        if f == "down" or H > 2 and v == H - 1 or W > 3 and u in (0, W - 1):
            return tone(c, -.34)
        if H > 3 and v == 0:
            return tone(base, .18)
        return c
    return p


def nervuras(h, seed=0, quanto=.3, verde="4f8f74"):
    """cobre em gomos verticais, com o azinhavre escorrendo nos vãos."""
    base, g = hexc(h), hexc(verde)

    def p(f, u, v, W, H):
        col = (u + 1) // 2
        c = g if col % 2 and rnd(col, v // 4, seed, FACES.index(f)) < quanto * 2 else base
        c = tone(c, .1 if col % 2 == 0 else -.14)
        if f == "up":
            return tone(c, .14)
        if f == "down" or H > 2 and v == H - 1:
            return tone(c, -.34)
        return tone(base, .2) if H > 3 and v == 0 else c
    return p


def pontas(base, ponta, de=.55):
    """penas: o trecho final (para +Z) numa segunda cor."""
    def p(f, u, v, W, H):
        if f in ("east", "west"):
            k = u / max(1, W - 1) if f == "west" else 1 - u / max(1, W - 1)
        elif f in ("up", "down"):
            k = v / max(1, H - 1) if f == "up" else 1 - v / max(1, H - 1)
        else:
            k = 1 if f == "south" else 0
        dente = ((v // 2) % 2) * .12
        return (ponta if k > de + dente else base)(f, u, v, W, H)
    return p


# ================================================================ clipes
def clipe(m, nome, dura, laco, fn):
    m.clips[nome] = (dura, laco, [(t, fn(t / dura), {}) for t in K.times(dura)])


def suave(k):
    k = max(0.0, min(1.0, k))
    return k * k * (3 - 2 * k)


def trecho(k, *pts):
    """pts = (k, valor)...; interpola suave entre os pontos."""
    if k <= pts[0][0]:
        return pts[0][1]
    for (a, x), (b, y) in zip(pts, pts[1:]):
        if k <= b:
            return x + (y - x) * suave((k - a) / (b - a))
    return pts[-1][1]


def encolhe(m, e):
    """escala o modelo inteiro (e os deslocamentos dos clipes) em torno da origem."""
    for b in m.bones.values():
        b["pivot"] = [round(v * e, 3) for v in b["pivot"]]
    for c in m.cubes:
        for k in ("frm", "to", "pivot"):
            if c[k]:
                c[k] = [round(v * e, 3) for v in c[k]]
    for _, _, frames in m.clips.values():
        for _, pose, _ in frames:
            for a in pose.values():
                if "p" in a:
                    a["p"] = [v * e for v in a["p"]]
    return m


# ================================================================ Cria da Penumbra (juba-manto com estrelas)
def lobo():
    m = K.Rig("fam_lobo")
    m.bone("root", None, (0, 0, 0))
    m.bone("body", "root", (0, 8, 1))
    m.bone("head", "body", (0, 12, -4.5))
    m.bone("tail", "body", (0, 10.5, 7))
    perna, pata = mott("1d1833", 1, 3), mott("2b2346", 1, 4)
    pernas = {"legFR": (2.7, -3.4), "legFL": (-2.7, -3.4), "legBR": (2.5, 5.2), "legBL": (-2.5, 5.2)}
    for n, (x, z) in pernas.items():
        m.bone(n, "root", (x, 8, z))
        m.box(n, n + "_perna", (x - 1.1, 1.4, z - 1.1), (x + 1.1, 8.4, z + 1.1), perna)
        m.box(n, n + "_pata", (x - 1.45, 0, z - 2.1), (x + 1.45, 1.7, z + 1.35), pata)

    noite, escuro = mechas("39306c", 1), mechas("26204c", 2)
    ceu, ceu2 = estrelas(noite, 3), estrelas(escuro, 9, .07)
    m.box("body", "tronco", (-3.6, 5.4, -4.2), (3.6, 11.2, 7.2), escuro)
    m.box("body", "cupim", (-4.5, 10.6, -5.2), (4.5, 14.2, .6), ceu)
    m.box("body", "dorso", (-3.9, 10.2, 1.2), (3.9, 11.7, 7.5), ceu2)
    m.box("body", "cupim_topo", (-3.1, 14.0, -4.6), (3.1, 15.6, -1.0), noite)
    m.box("body", "cupim_degrau", (-1.9, 15.45, -3.8), (1.9, 16.2, -1.8), ceu)
    m.box("body", "dorso_degrau", (-2.6, 11.55, 2.0), (2.6, 12.4, 5.4), noite)
    # cortinas de cada lado: (x interno, x externo, y de baixo, y de cima, z0, z1, pintura)
    panos = []
    for lado, s in (("d", 1), ("e", -1)):
        for i, (a, b, y0, y1, z0, z1, pint) in enumerate((
                (4.35, 5.25, 3.9, 13.8, -5.0, -1.6, ceu), (4.55, 5.55, 5.2, 12.6, -2.0, 1.4, ceu),
                (3.95, 4.75, 4.5, 11.5, 1.0, 4.4, ceu2), (3.65, 4.4, 5.8, 11.0, 4.0, 7.7, ceu))):
            n = f"juba_{lado}{i}"
            m.bone(n, "body", (s * a, y1, (z0 + z1) / 2))
            x0, x1 = sorted((s * a, s * b))
            m.box(n, n + "_pano", (x0, y0, z0), (x1, y1, z1), trapo(pint, 20 + i + (s < 0) * 7, 9))
            panos.append((n, s, i))
    m.bone("juba_tras", "body", (0, 12, 7.6))
    m.box("juba_tras", "juba_tras_pano", (-3.5, 6.0, 7.25), (3.5, 11.5, 8.05), trapo(ceu2, 41, 7))
    m.bone("juba_peito", "body", (0, 11, -5.8))
    m.box("juba_peito", "peito_pano", (-3.7, 4.0, -6.3), (3.7, 11.2, -5.35), trapo(ceu, 43, 8))

    m.box("head", "cranio", (-3.3, 10.7, -10.2), (3.3, 16.7, -4.6), escuro)
    m.box("head", "capuz", (-3.75, 16.4, -10.7), (3.75, 17.7, -4.2), ceu)
    m.box("head", "capuz_topo", (-2.5, 17.5, -9.8), (2.5, 18.5, -5.0), noite)
    m.box("head", "capuz_alto", (-1.6, 18.35, -8.9), (1.6, 19.2, -5.6), ceu)
    m.box("head", "franja", (-3.45, 12.7, -11.0), (3.45, 16.55, -10.25), trapo(noite, 51, 5))
    cinza = mott("3a3348", 1, 6)
    m.box("head", "focinho", (-1.75, 10.4, -12.7), (1.75, 13.0, -10.1), cinza)
    m.box("head", "queixo", (-1.3, 9.4, -11.9), (1.3, 10.6, -9.9), mott("221d30", 1, 7))
    m.box("head", "nariz", (-.95, 12.0, -13.3), (.95, 13.25, -12.5), mott("0b0912", .6, 8))
    for lado, s in (("d", 1), ("e", -1)):
        m.box("head", "olho_" + lado, (s * 1.85 - .55, 13.35, -10.55), (s * 1.85 + .55, 14.25, -10.05), luz("cfe4ff", "ffffff"))
        n = "mecha_" + lado
        m.bone(n, "head", (s * 3.8, 16.7, -7.4))
        x0, x1 = sorted((s * 3.4, s * 4.4))
        m.box(n, n + "_pano", (x0, 7.5, -10.45), (x1, 16.55, -6.2), trapo(ceu, 60 + (s < 0), 9))
        n = "orelha_" + lado
        m.bone(n, "head", (s * 3.3, 17.3, -6.4))
        orelha = mott("272233", 1, 9)
        m.box(n, n + "_base", (s * 3.5 - 1.0, 16.8, -7.2), (s * 3.5 + 1.0, 18.6, -5.5), orelha)
        m.box(n, n + "_ponta", (s * 4.1 - .7, 18.4, -7.0), (s * 4.1 + .7, 19.6, -5.7), orelha)
    m.box("tail", "rabo", (-1.3, 9.0, 7.0), (1.3, 11.4, 11.6), escuro)
    m.box("tail", "rabo_ponta", (-.9, 9.7, 11.4), (.9, 11.0, 14.6), noite)
    m.box("tail", "rabo_pano", (-.55, 6.4, 7.9), (.55, 9.15, 12.8), trapo(noite, 70, 4))

    def pano(p, a, amp, vento=0.0, abre=0.0):
        """juba ondulando: onda que corre da frente para trás; `vento` joga para trás, `abre` eriça."""
        for n, s, i in panos:
            w = S(a - i * 1.15 + (s < 0) * .7)
            p[n] = {"r": [vento + amp * .6 * S(a - i * 1.15 + 1.6), 0, s * (abre + amp * w + amp)]}
        p["juba_tras"] = {"r": [-(vento * 1.2 + abre) - amp * (S(a - 4) + 1), 0, 0]}
        p["juba_peito"] = {"r": [-vento * .8 + amp * .7 * S(a + 1), 0, 0]}
        for lado, s in (("d", 1), ("e", -1)):
            p["mecha_" + lado] = {"r": [vento * .7, 0, s * (abre * .8 + amp * .8 * (S(a + 2 + s) + 1))]}
        return p

    def idle(k):
        a = TAU * k
        orelha = trecho(k, (.55, 0), (.6, 1), (.66, 0))
        p = {"body": {"p": [0, .2 * S(a), 0]}, "head": {"r": [3 * S(a) - 2, 9 * S(a + 1), 0]},
             "tail": {"r": [6, 12 * S(2 * a), 0]}, "orelha_d": {"r": [0, 0, 18 * orelha]}}
        return pano(p, a * 2, 2.6)

    def move(k):
        a = TAU * k
        p = {n: {"r": [30 * S(a + (0 if n in ("legFR", "legBL") else math.pi)), 0, 0]} for n in pernas}
        p["body"] = {"p": [0, .55 * abs(S(a)), 0], "r": [2.5 * S(2 * a), 0, 1.5 * S(a)]}
        p["tail"] = {"r": [20 + 6 * S(2 * a), 9 * S(a), 0]}
        p["head"] = {"r": [-4 * S(2 * a), 0, 0]}
        p["orelha_d"] = p["orelha_e"] = {"r": [-10, 0, 0]}
        return pano(p, a * 2, 5.0, vento=12)

    def act(k):
        e = trecho(k, (0, 0), (.22, -.35), (.45, 1), (.62, 1), (1, 0))
        bote = max(0, e)
        p = {"root": {"p": [0, 2.2 * bote - 1.0 * max(0, -e), -3.4 * e]},
             "body": {"r": [-13 * e, 0, 0]}, "head": {"r": [trecho(k, (0, 0), (.3, 26), (.48, -22), (.7, -4), (1, 0)), 0, 0]},
             "legFR": {"r": [55 * bote, 0, 6 * bote]}, "legFL": {"r": [55 * bote, 0, -6 * bote]},
             "legBR": {"r": [-32 * bote, 0, 0]}, "legBL": {"r": [-32 * bote, 0, 0]}, "tail": {"r": [34 * bote, 0, 0]}}
        return pano(p, TAU * k, 2.0, vento=18 * bote, abre=16 * bote)

    def queda(k):
        e = suave(k / .7)
        quica = trecho(k, (.62, 0), (.75, 1), (.9, 0))
        p = {"root": {"r": [0, 0, 82 * e], "p": [2.0 * e, 4.9 * e + 1.2 * quica + 2.0 * S(math.pi * min(1, k / .5)), 0]},
             "head": {"r": [-18 * e, 0, -16 * e]}, "tail": {"r": [-20 * e, 0, 0]},
             "orelha_d": {"r": [0, 0, -30 * e]}, "orelha_e": {"r": [0, 0, 30 * e]}}
        for i, n in enumerate(pernas):
            p[n] = {"r": [(26, 14, -22, -10)[i] * e, 0, 0]}
        return pano(p, 0, 0, abre=8 * S(math.pi * min(1, k / .9)))

    clipe(m, "idle", 3.0, "loop", idle)
    clipe(m, "move", .5, "loop", move)
    clipe(m, "act", .5, "hold", act)
    clipe(m, "queda", .875, "hold", queda)
    return encolhe(m, .84)


# ================================================================ Lume do Orvalho (gota numa flor de pétalas quadradas)
def lume():
    m = K.Rig("fam_lume")
    m.bone("root", None, (0, 0, 0))
    m.bone("body", "root", (0, 14.9, 0))
    CY = 14.9
    fundo, verso = mott("1f3f46", 1.2, 1), mott("2f5a61", 1.2, 2)
    m.box("body", "calice", (-2.7, CY - 2.7, .15), (2.7, CY + 2.7, 1.55), fundo)
    m.box("body", "calice_tras", (-1.5, CY - 1.5, 1.4), (1.5, CY + 1.5, 2.5), verso)
    creme, ouro = hexc("efeedd"), hexc("d8b661")

    def petala(seed, branca=False):
        def p(f, u, v, W, H):
            if f != "north":
                return (verso if f == "south" else fundo)(f, u, v, W, H)
            borda = min(u, W - 1 - u)
            lado = v < H * .6
            if v < 1 or borda < 1 and lado:
                return hexc("2c525a")
            d = min(v, borda if lado else 99)
            if d < 3 or branca and v < 7:
                return tone(creme, -.05 * (rnd(u // 2, v // 2, seed) < .3))
            if d < 4:
                return tone(ouro, -.1 * (rnd(u // 2, v // 2, seed) < .4))
            r = rnd(u // 3, v // 3, seed, 4)
            return hexc("376169" if r < .3 else "1f3a42" if r < .75 else "4a767c")
        return p

    petalas = []
    for i in range(8):
        ang, diag = i * 45, i % 2
        n = f"petala{i}"
        m.bone(n, "body", (-S(math.radians(ang)) * 2.0, CY + C(math.radians(ang)) * 2.0, .2))
        larg, alt = (3.2, 5.9) if diag else (4.1, 6.3)
        z = .15 if diag else -.45
        base = dict(rot=[-24, 0, ang], pivot=[0, CY, .2])
        m.box(n, n + "_folha", (-larg / 2, CY + 1.6, z), (larg / 2, CY + alt, z + .7), petala(30 + i, i == 0), **base)
        m.cubes[-1]["ppu"] = 4
        labio = mott("c9a957" if diag else "e9e6d2", .7, 40 + i)
        m.box(n, n + "_labio", (-larg / 2 + .65, CY + alt - .45, z - .75 + .1 * diag), (larg / 2 - .65, CY + alt - .15, z + .35), labio, **base)
        petalas.append((n, ang))

    m.bone("gota", "body", (0, CY - 1, -1.8))
    branco, menta = hexc("f4fff8"), hexc("9ce8d6")

    def agua(tom):
        def p(f, u, v, W, H):
            if tom >= 3:
                c = menta
            elif f == "down" or tom == 0:
                c = hexc("8fdccb")
            else:
                meio = abs(u - (W - 1) / 2) < W * .3
                c = branco if f == "up" or meio and tom < 3 else hexc("bdf0e0")
            return (tone(c, -.07) if rnd(u // 2, v // 2, tom, FACES.index(f)) > .8 else c, True)
        return p
    for j, (y0, y1, w) in enumerate(((-3.0, -2.3, 2.2), (-2.35, -.3, 3.7), (-.35, .8, 3.0), (.75, 1.8, 2.1), (1.75, 2.85, 1.25), (2.8, 3.9, .6))):
        m.box("gota", f"gota{j}", (-w / 2, CY + y0, -2.4 - w / 2), (w / 2, CY + y1, -2.4 + w / 2), agua(j))

    raiz = mott("1f3b40", 1.3, 50)
    m.box("body", "umbigo", (-1.5, CY - 6.4, -.7), (1.5, CY - 5.0, 1.2), mott("d9c47e", .8, 51))
    raizes = []
    # (x, z, comprimento de cima, de baixo, desvio do joelho, desvio da ponta)
    dados = ((-1.9, .1, 3.2, 2.6, -.9, -.5), (-.9, -.5, 3.6, 4.0, .3, -.8), (.1, .5, 2.8, 3.0, -.5, .2),
             (.9, -.4, 4.0, 4.4, -.2, -1.0), (1.8, .2, 3.0, 2.4, .8, .5), (.4, 1.0, 3.4, 3.3, .9, .9))
    for i, (x, z, a, b, dx, dp) in enumerate(dados):
        n = f"raiz{i}"
        y = CY - 5.6
        m.bone(n, "body", (x, y, z))
        m.seg(n, n + "_a", (x, y, z), (x + dx, y - a, z), .5 + .02 * i, .48 + .03 * i, raiz, ext=.25)
        m.bone(n + "b", n, (x + dx, y - a, z))
        fim = (x + dx + dp, y - a - b, z)
        m.seg(n + "b", n + "_b", (x + dx, y - a, z), fim, .38 + .02 * i, .4 + .02 * i, raiz, ext=.2)
        conta = luz("7fe6d2", "d8fff4", i) if i % 3 else luz("f2df8a", "fff6c8", i)
        m.box(n + "b", n + "_conta", (fim[0] - .42, fim[1] - .75, fim[2] - .42), (fim[0] + .42, fim[1] + .09, fim[2] + .42), conta)
        raizes.append((n, i))

    def vivo(p, a, amp, atras=0.0, abre=0.0, brilho=0.0):
        for n, i in raizes:
            p[n] = {"r": [-atras + amp * S(a + i * 1.3), 0, amp * .8 * C(a + i * 1.7)]}
            p[n + "b"] = {"r": [-atras * .6 + amp * 1.6 * S(a + i * 1.3 - 1.4), 0, amp * C(a + i * 1.7 - 1.4)]}
        for n, ang in petalas:
            giro = abre + 3 * S(a + math.radians(ang) * 2)
            # abrir = deitar a pétala para trás em torno da tangente dela
            p[n] = {"r": [giro * C(math.radians(ang)), 0, giro * S(math.radians(ang))]}
        esc = 1 + .05 * S(2 * a) + brilho
        p["gota"] = {"s": [esc, esc + .02 * S(a), esc], "p": [0, .25 * S(a + 1), 0]}
        return p

    def idle(k):
        a = TAU * k
        return vivo({"body": {"p": [0, .9 * S(a), 0], "r": [0, 0, 3 * S(a + 1.5)]}}, a, 6)

    def move(k):
        a = TAU * k
        return vivo({"body": {"p": [0, .4 * S(2 * a), 0], "r": [-14, 0, 4 * S(a)]}}, a, 5, atras=24, abre=8)

    def act(k):
        e = trecho(k, (0, 0), (.2, -.5), (.45, 1), (.65, 1), (1, 0))
        esc = 1 + .1 * max(0, e)
        return vivo({"body": {"p": [0, 2.0 * e, 0], "s": [esc] * 3}}, TAU * k, 8, abre=-20 * e if e < 0 else 16 * e, brilho=.3 * max(0, e))

    def queda(k):
        e = suave(k / .8)
        p = vivo({"root": {"p": [0, -13 * e * e, 0], "r": [0, 0, 28 * e]}, "body": {"r": [35 * e, 0, 0]}}, 0, 0, atras=-30 * e, abre=-9 * e)
        v = trecho(k, (0, 1), (.3, 1.15), (.9, .25))
        p["gota"] = {"s": [v] * 3, "p": [0, -1.2 * e, 0]}
        return p

    clipe(m, "idle", 2.5, "loop", idle)
    clipe(m, "move", 1.0, "loop", move)
    clipe(m, "act", .75, "hold", act)
    clipe(m, "queda", .875, "hold", queda)
    return encolhe(m, .82)


# ================================================================ Pequeno Vigia (cobre, pedra, escudo-porta, ametista)
def vigia():
    m = K.Rig("fam_vigia")
    O = -2.2  # o cavaleiro fica ao lado, para o escudo não desequilibrar o conjunto
    m.bone("root", None, (0, 0, 0))
    m.bone("body", "root", (O, 5.5, 0))
    m.bone("head", "body", (O, 10.4, 0))
    m.bone("armR", "body", (O + 4.2, 10, 0))
    m.bone("armL", "body", (O - 4.2, 10, 0))
    m.bone("escudo", "root", (O + 7.8, 0, -3.6))
    pedra, pedra2, junta = mott("40464f", 1.3, 1), mott("333841", 1.3, 2), mott("23262e", 1, 3)
    cobre, cobre2 = nervuras("b0704a", 4), patina("8f5234", "3f7d68", 8, .3)
    for lado, s in (("right", 1), ("left", -1)):
        n = lado + "Leg"
        x = O + s * 2.0
        m.bone(n, "root", (x, 5.6, 0))
        m.box(n, n + "_coxa", (x - 1.0, 3.6, -1.0), (x + 1.0, 5.9, 1.0), junta)
        m.box(n, n + "_joelho", (x - 1.4, 2.4, -1.55), (x + 1.4, 4.1, 1.35), pedra)
        m.box(n, n + "_canela", (x - .9, 1.2, -.9), (x + .9, 2.55, .9), junta)
        m.box(n, n + "_pe", (x - 1.55, 0, -2.6), (x + 1.55, 1.45, 1.5), pedra2)

    violeta = luz("8a45d8", "b27cff", 3)

    def peito(f, u, v, W, H):
        if f == "north" and abs(u - (W - 1) / 2) < 3.5 - v * .45:
            return (hexc("6a2fb0"), True)
        return pedra(f, u, v, W, H)
    m.box("body", "quadril", (O - 3.0, 5.2, -2.1), (O + 3.0, 6.7, 2.1), pedra)
    m.box("body", "tanga", (O - 1.5, 4.0, -2.4), (O + 1.5, 5.4, -1.6), pedra2)
    m.box("body", "cintura", (O - 2.4, 6.5, -1.7), (O + 2.4, 7.4, 1.7), peito)
    m.box("body", "tronco", (O - 3.6, 7.2, -2.3), (O + 3.6, 10.6, 2.4), pedra2)
    for s in (1, -1):
        m.box("body", f"placa{s}", (O + s * 2.45 - 1.25, 7.5, -3.0), (O + s * 2.45 + 1.25, 10.3, -2.15), pedra)
    roxo = luz("9a4fe8", "c58cff", 5)
    m.box("body", "ametista", (O - .55, 6.6, -3.2), (O + .55, 7.6, -2.3), roxo)
    m.box("body", "ametista_meio", (O - 1.3, 7.42, -3.35), (O + 1.3, 8.75, -2.4), violeta)
    m.box("body", "ametista_alto", (O - .85, 8.65, -3.25), (O + .85, 9.55, -2.22), roxo)
    m.box("body", "ametista_ponta", (O - .1, 9.45, -3.15), (O + .75, 10.45, -2.45), luz("d9b0ff", "f0e2ff", 6))
    m.box("body", "gorjal", (O - 3.0, 10.4, -2.6), (O + 3.0, 11.0, 2.6), junta)
    preto = hexc("0b090d")

    def oco(f, u, v, W, H):
        return preto if f == "north" else cobre2(f, u, v, W, H)
    m.box("head", "cara", (O - 3.0, 10.8, -3.0), (O + 3.0, 14.0, 2.8), oco)
    for s in (1, -1):
        m.box("head", f"bochecha{s}", (O + s * 2.15 - 1.15, 10.6, -3.75), (O + s * 2.15 + 1.15, 13.0, -2.7), cobre)
        m.box("head", f"bochecha_fio{s}", (O + s * .95 - .3, 10.75, -4.0), (O + s * .95 + .3, 12.85, -3.6), patina("bf7a4c", "4f8f74", 11, .1))
        m.box("head", f"tempora{s}", (O + s * 3.25 - .45, 11.0, -2.6), (O + s * 3.25 + .45, 14.1, 2.6), cobre2)
        m.box("head", f"olho{s}", (O + s * 1.15 - .45, 13.2, -3.2), (O + s * 1.15 + .45, 13.65, -2.9), luz("a86cff", "e3ccff"))
    m.box("head", "testa", (O - 3.6, 13.9, -3.95), (O + 3.6, 15.1, 3.2), cobre)
    m.box("head", "coroa", (O - 3.1, 14.9, -3.4), (O + 3.1, 16.3, 2.9), nervuras("a9663f", 12, .5))
    m.box("head", "coroa_topo", (O - 2.2, 16.15, -2.7), (O + 2.2, 17.2, 2.3), cobre)
    m.box("head", "crista", (O - .65, 15.6, -3.65), (O + .65, 17.75, 2.6), patina("bf7a4c", "4f8f74", 13, .2))

    # braço livre: ombreira grande e manopla de cobre
    m.box("armL", "ombreira", (O - 7.0, 9.2, -2.2), (O - 3.75, 11.6, 2.2), cobre)
    m.box("armL", "ombreira_topo", (O - 6.4, 11.4, -1.7), (O - 3.9, 12.6, 1.7), nervuras("a9663f", 14))
    m.box("armL", "ombreira_aba", (O - 7.25, 8.8, -2.4), (O - 3.9, 9.45, 2.4), cobre2)
    m.box("armL", "braco_e", (O - 6.0, 6.8, -1.0), (O - 4.1, 9.3, 1.0), peito)
    m.box("armL", "manopla", (O - 6.7, 3.9, -1.6), (O - 3.95, 7.1, 1.6), cobre)
    m.box("armL", "manopla_aro", (O - 6.95, 6.5, -1.85), (O - 3.75, 7.35, 1.85), cobre2)
    m.box("armL", "punho_e", (O - 6.3, 2.4, -1.3), (O - 4.3, 4.1, 1.2), pedra2)
    # braço do escudo
    m.box("armR", "ombreira_d", (O + 3.75, 9.3, -1.9), (O + 6.0, 11.4, 1.9), cobre)
    m.box("armR", "braco_d", (O + 4.1, 6.8, -1.1), (O + 5.6, 9.4, .9), pedra2)
    m.box("armR", "punho_d", (O + 3.95, 5.6, -2.7), (O + 6.0, 7.2, .5), pedra)

    # escudo em forma de porta, com topo em arco
    def laje(f, u, v, W, H):
        c = mott("49525c", .8, 21)(f, u, v, W, H)
        return tone(c, -.3) if rnd(u // 3, v // 2, 22) < .07 else c
    aro = patina("b26c42", "4f8f74", 23, .14)
    a, b = O + 4.9, O + 12.9  # bordas do escudo
    mid = (a + b) / 2
    m.box("escudo", "porta", (a + .6, .5, -4.55), (b - .6, 13.6, -3.55), laje)
    m.box("escudo", "porta_alto", (a + 1.9, 13.4, -4.45), (b - 1.9, 15.3, -3.65), laje)
    for n, x in (("esq", a), ("dir", b - 1.0)):
        m.box("escudo", "batente_" + n, (x, 0, -4.9), (x + 1.0, 13.2, -3.35), aro)
    m.box("escudo", "soleira", (a + .9, .1, -4.78), (b - .9, 1.0, -3.45), aro)
    for n, x0, x1 in (("esq", a + .45, a + 2.0), ("dir", b - 2.0, b - .45)):
        m.box("escudo", "arco_" + n, (x0, 12.9, -5.0), (x1, 14.6, -3.25), aro)
    for n, x0, x1 in (("esq", a + 1.55, a + 3.0), ("dir", b - 3.0, b - 1.55)):
        m.box("escudo", "arco2_" + n, (x0, 14.35, -4.85), (x1, 15.7, -3.4), aro)
    m.box("escudo", "arco_chave", (a + 2.75, 15.1, -4.75), (b - 2.75, 16.2, -3.5), aro)
    ferro = mott("2e343d", 1, 24)
    m.box("escudo", "montante", (mid - .3, .9, -4.66), (mid + .3, 15.2, -4.36), ferro)
    m.box("escudo", "travessa", (a + .9, 4.4, -4.74), (b - .9, 5.0, -4.48), ferro)

    def idle(k):
        t = TAU * k * 2
        olha = trecho(k, (0, 0), (.15, 0), (.3, -26), (.45, -26), (.6, 12), (.75, 12), (.9, 0))
        return {"body": {"p": [0, .22 * S(t), 0]}, "head": {"r": [2 * S(t), olha, 0]},
                "armL": {"r": [3 * S(t), 0, -3 - 2 * S(t)]}, "armR": {"r": [2 * S(t), 0, 0]}}

    def move(k):
        s = S(TAU * k)
        # o escudo é pesado: vai um pouco levantado e balançando
        return {"rightLeg": {"r": [30 * s, 0, 0]}, "leftLeg": {"r": [-30 * s, 0, 0]},
                "armL": {"r": [28 * s, 0, -5]}, "armR": {"r": [-6 * s, 0, 0]},
                "body": {"p": [0, .45 * abs(s), 0], "r": [-4, 0, 3.5 * s]}, "head": {"r": [3, 0, -2.5 * s]},
                "escudo": {"p": [0, 1.1 + .35 * abs(C(TAU * k)), 0], "r": [3, 0, -3 * s]}}

    def act(k):
        # ergue o escudo, bate no chão (em ~0,22 s), treme e finca
        sobe = trecho(k, (0, 0), (.3, 4.6), (.45, 0))
        frente = trecho(k, (0, 0), (.3, -1.0), (.46, -2.2), (.85, -1.6), (1, -1.4))
        treme = S(k * 70) * max(0, 1 - abs(k - .55) / .12) * .35
        agacha = trecho(k, (0, 0), (.3, .5), (.48, -1.2), (.7, -.8), (1, -.7))
        return {"escudo": {"p": [-1.2 * suave(k / .4), sobe + abs(treme), frente],
                           "r": [trecho(k, (0, 0), (.3, 14), (.46, -4), (.6, 0), (1, 0)), 0, trecho(k, (0, 0), (.3, 5), (.45, 0))]},
                "armR": {"r": [trecho(k, (0, 0), (.3, 52), (.46, 16), (1, 12)), 0, 0]},
                "armL": {"r": [trecho(k, (0, 0), (.3, -18), (.5, 34), (1, 26)), 0, -10]},
                "body": {"p": [0, agacha, frente * .45], "r": [trecho(k, (0, 0), (.3, 7), (.48, -10), (1, -7)), 0, 0]},
                "head": {"r": [trecho(k, (0, 0), (.3, -6), (.5, 9), (1, 6)), 0, 0]},
                "rightLeg": {"r": [16 * suave(k / .45), 0, 0]}, "leftLeg": {"r": [-16 * suave(k / .45), 0, 0]}}

    def queda(k):
        e = suave(k / .55)
        tomba = suave((k - .35) / .45)
        quica = trecho(k, (.8, 0), (.9, 1), (1, 0))
        return {"body": {"p": [0, -2.3 * e, .5 * e], "r": [-16 * e, 0, 6 * e]},
                "head": {"r": [-30 * tomba, 14 * tomba, 10 * tomba]},
                "armL": {"r": [20 * e, 0, -26 * e]}, "armR": {"r": [44 * tomba, 0, 8 * e]},
                "rightLeg": {"r": [62 * e, 0, 10 * e], "p": [0, -1.5 * e, 0]}, "leftLeg": {"r": [58 * e, 0, -12 * e], "p": [0, -1.5 * e, 0]},
                # a porta cai de cara para a frente
                "escudo": {"r": [-86 * tomba * tomba + 6 * quica, 0, 0], "p": [0, .9 * tomba, -1.0 * tomba]}}

    clipe(m, "idle", 4.0, "loop", idle)
    clipe(m, "move", .75, "loop", move)
    clipe(m, "act", .5, "hold", act)
    clipe(m, "queda", .875, "hold", queda)
    return encolhe(m, .86)


# ================================================================ Gralha do Vento (anel de cata-vento atrás da cabeça)
def gralha():
    m = K.Rig("fam_gralha")
    m.bone("root", None, (0, 0, 0))
    m.bone("body", "root", (0, 5, 0))
    m.bone("head", "body", (0, 8, -1.6))
    m.bone("tail", "body", (0, 4.6, 2.6), rest=(14, 0, 0))
    pena, pena2, breu = mott("2e3b50", 1.4, 1), mott("4a5c78", 1.4, 2), mott("1a1f2b", 1.2, 3)
    osso = mott("d3c9ad", .8, 4)
    cobre, cobre2 = patina("b97046", "4f8f74", 5, .18), patina("9c5c38", "3f7d68", 6, .32)
    perna = mott("5d4f4c", 1, 7)
    for s, lado in ((1, "d"), (-1, "e")):
        n = "pata_" + lado
        m.bone(n, "body", (s * 1.25, 3.0, -.2))
        m.box(n, n + "_coxa", (s * 1.25 - .9, 2.0, -1.1), (s * 1.25 + .9, 3.3, .8), breu)
        m.box(n, n + "_canela", (s * 1.25 - .35, .55, -.5), (s * 1.25 + .35, 2.2, .2), perna)
        for i, dx in enumerate((-.65, .65)):
            m.box(n, f"{n}_dedo{i}", (s * 1.25 + dx - .3, 0, -2.0), (s * 1.25 + dx + .3, .62, .1), perna)
        m.box(n, n + "_tras", (s * 1.25 - .26, .08, 0), (s * 1.25 + .26, .7, 1.2), perna)
    for s, lado in ((1, "d"), (-1, "e")):
        x0, x1 = sorted((s * .25, s * 2.45))
        m.box("body", "penugem_" + lado, (x0, 1.7, -3.1), (x1, 4.3, -2.35), trapo(breu, 80 + (s < 0), 4))
    m.box("body", "tronco", (-2.7, 3.2, -2.9), (2.7, 7.9, 2.8), pena)
    m.box("body", "barriga", (-2.2, 2.4, -2.4), (2.2, 3.4, 2.1), breu)
    m.box("body", "papo", (-2.3, 3.0, -3.7), (2.3, 6.6, -2.75), breu)
    m.box("body", "garupa", (-2.0, 3.6, 2.65), (2.0, 6.7, 4.2), breu)
    m.box("body", "nuca", (-2.2, 7.7, -1.4), (2.2, 8.7, 1.8), pena2)
    m.box("body", "gola_f", (-2.9, 6.3, -4.3), (2.9, 7.5, -3.45), cobre)
    for s, lado in ((1, "d"), (-1, "e")):
        x0, x1 = sorted((s * 2.6, s * 3.2))
        m.box("body", "gola_" + lado, (x0, 6.55, -3.55), (x1, 7.6, -.6), cobre2)
    m.box("body", "peitoral", (-1.25, 4.4, -4.5), (1.25, 6.4, -3.55), cobre2)
    m.box("body", "peitoral_ponta", (-.6, 3.6, -4.38), (.6, 4.55, -3.65), cobre)

    m.box("head", "cabeca", (-2.3, 8.0, -4.2), (2.3, 12.0, .1), breu)
    m.box("head", "capacete", (-2.55, 11.6, -4.5), (2.55, 12.9, -.9), cobre2)
    m.box("head", "capacete_tras", (-2.0, 11.9, -1.1), (2.0, 13.3, .5), pena2)
    m.box("head", "crista", (-.6, 12.7, -4.7), (.6, 13.55, -.6), cobre)
    m.box("head", "testeira", (-1.7, 10.8, -4.85), (1.7, 11.85, -4.05), cobre)
    for s, lado in ((1, "d"), (-1, "e")):
        m.box("head", "olho_" + lado, (s * 2.3 - .2, 10.4, -3.3), (s * 2.3 + .2, 11.1, -2.55), luz("bdf0ff", "ffffff"))
        x0, x1 = sorted((s * 2.15, s * 2.65))
        m.box("head", "faixa_" + lado, (x0, 8.5, -2.0), (x1, 11.7, -1.0), cobre)
        m.box("head", "queixeira_" + lado, (x0 + .09, 8.3, -4.4), (x1 - .09, 9.2, -1.9), cobre2)
    m.box("head", "bico", (-.85, 9.25, -6.6), (.85, 10.7, -4.1), cobre)
    m.box("head", "bico_ponta", (-.5, 8.85, -7.8), (.5, 9.95, -6.5), cobre2)
    m.box("head", "bico_baixo", (-.6, 8.5, -5.8), (.6, 9.3, -4.1), patina("7e4a30", "3f7d68", 9, .2))

    # asas: dobradas em repouso (como no concept); o osso de fora abre (guinada) e o de dentro deita a lâmina
    for s, n in ((1, "wingR"), (-1, "wingL")):
        m.bone(n, "body", (s * 2.9, 7.3, -1.4))
        m.bone(n + "2", n, (s * 2.9, 7.3, -1.4))
        for nome, a, b, y0, y1, z0, z1, pint in (("ombro", 2.75, 4.35, 5.0, 8.1, -2.3, 1.4, pena2),
                                                 ("meio", 2.85, 4.15, 3.8, 7.2, .7, 4.2, mott("3b4a63", 1.4, 8)),
                                                 ("remiges", 3.0, 3.95, 3.0, 5.8, 2.9, 6.6, pontas(pena, osso, .5)),
                                                 ("ponta", 2.9, 3.75, 2.5, 4.4, 4.6, 8.4, pontas(breu, osso, .4))):
            x0, x1 = sorted((s * a, s * b))
            m.box(n + "2", f"{n}_{nome}", (x0, y0, z0), (x1, y1, z1), pint)
    for i, (x, y, z1) in enumerate(((-1.2, 3.75, 8.3), (0, 4.0, 9.4), (1.2, 3.55, 8.2))):
        m.box("tail", f"pena{i}", (x - .7, y, 3.6 - .09 * i), (x + .7, y + .75, z1), pontas(breu, osso, .72))

    # anel de cata-vento: dois aros concêntricos e três ponteiras; gira inteiro em torno do próprio centro
    cx, cy, cz = 0.0, 11.4, 2.9
    m.bone("vento", "body", (cx, cy, cz))
    m.bone("anel", "vento", (cx, cy, cz))
    for R, qtd, larg, fundos, pint, pre in ((5.0, 16, .75, (.42, .33), cobre, "aro"), (3.6, 12, .6, (.28, .2), cobre2, "aro2")):
        comp = 2 * (R + larg / 2) * math.tan(math.pi / qtd)
        for i in range(qtd):
            t = TAU * i / qtd
            px, py = cx + R * C(t), cy + R * S(t)
            d, larg_i = fundos[i % 2], larg - .08 * (i % 2)
            m.box("anel", f"{pre}{i}", (px - comp / 2, py - larg_i / 2, cz - d), (px + comp / 2, py + larg_i / 2, cz + d), pint,
                  rot=[0, 0, math.degrees(t) + 90], pivot=[px, py, cz])
    for i, ang in enumerate((90, 180, 0)):
        t = math.radians(ang)
        for nome, r, c, w, d in (("haste", 6.0, 2.2, .66, .5), ("no", 6.5, 1.0, 1.3, .36), ("bico", 7.4, .9, .45, .26)):
            px, py = cx + r * C(t), cy + r * S(t)
            m.box("anel", f"{nome}{i}", (px - c / 2, py - w / 2, cz - d), (px + c / 2, py + w / 2, cz + d), cobre, rot=[0, 0, ang], pivot=[px, py, cz])
    for ang in (90, 210, 330):
        t = math.radians(ang)
        px, py = cx + 4.3 * C(t), cy + 4.3 * S(t)
        m.box("anel", f"raio{ang}", (px - .8, py - .19, cz - .12), (px + .8, py + .19, cz + .12), cobre2, rot=[0, 0, ang], pivot=[px, py, cz])

    def asas(p, yaw, deita, bate, atraso=0.0):
        for s, n in ((1, "wingR"), (-1, "wingL")):
            p[n] = {"r": [0, s * yaw, s * bate]}
            p[n + "2"] = {"r": [0, 0, s * (deita + atraso)]}
        return p

    def idle(k):
        a = TAU * k
        w = S(a * 4)  # quatro batidas a cada volta do anel
        p = {"body": {"p": [0, -.7 * w + .4 * S(a), 0], "r": [6, 0, 0]},
             "head": {"r": [-4 + 3 * S(a * 2), 20 * trecho(k, (0, 0), (.2, 1), (.45, 1), (.6, -1), (.85, -1), (1, 0)), 0]},
             "tail": {"r": [-8 * w, 0, 0]}, "pata_d": {"r": [-12 - 5 * w, 0, 0]}, "pata_e": {"r": [-8 - 5 * w, 0, 0]},
             "anel": {"r": [0, 0, -360 * k]}, "vento": {"r": [0, 6 * S(a), 0]}}
        return asas(p, 66, 72, 30 * w, 10 * C(a * 4))

    def move(k):
        a = TAU * k
        w = S(a * 2)
        p = {"body": {"p": [0, -.8 * w, 0], "r": [-16, 0, 3 * S(a)]}, "head": {"r": [12, 0, 0]},
             "tail": {"r": [8 - 7 * w, 0, 0]}, "pata_d": {"r": [-55, 0, 0]}, "pata_e": {"r": [-55, 0, 0]},
             "anel": {"r": [0, 0, -360 * k]}, "vento": {"r": [-10, 0, 0]}}
        return asas(p, 80, 84, 46 * w, 16 * C(a * 2))

    def act(k):
        e = trecho(k, (0, 0), (.25, -.4), (.5, 1), (.7, 1), (1, 0))
        p = {"body": {"p": [0, 1.8 * e, -1.5 * max(0, e)], "r": [16 * e, 0, 0]},
             "head": {"r": [trecho(k, (0, 0), (.3, 24), (.5, -28), (.6, -8), (.7, -26), (1, 0)), 0, 0]},
             "tail": {"r": [-18 * e, 0, 0]}, "pata_d": {"r": [30 * max(0, e), 0, 0]}, "pata_e": {"r": [30 * max(0, e), 0, 0]},
             "anel": {"r": [0, 0, -720 * suave(k)], "s": [1 + .18 * max(0, e)] * 3}}
        return asas(p, 70, 76, 48 * S(k * TAU * 2.5) * (1 - suave((k - .7) / .3)) + 14 * max(0, e))

    def queda(k):
        e = suave(k / .8)
        p = {"root": {"p": [3 * S(math.pi * e), -9 * e * e, 0]}, "body": {"r": [-25 * e, 40 * S(math.pi * e), 74 * e]},
             "head": {"r": [-30 * e, 0, 20 * e]}, "tail": {"r": [20 * e, 0, 0]}, "pata_d": {"r": [40 * e, 0, 0]}, "pata_e": {"r": [18 * e, 0, 0]},
             "anel": {"r": [0, 0, -200 * suave(k)]}, "vento": {"r": [55 * e, 0, 0], "p": [0, -2.5 * e, 1.5 * e]}}
        return asas(p, 66 - 40 * e, 72 - 30 * e, 40 * S(k * 22) * (1 - e))

    clipe(m, "idle", 3.0, "loop", idle)
    clipe(m, "move", 1.0, "loop", move)
    clipe(m, "act", .75, "hold", act)
    clipe(m, "queda", .875, "hold", queda)
    return encolhe(m, .82)


# ================================================================ Servo de ossos (chama no lugar do crânio)
def servo():
    m = K.Rig("servo_ossos")
    m.bone("root", None, (0, 0, 0))
    m.bone("body", "root", (0, 10, 0))
    m.bone("head", "body", (0, 21, 0))
    osso = lambda s: mott("c9bd8c", 1.2, s)
    sombra = lambda s: mott("9a8f68", 1.2, s)
    pano, pano2 = mechas("2b2a24", 1), mechas("1c1c18", 3)
    for lado, s in (("right", 1), ("left", -1)):
        n = lado + "Leg"
        x = s * 1.9
        m.bone(n, "root", (x, 10, 0))
        m.box(n, n + "_femur", (x - .7, 5.4, -.7), (x + .7, 10.3, .7), osso(1))
        m.box(n, n + "_joelho", (x - 1.05, 4.5, -1.15), (x + 1.05, 5.8, .95), osso(2))
        m.box(n, n + "_canela", (x - .6, .9, -.55), (x + .6, 4.7, .65), sombra(3))
        m.box(n, n + "_pe", (x - 1.15, 0, -1.8), (x + 1.15, 1.15, 1.0), osso(4))
        for i, dx in enumerate((-.62, .62)):
            m.box(n, f"{n}_dedo{i}", (x + dx - .42, .1, -3.0), (x + dx + .42, .85, -1.7), sombra(5 + i))

    m.box("body", "bacia", (-2.6, 9.2, -1.2), (2.6, 10.7, 1.2), luz("5f9c78", "8fd8ac", 8))
    m.box("body", "espinha", (-.65, 10.5, .2), (.65, 18.45, 1.5), osso(6))
    m.box("body", "nucleo", (-1.7, 12.2, -.7), (1.7, 16.6, .15), luz("58c9a0", "9df5cc", 2))
    for i, (y, w) in enumerate(((11.9, 2.1), (13.45, 2.8), (15.0, 3.1), (16.55, 2.9))):
        m.box("body", f"costela_tras{i}", (-w + .25, y, .55), (w - .25, y + .8, 1.75), sombra(20 + i))
        for s, lado in ((1, "d"), (-1, "e")):
            x0, x1 = sorted((s * .45, s * w))
            m.box("body", f"costela_{lado}{i}", (x0, y + .05, -1.9), (x1, y + .85, -1.0), osso(7 + i))
            x0, x1 = sorted((s * (w - .75), s * (w + .12)))
            m.box("body", f"costela_lado_{lado}{i}", (x0, y - .08, -1.3), (x1, y + .68, .9), osso(11 + i))
    m.box("body", "clavicula", (-3.7, 17.7, -1.6), (3.7, 18.55, 1.1), osso(10))
    m.box("body", "vertebra", (-.8, 18.5, -.5), (.8, 20.2, 1.0), osso(16))
    m.box("body", "vertebra_topo", (-1.05, 20.0, -.75), (1.05, 21.1, 1.15), luz("e4f8c8", "f4ffe0", 4))

    def gola(f, u, v, W, H):
        """o pano por dentro da gola pega a luz da chama."""
        if f == "up" or f == "north" and v < 3:
            return (hexc("2f6b57"), True)
        return pano(f, u, v, W, H)
    m.box("body", "gola_tras", (-3.0, 17.9, 1.5), (3.0, 21.2, 2.5), gola)
    for s, lado in ((1, "d"), (-1, "e")):
        x0, x1 = sorted((s * 2.25, s * 3.2))
        m.box("body", "gola_" + lado, (x0, 18.1, -1.75), (x1, 20.4, 1.65), pano2)
        x0, x1 = sorted((s * 1.3, s * 2.4))
        m.box("body", "gola_frente_" + lado, (x0, 17.6, -2.45), (x1, 19.3, -1.65), pano2)
        x0, x1 = sorted((s * 2.6, s * 5.2))
        m.box("body", "manto_ombro_" + lado, (x0, 14.6, -2.6), (x1, 18.65, 2.7), trapo(pano, 3 + (s < 0), 5))
        x0, x1 = sorted((s * 3.2, s * 4.6))
        m.box("body", "manto_alto_" + lado, (x0, 17.8, -2.1), (x1, 19.2, 2.3), pano)
    m.bone("capa", "body", (0, 18, 2.4))
    m.box("capa", "capa_pano", (-4.9, 7.0, 2.25), (4.9, 18.2, 3.0), trapo(pano, 11, 9))
    m.bone("capa2", "body", (0, 18.4, 3.0))
    m.box("capa2", "capa_curta", (-4.3, 12.6, 2.9), (4.3, 18.4, 3.55), trapo(pano2, 12, 6))
    couro = mott("4a382c", 1, 13)
    m.box("body", "cinto", (-3.15, 10.25, -2.25), (3.15, 11.5, 1.9), couro)
    m.box("body", "fivela", (-.55, 10.05, -2.55), (.55, 11.65, -2.1), mott("7b6a4c", .8, 14))
    saias = []
    for n, x0, x1, y0, z0, z1, pint, seed in (("saia_fd", .35, 3.1, 4.6, -2.15, -1.55, pano, 15), ("saia_fe", -3.1, -.35, 3.8, -2.15, -1.55, pano, 16),
                                             ("saia_tras", -3.2, 3.2, 3.6, 1.45, 2.05, pano2, 17), ("saia_d", 2.95, 3.55, 5.0, -1.5, 1.4, pano2, 18),
                                             ("saia_e", -3.55, -2.95, 4.4, -1.5, 1.4, pano2, 19)):
        m.bone(n, "body", ((x0 + x1) / 2, 10.6, (z0 + z1) / 2))
        m.box(n, n + "_pano", (x0, y0, z0), (x1, 10.45, z1), trapo(pint, seed, 7))
        saias.append(n)
    m.box("saia_fd", "tira", (.9, 7.0, -2.45), (1.6, 10.35, -2.05), couro)

    # braços: o direito dobrado com a mão no peito, o esquerdo caído
    for lado, s, rest, rest2 in (("right", 1, (22, 0, 10), (72, 0, -68)), ("left", -1, (6, 0, -10), (16, 0, 3))):
        a, f, h = lado + "Arm", lado + "Forearm", lado + "Hand"
        x = s * 4.7
        m.bone(a, "body", (x, 17.2, 0), rest=rest)
        m.box(a, a + "_braco", (x - .65, 12.7, -.65), (x + .65, 17.0, .65), osso(30))
        m.box(a, a + "_manga", (x - 1.3, 13.9, -1.35), (x + 1.3, 17.8, 1.4), trapo(pano, 31 + (s < 0), 5))
        m.bone(f, a, (x, 12.8, 0), rest=rest2)
        m.box(f, f + "_cotovelo", (x - .9, 12.0, -.85), (x + .9, 13.3, .85), osso(32))
        m.box(f, f + "_radio", (x - .72, 8.6, -.55), (x - .08, 12.2, .4), osso(33))
        m.box(f, f + "_ulna", (x + .16, 8.7, -.4), (x + .76, 12.1, .55), sombra(34))
        m.bone(h, f, (x, 8.8, 0))
        m.box(h, h + "_palma", (x - 1.0, 7.3, -.65), (x + 1.0, 8.9, .35), osso(35))
        for i, (dx, comp) in enumerate(((-.74, 1.7), (0, 2.1), (.74, 1.8))):
            m.box(h, f"{h}_dedo{i}", (x + dx * .9 - .24, 7.45 - comp, -.55), (x + dx * .9 + .24, 7.45, .05), osso(36 + i))
        m.box(h, h + "_polegar", (x - s * 1.5 - .3, 6.8, -.9), (x - s * 1.5 + .3, 8.3, -.3), sombra(39))

    # chama no lugar da cabeça
    borda, meio, alma = luz("63d8b4", "8ff0c8", 1), luz("a9f7c6", "c9ffd0", 2), luz("eaffd2", "ffffe8", 3)
    m.box("head", "chama_pe", (-1.1, 21.7, -.9), (1.1, 22.6, .9), borda)
    m.box("head", "chama_bojo", (-1.9, 22.5, -1.35), (1.9, 24.6, 1.35), meio)
    m.box("head", "chama_alma", (-1.05, 22.8, -1.65), (1.15, 24.4, 1.65), alma)
    m.bone("lingua", "head", (0, 24.4, 0))
    m.box("lingua", "chama_meio", (-1.3, 24.45, -.9), (.7, 26.0, .9), meio)
    m.box("lingua", "chama_lado", (.8, 24.0, -.6), (2.1, 25.6, .6), borda)
    m.box("lingua", "chama_ponta", (-.75, 25.9, -.55), (.35, 27.3, .55), borda)
    chispas = []
    for i, (x, y, z, t) in enumerate(((1.5, 27.6, -.2, .7), (-1.9, 26.3, .3, .75), (-.3, 28.9, 0, .65), (2.6, 23.2, .2, .6))):
        n = f"chispa{i}"
        m.bone(n, "head", (x, y, z))
        m.box(n, n + "_luz", (x - t / 2, y - t / 2, z - t / 2), (x + t / 2, y + t * .8, z + t / 2), luz("8ff0c8", "d8ffe4", i))
        chispas.append(n)

    def fogo(p, a, forca=1.0, vento=0.0, ciclos=3):
        f = S(a * ciclos)
        p["head"] = {"s": [forca * (1 - .08 * f), forca * (1 + .14 * f), forca * (1 - .08 * f)], "r": [-vento, 0, 4 * S(a * 2)], "p": [0, .3 * S(a), 0]}
        p["lingua"] = {"r": [-vento * .8 + 5 * S(a * ciclos + 1), 0, 13 * S(a * ciclos + 2)], "s": [1, 1 + .2 * S(a * ciclos * 2), 1]}
        for i, n in enumerate(chispas):
            u = (a / TAU * 2 + i * .27) % 1  # sobem, somem e nascem de novo embaixo
            e = max(0.0, min(1.0, u / .15, (1 - u) / .3)) * forca
            p[n] = {"p": [.5 * S(u * TAU + i), -1.6 + 3.2 * u, vento * .06 * u], "s": [e, e, e]}
        return p

    def trapos(p, a, amp, atras=0.0, abre=0.0):
        p["capa"] = {"r": [-atras - amp * (S(a) + 1), 0, amp * .4 * S(a + 1)]}
        p["capa2"] = {"r": [-atras * 1.3 - amp * (S(a + 1.6) + 1) - abre * .4, 0, 0]}
        for i, n in enumerate(saias):
            w = S(a + i * 1.4)
            x = abre if i < 2 else -atras - abre if n == "saia_tras" else 0
            p[n] = {"r": [amp * .7 * w + x, 0, (abre + amp * w) * (1 if n == "saia_d" else -1 if n == "saia_e" else 0)]}
        return p

    def idle(k):
        a = TAU * k
        p = {"body": {"p": [0, .18 * S(a), 0], "r": [-3 + 1.5 * S(a), 0, 0]},
             "rightForearm": {"r": [3 * S(a), 0, 0]}, "leftArm": {"r": [2 * S(a + 1), 0, -2]}, "leftForearm": {"r": [5 * S(a), 0, 0]},
             "leftHand": {"r": [14 * trecho(k, (.5, 0), (.58, 1), (.66, -.5), (.74, 1), (.84, 0)), 0, 0]},
             "rightHand": {"r": [0, 0, 6 * S(2 * a)]}}
        return trapos(fogo(p, a), a, 2.0)

    def move(k):
        s = S(TAU * k)
        p = {"rightLeg": {"r": [30 * s, 0, 0]}, "leftLeg": {"r": [-30 * s, 0, 0]},
             "body": {"p": [0, .5 * abs(s), 0], "r": [-9, 6 * s, 2.5 * s]},
             "rightArm": {"r": [-8 * s, 0, 0]}, "rightForearm": {"r": [6 * s, 0, 0]},
             "leftArm": {"r": [30 * s, 0, -3]}, "leftForearm": {"r": [10 + 12 * s, 0, 0]}}
        return trapos(fogo(p, TAU * k, vento=22, ciclos=2), TAU * k * 2, 5.0, atras=14)

    def act(k):
        # as duas garras sobem abertas e rasgam para baixo; a chama estoura no golpe (~0,2 s)
        br = trecho(k, (0, 0), (.2, 1), (.3, 1), (.45, -.45), (.68, -.3), (1, 0))
        alto = max(0, br)
        baixo = max(0, -br) * 2
        p = {"body": {"r": [14 * alto - 24 * baixo, 0, 0], "p": [0, .6 * alto - .9 * baixo, -1.4 * baixo]},
             "rightArm": {"r": [128 * alto + 34 * baixo, 0, 8 * alto]},
             "rightForearm": {"r": [-52 * alto - 46 * baixo, 0, 66 * suave(min(1, k / .2)) * (1 - suave((k - .7) / .3))]},
             "leftArm": {"r": [142 * alto + 52 * baixo, 0, -12 * alto]}, "leftForearm": {"r": [20 * alto, 0, 0]},
             "rightHand": {"r": [30 * alto - 30 * baixo, 0, 0]}, "leftHand": {"r": [30 * alto - 30 * baixo, 0, 0]},
             "rightLeg": {"r": [18 * baixo, 0, 0]}, "leftLeg": {"r": [-12 * baixo, 0, 0]}}
        forca = trecho(k, (0, 1), (.25, 1.15), (.4, 1.7), (.7, 1.15), (1, 1))
        return trapos(fogo(p, TAU * k, forca=forca, vento=24 * baixo - 10 * alto), TAU * k, 2.0, atras=8 * baixo, abre=14 * baixo)

    def queda(k):
        # a chama engasga, sobe e apaga; os ossos desabam
        e = suave((k - .1) / .7)
        p = {"body": {"p": [0, -5.2 * e * e, 1.2 * e], "r": [-58 * e, 16 * e, 14 * e]},
             "rightLeg": {"r": [72 * e, 0, 30 * e], "p": [0, -4.4 * e * e, 0]}, "leftLeg": {"r": [-48 * e, 0, -38 * e], "p": [0, -4.4 * e * e, 0]},
             "rightArm": {"r": [30 * e, 0, 52 * e]}, "leftArm": {"r": [-18 * e, 0, -60 * e]},
             "rightForearm": {"r": [-50 * e, 0, 60 * e]}, "leftForearm": {"r": [46 * e, 0, 0]}}
        v = trecho(k, (0, 1), (.2, 1.45), (.7, 0))
        p = trapos(fogo(p, TAU * k * 2, forca=v), 0, 0, atras=-26 * e, abre=20 * e)
        p["head"]["p"] = [0, 5.0 * e, 0]
        return p

    clipe(m, "idle", 2.0, "loop", idle)
    clipe(m, "move", .75, "loop", move)
    clipe(m, "act", .625, "hold", act)
    clipe(m, "queda", .875, "hold", queda)
    return encolhe(m, .82)


MODELOS = (lobo, lume, vigia, gralha, servo)


def main():
    for fn in MODELOS:
        K.write(fn(), CLIPES)


if __name__ == "__main__":
    main()
