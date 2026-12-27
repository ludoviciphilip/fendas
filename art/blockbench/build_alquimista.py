#!/usr/bin/env python3
"""Silvério, o alquimista da casa alquímica: modelo, atlas 256 pintado à mão e clipes idle/conversa/trabalha.

Alvo: alquimista2.png (3/4) e as vistas. Frente = -Z, direita dele = +X, 2 px por unidade (jarro: 4).
34 px de homem (o topo da vara passa disso). Contrato no alto de addon/scripts/gen_alq_npcs.py.
A colher de cabo comprido fica guardada dentro do antebraço direito e só sai em 'trabalha': o caldeirão
está a 2 blocos (32 px) do posto dele (art/vilas/casa_alquimica.py), longe demais para o braço.
Rodar: (ulimit -S -v 3000000; /usr/bin/python3 art/blockbench/build_alquimista.py)
"""
import math
import sys

sys.dont_write_bytecode = True
import bandidos_kit as K
import build_dis_desbotados as D
from build_dis_desbotados import hexc, mmul, mt, mv, unit

CLIPES = ("idle", "conversa", "trabalha")
DURA = {"idle": 8.0, "conversa": 6.0, "trabalha": 8.0}
FPS = 12
TAU = 2 * math.pi


# ================================================================ pintura
def rampa(*tons):
    return [hexc(t) for t in tons]


CASACO = rampa("262e1a", "384326", "47542f", "58663a")
CABELO = rampa("0b0b0c", "161516", "232123", "353132")
PELE = rampa("70493d", "9c705b", "bd917a", "d2a98f")
CAMISA = rampa("39361f", "58542f", "726c43", "8a8354")
CALCA = rampa("151412", "22211e", "2e2c27", "3e3a31")
BOTA = rampa("22170f", "3b291a", "533b25", "6d5034")
FAIXA = rampa("746854", "a09378", "c2b596", "dcd1b3")
VARA = rampa("24170d", "3e2a18", "574025", "705433")
CORDA = rampa("4a3b22", "705b36", "94794a", "bb9f66")
COURO = rampa("2a170e", "48281a", "653a24", "805032")
ROLHA = rampa("6b4a1e", "94692c", "bb8c3e", "dcb15a")
VIDRO = rampa("3f7880", "6fb0b8", "a5d8da", "e4fbfa")
AMEIXA, FERRUGEM = rampa("533246", "6f4a60"), rampa("6e3a24", "8c5136")


