"""Coven das três pedras (concept docs/concept/magia_mundo/coven_1_1.webp).

Uma grade só, fatiada em peças de até 32x32x32 (coven_<i>_<j>_<k>).
Desenho em (u, y, v): u = esquerda->direita da concept, v = frente->fundo, (0, 0) = o fogo;
y = G é a camada do chão natural (quem está de pé fica em G+1). No arquivo/jogo: x = C-u, z = C+v.

Gera: peças .mcstructure, coven_layout.json, coven_marcos.json e src/world/coven_dados.ts.
    /usr/bin/python3 art/vilas/coven.py            # exporta e confere
    /usr/bin/python3 art/vilas/coven_previas.py    # folhas em art/vilas/previews
"""
import json, math, random, sys
from functools import lru_cache
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from estr_comum import AIR, ROOT, VIL, Build, checar_peca, finalizar

C = 39                      # célula do centro
W = D = 2 * C + 1
H = 34
G = 2                       # camada do chão
PLANO = 39                  # raio que o jogo deixa plano; todo o desenho cabe nele
ARENA = 15                  # meia largura da arena livre (31x31)
CERCA = 29.0
ENTRADAS = (0, -80, -152, 140)       # graus a partir da frente, horário (para +u)
FOGO = "fendas:luz_fogo_coven"       # o nome começa em luz_: o mod já trata como vazio (mira, projétil, câmera)

CHAO = {"grass_block": 24, "podzol": 30, "coarse_dirt": 24, "moss_block": 12, "dirt_with_roots": 10}
# monólitos: uma pedra só, quase preta; o musgo entra depois, em manchas (veste_musgo)
PRETA, ESCURA, CINZA, MUSGO, MUSGO_ESCURO = "blackstone", "cobbled_deepslate", "deepslate", "moss_block", "green_terracotta"
PEDRA_PE = {"cobbled_deepslate": 45, "blackstone": 55}
ARO = {"deepslate_tiles": 45, "blackstone": 35, "cracked_deepslate_tiles": 20}
BEIRA = {"deepslate_tiles": 55, "blackstone": 25, "cracked_deepslate_tiles": 20}
FUNDO = {"deepslate_tiles": 46, "cobbled_deepslate": 38, "mossy_cobblestone": 16}
ANEL_PEDRA = {"deepslate": 45, "cobbled_deepslate": 30, "tuff": 25}
PANO = ("black_wool", "blue_terracotta", "black_wool", "blue_terracotta", "black_wool")

# (du, dv) do ponto de cada irmã e o monólito dela
MONOLITOS = (("fundo", 1, 23), ("esquerda", -22, 14), ("direita", 22, 5))
IRMAS = ((0, 12), (-12, 8), (12, 3))


def ruido(a, b, s, k=0):
    def h(i, j):
        q = math.sin(i * 127.1 + j * 311.7 + k * 74.7) * 43758.5453
        return q - math.floor(q)
    i, j = math.floor(a / s), math.floor(b / s)
    sm = lambda t: t * t * (3 - 2 * t)
    fx, fy = sm(a / s - i), sm(b / s - j)
    return (h(i, j) * (1 - fx) + h(i + 1, j) * fx) * (1 - fy) + (h(i, j + 1) * (1 - fx) + h(i + 1, j + 1) * fx) * fy


def polar(graus, r):
    a = math.radians(graus)
    return r * math.sin(a), -r * math.cos(a)


def angulo(u, v):
    return math.degrees(math.atan2(u, -v))


def longe_das_entradas(u, v, folga):
    """a célula está fora do corredor (meia largura `folga`, em blocos) de todas as entradas?"""
    for g in ENTRADAS:
        du, dv = polar(g, 1)
        ao = u * du + v * dv
        if ao > 10 and abs(u * dv - v * du) < folga:
            return False
    return True


class Mundo:
    def __init__(self):
        self.g = Build("coven", W, H, D)
        self.r = random.Random(1531)
        self.velas = []
        self.lanternas = []
        self.anel = []
        self.musgo = self.pele = 0

    def x(self, u):
        return C - u

    def ok(self, u, y, v):
        return -C <= u <= C and 0 <= y < H and -C <= v <= C

    def set(self, u, y, v, b, **st):
        u, y, v = int(u), int(y), int(v)
        if not self.ok(u, y, v):
            return
        if isinstance(b, dict):
            b = self.r.choices(list(b), list(b.values()))[0]
        if b.endswith("leaves"):
            st = {"persistent_bit": True, "update_bit": False}
        self.g.set(C - u, y, C + v, b, **st)

    def get(self, u, y, v):
        n = self.g.get(C - u, y, C + v)
        return n[10:] if n and n.startswith("minecraft:") else n

    def vazio(self, u, y, v):
        return self.get(u, y, v) in (None, "air")

    def tira(self, u, y, v):
        self.g.b.pop((C - u, y, C + v), None)

    def box(self, u0, y0, v0, u1, y1, v1, b, **st):
        for u in range(u0, u1 + 1):
            for y in range(y0, y1 + 1):
                for v in range(v0, v1 + 1):
                    self.set(u, y, v, b, **st)


