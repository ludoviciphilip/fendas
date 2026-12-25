"""Viúva da Lua: capuz fechado com o rosto no breu, gola alta de beiras de prata, ombreiras em meia-lua, manto preto
fendido em prata até o pé e capa de céu estrelado. O céu (`ceu`) também serve à Rainha e ao Astrônomo."""
from kit import *
import math
from viuva_lua_f import preto, prata_solida, mundo, trilho, descola, lados, PR, PRE, PRC, N, N2, NC, NL

ARD, ARDE, ARDC, BREU = "333741", "252831", "434855", "040305"    # ardósia do capuz e da gola


def ceu(meia, y0, y1, sem=0, fundo=("070a18", "10162e", "1d2545"), passo=1.0, ponta=2):
    """pano de céu noturno (capa): contorno em degraus por `meia(y)` = meia-largura; estrelas poucas, mais embaixo.
    A caixa vai de -maior a +maior em x e de y0 a y1; só as faces de frente e de costas."""
    a, b, c = map(hexc, fundo)
    def t(f, u, v, W, H):
        if f not in ("north", "south"): return None
        x = (u + .5) / PPU - W / PPU / 2
        y = y1 - (v + .5) / H * (y1 - y0)
        h = meia(int(y / passo) * passo + passo / 2)
        dente = (0, .9, .4, 1.4, .2, 1.1, .6)[int((x + 30) / 1.0 + sem) % 7] * ponta * .7
        if abs(x) > h or y < y0 + dente: return None
        d = 1 - (y - y0) / (y1 - y0)                       # 0 no alto, 1 na barra
        base = a if d < .35 else b if d < .7 else c
        if acaso("nu", sem, u // 3, v // 4) > .72: base = tom(base, .07)
        r = acaso("es", sem, u, v)
        if r > .992 - .012 * d: return (hexc("eef4ff"), True)
        if r > .965 - .035 * d: return hexc("7f93bd")
        if acaso("es2", sem, u // 2, v // 2) > .955 - .05 * d: return hexc("46557f")
        if abs(x) > h - .5: return tom(base, .12)
        return base
    return t


def ceu_lado(z0, atras, y0, y1, sem=0, fundo=("070a18", "10162e", "1d2545")):
    """o mesmo céu nas dobras laterais da capa (para `lados`): de `z0` até o pano de trás, `atras(y)`"""
    a, b, c = map(hexc, fundo)
    def t(z, y):
        zb = atras(y)
        if not z0 <= z <= zb + .3 or y < y0 + (0, .9, .3, 1.3)[int(z * 2 + 40) % 4]: return None
        d = 1 - (y - y0) / (y1 - y0)
        base = a if d < .3 else b if d < .65 else c
        r = acaso("dl", sem, int(z * 2 + 40), int(y * 2))
        if r > .985: return (hexc("eef4ff"), True)
        if r > .94: return hexc("7f93bd")
        if z < z0 + .5: return tom(base, .12)
        return tom(base, -.12) if int(z * 2 + 40) % 5 == 0 else base
    return t


def ardosia(f, u, v, W, H):
    c = hexc(ARD)
    if f == "up": return hexc(ARDC)
    if f == "down": return hexc(ARDE)
    if v == 0: return hexc(ARDC)
    if W > 3 and (u in (0, W - 1) or v == H - 1): return hexc(ARDE)
    return tom(c, -.08) if v > H * .65 else c


def capuz(x, y):
    """arco do rosto: breu total"""
    a = abs(x)
    topo = 30.9 - (0 if a < 1.2 else .7 if a < 2.2 else 1.7)
    if a < 3.2 and 24.3 < y < topo: return hexc(BREU)


def gola_frente(x0, x1, interno, alto):
    """aba da gola: sobe em diagonal do meio do peito até o ombro, com beira de prata"""
    def arte(x, y):
        a = abs(x)
        topo = 24.6 + (alto - 24.6) * min(1, max(0, (a - 1.4) / 3.0))
        topo = int(topo * 2) / 2
        if y > topo: return ""
        if y > topo - .9: return hexc(PRC if y > topo - .4 else PR)
        if a < 1.9: return hexc(PRE)
    return arte


def manto_frente(x, y):
    a = abs(x)
    if y < 1.5 and a > 3.3: return hexc(PR if y > .9 else PRE)
    if trilho(a, y, [(1.15, 13), (1.6, 9.4), (2.2, 8), (2.8, 6.6), (3.6, 5.4), (3.7, 4.4), (5.2, 4.2)], .36): return hexc(PRC if y > 7 else PR)
    if trilho(a, y, [(1.1, 12), (1.25, 7.4), (2.0, 4.6), (2.9, 2.6), (3.4, 1.2)], .34): return hexc(PR if y > 3 else PRE)
    if a < 1.0: return hexc("17161c" if int(x * 2 + 20) % 3 else N2)


def peito_frente(x, y):
    a = abs(x)
    if trilho(a, y, [(3.2, 21.0), (2.4, 18.4), (1.0, 14.6)], .36): return hexc(PR if y > 17 else PRE)
    if a < .7 and y < 20: return hexc(N2)


def monta(A):
    c, p = A.caixa, A.par

    # ---- elmo: capuz cúbico com o arco escuro
    c("elmo", "head", (-4.75, 23.9, -4.8), (4.75, 33.2, 4.8), mundo(-4.75, 4.75, 23.9, 33.2, ardosia, capuz))
    p("elmo", "head", (-4.9, 24.0, -4.95), (-3.4, 29.0, -4.7), ardosia)
    c("elmo", "head", (-4.3, 33.1, -4.3), (4.3, 33.6, 4.3), ardosia)

    # ---- peito: gola alta, peitoral de prata, casaco, cinto, ombreiras de meia-lua, mangas e capa
    c("peito", "body", (-4.4, 12.8, -2.5), (4.4, 24.2, 2.5), mundo(-4.4, 4.4, 12.8, 24.2, preto(N, False), peito_frente))
    for x0, x1 in ((-5.9, -.9), (.9, 5.9)):
        c("peito", "body", (x0, 22.6, -5.05), (x1, 29.8, -4.65),
          por(mundo(x0, x1, 22.6, 29.8, ardosia, gola_frente(x0, x1, .9, 29.8), ("north", "south")), up=lambda *a: None))
    # paredes da gola: lados e nuca, com aro de prata
    p("peito", "body", (-6.0, 23.4, -5.0), (-5.4, 29.0, 3.4), ardosia)
    p("peito", "body", (-6.2, 28.8, -5.35), (-5.2, 29.6, 3.7), prata_solida)
    c("peito", "body", (-5.6, 23.4, 5.0), (5.6, 28.6, 5.6), ardosia)
    c("peito", "body", (-6.0, 28.4, 4.8), (6.0, 29.2, 5.8), prata_solida)
    # as duas placas do peito e o fecho, à frente da gola
    face = desenho(["aaaaaa", "abbbbc", "abddbc", "abddbc", "abbbbc", "cccccc"], {"a": PRC, "b": PR, "c": PRE, "d": "8b92a3"})
    p("peito", "body", (-4.2, 20.6, -5.55), (-1.1, 23.8, -2.45), por(prata_solida, north=face))
    c("peito", "body", (-1.3, 22.0, -5.3), (1.3, 23.2, -2.45), prata_solida)
    c("peito", "body", (-1.9, 20.6, -4.3), (1.9, 22.1, -2.45), placa(PRE, semente=2))
    # cinto e fivela
    c("peito", "body", (-4.75, 12.9, -3.05), (4.75, 14.4, 3.05), por(prata_solida, north=desenho(["aaaaaaaa", "bbbbbbbb", "cccccccc"], {"a": PR, "b": ARD, "c": PRE})))
    c("peito", "body", (-1.3, 12.4, -3.75), (1.3, 14.8, -3.0), por(prata_solida, north=desenho(["aaaaa", "abbba", "abcba", "abbba", "ddddd"], {"a": PRC, "b": PR, "c": ARD, "d": PRE})))
    # ombreiras: base de ardósia debruada e a meia-lua em degraus, pontas para cima
    p("peito", "rightArm", (-9.6, 22.4, -3.1), (-4.2, 24.5, 3.1), ardosia)
    p("peito", "rightArm", (-10.0, 21.7, -3.35), (-4.1, 22.6, 3.35), prata_solida)
    p("peito", "rightArm", (-8.8, 24.4, -2.5), (-5.0, 25.7, 2.5), placa(PRE, semente=6))
    for de, ate, t in (((-11.0, 23.4, -1.7), (-8.0, 26.0, 1.7), prata_solida), ((-12.4, 24.5, -1.55), (-9.6, 27.8, 1.55), prata_solida),
                       ((-12.7, 27.3, -1.35), (-10.5, 29.7, 1.35), prata_solida), ((-12.2, 29.4, -1.15), (-10.3, 31.0, 1.15), prata_solida),
                       ((-11.1, 30.6, -.9), (-9.5, 31.8, .9), prata_solida), ((-10.8, 23.9, -1.2), (-8.6, 24.8, 1.2), placa(PRE, semente=8))):
        p("peito", "rightArm", de, ate, t)
    p("peito", "rightArm", (-8.35, 11.6, -2.33), (-3.7, 22.6, 2.33), preto(N, False))
    p("peito", "rightArm", (-8.6, 18.0, -2.55), (-3.7, 19.0, 2.55), prata_solida)
    p("peito", "rightArm", (-8.65, 15.0, -2.6), (-3.7, 15.9, 2.6), prata_solida)
    p("peito", "rightArm", (-9.2, 17.7, -1.0), (-8.3, 19.3, 1.0), prata_solida)
    # capa de céu estrelado
    meia = lambda y: 5.6 + 5.0 * min(1, max(0, (23 - y) / 21))
    c("peito", "capa", (-10.6, .9, 5.9), (10.6, 26.0, 6.5), ceu(meia, .9, 26.0, 3), [6, 0, 0], [0, 26.0, 5.9])
    # duas dobras voltadas para a frente, com o mesmo céu: a capa deixa de ser uma placa
    atras = lambda y: 6.2 + (26.0 - y) * math.tan(math.radians(6))
    lados(A, "peito", "capa", 6.0, 10.3, 1.0, 21.0, 2.4, 9.6, ceu_lado(2.8, atras, 1.0, 21.0, 3))
    p("peito", "capa", (-5.6, 22.6, 2.55), (-3.8, 24.6, 5.9), liso("10162e"))

    # ---- calça: forro e o manto até o pé, em três alturas
    p("calca", "rightLeg", (-4.2, .4, -2.3), (.16, 12.3, 2.3), preto(N2, False))
    c("calca", "body", (-4.5, 11.6, -2.7), (4.5, 12.9, 2.7), preto(N, False))
    for y1, y0, m, fr in ((13.0, 9.0, 4.8, 3.0), (9.0, 4.5, 5.1, 3.2), (4.5, .2, 5.7, 3.55)):
        for osso, x0, x1 in (("saia_r", -m, .08), ("saia_l", -.08, m)):
            def costas(x, y):
                if y < 1.5 and abs(x) > 3.3: return hexc(PRE)
                if abs(x) < .5 and y < 9: return hexc(N2)
            t = mundo(x0, x1, y0, y1, preto(N, False), manto_frente)
            t = mundo(x0, x1, y0, y1, t, costas, ("south",))
            c("calca", osso, (x0, y0, -fr), (x1, y1, fr), t)
    # abas do quadril e os cantos de prata da barra
    p("calca", "saia_r", (-5.75, 7.6, -3.55), (-4.3, 12.8, 3.4), por(preto(N), west=desenho(["bbbbbb", "......", "aaaaaa"], {"a": PR, "b": NC}, base=preto(N))), [0, 0, -5], [-4.4, 12.8, 0])
    p("calca", "saia_r", (-6.0, 7.3, -3.8), (-3.7, 8.4, 3.6), prata_solida)
    p("calca", "saia_r", (-5.75, .25, -3.8), (-3.4, 1.3, 3.75), prata_solida)

    # ---- botas
    p("bota", "rightLeg", (-4.35, 1.2, -2.55), (-.3, 6.0, 2.55), preto(NC))
    p("bota", "rightLeg", (-4.5, 5.6, -2.7), (-.25, 6.5, 2.7), prata_solida)
    p("bota", "rightLeg", (-4.45, 0, -3.3), (-.3, 1.4, 2.65), placa(ARDE, semente=5))
    descola(A)
