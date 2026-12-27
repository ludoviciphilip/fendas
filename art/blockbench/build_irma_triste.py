#!/usr/bin/env python3
"""Irmã Triste (fendas:irma_triste): véu longo translúcido (alpha recortado em pontilhado), lírios brancos, vestido
azul acinzentado e a lanterna segura com as duas mãos. 36 px.

fendas:estado -> a ordem de irmas_kit.CLIPES (0 idle ... 11 cai).
Rodar: (ulimit -S -v 3000000; /usr/bin/python3 art/blockbench/build_irma_triste.py)
"""
import math
import sys

sys.dont_write_bytecode = True
import bandidos_kit as K
import irmas_kit as I
from irmas_kit import TAU, D, brilho, liso, mapa, metal, per, rampa, tec

AZUL = rampa("414d58", "62727d", "7c8d95", "98a9ae")
FUNDO = rampa("333c46", "4b5864", "61707a", "7a8990")
CLARO = rampa("75817d", "97a199", "b3bbad", "cbd1bf")
VEU = rampa("728894", "94abb5", "b4c8ce", "dbe8ea")
PELE = rampa("a8969a", "d3c0bb", "efe0d8", "fbf0ea")
CABELO = rampa("13111a", "211e29", "312d3c", "454052")
FERRO = rampa("17181b", "2b2d31", "43464b", "666a70")
LIRIO = rampa("9aa486", "cdd2bd", "eeefe2", "ffffff")
FOLHA = rampa("35432f", "4d603f", "687d53", "87a06c")
FOGO = ("c8701a", "f0a430", "ffd460", "fff2c2")
CERA = rampa("8a7a5c", "b7a680", "d8c9a0", "efe4c4")

DURA = {"idle": 4.0, "anda": 1.4, "observa": 4.0, "golpe1": 1.0, "golpe2": 1.2, "magia": 2.0, "solta": .6,
        "area": 1.6, "passo": .6, "cansada": 2.4, "luto": 2.0, "cai": 1.8}
RH, LH = [2.1, 16.6, -5.6], [-2.1, 16.6, -5.6]
DUROS = ("cranio", "peito", "bacia")
MAOS = ("palma", "antebraco", "lant")


# ================================================================ pintores
ROSTO = [
    "hhhhhhhhhhhhhh",
    "hhhhhhsshhhhhh",
    "hhhhsssssshhhh",
    "hhsssssssssshh",
    "hsssbbssbbsssh",
    "hsbbsssssSbbsh",
    "sddddssssddddS",
    "swwkksssskkwwS",
    "swwkksssskkwwS",
    "sccccssssccccS",
    "ssssssSnssssss",
    "sssssllllsssss",
    "ssssssssssssSS",
    "SSSSSSSSSSSSSS",
]
PAL = {"h": "211e29", "s": "efe0d8", "S": "d3c0bb", "b": "4a4350", "d": "55505e", "w": "f6f8f8", "k": "46586a",
       "c": "c9b6ba", "n": "bda7a6", "l": "a87a80"}