# ====================================================================== chão e poço
def dist_oito(u, v):
    """distância octogonal: o poço é 'redondo' em blocos"""
    a, b = abs(u), abs(v)
    return max(a, b, (a + b) * 0.68)


def na_trilha(u, v):
    for g in ENTRADAS:
        du, dv = polar(g, 1)
        ao = u * du + v * dv
        if ao > 0 and abs(u * dv - v * du + (ruido(u, v, 5, 9) - .5) * 3) < 2.1:
            return True
    return False


def chao(m):
    for u in range(-C, C + 1):
        for v in range(-C, C + 1):
            r = math.hypot(u, v)
            if r > 36.4:
                continue
            m.set(u, 0, v, "dirt")
            m.set(u, 1, v, "dirt")
            k = ruido(u, v, 4.5, 2) * .7 + ruido(u, v, 1.7, 3) * .3
            topo = "grass_block" if k < .34 else "podzol" if k < .52 else "moss_block" if k < .62 else "coarse_dirt" if k < .80 else "dirt_with_roots"
            if na_trilha(u, v) and ruido(u, v, 1.3, 4) < .78:
                topo = {"coarse_dirt": 55, "packed_mud": 25, "dirt_with_roots": 20}
            m.set(u, G, v, topo)


# aberturas largas do anel (graus a partir da frente): as quatro trilhas e a direita
ABERTURAS = ENTRADAS + (65,)


def aberto(u, v):
    g = angulo(u, v)
    return any(abs((g - a + 180) % 360 - 180) < 13 for a in ABERTURAS)


def poco(m):
    m.anel = []
    for u in range(-13, 14):
        for v in range(-13, 14):
            d = dist_oito(u, v)
            if d <= 8.4:                                  # poço: um bloco abaixo, com degrau de meio bloco na beira
                m.set(u, 1, v, FUNDO)
                m.set(u, 0, v, "deepslate")
                if d > 7.2:
                    m.g.slab(C - u, G, C + v, "cobbled_deepslate_slab" if m.r.random() < .7 else "mossy_cobblestone_slab")
                else:
                    m.set(u, G, v, "air")
            elif d <= 9.6:
                m.set(u, G, v, BEIRA)                     # beirada rente ao chão: o degrau para sair
            elif d <= 11.6:
                m.set(u, G, v, ARO)
                # pedras erguidas um bloco, fora da beirada, para se sair com um pulo de qualquer lado
                if d <= 11.0 and not aberto(u, v):
                    k = ruido(u, v, 1.3, 5)
                    if k > .62:
                        m.set(u, G + 1, v, ANEL_PEDRA)
                    elif k > .18:
                        m.set(u, G + 1, v, ANEL_PEDRA if (u + 2 * v) % 3 else "cobbled_deepslate_wall" if d > 10.2 else ANEL_PEDRA)
                    else:
                        m.g.slab(C - u, G + 1, C + v, "cobbled_deepslate_slab")
                    m.anel.append((u, v))
    # estrado: miolo na altura do chão, com um degrau de meio bloco em volta
    for u in range(-5, 6):
        for v in range(-5, 6):
            d = dist_oito(u, v)
            if d <= 3.4:
                m.set(u, G, v, {"deepslate_bricks": 50, "deepslate_tiles": 30, "chiseled_deepslate": 8, "cobbled_deepslate": 20})
            elif d <= 4.5:
                m.g.slab(C - u, G, C + v, "deepslate_brick_slab" if m.r.random() < .5 else "cobbled_deepslate_slab")


# quatro fogueiras separadas sobre o estrado: (u, v, tamanho, fatias de altura na noite comum, fatias no ritual).
# As fatias são blocos empilhados que desenham partes de UMA chama só (tamanhos em addon/scripts/gen_coven.py).
FOGOS = ((0, 2, 3, 2, 3), (-3, 0, 2, 2, 3), (3, -1, 1, 2, 3), (0, -3, 0, 2, 2))


def fogo(m):
    for u, v, tam, n, _ in FOGOS:
        for parte in range(n):
            m.g.b[C - u, G + 1 + parte, C + v] = (FOGO, (("fendas:parte", parte), ("fendas:ritual", False), ("fendas:tam", tam)))


