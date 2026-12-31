"""0.16.7: os cinco escudos, desenhados em voxels a partir de docs/concept/escudos (escolha do Luis, 29/12).

Cada escudo é uma lista de PARTES: uma máscara numa grade (vista de frente, i cresce para a direita de quem olha, j para baixo),
a profundidade (z em px do jogo, negativo = para a frente; o plano das alças é z = 0) e as cores da frente, do verso e a matéria.
addon/scripts/gen_escudos.py transforma as partes em caixas, atlas, brilho e attachables; os ícones 32x32 também saem daqui.

Matérias (decidem o MER): f ferro, r ferrugem, p prata, m madeira, c couro, n noite, t verde-azulado apagado,
g luz da rachadura, e estrela."""
import math
import numpy as np
from PIL import Image, ImageDraw


def rgb(h): return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], float)


def sorte(*a):
    """número fixo entre 0 e 1 para manchas, igual a cada montagem"""
    n = 2166136261
    for x in a: n = ((n ^ (int(x) & 0xFFFF)) * 16777619) & 0xFFFFFFFF
    return ((n >> 8) & 0xFFFF) / 65535.0


class Grade:
    def __init__(self, W, H, v):
        self.W, self.H, self.v = W, H, v
        self.y, self.x = np.mgrid[0:H, 0:W] + .5    # centro de cada voxel

    def poli(self, pts):
        """dentro do polígono (coordenadas em voxels)"""
        d = np.zeros((self.H, self.W), bool)
        n = len(pts)
        for k in range(n):
            (ax, ay), (bx, by) = pts[k], pts[(k + 1) % n]
            if ay == by: continue
            cruza = (ay > self.y) != (by > self.y)
            d ^= cruza & (self.x < (bx - ax) * (self.y - ay) / (by - ay) + ax)
        return d

    def ret(self, x0, y0, x1, y1): return (self.x > x0) & (self.x < x1) & (self.y > y0) & (self.y < y1)
    def disco(self, cx, cy, r): return (self.x - cx) ** 2 + (self.y - cy) ** 2 <= r * r
    def vazio(self): return np.zeros((self.H, self.W), bool)


def encolhe(m, n=1):
    for _ in range(n):
        p = np.pad(m, 1)
        m = p[1:-1, 1:-1] & p[:-2, 1:-1] & p[2:, 1:-1] & p[1:-1, :-2] & p[1:-1, 2:]
    return m


def borda(m):
    """(arestas iluminadas: em cima e à esquerda; arestas em sombra: embaixo e à direita)"""
    p = np.pad(m, 1)
    luz = m & (~p[:-2, 1:-1] | ~p[1:-1, :-2])
    sombra = m & (~p[2:, 1:-1] | ~p[1:-1, 2:]) & ~luz
    return luz, sombra


def pinta(g, m, base, relevo=.22, manchas=(), degrade=.10, semente=1):
    """cor chapada em faixas, luz do alto à esquerda, aresta clara e sombra de 1 voxel, poucas manchas em blocos de 2x2"""
    base = rgb(base)
    faixa = np.floor(np.clip((g.x / g.W * .45 + g.y / g.H * .55), 0, .999) * 3) - 1    # -1, 0, 1
    img = base[None, None, :] * (1 - faixa[..., None] * degrade)
    for cor, quanto in manchas:
        for j in range(0, g.H, 2):
            for i in range(0, g.W, 2):
                if sorte(i, j, semente, int(quanto * 1000)) < quanto:
                    n = 2 if sorte(j, i, semente) > .5 else 1
                    img[j:j + 2, i:i + n] = rgb(cor)
    luz, sombra = borda(m)
    img[luz] = img[luz] * (1 + relevo) + 6
    img[sombra] = img[sombra] * (1 - relevo * 1.5)
    return np.clip(img, 0, 255)


def parte(m, z0, z1, frente, mat, verso=None, mat_verso=None, osso="esc_c", nome=""):
    f = np.broadcast_to(frente, (*m.shape, 3)).astype(np.uint8).copy() if not isinstance(frente, str) else np.tile(rgb(frente), (*m.shape, 1)).astype(np.uint8)
    b = f if verso is None else (np.tile(rgb(verso), (*m.shape, 1)) if isinstance(verso, str) else verso).astype(np.uint8)
    M = np.full(m.shape, mat) if isinstance(mat, str) else mat
    return {"m": m.copy(), "z": (z0, z1), "f": f, "b": b, "mat": M, "matv": M if mat_verso is None else np.full(m.shape, mat_verso), "osso": osso, "nome": nome}


def alcas(g, partes, couro_x, ferro_x, meio_y, alt):
    """tira de couro do antebraço e pegador de ferro, do lado de dentro (x = coluna vista de FRENTE)"""
    y0, y1 = meio_y - alt / 2, meio_y + alt / 2
    k = max(2, round(.9 / g.v))    # espessura em voxels
    for cx, cor, mat, ponta in ((couro_x, "7a4526", "c", "4a2c1c"), (ferro_x, "77797d", "f", "3c3d40")):
        chapa = g.ret(cx - k * .75, y0 - 1, cx + k * .75, y0 + 1) | g.ret(cx - k * .75, y1 - 1, cx + k * .75, y1 + 1)
        partes.append(parte(chapa, 0, .35, ponta, "f"))
        pes = g.ret(cx - k / 2, y0, cx + k / 2, y0 + k) | g.ret(cx - k / 2, y1 - k, cx + k / 2, y1)
        partes.append(parte(pes, .35, .7, ponta, mat))
        barra = g.ret(cx - k / 2, y0, cx + k / 2, y1)
        partes.append(parte(barra, .7, 1.25, pinta(g, barra, cor, .2, degrade=.06), mat))


