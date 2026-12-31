"""Forte de bandidos (docs/concept/ref_raw/estr_forte_bandidos_1.webp).
Frente em z = 0; +x é a esquerda da imagem. Paliçada, portão, cantos: y = 0..3 enterrados (dy = -4), y = 4 é o chão.
Rodar: /usr/bin/python3 art/vilas/forte.py
"""
import random, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from estr_comum import *

P = "forte_"
G = 4  # camada do chão nas peças enterradas
CHAO = {"coarse_dirt": 5, "dirt": 2, "packed_mud": 2, "podzol": 1, "cobblestone": 1}
PEDRA = {"cobblestone": 6, "mossy_cobblestone": 2, "andesite": 2, "stone": 1, "tuff": 1}
TABUA = {"spruce_planks": 4, "oak_planks": 1, "dark_oak_planks": 2}


def chao(b, r, x0, z0, x1, z1, y=0):
    for x in range(x0, x1 + 1):
        for z in range(z0, z1 + 1):
            if b.get(x, y, z) is None:
                put(b, r, x, y, z, CHAO)


def barril(b, x, y, z, f=1):
    b.set(x, y, z, "barrel", facing_direction=f, open_bit=False)


# ------------------------------------------------------------------ paliçada
def ponta(b, x, y, z, alto):
    b.stair(x, y, z, "dark_oak_stairs", alto)


def tocha(b, x, y, z):
    b.set(x, y, z, "torch", torch_facing_direction="top")


def parede(name, seed, L, alturas=(5, 6, 5, 4)):
    """z = 0 fora (arrimo e esporões de pedra), z = 1 toras, z = 2 dentro (escoras)"""
    r = random.Random(seed)
    b = nova(P + name, L, G + 10, 3)
    for x in range(L):
        for y in range(0, G + 1):
            for z in range(3):
                put(b, r, x, y, z, PEDRA if (z != 1 and y < G) or z == 0 else CHAO)
        grande = x % 4 == 1 and x < L - 1
        alta = x % 2 == 0
        h = r.choice(alturas) + (1 if alta else -1)
        h = max(4, h)
        kind = "oak_log" if r.random() < .5 else "spruce_log"
        for y in range(G, G + h + 1):
            tora(b, x, y, 1, kind)
        if alta:  # estaca: toco escuro e agulha de cerca
            tora(b, x, G + h + 1, 1, "stripped_dark_oak_log")
            b.set(x, G + h + 2, 1, "dark_oak_fence")
        else:     # cunha baixa entre duas estacas
            ponta(b, x, G + h + 1, 1, "e" if x % 4 == 1 else "w")
        if grande:  # esporão saliente em bisel
            for y in range(G, G + max(3, h - 1) + 1):
                tora(b, x, y, 0, "spruce_log")
            ponta(b, x, G + max(3, h - 1) + 1, 0, "s")
    # remendos de pedra irregulares por fora
    x = r.randint(0, 2)
    while x < L:
        larg, alt = r.randint(2, 3), r.randint(1, 3)
        for i in range(larg):
            if x + i >= L:
                break
            a = max(1, alt - (i != 1))
            for y in range(G + 1, G + 1 + a):
                if b.get(x + i, y, 0) is None:
                    put(b, r, x + i, y, 0, PEDRA)
            if b.get(x + i, G + 1 + a, 0) is None and r.random() < .5:
                b.stair(x + i, G + 1 + a, 0, r.choice(["stone_stairs", "mossy_cobblestone_stairs"]), "s")
        x += larg + r.randint(1, 3)
    for i, x in enumerate(range(2, L - 1, 5)):  # escoras por dentro, uma sim uma não com tocha
        tora(b, x, G + 1, 2, "stripped_spruce_log")
        if i % 2 == 0:
            b.set(x, G + 2, 2, "spruce_fence")
            tocha(b, x, G + 3, 2)
        else:
            b.stair(x, G + 2, 2, "spruce_stairs", "n")
    ar(b, 0, G + 1, 0, L - 1, G + 3, 0)
    return finalizar(b)