def pano(r, dobras=(), manchas=(), barra=None, abre=False):
    """4 tons, contorno de 1 px, dobras (fração da largura, de, até) e manchas (face, fu, fv, w, h, cor).
    barra = dentes (profundidade por coluna de 2 px) recortados embaixo, iguais na frente e atrás."""
    def p(f, u, v, W, H):
        cu = W - 1 - u if f in ("south", "west") else u  # mesma coluna do mundo nas faces opostas
        if barra and f == "down":
            return None
        if barra and f != "up":
            d = barra[(cu // 2) % len(barra)]
            if v >= H - min(d, H - 2):
                return None
            if v == H - min(d, H - 2) - 1:
                return r[0]
        if f == "up":
            return r[1] if W > 3 and (u in (0, W - 1)) else r[3]
        if f == "down":
            return r[0]
        t = 2
        if H > 5 and v == 0:
            t = 3
        if H > 8 and v >= H * .72:
            t = 1 if (cu // 2) % 3 else 2
        for fu, de, ate in dobras:
            col = int(fu * W)
            if de * H <= v < ate * H:
                if cu == col:
                    t = 1
        if v == H - 1 and H > 2:
            t = 0
        elif W > 6 and cu == 0:
            t = 1
        cor = r[t]
        for mf, fu, fv, mw, mh, c in manchas:
            if mf in (f, "*") and 0 <= u - int(fu * W) < mw and 0 <= v - int(fv * H) < mh:
                cor = c
        if abre and f == "north" and v < H * .3:
            meia = (H * .3 - v) * .55
            if abs(u - (W - 1) / 2) <= meia:
                return PELE[1] if abs(u - (W - 1) / 2) > meia - 1 else PELE[2]
        return cor
    return p


def liso(r, t=2):
    def p(f, u, v, W, H):
        return r[3 if f == "up" else 0 if f == "down" else t]
    return p


def faixas(seed, manchas=()):
    """atadura: voltas inclinadas de 3 px, sombra entre elas, tinta e reagente."""
    def p(f, u, v, W, H):
        if f in ("up", "down"):
            return FAIXA[3 if f == "up" else 0]
        k = (v + (u + seed) // 3) % 3
        cor = FAIXA[1 if k == 2 else 3 if k == 0 else 2]
        if W > 3 and u in (0, W - 1):
            cor = FAIXA[1 if k != 2 else 0]
        for fs, fu, fv, mw, mh, c in manchas:
            if fs in (f, "*") and 0 <= u - int(fu * W) < mw and 0 <= v - int(fv * H) < mh:
                cor = c
        return cor
    return p


def cabelo(seed):
    """mecha: fios em diagonal de 2 px, ponta escura, brilho no alto."""
    def p(f, u, v, W, H):
        if f == "down":
            return CABELO[0]
        k = ((u + v // 2 + seed) // 2) % 3
        t = (1, 2, 1)[k]
        if f == "up":
            t = (2, 3, 2)[k]
        elif v == H - 1:
            t = 0
        elif v == 0 and k == 1:
            t = 3
        return CABELO[t]
    return p


def mapa(linhas, pal, base, glow=""):
    def p(f, u, v, W, H):
        ch = linhas[min(len(linhas) - 1, v * len(linhas) // H)]
        ch = ch[min(len(ch) - 1, u * len(ch) // W)]
        if ch == ".":
            return base(f, u, v, W, H)
        col = hexc(pal[ch])
        return (col, True) if ch in glow else col
    return p


ROSTO = [
    "HHHHHHHHHHH",
    "HHhHHHhHHHH",
    "HhsHhssHhsH",
    "hsssssssssh",
    "sssbbsbbsss",
    "sbbaasaabbs",
    "aLLLsssLLLa",
    "awkwsasWkWa",
    "asooasaoosa",
    "assssssssaa",
    "aassasassaa",
    "attsmmmstta",
    "aamtttttmaa",
]
PAL_ROSTO = {"H": "17161a", "h": "26232a", "s": "bd917a", "a": "9c705b", "b": "1c1518", "L": "8d6050", "w": "e6d8c6", "W": "e6d8c6",
             "k": "241614", "o": "946459", "t": "92705f", "m": "704238"}

PLANTA = [
    "FFFFFFFFFFFFFF",
    "FWggggggggggdF",
    "FWgWggggggggdF",
    "FWgWggyyggggdF",
    "FWgggyYYyggggF",
    "FggggqyygqgggF",
    "FggqqgpqqQqggF",
    "FggqQqpqQqgWgF",
    "FgggqQpQqggWgF",
    "FggqggpqgqqggF",
    "FggQqqpqqQqgdF",
    "FggggqpqgggddF",
    "FggggggpgggddF",
    "FssssssSsssssF",
    "FSSSSSSSSSSSSF",
    "FFFFFFFFFFFFFF",
]
PAL_PLANTA = {"F": "6fb0b8", "W": "ffffff", "g": "bfe6e6", "d": "96cbd0", "y": "ffc93c", "Y": "fff3a6", "q": "17806a",
              "Q": "35d3a8", "p": "1b6b52", "s": "8a6a3e", "S": "5c432a"}


def jarro_face(f, u, v, W, H):
    if f == "up":
        return VIDRO[3] if u in (0, W - 1) or v in (0, H - 1) else VIDRO[2]
    if f == "down":
        return VIDRO[0]
    if f in ("west", "south"):
        u = W - 1 - u
    return mapa(PLANTA, PAL_PLANTA, liso(VIDRO), "yYqQp")(f, u, v, W, H)


# ================================================================ modelo
def modelo():
    m = D.Model("alquimista")
    m.bone("root", None, (0, 0, 0))
    m.bone("body", "root", (0, 14, 0))
    m.bone("head", "body", (0, 27, 0))
    for lado, s in (("right", 1), ("left", -1)):
        m.bone(lado + "Arm", "body", (s * 4.45, 25.8, 0))
        m.bone(lado + "Forearm", lado + "Arm", (s * 4.45, 20.6, 0))
        m.bone(lado + "Leg", "root", (s * 1.9, 14, 0))
        m.bone("aba_" + lado, "body", (s * 3.2, 14.6, -1))
    m.bone("aba_tras", "body", (0, 14.6, 2))

    def B(osso, nome, a, b, tinta, rot=None, piv=None, ppu=None):
        m.box(osso, nome, a, b, tinta, rot, piv)
        if ppu:
            m.cubes[-1]["ppu"] = ppu

    def L(osso, nome, s, x0, x1, y0, y1, z0, z1, tinta, rot=None, piv=None):
        """caixa de um lado: x medido a partir do meio, espelhado por s."""
        lo, hi = sorted((s * x0, s * x1))
        B(osso, nome, (lo, y0, z0), (hi, y1, z1), tinta, rot, piv)

    # ---------------- pernas e botas
    for lado, s, n in (("right", 1, "d"), ("left", -1, "e")):
        perna = lado + "Leg"
        L(perna, f"sola_{n}", s, .55, 3.45, 0, .8, -3.2, 1.7, liso(BOTA, 0))
        L(perna, f"bota_{n}", s, .6, 3.4, .8, 2.6, -3.0, 1.5, pano(BOTA, ((.6, 0, .6),)))
        L(perna, f"cano_{n}", s, .7, 3.3, 2.6, 4.6, -1.7, 1.6, pano(BOTA))
        L(perna, f"faixa_bota_{n}", s, .6, 3.4, 2.8, 4.0, -1.85, 1.75, faixas(2 + s, (("north", .5, 0, 2, 2, FERRUGEM[0]),)))
        L(perna, f"calca_{n}", s, .65, 3.15, 6, 14.4, -1.35, 1.35,
          pano(CALCA, ((.2, .1, .9), (.6, .45, 1)), (("north", .2, .35, 2, 1, CALCA[0]), ("south", .4, .6, 3, 1, CALCA[0]))))
        L(perna, f"boca_calca_{n}", s, .5, 3.35, 3.8, 7.2, -1.55, 1.55, pano(CALCA, ((.4, 0, 1),), barra=(0, 2, 1, 0, 1, 2)))
    B("rightLeg", "remendo_joelho", (1.0, 8.2, -1.65), (2.9, 10.4, -1.25), mapa(
        ["kkkk", "kmmk", "mmmk", "kmnk"], {"k": "261a12", "m": "5a4128", "n": "715336"}, liso(BOTA)))
    B("body", "bacia", (-3.0, 12.6, -1.6), (3.0, 15.4, 1.6), pano(CALCA, ((.5, 0, 1),)))

    # ---------------- tronco: camisa, cinto, alça
    B("body", "camisa", (-2.8, 15.2, -1.7), (2.8, 26.4, 1.5),
      pano(CAMISA, ((.25, .35, 1), (.66, .5, .95)), abre=True))
    B("body", "cinto", (-3.15, 15.2, -1.95), (3.15, 16.6, 1.65), pano(COURO))
    B("body", "fivela", (-.6, 15.1, -2.2), (.8, 16.7, -1.8), liso(ROLHA, 1))
    B("body", "alca", (-.55, 16.2, -2.35), (.55, 27.0, -1.75), pano(COURO, ((.3, 0, 1),)), (0, 0, 26), (0, 21.4, -2))
    B("body", "pescoco", (-1.25, 25.6, -1.3), (1.25, 27.2, 1.1), pano(PELE))

    # ---------------- casaco
    B("body", "casaco_costas", (-3.5, 14.2, 1.2), (3.5, 26.6, 2.7),
      pano(CASACO, ((.18, .15, 1), (.48, .4, 1), (.76, .2, 1)), (("south", .3, .08, 4, 1, CASACO[1]), ("south", .6, .62, 2, 3, CASACO[1]), ("south", .12, .45, 3, 2, CASACO[3]), ("south", .55, .28, 4, 2, CASACO[3]),
                             ("south", .2, .75, 4, 2, CASACO[1]))))
    for s, n, lado in ((1, "d", "right"), (-1, "e", "left")):
        L("body", f"casaco_frente_{n}", s, 1.9, 3.6, 14.2, 26.6, -2.45, 1.3,
          pano(CASACO, ((.45, .45, 1),), (("north", .2, .55, 2, 2, CASACO[1]), ("north", .4, .12, 2, 3, CASACO[3]), ("north", 0, .8, 2, 2, CASACO[1]), ("east" if s > 0 else "west", .3, .4, 3, 2, CASACO[1]))))
        L("body", f"lapela_{n}", s, 1.55, 2.8, 19.6, 26.2, -2.85, -2.3, pano(CASACO, ((.3, 0, 1),)), (0, 0, -s * 7), (s * 2.3, 23, -2.6))
        L("body", f"ombro_{n}", s, 1.8, 4.1, 25.4, 27.4, -2.3, 2.5, pano(CASACO, ((.5, 0, 1),)))
        L("body", f"gola_{n}", s, 3.0, 3.7, 26.2, 28.2, -1.3, 2.4, pano(CASACO, ((.5, .3, 1),)), (0, 0, -s * 10), (s * 3.4, 26.8, 0))
        L("body", f"gola_ponta_{n}", s, 2.0, 3.4, 25.4, 27.4, -2.7, -1.7, pano(CASACO), (0, 0, -s * 14), (s * 2.7, 26.6, -2.2))
        aba = "aba_" + lado
        L(aba, f"aba_alta_{n}", s, 2.0, 3.95, 10.4, 14.6, -2.6, 1.5, pano(CASACO, ((.5, 0, 1),)))
        L(aba, f"aba_baixa_{n}", s, 2.35, 4.45, 5.6, 10.8, -2.75, 1.7,
          pano(CASACO, ((.3, 0, 1), (.7, .2, 1)), (("north", .1, .2, 2, 2, CASACO[0]),), barra=(5, 1, 3, 7, 2, 0, 4)))
    B("body", "gola_tras", (-3.1, 25.6, 1.7), (3.1, 28.0, 2.9), pano(CASACO, ((.5, .2, 1),)))
    B("aba_tras", "aba_tras_alta", (-3.8, 10.2, 1.45), (3.8, 14.7, 2.85), pano(CASACO, ((.25, 0, 1), (.62, 0, 1))))
    B("aba_tras", "aba_tras_baixa", (-4.3, 5.4, 1.6), (4.3, 10.6, 3.0),
      pano(CASACO, ((.2, 0, 1), (.5, 0, 1), (.78, .2, 1)), (("south", .6, .15, 3, 2, CASACO[0]),), barra=(3, 7, 1, 2, 8, 0, 4, 6, 1, 4)))

    # ---------------- braços
    for s, n, lado in ((1, "d", "right"), (-1, "e", "left")):
        a, f = lado + "Arm", lado + "Forearm"
        L(a, f"manga_{n}", s, 3.45, 5.5, 21.6, 26.9, -1.4, 1.4, pano(CASACO, ((.4, .1, 1),)))
        L(a, f"punho_{n}", s, 3.3, 5.85, 19.8, 22.2, -1.7, 1.7,
          pano(CASACO, ((.6, 0, 1),), barra=(0, 1, 0, 0, 1)))
        L(f, f"antebraco_{n}", s, 3.5, 5.4, 15.6, 21.0, -1.05, 1.05,
          faixas(1 if s > 0 else 4, (("north", .25, .12, 2, 2, AMEIXA[1]), ("north", .5, .55, 2, 1, FERRUGEM[1]),
                                     ("*", 0, .75, 2, 2, FERRUGEM[0]), ("south", .4, .3, 2, 2, AMEIXA[0]))))
        L(f, f"volta_{n}", s, 3.35, 5.55, 15.5, 16.9, -1.2, 1.2,
          faixas(2 if s > 0 else 0, (("north", .15, 0, 2, 2, AMEIXA[0]), ("north", .65, .3, 2, 1, AMEIXA[1]))))
        L(f, f"volta2_{n}", s, 3.4, 5.5, 18.4, 19.4, -1.15, 1.15, faixas(3, (("*", .5, 0, 2, 2, FERRUGEM[1]),)))
        L(f, f"mao_{n}", s, 3.6, 5.3, 13.8, 15.8, -.95, .95, pano(PELE))
        L(f, f"dedos_{n}", s, 3.7, 4.85, 12.6, 14.0, -.95, .25, mapa(["asas", "asas", "asas"], {"a": "bd917a", "s": "8a5c4a"}, liso(PELE)))
        L(f, f"polegar_{n}", s, 3.15, 3.75, 13.6, 15.2, -1.2, -.4, liso(PELE, 1))

    # ---------------- cabeça
    pele = pano(PELE)
    B("head", "cabeca", (-2.75, 26.6, -3), (2.75, 33.2, 2.6), D.per(pele, north=mapa(ROSTO, PAL_ROSTO, pele)))
    B("head", "nariz", (-.45, 28.7, -3.6), (.45, 30.5, -2.9), mapa(["sc", "sc", "sc", "aa"], {"a": "9c705b", "s": "bd917a", "c": "d2a98f"}, pele))
    for s, n in ((1, "d"), (-1, "e")):
        L("head", f"orelha_{n}", s, 2.65, 3.3, 29.0, 31.0, -.9, .3, pele)
    # cabelo: casco e mechas
    B("head", "cab_topo", (-2.9, 32.6, -2.9), (2.9, 33.4, 2.6), cabelo(0))
    B("head", "cab_tras", (-3.3, 28.6, 1.9), (3.3, 32.8, 3.0), cabelo(3))
    for s, n in ((1, "d"), (-1, "e")):
        L("head", f"cab_lado_{n}", s, 2.55, 3.35, 31.1, 32.9, -1.7, 2.6, cabelo(2 + s))
        L("head", f"cab_lado_tras_{n}", s, 2.5, 3.55, 28.0, 31.3, .9, 2.8, cabelo(5 + s))
        L("head", f"patilha_{n}", s, 2.65, 3.1, 29.6, 31.6, -1.7, -1.0, cabelo(1), (0, 0, s * 8))
        L("head", f"mecha_tempora_{n}", s, 2.45, 3.55, 31.0, 33.0, -3.35, -2.0, cabelo(4), (0, 0, -s * 14))
    # franja torta e pontas: (nome, centro, tamanho, giro)
    mechas = (
        ("franja1", (2.2, 32.4, -3.2), (1.1, 1.9, .6), (0, 0, 30)),
        ("franja2", (.9, 32.6, -3.3), (1.0, 1.4, .6), (0, 0, -22)),
        ("franja3", (-.7, 32.9, -3.25), (1.6, .9, .6), (0, 0, 20)),
        ("franja4", (-2.2, 32.1, -3.3), (.9, 2.2, .6), (0, 0, -28)),
        ("topo1", (-2.7, 33.0, -2.0), (1.3, 1.1, 1.3), (0, 20, 32)),
        ("topo2", (-.2, 33.15, -2.2), (1.2, 1.1, 1.2), (8, 0, -18)),
        ("topo3", (2.8, 33.0, -1.2), (1.3, 1.1, 1.3), (0, 0, -34)),
        ("topo4", (-1.2, 33.15, .5), (1.4, 1.1, 1.4), (0, 30, 16)),
        ("topo5", (1.2, 33.05, 1.2), (1.3, 1.2, 1.3), (-10, 0, -22)),
        ("topo6", (-2.9, 32.8, 1.7), (1.2, 1.2, 1.2), (0, 0, 40)),
        ("lado1", (3.55, 32.2, -.6), (1.2, .8, 1.0), (0, 0, -24)),
        ("lado2", (-3.6, 32.2, .7), (1.2, .8, 1.0), (0, 0, 30)),
        ("lado3", (3.5, 29.4, 1.9), (.9, 1.5, .9), (0, 0, 28)),
        ("lado4", (-3.5, 29.2, 2.1), (.9, 1.5, .9), (0, 0, -30)),
        ("nuca4", (-1.3, 30.6, 2.95), (1.2, 1.9, .8), (0, 0, -20)),
        ("nuca5", (1.4, 31.2, 2.95), (1.2, 1.8, .8), (0, 0, 24)),
        ("nuca1", (-2.1, 28.5, 2.8), (1.1, 1.7, .9), (0, 0, -24)),
        ("nuca2", (.1, 28.3, 2.9), (1.0, 1.5, .9), (0, 0, 12)),
        ("nuca3", (2.1, 28.6, 2.8), (1.1, 1.7, .9), (0, 0, 28)),
    )
    for i, (nome, c, t, giro) in enumerate(mechas):
        m.cbox("head", nome, c, t, cabelo(i), giro)

    # ---------------- vara atrás das costas e o jarro
    a, b = (9.6, 14.0, 4.2), (-9.9, 35.4, 4.2)
    comp = math.dist(a, b)
    ang = math.degrees(math.atan2(-(b[0] - a[0]), b[1] - a[1]))  # giro z a partir do +Y
    meio = [(p + q) / 2 for p, q in zip(a, b)]
    m.bone("vara", "body", (0, 24.6, 4.2))
    madeira = pano(VARA, ((.4, 0, .35), (.4, .55, .8)), (("*", 0, .3, 2, 2, VARA[0]), ("*", 0, .68, 2, 1, VARA[0])))
    m.cbox("vara", "haste", meio, (1.1, comp, 1.1), madeira, (0, 0, round(ang, 2)), meio)

    def na_vara(k):
        return [p + (q - p) * k for p, q in zip(a, b)]
    m.cbox("vara", "amarra", na_vara(.955), (1.6, 1.8, 1.6), faixas_corda(), (0, 0, round(ang, 2)))
    m.cbox("body", "presilha", (na_vara(.5)[0], na_vara(.5)[1], 3.45), (1.5, 2.4, 2.4), pano(COURO), (0, 0, round(ang, 2)))
    tip = na_vara(.955)
    x, y, z = tip
    m.bone("jarro", "vara", tip)
    B("jarro", "corda", (x - .22, 27.4, z - .22), (x + .22, y + .2, z + .22), corda)
    B("jarro", "no", (x - .5, 26.9, z - .5), (x + .5, 27.8, z + .5), faixas_corda())
    B("jarro", "asa_topo", (x - 1.2, 26.5, z - .3), (x + 1.2, 27.0, z + .3), liso(CORDA, 2))
    for s, n in ((1, "d"), (-1, "e")):
        B("jarro", f"asa_{n}", (x + s * 1.2 - .25, 25.4, z - .3), (x + s * 1.2 + .25, 26.8, z + .3), liso(CORDA, 1))
    B("jarro", "rolha", (x - 1.3, 25.0, z - 1.3), (x + 1.3, 26.0, z + 1.3), pano(ROLHA, ((.5, 0, 1),)))
    B("jarro", "gargalo", (x - 1.55, 24.5, z - 1.55), (x + 1.55, 25.2, z + 1.55), liso(VIDRO, 1))
    B("jarro", "vidro", (x - 1.75, 20.6, z - 1.75), (x + 1.75, 24.6, z + 1.75), jarro_face, ppu=4)
    B("jarro", "fundo", (x - 1.85, 20.1, z - 1.85), (x + 1.85, 20.7, z + 1.85), liso(VIDRO, 0))

    # ---------------- colher guardada no antebraço direito
    m.bone("colher", "rightForearm", (4.45, 14.8, 0))
    B("colher", "colher_cabo", (4.1, 13.95, -.35), (4.8, 19.8, .35), pano(VARA, ((.4, 0, 1),)))
    m.bone("concha", "rightForearm", (4.45, 18.4, 0))
    B("concha", "colher_concha", (3.85, 17.2, -.6), (5.05, 19.6, .6), pano(rampa("2b1d10", "4a3320", "6a4a2c", "86633c"), ((.3, 0, .7),)))
    return m


def corda(f, u, v, W, H):
    return CORDA[2 if (v // 2) % 2 else 1] if f not in ("up", "down") else CORDA[3]


def faixas_corda():
    def p(f, u, v, W, H):
        return CORDA[3 if f == "up" else 1 if v % 2 else 2]
    return p


# ================================================================ clipes
def curva(t, chaves):
    """[(t, v)] com suavização em cada trecho."""
    if t <= chaves[0][0]:
        return chaves[0][1]
    for (t0, a), (t1, b) in zip(chaves, chaves[1:]):
        if t <= t1:
            k = (t - t0) / (t1 - t0)
            k = k * k * (3 - 2 * k)
            return a + (b - a) * k
    return chaves[-1][1]


def vcurva(t, chaves):
    return [curva(t, [(c[0], c[1][i]) for c in chaves]) for i in range(3)]


def braco(m, pose, prev, lado, alvo, polo):
    """IK do braço até `alvo` (mundo)."""
    a, f = lado + "Arm", lado + "Forearm"
    piv = m.bones[a]["pivot"]
    M, t = m.world(pose)["body"]
    local = mv(mt(M), [alvo[i] - t[i] for i in range(3)])
    cot = m.bones[f]["pivot"]
    K.two_bone(m, pose, prev, a, f, list(piv), local, polo, list(cot), [piv[0], 14.6, -.3], [0, 0, 1], D.I3)


def leva(m, pose, prev, lado, alvo, polo, k):
    """vai do braço solto até o gesto misturando os ângulos: a mão sobe rente ao corpo."""
    nomes = (lado + "Arm", lado + "Forearm")
    solto = {n: list(pose[n]["r"]) for n in nomes}
    braco(m, pose, {}, lado, alvo, polo)
    for n in nomes:
        pose[n]["r"] = [a + (b - a) * k for a, b in zip(solto[n], pose[n]["r"])]


def giro(m, pose, osso):
    return m.world(pose)[osso][0]


def base_bracos(pose, sopro=0.0):
    for lado, s in (("right", 1), ("left", -1)):
        pose[lado + "Arm"] = {"r": [2 + sopro, 0, s * (3 + .6 * sopro)]}
        pose[lado + "Forearm"] = {"r": [7 + sopro, 0, -s * 1]}


def idle(m, t, prev):
    a = TAU * t / 4
    r = math.sin(a)
    suspiro = curva(t, [(3.4, 0), (4.1, 1), (4.8, -.8), (5.5, 0)])
    olha = curva(t, [(.6, 0), (1.6, 1), (3.2, 1), (4.2, 0)])
    mao = curva(t, [(4.9, 0), (5.6, 1), (6.8, 1), (7.6, 0)])
    puxa = curva(t, [(5.7, 0), (6.0, 1), (6.25, 0), (6.45, .8), (6.75, 0)])
    pose = {"body": {"p": [0, .12 * r + .35 * max(0, suspiro), 0], "r": [1.6 * suspiro - .6, 1.5 * olha, 0]},
            "head": {"r": [-4 - 7 * olha - 11 * max(0, -suspiro) + 6 * max(0, suspiro) - 6 * mao + r,
                           40 * olha - 8 * mao, -3 - 4 * olha]},
            "vara": {"r": [0, 0, 3.5 * puxa - 1.2 * suspiro]}}
    base_bracos(pose, -1.5 * suspiro)
    if mao > .001:
        leva(m, pose, prev, "left", [-.9, 22.0 - 1.3 * puxa, -3.8], [.3, -1, -.1], mao)
    return pose


def conversa(m, t, prev):
    a = TAU * t / 3
    r = math.sin(a)
    desvia = curva(t, [(1.6, 0), (2.4, 1), (3.5, 1), (4.3, 0)])
    mao = curva(t, [(.5, 0), (1.2, 1), (2.0, .8), (2.8, 0), (4.3, 0), (4.8, .55), (5.5, 0)])
    aceno = curva(t, [(.4, 0), (.8, 1), (1.2, -.4), (1.6, 0), (4.4, 0), (4.8, .8), (5.3, 0)])
    pose = {"body": {"p": [0, .1 * r, 0], "r": [-.8, -3 * desvia, .6 * r]},
            "head": {"r": [-3 - 6 * aceno - 9 * desvia, -26 * desvia + 3 * mao, 2 + 4 * desvia]},
            "vara": {"r": [0, 0, .6 * r]}}
    base_bracos(pose, .6 * r)
    if mao > .001:
        leva(m, pose, prev, "right", [5.4 + .5 * math.sin(TAU * t), 19.0, -6.0], [.4, -1, .2], mao)
    return pose


MEXE = 2.4  # segundos por volta da colher


def trabalha(m, t, prev):
    volta = curva(t, [(0, 0), (4.8, 2)]) if t <= 4.8 else 2.0
    # a volta anda a passo constante; para no fim da segunda
    volta = min(2.0, t / MEXE) if t <= 4.8 else 2.0
    a = TAU * volta
    cheira = curva(t, [(4.6, 0), (5.3, 1), (6.1, 1), (6.55, 0)])
    funga = curva(t, [(5.3, 0), (5.5, 1), (5.65, 0), (5.85, 1), (6.05, 0)])
    recua = curva(t, [(6.1, 0), (6.6, 1), (7.0, .85), (7.8, 0)])
    inclina = 9 + 1.5 * math.sin(a) + 9 * cheira - 13 * recua
    pose = {"body": {"r": [-inclina, -3 * math.cos(a) + 3, 0]},
            "head": {"r": [-13 - 12 * cheira + 5 * funga + 20 * recua, -4 * math.sin(a) + 30 * recua, 3 - 7 * recua]},
            "vara": {"r": [0, 0, 0]}}
    # o pano das abas fica a prumo enquanto o tronco inclina
    mao = [2.6 + 1.5 * math.cos(a), 20.6 + .4 * math.sin(a) + 1.2 * recua, -8.6 - 1.2 * math.sin(a) + 2.2 * recua]
    ponta = [3.2 * math.cos(a) - .4, 17.2 + 2.4 * recua, -28.5 - 2.6 * math.sin(a) + 2.6 * recua]
    braco(m, pose, prev, "right", mao, [1, -.4, .4])
    real = m.point(pose, "rightForearm", (4.45, 14.8, 0))
    d = unit([p - q for p, q in zip(ponta, real)])
    atras = [real[i] - 3.2 * d[i] for i in range(3)]
    esq = K.lerp(atras, [-1.2, 29.0, -5.4], recua)
    braco(m, pose, prev, "left", esq, [-.5, -1, .1])
    # cabo: o +Y guardado passa a apontar para a ponta
    comp = math.dist(real, ponta)
    PM = giro(m, pose, "rightForearm")
    K.set_rot(m, pose, "colher", mmul(mt(PM), K.orient([0, 1, 0], [0, 0, 1], d, [0, 1, 0])), prev)
    pose["colher"]["s"] = [1.15, comp / 5.0, 1.15]
    K.place(m, pose, prev, "concha", D.I3, [ponta[0], ponta[1] - 2.0, ponta[2]])
    pose["concha"]["s"] = [1.9, 2.0, 1.2]
    return pose


FUNCOES = {"idle": idle, "conversa": conversa, "trabalha": trabalha}


def pendulo(m, poses, dt, dura):
    """o jarro fica a prumo e balança atrasado: pêndulo forçado pelo movimento da ponta da vara, em regime."""
    n = len(poses) - 1
    tip = m.bones["jarro"]["pivot"]
    pts = [m.point(p, "vara", tip) for p in poses[:n]]
    saida = [[0, 0] for _ in range(n)]
    for eixo, idx in ((0, 0), (1, 2)):  # 0: balanço de lado (x), 1: de frente (z)
        ang = vel = 0.0
        for volta in range(4):
            for i in range(n):
                ac = (pts[(i + 1) % n][idx] - 2 * pts[i][idx] + pts[i - 1][idx]) / dt ** 2
                for _ in range(8):
                    vel += (-26 * ang - 1.6 * vel - ac / 11) * dt / 8
                    ang += vel * dt / 8
                saida[i][eixo] = math.degrees(ang)
    out = []
    for i in range(n):
        k = TAU * i / n
        ciclos = round(dura / 2.0)  # balanço próprio, de 2 s por ida e volta
        lx = 2.4 * math.sin(k * ciclos - 1.3) + max(-3, min(3, saida[i][0] * 2.0))
        lz = 3.0 * math.sin(k * ciclos - 2.4) + max(-6, min(6, saida[i][1] * 2.5))
        out.append((lx, lz))
    return out + [out[0]]


def clipes(m):
    for nome in CLIPES:
        dura = DURA[nome]
        ts = [round(i / FPS, 4) for i in range(int(dura * FPS))] + [dura]
        prev, poses = {}, []
        for t in ts[:-1]:
            p = FUNCOES[nome](m, t, prev)
            poses.append(p)
            prev = p
        poses.append(poses[0])
        bal = pendulo(m, poses, 1 / FPS, dura)
        prev = {}
        for i, (t, p) in enumerate(zip(ts, poses[:-1] + [poses[0]])):
            lx, lz = bal[i]
            M = giro(m, p, "vara")
            K.set_rot(m, p, "jarro", mmul(mt(M), K.rot(lz, 0, lx)), prev)
            # abas: a prumo quando o tronco inclina, abrindo um pouco atrás do movimento
            inc = p["body"]["r"][0]
            k = TAU * (t - .35) / (dura / 2)
            abre = 1.4 + 1.4 * math.sin(k)
            for lado, s in (("right", 1), ("left", -1)):
                p["aba_" + lado] = {"r": [max(-4.0, -inc) * .9 if inc > 0 else -inc * .9, 0, s * abre]}
            p["aba_tras"] = {"r": [-inc * .9 - (1.5 + 1.5 * math.sin(k - .9)), 0, .8 * math.sin(k - 1.6)]}
            prev = p
        m.clips[nome] = (dura, "loop", [(t, p, {}) for t, p in zip(ts, poses[:-1] + [poses[0]])])


def montado():
    K.SIZE = D.SIZE = 256
    m = modelo()
    clipes(m)
    return m


def main():
    K.write(montado(), CLIPES)


if __name__ == "__main__":
    main()