# ---------------------------------------------------------------- broquel: octógono de ferro, bossa em cinco degraus
def broquel():
    g = Grade(22, 22, .39)
    c = 11.0

    def oct_(r):
        k = r * .43
        return g.poli([(c - k, c - r), (c + k, c - r), (c + r, c - k), (c + r, c + k), (c + k, c + r), (c - k, c + r), (c - r, c + k), (c - r, c - k)])
    fora, aro_int, chapa = oct_(11), oct_(9.3), oct_(8.4)
    ferrugem = [("6b4030", .16), ("33221b", .14)]
    P = [parte(fora & ~aro_int, -1.15, 0, pinta(g, fora & ~aro_int, "4c3428", .25, ferrugem, semente=3), "r"),
         parte(aro_int & ~chapa, -1.3, 0, pinta(g, aro_int & ~chapa, "77706a", .2, [("5d4a3e", .25)], semente=5), "f"),
         parte(chapa, -.8, 0, pinta(g, chapa, "47494e", .1, [("4b3a31", .09), ("3a3c41", .12)], semente=7), "f",
               verso=pinta(g, chapa, "414348", .1, [("4b3a31", .1)], semente=9))]
    rebites = g.vazio()
    for k in range(16):
        a = math.radians(k * 22.5)
        i, j = int(c + 6.9 * math.sin(a) - .001 * (k > 8)), int(c - 6.9 * math.cos(a))
        rebites[j, i] = True
    P.append(parte(rebites, -1.35, -.8, "aaa59c", "f"))
    sombra = np.zeros_like(rebites); sombra[1:] = rebites[:-1]
    P.append(parte(sombra & ~rebites, -.86, -.8, "232428", "f"))
    for n, (r, cor) in enumerate(((5.6, "55565c"), (4.6, "77767a"), (3.6, "5c5c60"), (2.6, "8c8983"), (1.6, "b4afa4"))):
        m = g.disco(c, c, r)
        f = np.tile(rgb(cor), (*m.shape, 1))
        f[g.y < c - r * .5] *= 1.16          # o alto de cada degrau pega a luz; a volta inteira continua um aro
        f[g.y > c + r * .5] *= .86
        P.append(parte(m, -.8 - .55 * (n + 1), -.8 - .55 * n, np.clip(f, 0, 255), "f", nome=f"bossa{n}"))
    alcas(g, P, 15.5, 6.5, c, 11)
    return {"g": g, "partes": P}


# ---------------------------------------------------------------- cavaleiro: ponta embaixo, borda solta da placa, olho aberto
def _pipa(g, recuo):
    W, H = g.W, g.H
    r = recuo
    e, d = r, W - r
    curva = [(d, H * .46), (d - (W * .06), H * .62), (d - W * .17, H * .77), (W / 2 + 1.0, H - r * 1.55)]
    return g.poli([(e, r), (d, r), *curva, (W / 2 - 1.0, H - r * 1.55), (W - curva[2][0], curva[2][1]), (W - curva[1][0], curva[1][1]), (e, curva[0][1])])


def cavaleiro():
    g = Grade(26, 36, .395)
    fora, dentro, placa_, miolo = _pipa(g, 0), _pipa(g, 2), _pipa(g, 3.7), _pipa(g, 4.7)
    risco = [("a5adb1", .08), ("6b7175", .09)]
    P = [parte(fora & ~dentro, -1.5, 0, pinta(g, fora & ~dentro, "858c90", .24, risco, semente=11), "f"),
         # vão escuro: fundo de tábua, bem recuado, separa a borda da placa
         parte(dentro, -.45, 0, "1f1813", "m", verso=pinta(g, dentro, "463a2c", .08, degrade=.08), mat_verso="m"),
         parte(placa_ & ~miolo, -1.45, -.45, pinta(g, placa_ & ~miolo, "838a8e", .28, semente=13), "f")]
    chapa = pinta(g, miolo, "666d72", .06, [("70777b", .07)], semente=15)
    for x0, y0, dx, n in ((7, 8, 1, 3), (17, 7, 1, 3), (19, 12, -1, 3), (6, 22, 1, 3), (18, 21, -1, 3), (8, 25, 1, 2), (16, 26, -1, 2)):
        for k in range(n): chapa[y0 + k, x0 + dx * k] = rgb("a9b1b5")
    P.append(parte(miolo, -1.1, -.45, chapa, "f"))
    reb = g.vazio()
    for i, j in ((5, 5), (9, 5), (16, 5), (20, 5), (5, 11), (20, 11), (5, 17), (20, 17), (7, 23), (18, 23), (10, 28), (15, 28)): reb[j, i] = True
    P.append(parte(reb, -1.45, -1.1, "b9c0c3", "f"))
    # olho: contorno de pálpebras, pupila em relevo e cinco cílios em dente
    ol = g.poli([(6, 15.5), (10, 12), (16, 12), (20, 15.5), (16, 19), (10, 19)])
    fundo = g.poli([(8.4, 15.5), (10.6, 13.6), (15.4, 13.6), (17.6, 15.5), (15.4, 17.4), (10.6, 17.4)])
    base = g.ret(7, 11, 19, 20) & ~ol
    P.append(parte(base, -1.3, -1.1, "62686d", "f"))
    P.append(parte(fundo, -1.3, -1.1, "4a5055", "f"))
    P.append(parte(ol & ~fundo, -1.9, -1.1, pinta(g, ol & ~fundo, "a3abaf", .24, degrade=.05), "f", nome="palpebra"))
    iris = g.disco(13, 15.5, 2.2)
    P.append(parte(iris, -2.25, -1.3, pinta(g, iris, "99a1a6", .34, degrade=.05), "f", nome="pupila"))
    cil = g.vazio()
    for i, j0 in ((8, 10), (10, 9), (12, 8), (15, 9), (17, 10)):
        cil |= g.ret(i, j0, i + (2 if i == 12 else 1), 12 if i not in (8, 17) else 13)
    P.append(parte(cil & ~ol, -1.75, -1.1, pinta(g, cil & ~ol, "959da1", .24), "f"))
    # tábuas no verso
    verso = P[1]["b"]
    for i in (6, 10, 14, 18):
        verso[:, i] = (38, 30, 23)
    alcas(g, P, 9.0, 17.0, 16, 12)
    return {"g": g, "partes": P}


