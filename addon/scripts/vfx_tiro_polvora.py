"""Efeitos em entidade das técnicas de tiro, equipe polvora (classes/tiro_polvora.ts). Chamado pelo gen_vfx.py.
Todo nome começa com `tp_`. Latão, pólvora e faísca âmbar; nada de branco. Os efeitos do cano nascem na origem e vão para a
frente (-Z), com `fendas:inclina`. A marca dos Seis Nomes é uma partícula própria, mandada só para quem usa."""
import math
import sys

import numpy as np
from PIL import Image, ImageDraw

PREFIXO = "tp_"
EFEITOS: dict = {}

h = lambda s: [tuple(int(c[i:i + 2], 16) for i in (0, 2, 4)) for c in s.split()]
# do mais quente ao mais frio
FAISCA = h("ffe7a8 ffc34e ee8f2a b0561e 6b3218 3a1f16")
ACO = h("eef2f0 c4cfd2 93a3a9 66767d 46525a 2e363d")
LATAO = h("ffdf94 dfa84a b07f30 7a5524 4a3218 2a1c10")
FIAPO = h("b9b0a0 9c9284 80776c 665f57 4f4944 3a3632")   # pólvora queimada: fiapo fino, escuro
TERRA = h("d9b98a b08c5e 8a6a44 665032 463724 2c2318")

N = 8  # quadros desenhados (mais o vazio do fim)


def quadros(W, H, desenha, n=N):
    """`desenha(d, t, rng)` pinta um quadro (t de 0 a 1) com ImageDraw em cores cheias; o último quadro é vazio"""
    q = []
    for k in range(n):
        im = Image.new("RGBA", (W, H))
        desenha(ImageDraw.Draw(im), k / (n - 1), np.random.default_rng(100 + k))
        q.append(im)
    return q + [Image.new("RGBA", (W, H))]


def cor(pal, i):
    return (*pal[max(0, min(len(pal) - 1, int(i)))], 255)


def lanceta(d, x0, y0, ang, de, ate, larg, pal, tom):
    """faísca: um fuso de `de` a `ate` px a partir de (x0, y0), no ângulo `ang` (0 = para o alto da textura = para a frente)"""
    dx, dy = math.sin(ang), -math.cos(ang)
    nx, ny = -dy, dx
    m = de + (ate - de) * .65
    p = lambda r, l: (x0 + dx * r + nx * l, y0 + dy * r + ny * l)
    d.polygon([p(de, 0), p(m, larg / 2), p(ate, 0), p(m, -larg / 2)], fill=cor(pal, tom + 1))
    d.line([p(de + (ate - de) * .35, 0), p(max(de, ate - 1), 0)], fill=cor(pal, tom))


# ------------------------------------------------------------------ boca do cano
def boca(W, H, raios, abre, seed, forca):
    base = np.random.default_rng(seed)
    angs = [(base.uniform(-abre, abre), base.uniform(.55, 1.0), base.uniform(1.6, 3.2)) for _ in range(raios)]

    def f(d, t, rng):
        x0, y0 = W / 2, H - 3
        sai = 1 - (1 - t) ** 2.2
        for a, c, l in angs:
            ate = (H - 6) * c * (.45 + .55 * sai)
            de = (H - 6) * c * max(0, sai - .5 * (1 - t))
            if t < .85 and ate - de > 2:
                lanceta(d, x0, y0, a * (1 + .5 * t), de, ate, l * forca * (1 - .6 * t), FAISCA, t * 3.2)
        if t < .3:                                   # miolo: uma cunha curta junto do cano, que some depressa
            v = 1 - t / .3
            d.polygon([(x0, y0 - H * .34 * v - 3), (x0 + W * .09 * v + 1, y0 - 3), (x0, y0 + 1), (x0 - W * .09 * v - 1, y0 - 3)], fill=cor(FAISCA, 1))
            d.polygon([(x0, y0 - H * .2 * v - 2), (x0 + W * .04 * v, y0 - 2), (x0 - W * .04 * v, y0 - 2)], fill=cor(FAISCA, 0))
        if .25 < t:                                  # dois fiapos de pólvora saindo de lado
            for s in (-1, 1):
                pts = [(x0 + s * (2 + u * W * .34 * t + math.sin(u * 7 + t * 5) * 1.6), y0 - u * H * .55 * (.5 + t)) for u in np.linspace(.15, 1, 9)]
                for i in range(len(pts) - 1):
                    if rng.random() > t * .75:
                        d.line([pts[i], pts[i + 1]], fill=cor(FIAPO, 1 + t * 3 + (i % 2)))
    return quadros(W, H, f)


