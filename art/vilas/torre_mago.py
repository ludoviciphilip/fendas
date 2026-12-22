"""Torre de mago abandonada (docs/concept/ref_raw/estr_torre_mago_1.webp).
Fuste de quartzo com rampa de purpur em espiral (é o caminho até a biblioteca), biblioteca em balanço,
telhado pontudo quebrado, ametista furando as paredes e pedras flutuando.
Frente em z = 0; +x é a esquerda da imagem. Rodar: /usr/bin/python3 art/vilas/torre_mago.py
"""
import math, random, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from estr_comum import *

P = "torre_mago_"
C = 10
TOPO = 26                 # altura dos pés na biblioteca
F0, GIRO = 0.7, 4 * math.pi  # começo da rampa (ângulo a partir da frente) e duas voltas
QUARTZO = {"quartz_block": 5, "quartz_bricks": 3, "smooth_quartz": 2, "calcite": 2}
PURPUR = {"purpur_block": 5, "purpur_pillar": 1}
MEIO, ALTO = 6, 18        # pés das salas com porta na rampa (nas costas)


def dist(x, z):
    return math.hypot(x - C, z - C)


def disco(r0, r1):
    """células com r0 < distância <= r1"""
    return [(x, z) for x in range(21) for z in range(21) if r0 < dist(x, z) <= r1]


def octo(x, z, hw, corte):
    dx, dz = abs(x - C), abs(z - C)
    return max(dx, dz) <= hw and dx + dz <= corte


def lado_de(x, z):
    """lado ALTO da escada virado para o centro"""
    dx, dz = x - C, z - C
    if abs(dx) >= abs(dz):
        return "w" if dx > 0 else "e"
    return "n" if dz > 0 else "s"


def fora_de(x, z):
    return {"w": "e", "e": "w", "n": "s", "s": "n"}[lado_de(x, z)]


# ------------------------------------------------------------------ fuste e salas
def fuste(b, r):
    for x, z in disco(-1, 4.7):
        parede = dist(x, z) > 3.6
        put(b, r, x, 0, z, {"stone_bricks": 3, "mossy_stone_bricks": 2, "cracked_stone_bricks": 1, "polished_andesite": 1})
        for y in range(1, TOPO - 1):
            if parede:
                nervura = abs(abs(x - C) - abs(z - C)) <= 1 and abs(x - C) >= 3 and abs(z - C) >= 3
                if y <= 2:
                    put(b, r, x, y, z, {"quartz_bricks": 3, "polished_diorite": 1, "calcite": 1})
                elif nervura:
                    tora(b, x, y, z, "purpur_pillar")
                else:
                    put(b, r, x, y, z, QUARTZO)
            else:
                b.set(x, y, z, "air")
    for h, mat in ((MEIO, {"dark_oak_planks": 3, "spruce_planks": 1}), (ALTO, {"dark_oak_planks": 2, "purpur_block": 1})):
        for x, z in disco(-1, 3.6):
            put(b, r, x, h - 1, z, mat)
    # porta da frente, em arco
    for x in (C - 1, C, C + 1):
        for y in (1, 2, 3):
            b.set(x, y, C - 4, "air")
    b.stair(C - 1, 3, C - 4, "purpur_stairs", "e", top=True)
    b.stair(C + 1, 3, C - 4, "purpur_stairs", "w", top=True)
    for x in (C - 2, C + 2):
        for y in (1, 2, 3):
            tora(b, x, y, C - 4, "purpur_pillar")
    for x in range(C - 2, C + 3):
        b.set(x, 4, C - 4, "purpur_block", pillar_axis="y")
    for x, h in ((C - 1, "e"), (C, "s"), (C + 1, "w")):
        b.stair(x, 4, C - 5, "purpur_stairs", "s")
    # portas das salas, dando na rampa (atrás)
    for h in (MEIO, ALTO):
        for x in (C - 1, C, C + 1):
            for y in range(h, h + 3):
                b.set(x, y, C + 4, "air")
        b.stair(C - 1, h + 2, C + 4, "purpur_stairs", "w", top=True)
        b.stair(C + 1, h + 2, C + 4, "purpur_stairs", "e", top=True)
    # frestas de vitral
    for y0, pontos in ((2, ((C - 4, C), (C + 4, C))), (9, ((C, C - 4), (C - 4, C))), (14, ((C + 4, C), (C, C - 4))), (20, ((C - 4, C), (C, C - 4)))):
        for i, (x, z) in enumerate(pontos):
            for y in (y0, y0 + 1):
                b.set(x, y, z, ("purple_stained_glass", "blue_stained_glass", "magenta_stained_glass")[(i + y) % 3])