def canto(name, seed):
    r = random.Random(seed)
    b = nova(P + name, 3, G + 13, 3)
    for x in range(3):
        for z in range(3):
            for y in range(0, G + 1):
                put(b, r, x, y, z, PEDRA)
            quina = x != 1 and z != 1
            h = 9 if (x, z) == (1, 1) else (4 if quina else 6)
            for y in range(G + 1, G + h + 1):
                if quina and y <= G + 2:
                    put(b, r, x, y, z, PEDRA)
                else:
                    tora(b, x, y, z, "oak_log" if (x + z) % 2 else "spruce_log")
            if (x, z) == (1, 1):
                tora(b, x, G + h + 1, z, "stripped_dark_oak_log")
                b.set(x, G + h + 2, z, "dark_oak_fence")
                b.set(x, G + h + 3, z, "dark_oak_fence")
            else:
                ponta(b, x, G + h + 1, z, "e" if x == 0 else "w" if x == 2 else "s" if z == 0 else "n")
    return finalizar(b)


def portao():
    r = random.Random(41)
    b = nova(P + "portao", 11, G + 12, 3)
    for x in range(11):
        for y in range(0, G + 1):
            for z in range(3):
                put(b, r, x, y, z, PEDRA if y < G or x in (0, 1, 2, 8, 9, 10) else CHAO)
    for x, h in ((0, 6), (1, 8), (9, 7), (10, 5)):  # pilares de tora
        for z in (0, 1):
            if x in (0, 10) and z == 0:
                for y in range(G + 1, G + 3):
                    put(b, r, x, y, z, PEDRA)
                b.stair(x, G + 3, z, "stone_stairs", "s")
                continue
            for y in range(G + 1, G + h + 1):
                tora(b, x, y, z, "oak_log")
            tora(b, x, G + h + 1, z, "stripped_dark_oak_log")
            if z == 1:
                b.set(x, G + h + 2, z, "dark_oak_fence")
                b.set(x, G + h + 3, z, "dark_oak_fence")
            else:
                ponta(b, x, G + h + 2, z, "s")
    for x in (2, 8):  # ombreiras de pedra remendada
        for y in range(G + 1, G + 6):
            put(b, r, x, y, 1, PEDRA if y < G + 4 else {"spruce_planks": 1})
            if y < G + 3:
                put(b, r, x, y, 0, PEDRA)
        b.stair(x, G + 3, 0, "mossy_cobblestone_stairs", "s")
    for x in range(2, 9):
        tora(b, x, G + 5, 1, "spruce_log", "x")
        tora(b, x, G + 5, 0, "stripped_spruce_log", "x") if 2 < x < 8 else None
        put(b, r, x, G + 6, 1, TABUA)
        put(b, r, x, G + 7, 1, TABUA) if 2 < x < 8 and x != 6 else b.slab(x, G + 7, 1, "spruce_slab")
        if x % 2 == 0:
            ponta(b, x, G + 8, 1, "e" if x % 4 == 0 else "w") if b.get(x, G + 7, 1).endswith("planks") else None
    for x in range(3, 8):  # grade meio erguida
        b.set(x, G + 4, 1, "iron_bars")
    for x in (3, 7):
        b.set(x, G + 3, 1, "iron_bars")
    for x, d in ((3, 0), (7, 1)):  # folhas abertas do portão velho
        for y in (G + 1, G + 2):
            alcapao(b, x, y, 2, "spruce", d)
    for x in range(2, 9):  # passadiço sobre o portão
        for z in (0, 2):
            b.slab(x, G + 6, z, "dark_oak_slab" if x % 3 else "spruce_slab", top=True)
        b.set(x, G + 7, 0, "spruce_fence") if x % 2 == 0 else None
    for x in (3, 7):
        b.set(x, G + 2, 1, "spruce_fence")
        b.set(x, G + 1, 1, "spruce_fence")
    lanterna(b, 4, G + 4, 0, True); lanterna(b, 6, G + 4, 0, True)
    for x in (4, 6):
        tocha(b, x, G + 8, 0)
    ar(b, 4, G + 1, 0, 6, G + 4, 2)
    ar(b, 4, G + 1, 0, 6, G + 2, 1)
    return finalizar(b)


