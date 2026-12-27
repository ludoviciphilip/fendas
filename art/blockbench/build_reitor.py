#!/usr/bin/env python3
"""O Reitor (fendas:reitor): trono alto de pedra carregado por seis raízes de sombra, um velho pálido sentado nele.
62 px de altura, ponta das raízes em y = 0, frente em -Z, direita do personagem em +X.

fendas:estado -> ordem de CLIPES (0 idle ... 14 morre). Cada clipe é a pose inteira.
fendas:fase   -> 1 a 3: ossos f1_*/f2_*/f3_* (rosto) e f3_* (raízes que sobem no trono).
fendas:velas  -> 0 a 8 acesas: a vela n arde enquanto velas >= n (a 1, mais alta, é a última a apagar).
(partes e brilho em addon/scripts/reitor_rp.py)

Rodar: (ulimit -S -v 3000000; /usr/bin/python3 art/blockbench/build_reitor.py)
"""
import json
import math
import sys

from PIL import Image

sys.dont_write_bytecode = True
import bandidos_kit as K
import build_dis_desbotados as D
from build_dis_desbotados import FACES, euler, hexc, mmul, mt, mv, to_euler, unit

K.SIZE = D.SIZE = 256
STEM = "reitor"
FPS = K.FPS
TAU = math.tau


def face_px(c, f):
    """densidade por caixa; face que ninguém vê gasta 1 px."""
    if f in c.get("oculto", ()):
        return 1, 1
    if f == "north" and "ppu_frente" in c:
        c = dict(c, ppu=c["ppu_frente"])
    elif c.get("ppu") is None:
        c = dict(c, ppu=2)
    return K.face_px(c, f)


D.face_px = face_px


def pack(m):
    """skyline (o empacotador por prateleiras desperdiça um quinto do atlas com tantas caixas), 1 px de folga."""
    rects = sorted(((D.face_px(c, f), i, f) for i, c in enumerate(m.cubes) for f in FACES),
                   key=lambda r: (-r[0][1], -r[0][0], r[1], r[2]))
    alto = [0] * (D.SIZE + 1)
    out, topo = {}, 0
    for (w, h), i, f in rects:
        melhor = None
        for x in range(0, D.SIZE - w + 1):
            y = max(alto[x:x + w + 1] if x + w < D.SIZE else alto[x:x + w])
            if melhor is None or y < melhor[0]:
                melhor = (y, x)
        y, x = melhor
        assert y + h <= D.SIZE, f"{m.stem}: atlas cheio em {m.cubes[i]['name']}"
        out[(i, f)] = (x, y, w, h)
        for k in range(x, min(D.SIZE, x + w + 1)):
            alto[k] = y + h + 1
        topo = max(topo, y + h)
    return out, topo


D.pack = pack
CLIPES = ("idle", "anda", "acorda", "golpe1", "golpe2", "aponta", "solta", "area", "canaliza", "canta",
          "mergulha", "cansado", "corre", "muda", "morre")
DURA = {"idle": 4.0, "anda": 1.6, "acorda": 2.6, "golpe1": 1.0, "golpe2": 1.4, "aponta": 1.2, "solta": .7,
        "area": 1.8, "canaliza": 2.0, "canta": 2.4, "mergulha": 1.6, "cansado": 3.0, "corre": .8, "muda": 2.0,
        "morre": 3.5}
LACOS = ("idle", "anda", "canaliza", "canta", "cansado", "corre")
IMPACTOS = {"golpe1": .6, "golpe2": .9, "aponta": .5, "solta": .3, "area": 1.2, "mergulha": .6}
PASSADA = {"anda": (11.0, .6), "corre": (16.0, .5)}  # (curso da ponta no apoio em px, fração do ciclo no chão)

# ================================================================ paleta (amostrada do desenho)
PEDRA = [hexc(h) for h in ("2a2b2e", "3b3d40", "4a4c4f", "595b5f", "6e7074")]
TUNICA = [hexc(h) for h in ("171a23", "212532", "2c3141", "3a4053", "484f66")]
OURO = [hexc(h) for h in ("3a331f", "5a4e2e", "776739", "94824a")]
ESTOLA = [hexc(h) for h in ("191917", "262622", "33322b")]
PELE = [hexc(h) for h in ("473f3b", "665a55", "85776e", "9a8c80", "aea092")]
SOMBRA = [hexc(h) for h in ("120d18", "1e1826", "2b2334", "3a3044", "483c53")]  # rosto da fase 3
CERA = [hexc(h) for h in ("8c7650", "bda571", "dfc88e", "f2e3ae", "fff3cc")]
CERA_F3 = [hexc(h) for h in ("55544e", "77756b", "96948a", "b4b2a5", "cbc9bd")]
RAIZ = [hexc(h) for h in ("08070c", "0f0d16", "181522", "27223a")]
FOGO = [hexc(h) for h in ("d8560c", "ff9416", "ffc53a", "fff2b0")]


def rnd(*k):
    return D.rnd(*k)


