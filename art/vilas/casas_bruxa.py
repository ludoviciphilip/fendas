"""As três casas de bruxa (concept docs/concept/magia_mundo/casa_bruxa_1_1.webp): torta, toco e palafita.

Cada casa é UMA peça 31x32x31 com o próprio terreno, cerca, canteiro e caminho. x = esquerda/direita
(a direita da imagem é -x), z = frente->fundo (entrada em z = 0), y = NA é o chão natural (e a água).

Gera: BP/structures/fendas/casa_bruxa_<id>.mcstructure e src/world/casas_bruxa_dados.ts.
    /usr/bin/python3 art/vilas/casas_bruxa.py            # exporta e confere
    /usr/bin/python3 art/vilas/casas_bruxa.py previas    # + folhas em art/vilas/previews
"""
import json, math, random, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from estr_comum import AIR, ROOT, Build, andar, checar_peca, finalizar

W = D = 31
H = 32
NA = 2                      # camada do chão natural e da água
C = 15                      # centro da peça
RAIO = 14.6                 # raio do terreno próprio


def ruido(a, b, s, k=0):
    def h(i, j):
        q = math.sin(i * 127.1 + j * 311.7 + k * 74.7) * 43758.5453
        return q - math.floor(q)
    i, j = math.floor(a / s), math.floor(b / s)
    sm = lambda t: t * t * (3 - 2 * t)
    fx, fy = sm(a / s - i), sm(b / s - j)
    return (h(i, j) * (1 - fx) + h(i + 1, j) * fx) * (1 - fy) + (h(i, j + 1) * (1 - fx) + h(i + 1, j + 1) * fx) * fy


class Casa:
    def __init__(self, nome, semente):
        self.g = Build("casa_bruxa_" + nome, W, H, D)
        self.r = random.Random(semente)
        self.k = semente
        self.m = {}
        self.g.marcos = []

    def set(self, x, y, z, b, **st):
        if not (0 <= x < W and 0 <= y < H and 0 <= z < D):
            return
        if isinstance(b, dict):
            b = self.r.choices(list(b), list(b.values()))[0]
        if b == "water":
            st = {"liquid_depth": 0}
        self.g.set(x, y, z, b, **st)

    def get(self, x, y, z):
        n = self.g.get(x, y, z)
        return None if n is None else n[10:]

    def vazio(self, x, y, z):
        return self.get(x, y, z) in (None, "air")

    def fill(self, x0, y0, z0, x1, y1, z1, b, **st):
        for x in range(x0, x1 + 1):
            for y in range(y0, y1 + 1):
                for z in range(z0, z1 + 1):
                    self.set(x, y, z, b, **st)

    def stair(self, x, y, z, b, alto, cima=False):
        self.set(x, y, z, b, weirdo_direction={"e": 0, "w": 1, "s": 2, "n": 3}[alto], upside_down_bit=cima)

    def slab(self, x, y, z, b, cima=False):
        self.set(x, y, z, b, **{"minecraft:vertical_half": "top" if cima else "bottom"})

    def tora(self, x, y, z, b="dark_oak_log", eixo="y"):
        self.set(x, y, z, b, pillar_axis=eixo)

    def lanterna(self, x, y, z, pendurada=True, tipo="lantern"):
        self.set(x, y, z, tipo, hanging=pendurada)

    def porta(self, x, y, z):
        for alto in (False, True):
            self.set(x, y + int(alto), z, "dark_oak_door", upper_block_bit=alto, open_bit=False, door_hinge_bit=False,
                     **{"minecraft:cardinal_direction": "north"})

    def bola(self, cx, cy, cz, r, bloco):
        for x in range(int(cx - r) - 1, int(cx + r) + 2):
            for y in range(int(cy - r) - 1, int(cy + r) + 2):
                for z in range(int(cz - r) - 1, int(cz + r) + 2):
                    if (x - cx) ** 2 + (y - cy) ** 2 + (z - cz) ** 2 <= r * r:
                        self.set(x, y, z, bloco)

    def galho(self, pontos, r0, r1, bloco):
        """tubo que passa pelos pontos, afinando de r0 a r1; sempre ligado face a face"""
        total = sum(math.dist(a, b) for a, b in zip(pontos, pontos[1:]))
        andou, ant = 0.0, None
        for a, b in zip(pontos, pontos[1:]):
            n = max(1, int(math.dist(a, b) * 3))
            for i in range(n + 1):
                t = i / n
                p = [a[k] + (b[k] - a[k]) * t for k in range(3)]
                r = r0 + (r1 - r0) * (andou + math.dist(a, b) * t) / max(total, 1e-6)
                q = tuple(int(round(v)) for v in p)
                if ant:  # passo na diagonal: preenche o cotovelo
                    cur = list(ant)
                    for k in (1, 0, 2):
                        if cur[k] != q[k]:
                            cur[k] = q[k]
                            self.set(*cur, bloco)
                self.set(*q, bloco)
                if r > .6:
                    self.bola(*p, r, bloco)
                ant = q
            andou += math.dist(a, b)


# ---------------------------------------------------------------- terreno comum
CHAO = {"grass_block": 20, "podzol": 34, "coarse_dirt": 26, "moss_block": 6, "mud": 14}


def raio_de(x, z, k):
    return math.hypot(x - C, z - C) - (ruido(x, z, 3.0, k) - .5) * 2.4


def terreno(c):
    for x in range(W):
        for z in range(D):
            if raio_de(x, z, c.k) > RAIO - .4:
                continue
            v = ruido(x, z, 3.2, c.k + 1)
            topo = "podzol" if v < .34 else "coarse_dirt" if v < .6 else "grass_block" if v < .74 else "moss_block" if v < .8 else "mud"
            c.fill(x, 0, z, x, NA - 1, z, "dirt")
            c.set(x, NA, z, topo)


def mato(c, n, longe=()):
    """capim, samambaia e arbusto seco no chão livre"""
    feitos = 0
    for _ in range(n * 8):
        if feitos >= n:
            break
        x, z = c.r.randrange(W), c.r.randrange(D)
        if c.get(x, NA, z) not in ("grass_block", "podzol", "moss_block") or not c.vazio(x, NA + 1, z) or any(math.hypot(x - a, z - b) < r for a, b, r in longe):
            continue
        c.set(x, NA + 1, z, c.r.choices(["short_grass", "fern", "deadbush"], [5, 3, 1])[0])
        feitos += 1


