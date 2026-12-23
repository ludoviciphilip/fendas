"""Inverno, corte feminino: galhada de gelo, gola de pelo branco, corpete azul-claro, saia em camadas (marinho e gelo)
aberta na frente sobre uma anágua marinho, cauda congelada em pontas e cristais."""
import math
from kit import *

NV, NV2, NVC = "1c2842", "121a30", "2b3b62"                   # marinho
AZ, AZ2, AZC, AZF = "9fbdd0", "6f90a8", "c8dfeb", "465d74"    # aço azul-claro do corpete
G, GE, GC, GB = "a9d6f0", "669fce", "def3fd", "f6fdff"        # gelo
P, PE, PC = "e2e8ea", "aab7c0", "fbfdfd"                      # pelo


def mistura(a, b, t): return tuple(round(x + (y - x) * t) for x, y in zip(a, b))


def gelo(cor=G, semente=0, ponta=False):
    """cristal: facetas inclinadas, fio claro em cima; `ponta` clareia o alto e acende um pouco"""
    c = hexc(cor)
    def t(f, u, v, W, H):
        r = acaso("g", semente, f, (u + v) // 3, u // 2)
        col = tom(c, .4) if r > .8 else tom(c, -.18) if r < .22 else c
        if f == "up" or v == 0: return (hexc(GB), True) if ponta else tom(col, .45)
        if ponta and v < H * .35: col = mistura(col, hexc(GB), .6)
        if f == "down" or v == H - 1: col = tom(col, -.2)
        if u == 0 and W > 1: col = tom(col, .3)
        return col
    return t


def lasca(cor=G, semente=0, sobe=True):
    """cristal que afina em degraus até a ponta (placa com furos)"""
    base = gelo(cor, semente)
    def t(f, u, v, W, H):
        if f in ("up", "down"): return None if (f == "up") == sobe else base(f, u, v, W, H)
        k = v if sobe else H - 1 - v                       # distância da ponta
        if f in ("north", "south") and abs(u - (W - 1) / 2) > .35 + k * (W / 2) / max(2, H * .65): return None
        if k < 1: return (hexc(GB), True)
        return tom(hexc(GB), 0) if u == 0 else base(f, u, v, W, H)
    return t


def pelo(semente=0, tufo=False):
    """pelo branco com pintas cinza; `tufo` recorta as beiras"""
    def t(f, u, v, W, H):
        r = acaso("p", semente, f, (u + v // 2) // 2, v // 2, W)
        col = hexc(PC) if r > .66 else hexc("7f8d98") if r < .08 else hexc(PE) if r < .32 else hexc(P)
        if f == "down": return tom(col, -.25)
        if tufo and f != "up" and (v == H - 1 or v == 0 or u in (0, W - 1)) and acaso("t", semente, f, u, v) < .45: return None
        if v >= H - 2: col = tom(col, -.1)
        return col
    return t


def busto(f, u, v, W, H):
    c = hexc(AZ)
    if f == "up": return tom(c, .3)
    if f == "down": return tom(c, -.4)
    if f != "north": return tom(c, -.08)
    if v == 0: return hexc(AZC)
    if v == H - 1 or u in (0, W - 1): return hexc(AZF)
    return hexc(AZC) if v < 3 and 1 < u < W - 3 else tom(c, -.14) if v > H * .65 else c


def corpete(f, u, v, W, H):
    """barbatanas em pé, ponteado no meio e cadarço atrás"""
    c = hexc(AZ)
    if f in ("up", "down"): return tom(c, .2 if f == "up" else -.3)
    m = abs(u - (W - 1) / 2)
    if v == 0: return hexc(AZC)
    if f == "south" and m < 2.6: return hexc(AZC) if (v + int(m)) % 3 == 0 else hexc(AZF)
    if f == "north" and m < 1: return hexc(AZF) if v % 3 == 1 else tom(c, .05)
    if int(m - v * .22) == 3: return hexc(AZC)
    if int(m - v * .22) == 4: return hexc(AZ2)
    return tom(c, -.22) if u % 5 == 0 else c


def renda_gelo(semente=0, furos=True):
    """manga e colo de tule azulado, vazado"""
    c = hexc("a6c3d8")
    def t(f, u, v, W, H):
        if f in ("up", "down"): return c
        a, b = (u + semente) % 4, (v + (u + semente) // 4 * 2) % 4
        if (a, b) == (1, 1): return hexc(GC)
        if (a, b) == (3, 3): return None if furos else c
        return tom(c, -.08) if (u + v) % 2 else c
    return t


def pregas(topo, sem=0):
    """anágua marinho: pregas fundas, contínuas de um anel ao outro"""
    c, l, e = map(hexc, (NV, NVC, NV2))
    def t(f, u, v, W, H):
        if f == "up": return c
        if f == "down": return e
        k = (u + sem) % 5
        col = l if k == 1 else e if k in (3, 4) else c
        return tom(col, -.25) if (13 - topo) * PPU + v > 21 else col
    return t


def camada(x0, x1, y0, y1, abre=True, sem=0, barra=True):
    """as camadas de cima: cor pela altura no mundo (gelo no quadril, marinho no meio, gelo no chão), pontas geladas
    entre uma e outra e, na frente, a abertura com fio claro."""
    def t(f, u, v, W, H):
        if f == "down" or (abre and f == "south"): return None
        if f == "up":
            if abre and abs(x1 - (u + .5) / PPU) < 1.9 + max(0, 12.5 - y1) * .19: return None
            return tom(hexc(G), .15) if y1 > 9 else hexc(NV)
        y = y1 - (v + .5) / PPU
        if f == "north": x = x1 - (u + .5) / PPU
        elif f == "south": x = x0 + (u + .5) / PPU
        else: x = u / PPU + (sem % 3)
        k = int(x * 2 + 40)
        dente = (0, 1.8, .7, .2, 2.3, 1.1, .1)[(k // 2 + sem) % 7]          # dentes das penas de gelo
        if f == "north" and abre:
            meio = 1.5 + max(0, 12.5 - y) * .19
            if abs(x) < meio: return None
            if abs(x) < meio + .5: return hexc(GB) if y < 5 else hexc(GC)
            if abs(x) < meio + .95: return hexc(G) if y < 8 else hexc(GE)
        risco = (k % 5 == 0)
        if y > 10.6 - dente * .7:                                           # babado do quadril
            return hexc(GC if y < 11.3 - dente * .7 else GE if risco else G)
        if y > 4.8 - dente:                                                 # marinho com geada na ponta
            if y < 5.6 - dente: return hexc(GC)
            if y < 6.3 - dente and (k + v) % 3 == 0: return hexc(GE)
            return hexc(NVC if k % 4 == 1 else NV2 if risco else NV)
        col = mistura(hexc("cbe6f8"), hexc("456d9c"), min(1, max(0, (y - .5) / 3.6)))
        if y > 4.6 - dente * .5 and (k + sem) % 3 == 0: col = hexc(NVC)
        return tom(col, .25) if k % 6 == 2 else tom(col, -.14) if risco else col
    return t


def descola(A):
    """afasta em .05 toda face que ficou no mesmo plano de outra do mesmo osso (senão pisca no jogo)"""
    for _ in range(12):
        mudou = False
        for i, a in enumerate(A.cubos):
            for b in A.cubos[i + 1:]:
                if a["osso"] != b["osso"] or a["giro"] or b["giro"]: continue
                for k in range(3):
                    if not all(min(a["ate"][j], b["ate"][j]) - max(a["de"][j], b["de"][j]) > .05 for j in range(3) if j != k): continue
                    for lado, s in (("de", -1), ("ate", 1)):
                        if abs(a[lado][k] - b[lado][k]) < .045: b[lado][k] = a[lado][k] + s * .05; mudou = True
        if not mudou: return


def monta(A):
    c, p = A.caixa, A.par

    def galho(a, b, e, tinta):
        """barra de a até b (lado de x negativo e o espelho)"""
        for s in (1, -1):
            q, r = ((s * o[0], o[1], o[2]) for o in (a, b))
            d = [j - i for i, j in zip(q, r)]; n = math.sqrt(sum(x * x for x in d)); m = [(i + j) / 2 for i, j in zip(q, r)]; h = n / 2 + e * .25; e *= 1.12
            giro = [math.degrees(math.asin(d[2] / n)) * -1, 0, math.degrees(math.atan2(-d[0], d[1]))]
            c("elmo", "head", (m[0] - e / 2, m[1] - h, m[2] - e / 2), (m[0] + e / 2, m[1] + h, m[2] + e / 2), tinta, giro, m)

    # ---- elmo: aro de gelo fino, coroa de lascas e a galhada
    aro = gelo(G, 1)
    c("elmo", "head", (-5.0, 30.7, -5.1), (5.0, 31.9, -4.75), aro)
    p("elmo", "head", (-5.1, 30.75, -4.8), (-4.75, 31.85, 4.8), aro)
    c("elmo", "head", (-5.0, 30.7, 4.75), (5.0, 31.9, 5.1), aro)
    c("elmo", "head", (-1.3, 31.6, -5.35), (1.3, 36.4, -4.95), lasca(G, 2))
    c("elmo", "head", (-1.0, 28.9, -5.3), (1.0, 31.0, -4.95), lasca(GE, 3, False))
    for x, h, w in ((-2.6, 2.9, 1.4), (-4.2, 2.2, 1.2)):
        p("elmo", "head", (x - w / 2, 31.7, -5.25), (x + w / 2, 31.7 + h, -4.9), lasca(G, int(-x * 3)))
    c("elmo", "head", (-1.0, 31.7, 4.8), (1.0, 34.0, 5.15), lasca(G, 9))
    tronco, fino, pont = gelo(GE, 11), gelo(G, 12), gelo(G, 13, True)
    galho((-4.8, 31.0, -.6), (-6.9, 33.4, -.4), 1.5, tronco)
    galho((-6.9, 33.4, -.4), (-7.6, 36.4, -.2), 1.3, tronco)
    galho((-7.6, 36.4, -.2), (-7.0, 39.0, 0), 1.0, fino)
    galho((-7.0, 39.0, 0), (-5.9, 41.0, .1), .75, pont)
    galho((-7.3, 37.6, -.1), (-9.4, 40.2, .3), .8, pont)
    galho((-7.3, 34.9, -.3), (-10.0, 36.2, -.5), 1.0, fino)
    galho((-10.0, 36.2, -.5), (-10.6, 38.6, -.5), .75, pont)
    galho((-6.2, 32.6, -.5), (-5.2, 36.2, -1.4), .9, pont)
    p("elmo", "head", (-10.0, 33.6, -.6), (-9.3, 36.0, -.2), lasca(G, 21, False))      # pingentes

    # ---- peito: colo de tule, busto, corpete em bico e cinto
    c("peito", "body", (-4.32, 20.4, -2.32), (4.32, 24.3, 2.32), renda_gelo(1))
    c("peito", "body", (-4.4, 17.4, -2.5), (4.4, 21.2, 2.5), corpete)
    p("peito", "body", (-4.25, 18.6, -3.6), (-.12, 21.9, -2.4), busto)
    c("peito", "body", (-4.45, 13.2, -2.7), (4.45, 18.9, 2.7), corpete)
    c("peito", "body", (-4.75, 12.3, -3.0), (4.75, 13.6, 3.0), placa(AZC, semente=2))
    c("peito", "body", (-2.2, 11.2, -3.15), (2.2, 12.6, -2.8), por(placa(AZ), north=desenho(["aaaaaaaa", " abbbba ", "  abba  ", "   aa   "], {"a": AZC, "b": AZ2})))
    c("peito", "body", (-.8, 12.2, -3.4), (.8, 13.8, -2.95), brilha(GE, GC))
    # gola de pelo: rolos sobre os ombros, por trás da nuca e em V nas costas
    p("peito", "body", (-4.9, 22.2, -3.6), (-2.0, 24.75, -2.2), pelo(1, True))
    c("peito", "body", (-4.8, 21.3, 2.2), (4.8, 24.7, 4.5), pelo(2, True))
    c("peito", "body", (-3.4, 19.8, 2.4), (3.4, 21.8, 4.0), pelo(3, True))
    c("peito", "body", (-1.6, 18.6, 2.5), (1.6, 20.2, 3.5), pelo(4, True))
    p("peito", "rightArm", (-9.8, 21.6, -3.5), (-4.9, 25.6, 3.5), pelo(5, True))
    p("peito", "rightArm", (-9.2, 25.4, -2.6), (-5.2, 26.5, 2.6), pelo(6, True))
    # manga: babado de gelo sob o pelo, tule justo, punho
    p("peito", "rightArm", (-8.3, 16.0, -2.3), (-3.72, 24.2, 2.3), renda_gelo(3, False))
    p("peito", "rightArm", (-9.1, 18.9, -3.0), (-3.7, 22.2, 3.0), rasgado(gelo(G, 31), 4, 5, 2))
    p("peito", "rightArm", (-8.6, 12.6, -2.55), (-3.7, 16.4, 2.55), por(placa(AZ, semente=4), north=corpete))
    p("peito", "rightArm", (-8.75, 15.8, -2.7), (-3.66, 16.8, 2.7), gelo(GC, 33))

    # ---- calça: meia marinho, anágua pregueada e as camadas abertas na frente
    p("calca", "rightLeg", (-4.2, .4, -2.3), (.16, 12.3, 2.3), pregas(12.3, 1))
    c("calca", "body", (-4.7, 11.0, -2.8), (4.7, 12.9, 2.8), camada(-4.7, 4.7, 11.0, 12.9))
    for y1, y0, m, z in ((12.0, 8.0, 4.6, 2.7), (8.2, 4.0, 5.0, 2.95), (4.2, .2, 5.6, 3.3)):
        p("calca", "saia_r", (-m + .5, y0, -z), (-.02, y1, -z + .55), pregas(y1, int(m * 2)))
    aneis = [(12.6, 9.0, 5.35, 3.35, 3.0), (9.6, 6.0, 6.3, 3.55, 3.2), (6.6, 3.0, 7.7, 3.8, 3.5), (3.6, .2, 9.2, 4.1, 4.0)]
    for i, (y1, y0, m, fr, co) in enumerate(aneis):
        th = .7 if i == 0 else round(m - aneis[i - 1][2] + .55, 2)
        for osso, s in (("saia_r", -1), ("saia_l", 1)):
            a, b = sorted((s * .02, s * m))
            c("calca", osso, (a, y0, -fr), (b, y1, -fr + .5), camada(a, b, y0, y1, True, i))                    # frente
            a, b = sorted((s * m, s * (m - th)))
            c("calca", osso, (a, y0 + .06, -fr + .45), (b, y1 - .06, co), camada(a, b, y0, y1, False, i + 2 + (s > 0)))   # lados
            a, b = sorted((s * .02, s * (m - .1)))
            c("calca", osso, (a, y0 + .12, co - max(.6, th)), (b, y1 - .12, co + .1), camada(a, b, y0, y1, False, i * 2 + (s > 0)))
    # penas de gelo que caem abertas dos lados do quadril
    p("calca", "saia_r", (-6.5, 7.0, -3.0), (-5.5, 12.2, -.1), rasgado(gelo(G, 41), 7, 41, 1), [0, 0, -13], [-5.6, 12.2, 0])
    p("calca", "saia_r", (-6.65, 6.2, -.2), (-5.65, 11.8, 2.8), rasgado(gelo(GE, 43), 7, 43, 1), [0, 0, -16], [-5.75, 11.8, 0])
    # cristais nos cantos da frente, perto do chão
    p("calca", "saia_r", (-8.0, 1.0, -4.9), (-6.3, 6.8, -4.2), lasca(G, 51), [0, 0, 16], [-7.1, 1, -4.5])
    p("calca", "saia_r", (-8.2, 1.0, -4.6), (-6.8, 4.5, -4.0), lasca(GC, 52), [0, 0, 34], [-7.4, 1.2, -4.3])

    # ---- cauda congelada: degraus que se abrem, depois as pontas rentes ao chão
    for i, (m, y0, y1, z0, z1) in enumerate(((4.6, 8.4, 11.8, 2.8, 4.1), (6.0, 6.0, 8.9, 3.2, 4.6), (7.4, 3.8, 6.4, 3.6, 5.5),
                                             (8.8, 1.9, 4.2, 4.2, 6.6), (10.0, .25, 2.3, 4.9, 7.7))):
        c("calca", "cauda", (-m, y0, z0), (m, y1, z1), camada(-m, m, y0, y1, False, i * 3 + 1))
    for i, (x, ang, comp, e) in enumerate(((-7.2, -52, 3.0, 1.5), (-5.0, -32, 2.4, 2.0), (-2.2, -10, 1.6, 2.2),
                                           (2.2, 10, 1.6, 2.2), (5.0, 32, 2.4, 2.0), (7.2, 52, 3.0, 1.5))):
        z, y = 6.45, .25 + .07 * (i % 2)
        c("calca", "cauda", (x - e / 2, y, z), (x + e / 2, y + .6, z + comp), _ponta, [0, ang, 0], [x, y, z])
    # cristais sobre a cauda
    p("calca", "cauda", (-8.8, 2.0, 6.8), (-7.4, 6.0, 7.4), lasca(G, 61), [-18, 0, 20], [-8.1, 2.2, 7.1])
    p("calca", "cauda", (5.2, 1.8, 7.3), (6.4, 4.8, 7.9), lasca(GC, 62), [-22, 0, -16], [5.8, 2.0, 7.6])

    # ---- botas escuras com biqueira de gelo
    p("bota", "rightLeg", (-4.3, 1.3, -2.5), (-.35, 6.0, 2.5), pregas(6, 2))
    p("bota", "rightLeg", (-4.45, 5.4, -2.65), (-.25, 6.4, 2.65), pelo(11))
    p("bota", "rightLeg", (-4.4, 0, -3.2), (-.3, 1.5, 2.65), placa(AZF, semente=8))
    p("bota", "rightLeg", (-4.0, .02, -4.4), (-.7, 1.1, -3.1), placa(AZ2, semente=9))
    p("bota", "rightLeg", (-3.0, 1.4, -2.9), (-1.6, 5.0, -2.45), lasca(G, 71, False))
    descola(A)


def _ponta(f, u, v, W, H):
    """ponta de gelo deitada: afina para longe da saia"""
    if f in ("up", "down"):
        k = v if f == "down" else H - 1 - v
        if abs(u - (W - 1) / 2) > .4 + k * (W / 2) / max(2, H * .7): return None
        return (hexc(GB), True) if k < 1 else hexc(GC) if u <= W // 2 else hexc(G)
    if f == "south": return None
    return hexc(GE)
