"""O círculo druida: a árvore das quatro estações (concept docs/concept/magia_mundo/circulo_druida_2_1.webp).

Uma grade só, fatiada em peças de até 32x32x32 (circulo_druida_<i>_<j>_<k>).
Desenho em (u, y, v): u = esquerda->direita da concept, v = frente->fundo;
y = G é a camada do chão natural, P é o alto do morro (a clareira). No arquivo: x = W-1-u, z = v.

Gera: peças .mcstructure, circulo_druida_layout.json e circulo_druida_marcos.json.
    /usr/bin/python3 art/vilas/circulo_druida.py          # exporta e confere
    /usr/bin/python3 art/vilas/circulo_druida_previas.py  # folhas de revisão
"""
import json, math, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from estr_comum import VIL
import alq_comum as A

NOME = "circulo_druida"
CASINHAS = ((9, 6, "-v"), (37, 9, "-v"), (5, 26, "-u"))
W = D = 49
H = 48
G = 4                       # chão natural; y 0..G-1 é a saia enterrada
P = G + 8                   # alto do morro
C = 24                      # centro da peça
TX, TV = 24, 30             # eixo do tronco
CLAREIRA = (18, 9, 30, 21)  # u0, v0, u1, v1: 13x13 livres para as lições
PEDRA = {"stone_bricks": 24, "mossy_stone_bricks": 30, "cobbled_deepslate": 14, "mossy_cobblestone": 22, "cracked_stone_bricks": 10}
CASCA = ("spruce_wood", "dark_oak_wood", "stripped_spruce_wood", "oak_wood")


class Bosque(A.Grade):
    def __init__(self):
        super().__init__(NOME, W, H, D, 4404)
        self.m = {}
        self.h = {}
        self.caminho = []

    def galho(self, pontos, r0, r1, bloco="dark_oak_wood"):
        """tubo que passa pelos pontos, afinando de r0 a r1; sempre ligado face a face"""
        total = sum(math.dist(a, b) for a, b in zip(pontos, pontos[1:])) or 1
        andou, ant = 0.0, None
        for a, b in zip(pontos, pontos[1:]):
            n = max(1, int(math.dist(a, b) * 3))
            for i in range(n + 1):
                t = i / n
                p = [a[k] + (b[k] - a[k]) * t for k in range(3)]
                r = r0 + (r1 - r0) * (andou + math.dist(a, b) * t) / total
                q = tuple(int(round(v)) for v in p)
                if ant:
                    cur = list(ant)
                    for k in (1, 0, 2):
                        if cur[k] != q[k]:
                            cur[k] = q[k]
                            self.set(*cur, bloco)
                self.set(*q, bloco)
                if r > .6:
                    for x in range(int(p[0] - r) - 1, int(p[0] + r) + 2):
                        for y in range(int(p[1] - r) - 1, int(p[1] + r) + 2):
                            for z in range(int(p[2] - r) - 1, int(p[2] + r) + 2):
                                if (x - p[0]) ** 2 + (y - p[1]) ** 2 + (z - p[2]) ** 2 <= r * r:
                                    self.set(x, y, z, bloco)
                ant = q
            andou += math.dist(a, b)


# ====================================================================== morro
def borda(u, v):
    """quantos blocos para fora da beira do platô (negativo = em cima)"""
    du, dv = u - C, v - C
    d = math.hypot(du, dv)
    if d < 1e-6:
        return -14
    raio = 1 / math.hypot(du / d / 13.6, dv / d / 14.4)
    return d - raio + (A.ruido(u, v, 5.0, 3) - .5) * 4.0 + (A.ruido(u, v, 2.0, 4) - .5) * 1.4


