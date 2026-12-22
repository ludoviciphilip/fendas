"""Templo da Selva (docs/concept/ref_raw/estr_templo_selva_1.webp): pirâmide larga em degraus coberta de musgo, partida
por raízes gigantes, porta na boca de uma fera, estátuas quebradas com cipós e sculk em volta da entrada.

A pirâmide é uma função altura(X, Z) em coordenadas do centro, fatiada na peça principal e em duas alas.
Rodar: /usr/bin/python3 art/vilas/templo_selva.py
"""
import math, random, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from masmorra_comum import *

PEDRA = {"mossy_stone_bricks": 5, "mossy_cobblestone": 3, "stone_bricks": 2, "tuff_bricks": 1, "cracked_stone_bricks": 1}
MUSGO = {"mossy_stone_bricks": 4, "mossy_cobblestone": 3, "moss_block": 4}
ESCURA = {"tuff_bricks": 2, "mossy_cobblestone": 4, "deepslate_bricks": 1, "moss_block": 1}
CLARA = {"stone_bricks": 4, "andesite": 2, "mossy_stone_bricks": 3, "polished_andesite": 1}
CARA = {"stone_bricks": 5, "andesite": 2, "mossy_stone_bricks": 2, "polished_andesite": 2}
IDOLO = {"polished_andesite": 4, "smooth_stone": 3, "andesite": 1, "mossy_stone_bricks": 1}
RAIZ = {"jungle_wood": 3, "stripped_spruce_wood": 1, "spruce_wood": 3, "dark_oak_wood": 1}
MEIA, ZF, ZB = 23, -8, 15      # meia largura, frente e fundo (coordenadas do centro)
FOLHA = dict(persistent_bit=True)


