#!/usr/bin/env python3
"""Irmã Triste (fendas:irma_triste): véu longo translúcido (ossos "veu*" com entity_alphablend), lírios brancos, vestido
azul acinzentado e a lanterna segura com as duas mãos. 36 px.

fendas:estado -> a ordem de irmas_kit.CLIPES (0 idle ... 11 cai).
Rodar: (ulimit -S -v 3000000; /usr/bin/python3 art/blockbench/build_irma_triste.py)
"""
import json
import math
import sys

from PIL import Image

sys.dont_write_bytecode = True
import bandidos_kit as K
import irmas_kit as I
from irmas_kit import TAU, D, brilho, liso, mapa, metal, per, rampa, tec

AZUL = rampa("414d58", "62727d", "7c8d95", "98a9ae")
FUNDO = rampa("333c46", "4b5864", "61707a", "7a8990")
CLARO = rampa("75817d", "97a199", "b3bbad", "cbd1bf")
VEU = rampa("8099a6", "93aab5", "a6bcc5", "d6e5e8")
# alpha por tom do véu (o material é entity_alphablend): dobra mais densa, orla quase opaca
VEU_ALPHA = {VEU[0]: 140, VEU[1]: 128, VEU[2]: 114, VEU[3]: 150}
PELE = rampa("a8969a", "d3c0bb", "efe0d8", "fbf0ea")
CABELO = rampa("13111a", "211e29", "312d3c", "454052")
FERRO = rampa("17181b", "2b2d31", "43464b", "666a70")
LIRIO = rampa("9cae74", "cfd6b6", "e9ecdc", "fffef4")
FOLHA = rampa("2c3d27", "435a34", "5d7a45", "7f9c5e")
FOGO = ("c8701a", "f0a430", "ffd460", "fff2c2")
CERA = rampa("8a7a5c", "b7a680", "d8c9a0", "efe4c4")

DURA = {"idle": 4.0, "anda": 1.4, "observa": 4.0, "golpe1": 1.0, "golpe2": 1.2, "magia": 2.0, "solta": .6,
        "area": 1.6, "passo": .6, "cansada": 2.4, "luto": 2.0, "cai": 1.8}
RH, LH = [2.1, 16.6, -5.6], [-2.1, 16.6, -5.6]
DUROS = ("cranio", "peito", "bacia")
MAOS = ("palma", "antebraco", "lant")


# ================================================================ pintores
# metade direita (10 colunas) + coluna do meio; a outra metade é o espelho
MEIO_ROSTO = [
    "hhhhhhhhhh h", "hhhhhhhhhh h", "hhhhhhhhhs s", "hhhhhhhsss s", "hhhhhsssss s", "hhhsssssss s",
    "hhhsssssss s", "hhssssssss s", "hhsssbbbbs s", "hhbbbbbsss s", "hhssSSSSSs s", "hhssdddddS s",
    "hhsswkKkws s", "hhsswkkkws s", "hhssSSSSSs s", "hhsscccsss s", "hhssssssss n", "hhsssssSnn n",
    "hhssssssll l", "hhSssssSss s", "hhSSSSSSSS S",
]
ROSTO = [m[:10] + m[11] + m[:10][::-1] for m in MEIO_ROSTO]
PAL = {"h": "211e29", "s": "efe0d8", "S": "d8c6c0", "b": "57505e", "d": "453f4e", "w": "eef1f2", "k": "8296a5",
       "K": "4c5d6e", "c": "d3c0c2", "n": "cdb4ae", "l": "a87a80"}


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


