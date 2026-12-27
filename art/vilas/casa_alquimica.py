"""A casa do alquimista (concept docs/concept/magia_mundo/casa_alquimica_1_1.webp).

Uma grade só, fatiada em peças de até 32x32x32 (casa_alquimica_<i>_<j>_<k>).
Desenho em (u, y, v): u = esquerda->direita da concept, v = frente->fundo;
y = G é a camada do chão natural e da água. No arquivo: x = W-1-u, z = v.

Gera: peças .mcstructure, casa_alquimica_layout.json e casa_alquimica_marcos.json.
    /usr/bin/python3 art/vilas/casa_alquimica.py          # exporta e confere
    /usr/bin/python3 art/vilas/casa_alquimica_previas.py  # folhas de revisão
"""
import json, math, random, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from estr_comum import AIR, ROOT, VIL, Build, andar, checar_peca, finalizar
from vila_kit import BLOCKS
import alq_comum as A

W, D, H = 34, 30, 34
G = 3                    # chão natural e água
F = G + 4                # assoalho do térreo (quem está de pé fica em F+1)
S = G + 9                # assoalho do andar de cima
CX, CZ = 17, 15          # centro da peça (arquivo)
NOME = "casa_alquimica"

PEDRA = {"stone_bricks": 34, "cobbled_deepslate": 22, "mossy_stone_bricks": 20, "tuff_bricks": 14, "cracked_stone_bricks": 10}
ROCHA = {"cobbled_deepslate": 40, "tuff": 24, "mossy_cobblestone": 20, "deepslate": 16}
MURO = {"stone_bricks": 40, "tuff_bricks": 30, "mossy_stone_bricks": 20, "cracked_stone_bricks": 10}
TABUA = {"dark_oak_planks": 70, "spruce_planks": 30}
EMPENA = {"tuff_bricks": 45, "stone_bricks": 30, "cobbled_deepslate": 25}
PISO = {"spruce_planks": 75, "dark_oak_planks": 25}
TELHA = (("deepslate_tile_stairs", "deepslate_tiles", 58), ("tuff_brick_stairs", "tuff_bricks", 24),
         ("mossy_stone_brick_stairs", "mossy_stone_bricks", 18))
CHAO = {"grass_block": 24, "podzol": 26, "coarse_dirt": 22, "moss_block": 28}
COBRE = {"waxed_exposed_copper": 50, "waxed_copper": 25, "waxed_exposed_cut_copper": 25}


class Casa(A.Grade):
    def __init__(self):
        super().__init__(NOME, W, H, D, 1540)
        self.m = {}


# ====================================================================== terreno e riacho
def borda(u, v, y):
    """1 = beira da base; a saia alarga para baixo e é irregular"""
    q = (abs(u - 16.5) / 17.2) ** 3.2 + (abs(v - 14.6) / 15.4) ** 3.2
    return q - (A.ruido(u, v, 3.0, 5) - .5) * .22 - (G - y) * .09


def dentro_base(u, v, y=G):
    return 0 <= u < W and 0 <= v < D and borda(u, v, y) <= 1.0


def e_agua(u, v):
    if 9 <= u <= 11 and 6 <= v <= 9:
        return False
    q = (1 <= u <= 20 and 1 <= v <= 5) or (1 <= u <= 8 and 1 <= v <= 9) or (1 <= u <= 2 and 9 <= v <= 13) or (20 <= u <= 27 and 2 <= v <= 11)
    if not q or not dentro_base(u, v):
        return False
    # margem torta, e sempre com beira de terra em volta
    if not all(dentro_base(u + a, v + b) for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1))):
        return False
    return not (v in (5, 9) and A.ruido(u, v, 2.0, 9) > .66 and u < 20)


def terreno(c):
    for u in range(W):
        for v in range(D):
            agua = e_agua(u, v)
            for y in range(G + 1):
                if not dentro_base(u, v, y):
                    continue
                if y == G:
                    if agua:
                        c.set(u, y, v, "water")
                    else:
                        t = A.ruido(u, v, 3.0, 2)
                        c.set(u, y, v, "moss_block" if t < .32 else "podzol" if t < .55 else "coarse_dirt" if t < .72 else "grass_block")
                elif y == G - 1 and agua:
                    c.set(u, y, v, {"mud": 45, "cobbled_deepslate": 35, "tuff": 20})
                else:
                    c.set(u, y, v, ROCHA)
    # pedras da margem
    for u in range(W):
        for v in range(D):
            if c.get(u, G, v) in (None, "water", "air"):
                continue
            junto = any(e_agua(u + a, v + b) for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)))
            if junto:
                c.set(u, G, v, ROCHA)
                if c.r.random() < .34 and not (8 <= u <= 12):
                    c.set(u, G + 1, v, ROCHA)
                    if c.r.random() < .4:
                        c.set(u, G + 2, v, "moss_carpet")
                elif c.r.random() < .3 and not (8 <= u <= 12):
                    c.set(u, G + 1, v, "moss_carpet")


