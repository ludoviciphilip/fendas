"""Vila Feérica (docs/concept/ref_raw/feerico_village_1.webp): trono-cogumelo, seis casas, jardim de orvalho e adereços.

Porta em z = 0; y = 0 é o piso. Gera também feerico_layout.json. Rodar: /usr/bin/python3 art/vilas/feerico.py
"""
import json, math, random, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "addon/scripts"))
from vila_kit import Build, render, sheet, girar, ROOT
from PIL import Image, ImageDraw

AIR = "minecraft:air"
CHESTS, DOORS = {}, {}

CHAO = {"moss_block": 6, "grass_block": 3, "podzol": 2, "dirt_with_roots": 1}
PEDRA = {"mossy_cobblestone": 4, "moss_block": 4, "mossy_stone_bricks": 2, "cobblestone": 1}
CAULE = {"mushroom_stem": 6, "stripped_pale_oak_wood": 2, "stripped_birch_wood": 2}
TABUA = {"spruce_planks": 4, "stripped_spruce_wood": 2, "oak_planks": 1}

FACE_LICHEN = {"down": 1, "up": 2, "s": 4, "w": 8, "n": 16, "e": 32}
VIZ = {"n": (0, 0, -1), "s": (0, 0, 1), "w": (-1, 0, 0), "e": (1, 0, 0), "up": (0, 1, 0), "down": (0, -1, 0)}
PLANTAS = ("short_grass", "fern", "allium", "cornflower", "blue_orchid", "lily_of_the_valley", "brown_mushroom", "red_mushroom", "pink_petals", "firefly_bush")


# ------------------------------------------------------------------ utilidades
def pick(r, pesos):
    return r.choices(list(pesos), list(pesos.values()))[0]


def dentro(b, x, y, z):
    return 0 <= x < b.size[0] and 0 <= y < b.size[1] and 0 <= z < b.size[2]


def bloco(b, r, x, y, z, nome):
    """coloca com o estado padrão certo para caule/capa/madeira"""
    if not dentro(b, x, y, z):
        return
    if nome == "mushroom_stem":
        b.set(x, y, z, nome, huge_mushroom_bits=15)
    elif nome.endswith("_mushroom_block"):
        b.set(x, y, z, nome, huge_mushroom_bits=14)
    elif nome == "poro":  # miolo claro do cogumelo, em todas as faces
        b.set(x, y, z, "brown_mushroom_block", huge_mushroom_bits=0)
    elif nome.endswith(("_wood", "_log", "_froglight")):
        b.set(x, y, z, nome, pillar_axis="y")
    else:
        b.set(x, y, z, nome)


def put(b, r, x, y, z, pesos):
    bloco(b, r, x, y, z, pick(r, pesos))


def livre(b, x, y, z):
    return dentro(b, x, y, z) and b.get(x, y, z) in (None, AIR)


def disco(b, cx, cz, R, Rin: float = -1):
    for x in range(int(cx - R) - 1, int(cx + R) + 2):
        for z in range(int(cz - R) - 1, int(cz + R) + 2):
            d = math.hypot(x - cx, z - cz)
            if Rin < d <= R and 0 <= x < b.size[0] and 0 <= z < b.size[2]:
                yield x, z, d


def chao(b, r, cx, cz, R, pesos=CHAO):
    for x, z, d in disco(b, cx, cz, R):
        if d < R - 1 or r.random() < .6:
            put(b, r, x, 0, z, pesos)


def capa(b, r, linhas, tipo, manchas=0):
    """anéis decrescentes: linhas = [(y, raio, raio_interno, cx, cz)]; tipo = bloco da capa ou dict de pesos"""
    cels = []
    for y, R, Rin, cx, cz in linhas:
        for x, z, d in disco(b, cx, cz, R, Rin):
            if dentro(b, x, y, z) and b.get(x, y, z) != AIR:
                if isinstance(tipo, dict):
                    put(b, r, x, y, z, tipo)
                else:
                    bloco(b, r, x, y, z, tipo)
                cels.append((x, y, z))
    for _ in range(manchas):  # remendos claros e pardos, como no concept
        x, y, z = r.choice(cels)
        m = r.choice(["poro", "poro", "brown_mushroom_block" if tipo == "red_mushroom_block" else "mushroom_stem"])
        for dx, dy, dz in ((0, 0, 0), (1, 0, 0), (0, 0, 1), (0, -1, 0), (1, -1, 0), (-1, 0, 0), (0, 0, -1), (0, -1, 1), (-1, -1, 0)):
            if (x + dx, y + dy, z + dz) in cels and r.random() < .75:
                bloco(b, r, x + dx, y + dy, z + dz, m)
    return cels


