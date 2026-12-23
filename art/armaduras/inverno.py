"""Inverno: galhada de gelo, gola grossa de pelo branco, aço claro, cristais nos ombros e antebraços e capa azul-marinho."""
import math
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


def pelo(cor, semente=0, corte=0, passo=1):
    """pelo branco: mechas verticais em tons claros, barra em tufos"""
    c = hexc(cor)
    def p(f, u, v, W, H):
        r = acaso("p", semente, f, u, (v + u % 3) // 3)
        col = tom(c, .5) if r > .7 else tom(hexc(PE), 0) if r < .2 else c
        if f == "down": return tom(hexc(PE), -.2)
        if f != "up" and v >= H - 2: col = tom(col, -.08)
        return col
    return rasgado(p, corte, semente, passo) if corte else p


def segmento(A, p0, p1, larg, tinta):
    """galho de p0 a p1 (lado direito e espelho), com sobra pequena para as juntas não abrirem"""
    for lado in (1, -1):
        a, b = ((lado * q[0], q[1], q[2]) for q in (p0, p1))
        d = [y - x for x, y in zip(a, b)]; n = math.sqrt(sum(x * x for x in d)); m = [(x + y) / 2 for x, y in zip(a, b)]; h = n / 2 + larg * .3
        giro = [math.degrees(math.asin(-d[2] / n)), 0, math.degrees(math.atan2(-d[0], d[1]))]
        A.caixa("elmo", "head", (m[0] - larg / 2, m[1] - h, m[2] - larg / 2), (m[0] + larg / 2, m[1] + h, m[2] + larg / 2), tinta, giro, m)


# altura da barra da capa a cada meia unidade de x (de -9 a 9)
BARRA = (5, 4.5, 3, 3.5, 5.5, 5, 3.5, 2.5, 3, 4, 3.5, 2.5, 3, 5, 4.5, 3.5, 3, 2.5, 4, 5.5, 4, 3, 3.5, 3, 2.5, 4.5, 3.5, 2.5, 3.5, 3, 5.5, 4.5, 3.5, 3, 4, 5)


def capa(x_de, y_topo, tom_fio, furos=()):
    """um pano só: a cor e a barra seguem a posição no mundo, então as tiras casam; `furos` = (x, y) de rasgos no meio"""
    alto, baixo = hexc(NE), hexc(N)
    def p(f, u, v, W, H):
        if f == "down": return None
        y = y_topo - (v + .5) / 2
        x = x_de + ((u + .5) / 2 if f == "south" else (W - u - .5) / 2 if f == "north" else 0)
        if f != "up" and y < BARRA[min(len(BARRA) - 1, max(0, int((x + 9) * 2)))]: return None
        if f in ("north", "south") and any(abs(x - a) < .8 - .25 * abs(y - b) and abs(y - b) < 1.6 for a, b in furos): return None
        t = min(1, max(0, (20 - y) / 14)); col = tuple(round(a + (b - a) * t) for a, b in zip(alto, baixo))
        if y < 8 and acaso("k", u // 2, int(y), int(x_de)) < .2: col = tom(col, .1)
        return tom(col, tom_fio * .7 + (-.07 if f != "up" and u >= W - 1 else 0))
    return p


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
    # ---- galhada de gelo: viga que sai de lado e sobe em curva, pontas de comprimentos e ângulos diferentes
    for n, (p0, p1, larg, tom_g) in enumerate((
            ((-4.2, 30.3, 0), (-7.2, 31.3, -.2), 2.15, GE), ((-7.2, 31.3, -.2), (-10.1, 32.2, .1), 1.9, G),
            ((-10.1, 32.2, .1), (-11.3, 35.3, .5), 1.65, G), ((-11.3, 35.3, .5), (-11, 38.6, .5), 1.35, G),
            ((-11, 38.6, .5), (-9.9, 41.7, .2), .85, GC),
            ((-7.1, 31.3, -.2), (-7.5, 37.8, -1.3), 1.25, G),          # a ponta grande, para cima e à frente
            ((-7.35, 34.6, -.8), (-5.9, 35.8, -1.2), .7, GC),          # esporão nela
            ((-10, 32.2, .1), (-13.4, 32.7, -.6), 1.25, G),            # ponta baixa, deitada para fora
            ((-12.9, 32.6, -.5), (-13.9, 34.6, -.8), .8, GC),
            ((-11.3, 35.5, .5), (-14, 38.4, 1.1), .95, GC),            # ponta alta para fora
            ((-11.1, 38.3, .5), (-9.2, 39.3, 1), .7, GC),              # toco para dentro
            ((-8.8, 31.6, 0), (-9.1, 29.4, -.3), .8, GC))):            # pingente
        segmento(A, p0, p1, larg, gelo(tom_g, n + 1))
    # ---- gola de pelo: rolo grosso nos ombros, lapelas que descem no peito e barra em tufos desiguais
    p("peito", "body", (-7.5, 21.8, -4.4), (-4.4, 25.5, 3.9), pelo(P, 1, 5, 2))
    p("peito", "body", (-6.6, 24.9, -3.7), (-4.65, 26.9, 3.2), pelo(P, 2))
    p("peito", "body", (-6.7, 20.1, -5.3), (-2.9, 23.9, -3.2), pelo(P, 3, 6, 2))
    p("peito", "body", (-4.3, 21.9, -5.75), (-1.3, 24.35, -4.2), pelo(P, 6, 4, 2))
    c("peito", "body", (-1.75, 22, -4.55), (1.75, 23.8, -2.6), pelo(P, 4, 3))
    c("peito", "body", (-7.7, 21.4, 2.6), (7.7, 25.3, 5.6), pelo(P, 5, 6, 2))
    c("peito", "body", (-6.2, 22.6, 4.9), (6.2, 26.2, 6.5), pelo(P, 7, 3, 2))
    # ---- couraça
    c("peito", "body", (-4.4, 13.2, -2.5), (4.4, 23.65, 2.5), pn)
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
    p("peito", "rightArm", (-8.7, 11.45, -2.6), (-3.9, 13.8, 2.6), aco)
    # ---- capa marinho: um pano só em dobras verticais, abrindo para baixo, barra rasgada com dois furos
    for x0, x1, topo, z, g, f in ((-6.9, -1.9, 23.2, 2.9, 8, -.05), (-4.3, -1.4, 23.5, 3.3, 0, .09), (-1.7, 1.5, 23.3, 3.0, 0, -.1),
                                  (1.2, 4.3, 23.6, 3.35, 0, .09), (1.9, 6.9, 23.1, 2.85, -8, -.05)):
        pivo = [(x0 + x1) / 2, topo, z] if g else None
        c("peito", "capa", (x0, 2, z), (x1, topo, z + .55), capa(x0 - 19 * math.sin(math.radians(g)) * .6, topo, f, ((-3, 7.5), (3.6, 9.5))), [0, 0, -g] if g else None, pivo)
    # ---- cintura, abas de aço e pano marinho
    c("calca", "body", (-4.3, 11.6, -2.45), (4.3, 13.2, 2.45), pn2)
    c("calca", "rightLeg", (-4.2, .4, -2.35), (.15, 12.1, 2.35), pano("333c4c", 4))
    c("calca", "leftLeg", (-.15, .52, -2.3), (4.2, 12.05, 2.3), pano("333c4c", 4))
    p("calca", "saia_r", (-2.4, 8, -3.3), (-.03, 12.9, -2.6), rasgado(pn, 3, 6, 1))
    p("calca", "saia_r", (-4.9, 7.8, -3.5), (-2.3, 13, -2.7), rasgado(aco, 3, 2, 2))
    p("calca", "saia_r", (-5.2, 8.6, -2.75), (-4.3, 13.1, 2.75), aco2, [0, 0, -9], [-4.4, 13.1, 0])
    p("calca", "saia_r", (-4.7, 7.6, 2.55), (-.03, 12.8, 3), rasgado(pn2, 3, 8, 1))
    # ---- botas de aço com joelheira alta e sola marinho
    p("bota", "rightLeg", (-4.5, 1.4, -2.6), (-.35, 7.2, 2.6), aco)
    p("bota", "rightLeg", (-4.3, 6, -3.65), (-.55, 9, -2.45), aco3)
    p("bota", "rightLeg", (-4.65, 1.3, -2.8), (-.25, 2.2, 2.75), placa(N))
    p("bota", "rightLeg", (-4.6, 0, -4.3), (-.3, .7, 2.8), placa(NE))
    p("bota", "rightLeg", (-4.5, .7, -4.15), (-.4, 1.9, -2.5), aco3)