# ------------------------------------------------------------------ torres de vigia
def torre_alta():
    """esquerda do concept: pernas abertas, convés alto, segundo telhadinho"""
    r = random.Random(51)
    b = nova(P + "torre_vigia1", 9, 23, 9)
    D = 11
    chao(b, r, 2, 2, 6, 6)
    for x, z in ((2, 2), (6, 2), (2, 6), (6, 6)):
        for y in range(1, D):
            tora(b, x, y, z, "oak_log")
        dx, dz = (-1 if x == 2 else 1), (-1 if z == 2 else 1)
        for y in (1, 2):
            tora(b, x + dx, y, z, "spruce_log")
        b.stair(x + dx, 3, z, "spruce_stairs", "e" if dx < 0 else "w")
    for y in (4, 8):
        for i in (3, 4, 5):
            tora(b, i, y, 6, "stripped_spruce_log", "x")
            tora(b, 2, y, i, "stripped_spruce_log", "z")
            tora(b, 6, y, i, "stripped_spruce_log", "z")
    for y in (2, 6, 10):
        for x in (3, 5):
            b.set(x, y, 6, "spruce_fence")
    for y in range(1, D + 1):
        tora(b, 4, y, 4, "spruce_log")
    for x in range(1, 8):
        for z in range(1, 8):
            if (x, z) != (4, 4):
                put(b, r, x, D, z, TABUA)
    escada_mao(b, 4, 1, D, 3, "north")
    for x in range(1, 8):
        for z in range(1, 8):
            if x in (1, 7) or z in (1, 7):
                canto_ = x in (1, 7) and z in (1, 7)
                if canto_:
                    for y in range(D + 1, D + 3):
                        b.set(x, y, z, "spruce_fence")
                else:
                    b.set(x, D + 1, z, "spruce_fence")
    for x in range(2, 7):  # saia sob o convés
        for z, h in ((1, "s"), (7, "n")):
            b.stair(x, D - 1, z, "dark_oak_stairs", h, top=True)
    for x, z in ((2, 2), (6, 2), (2, 6), (6, 6)):  # postes finos até o telhado, deixando o convés aberto
        for y in range(D + 1, D + 5):
            tora(b, x, y, z, "stripped_spruce_log")
    for x in (1, 7):
        for z in (1, 7):
            tocha(b, x, D + 3, z)
    for i in range(2, 7):
        for x, z, ax in ((i, 2, "x"), (i, 6, "x"), (2, i, "z"), (6, i, "z")):
            tora(b, x, D + 4, z, "stripped_oak_log", ax)
    telhado_piramide(b, r, 4, 4, 3, D + 5, "dark_oak", "spruce")
    b.set(4, D + 9, 4, "spruce_fence")
    lanterna(b, 3, D + 3, 2, True); lanterna(b, 5, D + 3, 2, True)
    marco(b, "guard", 3, D + 1, 3)
    return finalizar(b)


def telhado_piramide(b, r, cx, cz, hw, y, escura, clara):
    """anéis de escada; cada anel apoia num bloco sob o anel de cima"""
    for k in range(hw):
        q = hw - k
        for x in range(cx - q, cx + q + 1):
            for z in range(cz - q, cz + q + 1):
                ex, ez = abs(x - cx) == q, abs(z - cz) == q
                if ex or ez:
                    if ex and ez:
                        b.slab(x, y + k, z, escura + "_slab")
                    else:
                        alto = ("s" if z < cz else "n") if ez else ("e" if x < cx else "w")
                        b.stair(x, y + k, z, (escura if k == 0 else clara) + "_stairs", alto)
                elif max(abs(x - cx), abs(z - cz)) == q - 1:
                    b.set(x, y + k, z, clara + "_planks")
        if k == 0:
            for x in (cx - q, cx + q):  # quinas presas
                for z in (cz - q, cz + q):
                    b.set(x, y, z, escura + "_planks")
    b.set(cx, y + hw - 1, cz, clara + "_planks")
    b.slab(cx, y + hw, cz, escura + "_slab")