# ====================================================================== monólitos
# caixas (du0, du1, dv0, dv1, altura acima do chão); dv negativo = lado do fogo
FORMAS = {
    # base larga em degraus de 2 a 3, fuste que afina, lascas soltas e uma ponta quebrada
    "fundo": [(-8, 8, 0, 3, 2), (-7, 6, -2, 5, 3), (-6, 5, -1, 4, 6), (-4, 4, -1, 4, 9), (-3, 3, -1, 3, 12),
              (-2, 2, 0, 3, 16), (-2, 1, 0, 2, 20), (-1, 1, 0, 2, 24), (0, 1, 0, 1, 27), (0, 0, 1, 1, 30),
              (-5, -4, 0, 1, 16), (-4, -4, 1, 1, 19), (4, 4, 0, 1, 14), (3, 3, 1, 2, 18),
              (-4, -2, -5, -4, 2), (2, 5, -4, -2, 4), (-6, -5, -3, -1, 4), (2, 3, -2, -1, 7), (-4, -3, -2, -1, 8)],
    "esquerda": [(-6, 6, 0, 3, 2), (-5, 5, -2, 4, 3), (-4, 4, -1, 3, 5), (-3, 3, -1, 3, 8), (-2, 2, -1, 2, 11),
                 (-2, 1, 0, 2, 15), (-1, 1, 0, 1, 18), (-1, 0, 0, 1, 21), (0, 0, 1, 1, 23),
                 (3, 3, 0, 1, 14), (2, 2, 1, 1, 16), (-4, -3, 0, 1, 11), (-4, -4, 1, 1, 13),
                 (-3, 0, -4, -3, 2), (1, 4, -3, -2, 3), (-5, -4, -2, 0, 4)],
    "direita": [(-6, 6, 0, 3, 2), (-5, 4, -2, 4, 3), (-4, 3, -1, 3, 5), (-3, 3, -1, 2, 7), (-2, 2, -1, 2, 9),
                (-1, 2, 0, 1, 12), (-1, 1, 0, 1, 14), (-1, 0, 0, 1, 16), (-1, -1, 1, 1, 17),
                (2, 3, 0, 1, 11), (3, 3, 1, 1, 13), (-3, -3, 0, 1, 10),
                (-1, 3, -4, -3, 2), (-4, -2, -3, -2, 3), (4, 5, -2, 0, 3)],
}