# ====================================================================== embasamento, escada, ponte
def embasamento(c):
    """o pedestal de pedra onde a casa e a estufa assentam (dentro dele fica o porão)"""
    for u in range(W):
        for v in range(D):
            casa = 12 <= u <= 25 and 12 <= v <= 22
            estufa = octo(u - 7, v - 16) <= 5.0
            terraco = 9 <= u <= 14 and 10 <= v <= 12
            if not (casa or estufa or terraco):
                continue
            for y in range(G + 1, F):
                c.set(u, y, v, PEDRA)
            c.set(u, F, v, MURO)
    # contrafortes e degraus de rocha na frente da estufa (o desenho tem um barranco em patamares)
    for u, v, h in ((3, 11, 3), (4, 10, 2), (5, 10, 2), (6, 10, 1), (3, 12, 2), (2, 14, 3), (2, 17, 2), (2, 19, 3), (5, 21, 2), (9, 22, 2),
                    (12, 9, 3), (12, 8, 2), (13, 9, 2), (14, 9, 1), (13, 8, 1), (26, 21, 3), (26, 22, 2), (14, 23, 2), (20, 23, 3), (23, 23, 2)):
        for y in range(G, G + h + 1):
            if c.vazio(u, y, v) or c.get(u, y, v) == "water" or y > G:
                c.set(u, y, v, ROCHA)
        if c.vazio(u, G + h + 1, v):
            c.set(u, G + h + 1, v, "moss_carpet")
    # escada da margem ao terraço
    for k, v in enumerate((6, 7, 8, 9)):
        for u in (9, 10, 11):
            for y in range(G + 1, G + 1 + k):
                c.set(u, y, v, PEDRA)
            c.stair(u, G + 1 + k, v, "mossy_stone_brick_stairs" if (u + v) % 3 == 0 else "stone_brick_stairs", "+v")
            for y in range(G + 2 + k, G + 5 + k):
                c.set(u, y, v, "air")
        for u in (8, 12):
            for y in range(G, G + 2 + k):
                c.set(u, y, v, ROCHA)
    # ponte de tábuas sobre o riacho
    for v in range(0, 6):
        for u in (9, 10, 11):
            if c.get(u, G, v) == "water":
                c.slab(u, G + 1, v, "spruce_slab" if u == 10 else "dark_oak_slab")
        for u in (8, 12):
            if v in (1, 5):
                for y in range(G - 1, G + 2):
                    c.set(u, y, v, "dark_oak_log", pillar_axis="y")
                c.set(u, G + 2, v, "dark_oak_fence")
                c.set(u, G + 3, v, "soul_lantern" if v == 1 else "moss_carpet", **({"hanging": False} if v == 1 else {}))
    for v in (0,):
        for u in (9, 10, 11):
            c.set(u, G, v, "mossy_cobblestone")


def octo(du, dv):
    a, b = abs(du), abs(dv)
    return max(a, b, (a + b) * .70)


# ====================================================================== estufa
def estufa(c):
    cu, cv, R = 7, 16, 5.0
    celulas = [(u, v) for u in range(cu - 6, cu + 7) for v in range(cv - 6, cv + 7) if octo(u - cu, v - cv) <= R]
    anel = [(u, v) for u, v in celulas
            if any(octo(u + a - cu, v + b - cv) > R for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)))]
    miolo = [p for p in celulas if p not in anel]
    for u, v in miolo:
        passeio = (u == 9 and v <= 16) or (v == 16 and u >= 9)
        c.set(u, F, v, "dark_oak_planks" if passeio else {"moss_block": 60, "dirt_with_roots": 25, "podzol": 15})
        for y in range(F + 1, F + 6):
            c.set(u, y, v, "air")
    for u, v in anel:
        du, dv = u - cu, v - cv
        canto = (abs(du), abs(dv)) in ((5, 2), (2, 5))
        c.set(u, F, v, MURO)
        for y in range(F + 1, F + 5):
            if canto:
                c.set(u, y, v, "dark_oak_fence")
            else:
                c.set(u, y, v, "iron_bars" if (du + dv) % 2 else "glass_pane")
    # cinta de madeira, um pouco saliente
    for u in range(cu - 7, cu + 8):
        for v in range(cv - 7, cv + 8):
            d = octo(u - cu, v - cv)
            if R - 1.0 < d <= R:
                c.set(u, F + 5, v, "dark_oak_planks")
            elif R < d <= R + .9 and u < 12:
                c.slab(u, F + 5, v, "dark_oak_slab", cima=True)
    # cúpula em degraus
    niveis = ((F + 6, 5.0), (F + 7, 4.4), (F + 8, 3.6), (F + 9, 2.4))
    for k, (y, r) in enumerate(niveis):
        acima = niveis[k + 1][1] if k + 1 < len(niveis) else -1
        for u, v in celulas:
            du, dv = u - cu, v - cv
            d = octo(du, dv)
            if d > r:
                continue
            borda_ = any(octo(du + a, dv + b) > r for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)))
            nervura = (abs(du) == abs(dv) or du == 0 or dv == 0) and (du, dv) != (0, 0)
            if y == F + 9:
                c.set(u, y, v, "dark_oak_planks" if nervura else "glass")
            elif borda_ or d > acima - .8:
                c.set(u, y, v, "dark_oak_planks" if nervura and borda_ else "glass")
            else:
                c.set(u, y, v, "air")
    for u, v in celulas:
        if octo(u - cu, v - cv) <= 1.0:
            c.slab(u, F + 10, v, "dark_oak_slab")
    # porta do terraço e passagem para a casa
    c.porta(9, F + 1, 11, "north")
    for y in (F + 1, F + 2):
        c.set(9, y, 12, "air")
        for u in (11, 12):
            c.set(u, y, 16, "air")
    for u in (11, 12):
        c.set(u, F, 16, "dark_oak_planks")
    c.set(12, F + 3, 16, "dark_oak_log", pillar_axis="z")
    jardim(c, cu, cv, miolo)
    for u, v, b in ((5, 19, "pearlescent_froglight"), (10, 13, "verdant_froglight"), (4, 14, "pearlescent_froglight")):
        c.set(u, F, v, b)


