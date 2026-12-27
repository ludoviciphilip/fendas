"""A casa do alquimista (concept docs/concept/magia_mundo/casa_alquimica_1_1.webp).

Uma grade só, fatiada em peças de até 32x32x32 (casa_alquimica_<i>_<j>_<k>).
Desenho em (u, y, v): u = esquerda->direita da concept, v = frente->fundo;
y = G é a camada do chão natural e da água. No arquivo: x = W-1-u, z = v.

Gera: peças .mcstructure, casa_alquimica_layout.json e casa_alquimica_marcos.json.
    /usr/bin/python3 art/vilas/casa_alquimica.py          # exporta e confere
    /usr/bin/python3 art/vilas/casa_alquimica_previas.py  # folhas de revisão
"""
import json, math, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from estr_comum import VIL
import alq_comum as A

W, D, H = 34, 30, 34
G = 3                    # chão natural e água
F = G + 4                # assoalho do térreo (quem está de pé fica em F+1)
S = G + 9                # assoalho do andar de cima
CX, CZ = 17, 15          # centro da peça (arquivo)
NOME = "casa_alquimica"

PEDRA = {"stone_bricks": 34, "cobbled_deepslate": 22, "mossy_stone_bricks": 20, "tuff_bricks": 14, "cracked_stone_bricks": 10}
ROCHA = {"cobbled_deepslate": 40, "tuff": 24, "mossy_cobblestone": 20, "deepslate": 16}
CLARA = {"stone_bricks": 46, "andesite": 20, "mossy_stone_bricks": 22, "cracked_stone_bricks": 12}       # fachada
PISO = {"spruce_planks": 75, "dark_oak_planks": 25}
VIDRO, VIDRACA = "light_blue_stained_glass", "light_blue_stained_glass_pane"
CAIXILHO = "glass_pane"                      # vidro claro da casa: as estantes aparecem
# corpo da casa (u0, u1) e da ala; frente do andar de cima (balanço) e do térreo
CASA_U, ALA_U = (11, 21), (21, 27)
V_ALTO, V_BAIXO, V_FUNDO, V_ALA = 10, 12, 22, 11
ALTO_CASA, ALTO_ALA = S + 4, S + 1          # onde o telhado encontra a parede


class Casa(A.Grade):
    def __init__(self):
        super().__init__(NOME, W, H, D, 1540)
        self.m = {}

    def barril(self, u, y, v, face=1):
        self.set(u, y, v, "barrel", facing_direction=face, open_bit=False)

    def vela(self, u, y, v, n=2):
        self.set(u, y, v, "candle", candles=n, lit=True)

    def tora(self, u, y, v, eixo="y", b="dark_oak_log"):
        self.set(u, y, v, b, pillar_axis=eixo)

    def tapete(self, u, y, v, cor="purple"):
        self.set(u, y, v, cor + "_carpet")

    def frascos(self, u, y, v):
        self.set(u, y, v, "brewing_stand", brewing_stand_slot_a_bit=True, brewing_stand_slot_b_bit=True, brewing_stand_slot_c_bit=self.r.random() < .5)


# ====================================================================== terreno e riacho
def borda(u, v, y):
    """1 = beira da base; a saia alarga para baixo e é irregular"""
    q = (abs(u - 16.5) / 17.2) ** 3.2 + (abs(v - 14.6) / 15.4) ** 3.2
    return q - (A.ruido(u, v, 3.0, 5) - .5) * .22 - (G - y) * .09


def dentro_base(u, v, y=G):
    return 0 <= u < W and 0 <= v < D and borda(u, v, y) <= 1.0


