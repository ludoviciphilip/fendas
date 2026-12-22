"""Acampamento de bandidos (docs/concept/ref_raw/estr_acampamento_bandidos_1.webp).
Frente em z = 0, y = 0 substitui o chão; +x é a esquerda da imagem. Rodar: /usr/bin/python3 art/vilas/acampamento.py
"""
import random, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from estr_comum import *

CHAO = {"coarse_dirt": 5, "packed_mud": 2, "podzol": 2, "dirt_with_roots": 1}
P = "acampamento_"


def chao(b, r, cx, cz, rx, rz):
    w, _, d = b.size
    for x in range(w):
        for z in range(d):
            if ((x - cx) / rx) ** 2 + ((z - cz) / rz) ** 2 <= 1 + r.uniform(-.2, .2):
                put(b, r, x, 0, z, CHAO)


def piso(b, r):
    """chão sob tudo que encosta nele"""
    for (x, y, z), (n, _) in sorted(b.b.items()):
        if y == 1 and n != AIR and b.get(x, 0, z) is None:
            put(b, r, x, 0, z, CHAO)


def barril(b, x, y, z, f=1):
    b.set(x, y, z, "barrel", facing_direction=f, open_bit=False)


# ------------------------------------------------------------------ tendas
def tenda(name, seed, d, bau_dentro=False, lona=("mangrove", "spruce", "mangrove", "dark_oak", "mangrove")):
    """A de lona remendada em faixas; boca para -z, cumeeira ao longo de z"""
    r = random.Random(seed)
    b = nova(P + name, 9, 9, d)
    chao(b, r, 4, d / 2, 4.6, d / 2 + .3)
    cheio = {"mangrove": {"mangrove_planks": 5, "red_wool": 3, "stripped_mangrove_wood": 1},
             "spruce": {"spruce_planks": 5, "brown_wool": 2, "stripped_spruce_wood": 1},
             "dark_oak": {"dark_oak_planks": 4, "brown_wool": 3}}
    for z in range(1, d):
        for k, mad in enumerate(lona[:4]):
            y = k + 1
            for x, alto, dentro in ((k, "e", k + 1), (8 - k, "w", 7 - k)):
                m = mad
                if r.random() < .09:
                    m = r.choice(["pale_oak", "birch"])  # remendo claro
                b.stair(x, y, z, m + "_stairs", alto)
                if z >= 3:  # forro escuro; os 2 primeiros vãos sem forro deixam a boca larga
                    put(b, r, dentro, y, z, {"black_wool": 2, "brown_wool": 1})
        put(b, r, 4, 5, z, cheio[lona[4]])
        b.stair(3, 5, z, lona[4] + "_stairs", "e")
        b.stair(5, 5, z, lona[4] + "_stairs", "w")
        b.slab(4, 6, z, ("mangrove" if z % 3 else "spruce") + "_slab")
    # fundo fechado com pano escuro
    for y in range(1, 5):
        for x in range(y + 1, 8 - y):
            put(b, r, x, y, d - 2, {"black_wool": 4, "brown_wool": 1})
    # armação da frente: cumeeira saindo, varas cruzadas e pontas claras
    for x, alto in ((0, "e"), (8, "w")):
        b.stair(x, 1, 0, "dark_oak_stairs", alto)
    for x in (1, 7):  # só as varas dos cantos: a boca fica aberta e escura
        b.set(x, 1, 0, "spruce_fence")
        tora(b, x, 2, 0, "stripped_spruce_log")
    for y, x in ((3, 2), (4, 3)):
        for xx in (x, 8 - x):
            tora(b, xx, y, 0, "stripped_spruce_log")
    for z in (0,):
        tora(b, 4, 5, z, "stripped_spruce_log", "z")
        for x in (3, 5):
            tora(b, x, 5, z, "spruce_log", "x")
    tora(b, 4, 6, 0, "stripped_spruce_log")
    b.set(4, 7, 0, "pale_oak_fence")
    for x in (3, 5):
        b.set(x, 6, 0, "spruce_fence")
        b.set(x, 7, 0, "pale_oak_fence") if x == 3 else None
    b.set(4, 6, d - 1, "spruce_fence")
    b.set(4, 7, d - 1, "pale_oak_fence")
    tora(b, 4, 5, d - 1, "stripped_spruce_log", "z")
    b.set(2, 1, d - 3, "brown_carpet"); b.set(3, 1, d - 3, "red_carpet"); b.set(3, 1, d - 4, "red_carpet")
    barril(b, 6, 1, d - 3)
    if bau_dentro:
        bau(b, 5, 1, d - 3, "north")
    else:
        b.set(5, 1, d - 3, "composter", composter_fill_level=0)
    ar(b, 1, 1, 0, 7, 1, 2)
    ar(b, 2, 2, 0, 6, 2, 2)
    ar(b, 3, 3, 0, 5, 3, 2)
    ar(b, 2, 1, 3, 6, 1, d - 3)
    ar(b, 3, 2, 3, 5, 3, d - 3)
    piso(b, r)
    return finalizar(b)