def jardim(c, cu, cv, miolo):
    y = F + 1
    livre = {(u_, v_) for u_ in (8, 9) for v_ in range(12, 18)} | {(u_, v_) for u_ in range(7, 12) for v_ in (16, 17)}
    # cogumelos-coral altos: haste + chapéu (roxo ou verde-água), como as plantas do desenho
    def cogumelo(u, v, alto, haste, chapeu, raio=1):
        for k in range(alto):
            c.set(u, y + k, v, haste)
        for a in range(-raio, raio + 1):
            for b in range(-raio, raio + 1):
                if abs(a) + abs(b) <= raio and (u + a, v + b) in miolo and (u + a, v + b) not in livre:
                    c.set(u + a, y + alto, v + b, chapeu)
        c.set(u, y + alto + 1, v, "amethyst_cluster" if chapeu in ("amethyst_block", "purpur_block") else "warped_fungus",
              **({"minecraft:block_face": "up"} if chapeu in ("amethyst_block", "purpur_block") else {}))

    cogumelo(5, 15, 3, "warped_stem", "purpur_block", 1)
    cogumelo(6, 19, 4, "prismarine", "warped_wart_block", 1)
    cogumelo(4, 18, 2, "warped_stem", "amethyst_block", 1)
    cogumelo(6, 13, 0, "warped_stem", "purpur_block", 0)
    cogumelo(4, 13, 2, "prismarine", "warped_wart_block", 0)
    cogumelo(10, 19, 3, "prismarine", "amethyst_block", 1)
    for u, v, alto in ((3, 16, 3), (8, 19, 1), (5, 17, 0), (10, 13, 2), (4, 14, 1)):
        for k in range(alto):
            c.set(u, y + k, v, "warped_wart_block" if k % 2 else "prismarine")
        c.set(u, y + alto, v, "amethyst_cluster", **{"minecraft:block_face": "up"})
    for u, v in miolo:
        if (u, v) in livre or not c.vazio(u, y, v) or c.r.random() < .12:
            continue
        k = c.r.random()
        if k < .2:
            c.set(u, y, v, "warped_fungus")
        elif k < .36:
            c.set(u, y, v, "warped_roots")
        elif k < .52:
            c.set(u, y, v, "flowering_azalea")
        elif k < .66:
            c.set(u, y, v, "allium")
        elif k < .76:
            c.set(u, y, v, "amethyst_cluster", **{"minecraft:block_face": "up"})
        elif k < .86:
            c.set(u, y, v, "crimson_roots")
    # trepadeira de folhas no alto
    for u, v in ((3, 14), (3, 18), (5, 20), (9, 20)):
        if c.vazio(u, F + 4, v):
            c.set(u, F + 4, v, "azalea_leaves_flowered")
    c.lanterna(7, F + 8, 16, True, "soul_lantern")
    c.set(7, F + 9, 16, "dark_oak_planks")
    # lampiões pendurados da cinta por correntes
    for u, v, tipo in ((9, 14, "lantern"), (5, 15, "soul_lantern"), (7, 19, "soul_lantern")):
        for y in range(F + 5, F + 9):
            if c.vazio(u, y, v):
                c.set(u, y, v, "iron_chain", pillar_axis="y")
        if c.vazio(u, F + 4, v):
            c.lanterna(u, F + 4, v, True, tipo)


# ====================================================================== casa
def paredes(c):
    u0, u1, v0, v1 = 12, 25, 12, 22
    for u in range(u0, u1 + 1):
        for v in range(v0, v1 + 1):
            beira = u in (u0, u1) or v in (v0, v1)
            c.set(u, F, v, MURO if beira else PISO)
            for y in range(F + 1, S):
                if beira:
                    c.set(u, y, v, MURO)
                else:
                    c.set(u, y, v, "air")
            c.set(u, S, v, "stripped_dark_oak_log" if beira else PISO, **({"pillar_axis": "x" if v in (v0, v1) else "z"} if beira else {}))
            for y in range(S + 1, S + 4):
                if beira:
                    c.set(u, y, v, TABUA if y == S + 1 else MURO)
                else:
                    c.set(u, y, v, "air")
            if beira:
                c.set(u, S + 4, v, "stripped_dark_oak_log", pillar_axis="x" if v in (v0, v1) else "z")
            else:
                c.slab(u, S + 4, v, "spruce_slab")
    # ossatura de madeira escura
    for u, v in ((12, 12), (25, 12), (12, 22), (25, 22), (15, 22), (19, 22), (22, 22), (12, 18), (25, 17), (22, 12), (15, 12), (19, 12), (25, 20), (12, 20)):
        for y in range(F + 1, S + 4):
            c.set(u, y, v, "dark_oak_log", pillar_axis="y")
    # vigas do teto do térreo
    for u in range(13, 25):
        for v in (13, 19):
            if not (u >= 18 and v >= 19):
                c.set(u, S - 1, v, "stripped_dark_oak_log", pillar_axis="x")
    # janelas: [u, v, altura base]
    for u, v, y in ((15, 22, F + 2), (16, 22, F + 2), (20, 22, F + 2), (21, 22, F + 2), (12, 14, F + 2),
                    (25, 14, F + 2), (25, 15, F + 2), (25, 13, F + 2), (23, 12, F + 2), (24, 12, F + 2),
                    (12, 15, S + 2), (12, 16, S + 2), (25, 15, S + 2), (25, 16, S + 2), (16, 22, S + 2), (17, 22, S + 2), (21, 22, S + 2),
                    (23, 12, S + 2), (24, 12, S + 2), (13, 12, S + 2)):
        c.set(u, y, v, "glass_pane")
        c.set(u, y + 1, v, "glass_pane")
    # porta da frente, com umbral, degrau e toldo
    c.porta(13, F + 1, 12, "north")
    c.set(13, F + 3, 12, "stripped_dark_oak_log", pillar_axis="x")
    for u in (12, 13, 14):
        c.stair(u, F + 4, 11, "dark_oak_stairs", "+v")
    # porta da plataforma do alambique
    c.porta(25, F + 1, 19, "west")
    c.set(25, F + 3, 19, "stripped_dark_oak_log", pillar_axis="z")