def caminho(c, pontos):
    for (x0, z0), (x1, z1) in zip(pontos, pontos[1:]):
        n = max(abs(x1 - x0), abs(z1 - z0), 1)
        for i in range(n + 1):
            x, z = round(x0 + (x1 - x0) * i / n), round(z0 + (z1 - z0) * i / n)
            for dx in (0, 1):
                if c.get(x + dx, NA, z) not in (None, "water", "air"):
                    c.set(x + dx, NA, z, {"grass_path": 55, "coarse_dirt": 30, "packed_mud": 15})
                    c.set(x + dx, NA + 1, z, "air")


def cerca(c, de, ate, raio=13.2):
    """cerca torta: segue um arco irregular, com buracos e mourões mais altos"""
    ant = None
    for i in range(int((ate - de) * 2) + 1):
        a = math.radians(de + i / 2)
        r = raio + math.sin(a * 5 + c.k) * .8
        q = (int(round(C + math.sin(a) * r)), int(round(C - math.cos(a) * r)))
        if q == ant:
            continue
        passos = [q]
        if ant and q[0] != ant[0] and q[1] != ant[1]:
            passos = [(q[0], ant[1]), q]
        for x, z in passos:
            if c.get(x, NA, z) in (None, "water", "air") or not c.vazio(x, NA + 1, z) or c.r.random() < .1:
                continue
            c.set(x, NA + 1, z, {"dark_oak_fence": 6, "spruce_fence": 4})
            if c.r.random() < .14:
                c.set(x, NA + 2, z, "dark_oak_fence")
        ant = q


def canteiro(c, x0, z0, w, d):
    plantas = ["brown_mushroom", "red_mushroom", "fern", "blue_orchid", "allium", "brown_mushroom", "deadbush", "short_grass"]
    for x in range(x0, x0 + w):
        for z in range(z0, z0 + d):
            c.set(x, NA, z, "podzol")
            c.set(x, NA + 1, z, plantas[(x * 3 + z * 5 + c.k) % len(plantas)])
    for x in range(x0, x0 + w):
        for z in (z0 - 1, z0 + d):
            c.set(x, NA, z, "coarse_dirt")
            if c.r.random() < .75:
                c.set(x, NA + 1, z, "dark_oak_trapdoor", direction=0, open_bit=False, upside_down_bit=False)
    c.set(x0 + w, NA + 1, z0, "carved_pumpkin", **{"minecraft:cardinal_direction": "north"})
    c.set(x0 - 1, NA + 1, z0 + d - 1, "pumpkin", **{"minecraft:cardinal_direction": "north"})


def arvore_morta(c, x, z, alt, lado=1):
    topo = [x + lado, NA + alt, z]
    c.galho([(x, NA + 1, z), (x, NA + alt * .5, z), topo], 1.1, .2, "dark_oak_wood")
    for f, dx, dy in ((.55, -3, 2), (.75, 3, 1), (.9, -2, 3)):
        y = NA + int(alt * f)
        c.galho([(x, y, z), (x + dx * lado, y + dy, z), (x + dx * lado, y + dy + 2, z)], .2, .2, "dark_oak_wood")
        ex = x + dx * lado
        c.set(ex, y + dy + 3, z, "dark_oak_fence")
    c.set(topo[0], topo[1] + 1, z, "dark_oak_fence")
    c.set(topo[0], topo[1] + 2, z, "dark_oak_fence")


# ---------------------------------------------------------------- miolo das casas
def cama(c, x, y, z, dz=1):
    c.set(x, y, z, "bed", direction=0 if dz > 0 else 2, head_piece_bit=False, occupied_bit=False)
    c.set(x, y, z + dz, "bed", direction=0 if dz > 0 else 2, head_piece_bit=True, occupied_bit=False)


def caldeirao(c, x, y, z):
    """y = piso: a brasa fica embutida no chão, tampada pelo caldeirão (ninguém se queima)"""
    c.set(x, y, z, "campfire", extinguished=False, **{"minecraft:cardinal_direction": "north"})
    c.set(x, y + 1, z, "cauldron", cauldron_liquid="water", fill_level=6)


def prateleira(c, x, y, z, coisa):
    c.set(x, y, z, "bookshelf")
    if coisa == "vela":
        c.set(x, y + 1, z, "candle", candles=2, lit=True)
    elif coisa == "pote":
        c.set(x, y + 1, z, "flower_pot")
    elif coisa == "cogumelo":
        c.set(x, y + 1, z, "brown_mushroom")


def mesa(c, x, y, z, vela=True):
    c.set(x, y, z, "dark_oak_fence")
    c.slab(x, y + 1, z, "dark_oak_slab")


# ---------------------------------------------------------------- A: a casa torta
MADEIRA = {"dark_oak_planks": 62, "spruce_planks": 22, "stripped_dark_oak_log": 16}
PEDRA = {"cobbled_deepslate": 40, "stone_bricks": 22, "mossy_cobblestone": 16, "tuff": 14, "cracked_stone_bricks": 8}
TELHA = [("deepslate_tile_stairs", "deepslate_tiles", 56), ("tuff_brick_stairs", "tuff_bricks", 26), ("mossy_cobblestone_stairs", "mossy_cobblestone", 18)]