# ---------------------------------------------------------------- torre: moldura, viga, fresta que atravessa, três pontas
def torre():
    g = Grade(28, 50, .44)
    fresta = g.ret(8, 10, 20, 12)
    ferr = [("5f4033", .18), ("393532", .14), ("6a645e", .06)]
    corpo = g.ret(3, 0, 25, 42)
    moldura = corpo & ~g.ret(6, 3, 22, 38)
    P = [parte(moldura & ~fresta, -1.5, 0, pinta(g, moldura, "4f4541", .24, ferr, semente=21), "r")]
    tabuas = corpo & ~moldura & ~fresta
    mad = pinta(g, tabuas, "3b3128", .1, degrade=.07)
    for i in (9, 19): mad[:, i] = rgb("221c17")
    for i in (7, 11, 17, 21): mad[:, i] = mad[:, i] * 1.13
    P.append(parte(tabuas, -.85, 0, mad, "m"))
    viga = (g.ret(12, 0, 16, 42)) & ~fresta
    P.append(parte(viga, -1.95, -.85, pinta(g, viga, "5a514d", .28, ferr, semente=23), "r"))
    capa = g.ret(12, 1, 16, 8) | g.ret(12, 13, 16, 15) | g.ret(12, 34, 16, 40)
    P.append(parte(capa, -2.3, -1.95, pinta(g, capa, "625955", .28, [("5f4033", .2)], semente=25), "r"))
    aro = g.ret(6, 8, 22, 14) & ~fresta
    P.append(parte(aro, -2.45, -.85, pinta(g, aro, "6c655f", .3, [("5f4033", .14)], semente=27), "f", nome="fresta"))
    cunhas = g.poli([(6, 28), (12, 38), (6, 38)]) | g.poli([(22, 28), (22, 38), (16, 38)])
    cunhas &= ~viga
    P.append(parte(cunhas, -1.4, -.85, pinta(g, cunhas, "54443c", .26, ferr, semente=29), "r"))
    reb = g.ret(3.8, 1, 5.2, 3) | g.ret(22.8, 1, 24.2, 3)
    P.append(parte(reb, -2.0, -1.5, "77706a", "f"))
    # moldura de base: três degraus que alargam
    for y0, y1, x0, z, cor in ((36, 38, 2, -1.85, "54453f"), (38, 40, 1, -2.1, "5b4d46"), (40, 44, 0, -2.4, "62524a")):
        m = g.ret(x0, y0, 28 - x0, y1)
        P.append(parte(m, z, 0, pinta(g, m, cor, .28, ferr, semente=31 + y0), "r"))
    bloco = g.ret(11, 37, 17, 44)
    P.append(parte(bloco, -2.8, -2.0, pinta(g, bloco, "655750", .3, [("5f4033", .2)], semente=41), "r"))
    pontas = g.vazio()
    for cx, fim in ((6, 48), (14, 50), (22, 48)):
        pontas |= g.ret(cx - 2, 44, cx + 2, 46) | g.ret(cx - 1, 46, cx + 1, fim - 1) | g.ret(cx - 1 if cx <= 14 else cx, fim - 1, cx if cx <= 14 else cx + 1, fim)
    P.append(parte(pontas, -1.4, -.3, pinta(g, pontas, "483a34", .3, [("5f4033", .25)], semente=43), "r"))
    for q in P:    # verso: mesmas tábuas, sem a ferrugem clara da frente
        if q["mat"][0, 0] == "m": continue
        q["b"] = (q["b"].astype(float) * .88).astype(np.uint8)
    alcas(g, P, 19.0, 9.0, 26, 14)
    return {"g": g, "partes": P}


# ---------------------------------------------------------------- Portão do Carcereiro
_RACHA = [13, 13, 12, 12, 13, 14, 14, 13, 12, 12, 11, 12, 13, 13, 12, 12, 13, 14, 13, 13, 12, 12, 13, 13,
          14, 14, 13, 12, 12, 13, 13, 12, 11, 12, 13, 13, 14, 13, 13, 12, 12, 13, 13, 13]


def _corrente(g, celulas, z0, z1, P, nome="corrente"):
    """corrente fina numa diagonal de 45°: aros de um voxel com o miolo escuro, ligados por um pino. Ferro um tom acima das faixas"""
    aro, miolo, pino = g.vazio(), g.vazio(), g.vazio()
    for k, (i, j) in enumerate(celulas):
        fase = k % 5
        if fase in (1, 2):
            aro[j, i - 1] = aro[j, i + 1] = True
            miolo[j, i] = True
        elif fase == 4: pino[j, i] = True
        else: aro[j, i] = True
    tudo = aro | miolo | pino
    sombra = np.zeros_like(tudo)
    sombra[1:] = tudo[:-1]
    P.append(parte(sombra & ~tudo, z0 + .3, z1, "121317", "r", nome=nome))
    P.append(parte(miolo, z0 + .25, z1, "121317", "r", nome=nome))
    P.append(parte(aro, z0, z1, "40434e", "r", nome=nome))
    P.append(parte(pino, z0 - .1, z1, "353842", "r", nome=nome))