def janelao(c):
    """o bow-window da frente, com prateleiras atrás do vidro, sobre mísulas"""
    u0, u1, v0 = 15, 21, 9
    for u in range(u0, u1 + 1):
        for v in range(v0, 13):
            beira = u in (u0, u1) or v == v0
            if v < 12:
                c.set(u, F, v, "dark_oak_planks" if beira else PISO)
            for y in range(F + 1, F + 6):
                if v == 12:
                    if u0 < u < u1:
                        c.set(u, y, v, "air" if y < F + 5 else "stripped_dark_oak_log", **({} if y < F + 5 else {"pillar_axis": "x"}))
                    continue
                if not beira:
                    c.set(u, y, v, "air")
                elif u in (u0, u1) and v == v0:
                    c.set(u, y, v, "dark_oak_log", pillar_axis="y")
                elif y == F + 1:
                    c.set(u, y, v, MURO)
                elif y == F + 5:
                    c.set(u, y, v, "stripped_dark_oak_log", pillar_axis="x" if v == v0 else "z")
                else:
                    c.set(u, y, v, "glass_pane")
    # soleira e mísulas
    for u in range(u0, u1 + 1):
        c.stair(u, F - 1, v0, "dark_oak_stairs", "+v", cima=True)
        c.set(u, F - 1, v0 + 1, "dark_oak_planks")
        c.slab(u, F + 1, v0 - 1, "dark_oak_slab", cima=True) if u0 < u < u1 else None
    for u in (u0, 18, u1):
        c.set(u, F - 1, v0 + 2, "dark_oak_log", pillar_axis="z")
        c.stair(u, F - 2, v0 + 2, "dark_oak_stairs", "+v", cima=True)
    for u in (u0, u1):
        c.set(u, F - 1, v0 + 1, "dark_oak_log", pillar_axis="z")
    # mercadoria: estantes nas quinas e balcão com frascos (vê-se de fora)
    for u in (16, 20):
        for y in range(F + 1, F + 4):
            c.set(u, y, 11, "bookshelf")
    for u in (17, 18, 19):
        c.set(u, F + 1, 10, "barrel", facing_direction=1, open_bit=False)
        if u != 18:
            c.set(u, F + 2, 10, "brewing_stand")
        else:
            c.set(u, F + 2, 10, "candle", candles=2, lit=True)
    for y in (F + 5, F + 4):
        c.set(18, y, 10, "iron_chain", pillar_axis="y")
    c.lanterna(18, F + 3, 10, True)
    # lanternas laranja nas quinas, por fora
    for u in (u0, u1):
        c.set(u, F + 5, v0 - 1, "dark_oak_fence")
        c.lanterna(u, F + 4, v0 - 1, True)


def telhados(c):
    # A: empena da frente, sobre o janelão (o andar de cima avança para dentro dela)
    A.empena(c, eixo="v", centro=18, meio=4, beiral=F + 6, de=8, ate=13, ingreme=2, parede_em=(9,), telha=TELHA, forro=EMPENA)
    for u in range(15, 22):
        for v in range(10, 13):
            c.set(u, S, v, PISO)
            for y in range(S + 1, S + 5):
                if 16 <= u <= 20:
                    c.set(u, y, v, "air")
    for u in (17, 18, 19):
        for y in (S + 2, S + 3):
            c.set(u, y, 9, "glass_pane" if u != 18 else "dark_oak_fence")
    c.set(18, S + 4, 9, "stripped_dark_oak_log", pillar_axis="y")
    c.slab(18, S, 8, "dark_oak_slab", cima=True)
    # principal: cumeeira esquerda-direita, as águas de ardósia viradas para a frente e para trás
    A.empena(c, eixo="u", centro=17, meio=5, beiral=S + 2, de=11, ate=26, ingreme=2, parede_em=(12, 25), telha=TELHA, so_acima=True, forro=EMPENA)
    for u in (25,):
        for v in (16, 17, 18):
            for y in (S + 4, S + 5):
                c.set(u, y, v, "glass_pane" if v != 17 else "dark_oak_fence")
    # água-furtada alta, à direita
    A.empena(c, eixo="v", centro=23, meio=2, beiral=S + 7, de=11, ate=15, ingreme=2, parede_em=(12,), telha=TELHA, so_acima=True, forro=EMPENA)
    c.set(23, S + 9, 12, "glass_pane")
    # pontas viradas (os "chifres" das empenas)
    for u, y, v, dv in ((18, F + 6 + 9, 8, -1), (23, S + 7 + 5, 11, -1)):
        c.set(u, y, v + dv, "dark_oak_planks")
        c.stair(u, y + 1, v + dv, "dark_oak_stairs", "-v")
    for u, k, alto in ((11, -1, "-u"), (26, 1, "+u")):
        c.set(u + k, S + 12, 17, "dark_oak_planks")
        c.stair(u + k, S + 13, 17, "dark_oak_stairs", alto)
    # beirais em gancho nas quinas
    for u, y, v, k, alto in ((13, F + 6, 8, -1, "-u"), (23, F + 6, 8, 1, "+u")):
        c.set(u + k, y, v, "dark_oak_planks")
        c.stair(u + k, y + 1, v, "dark_oak_stairs", alto)


def chamine(c):
    for y in range(F + 1, S + 13):
        for u, v in ((14, 23), (15, 23)):
            c.set(u, y, v, {"cobbled_deepslate": 45, "stone_bricks": 35, "mossy_cobblestone": 20})
        if y > S + 3:
            for u, v in ((14, 22), (15, 22)):
                c.set(u, y, v, {"cobbled_deepslate": 55, "tuff_bricks": 45})
    for y in range(G + 1, F + 1):
        for u in (14, 15):
            c.set(u, y, 23, ROCHA)
    for u, v in ((14, 22), (15, 23)):
        c.set(u, S + 13, v, "stone_brick_wall")
    c.set(14, S + 13, 23, "campfire", extinguished=False, **{"minecraft:cardinal_direction": "north"})
    c.set(15, S + 13, 22, "stone_brick_wall")
    c.m["fumaca_casa"] = (14, S + 14, 23)


