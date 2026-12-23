"""Rei Sitiado: o rei que não saiu do cerco. Ferro escuro e enferrujado, frisos de ouro gasto, coroa alta
quebrada fundida ao elmo, correntes cruzadas no peito e capa vermelha em farrapos."""
from kit import *

F, FE, FC = "4a4038", "342c26", "594c41"      # ferro, ferro escuro, ferro claro
R = "583826"                                  # ferrugem
OURO, OURO2 = "937238", "b59248"
SANGUE, SANGUE2, COURO, FORRO = "4f1d1f", "3a1517", "3d2d22", "27221f"
aco, aco2, aco3 = placa(F, R, .12), placa(FE, R, .14, 3), placa(FC, R, .09, 5)
ouro, ouro2 = placa(OURO, "5a4126", .18, 7), placa(OURO2, "7a5a2e", .14, 8)
forro, pano_v, couro_c = pano(FORRO, 4), pano(SANGUE, 4, 2), couro(COURO)


def elo(vert):
    """corrente: elos claros e escuros alternados, com furo no meio do elo de frente"""
    def p(f, u, v, W, H):
        k = (u if not vert else v) % 6
        t = v if not vert else u
        T = H if not vert else W
        if k < 4:
            if f in ("north", "south") and k in (1, 2) and 0 < t < T - 1: return hexc("151311")
            return tom(hexc("4e4b47"), .2 if t == 0 else -.4 if t == T - 1 else 0)
        if f in ("north", "south") and (t == 0 or t == T - 1): return None
        return hexc("2b2927")
    return p


