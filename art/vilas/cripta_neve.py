"""Cripta de Neve (docs/concept/ref_raw/estr_cripta_neve_1.webp): portal de prismarinho numa encosta de neve,
dois guardiões congelados, espinhos de gelo e escadaria descendo com luz ciano.
Rodar: /usr/bin/python3 art/vilas/cripta_neve.py
"""
import math, random, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from masmorra_comum import *

NEVE = {"snow": 1}
GELO_AZUL = {"blue_ice": 4, "packed_ice": 3}
GELO = {"packed_ice": 6, "blue_ice": 1, "snow": 1}
ROCHA = {"deepslate": 5, "tuff": 2, "cobbled_deepslate": 2, "stone": 1}
MOLDURA = {"prismarine_bricks": 6, "prismarine": 3}
ESCURO = {"dark_prismarine": 1}
ESTATUA = {"deepslate_tiles": 5, "polished_deepslate": 3, "cobbled_deepslate": 2, "deepslate_bricks": 2}


def espinho(b, r, x, z, h, raio, pesos, y0=G + 1, leve=(0, 0)):
    """agulha de gelo afinando, com leve inclinação para fora e lascas"""
    ant = (0, 0)
    for i in range(h):
        k = raio * (1 - i / h) ** .75
        ox, oz = round(leve[0] * (i / h) ** 2), round(leve[1] * (i / h) ** 2)
        if (ox, oz) != ant:  # degrau da inclinação: liga ao andar de baixo
            put(b, x + ant[0], y0 + i, z + ant[1], "packed_ice")
            put(b, x + ox, y0 + i, z + ant[1], "packed_ice")
            ant = (ox, oz)
        for dx in range(-3, 4):
            for dz in range(-3, 4):
                if abs(dx) + abs(dz) * 1.2 <= k + .15:
                    # veios verticais: cada coluna tem um tom só
                    m = pick(random.Random((x + dx) * 37 + (z + dz) * 11), pesos)
                    put(b, x + ox + dx, y0 + i, z + oz + dz, "snow" if i == h - 1 and h > 4 else m)


def guardiao(b, r, cx, z):
    """cavaleiro de pedra escura com as mãos no punho de uma espada cravada; frente em -z"""
    y = G + 2
    caixa(b, r, cx - 3, G + 1, z - 1, cx + 3, G + 2, z + 2, {"packed_ice": 2, "snow": 2, "cobbled_deepslate": 1})
    m = lambda x0, y0, z0, x1, y1, z1: caixa(b, r, cx + x0, y + y0, z + z0, cx + x1, y + y1, z + z1, ESTATUA)
    caixa(b, r, cx - 3, y + 1, z - 1, cx + 3, y + 1, z + 2, {"cobbled_deepslate": 2, "packed_ice": 1, "snow": 1})
    m(-2, 2, 0, -1, 4, 1); m(1, 2, 0, 2, 4, 1)          # pernas
    m(-2, 5, 0, 2, 5, 1)                                 # cinturão
    m(-1, 6, 0, 1, 8, 1)                                 # peito estreito
    for s in (-1, 1):
        x = cx + s * 3
        m(s * 3, 7, 0, s * 3, 9, 0)                      # braços afastados do tronco
        m(min(s * 2, s * 4), 9, 0, max(s * 2, s * 4), 9, 1)  # ombreiras largas
        b.stair(cx + s * 2, y + 7, z - 1, "deepslate_tile_stairs", "e" if s < 0 else "w", top=True)  # antebraço
        b.stair(cx + s * 2, y + 5, z - 1, "cobbled_deepslate_stairs", "s")                           # escarcela
        b.stair(cx + s * 4, y + 10, z, "cobbled_deepslate_stairs", "w" if s > 0 else "e")
        put(b, x, y + 10, z, "snow")
        put(b, cx + s * 2, y + 10, z, "snow_layer", height=2)
        put(b, cx + s * 2, y + 1, z - 1, "cobbled_deepslate")
    b.set(cx, y + 7, z - 1, "polished_deepslate")        # punho
    b.set(cx - 1, y + 7, z - 1, "chiseled_deepslate")
    b.set(cx + 1, y + 7, z - 1, "chiseled_deepslate")
    b.set(cx, y + 8, z - 1, "deepslate_tile_wall")
    for i in range(2, 7):
        b.set(cx, y + i, z - 1, "prismarine_wall")       # lâmina
    b.set(cx, y + 1, z - 1, "packed_ice")
    m(-1, 9, 0, 1, 11, 1)                                # elmo
    b.set(cx, y + 10, z, "polished_blackstone")          # viseira
    b.set(cx - 1, y + 11, z - 1, "deepslate_tile_wall")
    b.set(cx + 1, y + 11, z - 1, "deepslate_tile_wall")
    b.stair(cx, y + 11, z - 1, "deepslate_tile_stairs", "s", top=True)
    m(0, 12, 0, 0, 12, 1)
    b.set(cx - 1, y + 12, z, "snow_layer", height=2)
    b.set(cx + 1, y + 12, z, "snow_layer", height=2)
    b.set(cx, y + 13, z, "snow_layer", height=1)


