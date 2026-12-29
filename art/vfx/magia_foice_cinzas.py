"""Cinzas da foice (0.16.5, classes/foice_cinzas.ts). Prefixo fz_.
Lua Minguante: três crescentes em pé no alvo, cada um mais fino e mais fechado, com a fase da lua por cima.
Hora Marcada: mostrador pequeno acima da cabeça (seis contas que se apagam) e, no fim, uma foice de sombra que desce.
Espantalho: chamado no chão e palha. Sulco: faixa baixa e acesa. Última Safra: coroa de espigas no chão."""
import math
import numpy as np
from PIL import Image, ImageDraw


def efeitos(V):
    h, pinta, pe, plano, RAIZ = V.h, V.pinta, V.pe, V.plano, V.RAIZ
    LUAR = h("ffffff eef4ff bcd2ff 7a9ae8 44579c 232c58")
    SOMBRA = h("fbf2ff e0b8ff a95cf0 63269e 2e0f50 150824")
    HORA = h("fffbe6 ffe49a ffb53c b96a1e 5a2f52 1d0f28")
    PALHA = h("fff8d8 f4dc8a d2ae4c 9a7a30 60481e 2e2210")
    SULCO = h("ffffff dffff6 8ff0d8 3fb6a8 1f6a72 0f3440")
    TRIGO = h("fffdf0 ffeaa0 f2c24a c28a22 7a5414 3a260a")

    def vazio(w, hh=None):
        return Image.new("RGBA", (w, hh or w))

    def borda(c, v=.08):
        m = c > 0
        viz = np.zeros_like(m)
        viz[1:] |= m[:-1]; viz[:-1] |= m[1:]; viz[:, 1:] |= m[:, :-1]; viz[:, :-1] |= m[:, 1:]
        return np.where(viz & ~m, v, c)

    def rasga(c, quanto, seed, bloco=2):
        if quanto <= 0:
            return c
        H, W = c.shape
        r = np.random.default_rng(seed).random((H // bloco + 1, W // bloco + 1)).repeat(bloco, 0).repeat(bloco, 1)[:H, :W]
        return np.where(r < quanto, 0, c)

    def tela(w, hh=None):
        im = Image.new("L", (w, hh or w), 0)
        return im, ImageDraw.Draw(im)

    def calor(im):
        return np.asarray(im).astype(float) / 255

    # ---------------- Lua Minguante ----------------
    def minguante(T, vao, esp, N=9, seed=1, eco=False):
        """crescente: `vao` = quantos graus do círculo ele fecha; `esp` = grossura no meio (fração do raio)"""
        y, x = np.mgrid[0:T, 0:T] + .5
        dx, dy = x - T / 2, T / 2 - y
        r = np.hypot(dx, dy) / (T / 2 - 2)
        # 0 no começo do corte, 1 na ponta final; o meio do arco fica à esquerda, como a lua minguando
        a = ((np.degrees(np.arctan2(dy, dx)) - 180 + vao / 2) % 360) / vao
        quadros = []
        for k in range(N - 1):
            t = k / (N - 2)
            frente = min(1.0, .3 + t * 2.4)
            cauda = max(0.0, (t - .4) / .6)
            larg = esp * np.clip(np.sin(np.clip(a, 0, 1) * np.pi), 0, 1) ** .7 * (1 - .45 * cauda)
            vivo = (a <= frente) & (a >= cauda * .75) & (r <= 1) & (r >= 1 - larg - .025)
            fundo = np.clip((r - (1 - larg - .025)) / np.maximum(larg + .025, .01), 0, 1)
            c = np.where(vivo, np.clip(.25 + fundo * .7 + np.where(a > frente - .12, .3, 0) - cauda * .45, .1, 1), 0)
            if eco:  # o último corte deixa um fio por fora
                c = np.maximum(c, np.where((np.abs(r - 1.05) < .025) & (a <= frente) & (a >= cauda) & (a > .12) & (a < .88), .55 * (1 - cauda), 0))
            quadros.append(pinta(borda(rasga(c, cauda * .65, seed + k)), LUAR))
        return quadros + [vazio(T)]

    def fase(i, T=16, N=10):
        """a lua pequena por cima do alvo: cheia menos um pouco, meia, fio"""
        y, x = np.mgrid[0:T, 0:T] + .5
        disco = np.hypot(x - T / 2, y - T / 2) <= 6
        sombra = np.hypot(x - T / 2 - (9.5, 6, 3)[i], y - T / 2) <= (6, 6.6, 6.2)[i]
        quadros = []
        for k in range(N - 1):
            some = max(0, (k - 5) / (N - 6))
            c = np.where(disco & ~sombra, .85 if k else 1.0, np.where(disco, .2, 0))
            quadros.append(pinta(borda(rasga(c, some * .8, 40 + k + i)), LUAR))
        return quadros + [vazio(T)]

    def corte(i, lado, quadros):
        return dict(quadros=quadros, tam=(64, 64), dura=12,
                    bones=[RAIZ, {"name": "eixo", "parent": "raiz", "pivot": [0, 0, 0]}, pe("a", lado, lado, 64, 64, 0, (0, -lado / 2, 0), pai="eixo")],
                    anim={"eixo": {"rotation": [0, 0, "query.property('fendas:rola')"], "scale": "math.lerp(0.8, 1.08, math.min(1.0, query.life_time * 5.0))"}})

    def glifo(quadros, T, lado, dura, sobe=0):
        anim = {"raiz": {"position": [0, f"query.life_time * {sobe}", 0]}} if sobe else {"raiz": {"scale": 1.0}}
        return dict(quadros=quadros, tam=(T, T), dura=dura, bones=[RAIZ, pe("a", lado, lado, T, T, 0, (0, -lado / 2, 0))], anim=anim)

    # ---------------- Hora Marcada ----------------
    def mostrador(k, T=32):
        """k = meio segundo desde a marca (0..11): a cada dois, uma das seis contas se apaga"""
        acesas = 6 - k // 2
        im, d = tela(T)
        cx = cy = T / 2
        for i in range(6):
            a = math.radians(-90 + i * 60)
            x, y = cx + math.cos(a) * 12, cy + math.sin(a) * 12
            # apagam no sentido do relógio, começando do alto
            viva = i >= 6 - acesas
            if viva:
                pisca = (i == 6 - acesas) and k % 2 == 1
                d.polygon([(x, y - 3.4), (x + 3, y), (x, y + 3.4), (x - 3, y)], fill=int(255 * (.55 if pisca else .82)))
                d.point((int(x), int(y)), fill=255)
            else:
                d.polygon([(x, y - 2), (x + 1.6, y), (x, y + 2), (x - 1.6, y)], fill=int(255 * .3))
        # a foice no meio: cabo em pé e lâmina deitada
        alerta = acesas <= 1 and k % 2 == 0
        v = 255 if alerta else int(255 * .72)
        d.line([(cx + 2, cy + 7), (cx + 1, cy - 5)], fill=int(255 * .5), width=2)
        d.polygon([(cx + 3, cy - 6), (cx - 2, cy - 7), (cx - 6, cy - 3), (cx - 7, cy + 2), (cx - 4, cy - 2), (cx, cy - 4), (cx + 2, cy - 3)], fill=v)
        return pinta(borda(calor(im)), HORA)

    def sela(T=64, N=11):
        """anel fino no chão, com seis marcas, que se fecha sobre o alvo"""
        y, x = np.mgrid[0:T, 0:T] + .5
        r = np.hypot(x - T / 2, y - T / 2) / (T / 2)
        a = np.arctan2(y - T / 2, x - T / 2) / (2 * np.pi)
        q = []
        for k in range(N - 1):
            t = k / (N - 2)
            raio = .95 - .45 * min(1, t * 1.6)
            c = np.where(np.abs(r - raio) < .03, .8, 0)
            c = np.maximum(c, np.where((np.abs(r - raio - .07) < .07) & (np.abs(((a * 6 + .5) % 1) - .5) < .07), 1.0, 0))
            q.append(pinta(borda(rasga(c, max(0, t - .65) * 2.4, 60 + k)), HORA))
        return q + [vazio(T)]

    def foice_de_sombra(W=64, H=96, N=20):
        """a foice que desce: miolo de sombra, borda clara, lâmina comprida caindo do alto do cabo"""
        def desenha(rastro, seed):
            im, d = tela(W, H)
            # cabo, um pouco torto
            d.line([(46, 94), (42, 62), (41, 34), (45, 8)], fill=int(255 * .42), width=5, joint="curve")
            d.line([(46, 94), (42, 62), (41, 34), (45, 8)], fill=int(255 * .25), width=2, joint="curve")
            for yy in (60, 66, 72):
                d.line([(38, yy + 2), (46, yy)], fill=int(255 * .8), width=1)
            # lâmina
            fora = [(50, 6), (40, 2), (26, 4), (14, 11), (6, 22), (2, 36), (3, 52)]
            dentro = [(7, 40), (13, 30), (22, 23), (32, 20), (42, 20), (48, 17)]
            d.polygon(fora + dentro, fill=int(255 * .36))
            d.line(fora, fill=255, width=2)
            d.line([(5, 44), (10, 32), (19, 22), (30, 17), (43, 15)], fill=int(255 * .66), width=2)
            d.polygon([(48, 3), (58, 9), (50, 15)], fill=int(255 * .62))
            d.polygon([(40, 6), (49, 5), (50, 15), (42, 17)], fill=int(255 * .5))
            d.line([(41, 10), (50, 9)], fill=int(255 * .85), width=1)
            c = calor(im)
            rng = np.random.default_rng(seed)
            if rastro:  # fiapos para cima: vem caindo
                for _ in range(16):
                    xx, yy = rng.integers(2, W - 6), rng.integers(8, 60)
                    if c[yy, xx] > 0:
                        for j in range(3, int(rng.integers(6, 16))):
                            if yy - j >= 0 and c[yy - j, xx] == 0:
                                c[yy - j, xx] = max(.15, .5 - j * .03)
            return c

        q = []
        for k in range(N - 1):
            t = k * 1.35 / (N - 2)  # segundos
            c = desenha(.4 < t < .8, 70 + k)
            if t < .42:
                c = rasga(c, max(0, .7 - t * 3), 90 + k)          # junta-se no alto
            if .62 < t < .8:                                       # o arco do golpe
                im, d = tela(W, H)
                d.arc([-10, 0, W + 8, H + 30], 150, 300, fill=int(255 * .8), width=3)
                d.arc([-4, 8, W + 2, H + 20], 170, 290, fill=int(255 * .5), width=2)
                c = np.maximum(c, calor(im))
            if t > .85:
                c = rasga(c, min(.97, (t - .85) / .45), 120 + k)
            q.append(pinta(borda(c, .06), SOMBRA))
        return q + [vazio(W, H)]

    def rasgo(W=24, H=64, N=10):
        q = []
        for k in range(N - 1):
            t = k / (N - 2)
            im, d = tela(W, H)
            ate = min(1, .4 + t * 2)
            larg = 6 * (1 - max(0, t - .3))
            d.polygon([(19, 1), (12 + larg, H * .5 * ate), (4, 1 + (H - 3) * ate), (12 - larg * .4, H * .45 * ate)], fill=int(255 * .55))
            d.line([(19, 1), (13, H * .48 * ate), (4, 1 + (H - 3) * ate)], fill=255, width=max(1, int(3 * (1 - t))))
            q.append(pinta(borda(rasga(calor(im), max(0, t - .4) * 1.5, 130 + k)), SOMBRA))
        return q + [vazio(W, H)]

    # ---------------- Espantalho ----------------
    def chamado(T=64, N=10):
        y, x = np.mgrid[0:T, 0:T] + .5
        r = np.hypot(x - T / 2, y - T / 2) / (T / 2)
        a = np.arctan2(y - T / 2, x - T / 2) / (2 * np.pi)
        q = []
        for k in range(N - 1):
            t = k / (N - 2)
            raio = .2 + .75 * (1 - (1 - t) ** 2)
            c = np.where((np.abs(r - raio) < .028) & (((a * 20 + t) % 1) < .55), .75 - t * .3, 0)
            c = np.maximum(c, np.where((np.abs(r - raio + .09) < .06) & (((a * 9 + .3) % 1) < .07), .9 - t * .4, 0))
            q.append(pinta(borda(rasga(c, max(0, t - .6) * 1.8, 140 + k)), PALHA))
        return q + [vazio(T)]

    def palha(T=48, N=12, seed=150):
        rng = np.random.default_rng(seed)
        fios = [(rng.uniform(0, math.tau), rng.uniform(.4, 1), rng.uniform(-1, 1)) for _ in range(30)]
        q = []
        for k in range(N - 1):
            t = k / (N - 2)
            im, d = tela(T)
            for i, (a, vel, gira) in enumerate(fios):
                rr = 4 + vel * 19 * (1 - (1 - t) ** 2)
                x, y = T / 2 + math.cos(a) * rr, T / 2 + math.sin(a) * rr + t * t * 9
                b = a + gira * t * 4
                d.line([(x - math.cos(b) * 3, y - math.sin(b) * 3), (x + math.cos(b) * 3, y + math.sin(b) * 3)], fill=int(255 * (.95 if i % 3 == 0 else .6)), width=1)
            q.append(pinta(borda(rasga(calor(im), max(0, t - .55) * 1.9, seed + k, 3)), PALHA))
        return q + [vazio(T)]

    # ---------------- Sulco ----------------
    def faixa_do_sulco(W=16, H=24, N=21):
        rng = np.random.default_rng(161)
        meio = W / 2 + np.convolve(rng.uniform(-2.4, 2.4, H + 4), np.ones(5) / 5, "same")[2:-2]
        y, x = np.mgrid[0:H, 0:W] + .5
        u = np.abs(x - meio[:, None])
        q = []
        for k in range(N - 1):
            vida = k / (N - 2)
            forte = 1.0 if k < 2 else .82
            some = max(0, (vida - .75) / .25)
            c = np.where(u < 1.1, forte, np.where(u < 2.2, .52, 0))
            # poeira de luz dos lados, em pontos soltos (dá para ver o chão)
            brilho = (np.random.default_rng(170 + k % 6).random((H, W)) < .1) & (u < 5.5)
            c = np.maximum(c, np.where(brilho, .38, 0))
            c = np.where((np.random.default_rng(180 + k % 5).random((H, W)) < .05) & (c > 0), 1.0, c)
            q.append(pinta(borda(rasga(c, some * .9, 190 + k)), SULCO))
        return q + [vazio(W, H)]

    def lingua_do_sulco(W=24, H=8, N=21):
        q = []
        for k in range(N - 1):
            vida = k / (N - 2)
            rng = np.random.default_rng(200 + k % 7)
            c = np.zeros((H, W))
            for x in range(W):
                alt = int(rng.integers(1, H - 1) * (1 - .6 * vida))
                for j in range(alt):
                    c[H - 1 - j, x] = max(.15, .8 - j * .14)
            c = rasga(c, .25 + max(0, (vida - .7) / .3) * .75, 210 + k, 1)
            q.append(pinta(c, SULCO))
        return q + [vazio(W, H)]

    # ---------------- Última Safra ----------------
    def espiga(d, x, y, ang, tam=1.0, v=.85):
        c, s = math.cos(ang), math.sin(ang)

        def p(a, b):
            return (x + (c * a - s * b) * tam, y + (s * a + c * b) * tam)
        d.line([p(-6, 0), p(1, 0)], fill=int(255 * v * .6), width=1)
        for i in range(3):
            d.line([p(i * 1.9, 0), p(i * 1.9 + 2, -2.2)], fill=int(255 * v), width=1)
            d.line([p(i * 1.9, 0), p(i * 1.9 + 2, 2.2)], fill=int(255 * v), width=1)
        d.line([p(5, 0), p(7.5, 0)], fill=int(255 * min(1, v + .15)), width=1)

    def coroa_de_espigas(T=64, N=8):
        q = []
        for k in range(N):
            im, d = tela(T)
            for i in range(10):
                a = i / 10 * math.tau + k / N * math.tau / 10
                x, y = T / 2 + math.cos(a) * 25, T / 2 + math.sin(a) * 25
                espiga(d, x, y, a + math.pi / 2, 1.0, 1.0 if i % 5 == k % 5 else .72)
            q.append(pinta(borda(calor(im)), TRIGO))
        return q

    def colhida(W=24, H=40, N=12):
        q = []
        for k in range(N - 1):
            t = k / (N - 2)
            im, d = tela(W, H)
            sobe = H - 4 - t * 20
            for dx, atraso in ((-6, .2), (0, 0), (6, .35)):
                espiga(d, W / 2 + dx * (1 - t * .5), sobe + atraso * 16, -math.pi / 2 + dx * .03, 1.25 if not dx else .9, 1.0 if not dx else .7)
            q.append(pinta(borda(rasga(calor(im), max(0, t - .5) * 1.8, 220 + k)), TRIGO))
        return q + [vazio(W, H)]

    def cura(T=32, N=10):
        rng = np.random.default_rng(230)
        pts = [(rng.uniform(5, T - 5), rng.uniform(.3, 1), rng.uniform(0, .4)) for _ in range(9)]
        q = []
        for k in range(N - 1):
            t = k / (N - 2)
            im, d = tela(T)
            for x, alt, atraso in pts:
                u = max(0, min(1, t * 1.4 - atraso))
                if not 0 < u < 1:
                    continue
                y = T - 4 - u * (T - 10) * alt
                d.line([(x - 3, y), (x + 3, y)], fill=int(255 * .8), width=2)
                d.line([(x, y - 3), (x, y + 3)], fill=int(255 * .8), width=2)
                d.point((int(x), int(y)), fill=255)
            q.append(pinta(borda(calor(im)), TRIGO))
        return q + [vazio(T)]

    E = {
        "fz_lua1": corte(0, 30, minguante(64, 165, .46, seed=2)),
        "fz_lua2": corte(1, 28, minguante(64, 235, .30, seed=3)),
        "fz_lua3": corte(2, 34, minguante(64, 305, .21, seed=4, eco=True)),
        "fz_fase1": glifo(fase(0), 16, 9, 16),
        "fz_fase2": glifo(fase(1), 16, 9, 16),
        "fz_fase3": glifo(fase(2), 16, 10, 20),
        # 12 meios segundos e o quadro vazio; o script tira antes se a marca acabar
        "fz_hora_marca": dict(quadros=[mostrador(k) for k in range(12)] + [vazio(32)], tam=(32, 32), dura=122,
                              bones=[RAIZ, pe("a", 13, 13, 32, 32, 0, (0, -6.5, 0))], anim={"raiz": {"position": [0, "math.sin(query.life_time * 200.0) * 0.6", 0]}}),
        "fz_hora_sela": dict(quadros=sela(), tam=(64, 64), dura=20, bones=[RAIZ, plano("a", 34, 64, y=.5, pai="raiz")], anim={"raiz": {"rotation": [0, "query.life_time * 60.0", 0]}}),
        # a queda: junta-se no alto (0 a 0,45 s), desce girando até 0,7 s (o golpe), fica e se desfaz
        "fz_sombra_foice": dict(
            quadros=foice_de_sombra(), tam=(64, 96), dura=28,
            bones=[RAIZ, {"name": "cai", "parent": "raiz", "pivot": [0, 26, 0]}, pe("a", 34, 51, 64, 96, 0, (0, 1, 0), pai="cai")],
            anim={"cai": {
                "position": [0, "query.life_time < 0.45 ? 54.0 - query.life_time * 4.0 : (query.life_time < 0.7 ? 52.2 - (query.life_time - 0.45) * 232.8 : -6.0)", 0],
                "rotation": [0, 0, "query.life_time < 0.45 ? -48.0 - query.life_time * 30.0 : (query.life_time < 0.7 ? -61.5 + (query.life_time - 0.45) * 376.0 : 32.5)"],
                "scale": "math.lerp(0.5, 1.0, math.min(1.0, query.life_time * 3.0))"}}),
        "fz_hora_rasgo": dict(quadros=rasgo(), tam=(24, 64), dura=11,
                              bones=[RAIZ, pe("a", 18, 48, 24, 64, 0, (0, -24, 0))], anim={"raiz": {"scale": 1.0}}),
        "fz_hora_onda": {**V.EFEITOS["onda"], "quadros": V.onda(pal=SOMBRA, seed=131), "dura": 13},
        "fz_chamado": dict(quadros=chamado(), tam=(64, 64), dura=16, bones=[RAIZ, plano("a", 80, 64, y=.5, pai="raiz")], anim={"raiz": {"scale": 1.0}}),
        "fz_palha": dict(quadros=palha(), tam=(48, 48), dura=16, bones=[RAIZ] + [pe(f"p{i}", 40, 40, 48, 48, i * 60, (0, -20, 0)) for i in range(3)], anim={"raiz": {"scale": 1.0}}),
        "fz_sulco": dict(quadros=faixa_do_sulco(), tam=(16, 24), dura=82,
                         bones=[RAIZ, {"name": "a", "parent": "raiz", "pivot": [0, 0, 0], "cubes": [{"origin": [-8, .4, -10], "size": [16, 0, 20], "uv": {"up": {"uv": [16, 24], "uv_size": [-16, -24]}}}]}],
                         anim={"raiz": {"scale": 1.0}}),
        "fz_sulco_fim": corte(0, 30, minguante(64, 200, .28, N=9, seed=9)),
        "fz_safra_aura": dict(quadros=coroa_de_espigas(), laco=6, tam=(64, 64), dura=242, bones=[RAIZ, plano("a", 40, 64, y=.5, pai="raiz")], anim={"raiz": {"rotation": [0, "query.life_time * 24.0", 0]}}),
        "fz_safra_onda": {**V.EFEITOS["onda"], "quadros": V.onda(pal=TRIGO, seed=133), "dura": 13},
        "fz_colhida": dict(quadros=colhida(), tam=(24, 40), dura=18, bones=[RAIZ, pe("a", 18, 30, 24, 40, 0), pe("b", 18, 30, 24, 40, 90)], anim={"raiz": {"scale": 1.0}}),
        "fz_cura": dict(quadros=cura(), tam=(32, 32), dura=14, bones=[RAIZ, pe("a", 22, 26, 32, 32, 0), pe("b", 22, 26, 32, 32, 90)], anim={"raiz": {"scale": 1.0}}),
    }
    return E
