"""Fogo, água, gelo e raio: as magias de src/magia/elementos.ts e as reações de estados.ts."""
import math
import numpy as np
from PIL import Image

TAU = math.tau


def efeitos(V):
    T1, T2, T3, T4, T5 = V.T1, V.T2, V.T3, V.T4, V.T5
    h = V.h
    AGUA = h("ffffff dcfbff 8fe3f2 3aa9d6 1f6aa8 14395f")
    FUMO = h("ffffff eef6f8 d3e3e8 adc4cc 86a0aa 5f7780")
    NUVEM = h("f4f8ff c9d6ee 93a6cc 66759f 474f78 2c3054")
    SOMBRA_CHAO = {"raiz": {"scale": 1.0}}

    def quadros(n, w, h_, pinta, pal, borda=True, vazio=True):
        out = []
        for k in range(n):
            c = V.Tela(w, h_)
            pinta(c, k, k / max(1, n - 1))
            out.append(c.rgba(pal, borda))
        return out + ([Image.new("RGBA", (w, h_))] if vazio else [])

    def cruz(larg, alt, W, H, y=0, giros=(0, 90), pai="raiz"):
        return [V.pe(f"p{i}", larg, alt, W, H, g, (0, y, 0), pai=pai) for i, g in enumerate(giros)]

    # ======================= deitados (seguem a mira) =======================
    DEITA = {"name": "deita", "parent": "raiz", "pivot": [0, 0, 0], "rotation": [90, 0, 0]}
    MIRA = {"rotation": ["query.property('fendas:inclina')", 0, 0]}

    def folha_deitada(nome, larg, comp, W, H, giro, pai="estica", y0=0):
        """de baixo da textura (y0) para cima (à frente); giro 0 = chão, 90 = em pé"""
        return V.pe(nome, larg, comp, W, H, giro, (0, y0, 0), pai=pai)

    # ---------------- labareda: sopro em leque, línguas grandes de pontas rasgadas ----------------
    W, H = 96, 144

    def lab(c, k, t):
        rng = np.random.default_rng(7)
        frente = min(1.0, .18 + k * .17)                                     # casa com o cone do dano: chega ao fim em ~7 ticks
        cauda = max(0.0, (k - 6) / 5) ** 1.1 * .9
        boca, M = H - 3, W / 2

        def larg(f): return 6 + 41 * min(1.0, f) ** .75

        def pt(f, u): return (M + u * larg(f), boca - f * (H - 10))
        for n_l, (esc, v, comp) in enumerate(((1.0, T4, 1.0), (.73, T3, .88), (.48, T2, .74), (.24, T1, .56))):
            if k > 8 and n_l == 3:
                continue
            topo = cauda + (frente - cauda) * comp
            vao = max(.02, topo - cauda)
            esq, dir_ = [], []
            for i in range(5):                                               # dentes dos lados, apontando para a frente e para fora
                f = cauda + vao * (.08 + .6 * i / 5)
                for lado, lst in ((-1, esq), (1, dir_)):
                    tremo = math.sin(k * 1.9 + i * 2.1 + lado + n_l)
                    lst.append(pt(f, lado * esc * .62))
                    lst.append(pt(f + vao * (.2 + .05 * tremo), lado * esc * (1.02 + .14 * tremo)))
            topos = []
            for i, (u, alto) in enumerate(((-1.0, .82), (-.52, .96), (0, 1.0), (.52, .93), (1.0, .8))):    # cinco línguas grandes na frente
                tremo = math.sin(k * 1.6 + i * 2.6 + n_l * 1.3)
                f = cauda + vao * min(1.0, alto + .07 * tremo)
                topos.append(pt(f, u * esc + tremo * .09))
                if i < 4:
                    topos.append(pt(cauda + vao * .55, (u + .25) * esc))     # vão fundo entre as línguas
            raiz = [pt(cauda, -.12 * esc)]
            c.poli(raiz + esq + [pt(cauda + vao * .6, -.8 * esc)] + topos + [pt(cauda + vao * .6, .8 * esc)] + dir_[::-1] + [pt(cauda, .12 * esc)], v)
        if k >= 6:                                                           # rasgos: o sopro se parte em línguas soltas
            for i in range((k - 4) * 4):
                f = cauda + rng.random() * max(.05, frente - cauda) * .75
                x, y = pt(f, rng.random() * 1.8 - .9)
                r = 1.5 + rng.random() * (1 + (k - 6) * .9)
                c.poli([(x, y - r * 4), (x + r, y), (x, y + r * 2.5), (x - r, y)], 0)
        for i in range(12):                                                  # fagulhas à frente
            f = frente * (.55 + .5 * rng.random())
            x, y = pt(f, (rng.random() * 2 - 1) * 1.12)
            y -= k * 1.5 * rng.random()
            if 3 < y < H - 3 and not (k > 9 and i % 2):
                c.losango(x, y, 1.4, 3.5, T2 if i % 3 else T1)

    out = {}
    out["mg_labareda"] = dict(quadros=quadros(12, W, H, lab, V.BRASA), tam=(W, H), dura=15, longo=True, anim={"deita": MIRA},
                              bones=[V.RAIZ, DEITA, folha_deitada("a", 78, 98, W, H, 0, "deita"),
                                     folha_deitada("b", 46, 94, W, H, 62, "deita"), folha_deitada("c", 46, 94, W, H, -62, "deita")])

    # ---------------- muralha: cortina viva em laço, alta e rala para ver quem está atrás ----------------
    W2, H2 = 112, 48

    def mur(c, k, t):
        p = k / 8
        rng = np.random.default_rng(11)
        base = H2 - 1
        for camada, (v, esc) in enumerate(((T4, 1.0), (T3, .72), (T2, .46), (T1, .22))):
            for i in range(15):
                x = 4 + i * 7.5 + math.sin(i * 3.1) * 1.5
                fase = (p + rng.random()) % 1
                alt = (17 + 25 * rng.random()) * (.7 + .3 * math.sin(fase * TAU)) * esc
                if camada == 3 and i % 2:
                    continue
                V.lingua(c, x, base - 1, 6.4 * (.5 + .5 * esc), alt, math.sin(fase * TAU + i) * 4.5 * esc, v) if camada == 0 else \
                    c.poli([(x + math.sin(fase * TAU + i) * 4 * esc, base - alt), (x + 4.5 * esc + .5, base - alt * .3), (x + 3.5 * esc, base),
                            (x - 3.5 * esc, base), (x - 4.5 * esc - .5, base - alt * .35), (x - 1.5 * esc, base - alt * .55)], v)
        for i in range(12):                                                  # pedaços que sobem e se soltam
            f = (p + i / 12 * 5) % 1
            x = 6 + (i * 37) % 100 + math.sin(f * 6 + i) * 2
            y = 30 - f * 28
            r = 2.6 * (1 - f)
            c.poli([(x, y - r * 2.4), (x + r, y), (x, y + r), (x - r, y)], T3 if f > .5 else T2)

    q = quadros(8, W2, H2, mur, V.BRASA, vazio=False)
    sobe = {"raiz": {"scale": [1.0, "math.min(1.0, 0.15 + query.life_time * 4.0) * math.clamp((6.1 - query.life_time) * 2.5, 0.0, 1.0)", 1.0]}}
    atras = {"name": "t", "parent": "raiz", "pivot": [0, 0, 0],
             "cubes": [{"origin": [-55, -1, 3], "size": [116, 36, 0], "uv": {"north": {"uv": [W2, 0], "uv_size": [-W2, H2]}}}]}
    out["mg_muralha"] = dict(quadros=q, laco=12, tam=(W2, H2), dura=124, longo=True, anim=sobe, bones=[V.RAIZ, V.pe("a", 112, 44, W2, H2, 0, (0, -1, -2)), atras])

    # ---------------- brasa: carvão rachado aceso com a chama enrolada ----------------
    def brasa(c, k, t):
        p = k / 8
        M = 16
        V.lingua(c, M, 33, 9, 27 + 3 * math.sin(p * TAU), math.sin(p * TAU) * 5, T4)
        V.lingua(c, M - 6, 37, 4.5, 14 + 4 * math.sin(p * TAU + 2), -3, T4)
        V.lingua(c, M + 6, 37, 4.5, 15 + 4 * math.sin(p * TAU + 4), 3, T4)
        c.poli([(5, 40), (8, 31), (14, 28), (22, 30), (27, 37), (25, 44), (17, 47), (9, 46)], .12)    # o carvão
        c.poli([(6, 38), (9, 32), (14, 29), (21, 31), (18, 34), (11, 35)], T5)
        c.poli([(20, 40), (26, 37), (24, 44), (18, 46)], .12)
        for a, b in (((15, 30), (17, 37)), ((17, 37), (10, 40)), ((17, 37), (23, 41)), ((17, 37), (15, 45))):
            c.linha([a, b], T2 if (k + int(a[0])) % 3 else T1, 2)
        c.disco(17, 38, 1.6, T1)
        for i in range(4):
            f = (p + i / 4) % 1
            c.losango(M + math.sin(f * 7 + i * 2) * 9, 28 - f * 27, 1, 2.6 * (1 - f) + .8, T2)

    out["mg_brasa"] = dict(quadros=quadros(8, 32, 48, brasa, V.BRASA, vazio=False), laco=10, tam=(32, 48), dura=402, longo=True,
                           anim={"raiz": {"scale": "math.min(1.0, query.life_time * 3.0) * math.clamp((20.0 - query.life_time) * 0.7, 0.0, 1.0)"}},
                           bones=[V.RAIZ] + cruz(15, 22, 32, 48, -2, (45, -45)))

    # ---------------- jato d'água: cabeça em crista e duas fitas trançadas; o próprio cliente leva ----------------
    def jato(c, k, t):
        p = k / 6
        M = 16
        for s, v in ((1, T4), (-1, T3)):
            pts = [(M + s * math.sin(y / 11 - p * TAU) * (3 + y * .06), y) for y in range(12, 127, 3)]
            for i in range(len(pts) - 1):
                f = i / len(pts)
                c.linha(pts[i:i + 2], v, max(1, int(8 * (1 - f) + 1)))
                if i % 4 != 3 and f < .75:
                    c.linha(pts[i:i + 2], T2 if s > 0 else T1, 2 if f < .3 else 1)
        c.poli([(M, 1), (M + 9, 8), (M + 12, 19), (M + 6, 16), (M + 4, 30), (M, 24), (M - 4, 30), (M - 6, 16), (M - 12, 19), (M - 9, 8)], T3)
        c.poli([(M, 3), (M + 6, 10), (M + 3, 20), (M - 3, 20), (M - 6, 10)], T2)
        c.oval(M, 9, 3.5, 5, T1)
        for i in range(12):
            f = (p + i * .317) % 1
            V.gota(c, M + (-1) ** i * (8 + 5 * f), 20 + f * 90 + i * 2, 1.9 * (1 - f * .6), 3)

    LJ, CJ = 14, 56       # largura e comprimento em unidades
    jq = quadros(6, 32, 128, jato, AGUA, vazio=False)
    anda = "(query.life_time * 480.0)"       # 30 blocos/s = projétil de 1,5 bloco/tick
    voo = lambda comp, a=anda: {"deita": MIRA,
                                "voa": {"position": [0, a, 0], "scale": f"{a} < query.property('fendas:longe') * 16.0 ? 1.0 : 0.0"},
                                "estica": {"scale": [1.0, f"math.min(1.0, {a} / {comp}.0 + 0.1)", 1.0]}}
    VOA = [V.RAIZ, DEITA, {"name": "voa", "parent": "deita", "pivot": [0, 0, 0]}, {"name": "estica", "parent": "voa", "pivot": [0, 0, 0]}]
    out["mg_jato_agua"] = dict(quadros=jq, laco=16, tam=(32, 128), dura=14, longo=True, anim=voo(CJ),
                               bones=VOA + [V.pe(f"p{i}", LJ, CJ, 32, 128, g, (0, -CJ, 0), pai="estica") for i, g in enumerate((0, 90))])

    def bate(c, k, t):
        M = 32
        abre = 1 - (1 - t) ** 2
        for i in range(9):
            a = math.pi + (i + .5) * math.pi / 9
            r = 8 + 22 * abre
            x, y = M + math.cos(a) * r, 40 + math.sin(a) * r + 20 * t * t
            x0, y0 = M + math.cos(a) * r * .35, 40 + math.sin(a) * r * .35 + 14 * t * t
            if k < 4:
                c.linha([(x0, y0), (x, y)], T4, 5 - k)
                c.linha([(x0, y0), (x, y)], T2, max(1, 3 - k))
            V.gota(c, x, y, 3.8 * (1 - t * .75), 2)
        if k < 3:
            c.oval(M, 44, 10 + k * 8, 5 - k, T3)
            c.estrela(M, 38, 15 - k * 4, T1)

    out["mg_jato_bate"] = dict(quadros=quadros(7, 64, 64, bate, AGUA), tam=(64, 64), dura=9, anim=SOMBRA_CHAO, bones=[V.RAIZ] + cruz(26, 26, 64, 64, -16))

    # ---------------- bolha: aro em quatro planos, com o reflexo que corre e ondula ----------------
    def bolha(c, k, t):
        p = k / 12
        M = 32

        def pt(a, d=0):
            r = 29 + 1.4 * math.sin(a * 3 + p * TAU) - d
            return (M + math.cos(a) * r, M + math.sin(a) * r)

        def arco(a0, a1, v, g=1, d=0.0):
            pts = [pt(a0 + (a1 - a0) * i / 12, d) for i in range(13)]
            c.linha(pts, v, g)

        gira = p * TAU
        for i, v in enumerate((T3, T4, T3)):
            arco(gira + i * TAU / 3, gira + i * TAU / 3 + 1.25, v)
        arco(3.55, 4.5, T2, 3, 3.5)                                          # janela de luz no alto, à esquerda
        arco(3.7, 4.25, T1, 2, 3.5)
        arco(.55, 1.05, T2, 2, 3.5)
        c.estrela(*pt(4.85, 5), 3.5, T1)
        c.estrela(*pt(gira * -1 + 1, 1), 3, T2)

    bq = quadros(12, 64, 64, bolha, h("ffffff e8fbff b6eeff 7ccdf0 b9a6ee 3f6f9f"), borda=False, vazio=False)
    out["mg_bolha"] = dict(quadros=bq, laco=10, tam=(64, 64), dura=202, longo=True,
                           anim={"raiz": {"scale": ["1.0 + math.sin(query.life_time * 310.0) * 0.05", "1.0 - math.sin(query.life_time * 310.0) * 0.05", "1.0 + math.sin(query.life_time * 310.0) * 0.05"]},
                                 "gira": V.giro(25)},
                           bones=[V.RAIZ, {"name": "gira", "parent": "raiz", "pivot": [0, 0, 0]}] + cruz(38, 38, 64, 64, -5, (0, 45, 90, 135), "gira"))

    def estoura(c, k, t):
        M = 32
        abre = 1 - (1 - t) ** 2
        r = 24 + 8 * abre
        for i in range(12):
            a = i * TAU / 12
            corda = .42 * (1 - t * 1.3)
            if corda > 0:
                c.linha([(M + math.cos(a - corda / 2) * r, M + math.sin(a - corda / 2) * r), (M + math.cos(a) * (r + 1), M + math.sin(a) * (r + 1)),
                         (M + math.cos(a + corda / 2) * r, M + math.sin(a + corda / 2) * r)], T2, 2 if k < 2 else 1)
            V.gota(c, M + math.cos(a + .25) * (r + 1), M + math.sin(a + .25) * (r + 1) + 16 * t * t, 2.6 * (1 - t * .8), 2)
        if k < 2:
            c.estrela(M + 12, M - 14, 10, T1)

    out["mg_bolha_estoura"] = dict(quadros=quadros(6, 64, 64, estoura, AGUA), tam=(64, 64), dura=8, anim=SOMBRA_CHAO, bones=[V.RAIZ] + cruz(38, 38, 64, 64, -5))

    # ---------------- chuva mansa: nuvem recortada lá em cima e cortinas de riscos até o chão ----------------
    def nuvem(c, x, y, larg, p, rng_s):
        rng = np.random.default_rng(rng_s)
        bolas = [(x - larg * .5 + larg * i / 6 + math.sin(p * TAU + i) * .8, y - math.sin((i + .5) / 7 * math.pi) * larg * .16, larg * (.09 + .07 * math.sin((i + .5) / 7 * math.pi)) + rng.random())
                 for i in range(7)]
        for bx, by, r in bolas:
            c.disco(bx, by, r, T4)
        c.poli([(x - larg * .56, y + 3), (x - larg * .4, y - 4), (x + larg * .4, y - 4), (x + larg * .56, y + 3), (x + larg * .4, y + 6), (x - larg * .4, y + 6)], T4)
        for bx, by, r in bolas:
            c.disco(bx - 1, by - 2, r * .72, T3)
            c.disco(bx - 2, by - 3, r * .42, T2)
        c.linha([(x - larg * .42, y + 5), (x + larg * .42, y + 5)], T5, 2)

    def chuva(c, k, t):
        p = k / 8
        nuvem(c, 46, 30, 76, p, 3)                                           # nuvem de lado: (0..92, 0..40)
        cx, cy = 46, 90                                                      # barriga da nuvem vista de baixo: (0..92, 44..136)
        for i in range(18):                                                  # contorno em gomos
            a = i * TAU / 18 + p * TAU / 18
            r = 33 + 2 * math.sin(i * 2.7)
            c.disco(cx + math.cos(a) * r, cy + math.sin(a) * r, 8 + 2 * (i % 3), T4)
        c.disco(cx, cy, 35, T4)
        for i in range(3):                                                   # o olho do aguaceiro: três braços girando
            a0 = i * TAU / 3 + p * TAU / 3
            pts = [(cx + math.cos(a0 + j * .3) * (6 + j * 3.6), cy + math.sin(a0 + j * .3) * (6 + j * 3.6)) for j in range(9)]
            for j in range(8):
                c.linha(pts[j:j + 2], T5, max(1, int(7 * math.sin(math.pi * (j + 1) / 10))))
                c.linha([(x - 2, y - 3) for x, y in pts[j:j + 2]], T3, max(1, int(3 * math.sin(math.pi * (j + 1) / 10))))
        c.disco(cx, cy, 6, T5)
        rng = np.random.default_rng(9)                                       # riscos de chuva: (96..128, 0..128), laço de 32 px
        for i in range(7):
            x, y0, comp = 98 + rng.random() * 27, rng.random() * 32, 6 + rng.random() * 8
            for j in range(-1, 5):
                y = y0 + j * 32 + p * 32
                c.linha([(x, y), (x, y + comp)], T5 if i % 2 else .35, 1)
                c.linha([(x, y + comp - 3), (x, y + comp)], T1, 1)

    paleta = h("ffffff dcecff a9bfe6 6f86b8 4a5688 2c3054")
    cq = quadros(8, 128, 136, chuva, paleta, borda=False, vazio=False)

    def face(nome, origem, size, uv, uvs, rot=None, face_="north", pai="raiz"):
        x, y, z = origem
        return {"name": nome, "parent": pai, "pivot": [x + size[0] / 2, y, z + size[2] / 2], **({"rotation": rot} if rot else {}),
                "cubes": [{"origin": origem, "size": size, "uv": {face_: {"uv": uv, "uv_size": uvs}}}]}

    ossos = [V.RAIZ, {"name": "nuvem", "parent": "raiz", "pivot": [0, 130, 0]},
             face("ceu", [-64, 128, -64], [128, 0, 128], [92, 136], [-92, -92], face_="up", pai="nuvem")]
    for i, (giro, z, larg) in enumerate(((0, -30, 104), (0, 28, 96), (90, 4, 112), (40, 0, 90))):
        ossos.append(face(f"l{i}", [-larg / 2, 120 + (i % 3) * 3, z], [larg, larg * .43, 0], [0, 0], [92, 40], [0, giro, 0], pai="nuvem"))
    pos = [(-52, 10, 20), (30, 46, -35), (-18, -50, 60), (48, -14, 90), (-30, 48, -60), (10, 4, 10), (16, -38, -15), (-4, 26, 75)]
    for i, (x, z, giro) in enumerate(pos):
        ossos.append(face(f"c{i}", [x - 12, -4, z], [24, 128, 0], [96, 0], [32, 128], [0, giro, 0]))
    out["mg_chuva"] = dict(quadros=cq, laco=12, tam=(128, 136), dura=172, longo=True, bones=ossos,
                           anim={"raiz": {"scale": [1.0, 1.0, 1.0]},
                                 "nuvem": {"scale": "math.min(1.0, 0.3 + query.life_time * 2.0) * math.clamp((8.5 - query.life_time) * 1.5, 0.0, 1.0)"},
                                 **{f"c{i}": {"scale": "(query.life_time > 0.45 && query.life_time < 8.4) ? 1.0 : 0.0"} for i in range(len(pos))}})

    # ---------------- cristais de gelo que brotam e se partem (trilha, impactos) ----------------
    def cristais(c, k, t):
        M, base = 32, 46
        g = min(1, .25 + k * .28)
        if k < 8:
            for dx, alt, larg, ang in ((-17, 18, 4.5, -.75), (16, 21, 5, .7), (-8, 30, 6, -.35), (9, 26, 5.5, .3), (0, 40, 7, .03), (-22, 10, 3, -1.1), (22, 11, 3, 1.1)):
                V.cristal(c, M + dx * g, base, alt * g, larg * g, ang)
            c.linha([(M - 24 * g, base), (M + 24 * g, base)], T2, 2)
            if k in (3, 5):
                c.estrela(M - 2 + k, base - 36, 6, T1)
        else:
            u = (k - 7) / 4
            rng = np.random.default_rng(4)
            for i in range(16):
                a = -rng.random() * math.pi
                r = 8 + rng.random() * 18 + u * 14
                x, y = M + math.cos(a) * r, base - 8 + math.sin(a) * r + u * u * 18
                V.cristal(c, x, y, 8 * (1 - u * .7), 2.6 * (1 - u * .6), a * 2 + k)

    out["mg_cristais"] = dict(quadros=quadros(12, 64, 48, cristais, V.GELO), tam=(64, 48), dura=18, anim=SOMBRA_CHAO,
                              bones=[V.RAIZ] + cruz(22, 17, 64, 48, -1, (20, 110)))

    # ---------------- congelado: cristais que sobem pelos lados e deixam o meio à vista ----------------
    def prende(c, k, t):
        base = 62
        for x, alt, larg, ang in ((7, 40, 6, -.16), (41, 46, 6.5, .14), (13, 27, 5, -.45), (35, 24, 5, .5), (4, 20, 3.5, -.6), (44, 18, 3.5, .65),
                                  (19, 14, 4, -.2), (29, 17, 4.5, .15), (24, 10, 3.5, 0)):
            V.cristal(c, x, base, alt, larg, ang)
        c.linha([(2, base), (46, base)], T2, 3)
        for x, y in ((9, 22), (42, 17)):                                     # pontas soltas perto da cabeça
            V.cristal(c, x, y + 6, 9, 3, 0)
        brilho = [(9, 28), (40, 22), (16, 48), (33, 46)][k % 4]
        c.estrela(*brilho, 6, T1)

    out["mg_gelo_prende"] = dict(quadros=quadros(4, 48, 64, prende, V.GELO, vazio=False), laco=7, tam=(48, 64), dura=52, longo=True,
                                 anim={"raiz": {"scale": [1.0, "math.min(1.0, 0.15 + query.life_time * 5.0)", 1.0]}},
                                 bones=[V.RAIZ] + cruz(25, 33, 48, 64, -1, (0, 60, 120)))

    def estilhaca(c, k, t):
        M = 32
        rng = np.random.default_rng(8)
        abre = 1 - (1 - t) ** 2.2
        if k < 3:
            c.estrela(M, M, 30 - k * 7, T2)
            c.losango(M, M, 9 - k * 2, 13 - k * 3, T1)
        for i in range(14):
            a = i * TAU / 14 + rng.random() * .3
            r = 6 + (14 + rng.random() * 10) * abre
            V.cristal(c, M + math.cos(a) * r, M + math.sin(a) * r + 10 * t * t, (11 + 4 * (i % 3)) * (1 - t * .65), 3.4 * (1 - t * .6), a + math.pi / 2)

    out["mg_estilhaca"] = dict(quadros=quadros(8, 64, 64, estilhaca, V.GELO), tam=(64, 64), dura=10, anim=SOMBRA_CHAO, bones=[V.RAIZ] + cruz(32, 32, 64, 64, -16))

    # ---------------- raio entre dois pontos: grosso e ramificado, esticado até o alvo ----------------
    def raio(W_, H_, seed):
        def pinta_raio(c, k, t):
            rng = np.random.default_rng(seed + k // 1)
            M = W_ / 2
            n = H_ // 12
            tronco = [(M, H_)] + [(M + rng.uniform(-W_ * .22, W_ * .22), H_ - H_ * i / n) for i in range(1, n)] + [(M, 0)]
            if k < 5:
                for _ in range(5):
                    i = int(rng.integers(1, len(tronco) - 1))
                    x, y = tronco[i]
                    s = rng.choice([-1, 1])
                    g = [(x, y), (x + s * 6, y - 4), (x + s * 5, y - 11), (x + s * (11 + rng.random() * 4), y - 17)]
                    c.linha(g, T4, 3)
                    c.linha(g, T2, 1)
                V.raio_(c, tronco, 4 if k < 3 else 2)
                for x, y in (tronco[0], tronco[-1]):
                    c.estrela(x, y, 9, T2)
            else:
                for i in range(len(tronco) - 1):
                    if (i + k) % 3 == 0:
                        V.raio_(c, tronco[i:i + 2], 1)
        return pinta_raio

    COMPR = 64
    liga = {"deita": MIRA, "estica": {"scale": [1.0, f"query.property('fendas:longe') * 16.0 / {COMPR}.0", 1.0]}}
    ARCO = [V.RAIZ, DEITA, {"name": "estica", "parent": "deita", "pivot": [0, 0, 0]}]
    out["mg_raio_liga"] = dict(quadros=quadros(7, 32, 96, raio(32, 96, 70), V.RAIO), tam=(32, 96), dura=8, longo=True, anim=liga,
                               bones=ARCO + [V.pe(f"p{i}", 18, COMPR, 32, 96, g, pai="estica") for i, g in enumerate((0, 90))])

    # ---------------- choque: arcos que abraçam o corpo ----------------
    def choque(c, k, t):
        rng = np.random.default_rng(90 + k)
        for i, (cy, rx, ry, tom) in enumerate(((17, 17, 7, .35), (33, 20, 8, -.3), (49, 17, 7, .25))):
            if k > 4 and (i + k) % 2:
                continue
            a0 = k * 1.7 + i * 2.3
            pts = []
            for j in range(12):                                              # volta quebrada em torno do corpo
                a = a0 + j * .42
                jit = (1 if j % 2 else -1) * rng.uniform(.6, 3.2)
                x, y = math.cos(a) * (rx + jit), math.sin(a) * (ry + jit)
                pts.append((24 + x, cy + y + x * tom))
            V.raio_(c, pts, 2 if k < 3 else 1)
            c.estrela(*pts[-1], 6, T1)
        if k < 2:
            V.raio_(c, V.zigue((24, 0), (20, 62), 8, 7, rng), 2)

    out["mg_choque"] = dict(quadros=quadros(7, 48, 64, choque, V.RAIO), tam=(48, 64), dura=9, anim=SOMBRA_CHAO, bones=[V.RAIZ] + cruz(21, 29, 48, 64, -2, (20, 110)))

    # ---------------- vapor: três novelos que sobem enrolando ----------------
    def vapor(c, k, t):
        fim = max(0, t - .55) * 2.1
        for i, (x0, lado, alt) in enumerate(((11, -1, .85), (25, 1, 1.15), (38, 1, .95))):
            topo = 44 - 32 * t * alt - (i == 1) * 8
            pts = [(x0 + math.sin(j * .5 - t * 6 + i * 2) * 4.5, topo + 26 - j * 2) for j in range(13)]
            x, y = pts[-1]
            cx = x + lado * 5
            for j in range(1, 14):                                           # caracol no alto: fiapo, não bolha
                a = (math.pi if lado > 0 else 0) + lado * j * .42
                r = 5 * (1 - j / 19)
                pts.append((cx + math.cos(a) * r, y + math.sin(a) * r))
            for j in range(int(fim * 20), len(pts) - 1):
                g = max(1, int(4.6 * math.sin(math.pi * min(1, (j + 3) / 28)) * (1 - fim * .5)))
                c.linha(pts[j:j + 2], T3, g + 1)
                c.linha([(a - 1, b) for a, b in pts[j:j + 2]], T1 if j > 8 else T2, max(1, g - 2))

    out["mg_vapor"] = dict(quadros=quadros(9, 48, 64, vapor, FUMO), tam=(48, 64), dura=14, anim=SOMBRA_CHAO, bones=[V.RAIZ] + cruz(21, 28, 48, 64, -4))
    return out
