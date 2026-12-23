"""Inverno, corte feminino: galhada de gelo, gola de pelo branco nos ombros, corpete azul médio de contorno escuro, saia em
A até o chão (marinho em faixas largas, gelo nas bordas da abertura e na barra) e cauda congelada com pontas.
A saia e a cauda são panos inclinados com o contorno recortado na própria pintura: nada de anéis em degrau."""
import math
from kit import *

NV, NV2, NVC = "1d2b4b", "0e1529", "385080"                   # marinho
AZ, AZ2, AZC, AZF = "5b85ad", "41658a", "93b8d6", "121d33"    # azul médio do corpete
G, GE, GC, GB = "a9d6f0", "5d95c6", "d6f0fc", "f6fdff"        # gelo
P, PE, PC = "e6ebed", "b4bfc8", "fdfefe"                      # pelo

# a saia: y do topo, meia-largura em cima e na barra
TOPO, L0, L1 = 12.6, 5.1, 9.1
def meia(y): return L0 + (L1 - L0) * (TOPO - y) / (TOPO - .25)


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
    """cristal que afina até a ponta (placa com furos)"""
    base = gelo(cor, semente)
    def t(f, u, v, W, H):
        if f in ("up", "down"): return None if (f == "up") == sobe else base(f, u, v, W, H)
        k = v if sobe else H - 1 - v                       # distância da ponta
        if f not in ("up", "down") and abs(u - (W - 1) / 2) > .35 + k * (W / 2) / max(2, H * .65): return None
        if k < 1: return (hexc(GB), True)
        return tom(hexc(GB), 0) if u == 0 else base(f, u, v, W, H)
    return t


