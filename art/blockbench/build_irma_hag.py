#!/usr/bin/env python3
"""Irmã Hag (fendas:irma_hag): velhinha sorridente de coque e xale remendado, avental, magra e alta demais, braços
compridos demais e galhos saindo dos ombros. 44 px.

fendas:estado -> a ordem de irmas_kit.CLIPES (0 idle ... 11 cai).
Rodar: (ulimit -S -v 3000000; /usr/bin/python3 art/blockbench/build_irma_hag.py)
"""
import math
import sys

sys.dont_write_bytecode = True
import bandidos_kit as K
import irmas_kit as I
from irmas_kit import TAU, liso, mapa, metal, per, rampa, tec

XALE = rampa("45272a", "66393b", "7d4b4a", "956059")
RETALHO = rampa("7c6c49", "a59167", "c2ae82", "d8c79c")
SOMBRA = rampa("1c100e", "2b1a17", "3a2420", "49302a")
OLIVA = rampa("423c24", "5c5433", "726941", "8b8152")
SAIA = rampa("3c2222", "5a3734", "71473f", "86584c")
MANGA = rampa("2f1d1b", "47302b", "5b3f37", "715045")
AVENTAL = rampa("746648", "9f9069", "bfae85", "d6c79d")
PELE = rampa("805849", "ad806a", "d0a388", "e8c0a4")
CABELO = rampa("625e59", "8b8782", "aca8a1", "cdc9c1")
SAPATO = rampa("1c100b", "331f14", "48301f", "5f432c")
GALHO = rampa("33200f", "4f341d", "6b4a2b", "85623c")
MADEIRA = rampa("5c4320", "87672f", "ac8a43", "c9a95c")

DURA = {"idle": 4.0, "anda": .625, "observa": 2.0, "golpe1": 1.0, "golpe2": 1.2, "magia": 1.6, "solta": .6,
        "area": 1.6, "passo": .6, "cansada": 2.0, "luto": 2.0, "cai": 1.8}
RH, LH = [8.8, 18.6, -.4], [-8.8, 18.6, -.4]
# os alvos das mãos foram escritos para o braço curto; o braço longo os recebe em volta do ombro novo
OMBRO_A, OMBRO, ALONGA = (4.5, 31.4, .3), (4.3, 32.9, -.1), 1.2
DUROS = ("cranio", "peito", "bacia", "corcova")
MAOS = ("palma", "antebraco")


# ================================================================ pintores
ROSTO = [
    "HHHHHHHHHHHHHHHHH",
    "HhHHHHhHHHHHhHHHH",
    "HHHhHHHHHhHHHHhHH",
    "HHHHHsssssssHHHHH",
    "HHHsssssssssssHHH",
    "HHsssssssssssssHH",
    "HsSSSSsssssSSSSsH",
    "HssssssssssssssSH",
    "HsSSSSsssssSSSSsH",
    "HssssssssssssssSH",
    "sbbbbbsssssbbbbbs",
    "soWkgosssssogkWos",
    "soWkkosssssokkWos",
    "ssooosssssssoooss",
    "sSssSssssssssSSSs",
    "sssSssssssssssSss",
    "SssSSssssssssSSsS",
    "ssmsSSsssssSSsmss",
    "ssmmmmSSSSSmmmmss",
    "sssmtttmmmtttmsss",
    "ssssmmmmmmmmmssss",
    "Sssssllllllllssss",
    "SSsssssssssssssSS",
    "SSSssssSSSssssSSS",
    "SSSSsssssssssSSSS",
]
PAL = {"H": "aca8a1", "h": "cdc9c1", "s": "d0a388", "S": "ad806a", "b": "8b8782", "e": "7d4f40", "w": "f2ead8",
       "k": "2a100c", "m": "4a1a14", "t": "eadcb6", "l": "c07c68", "o": "8a5a58", "W": "f2ead8", "g": "ffd98a"}