def musgo(c):
    """musgo e hera escorrendo pelo telhado e pela pedra, em manchas"""
    for (x, y, z), (n, _) in list(c.g.b.items()):
        u, v = W - 1 - x, z
        if y < S or not n.endswith(("_tiles", "tuff_bricks", "_stairs")) or "dark_oak" in n or "spruce" in n:
            continue
        if not c.vazio(u, y + 1, v):
            continue
        t = A.ruido(u * 1.3 + y, v * 1.3 + y * .7, 2.6, 21)
        if t > .68 and c.r.random() < .75:
            c.set(u, y + 1, v, "moss_carpet" if n.endswith(("_tiles", "bricks")) or c.r.random() < .5 else "azalea_leaves")
    # hera na frente das paredes
    for u, v, y0, n in ((16, 8, F + 4, 2), (21, 8, F + 4, 3), (15, 8, F, 2), (26, 13, S + 1, 4), (24, 11, S, 3), (11, 12, S, 2), (22, 11, F + 2, 2),
                        (18, 23, S + 2, 4), (11, 20, F + 3, 3)):
        for k in range(n):
            if c.vazio(u, y0 - k, v) and c.tem_vizinho(u, y0 - k, v):
                c.set(u, y0 - k, v, "azalea_leaves" if k % 3 else "azalea_leaves_flowered")


def lanternas_penduradas(c):
    for u, v, y, n, tipo in ((13, 8, F + 6, 3, "soul_lantern"), (23, 8, F + 6, 2, "soul_lantern"), (27, 12, S + 1, 4, "lantern"),
                             (27, 22, S + 1, 3, "soul_lantern"), (25, 13, S + 3, 3, "soul_lantern")):
        if c.vazio(u, y, v):
            c.set(u, y, v, "dark_oak_planks")
        for k in range(1, n):
            c.set(u, y - k, v, "iron_chain", pillar_axis="y")
        c.lanterna(u, y - n, v, True, tipo)


# ====================================================================== interior
def interior(c):
    y = F + 1
    # caldeirão no meio, com 5x5 livre em volta (u 16..20, v 14..18)
    c.set(18, y, 16, "cauldron", cauldron_liquid="water", fill_level=6)
    # parede esquerda: estantes e bancada
    for v in (14, 15):
        c.set(14 - 1, y, v, "bookshelf")
        c.set(13, y + 1, v, "bookshelf")
    for v, o in ((18, "barrel"), (19, "crafting_table"), (20, "barrel"), (21, "smoker")):
        if o == "barrel":
            c.set(13, y, v, o, facing_direction=1, open_bit=False)
        elif o == "smoker":
            c.set(13, y, v, o, **{"minecraft:cardinal_direction": "west"})
        else:
            c.set(13, y, v, o)
    c.set(13, y + 1, 18, "brewing_stand")
    c.set(13, y + 1, 20, "candle", candles=3, lit=True)
    for v in (18, 19, 20, 21):
        c.slab(13, y + 2, v, "dark_oak_slab", cima=True)
        if v % 2 == 0:
            c.set(13, y + 3, v, "flower_pot")
    for u in (14, 15, 16):
        c.set(u, y, 21, "bookshelf")
        c.set(u, y + 1, 21, "bookshelf" if u != 15 else "decorated_pot")
    c.set(14, y + 2, 21, "bookshelf")
    for v in (13,):
        c.set(22, y, v, "enchanting_table")
        c.set(23, y, v, "lectern", **{"minecraft:cardinal_direction": "north"})
        c.set(24, y, v, "bookshelf")
        c.set(24, y + 1, v, "bookshelf")
    for u, v in ((15, 16), (21, 16), (18, 19)):
        c.set(u, S - 1, v, "dark_oak_planks") if u != 18 else None
    c.lanterna(15, S - 2, 13, True)
    c.lanterna(21, S - 2, 13, True)
    c.lanterna(15, S - 2, 19, True)
    c.lanterna(14, S - 1, 16, True, "soul_lantern")
    c.lanterna(22, S - 1, 18, True)
    for u, v in ((15, 13), (21, 13), (15, 19)):
        c.set(u, S - 1, v, "stripped_dark_oak_log", pillar_axis="x")

    # escada para cima, junto da parede de trás (2 de largura)
    for k, u in enumerate((22, 21, 20, 19, 18)):
        for v in (20, 21):
            c.stair(u, F + 1 + k, v, "spruce_stairs", "-u")
            for yy in range(F + 2 + k, F + 6 + k):
                if yy <= S + 3:
                    c.set(u, yy, v, "air")
            if k:
                c.set(u, F + k, v, "dark_oak_planks")
    for u in (18,):
        for v in (20, 21):
            c.set(u, S, v, "spruce_stairs", weirdo_direction=c.alto("-u"), upside_down_bit=False)
    # guarda-corpo do vão em cima
    for u in range(19, 23):
        c.set(u, S + 1, 19, "dark_oak_fence")
    c.set(23, S + 1, 20, "dark_oak_fence")
    c.set(23, S + 1, 21, "dark_oak_fence")

    # descida ao porão (junto da parede direita)
    for k, v in enumerate((14, 15, 16)):
        for u in (23, 24):
            c.set(u, F, v, "air")
            c.stair(u, F - 1 - k, v, "stone_brick_stairs", "-v")
            for yy in range(F - k, F + 4):
                c.set(u, yy, v, "air")
    for v in (14, 15, 16, 17):
        c.set(22, F + 1, v, "dark_oak_fence")

    porao(c)
    quarto(c)
    # círculo de giz em volta do caldeirão (tapete: a área da lição continua livre)
    for u, v in ((16, 15), (16, 17), (17, 14), (19, 14), (20, 15), (20, 17), (17, 18), (19, 18)):
        c.set(u, y, v, "purple_carpet" if (u + v) % 4 else "cyan_carpet")
    # ervas secando nas vigas e estantes na parede do fundo
    for u, v in ((14, 13), (16, 13), (22, 19), (14, 19)):
        if c.vazio(u, S - 2, v) and not c.vazio(u, S - 1, v):
            c.set(u, S - 2, v, "hanging_roots")
    for v in (16, 17):
        c.set(13, S + 1, v, "barrel", facing_direction=1, open_bit=False)
    c.set(13, S + 2, 16, "candle", candles=1, lit=True)
    for u in (17, 18, 19):
        c.set(u, S + 1, 21, "bookshelf") if c.vazio(u, S + 1, 21) else None


