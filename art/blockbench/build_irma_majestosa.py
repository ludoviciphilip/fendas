#!/usr/bin/env python3
"""Irmã Majestosa (fendas:irma_majestosa): vestido roxo e verde com galão dourado, gola alta, capa longa, coroa de
galhada com uma chama verde flutuando. 38 px sem a galhada.

fendas:estado -> a ordem de irmas_kit.CLIPES (0 idle ... 11 cai).
Rodar: (ulimit -S -v 3000000; /usr/bin/python3 art/blockbench/build_irma_majestosa.py)
"""
import math
import sys

sys.dont_write_bytecode = True
import bandidos_kit as K
import irmas_kit as I
from irmas_kit import TAU, brilho, hexc, liso, mapa, metal, per, rampa, tec

ROXO = rampa("241527", "3b2740", "4d3452", "634567")
ESCURO = rampa("180f1b", "281a2d", "35243b", "46304d")
VERDE = rampa("18261f", "26392f", "334a3d", "43604f")
OURO = rampa("69491f", "a07636", "c99c4c", "ebc978")
PELE = rampa("a8776a", "dcae98", "f6d2bc", "ffe4d2")
CABELO = rampa("130c0f", "22161a", "332328", "47323a")
SAPATO = rampa("0e090b", "1a1114", "281a20", "37252c")
FOGO = ("2a9a46", "4fd46a", "96f590", "e8ffd6")
JADE = rampa("14522f", "22864a", "46c06e", "b6f5c4")

DURA = {"idle": 4.0, "anda": 1.1, "observa": 4.0, "golpe1": 1.0, "golpe2": 1.2, "magia": 1.6, "solta": .6,
        "area": 1.6, "passo": .6, "cansada": 2.4, "luto": 2.0, "cai": 1.8}
RH, LH = [10.9, 19.5, -1.0], [-10.9, 19.5, -1.0]


# ================================================================ pintores
ROSTO = [
    "hhhhhhhhhhhhhhhhhh",
    "hhhhhhhhhhhhhhhhhh",
    "hhhhhhhhhhhhhhhhhh",
    "hhhhhhhsssshhhhhhh",
    "hhhhhsssssssshhhhh",
    "hhhsssssssssssshhh",
    "hhssssssssssssSShh",
    "hhsbbbbsssssbbbshh",
    "hhsddddssssddddshh",
    "hhswwkksssskkwwshh",
    "hhssSSSssssSSSsshh",
    "hhssssssnSssssSShh",
    "hhssssssnnssssSShh",
    "hhsssssllllsssSShh",
    "hhssssssLLssssSShh",
    "hhsssssssssssSSShh",
    "hhhSssssssssSSShhh",
    "hhhhSSSSSSSSSShhhh",
]
ROSTO[7] = "hhsbbbbssssbbbbshh"
PAL = {"h": "22161a", "s": "f6d2bc", "S": "e0b49e", "b": "2b1b1c", "d": "4a2c2a", "w": "f4ece4", "k": "241718",
       "n": "c8917c", "l": "b0625a", "L": "dc978a"}


def trapezio(base, topo):
    """recorta o retângulo em trapézio: `topo` = fração da largura que sobra no alto."""
    def fora(f, u, v, W, H):
        if f not in ("north", "south"):
            return f == "down" or f == "up"
        meia = W / 2 * (topo + (1 - topo) * (v + .5) / H)
        return abs(u + .5 - W / 2) > meia + .25
    return I.recorte(base, fora)