def domo(b, r, cx, cz, y0, raios, tipo, manchas=0, aba=True, desvio=(0, 0)):
    """domo de anéis: raios[i] no nível y0+i; aba caída um nível abaixo; lamelas na face de baixo.
    `desvio` entorta a ponta."""
    linhas = []
    if aba:
        linhas.append((y0 - 1, raios[0], raios[0] - 1.25, cx, cz))
    n = len(raios)
    for i, R in enumerate(raios):
        k = max(0, i - n // 2) / max(1, n - 1 - n // 2)
        linhas.append((y0 + i, R, -1, cx + round(desvio[0] * k), cz + round(desvio[1] * k)))
    cels = capa(b, r, linhas, tipo, manchas)
    if aba and not isinstance(tipo, dict):  # barra clara na aba, como as lamelas à mostra do concept
        for x, y, z in cels:
            a = int((math.atan2(z - cz, x - cx) + math.pi) / (math.pi / 8))
            if y == y0 - 1 and a % 3 == 0:
                bloco(b, r, x, y, z, "poro")
    for x, y, z in cels:  # lamelas radiais claras sob o chapéu
        if y == y0 and livre(b, x, y - 1, z) and math.hypot(x - cx, z - cz) < raios[0] - 1.25:
            if int((math.atan2(z - cz, x - cx) + math.pi) / (math.pi / 10)) % 2:
                bloco(b, r, x, y, z, "mushroom_stem")
            else:
                bloco(b, r, x, y, z, "poro")
    return cels


def bits(b):
    """huge_mushroom_bits pela exposição: capa fora, poros embaixo"""
    def aberto(p):
        m = b.get(*p)
        return m in (None, AIR) or any(k in m for k in ("lichen", "chain", "hanging", "vine", "fence", "carpet", "slab", "stairs", "ladder"))
    nova = {}
    for (x, y, z), (n, st) in sorted(b.b.items()):
        if n not in ("minecraft:red_mushroom_block", "minecraft:brown_mushroom_block") or dict(st).get("huge_mushroom_bits") != 14:
            continue
        ab = lambda f: aberto((x + VIZ[f][0], y + VIZ[f][1], z + VIZ[f][2]))
        dentro_ar = lambda f: b.get(x + VIZ[f][0], y + VIZ[f][1], z + VIZ[f][2]) == AIR
        if not (ab("down")):
            continue
        lados = "".join(f for f in "nswe" if ab(f) and not dentro_ar(f))
        v = {"": 5 if ab("up") else 0, "n": 2, "w": 4, "e": 6, "s": 8, "nw": 1, "ne": 3, "sw": 7, "se": 9}.get(lados, 14)
        nova[x, y, z] = (n, v)
    for p, (n, v) in nova.items():
        b.set(*p, n, huge_mushroom_bits=v)


def liquen(b, x, y, z, *faces):
    """só nas faces que têm bloco cheio para segurar"""
    v = 0
    for f in faces:
        m = b.get(x + VIZ[f][0], y + VIZ[f][1], z + VIZ[f][2])
        if m and m != AIR and not any(k in m for k in ("lichen", "chain", "hanging", "vine", "fence", "carpet", "slab", "stairs", "ladder", "leaves", "water")):
            v |= FACE_LICHEN[f]
    if v and livre(b, x, y, z):
        b.set(x, y, z, "glow_lichen", multi_face_direction_bits=v)


def salpicar_liquen(b, r, n, ymin=1, faces=("up", "n", "s", "e", "w")):
    cand = []
    for (x, y, z), (m, _) in sorted(b.b.items()):
        if y >= ymin and any(k in m for k in ("mushroom", "_wood", "_log")) and m != AIR:
            for f in faces:
                dx, dy, dz = VIZ[f]
                p = (x - 0 - dx, y - dy, z - dz)  # célula que olha para este bloco pela face f
                if livre(b, *p) and b.get(*p) != AIR:
                    cand.append((p, f))
    for p, f in r.sample(cand, min(n, len(cand))):
        liquen(b, *p, f)


def musgo_pendente(b, r, n, ymin=4, maxlen=3, evitar=()):
    cand = [(x, y - 1, z) for (x, y, z), (m, _) in sorted(b.b.items())
            if y > ymin and m != AIR and any(k in m for k in ("mushroom", "leaves")) and livre(b, x, y - 1, z) and b.get(x, y - 1, z) != AIR
            and (x, z) not in evitar]
    for x, y, z in r.sample(cand, min(n, len(cand))):
        k = r.randint(1, maxlen)
        col = []
        for i in range(k):
            if y - i <= ymin - 1 or not livre(b, x, y - i, z) or b.get(x, y - i, z) == AIR:
                break
            col.append(y - i)
        for yy in col:
            b.set(x, yy, z, "pale_hanging_moss", tip=yy == col[-1])


def cipo(b, x, y, z, lado, n):
    bit, (dx, dz) = {"s": (1, (0, 1)), "w": (2, (-1, 0)), "n": (4, (0, -1)), "e": (8, (1, 0))}[lado]
    for i in range(n):
        yy = y - i
        m = b.get(x + dx, yy, z + dz)
        preso = m and m != AIR and any(k in m for k in ("mushroom", "_log", "_wood", "leaves", "moss_block", "planks"))
        if yy < 1 or not livre(b, x, yy, z) or b.get(x, yy, z) == AIR or not (preso or (i and b.get(x, yy + 1, z) == "minecraft:vine")):
            break
        b.set(x, yy, z, "vine", vine_direction_bits=bit)


def planta(b, r, x, z, nome, y=1):
    if not (livre(b, x, y, z) and b.get(x, y, z) != AIR):
        return
    base = b.get(x, y - 1, z)
    if base in (None, AIR):
        b.set(x, y - 1, z, "moss_block")
    elif not any(base.endswith(k) for k in ("moss_block", "grass_block", "podzol", "dirt_with_roots", "mycelium")):
        return
    if nome == "pink_petals":
        b.set(x, y, z, nome, growth=r.randint(1, 3), **{"minecraft:cardinal_direction": r.choice(["north", "east", "south", "west"])})
    else:
        b.set(x, y, z, nome)


MATO = ["short_grass"] * 6 + ["fern"] * 3 + ["allium", "cornflower", "blue_orchid", "brown_mushroom", "red_mushroom", "pink_petals", "moss_carpet"]


def mato(b, r, n, fora=()):
    w, _, d = b.size
    cand = [(x, z) for x in range(w) for z in range(d) if b.get(x, 0, z) not in (None, AIR) and (x, 1, z) not in b.b and (x, z) not in fora]
    for x, z in r.sample(cand, min(n, len(cand))):
        m = r.choice(MATO)
        if m == "moss_carpet":
            b.set(x, 1, z, m)
        else:
            planta(b, r, x, z, m)


def finalizar(b):
    """poros/capa, piso sob o que está em y=1 e na boca; liga cercas e muros"""
    bits(b)
    chaveiro = [(x, z) for (x, y, z), (n, _) in sorted(b.b.items()) if y == 1 and n != AIR]
    if b.name in DOORS:
        cx, z0 = DOORS[b.name]
        chaveiro += [(cx + dx, z) for dx in (-1, 0, 1) for z in range(0, z0 + 2)]
    for x, z in chaveiro:
        if b.get(x, 0, z) in (None, AIR):
            b.set(x, 0, z, random.Random(x * 31 + z).choice(["moss_block", "moss_block", "dirt_with_roots"]))
    lados = {"north": (0, -1), "south": (0, 1), "east": (1, 0), "west": (-1, 0)}
    for (x, y, z), (n, _) in sorted(b.b.items()):
        cerca, muro = n.endswith("_fence"), n.endswith("_wall")
        if not (cerca or muro):
            continue
        con = {}
        for nome, (dx, dz) in lados.items():
            m = b.get(x + dx, y, z + dz) or AIR
            ok = (cerca and m.endswith("_fence")) or (muro and m.endswith("_wall")) or \
                any(k in m for k in ("_log", "_wood", "planks", "moss_block", "mossy_cobblestone", "mushroom_stem", "mushroom_block"))
            if cerca:
                con["minecraft:connection_" + nome] = ok
            else:
                con["wall_connection_type_" + nome] = "short" if ok else "none"
        if muro:
            con["wall_post_bit"] = True
        b.set(x, y, z, n, **con)
    return b


def bau(b, x, y, z, face):
    b.set(x, y, z, "chest", **{"minecraft:cardinal_direction": face})
    CHESTS[b.name] = (x, y, z)


def cogumelinho(b, r, x, y, z, dx, dz, tipo, R=1.6):
    """brote de cogumelo saindo da parede: braço de caule e chapeuzinho"""
    bloco(b, r, x + dx, y, z + dz, "mushroom_stem")
    bx, bz = x + 2 * dx, z + 2 * dz
    bloco(b, r, bx, y, bz, "mushroom_stem")
    bloco(b, r, bx, y + 1, bz, "mushroom_stem")
    capa(b, r, [(y + 2, R, -1, bx, bz), (y + 3, R - 1, -1, bx, bz)], tipo)


def lustre(b, x, y, z, n=1, luz="shroomlight"):
    """luz fria pendurada em corrente sob o bloco em (x,y+1,z): o lugar das lanternas do concept"""
    for i in range(n):
        b.set(x, y - i, z, "iron_chain", pillar_axis="y")
    b.set(x, y - n, z, luz, **({"pillar_axis": "y"} if "frog" in luz else {}))


# ------------------------------------------------------------------ cogumelo-trono
def trono():
    r = random.Random(7)
    b = Build("feerico_trono", 21, 24, 21)
    c = 10
    chao(b, r, c, c, 10.4, {"moss_block": 6, "mossy_cobblestone": 2, "grass_block": 2, "podzol": 1})
    # estrado em três degraus de contorno irregular
    for y, R in ((1, 8.7), (2, 6.8), (3, 5.0)):
        for x, z, d in disco(b, c, c, R):
            if d < R - 1 or r.random() < .7:
                borda = d > R - 1.3
                put(b, r, x, y, z, {"moss_block": 6, "dirt_with_roots": 2, "mossy_cobblestone": 1} if borda else PEDRA)
    # escadaria de raízes na frente
    for y, z in ((1, 1), (2, 3), (3, 5)):
        for x in range(c - 2, c + 3):
            for yy in range(1, y):
                if livre(b, x, yy, z):
                    put(b, r, x, yy, z, PEDRA)
            b.stair(x, y, z, r.choice(["mossy_cobblestone_stairs", "mossy_cobblestone_stairs", "mossy_stone_brick_stairs"]), "s")
            for zz in (z + 1,):
                put(b, r, x, y, zz, PEDRA)
            for yy in range(y + 1, 4):
                for zz in (z - 1, z, z + 1):
                    if 0 <= zz and dentro(b, x, yy, zz) and zz <= z:
                        b.b.pop((x, yy, zz), None)
    # caule: base alargada, torto de leve
    eixo = lambda y: (c + (1 if 13 <= y < 16 else 0), 12 if y < 10 else 11 if y < 15 else 10)
    for y in range(4, 20):
        ex, ez = eixo(y)
        R = 3.0 if y == 4 else 2.4 if y < 8 else 1.9 if y < 16 else 2.3 if y < 18 else 3.2
        for x, z, d in disco(b, ex, ez, R):
            put(b, r, x, y, z, CAULE)
    # raízes do caule descendo pelos degraus
    for sx, sz in ((-1, 0), (1, 0), (-1, -.55), (1, -.55), (-.7, .8), (.7, .8), (0, 1)):
        for k in range(2, 9):
            x, z = round(c + sx * k), round(12 + sz * k)
            if abs(x - c) <= 2 and z < 9:
                break
            if not dentro(b, x, 1, z):
                break
            topo = max([y for y in range(0, 4) if not livre(b, x, y, z)] or [0])
            alt = max(topo, 6 - k)
            for y in range(topo, alt + 1):
                if y:
                    put(b, r, x, y, z, CAULE)
    # trono: assento largo, braços de tora e espaldar alto e escuro na frente do caule
    for x in range(c - 2, c + 3):
        for y in range(4, 11):
            for z in (7, 8, 9):
                b.b.pop((x, y, z), None)
    for x in (c - 1, c, c + 1):
        b.stair(x, 4, 9, "oak_stairs", "s")
    for y in range(4, 9):
        b.set(c, y, 10, "dark_oak_planks" if y % 2 else "spruce_planks")
        if y < 8:
            for s in (-1, 1):
                b.set(c + s, y, 10, "stripped_spruce_wood", pillar_axis="y")
    for s in (-1, 1):
        for z in (8, 9):
            b.set(c + s * 2, 4, z, "stripped_oak_wood", pillar_axis="y")
        b.set(c + s * 2, 5, 9, "stripped_oak_wood", pillar_axis="y")
        b.set(c + s * 2, 4, 10, "stripped_oak_wood", pillar_axis="y")
        b.set(c + s * 2, 5, 10, "stripped_oak_wood", pillar_axis="y")
        b.stair(c + s, 8, 10, "oak_stairs", "w" if s > 0 else "e")
    b.set(c, 9, 10, "shroomlight")
    for s in (-1, 1):
        b.set(c + s * 2, 6, 10, "verdant_froglight", pillar_axis="y")
    # dois chapéus menores em galhos, um mais alto que o outro
    for s, y0, R in ((-1, 7, 3.3), (1, 6, 3.4)):
        for dx, dy in ((1, 0), (2, 0), (2, 1), (3, 1), (4, 1), (4, 2), (5, 2), (5, 3), (6, 3)):
            bloco(b, r, c + s * dx, y0 + dy, 11, "mushroom_stem")
        hx = c + s * 6
        bloco(b, r, hx, y0 + 4, 11, "mushroom_stem")
        domo(b, r, hx, 11, y0 + 5, [R, R - .8, R - 2], "red_mushroom_block", manchas=2)
        lustre(b, hx + s * 2, y0 + 4, 11, 1)
    # chapéu principal
    cx, cz = c, 10
    domo(b, r, cx, cz, 19, [8.4, 8.0, 6.7, 4.9, 2.6], "red_mushroom_block", manchas=18)
    for x, z, d in disco(b, cx, cz, 6.4, 3.5):  # shroomlight escondido nas lamelas
        if r.random() < .12 and not livre(b, x, 19, z) and livre(b, x, 18, z):
            b.set(x, 19, z, "shroomlight")
    # manchas de líquen ciano por cima da capa (nas faces de fora) e alguns nós acesos
    for y in (19, 20, 21, 22):
        borda = [(x, z) for x in range(21) for z in range(21) if not livre(b, x, y, z)
                 and any(livre(b, x + i, y, z + j) for i, j in ((1, 0), (-1, 0), (0, 1), (0, -1)))]
        for x, z in r.sample(borda, min(7, len(borda))):
            for f, i, j in (("s", 0, -1), ("n", 0, 1), ("e", -1, 0), ("w", 1, 0)):
                liquen(b, x + i, y, z + j, f)
        for x, z in r.sample(borda, min(1, len(borda))):
            b.set(x, y, z, "verdant_froglight", pillar_axis="y")
    # anel de blocos de luz (ciano e âmbar) nas bordas do estrado
    for i, g in enumerate((200, 228, 312, 340, 10, 45, 90, 135, 170, 253, 287)):
        a = math.radians(g)
        R = 9.3 if i < 9 else 6.4
        x, z = round(c + math.cos(a) * R), round(c + math.sin(a) * R)
        if not dentro(b, x, 1, z):
            continue
        y = 1 + max([y for y in range(0, 4) if not livre(b, x, y, z)] or [0])
        if y == 1 and i % 2 == 0:
            put(b, r, x, 1, z, {"mossy_cobblestone": 2, "moss_block": 1})
            y = 2
        if livre(b, x, y - 1, z):
            b.set(x, y - 1, z, "moss_block")
        if i % 3 == 2:
            b.set(x, y, z, "shroomlight")
        else:
            b.set(x, y, z, "sea_lantern")
    for x, z in ((c - 3, 1), (c + 3, 1)):
        put(b, r, x, 1, z, PEDRA)
        b.set(x, 2, z, "shroomlight")
    musgo_pendente(b, r, 22, ymin=15, maxlen=2, evitar={(x, z) for x in range(7, 14) for z in range(0, 11)})
    for x, z, d in disco(b, cx, cz, 8.0, 2.5):
        if r.random() < .12 and not livre(b, x, 19, z):
            liquen(b, x, 18, z, "up")
    salpicar_liquen(b, r, 26, ymin=4)
    for x, y, z in sorted(p for p in list(b.b) if p[1] in (1, 2, 3, 4)):  # capim e flores nos degraus
        if livre(b, x, y + 1, z) and r.random() < .22 and not (abs(x - c) <= 2 and z < 11):
            planta(b, r, x, z, r.choice(MATO[:-1]), y + 1)
    mato(b, r, 30, fora={(x, 0) for x in range(8, 13)})
    return finalizar(b)


# ------------------------------------------------------------------ casas-cogumelo
CX, CZ = 6, 6


def terreno_casa(b, r):
    chao(b, r, CX, CZ, 5.6)
    for z in range(0, 4):
        for x in (CX - 1, CX, CX + 1):
            put(b, r, x, 0, z, {"grass_path": 4, "moss_block": 2, "dirt_with_roots": 1, "mossy_cobblestone": 1})


def oco(b, r, teto=4, raio=3.45, caule=CAULE):
    """térreo dentro do caule: parede redonda, miolo de ar 5x5 (sem cantos), arco de entrada em z=3"""
    DOORS[b.name] = (CX, CZ - 3)
    for y in range(1, teto + 1):
        for x, z, d in disco(b, CX, CZ, raio):
            if y < teto and d <= 2.3:
                b.set(x, y, z, "air")
            else:
                put(b, r, x, y, z, caule)
    for x in (CX - 1, CX, CX + 1):
        for y in (1, 2):
            b.set(x, y, CZ - 3, "air")
    b.set(CX, 3, CZ - 3, "air")
    for s in (-1, 1):  # contorno do arco e raízes da base
        b.stair(CX + s, 3, CZ - 3, "pale_oak_stairs", "e" if s > 0 else "w", top=True)
        for dz in (-3, 2):
            x, z = CX + s * 3, CZ + dz
            put(b, r, x, 1, z, caule)
        b.stair(CX + s * 4, 1, CZ, "pale_oak_stairs", "w" if s > 0 else "e")
    for x in range(CX - 1, CX + 2):
        for z in range(0, CZ - 3):
            for y in (1, 2, 3):
                b.set(x, y, z, "air")
    for x, z in ((CX - 2, CZ), (CX + 2, CZ), (CX, CZ + 2)):
        b.set(x, 0, z, "moss_block")
    for x, z, d in disco(b, CX, CZ, 2.3):
        put(b, r, x, 0, z, {"moss_block": 3, "stripped_spruce_wood": 1, "spruce_planks": 2})


def janelas(b, r, y, lados="wes", raio=3, luz="shroomlight"):
    """olho redondo aceso: luz na parede com moldura de alçapão em volta"""
    for f in lados:
        dx, dz = {"w": (-1, 0), "e": (1, 0), "s": (0, 1)}[f]
        x, z = CX + dx * raio, CZ + dz * raio
        b.set(x, y, z, luz, **({"pillar_axis": "y"} if "frog" in luz else {}))
        ox, oz = x + dx, z + dz
        if dentro(b, ox, y, oz):
            b.stair(ox, y + 1, oz, "spruce_stairs", {"w": "e", "e": "w", "s": "n"}[f], top=True)
            b.slab(ox, y - 1, oz, "spruce_slab", top=True)
        px, pz = abs(dz), abs(dx)
        for s in (-1, 1):
            if livre(b, ox + px * s, y, oz + pz * s):
                b.set(ox + px * s, y, oz + pz * s, "pale_oak_fence")


def mobilia(b, r, tipo):
    """baú ao fundo; o resto muda por função. z=4 fica livre (logo dentro da porta)."""
    bau(b, CX + 1, 1, CZ + 1, "west" if tipo != "guarda" else "north")
    if tipo == "mestre":  # teto mais alto: a luz desce numa corrente
        b.set(CX, 5, CZ, "iron_chain", pillar_axis="y")
    b.set(CX, 4, CZ, "shroomlight")
    if tipo == "mercador":
        b.set(CX - 2, 1, CZ, "barrel", facing_direction=1)
        b.slab(CX - 2, 1, CZ + 1, "spruce_slab", top=True)
        b.set(CX - 1, 1, CZ + 2, "barrel", facing_direction=1)
        b.set(CX, 1, CZ + 2, "composter", composter_fill_level=8)
        b.set(CX - 2, 2, CZ, "sea_pickle", cluster_count=2, dead_bit=True)
    elif tipo == "mestre":
        b.set(CX, 1, CZ + 2, "enchanting_table")
        b.set(CX - 1, 1, CZ + 2, "bookshelf")
        b.set(CX - 2, 1, CZ + 1, "bookshelf")
        b.set(CX - 2, 1, CZ, "cauldron", cauldron_liquid="water", fill_level=6)
        b.set(CX, 1, CZ, "purple_carpet")
    elif tipo == "missoes":
        b.set(CX, 1, CZ + 2, "lectern", **{"minecraft:cardinal_direction": "north"})
        b.set(CX - 2, 1, CZ + 1, "loom", direction=3)
        b.set(CX - 2, 1, CZ, "barrel", facing_direction=1)
        b.set(CX, 1, CZ, "pink_carpet")
        b.set(CX - 1, 1, CZ + 2, "pink_wool")
    elif tipo == "guarda":
        b.set(CX - 2, 1, CZ, "grindstone", attachment="standing", direction=0)
        b.set(CX - 2, 1, CZ + 1, "smithing_table")
        b.set(CX - 1, 1, CZ + 2, "barrel", facing_direction=1)
        b.set(CX, 1, CZ + 1, "brown_carpet")
    else:
        b.set(CX - 2, 1, CZ + 1, "moss_block")
        b.set(CX - 2, 2, CZ + 1, "brown_mushroom")
        b.set(CX - 1, 1, CZ + 2, "composter", composter_fill_level=4 if tipo == "morador1" else 7)
        b.set(CX, 1, CZ + 2, "barrel", facing_direction=1)
        for x, z in ((CX - 1, CZ), (CX - 1, CZ + 1), (CX, CZ + 1)):
            b.set(x, 1, z, "moss_carpet" if tipo == "morador1" else "white_carpet")


def varanda(b, r, raio=5.2, ponte="we"):
    """tablado de madeira no alto do térreo, guarda-corpo, escada de mão e saídas para as pontes"""
    for x, z, d in disco(b, CX, CZ, raio, 3.45):
        if d > raio - 1:
            b.slab(x, 4, z, r.choice(["spruce_slab", "spruce_slab", "oak_slab"]), top=True)
        else:
            put(b, r, x, 4, z, TABUA)
    borda = [(x, z) for x, z, d in disco(b, CX, CZ, raio, raio - 1.25)]
    for x, z in borda:
        if not (z <= CZ - 4 and abs(x - CX) <= 0):  # vão na frente
            b.set(x, 5, z, "spruce_fence")
    for f in ponte:
        s = -1 if f == "w" else 1
        for k in range(4, 7):
            b.slab(CX + s * k, 4, CZ, "spruce_slab", top=True)
            b.b.pop((CX + s * k, 5, CZ), None)
            if k < 6:
                b.set(CX + s * k, 5, CZ - 1, "spruce_fence")
                b.set(CX + s * k, 5, CZ + 1, "spruce_fence")
                for dz in (-1, 1):
                    if livre(b, CX + s * k, 4, CZ + dz):
                        b.slab(CX + s * k, 4, CZ + dz, "spruce_slab", top=True)
    # escada de mão na frente, ao lado da porta
    for y in range(1, 5):
        put(b, r, CX - 2, y, CZ - 3, CAULE)
        b.set(CX - 2, y, CZ - 4, "ladder", facing_direction=2)
    b.b.pop((CX - 2, 5, CZ - 4), None)
    b.b.pop((CX - 2, 5, CZ - 5), None)
    for x, z in ((CX - 4, CZ - 3), (CX + 4, CZ - 3), (CX + 4, CZ + 3), (CX - 4, CZ + 3)):  # luzes sob o tablado
        if livre(b, x, 3, z) and not livre(b, x, 4, z):
            if b.get(x, 4, z).endswith("slab"):
                put(b, r, x, 4, z, TABUA)
            lustre(b, x, 3, z, 1)


def patamar(b, lado):
    """plataforma lateral onde a ponte de corda chega (casas sem varanda)"""
    s = -1 if lado == "w" else 1
    for k in range(3, 7):
        for dz in (-1, 0, 1):
            if livre(b, CX + s * k, 4, CZ + dz) or b.get(CX + s * k, 4, CZ + dz).endswith("mushroom_block"):
                b.slab(CX + s * k, 4, CZ + dz, "spruce_slab", top=True)
        if k > 3:
            b.b.pop((CX + s * k, 5, CZ), None)
            for dz in (-1, 1):
                b.set(CX + s * k, 5, CZ + dz, "spruce_fence")


def quarto(b, r, ate, ex=0, ez=1, raio=2.8):
    """sobrado de caule claro acima da varanda, levemente torto, com porta pintada e janelas acesas"""
    for y in range(5, ate + 1):
        for x, z, d in disco(b, CX + ex, CZ + ez, raio):
            put(b, r, x, y, z, CAULE)
    zf = CZ + ez - 2
    for y in (5, 6):
        b.set(CX + ex, y, zf, "stripped_spruce_wood", pillar_axis="y")
    b.stair(CX + ex, 7, zf - 1, "spruce_stairs", "s", top=True)
    for s in (-1, 1):
        x = CX + ex + s * 2
        b.set(x, 6, CZ + ez, "shroomlight")
        b.stair(x + s, 7, CZ + ez, "spruce_stairs", "w" if s > 0 else "e", top=True)
    b.set(CX + ex + 1, 6, zf, "ochre_froglight", pillar_axis="y")


def pe(b, r, x, z):
    """moita de cogumelos pequenos no pé da casa"""
    for dx, dz, m in ((0, 0, "red_mushroom"), (1, 0, "brown_mushroom"), (0, 1, "fern"), (-1, 0, "short_grass")):
        if dentro(b, x + dx, 1, z + dz):
            planta(b, r, x + dx, z + dz, m)


def acabar_casa(b, r, liq=14, moss=10):
    musgo_pendente(b, r, moss, ymin=4, maxlen=2, evitar={(CX + i, j) for i in (-2, -1, 0, 1) for j in range(0, 4)})
    salpicar_liquen(b, r, liq, ymin=1)
    for x, z in ((1, 2), (11, 2), (1, 10), (11, 9)):
        pe(b, r, x, z)
    mato(b, r, 16, fora={(CX + i, j) for i in (-1, 0, 1) for j in range(0, 5)})
    return finalizar(b)


def casa_mercador():
    """globo vermelho no alto do caule, com janelas acesas sob toldos (o da esquerda no concept)"""
    r = random.Random(21)
    b = Build("feerico_casa_mercador", 13, 14, 13)
    terreno_casa(b, r)
    oco(b, r)
    mobilia(b, r, "mercador")
    varanda(b, r)
    for y in range(5, 9):
        for x, z, d in disco(b, CX, CZ + 1, 3.0 if y == 5 else 3.7):
            bloco(b, r, x, y, z, "red_mushroom_block")
    for x, y, z in ((CX - 2, 8, CZ - 1), (CX + 1, 7, CZ - 2), (CX - 3, 6, CZ + 1)):
        if not livre(b, x, y, z):
            bloco(b, r, x, y, z, "poro")
    # porta de cima e janelas
    for y in (5, 6):
        b.set(CX, y, CZ - 2, "stripped_spruce_wood", pillar_axis="y")
        b.set(CX + 1, y, CZ - 2, "ochre_froglight", pillar_axis="y")
    for x in (CX, CX + 1):
        b.stair(x, 7, CZ - 3, "spruce_stairs", "s", top=True)
    for s in (-1, 1):
        for y in (6, 7):
            b.set(CX + s * 3, y, CZ + 1, "shroomlight")
        for z in (CZ, CZ + 1, CZ + 2):
            b.stair(CX + s * 4, 8, z, "spruce_stairs", "w" if s > 0 else "e", top=True)
    domo(b, r, CX, CZ, 10, [5.6, 5.0, 3.8, 2.0], "red_mushroom_block", manchas=5)
    janelas(b, r, 2, "es")
    lustre(b, CX + 4, 8, CZ - 2, 1, "ochre_froglight")
    lustre(b, CX - 4, 8, CZ - 2, 1)
    # bancada de trocas fora da boca
    for x, z in ((CX + 3, 1), (CX + 4, 1)):
        b.set(x, 1, z, "barrel", facing_direction=1)
    b.set(CX + 4, 2, 1, "flower_pot")
    b.set(CX - 4, 1, 2, "composter", composter_fill_level=8)
    cipo(b, 1, 3, CZ + 3, "e", 3)
    return acabar_casa(b, r)


def casa_missoes():
    r = random.Random(22)
    b = Build("feerico_casa_missoes", 13, 14, 13)
    terreno_casa(b, r)
    oco(b, r)
    mobilia(b, r, "missoes")
    varanda(b, r)
    quarto(b, r, 9, ex=0, ez=1)
    # chapéu pardo em guarda-chuva: aba larga e copa arredondada em andares
    domo(b, r, CX, CZ, 10, [6.2, 5.6, 3.9, 2.0], "brown_mushroom_block", manchas=0)
    janelas(b, r, 2, "es", luz="ochre_froglight")
    for x, z in ((CX - 4, CZ - 2), (CX + 4, CZ - 2)):
        lustre(b, x, 8, z, 2)
    cogumelinho(b, r, CX + 2, 5, CZ + 3, 0, 1, "red_mushroom_block")
    return acabar_casa(b, r, moss=12)


def casa_mestre():
    """chapéu cônico alto de Sálvia, com a ponta vergada"""
    r = random.Random(23)
    b = Build("feerico_casa_mestre", 13, 14, 13)
    terreno_casa(b, r)
    oco(b, r, teto=6)
    mobilia(b, r, "mestre")
    janelas(b, r, 2, "wes", luz="pearlescent_froglight")
    domo(b, r, CX, CZ, 7, [6.0, 4.8, 3.9, 3.1, 2.4, 1.7, 1.0], "red_mushroom_block", manchas=7, desvio=(-2, 1))
    for dx, dz in ((0, -4), (-4, 0), (4, 0), (0, 4)):  # claraboias redondas no cone
        x, z = CX + dx, CZ + dz
        if not livre(b, x, 8, z):
            b.set(x, 8, z, "shroomlight")
    cogumelinho(b, r, CX - 3, 1, CZ + 2, -1, 0, "brown_mushroom_block", 1.5)
    patamar(b, "e")
    for x, z in ((CX - 4, CZ - 3), (CX + 4, CZ - 3)):
        if not livre(b, x, 6, z):
            lustre(b, x, 5, z, 1, "pearlescent_froglight")
    for x in (CX - 1, CX, CX + 1):  # toldo de madeira sobre a porta
        b.stair(x, 4, CZ - 4, "spruce_stairs", "s", top=True)
    return acabar_casa(b, r, moss=16)


def casa_guarda():
    """sino pardo alto e estreito, com torre de vigia em anel e paliçada de espinhos"""
    r = random.Random(24)
    b = Build("feerico_casa_guarda", 13, 14, 13)
    terreno_casa(b, r)
    oco(b, r, caule={"mushroom_stem": 4, "stripped_birch_wood": 2, "stripped_oak_wood": 2})
    mobilia(b, r, "guarda")
    varanda(b, r, 4.7, ponte="")
    for y in (5, 6, 7):
        for x, z, d in disco(b, CX, CZ, 1.9):
            put(b, r, x, y, z, CAULE)
    for x, z in ((CX - 3, CZ - 2), (CX + 3, CZ - 2), (CX - 3, CZ + 2), (CX + 3, CZ + 2)):
        for y in (5, 6, 7):
            b.set(x, y, z, "spruce_fence")
    capa(b, r, [(7, 5.0, 3.7, CX, CZ)], "brown_mushroom_block")
    domo(b, r, CX, CZ, 8, [5.0, 4.4, 3.7, 3.2, 2.2, 1.2], "brown_mushroom_block", manchas=0, aba=False)
    b.set(CX, 6, CZ - 2, "ochre_froglight", pillar_axis="y")
    janelas(b, r, 2, "we")
    for x, z, n in ((1, 2, 2), (2, 1, 1), (10, 1, 1), (11, 2, 2), (0, 5, 1), (12, 5, 1)):
        b.set(x, 1, z, "stripped_dark_oak_wood", pillar_axis="y")
        for y in range(2, 2 + n):
            b.set(x, y, z, "dark_oak_fence")
    return acabar_casa(b, r, liq=8, moss=8)


def casa_morador1():
    """chapéu claro, baixo e largo, caule torto"""
    r = random.Random(25)
    b = Build("feerico_casa_morador1", 13, 14, 13)
    terreno_casa(b, r)
    oco(b, r)
    mobilia(b, r, "morador1")
    janelas(b, r, 2, "wes")
    for y in (5, 6, 7):
        for x, z, d in disco(b, CX + (y > 5), CZ, 2.4):
            put(b, r, x, y, z, CAULE)
    palido = {"poro": 6, "mushroom_stem": 4}
    domo(b, r, CX + 1, CZ, 8, [5.4, 5.3, 4.2, 2.4], palido, manchas=0)
    for dx, dz in ((3, -3), (-2, 4), (5, 1), (-3, -2), (0, 0), (2, 3)):  # pintas de brilho no chapéu claro
        for y in (11, 10, 9):
            if not livre(b, CX + 1 + dx, y, CZ + dz):
                b.set(CX + 1 + dx, y, CZ + dz, "pearlescent_froglight", pillar_axis="y")
                break
    cogumelinho(b, r, CX + 3, 1, CZ + 1, 1, 0, "red_mushroom_block", 1.5)
    patamar(b, "w")
    lustre(b, CX + 4, 6, CZ - 3, 1)
    lustre(b, CX - 2, 6, CZ - 3, 2)
    return acabar_casa(b, r, moss=14)


def casa_morador2():
    """sino vermelho com saia comprida caindo dos lados"""
    r = random.Random(26)
    b = Build("feerico_casa_morador2", 13, 14, 13)
    terreno_casa(b, r)
    oco(b, r, teto=5)
    mobilia(b, r, "morador2")
    janelas(b, r, 2, "wes")
    capa(b, r, [(4, 5.8, 4.7, CX, CZ), (5, 5.6, 3.3, CX, CZ)], "red_mushroom_block")
    for x in range(CX - 3, CX + 4):  # a saia abre na frente
        for z in range(0, CZ - 2):
            if (b.get(x, 4, z) or "").endswith("mushroom_block"):
                b.b.pop((x, 4, z))
    domo(b, r, CX, CZ, 6, [5.3, 4.9, 4.3, 3.4, 2.1], "red_mushroom_block", manchas=7, aba=False)
    for x, z in ((CX - 4, CZ - 3), (CX + 4, CZ - 3)):
        if not livre(b, x, 5, z):
            lustre(b, x, 4, z, 1)
    cogumelinho(b, r, CX + 3, 1, CZ - 1, 1, 0, "brown_mushroom_block", 1.5)
    return acabar_casa(b, r, moss=12)


# ------------------------------------------------------------------ jardim e adereços
def jardim():
    r = random.Random(31)
    b = Build("feerico_jardim", 11, 5, 9)
    chao(b, r, 5, 4, 5.4, {"moss_block": 5, "mud": 2, "clay": 1})
    agua = set()
    for x, z, d in disco(b, 5, 4, 4.4):
        a = math.atan2(z - 4, x - 5)
        d = math.hypot(x - 5, (z - 4) * 1.35)
        if d <= 3.9 + .5 * math.sin(3 * a + 1) and d > 1.2 and 0 < z < 8 and 0 < x < 10 and not (x == 5 and z > 4):
            agua.add((x, z))
    for x, z in sorted(agua):
        b.set(x, 0, z, r.choice(["clay", "mud", "clay", "prismarine"]))
        b.set(x, 1, z, "water", liquid_depth=0)
    for x, z in ((3, 3), (7, 5), (4, 6), (7, 2)):
        if (x, z) in agua:
            b.set(x, 0, z, "sea_lantern")
    borda = {(x + i, z + j) for x, z in agua for i, j in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (-1, -1), (1, -1), (-1, 1))} - agua
    for x, z in sorted(borda):
        if b.get(x, 0, z) in (None, AIR):
            b.set(x, 0, z, "moss_block")
        put(b, r, x, 1, z, {"moss_block": 5, "mossy_cobblestone": 3, "mossy_stone_bricks": 1, "dirt_with_roots": 1})
    for x, z in r.sample(sorted(agua), 11):
        b.set(x, 2, z, "waterlily")
    b.set(5, 1, 4, "moss_block")  # ilhota com broto aceso
    b.set(5, 2, 4, "mushroom_stem", huge_mushroom_bits=15)
    b.set(5, 3, 4, "shroomlight")
    capa(b, r, [(4, 1.5, -1, 5, 4)], "red_mushroom_block")
    for x, z in r.sample(sorted(borda), len(borda) * 2 // 3):
        planta(b, r, x, z, r.choice(MATO[:-1]), 2)
    for x, z in (sorted(borda)[2], sorted(borda)[-3]):
        if (x, z) in borda:
            b.b.pop((x, 2, z), None)
            b.set(x, 2, z, "verdant_froglight", pillar_axis="y")
    mato(b, r, 14)
    return finalizar(b)


def cogumelos():
    """o guarda-chuva pardo do primeiro plano, com a luz pendurada"""
    r = random.Random(41)
    b = Build("feerico_cogumelos", 9, 8, 9)
    chao(b, r, 4, 4, 3.6)
    for y in range(1, 5):
        bloco(b, r, 4, y, 4, "mushroom_stem")
    domo(b, r, 4, 4, 5, [3.4, 2.9, 1.5], "brown_mushroom_block", aba=False)
    lustre(b, 2, 4, 3, 1)
    for x, z, h, t in ((7, 6, 2, "red_mushroom_block"), (1, 7, 1, "red_mushroom_block")):
        for y in range(1, h + 1):
            bloco(b, r, x, y, z, "mushroom_stem")
        capa(b, r, [(h + 1, 1.0, -1, x, z)], t)
    for x, z, m in ((2, 2, "red_mushroom"), (6, 2, "brown_mushroom"), (3, 6, "fern")):
        planta(b, r, x, z, m)
    mato(b, r, 14)
    return finalizar(b)


def tufo():
    r = random.Random(42)
    b = Build("feerico_tufo", 5, 4, 5)
    chao(b, r, 2, 2, 2.4)
    b.set(2, 0, 2, "moss_block")
    b.set(2, 1, 2, "moss_block")
    b.set(2, 2, 2, "sea_lantern")
    b.set(3, 0, 2, "moss_block")
    b.set(3, 1, 2, "shroomlight")
    for x, z, m in ((1, 2, "blue_orchid"), (2, 1, "allium"), (2, 3, "cornflower"), (1, 1, "pink_petals"), (3, 3, "blue_orchid"),
                    (4, 2, "lily_of_the_valley"), (0, 2, "fern"), (3, 1, "short_grass"), (3, 0, "fern")):
        planta(b, r, x, z, m)
    planta(b, r, 3, 2, "blue_orchid", 2)
    planta(b, r, 2, 2, "pink_petals", 3)
    b.set(1, 1, 3, "mushroom_stem", huge_mushroom_bits=15)  # broto alto aceso
    b.set(1, 2, 3, "mushroom_stem", huge_mushroom_bits=15)
    b.set(1, 3, 3, "pearlescent_froglight", pillar_axis="y")
    return finalizar(b)


def tronco():
    r = random.Random(43)
    b = Build("feerico_tronco", 9, 7, 5)
    chao(b, r, 4, 2, 4.2)
    mad = {"dark_oak_wood": 3, "spruce_wood": 2, "mangrove_wood": 1}
    for x, y in ((1, 1), (1, 2), (1, 3), (2, 3), (2, 4), (3, 4), (3, 5), (4, 5), (5, 5), (6, 5), (6, 4), (7, 4), (7, 3), (7, 2), (7, 1)):
        put(b, r, x, y, 2, mad)
    for x, y in ((2, 5), (3, 6), (4, 6), (6, 6), (1, 4)):
        b.set(x, y, 2, r.choice(["moss_carpet", "moss_carpet", "pale_moss_carpet"]))
    for p in ((0, 1, 2), (8, 1, 2), (1, 1, 1), (7, 1, 3)):
        b.set(*p, "mangrove_roots")
    for x, y in ((2, 2), (4, 4), (5, 4), (6, 3)):
        b.set(x, y, 2, "pale_hanging_moss", tip=True)
    cipo(b, 7, 4, 1, "s", 3)
    cipo(b, 1, 3, 3, "n", 2)
    liquen(b, 3, 4, 1, "s")
    liquen(b, 5, 5, 3, "n")
    for x, z, m in ((2, 1, "red_mushroom"), (6, 3, "brown_mushroom"), (3, 3, "fern"), (5, 1, "blue_orchid")):
        planta(b, r, x, z, m)
    mato(b, r, 9)
    return finalizar(b)


def orvalho():
    r = random.Random(44)
    b = Build("feerico_orvalho", 9, 6, 3)
    chao(b, r, 4, 1, 4.4)
    for x in (0, 8):
        b.set(x, 1, 1, "stripped_pale_oak_wood", pillar_axis="y")
        for y in (2, 3, 4):
            b.set(x, y, 1, "pale_oak_fence")
        b.set(x, 5, 1, "verdant_froglight", pillar_axis="y")
        planta(b, r, x, 0, "allium")
        planta(b, r, x, 2, "fern")
    for x in range(1, 8):
        b.set(x, 4, 1, "iron_chain", pillar_axis="x")
    for x, n in ((1, 1), (2, 2), (4, 3), (6, 2), (7, 1)):  # gotas de orvalho em fios
        for i in range(n - 1):
            b.set(x, 3 - i, 1, "iron_chain", pillar_axis="y")
        b.set(x, 4 - n, 1, "end_rod", facing_direction=0)
    mato(b, r, 8)
    return finalizar(b)


def passos():
    r = random.Random(45)
    b = Build("feerico_passos", 9, 2, 9)
    for x, z in ((1, 0), (2, 0), (2, 2), (3, 2), (3, 3), (5, 4), (5, 5), (4, 5), (6, 6), (7, 7), (7, 8), (6, 8)):
        b.set(x, 0, z, r.choice(["mossy_cobblestone", "mossy_stone_bricks", "andesite", "mossy_cobblestone"]))
    for x, z, m in ((0, 1, "fern"), (3, 0, "brown_mushroom"), (1, 3, "blue_orchid"), (6, 3, "red_mushroom"), (3, 6, "short_grass"),
                    (8, 6, "allium"), (5, 8, "fern"), (6, 5, "pink_petals"), (1, 1, "short_grass")):
        planta(b, r, x, z, m)
    b.set(4, 0, 3, "moss_block")
    b.set(4, 1, 3, "sea_pickle", cluster_count=3, dead_bit=True)
    return finalizar(b)


def ponte():
    """ponte de corda entre duas varandas: deck em y=4, barriga no meio, corrimão e musgo pendurado"""
    r = random.Random(46)
    b = Build("feerico_ponte", 9, 7, 3)
    for x in (0, 8):
        for z in (0, 2):
            b.set(x, 0, z, "moss_block")
            for y in (1, 2, 3):
                b.set(x, y, z, "spruce_fence")
            b.set(x, 4, z, "stripped_spruce_wood", pillar_axis="y")
            b.set(x, 5, z, "spruce_fence")
        b.slab(x, 4, 1, "spruce_slab", top=True)
    for x in range(1, 8):
        meio = 2 <= x <= 6
        for z in (0, 1, 2):
            b.slab(x, 4, z, "spruce_slab" if (x + z) % 3 else "oak_slab", top=not meio)
        for z in (0, 2):
            b.set(x, 5, z, "spruce_fence")
    for x, z in ((2, 0), (4, 2), (5, 0)):
        b.set(x, 3, z, "pale_hanging_moss", tip=True)
    lustre(b, 6, 3, 2, 0, "shroomlight")
    return finalizar(b)


TUDO = [trono, casa_mercador, casa_mestre, casa_missoes, casa_guarda, casa_morador1, casa_morador2, jardim,
        cogumelos, tufo, tronco, orvalho, passos, ponte]


# ------------------------------------------------------------------ checagem
CHEIO_NAO = ("lichen", "chain", "hanging", "vine", "fence", "carpet", "slab", "stairs", "ladder", "water", "waterlily", "pickle", "flower_pot") + PLANTAS


def checar(b):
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
    cheio = lambda m: bool(m) and m != AIR and not any(m.endswith(k) or k in m.split(":")[1].split("_") for k in CHEIO_NAO)
    for (x, y, z), (n, st) in sorted(b.b.items()):
        s, st, baixo = n[10:], dict(st), b.get(x, y - 1, z)
        if (s in PLANTAS or s.endswith("carpet")) and not cheio(baixo):
            erros.append(f"sem apoio {s} {(x, y, z)} sobre {baixo}")
        if s == "waterlily" and baixo != "minecraft:water":
            erros.append(f"vitória-régia fora da água {(x, y, z)}")
        if s == "water" and not all(b.get(x + i, y + j, z + k) == n or cheio(b.get(x + i, y + j, z + k)) for i, j, k in ((1, 0, 0), (-1, 0, 0), (0, 0, 1), (0, 0, -1), (0, -1, 0))):
            erros.append(f"água vazando {(x, y, z)}")
        if s == "pale_hanging_moss" and b.get(x, y + 1, z) in (None, AIR):
            erros.append(f"musgo pendente solto {(x, y, z)}")
        if s == "vine":
            dx, dz = {1: (0, 1), 2: (-1, 0), 4: (0, -1), 8: (1, 0)}[st["vine_direction_bits"]]
            if b.get(x + dx, y, z + dz) in (None, AIR) and b.get(x, y + 1, z) != n:
                erros.append(f"cipó solto {(x, y, z)}")
        if s == "glow_lichen":
            for f, bit in FACE_LICHEN.items():
                if st["multi_face_direction_bits"] & bit and not cheio(b.get(x + VIZ[f][0], y + VIZ[f][1], z + VIZ[f][2])):
                    erros.append(f"líquen sem face {(x, y, z)} {f}")
        if s == "ladder" and not cheio(b.get(x, y, z + 1)):
            erros.append(f"escada sem parede {(x, y, z)}")
        if s.endswith("_leaves") and not st.get("persistent_bit"):
            erros.append(f"folha que decai {(x, y, z)}")
        if any(k in s for k in ("torch", "campfire", "redstone", "command", "lava")) or s in ("fire", "lantern", "soul_lantern"):
            erros.append(f"proibido {s}")
    if b.name in DOORS:
        for f in range(4):  # boca livre nas 4 rotações
            w, d, g = girar(b, f)
            cx = b.size[0] // 2
            porta = DOORS[b.name][1]
            for z in range(0, porta + 2):
                X, Z = [(cx, z), (z, w - 1 - cx), (w - 1 - cx, d - 1 - z), (d - 1 - z, cx)][f]
                for y in (1, 2):
                    if g.get((X, y, Z), (None,))[0] != AIR:
                        erros.append(f"boca obstruída rot {f} {(X, y, Z)} {g.get((X, y, Z))}")
                if g.get((X, 0, Z), (AIR,))[0] == AIR:
                    erros.append(f"sem piso rot {f} {(X, Z)}")
        cx = b.size[0] // 2
        for dx in (-1, 0, 1):
            for y in (1, 2, 3):
                if b.get(cx + dx, y, DOORS[b.name][1] + 1) != AIR:
                    erros.append(f"logo dentro obstruído {(cx + dx, y)}")
        z0 = DOORS[b.name][1]
        for x in (cx - 1, cx, cx + 1):  # miolo caminhável 3x3x3
            for z in range(z0 + 1, z0 + 4):
                for y in (1, 2, 3):
                    m = b.get(x, y, z)
                    if m != AIR and not (m or "").endswith("carpet") and not (z == z0 + 3 and y == 1):
                        erros.append(f"interior obstruído {(x, y, z)} {m}")
        baus = [p for p, (n, _) in b.b.items() if n == "minecraft:chest"]
        if len(baus) != 1 or b.get(baus[0][0], baus[0][1] + 1, baus[0][2]) != AIR:
            erros.append(f"baú {baus}")
    for e in erros:
        print("ERRO", b.name, e)
    return not erros


# ------------------------------------------------------------------ layout
P = "feerico_"
RAIO = 38
# +x = esquerda da imagem, -z = primeiro plano. facing: 0 norte(-z), 1 oeste(-x), 2 sul(+z), 3 leste(+x)
PREDIOS = [("trono", 0, 0, 0), ("casa_mercador", 22, -7, 1), ("casa_missoes", 22, 15, 1), ("casa_mestre", -22, -7, 3),
           ("casa_morador1", -22, 15, 3), ("casa_morador2", 0, 31, 0), ("casa_guarda", 13, -24, 0),
           ("jardim", -11, -21, 0), ("jardim", -1, 18, 2), ("jardim", 14, 28, 0), ("jardim", -14, 28, 0)]
ADERECOS = [("ponte", 22, 4, 1), ("ponte", -22, 4, 3),
            ("cogumelos", 24, -18, 0), ("cogumelos", -25, -18, 1), ("cogumelos", -5, -32, 2), ("cogumelos", 33, 4, 3),
            ("tronco", -31, 5, 1), ("tronco", -21, -26, 0), ("orvalho", 9, 15, 0), ("orvalho", -9, 15, 1),
            ("tufo", 5, -13, 0), ("tufo", -5, -13, 1), ("tufo", 13, 4, 2), ("tufo", -13, 4, 3), ("tufo", 7, -33, 0),
            ("tufo", 13, -14, 1), ("tufo", -13, -14, 0), ("passos", -1, -22, 0), ("passos", -33, -4, 1)]
SOLO = {"moss_block": 40, "grass_block": 28, "podzol": 16, "dirt_with_roots": 10, "mossy_cobblestone": 6}
CAMINHOS = [((0, -36), (-2, -28), "grass_path"), ((-2, -28), (1, -19), "grass_path"), ((1, -19), (-1, -11), "grass_path"),
            ((-1, -12), (9, -11), "mossy_cobblestone"), ((9, -11), (14, -8), "mossy_cobblestone"),
            ((-1, -12), (-10, -11), "mossy_cobblestone"), ((-10, -11), (-15, -8), "mossy_cobblestone"),
            ((9, -11), (13, 0), "moss_block"), ((13, 0), (14, 14), "grass_path"),
            ((-10, -11), (-13, 0), "moss_block"), ((-13, 0), (-15, 14), "grass_path"),
            ((13, 5), (7, 13), "mossy_cobblestone"), ((7, 13), (7, 22), "mossy_cobblestone"), ((7, 22), (0, 24), "mossy_cobblestone"),
            ((0, -28), (13, -32), "dirt_with_roots")]
NOTAS = ("Trono-cogumelo no centro, escadaria voltada para a chegada (-z). Casas nas laterais viradas para o trono, "
         "ligadas em pares por pontes de corda no deck y=4. Jardins de orvalho fechados. Só luz fria (shroomlight, froglight, "
         "sea_lantern, líquen). Ambiente sugerido ao gerador: penumbra, névoa rasteira e motes dourados. "
         "dx/dz = célula central da construção já girada (canto = dx - largura//2).")


def layout(B):
    erros, caixas = [], []
    for i, (curto, dx, dz, f) in enumerate(PREDIOS + ADERECOS):
        w, d, g = girar(B[P + curto], f)
        x0, z0 = dx - w // 2, dz - d // 2
        cx0 = (x0, z0, x0 + w - 1, z0 + d - 1)
        predio = i < len(PREDIOS)
        if any(math.hypot(x, z) > RAIO for x in cx0[0::2] for z in cx0[1::2]):
            erros.append(f"{curto} {(dx, dz)} fora do footprint")
        for n2, c2, p2 in caixas:
            folga = max(c2[0] - cx0[2], cx0[0] - c2[2], c2[1] - cx0[3], cx0[1] - c2[3]) - 1
            if folga < (2 if predio and p2 else 0):
                erros.append(f"{curto} {(dx, dz)} sobre {n2} (folga {folga})")
        caixas.append((curto, cx0, predio))
    mundo = {}
    for i, (curto, dx, dz, f) in enumerate(PREDIOS + ADERECOS):
        w, d, g = girar(B[P + curto], f)
        for (x, y, z), c in g.items():
            if c[0] != AIR:
                mundo[dx - w // 2 + x, y, dz - d // 2 + z] = (i, curto)
    for curto, dx, dz, f in PREDIOS:
        if not curto.startswith("casa"):
            continue
        for k in (-1, 0, 1):  # onde o NPC fica: um bloco fora e ao lado da entrada
            for fora in (1, 2):
                q = {0: (dx + k, dz - 6 - fora), 1: (dx - 6 - fora, dz - k), 3: (dx + 6 + fora, dz + k)}[f]
                for y in (1, 2):
                    if (q[0], y, q[1]) in mundo:
                        erros.append(f"{curto}: {mundo[q[0], y, q[1]][1]} na frente da porta {(q, y)}")
    for curto, dx, dz, f in ADERECOS:
        if curto == "ponte":  # as duas pontas do deck têm de encostar numa casa
            for z in (dz - 5, dz + 5):
                if not mundo.get((dx, 4, z), (0, ""))[1].startswith("casa"):
                    erros.append(f"ponte {(dx, dz)} solta na ponta z={z}")
    for e in erros:
        print("ERRO layout:", e)
    item = lambda i, x, z, f: {"id": P + i, "dx": x, "dz": z, "facing": f}
    out = {"footprint": RAIO, "landmark": P + "trono",
           "buildings": [item(*p) for p in PREDIOS], "props": [item(*p) for p in ADERECOS],
           "ground": [{"block": "minecraft:" + k, "weight": w} for k, w in SOLO.items()],
           "paths": [{"from": list(a), "to": list(c), "block": "minecraft:" + m} for a, c, m in CAMINHOS],
           "notes": NOTAS}
    (ROOT / "art/vilas/feerico_layout.json").write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n")
    return not erros


CONCEITO = ROOT / "docs/concept/ref_raw/feerico_village_1.webp"


def folha_vila(builds, path):
    W = 1600
    linhas, linha, larg = [], [], 0
    for b in builds:
        im = render(b, 25, 20, 17 if b.size[0] > 9 else 22, bg=(58, 70, 92))
        card = Image.new("RGB", (im.width, im.height + 18), (30, 32, 36))
        card.paste(im, (0, 18))
        ImageDraw.Draw(card).text((4, 4), b.name, fill=(255, 255, 255))
        if larg + card.width > W and linha:
            linhas.append(linha)
            linha, larg = [], 0
        linha.append(card)
        larg += card.width + 8
    linhas.append(linha)
    conceito = Image.open(CONCEITO).convert("RGB").resize((W, 900))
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
    folha_vila(builds, prev / "feerico_vila.png")
    ok &= layout({b.name: b for b in builds})
    sys.exit(0 if ok else 1)