def monolito(m, nome, cu, cv):
    r = m.r
    colunas = {}
    for du0, du1, dv0, dv1, h in FORMAS[nome]:
        for du in range(du0, du1 + 1):
            for dv in range(dv0, dv1 + 1):
                colunas[du, dv] = max(colunas.get((du, dv), 0), h)
    topo = max(colunas.values())
    cheio = set()
    for (du, dv), h in colunas.items():
        if 4 < h < topo and r.random() < .18:
            h -= 1                                          # quinas lascadas
        u, v = cu + du, cv + dv
        for y in range(G + 1, G + 1 + h):
            # uma pedra só: o tom muda em manchas grandes, não bloco a bloco
            k = ruido(u + v * .6, y, 5.5, 31)
            b = PRETA if y - G <= 2 or k < .6 else ESCURA if k < .84 else CINZA
            m.set(u, y, v, b, **({"pillar_axis": "y"} if b == CINZA else {}))
            cheio.add((u, y, v))
        m.set(u, 0, v, "deepslate", pillar_axis="y")
        m.set(u, 1, v, "cobbled_deepslate")
        m.set(u, G, v, PEDRA_PE)
        cima = G + 1 + h
        k = r.random()
        if h > 3 and k < .12:
            m.set(u, cima, v, "blackstone_wall" if k < .06 else "cobbled_deepslate_wall")
        elif h > 3 and k < .22:
            m.g.slab(C - u, cima, C + v, "cobbled_deepslate_slab")
    # entulho ao pé
    for du in range(-10, 11):
        for dv in range(-7, 8):
            u, v = cu + du, cv + dv
            if (du, dv) in colunas or (max(abs(u), abs(v)) <= ARENA) or ruido(u, v, 1.2, 8) < .68:
                continue
            if any((du + a, dv + b) in colunas for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                m.set(u, G + 1, v, PEDRA_PE)
                if r.random() < .35:
                    m.g.slab(C - u, G + 2, C + v, "blackstone_slab")
    veste_musgo(m, cheio)
    return cheio


def veste_musgo(m, cheio):
    """um quarto da superfície em manchas contínuas, mais nos degraus, escorrendo para baixo"""
    viz = ((1, 0, 0), (-1, 0, 0), (0, 0, 1), (0, 0, -1), (0, 1, 0))
    pele = [p for p in cheio if any((p[0] + a, p[1] + b, p[2] + c) not in cheio for a, b, c in viz)]

    def nota(p):
        u, y, v = p
        degrau = any((u, y + k, v) not in cheio for k in (1, 2, 3))     # perto de um topo
        return ruido(u + v * .7, y * .65, 3.8, 21) * .65 + ruido(u, v, 4.5, 22) * .35 + (.14 if degrau else 0)
    pele.sort(key=nota, reverse=True)
    for u, y, v in pele[:int(len(pele) * .27)]:
        m.set(u, y, v, MUSGO if ruido(u + v * .7, y * .65, 2.6, 41) > .66 else MUSGO_ESCURO)
        m.musgo += 1
    m.pele += len(pele)


def nicho(m, cu, cv):
    """o vão na base da pedra do fundo, com o baú lá dentro"""
    for du in (-1, 0):
        for y in range(G + 1, G + 5):
            for dv in range(-9, 1):
                m.set(cu + du, y, cv + dv, "air")
            m.set(cu + du, y, cv + 1, {"deepslate_tiles": 60, "polished_blackstone_bricks": 40})
        m.set(cu + du, G, cv - 1, ARO)
    for du in (-2, 1):
        for y in range(G + 1, G + 5):
            m.set(cu + du, y, cv - 1, "polished_deepslate")
    m.box(cu - 1, G + 5, cv - 1, cu, G + 5, cv - 1, "chiseled_deepslate")
    m.g.set(C - (cu - 1), G + 1, C + cv, "chest", **{"minecraft:cardinal_direction": "north"})
    m.bau = (cu - 1, G + 1, cv)


def velas(m, pedras):
    """velas nos degraus voltados para o fogo, espalhadas em altura"""
    r = m.r
    for (nome, cu, cv), cheio in zip(MONOLITOS, pedras):
        du, dv = -cu / math.hypot(cu, cv), -cv / math.hypot(cu, cv)
        livres = []
        for u in range(cu - 9, cu + 10):
            for v in range(cv - 9, cv + 10):
                for y in range(G + 2, G + 22):
                    if not (m.vazio(u, y, v) and (u, y - 1, v) in cheio and m.get(u, y - 1, v) not in (None, "air")):
                        continue
                    if (u - cu) * du + (v - cv) * dv < -1.5:
                        continue
                    # a vela precisa de um lado aberto para o fogo, senão some dentro da pedra
                    if m.vazio(u + (1 if du > 0 else -1), y, v) or m.vazio(u, y, v + (1 if dv > 0 else -1)):
                        livres.append((u, y, v))
        r.shuffle(livres)
        postas = []
        for p in livres:
            if len(postas) >= 14:
                break
            if all(math.dist(p, q) >= 1.8 for q in postas):
                postas.append(p)
        for u, y, v in postas:
            m.set(u, y, v, "yellow_candle", candles=r.choice((0, 1, 2, 2)), lit=False)
            m.velas.append((u, y, v))


# ====================================================================== cerca, arcos
def cerca(m):
    celulas = []
    for k in range(1440):
        g = k / 4
        u, v = polar(g, CERCA + (ruido(k, 0, 37, 11) - .5) * 2.2)
        p = (round(u), round(v))
        if celulas and p == celulas[-1]:
            continue
        if celulas and abs(p[0] - celulas[-1][0]) + abs(p[1] - celulas[-1][1]) == 2:
            celulas.append((p[0], celulas[-1][1]))        # liga na diagonal
        celulas.append(p)
    vistos = []
    for p in celulas:
        if p not in vistos:
            vistos.append(p)
    for i, (u, v) in enumerate(vistos):
        if not longe_das_entradas(u, v, 4.6):
            continue
        if any(m.get(u, y, v) not in (None, "air") for y in (G + 1, G + 2)):
            continue
        m.set(u, 0, v, "dirt"); m.set(u, 1, v, "dirt"); m.set(u, G, v, "coarse_dirt")
        if i % 4 == 0:
            h = m.r.choice((3, 3, 4))
            m.box(u, G + 1, v, u, G + h, v, "dark_oak_log", pillar_axis="y")
            m.set(u, G + h + 1, v, "dark_oak_fence")
        elif i % 4 == 2:
            m.box(u, G + 1, v, u, G + 3, v, "dark_oak_fence")
        else:
            m.box(u, G + 1, v, u, G + 2, v, "dark_oak_fence")


def liga(m, a, b, bloco="dark_oak_wood"):
    """viga torta de a até b, sempre face a face"""
    p = list(a)
    eixos = {0: "x", 1: "y", 2: "z"}
    m.set(*p, bloco, pillar_axis="y")
    while p != list(b):
        k = max(range(3), key=lambda i: abs(b[i] - p[i]) / (abs(b[i] - a[i]) + 1e-9))
        p[k] += 1 if b[k] > p[k] else -1
        m.set(*p, bloco, pillar_axis=eixos[k])


def arco(m, graus):
    cu, cv = polar(graus, CERCA)
    a = math.radians(graus)
    tu, tv = math.cos(a), math.sin(a)
    nu, nv = math.sin(a), -math.cos(a)
    no = lambda s, y, f=0: (round(cu + tu * s + nu * f), y, round(cv + tv * s + nv * f))
    for lado in (-1, 1):
        for f in (0, 1):
            for s in (5, 6) if f == 0 else (5,):
                u, _, v = no(s * lado, 0, f)
                h = 7 if s == 5 else m.r.choice((2, 3, 4))
                m.box(u, G + 1, v, u, G + h, v, "dark_oak_log", pillar_axis="y")
                m.set(u, 1, v, "dirt"); m.set(u, G, v, "coarse_dirt")
            liga(m, no(5 * lado, G + 7, f), no(4 * lado, G + 9, f))
            liga(m, no(4 * lado, G + 9, f), no(2 * lado, G + 11, f))
            liga(m, no(2 * lado, G + 11, f), no(0, G + 12, f))
        liga(m, no(5 * lado, G + 8), no(6 * lado, G + 10))          # pontas que sobram
        liga(m, no(3 * lado, G + 11), no(3 * lado, G + 13))
        for s, y in ((6, 6), (6, 11), (5, 10), (4, 11), (3, 14), (1, 13), (4, 8), (2, 10)):
            u2, y2, v2 = no(s * lado, G + y)
            encosta = any(not m.vazio(u2 + i, y2 + j, v2 + k) for i, j, k in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)))
            if m.vazio(u2, y2, v2) and encosta:
                m.set(u2, y2, v2, "dark_oak_fence")
    for y in (13, 14):
        m.set(*no(0, G + y), "dark_oak_fence")
    for y in (11, 10):
        m.set(*no(0, G + y), "iron_chain", pillar_axis="y")
    m.set(*no(0, G + 9), "lantern", hanging=True)


