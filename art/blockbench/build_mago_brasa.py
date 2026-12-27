#!/usr/bin/env python3
"""Mago da Brasa (fendas:mago_brasa): manto vermelho e preto rasgado, máscara de ferro com brasa, cajado de
galho em chamas. 35 px até o topo do capuz (o cajado passa disso).

fendas:estado -> 0 idle, 1 anda, 2 conjura (laço), 3 solta (impacto 0,2 s), 4 area (cajado no chão em 0,8 s),
5 passo, 6 quebra (laço), 7 morre.
Rodar: (ulimit -S -v 3000000; /usr/bin/python3 art/blockbench/build_mago_brasa.py)
"""
import math
import sys

sys.dont_write_bytecode = True
import bandidos_kit as K
import magos_kit as G
from magos_kit import TAU, bloco, brilho, liso, mapa, pano, per, rampa

VERM = rampa("230809", "430e0e", "601512", "7a1f18")
ESCURO = rampa("170607", "2c0a0b", "40100f", "571713")
PRETO = rampa("0d090a", "171012", "221819", "33252a")
COURO = rampa("160f0d", "291d19", "3f2f28", "594539")
FERRO = rampa("2b2928", "494645", "69655f", "8d877e")
PELE = rampa("46333a", "66504f", "876c6b", "a38987")
MADEIRA = rampa("2c180c", "4c2a13", "6e421d", "925c2a")
BOTA = rampa("140909", "27100f", "3b1817", "532321")
FOGO = ("9a2205", "d8430a", "fa7212", "ffc23c")

CLIPES = ("idle", "anda", "conjura", "solta", "area", "passo", "quebra", "morre")
DURA = {"idle": 4.0, "anda": .9, "conjura": 1.6, "solta": .5, "area": 1.2, "passo": .5, "quebra": 1.6, "morre": 1.2}
LACOS = ("idle", "anda", "conjura", "quebra")
PASSADA, APOIO = 7.0, .55

RH, LH, AX = [7.7, 19.0, -5.6], [-6.7, 14.8, -1.0], [0, 1, -.12]


# ================================================================ máscara
MASCARA = [  # 17 x 17
    "kkkkkkkkkkkkkkkkk",
    "kCCCCCCkCkCCCCCCk",
    "kCBBBBBkCkBBBBBCk",
    "kBBBBBBkCkBBBBBBk",
    "kBABBBBkCkBBBBABk",
    "kAAAAAAkCkAAAAAAk",
    "kBkkkkBkCkBkkkkBk",
    "kBkOYYkkCkkYYOkBk",
    "kBkrOOkkBkkOOrkBk",
    "kBBkkkBkBkBkkkBBk",
    "kBBBBBBkBkBBBBBBk",
    "kABkOkBkAkBkOkBAk",
    "kABkYkAkkkAkYkBAk",
    "kABkOkAkrkAkOkBAk",
    "kAAkrkAkOkAkrkAAk",
    ".kAAAAAkrkAAAAAk.",
    "..kkkkkkkkkkkkk..",
]
PAL_MASC = {"k": "181415", "A": "4a4744", "B": "6b6660", "C": "8f887d", "r": "8e2206", "O": "e4500a", "Y": "ff9a20"}


def ferro(f, u, v, W, H):
    if f == "up":
        return FERRO[3]
    if f == "down":
        return FERRO[0]
    if u == 0 or v == H - 1:
        return FERRO[0]
    return FERRO[2 if v < H * .4 else 1]


