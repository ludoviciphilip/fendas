"""Mina do Deserto (docs/concept/ref_raw/estr_mina_deserto_1.webp): bacia escavada em terraços de arenito vista da borda,
portal monumental entalhado no fundo, fosso raso com passarelas de madeira e trilhos, guindaste e colunas quebradas.

O terreno é uma única função altura(X, Z) em coordenadas do centro, fatiada nas peças (+x é a esquerda na imagem).
Rodar: /usr/bin/python3 art/vilas/mina_deserto.py
"""
import random, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from masmorra_comum import *

ARENITO = {"sandstone": 6, "cut_sandstone": 1, "smooth_sandstone": 1}
ROCHA = ARENITO
PORTAL = {"packed_mud": 7, "brown_terracotta": 1}
SOMBRA = {"brown_terracotta": 4, "packed_mud": 1}
TOPO = {"sand": 6, "sandstone": 3, "smooth_sandstone": 3}
PROF = 4  # fosso
PISO = G - PROF


def ruido(X, Z, passo, sal):
    """ruído de valor determinístico em [0,1)"""
    v = lambda i, k: random.Random(i * 7919 + k * 104729 + sal).random()
    i, k = X // passo, Z // passo
    fx, fz = X / passo - i, Z / passo - k
    return (v(i, k) * (1 - fx) + v(i + 1, k) * fx) * (1 - fz) + (v(i, k + 1) * (1 - fx) + v(i + 1, k + 1) * fx) * fz


