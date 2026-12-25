"""Astrônoma: venda azul, esfera armilar de latão (dois aros cruzados na altura da venda e um grande atrás), manto de
mapa estelar em sino que cobre ombros e braços, aberto só na frente com debrum de ouro, e vestido azul-noite de pregas."""
import math
from kit import *
from viuva_lua_f import trilho, descola, flanco, lados
from astronomo import anel, NV, NV2, NVC, NVL, LT, LTE, LTC

OURO, OURO2 = "c9a84e", "e3c979"

# constelações, desenhadas uma a uma: linha fina dourada e um ponto branco em cada estrela
FRENTE = [[(-8.8, 22.6), (-7.2, 20.8), (-7.9, 18.6), (-5.9, 17.2)], [(-3.4, 15.4), (-4.6, 12.8), (-6.8, 12.2), (-7.8, 9.6)],
          [(2.6, 21.4), (3.8, 19.4), (2.9, 17.6)], [(5.4, 23.2), (7.6, 21.8), (8.8, 19.4), (6.8, 16.4)], [(4.2, 12.4), (6.6, 10.4), (8.8, 11.2)]]
COSTAS = [[(-6.0, 20.0), (-3.0, 21.6), (-1.0, 18.2), (-3.6, 15.4)], [(2.0, 17.2), (5.0, 19.2), (6.6, 15.6), (3.4, 12.6)],
          [(-8.4, 11.6), (-5.4, 9.4), (-2.2, 11.2), (.2, 9.0)], [(3.0, 8.8), (6.2, 10.6), (8.6, 8.8)]]
LADO = [[(-2.6, 22.4), (-.4, 20.4), (2.0, 21.6)], [(-1.8, 17.6), (.8, 15.6), (2.8, 16.8)], [(-4.4, 12.0), (-1.4, 9.6), (1.8, 11.8), (4.6, 9.4)]]


def mapa(x, y, desenhos):
    for pts in desenhos:
        for px, py in pts:
            if abs(x - px) < .5 and abs(y - py) < .5: return (hexc("f4f7ff"), True)
    for pts in desenhos:
        if trilho(x, y, pts, .25): return hexc(OURO)
    if acaso("pt", int(x * 2 + 99), int(y * 2)) > .982: return hexc("9fb0d8")
    k = int(x * PPU + 99) % 11
    return hexc(NVC) if k == 1 else hexc(NV2) if k == 7 else hexc(NV)


def base_do_manto(a):
    """altura da barra pela distância do meio: sobe um pouco no meio de cada aba"""
    return 6.6 + 1.3 * max(0, 1 - ((abs(a) - 7.2) / 3.2) ** 2)


def pano(x0, x1, y0, y1, contorno, desenhos):
    """pano de frente/costas pintado pela posição no mundo; `contorno(x, y)` = distância até a borda (< 0: fora)"""
    def t(f, u, v, W, H):
        if f not in ("north", "south"): return None
        x = x1 - (u + .5) / PPU if f == "north" else x0 + (u + .5) / PPU
        y = y1 - (v + .5) / H * (y1 - y0)
        d = contorno(x, y)
        if d < 0: return None
        if d < .55: return hexc(OURO)
        if d < .95: return hexc(NV2)
        return mapa(x, y, desenhos)
    return t


def manga_do_manto(x0, x1, z0, z1, y0, y1, barra, frente_dentro=True):
    """o pedaço do manto que cobre o braço: aberto embaixo; `barra` = debrum na beira de baixo"""
    def t(f, u, v, W, H):
        if f == "down": return None
        if f == "up": return mapa(x0 + (u + .5) / PPU, 24 - (v + .5) / PPU, FRENTE)
        y = y1 - (v + .5) / H * (y1 - y0)
        if barra and v >= H - 1: return hexc(OURO)
        if f in ("north", "south"):
            x = x1 - (u + .5) / PPU if f == "north" else x0 + (u + .5) / PPU
            return mapa(x, y, FRENTE if f == "north" else COSTAS)
        z = z0 + (u + .5) / PPU if f == "east" else z1 - (u + .5) / PPU
        return mapa(z, y, LADO)
    return t


def pregas(sem):
    """vestido azul liso: pregas fundas em pé"""
    def t(f, u, v, W, H):
        if f == "up": return hexc(NVC)
        if f == "down": return hexc(NV2)
        k = (u + sem) % 6
        col = hexc(NVC) if k == 1 else hexc("0d132b") if k == 4 else hexc(NV2) if k in (3, 5) else hexc(NV)
        return tom(col, .12) if v == 0 else col
    return t