def torta():
    c = Casa("torta", 7)
    terreno(c)
    x0, x1, z0, z1 = 10, 20, 11, 21
    piso, topo_parede, alto = NA, NA + 5, NA + 8             # forro do térreo e topo das paredes
    c.fill(x0, piso, z0, x1, piso, z1, {"spruce_planks": 70, "dark_oak_planks": 30})
    for y in range(NA + 1, alto + 1):
        for x in range(x0, x1 + 1):
            for z in range(z0, z1 + 1):
                if x in (x0, x1) or z in (z0, z1):
                    pedra = x <= x0 + 1 and y <= NA + 3 or y == NA + 1
                    c.set(x, y, z, PEDRA if pedra else MADEIRA)
                else:
                    if y < topo_parede:
                        c.set(x, y, z, "air")
    for x, z in ((x0, z0), (x1, z0), (x0, z1), (x1, z1), (x0, 16), (x1, 16)):
        for y in range(NA + 1, alto + 1):
            c.tora(x, y, z)
    # o andar de cima avança sobre a porta
    for x in range(x0, x1 + 1):
        c.tora(x, topo_parede, z0 - 1, eixo="x")
        for y in range(topo_parede + 1, alto + 1):
            c.set(x, y, z0 - 1, "stripped_dark_oak_log" if x in (x0, 13, 17, x1) else MADEIRA)
    # escoras tortas do lado de fora
    for z in (z0, z1):
        c.galho([(x1 + 2, NA + 1, z), (x1 + 1, NA + 3, z)], .2, .2, "dark_oak_wood")
        c.galho([(x1 + 1, NA + 3, z), (x1 + 1, NA + 5, z)], .2, .2, "dark_oak_wood")
    # forro
    for x in range(x0 + 1, x1):
        for z in range(z0 + 1, z1):
            if z in (13, 17):
                c.tora(x, topo_parede, z, eixo="x")
            else:
                c.slab(x, topo_parede, z, "spruce_slab", cima=True)

    # telhado íngreme: sobe 2 a cada bloco, meio-vão 6 (beiral de 1)
    def torce(y):
        return -1 if y >= NA + 17 else 0
    base_y = NA + 8
    zr0, zr1 = z0 - 2, z1 + 1
    for d in range(0, 7):                                   # d = distância da cumeeira
        y = base_y + 2 * (6 - d)
        xs = [C + torce(y) - d, C + torce(y) + d] if d else [C + torce(y)]
        for z in range(zr0, zr1 + 1):
            borda = z in (zr0, zr1)
            for x in xs:
                lado = "e" if x < C + torce(y) else "w"
                est, cheio, _ = c.r.choices(TELHA, [t[2] for t in TELHA])[0]
                if borda:
                    est, cheio = "dark_oak_stairs", "dark_oak_planks"
                if d:
                    c.stair(x, y + 1, z, est, lado)
                    c.set(x, y, z, cheio)
                    c.set(x, y - 1, z, cheio if d < 6 else "dark_oak_planks")
                else:
                    c.fill(x, y - 1, z, x, y + 1, z, cheio)
        # empenas
        if d <= 5:
            for z in (z0 - 1, z1):
                for x in xs:
                    for yy in range(alto + 1, y - (0 if d else 1)):
                        if c.vazio(x, yy, z):
                            c.set(x, yy, z, MADEIRA)
    for z in (z0 - 1, z1):
        for yy in range(alto + 1, base_y + 11):
            c.set(C + torce(yy), yy, z, "stripped_dark_oak_log", pillar_axis="y")
        for x in range(x0 + 1, x1):
            c.tora(x, alto, z, eixo="x")
    # beiral virado para fora
    for z in range(zr0, zr1 + 1):
        for x, lado in ((C - 7, "e"), (C + 7, "w")):
            c.stair(x, base_y - 1, z, "dark_oak_stairs" if z in (zr0, zr1) else "deepslate_tile_stairs", lado)
    # o gancho: grosso na raiz, sobe, vira para a direita da imagem e a ponta pende
    pts = [(14.5, NA + 19), (15.6, NA + 22), (15.6, NA + 24.6), (14, NA + 26.4), (11.8, NA + 26.6), (10.2, NA + 25.4), (9.8, NA + 23.8)]
    telha_gancho = {"deepslate_tiles": 62, "tuff_bricks": 22, "mossy_cobblestone": 16}
    for z, r0 in ((10, 1.3), (11, 2.1), (12, 2.1), (13, 1.3)):
        c.galho([(x, y, z) for x, y in pts], r0, .3, telha_gancho)
    c.galho([(14, NA + 19, 14), (15, NA + 21, 15)], 1.1, .5, telha_gancho)
    # chaminé alta e torta, do lado direito da imagem
    cx = 7
    for y in range(NA + 1, NA + 22):
        dx = 0 if y < NA + 8 else -1 if y < NA + 13 else 0 if y < NA + 17 else -1
        for x in (cx + dx, cx + dx + 1):
            for z in (16, 17):
                c.set(x, y, z, PEDRA)
        if y in (NA + 8, NA + 13, NA + 17):               # degrau na torção: liga as duas partes
            for z in (16, 17):
                c.set(cx + max(dx, 0) + 1, y, z, PEDRA)
                c.set(cx + min(dx, 0), y - 1, z, PEDRA)
        if y <= NA + 10:
            for z in (16, 17):
                c.set(cx + dx - 1, y, z, PEDRA)
        if y <= NA + 5:
            for z in (15, 18):
                c.fill(cx + 1, y, z, cx + 2, y, z, PEDRA)
            c.fill(cx + 2, y, 16, x0 - 1, y, 17, PEDRA) if x0 - 1 >= cx + 2 else None
    topo = NA + 22
    for x, z in ((6, 16), (7, 17)):
        c.set(x, topo, z, "stone_brick_wall")
    c.set(6, topo - 1, 17, "campfire", extinguished=False, **{"minecraft:cardinal_direction": "north"})
    c.set(6, topo, 17, "air")
    c.m["fumaca"] = (6, topo, 17)
    # porta, degrau e janelas âmbar
    c.porta(15, NA + 1, z0)
    c.set(15, NA + 3, z0, "dark_oak_planks")
    c.lanterna(14, NA + 4, z0 - 1)
    c.lanterna(17, NA + 4, z0 - 1)
    for x in (17, 18):
        for y in (NA + 2, NA + 3):
            c.set(x, y, z0, "shroomlight")
    for x in (12, 13):
        for y in (NA + 6, NA + 7):
            c.set(x, y, z0 - 1, "shroomlight")
    for x in (15, 16):
        for y in (NA + 11, NA + 12):
            c.set(x, y, z0 - 1, "shroomlight")
    for x in (x0, x1):
        for z in (13, 14):
            c.set(x, NA + 3, z, "shroomlight")
        c.set(x, NA + 6, 18, "shroomlight")
        c.set(x, NA + 7, 18, "shroomlight")
    # interior
    y = NA + 1
    caldeirao(c, 17, NA, 17)
    for z, coisa in ((12, "vela"), (13, "pote"), (14, "cogumelo")):
        prateleira(c, x0 + 1, y, z, coisa)
        prateleira(c, x0 + 1, y + 2, z, "pote" if coisa != "pote" else "vela") if z != 13 else None
    cama(c, x0 + 1, y, 18)
    c.set(x0 + 2, y, 20, "barrel", facing_direction=1, open_bit=False)
    mesa(c, x1 - 1, y, 20)
    c.set(x1 - 1, y + 2, 20, "candle", candles=1, lit=True)
    c.set(x1 - 1, y, 12, "composter")
    for x, z in ((12, 15), (13, 19), (18, 15), (17, 19), (12, 12)):
        c.set(x, topo_parede - 1, z, "hanging_roots")
    c.lanterna(15, topo_parede - 1, 15)
    c.lanterna(13, topo_parede - 1, 19)
    c.set(13, topo_parede, 19, "dark_oak_planks")
    c.set(15, topo_parede, 15, "dark_oak_planks")
    c.fill(13, NA + 1, 14, 15, NA + 1, 17, "red_carpet")
    # fora
    caminho(c, [(15, 1), (14, 4), (15, 7), (15, 10)])
    c.lanterna(12, NA + 3, 6, pendurada=False)
    c.set(12, NA + 1, 6, "dark_oak_fence")
    c.set(12, NA + 2, 6, "dark_oak_fence")
    canteiro(c, 19, 5, 4, 3)
    cerca(c, 16, 344)
    arvore_morta(c, 25, 21, 13, 1)
    arvore_morta(c, 5, 8, 9, -1)
    mato(c, 40, [(15, 7, 3)])
    c.m.update(entrada=(15, NA + 1, 3), porta=(15, NA + 1, z0), moradora=(16, NA + 1, 17), caldeirao=(17, NA + 1, 17),
               dentro=(x0 + 1, NA + 1, z0 + 1, x1 - 1, topo_parede - 1, z1 - 1), nevoa=(15, NA + 1, 5))
    return c


