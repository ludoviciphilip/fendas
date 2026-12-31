"""Efeitos em entidade das técnicas de tiro, equipe cordas (classes/tiro_cordas.ts). Chamado pelo gen_vfx.py.
Todo nome começa com `tc_`. Latão, couro e faísca âmbar, desenhados quadro a quadro; nada de branco nem de fumaça."""
import math

import numpy as np
from PIL import Image

PREFIXO = "tc_"
EFEITOS: dict = {}


def registra(V):
    h = V.h
    LATAO = h("ffe7a0 eec25a c08a38 87601f 57391a 2a1a0c")
    AMBAR = h("fff0b4 ffd05c ffa62a de6c16 95390c 40180a")
    COURO = h("d09a62 a8713f 7e4e2a 5a351c 3c2314 201208")
    FERRO = h("b8bfc0 8b9294 666d71 474d52 2e3338 191c20")
    TEIXO = h("c99a5e a97c46 87602f 66461f 462e14 24170a")
    T1, T2, T3, T4, T5 = 1.0, .75, .6, .45, .28

    class Q:
        """um quadro com várias paletas: cada camada é uma Tela pintada com a sua"""
        def __init__(self, w, h_):
            self.w, self.h, self.c = w, h_, []

        def tela(self, pal):
            t = V.Tela(self.w, self.h)
            self.c.append((t, pal))
            return t

        def pinta(self, borda=True):
            im = Image.new("RGBA", (self.w, self.h))
            for t, pal in self.c:
                im.alpha_composite(t.rgba(pal, borda))
            return im

    def fecha(q):
        return q + [Image.new("RGBA", q[0].size)]

    def anel(t, cx, cy, r, v, n=12, giro=0.0, dente=2.0, g=1, vao=.55):
        """aro de engrenagem: n arcos curtos e um dente para fora em cada um"""
        for i in range(n):
            a0 = giro + i * 2 * math.pi / n
            pts = [(cx + math.cos(a0 + k * 2 * math.pi / n * vao / 4) * r, cy + math.sin(a0 + k * 2 * math.pi / n * vao / 4) * r) for k in range(5)]
            t.linha(pts, v, g)
            a = a0 + math.pi / n * vao
            t.linha([(cx + math.cos(a) * r, cy + math.sin(a) * r), (cx + math.cos(a) * (r + dente), cy + math.sin(a) * (r + dente))], v, g)

    def faisca(t, x, y, a, l, v=T2, g=1):
        t.linha([(x, y), (x + math.cos(a) * l, y + math.sin(a) * l)], v, g)
        t.linha([(x, y), (x + math.cos(a) * l * .4, y + math.sin(a) * l * .4)], T1, g)

    # ---------------------------------------------------------------- flechas no ar
    def flecha(N, W, H, pesada, seed):
        """de baixo (cauda) para cima (ponta): haste, ponta de latão, penas de couro e faíscas que correm para trás"""
        rng = np.random.default_rng(seed)
        fases = rng.random(14)
        quadros = []
        for k in range(N):
            q = Q(W, H)
            cx = W / 2
            m, lat, cou, amb = q.tela(TEIXO), q.tela(LATAO), q.tela(COURO), q.tela(AMBAR)
            if pesada:
                ferro = q.tela(FERRO)
                ferro.poli([(cx, 1), (cx + 7, 17), (cx + 3, 16), (cx + 3, 24), (cx - 3, 24), (cx - 3, 16), (cx - 7, 17)], T2)
                ferro.linha([(cx, 3), (cx, 22)], T1)
                m.poli([(cx - 2, 24), (cx + 2, 24), (cx + 2, H - 30), (cx - 2, H - 30)], T2)
                for y in (25, 30, H - 46):
                    lat.poli([(cx - 4, y), (cx + 4, y), (cx + 4, y + 3), (cx - 4, y + 3)], T2)
                for i in range(5):   # couro enrolado em espiral, girando quadro a quadro
                    y = 36 + i * 7 + (k * 2) % 7
                    cou.linha([(cx - 4, y + 3), (cx + 4, y - 2)], T2, 2)
                for s in (-1, 1):
                    cou.poli([(cx + s * 2, H - 46), (cx + s * 9, H - 34), (cx + s * 9, H - 26), (cx + s * 2, H - 32)], T3 if s < 0 else T2)
                ini, rabo = H - 30, 29
            else:
                lat.poli([(cx, 1), (cx + 4, 10), (cx + 1, 9), (cx + 1, 13), (cx - 1, 13), (cx - 1, 9), (cx - 4, 10)], T2)
                lat.linha([(cx, 2), (cx, 9)], T1)
                m.linha([(cx, 12), (cx, H - 22)], T2, 2)
                for s in (-1, 1):
                    cou.poli([(cx + s, H - 32), (cx + s * 6, H - 26), (cx + s * 6, H - 20), (cx + s, H - 23)], T2 if s > 0 else T3)
                lat.linha([(cx - 2, 15), (cx + 2, 15)], T2)
                ini, rabo = H - 22, 21
            # rastro: fios âmbar que se partem, e grãos que caem para trás
            for s in (-1, 1):
                y = ini + (k * 3 + (4 if s > 0 else 0)) % 8
                while y < H - 2:
                    amb.linha([(cx + s * (1 + (y - ini) * .12), y), (cx + s * (1 + (y - ini + 4) * .12), min(H - 1, y + 4))], T3 if y < ini + rabo * .5 else T4)
                    y += 8
            for i, f in enumerate(fases):
                u = (f + k / N) % 1
                x = cx + math.sin(i * 2.4 + u * 5) * (2 + u * (W / 2 - 4))
                y = 12 + u * (H - 16)
                amb.estrela(x, y, 3.2 * (1 - u), T2) if i % 4 == 0 else amb.disco(x, y, 1.1 * (1 - u * .6), T2 if u < .5 else T4)
            quadros.append(q.pinta())
        return quadros

    def voadora(nome, quadros, W, H, larg, comp, bs):
        anda = f"query.life_time * {bs * 16}"
        EFEITOS[nome] = dict(quadros=quadros, laco=18, tam=(W, H), dura=int(30 / bs * 20) + 5, longo=True, bones=[
            V.RAIZ, {"name": "deita", "parent": "raiz", "pivot": [0, 0, 0], "rotation": [90, 0, 0]}, {"name": "voa", "parent": "deita", "pivot": [0, 0, 0]}]
            + [V.pe(f"p{i}", larg, comp, W, H, i * 60, (0, -comp * .55, 0), pai="voa") for i in range(3)],
            anim={"deita": {"rotation": ["query.property('fendas:inclina')", 0, 0]},
                  "voa": {"position": [0, anda, 0], "scale": f"{anda} < query.property('fendas:longe') * 16.0 ? 1.0 : 0.0"}})

    voadora("tc_flecha", flecha(6, 24, 64, False, 11), 24, 64, 8, 22, 50)
    voadora("tc_prego", flecha(8, 32, 96, True, 12), 32, 96, 13, 40, 60)

    # ---------------------------------------------------------------- a linha de latão entre um salto e outro
    def fio():
        rng = np.random.default_rng(21)
        quebra = rng.random(32)
        quadros = []
        for k in range(8):
            t = k / 7
            q = Q(16, 64)
            lat, amb = q.tela(LATAO), q.tela(AMBAR)
            for y in range(0, 64, 2):
                if quebra[y // 2] < t * 1.05 - .12:
                    continue
                lat.linha([(8, y), (8, y + 2)], T2 if t < .45 else T3 if t < .75 else T4, 2 if t < .3 else 1)
                if y % 8 == 0 and t < .7:
                    lat.losango(8, y + 1, 3 - 2 * t, 2, T3)
            y = (k * 11) % 64
            if t < .8:
                amb.estrela(8, y, 5 * (1 - t), T2)
                amb.estrela(8, (y + 32) % 64, 4 * (1 - t), T2)
            quadros.append(q.pinta(borda=False))
        return fecha(quadros)

    uv = {"uv": [16, 64], "uv_size": [-16, -64]}
    cubo = [{"origin": [-2, 0, -16], "size": [4, 0, 16], "uv": {"up": uv}}]
    EFEITOS["tc_fio"] = dict(quadros=fio(), tam=(16, 64), dura=16, longo=True, bones=[
        V.RAIZ, {"name": "mira", "parent": "raiz", "pivot": [0, 0, 0]},
        {"name": "a", "parent": "mira", "pivot": [0, 0, 0], "cubes": cubo},
        {"name": "b", "parent": "mira", "pivot": [0, 0, 0], "rotation": [0, 0, 90], "cubes": cubo}],
        anim={"mira": {"rotation": ["query.property('fendas:inclina')", 0, 0]},
              "a": {"scale": [1.0, 1.0, "query.property('fendas:longe')"]}, "b": {"scale": [1.0, 1.0, "query.property('fendas:longe')"]}})

    # ---------------------------------------------------------------- impacto: farpas âmbar e dentes de latão que saltam
    def estalo():
        rng = np.random.default_rng(31)
        raios = [(i * math.pi / 4 + rng.uniform(-.25, .25), rng.uniform(.6, 1)) for i in range(8)]
        lascas = [(rng.uniform(0, 2 * math.pi), rng.uniform(.5, 1)) for _ in range(6)]
        quadros = []
        for k in range(7):
            t = k / 6
            q = Q(48, 48)
            amb, lat = q.tela(AMBAR), q.tela(LATAO)
            c = 24
            for i, (a, f) in enumerate(raios):
                r0, r1 = 3 + 17 * t ** .8, 3 + 22 * f * min(1, (t + .25) * 1.3)
                if r1 > r0:
                    faisca(amb, c + math.cos(a) * r0, c + math.sin(a) * r0, a, r1 - r0, T2 if t < .5 else T4, 2 if k < 2 else 1)
            if k < 3:
                amb.estrela(c, c, 11 - 3 * k, T2)
            for a, f in lascas:
                r = 5 + 17 * f * t
                x, y = c + math.cos(a) * r, c + math.sin(a) * r + 9 * t * t
                lat.losango(x, y, 2.4 * (1 - t * .7), 1.8 * (1 - t * .7), T2 if t < .5 else T3)
            if 0 < k < 5:
                anel(lat, c, c, 7 + 11 * t, T3 if k < 3 else T4, n=8, giro=t, dente=2)
            quadros.append(q.pinta())
        return fecha(quadros)

    EFEITOS["tc_estalo"] = dict(quadros=estalo(), tam=(48, 48), dura=8, bones=[V.RAIZ, V.pe("a", 17, 17, 48, 48, 0, (0, -8.5, 0)), V.pe("b", 14, 14, 48, 48, 90, (0, -7, 0))],
                                anim={"raiz": {"scale": 1.0}})

    # ---------------------------------------------------------------- soltura na ponta da arma: aro de engrenagem aberto e riscos para a frente
    def solta():
        quadros, risco = [], []
        for k in range(7):
            t = k / 6
            q = Q(48, 48)
            lat, amb = q.tela(LATAO), q.tela(AMBAR)
            anel(lat, 24, 24, 8 + 12 * t ** .7, T2 if t < .4 else T3 if t < .7 else T4, n=10, giro=.5 * t, dente=3 - 2 * t, g=2 if k < 2 else 1, vao=.6 - .3 * t)
            for i in range(6):
                a = i * math.pi / 3 + .4
                faisca(amb, 24 + math.cos(a) * (9 + 11 * t), 24 + math.sin(a) * (9 + 11 * t), a, 7 * (1 - t), T2 if t < .5 else T4)
            quadros.append(q.pinta())
            r = Q(48, 48)
            a2, l2 = r.tela(AMBAR), r.tela(LATAO)
            for y, l, d in ((24, 30, 0), (18, 18, 6), (30, 20, 3), (14, 9, 12), (34, 10, 10)):
                x0 = 44 - d - 26 * t ** .8
                x1 = 46 - d - 14 * t
                if x1 > x0 + 1:
                    (a2 if y != 24 else l2).linha([(x0, y + (y - 24) * t * .5), (x1, y + (y - 24) * t * .5)], T2 if t < .45 else T4, 2 if (y == 24 and k < 3) else 1)
                    a2.disco(x1, y + (y - 24) * t * .5, 1.6 * (1 - t), T1)
            risco.append(r.pinta())
        return fecha(quadros), fecha(risco)

    aro_q, risco_q = solta()
    # duas folhas por quadro lado a lado na textura: o aro de frente e os riscos de lado e deitados
    juntos = []
    for a, b in zip(aro_q, risco_q):
        im = Image.new("RGBA", (96, 48))
        im.paste(a, (0, 0))
        im.paste(b, (48, 0))
        juntos.append(im)
    frente = {"name": "a", "parent": "raiz", "pivot": [0, 0, 0], "cubes": [{"origin": [-5, -5, 0], "size": [10, 10, 0], "uv": {"north": {"uv": [0, 0], "uv_size": [48, 48]}}}]}
    lado = {"name": "l", "parent": "raiz", "pivot": [0, 0, 0], "cubes": [{"origin": [0, -4, -12], "size": [0, 8, 14], "uv": {"east": {"uv": [48, 0], "uv_size": [48, 48]}}}]}
    cima = {"name": "c", "parent": "raiz", "pivot": [0, 0, 0], "cubes": [{"origin": [-4, 0, -12], "size": [8, 0, 14], "uv": {"up": {"uv": [96, 48], "uv_size": [-48, -48]}}}]}
    EFEITOS["tc_solta"] = dict(quadros=juntos, tam=(96, 48), dura=7, bones=[V.RAIZ, frente, lado, cima], anim={"raiz": {"scale": 1.0}})

    # ---------------------------------------------------------------- mira: a flecha encaixada acende e o aro fecha em volta
    def mira():
        quadros = []
        for k in range(10):
            t = k / 9
            q = Q(96, 48)
            lat, amb = q.tela(LATAO), q.tela(AMBAR)
            r = 20 - 11 * t ** 1.3
            anel(lat, 24, 24, r, T3 if t < .5 else T2, n=12, giro=2.6 * t, dente=2.5, vao=.3 + .35 * t)
            for i in range(5):
                a = i * 2 * math.pi / 5 - 3.5 * t
                u = (t * 2 + i / 5) % 1
                rr = 23 - 17 * u
                faisca(amb, 24 + math.cos(a) * rr, 24 + math.sin(a) * rr, a, 5 * (1 - u) + 1, T2)
            if k >= 8:
                for a in range(4):
                    faisca(amb, 24 + math.cos(a * math.pi / 2) * r, 24 + math.sin(a * math.pi / 2) * r, a * math.pi / 2, 7, T1)
            # à direita, a flecha de lado (ponta para a direita), acendendo da pena à ponta
            m, f2, c2 = q.tela(TEIXO), q.tela(FERRO), q.tela(COURO)
            m.linha([(52, 24), (84, 24)], T2, 3)
            f2.poli([(95, 24), (83, 18), (85, 24), (83, 30)], T2)
            for s in (-1, 1):
                c2.poli([(50, 24 + s), (56, 24 + s * 8), (64, 24 + s * 8), (60, 24 + s)], T2)
            x = 52 + 42 * t
            amb.estrela(x, 24, 4 + 3 * t, T2)
            for i in range(int(2 + 5 * t)):
                amb.disco(52 + (i * 9 + k * 4) % 34, 24 + (-1) ** i * 4, 1, T3)
            quadros.append(q.pinta())
        return fecha(quadros)

    anelz = {"name": "a", "parent": "raiz", "pivot": [0, 0, 0], "cubes": [{"origin": [-4.5, -4.5, -6], "size": [9, 9, 0], "uv": {"north": {"uv": [0, 0], "uv_size": [48, 48]}}}]}
    haste = {"name": "h", "parent": "raiz", "pivot": [0, 0, 0], "cubes": [{"origin": [0, -3, -10], "size": [0, 6, 18], "uv": {"east": {"uv": [48, 0], "uv_size": [48, 48]}}}]}
    hastec = {"name": "c", "parent": "raiz", "pivot": [0, 0, 0], "rotation": [0, 0, 90], "cubes": haste["cubes"]}
    EFEITOS["tc_mira"] = dict(quadros=mira(), tam=(96, 48), dura=20, bones=[V.RAIZ, anelz, haste, hastec], anim={"raiz": {"scale": 1.0}})

    # ---------------------------------------------------------------- prego cravado: haste de ferro e arruela de latão com o chão do couro rachado
    def cravado():
        rng = np.random.default_rng(41)
        rachas = [(i * math.pi / 3 + rng.uniform(-.3, .3), rng.uniform(.7, 1)) for i in range(6)]
        quadros = []
        for k in range(8):
            pulso = .5 + .5 * math.sin(k / 8 * 2 * math.pi)
            q = Q(96, 48)
            amb, cou, lat, fe = q.tela(AMBAR), q.tela(COURO), q.tela(LATAO), q.tela(FERRO)
            for a, f in rachas:
                x, y = 24 + math.cos(a) * 11, 24 + math.sin(a) * 11
                x2, y2 = 24 + math.cos(a + .25) * 17, 24 + math.sin(a + .25) * 17
                x3, y3 = 24 + math.cos(a - .05) * 23 * f, 24 + math.sin(a - .05) * 23 * f
                amb.linha([(x, y), (x2, y2), (x3, y3)], T3 + pulso * .25)
            anel(lat, 24, 24, 9, T2, n=8, giro=.4, dente=3, g=2, vao=.75)
            for a in (math.pi / 4, 3 * math.pi / 4):
                cou.linha([(24 - math.cos(a) * 13, 24 - math.sin(a) * 13), (24 + math.cos(a) * 13, 24 + math.sin(a) * 13)], T2, 3)
            lat.disco(24, 24, 4, T3)
            amb.disco(24, 24, 1.6 + pulso, T1)
            # à direita: a haste de lado, da pena (esquerda) à arruela (direita)
            fe.linha([(50, 24), (92, 24)], T2, 4)
            fe.linha([(52, 23), (90, 23)], T1)
            lat.poli([(86, 17), (91, 17), (91, 31), (86, 31)], T2)
            for s in (-1, 1):
                cou.poli([(49, 24 + s * 2), (54, 24 + s * 10), (64, 24 + s * 10), (60, 24 + s * 2)], T2)
            amb.estrela(66 + (k * 3) % 20, 24, 3, T2)
            quadros.append(q.pinta())
        return quadros

    placa = {"name": "p", "parent": "raiz", "pivot": [0, 0, 0], "cubes": [{"origin": [-8, -8, -7], "size": [16, 16, 0], "uv": {"north": {"uv": [0, 0], "uv_size": [48, 48]}}}]}
    eixo = [{"origin": [0, -3.5, -7], "size": [0, 7, 17], "uv": {"east": {"uv": [96, 0], "uv_size": [-48, 48]}}}]
    EFEITOS["tc_cravado"] = dict(quadros=cravado(), laco=10, tam=(96, 48), dura=60, bones=[
        V.RAIZ, placa, {"name": "e", "parent": "raiz", "pivot": [0, 0, 0], "cubes": eixo}, {"name": "f", "parent": "raiz", "pivot": [0, 0, 0], "rotation": [0, 0, 90], "cubes": eixo}],
        anim={"raiz": {"scale": "math.min(1.0, 0.6 + query.life_time * 4.0)"}})

    def preso():
        quadros = []
        for k in range(8):
            q = Q(64, 64)
            lat, cou, amb = q.tela(LATAO), q.tela(COURO), q.tela(AMBAR)
            anel(lat, 32, 32, 26, T3, n=14, giro=k / 8 * 2 * math.pi / 14, dente=3, g=2, vao=.7)
            for i in range(4):
                a = i * math.pi / 2 + math.pi / 4
                cou.linha([(32 + math.cos(a) * 14, 32 + math.sin(a) * 14), (32 + math.cos(a) * 25, 32 + math.sin(a) * 25)], T2, 3)
                lat.disco(32 + math.cos(a) * 14, 32 + math.sin(a) * 14, 2.6, T2)
                r = 25 - (k * 2 + i * 3) % 11
                amb.estrela(32 + math.cos(a) * r, 32 + math.sin(a) * r, 3, T2)
            quadros.append(q.pinta())
        return quadros

    EFEITOS["tc_preso"] = dict(quadros=preso(), laco=10, tam=(64, 64), dura=60, bones=[V.RAIZ, V.plano("a", 24, 64, pai="raiz")],
                               anim={"raiz": {"scale": "math.min(1.0, 0.4 + query.life_time * 5.0)"}})

    # ---------------------------------------------------------------- salto da andorinha: duas asas de latão no chão e riscos de couro
    def pulo():
        quadros = []
        for k in range(8):
            t = k / 7
            q = Q(64, 64)
            cou, lat, amb = q.tela(COURO), q.tela(LATAO), q.tela(AMBAR)
            abre = min(1, t * 2.4)
            for s in (-1, 1):
                # a asa: do meio para fora e para trás (o alto da textura é a frente)
                pts = [(32 + s * (3 + 27 * abre * u), 26 + 20 * u ** 2 * abre - 6 * math.sin(u * math.pi)) for u in np.linspace(0, 1, 9)]
                lat.linha(pts[int(t * 6):] if t > .4 else pts, T2 if t < .5 else T4, 3 if k < 3 else 1)
                for j in (3, 5, 7):
                    x, y = pts[j]
                    if t < .8:
                        faisca(amb, x, y, math.pi / 2 - s * .5, (5 + j) * (1 - t), T2)
                # rabo forcado da andorinha
                cou.linha([(32 + s * 2, 30 + 8 * t), (32 + s * (6 + 8 * abre), 46 + 16 * abre)], T2 if t < .5 else T4, 3 if k < 3 else 1)
            for i in range(10):
                x = 8 + (i * 17) % 48
                y = 34 + (i * 7) % 16 + 14 * t
                if i / 10 > t - .1:
                    cou.disco(x, y, 1.6 * (1 - t), T3)
            quadros.append(q.pinta())
        return fecha(quadros)

    EFEITOS["tc_pulo"] = dict(quadros=pulo(), tam=(64, 64), dura=10, bones=[V.RAIZ, V.plano("a", 34, 64, pai="raiz")], anim={"raiz": {"scale": 1.0}})

    def monta():
        quadros = []
        for k in range(8):
            t = k / 7
            q = Q(64, 64)
            lat, amb, cou = q.tela(LATAO), q.tela(AMBAR), q.tela(COURO)
            r = 6 + 22 * min(1, t * 1.6)
            anel(lat, 32, 32, r, T2 if t < .55 else T4, n=12, giro=1.6 * t, dente=3, g=2 if t < .5 else 1, vao=.6 - .35 * t)
            for i in range(3):
                a = -math.pi / 2 + math.pi / 3 + i * 2 * math.pi / 3
                if t < .85:
                    cou.linha([(32, 32), (32 + math.cos(a) * r * .9, 32 + math.sin(a) * r * .9)], T2 if t < .5 else T4, 2)
                    amb.estrela(32 + math.cos(a) * r, 32 + math.sin(a) * r, 6 * (1 - t), T2)
            quadros.append(q.pinta())
        return fecha(quadros)

    EFEITOS["tc_monta"] = dict(quadros=monta(), tam=(64, 64), dura=12, bones=[V.RAIZ, V.plano("a", 30, 64, pai="raiz")], anim={"raiz": {"scale": 1.0}})

    # ---------------------------------------------------------------- a Vigia: tripé, besta de cópia e manivela girando
    # amostras de 8x8 numa textura 32x32: cada caixa usa uma
    AMOSTRAS = ["noz", "noz_e", "ferro", "ferro_e", "latao", "latao_c", "couro", "corda", "ambar", "teixo"]
    BASE = dict(noz=(101, 67, 49), noz_e=(68, 44, 32), ferro=(126, 135, 140), ferro_e=(72, 79, 84), latao=(186, 138, 56), latao_c=(232, 190, 96),
                couro=(132, 82, 44), corda=(216, 205, 180), ambar=(255, 170, 44), teixo=(166, 122, 70))
    METAL = dict(ferro=190, ferro_e=170, latao=200, latao_c=210)

    def pele(k):
        rng = np.random.default_rng(51)
        im, mer = np.zeros((32, 32, 4), np.uint8), np.zeros((32, 32, 4), np.uint8)
        mer[..., 3] = 255
        mer[..., 2] = 190
        for i, n in enumerate(AMOSTRAS):
            x, y = i % 4 * 8, i // 4 * 8
            ruido = rng.integers(-2, 3, (8, 8))[..., None] * 6
            cor = np.clip(np.array(BASE[n])[None, None, :] + ruido, 0, 255)
            cor[0, :] = np.clip(cor[0, :] * 1.18, 0, 255)
            cor[-1, :] = cor[-1, :] * .72
            if n == "ambar":
                cor = np.clip(cor * (.8 + .2 * math.sin(k / 4 * 2 * math.pi)), 0, 255)
                mer[y:y + 8, x:x + 8, 1] = 200
            mer[y:y + 8, x:x + 8, 0] = METAL.get(n, 0)
            if n in METAL:
                mer[y:y + 8, x:x + 8, 2] = 90
            im[y:y + 8, x:x + 8, :3] = cor
            im[y:y + 8, x:x + 8, 3] = 255
        return Image.fromarray(im), Image.fromarray(mer)

    def cx(mat, x, y, z, w, hh, d):
        i = AMOSTRAS.index(mat)
        u = {"uv": [i % 4 * 8, i // 4 * 8], "uv_size": [8, 8]}
        return {"origin": [x, y, z], "size": [w, hh, d], "uv": {f: u for f in ("north", "south", "east", "west", "up", "down")}}

    def osso(nome, pai, pivo, cubos, rot=None):
        b = {"name": nome, "parent": pai, "pivot": list(pivo), "cubes": cubos}
        if rot:
            b["rotation"] = list(rot)
        return b

    ossos = [V.RAIZ]
    ALTO = 13.0
    # três pernas do cubo: uma para trás e duas para a frente, abertas
    for nome, giro in (("perna_t", 0), ("perna_d", 120), ("perna_e", 240)):
        ossos.append({"name": nome + "_g", "parent": "raiz", "pivot": [0, ALTO, 0], "rotation": [0, giro, 0]})
        ang = 30
        L = ALTO / math.cos(math.radians(ang))
        ossos.append(osso(nome, nome + "_g", (0, ALTO, 0), [
            cx("noz", -.8, ALTO - L + 1.2, -.8, 1.6, L - 1.2, 1.6), cx("latao", -1.1, ALTO - L, -1.1, 2.2, 1.4, 2.2),
            cx("latao", -1.05, ALTO - L * .55, -1.05, 2.1, 1.1, 2.1), cx("couro", -.95, ALTO - 4.5, -.95, 1.9, 2.2, 1.9)], (-ang, 0, 0)))
    ossos.append(osso("cubo", "raiz", (0, ALTO, 0), [cx("latao", -2.2, ALTO - 1.6, -2.2, 4.4, 2.4, 4.4), cx("ferro_e", -1.2, ALTO + .8, -1.2, 2.4, 1.6, 2.4)]))
    ossos.append(osso("cabeca", "raiz", (0, ALTO, 0), [cx("latao", -2.6, ALTO + 2.0, -1.4, 1.1, 3.6, 2.8), cx("latao", 1.5, ALTO + 2.0, -1.4, 1.1, 3.6, 2.8),
                                                      cx("ferro", -1.6, ALTO + 2.0, -1.2, 3.2, .8, 2.4)]))
    Y = ALTO + 4.4                                   # o eixo da besta
    ossos.append(osso("mira", "cabeca", (0, Y, 0), [
        cx("noz", -1.5, Y - 1.2, -8, 3, 2.4, 14), cx("noz_e", -1.3, Y - 2.6, 4, 2.6, 2.4, 4.5), cx("ferro", -.6, Y + 1.2, -9, 1.2, .5, 13),
        cx("couro", -1.65, Y - 1.35, -2.5, 3.3, 2.7, 3), cx("ferro_e", -1.9, Y - 1.5, -9.6, 3.8, 3.0, 1.6),
        cx("latao_c", -3.6, Y - 1.8, 1.2, 2.0, 3.6, 3.6), cx("latao", -4.0, Y - .6, 2.4, .5, 1.2, 1.2),
        cx("latao", -.5, Y + 1.7, 3.6, 1, 1.8, 1), cx("ambar", -.9, Y + 3.3, 3.2, 1.8, 1.8, 1.8), cx("latao", -1.1, Y + 5.0, 3.0, 2.2, .5, 2.2)]))
    for s, nome in ((-1, "arco_e"), (1, "arco_d")):
        X = (lambda a, w: a if s > 0 else -a - w)
        ossos.append(osso(nome, "mira", (s * 1.2, Y, -8.6), [cx("ferro_e", X(1.2, 4.2), Y - .6, -9.2, 4.2, 1.2, 1.5), cx("ferro", X(5.2, 3.4), Y - .55, -8.4, 3.4, 1.1, 1.4),
                                                             cx("ferro_e", X(8.2, 2.6), Y - .5, -7.2, 2.6, 1.0, 1.3), cx("latao", X(10.4, 1.2), Y - .7, -6.6, 1.2, 1.4, 1.6)]))
    ossos.append(osso("corda", "mira", (0, Y, 0), [cx("corda", -10.6, Y + .7, -5.4, 21.2, .5, .5)]))
    ossos.append(osso("virote", "mira", (0, Y, 0), [cx("teixo", -.4, Y + 1.6, -8, .8, .8, 8), cx("latao_c", -.7, Y + 1.4, -10.4, 1.4, 1.2, 2.4), cx("couro", -1.2, Y + 1.8, -1.6, 2.4, .3, 1.8)]))
    ossos.append(osso("manivela", "mira", (2.0, Y, 1.0), [cx("latao", 1.5, Y - .5, .5, 1.6, 1, 1), cx("ferro", 3.0, Y - .45, .55, .9, 4.6, .9), cx("latao_c", 3.0, Y + 3.6, .2, 2.4, 1.4, 1.4),
                                                          cx("ferro", 3.0, Y - 3.0, .55, .9, 2.6, .9), cx("latao", 2.9, Y - 3.4, .35, 1.2, 1.2, 1.2)]))
    peles = [pele(k) for k in range(4)]
    coice = "query.property('fendas:rola') / 30.0"
    EFEITOS["tc_vigia"] = dict(quadros=[p[0] for p in peles], mers=[p[1] for p in peles], laco=6, tam=(32, 32), dura=140, longo=True, material="entity_alphatest", bones=ossos, anim={
        "raiz": {"scale": "query.life_time < 0.25 ? 0.4 + query.life_time * 2.4 : 1.0"},
        "cabeca": {"rotation": [0, "query.property('fendas:longe') * 6.0 - 180.0", 0]},
        "mira": {"rotation": ["query.property('fendas:inclina')", 0, 0], "position": [0, 0, f"{coice} * 1.6"]},
        "corda": {"position": [0, 0, f"({coice}) > 0.5 ? -1.8 : 1.4"]},
        "virote": {"scale": f"({coice}) > 0.5 ? 0.0 : 1.0"},
        "manivela": {"rotation": ["query.life_time * 430.0", 0, 0]}})
