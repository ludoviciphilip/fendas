"""Dragão: crânio com chifres por elmo (rosto na sombra da mandíbula), costelas e vértebras sobre escamas vermelho-escuras."""
import math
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
# lado do crânio: órbita inclinada (desce para o focinho) e fendas; coluna 0 = frente
ORBITA = ["cccccccccccc",
          "occccccccccc",
          "octttcccccco",
          "otkkkttcccoo",
          "otkkkkktoooo",
          "ootkkkktoooe",
          "oooottooooee",
          "eteeteeteeee"]
# testa: duas órbitas em cunha, altas por fora e baixas junto do focinho, com aro de osso por fora
TESTA = ["cccccccccccccccccccc",
         "cttccccccccccccccttc",
         "ckkkttccccccccttkkkc",
         "ckkkkkttccccttkkkkkc",
         "ookkkkkkooookkkkkkoo",
         "oootkkkkooookkkktooo",
         "ooooottooooooottoooo",
         "oooooooooooooooooooo",
         "eooooooooooooooooooe"]
# dentes de lado (coluna 0 = frente): grossos, de tamanhos desiguais, com vãos largos
DENTES_CIMA = ["cccccccccccccc", " cc    cc   cc", " cc    c      ", " c            "]
DENTES_BAIXO = ["    c         ", "    cc    c   ", " c  cc   cc   ", "cccccccccccccc"]
# fundo da boca: preto, com uma brasa baixa e fraca na garganta (só os pontos `m` e `b` acendem)
GOELA = ["k" * 18] * 12 + ["kkkkkkrkkkkrkkkkkk", "kkkkkrmmbbmmrkkkkk", "kkkkrrmbbbbmrrkkkk", "kkkkkkrmmmmrkkkkkk"] + ["k" * 18] * 2
FOCINHO = ["cccccccc",
           "okcccckc",
           "ookooook",
           "oooooooo",
           "eooeeooe"]
NARINA = ["cccc", "ckcc", "cckc", "cooo"]        # vista de cima, junto da ponta

NUCA = ["vvvvvvvvvvvv", "kvvvvvvvvvvk", "vkvvvvvvvvkv", "vvkvvvvvvkvv", "kvvkvvvvkvvk", "vkvvkvvkvvkv", "vvkvvkkvvkvv", "vvvkvvvvkvvv", "vvvvkvvkvvvv", "vvvvvkkvvvvv"]


def segmento(A, peca, p0, p1, larg, tinta, sobra=.45):
    """caixa girada que vai de p0 a p1, com sobra nas pontas para os segmentos se encaixarem"""
    d = [b - a for a, b in zip(p0, p1)]; n = math.sqrt(sum(x * x for x in d))
    m = [(a + b) / 2 for a, b in zip(p0, p1)]; h = n / 2 + sobra
    giro = [math.degrees(math.asin(-d[2] / n)), 0, math.degrees(math.atan2(-d[0], d[1]))]
    A.caixa(peca, "head", (m[0] - larg / 2, m[1] - h, m[2] - larg / 2), (m[0] + larg / 2, m[1] + h, m[2] + larg / 2), tinta, giro, m)


def chifre(A, pontos, largos, sobra=.4):
    for lado in (1, -1):
        for i, (l, t) in enumerate(zip(largos, (o2, o1, o1, o3, o3, o3))):
            a, b = ((lado * q[0], q[1], q[2]) for q in (pontos[i], pontos[i + 1]))
            segmento(A, "elmo", a, b, l, t, sobra if i < len(largos) - 1 else .15)


# altura em que a barra da capa rasga, a cada meia unidade de x (de -9.5 a 9.5): pontas e rasgos sem repetir
BARRA = (6, 5, 3.5, 2.5, 4.5, 5, 3, 3.5, 5.5, 4, 2.5, 3.5, 5, 6.5, 4.5, 3, 4, 2, 3, 5, 6, 4.5, 3.5, 2.5, 4, 7.5, 5.5, 3, 3.5, 5, 4.5, 2.5, 3.5, 5.5,
         4, 3, 4.5, 5, 6)


