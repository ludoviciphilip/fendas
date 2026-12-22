"""Mina do Deserto (docs/concept/ref_raw/estr_mina_deserto_1.webp): portal alto de arenito com relevos no fundo de
uma escavação em terraços, pontes de madeira com trilhos sobre o fosso raso, guindaste, andaimes e colunas.
Rodar: /usr/bin/python3 art/vilas/mina_deserto.py
"""
import math, random, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from masmorra_comum import *

ROCHA = {"sandstone": 7, "smooth_sandstone": 1, "cut_sandstone": 1}
BANDA = {"cut_sandstone": 4, "sandstone": 1, "smooth_sandstone": 1}
RELEVO = {"packed_mud": 6, "granite": 1, "brown_terracotta": 2}
FUNDO = {"brown_terracotta": 5, "packed_mud": 2}
CLARO = {"cut_sandstone": 6, "sandstone": 1, "smooth_sandstone": 1}
N_S, L_O = 0, 1


def rocha(r, y):
    """estratos: uma faixa cortada a cada quatro camadas"""
    return pick(r, {"red_sandstone": 1, "cut_sandstone": 2} if y % 7 == 3 else BANDA if y % 4 == 1 else ROCHA)


def trilho(b, x, y, z, d):
    b.set(x, y, z, "rail", rail_direction=d)


def terraco(b, r, x, z, h, y0):
    """coluna de rocha de altura h a partir de y0"""
    for y in range(y0, y0 + h):
        put(b, x, y, z, rocha(r, y))


def pilar(b, r, x, z, y0, h, quebrado=False):
    caixa(b, r, x - 1, y0, z - 1, x + 1, y0, z + 1, CLARO)
    for y in range(y0 + 1, y0 + h):
        b.set(x, y, z, "chiseled_sandstone" if y in (y0 + 2, y0 + h - 2) else pick(r, {"cut_sandstone": 3, "sandstone": 1}))
    if not quebrado:
        for dx in (-1, 0, 1):
            for dz in (-1, 0, 1):
                if dx or dz:
                    b.stair(x + dx, y0 + h - 1, z + dz, "sandstone_stairs", "e" if dx < 0 else "w" if dx > 0 else "s" if dz < 0 else "n", top=True)
        b.set(x, y0 + h - 1, z, "chiseled_sandstone")
        caixa(b, r, x - 1, y0 + h, z - 1, x + 1, y0 + h, z + 1, CLARO)


def andaime(b, x0, z0, x1, z1, y0, alturas):
    """torre de cercas com plataformas de alçapão/tábua em cada altura"""
    for x in (x0, x1):
        for z in (z0, z1):
            for y in range(y0, y0 + max(alturas) + 2):
                put(b, x, y, z, "dark_oak_fence")
    for h in alturas:
        for x in range(x0, x1 + 1):
            for z in range(z0, z1 + 1):
                if not (x in (x0, x1) and z in (z0, z1)):
                    borda = x in (x0, x1) or z in (z0, z1)
                    b.set(x, y0 + h, z, "spruce_planks" if borda else "dark_oak_planks")


