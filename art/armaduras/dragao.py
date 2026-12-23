"""Dragão: crânio com chifres por elmo (rosto na sombra da mandíbula), costelas e vértebras sobre escamas vermelho-escuras."""
from kit import *

O, OE, OC, OT = "c7bb9d", "998f7b", "ddd4b9", "5a5045"      # osso, sombra, luz, cova
V, VE, VC, PRETO = "54121a", "2d0a0f", "741c24", "0a0506"    # escama vermelho-escura


def osso(cor, semente=0):
    """osso velho: manchas largas amareladas, poros raros, borda suave"""
    c = hexc(cor)
    def p(f, u, v, W, H):
        r = acaso("o", semente, f, u // 2, (v + u // 2) // 2)
        col = tom(c, .12) if r > .76 else tom(c, -.11) if r < .24 else c
        if acaso("q", semente, f, u, v) < .025: col = tom(hexc(OT), .1)
        if f == "up": col = tom(col, .12)
        elif f == "down": col = tom(col, -.35)
        elif H > 2 and v == H - 1: col = tom(col, -.34)
        elif v == 0: col = tom(col, .18)
        if W > 3 and u in (0, W - 1): col = tom(col, -.2)
        return col
    return p


def escama(cor, semente=0):
    """escamas em losango, cada uma com fio claro em cima e sombra embaixo"""
    c = hexc(cor)
    def p(f, u, v, W, H):
        linha = v // 2; x = u + (linha % 2) * 2
        r = acaso("e", semente, f, linha, x // 3)
        col = tom(c, .07) if r > .7 else tom(c, -.18) if r < .3 else c
        if v % 2 == 1 and x % 4 in (0, 1): col = tom(hexc(VE), -.1)
        elif v % 2 == 0 and x % 4 in (2,): col = tom(col, .09)
        if f == "down": col = tom(col, -.3)
        if u in (0, W - 1) or v == H - 1: col = tom(col, -.3)
        return col
    return p


o1, o2, o3 = osso(O, 1), osso(OE, 2), osso(OC, 3)
e1, e2, e3 = escama(V, 1), escama(VE, 2), escama(VC, 3)
negro = liso(PRETO, False)
CORES = {"o": O, "c": OC, "e": OE, "t": OT, "k": PRETO, "v": V}
# lado do crânio: órbita funda e fendas (a face "east" é lida de trás para frente)
ORBITA = ["cccccccccccc",
          "occcttttcccc",
          "oootkkkktooo",
          "ootkkkkkktoo",
          "oootkkkktooo",
          "eoooottoooee",
          "eeoooooooeee",
          "eteeteeteete"]
TESTA = ["ccccccccccccccccccc",
         "cctttcccccccccttcc",
         "ctkkktooeootkkktcc",
         "otkkkktoeotkkkkto",
         "otkkkktoeotkkkkto",
         "oottttooeoottttoo",
         "oooooooooooooooo",
         "oooooooooooooooo"]
DENTES = ["ooooooooooo", "co occ occ co", "c  oc  co  c ", "c  c    c  c "]
DENTES_LADO = ["oooooooo", "cco cco ", " c   c  ", " c      "]
FOCINHO = ["cccccccccc",
           "ckkccccckkc",
           "okkoooookko",
           "oooooooooo",
           "eoooooooee"]


COSTAS = ["vvvvvvvvv", "ooooooooo", "vvvvvvvvv", "vvvvvvvvv", "ooooooooo", "vvvvvvvvv", "vvvvvvvvv", "vooooooov", "vvvvvvvvv", "vvvvvvvvv", "vvvvvvvvv"]


def capa(cor, semente, fundo):
    base = pano(cor, 6, semente)
    def p(f, u, v, W, H):
        col = base(f, u, v, W, H)
        if v > H * .55 and acaso("k", semente, u // 2, v // 2) < .25: col = tom(col, -.3)
        return col
    return rasgado(p, fundo, semente, 2)


def monta(A):
    c, p = A.caixa, A.par
    # ---- capuz de escamas com o rosto no escuro
    c("elmo", "head", (-4.4, 23.9, -4.35), (4.4, 32.3, 4.4), por(e2, north=negro, up=e1, south=e1))
    # crânio: calota, arco das órbitas e focinho em degraus
    c("elmo", "head", (-4.9, 29.6, -5), (4.9, 33.4, 2), por(o1, north=desenho(TESTA, CORES), east=desenho(ORBITA, CORES), west=desenho([l[::-1] for l in ORBITA], CORES)))
    c("elmo", "head", (-3.4, 33.4, -3.6), (3.4, 34.3, 2.6), o3)
    c("elmo", "head", (-3.3, 28.6, -8), (3.3, 31.1, -4.9), por(o1, up=o3))
    c("elmo", "head", (-2.6, 28.4, -10.2), (2.6, 30.2, -8), por(o3, north=desenho(FOCINHO, CORES)))
    vazio = lambda f, u, v, W, H: None
    cima, cima_l = desenho(DENTES, CORES), desenho(DENTES_LADO, CORES)
    baixo, baixo_l = desenho(DENTES[::-1], CORES), desenho(DENTES_LADO[::-1], CORES)
    c("elmo", "head", (-2.55, 27.4, -10.05), (2.55, 28.6, -9.6), por(vazio, north=cima, south=cima))
    p("elmo", "head", (-3.15, 27.5, -9.4), (-2.7, 28.8, -5), por(vazio, east=cima_l, west=cima_l))
    # mandíbula: ramos laterais, queixo à frente e dentes para cima
    p("elmo", "head", (-5.1, 23.9, -5.6), (-3.7, 26.2, .8), o1)
    p("elmo", "head", (-3.9, 23.3, -8.4), (-2.5, 25.1, -5), o2)
    c("elmo", "head", (-2.8, 23.1, -9.2), (2.8, 24.7, -8.1), o3)
    c("elmo", "head", (-2.6, 24.6, -9.05), (2.6, 25.8, -8.6), por(vazio, north=baixo, south=baixo))
    p("elmo", "head", (-3.5, 24.9, -8.3), (-3.05, 26, -5.4), por(vazio, east=baixo_l, west=baixo_l))
    c("elmo", "head", (-3.8, 30.4, 2.1), (3.8, 33, 4.9), o2)                     # nuca do crânio
    # ---- chifres grossos em degraus, para cima e para trás; um par menor de lado
    p("elmo", "head", (-5.4, 31.8, -1.6), (-3.2, 34.6, .8), o2)
    p("elmo", "head", (-6.6, 33.8, -.4), (-4.6, 36.6, 1.6), o1)
    p("elmo", "head", (-7.4, 35.8, .8), (-5.9, 38.6, 2.4), o1)
    p("elmo", "head", (-7.8, 38.1, 2), (-6.8, 40.6, 3.1), o3)
    p("elmo", "head", (-8.6, 29.6, .8), (-4.6, 31.1, 2.4), o2, [0, 18, -14], [-4.8, 30.4, 1.4])
    # ---- tronco: escamas, esterno e costelas
    c("peito", "body", (-4.4, 13.2, -2.5), (4.4, 24.1, 2.5), por(e1, north=e2, south=desenho(COSTAS, CORES, base=e1)))
    c("peito", "body", (-.9, 16.6, -3.8), (.9, 23.4, -2.9), o3)
    for y, x, g in ((22.1, 4.8, 8), (20.3, 4.7, 5), (18.5, 4.3, 2), (16.9, 3.5, -2)):
        p("peito", "body", (-x, y, -3.35), (-.7, y + 1.05, -2.45), o1, [0, 0, -g], [-.7, y + .5, -2.9])
    c("peito", "body", (-1.9, 14, -3), (1.9, 16.4, -2.45), e3)
    c("peito", "body", (-3.6, 23.1, -3.1), (3.6, 24.3, -2.4), e2)
    # costas: coluna de vértebras à mostra entre as duas metades da capa
    for y, z, t in ((21.4, 4.4, o3), (18.4, 4.1, o1), (15.4, 3.8, o3)):
        c("peito", "body", (-1.1, y, 2.45), (1.1, y + 2.2, z), t)
    # cinto de osso
    c("peito", "body", (-4.9, 12.5, -3.2), (4.9, 14, 3.2), por(o2, north=o1))
    c("peito", "body", (-1.4, 11.2, -4), (1.4, 13.8, -3.1), o3)
    # ---- ombros: placas de osso em camadas com garras
    p("peito", "rightArm", (-10, 21, -3.4), (-3.85, 23.9, 3.4), o1)
    p("peito", "rightArm", (-9.3, 23.7, -2.8), (-4.9, 25.2, 2.8), o3)
    p("peito", "rightArm", (-10.8, 19.6, -2.9), (-8.6, 22.2, 2.9), rasgado(o1, 4, 3, 2))
    p("peito", "rightArm", (-8.6, 24.8, -1.1), (-6.6, 28.6, .9), o2, [0, 0, -24], [-7.3, 25, -.2])
    # ---- braços
    p("peito", "rightArm", (-8.5, 17.6, -2.45), (-3.7, 21.2, 2.45), e1)
    p("peito", "rightArm", (-8.3, 16, -2.35), (-3.72, 17.8, 2.35), liso("1c1216"))
    p("peito", "rightArm", (-9, 12, -2.8), (-3.7, 16.4, 2.8), e3)
    p("peito", "rightArm", (-9.5, 15.3, -3.15), (-3.75, 16.7, 3.15), o1)
    p("peito", "rightArm", (-9.3, 13.3, -3.05), (-3.75, 14.3, 3.05), o1)
    p("peito", "rightArm", (-8.8, 11.4, -2.6), (-4, 12.6, 2.6), o2)
    # ---- capa rasgada, vermelho quase preto
    p("peito", "capa", (-6.6, 8.6, 3.3), (-1.3, 23.6, 3.9), capa("2c0c10", 1, 0))
    c("peito", "capa", (-8.6, 2.4, 4.7), (.4, 15, 5.2), capa("33100f", 2, 11))
    c("peito", "capa", (-.4, 3, 4.85), (8.6, 14.8, 5.35), capa("280b0e", 3, 11))
    p("peito", "capa", (-9.6, 6, 2.8), (-6, 20, 3.45), capa("22090c", 4, 9), [0, 0, -8], [-6, 20, 3])
    # ---- calca: escamas, placas de osso nas ancas
    c("calca", "body", (-4.3, 11.5, -2.45), (4.3, 13, 2.45), e2)
    c("calca", "rightLeg", (-4.2, .4, -2.35), (.15, 12.1, 2.35), e1)
    c("calca", "leftLeg", (-.15, .4, -2.3), (4.2, 12.05, 2.3), e1)
    p("calca", "saia_r", (-5.1, 8, -3.4), (-2.2, 12.8, -2.6), rasgado(o1, 4, 5, 2))
    p("calca", "saia_r", (-5.6, 9, -2.7), (-4.3, 13, 2.7), rasgado(o2, 3, 7, 2), [0, 0, -9], [-4.4, 13, 0])
    # ---- botas: joelheira, anéis de osso e garra
    p("bota", "rightLeg", (-4.4, 0, -2.55), (-.4, 6.6, 2.55), e3)
    p("bota", "rightLeg", (-4.1, 5.6, -3.9), (-.8, 8.4, -2.45), o3)
    p("bota", "rightLeg", (-4.7, 4.9, -3), (-.3, 6, 2.8), o1)
    p("bota", "rightLeg", (-4.6, 3.1, -2.9), (-.35, 4.2, 2.75), o2)
    p("bota", "rightLeg", (-4.65, 1.4, -2.95), (-.3, 2.4, 2.75), o1)
    p("bota", "rightLeg", (-4.6, 0, -4.4), (-.35, 1.6, -2.4), o3)