# ------------------------------------------------------------------ estocada
def estocada(W=16, H=64):
    def f(d, t, rng):
        frente = H - 2 - (H - 6) * min(1, t * 2.6 + .25)
        cauda = H - 2 - (H - 6) * max(0, t * 1.5 - .45)
        if cauda - frente < 3:
            return
        m = frente + (cauda - frente) * .2
        larg = 5.5 * (1 - t * .7)
        d.polygon([(W / 2, frente), (W / 2 + larg, m), (W / 2, cauda), (W / 2 - larg, m)], fill=cor(ACO, 1 + t * 3))
        d.line([(W / 2, frente + 1), (W / 2, frente + (cauda - frente) * .7)], fill=cor(ACO, t * 2.4))
        for s in (-1, 1):                            # fio âmbar dos lados
            d.line([(W / 2 + s * (larg + 1), m + 3), (W / 2 + s * 1.5, cauda - 4)], fill=cor(FAISCA, 1 + t * 3))
        for _ in range(int(7 * (1 - t))):
            x, y = rng.integers(1, W - 2), rng.integers(int(frente), max(int(frente) + 1, int(m) + 8))
            d.line([(x, y), (x, y + 2)], fill=cor(FAISCA, rng.integers(0, 3)))
    return quadros(W, H, f)


# ------------------------------------------------------------------ anel de pólvora no chão
def anel_chao(T=128):
    base = np.random.default_rng(7)
    graos = [(base.uniform(0, 2 * math.pi), base.uniform(.55, 1.08), base.integers(0, 3)) for _ in range(70)]
    raios = [(base.uniform(0, 2 * math.pi), base.uniform(.6, 1)) for _ in range(16)]

    def f(d, t, rng):
        c = T / 2
        r = (T / 2 - 4) * (.14 + .86 * (1 - (1 - t) ** 2.5))
        for i in range(14):                          # anel quebrado em arcos, de faísca e latão
            a0 = i * 360 / 14 + 7 * t * 10
            vao = 6 + 18 * t + (i % 3) * 2
            if t < .92 and 360 / 14 - vao - 4 > 9:
                d.arc([c - r, c - r, c + r, c + r], a0, a0 + 360 / 14 - vao, fill=cor(FAISCA, 1 + t * 3.2), width=max(1, int(5 * (1 - t))))
                r2 = r * .9
                d.arc([c - r2, c - r2, c + r2, c + r2], a0 + 9, a0 + 360 / 14 - vao - 4, fill=cor(LATAO, 1 + t * 3), width=1)
            elif t < .92:
                d.arc([c - r, c - r, c + r, c + r], a0, a0 + max(2, 360 / 14 - vao), fill=cor(FAISCA, 1 + t * 3.2), width=1)
        for a, l in raios:
            if t < .7:
                de, ate = r * (.25 + .6 * t), r * l
                if ate > de:
                    d.line([(c + math.cos(a) * de, c + math.sin(a) * de), (c + math.cos(a) * ate, c + math.sin(a) * ate)], fill=cor(FAISCA, t * 4 + 1))
        for a, l, k in graos:
            if rng.random() > t * .8:
                q = (T / 2 - 5) * l * (.2 + .8 * (1 - (1 - t) ** 2))
                x, y = c + math.cos(a) * q, c + math.sin(a) * q
                d.rectangle([x, y, x + int(k > 1), y + int(k > 1)], fill=cor(TERRA, k + t * 2))
    return quadros(T, T, f, 10)


def brasa(folhas):
    """um ponto âmbar que fica rente ao cano enquanto o resto do clarão se afasta: nada nasce solto da arma"""
    for k, q in enumerate(folhas):
        d = ImageDraw.Draw(q)
        x, y = q.width // 2, q.height - 1
        d.rectangle([x - 1, y - (1 if k > len(folhas) - 3 else 2), x, y], fill=cor(FAISCA, 1 + k * .35))


