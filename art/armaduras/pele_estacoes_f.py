"""Pele das Estações, corte feminino: capuz de folhas com galhos, gola de brotos verdes, corpete dourado e saia de folhas
que atravessa o ano (ouro, fogo, terra) até a barra de inverno, branca e riscada por galhos nus.

`folhagem` e `folha_solta` servem ao corte masculino."""
import math
from kit import *
from bruxa_pantano_f import cone, vara, dente, pregas, renda
from sol_morto_f import descola

VERDE = ("5c9428", "72ad30", "487a20", "86bc3a")
OURO = ("d99f22", "ecbc38", "c08418", "d9ac2e")
FOGO = ("c8581a", "ac3a14", "da6e1e", "982c14")
TERRA = ("862a14", "66301a", "761f18", "542a16")
GELO = ("e8eff2", "c6d5de", "f6f8f8", "a9bdcb")
CASCA, CASCA2, CASCA3 = "4f4038", "34291f", "6b5a4c"


def folhagem(s, y, cor, sem=0, sx=2.2, sy=1.7, fim=None):
    """folhas em escama, cada uma com bico, nervura e sombra da que está por cima. `cor`(yc) devolve a paleta da folha cujo
    centro está na altura yc; `fim`(s) = altura abaixo da qual não nasce folha (a barra sai no contorno das próprias folhas)"""
    lin = int(math.floor(y / sy))
    achou = None
    for j in range(lin + 2, lin - 2, -1):                      # de cima para baixo: a folha de cima cobre
        off = .5 * sx if j % 2 else 0
        col = int(math.floor((s + 60 - off) / sx))
        for i in (col - 1, col, col + 1):
            cx = i * sx + off + sx / 2 - 60 + (acaso("fx", sem, i, j) - .5) * .7
            cy = (j + .5) * sy + (acaso("fy", sem, i, j) - .5) * .8
            if fim is not None and cy - 1.6 < fim(cx): continue
            dx, dy = s - cx, y - cy                            # dy > 0 = base da folha
            alto, baixo, larg = 1.2, 1.75, sx * .66
            if not -baixo <= dy <= alto: continue
            meia = larg * (1 - (dy / alto) ** 2 * .5) if dy >= 0 else larg * (1 - (-dy / baixo) ** 1.4)
            meia += .22 if int((dy + 9) * 2) % 2 else -.1      # serrilha
            if abs(dx) <= meia: achou = (i, j, dx, dy, meia, cy); break
        if achou: break
    if not achou: return None
    i, j, dx, dy, meia, cy = achou
    pal = cor(cy + (acaso("fc", sem, i, j) - .5) * 1.6)
    c = hexc(pal[int(acaso("fp", sem, i, j) * len(pal)) % len(pal)])
    if abs(dx) < .26 and dy > -1.0: return tom(c, .2)                          # nervura
    if dy < -1.1 or abs(dx) > meia - .45: return tom(c, -.34)                  # contorno e bico
    if dy > .7: return tom(c, -.2)                                             # sombra da folha de cima
    if dx < 0: return tom(c, .08)
    return c


def manto_de_folhas(pal, sem=0, fim=2.2, sx=2.1, sy=1.6, fundo="2f4a16"):
    """face de caixa coberta de folhas; a parte de baixo se recorta no contorno das folhas"""
    def t(f, u, v, W, H):
        if f == "down": return None
        if f == "up":
            q = folhagem(u / PPU, v / PPU, lambda y: pal, sem + 3, sx, sy)
            return q if q else hexc(fundo)
        s, y = (u + .5) / PPU + (7 if f in ("east", "west") else 0), (H - v - .5) / PPU
        q = folhagem(s, y + 9, lambda _: pal, sem, sx, sy, lambda x: 9.9 + dente(x, sem, fim - 1, 3))
        if q: return q
        return hexc(fundo) if y > fim - .5 else None
    return t


def folha_solta(pal, sem=0):
    """uma folha grande numa placa, recortada"""
    def t(f, u, v, W, H):
        if f not in ("north", "south"): return None
        uu = u if f == "north" else W - 1 - u
        d = uu - (W - 1) / 2; k = (v + .5) / H
        meia = W / 2 * math.sin(math.pi * min(.97, .14 + k * .83)) ** 1.3 + .3
        meia -= 1.0 if (v + sem) % 3 == 0 else 0
        if abs(d) > meia + .1: return None
        c = hexc(pal[sem % len(pal)])
        if abs(d) < .6 and k > .2: return tom(c, .14)
        if (v + int(abs(d))) % 3 == 0: c = tom(c, -.16)
        if abs(d) > meia - 1: return tom(c, -.48)
        return tom(c, .08) if d < 0 else c
    return t


