"""Efeitos das foices lendárias (0.16.4), prefixo fl_. Disparados por src/classes/foice_lendarias.ts.
Última Colheita: a ceifada violeta, a estrela presa no inimigo, o fio de luz por onde ela volta e o estouro da chegada no aro.
Três Badaladas: a onda no chão, o sino de luz sobre a cabeça, a marca do cabo e o sino rachado de quando levam o resto."""
import math

import numpy as np
from PIL import Image, ImageDraw

TAU = math.tau


def efeitos(V):
    h = V.h
    CEIFA = h("ffffff fff3c4 d8c4ff 9a7cf0 5340b4 1c1656")   # fio de ouro pálido sobre a noite
    LUZ = h("ffffff fff8cf ffdf6a ffb02e 7a5ad8 24165c")     # estrela: miolo de ouro, halo violeta
    SINO = h("ffffff fff2c4 ffd46a e09a2c 8a5620 2e1c10")
    RAIZ = V.RAIZ
    E = {}

    def cruz(lado, T, n=2, y=None):
        y = -lado / 2 if y is None else y
        return [V.pe(f"p{i}", lado, lado, T, T, i * 180 / n, (0, y, 0)) for i in range(n)]

    def quadro(c, pal):
        return V.pinta(np.clip(c, 0, 1), pal)

    def borda(c):
        """contorno escuro de 1 px: a estrela e o sino se leem de noite e de dia"""
        m = c > 0
        v = np.zeros_like(m)
        v[1:] |= m[:-1]; v[:-1] |= m[1:]; v[:, 1:] |= m[:, :-1]; v[:, :-1] |= m[:, 1:]
        return np.where(v & ~m, .06, c)

    # ---------------- a estrela presa ----------------
    def ponta5(t, cx, cy, r, ri, v, giro=0.0):
        P = []
        for k in range(10):
            a = -math.pi / 2 + k * math.pi / 5 + giro
            q = r if k % 2 == 0 else ri
            P.append((cx + q * math.cos(a), cy + q * math.sin(a)))
        t.poli(P, v)

    q = []
    for k in range(8):
        s = math.sin(k / 8 * TAU)
        t = V.Tela(32, 32)
        r = 12.5 + 1.6 * s
        for a in range(4):                                  # quatro raios finos que pulsam
            d = a * math.pi / 2 + math.pi / 4
            t.linha([(16 + math.cos(d) * 7, 16 + math.sin(d) * 7), (16 + math.cos(d) * (13 + 2.5 * s), 16 + math.sin(d) * (13 + 2.5 * s))], .3)
        ponta5(t, 16, 16.5, r, r * .46, .45)
        ponta5(t, 16, 16.5, r * .78, r * .37, .72)
        ponta5(t, 16, 16.5, r * .46, r * .24, 1.0)
        q.append(quadro(borda(np.asarray(t.im) / 255), LUZ))
    E["fl_estrela"] = dict(quadros=q, laco=10, tam=(32, 32), dura=70, bones=[RAIZ] + cruz(12, 32),
                           anim={"raiz": {"scale": "query.life_time < 0.12 ? 0.4 + query.life_time * 11.0 : (query.life_time < 0.25 ? 1.72 - (query.life_time - 0.12) * 5.5 : 1.0)",
                                          "rotation": [0, "query.life_time * 110.0", 0]}})

    # ---------------- o fio de luz da volta: 1 bloco por unidade de fendas:longe ----------------
    q = []
    for k in range(9):
        u = k / 8
        y, x = np.mgrid[0:64, 0:16] + .5
        d = np.abs(x - 8)
        meia = 2.6 * (1 - u * .75)
        c = np.where(d < meia, np.where(d < meia * .4, .95 - u * .5, .6 - u * .3), 0)
        c = np.where(((y // 3 + k) % 5 < u * 4.2), 0, c)     # o fio se desfaz em contas
        q.append(quadro(c, LUZ))
    q.append(Image.new("RGBA", (16, 64)))
    uv = {"uv": [16, 64], "uv_size": [-16, -64]}
    cubo = [{"origin": [-2.5, 0, -16], "size": [5, 0, 16], "uv": {"up": uv}}]
    E["fl_fio"] = dict(quadros=q, tam=(16, 64), dura=12, longo=True, bones=[
        RAIZ, {"name": "mira", "parent": "raiz", "pivot": [0, 0, 0]},
        {"name": "a", "parent": "mira", "pivot": [0, 0, 0], "cubes": cubo},
        {"name": "b", "parent": "mira", "pivot": [0, 0, 0], "rotation": [0, 0, 90], "cubes": cubo}],
        anim={"mira": {"rotation": ["query.property('fendas:inclina')", 0, 0]}, "a": {"scale": [1.0, 1.0, "query.property('fendas:longe')"]},
              "b": {"scale": [1.0, 1.0, "query.property('fendas:longe')"]}})

    # ---------------- a chegada no aro ----------------
    y, x = np.mgrid[0:64, 0:64] + .5
    raio, ang = np.hypot(x - 32, y - 32) / 32, np.arctan2(y - 32, x - 32)
    fino = np.abs(np.sin(ang * 5 + .3))
    alto = np.where(np.floor((ang / TAU + .5) * 10) % 2 == 0, 1.0, .68)    # raios longos e curtos
    ruido = np.random.default_rng(41).random((64, 64))
    q = []
    for k in range(10):
        u = k / 9
        abre, some = min(1.0, .35 + u * 1.4), float(V.suave(.4, 1, u))
        lim = alto * abre * (.3 + .7 * fino ** 2.5)
        c = np.where(raio < lim, np.clip(1.15 - raio / np.maximum(lim, .01) * .8 - some * .5, .05, 1), 0)
        c = np.maximum(c, np.where(raio < .24 * (1 - some), 1, 0))
        c = np.maximum(c, np.where(np.abs(raio - abre * .9) < .07 * (1 - some * .6), .65 - some * .3, 0))   # o aro
        q.append(quadro(np.where(ruido < some * .7, 0, c), LUZ))
    q.append(Image.new("RGBA", (64, 64)))
    E["fl_colheu"] = dict(quadros=q, tam=(64, 64), dura=12, bones=[RAIZ] + cruz(30, 64),
                          anim={"raiz": {"scale": "math.lerp(0.6, 1.15, math.min(1.0, query.life_time * 4.0))"}})

    # ---------------- a ceifada larga ----------------
    E["fl_ceifa"] = {**V.EFEITOS["corte"], "quadros": V.lua(N=12, arco=250, pal=CEIFA, grosso=.46, seed=21), "dura": 13}

    # ---------------- a onda da badalada: raio 3 com tam 1 (chão, 6 blocos de lado) ----------------
    T = 128
    y, x = np.mgrid[0:T, 0:T] + .5
    r = np.hypot(x - T / 2, y - T / 2) / (T / 2)
    a = np.arctan2(y - T / 2, x - T / 2)
    rng = np.random.default_rng(73)
    ruido = rng.random((T // 2, T // 2)).repeat(2, 0).repeat(2, 1)
    q = []
    for k in range(13):
        frente = min(.97, .97 * (k + 1) / 4)                    # chega na borda junto com o dano
        some = max(0, (k - 4) / 9)
        c = np.where((r <= frente) & (r > frente - .028), 1.0 - some * .45, 0)               # a frente, fina: não cobre os pés
        c = np.maximum(c, np.where((r <= frente - .028) & (r > frente - .075) & (ruido > .45), .6 - some * .3, 0))
        for f, v in ((.74, .62), (.5, .42)):                    # os ecos do toque
            c = np.maximum(c, np.where(np.abs(r - frente * f) < .016, v - some * .25, 0))
        raios = (np.abs(np.sin(a * 14)) < .13) & (r < frente - .12) & (r > frente - .12 - .18 * (1 - some))
        c = np.maximum(c, np.where(raios, .55 - some * .25, 0))
        c = np.where(ruido < some * .85, 0, c)
        q.append(quadro(c, SINO))
    q.append(Image.new("RGBA", (T, T)))
    E["fl_onda"] = dict(quadros=q, tam=(T, T), dura=14, bones=[RAIZ, V.plano("a", 96, T, y=.8, pai="raiz")],
                        anim={"raiz": {"scale": [1.0, 1.0, 1.0]}})

    # ---------------- o sino de luz ----------------
    def sino(t, cx, cy, ang, abre=0.0, lado=0):
        """sino 30x30 pendurado em (cx, cy); `lado` -1/+1 desenha só a metade (o rachado)"""
        perfil = [(0, -13), (5, -12), (8, -8), (9, 0), (10, 6), (14, 11), (15, 14)]
        P = [(px, py) for px, py in perfil] + [(-px, py) for px, py in reversed(perfil)]
        if lado:
            dente = [(0, -13), (2, -7), (-2, -2), (3, 3), (-1, 8), (2, 14)]
            P = ([(px * lado, py) for px, py in perfil] + [(px, py) for px, py in reversed(dente)])
        c, s = math.cos(ang), math.sin(ang)
        roda = lambda pts: [(cx + px * c - (py + 13) * s + abre, cy + px * s + (py + 13) * c) for px, py in pts]
        t.poli(roda(P), .42)
        t.linha(roda(P + [P[0]]), .78, 2)
        aro = [(-15, 14), (15, 14)] if not lado else [(2 * 1, 14), (15 * lado, 14)]
        t.linha(roda(aro), 1.0, 2)
        if not lado:
            t.linha(roda([(-7, -7), (-8, 4)]), .95, 2)          # brilho
            t.linha(roda([(-10, 8), (10, 8)]), .72)
            bx, by = roda([(math.sin(ang * -3) * 6, 18)])[0]
            t.disco(bx, by, 3, .95)
            ax, ay = roda([(0, -13)])[0]
            t.disco(ax, ay - 2, 2.5, .7)

    q = []
    for k in range(11):
        u = k / 10
        t = V.Tela(48, 48)
        sino(t, 24, 7, math.sin(u * TAU * 1.5) * .42 * (1 - u * .6))
        if k < 7:                                              # as linhas do som, dos dois lados
            for i, d in enumerate((17, 21)):
                if k >= i * 2:
                    for s in (-1, 1):
                        t.linha([(24 + s * (d - 1), 18), (24 + s * (d + 1 + k * .3), 24), (24 + s * (d - 1), 30)], .7 - i * .2)
        c = borda(np.asarray(t.im) / 255)
        some = max(0, (u - .55) / .45)
        yy, xx = np.mgrid[0:48, 0:48]
        c = np.where(((xx // 2 + yy // 2 * 3) % 7) < some * 7, 0, c)
        q.append(quadro(c, SINO))
    q.append(Image.new("RGBA", (48, 48)))
    E["fl_sino"] = dict(quadros=q, tam=(48, 48), dura=14, bones=[RAIZ] + cruz(22, 48, y=-11),
                        anim={"raiz": {"scale": "query.life_time < 0.1 ? 0.6 + query.life_time * 5.0 : 1.1"}})

    # ---------------- o sino rachado ----------------
    q = []
    for k in range(13):
        u = k / 12
        t = V.Tela(64, 64)
        cai = max(0, u - .3) ** 2 * 44
        abre = 1 + min(1, u * 4) * 3 + max(0, u - .3) * 14
        for lado in (-1, 1):
            sino(t, 32, 10 + cai, lado * (.04 + max(0, u - .3) * .9), lado * abre, lado)
        if u < .35:
            t.linha([(32, 4), (35, 14), (29, 21), (37, 30), (31, 40)], 1.0, 2)
        c = borda(np.asarray(t.im) / 255)
        some = max(0, (u - .5) / .5)
        yy, xx = np.mgrid[0:64, 0:64]
        c = np.where(((xx // 3 * 5 + yy // 3 * 3) % 8) < some * 8, 0, c)
        q.append(quadro(c, V.h("ffffff e8dcc0 b9a070 7d6438 4a3820 1c140c")))
    q.append(Image.new("RGBA", (64, 64)))
    E["fl_racha"] = dict(quadros=q, tam=(64, 64), dura=20, bones=[RAIZ] + cruz(30, 64, y=-18), anim={"raiz": {"scale": 1.0}})

    # ---------------- onde o cabo bate ----------------
    q = []
    rng = np.random.default_rng(91)
    trincas = []
    for i in range(7):
        ang = i * TAU / 7 + rng.uniform(-.25, .25)
        pts, px, py = [(32, 32)], 32, 32
        for j in range(3):
            d = rng.uniform(6, 10)
            ang2 = ang + rng.uniform(-.5, .5)
            px, py = px + math.cos(ang2) * d, py + math.sin(ang2) * d
            pts.append((px, py))
        trincas.append(pts)
    for k in range(10):
        u = k / 9
        t = V.Tela(64, 64)
        for pts in trincas:
            n = 2 + min(2, k)
            t.linha(pts[:n], .45, 3)
            t.linha(pts[:n], max(.3, 1 - u), 1)
        if k < 3:
            t.estrela(32, 32, 16 - k * 3, .9)
        c = np.asarray(t.im) / 255
        yy, xx = np.mgrid[0:64, 0:64]
        some = max(0, (u - .5) / .5)
        c = np.where(((xx // 2 * 3 + yy // 2 * 5) % 9) < some * 9, 0, c)
        q.append(quadro(c, SINO))
    q.append(Image.new("RGBA", (64, 64)))
    E["fl_batida"] = dict(quadros=q, tam=(64, 64), dura=16, bones=[RAIZ, V.plano("a", 38, 64, y=.6, pai="raiz")], anim={"raiz": {"scale": 1.0}})
    return E
