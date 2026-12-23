"""Caçadora, corte feminino: capuz roxo com máscara de crânio de corvo, asa de penas num ombro só (o direito, x negativo),
corpete marrom com três fivelas, placas de osso no quadril, saia curta de penas e botas de cano alto com barrado de penas."""
from kit import *

ROXO, ROXO2, ROXO3, NOITE, LARANJA = "472168", "2f1747", "5d3284", "2d2a3b", "b9561f"
COURO, COURO2, TIRA = "46291f", "5c382c", "7a4c34"
OSSO, OSSO2, OSSO3 = "c6b290", "988364", "e0d2b2"


def pena(cor, ponta=None, frac=.34):
    """uma pena: raque clara no meio, borda escura, bico em V e, se houver, ponta laranja"""
    c = hexc(cor)
    def t(f, u, v, W, H):
        if f == "down": return None
        if f == "up": return tom(c, .14)
        meio = abs(u - (W - 1) / 2)
        if H - 1 - v < meio * 1.2 - .5: return None
        col = c
        if ponta:
            corte = H * (1 - frac) + meio * .9 + (1 if u % 3 == 0 else 0)
            if v >= corte: col = tom(hexc(ponta), .16 if v > H - 4 else -.08)
            elif v >= corte - 2: col = tom(hexc(ponta), -.42)
        if W > 2 and u in (0, W - 1): col = tom(col, -.45)
        elif W > 3 and meio < .9: col = tom(col, .2)
        elif (v + int(meio * 2)) % 4 == 0: col = tom(col, -.2)
        if v < 2: col = tom(col, -.3)
        return col
    return t


def barrado(cor, ponta=None, larg=3, sem=0, frac=.4, dente=4):
    """fileira de penas pintada numa placa: cada pena tem o seu comprimento e termina em bico"""
    c = hexc(cor)
    def t(f, u, v, W, H):
        if f == "down": return None
        if f == "up": return tom(c, .08)
        k, i = (u + sem) // larg, (u + sem) % larg
        meio = abs(i - (larg - 1) / 2)
        fim = H - round(acaso("c", sem, k, f) * dente) - round(meio * 2.4)
        if v >= fim: return None
        col = tom(c, .1) if k % 2 else c
        linha = (v + (k % 2) * 4 + round(meio * 1.6)) % 9            # pontas das penas de cima, em V, umas sobre as outras
        if H > 11 and v > 4 and v < fim - 4:
            if linha == 0: col = tom(c, -.4)
            elif linha == 8: col = tom(c, .2)
        if ponta:
            corte = H * (1 - frac) + (k % 3) - 1
            if v >= corte: col = tom(hexc(ponta), .15 if v >= fim - 3 else -.1)
            elif v >= corte - 2: col = tom(hexc(ponta), -.45)
        if i == larg - 1: col = tom(col, -.42)
        elif i == 1: col = tom(col, .14)
        if v < 2: col = tom(col, -.3)
        return col
    return t


