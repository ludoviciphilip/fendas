"""Abadia Alagada (concept docs/concept/magia_mundo/academia_3_1.webp).

Uma grade só, fatiada em peças de até 32x32x32 (abadia_<i>_<j>_<k>).
Desenho em (u, y, v): u = esquerda->direita da concept, v = frente->fundo; y = NA é a camada da água
(que no jogo fica na altura do chão natural). No arquivo/jogo: x = W-1-u, z = v.

Gera: peças .mcstructure, abadia_layout.json, abadia_marcos.json e src/world/abadia_dados.ts.
    /usr/bin/python3 art/vilas/abadia.py            # exporta e confere
    /usr/bin/python3 art/vilas/abadia.py previas    # + folhas em art/vilas/previews
"""
import json, math, random, sys
from functools import lru_cache
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from estr_comum import AIR, ROOT, VIL, Build, andar, checar_peca, finalizar

W, H, D = 100, 56, 100
NA = 2                      # camada de cima da água = chão natural
PISO = 4                    # bloco do piso seco (ponte, nave, claustro); quem está de pé fica em 5
RAIO = 48                   # raio do superelipse do lago + margem
CX, CZ = 49, 50             # célula do centro do sítio (arquivo)
MU, MV = 50, 50             # o mesmo centro no desenho

LADO = {"L": "e", "R": "w", "F": "n", "B": "s"}
CARD = {"L": "east", "R": "west", "F": "north", "B": "south"}

WALL = {"stone_bricks": 46, "tuff_bricks": 26, "cracked_stone_bricks": 14, "mossy_stone_bricks": 6, "andesite": 8}
DARK = {"deepslate_bricks": 60, "cracked_deepslate_bricks": 20, "polished_deepslate": 20}
OLD = {"stone_bricks": 30, "cracked_stone_bricks": 25, "mossy_stone_bricks": 18, "tuff_bricks": 17, "cobblestone": 10}
DECK = {"stone_bricks": 30, "polished_andesite": 25, "cracked_stone_bricks": 20, "andesite": 15, "mossy_stone_bricks": 10}
ROOF = {"black_concrete": 78, "black_wool": 22}     # azul-noite quase preto, quase liso
BED = {"mud": 40, "blackstone": 25, "deepslate": 20, "coarse_dirt": 15}
TRIM = "polished_andesite"


def ruido(a, b, s, k=0):
    def h(i, j):
        q = math.sin(i * 127.1 + j * 311.7 + k * 74.7) * 43758.5453
        return q - math.floor(q)
    i, j = math.floor(a / s), math.floor(b / s)
    sm = lambda t: t * t * (3 - 2 * t)
    fx, fy = sm(a / s - i), sm(b / s - j)
    return (h(i, j) * (1 - fx) + h(i + 1, j) * fx) * (1 - fy) + (h(i, j + 1) * (1 - fx) + h(i + 1, j + 1) * fx) * fy


def superelipse(u, v):
    return (abs((u - MU) / RAIO) ** 3 + abs((v - MV) / RAIO) ** 3) ** (1 / 3)


class Mundo:
    def __init__(self):
        self.g = Build("abadia", W, H, D)
        self.r = random.Random(1526)
        self.marcos = {}
        self.guardas = []

    def x(self, u):
        return W - 1 - u

    def ok(self, u, y, v):
        return 0 <= u < W and 0 <= y < H and 0 <= v < D

    def set(self, u, y, v, b, **st):
        if not self.ok(u, y, v):
            return
        if isinstance(b, dict):
            b = self.r.choices(list(b), list(b.values()))[0]
        if b == "water":
            st = {"liquid_depth": 0}
        self.g.set(self.x(u), y, v, b, **st)

    def get(self, u, y, v):
        n = self.g.get(self.x(u), y, v)
        return n[10:] if n else None

    def vazio(self, u, y, v):
        return self.get(u, y, v) in (None, "air", "water")

    def box(self, u0, y0, v0, u1, y1, v1, b, **st):
        for u in range(u0, u1 + 1):
            for y in range(y0, y1 + 1):
                for v in range(v0, v1 + 1):
                    self.set(u, y, v, b, **st)

    def ar(self, u0, y0, v0, u1, y1, v1):
        self.box(u0, y0, v0, u1, y1, v1, "air")

    def stair(self, u, y, v, b, alto, top=False):
        if self.ok(u, y, v):
            self.g.stair(self.x(u), y, v, b, LADO[alto], top)

    def slab(self, u, y, v, b, top=False):
        if self.ok(u, y, v):
            self.g.slab(self.x(u), y, v, b, top)

    def lantern(self, u, y, v, pend=False, tipo="lantern"):
        self.set(u, y, v, tipo, hanging=pend)

    def pendente(self, u, teto, v, comp, tipo="lantern"):
        for k in range(1, comp):
            self.set(u, teto - k, v, "iron_chain", pillar_axis="y")
        self.lantern(u, teto - comp, v, True, tipo)

    def vela(self, u, y, v, n=2):
        self.set(u, y, v, "candle", candles=n, lit=True)

    def marco(self, nome, u, y, v):
        self.marcos[nome] = (u, y, v)


# ====================================================================== lago, margem, ilhotas
ILHOTAS = ((6, 72, 4), (89, 66, 5), (36, 8, 3.5), (8, 40, 3))


def beira(u, v):
    """raio (superelipse) onde a água acaba, irregular"""
    r = .875 + (ruido(u, v, 11, 1) - .5) * .24 + (ruido(u, v, 4, 2) - .5) * .08
    return max(.77, min(.955, r))


def em_terra(u, v):
    if superelipse(u, v) > beira(u, v):
        return True
    if 45 <= u <= 55 and v <= 9:                      # pé da ponte
        return True
    return any(math.hypot(u - a, v - b) + (ruido(u, v, 3, 3) - .5) * 3 <= r for a, b, r in ILHOTAS)


def lago(m):
    for u in range(W):
        for v in range(D):
            s = superelipse(u, v)
            if s > 1.0:
                continue
            if em_terra(u, v):
                k = ruido(u, v, 5, 7)
                topo = "mud" if k < .36 else "podzol" if k < .58 else "coarse_dirt" if k < .72 else "grass_block"
                m.set(u, 0, v, "dirt")
                m.set(u, 1, v, "dirt")
                m.set(u, NA, v, topo)
                continue
            fundo = ruido(u, v, 7, 4) > .52 and s < beira(u, v) - .1
            m.set(u, 0, v, BED)
            m.set(u, 1, v, "water" if fundo else BED)
            m.set(u, NA, v, "water")


def mato(m):
    r = m.r
    for u in range(W):
        for v in range(D):
            if max(abs(u - TU), abs(v - TV)) == 5:      # rente ao pé da torre: água e pedra limpas
                continue
            topo = m.get(u, NA, v)
            if topo in ("mud", "podzol", "coarse_dirt", "grass_block") and m.get(u, NA + 1, v) is None:
                if 46 <= u <= 54 and v <= 10:
                    continue
                junto = any(m.get(u + a, NA, v + b) == "water" for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)))
                if r.random() < (.45 if junto else .12):
                    b = r.choice(("tall_dry_grass", "tall_dry_grass", "short_dry_grass")) if topo == "coarse_dirt" else r.choice(("fern", "short_grass", "short_dry_grass"))
                    if topo == "mud" and b != "short_dry_grass":
                        b = "short_dry_grass"
                    m.set(u, NA + 1, v, b)
            elif topo == "water" and m.get(u, NA + 1, v) is None and not (CU0 <= u <= CU1 and CV0 <= v <= CV1) and r.random() < (.10 if superelipse(u, v) > .78 else .006):
                m.set(u, NA + 1, v, "waterlily")


def arvore_morta(m, u, v, alt, sx=1):
    y0 = NA + 1
    if m.get(u, NA, v) in ("water", None):
        m.set(u, 0, v, "dirt"); m.set(u, 1, v, "dirt"); m.set(u, NA, v, "coarse_dirt")
    for y in range(alt):
        m.set(u, y0 + y, v, "dark_oak_wood", pillar_axis="y")
    m.set(u + sx, y0 + alt - 1, v, "dark_oak_fence")
    for h, du, dv, n in ((.45, -sx, 0, 3), (.62, sx, 0, 3), (.8, -sx, 0, 2), (.55, 0, -1, 2)):
        y = y0 + int(alt * h)
        a, b = u, v
        for k in range(n):
            a, b = a + du, b + dv
            eixo = "x" if du else "z"
            m.set(a, y, b, "dark_oak_wood", pillar_axis=eixo)
            if k:
                m.set(a, y + 1, b, "dark_oak_fence")
                y += 1


