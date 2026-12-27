#!/usr/bin/env python3
"""Mago da Geada (fendas:mago_geada): velho alto e largo, barba e cabelo brancos, cristais de gelo nas costas,
cajado de gelo. 38 px até o alto do cabelo.

fendas:estado -> 0 idle, 1 anda, 2 conjura (laço), 3 solta (impacto 0,2 s), 4 area (cajado no chão em 0,8 s),
5 passo, 6 quebra (laço), 7 morre.
Rodar: (ulimit -S -v 3000000; /usr/bin/python3 art/blockbench/build_mago_geada.py)
"""
import math
import sys

sys.dont_write_bytecode = True
import bandidos_kit as K
import magos_kit as G
from magos_kit import TAU, bloco, liso, mapa, pano, per, rampa

MANTO = rampa("8a8c97", "abadb6", "c6c8ce", "dddee1")
SOMBRA = rampa("777984", "94969f", "acaeb6", "c2c4ca")
PELUDO = rampa("92928c", "b2b2aa", "cbcbc3", "e2e2da")
BARBA = rampa("90a08a", "aebda5", "c8d5bd", "e0ead4")
PELE = rampa("8a6b64", "ad8b80", "c8a798", "dcbfb0")
CINTO = rampa("1d1815", "302924", "463c34", "5c5147")
CALCA = rampa("38302c", "52473f", "6d6057", "857669")
BOTA = rampa("50534e", "656862", "7b7e76", "94978e")
GELO = rampa("386a80", "5494aa", "7ec0d0", "c4f0f2")
HASTE = rampa("4a4a54", "66666f", "84858f", "a6a9b4")
NO_AZUL = rampa("1a2040", "263060", "35437e", "4a5a9c")

CLIPES = ("idle", "anda", "conjura", "solta", "area", "passo", "quebra", "morre")
DURA = {"idle": 4.8, "anda": 1.2, "conjura": 1.6, "solta": .5, "area": 1.2, "passo": .5, "quebra": 1.6, "morre": 1.2}
LACOS = ("idle", "anda", "conjura", "quebra")
PASSADA, APOIO = 8.0, .6

RH, LH, AX = [11.4, 20.0, -5.2], [-9.4, 16.6, -.8], [.07, 1, -.07]