def renda(cor, semente=0):
    c = hexc(cor)
    def t(f, u, v, W, H):
        if f in ("up", "down"): return tom(c, -.1)
        a, b = (u + semente) % 6, (v + (u + semente) // 6 * 3) % 5
        if (a, b) == (2, 2): return tom(c, .26)
        if (a, b) in ((2, 1), (1, 2), (3, 2), (2, 3)): return tom(c, .12)
        if (a, b) in ((5, 0), (5, 4), (0, 4)): return None
        return tom(c, -.12) if (u + v) % 2 else c
    return t


def arrastao(cor):
    """meia arrastão: quase toda furo, para a coxa aparecer entre a saia e a bota"""
    c = hexc(cor)
    def t(f, u, v, W, H):
        if f in ("up", "down"): return None
        return c if (u + v) % 6 == 0 or (u - v) % 6 == 0 else None
    return t


def capuz(sem=0):
    """pano roxo em três tons: pregas em pé e uma costura pespontada"""
    c, l, e = hexc(ROXO), hexc(ROXO3), hexc(ROXO2)
    def t(f, u, v, W, H):
        if f == "down": return tom(e, -.45)
        k = (u + sem + v // 5) % 7
        col = l if k == 1 else e if k in (4, 5) else c
        if f == "up": col = l if k in (0, 1) else c
        elif v > H * .72: col = e if col != l else c
        if H > 5 and v == H - 2 and u % 2: col = tom(l, .2)                  # pesponto
        if W > 2 and u in (0, W - 1): col = tom(e, -.3)
        return col
    return t


def beira(f, u, v, W, H):
    """debrum da boca do capuz, pespontado"""
    c = hexc(ROXO3)
    if f == "down": return tom(c, -.3)
    if (u + v) % 4 == 0: return tom(c, .25)
    return c if f in ("north", "up") else hexc(ROXO)


def pluma(cor, ponta=False, raiz=.3):
    """uma pena larga: preta na raiz, roxa no meio e, só nas primárias, laranja na ponta em bico"""
    c, preto = hexc(cor), hexc("17111f")
    def t(f, u, v, W, H):
        if f == "down": return None
        if f == "up": return preto
        meio = abs(u - (W - 1) / 2)
        if f in ("north", "south") and H - 1 - v < meio * 1.6 - .8: return None
        col = preto if v < H * raiz + (u % 2) else c
        if ponta and v >= H * .8 + meio * .8:
            col = tom(hexc(LARANJA), .2 if v > H - 4 else 0)
        elif ponta and v >= H * .8 - 2 + meio * .8: col = tom(c, -.45)
        if f not in ("north", "south"): return tom(col, -.35)
        if u == 0: col = tom(col, -.45)
        elif u == W - 1: col = tom(col, -.2)
        elif meio < 1: col = tom(col, .22)                                  # raque
        elif (v + u) % 5 == 0: col = tom(col, .09)
        return col
    return t


def osso(f, u, v, W, H):
    c = hexc(OSSO)
    if f == "up": return hexc(OSSO3)
    if f == "down": return hexc(OSSO2)
    if v >= H - 1 or (W > 2 and u == W - 1): return tom(hexc(OSSO2), -.22)
    if v == 0 or u == 0: return hexc(OSSO3)
    return hexc(OSSO2) if acaso("o", W, H, u // 2, v // 2) > .82 else c


def bico(f, u, v, W, H):
    c = hexc("efe2bf")
    if f == "up": return hexc("fff4d6")
    if f == "down": return tom(c, -.5)
    if f == "north": return tom(c, -.22) if (u == 0 and W > 2) or v == H - 1 else c
    return tom(c, -.45) if v >= H - 1 else tom(c, -.08)


def corpete(f, u, v, W, H):
    """ampulheta pintada: decote em V no alto e a cintura recortada em renda escura dos dois lados"""
    c = hexc(COURO)
    if f == "up": return tom(c, .12)
    if f == "down": return tom(c, -.4)
    m, y = abs(u - (W - 1) / 2), 20.4 - (v + .5) / 2
    aperto = max(0, 1 - abs(y - 15.3) / 3.6)
    if f in ("north", "south"):
        meia = (W - 1) / 2 - aperto * 4.6                                   # meia-largura do couro
        if m > meia: return hexc("120c16") if (u + v) % 2 else hexc("241a2b")
        if m > meia - 1.2: return hexc(TIRA)                                # debrum que desenha a cintura
        if f == "north" and y > 18.6 and m < (y - 18.6) * 2.1: return hexc("1a1220")    # decote
        if f == "north" and m < 1: return hexc(TIRA) if v % 3 == 0 else tom(c, -.35)
        return tom(c, .18) if int(m) % 4 == 2 else c
    return hexc("1a1220") if aperto > .35 else tom(c, -.1)


def fivela(f, u, v, W, H):
    if f == "north" and abs(u - (W - 1) / 2) < 1.4: return hexc("d0b47e") if v == 0 else hexc("8d7047")
    return tom(hexc(TIRA), .12 if f == "up" else -.3 if v == H - 1 or u in (0, W - 1) else 0)


def monta(A):
    c, p = A.caixa, A.par
    cp, escuro = capuz(), liso("100a16", False)

    # ---- capuz rente à cabeça: paredes finas, boca em V, sombra funda e a ponta que cai na nuca
    c("elmo", "head", (-5.0, 32.45, -4.9), (5.0, 33.05, 4.9), cp)
    c("elmo", "head", (-3.2, 33.0, -3.6), (3.2, 33.8, 4.4), capuz(2))
    p("elmo", "head", (-5.15, 31.9, -4.6), (-2.7, 33.0, 4.7), capuz(7), [0, 0, 32], [-3.9, 32.5, 0])
    p("elmo", "head", (-5.05, 24.3, -4.7), (-4.6, 32.55, 4.85), cp)
    c("elmo", "head", (-4.65, 24.1, 4.6), (4.65, 32.5, 5.05), capuz(3))
    # abertura em V: duas abas inclinadas que se encontram no alto da testa
    p("elmo", "head", (-5.7, 32.3, -5.6), (.3, 33.4, -4.85), beira, [0, 0, 25], [0, 33.2, -5.2])
    p("elmo", "head", (-5.3, 24.4, -5.5), (-4.45, 30.8, -4.8), beira, [0, 0, -3], [-4.9, 31.6, -5])
    p("elmo", "head", (-4.95, 24.2, -5.15), (-3.55, 27.0, -4.75), capuz(1), [0, 0, 22], [-4.6, 25, -5])
    # ponta do capuz: três degraus que afinam e descem pelas costas
    c("elmo", "head", (-3.4, 27.0, 5.0), (3.4, 31.6, 5.8), capuz(4))
    c("elmo", "head", (-2.2, 23.8, 5.55), (2.2, 28.2, 6.35), capuz(5))
    c("elmo", "head", (-1.0, 20.9, 6.05), (1.0, 24.6, 6.7), capuz(6))
    # sombra funda em volta da máscara
    c("elmo", "head", (-4.62, 24.6, -4.9), (4.62, 32.6, -4.76), liso("0a060e", False))

    # ---- crânio de corvo: testa arredondada, órbitas fundas e o bico que desce em degraus
    cranio = desenho(["    llllllll    ", "  llllbllbllll  ", " llbbbbllbbbbll ", "lbkkkkbbbbkkkkbl", "bkkkkkkbbkkkkkkb", "kkkkkkkbbkkkkkkk",
                      "bkkkkkkbbkkkkkkb", "dbkkkkbbbbkkkkbd", " ddbbbbkkbbbbdd ", "     dbbbbd     "],
                     {"k": "0c080c", "l": "bfa983", "b": "a38d68", "d": "7d6a4c"})
    c("elmo", "head", (-3.4, 26.7, -5.5), (3.4, 31.6, -4.95), por(liso("8a7555"), north=cranio))
    c("elmo", "head", (-1.0, 27.2, -7.0), (1.0, 29.5, -5.4), bico)
    c("elmo", "head", (-.85, 25.9, -8.1), (.85, 28.5, -6.8), bico)
    c("elmo", "head", (-.65, 24.6, -8.85), (.65, 27.2, -7.9), bico)
    c("elmo", "head", (-.4, 23.3, -8.75), (.4, 24.9, -8.05), liso("c9b892"))

    # ---- peito: colo de renda, corpete com cintura, busto e fivelas; só o lado da asa tem ombro vestido
    c("peito", "body", (-4.34, 19.8, -2.34), (4.34, 24.25, 2.34), renda("241a2b", 2))
    c("peito", "body", (-4.42, 12.7, -2.52), (4.42, 20.4, 2.52), corpete)
    p("peito", "body", (-4.3, 18.3, -3.4), (-.9, 20.9, -2.5), por(liso(COURO), north=desenho(
        ["aaaaac ", "abbbbbc", "bbbbbbc", "cbbbbcc", " ccccc "], {"a": "8a604c", "b": "573428", "c": "2a1714"}), up=liso("8a604c", False)))
    for y, m in ((16.9, 1.5), (15.1, 1.3)):
        c("peito", "body", (-m, y, -3.0), (m, y + .8, -2.45), fivela)
    c("peito", "body", (-4.55, 12.4, -2.85), (4.55, 13.5, 2.85), couro("9a6b45", "d0b47e"))     # cinto claro
    c("peito", "body", (-1.0, 12.1, -3.3), (1.0, 13.8, -2.8), fivela)
    c("peito", "body", (-4.9, 22.9, -2.9), (-1.6, 24.5, 3.1), capuz(5))                        # gola só do lado da asa
    p("peito", "body", (-2.6, 20.4, -2.75), (-1.9, 24.4, -2.4), couro(TIRA), [0, 0, -28], [-2.2, 22.4, -2.6])   # alças em V
    # braço da asa: couro colado; o outro: renda nua com um bracelete
    c("peito", "rightArm", (-8.3, 17.6, -2.3), (-3.7, 24.2, 2.3), renda("241a2b", 5))
    c("peito", "leftArm", (3.7, 13.2, -2.28), (8.28, 24.15, 2.28), renda("33243f", 3))
    c("peito", "rightArm", (-8.35, 12.9, -2.4), (-3.68, 18.0, 2.4), couro(COURO, COURO2))
    c("peito", "rightArm", (-8.38, 16.9, -2.43), (-3.69, 17.7, 2.43), couro(TIRA))
    c("peito", "leftArm", (3.7, 12.9, -2.36), (8.34, 15.4, 2.36), couro(COURO, COURO2))

    # ---- a asa em leque: pena a pena a partir do ombro direito, de quase deitada a quase em pé
    ombro = (-6.6, 25.2)
    def leque(osso_, ang, longo, larg, z, tinta, rx=0):
        x, y = ombro
        c("peito", osso_, (x - larg / 2, y - longo, z), (x + larg / 2, y, z + .55), tinta, [rx, 0, -ang], [x, y, z])
    # primárias (atrás, longas, ponta laranja)
    for i, (ang, longo) in enumerate(((98, 10.4), (86, 10.4), (74, 12.8), (62, 11.8), (50, 14.8), (39, 14.2), (29, 18.0), (19, 17.4), (10, 20.4), (2, 17.8))):
        leque("body" if i < 4 else "capa", ang, longo, 3.0, 3.3 + .09 * i, pluma(ROXO if i % 2 else "35303f", i % 3 != 1, .2 if i % 2 else .45), 0 if i < 6 else -3)
    # secundárias (meio, roxas)
    for i, (ang, longo) in enumerate(((92, 7.2), (76, 8.2), (60, 9.0), (45, 10.0), (31, 11.4), (18, 12.4), (6, 12.8))):
        leque("body" if i < 4 else "capa", ang, longo, 3.0, 2.65 + .08 * i, pluma(ROXO3 if i % 2 else ROXO, False, .34))
    # coberteiras (na frente, curtas, quase pretas)
    for i, (ang, longo) in enumerate(((86, 4.8), (63, 5.6), (40, 6.4), (17, 7.0))):
        leque("body", ang, longo, 3.0, 2.0 + .1 * i, pluma("2c1b42", False, .65))
    # a raiz passa por cima do ombro e desce um pouco na frente
    c("peito", "rightArm", (-8.8, 24.0, -2.9), (-4.4, 25.4, 3.0), barrado("2c1b42", None, 3, 3, dente=1))
    for i, (ang, longo) in enumerate(((70, 4.6), (44, 5.4), (18, 6.0))):
        x, y = -6.4, 24.9
        c("peito", "body", (x - 1.3, y - longo, -3.6 + .14 * i), (x + 1.3, y, -3.05 + .14 * i), pluma(ROXO, i == 1, .4), [0, 0, -ang], [x, y, -3.3])

    # ---- calça: meia de renda com a coxa à vista, correia, saia curta de penas e placas de osso
    p("calca", "rightLeg", (-4.2, .4, -2.28), (.12, 12.25, 2.28), arrastao("2a1c28"))
    c("calca", "leftLeg", (-.16, 7.9, -2.45), (4.36, 8.7, 2.45), couro(TIRA))
    c("calca", "body", (-4.6, 10.9, -2.75), (4.6, 12.5, 2.75), barrado(ROXO2, None, 3, 2, dente=1))
    p("calca", "saia_r", (-5.0, 8.1, -3.45), (-.1, 12.45, -2.9), barrado(ROXO, LARANJA, 3, 1, .34, 2), [-9, 0, 0], [-2.5, 12.45, -3])
    p("calca", "saia_r", (-5.0, 8.2, 2.95), (-.1, 12.45, 3.5), barrado(ROXO, None, 3, 4), [11, 0, 0], [-2.5, 12.45, 3])
    p("calca", "saia_r", (-4.8, 6.4, 2.75), (-.16, 10.2, 3.25), barrado(ROXO2, LARANJA, 4, 5, .5), [13, 0, 0], [-2.5, 10.2, 3])
    p("calca", "saia_r", (-5.55, 8.4, -3.1), (-5.0, 12.4, 3.1), barrado(ROXO, None, 3, 7), [0, 0, -18], [-5.1, 12.4, 0])
    p("calca", "saia_r", (-5.35, 6.4, -2.8), (-4.75, 11.0, 2.8), barrado(ROXO, LARANJA, 4, 8, .55, 3), [0, 0, -22], [-5, 11, 0])
    # placas de osso: travessa no quadril e dois dedos
    p("calca", "saia_r", (-5.9, 11.3, -4.0), (-2.6, 12.6, -3.3), osso, [0, 0, 9], [-4, 12, -3.6])
    p("calca", "saia_r", (-5.75, 8.8, -4.05), (-4.8, 11.5, -3.45), osso, [-5, 0, -18], [-5.2, 11.5, -3.8])
    p("calca", "saia_r", (-4.55, 9.7, -4.0), (-3.6, 11.6, -3.4), osso, [-5, 0, -8], [-4, 11.6, -3.8])

    # ---- botas altas e justas: punho claro, barrado curto de penas, salto
    p("bota", "rightLeg", (-4.32, 1.1, -2.42), (-.14, 6.6, 2.42), couro("2a1c1b"))
    p("bota", "rightLeg", (-4.5, 6.2, -2.6), (-.1, 7.3, 2.6), couro(TIRA))
    p("bota", "rightLeg", (-4.45, 3.9, -2.55), (-.11, 4.7, 2.55), couro(COURO2))
    p("bota", "rightLeg", (-4.62, 2.6, -2.75), (-.08, 4.6, -2.3), barrado(ROXO, None, 3, 1, dente=2), [-9, 0, 0], [-2.4, 4.6, -2.5])
    p("bota", "rightLeg", (-4.7, 2.6, -2.4), (-4.3, 4.7, 2.4), barrado(ROXO, None, 3, 6, dente=2), [0, 0, -9], [-4.4, 4.7, 0])
    p("bota", "rightLeg", (-4.45, .05, -4.0), (-.16, 1.6, 2.5), couro("1d1213"))