def morro(c):
    h = {}
    for u in range(W):
        for v in range(D):
            e = borda(u, v)
            if e <= 8.0 and math.hypot(u - C, v - C) <= 24.3:
                h[u, v] = P - max(0, min(P - G, math.ceil(e)))
    mudou = True                                  # nunca mais de um bloco de degrau
    while mudou:
        mudou = False
        for (u, v), k in h.items():
            lim = min(h.get((u + a, v + b), G - 0) for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1))) + 1
            if k > max(lim, G):
                h[u, v] = max(lim, G)
                mudou = True
    def patamar(u0, v0, u1, v1, nivel):
        for (u, v), k in h.items():
            d = max(u0 - u, 0, u - u1) + max(v0 - v, 0, v - v1)
            h[u, v] = max(nivel - d, min(nivel + d, k))
    patamar(17, 8, 31, 22, P)
    patamar(29, 23, 36, 35, P)
    c.pads = []
    for u0, v0, frente in CASINHAS:
        u1, v1 = (u0 + 3, v0 + 2) if frente == "-v" else (u0 + 2, v0 + 3)
        nivel = h[(u0 + u1) // 2, (v0 + v1) // 2]
        patamar(u0 - 1, v0 - 1, u1 + 1, v1 + 1, nivel)
        c.pads.append(nivel)
    patamar(17, 8, 31, 22, P)
    c.h = h
    for u in range(W):
        for v in range(D):
            e = borda(u, v)
            for y in range(G):                    # saia: mais larga quanto mais fundo
                if e <= 8.0 + (G - y) * .6 + (A.ruido(u + y * 7, v, 2.5, 8) - .5) * 1.8 and math.hypot(u - C, v - C) <= 24.4:
                    c.set(u, y, v, {"dirt": 55, "coarse_dirt": 15, "cobbled_deepslate": 15, "tuff": 15})
    for (u, v), top in h.items():
        for y in range(G, top):
            c.set(u, y, v, {"dirt": 66, "coarse_dirt": 24, "tuff": 10} if y >= top - 3 else {"dirt": 50, "tuff": 25, "cobbled_deepslate": 25})
        t = A.ruido(u, v, 3.2, 12)
        c.set(u, top, v, "podzol" if t < .2 else "coarse_dirt" if t < .3 else "moss_block" if t > .78 else "grass_block")


def topo(c, u, v):
    return c.h.get((u, v), G)


# ====================================================================== clareira, ruínas, água, neve
def clareira(c):
    for u in range(14, 35):
        for v in range(8, 25):
            if (u, v) not in c.h or c.h[u, v] != P:
                continue
            d = math.hypot((u - 24) / 9.0, (v - 16) / 8.6)
            if d > 1.12 + (A.ruido(u, v, 2.0, 31) - .5) * .3:
                continue
            r = math.hypot(u - 24, v - 15)
            if 5.2 <= r < 6.3:
                b = "mossy_stone_bricks"                       # o anel do círculo
            else:
                b = {"stone_bricks": 18, "mossy_stone_bricks": 16, "cracked_stone_bricks": 10, "moss_block": 22,
                     "mossy_cobblestone": 16, "coarse_dirt": 8}
            c.set(u, P, v, b)
    c.set(24, P, 15, "chiseled_stone_bricks")
    u0, v0, u1, v1 = CLAREIRA
    for u in range(u0, u1 + 1):
        for v in range(v0, v1 + 1):
            for y in range(P + 1, P + 7):
                c.set(u, y, v, "air")


def parede(c, pontos, alturas):
    """muro em ruína: segue os pontos, com a altura quebrada interpolada"""
    for (a, b), ha, hb in zip(zip(pontos, pontos[1:]), alturas, alturas[1:]):
        n = max(abs(b[0] - a[0]), abs(b[1] - a[1]), 1)
        ant = None
        for i in range(n + 1):
            u, v = round(a[0] + (b[0] - a[0]) * i / n), round(a[1] + (b[1] - a[1]) * i / n)
            h = round(ha + (hb - ha) * i / n + (0, 1, -1, 0, 1, -1, 0)[(u * 3 + v * 5) % 7])
            cels = [(u, v)]
            if ant and u != ant[0] and v != ant[1]:
                cels.append((u, ant[1]))
            for x, z in cels:
                if h <= 0:
                    continue
                base = topo(c, x, z)
                for y in range(base + 1, base + h + 1):
                    c.set(x, y, z, PEDRA)
                r = c.r.random()
                if r < .22:
                    c.set(x, base + h + 1, z, "mossy_stone_brick_slab", **{"minecraft:vertical_half": "bottom"})
                elif r < .34:
                    c.set(x, base + h + 1, z, "moss_carpet")
            ant = (u, v)


def ruinas(c):
    # anel quebrado em volta da clareira e do pé do tronco
    parede(c, [(16, 9), (14, 13), (14, 17)], [2, 6, 7])
    parede(c, [(14, 20), (15, 25), (17, 29)], [8, 5, 3])
    parede(c, [(32, 7), (33, 8)], [1, 2])
    parede(c, [(34, 18), (34, 22), (32, 26), (31, 30)], [8, 6, 4, 2])
    parede(c, [(17, 8), (21, 8)], [3, 1])
    parede(c, [(30, 8), (31, 8)], [3, 2])
    for u in (22, 23):
        for y in range(P + 1, P + 4 - (u == 22)):
            c.set(u, y, 8, PEDRA)
    # o arco com porta, à direita, virado para a frente
    for v in (10, 11):
        for u in range(31, 36):
            for y in range(topo(c, u, v) + 1, P + 7):
                c.set(u, y, v, "air" if u in (32, 33, 34) and P < y <= P + 3 else PEDRA)
        c.stair(32, P + 3, v, "mossy_stone_brick_stairs", "-u", cima=True)
        c.stair(34, P + 3, v, "mossy_stone_brick_stairs", "+u", cima=True)
        for u, lado in ((31, "+u"), (35, "-u")):
            c.stair(u, P + 7, v, "stone_brick_stairs", lado)
        c.stair(32, P + 7, v, "stone_brick_stairs", "+u")
        c.set(33, P + 7, v, PEDRA)
        c.set(33, P + 8, v, "mossy_stone_brick_slab", **{"minecraft:vertical_half": "bottom"})
    # arquibancada de degraus baixos na frente
    for u in list(range(17, 23)) + list(range(29, 31)):
        for k, v in enumerate((6, 7)):
            if (u, v) in c.h and c.vazio(u, P + 1, v):
                base = topo(c, u, v)
                for y in range(base + 1, P + k):
                    c.set(u, y, v, PEDRA)
                if c.vazio(u, P + k, v):
                    c.stair(u, P + k, v, "mossy_stone_brick_stairs" if (u + k) % 2 else "stone_brick_stairs", "+v")
    # pedaços caídos
    for u, v in ((13, 10), (35, 10), (15, 31), (35, 24), (12, 18), (32, 32)):
        base = topo(c, u, v)
        c.set(u, base + 1, v, PEDRA)
        c.set(u + 1, topo(c, u + 1, v) + 1, v, "mossy_stone_brick_slab", **{"minecraft:vertical_half": "bottom"})


def verao_inverno(c):
    """o espelho d'água do verão e, logo ao lado, o canteiro de neve do inverno"""
    agua = [(u, v) for u in range(31, 36) for v in range(25, 29) if (u - 33) ** 2 + (v - 26.5) ** 2 <= 5]
    for u, v in agua:
        for a, b in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (-1, 1), (1, -1), (-1, -1)):
            x, z = u + a, v + b
            c.h[x, z] = P
            for y in range(G, P):
                if c.vazio(x, y, z):
                    c.set(x, y, z, "dirt")
            if (x, z) not in agua:
                c.set(x, P, z, PEDRA)
            c.set(x, P + 1, z, "air")
            c.set(x, P + 2, z, "air")
        for x, z in ((u, v), (u + 1, v), (u - 1, v), (u, v + 1), (u, v - 1)):
            for y in range(P + 1, P + 5):
                c.set(x, y, z, "air")
        c.set(u, P - 1, v, {"clay": 50, "mud": 50})
    for u, v in agua:
        c.set(u, P, v, "water")
    c.set(33, P + 1, 26, "waterlily")
    c.m["agua_verao"] = (33, P, 26)
    for u in range(29, 37):
        for v in range(30, 35):
            if math.hypot((u - 32.5) / 3.6, (v - 32) / 2.4) > 1 or (u, v) not in c.h:
                continue
            k = c.h[u, v]
            for y in range(k + 1, k + 4):
                c.set(u, y, v, "air")
            c.set(u, k, v, "snow" if (u + v) % 3 else "packed_ice")
            alt = c.r.choice((0, 0, 0, 1))
            if (u + v) % 3:  # neve fina não se sustenta sobre gelo: o jogo a apaga aos poucos
                c.set(u, k + 1, v, "snow_layer", height=alt, covered_bit=False)
    for u, v, alt in ((34, 32, 2), (31, 33, 1)):
        for y in range(1, alt + 1):
            c.set(u, topo(c, u, v) + y, v, "packed_ice")
    c.m["canteiro_inverno"] = (32, topo(c, 32, 31) + 1, 31)