def folhas(A, peca, osso, lista, pal, sem=0):
    """(x, y, z da raiz, largura, comprimento, giro z, giro x): a folha sai da raiz para baixo"""
    for i, (x, y, z, w, comp, rz, rx) in enumerate(lista):
        A.caixa(peca, osso, (x - w / 2, y - comp, z - .12), (x + w / 2, y, z + .12), folha_solta(pal, sem + i), [rx, 0, rz], [x, y, z])


def casca(sem=0):
    c = hexc(CASCA)
    def t(f, u, v, W, H):
        if f == "up": return hexc(CASCA3)
        if f == "down": return hexc(CASCA2)
        r = acaso("ca", sem, f, u, v // 3)
        return hexc(CASCA3) if r > .78 else hexc(CASCA2) if r < .3 else c
    return t


def galho(A, peca, osso, pontos, grossura):
    for i, (a, b) in enumerate(zip(pontos, pontos[1:])):
        e = grossura[min(i, len(grossura) - 1)]
        vara(A, peca, osso, a, b, e, e - .05 * (i % 2), casca(i), sobra=.1)


def bainha(pal_de, de, ate, sem=0, faces_h=None):
    """pinta uma caixa fixa de folhas com cor pela altura do mundo"""
    def t(f, u, v, W, H):
        if f == "down": return hexc(CASCA2)
        if f == "up":
            q = folhagem(u / PPU, v / PPU, lambda y: pal_de(ate[1]), sem)
            return q if q else tom(hexc(pal_de(ate[1])[0]), -.4)
        s = de[0] + (u + .5) / PPU if f in ("north", "south") else de[2] + (u + .5) / PPU + 11
        y = ate[1] - (v + .5) / PPU
        q = folhagem(s, y, pal_de, sem)
        return q if q else tom(hexc(pal_de(y)[0]), -.45)
    return t


def estacao(y):
    return VERDE if y > 21.2 else OURO if y > 8.6 else FOGO


# ---------------------------------------------------------------- saia
TOCOS = [[(-1.5, 6.0), (-3.6, 4.2), (-5.4, 2.0), (-6.6, .6)], [(-3.6, 4.2), (-3.4, 2.2), (-4.2, .8)], [(-5.4, 2.0), (-7.8, 1.8)],
         [(2.4, 5.8), (4.2, 3.6), (4.6, 1.4)], [(4.2, 3.6), (6.6, 2.4), (8.2, .9)], [(6.6, 2.4), (8.8, 2.8)]]


def _perto(px, py, linhas):
    d = 9.
    for l in linhas:
        for (ax, ay), (bx, by) in zip(l, l[1:]):
            dx, dy = bx - ax, by - ay
            k = max(0, min(1, ((px - ax) * dx + (py - ay) * dy) / (dx * dx + dy * dy)))
            d = min(d, math.hypot(px - ax - k * dx, py - ay - k * dy))
    return d


def inverno(lado, s, y, m):
    """a saia de baixo: gelo em pregas, galhos nus por cima; no alto, terra"""
    if y > 7.0: return hexc(TERRA[3])
    if y < .25 + dente(s, 131, .7, 3): return None
    if _perto(s if lado != "s" else s * 1.6, y, TOCOS) < .36: return hexc(CASCA2 if int((s + y) * 2) % 3 else CASCA)
    k = pregas(s, y, 0, 2.4, .16)
    c = hexc("f4f7f7" if k < .22 else "dde7ec" if k < .5 else "bccdd8" if k < .76 else "93a9ba")
    if y < .9: c = tom(c, .1)
    return c


def outono(lado, s, y, m):
    """as folhas de fogo e terra, com a barra escorrendo em pontas"""
    base = {"f": 4.4, "s": 3.6, "t": 3.4}[lado]
    q = abs(s) / max(1, m)
    fim = lambda x: base + .8 * math.sin(x * 1.1 + 1) - 1.2 * q + acaso("oa", lado, int((x + 40) / 2.0)) * 1.8
    return folhagem(s + (30 if lado == "t" else 60 if lado == "s" else 0), y, lambda cy: OURO if cy > 11.8 else FOGO if cy > 8.4 else TERRA, 133,
                    fim=lambda x: fim(x - (30 if lado == "t" else 60 if lado == "s" else 0)))


def ouro(lado, s, y, m):
    """a primeira volta: folhas douradas soltas sobre os quadris"""
    base = {"f": 10.2, "s": 10.4, "t": 10.0}[lado]
    d = 30 if lado == "t" else 60 if lado == "s" else 0
    return folhagem(s + d + 1.1, y, lambda cy: OURO if cy > 10.6 else FOGO, 137, 2.4, 1.8,
                    lambda x: base - 1.0 + acaso("ob", lado, int((x - d + 40) / 2.2)) * 2.2)


def corpete(f, u, v, W, H):
    """dourado, com nervuras de folha subindo do centro; verde no alto, castanho na cintura"""
    if f == "up": return hexc(VERDE[2])
    if f == "down": return hexc(TERRA[1])
    m = abs(u - (W - 1) / 2)
    y = v / max(1, H - 1)
    c = hexc("8aa82c" if y < .2 else "d9b02c" if y < .45 else "e0a020" if y < .7 else "c07a1a")
    if f in ("north", "south"):
        if m < 1: return tom(c, .3)
        k = (v + int(m * .9)) % 4
        if k == 0 and m < 7: return tom(c, .24)
        if k == 2: c = tom(c, -.18)
    else: c = tom(c, -.12) if (u + v) % 4 == 0 else c
    return c


def manga(f, u, v, W, H):
    if f == "up": return hexc(VERDE[0])
    if f == "down": return hexc(TERRA[3])
    y = v / max(1, H - 1)
    r = acaso("mg", f, u // 2, v // 2)
    pal = OURO if y + (r - .5) * .3 < .62 else FOGO if y + (r - .5) * .3 < .8 else TERRA
    c = hexc(pal[int(r * 4) % 4])
    if (v + (u if u < W // 2 else W - u)) % 5 == 0: c = tom(c, .22)
    return c


def capuz_pintura(de, ate):
    """o capuz muda de estação do alto para a nuca: verde, ouro, fogo, terra"""
    def t(f, u, v, W, H):
        if f in ("north", "south"): x, y, z = de[0] + (u + .5) / PPU, ate[1] - (v + .5) / PPU, de[2] if f == "north" else ate[2]
        elif f in ("east", "west"): x, y, z = de[0], ate[1] - (v + .5) / PPU, de[2] + (u + .5) / PPU
        else: x, y, z = de[0] + (u + .5) / PPU, ate[1] if f == "up" else de[1], de[2] + (v + .5) / PPU
        h = y - (z + 5) * .28 + (acaso("cp", int((x + 20) * 1.1), int(y * 1.1), int((z + 20) * 1.1)) - .5) * 2.4
        pal = VERDE if h > 30.6 else OURO if h > 28.6 else FOGO if h > 26.6 else TERRA
        c = hexc(pal[int(acaso("cq", int((x + 20) * .8), int((y + z) * .8)) * 4) % 4])
        if int((x * .8 + y + z * .4) * 1.4) % 4 == 0: c = tom(c, -.22)
        if f == "down": c = tom(c, -.45)
        return c
    return t


def monta(A):
    c, p = A.caixa, A.par

    def capuz(de, ate, giro=None, pivo=None):
        c("elmo", "head", de, ate, capuz_pintura(de, ate), giro, pivo)

    # ---- capuz: aberto no rosto, com o bico na testa, forro escuro e galhos
    capuz((-5.0, 31.9, -5.4), (5.0, 33.2, 5.2))
    capuz((-3.8, 33.0, -3.6), (3.8, 34.0, 4.4))
    for s in (-1, 1):
        a, b = sorted((s * 4.8, s * 5.6))
        capuz((a, 24.6, -5.1), (b, 32.2, 4.9))
        a, b = sorted((s * 3.6, s * 4.85))
        capuz((a, 30.4, -5.55), (b, 32.0, -4.9))
        a, b = sorted((s * 4.2, s * 5.0))
        capuz((a, 24.2, -5.45), (b, 27.4, -4.3))
    capuz((-5.2, 23.8, 4.8), (5.2, 32.3, 5.7))
    capuz((-3.4, 23.0, 5.4), (3.4, 29.4, 6.6))
    for s in (-1, 1):
        galho(A, "elmo", "head", [(4.6 * s, 31.6, .5), (6.6 * s, 34.0, .2), (6.9 * s, 36.6, -.3), (8.2 * s, 38.4, -.6)], (1.1, .9, .65))
        galho(A, "elmo", "head", [(6.6 * s, 34.0, .2), (8.6 * s, 34.6, .5), (9.6 * s, 36.0, .8)], (.7, .55))
        galho(A, "elmo", "head", [(5.3 * s, 27.6, -2.4), (7.0 * s, 28.8, -3.2), (8.0 * s, 30.4, -3.4)], (.75, .55))
    # ---- corpete de folha, gola de brotos
    c("peito", "body", (-4.35, 18.6, -2.35), (4.35, 24.3, 2.35), corpete)
    c("peito", "body", (-4.5, 18.4, -3.45), (4.5, 22.0, -2.4), corpete)
    c("peito", "body", (-4.45, 12.6, -2.55), (4.45, 18.9, 2.55), corpete)
    for a, b in ((-4.9, -1.2), (1.2, 4.9)):
        c("peito", "body", (a, 21.2, -3.9), (b, 24.6, -2.6), manto_de_folhas(VERDE, 141 + int(a), 1.6))
    c("peito", "body", (-5.0, 20.0, 2.5), (5.0, 24.6, 3.7), manto_de_folhas(VERDE, 143, 2.2))
    folhas(A, "peito", "body", [(-3.8, 23.8, -4.1, 3.2, 4.4, -38, -5), (-2.0, 22.8, -4.3, 2.8, 3.4, -18, -5), (2.0, 22.8, -4.35, 2.8, 3.4, 18, -5),
                                (3.8, 23.8, -4.15, 3.2, 4.4, 38, -5)], VERDE, 3)
    for osso, s in (("rightArm", -1), ("leftArm", 1)):
        a, b = sorted((s * 3.9, s * 9.4))
        c("peito", osso, (a, 22.2, -3.0), (b, 25.0, 3.0), manto_de_folhas(VERDE, 151 + s, 1.6))
        a, b = sorted((s * 5.6, s * 10.2))
        c("peito", osso, (a, 20.6, -3.4), (b, 23.0, 3.4), manto_de_folhas(VERDE, 155 + s, 1.5))
        folhas(A, "peito", osso, [(s * 8.0, 24.2, -3.55, 3.2, 4.6, -s * 40, -4), (s * 9.6, 24.4, -.9, 3.0, 4.2, -s * 62, 0),
                                  (s * 9.0, 24.2, 3.55, 3.2, 4.6, -s * 44, 4)], VERDE, 7)
        # brotos que sobem do ombro
        folhas(A, "peito", osso, [(s * 8.8, 27.6, -1.2, 2.2, 3.2, s * 34, 0)], VERDE, 11)
    p("peito", "rightArm", (-8.35, 12.6, -2.35), (-3.7, 24.3, 2.35), manga)
    p("peito", "rightArm", (-8.55, 13.0, -2.55), (-3.72, 15.0, 2.55), manto_de_folhas(TERRA, 157, 1.2, 1.7, 1.3, "3a1a0c"))
    # ---- calça: a saia das estações
    p("calca", "rightLeg", (-4.2, .4, -2.3), (.16, 12.3, 2.3), por(liso(CASCA2, False)))
    de, ate = (-4.8, 11.0, -2.9), (4.8, 13.2, 2.9)
    c("calca", "body", de, ate, bainha(lambda y: OURO, de, ate, 161))
    cone(A, "calca", (4.75, 2.85, 2.85), (8.9, 5.6, 6.8), inverno, 12.9, .2)
    cone(A, "calca", (5.0, 3.15, 3.15), (9.3, 6.0, 7.2), outono, 12.9, .6)
    cone(A, "calca", (5.25, 3.45, 3.45), (9.0, 5.2, 6.2), ouro, 12.9, .9)
    # galhos em relevo sobre a neve
    for osso, s in (("saia_r", -1), ("saia_l", 1)):
        galho(A, "calca", osso, [(s * 6.6, 5.4, -4.6), (s * 8.4, 3.0, -5.4), (s * 9.4, 1.4, -5.8)], (.7, .55))
    # ---- sapatos de casca
    p("bota", "rightLeg", (-4.3, .1, -2.5), (-.25, 4.0, 2.5), casca(5))
    p("bota", "rightLeg", (-4.5, 3.4, -2.7), (-.2, 4.6, 2.7), manto_de_folhas(TERRA, 163, 1.0, 1.7, 1.3, "3a1a0c"))
    p("bota", "rightLeg", (-4.45, 0, -3.4), (-.22, 1.4, 2.7), casca(9))
    descola(A)