def monta(A):
    c, p = A.caixa, A.par

    # ---- elmo: venda, dois aros em X na altura da venda (longe da boca) e o grande atrás
    venda = lambda f, u, v, W, H: hexc("1d2750") if v == H // 2 else hexc("2b3868") if v == 0 else hexc("141c3d")
    c("elmo", "head", (-4.95, 27.0, -5.1), (4.95, 29.6, -4.75), venda)
    p("elmo", "head", (-5.1, 27.05, -4.8), (-4.75, 29.55, 4.8), venda)
    c("elmo", "head", (-4.95, 27.0, 4.75), (4.95, 29.6, 5.1), venda)
    anel(A, (0, 30.0, 0), 7.4, 14, "xz", 33)
    anel(A, (0, 30.1, 0), 7.4, 14, "xz", -33)
    anel(A, (0, 30.5, 7.3), 10.6, 16)
    c("elmo", "head", (-.5, 29.5, 4.6), (.5, 30.5, 7.6), liso(LTE))                  # haste da nuca
    c("elmo", "head", (-.45, 20.2, 6.9), (.45, 30.5, 7.7), liso(LTE))                # haste da nuca ao pé do aro grande

    # ---- peito: corpete, faixas, broche e o manto em sino
    c("peito", "body", (-4.4, 12.8, -2.55), (4.4, 24.2, 2.55), pregas(2))
    c("peito", "body", (-4.6, 16.2, -2.9), (4.6, 17.4, 2.9), liso(NV2))
    c("peito", "body", (-4.55, 14.6, -2.8), (4.55, 15.6, 2.8), liso(NVC))
    broche = desenho([" aa ", "abba", "abba", " aa "], {"a": LTC, "b": LTE})
    p("peito", "body", (-2.8, 22.0, -4.4), (-1.0, 23.8, -3.75), por(liso(LT), north=broche))
    c("peito", "body", (-1.05, 22.5, -4.2), (1.05, 23.3, -3.7), liso(LT))

    # abertura da frente: estreita no pescoço e larga na barra
    dentro = lambda y: 1.3 + max(0, 23.5 - y) * .19
    def alto(x, y):
        return abs(x) - dentro(y)
    def baixo(x, y):
        a = abs(x)
        return min(a - dentro(y), y - base_do_manto(a), 8.9 + (14.5 - y) * .22 - a)
    # no tronco: de cima até a cintura, rente; dali para baixo, afastando do vestido
    p("peito", "body", (-5.2, 14.0, -3.75), (-1.2, 24.8, -3.15), pano(-5.2, -1.2, 14.0, 24.8, alto, FRENTE))
    p("peito", "body", (-10.6, 6.2, -3.7), (-2.6, 14.2, -3.15), pano(-10.6, -2.6, 6.2, 14.2, baixo, FRENTE), [-20, 0, 0], [-6.6, 14.2, -3.4])
    # ombros atrás do pescoço e a gola
    c("peito", "body", (-5.0, 21.5, 2.3), (5.0, 24.9, 4.3), manga_do_manto(-5.0, 5.0, 2.3, 4.3, 21.5, 24.9, False))
    p("peito", "body", (-5.0, 23.9, -3.4), (-1.5, 24.9, 2.4), manga_do_manto(-5.0, -1.5, -3.4, 2.4, 23.9, 24.9, False))
    # o manto sobre os braços: dois andares que abrem para fora, presos aos ossos dos braços
    p("peito", "rightArm", (-8.4, 24.4, -3.1), (-4.5, 25.2, 3.1), manga_do_manto(-8.4, -4.5, -3.1, 3.1, 24.4, 25.2, False))
    p("peito", "rightArm", (-9.3, 19.0, -3.7), (-4.3, 24.7, 3.7), manga_do_manto(-9.3, -4.3, -3.7, 3.7, 19.0, 24.7, False))
    p("peito", "rightArm", (-10.2, 13.6, -4.15), (-4.35, 19.3, 4.15), manga_do_manto(-10.2, -4.35, -4.15, 4.15, 13.6, 19.3, False))
    p("peito", "rightArm", (-8.36, 13.4, -2.34), (-3.7, 24.3, 2.34), pregas(5))
    # costas: um pano em sino, inclinado
    def costas(x, y):
        a = abs(x)
        return min(5.6 + (23.6 - y) * .3 - a, y - base_do_manto(a))
    c("peito", "capa", (-10.6, 6.0, 4.0), (10.6, 23.8, 4.65), pano(-10.6, 10.6, 6.0, 23.8, costas, COSTAS), [8, 0, 0], [0, 23.8, 4.0])
    # flancos: fecham o sino da frente até as costas
    atras = lambda y: 4.3 + (23.8 - y) * .14
    frente = lambda y: -3.4 - max(0, 14.2 - y) * .36
    def lado(z, y):
        if not frente(y) - .2 <= z <= atras(y) + .2 or y < 6.7: return None
        if y < 7.3: return hexc(OURO)
        return mapa(z, y, LADO)
    lados(A, "peito", "capa", 8.7, 10.5, 6.6, 15.5, -7.6, 7.0, lado)

    # ---- calça: meia e vestido de pregas em degraus, fundo como é largo
    p("calca", "rightLeg", (-4.2, .4, -2.3), (.16, 12.3, 2.3), pregas(1))
    c("calca", "body", (-4.65, 11.5, -2.75), (4.65, 12.9, 2.75), pregas(3))
    for i, (y1, y0, m, fr) in enumerate(((13.0, 10.2, 4.8, 3.0), (10.2, 7.6, 5.3, 3.9), (7.6, 5.0, 6.1, 5.1), (5.0, 2.5, 7.2, 6.5), (2.5, .2, 8.4, 8.1))):
        for k, (mx, mz, d) in enumerate(((m, fr * .74, 0), (m * .74, fr, .05))):
            for osso, x0, x1 in (("saia_r", -mx, .08 + d), ("saia_l", -.08 - d, mx)):
                c("calca", osso, (x0, y0 + d, -mz), (x1, y1 + d, mz), pregas(i + 2 * k + (0 if osso == "saia_r" else 3)))

    # ---- botas
    p("bota", "rightLeg", (-4.3, 1.2, -2.55), (-.35, 5.6, 2.55), pregas(4))
    p("bota", "rightLeg", (-4.45, 5.2, -2.7), (-.25, 6.0, 2.7), liso(LT))
    p("bota", "rightLeg", (-4.45, 0, -3.3), (-.3, 1.4, 2.65), couro("151b35"))
    descola(A)