def cabelo(f, u, v, W, H):
    if f == "down":
        return CABELO[0]
    if f == "up":
        return CABELO[2]
    k = (u * 3 + v // 5) % 7
    return CABELO[1 if k in (0, 1) else 3 if k == 4 else 2]


def pele(f, u, v, W, H):
    if f == "up":
        return PELE[3]
    if f == "down":
        return PELE[0]
    return PELE[1 if u in (0, W - 1) and W > 2 else 2]


def mao(f, u, v, W, H):
    if f == "north" and W > 3 and u in (W // 3, 2 * W // 3) and v > H // 2:
        return PELE[1]
    return pele(f, u, v, W, H)


def veu(furos=0.0, borda="lrb", seed=0, dentes=None, sombra=0.0):
    """véu: claro, com a sombra do que está por trás pintada no meio (`sombra` = fração da altura onde ela acaba) e
    furos ralos (1 em 4) a partir da fração `furos`, para parecer translúcido sem virar grade."""
    def p(f, u, v, W, H):
        cu = u if f not in ("south", "west") else W - 1 - u
        d = 0
        if dentes:
            d = dentes[(cu // 2 + seed) % len(dentes)]
            if v >= H - d and f not in ("up",):
                return None
        if f in ("up", "down"):
            return VEU[2]
        orla = ("l" in borda and u < 1) or ("r" in borda and u > W - 2) or ("b" in borda and v >= H - d - 1)
        if orla:
            return VEU[3 if (v // 3) % 4 else 2]
        lado = abs(u + .5 - W / 2) / (W / 2)
        if W > 3 and v > H * furos and (u + 2 * (v % 2)) % 4 == 0 and v % 2 == 0:
            return None
        t = 2
        k = (cu + seed) % 7
        if k == 1:
            t = 1
        elif k == 4:
            t = 3
        if sombra and lado < .5 + .05 * ((v // 5) % 2) and v < H * sombra:
            return VEU[0 if k in (1, 2) else 1]
        return VEU[t]
    return p


def vestido(r=AZUL, barra=True, dentes=None, centro=None, seed=0, dobras=(.25, .55, .8)):
    """pano do vestido: dobras fundas, barra escura e, no centro da frente, a faixa clara."""
    def p(f, u, v, W, H):
        cu = u if f not in ("south", "west") else W - 1 - u
        d = 0
        if dentes:
            if f == "down":
                return None
            if f != "up":
                d = dentes[(cu // 2 + seed) % len(dentes)]
                if v >= H - d:
                    return None
        if f in ("up", "down"):
            return r[2 if f == "up" else 0]
        cor_r = r
        if centro and f == "north" and abs(u + .5 - W / 2) < centro * W / 2 + (v * 1.6) // H:
            cor_r = CLARO
        t = 2
        for fu in dobras:
            col = int(fu * W)
            if v > 2:
                if cu == col:
                    t = 1
                elif cu == col + 1:
                    t = 3
        if u in (0, W - 1) and W > 3:
            t = 1
        if barra:
            if H - d - 5 <= v < H - d - 2:
                cor_r = FUNDO if cor_r is AZUL else AZUL
            if v >= H - d - 1:
                return r[0]
        if (cu * 7 + v // 4 * 3 + seed) % 23 == 0:
            t = 1
        return cor_r[t]
    return p


def corpete(f, u, v, W, H):
    """decote quadrado, pala e a faixa clara que desce do peito."""
    if f in ("up", "down"):
        return AZUL[2 if f == "up" else 0]
    cor = AZUL[1 if u in (0, W - 1) else 2]
    if f == "north":
        d = abs(u + .5 - W / 2)
        if v < 4 and d < 3.5:
            return PELE[2 if d < 2.5 else 1]
        if v < 5 and d < 4.5:
            return AZUL[3]
        if v == 8 and d < 6:
            return FUNDO[2]
        if v > 8 and d < 2.5:
            cor = CLARO[2 if d < 1.5 else 1]
    elif u % 4 == 0:
        cor = AZUL[1]
    if v == H - 1:
        cor = FUNDO[0]
    return cor


def manga(seed=0, punho=False):
    base = tec(AZUL, dobras=((.45, 0, 1),), seed=seed)

    def p(f, u, v, W, H):
        if punho and f not in ("up", "down"):
            if v >= H - 3:
                return CLARO[3 if v == H - 3 else 2 if v < H - 1 else 0]
        return base(f, u, v, W, H)
    return p


# ================================================================ modelo
def modelo():
    m = I.Irma("irma_triste")
    m.duras, m.passada, m.apoio = DURA, 8.0, .65
    m.props = ("lanterna",)
    m.skeleton((1.8, 14, 0), (1.9, 8, -.3), (2.0, 1.8, 0), (0, 26.0, 0), (4.6, 23.2, 0), (5.9, 18.4, -1.2),
               (2.1, 16.6, -5.6))
    m.bone("quadril", "root", (0, 14, 0))

    for side, s, n in (("right", 1, "d"), ("left", -1, "e")):
        m.L(side + "Foot", f"sapato_{n}", s, .9, 3.0, 0, 1.4, -2.4, 1.2, liso(FUNDO, 1))
        m.L(side + "Shin", f"canela_{n}", s, 1.1, 2.7, 1.2, 8.4, -.9, .9, tec(FUNDO))
        m.L(side + "Leg", f"coxa_{n}", s, .8, 2.9, 7.6, 14.0, -1.1, 1.1, tec(FUNDO))
        arm, fore = side + "Arm", side + "Forearm"
        m.barra(arm, f"ombro_{n}", (s * 3.9, 24.3, 0), (s * 5.2, 21.6, -.3), 2.9, 3.3, manga(1))
        m.barra(arm, f"manga_{n}", (s * 5.0, 22.4, -.2), (s * 5.9, 18.4, -1.2), 2.6, 2.9, manga(3))
        m.barra(fore, f"antebraco_{n}", (s * 5.9, 18.8, -1.1), (s * 3.6, 17.2, -4.2), 2.7, 2.7, manga(5))
        m.barra(fore, f"punho_{n}", (s * 4.1, 17.55, -3.5), (s * 2.9, 16.75, -5.1), 3.1, 3.1, manga(2, True), ext=.15)
        hand = side + "Hand"
        m.bone(hand, fore, (s * 2.7, 16.6, -5.2))
        m.L(hand, f"palma_{n}", s, .35, 2.9, 15.0, 17.4, -6.9, -4.9, mao, rot=(0, -12, 8), piv=(1.6, 16.2, -5.9))
        m.L(hand, f"polegar_{n}", s, .2, 1.0, 16.9, 18.0, -6.4, -5.2, pele)

    # ---------------- tronco
    m.B("body", "bacia", -2.8, 2.8, 13.4, 17.4, -1.7, 1.7, tec(FUNDO))
    m.B("body", "cintura", -2.9, 2.9, 16.6, 19.2, -1.85, 1.85, tec(FUNDO, trim=CLARO, topo=1))
    m.B("body", "peito", -3.4, 3.4, 18.8, 24.4, -2.2, 2.0, corpete)
    m.B("body", "ombros", -4.5, 4.5, 22.8, 25.0, -1.9, 1.9, tec(AZUL))
    m.B("body", "pescoco", -1.6, 1.6, 24.4, 27.4, -1.2, 1.2, liso(PELE, 2))

    # ---------------- saia: reta por baixo, sobressaia rasgada até a canela
    m.B("quadril", "saia_miolo", -2.4, 2.4, 9.0, 17.6, -1.7, 1.7, tec(FUNDO))
    TOPO, RT, RB = 18.0, (2.7, 1.9), (5.4, 4.3)
    ossos = {0: ("aba_f", "frente", 0), -48: ("aba_fd", "frente", -1), 48: ("aba_fe", "frente", 1),
             -96: ("aba_ld", "lado", 1), 96: ("aba_le", "lado", -1), 180: ("aba_t", "tras", 0),
             -140: ("aba_td", "tras", 0), 140: ("aba_te", "tras", 0)}
    for az, (nome, tipo, lado) in ossos.items():
        a = math.radians(az)
        m.pano_osso(nome, (-RT[0] * math.sin(a), TOPO, -RT[1] * math.cos(a)), tipo, lado)
        larg = 5.0 if az == 0 else 4.6 if abs(az) != 96 else 4.4
        m.painel(nome, "saia_" + nome[4:], az, RT, RB, TOPO, .15, larg,
                 vestido(centro=.75 if az == 0 else None, seed=abs(az) // 40 + (az > 0)))
    for az, nome, larg in ((-56, "aba_fd", 4.4), (56, "aba_fe", 4.4), (-108, "aba_ld", 4.4), (108, "aba_le", 4.4),
                           (-148, "aba_td", 4.2), (148, "aba_te", 4.2), (180, "aba_t", 4.0)):
        m.painel(nome, "sobre_" + nome[4:], az, (3.05, 2.25), (5.8, 4.8), 18.6, 6.2 if abs(az) < 120 else 7.0, larg,
                 vestido(AZUL, dentes=(0, 1, 0, 2, 1), seed=abs(az) // 30 + (az > 0), dobras=(.3, .7)))

    # ---------------- cabeça
    m.B("head", "cranio", -3.45, 3.45, 26.8, 33.8, -3.4, 2.9, per(cabelo, north=mapa(ROSTO, PAL, pele), down=pele))
    m.B("head", "nariz", -.45, .45, 29.0, 29.9, -3.65, -3.35, liso(PELE, 1))
    m.B("head", "cabelo_topo", -3.65, 3.65, 33.3, 34.5, -3.6, 3.1, cabelo)
    for s, n in ((1, "d"), (-1, "e")):
        m.L("head", f"mecha_{n}", s, 3.35, 4.25, 27.4, 33.6, -3.8, -2.0, cabelo)
        m.L("head", f"tranca_{n}", s, 3.0, 4.1, 25.0, 27.8, -3.3, -2.0, cabelo)
        m.L("head", f"tranca_ponta_{n}", s, 3.15, 3.95, 23.8, 25.2, -3.15, -2.15, cabelo)

    # ---------------- véu: capuz, caimento de trás em três trechos e duas asas
    m.B("head", "veu_topo", -4.8, 4.8, 34.1, 36.0, -3.5, 3.9, veu(2, "l r"))
    m.B("head", "veu_testa", -4.9, 4.9, 33.6, 34.8, -4.15, -3.4, veu(2, "b"))
    for s, n in ((1, "d"), (-1, "e")):
        m.L("head", f"veu_tempora_{n}", s, 4.25, 5.2, 29.0, 34.7, -2.6, 3.6, veu(2, "lr"))
    m.pano_osso("veu1", (0, 34.6, 3.4), "veu", pai="head")
    m.box("veu1", "veu_costas1", (-5.2, 23.6, 3.1), (5.2, 34.9, 3.7), veu(.8, "lr", sombra=1.0), (-5, 0, 0), (0, 34.9, 3.4))
    m.pano_osso("veu2", (0, 23.8, 4.4), "veu", pai="veu1")
    m.box("veu2", "veu_costas2", (-6.4, 11.6, 4.1), (6.4, 24.0, 4.65), veu(.45, "lr", 2, sombra=.55), (-11, 0, 0), (0, 24.0, 4.35))
    m.pano_osso("veu3", (0, 12.0, 6.7), "veu", pai="veu2")
    m.box("veu3", "veu_cauda", (-8.6, -.2, 6.35), (8.6, 12.2, 6.9), veu(.25, "lrb", 4, sombra=.4), (-17, 0, 0), (0, 12.2, 6.65))
    m.pano_osso("veu4", (0, .5, 10.0), "veu", pai="veu3")
    m.B("veu4", "veu_chao", -7.4, 7.4, .1, .55, 9.8, 13.0, veu(2, "blr", 1))
    for s, n, lado in ((1, "d", 1), (-1, "e", -1)):
        o1, o2 = f"asa_{n}", f"asa2_{n}"
        m.pano_osso(o1, (s * 4.2, 33.4, 1.6), "veu", lado, pai="head")
        m.L(o1, f"veu_asa_{n}", s, 3.9, 6.2, 19.0, 33.6, 1.5, 2.0, veu(.6, "r" if s < 0 else "l", 1),
            rot=(0, 0, 6), piv=(4.2, 33.4, 1.75))
        m.pano_osso(o2, (s * 5.8, 19.4, 1.9), "veu", lado, pai=o1)
        m.L(o2, f"veu_asa_baixa_{n}", s, 4.8, 8.4, 4.0, 19.8, 1.8, 2.3,
            veu(.3, ("r" if s < 0 else "l") + "b", 3, dentes=(3, 1, 0, 2, 4)), rot=(0, 0, 4), piv=(5.8, 19.6, 2.05))

    for s, n in ((1, "d"), (-1, "e")):  # o caimento visto de lado: do capuz às costas, em degraus suaves
        m.L(f"asa_{n}", f"veu_flanco_{n}", s, 4.35, 4.75, 25.0, 33.8, 1.4, 4.4, veu(.7, "b", 2, dentes=(0, 1, 3, 4, 6)))
        m.L(f"asa_{n}", f"veu_flanco_baixo_{n}", s, 4.4, 4.8, 19.4, 27.0, 2.4, 5.0, veu(.4, "lb", 5, dentes=(0, 2, 3, 5)))

    for s, n in ((1, "d"), (-1, "e")):  # as bordas do caimento dobram para trás: volume visto de lado
        m.L("veu2", f"veu_dobra_{n}", s, 5.9, 6.4, 12.4, 23.0, 2.6, 5.6, veu(.5, "lb", 1, dentes=(0, 2, 3, 5, 6)),
            rot=(-11, 0, 0), piv=(5.9, 24.0, 4.35))
        m.L("veu3", f"veu_dobra_baixa_{n}", s, 7.9, 8.4, .2, 9.6, 5.0, 8.0, veu(.3, "lb", 2, dentes=(0, 1, 3, 4)),
            rot=(-17, 0, 0), piv=(7.9, 12.2, 6.65))

    # ---------------- lírios no véu
    def lirio(nome, x, y, z, eixo, t=1.0, giro=0):
        """seis pétalas em estrela num plano virado para `eixo` ('z' frente/trás, 'x' lados)."""
        for i, ang in enumerate((0, 60, 120)):
            meio = .36 * t
            comp = 1.8 * t
            if eixo == "z":
                m.box("head", f"{nome}_p{i}", (x - meio, y - comp, z - .2), (x + meio, y + comp, z + .2),
                      petala, (0, 0, ang + giro), (x, y, z))
            else:
                m.box("head", f"{nome}_p{i}", (x - .2, y - comp, z - meio), (x + .2, y + comp, z + meio),
                      petala, (ang + giro, 0, 0), (x, y, z))
        d = (.34, .34, .34)
        m.cbox("head", f"{nome}_miolo", (x + (math.copysign(.25, x) if eixo == "x" else 0), y,
                                         z + (math.copysign(.25, z) if eixo == "z" else 0)), (.6, .6, .6),
               liso(rampa("5f6e3a", "7f9150", "a8ba70", "d0dc98"), 2))

    def petala(f, u, v, W, H):
        if f == "down":
            return LIRIO[1]
        meio = abs(v + .5 - H / 2) / (H / 2)
        if (v in (0, H - 1)) and u == 0:
            return None
        return LIRIO[0 if meio < .2 else 1 if meio < .35 else 3 if meio < .85 else 2]

    for s, n in ((1, "d"), (-1, "e")):
        lirio(f"lirio_a_{n}", s * 5.0, 33.2, -3.3, "z", 1.15 if s > 0 else 1.0, 15 * s)
        lirio(f"lirio_b_{n}", s * 5.45, 33.9, .4, "x", 1.1, 20)
        lirio(f"lirio_c_{n}", s * 2.8, 33.6, 4.45, "z", 1.1, 35 * s)
        for k, (x, y, z, r) in enumerate(((4.9, 31.3, -3.2, 35), (5.25, 31.7, 1.2, -30), (4.4, 32.0, 4.1, 60),
                                          (1.0, 33.2, 4.0, -75))):
            m.L("head", f"folha{k}_{n}", s, x - .35, x + .35, y - 1.2, y + 1.2, z - .3, z + .3, liso(FOLHA, 2),
                rot=(0, 0, r), piv=(x, y, z))

    # ---------------- lanterna (solta no mundo, segue as mãos)
    m.bone("lanterna", "root", (0, 16.2, -6.0))
    ferro = metal(FERRO)

    def la(nome, x0, x1, y0, y1, z0, z1, tinta, rot=None):
        m.B("lanterna", "lant_" + nome, x0, x1, 16.2 + y0, 16.2 + y1, -6.0 + z0, -6.0 + z1, tinta, rot)
    la("argola", -1.0, 1.0, -.1, .55, -.3, .3, ferro)
    la("argola_d", .45, 1.0, -1.8, 0, -.3, .3, ferro)
    la("argola_e", -1.0, -.45, -1.8, 0, -.3, .3, ferro)
    la("pino", -.55, .55, -2.3, -1.6, -.55, .55, ferro)
    la("tampa_alta", -1.25, 1.25, -2.9, -2.1, -1.25, 1.25, ferro)
    la("tampa", -2.0, 2.0, -3.6, -2.8, -2.0, 2.0, ferro)
    for sx, sz, n in ((1, 1, "a"), (-1, 1, "b"), (1, -1, "c"), (-1, -1, "d")):
        la("haste_" + n, sx * 1.55 - .28, sx * 1.55 + .28, -7.5, -3.5, sz * 1.55 - .28, sz * 1.55 + .28, ferro)
    la("base", -2.0, 2.0, -8.3, -7.4, -2.0, 2.0, ferro)
    la("pe", -1.5, 1.5, -8.7, -8.2, -1.5, 1.5, ferro)
    la("vela", -.75, .75, -7.5, -6.0, -.75, .75, liso(CERA, 2))
    m.bone("chama", "lanterna", (0, 10.2, -6.0))
    m.B("chama", "lant_chama", -.55, .55, 10.2, 11.6, -6.55, -5.45, brilho(*FOGO, seed=1))
    m.B("chama", "lant_chama_alta", -.3, .3, 11.4, 12.4, -6.3, -5.7, brilho(*FOGO, seed=3))
    return m


# ================================================================ clipes
BASE = I.guarda(RH, LH, head_r=[-4, 0, -3], rp=[1, -.5, .3], lp=[-1, -.5, .3], sopro=1.0, fs=1.0,
                lx=0.0, lz=0.0, no_chao=0.0, um=0.0)


def tr(keys, t):
    return K.track(BASE, keys, t)


def maos(x, y, z, sep=2.1):
    return dict(rh=[x + sep, y, z], lh=[x - sep, y, z])


def q_idle(t):
    k = TAU * t / DURA["idle"]
    r = math.sin(k)
    r2 = math.sin(k - 1.0) + math.sin(1.0)
    return dict(BASE, body_r=[-.6 * r, 0, 0], body_p=[0, .1 * r, 0], head_r=[-4 - 1.2 * r2, 2 * r, -3 - 1.5 * r2],
                lx=3.0 * math.sin(k * 2), lz=1.5 * r, fs=1.0 + .1 * math.sin(k * 6) + .05 * math.sin(k * 11), **maos(0, 16.6 + .15 * r2, -5.6))


def q_anda(t):
    u = t / DURA["anda"]
    k = TAU * u
    zr, yr, pr = K.gait(u, 8.0, 1.0, .65)
    zl, yl, pl = K.gait(u + .5, 8.0, 1.0, .65)
    b = math.sin(2 * k)
    return dict(BASE, root_p=[.15 * math.sin(k), -.35 + .2 * b, 0], body_r=[-4 - .6 * b, 2.5 * math.sin(k), .8 * math.sin(k)],
                head_r=[-6, -2 * math.sin(k), -4], rf=[0, yr, zr], lf=[0, yl, zl], rfp=pr, lfp=pl, lx=-7 + 5 * b,
                lz=3 * math.sin(k), vento=5 + 2 * b, sopro=.6, **maos(0, 16.5 + .25 * b, -5.7))


def q_observa(t):
    k = TAU * t / DURA["observa"]
    r = math.sin(k)
    return dict(BASE, body_r=[-2, 3 * r, 0], body_p=[0, .1 * math.sin(2 * k), 0],
                head_r=[-10 - 3 * math.sin(2 * k), 14 * r, -9 - 6 * math.sin(k + 1.2)], lx=2 * math.sin(2 * k),
                lz=4 * r, fs=.9 + .08 * math.sin(k * 7), **maos(.2 * r, 15.6 + .12 * math.sin(2 * k), -5.0))


def q_golpe1(t):
    """balança a lanterna: recolhe para a direita e para trás, e o arco passa pela frente."""
    junta = dict(body_r=[0, -14, 0], lz=20, lx=-10, **maos(3.0, 17.5, -5.0, 1.5))
    carrega = dict(body_r=[3, -38, -5], head_r=[-4, 30, 0], lz=68, lx=-42, rf=[.3, 0, 1.4], lf=[-.3, 0, -1.2],
                   rh=[9.0, 22.0, -2.0], lh=[3.0, 21.0, -8.0], fs=1.5, abre=3)
    bate = dict(root_p=[0, -1.4, -.8], body_r=[-12, 8, 3], head_r=[2, -8, -3], lx=56, lz=4, rf=[.3, 0, 2.4],
                lf=[-.3, 0, -2.6], fs=1.7, abre=9, vento=5, **maos(0, 21.0, -10.0, 1.2))
    passa = dict(bate, body_r=[-9, 34, 5], head_r=[0, -28, -3], lz=-64, lx=30, rh=[-4.0, 21.5, -8.0],
                 lh=[-8.5, 22.0, -2.0], fs=1.4)
    return tr([(0, {}), (.16, junta, "io"), (.40, carrega, "out"), (.49, carrega), (.60, bate, "in"),
               (.74, passa, "out"), (1.0, {}, "io")], t)


def q_golpe2(t):
    """ergue a lanterna acima da cabeça e desce no chão à frente."""
    junta = dict(body_r=[-6, 0, 0], head_r=[-12, 0, 0], **maos(0, 19.0, -7.0, 1.4))
    alto = dict(root_p=[0, .2, 0], body_r=[11, 0, 0], head_r=[14, 0, 0], lx=152, fs=1.9, abre=5,
                rh=[4.2, 33.0, -8.0], lh=[-4.2, 33.0, -8.0], rp=[1, -.3, -.2], lp=[-1, -.3, -.2], rf=[.4, 0, 1.0],
                lf=[-.4, 0, -1.0])
    topo = dict(alto, body_r=[14, 0, 0], lx=165)
    bate = dict(root_p=[0, -5.5, -1.2], body_r=[-30, 0, 0], head_r=[14, 0, 0], lx=22, fs=2.0, abre=18,
                rh=[1.7, 14.5, -11.5], lh=[-1.7, 14.5, -11.5], rf=[.6, 0, 2.4], lf=[-.6, 0, -3.0], rknee=[.4, 0, -1],
                lknee=[-.4, 0, -1])
    fica = dict(bate, root_p=[0, -5.0, -1.2], lx=8, fs=1.4, abre=8)
    return tr([(0, {}), (.20, junta, "io"), (.52, alto, "out"), (.68, topo), (.80, bate, "in"), (.95, fica, "out"),
               (1.2, {}, "io")], t)


def q_magia(t):
    k = TAU * t / DURA["magia"]
    a, b = math.sin(k), math.cos(k)
    return dict(BASE, body_r=[5 + a, 0, 0], head_r=[6 + 2 * a, 0, -5 * b], lx=14 + 14 * b, lz=20 * a,
                fs=1.8 + .25 * math.sin(3 * k) + .1 * math.sin(7 * k), abre=9 + 4 * math.sin(2 * k), sopro=2.6,
                **maos(1.2 * a, 24.5 + .6 * math.sin(2 * k), -7.6 - .8 * b, 1.5))


def q_solta(t):
    a = q_magia(0)
    puxa = dict(body_r=[9, -8, 0], head_r=[-2, 6, -3], lx=-12, fs=2.2, abre=6, **maos(1.0, 22.0, -7.0, 1.6))
    bate = dict(root_p=[0, -1.2, -1.2], body_r=[-12, 4, 0], head_r=[4, -3, -3], lx=54, fs=1.3, abre=12, vento=7,
                rf=[.3, 0, 2.0], lf=[-.3, 0, -2.2], sopro=.5, **maos(0, 22.5, -11.0, 1.2))
    fica = dict(bate, lx=44, fs=.8, abre=5, vento=2)
    return K.track(a, [(0, {}), (.12, puxa, "out"), (.25, bate, "io"), (.38, fica, "out"), (.6, dict(BASE), "io")], t)


def q_area(t):
    """ergue a lanterna alto e o véu se abre como duas asas."""
    junta = dict(root_p=[0, -2.0, 0], body_r=[-14, 0, 0], head_r=[-16, 0, 0], fs=.6, lx=4, **maos(0, 15.0, -6.0))
    sobe = dict(body_r=[0, 0, 0], head_r=[0, 0, 0], lx=8, fs=1.4, abre=12, um=.6, rh=[7.0, 26.0, -8.0], lh=[-7.0, 23.0, -7.0])
    # a lanterna nunca sai da mão: sobe na direita, ao lado da cabeça, e a esquerda se abre
    alto = dict(root_p=[0, .4, 0], body_r=[9, 0, 0], head_r=[18, 0, 6], lx=0, lz=0, fs=2.4, abre=34, um=1.0, sopro=0,
                rh=[10.6, 32.6, -3.0], lh=[-12.0, 27.0, -3.0], rp=[1, -.5, .2], lp=[-1, -.5, .2], lm=[30, 0, -20])
    topo = dict(alto, body_r=[11, 0, 0], fs=3.0, abre=55)
    fica = dict(alto, fs=2.0, abre=40)
    return tr([(0, {}), (.26, junta, "io"), (.58, sobe, "io"), (.90, alto, "out"), (1.10, topo, "in"),
               (1.34, fica, "out"), (1.6, {}, "io")], t)


def q_passo(t):
    junta = dict(root_p=[0, -1.8, -.4], body_r=[-9, 0, 0], head_r=[-8, 0, -3], lx=6, **maos(0, 16.0, -5.0))
    voa = dict(root_p=[0, 1.4, 1.0], body_r=[-15, 0, 0], head_r=[4, 0, -3], lx=-32, rf=[0, 2.4, 3.0],
               lf=[0, 1.8, -2.0], rfp=-24, lfp=10, vento=26, abre=10, sopro=0, **maos(0, 18.0, -8.2))
    cai = dict(junta, root_p=[0, -2.0, .2], lx=26, vento=-8, abre=8, rf=[.3, 0, 1.2], lf=[-.3, 0, -1.0])
    return tr([(0, {}), (.10, junta, "out"), (.25, voa, "out"), (.42, cai, "in"), (.6, {}, "io")], t)


def q_cansada(t):
    k = TAU * t / DURA["cansada"]
    a, b = math.sin(k), math.sin(2 * k + .6)
    return dict(BASE, root_p=[.6 * a, -3.6 - .5 * b, 0], body_r=[-17 - 4 * b, 2 * a, -3 * a],
                head_r=[-17 - 4 * b, 4 * a, -14 - 3 * a], lx=4 * a, lz=6 * a, fs=.55 + .15 * math.sin(7 * k) * math.sin(2 * k),
                rf=[.7, 0, .8], lf=[-.7, 0, -1.0], rknee=[.4, 0, -1], lknee=[-.4, 0, -1], abre=6 + 3 * b, sopro=1.6,
                **maos(.8 * a, 10.5 + .5 * b, -7.2))


def q_luto(t):
    """o mais forte das três: deixa a lanterna no chão, cai de joelhos, cobre o rosto e soluça; o véu a envolve."""
    k = TAU * t
    soluco = math.sin(5.5 * k)
    choque = dict(root_p=[0, .2, 1.0], body_r=[14, 0, 0], head_r=[24, 0, -8], fs=2.8, abre=14, lx=-8,
                  **maos(0, 22.0, -7.0))
    pousa = dict(root_p=[0, -7.5, 0], body_r=[-30, 0, 0], head_r=[-12, 0, 0], fs=1.2, abre=7, no_chao=1.0,
                 rf=[.6, 0, 3.6], lf=[-.6, 0, 3.0], rfp=-50, lfp=-50, rknee=[.1, -.2, -1], lknee=[-.1, -.2, -1],
                 **maos(0, 12.0, -10.0))
    cobre = dict(pousa, root_p=[0, -8.0, 0], body_r=[-17, 0, 0], head_r=[-14, 0, 6], rh=[2.0, 29.6, -6.8],
                 lh=[-2.0, 29.6, -6.8], rp=[1, -1, .1], lp=[-1, -1, .1], rm=[60, 0, -10], lm=[60, 0, 10], fs=.25,
                 abre=5, sopro=0)
    q = tr([(0, {}), (.20, choque, "out"), (.54, pousa, "in"), (.78, cobre, "io"), (1.42, cobre),
            (1.72, pousa, "io"), (2.0, {}, "io")], t)
    peso = max(0.0, min(1.0, (t - .72) / .12)) * max(0.0, min(1.0, (1.46 - t) / .12))
    q["body_r"] = [q["body_r"][0] - 4.5 * soluco * peso, q["body_r"][1], q["body_r"][2]]
    q["head_r"] = [q["head_r"][0] - 3.0 * soluco * peso, q["head_r"][1] + 5 * math.sin(2.2 * k) * peso, q["head_r"][2]]
    return q


def q_cai(t):
    tonto = dict(root_p=[0, .2, 1.0], body_r=[12, -8, 4], head_r=[20, 0, 10], fs=2.6, abre=10, lx=-8,
                 **maos(.6, 21.0, -8.5))
    joelho = dict(root_p=[0, -8.0, 0], body_r=[-14, 2, -2], head_r=[-16, 0, -10], rf=[.6, 0, 3.8], lf=[-.6, 0, 3.2],
                  rfp=-55, lfp=-55, rknee=[.1, -.2, -1], lknee=[-.1, -.2, -1], fs=1.0, abre=8, no_chao=1.0, sopro=0,
                  **maos(0, 13.0, -9.0))
    fim = dict(joelho, root_p=[0, -9.2, -.4], body_r=[-46, 3, -3], head_r=[-30, 6, -14], fs=.18, abre=12, w=1.0,
               rw=[3.4, 1.4, -11.5], lw=[-4.4, 1.4, -11.0], rm=[40, 0, 0], lm=[40, 0, 0])
    return tr([(0, {}), (.24, tonto, "out"), (.36, tonto), (.82, joelho, "in"), (1.50, fim, "io"), (1.8, fim)], t)


FUNCOES = dict(idle=q_idle, anda=q_anda, observa=q_observa, golpe1=q_golpe1, golpe2=q_golpe2, magia=q_magia,
               solta=q_solta, area=q_area, passo=q_passo, cansada=q_cansada, luto=q_luto, cai=q_cai)


def lanterna(m, pose, q, t, nome):
    """a lanterna pende das mãos (ou fica no chão à frente) e a chama respira."""
    a, b = I.mao_mundo(m, pose, "right"), I.mao_mundo(m, pose, "left")
    R = D.euler((q.get("lx", 0.0), 0, q.get("lz", 0.0)))
    um = q.get("um", 0.0)  # 1 = pendurada só na mão direita
    meio = [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2, (a[2] + b[2]) / 2]
    alvo = K.lerp(meio, a, um)
    alvo = [alvo[0], alvo[1] - .1, alvo[2] - .2]
    solta = q.get("no_chao", 0.0)
    if solta > 0:
        alvo = K.lerp(alvo, [0.0, 8.8, -12.0 if nome == "cai" else -13.0], solta)
        R = D.euler((q.get("lx", 0.0) * (1 - solta), 0, q.get("lz", 0.0) * (1 - solta)))
    # nenhum canto da lanterna entra no chão
    fundo = min(alvo[1] + sum(R[1][k] * v[k] for k in range(3))
                for v in [(x, y, z) for x in (-2, 2) for y in (-8.75, .55) for z in (-2, 2)])
    if fundo < .02:
        alvo = [alvo[0], alvo[1] + .02 - fundo, alvo[2]]
    K.place(m, pose, {}, "lanterna", R, alvo)
    fs = q.get("fs", 1.0)
    ciclo = DURA[nome]
    lingua = 1 + .12 * math.sin(TAU * round(6 * ciclo) * t / ciclo)
    pose["chama"] = {"s": [round(.5 + .5 * min(fs, 1.8), 3), round(min(fs, 1.55) * lingua, 3), round(.5 + .5 * min(fs, 1.8), 3)]}


def pontas(m):
    return (("mãos", "rightForearm", m.limbs["right"]["ha"]), ("lanterna", "lanterna", [0, 10.2, -6.0]))


def montado():
    m = modelo()
    for nome in I.CLIPES:
        I.assar(m, nome, FUNCOES[nome], lanterna)
    return m


def main():
    m = montado()
    vel, k = I.andar(m)
    I.gravar(m, ("lant_",), k)
    print("anda", vel, "blocos/s, fator", k)


if __name__ == "__main__":
    main()
