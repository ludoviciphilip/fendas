#!/usr/bin/env python3
"""Andarilho (fendas:mago_andarilho): manto azul remendado com capuz, mochila enorme de pergaminhos, lanterna que
flutua ao lado e cajado simples. Pacífico, simpático, com humor. 34 px até o alto da mochila (capuz em 32).

fendas:estado -> 0 idle, 1 anda, 2 conversa, 3 some (0,8 s, termina invisível).
Rodar: (ulimit -S -v 3000000; /usr/bin/python3 art/blockbench/build_mago_andarilho.py)
"""
import math
import sys

sys.dont_write_bytecode = True
import bandidos_kit as K
import magos_kit as G
from magos_kit import TAU, bloco, brilho, liso, mapa, pano, per, rampa

AZUL = rampa("28366a", "3a4e8c", "4c66a8", "6683bc")
INDIGO = rampa("272862", "383a80", "4a4c9c", "6062b2")
ROXO = rampa("33284a", "473862", "5c4a7a", "736092")
MALVA = rampa("4b3250", "66456a", "825a80", "9c7496")
OLIVA = rampa("33381f", "4a522c", "64703a", "7f8c4c")
CLARO = rampa("3f5f7a", "52799a", "6a95b2", "88b0c8")
ESCURO = rampa("0e1024", "171a36", "21254a", "2e3462")
COURO = rampa("35210f", "55351c", "6e4526", "8a5a32")
BOTA = rampa("341f0e", "4e3017", "69421f", "84562a")
PAPEL = rampa("9a825a", "c2a977", "e0ca98", "f2e2b8")
PELE = rampa("8e5e45", "b58064", "d29e7e", "e6b897")
MADEIRA = rampa("412a14", "5f3e1e", "7e552a", "9c6e3a")
FERRO = rampa("1f1d1d", "34302f", "4d4845", "6b6560")
LUZ = ("c96a0c", "f29a1a", "ffc535", "fff0a0")

CLIPES = ("idle", "anda", "conversa", "some")
DURA = {"idle": 6.0, "anda": 1.1, "conversa": 4.8, "some": .8}
LACOS = ("idle", "anda", "conversa")
PASSADA, APOIO = 6.0, .6

RH, LH, AX = [4.9, 17.4, -7.1], [-6.0, 13.4, -.8], [0, 1, .01]
LANT = (-8.0, 21.0, -3.6)


# ================================================================ pintura
def remendo(r, *m, **k):
    return pano(r, *m, **k)


def pontos(face, fu, fv, w, h, rampa_):
    """remendo com costura: miolo da cor, borda um tom abaixo."""
    return [(face, fu, fv, w, h, rampa_[1]), (face, fu, fv, max(1, w - 1), max(1, h - 1), rampa_[2])]


def couro(f, u, v, W, H):
    if f == "up":
        return COURO[3]
    if f == "down":
        return COURO[0]
    if u in (0, W - 1) or v == H - 1:
        return COURO[1]
    return COURO[3 if v == 0 else 2]


ESPIRAL = [
    "dddddddd",
    "dllllllm",
    "dlddddlm",
    "dldllmdm",
    "dldldmdm",
    "dldmmmlm",
    "dlddddlm",
    "dmmmmmmm",
]
PAL_ESP = {"d": "8c7449", "m": "b59c6b", "l": "ecdaae"}


