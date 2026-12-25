"""Pele das Estações, corte feminino: capuz redondo com galhos, gola de folhas verdes, corpete dourado e saia de fileiras de
folhas pontudas (ouro, fogo, vermelho, terra) sobre a barra de inverno, branca e cinza-azulada, com galhos escuros subindo.

`folhagem`, `folha_solta`, `folha_em_volta` e `renque` servem ao corte masculino."""
import math
from kit import *
from kit import _rot
from bruxa_pantano_f import cone, vara, solto, dente, pregas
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
    """uma folha pontuda numa placa: serrilha, nervura clara e a borda de baixo escura"""
    def t(f, u, v, W, H):
        if f not in ("north", "south"): return None
        uu = u if f == "north" else W - 1 - u
        d = uu - (W - 1) / 2; k = (v + .5) / H
        meia = W / 2 * math.sin(math.pi * min(.97, .16 + k * .81)) ** 1.1 + .2
        if (v + sem) % 3 == 0 and .2 < k < .8: meia -= 1.0
        if abs(d) > meia + .1: return None
        c = hexc(pal[sem % len(pal)])
        if abs(d) < .6 and .1 < k < .8: return tom(c, .24)
        if k > .84 or (abs(d) > meia - 1 and (k > .45 or d > 0)): return tom(c, -.42)
        if k < .14: return tom(c, -.2)
        return tom(c, .1) if d < 0 else tom(c, -.08)
    return t


def folhas(A, peca, osso, lista, pal, sem=0):
    """(x, y, z da raiz, largura, comprimento, giro z, giro x): a folha sai da raiz para baixo"""
    for i, (x, y, z, w, comp, rz, rx) in enumerate(lista):
        A.caixa(peca, osso, (x - w / 2, y - comp, z - .12), (x + w / 2, y, z + .12), folha_solta(pal, sem + i), [rx, 0, rz], [x, y, z])


def folha_em_volta(A, peca, osso, raiz, yaw, tomba, larg, comp, pal, sem, torce=0):
    """folha que sai da raiz para fora e para baixo; yaw 0 = frente, 90 = lado direito (-x); tomba = abertura para fora"""
    M = _rot(0, yaw, 0) @ _rot(tomba, 0, 0) @ _rot(0, 0, torce)
    x, y, z = raiz
    solto(A, peca, osso, (x - larg / 2, y - comp, z - .12), (x + larg / 2, y, z + .12), folha_solta(pal, sem), M, raiz)


def renque(pal, sem, y1, y0, larg=2.6, ponta=1.7, desloca=0.):
    """fileira de folhas lado a lado para uma placa: s = posição ao longo da placa, y = altura no mundo. Cada folha acaba num
    bico em altura própria, mais escura na borda de baixo; no vão aparece a folha de trás."""
    def q(s, y):
        p = (s + 60 + desloca) / larg
        k = int(math.floor(p)); d = abs(p - k - .5) * 2                  # 0 no meio da folha, 1 na borda
        fim = y0 + acaso("rq", sem, k) * 1.0 + ponta * d ** 1.3
        c = hexc(pal[int(acaso("rc", sem, k) * len(pal)) % len(pal)])
        if y < fim:
            k2 = int(math.floor(p + .5)); d2 = abs(p + .5 - k2 - .5) * 2
            if y < y0 + .5 + ponta * d2 ** 1.3: return None
            return tom(hexc(pal[int(acaso("rd", sem, k2) * len(pal)) % len(pal)]), -.45)
        if y < fim + .55: return tom(c, -.48)                            # borda de baixo
        if d > .76: return tom(c, -.38)
        if y > y1 - 1.0: return tom(c, -.22)                             # sombra da fileira de cima
        if d < .17: return tom(c, .24)                                   # nervura
        return tom(c, .08) if p - k < .5 else tom(c, -.08)
    return q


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


def bainha(pal_de, de, ate, sem=0):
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


# ---------------------------------------------------------------- saia
TOCOS = [[(-1.2, 7.4), (-2.2, 5.0), (-4.2, 3.0), (-5.4, .4)], [(-2.2, 5.0), (-1.4, 2.6)], [(-4.2, 3.0), (-7.0, 2.4), (-8.6, 1.0)],
         [(1.8, 7.2), (3.0, 4.4), (2.6, 1.8)], [(3.0, 4.4), (5.6, 3.2), (7.0, .8)], [(5.6, 3.2), (8.4, 2.8)],
         [(-5.0, 6.4), (-6.8, 4.4), (-8.8, 3.8)]]


