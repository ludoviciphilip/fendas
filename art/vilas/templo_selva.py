"""Templo da Selva (docs/concept/ref_raw/estr_templo_selva_1.webp): pirâmide em degraus coberta de musgo, partida por
raízes gigantes, porta na boca de uma fera, estátuas quebradas com cipós e um pouco de sculk.
Rodar: /usr/bin/python3 art/vilas/templo_selva.py
"""
import math, random, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from masmorra_comum import *

PEDRA = {"stone_bricks": 4, "mossy_stone_bricks": 3, "cobblestone": 2, "tuff_bricks": 2, "cracked_stone_bricks": 1}
MUSGO = {"mossy_stone_bricks": 4, "mossy_cobblestone": 3, "moss_block": 2, "stone_bricks": 1}
ESCURA = {"tuff_bricks": 3, "deepslate_bricks": 1, "cobbled_deepslate": 1, "mossy_cobblestone": 2}
CLARA = {"stone_bricks": 4, "andesite": 2, "mossy_stone_bricks": 2, "polished_andesite": 1}
RAIZ = {"jungle_wood": 5, "spruce_wood": 2, "dark_oak_wood": 2}
ZF, ZB, MEIA = 7, 29, 13


def altura(dx, z):
    """altura da pirâmide (acima do chão) na coluna; 0 = fora"""
    m = min(MEIA - abs(dx), z - ZF, ZB - z)
    return 0 if m < 0 else 3 * (min(4, m // 2) + 1)


def raiz_gigante(b, r, pontos, grossura=1.1, solo=False):
    """raiz seguindo a superfície por uma linha quebrada (x,z); desce até apoiar em algo"""
    cam = []
    for (x0, z0), (x1, z1) in zip(pontos, pontos[1:]):
        n = max(abs(x1 - x0), abs(z1 - z0), 1) * 2
        cam += [(x0 + (x1 - x0) * i / n, z0 + (z1 - z0) * i / n) for i in range(n)]
    cam.append(pontos[-1])
    topo = lambda x, z: max([y for (a, y, c), v in b.b.items() if a == x and c == z and v[0] != AIR and "wood" not in v[0]] or [G])
    base = {}
    for i, (fx, fz) in enumerate(cam):
        g = grossura * (1.25 - .7 * i / len(cam))
        for dx in range(-2, 3):
            for dz in range(-2, 3):
                x, z = round(fx) + dx, round(fz) + dz
                d = math.hypot(x - fx, z - fz)
                if d <= g and 0 <= x < b.size[0] and 0 <= z < b.size[2] - 0:
                    if (x, z) not in base:
                        base[x, z] = topo(x, z)
                    y = base[x, z]
                    alto = 2 if d < g * .65 else 1
                    for k in range(1, alto + 1):
                        put(b, x, y + k, z, pick(r, RAIZ))


def estatua(b, r, cx, z, quebrada):
    """ídolo de pé sobre pedestal, com cipós; a quebrada perdeu a cabeça"""
    caixa(b, r, cx - 2, G + 1, z - 1, cx + 2, G + 2, z + 1, MUSGO)
    caixa(b, r, cx - 1, G + 3, z, cx + 1, G + 5, z, PEDRA)
    caixa(b, r, cx - 1, G + 6, z, cx + 1, G + 7, z, CLARA)
    for s in (-1, 1):
        b.stair(cx + s * 2, G + 7, z, "mossy_stone_brick_stairs", "w" if s > 0 else "e", top=True)
        b.set(cx + s * 2, G + 6, z, "mossy_cobblestone_wall")
        b.stair(cx + s * 2, G + 3, z, "stone_brick_stairs", "w" if s > 0 else "e")
    b.set(cx, G + 6, z - 1, "chiseled_stone_bricks")
    if not quebrada:
        b.set(cx, G + 8, z, "stone_bricks")
        caixa(b, r, cx - 1, G + 9, z, cx + 1, G + 10, z, CLARA)
        b.stair(cx - 1, G + 9, z - 1, "stone_brick_stairs", "s", top=True)
        b.stair(cx + 1, G + 9, z - 1, "stone_brick_stairs", "s", top=True)
        b.set(cx, G + 10, z - 1, "chiseled_stone_bricks")
        for dx in (-2, 2):
            b.set(cx + dx, G + 10, z, "mossy_stone_brick_wall")
        for dx in (-1, 0, 1):
            b.slab(cx + dx, G + 11, z, "mossy_stone_brick_slab")
    else:
        b.stair(cx - 1, G + 8, z, "mossy_stone_brick_stairs", "e")
        b.slab(cx, G + 8, z, "stone_brick_slab")
    cipos(b, r, 9, (cx - 3, G + 1, z - 2, cx + 3, G + 11, z + 1), 5, "sew")


def escombro(b, r, cx, z):
    """cabeça tombada e blocos espalhados"""
    for dx in range(-2, 3):
        for dz in (-1, 0, 1):
            if vazio(b, cx + dx, G, z + dz):
                put(b, cx + dx, G, z + dz, "moss_block")
    for dx, dy, dz in ((0, 1, 0), (1, 1, 0), (0, 1, 1), (1, 1, 1), (0, 2, 0), (1, 2, 1), (0, 2, 1), (-1, 1, 1), (2, 1, 0)):
        put(b, cx + dx, G + dy, z + dz, pick(r, MUSGO))
    put(b, cx + 1, G + 2, z, "chiseled_stone_bricks")
    b.stair(cx, G + 3, z + 1, "mossy_stone_brick_stairs", "e")
    b.stair(cx - 1, G + 2, z + 1, "mossy_cobblestone_stairs", "e")
    put(b, cx - 2, G + 1, z - 1, "mossy_cobblestone")
    b.slab(cx + 2, G + 1, z - 1, "mossy_stone_brick_slab")


def piramide():
    r = random.Random(51)
    b = Build("templo_selva_piramide", 31, 32, 31)
    cx, cz = 15, 15
    zp = cz - 8
    # chão: lajes perto da escada, terra e musgo em volta, manchas de sculk
    for x in range(31):
        for z in range(31):
            if math.hypot((x - cx) / 16, (z - 15) / 17) <= 1 + r.uniform(-.06, .06):
                m = pick(r, {"moss_block": 5, "podzol": 2, "mossy_cobblestone": 2, "coarse_dirt": 1})
                if math.sin(x * .9 + z * .5) + math.sin(z * 1.1 - x * .6) > 1.25 and abs(x - cx) < 9 and z < 10:
                    m = "sculk"
                b.set(x, G, z, m)
    # corpo em degraus
    for x in range(31):
        for z in range(31):
            dx = x - cx
            h = altura(dx, z)
            for k in range(1, h + 1):
                nivel = (k - 1) % 3
                m = pick(r, ESCURA if nivel == 0 else PEDRA)
                if nivel == 2:
                    m = pick(r, MUSGO if r.random() < .6 else CLARA)
                b.set(x, G + k, z, m)
    # beiral claro em cada degrau (escada invertida) e tapetes de musgo nos patamares
    for x in range(31):
        for z in range(31):
            h = altura(x - cx, z)
            if not h:
                continue
            for (ex, ez), lado in (((0, -1), "s"), ((-1, 0), "e"), ((1, 0), "w")):
                viz = altura(x + ex - cx, z + ez)
                p = (x + ex, G + h, z + ez)
                if viz < h and 0 <= p[0] < 31 and 0 <= p[2] < 31 and p not in b.b:
                    b.stair(*p, r.choice(["stone_brick_stairs", "mossy_stone_brick_stairs", "mossy_cobblestone_stairs"]), lado, top=True)
            if r.random() < .3 and (x, G + h + 1, z) not in b.b:
                b.set(x, G + h + 1, z, "moss_carpet")
    # pilastras escavadas nas faces (nichos escuros)
    for dx in (-10, -7, 7, 10):
        x = cx + dx
        z = next(z for z in range(31) if altura(dx, z) >= 6)
        for y in (G + 4, G + 5):
            b.set(x, y, z, "deepslate_tiles")
        b.stair(x, G + 6, z - 1, "mossy_stone_brick_stairs", "s", top=True)
    # escadaria cerimonial acima da cabeça, com balaustradas
    for i in range(8):
        z, y = 9 + i, G + 9 + i
        for dx in range(-3, 4):
            for yy in range(G + 9, y):
                if vazio(b, cx + dx, yy, z):
                    b.set(cx + dx, yy, z, pick(r, PEDRA))
            b.stair(cx + dx, y, z, r.choice(["stone_brick_stairs", "stone_brick_stairs", "mossy_stone_brick_stairs"]), "s")
            limpa(b, cx + dx, y + 1, z, cx + dx, y + 1, z)
        for s in (-1, 1):
            for yy in range(G + 9, y + 1):
                b.set(cx + s * 4, yy, z, pick(r, CLARA))
            b.stair(cx + s * 4, y + 1, z, "mossy_stone_brick_stairs", "s")
    # templo no topo
    ty = G + 15
    caixa(b, r, cx - 6, ty + 1, 15, cx + 6, ty + 1, 22, CLARA)
    caixa(b, r, cx - 4, ty + 2, 17, cx + 4, ty + 6, 22, ESCURA)
    for dx in (-4, -2, 2, 4):
        for y in range(ty + 2, ty + 6):
            b.set(cx + dx, y, 16, pick(r, CLARA))
    for dx in (-3, 0, 3):
        for y in range(ty + 2, ty + 5):
            b.set(cx + dx, y, 17, "black_concrete")
    for dx in range(-5, 6):
        for z in range(16, 24):
            b.set(cx + dx, ty + 6, z, pick(r, PEDRA))
        b.stair(cx + dx, ty + 6, 15, "stone_brick_stairs", "s", top=True)
    caixa(b, r, cx - 4, ty + 7, 17, cx + 4, ty + 8, 21, ESCURA)
    for dx in range(-5, 6, 2):
        b.set(cx + dx, ty + 7, 16, "mossy_stone_bricks")
        b.stair(cx + dx, ty + 8, 16, "stone_brick_stairs", "s")
    for dx in (-4, -1, 1, 4):
        b.set(cx + dx, ty + 9, 19, "mossy_cobblestone_wall")
    # fenda que parte a escadaria
    for i, dx in enumerate((-1, 0, 0, 1, 2, 2, 1, 2)):
        z, y = 9 + i, G + 9 + i
        for k in (0, 1) if i % 3 else (0,):
            limpa(b, cx + dx + k, y, z, cx + dx + k, y, z)
            b.set(cx + dx + k, y - 1, z, pick(r, {"deepslate": 1, "blackstone": 2}))
    # cabeça da fera: caixa saliente
    for dx in range(-6, 7):
        a = abs(dx)
        for y in range(G + 1, G + 11 - max(0, a - 4)):
            for z in range(5 if a < 6 else 6, 10):
                b.set(cx + dx, y, z, pick(r, CLARA if y > G + 5 else PEDRA))
    for s in (-1, 1):
        b.stair(cx + s * 6, G + 9, 5, "stone_brick_stairs", "w" if s > 0 else "e")
        # sobrancelhas e olhos fundos
        for dx in (2, 3, 4):
            b.set(cx + s * dx, G + 8, 5, "black_concrete" if dx < 4 else "deepslate_tiles")
            b.stair(cx + s * dx, G + 9, 4, "mossy_stone_brick_stairs", "s", top=True)
            b.slab(cx + s * dx, G + 10, 4, "stone_brick_slab")
        b.stair(cx + s * 5, G + 8, 4, "stone_brick_stairs", "s", top=True)
        b.stair(cx + s * 1, G + 8, 4, "stone_brick_stairs", "w" if s > 0 else "e", top=True)
        # mandíbulas laterais e presas
        for y in range(G + 1, G + 7):
            b.set(cx + s * 3, y, 4, pick(r, CLARA))
        b.stair(cx + s * 4, G + 1, 4, "stone_brick_stairs", "w" if s > 0 else "e")
        b.stair(cx + s * 4, G + 6, 4, "stone_brick_stairs", "w" if s > 0 else "e", top=True)
        b.set(cx + s * 3, G + 1, 3, "calcite")
        b.set(cx + s * 3, G + 2, 3, "diorite_wall")
    # focinho e lábio superior com dentes
    for dx in range(-2, 3):
        b.set(cx + dx, G + 7, 4, pick(r, CLARA))
        b.stair(cx + dx, G + 8, 3 if abs(dx) < 2 else 4, "stone_brick_stairs", "s")
        b.stair(cx + dx, G + 6, 3, "stone_brick_stairs", "s", top=True) if abs(dx) == 2 else None
        b.set(cx + dx, G + 7, 3, "stone_bricks" if dx else "chiseled_stone_bricks")
    for s in (-1, 1):
        b.set(cx + s, G + 8, 3, "polished_blackstone_bricks")   # narinas
    for dx in range(-4, 5):
        if abs(dx) > 2:
            b.set(cx + dx, G + 6, 4, pick(r, PEDRA))
            b.set(cx + dx, G + 7, 4, pick(r, PEDRA))
        else:
            b.set(cx + dx, G + 6, 4, pick(r, CLARA))
    for dx, m in ((-2, "diorite_wall"), (-1, None), (0, "diorite_wall"), (1, None), (2, "diorite_wall")):
        b.stair(cx + dx, G + 5, 4, "smooth_quartz_stairs" if m else "diorite_stairs", "s", top=True)
    for s in (-1, 1):
        b.set(cx + s * 2, G + 4, 4, "diorite_wall")
    for dx in range(-6, 7):
        if r.random() < .55:
            put(b, cx + dx, G + 11 - max(0, abs(dx) - 4), 6 + r.randint(0, 2), "moss_carpet")
    # raízes gigantes
    raiz_gigante(b, r, [(10, 20), (8, 15), (10, 12), (8, 9), (8, 5), (10, 2), (10, 0)], 1.35)
    raiz_gigante(b, r, [(12, 18), (9, 13), (5, 10), (4, 6), (2, 4)], 1.0)
    raiz_gigante(b, r, [(19, 17), (21, 13), (21, 9), (23, 7), (23, 4), (24, 2)], 1.25)
    raiz_gigante(b, r, [(22, 24), (25, 17), (26, 11), (28, 7)], 1.0)
    raiz_gigante(b, r, [(7, 26), (5, 19), (2, 15), (1, 11)], 1.0)
    # estátuas quebradas e escombros
    estatua(b, r, 3, 3, False)
    estatua(b, r, 27, 3, True)
    escombro(b, r, 6, 1)
    escombro(b, r, 24, 1)
    # escadaria: poço descendo para dentro da boca
    poco(b, r, PEDRA, {"deepslate_tiles": 2, "deepslate_bricks": 2, "mossy_cobblestone": 1}, "deepslate_brick_stairs")
    for z in range(3, zp + 1):                      # soleira da porta até a face do focinho
        limpa(b, cx - 2, G + 1, z, cx + 2, G + 4, z)
        caixa(b, r, cx - 2, G, z, cx + 2, G, z, {"stone_bricks": 2, "mossy_stone_bricks": 1, "sculk": 1})
    for z in (5, 6, 7):
        limpa(b, cx - 1, G + 5, z, cx + 1, G + 5, z)
    for s in (-1, 1):
        b.set(cx + s * 2, G + 1, 3, "calcite")      # presas de baixo
        b.set(cx + s * 2, G + 2, 3, "diorite_wall")
        for y in (G - 1, G + 1):                     # sculk e brilho fraco no interior
            b.set(cx + s * 3, y, zp + 2, "sculk")
        b.set(cx + s * 3, 3, cz, "shroomlight")
        b.set(cx + s * 3, 4, cz - 4, "shroomlight")
    b.set(cx, 3, cz + 3, "shroomlight")
    # escadaria de entrada em lajes largas
    for z in range(0, 3):
        for dx in range(-4, 5):
            b.set(cx + dx, G, z, pick(r, {"mossy_stone_bricks": 3, "stone_bricks": 2, "sculk": 1, "mossy_cobblestone": 1}))
        limpa(b, cx - 2, G + 1, z, cx + 2, G + 4, z)
    for z in (1, 2):
        for s in (-1, 1):
            b.set(cx + s * 4, G + 1, z, "mossy_stone_brick_wall")
    for s in (-1, 1):
        for dx, dz in ((4, 3), (5, 4), (5, 3), (6, 4), (4, 2), (7, 6)):
            put(b, cx + s * dx, G, dz, "sculk")
            if (dx + dz) % 2 and vazio(b, cx + s * dx, G + 1, dz):
                put(b, cx + s * dx, G + 1, dz, "sculk")
    cipos(b, r, 55, (0, G + 2, 0, 30, G + 25, 30), 6, "s")
    cipos(b, r, 22, (0, G + 2, 0, 30, G + 25, 30), 5, "ew")
    # focinho avançado sobre a boca, com o dorso do nariz
    for dx in range(-2, 3):
        b.set(cx + dx, G + 7, 2, pick(r, CLARA))
        b.stair(cx + dx, G + 8, 2, "stone_brick_stairs", "s")
    for dx in (-1, 0, 1):
        b.set(cx + dx, G + 8, 3, pick(r, CLARA))
        b.stair(cx + dx, G + 9, 3, "mossy_stone_brick_stairs", "s")
    b.set(cx - 1, G + 8, 2, "polished_blackstone_bricks"); b.set(cx + 1, G + 8, 2, "polished_blackstone_bricks")
    # boca: nada na frente dela (nem cipó), presas claras em cima e embaixo
    for x in range(cx - 6, cx + 7):
        for y in range(G + 1, G + 12):
            for z in range(0, 6):
                if b.get(x, y, z) == "minecraft:vine":
                    del b.b[x, y, z]
    limpa(b, cx - 2, G + 1, 0, cx + 2, G + 5, zp)
    for s_ in (-1, 1):
        b.set(cx + s_ * 2, G + 1, 3, "calcite"); b.set(cx + s_ * 2, G + 2, 3, "diorite_wall")
        b.set(cx + s_ * 2, G + 5, 3, "calcite"); b.set(cx + s_ * 2, G + 4, 3, "diorite_wall")
        b.stair(cx + s_ * 1, G + 5, 3, "smooth_quartz_stairs", "w" if s_ > 0 else "e", top=True)
        b.set(cx + s_ * 3, G + 3, 3, pick(r, CLARA))
    b.stair(cx, G + 5, 3, "diorite_stairs", "s", top=True)
    b.set(cx, G + 6, 3, pick(r, ESCURA))
    for dx in (-2, -1, 1, 2):
        b.set(cx + dx, G + 6, 3, pick(r, PEDRA))
    # garganta escura: paredes internas acima do chão em pedra funda
    for z in range(5, cz - 1):
        for y in range(G + 1, G + 7):
            for x in (cx - 3, cx + 3):
                if (x, y, z) in b.b and b.get(x, y, z) != AIR:
                    b.set(x, y, z, pick(r, ESCURA))
    for dx in range(-2, 3):
        for y in range(G + 1, G + 6):
            if b.get(cx + dx, y, cz - 2) not in (None, AIR):
                b.set(cx + dx, y, cz - 2, "black_concrete")
    fundo = {"deepslate_bricks": 2, "blackstone": 2, "cobbled_deepslate": 1}
    for x in range(cx - 3, cx + 4):
        for y in range(G, G + 6):
            for z in range(6, cz - 1):
                n = b.get(x, y, z)
                if cheio(n) and n not in ("minecraft:sculk", "minecraft:calcite", "minecraft:black_concrete") and (abs(x - cx) == 3 or y > G + 1):
                    if any(b.get(*q) == AIR for q in ((x, y - 1, z), (x - 1, y, z), (x + 1, y, z))):
                        b.set(x, y, z, pick(r, fundo))
    for x, y, z in [(x, G + 10, 2) for x in (2, 4)]:          # olhos do ídolo inteiro
        b.set(x, y, z, "polished_blackstone_bricks")
    return finalizar(b)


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


TUDO = [piramide, arvore, arvore_baixa]
PROPS = [("templo_selva_arvore", -20, -12, 0, 0), ("templo_selva_arvore", 20, -10, 1, 0), ("templo_selva_arvore_baixa", -20, 1, 2, 0),
         ("templo_selva_arvore_baixa", 20, 3, 3, 0), ("templo_selva_arvore", -20, 14, 1, 0), ("templo_selva_arvore", 20, 16, 2, 0),
         ("templo_selva_arvore", -10, 20, 3, 0), ("templo_selva_arvore", 9, 20, 0, 0), ("templo_selva_arvore_baixa", 0, 20, 1, 0)]
SOLO = {"moss_block": 10, "grass_block": 8, "podzol": 5, "mossy_cobblestone": 2, "coarse_dirt": 2}
TRILHA = [((-1, -23), (-1, -16), "mossy_cobblestone")]
NOTAS = "Pirâmide com a boca da fera em -z; selva fechada em volta (árvores com cipós). Peça principal com dy -6 (poço no centro)."
GUARDAS = [(9, G + 1, 1), (21, G + 1, 1)]

if __name__ == "__main__":
    import templo_selva as mod
    sys.exit(0 if gerar(mod, "templo_selva", mod.piramide, PROPS, SOLO, TRILHA, NOTAS, GUARDAS, (0, 12, (78, 108, 92))) else 1)
