"""Rei Sitiado, corte feminino: a rainha do cerco. Coroa de ferro altíssima e irregular, corpete de ferro com friso de
ouro, manto preto que escorre em vermelho escuro, correntes caídas do cinto, vestido em farrapos e uma flecha cravada na cintura."""
from kit import *

FE, FE2, FE3 = "4b4845", "312e2d", "6a665f"          # ferro
OURO, OURO2 = "a8843c", "c6a354"
PRETO, VINHO, VINHO2, SANGUE = "1b1517", "4c1519", "330f13", "661b1f"
aco, aco2, aco3 = placa(FE, "4a382c", .09), placa(FE2, "3c2c22", .10, 3), placa(FE3, "55483a", .08, 5)
ouro = placa(OURO, "6e5128", .16, 7)


def trapo(y1, sem=0, alto=None, dente=0, manto=False):
    """pano rubro em tiras verticais: cor pela altura do mundo (preto em cima se `alto`), barra em línguas desiguais"""
    def t(f, u, v, W, H):
        y = y1 - v / PPU
        if f == "down": return None
        if f == "up": return hexc("161114") if alto and y1 > alto - 3 else hexc("3a1014")
        if dente:
            corte = round(acaso("r", sem, f in ("east", "west"), u // 2) * dente) + (u % 2)
            if v >= H - corte: return None
        i = int((u - W / 2 + 40) // 2) if f in ("north", "south") else u // 2
        k = acaso("k", sem, i)
        base = VINHO if k < .5 else VINHO2 if k < .76 else SANGUE
        if manto: base = "3a0f14" if k < .5 else "26090e" if k < .8 else "4c1519"
        elif not alto: base = "5c181c" if k < .45 else VINHO2 if k < .65 else "75202a"
        if alto is not None:
            lim = alto - 3.5 * acaso("p", sem, i)
            if y > lim: base = "231c20" if k > .72 else PRETO
            elif y > lim - 2: base = "2a0f14"
            elif y < 3.5 + 3 * acaso("b", sem, i // 2): base = "2b1012" if k < .7 else VINHO2
        col = hexc(base)
        if u % 4 == 0: col = tom(col, .08)
        elif u % 4 == 3: col = tom(col, -.24)
        if (v + u // 2 * 3) % 11 == 0: col = tom(col, -.12)
        return col
    return t


def elo(f, u, v, W, H):
    """corrente: elo de frente (furado) e elo de quina, alternados"""
    if f in ("up", "down"): return hexc("3a3734")
    return hexc(("a29c90", "6a665e", "0f0d0c", "4a4641")[(v + (u > 0)) % 4])


def bojo(f, u, v, W, H):
    """copa do corpete: ferro redondo com aro de ouro em cima e brilho"""
    return desenho(["  gggg  ", " gbbbbg ", "gbccbbbg", "gbcbbbbg", "gbbbbbag", "gabbbaag", " gggggg "],
                   {"g": OURO2, "a": FE2, "b": FE, "c": "8a8479"})(f, u, v, W, H) if f == "north" else aco2(f, u, v, W, H)


def ventre(f, u, v, W, H):
    if f != "north": return aco2(f, u, v, W, H)
    m = abs(u - (W - 1) / 2)
    if v == 0 or v == H - 1: return hexc(OURO)
    if m < 1 or 2.4 < m < 3.4: return hexc(OURO2 if v < H // 2 else OURO)
    return aco(f, u, v, W, H)


def filete(base, cor=OURO2):
    c = hexc(cor)
    return lambda f, u, v, W, H: c if f not in ("up", "down") and v in (0, H - 1) else base(f, u, v, W, H)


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

    # ---- elmo: só a coroa (rosto e cabelo da skin ficam à vista)
    aro = desenho(["llllllllllllllllllll", "bbbbbbbbbbbbbbbbbbbb", "bgbbbgbbbbbbbbgbbbgb", "bbbbbbbbbbbbbbbbbbbb", "dddddddddddddddddddd"],
                  {"l": "8b857a", "b": FE, "d": "262322", "g": "77705f", "k": "1a1716"}, base=aco)
    for x0, x1, z0, z1, dy in ((-5.35, 5.35, -5.45, -4.8, 0), (-5.35, 5.35, 4.8, 5.45, .06), (-5.45, -4.8, -5.3, 5.3, .12), (4.8, 5.45, -5.3, 5.3, -.12)):
        c("elmo", "head", (x0, 29.9 + dy, z0), (x1, 32.3 + dy, z1), aro)
    c("elmo", "head", (-1.0, 28.6, -5.75), (1.0, 30.7, -5.3), desenho([" bb ", "bkkb", "bkkb", " bb "], {"b": "857f72", "k": "2a2624"}))  # bico na testa

    def ponta(x, z, h, e=1.0, y=32.0):
        def t(f, u, v, W, H):
            if f == "up": return hexc("9a958a")
            if W > 1 and v < 2 and u == (0 if (x + z) % 2 > 1 else W - 1): return None  # topo lascado
            col = hexc("77736a") if v < H * .18 else hexc(FE) if v < H * .6 else hexc("2f2b29")
            return tom(col, .12) if u == 0 else tom(col, -.2) if u == W - 1 else col
        c("elmo", "head", (x - e / 2, y, z - e / 2), (x + e / 2, y + h, z + e / 2), t)
    for x, h, e in ((-4.95, 7.4, 1.0), (-3.3, 3.4, .8), (-2.0, 6.0, 1.3), (.3, 9.6, 1.2), (1.8, 3.8, .8), (3.2, 7.0, 1.0), (4.95, 5.2, 1.0)):
        ponta(x, -5.15, h, e)
    for x, h, e in ((-4.8, 6.0, 1.0), (-2.5, 8.2, 1.2), (1.1, 7.2, 1.0), (4.8, 8.6, 1.0)):
        ponta(x, 5.15, h, e)
    for z, hr, hl in ((-2.6, 5.0, 3.6), (-.2, 8.4, 6.8), (2.6, 3.8, 8.0)):
        ponta(-5.15, z, hr, .9); ponta(5.15, z + .15, hl, .9)
    # ---- peito: colo de renda, gargantilha de ferro, corpete
    def colo(f, u, v, W, H):
        if f in ("up", "down"): return hexc("2a1a1e")
        if (u + v) % 4 == 0 and v % 2: return None
        return hexc("2a1a1e") if (u + v) % 2 else hexc("37222a")
    c("peito", "body", (-4.35, 19.8, -2.35), (4.35, 24.3, 2.35), colo)
    c("peito", "body", (-2.6, 23.2, -2.95), (2.6, 24.45, -2.4), filete(aco2, "57514a"))
    c("peito", "body", (-4.45, 14.0, -2.6), (4.45, 20.3, 2.6), aco2)
    p("peito", "body", (-4.4, 18.5, -3.9), (-.15, 22.0, -2.6), bojo)
    c("peito", "body", (-.75, 17.6, -3.45), (.75, 20.2, -2.7), ouro)
    c("peito", "body", (-3.2, 14.3, -3.35), (3.2, 18.6, -2.65), ventre)
    c("peito", "body", (-3.7, 15.0, 2.55), (3.7, 21.0, 3.0), filete(aco, "6e5530"))
    c("peito", "body", (-4.95, 12.6, -3.05), (4.95, 14.5, 3.05), filete(aco))      # cinto de ferro e ouro
    c("peito", "body", (-1.7, 11.9, -3.65), (1.7, 13.9, -3.0), filete(aco3))       # bico do cinto
    p("peito", "body", (-5.15, 11.7, -2.6), (-4.0, 13.4, 2.6), filete(aco2), [0, 0, 6])
    # flecha cravada no flanco esquerdo
    a, b = (2.6, 14.6, -3.7), (10.2, 19.3, -5.0)
    vara("peito", "body", a, b, .55, liso("5a3f2a", False))
    for t, gz in ((.86, .0), (.97, .06)):
        m = [q + (r - q) * t for q, r in zip(a, b)]
        c("peito", "body", (m[0] - .95, m[1] - .95, m[2] - .12 - gz), (m[0] + .95, m[1] + .95, m[2] + .12 + gz),
          desenho(["    aa", "   aab", "  aab ", " aab  ", "aab   ", "ab    "], {"a": "d8d2c2", "b": "8d877a"}) if t > .9 else
          desenho(["aa    ", "aab   ", " aab  ", "  aab ", "   aab", "    ab"], {"a": "c9c3b4", "b": "7c766a"}))

    # ---- braços: manga rubra, braçal com dois aros de ouro, manto nos ombros
    p("peito", "rightArm", (-8.35, 17.6, -2.35), (-3.7, 24.3, 2.35), por(pano(VINHO, 4), up=liso(PRETO)))
    p("peito", "rightArm", (-8.6, 13.3, -2.6), (-3.68, 17.9, 2.6), aco)
    p("peito", "rightArm", (-8.75, 17.3, -2.8), (-3.66, 18.3, 2.8), ouro)
    p("peito", "rightArm", (-8.75, 13.9, -2.8), (-3.66, 14.8, 2.8), ouro)
    p("peito", "rightArm", (-8.45, 12.4, -2.45), (-3.72, 13.4, 2.45), liso("2c2421"))
    p("peito", "rightArm", (-9.0, 22.5, -3.0), (-4.3, 25.0, 3.1), trapo(25.0, 11, 19, 3))
    p("peito", "rightArm", (-9.35, 20.6, -.6), (-7.6, 23.4, 3.35), trapo(23.4, 13, 21.4, 3))
    p("peito", "body", (-6.4, 22.4, 1.2), (-3.0, 24.8, 4.2), trapo(24.8, 5, 18), [0, 0, 6])
    # gola alta atrás da nuca
    c("peito", "body", (-5.3, 23.0, 4.75), (5.3, 26.2, 5.5), trapo(27.5, 21, 18))
    p("peito", "body", (-6.1, 22.6, 2.6), (-4.9, 27.4, 5.2), trapo(27.4, 22, 26.2, 3), [0, 0, 6], [-5.5, 22.6, 4])

    # ---- manto: três degraus que abrem até o chão, com as bordas vindo para a frente por fora dos braços
    c("peito", "capa", (-7.6, 15.0, 2.95), (7.6, 23.85, 4.1), trapo(23.85, 31, 19.5, 2, True))
    c("peito", "capa", (-8.9, 7.4, 3.6), (8.9, 15.85, 5.0), trapo(16.0, 31, 19.5, 3, True))
    c("peito", "capa", (-10.9, .25, 4.4), (10.9, 8.6, 6.2), trapo(8.6, 31, 19.5, 4, True))
    c("peito", "cauda", (-9.4, .2, 5.9), (9.4, 3.4, 8.4), trapo(3.4, 31, 19.5, 2, True))
    def capuz(f, u, v, W, H):
        """dobras em U do capuz caído sobre as costas"""
        d = abs(u - (W - 1) / 2) / (W / 2)
        k = v + d * d * 7
        if k >= H: return None
        return hexc(("2b2327", "1b1517", "131012", "0c0a0b")[int(k) % 4])
    c("peito", "capa", (-5.6, 17.6, 4.15), (5.6, 23.6, 4.55), capuz)
    p("peito", "capa", (-9.6, 14.6, .4), (-8.8, 22.6, 3.9), trapo(22.6, 41, 20.5, 4, True))
    p("peito", "capa", (-10.8, 7.6, -.3), (-8.85, 16.0, 4.6), trapo(16.0, 43, 20.5, 5, True))
    p("peito", "capa", (-12.2, .3, -.9), (-9.4, 9.0, 5.6), trapo(9.0, 45, 20.5, 6, True))

    # ---- calça: forro e saia em farrapos, metade em cada perna
    p("calca", "rightLeg", (-4.25, .4, -2.32), (.16, 12.3, 2.32), liso("1d1114", False))
    c("calca", "body", (-4.7, 11.2, -2.8), (4.7, 12.8, 2.8), trapo(12.8, 1))
    aneis = [(12.6, 8.8, 5.3, 3.3, 3.2, 0), (9.6, 5.6, 5.9, 3.55, 3.45, 2), (6.4, 2.9, 6.6, 3.85, 3.7, 3), (3.9, .35, 7.4, 4.2, 4.0, 5)]
    for i, (y1, y0, m, fr, co, d) in enumerate(aneis):
        g = .04 * (i % 2)
        for osso, s in (("saia_r", -1), ("saia_l", 1)):
            sem = 50 + i * 2 + (s > 0)
            x0, x1 = sorted((s * .04, s * m))
            xf0, xf1 = sorted((s * .04, s * (m - .09)))
            c("calca", osso, (xf0, y0, -fr - g), (xf1, y1, -fr + .9), trapo(y1, sem, None, d))
            a, b = sorted((s * (m + .04), s * (m - 1.0)))
            c("calca", osso, (a, y0 + .06, -fr + .85), (b, y1 - .06, co - .8), trapo(y1, sem + 9, None, d))
            c("calca", osso, (x0, y0 + .03, co - .85), (x1, y1 - .03, co + g), trapo(y1, sem + 17, None, d))
    # tiras soltas por cima, para quebrar os degraus
    for x0, x1, y0, y1, z, sem in ((-3.9, -2.1, 3.6, 12.6, -3.75, 71), (-6.2, -4.7, 1.8, 7.6, -4.4, 73)):
        for osso, s in (("saia_r", 1), ("saia_l", -1)):
            a, b = sorted((s * x0, s * x1)); y = y0 + (.9 if s < 0 else 0)
            c("calca", osso, (a, y, z - (.05 if s < 0 else 0)), (b, y1 - (.3 if s < 0 else 0), z + .5), trapo(y1, sem + s, None, 6))
    # correntes: do cinto, em arco, até o quadril
    for osso, s in (("saia_r", -1), ("saia_l", 1)):
        pts = [(s * 2.1, 12.2, -4.0), (s * 2.6, 9.4, -4.45), (s * 3.9, 7.5, -4.75), (s * 5.6, 7.9, -4.55), (s * 6.4, 9.4, -4.0)]
        if s < 0: pts = [(x, y - .7 if 0 < i < 4 else y, z) for i, (x, y, z) in enumerate(pts)]
        for q, r in zip(pts, pts[1:]): vara("calca", osso, q, r, .75, elo)
        if s < 0: vara("calca", osso, (-.8, 12.0, -3.95), (-1.0, 6.6, -4.35), .65, elo)

    # ---- botas escuras que aparecem sob a barra
    p("bota", "rightLeg", (-4.45, .1, -2.6), (-.14, 6.4, 2.6), couro("241b19"))
    p("bota", "rightLeg", (-4.6, 5.6, -2.75), (-.12, 6.8, 2.75), aco2)
    p("bota", "rightLeg", (-3.95, 0, -5.5), (-.5, 2.0, -2.5), couro("30231d"))
    p("bota", "rightLeg", (-3.7, 2.0, -3.4), (-.75, 3.2, -2.55), aco)
    _desencontra(A)