def _perto(px, py, linhas):
    d = 9.
    for l in linhas:
        for (ax, ay), (bx, by) in zip(l, l[1:]):
            dx, dy = bx - ax, by - ay
            k = max(0, min(1, ((px - ax) * dx + (py - ay) * dy) / (dx * dx + dy * dy)))
            d = min(d, math.hypot(px - ax - k * dx, py - ay - k * dy))
    return d


def inverno(lado, s, y, m):
    """a barra de inverno: panos alternados, brancos e cinza-azulados, em leque, e galhos escuros que sobem por cima"""
    if y < .2 + dente(s, 131, .7, 3): return None
    if _perto(s if lado != "s" else s * 1.3, y, TOCOS) < .34: return hexc(CASCA2 if int((s + y) * 2) % 3 else CASCA)
    p = (s / max(1, m)) * 3.6 + 20 + (.5 if lado == "s" else 0)         # os panos abrem junto com a saia
    k = int(math.floor(p)); f = p - k
    c = hexc(("f6f9f9", "b4c6d4", "e6eef1", "97adbf")[k % 4])
    if f < .16: c = tom(c, -.3)
    elif f > .8: c = tom(c, .25)
    if y < .9: c = tom(c, .12)
    if y > 6.4: c = tom(c, -.2)
    return c


def miolo(lado, s, y, m):
    return hexc(TERRA[3] if pregas(s, y, 0, 2.2) < .5 else TERRA[1])


def corpete(f, u, v, W, H):
    """dourado claro, com nervuras de folha subindo do centro; verde no alto, ocre na cintura"""
    if f == "up": return hexc(VERDE[2])
    if f == "down": return hexc(TERRA[1])
    m = abs(u - (W - 1) / 2)
    y = v / max(1, H - 1)
    c = hexc("a6c23a" if y < .2 else "f0ca3c" if y < .45 else "f2b62e" if y < .72 else "dc9424")
    if f in ("north", "south"):
        if m < 1: return tom(c, .35)
        k = (v + int(m * .9)) % 4
        if k == 0 and m < 7: return tom(c, .26)
        if k == 2: c = tom(c, -.16)
    else: c = tom(c, -.25)
    return c