def torre_fundo():
    """do fundo: base de pedra remendada, corpo de madeira, convés com telhado largo; baú no alto"""
    r = random.Random(52)
    b = nova(P + "torre_vigia2", 9, 20, 9)
    D = 10
    chao(b, r, 1, 1, 7, 7)
    for x in range(2, 7):
        for z in range(2, 7):
            if x in (2, 6) or z in (2, 6):
                for y in range(1, D):
                    if (x in (2, 6)) and (z in (2, 6)):
                        tora(b, x, y, z, "spruce_log")
                    elif y <= 3 or (y == 4 and r.random() < .4):
                        put(b, r, x, y, z, PEDRA)
                    elif z == 6 or y >= 7 or (x, z) in ((3, 2), (5, 2)):
                        put(b, r, x, y, z, TABUA)
                    elif y == 6:
                        tora(b, x, y, z, "stripped_spruce_log", "x" if z == 2 else "z")
                    elif x == 4 or z == 4:
                        b.set(x, y, z, "spruce_fence")
    for x, z, h in ((1, 2, "e"), (7, 2, "w"), (1, 6, "e"), (7, 6, "w")):
        tora(b, x, 1, z, "spruce_log")
        b.stair(x, 2, z, "stone_stairs", h)
    for y in (1, 2):
        b.set(4, y, 2, "air")
    b.stair(3, 3, 1, "spruce_stairs", "s", top=True); b.slab(4, 3, 1, "spruce_slab", top=True); b.stair(5, 3, 1, "spruce_stairs", "s", top=True)
    for x in range(1, 8):
        for z in range(1, 8):
            put(b, r, x, D, z, TABUA)
    escada_mao(b, 4, 1, D, 5, "north")
    for x in range(1, 8):
        for z in range(1, 8):
            if x in (1, 7) or z in (1, 7):
                b.set(x, D + 1, z, "spruce_fence")
    for x in (1, 7):
        for z in (1, 7):
            tocha(b, x, D + 2, z)
    for x in (2, 3, 5, 6):
        b.stair(x, D - 1, 1, "spruce_stairs", "s", top=True)
    for x, z in ((2, 2), (6, 2), (2, 6), (6, 6)):
        for y in range(D + 1, D + 4):
            tora(b, x, y, z, "oak_log")
    for i in range(2, 7):
        for x, z, ax in ((i, 2, "x"), (i, 6, "x"), (2, i, "z"), (6, i, "z")):
            tora(b, x, D + 4, z, "stripped_spruce_log", ax)
    telhado_piramide(b, r, 4, 4, 3, D + 5, "dark_oak", "spruce")
    b.set(4, D + 9, 4, "spruce_fence")
    bau(b, 2, D + 1, 5, "north")
    barril(b, 6, D + 1, 6); barril(b, 6, D + 1, 5)
    lanterna(b, 6, D + 2, 6)
    marco(b, "guard", 5, D + 1, 3)
    ar(b, 3, 1, 3, 5, 3, 4)
    return finalizar(b)


