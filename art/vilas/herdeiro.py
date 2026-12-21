"""Vila Herdeiro (docs/concept/ref_raw/herdeiro_village_1.webp): forja-moinho, casas de pedra e madeira, celeiro,
poço e adereços da praça.

Porta voltada para z = 0 (a entrada livre fica em x = largura//2, z = 0; a parede vem logo atrás). y = 0 é o piso.
Rodar: /usr/bin/python3 art/vilas/herdeiro.py
"""
import json, math, random, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "addon/scripts"))
from vila_kit import Build, girar, render, sheet, ROOT
from PIL import Image, ImageDraw

AIR = "minecraft:air"
P = "herdeiro_"
CHESTS, DOORS = {}, {}  # nome -> posição do baú / z da parede da entrada
NPC = ("mercador", "mestre", "missoes", "guarda", "morador1", "morador2")

PEDRA = {"cobblestone": 7, "andesite": 2, "mossy_cobblestone": 2, "stone": 1}
TIJOLO = {"stone_bricks": 6, "cobblestone": 3, "cracked_stone_bricks": 2, "mossy_stone_bricks": 1}
REBOCO = {"calcite": 8, "diorite": 1, "white_terracotta": 1}
PISO = {"spruce_planks": 6, "oak_planks": 2, "dark_oak_planks": 1}
TABUA = {"spruce_planks": 6, "oak_planks": 2, "stripped_spruce_wood": 1}
TELHA = {"spruce": 40, "dark_oak": 1}
TERRA = {"coarse_dirt": 2, "grass_path": 3, "dirt_with_roots": 1}


# ------------------------------------------------------------------ utilidades
def pick(r, pesos):
    return r.choices(list(pesos), list(pesos.values()))[0]


def put(b, r, x, y, z, pesos):
    b.set(x, y, z, pick(r, pesos))


def log(b, x, y, z, kind="spruce_log", axis="y"):
    b.set(x, y, z, kind, pillar_axis=axis)


def vazio(b, x0, y0, z0, x1, y1, z1):
    """ar explícito sem sobrescrever o que já foi desenhado"""
    for x in range(x0, x1 + 1):
        for y in range(y0, y1 + 1):
            for z in range(z0, z1 + 1):
                if (x, y, z) not in b.b:
                    b.set(x, y, z, "air")


def cerca(b, pontos, y=1, m="spruce_fence"):
    for x, z in pontos:
        b.set(x, y, z, m)


def lanterna(b, x, y, z, pendurada=False):
    b.set(x, y, z, "lantern", hanging=pendurada)


def barril(b, x, y, z, face=1):
    b.set(x, y, z, "barrel", facing_direction=face)


def feno(b, x, y, z, ax="y"):
    b.set(x, y, z, "hay_block", pillar_axis=ax)


def bau(b, x, y, z, face):
    b.set(x, y, z, "chest", **{"minecraft:cardinal_direction": face})
    CHESTS[b.name] = (x, y, z)


def fogo(b, x, y, z):
    b.set(x, y, z, "campfire", extinguished=False, **{"minecraft:cardinal_direction": "south"})


def escada(b, r, x, y, z, alto, pesos=TELHA, top=False):
    b.stair(x, y, z, pick(r, pesos) + "_stairs", alto, top)


def mato(b, r, pontos, flores=0.12):
    """capim e flores ao pé das paredes"""
    for x, z in pontos:
        if 0 <= x < b.size[0] and 0 <= z < b.size[2] and (x, 1, z) not in b.b and b.get(x, 0, z) in (None, "minecraft:grass_block"):
            b.set(x, 0, z, "grass_block")
            b.set(x, 1, z, r.choice(["dandelion", "poppy", "oxeye_daisy"]) if r.random() < flores else r.choice(["short_grass", "short_grass", "fern"]))


# ------------------------------------------------------------------ peças de casa
def telhado(b, r, eixo, a0, a1, t0, t1, ye, beiral=1, telha=TELHA, musgo=0.0, borda=("dark_oak", "dark_oak")):
    """duas águas. eixo = direção da cumeeira; a0..a1 = paredes no vão; t0..t1 = paredes ao longo da cumeeira.
    ye = altura do beiral (uma célula para fora da parede)"""
    lo, hi = ("s", "n") if eixo == "x" else ("e", "w")
    pos = (lambda s, t, y: (t, y, s)) if eixo == "x" else (lambda s, t, y: (s, y, t))
    s0, s1 = a0 - 1, a1 + 1
    i = 0
    while s0 + i <= s1 - i:
        y = ye + i
        for t in range(t0 - beiral, t1 + beiral + 1):
            ponta = t in (t0 - beiral, t1 + beiral)
            pesos = {borda[0]: 1} if ponta else telha
            if s0 + i == s1 - i:  # cumeeira
                b.set(*pos(s0 + i, t, y), pick(r, {"dark_oak_planks": 1} if ponta else {"spruce_planks": 4, "dark_oak_planks": 1}))
                if y + 1 < b.size[1]:
                    b.slab(*pos(s0 + i, t, y + 1), "dark_oak_slab" if ponta else "spruce_slab")
                continue
            for s, alto in ((s0 + i, lo), (s1 - i, hi)):
                m = pick(r, pesos)
                if i == 0:
                    m = "dark_oak"
                if musgo and not ponta and i and r.random() < musgo:
                    m = "mossy_cobblestone"
                b.stair(*pos(s, t, y), m + "_stairs", alto)
        i += 1
    return ye + i  # primeira camada livre acima


def empena(b, r, eixo, a0, a1, t, base, ye, plaster=REBOCO, poste=True):
    """triângulo de reboco com montantes entre a viga (base) e o telhado"""
    pos = (lambda s, y: (t, y, s)) if eixo == "x" else (lambda s, y: (s, y, t))
    meio = (a0 + a1) / 2
    for s in range(a0, a1 + 1):
        topo = ye + min(s - (a0 - 1), (a1 + 1) - s)  # y da telha nesta coluna
        for y in range(base + 1, topo):
            if (poste and abs(s - meio) < .6) or s in (a0, a1):
                log(b, *pos(s, y))
            else:
                put(b, r, *pos(s, y), plaster)


def paredes(b, r, x0, z0, x1, z1, h=4, pedra=PEDRA, postes=()):
    """baldrame de pedra até h-1, viga de toras em h, esteios nos cantos; piso de tábuas"""
    for x in range(x0, x1 + 1):
        for z in range(z0, z1 + 1):
            canto = x in (x0, x1) and z in (z0, z1)
            if x in (x0, x1) or z in (z0, z1):
                put(b, r, x, 0, z, pedra)
                for y in range(1, h):
                    if canto or (x, z) in postes:
                        log(b, x, y, z)
                    else:
                        put(b, r, x, y, z, pedra)
                if canto:
                    log(b, x, h, z)
                else:
                    log(b, x, h, z, "spruce_log" if z in (z0, z1) else "dark_oak_log", "x" if z in (z0, z1) else "z")
            else:
                put(b, r, x, 0, z, PISO)


def porta(b, x, z):
    for y in (1, 2):
        b.set(x, y, z, "air")
    b.set(x, 0, z, "spruce_planks")


def janela(b, x, y, z, fora=None, caixa=False):
    """vidraça âmbar; fora = (dx, dz) para o peitoril de alçapão"""
    b.set(x, y, z, "orange_stained_glass_pane")
    if fora and caixa:
        q = (x + fora[0], y - 1, z + fora[1])
        if q not in b.b:
            b.set(*q, "spruce_trapdoor", direction=0, open_bit=False, upside_down_bit=True)