def moveis(b, r):
    # térreo
    for x, z in ((C - 3, C), (C - 3, C + 1), (C + 3, C)):
        b.set(x, 1, z, "bookshelf"); b.set(x, 2, z, "bookshelf")
    bau(b, C, 1, C + 3, "north")
    lanterna(b, C - 2, 1, C + 2); lanterna(b, C + 2, 1, C - 2)
    b.set(C + 2, 1, C + 2, "cauldron", cauldron_liquid="water", fill_level=0)
    marco(b, "guard", C, 1, C)
    # sala do meio: alquimia
    b.set(C - 2, MEIO, C - 2, "brewing_stand", brewing_stand_slot_a_bit=False, brewing_stand_slot_b_bit=False, brewing_stand_slot_c_bit=False)
    b.set(C + 2, MEIO, C - 2, "cauldron", cauldron_liquid="water", fill_level=0)
    for y in range(MEIO, MEIO + 3):
        b.set(C, y, C - 3, "bookshelf")
    b.set(C - 3, MEIO, C, "amethyst_block"); b.set(C + 3, MEIO, C, "bookshelf")
    lanterna(b, C - 3, MEIO + 1, C)
    # sala alta: estudo
    bau(b, C - 3, ALTO, C, "east")
    for x, z in ((C - 1, C - 3), (C, C - 3), (C + 1, C - 3), (C + 3, C)):
        b.set(x, ALTO, z, "bookshelf")
    b.set(C + 2, ALTO, C + 1, "lectern", powered_bit=False, **{"minecraft:cardinal_direction": "west"})
    lanterna(b, C, ALTO + 1, C - 3)
    marco(b, "guard", C, ALTO, C)


