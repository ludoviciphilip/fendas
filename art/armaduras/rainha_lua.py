"""Rainha da Lua, corte masculino: couraça azul-noite com as três fases da lua em prata, coroa de agulhas, ombreiras
debruadas, tabardo, abas laterais abertas sobre calças com frisos e capa de céu noturno até o chão.
A saia é aberta: cada lado acompanha a perna (fica fora de SAIA_LONGA)."""
import math
from kit import *
from viuva_lua_f import prata_solida, mundo, trilho, descola, lados, PR, PRE, PRC
from viuva_lua import ceu, ceu_lado

AZ, AZ2, AZC, AZL = "1b244a", "10162f", "2a3868", "3d4f86"      # azul-noite
FUNDO = ("0a0e22", "131b40", "1f2a58")


def azul(cor=AZ, friso=False):
    c = hexc(cor)
    def t(f, u, v, W, H):
        if f == "up": return tom(c, .14)
        if f == "down": return hexc(AZ2)
        if friso and v == H - 1: return hexc(PRE)
        if v == 0: return hexc(AZL)
        if W > 3 and u in (0, W - 1): return hexc(AZ2)
        k = (u + W) % 7
        return tom(c, .07) if k == 2 else tom(c, -.15) if k == 5 else c
    return t


def estrelado(sem, borda=None):
    """pano azul com poucas estrelas; `borda` = lado com o friso de prata ('dentro' ou 'barra')"""
    c = hexc(AZ)
    def t(f, u, v, W, H):
        if f == "up": return hexc(AZL)
        if f == "down": return hexc(AZ2)
        if v >= H - 1: return hexc(PR)
        r = acaso("rl", sem, u, v)
        if r > .975 and v > H * .4: return hexc("8ea2cc")
        col = tom(c, -.18) if v > H * .65 else c
        return tom(col, .1) if (u + sem) % 6 == 1 else tom(col, -.2) if (u + sem) % 6 == 4 else col
    return t


# as três luas do peito (☽ ● ☾), desenhadas à mão: C claro, P prata, B borda cinza
LUAS = [" BB                  ",
        "  CCB    BBB    BCC  ",
        "  BCCB  BCCCB  BCCB  ",
        "   CCB BCCCPCB BCC   ",
        "   CCB BCPCCCB BCC   ",
        "   CCB BCCCPPB BCC   ",
        "  BCCB  BCCCB  BCCB  ",
        "  CCB    BBB    BCC  ",
        " BB               BB "]
LUAS[0], LUAS[-1] = " BB               BB ", " BB               BB "
PEITO = desenho(LUAS, {"C": PRC, "P": PR, "B": PRE}, base=lambda f, u, v, W, H: hexc("070a18"))


def peitoral(f, u, v, W, H):
    if f == "north": return PEITO(f, u, v, W, H)
    return hexc(PR) if f == "up" else hexc(AZ2)


def ventre(x, y):
    a = abs(x)
    if trilho(a, y, [(3.8, 17.8), (2.6, 17.0), (0, 16.7)], .28): return hexc(PR)
    if trilho(a, y, [(1.8, 16.4), (1.0, 15.8), (0, 15.7)], .28): return hexc(PRE)