def chamine(b, r, x, z, topo, base=1, pedra=PEDRA):
    """coluna de pedra com fogueira no alto (fumaça de verdade) e coroa de alçapões"""
    for y in range(base, topo):
        put(b, r, x, y, z, pedra)
    fogo(b, x, topo, z)
    for dx, dz, d in ((1, 0, 0), (-1, 0, 1), (0, 1, 2), (0, -1, 3)):
        q = (x + dx, topo, z + dz)
        if q not in b.b and 0 <= q[0] < b.size[0] and 0 <= q[2] < b.size[2]:
            b.set(*q, "spruce_trapdoor", direction=d, open_bit=True, upside_down_bit=False)


def olhos(b, t, zs, y=6):
    """janelinhas acesas na empena lateral (cumeeira em x)"""
    for z in zs:
        janela(b, t, y, z)
        b.set(t + (1 if t < b.size[0] // 2 else -1), y, z, "shroomlight")


def mansarda(b, r, u, z0, ye):
    """janela de telhado na água da frente (cumeeira em x), com telhadinho próprio"""
    for dz, y in ((0, ye + 1), (1, ye + 2), (0, ye + 2), (-1, ye + 3)):
        for dx in (-1, 0, 1):
            b.b.pop((u + dx, y, z0 + dz), None)
    for dx in (-1, 1):
        for y in (ye + 1, ye + 2):
            log(b, u + dx, y, z0)
        b.set(u + dx, ye + 2, z0 + 1, "spruce_planks")
    janela(b, u, ye + 1, z0)
    janela(b, u, ye + 2, z0)
    b.set(u, ye + 1, z0 + 1, "shroomlight")
    b.set(u, ye + 2, z0 + 1, "shroomlight")
    for dz in range(-1, 3):
        y = ye + 3
        b.stair(u - 1, y, z0 + dz, ("dark_oak" if dz == -1 else "spruce") + "_stairs", "e")
        b.stair(u + 1, y, z0 + dz, ("dark_oak" if dz == -1 else "spruce") + "_stairs", "w")
        b.set(u, y, z0 + dz, "dark_oak_planks" if dz == -1 else "spruce_planks")
        if y + 1 < b.size[1]:
            b.slab(u, y + 1, z0 + dz, "spruce_slab")


def entrada(b, r, cx, zp):
    """soleira livre: caminho do z=0 até a porta"""
    DOORS[b.name] = zp
    porta(b, cx, zp)
    for z in range(0, zp):
        put(b, r, cx, 0, z, {"grass_path": 1})
        for y in (1, 2):
            b.set(cx, y, z, "air")


def finalizar(b):
    """piso sob o que está em y=1; liga cercas, muros e vidraças (a estrutura não recalcula sozinha)"""
    for (x, y, z), (n, _) in list(b.b.items()):
        if y == 1 and n != AIR and b.get(x, 0, z) in (None, AIR):
            b.set(x, 0, z, "grass_block")
    lados = {"north": (0, -1), "south": (0, 1), "east": (1, 0), "west": (-1, 0)}
    liga = ("_log", "cobblestone", "andesite", "planks", "stone", "bricks", "calcite", "diorite", "_wood", "terracotta", "hay_block")
    for (x, y, z), (n, _) in sorted(b.b.items()):
        ce, mu, vi = n.endswith("_fence"), n.endswith("_wall"), n.endswith("_pane")
        if not (ce or mu or vi):
            continue
        con = {}
        for nome, (dx, dz) in lados.items():
            m = b.get(x + dx, y, z + dz) or AIR
            cheio = not any(k in m for k in ("stairs", "slab", "carpet", "trapdoor")) and any(m.endswith(k) or (k in m and not m.endswith(("_wall", "_fence"))) for k in liga)
            ok = cheio or (ce and m.endswith("_fence")) or (mu and m.endswith("_wall")) or (vi and m.endswith("_pane"))
            if mu:
                con["wall_connection_type_" + nome] = "short" if ok else "none"
            else:
                con["minecraft:connection_" + nome] = ok
        if mu:
            con["wall_post_bit"] = True
        b.set(x, y, z, n, **con)
    return b


# ------------------------------------------------------------------ forja-moinho (marco)
def forja_moinho():
    r = random.Random(11)
    b = Build(P + "forja_moinho", 17, 26, 17)
    cx = 8
    x0, x1, z0, z1 = 5, 11, 5, 11
    # --- torre de pedra
    for x in range(x0, x1 + 1):
        for z in range(z0, z1 + 1):
            borda = x in (x0, x1) or z in (z0, z1)
            put(b, r, x, 0, z, PEDRA if borda else TIJOLO)
            if borda:
                for y in range(1, 7):
                    put(b, r, x, y, z, PEDRA if y > 1 else TIJOLO)
    for x, z in ((x0 - 1, z0 - 1), (x1 + 1, z0 - 1), (x1 + 1, z1 + 1)):  # contrafortes
        for y in (0, 1):
            put(b, r, x, y, z, PEDRA)
        put(b, r, x, 2, z, {"cobblestone_wall": 1})
    for x in (x0, x1):  # pés alargados
        b.stair(x, 1, z0 - 1, "stone_stairs", "s")
    b.stair(x1 + 1, 1, 7, "stone_stairs", "w")
    b.stair(x1 + 1, 1, 9, "mossy_cobblestone_stairs", "w")
    # porta em arco com brasa dentro
    for x in (7, 8, 9):
        for y in (1, 2):
            b.set(x, y, z0, "air")
    b.set(8, 3, z0, "air")
    b.stair(7, 3, z0, "stone_brick_stairs", "w", top=True)
    b.stair(9, 3, z0, "stone_brick_stairs", "e", top=True)
    for x in (7, 8, 9):
        put(b, r, x, 4, z0, {"stone_bricks": 1})
    fogo(b, 8, 1, 9)
    b.set(7, 1, 9, "blast_furnace", **{"minecraft:cardinal_direction": "north"})
    b.set(9, 1, 9, "smoker", **{"minecraft:cardinal_direction": "north"})
    for p in ((7, 2, 9), (9, 2, 9), (8, 3, 9), (7, 3, 9), (9, 3, 9)):
        put(b, r, *p, TIJOLO)
    lanterna(b, 7, 3, 6, True)
    log(b, 7, 4, 6, axis="z")
    for x, y in ((6, 4), (10, 4), (10, 2)):
        janela(b, x, y, z0)
    for y in (3,):
        janela(b, x1, y, 7)
        janela(b, x1, y, 9)
    lanterna(b, 6, 2, z0 - 1, False)
    barril(b, 6, 1, z0 - 1)
    # --- cinta de toras com topos claros
    for x in range(x0 - 1, x1 + 2):
        for z in range(z0 - 1, z1 + 2):
            if x in (x0 - 1, x1 + 1) or z in (z0 - 1, z1 + 1):
                log(b, x, 7, z, "spruce_log", "x" if z in (z0 - 1, z1 + 1) else "z")
            else:
                put(b, r, x, 7, z, PISO)
    for x in (x0 - 2, x0 - 1, cx, x1 + 1, x1 + 2):
        log(b, x, 7, z0 - 1, "stripped_oak_log", "z" if x0 - 1 <= x <= x1 + 1 else "x")
    for x in (x0 - 1, x1 + 1):
        log(b, x, 7, z0 - 2, "stripped_oak_log", "z")
        log(b, x, 7, z1 + 2, "stripped_oak_log", "z")
        b.stair(x, 6, z0 - 2, "spruce_stairs", "s", top=True)
    for x in range(x0, x1 + 1, 2):
        b.stair(x, 6, z0 - 1, "spruce_stairs", "s", top=True)
    # --- sobrado de madeira (enxaimel)
    for x in range(x0, x1 + 1):
        for z in range(z0, z1 + 1):
            if not (x in (x0, x1) or z in (z0, z1)):
                continue
            for y in range(8, 15):
                if x in (x0, x1) and z in (z0, z1):
                    log(b, x, y, z)
                elif y == 14:
                    log(b, x, y, z, "dark_oak_log", "x" if z in (z0, z1) else "z")
                elif (x in (x0, x1) and z == 8) or (z in (z0, z1) and x in (7, 9)):
                    log(b, x, y, z, "dark_oak_log")
                else:
                    put(b, r, x, y, z, TABUA)
    for z in (z0, z1):
        janela(b, 8, 9, z)
        janela(b, 8, 10, z)
    for z in (7, 9):
        janela(b, x1, 10, z)
    b.set(8, 9, z0 + 1, "shroomlight")
    log(b, 8, 8, z0 + 1, axis="y")
    b.set(10, 10, 9, "shroomlight")
    # --- telhado alto, com musgo, e empenas de madeira
    telhado(b, r, "z", x0, x1, z0, z1, 14, musgo=.3)
    for z in (z0, z1):
        empena(b, r, "z", x0, x1, z, 14, 14, plaster=TABUA)
        for y in (15, 16):
            janela(b, 8, y, z)
    b.set(8, 15, z0 + 1, "shroomlight")
    # --- galpão da forja à direita da imagem (x baixo)
    for x in range(0, x0):
        for z in range(3, 14):
            put(b, r, x, 0, z, {"cobblestone": 3, "andesite": 2, "stone_bricks": 2, "coarse_dirt": 1})
    for x, z in ((0, 3), (0, 12)):
        for y in (1, 2, 3):
            log(b, x, y, z, "spruce_log")
    for z in range(3, 13):
        log(b, 0, 4, z, "dark_oak_log", "z")
    for x in (1, 2, 3, 4):
        log(b, x, 4, 3, "spruce_log", "x")
        log(b, x, 4, 12, "spruce_log", "x")
        log(b, x, 5, 12, "spruce_log", "x") if x > 2 else None
    for z in range(2, 14):  # água inclinada encostada na torre
        for i, (x, y) in enumerate(((0, 4), (1, 5), (2, 5), (3, 6), (4, 6))):
            ponta = z in (2, 13)
            if x in (2, 4):
                b.slab(x, y, z, "dark_oak_slab" if ponta else "spruce_slab", top=True) if x == 2 else b.slab(x, y, z, "spruce_slab", top=True)
            else:
                b.stair(x, y, z, ("dark_oak" if ponta else r.choice(["spruce", "spruce", "mossy_cobblestone"])) + "_stairs", "e")
    for z in range(5, 12):  # fundo: mureta de pedra
        put(b, r, 0, 1, z, PEDRA)
    for z in (9, 10, 11, 12):
        for y in (1, 2, 3):
            if (2, y, z) not in b.b:
                put(b, r, 2, y, 12, PEDRA)
    for x in (3, 4):
        for y in (1, 2, 3):
            put(b, r, x, y, 12, PEDRA)
    b.set(4, 1, 11, "blast_furnace", **{"minecraft:cardinal_direction": "north"})
    fogo(b, 3, 1, 11)
    for x, z in ((3, 6), (4, 6)):  # fornalha aberta, brasa virada para a praça
        put(b, r, x, 1, z, TIJOLO)
    fogo(b, 3, 2, 6)
    put(b, r, 4, 2, 6, TIJOLO)
    put(b, r, 4, 3, 6, TIJOLO)
    b.set(2, 1, 11, "smoker", **{"minecraft:cardinal_direction": "north"})
    b.set(2, 1, 7, "anvil", **{"minecraft:cardinal_direction": "east"})
    b.set(2, 1, 9, "cauldron", cauldron_liquid="water", fill_level=0)
    b.set(4, 1, 7, "smithing_table")
    b.set(4, 1, 8, "grindstone", attachment="standing", direction=1)
    barril(b, 4, 1, 4)
    b.set(2, 1, 3, "cobblestone_wall")
    b.set(1, 1, 5, "stonecutter_block", **{"minecraft:cardinal_direction": "north"})
    lanterna(b, 1, 3, 4, True)
    log(b, 1, 4, 4, "spruce_log", "x")
    # --- chaminé
    for y in range(1, 23):
        for x, z in ((3, 9), (4, 9), (3, 10), (4, 10)):
            if y < 20 or (x, z) in ((4, 9), (4, 10)):
                put(b, r, x, y, z, PEDRA)
    for z in (9, 10):
        fogo(b, 4, 23, z)
        b.set(3, 23, z, "spruce_trapdoor", direction=1, open_bit=True, upside_down_bit=False)
        b.set(5, 23, z, "spruce_trapdoor", direction=0, open_bit=True, upside_down_bit=False)
        b.set(3, 20, z, "cobblestone_wall")
    for x in (4,):
        b.set(x, 23, 8, "spruce_trapdoor", direction=3, open_bit=True, upside_down_bit=False)
        b.set(x, 23, 11, "spruce_trapdoor", direction=2, open_bit=True, upside_down_bit=False)
    # --- pás: cubo na frente da empena, braços escuros, velas claras e ripas
    hx, hy, hz = 9, 16, 2
    log(b, hx, hy, hz, "stripped_oak_log", "z")
    log(b, hx, hy, 3, "dark_oak_log", "z")
    log(b, hx, hy, 4, "dark_oak_log", "z")
    for (sx, sy), (ox, oy) in (((1, 1), (-1, 0)), ((-1, 1), (0, -1)), ((-1, -1), (1, 0)), ((1, -1), (0, 1))):
        for i in range(1, 8):
            x, y = hx + sx * i, hy + sy * i
            b.set(x, y, hz, "dark_oak_planks")
            b.set(x + ox, y + oy, hz, "birch_planks" if i >= 3 else "dark_oak_planks")  # o 2º liga a diagonal
            if i >= 3:
                b.set(x + 2 * ox, y + 2 * oy, hz, "oak_planks" if i % 2 else "birch_planks")
                if i % 2:
                    b.set(x + 3 * ox, y + 3 * oy, hz, "spruce_fence")
    # --- caixotes e lenha na frente
    for x, z, y in ((12, 3, 1), (13, 3, 1), (13, 4, 1), (13, 3, 2), (4, 2, 1), (5, 2, 1)):
        barril(b, x, y, z, 1 if y == 2 or x != 4 else 3)
    feno(b, 14, 1, 7)
    feno(b, 14, 1, 8, "z")
    feno(b, 14, 2, 7, "x")
    for z in range(11, 14):  # lenha empilhada
        for y in (1, 2):
            log(b, 13, y, z, "spruce_log", "x")
            if y == 1:
                log(b, 14, y, z, "oak_log", "x")
    for x in range(4, 13):
        for z in range(1, 5):
            if (x, 0, z) not in b.b and r.random() < .7 - abs(x - 8) * .08:
                put(b, r, x, 0, z, TERRA)
    vazio(b, x0 + 1, 1, z0 + 1, x1 - 1, 6, z1 - 1)
    vazio(b, 2, 1, 5, 4, 3, 8)
    mato(b, r, [(x, z) for x in (13, 14, 15) for z in (5, 6, 9, 10, 14)] + [(x, 14) for x in range(1, 13, 2)] + [(x, 13) for x in (5, 8, 11)])
    return finalizar(b)


# ------------------------------------------------------------------ casas
def casa_missoes():
    """casa grande de mansarda (frente esquerda do concept) com quadro de avisos e posto de vigia do portão"""
    r = random.Random(21)
    b = Build(P + "casa_missoes", 13, 11, 11)
    cx, x0, x1, z0, z1 = 6, 1, 11, 2, 8
    paredes(b, r, x0, z0, x1, z1)
    telhado(b, r, "x", z0, z1, x0, x1, 4)
    for t in (x0, x1):
        empena(b, r, "x", z0, z1, t, 4, 4)
    mansarda(b, r, 4, z0, 4)
    for t in (x0, x1):
        olhos(b, t, (4, 6))
    entrada(b, r, cx, z0)
    for x in (3, 9):
        janela(b, x, 2, z0, (0, -1))
    janela(b, 4, 2, z1, (0, 1), True)
    janela(b, 8, 2, z1, (0, 1), True)
    for t in (x0, x1):
        for z in (4, 6):
            janela(b, t, 2, z, (-1 if t == x0 else 1, 0))
    lanterna(b, cx + 1, 3, z0 - 1, True)
    # quadro de avisos: dois esteios, painel claro e beiral, do lado da porta
    for x in (8, 11):
        for y in (1, 2, 3):
            log(b, x, y, 0) if y < 3 else b.slab(x, y, 0, "dark_oak_slab")
    for x in (9, 10):
        b.set(x, 1, 0, "spruce_fence")
        log(b, x, 2, 0, "stripped_birch_log", "z")
        b.slab(x, 3, 0, "spruce_slab")
    b.set(1, 1, 0, "spruce_fence")  # tocha de vigia
    b.set(1, 2, 0, "spruce_fence")
    lanterna(b, 1, 3, 0)
    barril(b, 2, 1, 1)
    for z in range(1, 11):  # quintal cercado
        b.set(0, 1, z, "spruce_fence")
    for x in range(1, 12):
        b.set(x, 1, 10, "spruce_fence")
    lanterna(b, 0, 2, 10)
    # interior: mesa de missões
    b.set(3, 1, 5, "cartography_table")
    b.set(2, 1, 5, "crafting_table")
    for x in (2, 3):
        b.set(x, 1, 7, "bookshelf")
    lanterna(b, 2, 2, 7)
    bau(b, 9, 1, 7, "north")
    barril(b, 10, 1, 7)
    lanterna(b, 10, 2, 7)
    barril(b, 10, 1, 3)
    for x in (5, 6, 7):
        b.set(x, 1, 5, "red_carpet")
    vazio(b, x0 + 1, 1, z0 + 1, x1 - 1, 4, z1 - 1)
    mato(b, r, [(12, z) for z in (2, 3, 5, 7, 8)] + [(x, 9) for x in range(1, 12, 2)])
    return finalizar(b)


def casa_mercador():
    """loja: casa de duas águas com alpendre listrado, balcões e mercadoria (frente direita do concept)"""
    r = random.Random(31)
    b = Build(P + "casa_mercador", 13, 11, 11)
    cx, x0, x1, z0, z1 = 6, 2, 10, 3, 9
    paredes(b, r, x0, z0, x1, z1)
    telhado(b, r, "x", z0, z1, x0, x1, 4)
    for t in (x0, x1):
        empena(b, r, "x", z0, z1, t, 4, 4)
        janela(b, t, 2, 5)
        janela(b, t, 2, 7)
        olhos(b, t, (5, 7))
    entrada(b, r, cx, z0)
    for x in (3, 4, 8, 9):  # vitrine larga
        janela(b, x, 2, z0)
    janela(b, cx - 2, 2, z1, (0, 1), True)
    janela(b, cx + 2, 2, z1, (0, 1), True)
    lanterna(b, cx + 1, 3, z0 - 1, True)
    # alpendre: toldo listrado sobre postes
    for x in range(1, 12):
        m = "mangrove" if x % 2 else "birch"
        b.slab(x, 3, 0, m + "_slab")
        b.slab(x, 3, 1, m + "_slab", top=True)
        if x in (1, 11):
            b.slab(x, 3, 2, m + "_slab", top=True)
    for x in (1, 11):
        for y in (1, 2):
            b.set(x, y, 0, "spruce_fence")
    # balcões com mercadoria
    for x in (2, 3, 4):
        b.slab(x, 1, 1, "spruce_slab", top=True)
    barril(b, 2, 1, 1)
    b.set(3, 2, 1, "decorated_pot", direction=0)
    b.set(4, 2, 1, "candle", candles=2, lit=True)
    barril(b, 8, 1, 1)
    b.set(9, 1, 1, "composter", composter_fill_level=8)
    b.set(10, 1, 1, "pumpkin", **{"minecraft:cardinal_direction": "north"})
    b.set(8, 2, 1, "melon_block")
    # alpendre lateral cercado, com caixotes
    for z in range(3, 10):
        b.set(12, 1, z, "spruce_fence")
    b.set(11, 1, 9, "spruce_fence")
    barril(b, 11, 1, 4)
    barril(b, 11, 1, 5, 4)
    barril(b, 11, 2, 4)
    feno(b, 11, 1, 7)
    feno(b, 0, 1, 7, "z")
    barril(b, 0, 1, 5)
    barril(b, 1, 1, 6, 4)
    # interior
    for z in (5, 6, 7):
        b.slab(4, 1, z, "spruce_slab", top=True)
    barril(b, 4, 1, 4)
    lanterna(b, 4, 2, 4)
    for x in (3, 4):
        barril(b, x, 1, 8, 2)
    barril(b, 3, 2, 8, 2)
    b.set(9, 1, 8, "loom", direction=2)
    lanterna(b, 9, 2, 8)
    bau(b, 9, 1, 6, "west")
    vazio(b, x0 + 1, 1, z0 + 1, x1 - 1, 4, z1 - 1)
    mato(b, r, [(x, 10) for x in range(1, 12, 2)] + [(0, 2), (0, 9), (1, 4), (12, 2)])
    return finalizar(b)


def casa_mestre():
    """planta em L: corpo com cumeeira em x e ala com empena para a frente; chaminé, mapas e livros"""
    r = random.Random(41)
    b = Build(P + "casa_mestre", 13, 12, 11)
    cx, x0, x1, z0, z1 = 6, 1, 11, 3, 9
    paredes(b, r, x0, z0, x1, z1)
    telhado(b, r, "x", z0, z1, x0, x1, 4)
    for t in (x0, x1):
        empena(b, r, "x", z0, z1, t, 4, 4)
    # ala
    paredes(b, r, 7, 1, 11, z0)
    for x in (8, 9, 10):  # abre a ala para o salão
        for y in (1, 2, 3):
            b.set(x, y, z0, "air")
        put(b, r, x, 0, z0, PISO)
    telhado(b, r, "z", 7, 11, 1, 4, 4)
    empena(b, r, "z", 7, 11, 1, 4, 4)
    janela(b, 9, 6, 1)
    b.set(9, 6, 2, "shroomlight")
    entrada(b, r, cx, z0)
    janela(b, 8, 2, 1, (0, -1), True)
    janela(b, 10, 2, 1, (0, -1), True)
    janela(b, 3, 2, z0, (0, -1), True)
    janela(b, 4, 2, z0, (0, -1), True)
    for x in (3, 6, 9):
        janela(b, x, 2, z1, (0, 1), True)
    janela(b, x0, 2, 5)
    janela(b, x0, 2, 7)
    janela(b, x1, 2, 6)
    lanterna(b, cx - 1, 3, z0 - 1, True)
    chamine(b, r, 3, 7, 11)
    # horta de ervas e banco na frente
    for x in (2, 3):
        b.stair(x, 1, 1, "spruce_stairs", "s")
    barril(b, 4, 1, 1)
    lanterna(b, 4, 2, 1)
    # interior: atril, mapas, estantes
    for x, y in ((2, 1), (2, 2), (3, 1), (3, 2), (4, 1)):
        b.set(x, y, 8, "bookshelf")
    lanterna(b, 4, 2, 8)
    b.set(2, 1, 5, "cartography_table")
    b.set(2, 1, 4, "cartography_table")
    b.set(2, 2, 4, "candle", candles=2, lit=True)
    b.set(5, 1, 7, "lectern", **{"minecraft:cardinal_direction": "north"})
    b.set(10, 1, 2, "bookshelf")
    b.set(10, 2, 2, "bookshelf")
    b.set(8, 1, 2, "crafting_table")
    lanterna(b, 8, 2, 2)
    bau(b, 10, 1, 8, "west")
    for x in (7, 8):
        for z in (5, 6):
            b.set(x, 1, z, "brown_carpet")
    vazio(b, x0 + 1, 1, z0 + 1, x1 - 1, 4, z1 - 1)
    vazio(b, 8, 1, 2, 10, 4, z0)
    mato(b, r, [(0, z) for z in range(3, 11, 2)] + [(12, z) for z in range(1, 11, 2)] + [(x, 10) for x in range(1, 12, 2)] + [(1, 1), (1, 2), (12, 0)])
    return finalizar(b)


def casa_morador1():
    """casa baixa com mansarda no centro e alpendre de lenha (fundo direito do concept)"""
    r = random.Random(51)
    b = Build(P + "casa_morador1", 13, 11, 10)
    cx, x0, x1, z0, z1 = 6, 2, 10, 1, 7
    paredes(b, r, x0, z0, x1, z1)
    telhado(b, r, "x", z0, z1, x0, x1, 4)
    for t in (x0, x1):
        empena(b, r, "x", z0, z1, t, 4, 4)
    mansarda(b, r, cx, z0, 4)
    entrada(b, r, cx, z0)
    janela(b, 4, 2, z0, (0, -1), True)
    janela(b, 8, 2, z0, (0, -1), True)
    janela(b, 4, 2, z1, (0, 1), True)
    janela(b, 8, 2, z1, (0, 1), True)
    janela(b, x0, 2, 4)
    janela(b, x1, 2, 4)
    lanterna(b, cx - 1, 3, 0, True)
    chamine(b, r, 9, 5, 10)
    for z in (2, 3, 4, 5):  # lenha do lado
        for y in (1, 2):
            if y == 1 or z in (3, 4):
                log(b, 1, y, z, "oak_log" if (y + z) % 3 == 0 else "spruce_log", "x")
    for z in range(0, 9):
        b.set(12, 1, z, "spruce_fence")
    barril(b, 2, 1, 0)
    barril(b, 10, 1, 0)
    lanterna(b, 10, 2, 0)
    for z in range(0, 10):
        b.set(0, 1, z, "spruce_fence")
    for x in range(1, 12):
        b.set(x, 1, 9, "spruce_fence")
    b.set(3, 1, 6, "red_carpet")
    b.set(3, 1, 5, "red_carpet")
    b.set(3, 1, 4, "white_carpet")
    b.set(3, 1, 2, "crafting_table")
    lanterna(b, 3, 2, 2)
    b.set(9, 1, 2, "smoker", **{"minecraft:cardinal_direction": "west"})
    bau(b, 8, 1, 6, "north")
    lanterna(b, 9, 2, 2)
    vazio(b, x0 + 1, 1, z0 + 1, x1 - 1, 4, z1 - 1)
    mato(b, r, [(x, 8) for x in range(1, 12, 2)] + [(3, 0), (9, 0), (11, 3), (11, 6)])
    return finalizar(b)


def casa_morador2():
    """chalé estreito com empena para a frente, telhado íngreme e puxado lateral"""
    r = random.Random(61)
    b = Build(P + "casa_morador2", 13, 12, 11)
    cx, x0, x1, z0, z1 = 6, 3, 9, 2, 9
    paredes(b, r, x0, z0, x1, z1, postes={(x0, 6), (x1, 6)})
    telhado(b, r, "z", x0, x1, z0, z1, 4)
    for t in (z0, z1):
        empena(b, r, "z", x0, x1, t, 4, 4, poste=True)
    for x in (cx - 1, cx + 1):
        janela(b, x, 6, z0)
        b.set(x, 6, z0 + 1, "shroomlight")
    entrada(b, r, cx, z0)
    janela(b, 4, 2, z0, (0, -1), True)
    janela(b, 8, 2, z0, (0, -1), True)
    janela(b, cx, 2, z1, (0, 1), True)
    for z in (4, 7):
        janela(b, x0, 2, z, (-1, 0))
        janela(b, x1, 2, z, (1, 0))
    for x in range(x0, x1 + 1):  # viga em balanço sobre a porta
        log(b, x, 4, z0 - 1, "dark_oak_log", "x")
    lanterna(b, cx + 1, 3, z0 - 1, True)
    # puxado (meia-água) do lado x alto
    for z in range(3, 9):
        ponta = z in (3, 8)
        b.stair(10, 4, z, ("dark_oak" if ponta else "spruce") + "_stairs", "w")
        b.slab(11, 3, z, "dark_oak_slab" if ponta else "spruce_slab", top=True)
        b.slab(12, 3, z, "spruce_slab")
    for z in (3, 8):
        for y in (1, 2, 3):
            b.set(12, y, z, "spruce_fence") if y < 3 else None
    b.stair(10, 3, 3, "spruce_stairs", "w", top=True)
    for z in (4, 5, 6, 7):
        for y in (1, 2):
            if y == 1 or z < 6:
                log(b, 10, y, z, "spruce_log" if z % 2 else "oak_log", "x")
    barril(b, 11, 1, 7)
    chamine(b, r, 2, 6, 11, base=1)
    feno(b, 1, 1, 3)
    feno(b, 2, 1, 2, "x")
    feno(b, 1, 1, 2, "z")
    feno(b, 1, 2, 2)
    # interior
    b.set(4, 1, 8, "bookshelf")
    lanterna(b, 4, 2, 8)
    b.set(4, 1, 5, "crafting_table")
    b.set(8, 1, 5, "loom", direction=1)
    for z in (7, 8):
        b.set(5, 1, z, "brown_carpet")
    bau(b, 8, 1, 8, "north")
    barril(b, 8, 1, 3)
    lanterna(b, 8, 2, 3)
    vazio(b, x0 + 1, 1, z0 + 1, x1 - 1, 4, z1 - 1)
    mato(b, r, [(x, 10) for x in range(0, 13, 2)] + [(1, z) for z in (5, 7, 9)] + [(2, 4), (2, 8), (3, 0), (9, 0), (11, 9), (11, 2)])
    return finalizar(b)


def casa_guarda():
    """casa de vigia: base de pedra alta, mirante aberto de madeira e telhado de quatro águas"""
    r = random.Random(71)
    b = Build(P + "casa_guarda", 9, 13, 10)
    cx, x0, x1, z0, z1 = 4, 1, 7, 2, 8
    paredes(b, r, x0, z0, x1, z1, pedra=TIJOLO)
    for x in range(x0 + 1, x1):
        for z in range(z0 + 1, z1):
            put(b, r, x, 0, z, {"stone_bricks": 2, "spruce_planks": 3, "andesite": 1})
    entrada(b, r, cx, z0)
    for x, z in ((2, z0), (6, z0), (cx, z1), (x0, 5), (x1, 5)):
        janela(b, x, 2, z)
    # deck do mirante
    for x in range(0, 9):
        for z in range(1, 10):
            borda = x in (0, 8) or z in (1, 9)
            if borda:
                b.slab(x, 5, z, "spruce_slab" if (x + z) % 3 else "dark_oak_slab")
            else:
                put(b, r, x, 5, z, PISO)
    for x, z in ((x0, z0), (x1, z0), (x0, z1), (x1, z1)):
        for y in range(6, 9):
            log(b, x, y, z)
    for x in range(x0, x1 + 1):
        for z in range(z0, z1 + 1):
            if (x in (x0, x1) or z in (z0, z1)) and (x, 6, z) not in b.b:
                b.set(x, 6, z, "spruce_fence")
    # telhado em pirâmide
    for i, y in ((0, 8), (1, 9), (2, 10), (3, 11)):
        xa, xb, za, zb = i, 8 - i, 1 + i, 9 - i
        if i:  # apoio sob cada anel (senão as escadas só se tocam pela quina)
            for x in range(xa, xb + 1):
                for z in range(za, zb + 1):
                    if x in (xa, xb) or z in (za, zb):
                        b.set(x, y - 1, z, "spruce_planks")
        for x in range(xa, xb + 1):
            m = ("dark_oak" if x in (xa, xb) else pick(r, TELHA)) + "_stairs"
            b.stair(x, y, za, m, "s")
            b.stair(x, y, zb, m, "n")
        for z in range(za + 1, zb):
            b.stair(xa, y, z, pick(r, TELHA) + "_stairs", "e")
            b.stair(xb, y, z, pick(r, TELHA) + "_stairs", "w")
    for x in range(x0, x1 + 1):  # frechais
        for z in (z0, z1):
            if x not in (x0, x1):
                log(b, x, 8, z, "dark_oak_log", "x")
    for z in range(z0 + 1, z1):
        for x in (x0, x1):
            log(b, x, 8, z, "dark_oak_log", "z")
    b.set(cx, 11, 5, "spruce_planks")
    b.slab(cx, 12, 5, "dark_oak_slab")
    lanterna(b, cx, 10, 5, True)
    for y in range(1, 6):  # escada de mão até o mirante
        b.set(6, y, 7, "ladder", facing_direction=2)
        put(b, r, 6, y, z1, {"stone_bricks": 1}) if y < 5 else None
    b.set(6, 5, 7, "ladder", facing_direction=2)
    log(b, cx - 1, 3, z0 - 1, "dark_oak_log", "z")
    lanterna(b, cx - 1, 2, z0 - 1, True)
    for x in (2, 3):
        b.set(x, 1, 7, "smithing_table" if x == 2 else "crafting_table")
    lanterna(b, 2, 2, 7)
    b.set(2, 1, 4, "grindstone", attachment="standing", direction=0)
    bau(b, 6, 1, 4, "west")
    barril(b, 6, 1, 3)
    barril(b, 7, 1, 1)
    b.set(1, 1, 1, "cobblestone_wall")
    b.set(1, 2, 1, "cobblestone_wall")
    lanterna(b, 1, 3, 1)
    vazio(b, x0 + 1, 1, z0 + 1, x1 - 1, 4, z1 - 1)
    mato(b, r, [(0, z) for z in range(1, 10, 2)] + [(8, z) for z in range(1, 10, 2)] + [(x, 9) for x in range(1, 9, 2)])
    return finalizar(b)


# ------------------------------------------------------------------ celeiro e poço
def celeiro():
    """celeiro de telhado quebrado (mansardão), porta larga aberta e feno"""
    r = random.Random(81)
    b = Build(P + "celeiro", 13, 12, 11)
    cx, x0, x1, z0, z1 = 6, 2, 10, 2, 9
    madeira = {"spruce_planks": 6, "dark_oak_planks": 1, "stripped_spruce_wood": 1}
    for x in range(x0, x1 + 1):
        for z in range(z0, z1 + 1):
            put(b, r, x, 0, z, {"coarse_dirt": 3, "spruce_planks": 2, "dirt_with_roots": 1})
            if x in (x0, x1) or z in (z0, z1):
                for y in range(1, 5):
                    if (x in (x0, x1) and z in (z0, 5, z1)) or x in (4, 8):
                        log(b, x, y, z)
                    elif y == 1:
                        put(b, r, x, y, z, PEDRA)
                    else:
                        put(b, r, x, y, z, madeira)
    perfil = {1: 4, 2: 6, 3: 7, 4: 8, 5: 8, 6: 9, 7: 8, 8: 8, 9: 7, 10: 6, 11: 4}  # y da telha por x
    for x, y in perfil.items():
        for z in range(z0 - 1, z1 + 2):
            ponta = z in (z0 - 1, z1 + 1)
            m = "dark_oak" if ponta else r.choice(["spruce"] * 6 + ["dark_oak"])
            if x == 6:
                b.set(x, y, z, m + "_planks")
                b.slab(x, y + 1, z, "spruce_slab")
                continue
            alto = "e" if x < 6 else "w"
            if x in (4, 8):
                b.slab(x, y, z, m + "_slab", top=True)
            else:
                b.stair(x, y, z, m + "_stairs", alto)
            if x in (2, 10):
                b.stair(x, y - 1, z, m + "_stairs", "w" if x < 6 else "e", top=True)
    for z in (z0, z1):
        for x in range(x0, x1 + 1):
            topo = perfil[x] + (1 if x == 6 else 0)
            for y in range(5, topo):
                if (x, y, z) not in b.b:
                    log(b, x, y, z) if x in (4, 6, 8) else put(b, r, x, y, z, REBOCO)
        for x in range(x0 + 1, x1):
            log(b, x, 5, z, "dark_oak_log", "x")
    for x in (5, 6, 7):
        for y in (1, 2, 3):
            b.set(x, y, z0, "air")
        log(b, x, 4, z0, "dark_oak_log", "x")
    feno(b, cx, 6, z0)
    b.set(cx, 7, z0, "air")
    for x in range(3, 10):  # jirau com feno
        for z in range(6, z1):
            b.slab(x, 4, z, "spruce_slab", top=True)
            if (x + z) % 3 and z > 6:
                feno(b, x, 5, z, "x" if x % 2 else "y")
    log(b, cx, 4, 6, "dark_oak_log", "x")
    lanterna(b, cx, 3, 6, True)
    for x, y, z, ax in ((3, 1, 8, "y"), (3, 2, 8, "x"), (3, 1, 7, "z"), (4, 1, 8, "x"), (9, 1, 8, "y"), (9, 1, 7, "x"), (9, 2, 8, "z")):
        feno(b, x, y, z, ax)
    barril(b, 9, 1, 3)
    b.set(3, 1, 3, "composter", composter_fill_level=8)
    for x, y, z in ((1, 1, 3), (1, 1, 4), (1, 2, 3), (0, 1, 3)):
        feno(b, x, y, z, "z")
    for x, z in ((11, 3), (11, 4), (11, 6)):
        barril(b, x, 1, z)
    lanterna(b, 11, 2, 6)
    for x in range(3, 10):
        for z in (0, 1):
            put(b, r, x, 0, z, TERRA)
    vazio(b, x0 + 1, 1, z0 + 1, x1 - 1, 3, z1 - 1)
    mato(b, r, [(0, z) for z in (2, 5, 7, 9)] + [(12, z) for z in range(1, 11, 2)] + [(x, 10) for x in range(1, 12, 2)] + [(1, 7), (1, 9), (2, 1), (10, 1)])
    return finalizar(b)


def poco():
    r = random.Random(91)
    b = Build(P + "poco", 5, 6, 5)
    for x in range(5):
        for z in range(5):
            put(b, r, x, 0, z, PEDRA)
            if x in (0, 4) or z in (0, 4):
                put(b, r, x, 1, z, PEDRA)
            else:
                b.set(x, 1, z, "water", liquid_depth=0)
    for x, z in ((0, 0), (4, 0), (0, 4), (4, 4)):
        for y in (2, 3):
            b.set(x, y, z, "spruce_fence")
    for z in range(5):
        for x, y, alto in ((0, 4, "e"), (1, 5, "e"), (3, 5, "w"), (4, 4, "w")):
            b.stair(x, y, z, ("dark_oak" if z in (0, 4) else "spruce") + "_stairs", alto)
        b.set(2, 5, z, "spruce_planks")
        b.stair(1, 4, z, "spruce_stairs", "w", top=True)
        b.stair(3, 4, z, "spruce_stairs", "e", top=True)
    for y in (4, 3):
        b.set(2, y, 2, "iron_chain", pillar_axis="y")
    return finalizar(b)


# ------------------------------------------------------------------ adereços da praça
def fogueira():
    r = random.Random(101)
    b = Build(P + "fogueira", 9, 3, 9)
    c = 4
    for x in range(9):
        for z in range(9):
            d = math.hypot(x - c, z - c)
            if d <= 4.4:
                put(b, r, x, 0, z, {"grass_path": 6, "coarse_dirt": 2, "dirt_with_roots": 1} if d > 1.5 else {"cobblestone": 2, "andesite": 1})
    fogo(b, c, 1, c)
    for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        b.slab(c + dx, 1, c + dz, "cobblestone_slab" if dx else "andesite_slab")
    for dx, dz, ax in ((-1, -1, "x"), (1, 1, "x"), (1, -1, "z"), (-1, 1, "z")):
        log(b, c + dx, 1, c + dz, "stripped_spruce_log", ax)
    for x in (3, 4, 5):  # três bancos
        b.stair(x, 1, 7, "spruce_stairs", "s")
    for z in (3, 4, 5):
        b.stair(1, 1, z, "spruce_stairs", "w")
        b.stair(7, 1, z, "spruce_stairs", "e")
    return finalizar(b)


def carroca():
    """carroça: rodas de barril, caçamba com taipais e varais no chão"""
    r = random.Random(111)
    b = Build(P + "carroca", 5, 4, 8)
    for z in (3, 6):  # rodas salientes dos lados da caçamba
        barril(b, 0, 1, z, 4)
        barril(b, 4, 1, z, 5)
    for x in (1, 2, 3):
        for z in range(2, 8):
            b.set(x, 1, z, "spruce_planks" if x == 2 else "dark_oak_planks")
    for z in range(2, 8):  # taipais
        for x in (1, 3):
            b.set(x, 2, z, "spruce_fence")
    b.set(2, 2, 7, "spruce_fence")
    for x in (1, 3):
        for z in (0, 1, 2):
            b.set(x, 1, z, "spruce_fence")
    feno(b, 2, 2, 6, "x")
    barril(b, 2, 2, 4)
    return finalizar(b)


def monte_feno():
    r = random.Random(121)
    b = Build(P + "feno", 7, 4, 6)
    for x in range(1, 6):
        for z in range(1, 5):
            put(b, r, x, 0, z, {"coarse_dirt": 1, "grass_block": 2})
    for x, y, z, ax in ((2, 1, 2, "x"), (3, 1, 2, "z"), (4, 1, 2, "y"), (3, 1, 3, "x"), (2, 1, 3, "y"), (3, 2, 2, "y"), (2, 2, 3, "z"), (3, 3, 2, "x"), (4, 1, 3, "z")):
        feno(b, x, y, z, ax)
    barril(b, 1, 1, 3, 4)
    barril(b, 5, 1, 3)
    for x in range(7):
        b.set(x, 1, 0, "spruce_fence")
    for z in range(1, 6):
        b.set(0, 1, z, "spruce_fence")
        if z < 3:
            b.set(6, 1, z, "spruce_fence")
    lanterna(b, 0, 2, 0)
    mato(b, r, [(1, 5), (3, 5), (4, 4), (6, 4), (5, 1)])
    return finalizar(b)


def poste():
    b = Build(P + "poste", 3, 6, 1)
    b.set(0, 0, 0, "cobblestone")
    b.set(0, 1, 0, "cobblestone_wall")
    for y in (2, 3, 4):
        b.set(0, y, 0, "spruce_fence")
    b.set(1, 4, 0, "spruce_fence")
    b.set(2, 4, 0, "spruce_fence")
    lanterna(b, 2, 3, 0, True)
    return finalizar(b)


def horta():
    r = random.Random(131)
    b = Build(P + "horta", 9, 3, 7)
    for x in range(9):
        for z in range(7):
            if x in (0, 8) or z in (0, 6):
                put(b, r, x, 0, z, {"grass_block": 3, "coarse_dirt": 1})
                if not (z == 0 and x == 4):
                    b.set(x, 1, z, "spruce_fence")
            elif x == 4:
                b.set(x, 0, z, "grass_path")
            else:
                b.set(x, 0, z, "farmland", moisturized_amount=7)
                c = {1: "wheat", 2: "wheat", 3: "carrots", 5: "potatoes", 6: "beetroot", 7: "wheat"}[x]
                b.set(x, 1, z, c, growth=r.choice([4, 6, 7, 7]))
    for x, z in ((0, 0), (8, 6)):
        lanterna(b, x, 2, z)
    b.set(3, 0, 0, "grass_block")
    return finalizar(b)


# ------------------------------------------------------------------ checagem
PLANTAS = ("short_grass", "fern", "dandelion", "poppy", "oxeye_daisy", "_carpet", "candle", "wheat", "carrots", "potatoes", "beetroot")


def checar(b):
    """sem blocos soltos; apoio de plantas/lanternas; entrada livre nas 4 rotações; interior e baú; água fechada"""
    cheios = {p for p, (n, _) in b.b.items() if n != AIR}
    visto = {p for p in cheios if p[1] == 0}
    fila = list(visto)
    while fila:
        x, y, z = fila.pop()
        for q in ((x + 1, y, z), (x - 1, y, z), (x, y + 1, z), (x, y - 1, z), (x, y, z + 1), (x, y, z - 1)):
            if q in cheios and q not in visto:
                visto.add(q)
                fila.append(q)
    erros = [f"solto {p} {b.get(*p)}" for p in sorted(cheios - visto)]
    for (x, y, z), (n, st) in b.b.items():
        baixo = b.get(x, y - 1, z)
        if n.endswith(PLANTAS) and baixo in (None, AIR):
            erros.append(f"sem apoio {n} {(x, y, z)}")
        if n.endswith(":lantern"):
            viz = b.get(x, y + 1, z) if dict(st)["hanging"] else baixo
            if viz in (None, AIR):
                erros.append(f"lanterna sem apoio {(x, y, z)}")
        if n.endswith((":sand", ":gravel")):
            erros.append(f"bloco com gravidade {(x, y, z)}")
        if n.endswith(":water"):
            for q in ((x + 1, y, z), (x - 1, y, z), (x, y - 1, z), (x, y, z + 1), (x, y, z - 1)):
                if b.get(*q) in (None, AIR):
                    erros.append(f"água vaza {(x, y, z)}")
    if b.name in DOORS:
        zp, cx = DOORS[b.name], b.size[0] // 2
        for facing in range(4):
            w, d, g = girar(b, facing)
            W, D = b.size[0], b.size[2]
            for lz in range(0, zp + 3):
                q = {0: (cx, lz), 1: (lz, W - 1 - cx), 2: (W - 1 - cx, D - 1 - lz), 3: (D - 1 - lz, cx)}[facing]
                for y in (1, 2):
                    n = g.get((q[0], y, q[1]), (None,))[0]
                    if n != AIR and not (n or "").endswith("_carpet"):
                        erros.append(f"entrada obstruída giro {facing} {(cx, y, lz)} {n}")
                if g.get((q[0], 0, q[1]), (None,))[0] in (None, AIR):
                    erros.append(f"sem piso na entrada {(cx, lz)}")
        largo = [z for z in range(zp + 1, b.size[2])
                 if all(b.get(cx + dx, y, z) == AIR or "carpet" in (b.get(cx + dx, y, z) or "") for dx in (-1, 0, 1) for y in (1, 2, 3))]
        if len(largo) < 3:
            erros.append(f"interior estreito {largo}")
        baus = [p for p, (n, _) in b.b.items() if n == "minecraft:chest"]
        if len(baus) != 1 or b.get(baus[0][0], baus[0][1] + 1, baus[0][2]) not in (AIR, None):
            erros.append(f"baú {baus}")
    for e in erros:
        print("ERRO", b.name, e)
    return not erros


TUDO = [forja_moinho, casa_mercador, casa_mestre, casa_missoes, casa_guarda, casa_morador1, casa_morador2, celeiro, poco,
        fogueira, carroca, monte_feno, poste, horta]


def folha_vila(builds, path):
    cards = []
    for b in builds:
        im = render(b, 28, 24, 17 if b.size[0] > 9 else 20)
        card = Image.new("RGB", (im.width, im.height + 18), (30, 32, 36))
        card.paste(im, (0, 18))
        ImageDraw.Draw(card).text((4, 4), b.name, fill=(255, 255, 255))
        cards.append(card)
    W = 1600
    conceito = Image.open(CONCEITO).convert("RGB").resize((W, 900))
    linhas, linha, larg = [], [], 0
    for im in cards:
        if larg + im.width > W and linha:
            linhas.append(linha)
            linha, larg = [], 0
        linha.append(im)
        larg += im.width + 8
    linhas.append(linha)
    s = Image.new("RGB", (W, 908 + sum(max(i.height for i in l) + 8 for l in linhas)), (30, 32, 36))
    s.paste(conceito, (0, 0))
    y = 908
    for l in linhas:
        x = 0
        for im in l:
            s.paste(im, (x, y))
            x += im.width + 8
        y += max(i.height for i in l) + 8
    s.save(path)


# ------------------------------------------------------------------ layout
CONCEITO = ROOT / "docs/concept/ref_raw/herdeiro_village_1.webp"
RAIO = 40
# +x = esquerda da imagem, -z = primeiro plano. facing: 0 porta p/ -z, 1 p/ -x, 2 p/ +z, 3 p/ +x
PREDIOS = [("forja_moinho", 0, 11, 0), ("casa_missoes", 15, -14, 1), ("casa_mercador", -15, -14, 3),
           ("casa_mestre", 17, 5, 0), ("casa_morador1", -18, 4, 0), ("casa_guarda", 27, -20, 0),
           ("casa_morador2", -22, 20, 0), ("celeiro", 20, 21, 0), ("poco", -11, 24, 0)]
ADERECOS = [("fogueira", 0, -12, 0), ("carroca", 6, -3, 1), ("carroca", -7, -2, 0), ("feno", 5, -20, 0),
            ("feno", -5, -21, 2), ("poste", -7, -16, 0), ("poste", 7, -16, 2), ("poste", -4, -27, 0),
            ("poste", -4, -33, 0), ("poste", -11, 12, 1), ("poste", 11, 14, 3), ("horta", -29, -5, 1), ("horta", 28, -6, 3)]
SOLO = {"grass_block": 80, "moss_block": 8, "coarse_dirt": 3, "podzol": 2}
_T, _C, _R = "grass_path", "coarse_dirt", "dirt_with_roots"
CAMINHOS = [
    # estrada de entrada, serpenteando
    ((-2, -39), (0, -31), _T), ((0, -31), (-1, -23), _T), ((-1, -23), (0, -16), _T),
    # praça (faixas largas sobrepostas, contorno irregular)
    ((-4, -18), (2, -18), _T), ((-7, -16), (6, -16), _T), ((-8, -14), (8, -14), _T), ((-8, -12), (8, -12), _T),
    ((-9, -10), (8, -10), _T), ((-8, -8), (8, -8), _T), ((-8, -6), (7, -6), _T), ((-6, -4), (8, -4), _T),
    ((-4, -2), (5, -2), _T), ((-2, 0), (3, 0), _T),
    ((-7, -13), (-3, -13), _C), ((3, -7), (6, -7), _R), ((-5, -5), (-2, -5), _R),
    # trilhas até cada porta
    ((6, -13), (10, -14), _T), ((-6, -13), (-10, -14), _T),
    ((6, -5), (13, -3), _T), ((13, -3), (17, -3), _T),
    ((-6, -5), (-13, -4), _T), ((-13, -4), (-18, -3), _T),
    ((0, -28), (10, -25), _T), ((10, -25), (22, -27), _T), ((22, -27), (26, -27), _T),
    # caminho que contorna a forja e segue para o fundo
    ((-7, -3), (-11, 3), _T), ((-11, 3), (-11, 16), _T), ((-11, 16), (-6, 22), _T), ((-6, 22), (-1, 29), _T), ((-1, 29), (-3, 37), _T),
    ((-11, 12), (-17, 13), _T), ((-17, 13), (-22, 13), _T),
    ((8, -2), (11, 4), _T), ((11, 4), (11, 13), _T), ((11, 13), (20, 14), _T),
]
NOTAS = ("Praça de terra batida com a fogueira e a forja-moinho ao fundo dela; a frente (-z) é a estrada de entrada, "
         "com a casa de vigia. Caminhos com 2 blocos de largura (from -> to, +1 em x e z), só no piso. "
         "dx/dz = célula central da construção já girada. Capim e flores são espalhados pelo gerador no solo de grama.")


def layout():
    return {"footprint": RAIO, "landmark": P + "forja_moinho",
            "buildings": [{"id": P + i, "dx": x, "dz": z, "facing": f} for i, x, z, f in PREDIOS],
            "props": [{"id": P + i, "dx": x, "dz": z, "facing": f} for i, x, z, f in ADERECOS],
            "ground": [{"block": "minecraft:" + k, "weight": w} for k, w in SOLO.items()],
            "paths": [{"from": list(a), "to": list(c), "block": "minecraft:" + m} for a, c, m in CAMINHOS],
            "notes": NOTAS}


def checar_layout(builds):
    """sem sobreposição, 2 livres entre construções, dentro do footprint, frente das portas livre"""
    por_nome = {b.name: b for b in builds}
    caixas, erros = [], []
    for i, (curto, dx, dz, facing) in enumerate(PREDIOS + ADERECOS):
        w, d, _ = girar(por_nome[P + curto], facing)
        x0, z0 = dx - w // 2, dz - d // 2
        c, predio = (x0, z0, x0 + w - 1, z0 + d - 1), i < len(PREDIOS)
        if any(math.hypot(x, z) > RAIO for x in c[0::2] for z in c[1::2]):
            erros.append(f"{curto} {(dx, dz)} fora do raio {RAIO}")
        for nome2, c2, predio2 in caixas:
            folga = max(c2[0] - c[2], c[0] - c2[2], c2[1] - c[3], c[1] - c2[3]) - 1
            if folga < (2 if predio and predio2 else 1):
                erros.append(f"{curto} {(dx, dz)} encosta em {nome2} (folga {folga})")
        caixas.append((curto, c, predio))
    for curto, dx, dz, facing in PREDIOS:
        if curto.split("_")[-1] not in NPC:
            continue
        b = por_nome[P + curto]
        W, _, D = b.size
        rw, rd = (D, W) if facing % 2 else (W, D)
        for lz in (-1, -2, -3):
            for lx in (W // 2, W // 2 + 1):
                q = {0: (lx, lz), 1: (lz, W - 1 - lx), 2: (W - 1 - lx, D - 1 - lz), 3: (D - 1 - lz, lx)}[facing]
                x, z = dx - rw // 2 + q[0], dz - rd // 2 + q[1]
                for nome2, c, _ in caixas:
                    if nome2 != curto and c[0] <= x <= c[2] and c[1] <= z <= c[3]:
                        erros.append(f"frente de {curto} ocupada por {nome2} em {(x, z)}")
    for e in sorted(set(erros)):
        print("ERRO layout:", e)
    return not erros


if __name__ == "__main__":
    prev = ROOT / "art/vilas/previews"
    builds, ok = [], True
    for f in TUDO:
        b = f()
        ok &= checar(b)
        b.save(ROOT / f"addon/BP/structures/fendas/{b.name}.mcstructure")
        sheet(b, prev / f"{b.name}.png", scale=18 if b.size[0] > 9 else 24, cut=3 if b.name in DOORS else b.size[1])
        builds.append(b)
        print(b.name, b.size, "baú", CHESTS.get(b.name), sum(n != AIR for n, _ in b.b.values()), "blocos +", sum(n == AIR for n, _ in b.b.values()), "ar")
    folha_vila(builds, prev / "herdeiro_vila.png")
    ok &= checar_layout(builds)
    (ROOT / "art/vilas/herdeiro_layout.json").write_text(json.dumps(layout(), ensure_ascii=False, indent=1) + "\n")
    sys.exit(0 if ok else 1)