def rolo(seed=0, eixo="x"):
    """pergaminho enrolado: listras ao comprido e a espiral nas pontas."""
    def lado(f, u, v, W, H):
        if f == "up":
            return PAPEL[3 if ((u + seed) // 5) % 3 else 2]
        if f == "down":
            return PAPEL[0]
        if v == H - 1:
            return PAPEL[0]
        if v == 0:
            return PAPEL[3]
        if (u + seed * 3) % 11 == 0:
            return PAPEL[1]
        return PAPEL[1 if v >= H * .7 else 2]
    ponta = mapa(ESPIRAL, PAL_ESP, lado)
    if eixo == "x":
        return per(lado, east=ponta, west=ponta)
    return per(lado, up=ponta, down=ponta)


def fita(f, u, v, W, H):
    return MALVA[1] if 2 <= v < 4 else PAPEL[0 if v == H - 1 else 3 if u == 0 or f == "up" else 2]


ROSTO = [  # 14 x 14 (3 px por unidade)
    "hhhhhhhhhhhhhh",
    "shhssssssshhss",
    "ssssssssssssss",
    "sbbbsssssbbbss",
    "ssssssssssssss",
    "sswksssssskwss",
    "sskksssssskkss",
    "ssssssssssssss",
    "srrssssssssrrs",
    "ssssssssssssss",
    "ssssssssssssss",
    "ssssmmmmmmmsss",
    "asssssssssssaa",
    "aaasssssssaaaa",
]
PAL_ROSTO = {"h": "4a2c18", "s": "d29e7e", "a": "b58064", "b": "4a2c18", "w": "f4e8da", "k": "1c1010", "r": "d28a74",
             "m": "6e3a30"}


def vidro(f, u, v, W, H):
    if u in (0, W - 1) or v in (0, H - 1):
        return (G.hexc(LUZ[1]), True)
    d = abs(u - (W - 1) / 2) / W + abs(v - (H - 1) / 2) / H
    return (G.hexc(LUZ[3 if d < .22 else 2]), True)


# ================================================================ modelo
def modelo():
    m = G.Mago("mago_andarilho")
    m.duras, m.cajado_base, m.folga = DURA, 17.3, .05
    m.skeleton((2.2, 12.4, 0), (2.4, 7.2, -.3), (2.5, 2.3, 0), (0, 24.0, -1.2), (4.3, 22.4, 0), (5.1, 18.0, .3),
               (5.7, 13.4, 0))

    for side, s, n in (("right", 1, "d"), ("left", -1, "e")):
        pe, canela, coxa = side + "Foot", side + "Shin", side + "Leg"
        m.L(pe, f"sola_{n}", s, .9, 4.3, 0, .8, -3.2, 1.7, liso(BOTA, 1))
        m.L(pe, f"bota_{n}", s, 1.0, 4.2, .8, 2.6, -3.0, 1.55, pano(BOTA, ((.5, 0, 1),)))
        m.L(canela, f"cano_{n}", s, 1.1, 4.0, 2.3, 7.4, -1.35, 1.35, pano(BOTA, ((.3, 0, 1),)))
        m.L(coxa, f"coxa_{n}", s, .8, 3.6, 7.0, 12.9, -1.3, 1.3, pano(ESCURO))

        a, f = side + "Arm", side + "Forearm"
        m.L(a, f"manga_{n}", s, 3.6, 6.3, 17.4, 22.8, -1.4, 1.5,
            pano(INDIGO, ((.6, .2, 1),), pontos("*", .1, .4, 3, 3, AZUL)))
        m.L(f, f"antebraco_{n}", s, 3.85, 6.55, 14.9, 18.3, -1.45, 1.55, pano(INDIGO, ((.4, .1, 1),), seed=s))
        m.L(f, f"punho_{n}", s, 3.75, 6.75, 14.0, 15.8, -1.6, 1.7, pano(MALVA, ((.5, 0, 1),)))
        m.L(f, f"mao_{n}", s, 4.55, 6.65, 12.2, 14.3, -1.05, 1.05, pano(PELE))
        m.L(f, f"dedos_{n}", s, 4.65, 6.55, 11.3, 12.5, -1.2, -.1,
            mapa(["pkpkp", "akaka"], {"p": "d29e7e", "a": "b58064", "k": "6a4230"}, liso(PELE)))
        m.L(f, f"polegar_{n}", s, 4.05, 4.65, 12.2, 13.8, -1.2, -.35, liso(PELE, 1))

    # ---------------- tronco: túnica roxa, manto aberto, cinto, alças, capa dos ombros
    m.B("body", "bacia", -3.0, 3.0, 12.0, 15.6, -1.7, 1.7, pano(ROXO))
    m.B("body", "tronco", -3.3, 3.3, 15.4, 23.2, -2.0, 1.8, pano(ROXO, ((.5, .2, 1),)))
    for s, n in ((1, "d"), (-1, "e")):
        m.L("body", f"manto_{n}", s, 1.5, 3.8, 15.2, 23.3, -2.4, 2.1,
            pano(AZUL, ((.45, .15, 1),), pontos("north", .1, .5, 3, 3, INDIGO), seed=2 + s))
        m.L("body", f"ombro_{n}", s, 2.4, 6.4, 20.4, 23.4, -2.6, 2.4,
            pano(AZUL, ((.35, .2, 1),),
                 pontos("north", .15, .2, 4, 3, CLARO if s < 0 else INDIGO) + pontos("*", .55, .4, 3, 3, MALVA if s > 0 else CLARO),
                 barra=(0, 1, 2, 0, 1, 0), seed=1 + s))
        m.L("body", f"ombro_alto_{n}", s, 2.0, 5.6, 23.0, 24.2, -2.3, 2.2, pano(AZUL, seed=3 + s))
        m.L("body", f"alca_{n}", s, 1.9, 3.1, 17.0, 24.45, -2.95, -2.35, pano(COURO, ((.5, 0, 1),)))
        m.L("body", f"alca_topo_{n}", s, 1.9, 3.1, 23.9, 24.6, -2.9, 2.6, couro)
    m.B("body", "gola", -2.6, 2.6, 22.6, 24.6, -2.55, .6, pano(ESCURO))
    m.B("body", "cinto", -3.95, 3.95, 15.3, 17.0, -2.65, 2.35, couro)
    m.B("body", "bolsa_alca", 3.5, 4.3, 14.4, 16.4, -.9, 1.0, couro)
    m.B("body", "bolsa", 3.7, 5.3, 10.8, 14.8, -1.6, 2.2, couro)
    m.B("body", "bolsa_tampa", 3.8, 5.5, 13.2, 15.0, -1.8, 2.4, couro)
    m.B("body", "bolsa_fivela", 5.35, 5.7, 12.8, 13.9, -.1, .7, liso(FERRO, 3))

    # ---------------- saia: dois panos do manto, a túnica no meio, lados e atrás
    for s, n in ((1, "d"), (-1, "e")):
        o = f"aba_frente_{n}"
        m.pano_osso(o, (s * 2.4, 15.6, -2.1), "frente", s)
        m.L(o, f"aba_alta_{n}", s, 1.5, 3.9, 9.6, 15.6, -2.55, -1.9,
            pano(AZUL, ((.6, .1, 1),), pontos("north", .2, .5, 3, 3, INDIGO if s > 0 else CLARO), seed=s))
        m.L(o, f"aba_baixa_{n}", s, 1.7, 4.5, 4.9, 10.2, -2.7, -2.0,
            pano(AZUL, ((.4, 0, 1),),
                 pontos("north", .3, .2, 4, 4, OLIVA) if s < 0 else pontos("north", .2, .55, 3, 3, INDIGO),
                 barra=(1, 0, 0, 2, 0, 1), seed=2 + s))
        o = f"aba_lado_{n}"
        m.pano_osso(o, (s * 3.4, 15.6, 0), "lado", s)
        m.L(o, f"lado_alto_{n}", s, 3.0, 4.0, 9.6, 15.6, -2.1, 2.1, pano(INDIGO, ((.5, .1, 1),), seed=1))
        m.L(o, f"lado_baixo_{n}", s, 3.3, 4.8, 4.9, 10.2, -2.3, 2.4,
            pano(AZUL, ((.4, 0, 1),),
                 pontos("east", .3, .2, 4, 4, OLIVA) + pontos("west", .4, .5, 3, 3, MALVA), barra=(0, 1, 0, 2, 0), seed=4 + s))
    m.pano_osso("tunica", (0, 15.6, -2.0), "frente", 0)
    m.B("tunica", "tunica_alta", -1.7, 1.7, 9.6, 15.6, -2.3, -1.7, pano(ROXO, ((.5, .1, 1),)))
    m.B("tunica", "tunica_baixa", -2.1, 2.1, 4.4, 10.2, -2.4, -1.8, pano(ROXO, ((.3, 0, 1), (.75, .2, 1)), barra=(0, 1, 0)))
    m.pano_osso("aba_tras", (0, 15.6, 2.0), "tras")
    m.B("aba_tras", "tras_alta", -3.6, 3.6, 9.6, 15.6, 1.6, 2.4, pano(AZUL, ((.3, .1, 1), (.7, .1, 1))))
    m.B("aba_tras", "tras_baixa", -4.3, 4.3, 4.9, 10.2, 1.8, 2.7,
        pano(AZUL, ((.25, 0, 1), (.6, 0, 1)), pontos("south", .55, .2, 4, 4, INDIGO), fim=ROXO, sobe=(2, 2, 3, 2)))

    mochila(m)
    cabeca(m)
    cajado(m)
    lanterna(m)
    G.arma_guarda(m, G.guarda_base(RH, LH, AX, rp=[.5, -1, .3]))
    return m


def mochila(m):
    """quadro de couro cheio de pergaminhos: dois grandes em cima, um embaixo, dois em pé nos bolsos."""
    m.bone("mochila", "body", (0, 22.0, 2.4))
    B = m.B
    B("mochila", "saco", -5.0, 5.0, 14.4, 28.9, 2.3, 8.2, pano(COURO, ((.2, .2, 1), (.8, .1, 1))))
    B("mochila", "saco_tampa", -5.3, 5.3, 25.0, 29.4, 2.1, 8.9, couro)
    B("mochila", "bolso_tras", -4.3, 4.3, 16.0, 21.8, 8.0, 9.6, couro)
    B("mochila", "bolso_aba", -4.6, 4.6, 20.4, 22.6, 7.9, 9.95, couro)
    for s, n in ((1, "d"), (-1, "e")):
        m.L("mochila", f"fivela_{n}", s, 1.8, 3.0, 23.6, 25.6, 8.8, 9.35, liso(FERRO, 3))
        m.L("mochila", f"bolso_lado_{n}", s, 4.8, 6.5, 15.2, 21.6, 3.2, 8.0, couro)
        m.L("mochila", f"bolso_lado_aba_{n}", s, 4.9, 6.8, 19.8, 21.9, 3.0, 8.2, couro)
        m.L("mochila", f"canudo_a_{n}", s, 5.0, 6.6, 20.6, 26.8, 3.5, 5.3, rolo(1 + s, "y"))
        m.L("mochila", f"canudo_b_{n}", s, 5.0, 6.4, 20.6, 25.2, 5.6, 7.2, rolo(3 + s, "y"))
        m.L("mochila", f"canudo_fita_{n}", s, 4.95, 6.75, 22.0, 22.9, 3.35, 5.45, liso(MALVA, 1))
    # os rolos de cima, atados por duas correias
    m.bone("rolos", "mochila", (0, 29.2, 5.5))
    B("rolos", "rolo_tras", -7.4, 7.2, 29.2, 33.4, 5.4, 9.6, rolo(0))
    B("rolos", "rolo_frente", -7.0, 7.5, 29.4, 33.0, 1.8, 5.6, rolo(2))
    B("rolos", "rolo_cima", -6.6, 6.8, 32.2, 34.2, 3.8, 7.4, rolo(4))
    for s, n in ((1, "d"), (-1, "e")):
        m.L("rolos", f"correia_topo_{n}", s, 3.2, 4.2, 33.9, 34.6, 2.9, 8.0, couro)
        m.L("rolos", f"correia_tras_{n}", s, 3.2, 4.2, 28.8, 34.2, 9.3, 10.0, couro)
        m.L("rolos", f"correia_frente_{n}", s, 3.2, 4.2, 28.8, 34.2, 1.4, 2.1, couro)
    m.bone("rolo_baixo", "mochila", (0, 14.6, 6.5))
    B("rolo_baixo", "rolo_baixo", -6.4, 6.4, 10.2, 14.6, 5.2, 9.6, rolo(5))
    for s, n in ((1, "d"), (-1, "e")):
        m.L("rolo_baixo", f"tira_baixo_{n}", s, 2.8, 3.8, 9.9, 15.2, 9.3, 10.0, couro)
        m.L("rolo_baixo", f"tira_fundo_{n}", s, 2.8, 3.8, 9.8, 10.5, 5.0, 10.0, couro)


def cabeca(m):
    pele = pano(PELE, topo=False)
    def capuz(f, u, v, W, H):
        if f == "up":
            return AZUL[3 if v > 0 else 2]
        if f == "down":
            return AZUL[0]
        return AZUL[3 if v == 0 else 1 if (G._col(f, u, W) + v // 3) % 9 == 4 else 2]
    m.B("head", "pescoco", -1.3, 1.3, 23.2, 25.0, -2.6, -.2, liso(PELE, 1))
    m.B("head", "cabeca", -2.35, 2.35, 24.4, 29.4, -4.6, -.6, per(pele, north=mapa(ROSTO, PAL_ROSTO, pele)), ppu=3)
    m.B("head", "nariz", -.55, .55, 26.3, 27.9, -5.2, -4.5, mapa(["sa", "ss", "aa"], PAL_ROSTO, pele))
    m.B("head", "capuz_topo", -3.0, 3.0, 29.2, 31.0, -5.05, 1.4, capuz)
    m.B("head", "capuz_alto", -2.5, 2.5, 30.8, 31.9, -4.5, .8, capuz)
    m.B("head", "capuz_tras", -2.9, 2.9, 23.6, 29.6, -.8, 1.2, pano(AZUL, ((.3, 0, 1), (.7, 0, 1)), seed=1))
    for s, n in ((1, "d"), (-1, "e")):
        m.L("head", f"capuz_lado_{n}", s, 2.2, 3.15, 23.6, 29.6, -5.0, .6, pano(AZUL, ((.6, 0, 1),), seed=2 + s))
        m.L("head", f"capuz_queda_{n}", s, 2.3, 3.4, 22.2, 24.4, -4.0, .8, pano(AZUL, barra=(0, 1, 0), seed=s))
        m.L("head", f"mecha_{n}", s, 1.5, 2.4, 28.7, 29.5, -4.85, -4.4, liso(COURO, 1))


def cajado(m):
    cx, py = 5.7, 13.4
    m.bone("cajado", "rightForearm", (cx, py, 0))
    madeira = pano(MADEIRA, ((.5, 0, .5), (.3, .6, 1)), (("*", 0, .4, 2, 2, MADEIRA[0]),))

    def q(nome, dx, y0, y1, w, tinta):
        m.B("cajado", nome, cx + dx - w / 2, cx + dx + w / 2, py + y0, py + y1, -w / 2, w / 2, tinta)

    q("haste_baixo", 0, -17.3, -7.8, .85, madeira)
    q("haste_meio", .15, -8.2, -1.0, .85, madeira)
    q("haste_alto", 0, -1.4, 3.6, .95, madeira)
    q("haste_no", .05, 3.3, 4.2, 1.15, bloco(MADEIRA))


def lanterna(m):
    x, y, z = LANT
    m.bone("lanterna", "root", (x, y + 2.6, z))

    def B(nome, meia, y0, y1, tinta, prof=None):
        p = prof or meia
        m.B("lanterna", nome, x - meia, x + meia, y + y0, y + y1, z - p, z + p, tinta)

    B("lant_base", 1.35, -2.6, -1.9, bloco(COURO))
    B("lant_vidro", 1.0, -2.0, 1.4, vidro)
    for i, (dx, dz) in enumerate(((1, 1), (1, -1), (-1, 1), (-1, -1))):
        m.B("lanterna", f"lant_haste{i}", x + dx * 1.1 - .2, x + dx * 1.1 + .2, y - 2.0, y + 1.5,
            z + dz * 1.1 - .2, z + dz * 1.1 + .2, liso(COURO, 1))
    B("lant_topo", 1.45, 1.35, 2.1, bloco(COURO, 1))
    B("lant_bico", .7, 2.0, 2.8, bloco(FERRO))
    B("lant_argola", .3, 2.7, 3.5, liso(FERRO, 2), prof=.7)


# ================================================================ clipes
BASE = G.guarda_base(RH, LH, AX, rp=[.5, -1, .3], body_r=[-4, 0, 0], head_r=[3, 0, 0], rf=[.2, 0, .3],
                     lf=[-.2, 0, -.4], duas=0.0, solto=0.0, solto_p=[0, 0, 0], vao=3.6,
                     lant=[0, 0, 0], lrot=[0, 0, 0], moch=0.0, some=0.0)


def tr(keys, t):
    return K.track(BASE, keys, t)


def q_idle(t):
    """respira, olha a lanterna e, de vez em quando, dá um pulinho para ajeitar o peso da mochila."""
    k = TAU * t / 3
    r, r2 = math.sin(k), math.sin(k - .8)
    ajeita = tr([(0, {}), (3.3, {}), (3.55, dict(root_p=[0, -1.0, 0], body_r=[-10, 0, 0], moch=-.5), "out"),
                 (3.75, dict(root_p=[0, .5, 0], body_r=[2, 0, 0], head_r=[6, 0, 0], moch=1.6, lh=[-6.6, 16.0, -1.4]), "out"),
                 (3.98, dict(root_p=[0, -.7, 0], body_r=[-7, 0, 0], moch=-.7), "in"),
                 (4.3, dict(moch=.25), "out"), (4.7, {}), (6.0, {})], t)
    olha = tr([(0, {}), (.6, {}), (1.3, dict(head_r=[5, -34, -7]), "io"), (2.5, dict(head_r=[2, -30, -5]), "io"),
               (3.2, {}), (6.0, {})], t)
    q = dict(ajeita)
    q.update(body_r=[ajeita["body_r"][0] + 1.2 * r, 1.5 * math.sin(k / 2), 0], body_p=[0, .2 * r, 0],
             head_r=[olha["head_r"][0] + ajeita["head_r"][0] - 3 - 1.0 * r2, olha["head_r"][1], olha["head_r"][2]],
             lh=[ajeita["lh"][0] - .2 * r, ajeita["lh"][1] + .3 * r2, ajeita["lh"][2]],
             lant=[.45 * math.sin(k), .9 * math.sin(2 * k + .6) + ajeita["moch"] * -.3, .5 * math.sin(k + 2)],
             lrot=[4 * math.sin(2 * k - .5), 18 * math.sin(k + 1), 7 * math.sin(k)])
    return q


def q_anda(t):
    u = t / DURA["anda"]
    k = TAU * u
    zr, yr, pr = K.gait(u, PASSADA, 1.8, APOIO)
    zl, yl, pl = K.gait(u + .5, PASSADA, 1.8, APOIO)
    b = math.sin(2 * k)
    zc, yc, _ = K.gait(u + .5, PASSADA, 2.2, APOIO)  # o cajado anda com a perna esquerda
    return dict(BASE, root_p=[.45 * math.sin(k), -.45 + .4 * b, 0], body_r=[-11 - 1.5 * b, 4 * math.sin(k), 2.5 * math.sin(k)],
                head_r=[10 + 1.5 * b, -3 * math.sin(k), -2 * math.sin(k)], rf=[0, yr, zr], lf=[0, yl, zl], rfp=pr, lfp=pl,
                rfy=-4, lfy=4, rh=[5.0, 17.5 + yc * .8, -7.4 + zc], ax=[0, 1, -.02 - zc * .012],
                lh=[-6.2, 13.8, -.8 - 3.0 * math.sin(k)], vento=6 + 2 * b, moch=.75 * math.sin(2 * k - 1.2),
                lant=[.5 * math.sin(k - 1.0), .9 * math.sin(2 * k - 2.2), 1.7 + .6 * math.sin(2 * k - .6)],
                lrot=[-13 - 5 * math.sin(2 * k - 1.5), 9 * math.sin(k), 6 * math.sin(k - .5)])


def q_conversa(t):
    """conta uma história: mão aberta, dedo para o alto, dá de ombros e ri balançando."""
    keys = [
        (0, {}),
        (.5, dict(lh=[-10.4, 18.6, -5.4], lp=[-1, -1, .2], head_r=[0, -12, 8], body_r=[-7, 9, 0])),
        (1.1, dict(lh=[-12.0, 21.0, -4.0], lp=[-1, -1, .2], head_r=[-4, 12, -7], body_r=[-3, -7, 0])),
        (1.7, dict(lh=[-7.6, 27.4, -6.4], lp=[-1, -1, 0], head_r=[12, -14, -9], body_r=[4, 9, 0])),
        (2.3, dict(lh=[-8.0, 25.6, -7.0], lp=[-1, -1, 0], head_r=[0, -5, 10], body_r=[-7, 3, 0])),
        (2.9, dict(lh=[-12.4, 19.8, -2.4], rh=[7.0, 20.6, -7.2], lp=[-1, -.6, .4], head_r=[0, 0, 17],
                   body_r=[-2, 0, -5], body_p=[0, 1.0, 0], moch=.8)),
        (3.4, dict(lh=[-3.2, 18.4, -6.0], lp=[-1, -.7, .2], head_r=[16, 0, 0], body_r=[7, 0, 0])),
        (4.2, dict(head_r=[-6, 0, 0], body_r=[-6, 0, 0])),
        (4.8, {}),
    ]
    q = tr(keys, t)
    ri = tr([(0, dict(moch=0)), (3.3, dict(moch=0)), (3.5, dict(moch=1)), (4.1, dict(moch=1)), (4.35, dict(moch=0)),
             (4.8, dict(moch=0))], t)["moch"]
    chacoalha = ri * math.sin(TAU * t * 4.5)
    k = TAU * t / DURA["conversa"]
    q["body_p"] = [0, q["body_p"][1] + .45 * chacoalha, 0]
    q["head_r"] = [q["head_r"][0] + 3 * chacoalha, q["head_r"][1], q["head_r"][2]]
    q["moch"] = q["moch"] + .5 * chacoalha
    # a lanterna chega perto para ouvir e assente
    perto = math.sin(k / 2) ** 2
    q["lant"] = [.4 * perto, q["lant"][1] + 7.5 * perto + .7 * math.sin(3 * k), -1.2 * perto]
    q["lrot"] = [10 * perto * math.sin(5 * k), -30 * perto, -9 * perto + 4 * math.sin(3 * k)]
    return q


def q_some(t):
    """puxa o capuz, a lanterna dá uma volta nele e os dois se apagam num redemoinho."""
    return tr([(0, {}),
               (.2, dict(root_p=[0, -1.4, 0], body_r=[-13, 0, 0], head_r=[-16, 0, 0], lh=[-3.4, 27.6, -6.4],
                         lp=[-1, -.6, .2], moch=-.4), "out"),
               (.45, dict(root_p=[0, -.6, 0], body_r=[-6, 0, 0], head_r=[6, -14, -10], lh=[-10.6, 23.0, -4.0],
                          lp=[-1, -.8, .3], abre=10, moch=.6), "io"),
               (.6, dict(root_p=[0, -1.6, 0], body_r=[-12, 0, 0], head_r=[-6, 0, 0], abre=4, some=.12), "in"),
               (.8, dict(root_p=[0, 0, 0], body_r=[0, 0, 0], abre=14, some=1.0), "in")], t)


FUNCOES = dict(idle=q_idle, anda=q_anda, conversa=q_conversa, some=q_some)


def extra(m, pose, q, t):
    """lanterna com vida própria, pergaminhos que sacodem e o sumiço em redemoinho."""
    lant, lrot, moch, some = list(q["lant"]), list(q["lrot"]), q["moch"], q["some"]
    if m.clip == "some":
        a = TAU * min(1.0, max(0.0, (t - .12) / .6))
        x0, _, z0 = LANT
        r = math.hypot(x0, z0) * (1 - .9 * max(0, (t - .5) / .3))
        a0 = math.atan2(z0, x0)
        lant = [r * math.cos(a0 + a) - x0, 5.0 * min(1, t / .6), r * math.sin(a0 + a) - z0]
        lrot = [0, -math.degrees(a), 12 * math.sin(a)]
    pose["lanterna"] = {"p": [round(v, 3) for v in lant], "r": [round(v, 3) for v in lrot]}
    pose["mochila"] = {"p": [0, round(.3 * moch, 3), 0], "r": [round(1.6 * moch, 3), 0, 0]}
    pose["rolos"] = {"p": [0, round(.6 * max(0, moch), 3), 0], "r": [round(2.4 * moch, 3), 0, round(1.4 * moch, 3)]}
    pose["rolo_baixo"] = {"r": [round(-9 * moch, 3), 0, 0]}
    if some > 0:
        larg = max(0.0, 1 - some)
        pose["root"]["r"] = [0, round(540 * some * some, 2), 0]
        pose["root"]["s"] = [round(larg ** 1.3, 3), round(max(0.0, 1 - some ** 3), 3), round(larg ** 1.3, 3)]
        pose["root"]["p"] = [pose["root"]["p"][0], round(pose["root"]["p"][1] + 7 * some * some, 3), pose["root"]["p"][2]]
    else:
        pose["root"].setdefault("s", [1, 1, 1])


def clipes(m):
    for nome in CLIPES:
        m.clip = nome
        G.assar(m, nome, DURA[nome], "loop" if nome in LACOS else "hold", FUNCOES[nome], extra)


def montado():
    m = modelo()
    clipes(m)
    return m


def main():
    G.gravar(montado(), CLIPES, ("fivela", "lant_bico", "lant_argola", "bolsa_fivela"))


if __name__ == "__main__":
    main()
