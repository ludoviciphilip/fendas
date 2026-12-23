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
    """pano rubro pesado atrás: dobras pela posição, escurece perto da barra"""
    def t(f, u, v, W, H):
        y = y1 - v / PPU
        if f == "down": return None
        if f == "up": return hexc(VINHO2)
        if dente:
            corte = round(acaso("r", sem, f in ("east", "west"), u // 2) * dente) + (u % 2)
            if v >= H - corte: return None
        k = (u + sem) % 7
        col = hexc(SANGUE if k < 1 else VINHO if k < 4 else VINHO2 if k < 6 else FUNDO)
        return tom(col, -.22) if y < 4 else col
    return t


def drapeado(y1, xmax, dente=0, ourela=True):
    """dobras que descem em diagonal do quadril direito para a fenda, contínuas de um anel ao outro (x e y do mundo)"""
    def t(f, u, v, W, H):
        if f == "down": return None
        if f == "up": return hexc(VINHO)
        if dente:
            corte = round(acaso("d", f == "north", u // 2) * dente) + (u % 2)
            if v >= H - corte: return None
        g = (12.8 - y1) * PPU + v
        if f == "north":
            if ourela and u == 0: return hexc(SANGUE)
            d = (xmax - (u + .5) / PPU + 5.6) * PPU
        else: d = 0 if f in ("west", "east") else u
        k = (g - d * .95 - .012 * d * d) % 7
        col = hexc(SANGUE if k < 1.6 else VINHO if k < 4.2 else VINHO2 if k < 5.8 else FUNDO)
        return tom(col, -.18) if y1 - v / PPU < 3.5 else col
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
    """placas em V com fio de ouro e o cadarço no meio"""
    if f != "south": return aco(f, u, v, W, H)
    m = abs(u - (W - 1) / 2)
    if m < 2:
        if (v + int(m)) % 3 == 0: return hexc("b88d40")
        return hexc(FUNDO)
    if m < 3: return hexc(OURO2)
    k = int(v + m * .8) % 5
    if v == H - 1: return hexc(OURO)
    return hexc(OURO if k == 0 else FE3 if k == 1 else FE if k < 4 else "1c1a19")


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
    def justo(f, u, v, W, H):
        """flancos na sombra: a parte clara afina na cintura"""
        if f in ("up", "down") or f in ("east", "west"): return hexc("221f1e")
        m = abs(u - (W - 1) / 2)
        meia = 3.4 + abs(v / max(1, H - 1) - .7) * 6
        if m > meia: return hexc("1b1718")
        if m > meia - 1: return hexc(FE3)
        return aco2(f, u, v, W, H)
    c("peito", "body", (-4.4, 14.0, -2.6), (4.4, 20.3, 2.6), justo)
    p("peito", "body", (-4.4, 18.3, -3.9), (-.15, 21.8, -2.65), bojo)
    c("peito", "body", (-.75, 17.6, -3.45), (.75, 20.0, -2.7), placa(OURO, "6e5128", .14, 7))
    c("peito", "body", (-3.2, 14.3, -3.35), (3.2, 18.5, -2.65), ventre)
    c("peito", "body", (-4.2, 16.0, 2.55), (4.2, 23.0, 3.1), costas)
    c("peito", "body", (-4.6, 12.6, -3.05), (4.6, 14.4, 3.05), friso(aco, alto=True))
    c("peito", "body", (-1.8, 11.7, -3.6), (1.8, 13.6, -3.0), friso(aco3))
    p("peito", "body", (-5.2, 11.5, -2.7), (-4.0, 13.5, 2.7), friso(aco2), [0, 0, 6])
    # as duas flechas: ombro esquerdo (sobe por trás) e flanco esquerdo
    flecha((3.0, 21.0, 2.2), (9.6, 30.6, 4.6))
    flecha((2.8, 14.8, -3.6), (10.6, 19.6, -4.9))

    # ---- braços: uma caixa colada, manga rubra em cima e braçal de ferro com dois fios de ouro
    def braco(face, u, v, W, H):
        if face == "up": return hexc(VINHO)
        if face == "down": return hexc("2c2421")
        y = 24.3 - (v + .5) / PPU
        if y > 17.6: return pano("611419", 4)(face, u, v, W, H)
        if 16.6 < y or 13.4 < y < 14.4: return hexc(OURO2 if u % 4 else OURO)
        if y < 13.4: return hexc("2c2421")
        return hexc(FE3 if u == 2 else FE2 if u in (0, W - 1) else FE)
    p("peito", "rightArm", (-8.35, 12.4, -2.35), (-3.7, 24.3, 2.35), braco)
    # ombreiras em três lamelas
    p("peito", "rightArm", (-9.3, 22.7, -3.0), (-4.3, 25.1, 3.0), friso(aco))
    p("peito", "rightArm", (-8.7, 25.05, -2.4), (-4.8, 26.0, 2.4), aco3)
    p("peito", "rightArm", (-9.7, 21.2, -3.3), (-4.1, 22.9, 3.3), friso(aco2))
    p("peito", "rightArm", (-9.0, 20.0, -2.7), (-4.0, 21.3, 2.7), aco)
    c("peito", "rightArm", (-5.0, 23.6, -3.6), (-4.2, 26.6, 3.6), friso(aco3, alto=True))       # aba junto ao pescoço
    c("peito", "leftArm", (4.2, 23.6, -3.6), (5.0, 26.6, 3.6), friso(aco3, alto=True))

    # espinhos: só na ombreira direita, curtos e com a base enfiada na placa
    base_e = lambda f, u, v, W, H: hexc("4a4641" if f == "up" or u == 0 else "24211f" if v == H - 1 else "34312f")
    ponta_e = lambda f, u, v, W, H: hexc("7a756b" if f == "up" or v == 0 else "403d39")
    for x, y, z, h in ((-9.0, 24.4, -2.2, 2.3), (-9.3, 24.0, .1, 2.8), (-9.0, 24.4, 2.3, 2.2), (-7.9, 25.4, -1.1, 2.5), (-7.9, 25.4, 1.3, 2.1)):
        a = (x, y, z); m = (x - h * .6, y + h * .65, z * 1.04); b = (x - h * 1.05, y + h * 1.1, z * 1.08)
        vara("peito", "rightArm", a, m, 1.35, base_e)
        vara("peito", "rightArm", (x - h * .48, y + h * .52, z * 1.03), b, .6, ponta_e)

    # ---- calça: aço nas pernas, meia na coxa e o pano rubro de um lado só
    def meia(f, u, v, W, H):
        if f in ("up", "down"): return hexc("22151a")
        if (u + v) % 4 == 0 and v % 3 == 1: return None
        return hexc("22151a") if (u + v) % 2 else hexc("2f1d23")
    p("calca", "rightLeg", (-4.25, .4, -2.32), (.16, 12.3, 2.32), meia)
    c("calca", "rightLeg", (-4.5, 6.9, -2.8), (-.3, 9.6, 2.5), friso(aco, alto=True))
    c("calca", "rightLeg", (-3.7, 6.6, -3.2), (-1.0, 8.9, -2.75), aco3)               # joelheira
    c("calca", "leftLeg", (3.2, 9.55, -2.55), (4.65, 11.6, 2.55), friso(aco2))
    c("calca", "body", (-4.7, 11.2, -2.8), (4.7, 12.8, 2.8), pano_q(12.8, 1, .8))
    # a perna esquerda inteira de aço, da coxa ao pé
    def placa_coxa(f, u, v, W, H):
        if f in ("up", "down"): return hexc(FE2)
        if v == 0: return hexc(OURO)
        if v == H - 1: return hexc("1c1a19")
        return hexc(FE3 if u in (1, 2) else FE2 if u in (0, W - 1) else FE)
    c("calca", "leftLeg", (.1, 9.7, -2.85), (4.5, 12.2, 2.6), placa_coxa)
    c("calca", "leftLeg", (.35, 7.6, -2.65), (4.25, 9.75, 2.45), placa_coxa)
    c("calca", "leftLeg", (.8, 6.4, -3.45), (3.6, 8.8, -2.6), placa_coxa)                # joelheira
    c("calca", "leftLeg", (.25, 6.3, -2.55), (4.35, 7.7, 2.55), aco2)
    # frente: pano de um lado só; a borda da fenda recua para fora a cada anel
    for i, (y1, y0, x1, z, h) in enumerate(((12.7, 10.5, 1.9, 3.15, 0), (10.6, 8.0, .35, 3.27, 0), (8.1, 5.2, -.35, 3.39, 0), (5.3, 1.7, -.9, 3.51, 5))):
        m = (5.3, 5.7, 6.35, 7.1)[i]
        c("calca", "saia_r", (-m, y0, -z), (x1, y1, -z + .85), drapeado(y1, x1, h))
    # lado direito e costas em degraus
    for i, (y1, y0, m, co, d) in enumerate(((12.6, 8.8, 5.2, 3.3, 0), (9.6, 5.6, 5.9, 3.9, 0), (6.4, 2.9, 6.6, 4.6, 2), (3.9, .4, 7.4, 5.5, 5))):
        g = .05 * (i % 2)
        a, b = -(m + .08), -(m - 1.3)
        c("calca", "saia_r", (a, y0 + .06, -2.6 - .1 * i), (b, y1 - .06, co - .8), drapeado(y1, 0, d, False))
        for osso, s, sem in (("saia_r", -1, 11), ("saia_l", 1, 14)):
            a, b = sorted((s * .04, s * (m if s < 0 else m - .3)))
            c("calca", osso, (a, y0 + .03, co - .85), (b, y1 - .03, co + g), pano_q(y1, sem + i, 0, d))
    vara("calca", "saia_r", (-5.0, 12.4, -3.55), (1.6, 10.7, -3.55), .55, liso(OURO))     # fio de ouro que prende o drapeado

    # ---- botas: greva de aço com dois aros de ouro e sapato
    p("bota", "rightLeg", (-4.4, .1, -2.6), (-.2, 6.6, 2.6), aco2)
    p("bota", "rightLeg", (-3.9, 1.6, -3.1), (-.7, 6.0, -2.55), aco3)
    p("bota", "rightLeg", (-4.6, 5.4, -3.25), (-.14, 6.4, 2.8), liso(OURO))
    p("bota", "rightLeg", (-4.55, 1.7, -3.3), (-.16, 2.6, 2.75), liso(OURO2))
    p("bota", "rightLeg", (-4.55, 0, -4.3), (-.18, 1.65, 2.7), aco)
    _desencontra(A)
