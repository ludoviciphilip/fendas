"""Pistoleiro: tricórnio, óculos redondos, sobretudo de couro longo, placas de latão, bandoleira de cartuchos e mostradores.
Assimetrias como no concept, visto de frente: placa do peito à direita do personagem (-X), relógio e topo da bandoleira à esquerda (+X)."""
from kit import *

C, CE, CC, CP = "3f2a1d", "2a1b13", "56392a", "1a100b"       # couro marrom, sombra, luz, vinco
L, LE, LC = "96773f", "685029", "bb9c5b"                     # latão
P, PE = "25231f", "171614"                                   # pano escuro (rosto e calça)


def sobretudo(cor, semente=0):
    """couro grosso: manchas largas, vinco escuro na borda e costura clara no alto"""
    c = hexc(cor)
    def p(f, u, v, W, H):
        r = acaso("s", semente, f, (u + v // 3) // 3, v // 4)
        col = tom(c, .07) if r > .74 else tom(c, -.13) if r < .26 else c
        if f == "up": col = tom(col, .12)
        elif f == "down": col = tom(col, -.4)
        if W > 3 and H > 3:
            if v == H - 1 or u in (0, W - 1): col = tom(hexc(CP), 0)
            elif v == 0: col = tom(col, .14)
            elif (u == 1 or v == H - 2) and (u + v) % 2 == 0: col = tom(col, .09)
        return col
    return p


def chapa(semente=0, rebite=True):
    """latão fosco com rebites nos cantos"""
    base = placa(L, LE, .15, semente)
    def p(f, u, v, W, H):
        if rebite and W >= 5 and H >= 4 and u in (1, W - 2) and v in (1, H - 2): return tom(hexc(LC), .4)
        return base(f, u, v, W, H)
    return p


c1, c2, c3 = sobretudo(C, 1), sobretudo(CE, 2), sobretudo(CC, 3)
pn = couro(P)
lat = chapa(1, False)
vazio = lambda f, u, v, W, H: None
CORES = {"o": L, "O": LC, "e": LE, "k": "0b0908", "g": "34433f", "G": "8fa9a0", "w": "d8ccb0", "r": "9a3524", "c": C, "d": CE}
LENTE = [" OOOO ", "OekkeO", "okGGko", "okGgko", "oekkeo", " oooo "]
RELOGIO = [" OOOO ", "OwwkwO", "owwkwo", "owkkro", "eowweo", " eooe "]
ENGRENAGEM = [" o oo o ", "ooOOOOoo", " OoeeoO ", "oOekkeOo", "oOekkeOo", " OoeeoO ", "ooOOOOoo", " o oo o "]


def monta(A):
    c, p = A.caixa, A.par
    # ---- rosto coberto, óculos redondos
    c("elmo", "head", (-4.35, 23.9, -4.35), (4.35, 31, 4.35), pn)
    c("elmo", "head", (-4.55, 23.8, -4.6), (4.55, 26.6, 2), couro(PE))             # lenço
    c("elmo", "head", (-4.7, 28.2, -4.7), (4.7, 29, 4.7), couro(CE))              # tira dos óculos
    lente = por(vazio, north=desenho(LENTE, CORES))
    p("elmo", "head", (-3.8, 27.1, -5.25), (-.5, 30.3, -4.75), lente)
    c("elmo", "head", (-.55, 28.5, -5), (.55, 29.1, -4.75), lat)
    # ---- tricórnio: aba larga em degraus, três abas viradas com fio de latão
    def aba(f, u, v, W, H):
        if f == "down": return c2(f, u, v, W, H)
        if f == "up": return tom(hexc(LE), .1) if u < 1 or u >= W - 1 else c1(f, u, v, W, H)
        return tom(hexc(LE), 0) if v == 0 else c2(f, u, v, W, H)
    for x, z0, z1, y in ((7.6, 2, 6, 30.5), (5.9, -1.4, 2, 30.55), (4.1, -4.4, -1.4, 30.6), (2.1, -7, -4.4, 30.65)):
        c("elmo", "head", (-x, y, z0), (x, y + .8, z1), aba)
    c("elmo", "head", (-3.8, 31.3, -3.6), (3.8, 34.6, 3.8), c1)                   # copa
    c("elmo", "head", (-3, 34.6, -2.8), (3, 35.4, 3), c3)
    c("elmo", "head", (-4, 31.45, -3.8), (4, 32.45, 4), couro(CP, LE))              # fita
    fio = desenho(["OOOOOOOO"] + ["cccccccc"] * 4 + ["dddddddd"] * 2, CORES)
    borda = por(c2, north=fio, south=fio, east=fio, west=fio, up=liso(LE, False))
    # abas dos lados: abrem atrás e fecham no bico da frente
    p("elmo", "head", (-4.9, 31.1, -7.4), (-3.9, 32.3, -3.4), borda, [0, 31, 16], [-4.4, 31.2, -.6])   # bico baixo
    p("elmo", "head", (-4.9, 31.15, -3.4), (-3.9, 33.4, .4), borda, [0, 31, 16], [-4.4, 31.2, -.6])
    p("elmo", "head", (-4.9, 31.2, .4), (-3.9, 34.8, 6.2), borda, [0, 31, 16], [-4.4, 31.2, -.6])
    c("elmo", "head", (-7.6, 31.2, 5.2), (7.6, 35.4, 6.2), borda, [-18, 0, 0], [0, 31.2, 5.5])
    # ---- tronco: colete, botões, lapelas e gola alta
    c("peito", "body", (-4.4, 13.2, -2.5), (4.4, 24.1, 2.5), c2)
    colete = desenho(["ddddOddd", "dddddddd", "ddddOddd", "dddddddd", "ddddOddd", "dddddddd", "ddddOddd", "dddddddd"], CORES)
    c("peito", "body", (-2, 14.6, -3), (2, 22.8, -2.45), por(c2, north=colete))
    p("peito", "body", (-4.6, 14, -3.35), (-1.8, 23.6, -2.5), c1)                 # frentes do casaco
    p("peito", "body", (-3.9, 20.6, -3.75), (-1.5, 23.8, -3.2), c3, [0, 0, 14], [-2.7, 22.2, -3.5])   # lapelas
    p("peito", "body", (-6, 23.2, -3.2), (-4.75, 26.2, 1.5), c1, [0, 0, 14], [-4.9, 23.4, -.8])        # gola erguida
    c("peito", "body", (-5.2, 22.6, 2.55), (5.2, 25.4, 4.7), c3)
    c("peito", "body", (-4.6, 17, 2.45), (4.6, 23, 3.2), c1)                      # pelerine das costas
    c("peito", "body", (-5.6, 18.3, 3.35), (5.6, 19.6, 3.9), couro(CE, LE), [0, 0, -40], [0, 18.9, 3.6])   # alça nas costas
    # cinturão, fivela e corrente
    c("peito", "body", (-4.9, 13.3, -3.7), (4.9, 15, 3.3), couro(CP, LE))
    fivela = desenho(["OOOOOO", "Oeeeeo", "OekOoo", "Oekkeo", "Oooooo", "oooooo"], CORES)
    c("peito", "body", (-1.5, 12.8, -4.3), (1.5, 15.6, -3.7), por(lat, north=fivela))
    c("peito", "body", (1.6, 12.5, -4), (4.4, 13.2, -3.65), lat, [0, 0, 14], [3, 12.8, -3.8])
    c("peito", "body", (-4.4, 12.3, -4), (-1.6, 13, -3.65), lat, [0, 0, -10], [-3, 12.6, -3.8])
    # ---- bandoleira: do ombro esquerdo (+X) à cintura direita, com cartuchos
    c("peito", "body", (-6, 17.9, -4.25), (6, 19.5, -3.7), couro(CE), [0, 0, 40], [0, 18.7, -4])
    cartucho = desenho(["OOO", "OOO", "ooo", "ddd", "ooo", "eee"], CORES)
    import math
    for d in (-3.9, -2.1, -.3, 1.5):
        x, y = d * math.cos(math.radians(40)), 18.7 + d * math.sin(math.radians(40))
        c("peito", "body", (x - .55, y - 1.35, -4.85), (x + .55, y + 1.35, -4.15), cartucho, [0, 0, 40], [x, y, -4.5])
    # placa rebitada, relógio e engrenagem
    c("peito", "body", (-4.9, 20, -4.4), (-1.8, 23.2, -3.6), chapa(3))
    c("peito", "body", (2.4, 21, -5.15), (5.8, 24.4, -4.4), por(lat, north=desenho(RELOGIO, CORES)))
    c("peito", "body", (2.9, 15.4, -3.95), (5.3, 17.8, -3.45), por(vazio, north=desenho(ENGRENAGEM, CORES)))
    c("peito", "body", (3.3, 17.6, -3.7), (3.8, 20.7, -3.4), lat)                 # corrente
    # ---- ombros: pelerine dupla e barras de latão
    p("peito", "rightArm", (-9.6, 20.8, -3.2), (-3.85, 24.3, 3.2), c1)
    p("peito", "rightArm", (-10.1, 18.9, -3.5), (-4.2, 21.2, 3.5), c3)
    p("peito", "rightArm", (-9.9, 23.7, -3.5), (-7.9, 25, 3.5), chapa(5))
    p("peito", "rightArm", (-7.6, 23.9, -3.4), (-5.7, 25.2, 3.4), chapa(6))
    # ---- mangas: cotovelo de latão, punho largo e luva
    p("peito", "rightArm", (-8.6, 15.8, -2.5), (-3.85, 19.4, 2.5), c2)
    p("peito", "rightArm", (-9.1, 16.6, -2), (-8, 19, 2), chapa(7))
    p("peito", "rightArm", (-9, 12.8, -2.9), (-3.95, 16.4, 2.9), c1)
    p("peito", "rightArm", (-9.3, 15, -3.1), (-3.75, 15.9, 3.1), couro(CP, LC))
    p("peito", "rightArm", (-8.5, 11.5, -2.35), (-3.9, 13, 2.35), couro(CE))
    # ---- calça escura, coldre e aba longa do sobretudo (aberta na frente)
    c("calca", "body", (-4.3, 11.5, -2.45), (4.3, 13.2, 2.45), pn)
    c("calca", "rightLeg", (-4.2, .4, -2.35), (.15, 12.1, 2.35), pn)
    c("calca", "leftLeg", (-.15, .4, -2.3), (4.2, 12.05, 2.3), pn)
    p("calca", "saia_r", (-4.9, 6.6, -3.2), (-1.7, 13, -2.6), c1)                 # frentes
    p("calca", "saia_r", (-5.3, 3.4, -3.5), (-1.9, 7, -2.45), c3)                  # barra dobrada
    p("calca", "saia_r", (-2.2, 6.8, -3.5), (-1.45, 13, -3), c3)                  # debrum
    p("calca", "saia_r", (-5.6, 4.6, -2.7), (-4.5, 13.1, 2.7), c2, [0, 0, -7], [-4.6, 13.1, 0])
    p("calca", "saia_r", (-5, 3, 2.55), (-.15, 13, 3.4), rasgado(c1, 2, 4, 3))  # costas
    p("calca", "saia_r", (-5.9, 9, -2), (-5.2, 12.4, 1.6), chapa(8), [0, 0, -7], [-4.6, 13.1, 0])
    c("calca", "saia_r", (-6.1, 7.6, -1.4), (-5.4, 9, .6), lat, [0, 0, -7], [-4.6, 13.1, 0])     # cabo da pistola
    # ---- botas altas com tiras e solado
    p("bota", "rightLeg", (-4.45, 1.2, -2.6), (-.4, 5.8, 2.6), c2)
    p("bota", "rightLeg", (-4.7, 5.2, -2.85), (-.25, 6.8, 2.8), c1)
    p("bota", "rightLeg", (-4.65, 2.8, -2.8), (-.3, 3.7, 2.75), couro(CP, L))
    p("bota", "rightLeg", (-4.6, 0, -4.2), (-.35, 1.4, 2.75), c2)
    p("bota", "rightLeg", (-4.4, 1.4, -3.6), (-.55, 2.3, -2.5), c1)