# ====================================================================== árvore
def raio_tronco(h, ang):
    base = 5.5 if h <= 5 else max(2.6, 5.5 - (h - 5) * 1.0)
    abre = max(0.0, 2 - h) * .9
    nervura = (A.ruido(math.degrees(ang) % 360, h * 9, 26, 41) - .5) * 1.7
    return base + abre + nervura


def tronco(c):
    for h in range(-2, 9):
        y = P + h
        # o tronco inclina de leve para trás conforme sobe
        cu, cv = TX, TV + max(0, h - 6) * .25
        for u in range(TX - 10, TX + 11):
            for v in range(TV - 10, TV + 11):
                d = math.hypot(u - cu, v - cv)
                if d <= raio_tronco(max(h, 0), math.atan2(u - cu, v - cv)):
                    c.set(u, y, v, "dark_oak_wood")


# (ponta, pontos de passagem, raio inicial, raio final) de cada galho-estação
GALHOS = {
    "primavera": ([(22, P + 6, 29), (18, P + 10, 27), (13, P + 13, 26), (8, P + 18, 25)], 2.4, .8),
    "verao": ([(23, P + 7, 31), (20, P + 13, 33), (18, P + 19, 34), (19, P + 25, 33)], 2.4, .8),
    "outono": ([(26, P + 7, 31), (30, P + 13, 32), (33, P + 19, 33), (36, P + 25, 31)], 2.4, .7),
    "inverno": ([(27, P + 5, 29), (32, P + 9, 27), (39, P + 11, 25), (46, P + 13, 23)], 1.9, .3),
}


def galhos(c):
    for nome, (pts, r0, r1) in GALHOS.items():
        c.galho(pts, r0, r1)
    # ramos secundários, que dão o desenho torto
    for pts in ([(14, P + 14, 25), (10, P + 15, 21), (7, P + 17, 20)], [(12, P + 16, 25), (10, P + 20, 28)],
                [(19, P + 18, 34), (14, P + 22, 33)], [(20, P + 21, 34), (25, P + 26, 35)],
                [(31, P + 16, 32), (27, P + 22, 30), (27, P + 25, 30)], [(33, P + 22, 32), (39, P + 24, 30), (41, P + 27, 30)],
                [(33, P + 11, 26), (37, P + 16, 29), (42, P + 18, 30)], [(35, P + 12, 25), (38, P + 10, 20), (41, P + 10, 17)],
                [(39, P + 13, 24), (44, P + 17, 21)]):
        c.galho(pts, .9, .3)


def bola(c, centro, rx, ry, rz, folhas, semente, falha=.0):
    cu, cy, cv = centro
    for u in range(int(cu - rx) - 2, int(cu + rx) + 3):
        for y in range(int(cy - ry) - 2, int(cy + ry) + 3):
            for v in range(int(cv - rz) - 2, int(cv + rz) + 3):
                q = ((u - cu) / rx) ** 2 + ((y - cy) / ry) ** 2 + ((v - cv) / rz) ** 2
                q += (A.ruido(u + y * 3.1, v - y * 1.7, 2.1, semente) - .5) * .9
                if q <= 1 and c.vazio(u, y, v) and c.r.random() >= falha:
                    # manchas de cor, não sorteio bloco a bloco
                    t = A.ruido(u + y * 2.3, v + y * 1.3, 2.6, semente + 1)
                    soma, total = 0, sum(p for _, p in folhas)
                    for b, p in folhas:
                        soma += p / total
                        if t * 1.5 - .25 <= soma:
                            break
                    c.set(u, y, v, b)


