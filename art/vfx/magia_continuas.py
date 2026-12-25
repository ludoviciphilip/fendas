"""Magias contínuas (src/magia/continuas.ts): o jorro em laço que segue a mira, com começo e fim próprios.
No jorro o pé da textura é a boca do cajado e o alto é a ponta; o script estica até onde a parede deixar."""
import math

import numpy as np
from PIL import Image

TAU = math.tau
N = 8
DURA = 600


def efeitos(V):
    T1, T2, T3, T4, T5 = V.T1, V.T2, V.T3, V.T4, V.T5
    out = {}

    def jorro(nome, W, H, pal, pinta, larg, comp, giros, borda=True):
        quadros = []
        for k in range(N):
            c = V.Tela(W, H)
            pinta(c, k, k / N, np.random.default_rng(31 + k))
            quadros.append(c.rgba(pal, borda))
        abre = "math.min(1.0, 0.2 + query.life_time * 4.0)"
        out[nome] = dict(quadros=quadros, laco=16, tam=(W, H), dura=DURA, longo=True,
                         anim={"deita": {"rotation": ["query.property('fendas:inclina')", 0, 0]},
                               "estica": {"scale": [abre, f"query.property('fendas:longe') * 16.0 / {comp}.0 * {abre}", abre]}},
                         bones=[V.RAIZ, {"name": "deita", "parent": "raiz", "pivot": [0, 0, 0], "rotation": [90, 0, 0]}, {"name": "estica", "parent": "deita", "pivot": [0, 0, 0]}]
                         + [V.pe(f"p{i}", larg, comp, W, H, g, pai="estica") for i, g in enumerate(giros)])

    def pontas(nome, pal, motivo):
        """o estouro na boca ao começar e o que sobra quando para"""
        def quadros(n, pinta):
            fora = []
            for k in range(n):
                c = V.Tela(32, 32)
                pinta(c, k / n)
                fora.append(c.rgba(pal))
            return fora + [Image.new("RGBA", (32, 32))]

        def ini(c, t):
            r = 4 + 12 * t
            if t < .5:
                c.estrela(16, 16, 15 - 14 * t, T2)
                c.disco(16, 16, 6 - 6 * t, T1)
            for i in range(7):
                a = i * TAU / 7 + t
                motivo(c, 16 + math.cos(a) * r, 16 + math.sin(a) * r, 3.6 * (1 - t * .6), a)

        def fim(c, t):
            for i in range(6):
                a = i * TAU / 6 + .4
                motivo(c, 16 + math.cos(a) * (3 + 9 * t), 16 + math.sin(a) * (3 + 7 * t) - 8 * t * t, 3.4 * (1 - t), a + t * 3)

        cruz = [V.RAIZ] + [V.pe(f"p{i}", 16, 16, 32, 32, g, (0, -8, 0)) for i, g in enumerate((0, 90))]
        for sufixo, n, pinta, dura in (("ini", 6, ini, 8), ("fim", 7, fim, 11)):
            out[f"{nome}_{sufixo}"] = dict(quadros=quadros(n, pinta), tam=(32, 32), dura=dura, bones=cruz, anim={"raiz": {"scale": 1.0}})

    # ---------------- rajada de fogo: cone que ferve, línguas correndo para fora ----------------
    W, H = 96, 128

    def rajada(c, k, u, rng):
        M, base = W / 2, H - 1

        def meia(f):
            return 3 + 40 * f ** .85
        for esc, v, ate in ((.82, T4, .74), (.58, T3, .6), (.34, T2, .46), (.15, T1, .32)):
            esq, dir_ = [], []
            for i in range(11):
                f = i / 10 * ate
                t = math.sin(f * 21 - u * TAU * 2 + esc * 9) * .24 + math.sin(f * 37 - u * TAU * 3) * .14
                q = max(1.5, meia(f) * esc * (1 + t))
                esq.append((M - q, base - f * (H - 6)))
                dir_.append((M + q, base - f * (H - 6)))
            alto, q = base - ate * (H - 6), meia(ate) * esc
            coroa = []                                        # a ponta se abre em línguas, sem corte reto
            for j in range(9):
                x = M - q + j * q / 4
                sobe = (H * .2 if j % 2 else -H * .02) * (.7 + .5 * math.sin(j * 2.3 + u * TAU * 2 + esc * 5))
                coroa.append((x + math.sin(u * TAU + j) * 3, alto - sobe * (.5 + esc * .6)))
            c.poli(esq + coroa + dir_[::-1], v)
        for i in range(12):                                   # riscos escuros que correm dentro do fogo
            v = (u + i * .253) % 1
            x, y = M + math.sin(i * 4.1) * meia(v * .7) * .55, base - v * .7 * (H - 6)
            c.linha([(x, y), (x + math.sin(i) * 2, y - 9)], T4 if i % 2 else T3, 2)
        for i in range(18):                                   # línguas soltas que voam até a ponta
            v = (u + i * .381) % 1
            lado = math.sin(i * 2.4)
            f = .3 + v * .66
            x, y = M + lado * meia(f) * .85, base - f * (H - 12)
            V.lingua(c, x, y, 3 + 6 * v * (1 - v * .5), 12 + 24 * v * (1 - v * .6), lado * 5, T3 if v < .55 else T4)
        for i in range(14):
            v = (u + i * .217) % 1
            x, y = M + math.sin(i * 5.1) * meia(v) * 1.05, base - v * (H - 6)
            c.losango(x, y, 1.2, 2.6, T1 if i % 3 == 0 else T2)

    jorro("mg_rajada", W, H, V.BRASA, rajada, 58, 112, (0, 58, -58))
    pontas("mg_rajada", V.BRASA, lambda c, x, y, r, a: V.lingua(c, x, y + r, r, r * 2.6, math.cos(a) * r * .6, T3))

    # ---------------- jato glacial: fio branco com lascas em espiral ----------------
    def gelo(c, k, u, rng):
        M = 16
        for y in range(0, 128, 4):
            q = 5.5 + 2 * math.sin(y * .21 + u * TAU * 2)
            c.linha([(M, y), (M, y + 4)], T4, round(q * 2))
            c.linha([(M, y), (M, y + 4)], T3, max(1, round(q * 1.2)))
        c.linha([(M, 0), (M, 127)], T1, 4)
        for fase, v in ((0, T2), (math.pi, T3)):
            pts = [(M + math.sin(y * .16 + u * TAU + fase) * 11, y) for y in range(0, 128, 4)]
            c.linha(pts, v, 2)
        for i in range(9):
            f = (u + i / 9) % 1
            x = M + math.sin(f * TAU * 2 + i * 2.1) * 10
            V.cristal(c, x, 130 - f * 130, 13 + (i % 3) * 4, 4, math.sin(i * 3) * .5)

    jorro("mg_jato_gelo", 32, 128, V.GELO, gelo, 18, 96, (0, 60, 120))
    pontas("mg_jato_gelo", V.GELO, lambda c, x, y, r, a: V.cristal(c, x, y + r, r * 2.4, r * .7, a + math.pi / 2))

    # ---------------- corrente de raios: feixe trêmulo com galhos ----------------
    def raio(c, k, u, rng):
        M = 16
        for g, amp, passo in ((4, 6, 14), (2, 11, 11), (1, 13, 9)):
            pts = [(M, 127)] + [(M + rng.uniform(-amp, amp), 127 - y) for y in range(passo, 120, passo)] + [(M, 0)]
            if g:
                V.raio_(c, pts, g)
            else:
                c.linha(pts, T4, 1)
        for _ in range(4):
            y = rng.integers(12, 116)
            s = rng.choice([-1, 1])
            c.linha([(M, y), (M + s * 7, y - 4), (M + s * 6, y - 10), (M + s * 13, y - 16)], T2, 1)
        c.estrela(M, 122, 8, T2)
        c.estrela(M, 5, 9, T2)

    jorro("mg_feixe_raio", 32, 128, V.RAIO, raio, 18, 96, (0, 90), False)
    pontas("mg_feixe_raio", V.RAIO, lambda c, x, y, r, a: V.raio_(c, [(x - r, y - r), (x + r * .3, y), (x - r * .3, y + r * .2), (x + r, y + r)], 0))

    # ---------------- maré: três ondas em fita com cristas de espuma ----------------
    def mare(c, k, u, rng):
        M = 32

        def meia(f):
            return 5 + 24 * f ** .7
        esq, dir_ = [], []                                    # o corpo d'água, de borda ondulada
        for i in range(17):
            f = i / 16 * .92
            q = meia(f) * (.62 + .14 * math.sin(f * 23 - u * TAU * 2))
            esq.append((M - q, 127 - f * 122))
            dir_.append((M + q * (1 + .12 * math.sin(f * 17 - u * TAU * 3)), 127 - f * 122))
        c.poli(esq + dir_[::-1], T4)
        for i in range(7):                                    # correnteza por dentro
            f = (u + i * .143) % 1
            x, y = M + math.sin(i * 3.3) * meia(f) * .35, 127 - f * 108
            c.linha([(x, y), (x + math.sin(i + u * TAU) * 3, y - 16)], T3 if i % 2 else T2, 3)
        for i, (fase, v, g) in enumerate(((0, T4, 7), (2.1, T3, 5), (4.2, T4, 6))):
            pts = [(M + math.sin(f * 9 - u * TAU + fase) * meia(f) * .75, 127 - f * 122) for f in [j / 24 for j in range(25)]]
            for j in range(24):
                c.linha(pts[j:j + 2], v, max(2, round(g * (.4 + j / 24))))
                if j % 5 != 2:
                    c.linha(pts[j:j + 2], T2, 2)
        for i in range(5):                                    # cristas que avançam
            f = (u + i / 5) % 1
            y, q = 127 - f * 118, meia(f)
            arco = [(M + q * math.cos(a), y - math.sin(a) * q * .45) for a in [math.pi * j / 10 for j in range(11)]]
            c.linha(arco, T3, 4)
            c.linha([(x, z - 2) for x, z in arco[1:-1]], T1, 1)
        for i in range(12):
            f = (u + i * .29) % 1
            V.gota(c, M + math.sin(i * 4.7) * meia(f), 124 - f * 116, 1.7, 2)

    jorro("mg_mare", 64, 128, V.MAR, mare, 44, 96, (0, 40, -40))
    pontas("mg_mare", V.MAR, lambda c, x, y, r, a: V.gota(c, x, y, r * .8, 2))
    return out