def portao():
    g = Grade(27, 44, .455)
    cx = 13.5

    def arco(r):
        return (g.disco(cx, 13.5, 13.5 - r) & (g.y < 13.5)) | g.ret(r, 13.5 - .01, 27 - r, 44 - r)
    fora, miolo = arco(0), arco(2.6)
    racha, beira = g.vazio(), g.vazio()
    for j in range(g.H):
        i = _RACHA[min(j, len(_RACHA) - 1)]
        larg = 2 if 6 <= j < 40 and j % 7 != 3 else 1
        racha[j, i:i + larg] = True
        beira[j, max(0, i - 1):i + larg + 1] = True
    racha &= fora
    beira &= fora & ~racha
    ferro = [("2b2d34", .14), ("34363f", .12)]
    moldura = fora & ~miolo & ~racha
    P = [parte(moldura, -2.2, 0, pinta(g, moldura, "25272e", .42, ferro, degrade=.06, semente=51), "f", nome="moldura")]
    tab = miolo & ~racha
    mad = pinta(g, tab, "6b5138", .08, degrade=.08)
    for i in (5, 9, 17, 21): mad[:, i] = rgb("3d2d20")
    for i in (6, 10, 18, 22): mad[:, i] = mad[:, i] * 1.14
    mad[beira & tab] = mad[beira & tab] * .5
    P.append(parte(tab, -1.9, 0, mad, "m", nome="tabuas"))
    # a luz mora no meio da espessura: forte na frente, apagada no verso
    P.append(parte(racha, -1.1, -.7, "7cf2e0", "g", verso="24504e", mat_verso="t", nome="racha"))
    faixas = (g.ret(2.6, 13, 24.4, 16) | g.ret(2.6, 32, 24.4, 35)) & ~racha
    P.append(parte(faixas, -2.6, -1.9, pinta(g, faixas, "2a2c34", .4, ferro, degrade=.05, semente=53), "f", nome="faixa"))
    reb = g.vazio()
    for i in (4, 8, 18, 22):
        for j in (14, 33): reb[j, i] = True
    reb |= g.ret(1, 41, 2, 42) | g.ret(25, 41, 26, 42)
    P.append(parte(reb, -2.85, -2.2, "6d6660", "r"))
    # duas diagonais inteiras, do canto de cima ao canto oposto de baixo; o cadeado fica sobre o cruzamento
    _corrente(g, [(2 + k, 13 + k) for k in range(23)], -3.1, -2.6, P)
    _corrente(g, [(24 - k, 13 + k) for k in range(23)], -3.15, -2.6, P)
    cad = g.ret(10, 21, 17, 28)
    face = pinta(g, cad, "3a302d", .42, [("4d3429", .18), ("302b2a", .2)], degrade=.06, semente=57)
    P.append(parte(cad, -3.6, -2.2, face, "r", nome="cadeado"))
    alca = (g.ret(11, 18, 16, 21)) & ~g.ret(12.2, 19.2, 14.8, 21)
    P.append(parte(alca, -3.3, -2.6, pinta(g, alca, "45474f", .3), "f"))
    # fechadura: cabeça de 3 x 2 e haste de 1 voxel, claras, cercadas de escuro, para não lerem como mais um trecho da rachadura
    luz = g.ret(12, 23, 15, 25) | g.ret(13, 25, 14, 27)
    p_ = np.pad(luz, 1)
    volta = (p_[:-2, 1:-1] | p_[2:, 1:-1] | p_[1:-1, :-2] | p_[1:-1, 2:]) & ~luz
    P.append(parte(volta, -3.66, -3.55, "0c1516", "t", nome="furo_borda"))
    P.append(parte(luz, -3.72, -3.6, "62c9bd", "g", nome="furo"))
    # os restos descem além da porta: caixas próprias abaixo da grade
    g2 = Grade(27, 52, .455)
    for q in P:
        for k in ("m", "f", "b", "mat", "matv"):
            a = q[k]
            novo = np.zeros((52, *a.shape[1:]), a.dtype)
            novo[:44] = a
            if k in ("mat", "matv"): novo[44:] = "f"
            q[k] = novo
    for x in (6, 21):
        aro = g2.ret(x - 1, 44, x + 2, 48) & ~g2.ret(x, 45, x + 1, 47)
        baixo = g2.ret(x - 1, 49, x + 2, 52) & ~g2.ret(x, 49, x + 1, 51)
        P.append(parte(aro, -1.4, -.6, pinta(g2, aro, "2c2e37", .3), "r", nome="resto"))
        P.append(parte(g2.ret(x, 47, x + 1, 50), -1.7, -.5, "353842", "r", nome="resto"))
        P.append(parte(baixo, -1.4, -.6, pinta(g2, baixo, "262830", .3), "r", nome="resto"))
    alcas(g2, P, 20.0, 7.0, 23.5, 13)
    return {"g": g2, "partes": P}


# ---------------------------------------------------------------- Meia-Lua: pedaços soltos, prata à esquerda e noite à direita
_CX, _CY, _R = 279.0, 381.0, 228.0    # a lua em vistas de docs/concept (pixels da vista de frente)
_PRATA = {
    "p_topo": [(137, 237), (160, 207), (200, 180), (250, 160), (312, 155), (343, 167), (292, 178), (248, 196), (215, 222), (196, 245), (192, 270), (165, 258)],
    "p_grande": [(100, 270), (124, 266), (185, 302), (186, 330), (164, 345), (156, 392), (162, 440), (185, 478), (150, 498), (122, 488), (97, 447), (84, 392), (85, 330)],
    "p_caco": [(160, 512), (188, 482), (212, 477), (205, 512), (186, 537), (168, 530)],
    "p_baixo": [(216, 547), (232, 505), (250, 474), (284, 500), (330, 515), (370, 535), (342, 562), (292, 572), (250, 566)],
    "p_base": [(136, 545), (164, 548), (205, 574), (258, 586), (318, 584), (346, 590), (340, 603), (290, 609), (225, 604), (172, 583), (145, 563)],
    "p_dir": [(470, 408), (473, 445), (458, 484), (428, 517), (392, 530), (378, 505), (404, 492), (436, 466), (455, 436), (461, 409)],
}
_NOITE = {
    "n_grande": [(215, 265), (248, 220), (295, 206), (352, 212), (354, 250), (332, 288), (290, 330), (262, 352), (232, 346), (232, 360), (222, 385), (219, 440), (190, 418), (186, 352), (196, 340), (232, 340), (206, 325), (204, 300)],
    "n_ponta": [(394, 204), (428, 204), (452, 232), (472, 268), (480, 302), (448, 308), (428, 288), (412, 260), (396, 232)],
    "n_meio": [(380, 259), (397, 292), (404, 312), (344, 336), (350, 310)],
    "n_dir": [(336, 380), (372, 360), (398, 348), (412, 330), (446, 342), (458, 372), (450, 420), (424, 458), (398, 492), (372, 496), (362, 440), (338, 420)],
    "n_tri": [(289, 420), (310, 424), (330, 462), (344, 494), (300, 502), (262, 478), (264, 452)],
}
ESTRELAS = [(257, 300), (410, 233), (388, 431)]


