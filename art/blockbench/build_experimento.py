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
    if nome.startswith(("chao_tanque", "tampo", "jorro", "base", "bacia", "fundo")):
        c = dict(c, ppu=1)
    elif nome.startswith(("chapa", "aro_", "cano", "cristal", "topo", "veste", "montante", "neve")):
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
PELE = [hexc(h) for h in ("5b716d", "839b94", "a6bbb2", "c3d3c8")]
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
    """manchas grandes e escorridas na vertical (azinhavre): 0 cobre, 1 borda, 2 miolo."""
    x, y = x // 2 * 2, y // 2 * 2  # o 'pixel' grande do desenho
    v = (math.sin(x * .36 + seed * 1.7 + .9 * math.sin(y * .11 + seed)) + math.sin(y * .10 + seed * 2.9)
         + .8 * math.sin(x * .17 - y * .045 + seed * .8) + .45 * math.sin(x * 1.3 + seed) * math.sin(y * .55 + x * .2))
    return 2 if v > 1.3 else 1 if v > .85 else 0


# ================================================================ pintores
def cobre(seed=0, rebite=0, velho=1.0):
    """chapa de cobre em 4 tons: contorno escuro, luz no alto, manchas de azinhavre e rebites."""
    def p(f, u, v, W, H):
        if f == "down":
            return COBRE[0]
        if f == "up":
            return AZINHAVRE[1] if blot(u, v, seed) == 2 else COBRE[3] if min(u, v, W - 1 - u, H - 1 - v) > 0 else COBRE[2]
        if W > 3 and H > 3 and (u == 0 or u == W - 1 or v == H - 1):
            return COBRE[0]
        t = 3 if v <= 1 and H > 3 else 1 if v >= H - 3 and H > 5 else 2
        col = COBRE[t]
        b = blot(u, v, seed + FACES.index(f)) if velho else 0
        if b:
            col = AZINHAVRE[min(2, (1 if t >= 2 else 0) + b - 1)]
        elif t == 2 and velho:  # malhas claras e escuras do cobre velho
            m = blot(u + 7, v + 11, seed + 3)
            col = COBRE[3] if m == 2 else COBRE[1] if blot(u + 19, v, seed + 5) == 2 else col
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


def aro(seed=0, cintas=(.16, .84)):
    """aro largo de cobre com presilhas."""
    base = cobre(seed, 0)

    def p(f, u, v, W, H):
        if f in ("up", "down"):
            return base(f, u, v, W, H)
        for c in cintas:
            d = u - int(c * W)
            if 0 <= d < 3:
                if v in (1, H - 2) and d == 1:
                    return FERRO[3]
                return (FERRO[2], FERRO[1], FERRO[0])[d]
        if v == 0:
            return COBRE[3]
        if v >= H - 1:
            return CONTORNO
        col = base(f, u, v, W, H)
        return COBRE[1] if v == H - 2 and col in COBRE else col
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