def portal_monumental(b, r, cx, zp):
    top = G + 23
    # corpo: fundo do portal, dois pilonos salientes e verga
    for dx in range(-8, 9):
        a = abs(dx)
        for y in range(G + 1, top + 1):
            b.set(cx + dx, y, zp, pick(r, FUNDO if a < 5 else RELEVO))
            b.set(cx + dx, y, zp + 1, rocha(r, y))
    for s in (-1, 1):
        for y in range(G + 1, top + 1):
            for dx in (5, 6, 7):
                m = pick(r, CLARO) if y % 5 == 0 else "polished_granite" if dx == 6 and y % 5 == 4 else pick(r, RELEVO)
                b.set(cx + s * dx, y, zp - 1, m)
            b.set(cx + s * 3, y if y <= G + 14 else G + 14, zp - 1, pick(r, {"polished_granite": 3, "cut_sandstone": 1} if y % 3 == 0 else RELEVO))  # umbral
        for y in (G + 3, G + 9, G + 16):                       # nichos com estátua entalhada
            b.set(cx + s * 6, y, zp - 1, "black_concrete" if y == G + 16 else "brown_terracotta")
            b.set(cx + s * 6, y + 1, zp - 1, "chiseled_red_sandstone")
            b.set(cx + s * 6, y + 2, zp - 1, "chiseled_sandstone")
            b.stair(cx + s * 6, y + 3, zp - 2, "sandstone_stairs", "s", top=True)
            b.stair(cx + s * 6, y - 1, zp - 2, "red_sandstone_stairs", "s")
        # colunas salientes nas quinas, com aneis
        for y in range(G + 1, top):
            for dx in (5, 8):
                anel = (y - G) % 5 == 0
                put(b, cx + s * dx, y, zp - 2, "chiseled_sandstone" if anel else pick(r, CLARO if dx == 8 else {"polished_granite": 1}))
        for dx in (5, 6, 7, 8):
            b.set(cx + s * dx, G + 1, zp - 3, pick(r, CLARO))
            b.stair(cx + s * dx, G + 2, zp - 3, "sandstone_stairs", "s")
    for dx in range(-8, 9):                                    # cornijas em dois níveis
        for y in (G + 15, G + 21):
            b.stair(cx + dx, y, zp - 2 if abs(dx) >= 5 else zp - 1, "sandstone_stairs", "s", top=True)
            put(b, cx + dx, y, zp - 1, pick(r, CLARO))
            b.slab(cx + dx, y + 1, zp - 2 if abs(dx) >= 5 else zp - 1, "cut_sandstone_slab")
        for y in range(G + 16, G + 21):                        # friso com glifos
            b.set(cx + dx, y, zp - 1, "chiseled_sandstone" if y == G + 19 and dx % 2 == 0 else "polished_granite" if y == G + 17 and dx % 4 in (1, 2) else pick(r, RELEVO))
        b.set(cx + dx, top + 1, zp, pick(r, CLARO))
        if abs(dx) in (0, 3, 4, 7, 8):
            b.set(cx + dx, top + 2, zp, pick(r, RELEVO))
            b.set(cx + dx, top + 1, zp - 1, pick(r, CLARO))
    # arco da porta afunilado
    for dx, y in ((-2, 12), (2, 12), (-2, 11), (2, 11), (-1, 12), (1, 12), (0, 13)):
        b.set(cx + dx, G + y, zp - 1, "polished_granite")
    for s in (-1, 1):
        b.stair(cx + s * 2, G + 10, zp - 1, "red_sandstone_stairs", "e" if s > 0 else "w", top=True)


