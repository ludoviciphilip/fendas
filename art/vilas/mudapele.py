"""Vila Mudapele (docs/concept/ref_raw/mudapele_village_1.webp): totem, seis tendas, curtume e adereços.

Porta em z = 0; y = 0 é o piso. CHESTS/DOORS alimentam a checagem.
Rodar: /usr/bin/python3 art/vilas/mudapele.py
"""
import heapq, json, math, random, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "addon/scripts"))
from vila_kit import Build, render, sheet, ROOT
from PIL import Image, ImageChops, ImageDraw

AIR = "minecraft:air"
CHESTS, DOORS = {}, {}  # nome -> posição do baú / (x, z da boca)

PELE = {"brown_wool": 5, "packed_mud": 3, "brown_terracotta": 2}
PELE_CINZA = {"packed_mud": 4, "brown_wool": 4, "light_gray_terracotta": 2}
CHAO = {"coarse_dirt": 5, "packed_mud": 3, "podzol": 2, "dirt_with_roots": 1}


# ------------------------------------------------------------------ utilidades
def pick(r, pesos):
    return r.choices(list(pesos), list(pesos.values()))[0]


def put(b, r, x, y, z, pesos):
    b.set(x, y, z, pick(r, pesos))


def log(b, x, y, z, kind="spruce_log", axis="y"):
    b.set(x, y, z, kind, pillar_axis=axis)


def chao(b, r, cx, cz, rx, rz):
    """terra batida de contorno irregular"""
    w, _, d = b.size
    for x in range(w):
        for z in range(d):
            if ((x - cx) / rx) ** 2 + ((z - cz) / rz) ** 2 <= 1 + r.uniform(-.18, .22):
                put(b, r, x, 0, z, CHAO)


def vazio(b, x0, y0, z0, x1, y1, z1):
    """ar explícito (sem sobrescrever o que já foi desenhado)"""
    for x in range(x0, x1 + 1):
        for y in range(y0, y1 + 1):
            for z in range(z0, z1 + 1):
                if (x, y, z) not in b.b:
                    b.set(x, y, z, "air")


def viga(b, x, y, z, sx, n, wood="spruce"):
    """diagonal lisa de escadas subindo n blocos no sentido sx (+1/-1) do eixo x"""
    alto, baixo = ("e", "w") if sx > 0 else ("w", "e")
    for i in range(n):
        b.stair(x + sx * i, y + i, z, wood + "_stairs", alto)
        if i < n - 1:
            b.stair(x + sx * (i + 1), y + i, z, wood + "_stairs", baixo, top=True)


def poste(b, x, z, h, wood="spruce_fence", y=1):
    for i in range(h):
        b.set(x, y + i, z, wood)


def fogo(b, x, y, z, face="south"):
    b.set(x, y, z, "campfire", extinguished=False, **{"minecraft:cardinal_direction": face})


def velas(b, x, y, z, n=2):
    b.set(x, y, z, "brown_candle", candles=n - 1, lit=True)


def bau(b, x, y, z, face):
    b.set(x, y, z, "chest", **{"minecraft:cardinal_direction": face})
    CHESTS[b.name] = (x, y, z)


def cipo(b, x, y, z, apoio, n=1):
    """apoio = lado onde está o bloco que segura o cipó; desce n blocos enquanto houver apoio"""
    bit, (dx, dz) = {"s": (1, (0, 1)), "w": (2, (-1, 0)), "n": (4, (0, -1)), "e": (8, (1, 0))}[apoio]
    for i in range(n):
        yy = y - i
        m = b.get(x + dx, yy, z + dz)
        if yy < 1 or m in (None, AIR) or any(k in m for k in ("fence", "vine", "carpet", "stairs", "leaves", "_wall")) or b.get(x, yy, z) not in (None, AIR):
            break
        b.set(x, yy, z, "vine", vine_direction_bits=bit)


def musgo(b, r, chance):
    """tapete de musgo sobre o topo de blocos cheios"""
    solidos = ("_log", "_wool", "terracotta", "packed_mud", "bone_block", "moss_block")
    for (x, y, z), (n, _) in sorted(b.b.items()):
        if y >= 2 and y + 1 < b.size[1] and any(k in n for k in solidos) and (x, y + 1, z) not in b.b and r.random() < chance:
            b.set(x, y + 1, z, "moss_carpet")