# ------------------------------------------------------------------ fogueira central
def fogo_central():
    r = random.Random(5)
    b = nova(P + "fogueira", 11, 4, 11)
    chao(b, r, 5, 5, 5.3, 5.3)
    for x in range(3, 8):
        for z in range(3, 8):
            put(b, r, x, 0, z, {"coarse_dirt": 3, "packed_mud": 3, "cobblestone": 1})
    fogueira(b, 5, 1, 5)
    for dx, dz, m in ((-1, 0, "cobblestone_slab"), (1, 0, "andesite_slab"), (0, -1, "cobblestone_slab"), (0, 1, "mossy_cobblestone_slab"),
                      (-1, -1, "cobblestone"), (1, 1, "andesite"), (1, -1, "cobblestone_slab"), (-1, 1, "andesite_slab")):
        if m.endswith("slab"):
            b.slab(5 + dx, 1, 5 + dz, m)
        else:
            b.set(5 + dx, 1, 5 + dz, m)
    for x in (4, 5, 6):  # toras de sentar
        tora(b, x, 1, 9, "spruce_log", "x")
    for z in (3, 4, 5):
        tora(b, 1, 1, z, "spruce_log", "z")
    for z in (2, 3, 4):
        tora(b, 9, 1, z, "stripped_spruce_log" if z == 3 else "spruce_log", "z")
    b.set(8, 1, 8, "andesite"); b.slab(7, 1, 8, "cobblestone_slab"); b.set(8, 2, 8, "cobblestone_wall")
    piso(b, r)
    return finalizar(b)


