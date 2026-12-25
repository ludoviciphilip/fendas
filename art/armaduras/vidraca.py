"""Vidraça Partida, corte masculino (visual 1): túnica preta em farrapos, capuz sem rosto, placas de pedra esverdeada,
vitrais no peito e nas abas, e feixes de cacos (rubi, safira, âmbar) saindo dos ombros."""
import math
from kit import *
from vidraca_f import mundo, caco, poli, leque, cor_do_caco, vara, cristal, descola, VIDRO, CHUMBO

PANO, PANO2, VAO = "2b2825", "1a1817", "070508"
PEDRA, PEDRA2, PEDRAC = "4d4f47", "33342f", "737769"
COURO, LUVA = "33261d", "2a211c"


def vitral(sementes, chumbo=.34):
    """mosaico: cada semente (x, y, cor[, acesa]) é um caco; o chumbo fica onde duas se encontram"""
    def fn(x, y):
        d = sorted((math.hypot(x - s[0], y - s[1]), i) for i, s in enumerate(sementes))
        if d[1][0] - d[0][0] < chumbo: return hexc(CHUMBO)
        s = sementes[d[0][1]]; claro, meio, escuro, luz = map(hexc, VIDRO[s[2]])
        dx, dy = x - s[0], y - s[1]
        if len(s) > 3 and d[0][0] < .45: return (luz, True)
        return claro if dy - dx > .45 else escuro if dy - dx < -.9 else meio
    return fn


def pedra(sem=0):
    """placa de pedra esverdeada com fio claro e manchas de limo"""
    return placa(PEDRA, "3f4c3e", .10, sem)


def lavrada(f, u, v, W, H):
    """pedra com entalhe: frisos e quadrados em relevo"""
    c = hexc(PEDRA)
    if f == "up": return tom(hexc(PEDRAC), .05)
    if f == "down": return hexc(PEDRA2)
    if v == 0: return hexc(PEDRAC)
    if v == H - 1: return hexc(PEDRA2)
    if H >= 4 and 0 < v < H - 1:
        k = u % 4
        if k == 1 or (k == 3 and v % 2): return hexc("22231f")
        if k == 2: return hexc(PEDRAC) if v % 2 else hexc("22231f")
    return c if u % 7 else tom(c, -.12)


def trapo(sem=0, base=PANO, dobra=5):
    c = hexc(base)
    def fn(f, x, y):
        if x is None: return tom(c, .06 if f == "up" else -.4)
        k = int((x + 30 + sem) * 2 + (y > 6) * 0) % dobra
        col = tom(c, .10) if k == 1 else tom(c, -.36) if k == dobra - 1 else c
        if y < 4.5 and (int(x * 2 + 40) + int(y)) % 3 == 0: col = tom(col, -.18)
        return col
    return fn