# ====================================================================== tendas
ALTURA_PANO = (6, 5, 4, 3, 2, 1)      # duas águas até o chão


def tenda(m, cu, cv, eixo, boca):
    """duas águas de retalhos; `eixo` = direção da cumeeira ('u' ou 'v'); `boca` = sinal do lado aberto"""
    r = m.r
    no = (lambda a, y, b: (cu + b, y, cv + a)) if eixo == "u" else (lambda a, y, b: (cu + a, y, cv + b))
    cor = {}

    def pano(a, b):
        k = ((a + 5) // 3, (b + 3 + (a > 0)) // 2)
        if k not in cor:
            cor[k] = r.choice(PANO)
        return cor[k]
    for b in range(-3, 4):
        for a in range(-5, 6):
            alt = ALTURA_PANO[abs(a)]
            for y in (alt, alt - 1):
                if y > 0:
                    m.set(*no(a, G + y, b), pano(a, b))
        for a in range(-4, 5):
            for y in range(1, ALTURA_PANO[abs(a)] - 1):
                m.set(*no(a, G + y, b), "air")
    for a in range(-4, 5):                                    # empena do fundo e as abas da frente
        for y in range(1, ALTURA_PANO[abs(a)] - 1):
            m.set(*no(a, G + y, -3 * boca), pano(a + 11, -3 * boca))
            if abs(a) >= 3:
                m.set(*no(a, G + y, 3 * boca), pano(a + 11, 3 * boca))
    for b in range(-3, 4):
        m.set(*no(0, G + 7, b), "dark_oak_fence")
    # mastro torto, para fora da boca
    for a, y in ((0, 8), (1, 8), (1, 9), (1, 10), (2, 10), (2, 11)):
        m.set(*no(a, G + y, 3 * boca), "dark_oak_fence")
    for a, y in ((0, 8), (-1, 8), (-1, 9)):
        m.set(*no(a, G + y, -3 * boca), "dark_oak_fence")
    m.set(*no(0, G, -1 * boca), "blue_terracotta")
    m.set(*no(0, G, 0), "blue_terracotta")
    m.set(*no(-2, G + 1, -2 * boca), "cauldron")
    m.set(*no(2, G + 1, -2 * boca), "bone_block", pillar_axis="y")


TENDAS = ((-21, -13, "u", 1), (22, -10, "u", -1), (13, -22, "v", 1))


# ====================================================================== árvores mortas e floresta
def arvore_morta(m, u, v, alt, giro):
    r = m.r
    base = G + 1
    for du, dv, h in ((0, 0, alt), (1, 0, alt // 2), (0, 1, alt // 3), (-1, 0, 2), (0, -1, 1)):
        m.box(u + du, base, v + dv, u + du, base + h - 1, v + dv, "dark_oak_log", pillar_axis="y")
        m.set(u + du, 1, v + dv, "dirt"); m.set(u + du, G, v + dv, "coarse_dirt")
    # o galho maior sempre aponta para a clareira: é dele que pende a lanterna
    d = math.hypot(u, v)
    iu, iv = (-round(u / d), 0) if abs(u) > abs(v) else (0, -round(v / d))
    lados = [(iu, iv), (-iv, iu), (iv, -iu)]
    for k, (h, comp) in enumerate(((.55, 5), (.74, 4), (.9, 3))):
        du, dv = lados[(k + giro) % 3] if k else lados[0]
        p = [u, base + int(alt * h), v]
        for i in range(comp):
            p[0] += du; p[2] += dv
            if not m.ok(*p):
                break
            m.set(*p, "dark_oak_wood", pillar_axis="x" if du else "z")
            if i % 2 and i < comp - 1:
                p[1] += 1
                m.set(*p, "dark_oak_wood", pillar_axis="y")
        tu, ty, tv = p
        for y in (ty + 1, ty + 2):
            m.set(tu, y, tv, "dark_oak_fence")
        m.set(tu + du, ty + 2, tv + dv, "dark_oak_fence")
        if k < 2:
            comp_c = 3 + k + r.choice((0, 1))
            for j in range(1, comp_c):
                m.set(tu, ty - j, tv, "iron_chain", pillar_axis="y")
            if k == 0:
                m.set(tu, ty - comp_c, tv, "lantern", hanging=True)
                m.lanternas.append((tu, ty - comp_c, tv))
    for dy in range(3):
        m.set(u, base + alt + dy, v, "dark_oak_fence")
    if giro % 2:
        m.set(u - iu, base + alt - 2, v - iv, "web")


# (graus, raio, altura)
MORTAS = ((-24, 32, 15), (27, 32, 17), (-58, 31.5, 18), (62, 32, 14), (-103, 32, 17), (84, 32.5, 19),
          (-132, 31.5, 20), (120, 31.5, 18), (-175, 33, 14), (163, 32, 16))


def floresta(m):
    r = random.Random(77)
    postas = []
    for k in range(160):
        g, raio = r.uniform(-180, 180), r.uniform(34.5, 36)
        u, v = (round(c) for c in polar(g, raio))
        if not longe_das_entradas(u, v, 5.5) or any(math.hypot(u - a, v - b) < 5.6 for a, b in postas):
            continue
        postas.append((u, v))
        # de frente a mata é baixa, para a chegada enxergar as pedras
        alt = r.randint(5, 7) if v < -12 else r.randint(7, 11)
        for y in range(G + 1, G + alt):
            if m.vazio(u, y, v):
                m.set(u, y, v, "dark_oak_log", pillar_axis="y")
        for dy, raio_f in ((-3, 2.2), (-2, 3.1), (-1, 3.1), (0, 2.6), (1, 1.6), (2, .8)):
            y = G + alt + dy
            for du in range(-3, 4):
                for dv in range(-3, 4):
                    if math.hypot(du, dv) <= raio_f + r.uniform(-.5, .3) and m.vazio(u + du, y, v + dv) and math.hypot(u + du, v + dv) > 31:
                        m.set(u + du, y, v + dv, "dark_oak_leaves" if r.random() < .8 else "spruce_leaves")


def tralha(m):
    r = m.r
    for u in range(-27, 28):
        for v in range(-27, 28):
            d = math.hypot(u, v)
            if max(abs(u), abs(v)) <= ARENA or d > 27 or m.get(u, G + 1, v) is not None or na_trilha(u, v):
                continue
            if m.get(u, G, v) not in ("grass_block", "podzol", "coarse_dirt", "moss_block", "dirt_with_roots"):
                continue
            if any(abs(u - a) <= 1 and abs(v - b) <= 1 for a, b, _ in GUARDAS):
                continue
            k = r.random()
            if k < .06:
                m.set(u, G + 1, v, "short_dry_grass" if m.get(u, G, v) != "grass_block" else "fern")
            elif k < .066:
                m.set(u, G + 1, v, "brown_mushroom")
            elif k < .070:
                m.set(u, G + 1, v, "cobbled_deepslate")
            elif k < .072:
                m.set(u, G + 1, v, "bone_block", pillar_axis=r.choice(("x", "z")))
            elif k < .0735:
                m.set(u, G + 1, v, "cauldron")


@lru_cache(maxsize=None)
def mundo():
    m = Mundo()
    chao(m)
    poco(m)
    pedras = [monolito(m, *q) for q in MONOLITOS]
    m.pedras = set().union(*pedras)
    nicho(m, MONOLITOS[0][1], MONOLITOS[0][2])
    velas(m, pedras)
    for g in ENTRADAS:
        arco(m, g)
    for t in TENDAS:
        tenda(m, *t)
    cerca(m)
    for i, (g, raio, alt) in enumerate(MORTAS):
        u, v = (round(c) for c in polar(g, raio))
        arvore_morta(m, u, v, alt, i)
    floresta(m)
    tralha(m)
    finalizar(m.g)
    fogo(m)
    return m


# ====================================================================== pontos do jogo
GUARDAS = ((14, -15, "fanatico_adaga"), (-14, -19, "cultista_iniciado"), (-18, 7, "fanatico_adaga"), (-23, 4, "cultista_iniciado"),
           (20, -2, "cultista_iniciado"), (-7, 19, "fanatico_adaga"), (11, 19, "cultista_iniciado"))


def entrada_em(g, raio=CERCA + 2):
    u, v = polar(g, raio)
    return (round(u), G + 1, round(v))


def luz_das_pedras(m):
    """um ponto de luz verde à frente de cada pedra, do lado do fogo, para ela se ler de noite"""
    out = []
    for _, cu, cv in MONOLITOS:
        d = math.hypot(cu, cv)
        for passo, alto in ((7, 6), (6, 14)):
            u, v = round(cu - cu / d * passo), round(cv - cv / d * passo)
            y = G + alto
            while not m.vazio(u, y, v):
                y += 1
            out.append((u, y, v))
    return out


# ====================================================================== peças
PASSO = 32


def pecas_grade():
    g = mundo().g.b
    baldes = {}
    for p in g:
        baldes.setdefault((p[0] // PASSO, p[1] // PASSO, p[2] // PASSO), []).append(p)
    for (i, j, k), cs in sorted(baldes.items()):
        lo = [min(c[a] for c in cs) for a in range(3)]
        hi = [max(c[a] for c in cs) for a in range(3)]
        b = Build(f"coven_{i}_{j}_{k}", *(hi[a] - lo[a] + 1 for a in range(3)))
        for c in cs:
            b.b[tuple(c[a] - lo[a] for a in range(3))] = g[c]
        yield b, lo


@lru_cache(maxsize=None)
def pecas():
    return list(pecas_grade())


TUDO = [(lambda i=i: pecas()[i][0]) for i in range(len(pecas()))]


# ====================================================================== checagens
PASSA = ("air", "candle", "fern", "grass", "mushroom", "web", FOGO)


def passa(n):
    return n is None or n == FOGO or any(k in n for k in PASSA[:-1]) and not n.endswith(("grass_block", "mushroom_block"))


def andar(m, ini):
    """alcance a pé: superfícies em meios blocos; sobe meio sem pular e um bloco pulando"""
    def superficies(u, v):
        out = []
        for y in range(0, H - 3):
            n = m.get(u, y, v)
            if n is None or passa(n) or n.endswith(("_fence", "_wall", "chain", "lantern")):
                continue
            topo = y + .5 if n.endswith("_slab") else y + .87 if n == "chest" else y + 1
            if all(passa(m.get(u, k, v)) for k in (y + 1, y + 2)):
                out.append(topo)
        return out
    cache = {}
    sup = lambda u, v: cache.setdefault((u, v), superficies(u, v))
    visto = {(ini[0], ini[2], float(ini[1]))}
    fila = [(ini[0], ini[2], float(ini[1]))]
    while fila:
        u, v, h = fila.pop()
        for du, dv in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            a, b = u + du, v + dv
            if abs(a) > C or abs(b) > C:
                continue
            for s in sup(a, b):
                if -3 <= s - h <= 1.0 and (a, b, s) not in visto:
                    visto.add((a, b, s))
                    fila.append((a, b, s))
    return visto


def checar(m):
    erros = 0
    g = m.g.b
    cheios = {p for p, (n, _) in g.items() if n not in (AIR, FOGO)}
    visto = {p for p in cheios if p[1] == 0}
    fila = list(visto)
    while fila:
        x, y, z = fila.pop()
        for q in ((x + 1, y, z), (x - 1, y, z), (x, y + 1, z), (x, y - 1, z), (x, y, z + 1), (x, y, z - 1)):
            if q in cheios and q not in visto:
                visto.add(q)
                fila.append(q)
    soltos = sorted((C - x, y, z - C, g[x, y, z][0][10:]) for x, y, z in cheios - visto)
    print("blocos soltos:", len(soltos), soltos[:10])
    erros += len(soltos)
    m.g.soltos, m.g.marcos = cheios - visto, []
    erros += checar_peca(m.g)

    ocup = [(u, y, v, m.get(u, y, v)) for u in range(-ARENA, ARENA + 1) for v in range(-ARENA, ARENA + 1) for y in range(G + 1, G + 7)
            if not (m.get(u, y, v) in (None, "air", FOGO) or y == G + 1 and (u, v) in m.anel)]
    print(f"arena {2 * ARENA + 1}x{2 * ARENA + 1}, ocupados:", len(ocup), ocup[:8])
    erros += len(ocup)
    print("anel do poço:", len(m.anel), "pedras de um bloco | musgo:", f"{m.musgo / m.pele:.0%}", "da superfície das pedras")
    sem_chao = [(u, v) for u in range(-ARENA, ARENA + 1) for v in range(-ARENA, ARENA + 1) if m.vazio(u, G, v) and m.vazio(u, G - 1, v)]
    print("arena sem piso:", len(sem_chao))
    erros += len(sem_chao)
    for u, v in IRMAS:
        if m.vazio(u, G, v) and m.vazio(u, G - 1, v):
            print("ERRO irmã sem piso", u, v)
            erros += 1

    pos = {f"irmã{i}": (u, v) for i, (u, v) in enumerate(IRMAS)}
    pos.update({f"guarda{i}": (u, v) for i, (u, v, _) in enumerate(GUARDAS)})
    pos["centro"] = (0, 0)
    pos["baú"] = (m.bau[0], m.bau[2] - 1)
    for u, v, k in GUARDAS:
        if m.get(u, G + 1, v) not in (None, "air") or m.get(u, G + 2, v) not in (None, "air") or max(abs(u), abs(v)) > 30:
            print("ERRO guarda em lugar ocupado", u, v, m.get(u, G + 1, v))
            erros += 1
    for e in ENTRADAS:
        ini = entrada_em(e, 34)
        alc = {(u, v) for u, v, _ in andar(m, ini)}
        falta = [k for k, q in pos.items() if q not in alc]
        print(f"caminho a pé da entrada {e}°, falhas:", falta)
        erros += len(falta)
    print("velas:", len(m.velas), "| lanternas:", len(m.lanternas), "| fogueiras:", len(FOGOS))
    fora = [p for p in g if math.hypot(C - p[0], p[2] - C) > PLANO]
    print("blocos fora do raio plano:", len(fora))
    erros += len(fora)
    return erros


# ====================================================================== exportação
def rel(u, y, v):
    return {"dx": -u, "dy": y, "dz": v}


def luar():
    """um facho só, inclinado, que desce até o alto da pedra do centro"""
    _, cu, cv = MONOLITOS[0]
    topo = max(c[4] for c in FORMAS["fundo"])
    d = (.36, -.93, 0)                                 # no jogo: x = -u, desce inclinado
    meio = 15
    pe = (-cu, G + topo - 13, cv - 3)
    return {"dx": round(pe[0] - d[0] * meio, 2), "dy": round(pe[1] - d[1] * meio, 2), "dz": pe[2],
            "rx": d[0], "ry": d[1], "rz": d[2], "meio": meio, "larg": 3.2}


def faces(m):
    """onde a luz do fogo bate em cada pedra: [dx, dy, dz, nx, nz], meio bloco à frente da face que olha o fogo"""
    out = []
    for _, cu, cv in MONOLITOS:
        d = math.hypot(cu, cv)
        du, dv = cu / d, cv / d
        perto = d
        for y in range(G + 6, G + 14):
            for lado in (-2, -1, 0, 1, 2):
                for k in range(int(d) - 9, int(d) + 1):
                    u, v = round(du * k - dv * lado), round(dv * k + du * lado)
                    if not m.vazio(u, y, v):
                        perto = min(perto, k)
                        break
        k = perto - .9
        out.append([round(-du * k, 2), G + 7, round(dv * k, 2), round(du, 3), round(-dv, 3)])
    return out


def exportar():
    m = mundo()
    for velho in (ROOT / "addon/BP/structures/fendas").glob("coven_*.mcstructure"):
        velho.unlink()
    lay = []
    for b, (x0, y0, z0) in pecas():
        b.save(ROOT / f"addon/BP/structures/fendas/{b.name}.mcstructure")
        w, _, d = b.size
        e = {"id": b.name, "dx": x0 - C + w // 2, "dz": z0 - C + d // 2, "facing": 0}
        if y0 - G:
            e["dy"] = y0 - G
        lay.append(e)
    layout = {"footprint": PLANO + 1, "ground": [{"block": "minecraft:podzol", "weight": 1}], "paths": [], "buildings": [], "props": lay}
    (VIL / "coven_layout.json").write_text(json.dumps(layout, indent=1) + "\n")
    mk = lambda u, y, v: {**rel(u, y, v), "dy": y - G}
    marcos = {"chests": [mk(*m.bau)], "boss": None, "guards": [mk(u, G + 1, v) for u, v, _ in GUARDAS], "entrance": mk(*entrada_em(0))}
    (VIL / "coven_marcos.json").write_text(json.dumps(marcos, indent=1) + "\n")

    altos = {nome: max(c[4] for c in FORMAS[nome]) for nome, _, _ in MONOLITOS}
    dados = {
        "tamanho": [W, H, D], "na": G, "plano": PLANO, "raio": 32,
        "entrada": rel(*entrada_em(0)),
        "entradas": [rel(*entrada_em(g)) for g in ENTRADAS],
        "centro": rel(0, G + 1, 0),
        # uma por monólito, na ordem: fundo, esquerda, direita
        "irmas": [rel(u, G + 1, v) for u, v in IRMAS],
        "monolitos": [rel(u, G + altos[n], v) for n, u, v in MONOLITOS],
        "bau": rel(*m.bau),
        "guardas": [{**rel(u, G + 1, v), "tipo": k} for u, v, k in GUARDAS],
        "arena": {"x0": -ARENA, "y0": G + 1, "z0": -ARENA, "x1": ARENA, "y1": G + 6, "z1": ARENA},
        "velas": [[-u, y, v] for u, y, v in m.velas],
        "lanternas": [[-u, y, v] for u, y, v in m.lanternas],
        "faces": faces(m),
        # [dx, dy, dz, tamanho, blocos de altura na noite comum, no ritual]
        "fogo": [[-u, G + 1, v, tam, n, r] for u, v, tam, n, r in FOGOS],
        "anel": [[-u, G + 1, v] for u, v in m.anel],
        # facho de luar sobre a pedra do centro: meio da faixa, direção (desce), meio comprimento e meia largura
        "luar": luar(),
        # luz invisível: [dx, dy, dz, cor] com 0 = verde-água (do fogo), 1 = violeta (a névoa)
        "luzes": [[x, G + 6, z, 0] for x, z in ((7, 7), (-7, 7), (7, -7), (-7, -7))]
                 + [[-round(u), G + 7, round(v), 1] for u, v in (polar(g, 19) for g in range(20, 360, 45))]
                 + [[-u, y, v, 0] for u, y, v in luz_das_pedras(m)],
    }
    (ROOT / "addon/src/world/coven_dados.ts").write_text(
        "// GERADO por art/vilas/coven.py: não editar à mão.\n"
        "/** ponto relativo ao centro; dy = camada do desenho (na = a camada do chão natural) */\n"
        "export interface Ponto { dx: number; dy: number; dz: number }\n"
        "export interface Caixa { x0: number; y0: number; z0: number; x1: number; y1: number; z1: number }\n"
        "export const COVEN: { tamanho: number[]; na: number; plano: number; raio: number; entrada: Ponto; entradas: Ponto[]; centro: Ponto; irmas: Ponto[]; monolitos: Ponto[]; bau: Ponto; guardas: (Ponto & { tipo: string })[]; arena: Caixa; velas: number[][]; lanternas: number[][]; faces: number[][]; fogo: number[][]; anel: number[][]; luar: { dx: number; dy: number; dz: number; rx: number; ry: number; rz: number; meio: number; larg: number }; luzes: number[][] } = "
        + json.dumps(dados, separators=(",", ":")) + ";\n")

    erros = checar(m)
    cont = sum(1 for n, _ in m.g.b.values() if n != AIR)
    tam = sum((ROOT / f"addon/BP/structures/fendas/{b.name}.mcstructure").stat().st_size for b, _ in pecas())
    print(f"peças: {len(lay)} ({tam / 1e6:.2f} MB) | blocos: {cont} | ar explícito: {len(m.g.b) - cont}")
    print("RESULTADO:", "OK" if not erros else f"{erros} ERRO(S)")
    return erros


if __name__ == "__main__":
    sys.exit(1 if exportar() else 0)