def primavera(c):
    f = [("azalea_leaves", 22), ("cherry_leaves", 55), ("azalea_leaves_flowered", 23)]
    for centro, r in (((8, P + 19, 24), (5.6, 4.0, 5)), ((13, P + 18, 23), (3.6, 2.8, 3.4)), ((5, P + 16, 21), (3.4, 2.8, 3.4)),
                      ((9, P + 22, 26), (3.8, 2.4, 3.4)), ((11, P + 14, 21), (2.4, 2.2, 2.4)), ((6, P + 15, 26), (2.6, 2.0, 2.6))):
        bola(c, centro, *r, f, 51)
    c.m["primavera"] = (10, P + 13, 23)


def verao(c):
    f = [("oak_leaves", 60), ("dark_oak_leaves", 25), ("jungle_leaves", 15)]
    # cinco nuvens separadas, cada uma na ponta do seu ramo e em altura própria
    nuvens = (((19, P + 30, 33), (4.0, 2.4, 3.8)),      # a de cima
              ((11, P + 26, 32), (3.6, 2.2, 3.4)),      # esquerda
              ((25, P + 26, 35), (3.2, 2.1, 3.2)),      # direita, atrás
              ((16, P + 21, 32), (3.2, 1.9, 3.0)),      # baixa, na frente
              ((24, P + 22, 29), (2.6, 1.8, 2.4)))      # pequena, junto do tronco
    for centro, r in nuvens:
        cu, cy, cv = centro
        c.galho([(19, P + 20, 34), ((19 + cu) / 2, cy - 2, (34 + cv) / 2), (cu, cy - 1, cv)], .5, .3)
        bola(c, centro, *r, f, 61)
    # cipós: cortinas compridas e separadas penduradas na barriga de cada nuvem
    for (cu, cy, cv), (rx, ry, rz) in nuvens:
        pendem = [(u, v) for u in range(int(cu - rx), int(cu + rx) + 1) for v in range(int(cv - rz), int(cv + rz) + 1)]
        c.r.shuffle(pendem)
        usados = []
        for u, v in pendem:
            if len(usados) >= 5 or any(abs(u - a) + abs(v - b) < 3 for a, b in usados):
                continue
            ys = [y for y in range(int(cy - ry) - 1, int(cy) + 2) if (c.get(u, y, v) or "").endswith("leaves")]
            if not ys:
                continue
            usados.append((u, v))
            for k in range(1, c.r.randint(6, 12)):
                if ys[0] - k <= P + 8 or not c.vazio(u, ys[0] - k, v):
                    break
                c.set(u, ys[0] - k, v, "oak_leaves" if k % 4 else "jungle_leaves")
    c.m["verao"] = (19, P + 17, 30)


def outono(c):
    for centro, r, f, s in (((36, P + 27, 31), (4.0, 3.4, 4), [("orange_poplar_leaves", 70), ("yellow_poplar_leaves", 30)], 71),
                            ((31, P + 27, 30), (3.6, 3.0, 3.6), [("orange_poplar_leaves", 55), ("red_poplar_leaves", 45)], 72),
                            ((33, P + 30, 32), (3.2, 2.6, 3.0), [("yellow_poplar_leaves", 40), ("orange_poplar_leaves", 60)], 73),
                            ((34, P + 22, 32), (2.8, 2.6, 3.0), [("red_poplar_leaves", 65), ("orange_poplar_leaves", 35)], 74),
                            ((29, P + 23, 30), (2.2, 2.0, 2.2), [("red_poplar_leaves", 40), ("orange_poplar_leaves", 60)], 75),
                            ((41, P + 27, 30), (2.2, 1.8, 2.2), [("orange_poplar_leaves", 70), ("yellow_poplar_leaves", 30)], 76),
                            ((39, P + 23, 30), (1.8, 1.4, 2.0), [("orange_poplar_leaves", 1)], 77)):
        bola(c, centro, *r, f, s, .14)
    c.m["outono"] = (31, P + 19, 30)


def inverno(c):
    # prateleiras chatas de pinheiro, separadas, com neve em cima
    pratos = (((33, P + 12, 26), 2.4, 2.2), ((39, P + 14, 23), 3.0, 2.6), ((46, P + 15, 23), 2.2, 2.4), ((42, P + 9, 18), 2.6, 2.2),
              ((44, P + 18, 30), 2.6, 2.4), ((36, P + 19, 27), 2.2, 2.0), ((46, P + 10, 28), 1.8, 2.0), ((38, P + 7, 20), 1.8, 1.6))
    apoios = []
    for (x, y, z), (n, _) in c.g.b.items():
        u, v = W - 1 - x, z
        if n.endswith("_wood") and u >= 28 and y >= P + 5 and v <= 34:
            apoios.append((u, y, v))
    for (cu, cy, cv), rx, rz in pratos:
        perto = min(apoios, key=lambda q: math.dist(q, (cu, cy - 1, cv)))
        c.galho([perto, ((perto[0] + cu) / 2, cy - 1.5, (perto[2] + cv) / 2), (cu, cy - 1, cv), (cu, cy, cv)], .4, .3)
        for u in range(int(cu - rx) - 1, int(cu + rx) + 2):
            for v in range(int(cv - rz) - 1, int(cv + rz) + 2):
                q = ((u - cu) / rx) ** 2 + ((v - cv) / rz) ** 2 + (A.ruido(u, v, 1.6, 81) - .5) * 1.0
                if q <= 1 and c.vazio(u, cy, v):
                    c.set(u, cy, v, "spruce_leaves")
                if .55 < q <= 1.05 and (u + v) % 3 == 0 and c.vazio(u, cy - 1, v) and not c.vazio(u, cy, v):
                    c.set(u, cy - 1, v, "spruce_leaves")
    # neve por cima de tudo que é do inverno
    for u in range(27, W):
        for v in range(12, 36):
            for y in range(P + 24, P + 5, -1):
                n = c.get(u, y, v)
                if n in (None, "air"):
                    continue
                if (n == "spruce_leaves" or n == "dark_oak_wood" and u >= 29) and c.vazio(u, y + 1, v):
                    t = A.ruido(u, v + y, 1.7, 83)
                    if t > .76:
                        c.set(u, y + 1, v, "snow")
                    elif t > .36:
                        c.set(u, y + 1, v, "snow_layer", height=c.r.choice((0, 1, 1, 2)), covered_bit=False)
                break
    c.m["inverno"] = (38, P + 7, 23)