# ---------------------------------------------------------------- B: o toco gigante
CASCA = {"dark_oak_wood": 56, "spruce_wood": 22, "mangrove_roots": 8, "stripped_dark_oak_wood": 14}
MUSGO = {"moss_block": 14, "dark_oak_wood": 56, "muddy_mangrove_roots": 30}


def toco():
    c = Casa("toco", 19)
    terreno(c)
    cz = 17
    piso = NA + 3

    def raio_de_dentro(y, a):
        """o miolo (e tudo o que há nele) não muda com o desenho de fora"""
        h = y - NA
        r = 7.2 if h < 3 else 6.8 if h < 9 else 6.4
        return r + math.sin(a * 7 + 1) * .35 + math.sin(a * 13) * .2 - 1.7

    def raio_de_fora(y, a):
        """abre aos poucos do meio até o chão, com nervuras que mudam a cada poucos blocos de altura"""
        h = y - NA
        g = math.degrees(a) % 360
        frente = .25 if g > 320 or g < 40 else 1.0          # na frente fica a escada
        abre = 2.7 * max(0.0, 1 - h / 11) ** 1.6 * frente
        nervura = (ruido(g, 1, 17, 11) - .5) * 1.9 + (ruido(g, y * 7, 24, 12) - .5) * 1.1
        lobo = max(0.0, math.cos(a * 7 + .6)) * 1.0 * max(0.0, 1 - h / 7) * frente
        copa = .9 * max(0.0, min(1.0, (h - 17) / 6))        # a coroa abre um pouco no alto
        return max(raio_de_dentro(y, a) + 1.3, 6.1 + abre + nervura + lobo + copa)

    # topo quebrado: borda serrilhada e seis lascas (ângulo, altura, meia largura)
    lascas = ((52, 4, 14), (105, 8.5, 19), (158, 3, 13), (208, 10.5, 24), (262, 4.5, 14), (312, 7, 17))

    def altura(a):
        g = math.degrees(a) % 360
        base = 17.0 + 2.2 * ruido(g, 3, 19, 5)
        ponta = max(h * max(0.0, 1 - abs((g - q + 180) % 360 - 180) / w) ** .8 for q, h, w in lascas)
        if g > 325 or g < 35:       # boca da frente mais baixa
            base -= 3.5
        return min(H - 1, NA + int(round(base + ponta)))

    for x in range(W):
        for z in range(D):
            dx, dz = x - C, z - cz
            r = math.hypot(dx, dz)
            a = math.atan2(dx, -dz)
            topo = altura(a) + (0, 1, -1, 0, 1, -2, 0)[(x * 5 + z * 3 + x * z) % 7]
            for y in range(NA + 1, H):
                dentro = r <= raio_de_dentro(y, a)
                if not dentro and r > raio_de_fora(y, a):
                    continue
                if y <= piso:
                    c.set(x, y, z, ({"spruce_planks": 70, "dark_oak_planks": 30} if y == piso else "dirt") if dentro else "dark_oak_wood")
                elif not dentro:
                    if y <= topo:
                        c.set(x, y, z, "dark_oak_wood")
                elif y < piso + 6:
                    c.set(x, y, z, "air")
                elif y == piso + 6:
                    c.set(x, y, z, {"spruce_planks": 80, "stripped_spruce_log": 20})

    # nove raízes: nascem a uns 9 blocos, descem em curva e afinam; as de arco deixam vão embaixo
    def raiz(g, alto, alcance, arco, giro):
        def pt(r, h, gi=0.0):
            b = math.radians(g + gi)
            x, z = C + math.sin(b) * r, cz - math.cos(b) * r
            return (min(W - 2.0, max(1.0, x)), NA + h, min(D - 2.0, max(1.0, z)))
        meio_h = alto * .72 if arco else alto * .42
        pts = [pt(5.6, alto), pt(8.4, alto - 1.2, giro * .3), pt(10.8, meio_h, giro), pt(alcance - .6, meio_h * .4, giro * .6), pt(alcance, .5, -giro * .2)]
        c.galho(pts, 1.8, .4, "dark_oak_wood")

    for g, alto, alcance, arco, giro in ((84, 10.5, 14.0, True, 8), (132, 8, 13.4, False, -10), (180, 9.5, 12.8, True, 6),
                                         (228, 8, 13.6, False, 10), (274, 11, 14.0, True, -8), (318, 7, 13.0, False, 9),
                                         (44, 7.5, 13.4, False, -9)):
        raiz(g, alto, alcance, arco, giro)
    # as duas da frente abraçam a escada
    for lado in (-1, 1):
        x0 = C - .5 + lado * 4.2
        c.galho([(C + lado * 4.5, NA + 9, cz - 5), (x0 + lado * .6, NA + 7.5, 9), (x0 - lado * .2, NA + 4.5, 7), (x0 + lado * .9, NA + 2.2, 5), (x0 + lado * 2.4, NA + .8, 2.5)], 1.7, .4, "dark_oak_wood")

    # casca: veios a prumo em três tons, musgo embaixo
    for (x, y, z), (n, st) in list(c.g.b.items()):
        if n != "minecraft:dark_oak_wood":
            continue
        g = math.degrees(math.atan2(x - C, -(z - cz))) % 360
        v = ruido(g, 2, 8, 8)
        b = "spruce_wood" if v < .4 else "dark_oak_wood" if v < .7 else "stripped_dark_oak_wood"
        h = y - NA
        baixo = c.vazio(x, y - 1, z) and h > 0
        if (h <= 3 and ruido(x * 3 + y, z * 3 + y, 4.0, 13) > .62) or (baixo and h < 8 and (x + z) % 3 != 0):
            b = "moss_block" if (x * 7 + z + y) % 3 else "muddy_mangrove_roots"
        c.set(x, y, z, b)

    # fachada de madeira na frente, com as janelas em três alturas
    zf = cz - 7
    for x in range(12, 19):
        c.fill(x, NA + 1, zf, x, piso, zf, "dark_oak_wood")
        for y in range(piso + 1, piso + 12):
            c.set(x, y, zf, "dark_oak_planks" if x in (13, 14, 16, 17) else "stripped_dark_oak_log")
            if c.vazio(x, y, zf + 1) and (y > piso + 6 or x in (12, 18)):
                c.set(x, y, zf + 1, CASCA)
            elif y <= piso + 5 and 13 <= x <= 17:
                c.set(x, y, zf + 1, "air")
        for y in (piso + 4, piso + 8, piso + 12):
            c.slab(x, y, zf - 1, "dark_oak_slab", cima=True)
    for x, y in ((13, piso + 6), (13, piso + 7), (14, piso + 6), (14, piso + 7), (17, piso + 9), (17, piso + 10), (13, piso + 10), (13, piso + 9),
                 (16, piso + 2), (17, piso + 2), (16, piso + 3), (17, piso + 3)):
        c.set(x, y, zf, "shroomlight")
    c.porta(14, piso + 1, zf)
    c.set(14, piso + 3, zf, "dark_oak_planks")
    c.lanterna(13, piso + 3, zf - 1)
    # janelas na casca, na face de fora do tronco
    for a, y in ((68, piso + 3), (-72, piso + 4), (-40, piso + 9), (105, piso + 3), (180, piso + 3)):
        ar = math.radians(a)
        for k in (0, 1):
            R = raio_de_fora(y + k, ar)
            x, z = int(round(C + math.sin(ar) * (R - .5))), int(round(cz - math.cos(ar) * (R - .5)))
            c.set(x, y + k, z, "shroomlight")
            for passo in (1, 2, 3):     # nada de raiz na frente da janela
                q = (int(round(C + math.sin(ar) * (R - .5 + passo))), int(round(cz - math.cos(ar) * (R - .5 + passo))))
                if q != (x, z):
                    c.set(q[0], y + k, q[1], "air")
    # escada larga e gasta: três lanços com patamar, três blocos livres
    gasto = {"mossy_cobblestone": 60, "moss_block": 25, "cobblestone": 15}
    degrau = ("mossy_cobblestone_stairs", "mossy_cobblestone_stairs", "stone_stairs", "mossy_cobblestone_stairs", "spruce_stairs")
    perfil = {3: (0, False), 4: (1, True), 5: (1, False), 6: (2, True), 7: (2, False), 8: (3, True), 9: (3, False)}
    for z, (h, sobe) in perfil.items():
        larga = 2 if z <= 5 else 1
        for x in range(14 - larga, 15 + larga):
            beira = abs(x - 14) == 2
            for y in range(NA + 1, NA + 6 if z == zf - 1 else H):     # junto da porta ficam a lanterna e o beiral
                c.set(x, y, z, "air")
            if not h:
                continue
            c.fill(x, NA + 1, z, x, NA + h - (1 if sobe else 0), z, gasto) if h - (1 if sobe else 0) > 0 else None
            if sobe:
                c.stair(x, NA + h, z, degrau[(x * 3 + z) % len(degrau)], "s")
            elif beira:
                c.set(x, NA + h + 1, z, "moss_carpet")
    c.set(14, NA + 3, zf - 1, "mossy_cobblestone")
    for x, z in ((11, 4), (17, 4)):
        for y in range(NA + 1, NA + 3):
            c.set(x, y, z, "dark_oak_fence")
        c.lanterna(x, NA + 3, z, pendurada=False)
    for _ in range(60):                                    # musgo por cima das raízes
        x, z = c.r.randrange(W), c.r.randrange(D)
        for y in range(NA + 11, NA, -1):
            if not c.vazio(x, y, z):
                if math.hypot(x - C, z - cz) > 8 and c.get(x, y, z).endswith("_wood") and c.vazio(x, y + 1, z) and not (12 <= x <= 16 and z < zf):
                    c.set(x, y + 1, z, "moss_carpet")
                break
    # interior
    y = piso + 1
    caldeirao(c, 17, piso, 19)
    for x, z, coisa in ((11, 15, "vela"), (10, 16, "pote"), (10, 17, "cogumelo"), (10, 18, "vela")):
        prateleira(c, x, y, z, coisa)
    cama(c, 12, y, 19)
    c.set(15, y, 22, "barrel", facing_direction=1, open_bit=False)
    mesa(c, 19, y, 16)
    c.set(19, y + 2, 16, "candle", candles=2, lit=True)
    c.set(18, y, 14, "composter")
    for x, z in ((12, 16), (13, 20), (17, 15), (18, 18), (15, 21)):
        c.set(x, piso + 5, z, "hanging_roots")
    c.lanterna(15, piso + 5, 16)
    c.lanterna(14, piso + 5, 20)
    c.fill(14, y, 15, 16, y, 17, "green_carpet")
    # fora
    caminho(c, [(14, 0), (14, 2), (14, 3)])
    canteiro(c, 3, 5, 3, 3)
    cerca(c, 16, 344, 13.6)
    mato(c, 50, [(14, 5, 4)])
    c.m.update(entrada=(14, NA + 1, 2), porta=(14, piso + 1, zf), moradora=(16, piso + 1, 19), caldeirao=(17, piso + 1, 19),
               dentro=(10, piso + 1, zf + 1, 20, piso + 5, cz + 5), fumaca=(15, NA + 22, cz), nevoa=(15, NA + 1, 4))
    return c


