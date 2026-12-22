"""Cripta Afundada (docs/concept/ref_raw/estr_cripta_afundada_1.webp): mausoléu de tijolo de barro inclinado,
agarrado por raízes de mangue, arco rachado, lápides tortas, lanternas de alma e água parada rasa.
Rodar: /usr/bin/python3 art/vilas/cripta_afundada.py
"""
import math, random, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from masmorra_comum import *

TIJOLO = {"mud_bricks": 5, "packed_mud": 1, "brick_block": 2}
SOMBRA = {"mud_bricks": 2, "packed_mud": 1, "deepslate_bricks": 1}
PEDRA = {"mossy_stone_bricks": 3, "stone_bricks": 2, "tuff_bricks": 2, "mossy_cobblestone": 1}
RAIZ = {"mangrove_wood": 4, "dark_oak_wood": 1, "muddy_mangrove_roots": 1}
LAMA = {"mud": 4, "muddy_mangrove_roots": 1, "moss_block": 2}
ESCADAS = ["mossy_stone_brick_stairs", "stone_brick_stairs", "mossy_cobblestone_stairs"]


def folha_m(b, x, y, z):
    if all(0 <= q < s for q, s in zip((x, y, z), b.size)) and (x, y, z) not in b.b:
        b.set(x, y, z, "mangrove_leaves", persistent_bit=True)


def agua(b, x, y, z):
    """fonte parada de 1 de fundo; quem chama garante as bordas cheias"""
    b.set(x, y - 1, z, "mud")
    b.set(x, y, z, "water", liquid_depth=0)


def lapide(b, r, x, y, z, lado):
    """lápide torta: pé no chão, corpo e topo deslocado para um lado"""
    put(b, x, y, z, pick(r, PEDRA))
    put(b, x, y + 1, z, pick(r, {"stone_bricks": 1, "polished_andesite": 2, "andesite": 1}))
    b.stair(x, y + 2, z, "stone_brick_stairs", lado)
    dx = 1 if lado == "e" else -1
    put(b, x - dx, y + 1, z, "stone_brick_wall")


def lanterna(b, r, x, y, z):
    put(b, x, y, z, pick(r, {"mossy_cobblestone": 1, "mangrove_roots": 1}))
    b.set(x, y + 1, z, "soul_lantern", hanging=False)