# ------------------------------------------------------------------ vigia torta
def vigia():
    r = random.Random(8)
    b = nova(P + "vigia", 13, 14, 7)
    chao(b, r, 5, 3, 6, 3.4)
    for x, z in ((1, 1), (5, 1), (1, 5), (5, 5)):
        for y in range(1, 7):
            tora(b, x, y, z, "spruce_log" if y < 4 else "stripped_spruce_log")
    tora(b, 0, 1, 1, "spruce_log", "x"); tora(b, 1, 1, 0, "spruce_log", "z"); tora(b, 6, 1, 5, "spruce_log", "x")
    for x in (2, 3, 4):  # travamento em X atrás e na frente
        tora(b, x, 3, 5, "stripped_oak_log", "x")
        b.set(x, 3, 1, "spruce_fence")
    b.set(2, 2, 1, "spruce_fence"); b.set(4, 4, 1, "spruce_fence"); b.set(2, 4, 5, "spruce_fence"); b.set(4, 2, 5, "spruce_fence")
    for z in (2, 3, 4):
        b.set(1, 3, z, "spruce_fence")
    for x in range(0, 6):
        for z in range(0, 7):
            if not (x == 0 and z in (0, 6)):
                put(b, r, x, 6, z, {"spruce_planks": 4, "dark_oak_planks": 1, "oak_planks": 1})
    # guarda-corpo
    for x in range(0, 6):
        for z in (0, 6):
            if (x, 6, z) in b.b:
                b.set(x, 7, z, "spruce_fence")
    for z in range(0, 7):
        b.set(0, 7, z, "spruce_fence") if (0, 6, z) in b.b else None
        if z not in (2, 3):
            b.set(5, 7, z, "spruce_fence")
    for x, z in ((0, 1), (0, 5), (5, 1), (5, 5)):
        for y in range(7, 10):
            tora(b, x, y, z, "stripped_spruce_log") if y == 7 else b.set(x, y, z, "spruce_fence")
    # escada de degraus subindo pelo lado (+x)
    for i in range(6):
        x, y = 11 - i, 1 + i
        for z in (2, 3):
            b.stair(x, y, z, "spruce_stairs", "w")
            if y > 1:
                b.stair(x, y - 1, z, "dark_oak_stairs", "e", top=True)
        if i in (1, 3):
            for yy in range(1, y - 1):
                b.set(x, yy, 3, "spruce_fence")
    # toldo de lona remendada (vermelho e marrom), caído nas bordas
    for x in range(0, 6):
        for z in range(0, 7):
            if z in (0, 6):
                b.slab(x, 10, z, "spruce_slab" if x in (1, 4) else "mangrove_slab")
            elif (x, z) in ((1, 2), (4, 4), (4, 1)):
                b.set(x, 10, z, "brown_wool")
            else:
                b.slab(x, 10, z, "mangrove_slab" if (x + 2 * z) % 5 else "dark_oak_slab", top=True)
        for z in (2, 3, 4):
            if (x, z) in ((1, 2), (2, 2), (4, 4)):
                b.set(x, 11, z, "red_wool")
            else:
                b.slab(x, 11, z, "spruce_slab" if (x, z) in ((2, 3), (3, 3), (5, 2), (0, 4)) else "mangrove_slab")
    for x, z in ((0, 1), (0, 5), (5, 1), (5, 5)):
        b.set(x, 10, z, "spruce_fence")
    for x, m in ((0, "mangrove"), (2, "spruce"), (3, "mangrove"), (5, "mangrove")):  # franja rasgada
        alcapao(b, x, 9, 0, m, 2)
    for x, z in ((1, 6), (4, 6)):
        alcapao(b, x, 9, z, "mangrove", 3)
    # braço com lanterna
    tora(b, 6, 10, 0, "stripped_spruce_log", "x"); tora(b, 7, 10, 0, "stripped_spruce_log", "x")
    b.set(7, 9, 0, "iron_chain", pillar_axis="y"); lanterna(b, 7, 8, 0, True)
    barril(b, 2, 1, 3); barril(b, 3, 1, 3, 2); barril(b, 2, 2, 3)
    marco(b, "guard", 2, 7, 3)
    piso(b, r)
    return finalizar(b)