def altura(X, Z):
    """altura da pirâmide (acima do chão) na coluna; 0 = fora"""
    a = abs(X)
    if a > MEIA or not ZF <= Z <= ZB:
        return 0
    return 3 * (min(4, int((MEIA - a) / 2.3), (Z - ZF) // 2, (ZB - Z) // 2) + 1)


def degraus(b, r, X0, Z0):
    """corpo em degraus: faces musgosas, beiral de escada invertida, patamares verdes e quinas arruinadas"""
    W, H, D = b.size
    for x in range(W):
        for z in range(D):
            X, Z = X0 + x, Z0 + z
            h = altura(X, Z)
            if not h:
                continue
            borda = min(altura(X - 1, Z), altura(X + 1, Z), altura(X, Z - 1), altura(X, Z + 1)) < h
            quebra = borda and r.random() < .13
            for k in range(1, h + 1 - quebra):
                nivel = (k - 1) % 3
                m = pick(r, ESCURA if nivel == 0 else PEDRA if nivel == 1 else MUSGO)
                if nivel and math.sin(X * .7 + k * .9) + math.sin(Z * .8 - X * .3) > .9:
                    m = "moss_block"
                if k == h:
                    m = pick(r, {"moss_block": 4, "mossy_cobblestone": 2, "mossy_stone_bricks": 3, "stone_bricks": 1})
                b.set(x, G + k, z, m)
            if quebra:
                continue
            for (ex, ez), lado in (((0, -1), "s"), ((-1, 0), "e"), ((1, 0), "w")):
                p = (x + ex, G + h, z + ez)
                if altura(X + ex, Z + ez) < h and 0 <= p[0] < W and 0 <= p[2] < D and p not in b.b and r.random() < .85:
                    b.stair(*p, r.choice(["mossy_stone_brick_stairs", "mossy_cobblestone_stairs", "mossy_stone_brick_stairs", "stone_brick_stairs"]), lado, top=True)
            q = r.random()
            if q < .28 and (x, G + h + 1, z) not in b.b:
                b.set(x, G + h + 1, z, "moss_carpet")
            elif q < .36 and borda:
                put(b, x, G + h + 1, z, "jungle_leaves", **FOLHA)
    # nichos escuros nas faces
    for X in (-19, -16, -13, 13, 16, 19):
        Z = next(Z for Z in range(ZF, ZB) if altura(X, Z) >= 6)
        for y in (G + 4, G + 5):
            put(b, X - X0, y, Z - Z0, "deepslate_tiles")


def raiz(b, r, X0, Z0, pontos, grossura):
    """raiz gigante: cápsulas ao longo de uma linha 3D (X, altura, Z) que abraça os degraus"""
    n0 = len(pontos) - 1
    for i, (p, q) in enumerate(zip(pontos, pontos[1:])):
        n = int(max(abs(q[k] - p[k]) for k in range(3)) * 2) + 1
        for j in range(n + 1):
            t = j / n
            c = [p[k] + (q[k] - p[k]) * t for k in range(3)]
            g = grossura * (1.15 - .45 * (i + t) / n0)
            for dx in range(-2, 3):
                for dy in range(-2, 3):
                    for dz in range(-2, 3):
                        X, y, Z = round(c[0]) + dx, round(c[1]) + dy, round(c[2]) + dz
                        k = (X - X0, G + y, Z - Z0)
                        if y >= 1 and math.dist((X, y, Z), c) <= g and all(0 <= v < s for v, s in zip(k, b.size)):
                            m = b.get(*k)
                            if m in (None, AIR) or "leaves" in m or "carpet" in m or "stairs" in m:
                                b.set(*k, pick(r, RAIZ))


# (grossura, pontos (X, altura, Z)); duas descem do templo e emolduram a cabeça, as outras rasgam as alas
RAIZES = [
    (1.8, [(6, 18, 0), (9, 15, -4), (10, 10, -7), (10, 5, -10), (8, 2, -12), (8, 1, -15)]),
    (1.7, [(-4, 17, -1), (-8, 16, -2), (-10, 12, -5), (-13, 8, -7), (-12, 4, -10), (-14, 1, -13)]),
    (1.6, [(9, 16, 0), (14, 14, -1), (17, 9, -5), (20, 5, -8), (21, 1, -11)]),
    (1.7, [(-11, 16, 1), (-16, 12, -2), (-19, 7, -5), (-19, 3, -9), (-22, 1, -12)]),
    (1.2, [(10, 10, -7), (15, 5, -9), (15, 1, -12)]),
]


def raizes(b, r, X0, Z0):
    for g, pts in RAIZES:
        raiz(b, r, X0, Z0, pts, g)


def estatua(b, r, cx, z, quebrada):
    """ídolo guardião de pé sobre pedestal (rosto em -z); o quebrado perdeu cabeça e um braço"""
    caixa(b, r, cx - 3, G + 1, z - 1, cx + 3, G + 1, z + 2, MUSGO)
    caixa(b, r, cx - 2, G + 2, z, cx + 2, G + 3, z + 1, IDOLO)
    for s in (-1, 1):
        caixa(b, r, cx + s, G + 4, z, cx + s, G + 7, z + 1, IDOLO)           # pernas
    caixa(b, r, cx - 2, G + 8, z, cx + 2, G + 11, z + 1, IDOLO)               # tronco
    b.set(cx, G + 9, z - 1, "chiseled_stone_bricks")
    b.set(cx, G + 4, z + 1, "cobbled_deepslate")
    b.set(cx, G + 10, z - 1, "chiseled_stone_bricks")
    for dx in range(-2, 3):
        b.stair(cx + dx, G + 8, z - 1, "mossy_stone_brick_stairs", "s", top=True)
    for s in (-1, 1):
        if quebrada and s > 0:
            b.set(cx + 3, G + 11, z, "mossy_cobblestone")
            continue
        for y in range(G + 8, G + 12):                                      # braços
            b.set(cx + s * 3, y, z, pick(r, IDOLO))
        b.stair(cx + s * 3, G + 5, z, "stone_brick_stairs", "w" if s > 0 else "e", top=True)
        b.stair(cx + s * 3, G + 12, z, "mossy_stone_brick_stairs", "w" if s > 0 else "e")
    if quebrada:
        b.stair(cx - 1, G + 12, z, "mossy_stone_brick_stairs", "e")
        b.set(cx, G + 12, z, "cracked_stone_bricks")
        b.slab(cx + 1, G + 12, z, "mossy_cobblestone_slab")
    else:
        caixa(b, r, cx - 2, G + 12, z, cx + 2, G + 15, z + 1, IDOLO)         # cabeça
        for s in (-1, 1):
            b.set(cx + s, G + 14, z, "black_concrete")                      # olhos fundos
            b.stair(cx + s, G + 15, z - 1, "stone_brick_stairs", "s", top=True)
            b.set(cx + s * 3, G + 14, z, "mossy_stone_brick_wall")
        b.stair(cx, G + 13, z - 1, "stone_brick_stairs", "s")               # nariz
        b.set(cx, G + 12, z, "black_concrete")
        for dx in (-2, 0, 2):
            b.set(cx + dx, G + 16, z, "mossy_stone_bricks")
        for dx in (-1, 1):
            b.slab(cx + dx, G + 16, z, "mossy_stone_brick_slab")
    cipos(b, r, 7, (cx - 4, G + 1, z - 2, cx + 4, G + 16, z + 1), 6, "ew")


def escombro(b, r, cx, z, lado):
    """cabeça de ídolo tombada de lado, meio enterrada, com olho e blocos soltos"""
    for dx in range(-2, 3):
        for y in range(1, 5):
            for dz in (0, 1, 2):
                if y - 1 <= 2 + lado * dx * .8 and y >= 1 + max(0, lado * dx - 1):
                    put(b, cx + dx, G + y, z + dz, pick(r, IDOLO))
    for dx, y in ((-1, 2), (1, 3)) if lado > 0 else ((1, 2), (-1, 3)):
        put(b, cx + dx, G + y, z, "black_concrete")
    put(b, cx, G + 1, z, "chiseled_stone_bricks")
    for dx in range(-2, 3):
        y = max((y for y in range(G + 1, G + 6) if not vazio(b, cx + dx, y, z + 1)), default=G)
        if y > G and r.random() < .6:
            put(b, cx + dx, y + 1, z + 1, "moss_carpet")
    for dx in (-3, 3):
        put(b, cx + dx, G + 1, z, "mossy_cobblestone")


def boca(b, r, cx, zp):
    """cabeça da fera saliente: focinho, sobrancelhas, olhos acesos e presas em volta da boca escura"""
    fz = zp - 4                                  # face da cabeça
    for dx in range(-8, 9):
        a = abs(dx)
        for y in range(G + 1, G + 15 - max(0, a - 5)):
            for z in range(fz + (a > 6), zp + 3):
                b.set(cx + dx, y, z, pick(r, ESCURA if a >= 7 else CARA if y > G + 4 else PEDRA))
    # garganta: vão escuro de 7 por 8
    for dx in range(-3, 4):
        topo = G + (6 if abs(dx) == 3 else 8)
        limpa(b, cx + dx, G + 1, fz, cx + dx, topo, zp)
        for y in range(G + 5, topo + 1):
            b.set(cx + dx, y, zp + 1, "black_concrete")
    for s in (-1, 1):
        def v(dx, y, dz, m, **st):
            b.set(cx + s * dx, G + y, fz + dz, m, **st)
        def e(dx, y, dz, m, lado, top=False):
            b.stair(cx + s * dx, G + y, fz + dz, m, lado, top=top)
        dentro, fora = ("w", "e") if s > 0 else ("e", "w")
        # olhos: órbita escura 3x2 com brilho verde, pálpebra e sobrancelha grossa
        for dx in (3, 4, 5):
            for y in (10, 11):
                v(dx, y, 0, "verdant_froglight" if dx == 4 else "black_concrete", **({"pillar_axis": "y"} if dx == 4 else {}))
            e(dx, 12, -1, "mossy_stone_brick_stairs", "s", True)
            v(dx, 13, -1, "mossy_stone_bricks")
            e(dx, 9, -1, "stone_brick_stairs", "s", True)
        e(2, 12, -1, "stone_brick_stairs", "s", True)
        e(6, 12, -1, "stone_brick_stairs", fora)
        # presas grandes de cima e de baixo (calcário claro)
        for y in (8, 7, 6):
            v(3, y, -1, "calcite")
        v(3, 5, -1, "diorite_wall")
        v(1, 7, -1, "diorite_wall")
        v(3, 1, -1, "calcite")
        v(3, 2, -1, "calcite")
        v(3, 3, -1, "diorite_wall")
        # mandíbula dos lados
        for y in range(1, 9):
            v(4, y, -1, pick(r, CARA))
        e(5, 8, -1, "stone_brick_stairs", dentro, True)
        e(5, 1, -1, "mossy_stone_brick_stairs", dentro)
        e(8, 9, 1, "mossy_stone_brick_stairs", dentro)
    # focinho e lábio de cima, avançados, com narinas
    for dx in range(-4, 5):
        a = abs(dx)
        b.set(cx + dx, G + 9, fz - 1, pick(r, CARA))
        if a <= 2:
            b.set(cx + dx, G + 9, fz - 2, "chiseled_stone_bricks" if not dx else pick(r, CARA))
            b.set(cx + dx, G + 10, fz - 1, pick(r, CARA))
            b.stair(cx + dx, G + 10, fz - 2, "stone_brick_stairs", "s")
            b.stair(cx + dx, G + 11, fz - 1, "mossy_stone_brick_stairs", "s")
    for s in (-1, 1):
        b.set(cx + s, G + 10, fz - 2, "black_concrete")
    for dx in (-1, 0, 1):                        # dentes pequenos sob o lábio
        b.stair(cx + dx, G + 8, fz - 1, "smooth_quartz_stairs" if dx else "mossy_stone_brick_stairs", "s", top=True)
        for y in range(G + 11, G + 15):
            b.set(cx + dx, y, fz, pick(r, CLARA))
    for dx in range(-7, 8):                      # musgo sobre a testa
        y = G + 15 - max(0, abs(dx) - 5)
        for z in range(fz, zp + 3):
            q = r.random()
            if q < .35:
                put(b, cx + dx, y, z, "moss_carpet" if b.get(cx + dx, y - 1, z) not in (None, AIR) else "air")
            elif q < .48:
                put(b, cx + dx, y, z, "jungle_leaves", **FOLHA)


def templo_do_topo(b, r, cx, cz):
    """patamar, santuário com três vãos escuros e crista"""
    caixa(b, r, cx - 8, G + 16, cz + 1, cx + 8, G + 18, cz + 8, PEDRA)
    for dx in range(-8, 9):
        b.stair(cx + dx, G + 18, cz, "mossy_stone_brick_stairs", "s", top=True)
    caixa(b, r, cx - 6, G + 19, cz + 2, cx + 6, G + 22, cz + 7, ESCURA)
    for dx in (-6, -5, -2, 2, 5, 6):
        for y in range(G + 19, G + 23):
            b.set(cx + dx, y, cz + 1, pick(r, CLARA))
    for dx in (-4, -3, 0, 3, 4):
        for y in range(G + 19, G + 22):
            b.set(cx + dx, y, cz + 2, "black_concrete")
    for dx in range(-7, 8):
        for z in range(cz + 1, cz + 9):
            b.set(cx + dx, G + 23, z, pick(r, MUSGO))
        b.stair(cx + dx, G + 23, cz, "stone_brick_stairs", "s", top=True)
    caixa(b, r, cx - 5, G + 24, cz + 3, cx + 5, G + 24, cz + 6, ESCURA)
    for dx in range(-5, 6, 2):
        b.set(cx + dx, G + 25, cz + 3, "mossy_stone_bricks")


def piramide():
    r = random.Random(51)
    b = Build("templo_selva_piramide", 31, 32, 31)
    cx, cz = 15, 15
    zp = cz - 8
    for x in range(31):
        for z in range(31):
            b.set(x, G, z, pick(r, {"moss_block": 8, "podzol": 2, "mossy_cobblestone": 2, "coarse_dirt": 1}))
    degraus(b, r, -15, -15)
    templo_do_topo(b, r, cx, cz)
    # escadaria cerimonial da testa da fera ao templo, partida por uma fenda
    for i in range(4):
        z, y = cz - 3 + i, G + 15 + i
        for dx in range(-3, 4):
            for yy in range(G + 9, y):
                if vazio(b, cx + dx, yy, z):
                    b.set(cx + dx, yy, z, pick(r, PEDRA))
            b.stair(cx + dx, y, z, r.choice(["stone_brick_stairs", "stone_brick_stairs", "mossy_stone_brick_stairs"]), "s")
            limpa(b, cx + dx, y + 1, z, cx + dx, y + 3, z)
        for s in (-1, 1):
            for yy in range(G + 9, y + 1):
                b.set(cx + s * 4, yy, z, pick(r, CLARA))
            b.stair(cx + s * 4, y + 1, z, "mossy_stone_brick_stairs", "s")
    for i, dx in enumerate((-1, 0, 1, 1)):
        limpa(b, cx + dx, G + 15 + i, cz - 3 + i, cx + dx, G + 15 + i, cz - 3 + i)
        b.set(cx + dx, G + 14 + i, cz - 3 + i, "blackstone")
    boca(b, r, cx, zp)
    raizes(b, r, -15, -15)
    estatua(b, r, 3, 1, False)
    estatua(b, r, 27, 1, True)
    escombro(b, r, 22, 3, -1)                        # cabeça tombada ao pé do ídolo quebrado
    escombro(b, r, 8, 3, 1)
    # escadaria: poço descendo para dentro da boca
    poco(b, r, PEDRA, {"deepslate_tiles": 2, "deepslate_bricks": 2, "mossy_cobblestone": 1}, "deepslate_brick_stairs")
    for z in range(3, zp + 1):                   # língua: soleira escura com sculk
        limpa(b, cx - 1, G + 1, z, cx + 1, G + 8, z)
        caixa(b, r, cx - 2, G, z, cx + 2, G, z, {"sculk": 3, "mossy_stone_bricks": 1, "deepslate_tiles": 1})
    fundo = {"deepslate_bricks": 2, "blackstone": 2, "cobbled_deepslate": 1}
    for z in range(zp, cz - 1):
        for y in range(G + 1, G + 9):
            for x in (cx - 4, cx + 4):
                if b.get(x, y, z) not in (None, AIR):
                    b.set(x, y, z, pick(r, fundo))
    for z in range(zp + 1, cz - 2):              # garganta interna
        limpa(b, cx - 2, G + 1, z, cx + 2, G + 4, z)
        for x in (cx - 3, cx + 3):
            for y in range(G + 1, G + 5):
                b.set(x, y, z, pick(r, fundo))
    for x in range(cx - 2, cx + 3):
        for y in range(G + 1, G + 5):
            if b.get(x, y, cz - 2) not in (None, AIR):
                b.set(x, y, cz - 2, "black_concrete")
    for s in (-1, 1):
        b.set(cx + s * 3, G + 1, zp + 2, "sculk")
        b.set(cx + s * 3, 3, cz, "shroomlight")
        b.set(cx + s * 3, 4, cz - 4, "shroomlight")
    b.set(cx, 3, cz + 3, "shroomlight")
    # entrada: lajes e um leque de sculk que sobe pela mandíbula
    for x in range(cx - 8, cx + 9):
        for z in range(0, zp - 4):
            d = math.hypot((x - cx) / 11, (z - 3) / 7)
            if d + r.uniform(-.25, .25) < .9:
                b.set(x, G, z, pick(r, {"sculk": 7, "mossy_stone_bricks": 1}))
                if r.random() < .08 and (x, G + 1, z) not in b.b and abs(x - cx) > 4:
                    b.set(x, G + 1, z, "sculk")
            elif abs(x - cx) <= 4:
                b.set(x, G, z, pick(r, {"mossy_stone_bricks": 3, "stone_bricks": 2, "mossy_cobblestone": 1}))
    b.set(cx - 5, G + 1, 4, "sculk_catalyst"); b.set(cx + 5, G + 1, 4, "sculk_catalyst")
    for (x, y, z), (n, _) in sorted(b.b.items()):     # manchas nas pedras ao redor da boca
        if 4 <= abs(x - cx) <= 7 and G < y < G + 6 and z == zp - 4 and cheio(n) and r.random() < .75 - .07 * (y - G):
            b.set(x, y, z, "sculk")
    for s in (-1, 1):                            # balizas com lume azulado flanqueando o caminho
        for z, alt in ((1, 1), (2, 2)):
            for y in range(G + 1, G + 1 + alt):
                b.set(cx + s * 4, y, z, "mossy_stone_brick_wall")
            b.set(cx + s * 4, G + 1 + alt, z, "soul_lantern", hanging=False)
    cipos(b, r, 65, (0, G + 2, 0, 30, G + 25, 30), 7, "s")
    cipos(b, r, 20, (0, G + 2, 0, 30, G + 25, 30), 6, "ew")
    for x in range(cx - 4, cx + 5):              # nada de cipó na frente da boca
        for y in range(G + 1, G + 13):
            for z in range(0, zp):
                if b.get(x, y, z) == "minecraft:vine":
                    del b.b[x, y, z]
    limpa(b, cx - 1, G + 1, 0, cx + 1, G + 4, zp)
    return finalizar(podar(b))


def ala(nome, seed, X0):
    """pontas da pirâmide, além da peça principal"""
    r = random.Random(seed)
    Z0 = ZF - 4
    b = Build(nome, 9, 22, ZB - Z0 + 1)
    for x in range(9):
        for z in range(b.size[2]):
            b.set(x, 0, z, pick(r, {"moss_block": 8, "podzol": 2, "mossy_cobblestone": 2, "grass_block": 2}))
    v = Build(nome, 9, G + 22, b.size[2])        # mesmas funções da peça principal, com o chão em G
    degraus(v, r, X0, Z0)
    raizes(v, r, X0, Z0)
    cipos(v, r, 40, (0, G + 2, 0, 8, G + 20, b.size[2] - 1), 7, "sew")
    for (x, y, z), c in v.b.items():
        if y > G:
            b.b[x, y - G, z] = c
    return finalizar(podar(b))


def ala_o():
    return ala("templo_selva_ala_o", 54, -24)


def ala_l():
    return ala("templo_selva_ala_l", 55, 16)


def arvore(nome="templo_selva_arvore", seed=52, h=24):
    r = random.Random(seed)
    b = Build(nome, 9, h + 4, 9)
    c = 4
    for y in range(h):
        for dx, dz in ((0, 0), (1, 0), (0, 1), (1, 1)):
            b.set(c + dx, y, c + dz, "jungle_log", pillar_axis="y")
    for dx, dz, t in ((-1, 0, 4), (2, 1, 3), (0, -1, 2), (1, 2, 3)):
        for y in range(t):
            b.set(c + dx, y, c + dz, "jungle_wood")

    def copa(y, k):
        for x in range(9):
            for z in range(9):
                d = math.hypot(x - c - .5, z - c - .5)
                if d <= k + r.uniform(-.7, .5) and (x, y, z) not in b.b:
                    b.set(x, y, z, "jungle_leaves", persistent_bit=True)
    for y, k in ((h // 2, 3), (h // 2 + 1, 2), (h - 4, 3.2), (h - 3, 4.4), (h - 1, 4.5), (h - 2, 4.8), (h, 3.6), (h + 1, 2.2)):
        copa(y, k)
    folhas = [p for p, v in sorted(b.b.items()) if v[0].endswith("leaves")]
    feitos = 0
    r.shuffle(folhas)
    for x, y, z in folhas:
        for a, (dx, dz) in (("s", (0, 1)), ("n", (0, -1)), ("e", (1, 0)), ("w", (-1, 0))):
            p = (x - dx, y, z - dz)
            if feitos < 18 and 0 <= p[0] < 9 and 0 <= p[2] < 9 and p not in b.b and (x, y - 1, z) not in b.b:
                bit = {"s": 1, "w": 2, "n": 4, "e": 8}[a]
                for k in range(r.randint(3, 8)):
                    if (p[0], y - k, p[2]) in b.b or y - k < 4:
                        break
                    b.set(p[0], y - k, p[2], "vine", vine_direction_bits=bit)
                feitos += 1
                break
    return podar(b)


def arvore_baixa():
    return arvore("templo_selva_arvore_baixa", 53, 16)


TUDO = [piramide, ala_o, ala_l, arvore, arvore_baixa]
PROPS = [("templo_selva_ala_o", -20, 2, 0, 0), ("templo_selva_ala_l", 20, 2, 0, 0),
         ("templo_selva_arvore", -20, 20, 1, 0), ("templo_selva_arvore", 20, 20, 2, 0),
         ("templo_selva_arvore", -10, 20, 3, 0), ("templo_selva_arvore", 10, 20, 0, 0),
         ("templo_selva_arvore_baixa", 0, 20, 1, 0)]
SOLO = {"moss_block": 16, "grass_block": 5, "podzol": 2, "mossy_cobblestone": 2, "coarse_dirt": 1}
TRILHA = [((-1, -23), (-1, -16), "mossy_cobblestone")]
NOTAS = "Pirâmide com a boca da fera em -z; selva fechada em volta (árvores com cipós). Peça principal com dy -6 (poço no centro)."
GUARDAS = [(12, G + 1, 0), (18, G + 1, 0)]

if __name__ == "__main__":
    import templo_selva as mod
    sys.exit(0 if gerar(mod, "templo_selva", mod.piramide, PROPS, SOLO, TRILHA, NOTAS, GUARDAS, (0, 20, (96, 128, 108), 5)) else 1)