ARVORES = ((5, 58, 10, -1), (8, 82, 12, 1), (13, 71, 9, -1), (94, 70, 11, 1), (89, 66, 8, -1), (90, 85, 12, -1),
           (30, 93, 10, 1), (70, 94, 11, -1), (5, 30, 8, 1), (95, 44, 9, 1), (36, 8, 6, -1), (16, 8, 8, 1),
           (80, 7, 7, -1), (50, 95, 12, 1), (8, 40, 7, -1))


# ====================================================================== ponte
def ponte(m):
    for v in range(12, 45):
        pilar = (v - 12) % 7 in (0, 1)
        for u in range(47, 54):
            if 48 <= u <= 52 or True:
                m.set(u, PISO, v, DECK if 48 <= u <= 52 else WALL)
            if pilar:
                m.box(u, 0, v, u, PISO - 1, v, OLD)
            else:
                m.set(u, 1, v, "water"); m.set(u, NA, v, "water")
        if (v - 12) % 7 == 2:
            for u in range(47, 54):
                m.stair(u, PISO - 1, v, "stone_brick_stairs", "F", True)
        if (v - 12) % 7 == 6:
            for u in range(47, 54):
                m.stair(u, PISO - 1, v, "stone_brick_stairs", "B", True)
        if pilar:
            for u in (46, 54):
                m.box(u, 0, v, u, NA, v, OLD)
                m.stair(u, PISO - 1, v, "stone_brick_stairs", "R" if u == 46 else "L")
        # parapeito gasto: pedras altas de quando em quando, buracos no meio
        for u in (47, 53):
            if u == 53 and 24 <= v <= 26:          # passagem para a capela
                continue
            k = ruido(u, v, 1.3, 11)
            if (v - 12) % 7 == 0:
                m.set(u, PISO + 1, v, "stone_bricks")
                m.slab(u, PISO + 2, v, "stone_brick_slab")
            elif k > .62:
                m.set(u, PISO + 1, v, "stone_brick_wall")
            elif k > .3:
                m.slab(u, PISO + 1, v, "stone_brick_slab" if k > .46 else "mossy_stone_brick_slab")
    # degraus da margem até o tabuleiro
    for u in range(47, 54):
        for v, y in ((10, NA + 1), (11, PISO)):
            m.box(u, 0, v, u, y - 1, v, OLD)
            m.stair(u, y, v, "stone_brick_stairs", "B")
    for u in (46, 54):
        m.box(u, 0, 9, u, PISO, 11, OLD)
        m.lantern(u, PISO + 1, 10)
    for u in range(46, 55):
        for v in range(2, 10):
            if 48 <= u <= 52 or ruido(u, v, 1.5, 12) > .5:
                m.set(u, NA, v, {"cobblestone": 40, "mossy_cobblestone": 25, "stone_bricks": 20, "gravel": 0, "andesite": 15})
    for u, v in ((47, 18), (53, 33), (47, 39)):
        m.set(u, PISO + 1, v, "stone_bricks"); m.lantern(u, PISO + 2, v)
    # descida para a capela
    for v in range(24, 27):
        for u, y in ((54, PISO), (55, PISO - 1), (56, NA)):
            m.box(u, 0, v, u, y - 1, v, OLD)
            m.stair(u, y, v, "stone_brick_stairs", "L")
        for u in range(57, 62):
            m.set(u, 1, v, BED); m.set(u, NA, v, "water")


# ====================================================================== peças góticas
def lanceta(m, eixo, fixo, c, y0, alt, meia=1, fora=None, vidro="light_blue_stained_glass"):
    """janela ogival no plano u=fixo (eixo 'v') ou v=fixo (eixo 'u'); `fora` = plano da moldura saliente"""
    def p(a, y, plano=fixo):
        return (a, y, plano) if eixo == "u" else (plano, y, a)
    topo = y0 + alt
    for a in range(c - meia, c + meia + 1):
        t = topo - abs(a - c)
        for y in range(y0, t + 1):
            m.set(*p(a, y), "iron_bars" if a != c and y == y0 else vidro)
        if meia > 1 and (a - c) % 2 == 0:
            for y in range(y0, t + 1):
                m.set(*p(a, y), "polished_blackstone_wall" if y < t else "polished_blackstone")
    if meia > 1:
        for a in range(c - meia, c + meia + 1):
            m.set(*p(a, y0 + int(alt * .55)), "polished_blackstone")
    elif meia == 1:                              # pinázio: duas luzes estreitas
        for y in range(y0, topo - 1):
            m.set(*p(c, y), "polished_blackstone_wall")
        m.set(*p(c, topo - 1), "polished_blackstone")
    for a in (c - meia - 1, c + meia + 1):
        for y in range(y0, topo - meia + 1):
            m.set(*p(a, y), DARK)
    for k in range(meia + 2):
        for a in {c - meia - 1 + k, c + meia + 1 - k}:
            m.set(*p(a, topo - meia + k), DARK)
    if fora is not None:
        for a in range(c - meia - 1, c + meia + 2):
            m.slab(*p(a, y0 - 1, fora), "stone_brick_slab", True)
        m.set(*p(c, topo + 2, fora), TRIM)
        for a, lado in ((c - 1, "R" if eixo == "u" else "B"), (c + 1, "L" if eixo == "u" else "F")):
            m.stair(*p(a, topo + 1, fora), "polished_andesite_stairs", lado)


def contraforte(m, u, v, du, dv, alt, y0=0):
    """pilar saliente em degraus com pináculo; (du,dv) aponta para fora"""
    for k, h in ((1, alt), (2, int(alt * .55))):
        a, b = u + du * k, v + dv * k
        m.box(a, y0, b, a, h, b, WALL)
        lado = {(1, 0): "L", (-1, 0): "R", (0, 1): "F", (0, -1): "B"}[du, dv]
        m.stair(a, h + 1, b, "stone_brick_stairs", lado)
    m.set(u + du, alt + 2, v + dv, "stone_brick_wall")
    m.set(u + du, alt + 3, v + dv, "stone_brick_wall")
    m.set(u + du, alt + 4, v + dv, "end_rod", facing_direction=1) if False else m.slab(u + du, alt + 4, v + dv, "deepslate_tile_slab")


def pinaculo(m, u, y, v, h=3):
    for k in range(h):
        m.set(u, y + k, v, "stone_brick_wall")
    m.slab(u, y + h, v, "stone_brick_slab")


def telhado(m, eixo, a0, a1, b0, b1, beiral, sobe, empena=(True, True)):
    """duas águas: `a` atravessa (a0..a1, paredes), `b` é a cumeeira. eixo 'v' = cumeeira ao longo de v."""
    p = (lambda a, y, b: (a, y, b)) if eixo == "v" else (lambda a, y, b: (b, y, a))
    la, ld = ("L", "R") if eixo == "v" else ("F", "B")
    meio = (a0 + a1) / 2
    alturas = {a: beiral + int(min(a - (a0 - 1), (a1 + 1) - a) * sobe) for a in range(a0 - 1, a1 + 2)}
    for a, y in alturas.items():
        baixo = alturas.get(a - 1 if a <= meio else a + 1, y - 1)
        alto = ld if a < meio else la
        for b in range(b0, b1 + 1):
            for yy in range(min(baixo, y - 1), y):
                m.set(*p(a, yy, b), ROOF)
            if a == meio:
                m.set(*p(a, y, b), ROOF)
                m.slab(*p(a, y + 1, b), "deepslate_tile_slab")
            elif b in (b0, b1) or (b - b0) % 5 == 0 or a in (a0 - 1, a1 + 1):     # nervuras, beiral e beirada
                m.stair(*p(a, y, b), "deepslate_tile_stairs", alto)
            else:
                m.set(*p(a, y, b), ROOF)
    for i, b in enumerate((b0, b1)):
        if not empena[i]:
            continue
        for a, y in alturas.items():
            for yy in range(beiral, y):
                m.set(*p(a, yy, b), WALL)
            baixo = alturas.get(a - 1 if a <= meio else a + 1, y - 1)
            for yy in range(min(baixo + 1, y), y + 1):
                m.set(*p(a, yy, b), WALL)
            m.stair(*p(a, y + 1, b), "stone_brick_stairs", ld if a < meio else la) if a != meio else m.set(*p(a, y + 1, b), TRIM)
        topo = alturas[int(meio)]
        for k in range(3):
            m.set(*p(int(meio), topo + 2 + k, b), "stone_brick_wall")
        for a in (a0 - 1, a1 + 1):
            pinaculo(m, *p(a, beiral + 2, b), 3)