# ------------------------------------------------------------------ carroça tombada
def carroca():
    r = random.Random(13)
    b = nova(P + "carroca", 12, 6, 8)
    chao(b, r, 6, 4, 6, 3.6)
    lona = {"white_wool": 9, "light_gray_wool": 2}
    # lona em arco caída (lado -x, direita da imagem)
    for x in range(0, 6):
        alt = [1, 2, 3, 3, 2]
        for i, h in enumerate(alt):
            z = 2 + i
            put(b, r, x, h, z, lona)
            if i in (0, 4):
                for y in range(1, h):
                    put(b, r, x, y, z, lona)
        if x == 0:
            for i, h in enumerate(alt):
                tora(b, x, h, 2 + i, "spruce_log", "z")
    b.stair(1, 1, 1, "pale_oak_stairs", "s"); b.stair(3, 1, 1, "birch_stairs", "s"); b.slab(4, 1, 1, "pale_oak_slab")
    # caçamba de lado
    for x in range(6, 10):
        for z in range(2, 7):
            for y in (1, 2, 3):
                borda = z in (2, 6) or y == 1
                if x in (6, 9):
                    tora(b, x, y, z, "dark_oak_log" if borda else "spruce_log", "z")
                elif z == 6 or y == 1:
                    put(b, r, x, y, z, {"spruce_planks": 3, "dark_oak_planks": 1})
    for x in (7, 8):
        for y in (2, 3):
            b.stair(x, y, 2, "spruce_stairs", "s", top=y == 3)
        b.slab(x, 4, 6, "spruce_slab")
    for x in range(6, 10):
        b.slab(x, 4, 2, "dark_oak_slab")
    # rodas deitadas por cima
    for cx in (6, 9):
        tora(b, cx, 4, 4, "stripped_dark_oak_log")
        b.set(cx, 3, 4, "dark_oak_planks"); b.set(cx, 2, 4, "dark_oak_planks")
        for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            alcapao(b, cx + dx, 4, 4 + dz, "dark_oak", 0, aberto=False, emcima=False)
        b.set(cx, 5, 4, "dark_oak_button", facing_direction=1, button_pressed_bit=False)
        for dx, dz in ((1, 1), (-1, -1), (1, -1), (-1, 1)):
            b.slab(cx + dx, 3, 4 + dz, "spruce_slab", top=True)
    # varal da carroça e carga espalhada
    b.set(10, 1, 3, "spruce_fence"); b.set(11, 1, 3, "spruce_fence")
    b.set(10, 1, 5, "spruce_fence"); b.set(11, 1, 5, "spruce_fence")
    barril(b, 6, 1, 0, 2); barril(b, 7, 1, 1, 1); b.slab(9, 1, 0, "oak_slab"); alcapao(b, 8, 1, 0, "oak", 0, aberto=False)
    barril(b, 10, 1, 1); b.set(4, 1, 0, "composter", composter_fill_level=0)
    piso(b, r)
    return finalizar(b)


# ------------------------------------------------------------------ adereços
def estacas():
    r = random.Random(17)
    b = nova(P + "estacas", 7, 6, 1)
    for x, h in enumerate((3, 4, 3, 2, 4, 3, 3)):
        for y in range(1, h + 1):
            tora(b, x, y, 0, "spruce_log" if x % 3 else "stripped_spruce_log")
        b.set(x, h + 1, 0, "spruce_fence") if x % 2 == 0 else b.slab(x, h + 1, 0, "spruce_slab")
    piso(b, r)
    return finalizar(b)


def cerca():
    r = random.Random(19)
    b = nova(P + "cerca", 7, 4, 3)
    for x in range(0, 5):
        b.set(x, 1, 1, "spruce_fence")
    b.set(4, 1, 2, "spruce_fence")
    tora(b, 0, 1, 1, "spruce_log"); tora(b, 0, 2, 1, "stripped_spruce_log")
    b.set(2, 2, 1, "spruce_fence")
    b.set(6, 1, 1, "mossy_cobblestone"); b.slab(5, 1, 0, "cobblestone_slab")
    b.set(1, 0, 0, "grass_block"); b.set(1, 1, 0, "short_grass")
    piso(b, r)
    return finalizar(b)


def espantalho():
    """suporte de ossos cruzados"""
    r = random.Random(23)
    b = nova(P + "espantalho", 3, 4, 1)
    b.set(1, 1, 0, "spruce_fence"); b.set(1, 2, 0, "spruce_fence")
    b.set(0, 2, 0, "spruce_fence"); b.set(2, 2, 0, "spruce_fence")
    b.set(0, 3, 0, "pale_oak_fence"); b.set(2, 3, 0, "pale_oak_fence")
    b.set(1, 3, 0, "bone_block", pillar_axis="y")
    piso(b, r)
    return finalizar(b)