# ---------------------------------------------------------------- C: a palafita
def agua_de(x, z):
    return math.hypot(x - 15, z - 17) <= 12.4 and z >= 3 and raio_de(x, z, 31) <= 12.8


def palafita():
    c = Casa("palafita", 31)
    terreno(c)
    for x in range(W):
        for z in range(D):
            if agua_de(x, z):
                c.set(x, 0, z, {"mud": 70, "clay": 30})
                c.set(x, NA - 1, z, "water")
                c.set(x, NA, z, "water")
    deck = NA + 8
    x0, x1, z0, z1 = 10, 20, 14, 23                       # paredes
    # quatro pernas de raízes retorcidas
    for sx, sz, f in ((-1, -1, 0), (1, -1, 1.7), (-1, 1, 3.1), (1, 1, 4.6)):
        ax, az = (11 if sx < 0 else 19), (15 if sz < 0 else 22)

        def p(y, abre, gira):
            return (ax + sx * abre + math.sin(f + gira) * .9, y, az + sz * abre + math.cos(f + gira) * .9)
        c.galho([(ax, deck - 1, az), p(NA + 5.6, 1.8, 1.2), p(NA + 3, .2, 2.8), p(NA + 1, 3.6, 4.2), p(0, 4.4, 5)], 1.4, .9, {"dark_oak_wood": 72, "mangrove_roots": 28})
    # assoalho e varanda
    c.fill(9, deck, 11, 21, deck, 24, {"dark_oak_planks": 55, "spruce_planks": 45})
    for x in range(9, 22):
        c.tora(x, deck - 1, 11, eixo="x")
        c.tora(x, deck - 1, 24, eixo="x")
    for z in range(12, 24):
        c.tora(9, deck - 1, z, eixo="z")
        c.tora(21, deck - 1, z, eixo="z")
    for x in range(10, 21):
        for z in (14, 19, 22):
            c.tora(x, deck - 1, z, eixo="x")
    # paredes
    for y in range(deck + 1, deck + 6):
        for x in range(x0, x1 + 1):
            for z in range(z0, z1 + 1):
                if x in (x0, x1) or z in (z0, z1):
                    c.set(x, y, z, "dark_oak_planks" if (x + z) % 3 else "spruce_planks")
                elif y < deck + 5:
                    c.set(x, y, z, "air")
                else:
                    c.slab(x, y, z, "spruce_slab", cima=True)
    for x, z in ((x0, z0), (x1, z0), (x0, z1), (x1, z1), (15, z1), (x0, 19), (x1, 19)):
        c.fill(x, deck + 1, z, x, deck + 5, z, "stripped_dark_oak_log")
    c.porta(15, deck + 1, z0)
    for x in (11, 12, 18):
        for y in (deck + 2, deck + 3):
            c.set(x, y, z0, "shroomlight")
    for z in (16, 17):
        for x in (x0, x1):
            c.set(x, deck + 2, z, "shroomlight")
    # guarda-corpo da varanda (a escada fica aberta)
    for x in range(9, 22):
        if x not in (11, 12, 13):
            c.set(x, deck + 1, 11, "dark_oak_fence")
        c.set(x, deck + 1, 24, "dark_oak_fence")
    for z in range(12, 24):
        c.set(9, deck + 1, z, "dark_oak_fence")
        c.set(21, deck + 1, z, "dark_oak_fence")
    for x, z in ((9, 11), (21, 11), (18, 11), (9, 24), (21, 24)):
        c.fill(x, deck + 1, z, x, deck + 5, z, "dark_oak_fence")
    # telhado curvo de beiral largo: cumeeira em x, beiral quase deitado que vai ficando íngreme
    perfil = [0, 0, 1, 1, 2, 3, 4, 5, 6, 7]               # do beiral para a cumeeira
    eave = deck + 6
    zfr, ztr, zm = 9, 27, 18
    for x in range(6, 25):
        ponta = 2 if x in (6, 24) else 1 if x in (7, 23) else 0       # as pontas levantam
        for z in range(zfr, ztr + 1):
            i = (z - zfr) if z <= zm else (ztr - z) + 1
            h = perfil[min(i, 9)]
            y = eave + h + ponta
            lado = "s" if z <= zm else "n"
            borda = x in (6, 24) or z in (zfr, ztr)
            est, cheio = ("dark_oak_stairs", "dark_oak_planks") if borda else c.r.choices([(a, b) for a, b, _ in TELHA], [82, 12, 6])[0]
            if i >= 2 and perfil[min(i, 9)] != perfil[min(i - 1, 9)]:
                c.stair(x, y, z, est, lado)
                c.set(x, y - 1, z, cheio)
            else:
                c.set(x, y, z, cheio)
            if i >= 3:
                c.set(x, y - 1, z, cheio)
        c.set(x, eave + 7 + ponta + 1, zm, "dark_oak_fence" if x in (6, 24) else "dark_oak_slab", **({} if x in (6, 24) else {"minecraft:vertical_half": "bottom"}))
        if x in (6, 24):
            c.set(x, eave + 7 + ponta + 2, zm, "dark_oak_fence")
    # empenas
    for x in (x0, x1):
        for z in range(z0, z1 + 1):
            i = (z - zfr) if z <= zm else (ztr - z) + 1
            for y in range(deck + 6, eave + perfil[min(i, 9)]):
                c.set(x, y, z, "spruce_planks" if z % 2 else "dark_oak_planks")
    for x in (x0, x1):
        c.set(x, eave + 3, zm, "shroomlight")
    # chaminé
    for y in range(eave + 3, eave + 11):
        c.set(20, y, 21, {"cobbled_deepslate": 50, "stone_bricks": 30, "mossy_cobblestone": 20})
    c.set(20, eave + 11, 21, "campfire", extinguished=False, **{"minecraft:cardinal_direction": "north"})
    c.m["fumaca"] = (20, eave + 11, 21)
    # escada comprida até a margem e o cais
    for i, z in enumerate(range(10, 2, -1)):
        y = deck - i
        for x in (11, 12, 13):
            c.stair(x, y, z, "deepslate_tile_stairs", "s")
            if y - 1 > NA:
                c.stair(x, y - 1, z, "dark_oak_stairs", "n", True)
        for x in (10, 14):
            c.set(x, y, z, "dark_oak_planks")
            if c.vazio(x, y + 1, z):
                c.set(x, y + 1, z, "dark_oak_fence")
            if i in (2, 5, 7):
                c.fill(x, 0 if agua_de(x, z) else NA, z, x, y - 1, z, "dark_oak_fence")
                c.lanterna(x, y + 2, z, pendurada=False)
    for x in range(9, 16):
        for z in (1, 2):
            c.set(x, NA, z, "spruce_planks" if x in (11, 12, 13) else "dark_oak_planks")
            c.set(x, NA + 1, z, "air") if x in (11, 12, 13) else None
    for x in (9, 15):
        c.set(x, NA + 1, 1, "dark_oak_fence")
        c.lanterna(x, NA + 2, 1, pendurada=False)
    # lanternas penduradas: beiral, varanda e debaixo da casa
    for x, z, n in ((6, 9, 2), (9, 9, 3), (16, 9, 2), (19, 9, 2), (22, 9, 3), (24, 9, 2), (6, 13, 3), (24, 14, 2), (6, 21, 2), (24, 22, 3)):
        sobe = 2 if x in (6, 24) else 0
        topo_c = eave + perfil[min((z - zfr) if z <= zm else (ztr - z) + 1, 9)] + sobe - 1
        for y in range(topo_c, eave - 1 - n + sobe, -1):
            if c.vazio(x, y, z):
                c.set(x, y, z, "iron_chain", pillar_axis="y")
        c.lanterna(x, eave - 1 - n + sobe, z, tipo="soul_lantern" if (x, z) in ((24, 14), (9, 9)) else "lantern")
    for x, z, n in ((9, 11, 3), (21, 11, 2), (9, 23, 2), (21, 23, 4), (16, 11, 2), (18, 11, 3), (9, 17, 4), (21, 17, 3)):
        for y in range(deck - 2, deck - 2 - n, -1):
            c.set(x, y, z, "iron_chain", pillar_axis="y")
        c.lanterna(x, deck - 2 - n, z, tipo="soul_lantern" if (x, z) == (21, 23) else "lantern")
    # interior
    y = deck + 1
    c.set(18, deck - 1, 20, "dark_oak_planks")
    caldeirao(c, 18, deck, 20)
    for z, coisa in ((15, "pote"), (16, "vela"), (18, "cogumelo")):
        prateleira(c, x0 + 1, y, z, coisa)
    cama(c, x0 + 1, y, 21)
    c.set(13, y, 22, "barrel", facing_direction=1, open_bit=False)
    c.lanterna(13, y + 1, 22, pendurada=False)   # a pendurada em (12, 21) se solta no jogo
    mesa(c, x1 - 1, y, 15)
    c.set(x1 - 1, y + 2, 15, "candle", candles=2, lit=True)
    c.set(17, y, 22, "composter")
    for x, z in ((12, 17), (13, 20), (18, 16), (16, 22), (12, 15)):
        c.set(x, deck + 4, z, "hanging_roots")
    c.lanterna(15, deck + 4, 18)
    c.lanterna(12, deck + 4, 21)
    c.fill(14, y, 16, 16, y, 19, "cyan_carpet")
    # fora: caminho até o cais, plantas d'água
    caminho(c, [(12, 0), (12, 1)])
    for _ in range(60):
        x, z = c.r.randrange(W), c.r.randrange(D)
        if agua_de(x, z) and c.vazio(x, NA + 1, z) and not (8 <= x <= 16 and z < 12) and math.hypot(x - 15, z - 17) > 6:
            c.set(x, NA + 1, z, "waterlily")
    canteiro(c, 21, 4, 3, 3)
    cerca(c, -150, -20, 13.6)
    cerca(c, 20, 150, 13.6)
    arvore_morta(c, 27, 9, 12, 1)
    arvore_morta(c, 3, 20, 9, -1)
    mato(c, 35)
    c.m.update(entrada=(12, NA + 1, 1), porta=(15, deck + 1, z0), moradora=(17, deck + 1, 20), caldeirao=(18, deck + 1, 20),
               dentro=(x0 + 1, deck + 1, z0 + 1, x1 - 1, deck + 4, z1 - 1), nevoa=(12, NA + 1, 3))
    return c