def mato(b, r, n):
    """capim e samambaia na borda, longe da boca"""
    w, _, d = b.size
    livres = [(x, z) for x in range(w) for z in range(d)
              if (x in (0, 1, w - 2, w - 1) or z in (d - 2, d - 1)) and (x, 1, z) not in b.b and abs(x - w // 2) > 1]
    for x, z in r.sample(livres, min(n, len(livres))):
        b.set(x, 0, z, r.choice(["moss_block", "podzol", "grass_block"]))
        b.set(x, 1, z, r.choice(["short_grass", "short_grass", "fern"]))


def franja(b, x, y, z, high="s", wood="mud_brick"):
    """barra de pele pendurada: escada invertida presa ao que está atrás"""
    b.stair(x, y, z, wood + "_stairs", high, top=True)


def finalizar(b):
    """piso sob tudo que está em y=1 e na boca; liga cercas e muros (a estrutura não recalcula sozinha)"""
    chaveiro = [(x, z) for (x, y, z), (n, _) in b.b.items() if y == 1 and n != AIR]
    if b.name in DOORS:
        cx, z0 = DOORS[b.name]
        chaveiro += [(cx + dx, z0 + dz) for dx in (-1, 0, 1) for dz in (-2, -1, 0, 1)]
    for x, z in chaveiro:
        if b.get(x, 0, z) in (None, AIR):
            b.set(x, 0, z, random.Random(x * 31 + z).choice(["coarse_dirt", "packed_mud", "coarse_dirt"]))
    lados = {"north": (0, -1), "south": (0, 1), "east": (1, 0), "west": (-1, 0)}
    liga = ("_log", "wool", "terracotta", "packed_mud", "bone_block", "cobblestone", "moss_block", "planks", "dirt")
    for (x, y, z), (n, _) in sorted(b.b.items()):
        cerca, muro = n.endswith("_fence"), n.endswith("_wall")
        if not (cerca or muro):
            continue
        con = {}
        for nome, (dx, dz) in lados.items():
            m = b.get(x + dx, y, z + dz) or AIR
            ok = m != AIR and not any(k in m for k in ("stairs", "slab", "carpet", "trapdoor")) and \
                ((cerca and m.endswith("_fence")) or (muro and m.endswith("_wall")) or any(k in m for k in liga))
            if cerca:
                con["minecraft:connection_" + nome] = ok
            else:
                con["wall_connection_type_" + nome] = "short" if ok else "none"
        if muro:
            if (b.get(x, y + 1, z) or "").endswith("_wall"):
                con = {k: "tall" if v == "short" else v for k, v in con.items()}
            con["wall_post_bit"] = True
        for k, v in con.items():
            b.set(x, y, z, n, **con)
            break
    return b


# ------------------------------------------------------------------ totem
def totem():
    r = random.Random(11)
    b = Build("mudapele_totem", 13, 18, 13)
    c = 6
    chao(b, r, c, c, 5.6, 5.4)
    madeira = {"spruce_log": 6, "dark_oak_log": 3, "stripped_dark_oak_log": 1}
    # coluna em cruz (grossa sem parecer cubo), com voltas de corda
    for y in range(1, 13):
        for dx, dz in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)):
            corda = y in (4, 7)
            log(b, c + dx, y, c + dz, "stripped_spruce_log" if corda else pick(r, madeira), "x" if corda else "y")
    for dx, dz, h in ((1, 1, 3), (-1, -1, 2), (-1, 1, 4), (1, -1, 1)):
        for y in range(1, h + 1):
            log(b, c + dx, y, c + dz, pick(r, madeira))
    # base de toras radiais (topo da tora à mostra) e raízes
    for dx, dz, ax, n in ((-1, 0, "x", 3), (1, 0, "x", 4), (0, -1, "z", 3), (0, 1, "z", 3)):
        for i in range(2, 2 + n - 1):
            log(b, c + dx * i, 1, c + dz * i, "spruce_log", ax)
        log(b, c + dx * 2, 2, c + dz * 2, "spruce_log", ax)
    for x, z, ax in ((3, 3, "z"), (9, 3, "x"), (3, 9, "x"), (9, 9, "z"), (4, 4, "x"), (8, 8, "z"), (8, 4, "z"), (4, 8, "x")):
        log(b, x, 1, z, r.choice(["spruce_log", "dark_oak_log", "spruce_log"]), ax)
    for x, z in ((2, 3), (10, 9), (3, 10), (10, 4), (5, 2), (8, 10), (1, 7), (11, 5)):
        b.set(x, 1, z, "mangrove_roots")
    # ossos encostados e estacas
    for x, z, n in ((3, 4, 2), (9, 2, 2), (2, 8, 2), (10, 8, 2), (4, 2, 1)):
        poste(b, x, z, n, "pale_oak_fence")
    for x, z in ((4, 4), (8, 4), (4, 8), (8, 8)):
        poste(b, x, z, 2, "pale_oak_fence", 2)
    b.set(5, 1, 3, "bone_block", pillar_axis="x")
    b.set(8, 1, 3, "bone_block", pillar_axis="z")
    # ossos em X amarrados na frente e atrás
    for y, s, z in ((3, 1, c - 2), (4, 1, c + 2)):
        h, o = ("e", "w") if s > 0 else ("w", "e")
        b.stair(c - s, y, z, "smooth_quartz_stairs", h)
        b.stair(c, y, z, "smooth_quartz_stairs", o, top=True)
        b.stair(c, y + 1, z, "smooth_quartz_stairs", h)
        b.stair(c + s, y + 1, z, "smooth_quartz_stairs", o, top=True)
    for y, s in ((3, 1), (6, -1)):  # ossos espetados nas laterais
        b.set(c + 2 * s, y, c, "bone_block", pillar_axis="x")
        b.set(c + 3 * s, y, c, "pale_oak_fence")
        b.set(c - 2 * s, y + 1, c, "bone_block", pillar_axis="x")
    # manto de pele com barra rasgada e colar de presas
    manto = {"brown_wool": 5, "brown_terracotta": 3, "packed_mud": 2}
    for y, raio in ((8, 1), (9, 2), (10, 3)):
        for dx in range(-2, 3):
            for dz in range(-2, 3):
                if abs(dx) + abs(dz) <= raio:
                    put(b, r, c + dx, y, c + dz, manto)
    for dx, dz, y in ((-2, -1, 7), (2, -1, 7), (0, -2, 7), (-2, 0, 7), (-2, 0, 8), (2, 0, 8), (1, 1, 7), (-1, 1, 7), (0, 2, 8), (0, 2, 7)):
        put(b, r, c + dx, y, c + dz, manto)
    for dx, y, z in ((-2, 9, c - 1), (-1, 8, c - 2), (1, 8, c - 2), (2, 9, c - 1)):
        b.stair(c + dx, y, z, "smooth_quartz_stairs", "s", top=True)
    b.set(c, 8, c - 2, "bone_block")
    # travessa com pontas erguidas e penduricalhos
    for s in (-1, 1):
        for i in range(2, 5):
            log(b, c + s * i, 11, c, "stripped_oak_log", "x")
        b.stair(c + s * 5, 11, c, "oak_stairs", "e" if s > 0 else "w")
        b.stair(c + s * 5, 12, c, "oak_stairs", "e" if s > 0 else "w")
        for i, n, fim in ((3, 2, "pale_oak_fence"), (4, 3, "pale_oak_fence"), (5, 1, "pale_oak_fence")):
            for k in range(1, n + 1):
                b.set(c + s * i, 11 - k, c, "iron_chain", pillar_axis="y")
            b.set(c + s * i, 10 - n, c, fim)
        b.set(c + s * 4, 6, c, "pale_oak_fence")
    # crânio: nuca, órbitas fundas e focinho comprido para a frente
    for dx in (-1, 0, 1):
        for y in (12, 13, 14):
            for dz in (-1, 0):
                b.set(c + dx, y, c + dz, "bone_block", pillar_axis="y" if y < 14 else "z")
    for dx in (-1, 1):
        b.set(c + dx, 13, c - 1, "polished_blackstone")
        b.stair(c + dx, 14, c - 2, "smooth_quartz_stairs", "s", top=True)
        b.stair(c + dx, 12, c - 2, "smooth_quartz_stairs", "s")
    b.set(c, 13, c - 2, "bone_block", pillar_axis="z")
    b.stair(c, 14, c - 2, "smooth_quartz_stairs", "s")
    b.set(c, 12, c - 2, "bone_block", pillar_axis="z")
    b.set(c, 12, c - 3, "bone_block", pillar_axis="z")
    b.stair(c, 13, c - 3, "smooth_quartz_stairs", "s")
    b.set(c, 11, c - 2, "brown_terracotta")
    b.stair(c, 11, c - 3, "smooth_quartz_stairs", "s", top=True)
    for dx in (-1, 1):
        b.slab(c + dx, 15, c, "smooth_quartz_slab")
    # galhada: haste que abre e sobe, com pontas claras
    for s in (-1, 1):
        for dx, y, m, ax in ((1, 15, "stripped_spruce_wood", "y"), (2, 15, "stripped_spruce_wood", "x"), (3, 15, "stripped_spruce_wood", "x"),
                             (3, 16, "stripped_spruce_wood", "y"), (4, 16, "stripped_spruce_wood", "x")):
            log(b, c + s * dx, y, c, m, ax)
        for dx, y, m in ((2, 16, "jungle_fence"), (2, 17, "pale_oak_fence"), (4, 17, "jungle_fence"), (5, 16, "jungle_fence"), (5, 17, "pale_oak_fence")):
            b.set(c + s * dx, y, c, m)
        b.set(c + s * 3, 14, c, "iron_chain", pillar_axis="y")
        b.set(c + s * 3, 13, c, "pale_oak_fence")
    mato(b, r, 16)
    return finalizar(b)