def pelo(semente=0):
    """pelo branco com pintas cinza e beiras em tufos"""
    def t(f, u, v, W, H):
        r = acaso("p", semente, f, (u + v // 2) // 2, v // 2, W)
        col = hexc(PC) if r > .66 else hexc("75828f") if r < .08 else hexc(PE) if r < .3 else hexc(P)
        if f == "down": return tom(col, -.3)
        if f != "up" and (v == H - 1 or u in (0, W - 1)) and acaso("t", semente, f, u, v) < .4: return None
        if v >= H - 2: col = tom(col, -.1)
        return col
    return t


def corpete(f, u, v, W, H):
    """azul médio, contorno escuro, barbatanas em V e cadarço atrás"""
    c = hexc(AZ)
    if f == "up": return tom(c, .15)
    if f == "down" or u in (0, W - 1) or v == H - 1: return hexc(AZF)
    m = abs(u - (W - 1) / 2)
    if v == 0: return hexc(AZC)
    if f == "south" and m < 2.6: return hexc(AZC) if (v + int(m)) % 3 == 0 else hexc(AZF)
    if f == "north" and m < 1: return hexc(AZF) if v % 3 == 1 else hexc(AZC)
    k = int(m + (H - v) * .2)
    if k == 4: return hexc(AZF)
    if k == 3: return hexc(AZC)
    return hexc(AZ2) if m > W / 2 - 3 else c


def busto(f, u, v, W, H):
    c = hexc(AZ)
    if f == "up": return tom(c, .3)
    if f != "north" or v == H - 1 or u in (0, W - 1): return hexc(AZF)
    if v == 0: return hexc(GC)
    return hexc(AZC) if v < 3 and 1 < u < W - 3 else hexc(AZ2) if v > H * .6 else c


def colo(f, u, v, W, H):
    """tule azulado fino sobre o colo e os ombros"""
    c = hexc("5f83a6")
    if f in ("up", "down"): return c
    if v == H - 1: return hexc(AZF)
    if (u % 4, v % 3) == (1, 1): return None
    return hexc("7a9dbd") if (u + v) % 4 == 0 else c


def manga(f, u, v, W, H):
    """manga justa azul escura que vira luva no antebraço; um fio de gelo no cotovelo e no punho"""
    c = hexc("27395a")
    if f == "up": return hexc("3a5278")
    if f == "down": return hexc(AZF)
    y = 24.3 - (v + .5) / PPU
    if 17.0 < y < 17.6: return hexc(GE)
    if 12.4 < y < 13.0: return hexc(G)
    if y < 17.0: c = hexc("192641")
    if u in (0, W - 1): return tom(c, -.35)
    return tom(c, .2) if u == 2 else tom(c, -.15) if u == W - 3 else c


def marinho(x, sem=0):
    """faixas verticais largas"""
    k = int(x * PPU + 200 + sem) % 11
    return hexc(NVC) if k in (0, 1, 2) else hexc(NV2) if k in (6, 7, 8) else hexc(NV)


def gelo_barra(x, y, sem=0):
    """None acima da geada; embaixo, gelo com dentes desiguais subindo"""
    k = int(x * PPU + 200)
    alto = (1.7, 3.6, 2.2, 1.4, 2.8, 4.3, 2.0, 1.5, 3.0)[(k // 2 + sem) % 9] - (k % 2) * .5
    if y > alto: return None
    if y > alto - .5: return hexc(GB)
    col = mistura(hexc(G), hexc("3f6b9c"), min(1, max(0, (y - .5) / 2.6)))
    return tom(col, .3) if k % 7 == 2 else tom(col, -.15) if k % 5 == 0 else col


def dobras(x):
    """marinho liso das costas: só dobras verticais largas"""
    k = int(x * PPU + 204) % 9
    return hexc(NVC) if k in (0, 1) else hexc(NV2) if k in (5, 6) else hexc(NV)


# veios de gelo que sobem da borda do último pano: (x, quanto sobem de 0 a 1 do caminho até o quadril, desvio)
VEIOS = ((-6.0, .55, 1.4), (-2.2, .9, -.8), (1.8, .65, .9), (6.2, .45, -1.5))


def pano_a(x0, x1, frente):
    """frente (aberta) e costas da saia; as faixas abrem junto com o A"""
    def t(f, u, v, W, H):
        if f not in ("north", "south"): return None
        x = x1 - (u + .5) / PPU if f == "north" else x0 + (u + .5) / PPU
        y = TOPO - (v + .5) / PPU
        h = meia(y)
        if abs(x) > h: return None
        if frente:
            abre = 1.1 + (TOPO - y) * .2
            if abs(x) < abre: return None
            if abs(x) < abre + .55: return hexc(GB)
            if abs(x) < abre + 1.15: return hexc(G) if int(y * 2) % 5 else hexc(GC)
            if abs(x) < abre + 1.6: return hexc(GE) if int(y * 2) % 4 else hexc(G)
        if not frente: return dobras(x * L0 / h)
        return gelo_barra(x, y) or marinho(x * L0 / h)
    return t


def pano_lado(z0, z1):
    """flanco do A: o recorte acompanha a frente e as costas, que se afastam para baixo"""
    def t(f, u, v, W, H):
        if f not in ("east", "west"): return None
        z = z0 + (u + .5) / PPU if f == "east" else z1 - (u + .5) / PPU
        y = TOPO - (v + .5) / H * (TOPO - .25)
        d = (TOPO - y) / (TOPO - .25)
        if not -3.2 - 1.35 * d <= z <= 3.2 + 1.5 * d: return None
        return dobras(z * 6 / (6 + 3 * d))
    return t


def anagua(sem):
    def t(f, u, v, W, H):
        if f == "down": return hexc(NV2)
        if f == "up": return hexc(NV)
        k = (u + sem) % 6
        return tom(hexc(NVC) if k == 1 else hexc(NV2) if k in (3, 4) else hexc(NV), -.2)
    return t


def cauda_pano(i, m, zz):
    """um dos panos da cauda (na face de cima, v=0 é a ponta de trás). Marinho com dobras; o gelo fica só na borda do
    último e nos veios que sobem dela. `zz` = (z do começo, z do fim), para os veios casarem de um pano ao outro."""
    z0, z1 = zz
    def t(f, u, v, W, H):
        if f not in ("up", "down"): return None
        x = -m + (u + .5) / PPU
        z = z1 - (v + .5) / H * (z1 - z0)
        if i < 3:
            if abs(x) > m - (v / H) * 1.4: return None
        else:
            k = int(x * PPU + 200)
            d = v - (0, 0, 1, 1, 2, 2, 3, 3, 2, 2, 1, 1)[k % 12]   # distância até a borda, em pontas largas
            if d < 0 or abs(x) > m - (v / H) * 1.4: return None
            if d < 5: return hexc(G)
        for xv, sobe, desvio in VEIOS:
            q = (11.0 - z) / (sobe * 7.8)                     # 0 na borda, 1 onde o veio some
            if 0 <= q <= 1 and -.25 <= x - (xv + desvio * q) * (1 - .3 * q) < .25: return hexc(GC if q < .35 else G if q < .7 else GE)
        return dobras(x * 6 / (6 + (z1 - z) * .25))
    return t


def parede(comp, sem=0):
    """lado da cauda: triângulo cheio que cai do quadril até o chão; marinho liso com dobras"""
    def t(f, u, v, W, H):
        if f not in ("east", "west"): return None
        s = (W - u - .5 if f == "east" else u + .5) / PPU      # 0 = junto da saia (chame com c, não com par)
        y = 11.4 - (v + .5) / PPU
        k = int(s * PPU)
        topo = 11.4 - 10.0 * ((s / comp) ** .92) + (0, .9, .2, 1.4, .5, 0, 1.1)[(k // 2 + sem) % 7] * .7 - .3
        if y > topo: return None
        return dobras(s + y * .35)
    return t


def ponta(f, u, v, W, H):
    """ponta de gelo deitada no chão: afina para trás"""
    if f == "up":
        if abs(u - (W - 1) / 2) > .35 + (v / max(1, H - 1)) * (W / 2): return None
        return (hexc(GB), True) if v < 1 else hexc(GC) if u < W / 2 else hexc(G)
    if f in ("east", "west"): return hexc(GE)
    return None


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
            d = [j - i for i, j in zip(q, r)]; n = math.sqrt(sum(x * x for x in d)); m = [(i + j) / 2 for i, j in zip(q, r)]
            h = n / 2 + e * .25; l = e * 1.12
            giro = [-math.degrees(math.asin(d[2] / n)), 0, math.degrees(math.atan2(-d[0], d[1]))]
            c("elmo", "head", (m[0] - l / 2, m[1] - h, m[2] - l / 2), (m[0] + l / 2, m[1] + h, m[2] + l / 2), tinta, giro, m)

    # ---- elmo: aro de gelo, lascas e galhada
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
    for a, b, e, t in (((-4.8, 31.0, -.6), (-6.9, 33.4, -.4), 1.5, tronco), ((-6.9, 33.4, -.4), (-7.6, 36.4, -.2), 1.3, tronco),
                       ((-7.6, 36.4, -.2), (-7.0, 39.0, 0), 1.0, fino), ((-7.0, 39.0, 0), (-5.9, 41.0, .1), .75, pont),
                       ((-7.3, 37.6, -.1), (-9.4, 40.2, .3), .8, pont), ((-7.3, 34.9, -.3), (-10.0, 36.2, -.5), 1.0, fino),
                       ((-10.0, 36.2, -.5), (-10.6, 38.6, -.5), .75, pont), ((-6.2, 32.6, -.5), (-5.2, 36.2, -1.4), .9, pont)):
        galho(a, b, e, t)
    p("elmo", "head", (-10.0, 33.6, -.6), (-9.3, 36.0, -.2), lasca(G, 21, False))      # pingentes

    # ---- peito: colo, busto, corpete em bico, cinto
    c("peito", "body", (-4.3, 20.4, -2.32), (4.3, 24.3, 2.32), colo)
    c("peito", "body", (-4.4, 12.9, -2.6), (4.4, 21.2, 2.6), corpete)
    p("peito", "body", (-4.25, 18.6, -3.6), (-.12, 21.9, -2.45), busto)
    c("peito", "body", (-4.6, 12.3, -2.9), (4.6, 13.4, 2.9), por(liso(AZF), north=desenho(["aaaaaaaa", "bbbbbbbb"], {"a": AZC, "b": AZF})))
    c("peito", "body", (-2.0, 11.2, -3.25), (2.0, 12.5, -2.9), por(liso(AZF), north=desenho(["aaaaaaaa", " abbbba ", "  abba  ", "   aa   "], {"a": GC, "b": AZ2})))
    c("peito", "body", (-.8, 12.1, -3.5), (.8, 13.8, -3.05), brilha(GE, GC))
    # gola de pelo: só nos ombros e atrás do pescoço
    p("peito", "rightArm", (-9.7, 21.8, -3.3), (-4.4, 25.6, 3.3), pelo(5))
    p("peito", "rightArm", (-9.0, 25.4, -2.5), (-5.0, 26.4, 2.5), pelo(6))
    c("peito", "body", (-4.5, 22.0, 2.3), (4.5, 24.9, 4.1), pelo(2))
    # manga e luva coladas ao braço
    p("peito", "rightArm", (-8.35, 11.7, -2.33), (-3.7, 24.3, 2.33), manga)

    # ---- calça: meia, anágua e a saia em A
    p("calca", "rightLeg", (-4.2, .4, -2.3), (.16, 12.3, 2.3), anagua(1))
    c("calca", "body", (-4.7, 11.0, -2.8), (4.7, 12.9, 2.8), anagua(0))
    p("calca", "saia_r", (-4.4, 6.0, -2.95), (-.02, 12.2, 2.9), anagua(2))
    p("calca", "saia_r", (-5.6, .25, -3.25), (-.04, 6.2, 3.2), anagua(4))
    comp = (TOPO - .25) / math.cos(math.radians(6.2))
    for osso, x0, x1 in (("saia_r", -9.2, -.02), ("saia_l", .02, 9.2)):
        c("calca", osso, (x0, TOPO - comp, -3.3), (x1, TOPO, -2.95), pano_a(x0, x1, True), [-6.2, 0, 0], [0, TOPO, -3.3])
        c("calca", osso, (x0, TOPO - comp, 2.95), (x1, TOPO, 3.3), pano_a(x0, x1, False), [7.0, 0, 0], [0, TOPO, 3.3])
    ang = math.degrees(math.atan((L1 - L0) / (TOPO - .25)))
    lc = (TOPO - .25) / math.cos(math.radians(ang)) - .1
    p("calca", "saia_r", (-L0, TOPO - lc, -4.6), (-L0 + .4, TOPO, 4.8), pano_lado(-4.6, 4.8), [0, 0, -ang], [-L0, TOPO, 0])
    # cristais subindo da barra, nos cantos da frente
    p("calca", "saia_r", (-8.0, 1.2, -5.2), (-6.4, 6.6, -4.7), lasca(G, 51), [0, 0, 14], [-7.2, 1.2, -5])
    p("calca", "saia_r", (-8.6, .9, -5.0), (-7.4, 3.8, -4.55), lasca(GC, 52), [0, 0, 32], [-8, 1, -4.8])

    # ---- cauda congelada: quatro panos em diagonal (até z 12) e os lados que os fecham
    for i, ((y1, z0), (y0, z1), m) in enumerate((((11.6, 3.2), (6.4, 5.9), 6.2), ((7.6, 4.9), (3.4, 7.9), 7.6),
                                                 ((4.6, 6.8), (1.5, 9.6), 8.8), ((2.3, 8.6), (.45, 11.0), 9.5))):
        comp = math.hypot(y1 - y0, z1 - z0); r = -math.degrees(math.atan2(y1 - y0, z1 - z0))
        c("calca", "cauda", (-m, y1 - .3, z0), (m, y1, z0 + comp), cauda_pano(i, m, (z0, z1)), [r, 0, 0], [0, y1, z0])
    comp = math.hypot(3.6, 7.6); g = math.degrees(math.atan2(3.6, 7.6))
    c("calca", "cauda", (-5.3, .25, 3.0), (-4.95, 11.4, 3.0 + comp), parede(comp, 1), [0, g, 0], [-5.1, .25, 3.0])
    c("calca", "cauda", (4.95, .25, 3.0), (5.3, 11.4, 3.0 + comp), parede(comp, 1), [0, -g, 0], [5.1, .25, 3.0])
    # pontas de gelo de tamanhos bem diferentes na borda
    for i, (x, ang, z, lg, e) in enumerate(((-7.9, 30, 8.8, 2.6, 1.6), (-6.4, 18, 10.2, 1.2, 1.2), (-4.6, 8, 9.9, 2.1, 2.0), (-1.8, 2, 10.4, 1.0, 1.0),
                                             (.6, -4, 9.8, 2.2, 2.4), (3.3, -10, 10.4, .9, 1.2), (5.6, -16, 9.9, 1.9, 1.8), (7.9, -28, 8.9, 2.9, 1.4))):
        y = .25 + .08 * (i % 2)
        lg = min(lg, (11.9 - z) / math.cos(math.radians(ang)) - .2)
        c("calca", "cauda", (x - e / 2, y, z), (x + e / 2, y + .7, z + lg), ponta, [0, ang, 0], [x, y, z])
    p("calca", "cauda", (-7.6, 1.6, 7.6), (-6.4, 5.6, 8.1), lasca(G, 61), [20, 0, 18], [-7, 1.8, 7.8])
    c("calca", "cauda", (4.6, 1.4, 8.6), (5.6, 3.9, 9.1), lasca(GC, 62), [26, 0, -12], [5.1, 1.6, 8.8])

    # ---- botas
    p("bota", "rightLeg", (-4.3, 1.3, -2.5), (-.35, 6.0, 2.5), anagua(2))
    p("bota", "rightLeg", (-4.45, 5.4, -2.65), (-.25, 6.4, 2.65), pelo(11))
    p("bota", "rightLeg", (-4.4, 0, -3.2), (-.3, 1.5, 2.65), placa(AZF, semente=8))
    p("bota", "rightLeg", (-4.0, .02, -4.4), (-.7, 1.1, -3.1), placa(AZ2, semente=9))
    p("bota", "rightLeg", (-3.0, 1.4, -2.9), (-1.6, 5.0, -2.45), lasca(G, 71, False))
    descola(A)