_C, _RL = 17.0, 16.0    # centro e raio da lua, em voxels de .44 px (14 px de diâmetro)
# talhos de 2 voxels (.9 px) que separam os pedaços; a divisa entre prata e noite é o quinto
_TALHOS_PRATA = (((0.0, 9.0), (14.0, 14.5)), ((6.0, 33.0), (17.0, 21.0)), ((23.0, 35.0), (21.0, 23.0)))
_TALHOS_NOITE = (((27.5, 3.5), (21.5, 16.5), (11.0, 22.0)), ((21.5, 16.5), (34.0, 21.0)))
_ESTRELAS_LUA = ((16, 10), (28, 13), (21, 21))    # canto do voxel; 2 x 2 voxels = 1 px do modelo


def _talho(g, linhas):
    m = g.vazio()
    for pts in linhas:
        for (ax, ay), (bx, by) in zip(pts, pts[1:]):
            dx, dy = bx - ax, by - ay
            s = np.clip(((g.x - ax) * dx + (g.y - ay) * dy) / (dx * dx + dy * dy), 0, 1)
            m |= np.hypot(g.x - ax - s * dx, g.y - ay - s * dy) < .95
    return m


def _regioes(m):
    """manchas ligadas pelos lados, da maior para a menor"""
    resta, out = m.copy(), []
    while resta.any():
        r = np.zeros_like(m)
        r[tuple(np.argwhere(resta)[0])] = True
        while True:
            p = np.pad(r, 1)
            novo = resta & (r | p[:-2, 1:-1] | p[2:, 1:-1] | p[1:-1, :-2] | p[1:-1, 2:])
            if novo.sum() == r.sum(): break
            r = novo
        resta &= ~r
        out.append(r)
    return sorted(out, key=lambda r: -r.sum())


def lua():
    g = Grade(34, 34, .44)
    P, voa = [], {}
    disco = g.disco(_C, _C, _RL)
    # prata: o crescente da esquerda e de baixo, o que sobra do disco fora do círculo da noite
    dentro = g.disco(_C + 8.4, _C - 6.0, 14.0)
    divisa = dentro & ~encolhe(dentro, 1)
    fora = g.disco(_C + 8.4, _C - 6.0, 15.5) & ~dentro    # o vão entre prata e noite fica do lado da prata
    prata = disco & ~g.disco(_C + 8.4, _C - 6.0, 15.5) & ~_talho(g, _TALHOS_PRATA)
    noite = disco & dentro & ~_talho(g, _TALHOS_NOITE)
    assert not (prata & (divisa | fora)).any()

    def pedaco(nome, m, mat, semente):
        voa[nome] = (g.x[m].mean() - _C, g.y[m].mean() - _C)
        if mat == "p":
            alto = encolhe(m, 1)
            P.append(parte(m, -1.25, 0, pinta(g, m, "aab0b9", .24, [("9aa0aa", .1)], semente=semente), mat, osso=nome))
            P.append(parte(alto, -1.8, -1.25, pinta(g, alto, "d0d5da", .14, [("bcc2ca", .1)], semente=3 + semente), mat, osso=nome))
        else:
            P.append(parte(m, -1.15, 0, pinta(g, m, "1b2850", .3, [("212f5c", .1)], degrade=.08, semente=semente), mat, osso=nome))

    for tipo, m, mat in (("prata", prata, "p"), ("noite", noite, "n")):
        for k, r in enumerate(x for x in _regioes(m) if x.sum() >= 8):
            pedaco(f"{mat}_{tipo}{k}", r, mat, 7 * k + len(tipo))

    for i, j in _ESTRELAS_LUA:
        m = g.ret(i, j, i + 2, j + 2)
        dono = next((q["osso"] for q in P if q["mat"][0, 0] == "n" and (q["m"] & m).sum() == 4), None)
        assert dono, (i, j)
        P.append(parte(m, -1.27, -1.15, "f4f2cf", "e", osso=dono))
    # a lua inteira, escondida no repouso (escala 0): aparece quando os pedaços se juntam no parry
    escura = disco & dentro
    P.append(parte(escura, -1.05, -.1, pinta(g, escura, "1b2850", .3, [("212f5c", .1)], semente=61), "n", osso="inteira"))
    P.append(parte(disco & ~dentro, -1.6, -.1, pinta(g, disco & ~dentro, "c3c9d1", .22, [("aab0b9", .12)], semente=63), "p", osso="inteira"))
    for i, j in _ESTRELAS_LUA:
        P.append(parte(g.ret(i, j, i + 2, j + 2), -1.1, -1.05, "f4f2cf", "e", osso="inteira"))
    # chapa fosca atrás, um pouco menor que a lua: é o fundo dos vãos e esconde as alças de quem olha de frente
    chapa = g.disco(_C, _C, _RL - 1.3)
    # por dentro (a vista de quem segura, em 1ª pessoa) a chapa repete a lua em tom apagado, ou lê como um buraco preto
    verso = np.tile(rgb("090c1c"), (*chapa.shape, 1))
    for q in P:
        if q["osso"].startswith("p_"): verso[q["m"]] = rgb("565d70")
        elif q["osso"].startswith("n_") and q["mat"][0, 0] == "n": verso[q["m"]] = rgb("18213f")
    P.append(parte(chapa, 0, .25, "090c1c", "t", verso=verso, nome="chapa"))
    n = len(P)
    alcas(g, P, 11.0, 23.0, _C, 12)
    for q in P[n:]:
        q["z"] = (q["z"][0] + .25, q["z"][1] + .25)
    return {"g": g, "partes": P, "voa": voa}