# ------------------------------------------------------------------ a coluna de poeira de quem sobe
def subida(W=64, H=80):
    """quatro línguas irregulares de pólvora e terra que sobem do chão, abrem para os lados e se desfazem"""
    base = np.random.default_rng(11)
    linguas = [(dx + base.uniform(-2, 2), abre, base.uniform(.62, 1.0), base.uniform(0, 6), base.uniform(5, 8))
               for dx, abre in ((-7, -20), (-2, -7), (3, 9), (8, 21))]
    graos = [(base.integers(0, 4), base.uniform(.3, 1.15), base.uniform(-5, 5)) for _ in range(36)]

    def f(d, t, rng):
        sobe = 1 - (1 - t) ** 2.2
        def em(k, u):
            x0, abre, alto, fase, _ = linguas[k]
            return (W / 2 + x0 + abre * u * u * (.4 + .8 * sobe) + math.sin(u * 9 + fase + t * 4) * 2.2 * u,
                    H - 2 - (H - 6) * alto * u * (.25 + .75 * sobe))
        for k, (_, _, _, _, grossa) in enumerate(linguas):
            us = np.linspace(max(0, t * 1.15 - .45), 1, 9)          # o pé da língua se solta do chão
            esq, dir_ = [], []
            for u in us:
                x, y = em(k, u)
                l = grossa * math.sin(math.pi * min(1, u * .8 + .12)) * (1 - .75 * t) * (.75 + .5 * rng.random())
                esq.append((x - l, y))
                dir_.append((x + l, y))
            if t < .85:
                d.polygon(esq + dir_[::-1], fill=cor(TERRA, 1 + t * 3 + k % 2))
                miolo = [em(k, u) for u in us[:6]]
                d.line(miolo, fill=cor(FAISCA, 2 + t * 3), width=2)
        for k, u, lado in graos:                                     # faíscas e torrões adiante das línguas
            if rng.random() > t * .7:
                x, y = em(int(k), min(1.15, u * (.5 + sobe * .7)))
                x += lado * sobe
                if lado > 0:
                    d.line([(x, y), (x, y + 3)], fill=cor(FAISCA, 1 + t * 3))
                else:
                    d.rectangle([x, y, x + 1, y + 1], fill=cor(TERRA, t * 3))
    return quadros(W, H, f, 8)


# ------------------------------------------------------------------ Palavra Final: o selo que se parte
def selo(T=40):
    def f(d, t, rng):
        c = T / 2
        if t < .4:                                   # o anel fecha sobre o peito
            r = T * (.48 - .2 * t / .4)
            for i in range(4):
                d.arc([c - r, c - r, c + r, c + r], i * 90 + 14 + t * 90, i * 90 + 76 + t * 90, fill=cor(LATAO, 0), width=2)
            for s in (-1, 1):
                d.line([(c + s * r, c), (c + s * r * .45, c)], fill=cor(FAISCA, 0), width=1)
                d.line([(c, c + s * r), (c, c + s * r * .45)], fill=cor(FAISCA, 0), width=1)
            if t > .2:
                d.line([(c + 9, c - 10), (c - 1, c), (c + 3, c + 2), (c - 9, c + 11)], fill=cor(FAISCA, 0), width=2)
        else:                                        # parte em quatro cacos que se afastam
            u = (t - .4) / .6
            r = T * .28
            for i in range(4):
                a = math.radians(i * 90 + 45)
                ox, oy = math.cos(a) * u * T * .2, math.sin(a) * u * T * .2 + u * u * 4
                if u < .95:
                    d.arc([c - r + ox, c - r + oy, c + r + ox, c + r + oy], i * 90 + 14 + u * 40, i * 90 + 76 - u * 30, fill=cor(LATAO, u * 3.4), width=2)
                x, y = c + math.cos(a + .5) * (r + u * 9), c + math.sin(a + .5) * (r + u * 9) + u * u * 5
                d.line([(x, y), (x + math.cos(a) * 3 * (1 - u), y + math.sin(a) * 3 * (1 - u))], fill=cor(FAISCA, u * 4))
    return quadros(T, T, f, 10)


# ------------------------------------------------------------------ Seis Nomes: a engrenagem no cano e o furo no alvo
def engrenagem(T=20):
    def f(d, t, rng):
        c = T / 2 - .5
        r = 4 + 4 * min(1, t * 2.5)
        if t < .9:
            d.ellipse([c - r, c - r, c + r, c + r], outline=cor(LATAO, t * 4), width=1)
            for i in range(6):                       # a engrenagem anda um sexto de volta: um dente por bala
                a = math.radians(i * 60 + 55 * min(1, t * 1.8))
                d.line([(c + math.cos(a) * r, c + math.sin(a) * r), (c + math.cos(a) * (r + 2), c + math.sin(a) * (r + 2))], fill=cor(LATAO, t * 3.5), width=2)
        if t < .35:
            v = 4 * (1 - t / .35) + 1
            d.line([(c - v, c), (c + v, c)], fill=cor(FAISCA, 1))
            d.line([(c, c - v), (c, c + v)], fill=cor(FAISCA, 1))
            d.point((c, c), fill=cor(FAISCA, 0))
    return quadros(T, T, f, 7)


def furo(T=24):
    def f(d, t, rng):
        c = T / 2
        for i in range(6):
            a = math.radians(i * 60 + 17)
            de, ate = 1 + t * 9, (4 + 7 * min(1, t * 2)) * (1 if i % 2 == 0 else .6)
            if ate > de and t < .9:
                lanceta(d, c, c, a, de, ate, 2 * (1 - t) + .4, FAISCA, t * 3)
        if t < .3:
            d.line([(c - 1, c), (c + 1, c)], fill=cor(FAISCA, 0))
    return quadros(T, T, f, 7)


