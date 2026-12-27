#!/usr/bin/env python3
"""Silvério, o alquimista da casa alquímica: modelo, atlas 256 pintado à mão e clipes idle/conversa/trabalha.

Alvo: alquimista2.png (3/4) e as vistas. Frente = -Z, direita dele = +X. 2 px por unidade (cabeça: 3, jarro: 4).
34 px de homem (o topo da vara passa disso). Contrato no alto de addon/scripts/gen_alq_npcs.py.
A colher curta fica guardada dentro do antebraço direito e só sai em 'trabalha'. O posto dele fica a 1 bloco do
caldeirão (art/vilas/casa_alquimica.py): no espaço do modelo, boca em z -10..-22, borda a 16 px.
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
PELE = rampa("66483f", "8e6e61", "b0907f", "c6a995")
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
            d = barra[cu % len(barra)]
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


def mecha_solta(seed):
    """mecha com a ponta em dentes (recorte)."""
    base = cabelo(seed)

    def p(f, u, v, W, H):
        if f == "down":
            return None
        if f != "up" and v >= H - (0, 2, 1, 3, 0, 1, 2)[(u + seed) % 7]:
            return None
        return base(f, u, v, W, H)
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


# 15 x 20 px: as 16 primeiras linhas na cabeça, as 4 últimas no queixo (colunas 2 a 12)
ROSTO = [
    "HHHHHHHHHHHHHHH",
    "HHHHhHHHHhHHHHH",
    "HHhsHHhHHsHHhHH",
    "HhssshHssshHssH",
    "hsssssssssssssh",
    "assssbbsbbsssaa",
    "assbbbbsbbbbsaa",
    "abbaLLLsLLLabba",
    "asawkwsssawkwsa",
    "asaooosssoooasa",
    "assssasssassssa",
    "aaessssssssseaa",
    "saeessssssssees",
    "saeesasssaseeas",
    "sseassaaassaess",
    "ssassttttttsass",
    "ssastmmmmmtsass",
    "sssatttttttasss",
    "sssstttttttssss",
    "sssaattttaasaas",
]
PAL_ROSTO = {"H": "161516", "h": "232123", "s": "b0907f", "a": "987768", "e": "866557", "b": "1a1315", "L": "6e4e45",
             "w": "e0d4c4", "k": "1d1210", "o": "8e6661", "t": "957467", "m": "5e3a34"}


def rosto(parte, base):
    """a cara inteira cortada em duas caixas: cabeça (linhas 0-15) e queixo (16-19, mais estreito)."""
    de, ate, col = (0, 16, 0) if parte == "cabeca" else (16, 20, 2)

    def p(f, u, v, W, H):
        linhas = ROSTO[de:ate]
        ch = linhas[min(len(linhas) - 1, v * len(linhas) // H)][col + min(14 - 2 * col, u * (15 - 2 * col) // W)]
        return base(f, u, v, W, H) if ch == "." else hexc(PAL_ROSTO[ch])
    return p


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
    m.bone("head", "body", (0, 25.4, 0))
    for lado, s in (("right", 1), ("left", -1)):
        m.bone(lado + "Arm", "body", (s * 5.25, 22.8, 0))
        m.bone(lado + "Forearm", lado + "Arm", (s * 5.3, 17.8, 0))
        m.bone(lado + "Leg", "root", (s * 1.9, 14, 0))
        m.bone("aba_" + lado, "body", (s * 3, 14, 0))
    m.bone("aba_tras", "body", (0, 14, 0))

    def B(osso, nome, a, b, tinta, rot=None, piv=None, ppu=None):
        m.box(osso, nome, a, b, tinta, rot, piv)
        if ppu:
            m.cubes[-1]["ppu"] = ppu

    def L(osso, nome, s, x0, x1, y0, y1, z0, z1, tinta, rot=None, piv=None):
        """caixa de um lado: x medido a partir do meio, espelhado por s."""
        lo, hi = sorted((s * x0, s * x1))
        B(osso, nome, (lo, y0, z0), (hi, y1, z1), tinta, rot, piv)

    # ---------------- pernas finas com vão, botas pequenas
    for lado, s, n in (("right", 1, "d"), ("left", -1, "e")):
        perna = lado + "Leg"
        L(perna, f"sola_{n}", s, .6, 3.4, 0, .7, -3.0, 1.35, liso(BOTA, 0))
        L(perna, f"bota_{n}", s, .65, 3.35, .7, 2.1, -2.85, 1.25, pano(BOTA, ((.6, 0, .6),)))
        L(perna, f"cano_{n}", s, .8, 3.0, 2.1, 4.0, -1.3, 1.3, pano(BOTA))
        L(perna, f"faixa_bota_{n}", s, .7, 3.1, 2.3, 3.3, -1.45, 1.45, faixas(2 + s, (("north", .5, 0, 2, 2, FERRUGEM[0]),)))
        L(perna, f"calca_{n}", s, .8, 3.0, 5.6, 14.2, -1.1, 1.1,
          pano(CALCA, ((.3, .1, .9),), (("north", .2, .35, 2, 1, CALCA[0]), ("south", .4, .6, 2, 1, CALCA[0]))))
        L(perna, f"boca_calca_{n}", s, .7, 3.15, 3.6, 6.4, -1.2, 1.2, pano(CALCA, ((.5, 0, 1),), barra=(0, 1, 2, 1, 0, 0, 1)))
    B("rightLeg", "remendo_joelho", (1.0, 7.4, -1.35), (2.6, 9.4, -.95), mapa(
        ["kkk", "kmk", "mmk", "kmn"], {"k": "261a12", "m": "5a4128", "n": "715336"}, liso(BOTA)))
    B("body", "bacia", (-2.85, 12.8, -1.35), (2.85, 15.0, 1.35), pano(CALCA, ((.5, 0, 1),)))

    # ---------------- tronco fino: camisa, cinto, alça, pescoço
    B("body", "camisa", (-2.7, 14.8, -1.6), (2.7, 23.4, 1.3), pano(CAMISA, ((.25, .35, 1), (.66, .5, .95)), abre=True))
    B("body", "cinto", (-2.8, 14.9, -1.8), (2.8, 16.1, 1.5), pano(COURO))
    B("body", "fivela", (-.5, 14.8, -2.05), (.7, 16.2, -1.65), liso(ROLHA, 1))
    B("body", "alca", (-.45, 15.4, -2.1), (.45, 23.8, -1.6), pano(COURO, ((.3, 0, 1),)), (0, 0, 27), (0, 19.6, -1.85))
    B("body", "pescoco", (-1.1, 23.0, -1.15), (1.1, 26.0, 1.0), pano(PELE))

    # ---------------- casaco: tronco
    B("body", "casaco_costas", (-3.7, 13.6, 1.15), (3.7, 23.4, 2.3),
      pano(CASACO, ((.2, .15, 1), (.5, .4, 1), (.76, .2, 1)), (("south", .3, .1, 4, 1, CASACO[1]), ("south", .6, .6, 2, 3, CASACO[1]),
                                                             ("south", .12, .45, 3, 2, CASACO[3]), ("south", .55, .28, 3, 2, CASACO[3]))))
    for s, n, lado in ((1, "d", "right"), (-1, "e", "left")):
        ext = "east" if s > 0 else "west"
        L("body", f"casaco_frente_{n}", s, 1.7, 3.6, 13.6, 23.4, -2.15, -1.2,
          pano(CASACO, ((.45, .45, 1),), (("north", .2, .55, 2, 2, CASACO[1]), ("north", .4, .12, 2, 3, CASACO[3]))))
        L("body", f"casaco_lado_{n}", s, 2.7, 3.75, 13.6, 22.8, -1.8, 1.8, pano(CASACO, ((.5, .3, 1),), ((ext, .3, .5, 3, 2, CASACO[1]),)))
        L("body", f"lapela_{n}", s, 1.45, 2.5, 18.4, 23.2, -2.45, -2.0, pano(CASACO, ((.3, 0, 1),)), (0, 0, -s * 6), (s * 2, 21, -2.2))
        L("body", f"ombro_{n}", s, 1.7, 5.4, 22.1, 23.9, -1.75, 2.35, pano(CASACO, ((.5, 0, 1),)), (0, 0, -s * 11), (s * 1.9, 23.0, 0))
        L("body", f"gola_{n}", s, 2.15, 2.95, 23.2, 26.1, -1.0, 2.3, pano(CASACO, ((.5, .3, 1),)), (0, 0, -s * 15), (s * 2.4, 23.4, 0))
        L("body", f"gola_ponta_{n}", s, 1.6, 3.0, 22.4, 24.0, -2.55, -1.7, pano(CASACO), (0, 0, -s * 20), (s * 2.2, 23.2, -2.1))
        # ---- abas compridas: frente quase fechada e lado, pontas recortadas na textura
        aba = "aba_" + lado
        L(aba, f"aba_frente_{n}", s, .95, 4.1, 5.4, 14.4, -2.35, -1.55,
          pano(CASACO, ((.42, .1, 1), (.8, .35, 1)), (("north", .1, .3, 2, 3, CASACO[1]), ("north", .5, .55, 2, 2, CASACO[3])),
               barra=(8, 5, 2, 0, 2, 5) if s > 0 else (7, 4, 1, 0, 3, 6)))
        L(aba, f"aba_lado_{n}", s, 3.2, 4.3, 5.8, 14.2, -1.7, 1.7,
          pano(CASACO, ((.35, .2, 1), (.7, .4, 1)), barra=(1, 3, 5, 2, 0, 2, 4)))
    B("body", "gola_tras", (-2.6, 23.2, 1.7), (2.6, 26.0, 2.55), pano(CASACO, ((.5, .2, 1),)))
    B("aba_tras", "aba_tras", (-4.3, 5.2, 1.5), (4.3, 14.4, 2.45),
      pano(CASACO, ((.2, .1, 1), (.5, .25, 1), (.78, .15, 1)), (("south", .6, .2, 3, 2, CASACO[0]), ("south", .3, .5, 3, 3, CASACO[1])),
           barra=(5, 3, 1, 0, 2, 4, 7, 5, 2, 0, 1, 3, 6, 4, 2, 1, 0)), (-7, 0, 0), (0, 14, 1.9))

    # ---------------- braços compridos, 3 px, mãos magras
    for s, n, lado in ((1, "d", "right"), (-1, "e", "left")):
        a, f = lado + "Arm", lado + "Forearm"
        L(a, f"manga_{n}", s, 3.8, 6.6, 18.0, 22.8, -1.35, 1.35, pano(CASACO, ((.4, .1, 1),)))
        L(a, f"punho_{n}", s, 3.75, 6.8, 16.9, 18.8, -1.55, 1.55, pano(CASACO, ((.6, 0, 1),), barra=(0, 0, 1, 1, 0, 0)))
        L(f, f"antebraco_{n}", s, 4.15, 6.45, 13.4, 17.8, -1.1, 1.1,
          faixas(1 if s > 0 else 4, (("north", .2, .12, 2, 2, AMEIXA[1]), ("north", .5, .55, 2, 1, FERRUGEM[1]),
                                     ("*", 0, .75, 2, 2, FERRUGEM[0]), ("south", .4, .3, 2, 2, AMEIXA[0]))))
        L(f, f"volta_{n}", s, 4.05, 6.55, 13.3, 14.4, -1.22, 1.22,
          faixas(2 if s > 0 else 0, (("north", .15, 0, 2, 2, AMEIXA[0]), ("north", .65, .3, 2, 1, AMEIXA[1]))))
        L(f, f"volta2_{n}", s, 4.1, 6.5, 15.4, 16.2, -1.18, 1.18, faixas(3, (("*", .5, 0, 2, 2, FERRUGEM[1]),)))
        L(f, f"mao_{n}", s, 4.55, 6.05, 11.8, 13.5, -.65, .65, pano(PELE))
        L(f, f"dedos_{n}", s, 4.65, 5.95, 10.2, 12.0, -.7, .2, mapa(["asa", "asa", "asa"], {"a": "bd917a", "s": "8a5c4a"}, liso(PELE)))
        L(f, f"polegar_{n}", s, 4.1, 4.65, 11.5, 13.0, -.95, -.35, liso(PELE, 1))

    # ---------------- cabeça comprida: mais alta que larga, queixo em degrau
    pele = pano(PELE)
    B("head", "cabeca", (-2.5, 27.0, -2.6), (2.5, 32.4, 2.3), D.per(pele, north=rosto("cabeca", pele)), ppu=3)
    B("head", "queixo", (-1.8, 25.6, -2.6), (1.8, 27.0, 1.5), D.per(pele, north=rosto("queixo", pele)), ppu=3)
    B("head", "nariz", (-.45, 27.8, -3.2), (.45, 30.2, -2.5), mapa(["sca", "sca", "sca", "sca", "aca", "aca", "eee"], {"a": "91705f", "s": "a8887a", "c": "bc9f8c", "e": "70503f"}, pele))
    for s, n in ((1, "d"), (-1, "e")):
        L("head", f"orelha_{n}", s, 2.4, 3.0, 28.4, 30.5, -.6, .5, pele)
    # cabelo: casco justo e muitas mechas
    B("head", "cab_topo", (-2.6, 31.9, -2.8), (2.6, 33.1, 2.5), cabelo(0))
    B("head", "cab_tras", (-2.8, 27.6, 1.6), (2.8, 32.4, 2.9), cabelo(3))
    for s, n in ((1, "d"), (-1, "e")):
        L("head", f"cab_lado_{n}", s, 2.3, 3.0, 30.5, 32.5, -1.6, 2.6, cabelo(2 + s))
        L("head", f"cab_lado_tras_{n}", s, 2.2, 3.1, 27.0, 31.0, .9, 2.8, cabelo(5 + s))
        L("head", f"patilha_{n}", s, 2.3, 3.0, 27.8, 31.8, -2.75, -1.3, mecha_solta(1 + s))
    mechas = (  # (nome, centro, tamanho, giro)
        ("franja1", (1.9, 31.4, -2.85), (1.0, 2.6, .6), (0, 0, 34)),
        ("franja2", (.7, 31.9, -2.95), (1.0, 1.7, .6), (0, 0, -22)),
        ("franja3", (.1, 32.0, -2.75), (5.2, 1.8, .4), (0, 0, -4)),
        ("franja4", (-1.8, 31.2, -2.95), (.9, 2.8, .6), (0, 0, -30)),
        ("franja5", (-2.7, 31.8, -2.3), (.8, 1.9, .8), (0, 0, -36)),
        ("topo1", (-2.3, 32.9, -1.7), (1.2, 1.1, 1.2), (0, 20, 36)),
        ("topo2", (-.6, 33.2, -2.1), (1.1, 1.3, 1.1), (14, 0, 18)),
        ("topo3", (1.3, 33.1, -1.8), (1.3, 1.2, 1.2), (10, 0, -26)),
        ("topo4", (2.6, 32.8, -.5), (1.2, 1.2, 1.3), (0, 0, -40)),
        ("topo6", (.6, 33.2, .5), (1.1, 1.3, 1.2), (-12, 0, -14)),
        ("topo7", (-2.8, 32.7, 1.2), (1.2, 1.1, 1.2), (0, 0, 44)),
        ("topo8", (2.1, 32.9, 1.6), (1.2, 1.2, 1.2), (-20, 0, -30)),
        ("lado1", (3.0, 31.6, -.4), (1.1, .7, .9), (0, 0, -28)),
        ("lado2", (-3.0, 31.8, .5), (1.1, .7, .9), (0, 0, 32)),
        ("lado3", (2.95, 29.6, 1.5), (.9, 1.7, .9), (0, 0, 30)),
        ("lado4", (-2.95, 29.3, 2.0), (.9, 1.7, .9), (0, 0, -34)),
        ("nuca1", (-1.9, 27.4, 2.6), (1.0, 1.8, .9), (0, 0, -24)),
        ("nuca2", (.1, 27.2, 2.7), (1.0, 1.6, .9), (0, 0, 12)),
        ("nuca3", (2.0, 27.5, 2.6), (1.0, 1.8, .9), (0, 0, 28)),
    )
    for i, (nome, c, t, giro) in enumerate(mechas):
        m.cbox("head", nome, c, t, mecha_solta(2) if nome == "franja3" else cabelo(i), giro)

    # ---------------- vara atrás das costas e o jarro
    a, b = (8.8, 12.6, 4.0), (-9.2, 34.0, 4.0)
    comp = math.dist(a, b)
    ang = math.degrees(math.atan2(-(b[0] - a[0]), b[1] - a[1]))  # giro z a partir do +Y
    meio = [(p + q) / 2 for p, q in zip(a, b)]
    m.bone("vara", "body", (0, 23.3, 4.0))
    madeira = pano(VARA, ((.4, 0, .35), (.4, .55, .8)), (("*", 0, .3, 2, 2, VARA[0]), ("*", 0, .68, 2, 1, VARA[0])))
    m.cbox("vara", "haste", meio, (1.0, comp, 1.0), madeira, (0, 0, round(ang, 2)), meio)

    def na_vara(k):
        return [p + (q - p) * k for p, q in zip(a, b)]
    m.cbox("vara", "amarra", na_vara(.955), (1.5, 1.7, 1.5), faixas_corda(), (0, 0, round(ang, 2)))
    m.cbox("body", "presilha", (na_vara(.5)[0], na_vara(.5)[1], 3.0), (1.4, 2.2, 2.2), pano(COURO), (0, 0, round(ang, 2)))
    tip = na_vara(.955)
    x, y, z = tip
    m.bone("jarro", "vara", tip)
    B("jarro", "corda", (x - .22, 27.2, z - .22), (x + .22, y + .2, z + .22), corda)
    B("jarro", "no", (x - .5, 26.7, z - .5), (x + .5, 27.6, z + .5), faixas_corda())
    B("jarro", "asa_topo", (x - .95, 26.3, z - .3), (x + .95, 26.8, z + .3), liso(CORDA, 2))
    for s, n in ((1, "d"), (-1, "e")):
        B("jarro", f"asa_{n}", (x + s * .95 - .22, 25.2, z - .3), (x + s * .95 + .22, 26.6, z + .3), liso(CORDA, 1))
    B("jarro", "rolha", (x - 1.05, 24.8, z - 1.05), (x + 1.05, 25.7, z + 1.05), pano(ROLHA, ((.5, 0, 1),)))
    B("jarro", "gargalo", (x - 1.2, 24.3, z - 1.2), (x + 1.2, 25.0, z + 1.2), liso(VIDRO, 1))
    B("jarro", "vidro", (x - 1.35, 20.9, z - 1.35), (x + 1.35, 24.4, z + 1.35), jarro_face, ppu=4)
    B("jarro", "fundo", (x - 1.45, 20.4, z - 1.45), (x + 1.45, 21.0, z + 1.45), liso(VIDRO, 0))

    # ---------------- colher curta, guardada dentro do antebraço direito
    m.bone("colher", "rightForearm", (5.3, 13.8, 0))
    B("colher", "colher_cabo", (5.05, 13.8, -.25), (5.55, 16.8, .25), pano(VARA, ((.4, 0, 1),)))
    m.bone("concha", "rightForearm", (5.3, 15.8, 0))
    B("concha", "colher_concha", (4.6, 14.9, -.45), (6.0, 16.7, .45), pano(rampa("2b1d10", "4a3320", "7a5832", "9a764a"), ((.3, 0, .7),)))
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


MAO = (5.3, 12.6, -.2)  # ponto da mão que o IK leva ao alvo


def braco(m, pose, prev, lado, alvo, polo):
    """IK do braço até `alvo` (mundo)."""
    a, f = lado + "Arm", lado + "Forearm"
    piv = m.bones[a]["pivot"]
    sinal = 1 if lado == "right" else -1
    M, t = m.world(pose)["body"]
    local = mv(mt(M), [alvo[i] - t[i] for i in range(3)])
    cot = m.bones[f]["pivot"]
    K.two_bone(m, pose, prev, a, f, list(piv), local, polo, list(cot), [sinal * MAO[0], MAO[1], MAO[2]], [0, 0, 1], D.I3)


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
        pose[lado + "Arm"] = {"r": [2 + sopro, 0, s * (4.5 + .6 * sopro)]}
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
        leva(m, pose, prev, "left", [-1.0, 20.8 - 1.2 * puxa, -3.6], [.3, -1, -.1], mao)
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
        leva(m, pose, prev, "right", [6.0 + .5 * math.sin(TAU * t), 17.8, -5.6], [.4, -1, .2], mao)
    return pose


MEXE = 2.4  # segundos por volta da colher


def trabalha(m, t, prev):
    volta = min(2.0, t / MEXE) if t <= 4.8 else 2.0  # duas voltas, depois levanta e cheira
    a = TAU * volta
    cheira = curva(t, [(4.6, 0), (5.4, 1), (6.0, 1), (6.7, 0)])
    funga = curva(t, [(5.35, 0), (5.55, 1), (5.7, 0), (5.85, 1), (6.0, 0)])
    recua = curva(t, [(6.0, 0), (6.45, 1), (7.0, .8), (7.8, 0)])
    inclina = 13 + 1.5 * math.sin(a) - 2 * cheira - 14 * recua
    pose = {"body": {"r": [-inclina, 2 - 2 * math.cos(a), 0]},
            "head": {"r": [-14 - 4 * cheira + 4 * funga + 22 * recua, -4 * math.sin(a) + 26 * recua, 3 - 8 * recua]},
            "vara": {"r": [0, 0, 0]}}
    mao = K.lerp([1.4 + 1.2 * math.cos(a), 19.3, -8.2 - .8 * math.sin(a)], [2.6, 20.4, -6.4], cheira)
    mao[2] += 1.2 * recua
    ponta = K.lerp([2.6 * math.cos(a), 14.8, -12.9 - 1.6 * math.sin(a)], [.4, 24.8, -6.6], cheira)
    braco(m, pose, prev, "right", mao, [1, -.7, .3])
    real = m.point(pose, "rightForearm", MAO)
    d = unit([p - q for p, q in zip(ponta, real)])
    braco(m, pose, prev, "left", [real[i] - 2.3 * d[i] for i in range(3)], [-1, -.8, .2])
    pe = [real[i] - 2.8 * d[i] for i in range(3)]  # o cabo passa pelas duas mãos
    R = K.orient([0, 1, 0], [1, 0, 0], d, [1, 0, 0])
    K.place(m, pose, prev, "colher", R, pe)
    pose["colher"]["s"] = [1, math.dist(pe, ponta) / 3.0, 1]
    K.place(m, pose, prev, "concha", R, ponta)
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