def parede(seed, x_int, y0, y1, cintas=(2, -4)):
    """painel cheio de cobre: duas tiras rebitadas, uma emenda e o azinhavre; por dentro, a penumbra."""
    fora = cobre(seed, velho=0)

    def escorrido(u, v, W, H):
        """faixas largas de largura 2 px que nascem em cima ou no meio e descem, de comprimentos diferentes."""
        c = u // 2
        sorte = D.rnd(c // 2, seed)
        ini = H * (0 if sorte < .55 else .45 * D.rnd(c, seed, 3))
        fim = ini + H * (.12 + .5 * D.rnd(c, seed, 5) * (1 if sorte > .25 else .3))
        if ini <= v // 2 * 2 < fim and D.rnd(c, seed, 7) < .72:
            return AZINHAVRE[2 if v < ini + 3 else 1 if D.rnd(c, v // 4, seed) < .65 else 0]
        m = blot(u + 7, v + 11, seed + 3)
        return COBRE[3] if m == 2 else COBRE[1] if blot(u + 19, v, seed + 5) == 2 else None

    def p(f, u, v, W, H):
        if f == "south":
            y = y1 - (v + .5) / H * (y1 - y0)
            return LIQ[elem(x_int + u * .5, y)][0]
        if f != "north":
            return COBRE[1]
        col = fora(f, u, v, W, H)
        if col == COBRE[2]:
            col = escorrido(u, v, W, H) or col
        for c in cintas:
            d = u - (c if c >= 0 else W + c)
            if 0 <= d < 2:
                if v % 5 == 2:
                    return COBRE[3]
                if v % 5 == 3:
                    return CONTORNO
                return COBRE[2 - d] if col in COBRE else col
            if d == 2:
                return COBRE[0]
        meio = int(H * .66)
        if v == meio:
            return COBRE[0]
        if v == meio + 1:
            return COBRE[3]
        if v in (2, meio - 2) and u % 5 == 2:
            return COBRE[3]
        if v in (3, meio - 1) and u % 5 == 2:
            return CONTORNO
        return col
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
            if w > 12:  # só o painel do fundo: um lume verde fraco, para o tanque não sumir de noite
                d = math.hypot(((u + .5) / W - .5) / .46, (alto - .46) / .5) + .07 * onda
                if d < .5:
                    return ((34, 62, 52), True)
                if d < .8:
                    return ((29, 51, 44), True)
                if d < 1.0 and (u + v) % 2 == 0:
                    return ((25, 43, 38), True)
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
    if abs(s) > 13.4:
        return False
    i = int((s + 15) // 1.5)
    top, bot = HOLE_TOP[i % len(HOLE_TOP)], HOLE_BOT[(i * 5 + 3) % len(HOLE_BOT)]
    k = max(0.0, abs(s) - 9.0)  # fecha para os lados
    return bot - .4 + k * 1.1 < y < top - .6 - k * .9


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
    """névoa pálida: liso, sombra só nas bordas e um degradê que some para baixo."""
    def p(f, u, v, W, H):
        if f == "down":
            return PELE[0]
        if f == "up":
            return PELE[2 - sombra]
        t = 2
        if W > 2 and u in (0, W - 1):
            t = 1
        if H > 6 and v >= H * .7:
            t = 1 if (u + v + seed) % 3 else t
        cor = PELE[max(0, t - sombra)]
        return lume(cor, .72) if f == "north" else cor
    return p


def lume(cor, k):
    """pixel que acende de leve: a cor de dia e a cor (mais fraca) do passe emissivo."""
    return cor, tuple(round(c * k) for c in cor)


def mao(f, u, v, W, H):
    """mão espalmada: três frestas entre os dedos."""
    if f in ("north", "south") and v < H * .42 and u in (W // 4, W // 2, 3 * W // 4):
        return None
    return lume(PELE[3], .72) if f == "north" else PELE[2]


def _rosto(olhar):
    """18 x 26: dois buracos escuros caídos para fora e a boca aberta."""
    g = [list("2" * 18) for _ in range(26)]

    def px(x, y, c="k"):
        g[y][x] = c
        g[y][17 - x] = c  # espelho

    def linha(y, x0, x1, c="k"):
        for x in range(x0, x1 + 1):
            px(x, y, c)
    for y in range(26):
        px(0, y, "1")
    linha(0, 0, 8, "3")
    if olhar == "fech":
        for x, y in ((7, 10), (6, 10), (5, 11), (4, 11), (3, 12), (2, 12)):
            px(x, y)
            px(x, y + 1, "1")
        linha(20, 7, 8, "d")
    else:
        aberto = olhar == "para"
        olho = {8: (5, 7), 9: (3, 7), 10: (2, 7), 11: (2, 6), 12: (2, 4), 13: (2, 3)}
        if aberto:
            olho = {7: (5, 7), 8: (3, 7), 9: (2, 7), 10: (2, 7), 11: (2, 7), 12: (2, 6), 13: (2, 5), 14: (2, 3)}
        for y, (a, b) in olho.items():
            linha(y, a, b)
            px(a - 1, y, "1")
        linha(max(olho) + 1, 2, 4, "1")
        boca = {17: (7, 8), 18: (6, 8), 19: (6, 8), 20: (6, 8), 21: (6, 8), 22: (7, 8)}
        if aberto:
            boca = {15: (8, 8), 16: (6, 8), 17: (5, 8), 18: (5, 8), 19: (5, 8), 20: (5, 8), 21: (5, 8), 22: (5, 8),
                    23: (6, 8), 24: (7, 8)}
        for y, (a, b) in boca.items():
            linha(y, a, b)
            px(a - 1, y, "d")
    return ["".join(r) for r in g]


PAL_ROSTO = {"1": PELE[1], "2": PELE[2], "3": PELE[3], "k": hexc("0a1214"), "d": hexc("47605f")}


def rosto(olhar, placa=False):
    rows = _rosto(olhar)
    pl = pele()

    def p(f, u, v, W, H):
        if f == "north":
            return lume(PAL_ROSTO[rows[min(25, v * 26 // H)][min(17, u * 18 // W)]], .72)
        if placa:
            return PELE[1]
        return pl(f, u, v, W, H)
    return p


def cano(r, seed=0, quente=True):
    """segmento de mangueira: luz de um lado, sombra do outro e manchas compridas."""
    def p(f, u, v, W, H):
        if f == "up":
            return r[3]
        if f == "down":
            return r[0]
        col = r[3 if u == 0 else 1 if u == W - 1 else 2]
        if quente and r is COBRE:
            b = blot(u * 2 + seed, v, seed + 9)
            if b:
                col = AZINHAVRE[b - 1]
        el = elem(u + seed, v * .5 + seed)
        if el == 1 and (u * 3 + v * 5 + seed) % 23 == 0:
            return (LIQ[1][3], True)
        if el == 2 and blot(u * 5 + seed * 3, v * 3, seed + 3) == 2:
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
    base = cobre(seed, 0, velho=.8)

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
A = 7.6  # meia largura do tanque (base quadrada)
R = 8.25  # meia largura dos aros
Y0, Y1 = 23.2, 41.4  # vidro / painéis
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


MAO = (1.7, 24.4, -.2)  # pulso direito em repouso


class Exp(K.Rig):
    def B(self, osso, nome, x0, x1, y0, y1, z0, z1, tinta, rot=None, piv=None, ppu=None):
        self.box(osso, nome, (x0, y0, z0), (x1, y1, z1), tinta, rot, piv)
        if ppu:
            self.cubes[-1]["ppu"] = ppu

    def face(self, osso, nome, az, apo, x0, x1, y0, y1, esp, tinta, ppu=None):
        """caixa sobre uma face do prisma (az 0 = frente, 180 = costas, +90 = viewer à direita; aí o +x
        local aponta para a frente, e em -90 para trás)."""
        self.B(osso, nome, x0, x1, y0, y1, -apo, -apo + esp, tinta, (0, az, 0) if az else None,
               (0, 0, 0) if az else None, ppu)


def modelo():
    m = Exp(STEM)
    m.bone("root", None, (0, 0, 0))
    m.bone("pelve", "root", (0, 18.4, 0))
    m.bone("tanque", "pelve", (0, 19.5, 0), rest=(-5.5, 0, 0))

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

    # ------------------------------------------------ bacia, base e tampa em dois degraus, aros largos
    m.B("pelve", "bacia", -5.6, 5.6, 16.6, 19.0, -3.2, 3.8, cobre(2, 4))
    m.B("tanque", "base0", -6.8, 6.8, 18.4, 20.0, -6.8, 6.8, cobre(5, 0))
    m.B("tanque", "base1", -7.8, 7.8, 19.8, 21.4, -7.8, 7.8, cobre(9, 6))
    for k, (az, meia) in enumerate(((0, R), (90, R - 1.8), (180, R), (-90, R - 1.8))):
        m.face("tanque", f"aro_b{k}", az, R, -meia, meia, 21.2, 23.4, 1.8, aro(k))
        m.face("tanque", f"aro_t{k}", az, R, -meia, meia, 41.2, 43.2, 1.8, aro(k + 3))
    m.B("tanque", "tampo", -7.8, 7.8, 43.0, 44.6, -7.8, 7.8, cobre(8, 0))
    m.B("tanque", "topo", -6.8, 6.8, 44.4, 46.0, -6.8, 6.8, cobre(12, 5))

    # ------------------------------------------------ painéis, fundo aceso e vidro
    m.face("tanque", "chapa0", 180, A, -A, A, Y0, Y1, .7, parede(31, 0, Y0, Y1))
    m.face("tanque", "chapa_l0", 90, A, -A, 0, Y0, Y1, .7, parede(40, 20, Y0, Y1, (2,)))
    m.face("tanque", "chapa_l1", -90, A, 0, A, Y0, Y1, .7, parede(47, 26, Y0, Y1, (-4,)))
    for k, (az, x0, x1) in enumerate(((180, -A + .1, A - .1), (90, -A, 0), (-90, 0, A))):
        m.bone(f"luz_{k}", "tanque", (0, Y0, 0))
        m.face(f"luz_{k}", f"fundo{k}", az, A - .72, x0, x1, Y0, Y1 - .2, .1,
               fundo_luz(-az / 90 * 2 * A + (x0 + x1) / 2, x1 - x0, Y0, Y1 - .2))
    for nome, az, x0, x1 in (("f", 0, -A, A), ("ld", 90, 0, A), ("le", -90, -A, 0)):
        m.bone(f"vidro_{nome}", "tanque", (0, Y0, 0))
        m.face(f"vidro_{nome}", f"vidro_{nome}", az, A - .05, x0, x1, Y0, Y1, .1,
               vidro(-az / 90 * 2 * A + (x0 + x1) / 2, x1 - x0, Y0, Y1))
    m.bone("vidro_liq", "tanque", (0, Y0, 0))
    m.B("vidro_liq", "liquido", -6.6, 6.6, Y0, 26.6, -6.7, -6.6, liquido(Y0, 26.6))
    m.B("tanque", "chao_tanque", -6.8, 6.8, 22.8, 23.4, -6.8, 6.8, lambda f, u, v, W, H: LIQ[elem(u * .5, v * .5)][1])
    # quinas
    for k, (sx, sz) in enumerate(((1, -1), (-1, -1), (1, 1), (-1, 1))):
        d = .9 if sz < 0 else 1.6
        x, z = sorted((sx * (A - d), sx * (A + .25))), sorted((sz * (A - d), sz * (A + .25)))
        m.B("tanque", f"montante{k}", x[0], x[1], Y0 - .1, Y1 + .1, z[0], z[1], cobre(50 + k, 6))
    # tubuladura das saídas e alças
    m.B("tanque", "colar_saida", -3.6, 3.6, 27.8, 33.2, 7.5, 8.5, cobre(61, 3))
    m.B("tanque", "colar_baixo", -4.9, 5.0, 24.2, 25.6, 7.4, 8.2, cobre(66, 3))
    for s, n in ((1, "d"), (-1, "e")):
        x = s * 7.6
        for k, (y0, y1, z0, z1, fora) in enumerate(((27.4, 33.0, 2.6, 3.6, 1.2), (32.2, 33.2, 2.6, 3.6, .9),
                                                    (27.2, 28.2, 2.6, 3.6, .9))):
            a, b = (.55, fora) if k == 0 else (-.1, fora)
            m.B("tanque", f"alca_{n}{k}", *sorted((x + a * s, x + b * s)), y0, y1, z0, z1, ferro(9 + k, 0))

    # ------------------------------------------------ a figura
    m.bone("figura", "tanque", (0, 23.8, 2.4))
    m.bone("tronco", "figura", (0, 24.6, 2.4), rest=(-22, 0, 0))
    m.B("figura", "veste", -2.3, 2.3, 23.2, 26.0, .6, 4.0, pele(1, 1))
    m.B("tronco", "peito", -1.75, 1.75, 24.8, 29.4, 1.1, 3.5, pele(2))
    m.B("tronco", "pescoco", -1.05, 1.05, 29.0, 32.8, 1.4, 3.1, pele(4))
    m.bone("cabeca", "tronco", (0, 32.2, 2.2))
    zf = 0.0
    m.B("cabeca", "cranio", -2.15, 2.15, 31.8, 38.2, zf, 3.6, rosto("baixo"), ppu=4)
    m.B("cabeca", "coroa", -2.42, 2.42, 36.5, 38.45, zf + .2, 3.75, pele(6))
    m.bone("olhos_para", "cabeca", (0, 35.6, 1.8))
    m.B("olhos_para", "rosto_para", -2.12, 2.12, 31.85, 38.15, zf + 1.9, zf + 2.0, rosto("para", True), ppu=4)
    m.bone("olhos_fech", "cabeca", (0, 35.6, 1.8))
    m.B("olhos_fech", "rosto_fech", -2.12, 2.12, 31.85, 38.15, zf + 2.4, zf + 2.5, rosto("fech", True), ppu=4)
    for s, n in ((1, "d"), (-1, "e")):
        sh, el, ha = (s * 1.4, 28.4, 2.3), (s * 2.5, 24.6, 3.2), (s * MAO[0], MAO[1], MAO[2])
        br, ab, mo = f"braco_{n}", f"antebraco_{n}", f"mao_{n}"
        m.bone(br, "tronco", sh, tip=el)
        m.bone(ab, br, el, tip=ha)
        m.seg(br, f"braco_{n}", sh, el, 1.05, 1.05, pele(5 + s), .3)
        m.seg(ab, f"antebraco_{n}", el, ha, .95, .95, pele(7 + s), .25)
        m.bone(mo, ab, ha)
        m.B(mo, f"palma_{n}", ha[0] - 1.25, ha[0] + 1.25, ha[1] - 1.2, ha[1] + 1.7, ha[2] - .25, ha[2] + .2, mao, ppu=4)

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
                e = w / 2 + .15
                m.B(b, f"luva_{b}", x - e, x + e, y - 1.0, y - .2, z - e, z + e, anel(r))
            if i == 4:
                e = w / 2 + .12
                m.B(b, f"bico_{b}", x - e, x + e, y - L - .4, y - L + 1.0, z - e, z + e, boca)

    # ------------------------------------------------ fogo
    for k, (x, y, z, w, alt, az) in enumerate((
            (-4.4, 24.0, -8.95, 4.2, 9.0, 0), (3.8, 23.6, -9.05, 4.6, 7.4, 0), (.2, 23.4, -9.2, 3.2, 5.0, 0),
            (-8.5, 30.0, -8.5, 3.4, 8.0, 45), (8.5, 27.0, -8.5, 3.6, 9.6, -45), (2.2, 40.0, -9.0, 4.0, 7.6, 0),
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
    cristais = (((-3.4, 24.0, -7.6), (30, 0, -20), 3.6, 7.4), ((.4, 23.6, -8.0), (38, 0, 4), 3.0, 5.6),
                ((3.8, 23.8, -7.4), (24, 0, 26), 3.8, 8.6), ((8.1, 28.0, -5.6), (8, 0, -44), 2.8, 6.0),
                ((-8.1, 31.0, -5.2), (6, 0, 48), 3.0, 6.4), ((-7.4, 23.6, -7.0), (20, 0, 38), 2.6, 5.4),
                ((4.0, 43.6, 1.0), (-8, 0, -28), 2.6, 5.0))
    for k, ((x, y, z), rot, w, alt) in enumerate(cristais):
        b = f"gelo_{'a' if k % 2 == 0 else 'b'}{k}"
        m.bone(b, "tanque", (x, y, z))
        m.B(b, f"cristal{k}", x - w, x + w, y, y + alt * 1.15, z - .05, z + .05, cristal(k),
            (-rot[0], rot[1], rot[2]), (x, y, z))
    m.bone("gelo_a_pingo", "tanque", (0, 21, 0))
    for k, (az, x0, x1) in enumerate(((0, -R, -1.0), (0, 1.0, R), (90, -R, R - 2), (-90, -R + 2, R), (180, -4.0, 4.0))):
        m.face("gelo_a_pingo", f"pingo{k}", az, R + .2, x0, x1, 17.0, 21.4, .1, pingente(k * 3))
    m.face("gelo_a_pingo", "pingo5", 0, R - .5, -5.0, 5.0, 38.0, 41.3, .1, pingente(16))
    m.bone("gelo_a_neve", "tanque", (0, 46, 0))
    m.B("gelo_a_neve", "neve_topo", -6.4, 6.4, 44.6, 46.35, -6.5, 2.0, neve(1))
    m.B("gelo_a_neve", "neve_aro", -3.3, 3.3, 41.0, 43.0, -8.85, -8.75, neve(5))

    # ------------------------------------------------ raio
    for k, (x, y, z, w, alt, rz, az) in enumerate((
            (-4.0, 28.0, -9.4, 5.0, 13.0, 24, 0), (4.6, 24.0, -9.3, 4.4, 12.0, -30, 0),
            (.8, 39.0, -9.5, 4.0, 9.0, 62, 0), (-9.6, 33.0, -4.0, 4.0, 11.0, -18, 90),
            (9.6, 25.0, -3.6, 4.4, 12.0, 22, -90), (3.0, 45.0, -2.0, 4.0, 7.0, -40, 20))):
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
        m.face(b, b, az, apo, x0, x1, y0, y1, .1, trinca(linhas, seed))

    g, r = A + .15, R + .08
    t("a", 1, 90, g, 0, A, 23.9, 32.0, [[(.1, 1), (.3, .72), (.22, .5), (.5, .3), (.46, .05)],
                                        [(.3, .72), (.62, .6), (.9, .66)]], 1)
    t("b", 1, 0, g, -A, A, 37.8, 41.2, [[(.95, 0), (.74, .34), (.8, .6), (.5, .8), (.44, 1)], [(.74, .34), (.56, .2)]], 2)
    t("c", 1, -90, g, -A, 0, 33.0, 40.0, [[(.8, 0), (.55, .25), (.68, .45), (.35, .62), (.44, .9)]], 3)
    t("a", 2, -90, g + .05, -A, 0, 23.9, 33.0, [[(.9, 1), (.64, .7), (.74, .45), (.4, .3), (.52, 0)],
                                             [(.64, .7), (.2, .64), (.05, .4)], [(.4, .3), (.05, .14)]], 4)
    t("b", 2, 0, r, -R, 0, 21.3, 28.4, [[(.55, 1), (.4, .7), (.56, .45), (.3, .25), (.34, 0)],
                                        [(.56, .45), (.85, .3), (.95, .05)]], 5)
    t("c", 2, 0, r, .5, R, 37.4, 43.1, [[(.1, 1), (.34, .66), (.28, .4), (.62, .2), (.6, 0)],
                                        [(.34, .66), (.75, .72), (.95, .5)]], 6)
    t("d", 2, 90, g + .05, -A, 0, 27.0, 40.0, [[(0, .1), (.4, .26), (.28, .44), (.66, .56), (.5, .8), (.8, 1)],
                                            [(.4, .26), (.9, .2)], [(.66, .56), (1, .66)]], 7)
    t("e", 2, -90, g, 0, A, 25.0, 38.0, [[(1, .15), (.6, .3), (.72, .5), (.3, .66), (.44, .95)], [(.6, .3), (.1, .22)]], 8)
    t("f", 2, 180, g, -A, A, 31.0, 40.0, [[(.1, 0), (.36, .3), (.3, .56), (.66, .7), (.6, 1)], [(.66, .7), (1, .6)]], 9)
    return m


# ================================================================ pose
def V(*a):
    return list(a)


BASE = dict(px=0.0, py=0.0, pz=0.0, tr=V(0, 0, 0), rf=V(0, 0, 0), lf=V(0, 0, 0), rfp=0.0, lfp=0.0,
            rk=V(.35, 0, -1), lk=V(-.35, 0, -1), fig=V(0, 0, 0), figp=V(0, 0, 0), head=V(-13, 14, -16),
            md=V(1.7, 24.4, -.2), me=V(-1.7, 24.4, -.2), olho=0.0, luz=1.0, fogo=1.0,
            mang=0.0, onda=1.0, arrasta=0.0, tampa=0.0)


def tk(keys, t, base=BASE):
    return K.track(base, keys, t)


def q_idle(t):
    k = TAU * t / DURA["idle"]
    r, r2 = math.sin(k), math.sin(k - 1.1)
    return dict(BASE, py=-.45 * (1 - math.cos(2 * k)) / 2, tr=V(.9 * r, 1.2 * math.sin(k + .8), .8 * r2),
                figp=V(.35 * r2, .5 * math.sin(2 * k), 0), fig=V(0, 0, 2.4 * r2),
                head=V(-13 + 2.5 * math.sin(2 * k - .7), 14 + 4 * r2, -16 + 2 * r),
                md=V(1.7 + .2 * r, 24.4 + .3 * r2, -.2), me=V(-1.7 + .2 * r, 24.4 - .3 * r2, -.2), onda=1.0)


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
                figp=V(.7 * math.sin(k - .6), 0, 0), head=V(-15 - 3 * b, 8, -12 + 5 * math.sin(k - .9)),
                md=V(1.7, 24.5 + .4 * b, -.4), me=V(-1.7, 24.5 - .4 * b, -.4), arrasta=2.5 + b, onda=1.6)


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
                figp=V(.3 * a, -.6, 1.0), head=V(-20 + 4 * a, 6 * b, -12), md=V(3.0, 25.0, -5.6),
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
                lf=V(-1.6, 0, 3.0), rk=V(.9, .1, -.8), lk=V(-.6, 0, -1), head=V(24 + 1.5 * r, 0, 5 + 2 * a),
                fig=V(7, 0, -3), figp=V(0, .2 * r, -.8), olho=1.0, md=V(2.6, 24.6 + .4 * r, -2.0),
                me=V(-3.2, 28.6 + .4 * r, -7.1), onda=.5)


def q_luta(t):
    """a figura espalma as duas mãos no vidro e bate; o corpo trava torto e treme."""
    pega = dict(tr=V(4, 8, -5), fig=V(12, 0, 0), figp=V(0, .5, -2.2), head=V(8, -6, 6), md=V(4.2, 31.0, -7.2),
                me=V(-4.2, 30.0, -7.2), olho=1.0, py=-1.4, onda=0.0)
    solta = dict(pega, figp=V(0, 0, -1.0), fig=V(2, 0, 4), head=V(-4, 12, -10), md=V(4.2, 29.6, -6.0),
                 me=V(-4.2, 30.0, -7.2))
    bate = dict(pega, figp=V(0, .8, -2.8), head=V(12, 4, 8), md=V(4.4, 32.4, -7.2), me=V(-4.4, 32.0, -7.2),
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
               md=V(3.0, 30.0, -7.2))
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
    pose["cabeca"] = {"r": [q["head"][0] + 14, q["head"][1], q["head"][2]]}
    for n, s, alvo in (("d", 1, q["md"]), ("e", -1, q["me"])):
        br, ab = f"braco_{n}", f"antebraco_{n}"
        sh, el = m.bones[br]["pivot"], m.bones[ab]["pivot"]
        ha = (s * MAO[0], MAO[1], MAO[2])
        alvo = [max(-5.8, min(5.8, alvo[0])), min(38.5, alvo[1]), max(-6.9, alvo[2])]  # para no vidro
        # alvo dado no espaço da figura: traz para o do tronco
        R = D.euler([a + b for a, b in zip(m.bones["tronco"]["rest"], q["fig"])])
        piv = m.bones["tronco"]["pivot"]
        al = [a + b for a, b in zip(piv, mv(mt(R), [alvo[i] - q["figp"][i] - piv[i] for i in range(3)]))]
        K.two_bone(m, pose, prev, br, ab, sh, al, (s * 1.0, -.4, .6), el, list(ha),
                   K.rest_pole(sh, el, ha))
        wd = mundo(m, pose)
        K.set_rot(m, pose, f"mao_{n}", mmul(mt(wd[ab][0]), wd["tanque"][0]), prev)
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
                    aceso = None
                    if len(col) == 2:  # (cor, True) ou (cor, cor do brilho)
                        col, aceso = col
                        aceso = col if aceso is True else aceso
                    if len(col) == 3:
                        col = tuple(col) + (255,)
                    cp[x + u, y + v] = col
                    if aceso:
                        gp[x + u, y + v] = tuple(aceso[:3]) + (col[3],)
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