# ------------------------------------------------------------------ biblioteca
def biblioteca(b, r):
    # mísulas em balanço: cada anel apoia no de dentro
    for y, raio, dentro in ((22, 5.4, 4.7), (23, 6.4, 4.7), (24, 7.3, 4.7)):
        for x, z in disco(dentro, raio):
            if dist(x, z) > raio - 1.05:
                b.stair(x, y, z, "purpur_stairs", lado_de(x, z), top=True)
            else:
                put(b, r, x, y, z, PURPUR)
    for x in range(21):
        for z in range(21):
            if octo(x, z, 7, 11):
                borda = not octo(x, z, 6, 9)
                put(b, r, x, TOPO - 1, z, PURPUR if borda else {"dark_oak_planks": 4, "spruce_planks": 1})
            elif octo(x, z, 8, 12):
                b.stair(x, TOPO - 1, z, "purpur_stairs", lado_de(x, z), top=True)
    # paredes: esteios escuros, reboco de quartzo e vitrais largos
    vidro = ("purple_stained_glass", "purple_stained_glass", "blue_stained_glass", "magenta_stained_glass")
    for x in range(21):
        for z in range(21):
            if not octo(x, z, 7, 11):
                continue
            for y in range(TOPO, TOPO + 5):
                ax, az = abs(x - C), abs(z - C)
                if octo(x, z, 6, 10) and not (ax == 6 and az == 4):
                    b.set(x, y, z, "air")
                    continue
                corre = ax if az == 7 else az if ax == 7 else None
                if corre is None:                          # chanfros: quartzo com fresta de vitral
                    if ax == 5 and az == 5 and y in (TOPO + 2, TOPO + 3):
                        b.set(x, y, z, vidro[(x + y) % 4])
                    else:
                        put(b, r, x, y, z, QUARTZO)
                elif corre in (2, 4):                      # esteios
                    tora(b, x, y, z, "dark_oak_log")
                elif y == TOPO + 4:
                    tora(b, x, y, z, "stripped_dark_oak_log", "x" if az == 7 else "z")
                elif corre <= 1 and y > TOPO:
                    b.set(x, y, z, vidro[(x * 3 + z * 5 + y) % 4])
                else:
                    put(b, r, x, y, z, QUARTZO)
    # interior
    for x, z in disco(-1, 9):
        ax, az = abs(x - C), abs(z - C)
        if (az == 6 and 1 < ax <= 3) or (ax == 6 and 1 < az <= 3):
            if z > C or x < C - 3:
                for y in range(TOPO, TOPO + 4):
                    b.set(x, y, z, "bookshelf")
    for x in (C - 1, C, C + 1):
        for y in range(TOPO, TOPO + 3):
            b.set(x, y, C + 6, "bookshelf")
    b.set(C, TOPO, C + 5, "air")
    bau(b, C, TOPO, C + 4, "north")
    b.marcos[-1] = ("best",) + b.marcos[-1][1:]
    for x, f in ((C - 2, "east"), (C + 2, "west")):
        b.set(x, TOPO, C + 4, "lectern", powered_bit=False, **{"minecraft:cardinal_direction": "north"})
    for x, z in ((C - 1, C + 1), (C, C + 1), (C + 1, C + 1)):
        b.slab(x, TOPO, z, "dark_oak_slab", top=True)
    for x, z in ((C - 4, C + 4), (C + 4, C + 4), (C + 5, C)):
        b.set(x, TOPO, z, "amethyst_block")
        lanterna(b, x, TOPO + 1, z)
    for x in (C - 3, C + 3):
        for z in (C - 3, C + 3):
            b.set(x, TOPO + 4, z, "iron_chain", pillar_axis="y")
            lanterna(b, x, TOPO + 3, z, True)
            tora(b, x, TOPO + 5, z, "dark_oak_log")
    marco(b, "guard", C - 2, TOPO, C - 1)
    marco(b, "guard", C + 3, TOPO, C + 1)


# ------------------------------------------------------------------ telhado pontudo e quebrado
def telhado(b, r):
    y0 = TOPO + 5
    for x in range(21):  # forro e beiral escuro
        for z in range(21):
            if octo(x, z, 7, 11):
                put(b, r, x, y0, z, {"dark_oak_planks": 1})
            elif octo(x, z, 8, 13):
                b.stair(x, y0, z, "dark_oak_stairs", lado_de(x, z), top=True)
    aneis = [(8, 13), (6, 9), (5, 8), (4, 6), (3, 5), (2, 3), (2, 3), (1, 2), (1, 2)]
    for k, (hw, corte) in enumerate(aneis):
        y = y0 + 1 + k
        prox = aneis[k + 1] if k + 1 < len(aneis) else (0, 0)
        for x in range(21):
            for z in range(21):
                if not octo(x, z, hw, corte):
                    continue
                if octo(x, z, hw - 1, corte - 2):
                    if not octo(x, z, prox[0] - 1, prox[1] - 2):
                        b.set(x, y, z, "purpur_block", pillar_axis="y")  # apoio sob o anel de cima
                    continue
                m = "purpur_stairs" if (x + z + k) % 7 else "crimson_stairs"
                if k >= 8:
                    m = "polished_blackstone_brick_stairs"
                if abs(abs(x - C) - abs(z - C)) <= 0 and k < 8:  # espigões escuros
                    m = "crimson_stairs"
                if k == 0:
                    m = "dark_oak_stairs"
                if hw == prox[0]:
                    put(b, r, x, y, z, PURPUR)
                else:
                    b.stair(x, y, z, m, lado_de(x, z))
    yt = y0 + 1 + len(aneis)
    b.set(C, yt - 1, C, "purpur_block", pillar_axis="y")
    for y in range(yt, 43):  # agulha
        b.set(C, y, C, "polished_blackstone_wall" if y > yt else "purpur_pillar", **({} if y > yt else {"pillar_axis": "y"}))
    b.set(C, 43, C, "end_rod", facing_direction=1)
    # rombo diagonal na frente/esquerda, com as bordas queimadas
    furo = set()
    for k, x0, larg in ((1, 4, 2), (2, 2, 3), (3, 1, 3), (4, 0, 3), (5, 0, 2), (6, -1, 2)):
        for dx in range(x0, x0 + larg):
            for z in range(0, C):
                p = (C + dx, y0 + 1 + k, z)
                if p in b.b and abs(z - C) >= 1:
                    furo.add(p)
    for p in furo:
        del b.b[p]
    for x, y, z in sorted(furo):
        b.set(x, y, z, "air")
    for (x, y, z), (n, _) in sorted(b.b.items()):
        if y > y0 and n != AIR and any(q in furo for q in ((x + 1, y, z), (x - 1, y, z), (x, y + 1, z), (x, y - 1, z), (x, y, z + 1))):
            put(b, r, x, y, z, {"blackstone": 2, "polished_blackstone": 1, "obsidian": 1, "purpur_block": 1})
    for x, y, z in ((C + 4, 36, C - 1), (C + 2, 39, C)):  # farpas
        if b.get(x - 1, y, z) not in (None, AIR):
            b.set(x, y, z, "blackstone_wall")


