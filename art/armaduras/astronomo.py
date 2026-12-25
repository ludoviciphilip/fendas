"""Astrônomo: capuz azul-noite com venda cinza sobre o breu, três aros de latão atrás da cabeça, murça estrelada, casaco
aberto debruado de ouro velho até a canela, tabardo roxo e capa de estrelas.
A saia é aberta: cada lado acompanha a perna (fora de SAIA_LONGA). `aro` também serve ao corte feminino."""
import math
from kit import *
from viuva_lua_f import mundo, trilho, descola, lados

NV, NV2, NVC, NVL = "1a2547", "111936", "243360", "33457a"      # azul-noite
RX, RX2 = "2b2250", "1d1739"                                    # roxo do tabardo
LT, LTE, LTC = "b2913f", "7a6028", "e0c46a"                     # latão
OR = "a8966a"                                                   # debrum de ouro velho
BREU = "040306"


def latao(f, u, v, W, H):
    c = hexc(LT)
    if f == "up": return hexc(LTC)
    if f == "down": return hexc(LTE)
    if u == W // 2 and v == 0 and W > 4: return (hexc("ffe9a0"), True)
    return hexc(LTC) if v == 0 else hexc(LTE) if v == H - 1 and H > 1 else c


def anel(A, centro, raio, n, plano="xy", vira=0, esp=1.0):
    """aro maciço de `n` caixas de 1 px: `xy` de frente; `xz` deitado, com `vira` = inclinação lateral"""
    cx, cy, cz = centro
    meio = raio - esp / 2
    comp = 2 * raio * math.tan(math.pi / n)
    for k in range(n):
        a, d = 360 * k / n, .03 * (k % 2)          # alterna .03 para as emendas não piscarem
        if plano == "xy":
            de, ate, giro = (cx - comp / 2, cy + meio - esp / 2, cz - esp / 2 + d), (cx + comp / 2, cy + meio + esp / 2, cz + esp / 2 + d), [0, 0, a]
        else:
            de, ate, giro = (cx - comp / 2, cy - esp / 2 + d, cz - meio - esp / 2), (cx + comp / 2, cy + esp / 2 + d, cz - meio + esp / 2), [0, a, vira]
        A.caixa("elmo", "head", de, ate, latao, giro, [cx, cy, cz])


def noite(sem, debrum=True, estrelas=.02, cor=NV):
    """pano azul-noite com estrelinhas e cruzes de luz; `debrum` = barra de ouro velho embaixo"""
    c = hexc(cor)
    def t(f, u, v, W, H):
        if f == "up": return hexc(NVL)
        if f == "down": return hexc(NV2)
        if debrum and v >= H - 2: return hexc(OR) if v == H - 2 else tom(hexc(OR), -.25)
        # cruzes: centro claro e quatro braços, uma a cada bloco de 7 x 7
        bu, bv = u // 7, v // 7
        if acaso("cz", sem, f, bu, bv) > .72:
            du, dv = abs(u - (bu * 7 + 3)), abs(v - (bv * 7 + 3))
            if du + dv == 0: return (hexc("fff3c4"), True)
            if du + dv == 1: return hexc("8d8a78")
        if acaso("st", sem, f, u, v) < estrelas: return hexc("c9c3a2")
        col = tom(c, -.15) if v > H * .65 else c
        if W > 3 and u in (0, W - 1): return tom(col, -.3)
        return tom(col, .07) if (u + sem) % 7 == 2 else col
    return t


def ouro(f, u, v, W, H):
    c = hexc(OR)
    if f == "up" or v == 0: return tom(c, .25)
    if f == "down" or (H > 1 and v == H - 1): return tom(c, -.3)
    return c


def venda_e_breu(x, y):
    a = abs(x)
    topo = 31.2 - (0 if a < 2.4 else .8)
    if a < 3.7 and 24.4 < y < topo:
        if y > 28.0: return hexc("6a6670") if trilho(x, y, [(.8, 28.3), (3.2, 30.6)], .3) else hexc("45424c") if y > 29.2 else hexc("36333d")
        return hexc(BREU)


