"""Efeitos em entidade das técnicas de tiro, equipe cordas (classes/tiro_cordas.ts). Chamado pelo gen_vfx.py.
Todo nome começa com `tc_`. Cada técnica tem a sua cara: Andorinha = asas e penas de luz azul; Prego do Mundo = linhas de força
e um cravo de luz alaranjada; Quatro Voltas = fio de luz verde-água e roldanas de latão; Vigia = mecanismo de latão e cobre.
Desenho quadro a quadro, miolo vazado nos impactos (o inimigo e o aviso dele continuam à vista), nada de branco nem fumaça.
O que fica preso à arma (preparo e disparo) está em art/armas/tiro_fp_cordas_fx.py."""
import math

import numpy as np
from PIL import Image

PREFIXO = "tc_"
EFEITOS: dict = {}


def registra(V):
    h = V.h
    LATAO = h("ffe7a0 eec25a c08a38 87601f 57391a 2a1a0c")
    COBRE = h("ffd0a8 f5a06a cf6c3c 98472a 5f2c1c 2c140c")
    AMBAR = h("fff0b4 ffd05c ffa62a de6c16 95390c 40180a")
    COURO = h("d09a62 a8713f 7e4e2a 5a351c 3c2314 201208")
    FERRO = h("b8bfc0 8b9294 666d71 474d52 2e3338 191c20")
    TEIXO = h("c99a5e a97c46 87602f 66461f 462e14 24170a")
    ASA = h("eaf8ff b4e2ff 74bcf6 4486d4 2c549a 15234a")
    FIO = h("e4fff4 9cf4d2 4cd4b2 249c88 17685f 0b2c2a")
    SOL = h("fff2b8 ffd35a ff9a24 e0551a 8f2a10 3c1008")
    T1, T2, T3, T4, T5 = 1.0, .75, .6, .45, .28
    TAU = 2 * math.pi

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

    def brilho(im):
        """MER (Vibrant Visuals): o claro acende, o meio-tom acende pouco e o contorno/couro não acende"""
        a = np.asarray(im).astype(float)
        lum = a[..., 0] * .3 + a[..., 1] * .6 + a[..., 2] * .1
        g = np.where(a[..., 3] == 0, 0, np.where(lum > 165, 255, np.where(lum > 95, 150, 25)))
        out = np.zeros(a.shape[:2] + (3,), np.uint8)
        out[..., 1] = g.astype(np.uint8)
        out[..., 2] = 150
        return Image.fromarray(out)

    def efeito(nome, quadros, dura, bones, anim=None, laco=None, longo=False):
        E = dict(quadros=quadros, mers=[brilho(q) for q in quadros], tam=quadros[0].size, dura=dura,
                 bones=[V.RAIZ] + bones, anim=anim or {"raiz": {"scale": 1.0}})
        if laco:
            E["laco"] = laco
        if longo:
            E["longo"] = True
        EFEITOS[nome] = E

    # ---------------------------------------------------------------- peças comuns
    def arco(t, cx, cy, r, a0, a1, v, g=1):
        n = max(3, int(abs(a1 - a0) * r / 2) + 2)
        t.linha([(cx + math.cos(a0 + (a1 - a0) * i / (n - 1)) * r, cy + math.sin(a0 + (a1 - a0) * i / (n - 1)) * r) for i in range(n)], v, g)

    def raio_de(t, cx, cy, a, r0, r1, v, g=1):
        t.linha([(cx + math.cos(a) * r0, cy + math.sin(a) * r0), (cx + math.cos(a) * r1, cy + math.sin(a) * r1)], v, g)

    def engrenagem(t, cx, cy, r, v, n=10, giro=0.0, dente=3.0, g=2, raios=4, cubo=True):
        arco(t, cx, cy, r, 0, TAU, v, g)
        for i in range(n):
            a = giro + i * TAU / n
            t.poli([(cx + math.cos(a + d) * (r + e), cy + math.sin(a + d) * (r + e)) for d, e in ((-.16, 0), (-.09, dente), (.09, dente), (.16, 0))], v)
        for i in range(raios):
            a = giro + i * TAU / max(1, raios)
            raio_de(t, cx, cy, a, r * .3, r, v, 1)
        if cubo:
            arco(t, cx, cy, r * .3, 0, TAU, v, 1)

    def pe(nome, larg, alt, W, H, pos=(0, 0, 0), uv=None, giro=0, pai="raiz"):
        """placa em pé com o CENTRO em `pos`, de frente para quem atira"""
        x, y, z = pos
        u = uv or {"uv": [0, 0], "uv_size": [W, H]}
        return {"name": nome, "parent": pai, "pivot": list(pos), "rotation": [0, giro, 0],
                "cubes": [{"origin": [x - larg / 2, y - alt / 2, z], "size": [larg, alt, 0], "uv": {"north": u}}]}

    def segmentos(n, larg, W, H, vel):
        """fita de `n` pedaços de 1 bloco para a frente, em duas folhas cruzadas: cresce com a flecha, sem esticar o desenho"""
        uv = {"uv": [W, H], "uv_size": [-W, -H]}
        bones, anim = [{"name": "mira", "parent": "raiz", "pivot": [0, 0, 0]}], {"mira": {"rotation": ["query.property('fendas:inclina')", 0, 0]}}
        for i in range(n):
            z = -(i + 1) * 16
            c = {"origin": [-larg / 2, 0, z], "size": [larg, 0, 16], "uv": {"up": uv}}
            escala = [1.0, 1.0, f"math.clamp(math.min(query.property('fendas:longe'), query.life_time * {vel}) - {i}, 0.0, 1.0)"]
            bones.append({"name": f"h{i}", "parent": "mira", "pivot": [0, 0, -i * 16], "cubes": [c]})
            bones.append({"name": f"v{i}", "parent": "mira", "pivot": [0, 0, -i * 16], "rotation": [0, 0, 90], "cubes": [c]})
            anim[f"h{i}"] = anim[f"v{i}"] = {"scale": escala}
        return bones, anim

    # ---------------------------------------------------------------- flechas no ar (de baixo = cauda, para cima = ponta)
    def flecha(tipo, N, W, H, seed):
        rng = np.random.default_rng(seed)
        fases = rng.random(12)
        pal, cabeca = {"andorinha": (ASA, ASA), "prego": (SOL, FERRO), "volta": (FIO, LATAO), "virote": (COBRE, LATAO)}[tipo]
        quadros = []
        for k in range(N):
            q = Q(W, H)
            cx = W / 2
            luz, m, cab, cou = q.tela(pal), q.tela(TEIXO), q.tela(cabeca), q.tela(COURO)
            if tipo == "prego":
                cab.poli([(cx, 1), (cx + 7, 19), (cx + 2, 16), (cx + 2, 24), (cx - 2, 24), (cx - 2, 16), (cx - 7, 19)], T2)
                cab.linha([(cx, 3), (cx, 22)], T1)
                m.poli([(cx - 2, 24), (cx + 2, 24), (cx + 2, H - 30), (cx - 2, H - 30)], T2)
                for s in (-1, 1):
                    cou.poli([(cx + s * 2, H - 44), (cx + s * 8, H - 33), (cx + s * 8, H - 26), (cx + s * 2, H - 31)], T3 if s < 0 else T2)
                    # as linhas de força: dois riscos retos rente à haste, com estalos que correm para trás
                    luz.linha([(cx + s * 11, 14), (cx + s * 11, H - 6)], T3, 1)
                    for y in range((k * 7) % 22, H - 14, 22):
                        luz.linha([(cx + s * 11, y + 8), (cx + s * 11, y + 20)], T2, 2)
                        luz.linha([(cx + s * 11, y + 8), (cx + s * 5, y + 2)], T2, 1)
                luz.linha([(cx, 26), (cx, H - 32)], T2, 1)
                ini = H - 30
            else:
                comp = 20 if tipo == "virote" else 12
                cab.poli([(cx, 1), (cx + 5, 11), (cx + 1, 9), (cx + 1, 13), (cx - 1, 13), (cx - 1, 9), (cx - 5, 11)], T2)
                fim = H - 22 if tipo != "virote" else H - 34
                m.linha([(cx, 12), (cx, fim)], T2, 3 if tipo == "virote" else 2)
                if tipo == "andorinha":     # penas de andorinha: rabo forcado comprido
                    for s in (-1, 1):
                        luz.poli([(cx + s, H - 34), (cx + s * 7, H - 24), (cx + s * 10, H - 8), (cx + s * 4, H - 20), (cx + s, H - 24)], T3 if s < 0 else T2)
                        luz.linha([(cx + s, H - 32), (cx + s * 8, H - 14)], T1)
                elif tipo == "volta":       # um fio que se enrola na haste
                    luz.linha([(cx + math.sin(y * .33 - k * 1.2) * 5, y) for y in range(14, H - 3, 2)], T2, 1)
                    for s in (-1, 1):
                        cou.poli([(cx + s, H - 30), (cx + s * 5, H - 24), (cx + s * 5, H - 18), (cx + s, H - 21)], T2)
                else:                       # virote: cintas de cobre e aletas de latão
                    for y in (15, comp + 2):
                        luz.linha([(cx - 3, y), (cx + 3, y)], T2, 2)
                    for s in (-1, 1):
                        cab.poli([(cx + s * 2, fim - 9), (cx + s * 6, fim - 1), (cx + s * 2, fim - 1)], T3)
                ini = fim
            for s in (-1, 1):             # rastro curto que se parte
                y = ini + (k * 3 + (4 if s > 0 else 0)) % 8
                while y < H - 2:
                    luz.linha([(cx + s * (1 + (y - ini) * .1), y), (cx + s * (1 + (y - ini + 4) * .1), min(H - 1, y + 4))], T3 if y < ini + 12 else T4)
                    y += 8
            for i, f in enumerate(fases):
                u = (f + k / N) % 1
                x = cx + math.sin(i * 2.4 + u * 5) * (2 + u * (W / 2 - 4))
                y = 14 + u * (H - 18)
                if i % 3 == 0:
                    luz.estrela(x, y, 3 * (1 - u), T2)
            quadros.append(q.pinta())
        return quadros

    def voadora(nome, quadros, larg, comp, bs):
        W, H = quadros[0].size
        anda = f"query.life_time * {bs * 16}"
        efeito(nome, quadros, int(30 / bs * 20) + 5, [
            {"name": "deita", "parent": "raiz", "pivot": [0, 0, 0], "rotation": [90, 0, 0]}, {"name": "voa", "parent": "deita", "pivot": [0, 0, 0]}]
            + [V.pe(f"p{i}", larg, comp, W, H, i * 60, (0, -comp * .12, 0), pai="voa") for i in range(3)],
            anim={"deita": {"rotation": ["query.property('fendas:inclina')", 0, 0]},
                  "voa": {"position": [0, anda, 0], "scale": f"{anda} < query.property('fendas:longe') * 16.0 ? 1.0 : 0.0"}},
            laco=18, longo=True)

    voadora("tc_flecha", flecha("andorinha", 6, 32, 64, 11), 11, 22, 50)
    voadora("tc_prego", flecha("prego", 6, 32, 96, 12), 11, 40, 60)
    voadora("tc_volta_flecha", flecha("volta", 6, 24, 64, 13), 8, 22, 50)
    voadora("tc_virote", flecha("virote", 4, 24, 64, 14), 8, 20, 50)

    # ================================================================ RECUO DA ANDORINHA
    def asa_de_luz(t):
        """uma asa de andorinha vista de frente: raiz na esquerda (x=2), ponta para a direita e para o alto"""
        q = Q(48, 48)
        a, ouro = q.tela(ASA), q.tela(LATAO)
        abre = min(1.0, .45 + t * 2.6)
        solta = max(0.0, (t - .5) * 2)
        frente = lambda u: (3 + 42 * u * abre, 30 - 24 * math.sin(u * math.pi * .62) * abre - 2 * u)
        # as penas: primárias compridas e juntas na ponta, secundárias curtas por cima, junto à raiz
        def pena_(u, comp, larg, v, fio):
            x, y = frente(u)
            ang = math.radians(108 - 100 * u * abre)
            comp *= 1 - .35 * solta
            dx, dy = math.cos(ang), math.sin(ang)
            cai = solta * (3 + 9 * u)
            desvia = 6 * solta * math.sin(u * 17)
            p0 = (x + desvia, y + cai)
            p1 = (x + dx * comp + desvia, y + dy * comp + cai)
            nx, ny = -dy * larg, dx * larg
            m = (p0[0] * .45 + p1[0] * .55, p0[1] * .45 + p1[1] * .55)
            a.poli([p0, (m[0] + nx, m[1] + ny), p1, (m[0] - nx, m[1] - ny)], v)
            a.linha([p0, p1], fio, 1)
        for i in range(8):
            u = .24 + i * .105
            pena_(min(1, u), 11 + 12 * u, 3.4, T4 if solta > .6 else T3 if i % 2 else T4, T2 if solta < .5 else T3)
        if solta < .6:
            # a mão da asa: massa cheia entre a borda de ataque e a raiz das penas
            cima = [frente(i / 12) for i in range(13)]
            a.poli(cima + [(x, y + 7.5 * (1 - i / 14) * abre) for i, (x, y) in reversed(list(enumerate(cima)))], T3)
            for i in range(6):
                pena_(.08 + i * .13, 7 + 2 * i, 2.4, T2, T1)
            a.linha(cima, T2, 3)
            a.linha(cima[2:], T1, 1)
            ouro.linha(cima[:5], T2, 2)
            ouro.losango(*cima[-1], 2.5, 2.5, T2)
        return q.pinta()

    def pulo():
        return fecha([asa_de_luz(k / 7) for k in range(8)])

    def placa_asa(nome, s, W_=16, y=12):
        """asa de um lado (s = +1 ou -1 em x), de frente; a raiz fica longe do meio para não tapar quem está à frente"""
        ini = 11
        x = s * ini if s > 0 else -ini - W_
        # espelho pela UV: a raiz da textura fica sempre do lado de dentro
        u = {"uv": [48, 0], "uv_size": [-48, 48]} if s < 0 else {"uv": [0, 0], "uv_size": [48, 48]}
        return {"name": nome, "parent": "raiz", "pivot": [s * ini, y, 0], "cubes": [{"origin": [x, y - W_ / 2, 0], "size": [W_, W_, 0], "uv": {"north": u}}]}

    bate = "math.max(0.0, 1.0 - query.life_time * 5.0) * 70.0 + math.sin(query.life_time * 900.0) * 9.0"
    chao_asa = lambda nome, s: {"name": nome, "parent": "raiz", "pivot": [0, 1, 0], "cubes": [
        {"origin": [6 if s > 0 else -22, 1, -8], "size": [16, 0, 16], "uv": {"up": {"uv": [48 if s > 0 else 0, 48], "uv_size": [-48 if s > 0 else 48, -48]}}}]}
    efeito("tc_pulo", pulo(), 9, [placa_asa("e", 1), placa_asa("d", -1), chao_asa("ce", 1), chao_asa("cd", -1)],
           anim={"raiz": {"scale": 1.0}, "e": {"rotation": [0, f"-({bate}) - 38.0", -8]}, "d": {"rotation": [0, f"{bate} + 38.0", 8]}})

    def pena():
        """uma pena solta: haste clara, barbas azuis; 4 quadros de cintilação"""
        quadros = []
        for k in range(4):
            q = Q(16, 16)
            a = q.tela(ASA)
            a.poli([(14, 2), (11, 9), (6, 12), (3, 13), (4, 8), (9, 4)], T3)
            a.linha([(2, 14), (13, 3)], T1 if k % 2 == 0 else T2)
            a.linha([(6, 12), (6, 8)], T2)
            a.linha([(10, 9), (10, 5)], T2)
            if k == 1:
                a.estrela(13, 3, 3, T2)
            quadros.append(q.pinta())
        return quadros

    # o rastro: penas que ficam onde a flecha passou, caem girando e somem
    VEL_A = 50
    bones, anim = [{"name": "mira", "parent": "raiz", "pivot": [0, 0, 0]}], {"mira": {"rotation": ["query.property('fendas:inclina')", 0, 0]}}
    for i in range(12):
        d = 2.2 + i * 1.7
        lado = (1 if i % 2 else -1) * (3 + (i * 5) % 4)
        y = (i * 7) % 5 - 2
        bones.append(pe(f"p{i}", 5.5, 5.5, 16, 16, (lado, y, -d * 16), pai="mira"))
        idade = f"(query.life_time - {round(d / VEL_A, 3)})"
        anim[f"p{i}"] = {"scale": f"({idade} > 0.0 && {idade} < 0.55 && query.property('fendas:longe') > {round(d + 2.5, 1)}) ? math.min(1.0, (0.55 - {idade}) * 3.0) : 0.0",
                         "position": [f"math.sin({idade} * 500.0 + {i * 60}) * 2.0", f"-{idade} * {idade} * 26.0", 0],
                         "rotation": [0, 0, f"{i * 47} + {idade} * {260 if i % 2 else -260}"]}
    efeito("tc_pena", pena(), 18, bones, anim, laco=8, longo=True)

    def bica():
        """o impacto da andorinha: o rabo forcado abre em volta do alvo e solta penas; o miolo fica vazio"""
        quadros = []
        for k in range(7):
            t = k / 6
            q = Q(48, 48)
            a, ouro = q.tela(ASA), q.tela(LATAO)
            for s in (-1, 1):
                for j, (ang, comp) in enumerate(((-.25, 1.0), (.55, .7))):
                    ang = ang if s > 0 else math.pi - ang
                    r0, r1 = 6 + 12 * t ** .7, 6 + (17 * comp) * min(1, .45 + t * 1.8)
                    if r1 > r0:
                        ux, uy = math.cos(ang), math.sin(ang)
                        p0, p1 = (24 + ux * r0, 24 + uy * r0), (24 + ux * r1, 24 + uy * r1 - 3 * t)
                        m = ((p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2)
                        lg = 3.2 * (1 - t)
                        a.poli([p0, (m[0] - uy * lg, m[1] + ux * lg), p1, (m[0] + uy * lg, m[1] - ux * lg)], T2 if t < .5 else T3)
                        a.linha([p0, p1], T1 if t < .35 else T2)
            for i in range(5):
                ang = -math.pi / 2 + i * TAU / 5
                r = 8 + 14 * t
                x, y = 24 + math.cos(ang) * r, 24 + math.sin(ang) * r + 8 * t * t
                if t > .15:
                    a.linha([(x, y), (x + 3, y - 2)], T2 if t < .7 else T4, 2 if t < .6 else 1)
            if k < 3:
                for i in range(4):
                    ouro.estrela(24 + (-1, 1, 1, -1)[i] * (7 + 4 * k), 24 + (-1, -1, 1, 1)[i] * (7 + 4 * k), 4 - k, T2)
            quadros.append(q.pinta())
        return fecha(quadros)

    efeito("tc_bica", bica(), 7, [pe("a", 15, 15, 48, 48)])

    # ================================================================ PREGO DO MUNDO
    def risco():
        """o risco longo e reto (pedaço de 1 bloco, emenda nas pontas) que afina e se parte"""
        rng = np.random.default_rng(22)
        quebra = rng.random(32)
        quadros = []
        for k in range(8):
            t = k / 7
            q = Q(16, 32)
            s, fe = q.tela(SOL), q.tela(LATAO)
            for y in range(0, 32, 2):
                if quebra[y // 2] < (t - .45) * 1.9:
                    continue
                s.linha([(8, y), (8, y + 2)], T1 if t < .2 else T2 if t < .5 else T4, 3 if t < .25 else 1)
                if t < .6:
                    for x in (3, 13):
                        if (y + k * 6) % 32 < 14:
                            fe.linha([(x, y), (x, y + 2)], T3)
            quadros.append(q.pinta(borda=False))
        return fecha(quadros)

    def anel_quadrado():
        """o anel de força em losango, vazado, por onde a flecha passou"""
        q = Q(32, 32)
        s, fe = q.tela(SOL), q.tela(LATAO)
        pts = [(16, 3), (29, 16), (16, 29), (3, 16)]
        for i in range(4):
            a, b = pts[i], pts[(i + 1) % 4]
            lerp = lambda u: (a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u)
            s.linha([lerp(0), lerp(.3)], T2, 2)
            s.linha([lerp(.7), lerp(1)], T2, 2)
            fe.linha([a, (a[0] + (16 - a[0]) * .3, a[1] + (16 - a[1]) * .3)], T2, 1)
        return q.pinta()

    VEL_P = 60
    bones, anim = segmentos(28, 5, 16, 32, VEL_P)
    efeito("tc_risco", risco(), 14, bones, anim, longo=True)
    bones, anim = [{"name": "mira", "parent": "raiz", "pivot": [0, 0, 0]}], {"mira": {"rotation": ["query.property('fendas:inclina')", 0, 0]}}
    for i in range(7):
        d = 3.0 + i * 3.5
        bones.append(pe(f"a{i}", 22, 22, 32, 32, (0, 0, -d * 16), pai="mira"))
        idade = f"(query.life_time - {round(d / VEL_P, 3)})"
        anim[f"a{i}"] = {"scale": f"({idade} > 0.0 && {idade} < 0.3 && query.property('fendas:longe') > {d}) ? (0.7 + {idade} * 2.5) : 0.0"}
    efeito("tc_ondas", [anel_quadrado()], 14, bones, anim, laco=1, longo=True)

    def cravo_de_luz(t_, s, x, y, r, forca=1.0):
        """cruz de cravo: quatro pontas compridas em losango e miolo aberto"""
        for i in range(4):
            a = i * math.pi / 2 - math.pi / 2
            comp = r * (1.0 if i != 2 else 1.25)
            p1 = (x + math.cos(a) * comp, y + math.sin(a) * comp)
            m = (x + math.cos(a) * comp * .45, y + math.sin(a) * comp * .45)
            nx, ny = -math.sin(a) * r * .16 * forca, math.cos(a) * r * .16 * forca
            p0 = (x + math.cos(a) * r * .2, y + math.sin(a) * r * .2)
            s.poli([p0, (m[0] + nx, m[1] + ny), p1, (m[0] - nx, m[1] - ny)], t_)
            s.linha([p0, p1], T1 if t_ > T4 else T3)

    def cravo():
        """o golpe no inimigo: a cruz do cravo estala e um losango abre em volta"""
        quadros = []
        for k in range(8):
            t = k / 7
            q = Q(64, 64)
            s, fe = q.tela(SOL), q.tela(LATAO)
            r = 30 * min(1, .55 + t * 2)
            if t < .75:
                for i in range(4):
                    a = i * math.pi / 2
                    raio_de(s, 32, 32, a, 9 + 14 * t, r, T2 if t < .45 else T3, 3 if t < .3 else 1)
                    raio_de(s, 32, 32, a, 11 + 14 * t, r * .8, T1 if t < .35 else T2)
            d = 10 + 18 * t ** .7
            for i in range(4):
                p = [(32 + d, 32), (32, 32 + d), (32 - d, 32), (32, 32 - d)]
                a, b = p[i], p[(i + 1) % 4]
                if i % 2 == 0 or t < .7:
                    fe.linha([a, ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)] if t > .6 else [a, b], T2 if t < .5 else T4, 2 if t < .35 else 1)
            for i in range(4):
                a = i * math.pi / 2 + math.pi / 4
                rr = 12 + 18 * t
                s.losango(32 + math.cos(a) * rr, 32 + math.sin(a) * rr + 6 * t * t, 2.5 * (1 - t), 2.5 * (1 - t), T2)
            quadros.append(q.pinta())
        return fecha(quadros)

    efeito("tc_cravo", cravo(), 10, [pe("a", 30, 30, 64, 64)])

    def rachas(s, sombra, cx, cy, alcance, quanto, seed=41):
        """rachaduras em ziguezague a partir do cravo: sombra escura na parede e o fio aceso por dentro"""
        rng = np.random.default_rng(seed)
        for i in range(7):
            a = i * TAU / 7 + rng.uniform(-.25, .25)
            L = alcance * rng.uniform(.65, 1)
            pts = [(cx + math.cos(a) * 5, cy + math.sin(a) * 5)]
            for j in range(1, 5):
                aa = a + rng.uniform(-.35, .35)
                r = 5 + (L - 5) * j / 4
                pts.append((cx + math.cos(aa) * r, cy + math.sin(aa) * r))
            n = max(2, int(round(1 + 4 * quanto)))
            sombra.linha(pts[:n], T5, 3)
            s.linha(pts[:n], T3 if i % 2 else T2, 1)
            if i % 2 == 0 and quanto > .7:
                b = pts[2]
                g = (b[0] + math.cos(a + 1.0) * L * .25, b[1] + math.sin(a + 1.0) * L * .25)
                sombra.linha([b, g], T5, 2)
                s.linha([b, g], T3)

    def racha():
        quadros = []
        for k in range(12):
            t = k / 11
            q = Q(64, 64)
            sombra, s, fe = q.tela(FERRO), q.tela(SOL), q.tela(LATAO)
            rachas(s if t < .6 else fe, sombra, 32, 32, 30, min(1, .25 + t * 4) * (1 - max(0, t - .7) * 2.2))
            if t < .7:
                cravo_de_luz(T2, s, 32, 32, 24 * min(1, .6 + t * 3) * (1 - max(0, t - .35)), 1.2 - t)
            if t < .25:
                for i in range(8):
                    raio_de(s, 32, 32, i * math.pi / 4 + .39, 12 + 40 * t, 22 + 40 * t, T2, 1)
            fe.losango(32, 32, 4 * (1 - t * .5), 4 * (1 - t * .5), T2)
            quadros.append(q.pinta(borda=False))
        return fecha(quadros)

    parede = {"name": "f", "parent": "raiz", "pivot": [0, 0, 0], "cubes": [{"origin": [-13, -13, 0], "size": [26, 26, 0], "uv": {"north": {"uv": [0, 0], "uv_size": [64, 64]}}}]}
    efeito("tc_racha", racha(), 24, [parede], anim={"raiz": {"scale": 1.0}, "f": {"rotation": ["query.property('fendas:inclina')", 0, 0]}}, longo=True)

    def cravado():
        """o preso: na parede o cravo aceso e as rachaduras; de lado, a haste de ferro atravessando o peito"""
        quadros = []
        for k in range(8):
            pulso = .5 + .5 * math.sin(k / 8 * TAU)
            q = Q(96, 48)
            sombra, s, cou, lat, fe = q.tela(FERRO), q.tela(SOL), q.tela(COURO), q.tela(LATAO), q.tela(FERRO)
            rachas(s, sombra, 24, 24, 23, 1.0)
            cravo_de_luz(T2, s, 24, 24, 15 + 2 * pulso)
            lat.losango(24, 24, 5, 5, T2)
            s.losango(24, 24, 2 + pulso, 2 + pulso, T1)
            fe.linha([(50, 24), (94, 24)], T2, 5)
            fe.linha([(52, 23), (90, 23)], T1, 1)
            s.linha([(50, 19), (92, 19)], T3)
            s.linha([(50, 29), (92, 29)], T3)
            for x in (56, 70, 84):
                s.linha([(x - (k * 2) % 14 + 7, 19), (x - (k * 2) % 14 + 2, 24), (x - (k * 2) % 14 + 7, 29)], T2)
            lat.poli([(87, 18), (91, 18), (91, 30), (87, 30)], T2)
            for lado in (-1, 1):
                cou.poli([(49, 24 + lado * 2), (54, 24 + lado * 9), (63, 24 + lado * 9), (59, 24 + lado * 2)], T2)
            quadros.append(q.pinta())
        return quadros

    placa = {"name": "p", "parent": "raiz", "pivot": [0, 0, 0], "cubes": [{"origin": [-18, -18, 0], "size": [36, 36, 0], "uv": {"north": {"uv": [0, 0], "uv_size": [48, 48]}}}]}
    eixo = [{"origin": [0, -8, -1], "size": [0, 16, 24], "uv": {"east": {"uv": [96, 0], "uv_size": [-48, 48]}}}]
    efeito("tc_cravado", cravado(), 60, [placa, {"name": "e", "parent": "raiz", "pivot": [0, 0, 0], "cubes": eixo},
                                         {"name": "f", "parent": "raiz", "pivot": [0, 0, 0], "rotation": [0, 0, 90], "cubes": eixo}],
           anim={"raiz": {"scale": "math.min(1.0, 0.6 + query.life_time * 4.0)"}}, laco=10)

    def preso():
        """selo quadrado no chão: quatro cravos apontados para os pés, que apertam"""
        quadros = []
        for k in range(8):
            q = Q(64, 64)
            lat, s = q.tela(LATAO), q.tela(SOL)
            aperta = (k % 8) / 8
            for d, v, g in ((27, T3, 2), (18, T4, 1)):
                p = [(32, 32 - d), (32 + d, 32), (32, 32 + d), (32 - d, 32)]
                for i in range(4):
                    a, b = p[i], p[(i + 1) % 4]
                    lat.linha([a, (a[0] + (b[0] - a[0]) * .35, a[1] + (b[1] - a[1]) * .35)], v, g)
                    lat.linha([(a[0] + (b[0] - a[0]) * .65, a[1] + (b[1] - a[1]) * .65), b], v, g)
            for i in range(4):
                a = i * math.pi / 2 + math.pi / 4
                r = 28 - 7 * aperta
                ux, uy = math.cos(a), math.sin(a)
                s.poli([(32 + ux * (r - 13), 32 + uy * (r - 13)), (32 + ux * r - uy * 3, 32 + uy * r + ux * 3), (32 + ux * r + uy * 3, 32 + uy * r - ux * 3)], T2)
                s.linha([(32 + ux * (r - 11), 32 + uy * (r - 11)), (32 + ux * (r + 1), 32 + uy * (r + 1))], T1)
            quadros.append(q.pinta())
        return quadros

    efeito("tc_preso", preso(), 60, [V.plano("a", 24, 64, pai="raiz")], anim={"raiz": {"scale": "math.min(1.0, 0.4 + query.life_time * 5.0)"}}, laco=10)

    # ================================================================ QUATRO VOLTAS
    def fio(forte):
        """um pedaço de 1 bloco do fio: dois cabos trançados de luz, com contas que correm; `forte` = três cabos e mais largo"""
        quadros = []
        for k in range(12):
            t = k / 11
            q = Q(16, 32)
            a, lat = q.tela(FIO), q.tela(LATAO)
            cai = max(0.0, (t - .55) * 2.2)
            cabos = 3 if forte else 2
            for c in range(cabos):
                for y in range(0, 32, 2):
                    if ((y // 2) * 7 + c * 5) % 16 < cai * 16:
                        continue
                    fx_ = lambda yy: 8 + math.sin(yy / 32 * TAU + c * TAU / cabos - k * 1.3) * (4.5 if forte else 3)
                    a.linha([(fx_(y), y), (fx_(y + 2), y + 2)], T2 if t < .5 else T3 if t < .75 else T4, 2 if (forte and t < .45) else 1)
            if cai < .4:
                y = (k * 7) % 32
                (lat if not forte else a).losango(8, y, 3 if forte else 2, 4 if forte else 3, T1 if forte else T2)
            quadros.append(q.pinta(borda=True))
        return fecha(quadros)

    for nome, forte in (("tc_fio", False), ("tc_fio2", True)):
        bones, anim = segmentos(28, 13 if forte else 9, 16, 32, 48)
        efeito(nome, fio(forte), 24, bones, anim, longo=True)

    def roldana(n):
        """a roldana da n-ésima virada (1..4): aro vazado que gira, n marcas acesas, e a cada volta mais luz"""
        quadros = []
        for k in range(8):
            t = k / 7
            q = Q(64, 64)
            lat, a, cob = q.tela(LATAO), q.tela(FIO), q.tela(COBRE)
            r = (17 + 2 * n) * min(1, .6 + t * 2.4)
            giro = t * (1.4 + .5 * n)
            some = max(0.0, (t - .65) * 2.9)
            if some < .9:
                engrenagem(lat, 32, 32, r, T2 if t < .45 else T3 if some < .4 else T4, n=8, giro=giro, dente=3 if some < .4 else 1.5, g=2 if some < .3 else 1, raios=0, cubo=False)
                for i in range(4):   # os raios ficam só na borda: o meio é do inimigo
                    raio_de(cob, 32, 32, giro + i * math.pi / 2, r * .7, r - 1, T3, 2)
                arco(lat, 32, 32, r * .7, 0, TAU, T4)
            for i in range(n):
                ang = -math.pi / 2 + i * TAU / 4
                x, y = 32 + math.cos(ang) * r, 32 + math.sin(ang) * r
                v = (5.5 + n * .6) * (1 - some)
                a.losango(x, y, v * .7, v, T2)
                a.losango(x, y, v * .3, v * .5, T1)
            # o fio que dá a volta na roldana
            varre = min(1.0, t * 2.5)
            arco(a, 32, 32, r - 3, -math.pi / 2, -math.pi / 2 + TAU * varre * (.45 + .18 * n), T2 if t < .5 else T4, 1 if n < 3 else 2)
            if n >= 3 and t < .6:
                for i in range(2 * n):
                    ang = i * TAU / (2 * n) + .3
                    raio_de(a, 32, 32, ang, r + 4 + 6 * t, min(31, r + 8 + 8 * t), T2 if t < .35 else T3)
            quadros.append(q.pinta())
        return fecha(quadros)

    for n in range(1, 5):
        efeito(f"tc_roldana{n}", roldana(n), 13, [pe("a", 23 + 4 * n, 23 + 4 * n, 64, 64)])

    # ================================================================ VIGIA DE CORDA
    def monta():
        """o mecanismo se arma: engrenagens que entram girando, três cordas que esticam até os pés do tripé"""
        quadros = []
        for k in range(10):
            t = k / 9
            q = Q(64, 64)
            cob, lat, amb, cou = q.tela(COBRE), q.tela(LATAO), q.tela(AMBAR), q.tela(COURO)
            abre = min(1, t * 2.2)
            some = max(0.0, (t - .6) * 2.5)
            if some < 1:
                engrenagem(lat, 32, 32, 6 + 20 * abre, T2 if some < .4 else T4, n=12, giro=1.9 * t, dente=3 * (1 - some), g=2 if some < .4 else 1, raios=0, cubo=False)
                engrenagem(cob, 32, 32, 4 + 10 * abre, T2 if some < .4 else T4, n=8, giro=-2.6 * t, dente=2.5 * (1 - some), g=2 if some < .4 else 1, raios=4)
                for i in range(3):
                    a = -math.pi / 2 + math.pi / 3 + i * TAU / 3
                    pts = [(32 + math.cos(a) * r + math.cos(a + math.pi / 2) * (3 * (1 - abre) * math.sin(r)), 32 + math.sin(a) * r + math.sin(a + math.pi / 2) * (3 * (1 - abre) * math.sin(r))) for r in np.linspace(3, 30 * abre + 1, 9)]
                    cou.linha(pts, T2 if some < .4 else T4, 2)
                    amb.estrela(*pts[-1], 6 * (1 - t), T2)
            quadros.append(q.pinta())
        return fecha(quadros)

    efeito("tc_monta", monta(), 14, [V.plano("a", 36, 64, pai="raiz")])

    def mostrador():
        """no chão sob a Vigia: mostrador de latão com a corda em volta (pisca em quatro quadros). À direita da folha ficam
        a lâmpada acesa e o ponteiro, que são ossos próprios: uma lâmpada apaga a cada tiro"""
        quadros = []
        for k in range(6):
            q = Q(96, 64)
            cou, cob, lat, amb = q.tela(COURO), q.tela(COBRE), q.tela(LATAO), q.tela(AMBAR)
            arco(lat, 32, 32, 30, 0, TAU, T3, 1)
            arco(cob, 32, 32, 22, 0, TAU, T4, 1)
            for i in range(24):   # a corda trançada entre os dois aros, com a luz correndo
                a = i * TAU / 24
                luz = (i - k * 4) % 24 < 3
                (amb if luz else cou).linha([(32 + math.cos(a) * 25, 32 + math.sin(a) * 24), (32 + math.cos(a + .14) * 28, 32 + math.sin(a + .14) * 28)], T2 if luz else T4, 2 if luz else 1)
            # lâmpada (16x16 em 64,0) e ponteiro (16x32 em 80,0)
            lat.losango(72, 8, 7, 7, T2)
            amb.losango(72, 8, 4, 4, T1 if k % 3 else T2)
            lat.poli([(88, 1), (91, 13), (89, 13), (89, 30), (87, 30), (87, 13), (85, 13)], T2)
            cob.disco(88, 29, 2.5, T2)
            quadros.append(q.pinta())
        return quadros

    def deitado(nome, x, z, w, d, uv, uvs, pai="raiz", pivo=(0, 0, 0), y=.5):
        return {"name": nome, "parent": pai, "pivot": list(pivo), "cubes": [{"origin": [x - w / 2, y, z - d / 2], "size": [w, 0, d], "uv": {"up": {"uv": [uv[0] + uvs[0], uv[1] + uvs[1]], "uv_size": [-uvs[0], -uvs[1]]}}}]}

    bones = [deitado("disco", 0, 0, 23, 23, (0, 0), (64, 64)), deitado("ponteiro", 0, -4.5, 4.5, 9.5, (80, 0), (16, 32), y=.8)]
    anim = {"raiz": {"scale": "math.min(1.0, query.life_time * 3.0)"}, "ponteiro": {"rotation": [0, "query.life_time * 120.0", 0]}}
    for i in range(6):
        a = i * TAU / 6
        bones.append(deitado(f"l{i}", math.sin(a) * 13, -math.cos(a) * 13, 5.5, 5.5, (64, 0), (16, 16), pivo=(math.sin(a) * 13, .9, -math.cos(a) * 13), y=.9))
        # `fendas:rola` = tiros já dados
        anim[f"l{i}"] = {"scale": f"query.property('fendas:rola') < {i + .5} ? 1.0 : 0.0"}
    efeito("tc_mostrador", mostrador(), 140, bones, anim, laco=8)

    def fagulha():
        """na boca do cano a cada virote: um dente de engrenagem gira e solta fagulhas de latão"""
        quadros = []
        for k in range(6):
            t = k / 5
            q = Q(32, 32)
            lat, amb = q.tela(LATAO), q.tela(AMBAR)
            if t < .7:
                engrenagem(lat, 16, 16, 4 + 5 * t, T2 if t < .4 else T4, n=6, giro=2 * t, dente=2.5, g=1, raios=0, cubo=False)
            for i in range(6):
                a = i * TAU / 6 + .4
                raio_de(amb, 16, 16, a, 5 + 9 * t, 8 + 8 * t if t < .6 else 6 + 10 * t, T2 if t < .5 else T4)
                lat.disco(16 + math.cos(a + .5) * (7 + 8 * t), 16 + math.sin(a + .5) * (7 + 8 * t) + 5 * t * t, 1.4 * (1 - t), T2)
            quadros.append(q.pinta())
        return fecha(quadros)

    efeito("tc_fagulha", fagulha(), 6, [pe("a", 11, 11, 32, 32), pe("b", 11, 11, 32, 32, giro=90)])

    def corda():
        """o risco do virote: um cabo esticado com contas de cobre, que treme e some"""
        quadros = []
        for k in range(5):
            t = k / 4
            q = Q(16, 32)
            cob, lat = q.tela(COBRE), q.tela(LATAO)
            if t < .8:
                lat.linha([(8 + math.sin(y / 32 * TAU) * 2 * (k % 2), y) for y in range(0, 33, 2)], T2 if t < .4 else T4, 1)
                for y in (4, 20):
                    cob.losango(8, (y + k * 5) % 32, 3 * (1 - t), 3 * (1 - t), T2)
            quadros.append(q.pinta())
        return fecha(quadros)

    bones, anim = segmentos(13, 4, 16, 32, 50)
    efeito("tc_corda", corda(), 7, bones, anim, longo=True)

    def dente():
        """o virote bate: roda dentada quebrada em quatro arcos que saltam, sem nada no meio"""
        quadros = []
        for k in range(6):
            t = k / 5
            q = Q(48, 48)
            lat, cob, amb = q.tela(LATAO), q.tela(COBRE), q.tela(AMBAR)
            r = 9 + 9 * t ** .6
            for i in range(4):
                a = i * math.pi / 2 + .5 + t
                arco(lat, 24, 24, r, a, a + 1.0 * (1 - t * .6), T2 if t < .5 else T4, 2 if t < .5 else 1)
                raio_de(lat, 24, 24, a + .25, r, r + 4 * (1 - t), T2, 2)
                raio_de(amb, 24, 24, a - .45, r + 1, r + 8 * (1 - t * .5), T2 if t < .5 else T3)
                x, y = 24 + math.cos(a + 1.1) * (r + 3), 24 + math.sin(a + 1.1) * (r + 3) + 7 * t * t
                cob.losango(x, y, 2.5 * (1 - t), 2.5 * (1 - t), T2)
            quadros.append(q.pinta())
        return fecha(quadros)

    efeito("tc_dente", dente(), 7, [pe("a", 21, 21, 48, 48)])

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

    # Besta num tripé, até 14 px (0,9 bloco). No arquivo a frente é -z e a DIREITA é -x. O tripé fica parado; a besta
    # gira no eixo (x=0, z=0) e inclina na altura Y, com o virote exatamente no eixo: o cano é a mira.
    ossos = [V.RAIZ]
    ALTO, Y = 7.6, 10.5
    ANG = 40
    L = ALTO / math.cos(math.radians(ANG))
    # uma perna para a frente e duas para trás
    for nome, giro in (("perna_f", 180), ("perna_d", 60), ("perna_e", -60)):
        ossos.append({"name": nome + "_g", "parent": "raiz", "pivot": [0, ALTO, 0], "rotation": [0, giro, 0]})
        ossos.append(osso(nome, nome + "_g", (0, ALTO, 0), [
            cx("noz", -.5, ALTO - L + .7, -.5, 1.0, L - .7, 1.0), cx("ferro_e", -.75, ALTO - L, -.75, 1.5, .8, 1.5),
            cx("latao", -.65, ALTO - L * .62, -.65, 1.3, .7, 1.3)], (-ANG, 0, 0)))
    ossos.append(osso("cubo", "raiz", (0, ALTO, 0), [cx("latao", -1.4, ALTO - .9, -1.4, 2.8, 1.4, 2.8), cx("ferro_e", -.7, ALTO + .4, -.7, 1.4, Y - ALTO - 2.0, 1.4)]))
    ossos.append(osso("cabeca", "raiz", (0, ALTO, 0), [cx("latao", -1.8, Y - 2.0, -1.0, 3.6, .7, 2.0)]))
    ossos.append(osso("mira", "cabeca", (0, Y, 0), [
        # coronha e canaleta
        cx("noz", -1.0, Y - 1.4, -11.6, 2.0, 1.0, 17.4), cx("noz_e", -.9, Y - 2.2, 3.0, 1.8, 1.0, 3.2), cx("ferro", -.35, Y - .5, -12.0, .7, .2, 14.6),
        cx("latao", -1.2, Y - 1.5, -12.0, 2.4, 1.2, .9), cx("latao", -1.15, Y - 1.45, 1.8, 2.3, 1.1, .7),
        # caixa de virotes baixa, no meio
        cx("noz_e", -1.3, Y + .5, -1.4, 2.6, 2.0, 3.6), cx("latao", -1.4, Y + 2.4, -1.5, 2.8, .5, 3.8), cx("latao", -1.45, Y - .4, -1.45, .45, 2.8, .6),
        cx("latao", 1.0, Y - .4, -1.45, .45, 2.8, .6),
        # estribo na boca
        cx("ferro_e", -1.6, Y - 1.3, -12.8, .6, 1.0, 1.2), cx("ferro_e", 1.0, Y - 1.3, -12.8, .6, 1.0, 1.2)]))
    # o arco: horizontal, largo e claro, na frente, voltando para as pontas
    for s, nome in ((-1, "arco_e"), (1, "arco_d")):
        X = (lambda a, w: a if s > 0 else -a - w)
        ossos.append(osso(nome, "mira", (s * 1.0, Y, -8.2), [
            cx("ferro", X(1.0, 3.8), Y - 1.5, -8.8, 3.8, 1.3, 1.6), cx("ferro", X(4.6, 3.0), Y - 1.45, -8.0, 3.0, 1.2, 1.5),
            cx("ferro_e", X(7.4, 2.6), Y - 1.4, -7.0, 2.6, 1.1, 1.4), cx("ferro_e", X(9.8, 1.8), Y - 1.35, -5.9, 1.8, 1.0, 1.3),
            cx("latao_c", X(11.2, 1.2), Y - 1.7, -5.8, 1.2, 1.7, 1.5)]))
    ossos.append(osso("corda", "mira", (0, Y, 0), [cx("corda", -11.6, Y - .9, -5.0, 23.2, .4, .4)]))
    ossos.append(osso("virote", "mira", (0, Y, 0), [cx("teixo", -.3, Y - .3, -11.6, .6, .6, 10.0), cx("latao_c", -.6, Y - .5, -14.0, 1.2, 1.0, 2.4)]))
    # a manivela grande, do lado direito (-x): roda de engrenagem de latão com punho
    zm, R = 1.6, 3.0
    roda = [cx("latao", -2.6, Y - .8, zm - .8, 1.2, 1.6, 1.6), cx("ferro", -2.3, Y - .35, zm - R, .7, .7, 2 * R), cx("ferro", -2.3, Y - R, zm - .35, .7, 2 * R, .7),
            cx("latao", -2.5, Y + R - .5, zm - 1.7, 1.0, 1.0, 3.4), cx("latao", -2.5, Y - R - .5, zm - 1.7, 1.0, 1.0, 3.4),
            cx("latao", -2.5, Y - 1.7, zm + R - .5, 1.0, 3.4, 1.0), cx("latao", -2.5, Y - 1.7, zm - R - .5, 1.0, 3.4, 1.0)]
    for dy in (-2.2, 1.2):
        for dz in (-2.2, 1.2):
            roda.append(cx("latao", -2.5, Y + dy, zm + dz, 1.0, 1.0, 1.0))
    roda += [cx("ferro", -4.0, Y + R - .6, zm - .3, 1.6, .6, .6), cx("couro", -5.6, Y + R - .9, zm - .6, 1.7, 1.2, 1.2)]
    ossos.append(osso("manivela", "mira", (-2.0, Y, zm), roda))
    # a faísca do disparo é osso da própria besta, na ponta do virote: não tem como descolar dela
    BICO = (0, Y, -14.0)
    ossos.append(osso("faisca", "mira", BICO, [cx("ambar", -.45, Y - .45, -16.8, .9, .9, 2.8), cx("latao_c", -2.0, Y - .2, -14.5, 4.0, .4, .5),
                                               cx("latao_c", -.2, Y - 2.0, -14.5, .4, 4.0, .5), cx("ambar", -1.0, Y - 1.0, -14.3, 2.0, 2.0, .3)]))
    peles = [pele(k) for k in range(4)]
    coice = "query.property('fendas:rola') / 30.0"
    EFEITOS["tc_vigia"] = dict(quadros=[p[0] for p in peles], mers=[p[1] for p in peles], laco=6, tam=(32, 32), dura=140, longo=True, material="entity_alphatest", bones=ossos, anim={
        "raiz": {"scale": "query.life_time < 0.25 ? 0.4 + query.life_time * 2.4 : 1.0"},
        "cabeca": {"rotation": [0, "query.property('fendas:longe') * 6.0 - 180.0", 0]},
        "mira": {"rotation": ["query.property('fendas:inclina')", 0, 0], "position": [0, 0, f"{coice} * 1.6"]},
        "corda": {"position": [0, 0, f"({coice}) > 0.5 ? -1.8 : 1.4"]},
        "virote": {"scale": f"({coice}) > 0.5 ? 0.0 : 1.0"},
        "manivela": {"rotation": ["query.life_time * 430.0", 0, 0]},
        "faisca": {"scale": f"({coice}) > 0.5 ? 1.0 : 0.0", "rotation": [0, 0, "query.life_time * 900.0"]}})