def cinto(f, u, v, W, H):
    if f == "up":
        return COURO[2]
    if f == "down" or v == H - 1 or v == 0:
        return COURO[0]
    return COURO[3 if v == 1 and (u // 3) % 3 else 2]


def manga(seed):
    return pano(VERM, ((.6, .35, 1),), seed=seed)


# ================================================================ modelo
def modelo():
    m = G.Mago("mago_brasa")
    m.duras, m.cajado_base = DURA, 18.6
    m.skeleton((2.7, 14, 0), (2.9, 8.2, -.3), (3.1, 2.4, 0), (0, 26.6, -.8), (4.8, 25, 0), (5.7, 19.8, .35), (6.4, 14.2, 0))

    for side, s, n in (("right", 1, "d"), ("left", -1, "e")):
        pe, canela, coxa = side + "Foot", side + "Shin", side + "Leg"
        m.L(pe, f"sola_{n}", s, 1.85, 4.75, 0, .8, -2.9, 1.7, liso(BOTA, 0))
        m.L(pe, f"bota_{n}", s, 1.95, 4.65, .8, 2.5, -2.7, 1.55, pano(BOTA, ((.6, 0, 1),), seed=2))
        m.L(canela, f"cano_{n}", s, 2.0, 4.2, 2.2, 8.4, -1.15, 1.15, pano(BOTA, ((.3, 0, 1),)))
        m.L(canela, f"volta_bota_{n}", s, 1.85, 4.35, 3.6, 4.7, -1.3, 1.3, pano(ESCURO))
        m.L(coxa, f"coxa_{n}", s, 1.6, 3.9, 7.8, 14.5, -1.15, 1.15, pano(PRETO))

        a, f = side + "Arm", side + "Forearm"
        m.L(a, f"manga_{n}", s, 3.9, 6.7, 19.4, 25.4, -1.45, 1.5, manga(1 if s > 0 else 3))
        m.L(a, f"ombreira_{n}", s, 4.2, 7.2, 23.2, 26.0, -2.0, 2.3,
            pano(VERM, barra=(0, 2, 1, 3, 0, 1), fim=PRETO, sobe=(2, 3, 1, 3, 2), seed=2 + s))
        m.L(f, f"antebraco_{n}", s, 4.45, 7.4, 16.6, 20.5, -1.55, 1.6, manga(2 if s > 0 else 0))
        m.L(f, f"punho_{n}", s, 4.3, 7.7, 14.8, 17.6, -1.75, 1.85,
            pano(VERM, barra=(0, 1, 2, 0, 1), fim=PRETO, sobe=(2, 3, 1, 3, 2), seed=1 + s))
        m.L(f, f"mao_{n}", s, 5.3, 7.5, 13.0, 15.2, -1.1, 1.1, pano(PELE))
        m.L(f, f"dedos_{n}", s, 5.4, 7.4, 11.9, 13.3, -1.3, -.1,
            mapa(["pkpkp", "pkpkp", "akaka"], {"p": "876c6b", "a": "66504f", "k": "33232a"}, liso(PELE)))
        m.L(f, f"polegar_{n}", s, 4.8, 5.4, 12.8, 14.6, -1.3, -.4, liso(PELE, 1))

    # ---------------- tronco: manto, cinto, capa dos ombros, gola
    m.B("body", "bacia", -3.1, 3.1, 13.0, 18.8, -1.4, 1.8, pano(PRETO))
    m.B("body", "tronco", -3.4, 3.4, 18.8, 26.2, -1.9, 2.2,
        pano(VERM, ((.3, .2, 1), (.7, .4, 1)), (("north", .08, .55, 3, 3, VERM[1]), ("north", .6, .7, 3, 2, VERM[1]))))
    m.B("body", "corcova", -3.3, 3.3, 20.0, 25.6, 2.0, 3.9, pano(VERM, ((.5, .1, 1),)))
    m.B("body", "corcova_alta", -2.8, 2.8, 25.0, 27.6, 1.4, 4.7, pano(VERM))
    m.B("body", "cinto", -3.6, 3.6, 17.9, 19.8, -2.5, 3.0, cinto)
    m.B("body", "no_cinto", -1.2, .2, 17.6, 19.4, -2.95, -2.4, bloco(COURO))
    m.B("body", "tira", -1.55, -.8, 13.6, 17.8, -3.25, -2.75, pano(COURO, ((.5, 0, 1),), barra=(0, 1)))
    m.B("body", "conta", -1.7, -.7, 12.9, 14.0, -3.3, -2.7, bloco(FERRO))
    m.B("body", "gola", -2.4, 2.4, 25.6, 27.5, -3.1, 1.4, pano(ESCURO, ((.3, 0, 1), (.7, 0, 1))))
    m.B("body", "capa_alta", -4.2, 4.2, 25.2, 27.1, -2.6, 3.7, pano(VERM))
    m.B("body", "capa_media", -4.9, 4.9, 24.4, 26.2, -2.8, 3.95, pano(VERM))
    m.B("body", "capa_baixa", -5.3, 5.3, 22.6, 25.3, -2.95, 4.35,
        pano(VERM, ((.3, 0, .5), (.72, 0, .5)), barra=(0, 1, 2, 0, 1, 0, 1, 2), fim=PRETO, sobe=(3, 5, 4, 6, 2, 5)))
    m.B("body", "capa_ponta", -3.2, 3.0, 21.0, 23.4, -3.15, -2.3,
        pano(ESCURO, ((.4, 0, 1),), barra=(3, 1, 0, 2, 4, 1, 0), fim=PRETO, sobe=(1, 2, 1)))

    # ---------------- saia em panos: cada um no seu osso, barra rasgada e queimada
    frente = dict(barra=(5, 1, 0, 3, 6, 0, 2, 1), fim=PRETO, sobe=(5, 9, 3, 6, 11, 4, 8, 3))
    for s, n, lado in ((1, "d", "right"), (-1, "e", "left")):
        o = f"aba_frente_{n}"
        m.pano_osso(o, (s * 2.8, 18.6, -2.2), "frente", s)
        m.L(o, f"saia_alta_{n}", s, 1.3, 3.9, 12.6, 18.6, -2.75, -1.9, pano(VERM, ((.6, .1, 1),), seed=s))
        m.L(o, f"saia_meia_{n}", s, 1.8, 4.6, 8.2, 13.2, -2.85, -2.0, pano(VERM, ((.45, 0, 1),), seed=1 + s))
        m.L(o, f"saia_baixa_{n}", s, 2.3, 5.45, 3.6, 8.8, -3.05, -2.1, pano(VERM, ((.6, 0, 1),), seed=2 + s, **frente))
        o = f"aba_lado_{n}"
        m.pano_osso(o, (s * 3.6, 18.6, 0), "lado", s)
        m.L(o, f"lado_alto_{n}", s, 3.0, 4.2, 12.4, 18.6, -2.0, 2.4, pano(ESCURO, ((.5, .1, 1),), seed=1))
        m.L(o, f"lado_meio_{n}", s, 3.5, 4.85, 8.4, 13.0, -2.15, 2.55, pano(VERM, seed=2))
        m.L(o, f"lado_baixo_{n}", s, 4.0, 5.6, 4.2, 9.0, -2.3, 2.7, pano(VERM, ((.5, 0, 1),), seed=4 + s, **frente))
    m.pano_osso("avental", (0, 18.6, -2.0), "frente", 0)
    m.B("avental", "avental", -1.6, 1.6, 11.6, 18.4, -2.35, -1.7, pano(PRETO, ((.5, .1, 1),)))
    m.B("avental", "avental_baixo", -2.7, 2.7, 5.4, 12.2, -2.45, -1.75,
        pano(PRETO, ((.3, 0, 1), (.7, .2, 1)), barra=(2, 0, 4, 1, 3, 0)))
    m.pano_osso("aba_tras", (0, 18.6, 2.6), "tras")
    m.B("aba_tras", "tras_alta", -3.6, 3.6, 12.6, 18.6, 2.05, 3.0, pano(VERM, ((.5, .1, 1),)))
    m.B("aba_tras", "tras_meia", -4.4, 4.4, 8.2, 13.2, 2.15, 3.1, pano(VERM, ((.3, 0, 1), (.7, 0, 1))))
    m.B("aba_tras", "tras_baixa", -5.2, 5.2, 3.4, 8.8, 2.25, 3.2, pano(VERM, ((.35, 0, 1), (.68, 0, 1)), **frente))

    # ---------------- cabeça: capuz fundo e máscara de ferro
    escuro = liso(PRETO, 0)
    m.B("head", "pescoco", -1.2, 1.2, 26.0, 28.0, -2.2, .2, pano(PRETO))
    m.B("head", "cranio", -2.75, 2.75, 27.1, 32.8, -3.7, 1.6, escuro)
    m.B("head", "mascara", -2.9, 2.9, 27.2, 32.9, -4.45, -3.65,
        per(ferro, north=mapa(MASCARA, PAL_MASC, ferro, "rOY")), ppu=3)
    m.B("head", "nasal", -.55, .55, 29.2, 32.3, -4.95, -4.4,
        mapa(["CC", "CB", "CB", "CB", "BB", "BA"], PAL_MASC, ferro))
    m.B("head", "queixeira", -1.5, 1.5, 26.7, 27.5, -4.6, -3.6, ferro)
    for s, n in ((1, "d"), (-1, "e")):
        m.L("head", f"grade_{n}", s, .55, 1.05, 27.4, 29.3, -4.75, -4.4, mapa(["B", "B", "A", "A"], PAL_MASC, ferro))
    m.B("head", "capuz_topo", -3.1, 3.1, 32.7, 34.2, -4.1, 2.7, pano(VERM, ((.5, 0, 1),)))
    m.B("head", "capuz_alto", -2.3, 2.3, 34.1, 35.0, -3.1, 1.9, pano(VERM))
    m.B("head", "capuz_beira", -3.45, 3.45, 32.4, 33.2, -4.75, -4.0, pano(VERM))
    m.B("head", "capuz_tras", -3.4, 3.4, 26.4, 33.2, 1.5, 3.2, pano(VERM, ((.3, 0, 1), (.7, 0, 1)), fim=ESCURO, sobe=(3, 4, 2)))
    m.B("head", "capuz_ponta", -2.2, 2.2, 27.0, 31.6, 3.0, 4.0, pano(ESCURO, ((.5, 0, 1),)))
    for s, n in ((1, "d"), (-1, "e")):
        m.L("head", f"capuz_lado_{n}", s, 2.8, 3.55, 26.9, 32.9, -4.5, 2.6,
            pano(VERM, ((.55, 0, 1),), fim=ESCURO, sobe=(2, 3, 2, 4), seed=s))
        m.L("head", f"capuz_canto_{n}", s, 2.35, 3.0, 31.6, 32.8, -4.85, -4.0, pano(ESCURO))

    cajado(m)
    G.arma_guarda(m, G.guarda_base(RH, LH, AX))
    return m


def cajado(m):
    """galho torto: trechos desencontrados, nós, forquilha e a chama num osso próprio."""
    cx, py = 6.4, 14.2
    m.bone("cajado", "rightForearm", (cx, py, 0))
    madeira = pano(MADEIRA, ((.4, 0, .5), (.4, .6, 1)), (("*", 0, .28, 2, 2, MADEIRA[0]), ("*", 0, .7, 2, 1, MADEIRA[0])))

    def q(osso, nome, dx, y0, y1, w, tinta, dz=0.0, rot=None):
        m.B(osso, nome, cx + dx - w / 2, cx + dx + w / 2, py + y0, py + y1, dz - w / 2, dz + w / 2, tinta, rot)

    for i, (dx, y0, y1) in enumerate(((0, -17.6, -12.4), (.55, -12.8, -7), (-.15, -7.4, -1.6), (.05, -2.0, 4.3),
                                      (.6, 3.9, 8.7), (-.15, 8.3, 12.6), (.35, 12.2, 14.6))):
        q("cajado", f"haste{i}", dx, y0, y1, 1.2, madeira)
    for i, (dx, y) in enumerate(((.3, -12.6), (.2, -7.2), (.35, 4.1), (.25, 8.5), (.1, 12.4))):
        q("cajado", f"no{i}", dx, y - .5, y + .5, 1.65, bloco(MADEIRA, i))
    q("cajado", "ponta_brasa", 0, -18.6, -17.5, 1.15, brilho(*FOGO, seed=1))

    def galho(nome, a, b, w):
        m.seg("cajado", nome, (cx + b[0], py + b[1], b[2]), (cx + a[0], py + a[1], a[2]), w, w, madeira, .25)

    galho("forq_d1", (.2, 14.0, 0), (2.5, 15.6, -.2), 1.0)
    galho("forq_d2", (2.5, 15.6, -.2), (2.3, 18.4, -.6), .85)
    galho("forq_e1", (.2, 14.0, 0), (-2.2, 15.0, 0), 1.0)
    galho("forq_e2", (-2.2, 15.0, 0), (-2.7, 17.6, .4), .85)
    galho("forq_t", (.1, 13.6, 0), (.3, 16.0, 1.9), .8)
    q("cajado", "brasa_lado1", 1.05, 8.9, 11.0, .95, brilho(*FOGO, seed=2), rot=(0, 0, -28))
    q("cajado", "brasa_lado2", 1.0, 11.4, 13.0, .8, brilho(*FOGO, seed=3), rot=(0, 0, -16))

    m.bone("chama", "cajado", (cx, py + 14.6, 0))

    def fogo(nome, c, t, giro, seed):
        m.cbox("chama", nome, (cx + c[0], py + c[1], c[2]), t, brilho(*FOGO, seed=seed), giro)

    fogo("chama_base", (0, 15.7, 0), (2.5, 2.2, 2.0), (0, 0, 28), 0)
    fogo("chama_meio", (-.95, 17.2, 0), (1.7, 2.0, 1.5), (0, 0, -20), 2)
    fogo("chama_alta", (-.4, 18.8, 0), (1.1, 1.6, 1.1), (0, 0, 16), 4)
    fogo("chama_lado", (1.2, 16.9, .1), (1.0, 1.6, 1.0), (0, 0, -34), 1)
    for i in range(3):
        m.bone(f"faisca{i + 1}", "chama", (cx, py + 15.7, 0))
        m.cbox(f"faisca{i + 1}", f"faisca{i + 1}", (cx, py + 15.7, 0), (.7, .7, .7), brilho("f26a10", "fa8a18", "ffb52e", "ffe27a", seed=i))
    m.bone("orbe", "leftForearm", (-6.4, 14.1, 0))
    m.cbox("orbe", "orbe", (-6.4, 14.1, 0), (1.1, 1.1, 1.1), brilho(*FOGO, seed=5), (35, 0, 45))
    m.cbox("orbe", "orbe_miolo", (-6.4, 14.1, 0), (.8, 1.5, .8), brilho("f26a10", "fa8a18", "ffb52e", "ffe27a", seed=2), (0, 45, 0))


# ================================================================ clipes
BASE = G.guarda_base(RH, LH, AX, body_r=[-9, 0, 0], head_r=[2, 0, 0], rf=[.3, 0, .4], lf=[-.3, 0, -.6],
                     fs=1.0, es=0.0, orb=0.0, duas=0.0, vao=3.6, solto=0.0, solto_p=[10.0, 1.4, -2.0])


def tr(keys, t):
    return K.track(BASE, keys, t)


def q_idle(t):
    k = TAU * t / 4
    r, r2 = math.sin(k), math.sin(k - .8)
    olha = math.sin(k + .6)
    return tr([(0, {})], 0) | dict(
        body_r=[-9 + 1.6 * r, 2.5 * olha, 0], body_p=[0, .22 * r, 0],
        head_r=[1 - 1.4 * r2, 12 * olha, -3 * math.sin(k * 2)],
        rh=[RH[0], RH[1] + .2 * r2, RH[2]], lh=[LH[0] - .3 * r, LH[1] + .35 * r2, LH[2] - .3 * r],
        ax=[.02 * math.sin(k * 2), 1, -.12 + .02 * r], fs=1.0 + .1 * math.sin(k * 6) + .06 * math.sin(k * 10))


def q_anda(t):
    u = t / DURA["anda"]
    k = TAU * u
    zr, yr, pr = K.gait(u, PASSADA, 2.0, APOIO)
    zl, yl, pl = K.gait(u + .5, PASSADA, 2.0, APOIO)
    b = math.sin(2 * k)
    return dict(BASE, root_p=[.25 * math.sin(k), -.55 + .35 * b, 0], body_r=[-13 - 1.5 * b, 6 * math.sin(k), 1.5 * math.sin(k)],
                head_r=[8 + 1.5 * b, -5 * math.sin(k), 0], rf=[0, yr, zr], lf=[0, yl, zl], rfp=pr, lfp=pl,
                rfy=-4, lfy=4, rh=[8.0, 20.6 - .5 * b, -6.0 + 1.3 * math.sin(k)], lh=[-7.0, 15.4, -1.0 - 3.4 * math.sin(k)],
                ax=[.03, 1, -.2 + .1 * math.sin(k)], vento=9 + 3 * b, fs=1.05 + .1 * math.sin(k * 4))


def q_conjura(t):
    k = TAU * t / DURA["conjura"]
    sobe = math.sin(2 * k)          # duas ondas por volta: o fogo incha e chupa de volta
    treme = math.sin(7 * k)
    return dict(BASE, root_p=[0, -.8 + .2 * sobe, 0], body_r=[7 + 1.5 * sobe, -12, 0], body_p=[0, .2 * sobe, 0],
                head_r=[-2 + 2 * sobe, 12, 0], rf=[1.1, 0, 2.2], lf=[-1.0, 0, -2.6], rfy=-22,
                rh=[8.6 + .12 * treme, 30.6 + .5 * sobe, -3.0], rp=[1, -.5, .3],
                lh=[-10.2, 21.0 + .6 * sobe, -6.2], lp=[-.6, -1, .3],
                ax=[.16 + .025 * treme, 1, -.14], fs=1.85 + .35 * sobe + .08 * treme, es=1.0,
                orb=.85 + .15 * sobe, abre=7 + 3 * sobe, vento=2 * treme)


def q_solta(t):
    a = q_conjura(0)
    puxa = dict(body_r=[13, -24, 0], head_r=[-4, 22, 0], rh=[9.0, 30.0, 1.0], ax=[.14, 1, .34], lh=[-4.0, 23.5, -9.0],
                fs=2.1, abre=4)
    bate = dict(root_p=[0, -2.3, -1.6], body_r=[-20, 17, 0], head_r=[16, -14, 0], rf=[1.2, 0, 3.4], lf=[-1.0, 0, -5.4],
                rh=[7.2, 22.4, -10.4], rp=[1, -.6, .4], ax=[-.04, .34, -1], lh=[-8.2, 18.5, 3.6], lp=[-1, 0, .6],
                fs=2.2, es=1.0, orb=0.0, vento=14, abre=10)
    fica = dict(bate, body_r=[-22, 19, 0], rh=[7.2, 21.8, -10.6], ax=[-.05, .26, -1], fs=1.9, es=.35, vento=6, abre=4)
    return K.track(a, [(0, {}), (.09, puxa, "out"), (.2, bate, "io"), (.3, fica, "out"),
                       (.5, {n: v for n, v in BASE.items()}, "io")], t)


def q_area(t):
    junta = dict(body_r=[-8, 0, 0], head_r=[0, 0, 0], rh=[2.6, 23.0, -8.6], rp=[1, -.5, .2], ax=[0, 1, -.04], duas=1.0,
                 lp=[-1, -.6, .2], rf=[.9, 0, 1.0], lf=[-.9, 0, -1.4], vao=3.6)
    # o cajado deitado acima da cabeça, um punho em cada ponta: um T que não se confunde com a conjuração
    alto = dict(junta, root_p=[0, .7, 0], body_r=[11, 0, 0], head_r=[6, 0, 0], rh=[5.2, 33.2, -6.6], rp=[1, -.2, .3],
                ax=[1, .04, 0], vao=10.4, lp=[-1, -.2, .3], rf=[.9, .5, 1.0], lf=[-.9, .5, -1.4], rfp=-14, fs=2.0, es=1.0, abre=3)
    topo = dict(alto, root_p=[0, 1.0, 0], body_r=[14, 0, 0], rh=[5.2, 34.0, -6.0], fs=2.3)
    bate = dict(junta, root_p=[0, -5.0, -.6], body_r=[-29, 0, 0], head_r=[24, 0, 0], rf=[2.0, 0, 3.0], lf=[-2.0, 0, -3.6],
                rknee=[.5, 0, -1], lknee=[-.5, 0, -1], rfy=-22, lfy=22, rh=[2.4, 20.0, -11.4], rp=[1, -.2, .5],
                lp=[-1, -.2, .5], ax=[0, 1, -.02], rfp=0, lfp=0, fs=2.4, es=1.0, abre=15, vento=0)
    fica = dict(bate, root_p=[0, -4.6, -.6], body_r=[-27, 0, 0], fs=2.0, es=.5, abre=7)
    return tr([(0, {}), (.24, junta, "io"), (.55, alto, "out"), (.66, topo, "io"), (.8, bate, "io"), (.95, fica, "out"),
               (1.2, {}, "io")], t)


def q_passo(t):
    junta = dict(root_p=[0, -2.6, -.6], body_r=[-16, 0, 0], head_r=[12, 0, 0], rf=[.8, 0, 1.4], lf=[-.8, 0, -1.4],
                 rh=[8.6, 18.0, -4.0], ax=[.05, 1, -.1], lh=[-7.6, 17.0, -3.0], fs=1.2)
    voa = dict(root_p=[0, 1.6, 1.2], body_r=[-34, -8, 0], head_r=[29, 6, 0], rf=[.8, 4.0, 5.6], lf=[-.8, 2.6, -3.2],
               rfp=-35, lfp=18, rh=[9.4, 19.5, -7.0], rp=[1, -.4, .6], ax=[.34, .8, -.5], lh=[-8.6, 25.5, -7.6],
               lp=[-1, -.5, .2], vento=-32, abre=16, fs=1.7)
    cai = dict(junta, root_p=[0, -3.2, .4], body_r=[-22, -4, 0], head_r=[18, 3, 0], rf=[1.0, 0, 4.4], lf=[-1.0, 0, -2.4],
               vento=-8, abre=9)
    return tr([(0, {}), (.07, junta, "out"), (.2, voa, "out"), (.36, cai, "in"), (.5, {}, "io")], t)


def q_quebra(t):
    k = TAU * t / DURA["quebra"]
    a, b = math.sin(k), math.sin(2 * k + .7)
    return dict(BASE, root_p=[1.3 * a, -2.7 - .5 * b, .5 * math.cos(k)], body_r=[-17 - 6 * b, 9 * a, -9 * a],
                head_r=[-16 - 7 * math.sin(2 * k), 16 * math.sin(k - 1.1), 15 * math.sin(k - .7)],
                rf=[1.5, max(0, -math.sin(k)) * 1.4, 1.0], lf=[-1.5, max(0, math.sin(k)) * 1.4, -1.4],
                rknee=[.5, 0, -1], lknee=[-.5, 0, -1], rfy=-18, lfy=18,
                rh=[9.3 - .6 * a, 19.0, -7.6], rp=[1, -.7, .5], ax=[-.1 * a, 1, .2 + .05 * b],
                lh=[-2.6, 27.2 - 1.2 * b, -8.0], lp=[-1, -.7, .2],
                fs=.55 + .18 * math.sin(9 * k) * math.sin(2 * k), abre=3 + 2 * b)


def q_morre(t):
    solavanco = dict(root_p=[0, .2, 1.0], body_r=[17, -8, 4], head_r=[22, 0, 8], rh=[10.0, 23.0, -4.0], ax=[.2, 1, .12],
                     lh=[-10.0, 23.0, -2.0], lp=[-1, -.4, .5], fs=2.2, abre=8)
    joelho = dict(root_p=[0, -7.8, 0], body_r=[-8, 4, -3], head_r=[-24, 0, -6], rf=[.6, -.2, 3.2], lf=[-.6, -.2, 2.6],
                  rfp=-62, lfp=-62, rknee=[.1, -.4, -1], lknee=[-.1, -.4, -1], rh=[9.6, 15.0, -5.0], ax=[.45, .9, -.2],
                  lh=[-7.4, 13.0, -3.0], fs=1.0, abre=14)
    tomba = dict(joelho, root_p=[0, -8.6, -.6], body_r=[-46, 8, -5], head_r=[-6, 8, -4], rh=[10.0, 21.0, -8.0],
                 lh=[-8.0, 20.0, -9.0], solto=.55, solto_p=[11.0, 7.0, -4.0], ax=[.3, .45, -.85], fs=.7)
    chao = dict(joelho, root_p=[0, -10.8, -1.0], body_r=[-86, 10, -6], head_r=[40, 34, -14], rf=[1.6, -.6, 5.0],
                lf=[-1.6, -.6, 4.4], rknee=[1, .1, -.2], lknee=[-1, .1, -.2], rh=[9.0, 29.0, -4.6], rp=[1, 0, .2],
                lh=[-8.0, 30.0, -4.0], lp=[-1, 0, .2], solto=1.0, solto_p=[11.6, 1.5, -3.0], ax=[.16, 0, -1],
                fs=.3, abre=26)
    quica = dict(chao, body_r=[-80, 10, -6], solto_p=[11.6, 2.2, -3.0])
    fim = dict(chao, body_r=[-88, 10, -6], fs=.18)
    return tr([(0, {}), (.14, solavanco, "out"), (.46, joelho, "in"), (.66, tomba, "in"), (.86, chao, "in"),
               (.98, quica, "out"), (1.2, fim, "in")], t)


FUNCOES = dict(idle=q_idle, anda=q_anda, conjura=q_conjura, solta=q_solta, area=q_area, passo=q_passo,
               quebra=q_quebra, morre=q_morre)


def extra(m, pose, q, t):
    """chama que incha, faíscas em volta e a brasa na mão livre."""
    fs = q.get("fs", 1.0)
    lingua = 1 + .1 * math.sin(TAU * 7.5 * t)
    pose["chama"] = {"s": [round(.45 + .55 * fs, 3), round(fs * lingua, 3), round(.45 + .55 * fs, 3)]}
    es = q.get("es", 0.0)
    for i in range(3):
        a = TAU * (t / .8 + i / 3)
        r = 3.6 * es
        pose[f"faisca{i + 1}"] = {"p": [round(r * math.cos(a) / pose["chama"]["s"][0], 3),
                                        round(es * (1.2 * math.sin(a * 2 + i) + .6 * i) / pose["chama"]["s"][1], 3),
                                        round(r * math.sin(a) / pose["chama"]["s"][2], 3)]}
    orb = q.get("orb", 0.0)
    if orb > 0:
        mao = G.mao_mundo(m, pose, "left")
        K.place(m, pose, {}, "orbe", G.eixo_R([0, 1, 0], 30 * math.sin(TAU * t / .8)), [mao[0] - .3 * orb, mao[1] + 2.8 * orb, mao[2] - .6 * orb])
        v = round(1 + .7 * orb + .25 * math.sin(TAU * 5 * t), 3)
        pose["orbe"]["s"] = [v, v, v]


def apoia(m, pose, q, t):
    """caído: o corpo nunca entra no chão."""
    low = K.low_of(m, pose, lambda c: c["bone"] not in m.panos and c["bone"] not in ("cajado", "chama", "orbe")
                   and not c["bone"].startswith("faisca"))
    if low < 0:
        p = pose["root"]["p"]
        pose["root"]["p"] = [p[0], p[1] - low, p[2]]
    ax = G.unit(q["ax"])
    solto = q.get("solto", 0)
    hand = G.mao_mundo(m, pose, "right")
    if solto > 0:
        hand = K.lerp(hand, q["solto_p"], solto)
    K.place(m, pose, {}, "cajado", G.eixo_R(ax, q.get("rolo", 0)), G.assenta(m, hand, ax))


def clipes(m):
    for nome in CLIPES:
        def tudo(m_, pose, q, t, nome=nome):
            if nome == "morre":
                apoia(m_, pose, q, t)
            extra(m_, pose, q, t)
        loop = "loop" if nome in LACOS else "hold"
        G.assar(m, nome, DURA[nome], loop, FUNCOES[nome], tudo)


def montado():
    m = modelo()
    clipes(m)
    return m


def main():
    G.gravar(montado(), CLIPES, ("mascara", "nasal", "queixeira", "conta"))


if __name__ == "__main__":
    main()