def manto(cor, sem=0, gola=False):
    """capa de um pano só: pregas fundas, barra em dentes e rasgos perto do fim"""
    c = hexc(cor)
    def t(f, u, v, W, H):
        if f == "down": return None
        if f == "up": return tom(c, .08)
        corte = round(acaso("r", sem, u // 2) * H * .2)
        if v >= H - corte: return None
        if H * .66 < v < H * .84 and u in (W // 6 + sem % 2, W - W // 6, W // 2 + 1) and acaso(sem, u) > .1: return None
        col = c
        if f in ("north", "south"):
            d = abs(u - (W - 1) / 2)
            if gola and v < 9 - d * .45:                                          # dobra em V nos ombros
                col = tom(c, -.32) if v >= 7 - d * .45 else tom(c, .08)
            elif (u + v // 9 + sem) % 7 == 0 and v > H * .18: col = tom(c, -.3)
            elif (u + v // 9 + sem) % 7 == 1 and v > H * .18: col = tom(c, .07)
        return tom(col, -.14) if v > H * .72 else col
    return t


def monta(A):
    c, p = A.caixa, A.par
    # ---- elmo: balde fechado, fenda em T emoldurada de ouro
    visor = desenho(["..................", "..................", "..................", "..................",
                     "dggggggggggggggggd", "gkkkkkkkkkkkkkkkkg", "gkkkkkkkkkkkkkkkkg", "gkkkkkkkkkkkkkkkkg", "dggggggkkkkggggggd",
                     ".....dgkkkkgd.....", "......gkkkkg......", "......gkkkkg......", "......gkkkkg......", "......gkkkkg......",
                     "......dkkkkd......", ".................."], {"k": "07060a", "g": OURO2, "d": "6e5530"}, base=aco)
    c("elmo", "head", (-4.6, 23.7, -4.6), (4.6, 31.7, 4.6), por(aco, north=visor))
    p("elmo", "head", (-4.9, 24.1, -5.1), (-1.5, 27.4, -4.5), aco2)               # faces
    p("elmo", "head", (-5.2, 26, -1.6), (-4.5, 29.6, 1.6), aco3)
    c("elmo", "head", (-4.9, 24, 2.9), (4.9, 25.6, 5), aco2)                      # nuca
    c("elmo", "head", (-4.9, 30.4, -5.0), (4.9, 31.6, 5.0), aco2)                 # testeira
    # ---- coroa: aro de ouro e pontas quebradas, cada uma de uma altura
    aro = desenho(["lllrrr....lll....rrrlll", "gg...r...ggggg...r...gg", "g.......ggggggg.......g", "ddddddrdddddddddrdddddd"],
                  {"l": "a8884c", "g": OURO, "d": "6a522c", "r": "5e3d27"}, base=aco2)
    c("elmo", "head", (-5.1, 31.5, -5.1), (5.1, 33.4, 5.1), por(aro, up=aco2, down=aco2))

    def ponta(x0, x1, z0, z1, alto, ouro_ate, sem):
        def t(f, u, v, W, H):
            if f == "up": return tom(hexc(FC), .2)
            y = (H - 1 - v) / max(1, H)
            # topo quebrado: um canto desce em degraus
            if f != "down" and v < 3 and (u if sem % 2 else W - 1 - u) >= v + 1: return None
            if y * (alto - 33.3) < ouro_ate + (u % 2) * .5: return ouro(f, u, v, W, H)
            return aco2(f, u, v, W, H)
        c("elmo", "head", (x0, 33.3, z0), (x1, alto, z1), t)
    ponta(-.8, .8, -5.3, -4.3, 40.4, 4.6, 1)                                      # central
    ponta(-2.8, -1.8, -5.2, -4.2, 36.4, 1.2, 0)
    ponta(1.8, 2.8, -5.2, -4.2, 37.8, 1.6, 1)
    ponta(-5.2, -3.9, -5.2, -3.9, 39.0, 2.0, 1)                                   # cantos
    ponta(3.9, 5.2, -5.2, -3.9, 38.2, 2.0, 0)
    ponta(-5.25, -4.25, -1.9, -.5, 36.2, 1.0, 0)                                  # lados
    ponta(-5.25, -4.25, 1.0, 2.2, 38.0, 1.0, 1)
    ponta(4.25, 5.25, -1.2, .2, 37.2, 1.0, 1)
    ponta(4.25, 5.25, 1.7, 2.9, 35.6, 1.0, 0)
    ponta(-5.2, -3.9, 3.9, 5.2, 37.0, 1.0, 0)
    ponta(3.9, 5.2, 3.9, 5.2, 39.2, 1.0, 1)
    ponta(-1.6, -.1, 4.25, 5.25, 36.0, 1.0, 1)
    ponta(1.1, 2.5, 4.3, 5.3, 34.8, .8, 0)
    # ---- peito: couraça, placa de ventre, gorjal com moldura de ouro
    c("peito", "body", (-4.5, 14.2, -2.7), (4.5, 24.2, 2.7), por(aco2, up=forro))
    c("peito", "body", (-4.3, 18.4, -3.3), (4.3, 23.4, -2.6), aco)
    c("peito", "body", (-.5, 18.8, -3.55), (.5, 22.6, -3.2), ouro)                # filete
    c("peito", "body", (-2.9, 14.5, -3.6), (2.9, 18.8, -2.6), franja(aco3, "6e5530"))
    gorjal = desenho(["gggggggggggg", "g..........g", "g.kkkkkkkk.g", "gggggggggggg"], {"g": OURO2, "k": "17120e"}, base=aco2)
    c("peito", "body", (-3, 22.3, -4.4), (3, 24.3, -3.0), por(aco2, north=gorjal))
    c("peito", "body", (-3.6, 15, 2.6), (3.6, 23, 3.2), franja(aco, "6e5530"))
    # correntes em X, uma na frente da outra
    for giro, z, y in ((29, -4.15, 19.0), (-29, -4.6, 19.0)):
        c("peito", "body", (-5.4, y - .65, z), (5.4, y + .65, z + .5), elo(False), [0, 0, giro], [0, y, z])
    c("peito", "body", (-4.9, 12.5, -3.3), (4.9, 14.4, 3.3), couro_c)             # cinto
    fivela = desenho(["cccccc", "ckkkkc", "ckccck", "cccccc"], {"c": "8d8578", "k": "211a14"})
    c("peito", "body", (-1.4, 12.3, -3.9), (1.4, 14.6, -3.2), por(aco3, north=fivela))
    # ---- ombros: caixa grande, tampa, friso de ouro e a gola levantada
    p("peito", "rightArm", (-10.2, 21.6, -3.4), (-3.9, 24.9, 3.4), aco)
    p("peito", "rightArm", (-9.7, 24.9, -2.9), (-4.9, 26.3, 2.9), aco3)
    p("peito", "rightArm", (-10.6, 20.7, -3.8), (-4.1, 21.9, 3.8), ouro)
    p("peito", "rightArm", (-10.0, 18.8, -3.0), (-4.6, 20.8, 3.0), aco2)
    p("peito", "rightArm", (-6.6, 20.4, -4.15), (-3.8, 23.4, -3.3), franja(aco3, OURO))
    p("peito", "body", (-6.0, 24.0, -3.6), (-4.85, 27.4, .2), franja(ouro2, OURO, 1), [0, 0, -8], [-5.0, 24, 0])
    # braço: pano rubro em cima, avambraço com dois frisos, manopla
    p("peito", "rightArm", (-8.5, 16.6, -2.35), (-3.7, 20.0, 2.35), pano_v)
    p("peito", "rightArm", (-9.1, 13.2, -2.8), (-3.7, 16.9, 2.8), aco)
    p("peito", "rightArm", (-9.6, 16.3, -3.2), (-3.75, 17.3, 3.2), ouro)
    p("peito", "rightArm", (-9.5, 13.6, -3.15), (-3.8, 14.6, 3.15), ouro)
    p("peito", "rightArm", (-8.9, 11.5, -2.55), (-3.75, 13.3, 2.55), aco2)
    p("peito", "rightArm", (-9.15, 11.9, -1.0), (-8.8, 12.9, 1.0), liso("1d1916"))
    # ---- capa em farrapos (atrás) e duas pontas abertas para os lados
    c("peito", "capa", (-6.6, 3.0, 3.45), (6.6, 23.9, 3.95), manto(SANGUE, 4, True), [5, 0, 0], [0, 23.9, 3.45])
    p("peito", "capa", (-8.9, 3.0, 3.2), (-5.2, 17.5, 3.6), manto(SANGUE2, 9), [5, 0, -6], [-5.5, 17.5, 3.4])
    p("peito", "capa", (-6.4, 22.6, 2.7), (-3.4, 24.6, 4.3), manto(SANGUE, 1))
    # ---- cintura, abas de placa com ouro e o pano rubro do meio
    c("calca", "body", (-4.4, 11.5, -2.5), (4.4, 13.0, 2.5), forro)
    c("calca", "rightLeg", (-4.3, 4.8, -2.35), (.22, 12.4, 2.35), placa(FORRO, R, .05, 2))  # a perna vai até x .1
    c("calca", "leftLeg", (-.22, 4.75, -2.3), (4.3, 12.35, 2.3), placa(FORRO, R, .05, 2))
    c("calca", "rightLeg", (-4.2, .4, -2.28), (.2, 4.9, 2.28), forro)
    c("calca", "leftLeg", (-.2, .45, -2.22), (4.2, 4.85, 2.22), forro)
    aba = franja(aco, OURO)
    p("calca", "saia_r", (-4.9, 8.9, -3.45), (-1.9, 12.7, -2.75), aba, [0, 0, -4], [-3, 12.7, -3])
    p("calca", "saia_r", (-4.7, 7.7, -3.1), (-2.6, 9.3, -2.6), franja(aco2, OURO), [0, 0, -4], [-3, 12.7, -3])
    p("calca", "saia_r", (-5.3, 8.4, -2.7), (-4.5, 12.5, 2.7), franja(aco2, "6e5530"), [0, 0, -8], [-4.5, 12.5, 0])
    p("calca", "saia_r", (-4.6, 9.2, 2.65), (-1.6, 12.6, 3.2), aba)
    p("calca", "saia_r", (-2.3, 6.6, -3.05), (-.02, 12.8, -2.65), rasgado(pano(SANGUE, 4, 1), 6, 9, 1))
    p("calca", "saia_r", (-2.2, 6.2, 2.6), (-.02, 12.4, 3.0), rasgado(pano(SANGUE2, 4), 5, 3, 1))
    # ---- joelho, greva e sapato
    p("bota", "rightLeg", (-4.35, 0, -2.55), (-.75, 5.6, 2.55), aco)
    p("bota", "rightLeg", (-4.8, 5.3, -3.55), (-.55, 8.3, 2.75), aco3)
    p("bota", "rightLeg", (-4.4, 8.3, -3.2), (-.8, 8.9, 2.6), aco2)
    p("bota", "rightLeg", (-4.65, 4.5, -3.3), (-.65, 5.45, 2.7), ouro)
    p("bota", "rightLeg", (-4.5, 0, -4.3), (-.65, 1.3, 2.7), aco2)
    p("bota", "rightLeg", (-4.2, 1.3, -3.6), (-.9, 2.3, -2.4), aco)