# ------------------------------------------------------------------ cabana de toras (família do concept)
def cabana(name, seed, w, h, d, meia, z0, z1, pele, lado_pele):
    """telhado em degraus de toras deitadas com topos claros à frente; meia = distância do centro à parede"""
    r = random.Random(seed)
    b = Build(name, w, h, d)
    cx = w // 2
    DOORS[name] = (cx, z0)
    chao(b, r, cx, (z0 + z1) / 2, meia + 1.8, (z1 - z0) / 2 + 2.4)
    parede = {"spruce_log": 5, "dark_oak_log": 3, "stripped_dark_oak_log": 1}
    topo = 6 if meia > 2 else 5  # y da cumeeira
    degraus = [(meia, 4), (meia - 1, 5)] + ([(meia - 2, 6)] if meia > 2 else [])
    for z in range(z0, z1 + 1):
        for s in (-1, 1):
            for y in (1, 2, 3):
                if z in (z0, z1, (z0 + z1) // 2):
                    log(b, cx + s * meia, y, z, "spruce_log")
                else:
                    put(b, r, cx + s * meia, y, z, pele if y < 3 else parede)
            for dx, y in degraus:
                log(b, cx + s * dx, y, z, pick(r, parede), "z")
                log(b, cx + s * (dx - 1), y, z, pick(r, parede), "z")
            b.stair(cx + s * (meia + 1), 3, z, r.choice(["spruce_stairs", "spruce_stairs", "dark_oak_stairs"]), "w" if s > 0 else "e")
        log(b, cx, topo, z, "dark_oak_log", "z")
    for dx in range(-meia + 1, meia):  # fundo fechado
        for y in range(1, topo):
            put(b, r, cx + dx, y, z1, parede if (dx + y) % 3 == 0 else pele)
    for s in (-1, 1):  # topos das toras avançando sobre a boca
        for dx, y in degraus:
            log(b, cx + s * dx, y, z0 - 1, "stripped_oak_log", "z")
        log(b, cx + s * meia, 3, z0 - 1, "stripped_oak_log", "z")
    if meia > 2:  # montantes da boca
        for s in (-1, 1):
            for y in (1, 2, 3):
                log(b, cx + s * (meia - 1), y, z0, "stripped_spruce_log" if y == 3 else "spruce_log")
    for dx in range(-meia + 1, meia):  # empena escura e pele pendurada na frente
        for y in range(4, topo):
            if (cx + dx, y, z0) not in b.b:
                put(b, r, cx + dx, y, z0, {"brown_terracotta": 3, "brown_wool": 1})
    for dx in range(-(meia - 1), meia):
        if (cx + dx, 4, z0 - 1) not in b.b:
            franja(b, cx + dx, 4, z0 - 1, "s", "mud_brick" if (dx + seed) % 3 else "spruce")
    for z in (z0 - 1, z1):  # cavaletes cruzados na frente e atrás
        log(b, cx, topo, z, "spruce_log", "z")
        log(b, cx, topo + 1, z, "stripped_spruce_log")
        for s in (-1, 1):
            viga(b, cx + s, topo + 1, z, s, min(2, h - topo - 1), "spruce")
    # pele estendida sobre uma das águas, irregular, escorrendo pela borda
    s, meio = lado_pele, (z0 + z1) / 2
    courinho = {"light_gray_terracotta": 6, "packed_mud": 1}
    for z in range(z0, z1 + 1):
        alcance = meia + 1 if abs(z - meio) < 1.6 else meia - (r.random() < .4)
        if abs(z - meio) < (z1 - z0) / 2:
            for dx in range(0, alcance + 1):
                ys = [y for y in range(h - 1, 2, -1) if b.get(cx + s * dx, y, z) not in (None, AIR)]
                if ys and dx <= meia and "_stairs" not in b.get(cx + s * dx, ys[0], z):
                    y = ys[0]
                    put(b, r, cx + s * dx, y, z, courinho)
                    if r.random() < .15 and y + 1 < h and (cx + s * dx, y + 1, z) not in b.b:
                        b.set(cx + s * dx, y + 1, z, "brown_carpet")
        if abs(z - meio) < 1.6:
            put(b, r, cx + s * (meia + 1), 3, z, courinho)
            if r.random() < .6:
                put(b, r, cx + s * (meia + 1), 2, z, courinho)
    vazio(b, cx - meia + 1, 1, z0, cx + meia - 1, 3, z1 - 1)
    vazio(b, cx - meia + 1, 4, z0 + 1, cx + meia - 1, 4, z1 - 1)
    vazio(b, cx - 1, 1, z0 - 2, cx + 1, 3, z0 - 1)
    for s in (-1, 1):  # raízes abraçando os cantos
        for z in (z0, z1):
            x = cx + s * (meia + 1)
            b.stair(x, 1, z, "dark_oak_stairs", "w" if s > 0 else "e")
            log(b, x, 0, z, "dark_oak_log")
            if 0 <= x + s < w:
                b.set(x + s, 0, z, "muddy_mangrove_roots")
                b.set(x + s, 1, z, "mangrove_roots")
    return b, r, cx


def tenda_mercador():
    b, r, cx = cabana("mudapele_tenda_mercador", 21, 11, 9, 11, 3, 2, 8, PELE_CINZA, 1)
    # mercadorias na frente, dos lados da boca
    b.set(cx - 3, 1, 1, "barrel", facing_direction=1)
    b.set(cx - 4, 1, 1, "composter", composter_fill_level=5)
    b.set(cx - 4, 1, 0, "barrel", facing_direction=3)
    b.set(cx + 3, 1, 1, "barrel", facing_direction=1)
    velas(b, cx + 3, 2, 1, 3)
    for z in (3, 7):  # varal de peles à direita
        poste(b, cx + 5, z, 3)
    for z in range(4, 7):
        b.set(cx + 5, 3, z, "spruce_fence")
    for z, y in ((4, 2), (5, 2), (5, 1), (6, 2)):
        b.set(cx + 5, y, z, "mud_brick_wall" if z != 6 else "granite_wall")
    # interior: balcão de um lado, estoque ao fundo
    b.set(cx - 2, 1, 4, "barrel", facing_direction=1)
    b.slab(cx - 2, 1, 5, "spruce_slab", top=True)
    b.set(cx - 2, 1, 6, "barrel", facing_direction=1)
    velas(b, cx - 2, 2, 6, 3)
    b.set(cx - 2, 1, 7, "barrel", facing_direction=2)
    b.set(cx - 2, 2, 7, "barrel", facing_direction=1)
    b.set(cx - 1, 1, 7, "composter", composter_fill_level=2)
    bau(b, cx + 2, 1, 7, "west")
    b.set(cx + 2, 1, 6, "barrel", facing_direction=1)
    b.set(cx, 1, 6, "brown_carpet")
    b.set(cx + 1, 1, 6, "brown_carpet")
    musgo(b, r, .10)
    cipo(b, cx - 5, 3, 5, "e", 3)
    mato(b, r, 10)
    return finalizar(b)


def tenda_morador2():
    b, r, cx = cabana("mudapele_tenda_morador2", 62, 9, 8, 9, 2, 2, 7, {"packed_mud": 4, "brown_wool": 3, "brown_terracotta": 1}, -1)
    # cabana velha, tomada de musgo
    for (x, y, z), (n, _) in sorted(b.b.items()):
        if y >= 4 and x >= cx and "_log" in n and n != "minecraft:oak_log" and z > 1 and r.random() < .55:
            b.set(x, y, z, "moss_block")
    musgo(b, r, .45)
    for z in (3, 5, 6):
        cipo(b, cx + 4, 3, z, "w", r.randint(2, 3))
    b.set(cx - 1, 1, 6, "brown_carpet")
    b.set(cx - 1, 1, 5, "brown_carpet")
    b.set(cx - 1, 1, 4, "white_carpet")
    bau(b, cx + 1, 1, 6, "west")
    velas(b, cx + 1, 1, 5)
    b.set(cx + 3, 1, 1, "barrel", facing_direction=1)
    b.set(cx - 3, 1, 1, "cauldron", cauldron_liquid="water", fill_level=0)
    mato(b, r, 10)
    return finalizar(b)


# ------------------------------------------------------------------ mestre: cúpula de costelas pintada
def tenda_mestre():
    r = random.Random(31)
    b = Build("mudapele_tenda_mestre", 11, 9, 11)
    cx, z0, z1 = 5, 2, 9
    DOORS[b.name] = (cx, z0)
    chao(b, r, cx, 5.5, 5, 5.2)
    off = {1: 4, 2: 4, 3: 4, 4: 3}  # meia largura por altura
    pintura = {3: {"red_terracotta": 3, "brown_terracotta": 2}, 4: {"packed_mud": 4, "white_terracotta": 1, "brown_wool": 2}}
    for z in range(z0, z1 + 1):
        costela = z in (z0, 5, z1 - 1)
        k = 1 if z == z1 else 0  # fundo arredondado
        for s in (-1, 1):
            for y in (1, 2, 3, 4):
                x = cx + s * (off[y] - k)
                if costela:
                    b.set(x, y, z, "bone_block") if y == 4 else log(b, x, y, z, "stripped_dark_oak_log")
                else:
                    put(b, r, x, y, z, pintura.get(y, PELE))
            inw = "w" if s > 0 else "e"
            mat = "spruce_stairs" if costela else "dark_oak_stairs" if z % 2 else "mangrove_stairs"
            b.stair(cx + s * (4 - k), 4, z, mat, inw)
            b.stair(cx + s * (3 - k), 5, z, mat, inw)
            if costela:
                b.set(cx + s * 2, 5, z, "bone_block", pillar_axis="x")
                b.set(cx + s * 2, 6, z, "pale_oak_fence")
                if s < 0 or z > z0:
                    b.set(cx + s * 2, 7, z, "pale_oak_fence")
            else:
                put(b, r, cx + s * (2 - k), 5, z, PELE)
            b.stair(cx + s * (1 if not k else 0), 6, z, mat, inw)
        for dx in (-1, 0, 1):
            if not (k and dx):
                if costela:
                    b.set(cx + dx, 5, z, "bone_block", pillar_axis="x")
                else:
                    put(b, r, cx + dx, 5, z, PELE)
        if not k:
            log(b, cx, 6, z, "spruce_log", "z")
    for dx in range(-2, 3):  # fundo
        for y in range(1, 5):
            if (cx + dx, y, z1) not in b.b:
                put(b, r, cx + dx, y, z1, {"red_terracotta": 1, "brown_wool": 3} if y == 3 else PELE)
    b.set(cx, 3, z1, "white_terracotta")
    for s in (-1, 1):  # boca: peles pintadas recolhidas
        for y in (1, 2):
            b.set(cx + s * 3, y, z0, "brown_wool")
        b.set(cx + s * 3, 3, z0, "red_terracotta")
        for y in (1, 2):
            log(b, cx + s * 2, y, z0, "stripped_dark_oak_log")
        log(b, cx + s * 2, 3, z0, "stripped_dark_oak_log")
    for dx, m in zip(range(-2, 3), ("red", "white", "red", "white", "red")):
        b.set(cx + dx, 4, z0, ("white_terracotta" if dx == 0 else "red_terracotta" if m == "red" else "brown_terracotta"))
    for dx in (-1, 0, 1):
        franja(b, cx + dx, 4, z0 - 1, "s", "mangrove" if dx else "spruce")
    # crânio com galhada sobre a entrada
    b.set(cx, 5, z0 - 1, "bone_block", pillar_axis="z")
    b.set(cx, 6, z0 - 1, "bone_block")
    b.stair(cx, 6, z0 - 2, "smooth_quartz_stairs", "s", top=True)
    for s in (-1, 1):
        for dx, y, m in ((1, 6, "jungle_fence"), (2, 6, "jungle_fence"), (2, 7, "jungle_fence"), (3, 7, "pale_oak_fence"), (2, 8, "pale_oak_fence")):
            b.set(cx + dx * s, y, z0 - 1, m)
    for z, n in ((3, 2), (5, 2), (7, 1)):  # espinhos de osso na cumeeira
        poste(b, cx, z, n, "pale_oak_fence", 7)
    vazio(b, cx - 3, 1, z0, cx + 3, 3, z1 - 1)
    vazio(b, cx - 2, 4, z0 + 1, cx + 2, 4, z1 - 1)
    vazio(b, cx - 1, 1, 0, cx + 1, 3, z0 - 1)
    for s, z in ((-1, 0), (1, 1)):  # totens laterais de osso, desiguais
        x = cx + s * 4
        log(b, x, 1, z, "stripped_dark_oak_log")
        if s < 0:
            b.set(x, 2, z, "bone_block")
            b.set(x, 3, z, "pale_oak_fence")
        else:
            b.set(x, 2, z, "pale_oak_fence")
        velas(b, cx + s * 3, 1, 1, 3 if s < 0 else 2)
    # interior ritual
    b.set(cx, 1, 8, "lectern", **{"minecraft:cardinal_direction": "north"})
    b.set(cx - 2, 1, 8, "bone_block")
    velas(b, cx - 2, 2, 8, 4)
    b.set(cx + 1, 1, 8, "cauldron", cauldron_liquid="water", fill_level=0)
    bau(b, cx + 3, 1, 7, "west")
    b.set(cx - 3, 1, 6, "bone_block", pillar_axis="z")
    b.set(cx - 3, 1, 4, "decorated_pot", direction=0)
    velas(b, cx - 3, 1, 7, 2)
    for x, z, m in ((cx, 6, "red"), (cx - 1, 6, "white"), (cx + 1, 6, "white"), (cx, 5, "white"), (cx, 7, "orange")):
        b.set(x, 1, z, m + "_carpet")
    musgo(b, r, .12)
    mato(b, r, 10)
    return finalizar(b)


# ------------------------------------------------------------------ missões: cone de peles com varas
def tenda_missoes():
    r = random.Random(41)
    b = Build("mudapele_tenda_missoes", 11, 9, 11)
    cx, cz = 5, 6
    DOORS[b.name] = (cx, 2)
    chao(b, r, cx, 5, 5.4, 5.6)
    raio = {1: 4.3, 2: 4.0, 3: 3.5, 4: 2.9, 5: 2.3, 6: 1.6}
    for y, R in raio.items():
        for x in range(11):
            for z in range(11):
                dist = math.hypot(x - cx, z - cz)
                if dist > R:
                    continue
                if dist <= R - 1.25 and y < 6:
                    b.set(x, y, z, "air")
                    continue
                gomo = int((math.atan2(z - cz, x - cx) + math.pi) / (math.pi / 4)) % 3  # gomos de pele costurada
                pal = [PELE, PELE_CINZA, {"packed_mud": 4, "brown_wool": 1}][gomo]
                if y == 4:
                    pal = {"brown_terracotta": 3, "red_terracotta": 2}
                put(b, r, x, y, z, pal)
                if y >= 2 and dist > raio.get(y + 1, 0):  # suaviza o degrau
                    dx, dz = x - cx, z - cz
                    h = ("w" if dx > 0 else "e") if abs(dx) >= abs(dz) else ("n" if dz > 0 else "s")
                    b.stair(x, y, z, "spruce_stairs" if gomo != 1 else "dark_oak_stairs", h)
    log(b, cx, 7, cz, "spruce_log")  # varas cruzando o topo
    for sx, sz in ((-1, 0), (1, 0), (0, -1), (0, 1)):
        b.set(cx + sx, 7, cz + sz, "spruce_fence")
        b.set(cx + sx, 8, cz + sz, "spruce_fence")
    for s in (-1, 1):  # portal avançado
        for y in (1, 2, 3):
            log(b, cx + s * 2, y, 2, "stripped_spruce_log" if y == 2 else "spruce_log")
        log(b, cx + s * 2, 4, 2, "oak_log", "z")
        viga(b, cx + s, 5, 2, s, 2, "spruce")
    for dx in (-1, 0, 1):
        log(b, cx + dx, 4, 2, "spruce_log", "x")
        franja(b, cx + dx, 4, 1, "s")
    log(b, cx, 5, 2, "stripped_spruce_log")
    for x in range(cx - 1, cx + 2):
        for z in range(0, 4):
            for y in (1, 2, 3):
                b.set(x, y, z, "air")
    # assentos em volta (ao lado da boca) e troféus
    for x, z, ax in ((1, 1, "x"), (2, 1, "x"), (8, 1, "x"), (9, 2, "z"), (9, 3, "z"), (0, 3, "z")):
        log(b, x, 1, z, "stripped_spruce_log", ax)
    for x, z in ((0, 0), (10, 0)):
        log(b, x, 1, z, "spruce_log")
        b.set(x, 2, z, "spruce_fence")
        b.set(x, 3, z, "bone_block")
        b.set(x, 4, z, "pale_oak_fence")
        s = 1 if x == 0 else -1
        b.set(x + s, 3, z, "jungle_fence")
        b.set(x + s, 4, z, "jungle_fence")
    b.set(cx, 6, 2, "bone_block")  # troféu sobre o portal
    for s in (-1, 1):
        for dx, y, m in ((1, 6, "jungle_fence"), (1, 7, "jungle_fence"), (2, 7, "jungle_fence"), (2, 8, "pale_oak_fence")):
            b.set(cx + dx * s, y, 2, m)
    # interior: roda de ouvintes
    for x, z, ax in ((cx - 2, 5, "z"), (cx - 2, 6, "z"), (cx + 2, 6, "z")):
        log(b, x, 1, z, "stripped_oak_log", ax)
    for x, z in ((cx, 6), (cx - 1, 6), (cx + 1, 6), (cx, 7), (cx, 5)):
        b.set(x, 1, z, "orange_carpet" if (x, z) == (cx, 6) else "brown_carpet")
    bau(b, cx + 1, 1, 8, "north")
    b.set(cx - 1, 1, 8, "bone_block", pillar_axis="x")
    velas(b, cx - 1, 2, 8, 3)
    velas(b, cx + 2, 1, 7, 2)
    musgo(b, r, .08)
    mato(b, r, 9)
    return finalizar(b)


# ------------------------------------------------------------------ guarda: tenda pontuda em A, lanças de osso
def tenda_guarda():
    r = random.Random(51)
    b = Build("mudapele_tenda_guarda", 11, 9, 11)
    cx, z0, z1 = 5, 3, 9
    DOORS[b.name] = (cx, z0)
    chao(b, r, cx, 5.5, 5.2, 5.4)
    off = {1: 4, 2: 3, 3: 3, 4: 2, 5: 1, 6: 0}
    for z in range(z0, z1 + 1):
        vara = z in (z0, 6, z1)
        for s in (-1, 1):
            inw = "w" if s > 0 else "e"
            for y in (1, 2, 3, 4, 5):
                if vara:
                    log(b, cx + s * off[y], y, z, "spruce_log")
                else:
                    put(b, r, cx + s * off[y], y, z, PELE if (y + z) % 4 else PELE_CINZA)
            for y in (2, 4, 5, 6):
                b.stair(cx + s * off[y - 1], y, z, "spruce_stairs" if vara else r.choice(["dark_oak_stairs", "mud_brick_stairs", "dark_oak_stairs"]), inw)
        log(b, cx, 6, z, "spruce_log", "z")
    log(b, cx, 6, z0 - 1, "oak_log", "z")
    for z in (z0, z1):  # cavaletes em X bem acima da cumeeira
        log(b, cx, 7, z, "stripped_spruce_log")
        for s in (-1, 1):
            viga(b, cx + s, 7, z, s, 2, "spruce")
    for dx in range(-3, 4):
        for y in range(1, 6):
            if abs(dx) < off[y] and (cx + dx, y, z1) not in b.b:
                put(b, r, cx + dx, y, z1, PELE)
    for s in (-1, 1):  # abas da frente
        for y in (1, 2, 3):
            log(b, cx + s * 2, y, z0, "stripped_spruce_log")
        put(b, r, cx + s * 3, 1, z0, PELE)
    for dx in (-1, 0, 1):
        log(b, cx + dx, 4, z0, "spruce_log", "x")
        franja(b, cx + dx, 4, z0 - 1, "s", "dark_oak" if dx else "mud_brick")
    b.set(cx, 5, z0, "bone_block")
    b.set(cx, 5, z0 - 1, "bone_block", pillar_axis="z")
    for s in (-1, 1):
        b.stair(cx + s, 5, z0 - 1, "smooth_quartz_stairs", "w" if s > 0 else "e", top=True)
        b.set(cx + s, 5, z0, "brown_terracotta")
    vazio(b, cx - 3, 1, z0, cx + 3, 1, z1 - 1)
    vazio(b, cx - 2, 2, z0, cx + 2, 3, z1 - 1)
    vazio(b, cx - 1, 4, z0 + 1, cx + 1, 4, z1 - 1)
    vazio(b, cx - 1, 1, 0, cx + 1, 3, z0 - 1)
    # paliçada torta de lanças de osso
    for x, z, n in ((0, 1, 3), (1, 0, 2), (3, 0, 1), (7, 1, 2), (9, 0, 3), (10, 2, 2), (0, 5, 2), (10, 6, 3), (0, 9, 1), (10, 9, 2)):
        log(b, x, 1, z, "stripped_dark_oak_log" if n > 2 else "spruce_log")
        poste(b, x, z, n, "pale_oak_fence", 2)
    for x in (7, 9):  # cavalete de armas
        poste(b, x, 2, 2)
    b.set(8, 2, 2, "spruce_fence")
    b.set(8, 1, 2, "grindstone", attachment="standing", direction=0)
    b.set(2, 1, 2, "smithing_table")
    velas(b, 2, 2, 2, 2)
    b.set(cx - 2, 1, 6, "brown_carpet")
    b.set(cx - 2, 1, 7, "brown_carpet")
    b.set(cx - 2, 1, 8, "white_carpet")
    bau(b, cx + 2, 1, 8, "west")
    b.set(cx + 3, 1, 6, "barrel", facing_direction=1)
    b.set(cx, 1, 8, "bone_block", pillar_axis="x")
    velas(b, cx, 2, 8, 2)
    mato(b, r, 10)
    return finalizar(b)


# ------------------------------------------------------------------ morador 1: meia-água numa raiz gigante
def tenda_morador1():
    r = random.Random(71)
    b = Build("mudapele_tenda_morador1", 11, 9, 11)
    cx, z0, z1 = 5, 2, 8
    DOORS[b.name] = (cx, z0)
    chao(b, r, cx, 5, 5.3, 5)
    raiz_ = {"dark_oak_log": 4, "spruce_log": 3, "mangrove_log": 2}
    # toco da raiz gigante, ao fundo à direita, com ponta quebrada
    for p in ((9, 1, 8), (9, 2, 8), (9, 3, 8), (9, 4, 8), (9, 5, 8), (9, 6, 8), (8, 6, 8), (8, 7, 8), (10, 1, 8), (10, 2, 8),
              (10, 1, 7), (8, 1, 8), (8, 4, 8), (8, 5, 8), (9, 1, 7), (9, 2, 7), (8, 8, 8)):
        put(b, r, *p, raiz_)
    for p in ((10, 1, 2), (10, 0, 3), (10, 1, 3), (7, 1, 9), (8, 1, 9), (9, 1, 9), (10, 1, 9), (10, 1, 6)):
        b.set(*p, "mangrove_roots")
    b.stair(10, 3, 8, "dark_oak_stairs", "w")
    b.stair(7, 8, 8, "dark_oak_stairs", "e")
    # pele única descendo da raiz até o chão do outro lado
    perfil = {1: 2, 2: 3, 3: 4, 4: 4, 5: 4, 6: 5, 7: 5, 8: 5}
    couro = {"packed_mud": 5, "light_gray_terracotta": 3}
    for z in range(z0, z1 + 1):
        vara = z in (z0, 5, z1)
        for x, y in perfil.items():
            if vara:
                log(b, x, y, z, "stripped_spruce_log", "x")
            else:
                put(b, r, x, y, z, couro if z < 7 else PELE)
        for x, y in ((1, 3), (2, 4), (5, 5)):
            b.stair(x, y, z, "spruce_stairs" if vara else "mud_brick_stairs", "e")
        put(b, r, 1, 1, z, PELE)
        for y in range(1, perfil[8]):  # parede sob o lado alto
            if (8, y, z) not in b.b:
                log(b, 8, y, z, "spruce_log") if vara else put(b, r, 8, y, z, PELE)
    for x in range(2, 8):  # fundo
        for y in range(1, perfil[x]):
            if (x, y, z1) not in b.b:
                put(b, r, x, y, z1, {"brown_terracotta": 2, "brown_wool": 2, "packed_mud": 1})
    # arco da raiz passando por cima da pele, pés no chão dos dois lados
    for x, y in ((0, 1), (0, 2), (0, 3), (1, 3), (1, 4), (2, 4), (2, 5), (2, 6), (3, 6), (4, 6), (4, 7), (5, 7), (6, 7), (7, 7), (8, 7),
                 (8, 6), (9, 6), (9, 5), (9, 4), (9, 3), (9, 2), (9, 1)):
        log(b, x, y, 4, "dark_oak_log")
    for x, y, h in ((0, 4, "e"), (1, 5, "e"), (3, 7, "e"), (9, 7, "w")):
        b.stair(x, y, 4, "dark_oak_stairs", h)
    b.stair(1, 2, 4, "dark_oak_stairs", "w", top=True)
    b.stair(3, 5, 4, "dark_oak_stairs", "w", top=True)
    for y in (1, 2, 3):  # frente: esteios e pele recolhida
        log(b, 3, y, z0, "stripped_spruce_log")
        log(b, 7, y, z0, "stripped_spruce_log")
    for y in (1, 2):
        put(b, r, 2, y, z0, PELE_CINZA)
    for x in (4, 6):
        franja(b, x, 4, z0 - 1, "s")
    franja(b, 5, 4, z0 - 1, "s", "spruce")
    log(b, 3, 4, z0 - 1, "stripped_oak_log", "z")
    log(b, 7, 5, z0 - 1, "stripped_oak_log", "z")
    log(b, 7, 4, z0 - 1, "stripped_oak_log", "z")
    vazio(b, 2, 1, z0, 7, 2, z1 - 1)
    vazio(b, 3, 3, z0, 7, 3, z1 - 1)
    vazio(b, 4, 4, z0 + 1, 7, 4, z1 - 1)
    vazio(b, 4, 1, 0, 6, 3, z0 - 1)
    for x, z, m in ((3, 6, "brown"), (3, 7, "brown"), (4, 7, "white")):
        b.set(x, 1, z, m + "_carpet")
    b.set(2, 1, 4, "barrel", facing_direction=1)
    b.set(2, 1, 6, "decorated_pot", direction=0)
    bau(b, 7, 1, 7, "west")
    b.set(7, 1, 4, "loom", direction=3)
    velas(b, 7, 2, 4, 3)
    b.set(1, 1, 1, "barrel", facing_direction=1)
    b.set(2, 1, 1, "cauldron", cauldron_liquid="water", fill_level=0)
    musgo(b, r, .22)
    for z in (4, 6):
        cipo(b, 0, 2, z, "e", 2)
    cipo(b, 10, 4, 4, "w", 3)
    mato(b, r, 10)
    return finalizar(b)


# ------------------------------------------------------------------ curtume e adereços
def quadro_pele(b, x, z, pele="packed_mud", centro="stripped_jungle_wood"):
    """cavalete de 5 de largura: pés abertos em A, travessão que sobra e couro aberto em estrela"""
    for s in (0, 4):
        poste(b, x + s, z, 4)
        b.set(x + s, 1, z + 1, "spruce_fence")
        b.set(x + s, 1, z - 1, "spruce_fence")
        if b.size[1] > 5:
            b.set(x + s, 5, z, "spruce_fence")
    for i in range(1, 4):
        b.set(x + i, 4, z, "spruce_fence")
    for i, y, m in ((1, 3, pele), (2, 3, centro), (3, 3, pele), (1, 2, pele), (2, 2, centro), (3, 2, pele), (1, 1, pele), (3, 1, pele)):
        b.set(x + i, y, z, m)


def curtume():
    r = random.Random(81)
    b = Build("mudapele_curtume", 11, 7, 9)
    chao(b, r, 5, 4, 5.3, 4.4)
    quadro_pele(b, 0, 6)
    quadro_pele(b, 6, 5, "brown_wool", "packed_mud")
    fogo(b, 4, 1, 3)  # caldeirão sobre o fogo, calçado com pedras
    b.set(4, 2, 3, "cauldron", cauldron_liquid="water", fill_level=0)
    for x, z, m in ((3, 3, "cobblestone"), (5, 3, "cobblestone"), (3, 2, "andesite"), (5, 2, "cobblestone")):
        b.slab(x, 1, z, m + "_slab")
    b.set(4, 1, 4, "cobblestone_wall")
    b.set(1, 1, 3, "composter", composter_fill_level=8)  # tinas, barris, bancada
    b.set(1, 1, 2, "composter", composter_fill_level=4)
    b.set(0, 1, 3, "barrel", facing_direction=1)
    b.set(0, 2, 3, "brown_carpet")
    b.set(2, 1, 1, "barrel", facing_direction=4)
    log(b, 7, 1, 1, "stripped_spruce_log", "x")
    log(b, 8, 1, 1, "stripped_spruce_log", "x")
    b.set(8, 2, 1, "brown_carpet")
    for z in (1, 4):  # varal de secagem ao longo de z, com tiras penduradas
        poste(b, 10, z, 3)
    for z in (2, 3):
        b.set(10, 3, z, "spruce_fence")
        b.set(10, 2, z, "mud_brick_wall" if z == 2 else "granite_wall")
    mato(b, r, 7)
    return finalizar(b)


def fogueira():
    r = random.Random(91)
    b = Build("mudapele_fogueira", 5, 3, 5)
    chao(b, r, 2, 2, 2.3, 2.3)
    b.set(2, 0, 2, "cobblestone")
    fogo(b, 2, 1, 2)
    for x, z, m in ((1, 1, "cobblestone"), (3, 3, "andesite"), (3, 1, "andesite"), (1, 3, "cobblestone")):
        b.slab(x, 1, z, m + "_slab")
    for x, z, ax in ((0, 1, "z"), (0, 2, "z"), (2, 4, "x"), (3, 4, "x")):
        log(b, x, 1, z, "stripped_spruce_log", ax)
    log(b, 4, 1, 2, "spruce_log", "z")
    b.set(4, 1, 1, "pale_oak_fence")
    b.set(4, 0, 4, "moss_block")
    b.set(4, 1, 4, "short_grass")
    return finalizar(b)


def varal():
    r = random.Random(92)
    b = Build("mudapele_varal", 5, 5, 3)
    chao(b, r, 2, 1, 2.6, 1.5)
    quadro_pele(b, 0, 1)
    for x, m in ((1, "short_grass"), (4, "fern")):
        b.set(x, 0, 0, "moss_block")
        b.set(x, 1, 0, m)
    return finalizar(b)


def raiz():
    r = random.Random(93)
    b = Build("mudapele_raiz", 5, 5, 5)
    chao(b, r, 2, 2, 2.4, 2.4)
    mad = {"dark_oak_log": 4, "spruce_log": 2, "mangrove_log": 2}
    for p in ((0, 1, 1), (0, 2, 1), (0, 2, 2), (1, 2, 2), (1, 3, 2), (2, 3, 2), (2, 4, 2), (2, 3, 3), (3, 3, 3), (4, 3, 3), (4, 2, 3), (4, 1, 3)):
        put(b, r, *p, mad)
    b.stair(0, 3, 2, "dark_oak_stairs", "e")
    b.stair(1, 4, 2, "dark_oak_stairs", "e")
    b.stair(3, 4, 2, "dark_oak_stairs", "w")
    b.stair(1, 1, 1, "spruce_stairs", "w")
    b.stair(3, 1, 3, "spruce_stairs", "e")
    for p in ((0, 1, 2), (4, 1, 2), (3, 1, 4), (4, 1, 4), (0, 1, 0)):
        b.set(*p, "mangrove_roots")
    b.set(4, 4, 3, "moss_carpet")
    b.set(2, 4, 3, "moss_block")
    for x, z, m in ((2, 1, "brown_mushroom"), (1, 3, "red_mushroom"), (3, 1, "red_mushroom"), (2, 0, "short_grass")):
        b.set(x, 0, z, "podzol")
        b.set(x, 1, z, m)
    b.set(2, 2, 2, "hanging_roots")
    return finalizar(b)


# ------------------------------------------------------------------ checagem, saída
def checar(b):
    """sem blocos soltos; nas tendas: boca livre, interior 3x3x3, baú"""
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
    for (x, y, z), (n, _) in b.b.items():
        if n.endswith(("_carpet", "candle", "campfire", "short_grass", "fern", ":brown_mushroom", "red_mushroom")) and b.get(x, y - 1, z) in (None, AIR):
            erros.append(f"sem apoio {n} {(x, y, z)}")
        if n.endswith("hanging_roots") and b.get(x, y + 1, z) in (None, AIR):
            erros.append(f"raiz pendente sem apoio {(x, y, z)}")
    if b.name in DOORS:
        cx, z = DOORS[b.name]
        for dz in (-2, -1, 0, 1):
            erros += [f"boca obstruída {(cx, y, z + dz)} {b.get(cx, y, z + dz)}" for y in (1, 2) if b.get(cx, y, z + dz) != AIR]
            if b.get(cx, 0, z + dz) in (None, AIR):
                erros.append(f"sem piso na boca {(cx, z + dz)}")
        largo = [zz for zz in range(z + 1, b.size[2])
                 if all(b.get(cx + dx, y, zz) == AIR or "carpet" in (b.get(cx + dx, y, zz) or "") for dx in (-1, 0, 1) for y in (1, 2, 3))]
        if len(largo) < 2:
            erros.append(f"interior estreito {largo}")
        x, y, zz = CHESTS[b.name]
        if b.get(x, y, zz) != "minecraft:chest" or b.get(x, y + 1, zz) not in (AIR, None):
            erros.append(f"baú {CHESTS[b.name]} {b.get(x, y, zz)} {b.get(x, y + 1, zz)}")
    for e in erros:
        print("ERRO", b.name, e)
    return not erros


TUDO = [totem, tenda_mercador, tenda_mestre, tenda_missoes, tenda_guarda, tenda_morador1, tenda_morador2, curtume, fogueira, varal, raiz]


def folha_vila(builds, path):
    cards = []
    for b in builds:
        im = render(b, 25, 22, 17 if b.size[0] > 5 else 22)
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


# ------------------------------------------------------------------ vila montada
CONCEITO = ROOT / "docs/concept/ref_raw/mudapele_village_1.webp"
P = "mudapele_"
# +x = esquerda da imagem, -z = primeiro plano. facing: 0 norte(-z), 1 oeste(-x), 2 sul(+z), 3 leste(+x)
PREDIOS = [("totem", 0, 0, 0), ("tenda_mercador", 14, 11, 0), ("tenda_morador2", -13, 12, 0), ("tenda_missoes", -25, 12, 3),
           ("tenda_mestre", -19, -2, 3), ("tenda_guarda", 20, -2, 1), ("tenda_morador1", 16, -16, 1), ("curtume", -13, -16, 2)]
ADERECOS = [("fogueira", 6, -11, 0), ("fogueira", -10, 3, 0), ("fogueira", 10, 1, 0),
            ("varal", 11, -7, 1), ("varal", -10, -7, 3), ("varal", -5, 11, 0), ("varal", 5, 10, 0), ("varal", -4, -20, 0),
            ("raiz", 25, -12, 1), ("raiz", 25, 9, 0), ("raiz", -6, 25, 3), ("raiz", -23, -15, 2), ("raiz", 6, 22, 0), ("raiz", -12, 22, 2), ("raiz", 7, -24, 1)]
SOLO = {"grass_block": 30, "moss_block": 24, "podzol": 20, "coarse_dirt": 18, "dirt_with_roots": 8}
# destinos das trilhas; o traçado desvia sozinho das construções (ver rota)
CAMINHOS = [((0, -30), (0, -9), "coarse_dirt"), ((0, -9), (13, -3), "packed_mud"), ((0, -9), (-13, -3), "packed_mud"),
            ((0, -9), (13, 4), "grass_path"), ((0, -9), (-14, 6), "grass_path"), ((-14, 6), (-19, 12), "grass_path"),
            ((0, -9), (9, -17), "coarse_dirt"), ((0, -9), (-7, -13), "coarse_dirt")]
RAIO = 36
NOTAS = ("Praça de terra batida ao redor do totem; a frente (-z) fica aberta como eixo de chegada e o crânio olha para lá. "
         "Fogo só no chão (fogueiras e caldeirão), sem lanternas em postes. Fora dos .mcstructure e por conta do gerador: "
         "capim e samambaia espalhados (~16% do solo de grama/musgo, nunca nos caminhos), árvores altas de selva com cipós "
         "e raízes grandes em anel a partir do raio 30, penumbra e vaga-lumes. Caminhos com 2 blocos de largura: o segmento vai de from a to ocupando também +1 em x e em z, "
         "só no piso e só onde não há construção em y=1. "
         "dx/dz = célula central da construção já girada (canto = dx - largura//2).")

GIRO_LADO = ["north", "east", "south", "west"]


def girar_estado(k, v, n):
    lado = lambda nome: GIRO_LADO[(GIRO_LADO.index(nome) + n) % 4]
    if k == "weirdo_direction":
        nome = {0: "east", 1: "west", 2: "south", 3: "north"}[v]
        return k, {"east": 0, "west": 1, "south": 2, "north": 3}[lado(nome)]
    if k == "pillar_axis" and n % 2:
        return k, {"x": "z", "z": "x"}.get(v, v)
    if k == "minecraft:cardinal_direction":
        return k, lado(v)
    if k == "facing_direction" and v > 1:
        return k, {"north": 2, "south": 3, "west": 4, "east": 5}[lado({2: "north", 3: "south", 4: "west", 5: "east"}[v])]
    if k == "vine_direction_bits":
        bits = {1: "south", 2: "west", 4: "north", 8: "east"}
        inv = {a: c for c, a in bits.items()}
        return k, sum(inv[lado(bits[i])] for i in bits if v & i)
    if k.startswith(("minecraft:connection_", "wall_connection_type_")):
        pre, nome = k.rsplit("_", 1)
        return pre + "_" + lado(nome), v
    return k, v


def girar(b, facing):
    """devolve (largura, profundidade, blocos) com a porta voltada para `facing`"""
    w, _, d = b.size
    n = {0: 0, 3: 1, 2: 2, 1: 3}[facing]  # quartos de volta no sentido horário
    pos = [lambda x, z: (x, z), lambda x, z: (d - 1 - z, x), lambda x, z: (w - 1 - x, d - 1 - z), lambda x, z: (z, w - 1 - x)][n]
    out = {}
    for (x, y, z), (nome, st) in b.b.items():
        X, Z = pos(x, z)
        out[X, y, Z] = (nome, tuple(sorted(girar_estado(k, v, n) for k, v in st)))
    return (d, w, out) if n % 2 else (w, d, out)


def rota(livre, a, c):
    """trilha em L/zigue-zague (menos curvas possível) só por células livres; devolve os vértices"""
    fila, visto = [(0, a, -1, [a])], set()
    while fila:
        custo, p, rumo, cam = heapq.heappop(fila)
        if p == c:
            return [cam[0]] + [cam[i] for i in range(1, len(cam) - 1)
                               if (cam[i][0] - cam[i - 1][0], cam[i][1] - cam[i - 1][1]) != (cam[i + 1][0] - cam[i][0], cam[i + 1][1] - cam[i][1])] + [c]
        if (p, rumo) in visto:
            continue
        visto.add((p, rumo))
        for i, (dx, dz) in enumerate(((1, 0), (-1, 0), (0, 1), (0, -1))):
            q = (p[0] + dx, p[1] + dz)
            if max(map(abs, q)) <= 34 and livre(q):
                heapq.heappush(fila, (custo + 1 + (3 if i != rumo else 0), q, i, cam + [q]))
    return None


def montar(builds):
    por_nome = {b.name: b for b in builds}
    r = random.Random(123)
    lado = 2 * RAIO + 1
    v = Build("vila", lado, 19, lado)
    for x in range(lado):
        for z in range(lado):
            if math.hypot(x - RAIO, z - RAIO) <= RAIO:
                v.set(x, 0, z, pick(r, SOLO))
    for x in range(-9, 10):  # praça
        for z in range(-9, 10):
            if math.hypot(x, z) < 8.6 + r.uniform(-1.5, .8):
                v.set(RAIO + x, 0, RAIO + z, pick(r, {"coarse_dirt": 5, "packed_mud": 3, "moss_block": 1, "podzol": 1}))
    caixas, erros = [], []
    for i, (curto, dx, dz, facing) in enumerate(PREDIOS + ADERECOS):
        w, d, blocos = girar(por_nome[P + curto], facing)
        x0, z0 = dx - w // 2, dz - d // 2
        caixa, predio = (x0, z0, x0 + w - 1, z0 + d - 1), i < len(PREDIOS)
        if any(math.hypot(x, z) > 40 for x in caixa[0::2] for z in caixa[1::2]):
            erros.append(f"{curto} fora do raio 40")
        for nome2, c2, predio2 in caixas:
            folga = max(c2[0] - caixa[2], caixa[0] - c2[2], c2[1] - caixa[3], caixa[1] - c2[3]) - 1
            if folga < (2 if predio and predio2 else 1):
                erros.append(f"{curto} {(dx, dz)} encosta em {nome2} (folga {folga})")
        caixas.append((curto, caixa, predio))
        for (x, y, z), c in blocos.items():
            X, Z = RAIO + x0 + x, RAIO + z0 + z
            if 0 <= X < lado and 0 <= Z < lado:
                v.b[X, y, Z] = c
    def livre(p):  # a trilha tem 2 de largura
        return all(v.get(RAIO + p[0] + ox, 1, RAIO + p[1] + oz) in (None, AIR) for ox in (0, 1) for oz in (0, 1))

    trilha, trechos = set(), []
    for a, c, bloco in CAMINHOS:
        pontos = rota(livre, a, c)
        if not pontos:
            erros.append(f"sem rota {a} -> {c}")
            continue
        for p0, p1 in zip(pontos, pontos[1:]):
            trechos.append((p0, p1, bloco))
            passos = max(abs(p1[0] - p0[0]), abs(p1[1] - p0[1]))
            for i in range(passos + 1):
                px, pz = (p0[k] + (p1[k] - p0[k]) * i // max(passos, 1) for k in (0, 1))
                for ox in (0, 1):
                    for oz in (0, 1):
                        cel = (RAIO + px + ox, 0, RAIO + pz + oz)
                        trilha.add(cel[0::2])
                        v.set(*cel, bloco if r.random() < .8 else "coarse_dirt")
    for (x, y, z), (n, _) in sorted(v.b.items()):  # vegetação rasteira (só na prévia; ver notes)
        if y == 0 and n in ("minecraft:grass_block", "minecraft:moss_block") and (x, 1, z) not in v.b and (x, z) not in trilha and r.random() < .16:
            v.set(x, 1, z, r.choice(["short_grass", "short_grass", "fern"]))
    for e in erros:
        print("ERRO layout:", e)
    layout = {"footprint": RAIO, "landmark": P + "totem",
              "buildings": [{"id": P + i, "dx": x, "dz": z, "facing": f} for i, x, z, f in PREDIOS],
              "props": [{"id": P + i, "dx": x, "dz": z, "facing": f} for i, x, z, f in ADERECOS],
              "ground": [{"block": "minecraft:" + k, "weight": w} for k, w in SOLO.items()],
              "paths": [{"from": list(a), "to": list(c), "block": "minecraft:" + m} for a, c, m in trechos],
              "notes": NOTAS}
    (ROOT / "art/vilas/mudapele_layout.json").write_text(json.dumps(layout, ensure_ascii=False, indent=1) + "\n")
    cena = render(v, 4, 27, 24, ground=False, bg=(34, 48, 56))
    x0, y0, x1, y1 = ImageChops.difference(cena, Image.new("RGB", cena.size, (34, 48, 56))).getbbox()
    cena = cena.crop((max(0, x0 - 12), max(0, y0 - 12), min(cena.width, x1 + 12), min(cena.height, y1 + 12)))
    conceito = Image.open(CONCEITO).convert("RGB")
    conceito = conceito.resize((cena.width, round(conceito.height * cena.width / conceito.width)))
    s = Image.new("RGB", (cena.width, conceito.height + cena.height + 8), (30, 32, 36))
    s.paste(conceito, (0, 0))
    s.paste(cena, (0, conceito.height + 8))
    s.save(ROOT / "art/vilas/previews/mudapele_vila_montada.png")
    return not erros


if __name__ == "__main__":
    prev = ROOT / "art/vilas/previews"
    builds, ok = [], True
    for f in TUDO:
        b = f()
        ok &= checar(b)
        b.save(ROOT / f"addon/BP/structures/fendas/{b.name}.mcstructure")
        sheet(b, prev / f"{b.name}.png", scale=22 if b.size[0] > 5 else 30, cut=3 if b.name in DOORS else b.size[1])
        builds.append(b)
        print(b.name, b.size, "baú", CHESTS.get(b.name), sum(n != AIR for n, _ in b.b.values()), "blocos +", sum(n == AIR for n, _ in b.b.values()), "ar")
    folha_vila(builds, prev / "mudapele_vila.png")
    ok &= montar(builds)
    sys.exit(0 if ok else 1)
