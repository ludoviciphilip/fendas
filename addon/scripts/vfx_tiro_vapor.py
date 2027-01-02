"""Efeitos das técnicas de tiro, equipe vapor (classes/tiro_vapor.ts). Chamado pelo gen_vfx.py.
Os desenhos do que sai da arma (carga, boca, válvulas, jato, cabos) são usados pelo art/armas/tiro_fp_vapor.py, que os prende
aos ossos. Todo nome começa com `tv_`. Steampunk sóbrio: latão, cobre, vapor em tiras finas, faísca âmbar; azul só na bobina.
Pixels duros; o MER sai de `mer()`: a faísca acende, o metal acende pouco e o vapor quase nada (cor + brilho no Vibrant Visuals).
16 px = 1 bloco; a frente da entidade é -Z, e nos `longo` o osso `deita` faz o +y apontar para a frente."""
import math

import numpy as np
from PIL import Image, ImageDraw

PREFIXO = "tv_"
EFEITOS: dict = {}


def cor(s, a=255):
    return tuple(int(s[i:i + 2], 16) for i in (0, 2, 4)) + (a,)


LATAO = [cor(c) for c in ("ffe6a0", "e0b050", "b07c30", "7a4e1c", "4a2e10")]
COBRE = [cor(c) for c in ("f4b080", "cc7444", "9a4c28", "66301a", "3c1c10")]
FAISCA = [cor(c) for c in ("fff0b4", "ffc648", "ff8a1e", "c8500c", "7a2c06")]
LATAO_FOSCO = [LATAO[1], LATAO[2], LATAO[2], LATAO[3], LATAO[4]]
VAPOR = [cor(c) for c in ("d6d0c2", "b3ac9e", "8f897d", "6c675f")]
AZUL = [cor(c) for c in ("d4efff", "7cc6ff", "3a86ee", "2450b8", "162a6e")]
ACO = [cor(c) for c in ("c4ccce", "8d979b", "626c72", "3e464c")]
MORNO = [cor(c) for c in ("e4d8c2", "c6b89e", "a2957f")]  # vapor de escaldo
FULIGEM = cor("3a322c")

# brilho (verde do MER), metal e aspereza por cor; o que não está aqui é faísca e acende por inteiro
_MER = {}
for _pal, _m in ((VAPOR, (0, 45, 255)), (MORNO, (0, 60, 255)), ([FULIGEM], (0, 0, 255)), (ACO, (90, 50, 150)), (LATAO, (110, 75, 140)), (COBRE, (100, 60, 150))):
    for _c in _pal:
        _MER[_c[:3]] = _m
for _c, _g in ((COBRE[0], 220), (COBRE[1], 150), (LATAO[0], 220), (LATAO[1], 160), (LATAO[2], 100)):
    _MER[_c[:3]] = (_MER[_c[:3]][0], _g, _MER[_c[:3]][2])


def mer(img):
    a = np.asarray(img.convert("RGBA"))
    out = np.zeros(a.shape[:2] + (3,), np.uint8)
    out[...] = (0, 255, 255)
    for c, m in _MER.items():
        out[(a[..., :3] == c).all(-1)] = m
    out[a[..., 3] == 0] = (0, 0, 255)
    return Image.fromarray(out)


def tela(w, h):
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    return im, ImageDraw.Draw(im)


def vazio(w, h):
    return tela(w, h)[0]


def ponto(d, x, y, c, r=0):
    d.rectangle((int(x - r), int(y - r), int(x + r), int(y + r)), fill=c)


def estrela(d, x, y, r, rng, pal=FAISCA, pontas=6):
    """estouro de faísca: raios curtos de 1 px, miolo da cor (nunca branco)"""
    for i in range(pontas):
        a = 2 * math.pi * (i + rng.random() * .7) / pontas
        l = r * (.55 + .6 * rng.random())
        d.line((x, y, x + math.cos(a) * l, y + math.sin(a) * l), fill=pal[2])
        d.line((x, y, x + math.cos(a) * l * .5, y + math.sin(a) * l * .5), fill=pal[1])
        ponto(d, x + math.cos(a) * l * 1.15, y + math.sin(a) * l * 1.15, pal[3])
    if r > 2:
        ponto(d, x, y, pal[0], 1)


def fiapo(d, pts, c, rng, falha=.2, larg=1):
    """tira de vapor: segmentos finos com falhas, para nunca virar bola nem parede"""
    for p, q in zip(pts, pts[1:]):
        if rng.random() > falha:
            d.line((*p, *q), fill=c, width=larg)


def arco(d, a, b, rng, desvio, cores=(AZUL[3], AZUL[1]), n=5, larg=3):
    """arco elétrico desenhado: linha quebrada com contorno azul fundo e miolo claro"""
    v = (b[0] - a[0], b[1] - a[1])
    l = math.hypot(*v) or 1
    nx, ny = -v[1] / l, v[0] / l
    pts = [a]
    for i in range(1, n):
        k = rng.uniform(-desvio, desvio)
        pts.append((a[0] + v[0] * i / n + nx * k, a[1] + v[1] * i / n + ny * k))
    pts.append(b)
    if larg > 1:
        d.line(pts, fill=cores[0], width=larg)
    d.line(pts, fill=cores[1], width=max(1, larg - 2))
    return pts


def garra(d, cx, cy, a, r, comp, pal=LATAO):
    """presa de latão apontando para o centro, no ângulo `a`, com a ponta a `r` px dele"""
    c, s = math.cos(a), math.sin(a)
    ponta = (cx + c * r, cy + s * r)
    base = (cx + c * (r + comp), cy + s * (r + comp))
    d.polygon([ponta, (base[0] - s * 2.4, base[1] + c * 2.4), (base[0] + s * 2.4, base[1] - c * 2.4)], fill=pal[2], outline=pal[4])
    d.line((*ponta, *base), fill=pal[0])
    ponto(d, base[0], base[1], pal[1], 1)


# ------------------------------------------------------------------ presos à arma: Bobina Presa
def aro_carga():
    """aro de cobre (visto de frente) que corre pelo cano, com três dentes de latão e faísca azul"""
    qs = []
    for k in range(6):
        rng = np.random.default_rng(600 + k)
        im, d = tela(16, 16)
        d.ellipse((2, 2, 13, 13), outline=COBRE[3], width=2)
        d.arc((2, 2, 13, 13), 180 + k * 60, 300 + k * 60, fill=COBRE[0], width=1)
        for i in range(3):
            a = i * 2.094 + k * .5
            ponto(d, 7.5 + math.cos(a) * 6, 7.5 + math.sin(a) * 6, LATAO[1])
        for i in range(2):
            a = rng.uniform(0, 7)
            arco(d, (7.5 + math.cos(a) * 5, 7.5 + math.sin(a) * 5), (7.5 + math.cos(a) * 8, 7.5 + math.sin(a) * 8), rng, 2, n=3, larg=1)
        qs.append(im)
    return qs


def arcos_cano():
    """arcos que rastejam pela bobina do rifle antes do disparo"""
    qs = []
    for k in range(6):
        rng = np.random.default_rng(620 + k)
        im, d = tela(16, 32)
        for s in (-1, 1):
            y0 = 30 - (k * 5 + (s + 1) * 4) % 24
            arco(d, (8 + s * 2, y0), (8 + s * rng.uniform(2, 5), y0 - rng.uniform(7, 12)), rng, 2.5, n=4, larg=1)
            ponto(d, 8 + s * 2, y0, AZUL[0])
        qs.append(im)
    return qs