# ---------------------------------------------------------------- 0.16.14: os três simples (docs/concept/escudos/escudos_simples.jpg)
def _veios(g, m, cor, semente, escuro=.80, claro=1.13):
    """riscos verticais curtos, o veio da tábua"""
    img = pinta(g, m, cor, .16, degrade=.07)
    for i in range(g.W):
        for j in range(0, g.H, 4):
            s = sorte(i, j, semente)
            if s < .34:
                k = 2 + int(sorte(j, i, semente) * 4)
                img[j:j + k, i] = img[j:j + k, i] * (escuro if s < .22 else claro)
    return np.clip(img, 0, 255)


def madeira():
    """quatro tábuas desiguais com vãos escuros, uma lascada no alto, duas travessas com pregos"""
    g = Grade(24, 36, .38)
    r = lambda x0, y0, x1, y1: g.ret(x0 + 1, y0, x1 + 1, y1)    # as tábuas em 22 colunas; as travessas passam 1 de cada lado
    tabuas = (
        (r(0, 3, 5, 33) | r(1, 2, 4, 34), "7d5330"),
        (r(6, 1, 11, 35) | r(7, 0, 10, 1) | r(6, 35, 8, 36) | r(9, 35, 11, 36), "6b4427"),
        # a lascada: o alto rachado em degraus e a farpa de pé à direita
        (r(12, 8, 16, 34) | r(12, 3, 14, 8) | r(14, 6, 15, 8) | r(15, 4, 16, 8) | r(13, 34, 15, 35), "79502d"),
        (r(17, 2, 22, 32) | r(18, 1, 21, 2) | r(17, 32, 21, 33), "674124"),
    )
    P = []
    for n, (m, cor) in enumerate(tabuas):
        P.append(parte(m, -1.0, 0, _veios(g, m, cor, 71 + n), "m", verso=_veios(g, m, "573820", 81 + n)))
    vaos = r(5, 8, 6, 31) | r(11, 8, 12, 31) | r(16, 9, 17, 31)
    P.append(parte(vaos, -.35, 0, "24170e", "m", verso="1b110a", nome="vao"))
    pregos = g.vazio()
    for y0 in (8, 26):
        m = g.ret(0, y0, 24, y0 + 4)
        f = _veios(g, m, "7b5231", 91 + y0, .88, 1.07)
        f[y0] = f[y0] * 1.12
        f[y0 + 3] = f[y0 + 3] * .60
        P.append(parte(m, -1.55, -1.0, f, "m"))
        for i in (2, 8, 13, 19):
            pregos[y0 + 1, i + 1] = True
    P.append(parte(pregos, -1.8, -1.55, "4e4b57", "f", nome="prego"))
    sombra = np.zeros_like(pregos); sombra[1:] = pregos[:-1]
    P.append(parte(sombra, -1.62, -1.55, "2a1c12", "f"))
    alcas(g, P, 16.5, 7.5, 18, 12)
    return {"g": g, "partes": P}


def ferrado():
    """disco de tábuas escuras, aro de ferro, uma faixa com quatro rebites; sem ponta no meio"""
    g = Grade(29, 29, .39)
    c = 14.5
    fora, dentro = g.disco(c, c, 14.5), g.disco(c, c, 12.3)
    ferro = [("8d8e92", .10), ("66676c", .10)]
    mad = _veios(g, dentro, "51372a", 101, .82, 1.1)
    verso = _veios(g, dentro, "4a3224", 103, .82, 1.1)
    for i in (6, 10, 14, 18, 22):
        mad[:, i] = rgb("241710")
        verso[:, i] = rgb("20150e")
    P = [parte(dentro, -.8, 0, mad, "m", verso=verso),
         parte(fora & ~dentro, -1.35, 0, pinta(g, fora & ~dentro, "77787d", .26, ferro, degrade=.08, semente=105), "f",
               verso=pinta(g, fora & ~dentro, "55565c", .2, degrade=.06, semente=107))]
    faixa = g.ret(0, 12, 29, 17) & g.disco(c, c, 13.4)
    f = pinta(g, faixa, "85868b", .16, degrade=.05, semente=109)
    f[12] = f[12] * 1.08
    f[16] = f[16] * .72
    P.append(parte(faixa, -1.55, -.8, f, "f"))
    rebites = g.vazio()
    for i in (3, 9, 18, 24):
        rebites[13:15, i:i + 2] = True      # quadrados, com faixa sobrando em cima e embaixo
    fr = np.tile(rgb("3a3b41"), (29, 29, 1))
    for i in (3, 9, 18, 24):
        fr[13, i] = rgb("b4b5b8")
    P.append(parte(rebites, -1.95, -1.55, fr, "f", nome="prego"))
    sombra = np.zeros_like(rebites); sombra[1:] = rebites[:-1]
    P.append(parte(sombra & ~rebites, -1.62, -1.55, "26272c", "f"))
    # no verso, as cabeças batidas dos rebites
    for i in (3, 9, 18, 24):
        verso[14, i] = rgb("77787d")
    P[0]["b"] = verso.astype(np.uint8)
    alcas(g, P, 20.5, 8.5, c, 13)
    return {"g": g, "partes": P}


