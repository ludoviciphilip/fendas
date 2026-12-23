"""Rei Sitiado, corte feminino 2: a rainha em campo. Coroa de ferro baixa, ombreiras com friso de ouro (espinhos só no ombro
direito), corpete de ferro, pano rubro aberto em fenda alta sobre pernas de aço e as duas flechas que ela ainda não tirou."""
from kit import *

FE, FE2, FE3 = "4f4b46", "34312f", "76716a"
OURO, OURO2 = "a8843c", "c6a354"
VINHO, VINHO2, SANGUE, FUNDO = "681318", "480c11", "85191d", "2a0a0d"
aco, aco2, aco3 = placa(FE, "4a382c", .10), placa(FE2, "3c2c22", .10, 3), placa(FE3, "55483a", .09, 5)


def friso(base, cor=OURO2, baixo=True, alto=False):
    """fio de ouro na barra (e em cima, se `alto`) de uma placa"""
    c = hexc(cor)
    def t(f, u, v, W, H):
        if f not in ("up", "down") and ((baixo and v == H - 1) or (alto and v == 0)): return c
        if f == "up" and alto and (u in (0, W - 1) or v in (0, H - 1)): return c
        return base(f, u, v, W, H)
    return t


def pano_q(y1, sem=0, diag=0., dente=0, ourela=0):
    """pano rubro pesado: dobras pela posição, escurece perto da barra; `diag` inclina as dobras; `ourela` = lado da borda escura"""
    def t(f, u, v, W, H):
        y = y1 - v / PPU
        if f == "down": return None
        if f == "up": return hexc(VINHO2)
        if dente:
            corte = round(acaso("r", sem, f in ("east", "west"), u // 2) * dente) + (u % 2)
            if v >= H - corte: return None
        if f == "north" and ourela and (u if ourela > 0 else W - 1 - u) == 0: return hexc(FUNDO)
        k = (u + diag * (y - 13) + sem) % 6
        col = hexc(SANGUE if k < 1.4 else VINHO if k < 3.4 else VINHO2 if k < 5 else FUNDO)
        if y < 4: col = tom(col, -.22)
        elif (v + u // 2 * 3) % 13 == 0: col = tom(col, -.12)
        return col
    return t


def bojo(f, u, v, W, H):
    if f != "north": return aco2(f, u, v, W, H)
    return desenho(["gggggggg", "gbbbbbbg", "bccbbbbg", "bcbbbbbg", "bbbbbbag", "gabbbaag", " gggggg "],
                   {"g": OURO2, "a": FE2, "b": FE, "c": "928c80"})(f, u, v, W, H)


def ventre(f, u, v, W, H):
    if f != "north": return aco2(f, u, v, W, H)
    m = abs(u - (W - 1) / 2)
    if v == H - 1: return hexc(OURO)
    if m < 1 or 2.4 < m < 3.4: return hexc(OURO2 if v < H // 2 else OURO)
    return aco(f, u, v, W, H)


def costas(f, u, v, W, H):
    if f != "south": return aco(f, u, v, W, H)
    m = abs(u - (W - 1) / 2)
    if v == 0 or v == H - 1: return hexc(OURO)
    if m < 1: return hexc(SANGUE)
    if m < 2: return hexc(FE2)
    return aco3(f, u, v, W, H)


def _desencontra(A):
    """empurra .05 para fora toda face que caia no mesmo plano de outra (mesmo osso, caixas sem giro), para não piscar"""
    C = [c for c in A.cubos if not c["giro"]]
    for _ in range(12):
        mexeu = False
        for i, a in enumerate(C):
            for b in C[i + 1:]:
                if a["osso"] != b["osso"]: continue
                for k in range(3):
                    if not all(min(a["ate"][j], b["ate"][j]) - max(a["de"][j], b["de"][j]) > .05 for j in range(3) if j != k): continue
                    for lado, s in (("de", -1), ("ate", 1)):
                        if abs(a[lado][k] - b[lado][k]) < .045: b[lado][k] = a[lado][k] + s * .05; mexeu = True
        if not mexeu: return


def monta(A):
    c, p = A.caixa, A.par

    def vara(peca, osso, a, b, e, tinta):
        d = [q - r for q, r in zip(b, a)]; L = math.sqrt(sum(q * q for q in d)); m = [(q + r) / 2 for q, r in zip(a, b)]
        giro = [round(-math.degrees(math.asin(d[2] / L)), 2), 0, round(math.degrees(math.atan2(-d[0], d[1])), 2)]
        c(peca, osso, (m[0] - e / 2, m[1] - L / 2, m[2] - e / 2), (m[0] + e / 2, m[1] + L / 2, m[2] + e / 2), tinta, giro, m)

    def flecha(a, b, peca="peito", osso="body"):
        """haste de `a` (cravada) até `b`, com duas penas cruzadas na ponta de fora"""
        vara(peca, osso, a, b, .55, liso("5a3428", False))
        d = [q - r for q, r in zip(b, a)]; L = math.sqrt(sum(q * q for q in d))
        giro = [round(-math.degrees(math.asin(d[2] / L)), 2), 0, round(math.degrees(math.atan2(-d[0], d[1])), 2)]
        m = [q + (r - q) * .9 for q, r in zip(a, b)]
        pena = desenho(["  bb  ", " abba ", "aabbaa", "aabbaa", "a bb a", "  bb  "], {"a": "cfc8b8", "b": "6f685c"})
        c(peca, osso, (m[0] - .85, m[1] - 1.1, m[2] - .1), (m[0] + .85, m[1] + 1.1, m[2] + .1), pena, giro, m)
        c(peca, osso, (m[0] - .11, m[1] - 1.05, m[2] - .85), (m[0] + .11, m[1] + 1.05, m[2] + .85), pena, giro, m)

    # ---- elmo: coroa baixa de ferro
    aro = desenho(["llllllllllllllllllll", "bbbbbbbbbbbbbbbbbbbb", "bgbbkbbgbbbbgbbkbbgb", "dddddddddddddddddddd"],
                  {"l": "8f897d", "b": FE, "d": "262322", "g": "8a8377", "k": "1c1918"})
    for x0, x1, z0, z1, dy in ((-5.3, 5.3, -5.4, -4.75, 0), (-5.3, 5.3, 4.75, 5.4, .06), (-5.4, -4.75, -5.25, 5.25, .12), (4.75, 5.4, -5.25, 5.25, -.12)):
        c("elmo", "head", (x0, 30.4 + dy, z0), (x1, 32.4 + dy, z1), aro)

    def dente(x, z, h, e, y=32.3):
        def t(f, u, v, W, H):
            if W > 2 and H > 2 and f in ("north", "south", "east", "west") and v < 2 and (u == 0 or u == W - 1): return None
            return hexc("8f897d") if f == "up" or v == 0 else hexc(FE) if v < H * .6 else hexc(FE2)
        c("elmo", "head", (x - e / 2, y, z - e / 2), (x + e / 2, y + h, z + e / 2), t)
    for x, z in ((-4.8, -4.9), (4.8, -4.9), (-4.8, 4.9), (4.8, 4.9)):
        dente(x, z, 2.8, 1.3)
        dente(x * 1.08, z, 1.0, .65, 35.0)
    for x, z in ((-2.4, -5.1), (2.4, -5.1), (0, 5.1), (-5.1, 0), (5.1, 0)):
        dente(x, z, 1.5, 1.2)
    c("elmo", "head", (-1.2, 31.6, -5.85), (1.2, 34.3, -5.2), desenho([" ll ", " lb ", "lbbl", "lbkl", "bkkb", "bbbb"], {"l": "9a9488", "b": FE, "k": "1c1918"}))
    c("elmo", "head", (-.7, 29.0, -5.65), (.7, 31.6, -5.15), desenho(["bbbb", "bkkb", "bkkb", " bb ", " bb "], {"b": "7a746a", "k": "15110f"}))

    # ---- peito: colo de renda, gargantilha, corpete com friso
    def colo(f, u, v, W, H):
        if f in ("up", "down"): return hexc("2a1a1e")
        if (u + v) % 4 == 0 and v % 2: return None
        return hexc("2a1a1e") if (u + v) % 2 else hexc("37222a")
    c("peito", "body", (-4.35, 19.8, -2.35), (4.35, 24.3, 2.35), colo)
    c("peito", "body", (-2.7, 23.1, -3.0), (2.7, 24.45, -2.4), friso(aco2, "57514a"))
    c("peito", "body", (-4.45, 14.0, -2.6), (4.45, 20.3, 2.6), aco2)
    p("peito", "body", (-4.4, 18.3, -3.9), (-.15, 21.8, -2.65), bojo)
    c("peito", "body", (-.75, 17.6, -3.45), (.75, 20.0, -2.7), placa(OURO, "6e5128", .14, 7))
    c("peito", "body", (-3.2, 14.3, -3.35), (3.2, 18.5, -2.65), ventre)
    c("peito", "body", (-4.2, 16.0, 2.55), (4.2, 23.0, 3.1), costas)
    c("peito", "body", (-4.95, 12.6, -3.05), (4.95, 14.5, 3.05), friso(aco, alto=True))
    c("peito", "body", (-1.8, 11.7, -3.6), (1.8, 13.6, -3.0), friso(aco3))
    p("peito", "body", (-5.2, 11.5, -2.7), (-4.0, 13.5, 2.7), friso(aco2), [0, 0, 6])
    # as duas flechas: ombro esquerdo (sobe por trás) e flanco esquerdo
    flecha((3.0, 21.0, 2.2), (9.6, 30.6, 4.6))
    flecha((2.8, 14.8, -3.6), (10.6, 19.6, -4.9))

    # ---- braços: manga rubra, braçal com dois aros de ouro
    p("peito", "rightArm", (-8.3, 17.5, -2.3), (-3.7, 24.3, 2.3), pano("611419", 4))
    p("peito", "rightArm", (-8.45, 13.3, -2.45), (-3.62, 17.4, 2.45), aco)
    p("peito", "rightArm", (-8.6, 16.9, -2.6), (-3.56, 17.7, 2.6), liso(OURO2))
    p("peito", "rightArm", (-8.6, 13.9, -2.6), (-3.56, 14.6, 2.6), liso(OURO))
    p("peito", "rightArm", (-8.45, 12.4, -2.45), (-3.66, 13.4, 2.45), liso("2c2421"))
    # ombreiras em três lamelas
    p("peito", "rightArm", (-9.3, 22.7, -3.0), (-4.3, 25.1, 3.0), friso(aco))
    p("peito", "rightArm", (-8.7, 25.05, -2.4), (-4.8, 26.0, 2.4), aco3)
    p("peito", "rightArm", (-9.7, 21.2, -3.3), (-4.1, 22.9, 3.3), friso(aco2))
    p("peito", "rightArm", (-9.0, 20.0, -2.7), (-4.0, 21.3, 2.7), aco)
    c("peito", "rightArm", (-5.0, 23.6, -3.6), (-4.2, 26.6, 3.6), friso(aco3, alto=True))       # aba junto ao pescoço
    c("peito", "leftArm", (4.2, 23.6, -3.6), (5.0, 26.6, 3.6), friso(aco3, alto=True))

    # espinhos: só na ombreira direita
    def espinho(a, b, e):
        def t(f, u, v, W, H): return hexc("918b80") if f == "up" or v < H * .3 else hexc("5c5852") if v < H * .65 else hexc(FE2)
        vara("peito", "rightArm", a, b, e, t)
    for a, b, e in (((-8.4, 24.4, -2.0), (-12.4, 28.6, -2.6), 1.15), ((-8.6, 24.2, .1), (-13.4, 26.8, .2), 1.3), ((-8.4, 24.4, 2.2), (-11.8, 29.0, 2.9), 1.15),
                    ((-7.4, 25.6, -.8), (-9.6, 30.2, -.9), 1.0), ((-9.0, 22.2, 1.4), (-12.4, 23.0, 1.9), .9)):
        espinho(a, b, e)
        q = [x + (y - x) * .55 for x, y in zip(a, b)]
        espinho(q, (q[0] - .2, q[1] + 1.7, q[2]), .55)

    # ---- calça: aço nas pernas, meia na coxa e o pano rubro aberto na frente
    def meia(f, u, v, W, H):
        if f in ("up", "down"): return hexc("22151a")
        if (u + v) % 4 == 0 and v % 3 == 1: return None
        return hexc("22151a") if (u + v) % 2 else hexc("2f1d23")
    p("calca", "rightLeg", (-4.25, .4, -2.32), (.16, 12.3, 2.32), meia)
    p("calca", "rightLeg", (-4.5, 6.9, -2.8), (-.3, 9.6, 2.5), friso(aco, alto=True))
    p("calca", "rightLeg", (-3.7, 6.6, -3.2), (-1.0, 8.9, -2.75), aco3)               # joelheira
    c("calca", "leftLeg", (3.2, 9.55, -2.55), (4.65, 11.6, 2.55), friso(aco2))
    c("calca", "body", (-4.7, 11.2, -2.8), (4.7, 12.8, 2.8), pano_q(12.8, 1, .8))
    # frente: (y1, y0, borda de fora, borda da fenda) — direita larga em diagonal, esquerda estreita
    for i, (y1, y0, mr, xr, ml, xl, z, h) in enumerate((
            (12.6, 10.0, 5.2, 1.7, 5.2, 2.3, 3.2, 0), (10.1, 7.4, 5.5, .1, 5.4, 3.1, 3.4, 0), (7.5, 4.6, 5.8, -1.5, 5.7, 3.9, 3.6, 2), (4.7, 1.6, 6.3, -2.9, 6.3, 4.7, 3.8, 5))):
        g = .05 * (i % 2)
        c("calca", "saia_r", (-mr - g, y0, -z - .4 - g), (xr, y1, -z + .8), pano_q(y1, 3, .75, h, 1))
        c("calca", "saia_l", (xl, y0 + .3, -z + g - .02), (ml + g, y1 - .02, -z + .85), pano_q(y1, 7, -.75, h, -1))
    # lados e costas em degraus que abrem até quase o chão
    for i, (y1, y0, m, co, d) in enumerate(((12.6, 8.8, 5.3, 3.2, 0), (9.6, 5.6, 5.8, 3.6, 0), (6.4, 2.9, 6.3, 4.1, 2), (3.9, .4, 6.9, 4.7, 5))):
        g = .05 * (i % 2)
        for osso, s, sem in (("saia_r", -1, 11), ("saia_l", 1, 14)):
            a, b = sorted((s * (m + .08), s * (m - .9)))
            c("calca", osso, (a, y0 + .06, -2.6 - .15 * i), (b, y1 - .06, co - .8), pano_q(y1, sem + i, 0, d))
            a, b = sorted((s * .04, s * m))
            c("calca", osso, (a, y0 + .03, co - .85), (b, y1 - .03, co + g), pano_q(y1, sem + i + 2, 0, d))
    # bordas de ouro na cintura, de onde o pano sai
    vara("calca", "saia_r", (-4.6, 12.3, -3.9), (1.4, 10.3, -3.95), .55, liso(OURO))                 # fio de ouro que segura o drapeado

    # ---- botas: greva de aço com dois aros de ouro e sapato
    p("bota", "rightLeg", (-4.4, .1, -2.6), (-.2, 6.6, 2.6), aco2)
    p("bota", "rightLeg", (-3.9, 1.6, -3.1), (-.7, 6.0, -2.55), aco3)
    p("bota", "rightLeg", (-4.6, 5.4, -3.25), (-.14, 6.4, 2.8), liso(OURO))
    p("bota", "rightLeg", (-4.55, 1.7, -3.3), (-.16, 2.6, 2.75), liso(OURO2))
    p("bota", "rightLeg", (-4.55, 0, -4.3), (-.18, 1.65, 2.7), aco)
    _desencontra(A)
