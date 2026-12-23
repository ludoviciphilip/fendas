"""Rosa Negra: ferro tomado pelo mato. O elmo arrebentou e uma rosa carmim enorme saiu pelo lado esquerdo; as
trepadeiras espinhentas pesam no lado direito e a saia cor de vinho vai em farrapos."""
from kit import *

F, FE, FC, MUSGO = "31362c", "22261f", "41463a", "3a4422"
CIPO, CIPO2, FOLHA = "41421d", "2d3016", "34401f"
ROSA, ROSA2, ROSA3, VINHO, VINHO2 = "651a2c", "45111f", "7a243a", "522229", "3a171e"
aco, aco2, aco3 = placa(F, MUSGO, .2), placa(FE, MUSGO, .18, 3), placa(FC, MUSGO, .14, 5)
forro = pano("22211b", 4)


def cipo(cor=CIPO, sem=0):
    """caule torcido: nós escuros e um fio claro"""
    c = hexc(cor)
    def t(f, u, v, W, H):
        k = (u + v + sem) % 5 if W >= H else (v + u // 2 + sem) % 5
        col = tom(c, .12) if k == 0 else tom(c, -.30) if k == 3 else c
        if f == "up": col = tom(col, .12)
        if f == "down": col = tom(col, -.35)
        return col
    return t


def folha(f, u, v, W, H):
    if f in ("north", "south", "east", "west") and W > 2 and H > 2 and (u + v) % 4 == 0: return None
    c = hexc(FOLHA)
    return tom(c, .16) if (u * 3 + v) % 7 == 0 else tom(c, -.22) if v > H // 2 else c


def petala(cor, fio=.22):
    """anel da rosa: miolo mais fundo e a borda da pétala clara em cima"""
    c = hexc(cor)
    def t(f, u, v, W, H):
        if f in ("north", "south"):
            d = min(u, v, W - 1 - u, H - 1 - v)
            if d == 0: return tom(c, fio if v < H / 2 else -.05)
            if d == 1: return c
            return tom(c, -.38)
        return tom(c, .1) if f == "up" else tom(c, -.3)
    return t


def monta(A):
    c, p = A.caixa, A.par

    def trepa(peca, osso, de, ate, giro=None, sem=0, cor=CIPO):
        c(peca, osso, de, ate, cipo(cor, sem), giro)

    def espinho(peca, osso, x, y, z, ang, longo=1.6, eixo=2):
        g = [0, 0, 0]; g[eixo] = ang
        c(peca, osso, (x - .3, y, z - .3), (x + .3, y + longo, z + .3), cipo(CIPO2, 2), g, [x, y, z])

    # ---- elmo: balde fendido, de metal tomado de musgo
    visor = desenho(["................", "................", "................", "................", "cccccccccccccccc",
                     "ckkkkkkkkkkkkkkc", "ckkkkkkkkkkkkkkc", "cccccckkkkcccccc", ".....dckkcd.....", "......ckkc......",
                     "......ckkc......", "......ckkc......", "......dccd......"], {"k": "080807", "c": "5c4a30", "d": "3a3020"}, base=aco)
    c("elmo", "head", (-4.6, 23.7, -4.6), (4.6, 32.2, 4.6), por(aco, north=visor))
    p("elmo", "head", (-4.9, 24.1, -5.1), (-1.4, 27.8, -4.5), aco)
    c("elmo", "head", (-4.9, 29.6, -5.15), (1.2, 30.8, -4.4), aco3)
    c("elmo", "head", (-4.0, 32.2, -4.0), (1.6, 33.1, 4.0), aco3)
    c("elmo", "head", (-4.9, 24.0, 3.0), (4.9, 25.6, 5.0), aco2)
    c("elmo", "head", (-5.1, 27.4, -1.5), (-4.5, 30.0, 1.5), aco3)
    # caules brotando do elmo
    trepa("elmo", "head", (-5.3, 31.6, -4.9), (-1.0, 32.7, -3.9), [0, 0, 8])
    trepa("elmo", "head", (-5.4, 27.8, -3.6), (-4.4, 34.0, -2.5), [0, 0, -6], 1)
    trepa("elmo", "head", (-5.5, 25.0, 1.4), (-4.5, 31.8, 2.4), [22, 0, 0], 2, CIPO2)
    trepa("elmo", "head", (-4.6, 30.6, 4.5), (4.6, 31.7, 5.3), [0, 0, -14], 3)
    c("elmo", "head", (-4.6, 32.6, -1.6), (-1.8, 34.2, .2), folha, [0, 30, 14])
    for x, y, z, a in ((-4.8, 33.4, -3.0, 35), (-5.3, 29.5, -3.0, 75), (-2.4, 32.8, -4.4, -20), (-5.4, 27.5, 2.0, 100)):
        espinho("elmo", "head", x, y, z, a)
    # ---- a rosa: anéis empilhados para a frente, tudo girado junto
    piv = [3.9, 32.9, -3.4]
    def anel(x, y, z0, z1, tinta):
        c("elmo", "head", (piv[0] - x, piv[1] - y, z0), (piv[0] + x, piv[1] + y, z1), tinta, [-14, -16, -10], piv)
    anel(4.6, 3.0, -4.6, -2.0, petala(ROSA2))
    anel(3.0, 4.6, -4.45, -2.1, petala(ROSA2))
    anel(3.8, 3.8, -5.1, -2.4, petala(ROSA))
    anel(2.55, 2.55, -5.9, -5.0, petala(ROSA3))
    anel(1.65, 1.65, -6.5, -5.8, petala(ROSA))
    anel(.8, .8, -7.0, -6.4, petala(ROSA2, .35))
    c("elmo", "head", (1.0, 30.2, -4.0), (6.4, 31.4, -1.0), folha, [0, -20, -24])
    # ---- peito: couraça em camadas, amarrada por caules cruzados
    c("peito", "body", (-4.45, 13.0, -2.65), (4.45, 24.35, 2.65), por(aco2, up=forro))
    p("peito", "body", (-4.2, 18.9, -3.5), (-.1, 23.3, -2.55), aco3)
    c("peito", "body", (-3.6, 16.8, -3.3), (3.6, 19.2, -2.55), aco)
    c("peito", "body", (-3.2, 14.4, -3.15), (3.2, 17.0, -2.5), aco3)
    c("peito", "body", (-3.6, 14.6, 2.55), (3.6, 23.4, 3.25), aco)
    trepa("peito", "body", (-6.2, 19.4, -4.25), (5.6, 20.7, -3.45), [0, 0, 33])
    trepa("peito", "body", (-5.4, 18.4, -4.65), (5.0, 19.4, -4.0), [0, 0, -31], 2, CIPO2)
    trepa("peito", "body", (-4.4, 14.8, -3.95), (-3.3, 24.2, -3.2), [0, 0, -9], 4)
    # capa de vinho nas costas, com as trepadeiras por cima (tudo no osso da capa)
    c("peito", "capa", (-5.6, 3.6, 3.45), (5.6, 23.6, 3.95), rasgado(pano(VINHO, 7, 2), 16, 17, 2))
    c("peito", "capa", (-7.2, 2.4, 4.0), (-3.6, 16.0, 4.35), rasgado(pano(VINHO2, 5), 12, 23, 1), [0, 0, -9], [-4, 16, 4.2])
    for x0, x1, y0, y1, z, a, s in ((-.7, .7, 8.0, 25.0, 4.1, 34, 0), (-.65, .65, 8.6, 25.0, 4.45, -33, 2), (-.55, .55, 7.0, 20.0, 4.75, 8, 4)):
        c("peito", "capa", (x0, y0, z), (x1, y1, z + .55), cipo(CIPO if s != 2 else CIPO2, s), [0, 0, a])
    c("peito", "capa", (-5.8, 20.6, 3.9), (5.8, 21.7, 5.0), cipo(CIPO, 1), [0, 0, -7])
    for x, y, a in ((-2.6, 21.8, 60), (2.6, 17.4, -130)):
        espinho("peito", "body", x, y, -4.3, a, 1.4)
    c("peito", "body", (-4.9, 12.5, -3.3), (4.9, 14.5, 3.3), couro("3b2e20"))
    c("peito", "body", (-1.3, 12.6, -3.8), (1.3, 15.0, -3.2), placa("6a5a34", MUSGO, .15))
    # ---- ombros: o direito é uma moita; o esquerdo quase limpo
    c("peito", "rightArm", (-10.0, 20.8, -3.4), (-3.9, 24.9, 3.4), aco)
    c("peito", "rightArm", (-9.4, 24.9, -2.8), (-4.9, 26.2, 2.8), aco3)
    c("peito", "leftArm", (3.9, 21.2, -3.1), (9.5, 24.9, 3.1), aco)
    c("peito", "leftArm", (4.9, 24.9, -2.5), (9.0, 25.9, 2.5), aco3)
    trepa("peito", "rightArm", (-10.9, 23.2, -3.9), (-4.9, 24.6, 3.9), [0, 0, 16])
    trepa("peito", "rightArm", (-10.7, 20.4, -3.7), (-4.0, 21.5, 3.7), [0, 0, -9], 2, CIPO2)
    c("peito", "rightArm", (-10.2, 25.0, -1.8), (-6.4, 27.2, 1.6), folha, [0, 25, 22])
    c("peito", "rightArm", (-11.2, 21.6, -.6), (-8.6, 24.0, 3.2), folha, [18, -20, 12])
    trepa("peito", "leftArm", (3.95, 22.2, -3.55), (10.1, 23.3, 3.55), [0, 0, -13], 3)
    for x, y, z, a in ((-9.4, 25.6, -2.0, 30), (-7.0, 26.2, 1.4, -10), (-10.4, 23.4, 1.0, 80), (-10.0, 21.0, -2.4, 115)):
        espinho("peito", "rightArm", x, y, z, a, 2.0)
    for x, y, z, a in ((9.0, 25.4, -1.0, -38), (9.6, 23.0, 1.6, -85)):
        espinho("peito", "leftArm", x, y, z, a, 1.6)
    p("peito", "rightArm", (-8.3, 15.6, -2.35), (-3.7, 24.4, 2.35), forro)
    p("peito", "rightArm", (-9.1, 12.8, -2.8), (-3.75, 17.2, 2.8), aco)
    p("peito", "rightArm", (-8.8, 11.5, -2.5), (-3.8, 13.0, 2.5), couro("332a1e"))
    for y, a, s in ((19.2, 17, 0), (16.4, -20, 2), (13.6, 14, 4)):
        trepa("peito", "rightArm", (-9.4, y, -3.25), (-3.6, y + 1.0, 3.25), [0, 0, a], s, CIPO if s != 2 else CIPO2)
    trepa("peito", "rightArm", (-10.1, 13.0, -.6), (-9.0, 22.0, .6), [9, 0, -4], 1, CIPO2)
    trepa("peito", "leftArm", (3.65, 15.4, -3.15), (9.35, 16.4, 3.15), [0, 0, 18], 1)
    espinho("peito", "rightArm", -8.8, 17.0, -2.8, 80, 1.7)
    # o laço de trepadeira que pende do cotovelo direito
    trepa("peito", "rightArm", (-10.9, 14.0, 1.4), (-10.0, 23.0, 2.3), [0, 0, 6], 3)
    trepa("peito", "rightArm", (-10.8, 13.6, -2.4), (-9.9, 21.0, -1.5), [14, 0, -5], 1)
    trepa("peito", "rightArm", (-10.7, 13.4, -2.2), (-9.95, 14.4, 2.2), [0, 0, 0], 2, CIPO2)
    # ---- saia de vinho rasgada, abas de ferro por cima
    c("calca", "body", (-4.4, 11.4, -2.5), (4.4, 12.9, 2.5), forro)
    c("calca", "rightLeg", (-4.3, .4, -2.3), (.22, 12.35, 2.3), pano("23241d", 4))
    c("calca", "leftLeg", (-.22, .45, -2.22), (4.3, 12.3, 2.22), pano("23241d", 4, 1))

    def aba(cor, sem):
        base = rasgado(pano(cor, 7, sem), 12, sem, 1)
        def t(f, u, v, W, H):
            if f in ("north", "south"):
                dentro = (W - 1 - u) if f == "north" else u      # distância do meio do corpo
                if dentro < (v - H * .14) * .55: return None     # abre em V na frente
            return base(f, u, v, W, H)
        return t
    frente = aba(VINHO, 3)
    c("calca", "saia_r", (-5.6, 2.4, -3.4), (-.03, 12.7, -2.95), frente, [0, 0, -3], [-2, 12.7, -3])
    c("calca", "saia_l", (.03, 3.4, -3.35), (5.0, 12.7, -2.9), lambda f, u, v, W, H: frente(f, W - 1 - u, v, W, H) if f not in ("up", "down") else frente(f, u, v, W, H))
    c("calca", "saia_r", (-5.7, 1.6, -2.9), (-5.2, 12.4, 3.2), rasgado(pano(VINHO, 7, 1), 14, 7, 1), [0, 0, -15], [-5.2, 12.4, 0])
    c("calca", "saia_l", (4.9, 4.6, -2.9), (5.4, 12.4, 3.2), rasgado(pano(VINHO2, 7, 3), 12, 3, 1), [0, 0, 9], [4.9, 12.4, 0])
    c("calca", "saia_r", (-7.4, 2.0, 1.2), (-4.7, 11.8, 1.7), rasgado(pano(VINHO, 5, 4), 14, 21, 1), [0, 0, -9], [-4.9, 11.8, 1.4])
    p("calca", "saia_r", (-6.0, 1.8, 2.95), (-.03, 12.6, 3.45), rasgado(pano(VINHO2, 8, 2), 14, 12, 2))
    c("calca", "saia_r", (-5.2, 8.8, -3.75), (-2.6, 12.6, -3.2), aco, [0, 0, -5])
    c("calca", "saia_l", (2.8, 9.4, -3.7), (5.0, 12.6, -3.2), aco2, [0, 0, 5])
    trepa("calca", "saia_r", (-5.7, 9.6, -4.1), (-2.0, 10.6, -3.6), [0, 0, 28])
    # ---- botas com caule enrolado
    p("bota", "rightLeg", (-4.45, 0, -2.55), (-.5, 6.0, 2.55), aco2)
    p("bota", "rightLeg", (-4.7, 4.9, -3.4), (-.35, 7.8, 2.75), aco)
    p("bota", "rightLeg", (-4.6, 0, -4.3), (-.45, 1.5, 2.7), aco3)
    p("bota", "rightLeg", (-4.3, 1.5, -3.5), (-.8, 2.6, -2.4), aco)
    c("bota", "rightLeg", (-5.0, 3.0, -3.8), (-.15, 3.9, 2.95), cipo(CIPO), [0, 0, 24])
    c("bota", "leftLeg", (.15, 2.6, -3.75), (5.0, 3.5, 2.9), cipo(CIPO, 2), [0, 0, 22])
    c("bota", "rightLeg", (-4.9, 6.2, -3.9), (-.2, 7.1, 3.0), cipo(CIPO2), [0, 0, -12])