def boca_bobina():
    """atlas 48x64: forquilha de arcos para a frente (0..32) e hexágono de fio que se abre (32..48)"""
    qs = []
    for k in range(5):
        rng = np.random.default_rng(640 + k)
        im, d = tela(48, 64)
        t = k / 4
        if k < 4:
            for s in (-1, 0, 1):
                fim = (16 + s * (7 + 6 * t) + rng.uniform(-2, 2), 56 - (26 + 22 * t) + abs(s) * 8)
                arco(d, (16 + s * 2, 56 - 22 * t * t), fim, rng, 3.5, larg=3 if k < 2 else 1)
                ponto(d, fim[0], fim[1], AZUL[0] if k < 2 else AZUL[2])
        estrela(d, 16, 56, (7, 5, 3, 2, 1)[k], rng, pal=AZUL, pontas=5)
        r = (3, 5, 6.5, 7.3, 7.6)[k]
        pts = [(40 + math.cos(i * math.pi / 3 + .3) * r, 8 + math.sin(i * math.pi / 3 + .3) * r) for i in range(7)]
        for i, (p, q) in enumerate(zip(pts, pts[1:])):
            if k < 3 or i % 2 == 0:
                d.line((*p, *q), fill=COBRE[1] if k < 3 else COBRE[3])
                ponto(d, p[0], p[1], AZUL[1] if k < 3 else AZUL[3])
        qs.append(im)
    return qs + [vazio(48, 64)]


# ------------------------------------------------------------------ presos à arma: Caldeira no Vermelho
def calor():
    """tinta do metal por cima dos canos: cobre, vermelho, laranja. Quadro 0 vazio; as cintas ficam sempre mais quentes"""
    tons = [None, (COBRE[2], COBRE[1]), (cor("8e2a14"), COBRE[2]), (cor("c22c10"), cor("8e2a14")), (cor("e0480e"), cor("a8240e")), (cor("f86a14"), cor("c22c10")), (FAISCA[2], cor("e0480e"))]
    qs = []
    for k, tom in enumerate(tons):
        im, d = tela(8, 16)
        if tom:
            rng = np.random.default_rng(660 + k)
            cheio = min(.82, .34 + k * .09)
            for y in range(16):
                for x in range(8):
                    # a ponta (alto do quadro) esquenta primeiro
                    # frestas escuras de 1 px a cada quatro: o metal continua com forma
                    if x % 4 != 3 and rng.random() < cheio - y / 16 * max(0.0, .75 - k * .13):
                        d.point((x, y), fill=tom[0] if x % 4 == 1 else tom[1])
        qs.append(im)
    return qs