def mausoleu():
    r = random.Random(71)
    b = Build("cripta_afundada_mausoleu", 31, 32, 31)
    cx, cz = 15, 15
    zp = cz - 8
    for x in range(31):
        for z in range(31):
            if math.hypot((x - cx) / 16, (z - 14) / 16.5) <= 1 + r.uniform(-.06, .06):
                b.set(x, G, z, pick(r, LAMA))
    # água parada rasa dos dois lados do caminho (borda cheia em volta, nunca a partir de z = zp)
    for x in range(1, 30):
        for z in range(1, 27):
            if (abs(x - cx) < 4 if z < zp else abs(x - cx) < 13) or (abs(x - cx) < 6 and zp - 6 < z < zp):
                continue
            if b.get(x, G, z) is None or math.sin(x * .8 + z * .5) + math.sin(z * 1.3 - x * .4) > 1.35:
                continue
            if all(b.get(x + i, G, z + k) is not None for i, k in LADOS.values()):
                agua(b, x, G, z)

    incl = lambda dx: round(dx * .25)                   # lado +x mais alto
    desvio = lambda y: round(max(0, y - G) * .22)      # topo caindo para -x

    def bloco(dx, h, z, m, **st):
        """coloca no referencial inclinado; h = altura acima do chão"""
        y = G + h + incl(dx)
        if y <= G:
            return
        put(b, cx + dx - desvio(G + h), y, z, m, **st)

    def coluna(dx, z, h0, h1, pesos):
        for h in range(h0, h1 + 1):
            bloco(dx, h, z, pick(r, pesos))

    # corpo: paredes de tijolo, embasamento de pedra e preenchimento até o chão
    for dx in range(-8, 9):
        for z in range(zp, zp + 11):
            coluna(dx, z, 1, 11, TIJOLO if z == zp else SOMBRA)
            for y in range(G + 1, G + 1 + incl(dx)):
                put(b, cx + dx, y, z, pick(r, PEDRA))
    # pilastras de pedra nas quinas e ladeando a porta
    for dx in (-8, -7, -4, 4, 7, 8):
        coluna(dx, zp - 1, 1, 11, PEDRA)
    for dx in (-8, -7, 7, 8):
        for h in (1, 2, 3):
            bloco(dx, h, zp - 2, "chiseled_tuff_bricks" if h == 2 and abs(dx) == 7 else pick(r, PEDRA))
    # vãos quebrados no tijolo
    for dx, h in ((-6, 4), (-6, 5), (-5, 5), (6, 3), (6, 4), (5, 8), (-5, 8)):
        bloco(dx, h, zp, "black_concrete")
    # entablamento e frontão escalonado
    for dx in range(-9, 10):
        bloco(dx, 11, zp - 1, pick(r, PEDRA))
        bloco(dx, 12, zp - 1, pick(r, PEDRA))
        bloco(dx, 10, zp - 2, r.choice(ESCADAS), weirdo_direction=2, upside_down_bit=True)
        bloco(dx, 12, zp - 2, r.choice(ESCADAS), weirdo_direction=2, upside_down_bit=False)
        for z in range(zp, zp + 11):
            bloco(dx, 12, z, pick(r, PEDRA if abs(dx) > 7 else SOMBRA))
    for dx in range(-7, 8):
        topo = 19 - abs(dx) * 6 // 7
        for z in range(zp, zp + 10):
            coluna(dx, z, 13, topo, TIJOLO if z == zp else SOMBRA)
            bloco(dx, topo + 1, z, pick(r, PEDRA))
        bloco(dx, topo + 1, zp - 1, pick(r, PEDRA))
        bloco(dx, topo, zp - 1, pick(r, PEDRA))
        if dx % 2 == 0:
            bloco(dx, topo + 2, zp - 1, "mossy_stone_brick_slab")
    for dx in (-3, -2, 2, 3):                           # janelas cegas do frontão
        for h in (14, 15):
            bloco(dx, h, zp, "black_concrete")
    # arco da porta em pedra clara, rachado
    claro = {"polished_andesite": 2, "stone_bricks": 2, "mossy_stone_bricks": 1, "cracked_stone_bricks": 2}
    for dx in range(-3, 4):
        for h in range(1, 11 - max(0, abs(dx) - 1)):
            put(b, cx + dx, G + h, zp - 1, pick(r, claro))
    for dx in (-3, -2, -1, 0, 1, 2, 3):
        put(b, cx + dx, G + 11 - max(0, abs(dx) - 1), zp - 2, r.choice(ESCADAS), weirdo_direction=2, upside_down_bit=False)
    for s_ in (-1, 1):
        for h in range(1, 7):
            put(b, cx + s_ * 3, G + h, zp - 2, pick(r, claro))
    for dx, h in ((0, 8), (0, 9), (1, 7), (3, 2), (3, 3), (-2, 4), (-2, 5)):
        b.set(cx + dx, G + h, zp - 1, "black_concrete")
    # balaustradas inclinadas que sobem até a porta
    for s in (-1, 1):
        for i, h in enumerate((1, 1, 2, 3)):
            z = zp - 5 + i
            for dx in (3, 4):
                for y in range(G, G + h):
                    b.set(cx + s * dx, y, z, pick(r, PEDRA))
                b.stair(cx + s * dx, G + h, z, r.choice(ESCADAS), "s")
    for z in range(0, zp):                              # degraus gastos no caminho
        for dx in range(-2, 3):
            b.set(cx + dx, G, z, pick(r, {"mossy_stone_bricks": 2, "stone_bricks": 1, "tuff_bricks": 1, "mud": 1} if z < zp - 5 else PEDRA))

    # raízes de mangue agarrando o mausoléu
    def raiz(pontos, z, grosso=True):
        for (x0, h0), (x1, h1) in zip(pontos, pontos[1:]):
            n = max(abs(x1 - x0), abs(h1 - h0))
            for i in range(n + 1):
                dx, h = round(x0 + (x1 - x0) * i / n), round(h0 + (h1 - h0) * i / n)
                for a, c in ((0, 0), (1, 0), (0, -1)) if grosso else ((0, 0), (0, -1)):
                    bloco(dx + a, h + c, z, pick(r, RAIZ))
    raiz([(-11, 1), (-9, 6), (-7, 10), (-7, 15), (-5, 20), (-5, 23)], zp - 2)
    raiz([(10, 1), (9, 5), (9, 12), (6, 16), (6, 22)], zp - 2)
    raiz([(12, 0), (8, 3), (6, 1)], zp - 3, False)
    raiz([(-12, 1), (-8, 3), (-6, 1)], zp - 3, False)
    raiz([(9, 13), (4, 17), (0, 19)], zp + 3)
    raiz([(-9, 9), (-9, 14), (-3, 19)], zp + 6)
    for s in (-1, 1):                                   # pés das raízes até o chão
        for dx in (9, 10, 11):
            for y in range(G, G + 3 + incl(s * dx)):
                if vazio(b, cx + s * dx, y, zp - 2):
                    b.set(cx + s * dx, y, zp - 2, "mangrove_roots" if y > G else "muddy_mangrove_roots")
    # tufos de folhas e correntes
    for dx, h, z in ((-6, 21, zp), (-4, 23, zp - 1), (6, 22, zp), (7, 19, zp + 1), (5, 17, zp - 2), (-7, 13, zp - 2), (0, 21, zp + 4)):
        for i in range(-2, 3):
            for k in range(-1, 2):
                for j in (-1, 0, 1):
                    if abs(i) + abs(k) + abs(j) <= 2:
                        x, y = cx + dx + i - desvio(G + h), G + h + j + incl(dx)
                        if any(cheio(b.get(x + a, y + c, z + k + e)) for a, c, e in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))):
                            folha_m(b, x, y, z + k)
    for dx, n in ((-9, 6), (-8, 4)):
        x, y = cx + dx - desvio(G + 10), G + 10 + incl(dx) - 1
        put(b, x, y + 1, zp - 2, "mud_bricks")
        for i in range(n):
            if y - i > G and vazio(b, x, y - i, zp - 2):
                b.set(x, y - i, zp - 2, "iron_chain", pillar_axis="y")
            else:
                break
    # lápides tortas e lanternas de alma
    for x, z, lado in ((5, 3, "e"), (25, 2, "w"), (9, 1, "w"), (22, 4, "e"), (3, 6, "w"), (27, 5, "e")):
        for q in range(x - 1, x + 2):
            b.set(q, G - 1, z, "mud"); b.set(q, G, z, pick(r, LAMA))
        lapide(b, r, x, G + 1, z, lado)
    for x, z in ((8, 3), (23, 2), (3, 2), (27, 2), (10, 5), (20, 5)):
        lanterna(b, r, x, G, z)
    for x in range(1, 30):
        for z in range(1, zp):
            if b.get(x, G, z) == "minecraft:water" and r.random() < .1 and vazio(b, x, G + 1, z):
                b.set(x, G + 1, z, "waterlily")

    # escadaria interna
    poco(b, r, SOMBRA, {"mossy_stone_bricks": 2, "tuff_bricks": 2, "deepslate_tiles": 1}, "tuff_brick_stairs")
    for z in (zp - 2, zp - 1, zp):
        limpa(b, cx - 1, G + 1, z, cx + 1, G + 5, z)
        limpa(b, cx, G + 6, z, cx, G + 6, z)
        if z > zp - 2:                                  # umbrais: a porta tem 3 de largura
            for s_ in (-1, 1):
                for y in range(G + 1, G + 7):
                    b.set(cx + s_ * 2, y, z, pick(r, {"stone_bricks": 2, "cracked_stone_bricks": 1, "polished_andesite": 1}))
    for z in range(zp + 1, cz - 2):
        limpa(b, cx - 2, G + 1, z, cx + 2, G + 5, z)
        for s in (-1, 1):
            for y in range(G + 1, G + 6):
                b.set(cx + s * 3, y, z, pick(r, {"deepslate_bricks": 2, "tuff_bricks": 1}))
    caixa(b, r, cx - 2, G + 1, cz - 2, cx + 2, G + 5, cz - 2, {"black_concrete": 1})
    for s in (-1, 1):
        b.set(cx + s * 2, G - 1, cz - 3, "tuff_bricks")
        for y, z in ((G + 3, zp + 1), (3, cz - 3), (3, cz)):
            b.set(cx + s * 3, y, z, "verdant_froglight", pillar_axis="y")
    b.set(cx, 3, cz + 3, "verdant_froglight", pillar_axis="y")
    limpa(b, cx - 2, G + 1, 0, cx + 2, G + 4, zp - 3)
    cipos(b, r, 14, (0, G + 2, 0, 30, G + 24, zp - 1), 6, "s")
    cipos(b, r, 14, (0, G + 2, zp, 30, G + 24, 30), 5, "ew")
    for x in range(cx - 1, cx + 2):                     # nada pendurado na porta
        for y in range(G + 1, G + 5):
            for z in range(0, zp + 1):
                b.set(x, y, z, "air")
    for x in range(cx - 4, cx + 5):
        for y in range(G + 1, G + 12):
            for z in range(0, zp):
                if b.get(x, y, z) == "minecraft:vine":
                    del b.b[x, y, z]
    return finalizar(podar_chao(b))


