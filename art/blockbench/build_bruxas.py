#!/usr/bin/env python3
"""As três moradoras das casas de bruxa: Zulmira (casa torta), Vó Candeia (toco; figura 6 de
docs/concept/folha_irma_hag.jpg) e Taboa (palafita). Só Candeia usa chapéu pontudo.

Frente = -Z, direita da personagem = +X. Clipes: idle (parado), falar e mexer (o caldeirão).
Rodar: (ulimit -S -v 3000000; /usr/bin/python3 art/blockbench/build_bruxas.py)
"""
import math
import sys

sys.dont_write_bytecode = True
import bandidos_kit as K
import build_dis_desbotados as D
from build_dis_desbotados import FACES, folds, hexc, mott, per, pix, rnd, tone

TAU = 2 * math.pi
S, C = math.sin, math.cos
CLIPES = ("idle", "falar", "mexer")


def luz(a, b):
    a, b = hexc(a), hexc(b)

    def p(f, u, v, W, H):
        return (b if f == "up" or v == 0 else a, True)
    return p


def trapo(base, seed=0, fundo=5):
    """barra esfarrapada em dentes de 2 px"""
    def p(f, u, v, W, H):
        if f == "down":
            return None
        c = base(f, u, v, W, H)
        if f == "up":
            return c
        col = (u if f in ("north", "east") else W - 1 - u) // 2
        d = int(rnd(col, f in ("east", "west"), seed) * (min(fundo, H - 1) + 1))
        if v >= H - d:
            return None
        return tone(c, -.22) if v >= H - d - 1 else c
    return p


