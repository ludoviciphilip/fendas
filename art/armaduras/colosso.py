"""Colosso: blocos de pedra com musgo empilhados, faixas de bronze rebitadas, elmo afundado e fenda âmbar no peito."""
from kit import *

S, SE, SC, ST = "6e7660", "52594a", "858d74", "33372d"       # pedra verde-acinzentada, sombra, luz, rejunte
MUSGO, MUSGOC = "566b2c", "768a3a"
B, BE, BC = "8a5530", "5a3520", "b47a44"                     # bronze
F = "372a20"                                                 # forro de couro escuro


def pedra(cor, semente=0, fiada=4, bloco=6, musgo=.10):
    """alvenaria: fiadas desencontradas, um tom por bloco, rejunte escuro e musgo em manchas, mais no topo"""
    c = hexc(cor)
    def p(f, u, v, W, H):
        linha = v // fiada; x = u + (linha % 2) * (bloco // 2)
        r = acaso("b", semente, f, linha, x // bloco)
        col = tom(c, .10) if r > .68 else tom(c, -.13) if r < .3 else c
        if f in ("up", "down"): col = tom(col, .14 if f == "up" else -.35)
        if (H > fiada + 1 and v % fiada == fiada - 1) or (W > bloco + 1 and x % bloco == 0 and u > 0): col = tom(hexc(ST), 0)
        elif v % fiada == 0: col = tom(col, .12)
        q = acaso("m", semente, f, u // 2, v // 2)
        if q < musgo * (2.4 if f == "up" or v < 2 else 1): col = hexc(MUSGOC if acaso("n", u, v, semente) > .6 else MUSGO)
        if u in (0, W - 1) or v == H - 1: col = tom(col, -.35)
        elif v == 0 and f not in ("up", "down"): col = tom(col, .18)
        return col
    return p


def bronze(semente=0, passo=5):
    """faixa batida com rebites"""
    base = placa(B, BE, .12, semente)
    def p(f, u, v, W, H):
        if f not in ("up", "down") and H >= 3 and W >= 4:
            x, y = (u - 1) % passo, v - (H - 1) // 2
            if x < 2 and 0 <= y < 2 and u < W - 1: return tom(hexc(BC), .35 if (x, y) == (0, 0) else -.25 if (x, y) == (1, 1) else .05)
        return base(f, u, v, W, H)
    return p


s1, s2, s3, s4 = pedra(S, 1), pedra(SC, 2), pedra(SE, 3), pedra(S, 4, 3, 4)
br, br2 = bronze(1), bronze(2, 6)
forro = couro(F)

AMBAR = {"y": "ffe27a", "a": "ffb025", "o": "d9640c", "k": "1c120a", "r": "6a2c08"}
# a fenda: larga no coração, estreita para cima e para baixo, torta
FENDA = ["  koaaaok    ",
         "  koaaaok    ",
         "   koaaaok   ",
         "   koaaaok   ",
         "  koaaaok    ",
         "  koaaayok   ",
         " kkoaayaaok  ",
         " koaayyyaaok ",
         "koaayyyyyaaok",
         " koaayyyaaok ",
         "  koaayaaok  ",
         "   koaaaok   ",
         "   koaaaok   ",
         "  koaaaok    ",
         "  koaaaok    ",
         " koaaaaok    ",
         " koaaaaaok   ",
         "  kkkkkkk    "]
ELMO = ["ssssssssssssssss",
        "ssssssssssssssss",
        "ssssssssssssssss",
        "cccccccssccccccc",
        "cccccccssccccccc",
        "cccccccssccccccc",
        "tttttttsstttttttt",
        "sttttttsstttttts",
        "sskkkkkkkkkkkkss",
        "sskkkkkkkkkkkkss",
        "cctttkkkkkktttcc",
        "cccsstkkkktsscc",
        "cccsstkkkktssccc",
        "cccsstkkkktssccc",
        "ssssstkkkktsssss",
        "ssssttttttttssss"]
CORES = {"s": S, "c": SC, "t": ST, "k": "100b07"}


def monta(A):
    c, p = A.caixa, A.par
    # ---- elmo pequeno de pedra, sem enfeite: viseira funda
    c("elmo", "head", (-4.3, 23.9, -4.3), (4.3, 32.3, 4.3), por(s1, north=desenho(ELMO, CORES)))
    c("elmo", "head", (-3.5, 32.3, -3.6), (3.5, 33.4, 3.6), s2)
    c("elmo", "head", (-1, 29.4, -5), (1, 32.8, -4.3), s2)                        # nervura
    p("elmo", "head", (-4.6, 29.2, -4.9), (-1, 30.6, -3.8), s3)                   # sobrancelha
    p("elmo", "head", (-4.55, 24, -4.8), (-2.6, 28, -4.25), s4)                   # faces
    # ---- arcos de bronze que sobem ao lado do elmo
    p("peito", "body", (-7.5, 22.5, -4.9), (-4.95, 30.2, -2.2), bronze(3, 5))
    p("peito", "body", (-7.3, 29, -2.3), (-5.05, 30.8, 2.3), br2)
    p("peito", "body", (-7.5, 22.5, 2.2), (-4.95, 30.2, 4.9), bronze(4, 5))
    # ---- peito: fenda ao fundo e duas metades de pedra empilhada
    c("peito", "body", (-4.6, 13.6, -3), (4.6, 23.6, 2.8), por(s3, north=forro))
    fenda = por(s3, north=desenho(FENDA, AMBAR, "yao"), up=forro, down=forro, east=forro, west=forro)
    c("peito", "body", (-3.2, 14, -3.7), (3.2, 23.2, -3.05), fenda)
    for x, de_y, ate_y, z, t in ((-1.6, 21.4, 23.9, -4.7, s2), (-1.8, 19.6, 21.6, -5.3, s1), (-2.6, 17.2, 19.8, -5.0, s2), (-1.5, 15.8, 17.4, -4.4, s4)):
        c("peito", "body", (-(6.5 - (de_y % 3) * .12) if de_y > 17 else -5, de_y, z), (x, ate_y, -2.8 + (z % 1) * .2), t)
    for x, de_y, ate_y, z, t in ((1.7, 21.2, 23.8, -4.75, s1), (2.3, 19.2, 21.4, -5.25, s2), (1.7, 17, 19.4, -5.05, s1), (1, 15.6, 17.2, -4.45, s3)):
        c("peito", "body", (x, de_y, z), (6.5 - (de_y % 3) * .12 if de_y > 16.5 else 5, ate_y, -2.85 + (z % 1) * .2 + (.12 if de_y == 17 else 0)), t)
    # costas em três fiadas
    c("peito", "body", (-6.5, 19.8, 2.6), (6.5, 24.1, 4.6), s1)
    c("peito", "body", (-5.8, 17, 2.65), (5.8, 19.9, 5), s2)
    c("peito", "body", (-4.9, 14.2, 2.55), (4.9, 17.1, 4.2), s3)
    c("peito", "body", (-6.9, 22.6, 4.4), (6.9, 24.6, 5.4), bronze(10))               # cinta das costas
    # cinturão de bronze
    c("peito", "body", (-5.4, 12.2, -4), (5.4, 14.6, 3.8), br)
    c("peito", "body", (-2.3, 11.6, -4.7), (2.3, 14.9, -3.9), bronze(5, 4))
    # ---- ombros: três fiadas de blocos e uma cinta de bronze
    p("peito", "rightArm", (-11.6, 20.2, -4.2), (-3.9, 23.4, 4.2), pedra(S, 10))
    p("peito", "rightArm", (-12, 23.2, -3.9), (-7.05, 26.2, 3.9), pedra(SC, 11))
    p("peito", "rightArm", (-7.6, 23.3, -3.6), (-4.9, 26.8, 3.6), pedra(SE, 12))
    p("peito", "rightArm", (-11.1, 26, -3.1), (-6.2, 28.2, 3.1), pedra(S, 13))
    p("peito", "rightArm", (-12.4, 21.8, -4.6), (-7.2, 23.6, 4.6), bronze(6))
    p("peito", "rightArm", (-10.6, 18.9, -3.4), (-4.2, 20.4, 3.4), pedra(SE, 14))
    # braço fino de couro e antebraço enorme
    p("peito", "rightArm", (-8.2, 15.5, -2.4), (-3.7, 19.2, 2.4), forro)
    p("peito", "rightArm", (-11.3, 11.6, -3.5), (-3.9, 16, 3.5), pedra(S, 15))
    p("peito", "rightArm", (-10.4, 15.9, -3.2), (-4.4, 17, 3.2), pedra(SC, 16))
    p("peito", "rightArm", (-11.8, 14.1, -4), (-3.72, 15.5, 4), bronze(7))
    p("peito", "rightArm", (-11.6, 11.2, -3.85), (-3.74, 12.5, 3.85), bronze(8))
    p("peito", "rightArm", (-10.6, 8.6, -2.9), (-6.2, 11.3, 2.9), pedra(SC, 17, 3, 4))
    # ---- calca: couro escuro e escarcelas de pedra
    c("calca", "body", (-4.4, 11.4, -2.5), (4.4, 12.6, 2.5), forro)
    c("calca", "rightLeg", (-4.2, .4, -2.35), (.15, 12.1, 2.35), forro)
    c("calca", "leftLeg", (-.15, .4, -2.3), (4.2, 12.05, 2.3), forro)
    c("calca", "body", (-1.9, 9.6, -3.5), (1.9, 12.4, -2.7), s3)
    p("calca", "saia_r", (-5.2, 9, -4), (-2.3, 12.6, -2.6), pedra(SC, 20, 3, 4))
    p("calca", "saia_r", (-6, 9.2, -3), (-4.4, 12.8, 3), pedra(S, 21, 3, 4), [0, 0, -8], [-4.6, 12.8, 0])
    p("calca", "saia_r", (-4.9, 9.2, 2.6), (-.4, 12.5, 3.9), pedra(SE, 22, 3, 4))
    # ---- botas: pilar de pedra, joelheira e cinta de bronze
    p("bota", "rightLeg", (-4.9, 0, -2.9), (-.65, 5.2, 2.9), pedra(S, 30))
    p("bota", "rightLeg", (-5.1, 5, -3.1), (-.55, 6.8, 3.1), bronze(9))
    p("bota", "rightLeg", (-4.3, 5.8, -4.1), (-1.3, 8.4, -2.5), pedra(SC, 31, 3, 4))
    p("bota", "rightLeg", (-5, 0, -4.7), (-.6, 2, -2.9), pedra(SC, 32, 3, 4))
    p("bota", "rightLeg", (-4.6, 2, -3.9), (-.9, 3.2, -2.8), pedra(S, 33, 3, 4))
