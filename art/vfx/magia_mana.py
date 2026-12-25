"""Realidade (src/magia/realidade.ts) e as magias antigas de cajado e selo (src/classes/abilities.ts)."""
import math
import numpy as np
from PIL import Image

TAU = math.tau


def efeitos(V):
    T1, T2, T3, T4, T5 = V.T1, V.T2, V.T3, V.T4, V.T5
    h = V.h
    MANA = h("ffffff e6fbff 8fe3ff 4aa8f0 6a55c8 241c5c")
    AURORA = h("ffffff fff6cf ffe08a f0b040 b06a28 5a3018")
    PARADA = {"raiz": {"scale": 1.0}}

    def quadros(n, w, h_, pinta, pal, borda=True, vazio=True):
        out = []
        for k in range(n):
            c = V.Tela(w, h_)
            pinta(c, k, k / max(1, n - 1))
            out.append(c.rgba(pal, borda))
        return out + ([Image.new("RGBA", (w, h_))] if vazio else [])

    def cruz(larg, alt, W, H, y=0.0, giros=(0, 90), pai="raiz"):
        return [V.pe(f"p{i}", larg, alt, W, H, g, (0, y, 0), pai=pai) for i, g in enumerate(giros)]

    def chapa(nome, lado, W, H, uv=(0, 0), tam=None, y=0.0, pai="raiz", giro=0):
        """folha deitada usando o pedaço `uv`/`tam` da textura"""
        w, h_ = tam or (W, H)
        return {"name": nome, "parent": pai, "pivot": [0, y, 0], "rotation": [0, giro, 0],
                "cubes": [{"origin": [-lado / 2, y, -lado / 2], "size": [lado, 0, lado], "uv": {"up": {"uv": [uv[0] + w, uv[1] + h_], "uv_size": [-w, -h_]}}}]}

    DEITA = {"name": "deita", "parent": "raiz", "pivot": [0, 0, 0], "rotation": [90, 0, 0]}
    MIRA = {"rotation": ["query.property('fendas:inclina')", 0, 0]}
    ESTICA = [V.RAIZ, DEITA, {"name": "estica", "parent": "deita", "pivot": [0, 0, 0]}]

    def liga(comp):
        return {"deita": MIRA, "estica": {"scale": [1.0, f"query.property('fendas:longe') * 16.0 / {comp}.0", 1.0]}}

    def voando(nome, q, W, H, larg, comp, vel, dura, laco=16, giros=(0, 90)):
        """projétil que o próprio cliente leva a `vel` blocos/s; o alto da textura é a ponta"""
        a = f"(query.life_time * {vel * 16:.1f})"
        return dict(quadros=q, laco=laco, tam=(W, H), dura=dura, longo=True,
                    anim={"deita": MIRA, "voa": {"position": [0, a, 0], "scale": f"{a} < query.property('fendas:longe') * 16.0 ? 1.0 : 0.0"},
                          "estica": {"scale": [1.0, f"math.min(1.0, {a} / {comp}.0 + 0.15)", 1.0]}},
                    bones=[V.RAIZ, DEITA, {"name": "voa", "parent": "deita", "pivot": [0, 0, 0]}, {"name": "estica", "parent": "voa", "pivot": [0, 0, 0]}]
                    + [V.pe(f"p{i}", larg, comp, W, H, g, (0, -comp, 0), pai="estica") for i, g in enumerate(giros)])

    def quad(c, x, y, r, ang, v, g=1):
        pts = [(x + math.cos(ang + i * TAU / 4) * r, y + math.sin(ang + i * TAU / 4) * r) for i in range(4)]
        c.linha(pts + pts[:1], v, g)

    out = {}

    # =============================== realidade ===============================
    # placa de constelação que se assenta em cima do bloco novo da ponte
    def placa(c, k, t):
        M = 24
        r = 8 + 15 * min(1, t * 2)
        quad(c, M, M, r, math.pi / 4 + (1 - min(1, t * 2)) * 1.2, T3, 2)
        if k < 6:
            quad(c, M, M, r * .62, t * 2.5, T2)
            for i in range(4):
                a = i * TAU / 4 + math.pi / 4 + (1 - min(1, t * 2)) * 1.2
                c.estrela(M + math.cos(a) * r, M + math.sin(a) * r, 6 - k * .6, T1)
        if k < 3:
            c.estrela(M, M, 10 - k * 3, T1)

    out["mg_placa"] = dict(quadros=quadros(8, 48, 48, placa, MANA), tam=(48, 48), dura=12, anim=PARADA, bones=[V.RAIZ, chapa("a", 22, 48, 48, y=.4)])

    def quebra(c, k, t):
        M = 24
        rng = np.random.default_rng(12)
        for i in range(9):
            x = M + (i % 3 - 1) * 12 * (1 + t * .5)
            y = 14 + (i // 3 - 1) * 6 + 34 * t * t * (.6 + rng.random() * .5) + rng.random() * 4
            r = 6.5 * (1 - t * .75)
            quad(c, x, y, r, t * (3 + i) + i, T2 if i % 2 else T3, 2)
            if i % 3 == 0:
                c.estrela(x, y, r * .8, T1)

    out["mg_placa_quebra"] = dict(quadros=quadros(8, 48, 64, quebra, MANA), tam=(48, 64), dura=12, anim=PARADA, bones=[V.RAIZ] + cruz(18, 24, 48, 64, -16, (15, 105)))

    # duas mãos de mana que amparam o alvo pelos lados: o meio fica vazio para o ver
    def maos(c, k, t):
        p = k / 8
        for s in (-1, 1):
            X = lambda x: 32 + s * x
            sobe = math.sin(p * TAU) * 2
            palma = [(X(27), 47 + sobe), (X(24), 34 + sobe), (X(18), 36 + sobe), (X(13), 47 + sobe), (X(8), 54 + sobe), (X(16), 57 + sobe), (X(25), 56 + sobe)]
            c.poli(palma, T4)
            c.linha(palma + palma[:1], T2, 1)
            for i, (bx, by, cx, cy, px, py) in enumerate(((24, 35, 28, 22, 21, 12), (22, 35, 23, 19, 16, 8), (19, 36, 18, 22, 11, 14), (9, 53, 3, 52, 2, 43))):
                mexe = math.sin(p * TAU + i) * 1.5
                pts = [(X(bx), by + sobe), (X(cx), cy + sobe + mexe * .5), (X(px), py + sobe + mexe)]
                c.linha(pts, T3, 4)
                c.linha(pts, T2, 2)
                for q in pts[1:]:
                    c.losango(*q, 2, 2, T1)
            c.linha([(X(20), 56 + sobe), (X(26), 63)], T5, 3)
            quad(c, X(19), 46 + sobe, 4, p * TAU / 4 * s, T1)

    out["mg_mao"] = dict(quadros=quadros(8, 64, 64, maos, MANA, vazio=False), laco=8, tam=(64, 64), dura=900, longo=True, anim={"raiz": {"scale": "math.min(1.0, 0.3 + query.life_time * 4.0)"}},
                         bones=[V.RAIZ] + cruz(28, 28, 64, 64, -14, (0, 90)))

    # estouro geométrico: orbe, arremesso da mão, fim da mão
    def estouro(c, k, t):
        M = 32
        abre = 1 - (1 - t) ** 2.2
        if k < 4:
            c.estrela(M, M, 31 - k * 5, T2)
            quad(c, M, M, 8 + k * 5, k * .5, T1, 2)
        for i in range(8):
            a = i * TAU / 8 + t * .6
            r = 10 + 20 * abre
            x, y = M + math.cos(a) * r, M + math.sin(a) * r
            if k < 5:
                c.poli([(M + math.cos(a - .18) * r * .45, M + math.sin(a - .18) * r * .45), (x, y), (M + math.cos(a + .18) * r * .45, M + math.sin(a + .18) * r * .45)], T3 if i % 2 else T4)
            if not (k > 6 and i % 2):
                quad(c, x, y, 5 * (1 - t * .7), a * 2 + k, T2, 1)
                c.disco(x, y, 1.6 * (1 - t), T1)

    out["mg_estouro_mana"] = dict(quadros=quadros(9, 64, 64, estouro, MANA), tam=(64, 64), dura=11, anim=PARADA, bones=[V.RAIZ] + cruz(34, 34, 64, 64, -17))

    # rastro do voo: estrela de quatro pontas e duas penas de luz que ficam para trás
    def rastro(c, k, t):
        for s in (-1, 1):
            x = 24 + s * (6 + 12 * t)
            y = 14 + 26 * t
            L = 14 * (1 - t * .7)
            c.poli([(x, y - L), (x + s * 4 * (1 - t), y), (x + s * 2, y + L), (x - s * 1, y)], T3)
            c.linha([(x, y - L * .8), (x + s * 1.5, y + L * .8)], T1)
        c.estrela(24, 10 + 14 * t, 9 * (1 - t), T2)
        for i in range(3):
            y = 26 + i * 10 + t * 8
            if y < 46:
                quad(c, 24 + math.sin(i * 2 + t * 4) * 4, y, 3 * (1 - t), t * 3 + i, T3)

    out["mg_voo_rastro"] = dict(quadros=quadros(8, 48, 48, rastro, MANA), tam=(48, 48), dura=12, longo=True, anim={"deita": MIRA},
                                bones=[V.RAIZ, DEITA, V.pe("a", 16, 18, 48, 48, 0, (0, -18, 0), pai="deita"), V.pe("b", 16, 18, 48, 48, 90, (0, -18, 0), pai="deita")])

    def pluma(c, k, t):
        for i, (x0, y0, f) in enumerate(((12, 6, 0), (34, 2, 2.4), (24, 12, 4.2))):
            y = y0 + 24 * t + i
            x = x0 + math.sin(t * 7 + f) * 5
            a = math.pi / 2 + math.cos(t * 7 + f) * .8 + 1.2
            L = 8 * (1 - max(0, t - .6) * 2)
            if L < 2:
                continue
            ux, uy = math.cos(a), math.sin(a)
            c.poli([(x + ux * L, y + uy * L), (x - uy * L * .35, y + ux * L * .35), (x - ux * L * .8, y - uy * L * .8), (x + uy * L * .35, y - ux * L * .35)], T3)
            c.linha([(x - ux * L, y - uy * L), (x + ux * L * .8, y + uy * L * .8)], T1)

    out["mg_pluma"] = dict(quadros=quadros(9, 48, 48, pluma, MANA), tam=(48, 48), dura=18, anim=PARADA, bones=[V.RAIZ] + cruz(18, 18, 48, 48, -14, (30, 120)))

    # =============================== orbe arcana: astrolábio que persegue ===============================
    def orbe(c, k, t):
        p = k / 8
        M = 24
        for i in range(3):
            inc = i * TAU / 6 + p * TAU / 6
            pts = []
            for j in range(33):
                a = j / 32 * TAU
                x, y = math.cos(a) * 21, math.sin(a) * 21 * (.28 + .12 * math.sin(p * TAU + i * 2))
                pts.append((M + x * math.cos(inc) - y * math.sin(inc), M + x * math.sin(inc) + y * math.cos(inc)))
            c.linha(pts, T3 if i else T2, 1)
            c.estrela(*pts[int((p + i / 3) * 32) % 32], 5, T1)
        c.disco(M, M, 9, T3)
        c.disco(M, M, 6.5, T2)
        c.estrela(M, M, 13 + (k % 2) * 3, T2)
        c.losango(M, M, 4, 4, T1)

    out["mg_orbe"] = dict(quadros=quadros(8, 48, 48, orbe, h("ffffff efe6ff c4a8ff 8a6cf0 4a3aa8 1c1650"), vazio=False), laco=16, tam=(48, 48), dura=64, anim=PARADA,
                          bones=[V.RAIZ] + cruz(17, 17, 48, 48, -8.5))

    # =============================== Passo Arcano: o ar dobra num losango e fecha ===============================
    def portal(c, k, t):
        M, C = 24, 32
        ab = math.sin(math.pi * min(1, t * .9 + .1))
        for esc, v, g in ((1.0, T4, 3), (.72, T2, 2), (.46, T3, 1)):
            w, a = 19 * ab * esc, 29 * (.5 + .5 * ab) * esc
            tor = math.sin(t * 5 + esc * 4) * 4
            pts = [(M + tor, C - a), (M + w, C), (M - tor, C + a), (M - w, C)]
            c.linha(pts + pts[:1], v, g)
        c.losango(M, C, max(1, 6 * ab - k * .3), 18 * ab, T1)
        for i in range(8):
            a = i * TAU / 8 + t * 3
            r = 24 - 14 * t
            quad(c, M + math.cos(a) * r * .9, C + math.sin(a) * r * 1.2, 2.6 * (1 - t * .5), a, T2)

    out["mg_portal"] = dict(quadros=quadros(9, 48, 64, portal, MANA), tam=(48, 64), dura=11, anim=PARADA, bones=[V.RAIZ] + cruz(24, 32, 48, 64, 0, (0, 90)))

    # =============================== Explosão Arcana: coroa de cunhas que sai de você ===============================
    def nova(c, k, t):
        M = 64
        abre = 1 - (1 - t) ** 2.4
        r = 16 + 46 * abre
        for i in range(12):
            a = i * TAU / 12 + t * .35
            longo = 1 if i % 2 == 0 else .82
            ponta = r * longo
            base = ponta - (34 if i % 2 == 0 else 22) * (1 - t * .55)
            abreang = .24 * (1 - t * .45)
            P = lambda rr, da=0.0: (M + math.cos(a + da) * rr, M + math.sin(a + da) * rr)
            if not (k > 8 and i % 2):
                c.poli([P(ponta), P(base, abreang), P(base + 6), P(base, -abreang)], T3)
                c.poli([P(ponta - 3), P(base + 8, abreang * .5), P(base + 8, -abreang * .5)], T1)
            if i % 3 == 0:
                quad(c, *P(ponta * .66, .26), 10 * (1 - t * .6), a + k * .4, T2, 3)
        if k < 3:
            c.estrela(M, M, 44 - k * 10, T1)

    nq = quadros(11, 128, 128, nova, MANA)
    out["mg_nova"] = dict(quadros=nq, tam=(128, 128), dura=13, anim=PARADA, bones=[V.RAIZ, chapa("a", 164, 128, 128, y=12), chapa("b", 110, 128, 128, y=22, giro=15)])

    # =============================== Lança de Gelo ===============================
    def lanca(c, k, t):
        p = k / 4
        M = 16
        V.cristal(c, M, 46, 45, 8, 0)                                        # ponta
        V.cristal(c, M - 3, 50, 22, 4, -.55)
        V.cristal(c, M + 3, 50, 22, 4, .55)
        c.poli([(M - 3, 40), (M + 3, 40), (M + 1, 100), (M - 1, 100)], T3)     # haste
        c.linha([(M, 40), (M, 100)], T1)
        for i in range(7):
            y = 48 + ((i / 7 + p / 7) % 1) * 72
            s = (-1) ** i
            r = (1 - (y - 48) / 90)
            V.cristal(c, M + s * 7 * r + s * 2, y + 6, 12 * r + 3, 2.8 * r + .6, s * 2.7)
        if k % 2:
            c.estrela(M, 12, 6, T1)

    out["mg_lanca_gelo"] = voando("mg_lanca_gelo", quadros(4, 32, 128, lanca, V.GELO, vazio=False), 32, 128, 13, 52, 32, 24)

    # =============================== Meteoro e a erupção ===============================
    def meteoro(c, k, t):
        p = k / 4
        M = 32
        rng = np.random.default_rng(20 + k)
        for esc, v, comp in ((1.0, T4, 108), (.7, T3, 84), (.44, T2, 58)):
            pts = [(M - 24 * esc, 34)]
            for i in range(7):
                x = M - 24 * esc + 48 * esc * (i + .5) / 7
                pts += [(x + rng.uniform(-3, 3), 34 + comp * (.45 + .55 * math.sin((i + .5) / 7 * math.pi)) * rng.uniform(.75, 1.05)), (x + 48 * esc / 14, 34 + comp * .3)]
            pts.append((M + 24 * esc, 34))
            c.poli(pts, v)
        c.disco(M, 30, 24, T3)
        c.disco(M, 24, 21, T2)
        pedra = [(M - 17, 18), (M - 7, 6), (M + 8, 7), (M + 19, 19), (M + 15, 35), (M + 1, 42), (M - 14, 34)]
        c.poli(pedra, .12)
        c.poli([(M - 12, 17), (M - 5, 10), (M + 6, 11), (M + 1, 20), (M - 7, 23)], T5)
        for a, b in (((M - 9, 30), (M, 22)), ((M, 22), (M + 12, 24)), ((M, 22), (M + 3, 35)), ((M + 3, 10), (M, 22))):
            c.linha([a, b], T2 if (k + int(a[0])) % 2 else T1, 2)

    out["mg_meteoro"] = voando("mg_meteoro", quadros(4, 64, 160, meteoro, V.BRASA, vazio=False), 64, 160, 30, 74, 14.58, 34, 12)

    def erupcao(c, k, t):
        W_, H_ = 128, 112
        M, base = 64, 108
        sobe = 1 - (1 - min(1, t * 1.8)) ** 2
        solta = max(0, t - .45) * 1.8
        rng = np.random.default_rng(31)
        for n_l, (esc, v) in enumerate(((1.0, T4), (.75, T3), (.52, T2), (.28, T1))):
            for i in range(9):
                u = (i - 4) / 4
                alt = (96 - 52 * abs(u)) * sobe * esc * (.85 + .15 * math.sin(k * 1.4 + i * 2))
                x0 = M + u * 40 * (.5 + .5 * sobe)
                xt = x0 + u * 24 * sobe
                larg = 12 * esc + 1
                y0 = base - solta * alt * .9
                if alt * (1 - solta * .6) < 4:
                    continue
                c.poli([(xt, base - alt), (x0 + larg, base - alt * .4), (x0 + larg * .7, y0), (x0 - larg * .7, y0), (x0 - larg, base - alt * .4)], v)
        for i in range(14):
            a = -math.pi * (.08 + .84 * rng.random())
            r = 24 + 50 * sobe * rng.uniform(.6, 1)
            x, y = M + math.cos(a) * r, base - 10 + math.sin(a) * r + 56 * t * t
            s = 5 * (1 - t * .7)
            c.poli([(x, y - s), (x + s, y), (x + s * .3, y + s), (x - s, y + s * .2)], .12 if i % 2 else T3)

    out["mg_erupcao"] = dict(quadros=quadros(12, 128, 112, erupcao, V.BRASA), tam=(128, 112), dura=17, anim=PARADA, bones=[V.RAIZ] + cruz(112, 98, 128, 112, -3, (0, 60, 120)))

    # =============================== Julgamento: espada de luz que cai ===============================
    def espada(c, k, t):
        M = 32
        for s in (-1, 1):                                                    # asas presas à guarda
            abre = math.sin(k * .7) * 3
            for i in range(4):
                x0, y0 = M + s * 7, 42 + i * 3
                x1, y1 = M + s * (30 - i * 4), 16 + i * 11 - abre * (1 - i * .2)
                c.poli([(x0, y0), ((x0 + x1) / 2, (y0 + y1) / 2 - 5), (x1, y1), ((x0 + x1) / 2 + s * 1, (y0 + y1) / 2 + 3)], T3 if i % 2 else T2)
        c.poli([(M, 158), (M - 9, 132), (M - 7, 50), (M + 7, 50), (M + 9, 132)], T2)
        c.poli([(M, 154), (M - 3, 128), (M - 2, 54), (M + 2, 54), (M + 3, 128)], T1)
        c.poli([(M - 20, 46), (M - 6, 42), (M, 36), (M + 6, 42), (M + 20, 46), (M + 6, 52), (M - 6, 52)], T3)
        c.linha([(M, 16), (M, 36)], T4, 6)
        c.estrela(M, 12, 12, T1)
        c.estrela(M, 46, 9, T1)
        for i in range(5):
            y = ((k * 19 + i * 31) % 140) + 6
            c.estrela(M + (-1) ** i * 14, y, 4, T2)

    eq = quadros(6, 64, 160, espada, V.OURO, vazio=False)
    cai = "math.lerp(150.0, 0.0, math.pow(math.min(1.0, query.life_time / 0.6), 3.0))"       # chega no tick 12, o do dano
    out["mg_julgamento"] = dict(quadros=eq, laco=12, tam=(64, 160), dura=22, longo=True,
                                anim={"raiz": {"position": [0, cai, 0], "scale": "math.clamp((1.1 - query.life_time) * 4.0, 0.0, 1.0)"}},
                                bones=[V.RAIZ] + cruz(34, 85, 64, 160, -3, (0, 90)))

    # =============================== Escudo de Fé: placas que sobem e se fecham em volta ===============================
    def egide(c, k, t):
        sobe = min(1, t * 3)
        M = 32
        y = 58 - 30 * sobe - math.sin(k) * 1
        esc = sobe * (1 - max(0, t - .72) * 3)
        if esc > .05:
            def escudo(x, y, s, v, miolo):
                pts = [(x - 11 * s, y - 14 * s), (x, y - 18 * s), (x + 11 * s, y - 14 * s), (x + 9 * s, y + 5 * s), (x, y + 17 * s), (x - 9 * s, y + 5 * s)]
                c.poli(pts, v)
                c.linha(pts + pts[:1], T1, 1)
                c.linha([(x, y - 11 * s), (x, y + 9 * s)], miolo, max(1, int(3 * s)))
                c.linha([(x - 6 * s, y - 5 * s), (x + 6 * s, y - 5 * s)], miolo, max(1, int(3 * s)))
            escudo(M, y, esc, T3, T2)
            for s in (-1, 1):
                escudo(M + s * 23, y + 9, esc * .62, T4, T2)
        for i in range(8):
            f = (t * 1.6 + i / 8) % 1
            if t < .9:
                c.estrela(5 + (i * 23) % 56, 62 - f * 56, 5 * (1 - f), T2)

    out["mg_egide"] = dict(quadros=quadros(14, 64, 64, egide, V.OURO), tam=(64, 64), dura=30, anim={"gira": V.giro(160)},
                           bones=[V.RAIZ, {"name": "gira", "parent": "raiz", "pivot": [0, 0, 0]}] + [
                               {"name": f"e{i}", "parent": "gira", "pivot": [0, 0, 0], "rotation": [0, i * 120, 0],
                                "cubes": [{"origin": [-11, 2, -15], "size": [22, 22, 0], "uv": {"north": {"uv": [0, 0], "uv_size": [64, 64]}}}]} for i in range(3)])

    # =============================== Luz Restauradora: asas e auréola sobre quem é curado ===============================
    def cura(c, k, t):
        M = 32
        abre = min(1, t * 2.4)
        some = max(0, t - .6) * 2.5
        sobe = t * 16
        for s in (-1, 1):                                                    # asa aberta: penas em leque a partir de um ombro
            bate = math.sin(t * 9) * .16
            ox, oy = M + s * 4, 58 - sobe
            cotovelo = (ox + s * 13 * abre, oy - (14 + bate * 20) * abre)
            for i in range(6):
                f = i / 5
                x0, y0 = ox + (cotovelo[0] - ox) * (1 - f * .5), oy + (cotovelo[1] - oy) * (1 - f * .5)
                a = -.75 + i * .42 - bate
                L = (22 - i * 1.5) * abre * (1 - some * .7)
                if L < 4:
                    continue
                x1, y1 = x0 + s * math.cos(a) * L, y0 + math.sin(a) * L
                nx, ny = -(y1 - y0) / L, (x1 - x0) / L
                c.poli([(x0, y0), ((x0 + x1) / 2 + nx * 3.6, (y0 + y1) / 2 + ny * 3.6), (x1, y1), ((x0 + x1) / 2 - nx * 3.6, (y0 + y1) / 2 - ny * 3.6)], T2 if i % 2 else T3)
                c.linha([(x0, y0), (x1, y1)], T1)
            if some < .7:
                c.linha([(ox, oy), cotovelo, (cotovelo[0] + s * 15 * abre, cotovelo[1] - 8 * abre)], T1, 3)
        if some < .8:
            y = 30 - sobe * .7
            r = 13 * abre * (1 - some * .5)
            c.oval(M, y, r, r * .34, T3)
            c.oval(M, y, r * .66, r * .14, 0)
            c.linha([(M - r * .7, y - r * .2), (M + r * .2, y - r * .34)], T1)
        for i in range(9):
            f = (t * 1.3 + i * .23) % 1
            x, y = 6 + (i * 29) % 52, 88 - f * 76
            r = 4.5 * (1 - f) * (1 - some * .6)
            c.linha([(x - r, y), (x + r, y)], T1 if i % 2 else T2, 2)
            c.linha([(x, y - r), (x, y + r)], T1 if i % 2 else T2, 2)

    out["mg_cura"] = dict(quadros=quadros(14, 64, 96, cura, h("ffffff fffbe0 ffe9a0 bfe9c8 79c4b0 3a7080")), tam=(64, 96), dura=24, anim=PARADA,
                          bones=[V.RAIZ] + cruz(28, 42, 64, 96, 0, (0, 90)))

    # =============================== Maldição: coroa de espinhos fecha sobre a cabeça ===============================
    def maldito(c, k, t):
        M = 32
        desce = min(1, t * 2.2)
        some = max(0, t - .7) * 3.2
        y = 4 + 20 * desce
        rx = 29 - 13 * desce + some * 14
        for frente, v in ((False, T5), (True, T3)):
            pts = []
            for i in range(25):
                a = i / 24 * TAU + t * 3
                if (math.sin(a) > 0) == frente:
                    x, yy = M + math.cos(a) * rx, y + math.sin(a) * rx * .3
                    c.disco(x, yy, 2.4 * (1 - some), v)
                    if i % 2 == 0 and some < .7:
                        c.poli([(x - 2, yy), (x + math.cos(a) * 5, yy - 10 + some * 8), (x + 2, yy)], T4 if not frente else T2)
        if desce >= 1 and some < .5:
            c.poli([(M - 10, 46), (M - 3, 41), (M + 3, 41), (M + 10, 46), (M + 3, 51), (M - 3, 51)], T3)
            c.losango(M, 46, 2, 5, T1)
        for i in range(4):
            x = M - 15 + i * 10
            c.linha([(x, y + 6), (x, y + 6 + 30 * max(0, t - .3 - i * .06))], T4, 2)

    out["mg_maldito"] = dict(quadros=quadros(12, 64, 64, maldito, h("fde8ff e58cf0 b23fc4 7a1f86 4a0f55 1c0624")), tam=(64, 64), dura=22, anim=PARADA,
                             bones=[V.RAIZ] + cruz(22, 22, 64, 64, -11, (0, 90)))

    # =============================== Lança de Raios: eixo grosso com ponta, do cajado ao fim ===============================
    def lanca_raio(c, k, t):
        rng = np.random.default_rng(50 + k)
        M = 24
        if k < 6:
            tronco = [(M, 191)] + [(M + rng.uniform(-4, 4), 191 - 9 * i) for i in range(1, 19)] + [(M, 16)]
            V.raio_(c, tronco, 7 if k < 3 else 4)
            for s in (-1, 1):                                                # fios que trançam o eixo
                c.linha([(M + s * (8 + 5 * math.sin(y * .11 + k * 2 + s)) * (1 if (y // 9) % 2 else .5), y) for y in range(18, 190, 9)], T3 if s > 0 else T2, 2)
            for i in range(1, 6):
                x, y = tronco[i * 3]
                s = -1 if i % 2 else 1
                c.linha([(x, y), (x + s * 11, y - 3), (x + s * 9, y - 12), (x + s * 19, y - 19)], T2, 2)
            c.poli([(M, 0), (M + 14, 24), (M + 5, 19), (M, 30), (M - 5, 19), (M - 14, 24)], T2)
            c.poli([(M, 4), (M + 6, 18), (M, 16), (M - 6, 18)], T1)
        else:
            for i in range(14):
                if (i + k) % 2:
                    V.raio_(c, [(M + rng.uniform(-9, 9), 190 - i * 13), (M + rng.uniform(-9, 9), 182 - i * 13)], 1)

    out["mg_lanca_raio"] = dict(quadros=quadros(9, 48, 192, lanca_raio, V.RAIO), tam=(48, 192), dura=11, longo=True, anim=liga(128),
                                bones=ESTICA + [V.pe(f"p{i}", 26, 128, 48, 192, g, pai="estica") for i, g in enumerate((0, 90))])

    # =============================== Tempestade: a nuvem negra que carrega os raios ===============================
    def carregada(c, k, t):
        p = k / 8
        rng = np.random.default_rng(61)
        M = 64
        for i in range(22):
            a = i * TAU / 22 + p * TAU / 22
            r = 50 + 4 * math.sin(i * 2.3)
            c.disco(M + math.cos(a) * r, M + math.sin(a) * r, 11 + 3 * (i % 3), T4)
        c.disco(M, M, 52, T4)
        for i in range(5):
            a0 = i * TAU / 5 - p * TAU / 5
            pts = [(M + math.cos(a0 + j * .27) * (7 + j * 5.4), M + math.sin(a0 + j * .27) * (7 + j * 5.4)) for j in range(10)]
            for j in range(9):
                g = max(1, int(12 * math.sin(math.pi * (j + 1) / 11)))
                c.linha(pts[j:j + 2], T5, g)
                c.linha([(x - 3, y - 4) for x, y in pts[j:j + 2]], T3, max(1, g // 3))
        if k % 2 == 0:
            a = rng.random() * TAU + k
            V.raio_(c, V.zigue((M, M), (M + math.cos(a) * 44, M + math.sin(a) * 44), 7, 6, rng), 1)
        c.disco(M, M, 7, T1 if k % 4 == 0 else T5)

    out["mg_nuvem_raio"] = dict(quadros=quadros(8, 128, 128, carregada, h("ffffff bfe6ff 8a93c0 555c8c 353a66 1a1d3a"), borda=False, vazio=False), laco=10, tam=(128, 128), dura=74, longo=True,
                                anim={"raiz": {"scale": "math.min(1.0, 0.25 + query.life_time * 3.0) * math.clamp((3.6 - query.life_time) * 2.0, 0.0, 1.0)", "rotation": [0, "query.life_time * 30", 0]}},
                                bones=[V.RAIZ, chapa("a", 130, 128, 128, y=0), chapa("b", 86, 128, 128, y=7, giro=140)])

    # =============================== Dreno: fita de sangue que corre do alvo para você ===============================
    def fita(c, k, t):
        p = k / 4
        M = 16
        for s, v, g in ((1, T4, 6), (-1, T5, 4)):
            pts = [(M + s * math.sin((y / 32 - p) * TAU) * 8, y) for y in range(-4, 101, 4)]
            c.linha(pts, v, g)
            c.linha(pts, T2 if s > 0 else T3, 2)
        for i in range(3):
            y = (i * 32 + p * 32) % 96
            x = M + math.sin((y / 32 - p) * TAU) * 8
            c.poli([(x, y + 9), (x + 4, y), (x, y - 4), (x - 4, y)], T3)
            c.disco(x, y, 2, T1)

    out["mg_dreno"] = dict(quadros=quadros(4, 32, 96, fita, V.SANGUE, vazio=False), laco=16, tam=(32, 96), dura=7, longo=True, anim=liga(64),
                           bones=ESTICA + [V.pe(f"p{i}", 12, 64, 32, 96, g, pai="estica") for i, g in enumerate((0, 90))])

    # =============================== Fogo do Juízo: feixe de fogo sagrado ===============================
    def juizo(c, k, t):
        p = k / 4
        M = 16
        for esc, v in ((1.0, T4), (.68, T3), (.42, T2), (.2, T1)):
            pts_e, pts_d = [], []
            for y in range(0, 129, 8):
                dente = 1 if ((y // 8) % 2) == 0 else .55
                f = ((y + p * 32) % 32) / 32
                larg = 15 * esc * (dente if esc > .5 else 1) * (.8 + .2 * math.sin(f * TAU))
                yy = y - (p * 16) % 16
                pts_e.append((M - larg, yy))
                pts_d.append((M + larg, yy))
            c.poli(pts_e + pts_d[::-1], v)
        for i in range(4):
            y = 128 - ((i * 32 + p * 32) % 128)
            c.estrela(M, y, 9, T1)

    out["mg_juizo"] = dict(quadros=quadros(4, 32, 128, juizo, V.OURO, vazio=False), laco=16, tam=(32, 128), dura=36, longo=True, anim=liga(64),
                           bones=ESTICA + [V.pe(f"p{i}", 9, 64, 32, 128, g, pai="estica") for i, g in enumerate((0, 90))])

    # =============================== Marca do Destino: agulha de estrela suspensa sobre o marcado ===============================
    def marca(c, k, t):
        p = k / 8
        M = 16
        y = 14 + math.sin(p * TAU) * 1.5
        rx = 13 * abs(math.cos(p * math.pi)) + 1
        c.oval(M, y, rx, 13, T3)
        c.oval(M, y, max(0, rx - 2), 11, 0)
        c.estrela(M, y, 11, T2)
        c.poli([(M - 3, y + 8), (M + 3, y + 8), (M, y + 24)], T3)
        c.linha([(M, y + 8), (M, y + 22)], T1)
        for i in range(3):
            a = p * TAU + i * TAU / 3
            c.disco(M + math.cos(a) * 12, y + math.sin(a) * 4, 1.6, T1)

    out["mg_marca"] = dict(quadros=quadros(8, 32, 48, marca, h("ffffff fff6cf e8c46a b08af0 6a48c0 241c5c"), vazio=False), laco=10, tam=(32, 48), dura=202, longo=True, anim=PARADA,
                           bones=[V.RAIZ] + cruz(9, 13.5, 32, 48, 0, (0, 90)))

    # =============================== Punho da Fé: o punho de luz que atravessa o golpe ===============================
    def punho(c, k, t):
        M = 32
        abre = 1 - (1 - t) ** 2
        if k < 5:
            for i in range(8):
                a = i * TAU / 8 + math.pi / 8
                c.poli([(M + math.cos(a - .14) * 12, M + math.sin(a - .14) * 12), (M + math.cos(a) * (22 + 10 * abre), M + math.sin(a) * (22 + 10 * abre)),
                        (M + math.cos(a + .14) * 12, M + math.sin(a + .14) * 12)], T3)
        if k < 6:
            s = 1.0 + .3 * t
            c.poli([(M - 14 * s, M - 7 * s), (M - 10 * s, M - 13 * s), (M + 11 * s, M - 13 * s), (M + 14 * s, M - 7 * s), (M + 13 * s, M + 10 * s), (M + 6 * s, M + 15 * s), (M - 9 * s, M + 15 * s), (M - 14 * s, M + 8 * s)], T2)
            for i in range(4):                                               # nós dos dedos
                x = M - 10.5 * s + i * 7 * s
                c.oval(x, M - 9 * s, 3 * s, 4 * s, T1)
                c.linha([(x + 3.5 * s, M - 12 * s), (x + 3.5 * s, M + 1 * s)], T4)
            c.linha([(M - 13 * s, M + 3 * s), (M + 2 * s, M + 1 * s), (M + 7 * s, M + 8 * s)], T4, 2)
        else:
            for i in range(10):
                a = i * TAU / 10
                c.estrela(M + math.cos(a) * (18 + 10 * abre), M + math.sin(a) * (18 + 10 * abre), 6 * (1 - t) + 2, T2)

    out["mg_punho"] = dict(quadros=quadros(8, 64, 64, punho, V.OURO), tam=(64, 64), dura=10, anim=PARADA, bones=[V.RAIZ] + cruz(24, 24, 64, 64, -12, (0, 90)))

    # =============================== Bosque Vivo: brotos de luz na beira da roda, sem disco no chão ===============================
    def broto(c, k, t):
        p = k / 8
        base = 62
        for x0, alt, lado, fase in ((12, 34, 1, 0), (30, 56, -1, 2.1), (48, 28, 1, 4.2)):
            vento = math.sin(p * TAU + fase) * 2.5
            pts = [(x0 + lado * math.sin(i / 8 * 3.6) * 5 + vento * i / 8, base - alt * i / 8) for i in range(9)]
            for i in range(8):
                c.linha(pts[i:i + 2], T4, max(1, int(5 * (1 - i / 9))))
            c.linha(pts[2:], T3)
            for i, (bx, by) in enumerate(pts[2::2]):
                s = -1 if i % 2 else 1
                c.poli([(bx, by), (bx + s * 6, by - 5), (bx + s * 11, by - 2), (bx + s * 5, by + 2)], T3)
                c.linha([(bx, by), (bx + s * 9, by - 3)], T2)
            x, y = pts[-1]
            for i in range(5):
                a = i * TAU / 5 + p * TAU / 5
                c.disco(x + math.cos(a) * 3.4, y + math.sin(a) * 3.4, 2.4, T2)
            c.disco(x, y, 2, T1)
        for i in range(5):
            f = (p + i / 5) % 1
            c.estrela(6 + (i * 23) % 52, 50 - f * 44, 4 * (1 - f) + 1, T2)

    bq = quadros(8, 64, 64, broto, h("fffff0 eaffb0 9fe36a 4aa84a 27703a 123a22"), vazio=False)
    RAIO_BOSQUE = 78          # o raio da zona (5 blocos) um pouco para dentro
    moitas = [{"name": f"m{i}", "parent": "raiz", "pivot": [0, 0, 0], "rotation": [0, i * 45, 0],
               "cubes": [{"origin": [-14, -1, -RAIO_BOSQUE], "size": [28, 28 - (i % 2) * 7, 0], "uv": {"north": {"uv": [0, 0], "uv_size": [64, 64]}}}]} for i in range(8)]
    out["mg_bosque"] = dict(quadros=bq, laco=8, tam=(64, 64), dura=162, longo=True, bones=[V.RAIZ] + moitas,
                            anim={"raiz": {"scale": [1.0, "math.min(1.0, query.life_time * 2.0) * math.clamp((8.0 - query.life_time) * 1.5, 0.0, 1.0)", 1.0]}})
    return out