def porao(c):
    for u in range(13, 25):
        for v in range(13, 22):
            c.set(u, G, v, {"stone_bricks": 60, "cracked_stone_bricks": 15, "cobbled_deepslate": 25})
            if u >= 23 and 14 <= v <= 16:
                continue
            for y in range(G + 1, F):
                c.set(u, y, v, "air")
    c.porta(17, G + 1, 12, "north")
    for y in (G + 1, G + 2):
        c.set(17, y, 11, "air")
    c.set(17, G, 11, "stone_bricks")
    c.set(17, G + 3, 11, "stone_brick_slab", **{"minecraft:vertical_half": "top"})
    c.lanterna(16, G + 2, 11, False) if not c.vazio(16, G + 1, 11) else None
    y = G + 1
    for u in (13, 14, 15):
        c.set(u, y, 21, "barrel", facing_direction=1, open_bit=False)
        if u != 14:
            c.set(u, y + 1, 21, "barrel", facing_direction=2, open_bit=False)
    c.bau(16, y, 21, "north", "porao")
    for u in (18, 19, 20, 21):
        c.set(u, y, 21, "bookshelf")
        c.set(u, y + 1, 21, "bookshelf" if u % 2 else "decorated_pot")
    for v in (13, 14, 15):
        c.set(13, y, v, "composter" if v == 14 else "barrel", **({} if v == 14 else {"facing_direction": 1, "open_bit": False}))
    c.set(13, y + 1, 13, "candle", candles=2, lit=True)
    c.set(13, y, 17, "cauldron", cauldron_liquid="water", fill_level=3)
    c.set(13, y, 19, "brewing_stand")
    for u, v in ((21, 13), (22, 13)):
        c.set(u, y, v, "brown_mushroom")
    for u, v, tipo in ((15, 15, "lantern"), (15, 19, "soul_lantern"), (21, 19, "lantern"), (20, 15, "soul_lantern"), (22, 13, "lantern"), (14, 20, "soul_lantern")):
        c.lanterna(u, F - 1, v, True, tipo)


def quarto(c):
    y = S + 1
    # cama no canto esquerdo
    for v in (18, 19):
        c.set(13 + 0, y, v, "bed", direction=0, head_piece_bit=v == 19, occupied_bit=False)
    c.set(13, y, 20, "bookshelf")
    c.set(13, y + 1, 20, "candle", candles=2, lit=True)
    c.bau(13, y, 21, "west", "quarto")
    for u in (14, 15):
        c.set(u, y, 21, "bookshelf")
        c.set(u, y + 1, 21, "bookshelf")
    for v in (13, 14):
        for k in (0, 1, 2):
            c.set(13, y + k, v, "bookshelf")
    for u, v in ((22, 13), (23, 13), (24, 13)):
        c.set(u, y, v, "barrel", facing_direction=1, open_bit=False)
    c.set(23, y + 1, 13, "brewing_stand")
    c.set(24, y, 19, "lectern", **{"minecraft:cardinal_direction": "east"})
    for u in range(16, 21):
        for v in range(13, 17):
            if 17 <= u <= 19 and v <= 15:
                c.set(u, y, v, "purple_carpet" if (u + v) % 2 else "cyan_carpet")
    # escrivaninha no mirante da empena da frente
    c.set(17, y, 10, "bookshelf")
    c.set(19, y, 10, "dark_oak_fence")
    c.slab(19, y + 1, 10, "dark_oak_slab")
    for u, v in ((15, 15), (22, 15), (18, 17), (15, 20), (22, 19)):
        c.set(u, S + 4, v, "stripped_dark_oak_log", pillar_axis="x")
        c.lanterna(u, S + 3, v, True, "lantern" if (u + v) % 2 else "soul_lantern")
    for y in range(S + 4, S + 8):
        c.set(18, y, 11, "iron_chain", pillar_axis="y")
    c.lanterna(18, S + 3, 11, True)
    c.set(14, S + 4, 15, "stripped_dark_oak_log", pillar_axis="x")
    c.lanterna(14, S + 3, 15, True)


# ====================================================================== roda d'água
def roda(c):
    cu, cy = 24, G + 3
    for u in range(20, 29):
        for y in range(G + 1, F):
            if c.get(u, y, 12) not in (None, "air") and u <= 25:
                c.set(u, y, 12, {"blackstone": 50, "cobbled_deepslate": 50})
    for u in range(cu - 4, cu + 5):
        for y in range(cy - 4, cy + 5):
            du, dy = u - cu, y - cy
            d = math.hypot(du, dy)
            raio = du == 0 or dy == 0
            if 3.1 <= d <= 4.6:
                for v in (9, 10):
                    c.set(u, y, v, "dark_oak_planks" if (du + dy) % 3 else "stripped_dark_oak_log", **({} if (du + dy) % 3 else {"pillar_axis": "z"}))
            elif d < 3.1:
                if raio:
                    c.set(u, y, 9, "spruce_planks")
                elif y > G:
                    c.set(u, y, 9, "air")
                if y > G:
                    c.set(u, y, 10, "air")
    for v in (8, 9, 10, 11):
        c.set(cu, cy, v, "dark_oak_log", pillar_axis="z")


