"""Caçador: capuz fundo com a máscara de crânio de pássaro, gola de penas, placas de osso, casaco de abas longas
e uma única asa roxa no ombro direito (x negativo): leque de três fileiras de penas que desce até o joelho.

A asa fica no osso `body`: acima do ombro ela passa por cima do braço (y > 25.6) e, dali para baixo, fica toda em
x <= -9.3 (o giro das penas só abre para fora). O braço balança dentro de x -9.0..-3.7, então não a atravessa andando."""
from kit import *

CAPUZ, COURO1, COURO2 = "241c1f", "33282a", "453633"
OSSO, OSSO2, OSSO3 = "c3b497", "9c8b70", "d9cdb2"
ROXO, ROXO2, ROXO3, LARANJA = "46285e", "2f1b42", "593878", "a8502a"
forro, casaco = pano("150f12", 4), pano(COURO1, 6, 1)
capuz = placa(CAPUZ, "2e2226", .16, 2)
osso, osso2 = placa(OSSO, "a8957a", .14, 3), placa(OSSO2, "7a6a55", .14, 4)


def penas(cor=ROXO, sem=0, ponta=.3, dente=7, larg=2):
    """fileira de penas lado a lado: risco escuro entre elas, ponta laranja e barra em degraus"""
    tons = [hexc(ROXO), hexc(cor), hexc(ROXO3), hexc(cor)]
    def t(f, u, v, W, H):
        if f == "down": return None                        # senão sobra um fio solto embaixo dos dentes
        k = (u + sem) // larg
        c = tons[int(acaso("p", sem, k) * 4) % 4] if f != "up" else hexc(cor)
        if f == "up":
            return tom(hexc(LARANJA), -.1) if acaso("t", sem, u // larg, v // 3) > .86 else tom(c, .08 if (u + sem) % larg == 0 else -.14)
        corte = round(acaso("c", sem, f in ("east", "west"), k) * min(dente, H * .45))
        fim = H - corte
        if v >= fim: return None
        m = acaso("m", sem, k, (v + k * 2) // 4)
        if m > .78: c = tom(c, .09)
        elif m < .22: c = tom(c, -.16)
        if H > 5 and v >= fim - max(2, H * ponta * (.5 + acaso("l", sem, k))):
            c = hexc(LARANJA)
            if v >= fim - 2: c = tom(c, .14)
        if larg > 1 and (u + sem) % larg == larg - 1: c = tom(c, -.34)
        if v < 2: c = tom(c, -.2)
        return c
    return t


def pluma(cor, ponta=0., risco=True):
    """uma pena grande: fio claro num lado, risco escuro no outro, ponta laranja e bico em degraus"""
    c = hexc(cor)
    def t(f, u, v, W, H):
        if f == "up": return tom(c, .1)
        if f == "down": return None                        # o bico da pena é recortado; o fundo cheio sobraria como um fio
        d = min(u, W - 1 - u)                               # cantos de baixo cortados: a pena termina em ponta
        if v >= H - 3 and d < (v - (H - 4)) and W > 3: return None
        col = tom(c, .09) if acaso("a", cor, u // 2, v // 4) > .7 else c
        if risco and W > 3 and u == 0: col = tom(c, -.42)
        elif risco and W > 3 and u == 1: col = tom(c, .14)
        if ponta:
            corte = H * ponta + (2 if (u // 2) % 2 else 0)
            if v >= H - corte: col = tom(hexc(LARANJA), .12 if v >= H - corte * .45 else -.06)
        if v < 2: col = tom(col, -.3)
        if not ponta and v >= H - 5: col = tom(c, .22)      # debrum da coberteira sobre a fileira de baixo
        return col
    return t


def leque(i):
    """pena do leque: as três fileiras (roxo escuro, roxo, ponta laranja) em degraus, da raiz para a ponta"""
    def t(f, u, v, W, H):
        if f == "down": return None
        if f == "up": return tom(hexc(ROXO2), .1)
        meio = abs(u - (W - 1) / 2)
        if v >= H - 4 and meio > (H - 1 - v) + 1: return None          # ponta em bico
        dente = 2 if meio > W / 4 else 0
        y = v + dente                                                  # fileira de cima cobre a de baixo em dentes
        c = hexc("2b1940") if y < H * .34 else hexc("63408a" if i % 2 else "55327a") if y < H * .7 else hexc(LARANJA)
        if H * .34 <= y < H * .34 + 2 or H * .7 <= y < H * .7 + 2: c = tom(c, .24)
        if y >= H * .86: c = tom(c, .14)
        if W > 3 and u == 0: c = tom(c, -.55)
        elif W > 3 and u >= W - 1: c = tom(c, .3)
        elif W > 3 and u == W // 2 and y >= H * .34: c = tom(c, -.18)
        return c
    return t


def bico(cor):
    """gume claro no alto, lados sombreados e a linha escura da boca: lê de frente e de lado"""
    c = hexc(cor)
    def t(f, u, v, W, H):
        if f == "up": return tom(c, .18 if 0 < u < W - 1 else -.3)
        if f == "down": return tom(c, -.55)
        if f == "north": return tom(c, -.5) if u in (0, W - 1) or v == H - 1 else tom(c, .22 if v < H * .5 else .06)
        if f in ("east", "west"): return tom(c, -.5) if v >= H - 1 else tom(c, .1) if v < 2 else tom(c, -.1)
        return c
    return t


def aba(h, sem, fundo=7, corte=0.):
    """aba do casaco: barra em pontas compridas em degraus, debrum claro e, na frente, corte diagonal que abre em V"""
    c = hexc(h); pn = pano(h, 6, sem)
    def base(f, u, v, W, H):
        if f == "down": return None
        if f != "up":
            per = max(4, min(W, 8)); k = (u + sem % 3) % per
            fim = H - round(fundo * abs(k - (per - 1) / 2) / ((per - 1) / 2) / 2) * 2
            if v >= fim: return None
        return pn(f, u, v, W, H)
    def t(f, u, v, W, H):
        if corte and f in ("north", "south"):
            dentro = (W - 1 - u) if f == "north" else u
            lim = (v - H * .12) * corte
            if dentro < lim: return None
            if dentro < lim + 1.2: return tom(c, .2)
        q = base(f, u, v, W, H)
        if q is not None and f not in ("up", "down") and base(f, u, min(v + 2, H - 1), W, H) is None: return tom(c, .14)
        return q
    return t


def monta(A):
    c, p = A.caixa, A.par
    # ---- capuz: paredes que avançam, boca funda na sombra e o bico de pano na testa
    c("elmo", "head", (-4.55, 23.8, -4.3), (4.55, 31.9, 4.55), liso("08060a"))
    c("elmo", "head", (-5.3, 31.8, -6.3), (5.3, 33.4, 5.0), capuz)
    p("elmo", "head", (-5.45, 24.4, -6.0), (-4.2, 32.0, 4.9), capuz)
    c("elmo", "head", (-5.1, 24.0, 4.0), (5.1, 31.82, 5.3), capuz)
    c("elmo", "head", (-3.9, 32.9, -2.6), (3.9, 34.0, 4.0), capuz)
    c("elmo", "head", (-2.2, 31.3, -7.2), (2.2, 32.7, -6.1), capuz)
    c("elmo", "head", (-1.0, 30.7, -7.75), (1.0, 31.9, -7.0), placa("382b2e", CAPUZ, .1))
    p("elmo", "head", (-4.3, 30.4, -5.9), (-3.0, 31.9, -5.0), capuz)              # cantos da abertura
    p("elmo", "head", (-4.82, 23.6, -5.6), (-3.1, 25.6, -3.0), capuz)
    # ---- crânio de pássaro: órbitas grandes e o bico que sai e desce em três degraus
    cranio = desenho(["..lllllllll..", "lkkkkllllkkkk", "kkkkkkbkkkkkk", "kkkkkkbkkkkkk", "kkkkkkbkkkkkk",
                      "kkkkkkbkkkkkk", "kkkkkbbbkkkkk", "bkkkbbbbbkkkb", " dbbbbbbbbbd ", "   ddbbbdd   "],
                     {"k": "060406", "l": OSSO3, "b": OSSO, "d": OSSO2}, base=osso2)
    c("elmo", "head", (-3.75, 26.3, -5.1), (3.75, 31.3, -4.3), por(osso2, north=cranio))
    c("elmo", "head", (-1.45, 26.9, -7.5), (1.45, 29.3, -5.0), bico(OSSO3))
    c("elmo", "head", (-1.1, 25.4, -9.5), (1.1, 28.3, -7.4), bico(OSSO))
    c("elmo", "head", (-.75, 23.5, -10.8), (.75, 26.6, -9.3), bico(OSSO))
    c("elmo", "head", (-.45, 22.6, -10.45), (.45, 23.6, -9.55), bico(OSSO2))
    # ---- casaco e costelas de osso
    c("peito", "body", (-4.45, 13.0, -2.65), (4.45, 24.35, 2.65), por(casaco, up=forro))
    for i, (y, x) in enumerate(((20.6, 3.0), (18.7, 2.8), (16.8, 2.5), (14.9, 2.1))):
        c("peito", "body", (-x, y, -3.45 + i * .1), (x, y + 1.35, -2.55), osso)
    c("peito", "body", (-.6, 14.8, -3.7), (.6, 22.4, -3.0), osso2)
    p("peito", "body", (-4.6, 14.0, -3.15), (-3.0, 21.0, -2.55), placa(COURO2, CAPUZ, .1, 6))
    c("peito", "body", (-4.9, 12.5, -3.35), (4.9, 14.3, 3.35), couro("2c2022"))
    c("peito", "body", (-.9, 12.3, -3.85), (.9, 14.5, -3.2), placa("78706c"))
    # ---- gola de penas, em três voltas
    c("peito", "body", (-4.9, 22.4, -3.6), (4.9, 24.6, 3.8), penas(ROXO2, 3, .25, 3))
    c("peito", "body", (-4.8, 20.6, -4.5), (-.2, 24.0, -3.5), penas(ROXO, 1, .4, 4), [0, 0, -12], [-2.5, 24, -4])
    c("peito", "body", (.2, 20.9, -4.4), (4.8, 24.0, -3.4), penas(ROXO, 5, .4, 4), [0, 0, 12], [2.5, 24, -4])
    c("peito", "body", (-4.6, 17.8, 3.3), (4.6, 24.0, 4.3), penas(ROXO2, 9, .3, 6))
    # manto do ombro esquerdo (acompanha o braço)
    c("peito", "leftArm", (3.9, 23.3, -3.7), (9.6, 25.4, 3.7), penas(ROXO, 11, .3, 2))
    c("peito", "leftArm", (4.4, 20.2, -4.0), (10.2, 24.0, -3.0), penas(ROXO3, 13, .45, 5), [0, 0, 8], [7, 24, -3.5])
    c("peito", "leftArm", (8.6, 19.8, -3.1), (10.0, 24.2, 3.4), penas(ROXO, 15, .4, 5), [0, 0, 10], [8.8, 24.2, 0])
    # braços
    p("peito", "rightArm", (-8.5, 15.6, -2.4), (-3.7, 24.2, 2.4), casaco)
    p("peito", "rightArm", (-9.0, 12.8, -2.75), (-3.75, 17.2, 2.75), placa(COURO2, CAPUZ, .12, 8))
    p("peito", "rightArm", (-8.8, 11.5, -2.5), (-3.8, 13.0, 2.5), couro("241b1d"))
    c("peito", "leftArm", (8.6, 13.4, -1.5), (9.45, 18.6, 1.5), osso)
    # ---- a asa: raiz sobre o ombro e um leque de três fileiras (de dentro para fora: primárias, secundárias, coberteiras)
    c("peito", "body", (-12.6, 25.4, -3.0), (-4.9, 27.6, 3.6), penas(ROXO2, 21, .2, 0))
    c("peito", "body", (-11.4, 27.4, -2.0), (-5.4, 28.8, 2.8), penas(ROXO, 23, .2, 0))
    # pena = (z da frente, z de trás, y de baixo, inclinação para trás); o topo de cada fileira é comum
    fileiras = (  # x de fora, x de dentro, topo, abertura, cor, ponta laranja
        (-13.4, -9.32, 21.0, -1, (ROXO, "4f2c6c", ROXO, "4f2c6c", ROXO), .36,
         ((-3.4, -.7, 8.2, 6), (-1.2, 1.5, 5.0, 12), (.9, 3.8, 3.2, 19), (3.1, 5.9, 4.2, 26), (5.1, 7.6, 7.4, 33))),
        (-14.0, -9.5, 25.6, -4, ("67428c", "7a52a0", "67428c", "7a52a0", "67428c"), .2,
         ((-3.8, -.9, 13.4, 4), (-1.4, 1.5, 11.0, 11), (1.0, 3.9, 9.8, 18), (3.3, 6.0, 10.6, 26), (5.3, 7.4, 14.0, 34))),
        (-15.2, -9.7, 27.4, -8, ("2c1a40", "241536", "2c1a40", "241536", "2c1a40"), 0,
         ((-3.5, -.6, 19.4, 3), (-1.1, 1.9, 17.0, 10), (1.4, 4.4, 16.2, 18), (3.9, 6.4, 18.0, 27))))
    for n, (x0, x1, topo, rz, cores, ponta, ps) in enumerate(fileiras):
        for i, (z0, z1, y0, rx) in enumerate(ps):
            d = i * .12                                     # cada pena um pouco para dentro: nenhuma face repete o plano
            c("peito", "body", (x0 + d, y0, z0), (x1 - .11 * i, topo - i * .13, z1), pluma(cores[i], ponta),
              [rx, 0, rz + (i % 2)], [x1, topo, (z0 + z1) / 2])
    # o mesmo leque visto de frente e de costas: penas em diagonal saindo do alto do ombro, em degraus
    ombro = (-11.0, 27.6)
    for z, penas_z in ((-4.45, ((5, 22.4, 3.6), (21, 18.4, 4.0), (38, 14.0, 4.0), (57, 9.6, 3.6))),
                       (7.9, ((8, 21.6, 4.2), (28, 16.4, 4.4), (50, 11.0, 3.8)))):
        for i, (ang, longo, larg) in enumerate(penas_z):
            zz = z + i * (.22 if z < 0 else -.22)
            c("peito", "body", (ombro[0] - larg / 2, ombro[1] - longo, zz), (ombro[0] + larg / 2, ombro[1] - i * .21, zz + .75),
              leque(i), [0, 0, -ang], [ombro[0], ombro[1], zz])
    # pontas soltas da gola
    c("peito", "body", (-4.3, 18.8, -4.95), (-2.6, 22.2, -4.45), penas(ROXO3, 61, .55, 4), [0, 0, -22], [-3.4, 22.2, -4.7])
    c("peito", "body", (2.6, 19.2, -4.9), (4.3, 22.2, -4.4), penas(ROXO3, 63, .55, 4), [0, 0, 22], [3.4, 22.2, -4.6])
    # ---- abas longas do casaco, abertas na frente e fendidas atrás
    c("calca", "body", (-4.4, 11.4, -2.42), (4.4, 12.9, 2.42), forro)
    c("calca", "rightLeg", (-4.3, .4, -2.3), (.22, 12.35, 2.3), forro)
    c("calca", "leftLeg", (-.22, .45, -2.22), (4.3, 12.3, 2.22), forro)
    p("calca", "saia_r", (-5.2, 2.6, -3.35), (-.9, 12.8, -2.85), aba("4a3331", 3, 8, .5), [0, 0, -5], [-3, 12.8, -3])
    p("calca", "saia_r", (-2.3, 7.4, -3.75), (-.35, 12.4, -3.4), aba("2a1f20", 5, 6, .3))
    p("calca", "saia_r", (-5.45, 1.2, -2.9), (-4.8, 12.6, 3.0), aba(COURO1, 7, 10), [0, 0, -9], [-4.8, 12.6, 0])
    p("calca", "saia_r", (-5.3, .6, 2.85), (-.7, 12.5, 3.35), aba("3d2d2c", 12, 10), [7, 0, -3], [-2.6, 12.5, 2.85])
    p("calca", "saia_r", (-5.0, 4.6, 3.5), (-1.6, 12.2, 3.95), aba("2a2022", 17, 8), [9, 0, -7], [-3, 12.2, 3.5])
    p("calca", "saia_r", (-6.1, .8, -.4), (-5.6, 10.4, 2.8), penas(ROXO2, 81, .3, 6), [0, 0, -9], [-5.6, 10.4, 1])
    # ---- joelheiras de osso e bota
    p("bota", "rightLeg", (-4.45, .07, -2.55), (-.6, 5.8, 2.55), placa(COURO1, CAPUZ, .14, 9))
    p("bota", "rightLeg", (-4.8, 5.4, -3.7), (-.45, 8.6, 2.75), placa(COURO2, CAPUZ, .1))
    p("bota", "rightLeg", (-4.6, 5.6, -4.45), (-.65, 8.4, -3.6), osso)
    p("bota", "rightLeg", (-4.0, 8.2, -4.2), (-1.2, 9.3, -3.3), osso2)
    p("bota", "rightLeg", (-3.6, 4.6, -4.1), (-1.6, 5.8, -3.2), osso2)
    p("bota", "rightLeg", (-4.6, 0, -4.2), (-.55, 1.5, 2.7), couro("241b1c"))