def caixotes():
    r = random.Random(29)
    b = nova(P + "caixotes", 4, 5, 3)
    barril(b, 0, 1, 1); barril(b, 1, 1, 1, 3); barril(b, 1, 2, 1)
    b.set(2, 1, 1, "composter", composter_fill_level=0)
    b.set(1, 1, 2, "hay_block", pillar_axis="x"); b.set(2, 1, 2, "hay_block", pillar_axis="z")
    b.set(0, 1, 0, "brown_wool"); alcapao(b, 0, 2, 0, "spruce", 0, aberto=False)
    for y in (1, 2, 3):  # tocha alta
        b.set(3, y, 0, "spruce_fence")
    lanterna(b, 3, 4, 0)
    piso(b, r)
    return finalizar(b)


def tocha_alta():
    r = random.Random(33)
    b = nova(P + "tocha", 1, 4, 1)
    put(b, r, 0, 0, 0, CHAO)
    b.set(0, 1, 0, "spruce_fence"); b.set(0, 2, 0, "spruce_fence")
    b.set(0, 3, 0, "torch", torch_facing_direction="top")
    return finalizar(b)


# ------------------------------------------------------------------ pinheiros em volta
def pinheiro(name, seed, h, larg):
    """copa em camadas; persistent_bit para não decair"""
    r = random.Random(seed)
    lado, c = 2 * larg + 1, larg
    b = nova(P + name, lado, h + 4, lado)
    put(b, r, c, 0, c, {"podzol": 1, "coarse_dirt": 1})
    for y in range(1, h + 1):
        tora(b, c, y, c, "spruce_log")
    for y in range(5, h + 3):
        teto = 0 if y >= h + 2 else 1 if y >= h - 1 else larg if y < h - 6 else 2
        raio = teto if (h - y) % 2 else max(teto - 1, 1 if teto else 0)
        if larg == 1 and y >= h - 4 and (h - y) % 2 == 0:
            raio = 0
        for x in range(lado):
            for z in range(lado):
                dx, dz = abs(x - c), abs(z - c)
                if max(dx, dz) <= raio and dx + dz <= raio + (raio > 1) and (x, y, z) not in b.b:
                    b.set(x, y, z, "spruce_leaves", persistent_bit=True)
    b.set(c, h + 3, c, "spruce_leaves", persistent_bit=True)
    return finalizar(b)


MATA = [lambda: pinheiro("pinheiro1", 201, 16, 3), lambda: pinheiro("pinheiro2", 202, 12, 2), lambda: pinheiro("pinheiro3", 203, 14, 1), lambda: pinheiro("pinheiro4", 204, 11, 1)]


def varal():
    """bandeirolas entre dois mastros"""
    r = random.Random(31)
    b = nova(P + "varal", 9, 8, 1)
    for x in (0, 8):
        for y in range(1, 7):
            b.set(x, y, 0, "spruce_fence")
    for x in range(1, 8):
        b.set(x, 6, 0, "iron_chain", pillar_axis="x")
        if x % 2:
            alcapao(b, x, 5, 0, "mangrove" if x % 4 == 1 else "crimson", 3)
    piso(b, r)
    return finalizar(b)


TUDO = [lambda: tenda("tenda1", 1, 8), lambda: tenda("tenda2", 2, 7), lambda: tenda("tenda3", 3, 8, bau_dentro=True),
        fogo_central, vigia, carroca, estacas, cerca, espantalho, caixotes, varal,
        tocha_alta] + MATA