def valvula():
    """sopro de válvula para o lado (o eixo do osso é a válvula, embaixo): dois fios que saem e se desfazem"""
    qs = []
    for k in range(6):
        rng = np.random.default_rng(680 + k)
        im, d = tela(16, 32)
        t = k / 5
        d.rectangle((6, 29, 9, 31), fill=LATAO[2])
        d.line((6, 29, 9, 29), fill=LATAO[0])
        if k < 5:
            for s in (-1, 1):
                pts = [(8 + s * (1 + 5 * (i / 6) ** 1.3 * (.4 + t)) + math.sin(i * 1.9 + k + s) * .9, 28 - i * (1.5 + 2.6 * t)) for i in range(7)]
                fiapo(d, pts[int(k * .9):], VAPOR[min(3, k // 2 + (s > 0))], rng, .12 + .3 * t, 1)
        if k < 2:
            estrela(d, 8, 28, 3 - k, rng)
        qs.append(im)
    return qs + [vazio(16, 32)]


def boca(rubra):
    """atlas 48x64: tira para a frente (0..32) e flor de quatro pétalas de topo (32..48 x 0..16)"""
    qs = []
    for k in range(5):
        rng = np.random.default_rng(700 + k + 40 * rubra)
        im, d = tela(48, 64)
        t = k / 4
        h = (22, 18, 13, 8, 4)[k] + 6 * rubra * (k < 3)
        if k < 3:
            d.polygon([(13, 55), (16, 56 - h), (19, 55)], fill=FAISCA[3 if rubra else 2])
            d.line((16, 55, 16, 56 - h * .6), fill=FAISCA[1], width=1)
        estrela(d, 16, 56, (9, 7, 5, 3, 2)[k], rng, pontas=4 + 2 * rubra)
        r = (7.5, 6.5, 4.5, 3, 2)[k]
        for i in range(4):
            a = i * math.pi / 2 + (.78 if rubra else 0) + k * .15
            d.polygon([(40 + math.cos(a) * r, 8 + math.sin(a) * r), (40 + math.cos(a + 1.1) * 1.8, 8 + math.sin(a + 1.1) * 1.8),
                       (40 + math.cos(a - 1.1) * 1.8, 8 + math.sin(a - 1.1) * 1.8)], fill=FAISCA[min(4, 2 + k // 2 + rubra)])
        ponto(d, 40, 8, LATAO[0] if k < 3 else LATAO[3], 1)
        for s in (-1, 1):
            pts = [(16 + s * (2 + 11 * (i / 7) ** 1.4 * (.5 + t)) + math.sin(i * 1.7 + k * 2 + s) * 1.4, 56 - i * (3 + 4.5 * t)) for i in range(8)]
            fiapo(d, pts[int(k * 1.4):], VAPOR[min(3, 1 + k // 2)], rng, .12 + .18 * t, 2 if k < 2 else 1)
        for i in range(5 + 5 * rubra):
            x, y = 16 + rng.uniform(-9, 9), 56 - rng.uniform(6, 20 + 34 * t)
            d.line((x, y, x + (x - 16) * .15, y - 3), fill=FAISCA[2 + int(rng.random() * (3 if rubra else 2))])
        qs.append(im)
    return qs + [vazio(48, 64)]


def jato():
    """atlas 48x128, o cano embaixo. Três camadas: fuligem por fora, vapor no meio, línguas de brasa junto da boca.
    O miolo fica aberto depois do primeiro terço, para a mira e o inimigo continuarem à vista"""
    qs = []
    for k in range(9):
        rng = np.random.default_rng(810 + k)
        base = np.random.default_rng(809)
        im, d = tela(48, 128)
        t = k / 8
        ate, de = min(1.0, .35 + t * 1.6), max(0.0, t * 1.5 - .5)

        def fio(lado, fase, abre0, abre1, c, larg, falha):
            pts = []
            for i in range(25):
                u = i / 24
                if de <= u <= ate:
                    pts.append((24 + lado * (abre0 + abre1 * u) + math.sin(u * 14 - k * 1.9 + fase) * (.6 + 1.8 * u), 126 - u * 122))
            fiapo(d, pts, c, rng, falha, larg)

        for s in (-1, 1):
            for j in range(3):  # de fora para dentro
                fase = base.uniform(0, 7)
                fio(s * (1 - .03 * j), fase, 3.5, 17 + j, FULIGEM if j == 2 else VAPOR[3], 2 if k < 4 else 1, .2 + .5 * t * t)
            for j in range(3):
                fase = base.uniform(0, 7)
                fio(s * (.8 - .2 * j), fase, 2.0, 15, VAPOR[j % 2], 2 if k < 5 and j < 2 else 1, .16 + .55 * t * t)
        # brasa: línguas curtas no começo
        if k < 6:
            for s in (-1, 0, 1):
                alto = (26, 38, 36, 28, 20, 12)[k] - 8 * abs(s)
                y0 = 126 - de * 110
                d.polygon([(24 + s * 3 - 2, y0), (24 + s * 8, y0 - alto), (24 + s * 3 + 2, y0)], fill=FAISCA[3 if s else 2])
                d.line((24 + s * 3, y0, 24 + s * 6, y0 - alto * .6), fill=FAISCA[1])
        if k < 4:
            estrela(d, 24, 121, 8 - k, rng)
        for i in range(18):
            u = rng.uniform(de, ate)
            x, y = 24 + rng.choice((-1, 1)) * rng.uniform(.2, 1) * (2 + 17 * u), 126 - u * 122
            d.line((x, y, x, y - 3), fill=FAISCA[1 + int(u * 3)])
        qs.append(im)
    return qs + [vazio(48, 128)]


# ------------------------------------------------------------------ presos à arma: Três Passos
def pavio_boca():
    """atlas 16x16: o pavio chiando na boca do morteiro"""
    qs = []
    for k in range(6):
        rng = np.random.default_rng(720 + k)
        im, d = tela(16, 16)
        estrela(d, 8, 8, (4, 6, 5, 7, 4, 6)[k], rng, pontas=5)
        for i in range(3):
            x, y = 8 + rng.uniform(-6, 6), 8 + rng.uniform(-6, 6)
            ponto(d, x, y, FAISCA[2 + i % 2])
        qs.append(im)
    return qs


def boca_morteiro():
    """atlas 48x64: labareda curta e larga (0..32) e coroa de latão em estilhaços vista de frente (32..48)"""
    qs = []
    for k in range(5):
        rng = np.random.default_rng(740 + k)
        im, d = tela(48, 64)
        t = k / 4
        h = (24, 20, 14, 8, 3)[k]
        if k < 4:
            for s in (-1, 0, 1):
                d.polygon([(16 + s * 4 - 3, 55), (16 + s * (8 + 5 * t), 56 - h + 6 * abs(s)), (16 + s * 4 + 3, 55)], fill=FAISCA[3 if s else 2])
            d.line((16, 55, 16, 56 - h * .5), fill=FAISCA[1], width=2)
        for s in (-1, 1):
            pts = [(16 + s * (4 + 10 * (i / 6) * (.6 + t)) + math.sin(i + k) * 1.2, 55 - i * (1.6 + 2.4 * t)) for i in range(7)]
            fiapo(d, pts[int(k * 1.2):], VAPOR[min(3, k // 2 + 1)], rng, .1 + .2 * t, 2)
        r = (3, 5, 6.5, 7, 7.5)[k]
        for i in range(8):
            if k == 4 and i % 2:
                continue
            a = i * math.pi / 4 + k * .2
            x, y = 40 + math.cos(a) * r, 8 + math.sin(a) * r
            d.line((x, y, x - math.cos(a) * 2, y - math.sin(a) * 2), fill=LATAO[1 + (i + k) % 2])
            ponto(d, x, y, FAISCA[1] if k < 3 else FAISCA[3])
        qs.append(im)
    return qs + [vazio(48, 64)]


# ------------------------------------------------------------------ corrente de segmentos (raio, cabo, pavio)
def raios():
    qs = []
    for k in range(5):
        rng = np.random.default_rng(900 + k)
        im, d = tela(32, 16)
        pts = arco(d, (8, 0), (8, 15), rng, 6, n=5, larg=3)
        arco(d, (8, 0), (8, 15), rng, 4, cores=(AZUL[3], AZUL[3]), n=4, larg=1)
        if k < 3:
            a = pts[1 + k]
            d.line((*a, a[0] + rng.uniform(-6, 6), a[1] + 3), fill=AZUL[2])
            ponto(d, a[0], a[1], AZUL[0])
        if k >= 3:  # falha antes de sumir
            d.rectangle((0, 4 + k, 15, 7 + k), fill=(0, 0, 0, 0))
        qs.append(im)
    return qs + [vazio(32, 16)]


def cabos():
    """atlas 32x16: cabo trançado de cobre e aço (0..8) e gancho de três garras (16..32)"""
    qs = []
    for k in range(6):
        im, d = tela(32, 16)
        for y in range(16):
            f = (y + k * 2) % 8
            # duas pernas que se cruzam: uma de aço, outra de cobre; a de cima cobre a de baixo
            xa = 2 + (f if f < 4 else 7 - f)
            xb = 5 - (f if f < 4 else 7 - f)
            pernas = ((xb, COBRE), (xa, ACO)) if f < 4 else ((xa, ACO), (xb, COBRE))
            for x, pal in pernas:
                d.point((x, y), fill=pal[1 if pal is ACO else 2])
                d.point((x + 1, y), fill=pal[3])
            if (y + k * 3) % 16 == 0:
                d.point((3, y), fill=LATAO[0])
                d.point((4, y), fill=LATAO[1])
        # gancho de três garras
        d.line((24, 14, 24, 3), fill=ACO[1], width=2)
        d.line((24, 2, 24, 0), fill=LATAO[0])
        for s in (-1, 1):
            d.line((24, 5, 24 + s * 5, 7, 24 + s * 6, 11), fill=ACO[1], width=1)
            ponto(d, 24 + s * 6, 12, LATAO[0])
        d.rectangle((23, 9, 26, 12), fill=LATAO[2])
        d.line((23, 9, 26, 9), fill=LATAO[0])
        if k % 3 == 0:
            ponto(d, 24, 1, FAISCA[0], 1)
        qs.append(im)
    return qs


def pavio():
    """rastro de pavio: cordão chamuscado com brasa que vai esfriando e se parte (atlas 16x16)"""
    qs = []
    for k in range(8):
        im, d = tela(16, 16)
        base = np.random.default_rng(930)
        rng = np.random.default_rng(931 + k)
        t = k / 7
        for y in range(16):
            x = 7 + int(round(math.sin(y / 16 * 2 * math.pi) * 1.6))
            r = base.random()
            if r < t * t * .9 or (y + k) % 5 == 0:
                continue
            quente = FAISCA[min(4, 1 + int(t * 4) + (y % 3 == 0))]
            d.point((x, y), fill=quente if k < 5 or y % 4 == 0 else FULIGEM)
            d.point((x + 1, y), fill=FULIGEM)
            if k < 5 and rng.random() < .16:
                ponto(d, x + rng.choice((-4, -3, 3, 4)), y, FAISCA[2 + k // 3])
            if 2 <= k < 7 and base.random() < .25:
                d.point((x + 3 + k % 2, y), fill=VAPOR[2 + y % 2])
        qs.append(im)
    return qs + [vazio(16, 16)]


# ------------------------------------------------------------------ Bobina Presa: no mundo
def carretel():
    """atlas 32x48: carretel de cobre (0..16 x 0..16) e o fio em mola que ele deixa para trás (16..32 x 0..48)"""
    qs = []
    for k in range(6):
        im, d = tela(32, 48)
        d.rectangle((5, 3, 10, 12), fill=COBRE[2])
        for y in range(4, 12, 2):
            d.line((5, y, 10, y + 1), fill=COBRE[0 if (y // 2 + k) % 3 == 0 else 1])
        for y in (1, 12):
            d.rectangle((3, y, 12, y + 2), fill=LATAO[2])
            d.line((3, y, 12, y), fill=LATAO[0])
        rng = np.random.default_rng(950 + k)
        for s in (-1, 1):
            arco(d, (8 + s * 4, 7), (8 + s * 7, rng.integers(2, 13)), rng, 2, n=3, larg=1)
        # fio: o alto do retângulo fica junto do carretel
        for y in range(48):
            if y > 34 and (y + k) % 3 == 0:
                continue
            x = 24 + math.sin(y * .75 - k * 1.05) * (2.6 - y / 30)
            d.point((int(x), y), fill=COBRE[1 if y < 20 else 2])
            if y < 24:
                d.point((int(x) + 1, y), fill=COBRE[3])
        for i in range(2):
            y = (k * 9 + i * 21) % 36
            arco(d, (21, y), (27, y + 5), rng, 2, n=3, larg=1)
        qs.append(im)
    return qs


def bobina():
    """atlas 96x24: três fiadas (um aro cada) de fio de cobre em duas voltas com presilhas; o pulso sobe de aro em aro"""
    qs = []
    for k in range(9):
        rng = np.random.default_rng(960 + k)
        im, d = tela(96, 24)
        for fila in range(3):
            aceso = (k - fila * 3) % 9 in (0, 1)
            y0 = fila * 8
            for x in range(96):
                y = y0 + 3 + round(math.sin(x / 96 * 2 * math.pi * 12) * 1.4)
                d.point((x, y), fill=COBRE[0] if aceso else COBRE[1])
                d.point((x, y + 1), fill=COBRE[3])
                d.point((x, y0 + 6 - (y - y0)), fill=COBRE[2])
            for x in range(0, 96, 24):
                d.rectangle((x + 2, y0 + 1, x + 4, y0 + 6), fill=LATAO[2])
                d.line((x + 2, y0 + 1, x + 4, y0 + 1), fill=LATAO[0])
                if aceso:
                    ponto(d, x + 3, y0 + 3, AZUL[0])
            if aceso:
                for base in (10, 58):
                    x = base + (k * 7) % 24
                    arco(d, (x, y0 + 3), (x + 13, y0 + 3), rng, 3, larg=1)
        qs.append(im)
    return qs


def estaca():
    """atlas 32x32: haste enrolada (0..8 x 0..24), isolador de latão (8..16 x 0..8) e a faísca da ponta (16..32 x 0..16)"""
    qs = []
    for k in range(9):
        rng = np.random.default_rng(990 + k)
        im, d = tela(32, 32)
        d.rectangle((0, 0, 7, 23), fill=ACO[3])
        for y in range(1, 22, 3):
            d.line((0, y + 1, 7, y), fill=COBRE[1])
            d.line((0, y + 2, 7, y + 1), fill=COBRE[3])
        y = 21 - (k * 3) % 21
        d.line((0, y + 1, 7, y), fill=COBRE[0])
        d.rectangle((8, 0, 15, 7), fill=LATAO[2])
        d.line((8, 0, 15, 0), fill=LATAO[0])
        d.line((8, 7, 15, 7), fill=LATAO[3])
        d.line((9, 3, 14, 3), fill=LATAO[3])
        if k % 3 != 2:
            for i in range(3):
                a = rng.uniform(0, 7)
                arco(d, (24, 8), (24 + math.cos(a) * 7, 8 + math.sin(a) * 7), rng, 2, n=3, larg=1)
        ponto(d, 24, 8, AZUL[0 if k % 3 == 0 else 1], 1)
        qs.append(im)
    return qs


def prende():
    """atlas 96x48: presas de latão que fecham em volta (chão/alto, 0..48) e o estalo de frente (48..96)"""
    qs = []
    for k in range(7):
        rng = np.random.default_rng(970 + k)
        im, d = tela(96, 48)
        r = (17, 12, 7, 7, 8, 9)[k] if k < 6 else 10
        for i in range(4):
            a = i * math.pi / 2 + math.pi / 4 + k * .1
            if k < 5:
                garra(d, 24, 24, a, r, 8)
            else:
                d.line((24 + math.cos(a) * r, 24 + math.sin(a) * r, 24 + math.cos(a) * (r + 5), 24 + math.sin(a) * (r + 5)), fill=LATAO[3])
        if 1 <= k <= 4:
            d.arc((24 - r - 3, 24 - r - 3, 24 + r + 3, 24 + r + 3), k * 40, k * 40 + 110, fill=COBRE[1])
            d.arc((24 - r - 3, 24 - r - 3, 24 + r + 3, 24 + r + 3), k * 40 + 180, k * 40 + 290, fill=COBRE[1])
        if 1 <= k <= 5:
            for i in range(5):
                a = i * 1.257 + k * .3
                r0, r1 = 3 + k * 1.5, 11 + k * 2.4
                arco(d, (72 + math.cos(a) * r0, 24 + math.sin(a) * r0), (72 + math.cos(a) * r1, 24 + math.sin(a) * r1), rng, 3, n=4, larg=3 if k < 4 else 1)
            estrela(d, 72, 24, max(1, 9 - 2 * k), rng)
        qs.append(im)
    return qs + [vazio(96, 48)]


def salto():
    """onde o arco cai: cruz de faísca azul e uma volta de cobre que se abre"""
    qs = []
    for k in range(5):
        rng = np.random.default_rng(1010 + k)
        im, d = tela(32, 32)
        r = 5 + k * 2.4
        for i in range(6):
            a = i * 1.047 + k * .4
            if k < 3:
                arco(d, (16, 16), (16 + math.cos(a) * r, 16 + math.sin(a) * r), rng, 2, n=3, larg=1)
            else:
                ponto(d, 16 + math.cos(a) * r, 16 + math.sin(a) * r, AZUL[k - 1])
        d.arc((16 - r * .8, 16 - r * .8, 16 + r * .8, 16 + r * .8), k * 70, k * 70 + 220 - k * 30, fill=COBRE[1 + k // 2])
        if k < 2:
            ponto(d, 16, 16, AZUL[0], 1)
        qs.append(im)
    return qs + [vazio(32, 32)]


def falha():
    """a bobina que não prendeu (ou que se solta): pedaços de fio de cobre caindo e duas faíscas"""
    qs = []
    base = np.random.default_rng(1020)
    pecas = [(base.uniform(-1, 1), base.uniform(-1.2, .4), base.uniform(0, 7)) for _ in range(9)]
    for k in range(7):
        rng = np.random.default_rng(1021 + k)
        im, d = tela(32, 32)
        t = k / 6
        for i, (vx, vy, a) in enumerate(pecas):
            x, y = 16 + vx * 13 * t, 14 + vy * 12 * t + 20 * t * t
            b = a + k * 1.3
            d.arc((x - 3, y - 3, x + 3, y + 3), math.degrees(b), math.degrees(b) + 150, fill=(COBRE if i % 3 else LATAO)[1 + k // 3])
        if k < 3:
            estrela(d, 16, 14, 7 - 2 * k, rng)
            arco(d, (16, 14), (16 + rng.uniform(-12, 12), rng.uniform(2, 10)), rng, 3, n=4, larg=1)
        qs.append(im)
    return qs + [vazio(32, 32)]


# ------------------------------------------------------------------ Caldeira: no mundo
def tinido():
    """bala quente no alvo: faísca âmbar com lascas de latão"""
    qs = []
    for k in range(4):
        rng = np.random.default_rng(1030 + k)
        im, d = tela(32, 32)
        estrela(d, 16, 16, (10, 11, 8, 4)[k], rng, pontas=7 if k < 2 else 5)
        for i in range(5):
            a = i * 1.257 + .4
            r = 5 + k * 3.4
            x, y = 16 + math.cos(a) * r, 16 + math.sin(a) * r + k * k * .8
            d.line((x, y, x + 1, y + (i % 2)), fill=LATAO[1 + k % 3], width=1)
        qs.append(im)
    return qs + [vazio(32, 32)]


def escaldo():
    """quem levou o jato: tufos redondos que sobem dos ombros, incham e se desfazem em furos. Sem fio fino; o meio fica livre
    para a cabeça e o tronco"""
    qs = []
    base = np.random.default_rng(1039)
    tufos = [(s, base.uniform(-1, 1), i * .2 + base.uniform(0, .05), base.uniform(.85, 1.15)) for s in (-1, 1) for i in range(3)]
    for k in range(9):
        rng = np.random.default_rng(1040 + k)
        im, d = tela(32, 32)
        t = k / 8
        for s, desvio, nasce, porte_ in tufos:
            v = (t - nasce * .85 + .18) / .68  # idade do tufo, 0..1
            if v <= 0 or v >= 1:
                continue
            x = 16 + s * (8.5 + 3.5 * v) + desvio * 1.6
            y = 28 - 12 * v
            r = (1.4 + 1.7 * min(1.0, v * 1.8)) * porte_
            bolas = ((0, 0, r), (-r * .7, r * .35, r * .62), (r * .7, r * .25, r * .66), (r * .1, -r * .6, r * .6))
            for dx, dy, rr in bolas:
                d.ellipse((x + dx - rr, y + dy - rr, x + dx + rr, y + dy + rr), fill=MORNO[1])
            for dx, dy, rr in bolas[1:3]:  # barriga na sombra
                d.ellipse((x + dx - rr * .6, y + dy, x + dx + rr * .6, y + dy + rr * .8), fill=MORNO[2])
            d.ellipse((x - r * .75, y - r * 1.05, x + r * .2, y - r * .15), fill=MORNO[0])
            # desfaz-se em furos redondos, cada vez maiores
            if v > .25:
                for _ in range(int((v - .3) * 11)):
                    fx_, fy_ = x + rng.uniform(-r, r), y + rng.uniform(-r, r)
                    f = .5 + 1.4 * (v - .3)
                    d.ellipse((fx_ - f, fy_ - f, fx_ + f, fy_ + f), fill=(0, 0, 0, 0))
        qs.append(im)
    return qs + [vazio(32, 32)]


# ------------------------------------------------------------------ Arrastão: no mundo
def mordida():
    """as três garras no fim do cabo, em três poses (48x48 cada, lado a lado): abertas, mordendo com brilho, fechadas"""
    rng = np.random.default_rng(1050)
    qs = []
    for pose, (r, comp) in enumerate(((9, 9), (2, 10), (1, 9))):
        im, d = tela(48, 48)
        raio = r + comp - 1
        d.ellipse((24 - raio, 24 - raio, 24 + raio, 24 + raio), outline=LATAO[3], width=2)
        for i in range(3):
            garra(d, 24, 24, -math.pi / 2 + i * 2.094 + (.25 if pose else 0), r, comp, pal=LATAO if pose < 2 else LATAO_FOSCO)
        if pose == 1:
            estrela(d, 24, 24, 9, rng, pontas=6)
        elif pose == 2:
            ponto(d, 24, 24, LATAO[3], 1)
        qs.append(im)
    return qs


def cabo_mundo():
    """o trançado de cabos() e, ao lado, as três poses da mordida (atlas 176x48)"""
    poses = mordida()
    qs = []
    for q in cabos():
        im = vazio(176, 48)
        im.paste(q, (0, 0))
        # a faísca do gancho não vai para o mundo: depois da mordida não sobra brilho solto junto do corpo
        a = np.asarray(im).copy()
        a[(a[..., :3] == FAISCA[0][:3]).all(-1)] = LATAO[0]
        im = Image.fromarray(a)
        for i, p in enumerate(poses):
            im.paste(p, (32 + 48 * i, 0))
        qs.append(im)
    return qs


def atrito():
    """atlas 64x64: sulcos no chão para trás de quem é puxado (0..32 x 0..64, o alto aponta para quem puxa) e o leque de
    faíscas junto dos pés (32..64 x 0..24)"""
    qs = []
    for k in range(6):
        rng = np.random.default_rng(1060 + k)
        im, d = tela(64, 64)
        for s in (-1, 1):
            for y in range(6, 60):
                if rng.random() < (y - 6) / 70:
                    continue
                x = 16 + s * 5 + (1 if (y // 7) % 2 else 0)
                d.point((x, y), fill=FAISCA[min(4, 1 + y // 14)])
                d.point((x + s, y), fill=FULIGEM)
        for i in range(12):
            x, y = 16 + rng.uniform(-11, 11), rng.uniform(5, 40)
            d.line((x, y, x + (x - 16) * .25, y + rng.uniform(3, 8)), fill=FAISCA[1 + i % 3])
        # em pé: a base é o meio de baixo (48, 24)
        for i in range(9):
            a = rng.uniform(-1.4, 1.4)
            l = rng.uniform(7, 20)
            x, y = 48 + math.sin(a) * l * .8, 23 - math.cos(a) * l
            d.line((x, y, x - math.sin(a) * 4, y + math.cos(a) * 4), fill=FAISCA[i % 3 + 1])
        estrela(d, 48, 22, 3 + k % 2, rng, pontas=4)
        qs.append(im)
    return qs


def risco():
    """o que fica no chão depois do arrasto: dois sulcos que esfriam e somem (32x64)"""
    qs = []
    base = np.random.default_rng(1070)
    falhas = base.random((2, 64))
    for k in range(10):
        im, d = tela(32, 64)
        t = k / 9
        for n, s in enumerate((-1, 1)):
            for y in range(4, 62):
                if falhas[n, y] < t * t * .95 + (y - 4) / 110:
                    continue
                x = 16 + s * 5 + (1 if (y // 7) % 2 else 0)
                d.point((x, y), fill=FAISCA[min(4, 2 + k // 2)] if k < 4 else FULIGEM)
                d.point((x + s, y), fill=FULIGEM)
        qs.append(im)
    return qs


def arrasto():
    """um efeito só por puxado: enquanto o cabo encurta, atrito e faíscas nos pés (6 quadros); depois o sulco esfria (10)"""
    frio = []
    for q in risco():
        im = vazio(64, 64)
        im.paste(q, (0, 0))
        frio.append(im)
    return atrito() + frio


# ------------------------------------------------------------------ Três Passos: no mundo
def granada():
    """atlas 32x16: corpo de latão (0..8), cinta de aço (8..16) e faísca do pavio (16..32)"""
    qs = []
    for k in range(6):
        rng = np.random.default_rng(1000 + k)
        im, d = tela(32, 16)
        d.rectangle((0, 0, 7, 7), fill=LATAO[2])
        d.line((0, 0, 7, 0), fill=LATAO[0])
        d.line((0, 1, 0, 7), fill=LATAO[1])
        d.rectangle((0, 6, 7, 7), fill=LATAO[3])
        d.point((2, 2), fill=LATAO[0])
        d.rectangle((8, 0, 15, 7), fill=ACO[3])
        for x in (9, 12, 15):
            d.point((x, 1), fill=ACO[0])
        estrela(d, 24, 8, 5 + k % 3, rng, pontas=5)
        qs.append(im)
    return qs


def mira():
    """aviso de onde a granada cai: mostrador de latão no chão, com três ponteiros que se fecham"""
    qs = []
    for k in range(6):
        im, d = tela(64, 64)
        for i in range(12):
            a0 = i * 30 + k * 7
            d.arc((2, 2, 61, 61), a0, a0 + 16, fill=LATAO[2 if k < 3 else 1], width=2)
        for i in range(3):
            a = i * 2.094 + k * .12
            r = 29 - k * 2.6
            d.line((32 + math.cos(a) * r, 32 + math.sin(a) * r, 32 + math.cos(a) * (r - 8), 32 + math.sin(a) * (r - 8)), fill=LATAO[0], width=2)
            ponto(d, 32 + math.cos(a) * (r - 10), 32 + math.sin(a) * (r - 10), FAISCA[2], k > 2)
        qs.append(im)
    return qs + [vazio(64, 64)]


def onda():
    """anel do estouro no chão (raio de 2,9 blocos) e a marca de fuligem com brasas que fica"""
    qs = []
    base = np.random.default_rng(1099)
    marca = [(base.uniform(0, 7), base.uniform(3, 17), base.random()) for _ in range(110)]
    angs = [i * 2 * math.pi / 34 + base.uniform(-.05, .05) for i in range(34)]
    comps = [base.uniform(3, 9) for _ in range(34)]
    for k in range(11):
        rng = np.random.default_rng(1100 + k)
        im, d = tela(96, 96)
        t = k / 10
        for a, r0, q in marca:
            if q > (t - .35) * 1.5:
                x, y = 48 + math.cos(a) * r0, 48 + math.sin(a) * r0
                d.rectangle((x, y, x + (q > .6), y), fill=FULIGEM)
                if q > .86 and k < 9:
                    ponto(d, x, y - 1, FAISCA[min(4, 1 + k // 2)])
        if k < 7:
            r = 10 + 36 * (1 - (1 - k / 6) ** 2.4)
            for i, (a, comp) in enumerate(zip(angs, comps)):
                if rng.random() < max(0, k - 2) / 7:
                    continue
                c = comp * (1 - k / 9)
                d.line((48 + math.cos(a) * r, 48 + math.sin(a) * r, 48 + math.cos(a) * (r - c), 48 + math.sin(a) * (r - c)),
                       fill=FAISCA[min(4, 1 + k // 2 + i % 2)], width=2 if i % 3 == 0 and k < 4 else 1)
            if k < 5:
                d.arc((48 - r * .72, 48 - r * .72, 48 + r * .72, 48 + r * .72), k * 30, k * 30 + 210 - k * 25, fill=COBRE[2])
        qs.append(im)
    return qs + [vazio(96, 96)]


def estouro():
    """atlas 96x48: fogo e vapor em pé (0..48) e um estilhaço de latão da coroa (48..64 x 0..24)"""
    qs = []
    for k in range(10):
        rng = np.random.default_rng(1200 + k)
        base = np.random.default_rng(1199)
        im, d = tela(96, 48)
        t = k / 9
        if k < 4:  # coração de fogo em línguas: nunca um disco
            for i in range(9):
                a = (i - 4) * .36 + rng.uniform(-.1, .1)
                l = (18, 28, 30, 24)[k] * (.65 + .35 * (i % 2 == 0))
                r0 = (0, 3, 9, 15)[k]
                p = (24 + math.sin(a) * (r0 + 1), 45 - math.cos(a) * r0)
                q = (24 + math.sin(a) * l, 45 - math.cos(a) * l)
                w = 3.5 - k * .6
                d.polygon([(p[0] - math.cos(a) * w, p[1] - math.sin(a) * w), q, (p[0] + math.cos(a) * w, p[1] + math.sin(a) * w)], fill=FAISCA[min(4, 2 + k // 2 + i % 2)])
                if k < 2:
                    d.line((*p, (p[0] + q[0]) / 2, (p[1] + q[1]) / 2), fill=FAISCA[1], width=2)
            if k < 2:
                estrela(d, 24, 40, 10 - 3 * k, rng, pontas=9)
        for i in range(10):
            a, v = base.uniform(-1.3, 1.3), base.uniform(.55, 1)
            l = 40 * v * min(1.0, t * 2.2)
            x, y = 24 + math.sin(a) * l * .55, 46 - math.cos(a) * l + 24 * t * t
            if k < 8:
                d.line((x, y, x - math.sin(a) * 4, y + math.cos(a) * 4), fill=FAISCA[min(4, k // 2 + i % 2)])
        if k > 1:
            for j in range(4):
                x0, fase = 9 + j * 10, base.uniform(0, 7)
                sobe = 14 + 30 * t
                pts = [(x0 + math.sin(i * .9 + fase + k * .6) * 2.5 + (x0 - 24) * t * .4, 46 - i * sobe / 8) for i in range(9)]
                fiapo(d, pts[int(max(0, t - .45) * 9):], VAPOR[1 + j % 2 + (k > 6)], rng, .12 + .6 * t * t, 2 if k < 7 else 1)
        # estilhaço: lâmina curva de latão, gira a cada quadro
        if k < 8:
            a = k * .9
            cx, cy = 56, 12
            pts = [(cx + math.cos(a) * 8, cy + math.sin(a) * 11), (cx + math.cos(a + 2.4) * 7, cy + math.sin(a + 2.4) * 8),
                   (cx, cy), (cx + math.cos(a - 2.4) * 7, cy + math.sin(a - 2.4) * 8)]
            d.polygon(pts, fill=LATAO[1 if k < 5 else 2], outline=LATAO[3])
            d.line((*pts[1], *pts[0]), fill=LATAO[0 if k < 5 else 1])
            if k < 4:
                ponto(d, *pts[0], FAISCA[1])
        qs.append(im)
    return qs + [vazio(96, 48)]


def estouro_e_onda(aberto):
    """atlas 96x144: onda() em cima (0..96) e estouro() embaixo (96..144), quadro a quadro. `aberto` (a terceira granada)
    empurra as chamas e o vapor para as bordas: o miolo fica vazio e o alvo aparece"""
    chao_, pe_ = onda(), estouro()
    qs = []
    for k in range(13):  # 13 quadros em 18 ticks: o fogo e a coroa no mesmo passo de antes; o anel, no dele
        q = chao_[min(len(chao_) - 1, int(k * 12.94 / 14.12))]
        im = vazio(96, 144)
        im.paste(q, (0, 0))
        f = pe_[min(k, len(pe_) - 1)]
        if aberto:
            fogo = f.crop((0, 0, 48, 48))
            f = f.copy()
            f.paste(vazio(48, 48), (0, 0))
            f.paste(fogo.crop((0, 0, 24, 48)).resize((14, 48), Image.NEAREST), (0, 0))
            f.paste(fogo.crop((24, 0, 48, 48)).resize((14, 48), Image.NEAREST), (34, 0))
        im.paste(f, (0, 96))
        qs.append(im)
    return qs


# ------------------------------------------------------------------ montagem
def registra(V):
    RAIZ = V.RAIZ
    INCLINA = {"deita": {"rotation": ["query.property('fendas:inclina')", 0, 0]}}
    DEITA = {"name": "deita", "parent": "raiz", "pivot": [0, 0, 0], "rotation": [90, 0, 0]}

    def face(u, v, w, h):
        return {"uv": [u, v], "uv_size": [w, h]}

    def placa(nome, larg, alt, uv, giro_y=0, pos=(0, 0, 0), inclina=(0, 0), pai="raiz"):
        """placa em pé com a base em `pos`, lendo o retângulo `uv` do atlas"""
        x, y, z = pos
        return {"name": nome, "parent": pai, "pivot": list(pos), "rotation": [inclina[0], giro_y, inclina[1]],
                "cubes": [{"origin": [x - larg / 2, y, z], "size": [larg, alt, 0], "uv": {"north": face(*uv)}}]}

    def chao(nome, larg, uv, y=0, pai="raiz", giro_y=0, comp=None, z=0):
        """folha deitada; o alto do retângulo aponta para a frente. `z` > 0 empurra para trás"""
        u, v, w, h = uv
        comp = comp or larg
        return {"name": nome, "parent": pai, "pivot": [0, y, z], "rotation": [0, giro_y, 0],
                "cubes": [{"origin": [-larg / 2, y, z - comp / 2], "size": [larg, 0, comp], "uv": {"up": face(u + w, v + h, -w, -h)}}]}

    def caixa(nome, de, tam, uv, pai="raiz", pivo=(0, 0, 0), giro=(0, 0, 0)):
        return {"name": nome, "parent": pai, "pivot": list(pivo), "rotation": list(giro),
                "cubes": [{"origin": list(de), "size": list(tam), "uv": {f: face(*uv) for f in ("north", "south", "east", "west", "up", "down")}}]}

    def poe(nome, quadros, dura, bones, anim=None, laco=None, longo=False):
        E = dict(quadros=quadros, tam=quadros[0].size, dura=dura, bones=bones, anim=anim or {"raiz": {"scale": 1.0}},
                 mers=[mer(q) for q in quadros])
        if laco:
            E["laco"] = laco
        if longo:
            E["longo"] = True
        EFEITOS[nome] = E

    gira = {"name": "gira", "parent": "deita", "pivot": [0, 0, 0]}
    # o carretel voa girando e puxa o fio em mola atrás de si
    poe("tv_carretel", carretel(), 30,
        [RAIZ, DEITA, gira, placa("a", 8, 8, (0, 0, 16, 16), 0, (0, -4, 0), pai="gira"), placa("b", 8, 8, (0, 0, 16, 16), 90, (0, -4, 0), pai="gira"),
         placa("f0", 6, 30, (16, 0, 16, 48), 0, (0, -34, 0), pai="gira"), placa("f1", 6, 30, (16, 0, 16, 48), 90, (0, -34, 0), pai="gira")],
        {**INCLINA, "gira": {"rotation": [0, "query.life_time * 900", 0]}}, laco=20, longo=True)

    def anel(nome, raio, y, tomba, fila):
        b = V.aro(nome, raio, 4, y, 96, 8, 12, "raiz")
        for c in b["cubes"]:
            c["uv"]["north"]["uv"][1] = fila * 8
        b["pivot"], b["rotation"] = [0, y + 2, 0], [tomba, 0, tomba * .6]
        return b
    fecha = "math.min(1.0, query.life_time * 5.0)"
    pulso = lambda fase: f"1.0 + math.max(0.0, math.sin(query.life_time * 571.0 - {fase})) * 0.14"
    e_pe = [4.5, 18, 0]
    estaca_ = [
        {"name": "estaca", "parent": "raiz", "pivot": e_pe, "rotation": [0, 0, 42]},
        caixa("haste", (3.4, 18, -1.1), (2.2, 12, 2.2), (0, 0, 8, 24), "estaca", e_pe),
        caixa("isola", (2.4, 27.5, -2.1), (4.2, 1.2, 4.2), (8, 0, 8, 8), "estaca", e_pe),
        caixa("isolb", (2.7, 29.6, -1.8), (3.6, 1.2, 3.6), (8, 0, 8, 8), "estaca", e_pe),
        caixa("bola", (3.0, 31.6, -1.5), (3, 3, 3), (8, 0, 8, 8), "estaca", e_pe),
        placa("z0", 13, 13, (16, 0, 16, 16), 0, (4.5, 26.6, 0), pai="estaca"), placa("z1", 13, 13, (16, 0, 16, 16), 90, (4.5, 26.6, 0), pai="estaca"),
    ]
    # a estaca tem atlas próprio (32x32): efeito separado, que o script leva junto dos aros
    poe("tv_bobina", bobina(), BOBINA_DURA + 8, [RAIZ, anel("a", 8.5, 4, 8, 0), anel("b", 9, 12, -6, 1), anel("c", 8, 20, 5, 2)],
        {"raiz": {"scale": [f"math.lerp(2.0, 1.0, {fecha})", "1.0", f"math.lerp(2.0, 1.0, {fecha})"]},
         "a": {"rotation": [0, "query.life_time * 70", 0], "scale": [pulso(0), 1, pulso(0)]},
         "b": {"rotation": [0, "query.life_time * -100", 0], "scale": [pulso(120), 1, pulso(120)]},
         "c": {"rotation": [0, "query.life_time * 130", 0], "scale": [pulso(240), 1, pulso(240)]}}, laco=16)
    crava = "math.max(0.0, 1.0 - query.life_time * 6.0)"
    ESTACA_ALTO = 2.5  # blocos: igual ao de tiro_vapor.ts, que leva a entidade acima do corpo para ela não empurrar o alvo
    poe("tv_estaca", estaca(), BOBINA_DURA + 8, [RAIZ] + estaca_,
        {"raiz": {"position": [f"{crava} * 7.0", f"{crava} * 9.0 - {ESTACA_ALTO * 16}", 0]}}, laco=14)
    poe("tv_prende", prende(), 10,
        [RAIZ, chao("a", 30, (0, 0, 48, 48), 12), chao("b", 22, (0, 0, 48, 48), 24, giro_y=45),
         placa("f", 40, 40, (48, 0, 48, 48), 0, (0, -2, -8))])
    poe("tv_salto", salto(), 7, [RAIZ, placa("a", 20, 20, (0, 0, 32, 32), 0, (0, -10, 0)), placa("b", 20, 20, (0, 0, 32, 32), 90, (0, -10, 0))])
    poe("tv_falha", falha(), 10, [RAIZ, placa("a", 22, 22, (0, 0, 32, 32), 0, (0, -10, 0)), placa("b", 22, 22, (0, 0, 32, 32), 90, (0, -10, 0))])

    N = 8  # segmentos de 1 bloco: o `longe` diz quantos aparecem (o último, em parte)

    # o comprimento chega um tick depois de a entidade nascer (e o padrão da propriedade é 40 blocos): até lá, nada aparece
    CHEGOU = "query.life_time > 0.08"

    def corrente(larg, uv):
        bones, anim = [RAIZ, DEITA], dict(INCLINA)
        for i in range(N):
            for l, g in (("a", 0), ("b", 90)):
                bones.append(placa(f"s{i}{l}", larg, 16, uv, g, (0, i * 16, 0), pai="deita"))
                k = f"({CHEGOU} ? math.clamp(query.property('fendas:longe') - {i}, 0.0, 1.0) : 0.0)"
                anim[f"s{i}{l}"] = {"scale": [f"{k} > 0.0 ? 1.0 : 0.0", k, "1.0"]}
        return bones, anim
    b, a = corrente(11, (0, 0, 16, 16))
    poe("tv_raio", raios(), 7, b, a, longo=True)
    # cabo com as garras na ponta (um efeito por inimigo); `rola` = 1 quando o mordido está a menos de 4 blocos
    b, a = corrente(3, (0, 0, 8, 16))
    fim = "math.min(8.0, query.property('fendas:longe')) * 16.0"
    perto = "(query.property('fendas:rola') > 0.5 ? 0.7 : 1.0)"
    for i, quando in enumerate(("query.life_time < 0.12", "query.life_time >= 0.12 && query.life_time < 0.25", "query.life_time >= 0.25")):
        # folha atravessada no fim do cabo: quem puxa a vê de frente
        b.append({"name": f"m{i}", "parent": "deita", "pivot": [0, 0, 0], "cubes": [
            {"origin": [-8, 0, -8], "size": [16, 0, 16], "uv": {"up": face(32 + 48 * i + 48, 48, -48, -48)}}]})
        a[f"m{i}"] = {"position": [0, fim, 0], "scale": f"({CHEGOU} && ({quando})) ? {perto} : 0.0"}
    poe("tv_cabo", cabo_mundo(), 26, b, a, laco=14, longo=True)
    # o pavio de uma granada é um efeito só: dez trechos deitados sobre a própria parábola do voo.
    # `longe` = distância no chão, `rola` = desnível (blocos), `inclina` = em que fração do voo bateu antes (0 = não bateu), x90
    L, dy = "query.property('fendas:longe')", "query.property('fendas:rola')"
    alto = f"math.max(0.15, ({L} * 0.4663 - {dy}) / 4.0)"
    corte = "(query.property('fendas:inclina') > 0.5 ? query.property('fendas:inclina') / 90.0 : 1.0)"
    for g, voo in enumerate(VOOS):
        bones, anim = [RAIZ], {}
        for i in range(PEDACOS):
            s0, s1 = i / PEDACOS, (i + 1) / PEDACOS
            y0, y1 = (f"({s} * {dy} + 4.0 * {alto} * {r3(s * (1 - s))})" for s in (r3(s0), r3(s1)))
            d_y, d_z = f"({y1} - {y0})", f"({L} / {PEDACOS}.0)"
            ve = f"({CHEGOU} && query.life_time * 20.0 >= {r3(s1 * voo)} && {r3(s0)} < {corte})"
            fino = f"math.clamp(({r3(s0 * voo + 11)} - query.life_time * 20.0) / 6.0, 0.0, 1.0)"
            for l, giro in (("a", 0), ("b", 90)):
                n = f"s{i}{l}"
                bones.append({"name": n, "parent": "raiz", "pivot": [0, 0, 0], "rotation": [90, 0, 0], "cubes": [
                    {"origin": [-1.5, 0, 0], "size": [3, 16, 0], "pivot": [0, 0, 0], "rotation": [0, giro, 0], "uv": {"north": face(0, 0, 16, 16)}}]})
                anim[n] = {"position": [0, f"{y0} * 16.0", f"{L} * {r3(-16 * s0)}"],
                           "rotation": [f"-math.atan2({d_y}, {d_z})", 0, 0],
                           "scale": [f"{ve} ? {fino} : 0.0", f"{ve} ? math.sqrt({d_y} * {d_y} + {d_z} * {d_z}) : 0.0", f"{ve} ? 1.0 : 0.0"]}
        poe(f"tv_pavio{g}", pavio(), voo + 10, bones, anim, longo=True)

    poe("tv_tinido", tinido(), 5, [RAIZ, placa("a", 13, 13, (0, 0, 32, 32), 0, (0, -6.5, -5)), placa("b", 10, 10, (0, 0, 32, 32), 90, (0, -5, -2))])
    poe("tv_escaldo", escaldo(), 16, [RAIZ] + [placa(f"p{i}", 30, 30, (0, 0, 32, 32), g, (0, 17, 0)) for i, g in enumerate((-28, 28))])
    poe("tv_atrito", arrasto(), 24,
        [RAIZ, chao("sulco", 20, (0, 0, 32, 64), .6, comp=36, z=18), placa("f0", 12, 6, (32, 0, 32, 24), 0, (0, 0, 3)),
         placa("f1", 12, 6, (32, 0, 32, 24), 70, (0, 0, 4))])

    poe("tv_granada", granada(), 34,
        [RAIZ, {"name": "gira", "parent": "raiz", "pivot": [0, 0, 0]},
         caixa("corpo", (-2.5, -2.5, -2.5), (5, 5, 5), (0, 0, 8, 8), "gira"),
         caixa("cinta", (-2.9, -.7, -2.9), (5.8, 1.4, 5.8), (8, 0, 8, 2), "gira"),
         caixa("bico", (-.8, 2.5, -.8), (1.6, 1.6, 1.6), (8, 0, 4, 4), "gira"),
         placa("f0", 6, 6, (16, 0, 16, 16), 0, (0, 2.5, 0), pai="gira"), placa("f1", 6, 6, (16, 0, 16, 16), 90, (0, 2.5, 0), pai="gira")],
        {"gira": {"rotation": ["query.life_time * 520", "query.life_time * 260", 0]},
         "raiz": {"scale": "math.min(0.85, 0.2 + query.life_time * 2.0)"}}, laco=16)
    poe("tv_mira", mira(), 7, [RAIZ, chao("a", 58, (0, 0, 64, 64), 1)])
    # fogo, coroa, anel e fuligem numa malha só. O chão não cresce com o `tam` (é o raio do dano) e some com `rola` = 1
    chao_ = "(query.property('fendas:rola') > 0.5 ? 0.0 : 1.0 / query.property('fendas:tam'))"
    for aberto in (False, True):
        bones = [RAIZ, chao("solo", 96, (0, 0, 96, 96), 1.2)] + [placa(f"p{i}", 42, 36, (0, 96, 48, 48), i * 60) for i in range(3)]
        anim = {"solo": {"scale": [chao_, 1, chao_]}}
        t = "math.min(1.0, query.life_time * 2.4)"
        for i in range(10):
            a = i * 36 + 12
            if aberto and 120 < a < 240:
                continue  # do lado de quem atirou não voa estilhaço: taparia o alvo
            o = {"name": f"e{i}", "parent": "raiz", "pivot": [0, 6, 0], "rotation": [0, a, 0]}
            z = -14 if aberto else -4
            bones += [o, {"name": f"c{i}", "parent": f"e{i}", "pivot": [0, 6, z], "cubes": [
                {"origin": [-5.5, 2, z], "size": [11, 14, 0], "uv": {"north": face(48, 96, 16, 24)}}]}]
            alto_ = 12 if i % 2 else 22
            voa_ = (16 if aberto else 24) + 6 * (i % 2)
            anim[f"c{i}"] = {"position": [0, f"{t} * {alto_} - {t} * {t} * {alto_ * .8}", f"(1.0 - (1.0 - {t}) * (1.0 - {t})) * -{voa_}"]}
        poe("tv_estouro3" if aberto else "tv_estouro", estouro_e_onda(aberto), 18, bones, anim)


def r3(v):
    return round(float(v), 3)


VOOS, PEDACOS = (14, 20, 26), 10  # ticks de voo de cada granada: PASSOS.cai - PASSOS.lanca
BOBINA_DURA = 160  # ticks: BOBINA.dura em classes/tiro_vapor.ts