def cabelo(f, u, v, W, H):
    if f == "down":
        return CABELO[0]
    k = (u + v // 7) % 6
    if f == "up":
        k = (u + v // 8) % 6
    return CABELO[1 if k == 0 else 3 if k == 3 and (v // 3) % 2 == 0 else 2]


def pele(f, u, v, W, H):
    if f == "up":
        return PELE[3]
    if f == "down":
        return PELE[0]
    return PELE[1 if u in (0, W - 1) and W > 2 else 2]


def manchado(r, outra, seed=0, lim=.55, dentes=None, costura=False):
    """pano velho: 4 tons em manchas grandes, subindo para `outra` da fração `lim` para baixo."""
    sobe = (0, 3, 1, 5, 2, 4, 1, 6, 2, 3)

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
        if f == "up":
            return r[3]
        if f == "down":
            return r[0]
        cor = r
        if v > H * lim - sobe[(cu // 2 + seed) % len(sobe)] + 3:
            cor = outra
        t = 2
        k = ((cu // 3) * 5 + (v // 4) * 3 + seed) % 11
        if k in (0, 7):
            t = 1
        elif k == 4:
            t = 3
        if W > 3 and u in (0, W - 1):
            t = 1
        if v >= H - d - 1:
            t = 0
        return cor[t]
    return p


def retalho(base, pontos):
    """remendos quadrados com pontos de costura: (face, fu, fv, w, h, rampa)."""
    def p(f, u, v, W, H):
        c = base(f, u, v, W, H)
        if c is None:
            return None
        for face, fu, fv, w, h, r in pontos:
            if f != face:
                continue
            x, y = u - int(fu * W), v - int(fv * H)
            if 0 <= x < w and 0 <= y < h:
                return r[1 if x in (0, w - 1) or y in (0, h - 1) else 2 if (x + y) % 5 else 3]
            if ((x in (-1, w) and 0 <= y < h and y % 2 == 1) or (y in (-1, h) and 0 <= x < w and x % 2 == 1)):
                return XALE[0]
        return c
    return p


def mistura(a, b, k):
    return tuple(round(x + (y - x) * k) for x, y in zip(a, b))


def dentro(pontos, x, y):
    r = False
    for (ax, ay), (bx, by) in zip(pontos, pontos[1:] + pontos[:1]):
        if (ay > y) != (by > y) and x < ax + (bx - ax) * (y - ay) / (by - ay):
            r = not r
    return r


def xale(seed=0, pontos=(), dentes=(0, 2, 1, 3, 0, 1, 2, 0)):
    """pano do xale com manchas suaves e remendos irregulares: pontos = (face, rampa, polígono em frações da face).
    Sem moldura: só sombra na borda de baixo do remendo e dois ou três pontos de linha soltos."""
    base = manchado(XALE, XALE, seed, 2, dentes)

    def p(f, u, v, W, H):
        c = base(f, u, v, W, H)
        if c is None:
            return None
        if c in XALE[1:]:  # manchas largas e de pouco contraste no lugar dos quadrados
            n = math.sin(u * .55 + seed * 1.7) + math.sin(v * .41 + u * .23 + seed) + math.sin((u - v) * .31 + seed * 2.9)
            c = mistura(XALE[2], XALE[1], .55) if n < -1.0 else mistura(XALE[2], XALE[3], .4) if n > 1.3 else XALE[2]
            if W > 3 and u in (0, W - 1):
                c = XALE[1]
        for k, (face, r, poli) in enumerate(pontos):
            if face != f:
                continue
            def cai(a, b):
                return dentro(poli, (a + .5) / W, (b + .5) / H)
            if cai(u, v):
                if not cai(u, v + 1):
                    return r[0]
                if not cai(u + 1, v):
                    return r[1]
                return r[3] if not cai(u, v - 1) else r[2]
            if (u * 2 + v + k) % 5 == 0 and (cai(u - 1, v) or cai(u, v + 1)):
                return XALE[0]
        return c
    return p


def caimento(base, s, alto, baixo):
    """recorta o xale em triângulo caído: alto(t) e baixo(t) = fração da altura aberta em cima e embaixo, com
    t = 0 no meio do corpo e 1 na ponta de fora. s = lado (+1 direita, -1 esquerda, 0 = peça inteira)."""
    def p(f, u, v, W, H):
        if f not in ("north", "south"):
            return None
        fr = (u + .5) / W
        if s:
            t = fr if (s > 0) != (f == "north") else 1 - fr
        else:
            t = abs(2 * fr - 1)
        topo, fundo = alto(t) * H, H - baixo(t) * H
        if v + .5 < topo or v + .5 > fundo:
            return None
        col = base(f, u, v, W, H)
        if col is not None and v + 1.5 > fundo:
            return XALE[1]
        if col is not None and v - .5 < topo:
            return XALE[3]
        return col
    return p


def gola(f, u, v, W, H):
    """gola larga dobrada: a volta de cima clara, a dobra escura."""
    if f == "up":
        return XALE[3]
    if f == "down":
        return XALE[1]
    if v <= 2:
        return XALE[3]
    if v >= H - 1:
        return XALE[0]
    return XALE[0 if v == H - 2 else 2]


def manga(seed=0, oliva=False):
    return manchado(MANGA, OLIVA if oliva else MANGA, seed, .6 if oliva else 2)


def mao(f, u, v, W, H):
    if f == "down":
        return PELE[0]
    if f == "up":
        return PELE[3]
    return PELE[1 if u in (0, W - 1) and W > 2 else 2]


def galho(f, u, v, W, H):
    if f == "up":
        return GALHO[3]
    if f == "down":
        return GALHO[0]
    return GALHO[1 if u == 0 or (v // 3 + u) % 5 == 0 else 3 if u == W - 1 and W > 2 else 2]


# ================================================================ modelo
def modelo():
    m = I.Irma("irma_hag")
    m.duras, m.passada, m.apoio = DURA, 9.5, .56
    m.props = ()
    m.skeleton((1.9, 18.5, 0), (2.3, 10.3, -.35), (2.5, 1.9, 0), (0, 35.6, -3.0), OMBRO, (6.9, 25.2, .5),
               (9.25, 17.5, -.8))
    m.bone("quadril", "root", (0, 18.5, 0))

    for side, s, n in (("right", 1, "d"), ("left", -1, "e")):
        m.L(side + "Foot", f"sapato_{n}", s, 1.55, 3.95, 0, 1.5, -3.4, 1.5, manchado(SAPATO, SAPATO, 1, 2))
        m.L(side + "Foot", f"sapato_peito_{n}", s, 1.7, 3.75, 1.4, 2.5, -1.6, 1.3, liso(SAPATO, 3))
        m.L(side + "Foot", f"sola_{n}", s, 1.4, 4.1, 0, .55, -3.55, 1.65, liso(SAPATO, 0))
        m.L(side + "Shin", f"canela_{n}", s, 1.85, 3.15, 2.2, 11.0, -.65, .65, manchado(PELE, PELE, 3, 2))
        m.L(side + "Leg", f"coxa_{n}", s, 1.15, 2.9, 10.1, 18.9, -.9, .9, tec(SAIA))

        arm, fore, hand = side + "Arm", side + "Forearm", side + "Hand"
        m.barra(arm, f"braco_{n}", (s * 4.4, 32.9, -.1), (s * 6.95, 25.1, .5), 1.5, 1.6, manga(2))
        m.barra(arm, f"ombro_xale_{n}", (s * 4.4, 33.4, 0), (s * 6.0, 28.4, .3), 2.9, 5.0,
                xale(3, ((("east", OLIVA, [(.1, .2), (.62, .14), (.78, .34), (.5, .46), (.18, .4)]),
                  ) if s > 0 else (("west", RETALHO, [(.12, .08), (.8, .14), (.9, .34), (.55, .5), (.3, .42)]),
                                   ("north", RETALHO, [(.3, .06), (1, .1), (1, .36), (.62, .44), (.4, .28)]))),
                     (1, 3, 5, 7, 8, 6, 4, 2, 0, 1)), ext=.2)
        m.barra(fore, f"antebraco_{n}", (s * 6.85, 25.6, .5), (s * 9.25, 17.6, -.8), 1.35, 1.45, manga(4, True))
        m.barra(arm, f"cotovelo_{n}", (s * 6.65, 26.2, .45), (s * 6.95, 24.7, .5), 1.85, 1.95, manga(6), ext=.1)
        m.bone(hand, fore, (s * 9.25, 17.7, -.8))
        m.barra(hand, f"pulso_{n}", (s * 9.2, 18.0, -.8), (s * 9.45, 17.0, -.9), 1.6, 1.8, mao, ext=.1)
        m.barra(hand, f"palma_{n}", (s * 9.35, 17.6, -.85), (s * 10.0, 14.5, -1.0), 1.25, 2.9, mao, ext=.2)
        # dedos ossudos em dois trechos: descem abertos e dobram para dentro, como garras
        for k, (dz, comp) in enumerate(((-1.2, 3.9), (-.4, 4.5), (.4, 4.3), (1.2, 3.4))):
            base = (s * 9.95, 14.7, -1.0 + dz * .85)
            no = (s * (10.55 + .08 * k), 12.2 + (4.5 - comp) * .4, -1.05 + dz * 1.2)
            ponta = (s * (9.75 + .1 * k), 12.2 + (4.5 - comp) * .4 - comp * .48, -1.45 + dz * 1.25)
            m.barra(hand, f"dedo{k}_{n}", base, no, .62, .55, mao, ext=.1)
            m.barra(hand, f"unha{k}_{n}", no, ponta, .5, .46, mao, ext=.12)
            m.cbox(hand, f"junta{k}_{n}", no, (.8, .7, .72), liso(PELE, 2))
        m.barra(hand, f"polegar_{n}", (s * 9.0, 16.6, -2.1), (s * 8.9, 14.4, -3.0), .75, .75, mao, ext=.15)
        m.barra(hand, f"polegar_ponta_{n}", (s * 8.9, 14.4, -3.0), (s * 9.35, 12.7, -3.1), .6, .6, mao, ext=.1)

    # ---------------- tronco magro e escuro, costas levemente curvas (o de cima vai para a frente)
    m.B("body", "bacia", -2.45, 2.45, 18.0, 23.0, -1.5, 1.5, tec(SOMBRA))
    m.B("body", "cintura", -2.55, 2.55, 22.4, 29.4, -1.55, 1.35,
        tec(MANGA, dobras=((.3, 0, 1), (.7, 0, 1)), manchas=((.55, .45, 4, 5, OLIVA[1]),)))
    m.B("body", "peito", -2.85, 2.85, 28.4, 33.0, -2.3, 1.45, manga(1))
    m.B("body", "corcova", -3.3, 3.3, 31.2, 34.4, -2.1, 2.3, xale(1, (), ()))
    m.B("body", "nuca", -2.4, 2.4, 33.6, 35.0, -2.6, 1.3, xale(2, (), ()))
    m.B("body", "cinto", -2.95, 2.95, 25.2, 26.7, -2.1, 1.85, manchado(AVENTAL, AVENTAL, 2, 2))

    # xale: ombros caídos em triângulo, duas abas que se fecham no broche e a ponta das costas
    for s, n in ((1, "d"), (-1, "e")):
        ped = ((("north", RETALHO, [(.24, .66), (.47, .7), (.53, .83), (.4, .92), (.33, .84), (.2, .83)]),
                ("north", OLIVA, [(.24, .28), (.46, .22), (.6, .31), (.52, .47), (.38, .43), (.27, .48)])) if s > 0 else
               (("north", RETALHO, [(.6, .2), (.93, .33), (.95, .55), (.7, .53), (.56, .66), (.44, .8), (.18, .7),
                                    (.3, .55), (.27, .45), (.46, .4)]),))
        m.L("body", f"xale_frente_{n}", s, .1, 6.7, 25.2, 34.0, -3.2, -2.7,
            caimento(xale(4 + s, ped, (0, 1, 3, 2, 4, 1, 0, 2)), s, lambda t: max(0, t - .18) * .55,
                     lambda t: max(.04, .52 - t * .75) if t < .7 else (t - .7) * .55), ppu=3)
        m.L("body", f"xale_ombro_{n}", s, 1.9, 6.7, 33.0, 33.75, -3.0, 3.1,
            xale(1, (("up", RETALHO, [(.1, .2), (.75, .05), (.9, .6), (.55, .8), (.2, .65)]) if s < 0 else
                     ("up", OLIVA, [(.2, .3), (.6, .15), (.8, .55), (.45, .75), (.15, .6)]),), ()),
            rot=(0, 0, -17), piv=(1.9, 33.7, 0))
        m.L("body", f"xale_lado_{n}", s, 5.9, 6.35, 26.4, 32.3, -3.1, 3.2,
            xale(6, (("east", OLIVA, [(.2, .15), (.65, .22), (.6, .5), (.3, .45)]) if s > 0 else
                     ("west", RETALHO, [(.25, .05), (.75, .2), (.85, .45), (.5, .6), (.3, .4)]),),
                 (0, 1, 3, 4, 3, 2, 0, 1)))
        # gola larga dobrada em volta do pescoço
        m.L("body", f"gola_frente_{n}", s, .05, 4.1, 31.3, 34.0, -3.8, -3.1, gola, rot=(0, 0, 30),
            piv=(.2, 32.0, -3.4))
        m.L("body", f"gola_lado_{n}", s, 2.3, 3.9, 33.3, 35.3, -3.0, 1.6, gola, rot=(0, 0, -20), piv=(2.3, 34.0, 0))
    m.B("body", "gola_tras", -3.1, 3.1, 33.8, 36.0, .7, 1.9, gola)
    m.B("body", "broche", -.75, .75, 31.3, 32.9, -3.9, -3.3, metal(MADEIRA))
    m.pano_osso("capa", (0, 33.8, 2.6), "capa", pai="body")
    m.box("capa", "xale_costas", (-6.6, 23.2, 2.8), (6.6, 34.2, 3.35),
          caimento(xale(7, (("south", RETALHO, [(.07, .25), (.33, .15), (.43, .31), (.53, .6), (.4, .72), (.24, .68), (.19, .48),
                                      (.06, .42)]),
                         ("south", RETALHO, [(.62, .65), (.76, .6), (.81, .72), (.71, .83), (.59, .79)]),
                         ("south", OLIVA, [(.66, .24), (.84, .21), (.92, .37), (.78, .47), (.7, .4), (.62, .38)])),
                        (0, 2, 4, 1, 3, 5, 2, 1, 3, 0)), 0, lambda t: max(0, t - .3) * .45,
                   lambda t: .03 + t * .34), (-3, 0, 0), (0, 34.2, 3.05))
    m.cubes[-1]["ppu"] = 3

    # ---------------- saia e avental
    m.B("quadril", "saia_miolo", -2.6, 2.6, 14.0, 26.0, -1.55, 1.55, tec(SOMBRA))
    TOPO, RT, RB = 26.0, (2.75, 1.7), (4.6, 3.2)
    ossos = {0: ("aba_f", "frente", 0), -50: ("aba_fd", "frente", -1), 50: ("aba_fe", "frente", 1),
             -95: ("aba_ld", "lado", 1), 95: ("aba_le", "lado", -1), 180: ("aba_t", "tras", 0),
             -138: ("aba_td", "tras", 0), 138: ("aba_te", "tras", 0)}
    for az, (nome, tipo, lado) in ossos.items():
        a = math.radians(az)
        m.pano_osso(nome, (-RT[0] * math.sin(a), TOPO, -RT[1] * math.cos(a)), tipo, lado)
        larg = 4.6 if az == 0 else 3.8 if abs(az) != 95 else 3.4
        if abs(az) > 120:
            larg = 4.2
        m.painel(nome, "saia_" + nome[4:], az, RT, RB, TOPO, 8.8, larg,
                 manchado(SAIA, OLIVA, abs(az) // 30 + (az > 0), .84, (0, 1, 0, 3, 1, 0, 2, 0, 1)))
    m.pano_osso("avental", (0, 26.0, -2.3), "frente", 0)
    m.painel("avental", "avental", 0, (0, 2.3), (0, 4.0), 26.0, 13.6, 6.2,
             retalho(manchado(AVENTAL, AVENTAL, 4, 2, (0, 0, 2, 1, 0, 3, 0, 1)),
                     (("north", .1, .38, 5, 5, rampa("5f4330", "7a5a40", "8b694c", "9c7a5a")),)))
    for s, n in ((1, "d"), (-1, "e")):
        m.L("quadril", f"laco_{n}", s, .5, 2.2, 25.0, 26.4, 1.85, 2.4, manchado(AVENTAL, AVENTAL, 3, 2),
            rot=(0, 0, 18), piv=(.5, 25.8, 2.1))
        m.L("quadril", f"laco_ponta_{n}", s, .35, 1.2, 21.8, 25.4, 2.3, 2.7,
            manchado(AVENTAL, AVENTAL, 5, 2, (1, 0)), rot=(6, 0, 8), piv=(.6, 25.4, 2.5))
    m.B("quadril", "laco_no", -.75, .75, 25.1, 26.6, 1.8, 2.65, manchado(AVENTAL, AVENTAL, 1, 2))

    # ---------------- pescoço esticado para a frente, galhos
    m.barra("body", "pescoco", (0, 33.2, -.8), (0, 36.6, -4.6), 1.85, 1.85, pele)
    for s, n, pontos in (
            (1, "d", (((3.9, 32.2), (6.6, 34.2), .95), ((6.6, 34.2), (8.2, 36.8), .8), ((8.2, 36.8), (10.4, 37.8), .65),
                      ((8.2, 36.8), (8.0, 39.0), .6), ((6.6, 34.2), (9.2, 33.8), .7), ((9.2, 33.8), (11.0, 35.0), .55),
                      ((9.2, 33.8), (10.6, 32.6), .5))),
            (-1, "e", (((3.9, 32.2), (6.8, 33.4), .95), ((6.8, 33.4), (9.0, 35.0), .75), ((9.0, 35.0), (11.2, 35.2), .6),
                       ((9.0, 35.0), (9.2, 37.0), .55), ((6.8, 33.4), (8.2, 36.4), .7), ((8.2, 36.4), (7.6, 38.0), .5),
                       ((6.8, 33.4), (8.9, 31.6), .55)))):
        m.bone(f"galho_{n}", "body", (s * 3.6, 33.6, 1.2))
        for i, (a, b, w) in enumerate(pontos):
            m.barra(f"galho_{n}", f"galho{i}_{n}", (s * (b[0] - .3), b[1] + 1.6, 1.3), (s * (a[0] - .3), a[1] + 1.6, 1.2),
                    w * 1.12, w * 1.12, galho, ext=.3)
        m.barra(f"galho_{n}", f"broto_a_{n}", (s * 5.6, 36.5, 1.3), (s * 4.9, 34.8, 1.25), .55, .55, galho, ext=.3)
        m.barra(f"galho_{n}", f"broto_b_{n}", (s * 9.6, 38.0, 1.3), (s * 7.9, 36.6 + (1.6 if s > 0 else 0), 1.25),
                .5, .5, galho, ext=.3)

    # ---------------- cabeça (desenhada no tamanho antigo, depois reduzida e levada para a frente)
    antes = len(m.cubes)
    m.B("head", "cranio", -2.9, 2.9, 34.0, 42.2, -6.8, -1.0, per(cabelo, north=mapa(ROSTO, PAL, pele, "g"), down=pele,
                                                            east=lado_cabeca, west=lado_cabeca), ppu=3.3)
    m.B("head", "nariz", -.6, .6, 36.6, 39.0, -7.6, -6.7, pele)
    m.B("head", "nariz_ponta", -.75, .75, 36.3, 37.5, -8.1, -7.1, pele)
    m.B("head", "queixo", -1.6, 1.6, 33.6, 34.6, -7.1, -5.4, pele)
    m.B("head", "cabelo_topo", -3.05, 3.05, 41.4, 42.7, -6.95, -.8, cabelo)
    m.B("head", "cabelo_tras", -3.05, 3.05, 36.0, 42.0, -2.0, -.55, cabelo)
    for s, n in ((1, "d"), (-1, "e")):
        m.L("head", f"tempora_{n}", s, 2.7, 3.15, 38.8, 42.0, -6.4, -1.4, cabelo)
        m.L("head", f"orelha_{n}", s, 2.85, 3.55, 36.8, 39.4, -4.4, -3.2,
            mapa(["ssss", "sSSs", "sSSs", "sSss", "ssss"], PAL, pele))
        m.L("head", f"sobrancelha_{n}", s, .55, 2.45, 39.45, 39.95, -7.0, -6.7, liso(CABELO, 2), rot=(0, 0, -6))
        m.L("head", f"mecha_{n}", s, 2.95, 3.3, 36.6, 39.4, -2.6, -2.0, cabelo, rot=(0, 0, 9))
        m.L("head", f"macela_{n}", s, 1.5, 2.6, 36.3, 37.6, -7.05, -6.7,
            liso(rampa("a5705f", "bd8272", "cf9280", "dda593"), 2))
    m.B("head", "coque_no", -1.0, 1.0, 42.2, 43.0, -2.3, -1.2, liso(CABELO, 1))
    m.box("head", "coque", (-1.7, 40.9, -2.3), (1.7, 44.0, .7), cabelo, (38, 0, 0), (0, 42.3, -.8))

    def leva(p):
        return [round(n + (v - a) * .9, 3) for v, a, n in zip(p, (0, 34.0, -3.9), (0, 35.6, -5.7))]
    for c in m.cubes[antes:]:
        c["frm"], c["to"] = leva(c["frm"]), leva(c["to"])
        if c["pivot"]:
            c["pivot"] = leva(c["pivot"])
    return m


def lado_cabeca(f, u, v, W, H):
    """lado da cabeça: cabelo em cima e atrás, pele da bochecha na frente."""
    frente = (W - 1 - u) if f == "west" else u  # 0 = mais perto do rosto
    # east: u cresce para trás da cabeça vista de -x
    frente = u if f == "west" else W - 1 - u
    if v > H * .34 + frente * .9 or (v > H * .62 and frente < W * .55):
        return PELE[1 if (v // 3 + frente) % 6 == 0 or v >= H - 2 else 2]
    return cabelo(f, u, v, W, H)


# ================================================================ clipes
BASE = I.guarda(RH, LH, body_r=[-7, 0, 0], head_r=[4, 0, 5], rp=[.5, -.2, 1], lp=[-.5, -.2, 1], sopro=1.3,
                rk=1.0, lk=1.0, galho=0.0)


def tr(keys, t):
    return K.track(BASE, keys, t)


def no_braco(x, y, z):
    """alvo dado no corpo novo, escrito como os outros (antes do alongamento)."""
    s = 1 if x >= 0 else -1
    return [s * (OMBRO_A[0] + (s * x - OMBRO[0]) / ALONGA)] + [OMBRO_A[i] + (v - OMBRO[i]) / ALONGA
                                                            for i, v in ((1, y), (2, z))]


def alonga(q):
    """leva os alvos das mãos para o braço mais comprido."""
    for chave, s in (("rh", 1), ("lh", -1)):
        h = q[chave]
        q[chave] = [s * (OMBRO[0] + ALONGA * (s * h[0] - OMBRO_A[0]))] + [OMBRO[i] + ALONGA * (h[i] - OMBRO_A[i])
                                                                        for i in (1, 2)]
    return q


def tique(t, centro, larg=.12):
    k = (t - centro) / larg
    return math.sin(math.pi * (k + .5)) if -.5 < k < .5 else 0.0


def q_idle(t):
    k = TAU * t / DURA["idle"]
    r = math.sin(k)
    r2 = math.sin(k - 1.0) + math.sin(1.0)
    estalo = tique(t, 2.6, .5)
    return dict(BASE, body_r=[-7 - 1.2 * r, 1.5 * r, 0], body_p=[0, .14 * r, 0],
                head_r=[4 - 1.5 * r2, 3 * r, 5 + 3 * r2 + 16 * estalo], rh=[RH[0], RH[1] + .2 * r2, RH[2]],
                lh=[LH[0], LH[1] + .2 * r2, LH[2]], rm=[6 * math.sin(3 * k) * max(0, r), 0, 0],
                lm=[5 * math.sin(2 * k), 0, 0])


def q_anda(t):
    """torta e rápida demais: passos miúdos e ligeiros, o tronco de lado, um braço pendurado na frente."""
    u = t / DURA["anda"]
    k = TAU * u
    zr, yr, pr = K.gait(u, 9.0, 2.6, .56)
    zl, yl, pl = K.gait(u + .5, 9.0, 1.7, .56)
    b = math.sin(2 * k)
    return dict(BASE, root_p=[.55 * math.sin(k), -.9 + .65 * b, 0], body_r=[-15 - 2 * b, 8 * math.sin(k), 6 + 3 * math.sin(k)],
                head_r=[10 + 3 * b, -7 * math.sin(k), -17 + 3 * math.sin(k)], rf=[.3, yr, zr], lf=[-.3, yl, zl], rfp=pr,
                lfp=pl, rfy=-14, lfy=4, rh=[8.0, 19.5 + .7 * b, -4.5 - 2.5 * math.sin(k)],
                lh=[-7.0, 20.0 - .4 * b, 1.5 + 3.5 * math.sin(k)], rm=[-20, 0, 0], lm=[25 * math.sin(k), 0, 0],
                vento=7 + 3 * b, sopro=.8)


def q_observa(t):
    """na pedra, sorrindo: acena devagarinho com a cabeça tombada."""
    k = TAU * t / DURA["observa"]
    onda = math.sin(2 * k)
    return dict(BASE, body_r=[-3, -4, 0], body_p=[0, .12 * math.sin(k), 0], head_r=[2, 6, 15 + 4 * math.sin(k)],
                rh=[11.0 + 2.2 * onda, 36.5 - .5 * abs(onda), -3.0], rp=[1, -.8, .1], rm=[0, 0, 26 * onda - 6],
                lh=[-6.0, 20.0, -3.5], lm=[5 * math.sin(k), 0, 0])


def q_golpe1(t):
    """puxa o braço direito lá atrás, espera (o sorriso parado) e estica ele longe demais."""
    junta = dict(body_r=[-3, -16, 0], head_r=[4, 14, 12], rh=[9.5, 24, 4.0], lh=[-6.0, 24, -5.0])
    puxa = dict(body_r=[6, -42, -6], head_r=[2, 36, 24], rh=[9.0, 31.0, 9.5], rp=[1, -.3, .2], rm=[40, 0, 0],
                lh=[-5.0, 27.0, -8.0], lm=[30, 0, 0], rf=[.3, 0, 2.4], lf=[-.3, 0, -2.4], rk=1.05, abre=3)
    bate = dict(root_p=[0, -2.0, -2.6], body_r=[-20, 24, 6], head_r=[14, -20, -16], rh=[9.0, 29.5, -19.0],
                rp=[1, .1, .2], rm=[75, 0, 0], rk=2.0, lh=[-9.0, 24.0, 7.0], lp=[-1, -.3, .4], rf=[.4, 0, 3.6],
                lf=[-.4, 0, -4.2], abre=10, vento=8)
    # o braço dá a volta por fora (passar o alvo pelo ombro faria o braço virar do avesso)
    meio = dict(puxa, root_p=[0, -1.0, -1.0], body_r=[-6, -4, 0], head_r=[8, 6, 4], rh=[19.0, 31.0, -4.0],
                rp=[.2, -1, .4], rk=1.6, abre=6)
    fica = dict(bate, body_r=[-22, 27, 7], rk=1.92, abre=6, vento=3)
    return tr([(0, {}), (.16, junta, "io"), (.34, puxa, "out"), (.42, puxa), (.51, meio, "lin"), (.60, bate, "lin"), (.76, fica, "out"),
               (1.0, {}, "io")], t)


def q_golpe2(t):
    """abre os braços compridos de par em par, demora, e fecha os dois como uma tesoura."""
    junta = dict(body_r=[-10, 0, 0], head_r=[0, 0, -6], rh=[3.0, 23, -8], lh=[-3.0, 23, -8])
    aberto = dict(root_p=[0, .3, 1.0], body_r=[12, 0, 0], head_r=[-8, 0, -30], rh=[17.0, 34.0, .5],
                  lh=[-17.0, 34.0, .5], rp=[0, -1, .3], lp=[0, -1, .3], rm=[0, 0, 40], lm=[0, 0, -40], rk=1.25, lk=1.25,
                  abre=6)
    mais = dict(aberto, body_r=[15, 0, 0], head_r=[-10, 0, -38], rk=1.32, lk=1.32)
    fecha_ = dict(root_p=[0, -3.0, -2.0], body_r=[-26, 0, 0], head_r=[22, 0, 14], rh=[1.2, 24.0, -12.5],
                  lh=[-1.2, 23.6, -12.5], rp=[1, 0, .3], lp=[-1, 0, .3], rm=[0, 0, -20], lm=[0, 0, 20], rk=1.6, lk=1.6,
                  rf=[.5, 0, 3.0], lf=[-.5, 0, -3.2], abre=11, vento=8)
    fica = dict(fecha_, rk=1.5, lk=1.5, abre=5, vento=2)
    return tr([(0, {}), (.20, junta, "io"), (.48, aberto, "out"), (.68, mais), (.80, fecha_, "in"),
               (.95, fica, "out"), (1.2, {}, "io")], t)


def q_magia(t):
    k = TAU * t / DURA["magia"]
    a, b = math.sin(k), math.sin(2 * k)
    return dict(BASE, root_p=[.3 * a, -2.0 + .2 * b, 0], body_r=[-15 + 2 * b, 4 * a, 3 * a],
                head_r=[14 - 2 * b, -5 * a, 20 * a], rh=[10.5 + 1.2 * math.cos(k), 31.5 + 2.0 * a, -8.0],
                lh=[-10.5 - 1.2 * math.cos(k + 1.6), 31.5 - 2.0 * a, -8.0], rp=[1, -.3, .5], lp=[-1, -.3, .5],
                rm=[50 + 22 * math.sin(5 * k), 0, 0], lm=[50 + 22 * math.sin(5 * k + 2), 0, 0], rf=[1.2, 0, .8],
                lf=[-1.2, 0, -1.2], abre=4 + 2 * b, sopro=2.6, galho=1.0)


def q_solta(t):
    a = q_magia(0)
    puxa = dict(body_r=[4, -28, 0], head_r=[0, 24, 18], rh=[9.0, 33.0, 2.0], lh=[-5.0, 26.0, -8.0], rm=[10, 0, 0],
                galho=1.4)
    bate = dict(root_p=[0, -2.0, -1.6], body_r=[-22, 22, 0], head_r=[16, -18, -14], rh=[4.0, 26.0, -13.0],
                rp=[1, -.2, .4], rm=[80, 0, 0], rk=1.35, lh=[-9.0, 21.0, 4.0], rf=[.4, 0, 2.8], lf=[-.4, 0, -3.0],
                abre=8, vento=9, sopro=.5, galho=.4)
    fica = dict(bate, body_r=[-24, 24, 0], rk=1.25, rm=[60, 0, 0], abre=4, vento=3)
    return K.track(a, [(0, {}), (.13, puxa, "out"), (.25, bate, "in"), (.38, fica, "out"), (.6, dict(BASE), "io")], t)


def q_area(t):
    """estica-se toda na ponta dos pés, mãos lá em cima e os galhos abertos, e cai batendo as duas no chão."""
    encolhe = dict(root_p=[0, -3.5, 0], body_r=[-28, 0, 0], head_r=[26, 0, 0], rh=[3.0, 20, -8], lh=[-3.0, 20, -8])
    sobe = dict(body_r=[2, 0, 0], rh=[11.0, 36, -3], lh=[-11.0, 36, -3], rk=1.1, lk=1.1, galho=1.0)
    alto = dict(root_p=[0, .8, 0], body_r=[12, 0, 0], head_r=[6, 0, 20], rh=[7.0, 45.0, 1.0], lh=[-7.0, 45.0, 1.0],
                rp=[1, 0, .2], lp=[-1, 0, .2], rm=[30, 0, 20], lm=[30, 0, -20], rk=1.4, lk=1.4, rf=[0, .9, 0],
                lf=[0, .9, 0], rfp=-24, lfp=-24, galho=2.0, abre=4)
    topo = dict(alto, body_r=[14, 0, 0], rk=1.48, lk=1.48)
    bate = dict(root_p=[0, -8.0, -1.0], body_r=[-46, 0, 0], head_r=[38, 0, -8], w=1.0, rw=[8.0, 6.5, -13.0],
                lw=[-8.0, 6.5, -13.0], rk=1.0, lk=1.0, rm=[50, 0, 0], lm=[50, 0, 0], rf=[2.2, 0, 1.2],
                lf=[-2.2, 0, -1.2], rknee=[.7, 0, -1], lknee=[-.7, 0, -1], abre=20, galho=1.0)
    fica = dict(bate, root_p=[0, -7.5, -1.0], abre=10, galho=.3)
    return tr([(0, {}), (.26, encolhe, "io"), (.56, sobe, "io"), (.86, alto, "out"), (.98, topo), (1.10, bate, "in"),
               (1.34, fica, "out"), (1.6, {}, "io")], t)


def q_passo(t):
    junta = dict(root_p=[0, -3.0, -.4], body_r=[-18, 0, 4], head_r=[14, 0, -10], rh=[7.0, 20.0, -4.0],
                 lh=[-7.0, 20.0, -4.0])
    voa = dict(root_p=[0, 2.0, 1.2], body_r=[-30, 8, -8], head_r=[22, -6, 26], rh=[13.0, 27.0, 3.0],
               lh=[-13.0, 22.0, 5.0], rf=[0, 4.6, 3.6], lf=[0, 2.6, -2.6], rfp=-30, lfp=16, vento=24, abre=11,
               rm=[-30, 0, 0], lm=[-30, 0, 0], sopro=0)
    cai = dict(junta, root_p=[0, -3.4, .2], body_r=[-22, 0, -4], vento=-9, abre=10, rf=[.6, 0, 1.8], lf=[-.6, 0, -1.6])
    return tr([(0, {}), (.10, junta, "out"), (.25, voa, "out"), (.42, cai, "in"), (.6, {}, "io")], t)


def q_cansada(t):
    """mãos nos joelhos, arfando, a cabeça pendurada: os galhos pesam."""
    k = TAU * t / DURA["cansada"]
    a, b = math.sin(k), math.sin(2 * k)
    return dict(BASE, root_p=[.5 * a, -4.6 - .55 * b, 0], body_r=[-33 - 3 * b, 2 * a, -3 * a],
                head_r=[-8 - 7 * b, 5 * a, 18 + 4 * a], w=1.0, rw=[4.6, 15.0 - .2 * b, -6.0],
                lw=[-4.6, 15.0 - .2 * b, -6.0], rp=[1, .2, .6], lp=[-1, .2, .6], rm=[20, 0, 0], lm=[20, 0, 0],
                rf=[1.2, 0, .6], lf=[-1.2, 0, -.8], rknee=[.7, 0, -1], lknee=[-.7, 0, -1], abre=5 + 2 * b, sopro=1.8,
                galho=-.6)


def q_luto(t):
    """leva as mãos ao rosto, balança a cabeça e sacode os braços compridos."""
    k = TAU * t
    choque = dict(root_p=[0, .3, 1.0], body_r=[12, 0, 0], head_r=[12, 0, -22], rh=[13.0, 30.0, -4.0],
                  lh=[-13.0, 30.0, -4.0], rm=[30, 0, 40], lm=[30, 0, -40], abre=6, galho=1.6)
    rosto = dict(root_p=[0, -3.0, 0], body_r=[-12, 0, 0], head_r=[2, 0, 0], rh=no_braco(3.0, 40.0, -11.0), lh=no_braco(-3.0, 40.0, -11.0),
                 rp=[1, -.9, .1], lp=[-1, -.9, .1], rm=[170, 0, -10], lm=[170, 0, 10], galho=.3)
    grito = dict(root_p=[0, -4.5, -1.0], body_r=[-30, 0, 0], head_r=[36, 0, 0], rh=[15.0, 18.0, 3.0],
                 lh=[-15.0, 18.0, 3.0], rp=[.3, .4, 1], lp=[-.3, .4, 1], rk=1.3, lk=1.3, abre=14, galho=2.0,
                 rf=[1.4, 0, 0], lf=[-1.4, 0, 0])
    q = tr([(0, {}), (.22, choque, "out"), (.52, rosto, "io"), (1.04, rosto), (1.30, grito, "in"), (1.64, grito),
            (2.0, {}, "io")], t)
    peso = max(0.0, min(1.0, (t - .55) / .12)) * max(0.0, min(1.0, (1.05 - t) / .12))
    q["head_r"] = [q["head_r"][0], q["head_r"][1] + 22 * math.sin(3 * k) * peso, q["head_r"][2] + 10 * math.sin(3 * k) * peso]
    treme = max(0.0, min(1.0, (t - 1.28) / .1)) * max(0.0, min(1.0, (1.68 - t) / .1))
    q["head_r"] = [q["head_r"][0], q["head_r"][1], q["head_r"][2] + 14 * math.sin(7 * k) * treme]
    return q


def q_cai(t):
    tonto = dict(root_p=[0, .3, 1.4], body_r=[16, -10, 6], head_r=[14, 0, -28], rh=[13.0, 33.0, -2.0],
                 lh=[-10.0, 25.0, 2.0], rm=[30, 0, 30], abre=8, rf=[.5, 0, 1.6], galho=1.5)
    joelho = dict(root_p=[0, -9.0, 0], body_r=[-20, 4, -4], head_r=[-6, 0, 24], rh=[11.0, 26.0, -9.0],
                  lh=[-11.0, 26.0, -9.0], rf=[.8, 0, 4.8], lf=[-.8, 0, 4.0], rfp=-55, lfp=-55, rknee=[.2, -.2, -1],
                  lknee=[-.2, -.2, -1], abre=30, sopro=0, galho=-.5)
    tomba = dict(joelho, root_p=[0, -11.5, -.6], body_r=[-60, 4, -5], head_r=[4, 6, 30], w=1.0, rw=[9.5, 4.8, -13.0],
                 lw=[-9.5, 4.8, -13.0], rm=[60, 0, 0], lm=[60, 0, 0], abre=50)
    fim = dict(tomba, root_p=[0, -12.6, -1.0], body_r=[-74, 5, -6], head_r=[20, 14, 42], rw=[11.0, 3.0, -14.0],
               lw=[-11.0, 3.0, -14.0], abre=60, galho=-1.0)
    return tr([(0, {}), (.26, tonto, "out"), (.36, tonto), (.82, joelho, "in"), (1.22, tomba, "in"),
               (1.56, fim, "out"), (1.8, fim)], t)


FUNCOES = dict(idle=q_idle, anda=q_anda, observa=q_observa, golpe1=q_golpe1, golpe2=q_golpe2, magia=q_magia,
               solta=q_solta, area=q_area, passo=q_passo, cansada=q_cansada, luto=q_luto, cai=q_cai)


def extra(m, pose, q, t, nome):
    """o braço que estica (antebraço alongado) e os galhos que se abrem."""
    for side, k in (("right", q.get("rk", 1.0)), ("left", q.get("lk", 1.0))):
        if abs(k - 1) > .003:
            pose[side + "Forearm"]["s"] = [1, round(k, 4), 1]
            pose.setdefault(side + "Hand", {"r": [0, 0, 0]})["s"] = [1, round(1 / k ** .6, 4), 1]
    g = q.get("galho", 0.0)
    ciclo = DURA[nome]
    for n, s in (("d", 1), ("e", -1)):
        treme = math.sin(TAU * max(1, round(ciclo * 2)) * t / ciclo + (0 if s > 0 else 2))
        pose[f"galho_{n}"] = {"r": [0, round(3 * g * s * -1, 3), round(s * (9 * g + (1 + 2 * abs(g)) * treme), 3)]}


def pontas(m):
    return (("mão direita", "rightHand", [10.0, 14.5, -1.0]), ("ponta dos dedos dir.", "rightHand", [9.95, 10.1, -1.4]),
            ("mão esquerda", "leftHand", [-10.0, 14.5, -1.0]))


def montado():
    m = modelo()
    for nome in I.CLIPES:
        I.assar(m, nome, lambda t, f=FUNCOES[nome]: alonga(f(t)), extra)
    return m


def main():
    m = montado()
    vel, k = I.andar(m)
    I.gravar(m, ("broche",), k)
    print("anda", vel, "blocos/s, fator", k)


if __name__ == "__main__":
    main()