def ferro():
    """U de ferro: topo reto, fundo redondo sem ponta, um vinco em pé, borda rebitada, amassados e ferrugem"""
    g = Grade(24, 36, .39)
    meia = 12 * np.clip(1 - (np.clip(g.y - 23, 0, None) / 13.0) ** 2.4, 0, 1) ** (1 / 2.4)
    fora = np.abs(g.x - 12) <= meia
    miolo = encolhe(fora, 3)
    aro = fora & ~miolo
    manchas = [("97989b", .09), ("7c7d81", .10)]
    fa = pinta(g, aro, "8e8f93", .26, manchas, degrade=.08, semente=121)
    fm = pinta(g, miolo, "6d6e73", .04, [("75767a", .10), ("66676c", .10)], degrade=.07, semente=123)
    luz, sombra_ = borda(miolo)
    fm[luz] = rgb("45464c")        # o miolo é rebaixado: a borda de cima e da esquerda fica na sombra do aro
    fm[sombra_] = rgb("86878b")
    ma, mm = np.full(fora.shape, "f"), np.full(fora.shape, "f")
    # amassados: canto de sombra em cima, fio de luz embaixo
    for i, j in ((6, 6), (16, 12), (7, 22), (15, 26)):
        fm[j, i:i + 2] = rgb("56575d"); fm[j + 1, i] = rgb("56575d")
        fm[j + 1, i + 1:i + 3] = rgb("85868a"); fm[j + 2, i + 1] = rgb("85868a")
    for i, j, img, mat, cor in ((7, 9, fm, mm, "8c5434"), (17, 19, fm, mm, "8c5434"), (18, 20, fm, mm, "6f4029"), (6, 27, fm, mm, "7c4a30"),
                                (21, 1, fa, ma, "8c5434"), (20, 2, fa, ma, "6f4029"), (2, 24, fa, ma, "7c4a30")):
        img[j, i] = rgb(cor); mat[j, i] = "r"
    rebites = g.vazio()
    for i, j in ((1, 1), (7, 1), (16, 1), (22, 1), (1, 8), (22, 8), (1, 15), (22, 15), (1, 22), (22, 22), (3, 30), (20, 30), (8, 34), (15, 34)):
        assert aro[j, i], (i, j)
        rebites[j, i] = True
        if aro[j + 1, i]: fa[j + 1, i] = rgb("47484e")
    verso = pinta(g, fora, "55565c", .16, [("5d5e63", .1)], degrade=.07, semente=125)
    bl, bs = borda(miolo)
    verso[bl | bs] = rgb("3b3c42")
    verso[3:32, 11:13] = rgb("44454b")
    verso[rebites] = rgb("8f9094")
    P = [parte(aro, -1.3, 0, fa, ma, verso=verso), parte(miolo, -.8, 0, fm, mm, verso=verso)]
    vinco = g.ret(11, 3, 13, 32) & miolo
    fv = np.tile(rgb("97989c"), (36, 24, 1))
    fv[:, 11] = rgb("b0b1b4"); fv[:, 12] = rgb("74757a")
    fv[31] = fv[31] * .72
    P.append(parte(vinco, -1.45, -.8, fv, "f"))
    fio = g.ret(13, 4, 14, 32) & miolo        # a sombra que o vinco joga
    P.append(parte(fio, -.86, -.8, "4c4d53", "f"))
    P.append(parte(rebites, -1.55, -1.3, "c4c4c2", "f", nome="prego"))
    alcas(g, P, 17.0, 7.0, 17, 12)
    return {"g": g, "partes": P}


ESCUDOS = {"broquel": broquel, "cavaleiro": cavaleiro, "torre": torre, "portao": portao, "lua": lua,
           "madeira": madeira, "ferrado": ferrado, "ferro": ferro}


def _do_modelo(nome):
    """ícone 32x32 tirado do próprio modelo: as partes vistas de frente, reduzidas; pregos e vãos são repostos para não sumirem"""
    D = ESCUDOS[nome]()
    g, P = D["g"], sorted(D["partes"], key=lambda q: -q["z"][0])
    cheio = np.zeros((g.H, g.W, 4), np.uint8)
    for q in P:
        cheio[q["m"], :3] = q["f"][q["m"]]
        cheio[q["m"], 3] = 255
    js, is_ = np.where(cheio[..., 3] > 0)
    cheio = cheio[js.min():js.max() + 1, is_.min():is_.max() + 1]
    H, W = cheio.shape[:2]
    s = 30 / max(W, H)
    w, h = round(W * s), round(H * s)
    peq = cheio[((np.arange(h) + .5) * H / h).astype(int)][:, ((np.arange(w) + .5) * W / w).astype(int)].copy()
    for q in P:
        if q["nome"] not in ("prego", "vao"): continue
        for j, i in np.argwhere(q["m"]):
            y, x = int((j - js.min() + .5) * h / H), int((i - is_.min() + .5) * w / W)
            peq[y, x, :3] = q["f"][j, i]
    ox, oy = (32 - w) // 2, (32 - h) // 2
    return _icone(lambda d: [d.point((ox + x, oy + y), tuple(int(v) for v in peq[y, x])) for y in range(h) for x in range(w) if peq[y, x, 3]])


# ---------------------------------------------------------------- ícones 32x32
def _icone(pinta_):
    im = Image.new("RGBA", (32, 32))
    pinta_(ImageDraw.Draw(im))
    a = np.asarray(im).copy()
    m = a[..., 3] > 0
    p = np.pad(m, 1)
    contorno = ~m & (p[:-2, 1:-1] | p[2:, 1:-1] | p[1:-1, :-2] | p[1:-1, 2:])
    a[contorno] = (18, 14, 18, 255)
    return Image.fromarray(a)


def _hex(h): return "#" + h


