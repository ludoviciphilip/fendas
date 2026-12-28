#!/usr/bin/env python3
"""Familiares (magia/familiares.ts) e servo de ossos, dos concepts docs/concept/familiares/. Frente = -Z, direita = +X.

Clipes: idle e move (laços), act e queda (seguram). O controlador toca um de cada vez, então cada clipe anima tudo o
que é vivo (juba, raízes, anel, chama). Rodar: (ulimit -S -v 2500000; timeout 120 /usr/bin/python3 art/blockbench/build_familiares.py)
"""
import math
import sys

sys.dont_write_bytecode = True
import bandidos_kit as K
import build_dis_desbotados as D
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
PPU_LOBO = 3
# pontos no espaço do modelo: nas laterais (z, y); na frente (x, y). Poucos, e três em cruz
ESTRELAS_LADO = ((-7.9, 11.3), (-6.3, 8.6), (-6.6, 13.4), (-4.9, 6.4), (-3.3, 12.1), (-3.5, 5.6), (-1.9, 9.4), (-.3, 11.9),
                 (-.5, 6.6), (1.1, 10.1), (2.7, 7.2), (4.1, 9.6), (5.7, 7.3), (7.1, 8.7))
CRUZES_LADO = ((-4.9, 10.6), (.9, 8.4), (-2.0, 14.0))
ESTRELAS_FRENTE = ((-1.7, 6.9), (2.3, 5.0), (.9, 16.1), (-3.0, 14.2), (1.9, 8.2))