# ================================================================ pintura
def manto(seed=0, barra=None, dobras=((.45, .2, 1),), fim=SOMBRA, sobe=(1, 3, 2, 4, 1, 4, 2, 3)):
    """pelagem grossa: mantos claros com manchas grandes de sombra que escorrem em dentes."""
    base = pano(MANTO, dobras, barra=barra, fim=fim, sobe=sobe, seed=seed)

    def p(f, u, v, W, H):
        cor = base(f, u, v, W, H)
        if cor is None or f in ("up", "down") or cor != MANTO[2]:
            return cor
        cu = G._col(f, u, W)
        k = ((cu // 3) * 7 + (v // 3) * 5 + seed * 3 + (v // 6)) % 11
        return MANTO[1] if k == 0 and v > H // 3 else MANTO[3] if k == 3 else cor
    return p


def cabelo(seed=0, ponta=False):
    """fios grossos: mechas verticais de 2 px, ponta em dentes."""
    def p(f, u, v, W, H):
        if ponta:
            if f == "down":
                return None
            if f != "up" and v >= H - (0, 2, 1, 3, 1, 0, 2)[(G._col(f, u, W) // 2 + seed) % 7]:
                return None
        if f == "down":
            return BARBA[0]
        k = (G._col(f, u, W) // 2 + seed + (v // 5)) % 4
        t = (2, 3, 2, 1)[k]
        if f == "up":
            return BARBA[(3, 3, 2, 2)[k]]
        if v == H - 1 and H > 2:
            t = 0 if k == 3 else 1
        return BARBA[t]
    return p


def gelo(seed=0):
    """cristal: faces em tons próprios (ele é emissivo, então a luz vai na tinta), fio claro em diagonal."""
    def p(f, u, v, W, H):
        if f == "up":
            return (GELO[3], True)
        if f == "down":
            return (GELO[0], True)
        t = 2 if f in ("north", "south") else 1
        if (u + v // 2 + seed) % 7 == 0 or (v == 0):
            t = 3
        if (W > 2 and u == W - 1) or (H > 3 and v >= H - 2):
            t = max(0, t - 1)
        return (GELO[t], True)
    return p


def gelo_fosco(seed=0):
    """gelo preso ao cajado: sem brilho, só as pontas acendem."""
    def p(f, u, v, W, H):
        if f == "up":
            return GELO[3]
        k = (u + v // 3 + seed) % 5
        return GELO[2 if k in (0, 1) else 1 if k != 4 else 0]
    return p


def haste(seed=0):
    def p(f, u, v, W, H):
        if f in ("up", "down"):
            return HASTE[3 if f == "up" else 0]
        if ((v + seed * 3) // 5) % 3 == 0 and u > 0:
            return GELO[1 if u % 2 else 2]
        return HASTE[1 if u == W - 1 else 3 if u == 0 else 2]
    return p


def cinto(f, u, v, W, H):
    if f == "up":
        return CINTO[2]
    if f == "down" or v == H - 1 or v == 0:
        return CINTO[0]
    return CINTO[2 if v == 1 else 1]


# ================================================================ rosto: 3 px por unidade
ROSTO = [
    "asssssssssssssssa",
    "asssssssssssssssa",
    "aaaaaaaasssaaaaaa",
    "aaaaaaaasssaaaaaa",
    "asOOOOsasssOOOOsa",
    "asOOOOsasssOOOOsa",
    "aasssaassssaassaa",
    "aassssssssssssssa",
    "aassssssssssssssa",
    "aassssssssssssssa",
    "aassssssssssssssa",
]
PAL = {"s": "cdae9f", "a": "bb998c", "O": "ffffff"}


# ================================================================ modelo
def modelo():
    m = G.Mago("mago_geada")
    m.duras, m.cajado_base = DURA, 20.0
    m.skeleton((3.2, 16.6, 0), (3.5, 9.8, -.35), (3.6, 3.0, 0), (0, 30.6, -.8), (7.4, 29.0, 0), (8.7, 23.0, .4),
               (8.9, 16.4, 0))

    for side, s, n in (("right", 1, "d"), ("left", -1, "e")):
        pe, canela, coxa = side + "Foot", side + "Shin", side + "Leg"
        m.L(pe, f"sola_{n}", s, 1.1, 6.0, 0, 1.0, -3.9, 2.3, liso(BOTA, 1))
        m.L(pe, f"bota_{n}", s, 1.3, 5.8, 1.0, 3.6, -3.6, 2.1, pano(BOTA, ((.5, 0, 1),), (("north", .1, .45, 3, 2, BOTA[1]),)))
        m.L(canela, f"cano_{n}", s, 1.5, 5.6, 3.3, 5.4, -2.2, 2.0, pano(BOTA, ((.3, 0, 1),)))
        m.L(canela, f"pelo_bota_{n}", s, .9, 6.3, 5.0, 7.6, -2.6, 2.4,
            pano(PELUDO, barra=(0, 1, 2, 0, 1), fim=None, seed=1 + s))
        m.L(canela, f"canela_{n}", s, 1.7, 5.2, 7.2, 10.4, -1.7, 1.6, pano(CALCA, ((.5, 0, 1),)))
        m.L(coxa, f"coxa_{n}", s, 1.4, 5.3, 9.6, 17.0, -1.9, 1.9, pano(CALCA, ((.6, .2, 1),), (("north", .1, .7, 3, 2, CALCA[1]),)))

        a, f = side + "Arm", side + "Forearm"
        m.L(a, f"ombreira_{n}", s, 6.0, 10.8, 27.0, 31.6, -3.2, 3.4,
            manto(2 + s, barra=(0, 1, 2, 1, 3, 0), dobras=((.5, .3, 1),)))
        m.L(a, f"manga_{n}", s, 6.7, 10.4, 22.4, 28.0, -2.2, 2.3, manto(1 if s > 0 else 3))
        m.L(f, f"antebraco_{n}", s, 6.6, 10.7, 18.6, 23.8, -2.3, 2.4,
            manto(5 if s > 0 else 0, barra=(0, 1, 2, 0, 1), dobras=((.6, .1, 1),)))
        m.L(f, f"punho_{n}", s, 6.4, 11.0, 17.0, 19.8, -2.55, 2.65,
            manto(6 + s, barra=(0, 2, 1, 0, 1), dobras=()))
        m.L(f, f"mao_{n}", s, 7.1, 10.6, 14.4, 17.4, -1.7, 1.6, pano(PELE))
        m.L(f, f"dedos_{n}", s, 7.2, 10.5, 12.9, 14.6, -1.9, .1,
            mapa(["pkpkpkp", "pkpkpkp", "akakaka"], {"p": "c8a798", "a": "ad8b80", "k": "8a6b64"}, liso(PELE)))
        m.L(f, f"polegar_{n}", s, 6.3, 7.2, 14.0, 16.4, -1.9, -.6, liso(PELE, 1))

    # ---------------- tronco largo
    m.B("body", "bacia", -5.0, 5.0, 15.6, 19.0, -2.2, 2.4, pano(CALCA, ((.5, 0, 1),)))
    m.B("body", "barriga", -5.6, 5.6, 19.8, 24.4, -2.8, 3.0, manto(3, dobras=((.3, 0, 1), (.7, 0, 1))))
    m.B("body", "peito", -6.6, 6.6, 23.6, 30.6, -3.4, 3.6, manto(1, dobras=((.25, .3, 1), (.75, .4, 1))))
    m.B("body", "costas", -5.6, 5.6, 26.0, 31.4, 2.4, 4.4, manto(7, barra=(0, 1, 0, 2, 1, 0)))
    m.B("body", "trapezio", -5.8, 5.8, 29.8, 32.0, -2.6, 3.8, manto(2, fim=None, dobras=()))
    m.B("body", "cinto", -5.9, 5.9, 17.8, 20.4, -3.1, 3.3, cinto)
    for s, n in ((1, "d"), (-1, "e")):
        m.L("body", f"gola_{n}", s, 3.3, 6.2, 29.4, 33.0, -2.9, 1.2, manto(4 + s, barra=(1, 0, 2), fim=None), (0, 0, -s * 14),
            (s * 4.5, 30.5, -1))

    # ---------------- cristais das costas, um osso por lado
    for s, n in ((1, "d"), (-1, "e")):
        o = f"cristal_{n}"
        m.bone(o, "body", (s * 6.4, 30.5, 2.4))

        def c(nome, x, y0, y1, z, w, giro, seed, o=o, s=s, n=n):
            m.B(o, f"{nome}_{n}", s * x - w / 2, s * x + w / 2, y0, y1, z - w / 2, z + w / 2, gelo(seed),
                (giro[0], 45, -s * giro[1]), (s * x, y0, z))
            m.B(o, f"{nome}_ponta_{n}", s * x - w * .28, s * x + w * .28, y1 - .1, y1 + w * .55, z - w * .28, z + w * .28,
                gelo(seed + 3), (giro[0], 45, -s * giro[1]), (s * x, y0, z))

        c("cristal_grande", 6.4 if s > 0 else 6.0, 29.5, 36.2 if s > 0 else 36.8, 2.6, 2.2, (8, 10), 0)
        c("cristal_medio", 8.8, 29.6, 34.6, 2.0, 1.8, (6, 32), 2)
        c("cristal_baixo", 4.4, 30.0, 34.0, 3.8, 1.4, (22, -4), 4)
        if s > 0:
            c("cristal_fora", 10.0, 29.0, 33.0, 1.4, 1.3, (4, 54), 1)

    # ---------------- saia de pele: dois panos na frente, lados e atrás
    for s, n in ((1, "d"), (-1, "e")):
        o = f"aba_frente_{n}"
        m.pano_osso(o, (s * 3.6, 18.4, -3.0), "frente", s)
        m.L(o, f"pele_frente_{n}", s, 1.3, 6.0, 10.6, 18.4, -3.55, -2.45,
            manto(2 + s, barra=(3, 0, 2, 4, 1, 0), dobras=((.6, .2, 1),), sobe=(3, 5, 2, 6, 4)))
        o = f"aba_lado_{n}"
        m.pano_osso(o, (s * 5.6, 18.4, 0), "lado", s)
        m.L(o, f"pele_lado_{n}", s, 5.1, 6.6, 9.6, 18.4, -2.8, 2.9, manto(4 + s, barra=(1, 3, 0, 4, 2), dobras=((.5, .1, 1),)))
    m.pano_osso("tanga", (0, 18.4, -2.6), "frente", 0)
    m.B("tanga", "tanga", -1.6, 1.6, 12.4, 18.2, -2.9, -2.2, pano(CINTO, ((.5, .1, 1),), barra=(1, 0, 2)))
    m.pano_osso("aba_tras", (0, 18.4, 3.0), "tras")
    m.B("aba_tras", "pele_tras", -5.8, 5.8, 9.4, 18.4, 2.6, 3.8,
        manto(5, barra=(2, 0, 4, 1, 5, 2, 0, 3), dobras=((.3, .1, 1), (.7, .2, 1)), sobe=(3, 5, 4, 7, 2, 6)))

    cabeca(m)
    cajado(m)
    G.arma_guarda(m, G.guarda_base(RH, LH, AX, rp=[.15, -.55, 1]))
    return m


def cabeca(m):
    pele = pano(PELE)
    m.B("head", "pescoco", -2.0, 2.0, 29.8, 32.2, -2.4, 1.0, pele)
    m.B("head", "cabeca", -3.0, 3.0, 31.0, 36.8, -4.1, 1.4, per(pele, north=mapa(ROSTO, PAL, pele, "O")), ppu=3)
    m.B("head", "sobrancelha_d", .5, 3.0, 35.4, 36.1, -4.45, -4.0, cabelo(1), (0, 0, 8), (1.7, 35.7, -4.2))
    m.B("head", "sobrancelha_e", -3.0, -.5, 35.4, 36.1, -4.45, -4.0, cabelo(2), (0, 0, -8), (-1.7, 35.7, -4.2))
    m.B("head", "nariz", -.75, .75, 32.6, 34.9, -5.1, -4.0, mapa(["ssa", "ssa", "sss", "aaa"], PAL, pele))
    m.B("head", "bigode", -3.3, 3.3, 31.5, 32.9, -5.0, -3.9, cabelo(0))
    for s, n in ((1, "d"), (-1, "e")):
        m.L("head", f"bigode_ponta_{n}", s, 2.4, 3.9, 29.8, 32.2, -4.85, -3.9, cabelo(3 + s, True))
    # cabelo penteado para trás, em degraus, e o rabo amarrado
    m.B("head", "cab_topo", -3.3, 3.3, 36.4, 37.2, -4.0, 2.2, cabelo(2))
    m.B("head", "cab_alto", -1.9, 1.9, 36.9, 38.0, -4.3, -.6, cabelo(0), (-9, 0, 0), (0, 37.2, -4.0))
    for s, n in ((1, "d"), (-1, "e")):
        m.L("head", f"cab_crista_{n}", s, 1.6, 2.7, 36.9, 37.7, -3.0, 2.9, cabelo(4 + s), (8, 0, -s * 6), (s * 2.1, 37.2, -3.0))
    m.B("head", "cab_franja", -2.6, 2.6, 36.0, 37.0, -4.55, -3.7, cabelo(3, True))
    m.B("head", "cab_nuca", -3.4, 3.4, 30.8, 36.6, .9, 3.0, cabelo(1))
    for s, n in ((1, "d"), (-1, "e")):
        m.L("head", f"cab_lado_{n}", s, 2.8, 3.6, 32.0, 36.6, -2.8, 1.6, cabelo(2 + s))
        m.L("head", f"cab_mecha_{n}", s, 3.0, 3.9, 28.6, 34.0, -2.6, -.4, cabelo(5 + s, True))
        m.L("head", f"cab_tufo_{n}", s, 2.0, 3.6, 36.8, 37.7, .2, 2.6, cabelo(1 + s), (0, 0, -s * 22), (s * 2.6, 37.0, 1.2))
    m.B("head", "rabo_no", -2.0, 2.0, 35.4, 37.4, 2.2, 4.8, cabelo(4))
    m.B("head", "rabo_tira", -1.6, 1.6, 35.2, 37.6, 4.4, 5.2, liso(BARBA, 0))
    m.B("head", "rabo_ponta", -1.9, 1.9, 34.6, 36.8, 5.0, 6.6, cabelo(6, True), (-22, 0, 0), (0, 36.2, 5.0))
    m.pano_osso("cabelo_costas", (0, 34.0, 3.4), "tras", 0, "head")
    m.B("cabelo_costas", "cab_longo", -2.9, 2.9, 27.6, 34.6, 2.6, 4.9, cabelo(3))
    m.B("cabelo_costas", "cab_longo_ponta", -2.1, 2.3, 24.6, 28.2, 3.4, 5.1, cabelo(5, True))

    # barba: três degraus, nó azul e a ponta
    m.pano_osso("barba", (0, 31.6, -4.0), "barba", 0, "head")
    m.B("barba", "barba_alta", -3.7, 3.7, 28.0, 31.8, -5.0, -3.0, cabelo(1))
    m.B("barba", "barba_meio", -3.0, 3.0, 25.2, 28.6, -5.25, -3.2, cabelo(4))
    m.B("barba", "barba_baixa", -2.0, 2.1, 22.8, 25.8, -5.1, -3.5, cabelo(2))
    m.B("barba", "barba_no", -1.0, 1.0, 22.0, 23.2, -5.1, -3.9, liso(NO_AZUL, 2))
    m.B("barba", "barba_ponta", -1.3, 1.3, 19.2, 22.3, -5.0, -4.0, cabelo(6, True))


def cajado(m):
    """galho preso em gelo: trechos tortos, três dentes no alto, estacas de gelo que pendem."""
    cx, py = 8.9, 16.4
    m.bone("cajado", "rightForearm", (cx, py, 0))

    def alt(y):  # o alto do galho fica na altura do desenho
        return y if y <= 0 else y * .8

    def q(nome, dx, y0, y1, w, tinta, dz=0.0, rot=None, osso="cajado"):
        y0, y1 = alt(y0), alt(y1)
        m.B(osso, nome, cx + dx - w / 2, cx + dx + w / 2, py + y0, py + y1, dz - w / 2, dz + w / 2, tinta, rot)

    for i, (dx, y0, y1) in enumerate(((.1, -18.0, -12.0), (-.35, -12.4, -6.2), (.15, -6.6, 0), (0, -.4, 5.6),
                                      (-.4, 5.2, 11.0), (0, 10.6, 16.0), (-.3, 15.6, 18.0))):
        q(f"haste{i}", dx, y0, y1, 1.35, haste(i))
    q("gelo_ponta", .1, -20.0, -17.6, 1.1, gelo(1))
    for i, (dx, y) in enumerate(((-.1, -6.4), (-.2, 10.8))):
        q(f"gelo_no{i}", dx, y - .9, y + .9, 1.9, gelo_fosco(i))

    def galho(nome, a, b, w, tinta):
        a, b = (-a[0], alt(a[1]), a[2]), (-b[0], alt(b[1]), b[2])  # dentes para fora do corpo
        m.seg("cajado", nome, (cx + b[0], py + b[1], b[2]), (cx + a[0], py + a[1], a[2]), w, w, tinta, .3)

    galho("forq_d1", (-.2, 14.0, 0), (2.6, 16.0, 0), 1.2, haste(2))
    galho("forq_d2", (2.6, 16.0, 0), (2.5, 20.6, 0), 1.0, gelo_fosco(1))
    galho("forq_m", (-.2, 17.4, 0), (-1.6, 19.4, 0), 1.0, haste(4))
    galho("forq_m2", (-1.6, 19.4, 0), (-1.2, 21.4, 0), .85, gelo_fosco(3))
    galho("forq_e1", (-.2, 11.6, 0), (-2.4, 13.0, 0), 1.0, haste(1))
    galho("forq_e2", (-2.4, 13.0, 0), (-2.6, 16.4, 0), .85, gelo_fosco(2))
    q("gelo_pinga1", 2.3, 9.4, 12.8, .8, gelo_fosco(0))
    q("gelo_pinga2", -2.6, 13.2, 16.2, .8, gelo_fosco(4))
    q("gelo_lasca1", -2.5, 20.2, 21.6, .65, gelo(2))

    # a energia do alto: um nó de gelo que incha e três cacos em órbita (guardados dentro da haste)
    m.bone("chama", "cajado", (cx, py + 13.9, 0))
    m.cbox("chama", "gelo_miolo", (cx - .2, py + 13.9, 0), (1.5, 2.2, 1.5), gelo(3), (0, 45, 0))
    for i in range(3):
        m.bone(f"faisca{i + 1}", "chama", (cx - .2, py + 13.9, 0))
        m.cbox(f"faisca{i + 1}", f"faisca{i + 1}", (cx - .2, py + 13.9, 0), (.7, 1.1, .7), gelo(i), (35, 0, 35))
    m.bone("orbe", "leftForearm", (-8.9, 16.0, 0))
    m.cbox("orbe", "orbe", (-8.9, 16.0, 0), (1.2, 1.2, 1.2), gelo(1), (35, 0, 45))
    m.cbox("orbe", "orbe_miolo", (-8.9, 16.0, 0), (.7, 2.0, .7), gelo(4), (0, 45, 0))


# ================================================================ clipes
BASE = G.guarda_base(RH, LH, AX, rp=[.15, -.55, 1], body_r=[-6, 0, 0], head_r=[4, 0, 0], rf=[.4, 0, .5], lf=[-.4, 0, -.7], rfy=-12,
                     lfy=12, fs=1.0, es=0.0, orb=0.0, duas=0.0, solto=0.0, solto_p=[13.0, 1.4, -2.0], vao=4.4, cris=1.0)


def tr(keys, t):
    return K.track(BASE, keys, t)


def q_idle(t):
    k = TAU * t / DURA["idle"]
    r, r2 = math.sin(k), math.sin(k - .9)
    olha = math.sin(k + 1.1)
    return dict(BASE, body_r=[-6 + 2.0 * r, 2 * olha, 0], body_p=[0, .35 * r, 0], head_r=[3 - 2 * r2, 9 * olha, 0],
                rh=[RH[0], RH[1] + .25 * r2, RH[2]], lh=[LH[0] - .4 * r, LH[1] + .5 * r2, LH[2] - .3 * r],
                ax=[.07 + .015 * math.sin(2 * k), 1, -.07 + .015 * r], cris=1.0 + .05 * math.sin(2 * k), fs=1.0 + .08 * math.sin(3 * k))


def q_anda(t):
    u = t / DURA["anda"]
    k = TAU * u
    zr, yr, pr = K.gait(u, PASSADA, 2.2, APOIO)
    zl, yl, pl = K.gait(u + .5, PASSADA, 2.2, APOIO)
    b = math.sin(2 * k)
    bate = math.sin(k)
    return dict(BASE, root_p=[.8 * math.sin(k), -.7 + .55 * b, 0], body_r=[-9 - 2 * b, 6 * bate, 4 * math.sin(k)],
                head_r=[7 + 2 * b, -5 * bate, -3 * math.sin(k)], rf=[.4, yr, zr], lf=[-.4, yl, zl], rfp=pr, lfp=pl,
                rh=[11.6, 21.0 - .7 * b, -6.0 + 1.8 * math.sin(k)], lh=[-10.0, 17.2, -.8 - 4.0 * math.sin(k)],
                ax=[.08, 1, -.14 + .13 * math.sin(k)], vento=7 + 3 * b, cris=1.0 + .04 * b)


def q_conjura(t):
    """o cajado sobe reto e alto ao lado, o queixo ergue, a mão livre vai à frente e os cristais crescem."""
    k = TAU * t / DURA["conjura"]
    sobe, treme = math.sin(2 * k), math.sin(8 * k)
    return dict(BASE, root_p=[0, -1.0 + .25 * sobe, 0], body_r=[8 + 1.5 * sobe, -10, 0], body_p=[0, .25 * sobe, 0],
                head_r=[5 + 2 * sobe, 10, 0], rf=[1.3, 0, 2.6], lf=[-1.2, 0, -3.0], rfy=-24,
                rh=[12.4 + .1 * treme, 34.4 + .5 * sobe, -3.6], rp=[1, -.5, .3],
                lh=[-12.6, 24.0 + .6 * sobe, -7.0], lp=[-.6, -1, .3],
                ax=[.13 + .02 * treme, 1, -.1], fs=2.1 + .45 * sobe, es=1.0, orb=.85 + .15 * sobe,
                cris=1.32 + .12 * sobe + .02 * treme, abre=6 + 3 * sobe, vento=2 * treme)


def q_solta(t):
    a = q_conjura(0)
    puxa = dict(body_r=[14, -22, 0], head_r=[-3, 20, 0], rh=[12.4, 33.0, 2.0], ax=[.12, 1, .36], lh=[-7.0, 27.0, -9.0],
                fs=2.8, cris=1.5, abre=4)
    bate = dict(root_p=[0, -3.0, -1.6], body_r=[-22, 16, 0], head_r=[18, -13, 0], rf=[1.4, 0, 4.0], lf=[-1.2, 0, -6.0],
                rh=[10.4, 25.0, -11.6], rp=[1, -.6, .4], ax=[-.03, .36, -1], lh=[-11.8, 21.0, 4.0], lp=[-1, 0, .6],
                fs=2.9, es=1.0, orb=0.0, vento=14, abre=10, cris=.85)
    fica = dict(bate, body_r=[-25, 18, 0], rh=[10.4, 24.0, -11.8], ax=[-.04, .28, -1], fs=2.0, es=.35, vento=6, abre=4)
    return K.track(a, [(0, {}), (.09, puxa, "out"), (.2, bate, "io"), (.3, fica, "out"),
                       (.5, {n: v for n, v in BASE.items()}, "io")], t)


def q_area(t):
    """as duas mãos erguem o cajado em pé acima da cabeça, como uma estaca, e o cravam no chão em 0,8 s."""
    junta = dict(body_r=[-8, 0, 0], head_r=[0, 0, 0], rh=[3.4, 27.0, -12.4], rp=[1, -.5, .2], ax=[0, 1, -.03], duas=1.0,
                 vao=4.4, lp=[-1, -.6, .2], rf=[1.2, 0, 1.0], lf=[-1.2, 0, -1.4])
    alto = dict(junta, root_p=[0, .7, 0], body_r=[10, 0, 0], head_r=[6, 0, 0], rh=[8.6, 40.0, -6.4], rp=[1, -.2, .3],
                ax=[1, .04, 0], vao=17.2, lp=[-1, -.2, .3], rf=[1.2, .6, 1.0], lf=[-1.2, .6, -1.4], rfp=-14, fs=2.4, es=1.0,
                cris=1.45, abre=3)
    topo = dict(alto, root_p=[0, 1.0, 0], body_r=[13, 0, 0], rh=[8.6, 41.0, -5.8], fs=2.8, cris=1.6)
    bate = dict(junta, root_p=[0, -5.6, -.6], body_r=[-28, 0, 0], head_r=[24, 0, 0], rf=[2.6, 0, 3.4], lf=[-2.6, 0, -4.2],
                rknee=[.5, 0, -1], lknee=[-.5, 0, -1], rfy=-24, lfy=24, rh=[3.4, 22.0, -13.8], rp=[1, -.2, .5],
                lp=[-1, -.2, .5], ax=[0, 1, -.02], rfp=0, lfp=0, fs=2.8, es=1.0, abre=16, cris=.75, vento=0)
    fica = dict(bate, root_p=[0, -5.2, -.6], body_r=[-26, 0, 0], fs=2.0, es=.5, abre=7, cris=1.25)
    return tr([(0, {}), (.24, junta, "io"), (.55, alto, "out"), (.66, topo, "io"), (.8, bate, "io"), (.95, fica, "out"),
               (1.2, {}, "io")], t)


def q_passo(t):
    junta = dict(root_p=[0, -3.0, -.6], body_r=[-18, 0, 0], head_r=[13, 0, 0], rf=[1.0, 0, 1.6], lf=[-1.0, 0, -1.6],
                 rh=[12.4, 19.4, -5.0], ax=[.05, 1, -.08], lh=[-10.6, 18.4, -3.0], cris=.9)
    voa = dict(root_p=[0, 1.4, 1.6], body_r=[-32, -8, 0], head_r=[28, 6, 0], rf=[1.0, 4.4, 6.4], lf=[-1.0, 2.8, -3.6],
               rfp=-35, lfp=18, rh=[13.0, 21.0, -8.0], rp=[1, -.4, .6], ax=[.28, .85, -.45], lh=[-12.0, 29.0, -8.0],
               lp=[-1, -.5, .2], vento=-30, abre=14, cris=1.2)
    cai = dict(junta, root_p=[0, -3.8, .4], body_r=[-23, -4, 0], head_r=[18, 3, 0], rf=[1.2, 0, 5.0], lf=[-1.2, 0, -2.8],
               vento=-8, abre=8, cris=.85)
    return tr([(0, {}), (.07, junta, "out"), (.2, voa, "out"), (.36, cai, "io"), (.5, {}, "io")], t)


def q_quebra(t):
    k = TAU * t / DURA["quebra"]
    a, b = math.sin(k), math.sin(2 * k + .7)
    return dict(BASE, root_p=[1.7 * a, -3.2 - .5 * b, .6 * math.cos(k)], body_r=[-18 - 6 * b, 8 * a, -9 * a],
                head_r=[-16 - 6 * math.sin(2 * k), 15 * math.sin(k - 1.1), 13 * math.sin(k - .7)],
                rf=[1.8, max(0, -math.sin(k)) * 1.5, 1.2], lf=[-1.8, max(0, math.sin(k)) * 1.5, -1.6],
                rknee=[.5, 0, -1], lknee=[-.5, 0, -1], rfy=-20, lfy=20,
                rh=[13.0 - .7 * a, 20.0, -8.6], rp=[1, -.7, .5], ax=[-.08 * a, 1, .18 + .05 * b],
                lh=[-3.4, 31.0 - 1.4 * b, -9.6], lp=[-1, -.7, .2],
                cris=.78 + .14 * math.sin(9 * k) * math.sin(2 * k), fs=.7, abre=3 + 2 * b)


def q_morre(t):
    solavanco = dict(root_p=[0, .2, 1.0], body_r=[15, -8, 4], head_r=[20, 0, 8], rh=[13.6, 26.0, -5.0], ax=[.2, 1, .1],
                     lh=[-13.6, 26.0, -3.0], lp=[-1, -.4, .5], abre=8, cris=1.5)
    joelho = dict(root_p=[0, -9.2, 0], body_r=[-8, 4, -3], head_r=[-22, 0, -6], rf=[.8, -.2, 3.8], lf=[-.8, -.2, 3.0],
                  rfp=-62, lfp=-62, rknee=[.1, -.4, -1], lknee=[-.1, -.4, -1], rh=[13.4, 17.0, -6.0], ax=[.4, .9, -.2],
                  lh=[-10.6, 15.0, -3.0], abre=10, cris=1.0)
    tomba = dict(joelho, root_p=[0, -10.0, -.6], body_r=[-44, 7, -5], head_r=[-4, 8, -4], rh=[13.6, 23.0, -9.0],
                 lh=[-11.0, 22.0, -10.0], solto=.55, solto_p=[14.0, 8.0, -4.0], ax=[.28, .45, -.85], cris=.9, fs=.7)
    chao = dict(joelho, root_p=[0, -12.4, -1.0], body_r=[-84, 9, -6], head_r=[42, 30, -12], rf=[1.8, -.6, 5.6],
                lf=[-1.8, -.6, 5.0], rknee=[1, .1, -.2], lknee=[-1, .1, -.2], rh=[12.6, 33.0, -5.0], rp=[1, 0, .2],
                lh=[-11.0, 34.0, -4.0], lp=[-1, 0, .2], solto=1.0, solto_p=[15.4, 1.8, -3.0], ax=[.14, 0, -1], fs=.3,
                abre=20, cris=.55)
    quica = dict(chao, body_r=[-78, 9, -6], solto_p=[15.4, 2.6, -3.0])
    fim = dict(chao, body_r=[-86, 9, -6], cris=.45, fs=.2)
    return tr([(0, {}), (.14, solavanco, "out"), (.46, joelho, "in"), (.66, tomba, "in"), (.86, chao, "in"),
               (.98, quica, "out"), (1.2, fim, "in")], t)


FUNCOES = dict(idle=q_idle, anda=q_anda, conjura=q_conjura, solta=q_solta, area=q_area, passo=q_passo,
               quebra=q_quebra, morre=q_morre)


def extra(m, pose, q, t):
    """cristais que incham, o nó de gelo no alto do cajado, cacos em órbita e a lasca na mão livre."""
    cris = q.get("cris", 1.0)
    for n, s in (("d", 1), ("e", -1)):
        v = cris + (.03 * math.sin(TAU * 5 * t + s) if cris > 1.2 else 0)
        pose[f"cristal_{n}"] = {"s": [round(.7 + .3 * v, 3), round(v, 3), round(.7 + .3 * v, 3)],
                                "r": [0, 0, round(-s * (cris - 1) * 16, 3)]}
    fs = q.get("fs", 1.0)
    pose["chama"] = {"s": [round(fs, 3)] * 3}
    es = q.get("es", 0.0)
    for i in range(3):
        a = TAU * (t / .8 + i / 3)
        r = 4.6 * es
        pose[f"faisca{i + 1}"] = {"p": [round(r * math.cos(a) / fs, 3), round(es * (1.4 * math.sin(2 * a + i)) / fs, 3),
                                        round(r * math.sin(a) / fs, 3)]}
    orb = q.get("orb", 0.0)
    if orb > 0:
        mao = G.mao_mundo(m, pose, "left")
        K.place(m, pose, {}, "orbe", G.eixo_R([0, 1, 0], 30 * math.sin(TAU * t / .8)), [mao[0] - .4 * orb, mao[1] + 3.6 * orb, mao[2] - .6 * orb])
        pose["orbe"]["s"] = [round(1 + 1.0 * orb + .2 * math.sin(TAU * 5 * t), 3)] * 3


def apoia(m, pose, q, t):
    """caído: o corpo nunca entra no chão."""
    soltos = ("cajado", "chama", "orbe", "faisca1", "faisca2", "faisca3")
    low = K.low_of(m, pose, lambda c: c["bone"] not in m.panos and c["bone"] not in soltos
                   and not c["bone"].startswith("cristal"))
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
        G.assar(m, nome, DURA[nome], "loop" if nome in LACOS else "hold", FUNCOES[nome], tudo)


def montado():
    m = modelo()
    clipes(m)
    return m


def main():
    G.gravar(montado(), CLIPES)


if __name__ == "__main__":
    main()