def icone(nome):
    if nome in ("madeira", "ferrado", "ferro"):
        return _do_modelo(nome)
    H = _hex

    def bro(d):
        oct_ = lambda r: [(16 + r * a, 16 + r * b) for a, b in ((-.42, -1), (.42, -1), (1, -.42), (1, .42), (.42, 1), (-.42, 1), (-1, .42), (-1, -.42))]
        d.polygon(oct_(14), fill=H("5a3b2c")); d.line(oct_(14)[-2:] + oct_(14)[:3], fill=H("8a5c44"), width=1)
        d.polygon(oct_(11.6), fill=H("8a847c")); d.polygon(oct_(10.2), fill=H("46484e"))
        for k in range(8):
            a = math.radians(k * 45 + 22.5); x, y = int(16 + 8.4 * math.sin(a)), int(16 - 8.4 * math.cos(a))
            d.point((x, y), H("c4bfb4")); d.point((x, y + 1), H("2a2b30"))
        for r, c in ((6, "2e2f34"), (5, "626368"), (3.5, "7d7b77"), (2, "b5b1a8")): d.ellipse((16 - r, 16 - r, 16 + r, 16 + r), fill=H(c))
        d.point((15, 15), H("e8e4da"))

    def cav(d):
        pipa = lambda r: [(5 + r, 2 + r), (27 - r, 2 + r), (27 - r, 15), (24 - r * .6, 22), (16, 30 - r * 1.5), (8 + r * .6, 22), (5 + r, 15)]
        d.polygon(pipa(0), fill=H("aab1b5")); d.polygon(pipa(2), fill=H("2c231d")); d.polygon(pipa(3), fill=H("7d858a"))
        d.line([(8, 6), (8, 15)], fill=H("9ca4a8"))
        for x in (11, 13, 16, 19, 21): d.line([(x, 9 if x in (13, 16, 19) else 10), (x, 11)], fill=H("c9d0d3"))
        d.polygon([(9, 15), (13, 12), (19, 12), (23, 15), (19, 18), (13, 18)], fill=H("cdd4d7"))
        d.polygon([(11, 15), (14, 13), (18, 13), (21, 15), (18, 17), (14, 17)], fill=H("363c41"))
        d.rectangle((15, 14, 17, 16), fill=H("b7bfc3")); d.point((15, 14), H("eef2f3"))

    def tor(d):
        d.rectangle((8, 1, 24, 24), fill=H("6a564b")); d.rectangle((10, 3, 22, 22), fill=H("3a3027"))
        for x in (12, 20): d.line([(x, 3), (x, 22)], fill=H("221b16"))
        d.rectangle((15, 1, 17, 25), fill=H("8a7a70")); d.line([(17, 1), (17, 25)], fill=H("4c3d35"))
        d.polygon([(10, 17), (14, 22), (10, 22)], fill=H("7b5746")); d.polygon([(22, 17), (22, 22), (18, 22)], fill=H("7b5746"))
        d.rectangle((10, 6, 22, 10), fill=H("a79c90")); d.rectangle((11, 8, 21, 8), fill=(0, 0, 0, 0))
        d.rectangle((7, 23, 25, 24), fill=H("8c6550")); d.rectangle((6, 25, 26, 26), fill=H("6a4a3b"))
        for x in (9, 16, 23): d.polygon([(x - 1, 27), (x + 1, 27), (x, 30)], fill=H("8c7468"))
        d.line([(8, 1), (8, 22)], fill=H("9a8274"))

    def por(d):
        d.pieslice((6, 1, 26, 21), 180, 360, fill=H("3c3f49")); d.rectangle((6, 11, 26, 27), fill=H("3c3f49"))
        d.pieslice((8, 3, 24, 19), 180, 360, fill=H("8a6a48")); d.rectangle((8, 11, 24, 25), fill=H("8a6a48"))
        for x in (11, 21): d.line([(x, 6), (x, 25)], fill=H("5a4330"))
        for y in (9, 21): d.line([(7, y), (25, y)], fill=H("4a4e59"), width=2)
        d.line([(16, 1), (16, 4), (15, 7), (17, 11), (16, 15), (16, 22), (15, 25), (16, 27)], fill=H("7ffbe9"), width=2)
        for a, b in (((7, 9), (14, 15)), ((25, 9), (18, 15)), ((7, 22), (13, 18)), ((25, 22), (19, 18))):
            for k in range(7):
                x, y = a[0] + (b[0] - a[0]) * k / 6, a[1] + (b[1] - a[1]) * k / 6
                d.point((round(x), round(y)), H("c3c8d4" if k % 2 == 0 else "262830")); d.point((round(x), round(y) + 1), H("5b606e" if k % 2 == 0 else "262830"))
        d.rectangle((14, 13, 18, 14), fill=H("6c6660")); d.rectangle((13, 15, 19, 21), fill=H("8a6450")); d.line([(13, 15), (19, 15)], fill=H("b08a72"))
        d.rectangle((15, 17, 17, 18), fill=H("0f2a2a")); d.line([(16, 17), (16, 19)], fill=H("9ffff0"))
        for x in (10, 22):
            d.rectangle((x - 1, 28, x + 1, 30), fill=H("5b606e")); d.point((x, 29), H("15161b"))

    def lua_(d):
        k = 14.0 / _R
        V = lambda p: (16 + (p[0] - _CX) * k, 16 + (p[1] - _CY) * k)
        for n, pts in _PRATA.items():
            d.polygon([V(p) for p in pts], fill=H("c9ced6"))
            d.line([V(p) for p in pts[:3]], fill=H("f0f3f6"))
        for n, pts in _NOITE.items():
            d.polygon([V(p) for p in pts], fill=H("233268"))
        for q in ESTRELAS:
            x, y = (int(v) for v in V(q))
            d.point((x, y), H("fffbd0"))
    return _icone({"broquel": bro, "cavaleiro": cav, "torre": tor, "portao": por, "lua": lua_}[nome])