# ------------------------------------------------------------------ pátio
def jaulas():
    """duas jaulas de grade com cantos de tora e tampa de madeira em moldura"""
    r = random.Random(61)
    b = nova(P + "jaulas", 11, 6, 6)
    chao(b, r, 0, 0, 10, 5)
    for x0 in (0, 6):
        for x in range(x0, x0 + 5):
            for z in range(1, 6):
                put(b, r, x, 0, z, {"spruce_planks": 2, "cobblestone": 1})
                ex, ez = x in (x0, x0 + 4), z in (1, 5)
                if ex and ez:
                    for y in (1, 2, 3, 4):
                        tora(b, x, y, z, "spruce_log")
                    b.slab(x, 5, z, "dark_oak_slab")
                elif ex or ez:
                    for y in (1, 2, 3):
                        b.set(x, y, z, "iron_bars")
                    tora(b, x, 4, z, "stripped_spruce_log", "x" if ez else "z")
                else:
                    b.slab(x, 4, z, "spruce_slab", top=True) if (x + z) % 3 else b.set(x, 4, z, "iron_bars")
        ar(b, x0 + 1, 1, 2, x0 + 3, 3, 4)
        b.set(x0 + 1, 1, 4, "brown_carpet"); b.set(x0 + 2, 1, 4, "brown_carpet")
    for y in (1, 2):  # uma porta arrombada
        b.set(8, y, 1, "air")
    alcapao(b, 8, 1, 0, "spruce", 2); alcapao(b, 8, 2, 0, "spruce", 2)
    return finalizar(b)


def tenda_capitao():
    r = random.Random(71)
    b = nova(P + "tenda_capitao", 11, 20, 11)
    chao(b, r, 0, 0, 10, 10)
    pano = ({"red_wool": 5, "red_nether_brick": 1, "red_terracotta": 1}, {"mangrove_planks": 4, "red_wool": 1, "brown_wool": 1})
    # paredes baixas
    for x in range(1, 10):
        for z in range(1, 10):
            if x in (1, 9) or z in (1, 9):
                for y in (1, 2):
                    put(b, r, x, y, z, pano[1] if y == 1 else pano[0])
    for x, z in ((1, 1), (9, 1), (1, 9), (9, 9), (3, 1), (7, 1)):
        for y in (1, 2):
            tora(b, x, y, z, "stripped_dark_oak_log")
    # cone de pano alto: (meia largura, altura da fiada); as fiadas de cima são em dobro para afinar
    fiadas = [(5, 3), (4, 4), (4, 5), (3, 6), (3, 7), (2, 8), (2, 9), (1, 10), (1, 11)]
    for i, (q, y) in enumerate(fiadas):
        dobro = i + 1 < len(fiadas) and fiadas[i + 1][0] == q  # fiada de baixo do par: bloco cheio
        for x in range(5 - q, 5 + q + 1):
            for z in range(5 - q, 5 + q + 1):
                ex, ez = abs(x - 5) == q, abs(z - 5) == q
                if ex or ez:
                    if ex and ez:
                        b.set(x, y, z, "dark_oak_planks")
                    elif dobro:
                        put(b, r, x, y, z, {"red_wool": 4, "red_terracotta": 1})
                    else:
                        alto = ("s" if z < 5 else "n") if ez else ("e" if x < 5 else "w")
                        b.stair(x, y, z, "mangrove_stairs", alto)
                elif max(abs(x - 5), abs(z - 5)) == q - 1:
                    put(b, r, x, y, z, pano[0])
    b.set(5, 11, 5, "red_wool"); b.set(5, 12, 5, "red_wool")
    # remendos: manchas de 2 ou 3 blocos em cada face
    for c, y, q, m in ((-2, 4, 4, "brown_wool"), (-1, 4, 4, "brown_wool"), (-2, 5, 4, "brown_wool"), (2, 6, 3, "spruce_planks"),
                       (1, 6, 3, "spruce_planks"), (0, 8, 2, "black_wool"), (1, 8, 2, "brown_wool"), (3, 3, 5, "brown_wool"), (-3, 3, 5, "spruce_planks"),
                       (2, 4, 4, "packed_mud"), (2, 5, 4, "packed_mud"), (-1, 7, 3, "brown_terracotta"), (-2, 7, 3, "brown_terracotta")):
        for x, z in ((5 + c, 5 - q), (5 - c, 5 + q), (5 - q, 5 - c), (5 + q, 5 + c)):
            b.set(x, y, z, m)
    for x, z in ((0, 0), (10, 0), (0, 10), (10, 10)):
        b.set(x, 1, z, "spruce_fence")
        b.slab(x, 3, z, "mangrove_slab") if False else None
    # boca larga
    for x in range(4, 7):
        for y in (1, 2, 3):
            b.set(x, y, 1, "air")
    for x, h in ((3, "w"), (7, "e")):
        b.stair(x, 3, 0, "mangrove_stairs", h, top=True)
    for x in (4, 5, 6):
        b.slab(x, 4, 0, "mangrove_slab")
    for x in (2, 8):  # tochas na boca
        b.set(x, 1, 0, "spruce_fence")
        tocha(b, x, 2, 0)
    # mastro e bandeira rasgada
    for y in range(13, 19):
        tora(b, 5, y, 5, "stripped_dark_oak_log")
    for x, y in ((6, 18), (7, 18), (8, 18), (6, 17), (7, 17), (8, 17), (6, 16), (7, 16), (6, 15), (8, 16), (4, 18)):
        b.set(x, y, 5, "red_wool")
    alcapao(b, 8, 15, 5, "mangrove", 2); alcapao(b, 6, 14, 5, "mangrove", 2)
    b.set(5, 19, 5, "dark_oak_fence")
    # interior
    for x in (4, 5, 6):
        for z in (3, 4, 5, 6):
            b.set(x, 1, z, "red_carpet")
    b.stair(5, 1, 8, "dark_oak_stairs", "s")
    bau(b, 3, 1, 8, "north")
    barril(b, 7, 1, 8); barril(b, 8, 1, 8); barril(b, 8, 2, 8)
    b.set(2, 1, 8, "hay_block", pillar_axis="x")
    lanterna(b, 2, 1, 2); lanterna(b, 8, 1, 2)
    ar(b, 2, 1, 1, 8, 2, 8)
    ar(b, 3, 3, 3, 7, 4, 7)
    return finalizar(b)


