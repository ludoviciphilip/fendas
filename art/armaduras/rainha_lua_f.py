"""Rainha da Lua, corte feminino: a bruxa branca. Chapéu de aba larga em degraus com a ponta caída, manto de neve em
tufos que cobre ombros e costas, corpete gelo com faixa azul e saia em A de folhas brancas sobre a anágua azul-gelo."""
import math
from kit import *
from viuva_lua_f import prata_solida, mundo, descola, PR, PRE, PRC

BR, BR2, AZG, AZG2, AZF = "edf1f7", "d5dfec", "b7c8e0", "94a9ca", "6d81a6"     # brancos e azuis de gelo
NV, NV2, NVC = "1c2244", "11152d", "2e3765"                                    # fita do chapéu


def folha(cor=BR, borda=AZG2):
    """folha de pano: luz no alto, sombra embaixo e contorno de gelo"""
    c, b = hexc(cor), hexc(borda)
    def t(f, u, v, W, H):
        if f == "up": return tom(c, .25)
        if f == "down": return b
        if v == H - 1 and H > 2: return tom(b, -.12)
        if W > 2 and u in (0, W - 1): return b
        k = v / max(1, H - 1)
        col = tom(c, .25) if k < .3 else c if k < .72 else tuple((2 * x + y) // 3 for x, y in zip(c, b))
        return col
    return t


def pelo(y1, sem=0, cor=("e4e9f1", "c0cad9", "8d9bb4"), rasga=2):
    """neve felpuda em fileiras de tufos: cada fileira clareia no alto e tem sombra ondulada embaixo; `y1` = topo da caixa,
    para as fileiras continuarem de uma caixa à outra"""
    a, b, c = map(hexc, cor)
    def t(f, u, v, W, H):
        if f == "down": return c
        if f == "up": return tom(a, .1) if acaso("pu", sem, u // 2, v // 2) > .25 else b
        onda = (0, 1, 2, 2, 1, 0, 1, 1)[((u + sem) // 1) % 8]
        k = (int((33 - y1) * PPU) + v - onda + 16) % 7
        col = c if k == 6 else b if k >= 4 else a
        r = acaso("pl", sem, u // 2, (v - onda) // 2)
        if r > .88 and k < 5: col = a
        elif r < .08: col = b
        lado = min(u, W - 1 - u)
        if rasga and H > 3 and v >= H - 1 - int(acaso("pr", sem, u // 2) * (rasga + .99)): return None
        if rasga > 2 and lado + (H - 1 - v) < 4: return None      # cantos redondos
        return col
    return t


def anagua(x, y):
    """pregas azul-gelo do meio da frente"""
    k = int(x * PPU + 40) % 5
    return hexc(AZG2) if k == 0 else hexc(BR2) if k == 2 else hexc(AZG)


def corpete(x, y):
    a = abs(x)
    if y > 20.6 + a * 1.9: return ""
    if y > 19.9 + a * 1.9: return hexc(BR)
    if a < .5 and y > 17: return hexc(AZG)


def aba(f, u, v, W, H):
    """aba branca; o avesso é claro, porque é o que mais se vê no jogo"""
    if f == "down": return hexc(AZG) if u in (0, W - 1) or v in (0, H - 1) else hexc(BR2) if (u // 2 + v // 2) % 5 else hexc(AZG)
    if f != "up": return hexc(BR2) if v == 0 else hexc(AZG2)
    if u in (0, W - 1) or v in (0, H - 1): return hexc(AZG)
    return hexc(BR) if u % 5 else hexc(BR2)


def monta(A):
    c, p = A.caixa, A.par

    # ---- elmo: chapéu. A aba é uma cruz de três caixas por degrau, que dá a volta recortada em escada
    c("elmo", "head", (-4.85, 31.7, -4.85), (4.85, 33.0, 4.85), liso(AZF))
    for largo, curto, meio, y0 in ((10.0, 4.6, 8.0, 32.75), (8.4, 4.0, 6.8, 33.35), (6.4, 3.2, 5.4, 33.95)):
        for i, (mx, mz) in enumerate(((largo, curto), (curto, largo), (meio, meio))):
            d = i * .07
            c("elmo", "head", (-mx, y0 + d, -mz), (mx, y0 + .6 + d, mz), aba)
    c("elmo", "head", (-4.35, 34.4, -4.35), (4.35, 36.2, 4.35), por(liso(NV), up=liso(NVC)))
    c("elmo", "head", (-1.2, 34.5, -4.75), (1.2, 36.1, -4.3), por(prata_solida, north=desenho(
        ["aaaaa", "a.bba", "ab..a", "ab..a", "a.bba", "aaaaa"], {"a": PR, "b": PRC}, base=liso(NV2, False))))
    copa = [(36.2, 37.6, 3.75, -.0), (37.6, 39.0, 3.15, .1), (39.0, 40.4, 2.55, .3), (40.4, 41.6, 1.95, .6), (41.6, 42.6, 1.4, 1.1)]
    for i, (y0, y1, m, dz) in enumerate(copa):
        c("elmo", "head", (-m, y0, -m + dz), (m, y1, m + dz), folha(BR if i % 2 == 0 else BR2, AZG2))
    for de, ate in (((-.95, 42.0, 1.8), (.95, 43.0, 4.0)), ((-.75, 40.9, 3.4), (.75, 42.4, 4.8)), ((-.55, 39.6, 4.3), (.55, 41.1, 5.4)), ((-.4, 38.8, 4.0), (.4, 39.9, 4.9))):
        c("elmo", "head", de, ate, folha(BR2, AZG2))

    # ---- peito: colo, corpete, faixa azul, gola e manto de neve
    c("peito", "body", (-4.3, 19.6, -2.32), (4.3, 24.3, 2.32), lambda f, u, v, W, H: None if f == "north" and (u % 4, v % 3) == (1, 1) else hexc(BR2))
    c("peito", "body", (-4.45, 12.8, -2.6), (4.45, 22.6, 2.6), por(mundo(-4.45, 4.45, 12.8, 22.6, folha(BR2), corpete), up=lambda *a: None))
    p("peito", "body", (-4.2, 18.4, -3.35), (-.25, 20.6, -2.5), folha(BR))
    c("peito", "body", (-4.6, 14.4, -2.85), (4.6, 17.0, 2.85), folha(AZG2, AZF))
    c("peito", "body", (-4.7, 16.6, -2.95), (4.7, 17.2, 2.95), prata_solida)
    c("peito", "body", (-4.65, 12.9, -2.9), (4.65, 14.0, 2.9), folha(AZG, AZF))
    c("peito", "body", (-.9, 14.9, -3.25), (.9, 16.7, -2.8), por(prata_solida, north=desenho([" aaa", "aa  ", "aa  ", " aaa"], {"a": PRC}, base=liso(NV))))
    # lapelas de neve no peito e gola atrás do pescoço
    p("peito", "body", (-5.1, 21.3, -4.0), (-2.2, 24.7, -2.3), pelo(24.7, 3, rasga=1))
    p("peito", "body", (-4.3, 19.9, -3.75), (-2.8, 21.6, -2.4), pelo(21.6, 5, rasga=1))
    c("peito", "body", (-4.9, 22.4, 2.35), (4.9, 25.3, 4.2), pelo(25.3, 6, rasga=0))
    # ombros do manto
    p("peito", "rightArm", (-9.7, 20.4, -3.5), (-4.25, 24.9, 3.5), pelo(24.9, 1))
    p("peito", "rightArm", (-9.0, 24.6, -2.9), (-5.0, 25.7, 2.9), pelo(25.7, 2, rasga=0))
    p("peito", "rightArm", (-10.35, 17.8, -3.0), (-7.9, 21.6, 3.1), pelo(21.6, 7))
    p("peito", "rightArm", (-8.35, 13.6, -2.33), (-3.7, 24.3, 2.33), folha(AZG, AZG2))
    p("peito", "rightArm", (-8.55, 13.4, -2.55), (-3.72, 15.2, 2.55), folha(BR, AZG2))
    # manto nas costas: quatro fileiras de neve que abrem e fecham em curva
    for i, (m, y0, y1, z0, z1) in enumerate(((8.0, 20.2, 24.6, 3.3, 5.3), (9.6, 16.7, 21.2, 3.5, 6.0), (10.0, 13.3, 17.7, 3.8, 6.4), (8.4, 9.8, 14.3, 4.0, 6.3))):
        c("peito", "capa", (-m, y0, z0), (m, y1, z1), pelo(y1, 11 + i, rasga=3))
    c("peito", "capa", (-6.0, 7.9, 4.2), (6.0, 10.9, 5.9), pelo(10.9, 17))
    for x0, x1, y0, sem in ((-10.3, -8.7, 12.4, 21), (8.7, 10.3, 12.4, 23)):
        c("peito", "capa", (x0, y0, .6), (x1, 21.0, 4.6), pelo(21.0, sem, rasga=3))

    # ---- calça: meia, anágua em A e as folhas brancas por cima
    p("calca", "rightLeg", (-4.2, .4, -2.3), (.16, 12.3, 2.3), folha(AZG2, AZF))
    c("calca", "body", (-4.7, 11.6, -2.75), (4.7, 12.9, 2.75), folha(AZG, AZF))
    tiers = [(13.0, 9.6, 5.0, 3.0), (9.6, 6.4, 6.5, 3.5), (6.4, 3.3, 8.1, 4.1), (3.3, .2, 9.55, 4.7)]
    for i, (y1, y0, m, fr) in enumerate(tiers):
        for osso, x0, x1 in (("saia_r", -m, .08), ("saia_l", -.08, m)):
            t = mundo(x0, x1, y0, y1, folha(AZG, AZG2), anagua, ("north",))
            c("calca", osso, (x0, y0, -fr), (x1, y1, fr), por(t, south=folha(BR2), lados=folha(BR2)))
    # folhas da frente, das laterais e de trás: (y de baixo, y de cima, x de dentro, x de fora, z)
    for y0, y1, xa, xb, z, g in ((8.4, 13.1, 1.3, 4.8, 3.2, -7), (5.0, 10.0, 1.9, 6.3, 3.7, -8), (2.0, 6.9, 2.6, 7.9, 4.35, -8), (.3, 3.8, 3.3, 9.4, 4.95, -6)):
        p("calca", "saia_r", (-xb, y0, -z - .4), (-xa, y1, -z + .45), folha(BR), [g, 0, 0], [0, y1, -z])
        p("calca", "saia_r", (-xb + .5, y0 + .25, z - .45), (-.15, y1, z + .4), folha(BR), [-g, 0, 0], [0, y1, z])
    for y0, y1, m, z, g in ((7.8, 12.8, 5.05, 2.95, -14), (4.6, 9.6, 6.55, 3.6, -15), (1.7, 6.4, 8.15, 4.4, -13)):
        p("calca", "saia_r", (-m - .45, y0, -z), (-m, y1, z), folha(BR), [0, 0, g], [-m, y1, 0])

    # ---- botas claras
    p("bota", "rightLeg", (-4.35, 1.2, -2.55), (-.3, 6.2, 2.55), folha(BR2))
    p("bota", "rightLeg", (-4.55, 5.6, -2.75), (-.22, 7.0, 2.75), pelo(7.0, 31, rasga=1))
    p("bota", "rightLeg", (-4.45, 0, -3.3), (-.3, 1.4, 2.65), folha(AZG, AZF))
    descola(A)