# ====================================================================== alambique e plataforma
def alambique(c):
    # deque no nível do térreo
    for u in range(26, 33):
        for v in range(12, 21):
            if u == 32 and v in (12, 20):
                continue
            c.set(u, F, v, "waxed_cut_copper" if (u in (28, 32) and 13 <= v <= 17) else "dark_oak_planks")
            for y in range(F + 1, F + 5):
                c.set(u, y, v, "air")
    for u, v in ((26, 12), (31, 12), (32, 16), (31, 20), (26, 20), (28, 16), (28, 12)):
        for y in range(G, F):
            c.set(u, y, v, "stone_brick_wall" if y > G else "stone_bricks")
    for u in range(26, 33):
        for v in (12, 20):
            if c.get(u, F, v):
                c.set(u, F + 1, v, "iron_bars")
    for v in range(13, 20):
        c.set(32, F + 1, v, "iron_bars")
    for v in (21,):
        pass
    # fornalha de base
    for u in range(29, 32):
        for v in range(13, 17):
            for y in range(G + 1, F + 1):
                c.set(u, y, v, {"waxed_copper": 40, "waxed_exposed_copper": 30, "brick_block": 30})
    c.set(29, G + 2, 13, "blast_furnace", **{"minecraft:cardinal_direction": "north"}) if "minecraft:blast_furnace" in BLOCKS else None
    c.set(30, G + 1, 12, "campfire", extinguished=False, **{"minecraft:cardinal_direction": "north"})
    # caldeira dourada
    for u in range(29, 32):
        for v in range(13, 17):
            canto = u in (29, 31) and v in (13, 16)
            c.set(u, F + 1, v, COBRE)
            c.set(u, F + 2, v, "raw_gold_block" if canto or v == 14 else "waxed_copper")
            c.set(u, F + 3, v, "raw_gold_block")
            if not canto:
                c.set(u, F + 4, v, "raw_gold_block" if v == 14 else "waxed_cut_copper")
    c.set(30, F + 2, 12, "waxed_cut_copper")
    c.set(30, F + 3, 12, "raw_gold_block")
    # coluna
    for y in range(F + 5, F + 10):
        for u, v in ((30, 14), (30, 15), (29, 14), (29, 15)):
            c.set(u, y, v, COBRE)
        if y <= F + 6:
            for u, v in ((31, 14), (31, 15), (30, 13), (30, 16)):
                c.set(u, y, v, "waxed_exposed_copper" if y % 2 else "waxed_copper")
    for u in range(28, 32):
        for v in range(13, 17):
            if (u in (28, 31)) != (v in (13, 16)):
                c.slab(u, F + 8, v, "waxed_cut_copper_slab", cima=True)
    for u in range(29, 31):
        for v in range(14, 16):
            c.set(u, F + 10, v, "raw_gold_block")
            c.set(u, F + 11, v, "raw_gold_block")
            c.set(u, F + 12, v, "waxed_cut_copper")
    for u, v in ((28, 14), (31, 15), (29, 13), (30, 16)):
        c.slab(u, F + 11, v, "waxed_cut_copper_slab", cima=True)
    for u, v in ((29, 14), (30, 15), (29, 15), (30, 14)):
        c.slab(u, F + 13, v, "waxed_cut_copper_slab")
    for y in (F + 6, F + 10):
        for u in range(28, 32):
            for v in range(13, 17):
                if (u in (28, 31) or v in (13, 16)) and c.vazio(u, y, v):
                    c.set(u, y, v, "iron_bars")
    c.m["fumaca_alambique"] = (30, F + 13, 14)
    # segunda chaminé, mais alta e fina
    for y in range(F + 1, F + 14):
        c.set(32, y, 13, "waxed_copper" if y % 5 else "waxed_cut_copper")
    c.set(32, F + 13, 13, "waxed_cut_copper")
    for u, v in ((31, 13), (33, 13), (32, 12), (32, 14)):
        c.slab(u, F + 13, v, "waxed_cut_copper_slab", cima=True)
    c.m["fumaca_alambique2"] = (32, F + 14, 13)
    # passarela alta, à direita, com escada de mão
    for u in (31, 32, 33):
        for v in range(14, 19):
            if (u, v) == (31, 14) or (u, v) == (31, 15) or (u, v) == (31, 16):
                continue
            c.slab(u, F + 6, v, "dark_oak_slab", cima=True)
            if u == 33 or v == 18:
                c.set(u, F + 7, v, "iron_bars")
    for y in range(F + 1, F + 7):
        c.set(32, y, 16, "waxed_cut_copper")
        c.set(32, y, 17, "ladder", facing_direction=3)
    c.set(32, F + 6, 17, "ladder", facing_direction=3)
    # canos: da caldeira e da coluna até a casa
    rod = "waxed_lightning_rod"
    for u in (26, 27, 28, 29):
        c.set(u, F + 10, 14, rod, facing_direction=4, powered_bit=False)
    c.set(26, F + 10, 14, "waxed_cut_copper")
    for u, y in ((27, S + 4), (28, S + 4), (28, S + 3), (29, S + 3)):
        c.set(u, y, 15, "waxed_copper")
    c.set(26, S + 4, 15, "waxed_cut_copper")
    for y in range(F + 5, F + 10):
        c.set(28, y, 14, rod, facing_direction=1, powered_bit=False)
    # correntes penduradas
    for u, y, v, n in ((29, F + 8, 12, 4), (31, F + 10, 16, 3)):
        c.set(u, y + 1, v, "waxed_cut_copper")
        c.set(u, y + 1, v + (1 if v < 14 else -1), "waxed_cut_copper")
        for k in range(n):
            c.set(u, y - k, v, "iron_chain", pillar_axis="y")
    # luzes da plataforma
    for u, v in ((26, 12), (32, 20), (26, 20)):
        if c.get(u, F, v):
            c.set(u, F + 1, v, "dark_oak_fence")
            c.lanterna(u, F + 2, v, False, "soul_lantern" if v == 12 else "lantern")


# ====================================================================== canteiro de ervas
def canteiro(c):
    u0, u1, v0, v1 = 28, 33, 1, 8
    for u in range(u0, u1 + 1):
        for v in range(v0, v1 + 1):
            if not dentro_base(u, v):
                continue
            beira = u in (u0, u1) or v in (v0, v1)
            if beira:
                c.set(u, G + 1, v, PEDRA)
                c.set(u, G + 2, v, PEDRA)
                if (u in (u0, u1) and v in (v0, v1)) or c.r.random() < .12:
                    c.set(u, G + 3, v, "stone_brick_wall")
            else:
                c.set(u, G + 1, v, {"dirt_with_roots": 40, "moss_block": 35, "podzol": 25})
                c.set(u, G + 2, v, c.r.choices(["fern", "allium", "blue_orchid", "warped_roots", "crimson_roots", "flowering_azalea", "azalea", "red_mushroom", "deadbush"],
                                               [6, 2, 2, 2, 2, 3, 3, 2, 1])[0])
    for u, v in ((29, 6), (31, 3), (32, 6), (30, 4)):
        for y, b in ((G + 2, "azalea_leaves"), (G + 3, "azalea_leaves_flowered")):
            c.set(u, y, v, b)
    # entrada do canteiro, por trás
    for u in (30, 31):
        for y in (G + 1, G + 2, G + 3):
            c.set(u, y, v1, "air")
        c.stair(u, G + 1, v1, "stone_brick_stairs", "-v")


