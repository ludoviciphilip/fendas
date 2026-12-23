"""Colosso, corte feminino: golem de pedra com musgo, cintas de cobre rebitadas, núcleo aceso no peito, elmo-rosto de pedra
com olhos âmbar e saia longa de lajes, com a brasa aparecendo nas juntas. A cabeça toda é pedra. O alvo não tem hera nem flor.
Saia longa: metade em saia_r e metade em saia_l; quem usa anda com a passada curta."""
from kit import *

S, SC, SE, ST = "757d62", "8a9273", "5c634e", "262a20"       # pedra verde-acinzentada, luz, sombra, rejunte
MUSGO, MUSGOC = "5a6e2c", "7c903c"
B, BE, BC = "7e4c2d", "4c2b1a", "b4784a"                     # cobre
OURO, AMBAR, BRASA, FUMO = "ffe27a", "ffa81f", "cf5608", "1f140c"


def pedra(cor=S, sem=0, musgo=.5):
    """uma laje: fio claro em cima, borda escura, manchas de 2x2 e musgo que sobe de baixo em contorno irregular"""
    c = hexc(cor)
    def t(f, u, v, W, H):
        r = acaso("p", sem, f, u // 2, v // 2)
        col = tom(c, .10) if r > .80 else tom(c, -.11) if r < .20 else c
        if f == "down": return tom(col, -.5)
        if f == "up":
            col = tom(col, .14)
            if acaso("um", sem, u // 3, v // 2) < musgo * .45: col = hexc(MUSGOC if r > .5 else MUSGO)
            return tom(col, -.3) if u in (0, W - 1) else col
        sobe = round(acaso("m", sem, f, u // 2) * musgo * min(H, 8)) if acaso("g", sem, f, u // 5) < .8 else 0
        if v >= H - sobe: col = hexc(MUSGOC if acaso("n", sem, u, v) > .7 else MUSGO)
        if W > 2 and H > 2:
            if v == 0: col = tom(col, .30)
            elif v == H - 1: col = hexc(ST)
            elif u == 0: col = tom(col, .14)
            elif u == W - 1: col = tom(col, -.38)
        return col
    return t


def cobre(sem=0, passo=5):
    """cinta batida com rebites claros"""
    c = hexc(B)
    def t(f, u, v, W, H):
        col = tom(c, -.10) if acaso("c", sem, f, u // 3, v) > .75 else c
        if f == "down": return tom(c, -.45)
        if f == "up": return tom(col, .15)
        if H >= 3 and W >= 4 and 0 < u < W - 1:
            x, y = (u - 1) % passo, v - (H - 1) // 2
            if x < 2 and 0 <= y < 2: return hexc(BC) if (x, y) == (0, 0) else hexc(BE) if (x, y) == (1, 1) else tom(c, .14)
        if v == 0: col = tom(col, .2)
        elif v == H - 1 or u in (0, W - 1): col = hexc(BE)
        return col
    return t


def brasa(f, u, v, W, H):
    """fenda acesa: amarelo no miolo, laranja na borda"""
    d = min(v, H - 1 - v) if W >= H else min(u, W - 1 - u)
    q = acaso("b", W, H, u // 2, v // 2)
    if q < (.45 if d == 0 else .12): return (hexc(BRASA), True)
    return (hexc(OURO if q > .72 else AMBAR), True)


def calor(y):
    """luz das juntas pela altura: forte junto do núcleo, quase apagada na barra"""
    if y >= 9: return (hexc(AMBAR), True)
    if y >= 6: return (hexc("ee8410"), True)
    if y >= 3: return (hexc("b04c0c"), True)
    return hexc("73340f")


def lajes(base, x0, x1, y1, deitadas=(), empe=()):
    """pedra com juntas acesas de 1 texel, em coordenadas do modelo: `deitadas` = alturas; `empe` = |x| das juntas em pé"""
    def t(f, u, v, W, H):
        if f in ("up", "down"): return base(f, u, v, W, H)
        y = y1 - (v + .5) / 2
        junta = any(j - .26 < y <= j + .24 for j in deitadas)
        if f in ("north", "south"):
            x = abs(x1 - (u + .5) / 2 if f == "north" else x0 + (u + .5) / 2)
            junta = junta or any(j - .26 < x <= j + .24 for j in (empe if f == "north" else empe[1:]))   # atrás, só a desencontrada
        return calor(y) if junta else base(f, u, v, W, H)
    return t


def lisa(base, s):
    """metade de uma laje: na emenda do meio a face repete o miolo, sem a borda escura"""
    def t(f, u, v, W, H):
        if f in ("north", "south", "up"):
            dentro = 0 if (f == "south") == (s > 0) else W - 1      # coluna do lado da emenda
            if f == "up": dentro = 0 if s > 0 else W - 1
            if u == dentro: u = 1 if dentro == 0 else W - 2
        return base(f, u, v, W, H)
    return t


def rachada(cor, sem, linhas):
    """laje com rachadura acesa desenhada à mão na frente"""
    base = pedra(cor, sem)
    arte = desenho(linhas, {"a": AMBAR, "y": OURO, "o": BRASA, "k": FUMO}, "ayo", base)
    return por(base, north=arte, south=base)


def monta(A):
    c, p = A.caixa, A.par
    p1, p2, p3, p4 = pedra(S, 1), pedra(SC, 2), pedra(SE, 3), pedra(S, 4, .3)
    m1, m2 = pedra(SC, 5, .75), pedra(S, 6, .8)
    vao = pedra("33372a", 8, .1)

    # ---- elmo-rosto: a cabeça toda de pedra, sobre um pescoço escuro e recuado
    olho = desenho(["kkkkkkkkkkkkkkkkk", "kayyaakkkkkaayyak", "kkoayyakkkayyaokk", "kkkkoaakkkaaokkkk", "kkkkkkkkkkkkkkkkk"],
                   {"k": FUMO, "a": AMBAR, "y": OURO, "o": BRASA}, "ayo")
    nervo = desenho(["kkkkkkkkkkkkkkkkkk", "kkkkkssssssssskkkk", "kknkkmmsmmmsmkknkk", "kknkkmmsmmmsmkknkk"], {"k": "0e0f0a", "s": "4a503c", "m": "6b7356", "n": "2c3023"})   # só o miolo é claro: lê como pescoço
    c("elmo", "head", (-4.55, 23.85, -4.55), (4.55, 25.7, 4.55), nervo)                    # pescoço
    c("elmo", "head", (-4.7, 25.6, -4.75), (4.7, 32.5, 4.75), por(vao, south=p3, lados=p3, up=p1))
    c("elmo", "head", (-4.3, 26.9, -4.95), (4.3, 29.2, -4.65), olho)
    c("elmo", "head", (-4.7, 29.0, -5.65), (4.7, 30.8, -4.55), p2)                        # viseira
    c("elmo", "head", (-4.3, 30.6, -5.35), (4.3, 32.6, -4.4), p1)                         # testa
    c("elmo", "head", (-.9, 26.4, -6.2), (.9, 32.9, -5.2), pedra(SC, 11, .25))            # crista/nariz
    p("elmo", "head", (-4.3, 25.6, -5.55), (-2.2, 27.5, -4.6), p1)                        # maçãs
    p("elmo", "head", (-2.4, 25.3, -5.35), (-1.2, 26.9, -4.6), p4)
    c("elmo", "head", (-1.4, 25.0, -5.5), (1.4, 26.1, -4.65), p3)                         # queixo
    p("elmo", "head", (-4.95, 26.2, -3.8), (-4.5, 29.6, 2.0), pedra(S, 12))               # têmporas
    c("elmo", "head", (-4.0, 32.3, -3.8), (4.0, 33.2, 3.6), p4)
    c("elmo", "head", (-1.2, 33.0, -5.0), (1.2, 33.9, 4.4), m1)                           # crista no alto
    c("elmo", "head", (-4.6, 26.6, 4.4), (4.6, 31.4, 5.35), m2)                           # nuca

    # ---- peito: cintura de cobre rachada, busto de duas lajes, núcleo aceso
    c("peito", "body", (-4.35, 12.8, -2.35), (4.35, 24.2, 2.35), vao)
    c("peito", "body", (-3.9, 16.9, -2.8), (3.9, 17.7, 2.8), pedra(SE, 15, .1))
    c("peito", "body", (-4.1, 15.2, -2.95), (4.1, 17.0, 2.95), lajes(pedra(S, 13), -4.1, 4.1, 17.0, (16.5,), (1.8,)))
    c("peito", "body", (-4.45, 14.4, -2.75), (4.45, 15.3, 2.75), lajes(pedra(SE, 16, .1), -4.45, 4.45, 15.3, (14.8,)))
    c("peito", "body", (-4.45, 13.0, -3.05), (4.45, 14.6, 3.05), cobre(2))
    c("peito", "body", (-1.5, 15.6, -3.5), (1.5, 17.3, -2.8), cobre(3))
    nucleo = desenho([" kkaakk ", " kayyak ", "kayyyyak", "kayyyyak", "kayyyyak", "kayyyyak", " kayyak ", " kkaakk ", "  kaak  "],
                     {"k": FUMO, "a": AMBAR, "y": OURO}, "ay")
    c("peito", "body", (-1.9, 17.8, -3.2), (1.9, 23.0, -2.6), por(vao, north=nucleo))
    peito = pedra(SC, 14, .4)
    p("peito", "body", (-4.9, 18.1, -4.3), (-1.35, 22.7, -2.6), peito)
    p("peito", "body", (-4.5, 17.5, -3.8), (-1.2, 18.4, -2.6), p3)
    p("peito", "body", (-4.6, 22.4, -3.6), (-1.0, 23.3, -2.5), p1)
    p("peito", "body", (-4.4, 23.0, -3.2), (-2.4, 24.1, 3.2), cobre(4, 3))                # gola de cobre
    c("peito", "body", (-2.5, 23.0, -3.05), (2.5, 23.75, -2.4), cobre(5, 3))
    # costas
    p("peito", "body", (-4.75, 18.0, 2.4), (-.3, 23.4, 3.9), m2)
    c("peito", "body", (-3.6, 21.2, 3.7), (3.6, 23.5, 4.6), p2)
    c("peito", "body", (-4.2, 22.8, 2.3), (4.2, 24.1, 3.2), cobre(6))

    # ---- ombros: dois blocos grandes, a cinta que sobe, a fenda acesa e a faixa rebitada
    for lado, osso, sem in ((-1, "rightArm", 20), (1, "leftArm", 30)):
        def bl(a, b, y0, y1, z0, z1, tinta, osso=osso, lado=lado):
            x0, x1 = sorted((a * lado, b * lado))
            c("peito", osso, (x0, y0, z0), (x1, y1, z1), tinta)
        fenda = ["......yak.", "......ayk.", ".....kyak.", ".....ayk..", "....kyak..", "....ayakk.", ".....kyayk", "......kayk"]
        if lado > 0: fenda = [l[::-1] for l in fenda]
        bl(4.6, 10.4, 22.4, 25.9, -3.3, 3.3, rachada(SC, sem, fenda))
        bl(5.4, 9.8, 25.7, 26.5, -2.5, 2.5, pedra(S, sem + 1, .8))
        bl(4.55, 6.0, 22.2, 26.8, -3.55, 3.55, cobre(sem, 4))                            # cinta vertical
        bl(4.5, 10.2, 21.3, 22.7, -3.05, 3.05, brasa)
        bl(4.2, 10.7, 19.9, 21.5, -3.5, 3.5, cobre(sem + 2))
        bl(5.2, 9.8, 18.9, 20.1, -2.9, 2.9, pedra(S, sem + 3, .5))
        bl(3.76, 8.28, 19.6, 24.25, -2.29, 2.29, vao)                                    # miolo do braço, sob o ombro
        # braço justo: gomos de pedra, brasa no cotovelo, braceletes e a mão
        fino = ["..kayk..", "..kayk..", "...kayk.", "...kyak.", "..kyak..", "..kayk.."]
        bl(3.72, 8.3, 17.2, 19.9, -2.3, 2.3, rachada(SE, sem + 5, fino))
        bl(3.74, 8.33, 16.2, 17.4, -2.33, 2.33, brasa)
        bl(3.7, 8.35, 15.0, 16.4, -2.45, 2.45, cobre(sem + 6))
        bl(3.72, 8.31, 13.1, 15.2, -2.36, 2.36, rachada(SC, sem + 7, fino))
        bl(3.69, 8.34, 12.2, 13.3, -2.44, 2.44, cobre(sem + 8))
        bl(3.73, 8.3, 10.8, 12.4, -2.35, 2.35, pedra(S, sem + 9, .4))

    # ---- calça: pernas forradas e a saia de lajes (quatro degraus que abrem até a barra)
    p("calca", "rightLeg", (-4.2, .5, -2.3), (.12, 12.2, 2.3), vao)
    for osso, s in (("saia_r", -1), ("saia_l", 1)):
        def bl(a, b, y0, y1, z0, z1, tinta, osso=osso, s=s):
            x0, x1 = sorted((a * s, b * s))
            c("calca", osso, (x0, y0, z0), (x1, y1, z1), tinta)

        def junta(a, b, y1, tinta, deitadas=(), empe=()):
            x0, x1 = sorted((a * s, b * s))
            return lajes(tinta, x0, x1, y1, deitadas, empe)
        sem, g = (40, 0) if s < 0 else (60, .03)
        # a coluna: quatro fileiras quase retas (y0, y1, meia-largura, frente, costas, junta em pé da fileira, junta do meio)
        fileiras = ((9.6, 12.9, 5.0, 3.2, 3.4, 3.9, 10.65), (6.4, 9.65, 5.5, 3.45, 3.75, 4.4, 7.65),
                    (3.2, 6.45, 6.0, 3.7, 4.1, 4.9, 4.65), (.25, 3.25, 6.5, 3.95, 4.45, 4.3, -9))
        for i, (y0, y1, m, fr, co, vx, meio) in enumerate(fileiras):
            tinta = lisa(pedra(SC if i % 2 else S, sem + i, .2 + .2 * i), s)
            bl(0, m, y0, y1, -fr - g, co + g, junta(0, m, y1, tinta, (y0 + .25, meio), (2.6, vx)))
        # lajes em relevo, deixando a junta acesa à volta: no meio, desencontradas das dos lados
        for i, (y0, y1, z) in enumerate(((10.9, 12.5, 3.55), (7.9, 10.4, 3.85), (4.9, 7.4, 4.1), (.3, 4.4, 4.4))):
            bl(.02, 2.1, y0 + g, y1 - g, -z - g, -z + .6, lisa(pedra(SC, sem + 12 + i, .15 + .2 * i), s))
        for i, (y0, y1, m, fr) in enumerate(((10.15, 12.4, 5.0, 3.2), (7.75, 9.15, 5.5, 3.45), (4.0, 5.5, 6.0, 3.7), (.3, 2.3, 6.5, 3.95))):
            bl(3.1, m - .2 - .25 * (i % 2), y0, y1, -fr - .4 - g, -fr + .4, pedra(S if i % 2 else SC, sem + 8 + i, .2 + .2 * i))
        # cintas de cobre rebitadas entre as fileiras: dos lados e atrás, sem cortar a coluna do meio
        for k, (y, m, fr, co) in enumerate(((5.75, 6.0, 3.7, 4.1), (2.55, 6.5, 3.95, 4.45))):
            bl(2.85, m + .3, y + g, y + 1.5 + g, -fr - .5, co + .3, cobre(sem + k, 4))

    p("calca", "body", (-5.15, 11.8, -3.65), (-2.6, 13.2, -3.0), pedra(SC, 80, .3))       # lajes do quadril
    c("calca", "body", (-5.0, 12.0, -2.85), (5.0, 13.1, 3.0), cobre(9))
    c("calca", "body", (-1.4, 11.6, -4.0), (1.4, 13.4, -3.0), pedra(S, 81, .25))

    # ---- botas: pés de pedra sob a saia
    p("bota", "rightLeg", (-4.45, 1.2, -2.6), (-.15, 5.6, 2.6), pedra(S, 90, .5))
    p("bota", "rightLeg", (-4.65, 5.0, -2.8), (-.1, 6.4, 2.8), cobre(10))
    p("bota", "rightLeg", (-4.6, .1, -4.1), (-.3, 2.0, 2.8), pedra(SC, 91, .6))
    p("bota", "rightLeg", (-4.2, 0, -5.4), (-.7, 1.35, -3.9), pedra(S, 92, .8))