def podar_chao(b):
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
        del b.b[p]
    return b


def arvore(nome="cripta_afundada_arvore", seed=72, h=18):
    """mangue de pântano: raízes abertas, tronco torto, copa caída com cipós"""
    r = random.Random(seed)
    b = Build(nome, 9, h + 5, 9)
    for dx, dz in ((-1, 0), (1, 0), (0, -1), (0, 1)):
        for i, y in ((3, 0), (3, 1), (2, 1), (2, 2), (1, 2), (1, 3)):
            b.set(4 + dx * i, y, 4 + dz * i, "mangrove_roots")
    x = 4
    for y in range(h):
        if y == h // 2:
            b.set(x, y, 4, "mangrove_wood")
            x += 1
        b.set(x, y, 4, "mangrove_wood")
    for y, k in ((h - 4, 2.6), (h - 3, 3.8), (h - 2, 4.4), (h - 1, 4.2), (h, 3), (h + 1, 1.6)):
        for a in range(9):
            for c in range(9):
                if math.hypot(a - x, c - 4) <= k + r.uniform(-.7, .4):
                    folha_m(b, a, y, c)
    folhas = [p for p, v in sorted(b.b.items()) if v[0].endswith("leaves")]
    r.shuffle(folhas)
    feitos = 0
    for a, y, c in folhas:
        for lado, (dx, dz) in (("s", (0, 1)), ("n", (0, -1)), ("e", (1, 0)), ("w", (-1, 0))):
            p = (a - dx, y, c - dz)
            if feitos < 22 and 0 <= p[0] < 9 and 0 <= p[2] < 9 and p not in b.b and (a, y - 1, c) not in b.b:
                cipo(b, *p, lado, r.randint(3, 10), ymin=3)
                feitos += 1
                break
    return podar(b)