def peito_frente(x, y):
    a = abs(x)
    for alto, meia in ((21.6, 2.4), (20.2, 2.2), (18.6, 1.6)):
        if alto - .55 < y <= alto and a < meia: return hexc(OR)
    if 15.0 < y < 16.6: return hexc(RX2) if int(y * 2) % 2 else hexc("3a2f66")
    if a < 2.6: return hexc(RX)


def monta(A):
    c, p = A.caixa, A.par

    # ---- elmo: capuz em degraus, rosto no breu, três aros
    capuz = noite(2, False, 0.0)
    c("elmo", "head", (-4.8, 23.9, -4.85), (4.8, 33.0, 4.8), mundo(-4.8, 4.8, 23.9, 33.0, capuz, venda_e_breu))
    # beiral do capuz à frente do rosto, sem tapar o vão
    c("elmo", "head", (-4.9, 31.3, -5.8), (4.9, 33.2, -4.7), capuz)
    p("elmo", "head", (-5.1, 26.0, -5.55), (-3.9, 31.6, -4.7), capuz)
    p("elmo", "head", (-4.95, 23.9, -5.3), (-3.3, 26.2, -4.7), capuz)
    c("elmo", "head", (-4.2, 33.1, -4.4), (4.2, 33.8, 3.8), capuz)
    c("elmo", "head", (-3.6, 25.0, 4.7), (3.6, 31.0, 5.4), capuz)
    # três aros maciços em três profundidades: o maior no meio, os menores à frente e atrás
    anel(A, (0, 29.5, 7.4), 11.4, 14)
    anel(A, (0, 29.2, 6.1), 9.8, 12)
    anel(A, (-.5, 29.1, 8.7), 8.4, 12)
    c("elmo", "head", (-.5, 28.7, 4.6), (.5, 29.7, 9.0), liso(LTE))                  # haste da nuca
    c("elmo", "head", (-.45, 18.4, 7.0), (.45, 29.7, 9.2), liso(LTE))                # haste em pé, que liga os três

    # ---- peito: túnica, lapelas, murça estrelada, mangas e capa
    c("peito", "body", (-4.4, 12.8, -2.5), (4.4, 24.2, 2.5), mundo(-4.4, 4.4, 12.8, 24.2, noite(4, False, 0), peito_frente))
    def lapela(f, u, v, W, H):
        if f == "north":
            if u >= W - 2: return hexc(OR)
            if u == 1 and v % 5 == 2: return hexc("d9d2ac")
        if f == "south" and u <= 1: return hexc(OR)
        return noite(6, True, .01)(f, u, v, W, H)
    p("peito", "body", (-4.75, 12.4, -3.25), (-2.4, 23.0, -2.45), lapela)
    c("peito", "body", (-4.65, 14.8, -2.9), (4.65, 16.0, -2.5), por(liso(RX2), north=desenho(["aaaaaaaa", "bbbbbbbb"], {"a": "3a2f66", "b": RX2})))
    # murça: duas peças na frente com vão no meio, ombros no braço e a parte de trás
    p("peito", "body", (-5.0, 20.8, -3.9), (-1.3, 24.6, -2.4), noite(8))
    c("peito", "body", (-4.9, 22.4, -3.3), (4.9, 24.8, 3.6), noite(9, False))
    c("peito", "body", (-5.0, 19.6, 2.4), (5.0, 24.6, 3.9), noite(10))
    p("peito", "rightArm", (-9.7, 20.9, -3.6), (-4.3, 24.9, 3.6), noite(11))
    p("peito", "rightArm", (-9.1, 24.7, -3.0), (-4.9, 25.8, 3.0), noite(12, False))
    p("peito", "rightArm", (-8.35, 14.6, -2.33), (-3.7, 22.0, 2.33), noite(13, False, .01))
    p("peito", "rightArm", (-8.9, 14.0, -2.8), (-3.72, 17.4, 2.8), noite(14, True, .05))
    p("peito", "rightArm", (-8.3, 11.7, -2.28), (-3.75, 14.2, 2.28), liso("0b0a10", False))
    def capa(f, u, v, W, H):
        if f not in ("north", "south"): return None
        x = (u + .5) / PPU - W / PPU / 2
        y = 23.6 - (v + .5) / H * 21.4
        meia = 5.0 + int((23.6 - y) / 4.2) * .55
        if abs(x) > meia: return None
        if y < 3.2 or (abs(x) > meia - .55 and y < 12): return hexc(OR)
        return noite(15, False, .025)(f, u, v, W, H)
    c("peito", "capa", (-7.8, 2.2, 4.0), (7.8, 23.6, 4.65), capa, [7, 0, 0], [0, 23.6, 4.0])
    # as beiras da capa viram para a frente em dois panos, que dão corpo ao perfil
    atras = lambda y: 4.5 + (23.6 - y) * math.tan(math.radians(7))
    def dobra(z, y):
        if z > atras(y) + .3 or z < 2.6 or y < 2.4 + (0, .8, .3, 1.1)[int(z * 2 + 40) % 4]: return None
        if y < 3.6 or (z < 3.1 and y < 12): return hexc(OR)
        if acaso("dc", int(z * 2 + 40), int(y * 2)) > .96: return hexc("c9c3a2")
        return hexc(NV2) if int(z * 2 + 40) % 5 == 0 else hexc(NV)
    lados(A, "peito", "capa", 5.3, 7.5, 2.2, 21.0, 2.0, 7.8, dobra)

    # ---- calça: calças escuras, tabardo roxo e o casaco aberto
    escuro = couro("1c1824")
    p("calca", "rightLeg", (-4.2, .4, -2.3), (.16, 12.3, 2.3), escuro)
    c("calca", "body", (-4.6, 11.4, -2.75), (4.6, 12.9, 2.75), noite(16, False, 0, NV2))
    def tabardo(f, u, v, W, H):
        if f not in ("north", "south"): return hexc(RX2)
        d = u if f == "north" else W - 1 - u                  # 0 = lado de fora (caixa direita)
        corta = max(0, 3 - d) if d < 3 else 0
        if v > H - 1 - corta: return None
        if d == 0 or v >= H - 1 - corta: return hexc(OR)
        if d == 3 and v < H - 4: return hexc(OR) if v < H * .55 else hexc(RX2)
        return hexc(RX)
    p("calca", "saia_r", (-2.45, 4.8, -3.45), (-.03, 12.9, -3.0), tabardo)
    def casaco(sem, borda):
        base = noite(sem, True, .015)
        def t(f, u, v, W, H):
            if f == borda[0]:
                d = u if borda[1] == 0 else W - 1 - u
                if d == 0: return hexc(OR)
                if d == 2 and v % 6 == 3: return hexc("d9d2ac")
            return base(f, u, v, W, H)
        return t
    p("calca", "saia_r", (-5.0, 2.8, -3.2), (-2.3, 12.8, -2.65), casaco(17, ("north", 1)), [0, 0, -3], [-2.3, 12.8, 0])
    p("calca", "saia_r", (-5.15, 2.6, -2.75), (-4.4, 12.6, 2.6), noite(18, True, .02), [0, 0, -4], [-4.4, 12.6, 0])
    p("calca", "saia_r", (-4.9, 3.0, 2.4), (-.1, 12.7, 2.95), noite(19, True, .02))
    p("calca", "saia_r", (-5.9, 2.4, -3.45), (-4.6, 5.6, 3.1), noite(20, True, .03), [0, 0, -4], [-4.6, 5.6, 0])

    # ---- botas
    p("bota", "rightLeg", (-4.3, 1.2, -2.55), (-.35, 4.6, 2.55), couro("221c20", "4a3d30"))
    p("bota", "rightLeg", (-4.45, 0, -3.4), (-.3, 1.5, 2.65), couro("2b2224"))
    p("bota", "rightLeg", (-4.45, 4.2, -2.7), (-.25, 5.0, 2.7), couro("3a2f30"))
    descola(A)
