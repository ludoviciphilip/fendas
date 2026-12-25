"""Sinais de conjuração: um por domínio, na mão de quem lança. `mg_sinal_<d>` junta (laço enquanto conjura) e
`mg_solta_<d>` é o instante em que a magia sai. Quem escolhe o sinal de cada magia é addon/src/magia/sinais.ts."""
import math
import numpy as np
from PIL import Image

T = 48
M = T / 2
TAU = math.tau


def polar(a, r, ry=None, cx=M, cy=M):
    return (cx + math.cos(a) * r, cy + math.sin(a) * (r if ry is None else ry))


def efeitos(V):
    T1, T2, T3, T4, T5 = V.T1, V.T2, V.T3, V.T4, V.T5

    def chama(c, x, y, a, s):
        """língua apontada para o ângulo `a`, base redonda em (x, y)"""
        ux, uy = math.cos(a), math.sin(a)
        for k, v in ((1, T4), (.66, T3), (.4, T1)):
            L, W = 11 * s * k, 4.2 * s * k
            c.poli([(x + ux * L, y + uy * L), (x - uy * W + ux * L * .2, y + ux * W + uy * L * .2), (x - ux * W, y - uy * W),
                    (x + uy * W + ux * L * .2, y - ux * W + uy * L * .2), (x + uy * W * .5 + ux * L * .7, y - ux * W * .5 + uy * L * .7)], v)

    def gelo(c, x, y, a, s):
        V.cristal(c, x - math.cos(a) * 5 * s, y - math.sin(a) * 5 * s, 11 * s, 3 * s, a + math.pi / 2)

    def faisca(c, x, y, a, s):
        ux, uy = math.cos(a), math.sin(a)
        V.raio_(c, [(x - ux * 6 * s, y - uy * 6 * s), (x - uy * 3 * s, y + ux * 3 * s), (x + uy * 2 * s, y - ux * 2 * s), (x + ux * 7 * s, y + uy * 7 * s)])

    def pingo(c, x, y, a, s):
        ux, uy = math.cos(a), math.sin(a)
        r = 3 * s
        c.poli([(x - ux * r * 2.6, y - uy * r * 2.6), (x - uy * r, y + ux * r), (x + uy * r, y - ux * r)], T4)
        c.disco(x, y, r, T4)
        c.disco(x, y, r * .65, T3)
        c.disco(x - r * .25, y - r * .25, r * .3, T1)

    def quadrado(c, x, y, a, s, v=T2):
        r = 4.5 * s
        pts = [polar(a + i * TAU / 4, r, cx=x, cy=y) for i in range(4)]
        c.linha(pts + pts[:1], v)
        c.disco(x, y, 1.2 * s, T1)

    def estrela(c, x, y, a, s):
        c.estrela(x, y, 6 * s, T3)

    def garra(c, x, y, a, s):
        pts = [polar(a + i * .28, (-6 + i * 2.6) * s, cx=x, cy=y) for i in range(6)]
        for i in range(len(pts) - 1):
            c.linha(pts[i:i + 2], T3 if i < 3 else T2, max(1, int((5 - i) * s * .7)))

    def pena(c, x, y, a, s):
        ux, uy = math.cos(a), math.sin(a)
        L, W = 8 * s, 2.8 * s
        c.poli([(x + ux * L, y + uy * L), (x - uy * W, y + ux * W), (x - ux * L * .7, y - uy * L * .7), (x + uy * W, y - ux * W)], T3)
        c.linha([(x - ux * L, y - uy * L), (x + ux * L * .8, y + uy * L * .8)], T1)

    def espinho(c, x, y, a, s):
        ux, uy = math.cos(a), math.sin(a)
        c.poli([(x + ux * 9 * s, y + uy * 9 * s), (x - uy * 3 * s, y + ux * 3 * s), (x - ux * 2 * s, y - uy * 2 * s), (x + uy * 3 * s, y - ux * 3 * s)], T3)
        c.linha([(x, y), (x + ux * 7 * s, y + uy * 7 * s)], T1)

    def alma(c, x, y, a, s):
        ux, uy = math.cos(a), math.sin(a)
        c.linha([(x - ux * 9 * s, y - uy * 9 * s), (x - ux * 5 * s - uy * 2, y - uy * 5 * s + ux * 2), (x, y)], T4, max(1, int(2 * s)))
        c.disco(x, y, 3.2 * s, T3)
        c.disco(x, y, 2 * s, T1)
        if s > .6:
            c.disco(x - 1, y, .8, .08)
            c.disco(x + 1.4, y, .8, .08)

    def areia(c, x, y, a, s):
        r = 4 * s
        c.losango(x, y, r * .7, r, T3)
        c.losango(x, y, r * .3, r * .45, T1)

    def folha(c, x, y, a, s):
        ux, uy = math.cos(a), math.sin(a)
        L, W = 7 * s, 3.6 * s
        c.poli([(x + ux * L, y + uy * L), (x + ux * L * .2 - uy * W, y + uy * L * .2 + ux * W), (x - ux * L * .7, y - uy * L * .7),
                (x + ux * L * .2 + uy * W, y + uy * L * .2 - ux * W)], T3)
        c.linha([(x - ux * L, y - uy * L), (x + ux * L * .7, y + uy * L * .7)], T1)

    def espelho(c, x, y, a, s):
        r = 5 * s
        for d, v in ((2.5, T5), (0, T2)):
            c.linha([(x + d, y - r), (x + r * .5 + d, y), (x + d, y + r), (x - r * .5 + d, y), (x + d, y - r)], v)
        c.disco(x, y, 1, T1)

    def cubo(c, x, y, a, s):
        r = 3.6 * s
        c.poli([(x, y - r), (x + r, y - r * .5), (x, y), (x - r, y - r * .5)], T2)
        c.poli([(x - r, y - r * .5), (x, y), (x, y + r), (x - r, y + r * .5)], T3)
        c.poli([(x + r, y - r * .5), (x, y), (x, y + r), (x + r, y + r * .5)], T4)

    # ------------------------------------------------ o que cada domínio desenha enquanto junta ------------------------------------------------
    def fogo(c, p, k):
        for i in range(3):                                     # três labaredas enrolando para dentro
            base = p * TAU / 3 + i * TAU / 3
            for j in range(9):
                f = j / 8
                a, r = base + f * 2.5, 19 - 14 * f
                x, y = polar(a, r)
                c.disco(x, y, .8 + 3.3 * f, T4)
                if f > .25:
                    c.disco(x, y, .3 + 2.2 * f, T3)
            x, y = polar(base, 19)
            chama(c, x, y, base - 1.3, .55)
        c.disco(M, M, 6 + (k % 2), T3)
        c.disco(M, M, 4, T2)
        c.disco(M, M, 2.4, T1)

    def f_gelo(c, p, k):
        for i in range(6):                                     # lascas chegando de fora, em duas voltas
            f = (p + (i % 2) * .5) % 1
            a = i * TAU / 6 + .25
            V.cristal(c, *polar(a, 21 - 13 * f), 7 + 3 * f, 2.2 + f, a - math.pi / 2)
        for i in range(6):
            a = i * TAU / 6 - math.pi / 2
            V.cristal(c, M, M, 8 + (i == k % 6) * 3, 2.6, a + math.pi / 2)
        c.losango(M, M, 3, 4, T1)

    def raio(c, p, k):
        rng = np.random.default_rng(40 + k)
        pts = [polar(TAU * i / 3 + p * TAU / 3, 19) for i in range(3)]
        for i, q in enumerate(pts):
            V.raio_(c, V.zigue((M, M), q, 5, 4.5, rng))
            c.losango(*q, 2, 3, T2)
        V.raio_(c, V.zigue(pts[k % 3], pts[(k + 1) % 3], 6, 4, rng), 0)
        c.disco(M, M, 4.5, T3)
        c.estrela(M, M, 8 + (k % 2) * 3, T2)

    def agua(c, p, k):
        def ponto(u):                                           # fita em hélice: a volta da frente é clara e larga, a de trás some atrás
            a = u * TAU * 1.75 - p * TAU
            raio = 9 + 9 * math.sin(math.pi * min(1, u * .85 + .1))
            return (M + math.sin(a) * raio, 43 - u * 33 + math.cos(a) * 3.5), math.cos(a)
        for frente in (False, True):
            for i in range(48):
                (q0, z), (q1, _) = ponto(i / 48), ponto((i + 1) / 48)
                if (z > 0) != frente:
                    continue
                g = 1 + int((7 if frente else 4) * math.sin(math.pi * (i + 2) / 52))
                c.linha([q0, q1], T4 if frente else T5, g)
                if frente and g > 3:
                    c.linha([(q0[0], q0[1] - g * .25), (q1[0], q1[1] - g * .25)], T1 if (i - k * 2) % 9 < 5 else T2, 2)
        (q, _), (r, _) = ponto(1), ponto(.95)
        pingo(c, *q, math.atan2(q[1] - r[1], q[0] - r[0]), 1.3)
        for i in range(3):
            f = (p + i / 3) % 1
            pingo(c, M - 13 + i * 13, 14 - f * 9 + i % 2 * 4, math.pi / 2 * -1, .7 * (1 - f) + .3)

    def realidade(c, p, k):
        def placa(r, ang, dobra, v, g=1):
            pts = []
            for i in range(4):
                x, y = polar(ang + i * TAU / 4, r, cx=0, cy=0)
                pts.append((M + x * dobra, M + y))
            c.linha(pts + pts[:1], v, g)
            return pts
        d = abs(math.cos(p * math.pi))                          # a placa de fora dobra de perfil e volta
        for q in placa(19, -math.pi / 2, .25 + .75 * d, T3, 2):
            c.estrela(q[0], q[1], 4, T2)
        a = placa(12, p * TAU / 4, 1, T2)
        b = placa(12, -p * TAU / 4 + math.pi / 4, 1, T4)
        for i in range(4):
            c.linha([a[i], b[i]], T5)
        c.losango(M, M, 2.5 + (k % 2), 6, T1)

    def luz(c, p, k):
        for i in range(8):
            a = i * TAU / 8 + p * TAU / 8
            r = 21 if i % 2 == 0 else 14
            r *= .85 + .15 * math.sin(p * TAU + i * 1.7)
            c.poli([polar(a - .16, 5), polar(a, r), polar(a + .16, 5)], T3)
            c.linha([polar(a, 4), polar(a, r * .7)], T2)
        for i in range(4):
            c.estrela(*polar(-p * TAU / 4 + i * TAU / 4 + .4, 17), 4, T2)
        c.disco(M, M, 6, T2)
        c.disco(M, M, 4, T1)

    def sombra(c, p, k):
        for i in range(5):
            a0 = i * TAU / 5 - p * TAU / 5
            pts = [polar(a0 + j * .26, 22 - j * 2.3 + math.sin(p * TAU + j) * 1.2) for j in range(8)]
            for j in range(7):
                c.linha(pts[j:j + 2], T4 if j < 3 else T3, 1 + int(3.5 * math.sin(math.pi * (j + .6) / 8)))
            c.linha(pts[3:6], T2)
        c.disco(M, M, 7.5, T3)
        c.disco(M, M, 5.8, .08)
        c.losango(M, M, 1.5, 4 + (k % 2), T1)

    def bencao(c, p, k):
        c.oval(M, 11, 13, 4.5, T3)
        c.oval(M, 11, 9, 2.4, 0)
        c.linha([(M - 9, 9), (M, 7.5), (M + 9, 9)], T1)
        bate = math.sin(p * TAU) * .28
        for s in (-1, 1):
            for i in range(4):
                a = (-.85 + i * .34 + bate) if s > 0 else (math.pi + .85 - i * .34 - bate)
                x0, y0 = M + s * 3, 30
                L = 19 - i * 3
                pena(c, x0 + math.cos(a) * L * .55, y0 + math.sin(a) * L * .55, a, L / 14)
        c.estrela(M, 29, 8, T2)
        for i in range(3):
            y = 44 - ((p + i / 3) % 1) * 26
            c.estrela(M - 8 + i * 8, y, 3.5, T2)

    def maldicao(c, p, k):
        for i in range(8):                                     # coroa de espinhos fechando
            a = i * TAU / 8 + p * TAU / 8
            r = 18 - 3 * math.sin(p * TAU)
            c.linha([polar(a, r), polar(a + .4, r + 2), polar(a + .8, r)], T4, 2)
            espinho(c, *polar(a, r), a + math.pi + .35, .8)
        abre = [6, 6, 5, 3, 1, 3, 5, 6][k]
        c.poli([(M - 11, M), (M - 4, M - abre), (M + 4, M - abre), (M + 11, M), (M + 4, M + abre), (M - 4, M + abre)], T3)
        if abre > 2:
            c.losango(M, M, 2.4, abre, .08)
            c.linha([(M, M - abre + 1), (M, M + abre - 1)], T1)
        c.linha([(M - 3, M + 8), (M - 3, M + 10 + p * 9)], T4, 2)

    def necromancia(c, p, k):
        for i in range(3):
            a = i * TAU / 3 + p * TAU / 3
            alma(c, *polar(a, 17, 15), a + math.pi / 2, 1.05)
        y = M + round(math.sin(p * TAU))
        c.oval(M, y - 2, 8, 7.5, T3)
        c.poli([(M - 5, y + 3), (M + 5, y + 3), (M + 4, y + 8), (M - 4, y + 8)], T3)
        c.oval(M - .5, y - 3, 5.5, 5, T2)
        for s in (-3.6, 3.6):
            c.disco(M + s, y - 1, 2.6, .08)
            c.disco(M + s, y - 1, .9, T1)
        c.poli([(M, y + 1), (M + 1.5, y + 4), (M - 1.5, y + 4)], .08)
        for s in (-2, 0, 2):
            c.linha([(M + s, y + 6), (M + s, y + 8)], .08)

    def tempo(c, p, k):
        for i in range(12):
            a = i * TAU / 12 - math.pi / 2
            aceso = i == int(p * 12) % 12
            c.linha([polar(a, 18), polar(a, 22 if aceso or i % 3 == 0 else 20)], T1 if aceso else T3, 2 if i % 3 == 0 else 1)
        for s in (-1, 1):                                       # ampulheta
            c.poli([(M, M), (M - 7, M + s * 12), (M + 7, M + s * 12)], T4)
            c.linha([(M - 8, M + s * 12), (M + 8, M + s * 12)], T2, 2)
        h = 7 * (1 - p)
        c.poli([(M, M - 2), (M - h * .55, M - 2 - h), (M + h * .55, M - 2 - h)], T2)
        c.poli([(M, M + 11 - 7 * p), (M - 5, M + 11), (M + 5, M + 11)], T2)
        c.linha([(M, M), (M, M + 9)], T1)
        a = -p * TAU
        c.linha([polar(a, 13), polar(a, 17)], T1, 2)

    def vida(c, p, k):
        for i in range(3):
            a = i * TAU / 3 + p * TAU / 3 - math.pi / 2
            pts = [polar(a + j * .22, 2 + j * 2.6) for j in range(7)]
            c.linha(pts, T5, 3)
            c.linha(pts, T4)
            folha(c, *polar(a + 1.32, 17), a + 1.9, 1.05)
            folha(c, *polar(a + .5, 10), a - .5 + math.sin(p * TAU) * .3, .7)
        for i in range(5):
            c.disco(*polar(i * TAU / 5 - p * TAU / 5, 4.5), 2.6, T2)
        c.disco(M, M, 2.6, T1)

    def ilusao(c, p, k):
        d = 7 * math.sin(p * TAU)

        def mascara(x, v, cheia):
            pts = [(x - 10, M - 10), (x, M - 13), (x + 10, M - 10), (x + 8, M + 4), (x, M + 14), (x - 8, M + 4)]
            if cheia:
                c.poli(pts, T3)
            c.linha(pts + pts[:1], v, 1)
            for s in (-1, 1):
                c.poli([(x + s * 2, M - 3), (x + s * 7, M - 5), (x + s * 5, M)], .08 if cheia else v)
        mascara(M - 8 - d * .6, T5, False)
        mascara(M + 8 + d * .6, T4, False)
        mascara(M, T1, True)
        c.linha([(M, M - 11), (M, M - 6)], T1)
        for i in range(4):
            y = (p * 48 + i * 12) % 48
            c.linha([(M - 16, y), (M - 12, y)], T2)
            c.linha([(M + 12, 48 - y), (M + 16, 48 - y)], T2)

    def transmutacao(c, p, k):
        pts = [polar(i * TAU / 3 - math.pi / 2, 14) for i in range(3)]
        c.linha(pts + pts[:1], T3, 2)
        inv = [polar(i * TAU / 3 + math.pi / 2, 7) for i in range(3)]
        c.linha(inv + inv[:1], T2)
        for i, q in enumerate(pts):
            c.disco(*q, 3, T2 if (k // 2 + i) % 3 else T1)
        for i in range(3):
            a = i * TAU / 3 + math.pi / 6 + p * TAU / 3
            x, y = polar(a, 18)
            (cubo, areia, quadrado)[(i + (p > .5)) % 3](c, x, y, a, 1.1)
        c.losango(M, M + 1, 2, 3 + (k % 2) * 2, T1)

    def adivinhacao(c, p, k):
        abre = 8 + round(math.sin(p * TAU) * 1.5)
        cima = [(M - 17, M), (M - 9, M - abre * .8), (M, M - abre), (M + 9, M - abre * .8), (M + 17, M)]
        baixo = [(M + 9, M + abre * .8), (M, M + abre), (M - 9, M + abre * .8)]
        c.poli(cima + baixo, T3)
        c.linha(cima + baixo + cima[:1], T2, 2)
        c.disco(M, M, 6, T5)
        c.disco(M, M, 3.5, .08)
        c.estrela(M + 2, M - 2, 4, T1)
        for i in range(5):
            a = math.pi + (i + .5) * math.pi / 5
            c.linha([polar(a, 13, 11), polar(a, 17 + 3 * ((k + i) % 3 == 0), 15 + 3 * ((k + i) % 3 == 0))], T2)
        c.estrela(*polar(p * TAU + .8, 20, 18), 5, T2)
        c.estrela(M, M + 18, 4, T3)

    h = V.h
    DOMINIOS = {
        "fogo": (V.BRASA, fogo, chama),
        "gelo": (V.GELO, f_gelo, gelo),
        "raio": (V.RAIO, raio, faisca),
        "agua": (V.MAR, agua, pingo),
        "realidade": (h("ffffff e6fbff 8fe3ff 5aa6f0 6a55c8 241c5c"), realidade, quadrado),
        "luz": (V.OURO, luz, estrela),
        "sombra": (V.TREVAS, sombra, garra),
        "bencao": (h("ffffff fff6cf ffe08a bfe6ff 6ea8e8 33508f"), bencao, pena),
        "maldicao": (h("fde8ff e58cf0 b23fc4 7a1f86 4a0f55 1c0624"), maldicao, espinho),
        "necromancia": (V.ESPECTRO, necromancia, alma),
        "tempo": (h("ffffff fff2c4 e8c46a 9a8fd0 54529c 23204a"), tempo, areia),
        "vida": (h("fffff0 eaffb0 9fe36a 4aa84a 27703a 123a22"), vida, folha),
        "ilusao": (V.ESPELHO, ilusao, espelho),
        "transmutacao": (h("fff8e0 ffd98a e8a04a 5fc4b0 2f7a80 143c48"), transmutacao, cubo),
        "adivinhacao": (V.NOITE, adivinhacao, estrela),
    }

    def solta(forma, k):
        c = V.Tela(T, T)
        t = k / 6
        r = 5 + 16 * (1 - (1 - t) ** 2)
        if k < 4:
            c.estrela(M, M, 23 - k * 5, T2)
            c.losango(M, M, 6 - k, 6 - k, T1)
        for i in range(5):
            if k > 4 and (i + k) % 2 == 0:
                continue
            a = i * TAU / 5 - math.pi / 2 + t * .5
            x, y = polar(a, min(r, 17))
            forma(c, x, y, a, 1.55 - t * .85)
            if 2 <= k <= 4:
                forma(c, *polar(a + TAU / 10, r * .62), a + TAU / 10, .7 - t * .3)
        return c

    out = {}
    vazio = Image.new("RGBA", (T, T))
    for nome, (pal, junta, forma) in DOMINIOS.items():
        quadros = []
        for k in range(8):
            c = V.Tela(T, T)
            junta(c, k / 8, k)
            quadros.append(c.rgba(pal))
        anim = {"raiz": {"scale": "math.lerp(0.35, 1.0, math.min(1.0, query.life_time * 4.0))"}}
        out[f"mg_sinal_{nome}"] = dict(quadros=quadros, laco=14, tam=(T, T), dura=30, anim=anim,
                                       bones=[V.RAIZ, V.pe("a", 8, 8, T, T, 0, (0, -4, 0)), V.pe("b", 8, 8, T, T, 90, (0, -4, 0))])
        out[f"mg_solta_{nome}"] = dict(quadros=[solta(forma, k).rgba(pal) for k in range(7)] + [vazio], tam=(T, T), dura=8,
                                       anim={"raiz": {"scale": 1.0}},
                                       bones=[V.RAIZ, V.pe("a", 14, 14, T, T, 0, (0, -7, 0)), V.pe("b", 14, 14, T, T, 90, (0, -7, 0))])
    return out