def portal():
    r = random.Random(41)
    b = Build("cripta_neve_portal", 31, 32, 31)
    cx, cz = 15, 15
    zp = cz - 8
    # chão nevado irregular
    for x in range(31):
        for z in range(31):
            if math.hypot((x - cx) / 16, (z - 12) / 17) <= 1 + r.uniform(-.08, .08):
                b.set(x, G, z, pick(r, {"snow": 9, "packed_ice": 2}))
    # encosta: morro de neve com rocha aparecendo, cumeeira em empena atrás do portal
    for x in range(31):
        for z in range(zp + 1, 31):
            dx = abs(x - cx)
            h = 19 - max(0, dx - 2) * 1.05 - max(0, z - 12) * .75 + r.choice([0, 0, 1])
            if z < zp + 3 and dx > 7:
                h -= 3
            h = int(min(h, 20))
            for y in range(G + 1, G + 1 + max(0, h)):
                topo = y >= G + h - 1
                faixa = math.sin(x * .7 + z * .45) + math.sin(y * .9 + x * .2)
                m = "snow" if topo or faixa > .9 else pick(r, ROCHA) if faixa < -.3 and dx > 6 else pick(r, GELO)
                b.set(x, y, z, m)
    # agulhas de gelo azul coladas ao portal (as mais altas) e espalhadas
    for s in (-1, 1):
        for dx, z, h, raio, lv in ((6, 7, 17, 1.6, 0), (7, 8, 23 if s < 0 else 21, 2.2, 1), (9, 9, 15, 2.0, 2),
                                   (11, 8, 11, 1.5, 1), (5, 9, 20 if s > 0 else 18, 1.2, 0), (13, 10, 17, 2.0, 1),
                                   (14, 6, 7, 1.4, 0), (10, 13, 19, 2.0, 1)):
            espinho(b, r, cx + s * dx, z, h, raio, GELO_AZUL if dx in (7, 9, 13) else GELO, leve=(s * lv, 0))
        espinho(b, r, cx + s * 13, 2, 4, 1.2, GELO_AZUL)
        espinho(b, r, cx + s * 4, 1, 3, .9, GELO)
    # moldura do portal: três anéis em profundidade
    for dx in range(-5, 6):
        a = abs(dx)
        for y in range(G + 1, G + 15):
            b.set(cx + dx, y, zp, pick(r, MOLDURA if a != 4 else ESCURO))
    for s in (-1, 1):
        for y in range(G + 1, G + 12):
            b.set(cx + s * 3, y, zp - 1, pick(r, MOLDURA))     # umbral saliente
            if y < G + 8:
                b.set(cx + s * 5, y, zp - 1, "dark_prismarine" if y % 3 == 0 else "prismarine_bricks")
        b.stair(cx + s * 4, G + 1, zp - 1, "prismarine_bricks_stairs", "w" if s > 0 else "e")
        b.set(cx + s * 3, G + 12, zp - 1, "dark_prismarine")
        b.stair(cx + s * 5, G + 8, zp - 1, "dark_prismarine_stairs", "s")
    for dx in range(-3, 4):                                    # verga em arco
        b.set(cx + dx, G + 11 + (abs(dx) < 3), zp - 1, "dark_prismarine")
        if abs(dx) == 2:
            b.stair(cx + dx, G + 11, zp - 1, "prismarine_bricks_stairs", "e" if dx > 0 else "w", top=True)
    for dx in range(-5, 6):                                    # cornija
        b.stair(cx + dx, G + 14, zp - 1, "dark_prismarine_stairs", "s", top=True)
        b.slab(cx + dx, G + 15, zp - 1, "dark_prismarine_slab")
    # frontão com glifo e coroamento em degraus
    for dx in range(-4, 5):
        for y in range(G + 15, G + 19 - max(0, abs(dx) - 2)):
            b.set(cx + dx, y, zp, pick(r, ESCURO if (abs(dx) + y) % 3 == 0 else MOLDURA))
    for dx, y in ((0, 16), (0, 17), (-1, 16), (1, 16), (0, 18), (-3, 16), (3, 16)):
        b.set(cx + dx, G + y - 0, zp - 1, "dark_prismarine" if abs(dx) != 0 or y == 18 else "sea_lantern")
    for dx in range(-6, 7):                                    # empena nevada
        y = G + 21 - abs(dx)
        if abs(dx) > 2:
            y = G + 22 - abs(dx)
        for k in (0, 1, 2):
            b.set(cx + dx, y - k if k < 2 else y - 2, zp + (k == 2), "snow")
        for yy in range(G + 14, y - 1):
            if vazio(b, cx + dx, yy, zp):
                b.set(cx + dx, yy, zp, pick(r, MOLDURA if abs(dx) < 5 else GELO))
    # portal interno: túnel alto de prismarinho atrás da porta
    for z in range(zp, cz - 2):
        for s in (-1, 1):
            for y in range(G + 1, G + 9):
                b.set(cx + s * 3, y, z, pick(r, MOLDURA))
        for dx in range(-3, 4):
            b.set(cx + dx, G + 9, z, pick(r, ESCURO))
    for s in (-1, 1):
        guardiao(b, r, cx + s * 9, 3)
    poco(b, r, MOLDURA, {"prismarine_bricks": 3, "dark_prismarine": 2}, "dark_prismarine_stairs")
    # vão alto da porta, afunilado no topo
    for z in (zp - 1, zp, zp + 1):
        limpa(b, cx - 2, G + 1, z, cx + 2, G + 9, z)
        limpa(b, cx - 1, G + 10, z, cx + 1, G + 10, z)
    for z in range(zp + 2, cz - 2):
        limpa(b, cx - 2, G + 1, z, cx + 2, G + 8, z)
    for s in (-1, 1):
        for z in (zp - 1, zp):
            b.stair(cx + s * 2, G + 9, z, "prismarine_bricks_stairs", "e" if s > 0 else "w", top=True)
        b.stair(cx + s * 2, G + 8, zp + 2, "dark_prismarine_stairs", "e" if s > 0 else "w", top=True)
        # nervuras internas e luz ciano
        for y in range(G - 1, G + 8):
            b.set(cx + s * 3, y, zp + 3, "dark_prismarine")
        for y, z in ((G + 2, zp + 2), (G + 4, zp + 4), (3, cz - 3), (3, cz)):
            b.set(cx + s * 3, y, z, "sea_lantern")
    b.set(cx, 3, cz + 3, "sea_lantern")
    for dx in (-2, 2):
        b.set(cx + dx, 2, cz + 3, "dark_prismarine")
    # fundo do túnel: parede com a última luz
    caixa(b, r, cx - 2, G + 1, cz - 2, cx + 2, G + 8, cz - 2, {"blackstone": 1})
    for dx in (-2, 2):                                         # arco interno e vão negro
        for y in range(G + 1, G + 7):
            b.set(cx + dx, y, cz - 3, "dark_prismarine")
        b.stair(cx + dx // 2, G + 7, cz - 3, "dark_prismarine_stairs", "e" if dx > 0 else "w", top=True)
    for dx in (-1, 0, 1):
        for y in range(G + 1, G + 6):
            b.set(cx + dx, y, cz - 2, "black_concrete")
    for dx in (-2, 2):                                         # clarão ciano subindo do fundo
        for y in (G, G + 1, G + 2, G + 4):
            b.set(cx + dx, y, cz - 3, "sea_lantern")
    for dx in (-1, 0, 1):
        b.set(cx + dx, G + 1, cz - 2, "dark_prismarine")
        b.set(cx + dx, G + 2, cz - 2, "prismarine_bricks" if dx else "sea_lantern")
    # caminho em degraus de ardósia escura com neve nas bordas
    for z in range(0, zp):
        for dx in range(-3, 4):
            b.set(cx + dx, G, z, "polished_deepslate" if z % 2 else "deepslate_tiles")
            if abs(dx) == 3 and r.random() < .5:
                b.set(cx + dx, G, z, "snow")
        limpa(b, cx - 2, G + 1, z, cx + 2, G + 4, z)
    # degraus de neve descendo das laterais do portal
    for s_ in (-1, 1):
        for dx, z, h in ((4, zp - 1, 3), (5, zp - 1, 4), (4, zp - 2, 2), (5, zp - 2, 3), (6, zp - 1, 3), (4, zp - 3, 1), (5, zp - 3, 1),
                         (6, zp - 2, 2), (13, 5, 3), (14, 5, 2), (13, 4, 2), (12, 7, 3), (14, 8, 4), (14, 9, 5), (14, 10, 4)):
            for y in range(G, G + 1 + h):
                if vazio(b, cx + s_ * dx, y, z) or y == G:
                    b.set(cx + s_ * dx, y, z, "snow")
    # montes de neve ao pé
    for x in range(31):
        for z in range(0, zp):
            if abs(x - cx) > 3 and b.get(x, G, z) and vazio(b, x, G + 1, z):
                q = math.sin(x * 1.3) + math.sin(z * 1.7 + x * .4)
                if q > .9 and cheio(b.get(x, G, z)):
                    b.set(x, G + 1, z, "snow")
                elif q > .3:
                    b.set(x, G + 1, z, "snow_layer", height=r.randint(0, 3))
    return finalizar(b)


def pinaculos():
    r = random.Random(42)
    b = Build("cripta_neve_pinaculos", 7, 20, 7)
    caixa(b, r, 0, 0, 0, 6, 0, 6, NEVE)
    for x, z, h, k in ((3, 3, 18, 2.1), (1, 2, 9, 1.3), (5, 4, 12, 1.4), (4, 1, 6, 1.0), (2, 5, 7, 1.0)):
        espinho(b, r, x, z, h, k, GELO_AZUL if h > 8 else GELO, y0=1)
    return b


def pinaculos_baixos():
    r = random.Random(45)
    b = Build("cripta_neve_pinaculos_baixos", 7, 8, 7)
    caixa(b, r, 0, 0, 0, 6, 0, 6, NEVE)
    for x, z, h, k in ((3, 3, 6, 1.8), (1, 4, 3, 1.0), (5, 2, 4, 1.1)):
        espinho(b, r, x, z, h, k, GELO_AZUL, y0=1)
    caixa(b, r, 1, 1, 1, 2, 1, 2, NEVE)
    return b


def rochedo(nome="cripta_neve_rochedo", seed=43):
    """paredão de montanha escuro com neve nos degraus, para o fundo"""
    r = random.Random(seed)
    b = Build(nome, 31, 30, 8)
    picos = ((3, 22), (10, 29), (15, 24), (22, 30), (28, 20))
    for x in range(31):
        for z in range(8):
            h = max(a - abs(x - p) * 2.1 for p, a in picos)
            h = int(max(5, h) * (.35 + .65 * min(1, (z + 1) / 6)) + r.choice([-1, 0, 0, 1]))
            for y in range(max(1, min(29, h))):
                m = pick(r, ROCHA)
                if math.sin(y * .8 + x * .25) > .8:
                    m = "blackstone"
                b.set(x, y, z, m)
            topo = min(29, h)
            if h > 6 and math.sin(x * .55 + z * .9) + math.sin(topo * .7) > .1:
                for y in range(topo - 2, topo):
                    b.set(x, y, z, "snow")
    return b


def abeto():
    r = random.Random(44)
    b = Build("cripta_neve_abeto", 7, 14, 7)
    for y in range(11):
        b.set(3, y, 3, "spruce_log", pillar_axis="y")
    for y, k in ((2, 3), (3, 2), (4, 3), (5, 2), (6, 2), (7, 1), (8, 2), (9, 1), (10, 1), (11, 0), (12, 0)):
        for dx in range(-k, k + 1):
            for dz in range(-k, k + 1):
                if abs(dx) + abs(dz) <= k + (k > 1) and (dx, y, dz) != (0, y, 0) or y > 10:
                    b.set(3 + dx, y, 3 + dz, "spruce_leaves", persistent_bit=True)
    for (x, y, z), (n, _) in sorted(b.b.items()):
        if n.endswith("leaves") and (x, y + 1, z) not in b.b and r.random() < .6:
            b.set(x, y + 1, z, "snow_layer", height=0)
    # snow_layer sobre folha não conta como apoio cheio: troca por blocos de neve nas pontas
    for p, (n, _) in list(b.b.items()):
        if n.endswith("snow_layer"):
            b.set(*p, "snow")
    return b


TUDO = [portal, pinaculos, pinaculos_baixos, rochedo, abeto]
# (id, dx, dz, facing, dy)
PROPS = [("cripta_neve_rochedo", 0, 20, 0, 0), ("cripta_neve_pinaculos", -19, -3, 0, 0), ("cripta_neve_pinaculos", 19, -5, 2, 0),
         ("cripta_neve_pinaculos", -19, 7, 1, 0), ("cripta_neve_pinaculos", 19, 7, 3, 0), ("cripta_neve_pinaculos", -12, -20, 2, 0),
         ("cripta_neve_pinaculos_baixos", 12, -20, 0, 0), ("cripta_neve_pinaculos_baixos", -20, -14, 1, 0), ("cripta_neve_pinaculos_baixos", 20, -16, 2, 0),
         ("cripta_neve_abeto", -20, 16, 2, 0), ("cripta_neve_abeto", 20, 17, 3, 0)]
SOLO = {"snow": 12, "packed_ice": 2, "stone": 1}
TRILHA = [((-1, -23), (-1, -16), "polished_deepslate"), ((0, -23), (0, -16), "deepslate_tiles")]
NOTAS = "Entrada de cripta meio soterrada: portal em -z, paredão de montanha atrás (+z). Peça principal com dy -6 (poço no centro)."
GUARDAS = [(12, G + 1, 3), (18, G + 1, 3)]

if __name__ == "__main__":
    import cripta_neve as mod
    sys.exit(0 if gerar(mod, "cripta_neve", mod.portal, PROPS, SOLO, TRILHA, NOTAS, GUARDAS, (6, 14, (38, 46, 60))) else 1)
