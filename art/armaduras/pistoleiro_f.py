"""Pistoleira, corte feminino: cartola preta com engrenagens, um monóculo turquesa aceso no olho esquerdo (x positivo),
casaco-corpete marrom com cartucheira atravessada, punhos de latão e saia preta de babados aberta na frente sobre a calça.
Saia longa: as costas ficam em `cauda` (tronco) e os lados em saia_r/saia_l; quem usa anda com a passada curta."""
import math
from kit import *

C, CE, CC, CP = "44291c", "2e1c14", "5d3b27", "1a100b"            # couro marrom: meio, sombra, luz, vinco
L, LE, LC = "a5823f", "6e5429", "d2b066"                          # latão
N, NE, NC = "282522", "1b1917", "3b3632"                          # pano preto
G, GE = "4b4743", "33302e"                                        # chapa escura dos ombros
TUR = "42c9b0"
CORES = {"o": L, "O": LC, "e": LE, "k": "0e0b09", "t": TUR, "T": "c9fff0", "c": C, "d": CE, "n": NE}


def couro_(cor, semente=0):
    c = hexc(cor)
    def t(f, u, v, W, H):
        r = acaso("p", semente, f, (u + v // 3) // 3, v // 3)
        col = tom(c, .07) if r > .76 else tom(c, -.11) if r < .24 else c
        if f == "up": col = tom(col, .14)
        elif f == "down": col = tom(col, -.4)
        if W > 3 and H > 3:
            if v == H - 1 or u in (0, W - 1): col = tom(col, -.45)
            elif v == 0: col = tom(col, .18)
        return col
    return t


def latao(f, u, v, W, H):
    c = hexc(L)
    if f == "up": return hexc(LC)
    if f == "down": return hexc(LE)
    if v == 0 or u == 0: return hexc(LC)
    if v == H - 1 or u == W - 1: return hexc(LE)
    if W >= 5 and H >= 4 and u in (1, W - 2) and v in (1, H - 2): return tom(hexc(LC), .4)
    return tom(c, -.14) if acaso("l", W, H, u // 2, v // 2) > .76 else c


def babado(cor, sem=0, dente=2):
    """babado franzido: gomos verticais, sombra de quem está por cima e barra clara ondulada"""
    c = hexc(cor)
    def t(f, u, v, W, H):
        if f == "down": return None
        if f == "up": return tom(c, -.05)
        k = (u + sem) % 6
        onda = 0 if k in (1, 2, 3) else 1
        fim = H - onda * dente // 2 - (1 if acaso("b", sem, (u + sem) // 6) > .7 else 0)
        if v >= fim: return None
        col = tom(c, .10) if k in (1, 2) else tom(c, -.30) if k == 5 else tom(c, -.10) if k == 4 else c
        if v < 2: col = tom(col, -.38)
        elif v >= fim - 2: col = tom(col, .09)
        return col
    return t


def calca_(f, u, v, W, H):
    c = hexc("4e3122")
    if f in ("up", "down"): return tom(c, -.2)
    col = tom(c, .09) if 1 <= u % 9 <= 2 else tom(c, -.22) if u % 9 == 0 else c
    if v % 11 == 10: col = tom(col, -.2)
    return col


def renda(cor):
    c = hexc(cor)
    def t(f, u, v, W, H):
        if f in ("up", "down"): return tom(c, -.1)
        a, b = u % 6, (v + u // 6 * 3) % 5
        if (a, b) == (2, 2): return tom(c, .24)
        if (a, b) in ((5, 0), (5, 4), (0, 4)): return None
        return tom(c, -.14) if (u + v) % 2 else c
    return t


def corpete(f, u, v, W, H):
    c = hexc(C)
    if f == "up": return tom(c, .14)
    if f == "down": return tom(c, -.4)
    m = abs(u - (W - 1) / 2)
    if f == "south" and m < 1.6: return hexc(LE) if (v + int(m)) % 3 == 0 else tom(c, -.42)
    k = int(m + .5) % 4
    col = tom(c, .14) if k == 3 else tom(c, -.34) if k == 0 and m > 1 else c
    if f == "north" and m < 2: col = hexc(CE) if m > 1 else tom(c, .06)
    if v >= H - 2: col = tom(col, -.2)
    return col


ENGRENAGEM = ["   O O   ", " OOOOOOO ", " OOeeeOO ", "OOOekeOOO", " OOeeeOO ", " OOOOOOO ", "   O O   "]
JOIA = ["  OOOO  ", " OeeeeO ", "OetTTteO", "OettTteO", " OeeeeO ", "  oooo  "]
LENTE = ["  OOOOOO  ", " OOeeeeOO ", "OOetTTtteO", "OeTTTtttee", "OeTTtttteo", "OetttttteO", "OOeettteoo", " oOeeeeoo ", "  oooooo  "]
MOSTRADOR = [" OOOO ", "OekkeO", "OkOkkO", "OkkTkO", "OekkeO", " oooo "]


def monta(A):
    c, p = A.caixa, A.par
    vazio = lambda f, u, v, W, H: None
    arte = lambda linhas, fundo=vazio, brilho="": por(fundo, north=desenho(linhas, CORES, brilho), south=desenho(linhas, CORES, brilho))

    # ---- elmo: cartola com aba larga, fita, engrenagens e o monóculo
    feltro = couro_(N, 3)
    c("elmo", "head", (-6.0, 31.55, -6.0), (6.0, 32.85, 6.0), por(feltro, up=couro_(NC, 4)))
    p("elmo", "head", (-6.7, 32.0, -4.8), (-5.95, 33.25, 4.8), feltro)
    c("elmo", "head", (-4.85, 32.85, -4.85), (4.85, 34.9, 4.85), couro_(C, 5))                  # fita
    c("elmo", "head", (-4.75, 34.9, -4.75), (4.75, 37.2, 4.75), feltro)
    c("elmo", "head", (-5.0, 37.2, -5.0), (5.0, 38.4, 5.0), por(feltro, up=couro_(NC, 6)))
    c("elmo", "head", (-3.6, 32.7, -5.45), (-.5, 35.3, -4.9), arte(JOIA, brilho="tT"))
    c("elmo", "head", (1.0, 32.6, -5.5), (4.6, 35.6, -4.95), arte(ENGRENAGEM))
    c("elmo", "head", (3.2, 35.0, -5.35), (5.4, 37.2, -4.9), arte(ENGRENAGEM))
    c("elmo", "head", (4.9, 33.0, -3.6), (5.45, 36.2, -.6), por(vazio, east=desenho(ENGRENAGEM, CORES), west=desenho(ENGRENAGEM, CORES)))
    # monóculo: aro de latão grosso e lente acesa, haste até a têmpora e corrente
    c("elmo", "head", (.55, 26.4, -5.45), (4.15, 30.0, -4.8), por(latao, north=desenho(LENTE, CORES, "T"), south=desenho(LENTE, CORES)))
    c("elmo", "head", (1.45, 27.3, -5.75), (3.25, 29.1, -5.4), por(liso(LE, False), north=brilha(TUR, "a9f5e2")))
    c("elmo", "head", (4.1, 27.9, -5.2), (5.1, 28.6, -4.75), latao)
    c("elmo", "head", (4.7, 27.7, -4.9), (5.1, 31.7, -3.9), latao)
    c("elmo", "head", (4.75, 24.4, -4.6), (5.0, 27.9, -4.1), por(vazio, east=desenho(["Oo", "  ", "oO"] * 3, CORES), west=desenho(["Oo", "  ", "oO"] * 3, CORES), north=latao))

    # ---- peito: colo de tule, casaco-corpete, gola, cartucheira e cinto
    c("peito", "body", (-4.33, 19.8, -2.33), (4.33, 24.2, 2.33), renda("2a1c18"))
    c("peito", "body", (-4.45, 12.9, -2.55), (4.45, 20.4, 2.55), corpete)
    p("peito", "body", (-4.3, 18.3, -3.45), (-.35, 21.3, -2.5), couro_(C, 8))                   # busto
    p("peito", "body", (-4.6, 19.8, -2.8), (-2.3, 24.4, 2.8), couro_(CE, 9))                    # ombreiras do corpete
    p("peito", "body", (-2.55, 21.0, -3.0), (-1.55, 24.0, -2.4), couro_(CC, 10), [0, 0, -14], [-2, 21, -2.7])   # lapelas
    c("peito", "body", (-3.1, 23.2, -2.95), (3.1, 24.55, 2.95), couro_(NE, 11))                 # gola
    c("peito", "body", (-.55, 13.6, -3.0), (.55, 18.6, -2.5), por(couro_(CE), north=desenho(["cc", "Oo", "cc", "cc", "Oo", "cc", "cc", "Oo"], CORES)))
    c("peito", "body", (-4.75, 13.0, -2.95), (4.75, 14.5, 2.95), couro_(NE, 12))                # cinto
    c("peito", "body", (-1.3, 12.6, -3.55), (1.3, 14.9, -2.9), por(latao, north=desenho(["OOOOO", "OeeeO", "Oekeo", "Oeeeo", "Ooooo"], CORES)))
    c("peito", "body", (-4.3, 13.0, -3.75), (-1.5, 15.8, -3.0), arte(ENGRENAGEM))
    # cartucheira: do ombro esquerdo (x+) ao quadril direito, na frente; alça lisa nas costas
    c("peito", "body", (-6.3, 18.3, -3.9), (6.3, 19.7, -3.45), couro_(CE, 13), [0, 0, 43], [0, 19.0, -3.7])
    bala = desenho(["OOOO", "OOeO", "oooe", "kkkk", "oooe", "eeee"], CORES)
    cs, sn = math.cos(math.radians(43)), math.sin(math.radians(43))
    for i, d in enumerate((-4.5, -3.0, -1.5, 0, 1.5, 3.0, 4.5)):
        x, y = d * cs, 19.0 + d * sn
        c("peito", "body", (x - .55, y - 1.05, -4.55 - .02 * i), (x + .55, y + 1.05, -3.85), por(latao, north=bala), [0, 0, 43], [x, y, -4.2])
    c("peito", "body", (-6.0, 18.3, 3.0), (6.0, 19.7, 3.45), couro_(CE, 14), [0, 0, -43], [0, 19.0, 3.2])
    c("peito", "body", (-4.6, 21.9, -4.05), (-2.5, 24.0, -3.2), arte(MOSTRADOR, latao, "T"))        # broche

    # ombros: direito em chapa escura de duas voltas; esquerdo de latão
    c("peito", "rightArm", (-9.2, 22.6, -3.0), (-4.2, 25.0, 3.0), couro_(G, 15))
    c("peito", "rightArm", (-9.7, 20.3, -2.8), (-6.0, 22.9, 2.8), couro_(GE, 16))
    c("peito", "rightArm", (-9.45, 22.3, -3.15), (-4.0, 22.95, 3.15), couro_(CC, 17))
    c("peito", "leftArm", (4.2, 22.7, -3.0), (9.2, 25.1, 3.0), latao)
    c("peito", "leftArm", (6.2, 20.6, -2.8), (9.65, 22.9, 2.8), couro_(G, 18))
    c("peito", "leftArm", (4.6, 25.0, -2.4), (7.8, 25.7, 2.4), couro_(LE, 19))
    # mangas compridas, punho de latão alto com tiras
    p("peito", "rightArm", (-8.35, 16.4, -2.35), (-3.7, 24.1, 2.35), couro_(CE, 20))
    p("peito", "rightArm", (-8.65, 13.0, -2.6), (-3.68, 16.6, 2.6), latao)
    p("peito", "rightArm", (-8.8, 16.1, -2.75), (-3.66, 17.0, 2.75), couro_(NE, 21))
    p("peito", "rightArm", (-8.6, 12.4, -2.5), (-3.72, 13.3, 2.5), couro_(CC, 22))
    c("peito", "rightArm", (-9.35, 13.6, -1.6), (-8.7, 16.2, 1.6), por(vazio, east=desenho(ENGRENAGEM, CORES), west=desenho(ENGRENAGEM, CORES)))

    # ---- calça: justa e marrom, correia de coxa, e a saia de babados aberta na frente
    c("calca", "body", (-4.4, 11.4, -2.45), (4.4, 13.3, 2.45), calca_)
    p("calca", "rightLeg", (-4.25, .4, -2.32), (.14, 12.2, 2.32), calca_)
    c("calca", "rightLeg", (-4.5, 8.2, -2.62), (.2, 9.4, 2.6), couro_(NE, 23))
    c("calca", "rightLeg", (-3.3, 8.0, -3.0), (-1.3, 9.7, -2.55), por(latao, north=desenho(["OOOO", "OkkO", "OkkO", "oooo"], CORES)))
    # cada anel: (topo, barra, meia-largura, fundo, onde a frente começa, cor)
    aneis = ((12.9, 9.9, 6.0, 3.7, 2.7, N), (10.7, 7.7, 6.9, 4.5, 3.1, "3a2b22"), (8.5, 5.5, 7.7, 5.4, 3.9, N),
             (6.3, 3.5, 8.5, 6.4, 4.6, "3a2b22"), (4.3, 1.9, 9.3, 7.3, 5.3, NC))
    for i, (y1, y0, m, z, x0, cor) in enumerate(aneis):
        zi = aneis[i - 1][3] - .7 if i else 2.55
        # costas (tronco): pano do anel e a faixa de dentro que liga ao anel de cima
        c("calca", "cauda", (-m + .05, y0, z - .65), (m - .05, y1, z), babado(cor, 2 * i))
        c("calca", "cauda", (-m + .5, y1 - .55, 2.5 if i < 2 else zi - .3), (m - .5, y1 - .1, z - .4), liso(NE, False))
        # lados, um em cada perna, um pouco inclinados para fora
        p("calca", "saia_r", (-m, y0 + .05, -2.7 - .12 * i), (-m + .7, y1 - .06, z - .4), babado(cor, 3 * i + 1))
        p("calca", "saia_r", (-m + .5, y1 - .65, -2.6 - .1 * i), (-(4.3 + .1 * i), y1 - .15, 2.6), liso(NE, False))
        # retorno da frente: a abertura alarga para baixo
        p("calca", "saia_r", (-m - .08, y0 + .1, -3.3 - .14 * i), (-x0, y1 - .12, -2.65 - .14 * i), babado(cor, 3 * i + 4), [0, 0, -4], [-m, y1, -3])
    # debrum marrom das bordas da abertura
    p("calca", "saia_r", (-3.45, 7.8, -3.85), (-2.6, 12.8, -3.4), couro_(CC, 24), [0, 0, -9], [-2.9, 12.8, -3.5])
    p("calca", "saia_r", (-6.0, 10.9, -3.95), (-3.0, 13.25, -3.45), rasgado(couro_(CE, 31), 2, 3, 3), [0, 0, -9], [-4.5, 13.2, -3.7])   # aba do casaco no quadril

    # ---- botas altas com tiras, fivelas e solado em degraus
    p("bota", "rightLeg", (-4.45, 1.2, -2.6), (-.1, 7.2, 2.6), couro_(N, 25))
    p("bota", "rightLeg", (-4.65, 6.4, -2.8), (-.08, 7.7, 2.8), couro_(NC, 26))
    p("bota", "rightLeg", (-4.6, 4.5, -2.75), (-.07, 5.2, 2.75), couro_(C, 27))
    p("bota", "rightLeg", (-4.62, 2.5, -2.77), (-.06, 3.2, 2.77), couro_(C, 28))
    p("bota", "rightLeg", (-4.85, 4.2, -1.2), (-4.55, 5.5, .2), latao)
    p("bota", "rightLeg", (-4.5, .7, -3.6), (-.12, 2.1, -2.4), couro_(N, 29))
    p("bota", "rightLeg", (-4.55, .05, -4.3), (-.1, 1.0, 2.7), couro_(NE, 30))