def braseiro():
    r = random.Random(81)
    b = nova(P + "braseiro", 1, 4, 1)
    put(b, r, 0, 0, 0, CHAO)
    barril(b, 0, 1, 0)
    fogueira(b, 0, 2, 0)
    return b


def luz_do_patio():
    """a claridade que os braseiros do miolo davam, sem nada no caminho de quem luta"""
    b = nova(P + "luz_patio", 1, 4, 1)
    b.set(0, 2, 0, "light_block_15")
    b.soltos.add((0, 2, 0))  # luz invisível: não tem em que se apoiar
    return b


def suprimentos():
    r = random.Random(83)
    b = nova(P + "suprimentos", 6, 5, 5)
    chao(b, r, 0, 0, 5, 4)
    for x, y, z, f in ((0, 1, 3, 1), (0, 1, 4, 1), (0, 2, 4, 1), (1, 1, 4, 3), (4, 1, 4, 1), (5, 1, 3, 2)):
        barril(b, x, y, z, f)
    b.set(2, 1, 4, "hay_block", pillar_axis="x"); b.set(3, 1, 4, "hay_block", pillar_axis="x"); b.set(3, 2, 4, "hay_block", pillar_axis="z")
    bau(b, 2, 1, 3, "north")
    for x, z in ((5, 0), (0, 0)):
        for y in (1, 2):
            b.set(x, y, z, "spruce_fence")
    lanterna(b, 0, 3, 0)
    return finalizar(b)


def pouso():
    """canto de um bandido: fogo, pano e tralha"""
    r = random.Random(85)
    b = nova(P + "pouso", 5, 4, 5)
    chao(b, r, 0, 0, 4, 4)
    fogueira(b, 2, 1, 2)
    tora(b, 0, 1, 1, "spruce_log", "z"); tora(b, 0, 1, 2, "spruce_log", "z")
    b.set(4, 1, 1, "brown_carpet"); b.set(4, 1, 2, "brown_carpet"); b.set(4, 1, 3, "brown_wool")
    b.set(1, 1, 4, "composter", composter_fill_level=0); barril(b, 2, 1, 4, 3)
    return finalizar(b)