def marca_png():
    """seis células de 16x16: um aro pequeno de latão com 1 a 6 pontos em volta (quantas balas faltam nele)"""
    S = Image.new("RGBA", (96, 16))
    d = ImageDraw.Draw(S)
    for n in range(1, 7):
        x = (n - 1) * 16 + 8
        d.polygon([(x, 4), (x + 4, 8), (x, 12), (x - 4, 8)], outline=cor(LATAO, 0))
        d.point((x, 8), fill=cor(FAISCA, 1))
        for i in range(n):
            a = math.radians(-90 + i * 60)
            px, py = round(x + math.cos(a) * 6 - 1), round(8 + math.sin(a) * 6 - 1)
            d.rectangle([px, py, px + 1, py + 1], fill=cor(FAISCA, 0))
    return S


def particula(V):
    (V.RP / "textures/particle").mkdir(parents=True, exist_ok=True)
    marca_png().save(V.RP / "textures/particle/fendas_tp_marca.png")
    V.grava(V.RP / "particles/tp_marca.particle.json", {"format_version": "1.10.0", "particle_effect": {
        "description": {"identifier": "fendas:tp_marca", "basic_render_parameters": {"material": "particles_alpha", "texture": "textures/particle/fendas_tp_marca"}},
        "components": {
            "minecraft:emitter_rate_instant": {"num_particles": 1}, "minecraft:emitter_lifetime_once": {"active_time": 0.05},
            "minecraft:emitter_shape_point": {}, "minecraft:particle_lifetime_expression": {"max_lifetime": 0.11},
            "minecraft:particle_appearance_billboard": {"size": [0.17, 0.17], "facing_camera_mode": "lookat_xyz",
                "uv": {"texture_width": 96, "texture_height": 16, "uv": ["(math.clamp(variable.n, 1.0, 6.0) - 1.0) * 16.0", 0], "uv_size": [16, 16]}}}}})


def registra(V):
    def frente(nome, q, larg, comp, dura, planos=3):
        """deitado no rumo, a base na origem e o alto da textura para a frente"""
        W, H = q[0].size
        EFEITOS[nome] = dict(quadros=q, tam=(W, H), dura=dura, longo=True, bones=[
            V.RAIZ, {"name": "mira", "parent": "raiz", "pivot": [0, 0, 0]}, {"name": "deita", "parent": "mira", "pivot": [0, 0, 0], "rotation": [90, 0, 0]}]
            + [V.pe(f"p{i}", larg, comp, W, H, i * 180 / planos, pai="deita") for i in range(planos)],
            anim={"mira": {"rotation": ["query.property('fendas:inclina')", 0, 0]}})

    def em_pe(nome, q, lado, dura, gira=(0, 90)):
        W, H = q[0].size
        EFEITOS[nome] = dict(quadros=q, tam=(W, H), dura=dura, bones=[V.RAIZ] + [V.pe(f"p{i}", lado, lado, W, H, g, (0, -lado / 2, 0)) for i, g in enumerate(gira)], anim={"raiz": {"scale": 1.0}})

    frente("tp_boca", boca(24, 40, 7, .42, 3, 1.0), 8, 14, 8)
    frente("tp_estouro", boca(40, 56, 13, .62, 5, 1.5), 16, 24, 11)
    frente("tp_estocada", estocada(), 7, 34, 8, 2)
    em_pe("tp_selo", selo(), 17, 13)
    em_pe("tp_furo", furo(), 12, 7)
    # a engrenagem fica de face para quem atira: pequena, na boca do cano, fora da mira
    q = engrenagem()
    EFEITOS["tp_engrenagem"] = dict(quadros=q, tam=(20, 20), dura=7, longo=True, bones=[
        V.RAIZ, {"name": "mira", "parent": "raiz", "pivot": [0, 0, 0]}, V.pe("p0", 6, 6, 20, 20, 0, (0, -3, 0), pai="mira")],
        anim={"mira": {"rotation": ["query.property('fendas:inclina')", 0, 0]}})
    EFEITOS["tp_chao"] = dict(quadros=anel_chao(), tam=(128, 128), dura=15, bones=[V.RAIZ, V.plano("a", 120, 128, pai="raiz")], anim={"raiz": {"scale": 1.0}})
    for n in ("tp_boca", "tp_estouro", "tp_estocada"):
        brasa(EFEITOS[n]["quadros"])
    EFEITOS["tp_subida"] = dict(quadros=subida(), tam=(64, 80), dura=8, bones=[V.RAIZ] + [V.pe(f"p{i}", 34, 42, 64, 80, i * 90 + 20) for i in range(2)], anim={"raiz": {"scale": 1.0}})
    # a marca é partícula (só quem usa vê): gravada uma vez, na montagem de verdade, não na folha de revisão
    if V.__name__ == "__main__" and len(sys.argv) == 1:
        particula(V)