def barra(base, cor, alt=2):
    cor = hexc(cor)

    def p(f, u, v, W, H):
        if f not in ("up", "down") and v >= H - alt:
            return tone(cor, -.15 if v == H - 1 else (.12 if (u // 2) % 2 else 0))
        return base(f, u, v, W, H)
    return p


def listras(a, b, passo=4):
    a, b = hexc(a), hexc(b)

    def p(f, u, v, W, H):
        c = a if (v // passo) % 2 else b
        return tone(c, -.3 if f == "down" else .12 if f == "up" else -.1 if W > 2 and u in (0, W - 1) else 0)
    return p


def palha(a, b):
    a, b = hexc(a), hexc(b)

    def p(f, u, v, W, H):
        c = a if (u // 2 + v // 2) % 2 else b
        return tone(c, -.3 if f == "down" else .14 if f == "up" else 0)
    return p


def cogumelo_capa(h, seed=0):
    c, pinta = hexc(h), hexc("f2e7cf")

    def p(f, u, v, W, H):
        if f == "down":
            return hexc("d9c9a6")
        if rnd(u // 2, v // 2, seed, FACES.index(f)) < .18:
            return pinta
        return tone(c, .12 if f == "up" else -.18 if v >= H - 1 else 0)
    return p


def rosto(linhas, pele, extra):
    pal = dict(extra)
    linhas = [r.replace("s", ".") for r in linhas]           # "s" = pele (o material de base)
    return per(mott(pele, .5), north=pix(linhas, pal, mott(pele, .5)))


def esqueleto(m, quadril, pescoco, ombro_x, ombro_y, cot_y, mao_y, perna_x, inclina=0):
    m.bone("root", None, (0, 0, 0))
    m.bone("body", "root", (0, quadril, 0), rest=(-inclina, 0, 0))
    m.bone("head", "body", (0, pescoco, 0), rest=(inclina * .8, 0, 0))
    for lado, s in (("right", 1), ("left", -1)):
        m.bone(lado + "Arm", "body", (s * ombro_x, ombro_y, 0), rest=(inclina, 0, s * 3))
        m.bone(lado + "Forearm", lado + "Arm", (s * ombro_x, cot_y, 0))
        m.bone(lado + "Leg", "root", (s * perna_x, quadril, 0))
    m.bone("colher", "rightForearm", (ombro_x, mao_y, -.5))


def bracos(m, ombro_x, ombro_y, cot_y, mao_y, manga, punho, pele, larg=3.0, dedos=3, boca=True):
    for lado, s in (("right", 1), ("left", -1)):
        x = s * ombro_x
        a, f = lado + "Arm", lado + "Forearm"
        m.cbox(a, lado + "_ombro", (x, ombro_y - .6, 0), (larg + .8, 2.6, larg + .8), manga)
        m.box(a, lado + "_braco", (x - larg / 2, cot_y, -larg / 2), (x + larg / 2, ombro_y - 1.5, larg / 2), manga)
        m.box(f, lado + "_antebraco", (x - larg / 2 + .2, mao_y + 1.5, -larg / 2 + .2), (x + larg / 2 - .2, cot_y + .4, larg / 2 - .2), pele)
        if boca:
            m.box(f, lado + "_boca", (x - larg / 2 - .5, cot_y - 2.8, -larg / 2 - .5), (x + larg / 2 + .5, cot_y + .2, larg / 2 + .5), punho)
        m.box(f, lado + "_mao", (x - 1.3, mao_y - .6, -1.1), (x + 1.3, mao_y + 1.6, 1.1), pele)
        for i in range(dedos):
            dx = -1.25 + i * (1.75 / max(1, dedos - 1))
            m.box(f, f"{lado}_dedo{i}", (x + dx, mao_y - 2.2, -1.05), (x + dx + .7, mao_y - .5, -.3), pele)
        px = x - s * 1.55
        m.box(f, lado + "_polegar", (px - .35, mao_y - .8, -1.2), (px + .35, mao_y + .9, -.4), pele)


def colher(m, x, y, cabo, concha, comp=10.0):
    m.box("colher", "colher_cabo", (x - .45, y - comp, -.95), (x + .45, y + 3.5, -.05), cabo)
    m.box("colher", "colher_no", (x - .7, y + 3.0, -1.2), (x + .7, y + 4.2, .2), cabo)
    m.box("colher", "colher_concha", (x - 1.4, y - comp - 2.4, -1.4), (x + 1.4, y - comp, .4), concha)


# ---------------------------------------------------------------- clipes
def clipe(m, nome, dura, fn):
    m.clips[nome] = (dura, "loop", [(t, fn(t / dura), {}) for t in K.times(dura)])


def clipes(m, extra, inclina=0, mexe_frente=62, mexe_cot=34, curva=12):
    def idle(k):
        a = TAU * k
        p = {"body": {"p": [0, .22 * S(a), 0], "r": [-1.2 * S(a), 0, 0]},
             "head": {"r": [1.5 * S(a + 1), 6 * S(a), 2 * S(a + .5)]},
             "rightArm": {"r": [6 + 2 * S(a + .4), 0, 1.5 * S(a)]}, "rightForearm": {"r": [10 + 2 * S(a), 0, 0]},
             "leftArm": {"r": [2 * S(a + 1.2), 0, -1.5 * S(a)]}, "leftForearm": {"r": [8 + 3 * S(a + .8), 0, 0]},
             "colher": {"r": [-16, 0, 0]}}
        extra(p, a, "idle")
        return p

    def falar(k):
        a = TAU * k
        p = {"body": {"p": [0, .2 * S(2 * a), 0], "r": [2 * S(a), 3 * S(a), 0]},
             "head": {"r": [7 * S(2 * a), 9 * S(a + .6), 4 * S(a)]},
             "leftArm": {"r": [42 + 12 * S(a), 0, -14 - 6 * S(2 * a)]}, "leftForearm": {"r": [48 + 18 * S(2 * a + 1), 0, 0]},
             "rightArm": {"r": [14 + 6 * S(a + 2), 0, 6]}, "rightForearm": {"r": [28 + 8 * S(2 * a), 0, 0]},
             "colher": {"r": [-34, 0, 0]}}
        extra(p, a, "falar")
        return p

    def mexer(k):
        a = TAU * k
        br = mexe_frente + 7 * S(a)
        cot = mexe_cot - 7 * S(a)
        giro = 9 * C(a)
        p = {"body": {"r": [-curva - 2 * S(a), 4 * C(a), 0]},
             "head": {"r": [-10 + 2 * S(a), -4 * C(a), 0]},
             "rightArm": {"r": [br, 0, -10 + giro]}, "rightForearm": {"r": [cot, 0, 0]},
             "leftArm": {"r": [34 + 2 * S(a), 0, 4]}, "leftForearm": {"r": [42, 0, 0]},
             # a colher fica quase a prumo dentro do caldeirão, girando com a mão
             "colher": {"r": [-(br + cot + inclina - curva) + 14 + 6 * S(a), 0, -giro * .6]}}
        extra(p, a, "mexer")
        return p

    clipe(m, "idle", 2.5, idle)
    clipe(m, "falar", 1.75, falar)
    clipe(m, "mexer", 2.0, mexer)


# ================================================================ Zulmira: alta, magra, ameixa e mostarda
def zulmira():
    m = D.Model("bruxa_zulmira")
    ameixa, escuro, mostarda = "5b2a55", "33173a", "b8862b"
    pele, cabelo, mecha = "d8b79a", "1f1822", "cfc6d8"
    vestido, saia, xale = folds(ameixa, 3), folds(ameixa, 1), folds(mostarda, 5)
    P = mott(pele, .5)
    esqueleto(m, 17, 29, 4.6, 27, 21, 15.5, 1.4)
    for lado, s in (("right", 1), ("left", -1)):
        m.box(lado + "Leg", lado + "_perna", (s * 1.4 - .9, 2, -.9), (s * 1.4 + .9, 17, .9), mott(escuro))
        m.box(lado + "Leg", lado + "_sapato", (s * 1.6 - 1.2, 0, -3.2), (s * 1.6 + 1.2, 2, 1.2), mott("241a20"))
        m.box(lado + "Leg", lado + "_bico", (s * 1.6 - .6, .6, -4.6), (s * 1.6 + .6, 1.8, -3.1), mott("241a20"))
    # saia em sino: três panos inclinados em cada lado
    m.box("body", "saia_alta", (-3.4, 12, -2.4), (3.4, 18, 2.4), saia)
    m.box("body", "saia_meio", (-4.3, 6.5, -3.1), (4.3, 12.4, 3.1), folds(ameixa, 2))
    m.box("body", "saia_barra", (-5.3, 1.2, -3.9), (5.3, 6.9, 3.9), barra(folds(ameixa, 4), mostarda, 2))
    for s, n in ((1, "d"), (-1, "e")):
        m.cbox("body", f"pano_{n}", (s * 4.3, 8.5, 0), (1.2, 14, 4.6), folds(escuro, 2), rot=(0, 0, s * 11))
    m.cbox("body", "avental", (0, 9.6, -3.75), (3.8, 14, .5), trapo(folds("7a5a2a", 1), 4, 4), rot=(8, 0, 0))
    m.cbox("body", "cauda", (0, 6, 4.0), (5.6, 11, .8), trapo(folds(escuro, 0), 7, 5), rot=(-10, 0, 0))
    m.box("body", "cinto", (-3.7, 17, -2.7), (3.7, 18.6, 2.7), mott("3a2418"))
    m.box("body", "fivela", (-.9, 16.9, -3.1), (.9, 18.7, -2.6), mott("e3b847"))
    for i, (x, c) in enumerate(((-2.8, "7fd47a"), (2.0, "d86a8a"), (3.1, "74b8e0"))):
        m.box("body", f"frasco{i}", (x - .6, 14.4, -3.3), (x + .6, 16.4, -2.5), luz(c, "eafff0") if i == 0 else mott(c, .7))
        m.box("body", f"rolha{i}", (x - .3, 16.4, -3.1), (x + .3, 17.1, -2.7), mott("8a5c34"))
    m.box("body", "cintura", (-2.7, 18.4, -1.8), (2.7, 22, 1.8), vestido)
    m.box("body", "peito", (-3.4, 21.6, -2.2), (3.4, 27.6, 2.2), vestido)
    m.box("body", "renda", (-1.0, 21.8, -2.55), (1.0, 27, -2.15), listras(escuro, "8d5a86", 2))
    # xale mostarda em V, com franja
    m.box("body", "xale_ombros", (-4.8, 25.2, -2.7), (4.8, 27.9, 2.8), xale)
    for s, n in ((1, "d"), (-1, "e")):
        m.cbox("body", f"xale_{n}", (s * 2.3, 23.2, -2.65), (1.9, 6.4, .6), trapo(xale, 2 + s, 3), rot=(0, 0, s * 24))
    m.box("body", "xale_costas", (-3.8, 20.4, 2.3), (3.8, 25.6, 2.9), trapo(xale, 9, 5))
    m.box("body", "broche", (-.8, 25.4, -3.1), (.8, 27, -2.6), luz("5fe08a", "c8ffd8"))
    # gola alta atrás da cabeça
    m.cbox("body", "gola_tras", (0, 30, 2.5), (7.4, 5.4, .7), barra(folds(escuro, 1), mostarda, 1), rot=(14, 0, 0))
    for s, n in ((1, "d"), (-1, "e")):
        m.cbox("body", f"gola_{n}", (s * 3.6, 29.2, .7), (.7, 4, 3.4), folds(escuro, 3), rot=(0, 0, -s * 16))
    bracos(m, 4.6, 27, 21, 15.5, vestido, barra(folds(escuro, 2), mostarda, 1), P, 2.6, 4)
    m.box("body", "pescoco", (-1.1, 27.4, -1.1), (1.1, 29.6, 1.1), P)
    face = ["hhhhhhhhhhhh", "hhhssssssmhh", "hsssssssssmh", "sbbbsssssbbs", "swigssssgiws", "swwssssssWws", "ssssssssssss", "srssssssssrs",
            "sssssssssss.", "sssslllLssss", "ssssssssssss", "ssssssssssss"]
    face = [r.replace(".", "s").replace("W", "w").replace("L", "l") for r in face]
    m.box("head", "cabeca", (-3, 29, -3), (3, 35, 3), rosto(face, pele, {"h": cabelo, "m": mecha, "b": "2a1a22", "w": "f4f0ee", "i": "2f8f4e", "g": "10241a", "r": "c98a86", "l": "7a2440"}))
    m.box("head", "nariz", (-.55, 31, -4.3), (.55, 33.2, -2.9), P)
    m.box("head", "nariz_ponta", (-.45, 30.6, -4.7), (.45, 31.6, -3.9), P)
    m.box("head", "queixo", (-1, 28.7, -3.2), (1, 29.6, -2.2), P)
    C_, M_ = mott(cabelo), mott(mecha)
    m.box("head", "cab_topo", (-3.4, 34.4, -3.1), (3.4, 36, 3.4), C_)
    m.box("head", "cab_tras", (-3.4, 28.6, 2.4), (3.4, 34.6, 3.8), C_)
    for s, n in ((1, "d"), (-1, "e")):
        m.box("head", f"cab_lado_{n}", (s * 3.35 - .5, 30, -1.8), (s * 3.35 + .5, 34.6, 3.2), C_)
        m.box("head", f"madeixa_{n}", (s * 3.1 - .45, 27.4, -3.3), (s * 3.1 + .45, 34, -2.5), M_ if s > 0 else C_)
    m.box("head", "coque1", (-2.6, 35.8, -1.2), (2.6, 38.4, 3.6), C_)
    m.box("head", "coque2", (-2.0, 38.2, -.4), (2.0, 40.4, 3.0), C_)
    m.box("head", "coque3", (-1.2, 40.2, .4), (1.2, 41.6, 2.4), C_)
    m.cbox("head", "mecha_coque", (1.5, 38.2, -.6), (.9, 5.2, .7), M_, rot=(20, 0, -14))
    for s, n in ((1, "d"), (-1, "e")):
        m.cbox("head", f"agulha_{n}", (s * 1.4, 39.4, 1.4), (9.4, .5, .5), mott("e8dcc0"), rot=(0, 0, s * 32))
        m.box("head", f"conta_{n}", (s * 5.2 - .7, 41.3, .7), (s * 5.2 + .7, 42.7, 2.1), luz("5fe08a", "c8ffd8") if s > 0 else mott(mostarda))
        m.box("head", f"brinco_{n}", (s * 3.4 - .35, 29.4, -.6), (s * 3.4 + .35, 30.8, .1), mott("e3b847"))
    # o corvo no ombro esquerdo
    preto, brilho = mott("1b1826"), mott("2c2a48")
    m.bone("corvo", "body", (-5.4, 28.4, .2))
    m.box("corvo", "corvo_corpo", (-6.6, 29, -1.2), (-4.4, 31.4, 1.8), preto)
    m.box("corvo", "corvo_peito", (-6.3, 29.2, -1.7), (-4.7, 30.8, -1.1), brilho)
    m.box("corvo", "corvo_cabeca", (-6.4, 31.2, -1.9), (-4.6, 33, -.1), per(preto, north=pix(["yKKy", "KKKK"], {"y": "ffd24a", "K": "1b1826"}, preto, "y")))
    m.box("corvo", "corvo_bico", (-5.9, 31.4, -3.4), (-5.1, 32.2, -1.8), mott("6b6470"))
    m.box("corvo", "corvo_cauda", (-6.2, 29.4, 1.6), (-4.8, 30.2, 4.4), brilho)
    for s, n in ((1, "d"), (-1, "e")):
        m.box("corvo", f"corvo_asa_{n}", (-5.5 + s * 1.2 - .35, 29.2, -.8), (-5.5 + s * 1.2 + .35, 31, 2.6), brilho)
        m.box("corvo", f"corvo_pe_{n}", (-5.5 + s * .6 - .2, 28, -.3), (-5.5 + s * .6 + .2, 29.1, .2), mott("6b6470"))
    colher(m, 4.6, 15.5, mott("7a4f2a"), mott("8d6236"), 8)

    def extra(p, a, clip):
        p["corvo"] = {"r": [6 * S(a * 2), 22 * S(a + 2) if clip != "mexer" else 8 * S(a), 0], "p": [0, .25 * max(0, S(a * 3)), 0]}

    clipes(m, extra, 0, 60, 30, 10)
    return m


# ================================================================ Vó Candeia: corcunda, musgo, chapéu de cogumelos e velas
def candeia():
    m = D.Model("bruxa_candeia")
    musgo, musgo2, couro = "4a5a2c", "33401f", "5a3a22"
    pele, cab, chap = "b9a08a", "b8b6ac", "4a352a"
    P = mott(pele, .7)
    tun = folds(musgo, 2)
    esqueleto(m, 12, 23.5, 5.0, 21.5, 15.5, 9.5, 2.1, inclina=16)
    for lado, s in (("right", 1), ("left", -1)):
        m.box(lado + "Leg", lado + "_coxa", (s * 2.1 - 1.2, 7, -1.4), (s * 2.1 + 1.2, 13, 1.0), mott("7d6a58"))
        m.box(lado + "Leg", lado + "_canela", (s * 2.3 - .9, 2, -.6), (s * 2.3 + .9, 7.4, 1.2), P)
        m.box(lado + "Leg", lado + "_bota", (s * 2.3 - 1.5, 0, -2.8), (s * 2.3 + 1.5, 2.4, 1.6), mott("4a3320"))
        m.box(lado + "Leg", lado + "_sola", (s * 2.3 - 1.6, 0, -3.5), (s * 2.3 + 1.6, .9, -2.7), mott("2e2014"))
    m.box("body", "saia", (-4.2, 8, -2.6), (4.2, 13.4, 2.8), trapo(folds(musgo2, 1), 3, 6))
    m.box("body", "saia_tras", (-4.6, 5.4, 2.2), (4.6, 12, 3.4), trapo(folds(musgo2, 4), 8, 7))
    m.cbox("body", "trapo_frente", (-1.2, 9.4, -2.9), (3.4, 7.2, .6), trapo(folds("6a5a30", 1), 11, 4), rot=(4, 0, 3))
    m.box("body", "cintura", (-3.4, 12.6, -2.2), (3.4, 16, 2.4), tun)
    m.box("body", "tronco", (-4.2, 15.4, -2.5), (4.2, 22.4, 2.8), tun)
    m.box("body", "corcunda", (-3.6, 18.4, 2.4), (3.6, 23.6, 4.4), folds(musgo2, 3))
    m.box("body", "gola", (-4.6, 21, -2.9), (4.6, 23, 3.0), trapo(folds("62702f", 0), 2, 2))
    m.box("body", "corda", (-3.7, 13.4, -2.5), (3.7, 14.6, 2.7), listras("c2a26a", "8a6c3c", 1))
    for s, x in ((1, .4), (-1, -.9)):
        m.box("body", f"ponta_corda{s}", (x, 8.8, -3.3), (x + .7, 13.6, -2.7), listras("c2a26a", "8a6c3c", 1))
    m.box("body", "bolsa", (2.6, 10.4, -3.6), (5, 13.2, -2.4), mott(couro))
    m.box("body", "bolsa_aba", (2.5, 12.4, -3.8), (5.1, 13.4, -2.4), mott("7a5030"))
    # o toco nas costas, com as velas
    casca, miolo = listras("5a3c22", "4a301c", 3), mott("c49a5a")
    m.box("body", "toco", (-3.4, 17, 4.2), (3.4, 27.5, 9), per(casca, up=miolo))
    m.box("body", "toco_anel", (-2.4, 27.4, 5), (2.4, 28, 8.2), per(miolo, up=mott("a87a40")))
    for i, (x, z) in enumerate(((3.4, 5.2), (-4.4, 6.0), (.6, 8.6))):
        m.box("body", f"raiz{i}", (x, 15.6 + i, z), (x + 1.1, 24 + i * 2, z + 1.1), casca)
    for i, s in enumerate((1, -1)):
        m.box("body", f"alca{i}", (s * 2.7 - .6, 17, -2.9), (s * 2.7 + .6, 23.2, -2.4), mott(couro))
    cera, chama = mott("efe4c4", .5), luz("ffb23a", "ffe9a0")
    for i, (x, y, z, h) in enumerate(((-1.6, 28, 6.2, 3.2), (.6, 28, 7.2, 4.4), (1.9, 28, 5.6, 2.4), (4.4, 23.4, 6.2, 2.0))):
        m.box("body", f"vela{i}", (x - .7, y, z - .7), (x + .7, y + h, z + .7), cera)
        m.bone(f"chama{i}", "body", (x, y + h, z))
        m.box(f"chama{i}", f"chama{i}_fogo", (x - .45, y + h, z - .45), (x + .45, y + h + 1.5, z + .45), chama)
    bracos(m, 5.0, 21.5, 15.5, 9.5, folds(musgo, 4), trapo(folds(musgo2, 2), 6, 3), P, 2.6, 4)
    m.box("body", "pescoco", (-1.2, 22, -1.6), (1.2, 24.4, .8), P)
    face = ["cssssssssssc", "csssssssssSc", "sbbbbssbbbbs", "swwwssssswws", "swkwsssswkws", "swwwssssswws", "ssssssssssss", "srrssssssrrs",
            "ssssssssssss", "sslllllllsss", "sssltssltsss", "ssssssssssss"]
    face = [r.replace("S", "s") for r in face]
    m.box("head", "cabeca", (-3.2, 23, -4.2), (3.2, 29.4, 1.8), rosto(face, pele, {"c": cab, "b": "8a857a", "w": "f2ead8", "k": "151008", "r": "b0806e", "l": "4a1f1c", "t": "e8dcb8"}))
    m.box("head", "nariz", (-.8, 24.8, -6.0), (.8, 27.2, -4.1), P)
    m.box("head", "nariz_ponta", (-.65, 24.2, -6.4), (.65, 25.4, -5.3), mott("a8806c"))
    m.box("head", "verruga", (.55, 25.4, -6.2), (1.05, 25.9, -5.7), mott("6a4a3a"))
    m.box("head", "queixo", (-1.4, 22.4, -4.5), (1.4, 23.5, -3.2), P)
    cabelo = mott(cab, .8)
    m.box("head", "cab_tras", (-3.6, 20.4, .8), (3.6, 29, 2.6), trapo(cabelo, 4, 5))
    for s, n in ((1, "d"), (-1, "e")):
        m.box("head", f"cab_lado_{n}", (s * 3.5 - .5, 19, -2.2), (s * 3.5 + .5, 29, 1.4), trapo(cabelo, 6 + s, 6))
        m.box("head", f"mecha_{n}", (s * 2.9 - .5, 20.6, -4.6), (s * 2.9 + .4, 29, -3.9), trapo(cabelo, 9 + s, 4))
        m.box("head", f"orelha_{n}", (s * 3.9 - .4, 25, -1.8), (s * 3.9 + .4, 27.4, -.4), P)
    # chapéu: aba larga, três andares e a ponta caída
    feltro = mott(chap)
    m.box("head", "aba", (-7.4, 29.0, -8), (7.4, 30.2, 5.4), feltro)
    m.box("head", "copa1", (-4.0, 30, -5), (4.0, 33, 2.8), barra(feltro, "7a5a32", 2))
    m.box("head", "copa2", (-2.9, 32.8, -3.8), (2.9, 35.6, 2.0), feltro)
    m.cbox("head", "copa3", (.3, 36.8, -.4), (3.8, 3.0, 3.8), feltro, rot=(-8, 0, -10))
    m.cbox("head", "bico1", (1.6, 38.8, .2), (2.6, 2.6, 2.6), feltro, rot=(-18, 0, -38))
    m.cbox("head", "bico2", (3.5, 39.2, .6), (3.0, 1.6, 1.6), feltro, rot=(0, 0, -20))
    m.cbox("head", "bico3", (5.0, 37.9, .7), (1.1, 2.6, 1.1), feltro, rot=(0, 0, 16))
    for i, (x, y, z, r, cor) in enumerate(((-5.6, 30.2, -5.6, 1.7, "c22f28"), (-2.2, 30.2, -7.0, 1.1, "d8a32c"), (4.8, 30.2, -5.2, 1.4, "d8a32c"),
                                           (1.8, 33.0, -4.4, 1.2, "c22f28"), (-4.4, 33.0, -.6, 1.0, "d8a32c"), (6.2, 30.2, .4, 1.1, "c22f28"))):
        m.box("head", f"pe{i}", (x - .4, y, z - .4), (x + .4, y + 1.6, z + .4), mott("e8dcbc", .5))
        m.box("head", f"capa{i}", (x - r, y + 1.4, z - r), (x + r, y + 2.5, z + r), cogumelo_capa(cor, i))
    colher(m, 5.0, 9.5, mott("5a3c22"), per(mott("6a4628"), up=mott("7fe08a")), 5.5)

    def extra(p, a, clip):
        for i in range(4):
            f = S(a * 5 + i * 1.9)
            p[f"chama{i}"] = {"s": [1 - .12 * f, 1 + .25 * f, 1 - .12 * f], "r": [0, 0, 9 * S(a * 3 + i)]}

    clipes(m, extra, 16, 52, 30, 8)
    return m


# ================================================================ Taboa: nova, pequena, ruiva, capa verde-água e cesto de taboas
def taboa():
    m = D.Model("bruxa_taboa")
    agua, agua2, ferrugem, bota = "1f8a86", "146360", "c4542a", "d6a12c"
    pele, roupa = "e8b98e", "6b4a35"
    P = mott(pele, .4)
    capa = folds(agua, 2)
    esqueleto(m, 9, 17.5, 4.3, 16, 12, 8, 1.8)
    for lado, s in (("right", 1), ("left", -1)):
        m.box(lado + "Leg", lado + "_perna", (s * 1.8 - 1.1, 3.6, -1.1), (s * 1.8 + 1.1, 9.4, 1.1), listras("2e2a3a", "a8485c", 3))
        m.box(lado + "Leg", lado + "_bota", (s * 1.9 - 1.6, 0, -2.6), (s * 1.9 + 1.6, 3.4, 1.6), mott(bota, .6))
        m.box(lado + "Leg", lado + "_cano", (s * 1.9 - 1.8, 3.2, -1.8), (s * 1.9 + 1.8, 4.3, 1.8), mott("f0c34a", .5))
        m.box(lado + "Leg", lado + "_sola", (s * 1.9 - 1.7, 0, -3.0), (s * 1.9 + 1.7, .9, 1.7), mott("4a3418"))
    m.box("body", "saiote", (-3.6, 7, -2.2), (3.6, 10, 2.2), trapo(folds(roupa, 1), 5, 2))
    m.box("body", "tronco", (-3.0, 9.6, -1.8), (3.0, 16.6, 1.8), folds("d9cfae", 3))
    m.box("body", "colete", (-3.2, 9.4, -2.1), (3.2, 13.2, 2.1), folds(roupa, 4))
    m.box("body", "cinto", (-3.4, 9.6, -2.3), (3.4, 10.8, 2.3), mott("3a2418"))
    m.box("body", "fivela", (-.7, 9.5, -2.7), (.7, 10.9, -2.2), mott("e3b847"))
    # capa curta de chuva, em sino
    m.box("body", "capa_ombros", (-5.0, 14.4, -2.8), (5.0, 17.2, 2.9), capa)
    m.box("body", "capa_tras", (-5.2, 9.6, 2.0), (5.2, 14.8, 3.2), trapo(folds(agua, 4), 3, 2))
    for s, n in ((1, "d"), (-1, "e")):
        m.cbox("body", f"capa_{n}", (s * 3.6, 12.9, -2.55), (3.0, 4.6, .7), trapo(capa, 7 + s, 2), rot=(0, 0, s * 12))
        m.box("body", f"cordao_{n}", (s * .9 - .25, 12.6, -3.3), (s * .9 + .25, 15.6, -2.9), mott("f2e2b0"))
        m.box("body", f"no_{n}", (s * .9 - .5, 11.8, -3.4), (s * .9 + .5, 12.8, -2.8), mott(ferrugem))
    m.box("body", "capuz", (-3.6, 15.2, 2.6), (3.6, 19.4, 4.6), folds(agua2, 1))
    m.box("body", "capuz_ponta", (-2.0, 13.6, 3.6), (2.0, 15.6, 4.9), folds(agua2, 2))
    # cesto nas costas com as taboas
    m.box("body", "cesto", (-3.2, 8.6, 4.4), (3.2, 15, 8), palha("a57c3e", "8a6330"))
    m.box("body", "cesto_boca", (-3.5, 14.6, 4.2), (3.5, 15.8, 8.3), palha("c39a55", "a57c3e"))
    for i, (x, z, h, tz) in enumerate(((-2.2, 5.6, 11, 9), (-.4, 6.8, 14, 2), (1.6, 5.8, 12, -8), (2.6, 7.2, 8, -16))):
        m.bone(f"taboa{i}", "body", (x, 15, z))
        m.box(f"taboa{i}", f"talo{i}", (x - .25, 15, z - .25), (x + .25, 15 + h, z + .25), mott("6f8a34"))
        m.box(f"taboa{i}", f"espiga{i}", (x - .75, 15 + h - .5, z - .75), (x + .75, 15 + h + 3.4, z + .75), mott("6a3a1c"))
        m.box(f"taboa{i}", f"ponta{i}", (x - .15, 15 + h + 3.4, z - .15), (x + .15, 15 + h + 5, z + .15), mott("c8b060"))
    for i, s in enumerate((1, -1)):
        m.box("body", f"alca{i}", (s * 2.3 - .45, 11, -2.95), (s * 2.3 + .45, 17.4, -2.5), mott("7a5430"))
    # lanterna no quadril esquerdo
    m.bone("lanterna", "body", (-4.2, 10.4, -.4))
    m.box("lanterna", "lant_gancho", (-4.5, 8.8, -.6), (-3.9, 10.6, -.2), mott("2c2c34"))
    m.box("lanterna", "lant_tampa", (-5.7, 8.0, -1.8), (-2.9 - .3, 8.9, 1.0), mott("2c2c34"))
    m.box("lanterna", "lant_vidro", (-5.4, 5.6, -1.5), (-3.4, 8.0, .7), luz("7ff0c0", "e0fff0"))
    m.box("lanterna", "lant_base", (-5.7, 4.8, -1.8), (-3.2, 5.6, 1.0), mott("2c2c34"))
    bracos(m, 4.3, 16, 12, 8, capa, barra(folds(agua2, 3), "f2e2b0", 1), P, 2.4, 3)
    m.box("body", "pescoco", (-1, 16.6, -1), (1, 18, 1), P)
    face = ["hhhhhhhhhhhhhh", "hhhhhhhhhhhhhh", "hhhsshhhshhhhh", "hssssssssssssh", "sbbbssssssbbbs", "swiissssssiiws", "swiissssssiiws",
            "sssssssssssssS", "sffrsssssfrfss", "srrfsllllsfrrs", "ssssssttssssss", "ssssssssssssss"]
    face = [r.replace("S", "s") for r in face]
    m.box("head", "cabeca", (-3.5, 17.6, -3.4), (3.5, 24, 3.4), rosto(face, pele, {"h": ferrugem, "b": "8a3418", "w": "fbf7f0", "i": "3a2a6a", "f": "c47a52", "r": "e89080", "l": "9a3a34", "t": "fbf7f0"}))
    m.box("head", "nariz", (-.45, 19.8, -3.9), (.45, 20.8, -3.3), mott("d99a72"))
    H_ = mott(ferrugem, .8)
    m.box("head", "cab_topo", (-3.8, 23.4, -3.7), (3.8, 25.2, 3.7), H_)
    m.box("head", "cab_tras", (-3.8, 18.6, 2.8), (3.8, 23.6, 4.0), H_)
    m.box("head", "franja", (-3.7, 22.8, -3.9), (.6, 23.9, -3.3), H_)
    m.cbox("head", "rebelde", (.8, 25.8, -.4), (.8, 2.4, .8), H_, rot=(0, 0, -28))
    for s, n in ((1, "d"), (-1, "e")):
        m.box("head", f"cab_lado_{n}", (s * 3.7 - .45, 20, -2.4), (s * 3.7 + .45, 23.8, 3.0), H_)
        m.bone(f"tranca_{n}", "head", (s * 4.2, 21, .2))
        for i, (dx, y, w) in enumerate(((0, 19.2, 1.9), (.7, 17.4, 1.7), (1.4, 15.6, 1.5))):
            m.box(f"tranca_{n}", f"tranca_{n}{i}", (s * (4.2 + dx) - w / 2, y, -w / 2), (s * (4.2 + dx) + w / 2, y + 2.0, w / 2), H_)
        m.box(f"tranca_{n}", f"laco_{n}", (s * 6.2 - .9, 14.8, -.9), (s * 6.2 + .9, 15.7, .9), mott(agua))
        m.box(f"tranca_{n}", f"pincel_{n}", (s * 6.6 - .6, 13.4, -.6), (s * 6.6 + .6, 14.9, .6), H_)
        # óculos redondos de latão erguidos na testa
        latao = mott("d6a548", .5)
        m.box("head", f"aro_{n}", (s * 1.8 - 1.4, 23.0, -4.5), (s * 1.8 + 1.4, 25.4, -3.7), per(latao, north=pix(["yyyy", "yggy", "yGgy", "yyyy"], {"y": "d6a548", "g": "7ac8e8", "G": "e8fbff"}, latao)))
    m.box("head", "ponte_oculos", (-.5, 23.9, -4.3), (.5, 24.5, -3.8), mott("d6a548"))
    m.box("head", "tira", (-3.95, 23.6, -3.6), (3.95, 24.4, 3.85), mott("4a2f1c"))
    colher(m, 4.3, 8, mott("9a7040"), mott("b98a4e"), 5)

    def extra(p, a, clip):
        for s, n in ((1, "d"), (-1, "e")):
            p[f"tranca_{n}"] = {"r": [3 * S(a * 2), 0, s * 5 * S(a * 2 + s)]}
        p["lanterna"] = {"r": [6 * S(a * 2), 0, 8 * S(a * 2 + 1)]}
        for i in range(4):
            p[f"taboa{i}"] = {"r": [2.5 * S(a + i), 0, 3 * S(a * 2 + i * 1.3)]}

    clipes(m, extra, 0, 66, 34, 14)
    return m


MODELOS = (zulmira, candeia, taboa)


def main():
    for fn in MODELOS:
        K.SIZE = D.SIZE = 256
        K.write(fn(), CLIPES)


if __name__ == "__main__":
    main()