def manga(f, u, v, W, H):
    """um tom abaixo do corpete, para o braço se separar do tronco"""
    if f == "up": return hexc(VERDE[2])
    if f == "down": return hexc(TERRA[3])
    y = v / max(1, H - 1)
    r = acaso("mg", f, u // 3, v // 3)
    h = y + (r - .5) * .22
    c = hexc("b87a1c" if h < .4 else "ac6418" if h < .62 else "a04a16" if h < .82 else "7e2c16")
    if (v + abs(u - W // 2)) % 5 == 0: c = tom(c, .2)
    elif (v + abs(u - W // 2)) % 5 == 4: c = tom(c, -.3)
    if f in ("east", "west"): c = tom(c, -.1)
    return c


PARADAS = ((33.6, "7fb832"), (31.6, "6a9a2a"), (29.8, "d8a626"), (28.0, "d06a1a"), (26.0, "a83418"), (23.0, "6e2414"))


def capuz_pintura(de, ate):
    """o capuz passa do verde ao dourado e ao vermelho, sem faixas: cor interpolada pela altura, em tufos de folha"""
    def t(f, u, v, W, H):
        if f in ("north", "south"): x, y, z = de[0] + (u + .5) / PPU, ate[1] - (v + .5) / PPU, de[2] if f == "north" else ate[2]
        elif f in ("east", "west"): x, y, z = de[0], ate[1] - (v + .5) / PPU, de[2] + (u + .5) / PPU
        else: x, y, z = de[0] + (u + .5) / PPU, ate[1] if f == "up" else de[1], de[2] + (v + .5) / PPU
        a, b = x * .9 + y * .55 + z * .2 + 40, z * .8 - y * .7 + x * .3 + 40          # tufos em losango
        h = y - (z + 5) * .22 + (acaso("tf", int(a / 1.7), int(b / 1.7)) - .5) * 1.9 - abs(x) * .12
        if h >= PARADAS[0][0]: c = hexc(PARADAS[0][1])
        elif h <= PARADAS[-1][0]: c = hexc(PARADAS[-1][1])
        else:
            for (h1, c1), (h0, c0) in zip(PARADAS, PARADAS[1:]):
                if h >= h0:
                    k = (h - h0) / (h1 - h0); c = tuple(round(q * k + r * (1 - k)) for q, r in zip(hexc(c1), hexc(c0))); break
        fa, fb = (a / 1.7) % 1, (b / 1.7) % 1
        if fa < .2 or fb < .2: c = tom(c, -.24)
        elif fa > .7 and fb > .6: c = tom(c, .16)
        if f == "down": c = tom(c, -.45)
        return c
    return t


def monta(A):
    c, p = A.caixa, A.par

    def capuz(de, ate, giro=None, pivo=None):
        c("elmo", "head", de, ate, capuz_pintura(de, ate), giro, pivo)

    # ---- capuz redondo: cantos chanfrados, degraus no alto e na nuca
    capuz((-4.0, 32.0, -5.4), (4.0, 33.5, 4.6))
    capuz((-2.9, 33.2, -4.2), (2.9, 34.4, 3.8))
    for s in (-1, 1):
        a, b = sorted((s * 4.75, s * 5.6))
        capuz((a, 25.0, -5.0), (b, 30.9, 4.6))
        capuz((s * 4.5 - 1.5, 30.9, -5.2), (s * 4.5 + 1.5, 32.4, 4.8), [0, 0, s * 42], [s * 4.5, 31.6, 0])      # chanfro de cima
        a, b = sorted((s * 3.5, s * 4.85))
        capuz((a, 29.9, -5.55), (b, 31.8, -4.9))
        a, b = sorted((s * 4.15, s * 5.0))
        capuz((a, 24.4, -5.45), (b, 27.4, -4.35))
    capuz((-4.7, 24.4, 4.7), (4.7, 31.6, 5.7))
    capuz((-3.7, 23.4, 5.3), (3.7, 30.0, 6.7))
    capuz((-2.4, 23.0, 6.4), (2.4, 28.0, 7.4))
    for s in (-1, 1):
        def g(pts, e, s=s): galho(A, "elmo", "head", [(x * s, y, z) for x, y, z in pts], e)
        g([(3.8, 32.2, .2), (5.8, 34.4, 0), (6.2, 36.8, -.4), (7.6, 38.8, -.8)], (.85, .65, .45))
        g([(5.8, 34.4, 0), (8.2, 35.2, .4), (9.2, 36.8, .8)], (.55, .4))
        g([(6.2, 36.8, -.4), (5.2, 38.6, -.6)], (.4,))
        g([(5.3, 28.6, -2.0), (7.0, 29.4, -2.8), (7.6, 31.2, -3.0)], (.6, .45))
    # ---- corpete de folha, mais claro que as mangas
    c("peito", "body", (-4.3, 18.6, -2.35), (4.3, 24.3, 2.35), corpete)
    c("peito", "body", (-3.6, 18.4, -3.45), (3.6, 22.0, -2.4), corpete)
    c("peito", "body", (-4.35, 12.6, -2.55), (4.35, 18.9, 2.55), corpete)
    p("peito", "rightArm", (-8.35, 12.6, -2.35), (-3.7, 24.3, 2.35), manga)
    for osso, s in (("rightArm", -1), ("leftArm", 1)):
        a, b = sorted((s * 3.72, s * 8.5))
        c("peito", osso, (a, 12.9, -2.55), (b, 14.6, 2.55), manto_de_folhas(TERRA, 157 + s, 1.2, 1.7, 1.3, "3a1a0c"))
        a, b = sorted((s * 3.9, s * 8.6))
        c("peito", osso, (a, 23.0, -2.7), (b, 24.9, 2.7), manto_de_folhas(VERDE, 151 + s, 1.2))
    # ---- gola: duas camadas de folhas em volta dos ombros
    claro, escuro = ("8cc43c", "78b232"), ("5c9428", "4c8222")
    for i, (x, y, z, yaw, tomba, w, h, pal) in enumerate(((1.4, 23.2, -3.7, 6, 12, 2.6, 4.2, claro), (3.6, 24.3, -3.5, 24, 22, 3.2, 4.8, escuro),
                                                          (2.3, 25.0, -2.9, 14, 44, 2.8, 3.8, claro), (2.4, 24.6, 3.0, 166, 26, 3.2, 5.2, claro))):
        for s in (-1, 1):
            folha_em_volta(A, "peito", "body", (s * x, y + .03 * s, z), -s * yaw, tomba, w + .5, h + .2, pal, i * 3 + s + 3)
    folha_em_volta(A, "peito", "body", (0, 24.4, 3.3), 180, 18, 3.4, 5.6, escuro, 21)
    for osso, s in (("rightArm", -1), ("leftArm", 1)):
        for i, (x, y, z, dy, tomba, w, h, pal) in enumerate(((6.4, 24.4, -3.0, 50, 30, 3.4, 4.8, claro), (8.4, 24.8, -1.2, 80, 48, 3.4, 4.8, escuro),
                                                             (8.4, 24.8, 1.4, 108, 46, 3.4, 4.8, claro), (6.4, 24.4, 3.0, 140, 30, 3.4, 4.8, escuro),
                                                             (7.6, 26.0, 0, 90, 80, 2.6, 3.6, claro))):
            folha_em_volta(A, "peito", osso, (s * x, y, z), -s * dy, tomba, w, h, pal, 31 + i * 2 + s)
        folhas(A, "peito", osso, [(s * 8.6, 28.2, -1.4, 2.2, 3.4, s * 32, 0)], claro, 11)                       # brotos em pé
    # ---- calça: a saia das estações, fileira sobre fileira, cada uma saindo para fora na ponta
    p("calca", "rightLeg", (-4.2, .4, -2.3), (.16, 12.3, 2.3), por(liso(CASCA2, False)))
    de, ate = (-4.8, 11.6, -2.9), (4.8, 13.4, 2.9)
    c("calca", "body", de, ate, bainha(lambda y: OURO, de, ate, 161))
    cone(A, "calca", (4.6, 2.7, 2.7), (5.6, 3.8, 3.8), miolo, 12.8, 7.6)
    cone(A, "calca", (4.9, 3.6, 3.6), (9.5, 7.9, 7.9), inverno, 8.4, .2)

    def fileira(topo, base, pal, sem, y1, y0, ponta, desl=0.):
        q = renque(pal, sem, y1, y0, 3.4, ponta, desl)
        cone(A, "calca", topo, base, lambda lado, s, y, m: q(s + {"f": 0, "s": 31, "t": 63}[lado], y), y1, y0)

    fileira((5.0, 3.15, 3.15), (6.5, 4.8, 4.8), OURO, 171, 13.3, 9.8, 2.2)
    fileira((5.0, 3.2, 3.2), (7.2, 5.5, 5.5), FOGO, 173, 11.9, 8.4, 2.2, 1.7)
    fileira((5.3, 3.7, 3.7), (7.8, 6.2, 6.2), ("a83418", "8e2414", "bc4a1a"), 175, 10.5, 7.0, 2.2)
    fileira((5.8, 4.2, 4.2), (8.4, 6.9, 6.9), TERRA, 177, 9.1, 5.4, 2.5, 1.7)
    zf = lambda y: -(3.6 + 4.3 * (8.4 - y) / 8.2) - .45                  # galhos em relevo sobre a neve
    for s, osso in ((-1, "saia_r"), (1, "saia_l")):
        for pts, e in (([(2.6, 6.0), (4.4, 3.4), (4.6, .9)], (.75, .55)), ([(4.4, 3.4), (7.0, 2.4), (8.4, .7)], (.55, .45)),
                       ([(6.0, 5.4), (7.8, 3.8), (9.6, 3.4)], (.55, .4))):
            galho(A, "calca", osso, [(s * x, y, zf(y)) for x, y in pts], e)
    for s, osso in ((-1, "saia_r"), (1, "saia_l")):                      # e dois que sobem por trás
        galho(A, "calca", osso, [(s * 1.6, 6.4, -zf(6.4) + .2), (s * 4.6, 3.0, -zf(3.0) + .2), (s * 7.4, .9, -zf(.9) + .2)], (.75, .55))
    # ---- sapatos de casca
    p("bota", "rightLeg", (-4.3, .1, -2.5), (-.25, 4.0, 2.5), casca(5))
    p("bota", "rightLeg", (-4.5, 3.4, -2.7), (-.2, 4.6, 2.7), manto_de_folhas(TERRA, 163, 1.0, 1.7, 1.3, "3a1a0c"))
    p("bota", "rightLeg", (-4.45, 0, -3.4), (-.22, 1.4, 2.7), casca(9))
    descola(A)