def altura(X, Z):
    """topo do terreno da coluna, em blocos acima do chão do mundo (negativo = fosso)"""
    a = abs(X)
    n = ruido(X, Z, 4, 1 if X < 0 else 2)
    if a <= 12 and Z <= -12:
        if Z <= -23:
            return 0
        return -max(1, min(PROF, 13 - a, Z + 23))
    if a <= 9 and Z <= -9:
        return 0
    t = max(0, min(1, (Z + 21) / 15))
    h = min(max(0, a - 12) * (1.3 + .5 * t), 7 + 7 * t)
    if Z >= -8:
        if a <= 9:
            h = 14 + (Z + 8) * .25 - max(0, a - 5) * .5
        else:
            h = max(h, min(15, 4 + (Z + 8) * 1.6 + (a - 10) * 1.3) - max(0, a - 17) * 1.1)
    # contorno arredondado, descendo em degraus para o deserto
    d = (a ** 4 + (abs(Z) * 1.02) ** 4) ** .25
    h = min(h, (27.5 - d) * 2.2 + 1, (24 - a) * 2.6 + 2, (23 - Z) * 2.6 + 2)
    if h < 1:
        return 0
    if a <= 6 and Z >= -8:
        return round(h + (n > .6) - (n < .35))
    return max(1 if a > 13 else 0, int((h + n * 3 - 1.5) // 2) * 2 + (ruido(X, Z, 2, 9) > .62))


def face(r, X, y, Z, h):
    """y = altura acima do chão; estratos quentes, mais escuros no fosso"""
    if y < 0:
        return pick(r, {"packed_mud": 3, "brown_terracotta": 1, "sandstone": 1} if y < -1 else {"packed_mud": 1, "orange_terracotta": 1, "sandstone": 1})
    f = y + (ruido(X, Z, 9, 5) > .5)
    if f % 4 == 1:
        return pick(r, {"smooth_red_sandstone": 3, "red_sandstone": 2} if f % 8 == 1 else {"packed_mud": 3, "orange_terracotta": 1})
    if f % 4 == 3:
        return pick(r, {"yellow_terracotta": 1, "sandstone": 2})
    return pick(r, ARENITO)


def terreno(b, r, X0, Z0, off):
    """off = camada da peça que fica no chão do mundo"""
    W, H, D = b.size
    for x in range(W):
        for z in range(D):
            X, Z = X0 + x, Z0 + z
            h = altura(X, Z)
            topo = off + h
            for y in range(topo):
                b.set(x, y, z, face(r, X, y - off, Z, h))
            if h < 0:
                m = pick(r, {"sand": 3, "packed_mud": 2, "brown_terracotta": 1})
                if h > -PROF:
                    m = pick(r, {"sand": 3, "sandstone": 2, "packed_mud": 1})
            else:
                red = ruido(X, Z, 5, 3) > (.7 if h <= 6 else .8)
                m = pick(r, {"red_sand": 2, "sand": 1} if red else TOPO)
            b.set(x, topo, z, "sandstone" if topo == 0 and m in ("sand", "red_sand") else m)
            for y in range(topo + 1, off + 1):
                b.set(x, y, z, "air")


def local(b, X0, Z0, off):
    """devolve f(X, y, Z, bloco, **estado) em coordenadas do mundo, ignorando o que cai fora da peça"""
    def f(X, y, Z, bloco, **st):
        put(b, X - X0, off + y, Z - Z0, bloco, **st)
    return f


def coluna(b, X0, Z0, off, r, X, Z, alt, quebrada):
    """coluna 2x2 meio enterrada: nasce do ponto mais baixo do terreno sob ela"""
    f = local(b, X0, Z0, off)
    hs = [altura(X + i, Z + k) for i in (0, 1) for k in (0, 1)]
    base, fim = min(hs), max(hs) + alt
    for i in (0, 1):
        for k in (0, 1):
            topo = fim - (quebrada and r.randint(0, 3))
            for y in range(base + 1, topo + 1):
                f(X + i, y, Z + k, "cut_red_sandstone" if y in (max(hs) + 1, max(hs) + 2, fim - 1) else pick(r, {"cut_sandstone": 3, "smooth_sandstone": 1}))
    if not quebrada:
        for i in range(-1, 3):
            for k in range(-1, 3):
                if i in (0, 1) and k in (0, 1):
                    f(X + i, fim + 1, Z + k, "cut_red_sandstone")
                elif i in (0, 1) or k in (0, 1):
                    f(X + i, fim, Z + k, "red_sandstone_stairs", weirdo_direction=STAIR_["e" if i < 0 else "w" if i > 1 else "s" if k < 0 else "n"], upside_down_bit=True)
    else:  # tambores caídos ao pé
        for i, k in ((-2, 0), (-1, 0), (2, -1)):
            f(X + i, altura(X + i, Z + k) + 1, Z + k, "cut_sandstone")


STAIR_ = {"e": 0, "w": 1, "s": 2, "n": 3}
# (X, Z, altura, quebrada)
COLUNAS = [(18, -17, 14, False), (15, -22, 6, True), (21, -5, 9, False), (-20, -18, 11, True), (-19, -4, 10, False), (-15, -22, 5, True)]


def colunas(b, X0, Z0, off, r):
    for X, Z, alt, q in COLUNAS:
        if X0 <= X < X0 + b.size[0] and Z0 <= Z < Z0 + b.size[2]:
            coluna(b, X0, Z0, off, r, X, Z, alt, q)


def poste(b, x, y, z, bloco="dark_oak_fence", **st):
    """desce a partir de y até encontrar apoio"""
    while y >= 0 and vazio(b, x, y, z):
        b.set(x, y, z, bloco, **st)
        y -= 1


def portal(b, r, cx, zp):
    g = G
    def s(dx, y, dz, bloco):
        put(b, cx + dx, g + y, zp + dz, bloco)
    def esc(dx, y, dz, bloco, lado, top=False):
        b.stair(cx + dx, g + y, zp + dz, bloco, lado, top=top)
    for dx in range(-8, 9):
        a = abs(dx)
        alto = 23 if 5 <= a <= 7 else 22 if a <= 4 else 20
        for y in range(1, alto + 1):
            s(dx, y, 0, pick(r, SOMBRA if a <= 4 else PORTAL))
            s(dx, y, 1, pick(r, PORTAL))
    for lado in (-1, 1):
        for y in range(1, 21):          # dois pilares entalhados, com anéis salientes
            anel = y in (1, 2, 7, 13)
            for dx in (5, 6, 7):
                if dx == 6 and y in (4, 5, 9, 10, 11):    # nicho
                    s(lado * dx, y, -1, "brown_terracotta")
                    continue
                m = "mud_bricks" if anel else pick(r, PORTAL)
                s(lado * dx, y, -1, m)
                s(lado * dx, y, -2, m if anel else ("mud_bricks" if dx != 6 and y % 6 in (3, 4) else pick(r, SOMBRA if dx == 6 else PORTAL)))
            if anel:
                for dx in (5, 6, 7):
                    esc(lado * dx, y, -3, "mud_brick_stairs", "s", top=y > 2)
        for y in (6, 12):               # capitéis dos nichos e ídolos
            esc(lado * 6, y, -2, "red_sandstone_stairs", "s", True)
        s(lado * 6, 9, -2, "chiseled_red_sandstone")
        s(lado * 6, 4, -2, "chiseled_red_sandstone")
        for y in range(1, 18):          # contraforte externo e moldura do arco
            s(lado * 8, y, -1, "chiseled_red_sandstone" if y % 4 == 0 else pick(r, PORTAL))
            s(lado * 4, y, -1, "chiseled_red_sandstone" if y % 3 == 0 else pick(r, SOMBRA))
        for y in (21, 22, 23):
            for dx in (5, 6, 7):
                s(lado * dx, y, -1, "chiseled_red_sandstone" if (y == 22 and dx == 6) else "cut_red_sandstone" if y == 23 else pick(r, PORTAL))
        s(lado * 5, 24, -1, "red_sandstone")
        s(lado * 7, 24, -1, "red_sandstone")
    for dx in range(-8, 9):
        a = abs(dx)
        for y in (15, 20):              # cornijas
            prof = -3 if 5 <= a <= 7 else -2
            if a > 3 or y == 20:
                esc(dx, y, prof, "red_sandstone_stairs", "s", True)
                for k in range(prof + 1, 0):
                    s(dx, y, k, "mud_bricks")
                b.slab(cx + dx, g + y + 1, zp + prof, "mud_brick_slab")
        for y in (17, 18, 19):          # friso em relevo
            if a <= 4:
                s(dx, y, -1, "chiseled_red_sandstone" if y == 18 and dx % 2 == 0 else pick(r, PORTAL if y == 18 else SOMBRA))
        if a <= 4:
            s(dx, 21, -1, pick(r, PORTAL))
            s(dx, 22, -1, "cut_red_sandstone")
            if dx % 2 == 0:
                s(dx, 23, -1, "red_sandstone")
                s(dx, 23, 0, "red_sandstone")
    for dx in (-1, 0, 1):               # chave do arco
        s(dx, 16, -2, "chiseled_red_sandstone")
        s(dx, 16, -1, "cut_red_sandstone")
    for dx in range(-3, 4):             # verga acima do arco
        for y in range(16, 18):
            s(dx, y, -1, "cut_red_sandstone" if y == 16 else pick(r, PORTAL))


def mina():
    r = random.Random(61)
    b = Build("mina_deserto_escavacao", 31, 32, 31)
    b.aberto = 12
    cx, cz = 15, 15
    zp = cz - 8
    terreno(b, r, -15, -15, G)
    f = local(b, -15, -15, G)
    portal(b, r, cx, zp)
    colunas(b, -15, -15, G, r)
    # passarela central até a porta
    for x in range(cx - 2, cx + 3):
        for z in range(0, 4):
            b.set(x, G, z, "spruce_planks" if abs(x - cx) < 2 else "dark_oak_planks")
            if abs(x - cx) == 2:
                if z % 3 == 0:
                    poste(b, x, G - 1, z, "dark_oak_log", pillar_axis="y")
                b.set(x, G + 1, z, "dark_oak_fence")
    # piso entalhado diante do portal
    for x in range(cx - 4, cx + 5):
        for z in range(4, zp):
            b.set(x, G, z, "cut_red_sandstone" if abs(x - cx) in (2, 4) else pick(r, {"cut_sandstone": 2, "smooth_sandstone": 1}))
    # passarelas laterais a meia altura do fosso, com guarda-corpo, e escadas de madeira que sobem até a borda
    for s in (-1, 1):
        for z in range(0, 4):
            x = cx + s * 10
            poste(b, x, G - 2, z, "dark_oak_fence")
            b.set(x, G - 1, z, "spruce_planks")
            if z != 2:
                b.set(cx + s * 9, G - 1, z, "dark_oak_slab", **{"minecraft:vertical_half": "top"})
        for i in range(4):
            x, y = cx + s * (6 + i), PISO + 1 + i
            z = 2
            for yy in range(PISO + 1, y):
                b.set(x, yy, z, "spruce_planks")
            b.stair(x, y, z, "spruce_stairs", "e" if s > 0 else "w")
            limpa(b, x, y + 1, z, x, G, z)
    for s in (-1, 1):                   # passadiço de madeira na borda do fosso
        for z in range(0, 6):
            for a in (13, 14):
                x = cx + s * a
                if altura(x - 15, z - 15) == 0:
                    b.set(x, G, z, "spruce_planks" if (a + z) % 4 else "dark_oak_planks")
            x = cx + s * 12
            b.set(x, G, z, "dark_oak_planks")
            poste(b, x, G - 1, z, "dark_oak_log", pillar_axis="y") if z % 2 == 0 else None
            if z % 4 != 3:
                b.set(x, G + 1, z, "dark_oak_fence")
    for s in (-1, 1):                   # braseiros em pedestais ao lado do portal
        x, z = cx + s * 9, zp - 3
        for y in range(G + 1, G + 4):
            b.set(x, y, z, "cut_red_sandstone" if y < G + 3 else "chiseled_red_sandstone")
        b.set(x, G + 4, z, "campfire", **{"minecraft:cardinal_direction": "south", "extinguished": False})
    # guindaste na margem esquerda da imagem (+x): plataforma, mastro em A, lança diagonal, corda e gancho
    mx, mz = cx + 13, 2
    for x in (mx - 2, mx + 1):
        for z in (mz - 1, mz + 2):
            for y in range(G + 7, -1, -1):
                if vazio(b, x, y, z):
                    b.set(x, y, z, "dark_oak_log", pillar_axis="y")
    for x in range(mx - 3, mx + 3):
        for z in range(mz - 1, mz + 3):
            put(b, x, G + 8, z, "spruce_planks" if (x + z) % 3 else "dark_oak_planks")
            if (x == mx + 2 or z == mz + 2) and x < 31:
                put(b, x, G + 9, z, "dark_oak_fence")
    for y in range(G + 9, G + 22):                  # mastro
        b.set(mx, y, mz, "dark_oak_log", pillar_axis="y")
    for y in range(G + 9, G + 18):                  # escora
        b.set(mx + 1, y, mz, "stripped_dark_oak_log" if y == G + 17 else "dark_oak_fence", **({"pillar_axis": "y"} if y == G + 17 else {}))
    x, y = mx - 1, G + 15
    for i in range(7):
        for z in (mz - 1,):
            b.set(x, y, z, "spruce_log", pillar_axis="x")
            b.set(x - 1, y, z, "spruce_log", pillar_axis="x")
            b.set(x - 1, y + 1, z, "spruce_log", pillar_axis="x")
        x, y = x - 1, y + 1
    b.set(mx, G + 15, mz - 1, "spruce_log", pillar_axis="x")
    ponta, topo = x, y
    for yy in range(G + 4, topo):
        b.set(ponta, yy, mz - 1, "iron_chain", pillar_axis="y")
    b.set(ponta, G + 3, mz - 1, "barrel", facing_direction=1)
    for p in ((mx - 2, G + 9, mz + 1), (mx - 1, G + 9, mz + 1)):
        b.set(*p, "barrel", facing_direction=1)
    # escadaria interna
    poco(b, r, ROCHA, {"cut_sandstone": 2, "smooth_sandstone": 2, "chiseled_sandstone": 1}, "smooth_sandstone_stairs")
    for x in range(cx - 3, cx + 4):     # vão do arco
        dx = abs(x - cx)
        alto = 13 if dx == 3 else 14 if dx == 2 else 15
        for z in (zp - 2, zp - 1, zp, zp + 1):
            limpa(b, x, G + 1, z, x, G + alto, z)
        for y in range(G + 9, G + alto + 1):
            b.set(x, y, zp + 2, "black_concrete")
    for s in (-1, 1):
        b.stair(cx + s * 3, G + 13, zp - 1, "red_sandstone_stairs", "e" if s > 0 else "w", top=True)
        b.stair(cx + s * 2, G + 14, zp - 1, "red_sandstone_stairs", "e" if s > 0 else "w", top=True)
    for z in range(zp + 2, cz - 2):
        limpa(b, cx - 2, G + 1, z, cx + 2, G + 8, z)
        for s in (-1, 1):
            for y in range(G + 1, G + 9):
                b.set(cx + s * 3, y, z, pick(r, SOMBRA))
    caixa(b, r, cx - 2, G + 1, cz - 2, cx + 2, G + 8, cz - 2, {"black_concrete": 1})
    for s in (-1, 1):
        for y, z in ((G + 2, zp + 2), (3, cz - 3), (3, cz)):
            b.set(cx + s * 3, y, z, "ochre_froglight", pillar_axis="y")
        b.set(cx + s * 6, PISO, 1, "ochre_froglight", pillar_axis="y")   # luz segura no fundo do fosso
        b.set(cx + s * 3, PISO, 3, "shroomlight")
    b.set(cx, 3, cz + 3, "ochre_froglight", pillar_axis="y")
    return finalizar(podar(b))


def borda():
    """borda de onde se olha a escavação: frente do fosso, ponte com trilhos e carrinho"""
    r = random.Random(66)
    b = Build("mina_deserto_borda", 31, 20, 9)
    Z0, off = -24, PROF
    terreno(b, r, -15, Z0, off)
    cx = 15
    colunas(b, -15, Z0, off, r)
    for x in range(cx - 2, cx + 3):     # ponte central (z mundo -22..-16)
        for z in range(2, 9):
            b.set(x, off, z, "spruce_planks" if abs(x - cx) < 2 else "dark_oak_planks")
            if abs(x - cx) == 2:
                if z % 3 == 0:
                    poste(b, x, off - 1, z, "dark_oak_log", pillar_axis="y")
                if z not in (5, 6):
                    b.set(x, off + 1, z, "dark_oak_fence")
    for x in range(cx - 12, cx + 13):   # passarela atravessada com trilho (z mundo -19..-18)
        for z in (5, 6):
            b.set(x, off, z, "spruce_planks" if z == 6 else "dark_oak_planks")
        if abs(x - cx) > 2:
            b.set(x, off + 1, 5, "rail", rail_direction=1)
            if x % 4 == 1:
                for z in (5, 6):
                    poste(b, x, off - 1, z, "dark_oak_log", pillar_axis="y")
                b.set(x, off + 1, 6, "dark_oak_fence")
    for x in (cx - 7, cx + 9):          # carrinhos
        b.set(x, off + 1, 5, "cauldron")
    for x in (cx - 2, cx + 2):
        b.set(x, off + 1, 2, "dark_oak_fence")
        b.set(x, off + 2, 2, "lantern", hanging=False)
    for s in (-1, 1):                   # escada de madeira do fundo do fosso até a borda
        for i in range(4):
            x, z = cx + s * 11, 4 - i
            y = 1 + i
            for yy in range(1, y):
                b.set(x, yy, z, "spruce_planks")
            b.stair(x, y, z, "spruce_stairs", "n")
            limpa(b, x, y + 1, z, x, off, z)
        b.set(cx + s * 6, 0, 3, "ochre_froglight", pillar_axis="y")
        b.set(cx + s * 4, 0, 7, "shroomlight")
    for x, z in ((cx - 7, 7), (cx - 6, 7), (cx + 5, 3), (cx + 6, 7), (cx - 4, 2)):     # entulho
        b.set(x, 1, z, pick(r, {"sandstone": 2, "chiseled_sandstone": 1, "cut_sandstone": 1}))
    return finalizar(podar(b))


def peca(nome, seed, X0, Z0, W, D, extra=None):
    r = random.Random(seed)
    alto = max(altura(X0 + x, Z0 + z) for x in range(W) for z in range(D))
    teto = max([max(altura(X, Z), altura(X + 1, Z + 1)) + alt + 2 for X, Z, alt, _ in COLUNAS if X0 <= X < X0 + W and Z0 <= Z < Z0 + D] + [alto + 8 if extra else alto + 1])
    b = Build(nome, W, min(32, teto), D)
    terreno(b, r, X0, Z0, 0)
    colunas(b, X0, Z0, 0, r)
    if extra:
        extra(b, r, X0, Z0)
    return finalizar(podar(b))


def andaime(b, r, X0, Z0):
    """andaimes de madeira em dois níveis nos terraços da direita da imagem (-x), com rampa de escada"""
    def torre(x0, x1, z0, z1, niveis):
        topo = max(altura(X0 + x, Z0 + z) for x in (x0, x1) for z in (z0, z1))
        for x in (x0, x1):
            for z in (z0, (z0 + z1) // 2, z1):
                for y in range(topo + niveis[-1] + 1, 0, -1):
                    if vazio(b, x, y, z):
                        b.set(x, y, z, "dark_oak_log", pillar_axis="y")
        for h in niveis:
            for x in range(x0 - 1, x1 + 1):
                for z in range(z0, z1 + 1):
                    if vazio(b, x, topo + h, z):
                        put(b, x, topo + h, z, "spruce_planks" if (x + z) % 3 else "dark_oak_planks")
            for z in range(z0, z1 + 1):
                if vazio(b, x1, topo + h + 1, z):
                    b.set(x1, topo + h + 1, z, "dark_oak_fence")
        return topo
    torre(4, 8, 6, 12, (3, 7))
    torre(2, 6, 18, 22, (3,))
    for i in range(7):                  # escada diagonal
        z, y = 13 + i, altura(X0 + 8, Z0 + 12) + 7 - i
        for x in (6, 7):
            if vazio(b, x, y, z):
                b.stair(x, y, z, "spruce_stairs", "n")
            poste(b, x, y - 1, z, "spruce_planks")


def paredao():
    return peca("mina_deserto_paredao", 62, -15, 16, 31, 8)


def encosta_o():
    return peca("mina_deserto_encosta_o", 63, -24, -15, 9, 31, andaime)


def encosta_l():
    return peca("mina_deserto_encosta_l", 64, 16, -15, 9, 31)


def canto_no():
    return peca("mina_deserto_canto_no", 67, -24, -24, 9, 9)


def canto_ne():
    return peca("mina_deserto_canto_ne", 68, 16, -24, 9, 9)


def canto_so():
    return peca("mina_deserto_canto_so", 69, -24, 16, 9, 8)


def canto_se():
    return peca("mina_deserto_canto_se", 70, 16, 16, 9, 8)


TUDO = [mina, borda, paredao, encosta_o, encosta_l, canto_no, canto_ne, canto_so, canto_se]
# (id, dx, dz, facing, dy)
PROPS = [("mina_deserto_borda", 0, -20, 0, -PROF), ("mina_deserto_paredao", 0, 20, 0, 0),
         ("mina_deserto_encosta_o", -20, 0, 0, 0), ("mina_deserto_encosta_l", 20, 0, 0, 0),
         ("mina_deserto_canto_no", -20, -20, 0, 0), ("mina_deserto_canto_ne", 20, -20, 0, 0),
         ("mina_deserto_canto_so", -20, 20, 0, 0), ("mina_deserto_canto_se", 20, 20, 0, 0)]
SOLO = {"sand": 5, "sandstone": 3, "smooth_sandstone": 1, "red_sand": 1}
TRILHA = [((-1, -24), (-1, -23), "cut_sandstone")]
NOTAS = "Bacia escavada em terraços; portal monumental em -z atrás de um fosso de 4 blocos com passarelas. Peça principal com dy -6, borda com dy -4."
GUARDAS = [(12, G + 1, 4), (18, G + 1, 4)]

if __name__ == "__main__":
    import mina_deserto as mod
    sys.exit(0 if gerar(mod, "mina_deserto", mod.mina, PROPS, SOLO, TRILHA, NOTAS, GUARDAS, (-6, 40, (222, 146, 84), 5)) else 1)