def pelo_noite(frm, to, seed=0, ponta=3.0, dente=0.0, ceu=True):
    """roxo profundo que escurece até quase preto na ponta da mecha; dentes recortados e estrelas de 1 px."""
    alto, meio, breu = hexc("442a7c"), hexc("2f1a5c"), hexc("0e091c")
    (x0, y0, z0), (x1, y1, z1) = frm, to

    def mistura(a, b, k):
        k = max(0.0, min(1.0, k))
        return tuple(round(i + (j - i) * k) for i, j in zip(a, b))

    def p(f, u, v, W, H):
        if f == "down":
            return None if dente else breu
        fu, fv = (u + .5) / W, (v + .5) / H
        if f == "up":
            c = mistura(meio, alto, (y1 - 9) / 7)
            return tone(c, (.12, .03, .07)[int(rnd(u // 2, v // 3, seed, 1) * 3)])
        y = y1 - fv * (y1 - y0)
        col = (u if f in ("north", "east") else W - 1 - u) // 2
        if dente:
            corte = rnd(col, f in ("east", "west"), seed, 3) * dente
            if y < y0 + corte:
                return None
        c = mistura(meio, alto, (y - 9) / 7)
        c = mistura(breu, c, (y - y0) / ponta) if ponta else c
        c = tone(c, (.04, -.07, 0, .06, -.11, .01)[(col + seed) % 6])
        if ceu:
            if f in ("east", "west"):
                h, lista, cruz = (z1 - fu * (z1 - z0) if f == "east" else z0 + fu * (z1 - z0)), ESTRELAS_LADO, CRUZES_LADO
            else:
                h, lista, cruz = (x1 - fu * (x1 - x0) if f == "north" else x0 + fu * (x1 - x0)), ESTRELAS_FRENTE if f == "north" else (), ()
            m = .5 / PPU_LOBO
            for i, (a, b) in enumerate(lista):
                if -m <= h - a < m and -m <= y - b < m:
                    return (hexc(("ffffff", "bfe6ff", "fff2c9", "8fc8ff")[i % 4]), True)
            for a, b in cruz:
                dh, dy = abs(h - a), abs(y - b)
                if dh < m and dy < m:
                    return (hexc("f4fbff"), True)
                if dh < m and dy < 3 * m or dy < m and dh < 3 * m:
                    return (hexc("7fa0ec"), True)
        return c
    return p


def desencosta(m, folga=.065):
    """empurra para fora a face de uma caixa que ficou no mesmo plano de outra (piscaria no jogo)."""
    def faces(c):
        R = D.euler(c["rot"] or (0, 0, 0))
        piv = c["pivot"] if c["rot"] else (0, 0, 0)
        for ax in range(3):
            for lado, chave in enumerate(("frm", "to")):
                u, v = (i for i in range(3) if i != ax)
                quad = []
                for a, b in (("frm", "frm"), ("to", "frm"), ("to", "to"), ("frm", "to")):
                    q = [0, 0, 0]
                    q[ax], q[u], q[v] = c[chave][ax], c[a][u], c[b][v]
                    quad.append([x + y for x, y in zip(D.mv(R, [i - j for i, j in zip(q, piv)]), piv)])
                n = [0, 0, 0]
                n[ax] = 1 if lado else -1
                yield ax, chave, D.mv(R, n), quad

    def cruzam(A, B, n):
        for P in (A, B):
            for i in range(4):
                eixo = K.cross(n, [P[(i + 1) % 4][k] - P[i][k] for k in range(3)])
                tam = math.sqrt(K.dot(eixo, eixo))
                if tam < 1e-9:
                    continue
                a, b = ([K.dot(q, eixo) / tam for q in X] for X in (A, B))
                if min(max(a), max(b)) - max(min(a), min(b)) <= .05:
                    return False
        return True

    asa = lambda c: c["bone"][:4]
    for _ in range(12):
        mexeu = False
        for i, a in enumerate(m.cubes):
            for b in m.cubes[i + 1:]:
                if {asa(a), asa(b)} == {"wing", "dobr"}:  # nunca aparecem juntas
                    continue
                for _, _, n, q in list(faces(a)):
                    for ax, chave, n2, q2 in list(faces(b)):
                        if K.dot(n, n2) > .999 and abs(K.dot(n, K.sub(q[0], q2[0]))) < .0595 and cruzam(q, q2, n):
                            b[chave][ax] = round(b[chave][ax] + (folga if chave == "to" else -folga), 3)
                            mexeu = True
        if not mexeu:
            return
    raise AssertionError(m.stem + ": faces ainda no mesmo plano")


def achata(m, ey, ez):
    """ajusta a proporção depois de pintado (a pintura continua nas coordenadas de desenho)."""
    def f(v):
        return [v[0], round(v[1] * ey, 3), round(v[2] * ez, 3)]
    for b in m.bones.values():
        b["pivot"] = f(b["pivot"])
    for c in m.cubes:
        c["frm"], c["to"] = f(c["frm"]), f(c["to"])


def lobo():
    m = K.Rig("fam_lobo")
    m.bone("root", None, (0, 0, 0))
    m.bone("body", "root", (0, 8, 1))
    m.bone("head", "body", (0, 11.5, -5.5))
    m.bone("tail", "body", (0, 9, 7.8))

    def pelo(bone, nome, frm, to, seed=0, ponta=3.0, dente=0.0, ceu=True):
        m.box(bone, nome, frm, to, pelo_noite(frm, to, seed, ponta, dente, ceu))
        m.cubes[-1]["ppu"] = PPU_LOBO

    perna, pata = mott("20173a", 1, 3), mott("2c204a", 1, 4)
    pernas = {"legFR": (2.3, -4.3), "legFL": (-2.3, -4.3), "legBR": (2.0, 5.0), "legBL": (-2.0, 5.0)}
    for n, (x, z) in pernas.items():
        m.bone(n, "root", (x, 8, z))
        m.box(n, n + "_perna", (x - .8, .9, z - .8), (x + .8, 8.2, z + .85), perna)
        m.box(n, n + "_pata", (x - 1.05, 0, z - 1.65), (x + 1.05, 1.15, z + 1.0), pata)

    # volume: cúpula no pescoço e ombros, dorso caindo em degraus até a anca
    pelo("body", "cupim", (-4.2, 8.6, -6.6), (4.2, 16.1, -.8), 1)
    pelo("body", "cupim_topo", (-3.3, 15.95, -5.8), (3.3, 17.25, -1.8), 2, 0)
    pelo("body", "dorso", (-3.5, 7.6, -1.0), (3.5, 12.7, 2.8), 3)
    pelo("body", "dorso_degrau", (-2.2, 12.55, .9), (2.2, 13.3, 2.4), 4, 0)
    pelo("body", "dorso_fim", (-2.95, 7.0, 2.6), (2.95, 10.9, 5.7), 5)
    pelo("body", "anca", (-2.45, 6.6, 5.5), (2.45, 9.7, 7.9), 6)
    pelo("body", "ventre", (-3.0, 6.2, -5.8), (3.0, 8.75, 5.4), 7, 2.6, ceu=False)

    # mechas das laterais: (z0, z1, y da ponta, y do alto, x de dentro, x de fora)
    mechas_lado = (
        ((-7.9, -6.5, 3.4, 15.2, 3.9, 5.0), (-6.6, -5.1, 6.6, 16.3, 4.1, 5.55), (-5.2, -3.9, 4.2, 16.0, 4.0, 5.25)),
        ((-4.0, -2.5, 6.4, 16.45, 4.05, 5.5), (-2.6, -1.3, 4.0, 15.6, 3.9, 5.1), (-1.4, .1, 7.0, 14.5, 3.75, 4.85)),
        ((0.0, 1.5, 5.4, 12.3, 3.25, 4.35), (1.4, 2.9, 7.2, 12.4, 3.1, 4.15), (2.8, 4.3, 5.6, 10.9, 2.75, 3.75)),
        ((4.2, 5.8, 6.9, 10.7, 2.6, 3.55), (5.7, 7.2, 5.6, 9.8, 2.25, 3.2), (7.1, 8.4, 6.4, 9.1, 2.0, 2.85)))
    tufos = (((-6.0, -4.6, 10.0, 14.9, 5.3, 6.15),), ((-3.2, -1.9, 9.4, 14.3, 5.2, 6.0),),
             ((.5, 1.9, 8.8, 11.6, 4.1, 4.9),), ((4.6, 5.8, 7.8, 9.9, 3.35, 4.05),))
    panos = []
    for lado, sg in (("d", 1), ("e", -1)):
        for i in range(4):
            n = f"juba_{lado}{i}"
            lista = mechas_lado[i] + tufos[i]
            top = max(v[3] for v in lista)
            m.bone(n, "body", (sg * mechas_lado[i][1][4], top - .5, (lista[1][0] + lista[1][1]) / 2))
            for j, (za, zb, yb, yt, xa, xb) in enumerate(lista):
                x0, x1 = sorted((sg * xa, sg * xb))
                dz = 0 if sg > 0 else (.25 if j % 2 else -.2)
                pelo(n, f"{n}_{j}", (x0, yb + (0 if sg > 0 else (j % 3 - 1) * .4), za + dz), (x1, yt, zb + dz),
                     i * 5 + j + (sg < 0) * 31, 4.2, 2.2)
            panos.append((n, sg, i))
    m.bone("juba_tras", "body", (0, 10.2, 7.9))
    for j, (xa, xb, yb) in enumerate(((-2.35, -.8, 5.8), (-.9, .9, 4.6), (.8, 2.3, 6.3))):
        pelo("juba_tras", f"tras{j}", (xa, yb, 7.7 + .09 * j), (xb, 10.1 - .12 * j, 8.55 + .09 * j), 50 + j, 3.0, 1.8)
    m.bone("juba_peito", "body", (0, 9.6, -7.2))
    for j, (xa, xb, yb) in enumerate(((-4.0, -2.6, 4.4), (-2.7, -1.2, 1.7), (-1.3, .2, 5.4), (.1, 1.5, 3.8), (1.4, 2.8, 2.3), (2.7, 4.0, 5.0))):
        z = -7.9 + (.35 if j % 2 else 0)
        pelo("juba_peito", f"peito{j}", (xa, yb + .8, z), (xb, 9.6 - .11 * j, z + .9), 60 + j, 4.0, 2.0)

    # cabeça baixa, enfiada na juba: só o focinho curto sai
    pelo("head", "cranio", (-2.7, 8.8, -8.7), (2.7, 13.9, -5.2), 70, 3.0, ceu=False)
    pelo("head", "capuz", (-3.55, 13.5, -9.0), (3.55, 16.7, -4.4), 71, 0)
    pelo("head", "capuz_topo", (-2.55, 16.55, -8.3), (2.55, 17.75, -4.9), 72, 0)
    pelo("head", "capuz_alto", (-1.55, 17.6, -7.4), (1.55, 18.4, -5.2), 73, 0)
    for j, (xa, xb, yb) in enumerate(((-3.6, -2.2, 10.2), (-2.3, -.9, 12.6), (-1.0, .5, 13.3), (.4, 1.9, 12.3), (1.8, 3.55, 10.8))):
        z = -9.65 + (.2 if j % 2 else 0)
        pelo("head", f"franja{j}", (xa, yb, z), (xb, 16.2 - .13 * j, z + .85), 80 + j, 2.2, 1.0)
    cinza = mott("383048", 1.1, 6)
    m.box("head", "focinho", (-1.45, 9.4, -11.9), (1.45, 11.85, -8.5), cinza)
    m.box("head", "queixo", (-1.1, 8.6, -11.2), (1.1, 9.55, -8.4), mott("19132a", 1, 7))
    m.box("head", "nariz", (-.8, 10.9, -12.45), (.8, 12.05, -11.75), mott("08060e", .6, 8))
    for lado, sg in (("d", 1), ("e", -1)):
        m.box("head", "olho_" + lado, (sg * 1.75 - .35, 11.85, -9.0), (sg * 1.75 + .35, 12.4, -8.6), luz("bcd4ff", "ffffff"))
        n = "mecha_" + lado
        m.bone(n, "head", (sg * 3.2, 15.2, -8.2))
        for j, (za, zb, yb, yt, xa, xb) in enumerate(((-9.4, -8.1, 7.2, 14.8, 2.75, 3.85), (-8.5, -7.2, 9.4, 15.4, 3.55, 4.6))):
            x0, x1 = sorted((sg * xa, sg * xb))
            pelo(n, f"{n}_{j}", (x0, yb, za), (x1, yt, zb), 90 + j + (sg < 0) * 3, 3.6, 2.0)
        n = "orelha_" + lado
        m.bone(n, "head", (sg * 3.4, 16.3, -6.6))
        orelha = mott("322e40", 1.3, 9)
        x0, x1 = sorted((sg * 3.1, sg * 5.1))
        m.box(n, n + "_base", (x0, 16.0, -7.8), (x1, 18.0, -5.9), orelha)
        x0, x1 = sorted((sg * 4.4, sg * 6.0))
        m.box(n, n + "_ponta", (x0, 17.2, -7.45), (x1, 18.7, -6.25), orelha)
        x0, x1 = sorted((sg * 5.0, sg * 5.9))
        m.box(n, n + "_dobra", (x0, 15.9, -7.3), (x1, 17.35, -6.4), mott("16131f", 1, 10))

    # cauda baixa: cai em curva a partir da anca
    for j, (w, ya, yb, za, zb) in enumerate(((1.7, 6.2, 9.4, 7.6, 9.8), (1.3, 5.3, 7.9, 9.6, 11.4), (.95, 4.9, 6.5, 11.2, 12.9), (.55, 5.1, 6.0, 12.7, 14.0))):
        pelo("tail", f"rabo{j}", (-w, ya, za), (w, yb, zb), 100 + j, 2.0)
    for j, (yb, yt, za, zb) in enumerate(((3.9, 6.45, 8.6, 10.2), (3.4, 5.55, 10.5, 11.8))):
        pelo("tail", f"rabo_mecha{j}", (-.5 - .1 * j, yb, za), (.5 + .1 * j, yt, zb), 110 + j, 2.4, 1.4)
    achata(m, 1.04, .86)
    desencosta(m)

    def pano(p, a, amp, vento=0.0, abre=0.0):
        """juba ondulando: onda que corre da frente para trás; `vento` joga para trás, `abre` eriça."""
        for n, s, i in panos:
            w = S(a - i * 1.15 + (s < 0) * .7)
            p[n] = {"r": [vento + amp * .6 * S(a - i * 1.15 + 1.6), 0, s * (abre + amp * w + amp)]}
        p["juba_tras"] = {"r": [vento * .8 - abre - amp * (S(a - 4) + 1), 0, 0]}
        p["juba_peito"] = {"r": [vento * .3 + amp * .7 * S(a + 1), 0, 0]}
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
        return pano(p, a * 2, 4.0, vento=-8)

    def act(k):
        e = trecho(k, (0, 0), (.22, -.35), (.45, 1), (.62, 1), (1, 0))
        bote = max(0, e)
        p = {"root": {"p": [0, 2.2 * bote - 1.0 * max(0, -e), -3.4 * e]},
             "body": {"r": [-13 * e, 0, 0]}, "head": {"r": [trecho(k, (0, 0), (.3, 26), (.48, -22), (.7, -4), (1, 0)), 0, 0]},
             "legFR": {"r": [55 * bote, 0, 6 * bote]}, "legFL": {"r": [55 * bote, 0, -6 * bote]},
             "legBR": {"r": [-32 * bote, 0, 0]}, "legBL": {"r": [-32 * bote, 0, 0]}, "tail": {"r": [34 * bote, 0, 0]}}
        return pano(p, TAU * k, 2.0, vento=-10 * bote, abre=12 * bote)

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
    return m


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


# ================================================================ Gralha do Vento (corvo ereto com anel de cata-vento)
def gralha():
    m = K.Rig("fam_gralha")
    m.bone("root", None, (0, 0, 0))
    m.bone("body", "root", (0, 5.5, 0))
    m.bone("head", "body", (0, 9.3, -1.6))
    m.bone("tail", "body", (0, 4.8, 2.2))
    pena, pena2, breu = mott("2a374c", 1.3, 1), mott("43556f", 1.3, 2), mott("171c27", 1.1, 3)
    papo = mott("222a3b", 1.5, 6)
    osso = mott("d3c9ad", .8, 4)
    cobre, cobre2 = patina("b97046", "4f8f74", 5, .18), patina("9c5c38", "3f7d68", 6, .3)
    perna = mott("5d4f4c", 1, 7)
    for sg, lado in ((1, "d"), (-1, "e")):
        n = "pata_" + lado
        x = sg * 1.15
        m.bone(n, "body", (x, 3.4, -.3))
        m.box(n, n + "_coxa", (x - .85, 2.3, -1.15), (x + .85, 4.3, .75), breu)
        m.box(n, n + "_canela", (x - .3, .45, -.55), (x + .3, 2.45, .05), perna)
        for i, dx in enumerate((-.5, .5)):
            m.box(n, f"{n}_dedo{i}", (x + dx - .27, 0, -2.0), (x + dx + .27, .55, .1), perna)
        m.box(n, n + "_tras", (x - .23, .08, -.1), (x + .23, .62, 1.0), perna)

    def inclinado(bone, nome, frm, to, pint, ang, piv):
        m.box(bone, nome, frm, to, pint, rot=[ang, 0, 0], pivot=piv)

    meio = (0, 5.9, -.1)
    inclinado("body", "tronco", (-2.35, 4.1, -2.9), (2.35, 7.7, 2.7), pena, 40, meio)
    inclinado("body", "dorso", (-1.85, 7.45, -1.7), (1.85, 8.25, 1.9), pena2, 40, meio)
    inclinado("body", "garupa", (-1.6, 4.55, 2.5), (1.6, 6.9, 4.0), breu, 40, meio)
    m.box("body", "peito", (-2.45, 4.6, -3.45), (2.45, 7.9, -1.1), trapo(papo, 81, 2))
    m.box("body", "peito_meio", (-1.95, 4.95, -3.85), (1.95, 6.55, -3.4), trapo(papo, 83, 2))
    m.box("body", "peito_baixo", (-2.05, 3.4, -2.8), (2.05, 4.75, -.3), trapo(breu, 82, 2))
    m.box("body", "pescoco", (-1.45, 7.4, -2.85), (1.45, 9.6, -.3), breu)
    # gorjal de cobre e placa no peito
    m.box("body", "gola_f", (-2.0, 7.98, -3.65), (2.0, 8.85, -2.75), cobre)
    for sg, lado in ((1, "d"), (-1, "e")):
        x0, x1 = sorted((sg * 1.75, sg * 2.35))
        m.box("body", "gola_" + lado, (x0, 8.12, -2.95), (x1, 8.95, -.3), cobre2)
    m.box("body", "placa", (-.95, 6.3, -3.95), (.95, 8.1, -3.35), cobre2)
    m.box("body", "placa_ponta", (-.5, 5.6, -3.87), (.5, 6.4, -3.43), cobre)

    # cabeça pequena, capuz de cobre fino, bico curto
    m.box("head", "cabeca", (-1.45, 9.2, -3.35), (1.45, 11.9, -.65), breu)
    m.box("head", "capuz", (-1.7, 11.75, -3.65), (1.7, 12.25, -1.3), cobre2)
    m.box("head", "capuz_tras", (-1.25, 10.0, -.8), (1.25, 12.45, -.25), pena2)
    m.box("head", "crista", (-.3, 12.15, -3.9), (.3, 12.75, -.9), cobre)
    m.box("head", "testeira", (-1.2, 11.2, -3.75), (1.2, 11.85, -3.25), cobre)
    for sg, lado in ((1, "d"), (-1, "e")):
        m.box("head", "olho_" + lado, (sg * 1.43 - .1, 10.75, -2.95), (sg * 1.43 + .1, 11.05, -2.55), luz("bdf0ff", "ffffff"))
        x0, x1 = sorted((sg * 1.35, sg * 1.75))
        m.box("head", "faixa_" + lado, (x0, 9.35, -1.95), (x1, 11.95, -1.45), cobre)
        x0, x1 = sorted((sg * 1.38, sg * 1.66))
        m.box("head", "queixeira_" + lado, (x0, 9.45, -3.55), (x1, 9.95, -1.9), cobre2)
    m.box("head", "bico", (-.55, 10.0, -4.65), (.55, 11.0, -3.3), cobre)
    m.box("head", "bico_ponta", (-.33, 9.65, -5.45), (.33, 10.45, -4.55), cobre2)
    m.box("head", "bico_baixo", (-.4, 9.5, -4.1), (.4, 10.1, -3.25), patina("7e4a30", "3f7d68", 9, .2))

    # asas fechadas: degraus de penas caindo para trás, pontas creme
    for sg, lado in ((1, "d"), (-1, "e")):
        n = "dobrada_" + lado
        piv = (sg * 2.7, 7.9, -.5)
        m.bone(n, "body", piv)
        for nome, xa, xb, y0, y1, z0, z1, pint in (("ombro", 2.25, 3.4, 6.5, 8.75, -1.7, 1.2, pena2),
                                                   ("cober", 2.35, 3.2, 6.85, 8.15, 1.0, 2.9, pena),
                                                   ("cober2", 2.3, 3.28, 5.7, 7.0, .2, 2.6, mott("374762", 1.3, 8)),
                                                   ("rem0", 2.3, 2.95, 7.0, 7.85, 2.6, 6.0, pontas(pena, osso, .55)),
                                                   ("rem1", 2.38, 3.08, 6.05, 7.05, 2.3, 5.6, pontas(pena, osso, .52)),
                                                   ("rem2", 2.3, 2.9, 5.15, 6.15, 1.9, 4.8, pontas(breu, osso, .5))):
            x0, x1 = sorted((sg * xa, sg * xb))
            inclinado(n, f"{n}_{nome}", (x0, y0 - .15, z0 + .5), (x1, y1 - .15, z1 + .3), pint, 46, piv)

    # asas abertas (só no voo e no chamado): braço em três degraus e rêmiges soltas
    for sg, n in ((1, "wingR"), (-1, "wingL")):
        m.bone(n, "body", (sg * 2.2, 7.9, -.6))
        m.bone(n + "2", n, (sg * 5.6, 7.9, -.6))

        def placa(bone, nome, a, b, y, z0, z1, pint):
            x0, x1 = sorted((sg * a, sg * b))
            m.box(bone, f"{n}_{nome}", (x0, y - .25, z0), (x1, y + .25, z1), pint)

        def pluma(f, u, v, W, H, sg=sg):
            frente = v / max(1, H - 1) if f == "up" else 1 - v / max(1, H - 1)
            if f in ("up", "down"):
                return (osso if frente > .62 else pena)(f, u, v, W, H)
            return pena(f, u, v, W, H)
        placa(n, "a", 2.0, 4.0, 8.0, -1.9, .9, pena2)
        placa(n, "b", 3.8, 5.8, 8.09, -1.7, .6, pena2)
        placa(n, "r0", 2.1, 3.9, 7.8, .5, 3.2, pluma)
        placa(n, "r1", 3.8, 5.7, 7.87, .3, 3.8, pluma)
        placa(n + "2", "c", 5.6, 7.6, 8.0, -1.4, .4, pena)
        placa(n + "2", "r2", 5.6, 7.2, 7.8, .1, 3.6, pluma)
        placa(n + "2", "r3", 7.1, 8.6, 7.9, -.8, 2.8, pluma)
        placa(n + "2", "r4", 8.4, 9.8, 7.99, -1.2, 1.6, pontas(breu, osso, .35))
    for i, (x, y, z1) in enumerate(((-1.0, 4.1, 8.6), (0, 4.5, 9.6), (1.0, 3.95, 8.3))):
        inclinado("tail", f"pena{i}", (x - .55, y, 2.3 - .09 * i), (x + .55, y + .6, z1), pontas(breu, osso, .7), 35, (0, 4.8, 2.3))

    # anel fino de cata-vento, centrado atrás da cabeça; gira em torno do próprio centro
    cx, cy, cz = 0.0, 11.5, 1.2
    m.bone("vento", "body", (cx, cy, cz), rest=(0, -20, 0))  # o anel encara um pouco de lado, como no concept
    m.bone("anel", "vento", (cx, cy, cz))

    def barra(nome, ang, r, comp, larg, fundo, pint):
        t = math.radians(ang)
        px, py = cx + r * C(t), cy + r * S(t)
        m.box("anel", nome, (px - comp / 2, py - larg / 2, cz - fundo), (px + comp / 2, py + larg / 2, cz + fundo), pint,
              rot=[0, 0, ang], pivot=[px, py, cz])
    for R, qtd, larg, fundos, pint, pre in ((4.05, 16, .5, (.3, .23), cobre, "aro"), (2.95, 12, .42, (.2, .14), cobre2, "aro2")):
        comp = 2 * (R + larg / 2) * math.tan(math.pi / qtd)
        for i in range(qtd):
            t = TAU * i / qtd
            px, py = cx + R * C(t), cy + R * S(t)
            d, w = fundos[i % 2], larg - .06 * (i % 2)
            m.box("anel", f"{pre}{i}", (px - comp / 2, py - w / 2, cz - d), (px + comp / 2, py + w / 2, cz + d), pint,
                  rot=[0, 0, math.degrees(t) + 90], pivot=[px, py, cz])
    for i, ang in enumerate((90, 180, 0)):
        barra(f"haste{i}", ang, 4.15, 2.9, .38, .36, cobre)
        barra(f"no{i}", ang, 5.05, .75, .95, .26, cobre)
        barra(f"bico{i}", ang, 5.8, .9, .28, .18, cobre2)

    def asas(p, aberta, bate=0.0, ponta=0.0, sobe=0.0):
        """troca as asas fechadas pelas abertas (escala 0 esconde) e bate as abertas."""
        for sg, lado, n in ((1, "d", "wingR"), (-1, "e", "wingL")):
            p[n] = {"s": [aberta] * 3, "r": [0, sg * -8, sg * (bate + sobe)]}
            p[n + "2"] = {"r": [0, 0, sg * ponta]}
            p["dobrada_" + lado] = {"s": [1 - aberta] * 3}
        return p

    def idle(k):
        # pousada: olha em volta, ajeita as asas e a cauda; o anel gira devagar
        a = TAU * k
        olha = trecho(k, (0, 0), (.12, 0), (.18, 1), (.4, 1), (.46, -1), (.68, -1), (.74, 0))
        bica = trecho(k, (.78, 0), (.82, 1), (.86, 0), (.9, 1), (.94, 0))
        p = {"body": {"p": [0, .12 * S(a * 3), 0]}, "head": {"r": [-20 * bica + 2 * S(a * 3), 24 * olha, 6 * olha]},
             "tail": {"r": [7 * trecho(k, (.5, 0), (.54, 1), (.58, -.5), (.62, 1), (.66, 0)), 0, 0]},
             "anel": {"r": [0, 0, -360 * k]}}
        asas(p, 0)
        mexe = trecho(k, (.56, 0), (.6, 1), (.64, 0), (.68, 1), (.72, 0))
        for sg, lado in ((1, "d"), (-1, "e")):
            p["dobrada_" + lado]["r"] = [0, sg * 7 * mexe, sg * 9 * mexe]
        return p

    def move(k):
        a = TAU * k
        w = S(a * 2)
        p = {"body": {"p": [0, -.7 * w, 0], "r": [-28, 0, 3 * S(a)]}, "head": {"r": [26, 0, 0]},
             "tail": {"r": [-14 - 7 * w, 0, 0]}, "pata_d": {"r": [-48, 0, 0]}, "pata_e": {"r": [-48, 0, 0]},
             "anel": {"r": [0, 0, -360 * k]}, "vento": {"r": [18, 0, 0]}}
        return asas(p, 1, 38 * w, 24 * S(a * 2 - 1.2), 8)

    def act(k):
        # abre as asas, joga a cabeça para trás e grasna; o anel dispara
        e = trecho(k, (0, 0), (.25, -.3), (.5, 1), (.75, 1), (1, 0))
        p = {"body": {"p": [0, 1.2 * e, 0], "r": [8 * e, 0, 0]},
             "head": {"r": [trecho(k, (0, 0), (.3, -18), (.5, 30), (.6, 10), (.7, 28), (1, 0)), 0, 0]},
             "tail": {"r": [-10 * e, 0, 0]}, "anel": {"r": [0, 0, -720 * suave(k)], "s": [1 + .18 * max(0, e)] * 3}}
        # asas abertas do começo ao fim: serve no ar e pousada (a mistura do controlador abre e fecha)
        return asas(p, 1, 14 * S(k * TAU * 2), 18 * S(k * TAU * 2 - 1), 34 * max(0, e))

    def queda(k):
        e = suave(k / .8)
        p = {"root": {"p": [3 * S(math.pi * e), 3.0 * S(math.pi * e) + 2.2 * e, 0]}, "body": {"r": [-20 * e, 30 * S(math.pi * e), 78 * e]},
             "head": {"r": [-25 * e, 0, 18 * e]}, "tail": {"r": [20 * e, 0, 0]}, "pata_d": {"r": [40 * e, 0, 0]}, "pata_e": {"r": [18 * e, 0, 0]},
             "anel": {"r": [0, 0, -200 * suave(k)]}, "vento": {"r": [50 * e, 0, 0], "p": [0, -2.0 * e, 1.0 * e]}}
        return asas(p, 1, 40 * S(k * 22) * (1 - e), 0, -20 * e)

    desencosta(m)
    clipe(m, "idle", 6.0, "loop", idle)
    clipe(m, "move", 1.0, "loop", move)
    clipe(m, "act", .75, "hold", act)
    clipe(m, "queda", .875, "hold", queda)
    return m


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


# ================================================================ Trinco (corvo de chapéu torto, com a chave na pata)
# alvo: docs/concept/v1553/familiar_passaro_1.webp, a ave do meio
CLIPES_PASSARO = ("idle", "move", "act", "queda", "ombro", "grasna", "pouso")


def passaro():
    m = K.Rig("fam_passaro")
    m.bone("root", None, (0, 0, 0))
    m.bone("body", "root", (0, 2.6, 0))
    m.bone("head", "body", (0, 5.8, -1.2))
    m.bone("bico_baixo", "head", (0, 6.0, -3.3))
    m.bone("chapeu", "head", (0, 8.7, -1.6))
    m.bone("tail", "body", (0, 3.2, 2.2))
    pena, pena2, breu = mott("1d2739", 0.8, 1), mott("28354b", 0.8, 2), mott("131a28", 0.7, 3)
    bico, bico2 = mott("454e61", 0.8, 4), mott("30384a", 0.8, 5)
    perna = mott("525c74", 0.8, 6)
    aba, copa, copa2 = mott("3a2734", 0.9, 7), mott("33222f", 0.9, 8), mott("241823", 0.8, 9)
    ferro, latao, latao2 = mott("80848b", 1.0, 10), mott("8c8660", 0.8, 11), mott("605b41", 0.8, 12)
    olho = luz("e8a41c", "f7c443", 3)

    # pernas e pés: três dedos para a frente e um para trás; não sobem com o corpo
    for sg, lado in ((1, "d"), (-1, "e")):
        n, x = "pata_" + lado, sg * 1.15
        m.bone(n, "root", (x, 2.6, 0.1))
        m.box(n, n + "_coxa", (x - .65, 1.7, -.6), (x + .65, 2.9, .7), breu)
        m.box(n, n + "_canela", (x - .35, .4, -.35), (x + .35, 1.8, .35), perna)
        for i, dx in enumerate((-.62, 0, .62)):
            m.box(n, f"{n}_dedo{i}", (x + dx - .27, 0, -1.75 - (.3 if i == 1 else 0)), (x + dx + .27, .55, .2), perna)
        m.box(n, n + "_tras", (x - .25, .06, .15), (x + .25, .6, 1.3), perna)

    # corpo cheio, de peito para cima
    piv = (0, 3.9, 0)

    def t(bone, nome, frm, to, pint, ang=20, p=piv):
        m.box(bone, nome, frm, to, pint, rot=[ang, 0, 0], pivot=p)
    t("body", "tronco", (-2.2, 2.45, -2.25), (2.2, 5.7, 2.2), pena)
    t("body", "dorso", (-1.85, 5.45, -1.2), (1.85, 6.2, 2.0), pena2)
    t("body", "garupa", (-1.55, 2.7, 1.9), (1.55, 4.8, 3.2), breu)
    m.box("body", "peito", (-1.95, 2.9, -2.8), (1.95, 5.3, -1.1), trapo(pena2, 91, 2))
    m.box("body", "ventre", (-1.7, 2.05, -2.0), (1.7, 3.0, 1.0), trapo(breu, 92, 2))
    m.box("body", "pescoco", (-1.5, 5.0, -2.45), (1.5, 6.4, .2), pena)

    # cabeça grande, olhos amarelos nas quinas
    m.box("head", "cabeca", (-1.95, 5.9, -3.2), (1.95, 8.9, .3), pena)
    m.box("head", "nuca", (-1.6, 5.7, .1), (1.6, 8.4, .75), breu)
    m.box("head", "papo", (-1.3, 5.45, -2.9), (1.3, 6.1, -.6), pena2)
    for sg, lado in ((1, "d"), (-1, "e")):
        x0, x1 = sorted((sg * 1.05, sg * 2.2))
        m.box("head", "olho_" + lado, (x0, 7.0, -3.45), (x1, 8.15, -2.3), olho)
        x0, x1 = sorted((sg * 1.0, sg * 2.3))
        m.box("head", "sobr_" + lado, (x0, 8.15, -3.55), (x1, 8.65, -2.1), breu)
    m.box("head", "bico_raiz", (-.75, 6.25, -4.3), (.75, 7.35, -3.1), bico)
    m.box("head", "bico", (-.6, 6.1, -5.45), (.6, 6.95, -4.25), bico)
    m.box("head", "bico_ponta", (-.45, 5.55, -6.2), (.45, 6.55, -5.35), bico2)
    m.box("bico_baixo", "bico_baixo", (-.5, 5.55, -4.9), (.5, 6.18, -3.1), bico2)

    # chapéu pontudo e torto: aba larga, três degraus e a ponta que dobra para trás
    m.box("chapeu", "aba", (-3.15, 8.75, -4.35), (3.15, 9.35, 1.05), aba)
    m.box("chapeu", "aba_borda", (-2.55, 8.6, -4.75), (2.55, 9.05, -4.3), aba)
    m.box("chapeu", "copa0", (-2.05, 9.3, -3.0), (2.05, 10.4, .35), copa)
    m.box("chapeu", "fita", (-2.12, 9.35, -3.07), (2.12, 9.8, .42), copa2)
    m.box("chapeu", "copa1", (-1.6, 10.35, -2.4), (1.4, 11.45, .3), copa)
    m.box("chapeu", "copa2", (-1.25, 11.4, -1.7), (.85, 12.4, .45), copa2)
    m.bone("ponta", "chapeu", (-.2, 12.3, -.5))
    m.box("ponta", "ponta0", (-1.0, 12.25, -1.0), (.45, 13.2, .9), copa)
    m.box("ponta", "ponta1", (-1.35, 12.35, .7), (-.1, 13.05, 2.0), copa)
    m.box("ponta", "ponta2", (-1.55, 11.45, 1.75), (-.6, 12.5, 2.5), copa2)

    # asas fechadas: ombro redondo e penas em degraus, passando da garupa
    for sg, lado in ((1, "d"), (-1, "e")):
        n = "dobrada_" + lado
        p = (sg * 2.3, 5.2, -.6)
        m.bone(n, "body", p)
        for nome, xa, xb, y0, y1, z0, z1, pint in (
                ("ombro", 2.05, 3.15, 3.45, 5.75, -1.55, .85, pena2), ("ombro_a", 2.1, 2.95, 5.6, 6.15, -1.1, .45, pena2),
                ("ombro_b", 2.1, 3.0, 2.95, 3.55, -1.05, .5, pena2), ("cober", 2.15, 2.85, 3.25, 5.35, .7, 2.55, pena),
                ("rem0", 2.0, 2.65, 3.55, 4.55, 2.4, 4.5, pontas(pena, pena2, .5)),
                ("rem1", 2.1, 2.8, 2.7, 3.6, 2.0, 5.2, pontas(breu, pena2, .6)),
                ("rem2", 2.0, 2.6, 2.1, 2.8, 1.5, 3.8, breu)):
            x0, x1 = sorted((sg * xa, sg * xb))
            t(n, f"{n}_{nome}", (x0, y0, z0), (x1, y1, z1), pint, 14, p)

    # rabo curto em três penas
    for i, (x, y, z1) in enumerate(((-.85, 2.55, 5.3), (0, 2.85, 6.0), (.85, 2.45, 5.1))):
        t("tail", f"rabo{i}", (x - .5, y, 2.3 - .09 * i), (x + .5, y + .65, z1), pontas(breu, pena, .55), 12, (0, 3.2, 2.3))

    # asas abertas (voo): braço largo, cotovelo e quatro dedos de pena soltos
    for sg, n in ((1, "wingR"), (-1, "wingL")):
        m.bone(n, "body", (sg * 1.9, 5.0, -.6))
        m.bone(n + "2", n, (sg * 5.6, 5.0, -.6))

        def placa(bone, nome, a, b, y, z0, z1, pint, e=.6):
            x0, x1 = sorted((sg * a, sg * b))
            m.box(bone, f"{n}_{nome}", (x0, y - e / 2, z0), (x1, y + e / 2, z1), pint)
        placa(n, "braco", 1.8, 5.8, 5.15, -1.8, .2, pena2, .75)
        placa(n, "cob", 2.0, 5.7, 5.0, 0, 2.0, pena)
        placa(n, "rem0", 2.3, 3.9, 4.9, 1.8, 3.6, breu, .45)
        placa(n, "rem1", 3.85, 5.7, 4.93, 1.8, 4.2, pena, .45)
        placa(n + "2", "osso", 5.5, 8.2, 5.1, -1.55, .15, pena2, .65)
        placa(n + "2", "meio", 5.6, 7.9, 4.96, .05, 2.4, pena)
        placa(n + "2", "d0", 7.8, 11.0, 5.02, -1.5, -.3, pena2, .4)
        placa(n + "2", "d1", 7.7, 11.6, 4.94, -.15, 1.0, pena, .4)
        placa(n + "2", "d2", 7.5, 10.8, 4.9, 1.15, 2.3, breu, .4)
        placa(n + "2", "d3", 6.4, 9.3, 4.86, 2.25, 3.4, pena, .4)

    # a corrente e a chave penduradas na pata esquerda, por fora dos dedos
    m.bone("chave", "pata_e", (-1.15, .75, -1.75))
    m.bone("chave2", "chave", (-1.15, -1.35, -3.45))
    m.box("pata_e", "anel_pata", (-1.65, .55, -.6), (-.65, 1.0, .5), ferro)
    m.box("chave", "elo0", (-1.3, .25, -3.50), (-1.0, .75, -1.55), ferro)
    m.box("chave", "elo1", (-1.45, -.35, -3.60), (-.85, .3, -3.30), ferro)
    m.box("chave", "elo2", (-1.3, -.95, -3.65), (-1.0, -.3, -3.25), ferro)
    m.box("chave", "elo3", (-1.45, -1.45, -3.60), (-.85, -.9, -3.30), ferro)
    for nome, xa, xb, ya, yb in (("arco_cima", -1.95, -.35, -1.9, -1.4), ("arco_baixo", -1.95, -.35, -3.1, -2.65),
                                 ("arco_esq", -1.95, -1.5, -2.7, -1.85), ("arco_dir", -.8, -.35, -2.7, -1.85)):
        m.box("chave2", nome, (xa, ya, -3.70), (xb, yb, -3.25), latao)
    m.box("chave2", "haste", (-1.4, -5.1, -3.67), (-.9, -3.05, -3.28), latao)
    m.box("chave2", "dente0", (-.95, -5.1, -3.65), (-.2, -4.65, -3.30), latao2)
    m.box("chave2", "dente1", (-.95, -4.3, -3.65), (-.4, -3.9, -3.30), latao2)

    def asas(p, aberta, bate=0.0, ponta=0.0, sobe=0.0):
        for sg, lado, n in ((1, "d", "wingR"), (-1, "e", "wingL")):
            p[n] = {"s": [aberta] * 3, "r": [0, sg * -6, sg * (bate + sobe)]}
            p[n + "2"] = {"r": [0, 0, sg * ponta]}
            p["dobrada_" + lado] = {"s": [1 - aberta] * 3}
        return p

    def pousado(k, chao):
        a = TAU * k
        # olha para um lado e para o outro, inclina a cabeça, ajeita as penas da asa esquerda e sacode o rabo
        olha = trecho(k, (.06, 0), (.11, 1), (.2, 1), (.25, -1), (.34, -1), (.39, 0))
        tomba = trecho(k, (.42, 0), (.46, 1), (.56, 1), (.6, 0))
        limpa = trecho(k, (.64, 0), (.69, 1), (.84, 1), (.89, 0))
        bica = limpa * abs(S(TAU * k * 14))
        rabo = trecho(k, (.9, 0), (.92, 1), (.94, -.5), (.96, .7), (.98, 0))
        p = {"body": {"p": [0, .14 * S(a * 4), 0]},
             "head": {"r": [-12 * limpa - 9 * bica + 1.5 * S(a * 4), 34 * olha - 78 * limpa, 24 * tomba]},
             "chapeu": {"r": [0, 0, -5 * tomba + 2 * S(a * 2)]}, "ponta": {"r": [4 * S(a * 4), 0, 6 * S(a * 4 + 1)]},
             "tail": {"r": [3 * S(a * 4) + 12 * rabo, 10 * rabo, 0]},
             "bico_baixo": {"r": [-14 * bica, 0, 0]},
             "chave": {"r": [80, 0, 0] if chao else [3 * S(a * 4), 0, 5 * S(a * 3)]},
             "chave2": {"r": [0, 0, 0] if chao else [4 * S(a * 4 - 1), 0, 8 * S(a * 3 - 1)]}}
        asas(p, 0)
        p["dobrada_e"]["r"] = [6 * bica, -16 * limpa, -14 * limpa]
        p["dobrada_d"]["r"] = [0, 6 * rabo, 4 * abs(rabo)]
        return p

    def move(k):
        a = TAU * k
        w = S(a)
        p = {"body": {"p": [0, -.7 * w, 0], "r": [-14, 0, 0]}, "head": {"r": [14, 0, 0]}, "ponta": {"r": [18 + 6 * S(a - 1), 0, 0]},
             "tail": {"r": [-8 - 8 * w, 0, 0]}, "pata_d": {"r": [-34, 0, 0], "p": [0, -.7 * w, 0]},
             "pata_e": {"r": [-34, 0, 0], "p": [0, -.7 * w, 0]}, "chave": {"r": [6 + 8 * S(a - 1), 0, 5 * S(a)]},
             "chave2": {"r": [-10 + 14 * S(a - 2), 0, 0]}}
        return asas(p, 1, 36 * w + 6, 26 * S(a - 1.2))

    def act(k):
        # mergulho de asas erguidas, bicada em 0,3 s e volta a bater
        mergulho = trecho(k, (0, 0), (.3, 1), (.62, 1), (1, 0))
        golpe = trecho(k, (.28, 0), (.4, 1), (.52, -.2), (.66, 0))
        p = {"root": {"p": [0, -1.0 * golpe, -2.4 * golpe]}, "body": {"r": [-30 * mergulho, 0, 0]},
             "head": {"r": [30 * mergulho - 62 * golpe, 0, 0]}, "bico_baixo": {"r": [-30 * trecho(k, (.1, 0), (.3, 1), (.4, 0)), 0, 0]},
             "ponta": {"r": [32 * mergulho, 0, 0]}, "tail": {"r": [22 * mergulho, 0, 0]},
             "pata_d": {"r": [-30 + 70 * golpe, 0, 0]}, "pata_e": {"r": [-30 + 70 * golpe, 0, 0]},
             "chave": {"r": [-28 * mergulho, 0, 0]}, "chave2": {"r": [-20 * mergulho, 0, 0]}}
        return asas(p, 1, 14 * S(TAU * k * 2), 20 * S(TAU * k * 2 - 1), 40 * mergulho)

    def queda(k):
        e = suave(k / .8)
        p = {"root": {"p": [3 * S(math.pi * e), 3.0 * S(math.pi * e) + 1.6 * e, 0]}, "body": {"r": [-16 * e, 24 * S(math.pi * e), 74 * e]},
             "head": {"r": [-20 * e, 0, 20 * e]}, "chapeu": {"r": [0, 0, 24 * e], "p": [-1.6 * e, .6 * S(math.pi * e), 0]},
             "tail": {"r": [20 * e, 0, 0]}, "pata_d": {"r": [46 * e, 0, 0]}, "pata_e": {"r": [20 * e, 0, 0]},
             "chave": {"r": [70 * e, 0, 0]}}
        return asas(p, 1, 40 * S(k * 22) * (1 - e), 0, -18 * e)

    def grasna(k):
        # só cabeça, bico e um pulinho: soma por cima do pousado sem brigar com ele
        abre = trecho(k, (0, 0), (.16, 1), (.3, .1), (.46, 1), (.66, .1), (.78, .7), (.92, 0))
        sobe = trecho(k, (0, 0), (.14, 1), (.8, 1), (1, 0))
        p = {"head": {"r": [22 * sobe + 6 * abre, 0, 0]}, "bico_baixo": {"r": [-34 * abre, 0, 0]},
             "body": {"p": [0, .5 * abre, 0], "r": [6 * sobe, 0, 0]}, "ponta": {"r": [-14 * abre, 0, 0]},
             "tail": {"r": [-14 * abre, 0, 0]}, "chave": {"r": [0, 0, 0]}}
        asas(p, 0)  # sozinho na entidade, as asas abertas continuam escondidas
        return p

    def pouso(k):
        # freia de asas altas, joga os pés para a frente e só então recolhe
        freia = trecho(k, (0, 1), (.62, 1), (.8, 0))
        aberta = 1 if k < .72 else 0
        p = {"root": {"p": [0, trecho(k, (0, 1.6), (.65, 0), (.8, -.45), (1, 0)), 0]}, "body": {"r": [20 * freia, 0, 0]},
             "head": {"r": [-16 * freia, 0, 0]}, "tail": {"r": [-26 * freia, 0, 0]}, "ponta": {"r": [-12 * freia, 0, 0]},
             "pata_d": {"r": [36 * freia, 0, 0]}, "pata_e": {"r": [36 * freia, 0, 0]}, "chave": {"r": [24 * freia, 0, 0]}}
        return asas(p, aberta, 18 * S(k * 26) * freia, -12 * freia, 30 * freia)

    desencosta(m)
    clipe(m, "idle", 8.0, "loop", lambda k: pousado(k, True))
    clipe(m, "move", .5, "loop", move)
    clipe(m, "act", .75, "hold", act)
    clipe(m, "queda", .875, "hold", queda)
    clipe(m, "ombro", 8.0, "loop", lambda k: pousado(k, False))
    clipe(m, "grasna", .875, "hold", grasna)
    clipe(m, "pouso", .5, "hold", pouso)
    return encolhe(m, .8)


MODELOS = (lobo, lume, vigia, gralha, servo, passaro)


def main():
    so = sys.argv[1:]
    for fn in MODELOS:
        if so and fn.__name__ not in so:
            continue
        # a Cria usa 3 px por unidade (estrelas pequenas) e precisa de um atlas maior
        K.SIZE = D.SIZE = 512 if fn is lobo else 256
        K.write(fn(), CLIPES_PASSARO if fn is passaro else CLIPES)


if __name__ == "__main__":
    main()