def e_agua(u, v):
    if 8 <= u <= 10 and 6 <= v <= 9:
        return False
    q = (1 <= u <= 19 and 1 <= v <= 5) or (1 <= u <= 7 and 1 <= v <= 9) or (1 <= u <= 2 and 9 <= v <= 13) \
        or (18 <= u <= 27 and 2 <= v <= 11) or (28 <= u <= 30 and 9 <= v <= 11)
    if not q or not dentro_base(u, v):
        return False
    if not all(dentro_base(u + a, v + b) for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1))):
        return False
    return not (v in (5, 9) and A.ruido(u, v, 2.0, 9) > .66 and u < 17)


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
    for u in range(W):                              # pedras da margem
        for v in range(D):
            if c.get(u, G, v) in (None, "water", "air"):
                continue
            if any(e_agua(u + a, v + b) for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                c.set(u, G, v, ROCHA)
                if c.r.random() < .55 and not (7 <= u <= 11):
                    c.set(u, G + 1, v, ROCHA if c.r.random() < .6 else "mossy_cobblestone_slab", )
                    if c.get(u, G + 1, v) == "mossy_cobblestone_slab":
                        c.slab(u, G + 1, v, "mossy_cobblestone_slab")
                    elif c.r.random() < .4:
                        c.set(u, G + 2, v, "moss_carpet")
    for u, v in ((4, 3), (15, 2), (20, 4), (26, 4), (19, 8), (27, 7), (2, 6), (17, 4)):      # pedras no leito
        if c.get(u, G, v) == "water":
            c.set(u, G, v, "mossy_cobblestone")
            c.slab(u, G + 1, v, "mossy_cobblestone_slab" if (u + v) % 2 else "cobbled_deepslate_slab")


def octo(du, dv):
    a, b = abs(du), abs(dv)
    return max(a, b, (a + b) * .70)


# ====================================================================== embasamento, escada, ponte
def embasamento(c):
    for u in range(W):
        for v in range(D):
            casa = CASA_U[0] <= u <= ALA_U[1] and V_BAIXO <= v <= V_FUNDO
            estufa = octo(u - 6, v - 16) <= 5.0
            terraco = 8 <= u <= 13 and 10 <= v <= 12
            if not (casa or estufa or terraco):
                continue
            for y in range(G + 1, F):
                c.set(u, y, v, PEDRA)
            c.set(u, F, v, PEDRA)
    # barranco em patamares na frente da estufa e nas quinas
    for u, v, h in ((2, 11, 3), (3, 10, 2), (4, 10, 2), (5, 10, 1), (2, 12, 2), (1, 14, 3), (1, 17, 2), (1, 19, 3), (4, 21, 2), (8, 22, 2),
                    (11, 9, 2), (12, 9, 1), (25, 23, 3), (26, 22, 2), (13, 23, 2), (19, 23, 3), (22, 23, 2)):
        for y in range(G, G + h + 1):
            c.set(u, y, v, ROCHA)
        c.set(u, G + h + 1, v, "moss_carpet")
    for k, v in enumerate((6, 7, 8, 9)):            # escada da margem ao terraço
        for u in (8, 9, 10):
            for y in range(G + 1, G + 1 + k):
                c.set(u, y, v, PEDRA)
            c.stair(u, G + 1 + k, v, "mossy_stone_brick_stairs" if (u + v) % 3 == 0 else "stone_brick_stairs", "+v")
            for y in range(G + 2 + k, G + 5 + k):
                c.set(u, y, v, "air")
        for u in (7, 11):
            for y in range(G, G + 2 + k):
                c.set(u, y, v, ROCHA)
    for v in range(0, 6):                            # ponte de tábuas
        for u in (8, 9, 10):
            if c.get(u, G, v) == "water":
                c.slab(u, G + 1, v, "spruce_slab" if u == 9 else "dark_oak_slab")
        for u in (7, 11):
            if v in (1, 5):
                for y in range(G - 1, G + 2):
                    c.tora(u, y, v)
                c.set(u, G + 2, v, "dark_oak_fence")
                c.set(u, G + 3, v, "soul_lantern" if v == 1 else "moss_carpet", **({"hanging": False} if v == 1 else {}))
    for u in (8, 9, 10):
        c.set(u, G, 0, "mossy_cobblestone")


# ====================================================================== estufa
def estufa(c):
    cu, cv, R = 6, 16, 5.0
    niveis = [(y, R) for y in range(F + 1, F + 7)] + [(F + 7, 5.0), (F + 8, 4.7), (F + 9, 4.1), (F + 10, 3.1), (F + 11, 1.8)]
    vol = set()
    for y, r in niveis:
        for u in range(cu - 5, cu + 6):
            for v in range(cv - 5, cv + 6):
                if octo(u - cu, v - cv) <= r:
                    vol.add((u, y, v))
    casca = set()
    for u, y, v in vol:
        fora = [(u + a, y + b, v + d) not in vol for a in (-1, 0, 1) for b in (0, 1) for d in (-1, 0, 1) if (a, b, d) != (0, 0, 0)]
        if any(fora):
            casca.add((u, y, v))
    for u, y, v in vol:
        du, dv = u - cu, v - cv
        if (u, y, v) not in casca:
            c.set(u, y, v, "air")
            continue
        sinal = lambda k: (k > 0) - (k < 0)
        na_linha = du == 0 or dv == 0 or abs(du) == abs(dv)
        nervura = na_linha and (y <= F + 9 or du == 0 or dv == 0)      # oito nervuras que se juntam no alto
        if y <= F + 5:                                     # corpo: montantes finos e caixilhos
            canto = (abs(du), abs(dv)) in ((5, 2), (2, 5), (5, 0), (0, 5))
            if canto:
                c.set(u, y, v, "dark_oak_fence")
            else:
                c.set(u, y, v, VIDRACA)
        elif y == F + 6:                                   # cinta
            c.set(u, y, v, "dark_oak_planks")
        else:
            c.set(u, y, v, "dark_oak_planks" if nervura else VIDRO)
    for u in range(cu - 6, cu + 6):                        # beiral da cinta
        for v in range(cv - 6, cv + 7):
            if R < octo(u - cu, v - cv) <= R + .9 and u < 11:
                c.slab(u, F + 6, v, "dark_oak_slab", cima=True)
    c.set(cu, F + 12, cv, "dark_oak_fence")                # o nó onde as nervuras se encontram
    for u in range(cu - 5, cu + 6):                        # piso
        for v in range(cv - 5, cv + 6):
            if octo(u - cu, v - cv) <= R:
                if (u, F + 1, v) in casca:
                    c.set(u, F, v, "stone_bricks")
                else:
                    passeio = (u in (7, 8) and v <= 16) or (v == 16 and u >= 7)
                    c.set(u, F, v, "dark_oak_planks" if passeio else {"moss_block": 60, "dirt_with_roots": 25, "podzol": 15})
    c.porta(8, F + 1, 11, "north")                         # porta do terraço
    for y in (F + 1, F + 2):
        c.set(8, y, 12, "air")
        for u in (10, 11):
            c.set(u, y, 16, "air")
    c.set(8, F + 3, 11, "dark_oak_planks")
    for u in (10, 11):
        c.set(u, F, 16, "dark_oak_planks")
    jardim(c, cu, cv, {(u, v) for u, y, v in vol if y == F + 1 and (u, y, v) not in casca})


def jardim(c, cu, cv, miolo):
    y = F + 1
    livre = {(u, v) for u in (7, 8) for v in range(12, 18)} | {(u, v) for u in range(7, 11) for v in (16, 17)} | {(10, 16)}

    def coral(u, v, alto, haste, chapeu, raio):
        for k in range(alto):
            c.set(u, y + k, v, haste)
        for a in range(-raio, raio + 1):
            for b in range(-raio, raio + 1):
                if abs(a) + abs(b) <= raio and (u + a, v + b) in miolo and (alto >= 3 or (u + a, v + b) not in livre):
                    c.set(u + a, y + alto, v + b, chapeu)
        if (u, v) in miolo:
            c.set(u, y + alto + 1, v, "pearlescent_froglight" if alto >= 3 else "amethyst_cluster",
                  **({"pillar_axis": "y"} if alto >= 3 else {"minecraft:block_face": "up"}))

    coral(4, 16, 4, "warped_stem", "purpur_block", 2)     # o grande, do meio
    coral(6, 19, 3, "prismarine", "warped_wart_block", 1)
    coral(3, 14, 2, "warped_stem", "purpur_block", 1)
    coral(5, 13, 3, "prismarine", "warped_wart_block", 1)
    coral(3, 19, 1, "warped_stem", "amethyst_block", 1)
    coral(9, 20, 3, "warped_stem", "purpur_block", 1)
    coral(10, 13, 2, "prismarine", "amethyst_block", 0)
    coral(9, 18, 1, "prismarine", "warped_wart_block", 0)
    for u, v, alto in ((2, 17, 4), (7, 20, 2), (2, 15, 1), (6, 15, 2), (6, 17, 1)):
        if (u, v) in miolo:
            for k in range(alto):
                c.set(u, y + k, v, "verdant_froglight" if k == alto - 1 else "prismarine")
            c.set(u, y + alto, v, "amethyst_cluster", **{"minecraft:block_face": "up"})
    for u, v in sorted(miolo):
        if (u, v) in livre or not c.vazio(u, y, v):
            continue
        c.set(u, y, v, c.r.choices(["warped_fungus", "warped_roots", "flowering_azalea", "allium", "crimson_roots", "azalea_leaves_flowered"],
                                   [4, 3, 3, 2, 2, 2])[0])
    for u, v in ((3, 15), (4, 19), (8, 20), (5, 14), (2, 16), (9, 13)):          # cipós de folha e luzes no alto
        if (u, v) in miolo:
            for k in (F + 7, F + 6):
                if c.vazio(u, k, v):
                    c.set(u, k, v, "azalea_leaves_flowered" if k == F + 6 else "azalea_leaves")
    for u, v, tipo in ((6, 16, "soul_lantern"), (8, 14, "lantern"), (4, 18, "soul_lantern")):
        if c.vazio(u, F + 7, v):
            yy = F + 8
            while c.vazio(u, yy, v):
                c.set(u, yy, v, "iron_chain", pillar_axis="y")
                yy += 1
            c.lanterna(u, F + 7, v, True, tipo)


# ====================================================================== paredes
def paredes(c):
    u0, u1 = CASA_U
    # térreo de pedra (casa + ala)
    for u in range(u0, ALA_U[1] + 1):
        for v in range(V_BAIXO, V_FUNDO + 1):
            beira = u in (u0, ALA_U[1]) or v in (V_BAIXO, V_FUNDO)
            c.set(u, F, v, PEDRA if beira else PISO)
            for y in range(F + 1, S):
                c.set(u, y, v, PEDRA if beira else "air")
    # andar de cima: avança 2 na frente
    for u in range(u0, u1 + 1):
        for v in range(V_ALTO, V_FUNDO + 1):
            beira = u in (u0, u1) or v in (V_ALTO, V_FUNDO)
            c.set(u, S, v, PISO)
            for y in range(S + 1, ALTO_CASA):
                c.set(u, y, v, CLARA if beira else "air")
            if beira:
                c.tora(u, S, v, "x" if v in (V_ALTO, V_FUNDO) else "z")
                c.tora(u, ALTO_CASA, v, "x" if v in (V_ALTO, V_FUNDO) else "z")
    for u in range(u1 + 1, ALA_U[1] + 1):
        for v in range(V_ALA, V_FUNDO + 1):
            beira = u == ALA_U[1] or v in (V_ALA, V_FUNDO)
            c.set(u, S, v, PISO)
            for y in range(S + 1, ALTO_ALA):
                c.set(u, y, v, CLARA if beira else "air")
            if beira:
                c.tora(u, S, v, "x" if v in (V_ALA, V_FUNDO) else "z")
                c.tora(u, ALTO_ALA, v, "x" if v in (V_ALA, V_FUNDO) else "z")
    # parede entre a casa e a ala: aberta só no fundo
    for v in range(V_BAIXO + 1, V_FUNDO):
        for y in range(F + 1, S + 4):
            if v in (18, 19, 20) and y in (F + 1, F + 2, F + 3) or v in (19, 20) and y in (S + 1, S + 2, S + 3):
                c.set(u1, y, v, "air")
            elif y != S:
                c.set(u1, y, v, CLARA if y < S + 3 else "dark_oak_planks")
    # montantes de canto
    for u, v, topo in ((u0, V_ALTO, ALTO_CASA), (u1, V_ALTO, ALTO_CASA), (u0, V_FUNDO, ALTO_CASA), (u1, V_FUNDO, ALTO_CASA)):
        for y in range(S, topo + 1):
            c.tora(u, y, v)
    for u, v in ((u0, V_BAIXO), (u1, V_BAIXO), (u0, V_FUNDO), (ALA_U[1], V_BAIXO), (ALA_U[1], V_FUNDO)):
        for y in range(F + 1, S):
            c.tora(u, y, v)
    for y in range(S, ALTO_ALA + 1):
        c.tora(ALA_U[1], y, V_ALA)
        c.tora(ALA_U[1], y, V_FUNDO)
    # balanço: viga, mísulas e escoras sob o andar de cima
    for u in range(u0, u1 + 1):
        c.tora(u, S, V_ALTO, "x")
    for u in (u0, 14, 18, u1):
        c.tora(u, S - 1, V_ALTO + 1, "z")
        c.stair(u, S - 2, V_ALTO + 1, "dark_oak_stairs", "+v", cima=True)
        c.stair(u, S - 1, V_ALTO, "dark_oak_stairs", "+v", cima=True)
    # fachada de cima: janelão de caixilho com duas divisões
    for u in range(13, 20):
        for y in range(S + 1, S + 4):
            c.set(u, y, V_ALTO, "dark_oak_fence" if u == 16 else CAIXILHO)
        c.slab(u, S, V_ALTO - 1, "stone_brick_slab", cima=True)
    # janelas laterais e do fundo
    for u, v, y, n in ((u0, 14, S + 2, 2), (u0, 15, S + 2, 2), (u0, 19, S + 2, 2), (14, V_FUNDO, S + 2, 2), (15, V_FUNDO, S + 2, 2),
                       (18, V_FUNDO, S + 2, 2), (ALA_U[1], 15, S + 1, 1), (ALA_U[1], 16, S + 1, 1), (13, V_FUNDO, F + 2, 2), (14, V_FUNDO, F + 2, 2),
                       (18, V_FUNDO, F + 2, 2), (19, V_FUNDO, F + 2, 2), (ALA_U[1], 14, F + 2, 2), (ALA_U[1], 15, F + 2, 2), (u0, 13, F + 2, 2),
                       (14, V_BAIXO, F + 2, 2), (15, V_BAIXO, F + 2, 2), (18, V_BAIXO, F + 2, 2), (19, V_BAIXO, F + 2, 2),
                       (23, V_ALA, S + 1, 1), (24, V_ALA, S + 1, 1), (25, V_ALA, S + 1, 1)):
        for k in range(n):
            c.set(u, y + k, v, CAIXILHO)
    # porta da frente, sob o balanço
    c.porta(12, F + 1, V_BAIXO, "north")
    c.tora(12, F + 3, V_BAIXO, "x")
    for y in (F + 1, F + 2):
        c.tora(13, y, V_BAIXO)
    c.porta(ALA_U[1], F + 1, 19, "west")
    c.tora(ALA_U[1], F + 3, 19, "z")


# ====================================================================== telhados
def agua(c, cu, meio, apoio, v0, v1, evita=lambda u, y, v: False, primeira=True):
    """duas águas 2:1, cumeeira da frente para o fundo. `apoio` = altura em que encontra a parede (d = meio-1).
    Nas pontas vai o beiral de madeira escura, 3 de altura para a linha ficar contínua."""
    base = apoio + 2 - 2 * 1                   # y do topo na coluna da parede = apoio + 2
    for d in range(meio + 1):
        topo = apoio + 2 + 2 * (meio - 1 - d)
        for u in {cu - d, cu + d}:
            alto = "+u" if u < cu else "-u"
            for v in range(v0, v1 + 1):
                ponta = v in (v0, v1)
                for y in ((topo, topo - 1) if ponta else (topo, topo - 1, topo - 2)):
                    if evita(u, y, v) or not (primeira or c.vazio(u, y, v)):
                        continue
                    if ponta:
                        c.set(u, y, v, "dark_oak_planks")
                        continue
                    musgo = A.ruido(u * 1.7 + y * .9, v * 1.2 + y, 3.0, 21)
                    fria = A.ruido(u + y, v * 1.5, 4.0, 22)
                    cheio, escada = ("mossy_stone_bricks", "mossy_stone_brick_stairs") if musgo > .66 else \
                        ("tuff_bricks", "tuff_brick_stairs") if fria > .68 else ("deepslate_tiles", "deepslate_tile_stairs")
                    if y == topo and d:
                        c.stair(u, y, v, escada, alto)
                    else:
                        c.set(u, y, v, cheio)
    pico = apoio + 2 + 2 * (meio - 1)
    for v in range(v0, v1 + 1):
        if not evita(cu, pico + 1, v):
            c.slab(cu, pico + 1, v, "dark_oak_slab" if v in (v0, v1) else "deepslate_tile_slab")
    return pico


def pontas(c, cu, meio, apoio, pico, frente, fundo):
    """as pontas curvas: no alto e nos dois pés do beiral"""
    for v, s, lado in ((frente, -1, "-v"), (fundo, 1, "+v")):
        c.set(cu, pico + 1, v, "dark_oak_planks")
        c.set(cu, pico + 1, v + s, "dark_oak_planks")
        c.stair(cu, pico + 2, v + s, "dark_oak_stairs", lado, cima=True)
    pe = apoio + 2 + 2 * (meio - 1 - meio)
    for u, k, lado in ((cu - meio, -1, "-u"), (cu + meio, 1, "+u")):
        if c.vazio(u + k, pe - 2, frente):
            c.set(u + k, pe - 2, frente, "dark_oak_planks")
            c.stair(u + k, pe - 1, frente, "dark_oak_stairs", lado)


def empena_fecha(c, cu, meio, apoio, v, ate_baixo):
    """o triângulo de pedra sob o beiral"""
    for d in range(meio):
        topo = apoio + 2 * (meio - 1 - d)
        for u in {cu - d, cu + d}:
            for y in range(ate_baixo, topo):
                c.set(u, y, v, CLARA)


def telhados(c):
    cu = (CASA_U[0] + CASA_U[1]) // 2                      # 16
    ca = (ALA_U[0] + ALA_U[1]) // 2                        # 24
    meio, meio_a = 6, 4
    ap, ap_a = ALTO_CASA, ALTO_ALA
    ala_dentro = lambda u, y, v: 22 <= u <= 26 and V_ALA < v < V_FUNDO and y < S + 4
    pico = agua(c, cu, meio, ap, V_ALTO - 1, V_FUNDO + 1, evita=ala_dentro)
    for v in (V_ALTO, V_FUNDO):
        empena_fecha(c, cu, meio, ap, v, ALTO_CASA + 1)
        # duas travessas de desenho simples: travessa, dois montantes e o postigo
        for u in range(cu - 3, cu + 4):
            c.tora(u, ap + 5, v, "x")
        for u in (cu - 2, cu + 2):
            for y in range(ap + 1, ap + 5):
                c.tora(u, y, v)
        for k in (1, 2, 3, 4):                                 # diagonais dos cantos
            c.set(cu - 5 + (k > 2), ap + k, v, "dark_oak_planks") if k in (1, 2) else c.set(cu - 4 + (k > 3), ap + k, v, "dark_oak_planks")
            c.set(cu + 5 - (k > 2), ap + k, v, "dark_oak_planks") if k in (1, 2) else c.set(cu + 4 - (k > 3), ap + k, v, "dark_oak_planks")
    for u in (cu - 1, cu, cu + 1):
        for y in (ap + 2, ap + 3):
            c.set(u, y, V_ALTO, "dark_oak_fence" if u == cu else CAIXILHO)
    c.slab(cu, ap + 4, V_ALTO - 1, "dark_oak_slab", cima=True)
    pontas(c, cu, meio, ap, pico, V_ALTO - 1, V_FUNDO + 1)
    # a ala: empena menor e mais baixa
    ocupado = lambda u, y, v: CASA_U[0] <= u <= CASA_U[1] and y < ap + 2 * (meio - 1 - abs(u - cu)) + 2 and V_ALTO <= v <= V_FUNDO
    pico_a = agua(c, ca, meio_a, ap_a, V_ALA - 1, V_FUNDO + 1, evita=ocupado, primeira=False)
    for v in (V_ALA, V_FUNDO):
        for d in range(meio_a):
            topo = ap_a + 2 * (meio_a - 1 - d)
            for u in {ca - d, ca + d}:
                for y in range(ALTO_ALA + 1, topo):
                    if not ocupado(u, y, v):
                        c.set(u, y, v, CLARA)
    for y in (ap_a + 1, ap_a + 2):
        c.set(ca - 1, y, V_ALA, CAIXILHO)
        c.set(ca + 1, y, V_ALA, CAIXILHO)
    for v, s, lado in ((V_ALA - 1, -1, "-v"),):
        c.set(ca, pico_a + 1, v, "dark_oak_planks")
        c.set(ca, pico_a + 1, v + s, "dark_oak_planks")
        c.stair(ca, pico_a + 2, v + s, "dark_oak_stairs", lado, cima=True)
    c.set(ALA_U[1] + 2, ap_a - 2, V_ALA - 1, "dark_oak_planks")
    c.stair(ALA_U[1] + 2, ap_a - 1, V_ALA - 1, "dark_oak_stairs", "+u")
    # forro do quarto (laje de baixo: nada nasce no sótão)
    for u in range(CASA_U[0] + 1, CASA_U[1]):
        for v in range(V_ALTO + 1, V_FUNDO):
            c.slab(u, S + 4, v, "spruce_slab")


def chamine(c):
    for y in range(F + 1, ALTO_CASA + 12):
        for u in (12, 13):
            c.set(u, y, 23, {"cobbled_deepslate": 45, "stone_bricks": 35, "mossy_cobblestone": 20})
    for y in range(G + 1, F + 1):
        for u in (12, 13):
            c.set(u, y, 23, ROCHA)
    topo = ALTO_CASA + 12
    for u in (12, 13):                       # a fumaça é partícula: nada de fogo à mostra no alto
        c.set(u, topo, 23, "stone_brick_wall")
    c.m["fumaca_casa"] = (12, topo + 1, 23)


def hera(c):
    for u, v, y0, n in ((11, 9, ALTO_CASA - 1, 4), (21, 9, ALTO_CASA - 2, 3), (13, 11, F + 3, 3), (10, 21, S + 2, 4), (17, 23, S + 3, 4),
                        (28, 14, S, 3), (28, 21, S + 1, 4), (20, 11, S - 2, 2)):
        for k in range(n):
            if c.vazio(u, y0 - k, v) and c.tem_vizinho(u, y0 - k, v):
                c.set(u, y0 - k, v, "azalea_leaves" if k % 3 else "azalea_leaves_flowered")


def lampioes(c):
    """poucos pontos fortes: correntes nas pontas dos beirais e um lampião em cada quina da frente"""
    def pende(u, v, n, tipo):
        y = max((y for y in range(H - 1, F, -1) if not c.vazio(u, y, v)), default=None)
        if y is None:
            return
        for k in range(1, n):
            c.set(u, y - k, v, "iron_chain", pillar_axis="y")
        c.lanterna(u, y - n, v, True, tipo)
    pende(12, 9, 5, "soul_lantern")
    pende(20, 9, 5, "soul_lantern")
    pende(26, 11, 3, "soul_lantern")
    for u, tipo in ((11, "lantern"), (21, "lantern")):
        c.set(u, S - 2, V_ALTO, "iron_chain", pillar_axis="y")
        c.lanterna(u, S - 3, V_ALTO, True, tipo)


# ====================================================================== interior
def escadas_de_dentro(c):
    for k, v in enumerate(range(14, 19)):                  # sobe na ala
        for u in (25, 26):
            for y in range(F + 1, F + 1 + k):
                c.set(u, y, v, "dark_oak_planks")
            c.stair(u, F + 1 + k, v, "spruce_stairs", "+v")
            for y in range(F + 2 + k, min(F + 6 + k, S + 4)):
                c.set(u, y, v, "air")
    for u in (25, 26):
        for y in (S + 1, S + 2):
            c.set(u, y, 19, "air")
    for v in range(14, 18):
        c.set(24, S + 1, v, "dark_oak_fence")
    for k, v in enumerate((14, 15, 16)):                   # desce ao porão
        for u in (22, 23):
            c.set(u, F, v, "air")
            c.stair(u, F - 1 - k, v, "stone_brick_stairs", "-v")
            for y in range(F - k, F + 1):
                c.set(u, y, v, "air")


def terreo(c):
    y = F + 1
    c.set(16, y, 16, "cauldron", cauldron_liquid="water", fill_level=6)
    # tapete: um círculo de ritual desenhado (anel roxo, losango magenta em volta do caldeirão)
    for b, linha in enumerate(("..PPP..", ".P...P.", "P..M..P", "P.M.M.P", "P..M..P", ".P...P.", "..PPP..")):
        for a, ch in enumerate(linha):
            if ch != ".":
                c.tapete(13 + a, y, 13 + b, "purple" if ch == "P" else "magenta")
    # bancada de alquimia comprida na parede esquerda
    for v, o in zip(range(14, 22), ("barrel", "crafting_table", "smoker", "cauldron", "barrel", "smithing_table", "barrel", "barrel")):
        if o == "barrel":
            c.barril(12, y, v)
        elif o == "smoker":
            c.set(12, y, v, o, **{"minecraft:cardinal_direction": "west"})
        elif o == "cauldron":
            c.set(12, y, v, o, cauldron_liquid="water", fill_level=3)
        else:
            c.set(12, y, v, o)
        if o != "cauldron":
            if v % 2:
                c.frascos(12, y + 1, v)
            elif v % 4 == 0:
                c.vela(12, y + 1, v, 3)
            else:
                c.set(12, y + 1, v, "flower_pot")
        c.slab(12, y + 2, v, "dark_oak_slab", cima=True)
        if v % 2 == 0:
            c.frascos(12, y + 3, v)
    # parede do fundo: estantes e prateleiras de frascos
    for u in range(13, 21):
        c.set(u, y, 21, "bookshelf")
        c.slab(u, y + 2, 21, "spruce_slab", cima=True)
        if u % 2:
            c.frascos(u, y + 1, 21)
        else:
            c.set(u, y + 1, 21, "decorated_pot")
    for u in (14, 17):
        c.set(u, y + 3, 21, "bookshelf")
    # balcão da loja perto da porta
    for u in (17, 18, 19):
        c.barril(u, y, 13)
    c.vela(17, y + 1, 13)
    c.frascos(19, y + 1, 13)
    c.set(20, y, 13, "lectern", **{"minecraft:cardinal_direction": "north"})
    c.set(20, y, 17, "enchanting_table")
    # vigas com ervas penduradas e luz
    for v in (13, 19):
        for u in range(12, 21):
            c.tora(u, S - 1, v, "x", "stripped_dark_oak_log")
    for u, v in ((13, 13), (15, 13), (14, 19), (18, 19), (19, 19), (13, 19), (20, 19)):
        c.set(u, S - 2, v, "hanging_roots")
    for u, v, t in ((14, 13, "lantern"), (18, 13, "lantern"), (16, 19, "soul_lantern"), (12, 19, "lantern"), (20, 19, "lantern")):
        c.lanterna(u, S - 2, v, True, t)
    c.lanterna(24, S - 1, 20, True)


def quarto(c):
    y = S + 1
    # cama encostada na parede do fundo, criado-mudo e tapete
    for v, cabeca in ((20, False), (21, True)):
        c.set(13, y, v, "bed", direction=0, head_piece_bit=cabeca, occupied_bit=False)
    c.barril(12, y, 21)
    c.vela(12, y + 1, 21, 1)
    c.barril(14, y, 21)
    c.lanterna(14, y + 1, 21, False, "soul_lantern")
    for u in (14, 15):
        for v in (18, 19, 20):
            c.tapete(u, y, v, "purple" if u == 14 and v == 19 else "blue")
    c.tapete(13, y, 19, "blue")
    c.bau(12, y, 17, "east", "quarto")
    # estantes: parede esquerda até o teto e parede do fundo
    for v in (12, 13):
        for k in range(3):
            c.set(12, y + k, v, "bookshelf")
    for u in (16, 17):
        for k in range(3):
            c.set(u, y + k, 21, "bookshelf")
    c.set(18, y, 21, "bookshelf")
    c.set(18, y + 1, 21, "decorated_pot")
    # escrivaninha com papéis, vela e cadeira
    for u in (18, 19, 20):
        c.slab(u, y, 16, "dark_oak_slab", cima=True)
    c.tapete(18, y + 1, 16, "white")
    c.tapete(19, y + 1, 16, "white")
    c.vela(20, y + 1, 16, 2)
    c.stair(19, y, 17, "spruce_stairs", "+v")
    c.set(20, y, 15, "lectern", **{"minecraft:cardinal_direction": "west"})
    # o janelão: estantes de frascos acesas logo atrás do vidro
    for u in (13, 14, 18, 19):
        c.set(u, y, 11, "bookshelf")
        c.frascos(u, y + 1, 11)
        c.slab(u, y + 2, 11, "dark_oak_slab", cima=True)
    for u in (13, 19):
        c.vela(u, y + 3, 11, 3)
    for u in (14, 18):
        c.lanterna(u, y + 1 + 2, 11, False)
    # luneta apontada pela janela
    c.set(16, y, 12, "dark_oak_fence")
    c.set(16, y + 1, 12, "waxed_lightning_rod", facing_direction=2, powered_bit=False)
    # secador de ervas: dois postes, uma vara e os maços pendurados
    for v in (13, 17):
        for k in range(3):
            c.set(20, y + k, v, "dark_oak_fence")
    for v in (14, 15, 16):
        c.set(20, y + 2, v, "dark_oak_fence")
        c.set(20, y + 1, v, "hanging_roots")
    c.barril(20, y, 12)
    c.set(20, y + 1, 12, "flower_pot")
    # tapete do meio e poltrona de leitura com mesinha
    for u in range(15, 18):
        for v in range(14, 17):
            c.tapete(u, y, v, "green" if (u, v) == (16, 15) else "brown" if u == 16 or v == 15 else "green")
    c.stair(14, y, 15, "dark_oak_stairs", "-u")
    c.set(14, y, 14, "bookshelf")
    c.vela(14, y + 1, 14, 3)
    c.set(14, y, 16, "decorated_pot")
    # mesa de amostras ao pé da cama
    for u in (16, 17):
        c.slab(u, y, 19, "spruce_slab", cima=True)
    c.frascos(16, y + 1, 19)
    c.set(17, y + 1, 19, "flower_pot")
    for u, v, t in ((17, 13, "lantern"), (17, 19, "soul_lantern"), (13, 14, "lantern")):
        c.set(u, S + 4, v, "stripped_dark_oak_log", pillar_axis="x")
        c.lanterna(u, S + 3, v, True, t)
    # a ala: canto de secagem sobre a escada
    for u, v in ((22, 13), (23, 13), (22, 14)):
        c.barril(u, y, v)
    c.vela(22, y + 1, 13, 2)
    c.lanterna(23, y + 1, 13, False)
    c.set(26, y, 21, "composter")
    c.barril(25, y, 21)
    c.lanterna(25, y + 1, 21, False, "soul_lantern")
    c.lanterna(23, y, 17, False)
    for u, v in ((13, 20), (17, 20)):
        c.set(u, S + 4, v, "stripped_dark_oak_log", pillar_axis="x")
        c.lanterna(u, S + 3, v, True)


def porao(c):
    y = G + 1
    for u in range(CASA_U[0] + 1, ALA_U[1]):
        for v in range(V_BAIXO + 1, V_FUNDO):
            c.set(u, G, v, {"stone_bricks": 60, "cracked_stone_bricks": 15, "cobbled_deepslate": 25})
            if u in (22, 23) and 14 <= v <= 16:
                continue
            for k in range(G + 1, F):
                c.set(u, k, v, "air")
    c.porta(15, y, V_BAIXO, "north")
    for k in (y, y + 1):
        c.set(15, k, V_BAIXO - 1, "air")
    c.set(15, G, V_BAIXO - 1, "stone_bricks")
    c.slab(15, G + 3, V_BAIXO - 1, "stone_brick_slab", cima=True)
    for u in range(12, 17):                                   # barris deitados e em pé no fundo
        c.barril(u, y, 21, 2)
        if u % 2 == 0:
            c.barril(u, y + 1, 21, 2)
    for v in (19, 20):
        c.barril(12, y, v)
    c.barril(12, y + 1, 20)
    c.bau(17, y, 21, "north", "porao")
    for v in range(13, 18):                                   # prateleiras de frascos na esquerda
        c.set(12, y, v, "bookshelf")
        c.frascos(12, y + 1, v) if v % 2 else c.vela(12, y + 1, v, 2)
    for u in (18, 19):                                        # mesa de trabalho
        c.slab(u, y, 18, "dark_oak_slab", cima=True)
    c.set(17, y, 18, "crafting_table")
    c.frascos(18, y + 1, 18)
    c.vela(19, y + 1, 18, 3)
    # a fonte: a água da roda brota num tanque de pedra no chão
    for u in (18, 19, 20):
        c.set(u, G, 13, "water")
        c.set(u, G - 1, 13, "cobbled_deepslate")
        c.slab(u, y, 14, "mossy_cobblestone_slab") if u != 18 else None
    c.set(21, y, 13, "mossy_cobblestone")
    c.set(17, y, 13, "mossy_cobblestone")
    c.set(19, y + 1, 13, "iron_chain", pillar_axis="y")
    for u, v in ((20, 21), (21, 21), (20, 20)):               # pilha de barris e sacos à direita
        c.barril(u, y, v)
    c.barril(21, y + 1, 21)
    for u in (18, 19):
        c.set(u, y + 1, 21, "bookshelf")
        c.set(u, y, 21, "bookshelf")
        c.frascos(u, y + 2, 21)
    for u, v in ((14, 17), (15, 17)):                          # segunda bancada, de triturar
        c.slab(u, y, v, "spruce_slab", cima=True)
    c.set(14, y + 1, 17, "flower_pot")
    c.vela(15, y + 1, 17, 1)
    c.set(13, y, 19, "hay_block", pillar_axis="y")
    c.set(14, y, 19, "composter")
    c.set(21, y, 17, "cauldron", cauldron_liquid="water", fill_level=6)
    c.set(20, y, 18, "smithing_table")
    # o canto trancado
    for u in range(23, 27):
        c.set(u, y, 19, "iron_bars")
        c.set(u, y + 1, 19, "iron_bars")
        c.set(u, y + 2, 19, "iron_bars")
    for v in (20, 21):
        for k in range(3):
            c.set(23, y + k, v, "iron_bars")
    c.set(26, y, 21, "amethyst_block")
    c.set(26, y + 1, 21, "amethyst_cluster", **{"minecraft:block_face": "up"})
    c.set(25, y, 21, "skeleton_skull", facing_direction=1)
    c.lanterna(24, y, 20, False, "soul_lantern")
    for u, v, t in ((14, 15, "lantern"), (14, 19, "soul_lantern"), (19, 16, "lantern"), (20, 20, "soul_lantern"), (25, 14, "lantern"), (19, 13, "soul_lantern"), (16, 20, "lantern"), (22, 20, "lantern")):
        c.lanterna(u, F - 1, v, True, t)


# ====================================================================== roda d'água
def roda(c):
    cu, cy, v = 23, G + 3, 9
    pas = ()
    for du in range(-5, 6):                      # o vão da roda fica livre; pedra escura atrás
        for y in range(G + 1, cy + 6):
            for w in (v, v + 1):
                if c.get(cu + du, y, w) not in (None, "air") and math.hypot(du, y - cy) <= 5.4:
                    c.set(cu + du, y, w, "air")
    for du in range(-5, 6):
        for y in range(G, V_BAIXO and S - 1):
            if c.get(cu + du, y, V_BAIXO) not in (None, "air", "water") and y < S - 1:
                if math.hypot(du, y - cy) <= 6:
                    c.set(cu + du, y, V_BAIXO, {"andesite": 40, "stone_bricks": 40, "mossy_stone_bricks": 20})
    aro = {(a, b) for a in range(-4, 5) for b in range(-4, 5) if 3.15 <= math.hypot(a, b) <= 4.3}
    for du, dy in aro:
        c.set(cu + du, cy + dy, v, "dark_oak_planks")
        c.set(cu + du, cy + dy, v + 1, "dark_oak_planks")
    for k in (1, 2, 3):
        for du, dy in ((k, 0), (-k, 0), (0, k), (0, -k)):
            c.set(cu + du, cy + dy, v, "stripped_spruce_log", pillar_axis="x" if dy == 0 else "y")
    for du, dy in ((5, 0), (-5, 0), (0, 5), (0, -5), (4, 2), (-4, 2), (4, -2), (-4, -2), (2, 4), (-2, 4), (2, -4), (-2, -4)):
        if abs(du) == 4 and abs(dy) == 2 or abs(du) == 2:
            if cy + dy > G:
                c.slab(cu + du, cy + dy, v, "dark_oak_slab", cima=dy < 0)
        else:
            c.set(cu + du, cy + dy, v, "spruce_planks")
            c.set(cu + du, cy + dy, v + 1, "spruce_planks")
    for w in (v - 1, v, v + 1, v + 2, V_BAIXO):
        c.tora(cu, cy, w, "z")
    # mancal de pedra que segura o eixo
    c.set(cu, cy - 1, V_BAIXO - 1, "stone_brick_wall")


def queda(c):
    """queda d'água contida: a fonte fica numa boca de pedra sob o deque e cai no riacho"""
    u, y0 = 29, F - 1
    for a, b, d in ((-1, 0, 0), (1, 0, 0), (0, -1, 0), (0, 0, 1), (-1, -1, 0), (1, -1, 0), (-1, 1, 0), (1, 1, 0), (0, 1, 0)):
        c.set(u + a, y0 + b, 12 + d, ROCHA)
    c.set(u, y0, 12, "water")
    x = W - 1 - u
    c.g.set(x, y0, 11, "water", liquid_depth=1)
    for y in range(G + 1, y0):
        c.g.set(x, y, 11, "water", liquid_depth=8)
        c.set(u, y, 12, ROCHA)
        for a in (-1, 1):
            c.set(u + a, y, 12, ROCHA)
    c.set(u, G, 11, "water")
    c.set(u, G - 1, 11, "cobbled_deepslate")
    c.m["queda"] = (u, G + 1, 11)


# ====================================================================== alambique e plataforma
CORPO, CINTA = "waxed_copper", "waxed_chiseled_copper"


def disco(c, cu, cv, y, r, b):
    for u in range(cu - 3, cu + 4):
        for v in range(cv - 3, cv + 4):
            if math.hypot(u - cu, v - cv) <= r:
                c.set(u, y, v, b)


def alambique(c):
    cu, cv = 31, 15
    for u in range(28, 34):                                     # deque de madeira escura
        for v in range(12, 21):
            if u == 33 and v in (12, 20):
                continue
            c.set(u, F, v, "dark_oak_planks")
            for y in range(F + 1, F + 5):
                c.set(u, y, v, "air")
    for u, v in ((28, 12), (33, 13), (33, 19), (28, 20), (31, 20)):
        for y in range(G, F):
            c.tora(u, y, v)
    for u in range(28, 34):
        for v in (12, 20):
            if c.get(u, F, v):
                c.set(u, F + 1, v, "iron_bars")
    for v in range(13, 20):
        c.set(33, F + 1, v, "iron_bars")
    # fornalha sob o deque
    for y in range(G + 1, F):
        disco(c, cu, cv, y, 1.6, {"brick_block": 50, "waxed_exposed_copper": 50})
    c.set(cu, G + 1, cv - 2, "campfire", extinguished=False, **{"minecraft:cardinal_direction": "north"})
    disco(c, cu, cv, F, 1.6, CORPO)
    # bulbo
    disco(c, cu, cv, F + 1, 1.6, CORPO)
    disco(c, cu, cv, F + 2, 2.3, CORPO)
    disco(c, cu, cv, F + 3, 2.3, "raw_gold_block")
    disco(c, cu, cv, F + 4, 2.3, CORPO)
    disco(c, cu, cv, F + 5, 1.6, CORPO)
    # primeiro estágio: cilindro 3x3
    for y in range(F + 6, F + 9):
        disco(c, cu, cv, y, 1.5, CORPO if y != F + 7 else CINTA)
    disco(c, cu, cv, F + 9, 1.5, "raw_gold_block")
    for a, b, lado in ((2, 0, "-u"), (-2, 0, "+u"), (0, 2, "-v"), (0, -2, "+v")):
        c.stair(cu + a, F + 9, cv + b, "waxed_cut_copper_stairs", lado, cima=True)
    # segundo estágio: fino
    for y in range(F + 10, F + 13):
        disco(c, cu, cv, y, 1.0, CORPO if y != F + 11 else CINTA)
    disco(c, cu, cv, F + 13, 1.5, "raw_gold_block")
    # tampa em cone
    disco(c, cu, cv, F + 14, 1.0, CORPO)
    for a, b, lado in ((1, 1, "-u"), (-1, -1, "+u"), (-1, 1, "+u"), (1, -1, "-u")):
        c.stair(cu + a, F + 14, cv + b, "waxed_cut_copper_stairs", lado)
    c.set(cu, F + 15, cv, CORPO)
    for a, b, lado in ((1, 0, "-u"), (-1, 0, "+u"), (0, 1, "-v"), (0, -1, "+v")):
        c.stair(cu + a, F + 15, cv + b, "waxed_cut_copper_stairs", lado)
    c.slab(cu, F + 16, cv, "waxed_cut_copper_slab")
    c.m["fumaca_alambique"] = (cu, F + 17, cv)
    # escada em volta: sobe pelo fundo até o ombro do bulbo
    for u, y in ((28, F + 1), (29, F + 2), (30, F + 3), (31, F + 4)):
        for k in range(F + 1, y):
            c.set(u, k, 18, "dark_oak_planks")
        c.stair(u, y, 18, "dark_oak_stairs", "+u")
        for k in range(y + 1, y + 4):
            c.set(u, k, 18, "air")
    for k in range(F + 1, F + 4):
        c.set(31, k, 18, "dark_oak_fence")
    c.set(32, F + 4, 18, "dark_oak_planks")
    c.set(32, F + 5, 18, "iron_bars")
    for u, v in ((29, 13), (33, 13), (29, 17), (33, 17)):
        for y in range(F + 1, F + 9):
            if c.vazio(u, y, v):
                c.set(u, y, v, "dark_oak_fence")
    for u in range(29, 34):
        for v in range(13, 18):
            if c.vazio(u, F + 9, v):
                c.slab(u, F + 9, v, "dark_oak_slab")
                if u in (29, 33) or v in (13, 17):
                    c.set(u, F + 10, v, "iron_bars")
    cano = "waxed_copper_bars"
    for v, alto, de, x in ((14, F + 13, 30, 27), (16, F + 10, 29, 28)):
        for u in range(x, de + 1):
            if c.vazio(u, alto, v):
                c.set(u, alto, v, cano)
        for y in range(alto - 1, F + 3, -1):
            if not c.vazio(x, y, v):
                break
            c.set(x, y, v, cano)
    # chaminé fina e alta ao lado, com capitel
    for y in range(F + 1, F + 16):
        c.set(33, y, 18, cano if y % 5 else CINTA)
    c.set(33, F + 16, 18, CINTA)
    c.set(32, F + 13, 18, cano)
    c.set(31, F + 13, 18, cano)
    for y in range(F + 4, F + 13):
        if c.vazio(31, y, 18):
            c.set(31, y, 18, cano)
    c.m["fumaca_alambique2"] = (33, F + 17, 18)
    for u, v in ((28, 12), (33, 17), (28, 20)):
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
    for v in (5, 6):
        for y in (G + 1, G + 2, G + 3):
            c.set(u0, y, v, "air")
        c.stair(u0, G + 1, v, "stone_brick_stairs", "+u")
        for u in range(18, u0):
            if c.get(u, G, v) == "water":
                c.slab(u, G + 1, v, "mossy_cobblestone_slab" if (u + v) % 3 else "cobbled_deepslate_slab")
            else:
                for y in (G + 1, G + 2, G + 3):
                    c.set(u, y, v, "air")


def mato(c):
    for _ in range(420):
        u, v = c.r.randrange(W), c.r.randrange(D)
        if c.get(u, G, v) in ("grass_block", "moss_block", "podzol") and c.vazio(u, G + 1, v) and not (7 <= u <= 17 and v < 12):
            c.set(u, G + 1, v, c.r.choices(["short_grass", "fern", "moss_carpet", "azalea"], [5, 3, 3, .6])[0])


# ====================================================================== montagem
def montar():
    c = Casa()
    terreno(c)
    embasamento(c)
    paredes(c)
    porao(c)
    terreo(c)
    telhados(c)
    escadas_de_dentro(c)
    quarto(c)
    chamine(c)
    estufa(c)
    roda(c)
    alambique(c)
    queda(c)
    canteiro(c)
    hera(c)
    lampioes(c)
    mato(c)
    A.abrir_ar(c, dentro_base, G + 1, G + 4)
    A.ligar(c)
    c.m.update(entrada=(9, G + 1, 0), porta=(12, F + 1, 12), porta_porao=(15, G + 1, 12), porta_estufa=(8, F + 1, 11),
               morador=(18, F + 1, 16), loja=(15, F + 1, 13), licao=(14, F + 1, 14, 18, F + 3, 18),
               caldeirao=(16, F + 1, 16), estufa=(8, F + 1, 15), plataforma=(28, F + 1, 15), passarela=(31, F + 5, 17),
               quarto=(16, S + 1, 18), porao=(18, G + 1, 16), canteiro=(29, G + 2, 5))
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
    for nome, (u, v) in {"baú do quarto": (13, 17), "baú do porão": (17, 20), "canteiro": (29, 5)}.items():
        if not any((a, b) == (u, v) for a, _, b in alc):
            print("ERRO sem caminho até", nome, (u, v))
            erros += 1
    u0, y0, v0, u1, y1, v1 = m["licao"]
    ocup = [(u, y, v, c.get(u, y, v)) for u in range(u0, u1 + 1) for y in range(y0, y1 + 1) for v in range(v0, v1 + 1)
            if c.get(u, y, v) not in (None, "air") and not c.get(u, y, v).endswith("carpet") and (u, y, v) != m["caldeirao"]]
    print("lição 5x5: ocupados", len(ocup), ocup[:6])
    erros += len(ocup)
    caixas = [(12, G + 1, 13, 26, F - 1, 21), (12, F + 1, 13, 26, S - 1, 21), (12, S + 1, 11, 20, S + 3, 21), (22, S + 1, 13, 26, S + 3, 21),
              (2, F + 1, 13, 10, F + 6, 20)]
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
        "espuma": [rel(m["queda"]), rel((23, G + 1, 9))],
        "luzes": [{**rel(p), "cor": cor} for p, cor in (
            ((4, F + 4, 16), "violeta"), ((6, F + 3, 19), "verde_agua"), ((5, F + 3, 13), "verde_agua"), ((9, F + 4, 20), "violeta"),
            ((16, F + 2, 16), "verde_agua"), ((16, S + 2, 11), "ambar"), ((31, F + 4, 12), "ambar"), ((23, G + 1, 8), "espuma"))],
    }
    (VIL / f"{NOME}_marcos.json").write_text(json.dumps(marcos, indent=1, ensure_ascii=False) + "\n")
    A.gravar_layout(NOME, lay, 19)
    A.resumo(c, NOME, pecas)
    print("RESULTADO:", "OK" if not erros else f"{erros} ERRO(S)")
    return erros


if __name__ == "__main__":
    sys.exit(1 if exportar() else 0)
