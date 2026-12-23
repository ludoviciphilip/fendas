"""Inverno: galhada de gelo, gola grossa de pelo branco, aço claro, cristais nos ombros e antebraços e capa azul-marinho."""
from kit import *

A1, AE, AC, AD = "a2b9c8", "728da1", "c6dae4", "4c5a6a"   # aço claro, sombra, luz, aço escuro
N, NE, NC = "1c2842", "121a30", "27365a"                   # azul-marinho
P, PE = "e4ebee", "bccbd6"                                 # pelo
G, GE, GC = "b4dcf4", "77aeda", "e2f5fd"                   # gelo

aco, aco2, aco3 = placa(A1), placa(AE, semente=3), placa(AC, semente=5)
escuro = placa(AD, semente=7)
pn, pn2 = pano(N, 5), pano(NE, 4, 2)


def gelo(cor, semente=0):
    """cristal: facetas inclinadas, fio branco em cima e sem contorno pesado"""
    c = hexc(cor)
    def p(f, u, v, W, H):
        r = acaso("g", semente, f, (u + v) // 3, u // 2)
        col = tom(c, .45) if r > .82 else tom(c, -.14) if r < .22 else c
        if f == "up" or v == 0: col = tom(col, .4)
        elif f == "down" or v == H - 1: col = tom(col, -.22)
        return col
    return p


def pelo(cor, semente=0, corte=0):
    """pelo branco: mechas verticais em tons claros, barra em tufos"""
    c = hexc(cor)
    def p(f, u, v, W, H):
        r = acaso("p", semente, f, u, (v + u % 3) // 3)
        col = tom(c, .5) if r > .7 else tom(hexc(PE), 0) if r < .2 else c
        if f == "down": return tom(hexc(PE), -.2)
        if f != "up" and v >= H - 2: col = tom(col, -.08)
        return col
    return rasgado(p, corte, semente, 1) if corte else p


def capa(cor, semente, fundo):
    base = placa(cor, semente=semente)
    def p(f, u, v, W, H):
        col = base(f, u, v, W, H)
        if v > H * .7 and acaso("k", semente, u // 2, v // 2) < .22: col = tom(col, .1)
        return col
    return rasgado(p, fundo, semente, 2)


ELMO = ["llllllaaaallllll",
        "aaaaaallllaaaaaa",
        "aaaaaallllaaaaaa",
        "aaaaaallllaaaaaa",
        "aaaaaallllaaaaaa",
        "aaaaaallllaaaaaa",
        "aaaaaallllaaaaaa",
        "lllllllllllllllll",
        "slkkkkkkkkkkkkls",
        "slkkkkkkkkkkkkls",
        "alsssskkkksssslа".replace("а", "a"),
        "alaaaskkkksaaala",
        "alaaaskkkksaaala",
        "alaaaskkkksaaala",
        "alaaaskkkksaaala",
        "alaaaskkkksaaala",
        "aaaaaskkkksaaaaa"]
CORES = {"a": A1, "l": AC, "s": AE, "k": "070a10", "d": AD, "n": N, "g": G}


def monta(A):
    c, p = A.caixa, A.par
    # ---- elmo quadrado com fenda em T
    c("elmo", "head", (-4.5, 23.9, -4.5), (4.5, 32.6, 4.5), por(aco, north=desenho(ELMO, CORES)))
    c("elmo", "head", (-3, 32.6, -3.6), (3, 33.4, 3.6), aco3)
    c("elmo", "head", (-1.2, 29.6, -5), (1.2, 33.7, -4.4), aco3)                  # crista da testa
    p("elmo", "head", (-4.7, 24, -4.95), (-1.15, 27.6, -4.45), aco)               # faces da viseira
    c("elmo", "head", (-4.8, 24, 3.2), (4.8, 26, 4.9), aco2)
    # ---- galhada de gelo (espelhada): viga em degraus e pontas
    for de, ate, tinta in (
        ((-6.2, 29.8, -1), (-4.3, 31.8, 1), gelo(GE, 1)),
        ((-8.2, 30.6, -.9), (-5.8, 32.5, .9), gelo(G, 2)),
        ((-10.2, 31.6, -.8), (-7.8, 33.6, .8), gelo(G, 3)),
        ((-11.1, 33.1, -.7), (-9.6, 36.2, .7), gelo(G, 4)),       # tronco que sobe abrindo em V
        ((-11.6, 36, -.6), (-10.3, 39.2, .6), gelo(GC, 5)),
        ((-11.1, 39, -.5), (-10.1, 41.4, .5), gelo(GC, 6)),
        ((-7.6, 32.3, -.6), (-6.3, 36.8, .6), gelo(G, 7)),        # primeira ponta
        ((-13.6, 33.9, -.55), (-11, 35.1, .55), gelo(G, 9)),      # ponta de fora
        ((-13.8, 34.9, -.5), (-12.7, 38.2, .5), gelo(GC, 10)),
        ((-10.4, 36.8, -.45), (-8.1, 37.9, .45), gelo(G, 11)),
        ((-8.8, 37.7, -.4), (-7.9, 40.2, .4), gelo(GC, 12))):
        p("elmo", "head", de, ate, tinta)
    # ---- gola de pelo, grossa e em degraus
    p("peito", "body", (-6.9, 22, -4.3), (-3.7, 25.6, 3.8), pelo(P, 1, 3))
    p("peito", "body", (-6.2, 25.4, -3.5), (-4.7, 26.6, 3), pelo(P, 2))
    p("peito", "body", (-6.8, 20.4, -4.9), (-1.2, 23.5, -3.1), pelo(P, 3, 4))
    c("peito", "body", (-2.2, 21.6, -4.55), (2.2, 23.75, -2.6), pelo(P, 4, 3))
    c("peito", "body", (-7.2, 21, 2.7), (7.2, 25.2, 5.1), pelo(P, 5, 4))
    # ---- couraça
    c("peito", "body", (-4.4, 13.2, -2.5), (4.4, 23, 2.5), pn)
    c("peito", "body", (-3.7, 17.8, -3.5), (3.7, 22.4, -2.4), aco)
    c("peito", "body", (-2.2, 14.6, -3.15), (2.2, 18, -2.45), aco3)
    c("peito", "body", (-4, 17.3, -3.2), (4, 18.3, -2.25), aco2)
    c("peito", "body", (-4.8, 13, -3.1), (4.8, 14.9, 3.1), escuro)                # cinturão
    c("peito", "body", (-1.3, 12.7, -3.7), (1.3, 15.1, -3), aco3)
    # ---- ombros de gelo: bloco em degraus e cristais
    p("peito", "rightArm", (-10, 19.8, -3.1), (-3.9, 23.6, 3.1), gelo(GE, 20))
    p("peito", "rightArm", (-9.6, 23.4, -2.6), (-4.9, 24.8, 2.6), gelo(G, 21))
    p("peito", "rightArm", (-10.7, 18.4, -3.4), (-8.2, 21.6, 3.4), rasgado(gelo(G, 22), 3, 3, 1))
    p("peito", "rightArm", (-9, 24, -2.2), (-7.7, 28, -.9), gelo(GC, 23), [0, 0, 22], [-8.4, 24.2, -1.6])
    p("peito", "rightArm", (-10.3, 22.6, .2), (-9, 27, 1.6), gelo(GC, 24), [0, 0, 45], [-9.6, 23, .9])
    p("peito", "rightArm", (-12.3, 20.8, -1), (-9.6, 22.1, .3), gelo(GC, 25), [0, 0, -14], [-9.7, 21.5, -.4])
    # ---- manga marinho, braçadeira de gelo e manopla de aço
    p("peito", "rightArm", (-8.4, 16.5, -2.4), (-3.85, 20.4, 2.4), pn)
    p("peito", "rightArm", (-9.1, 13.6, -2.9), (-3.7, 17.4, 2.9), por(gelo(G, 27), north=desenho(["llllllll", "lggggggl", "lgeeeegl", "lgellggl", "lgeggggl", "lggggggl", "gggggggg"], {"l": GC, "g": G, "e": GE})))
    p("peito", "rightArm", (-9.6, 17, -3.1), (-7.4, 18.4, 3.1), gelo(GC, 28))
    p("peito", "rightArm", (-10.2, 16.4, -1.8), (-9, 19, -.7), gelo(GC, 29), [0, 0, -30], [-9.4, 16.6, -1.2])
    p("peito", "rightArm", (-8.7, 11.6, -2.5), (-3.9, 13.8, 2.5), aco)
    # ---- capa marinho: um pano só dos ombros ao tornozelo, barra rasgada com dois furos
    def furada(semente, fundo, furos=False):
        base = capa(N, semente, fundo)
        def f(face, u, v, W, H):
            if furos and face in ("north", "south") and H * .7 < v < H * .84 and (u // 2, v // 2) in ((2, int(H * .76) // 2), (W // 2 - 3, int(H * .72) // 2)): return None
            return base(face, u, v, W, H)
        return f
    c("peito", "capa", (-6.6, 12, 2.9), (6.6, 23.2, 3.45), capa(N, 1, 0))
    c("peito", "capa", (-7.9, 2, 3.55), (7.9, 16, 4.1), furada(2, 9, True))
    p("peito", "capa", (-9, 4, 2.7), (-6.3, 19, 3.25), furada(4, 9), [0, 0, -7], [-6.4, 19, 3])
    # ---- cintura, abas de aço e pano marinho
    c("calca", "body", (-4.3, 11.6, -2.45), (4.3, 13.2, 2.45), pn2)
    c("calca", "rightLeg", (-4.2, .4, -2.35), (.15, 12.1, 2.35), pano("333c4c", 4))
    c("calca", "leftLeg", (-.15, .4, -2.3), (4.2, 12.05, 2.3), pano("333c4c", 4))
    p("calca", "saia_r", (-2.4, 8, -3.3), (-.03, 12.9, -2.6), rasgado(pn, 3, 6, 1))
    p("calca", "saia_r", (-4.9, 7.8, -3.5), (-2.3, 13, -2.7), rasgado(aco, 3, 2, 2))
    p("calca", "saia_r", (-5.2, 8.6, -2.6), (-4.3, 13.1, 2.6), aco2, [0, 0, -9], [-4.4, 13.1, 0])
    p("calca", "saia_r", (-4.7, 7.6, 2.55), (-.03, 12.8, 3), rasgado(pn2, 3, 8, 1))
    # ---- botas de aço com joelheira alta e sola marinho
    p("bota", "rightLeg", (-4.5, 1.4, -2.6), (-.35, 7.2, 2.6), aco)
    p("bota", "rightLeg", (-4.3, 6, -3.5), (-.55, 9, -2.45), aco3)
    p("bota", "rightLeg", (-4.65, 1.3, -2.8), (-.25, 2.2, 2.75), placa(N))
    p("bota", "rightLeg", (-4.6, 0, -4.3), (-.3, .7, 2.8), placa(NE))
    p("bota", "rightLeg", (-4.5, .7, -4.15), (-.4, 1.9, -2.5), aco3)