# ====================================================================== nave
NU0, NU1, NV0, NV1 = 40, 60, 45, 80
NEAVE = 22
ROSA_Y, ROSA_R = 24, 8


def nave(m):
    m.box(NU0, 0, NV0, NU1, PISO - 1, NV1, OLD)
    for u in range(NU0, NU1 + 1):
        for v in range(NV0, NV1 + 1):
            if u in (NU0, NU1) or v in (NV0, NV1):
                m.box(u, PISO, v, u, NEAVE - 1, v, WALL)
                m.set(u, PISO + 1, v, DARK)
                m.set(u, NEAVE - 1, v, TRIM)
    # laterais: lancetas e contrafortes
    for v in (50, 56):
        lanceta(m, "v", NU0, v, 7, 9, 1, NU0 - 1)
    for v in (50, 56, 62, 68, 74):
        lanceta(m, "v", NU1, v, 7, 9, 1, NU1 + 1)
    for v in (47, 53, 59, 65, 71, 77):
        contraforte(m, NU1, v, 1, 0, NEAVE - 2)
        if v < 60:
            contraforte(m, NU0, v, -1, 0, NEAVE - 2)
    for u in (43, 57):
        contraforte(m, u, NV1, 0, 1, NEAVE - 2)
    telhado(m, "v", NU0, NU1, NV0, NV1, NEAVE, 1.45)
    # fundo: três lancetas
    for u, alt in ((45, 10), (50, 15), (55, 10)):
        lanceta(m, "u", NV1, u, 8, alt, 1, NV1 + 1)
    fachada(m)


# um quarto da rosácea (coluna = distância na horizontal, linha = na vertical), espelhado:
# c miolo, P pétala, g vidro baixo entre pétalas, . traçado de pedra
FLOR = ("cc.PPPP.",
        "c..PPP.g",
        "..P...gg",
        "PP.PP.g.",
        "PP.PPP..",
        "PP..PP..",
        "P.gg....",
        ".gg.....")
VIDRO = {"c": ("sea_lantern", "sea_lantern"), "P": ("white_stained_glass", "sea_lantern"),
         "g": ("light_blue_stained_glass", "blue_concrete"), ".": ("polished_blackstone", "polished_blackstone")}


def fundo_rosacea():
    """(u, y, bloco) da camada acesa atrás do vidro"""
    for du in range(-7, 8):
        for dy in range(-7, 8):
            if math.hypot(du, dy) <= ROSA_R - .7:
                yield 50 + du, ROSA_Y + dy, VIDRO[FLOR[abs(dy)][abs(du)]][1]


def fachada(m):
    v = NV0
    # torres de canto da fachada
    for u0 in (NU0 - 1, NU1 - 1):
        for u in range(u0, u0 + 3):
            for z in range(v - 1, v + 2):
                if (u, z) != (u0 + 1, v):
                    m.box(u, 0, z, u, NEAVE + 6, z, WALL)
        for u in (u0, u0 + 2):
            for z in (v - 1, v + 1):
                pinaculo(m, u, NEAVE + 7, z, 3)
        m.box(u0, NEAVE + 6, v - 1, u0 + 2, NEAVE + 6, v + 1, TRIM)
        for k, y in enumerate(range(NEAVE + 7, NEAVE + 12)):
            m.set(u0 + 1, y, v, "stone_bricks" if k < 3 else "stone_brick_wall")
        for y in (8, 14):
            m.set(u0 + 1, y, v - 2, "polished_blackstone_wall")
    # rosácea
    for du in range(-ROSA_R - 1, ROSA_R + 2):
        for dy in range(-ROSA_R - 1, ROSA_R + 2):
            d = math.hypot(du, dy)
            u, y = 50 + du, ROSA_Y + dy
            if d > ROSA_R + 1.3:
                continue
            if d > ROSA_R + .3:
                m.set(u, y, v - 1, DARK)
                m.set(u, y, v, DARK)
                continue
            if d > ROSA_R - .7:
                m.set(u, y, v - 1, TRIM)
                m.set(u, y, v, TRIM)
                continue
            x, z = abs(du), abs(dy)
            bloco, fundo = VIDRO[FLOR[z][x] if x < 8 and z < 8 else "."]
            m.set(u, y, v, bloco)
            m.set(u, y, v + 1, fundo)
    # porta em arco
    topo = {47: 7, 48: 9, 49: 10, 50: 11, 51: 10, 52: 9, 53: 7}
    for u, t in topo.items():
        for y in range(PISO + 1, PISO + 1 + t - 4 + 1):
            m.ar(u, y, v, u, y, v + 1)
    for u, t in topo.items():
        h = PISO + 1 + t - 4 + 1
        m.set(u, h, v - 1, TRIM)
        m.set(u, h, v, DARK)
    for u in (46, 54):
        m.box(u, PISO + 1, v - 1, u, 11, v - 1, DARK)
        pinaculo(m, u, 12, v - 1, 3)
        m.lantern(u, PISO + 4, v - 2, True)
        m.slab(u, PISO + 5, v - 2, "stone_brick_slab")
    # gablete sobre a porta
    for k in range(3):
        for u, lado in ((46 + k, "R"), (54 - k, "L")):
            m.stair(u, 12 + k, v - 1, "stone_brick_stairs", lado)
    m.box(49, 14, v - 1, 51, 14, v - 1, TRIM)
    for u, lado in ((43, None), (57, None)):
        lanceta(m, "u", v, u, 7, 7, 0, v - 1)
    # adro
    for u in range(42, 59):
        for z in range(42, 45):
            if u < 47 or u > 53:
                if z == 42 and (u < 44 or u > 56):
                    continue
                m.box(u, 0, z, u, PISO - 1, z, OLD)
                m.set(u, PISO, z, DECK)
    for u in (43, 44, 56, 57):
        m.stair(u, PISO, 41, "stone_brick_stairs", "B")
        m.box(u, 0, 41, u, PISO - 1, 41, OLD)


