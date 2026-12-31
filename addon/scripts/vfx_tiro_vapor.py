"""Efeitos em entidade das técnicas de tiro, equipe vapor (classes/tiro_vapor.ts). Chamado pelo gen_vfx.py.
Todo nome começa com `tv_`. Steampunk sóbrio: latão, cobre, vapor em tiras finas, faísca âmbar; azul só na bobina.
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
VAPOR = [cor(c) for c in ("cfc9bd", "aea79a", "8d877c", "6e6961")]
AZUL = [cor(c) for c in ("d4efff", "7cc6ff", "3a86ee", "2450b8", "162a6e")]
ACO = [cor(c) for c in ("c4ccce", "8d979b", "626c72", "3e464c")]


def tela(w, h):
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    return im, ImageDraw.Draw(im)


def ponto(d, x, y, c, r=0):
    d.rectangle((int(x - r), int(y - r), int(x + r), int(y + r)), fill=c)


def estrela(d, x, y, r, rng, pal=FAISCA, pontas=6):
    """estouro de faísca: raios curtos de 1 px, miolo âmbar (nunca branco)"""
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


# ------------------------------------------------------------------ boca do cano
def boca(rubra):
    """atlas 48x64: tira para a frente (0..32) e estrela de topo (32..48 x 0..16)"""
    qs = []
    for k in range(5):
        rng = np.random.default_rng(700 + k + 40 * rubra)
        im, d = tela(48, 64)
        t = k / 4
        estrela(d, 16, 56, (10, 8, 6, 3.5, 2)[k], rng, pontas=5 + 2 * rubra)
        estrela(d, 40, 8, (7, 6, 4, 2.5, 1.5)[k], rng, pontas=7)
        for s in (-1, 1):
            pts = [(16 + s * (2 + 11 * (i / 7) ** 1.4 * (.5 + t)) + math.sin(i * 1.7 + k * 2 + s) * 1.4, 56 - i * (3 + 4.5 * t)) for i in range(8)]
            fiapo(d, pts[int(k * 1.4):], VAPOR[min(3, 1 + k // 2)], rng, .12 + .18 * t, 2 if k < 2 else 1)
        for i in range(6 + 5 * rubra):
            x, y = 16 + rng.uniform(-9, 9), 56 - rng.uniform(6, 20 + 34 * t)
            d.line((x, y, x + (x - 16) * .15, y - 3), fill=FAISCA[2 + int(rng.random() * (3 if rubra else 2))])
        qs.append(im)
    return qs + [tela(48, 64)[0]]


# ------------------------------------------------------------------ jato final
def jato():
    """atlas 48x128, o cano embaixo: fios de vapor que abrem em cone, correndo para a frente"""
    qs = []
    for k in range(9):
        rng = np.random.default_rng(810 + k)
        base = np.random.default_rng(809)
        im, d = tela(48, 128)
        t = k / 8
        ate, de = min(1.0, .35 + t * 1.6), max(0.0, t * 1.5 - .5)
        for j in range(11):
            lado, fase, c = base.uniform(-1, 1), base.uniform(0, 7), VAPOR[j % 3]
            pts = []
            for i in range(25):
                u = i / 24
                if de <= u <= ate:
                    abre = 2.0 + 20 * u
                    pts.append((24 + lado * abre + math.sin(u * 14 - k * 1.9 + fase) * (1 + 2.4 * u), 126 - u * 122))
            fiapo(d, pts, c, rng, .16 + .5 * t * t, 2 if j < 3 and k < 5 else 1)
        if k < 5:
            estrela(d, 24, 121, 8 - k, rng)
        for i in range(16):
            u = rng.uniform(de, ate)
            x, y = 24 + rng.uniform(-1, 1) * (2 + 17 * u), 126 - u * 122
            d.line((x, y, x, y - 3), fill=FAISCA[1 + int(u * 3)])
        qs.append(im)
    return qs + [tela(48, 128)[0]]


# ------------------------------------------------------------------ corrente de segmentos (raio e cabo)
def raios():
    qs = []
    for k in range(5):
        rng = np.random.default_rng(900 + k)
        im, d = tela(32, 16)
        pts = [(8, 0)] + [(8 + rng.uniform(-6, 6), y) for y in (3, 6, 9, 12)] + [(8, 15)]
        d.line(pts, fill=AZUL[3], width=3)
        d.line(pts, fill=AZUL[1] if k < 3 else AZUL[2], width=1)
        if k < 3:
            a = pts[1 + k]
            d.line((*a, a[0] + rng.uniform(-6, 6), a[1] + 3), fill=AZUL[2])
        if k >= 3:  # falha antes de sumir
            d.rectangle((0, 4 + k, 15, 7 + k), fill=(0, 0, 0, 0))
        qs.append(im)
    return qs + [tela(32, 16)[0]]


def cabos():
    """atlas 32x16: cabo torcido (0..8) e gancho (16..32)"""
    qs = []
    for k in range(6):
        im, d = tela(32, 16)
        for y in range(16):
            f = (y + k * 2) % 6
            d.point((3, y), fill=ACO[1 if f < 3 else 3])
            d.point((4, y), fill=ACO[3 if f < 3 else 1])
            if f == 0:
                d.point((2, y), fill=LATAO[1])
            if (y + k * 3) % 16 == 0:
                d.rectangle((3, y, 4, y + 1), fill=FAISCA[1])
        # gancho de três garras
        d.line((24, 14, 24, 3), fill=ACO[1], width=2)
        d.line((24, 2, 24, 0), fill=ACO[0])
        for s in (-1, 1):
            d.line((24, 5, 24 + s * 5, 7, 24 + s * 6, 11), fill=ACO[1], width=1)
        d.rectangle((23, 9, 26, 12), fill=LATAO[2])
        if k % 3 == 0:
            d.point((24, 1), fill=FAISCA[0])
        qs.append(im)
    return qs


# ------------------------------------------------------------------ carretel e bobina
def carretel():
    qs = []
    for k in range(6):
        im, d = tela(16, 16)
        d.rectangle((5, 3, 10, 12), fill=COBRE[2])
        for y in range(4, 12, 2):
            d.line((5, y, 10, y + 1), fill=COBRE[0 if (y // 2 + k) % 3 == 0 else 1])
        for y in (1, 12):
            d.rectangle((3, y, 12, y + 2), fill=LATAO[2])
            d.line((3, y, 12, y), fill=LATAO[0])
        rng = np.random.default_rng(950 + k)
        for s in (-1, 1):
            x0 = 8 + s * 4
            d.line((x0, 7, x0 + s * 2, 4 + rng.integers(0, 7), x0 + s * 3, 3 + rng.integers(0, 10)), fill=AZUL[1])
        qs.append(im)
    return qs


def bobina():
    """atlas 96x8: fio de cobre em duas voltas com presilhas de latão e uma faísca azul correndo"""
    qs = []
    for k in range(8):
        rng = np.random.default_rng(960 + k)
        im, d = tela(96, 8)
        for x in range(96):
            y = 3 + round(math.sin(x / 96 * 2 * math.pi * 8) * 1.2)
            d.point((x, y), fill=COBRE[1])
            d.point((x, y + 1), fill=COBRE[3])
            if x % 6 == 0:
                d.point((x, y), fill=COBRE[0])
        for x in range(0, 96, 24):
            d.rectangle((x + 2, 1, x + 4, 6), fill=LATAO[2])
            d.line((x + 2, 1, x + 4, 1), fill=LATAO[0])
        for base in (0, 48):
            x = (base + k * 6) % 96
            pts = [((x + i * 3) % 96, int(3 + rng.integers(-3, 4))) for i in range(5)]
            for p, q in zip(pts, pts[1:]):
                if q[0] > p[0]:
                    d.line((*p, *q), fill=AZUL[2])
                    d.point(q, fill=AZUL[0])
        qs.append(im)
    return qs


def prende():
    """anel de garras que se fecha em volta (visto de cima)"""
    qs = []
    for k in range(7):
        rng = np.random.default_rng(970 + k)
        im, d = tela(48, 48)
        r = (22, 17, 12, 9, 9, 10)[k] if k < 6 else 11
        for i in range(8):
            a = i * math.pi / 4 + k * .18
            x, y = 24 + math.cos(a) * r, 24 + math.sin(a) * r
            if k < 5 or i % 2 == 0:
                d.line((x, y, 24 + math.cos(a + .45) * r, 24 + math.sin(a + .45) * r), fill=LATAO[1 if k < 4 else 3])
                d.line((x, y, 24 + math.cos(a) * (r + 4), 24 + math.sin(a) * (r + 4)), fill=LATAO[2], width=2)
        if 2 <= k <= 4:
            for i in range(7):
                a = rng.uniform(0, 7)
                d.line((24 + math.cos(a) * r, 24 + math.sin(a) * r, 24 + math.cos(a) * (r + 3 + 3 * k), 24 + math.sin(a) * (r + 3 + 3 * k)), fill=(AZUL if i % 3 == 0 else FAISCA)[1])
        qs.append(im)
    return qs + [tela(48, 48)[0]]


# ------------------------------------------------------------------ arpão: giro e varrida
def giro():
    """cabo girando, visto de cima: um arco fino com o gancho na ponta"""
    qs = []
    for k in range(6):
        im, d = tela(64, 64)
        a0 = k * 60
        for r, ini, fim, c, w in ((27, 0, 250, ACO[1], 2), (25, 150, 250, LATAO[2], 1), (20, 60, 190, ACO[3], 1)):
            d.arc((32 - r, 32 - r, 32 + r, 32 + r), a0 + ini, a0 + fim, fill=c, width=w)
        a = math.radians(a0 + 250)
        x, y = 32 + math.cos(a) * 26, 32 + math.sin(a) * 26
        ponto(d, x, y, LATAO[1], 2)
        for s in (-.5, .5):
            d.line((x, y, x + math.cos(a + 1.57 + s) * 7, y + math.sin(a + 1.57 + s) * 7), fill=ACO[0])
        d.line((32, 32, x, y), fill=ACO[2])
        rng = np.random.default_rng(980 + k)
        for i in range(5):
            b = math.radians(a0 + rng.uniform(150, 250))
            ponto(d, 32 + math.cos(b) * rng.uniform(27, 31), 32 + math.sin(b) * rng.uniform(27, 31), FAISCA[1 + i % 3])
        qs.append(im)
    return qs


def varre():
    """a varrida no chão, vista de cima (frente para o alto): o gancho corre o cone da direita para a esquerda"""
    qs, T, c = [], 128, 64
    for k in range(9):
        rng = np.random.default_rng(990 + k)
        im, d = tela(T, T)
        frente = min(1.0, (k + 1) / 5)
        some = max(0.0, (k - 4) / 4)
        # PIL: 0 grau = direita, 270 = frente; o cone vai de 322 (direita) a 218 (esquerda)
        fim, ini = 322 - 104 * frente, 322 - 104 * max(0.0, some)
        for r, col, w, falha in ((60, ACO[0], 2, 0), (55, LATAO[2], 1, .25), (47, ACO[2], 1, .5), (38, VAPOR[2], 1, .65)):
            a = fim
            while a < ini:
                if rng.random() > falha + some * .5:
                    d.arc((c - r, c - r, c + r, c + r), a, min(ini, a + 6), fill=col, width=w)
                a += 6
        a = math.radians(fim)
        x, y = c + math.cos(a) * 59, c + math.sin(a) * 59
        if k < 6:
            d.line((c + math.cos(a) * 10, c + math.sin(a) * 10, x, y), fill=ACO[1])
            ponto(d, x, y, LATAO[1], 2)
            for s in (-.6, .6):
                d.line((x, y, x + math.cos(a - 1.57 + s) * 7, y + math.sin(a - 1.57 + s) * 7), fill=ACO[0])
        for i in range(int(18 * (1 - some))):
            b = math.radians(rng.uniform(fim, max(fim + 1, ini)))
            r = rng.uniform(50, 63)
            d.line((c + math.cos(b) * r, c + math.sin(b) * r, c + math.cos(b) * (r - 4), c + math.sin(b) * (r - 4)), fill=FAISCA[1 + i % 3])
        qs.append(im)
    return qs + [tela(T, T)[0]]


# ------------------------------------------------------------------ morteiro
def granada():
    """atlas 32x16: corpo de latão (0..8), cinta (8..16) e faísca do pavio (16..32)"""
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


def estouro():
    """atlas 96x96 (anel no chão) + 48x48 (lascas e vapor em pé) lado a lado, 144x96"""
    qs = []
    for k in range(10):
        rng = np.random.default_rng(1100 + k)
        base = np.random.default_rng(1099)
        im, d = tela(144, 96)
        t = k / 9
        r = 6 + 40 * (1 - (1 - t) ** 2.6)
        for i in range(34):
            a = i * 2 * math.pi / 34 + base.uniform(-.05, .05)
            comp = base.uniform(3, 9) * (1 - .6 * t)
            if rng.random() < t * t * .8:
                continue
            d.line((48 + math.cos(a) * r, 48 + math.sin(a) * r, 48 + math.cos(a) * (r - comp), 48 + math.sin(a) * (r - comp)),
                   fill=FAISCA[min(4, 1 + int(t * 3) + i % 2)], width=2 if i % 3 == 0 and k < 5 else 1)
        if k < 7:
            d.arc((48 - r * .7, 48 - r * .7, 48 + r * .7, 48 + r * .7), k * 30, k * 30 + 200 - k * 20, fill=COBRE[2])
        # em pé: a base é o meio de baixo do quadro 48x48 em (96, 0)
        for i in range(12):
            a, v = base.uniform(-1.35, 1.35), base.uniform(.55, 1)
            l = 40 * v * min(1.0, t * 2.2)
            x, y = 120 + math.sin(a) * l * .55, 46 - math.cos(a) * l + 26 * t * t
            if k < 8:
                if i < 5:  # lascas de latão
                    d.rectangle((x - 1, y - 1, x + (k + i) % 2, y + 1 - (k + i) % 2), fill=LATAO[1 + (i + k) % 3])
                else:
                    d.line((x, y, x - math.sin(a) * 5, y + math.cos(a) * 5), fill=FAISCA[min(4, k // 2 + i % 2)])
        for j in range(4):
            x0, fase = 105 + j * 10, base.uniform(0, 7)
            sobe = 14 + 30 * t
            pts = [(x0 + math.sin(i * .9 + fase + k * .6) * 2.5 + (x0 - 120) * t * .4, 46 - i * sobe / 8) for i in range(9)]
            if k > 1:
                fiapo(d, pts[int(max(0, t - .45) * 9):], VAPOR[2 + j % 2], rng, .15 + .6 * t * t)
        if k < 3:
            estrela(d, 120, 42, 9 - 2 * k, rng, pontas=9)
        qs.append(im)
    return qs + [tela(144, 96)[0]]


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

    def chao(nome, lado, uv, y=0, pai="raiz", giro_y=0):
        """folha deitada; o alto do retângulo aponta para a frente"""
        u, v, w, h = uv
        return {"name": nome, "parent": pai, "pivot": [0, y, 0], "rotation": [0, giro_y, 0],
                "cubes": [{"origin": [-lado / 2, y, -lado / 2], "size": [lado, 0, lado], "uv": {"up": face(u + w, v + h, -w, -h)}}]}

    def caixa(nome, de, tam, uv, pai="raiz"):
        return {"name": nome, "parent": pai, "pivot": [0, 0, 0],
                "cubes": [{"origin": list(de), "size": list(tam), "uv": {f: face(*uv) for f in ("north", "south", "east", "west", "up", "down")}}]}

    for nome, rubra in (("tv_boca", 0), ("tv_boca_rubra", 1)):
        EFEITOS[nome] = dict(quadros=boca(rubra), tam=(48, 64), dura=5, longo=True,
                             bones=[RAIZ, DEITA, placa("a", 8, 15, (0, 0, 32, 64), 0, (0, -1.5, 0), pai="deita"), placa("b", 8, 15, (0, 0, 32, 64), 90, (0, -1.5, 0), pai="deita"),
                                    chao("e", 5 + rubra, (32, 0, 16, 16), 0.5, "deita")],
                             anim=INCLINA)
    EFEITOS["tv_jato"] = dict(quadros=jato(), tam=(48, 128), dura=14, longo=True,
                              bones=[RAIZ, DEITA] + [placa(f"j{i}", 26, 80, (0, 0, 48, 128), i * 60 + 10, (0, 0, 0), pai="deita") for i in range(3)],
                              anim=INCLINA)
    EFEITOS["tv_carretel"] = dict(quadros=carretel(), laco=20, tam=(16, 16), dura=30, longo=True,
                                  bones=[RAIZ, DEITA, {"name": "gira", "parent": "deita", "pivot": [0, 0, 0]},
                                         placa("a", 8, 8, (0, 0, 16, 16), 0, (0, -4, 0), pai="gira"), placa("b", 8, 8, (0, 0, 16, 16), 90, (0, -4, 0), pai="gira")],
                                  anim={**INCLINA, "gira": {"rotation": [0, "query.life_time * 900", 0]}})

    def anel(nome, raio, y, tomba):
        b = V.aro(nome, raio, 4, y, 96, 8, 12, "raiz")
        b["pivot"], b["rotation"] = [0, y + 2, 0], [tomba, 0, tomba * .6]
        return b
    fecha = "math.min(1.0, query.life_time * 5.0)"
    EFEITOS["tv_bobina"] = dict(quadros=bobina(), laco=14, tam=(96, 8), dura=BOBINA_DURA + 8,
                                bones=[RAIZ, anel("a", 8, 6, 9), anel("b", 9, 14, -7), anel("c", 7.5, 22, 6)],
                                anim={"raiz": {"scale": [f"math.lerp(2.0, 1.0, {fecha})", "1.0", f"math.lerp(2.0, 1.0, {fecha})"]},
                                      "a": {"rotation": [0, "query.life_time * 70", 0]},
                                      "b": {"rotation": [0, "query.life_time * -100", 0], "position": [0, "math.sin(query.life_time * 260) * 0.8", 0]},
                                      "c": {"rotation": [0, "query.life_time * 130", 0]}})
    EFEITOS["tv_prende"] = dict(quadros=prende(), tam=(48, 48), dura=10, bones=[RAIZ, chao("a", 36, (0, 0, 48, 48), 14), chao("b", 28, (0, 0, 48, 48), 24, giro_y=22)],
                                anim={"a": {"rotation": [0, "query.life_time * 200", 0]}})

    N = 8  # segmentos de 1 bloco: o `longe` diz quantos aparecem (o último, em parte)

    def corrente(larg, uv):
        bones, anim = [RAIZ, DEITA], dict(INCLINA)
        for i in range(N):
            for l, g in (("a", 0), ("b", 90)):
                bones.append(placa(f"s{i}{l}", larg, 16, uv, g, (0, i * 16, 0), pai="deita"))
                k = f"math.clamp(query.property('fendas:longe') - {i}, 0.0, 1.0)"
                anim[f"s{i}{l}"] = {"scale": [f"{k} > 0.0 ? 1.0 : 0.0", k, "1.0"]}
        return bones, anim
    b, a = corrente(9, (0, 0, 16, 16))
    EFEITOS["tv_raio"] = dict(quadros=raios(), tam=(32, 16), dura=7, longo=True, bones=b, anim=a)
    b, a = corrente(8, (0, 0, 8, 16))
    ate = "math.min(8.0, query.property('fendas:longe')) * 16.0"
    b += [placa(f"g{l}", 9, 9, (16, 0, 16, 16), g, (0, -5, 0), pai="deita") for l, g in (("a", 0), ("b", 90))]
    a.update({f"g{l}": {"position": [0, ate, 0]} for l in "ab"})
    EFEITOS["tv_cabo"] = dict(quadros=cabos(), laco=14, tam=(32, 16), dura=26, longo=True, bones=b, anim=a)

    EFEITOS["tv_giro"] = dict(quadros=giro(), laco=20, tam=(64, 64), dura=12,
                              bones=[RAIZ, {"name": "tomba", "parent": "raiz", "pivot": [0, 0, 0], "rotation": [-24, 0, 14]}, chao("a", 22, (0, 0, 64, 64), 0, "tomba")],
                              anim={"a": {"rotation": [0, "query.life_time * -1500", 0]}, "raiz": {"scale": "math.min(1.0, 0.4 + query.life_time * 3.0)"}})
    EFEITOS["tv_varre"] = dict(quadros=varre(), tam=(128, 128), dura=10, bones=[RAIZ, chao("a", 228, (0, 0, 128, 128), 0), chao("b", 200, (0, 0, 128, 128), 3)], anim={"raiz": {"scale": 1.0}})

    EFEITOS["tv_granada"] = dict(quadros=granada(), laco=16, tam=(32, 16), dura=34,
                                 bones=[RAIZ, {"name": "gira", "parent": "raiz", "pivot": [0, 0, 0]},
                                        caixa("corpo", (-2.5, -2.5, -2.5), (5, 5, 5), (0, 0, 8, 8), "gira"),
                                        caixa("cinta", (-2.9, -.7, -2.9), (5.8, 1.4, 5.8), (8, 0, 8, 2), "gira"),
                                        caixa("bico", (-.8, 2.5, -.8), (1.6, 1.6, 1.6), (8, 0, 4, 4), "gira"),
                                        placa("f0", 6, 6, (16, 0, 16, 16), 0, (0, 2.5, 0), pai="gira"), placa("f1", 6, 6, (16, 0, 16, 16), 90, (0, 2.5, 0), pai="gira")],
                                 anim={"gira": {"rotation": ["query.life_time * 520", "query.life_time * 260", 0]}})
    em_pe = [placa(f"p{i}", 34, 34, (96, 0, 48, 48), i * 45, (0, 0, 0)) for i in range(4)]
    EFEITOS["tv_estouro"] = dict(quadros=estouro(), tam=(144, 96), dura=15,
                                 bones=[RAIZ, chao("anel", 96, (0, 0, 96, 96), 2)] + em_pe, anim={"raiz": {"rotation": [0, "query.life_time * 25", 0]}})


BOBINA_DURA = 160  # ticks: BOBINA.dura em classes/tiro_vapor.ts