def monta(A):
    c, p = A.caixa, A.par

    # ---- elmo: coroa de agulhas de cristal azul
    aro = lambda f, u, v, W, H: hexc(PR) if v == H - 1 else hexc(AZL) if u % 4 == 0 else hexc(AZ)
    c("elmo", "head", (-5.0, 31.2, -5.15), (5.0, 32.9, -4.8), aro)
    p("elmo", "head", (-5.1, 31.25, -4.85), (-4.8, 32.85, 4.85), aro)
    c("elmo", "head", (-5.0, 31.2, 4.8), (5.0, 32.9, 5.15), aro)
    def agulha(f, u, v, W, H):
        if f == "up": return hexc("a9bdf0")
        k = v / max(1, H - 1)
        if k < .2: return (hexc("8fa6e6"), True)
        col = hexc(AZL) if k < .55 else hexc(AZC) if k < .8 else hexc(AZ)
        return tom(col, .2) if u == 0 else tom(col, -.25) if u == W - 1 and W > 1 else col
    for x, z, h, w in ((0, -4.95, 4.4, 1.1), (-2.5, -4.95, 3.2, .9), (2.5, -4.95, 3.6, .9), (-4.6, -4.6, 4.0, 1.0), (4.6, -4.6, 3.3, 1.0),
                       (-4.95, -1.2, 2.4, .8), (4.95, -.8, 2.8, .8), (-4.95, 2.2, 3.1, .8), (4.95, 2.4, 2.2, .8), (-4.5, 4.6, 2.7, 1.0),
                       (4.5, 4.6, 3.5, 1.0), (-1.5, 4.95, 2.2, .9), (1.6, 4.95, 3.0, .9)):
        c("elmo", "head", (x - w / 2, 32.7, z - w / 2), (x + w / 2, 32.7 + h, z + w / 2), agulha)
        c("elmo", "head", (x - w / 4, 32.6 + h, z - w / 4), (x + w / 4, 33.6 + h, z + w / 4), agulha)
    c("elmo", "head", (-.8, 31.3, -5.45), (.8, 32.8, -5.1), por(prata_solida, north=desenho([" a ", "aba", " a "], {"a": PR, "b": "8fa6e6"}, "b")))

    # ---- peito: couraça, placa das luas, cintos em V, ombreiras, mangas e capa
    c("peito", "body", (-4.45, 12.8, -2.6), (4.45, 24.2, 2.6), mundo(-4.45, 4.45, 12.8, 24.2, azul(), ventre))
    c("peito", "body", (-5.25, 18.4, -3.65), (5.25, 22.9, -2.5), peitoral)
    c("peito", "body", (-4.9, 22.3, -3.5), (4.9, 23.0, -2.5), azul(AZC, True))
    c("peito", "body", (-4.7, 17.9, -3.2), (4.7, 18.45, -2.5), azul(AZC, True))
    c("peito", "body", (-4.0, 22.9, -3.0), (4.0, 24.4, 3.0), azul(AZC, True))                      # gorjal
    c("peito", "body", (-4.75, 14.5, -2.95), (4.75, 15.6, 2.95), azul(AZC, True))
    c("peito", "body", (-4.85, 12.6, -3.05), (4.85, 13.9, 3.05), por(azul(AZC, True), north=desenho(
        ["aaaaaaaaaaaaaaaaaa", "bbbbbbbaaaabbbbbbb", "bbbbbbbbbbbbbbbbbb"], {"a": PR, "b": AZC})))
    p("peito", "rightArm", (-9.5, 21.9, -3.1), (-4.2, 24.7, 3.1), azul(AZ, True))
    p("peito", "rightArm", (-9.9, 21.2, -3.3), (-4.1, 22.1, 3.3), prata_solida)
    p("peito", "rightArm", (-8.6, 24.5, -2.5), (-4.9, 25.8, 2.5), azul(AZC, True))
    p("peito", "rightArm", (-5.4, 22.0, -3.45), (-4.75, 26.6, 3.45), prata_solida)
    p("peito", "rightArm", (-9.1, 19.6, -2.7), (-7.2, 21.3, 2.7), azul(AZC, True))
    p("peito", "rightArm", (-8.35, 11.9, -2.33), (-3.7, 22.0, 2.33), azul())
    p("peito", "rightArm", (-8.6, 17.4, -2.55), (-3.7, 18.3, 2.55), prata_solida)
    p("peito", "rightArm", (-8.55, 13.8, -2.5), (-3.7, 17.5, 2.5), azul(AZC))
    p("peito", "rightArm", (-8.75, 12.6, -2.7), (-3.7, 13.9, 2.7), prata_solida)
    meia = lambda y: 5.2 + 4.8 * min(1, max(0, (23 - y) / 20))
    c("peito", "capa", (-10.0, .4, 4.4), (10.0, 24.4, 5.05), ceu(meia, .4, 24.4, 9, FUNDO, ponta=1), [8, 0, 0], [0, 24.4, 4.4])
    atras = lambda y: 4.7 + (24.4 - y) * math.tan(math.radians(8))
    lados(A, "peito", "capa", 5.6, 10.0, .5, 20.0, 1.0, 8.6, lambda z, y, ceu_=ceu_lado(1.4, atras, .5, 20.0, 9, FUNDO): ceu_(z, y) if z >= 1.4 + y * .2 else None)
    # a cauda que assenta no chão, em dois panos
    for m, y0, z0, z1 in ((9.6, .25, 6.8, 8.6), (7.0, .45, 8.2, 10.0)):
        c("peito", "capa", (-m, y0, z0), (m, y0 + .3, z1), lambda f, u, v, W, H, s=int(m): None if f in ("east", "west") else hexc("7f93bd") if acaso("cd", s, u, v) > .95 else hexc(FUNDO[2 if f == "up" else 1]))
    p("peito", "capa", (-5.4, 21.8, 2.65), (-3.6, 24.2, 4.6), prata_solida)

    # ---- calça: calças com friso, tabardo na frente, abas abertas dos lados e atrás
    p("calca", "rightLeg", (-4.2, .4, -2.32), (.16, 12.3, 2.32), mundo(-4.2, .16, .4, 12.3, azul(AZ2), lambda x, y: hexc(PRE) if -2.6 < x < -2.0 else None, ("north", "south")))
    c("calca", "body", (-4.6, 11.4, -2.75), (4.6, 12.9, 2.75), azul(AZ2))
    # tabardo: duas metades, uma em cada perna, com a ponta em escudo
    def tabardo(f, u, v, W, H):
        if f not in ("north", "south"): return hexc(AZC)
        d = u if f == "north" else W - 1 - u                 # 0 = do lado de fora (a caixa direita)
        if v > H - 1 - max(0, 3 - d): return None
        if d == 0 or v >= H - 1 - max(0, 3 - d): return hexc(PR)
        return hexc(AZ2) if d == 3 else hexc(AZC) if d == 2 else hexc(AZ)
    p("calca", "saia_r", (-2.55, 4.6, -3.6), (-.03, 12.9, -3.15), tabardo)
    # abas da frente, abertas: caem do quadril e se afastam para baixo
    def aba(sem):
        base = estrelado(sem)
        def t(f, u, v, W, H):
            if f in ("north", "south"):
                d = W - 1 - u if f == "north" else u          # 0 = borda de dentro (junto do tabardo)
                corta = int((1 - v / H) * 2)
                if d == corta: return hexc(PR)
                if d < corta: return None
            return base(f, u, v, W, H)
        return t
    p("calca", "saia_r", (-5.6, .8, -3.15), (-2.5, 12.7, -2.75), aba(3), [0, 0, -7], [-3, 12.7, 0])
    p("calca", "saia_r", (-5.55, 1.2, -2.85), (-5.0, 12.4, 2.7), estrelado(5), [0, 0, -9], [-5.0, 12.4, 0])
    p("calca", "saia_r", (-4.9, 1.6, 2.45), (-1.2, 12.5, 2.9), estrelado(8), [0, 0, -5], [-3, 12.5, 0])
    p("calca", "saia_r", (-5.9, 10.4, -3.5), (-2.6, 11.4, 3.2), prata_solida, [0, 0, 6], [-5.9, 10.4, 0])

    # ---- botas
    p("bota", "rightLeg", (-4.35, 1.2, -2.55), (-.3, 5.6, 2.55), azul(AZ))
    p("bota", "rightLeg", (-4.55, 5.2, -2.75), (-.22, 6.2, 2.75), prata_solida)
    p("bota", "rightLeg", (-4.45, 0, -3.5), (-.3, 1.5, 2.65), azul(AZC))
    p("bota", "rightLeg", (-3.9, 1.3, -3.0), (-.9, 2.6, -2.45), azul(AZ, True))
    descola(A)