def farrapo(x0, x1, y0, y1, sem, fundo=7, fn=None):
    """pano com a barra em línguas desiguais"""
    base = mundo(x0, x1, y0, y1, fn or trapo(sem), -3, 3)

    def t(f, u, v, W, H):
        if f == "down": return None
        if f != "up":
            corte = acaso("d", sem, (u + sem) // 3, f) * min(fundo * 1.3, H * .6) + abs((u + sem) % 3 - 1) * 1.5
            if v >= H - corte: return None
        return base(f, u, v, W, H)
    return t


def feixe(A, lista, z, yaw, rz=0, x0=-16.5, x1=-3.6, y0=21.8, y1=39.5):
    for k in lista:   # crescem a partir da raiz no ombro
        k["pts"] = [(-5 + (x + 5) * 1.12, 23.5 + (y - 23.5) * 1.12) for x, y in k["pts"]]
        k["eixo"] = tuple((-5 + (x + 5) * 1.12, 23.5 + (y - 23.5) * 1.12) for x, y in k["eixo"])
    A.par("peito", "body", (x0, y0, z), (x1, y1, z + .3), leque(lista, x0, x1, y0, y1, .42), [0, yaw, rz], [-5, 24, z])


def monta(A):
    c, p = A.caixa, A.par

    # ---- elmo: capuz alto em degraus, boca emoldurada e o vão preto
    cap = couro(PANO)
    boca = desenho(["..................", "......gggggg......", "....gggkkkkggg....", "....gkkkkkkkkg....", "...ggkkkkkkkkgg...",
                    "...gkkkkkkkkkkg...", "...gkkkkkkkkkkg...", "...gkkkkkkkkkkg...", "...gkkkkkkkkkkg...", "...gkkkkkkkkkkg...",
                    "...ggkkkkkkkkgg...", "....gkkkkkkkkg....", "....ggkkkkkkgg....", ".....ggkkkkgg.....", "......gggggg......",
                    "..................", ".................."], {"k": VAO, "g": PEDRA}, base=cap)
    c("elmo", "head", (-4.8, 23.7, -5.1), (4.8, 32.6, -4.65), por(cap, north=boca))
    p("elmo", "head", (-5.35, 23.6, -4.7), (-4.65, 32.3, 4.8), cap)
    c("elmo", "head", (-5.0, 23.0, 4.7), (5.0, 32.4, 5.4), cap)
    c("elmo", "head", (-5.0, 32.2, -5.0), (5.0, 33.0, 5.2), cap)
    c("elmo", "head", (-4.3, 33.0, -5.55), (4.3, 34.0, 4.6), couro(PANO))
    c("elmo", "head", (-3.4, 33.9, -4.8), (3.4, 35.0, 3.4), couro("302d29"))
    c("elmo", "head", (-2.4, 34.9, -3.6), (2.4, 36.0, 2.2), couro(PANO))
    c("elmo", "head", (-1.4, 35.9, -2.6), (1.4, 36.7, 1.0), couro("302d29"))
    p("elmo", "head", (-5.55, 25.0, -5.45), (-4.3, 31.0, -4.6), couro("302d29"), [0, 0, -5], [-5, 25, -5])   # abas do capuz
    c("elmo", "head", (-3.6, 32.2, -5.6), (3.6, 33.1, -5.0), liso(PEDRA2))
    p("elmo", "head", (-4.7, 31.0, -5.5), (-2.8, 32.4, -5.0), liso(PEDRA2), [0, 0, 26], [-3.6, 32, -5.2])

    # ---- peito: túnica, dois vitrais em V, murça e cinto lavrado
    c("peito", "body", (-4.4, 14.0, -2.5), (4.4, 24.2, 2.5), mundo(-4.4, 4.4, 14.0, 24.2, trapo(2)))
    vit = vitral([(-4.0, 22.6, "rubi"), (-2.6, 22.9, "safira"), (-2.9, 20.9, "rubi", True), (-1.5, 21.7, "vinho"), (-1.6, 19.6, "safira"),
                  (-3.8, 19.6, "vinho"), (1.6, 22.8, "safira"), (3.2, 22.4, "rubi"), (2.0, 20.8, "ambar", True), (3.7, 20.4, "safira"),
                  (1.0, 19.4, "rubi"), (2.8, 18.8, "vinho")])

    def lapela(f, x, y):
        if x is None or f != "north": return hexc(PEDRA2)
        ax = abs(x)
        baixo = 17.4 + abs(ax - 2.4) * 1.05                # bico para baixo em cada lapela
        dentro = .3 + max(0, y - 21) * .1
        if y < baixo or ax < dentro or ax > 4.55: return None
        if y < baixo + .6 or ax < dentro + .55 or ax > 4.05: return hexc(PEDRAC if y > 21 else PEDRA)
        return vit(x, y)
    c("peito", "body", (-4.6, 17.2, -3.3), (4.6, 23.9, -2.75), mundo(-4.6, 4.6, 17.2, 23.9, lapela))
    murca = desenho(["kkkkkkkkkkkkkkkk", "ggkkkkkkkkkkkkgg", "  ggkkkkkkkkgg  ", "    gggkkggg    ", "       gg       "],
                    {"k": "2e2b27", "g": PEDRA2})
    c("peito", "body", (-3.3, 21.9, -3.85), (3.3, 24.4, -3.4), por(liso(PANO), north=murca))
    c("peito", "body", (-4.6, 23.3, -3.3), (4.6, 24.7, 3.2), couro("2e2b27"))
    c("peito", "body", (-3.4, 17.5, 2.4), (3.4, 23.2, 3.0), por(lavrada, south=desenho(
        ["gggggggggg", "gkRRkBBkkg", "gRRkkBbkAg", "gRrkAkkAAg", "gkkBBkRRkg", "gggggggggg"],
        {"g": PEDRA, "k": CHUMBO, "R": "c42c46", "r": "961738", "B": "3b55ac", "b": "27378a", "A": "d08c2e"})))
    c("peito", "body", (-4.7, 14.4, -3.1), (4.7, 16.2, 3.1), lavrada)
    c("peito", "body", (-5.0, 13.4, -2.95), (5.0, 14.7, 2.95), pedra(4))
    c("peito", "body", (-1.5, 13.9, -3.7), (1.5, 17.0, -3.0), por(pedra(2), north=desenho(
        ["gggggg", "gkkkkg", "gkRRkg", "gkRrkg", "gkkkkg", "gggggg"], {"g": PEDRAC, "k": CHUMBO, "R": "c42c46", "r": "961738"})))

    # ---- ombros em dois degraus de pedra, mangas rasgadas, braçadeiras grandes e luvas
    p("peito", "rightArm", (-10.4, 23.0, -3.4), (-4.1, 24.6, 3.4), lavrada, [0, 0, 5], [-4.1, 24, 0])
    p("peito", "rightArm", (-9.9, 24.4, -2.8), (-4.6, 25.4, 2.8), pedra(1), [0, 0, 5], [-4.1, 24, 0])
    p("peito", "rightArm", (-10.0, 21.6, -3.0), (-4.2, 23.1, 3.0), pedra(3))
    p("peito", "rightArm", (-9.3, 18.4, -2.7), (-3.72, 21.9, 2.7), farrapo(-9.3, -3.72, 18.4, 21.9, 8, 4))
    p("peito", "rightArm", (-8.35, 13.0, -2.32), (-3.7, 22.0, 2.32), couro(PANO2))
    p("peito", "rightArm", (-9.2, 16.2, -2.95), (-3.74, 18.4, 2.95), lavrada)
    p("peito", "rightArm", (-8.95, 13.7, -2.75), (-3.76, 15.9, 2.75), lavrada)
    p("peito", "rightArm", (-8.6, 11.6, -2.55), (-3.72, 13.8, 2.55), couro(LUVA))

    # ---- os feixes de cacos nos ombros: três camadas
    fundo = [caco((-6.0, 23.5), (-9.0, 36.8), 3.0, "vinho"), caco((-6.6, 23.5), (-13.6, 33.4), 3.0, "vinho"),
             caco((-6.6, 23.5), (-14.2, 27.0), 2.8, "safira"), caco((-5.0, 24.0), (-6.0, 32.0), 2.0, "safira")]
    meio = [caco((-6.2, 23.6), (-10.4, 35.6), 2.8, "rubi", True), caco((-7.0, 23.4), (-14.0, 30.6), 2.8, "ambar"),
            caco((-7.0, 23.2), (-13.8, 24.8), 2.9, "rubi")]
    frente = [caco((-5.6, 23.8), (-7.0, 32.6), 2.4, "safira", True), caco((-6.4, 23.6), (-12.8, 28.6), 2.5, "safira"),
              caco((-5.6, 23.8), (-9.4, 31.4), 2.6, "ambar", True), caco((-6.4, 23.2), (-11.6, 25.6), 2.4, "rubi"),
              caco((-5.2, 24.0), (-5.8, 28.8), 1.9, "rubi")]
    feixe(A, fundo, 2.8, -20)
    feixe(A, meio, 1.4, -10)
    feixe(A, frente, .1, -4)
    for s in (1, -1):
        for a, b, e, cor in (((6.6, 24.6, 1.0), (9.6, 32.0, 3.4), 1.4, "rubi"), ((6.2, 24.6, 1.6), (7.0, 29.6, 3.4), 1.2, "safira"),
                             ((8.0, 24.4, 1.4), (12.0, 28.4, 4.0), 1.2, "ambar")):
            vara(A, "peito", "body", (-a[0] * s, a[1], a[2]), (-b[0] * s, b[1], b[2]), e, cristal(cor), .6)

    # manto de trás em farrapos, dos ombros ao tornozelo (um osso só: capa)
    c("peito", "capa", (-4.9, 1.6, 3.7), (4.9, 23.6, 4.1), farrapo(-4.9, 4.9, 1.6, 23.6, 27, 14, trapo(7, "34312b")), [10, 0, 0], [0, 23.6, 3.7])
    p("peito", "capa", (-6.0, 4.0, 3.45), (-3.4, 22.0, 3.75), farrapo(-6.0, -3.4, 4.0, 22.0, 29, 12, trapo(2)), [14, 0, -6], [-4.4, 22, 3.6])
    c("peito", "capa", (-2.0, 9.0, 4.2), (2.0, 23.4, 4.5), farrapo(-2.0, 2.0, 9.0, 23.4, 31, 9, trapo(3, PANO2)), [14, 0, 0], [0, 23.4, 4.2])

    # ---- calça: pernas escuras, abas de vitral na frente e farrapos em volta
    p("calca", "rightLeg", (-4.25, .4, -2.32), (.16, 12.3, 2.32), couro(PANO2))
    c("calca", "body", (-4.6, 11.3, -2.8), (4.6, 13.5, 2.8), couro(PANO))
    va = vitral([(-4.2, 11.4, "ambar"), (-2.6, 11.6, "rubi"), (-1.4, 10.0, "rubi"), (-3.3, 9.4, "vinho"), (-4.4, 8.4, "safira", True),
                 (-2.6, 7.6, "safira"), (-1.2, 8.3, "vinho"), (-3.8, 6.4, "rubi"), (-2.0, 6.0, "ambar"),
                 (1.4, 11.6, "rubi"), (3.0, 11.2, "ambar", True), (4.4, 10.0, "safira"), (2.0, 9.6, "vinho"), (3.4, 8.4, "rubi"),
                 (1.6, 7.4, "safira"), (4.4, 7.4, "safira"), (2.8, 6.2, "rubi", True)])

    def aba(f, x, y):
        if x is None: return hexc(PEDRA2)
        if f != "north": return hexc(PANO)
        ax = abs(x)
        baixo = 4.3 + (ax - .8) * .62                    # a barra sobe para fora: bico perto do meio
        if y < baixo: return None
        if y < baixo + .65 or ax < 1.55 or ax > 4.75: return hexc(PEDRAC if y > 8 else PEDRA)
        if y < baixo + 1.1 or ax < 1.95: return hexc(PANO2)
        return va(x, y)
    for osso, x0, x1 in (("saia_r", -5.3, -.7), ("saia_l", .7, 5.3)):
        c("calca", osso, (x0, 3.9, -3.55), (x1, 12.6, -3.05), mundo(x0, x1, 3.9, 12.6, aba))
    # farrapos: atrás das abas (frente), lados e costas
    p("calca", "saia_r", (-5.2, .7, -2.9), (-1.0, 9.4, -2.55), farrapo(-5.2, -1.0, .7, 9.4, 4, 11, trapo(4, "3a362f")), [-9, 0, -3], [-3, 9.4, -2.7])
    p("calca", "saia_r", (-5.5, 1.8, -2.55), (-4.4, 12.7, 2.6), farrapo(-5.5, -4.4, 1.8, 12.7, 5, 8), [0, 0, -10], [-4.8, 12.7, 0])
    p("calca", "saia_r", (-4.85, 1.2, 2.55), (-.05, 12.5, 3.05), farrapo(-4.85, -.05, 1.2, 12.5, 11, 12, trapo(11, "322f2a")), [12, 0, 0], [0, 12.5, 2.8])
    # abas de trapo nos flancos, abertas para a frente e para trás: dão o volume de perfil
    p("calca", "saia_r", (-5.35, 1.6, -3.4), (-4.95, 12.2, -.4), farrapo(-5.35, -4.95, 1.6, 12.2, 41, 9, trapo(5, "34312b")), [-16, 0, -8], [-4.9, 12.2, -1.6])
    p("calca", "saia_r", (-5.3, 1.6, .4), (-4.9, 12.2, 3.4), farrapo(-5.3, -4.9, 1.6, 12.2, 43, 9, trapo(8, "3a362f")), [18, 0, -8], [-4.9, 12.2, 1.6])
    p("calca", "saia_r", (-5.55, 7.4, -3.0), (-4.7, 12.4, 2.9), farrapo(-5.55, -4.7, 7.4, 12.4, 13, 4), [0, 0, -9], [-4.9, 12.4, 0])
    p("calca", "saia_r", (-5.9, 6.9, -3.2), (-4.9, 8.0, 3.0), pedra(6), [0, 0, -9], [-4.9, 12.4, 0])

    # ---- botas de couro pardo
    p("bota", "rightLeg", (-4.4, .1, -2.55), (-.3, 5.6, 2.55), couro(COURO))
    p("bota", "rightLeg", (-4.65, 4.8, -2.8), (-.26, 6.2, 2.8), couro("3f3025"))
    p("bota", "rightLeg", (-4.55, 0, -4.1), (-.34, 1.9, 2.75), couro("2b1f18"))
    p("bota", "rightLeg", (-4.2, 1.8, -3.0), (-.6, 3.1, -2.45), liso(PEDRA2))
    descola(A)