def capa(x_de, y_topo, tom_fio):
    """um pano só: a cor desce do quase preto ao vinho pela altura no mundo, e a barra segue o x no mundo, então as tiras casam"""
    alto, baixo = hexc("1f080b"), hexc("43191d")
    def p(f, u, v, W, H):
        if f == "down": return None
        y = y_topo - (v + .5) / 2
        x = x_de + ((u + .5) / 2 if f == "south" else (W - u - .5) / 2 if f == "north" else 0)
        if f != "up" and y < BARRA[min(len(BARRA) - 1, max(0, int((x + 9.5) * 2)))]: return None
        t = min(1, max(0, (19 - y) / 13)); col = tuple(round(a + (b - a) * t) for a, b in zip(alto, baixo))
        if acaso("k", u // 2, int(y // 2), int(x_de)) < .14: col = tom(col, -.18)
        return tom(col, tom_fio * .7 + (-.07 if f != "up" and u >= W - 1 else 0))
    return p


def monta(A):
    c, p = A.caixa, A.par
    # ---- capuz de escamas com o rosto no escuro
    c("elmo", "head", (-4.4, 23.9, -4.35), (4.4, 32.3, 4.4), por(e2, north=desenho(GOELA, {"k": PRETO, "r": "1c0705", "m": "3d0f07", "b": "7c250c"}, "mb"), up=e1, south=desenho(NUCA, {"v": V, "k": VE})))
    vazio = lambda f, u, v, W, H: None
    # caixa do crânio larga, com as órbitas na frente e dos lados; sobrancelhas inclinadas por cima delas
    c("elmo", "head", (-5.15, 29.2, -5), (5.15, 33.6, 1.6), por(o1, north=desenho(TESTA, CORES), east=desenho(ORBITA, CORES), west=desenho([l[::-1] for l in ORBITA], CORES)))
    p("elmo", "head", (-5.55, 32.75, -5.65), (-1.6, 33.95, -3.4), o3, [0, 0, -20], [-3.6, 33.35, -4.5])
    # maçãs do rosto: moldura de osso dos lados da boca, entre a órbita e a mandíbula
    p("elmo", "head", (-5, 26.3, -5.25), (-3.25, 29.35, -3.6), o2)
    # focinho comprido que desce e afina em dois trechos, crista no meio e narinas saltadas na ponta
    c("elmo", "head", (-2.2, 28.7, -9), (2.2, 31, -4.8), por(o1, up=o3))
    c("elmo", "head", (-1.6, 28.45, -13), (1.6, 30.2, -8.8), por(o3, north=desenho(FOCINHO, CORES)))
    c("elmo", "head", (-.7, 30.1, -10.6), (.7, 31.55, -4.6), o1)
    p("elmo", "head", (-1.85, 29.9, -12.75), (-.35, 31, -11), por(o3, up=desenho(NARINA, CORES), north=desenho(["cccc", "okoo", "ooko"], CORES)))
    # ---- boca: maxilar de cima saliente, presas em caixa e dentes miúdos recortados, todos presos ao osso
    c("elmo", "head", (-2.5, 28.35, -12.45), (2.5, 29.15, -4.9), por(o1, down=liso(OT, False)))     # beiço ósseo do maxilar
    cima = desenho(["cccccc", " cc  c", " c    "], CORES)
    c("elmo", "head", (-1.45, 27.0, -12.25), (1.45, 28.5, -11.85), por(vazio, north=cima, south=cima))
    # presas de cima: raiz larga e ponta fina; a direita desce um pouco mais
    for x0, x1, t0, t1, y in ((-2.55, -1.55, -2.45, -1.9, 25.9), (1.55, 2.55, 1.9, 2.45, 26.3)):
        c("elmo", "head", (x0, 27.2, -12.6), (x1, 28.55, -11.75), o3)
        c("elmo", "head", (t0, y, -12.5), (t1, 27.3, -11.9), o3)
    for nome, lado in (("east", DENTES_CIMA), ("west", [l[::-1] for l in DENTES_CIMA])):
        x = 2.05 if nome == "east" else -2.45
        c("elmo", "head", (x, 26.55, -11.8), (x + .4, 28.5, -4.95), por(vazio, east=desenho(lado, CORES), west=desenho(lado, CORES)))
    # mandíbula aberta: ramos que abrem para trás, queixo recuado e dentes para cima
    p("elmo", "head", (-4.9, 23.7, -5.4), (-3.6, 26.6, 1), o1)
    p("elmo", "head", (-3.75, 23.2, -9), (-2.1, 24.9, -4.9), o2, [0, -8, 0], [-3, 24, -5])
    c("elmo", "head", (-2.1, 22.6, -11.5), (2.1, 24.1, -8.4), o3)
    baixo = desenho([" c   c ", "ccccccc"], CORES)
    c("elmo", "head", (-1.25, 23.95, -11.3), (1.25, 25.0, -10.9), por(vazio, north=baixo, south=baixo))
    c("elmo", "head", (-1.95, 23.9, -11.4), (-1.15, 26.1, -10.65), o3)
    c("elmo", "head", (1.15, 23.9, -11.4), (1.95, 25.7, -10.65), o3)
    for nome, lado in (("east", DENTES_BAIXO), ("west", [l[::-1] for l in DENTES_BAIXO])):
        x = 1.95 if nome == "east" else -2.35
        c("elmo", "head", (x, 23.95, -10.7), (x + .4, 26.0, -5.5), por(vazio, east=desenho(lado, CORES), west=desenho(lado, CORES)))
    c("elmo", "head", (-3.8, 31.8, 1.7), (3.8, 33, 4.9), o2)                     # nuca do crânio
    # ---- chifres em segmentos encaixados, afinando; dois pares menores de lado
    chifre(A, ((-3.3, 32.4, -1.2), (-5.2, 35, 1.2), (-6.5, 36.9, 4.2), (-7, 38.2, 7.5), (-6.8, 40.4, 10.4)), (2.5, 1.9, 1.3, .7))
    chifre(A, ((-4.3, 29.6, 1.4), (-6.9, 30.2, 2.9), (-9, 31.4, 4.6)), (1.5, .8), .3)
    # ---- tronco: escamas, esterno e costelas
    c("peito", "body", (-4.32, 13.2, -2.5), (4.32, 24.1, 2.5), por(e1, north=e2))
    c("peito", "body", (-.9, 16.6, -3.8), (.9, 23.4, -2.9), o3)
    for y, x, g in ((22.1, 4.8, 8), (20.3, 4.7, 5), (18.5, 4.3, 2), (16.9, 3.5, -2)):
        p("peito", "body", (-x, y, -3.35), (-.7, y + 1.05, -2.45), o1, [0, 0, -g], [-.7, y + .5, -2.9])
    c("peito", "body", (-1.9, 14, -3), (1.9, 16.4, -2.45), e3)
    c("peito", "body", (-3.6, 23.1, -3.1), (3.6, 24.3, -2.4), e2)
    # cinto de osso
    c("peito", "body", (-4.9, 12.5, -3.2), (4.9, 14, 3.2), por(o2, north=o1))
    c("peito", "body", (-1.4, 11.2, -4), (1.4, 13.8, -3.1), o3)
    # ---- ombros: placas de osso em camadas com garras
    p("peito", "rightArm", (-10, 21, -3.4), (-3.85, 23.9, 3.4), o1)
    p("peito", "rightArm", (-9.3, 23.7, -2.8), (-4.9, 25.2, 2.8), o3)
    p("peito", "rightArm", (-10.8, 19.6, -2.9), (-8.6, 22.2, 2.9), rasgado(o1, 4, 3, 2))
    p("peito", "rightArm", (-8.6, 24.8, -1.1), (-6.6, 28.6, .9), o2, [0, 0, -24], [-7.3, 25, -.2])
    # ---- braços
    p("peito", "rightArm", (-8.5, 17.6, -2.45), (-3.72, 21.2, 2.45), e1)
    p("peito", "rightArm", (-8.3, 16, -2.35), (-3.95, 17.8, 2.35), liso("1c1216"))
    p("peito", "rightArm", (-9, 12, -2.8), (-3.7, 16.4, 2.8), e3)
    p("peito", "rightArm", (-9.5, 15.3, -3.15), (-3.75, 16.7, 3.15), o1)
    p("peito", "rightArm", (-9.3, 13.3, -3.05), (-3.75, 14.3, 3.05), o1)
    p("peito", "rightArm", (-8.8, 11.4, -2.6), (-4, 12.6, 2.6), o2)
    # ---- capa: um pano só dos ombros à canela, em dobras verticais que abrem para baixo
    for x0, x1, topo, z, g, f in ((-6.9, -1.9, 23.2, 2.9, 8, -.05), (-4.3, -1.4, 23.5, 3.3, 0, .09), (-1.7, 1.5, 23.3, 3.0, 0, -.1),
                                  (1.2, 4.3, 23.6, 3.35, 0, .09), (1.9, 6.9, 23.1, 2.78, -8, -.05)):
        pivo = [(x0 + x1) / 2, topo, z] if g else None
        c("peito", "capa", (x0, 2, z), (x1, topo, z + .55), capa(x0 - 19 * math.sin(math.radians(g)) * .6, topo, f), [0, 0, -g] if g else None, pivo)
    # ---- calca: escamas, placas de osso nas ancas
    c("calca", "body", (-4.3, 11.5, -2.45), (4.3, 13, 2.45), e2)
    c("calca", "rightLeg", (-4.2, .4, -2.35), (.15, 12.1, 2.35), e1)
    c("calca", "leftLeg", (-.15, .52, -2.3), (4.2, 12.05, 2.3), e1)
    p("calca", "saia_r", (-5.1, 8, -3.4), (-2.2, 12.8, -2.6), rasgado(o1, 4, 5, 2))
    p("calca", "saia_r", (-5.6, 9, -2.7), (-4.3, 13, 2.7), rasgado(o2, 3, 7, 2), [0, 0, -9], [-4.4, 13, 0])
    # ---- botas: joelheira, anéis de osso e garra
    p("bota", "rightLeg", (-4.4, .15, -2.55), (-.4, 6.6, 2.55), e3)
    p("bota", "rightLeg", (-4.1, 5.6, -3.9), (-.8, 8.4, -2.45), o3)
    p("bota", "rightLeg", (-4.7, 4.9, -3), (-.3, 6, 2.8), o1)
    p("bota", "rightLeg", (-4.6, 3.1, -2.9), (-.35, 4.2, 2.75), o2)
    p("bota", "rightLeg", (-4.65, 1.4, -2.95), (-.3, 2.4, 2.75), o1)
    p("bota", "rightLeg", (-4.6, 0, -4.4), (-.35, 1.6, -2.4), o3)
