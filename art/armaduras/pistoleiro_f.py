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


def babado(cor, sem=0, dente=3):
    """babado franzido: pregas em pé de larguras desiguais, barra em ondas e um fio claro na beirada"""
    c = hexc(cor)
    pregas = []
    while len(pregas) < 80:
        n = 2 + int(acaso("w", sem, len(pregas)) * 4)
        pregas += [(i, n) for i in range(n)]
    def t(f, u, v, W, H):
        if f == "down": return None
        if f == "up": return tom(c, -.05)
        i, n = pregas[(u + sem) % 80]
        fim = H - (1 if i == 0 and dente > 1 else 0) - int(acaso("h", sem, (u + sem) // 5) * dente)
        if v >= fim: return None
        col = tom(c, .14) if i == n // 2 else tom(c, -.36) if i == 0 else c
        if v < 2: col = tom(col, -.25)
        elif v == fim - 1: col = tom(c, .07)
        return col
    return t


def calca_(f, u, v, W, H):
    c = hexc("7a4a2c")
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
    """barbatanas, ilhós e a cintura desenhada: os lados escurecem em curva até o cinto"""
    c = hexc(C)
    if f == "up": return tom(c, .14)
    if f == "down": return tom(c, -.4)
    m, y = abs(u - (W - 1) / 2), 20.4 - (v + .5) / 2
    aperto = max(0, 1 - abs(y - 14.8) / 4.2)
    if f == "south" and m < 1.6: return hexc(LE) if (v + int(m)) % 3 == 0 else tom(c, -.42)
    if f in ("north", "south"):
        meia = (W - 1) / 2 - aperto * 4.4
        if m > meia: return hexc("120c0a")
        if m > meia - 1.2: return hexc("8a5c3c")
        k = int(m + .5) % 4
        col = tom(c, .16) if k == 3 else tom(c, -.3) if k == 0 and m > 1 else c
        if f == "north" and m < 2: col = hexc(CE) if m > 1 else tom(c, .06)
        return col
    return hexc("160f0c") if aperto > .4 else tom(c, -.15)


def bala(f, u, v, W, H):
    """cartucho: ponta de cobre em bico, virola e estojo de latão"""
    if f == "down": return hexc(LE)
    if f == "up": return hexc("d27a48")
    lado = f != "north"
    if v < H * .36:
        if v == 0 and u == W - 1: return None
        col = hexc("c4683a") if u == 0 else hexc("9a4a28")
        if v == 0: col = hexc("e8956a")
    elif v < H * .36 + 1: return hexc("120c08")
    elif v >= H - 1: col = hexc(LE)
    else: col = hexc("e8c877") if u == 0 else hexc(L)
    return tom(col, -.25) if lado else col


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
    c("peito", "body", (-4.55, 13.1, -2.85), (4.55, 14.5, 2.85), couro_("b8895a", 12))         # cinto claro
    c("peito", "body", (-1.3, 12.7, -3.45), (1.3, 14.9, -2.8), por(latao, north=desenho(["OOOOO", "OeeeO", "Oekeo", "Oeeeo", "Ooooo"], CORES)))
    # cartucheira: alça quase preta e balas separadas, com vão entre uma e outra
    c("peito", "body", (-6.3, 18.45, -3.85), (6.3, 19.55, -3.45), liso("17100c"), [0, 0, 43], [0, 19.0, -3.7])
    cs, sn = math.cos(math.radians(43)), math.sin(math.radians(43))
    for i, d in enumerate((-4.2, -2.1, 0, 2.1, 4.2)):
        x, y = d * cs, 19.0 + d * sn
        c("peito", "body", (x - .55, y - 1.5, -4.55 - .02 * i), (x + .55, y + 1.7, -3.8), bala, [0, 0, 43], [x, y, -4.2])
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
    p("peito", "rightArm", (-8.35, 13.0, -2.4), (-3.7, 16.4, 2.4), latao)
    p("peito", "rightArm", (-8.35, 16.3, -2.43), (-3.7, 17.0, 2.43), couro_(NE, 21))
    p("peito", "rightArm", (-8.33, 12.3, -2.42), (-3.71, 13.2, 2.42), couro_(CC, 22))

    # ---- calça marrom, correia de coxa e a saia: quatro babados de barras desiguais, curtos na frente e longos atrás
    c("calca", "body", (-4.4, 11.4, -2.45), (4.4, 13.3, 2.45), calca_)
    p("calca", "rightLeg", (-4.22, .4, -2.32), (.14, 12.2, 2.32), calca_)
    c("calca", "rightLeg", (-4.4, 9.0, -2.5), (.18, 9.9, 2.5), couro_(NE, 23))
    c("calca", "rightLeg", (-3.0, 8.8, -2.85), (-1.2, 10.1, -2.45), por(latao, north=desenho(["OOOO", "OkkO", "OkkO", "oooo"], CORES)))
    # o primeiro babado nasce logo abaixo do cinto, colado no quadril, dos lados e atrás
    for osso, s, barra, sem in (("saia_r", -1, 9.5, 41), ("saia_l", 1, 9.9, 47)):
        x0, x1 = sorted((s * 4.3, s * 6.9))
        c("calca", osso, (x0, barra, -3.05), (x1, 12.75, 3.3), babado("514741", sem, 2), [0, 0, s * 9], [s * 4.5, 12.75, 0])
    c("calca", "cauda", (-6.5, 9.3, 2.6), (6.5, 12.7, 4.15), babado("514741", 53, 2))
    # de cima para baixo: (topo, barra da direita, barra da esquerda, meia-largura, fundo, inclinação, cor)
    saias = ((12.6, 7.6, 8.8, 6.7, 4.3, 14, "34302d"), (11.0, 5.6, 4.6, 8.2, 5.2, 12, "4a2e1f"),
             (8.6, 2.6, 3.6, 9.2, 6.6, 9, N), (6.0, .9, 1.6, 10.0, 8.1, 5, "34302d"))
    for i, (y1, yr, yl, m, z, incl, cor) in enumerate(saias):
        for osso, s, y0, sem in (("saia_r", -1, yr, 5 * i + 1), ("saia_l", 1, yl, 5 * i + 3)):
            def bl(a, b, b0, b1, z0, z1, tinta, giro=None, pivo=None):
                x0, x1 = sorted((a * s, b * s))
                c("calca", osso, (x0, b0, z0), (x1, b1, z1), tinta, giro, pivo)
            zf = -(2.7 + .22 * i)
            # o lado: barra inclinada, alta na frente e baixa atrás
            bl(m - .6, m, y0 + .5, y1, zf, z - .7, babado(cor, sem, 2), [incl, 0, s * -3], [s * m, y1, 0])
            bl(4.3 + .12 * i, m - .5, y1 - .7 - .02 * i, y1 - .2, zf + .2, 2.6, liso(NE, False))
            # virada da frente, só por fora das pernas: a abertura fica com a largura do quadril
            bl(4.3 + .25 * i, m + .05, y0 + .9, y1 - .1, zf - .45, zf + .1, babado(cor, sem + 2, 2), [-4, 0, s * -6], [s * m, y1, zf])
            # a parte de trás, mais comprida, meio pano para cada lado para a barra não sair reta
            x0, x1 = sorted((s * .02, s * (m - .1 - .03 * i)))
            baixo = y0 - (1.6 if i < 3 else .55) + (.04 if s > 0 else 0)
            c("calca", "cauda", (x0, baixo, z - .55), (x1, y1 - .3, z), babado(cor, sem + 4, 3))
            c("calca", "cauda", (min(x0, x1) + (.0 if s > 0 else .4), y1 - .9, 2.5 if i == 0 else saias[i - 1][4] - .7),
              (max(x0, x1) - (.4 if s > 0 else .0), y1 - .5 - .03 * i, z - .4), liso(NE, False))
    # debrum marrom claro na borda da abertura
    p("calca", "saia_r", (-5.0, 9.4, -3.6), (-4.25, 12.9, -3.15), couro_("8a5c3c", 24), [0, 0, -9], [-4.6, 12.9, -3.4])

    # ---- botas pretas de cano alto, com punho claro, fivelas de latão e solado
    preto = couro_("1c1a1d", 25)
    p("bota", "rightLeg", (-4.4, 1.2, -2.55), (-.1, 8.0, 2.55), preto)
    p("bota", "rightLeg", (-4.6, 7.4, -2.75), (-.08, 8.7, 2.75), couro_("b8895a", 26))
    p("bota", "rightLeg", (-4.55, 5.0, -2.7), (-.07, 5.7, 2.7), couro_(CC, 27))
    p("bota", "rightLeg", (-4.57, 2.7, -2.72), (-.06, 3.4, 2.72), couro_(CC, 28))
    p("bota", "rightLeg", (-3.0, 4.8, -3.0), (-1.5, 5.9, -2.65), latao)
    p("bota", "rightLeg", (-3.0, 2.5, -3.02), (-1.5, 3.6, -2.67), latao)
    p("bota", "rightLeg", (-4.45, .7, -3.6), (-.12, 2.1, -2.4), preto)
    p("bota", "rightLeg", (-4.5, .05, -4.3), (-.1, 1.0, 2.65), couro_(NE, 30))
