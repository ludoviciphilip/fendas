"""Rosa Negra: ferro tomado pelo mato. O elmo arrebentou e uma rosa carmim enorme saiu pelo lado esquerdo; as
trepadeiras espinhentas pesam no lado direito e a saia cor de vinho vai em farrapos."""
from kit import *
from kit import _rot

F, FE, FC, MUSGO = "31362c", "22261f", "41463a", "3a4422"
CIPO, CIPO2, FOLHA = "4a471d", "34361a", "2f3a1c"
ESPINHO = "c9b684"
ROSA, ROSA2, ROSA3, VINHO, VINHO2 = "651a2c", "45111f", "7a243a", "522229", "3a171e"
aco, aco2, aco3 = placa(F, MUSGO, .2), placa(FE, MUSGO, .18, 3), placa(FC, MUSGO, .14, 5)
forro = pano("22211b", 4)


def cipo(cor=CIPO, sem=0):
    """caule torcido: nós escuros e um fio claro"""
    c = hexc(cor)
    def t(f, u, v, W, H):
        k = (u + v + sem) % 5 if W >= H else (v + u // 2 + sem) % 5
        col = tom(c, .12) if k == 0 else tom(c, -.30) if k == 3 else c
        if f == "up": col = tom(col, .12)
        if f == "down": col = tom(col, -.35)
        return col
    return t


def folha(f, u, v, W, H):
    if f in ("north", "south", "east", "west") and W > 2 and H > 2 and (u + v) % 4 == 0: return None
    c = hexc(FOLHA)
    return tom(c, .16) if (u * 3 + v) % 7 == 0 else tom(c, -.22) if v > H // 2 else c


def petala(cor, borda):
    """uma pétala: beira clara e arredondada em cima e dos lados, sombra funda na raiz (o miolo)"""
    c, b = hexc(cor), hexc(borda)
    def t(f, u, v, W, H):
        if f in ("north", "south"):
            d = min(u, W - 1 - u)
            n = max(2, W // 3)
            if d + v < n: return None                              # ponta arredondada: entre as pétalas sobra um recorte
            if v <= 1 or (v <= n and d + v < n + 2): return b      # beira clara só na ponta
            if u < max(2, W // 4): return tom(c, -.5)              # um lado na sombra: enrola sob a vizinha
            if u >= W - 1: return tom(b, -.2)
            if v >= H * .6: return tom(c, -.45)
            return tom(c, .08) if v < H * .34 else c
        if f == "up": return b
        if f == "down": return tom(c, -.5)
        return tom(b, -.15) if v < H * .4 else tom(c, -.3)
    return t


def espinheiro(f, u, v, W, H):
    """espinho: pé escuro e ponta clara, que se vê de longe"""
    if f == "up" or (f != "down" and v < H * .6): return hexc(ESPINHO)
    return tom(hexc(CIPO2), -.1)


def trama(caules, x0, x1, y0, y1):
    """placa vazada com os caules desenhados por pontos (x, y) do modelo: tortos, sem ripa reta. Vale para a face sul"""
    def t(f, u, v, W, H):
        if f not in ("north", "south"): return None
        x = x0 + (u + .5) / W * (x1 - x0) if f == "south" else x1 - (u + .5) / W * (x1 - x0)
        y = y1 - (v + .5) / H * (y1 - y0)
        for n, pts in enumerate(caules):
            for (ax, ay), (bx, by) in zip(pts, pts[1:]):
                dx, dy = bx - ax, by - ay
                k = max(0, min(1, ((x - ax) * dx + (y - ay) * dy) / (dx * dx + dy * dy)))
                px, py = x - ax - k * dx, y - ay - k * dy
                if px * px + py * py < .42:
                    c = hexc(CIPO if n % 2 == 0 else CIPO2)
                    return tom(c, .18) if py > .2 else tom(c, -.28) if py < -.25 else c
        return None
    return t


def monta(A):
    c, p = A.caixa, A.par

    def caule(peca, osso, pontos, e=.95, cor=CIPO):
        """trepadeira de ponto a ponto: cada trecho é uma caixa curta girada, que contorna as quinas"""
        for i, (a, b) in enumerate(zip(pontos, pontos[1:])):
            d = [q - r for q, r in zip(b, a)]; L = math.sqrt(sum(q * q for q in d))
            giro = [round(-math.degrees(math.asin(d[2] / L)), 2), 0, round(math.degrees(math.atan2(-d[0], d[1])), 2)]
            m = [(q + r) / 2 for q, r in zip(a, b)]
            h, w = (L + e * .6) / 2, (e - .09 * (i % 2)) / 2       # trechos alternados mais finos: nada no mesmo plano
            c(peca, osso, (m[0] - w, m[1] - h, m[2] - w), (m[0] + w, m[1] + h, m[2] + w), cipo(cor, i), giro, m)

    def espinho(peca, osso, base, para):
        d = [q - r for q, r in zip(para, base)]; L = math.sqrt(sum(q * q for q in d))
        giro = [round(-math.degrees(math.asin(d[2] / L)), 2), 0, round(math.degrees(math.atan2(-d[0], d[1])), 2)]
        m = [(q + r) / 2 for q, r in zip(base, para)]
        c(peca, osso, (m[0] - .33, m[1] - L / 2, m[2] - .33), (m[0] + .33, m[1] + L / 2, m[2] + .33), espinheiro, giro, m)

    # ---- elmo: balde fendido, de metal tomado de musgo
    visor = desenho(["................", "................", "................", "................", "cccccccccccccccc",
                     "ckkkkkkkkkkkkkkc", "ckkkkkkkkkkkkkkc", "cccccckkkkcccccc", ".....dckkcd.....", "......ckkc......",
                     "......ckkc......", "......ckkc......", "......dccd......"], {"k": "080807", "c": "5c4a30", "d": "3a3020"}, base=aco)
    c("elmo", "head", (-4.6, 23.7, -4.6), (4.6, 32.2, 4.6), por(aco, north=visor))
    p("elmo", "head", (-4.9, 24.1, -5.1), (-1.4, 27.8, -4.5), aco)
    c("elmo", "head", (-4.9, 29.6, -5.15), (1.2, 30.8, -4.4), aco3)
    c("elmo", "head", (-4.0, 32.2, -4.0), (1.6, 33.1, 4.0), aco3)
    # caules abraçando o elmo
    caule("elmo", "head", [(-5.0, 24.6, 1.6), (-5.2, 28.6, -.4), (-5.1, 30.2, -4.4), (-2.4, 32.9, -4.7), (.6, 33.2, -2.0)])
    caule("elmo", "head", [(-5.0, 26.0, 3.6), (-1.6, 29.6, 5.0), (1.6, 32.8, 4.2)], cor=CIPO2)
    for base, para in (((-5.3, 27.8, -.2), (-7.0, 28.6, -1.0)), ((-5.1, 30.4, -4.4), (-6.6, 31.8, -5.4)),
                       ((-2.6, 33.0, -4.6), (-3.0, 35.2, -5.0))):
        espinho("elmo", "head", base, para)
    # ---- a rosa: duas voltas de pétalas deslocadas e giradas, miolo escuro, tudo inclinado junto
    piv = [3.9, 32.9, -3.6]
    base_rosa = _rot(14, 16, -10)

    def petalas(ang, r0, r1, meia, z, tinta, abre=0.):
        M = base_rosa @ _rot(0, 0, ang) @ _rot(abre, 0, 0)
        giro = [-math.degrees(math.atan2(M[2, 1], M[2, 2])), -math.degrees(math.asin(-M[2, 0])), math.degrees(math.atan2(M[1, 0], M[0, 0]))]
        c("elmo", "head", (piv[0] - meia, piv[1] + r0, z), (piv[0] + meia, piv[1] + r1, z + .9), tinta, [round(g, 2) for g in giro], piv)

    # pétalas estreitas em espiral: cada uma menor, mais à frente e fora do centro da anterior; miolo escuro
    for i, a in enumerate((0, 74, 142, 218, 290)):
        petalas(a + 8, .6, (5.5, 4.7, 5.2, 4.6, 5.0)[i], 2.4 - .07 * i, -4.0 - .34 * i, petala("360c17" if i % 2 else "5c1626", "8e2c44"), -13)
    for i, (a, r) in enumerate(((40, 3.7), (156, 3.2), (268, 2.7))):
        petalas(a, .1, r, 1.75 - .12 * i, -5.9 - .34 * i, petala(("5a1525", "300a14", "4e1220")[i], "7c2238"), -15)
    petalas(18, -1.3, 1.3, 1.3, -6.95, petala("1c040b", "5c1426"))
    c("elmo", "head", (1.0, 30.2, -4.0), (6.4, 31.4, -1.0), folha, [0, -20, -24])
    # ---- peito: couraça em camadas, amarrada por caules cruzados
    c("peito", "body", (-4.45, 13.0, -2.65), (4.45, 24.35, 2.65), por(aco2, up=forro))
    p("peito", "body", (-4.2, 18.9, -3.5), (-.1, 23.3, -2.45), aco3)
    c("peito", "body", (-3.6, 16.8, -3.3), (3.6, 19.2, -2.56), aco)
    c("peito", "body", (-3.2, 14.4, -3.15), (3.2, 17.0, -2.5), aco3)
    # duas trepadeiras cruzadas no peito, cada uma dá a volta no ombro e no flanco
    caule("peito", "body", [(-4.0, 24.8, -2.4), (-2.9, 21.8, -4.0), (.5, 19.6, -3.8), (1.6, 16.6, -3.7), (4.8, 14.9, -2.6)], 1.15)
    caule("peito", "body", [(4.0, 24.6, -2.6), (2.2, 22.2, -4.35), (-1.0, 20.8, -4.1), (-1.9, 17.6, -4.1), (-4.9, 16.2, -2.4)], 1.0, CIPO2)
    espinho("peito", "body", (-2.9, 21.8, -4.2), (-4.0, 22.4, -5.8))
    # capa de vinho nas costas; as trepadeiras por cima são uma trama vazada no mesmo osso
    c("peito", "capa", (-5.6, 3.6, 3.45), (5.6, 23.6, 3.95), rasgado(pano(VINHO, 7, 2), 16, 17, 2))
    c("peito", "capa", (-7.2, 2.4, 4.0), (-3.6, 16.0, 4.35), rasgado(pano(VINHO2, 5), 12, 23, 1), [0, 0, -9], [-4, 16, 4.2])
    caules = (((-6, 23.6), (-3.6, 20.4), (-3.9, 18), (-.4, 15.4), (.4, 12.8), (3.4, 10.4), (3.0, 8.4), (4.8, 6.4)),
              ((6, 23.4), (3.0, 21), (2.8, 18.6), (-.2, 16.4), (-.8, 13.6), (-3.8, 12), (-3.4, 9.4), (-5.2, 8)),
              ((-6, 21), (-2.4, 21.8), (.4, 20.6), (3.4, 21.8), (6, 20.6)),
              ((-.6, 24), (.8, 21), (-.2, 17), (1.6, 13), (.2, 10.4), (1.0, 7)))
    c("peito", "capa", (-6.2, 6.0, 4.45), (6.2, 24.4, 4.85), trama(caules, -6.2, 6.2, 6.0, 24.4))
    c("peito", "body", (-4.9, 12.5, -3.3), (4.9, 14.5, 3.3), couro("3b2e20"))
    c("peito", "body", (-1.3, 12.6, -3.8), (1.3, 15.0, -3.2), placa("6a5a34", MUSGO, .15))
    # ---- ombros: o direito é uma moita; o esquerdo quase limpo
    c("peito", "rightArm", (-10.0, 20.8, -3.4), (-3.9, 24.9, 3.4), aco)
    c("peito", "rightArm", (-9.4, 24.9, -2.8), (-4.9, 26.2, 2.8), aco3)
    c("peito", "leftArm", (3.9, 21.2, -3.1), (9.5, 24.9, 3.1), aco)
    c("peito", "leftArm", (4.9, 24.9, -2.5), (9.0, 25.9, 2.5), aco3)
    caule("peito", "rightArm", [(-10.3, 21.0, -3.2), (-8.6, 24.8, -3.7), (-7.6, 26.7, -.6), (-6.0, 25.8, 3.0), (-8.8, 21.6, 3.7)], 1.2)
    caule("peito", "rightArm", [(-10.5, 24.4, 1.4), (-10.4, 22.6, -2.8), (-5.2, 22.0, -3.8)], 1.0, CIPO2)
    c("peito", "rightArm", (-10.2, 25.0, -1.8), (-6.4, 27.2, 1.6), folha, [0, 25, 22])
    caule("peito", "leftArm", [(9.8, 21.6, -2.6), (7.2, 24.6, -3.4), (6.2, 26.3, -.2), (8.4, 24.2, 3.4)], 1.05)
    for base, para in (((-8.8, 25.0, -3.6), (-10.2, 26.6, -4.6)), ((-7.6, 26.9, -.6), (-8.2, 29.2, -.8)), ((-10.4, 23.0, -2.4), (-12.4, 23.4, -3.0)),
                       ((-6.0, 26.2, 3.0), (-5.6, 28.0, 4.4)), ((6.4, 26.4, -.4), (6.6, 28.4, -1.0))):
        espinho("peito", "rightArm" if base[0] < 0 else "leftArm", base, para)
    p("peito", "rightArm", (-8.3, 15.6, -2.35), (-3.7, 24.4, 2.35), forro)
    p("peito", "rightArm", (-9.1, 12.8, -2.8), (-3.75, 17.2, 2.8), aco)
    p("peito", "rightArm", (-8.8, 11.5, -2.5), (-3.8, 13.0, 2.5), couro("332a1e"))
    caule("peito", "rightArm", [(-4.4, 21.2, -2.8), (-9.0, 17.8, -2.8), (-9.4, 14.8, 2.6), (-5.0, 13.2, 3.0)])
    caule("peito", "leftArm", [(4.2, 19.6, -2.8), (9.2, 16.4, -3.0), (9.4, 13.8, 2.6)])
    espinho("peito", "rightArm", (-9.5, 16.8, -1.0), (-11.3, 17.4, -1.6))
    # ---- saia de vinho rasgada, abas de ferro por cima
    c("calca", "body", (-4.4, 11.4, -2.42), (4.4, 12.9, 2.42), forro)
    c("calca", "rightLeg", (-4.3, .4, -2.3), (.22, 12.35, 2.3), pano("23241d", 4))
    c("calca", "leftLeg", (-.22, .45, -2.22), (4.3, 12.3, 2.22), pano("23241d", 4, 1))

    def aba(cor, sem):
        base = rasgado(pano(cor, 7, sem), 12, sem, 1)
        def t(f, u, v, W, H):
            if f in ("north", "south"):
                dentro = (W - 1 - u) if f == "north" else u      # distância do meio do corpo
                if dentro < (v - H * .14) * .55: return None     # abre em V na frente
            return base(f, u, v, W, H)
        return t
    frente = aba(VINHO, 3)
    c("calca", "saia_r", (-5.6, 2.4, -3.4), (-.03, 12.7, -2.95), frente, [0, 0, -3], [-2, 12.7, -3])
    c("calca", "saia_l", (.03, 3.4, -3.35), (5.0, 12.7, -2.9), lambda f, u, v, W, H: frente(f, W - 1 - u, v, W, H) if f not in ("up", "down") else frente(f, u, v, W, H))
    c("calca", "saia_r", (-5.7, 1.6, -2.9), (-5.2, 12.4, 3.2), rasgado(pano(VINHO, 7, 1), 14, 7, 1), [0, 0, -15], [-5.2, 12.4, 0])
    c("calca", "saia_l", (4.9, 4.6, -2.9), (5.4, 12.4, 3.2), rasgado(pano(VINHO2, 7, 3), 12, 3, 1), [0, 0, 9], [4.9, 12.4, 0])
    c("calca", "saia_r", (-7.4, 2.0, 1.2), (-4.7, 11.8, 1.7), rasgado(pano(VINHO, 5, 4), 14, 21, 1), [0, 0, -9], [-4.9, 11.8, 1.4])
    p("calca", "saia_r", (-6.0, 1.8, 2.95), (-.03, 12.6, 3.45), rasgado(pano(VINHO2, 8, 2), 14, 12, 2))
    c("calca", "saia_r", (-5.2, 8.8, -3.75), (-2.6, 12.6, -3.2), aco, [0, 0, -5])
    c("calca", "saia_l", (2.8, 9.4, -3.7), (5.0, 12.6, -3.2), aco2, [0, 0, 5])
    # ---- botas com caule enrolado
    p("bota", "rightLeg", (-4.45, .07, -2.55), (-.5, 6.0, 2.55), aco2)
    p("bota", "rightLeg", (-4.7, 4.9, -3.4), (-.35, 7.8, 2.75), aco)
    p("bota", "rightLeg", (-4.6, 0, -4.3), (-.45, 1.5, 2.7), aco3)
    caule("bota", "rightLeg", [(-4.8, 2.4, -2.0), (-3.6, 3.6, -3.7), (-.8, 6.4, -3.7)], .85)
    c("bota", "leftLeg", (.15, 2.6, -3.75), (5.0, 3.5, 2.9), cipo(CIPO2, 2), [0, 0, 22])