def saia(topo, verde=0.0, galao=(), barra=2, emblema=False, miolo=ROXO, dobras=(.3, .68), seed=0):
    """pano da saia em trapézio: verde em cima (fração `verde`, borda escorrida), roxo embaixo, galões."""
    escorre = (0, 3, 1, 5, 2, 0, 4, 1, 3, 2)

    def p(f, u, v, W, H):
        if f == "up" or f == "down":
            return None
        cu = u if f == "north" else W - 1 - u
        meia = W / 2 * (topo + (1 - topo) * (v + .5) / H)
        d = abs(u + .5 - W / 2)
        if d > meia + .25:
            return None
        r = miolo
        if v < verde * H + escorre[(cu // 2 + seed) % len(escorre)] - 2:
            r = VERDE
        t = 2
        for fu in dobras:
            col = int(fu * W)
            if v > H * .12:
                if cu == col:
                    t = 1
                elif cu == col + 1:
                    t = 3
        if v > H * .55 and (cu + seed) % 5 == 0:
            t = max(1, t - 1)
        cor = r[t]
        borda = meia - d
        if borda < 1:
            cor = r[1]
        if f == "north":
            if ("l" in galao and u < W / 2 and borda < 1.05) or ("r" in galao and u > W / 2 and borda < 1.05):
                cor = OURO[3 if (v // 4) % 2 else 2]
            if barra and H - 1 - barra <= v < H - 1:
                cor = OURO[3 if v == H - 1 - barra else 1 if (cu + 1) % 4 == 0 else 2]
            if emblema:
                k, j = cu - W // 2, v - int(H * .76)
                if (0 <= j < 5 and abs(k) == 4 - j) or (j in (-2, -1) and abs(k) == 4):
                    cor = OURO[2]
        if v == H - 1:
            cor = r[0]
        return cor
    return p


def faixa(base):
    """segundo galão no meio do pano (o andar de cima da sobressaia)."""
    def p(f, u, v, W, H):
        cor = base(f, u, v, W, H)
        if cor is not None and f == "north":
            k = v - int(H * .5) - int(abs(u + .5 - W / 2) * .3)
            if k == 0:
                return OURO[3]
            if k == 1:
                return ROXO[0]
        return cor
    return p


def tabardo(f, u, v, W, H):
    if f in ("up", "down"):
        return None
    d = abs(u + .5 - W / 2)
    ponta = H - 1 - v
    if ponta < d * .9:
        return None
    cor = ROXO[2 if d > 1.5 else 3 if (v // 6) % 2 else 2]
    if W / 2 - d < 1.0 or ponta < d * .9 + 1.2:
        cor = OURO[2 if (v // 3) % 3 else 3]
    if f == "north":
        j = v - int(H * .50)
        k = d - .5
        if (0 <= j <= 4 and k == 4 - j) or (j in (-3, -2) and k == 3) or (j == 6 and k < 1):
            cor = OURO[3]
        if j in (8, 9) and k < 1:
            cor = OURO[2]
    return cor


def capa(topo, lado, galao=True, seed=0):
    """meia capa em trapézio: reta na costura do meio, abrindo para fora; `lado` = +1 direita, -1 esquerda."""
    def p(f, u, v, W, H):
        if f in ("down", "east", "west"):
            return None
        if f == "up":
            cu = u if lado > 0 else W - 1 - u
            return ROXO[2] if cu + .5 <= W * topo else None
        cu = u if (f == "south") == (lado > 0) else W - 1 - u   # 0 = costura do meio
        larg = W * (topo + (1 - topo) * (v + .5) / H)
        if cu + .5 > larg:
            return None
        r = ROXO if f == "south" else ESCURO
        t = 2
        if (cu + seed) % 6 == 3 and v > 2:
            t = 1
        elif (cu + seed) % 6 == 4 and v > 4:
            t = 3
        cor = r[t]
        if cu + 1.5 > larg:
            cor = OURO[2 if (v // 3) % 3 else 3] if f == "south" else OURO[1]
        if galao and v >= H - 3:
            cor = r[0] if v == H - 1 else OURO[3 if v == H - 3 else 2 if (cu + 1) % 4 else 1]
        return cor
    return p


def capelete(f, u, v, W, H):
    """pala redonda sobre os ombros, vista de costas."""
    if f in ("down", "east", "west"):
        return None
    if f == "up":
        return ROXO[2]
    d = abs(u + .5 - W / 2)   # capelete
    fim = H - d * .55
    if v + .5 > fim:
        return None
    if v + .5 > fim - 1.5:
        return OURO[2 if u % 3 else 3]
    return ROXO[3 if v < 2 else 1 if (u + v // 3) % 6 == 0 else 2]


def corpete(f, u, v, W, H):
    """peito: verde dos lados, centro roxo entre dois galões, decote de pele."""
    if f in ("up", "down"):
        return VERDE[2 if f == "up" else 0]
    cu = u - W // 2
    cor = VERDE[1 if u in (0, W - 1) else 2]
    if f == "north":
        d = abs(u + .5 - W / 2)
        if d < 3:
            cor = ROXO[2 if v < H - 3 else 1]
        if 3 <= d < 4:
            cor = OURO[2 if v % 3 else 3]
        if v < 4 - d * .8:
            cor = PELE[2 if v else 1]
        elif v < 5.4 - d * .8 and d < 4:
            cor = OURO[3]
    elif (cu % 4) == 0:
        cor = VERDE[1]
    if v == H - 1:
        cor = ESCURO[0]
    return cor


def cintura(f, u, v, W, H):
    if f in ("up", "down"):
        return ROXO[1]
    cor = ROXO[1 if u in (0, W - 1) else 2]
    if f == "north":
        d = abs(u + .5 - W / 2)
        if d < 2 and v % 3 == 1:
            cor = OURO[2]
        if 2 <= d < 3:
            cor = OURO[1]
    elif (u + 1) % 4 == 0:
        cor = ROXO[1]
    return cor


def cinto(f, u, v, W, H):
    if f in ("up", "down"):
        return OURO[1]
    return OURO[3 if v == 0 else 2 if (u % 5) else 1]


def gola(f, u, v, W, H):
    """asa da gola alta: pontuda para fora, forro escuro e galão na borda."""
    if f in ("up", "down", "east", "west"):
        return OURO[1]
    cu = u if f == "north" else W - 1 - u   # 0 = lado de fora (lado direito visto de frente)
    corte = int(cu * .45)
    if v < corte:
        return None
    cor = ROXO[1 if f == "north" else 2]
    if f == "north" and 2 < cu < W - 3 and v > corte + 3:
        cor = ESCURO[2 if (cu % 3) else 1]
    if v < corte + 1 or cu < 1:
        cor = OURO[3 if v == corte else 2]
    return cor


def gola_e(f, u, v, W, H):
    return gola(f, W - 1 - u, v, W, H) if f in ("north", "south") else gola(f, u, v, W, H)


def cabelo(f, u, v, W, H):
    if f == "down":
        return CABELO[0]
    t = 2
    if (u * 3 + (v // 4)) % 7 in (0, 1):
        t = 1
    elif (u * 3 + (v // 4)) % 7 == 4:
        t = 3
    return CABELO[t]


def mao(f, u, v, W, H):
    if f == "down":
        return PELE[0]
    if f == "up":
        return PELE[3]
    return PELE[1 if u in (0, W - 1) and W > 2 else 2]


# ================================================================ modelo
def modelo():
    m = I.Irma("irma_majestosa")
    m.duras, m.passada, m.apoio = DURA, 11.0, .62
    m.props = ("chama", "galhada")
    m.skeleton((2.0, 18, 0), (2.1, 10, -.3), (2.2, 2, 0), (0, 30.6, 0), (4.8, 28.0, 0), (8.1, 24.0, .5),
               (11.2, 19.4, -.3))
    m.bone("quadril", "root", (0, 18, 0))
    G_OURO = metal(OURO)

    for side, s, n in (("right", 1, "d"), ("left", -1, "e")):
        m.L(side + "Foot", f"sapato_{n}", s, 1.1, 3.4, 0, 1.6, -3.0, 1.2, liso(SAPATO, 2))
        m.L(side + "Shin", f"canela_{n}", s, 1.3, 3.0, 1.4, 10.4, -1.0, 1.0, tec(ESCURO))
        m.L(side + "Leg", f"coxa_{n}", s, .9, 3.1, 9.6, 18.0, -1.2, 1.2, tec(ESCURO))

        arm, fore = side + "Arm", side + "Forearm"
        m.barra(arm, f"manga_{n}", (s * 4.6, 28.0, 0), (s * 6.3, 26.0, .2), 3.3, 3.5, tec(VERDE, dobras=((.4, 0, 1),)))
        m.barra(arm, f"manga_baixa_{n}", (s * 6.2, 26.2, .2), (s * 8.1, 23.9, .45), 3.0, 3.1,
                tec(VERDE, dobras=((.65, 0, 1),), trim=OURO, baixo=1))
        m.barra(arm, f"ombreira_baixa_{n}", (s * 4.9, 28.6, .1), (s * 6.6, 26.9, .2), 4.2, 4.6,
                tec(ROXO, trim=OURO, baixo=2, faces="nsew", dentes=(0, 1, 2, 1)), ext=.2)
        m.barra(fore, f"antebraco_{n}", (s * 7.9, 24.2, .5), (s * 9.9, 21.5, .05), 2.4, 2.6,
                tec(ROXO, dobras=((.5, 0, 1),)))
        m.barra(fore, f"punho_{n}", (s * 9.75, 21.75, .1), (s * 10.5, 20.75, -.1), 2.9, 3.0, G_OURO, ext=.1)
        hand = side + "Hand"
        m.bone(hand, fore, (s * 10.65, 20.55, -.1))
        m.barra(hand, f"palma_{n}", (s * 10.6, 20.65, -.2), (s * 11.75, 19.15, -.4), 1.5, 2.2, mao, ext=.15)
        for k, (dz, comp) in enumerate(((-1.15, 1.7), (-.4, 2.0), (.35, 1.8))):
            m.barra(hand, f"dedo{k}_{n}", (s * 11.7, 19.2, -.4 + dz * .65),
                    (s * (11.7 + comp * .6), 19.2 - comp * .8, -.5 + dz * .75), .75, .62, mao, ext=.1)
        m.barra(hand, f"polegar_{n}", (s * 10.45, 20.05, -1.2), (s * 10.7, 18.45, -1.95), .75, .75, mao, ext=.15)

        # ombreiras de duas abas e a gola alta aberta
        m.L("body", f"ombreira_{n}", s, 2.8, 6.9, 28.1, 29.6, -2.6, 2.7,
            tec(ROXO, trim=OURO, baixo=1, faces="nsew"), rot=(0, 0, -17), piv=(2.8, 29.0, 0))
        m.L("body", f"ombreira_alta_{n}", s, 3.0, 5.6, 29.3, 30.4, -2.0, 2.1,
            tec(ROXO, trim=OURO, baixo=1, faces="nsew"), rot=(0, 0, -20), piv=(3.0, 29.8, 0))
        m.L("body", f"fivela_{n}", s, 2.6, 3.9, 28.0, 29.3, -2.85, -2.2, G_OURO)
        m.L("body", f"gola_{n}", s, 2.0, 6.4, 29.0, 35.4, .9, 1.5, gola if s > 0 else gola_e,
            rot=(0, 34, -17), piv=(2.0, 29.0, 1.2))

    # ---------------- tronco
    m.B("body", "bacia", -2.9, 2.9, 17.6, 21.2, -1.7, 1.7, tec(ESCURO))
    m.B("body", "cintura", -2.75, 2.75, 20.8, 25.2, -1.7, 1.7, cintura)
    m.B("body", "peito", -3.5, 3.5, 24.8, 29.2, -2.15, 1.9, corpete)
    m.B("body", "busto", -3.15, 3.15, 25.2, 27.4, -2.85, -2.1,
        tec(VERDE, manchas=((.3, 0, 6, 4, ROXO[2]),), dobras=((.5, .5, 1),)))
    m.B("body", "ombros", -4.4, 4.4, 27.4, 29.5, -2.0, 2.0, tec(VERDE))
    m.B("body", "cinto", -3.15, 3.15, 21.4, 22.4, -2.05, 2.05, cinto)
    m.B("body", "fecho", -.8, .8, 21.1, 22.7, -2.45, -1.95, G_OURO)
    m.B("body", "colar", -2.2, 2.2, 28.7, 29.4, -2.45, -2.0, G_OURO)
    m.B("body", "colar_ponta", -.9, .9, 28.0, 28.9, -2.55, -2.05, G_OURO)
    m.B("body", "pescoco", -1.25, 1.25, 29.0, 31.6, -1.2, 1.2, liso(PELE, 2))
    m.B("body", "gargantilha", -1.45, 1.45, 29.5, 30.6, -1.4, 1.35, tec(VERDE))
    m.B("body", "gema_colo", -.65, .65, 28.9, 30.2, -1.8, -1.35, metal(JADE))
    m.B("body", "gola_tras", -3.4, 3.4, 28.6, 34.0, 2.0, 2.7,
        tec(ROXO, trim=OURO, topo=2, lados="lr"), rot=(9, 0, 0), piv=(0, 28.6, 2.3))
    m.B("body", "capuz_gola", -2.9, 2.9, 28.4, 31.8, 2.4, 3.6, tec(ROXO, dobras=((.5, 0, 1),), trim=OURO, baixo=1))

    # ---------------- capa longa em dois trechos (atraso)
    m.pano_osso("capa", (0, 29.0, 2.6), "capa", pai="body")
    m.pano_osso("capa2", (0, 18.4, 4.7), "capa", pai="capa")
    for s, n in ((1, "d"), (-1, "e")):
        m.L("capa", f"capa_alta_{n}", s, -.3, 8.4, 17.8, 29.2, 2.55, 3.05, capa(.72, s, False),
            rot=(-9, 12, 0), piv=(0, 29.2, 2.8))
        m.L("capa2", f"capa_baixa_{n}", s, -.5, 11.0, 6.4, 18.6, 4.5, 5.0, capa(.76, s, True, seed=2),
            rot=(-11, 9, 0), piv=(0, 18.4, 4.75))
    m.box("body", "capelete", (-6.0, 23.6, 3.0), (6.0, 29.2, 3.5), capelete, (-6, 0, 0), (0, 29.2, 3.25))

    # ---------------- saia: anel de panos inclinados, sem degraus
    m.B("quadril", "saia_miolo", -2.6, 2.6, 12.0, 21.6, -1.9, 1.9, tec(ESCURO))
    TOPO, BASE_ = 22.0, .15
    RT, RB = (3.2, 2.2), (9.6, 7.2)
    panos = (("aba_f", "frente", 0, 0, (("saia_f", 0, 6.4, saia(.55, .60, barra=0, miolo=ESCURO, dobras=(.22, .45, .72))),)),
             ("aba_fd", "frente", -1, -42, (("saia_fd", -42, 7.2, saia(.42, .62, galao="l", emblema=True, seed=1)),)),
             ("aba_fe", "frente", 1, 42, (("saia_fe", 42, 7.2, saia(.42, .62, galao="r", emblema=True, seed=4)),)),
             ("aba_ld", "lado", 1, -88, (("saia_ld", -88, 7.0, saia(.45, .66, galao="r", seed=2)),)),
             ("aba_le", "lado", -1, 88, (("saia_le", 88, 7.0, saia(.45, .66, galao="l", seed=5)),)),
             ("aba_td", "tras", 0, -136, (("saia_td", -136, 7.4, saia(.42, 0, galao="l", seed=3)),)),
             ("aba_te", "tras", 0, 136, (("saia_te", 136, 7.4, saia(.42, 0, galao="r", seed=6)),)),
             ("aba_t", "tras", 0, 180, (("saia_t", 180, 7.2, saia(.45, 0, seed=7, dobras=(.25, .5, .75))),)))
    for osso, tipo, lado, az, itens in panos:
        a = math.radians(az)
        m.pano_osso(osso, (-RT[0] * math.sin(a), TOPO, -RT[1] * math.cos(a)), tipo, lado)
        for nome, z, larg, tinta in itens:
            m.painel(osso, nome, z, RT, RB, TOPO, BASE_, larg, tinta)
    # sobressaia nos quadris e o tabardo da frente
    for az, osso, nome, s in ((-52, "aba_fd", "aba_q_fd", 1), (52, "aba_fe", "aba_q_fe", 1),
                              (-112, "aba_ld", "aba_q_td", 2), (112, "aba_le", "aba_q_te", 2)):
        m.painel(osso, nome, az, (3.5, 2.5), (8.2, 6.2), 22.4, 14.0 if s == 1 else 13.0, 6.2,
                 faixa(saia(.55, 0, galao="r" if az < 0 else "l", barra=1, seed=s, dobras=(.5,))))
    m.painel("aba_f", "tabardo", 0, (0, 2.75), (0, 7.3), 22.0, 8.0, 4.8, tabardo)

    # ---------------- cabeça
    m.B("head", "cranio", -3.0, 3.0, 31.2, 37.2, -2.8, 2.4,
        per(cabelo, north=mapa(ROSTO, PAL, cabelo), down=liso(PELE, 1)), ppu=3)
    m.B("head", "cabelo_topo", -3.15, 3.15, 36.7, 38.0, -2.95, 2.8, cabelo)
    m.B("head", "cabelo_tras", -3.3, 3.3, 30.4, 37.3, 1.5, 3.2, cabelo)
    for s, n in ((1, "d"), (-1, "e")):
        m.L("head", f"mecha_{n}", s, 2.55, 3.45, 29.8, 36.4, -3.1, -1.4, cabelo)
        m.L("head", f"cabelo_lado_{n}", s, 2.9, 3.4, 31.0, 36.8, -1.6, 1.8, cabelo)
    # coroa: aro, três pontas e a gema
    m.B("head", "coroa_frente", -3.55, 3.55, 35.9, 37.4, -3.45, -2.75, cinto)
    m.B("head", "coroa_tras", -3.55, 3.55, 35.9, 37.4, 2.75, 3.45, cinto)
    for s, n in ((1, "d"), (-1, "e")):
        m.L("head", f"coroa_lado_{n}", s, 2.95, 3.6, 35.9, 37.4, -2.9, 2.9, cinto)
        m.L("head", f"coroa_ponta_{n}", s, 1.45, 2.35, 37.2, 39.4, -3.35, -2.8, G_OURO)
        m.L("head", f"coroa_canto_{n}", s, 3.0, 3.6, 37.2, 38.6, -3.4, -2.8, G_OURO)
    m.B("head", "coroa_ponta", -.55, .55, 37.2, 40.2, -3.4, -2.8, G_OURO)
    m.B("head", "coroa_ponta_b", -1.0, 1.0, 37.2, 38.4, -3.35, -2.8, G_OURO)
    m.B("head", "coroa_bico", -.5, .5, 34.9, 36.0, -3.4, -2.8, G_OURO)
    m.B("head", "coroa_gema", -.6, .6, 36.0, 37.7, -3.75, -3.35, metal(JADE))

    m.bone("galhada", "head", (0, 37.0, 0))
    for s, n in ((1, "d"), (-1, "e")):
        def g(nome, a, b, w, s=s):
            def esc(p):
                return (s * (2.7 + (p[0] - 2.7) * 1.14), 37.2 + (p[1] - 37.2) * 1.04, p[2])
            m.barra("galhada", nome, esc(a), esc(b), w, w, G_OURO, ext=.3)
        g(f"haste1_{n}", (4.6, 39.0, 0), (2.7, 37.2, 0), 1.15)
        g(f"haste2_{n}", (5.3, 41.7, .2), (4.6, 39.0, 0), 1.0)
        g(f"haste3_{n}", (4.7, 44.6, .1), (5.3, 41.7, .2), .85)
        g(f"ramo1_{n}", (6.9, 39.8, -.1), (4.6, 39.0, 0), .85)
        g(f"ramo1b_{n}", (7.2, 41.6, -.1), (6.9, 39.8, -.1), .7)
        g(f"ramo2_{n}", (6.9, 43.3, .2), (5.3, 41.7, .2), .75)
        g(f"ramo3_{n}", (3.1, 43.0, 0), (5.0, 41.0, .1), .75)

    m.bone("chama", "head", (0, 41.6, -.4))

    def fogo(nome, x, y, w, h, seed, d=None):
        m.cbox("chama", nome, (x, y, -.4), (w, h, d or w), brilho(*FOGO, seed=seed))
    fogo("chama_base", 0, 41.6, 2.6, 1.8, 0, 2.0)
    fogo("chama_meio", -.25, 43.0, 1.9, 1.4, 2, 1.5)
    fogo("chama_alta", .15, 44.2, 1.1, 1.3, 1, .9)
    fogo("chama_pe", .1, 40.5, 1.4, .7, 3)
    for i, (dx, dy) in enumerate(((-.5, 45.3), (1.6, 43.6), (-1.7, 42.6))):
        m.bone(f"faisca{i + 1}", "chama", (dx, dy, -.4))
        m.cbox(f"faisca{i + 1}", f"faisca{i + 1}", (dx, dy, -.4), (.6, .6, .6), brilho(*FOGO, seed=i))
    return m


# ================================================================ clipes
BASE = I.guarda(RH, LH, body_r=[1, 0, 0], head_r=[-1, 0, 0], fs=1.0, sopro=1.2, fz=0.0, fx=0.0)


def tr(keys, t):
    return K.track(BASE, keys, t)


def q_idle(t):
    k = TAU * t / DURA["idle"]
    r, r2 = math.sin(k), math.sin(k - .9)
    r2 += math.sin(.9)
    return dict(BASE, body_r=[1.0 + .8 * r, 0, 0], body_p=[0, .16 * r, 0],
                head_r=[-1 - 1.0 * r2, 5 * (math.sin(k + .5) - math.sin(.5)), 0],
                rh=[RH[0], RH[1] + .25 * r2, RH[2]], lh=[LH[0], LH[1] + .25 * r2, LH[2]], rm=[4 * r, 0, 0],
                lm=[4 * r2, 0, 0], fs=1.0 + .09 * math.sin(k * 5) + .05 * math.sin(k * 9))


def q_anda(t):
    u = t / DURA["anda"]
    k = TAU * u
    zr, yr, pr = K.gait(u, 11.0, 1.6, .62)
    zl, yl, pl = K.gait(u + .5, 11.0, 1.6, .62)
    b = math.sin(2 * k)
    return dict(BASE, root_p=[.2 * math.sin(k), -.5 + .28 * b, 0], body_r=[-4 - .8 * b, 4.5 * math.sin(k), 1.0 * math.sin(k)],
                head_r=[3, -4 * math.sin(k), 0], rf=[0, yr, zr], lf=[0, yl, zl], rfp=pr, lfp=pl,
                rh=[10.4, 20.0 + .2 * b, -1.2 + 1.4 * math.sin(k)], lh=[-10.4, 20.0 + .2 * b, -1.2 - 1.4 * math.sin(k)],
                vento=6 + 2 * b, sopro=.5, fs=1.05 + .08 * math.sin(k * 3))


def q_observa(t):
    k = TAU * t / DURA["observa"]
    r = math.sin(2 * k)
    olha = math.sin(k)
    return dict(BASE, body_r=[2 + .8 * r, 3 * olha, 0], body_p=[0, .14 * r, 0],
                head_r=[5 + 2 * math.sin(k * 2 + 1), 26 * olha, 4 * math.sin(k + .8)],
                rh=[1.1, 22.4 + .2 * r, -6.4], lh=[-.9, 21.6 + .2 * r, -6.2], rp=[1, -.4, .3], lp=[-1, -.4, .3],
                rm=[10, 0, -38], lm=[10, 0, 38], fs=.95 + .1 * math.sin(k * 6), sopro=1.4)


def q_golpe1(t):
    """a galhada manda: a mão direita sobe alto atrás da coroa e desce apontando para a frente."""
    junta = dict(body_r=[4, -8, 0], rh=[9.5, 27, -4], rm=[20, 0, 0], fs=1.3)
    alto = dict(body_r=[12, -22, 0], head_r=[2, 16, 0], rh=[8.0, 37.5, 2.0], rp=[1, -.1, .4], rm=[50, 0, 0],
                lh=[-5.0, 25.0, -7.0], lm=[20, 0, 0], rf=[.4, 0, 1.6], lf=[-.4, 0, -1.6], fs=1.9, fz=1.4, abre=3)
    bate = dict(root_p=[0, -1.6, -1.2], body_r=[-15, 17, 0], head_r=[10, -13, 0], rh=[3.2, 25.6, -11.6],
                rp=[1, -.5, .3], rm=[-25, 0, 0], lh=[-10.5, 20.5, 2.5], rf=[.4, 0, 3.0], lf=[-.4, 0, -3.4],
                fs=1.7, fz=-3.6, abre=9, vento=8)
    fica = dict(bate, body_r=[-17, 19, 0], rh=[3.0, 24.8, -11.5], fs=1.5, abre=5, vento=3, fz=-2.6)
    return tr([(0, {}), (.18, junta, "io"), (.40, alto, "out"), (.49, alto), (.60, bate, "in"), (.74, fica, "out"),
               (1.0, {}, "io")], t)


def q_golpe2(t):
    """a chama ceifa: o braço cruza até o ombro esquerdo e varre o ar de ponta a ponta, na altura do peito."""
    junta = dict(body_r=[0, 14, 0], rh=[3.0, 25.5, -10.0], rm=[0, 0, -30])
    carrega = dict(root_p=[0, -1.0, 0], body_r=[2, 44, 6], head_r=[0, -34, 0], rh=[-6.0, 30.0, -7.5], rp=[.7, -.4, .8],
                   rm=[0, 40, -40], lh=[-12.0, 24.0, 4.0], rf=[.4, 0, -1.8], lf=[-.4, 0, 1.8], fs=1.8, fx=-2.2, abre=4)
    bate = dict(root_p=[0, -1.8, -.8], body_r=[-9, -4, 0], head_r=[6, 2, 0], rh=[3.0, 26.5, -11.8], rp=[.7, -.4, .8],
                rm=[-10, 0, 0], lh=[-11.5, 23.0, 1.0], rf=[.4, 0, 2.2], lf=[-.4, 0, -2.6], fs=2.0, fx=1.0, fz=-3.0,
                abre=11, vento=4)
    passa = dict(bate, body_r=[-7, -40, -5], head_r=[4, 34, 0], rh=[13.5, 28.0, -1.0], rp=[.2, -1, .3], rm=[0, -30, 40],
                 lh=[-7.0, 22.0, -6.0], fx=3.0, fz=-1.0, abre=9)
    return tr([(0, {}), (.22, junta, "io"), (.54, carrega, "out"), (.68, carrega), (.80, bate, "in"),
               (.92, passa, "out"), (1.2, {}, "io")], t)


def q_area(t):
    """os dois braços sobem, a chama cresce, e tudo desce de uma vez."""
    junta = dict(body_r=[-9, 0, 0], head_r=[-8, 0, 0], rh=[2.0, 24, -8.5], lh=[-2.0, 24, -8.5], rm=[20, 0, -30],
                 lm=[20, 0, 30], fs=.8)
    abre_ = dict(body_r=[4, 0, 0], head_r=[6, 0, 0], rh=[13.5, 29, -3], lh=[-13.5, 29, -3], rp=[.4, -1, .2],
                 lp=[-.4, -1, .2], fs=1.7, abre=4, rm=[30, 0, 20], lm=[30, 0, -20])
    alto = dict(root_p=[0, .5, 0], body_r=[10, 0, 0], head_r=[14, 0, 0], rh=[9.0, 38.5, -2.0], lh=[-9.0, 38.5, -2.0],
                rp=[1, -.3, .2], lp=[-1, -.3, .2], rm=[50, 0, 10], lm=[50, 0, -10], fs=2.7, abre=5, rf=[1.0, 0, 0],
                lf=[-1.0, 0, 0])
    topo = dict(alto, body_r=[12, 0, 0], fs=3.0)
    bate = dict(root_p=[0, -5.0, -.5], body_r=[-22, 0, 0], head_r=[18, 0, 0], rh=[13.0, 19.0, -6.5],
                lh=[-13.0, 19.0, -6.5], rp=[.5, .3, .8], lp=[-.5, .3, .8], rm=[-20, 0, 20], lm=[-20, 0, -20],
                fs=2.3, fz=-1.0, abre=24, rf=[2.0, 0, 1.0], lf=[-2.0, 0, -1.0], rknee=[.4, 0, -1], lknee=[-.4, 0, -1])
    fica = dict(bate, root_p=[0, -4.6, -.5], fs=1.6, abre=13)
    return tr([(0, {}), (.24, junta, "io"), (.55, abre_, "io"), (.84, alto, "out"), (.98, topo), (1.10, bate, "in"),
               (1.32, fica, "out"), (1.6, {}, "io")], t)


def q_magia(t):
    k = TAU * t / DURA["magia"]
    a, b = math.sin(k), math.sin(2 * k)
    return dict(BASE, root_p=[0, -.4 + .2 * a, 0], body_r=[5 + 1.2 * a, -12, 0], head_r=[2 + 1.5 * a, 11, -3],
                rh=[7.5 + .6 * math.cos(k), 32.0 + .7 * a, -6.5 + .6 * b], rp=[1, -.6, .2], rm=[45 + 8 * a, 0, 10],
                lh=[-10.5, 22.5 + .5 * b, -5.0], lm=[-20 + 8 * b, 0, -15], fs=1.75 + .3 * a + .12 * math.sin(6 * k),
                abre=5 + 2 * a, vento=2 * b, sopro=2.6, rf=[.6, 0, 1.0], lf=[-.6, 0, -1.0])


def q_solta(t):
    a = q_magia(0)
    puxa = dict(body_r=[9, -26, 0], head_r=[-2, 22, 0], rh=[9.5, 29.0, -1.0], rm=[20, 0, 0], lh=[-6.0, 25.0, -9.0],
                fs=2.1)
    bate = dict(root_p=[0, -1.2, -1.4], body_r=[-10, 20, 0], head_r=[6, -17, 0], rh=[3.6, 29.0, -11.6], rp=[1, -.6, .3],
                rm=[25, 0, 0], lh=[-10.5, 21.0, 2.5], rf=[.5, 0, 2.6], lf=[-.5, 0, -3.0], fs=1.2, fz=-4.5, vento=9,
                abre=7, sopro=.5)
    fica = dict(bate, body_r=[-11, 22, 0], rh=[3.6, 28.4, -11.5], fs=.8, fz=-1.0, vento=3, abre=3)
    return K.track(a, [(0, {}), (.12, puxa, "out"), (.25, bate, "io"), (.38, fica, "out"), (.6, dict(BASE), "io")], t)


def q_passo(t):
    junta = dict(root_p=[0, -2.2, -.4], body_r=[-10, 0, 0], head_r=[7, 0, 0], rh=[8.0, 20.0, -3.0], lh=[-8.0, 20.0, -3.0])
    voa = dict(root_p=[0, .9, 1.0], body_r=[-19, 0, 0], head_r=[15, 0, 0], rh=[11.0, 21.0, 4.0], lh=[-11.0, 21.0, 4.0],
               rf=[0, 2.6, 4.0], lf=[0, 1.8, -2.6], rfp=-28, lfp=14, vento=24, abre=9, rm=[-25, 0, 0], lm=[-25, 0, 0],
               fz=2.6, sopro=0)
    cai = dict(junta, root_p=[0, -2.6, .2], body_r=[-7, 0, 0], vento=-10, abre=13, rf=[.6, 0, 1.6], lf=[-.6, 0, -1.4],
               fz=-1.4)
    return tr([(0, {}), (.10, junta, "out"), (.25, voa, "out"), (.42, cai, "in"), (.6, {}, "io")], t)


def q_cansada(t):
    k = TAU * t / DURA["cansada"]
    a, b = math.sin(k), math.sin(2 * k + .6)
    return dict(BASE, root_p=[.8 * a, -3.2 - .45 * b, 0], body_r=[-13 - 3 * b, 3 * a, -4 * a],
                head_r=[-16 - 4 * b, 6 * a, 13 + 3 * a], lh=[-4.4, 34.0 - .6 * b, -6.0], lp=[-1, -.8, -.1],
                lm=[30, 0, 20], rh=[8.2, 14.5 + .5 * b, -5.0], rm=[-10, 0, 8], rf=[1.0, 0, 1.0], lf=[-1.0, 0, -1.2],
                rknee=[.4, 0, -1], lknee=[-.4, 0, -1], abre=5 + 2 * b, fs=.6 + .14 * math.sin(7 * k) * math.sin(2 * k),
                fz=-1.0, fx=1.4 * a, sopro=1.6)


def q_luto(t):
    choque = dict(root_p=[0, .2, .8], body_r=[13, 0, 0], head_r=[18, 0, -6], rh=[10.5, 27.0, -5.0], lh=[-10.5, 27.0, -5.0],
                  rm=[40, 0, 25], lm=[40, 0, -25], fs=2.6, abre=5)
    cobre = dict(root_p=[0, -5.0, -.4], body_r=[-22, 0, 0], head_r=[-13, 0, 6], rh=[1.9, 31.0, -7.6], lh=[-1.9, 31.0, -7.6],
                 rp=[1, -1, .1], lp=[-1, -1, .1], rm=[55, 0, -10], lm=[55, 0, 10], fs=.35, abre=16, rf=[1.0, 0, 1.6],
                 lf=[-1.0, 0, -1.6])
    fundo = dict(cobre, root_p=[0, -5.8, -.4], body_r=[-28, 0, 0], head_r=[-17, 0, -6], fs=.3)
    soluco = dict(fundo, root_p=[0, -5.2, -.4], body_r=[-23, 0, 0])
    ergue = dict(root_p=[0, -1.0, 0], body_r=[7, 0, 0], head_r=[10, 0, 0], rh=[9.0, 22.0, -4.0], lh=[-9.0, 22.0, -4.0],
                 fs=2.3, abre=6)
    return tr([(0, {}), (.24, choque, "out"), (.66, cobre, "io"), (.90, fundo, "out"), (1.08, soluco), (1.26, fundo),
               (1.66, ergue, "io"), (2.0, {}, "io")], t)


def q_cai(t):
    tonto = dict(root_p=[0, .2, 1.2], body_r=[14, -10, 4], head_r=[18, 0, 10], rh=[10.5, 27.0, -2.0],
                 lh=[-10.5, 25.0, -2.0], fs=2.4, abre=7, rf=[.5, 0, 1.4])
    joelho = dict(root_p=[0, -9.0, 0], body_r=[-6, 3, -3], head_r=[-20, 0, -6], rh=[7.5, 19.0, -5.0], lh=[-7.5, 19.0, -5.0],
                  rf=[.8, 0, 5.0], lf=[-.8, 0, 4.4], rfp=-60, lfp=-60, rknee=[.2, -.3, -1], lknee=[-.2, -.3, -1],
                  fs=1.1, abre=34, sopro=0)
    tomba = dict(joelho, root_p=[0, -12.0, -.4], body_r=[-44, 4, -4], head_r=[-10, 6, -8], w=1.0, rw=[7.5, 1.2, -10.5],
                 lw=[-7.5, 1.2, -10.5], rm=[50, 0, 0], lm=[50, 0, 0], fs=.6, abre=48)
    fim = dict(tomba, root_p=[0, -12.6, -.6], body_r=[-52, 5, -5], head_r=[-30, 10, -10], fs=.12, abre=56, fz=-1.0)
    return tr([(0, {}), (.26, tonto, "out"), (.34, tonto), (.80, joelho, "in"), (1.20, tomba, "in"), (1.56, fim, "out"),
               (1.8, fim)], t)


FUNCOES = dict(idle=q_idle, anda=q_anda, observa=q_observa, golpe1=q_golpe1, golpe2=q_golpe2, magia=q_magia,
               solta=q_solta, area=q_area, passo=q_passo, cansada=q_cansada, luto=q_luto, cai=q_cai)


def extra(m, pose, q, t, nome):
    """a chama flutua, lambe e incha; as faíscas giram quando ela cresce."""
    fs = q.get("fs", 1.0)
    ciclo = DURA[nome]
    lingua = 1 + .10 * math.sin(TAU * round(5 * ciclo) * t / ciclo)
    larg = .4 + .6 * fs
    pose["chama"] = {"s": [round(larg, 3), round(fs * lingua, 3), round(larg, 3)],
                     "p": [round(q.get("fx", 0.0), 3), round(.35 * math.sin(TAU * round(ciclo / 1.0 or 1) * t / ciclo), 3),
                           round(q.get("fz", 0.0), 3)]}
    for i in range(3):
        a = TAU * (t * round(ciclo / .8 or 1) / ciclo + i / 3)
        r = .35 * max(0, fs - .8)
        pose[f"faisca{i + 1}"] = {"p": [round(r * math.cos(a), 3), round(r * math.sin(a * 2 + i), 3), 0]}


def pontas(m):
    """pontos que o jogo mede no impacto."""
    return (("mão direita", "rightForearm", m.limbs["right"]["ha"]), ("mão esquerda", "leftForearm", m.limbs["left"]["ha"]),
            ("chama", "chama", m.bones["chama"]["pivot"]))


def montado():
    m = modelo()
    for nome in I.CLIPES:
        I.assar(m, nome, FUNCOES[nome], extra)
    return m


def main():
    m = montado()
    vel, k = I.andar(m)
    I.gravar(m, ("coroa", "haste", "ramo", "fivela", "colar", "fecho", "cinto", "punho"), k)
    print("anda", vel, "blocos/s, fator", k)


if __name__ == "__main__":
    main()