TUDO_CASAS = {"torta": torta, "toco": toco, "palafita": palafita}


def podar(c):
    """tira o que ficou sem ligação com o chão (ponta de galho, adorno sem apoio)"""
    cheios = {p for p, (n, _) in c.g.b.items() if n != AIR}
    visto = {p for p in cheios if p[1] == 0}
    fila = list(visto)
    while fila:
        x, y, z = fila.pop()
        for q in ((x + 1, y, z), (x - 1, y, z), (x, y + 1, z), (x, y - 1, z), (x, y, z + 1), (x, y, z - 1)):
            if q in cheios and q not in visto:
                visto.add(q)
                fila.append(q)
    soltos = sorted(cheios - visto)
    for p in soltos:
        del c.g.b[p]
    return soltos


def montar(nome):
    c = TUDO_CASAS[nome]()
    c.soltos = podar(c)
    finalizar(c.g)
    return c


# ---------------------------------------------------------------- conferência
FONTES = ("lantern", "soul_lantern", "shroomlight", "campfire")


def checar(nome, c):
    g = c.g.b
    erros = 0
    if len(c.soltos) > 12:
        print("ERRO muitos blocos soltos podados:", len(c.soltos), [(p, "?") for p in c.soltos[:20]])
        erros += 1
    c.g.soltos = set()
    erros += checar_peca(c.g)
    # água contida
    vaza = []
    for (x, y, z), (n, _) in g.items():
        if n != "minecraft:water":
            continue
        for q in ((x + 1, y, z), (x - 1, y, z), (x, y, z + 1), (x, y, z - 1), (x, y - 1, z)):
            v = g.get(q)
            if v is None or v[0] == AIR or any(k in v[0] for k in ("fence", "lantern", "chain", "stairs", "slab", "waterlily", "grass", "fern")) and "grass_block" not in v[0]:
                vaza.append((x, y, z, v and v[0][10:]))
    # cercas e mourões dentro da água fazem parte dela
    vaza = [v for v in vaza if v[3] not in ("dark_oak_fence",)]
    if vaza:
        print("ERRO água vaza:", len(vaza), vaza[:10])
        erros += 1
    # caminho a pé
    anda = {p: (("minecraft:air", ()) if "_door" in n else (n, st)) for p, (n, st) in g.items()}
    m = c.m
    e = m["entrada"]
    alc = andar(anda, (e[0], float(e[1]), e[2]))
    for k in ("porta", "moradora"):
        p = m[k]
        if (p[0], float(p[1]), p[2]) not in alc:
            print("ERRO sem caminho até", k, p)
            erros += 1
    # porta livre dos dois lados
    px, py, pz = m["porta"]
    for dz in (-1, 1):
        for dy in (0, 1):
            n = c.get(px, py + dy, pz + dz)
            if n not in (None, "air") and "carpet" not in n:
                print("ERRO porta tapada", (px, py + dy, pz + dz), n)
                erros += 1
    for dy in (0, 1):
        n = c.get(m["moradora"][0], m["moradora"][1] + dy, m["moradora"][2])
        if n not in (None, "air") and "carpet" not in n:
            print("ERRO moradora dentro de bloco", c.get(m["moradora"][0], m["moradora"][1] + dy, m["moradora"][2]))
            erros += 1
    # luz por dentro (distância até uma fonte)
    x0, y0, z0, x1, y1, z1 = m["dentro"]
    fontes = [p for p, (n, _) in g.items() if n[10:] in FONTES or n.endswith("candle")]
    chao = [(x, int(h), z) for x, h, z in alc if x0 <= x <= x1 and y0 <= h <= y1 and z0 <= z <= z1]
    escuros = [p for p in chao if not any(sum(abs(a - b) for a, b in zip(p, f)) <= 7 for f in fontes)]
    cheio = lambda n: n[1] > 0
    print(f"{nome}: interior {len(chao)} células alcançadas, escuras {len(escuros)}; blocos {sum(n != AIR for n, _ in g.values())}; podados {len(c.soltos)}")
    if len(chao) < 20 or escuros:
        print("ERRO interior", escuros[:6])
        erros += 1
    return erros