def interior(m):
    m.ar(NU0 + 1, PISO + 1, NV0 + 1, NU1 - 1, NEAVE - 1, NV1 - 1)
    # escavar a nave levava junto o fundo aceso das pétalas de baixo
    for u, y, b in fundo_rosacea():
        if y < NEAVE:
            m.set(u, y, NV0 + 1, b)
    for u in range(NU0 + 1, NU1):
        for v in range(NV0 + 1, NV1):
            m.set(u, PISO, v, "polished_andesite" if (u // 2 + v // 2) % 2 else "stone_bricks")
    for v in range(NV0, 74):
        for u in (49, 50, 51):
            if v > NV0 + 1:
                m.set(u, PISO + 1, v, "blue_carpet")
    for v in range(51, 68, 3):
        for u in list(range(43, 48)) + list(range(53, 58)):
            m.stair(u, PISO + 1, v, "dark_oak_stairs", "F")
    # pilares encostados e lustres
    for v in (47, 53, 59, 65, 71, 77):
        for u in (NU0 + 1, NU1 - 1):
            if u == NU0 + 1 and 62 <= v <= 72:
                continue
            m.box(u, PISO + 1, v, u, NEAVE - 2, v, "polished_deepslate_wall")
            m.set(u, NEAVE - 1, v, TRIM)
        m.box(NU0 + 1, NEAVE, v, NU1 - 1, NEAVE, v, "stripped_dark_oak_log", pillar_axis="x")
    for v in (53, 65):
        for u in (46, 54):
            m.pendente(u, NEAVE, v, 7)
    # altar
    for u in range(44, 57):
        for v in range(73, NV1):
            m.set(u, PISO + 1, v, "polished_andesite" if 45 <= u <= 55 else "stone_bricks")
        m.stair(u, PISO + 1, 72, "stone_brick_stairs", "B")
    for u in range(48, 53):
        m.set(u, PISO + 2, 77, "chiseled_stone_bricks")
    for u in (48, 52):
        m.vela(u, PISO + 3, 77, 3)
    m.set(50, PISO + 3, 77, "lectern", **{"minecraft:cardinal_direction": "north"})
    for u in (45, 55):
        for v in (75, 78):
            m.set(u, PISO + 2, v, "polished_blackstone_wall")
            m.vela(u, PISO + 3, v, 3)
    for u, v in ((42, 47), (58, 47), (58, 59), (58, 71), (42, 79), (58, 79), (42, 59)):
        m.set(u, PISO + 1, v, "polished_deepslate")
        m.vela(u, PISO + 2, v, 3)
    m.marco("altar", 50, PISO + 2, 75)


# ====================================================================== claustro (ala esquerda)
def ala(m):
    # corpo comprido
    m.box(21, 0, 60, 40, PISO - 1, 76, OLD)
    m.box(9, 0, 50, 21, PISO - 1, 78, OLD)
    for u in range(21, 40):
        for v in (60, 76):
            m.box(u, PISO, v, u, 16, v, WALL)
            m.set(u, PISO + 1, v, DARK)
            m.set(u, 16, v, TRIM)
    for u in (24, 28, 32, 36):
        lanceta(m, "u", 60, u, 6, 8, 1, 59)
        lanceta(m, "u", 76, u, 6, 8, 1, 77)
    for u in (22, 26, 30, 34, 38):
        contraforte(m, u, 60, 0, -1, 15)
    telhado(m, "u", 60, 76, 22, 39, 17, 1.0, (False, False))
    # pavilhão com a empena para a frente
    for u in range(9, 22):
        for v in range(50, 79):
            if u in (9, 21) or v in (50, 78):
                if u == 21 and 61 <= v <= 75:
                    continue
                m.box(u, PISO, v, u, 17, v, WALL)
                m.set(u, PISO + 1, v, DARK)
    telhado(m, "v", 9, 21, 50, 78, 18, 1.45)
    lanceta(m, "u", 50, 15, 7, 17, 3, 49, "light_blue_stained_glass")
    for v in (55, 62, 69):
        lanceta(m, "v", 9, v, 7, 7, 1, 8)
    for v in (50, 59, 68, 75):
        contraforte(m, 9, v, -1, 0, 16)
    for u in (10, 20):
        contraforte(m, u, 50, 0, -1, 16)
    # mansardas
    for u in (26, 34):
        for y in (19, 20):
            m.set(u, y, 61, "light_blue_stained_glass")
        m.box(u - 1, 19, 61, u - 1, 20, 62, "stripped_dark_oak_log", pillar_axis="y")
        m.box(u + 1, 19, 61, u + 1, 20, 62, "stripped_dark_oak_log", pillar_axis="y")
        for a, lado in ((u - 1, "R"), (u + 1, "L")):
            m.stair(a, 21, 61, "deepslate_tile_stairs", lado)
        m.slab(u, 21, 61, "deepslate_tile_slab", True)


def ala_dentro(m):
    m.ar(10, PISO + 1, 51, 20, 17, 77)
    m.ar(21, PISO + 1, 61, 39, 16, 75)
    m.ar(NU0, PISO + 1, 66, NU0, PISO + 4, 70)
    for v, h in ((66, 4), (70, 4), (67, 5), (69, 5)):
        m.set(NU0, PISO + h, v, DARK) if h == 4 else None
    for u in range(10, NU0 + 1):
        for v in range(51, 78):
            if m.get(u, PISO + 1, v) == "air":
                m.set(u, PISO, v, "dark_oak_planks" if (u + v // 3) % 4 else "spruce_planks")
    for u in range(21, 40):
        m.set(u, PISO + 1, 68, "blue_carpet")
    # estantes, mesas e velas
    for u in list(range(22, 29)) + list(range(33, 39)):
        m.box(u, PISO + 1, 75, u, PISO + 3, 75, "bookshelf")
    for v in range(53, 66):
        m.box(10, PISO + 1, v, 10, PISO + 3, v, "bookshelf")
    for u, v in ((27, 63), (36, 63), (13, 74), (18, 55)):
        m.set(u, PISO + 1, v, "dark_oak_fence")
        m.set(u, PISO + 2, v, "dark_oak_pressure_plate") if False else m.slab(u, PISO + 2, v, "dark_oak_slab")
        m.vela(u, PISO + 3, v, 2) if False else None
    for u, v in ((31, 75), (11, 69), (20, 76), (39, 61)):
        m.set(u, PISO + 1, v, "polished_deepslate")
        m.vela(u, PISO + 2, v, 3)
    m.set(31, PISO + 1, 73, "lectern", **{"minecraft:cardinal_direction": "north"})
    for u, v in ((15, 57), (15, 70), (27, 68), (36, 68)):
        m.pendente(u, 15, v, 5)
        for y in range(15, 34):
            if not m.vazio(u, y, v):
                break
            m.set(u, y, v, "dark_oak_fence")
    m.marco("mestre", 31, PISO + 1, 71)
    m.marco("boneco1", 17, PISO + 1, 65)
    m.marco("boneco2", 17, PISO + 1, 71)
    m.marco("ferido", 35, PISO + 1, 72)


# ====================================================================== torre torta
TU, TV = 23, 19


# tomba inteira ~17 graus: 1 bloco a cada 4 de altura para fora (esquerda) e 1 a cada 6 para a frente
def desvio(y):
    return -int(max(0, y - NA) * .25 + .5)


def recuo(y):
    return -int(max(0, y - NA) * .17 + .5)


def tombo(a, b):
    """quanto a fiada sobe em (a, b): cornijas, vãos e telhado inclinam junto com o fuste"""
    return int(math.floor(a * .24 + b * .16 + .5))


ALTO = 39                                    # cornija de cima


def fora(a, b):
    """lado alto de uma escada virada para o miolo da torre"""
    return ("R" if a < 0 else "L") if abs(a) >= abs(b) else ("B" if b < 0 else "F")


def corpo(h, a, b):
    """o que há na fiada h (já sem o tombo) da posição (a, b) do fuste 9x9; None = nada"""
    k, borda = min(abs(a), abs(b)), max(abs(a), abs(b)) == 4
    if not borda:
        if h in (30, ALTO):
            return "dark_oak_planks"
        return "air" if h < ALTO else None
    if h > ALTO:
        return None
    if h <= 4 and b == -4 and abs(a) <= (1 if h < 4 else 0):      # porta afogada
        return "air"
    for h0 in (8, 18):                                             # janelas geminadas
        if h0 <= h <= h0 + 4 and k == 0 and max(abs(a), abs(b)) == 4 and (h < h0 + 4) or h0 <= h <= h0 + 3 and k <= 1:
            return "air"
    if 31 <= h <= 37 and k <= (2 if h < 36 else 1 if h < 37 else 0):   # campanário aberto
        return "air"
    if abs(a) == 4 and abs(b) == 4:
        return DARK
    return TRIM if h in (30, ALTO) else WALL


def torre(m):
    def em(a, y, b):
        return TU + desvio(y) + a, y, TV + recuo(y) + b

    casca = {}
    for y in range(0, ALTO + 6):
        for a in range(-4, 5):
            for b in range(-4, 5):
                if y <= NA:
                    m.set(*em(a, y, b), OLD)
                    continue
                c = corpo(y - tombo(a, b), a, b)
                if c:
                    m.set(*em(a, y, b), c)
                    if c != "air" and max(abs(a), abs(b)) == 4:
                        casca[a, y, b] = True
    # os degraus do tombo viram escadas: a face fica inclinada, não em patamares
    for a, y, b in casca:
        if y <= NA + 1:
            continue
        for eixo, f in (("u", desvio), ("v", recuo)):
            lado = a if eixo == "u" else b
            if f(y) == f(y - 1) or abs(lado) != 4 or max(abs(a), abs(b)) != 4 or abs(a) == abs(b):
                continue
            if lado < 0:                        # beiço que avança: escada invertida por baixo
                u, v = TU + desvio(y) + a, TV + recuo(y) + b
                if m.vazio(u, y - 1, v):
                    m.stair(u, y - 1, v, "stone_brick_stairs", "R" if eixo == "u" else "B", True)
            else:                               # ressalto que ficou para trás: escada em cima
                u, v = TU + desvio(y - 1) + a, TV + recuo(y - 1) + b
                if m.vazio(u, y, v) and (a, y - 1, b) in casca:
                    m.stair(u, y, v, "stone_brick_stairs", "L" if eixo == "u" else "F")
    # cornijas inclinadas
    for h in (6, 15, 30, ALTO):
        for a in range(-5, 6):
            for b in range(-5, 6):
                if max(abs(a), abs(b)) == 5:
                    y = h + tombo(a, b)
                    m.stair(*em(a, y, b), "polished_andesite_stairs" if h >= 30 else "stone_brick_stairs", fora(a, b), True)
    for a in (-5, 5):                                             # pináculos dos cantos (um já caiu)
        for b in (-5, 5):
            if (a, b) == (5, -5):
                continue
            u, y, v = em(a, ALTO + tombo(a, b), b)
            m.set(u, y + 1, v, "stone_brick_wall")
    # telhado baixo, com um quarto desabado
    for h, r in ((1, 4), (2, 3), (3, 2), (4, 1), (5, 0)):
        for a in range(-r, r + 1):
            for b in range(-r, r + 1):
                if h > 1 and a > 0 and b < 0:
                    continue
                y = ALTO + h + tombo(a, b)
                if max(abs(a), abs(b)) == r and r:
                    m.stair(*em(a, y, b), "deepslate_tile_stairs", fora(a, b))
                else:
                    m.set(*em(a, y, b), "deepslate_tiles")
                if m.vazio(*em(a, y - 1, b)) and h > 1:
                    m.set(*em(a, y - 1, b), "deepslate_tiles")
    for a, b in ((2, -2), (3, -1)):                              # caibros expostos
        y = ALTO + 1 + tombo(a, b)
        m.set(*em(a, y, b), "dark_oak_fence")
    # o sino pende a prumo de uma viga sob o teto
    ys = ALTO - 2
    for a in range(-4, 5):
        m.set(*em(a, ys + 1, 0), "stripped_dark_oak_log", pillar_axis="x")
    u, _, v = em(0, ys + 1, 0)
    for y in (ys, ys - 1, ys - 2):
        m.set(u, y, v, "dark_oak_fence")
    m.set(u, ys - 3, v, "bell", attachment="hanging", direction=0, toggle_bit=False)
    m.sino = (u, ys - 3, v)
    # pedras caídas na água, rasas e soltas umas das outras
    for u, v, h in ((15, 21, 3), (14, 25, 4), (16, 28, 3), (13, 22, 2), (17, 13, 2), (30, 24, 2), (29, 14, 3), (15, 31, 2)):
        m.box(u, 0, v, u, 1, v, OLD)
        if h > 2:
            m.set(u, NA, v, "mossy_stone_bricks")
        else:
            m.slab(u, NA, v, "mossy_stone_brick_slab")


# ====================================================================== capela afundada
CU0, CU1, CV0, CV1 = 62, 86, 14, 42
CM = 74
CIANO = {"prismarine_bricks": 65, "prismarine": 20, "polished_tuff": 15}


def altura_parede(u, v):
    base = 7 + int(8 * max(0, v - CV0) / (CV1 - CV0))
    k = ruido(u * 1.7, v, 2.2, 21)
    return base + int((k - .5) * 7)


def capela(m):
    # leito e água
    for u in range(CU0, CU1 + 1):
        for v in range(CV0, CV1 + 1):
            m.set(u, 0, v, "deepslate")
            m.set(u, 1, v, {"mossy_cobblestone": 25, "cracked_deepslate_bricks": 30, "deepslate_bricks": 25, "mossy_stone_bricks": 20})
            m.set(u, NA, v, "water")
    for u in (65, 71, 77, 83):
        for v in (19, 27, 35):
            m.set(u, 1, v, "sea_lantern")
    # paredes rasgadas
    for u in range(CU0, CU1 + 1):
        for v in range(CV0, CV1 + 1):
            if not (u in (CU0, CU1) or v in (CV0, CV1)):
                continue
            if v == CV0:
                if 70 <= u <= 78:
                    continue
                h = NA + 1 + int(ruido(u, 3, 2, 22) * 4) + (4 if u in (CU0, CU0 + 1, CU1 - 1, CU1) else 0)
            elif v == CV1:
                h = 15
            else:
                h = altura_parede(u, v)
            if u == CU0 and 24 <= v <= 26:
                m.box(u, 6, v, u, max(9, h), v, OLD)
                continue
            m.box(u, 1, v, u, h, v, OLD)
            if u in (CU0, CU1) or v == CV1:            # a base bebe a luz da água
                m.box(u, NA, v, u, min(h, 4), v, {"prismarine_bricks": 40, "tuff_bricks": 35, "dark_prismarine": 25})
    # janelas rasgadas nas laterais, contrafortes e pináculos
    for u, fora, du in ((CU0, CU0 - 1, -1), (CU1, CU1 + 1, 1)):
        for v in (19, 31, 36):
            for y in range(4, 10):
                for b in range(v - 1, v + 2):
                    if y - 4 <= 5 - abs(b - v):
                        m.set(u, y, b, "air")
            m.set(u, 4, v, "iron_bars")
        for v in (16, 22, 28, 34, 40):
            if u == CU0 and 23 <= v <= 27:
                continue
            h = altura_parede(u, v) - 1
            m.box(u + du, 0, v, u + du, h, v, OLD)
            m.stair(u + du, h + 1, v, "stone_brick_stairs", "R" if du < 0 else "L")
    for u in (CU0, CU1):
        h = altura_parede(u, CV0) + 2
        m.box(u, 1, CV0, u, h, CV0, DARK)
        pinaculo(m, u, h + 1, CV0, 3)
    # empena do fundo com telhado quebrado
    alturas = {u: 15 + int((13 - abs(u - CM)) * .75) for u in range(CU0 - 1, CU1 + 2)}
    for u, y in alturas.items():
        m.box(u, 15, CV1, u, y - 1, CV1, OLD)
        m.stair(u, y, CV1, "stone_brick_stairs", "L" if u < CM else "R") if u != CM else m.set(u, y, CV1, TRIM)
    for k in range(3):
        m.set(CM, alturas[CM] + 1 + k, CV1, "stone_brick_wall")
    m.ar(73, 17, CV1, 75, 20, CV1)
    m.set(CM, 21, CV1, "air")
    for u, y in alturas.items():
        dentro = alturas.get(u - 1 if u <= CM else u + 1, y - 1)
        lado = "L" if u < CM else "R"
        for v in range(36, CV1):
            corte = 36 + int(ruido(u, 9, 2.5, 23) * 5) - (3 if abs(u - CM) > 9 else 0)
            if v < corte:
                if v == corte - 1 and u % 3 == 0:
                    m.set(u, y, v, "dark_oak_fence")
                continue
            for yy in range(min(dentro + 1, y), y):
                m.set(u, yy, v, "dark_oak_planks")
            if v == corte or u in (CU0 - 1, CU1 + 1):
                m.stair(u, y, v, "dark_oak_stairs", lado) if u != CM else m.set(u, y, v, "dark_oak_planks")
            elif u == CM:
                m.set(u, y, v, ROOF)
            else:
                m.set(u, y, v, ROOF)
    # tesouras de madeira que sobraram
    for v in (30,):
        for u, y in alturas.items():
            if v == 24 and u > CM - 2:
                continue
            a = alturas.get(u - 1 if u <= CM else u + 1, y - 1)
            for yy in range(min(a, y), y + 1):
                m.set(u, yy, v, "stripped_dark_oak_log", pillar_axis="y")
        h = altura_parede(CU0, v)
        m.box(CU0, h, v, CU0, 17, v, OLD)
        if v == 30:
            m.box(CU1, altura_parede(CU1, v), v, CU1, 17, v, OLD)
            m.box(CU0 + 1, 15, v, CU1 - 1, 15, v, "stripped_dark_oak_log", pillar_axis="x")
    # meias-colunas encostadas (fora da área 21x21 de luta)
    for u in (CU0 + 1, CU1 - 1):
        for v in (17, 23, 31, 37):
            h = 11 if v > 20 else 6
            m.box(u, 1, v, u, h, v, CIANO)
            m.set(u, 2, v, "dark_prismarine")
            m.stair(u, h + 1, v, "prismarine_bricks_stairs", "L" if u < CM else "R")
            m.lantern(u, 4, v + 1, False, "soul_lantern") if False else None
    for u, du in ((CU0 + 1, 0), (CU1 - 1, 0)):
        for v in (20, 28, 34):
            m.set(u, 1, v, "tuff_bricks")
            m.set(u, 2, v, "tuff_brick_wall")
            m.set(u, 3, v, "tuff_brick_wall")
            m.lantern(u, 4, v, False, "soul_lantern")
    # arcos das laterais e vigas tombadas, tudo acima da área de luta
    for u in (CU0 + 1, CU1 - 1):
        for v0, v1 in ((17, 23), (23, 31), (31, 37)):
            meio, meia = (v0 + v1) / 2, (v1 - v0) / 2
            for v in range(v0, v1 + 1):
                y = 11 + int(round((1 - abs(v - meio) / meia) * 3))
                if v0 == 23 and u == CU0 + 1 and v > 26:          # um arco partido
                    continue
                m.box(u, y, v, u, y + 1, v, CIANO)
            for v in (v0, v1):
                m.box(u, 8, v, u, 11, v, CIANO)
    for v, u, du, n in ((21, CU0 + 1, 1, 8), (34, CU1 - 1, -1, 7), (28, CU1 - 1, -1, 4)):
        parede = u - du
        y = 16
        m.box(parede, altura_parede(parede, v), v, parede, y, v, OLD)
        for k in range(n):
            m.set(u + du * k, y, v, "stripped_dark_oak_log", pillar_axis="x")
            if k % 2 and y > 11:
                y -= 1
                m.set(u + du * k, y, v, "stripped_dark_oak_log", pillar_axis="x")
    # arcada do fundo (atrás da área de luta)
    for u in (63, 68, 80, 85):
        m.box(u, 1, 39, u, 11, 39, CIANO)
        m.set(u, 2, 39, "dark_prismarine")
    for u0, u1 in ((63, 68), (68, 80), (80, 85)):
        meio, meia = (u0 + u1) / 2, (u1 - u0) / 2
        for u in range(u0, u1 + 1):
            t = 1 - abs(u - meio) / meia
            y = 11 + int(round(t * min(4, meia)))
            m.box(u, y, 39, u, y + 1, 39, CIANO)
    for u in (65, 71, 77, 83):
        teto = next(y for y in range(8, 20) if not m.vazio(u, y, 39))
        m.pendente(u, teto, 39, max(1, teto - 7), "soul_lantern")
    # estrado e baú
    for u in range(70, 79):
        m.box(u, 1, 40, u, NA, 41, "polished_tuff")
        m.stair(u, NA, 39, "polished_tuff_stairs", "B") if u not in (68, 80) else None
        m.box(u, 1, 39, u, 1, 39, "polished_tuff")
        m.set(u, 3, 41, "tuff_bricks")
    m.set(CM, 4, 41, "chest", **{"minecraft:cardinal_direction": "north"})
    m.marco("bau", CM, 4, 41)
    for u in (72, 76):
        m.lantern(u, 4, 41, False, "soul_lantern")
    # vigas caídas e entulho fora da área de luta
    for u0, v0, dv, n, y0 in ((65, 15, 0, 5, 2), (80, 16, 0, 4, 2), (64, 38, 0, 4, 2), (81, 38, 0, 3, 2)):
        for k in range(n):
            u = u0 + k
            if m.vazio(u, y0 + k // 2, v0):
                m.set(u, y0 + k // 2, v0, "stripped_dark_oak_log", pillar_axis="x")
                if k % 2 == 0 and k:
                    m.set(u, y0 + k // 2 - 1, v0, "stripped_dark_oak_log", pillar_axis="x")
    for u, v, h in ((66, 13, 2), (68, 13, 3), (80, 13, 2), (83, 15, 3), (64, 15, 2), (84, 41, 3), (64, 41, 2)):
        m.box(u, 1, v, u, h, v, OLD)
        m.slab(u, h + 1, v, "mossy_stone_brick_slab")
    for u, v in ((66, 13), (80, 13), (84, 41), (64, 41)):
        m.lantern(u, (3 if u < 84 and v == 13 else 4 if u == 84 else 3) + 1, v, False, "soul_lantern") if False else None
    for u, v, h in ((69, 13, 3), (79, 13, 3), (63, 16, 3), (85, 27, 3)):
        m.box(u, 1, v, u, h - 1, v, "tuff_bricks")
        m.lantern(u, h, v, False, "soul_lantern")
    m.marco("chefe", CM, NA, 27)
    for u, v, k in ((68, 22, "morto_ruina"), (80, 22, "morto_ruina"), (74, 31, "cultista_iniciado"),
                    (67, 34, "cultista_iniciado"), (81, 34, "fanatico_adaga"), (74, 20, "morto_ruina")):
        m.guardas.append((u, NA, v, k))


# ====================================================================== luz
OPACO_NAO = ("air", "water", "glass", "fence", "wall", "slab", "stairs", "lantern", "chain", "carpet", "candle", "trapdoor", "fern",
             "grass", "lily", "chest", "lectern", "bars", "bell")
EMITE = {"lantern": 15, "sea_lantern": 15, "soul_lantern": 10}
PLANTAS = ("short_grass", "fern", "dry_grass", "waterlily")


def emissor(n, st):
    if n.endswith("candle"):
        return 3 * (dict(st).get("candles", 0) + 1) if dict(st).get("lit") else 0
    return EMITE.get(n, 0)


def opaco(n):
    return n == "grass_block" or n == "sea_lantern" or not any(k in n for k in OPACO_NAO)


def espalha(luz, solido, fontes):
    fila = [[] for _ in range(16)]
    for p, l in fontes:
        if l > luz.get(p, 0):
            luz[p] = l
            fila[l].append(p)
    for l in range(15, 1, -1):
        for x, y, z in fila[l]:
            if luz[x, y, z] != l:
                continue
            for q in ((x + 1, y, z), (x - 1, y, z), (x, y + 1, z), (x, y - 1, z), (x, y, z + 1), (x, y, z - 1)):
                if q not in solido and luz.get(q, 0) < l - 1 and 0 <= q[0] < W and 0 <= q[1] < H and 0 <= q[2] < D:
                    luz[q] = l - 1
                    fila[l - 1].append(q)


def seco(g):
    """o desenho sem água nem plantas, para andar (a água se atravessa a pé)"""
    return {p: c for p, c in g.items() if not any(a in c[0] for a in ("water", "short_grass", "fern", "dry_grass", "lily", "candle"))}


def zona(u, y, v):
    """'paz' (nave, claustro, adro e ponte), 'capela' ou fora"""
    if CU0 <= u <= CU1 and CV0 <= v <= CV1:
        return "capela"
    if y < PISO + 1:
        return None
    if NU0 < u < NU1 and NV0 - 4 <= v < NV1 and y <= NEAVE:
        return "paz"
    if 9 < u <= NU0 and 50 < v < 78 and y <= 17:
        return "paz"
    if 47 <= u <= 53 and 10 <= v <= NV0:
        return "paz"
    return None


def iluminar(m, alc):
    g = m.g.b
    solido = {p for p, (n, _) in g.items() if opaco(n[10:])}
    luz = {}
    espalha(luz, solido, [(p, emissor(n[10:], st)) for p, (n, st) in g.items() if emissor(n[10:], st)])
    alvos = sorted((x, math.ceil(h - 1e-6), z) for x, h, z in alc)
    alvos = [p for p in alvos if zona(W - 1 - p[0], p[1], p[2]) == "paz"]
    extras = []
    for x, y, z in alvos:
        if luz.get((x, y, z), 0) >= 8:
            continue
        for q in ((x, y + 3, z), (x, y + 2, z), (x, y + 1, z)):
            if g.get(q, (AIR,))[0] == AIR and all(g.get((x, k, z), (AIR,))[0] == AIR or "carpet" in g[x, k, z][0] for k in range(y + 1, q[1])):
                extras.append((q, 2 if W - 1 - x in range(47, 54) and z < NV0 else 0))
                espalha(luz, solido, [(q, 15)])
                break
    fracos = [p for p in alvos if luz.get(p, 0) < 8]
    return extras, fracos, len(alvos)


# luz colorida posta pelo script: rosácea (fria) e capela (ciano)
def luz_colorida(m):
    out = []
    for u, y, v in [(50, ROSA_Y, NV0 - 2), (45, ROSA_Y, NV0 - 2), (55, ROSA_Y, NV0 - 2), (50, ROSA_Y + 6, NV0 - 2), (50, ROSA_Y - 6, NV0 - 3),
                    (50, 14, NV1 - 3)]:
        out.append((u, y, v, 2))
    for u in (66, 74, 82):
        for v in (20, 30, 37):
            out.append((u, 6 if v != 37 else 8, v, 1))
    for u in (68, 80):
        out.append((u, 9, 41, 1))
    return [(u, y, v, c) for u, y, v, c in out if m.get(u, y, v) in (None, "air")]


# ====================================================================== iluminação (partículas do script)
# Em coordenadas contínuas do desenho (u, y, v): a célula u ocupa [u, u+1). A rosácea está no plano v = 45.
# feixe: (de, até, meia-largura, alfa de noite); descem inclinados da rosácea para o chão da nave
FEIXES = (((50.5, 27.0, 47.2), (50.5, 6.2, 67.0), 2.3, .34),
          ((48.0, 25.5, 47.2), (46.2, 6.2, 60.5), 1.5, .27),
          ((53.0, 25.5, 47.2), (54.8, 6.2, 60.5), 1.5, .27))
# reflexo da flor no chão: (centro, meia-largura em u, meio-comprimento em v, alfa); esticado pela inclinação
REFLEXOS = (((50.5, PISO + 1.09, 61.5), 3.6, 7.0, .40),          # nave (rente, acima da passadeira)
            ((50.5, PISO + 1.06, 30.0), 2.45, 6.8, .30))         # tabuleiro da ponte
SINO_RAIO, SINO_ALFA = 3.8, .66                    # no próprio sino: aparece pelos vãos do campanário
# halo fraco um pouco à frente da torre, do lado de quem olha, só de longe: é o que faz achá-la no escuro
HALO_RAIO, HALO_ALFA, HALO_FRENTE, HALO_DE = 6.5, .30, 6.0, 28
LIVRE_DA_LUZ = (None, "air", "blue_carpet")


def cont(u, y, v):
    """ponto contínuo do desenho -> relativo à base do jogo (espelhado em x)"""
    return [round(W - u - CX, 3), round(y, 3), round(v - CZ, 3)]


def dados_da_luz():
    feixes = []
    for de, ate, larg, alfa in FEIXES:
        a, b = cont(*de), cont(*ate)
        d = [b[i] - a[i] for i in range(3)]
        comp = math.sqrt(sum(k * k for k in d))
        feixes.append({"x": round((a[0] + b[0]) / 2, 3), "y": round((a[1] + b[1]) / 2, 3), "z": round((a[2] + b[2]) / 2, 3),
                       "dx": round(d[0] / comp, 4), "dy": round(d[1] / comp, 4), "dz": round(d[2] / comp, 4),
                       "meio": round(comp / 2, 3), "larg": larg, "alfa": alfa})
    reflexos = [{"x": cont(*c)[0], "y": cont(*c)[1], "z": cont(*c)[2], "rx": rx, "rz": rz, "alfa": alfa} for c, rx, rz, alfa in REFLEXOS]
    return feixes, reflexos


def pontos_da_luz():
    """amostras dos feixes e das oito pétalas, em (u, y, v) do desenho; devem cair em ar"""
    feixes = [tuple(de[i] + (ate[i] - de[i]) * k / 20 for i in range(3)) for de, ate, _, _ in FEIXES for k in range(21)]
    reflexos = []
    for (u, y, v), rx, rz, _ in REFLEXOS:
        reflexos.append((u, y, v))
        for k in range(8):
            a = k * math.pi / 4
            for r in (.35, .62):
                reflexos.append((u + math.cos(a) * rx * r, y, v + math.sin(a) * rz * r))
    return feixes, reflexos


@lru_cache(maxsize=None)
def mundo():
    m = Mundo()
    lago(m)
    capela(m)
    ponte(m)
    ala(m)
    nave(m)
    interior(m)
    ala_dentro(m)
    seq, m.r = m.r, random.Random(27)
    torre(m)
    m.r = seq
    for _ in range(1660):                    # sorteios que a torre antiga gastava
        m.r.choices((0,), (1,))
    for a in ARVORES:
        arvore_morta(m, *a)
    mato(m)
    finalizar(m.g)
    m.marco("entrada", 50, NA + 1, 4)
    ent = (m.x(50), NA + 1, 4)
    m.alc = andar(seco(m.g.b), ent)
    m.luzes, m.fracos, m.n_paz = iluminar(m, m.alc)
    m.coloridas = luz_colorida(m)
    return m


# ====================================================================== peças
PASSO = 32


def pecas_grade():
    g = mundo().g.b
    for i, x0 in enumerate(range(0, W, PASSO)):
        for j, y0 in enumerate(range(0, H, PASSO)):
            for k, z0 in enumerate(range(0, D, PASSO)):
                cs = [p for p in g if x0 <= p[0] < x0 + PASSO and y0 <= p[1] < y0 + PASSO and z0 <= p[2] < z0 + PASSO]
                if not cs:
                    continue
                lo = [min(c[a] for c in cs) for a in range(3)]
                hi = [max(c[a] for c in cs) for a in range(3)]
                b = Build(f"abadia_{i}_{j}_{k}", *(hi[a] - lo[a] + 1 for a in range(3)))
                for c in cs:
                    b.b[tuple(c[a] - lo[a] for a in range(3))] = g[c]
                yield b, lo


@lru_cache(maxsize=None)
def pecas():
    return list(pecas_grade())


TUDO = [(lambda b=b: b) for b, _ in pecas()]


# ====================================================================== exportação e checagens
def rel(m, u, y, v):
    return {"dx": m.x(u) - CX, "dy": y, "dz": v - CZ}


def caixa(m, u0, y0, v0, u1, y1, v1):
    a, b = rel(m, u1, y0, v0), rel(m, u0, y1, v1)
    return {"x0": a["dx"], "y0": y0, "z0": a["dz"], "x1": b["dx"], "y1": y1, "z1": b["dz"]}


def vaza(m):
    """água encostada (lados e baixo) em vazio ou em coisa que a correnteza leva"""
    g = m.g.b
    leva = ("carpet", "candle", "lantern", "short_grass", "fern", "dry_grass", "lily", "chain")
    ruins = []
    for (x, y, z), (n, _) in g.items():
        if n != "minecraft:water":
            continue
        for q in ((x + 1, y, z), (x - 1, y, z), (x, y, z + 1), (x, y, z - 1), (x, y - 1, z)):
            c = g.get(q)
            if c is None or c[0] == AIR or any(k in c[0] for k in leva) and c[0] != "minecraft:sea_lantern":
                ruins.append((W - 1 - q[0], q[1], q[2], c and c[0][10:]))
    return ruins


def checar(m):
    erros = 0
    g = m.g.b
    v = vaza(m)
    print("água que vaza:", len(v), v[:10])
    erros += len(v)

    cheios = {p for p, (n, _) in g.items() if n != AIR}
    visto = {p for p in cheios if p[1] == 0}
    fila = list(visto)
    while fila:
        x, y, z = fila.pop()
        for q in ((x + 1, y, z), (x - 1, y, z), (x, y + 1, z), (x, y - 1, z), (x, y, z + 1), (x, y, z - 1)):
            if q in cheios and q not in visto:
                visto.add(q)
                fila.append(q)
    soltos = sorted((W - 1 - x, y, z, g[x, y, z][0][10:]) for x, y, z in cheios - visto)
    print("blocos soltos:", len(soltos), soltos[:12])
    erros += len(soltos)
    m.g.soltos, m.g.marcos = cheios - visto, []
    erros += checar_peca(m.g)

    alc = m.alc
    pos = dict(mestre=m.marcos["mestre"], ferido=m.marcos["ferido"], boneco1=m.marcos["boneco1"], boneco2=m.marcos["boneco2"],
               altar=m.marcos["altar"], chefe=m.marcos["chefe"])
    pos.update({f"guarda{i}": q[:3] for i, q in enumerate(m.guardas)})
    falta = [(k, q) for k, q in pos.items() if (m.x(q[0]), float(q[1]), q[2]) not in alc]
    bu, by, bv = m.marcos["bau"]
    if not any((m.x(bu + a), float(by + h), bv + b) in alc for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)) for h in (0, -1)):
        falta.append(("bau", (bu, by, bv)))
    print("caminho a pé da entrada, falhas:", falta)
    erros += len(falta)

    a = [(u, y, z) for u in range(64, 85) for z in range(17, 38) for y in range(NA, NA + 8) if m.get(u, y, z) not in ("air", "water", None)]
    print("arena 21x21x8 da capela, ocupados:", len(a), [(q, m.get(*q)) for q in a[:6]])
    erros += len(a)
    # iluminação: feixes e pétalas em ar, o reflexo sobre piso cheio, e a luz do sino em ar
    cel = lambda p: tuple(int(math.floor(k)) for k in p)
    feixes, reflexos = pontos_da_luz()
    tapados = [(cel(p), m.get(*cel(p))) for p in feixes + reflexos if m.get(*cel(p)) not in LIVRE_DA_LUZ]
    sem_piso = [cel(p) for p in reflexos if m.vazio(cel(p)[0], PISO, cel(p)[2])]
    su, sy, sv = m.sino
    luz_sino = m.get(su, sy - 1, sv)
    print(f"iluminação: {len(feixes)} pontos de feixe e {len(reflexos)} de reflexo, tapados {tapados[:6]}, sem piso {sem_piso[:6]}; sob o sino: {luz_sino}")
    erros += len(tapados) + len(sem_piso) + (luz_sino not in LIVRE_DA_LUZ)
    print(f"chão da zona de paz: {m.n_paz} | com luz < 8: {len(m.fracos)} {[(W - 1 - x, y, z) for x, y, z in m.fracos[:8]]} | luzes do script: {len(m.luzes)}")
    erros += len(m.fracos)
    return erros


def exportar():
    m = mundo()
    lay = []
    for b, (x0, y0, z0) in pecas():
        b.save(ROOT / f"addon/BP/structures/fendas/{b.name}.mcstructure")
        w, _, d = b.size
        e = {"id": b.name, "dx": x0 - CX + w // 2, "dz": z0 - CZ + d // 2, "facing": 0}
        if y0 - NA:
            e["dy"] = y0 - NA
        lay.append(e)
    layout = {"footprint": RAIO + 2, "ground": [{"block": "minecraft:grass_block", "weight": 1}], "paths": [], "buildings": [], "props": lay}
    (VIL / "abadia_layout.json").write_text(json.dumps(layout, indent=1) + "\n")
    # marcos no padrão das estruturas: dy 1 = em pé no chão natural
    mk = lambda u, y, v: {**rel(m, u, y, v), "dy": y - NA}
    marcos = {"chests": [mk(*m.marcos["bau"])], "boss": None, "guards": [mk(*q[:3]) for q in m.guardas], "entrance": mk(*m.marcos["entrada"])}
    (VIL / "abadia_marcos.json").write_text(json.dumps(marcos, indent=1) + "\n")

    dados = {
        "tamanho": [W, H, D], "na": NA, "raio": RAIO, "centro": [MU - (W - 1 - CX), 0],
        "entrada": rel(m, *m.marcos["entrada"]),
        **{k: rel(m, *m.marcos[k]) for k in ("mestre", "ferido", "bau", "chefe", "altar")},
        "bonecos": [rel(m, *m.marcos["boneco1"]), rel(m, *m.marcos["boneco2"])],
        "rosacea": rel(m, 50, ROSA_Y, NV0 - 2),
        "petalas": [list(rel(m, u, y, NV0 + 1).values()) for u, y, b in fundo_rosacea() if y < NEAVE and b == "sea_lantern"],
        "sino": rel(m, *m.sino),
        # o bloco de luz âmbar fica no ar logo abaixo do sino (índice 3 das cores)
        "luzSino": rel(m, m.sino[0], m.sino[1] - 1, m.sino[2]),
        "brilhoSino": {"x": rel(m, *m.sino)["dx"] + .5, "y": m.sino[1] + .5, "z": m.sino[2] - CZ + .5, "raio": SINO_RAIO, "alfa": SINO_ALFA},
        "haloSino": {"raio": HALO_RAIO, "alfa": HALO_ALFA, "frente": HALO_FRENTE, "de": HALO_DE},
        "feixes": dados_da_luz()[0],
        "reflexos": dados_da_luz()[1],
        "guardas": [{**rel(m, u, y, v), "tipo": k} for u, y, v, k in m.guardas],
        "capela": caixa(m, CU0 + 1, 1, CV0, CU1 - 1, 16, CV1 - 1),
        "arena": caixa(m, 64, NA, 17, 84, NA + 7, 37),
        # cor: 0 = âmbar, 1 = ciano (capela), 2 = fria (rosácea e ponte)
        "luzes": [[x - CX, y, z - CZ, c] for (x, y, z), c in m.luzes] + [[*rel(m, u, y, v).values(), c] for u, y, v, c in m.coloridas],
    }
    del dados["centro"]
    dados["luzes"].append([*dados["luzSino"].values(), 3])
    (ROOT / "addon/src/world/abadia_dados.ts").write_text(
        "// GERADO por art/vilas/abadia.py: não editar à mão.\n"
        "/** ponto relativo ao centro; dy = camada do desenho (na = a camada da água, na altura do chão natural) */\n"
        "export interface Ponto { dx: number; dy: number; dz: number }\n"
        "/** pontos contínuos da iluminação, relativos à base; alfa = força de noite */\n"
        "export interface Brilho { x: number; y: number; z: number; raio: number; alfa: number }\n"
        "export interface Feixe { x: number; y: number; z: number; dx: number; dy: number; dz: number; meio: number; larg: number; alfa: number }\n"
        "export interface Reflexo { x: number; y: number; z: number; rx: number; rz: number; alfa: number }\n"
        "export interface Caixa { x0: number; y0: number; z0: number; x1: number; y1: number; z1: number }\n"
        "export const ABADIA: { tamanho: number[]; na: number; raio: number; entrada: Ponto; mestre: Ponto; ferido: Ponto; bau: Ponto; chefe: Ponto; altar: Ponto; bonecos: Ponto[]; rosacea: Ponto; petalas: number[][]; sino: Ponto; luzSino: Ponto; brilhoSino: Brilho; haloSino: { raio: number; alfa: number; frente: number; de: number }; feixes: Feixe[]; reflexos: Reflexo[]; guardas: (Ponto & { tipo: string })[]; capela: Caixa; arena: Caixa; luzes: number[][] } = "
        + json.dumps(dados, separators=(",", ":")) + ";\n")

    erros = checar(m)
    cont = sum(1 for n, _ in m.g.b.values() if n != AIR)
    tam = sum((ROOT / f"addon/BP/structures/fendas/{b.name}.mcstructure").stat().st_size for b, _ in pecas())
    print(f"peças: {len(lay)} ({tam / 1e6:.1f} MB) | blocos: {cont} | ar explícito: {len(m.g.b) - cont}")
    print("RESULTADO:", "OK" if not erros else f"{erros} ERRO(S)")
    return erros


def despejar(destino):
    """os blocos do desenho (relativos ao centro) para o teste do terreno fora do jogo"""
    m = mundo()
    Path(destino).write_text(json.dumps([[x - CX, y, z - CZ, n] for (x, y, z), (n, _) in m.g.b.items()]))


if __name__ == "__main__" and "despejar" in sys.argv:
    despejar(sys.argv[-1])
elif __name__ == "__main__":
    e = exportar()
    if "previas" in sys.argv:
        import abadia_previas
        abadia_previas.tudo(mundo(), sys.argv[sys.argv.index("previas") + 1:])
    sys.exit(1 if e else 0)