# ====================================================================== natureza
def mato(c):
    for _ in range(420):
        u, v = c.r.randrange(W), c.r.randrange(D)
        if c.get(u, G, v) in ("grass_block", "moss_block", "podzol") and c.vazio(u, G + 1, v) and not (8 <= u <= 12 and v < 10):
            c.set(u, G + 1, v, c.r.choices(["short_grass", "fern", "moss_carpet", "azalea"], [5, 3, 3, .6])[0])


# ====================================================================== montagem
def montar():
    c = Casa()
    terreno(c)
    embasamento(c)
    paredes(c)
    janelao(c)
    telhados(c)
    chamine(c)
    estufa(c)
    interior(c)
    roda(c)
    alambique(c)
    canteiro(c)
    musgo(c)
    lanternas_penduradas(c)
    mato(c)
    A.abrir_ar(c, dentro_base, G + 1, G + 4)
    A.ligar(c)
    c.m.update(entrada=(10, G + 1, 0), porta=(13, F + 1, 12), porta_porao=(17, G + 1, 12), porta_estufa=(9, F + 1, 11),
               morador=(21, F + 1, 16), loja=(18, F + 1, 11), licao=(16, F + 1, 14, 20, F + 3, 18),
               caldeirao=(18, F + 1, 16), estufa=(9, F + 1, 15), plataforma=(27, F + 1, 16), passarela=(32, F + 7, 15),
               quarto=(16, S + 1, 18), porao=(19, G + 1, 17), canteiro=(30, G + 2, 7))
    return c


# ====================================================================== checagens e exportação
def checar(c):
    erros = A.checar_base(c, NOME, G)
    m = c.m
    alc = A.alcance(c, m["entrada"])
    alvos = {k: m[k] for k in ("porta", "porta_porao", "porta_estufa", "morador", "loja", "estufa", "plataforma", "passarela", "quarto", "porao")}
    for k, (u, y, v) in alvos.items():
        if (u, float(y), v) not in alc:
            print("ERRO sem caminho até", k, (u, y, v), sorted(h for a, h, b in alc if (a, b) == (u, v)))
            erros += 1
    for nome, (u, v) in {"baú do quarto": (14, 21), "baú do porão": (16, 20), "canteiro": (30, 8)}.items():
        if not any((a, b) == (u, v) for a, _, b in alc):
            print("ERRO sem caminho até", nome, (u, v))
            erros += 1
    u0, y0, v0, u1, y1, v1 = m["licao"]
    ocup = [(u, y, v, c.get(u, y, v)) for u in range(u0, u1 + 1) for y in range(y0, y1 + 1) for v in range(v0, v1 + 1)
            if c.get(u, y, v) not in (None, "air") and not c.get(u, y, v).endswith("carpet") and (u, y, v) != m["caldeirao"]]
    print("lição 5x5: ocupados", len(ocup), ocup[:6])
    erros += len(ocup)
    # nenhum canto de dentro com luz baixa onde bicho nasceria
    caixas = [(13, G + 1, 13, 24, F - 1, 21), (13, F + 1, 10, 24, S - 1, 21), (13, S + 1, 10, 24, S + 7, 21), (3, F + 1, 13, 11, F + 5, 20)]
    escuros = A.cantos_escuros(c, caixas, minimo=7)
    print("cantos escuros (<7) no interior:", len(escuros), escuros[:8])
    erros += len(escuros)
    return erros


def exportar():
    c = montar()
    erros = checar(c)
    pecas, lay = A.fatiar(c, NOME, G, CX, CZ)
    rel = lambda p: {"dx": (W - 1 - p[0]) - CX, "dy": p[1] - G, "dz": p[2] - CZ}
    m = c.m
    u0, y0, v0, u1, y1, v1 = m["licao"]
    a, b = rel((u0, y0, v0)), rel((u1, y1, v1))
    marcos = {
        "chests": [rel(c.baus["quarto"]), rel(c.baus["porao"])], "boss": None, "guards": [], "entrance": rel(m["entrada"]),
        "porta": rel(m["porta"]), "morador": rel(m["morador"]), "loja": rel(m["loja"]), "caldeirao": rel(m["caldeirao"]),
        "licao": {"de": {k: min(a[k], b[k]) for k in a}, "ate": {k: max(a[k], b[k]) for k in a}},
        "estufa": rel(m["estufa"]), "plataforma": rel(m["plataforma"]),
        "fumaca": [rel(m["fumaca_alambique"]), rel(m["fumaca_alambique2"]), rel(m["fumaca_casa"])],
        "fumaca_cor": ["rosa", "verde", "cinza"],
        "luzes": [{**rel(p), "cor": cor} for p, cor in (
            ((7, F + 3, 16), "verde_agua"), ((5, F + 4, 15), "violeta"), ((10, F + 3, 19), "violeta"), ((7, F + 5, 19), "verde_agua"),
            ((18, F + 2, 16), "verde_agua"), ((18, F + 3, 9), "ambar"), ((30, F + 3, 12), "ambar"), ((24, G + 1, 9), "espuma"))],
    }
    (VIL / f"{NOME}_marcos.json").write_text(json.dumps(marcos, indent=1, ensure_ascii=False) + "\n")
    A.gravar_layout(NOME, lay, 19)
    A.resumo(c, NOME, pecas)
    print("RESULTADO:", "OK" if not erros else f"{erros} ERRO(S)")
    return erros


if __name__ == "__main__":
    sys.exit(1 if exportar() else 0)