# luz por partícula (scripts/gen_casas_luz.py): no máximo 8 peças por casa, duas partículas vivas cada
def luzes_de(nome, c):
    """[tipo, x, y, z, meia largura, meio comprimento, alfa]; tipos: 0 janela no chão, 1 caldeirão, 2 reflexo na água"""
    cx, cy, cz = c.m["caldeirao"]
    brasa = [1, cx + .5, cy + 1.15, cz + .5, .55, .55, .4]
    if nome == "torta":
        L = [[0, 18, NA + 1.03, 9.2, 1.6, 2.2, .5], [0, 12.5, NA + 1.03, 8.0, 1.4, 1.8, .35],
             [0, 8.4, NA + 1.03, 14, 1.8, 1.4, .4], [0, 22.6, NA + 1.03, 14, 1.8, 1.4, .4], brasa]
    elif nome == "toco":
        L = [[0, 14.5, NA + 4.03, 9.3, 1.3, .8, .35]]
        # na direção de cada janela, o primeiro chão livre depois do tronco e das raízes
        for ang in (68, -72, -40):
            ar = math.radians(ang)
            for passo in range(14, 33):
                x = 15 + math.sin(ar) * passo / 2
                z = 17 - math.cos(ar) * passo / 2
                cel = [(int(x + i), int(z + j)) for i in (-.7, .7) for j in (-.7, .7)]
                if all(c.get(u, NA, w) not in (None, "air") and all(c.get(u, y, w) in (None, "air", "short_grass", "fern", "deadbush", "moss_carpet") for y in (NA + 1, NA + 2)) for u, w in cel):
                    L.append([0, x, NA + 1.1, z, 1.3, 1.3, .4])
                    break
        L.append(brasa)
    else:
        L = [[0, 11.5, NA + 9.03, 12.6, 1.2, 1.3, .4], [0, 18.5, NA + 9.03, 12.6, 1.0, 1.3, .4], brasa]
        for x, z in ((6, 9), (24, 9), (6, 16), (24, 14)):
            assert c.get(x, NA, z) == "water", (x, z, c.get(x, NA, z))
            L.append([2, x + .5, NA + .93, z - .6, .28, 2.3, .55])
    assert len(L) <= 8
    return [[round(float(v), 2) for v in p] for p in L]


