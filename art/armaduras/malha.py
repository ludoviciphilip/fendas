"""Malha: guarda de vigia. Chapéu de ferro de aba larga, acolchoado claro cruzado de correias e saia de malha."""
from kit import *

F, FE, FC = "4e4d4b", "3b3a39", "65635f"       # ferro do chapéu e das peças
PANO, TIRA, BARRA = "a2957b", "382820", "4a3b2c"  # acolchoado, correia, orla de couro
ESC = "241d18"                                  # roupa de baixo


ARGOLA = ("LLLd", "MddS", "kkkk")                    # meia argola: arco aceso, pernas (a da direita na sombra), vinco entre fileiras
LUZ = {"L": .26, "M": .06, "S": -.16, "k": -.30, "d": -.40}


def anel(base="66625b", orla=None, fundo=0, semente=0, lados=True):
    """cota de malha: fileiras de meias argolas, cada fileira deslocada de meia argola; `orla` = debrum de couro nas bordas e na barra"""
    c, o = hexc(base), hexc(orla) if orla else None
    def p(f, u, v, W, H):
        if f == "down" and fundo: return None
        corte = 0
        if fundo and f not in ("up", "down"):
            corte = round(acaso("a", semente, u // 3) * fundo)
            if v >= H - corte: return None
        fila, j = divmod(v, 3); x = u + fila * 2
        ponto = ARGOLA[j][x % 4]
        r = acaso("m", semente, W, fila, x // 4)          # a argola inteira muda de tom, nunca um pixel solto
        col = tom(tom(c, .07 if r > .8 else -.09 if r < .18 else 0), LUZ[ponto])
        if r < .05 and ponto in "LMS": col = tom(hexc("5c4636"), LUZ[ponto] * .5)   # uma ou outra argola enferrujada
        if f == "up": col = tom(col, .08)
        if v > H * .7: col = tom(col, -.10)
        if o and f not in ("up", "down") and (v >= H - corte - 2 or (lados and f in ("north", "south") and (u < 1 or u >= W - 1))):
            col = tom(o, -.35 if v == H - corte - 1 else -.1)
        return col
    return p


def acolchoado(h, passo_u=4, passo_v=5):
    """gomos costurados: risco escuro em grade e luz no alto de cada gomo"""
    c = hexc(h)
    def p(f, u, v, W, H):
        a, b = u % passo_u, v % passo_v
        col = tom(c, -.30) if a == passo_u - 1 or b == passo_v - 1 else tom(c, .10) if b == 0 else c
        if acaso("q", f, u // 3, v // 2, W) < .2: col = tom(col, -.10)
        return _sombra(col, f, v, H)
    return p


def _sombra(col, f, v, H):
    return tom(col, .12) if f == "up" else tom(col, -.35) if f == "down" else tom(col, -.14) if v > H * .72 else col


def pernas(c, peca, de, ate, tinta):
    """forro das duas pernas até passar do meio (a skin não aparece andando); o esquerdo .07 maior, para não piscar"""
    c(peca, "rightLeg", de, ate, tinta)
    c(peca, "leftLeg", (-ate[0], de[1] + .05, de[2] - .07), (-de[0], ate[1] + .05, ate[2] + .07), tinta)


def monta(A):
    c, p = A.caixa, A.par
    ferro, ferro2, ferro3 = placa(F, "4a3c30", .06), placa(FE, "4a3c30", .08, 3), placa(FC, None, 0, 5)
    gomo, couro_t, roupa = acolchoado(PANO), couro(TIRA), pano(ESC, 5)
    fio = couro(TIRA, "57402f")
    sombra = lambda f, u, v, W, H: hexc("050403") if v < H * .66 else hexc("17100b")
    # ---- chapéu de ferro: aba larga, copa em degraus e crista
    c("elmo", "head", (-6.3, 28.9, -6.4), (6.3, 30, 6.4), ferro2)
    c("elmo", "head", (-5.6, 29.95, -5.7), (5.6, 30.5, 5.7), ferro3)
    c("elmo", "head", (-4.75, 30.4, -4.75), (4.75, 33.5, 4.75), ferro)
    c("elmo", "head", (-4.1, 33.5, -4.1), (4.1, 34.6, 4.1), ferro)
    c("elmo", "head", (-3, 34.6, -3), (3, 35.2, 3), ferro2)
    c("elmo", "head", (-.75, 30.3, -5.15), (.75, 34.8, -4.6), ferro3)             # crista na testa
    c("elmo", "head", (-.75, 35.15, -4.3), (.75, 35.7, 4.3), ferro3)
    c("elmo", "head", (-.75, 30.3, 4.6), (.75, 34.8, 5.15), ferro3)
    # ---- coifa de malha: rosto no escuro
    c("elmo", "head", (-4.4, 23.9, -4.35), (4.4, 29, 4.4), por(anel(), north=sombra))
    p("elmo", "head", (-4.9, 23.8, -4.9), (-3.3, 29.12, -3.6), anel("5c5952"))
    p("elmo", "head", (-4.95, 23.6, -5.1), (-3.2, 25.3, -3.7), ferro3)             # queixeiras
    c("elmo", "head", (-4.8, 23.7, -3.5), (4.8, 27.6, 4.9), anel("5c5952", BARRA, lados=False))   # aba da coifa, rematada em couro
    # ---- gibão acolchoado, correias em X (frente e costas), ombros e cintos
    c("peito", "body", (-4.5, 14.2, -2.6), (4.5, 24.2, 2.6), gomo)
    c("peito", "body", (-.55, 15.5, -3.0), (.55, 23.6, -2.55), desenho(["aa", "bb", "aa", "aa", "bb", "aa"], {"a": "57493a", "b": "2c2019"}))
    c("peito", "body", (-2.6, 23.4, -3.2), (2.6, 24.6, 3.2), roupa)
    for z, dz, prof in ((-3.55, -3.0, 0), (2.95, 3.5, 0)):
        pz = (z + dz) / 2
        c("peito", "body", (-.75, 14.9, z), (.75, 25.1, dz), fio, [0, 0, 44], [0, 19.6, pz])
        c("peito", "body", (-.75, 14.9, z - .1), (.75, 25.1, dz - .1) , fio, [0, 0, -44], [0, 19.6, pz])
        c("peito", "body", (-4.75, 17.1, z + .15), (4.75, 18.4, dz - .15), couro_t)
    fivela = desenho(["aaaa", "a..a", "aaaa"], {"a": "8b8a85"}, base=couro_t)
    c("peito", "body", (.2, 19.6, -4.1), (2.3, 21.4, -3.55), fivela, [0, 0, 44], [0, 19.6, -3.3])
    c("peito", "body", (-4.75, 14.4, -3.3), (4.75, 15.9, 3.3), fio)
    c("peito", "body", (-4.95, 12.9, -3.5), (4.95, 14.35, 3.5), couro("403024"), [0, 0, -3], [0, 13.6, 0])
    c("peito", "body", (-.7, 14.1, -3.9), (1.3, 16.2, -3.35), desenho(["aaaa", "a...", "aaa.", "a...", "aaaa"], {"a": "96948e"}, base=couro_t))
    c("peito", "body", (1.6, 10.9, -3.85), (2.9, 15.4, -3.4), couro_t)             # ponta do cinto pendurada
    p("peito", "rightArm", (-5.6, 20.2, -3.05), (-3.95, 24.6, 3.05), couro_t)    # alças dos ombros
    p("peito", "rightArm", (-8.6, 15.7, -2.55), (-3.7, 24.35, 2.55), gomo)
    p("peito", "rightArm", (-9.2, 15, -3.15), (-3.58, 16.4, 3.15), ferro)
    p("peito", "rightArm", (-8.95, 11.9, -2.9), (-3.78, 15.1, 2.9), placa(FE, "4a3c30", .2, 9))
    p("peito", "rightArm", (-8.6, 11.3, -2.55), (-4, 12, 2.55), couro(BARRA))
    p("peito", "rightArm", (-9.25, 12.1, -1.3), (-8.9, 14.4, 1.3), ferro3)
    # ---- calça: cintura, saia de malha aberta na frente
    c("calca", "body", (-4.4, 11.6, -2.45), (4.4, 14.1, 2.45), anel())
    pernas(c, "calca", (-4.2, .4, -2.25), (.32, 12.1, 2.25), roupa)
    saia = anel("6a665e", BARRA, 1, 2)
    p("calca", "saia_r", (-4.9, 7.8, -3.15), (-1.55, 13.3, -2.6), saia, [0, 0, -5], [-1.55, 13.3, -2.9])
    p("calca", "saia_r", (-1.65, 11.3, -3.0), (-.05, 13.3, -2.65), anel("5a564f", BARRA))
    p("calca", "saia_r", (-5.15, 7.9, -2.75), (-4.45, 13.2, 2.75), anel("605c55", BARRA, 1, 4))
    p("calca", "saia_r", (-4.9, 7.85, 2.6), (.02, 13.3, 3.1), anel("605c55", BARRA, 1, 6, False))
    # ---- joelheira quadrada, caneleira presa por correias, sapato de ferro
    pernas(c, "bota", (-4.3, .15, -2.4), (.38, 6, 2.4), roupa)
    p("bota", "rightLeg", (-4.5, .9, -2.75), (-.45, 5.6, 2.75), placa("4a4947", "6e6a62", .2, 11))
    p("bota", "rightLeg", (-4.65, 4.5, -2.9), (-.35, 5.4, 2.9), couro_t)
    p("bota", "rightLeg", (-4.65, 2, -2.9), (-.35, 2.8, 2.9), couro_t)
    p("bota", "rightLeg", (-4.55, 6, -2.65), (-.3, 6.9, 2.65), couro_t)
    p("bota", "rightLeg", (-4, 5, -3.7), (-1, 8, -2.5), ferro3)
    p("bota", "rightLeg", (-3.4, 5.6, -4.05), (-1.6, 7.4, -3.6), ferro)
    p("bota", "rightLeg", (-4.6, 0, -4.2), (-.4, 1.7, 2.8), ferro)
    p("bota", "rightLeg", (-4.2, 1.6, -3.5), (-.8, 2.3, -2.6), ferro3)