# ================================================================ pintores
def pedra(seed=0, bloco=(12, 9), base=2, moldura=True, fiada=False):
    """pedra em 4 tons chapados: juntas escuras, quina clara em cima e manchas grandes, sem ruído."""
    bw, bh = bloco

    def p(f, u, v, W, H):
        if f == "down":
            return PEDRA[0]
        t = base
        if f in ("east", "west"):
            t = base - 1 if not fiada else base
        if f == "up":
            t = base + 1
        fila = v // bh
        desl = (bw // 2) * (fila % 2) + seed * 3
        col = (u + desl) // bw
        if fiada:
            r = rnd(col, fila, seed, FACES.index(f))
            t += 1 if r > .76 else -1 if r < .22 else 0
            if H > bh and v % bh == bh - 1:
                return PEDRA[0]
            if W > bw and (u + desl) % bw == bw - 1:
                return PEDRA[0]
            if v % bh == 0 and H > 3:
                t += 1
        else:
            r = rnd((u + seed) // 5, (v + seed * 2) // 4, seed, FACES.index(f))
            t += 1 if r > .83 else -1 if r < .15 else 0
        t = max(1, min(4, t))
        if moldura and W > 3 and H > 3:
            if v == 0 and f != "up":
                t = min(4, t + 1)
            if v == H - 1 or u == W - 1:
                return PEDRA[0]
            if u == 0:
                t = min(4, t + 1)
        return PEDRA[t]
    return p


GOLA_ALTA = [hexc(h) for h in ("24231f", "32312a", "403e34")]


def meia_nicho(y):
    """meia largura do vão do nicho em cada altura (arco em degraus)."""
    for topo, meia in ((47.5, 5.2), (51.5, 4.6), (54.8, 3.7), (57.4, 2.5)):
        if y < topo:
            return meia
    return 0.0


def nicho(fora, x0, x1, y0, y1):
    """pinta de sombra funda o que cai dentro do arco na face da frente; o resto é a pedra `fora`."""
    fundo, sombra = hexc("222429"), hexc("131418")

    def p(f, u, v, W, H):
        if f == "north":
            x = x1 - (u + .5) / W * (x1 - x0)
            y = y1 - (v + .5) / H * (y1 - y0)
            if abs(x) < meia_nicho(y):
                return sombra if abs(x) > min(meia_nicho(y), meia_nicho(y + 1.6)) - 1.3 else fundo
        return fora(f, u, v, W, H)
    return p


def arco_pedra(f, u, v, W, H):
    if f == "north":
        return PEDRA[4] if v == 0 else PEDRA[3]
    return PEDRA[2] if f == "up" else PEDRA[1]


def recorte_barra(base, dentes, borda=None):
    """barra rasgada: dentes recortados embaixo (alpha) nas quatro faces de lado."""
    def p(f, u, v, W, H):
        if f == "down":
            return None
        if f != "up":
            d = dentes[(u // 2 + FACES.index(f) * 3) % len(dentes)]
            d = min(d, max(0, H - 3))
            if v >= H - d:
                return None
        return base(f, u, v, W, H)
    return p


def pano(seed=0, barra=False, claro=0):
    """túnica azul-noite: dobras verticais largas de 2 a 3 px."""
    ondas = (2, 2, 2, 2, 1, 2, 2, 3, 3, 2, 2, 2, 2, 1, 1, 2)

    def p(f, u, v, W, H):
        if f == "down":
            return TUNICA[0]
        t = ondas[(u + seed * 5 + FACES.index(f) * 7) % len(ondas)]
        if f == "up":
            t = 3 if rnd(u // 4, v // 4, seed) > .25 else 2
            if W > 3 and u in (0, W - 1):
                t = 2
        else:
            if f in ("east", "west"):
                t = max(0, t - 1)
            if H > 4 and v == 0:
                t = min(4, t + 1)
            if H > 6 and v >= H - 2:
                t = max(0, t - 1)
        return TUNICA[max(0, min(4, t + claro))]
    if barra:
        return recorte_barra(p, (0, 1, 4, 2, 0, 3, 1, 5, 2, 0, 2, 4))
    return p


def ouro_gasto(u, seed=0):
    r = rnd(u // 2, seed, 11)
    return OURO[2] if r > .45 else OURO[1] if r > .15 else OURO[0]


def gola(seed=0, beira=False, alta=False):
    """gola larga e escura; o ouro gasto fica só na beira de baixo."""
    def p(f, u, v, W, H):
        if f == "down":
            return ESTOLA[0]
        if f == "up":
            tom = GOLA_ALTA if alta else ESTOLA
            return tom[2] if min(u, v, W - 1 - u, H - 1 - v) > 0 else tom[1]
        if alta:
            return GOLA_ALTA[2] if v == 0 else GOLA_ALTA[1] if v < H - 1 else ESTOLA[0]
        if beira and v == H - 1:
            return OURO[3] if rnd(u // 2, seed) > .6 else OURO[2] if rnd(u // 2, seed, 3) > .12 else OURO[0]
        return ESTOLA[2] if v == 0 else ESTOLA[1] if (u // 4 + seed) % 3 else ESTOLA[0]
    return p


def estola(ponta=False, deitada=False):
    """faixa escura com as duas bordas douradas gastas; a barra termina em bico."""
    def p(f, u, v, W, H):
        if ponta and f in ("north", "south"):
            meio = abs(u - (W - 1) / 2)
            fim = H - 1 - int(meio * .9)
            if v > fim:
                return None
            if v >= fim - 1:
                return ouro_gasto(u, 3)
        if f in ("north", "south", "up"):
            if W > 4 and u in (1, W - 2):
                return ouro_gasto(v, u)
            if u in (0, W - 1):
                return ESTOLA[0]
            return ESTOLA[2] if (u == W // 2 and v % 7 < 5) else ESTOLA[1]
        return ESTOLA[0]
    return p


def pele(seed=0, tom=None):
    tom = tom or PELE

    def p(f, u, v, W, H):
        if f == "down":
            return tom[0]
        t = 2
        if f == "up":
            t = 3
        elif f in ("east", "west"):
            t = 1
        if H > 3 and v >= H - 2:
            t -= 1
        if f != "up" and rnd(u // 3, v // 3, seed, FACES.index(f)) > .8:
            t += 1
        return tom[max(0, min(4, t))]
    return p


def falange(seed=0):
    """um dedo: claro em cima, a junta um tom abaixo; quem separa os dedos é o vão entre as caixas."""
    def p(f, u, v, W, H):
        if f == "down":
            return PELE[0]
        if f == "up":
            return PELE[4]
        if f in ("east", "west"):
            return PELE[1]
        return PELE[3] if v < H * .45 else PELE[2] if v < H - 1 else PELE[1]
    return p


def cabeca_pintada(fase):
    """13 x 15: rosto sereno e simples, sem sobrancelha e sem branco nos olhos."""
    tom = SOMBRA if fase == 3 else PELE
    lados = pele(5, tom)
    mapa = ["3333333333333",
            "3333333333333",
            "3333333333333",
            "3222222222223",
            "2222222222222",
            "2111132231112",
            "2eeee232eeee2",
            "2111232232111",
            "2222232232222",
            "1222232232221",
            "1222211122221",
            "1122222222211",
            "1122kkkkk2211",
            "1112222222111",
            "0111111111110"]
    if fase == 1:
        mapa[6] = "2kkkk232kkkk2"
    else:
        mapa[5] = "2111132231112"
        mapa[6] = "2eEEe232eEEe2"

    def p(f, u, v, W, H):
        if f != "north":
            col = lados(f, u, v, W, H)
            if f in ("east", "west") and 5 <= v <= 7 and abs(u - W // 2) <= 1:
                col = tom[1]
            return col
        c = mapa[min(14, v * 15 // H)][min(12, u * 13 // W)]
        if c == "k":
            return (hexc("2a2321") if fase != 3 else SOMBRA[0])
        if c in "eE":
            if fase == 2:
                cor = hexc("8fe8ff") if c == "e" else hexc("e2fbff")
                return (cor, True)
            cor = hexc("a24cf0") if c == "e" else hexc("e3b6ff")
            return (cor, True)
        return tom[int(c)]
    return p


def nariz(tom):
    def p(f, u, v, W, H):
        if f == "down":
            return tom[0]
        if f == "up" or v == 0:
            return tom[4]
        return tom[3] if f == "north" else tom[1]
    return p


def cera(seed=0, dentes=None, tom=None):
    """cera derretida: creme chapado, sombra nas quinas; com `dentes`, escorre em pingos recortados."""
    tom = tom or CERA

    def p(f, u, v, W, H):
        if f == "down":
            return None if dentes else tom[0]
        if f == "up":
            return tom[4] if min(u, v, W - 1 - u, H - 1 - v) > 0 else tom[3]
        col = tom[3] if v <= 1 else tom[2]
        if u == W - 1 and W > 2:
            col = tom[1]
        if u == 0 and W > 2:
            col = tom[3]
        if H > 4 and v >= H - 2:
            col = tom[1]
        if dentes:
            d = dentes[(u + seed + FACES.index(f) * 5) % len(dentes)]
            corte = max(2, int(H * d))
            if v >= corte:
                return None
            if v == corte - 1:
                col = tom[1]
        elif H > 5 and (u + seed) % 3 == 1 and v < 2 + (u * 3 + seed) % 4:
            col = tom[4]
        return col
    return p


def chama(seed=0):
    def p(f, u, v, W, H):
        if f in ("up", "down"):
            return None
        meio = (W - 1) / 2
        larg = (.35, .6, 1.0, 1.0, .75)[min(4, v * 5 // H)] * (meio + .6)
        d = abs(u - meio + (0.6 if v < H * .3 and seed % 2 else 0))
        if d > larg:
            return None
        k = v / max(1, H - 1)
        cor = FOGO[0] if k < .25 else FOGO[1] if (d > .6 or k < .5) else FOGO[2]
        if d < .6 and .55 < k < .95:
            cor = FOGO[3]
        return (cor, True)
    return p


def fumaca(seed=0):
    linhas = ["..5..", ".5...", ".4...", "..4..", "...4.", "...3.", "..3..", ".33..", ".2...", "..2..", "..2.."]
    tons = {"2": "77787c", "3": "85868a", "4": "96979b", "5": "a8a9ad"}

    def p(f, u, v, W, H):
        if f not in ("north", "south"):
            return None
        uu = u if (f == "north") == (seed % 2 == 0) else W - 1 - u
        c = linhas[min(len(linhas) - 1, v * len(linhas) // H)][min(4, uu * 5 // W)]
        return None if c == "." else hexc(tons[c])
    return p


def raiz(seed=0):
    """raiz de sombra: quase preta, uma aresta de luz fria no alto e nós grandes."""
    def p(f, u, v, W, H):
        if f == "down":
            return RAIZ[0]
        if f == "up":
            return RAIZ[2]
        t = 1
        if u == 0 and W > 1:
            t = 2
        if u == W - 1 and W > 2:
            t = 0
        r = rnd(u // 2, v // 3, seed, FACES.index(f))
        if r > .86:
            t = min(3, t + 1)
        elif r < .12:
            t = 0
        return RAIZ[t]
    return p


def lisa(cor):
    return lambda f, u, v, W, H: cor


# ================================================================ modelo
class Reitor(K.Rig):
    def B(self, bone, name, x0, x1, y0, y1, z0, z1, paint, ppu=None, oculto=(), frente=None):
        self.box(bone, name, (x0, y0, z0), (x1, y1, z1), paint)
        c = self.cubes[-1]
        c["ppu"] = ppu
        if oculto:
            c["oculto"] = oculto
        if frente:
            c["ppu_frente"] = frente


def lados(x0, x1, s):
    return (x0, x1) if s > 0 else (-x1, -x0)


# braços (pontos do lado direito)
OMBRO, COTOVELO, PULSO = (4.9, 43.0, 1.4), (7.7, 37.2, 1.0), (8.7, 36.3, -4.6)

# ---------------------------------------------------------------- raízes
LARG = (3.0, 2.6, 2.25, 1.9, 1.55, 1.25)
COMP = (7.4, 6.6, 5.6, 3.9, 3.2, 2.7)
# pontos desenhados no mundo (x, y, z): âncora, 6 segmentos e os 2 ganchos do caracol
RAIZES_PTS = (
    ("r1", 68, [(4.6, 18.2, -6.5), (8.5, 12.5, -8.0), (9.0, 6.0, -10), (12.5, 2.2, -12.2), (16.4, 3.0, -13.0),
                (17.4, 6.2, -12.4), (15.6, 8.4, -11.6), (13.2, 7.6, -11.0), (13.4, 5.6, -11.0)]),
    ("r2", -14, [(-2.6, 18.2, -7.0), (-1.2, 11.0, -8.0), (-3.2, 4.8, -10.4), (-7.4, 1.5, -12.6), (-11.2, 2.4, -13.6),
                 (-12.0, 5.4, -13.2), (-10.0, 7.2, -12.4), (-8.0, 6.2, -12.0), (-8.6, 4.4, -12.0)]),
    ("r3", 92, [(6.2, 19.0, -.5), (10.6, 14.0, 1.5), (14.6, 17.6, 5.0), (13.6, 23.6, 7.0), (14.6, 28.0, 5.0),
                (16.8, 29.0, 2.4), (17.8, 27.0, 1.0), (16.6, 25.6, 1.8), (15.6, 26.6, 2.6)]),
    ("r4", -80, [(-6.0, 18.4, -2.0), (-9.6, 12.4, -3.0), (-9.4, 6.0, -5.5), (-12.6, 2.6, -7.0), (-16.0, 4.0, -6.0),
                 (-17.0, 7.2, -4.4), (-15.4, 9.4, -3.6), (-13.4, 8.8, -3.6), (-13.4, 7.0, -3.6)]),
    ("r5", 150, [(3.6, 18.2, 6.0), (5.4, 11.6, 9.0), (3.4, 5.6, 11.8), (3.8, 1.8, 14.6), (6.4, 1.6, 17.6),
                 (8.0, 4.4, 18.4), (7.4, 7.0, 17.0), (6.4, 6.6, 14.8), (6.4, 4.8, 14.8)]),
    ("r6", -132, [(-4.4, 19.0, 6.2), (-9.6, 15.0, 10.0), (-11.0, 9.0, 13.0), (-12.6, 7.0, 16.4), (-13.8, 9.4, 19.0),
                  (-14.4, 12.8, 18.8), (-14.2, 14.2, 16.4), (-13.6, 12.6, 14.8), (-13.6, 11.0, 15.6)]),
)


def angulos(az, pts):
    """pontos do desenho -> (elevação, desvio) de cada segmento no espaço do osso de azimute."""
    a = math.radians(180 - az)
    ca, sa = math.cos(a), math.sin(a)
    phis, psis, ant = [], [], -60.0
    for p0, p1 in zip(pts, pts[1:]):
        x, y, z = unit([q - p for p, q in zip(p0, p1)])
        x, z = ca * x - sa * z, sa * x + ca * z
        phi, psi = math.degrees(math.asin(y)), math.degrees(math.atan2(x, z))
        if abs(psi) > 90:
            phi, psi = 180 - phi, psi - math.copysign(180, psi)
        phi += 360 * round((ant - phi) / 360)
        ant = phi
        phis.append(round(phi, 2))
        psis.append(round(psi, 2))
    return phis, psis


RAIZES, GANCHOS = [], []
for _n, _az, _p in RAIZES_PTS:
    _ph, _ps = angulos(_az, _p)
    RAIZES.append((_n, _az, _p[0], tuple(_ph[:6]), tuple(_ps[:6])))
    GANCHOS.append(tuple(zip(_ph[6:], _ps[6:])))
# raízes da fase 3: pontos em repouso, sobem pelos braços, pelo encosto e atravessam o colo (7 segmentos + 1 gancho)
SOBEM = (
    ("f3_a", (3.0, 2.5, -8.5), [(9, 21.6, -9), (12.2, 24.5, -10), (12.6, 29.5, -9.6), (10.6, 34.2, -9),
                                (8.2, 37.6, -7), (8.0, 39.4, -3.6), (10.6, 39.6, -1.6), (11.8, 37.2, -1.6)]),
    ("f3_b", (3.0, 2.5, -8.5), [(-9, 21.6, -8), (-12.6, 25.5, -8.4), (-12.4, 31.0, -9.6), (-11.2, 35.6, -7.4),
                                (-9.8, 37.4, -3.0), (-11.4, 40.6, .4), (-13.8, 41.4, 2.4), (-14.4, 38.8, 3.0)]),
    ("f3_c", None, [(8, 22, 12.4), (11.6, 30, 12), (11.0, 39, 10), (12.2, 47.6, 8.4), (10.6, 55.0, 7.0),
                    (7.0, 58.8, 6.4), (3.8, 56.8, 6.2), (4.6, 53.8, 6.2)]),
    ("f3_d", None, [(-12, 21.6, -8), (-10.0, 23.4, -13.0), (-4.6, 26.0, -12.6), (1.0, 23.6, -12.6),
                    (6.6, 25.0, -12.4), (10.8, 29.4, -11), (13.4, 33.0, -9.0), (14.8, 31.0, -8.0)]),
    ("f3_e", None, [(-8.5, 30, 12.2), (-11.4, 39.5, 10.4), (-11.2, 49.5, 8.0), (-8.2, 57.0, 6.4), (-2.6, 60.6, 5.9),
                    (3.8, 60.4, 5.9), (8.6, 57.4, 6.0), (9.4, 53.2, 6.0)]),
)
GANCHO_F3 = ((-2.0, -1.8, .2), (2.0, -1.4, 0), (-1.8, 1.4, 0), (2.0, .6, 0), (-1.9, -1.2, 0))
LARG3 = (3.3, 3.0, 2.6, 2.25, 1.9, 1.6, 1.3)


def quadro(d, n):
    """rotação que leva o -Y local a `d`, com o X local o mais perto de `n`."""
    y = [-a for a in unit(d)]
    x = [a - sum(p * q for p, q in zip(n, y)) * b for a, b in zip(n, y)]
    x = unit(x)
    z = [x[1] * y[2] - x[2] * y[1], x[2] * y[0] - x[0] * y[2], x[0] * y[1] - x[1] * y[0]]
    return mt([x, y, z])


def direcao(phi, psi):
    a, b = math.radians(phi), math.radians(psi)
    return (math.sin(b) * math.cos(a), math.sin(a), math.cos(b) * math.cos(a))


def locais(phis, psis):
    """rotações (pai -> filho) de uma raiz no espaço do osso de azimute."""
    out, pai = [], D.I3
    for phi, psi in zip(phis, psis):
        R = quadro(direcao(phi, psi), (1, 0, 0))
        out.append(mmul(mt(pai), R))
        pai = R
    return out


def cadeia(m, nome, pai, ancora, rots, larg, comp, ang=(0, 0, 0), seed=0, ganchos=()):
    """osso de base + n segmentos; em repouso sem rotação seria uma vara pendurada da âncora.
    ganchos: [(rotação no espaço do último segmento, comprimento, largura)] que fecham o caracol."""
    base = f"{nome}_b"
    m.bone(base, pai, ancora, rest=ang)
    ant, y, e_ant = base, ancora[1], (0, 0, 0)
    n = len(rots)
    for k, (R, w, L) in enumerate(zip(rots, larg, comp)):
        b = f"{nome}_{k}"
        e = to_euler(R, e_ant)
        m.bone(b, ant, (ancora[0], y, ancora[2]), rest=[round(v, 2) for v in e])
        ext = w * .3
        m.B(b, b, ancora[0] - w / 2, ancora[0] + w / 2, y - L - (ext if k < n - 1 else 0), y + ext * .6,
            ancora[2] - w / 2, ancora[2] + w / 2, raiz(seed * 7 + k), ppu=1)
        ant, y, e_ant = b, y - L, e
    topo = [ancora[0], y, ancora[2]]
    for j, (R, L, w) in enumerate(ganchos):
        m.B(ant, f"{nome}_g{j}", topo[0] - w / 2, topo[0] + w / 2, topo[1] - L - w * .2, topo[1] + w * .3,
            topo[2] - w / 2, topo[2] + w / 2, raiz(seed * 7 + 7 + j), ppu=1)
        m.cubes[-1].update(rot=[round(v, 2) for v in to_euler(R)], pivot=[round(v, 3) for v in topo])
        topo = [a + b for a, b in zip(topo, mv(R, [0, -L, 0]))]


def modelo():
    m = Reitor(STEM)
    m.bone("root", None, (0, 0, 0))
    m.bone("trono", "root", (0, 18, 0))
    T = "trono"

    # ------------------------------------------------ base em dois degraus
    m.B(T, "degrau_baixo", -12.2, 12.2, 18, 21.2, -12.4, 11.8, pedra(1, (13, 7), 2, fiada=True), ppu=1.5)
    m.B(T, "degrau_alto", -11.0, 11.0, 21.2, 24.2, -11.0, 11.4, pedra(4, (11, 6), 2, fiada=True), ppu=1.5,
        oculto=("down",))
    m.B(T, "degrau_frente", -8.4, 8.4, 18, 20.4, -13.8, -12.4, pedra(6, (9, 5), 2, fiada=True), ppu=1.5,
        oculto=("south",))
    m.bone("miolo", T, (0, 18, 0))
    m.B("miolo", "miolo_raiz", -6.6, 6.6, 15.6, 18.2, -6.0, 6.4, raiz(31), ppu=1, oculto=("up",))
    m.B("miolo", "miolo_no", -4.2, 3.6, 13.4, 16.0, -3.2, 4.0, raiz(37), ppu=1, oculto=("up",))
    # ------------------------------------------------ assento e braços
    m.B(T, "assento", -7.2, 7.2, 24.2, 31.0, -5.0, 8.2, pedra(9, base=1, moldura=False), ppu=1, oculto=("down", "south"))
    for s, n in ((1, "d"), (-1, "e")):
        m.B(T, f"lateral_{n}", *lados(7.2, 10.0, s), 24.2, 33.0, -4.6, 7.6, pedra(12 + s, (9, 5), 1, fiada=True),
            oculto=("down", "up", "north", "south"))
        m.B(T, f"apoio_{n}", *lados(6.8, 10.9, s), 33.0, 35.3, -8.0, 7.6, pedra(15 + s, base=3))
        m.B(T, f"coluna_{n}", *lados(7.2, 10.2, s), 24.2, 31.4, -7.2, -4.4, pedra(18 + s, (8, 12), base=3), oculto=("down", "up"))
        m.B(T, f"capitel_col_{n}", *lados(6.9, 10.6, s), 31.4, 33.0, -7.6, -4.2, pedra(21 + s, base=3), oculto=("up",))
        # pilares do encosto
        m.B(T, f"pilar_{n}", *lados(6.6, 10.0, s), 24.2, 52.6, 7.6, 11.4, pedra(24 + s, (8, 11), base=3))
        m.B(T, f"pe_pilar_{n}", *lados(6.4, 10.4, s), 24.2, 26.2, 7.2, 11.8, pedra(27 + s, base=3))
        m.B(T, f"capitel_{n}", *lados(6.0, 10.9, s), 52.6, 54.8, 6.8, 12.0, pedra(30 + s, base=3))
        m.B(T, f"imposta_{n}", *lados(6.4, 10.4, s), 54.8, 56.6, 7.2, 11.6, pedra(33 + s, base=2))
        # moldura em degraus do nicho
        for nome, x0, x1, y0, y1 in (("moldura", 5.2, 6.7, 35.3, 47.8), ("moldura_b", 4.6, 6.4, 47.5, 51.8),
                                     ("moldura_c", 3.7, 5.6, 51.5, 55.0), ("moldura_d", 2.4, 4.8, 54.8, 57.6)):
            m.B(T, f"{nome}_{n}", *lados(x0, x1, s), y0, y1, 6.8, 8.2, arco_pedra,
                oculto=("south",))
    m.B(T, "moldura_topo", -3.4, 3.4, 57.4, 59.8, 6.8, 8.2, arco_pedra, oculto=("south",))

    def encosto(f, u, v, W, H):
        if f == "south":  # costas com tijolos
            return pedra(45, (8, 5), 2, moldura=False, fiada=True)(f, u, v, W, H)
        return pedra(47, (10, 8), base=1, moldura=False)(f, u, v, W, H)
    m.B(T, "encosto", -6.8, 6.8, 24.2, 55.4, 8.2, 10.4, nicho(encosto, -6.8, 6.8, 24.2, 55.4), oculto=("down", "east", "west", "up"))
    m.B(T, "arco_0", -7.6, 7.6, 55.4, 58.0, 7.8, 11.2, nicho(pedra(50, base=3), -7.6, 7.6, 55.4, 58.0))
    m.B(T, "arco_1", -5.8, 5.8, 58.0, 60.2, 7.8, 11.2, nicho(pedra(53, base=3), -5.8, 5.8, 58.0, 60.2), oculto=("down",))
    m.B(T, "arco_2", -3.6, 3.6, 60.2, 62.0, 7.8, 11.2, pedra(56, base=3), oculto=("down",))

    # ------------------------------------------------ o velho: colo, saia e estola
    m.bone("homem", T, (0, 34, 2))
    H = "homem"
    m.B(H, "colo", -5.6, 5.6, 31.0, 37.0, -8.2, 3.4, pano(1), oculto=("down", "south"))
    m.B(H, "saia", -5.9, 5.9, 24.0, 34.6, -9.2, -6.4, pano(2, True), oculto=("down", "up"))
    for s, n in ((1, "d"), (-1, "e")):
        m.B(H, f"prega_{n}", *lados(3.4, 6.2, s), 24.1, 30.4, -9.8, -8.6, pano(4 + s, True), oculto=("down", "south"))
    m.B(H, "estola_colo", -2.3, 2.3, 36.6, 37.5, -9.75, -.6, estola(deitada=True), oculto=("down",))
    m.B(H, "estola_frente", -2.5, 2.5, 26.2, 36.8, -9.75, -9.15, estola(True), oculto=("east", "west", "south", "down"))

    # ------------------------------------------------ tronco, gola e braços
    m.bone("tronco", H, (0, 36, 2))
    TR = "tronco"
    m.B(TR, "peito", -4.8, 4.8, 36.0, 45.0, -.8, 4.6, pano(7, claro=-1), oculto=("down",))
    m.B(TR, "estola_peito", -2.2, 2.2, 36.8, 41.4, -1.3, -.8, estola(), oculto=("south", "down", "east", "west"))
    # cada degrau são caixas cruzadas (contorno redondo visto de cima); as abas caem sobre os ombros
    m.B(TR, "gola_ombro", -6.8, 6.8, 43.0, 44.8, -.9, 4.2, gola(1, True))
    m.B(TR, "gola_volta", -5.8, 5.8, 42.9, 44.7, -2.1, 5.1, gola(2, True))
    m.B(TR, "gola_frente", -4.2, 4.2, 42.8, 44.6, -2.8, 5.6, gola(6, True))
    for s, n in ((1, "d"), (-1, "e")):
        m.B(TR, f"gola_aba_{n}", *lados(6.2, 9.0, s), 42.6, 44.3, -.6, 3.9, gola(7, True))
        m.cubes[-1].update(rot=[0, 0, -26 * s], pivot=[6.4 * s, 44.3, 1.6])
    m.B(TR, "gola_alta", -5.6, 5.6, 44.6, 46.3, -.9, 4.1, gola(4, alta=True))
    m.B(TR, "gola_colo", -4.2, 4.2, 44.5, 46.2, -2.2, 5.3, gola(5, alta=True))
    m.B(TR, "gola_bico", -3.0, 3.0, 41.2, 43.0, -2.4, -.7, gola(3, True), oculto=("up", "south"))
    for s, n, num in ((1, "D", 0), (-1, "E", 1)):
        sh, el, ha = ([p[0] * s, p[1], p[2]] for p in (OMBRO, COTOVELO, PULSO))
        br, ab, mao, dedo = f"braco{n}", f"antebraco{n}", f"mao{n}", f"dedo{n}"
        m.bone(br, TR, sh, tip=el)
        m.bone(ab, br, el, tip=ha)
        m.seg(br, br, sh, el, 3.3, 3.5, pano(9 + num, claro=1), .6)
        m.seg(ab, ab, el, ha, 2.9, 3.0, pano(11 + num, claro=1), .4)
        m.seg(ab, f"punho_{n}", [a + (b - a) * .72 for a, b in zip(el, ha)], ha, 3.5, 3.5, pano(13 + num), .1)
        m.bone(mao, ab, ha)
        m.B(mao, f"palma_{n}", ha[0] - 1.5, ha[0] + 1.5, 35.35, 37.15, -7.5, -4.5, pele(3 + num))
        # quatro dedos dobrados sobre a quina do braço do trono, com vão entre eles
        for k, ponta in enumerate((34.3, 33.6, 33.5, 34.1)):
            x = ha[0] + s * (-1.5 + k * .8)
            m.B(mao, f"dedos_{n}{k}", *sorted((x, x + s * .6)), ponta, 36.75 - .12 * abs(k - 1), -8.75, -7.45,
                falange(k), ppu=3)
        m.B(mao, f"polegar_{n}", *sorted((ha[0] - 2.05 * s, ha[0] - 1.4 * s)), 34.55, 36.2, -6.8, -5.2, pele(7 + num))
        m.bone(dedo, mao, (ha[0] + .6 * s, 36.6, -7.5))
        # escondido dentro da palma; desliza para a frente quando aponta
        m.B(dedo, f"indicador_{n}", ha[0] + .1 * s - .55, ha[0] + .1 * s + .55, 35.7, 36.8, -7.4, -4.6, pele(9 + num))

    # ------------------------------------------------ cabeça (uma por fase), cera e velas
    m.B(TR, "pescoco", -1.9, 1.9, 44.6, 46.4, -.9, 2.9, pele(21), oculto=("up", "down"))
    m.bone("cabeca", TR, (0, 46.0, 1.0))
    for fase in (1, 2, 3):
        b = f"f{fase}_rosto"
        tom = SOMBRA if fase == 3 else PELE
        m.bone(b, "cabeca", (0, 46.0, 1.0))
        m.B(b, f"cranio_{fase}", -3.3, 3.3, 45.6, 53.2, -2.8, 3.6, cabeca_pintada(fase))
        m.B(b, f"nariz_{fase}", -.7, .7, 48.0, 50.6, -3.6, -2.8, nariz(tom), oculto=("south",))
    m.bone("boca", "cabeca", (0, 46.6, -2.4))
    m.B("boca", "boca_aberta", -1.4, 1.4, 45.9, 47.7, -2.6, -2.2, lisa(hexc("0c0809")),
        oculto=("south", "up", "down", "east", "west"))

    for s, n in ((1, "d"), (-1, "e")):
        x = 3.45 * s
        m.B("cabeca", f"escorre_{n}", x - .35, x + .35, 46.4, 53.4, -2.4 if s > 0 else -.6, 2.0 if s > 0 else 2.8,
            cera(3 + s, (.6, .5, .3, .25, .45, .3, .2, .4, .6, .35)), oculto=("up",))
    m.B("cabeca", "cera_topo", -3.45, 3.45, 52.7, 54.0, -3.0, 3.75, cera(1, (1, .5, .45, 1, .9, .4, .5, .45, .8, 1, .45)))
    m.B("cabeca", "toco_a", -3.1, -1.5, 54.0, 55.6, 1.4, 3.0, cera(5), oculto=("down",))
    m.B("cabeca", "toco_b", 1.3, 2.7, 54.0, 56.4, 1.8, 3.2, cera(8), oculto=("down",))
    for k, (sx, sz) in enumerate(((5.6, -1.4), (-5.6, -1.4))):
        m.B(TR, f"cera_ombro_{k}", sx - 1.6, sx + 1.6, 44.7, 47.0, sz - 1.4, sz + 2.6,
            cera(11 + k, (1, .7, .6, 1, .65, .8, .55, 1)), oculto=("down",))

    # (osso pai, x, z, base, topo, largura)
    velas = (("cabeca", 0.0, .4, 54.0, 60.0, 1.5), ("cabeca", 2.5, -.7, 54.0, 58.2, 1.4),
             ("cabeca", -2.4, -.5, 54.0, 57.0, 1.4), ("cabeca", -.7, -2.1, 54.0, 55.8, 1.3),
             (TR, 6.4, .6, 46.8, 51.0, 1.7), (TR, -6.3, .4, 46.8, 50.2, 1.7),
             (TR, 4.7, -1.5, 46.8, 49.2, 1.5), (TR, -4.8, -1.5, 46.8, 49.6, 1.5))
    for i, (pai, x, z, y0, y1, w) in enumerate(velas, 1):
        m.B(pai, f"vela_{i}", x - w / 2, x + w / 2, y0 - .2, y1, z - w / 2, z + w / 2, cera(i * 3))
        m.bone(f"chama{i}", pai, (x, y1, z))
        m.B(f"chama{i}", f"chama_{i}", x - .6, x + .6, y1 + .05, y1 + 2.0, z - .45, z + .45, chama(i),
            oculto=("up", "down"))
        m.bone(f"fumo{i}", pai, (x, y1, z))
        m.B(f"fumo{i}", f"fumo_{i}", x - 1.25, x + 1.25, y1 + .2, y1 + 5.6, z - .05, z + .05, fumaca(i),
            oculto=("up", "down", "east", "west"))

    # ------------------------------------------------ as seis raízes que carregam
    for i, (nome, az, anc, phis, psis) in enumerate(RAIZES):
        ph = list(phis) + [g[0] for g in GANCHOS[i]]
        ps = list(psis) + [g[1] for g in GANCHOS[i]]
        rots = locais(ph, ps)
        ult = quadro(direcao(ph[5], ps[5]), (1, 0, 0))
        ganchos = [(mmul(mt(ult), quadro(direcao(ph[k], ps[k]), (1, 0, 0))), L, w)
                   for k, L, w in ((6, 2.5, 1.1), (7, 2.0, .95))]
        cadeia(m, nome, "root", anc, rots[:6], LARG, COMP, (0, 180 - az, 0), i, ganchos)

    # ------------------------------------------------ fase 3: raízes maiores que sobem
    for i, (nome, _, pts) in enumerate(SOBEM):
        d = unit([q - p for p, q in zip(pts[-2], pts[-1])])
        fim = [a + b for a, b in zip(pts[-1], GANCHO_F3[i])]
        todos = list(pts) + [fim]
        frames, normal = [], (1, 0, 0) if nome not in ("f3_d", "f3_e") else (0, 0, 1)
        for a, b in zip(todos, todos[1:]):
            d = unit([q - p for p, q in zip(a, b)])
            proj = [n - sum(x * y for x, y in zip(normal, d)) * c for n, c in zip(normal, d)]
            if sum(v * v for v in proj) < .04:
                proj = [0, 0, 1]
            normal = unit(proj)
            frames.append(quadro(d, normal))
        rots, ant = [], D.I3
        for R in frames[:-1]:
            rots.append(mmul(mt(ant), R))
            ant = R
        ganchos = [(mmul(mt(frames[-2]), frames[-1]), math.dist(todos[-2], todos[-1]), 1.15)]
        if nome == "f3_e":  # o caracol da ponta que cruza por cima
            volta = quadro((-.5, 1.0, 0), (0, 0, 1))
            ganchos.append((mmul(mt(frames[-2]), volta), 1.8, 1.0))
        cadeia(m, nome, T, pts[0], rots, LARG3, [math.dist(a, b) for a, b in zip(pts, pts[1:])], (0, 0, 0), 9 + i,
               ganchos)
    return m


# ================================================================ parâmetros de pose
def raiz_q(phis, psis, da=0.0):
    return [da] + list(phis) + list(psis)


BASE = dict(tx=0.0, ty=0.0, tz=0.0, rx=0.0, ry=0.0, rz=0.0, tr=[0, 0, 0], hd=[-4, 0, 0],
            md=list(PULSO), me=[-PULSO[0], PULSO[1], PULSO[2]], mrd=[0, 0, 0], mre=[0, 0, 0],
            dd=0.0, de=0.0, boca=0.0, fogo=1.0, f1=1.0, piso=0.0, some=0.0)
for i, (_, _, _, phis, psis) in enumerate(RAIZES):
    BASE[f"r{i}"] = raiz_q(phis, psis)


def onda(q, fase, amp=1.0, ciclos=1):
    """ondulação com atraso de um segmento para o outro; nas pontas é maior."""
    for i in range(6):
        v = list(q[f"r{i}"])
        for k in range(6):
            a = amp * (0, 2.0, 4.0, 6.0, 9.0, 13.0)[k]
            v[1 + k] += a * math.sin(ciclos * fase + i * 1.9 - k * .85)
            v[7 + k] += .6 * a * math.sin(ciclos * fase + i * 2.7 - k * .7 + 1.3)
        q[f"r{i}"] = v
    return q


def q_idle(t):
    k = TAU * t / DURA["idle"]
    s = math.sin(k)
    q = dict(BASE, ty=.55 * math.sin(k + .4), rz=.9 * math.sin(k - .6), rx=.5 * math.sin(k + 1.6),
             tr=[1.1 * math.sin(2 * k), 0, 0], hd=[-4 + 1.8 * math.sin(k - 1.2), 2.0 * math.sin(k + .5), 0],
             boca=0.0)
    return onda(q, k, .8)


ZERO = q_idle(0.0)  # todo clipe começa e termina aqui


def tk(keys, t):
    """keys: [(t, mudanças sobre o repouso, easing do trecho que chega nela)]."""
    full = [(k[0], {**ZERO, **k[1]}, k[2] if len(k) > 2 else "io") for k in keys]
    if t <= full[0][0]:
        return dict(full[0][1])
    for (t0, a, _), (t1, b, e) in zip(full, full[1:]):
        if t <= t1 + 1e-9:
            k = K.ease(min(1.0, (t - t0) / (t1 - t0)), e)
            return {n: K.mixv(a[n], b[n], k) for n in a}
    return dict(full[-1][1])


def com_raizes(mapa):
    """atalho: {indice: (phis, psis, da)} -> parâmetros das raízes."""
    return {f"r{i}": raiz_q(*v) for i, v in mapa.items()}


def todas(phis, psis=None, da=0.0, mant=0.0):
    out = {}
    for i, (_, _, _, p0, s0) in enumerate(RAIZES):
        lado = 1 if i % 2 == 0 else -1
        ph = [a + (b - a) * mant for a, b in zip(phis, p0)]
        ps = [lado * v for v in psis] if psis else list(s0)
        out[f"r{i}"] = raiz_q(ph, ps, da)
    return out


def mao(s, x, y, z):
    return [s * x, y, z]


# ---------------------------------------------------------------- andar: a ponta que apoia fica parada no chão
def pontos(anc_w, az, v, piso, esc=None):
    """pontos (mundo) de uma raiz com o chão aplicado; devolve (pontos, elevações depois do chão)."""
    da, phis, psis = v[0], v[1:7], v[7:13]
    a = math.radians(180 - az + da)
    ca, sa = math.cos(a), math.sin(a)
    P = [list(anc_w)]
    out = []
    for k in range(6):
        phi = phis[k]
        y = P[-1][1]
        chao = piso + LARG[k] / 2 + .52
        if y + COMP[k] * math.sin(math.radians(phi)) < chao:
            seno = max(-1.0, min(1.0, (chao - y) / COMP[k]))
            novo = math.degrees(math.asin(seno))
            phi = novo if -112 <= phi <= 90 else 180 - novo
        d = direcao(phi, psis[k])
        w = (ca * d[0] + sa * d[2], d[1], -sa * d[0] + ca * d[2])
        P.append([p + COMP[k] * c for p, c in zip(P[-1], w)])
        out.append(phi)
    return P, out


APOIO_K = 4  # o nó que toca o chão (fim do 4º segmento)
GRUPO = (0, 1, 1, 0, 0, 1)  # trípodes: r1 r4 r5 / r2 r3 r6
# dobra: meia dobra da coxa e da canela; ponta: elevação dos dois últimos segmentos; alt: quanto a ponta sai do chão
MARCHA = {
    "anda": {"dobra": (24, -16), "ponta": (6, 100), "alt": 5.0},
    "corre": {"dobra": (30, -14), "ponta": (8, 86), "alt": 8.0},
}


def par_dobrado(a, b, dobra):
    """dois segmentos com uma dobra fixa entre eles, como um osso só: (comprimento, desvio do primeiro)."""
    x = a + b * math.cos(math.radians(2 * dobra))
    y = -b * math.sin(math.radians(2 * dobra))
    return math.hypot(x, y), -math.degrees(math.atan2(y, x))


def pisa(nome, anc_w, az, v, alvo):
    """põe o nó de apoio exatamente no alvo (x, y, z): devolve os parâmetros da raiz."""
    g = MARCHA[nome]
    d_coxa, d_canela = g["dobra"]
    coxa, e1 = par_dobrado(COMP[0], COMP[1], d_coxa)
    canela, e2 = par_dobrado(COMP[2], COMP[3], d_canela)
    dx, dz = alvo[0] - anc_w[0], alvo[2] - anc_w[2]
    r, h = math.hypot(dx, dz), alvo[1] - anc_w[1]
    d = max(abs(coxa - canela) + .1, min(coxa + canela - .05, math.hypot(r, h)))
    rumo = math.atan2(h, r)
    abre = math.acos(max(-1, min(1, (coxa * coxa + d * d - canela * canela) / (2 * coxa * d))))
    a = rumo + abre  # joelho para cima e para fora
    jr, jh = coxa * math.cos(a), coxa * math.sin(a)
    b = math.atan2(d * math.sin(rumo) - jh, d * math.cos(rumo) - jr)
    a, b = math.degrees(a), math.degrees(b)
    phis = [a + e1, a + e1 - 2 * d_coxa, b + e2, b + e2 - 2 * d_canela, g["ponta"][0] + v[5], g["ponta"][1] + v[6]]
    da = math.degrees(math.atan2(dx, dz)) - (180 - az)
    return [(da + 180) % 360 - 180] + phis + [0, 0, 0, 0] + list(v[11:13])


def alvo_marcha(nome, i, u):
    """onde o nó de apoio da raiz i está no mundo, no instante u (0..1) do ciclo."""
    _, az, anc, _, _ = RAIZES[i]
    curso, apoio = PASSADA[nome]
    g = MARCHA[nome]
    z, y, _ = K.gait(u + GRUPO[i] * .5, curso, g["alt"], apoio)
    # pés espalhados em leque, para os apoios não se cruzarem
    lado = 1 if anc[0] > 0 else -1
    frente = (-1, -1, 0, 0, 1, 1)[i]
    x = lado * ((11.5, 12.5)[frente == 0] if nome == "anda" else (13.0, 14.5)[frente == 0])
    zc = frente * (10.5 if nome == "anda" else 12.0)
    return (x, LARG[APOIO_K - 1] / 2 + .55 + y, zc + z)


def q_marcha(nome, t):
    u = t / DURA[nome]
    k = TAU * u
    corre = nome == "corre"
    b = math.sin(2 * k + .5)
    q = dict(ZERO)
    if corre:
        q.update(ty=-3.6 + 1.3 * b, rx=-9 - 2.5 * math.sin(2 * k - .4), rz=3.5 * math.sin(k + .4), ry=3 * math.sin(k),
                 tr=[-7 - 2 * b, 0, -2 * math.sin(k - .2)], hd=[4 + 3 * math.sin(2 * k - 1), 0, -3 * math.sin(k - .6)],
                 md=mao(1, 8.9, 36.6, -4.4), me=mao(-1, 8.9, 36.6, -4.4))
    else:
        q.update(ty=-1.0 + .95 * b, rz=4.2 * math.sin(k + .5), rx=-2.5 - 1.6 * math.sin(2 * k - .3), ry=2.5 * math.sin(k),
                 tx=1.1 * math.sin(k + .5), tr=[1.2 * math.sin(2 * k - .9), 0, -2.4 * math.sin(k - .1)],
                 hd=[-5 + 2.5 * math.sin(2 * k - 1.4), 0, -2.6 * math.sin(k - .6)])
    for i in range(6):
        fase = k + GRUPO[i] * math.pi
        v = raiz_q([0] * 6, [p * .5 for p in RAIZES[i][4]])
        for s in (5, 6):  # a ponta vem atrasada
            v[s] = (14 if corre else 10) * math.sin(fase - .9 - .5 * (s - 4))
        q[f"r{i}"] = v
    q["marcha"] = (nome, u)
    return q


def q_anda(t):
    return q_marcha("anda", t)


def q_corre(t):
    return q_marcha("corre", t)


# ---------------------------------------------------------------- clipes de uma vez
DORME = dict(ty=-17.4, hd=[-26, 0, 8], tr=[-9, 0, 2], md=mao(1, 8.9, 35.8, -3.6), me=mao(-1, 8.9, 35.8, -3.6),
             fogo=.55, **todas((-20, -10, 6, 60, 130, 215)))


def q_acorda(t):
    mexe = dict(DORME, fogo=.9, hd=[-22, 0, 6], **todas((10, -30, -4, 30, 60, 150), da=14))
    ergue = dict(ty=-9.0, rx=7, rz=-7, hd=[-20, 6, 8], tr=[-6, 0, 4], **todas((12, -50, -82, -20, 25, 120)))
    alto = dict(ty=3.0, rx=-5, rz=4, hd=[10, -4, -2], tr=[6, 0, -2], fogo=1.35, **todas((-18, -80, -76, -6, 70, 180), mant=.4))
    assenta = dict(ty=-1.2, rz=-1, hd=[-7, 0, 0])
    q = tk([(0, DORME), (.35, DORME), (.8, mexe, "io"), (1.35, ergue, "io"), (1.85, alto, "out"), (2.2, assenta, "io"),
            (2.6, {}, "io")], t)
    if .5 < t < 1.5:
        q["rz"] += 2.2 * math.sin(t * 30) * (1.5 - t)
    return q


def q_golpe1(t):
    """a raiz da frente direita sobe atrás, chicoteia e cai estendida à frente em 0,6 s."""
    junta = dict(ry=-7, rz=-3, hd=[-6, 8, 0], **com_raizes({0: ((-20, -20, 30, 80, 140, 200), (0, 10, 0, -8, 0, 8), -14)}))
    arma = dict(ry=-13, rz=5, rx=6, ty=1.5, hd=[-2, 14, -3], tr=[5, -6, 0],
                **com_raizes({0: ((26, 58, 86, 108, 150, 218), (0, 6, -6, -6, 6, 0), -28)}))
    topo = dict(arma, **com_raizes({0: ((38, 72, 102, 130, 180, 248), (0, 6, -6, -6, 6, 0), -34)}))
    bate = dict(ry=9, rz=-4, rx=-8, ty=-3.0, tz=-2.0, hd=[-14, -8, 2], tr=[-7, 6, 0],
                **com_raizes({0: ((-24, -62, -50, -8, 0, 10), (0, 0, 0, 0, 0, 0), 66)}))
    fica = dict(bate, ty=-2.4, **com_raizes({0: ((-28, -60, -44, -4, 10, 48), (0, 4, 0, -4, 0, 6), 68)}))
    return tk([(0, {}), (.16, junta, "io"), (.38, arma, "out"), (.46, topo, "io"), (14 / 24, bate, "in"), (15 / 24, bate),
               (.74, fica, "out"), (1.0, {}, "io")], t)


def q_golpe2(t):
    """o trono empina e desaba de frente em 0,9 s."""
    agacha = dict(ty=-4.0, rx=-4, hd=[-10, 0, 0], **todas((-14, -92, -72, -8, 50, 150), mant=.3))
    empina = dict(ty=7.0, tz=3.0, rx=21, hd=[-16, 0, 0], tr=[-9, 0, 0], md=mao(1, 9.2, 37.0, -4.0),
                  me=mao(-1, 9.2, 37.0, -4.0), **todas((-34, -84, -84, -40, 20, 130), mant=.2))
    empina.update(com_raizes({0: ((20, 40, 30, 60, 120, 200), (0, 12, 0, -10, 0, 10), 0),
                              1: ((24, 46, 34, 66, 126, 204), (0, -12, 0, 10, 0, -10), 0)}))
    topo = dict(empina, rx=24, ty=8.0)
    bate = dict(ty=-14.6, tz=-3.0, rx=-12, hd=[12, 0, 0], tr=[9, 0, 0], md=mao(1, 9.4, 35.6, -5.6),
                me=mao(-1, 9.4, 35.6, -5.6), fogo=.6, **todas((20, -40, -50, -4, 6, 70), mant=0))
    bate.update(com_raizes({0: ((6, -30, -40, -4, 4, 40), (0, 10, 0, -10, 0, 10), 44),
                            1: ((6, -30, -40, -4, 4, 40), (0, -10, 0, 10, 0, -10), -10)}))
    fica = dict(bate, ty=-13.4, rx=-10, fogo=1.3)
    return tk([(0, {}), (.20, agacha, "io"), (.56, empina, "out"), (.68, topo, "io"), (21 / 24, bate, "in"), (22 / 24, bate),
               (1.06, fica, "out"), (1.4, {}, "io")], t)


APONTA = dict(md=mao(1, 6.6, 46.0, -13.4), mrd=[3, 4, 0], dd=1.0, hd=[-4, 8, 0], tr=[-9, 12, 0], ry=-4, rx=-3)


def q_aponta(t):
    sobe = dict(md=mao(1, 8.6, 41.0, -6.0), mrd=[12, 0, 0], hd=[-8, 2, 0])
    q = tk([(0, {}), (.18, sobe, "io"), (.5, APONTA, "out"), (.62, dict(APONTA, md=mao(1, 6.6, 45.6, -13.1)), "io"),
            (1.2, APONTA, "io")], t)
    return q


def q_solta(t):
    puxa = dict(md=mao(1, 8.4, 43.0, -2.0), me=mao(-1, 8.6, 38.0, -5.2), mrd=[34, 0, 0], tr=[6, -10, 0],
                hd=[-2, -6, 0], rx=3, ry=4)
    joga = dict(md=mao(1, 5.0, 44.0, -14.0), mrd=[-14, 6, 0], dd=.0, tr=[-10, 12, 0], hd=[-8, 4, 0], rx=-7, ry=-5,
                tz=-2.0, fogo=1.35, **com_raizes({0: ((-22, -70, -50, 0, 40, 110), (0, 10, 0, -8, 0, 6), 40),
                                                  1: ((-32, -80, -40, 0, 30, 110), (0, -10, 0, 8, 0, -6), -8)}))
    fica = dict(joga, md=mao(1, 5.4, 43.2, -13.4), rx=-5, tz=-1.4)
    return tk([(0, {}), (.14, puxa, "out"), (7 / 24, joga, "in"), (8 / 24, joga), (.44, fica, "out"), (.7, {}, "io")], t)


def q_area(t):
    """ergue as duas mãos, o trono sobe com elas, e desce tudo de uma vez em 1,2 s."""
    junta = dict(ty=-3.0, hd=[-14, 0, 0], md=mao(1, 5.0, 40.0, -9.0), me=mao(-1, 5.0, 40.0, -9.0), mrd=[-20, 0, 0],
                 mre=[-20, 0, 0])
    alto = dict(ty=7.0, rx=8, hd=[14, 0, 0], tr=[9, 0, 0], md=mao(1, 11.5, 51.0, -3.0), me=mao(-1, 11.5, 51.0, -3.0),
                mrd=[84, 0, -16], mre=[84, 0, 16], fogo=1.45, boca=1.0, **todas((-8, -60, -40, 30, 80, 170)))
    topo = dict(alto, ty=8.0, rx=10)
    bate = dict(ty=-11.0, rx=-7, hd=[-12, 0, 0], tr=[-12, 0, 0], md=mao(1, 11.8, 32.5, -9.0),
                me=mao(-1, 11.8, 32.5, -9.0), mrd=[-8, 0, -10], mre=[-8, 0, 10], fogo=1.6, boca=0.0,
                **todas((14, -36, -42, -2, 8, 80)))
    fica = dict(bate, ty=-10.0, rx=-5, fogo=1.1)
    q = tk([(0, {}), (.36, junta, "io"), (.86, alto, "out"), (1.04, topo, "io"), (28 / 24, bate, "in"), (29 / 24, bate),
            (1.42, fica, "out"), (1.8, {}, "io")], t)
    if .6 < t < 1.05:
        q["rz"] += 1.4 * math.sin(t * 50)
    return q


def q_canaliza(t):
    k = TAU * t / DURA["canaliza"]
    s = math.sin(k)
    t3 = math.sin(5 * k)
    q = dict(ZERO, ty=1.6 + .8 * s, rx=2.5 + .4 * t3, rz=.8 * math.sin(k + 1),
             tr=[3 + 1.2 * s, 0, 0], hd=[2 + 2 * math.sin(k - .8), 0, 1.5 * s],
             md=mao(1, 10.4, 41.2 + .7 * s, -8.0), me=mao(-1, 10.4, 41.2 - .7 * s, -8.0), mrd=[30, 0, -28],
             mre=[30, 0, 28], fogo=1.25)
    for i in range(6):
        q[f"r{i}"] = list(BASE[f"r{i}"])
    return onda(q, k, 1.5, 2)


def q_canta(t):
    k = TAU * t / DURA["canta"]
    s = math.sin(k)
    q = dict(ZERO, ty=1.2 * math.sin(2 * k), rx=3.5 + 1.2 * math.sin(2 * k - .8), rz=3.2 * s,
             tr=[7 + 1.5 * math.sin(2 * k), 0, 2 * math.sin(k - .5)], hd=[22 + 3 * math.sin(2 * k - .6), 0, 5 * math.sin(k - .9)],
             md=mao(1, 12.4, 43.5 + 1.2 * s, -4.0), me=mao(-1, 12.4, 43.5 - 1.2 * s, -4.0), mrd=[46, 0, -44],
             mre=[46, 0, 44], boca=1.0, fogo=1.15 + .3 * math.sin(2 * k))
    for i in range(6):
        q[f"r{i}"] = list(BASE[f"r{i}"])
    return onda(q, k, 1.3)


def q_mergulha(t):
    """as raízes furam o chão em 0,6 s e brotam de volta em 1,2 s; o trono fica no ar."""
    junta = dict(ty=2.5, rx=4, hd=[-12, 0, 0], **todas((-4, -58, -74, -10, 70, 180), mant=.3))
    fura = dict(ty=-1.0, rx=-3, hd=[-18, 0, 0], tr=[-6, 0, 0], piso=-30.0, md=mao(1, 8.9, 36.0, -5.4),
                me=mao(-1, 8.9, 36.0, -5.4), **todas((-24, -78, -116, -104, -70, -54)))
    fundo = dict(fura, ty=-1.6, **todas((-34, -86, -120, -100, -62, -36)))
    sai = dict(ty=2.4, rx=5, hd=[8, 0, 0], piso=0.0, **todas((10, -74, -82, 10, 90, 190)))
    q = tk([(0, {}), (.30, junta, "io"), (14 / 24, fura, "in"), (.90, fundo, "io"), (28 / 24, sai, "out"), (29 / 24, sai),
            (1.6, {}, "io")], t)
    return q


def q_cansado(t):
    k = TAU * t / DURA["cansado"]
    s, c = math.sin(k), math.sin(2 * k)
    q = dict(ZERO, ty=-12.2 + .45 * c, rz=-19 + .9 * s, rx=-4 + .6 * c, tx=1.0, tr=[-10 - 2.4 * c, 0, -5],
             hd=[-30 + 2 * math.sin(2 * k - .9), 6, -16 + 1.5 * s], md=mao(1, 11.4, 33.4 + .2 * c, -4.0),
             me=mao(-1, 6.0, 37.0 + .3 * c, -8.0), mrd=[-26, 0, -20], mre=[0, 0, 0], fogo=.6)
    for i, (_, _, _, _, psis) in enumerate(RAIZES):
        q[f"r{i}"] = raiz_q((-4, -30, -30, -2, 14, 100), [1.3 * p for p in psis])
    return onda(q, k, .45)


def q_muda(t):
    fecha = dict(ty=-7.0, hd=[-28, 0, 0], tr=[-14, 0, 0], md=mao(1, 3.4, 41.0, -8.0), me=mao(-1, 3.4, 41.0, -8.0),
                 fogo=.45, **todas((-20, -96, -70, 30, 110, 230)))
    abre = dict(ty=4.0, rx=7, hd=[26, 0, 0], tr=[12, 0, 0], md=mao(1, 13.0, 45.0, -2.0), me=mao(-1, 13.0, 45.0, -2.0),
                mrd=[40, 0, -60], mre=[40, 0, 60], boca=1.0, fogo=1.7, **todas((-36, -94, -74, -12, 46, 140), mant=.15))
    segura = dict(abre, ty=4.4)
    cai = dict(ty=-3.0, rx=-4, hd=[-10, 0, 0], **todas((-30, -88, -66, -4, 50, 160), mant=.6))
    q = tk([(0, {}), (.45, fecha, "io"), (.9, abre, "out"), (1.40, segura, "io"), (1.70, cai, "in"), (2.0, {}, "io")], t)
    if .3 < t < 1.45:
        j = min(1.0, (t - .3) / .25) * min(1.0, (1.45 - t) / .2)
        q["rz"] += 3.2 * j * math.sin(t * 38)
        q["ry"] += 2.6 * j * math.sin(t * 31)
        q["hd"] = [q["hd"][0], 7 * j * math.sin(t * 29), q["hd"][2]]
    return q


def q_morre(t):
    """as raízes murcham e se desfazem, o trono pousa e a última vela apaga."""
    tranco = dict(ty=3.0, rx=9, rz=4, hd=[20, 0, 0], tr=[10, 0, 0], md=mao(1, 10.0, 42.0, -5.0),
                  me=mao(-1, 10.0, 42.0, -5.0), boca=1.0, fogo=1.4, **todas((-16, -82, -58, 6, 60, 150), mant=.3))
    cede = dict(ty=-7.0, rx=-5, rz=-9, hd=[-10, 6, -8], tr=[-6, 0, -3], md=mao(1, 9.4, 36.4, -5.0),
                me=mao(-1, 9.4, 36.4, -5.0), fogo=1.0, **todas((4, -34, -24, -2, 20, 80)))
    pousa = dict(ty=-18.0, rx=0, rz=0, hd=[-28, 4, 6], tr=[-12, 0, 2], md=mao(1, 10.2, 34.6, -5.0),
                 me=mao(-1, 10.2, 34.6, -5.0), mrd=[-14, 0, 0], mre=[-14, 0, 0], fogo=.8,
                 **todas((-2, -6, -2, 0, 6, 30)))
    fim = dict(pousa, hd=[-36, 6, 10], tr=[-15, 0, 3], fogo=.0, some=1.0)
    q = tk([(0, {}), (.45, tranco, "out"), (1.25, cede, "io"), (2.05, pousa, "in"), (2.25, dict(pousa, ty=-17.2), "out"),
            (2.45, pousa, "in"), (3.5, fim, "io")], t)
    q["some"] = max(0.0, min(1.0, (t - 1.7) / 1.5))
    q["fogo"] = q["fogo"] if t < 2.3 else max(0.0, .8 * (1 - (t - 2.3) / .5))
    q["f1"] = 1.0 if t < 2.85 else max(0.0, 1 - (t - 2.85) / .45) * (1 + .25 * math.sin(t * 40))
    if t < 2.3:
        q["f1"] = q["fogo"]
    elif t < 2.85:
        q["f1"] = .8
    return q


FUNCOES = {n: globals()["q_" + n] for n in CLIPES}


# ================================================================ pose
def pose_de(m, q, prev, nome, t):
    pose = {"trono": {"p": [q["tx"], q["ty"], q["tz"]], "r": [q["rx"], q["ry"], q["rz"]]},
            "tronco": {"r": list(q["tr"])}, "cabeca": {"r": list(q["hd"])}}
    for n, s, alvo, mr, dd in (("D", 1, q["md"], q["mrd"], q["dd"]), ("E", -1, q["me"], q["mre"], q["de"])):
        br, ab = f"braco{n}", f"antebraco{n}"
        sh, el = m.bones[br]["pivot"], m.bones[ab]["pivot"]
        ha = [s * PULSO[0], PULSO[1], PULSO[2]]
        # o braço estica um pouco no ombro quando o alvo está longe
        alcance = math.dist(sh, el) + math.dist(el, ha) - .1
        S = list(sh)
        falta = math.dist(S, alvo) - alcance
        if falta > 0:
            S = K.add(S, unit(K.sub(alvo, S)), min(4.2, falta))
        pose[br] = {"p": K.sub(S, sh)}
        Ml, T = K.two_bone(m, pose, prev, br, ab, S, list(alvo), K.rest_pole(sh, el, ha), el, ha, K.rest_pole(sh, el, ha))
        K.set_rot(m, pose, f"mao{n}", mmul(mt(Ml), euler(mr)), prev)
        pose[f"dedo{n}"] = {"p": [0, 0, -3.6 * dd]}
    pose["boca"] = {"p": [0, 0, -.55 * q["boca"]], "s": [1.0, max(.05, q["boca"]), 1.0]}

    # chamas tremem (ciclos inteiros por clipe, para o laço fechar)
    ph = TAU * t / DURA[nome]
    ciclos = max(1, round(2.5 * DURA[nome]))
    for i in range(1, 9):
        f = q["f1"] if (i == 1 and nome == "morre") else q["fogo"]
        a = f * (1 + .2 * math.sin(ciclos * ph + i * 2.1) + .09 * math.sin(2 * ciclos * ph + i))
        larg = min(1.25, f) * (1 - .08 * math.sin(ciclos * ph + i))
        pose[f"chama{i}"] = {"s": [round(max(0.0, larg), 3), round(max(0.0, a), 3), round(max(0.0, larg), 3)]}
        pose[f"fumo{i}"] = {"p": [round(.45 * math.sin(max(1, ciclos // 3) * ph + i * 1.7), 3), 0, 0],
                            "s": [1.0, round(1 + .14 * math.sin(max(1, ciclos // 2) * ph + i), 3), 1.0]}

    k = max(.001, min(1.0, (18 + q["ty"] - 1.0) / 4.8))
    if k < 1:
        pose["miolo"] = {"s": [1.0, round(k, 3), 1.0]}

    # raízes: a âncora acompanha o trono, o resto obedece ao chão
    w = m.world(pose)
    Mt, tt = w["trono"]
    for i, (rn, az, anc, _, _) in enumerate(RAIZES):
        anc_w = [a + b for a, b in zip(mv(Mt, anc), tt)]
        piso = q["piso"]
        if anc_w[1] < piso + LARG[0] / 2 + .52:
            anc_w[1] = piso + LARG[0] / 2 + .52
        v = q[f"r{i}"]
        if "marcha" in q:
            v = pisa(q["marcha"][0], anc_w, az, v, alvo_marcha(q["marcha"][0], i, q["marcha"][1]))
        P, phis = pontos(anc_w, az, v, piso)
        base = f"{rn}_b"
        pose[base] = {"p": K.sub(anc_w, m.bones[base]["pivot"]), "r": [0, v[0], 0]}
        rots = locais(phis, v[7:13])
        for k, R in enumerate(rots):
            b = f"{rn}_{k}"
            K.set_rot(m, pose, b, R, prev)
            if q["some"] > 0:  # desfaz da ponta para a base
                sobra = max(0.0, min(1.0, (6 - k) - q["some"] * 7 + 1))
                if sobra < 1:
                    pose[b]["s"] = [round(max(.001, sobra), 3)] * 3
        if q["some"] > .9:
            pose[base]["s"] = [round(max(.001, (1 - q["some"]) * 10), 3)] * 3

    # raízes que sobem (fase 3): balanço leve, com atraso
    voltas = 1 if nome in LACOS else max(1, round(DURA[nome]))
    forte = 1.0 + (math.sin(math.pi * t / DURA[nome]) if nome in ("golpe2", "area", "muda") else 0.0)
    for i, (rn, _, _) in enumerate(SOBEM):
        for k in range(1, 7):
            a = (0, 1.0, 1.8, 2.6, 3.6, 4.8, 6.5)[k] * (2.0 if nome == "corre" else forte)
            pose[f"{rn}_{k}"] = {"r": [a * math.sin(voltas * ph + i * 1.7 - k * .8), 0,
                                       .7 * a * math.sin(voltas * ph + i * 2.9 - k * .6)]}
        if q["some"] > 0:
            pose[f"{rn}_b"] = {"s": [round(max(.001, 1 - q["some"] * 1.25), 3)] * 3}
    return pose


def baixo(m, pose, pick):
    """ponto mais baixo, com a escala herdada."""
    out = {}

    def get(n):
        if n not in out:
            b = m.bones[n]
            M, t = get(b["parent"]) if b["parent"] else (D.I3, [0, 0, 0])
            a = pose.get(n, {})
            R = euler([r + s for r, s in zip(b["rest"], a.get("r", (0, 0, 0)))])
            sc = a.get("s", (1, 1, 1))
            R = [[R[i][j] * sc[j] for j in range(3)] for i in range(3)]
            piv = b["pivot"]
            local = [piv[i] + a.get("p", (0, 0, 0))[i] - mv(R, piv)[i] for i in range(3)]
            out[n] = (mmul(M, R), [x + y for x, y in zip(mv(M, local), t)])
        return out[n]
    low, quem = 1e9, ""
    for c in m.cubes:
        if pick(c):
            M, t = get(c["bone"])
            y = min(sum(M[1][k] * p[k] for k in range(3)) for p in m.corners(c)) + t[1]
            if y < low:
                low, quem = y, c["name"]
    return low, quem


def assar(m, nome, prev0):
    frames, prev = [], dict(prev0)
    for t in K.times(DURA[nome]):
        q = FUNCOES[nome](t)
        pose = pose_de(m, q, prev, nome, t)
        frames.append((t, pose, q))
        prev = pose
    if nome in LACOS:
        frames[-1] = (DURA[nome], frames[0][1], frames[0][2])
    elif nome not in ("aponta", "morre"):  # o último quadro é o primeiro do idle
        frames[-1] = (DURA[nome], m.clips["idle"][2][0][1], frames[-1][2])
    m.clips[nome] = (DURA[nome], "loop" if nome in LACOS else "hold", frames)


def montado():
    m = modelo()
    assar(m, "idle", {})
    zero = m.clips["idle"][2][0][1]
    for nome in CLIPES[1:]:
        assar(m, nome, zero)
    return m


def velocidade(nome):
    """(blocos/s naturais, fator do anim_time_update), a partir do curso da ponta no apoio."""
    curso, apoio = PASSADA[nome]
    ciclo = curso / apoio / 16
    return round(ciclo / DURA[nome], 2), round(DURA[nome] / (ciclo * 4), 3)


def pinta_f3(m):
    """atlas da fase 3 no mesmo mapa de UV: a cera esfria e fica cinzenta."""
    rects, _ = D.pack(m)
    img = Image.open(K.HERE / "textures" / f"{STEM}.png").convert("RGBA")
    troca = {a + (255,): b + (255,) for a, b in zip(CERA, CERA_F3)}
    for i, c in enumerate(m.cubes):
        if not c["name"].startswith(("vela", "cera", "escorre", "toco")):
            continue
        for f in FACES:
            x, y, w, h = rects[(i, f)]
            for v in range(y, y + h):
                for u in range(x, x + w):
                    img.putpixel((u, v), troca.get(img.getpixel((u, v)), img.getpixel((u, v))))
    img.save(K.HERE / "textures" / f"{STEM}_f3.png")


# no entity_emissive_alpha o quanto um pixel brilha é 1 - alpha: 255 não brilha nada
ALPHA_ACESO = 12
LUZ_POR_VELA = 11 # alpha que cada vela acesa tira do rosto, da gola e da borda do nicho
LUZ_EM = ("cranio_1", "cranio_2", "nariz_1", "nariz_2", "gola", "moldura")


def pinta_luz(m):
    """atlas do passe emissivo: chamas e olhos (reitor_glow) e, por cima, a luz quente das velas (_v1 a _v8)."""
    rects, _ = D.pack(m)
    pasta = K.HERE / "textures"
    base = Image.open(pasta / f"{STEM}.png").convert("RGBA")
    aceso = Image.open(pasta / f"{STEM}_glow.png").convert("RGBA")
    aceso.putalpha(aceso.getchannel("A").point(lambda a: ALPHA_ACESO if a else 0))
    aceso.save(pasta / f"{STEM}_glow.png")
    for velas in range(1, 9):
        img = aceso.copy()
        for i, c in enumerate(m.cubes):
            if not c["name"].startswith(LUZ_EM):
                continue
            for f in FACES:
                if f in ("down", "south"):
                    continue
                x, y, w, h = rects[(i, f)]
                for v in range(y, y + h):
                    for u in range(x, x + w):
                        r, g, b, a = base.getpixel((u, v))
                        if a and not img.getpixel((u, v))[3]:
                            img.putpixel((u, v), (min(255, round(r * 1.06)), g, round(b * .9), 255 - LUZ_POR_VELA * velas))
        img.save(pasta / f"{STEM}_glow_v{velas}.png")
    return aceso


def gravar(m):
    K.write(m, CLIPES)
    pinta_f3(m)
    aceso = pinta_luz(m)
    bb = K.HERE / f"{STEM}.bbmodel"
    doc = json.loads(bb.read_text())
    doc["visible_box"] = [8, 6, 1.5]
    doc["textures"][1]["source"] = D.data_url(aceso)
    for anim in doc["animations"]:
        for a in anim["animators"].values():
            kfs = sorted((k for k in a["keyframes"] if k["channel"] == "rotation"), key=lambda k: k["time"])
            for k0, k1 in zip(kfs, kfs[1:]):
                if max(abs(float(k0["data_points"][0][e]) - float(k1["data_points"][0][e])) for e in "xyz") > 180:
                    k0["interpolation"] = "step"  # mesma pose escrita uma volta adiante: nunca interpolar
    bb.write_text(json.dumps(doc, indent=1))
    p = K.HERE / f"{STEM}.json"
    man = json.loads(p.read_text())
    man["generator"] = "gen_reitor"
    man["anim_time_update"] = {n: f"query.modified_distance_moved * {velocidade(n)[1]}" for n in PASSADA}
    p.write_text(json.dumps(man, indent=2) + "\n")


def main():
    m = montado()
    gravar(m)
    for n in PASSADA:
        print(n, velocidade(n)[0], "blocos/s, fator", velocidade(n)[1])


if __name__ == "__main__":
    main()