def raizes(c):
    """grossas no pé, descem pelos degraus agarradas ao chão e afinam"""
    for ang, alcance, r0, alto, giro in ((-22, 21, 2.0, 5, -14), (28, 15, 1.6, 3, 16), (-62, 20, 1.9, 4, 12), (-105, 18, 1.7, 4, -10),
                                         (68, 19, 1.8, 4, -12), (112, 17, 1.6, 3, 10), (160, 14, 1.8, 4, 8), (-155, 15, 1.7, 3, -8)):
        def ponto(r, extra=0.0, gi=0.0):
            a = math.radians(ang + gi)
            u, v = TX + math.sin(a) * r, TV - math.cos(a) * r
            u, v = min(W - 3.0, max(2.0, u)), min(D - 3.0, max(2.0, v))
            return (u, topo(c, int(round(u)), int(round(v))) + extra, v)
        inicio = ponto(3.5)
        pts = [(inicio[0], P + alto, inicio[2]), ponto(7, 1.6, giro * .3)]
        n = int((alcance - 8) // 2.5) + 1
        for i in range(1, n + 1):
            r = 7 + (alcance - 7) * i / n
            pts.append(ponto(r, 1.0 if i < n else 0.0, giro * math.sin(i * 1.9)))
        # raízes da frente contornam a clareira
        if abs(ang) < 45:
            lado = -1 if ang < 0 else 1
            pts = [(TX + lado * 3, P + alto, TV - 4), (TX + lado * 7.5, P + 2, 23), (TX + lado * 9.6, P + 1, 17),
                   (TX + lado * 10.4, P + 1, 11), (TX + lado * (10 if lado < 0 else 9), topo(c, TX + lado * 10, 5) + 1, 5),
                   (TX + lado * (13 if lado < 0 else 10), topo(c, TX + lado * 13, 2), 2)]
        c.galho(pts, r0, .35)
    for pts in ([(13.6, 0, 17), (12, 0, 12), (9, 0, 9), (8, 0, 4)], [(34.4, 0, 19), (37, 0, 17), (41, 0, 14), (44, 0, 10)],
                [(15, 0, 10), (17, 0, 5), (19, 0, 2)]):
        c.galho([(u, topo(c, int(u), int(v)) + (1.6 if i == 0 else .7), v) for i, (u, _, v) in enumerate(pts)], 1.2, .3)
    # a clareira continua livre mesmo que uma raiz tenha passado perto
    u0, v0, u1, v1 = CLAREIRA
    for u in range(u0, u1 + 1):
        for v in range(v0, v1 + 1):
            for y in range(P + 1, P + 7):
                c.set(u, y, v, "air")


def oco(c):
    """a sala dentro do tronco e a porta em arco, virada para a clareira"""
    def dentro(u, v):
        return math.hypot(u - TX, v - TV) <= 3.6
    for u in range(TX - 5, TX + 6):
        for v in range(TV - 5, TV + 6):
            if dentro(u, v):
                c.set(u, P, v, {"spruce_planks": 70, "stripped_spruce_log": 30})
                for y in range(P + 1, P + 5):
                    c.set(u, y, v, "air")
                if math.hypot(u - TX, v - TV) <= 2.3:
                    c.set(u, P + 5, v, "air")
    for v in range(22, TV - 2):
        for u in (TX - 1, TX, TX + 1):
            c.set(u, P, v, "mossy_stone_bricks" if v < TV - 5 else "spruce_planks")
            for y in range(P + 1, P + (5 if u == TX else 4)):
                c.set(u, y, v, "air")
    # moldura da porta
    for y in range(P + 1, P + 4):
        for u in (TX - 2, TX + 2):
            c.set(u, y, TV - 6, "stripped_spruce_log", pillar_axis="y")
    c.stair(TX - 1, P + 4, TV - 6, "spruce_stairs", "-u", cima=True)
    c.stair(TX + 1, P + 4, TV - 6, "spruce_stairs", "+u", cima=True)
    c.set(TX, P + 5, TV - 6, "stripped_spruce_log", pillar_axis="x")
    for u, v in ((TX - 2, TV - 7), (TX + 2, TV - 7)):
        c.set(u, P + 1, v, "stripped_spruce_log", pillar_axis="y")
        c.lanterna(u, P + 2, v, False)
    # mobília
    y = P + 1
    for u in (TX - 2, TX - 1):
        c.set(u, y, TV + 3, "bookshelf")
    c.set(TX - 1, y + 1, TV + 3, "candle", candles=2, lit=True)
    c.bau(TX + 1, y, TV + 3, "north", "tronco")
    c.set(TX + 2, y, TV + 2, "barrel", facing_direction=1, open_bit=False)
    c.set(TX + 3, y, TV, "composter")
    c.set(TX - 3, y, TV, "cauldron", cauldron_liquid="water", fill_level=6)
    c.set(TX - 3, y, TV - 1, "brewing_stand")
    c.set(TX + 3, y, TV - 1, "moss_block")
    c.set(TX + 3, y + 1, TV - 1, "flower_pot")
    for u, v, t in ((TX, TV, "lantern"), (TX - 2, TV + 1, "soul_lantern"), (TX + 2, TV - 1, "soul_lantern")):
        topo_ = P + 5
        while c.vazio(u, topo_, v) and topo_ < P + 8:
            topo_ += 1
        for k in range(topo_ - 1, P + 3, -1):
            c.set(u, k, v, "iron_chain", pillar_axis="y")
        c.lanterna(u, P + 3, v, True, t)
    c.set(TX, y, TV, "green_carpet")
    for u, v in ((TX + 1, TV), (TX - 1, TV), (TX, TV + 1), (TX, TV - 1)):
        c.set(u, y, v, "moss_carpet")


def casca(c):
    """veios a prumo em três tons, mais musgo no pé"""
    for (x, y, z), (n, _) in list(c.g.b.items()):
        if n != "minecraft:dark_oak_wood":
            continue
        u, v = W - 1 - x, z
        g = math.degrees(math.atan2(u - TX, v - TV)) % 360
        t = A.ruido(g + y * .8, y, 15, 91) if math.hypot(u - TX, v - TV) < 9 else A.ruido(u + v, y * 2.2, 3.0, 92)
        b = CASCA[1] if t < .32 else CASCA[0] if t < .64 else CASCA[2] if t < .78 else CASCA[3]
        if y <= P + 3 and A.ruido(u * 2, v * 2 + y, 3.5, 93) > .72:
            b = "moss_block" if (u + v + y) % 3 else "muddy_mangrove_roots"
        c.set(u, y, v, b, **({"pillar_axis": "y"} if b.endswith("_wood") else {}))
    # degrauzinhos de escada nas quinas de cima: tiram o ar de caixote dos galhos
    for (x, y, z), (n, _) in list(c.g.b.items()):
        if not n.endswith("_wood"):
            continue
        u, v = W - 1 - x, z
        if y < P + 7 or c.r.random() > .5:
            continue
        for a, b, lado in ((1, 0, "-u"), (-1, 0, "+u"), (0, 1, "-v"), (0, -1, "+v")):
            x2, z2 = u + a, v + b
            if c.vazio(x2, y, z2) and c.vazio(x2, y + 1, z2) and c.vazio(x2, y - 1, z2):
                c.stair(x2, y, z2, "spruce_stairs" if "spruce" in n else "dark_oak_stairs", lado, cima=True)
                break


# ====================================================================== casinhas, caminho, mato
def casinha(c, u0, v0, frente, base):
    """abrigo de 4x3 aberto na frente, telhado de duas águas"""
    lados = ("+u", "-u") if frente == "-v" else ("+v", "-v")
    def pos(a, b):          # a = largura, b = profundidade a partir da frente
        return (u0 + a, v0 + b) if frente == "-v" else (u0 + b, v0 + a)
    for a in range(4):
        for b in range(3):
            u, v = pos(a, b)
            c.set(u, base, v, "spruce_planks" if 0 < a < 3 else "cobbled_deepslate")
            for y in range(base + 1, base + 6):
                c.set(u, y, v, "air")
    for a, b in ((0, 0), (3, 0), (0, 2), (3, 2)):
        u, v = pos(a, b)
        for y in range(base + 1, base + 4):
            c.set(u, y, v, "dark_oak_log", pillar_axis="y")
    for a in (1, 2):
        u, v = pos(a, 2)
        for y in range(base + 1, base + 4):
            c.set(u, y, v, "spruce_planks")
    for a in (0, 3):
        u, v = pos(a, 1)
        c.set(u, base + 1, v, "spruce_planks")
        c.set(u, base + 3, v, "stripped_dark_oak_log", pillar_axis="y")
    for b in range(-1, 4):
        ponta = b in (-1, 3)
        for a, alt, lado in ((-1, 3, lados[0]), (0, 4, lados[0]), (3, 4, lados[1]), (4, 3, lados[1])):
            u, v = pos(a, b)
            c.stair(u, base + alt, v, "dark_oak_stairs" if ponta else "spruce_stairs", lado)
        for a in (1, 2):
            u, v = pos(a, b)
            c.set(u, base + 4, v, "dark_oak_planks")
            c.slab(u, base + 5, v, "dark_oak_slab" if ponta else "spruce_slab")
    u, v = pos(2, 1)
    c.set(u, base + 1, v, "barrel", facing_direction=1, open_bit=False)
    c.set(u, base + 2, v, "candle", candles=3, lit=True)
    u, v = pos(1, 1)
    c.set(u, base + 1, v, "composter")
    u, v = pos(1, 0)
    c.lanterna(u, base + 3, v, True)
    return pos(2, 0)


def casinhas(c):
    c.casas = []
    for (u0, v0, frente), base in zip(CASINHAS, c.pads):
        u, v = casinha(c, u0, v0, frente, base)
        c.casas.append((u, base + 1, v))


def caminho(c):
    pontos = [(30, 3), (32, 4), (29, 7), (26, 8), (24, 9)]
    cels = []
    for (a, b), (d, e) in zip(pontos, pontos[1:]):
        n = max(abs(d - a), abs(e - b), 1)
        for i in range(n + 1):
            u, v = round(a + (d - a) * i / n), round(b + (e - b) * i / n)
            if cels and (u, v) == cels[-1]:
                continue
            if cels and u != cels[-1][0] and v != cels[-1][1]:
                cels.append((cels[-1][0], v))
            cels.append((u, v))
    # o caminho segue o relevo (que nunca salta mais de um) e ganha escada onde muda de nível
    alt = [topo(c, u, v) for u, v in cels]
    c.caminho = list(zip(cels, alt))
    feitos = set()
    for j, i, (u, v) in [(j, i, p) for j in (0, -1, 1) for i, p in enumerate(cels)]:
            pu, pv = cels[i - 1] if i else (u, v - 1)
            perp = (1, 0) if u == pu else (0, 1)
            x, z = u + perp[0] * j, v + perp[1] * j
            if (x, z) in feitos or (x, z) not in c.h:
                continue
            feitos.add((x, z))
            k = c.h[x, z]
            lado = None
            for viz in ([cels[i - 1]] if i else []) + ([cels[i + 1]] if i + 1 < len(cels) else []):
                du, dv = viz[0] - u, viz[1] - v
                if topo(c, x + du, z + dv) == k - 1:        # o lado alto é o oposto ao vizinho baixo
                    lado = "-u" if du > 0 else "+u" if du < 0 else "-v" if dv > 0 else "+v"
                    break
            if lado:
                c.stair(x, k, z, "mud_brick_stairs" if (x + z) % 4 else "mossy_cobblestone_stairs", lado)
            else:
                c.set(x, k, z, {"grass_path": 55, "coarse_dirt": 30, "packed_mud": 15})
            for y in range(k + 1, k + 4):
                c.set(x, y, z, "air")
    c.m["entrada"] = (30, topo(c, 30, 3) + 1, 3)


def lampioes(c):
    """poucos pontos fortes: postes na chegada e sobre a ruína"""
    for u, v in ((20, 8), (31, 8), (16, 23), (32, 23), (27, 4)):
        base = topo(c, u, v)
        y = base + 1
        while not c.vazio(u, y, v) and y < base + 8:
            y += 1
        if c.get(u, y - 1, v) == "moss_carpet":
            y -= 1
        for k in range(y, y + (2 if y == base + 1 else 0)):
            c.set(u, k, v, "dark_oak_fence")
        c.lanterna(u, y + (2 if y == base + 1 else 0), v, False, "soul_lantern" if u > 28 else "lantern")


def mato(c):
    u0, v0, u1, v1 = CLAREIRA
    for _ in range(900):
        u, v = c.r.randrange(W), c.r.randrange(D)
        if (u, v) not in c.h or (u0 <= u <= u1 and v0 <= v <= v1):
            continue
        k = c.h[u, v]
        if c.get(u, k, v) not in ("grass_block", "podzol", "moss_block") or not c.vazio(u, k + 1, v):
            continue
        c.set(u, k + 1, v, c.r.choices(["short_grass", "fern", "azalea", "moss_carpet"], [7, 3, .7, 1.5])[0])
    # moitas escuras na encosta
    for u, v in ((6, 12), (12, 4), (42, 30), (40, 38), (8, 37), (43, 17)):
        if (u, v) not in c.h:
            continue
        k = c.h[u, v]
        bola(c, (u, k + 2, v), 2.3, 1.9, 2.3, [("oak_leaves", 1), ("azalea_leaves", 1)], 95)
        for y in (k + 1, k + 2):
            c.set(u, y, v, "oak_log", pillar_axis="y")
    # pétalas e folhas caídas sob as copas
    for centro, bloco, raio in (((10, 24), "pink_petals", 6), ((31, 34), "leaf_litter", 6)):
        for _ in range(70):
            u, v = centro[0] + c.r.randint(-raio, raio), centro[1] + c.r.randint(-raio, raio)
            if (u, v) in c.h and c.vazio(u, c.h[u, v] + 1, v) and c.get(u, c.h[u, v], v) in ("grass_block", "moss_block", "podzol", "coarse_dirt"):
                c.set(u, c.h[u, v] + 1, v, bloco, growth=c.r.randint(0, 3), **{"minecraft:cardinal_direction": "north"})


# ====================================================================== montagem
def montar():
    c = Bosque()
    morro(c)
    clareira(c)
    tronco(c)
    galhos(c)
    casinhas(c)
    ruinas(c)
    raizes(c)
    verao_inverno(c)
    caminho(c)
    oco(c)
    primavera(c)
    verao(c)
    outono(c)
    inverno(c)
    casca(c)
    lampioes(c)
    mato(c)
    A.abrir_ar(c, lambda u, v: (u, v) in c.h and c.h[u, v] == P, P + 1, P + 3)
    A.ligar(c)
    c.m.update(guardiao=(TX + 3, P + 1, TV - 8), porta=(TX, P + 1, TV - 6), sala=(TX, P + 1, TV - 2),
               licao=(CLAREIRA[0], P + 1, CLAREIRA[1], CLAREIRA[2], P + 5, CLAREIRA[3]), centro=(24, P + 1, 15))
    return c


# ====================================================================== checagens e exportação
def checar(c):
    erros = A.checar_base(c, NOME, G)
    m = c.m
    # fora do morro o chão é o terreno natural (camada G)
    chao = [(u, v) for u in range(W) for v in range(D) if (u, v) not in c.h and c.vazio(u, G, v)]
    for u, v in chao:
        c.set(u, G, v, "grass_block")
    alc = A.alcance(c, m["entrada"])
    for u, v in chao:
        c.tira(u, G, v)
    alvos = {"guardiao": m["guardiao"], "porta": m["porta"], "sala": m["sala"], "centro": m["centro"]}
    for k, (u, y, v) in alvos.items():
        if (u, float(y), v) not in alc:
            print("ERRO sem caminho até", k, (u, y, v), sorted(h for a, h, b in alc if (a, b) == (u, v)))
            erros += 1
    for nome, (u, v) in {"baú": (TX + 1, TV + 2), "água": (33, 24), "neve": (32, 31), **{f"casinha{i}": (p[0], p[2]) for i, p in enumerate(c.casas)}}.items():
        if not any((a, b) == (u, v) for a, _, b in alc):
            print("ERRO sem caminho até", nome, (u, v), c.get(u, topo(c, u, v), v), c.get(u, topo(c, u, v) + 1, v))
            erros += 1
    u0, y0, v0, u1, y1, v1 = m["licao"]
    ocup = [(u, y, v, c.get(u, y, v)) for u in range(u0, u1 + 1) for y in range(y0, y1 + 1) for v in range(v0, v1 + 1)
            if c.get(u, y, v) not in (None, "air") and not c.get(u, y, v).endswith("carpet")]
    piso = [(u, v) for u in range(u0, u1 + 1) for v in range(v0, v1 + 1) if not A.cheio(c.get(u, P, v))]
    print("clareira 13x13: ocupados", len(ocup), ocup[:6], "| sem piso", len(piso))
    erros += len(ocup) + len(piso)
    # caminho sem pulo: onde sobe, é escada
    salto = [(p, k) for (p, k), (q, ka) in zip(c.caminho[1:], c.caminho) if abs(k - ka) > 1 or k != ka and not (c.get(*((p[0], k, p[1]) if k > ka else (q[0], ka, q[1]))) or "").endswith("_stairs")]
    print("caminho:", len(c.caminho), "passos, sobe", c.caminho[-1][1] - c.caminho[0][1], "| degraus sem escada:", len(salto), salto[:5])
    erros += len(salto)
    paredes = [(u, v, k, c.h[u + a, v + b]) for (u, v), k in c.h.items() for a, b in ((1, 0), (0, 1)) if (u + a, v + b) in c.h and abs(k - c.h[u + a, v + b]) > 1]
    print("degraus do morro maiores que 1:", len(paredes), paredes[:6])
    escuros = A.cantos_escuros(c, [(TX - 3, P + 1, TV - 6, TX + 3, P + 4, TV + 3)], minimo=7)
    print("cantos escuros (<7) na sala:", len(escuros), escuros[:8])
    erros += len(escuros)
    solta = [(x, y, z) for (x, y, z), (n, _) in c.g.b.items() if n.endswith("snow_layer") and c.g.b.get((x, y - 1, z), ("air", ()))[0].split(":")[-1] in ("air", "ice", "packed_ice", "blue_ice")]
    print("neve fina sem apoio:", len(solta), solta[:6])
    erros += len(solta)
    folhas = [y for (x, y, z), (n, _) in c.g.b.items() if "leaves" in n or "snow" in n]
    madeira = [y for (x, y, z), (n, _) in c.g.b.items() if n.endswith("_wood")]
    alto = max(folhas + madeira) - P
    print("altura da árvore acima da clareira:", alto)
    if not 26 <= alto <= 34:
        print("ERRO altura")
        erros += 1
    return erros


def exportar():
    c = montar()
    erros = checar(c)
    pecas, lay = A.fatiar(c, NOME, G, C, C)
    rel = lambda p: {"dx": (W - 1 - p[0]) - C, "dy": p[1] - G, "dz": p[2] - C}
    m = c.m
    u0, y0, v0, u1, y1, v1 = m["licao"]
    a, b = rel((u0, y0, v0)), rel((u1, y1, v1))
    marcos = {
        "chests": [rel(c.baus["tronco"])], "boss": None, "guards": [], "entrance": rel(m["entrada"]),
        "guardiao": rel(m["guardiao"]), "porta": rel(m["porta"]), "sala": rel(m["sala"]),
        "licao": {"centro": rel(m["centro"]), "de": {k: min(a[k], b[k]) for k in a}, "ate": {k: max(a[k], b[k]) for k in a}},
        # um ponto sob cada copa: de onde caem as partículas
        "estacoes": {k: rel(m[k]) for k in ("primavera", "verao", "outono", "inverno")},
        "agua_verao": rel(m["agua_verao"]), "canteiro_inverno": rel(m["canteiro_inverno"]),
        "casinhas": [rel(p) for p in c.casas],
        "luzes": [{**rel(p), "cor": cor} for p, cor in (
            (m["primavera"], "rosa"), (m["verao"], "verde"), (m["outono"], "ambar"), (m["inverno"], "gelo"),
            ((TX, P + 2, TV - 3), "ambar"), ((24, P + 1, 15), "verde_agua"))],
    }
    (VIL / f"{NOME}_marcos.json").write_text(json.dumps(marcos, indent=1, ensure_ascii=False) + "\n")
    A.gravar_layout(NOME, lay, 25)
    A.resumo(c, NOME, pecas)
    print("RESULTADO:", "OK" if not erros else f"{erros} ERRO(S)")
    return erros


if __name__ == "__main__":
    sys.exit(1 if exportar() else 0)
