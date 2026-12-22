"""Castelo em Ruínas do Rei Sitiado (docs/concept/ref_raw/estr_castelo_ruinas_1.webp).

A cena inteira é desenhada em coordenadas do castelo (x, z relativos ao centro; y = 0 substitui o chão,
SUB camadas enterradas) e depois fatiada em peças de caixas DISJUNTAS, então as emendas não têm costura.
+x = esquerda da imagem, -z = primeiro plano (brecha de entrada).
Rodar: /usr/bin/python3 art/vilas/castelo.py  (gera estruturas, layout, marcos, checagem e prévias)
"""
import json, math, random, sys
from functools import lru_cache
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "addon/scripts"))
from vila_kit import Build, render, sheet, ROOT
from PIL import Image

AIR = "minecraft:air"
SUB, TOPO = 5, 42
X0, X1, Z0, Z1 = -37, 37, -40, 40

# ------------------------------------------------------------------ peças (x0, x1, z0, z1), disjuntas
PECAS = {
    "castelo_muralha_oeste": (-37, -13, -40, -20),
    "castelo_brecha": (-12, 13, -40, -20),
    "castelo_muralha_leste": (14, 37, -40, -20),
    "castelo_sala_trono": (-37, -6, -19, 11),
    "castelo_patio": (-5, 14, -19, -5),
    "castelo_torre_caida": (15, 37, -19, 11),
    "castelo_fundo_oeste": (-37, -6, 12, 40),
    "castelo_salao": (-5, 14, -4, 23),
    "castelo_torre_mestra": (-5, 14, 24, 40),
    "castelo_fundo_leste": (15, 37, 12, 40),
}

# ------------------------------------------------------------------ paletas
MURO = {"stone_bricks": 4, "cracked_stone_bricks": 4, "cobblestone": 3, "andesite": 1, "tuff_bricks": 6, "tuff": 3, "cobbled_deepslate": 4}
MUSGO = {"mossy_stone_bricks": 4, "mossy_cobblestone": 4, "tuff_bricks": 3, "tuff": 2}
BASE = {"tuff_bricks": 3, "cobbled_deepslate": 3, "deepslate_bricks": 2, "mossy_cobblestone": 2, "tuff": 1}
ENTULHO = {"cobblestone": 4, "stone_bricks": 1, "andesite": 1, "cracked_stone_bricks": 2, "mossy_cobblestone": 2, "tuff": 3, "cobbled_deepslate": 4}
TRONO = {"deepslate_bricks": 7, "cracked_deepslate_bricks": 3, "deepslate_tiles": 3, "cobbled_deepslate": 2, "tuff_bricks": 1}
DOMO = {"deepslate_tiles": 5, "cracked_deepslate_tiles": 3, "cobbled_deepslate": 3, "tuff_bricks": 1}
NERVURA = {"polished_blackstone_bricks": 4, "cracked_polished_blackstone_bricks": 1}
PATIO = {"cobblestone": 1, "mossy_cobblestone": 2, "coarse_dirt": 5, "moss_block": 2, "tuff": 1, "podzol": 4}
PEDRA_ESC = {"stone_bricks": "stone_brick_stairs", "cobblestone": "stone_stairs", "andesite": "andesite_stairs",
             "mossy_stone_bricks": "mossy_stone_brick_stairs", "mossy_cobblestone": "mossy_cobblestone_stairs"}
LAJES = ("cobblestone_slab", "stone_brick_slab", "andesite_slab", "mossy_cobblestone_slab")


def _h(*a):
    n = 2166136261
    for v in a:
        n = ((n ^ (v & 0xffffffff)) * 16777619) & 0xffffffff
    n ^= n >> 15
    n = (n * 2246822519) & 0xffffffff
    return (n ^ (n >> 13)) / 0xffffffff


def _peso(pal, v):
    t = v * sum(pal.values())
    for k, w in pal.items():
        t -= w
        if t <= 0:
            return k
    return k


