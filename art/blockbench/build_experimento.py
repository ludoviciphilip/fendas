#!/usr/bin/env python3
"""O Experimento (fendas:experimento): tanque de cobre oxidado sobre duas pernas tortas, vidro quebrado na frente,
a figura pálida presa dentro e cinco mangueiras arrastando atrás. 46 px de altura, pés em y = 0, frente em -Z.

fendas:estado    -> ordem de CLIPES (0 idle ... 13 para). Cada clipe é a pose inteira.
fendas:elemento  -> 0 vazio, 1 fogo, 2 gelo, 3 raio, 4 misturado: textura e partes (addon/scripts/experimento_rp.py).
fendas:racha     -> 0 a 2: trincas (ossos racha1*, racha2*).

Ossos com prefixo: vidro* (translúcido, desenhado depois), fogo*/gelo*/raio* (partes do elemento), jorro* (só no
estado 5), racha1*/racha2*.
Rodar: (ulimit -S -v 3000000; /usr/bin/python3 art/blockbench/build_experimento.py)
"""
import json
import math
import sys

from PIL import Image

sys.dont_write_bytecode = True
import bandidos_kit as K
import build_dis_desbotados as D
from build_dis_desbotados import FACES, hexc, mmul, mt, mv, to_euler, unit

K.SIZE = D.SIZE = 256


def face_px(c, f):
    """faces que o pintor deixa vazias (bordas de planos recortados) não gastam atlas."""
    if c["name"].startswith(("vidro_", "chama", "faisca", "pingo", "racha")) and f not in ("north", "south"):
        return 1, 1
    if c["name"].startswith(("racha", "fundo", "chapa")) and f in ("east", "west", "up", "down"):
        return 1, 1
    if c["name"].startswith("racha") and f == "south":
        return 1, 1
    if c["name"].startswith("fundo") and f == "north":
        return 1, 1
    nome = c["name"]
    if nome.startswith(("tampo", "topo", "base", "chao_tanque")) and f in ("north", "south"):
        return 1, 1  # pontas das réguas, escondidas pelos aros
    if nome.startswith(("chao_tanque", "tampo", "jorro", "base", "bacia", "fundo")):
        c = dict(c, ppu=1)
    elif nome.startswith(("chapa", "aro_", "cinta_alta", "cano", "cristal", "topo", "veste", "montante", "neve")):
        c = dict(c, ppu=min(c.get("ppu", 2), 1.5))
    if nome.startswith("rosto_") and f != "north":
        return 1, 1
    if nome == "cranio" and f != "north":
        c = dict(c, ppu=1.5)
    elif nome.startswith(("chama", "pingo", "luva", "bico", "geada", "colar", "alca")):
        c = dict(c, ppu=1.5)
    return K.face_px(c, f)


D.face_px = face_px
FPS = K.FPS
STEM = "experimento"
TAU = math.tau

CLIPES = ("idle", "anda", "desperta", "golpe1", "golpe2", "jorra", "solta", "area", "salto", "bebe", "cansado",
          "luta", "corre", "para")
DURA = {"idle": 4.0, "anda": 1.6, "desperta": 2.4, "golpe1": 1.0, "golpe2": 1.3, "jorra": 1.5, "solta": .7,
        "area": 1.7, "salto": 1.4, "bebe": 2.0, "cansado": 3.0, "luta": 1.2, "corre": .8, "para": 3.0}
LACOS = ("idle", "anda", "jorra", "bebe", "cansado", "corre")
IMPACTOS = {"golpe1": .6, "golpe2": .85, "solta": .3, "area": 1.2, "salto": 1.1}
PASSADA = {"anda": (11.0, .66), "corre": (15.0, .46)}  # (curso do pé no apoio em px, fração do ciclo no chão)

# ================================================================ paleta
COBRE = [hexc(h) for h in ("3c2722", "64402f", "87553f", "b07a5a")]
AZINHAVRE = [hexc(h) for h in ("3c5348", "4d6f60", "6c9079")]
FERRO = [hexc(h) for h in ("3b3634", "5a534e", "787069", "968d83")]
OLIVA = [hexc(h) for h in ("23261c", "363a2a", "4a4f39", "60664a")]
CONTORNO = hexc("2a1815")
PELE = [hexc(h) for h in ("6d8380", "93a9a3", "b4c6bd", "d2ded4")]
# interior por elemento: (fundo escuro, médio, claro, aceso)
LIQ = {0: [hexc(h) for h in ("101c19", "1a2b25", "263d33", "36523f")],
       1: [hexc(h) for h in ("7a2206", "c4480a", "f07d14", "ffc247")],
       2: [hexc(h) for h in ("163c5e", "2a6a96", "55a3c8", "b5e8f6")],
       3: [hexc(h) for h in ("4d4a2a", "8d8648", "d6cd7c", "fff8bd")]}
VIDRO = {0: ("55736c", "b8d4cb"), 1: ("e08a3c", "ffe0a8"), 2: ("8cc6e6", "eefbff"), 3: ("c9c787", "fffbd2")}
E = 0  # elemento em pintura (0..3) ou 4 + fase (misturado)