# ------------------------------------------------------------------ rampa em espiral
def rampa(b, r):
    passo = []
    for x, z in disco(4.7, 6.75):
        a = math.atan2(C - x, C - z) % (2 * math.pi)  # 0 = frente, cresce pela direita da imagem
        for volta in range(3):
            t = a + volta * 2 * math.pi - F0
            if -0.001 <= t <= GIRO + .05:
                h = 1 + round((TOPO - 1) * min(t, GIRO) / GIRO * 2) / 2
                passo.append((h, x, z))
    for h, x, z in sorted(passo):
        if h == int(h):
            y, alto = int(h) - 1, True
        else:
            y, alto = int(h), False
        for k in range(1 if alto else 0, 4):  # folga sobre a rampa (abre o balanço e o piso da biblioteca)
            if y + k < b.size[1]:
                b.set(x, y + k, z, "air")
        b.slab(x, y, z, "purpur_slab", top=alto)
        fora = dist(x, z) > 5.75
        if y >= 1:
            if fora:
                b.stair(x, y - 1, z, "purpur_stairs", lado_de(x, z), top=True)
            else:
                put(b, r, x, y - 1, z, PURPUR)
        if h <= 3.5:  # arranque maciço
            for k in range(0, y - 1):
                put(b, r, x, k, z, PURPUR)


# ------------------------------------------------------------------ ametista, hastes e pedras soltas
def cristal(b, x, y, z, face):
    b.set(x, y, z, "amethyst_cluster", **{"minecraft:block_face": face})


def vao(b, x, y, z):
    """não invade a rampa nem o ar dela"""
    return 0 <= x < 21 and 0 <= z < 21 and b.get(x, y, z) is None


def ametista(b, r):
    # (direção para fora, altura, deslocamento lateral)
    for (dx, dz), y, lat in (((0, -1), 11, 2), ((-1, 0), 16, -1), ((0, -1), 18, -2), ((0, -1), 5, -1), ((1, 0), 9, 1), ((1, 0), 20, -1), ((0, 1), 13, 2)):
        lx, lz = abs(dz), abs(dx)
        base = lambda d, l, h: (C + dx * d + lx * l, y + h, C + dz * d + lz * l)
        # ferida na parede
        for l, h in ((lat, 0), (lat, 1), (lat, -1), (lat + 1, 0), (lat - 1, 1)):
            x, yy, z = base(4, l, h)
            if b.get(x, yy, z) not in (None, AIR):
                b.set(x, yy, z, "amethyst_block" if (l, h) != (lat - 1, 1) else "crying_obsidian")
        postos = []
        for d, l, h in ((5, 0, 0), (5, 1, 0), (5, 0, -1), (5, 0, 1), (6, 0, 1), (6, -1, 1), (5, -1, 1), (6, 1, 0), (7, 0, 2), (5, 1, -1)):
            p = base(d, lat + l, h)
            viz = [(p[0] - dx, p[1], p[2] - dz), (p[0], p[1] - 1, p[2]), (p[0], p[1] + 1, p[2]), (p[0] + lx, p[1], p[2] + lz), (p[0] - lx, p[1], p[2] - lz)]
            if vao(b, *p) and any("amethyst" in (b.get(*q) or "") or "quartz" in (b.get(*q) or "") for q in viz):
                b.set(*p, "amethyst_block"); postos.append(p)
        nome = {(0, -1): "north", (0, 1): "south", (-1, 0): "west", (1, 0): "east"}[dx, dz]
        for x, yy, z in postos:
            for (ox, oy, oz), f in (((0, 1, 0), "up"), ((dx, 0, dz), nome), ((0, -1, 0), "down")):
                if vao(b, x + ox, yy + oy, z + oz) and r.random() < .75:
                    cristal(b, x + ox, yy + oy, z + oz, f)