def mina():
    r = random.Random(61)
    b = Build("mina_deserto_escavacao", 31, 32, 31)
    cx, cz = 15, 15
    zp = cz - 8
    piso = G - 4  # fundo do fosso (4 blocos abaixo do chão)
    for x in range(31):
        for z in range(31):
            b.set(x, G, z, pick(r, {"sandstone": 5, "smooth_sandstone": 3, "cut_sandstone": 1}))
    # fosso raso na frente do portal, com bordas em degraus
    for x in range(3, 28):
        for z in range(1, zp):
            caixa(b, r, x, 0, z, x, piso, z, ROCHA)
            borda = min(x - 3, 27 - x) + (z > 1)
            fundo = G - min(3, borda + 1) if (x + z) % 7 else piso
            fundo = max(piso, min(G - 1, fundo))
            for y in range(piso + 1, fundo + 1):
                b.set(x, y, z, pick(r, FUNDO))
            b.set(x, fundo, z, pick(r, FUNDO if fundo < G - 1 else RELEVO))
            limpa(b, x, fundo + 1, z, x, G, z)
    for x in range(2, 29):           # paredes do fosso
        for z in (0, zp):
            for y in range(0, G):
                b.set(x, y, z, pick(r, FUNDO if y < G - 1 else RELEVO))
    for x in (2, 28):
        for z in range(0, zp + 1):
            for y in range(0, G):
                b.set(x, y, z, rocha(r, y))
    # escada de volta no fundo do fosso (quem cair sai andando)
    for i in range(4):
        x, y = 7 - i, piso + 1 + i
        for yy in range(piso + 1, y):
            b.set(x, yy, 1, rocha(r, yy))
        b.stair(x, y, 1, "sandstone_stairs", "w")
        limpa(b, x, y + 1, 1, x, G, 1)
    # terraços da escavação em volta (atrás e dos lados do portal)
    for x in range(31):
        for z in range(zp, 31):
            dx = abs(x - cx)
            lado = max(0, dx - 10) * 1.5 if z > zp + 2 else max(0, dx - 12)
            atras = max(0, z - zp - 3) * .7
            h = int(min(11, max(lado, atras if dx > 3 else atras * .8)))
            if z == zp and dx > 8:
                h = max(0, h - 3)
            h = h // 3 * 3 + (1 if (x * 3 + z) % 11 == 0 else 0)
            if dx <= 8 and z <= zp + 1:
                continue
            if dx <= 4:
                h = max(h, 9 + min(4, (z - zp) // 3) + ((x + z) // 4) % 2 - (dx > 2))   # cobre a galeria em degraus
            terraco(b, r, x, z, h, G + 1)
    portal_monumental(b, r, cx, zp)
    # pontes: passarela central de tábuas até a porta, com estacas até o fundo
    for x in range(cx - 2, cx + 3):
        for z in range(0, zp):
            b.set(x, G, z, "spruce_planks" if abs(x - cx) < 2 else "dark_oak_planks")
            if z:
                limpa(b, x, piso + 1, z, x, G - 1, z)
            else:
                caixa(b, r, x, 0, z, x, G - 1, z, ROCHA)
            if abs(x - cx) == 2 and z % 3 == 0:
                for y in range(piso + 1, G):
                    b.set(x, y, z, "dark_oak_log", pillar_axis="y")
    for x in (cx - 2, cx + 2):
        for z in (1, 5):
            b.set(x, G + 1, z, "dark_oak_fence")
        b.set(x, G + 2, 1, "lantern", hanging=False)
    # passarela lateral (esquerda da imagem = +x) e a outra com trilho
    for z, x0, x1 in ((3, cx + 3, 27), (3, 3, cx - 3)):
        for x in range(x0, x1 + 1):
            for zz in (z, z + 1):
                b.set(x, G, zz, "spruce_planks")
            trilho(b, x, G + 1, z, L_O)
            if x % 4 == 0:
                for y in range(piso + 1, G):
                    put(b, x, y, z, "dark_oak_fence")
                    put(b, x, y, z + 1, "dark_oak_fence")
    # guindaste: torre, mastro, lança subindo sobre o fosso, corrente e caçamba
    andaime(b, 23, 7, 27, 9, G + 1, (4, 9))
    for y in range(G + 11, G + 18):
        for x in (25, 26):
            b.set(x, y, 8, "dark_oak_log", pillar_axis="y")
    x, y, z = 25, G + 15, 8
    for i in range(7):
        z -= 1
        b.set(x, y, z, "dark_oak_planks")
        y += 1
        b.set(x, y, z, "dark_oak_planks")
        if i % 2:
            x -= 1
            b.set(x, y, z, "dark_oak_planks")
    for yy in range(G + 6, y):
        b.set(x, yy, z, "iron_chain", pillar_axis="y")
    b.set(x, G + 5, z, "barrel", facing_direction=1)
    for yy in range(G + 12, G + 16):
        b.set(28, yy, 8, "dark_oak_fence")
    for xx in (27, 28):
        b.set(xx, G + 16, 8, "dark_oak_fence")
    # andaimes de dois andares do outro lado
    andaime(b, 3, 7, 6, 9, G + 1, (3, 7))
    for y in range(G + 1, G + 9):
        b.set(7, y, 8, "ladder", facing_direction=5)
        b.set(6, y, 8, "spruce_log", pillar_axis="y")
    for p in ((4, G + 5, 7), (5, G + 9, 8)):
        b.set(*p, "barrel", facing_direction=1)
    # colunas meio enterradas
    pilar(b, r, 2, 15, G + 7, 9, True)
    pilar(b, r, 28, 17, G + 7, 10)
    # entulho no fosso e tochas
    for x, z in ((5, 4), (6, 5), (23, 2), (24, 2), (10, 5), (20, 2)):
        for y in range(piso + 1, piso + 3):
            if vazio(b, x, y, z) and cheio(b.get(x, y - 1, z)) and r.random() < .7:
                b.set(x, y, z, pick(r, {"sandstone": 2, "chiseled_sandstone": 1, "cut_sandstone": 1}))
    for x, z in ((8, 2), (22, 5), (5, 2), (25, 3)):
        if vazio(b, x, piso + 1, z) and cheio(b.get(x, piso, z)):
            b.set(x, piso + 1, z, "lantern", hanging=False)
    for x, z in ((9, 4), (21, 3)):                             # braseiros no fundo do fosso
        for y in range(piso + 1, G):
            limpa(b, x, y, z, x, y, z)
        b.set(x, piso, z, "brown_terracotta")
        b.set(x, piso + 1, z, "campfire", **{"minecraft:cardinal_direction": "south", "extinguished": False})
    # escadaria interna
    poco(b, r, ROCHA, {"cut_sandstone": 2, "smooth_sandstone": 2, "chiseled_sandstone": 1}, "smooth_sandstone_stairs")
    for z in (zp - 1, zp, zp + 1):
        limpa(b, cx - 2, G + 1, z, cx + 2, G + 9, z)
        limpa(b, cx - 1, G + 10, z, cx + 1, G + 12, z)
    for z in range(zp + 2, cz - 2):
        limpa(b, cx - 2, G + 1, z, cx + 2, G + 8, z)
        for s in (-1, 1):
            for y in range(G + 1, G + 9):
                b.set(cx + s * 3, y, z, pick(r, FUNDO))
    caixa(b, r, cx - 2, G + 1, cz - 2, cx + 2, G + 8, cz - 2, {"black_concrete": 1})
    for s in (-1, 1):
        for y, z in ((G + 2, zp + 2), (3, cz - 3), (3, cz)):
            b.set(cx + s * 3, y, z, "ochre_froglight", pillar_axis="y")
    b.set(cx, 3, cz + 3, "ochre_froglight", pillar_axis="y")
    for z in range(0, zp):
        limpa(b, cx - 2, G + 2, z, cx + 1, G + 4, z)
        limpa(b, cx - 2, G + 1, z, cx + 1, G + 1, z)
    return finalizar(podar_alto(b))


def podar_alto(b):
    """finalizar() religa as cercas; aqui só conferimos que nada ficou solto no ar"""
    cheios = {p for p, (n, _) in b.b.items() if n != AIR}
    visto = {p for p in cheios if p[1] in (0, G)}
    fila = list(visto)
    while fila:
        x, y, z = fila.pop()
        for q in ((x + 1, y, z), (x - 1, y, z), (x, y + 1, z), (x, y - 1, z), (x, y, z + 1), (x, y, z - 1)):
            if q in cheios and q not in visto:
                visto.add(q)
                fila.append(q)
    for p in cheios - visto:
        print("solto removido", p, b.get(*p))
        del b.b[p]
    return b


def paredao():
    """parede de fundo em terraços, mais alta que o portal nas pontas"""
    r = random.Random(62)
    b = Build("mina_deserto_paredao", 31, 22, 8)
    for x in range(31):
        for z in range(8):
            h = 7 + z * .8 + abs(x - 15) * .3 + math.sin(x * .5) * 2
            h = max(2, min(17, int(h) // 3 * 3 + (x * 5 + z) % 13 // 12))
            terraco(b, r, x, z, h, 0)
    return b


def encosta(nome, seed, esp):
    """duna em terraços que sobe para fora do poço; esp=True cresce para -x"""
    r = random.Random(seed)
    b = Build(nome, 9, 26, 31)
    for x in range(9):
        for z in range(31):
            d = 8 - x if esp else x
            h = d * 1.1 + max(0, z - 12) * .35 + math.sin(z * .45 + seed) * 1.6
            h = max(1, min(15, int(h) // 2 * 2 + 1))
            terraco(b, r, x, z, h, 0)
    for z, alt, q in ((5, 10, False), (13, 12, False), (22, 7, True)):
        x = 4
        base = min(max(y for y in range(26) if (x + i, y, z + k) in b.b) for i in (-1, 0, 1) for k in (-1, 0, 1))
        pilar(b, r, x, z, base + 1, min(alt, 24 - base), q)
    return b


def encosta_o():
    return encosta("mina_deserto_encosta_o", 63, True)


def encosta_l():
    return encosta("mina_deserto_encosta_l", 64, False)


def colunas():
    r = random.Random(65)
    b = Build("mina_deserto_colunas", 9, 14, 7)
    caixa(b, r, 0, 0, 0, 8, 0, 6, ROCHA)
    pilar(b, r, 2, 3, 1, 11)
    pilar(b, r, 6, 2, 1, 6, True)
    for x, y, z in ((5, 1, 5), (6, 1, 5), (7, 1, 4), (6, 2, 5), (1, 1, 1), (8, 1, 0)):
        b.set(x, y, z, pick(r, {"chiseled_sandstone": 1, "cut_sandstone": 1, "sandstone": 2}))
    return b


TUDO = [mina, paredao, encosta_o, encosta_l, colunas]
# (id, dx, dz, facing, dy)
PROPS = [("mina_deserto_paredao", 0, 20, 0, 0), ("mina_deserto_encosta_o", -20, 0, 0, 0), ("mina_deserto_encosta_l", 20, 0, 0, 0),
         ("mina_deserto_colunas", -12, -20, 0, 0), ("mina_deserto_colunas", 12, -20, 2, 0)]
SOLO = {"sand": 6, "sandstone": 3, "smooth_sandstone": 1}
TRILHA = [((-1, -23), (-1, -16), "cut_sandstone")]
NOTAS = "Escavação: portal em -z atrás de um fosso de 4 blocos com pontes; dunas em terraços nos lados e no fundo. Peça principal com dy -6."
GUARDAS = [(13, G + 1, 3), (17, G + 1, 3)]

if __name__ == "__main__":
    import mina_deserto as mod
    sys.exit(0 if gerar(mod, "mina_deserto", mod.mina, PROPS, SOLO, TRILHA, NOTAS, GUARDAS, (0, 40, (214, 140, 80), 4)) else 1)