def arvore_seca(name, seed, h):
    r = random.Random(seed)
    b = nova(P + name, 5, h + 2, 3)
    put(b, r, 2, 0, 1, CHAO)
    for y in range(1, h + 1):
        tora(b, 2, y, 1, "dark_oak_log")
    for s, y in ((-1, h - 3), (1, h - 2)):
        for i in (1, 2):
            tora(b, 2 + s * i, y, 1, "dark_oak_log", "x")
        b.set(2 + s * 2, y + 1, 1, "dark_oak_fence"); b.set(2 + s * 2, y + 2, 1, "dark_oak_fence")
    b.set(2, h + 1, 1, "dark_oak_fence")
    b.set(2, 2, 0, "dark_oak_fence")
    return finalizar(b)


TUDO = [lambda: parede("parede_a", 101, 10), lambda: parede("parede_b", 102, 11, (5, 5, 6, 4)), lambda: parede("parede_c", 103, 10, (6, 5, 4, 5)),
        lambda: parede("parede_d", 104, 14, (4, 5, 4, 5)), lambda: parede("parede_e", 105, 6, (4, 5)),
        lambda: canto("canto1", 111), lambda: canto("canto2", 112), portao, torre_alta, torre_fundo, jaulas, tenda_capitao,
        braseiro, luz_do_patio, suprimentos, pouso, lambda: arvore_seca("arvore_seca1", 121, 8), lambda: arvore_seca("arvore_seca2", 122, 6)]


# ------------------------------------------------------------------ layout (paliçada em |x|,|z| = 17)
def layout():
    q = lambda i, dx, dz, f=0, dy=0: {"id": P + i, "dx": dx, "dz": dz, "facing": f, **({"dy": dy} if dy else {})}
    muro = []
    # frente: direita da imagem (-x) | portão | esquerda
    muro += [q("parede_d", -8, -17, 0, -G), q("portao", 4, -17, 0, -G), q("parede_e", 13, -17, 0, -G)]
    # fundo e laterais: 10 + 11 + 10 = 31 (-15..15)
    for a, c, e in (("parede_a", "parede_b", "parede_c"),):
        muro += [q(a, -10, 17, 2, -G), q(c, 0, 17, 2, -G), q(e, 11, 17, 2, -G)]
        muro += [q(e, 17, -10, 3, -G), q(c, 17, 0, 3, -G), q(a, 17, 11, 3, -G)]
        muro += [q(a, -17, -10, 1, -G), q(c, -17, 0, 1, -G), q(e, -17, 11, 1, -G)]
    muro += [q("canto1", -17, -17, 0, -G), q("canto2", 17, -17, 0, -G), q("canto2", -17, 17, 0, -G), q("canto1", 17, 17, 0, -G)]
    return {
        "footprint": 26,
        "landmark": P + "tenda_capitao",
        "buildings": [q("tenda_capitao", -9, 8), q("torre_vigia1", 11, 4), q("torre_vigia2", 1, 11), q("jaulas", 8, -5)],
        # o miolo do pátio fica limpo para a luta do Capitão: sem braseiro nem fogo de bandido no meio
        "props": muro + [q("suprimentos", 12, -12, 3), q("pouso", 12, 12), q("braseiro", -3, -20), q("braseiro", 11, -20),
                         q("braseiro", 9, -15), q("braseiro", 14, -8), q("braseiro", -15, 15),
                         q("braseiro", 15, -2), q("braseiro", 15, 15), q("braseiro", 5, -13), q("braseiro", -2, 15)]
        + [q("luz_patio", x, z) for x, z in ((-1, -15), (-15, 1), (-12, 1), (-6, 1), (-15, -13), (0, -6), (3, 2))],
        "ground": [{"block": "minecraft:coarse_dirt", "weight": 34}, {"block": "minecraft:grass_block", "weight": 26},
                   {"block": "minecraft:dirt", "weight": 16}, {"block": "minecraft:podzol", "weight": 12},
                   {"block": "minecraft:cobblestone", "weight": 6}, {"block": "minecraft:packed_mud", "weight": 6}],
        "paths": [{"from": [3, -24], "to": [3, -9], "block": "minecraft:coarse_dirt"},
                  {"from": [-7, -8], "to": [3, -9], "block": "minecraft:packed_mud"},
                  {"from": [2, -9], "to": [2, 5], "block": "minecraft:packed_mud"}],
        "notes": "Forte de bandidos; gerado por art/vilas/forte.py",
    }