class Cena:
    def __init__(self):
        self.g = Build("castelo", X1 - X0 + 1, SUB + TOPO + 1, Z1 - Z0 + 1)

    def set(self, x, y, z, block, **st):
        if X0 <= x <= X1 and -SUB <= y <= TOPO and Z0 <= z <= Z1:
            self.g.set(x - X0, y + SUB, z - Z0, block, **st)

    def get(self, x, y, z):
        return self.g.get(x - X0, y + SUB, z - Z0)

    def livre(self, x, y, z):
        return self.get(x, y, z) in (None, AIR)

    def pedra(self, x, y, z, pal=None, seed=0):
        """pedra envelhecida: manchas coerentes (2x2x2) mais grão fino; musgo embaixo, base escura"""
        if pal is None:
            pal = BASE if y <= 1 + int(_h(x // 3, z // 3, 5) * 2) else MUSGO if _h(x // 4, y // 3, z // 4, 9) < .2 else MURO
        v = _h(x // 2, y // 2, z // 2, seed) if _h(x, y, z, 1) < .45 else _h(x, y, z, 2)
        self.set(x, y, z, _peso(pal, v))

    def esc(self, x, y, z, block, high, top=False):
        self.set(x, y, z, block, weirdo_direction={"e": 0, "w": 1, "s": 2, "n": 3}[high], upside_down_bit=top)

    def laje(self, x, y, z, block, top=False):
        self.set(x, y, z, block, **{"minecraft:vertical_half": "top" if top else "bottom"})

    def ar(self, x0, y0, z0, x1, y1, z1, forcar=True):
        for x in range(x0, x1 + 1):
            for y in range(y0, y1 + 1):
                for z in range(z0, z1 + 1):
                    if forcar or (self.get(x, y, z) is None):
                        self.set(x, y, z, "air")

    def coluna(self, x, z, h, pal=None, base=-SUB):
        for y in range(base, h + 1):
            self.pedra(x, y, z, pal)


def monte(c, cx, cz, raio, alt, seed, evitar=None, pal=ENTULHO):
    """monte de entulho: colunas cheias desde o chão, com lajes e escadas tortas no topo"""
    r = random.Random(seed)
    for x in range(int(cx - raio) - 1, int(cx + raio) + 2):
        for z in range(int(cz - raio) - 1, int(cz + raio) + 2):
            if evitar and evitar(x, z):
                continue
            d = math.hypot(x - cx, z - cz) / raio
            h = int(round(alt * (1 - d) + r.uniform(-1.3, 1.1)))
            if d > 1.05 or h < 1:
                if d < 1.15 and r.random() < .18 and c.livre(x, 1, z):
                    c.set(x, 0, z, "cobblestone")
                    c.laje(x, 1, z, r.choice(LAJES))
                continue
            for y in range(0, h + 1):
                if c.livre(x, y, z):
                    c.pedra(x, y, z, pal, seed)
            y = h + 1
            v = r.random()
            if c.livre(x, y, z):
                if v < .22:
                    c.laje(x, y, z, r.choice(LAJES))
                elif v < .40:
                    c.esc(x, y, z, r.choice(list(PEDRA_ESC.values())), r.choice("nsew"))


# ------------------------------------------------------------------ chão
def chao(c):
    for x in range(-34, 35):
        for z in range(-27, 36):
            for y in (-2, -1):
                c.set(x, y, z, "cobblestone" if y == -1 else "tuff")
            v = _h(x // 3, z // 3, 77) * .65 + _h(x, z, 78) * .35
            c.set(x, 0, z, _peso(PATIO, v))
            c.ar(x, 1, z, x, 12, z)
    # avenida de lajes gastas: brecha -> salão
    for z in range(-39, -1):
        for x in range(2, 9):
            if _h(x, z, 3) < (.85 if 3 <= x <= 7 else .4):
                c.set(x, 0, z, _peso({"tuff": 2, "cracked_stone_bricks": 2, "cobblestone": 2, "coarse_dirt": 5}, _h(x, z, 4)))
            elif z < -27:
                c.set(x, 0, z, "coarse_dirt")
            for y in (-2, -1):
                c.set(x, y, z, "cobblestone")


# ------------------------------------------------------------------ muralha
def alt_muro(lado, t):
    """altura do adarve ao longo da muralha: degraus largos e alguns trechos desabados"""
    h = 8 + int(_h(lado, (t + 50) // 7, 11) * 4) - 1
    for (l, centro, larg, fundo) in ((1, 8, 7, 3), (2, -12, 6, 4), (3, -4, 9, 3), (0, -18, 2, 6), (0, 25, 2, 7)):
        if l == lado and abs(t - centro) < larg:
            h = min(h, fundo + abs(t - centro) * 5 // larg + int(_h(t, l) * 2))
    if lado == 0 and 7 <= abs(t - 5) <= 12:  # ombreiras altas e desiguais que emolduram a brecha
        h += 4 - abs(abs(t - 5) - 9) + (1 if t < 5 else 0)
    if lado == 0:
        h += 3  # a fachada é a muralha que o jogador vê primeiro
    return h


def muro(c, lado):
    """lado 0 = frente (-z), 1 = +x, 2 = -x, 3 = fundo. 3 de espessura: parapeito fora, adarve dentro"""
    faixa = range(-34, 35) if lado in (0, 3) else range(-29, 39)
    pos = {0: lambda t, k: (t, -30 + k), 1: lambda t, k: (37 - k, t), 2: lambda t, k: (-37 + k, t), 3: lambda t, k: (t, 38 - k)}[lado]
    for t in faixa:
        h = alt_muro(lado, t)
        for k in (0, 1, 2):
            x, z = pos(t, k)
            topo = h
            if k == 0:  # parapeito com ameias, algumas quebradas
                topo = h + 1 + (1 if (t % 4) in (0, 1) and _h(t // 2, lado, 13) < .8 else 0)
            c.coluna(x, z, topo)
            if k:
                c.ar(x, topo + 1, z, x, topo + 4, z)
        m = t % 7
        if m in (0, 1):  # contrafortes salientes, com capa em escada
            x, z = pos(t, -1)
            alto = h - 2 - int(_h(t // 7, lado, 15) * 3)
            c.coluna(x, z, alto)
            c.esc(x, alto + 1, z, "stone_brick_stairs", {0: "s", 1: "w", 2: "e", 3: "n"}[lado])
            x, z = pos(t, -2)
            c.coluna(x, z, 1 + int(_h(t, lado, 16) * 2))
        elif h >= 7:  # beiral: cornija de escadas invertidas sob o parapeito
            x, z = pos(t, -1)
            c.esc(x, h, z, "stone_brick_stairs", {0: "s", 1: "w", 2: "e", 3: "n"}[lado], True)


def torreao(c, cx, cz, meia, h, seed, porta=None):
    """torreão baixo de canto, oco, com ameias irregulares"""
    for x in range(cx - meia, cx + meia + 1):
        for z in range(cz - meia, cz + meia + 1):
            bx, bz = abs(x - cx) == meia, abs(z - cz) == meia
            if bx and bz:
                alto = h + 2 - int(_h(x, z, seed) * 3)
            elif bx or bz:
                alto = h - int(_h(x, z, seed + 1) * 2) + (1 if (x + z) % 2 else 0)
            else:
                alto = h - 4
            if bx or bz:
                c.coluna(x, z, alto)
            else:
                c.coluna(x, z, 0)
                c.pedra(x, alto, z, ENTULHO)
    for x in range(cx - meia - 1, cx + meia + 2):  # cordão saliente
        for z in (cz - meia - 1, cz + meia + 1):
            if abs(x - cx) <= meia and c.livre(x, h - 3, z):
                c.esc(x, h - 3, z, "stone_brick_stairs", "s" if z < cz else "n", True)
    for z in range(cz - meia, cz + meia + 1):
        for x in (cx - meia - 1, cx + meia + 1):
            if c.livre(x, h - 3, z):
                c.esc(x, h - 3, z, "stone_brick_stairs", "e" if x < cx else "w", True)
    for y in (4, 5):
        c.set(cx, y, cz - meia, "air")


def bandeira(c, x, y, z, eixo, larg, alt, seed):
    """pano rasgado embutido na face (eixo 'x' = corre em x). y = topo"""
    for i in range(larg):
        comp = alt - int(_h(i, seed, 21) * 3)
        for j in range(comp):
            if 0 < j < comp - 1 and _h(i, j, seed, 22) < .1:
                continue
            cor = "brown_wool" if j == 0 else _peso({"red_wool": 1, "brown_wool": 3, "red_terracotta": 2, "brown_terracotta": 4}, _h(i, j // 2, seed, 23))
            if i == larg // 2 and j in (2, 3):
                cor = "light_gray_terracotta" if j == 2 else "brown_terracotta"  # o que restou do brasão
            c.set(x + (i if eixo == "x" else 0), y - j, z + (i if eixo == "z" else 0), cor)


def muralha(c):
    for lado in (0, 1, 2, 3):
        muro(c, lado)
    torreao(c, 33, -29, 4, 14, 31)
    torreao(c, -33, -29, 3, 11, 32)
    torreao(c, 34, 36, 3, 12, 33)
    torreao(c, -34, 36, 3, 10, 34)
    brecha(c)
    for x, z, a, seed in ((17, -30, 9, 1), (-9, -30, 9, 2), (-25, -30, 8, 3)):  # panos entre contrafortes
        x = x - x % 7 + 3
        topo = min(alt_muro(0, x + i) for i in range(3)) - 1
        for i in range(-1, 4):
            for y in range(1, topo + 1):
                c.pedra(x + i, y, z)
        bandeira(c, x, topo, z, "x", 3, min(a, topo - 1), seed)
    bandeira(c, 32, 11, -33, "x", 3, 7, 4)


def brecha(c):
    cx = 5
    for x in range(-6, 17):
        for y in range(1, 17):
            meia = 3.4 + max(0, y - 2) * .75 + (_h(x, y, 41) - .5) * 2.4
            meia = max(meia, 3.2) if y <= 4 else meia
            if abs(x - cx) <= meia:
                for z in range(-33, -26):
                    if c.get(x, y, z) is not None:
                        c.set(x, y, z, "air")
    fora = lambda x, z: abs(x - cx) <= 3
    monte(c, 13, -34, 4, 3, 51, fora)
    monte(c, -3, -33, 4.5, 3, 52, fora)
    monte(c, 11, -26, 4, 3, 53, fora)
    monte(c, 0, -26, 4, 3, 54, fora)
    r = random.Random(55)
    for _ in range(34):  # blocos rolados para fora
        x, z = cx + r.randint(-11, 11), r.randint(-39, -34)
        if not fora(x, z) and c.livre(x, 1, z):
            c.set(x, 0, z, "cobblestone")
            if r.random() < .5:
                c.pedra(x, 1, z, ENTULHO)
            else:
                c.laje(x, 1, z, r.choice(LAJES))
    c.ar(cx - 2, 1, -39, cx + 2, 4, -25)


# ------------------------------------------------------------------ torres
def fuste(c, cx, cz, secoes, topo_fn, seed, pal=None, ameias=True):
    """torre oca: secoes = [(ate_y, meia)], que afinam; nervuras verticais; topo quebrado por coluna"""
    ante = None
    y_ini = -SUB
    for ate, meia in secoes:
        for dx in range(-meia, meia + 1):
            for dz in range(-meia, meia + 1):
                borda = max(abs(dx), abs(dz)) == meia
                x, z = cx + dx, cz + dz
                teto = topo_fn(dx / meia, dz / meia)
                if not borda:
                    for y in range(max(y_ini, 1), min(ate, teto) + 1):
                        c.set(x, y, z, "air")
                    for y in range(y_ini, 1):
                        c.pedra(x, y, z, BASE)
                    continue
                t = dz if abs(dx) == meia else dx
                if ameias and abs(dx) == meia and abs(dz) == meia:
                    teto += 2
                elif ameias and t % 2 == 0:
                    teto += 1
                for y in range(y_ini, min(ate, teto) + 1):
                    c.pedra(x, y, z, pal(y) if pal else None, seed)
        # ressalto: fecha a passagem entre uma seção larga e a de cima
        if ante is None:
            pass
        ante = meia
        # nervuras e quinas salientes desta seção
        for s in (-1, 1):
            for q in (-meia, 0, meia):
                for x, z, lado, nx, nz in ((cx + q, cz + s * (meia + 1), "n" if s > 0 else "s", 0, s),
                                           (cx + s * (meia + 1), cz + q, "w" if s > 0 else "e", s, 0)):
                    alto = min(ate - (1 if q else 4), topo_fn((x - cx - nx) / meia, (z - cz - nz) / meia) - 2 - int(_h(x, z, ate) * 4))
                    base = y_ini
                    if alto <= base + 1:
                        continue
                    for y in range(base, alto + 1):
                        if c.livre(x, y, z):
                            c.pedra(x, y, z, pal(y) if pal else None, seed)
                    if c.livre(x, alto + 1, z):
                        c.esc(x, alto + 1, z, "stone_brick_stairs", lado)
        # cordão escuro saliente no alto da seção: separa os andares e destaca a silhueta
        for d in range(-meia - 1, meia + 2):
            for x, z, lado in ((cx + d, cz - meia - 1, "s"), (cx + d, cz + meia + 1, "n"), (cx - meia - 1, cz + d, "e"), (cx + meia + 1, cz + d, "w")):
                nx, nz = {"s": (0, 1), "n": (0, -1), "e": (1, 0), "w": (-1, 0)}[lado]
                if ate < 42 and abs(d) <= meia and c.livre(x, ate, z) and not c.livre(x + nx, ate, z + nz):
                    c.esc(x, ate, z, "deepslate_tile_stairs", lado, True)
        # anel de transição: liga a próxima seção (mais fina) a esta
        i = secoes.index((ate, meia))
        if i + 1 < len(secoes):
            prox = secoes[i + 1][1]
            for dx in range(-meia, meia + 1):
                for dz in range(-meia, meia + 1):
                    m = max(abs(dx), abs(dz))
                    if prox <= m < meia and topo_fn(dx / meia, dz / meia) > ate:
                        c.pedra(cx + dx, ate, cz + dz, None, seed)
        y_ini = ate + 1


def janelas(c, cx, cz, meia, niveis, alt=3, faces="nsew"):
    for y in niveis:
        for f in faces:
            for u in (-2, 2) if meia >= 4 else (0,):
                if meia < 4 and f in "sw":
                    continue
                x, z = {"n": (cx + u, cz - meia), "s": (cx - u, cz + meia), "e": (cx + meia, cz + u), "w": (cx - meia, cz - u)}[f]
                if all(not c.livre(x, y + j, z) for j in range(-1, alt + 1)):
                    for j in range(alt):
                        c.set(x, y + j, z, "air")


def torre_caida(c):
    """a torre rachada da esquerda: rasgo diagonal no canto da frente e cascata de entulho até o pátio"""
    cx, cz = 24, -7

    def topo(u, w):
        d = max(0, (-u - w * .6) / 2 - .15)
        return int(43 - 30 * min(1, d * 1.7) - _h(int(u * 6), int(w * 6), 61) * 5)
    fuste(c, cx, cz, [(14, 6), (28, 5), (42, 4)], topo, 61, ameias=False)
    for ate, base, meia in ((14, 1, 5), (28, 15, 4)):  # parede dupla: a torre é maciça, não uma casca
        for dx in range(-meia, meia + 1):
            for dz in range(-meia, meia + 1):
                if max(abs(dx), abs(dz)) == meia:
                    for y in range(base, min(ate, topo(dx / meia, dz / meia) - 5) + 1):
                        c.pedra(cx + dx, y, cz + dz)
    janelas(c, cx, cz, 6, (6,), 3, "nes")
    janelas(c, cx, cz, 5, (16,), 4)
    janelas(c, cx, cz, 4, (28,), 4)
    # vigas de um piso que sobrou dentro do rasgo
    for y, meia in ((14, 5), (25, 4)):
        for x in range(cx - meia + 1, cx + meia):
            for z in (cz, cz + 2):
                if not (x < cx - 1 and _h(x, z, y) < .7):
                    c.set(x, y, z, "dark_oak_log", pillar_axis="x")
    monte(c, 18, -12, 8, 11, 62)
    monte(c, 17, -15, 6, 6, 63)
    monte(c, cx - 2, cz - 2, 4, 9, 64)


def torre_oeste(c):
    """torre quadrada do fundo direito: a mais inteira, com quatro pináculos"""
    def topo(u, w):
        return 28 - (3 if u > .4 and w < 0 else 0) - int(_h(int(u * 4), int(w * 4), 71) * 2)
    fuste(c, -16, 28, [(21, 4), (42, 4)], topo, 71)
    janelas(c, -16, 28, 4, (7, 18), 3)
    for x in range(-22, -9):
        for z in range(22, 35):
            m = max(abs(x + 16), abs(z - 28))
            if m == 5 and c.livre(x, 22, z) and not c.livre(x + (1 if x < -16 else -1 if x > -16 else 0), 22, z + (1 if z < 28 else -1 if z > 28 else 0)):
                c.esc(x, 22, z, "stone_brick_stairs", ("e" if x < -16 else "w") if abs(x + 16) == 5 else ("s" if z < 28 else "n"), True)
    for y in (1, 2, 3):
        for x in (-17, -16, -15):
            c.set(x, y, 24, "air")
            c.set(x, y, 23, "air")
    c.set(-17, 3, 24, "stone_brick_stairs", weirdo_direction=1, upside_down_bit=True)
    c.set(-15, 3, 24, "stone_brick_stairs", weirdo_direction=0, upside_down_bit=True)
    c.set(-16, 1, 30, "chest", **{"minecraft:cardinal_direction": "north"})
    c.set(-18, 1, 30, "web")


def torre_direita(c):
    """torre fina e alta junto à muralha -x, partida em degraus"""
    def topo(u, w):
        return int(34 - 9 * max(0, u) - 3 * max(0, -w) - _h(int(u * 4), int(w * 4), 81) * 3)
    fuste(c, -30, 20, [(14, 5), (42, 4)], topo, 81)
    janelas(c, -30, 20, 4, (18, 26), 3, "ne")
    janelas(c, -30, 20, 5, (6,), 3, "ne")
    monte(c, -23, 17, 4, 5, 82)


# escada em caracol da torre mestra: anel interno 9x9
def anel():
    return ([(4, k) for k in range(1, 5)] + [(k, 4) for k in range(3, -5, -1)] + [(-4, k) for k in range(3, -5, -1)]
            + [(k, -4) for k in range(-3, 5)] + [(4, k) for k in range(-3, 1)])


MESTRA = (8, 31)
ANDAR = 28


def torre_mestra(c):
    cx, cz = MESTRA

    def topo(u, w):
        d = max(0, -u * .6 - w * .6)
        return int(40 - 9 * min(1, d) - _h(int(u * 5), int(w * 5), 91) * 3)
    fuste(c, cx, cz, [(42, 5)], topo, 91)
    # soco reforçado
    for dx in range(-6, 7):
        for dz in range(-6, 7):
            if max(abs(dx), abs(dz)) == 6 and c.livre(cx + dx, 5, cz + dz):
                h = 2 + int(_h(dx, dz, 92) * 4)
                if not (dx == 6 and abs(dz) <= 2):
                    c.coluna(cx + dx, cz + dz, h)
    janelas(c, cx, cz, 5, (9, 19), 3)
    janelas(c, cx, cz, 5, (31,), 5, "nsew")
    # porta na face +x
    for dz in (-1, 0, 1):
        for dx in (5, 6):
            for y in (1, 2, 3, 4):
                c.set(cx + dx, y, cz + dz, "air")
            c.set(cx + dx, 0, cz + dz, "polished_andesite")
    for dx in range(-4, 5):
        for dz in range(-4, 5):
            c.set(cx + dx, 0, cz + dz, _peso({"tuff_bricks": 3, "polished_andesite": 1, "cobblestone": 2}, _h(dx, dz, 93)))
    # escada
    y, ante, passos = 0, (4, 0), []
    for dx, dz in anel():
        x, z = cx + dx, cz + dz
        if abs(dx) == 4 and abs(dz) == 4:
            c.set(x, y, z, "stone_bricks")
        else:
            y += 1
            if y > ANDAR:
                break
            alto = "s" if dz > ante[1] else "n" if dz < ante[1] else "e" if dx > ante[0] else "w"
            if dx == 4 and dz == 1:
                alto = "s"
            c.esc(x, y, z, "stone_brick_stairs", alto)
            if y <= 4:
                for k in range(1, y):
                    c.set(x, k, z, "stone_bricks")
            else:
                c.set(x, y - 1, z, "stone_bricks")  # viga sob o degrau: nada fica só na diagonal
        passos.append((x, y, z))
        ante = (dx, dz)
    furo = {(x, z) for x, yy, z in passos if ANDAR - 3 <= yy < ANDAR}
    degraus = {(x, z) for x, yy, z in passos if yy == ANDAR}
    for dx in range(-4, 5):
        for dz in range(-4, 5):
            x, z = cx + dx, cz + dz
            if (x, z) not in furo and (x, z) not in degraus:
                c.set(x, ANDAR, z, "spruce_planks" if _h(x, z, 94) < .75 else "stone_bricks")
            c.ar(x, ANDAR + 1, z, x, ANDAR + 4, z)
    c.set(cx - 2, ANDAR + 1, cz + 3, "chest", **{"minecraft:cardinal_direction": "north"})
    c.set(cx + 1, ANDAR + 1, cz + 3, "soul_lantern", hanging=False)
    c.set(cx - 3, ANDAR + 1, cz + 3, "barrel", facing_direction=1)
    c.set(cx - 4, ANDAR + 1, cz - 2, "web")


# ------------------------------------------------------------------ salão
SX0, SX1, SZ0, SZ1 = -5, 11, -2, 22
BEIRA = 13
VAO_Z = range(0, 4)  # passagem para o trono


def salao(c):
    cx = 3
    meia = 8
    for x in range(SX0, SX1 + 1):
        for z in range(SZ0, SZ1 + 1):
            for y in range(-3, 0):
                c.set(x, y, z, "cobbled_deepslate")
            v = _h(x // 2, z // 2, 101)
            c.set(x, 0, z, "polished_andesite" if v < .3 else "tuff_bricks" if v < .65 else "cracked_stone_bricks" if v < .85 else "cobblestone")
            if abs(x - cx) <= 1:
                c.set(x, 0, z, "brown_terracotta" if _h(x, z, 102) < .55 else "red_terracotta" if _h(x, z, 103) < .4 else "tuff_bricks")
            c.ar(x, 1, z, x, BEIRA, z)
    # paredes com vãos altos; colunas salientes por fora e meias colunas por dentro
    colunas = (SZ0, 4, 10, 16, SZ1)
    for x, fora, dentro_ in ((SX0, -1, 1), (SX1, 1, -1)):
        for z in range(SZ0, SZ1 + 1):
            col = z in colunas
            janela = any(a + 2 <= z <= a + 4 for a in (4, 10, 16))
            h = BEIRA
            if x == SX1 and 11 <= z <= 21:  # trecho desabado do lado +x
                h = 5 + int(abs(z - 17) * 1.2) if not col else 11
            for y in range(1, h + 1):
                if x == SX0 and z in VAO_Z and y <= 5:  # passagem para o trono
                    continue
                if janela and 5 <= y <= 11 and not (y == 11 and z in (6, 8, 12, 14, 18, 20)):
                    continue
                c.pedra(x, y, z)
            for y in range(-SUB, 1):
                c.pedra(x, y, z, BASE)
            if col:
                for y in range(-SUB, h + 1):
                    if x + fora != -6:
                        c.pedra(x + fora, y, z, BASE if y < 3 else None)
                    c.set(x + dentro_, y, z, "polished_andesite" if y % 6 == 1 else "stone_bricks") if y > 0 else None
    # frente aberta: pilares, tesoura de madeira e empena
    for x in (SX0, SX0 + 1, SX1 - 1, SX1):
        for y in range(1, BEIRA + 1):
            c.pedra(x, y, SZ0)
    for x in (SX0, SX1):
        for y in range(-SUB, BEIRA - 1):
            c.pedra(x, y, SZ0 - 1)
        c.esc(x, BEIRA - 1, SZ0 - 1, "stone_brick_stairs", "s")
    for x in range(SX0, SX1 + 1):
        for z in (SZ0, 4, 10, 16, SZ1):  # tirantes
            if not (z == 16 and 1 <= x <= 7):
                c.set(x, BEIRA, z, "dark_oak_log", pillar_axis="x")
    for z in (SZ0, SZ1):
        for x in range(SX0 + 1, SX1):
            alto = BEIRA + meia - abs(x - cx)
            for y in range(BEIRA + 1, alto + 1):
                viga = x in (cx - 4, cx, cx + 4) or y == BEIRA + 4 or y >= alto - 0
                if z == SZ1:
                    c.pedra(x, y, z) if y <= BEIRA + 4 or viga else c.set(x, y, z, "spruce_planks")
                elif viga:
                    c.set(x, y, z, "dark_oak_log" if y != BEIRA + 4 else "stripped_dark_oak_log",
                          pillar_axis="x" if y == BEIRA + 4 else "y")
    for s in (-1, 1):  # mãos francesas na boca
        for i in range(3):
            c.esc(cx + s * (6 - i), BEIRA - 3 + i + 0, SZ0, "dark_oak_stairs", "e" if s > 0 else "w", True)
            c.set(cx + s * (6 - i) + s, BEIRA - 3 + i, SZ0, "dark_oak_planks")
        for y in range(1, BEIRA):
            c.set(cx + s * 7, y, SZ0, "stone_bricks")
    # telhado de duas águas: ripas em faixas, buracos e um rombo atrás
    for z in range(SZ0 - 1, SZ1 + 2):
        for s in (-1, 1):
            for i in range(0, meia + 2):
                x = cx + s * (meia + 1 - i)
                y = BEIRA + i
                rombo = (s > 0 and 9 <= z <= 19 and 1 <= i <= 6 - abs(z - 14) // 2 + int(_h(z, 111) * 2))
                furo = _h(x // 2, z // 2, 112) < .1 and i not in (0, meia + 1)
                if rombo or furo:
                    continue
                banda = "dark_oak" if (i % 3 == 0 or _h(x, z // 3, 116) < .35 or z in (SZ0 - 1, SZ1 + 1)) else "spruce"
                if i == meia + 1:
                    c.set(x, y, z, "dark_oak_log", pillar_axis="z")
                else:
                    c.esc(x, y, z, banda + "_stairs", "w" if s > 0 else "e")
                    if i:  # enchimento sob a escada (liga os degraus)
                        c.set(x, y - 1, z, "dark_oak_planks" if banda == "dark_oak" else "spruce_planks") if c.livre(x, y - 1, z) or (c.get(x, y - 1, z) or "").endswith("_stairs") is False else None
    for z in range(SZ0, SZ1 + 1, 6):  # caibros aparentes dentro do rombo
        for i in range(meia + 1):
            x = cx + (meia - i)
            c.set(x, BEIRA + i, z, "dark_oak_log", pillar_axis="y")
    # parede do fundo com janelão
    for x in range(SX0, SX1 + 1):
        for y in range(1, BEIRA + 1):
            if not (cx - 2 <= x <= cx + 2 and 6 <= y <= 12 - (abs(x - cx) == 2)):
                c.pedra(x, y, SZ1)
        for y in range(-SUB, 1):
            c.pedra(x, y, SZ1, BASE)
    bandeira(c, cx - 6, 11, SZ1, "x", 3, 8, 5)
    bandeira(c, cx + 4, 11, SZ1, "x", 3, 8, 6)
    # escombros do telhado junto à parede caída (corredor central livre)
    monte(c, 10, 17, 4.5, 4, 113, lambda x, z: x <= 6 or x > 14 or z > 21)
    r = random.Random(114)
    for _ in range(26):
        x, z = r.choice([-3, -2, 7, 8, 9]), r.randint(5, 21)
        if c.livre(x, 1, z):
            c.laje(x, 1, z, r.choice(LAJES + ("dark_oak_slab", "spruce_slab")))
    for x, z, h in ((-2, 7, 4), (8, 7, 2), (-2, 13, 2), (8, 1, 3)):  # tocos de colunas internas
        for y in range(1, h + 1):
            c.pedra(x, y, z)
        c.laje(x, h + 1, z, "stone_brick_slab")
    # degraus gastos na frente
    for x in range(SX0 + 1, SX1):
        if not 2 <= x <= 8 and _h(x, 115) < .7:
            c.laje(x, 1, SZ0 - 2, "stone_brick_slab")
    c.set(-4, 1, 9, "soul_torch", torch_facing_direction="top")
    c.set(10, 1, 3, "soul_torch", torch_facing_direction="top")
    for x, z in ((-3, 20), (9, 20), (-4, 2 - 3)):
        if c.livre(x, BEIRA - 1, z):
            c.set(x, BEIRA - 1, z, "web")
    for x, z in ((-4, 21), (-3, 21), (10, 21)):
        if c.livre(x, 1, z):
            c.set(x, 1, z, "web")


# ------------------------------------------------------------------ sala do trono
TC = (-20, -3)
RI, RO, RP = 12.6, 14.0, 14.7


def trono(c):
    cx, cz = TC
    for dx in range(-15, 16):
        for dz in range(-15, 16):
            x, z = cx + dx, cz + dz
            d = math.hypot(dx, dz)
            if d > RP:
                continue
            ang = math.degrees(math.atan2(dz, dx)) % 360
            pil = min(abs((ang - a + 180) % 360 - 180) for a in range(15, 360, 30)) * math.pi / 180 * d
            for y in range(-SUB, 0):
                c.set(x, y, z, "cobbled_deepslate")
            if d < RI:
                anel_ = "polished_deepslate" if 5.5 < d < 6.6 or 10.4 < d < 11.4 else "deepslate_tiles"
                if anel_ == "deepslate_tiles" and _h(x, z, 121) < .14:
                    anel_ = "cracked_deepslate_tiles"
                if d < 1.2 or (d < 6 and (dx == 0 or dz == 0)):
                    anel_ = "chiseled_deepslate" if d < 1.2 else "polished_blackstone_bricks"
                c.set(x, 0, z, anel_)
                c.ar(x, 1, z, x, 16, z)
                continue
            c.set(x, 0, z, "deepslate_bricks")
            if d < RO:
                for y in range(1, 9):
                    if y >= 4 and y <= 7 and pil >= 1.7 and dz < 9:
                        c.set(x, y, z, "air")
                    else:
                        c.pedra(x, y, z, TRONO)
            # nervuras externas e colunata do tambor
            if pil < 1.15 and d >= RO:
                for y in range(-SUB, 16):
                    c.set(x, y, z, _peso({"tuff_bricks": 3, "polished_tuff": 1, "deepslate_bricks": 1}, _h(x, y, z, 122)))
                c.esc(x, 16, z, "polished_blackstone_brick_stairs", ("w" if dx > 0 else "e") if abs(dx) > abs(dz) else ("n" if dz > 0 else "s"))
            for y in range(9, 15):
                if d < RO and pil < 1.35:
                    c.pedra(x, y, z, TRONO)
                elif d < RO:
                    c.set(x, y, z, "air")
            for y in (8, 15, 16):
                if d < RO + (.55 if y != 16 else 0):
                    c.pedra(x, y, z, NERVURA if y != 15 else TRONO)
            if d < RO and pil >= 1.35 and 1.35 <= pil < 2.1:  # ombros do arco
                c.pedra(x, 14, z, TRONO)
    # cúpula: casca de elipsoide com o rombo da lua virado para a frente
    def casca(dx, y, dz):
        return (dx / 14.2) ** 2 + (dz / 14.2) ** 2 + ((y - 16) / 9.6) ** 2
    for dx in range(-14, 15):
        for dz in range(-14, 15):
            for y in range(17, 26):
                v = casca(dx, y, dz)
                if v > 1.0:
                    continue
                if all(casca(dx + a, y + b, dz + d) <= 1.0 for a, b, d in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, 0, 1), (0, 0, -1))) and v < .76:
                    c.set(cx + dx, y, cz + dz, "air")
                    continue
                rombo = math.dist((dx, y, dz), (2, 22, -9)) < 6.4 + (_h(dx // 2, y // 2, dz // 2, 123) - .5) * 3
                furos = any(math.dist((dx, y, dz), p) < q for p, q in (((-8, 22, 3), 2.8), ((6, 23, 5), 2.4), ((-2, 25, -1), 2.0)))
                if rombo or furos:
                    continue
                ang = math.degrees(math.atan2(dz, dx)) % 30
                c.pedra(cx + dx, y, cz + dz, NERVURA if 10 <= ang <= 20 else DOMO)
    for dx in range(-2, 3):  # lanterna no topo
        for dz in range(-2, 3):
            if abs(dx) + abs(dz) <= 3:
                c.set(cx + dx, 26, cz + dz, "polished_blackstone_bricks")
                c.set(cx + dx, 25, cz + dz, "polished_blackstone_bricks")
            if abs(dx) + abs(dz) == 2 and _h(dx, dz, 124) < .7:
                c.set(cx + dx, 27, cz + dz, "polished_blackstone_brick_wall", wall_post_bit=True)
    # portal cego na frente (só a moldura) e passagem para o salão no lado +x
    for x in range(cx - 4, cx + 5):
        for z in range(cz - 16, cz - 12):
            if math.hypot(x - cx, z - cz) < RP + 1.2 and math.hypot(x - cx, z - cz) >= RO:
                k = abs(x - cx)
                for y in range(-SUB, 9):
                    if k == 4 and y <= 7 or (y in (7, 8) and k <= 3):
                        c.pedra(x, y, z, BASE)
    for z in VAO_Z:
        for x in range(cx + 9, SX0 + 1):
            d = math.hypot(x - cx, z - cz)
            if d < RI - .5:
                continue
            c.set(x, 0, z, "polished_deepslate")
            for y in range(1, 6):
                c.set(x, y, z, "air")
            if d >= RI:
                c.set(x, 6, z, "polished_blackstone_bricks")
    for x in range(cx + 12, SX0):
        for z in (VAO_Z[0] - 1, VAO_Z[-1] + 1):
            if math.hypot(x - cx, z - cz) >= RI:
                for y in range(-SUB, 7):
                    c.pedra(x, y, z, TRONO)
    # pilares quebrados só na borda (r ~ 12), alturas desiguais
    for i, (ang, h) in enumerate(((50, 11), (80, 5), (105, 13), (135, 3), (225, 8), (255, 13), (285, 4), (315, 9))):
        a = math.radians(ang)
        x, z = cx + round(12.1 * math.cos(a)), cz + round(12.1 * math.sin(a))
        for y in range(1, h + 1):
            c.set(x, y, z, "chiseled_deepslate" if y in (1, 8) else "polished_blackstone" if y % 4 else "polished_blackstone_bricks")
        c.laje(x, h + 1, z, "polished_blackstone_slab")
    # trono no lado -x, de frente para a porta
    tx = cx - 12
    for z in range(cz - 3, cz + 4):
        c.set(tx, 1, z, "polished_blackstone_bricks")
    for z in range(cz - 1, cz + 2):
        for y in (2, 3, 4):
            c.set(tx, y, z, "chiseled_polished_blackstone" if (y, z) == (4, cz) else "polished_blackstone")
    c.set(tx, 5, cz, "polished_blackstone")
    c.set(tx, 6, cz, "gilded_blackstone")
    for z, high in ((cz - 1, "s"), (cz + 1, "n")):
        c.esc(tx, 5, z, "polished_blackstone_stairs", high)
    for z in (cz - 1, cz + 1):
        c.set(tx + 1, 1, z, "polished_blackstone_wall", wall_post_bit=True)
    for z in (cz - 3, cz + 3):
        c.set(tx, 2, z, "soul_lantern", hanging=False)
    bandeira(c, cx - 13, 7, cz - 6, "z", 2, 6, 7)
    bandeira(c, cx - 13, 7, cz + 5, "z", 2, 6, 8)
    c.set(cx - 10, 1, cz + 7, "chest", **{"minecraft:cardinal_direction": "east"})
    for ang in (65, 295):
        a = math.radians(ang)
        c.set(cx + round(12 * math.cos(a)), 1, cz + round(12 * math.sin(a)), "soul_torch", torch_facing_direction="top")
    for ang in (30, 150, 195, 345):
        a = math.radians(ang)
        x, z = cx + round(12 * math.cos(a)), cz + round(12 * math.sin(a))
        for y in (13, 14):
            if c.livre(x, y, z):
                c.set(x, y, z, "web")


# ------------------------------------------------------------------ pátio
def galpao(c):
    """galpão de armas arruinado (telhado de madeira à esquerda do salão), com um baú"""
    for x in (18, 28):
        for z in (14, 18, 22):
            h = 5 if x == 18 or z == 22 else 3
            for y in range(1, h + 1):
                c.set(x, y, z, "dark_oak_log", pillar_axis="y")
    for x in range(19, 28):
        for y in range(1, 4 if x < 24 else 2):
            c.pedra(x, y, 22)
    for z in range(13, 24):
        for i in range(6):
            for x, high in ((17 + i, "e"), (29 - i, "w")):
                if _h(x, z // 2, 131) < (.55 if x > 23 and z < 19 else .08):
                    continue
                c.esc(x, 5 + i, z, "spruce_stairs" if i % 3 else "dark_oak_stairs", high)
                if i:
                    c.set(x, 4 + i, z, "spruce_planks")
        c.set(23, 10, z, "dark_oak_log", pillar_axis="z")
    for z in (14, 22):
        for x in range(19, 28):
            c.set(x, 5, z, "dark_oak_log", pillar_axis="x")
    c.set(21, 1, 20, "chest", **{"minecraft:cardinal_direction": "north"})
    c.set(20, 1, 20, "barrel", facing_direction=1)
    c.set(19, 1, 20, "barrel", facing_direction=1)
    c.set(19, 2, 20, "barrel", facing_direction=1)
    c.set(25, 1, 20, "composter", composter_fill_level=3)


def fonte(c):
    cx, cz = 13, -16
    for dx in range(-4, 5):
        for dz in range(-4, 5):
            d = math.hypot(dx, dz)
            x, z = cx + dx, cz + dz
            if d <= 4.3:
                c.set(x, 0, z, "mossy_stone_bricks" if _h(x, z, 141) < .5 else "stone_bricks")
            if 2.9 < d <= 4.3:
                if not (dx < -1 and dz < 1):  # borda partida
                    c.pedra(x, 1, z, MUSGO)
            elif d <= 2.9 and _h(x, z, 142) < .3:
                c.set(x, 1, z, "moss_carpet")
    for y in range(1, 5):
        c.set(cx, y, cz, "chiseled_stone_bricks" if y == 1 else "mossy_stone_bricks")
    for dx, dz, h in ((1, 0, "w"), (-1, 0, "e"), (0, 1, "n")):
        c.esc(cx + dx, 4, cz + dz, "mossy_stone_brick_stairs", h, True)
    c.laje(cx, 5, cz, "mossy_cobblestone_slab")
    monte(c, 9.5 + 0, -19, 2, 2, 143, lambda x, z: x <= 8)


def ruinas_patio(c):
    """colunas partidas e muretas de prédios sumidos, como o miolo do concept"""
    r = random.Random(151)
    for x, z, h in ((-2, -10, 6), (-2, -16, 3), (11, -8, 5), (11, -3, 2), (-2, -5, 2), (14, -3, 7), (16, 4, 4),
                    (16, 9, 2), (-4, -22, 4), (13, -24, 2), (-9, -21, 3), (-14, -23, 5), (27, 5, 3), (31, -16, 4)):
        for y in range(1, h + 1):
            c.pedra(x, y, z, MUSGO if y < 3 else None)
        if h > 3:
            c.pedra(x + 1, 1, z, ENTULHO)
            c.esc(x + 1, 2, z, "stone_brick_stairs", "w")
        c.laje(x, h + 1, z, r.choice(LAJES))
    for x0, z0, x1, z1 in ((-12, -24, -6, -24), (13, 3, 13, 12), (26, -20, 33, -20), (20, 4, 20, 10)):
        for x in range(x0, x1 + 1):
            for z in range(z0, z1 + 1):
                h = int(_h(x, z, 152) * 4)
                for y in range(1, h + 1):
                    c.pedra(x, y, z)
    for cx, cz, rr, a, s in ((-6, -15, 3.5, 3, 1), (13, 6, 3, 2, 2), (31, 10, 4, 4, 3), (-30, -22, 4, 4, 4), (30, 30, 4, 5, 5),
                             (-6, 30, 5, 4, 6), (-24, 33, 3, 3, 7), (-12, 17, 4, 3, 8), (-31, 31, 3, 3, 9), (-25, -23, 3, 2, 10)):
        monte(c, cx, cz, rr, a, 160 + s, lambda x, z: 0 <= x <= 10 and z < -1)
    # viga caída e telhado desabado perto do canto da frente (+x)
    for i in range(10):
        for j in range(5):
            x, z = 22 + i, -24 + j
            h = 1 + (i + j) // 4
            if _h(x, z, 171) < .75:
                for y in range(1, h):
                    if c.livre(x, y, z):
                        c.set(x, y, z, "dark_oak_planks")
                c.esc(x, h, z, "spruce_stairs" if j % 2 else "dark_oak_stairs", "e")
    for i in range(8):
        c.set(-9 + i // 3 - 3, 1, -12 + i, "dark_oak_log", pillar_axis="z")


def vegetacao(c):
    r = random.Random(181)
    for cx, cz, n in ((24, -22, 4), (27, -21, 3), (-10, -20, 3), (16, -2, 3), (-6, -8, 2), (30, 24, 4), (14, -17, 2), (-4, 34, 3), (-30, 30, 3), (31, 3, 3), (20, 32, 4)):
        for dx in range(-2, 3):
            for dz in range(-2, 3):
                x, z = cx + dx, cz + dz
                y = 1
                while y < 14 and not c.livre(x, y, z):
                    y += 1
                h = n - abs(dx) - abs(dz) + r.randint(-1, 0)
                for k in range(h):
                    if c.livre(x, y + k, z):
                        c.set(x, y + k, z, r.choice(["spruce_leaves", "spruce_leaves", "oak_leaves", "azalea_leaves"]), persistent_bit=True)
    solo = ("moss_block", "podzol", "coarse_dirt", "mossy_cobblestone")
    for x in range(-34, 35):
        for z in range(-27, 36):
            if c.get(x, 0, z) and c.get(x, 0, z)[10:] in solo and c.livre(x, 1, z) and not 1 <= x <= 9 and math.hypot(x - TC[0], z - TC[1]) > 16 and r.random() < .2:
                if c.get(x, 0, z)[10:] == "mossy_cobblestone":
                    c.set(x, 1, z, "moss_carpet")
                else:
                    c.set(x, 0, z, r.choice(["moss_block", "podzol", "grass_block"]))
                    c.set(x, 1, z, r.choice(["short_grass", "short_grass", "fern"]))
    # hera pendurada nas faces
    cand = [(x, y, z) for x in range(X0 + 1, X1) for y in range(5, 20) for z in range(Z0 + 1, Z1)
            if c.livre(x, y, z) and math.hypot(x - TC[0], z - TC[1]) > 15.5 and max(abs(x - MESTRA[0]), abs(z - MESTRA[1])) > 4]
    r.shuffle(cand)
    feitos = 0
    for x, y, z in cand:
        for dx, dz, bit in ((0, 1, 1), (-1, 0, 2), (0, -1, 4), (1, 0, 8)):
            if (c.get(x + dx, y, z + dz) or "")[10:] in ("stone_bricks", "mossy_stone_bricks", "mossy_cobblestone", "cobblestone", "andesite", "cracked_stone_bricks"):
                for k in range(r.randint(2, 5)):
                    s = c.get(x + dx, y - k, z + dz) or ""
                    if not c.livre(x, y - k, z) or y - k < 1 or not s or s == AIR or any(q in s for q in ("stairs", "slab", "leaves", "wall", "vine", "wool")):
                        break
                    c.set(x, y - k, z, "vine", vine_direction_bits=bit)
                feitos += 1
                break
        if feitos >= 150:
            break
    for x, y, z in ((3, 4, -33), (10, 1, -23)):
        pass
    for x, z in ((0, -24), (10, -12), (-3, -2 - 4)):
        if c.livre(x, 1, z) and not c.livre(x, 0, z):
            c.set(x, 1, z, "soul_torch", torch_facing_direction="top")


# ------------------------------------------------------------------ marcos
def marcos():
    cx, cz = TC
    mx, mz = MESTRA
    p = lambda x, y, z, **k: dict(dx=x, dy=y, dz=z, **k)
    return {
        "chests": [p(mx - 2, ANDAR + 1, mz + 3), p(cx - 10, 1, cz + 7), p(-16, 1, 30), p(21, 1, 20)],
        "boss": p(cx, 1, cz, radius=11),
        "guards": [p(-3, 1, -19), p(12, 1, -5), p(14, 1, 16),
                   p(-16, alt_muro(0, -16) + 1, -28), p(20, alt_muro(0, 20) + 1, -28), p(36, alt_muro(1, -8) + 1, -8)],
        "entrance": p(5, 1, -36),
    }


def liberar_marcos(c, m):
    for p in m["guards"] + [m["boss"], m["entrance"]]:
        x, y, z = p["dx"], p["dy"], p["dz"]
        for k in range(3):
            c.set(x, y + k, z, "air")
        if c.livre(x, y - 1, z):
            c.pedra(x, y - 1, z)


def acabamento(c):
    """apaga o que ficou solto e liga muros/cercas (a estrutura não recalcula sozinha)"""
    cheios = {p for p, (n, _) in c.g.b.items() if n != AIR}
    visto = {p for p in cheios if p[1] <= SUB}
    fila = list(visto)
    while fila:
        x, y, z = fila.pop()
        for q in ((x + 1, y, z), (x - 1, y, z), (x, y + 1, z), (x, y - 1, z), (x, y, z + 1), (x, y, z - 1)):
            if q in cheios and q not in visto:
                visto.add(q)
                fila.append(q)
    for p in sorted(cheios - visto):
        c.g.b[p] = (AIR, ())
    # apoio de plantas, tochas e afins (inclui o que perdeu o bloco de baixo)
    for (x, y, z), (n, _) in sorted(c.g.b.items()):
        if n[10:] in ("moss_carpet", "short_grass", "fern", "soul_torch", "soul_lantern"):
            base = c.g.b.get((x, y - 1, z), (AIR,))[0]
            if base == AIR or any(k in base for k in ("slab", "stairs", "vine", "web", "carpet", "grass", "fern", "torch")):
                c.g.b[x, y, z] = (AIR, ())
    for (x, y, z), (n, st) in sorted(c.g.b.items()):
        if n.endswith("_wall"):
            con = {}
            for nome, (dx, dz) in (("north", (0, -1)), ("south", (0, 1)), ("east", (1, 0)), ("west", (-1, 0))):
                m = c.g.b.get((x + dx, y, z + dz), (AIR,))[0]
                ok = m != AIR and not any(k in m for k in ("stairs", "slab", "carpet", "vine", "leaves", "web", "torch", "lantern", "grass"))
                con["wall_connection_type_" + nome] = "short" if ok else "none"
            c.g.set(x, y, z, n, wall_post_bit=True, **con)


@lru_cache(maxsize=None)
def cena():
    c = Cena()
    chao(c)
    muralha(c)
    ruinas_patio(c)
    fonte(c)
    galpao(c)
    torre_caida(c)
    torre_oeste(c)
    torre_direita(c)
    trono(c)
    salao(c)
    torre_mestra(c)
    vegetacao(c)
    liberar_marcos(c, marcos())
    acabamento(c)
    return c


def peca(nome):
    x0, x1, z0, z1 = PECAS[nome]
    g = cena().g
    sel = {(x + X0 - x0, y, z + Z0 - z0): v for (x, y, z), v in g.b.items()
           if x0 <= x + X0 <= x1 and z0 <= z + Z0 <= z1}
    b = Build(nome, x1 - x0 + 1, max(y for (_, y, _), v in sel.items() if v[0] != AIR) + 1, z1 - z0 + 1)
    b.b = {p: v for p, v in sel.items() if p[1] < b.size[1]}
    return b


def _fn(nome):
    def f():
        return peca(nome)
    f.__name__ = nome
    return f


TUDO = [_fn(n) for n in PECAS]


def posicao(nome):
    x0, x1, z0, z1 = PECAS[nome]
    return {"id": nome, "dx": x0 + (x1 - x0 + 1) // 2, "dz": z0 + (z1 - z0 + 1) // 2, "dy": -SUB, "facing": 0}


LAYOUT = {
    "footprint": 44,
    "landmark": "castelo_torre_mestra",
    "buildings": [posicao(n) for n in PECAS],
    "props": [],
    "ground": [{"block": "minecraft:" + k, "weight": w} for k, w in
               (("grass_block", 14), ("coarse_dirt", 36), ("podzol", 32), ("dirt_with_roots", 12), ("mossy_cobblestone", 6))],
    "paths": [{"from": [a, b], "to": [d, e], "block": "minecraft:coarse_dirt"} for (a, b), (d, e) in
              (((4, -52), (4, -41)), ((4, -42), (-14, -45)), ((-14, -45), (-34, -43)), ((4, -46), (20, -43)), ((20, -43), (42, -36)), ((42, -36), (43, -10)))],
    "notes": ("Castelo do Rei Sitiado: peças de caixas disjuntas que se emendam sem costura (todas facing 0, dy -5: "
              "5 camadas de fundação). Pontos de baú, chefe, guardas e entrada em castelo_marcos.json (dx/dz relativos ao "
              "centro, dy relativo à camada do chão; 1 = em pé no piso). Floresta escura, névoa e luar ficam por conta do gerador."),
}


# ------------------------------------------------------------------ checagem
MOLE = ("air", "soul_torch", "short_grass", "fern", "moss_carpet", "vine")


def checar():
    c, m, erros = cena(), marcos(), []
    g = c.g.b
    cheios = {p for p, (n, _) in g.items() if n != AIR}
    visto = {p for p in cheios if p[1] <= SUB}
    fila = list(visto)
    while fila:
        x, y, z = fila.pop()
        for q in ((x + 1, y, z), (x - 1, y, z), (x, y + 1, z), (x, y - 1, z), (x, y, z + 1), (x, y, z - 1)):
            if q in cheios and q not in visto:
                visto.add(q)
                fila.append(q)
    erros += [f"solto {p}" for p in sorted(cheios - visto)]
    for (x, y, z), (n, st) in g.items():
        s = n[10:]
        if s.endswith("leaves") and not dict(st).get("persistent_bit"):
            erros.append("folha sem persistent_bit")
        if s in ("gravel", "sand", "red_sand", "water", "lava") or "concrete_powder" in s:
            erros.append(f"bloco proibido {s}")
        if s == "vine":
            dx, dz = {1: (0, 1), 2: (-1, 0), 4: (0, -1), 8: (1, 0)}[dict(st)["vine_direction_bits"]]
            if g.get((x + dx, y, z + dz), (AIR,))[0] == AIR:
                erros.append(f"cipó sem apoio {(x, y, z)}")
        if s in ("soul_torch", "soul_lantern", "moss_carpet", "short_grass", "fern") and g.get((x, y - 1, z), (AIR,))[0] == AIR:
            erros.append(f"sem apoio {s} {(x, y, z)}")
    # peças: disjuntas, dentro do limite e cobrindo tudo
    nomes = list(PECAS)
    for i, a in enumerate(nomes):
        ax0, ax1, az0, az1 = PECAS[a]
        if ax1 - ax0 + 1 > 32 or az1 - az0 + 1 > 32 or SUB + TOPO + 1 > 48:
            erros.append(f"peça grande demais {a}")
        for b in nomes[i + 1:]:
            bx0, bx1, bz0, bz1 = PECAS[b]
            if ax0 <= bx1 and bx0 <= ax1 and az0 <= bz1 and bz0 <= az1:
                erros.append(f"peças sobrepostas {a} {b}")
    for x, y, z in cheios:
        if not any(a <= x + X0 <= b and d <= z + Z0 <= e for a, b, d, e in PECAS.values()):
            erros.append(f"bloco fora das peças {(x + X0, y - SUB, z + Z0)}")
            break

    def vazio(x, y, z):  # sem definição acima do chão = ar; na camada do chão = terreno
        n = c.get(x, y, z)
        return y > 0 if n is None else n[10:] in MOLE

    def piso(x, y, z):
        return not vazio(x, y, z)
    # marcos
    for p in m["guards"] + [m["boss"], m["entrance"]]:
        x, y, z = p["dx"], p["dy"], p["dz"]
        if not piso(x, y - 1, z) or not all(vazio(x, y + k, z) for k in range(3)):
            erros.append(f"marco sem piso/folga {p}")
    for p in m["chests"]:
        x, y, z = p["dx"], p["dy"], p["dz"]
        if c.get(x, y, z) != "minecraft:chest" or not vazio(x, y + 1, z) or vazio(x, y - 1, z):
            erros.append(f"baú {p} {c.get(x, y, z)}")
    total = sum(n == "minecraft:chest" for n, _ in g.values())
    if total != 4:
        erros.append(f"{total} baús (esperado 4)")
    # arena: raio 11 livre, piso cheio e plano, 8 de pé-direito
    cx, cz = TC
    for dx in range(-11, 12):
        for dz in range(-11, 12):
            if dx * dx + dz * dz <= 121:
                x, z = cx + dx, cz + dz
                if vazio(x, 0, z) or not all(vazio(x, y, z) for y in range(1, 9)):
                    erros.append(f"arena obstruída {(dx, dz)}")

    def anda(a, alvo, larg):
        def ok(x, y, z):
            for i in range(-larg, larg + 1):
                for j in range(-larg, larg + 1):
                    if not all(vazio(x + i, y + k, z + j) for k in range(3)):
                        return False
            return piso(x, y - 1, z) and all(piso(x + i, y - 1, z + j) for i in range(-larg, larg + 1) for j in range(-larg, larg + 1) if larg)
        fila, visto = [a], {a}
        while fila:
            x, y, z = fila.pop()
            if alvo(x, y, z):
                return True
            for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                for dy in (0,) if larg else (0, 1, -1):
                    q = (x + dx, y + dy, z + dz)
                    if q not in visto and X0 < q[0] < X1 and 1 <= q[1] <= TOPO and Z0 < q[2] < Z1 and ok(*q):
                        visto.add(q)
                        fila.append(q)
        return False
    e = m["entrance"]
    ini = (e["dx"], e["dy"], e["dz"])
    if not anda(ini, lambda x, y, z: (x, z) == (cx, cz), 1):
        erros.append("sem caminho 3x3 da brecha ao chefe")
    if not anda(ini, lambda x, y, z: (x, z) == (cx - 9, cz), 1):
        erros.append("sem caminho até o trono")
    b = m["chests"][0]
    if not anda(ini, lambda x, y, z: y == b["dy"] and abs(x - b["dx"]) + abs(z - b["dz"]) == 1, 0):
        erros.append("torre mestra não sobe até o baú")
    for p in m["chests"][1:]:
        if not anda(ini, lambda x, y, z: y == p["dy"] and abs(x - p["dx"]) + abs(z - p["dz"]) <= 2, 0):
            erros.append(f"baú inalcançável {p}")
    for er in erros[:40]:
        print("ERRO", er)
    print("checagem:", "OK" if not erros else f"{len(erros)} erros")
    return not erros


# ------------------------------------------------------------------ prévias
def do_chao(b):
    """corta as camadas enterradas para a prévia"""
    o = Build(b.name, b.size[0], b.size[1] - SUB, b.size[2])
    o.b = {(x, y - SUB, z): v for (x, y, z), v in b.b.items() if y >= SUB}
    return o


def montado(yaw, pitch, escala, mata=True, cut=None):
    R = 52
    v = Build("castelo", 2 * R + 1, TOPO + 1, 2 * R + 1)
    pal = {g["block"]: g["weight"] for g in LAYOUT["ground"]}
    for x in range(-R, R + 1):
        for z in range(-R, R + 1):
            if math.hypot(x, z) <= R + 2:
                v.b[x + R, 0, z + R] = (_peso(pal, _h(x // 3, z // 3, 201) * .7 + _h(x, z, 202) * .3), ())
    for p in LAYOUT["paths"]:
        (x0, z0), (x1, z1) = p["from"], p["to"]
        n = max(abs(x1 - x0), abs(z1 - z0), 1)
        for i in range(n + 1):
            for a in (0, 1, 2):
                for b in (0, 1):
                    k = (R + x0 + (x1 - x0) * i // n + a, 0, R + z0 + (z1 - z0) * i // n + b)
                    if 0 <= k[0] <= 2 * R and 0 <= k[2] <= 2 * R:
                        v.b[k] = (p["block"], ())
    for (x, y, z), c in cena().g.b.items():
        if y >= SUB and (cut is None or y - SUB <= cut):
            v.b[x + X0 + R, y - SUB, z + Z0 + R] = c
    mj = ROOT / "art/vilas/castelo_mata.json"
    if mata and mj.exists():
        import castelo_mata
        B = {b.name: b for b in (f() for f in castelo_mata.TUDO)}
        for p in json.loads(mj.read_text())["props"]:
            b = B[p["id"]]
            from vila_kit import girar
            w, d, g = girar(b, p.get("facing", 0))
            for (x, y, z), c in g.items():
                k = (R + p["dx"] - w // 2 + x, p.get("dy", 0) + y, R + p["dz"] - d // 2 + z)
                if all(0 <= q < s for q, s in zip(k, v.size)):
                    v.b[k] = c
    return render(v, yaw, pitch, escala, ground=False, bg=(52, 66, 86))


def estreita(path, maximo=1590):
    im = Image.open(path)
    if im.width > maximo:
        im.resize((maximo, round(im.height * maximo / im.width)), Image.LANCZOS).save(path)


def folha():
    cena_ = montado(8, 27, 11)
    conceito = Image.open(ROOT / "docs/concept/ref_raw/estr_castelo_ruinas_1.webp").convert("RGB")
    W = cena_.width
    conceito = conceito.resize((W, round(conceito.height * W / conceito.width)))
    s = Image.new("RGB", (W, conceito.height + cena_.height + 8), (30, 32, 36))
    s.paste(conceito, (0, 0))
    s.paste(cena_, (0, conceito.height + 8))
    s.save(ROOT / "art/vilas/previews/castelo_folha.png")
    estreita(ROOT / "art/vilas/previews/castelo_folha.png")


if __name__ == "__main__":
    sys.modules.setdefault("castelo", sys.modules[__name__])
    prev = ROOT / "art/vilas/previews"
    ok = checar()
    for f in TUDO:
        b = f()
        b.save(ROOT / f"addon/BP/structures/fendas/{b.name}.mcstructure")
        if "--sem-folhas" not in sys.argv:
            sheet(do_chao(b), prev / f"{b.name}.png", scale=12, cut=10 if "trono" in b.name or "salao" in b.name else b.size[1])
            estreita(prev / f"{b.name}.png")
        print(b.name, b.size, sum(n != AIR for n, _ in b.b.values()), "blocos")
    (ROOT / "art/vilas/castelo_layout.json").write_text(json.dumps(LAYOUT, ensure_ascii=False, indent=1) + "\n")
    (ROOT / "art/vilas/castelo_marcos.json").write_text(json.dumps(marcos(), ensure_ascii=False, indent=1) + "\n")
    folha()
    sys.exit(0 if ok else 1)