def elem(x, y):
    """elemento de um ponto: no misturado, faixas inclinadas que mudam de fase."""
    if E < 4:
        return E
    k = int((y + .9 * x + (E - 4) * 3.1 + .8 * math.sin(x * .7 + E)) // 4.6)
    return (1, 2, 3)[(k + E) % 3]


def blot(x, y, seed):
    """manchas largas e pintadas (azinhavre): 0 cobre, 1 borda, 2 miolo."""
    x, y = x // 2 * 2, y // 2 * 2  # o 'pixel' grande do desenho
    v = (math.sin(x * .27 + seed * 1.7) + math.sin(y * .19 + seed * 2.9) + math.sin((x + y) * .15 + seed * .8)
         + .6 * math.sin((x - y) * .41 + seed))
    return 2 if v > 1.55 else 1 if v > .95 else 0


# ================================================================ pintores
def cobre(seed=0, rebite=0, listra=True, velho=1.0):
    """chapa de cobre em 4 tons: contorno escuro, luz no alto, manchas de azinhavre e rebites."""
    def p(f, u, v, W, H):
        if f == "down":
            return COBRE[0]
        if f == "up":
            return AZINHAVRE[1] if blot(u, v, seed) == 2 else COBRE[3] if min(u, v, W - 1 - u, H - 1 - v) > 0 else COBRE[2]
        if W > 3 and H > 3 and (u == 0 or u == W - 1 or v == H - 1):
            return COBRE[0]
        t = 2
        if v <= 1 and H > 3:
            t = 3
        elif v >= H - 3 and H > 5:
            t = 1
        elif listra and W > 6 and (u + seed) % 9 in (5, 6):
            t = 1
        col = COBRE[t]
        b = blot(u, v, seed + FACES.index(f)) if velho else 0
        if b:
            col = AZINHAVRE[min(2, (1 if t >= 2 else 0) + b - 1)]
        if rebite and W > 3 and H > 2:
            if H >= W:
                if u in (1, W - 2) and v % rebite == 2:
                    col = COBRE[3]
                elif u in (1, W - 2) and v % rebite == 3:
                    col = CONTORNO
            else:
                if v == H // 2 - 1 and u % rebite == 2:
                    col = COBRE[3]
                elif v == H // 2 and u % rebite == 2:
                    col = CONTORNO
        return col
    return p


def ferro(seed=0, rebite=5):
    def p(f, u, v, W, H):
        if f == "north" and W > 7 and u in (W // 2, W // 2 + 1) and 0 < v < H - 1:
            return FERRO[3] if u == W // 2 else CONTORNO
        if f == "down":
            return FERRO[0]
        if f == "up":
            return FERRO[3]
        if H > 2 and v == H - 1:
            return FERRO[0]
        col = FERRO[2 if v == 0 else 1]
        if rebite and H > 2 and u % rebite == 2:
            if v == 1:
                return FERRO[3]
            if v == 2:
                return CONTORNO
        if blot(u, v, seed + 4) == 2:
            col = AZINHAVRE[0]
        return col
    return p


def parede(sc, w, y0, y1, seed, x_int):
    """chapa do tanque: por fora cobre rebitado, por dentro a penumbra do líquido."""
    fora = cobre(seed, 6)

    def p(f, u, v, W, H):
        if f == "south":
            y = y1 - (v + .5) / H * (y1 - y0)
            el = elem(x_int + u * .5, y)
            return LIQ[el][0]
        if f == "north":
            if v == H // 4 and W > 6:
                return COBRE[0]
            if v == H // 4 + 1 and W > 6:
                return COBRE[3]
            if u in (1, W - 2) and v % 4 == 1:
                return COBRE[3]
            if u in (1, W - 2) and v % 4 == 2:
                return CONTORNO
            col = fora(f, u, v, W, H)
            if col == COBRE[2] and (v < 5 or (u + v // 3) % 11 == 3 and v > H // 2):
                return COBRE[3]
            return col
        return COBRE[1]
    return p


def fundo_luz(sc, w, y0, y1):
    """o líquido visto ao fundo (ossos luz*): é o que acende."""
    def p(f, u, v, W, H):
        if f != "south":
            return LIQ[0][0]
        y = y1 - (v + .5) / H * (y1 - y0)
        s = sc + (u + .5) / W * w - w / 2
        el = elem(s, y)
        r = LIQ[el]
        alto = (y - y0) / (y1 - y0)
        onda = math.sin(s * 1.1 + y * .45) + math.sin(s * .5 - y * .8 + 1.7)
        if el == 0:
            t = 0 if alto > .7 else 1 if alto > .28 or onda < .6 else 2
            if .30 < alto < .34:
                t = 2
            return r[t]
        if el == 1:
            t = 3 if alto < .34 + .1 * onda else 2 if alto < .74 + .12 * onda else 1
            return (r[t], True)
        if el == 2:
            t = 3 if alto < .22 + .08 * onda else 2 if alto < .78 else 1
            if onda > 1.4:
                t = 3
            return (r[t], True) if t >= 2 else r[t]
        t = 2 if onda > .5 or alto < .22 else 1 if alto < .85 else 0
        if abs(s + math.sin(y * 1.9) * 1.3 - 3.5 * math.sin(y * .37)) < .45:
            t = 3
        return (r[t], True) if t >= 2 else r[t]
    return p


HOLE_TOP = (38.6, 40.0, 37.2, 39.4, 40.4, 38.0, 36.6, 39.8, 38.8, 40.6, 39.0, 37.6)
HOLE_BOT = (27.4, 26.0, 29.4, 26.8, 25.6, 28.2, 30.2, 26.4, 28.8, 25.8, 27.0, 31.0)


def furo(s, y):
    """buraco do vidro em coordenadas (arco a partir do centro da frente, altura): dentes em escada."""
    if abs(s) > 9.6:
        return False
    i = int((s + 12) // 1.5)
    top, bot = HOLE_TOP[i % len(HOLE_TOP)], HOLE_BOT[(i * 5 + 3) % len(HOLE_BOT)]
    k = max(0.0, abs(s) - 5.6)  # fecha para os lados
    return bot + k * 1.5 < y < top - k * 1.15


def vidro(sc, w, y0, y1):
    """vidro translúcido: corpo quase transparente, reflexos, aresta quebrada clara."""
    def p(f, u, v, W, H):
        if f not in ("north", "south"):
            return None
        uu = u if f == "north" else W - 1 - u
        s = sc + (uu + .5) / W * w - w / 2
        y = y1 - (v + .5) / H * (y1 - y0)
        if furo(s, y):
            return None
        base, borda = (hexc(h) for h in VIDRO[elem(s, y)])
        if any(furo(s + a, y + b) for a, b in ((.5, 0), (-.5, 0), (0, .5), (0, -.5))):
            return borda + (238,)
        if any(furo(s + a, y + b) for a, b in ((1.1, 0), (-1.1, 0), (0, 1.1), (0, -1.1))):
            return tuple((a + b) // 2 for a, b in zip(base, borda)) + (175,)
        d = (uu * 2 + v) % 37
        if d in (8, 9, 10) and (v < H * .35 or v > H * .72):
            return borda + (185,)
        el = elem(s, y)
        a = 128 if el == 0 else 96
        if y < 29.0:
            a += 60
            base = tuple((2 * x + y_) // 3 for x, y_ in zip(base, borda))
        if uu in (0, W - 1):
            a += 40
        if el == 2 and (y > 39.3 - .8 * math.sin(s * 2) or y < 25.6 + .9 * math.sin(s * 2.3)):
            return borda + (215,)
        return base + (a,)
    return p


def liquido(y0, y1):
    """lâmina de líquido na frente, baixa, por trás do vidro."""
    def p(f, u, v, W, H):
        if f not in ("north", "up"):
            return None
        y = y1 - (v + .5) / H * (y1 - y0) if f == "north" else y1
        el = elem(u * .5 - 3, y)
        r = LIQ[el]
        topo = f == "up" or v <= (1 if (u // 3) % 2 else 0)
        cor = r[3] if topo else r[2 if v < H // 2 else 1]
        a = 200 if topo else 110 if el else 120
        return cor + (a,)
    return p


def pele(seed=0, sombra=0):
    def p(f, u, v, W, H):
        if f == "up":
            return PELE[3 - sombra]
        if f == "down":
            return PELE[0]
        t = 2
        if W > 2 and u in (0, W - 1):
            t = 1
        if H > 4 and v >= H - 2:
            t = 1
        return PELE[max(0, t - sombra)]
    return p


# 20 x 22: sobrancelha com a ponta de dentro alta, branco do olho visível, boca aberta caída
_BASE_ROSTO = ["." * 20] * 22


def _rosto(olhar):
    g = [list("2" * 20) for _ in range(22)]

    def px(x, y, c):
        g[y][x] = c
        g[y][19 - x] = c  # espelho
    for y in range(22):
        px(0, y, "1")
    for x in range(10):
        px(x, 0, "3")
        px(x, 1, "3")
        px(x, 21, "1")
    for x, y in ((7, 6), (8, 6), (5, 7), (6, 7), (3, 8), (4, 8), (2, 9)):  # sobrancelhas
        px(x, y, "k")
    for y in range(9, 14):
        for x in range(3, 8):
            px(x, y, "d")  # órbita
    for x, y in ((3, 9), (7, 13), (3, 13)):
        px(x, y, "1")
    if olhar == "baixo":
        for x in range(3, 8):
            px(x, 9, "2")
            px(x, 10, "1")
        for x in range(3, 8):
            px(x, 11, "d")
        for x in range(4, 7):
            px(x, 12, "w")
        for x in (5, 6):
            px(x, 12, "k")
            px(x, 13, "k")
    elif olhar == "para":
        for x in range(4, 8):
            px(x, 10, "w")
            px(x, 11, "w")
            px(x, 12, "w")
        for x, y in ((5, 10), (6, 10), (5, 11), (6, 11)):
            px(x, y, "k")
        g[10][5] = g[10][13] = "W"  # reflexo no mesmo lado dos dois olhos
    else:
        for y in range(9, 14):
            for x in range(3, 8):
                px(x, y, "2")
        for x, y in ((3, 11), (4, 12), (5, 12), (6, 12), (7, 11)):
            px(x, y, "d")
        for x in range(4, 8):
            px(x, 10, "1")
    px(9, 14, "1")
    px(9, 15, "1")
    for x, y in ((8, 17), (9, 17), (7, 18), (8, 18), (9, 18), (7, 19), (9, 19), (8, 19)):
        px(x, y, "k" if olhar != "fech" else "2")
    if olhar == "fech":
        for x, y in ((7, 18), (8, 18), (9, 18)):
            px(x, y, "d")
    return ["".join(r) for r in g]


PAL_ROSTO = {"1": PELE[1], "2": PELE[2], "3": PELE[3], "k": hexc("0e1a1c"), "d": hexc("47605f"),
             "w": hexc("eef7ee"), "W": hexc("ffffff"), "p": hexc("27393a")}


def rosto(olhar, placa=False):
    rows = _rosto(olhar)
    pl = pele()

    def p(f, u, v, W, H):
        if f == "north":
            return (PAL_ROSTO[rows[min(21, v * 22 // H)][min(19, u * 20 // W)]], True)
        if placa:
            return PELE[1]
        return pl(f, u, v, W, H)
    return p


def cano(r, seed=0, quente=True):
    """segmento de mangueira: anéis claros e escuros ao longo do comprimento."""
    def p(f, u, v, W, H):
        if f == "up":
            return r[3]
        if f == "down":
            return r[0]
        t = 2
        if u == 0:
            t = 3
        elif u == W - 1:
            t = 1
        if v % 7 == 6:
            t = 1
        if v % 7 == 0 and v:
            t = 3
        col = r[t]
        if quente and r is COBRE and blot(u, v, seed + 9) == 2 and v % 3 == 0:
            col = AZINHAVRE[1]
        el = elem(u + seed, v * .5 + seed)
        if el == 1 and (u * 3 + v * 5 + seed) % 23 == 0:
            return (LIQ[1][3], True)
        if el == 2 and v % 11 in (0, 1) and (u + seed) % 2 == 0:
            return hexc("cfeaf4")
        return col
    return p


def anel(r):
    def p(f, u, v, W, H):
        if f == "up":
            return r[3]
        if f == "down" or (H > 1 and v == H - 1):
            return r[0]
        if u == 0 or v == 0:
            return r[3]
        return r[2] if u < W - 1 else r[1]
    return p


def boca(f, u, v, W, H):
    if f == "down":
        return hexc("241a17") if 0 < u < W - 1 and 0 < v < H - 1 else COBRE[3]
    return anel(COBRE)(f, u, v, W, H)


def perna(seed=0, gelo=True):
    base = cobre(seed, 0, listra=False, velho=.6)

    def p(f, u, v, W, H):
        col = base(f, u, v, W, H)
        if W > 3 and u == 1 and f != "down":
            col = COBRE[3] if col in COBRE else col
        if gelo and elem(u + seed, v * .5) == 2 and f != "down":
            d = 3 + int(2 * math.sin(u * 1.9 + seed))
            if v < d or (v > H - 3) or blot(u * 2, v * 2, seed) == 2:
                return hexc("dcf2fa") if v < d - 1 else hexc("9fcde0")
        return col
    return p


def chama(seed=0):
    """língua de fogo recortada: base larga, ponta torta."""
    def p(f, u, v, W, H):
        if f not in ("north", "south"):
            return None
        uu = u if f == "north" else W - 1 - u
        alto = 1 - (v + .5) / H
        k = 9.0
        for base, h, gordo in ((.28, .62, .26), (.55, 1.0, .34), (.78, .48, .2)):
            if seed % 2:
                base = 1 - base
            if alto > h:
                continue
            meio = W * (base + math.sin(alto * 6 + seed * 2.1 + base * 9) * .13 * alto / h)
            larg = W * gordo * (1 - (alto / h) ** 1.3) + .4
            k = min(k, abs(uu + .5 - meio) / larg)
        if k > 1:
            return None
        cor = LIQ[1][3] if k < .35 and alto < .6 else LIQ[1][2] if k < .72 else LIQ[1][1]
        return (cor, True)
    return p


def brasa(f, u, v, W, H):
    return (LIQ[1][3 if (u + v) % 2 == 0 else 2], True)


def cristal(seed=0):
    """feixe de três pontas facetadas, recortado num plano."""
    pontas = (((.22, .52, -.20), (.52, 1.0, .02), (.80, .68, .18)), ((.20, .72, -.12), (.46, .55, -.04), (.70, 1.0, .16)),
              ((.28, 1.0, -.10), (.60, .62, .10), (.82, .42, .20)))[seed % 3]

    def p(f, u, v, W, H):
        if f not in ("north", "south"):
            return None
        uu = u if f == "north" else W - 1 - u
        x, alto = (uu + .5) / W, 1 - (v + .5) / H
        for base, h, incl in sorted(pontas, key=lambda q: q[1]):
            if alto > h:
                continue
            meio = base + incl * alto / h
            larg = .19 * min(1.0, 2.6 * (1 - alto / h)) + .025
            d = x - meio
            if abs(d) > larg:
                continue
            if alto > h - .12 or d < -larg + 1.1 / W:
                return (hexc("e8fbff"), True)
            if d > larg - 1.1 / W:
                return LIQ[2][1]
            return (LIQ[2][3], True) if d < 0 else (LIQ[2][2], True)
        return None
    return p


def pingente(seed=0):
    """fileira de estalactites recortadas."""
    comp = (5, 9, 3, 7, 4, 10, 2, 6, 8, 3)

    def p(f, u, v, W, H):
        if f not in ("north", "south"):
            return None
        uu = u if f == "north" else W - 1 - u
        d = comp[(uu // 2 + seed) % len(comp)] * H / 10
        if uu % 2 == 1:
            d *= .6
        if v > d and v > 1:
            return None
        return hexc("eefaff") if v < 2 else hexc("bfe6f4") if uu % 2 == 0 else hexc("7fbcd8")
    return p


def neve(seed=0):
    def p(f, u, v, W, H):
        if f == "up":
            return hexc("e8f5fa") if (u // 3 + v // 3) % 3 else hexc("cbe6f2")
        d = (2, 3, 4, 2, 1, 3, 5, 2)[(u // 2 + seed) % 8]
        if f == "down" or v >= d:
            return None
        return hexc("dff1f8") if v < d - 1 else hexc("9cc8dc")
    return p


def raio(seed=0):
    """zigue-zague aceso num plano recortado, com um galho."""
    def p(f, u, v, W, H):
        if f not in ("north", "south"):
            return None
        uu = u if f == "north" else W - 1 - u
        t = v / max(1, H - 1)

        def caminho(t, k):
            pts = [(0, .5), (.18, .15), (.34, .7), (.52, .3), (.68, .85), (.84, .4), (1.0, .6)]
            for (a, x), (b, y) in zip(pts, pts[1:]):
                if t <= b:
                    z = x + (y - x) * (t - a) / (b - a)
                    return (1 - z if k % 2 else z) * (W - 2) + 1
            return W / 2
        d = abs(uu + .5 - caminho(t, seed))
        g = 9.0
        if .3 < t < .62:
            g = abs(uu + .5 - (caminho(.3, seed) + (t - .3) * W * (1.8 if seed % 2 else -1.8)))
        if d < .7:
            return (hexc("ffffe6"), True)
        if d < 1.35 or g < .7:
            return (hexc("ffe45c"), True)
        return None
    return p


def jorro(seed=0):
    def p(f, u, v, W, H):
        el = elem(u + seed, v * .5 + seed * 4)
        r = LIQ[el]
        k = (u + (v + seed * 3) // 4) % 4
        if f in ("up", "down"):
            return r[2]
        cor = r[3] if k == 0 else r[2] if k < 3 else r[1]
        return (cor, True) if el in (1, 3) else cor
    return p


def trinca(pts, seed=0):
    """linhas de trinca num plano recortado: pts = polilinhas em coordenadas 0..1 (u, v)."""
    def dist(px, py, a, b):
        ax, ay, bx, by = a[0], a[1], b[0], b[1]
        dx, dy = bx - ax, by - ay
        k = max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / (dx * dx + dy * dy or 1)))
        return math.hypot(px - ax - k * dx, py - ay - k * dy)

    def p(f, u, v, W, H):
        if f != "north":
            return None
        px, py = u + .5, v + .5

        def d(ox, oy):
            return min(dist(px - ox, py - oy, (a[0] * W, a[1] * H), (b[0] * W, b[1] * H))
                       for line in pts for a, b in zip(line, line[1:]))
        if d(0, 0) < .5:
            return (hexc("f2fffd"), True) if (u + v + seed) % 5 == 0 else hexc("dcefec")
        if d(1, 1) < .5:
            return hexc("140e0d")
        return None
    return p


# ================================================================ geometria
A = 8.0  # apótema do tanque
LADO = 2 * A * math.tan(math.radians(22.5))
Y0, Y1 = 23.0, 41.4  # vidro / chapas
HIP, KNEE, ANKLE = (4.4, 18.4, .8), (7.6, 11.0, -4.6), (6.8, 2.2, -.8)
# mangueiras: nome -> (espessura, material, pontos de repouso da saída à ponta)
MANG = {
    "mc": (2.0, COBRE, [(0, 31.4, 8.4), (.2, 30.6, 13.0), (.4, 23.0, 16.0), (0, 13.0, 16.8), (-.8, 4.4, 19.6),
                        (-3.0, 1.1, 28.6)]),
    "md": (1.6, COBRE, [(2.8, 29.0, 8.3), (4.0, 27.2, 12.4), (5.2, 19.4, 13.2), (5.4, 9.4, 13.4), (7.0, 2.2, 17.4),
                        (10.0, .9, 25.6)]),
    "me": (1.6, COBRE, [(-2.8, 29.4, 8.3), (-4.4, 27.6, 13.4), (-5.6, 20.0, 14.6), (-5.4, 9.4, 12.4),
                        (-6.4, 2.0, 15.0), (-10.4, .9, 22.6)]),
    "mb": (1.3, COBRE, [(4.2, 24.6, 8.0), (5.8, 22.0, 10.8), (7.4, 13.6, 9.6), (8.0, 5.2, 9.6), (10.0, .8, 13.6),
                        (14.2, .8, 17.4)]),
    "mo": (1.3, OLIVA, [(-1.6, 24.2, 8.2), (-2.4, 21.2, 11.0), (-3.0, 12.6, 9.4), (-3.2, 4.4, 9.8),
                        (-1.8, .8, 15.0), (2.2, .8, 21.4)]),
}


def dist3(a, b):
    return math.dist(a, b)


def seg_rest(p0, p1):
    """rotação de repouso de um segmento que pende em -Y e aponta de p0 para p1."""
    return to_euler(D.rot_between((0, -1, 0), [b - a for a, b in zip(p0, p1)]))


class Exp(K.Rig):
    def B(self, osso, nome, x0, x1, y0, y1, z0, z1, tinta, rot=None, piv=None, ppu=None):
        self.box(osso, nome, (x0, y0, z0), (x1, y1, z1), tinta, rot, piv)
        if ppu:
            self.cubes[-1]["ppu"] = ppu

    def face_oct(self, osso, nome, az, apo, x0, x1, y0, y1, esp, tinta, ppu=None):
        """caixa sobre a face de azimute az do octógono (0 = frente, +90 = viewer à direita)."""
        self.B(osso, nome, x0, x1, y0, y1, -apo, -apo + esp, tinta, (0, az, 0) if az else None,
               (0, 0, 0) if az else None, ppu)

    def disco(self, osso, nome, apo, y0, y1, tinta, ppu=None):
        """tampa octogonal: quatro réguas cruzadas, com um fio de diferença para não brigar."""
        s = 2 * apo * math.tan(math.radians(22.5))
        for k, az in enumerate((0, 90, 45, -45)):
            self.B(osso, f"{nome}{k}", -s / 2, s / 2, y0, y1 - .03 * k, -apo, apo, tinta, (0, az, 0) if az else None,
                   (0, 0, 0) if az else None, ppu)


def modelo():
    m = Exp(STEM)
    m.bone("root", None, (0, 0, 0))
    m.bone("pelve", "root", (0, 18.4, 0))
    m.bone("tanque", "pelve", (0, 19.5, 0), rest=(-3.5, 0, 0))

    # ------------------------------------------------ pernas
    for side, s, n in (("right", 1, "d"), ("left", -1, "e")):
        hp, kn, an = ([p[0] * s, p[1], p[2]] for p in (HIP, KNEE, ANKLE))
        leg, shin, foot = f"perna_{n}", f"canela_{n}", f"pe_{n}"
        m.bone(leg, "root", hp, tip=kn)
        m.bone(shin, leg, kn, tip=an)
        m.bone(foot, shin, an)
        m.limbs[side] = dict(hp=hp, kn=kn, an=an, pl=K.rest_pole(hp, kn, an), leg=leg, shin=shin, foot=foot)
        m.cbox(leg, f"quadril_{n}", hp, (3.5, 2.8, 3.6), ferro(s + 2, 0))
        m.seg(leg, f"coxa_{n}", hp, kn, 3.1, 3.3, perna(3 + s), .5)
        m.cbox(leg, f"joelho_{n}", kn, (3.4, 2.6, 3.4), cobre(7 + s, 3, False))
        m.seg(shin, f"canela_{n}", kn, an, 2.7, 2.9, perna(11 + s), .4)
        m.B(foot, f"sapata_{n}", an[0] - 2.1, an[0] + 2.1, 0, 1.8, an[2] - 4.0, an[2] + 2.1, cobre(13 + s, 3, False))
        m.B(foot, f"tornozelo_{n}", an[0] - 1.7, an[0] + 1.7, 1.6, 3.2, an[2] - 1.7, an[2] + 1.6, ferro(2, 0))
        gs = "gelo_" + n
        m.bone(f"{gs}_canela", shin, kn)
        m.seg(f"{gs}_canela", f"geada_{n}", [kn[i] + (an[i] - kn[i]) * .02 for i in range(3)],
              [kn[i] + (an[i] - kn[i]) * .5 for i in range(3)], 3.3, 3.5, neve(3 + s), 0)

    # ------------------------------------------------ bacia e fundo do tanque
    m.B("pelve", "bacia", -5.6, 5.6, 16.6, 19.4, -3.2, 3.8, cobre(2, 4))
    m.disco("tanque", "base", 7.4, 19.0, 21.0, cobre(5, 5), ppu=1.5)
    for k, az in enumerate((0, 45, 90, 135, 180, -135, -90, -45)):
        s = 2 * 8.7 * math.tan(math.radians(22.5))
        m.face_oct("tanque", f"aro_b{k}", az, 8.7, -s / 2, s / 2, 20.7, 23.3, 1.8, ferro(k))
        m.face_oct("tanque", f"aro_t{k}", az, 8.7, -s / 2, s / 2, 41.0, 42.8, 1.8, ferro(k + 3))
    # ------------------------------------------------ tampa em dois degraus
    m.disco("tanque", "tampo", 8.5, 42.5, 44.3, cobre(8, 0), ppu=1.5)
    m.disco("tanque", "topo", 6.9, 44.2, 46.0, cobre(12, 4), ppu=1.5)

    # ------------------------------------------------ chapas, vidro e fundo aceso
    h = LADO / 2
    for k, az in enumerate((180, 135, -135)):
        m.face_oct("tanque", f"chapa{k}", az, A, -h, h, Y0, Y1, .7, parede(0, LADO, Y0, Y1, 30 + k, k * 7))
    for k, (az, x0, x1) in enumerate(((90, 0.0, h), (-90, -h, 0.0))):
        # metade de trás das laterais em cobre (o lado +x local de az=+90 aponta para trás)
        lo, hi = (-h, -1.6) if az == 90 else (1.6, h)
        m.face_oct("tanque", f"chapa_l{k}", az, A, lo, hi, Y0, Y1, .7, parede(0, h, Y0, Y1, 40 + k, 20 + k * 5))
    for k, az in enumerate((180, 135, -135, 90, -90)):
        lo, hi = (-h + .1, h - .1)
        if az == 90:
            lo, hi = -h, -1.6
        if az == -90:
            lo, hi = 1.6, h
        m.bone(f"luz_{k}", "tanque", (0, Y0, 0))
        m.face_oct(f"luz_{k}", f"fundo{k}", az, A - .72, lo, hi, Y0, Y1 - .3, .1,
                   fundo_luz(az / 45 * LADO, hi - lo, Y0, Y1 - .3))
    for nome, az in (("f", 0), ("d", 45), ("e", -45)):
        m.bone(f"vidro_{nome}", "tanque", (0, Y0, 0))
        m.face_oct(f"vidro_{nome}", f"vidro_{nome}", az, A - .05, -h, h, Y0, Y1, .1, vidro(az / 45 * LADO, LADO, Y0, Y1))
    for nome, az, lo, hi in (("ld", 90, -1.6, h), ("le", -90, -h, 1.6)):
        m.bone(f"vidro_{nome}", "tanque", (0, Y0, 0))
        m.face_oct(f"vidro_{nome}", f"vidro_{nome}", az, A - .05, lo, hi, Y0, Y1, .1,
                   vidro(az / 45 * LADO - (lo + hi) / 2, hi - lo, Y0, Y1))
    m.bone("vidro_liq", "tanque", (0, Y0, 0))
    m.B("vidro_liq", "liquido", -5.4, 5.4, Y0, 26.4, -6.6, -6.5, liquido(Y0, 26.4))
    m.B("tanque", "chao_tanque", -5.6, 5.6, 22.6, 23.3, -5.6, 5.6, lambda f, u, v, W, H: LIQ[elem(u * .5, v * .5)][1])
    # montantes de cobre nos cantos (o octógono lê redondo) e cintas verticais nas costas
    for k, az in enumerate((67.5, 112.5, 157.5, -157.5, -112.5, -67.5)):
        rad = A / math.cos(math.radians(22.5))
        m.B("tanque", f"montante{k}", -.9, .9, Y0, Y1, -rad - .25, -rad + .55, cobre(50 + k, 5, False),
            (0, az, 0), (0, 0, 0))
    # tubuladura das saídas e alças
    m.B("tanque", "colar_saida", -3.8, 3.8, 27.6, 33.4, 7.7, 8.7, cobre(61, 3, False))
    m.B("tanque", "colar_baixo", -4.9, 5.0, 23.4, 25.8, 7.4, 8.4, ferro(7))
    for s, n in ((1, "d"), (-1, "e")):
        x = s * 8.2
        for k, (y0, y1, z0, z1) in enumerate(((27.0, 33.4, 1.6, 2.8), (32.4, 33.6, .2, 2.8), (26.8, 28.0, .2, 2.8))):
            m.B("tanque", f"alca_{n}{k}", *sorted((x - .2 * s, x + 1.1 * s)), y0, y1, z0, z1, ferro(9 + k, 0))

    # ------------------------------------------------ a figura
    m.bone("figura", "tanque", (0, 23.6, 2.0))
    m.bone("tronco", "figura", (0, 24.4, 2.0), rest=(-11, 0, 0))
    m.B("figura", "veste", -2.4, 2.4, 23.2, 25.4, .2, 3.6, pele(1, 1))
    m.B("tronco", "peito", -2.0, 2.0, 24.8, 29.6, .6, 3.0, pele(2))
    m.B("tronco", "ombros", -2.9, 2.9, 28.2, 30.0, .7, 2.9, pele(3))
    m.B("tronco", "pescoco", -.85, .85, 29.6, 33.0, 1.0, 2.4, pele(4, 1))
    m.bone("cabeca", "tronco", (0, 32.6, 1.7))
    m.B("cabeca", "cranio", -2.55, 2.55, 32.2, 37.6, -.6, 3.8, rosto("baixo"), ppu=4)
    m.bone("olhos_para", "cabeca", (0, 35, 1.7))
    m.B("olhos_para", "rosto_para", -2.5, 2.5, 32.25, 37.55, 1.3, 1.4, rosto("para", True), ppu=4)
    m.bone("olhos_fech", "cabeca", (0, 35, 1.7))
    m.B("olhos_fech", "rosto_fech", -2.5, 2.5, 32.25, 37.55, 1.8, 1.9, rosto("fech", True), ppu=4)
    for s, n in ((1, "d"), (-1, "e")):
        sh, el, ha = (s * 2.9, 29.4, 1.8), (s * 3.7, 25.4, 2.0), (s * 3.0, 22.0, .4)
        br, ab = f"braco_{n}", f"antebraco_{n}"
        m.bone(br, "tronco", sh, tip=el)
        m.bone(ab, br, el, tip=ha)
        m.seg(br, f"braco_{n}", sh, el, 1.35, 1.35, pele(5 + s), .35)
        m.seg(ab, f"antebraco_{n}", el, ha, 1.2, 1.2, pele(7 + s, 1), .3)
        m.B(ab, f"mao_{n}", ha[0] - 1.0, ha[0] + 1.0, ha[1] - 1.4, ha[1] + .5, ha[2] - .45, ha[2] + .45,
            lambda f, u, v, W, H: PELE[1] if v > H // 2 and u % 2 == 1 else PELE[3])

    # ------------------------------------------------ mangueiras
    for nome, (w, r, pts) in MANG.items():
        for i in range(5):
            p0, p1 = pts[i], pts[i + 1]
            b = f"{nome}{i}"
            L = dist3(p0, p1)
            m.bone(b, "root", p0, rest=seg_rest(p0, p1))
            x, y, z = p0
            m.B(b, f"cano_{b}", x - w / 2, x + w / 2, y - L - .25, y + .25, z - w / 2, z + w / 2,
                cano(r, i * 3 + len(nome) + ord(nome[1])))
            if i == (2 if nome in ("md", "me") else 3):
                e = w / 2 + .35
                m.B(b, f"luva_{b}", x - e, x + e, y - 1.6, y - .1, z - e, z + e, anel(r))
            if i == 4:
                e = w / 2 + .25
                m.B(b, f"bico_{b}", x - e, x + e, y - L - .5, y - L + 1.4, z - e, z + e, boca)

    # ------------------------------------------------ fogo
    for k, (x, y, z, w, alt, az) in enumerate((
            (-4.4, 24.0, -8.9, 4.2, 9.0, 18), (3.8, 23.6, -9.0, 4.6, 7.4, -16), (.2, 23.4, -9.2, 3.2, 5.0, 0),
            (-7.4, 30.0, -6.4, 3.4, 8.0, 46), (7.2, 27.0, -6.6, 3.6, 9.6, -46), (2.2, 39.6, -9.3, 4.0, 7.6, 0),
            (-3.0, 45.4, -1.0, 4.4, 6.0, 30))):
        b = f"fogo_{'a' if k % 2 == 0 else 'b'}{k}"
        m.bone(b, "tanque", (x, y, z))
        m.B(b, f"chama{k}", x - w / 2, x + w / 2, y, y + alt, z - .05, z + .05, chama(k), (0, az, 0), (x, y, z))
    for k, (nome, i, f, dx) in enumerate((("mc", 1, .5, 1.3), ("mc", 3, .3, -1.3), ("md", 2, .6, 1.1),
                                          ("me", 2, .2, -1.1), ("mb", 3, .7, .9), ("mc", 4, .8, .4))):
        w, r, pts = MANG[nome]
        L = dist3(pts[i], pts[i + 1])
        x, y, z = pts[i]
        b = f"fogo_{'a' if k % 2 == 0 else 'b'}h{k}"
        m.bone(b, f"{nome}{i}", (x, y - L * f, z))
        m.B(b, f"brasa{k}", x + dx - .6, x + dx + .6, y - L * f - .6, y - L * f + .6, z - .6, z + .6, brasa)

    # ------------------------------------------------ gelo
    cristais = (((-3.4, 23.6, -7.0), (30, 0, -20), 3.6, 7.4), ((.4, 23.2, -7.4), (38, 0, 4), 3.0, 5.6),
                ((3.8, 23.4, -6.8), (24, 0, 26), 3.8, 8.6), ((7.0, 28.0, -4.6), (8, 0, -44), 2.8, 6.0),
                ((-7.4, 31.0, -4.2), (6, 0, 48), 3.0, 6.4), ((-5.8, 23.2, -5.8), (20, 0, 38), 2.6, 5.4),
                ((4.0, 43.6, 1.0), (-8, 0, -28), 2.6, 5.0))
    for k, ((x, y, z), rot, w, alt) in enumerate(cristais):
        b = f"gelo_{'a' if k % 2 == 0 else 'b'}{k}"
        m.bone(b, "tanque", (x, y, z))
        m.B(b, f"cristal{k}", x - w, x + w, y, y + alt * 1.15, z - .05, z + .05, cristal(k),
            (-rot[0], rot[1], rot[2]), (x, y, z))
    m.bone("gelo_a_pingo", "tanque", (0, 21, 0))
    for k, (az, y) in enumerate(((0, 20.9), (45, 20.9), (-45, 20.9), (90, 20.9), (-90, 20.9), (0, 41.1))):
        m.face_oct("gelo_a_pingo", f"pingo{k}", az, 9.0 if k < 5 else 8.4, -3.4, 3.4, y - (4.6 if k < 5 else 3.2),
                   y + .1, .1, pingente(k * 3))
    m.bone("gelo_a_neve", "tanque", (0, 46, 0))
    m.B("gelo_a_neve", "neve_topo", -6.4, 6.4, 44.6, 46.35, -6.5, 2.0, neve(1))
    m.B("gelo_a_neve", "neve_aro", -3.3, 3.3, 41.0, 43.0, -8.85, -8.75, neve(5))

    # ------------------------------------------------ raio
    for k, (x, y, z, w, alt, rz, az) in enumerate((
            (-4.0, 28.0, -9.4, 5.0, 13.0, 24, 14), (4.6, 24.0, -9.3, 4.4, 12.0, -30, -14),
            (.8, 39.0, -9.5, 4.0, 9.0, 62, 0), (-9.4, 33.0, -4.0, 4.0, 11.0, -18, 62),
            (9.6, 25.0, -3.6, 4.4, 12.0, 22, -66), (3.0, 45.0, -2.0, 4.0, 7.0, -40, 20))):
        b = f"raio_{'a' if k % 2 == 0 else 'b'}{k}"
        m.bone(b, "tanque", (x, y + alt / 2, z))
        m.B(b, f"faisca{k}", x - w / 2, x + w / 2, y, y + alt, z - .05, z + .05, raio(k), (0, az, rz),
            (x, y + alt / 2, z))
    for k, (nome, i, dx) in enumerate((("mc", 2, 1.8), ("md", 3, 1.6), ("me", 3, -1.6), ("mc", 4, -1.8))):
        w, r, pts = MANG[nome]
        L = dist3(pts[i], pts[i + 1])
        x, y, z = pts[i]
        b = f"raio_{'a' if k % 2 == 0 else 'b'}h{k}"
        m.bone(b, f"{nome}{i}", (x, y - L / 2, z))
        m.B(b, f"faisca_h{k}", x + dx - 2.0, x + dx + 2.0, y - L, y, z - .05, z + .05, raio(k + 7), (0, 90, 0),
            (x + dx, y - L / 2, z))

    # ------------------------------------------------ jorro (só no estado 5)
    for i, (w, p0, p1) in enumerate(((5.0, (0, 27.4, -8.4), (0, 22.0, -13.5)), (4.0, (0, 22.0, -13.5), (0, 12.0, -16.0)),
                                     (3.2, (0, 12.0, -16.0), (0, 1.0, -17.0)))):
        L = dist3(p0, p1)
        b = f"jorro{i}"
        m.bone(b, "root", p0, rest=seg_rest(p0, p1))
        x, y, z = p0
        m.B(b, f"jorro{i}", x - w / 2, x + w / 2, y - L - .4, y + .4, z - .9 + .1 * i, z + .9 - .1 * i, jorro(i))

    # ------------------------------------------------ trincas
    def t(nome, nivel, az, apo, x0, x1, y0, y1, linhas, seed):
        b = f"racha{nivel}_{nome}"
        m.bone(b, "tanque", (0, y0, 0))
        m.face_oct(b, b, az, apo, x0, x1, y0, y1, .1, trinca(linhas, seed))

    t("a", 1, 45, 8.15, -h, h, 23.2, 32.0, [[(.1, 1), (.3, .72), (.22, .5), (.5, .3), (.46, .05)],
                                            [(.3, .72), (.62, .6), (.9, .66)]], 1)
    t("b", 1, 0, 8.2, -h, h, 37.8, 41.2, [[(.95, 0), (.74, .34), (.8, .6), (.5, .8), (.44, 1)], [(.74, .34), (.56, .2)]], 2)
    t("c", 1, -45, 8.15, -h, h, 35.6, 41.0, [[(.8, 0), (.55, .25), (.68, .45), (.35, .62), (.44, .9)]], 3)
    t("a", 2, -45, 8.2, -h, h, 23.2, 32.6, [[(.9, 1), (.64, .7), (.74, .45), (.4, .3), (.52, 0)],
                                            [(.64, .7), (.2, .64), (.05, .4)], [(.4, .3), (.05, .14)]], 4)
    t("b", 2, 0, 8.95, -h, h, 20.8, 27.4, [[(.55, 1), (.4, .7), (.56, .45), (.3, .25), (.34, 0)],
                                           [(.56, .45), (.85, .3), (.95, .05)]], 5)
    t("c", 2, 45, 8.95, -h, h, 39.0, 44.6, [[(.1, 1), (.34, .66), (.28, .4), (.62, .2), (.6, 0)],
                                            [(.34, .66), (.75, .72), (.95, .5)]], 6)
    t("d", 2, 90, 8.2, -h, .2, 27.0, 40.0, [[(.0, .1), (.4, .26), (.28, .44), (.66, .56), (.5, .8), (.8, 1)],
                                            [(.4, .26), (.9, .2)], [(.66, .56), (1, .66)]], 7)
    t("e", 2, -90, 8.2, -.2, h, 25.0, 38.0, [[(1, .15), (.6, .3), (.72, .5), (.3, .66), (.44, .95)],
                                             [(.6, .3), (.1, .22)]], 8)
    t("f", 2, 180, 8.2, -h, h, 33.6, 41.0, [[(.1, 0), (.36, .3), (.3, .56), (.66, .7), (.6, 1)], [(.66, .7), (1, .6)]], 9)
    return m


# ================================================================ pose
def V(*a):
    return list(a)


BASE = dict(px=0.0, py=0.0, pz=0.0, tr=V(0, 0, 0), rf=V(0, 0, 0), lf=V(0, 0, 0), rfp=0.0, lfp=0.0,
            rk=V(.35, 0, -1), lk=V(-.35, 0, -1), fig=V(0, 0, 0), figp=V(0, 0, 0), head=V(-13, 0, -5),
            md=V(3.0, 22.4, .4), me=V(-3.0, 22.4, .4), olho=0.0, luz=1.0, fogo=1.0,
            mang=0.0, onda=1.0, arrasta=0.0, tampa=0.0)


def tk(keys, t, base=BASE):
    return K.track(base, keys, t)


def q_idle(t):
    k = TAU * t / DURA["idle"]
    r, r2 = math.sin(k), math.sin(k - 1.1)
    return dict(BASE, py=-.45 * (1 - math.cos(2 * k)) / 2, tr=V(.9 * r, 1.2 * math.sin(k + .8), .8 * r2),
                figp=V(.35 * r2, .5 * math.sin(2 * k), 0), fig=V(0, 0, 2.4 * r2),
                head=V(-13 + 2.5 * math.sin(2 * k - .7), 4 * r2, -5 + 2 * r),
                md=V(3.0 + .3 * r, 22.4 + .4 * r2, .2), me=V(-3.0 + .3 * r, 22.4 - .4 * r2, .2), onda=1.0)


BASE.update(q_idle(0.0))  # todo clipe começa e termina exatamente no primeiro quadro do idle


def passo(t, nome, lift):
    """pés (z, y, giro) de um ciclo de marcha."""
    curso, apoio = PASSADA[nome]
    u = t / DURA[nome]
    return K.gait(u, curso, lift, apoio), K.gait(u + .5, curso, lift, apoio)


def q_anda(t):
    u = t / DURA["anda"]
    k = TAU * u
    (zr, yr, pr), (zl, yl, pl) = passo(t, "anda", 4.2)
    b = math.sin(2 * k + .6)
    return dict(BASE, px=1.0 * math.sin(k + .3), py=-1.6 + .8 * b, tr=V(-5 - 2.5 * b, 4 * math.sin(k), 4 * math.sin(k + .3)),
                rf=V(0, yr, zr), lf=V(0, yl, zl), rfp=pr, lfp=pl, fig=V(3 * b, 0, -4 * math.sin(k - .5)),
                figp=V(.7 * math.sin(k - .6), 0, 0), head=V(-15 - 3 * b, 0, -5 + 5 * math.sin(k - .9)),
                md=V(3.0, 22.6 + .5 * b, 0), me=V(-3.0, 22.6 - .5 * b, 0), arrasta=2.5 + b, onda=1.6)


def q_corre(t):
    u = t / DURA["corre"]
    k = TAU * u
    (zr, yr, pr), (zl, yl, pl) = passo(t, "corre", 6.0)
    b = math.sin(2 * k + .4)
    return dict(BASE, px=.7 * math.sin(k), py=-2.8 + 1.3 * b, pz=-1.5, tr=V(-19 - 4 * b, 5 * math.sin(k), 4 * math.sin(k)),
                rf=V(0, yr, zr - 1), lf=V(0, yl, zl - 1), rfp=pr, lfp=pl, fig=V(14 + 3 * b, 0, -5 * math.sin(k)),
                figp=V(0, 0, 2.0), head=V(2, 0, -3 + 4 * math.sin(k - .8)), md=V(4.2, 24.5, 2.6),
                me=V(-4.2, 24.5, 2.6), arrasta=9 + 2 * b, onda=2.2)


SENTADO = dict(py=-15.4, pz=1.0, tr=V(3, 0, -2), rf=V(2.6, 0, -8.4), lf=V(-2.6, 0, -8.0), rk=V(1, .7, -.5),
               lk=V(-1, .7, -.5), head=V(-27, 0, -12), fig=V(-8, 0, 3), md=V(3.2, 23.2, -1.0), me=V(-3.2, 23.2, -1.0),
               onda=0.0)


def q_desperta(t):
    dorme = dict(SENTADO, olho=2.0, luz=.05, fogo=0.0)
    mexe = dict(dorme, olho=0.0, luz=.35, fogo=.2, tr=V(5, 0, 2), head=V(-20, 8, -8))
    susto = dict(mexe, olho=1.0, luz=1.15, fogo=1.0, head=V(8, -6, 0), fig=V(10, 0, 0), figp=V(0, .8, 0),
                 md=V(2.6, 29.0, -6.4), me=V(-3.0, 26.0, -5.0))
    meio = dict(py=-7.0, pz=-.5, tr=V(-24, 0, 4), rf=V(1.4, 0, -4), lf=V(-1.4, 0, -3), rk=V(.8, .2, -1),
                lk=V(-.8, .2, -1), head=V(-4, 0, -4), olho=1.0, luz=1.0, md=V(3.6, 25.0, -2.0))
    alto = dict(py=1.0, tr=V(9, 0, -2), head=V(6, 0, 3), olho=1.0, fig=V(7, 0, 0))
    q = tk([(0, dorme), (.45, dorme), (.75, mexe, "io"), (1.0, susto, "out"), (1.55, meio, "io"), (1.95, alto, "out"),
            (2.4, {}, "io")], t)
    if .9 < t < 1.7:
        j = math.sin(t * 47) * (1.7 - t)
        q["tr"] = [q["tr"][0], q["tr"][1] + 3 * j, q["tr"][2] + 2 * j]
    return q


def q_golpe1(t):
    """pisada: ergue a perna direita alto, tronco vai para trás, e desce à frente."""
    junta = dict(px=-2.2, py=-1.6, tr=V(2, -6, -8), head=V(-8, 4, -6), rf=V(0, 2.0, 0))
    ergue = dict(px=-3.6, py=-.6, pz=1.0, tr=V(14, -10, -12), rf=V(.6, 12.5, -6.5), rfp=20, rk=V(.5, .2, -1),
                 head=V(2, 8, -8), olho=1.0, fig=V(8, 0, -6), md=V(3.4, 27.0, -5.0), arrasta=-3)
    topo = dict(ergue, rf=V(.6, 13.6, -7.0), tr=V(17, -12, -13))
    bate = dict(px=.6, py=-4.6, pz=-3.6, tr=V(-20, 6, 7), rf=V(.4, 0, -10.0), head=V(-20, -4, -2), fig=V(12, 0, 4),
                figp=V(0, -.5, -1.2), md=V(3.2, 24.0, -5.6), me=V(-3.2, 24.0, -5.6), arrasta=4, onda=2.5)
    fica = dict(bate, py=-4.0, tr=V(-16, 5, 5), head=V(-18, 0, -5))
    return tk([(0, {}), (.16, junta, "io"), (.40, ergue, "out"), (.48, topo), (14 / 24, bate, "in"), (.74, fica, "out"),
               (1.0, {}, "io")], t)


def q_golpe2(t):
    """a mangueira grossa sai de trás, sobe pela direita e desce em arco à frente; o tanque torce junto."""
    junta = dict(py=-1.8, tr=V(-3, -28, 3), head=V(-8, 16, -4), mang=0.0)
    arma = dict(py=-1.2, tr=V(4, -52, -4), head=V(-6, 30, -4), rf=V(0, 0, 2.0), lf=V(0, 0, -2.0), olho=1.0, mang=1.0,
                md=V(3.6, 26.0, -3.0))
    bate = dict(py=-4.4, pz=-2.0, tr=V(-13, 52, 5), head=V(-14, -26, -6), rf=V(.6, 0, -3.0), lf=V(-.6, 0, 3.0),
                fig=V(6, 0, 8), mang=1.0)
    passa = dict(bate, tr=V(-11, 68, 6), head=V(-18, -32, -8))
    return tk([(0, {}), (.22, junta, "io"), (.52, arma, "out"), (.66, arma), (20 / 24, bate, "in"), (.98, passa, "out"),
               (1.3, {}, "io")], t)


def q_jorra(t):
    k = TAU * t / DURA["jorra"]
    a, b = math.sin(3 * k), math.sin(k)
    return dict(BASE, py=-4.2 + .3 * a, pz=-1.0, tr=V(-33 + 1.6 * a, 5 * b, 2 * a), rf=V(1.6, 0, -3.6),
                lf=V(-1.6, 0, 4.0), rk=V(.6, 0, -1), lk=V(-.6, 0, -1), fig=V(-10 + 2 * a, 0, 3 * b),
                figp=V(.3 * a, -.6, -.6), head=V(-20 + 4 * a, 6 * b, -12), md=V(3.0, 25.0, -5.6),
                me=V(-3.4, 24.6, -5.0), arrasta=-2 + a, onda=2.4)


def q_solta(t):
    puxa = dict(py=-2.4, pz=1.4, tr=V(12, 0, 0), head=V(-4, 0, -6), fig=V(-4, 0, 0), olho=1.0,
                md=V(2.4, 28.0, -2.0), me=V(-2.4, 28.0, -2.0), arrasta=-3)
    bate = dict(py=-3.0, pz=-3.2, tr=V(-22, 0, 0), head=V(4, 0, 0), fig=V(12, 0, 0), figp=V(0, 0, -1.4), olho=1.0,
                rf=V(.6, 0, -4.0), lf=V(-.6, 0, 2.4), md=V(4.6, 29.0, -6.8), me=V(-4.6, 29.0, -6.8), arrasta=7,
                onda=2.5)
    fica = dict(bate, pz=-2.4, tr=V(-15, 0, 0), arrasta=2)
    return tk([(0, {}), (.16, puxa, "out"), (7 / 24, bate, "in"), (.44, fica, "out"), (.7, {}, "io")], t)


def q_area(t):
    """encolhe, incha até a ponta dos pés com as mangueiras no alto e desaba sobre tudo."""
    junta = dict(py=-6.0, tr=V(-12, 0, 0), head=V(-22, 0, -6), fig=V(-10, 0, 0), rf=V(1.0, 0, -1), lf=V(-1.0, 0, 1),
                 md=V(1.6, 27.0, -2.0), me=V(-1.6, 27.0, -2.0))
    alto = dict(py=1.0, tr=V(13, 0, 0), head=V(16, 0, 4), olho=1.0, fig=V(8, 0, 0), figp=V(0, 1.2, 0), mang=1.0,
                md=V(8.4, 34.0, -2.6), me=V(-8.4, 34.0, -2.6), onda=3.0)
    topo = dict(alto, tr=V(17, 0, 0))
    bate = dict(py=-8.6, pz=-1.0, tr=V(-14, 0, 0), head=V(-20, 0, -8), olho=1.0, rf=V(2.6, 0, -3.0),
                lf=V(-2.6, 0, 2.6), rk=V(1, .2, -.8), lk=V(-1, .2, -.8), mang=1.0, md=V(4.4, 24.0, -5.8),
                me=V(-4.4, 24.0, -5.8), onda=2.0)
    fica = dict(bate, py=-8.0, tr=V(-11, 0, 0))
    q = tk([(0, {}), (.38, junta, "io"), (.86, alto, "out"), (1.04, topo), (28 / 24, bate, "in"), (1.40, fica, "out"),
            (1.7, {}, "io")], t)
    if .55 < t < 1.05:
        q["tr"] = [q["tr"][0], 3.0 * math.sin(t * 52), q["tr"][2] + 2.0 * math.sin(t * 41)]
    return q


def q_salto(t):
    """agacha (0 a .4), no ar com as pernas recolhidas (.4 a 1.1; o script desloca), pancada em 1.1."""
    agacha = dict(py=-7.6, pz=.6, tr=V(-20, 0, 0), head=V(-20, 0, -5), rf=V(.8, 0, -.6), lf=V(-.8, 0, .6),
                  rk=V(.8, 0, -1), lk=V(-.8, 0, -1), arrasta=-2)
    sai = dict(py=1.2, tr=V(6, 0, 0), head=V(6, 0, 0), rf=V(0, 1.6, 0), lf=V(0, 1.6, 0), rfp=-24, lfp=-24, olho=1.0, md=V(3.8, 22.6, 1.0),
               me=V(-3.8, 22.6, 1.0), arrasta=4)
    ar = dict(py=.4, tr=V(-10, 0, 3), rf=V(2.0, 8.0, -3.0), lf=V(-2.0, 6.0, 2.0), rfp=12, lfp=-22, rk=V(.8, .2, -1),
              lk=V(-.8, .2, -1), olho=1.0, head=V(10, 0, -3), md=V(4.6, 33.0, -5.0), me=V(-4.6, 33.0, -5.0),
              figp=V(0, 1.4, 0), mang=1.0, onda=2.6)
    cai = dict(ar, tr=V(2, 0, -3), rf=V(2.2, 3.0, -3.6), lf=V(-2.2, 2.4, 1.2))
    bate = dict(py=-8.8, pz=-.8, tr=V(-17, 0, 0), head=V(-22, 0, -8), rf=V(2.8, 0, -3.4), lf=V(-2.8, 0, 2.4),
                rk=V(1, .2, -.8), lk=V(-1, .2, -.8), fig=V(10, 0, 0), figp=V(0, -.8, -.8), md=V(4.0, 23.6, -5.6),
                me=V(-4.0, 23.6, -5.6), arrasta=2, onda=3.0)
    return tk([(0, {}), (.30, agacha, "io"), (.40, sai, "in"), (.72, ar, "out"), (.96, cai, "io"), (26 / 24, bate, "in"),
               (1.22, dict(bate, py=-7.8), "out"), (1.4, {}, "io")], t)


def q_bebe(t):
    k = TAU * t / DURA["bebe"]
    gole = math.sin(2 * k)
    return dict(BASE, py=-9.6 + .55 * gole, pz=.4, tr=V(-9 + 1.4 * gole, 3 * math.sin(k), 2 * math.sin(k)),
                rf=V(2.6, 0, -3.8), lf=V(-2.6, 0, 1.6), rk=V(1, .3, -.7), lk=V(-1, .3, -.7), head=V(-25, 0, -9),
                fig=V(-6 + 2 * gole, 0, 0), md=V(2.0, 25.6, -4.6), me=V(-2.0, 25.2, -4.2), mang=1.0, onda=.4)


def q_cansado(t):
    k = TAU * t / DURA["cansado"]
    r, a = math.sin(2 * k), math.sin(k)
    return dict(BASE, py=-6.4 + .9 * r, pz=-.6, tr=V(-15 - 2.6 * r, 3 * a, -6 + 1.5 * a), rf=V(2.0, 0, -4.4),
                lf=V(-1.6, 0, 3.0), rk=V(.9, .1, -.8), lk=V(-.6, 0, -1), head=V(13 + 1.5 * r, 0, 9 + 2 * a),
                fig=V(7, 0, -3), figp=V(0, .2 * r, -.8), olho=1.0, md=V(4.2, 24.4 + .5 * r, -3.0),
                me=V(-3.0, 27.6 + .4 * r, -7.0), onda=.5)


def q_luta(t):
    """a figura bate as duas mãos no vidro e puxa; o corpo trava torto e treme."""
    pega = dict(tr=V(4, 8, -5), fig=V(12, 0, 0), figp=V(0, .5, -2.2), head=V(8, -10, 8), md=V(3.0, 31.0, -7.4),
                me=V(-3.0, 29.0, -7.4), olho=1.0, py=-1.4, onda=0.0)
    solta = dict(pega, figp=V(0, 0, -.4), fig=V(-4, 0, 4), head=V(-10, 14, -12), md=V(3.6, 29.0, -4.6))
    bate = dict(pega, figp=V(0, .8, -2.8), head=V(12, 6, 10), md=V(2.4, 33.0, -7.5), me=V(-3.4, 32.0, -7.5),
                tr=V(-6, -10, 7))
    trava = dict(pega, tr=V(-8, -9, 9), rk=V(.1, 0, -1))
    q = tk([(0, {}), (.14, pega, "out"), (.32, solta, "io"), (.48, bate, "in"), (.66, solta, "io"), (.82, bate, "in"),
            (.96, trava, "out"), (1.2, {}, "io")], t)
    if .1 < t < 1.02:
        j = math.sin(t * 61)
        q["tr"] = [q["tr"][0] + 1.6 * j, q["tr"][1] + 2.2 * math.sin(t * 47), q["tr"][2]]
    return q


def q_para(t):
    """o fim: senta, a luz escorre para o fundo, a figura encosta a mão no vidro e fecha os olhos."""
    cede = dict(py=-3.0, tr=V(10, -4, 6), head=V(6, 8, 8), olho=1.0, md=V(3.6, 26.0, -3.0), rf=V(.8, 0, -1.6))
    senta = dict(SENTADO, tr=V(-7, 0, -3), olho=1.0, luz=.75, fogo=.6, head=V(-8, 0, -6), md=V(3.4, 26.0, -3.0))
    mao = dict(SENTADO, olho=1.0, luz=.45, fogo=.25, head=V(2, 6, 8), fig=V(8, -6, 0), figp=V(0, 0, -3.4),
               md=V(2.6, 29.8, -7.6))
    fecha = dict(mao, olho=2.0, luz=.06, fogo=0.0, head=V(-12, 4, 11))
    return tk([(0, {}), (.45, cede, "io"), (1.15, senta, "in"), (1.35, dict(senta, py=-14.6), "out"),
               (1.55, senta, "io"), (2.20, mao, "io"), (2.70, fecha, "io"), (3.0, fecha)], t)


FUNCOES = {n: globals()["q_" + n] for n in CLIPES}


# ---------------------------------------------------------------- mangueiras
def formas(nome, t):
    """pontos (mundo) que a mangueira tenta seguir quando q['mang'] > 0 neste clipe."""
    rest = {k: v[2] for k, v in MANG.items()}
    if nome == "golpe2":
        chaves = {"mc": [
            (0.0, rest["mc"]),
            (.24, [None, (-4, 33, 13), (-9, 27, 20), (-13, 15, 25), (-13, 5, 27), (-9, 1.3, 33)]),
            (.54, [None, (9, 37, 11), (18, 39, 9), (25, 36, 10), (29, 30, 14), (30, 22, 20)]),
            (.66, [None, (10, 38, 10), (20, 40, 7), (28, 36, 8), (33, 29, 12), (34, 21, 18)]),
            (.76, [None, (12, 34, 0), (19, 34, -9), (22, 29, -17), (20, 22, -25), (16, 18, -32)]),
            (20 / 24, [None, (10, 28, -3), (13, 19, -13), (10, 7, -21), (5, 1, -28), (1, .5, -40)]),
            (.98, [None, (6, 27, -5), (3, 17, -14), (-5, 6, -20), (-13, 1.6, -24), (-22, 1.5, -28)]),
            (1.3, rest["mc"])]}
        out = {}
        for h, ks in chaves.items():
            for (t0, a), (t1, b) in zip(ks, ks[1:]):
                if t <= t1 + 1e-6:
                    k = K.ease(min(1, max(0, (t - t0) / (t1 - t0))), "lin" if t1 in (.76, 20 / 24) else "io")
                    out[h] = [None if i == 0 else K.lerp(list(a[i]), list(b[i]), k) for i in range(6)]
                    break
        return out
    if nome in ("area", "salto"):
        alto = {"mc": [None, (0, 40, 14), (0, 47, 17), (0, 52, 12), (0, 51, 3), (0, 45, -3)],
                "md": [None, (8, 34, 12), (16, 37, 10), (22, 35, 5), (25, 29, 0), (26, 22, -5)],
                "me": [None, (-8, 34, 12), (-16, 37, 10), (-22, 35, 5), (-25, 29, 0), (-26, 22, -5)],
                "mb": [None, (10, 28, 12), (18, 27, 14), (24, 23, 14), (27, 16, 13), (29, 9, 12)],
                "mo": [None, (-10, 28, 12), (-18, 27, 14), (-24, 23, 14), (-27, 16, 13), (-29, 9, 12)]}
        chao = {"mc": [None, (0, 20, 14), (0, 8, 20), (0, 1.3, 26), (-1, 1.3, 33), (-4, 1.3, 40)],
                "md": [None, (10, 17, 8), (16, 6, 4), (22, 1.2, -1), (25, 1.2, -9), (24, 1.2, -18)],
                "me": [None, (-10, 17, 8), (-16, 6, 4), (-22, 1.2, -1), (-25, 1.2, -9), (-24, 1.2, -18)],
                "mb": [None, (10, 14, 10), (15, 4, 13), (21, 1, 14), (27, 1, 12), (31, 1, 6)],
                "mo": [None, (-10, 14, 10), (-15, 4, 13), (-21, 1, 14), (-27, 1, 12), (-31, 1, 6)]}
        t_alto, t_bate = (.86, 28 / 24) if nome == "area" else (.72, 26 / 24)
        k = K.ease(min(1, max(0, (t - t_bate + .16) / .16)), "in")
        if t < t_bate - .16:
            return alto
        return {h: [None if i == 0 else K.lerp(list(alto[h][i]), list(chao[h][i]), k) for i in range(6)] for h in alto}
    if nome == "bebe":
        p = TAU * t / DURA["bebe"]
        out = {}
        for h, pts in (("mc", [(3, 27, 13), (13, 20, 9), (17, 9, -2), (12, 3, -12), (6, 1.3, -19)]),
                       ("md", [(8, 23, 11), (13, 14, 6), (14, 5, -4), (11, 1.2, -11), (6, 1.0, -14)]),
                       ("me", [(-8, 23, 11), (-13, 14, 6), (-14, 5, -4), (-11, 1.2, -11), (-5, 1.0, -15)])):
            out[h] = [None] + [[x, y + 1.2 * math.sin(2 * p - i * 1.3) * (1 if 0 < i < 4 else .1), z]
                               for i, (x, y, z) in enumerate(pts)]
        return out
    return {}


def mundo(m, pose):
    """mundo de cada osso, com escala herdada (como o jogo)."""
    out = {}

    def get(n):
        if n not in out:
            b = m.bones[n]
            M, t = get(b["parent"]) if b["parent"] else (D.I3, [0, 0, 0])
            a = pose.get(n, {})
            R = D.euler([r + s for r, s in zip(b["rest"], a.get("r", (0, 0, 0)))])
            sc = a.get("s", (1, 1, 1))
            R = [[R[i][j] * sc[j] for j in range(3)] for i in range(3)]
            piv = b["pivot"]
            local = [piv[i] + a.get("p", (0, 0, 0))[i] - mv(R, piv)[i] for i in range(3)]
            out[n] = (mmul(M, R), [x + y for x, y in zip(mv(M, local), t)])
        return out[n]
    for n in m.bones:
        get(n)
    return out


def ponto(w, osso, p):
    M, t = w[osso]
    return [a + b for a, b in zip(mv(M, p), t)]


def resolve_mang(m, pose, prev, nome, q, t, hist):
    """põe os cinco segmentos de cada mangueira: saída presa ao tanque, o resto com atraso, chão e comprimento."""
    w = mundo(m, pose)
    loop = nome in LACOS
    ph = TAU * t / DURA[nome]
    alvo_forma = formas(nome, t) if q["mang"] > 0 else {}
    sentado = max(0.0, min(1.0, -q["py"] / 15.4)) if nome in ("para", "desperta") else 0.0
    cadeias = {}
    volta = 0.0
    if nome not in LACOS and nome != "para":
        volta = K.ease(max(0.0, min(1.0, (t - (DURA[nome] - .35)) / .3)), "io")
    for h, (larg, _, pts) in MANG.items():
        saida = ponto(w, "tanque", list(pts[0]))  # repouso em mundo ~ repouso no tanque
        saida_rest = ponto(mundo(m, {}), "tanque", list(pts[0]))
        saida = [s + (p - r) for s, p, r in zip(saida, pts[0], saida_rest)] if False else saida
        d = [a - b for a, b in zip(saida, pts[0])]
        chain = [saida]
        fase = {"mc": 0.0, "md": 1.3, "me": 2.6, "mb": 3.9, "mo": 5.0}[h]
        for i in range(1, 6):
            L = dist3(pts[i - 1], pts[i])
            peso = (0, .92, .66, .4, .16, .06)[i]
            voltas = 1 if nome not in ("idle", "cansado") else 1
            amp = q["onda"] * (0, .15, .5, .8, .7, 1.0)[i]
            sway = math.sin(voltas * ph + fase - i * .9)
            alvo = [pts[i][0] + d[0] * peso + amp * sway,
                    pts[i][1] + d[1] * peso + amp * .35 * math.sin((2 if loop else 1) * ph + fase - i * 1.1),
                    pts[i][2] + d[2] * peso * .8 + q["arrasta"] * i / 5.0 + amp * .3 * math.cos(ph + fase - i)]
            if sentado and i >= 2:
                alvo = K.lerp(alvo, [pts[i][0] * 1.7, max(larg / 2, pts[i][1] * .25), pts[i][2] + 3.0], sentado)
            f = alvo_forma.get(h)
            if f:
                alvo = K.lerp(alvo, list(f[i]), q["mang"])
            if volta:
                alvo = K.lerp(alvo, m.guarda[h][i], volta)
            ant = chain[-1]
            v = [a - b for a, b in zip(alvo, ant)]
            u = unit(v)
            estica = 1.0
            if f:  # no golpe a mangueira pode se esticar um pouco para chegar
                estica = 1 + q["mang"] * (max(.85, min(1.3, math.sqrt(sum(a * a for a in v)) / L)) - 1)
            p = [a + L * estica * b for a, b in zip(ant, u)]
            piso = larg / 2 + .95
            if p[1] < piso:  # deita no chão sem encurtar
                dy = max(-L, min(L, piso - ant[1]))
                hz = math.sqrt(max(0.0, L * L - dy * dy))
                hx, hz2 = p[0] - ant[0], p[2] - ant[2]
                n = math.hypot(hx, hz2) or 1
                p = [ant[0] + hz * hx / n, ant[1] + dy, ant[2] + hz * hz2 / n]
                if p[1] < piso:
                    p[1] = piso
            ant_d = prev.get("_dirs", {}).get(f"{h}{i - 1}")
            if ant_d:
                d0, d1 = unit(ant_d), unit([a - b for a, b in zip(p, ant)])
                ang = math.acos(max(-1.0, min(1.0, sum(a * b for a, b in zip(d0, d1)))))
                lim = math.radians(48 if nome == "golpe2" else 30)
                if ang > lim and volta < .9:  # gira só o que cabe num quadro
                    eixo = [b - math.cos(ang) * a for a, b in zip(d0, d1)]
                    if sum(a * a for a in eixo) < 1e-8:
                        eixo = [0.0, 1.0, 0.0]
                    eixo = unit(eixo)
                    d1 = [math.cos(lim) * a + math.sin(lim) * b for a, b in zip(d0, eixo)]
                    comp = L * estica
                    p = [a + comp * b for a, b in zip(ant, d1)]
                    p[1] = max(p[1], piso)
            chain.append(p)
        cadeias[h] = chain
    for h, chain in cadeias.items():
        pts = MANG[h][2]
        for i in range(5):
            b = f"{h}{i}"
            v = [b2 - a for a, b2 in zip(chain[i], chain[i + 1])]
            ln = math.sqrt(sum(a * a for a in v)) or .01
            rest = m.bones[b]["rest"]
            R = mmul(D.rot_between([y - x for x, y in zip(pts[i], pts[i + 1])], v), D.euler(rest))
            e = to_euler(R, [a + c for a, c in zip(prev.get(b, {}).get("r", (0, 0, 0)), rest)])  # o trio vizinho do quadro anterior
            pose[b] = {"r": [a - c for a, c in zip(e, rest)], "p": [a - c for a, c in zip(chain[i], m.bones[b]["pivot"])],
                       "s": [1.0, round(ln / dist3(pts[i], pts[i + 1]), 3), 1.0]}
            pose.setdefault("_dirs", {})[b] = v
    if nome == "idle" and t == 0:
        m.guarda = cadeias
    return cadeias


def resolve_jorro(m, pose, prev, nome, t):
    """o jato sai da borda de baixo do buraco e cai à frente, em três trechos."""
    if nome != "jorra":
        return
    w = mundo(m, pose)
    ph = TAU * t / DURA[nome]
    a = ponto(w, "tanque", [0, 27.4, -8.4])
    b = [a[0] + .5 * math.sin(3 * ph), a[1] - 4.6, a[2] - 5.0 + .5 * math.sin(2 * ph)]
    c = [b[0] - .6 * math.sin(3 * ph - 1), b[1] * .47, b[2] - 3.4]
    d = [c[0] + .5 * math.sin(3 * ph - 2), 1.2, c[2] - 1.4]
    pts = (a, b, c, d)
    for i in range(3):
        bn = f"jorro{i}"
        v = [y - x for x, y in zip(pts[i], pts[i + 1])]
        ln = math.sqrt(sum(x * x for x in v))
        rest = m.bones[bn]["rest"]
        R = D.rot_between((0, -1, 0), v)
        antes = [x + y for x, y in zip(prev.get(bn, {}).get("r", (0, 0, 0)), rest)]
        e = to_euler(R, antes)
        cubo = next(c for c in m.cubes if c["name"] == bn)
        comp = cubo["to"][1] - cubo["frm"][1] - .8
        pose[bn] = {"r": [x - y for x, y in zip(e, rest)], "p": [x - y for x, y in zip(pts[i], m.bones[bn]["pivot"])],
                    "s": [1.0 + .12 * math.sin(4 * ph + i * 2), ln / comp, 1.0]}


def pose_de(m, q, prev, nome, t):
    pose = {"root": {"p": [0, 0, 0]}, "pelve": {"p": [q["px"], q["py"], q["pz"]]}, "tanque": {"r": list(q["tr"])}}
    ph = TAU * t / DURA[nome]
    for side, k in (("right", "r"), ("left", "l")):
        L = m.limbs[side]
        hip = [L["hp"][0] + q["px"], L["hp"][1] + q["py"], L["hp"][2] + q["pz"]]
        pose[L["leg"]] = {"p": K.sub(hip, L["hp"])}
        foot = K.add(L["an"], q[f"{k}f"])
        M2, _ = K.two_bone(m, pose, prev, L["leg"], L["shin"], hip, foot, q[f"{k}k"], L["kn"], L["an"], L["pl"])
        K.set_rot(m, pose, L["foot"], mmul(mt(M2), D.euler((q[f"{k}fp"], 0, 0))), prev)
    # figura
    pose["figura"] = {"p": list(q["figp"]), "r": [0, 0, 0]}
    pose["tronco"] = {"r": list(q["fig"])}
    pose["cabeca"] = {"r": list(q["head"])}
    for n, s, alvo in (("d", 1, q["md"]), ("e", -1, q["me"])):
        br, ab = f"braco_{n}", f"antebraco_{n}"
        sh, el = m.bones[br]["pivot"], m.bones[ab]["pivot"]
        ha = (s * 3.0, 22.0, .4)
        # alvo dado no espaço da figura: traz para o do tronco
        R = D.euler([a + b for a, b in zip(m.bones["tronco"]["rest"], q["fig"])])
        piv = m.bones["tronco"]["pivot"]
        al = [a + b for a, b in zip(piv, mv(mt(R), [alvo[i] - q["figp"][i] - piv[i] for i in range(3)]))]
        K.two_bone(m, pose, prev, br, ab, sh, al, (s * 1.0, -.4, .6), el, list(ha),
                   K.rest_pole(sh, el, ha))
    o = q["olho"]
    pose["olhos_para"] = {"p": [0, 0, -1.97 if .5 <= o < 1.5 else 0]}
    pose["olhos_fech"] = {"p": [0, 0, -2.47 if o >= 1.5 else 0]}
    # luz e líquido escorrem
    luz = max(.04, q["luz"])
    for b in [n for n in m.bones if n.startswith("luz_")] + ["vidro_liq"]:
        pose[b] = {"s": [1.0, round(min(1.0, luz), 3), 1.0]}
    # chamas tremem (um número inteiro de ciclos por clipe, para o laço fechar)
    ciclos = max(1, round(3 * DURA[nome]))
    for i, b in enumerate(n for n in m.bones if n.startswith("fogo_") and not n[6] == "h"):
        f = q["fogo"] * (1 + .24 * math.sin(ciclos * ph + i * 2.3) + .1 * math.sin(2 * ciclos * ph + i))
        pose[b] = {"s": [round(max(.02, q["fogo"] * (1 - .1 * math.sin(ciclos * ph + i))), 3), round(max(.02, f), 3), 1.0]}
    for i, b in enumerate(n for n in m.bones if n.startswith("fogo_") and n[6] == "h"):
        pose[b] = {"p": [0, round(.9 * math.sin(ciclos * ph + i * 1.7), 3), 0], "s": [max(.02, q["fogo"])] * 3}
    resolve_mang(m, pose, prev, nome, q, t, None)
    resolve_jorro(m, pose, prev, nome, t)
    return pose


def baixo(m, pose, pick):
    w = mundo(m, pose)
    low = 1e9
    for c in m.cubes:
        if pick(c):
            M, t = w[c["bone"]]
            low = min(low, min(sum(M[1][k] * p[k] for k in range(3)) for p in m.corners(c)) + t[1])
    return low


def solido(c):
    """o que nunca pode entrar no chão sem subir o corpo inteiro (planos de efeito ficam de fora)."""
    n = c["name"]
    return n.startswith(("aro_b", "base", "bacia", "quadril", "coxa", "joelho", "chapa", "montante"))


def assar(m, nome, prev0):
    frames, prev = [], dict(prev0)
    if nome in LACOS:
        prev.pop("_dirs", None)
    for t in K.times(DURA[nome]):
        q = FUNCOES[nome](t)
        pose = pose_de(m, q, prev, nome, t)
        low = baixo(m, pose, solido)
        if low < .15:  # sentado: apoia o fundo no chão
            q = dict(q, py=q["py"] + .15 - low)
            pose = pose_de(m, q, prev, nome, t)
        frames.append((t, pose, q))
        prev = pose
    if nome in LACOS:
        frames[-1] = (DURA[nome], frames[0][1], frames[0][2])
    elif nome != "para":  # o último quadro é, nas mangueiras, o primeiro do idle
        alvo = m.clips["idle"][2][0][1]
        for h in MANG:
            for i in range(5):
                frames[-1][1][f"{h}{i}"] = {c: list(v) for c, v in alvo[f"{h}{i}"].items()}
    m.clips[nome] = (DURA[nome], "loop" if nome in LACOS else "hold", frames)


def montado():
    m = modelo()
    assar(m, "idle", {})
    zero = m.clips["idle"][2][0][1]
    for nome in CLIPES[1:]:
        assar(m, nome, zero)
    return m


# ================================================================ gravação
def pinta(m, el):
    """atlas de um elemento (0..3, 4..6 = fases do misturado) no mesmo mapa de UV."""
    global E
    E = el
    rects, _ = D.pack(m)
    color, glow = (Image.new("RGBA", (256, 256), (0, 0, 0, 0)) for _ in range(2))
    cp, gp = color.load(), glow.load()
    for i, c in enumerate(m.cubes):
        for f in FACES:
            x, y, w, h = rects[(i, f)]
            for v in range(h):
                for u in range(w):
                    col = c["paint"](f, u, v, w, h)
                    if col is None:
                        continue
                    lit = len(col) == 2
                    if lit:
                        col = col[0]
                    if len(col) == 3:
                        col = tuple(col) + (255,)
                    cp[x + u, y + v] = col
                    if lit:
                        gp[x + u, y + v] = col
    E = 0
    return color, glow


SUFIXO = {1: "fogo", 2: "gelo", 3: "raio", 4: "misto0", 5: "misto1", 6: "misto2"}


def gravar(m):
    originais = [c["paint"] for c in m.cubes]

    def opaco(p):
        def q(*a):
            col = p(*a)
            return col[:3] if col is not None and len(col) == 4 else col
        return q
    for c in m.cubes:  # K.write só conhece RGB; o alpha do vidro entra na repintura abaixo
        c["paint"] = opaco(c["paint"])
    K.write(m, CLIPES, ("aro_", "luva_", "bico_", "alca_", "colar_", "quadril_", "cinta_"))
    for c, p in zip(m.cubes, originais):
        c["paint"] = p
    pasta = K.HERE / "textures"
    bb = K.HERE / f"{STEM}.bbmodel"
    doc = json.loads(bb.read_text())
    # base = vazio, com o alpha do vidro e do líquido (K.write pinta opaco)
    for el in range(7):
        color, glow = pinta(m, el)
        suf = f"_{SUFIXO[el]}" if el else ""
        color.save(pasta / f"{STEM}{suf}.png")
        glow.save(pasta / f"{STEM}{suf}_glow.png")
        if not el:
            doc["textures"][0]["source"] = D.data_url(color)
            doc["textures"][1]["source"] = D.data_url(glow)
    doc["visible_box"] = [7, 5, 1.5]
    for anim in doc["animations"]:
        for a in anim["animators"].values():
            kfs = sorted((k for k in a["keyframes"] if k["channel"] == "rotation"), key=lambda k: k["time"])
            for k0, k1 in zip(kfs, kfs[1:]):
                if max(abs(float(k0["data_points"][0][e]) - float(k1["data_points"][0][e])) for e in "xyz") > 180:
                    k0["interpolation"] = "step"  # mesma pose escrita uma volta adiante: nunca interpolar
    bb.write_text(json.dumps(doc, indent=1))
    p = K.HERE / f"{STEM}.json"
    man = json.loads(p.read_text())
    man["anim_time_update"] = {n: f"query.modified_distance_moved * {velocidade(n)[1]}" for n in PASSADA}
    p.write_text(json.dumps(man, indent=2) + "\n")


def velocidade(nome):
    """(blocos/s naturais, fator do anim_time_update), a partir do curso do pé no apoio."""
    curso, apoio = PASSADA[nome]
    ciclo = curso / apoio / 16
    return round(ciclo / DURA[nome], 2), round(DURA[nome] / (ciclo * 4), 3)


def main():
    m = montado()
    gravar(m)
    for n in PASSADA:
        print(n, velocidade(n)[0], "blocos/s, fator", velocidade(n)[1])


if __name__ == "__main__":
    main()