def exportar():
    erros, dados = 0, {}
    for nome in TUDO_CASAS:
        c = montar(nome)
        erros += checar(nome, c)
        c.g.save(ROOT / f"addon/BP/structures/fendas/{c.g.name}.mcstructure")
        pt = lambda p: {"dx": p[0], "dy": p[1], "dz": p[2]}
        x0, y0, z0, x1, y1, z1 = c.m["dentro"]
        dados[nome] = {"tamanho": [W, H, D], "entrada": pt(c.m["entrada"]), "porta": pt(c.m["porta"]), "moradora": pt(c.m["moradora"]),
                       "caldeirao": pt(c.m["caldeirao"]), "fumaca": pt(c.m["fumaca"]), "nevoa": pt(c.m["nevoa"]),
                       "luzes": luzes_de(nome, c),
                       "dentro": {"x0": x0, "y0": y0, "z0": z0, "x1": x1, "y1": y1, "z1": z1}}
    (ROOT / "addon/src/world/casas_bruxa_dados.ts").write_text(
        "// GERADO por art/vilas/casas_bruxa.py: não editar à mão.\n"
        "/** ponto relativo ao canto da peça; dy = camada do desenho (na = o chão natural) */\n"
        "export interface Ponto { dx: number; dy: number; dz: number }\n"
        "export interface Caixa { x0: number; y0: number; z0: number; x1: number; y1: number; z1: number }\n"
        "export interface Planta { tamanho: number[]; entrada: Ponto; porta: Ponto; moradora: Ponto; caldeirao: Ponto; fumaca: Ponto; nevoa: Ponto; dentro: Caixa; luzes: number[][] }\n"
        f"export const NA = {NA};\nexport const CENTRO = {C};\n"
        "export const PLANTAS: Record<\"torta\" | \"toco\" | \"palafita\", Planta> = " + json.dumps(dados, separators=(",", ":")) + ";\n")
    print("RESULTADO:", "OK" if not erros else f"{erros} ERRO(S)")
    return erros


if __name__ == "__main__":
    e = exportar()
    if "previas" in sys.argv:
        import casas_bruxa_previas
        casas_bruxa_previas.tudo(sys.argv[sys.argv.index("previas") + 1:])
    sys.exit(1 if e else 0)