def veu(borda="lrb", seed=0, degrau=None):
    """véu translúcido: tecido liso, dobras largas e orla mais clara (o alpha sai de VEU_ALPHA na gravação)."""
    def p(f, u, v, W, H):
        cu = u if f not in ("south", "west") else W - 1 - u
        d = 0
        if degrau and f not in ("up", "down"):
            d = degrau[(cu // 3 + seed) % len(degrau)]
            if v >= H - d:
                return None
        if f in ("up", "down"):
            return VEU[3] if ("l" in borda and u < 1) or ("r" in borda and u > W - 2) else VEU[2]
        if ("l" in borda and u < 1) or ("r" in borda and u > W - 2) or ("b" in borda and v >= H - d - 1):
            return VEU[3]
        k = (cu + seed * 3 + (v // 14)) % 9
        return VEU[1 if k in (0, 1) else 0 if k == 2 and v > H // 3 else 2]
    return p


def mistura(a, b, k):
    return tuple(round(x + (y - x) * k) for x, y in zip(a, b))


def dobra(r, cu, W, v, seed=0):
    """uma dobra larga de baixo contraste por pano: meia-sombra, fundo e luz vizinha."""
    larg = max(2, W // 4)
    ini = (seed * 3 + 1) % max(1, W - 2 * larg) + (v // 12) % 2
    if ini <= cu < ini + larg:
        return mistura(r[2], r[1], .55)
    if ini + larg <= cu < ini + 2 * larg:
        return mistura(r[2], r[3], .35)
    return r[2]


def vestido(r=AZUL, barra=True, dentes=None, centro=None, seed=0):
    """pano do vestido: dobras largas, barra mais escura e, no centro da frente, a faixa clara."""
    def p(f, u, v, W, H):
        cu = u if f not in ("south", "west") else W - 1 - u
        d = 0
        if dentes:
            if f == "down":
                return None
            if f != "up":
                d = dentes[(cu // 3 + seed) % len(dentes)]
                if v >= H - d:
                    return None
        if f in ("up", "down"):
            return r[2 if f == "up" else 1]
        cor_r = r
        if centro and f == "north" and abs(u + .5 - W / 2) < centro * W / 2 + (v * 1.6) // H:
            cor_r = CLARO
        cor = dobra(cor_r, cu, W, v, seed)
        if barra:
            if H - d - 4 <= v < H - d - 1:
                cor = mistura(cor, CLARO[1] if cor_r is AZUL else AZUL[2], .45)
            if v >= H - d - 1:
                return r[1]
        return cor
    return p


def corpete(f, u, v, W, H):
    """decote redondo com orla discreta e a faixa clara que abre de leve do peito para a cintura."""
    if f in ("up", "down"):
        return AZUL[2 if f == "up" else 0]
    cor = mistura(AZUL[2], AZUL[1], .5) if u in (0, W - 1) else AZUL[2]
    if f == "north":
        d = abs(u + .5 - W / 2)
        fundo = 4.4 * math.sqrt(max(0.0, 1 - (d / 4.6) ** 2))  # curva do decote
        if v + .5 < fundo:
            return PELE[2 if v + 1.7 < fundo else 1]
        if v - .6 < fundo and d < 4.8:
            return mistura(AZUL[2], AZUL[3], .7)
        if v > 6 and d < .8 + (v - 6) * .28:
            cor = mistura(AZUL[2], CLARO[2], .5 if d < 1.2 else .3)
    else:
        cor = dobra(AZUL, u, W, v, 1)
    if v == H - 1:
        cor = FUNDO[1]
    return cor


def manga(seed=0, punho=False):
    def base(f, u, v, W, H):
        if f in ("up", "down"):
            return AZUL[3 if f == "up" else 1]
        return dobra(AZUL, u, W, v, seed)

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
                 vestido(AZUL, dentes=(0, 0, 1, 1, 0), seed=abs(az) // 30 + (az > 0)))

    # ---------------- cabeça
    m.B("head", "cranio", -3.45, 3.45, 26.8, 33.8, -3.4, 2.9, per(cabelo, north=mapa(ROSTO, PAL, pele), down=pele),
        ppu=3)
    m.B("head", "nariz", -.45, .45, 29.0, 29.9, -3.65, -3.35, liso(PELE, 1))
    m.B("head", "cabelo_topo", -3.65, 3.65, 33.3, 34.15, -3.5, 3.1, cabelo)
    m.B("head", "cabelo_costas", -3.3, 3.3, 21.0, 27.4, 1.3, 2.9, cabelo)
    for s, n in ((1, "d"), (-1, "e")):
        m.L("head", f"mecha_{n}", s, 3.35, 4.25, 27.4, 33.6, -3.8, -2.0, cabelo)
        m.L("head", f"tranca_{n}", s, 3.0, 4.1, 25.0, 27.8, -3.3, -2.0, cabelo)
        m.L("head", f"tranca_ponta_{n}", s, 3.15, 3.95, 23.8, 25.2, -3.15, -2.15, cabelo)

    # ---------------- véu: assenta no cabelo (dois degraus arredondados), caimento em trechos e duas asas.
    # Todo osso de véu começa com "veu": o render controller dá a eles o material translúcido (irmas_rp.py).
    m.bone("veu_capuz", "head", (0, 34.4, 0))
    m.B("veu_capuz", "veu_topo", -4.45, 4.45, 33.55, 35.1, -3.8, 3.7, veu("lrb", 1))
    m.B("veu_capuz", "veu_alto", -3.3, 3.3, 35.1, 35.75, -2.3, 3.0, veu("lr", 4))
    for s, n in ((1, "d"), (-1, "e")):
        m.L("veu_capuz", f"veu_tempora_{n}", s, 4.35, 4.85, 28.0, 34.7, -2.9, 3.6, veu("lrb", 2))
        m.L("veu_capuz", f"veu_moldura_{n}", s, 4.15, 5.1, 27.0, 34.3, -3.05, -2.65, veu("lrb", 5))
    m.pano_osso("veu1", (0, 34.6, 3.4), "veu", pai="head")
    m.box("veu1", "veu_costas1", (-5.0, 23.6, 3.1), (5.0, 34.9, 3.7), veu("lr"), (-5, 0, 0), (0, 34.9, 3.4))
    m.pano_osso("veu2", (0, 23.8, 4.4), "veu", pai="veu1")
    m.box("veu2", "veu_costas2", (-6.2, 11.6, 4.1), (6.2, 24.0, 4.65), veu("lr", 2), (-11, 0, 0), (0, 24.0, 4.35))
    m.pano_osso("veu3", (0, 12.0, 6.7), "veu", pai="veu2")
    m.box("veu3", "veu_cauda", (-7.8, -.2, 6.35), (7.8, 12.2, 6.9), veu("lrb", 4), (-17, 0, 0), (0, 12.2, 6.65))
    m.pano_osso("veu4", (0, .5, 10.0), "veu", pai="veu3")
    m.B("veu4", "veu_chao", -7.0, 7.0, .1, .55, 9.8, 13.0, veu("blr", 1))
    for s, n, lado in ((1, "d", 1), (-1, "e", -1)):
        o1, o2 = f"veu_asa_{n}", f"veu_asa2_{n}"
        m.pano_osso(o1, (s * 4.2, 33.4, 1.6), "veu", lado, pai="head")
        m.L(o1, f"veu_asa_{n}", s, 3.9, 6.2, 19.0, 33.6, 1.5, 2.0, veu("r" if s < 0 else "l", 1),
            rot=(0, 0, 6), piv=(4.2, 33.4, 1.75))
        m.pano_osso(o2, (s * 5.8, 19.4, 1.9), "veu", lado, pai=o1)
        m.L(o2, f"veu_asa_baixa_{n}", s, 4.7, 7.9, 4.0, 19.8, 1.8, 2.3,
            veu(("r" if s < 0 else "l") + "b", 3, degrau=(2, 1, 0)), rot=(0, 0, 4), piv=(5.8, 19.6, 2.05))

    for s, n in ((1, "d"), (-1, "e")):
        m.L("veu1", f"veu_lado1_{n}", s, 4.55, 5.05, 23.8, 34.6, .6, 3.3, veu("l" if s > 0 else "r", 2),
            rot=(-5, 0, 0), piv=(4.8, 34.9, 3.4))
        m.L("veu2", f"veu_lado2_{n}", s, 5.75, 6.25, 11.8, 24.0, .9, 4.2, veu("lr", 6),
            rot=(-11, 0, 0), piv=(6.0, 24.0, 4.35))
        m.L("veu3", f"veu_lado3_{n}", s, 7.3, 7.8, .2, 12.2, 3.2, 6.45, veu("lrb", 3),
            rot=(-17, 0, 0), piv=(7.5, 12.2, 6.65))

    # ---------------- lírios: seis pétalas longas e pontudas, curvadas para trás, miolo verde-claro e estames
    def petala(ponta):
        def p(f, u, v, W, H):
            if f not in ("north", "south"):
                return None
            meio = abs(u + .5 - W / 2)
            alto = 1 - (v + .5) / H  # 0 = junto ao miolo
            if ponta and meio > W / 2 * (1 - alto) + .35:
                return None
            if not ponta and meio > W / 2 * (.55 + .5 * alto) + .35:
                return None
            if not ponta and meio < .8 and alto < .75:
                return LIRIO[0]
            borda = meio > (W / 2 * (1 - alto) + .35 if ponta else W / 2 * (.55 + .5 * alto) + .35) - 1.0
            return LIRIO[2 if borda else 3]
        return p

    def osso_cubo(nome, R, c, x, y0, y1, z, tinta, ppu=4):
        """caixa no referencial R com origem em c: larga 2x, de y0 a y1, centrada em z."""
        m.box("head", nome, (c[0] - x, c[1] + y0, c[2] + z - .1), (c[0] + x, c[1] + y1, c[2] + z + .1), tinta,
              tuple(round(a, 2) for a in D.to_euler(R)), tuple(c))
        m.cubes[-1]["ppu"] = ppu

    def rz(a):
        return D.euler((0, 0, a))

    def lirio(nome, c, yaw, incl, gira):
        F = D.mmul(D.euler((0, yaw, 0)), D.euler((incl, 0, 0)))  # a flor olha para -Z de F
        for i in range(6):
            A = D.mmul(F, rz(gira + i * 60))
            sobe = D.mmul(A, D.euler((-18 if i % 2 else -10, 0, 0)))  # sai do miolo abrindo para a frente
            osso_cubo(f"{nome}_p{i}a", sobe, c, .8, .15, 1.75, 0, petala(False))
            junta = [c[k] + D.mv(sobe, [0, 1.65, 0])[k] for k in range(3)]
            volta = D.mmul(A, D.euler((24, 0, 0)))  # e a ponta vira para trás
            osso_cubo(f"{nome}_p{i}b", volta, [round(v, 3) for v in junta], .75, -.1, 1.6, 0, petala(True))
        miolo = [c[k] + D.mv(F, [0, 0, -.2])[k] for k in range(3)]
        m.box("head", f"{nome}_miolo", [v - .4 for v in miolo], [v + .4 for v in miolo],
              liso(rampa("6f8650", "93ab6a", "b9d08c", "dcebb4"), 2))
        for k, ang in enumerate((15, 135, 250)):
            E = D.mmul(D.mmul(F, rz(ang + gira)), D.euler((-62, 0, 0)))

            def estame(f, u, v, W, H):
                return (184, 150, 74) if v < 2 or f == "up" else (176, 196, 128)
            osso_cubo(f"{nome}_estame{k}", E, miolo, .1, .2, 1.3, 0, estame)

    def folha(nome, c, yaw, ang):
        F = D.mmul(D.euler((0, yaw, 0)), D.euler((0, 0, ang)))

        def p(f, u, v, W, H):
            if f not in ("north", "south"):
                return None
            meio = abs(u + .5 - W / 2)
            t = (v + .5) / H
            if meio > W / 2 * min(1.0, 2.4 * t, 2.4 * (1 - t)) + .3:
                return None
            return FOLHA[1 if meio < .8 else 3 if u < W / 2 else 2]
        osso_cubo(nome, F, c, .85, 0, 3.0, 0, p)

    for s, n in ((1, "d"), (-1, "e")):
        yaw = -90 * s  # normal para fora, no lado s
        frente = [s * 5.3, 33.3, -2.9]
        tras = [s * 4.4, 33.6, 4.2]
        lirio(f"lirio_a_{n}", frente, yaw + 64 * s, -8, 8 * s)
        lirio(f"lirio_b_{n}", tras, yaw - 62 * s, -8, 32 * s)
        folha(f"folha0_{n}", [s * 5.35, 32.8, -3.0], yaw + 66 * s, 172 * s)
        folha(f"folha4_{n}", [s * 5.4, 33.0, -2.4], yaw + 40 * s, 128 * s)
        folha(f"folha1_{n}", [s * 5.05, 32.9, .4], yaw, 125 * s)
        folha(f"folha2_{n}", [s * 5.05, 33.0, 1.0], yaw, -118 * s)
        folha(f"folha3_{n}", [s * 4.4, 32.9, 3.6], yaw - 50 * s, -160 * s)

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


def translucido(m):
    """grava o alpha (100 a 150) nos pixels dos ossos "veu*", no PNG e na textura embutida no .bbmodel."""
    arq = K.HERE / f"{m.stem}.bbmodel"
    doc = json.loads(arq.read_text())
    png = K.HERE / "textures" / f"{m.stem}.png"
    tex = Image.open(png).convert("RGBA")
    nomes = {c["name"] for c in m.cubes if c["bone"].startswith("veu")}
    px = tex.load()
    for e in doc["elements"]:
        if e["name"] not in nomes:
            continue
        for face in e["faces"].values():
            x0, y0, x1, y1 = (int(v) for v in face["uv"])
            for x in range(x0, x1):
                for y in range(y0, y1):
                    cr = px[x, y]
                    if cr[3]:
                        px[x, y] = cr[:3] + (VEU_ALPHA[cr[:3]],)
    tex.save(png)
    doc["textures"][0]["source"] = D.data_url(tex)
    arq.write_text(json.dumps(doc, indent=1))


def main():
    m = montado()
    vel, k = I.andar(m)
    I.gravar(m, ("lant_",), k)
    translucido(m)
    print("anda", vel, "blocos/s, fator", k)


if __name__ == "__main__":
    main()