def hastes(b, r):
    """luzes em vara: um consolo na parede e duas hastes de pé sobre ele"""
    for (dx, dz), y, lat in (((0, -1), 8, -2), ((0, -1), 14, 3), ((-1, 0), 9, 1), ((1, 0), 14, -2), ((0, -1), 3, 3), ((1, 0), 4, 1)):
        x, z = C + dx * 5 + abs(dz) * lat, C + dz * 5 + abs(dx) * lat
        atras = b.get(x - dx, y, z - dz)
        if atras in (None, AIR) or not all(vao(b, x, y + k, z) for k in range(3)):
            continue
        b.stair(x, y, z, "purpur_stairs", lado_de(x, z), top=True)
        for k in (1, 2):
            b.set(x, y + k, z, "end_rod", facing_direction=1)


def pedras(b, r):
    soltas = [(1, 30, 6, 2), (3, 35, 4, 1), (0, 36, 11, 2), (2, 40, 8, 1), (5, 41, 3, 1), (19, 29, 7, 2), (18, 34, 3, 1), (20, 37, 10, 1),
              (17, 40, 6, 2), (15, 43, 9, 1), (4, 29, 17, 1), (16, 33, 17, 2), (8, 40, 19, 1), (2, 33, 1, 1), (17, 31, 1, 1), (6, 43, 13, 1),
              (0, 27, 10, 1), (20, 27, 13, 1), (14, 38, 1, 1)]
    for x, y, z, s in soltas:
        cubo = [(x, y, z)] if s == 1 else [(x, y, z), (x + 1, y, z), (x, y, z + 1), (x, y + 1, z), (x + 1, y + 1, z)]
        for p in cubo:
            if p[0] < 21 and p[1] < 44 and p[2] < 21 and p not in b.b:
                put(b, r, *p, {"cobbled_deepslate": 3, "deepslate": 2, "polished_blackstone": 1, "tuff": 1})
                b.soltos.add(p)


def torre():
    r = random.Random(131)
    b = nova(P + "torre", 21, 44, 21)
    fuste(b, r)
    biblioteca(b, r)
    telhado(b, r)
    rampa(b, r)
    moveis(b, r)
    ametista(b, r)
    hastes(b, r)
    pedras(b, r)
    return finalizar(b)


# ------------------------------------------------------------------ mata escura em volta
def arvore(name, seed, h):
    r = random.Random(seed)
    b = nova(P + name, 7, h + 4, 7)
    for x, z in ((3, 3), (2, 3), (3, 2), (4, 3), (3, 4)):
        put(b, r, x, 0, z, {"podzol": 1, "coarse_dirt": 1})
        tora(b, x, 1, z, "spruce_wood")
    for y in range(2, h + 1):
        tora(b, 3, y, 3, "spruce_log")
    for y in range(4, h + 3):
        raio = 0 if y >= h + 2 else 1 if (y >= h or y % 3 == 0) else 2 if y % 3 == 1 else 3
        for x in range(7):
            for z in range(7):
                d = abs(x - 3) + abs(z - 3)
                if d <= raio + (raio > 1) and max(abs(x - 3), abs(z - 3)) <= raio and (x, y, z) not in b.b and not (d > raio and r.random() < .5):
                    b.set(x, y, z, "spruce_leaves", persistent_bit=True)
    for y in range(h + 1, h + 4):
        if (3, y, 3) not in b.b:
            b.set(3, y, 3, "spruce_leaves", persistent_bit=True)
    return finalizar(b)