def arvore_baixa():
    return arvore("cripta_afundada_arvore_baixa", 73, 12)


def tronco():
    """tronco morto quebrado"""
    b = Build("cripta_afundada_tronco", 5, 13, 5)
    r = random.Random(74)
    for y in range(12):
        b.set(2, y, 2, "stripped_dark_oak_wood" if y % 5 == 3 else "dark_oak_wood")
        if y < 8:
            b.set(3, y, 2, "mangrove_wood")
    for p in ((1, 0, 2), (2, 0, 1), (2, 0, 3), (4, 0, 2), (1, 1, 2), (1, 7, 2), (0, 7, 2), (0, 8, 2), (3, 9, 2), (4, 9, 2)):
        b.set(*p, "muddy_mangrove_roots" if p[1] < 2 else "dark_oak_wood")
    return b


def lago():
    """alagado com borda de lama, ninféias, lápides e lanternas (dy = -1: fundo, água no nível do chão)"""
    r = random.Random(75)
    b = Build("cripta_afundada_lago", 13, 5, 9)
    for x in range(13):
        for z in range(9):
            b.set(x, 0, z, "mud")
            if ((x - 6) / 6) ** 2 + ((z - 4) / 4) ** 2 <= 1 + r.uniform(-.12, .08) and 0 < x < 12 and 0 < z < 8:
                agua(b, x, 1, z)
            else:
                b.set(x, 1, z, pick(r, LAMA))
    for x, z in ((3, 4), (7, 6), (9, 2), (2, 3)):
        b.set(x, 2, z, "waterlily")
    lanterna(b, r, 5, 1, 3)
    lapide(b, r, 9, 1, 5, "e")
    lapide(b, r, 3, 1, 6, "w")
    return b


TUDO = [mausoleu, arvore, arvore_baixa, tronco, lago]
# (id, dx, dz, facing, dy)
PROPS = [("cripta_afundada_arvore", -20, -8, 0, 0), ("cripta_afundada_arvore", 20, -6, 1, 0), ("cripta_afundada_arvore_baixa", -20, 4, 2, 0),
         ("cripta_afundada_arvore_baixa", 20, 6, 3, 0), ("cripta_afundada_arvore", -20, 16, 2, 0), ("cripta_afundada_arvore", 20, 17, 0, 0),
         ("cripta_afundada_arvore", -8, 20, 3, 0), ("cripta_afundada_arvore", 8, 20, 1, 0), ("cripta_afundada_tronco", 0, 19, 0, 0),
         ("cripta_afundada_lago", -10, -20, 0, -1), ("cripta_afundada_lago", 10, -20, 2, -1),
         ("cripta_afundada_tronco", -19, -18, 1, 0), ("cripta_afundada_tronco", 19, -18, 0, 0)]
SOLO = {"mud": 12, "moss_block": 2, "grass_block": 2, "muddy_mangrove_roots": 2}
TRILHA = [((-1, -23), (-1, -16), "tuff_bricks")]
NOTAS = "Mausoléu inclinado em -z, água parada rasa na frente, mangues em volta. Peça principal com dy -6 (poço no centro)."
GUARDAS = [(13, G + 1, 1), (17, G + 1, 1)]

if __name__ == "__main__":
    import cripta_afundada as mod
    sys.exit(0 if gerar(mod, "cripta_afundada", mod.mausoleu, PROPS, SOLO, TRILHA, NOTAS, GUARDAS, (0, 14, (26, 40, 46), 1)) else 1)