# ------------------------------------------------------------------ layout
def layout():
    q = lambda i, dx, dz, f=0: {"id": P + i, "dx": dx, "dz": dz, "facing": f}
    return {
        "footprint": 18,
        "landmark": P + "fogueira",
        # bocas das tendas (z = 0 da peça) viradas para a fogueira: 1 = para -x, 3 = para +x
        "buildings": [q("tenda1", 11, -3, 1), q("tenda2", 10, 7, 1), q("tenda3", -11, 0, 3), q("vigia", -3, 12, 0)],
        "props": [q("fogueira", 0, -1), q("carroca", -7, -10), q("estacas", -13, 9), q("estacas", 5, 15), q("estacas", -14, -8, 1),
                  q("cerca", 8, -12), q("cerca", -1, -15, 2), q("espantalho", 4, -11), q("espantalho", -6, -15),
                  q("caixotes", 16, 1, 1), q("caixotes", -11, 11), q("varal", 5, 5, 1), q("tocha", 5, -7), q("tocha", -6, 5)],
        "ground": [{"block": "minecraft:grass_block", "weight": 36}, {"block": "minecraft:coarse_dirt", "weight": 28},
                   {"block": "minecraft:podzol", "weight": 18}, {"block": "minecraft:dirt_with_roots", "weight": 10},
                   {"block": "minecraft:packed_mud", "weight": 8}],
        "paths": [{"from": [0, -17], "to": [0, -7], "block": "minecraft:coarse_dirt"},
                  {"from": [-4, -5], "to": [3, -5], "block": "minecraft:packed_mud"},
                  {"from": [-4, 2], "to": [3, 2], "block": "minecraft:coarse_dirt"},
                  {"from": [3, -3], "to": [5, -3], "block": "minecraft:coarse_dirt"},
                  {"from": [3, 2], "to": [5, 6], "block": "minecraft:packed_mud"},
                  {"from": [-7, -1], "to": [-4, -1], "block": "minecraft:coarse_dirt"},
                  {"from": [2, 3], "to": [2, 9], "block": "minecraft:packed_mud"}],
        "notes": "Acampamento de bandidos; gerado por art/vilas/acampamento.py",
    }


# (pinheiro, dx, dz): só na borda, fora da área de andar
PINHEIROS = [("pinheiro3", -17, 1), ("pinheiro4", -16, 5), ("pinheiro2", -12, 5), ("pinheiro3", -11, 10), ("pinheiro3", -3, 16), ("pinheiro4", 1, 17), ("pinheiro3", 3, 13),
             ("pinheiro4", 5, 16), ("pinheiro3", 7, 13), ("pinheiro4", 11, 12), ("pinheiro3", 14, 9), ("pinheiro4", 14, 5), ("pinheiro3", 12, 2), ("pinheiro3", 17, 2)]


def mata():
    return {"footprint": 18, "props": [{"id": P + i, "dx": x, "dz": z, "facing": 0} for i, x, z in PINHEIROS]}


GUARDAS = [(4, -5), (-5, -4), (2, 5), (1, -13)]  # no chão; o 5º fica na vigia
ENTRADA = (0, -16)


if __name__ == "__main__":
    mod = sys.modules[__name__]
    pecas, erros = salvar_pecas(mod)
    gravar_layout("acampamento", layout(), mata())
    L, M, B = carregar("acampamento", [mod])
    v, marcos, sobre, dono, soltos = montar(L, M, B)
    marcos += [("guard", x, 1, z) for x, z in GUARDAS] + [("entrance", ENTRADA[0], 1, ENTRADA[1])]
    j = gravar_marcos("acampamento", marcos)
    e, alc = checar_sitio("acampamento", v, marcos, sobre, soltos, L["footprint"])
    print("marcos:", len(j["chests"]), "baús,", len(j["guards"]), "guardas;", "erros:", erros + e)
    vistas = [previa(L, M, v, 0, 30, 15), previa(L, M, v, 40, 35, 11), previa(L, M, v, -40, 35, 11), previa(L, M, v, 180, 40, 11)]
    folha("acampamento", ROOT / "docs/concept/ref_raw/estr_acampamento_bandidos_1.webp", vistas, pecas)
