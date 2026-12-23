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


def capuz(sem=0):
    """pano roxo com vincos deitados"""
    c = hexc(ROXO)
    def t(f, u, v, W, H):
        if f == "down": return tom(c, -.55)
        col = tom(c, .15) if f == "up" else c if v < H * .65 else tom(c, -.18)
        if f != "up" and (v + u // 5 + sem) % 6 == 0: col = tom(col, -.22)
        if f == "up" and (u // 3 + v // 4 + sem) % 4 == 0: col = tom(c, .22)
        if W > 2 and u in (0, W - 1): col = tom(col, -.35)
        return col
    return t


def beira(f, u, v, W, H):
    """debrum da boca do capuz"""
    c = hexc(ROXO3)
    if f in ("up", "down"): return tom(c, -.1)
    if f == "north": return tom(c, -.45) if u == 0 or u == W - 1 else tom(c, .06 if v % 5 else -.2)
    return tom(hexc(ROXO), -.12)


def osso(f, u, v, W, H):
    c = hexc(OSSO)
    if f == "up": return hexc(OSSO3)
    if f == "down": return hexc(OSSO2)
    if v >= H - 1 or (W > 2 and u == W - 1): return tom(hexc(OSSO2), -.22)
    if v == 0 or u == 0: return hexc(OSSO3)
    return hexc(OSSO2) if acaso("o", W, H, u // 2, v // 2) > .82 else c


def bico(f, u, v, W, H):
    c = hexc(OSSO)
    if f == "up": return hexc(OSSO3) if 0 < u < W - 1 else hexc(OSSO2)
    if f == "down": return tom(c, -.55)
    if f == "north": return tom(c, -.5) if u == 0 or u == W - 1 or v == H - 1 else hexc(OSSO3)
    return tom(c, -.5) if v >= H - 1 else hexc(OSSO3) if v == 0 else c


def corpete(f, u, v, W, H):
    c = hexc(COURO)
    if f == "up": return tom(c, .12)
    if f == "down": return tom(c, -.4)
    m = abs(u - (W - 1) / 2)
    if f == "south" and m < 2.2: return hexc(TIRA) if (v + int(m)) % 4 == 0 else tom(c, -.45)
    k = int(m) % 4 if f in ("north", "south") else u % 4
    col = tom(c, .2) if k == 3 else tom(c, -.3) if k == 0 and m > 1 else c
    if f == "north" and m < 1: col = tom(c, .14)
    if v >= H - 2: col = tom(col, -.25)
    return col


def fivela(f, u, v, W, H):
    if f == "north" and abs(u - (W - 1) / 2) < 1.4: return hexc("b59a6a") if v == 0 else hexc("7c633f")
    return tom(hexc(TIRA), .12 if f == "up" else -.3 if v == H - 1 or u in (0, W - 1) else 0)


def monta(A):
    c, p = A.caixa, A.par
    cp, escuro = capuz(), liso("100a16", False)

    # ---- capuz: boca funda, debrum claro e o cocuruto em dois degraus
    c("elmo", "head", (-5.55, 32.8, -5.5), (5.55, 33.6, 5.3), cp)
    c("elmo", "head", (-4.7, 33.4, -3.6), (4.7, 34.3, 5.6), capuz(2))
    p("elmo", "head", (-5.75, 24.2, -5.4), (-4.8, 32.9, 5.1), cp)
    c("elmo", "head", (-5.3, 23.9, 4.8), (5.3, 32.85, 5.85), capuz(3))
    c("elmo", "head", (-5.6, 32.45, -6.35), (5.6, 33.5, -5.35), beira)
    p("elmo", "head", (-5.85, 24.5, -6.2), (-4.55, 32.6, -5.3), beira)
    # sombra atrás da máscara e lenço roxo cobrindo o queixo
    c("elmo", "head", (-4.75, 26.0, -4.93), (4.75, 32.75, -4.76), escuro)
    c("elmo", "head", (-4.6, 23.7, -5.15), (4.6, 26.6, -4.77), capuz(1))
    # ---- crânio de corvo: testa arredondada, órbitas fundas e o bico que desce em degraus
    cranio = desenho(["    llllllll    ", "  llllbllbllll  ", " llbbbbllbbbbll ", "lbkkkkbbbbkkkkbl", "bkkkkkkbbkkkkkkb", "kkkkkkkbbkkkkkkk",
                      "bkkkkkkbbkkkkkkb", "dbkkkkbbbbkkkkbd", " ddbbbbkkbbbbdd ", "     dbbbbd     "],
                     {"k": "0c080c", "l": OSSO3, "b": OSSO, "d": OSSO2})
    c("elmo", "head", (-3.8, 26.6, -5.55), (3.8, 31.9, -4.95), por(osso, north=cranio))
    c("elmo", "head", (-2.6, 31.6, -5.45), (2.6, 32.4, -4.9), osso)
    c("elmo", "head", (-1.3, 26.8, -7.0), (1.3, 29.2, -5.4), bico)
    c("elmo", "head", (-1.0, 25.6, -8.3), (1.0, 28.2, -6.8), bico)
    c("elmo", "head", (-.72, 24.3, -9.1), (.72, 27.0, -8.0), bico)
    c("elmo", "head", (-.45, 23.0, -9.0), (.45, 24.6, -8.2), liso("7a684c"))
    c("elmo", "head", (-2.2, 25.7, -5.7), (2.2, 26.8, -5.1), por(liso(OSSO2), north=desenho(["bbbbbbbb", "kbkbbkbk"], {"b": OSSO2, "k": "2a2018"})))

    # ---- peito: colo de tule, corpete, busto e fivelas
    c("peito", "body", (-4.34, 19.8, -2.34), (4.34, 24.25, 2.34), renda("241a2b", 2))
    c("peito", "body", (-4.45, 12.7, -2.55), (4.45, 20.6, 2.55), corpete)
    p("peito", "body", (-4.2, 18.5, -3.5), (-.2, 21.6, -2.5), por(liso(COURO), north=desenho(
        ["  aaaa  ", " abbbbc ", "abbbbbbc", "bbbbbbbc", "cbbbbbcc", " cccccc "], {"a": "6a4840", "b": "49312b", "c": "241513"}),
        up=liso("6a4840", False)))
    p("peito", "body", (-4.4, 20.6, -2.75), (-1.5, 22.6, -2.4), por(renda("241a2b", 1), north=couro(COURO2)), [0, 0, -24], [-3, 21, -2.6])
    for y, m in ((17.0, 1.9), (15.3, 1.7), (13.6, 1.9)):
        c("peito", "body", (-m, y, -3.05), (m, y + .85, -2.5), fivela)
    c("peito", "body", (-4.7, 12.0, -2.9), (4.7, 13.15, 2.9), couro("241716"))
    # capelo roxo nos ombros, em duas voltas
    c("peito", "body", (-5.2, 22.5, -3.3), (5.2, 24.45, 3.5), capuz(5))
    c("peito", "body", (-4.9, 19.8, 2.7), (3.9, 22.8, 3.3), rasgado(capuz(7), 3, 4, 3))
    # braços: tule em cima, braçadeira de couro com duas tiras
    p("peito", "rightArm", (-8.3, 17.6, -2.3), (-3.7, 24.2, 2.3), renda("241a2b", 5))
    p("peito", "rightArm", (-8.4, 13.0, -2.4), (-3.66, 17.8, 2.4), couro(COURO, COURO2))
    p("peito", "rightArm", (-8.6, 16.8, -2.6), (-3.72, 17.9, 2.6), couro("2b2130"))

    # ---- a asa (só no ombro direito): raiz sobre o ombro, telhas de penas por fora e um leque visto de frente
    def telha(osso_, x, topo, baixo, z0, z1, tinta, rz, rx=0):
        """fileira vista de lado; o pé abre para fora (rz<0) e a fileira de cima cobre a de baixo"""
        c("peito", osso_, (x - .45, baixo, z0), (x + .45, topo, z1), tinta, [rx, 0, rz], [x, topo, (z0 + z1) / 2])
    c("peito", "body", (-10.2, 24.5, -3.0), (-4.85, 26.8, 3.8), barrado(ROXO, None, 3, 3, dente=2))
    c("peito", "body", (-9.0, 26.5, -2.2), (-5.7, 27.7, 3.0), barrado(ROXO3, None, 3, 5, dente=1))
    # coberteiras roxas de ponta laranja, depois ardósia, depois laranja, e as primárias até a canela
    telha("body", -10.5, 26.9, 21.0, -3.3, 4.2, barrado(ROXO3, LARANJA, 4, 11, .45, 6), -28)
    telha("body", -10.0, 25.6, 17.4, -3.5, 1.2, barrado(NOITE, None, 4, 13, dente=6), -22)
    telha("body", -10.2, 24.8, 16.0, .9, 5.8, barrado(NOITE, None, 4, 2, dente=6), -20)
    telha("capa", -10.2, 20.6, 10.4, -3.2, 1.8, barrado(ROXO, LARANJA, 4, 17, .5, 6), -12)
    telha("capa", -10.8, 19.8, 8.6, 1.5, 6.6, barrado("3d1c58", LARANJA, 4, 19, .45, 6), -13, 7)
    telha("capa", -9.9, 15.6, 5.0, -2.8, 2.4, barrado(NOITE, None, 4, 23, dente=9), -6)
    telha("capa", -10.05, 14.8, 3.0, 1.9, 6.6, barrado(ROXO2, None, 4, 29, dente=10), -7, 9)
    # leque da frente e de trás: placas largas em diagonal saindo do ombro
    def leque(osso_, z, ang, longo, larg, tinta, x=-8.6, y=26.6):
        c("peito", osso_, (x - larg / 2, y - longo, z), (x + larg / 2, y, z + .7), tinta, [0, 0, -ang], [x, y, z])
    leque("body", -3.95, 58, 8.6, 3.8, barrado(ROXO, LARANJA, 2, 31, .45), -7.8, 27.4)
    leque("body", -3.7, 38, 11.8, 4.0, barrado(NOITE, None, 2, 37, dente=5), -8.6, 26.4)
    leque("capa", -3.45, 22, 16.6, 4.0, barrado("3d1c58", LARANJA, 2, 41, .36, 5), -9.3, 24.8)
    leque("capa", -3.2, 11, 20.6, 3.4, barrado(NOITE, None, 2, 43, dente=8), -10.6, 23.2)
    leque("body", 4.55, 56, 9.4, 4.2, barrado(ROXO3, LARANJA, 2, 47, .45), -7.8, 27.3)
    leque("body", 4.85, 34, 13.0, 4.4, barrado(NOITE, None, 2, 53, dente=5), -8.4, 26.2)
    leque("capa", 5.15, 19, 17.6, 4.4, barrado("3d1c58", LARANJA, 2, 59, .34, 5), -9.4, 24.6)
    leque("capa", 5.45, 7, 21.0, 4.0, barrado(NOITE, None, 2, 61, dente=8), -10.4, 23.4)
    # forro por dentro, roxo quase preto, entre o braço e o corpo (atrás)
    c("peito", "capa", (-9.6, 8.5, 2.9), (-3.4, 23.6, 3.5), barrado(ROXO2, None, 3, 11, dente=6), [6, 0, -3], [-6.5, 23.6, 3.2])

    # ---- calça: meia de tule, saia curta de penas (mais comprida dos lados) e placas de osso
    p("calca", "rightLeg", (-4.22, .4, -2.3), (.14, 12.25, 2.3), renda("21161c", 3))
    c("calca", "body", (-4.6, 10.9, -2.75), (4.6, 12.4, 2.75), barrado(ROXO2, None, 3, 2, dente=1))
    # saia de cima (roxa) e de baixo (ponta laranja); a de baixo entra sob a de cima
    p("calca", "saia_r", (-5.0, 8.4, -3.55), (-.1, 12.45, -3.0), barrado(ROXO, LARANJA, 3, 1, .22), [-10, 0, 0], [-2.5, 12.45, -3])
    p("calca", "saia_r", (-4.85, 7.1, -3.3), (-.16, 10.4, -2.8), barrado(ROXO2, LARANJA, 4, 2, .6, 3), [-9, 0, 0], [-2.5, 10.4, -2.9])
    p("calca", "saia_r", (-5.0, 8.0, 2.95), (-.1, 12.45, 3.5), barrado(ROXO, None, 3, 4), [11, 0, 0], [-2.5, 12.45, 3])
    p("calca", "saia_r", (-4.8, 5.6, 2.75), (-.16, 10.0, 3.25), barrado(ROXO2, LARANJA, 4, 5, .5), [13, 0, 0], [-2.5, 10, 3])
    p("calca", "saia_r", (-5.55, 7.6, -3.2), (-5.0, 12.4, 3.2), barrado(ROXO, None, 3, 7), [0, 0, -17], [-5.1, 12.4, 0])
    p("calca", "saia_r", (-5.35, 4.3, -3.0), (-4.75, 10.6, 3.0), barrado(ROXO, LARANJA, 4, 8, .55, 5), [0, 0, -20], [-5, 10.6, 0])
    # placas de osso: travessa no quadril e três dedos pendurados
    p("calca", "saia_r", (-5.75, 11.4, -4.15), (-2.3, 12.75, -3.4), osso, [0, 0, 8], [-4, 12, -3.8])
    p("calca", "saia_r", (-5.6, 8.2, -4.25), (-4.55, 11.6, -3.65), osso, [-5, 0, -16], [-5, 11.6, -4])
    p("calca", "saia_r", (-4.35, 8.8, -4.2), (-3.35, 11.5, -3.6), osso, [-5, 0, -8], [-3.8, 11.5, -4])
    p("calca", "saia_r", (-3.15, 9.5, -4.15), (-2.3, 11.7, -3.55), osso, [-5, 0, 0], [-2.7, 11.7, -4])

    # ---- botas de cano alto: punho, fivela com penas roxas, salto
    p("bota", "rightLeg", (-4.42, 1.2, -2.5), (-.12, 8.1, 2.5), couro("2a1c1b"))
    p("bota", "rightLeg", (-4.6, 7.5, -2.68), (-.1, 8.7, 2.68), couro(COURO))
    p("bota", "rightLeg", (-4.65, 5.5, -2.78), (-.08, 6.5, 2.78), couro(TIRA))
    p("bota", "rightLeg", (-4.85, 2.6, -2.98), (-.06, 5.7, -2.5), barrado(ROXO, None, 3, 1, dente=3), [-7, 0, 0], [-2.4, 5.7, -2.6])
    p("bota", "rightLeg", (-4.85, 2.6, 2.5), (-.06, 5.7, 2.98), barrado(ROXO, None, 3, 3, dente=3), [7, 0, 0], [-2.4, 5.7, 2.6])
    p("bota", "rightLeg", (-4.55, .05, -4.3), (-.1, 1.1, 2.55), couro("1d1213"))