def mata():
    q = lambda i, dx, dz, f=0: {"id": P + i, "dx": dx, "dz": dz, "facing": f}
    return {"footprint": 26, "props": [q("arvore_seca1", 22, 3, 1), q("arvore_seca2", 21, -10), q("arvore_seca1", -22, 6),
                                       q("arvore_seca2", -21, -9, 1), q("arvore_seca2", 7, 22)]}


GUARDAS = [(1, -14), (7, -10), (-12, -2), (10, -1)]  # no chão; mais 1 em cada vigia
CHEFE = (-8, -6)
ENTRADA = (3, -23)


def checar_forte(v, marcos):
    erros = []
    boss = [m for m in marcos if m[0] == "boss"][0]
    for x in range(-14, -1):  # arena 13x13
        for z in range(-12, 1):
            for y in (1, 2, 3):
                if v.get((x, y, z), (AIR,))[0] != AIR:
                    erros.append(f"arena ocupada {(x, y, z)} {v[x, y, z][0]}")
    # paliçada fechada: do chefe, sem passar pela boca do portão, não se sai do forte
    chao_ = dict(v)
    for x in range(-26, 27):
        for z in range(-26, 27):
            chao_.setdefault((x, 0, z), ("minecraft:grass_block", ()))
    boca = {(x, z) for x in range(2, 7) for z in (-19, -18, -17, -16)}
    fora = [p for p in andar(chao_, (boss[1], 1, boss[3]), boca) if max(abs(p[0]), abs(p[2])) > 19]
    if fora:
        erros.append(f"paliçada aberta, ex.: {sorted(fora, key=lambda p: max(abs(p[0]), abs(p[2])))[:4]}")
    # e sem vão visível: toda coluna do anel tem bloco em y=1..3 (menos o portão)
    for i in range(-17, 18):
        for x, z in ((i, -17), (i, 17), (-17, i), (17, i)):
            if (x, z) not in boca and any(v.get((x, y, z), (AIR,))[0] == AIR for y in (1, 2, 3)):
                erros.append(f"fresta {(x, z)}")
    for e in erros[:10]:
        print("ERRO forte", e)
    return len(erros)


if __name__ == "__main__":
    mod = sys.modules[__name__]
    pecas, erros = salvar_pecas(mod)
    gravar_layout("forte", layout(), mata())
    L, M, B = carregar("forte", [mod])
    v, marcos, sobre, dono, soltos = montar(L, M, B)
    marcos += [("guard", x, 1, z) for x, z in GUARDAS] + [("boss", CHEFE[0], 1, CHEFE[1]), ("entrance", ENTRADA[0], 1, ENTRADA[1])]
    j = gravar_marcos("forte", marcos)
    e, alc = checar_sitio("forte", v, marcos, sobre, soltos, L["footprint"])
    e += checar_forte(v, marcos)
    print("marcos:", len(j["chests"]), "baús,", len(j["guards"]), "guardas;", "erros:", erros + e)
    vistas = [previa(L, M, v, -30, 30, 12), previa(L, M, v, 35, 32, 9), previa(L, M, v, 180, 35, 9), previa(L, M, v, 0, 65, 9)]
    folha("forte", ROOT / "docs/concept/ref_raw/estr_forte_bandidos_1.webp", vistas, pecas, 10)