def ruina():
    """cacos da torre caídos no mato"""
    r = random.Random(137)
    b = nova(P + "ruina", 5, 4, 4)
    for x, z, h in ((0, 1, 1), (1, 1, 2), (2, 2, 1), (3, 1, 1), (1, 2, 1), (4, 3, 1)):
        put(b, r, x, 0, z, {"mossy_cobblestone": 1, "moss_block": 1})
        for y in range(1, h + 1):
            put(b, r, x, y, z, {"purpur_block": 2, "cobbled_deepslate": 2, "quartz_bricks": 1})
    b.stair(2, 1, 1, "purpur_stairs", "w")
    b.set(1, 3, 1, "amethyst_cluster", **{"minecraft:block_face": "up"})
    b.set(3, 0, 0, "moss_block"); b.set(3, 1, 0, "fern")
    return b


TUDO = [torre, lambda: arvore("arvore1", 141, 13), lambda: arvore("arvore2", 142, 9), ruina]


def layout():
    q = lambda i, dx, dz, f=0: {"id": P + i, "dx": dx, "dz": dz, "facing": f}
    return {
        "footprint": 16,
        "landmark": P + "torre",
        "buildings": [q("torre", 0, 0)],
        "props": [q("ruina", -9, -8), q("ruina", 11, -4, 1), q("ruina", 3, 12, 2)],
        "ground": [{"block": "minecraft:grass_block", "weight": 36}, {"block": "minecraft:podzol", "weight": 24},
                   {"block": "minecraft:moss_block", "weight": 20}, {"block": "minecraft:coarse_dirt", "weight": 14},
                   {"block": "minecraft:mossy_cobblestone", "weight": 6}],
        "paths": [{"from": [0, -15], "to": [0, -7], "block": "minecraft:mossy_cobblestone"},
                  {"from": [-1, -11], "to": [-1, -8], "block": "minecraft:cracked_stone_bricks"}],
        "notes": "Torre do mago; gerado por art/vilas/torre_mago.py",
    }


def mata():
    q = lambda i, dx, dz, f=0: {"id": P + i, "dx": dx, "dz": dz, "facing": f}
    return {"footprint": 16, "props": [q("arvore1", -11, 4), q("arvore2", -12, -3), q("arvore1", 11, 2), q("arvore2", 8, 9), q("arvore2", -4, 11)]}


ENTRADA = (0, -9)


if __name__ == "__main__":
    mod = sys.modules[__name__]
    pecas, erros = salvar_pecas(mod)
    gravar_layout("torre_mago", layout(), mata())
    L, M, B = carregar("torre_mago", [mod])
    v, marcos, sobre, dono, soltos = montar(L, M, B)
    marcos += [("entrance", ENTRADA[0], 1, ENTRADA[1])]
    j = gravar_marcos("torre_mago", marcos)
    e, alc = checar_sitio("torre_mago", v, marcos, sobre, soltos, L["footprint"])
    print("marcos:", len(j["chests"]), "baús,", len(j["guards"]), "guardas; pés na biblioteca:", TOPO, "erros:", erros + e)
    vistas = [previa(L, M, v, 8, 14, 12, bg=(62, 56, 82)), previa(L, M, v, 55, 20, 9, bg=(62, 56, 82)),
              previa(L, M, v, 190, 22, 9, bg=(62, 56, 82)), previa(L, {"footprint": 16, "props": []}, v, 20, 55, 9, bg=(62, 56, 82), corte=TOPO + 3)]
    folha("torre_mago", ROOT / "docs/concept/ref_raw/estr_torre_mago_1.webp", vistas, pecas, 8)
