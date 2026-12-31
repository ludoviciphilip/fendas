#!/usr/bin/python3
"""Efeitos em entidade (0.13.21): malhas grandes com textura desenhada quadro a quadro, no estilo dos cortes de anime.
Cada efeito = modelo + N quadros PNG + entidade que troca de quadro pelo tempo de vida e some sozinha (src/core/vfx.ts).
Pixels duros e emissivos (entity_emissive_alpha); o último quadro é vazio. Chamado no build.sh."""
import json, math, os
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw

ADDON = Path(os.environ["FENDAS_ADDON_ROOT"]) if os.environ.get("FENDAS_ADDON_ROOT") else Path(__file__).resolve().parent.parent
BP, RP = ADDON / "BP", ADDON / "RP"
TEX = RP / "textures/entity/vfx"
FPS = 24
h = lambda s: [tuple(int(c[i:i + 2], 16) for i in (0, 2, 4)) for c in s.split()]
# do mais quente (frente do corte) ao mais frio (fiapos)
VENTO = h("ffffff e4fff6 a8f7dc 5fdcc0 2fa3a0 1d6478")
CEU = h("ffffff fff3c4 cfeaff 86c4ff 4a7fe0 2c3f96")      # luz com um fio de ouro
RUNA = h("f2ffff a6f6fb 35cfe6 1f8fae 1a5673 15303f")
OURO = h("ffffff fff6cf ffdf7a ffb52e e07a18 8f3f12")
SANGUE = h("fff4ea ffb79c f2503f b3202a 6e1220 330a14")
TERRA = h("fff3d8 f2cf96 c9935a 8f6138 5a3d28 33241b")
TREVAS = h("f7e9ff d3a2ff 9450e8 5a24a8 34125f 170a2b")
MAR = h("ffffff dcfbff 8fe3f2 3aa9d6 1f6aa8 14395f")
LUAR = h("ffffff eef4ff c8d8f5 90a8dc 5a6cae 2f3a6e")
RAIO = h("ffffff fdfbd0 ffe66b 7fd0ff 3f7fe0 27358f")
VENENO = h("faffe0 d6f58a 8fd63f 4b9a35 28602f 143323")
BRASA = h("ffffff fff0b0 ffc04a f2702a a8301c 3a1a1c")
NOITE = h("ffffff dff3ff 9ccfff 4f7cf0 2f3cb4 1a1d5a")   # luar sobre azul fundo
GELO = h("ffffff e9fbff b9ecf8 6fc6e0 2f87aa 174a66")
ESPELHO = h("ffffff f6ecff d9c4ff a996ee 6d55c8 2e2168")
CREPUSCULO = h("fff6cf ffd277 f58a35 b8473f 6b2f86 2b1a4d")
ESPECTRO = h("f2fffb b9fff0 5ff0dc 24b3ad 1a6d76 123c48")
COROA = h("ffffff fff2c0 ffc65a e07a1c 6b2a12 120a0c")
FLOR = h("ffffff ffe9f1 ffc2d8 f489b4 b8487c 5c2145")
ACO = h("f4f7f8 cfd8dc a3b0b6 76858c 536068 3b454c")


def pinta(calor, pal):
    """calor 0..1 por pixel (0 = vazio) -> RGBA de pixels duros"""
    n = len(pal)
    i = np.clip(((1 - calor) * n).astype(int), 0, n - 1)
    out = np.zeros(calor.shape + (4,), np.uint8)
    out[..., :3] = np.array(pal, np.uint8)[i]
    out[..., 3] = np.where(calor > 0, 255, 0)
    out[calor <= 0] = 0
    return Image.fromarray(out)


def suave(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def fios(rng, n):
    """por fio: atraso, comprimento e força; fios vizinhos parecidos formam mechas"""
    r = np.convolve(rng.random(n + 4), np.ones(3) / 3, "same")[2:-2]
    return rng.random(n) * .22, .45 + r * .75, .45 + .55 * rng.random(n)


def lua(N=11, T=112, arco=215, seed=3, pal=VENTO, grosso=.56):
    """corte em lua: a frente varre o arco e o rastro se rasga em fiapos; a borda de fora é a mais quente"""
    rng = np.random.default_rng(seed)
    y, x = np.mgrid[0:T, 0:T] + .5
    dx, dy = x - T / 2, T / 2 - y
    raio = np.hypot(dx, dy) / (T / 2)
    # 0 no começo do corte (direita), 1 no fim (esquerda), com a frente do jogador em cima
    ang = ((np.degrees(np.arctan2(dy, dx)) + (arco - 180) / 2) % 360) / arco
    F = 34
    faixa = np.clip((raio * F).astype(int), 0, F - 1)
    atraso, comp, forca = fios(rng, F)
    ruido = rng.random((F, 48))
    quadros = []
    for k in range(N - 1):
        t = k / (N - 2)
        frente = suave(0, .42, t + .1) * 1.25
        solta = suave(.3, 1, t)
        a = ang + atraso[faixa] * .35
        atras = (frente - a) / (comp[faixa] * (1.15 - .3 * solta))       # 0 na frente, 1 na ponta do rastro
        larg = .5 + .5 * np.sin(np.clip(ang, 0, 1) * np.pi) ** .6         # afina nas pontas
        dentro = 1 - grosso * larg * (1 - .35 * solta)
        vivo = (ang <= 1) & (atras >= 0) & (atras <= 1) & (raio <= .985) & (raio >= dentro)
        fundo = np.clip((raio - dentro) / np.maximum(.985 - dentro, .01), 0, 1)          # 0 dentro, 1 na borda
        calor = (1 - atras) * .55 + fundo ** 1.5 * .6 - .55 * solta * (1 - fundo * .5)
        n = ruido[faixa, np.clip((ang * 47).astype(int), 0, 47)]
        some = n * forca[faixa] < (atras * .45 + solta * .72 - fundo * .3)  # rasga primeiro por dentro e atrás
        calor = np.where(vivo & ~some, np.clip(calor, .03, 1), 0)
        quadros.append(pinta(calor, pal))
    return quadros + [Image.new("RGBA", (T, T))]


def faixa(N=12, W=128, H=20, seed=5, voltas=1, pal=VENTO):
    """cinta que envolve um cilindro (emenda nas pontas): riscos de vento correndo, para o funil e a broca"""
    rng = np.random.default_rng(seed)
    y, x = np.mgrid[0:H, 0:W]
    fase, comp, forca = rng.random(H), .25 + .5 * rng.random(H), rng.random(H)
    fase2 = rng.random(H)
    quadros = []
    for k in range(N - 1):
        t = k / (N - 2)
        vida = suave(0, .18, t + .06) * (1 - suave(.62, 1, t))
        calor = np.zeros((H, W))
        for f, c, m in ((fase, comp, 1), (fase2, comp * .5, .8)):
            u = (x / W * voltas + f[y] + y * .035 - t * 1.7 * m) % 1      # inclinados: sobem enrolando
            p = 1 - u / np.maximum(c[y] * vida, .001)
            calor = np.maximum(calor, np.where((p > 0) & (forca[y] > .22 + .6 * (1 - vida)), .15 + .85 * p, 0))
        quadros.append(pinta(np.clip(calor, 0, 1), pal))
    return quadros + [Image.new("RGBA", (W, H))]


def onda(N=11, T=128, seed=9, pal=VENTO):
    """anel que abre no chão e se quebra em labaredas"""
    rng = np.random.default_rng(seed)
    y, x = np.mgrid[0:T, 0:T] + .5
    dx, dy = x - T / 2, y - T / 2
    raio, ang = np.hypot(dx, dy) / (T / 2), (np.arctan2(dy, dx) / (2 * np.pi)) % 1
    A = 90
    setor = (((ang + raio * .22) % 1) * A).astype(int) % A                # labaredas curvadas pelo giro
    alto = np.convolve(np.tile(rng.random(A), 3), np.ones(3) / 3, "same")[A:2 * A]
    corta = rng.random((A, 24))
    quadros = []
    for k in range(N - 1):
        t = k / (N - 2)
        borda = .12 + .86 * (1 - (1 - t) ** 2.4)
        solta = suave(.35, 1, t)
        cauda = (.16 + .5 * alto[setor]) * (1 - .3 * t)
        p = (borda - raio) / cauda
        vivo = (p >= 0) & (p <= 1)
        some = corta[setor, np.clip((raio * 23).astype(int), 0, 23)] < p * .55 + solta * .8
        quadros.append(pinta(np.where(vivo & ~some, np.clip(1.05 - p * .9 - solta * .5, .03, 1), 0), pal))
    return quadros + [Image.new("RGBA", (T, T))]


def coluna(N=12, W=96, H=64, seed=4, pal=CEU):
    """cinta do pilar de luz: fios verticais que sobem e se soltam por baixo"""
    rng = np.random.default_rng(seed)
    y, x = np.mgrid[0:H, 0:W]
    alt = 1 - (y + .5) / H                                              # 0 no chão, 1 no alto
    topo, forca, atraso = .45 + .55 * rng.random(W), rng.random(W), rng.random(W) * .2
    corta = rng.random((16, W))
    quadros = []
    for k in range(N - 1):
        t = k / (N - 2)
        sobe = topo[x] * suave(0, .28, t + .08 - atraso[x] * .3)
        solta = suave(.4, 1, t)
        vivo = (alt <= sobe) & (forca[x] > .2 + .55 * solta) & (alt >= solta * topo[x] * .85)
        some = corta[np.clip((alt * 15).astype(int), 0, 15), x] < alt * .45 + solta * .4
        quadros.append(pinta(np.where(vivo & ~some, np.clip(.5 + forca[x] ** 2 * .5 - alt * .45 - solta * .3, .03, 1), 0), pal))
    return quadros + [Image.new("RGBA", (W, H))]


def cometa(N=9, W=32, H=96, seed=6, pal=CEU):
    """estrela cadente: cabeça em cruz e cauda em fios; no fim só sobra a cauda se desfazendo"""
    rng = np.random.default_rng(seed)
    y, x = np.mgrid[0:H, 0:W] + .5
    dx, alt = np.abs(x - W / 2), H - 12 - y                              # 0 na cabeça, cresce para cima
    forca, cauda = rng.random(W), .5 + .5 * rng.random(W)
    corta = rng.random((24, W))
    xi = (x - .5).astype(int)
    quadros = []
    for k in range(N - 1):
        t = k / (N - 2)
        fim = suave(.55, 1, t)
        larg = 7 * (1 - np.clip(alt / 84, 0, 1)) ** .7
        p = np.clip(alt / (84 * cauda[xi]), 0, 1)
        rabo = (alt >= 0) & (dx <= larg) & (p < 1) & (corta[np.clip((alt / 4).astype(int), 0, 23), xi] >= p * .6 + fim * .75)
        calor = np.where(rabo, np.clip(1 - p * .7 - dx / 14 - fim * .4, .03, 1), 0)
        r = 11 * (1 - fim)
        ay = np.abs(alt)
        cruz = (dx * ay < 5) & (dx < r) & (ay < r)
        quadros.append(pinta(np.where(cruz, np.maximum(calor, 1 - (dx + ay) / 26), calor), pal))
    return quadros + [Image.new("RGBA", (W, H))]


def fenda(N=13, T=48, seed=12, pal=RUNA):
    """rachadura no chão: abre de trás para a frente, acesa por dentro, e apaga pelas bordas"""
    rng = np.random.default_rng(seed)
    traco = []
    def risca(x, y, a, n, g):
        for i in range(n):
            traco.append((x, y, g * (1 - i / n * .6), 1 - y / T))
            a += rng.normal(0, .3); x += np.sin(a); y -= np.cos(a)
            if g > 1.6 and rng.random() < .13: risca(x, y, a + rng.choice([-1, 1]) * rng.uniform(.6, 1.1), int(rng.integers(6, 14)), g * .55)
            a = a * .82 - ((x - T / 2) * .035 if g > 1.6 else 0)       # volta ao eixo: os trechos se emendam
    risca(T / 2, T - 1, 0, T - 2, 3.0)
    yy, xx = np.mgrid[0:T, 0:T] + .5
    quadros = []
    for k in range(N - 1):
        t = k / (N - 2)
        abre, apaga = suave(0, .2, t + .05) * 1.1, suave(.5, 1, t)
        c = np.zeros((T, T))
        for x, y, g, s in traco:
            if s > abre: continue
            r = g * (1 - .75 * apaga)
            c = np.maximum(c, np.where(np.hypot(xx - x, yy - y) < r, 1 - np.hypot(xx - x, yy - y) / r * .8 - apaga * .45, 0))
        quadros.append(pinta(np.where(c > .02, np.clip(c, .03, 1), 0), pal))
    return quadros + [Image.new("RGBA", (T, T))]


def pico(N=11, W=24, H=56, seed=21, pal=RUNA, pedra="6d7479 565d63 434a50 32383e 23282d"):
    """lasca de pedra escura com veios de runa; no fim racha e some em pedaços"""
    rng = np.random.default_rng(seed)
    PEDRA = np.array(h(pedra), np.uint8)
    y, x = np.mgrid[0:H, 0:W]
    alt = 1 - y / H
    meio = W / 2 + np.sin(alt * 5) * 1.6
    larg = (W / 2 - 1) * (1 - alt) ** .75 + .6
    dentro = np.abs(x + .5 - meio) <= larg
    lado = (x + .5 - meio) / np.maximum(larg, 1)
    tom = np.clip((1.6 + lado * 1.6 + rng.normal(0, .45, (H, W))).astype(int), 0, 4)
    veio = np.abs(x + .5 - meio - np.sin(alt * 21) * larg * .45) < .9
    bloco = np.kron(rng.random((H // 4, W // 4)), np.ones((4, 4)))
    quadros = []
    for k in range(N - 1):
        t = k / (N - 2)
        some = bloco < suave(.55, 1, t) * 1.05
        im = np.zeros((H, W, 4), np.uint8)
        im[..., :3] = PEDRA[tom]
        im[veio, :3] = pal[0 if t < .3 else 1 if t < .55 else 2]
        im[..., 3] = np.where(dentro & ~some, 255, 0)
        im[im[..., 3] == 0] = 0
        quadros.append(Image.fromarray(im))
    return quadros + [Image.new("RGBA", (W, H))]


def sol(N=12, T=96, seed=15, raios=16, nasce=True):
    """disco com raios em degraus. nasce=True: cresce até brilhar; False: estoura para fora e se rasga"""
    rng = np.random.default_rng(seed)
    y, x = np.mgrid[0:T, 0:T] + .5
    dx, dy = x - T / 2, y - T / 2
    raio, ang = np.hypot(dx, dy) / (T / 2), (np.arctan2(dy, dx) / (2 * np.pi)) % 1
    s = ang * raios
    i = s.astype(int) % raios
    abre = np.abs(s % 1 - .5) * 2                                        # 0 no meio do raio
    comp = np.where(np.arange(raios) % 2, .66, .98) * (.9 + .1 * rng.random(raios))
    corta = rng.random((raios * 6, 20))
    fatia = (ang * raios * 6).astype(int) % (raios * 6)
    quadros = []
    for k in range(N - 1):
        t = k / (N - 2)
        if nasce:
            g, miolo, solta = suave(0, .75, t + .05), .1 + .24 * suave(0, .8, t), suave(.88, 1, t) * .6
        else:
            g, miolo, solta = suave(-.1, .3, t), .3 * (1 - suave(.1, .5, t)), suave(.35, 1, t)
        disco = raio < miolo
        alcance = comp[i] * g
        ponta = (raio - miolo) / np.maximum(alcance - miolo, .02)
        raia = (ponta >= .06) & (ponta <= 1) & (abre < .74 * (1 - ponta) + .1) & (raio > (0 if nasce else solta * .8))
        some = corta[fatia, np.clip((raio * 19).astype(int), 0, 19)] < solta * .85
        c = np.where(disco, np.clip(1.08 - (raio / np.maximum(miolo, .01)) ** 2 * .5, 0, 1), np.where(raia & ~some, np.clip(.95 - ponta * .6 - solta * .4, .03, 1), 0))
        quadros.append(pinta(c, OURO))
    return quadros + [Image.new("RGBA", (T, T))]


def cutelo(N=12, W=48, H=112, seed=31):
    """lâmina espectral da sentença: cai de ponta, crava e se desmancha de cima para baixo"""
    rng = np.random.default_rng(seed)
    y, x = np.mgrid[0:H, 0:W] + .5
    d, alt = np.abs(x - W / 2), H - y                                     # 0 na ponta
    larg = np.where(alt < 22, alt / 22 * 11, 11.0)
    lam = (alt < 78) & (d < larg)
    guarda = (alt >= 78) & (alt < 84) & (d < 22 - (alt - 78) * .8)
    cabo = (alt >= 84) & (alt < 104) & (d < 2.6)
    pomo = (alt >= 104) & (d < 5)
    corta = np.kron(rng.random((H // 2, W // 2)), np.ones((2, 2)))
    quadros = []
    for k in range(N - 1):
        t = k / (N - 2)
        some = suave(.4, 1, t)
        c = np.where(lam, np.where(d > larg - 2.2, 1.0, np.where(d < 1.6, .1, .62 - .25 * (alt / 78) + .12 * corta)), 0)
        c = np.where(guarda | pomo, .42, np.where(cabo, .2, c))
        c = np.where(corta < some * (.5 + alt / H * .9), 0, np.where(c > 0, np.clip(c - some * .25, .03, 1), 0))
        quadros.append(pinta(c, SANGUE))
    return quadros + [Image.new("RGBA", (W, H))]


def cheia(N=16, T=96, seed=51):
    """lua cheia: surge, mostra as crateras e se desfaz em pó de cima para baixo"""
    rng = np.random.default_rng(seed)
    y, x = np.mgrid[0:T, 0:T] + .5
    dx, dy = (x - T / 2) / (T / 2), (y - T / 2) / (T / 2)
    raio = np.hypot(dx, dy)
    cr = np.zeros((T, T))
    for cx, cy, r in ((-.25, -.2, .17), (.22, .12, .22), (-.12, .36, .12), (.32, -.34, .1), (-.42, .14, .09)):
        q = np.hypot(dx - cx, dy - cy) / r
        cr = np.where(q < 1, .22, np.where(q < 1.25, -.12, cr))
    corta = np.kron(rng.random((T // 2, T // 2)), np.ones((2, 2)))
    quadros = []
    for k in range(N - 1):
        t = k / (N - 2)
        R = .74 * suave(-.1, .22, t)
        some = suave(.5, 1, t)
        disco = raio < R
        halo = (raio >= R) & (raio < R + .16) & (corta > .55 + (raio - R) * 2.4)
        c = np.where(disco, np.clip(.86 - cr - .28 * (raio / max(R, .01)) ** 3 + dx * -.12, .1, 1), np.where(halo, .42, 0))
        c = np.where((corta * .7 + (dy + 1) * .25) < some * 1.25, 0, c)
        quadros.append(pinta(c, LUAR))
    return quadros + [Image.new("RGBA", (T, T))]


def crescente(N=12, T=80, pal=LUAR, seed=52):
    """lâmina de luz que voa: crescente fechado, com fiapos soltando atrás"""
    rng = np.random.default_rng(seed)
    y, x = np.mgrid[0:T, 0:T] + .5
    dx, dy = (x - T / 2) / (T / 2), (T / 2 - y) / (T / 2)
    fora, dentro = np.hypot(dx, dy + .15), np.hypot(dx, dy + .52)
    corpo = (fora < .97) & (dentro > .92)
    fio = np.clip((fora - .97) / -.35, 0, 1)
    col = rng.random(T)
    quadros = []
    for k in range(N - 1):
        t = k / (N - 2)
        rab = (~corpo) & (fora < .97) & (dentro > .92 - .5 * (col[x.astype(int)] * (.6 + .4 * np.sin(k * 1.9 + x / 5))) * (1 - np.abs(dx)))
        c = np.where(corpo, 1 - fio * .62, np.where(rab & ((x.astype(int) + k) % 3 > 0), .3, 0))
        fim = suave(.75, 1, t)
        c = np.where(col[(x.astype(int) * 7 + y.astype(int) * 3) % T] < fim, 0, c)
        quadros.append(pinta(c, pal))
    return quadros + [Image.new("RGBA", (T, T))]


def vaga(N=14, W=112, H=64, seed=53):
    """parede de água: sobe, dobra a crista e quebra em espuma"""
    rng = np.random.default_rng(seed)
    y, x = np.mgrid[0:H, 0:W] + .5
    alt = H - y
    lado = 1 - np.abs(x / W - .5) * 2
    gota = np.kron(rng.random((H // 2, W // 2)), np.ones((2, 2)))
    quadros = []
    for k in range(N - 1):
        t = k / (N - 2)
        cr = H * .88 * suave(-.05, .3, t) * (1 - .7 * suave(.6, 1, t)) * (.45 + .55 * np.clip(lado * 1.7, 0, 1)) + 2.4 * np.sin(x / 7 + k * 1.3) + 1.5 * np.sin(x / 3.1 - k)
        d = cr - alt
        veia = np.sin(x / 4.2 + alt / 6 + k * .9 + 2 * np.sin(alt / 9)) > .55
        c = np.where(d > 0, np.where(d < 5, 1, np.where(d < 9, .8, np.where(veia, .62, .4 - .2 * (d / H)))), 0)
        c = np.where((d <= 0) & (d > -9) & (gota > .84), .92, c)
        c = np.where(gota < suave(.62, 1, t) * 1.05, 0, c)
        quadros.append(pinta(np.where(c > 0, np.clip(c, .03, 1), 0), MAR))
    return quadros + [Image.new("RGBA", (W, H))]


def sino(N=14, T=80, seed=54):
    """sino de ouro que balança, racha e estoura"""
    rng = np.random.default_rng(seed)
    y, x = np.mgrid[0:T, 0:T] + .5
    X, Y = x - T / 2, y
    boca = 13 + 15 * np.clip((Y - 16) / 46, 0, 1) ** 2.2
    corpo = (Y > 14) & (Y < 62) & (np.abs(X) < boca)
    aba = (Y >= 62) & (Y < 67) & (np.abs(X) < 31)
    alca = (np.hypot(X, Y - 11) < 7) & (np.hypot(X, Y - 11) > 3.6)
    bad = np.hypot(X, Y - 70) < 5
    racha = np.abs(X - (4 * np.sin(Y / 4.3) + 3 * np.sign(np.sin(Y / 2.7)))) < 1.4
    corta = np.kron(rng.random((T // 2, T // 2)), np.ones((2, 2)))
    quadros = []
    for k in range(N - 1):
        t = k / (N - 2)
        c = np.where(corpo, np.clip(.78 - (X + boca * .45) ** 2 / 900 - np.where((Y % 16) < 2, .25, 0), .2, 1), np.where(aba, .85, np.where(alca, .5, np.where(bad, .3, 0))))
        c = np.where(corpo & racha & (Y > 62 - 60 * suave(.3, .55, t)), 1.0 if k % 2 else .97, c)
        some = suave(.6, 1, t)
        quadros.append(pinta(np.where(corta < some, 0, np.where(c > 0, np.clip(c * (1.25 if k < 2 else 1), .03, 1), 0)), OURO))
    return quadros + [Image.new("RGBA", (T, T))]


def relampago(N=9, W=48, H=128, seed=61, pal=RAIO):
    """raio que muda de caminho a cada dois quadros, com galhos, e se apaga aos pedaços"""
    rng = np.random.default_rng(seed)
    y, x = np.mgrid[0:H, 0:W] + .5
    quadros = []
    for k in range(N - 1):
        t = k / (N - 2)
        if k % 2 == 0:
            nos = np.arange(0, H + 9, 8)
            cx = W / 2 + np.cumsum(rng.normal(0, 4.2, len(nos))); cx = np.clip(cx - (cx[-1] - W / 2) * nos / nos[-1], 7, W - 7)
            galhos = [(int(rng.integers(1, len(nos) - 5)), rng.choice([-1, 1]) * rng.uniform(.5, 1.1)) for _ in range(4)]
        d = np.abs(x - np.interp(y, nos, cx))
        g = (1.9 if k < 2 else 1.3) * (1 - .4 * t)
        c = np.where(d < g, 1, np.where(d < g + 1.6, .7, np.where((d < g + 3.4) & ((x + y + k) % 3 < 1.2), .38, 0)))
        for i, s in galhos:
            y0 = nos[i]; a = y - y0
            q = np.abs(x - (cx[i] + s * a + 2.2 * np.sign(np.sin(a / 2.6))))
            c = np.where((a > 0) & (a < 26) & (q < 1.1), np.maximum(c, .62 - a / 70), c)
        some = np.kron(rng.random((H // 4, W // 4)), np.ones((4, 4))) < suave(.45, 1, t) * 1.05
        quadros.append(pinta(np.where(some, 0, c), pal))
    return quadros + [Image.new("RGBA", (W, H))]


def martelo(N=14, W=80, H=112, seed=62, pal=OURO):
    """martelo de luz com a cabeça para baixo; bate, trinca e se desfaz de cima para baixo"""
    rng = np.random.default_rng(seed)
    y, x = np.mgrid[0:H, 0:W] + .5
    X, alt = x - W / 2, H - y
    d = np.abs(X)
    cab = (alt > 6) & (alt < 42) & (d < 34 - 3 * (np.abs(alt - 24) < 8))
    faces = (alt > 3) & (alt < 45) & (d >= 30) & (d < 37)
    cabo = (alt >= 42) & (alt < 104) & (d < 3.6)
    anel = ((np.abs(alt - 47) < 2.5) | (np.abs(alt - 76) < 1.6)) & (d < 6.5)
    pomo = np.hypot(X, alt - 104) < 6
    runa = (np.hypot(X, alt - 24) < 10) & (np.hypot(X, alt - 24) > 7.4) | ((d < 1.3) & (np.abs(alt - 24) < 7)) | ((np.abs(alt - 24) < 1.3) & (d < 7))
    corta = np.kron(rng.random((H // 2, W // 2)), np.ones((2, 2)))
    quadros = []
    for k in range(N - 1):
        t = k / (N - 2)
        c = np.where(cab, .5 + .22 * (alt - 6) / 36 - .1 * (X > 0) + .08 * corta, 0)
        c = np.where(cab & ((alt > 39) | (alt < 9)), .82, np.where(faces, .74, np.where(cabo, .34 + .2 * (X < -1), np.where(anel | pomo, .8, c))))
        c = np.where(runa, 1 if t > .25 else .9, c)
        some = suave(.5, 1, t)
        quadros.append(pinta(np.where(corta < some * (.45 + alt / H * .9), 0, np.where(c > 0, np.clip(c - some * .15, .03, 1), 0)), pal))
    return quadros + [Image.new("RGBA", (W, H))]


def brota(N=13, W=32, H=88, seed=63, pal=CEU):
    """espada de luz que nasce do chão, de ponta para cima"""
    rng = np.random.default_rng(seed)
    y, x = np.mgrid[0:H, 0:W] + .5
    X, alt = x - W / 2, H - y
    d = np.abs(X)
    larg = np.where(alt > 70, np.maximum(0, (88 - alt) / 18 * 6), 6.0)
    lam = (alt > 14) & (d < larg)
    guarda = (alt > 9) & (alt <= 15) & (d < 14 - np.abs(alt - 12) * 1.2)
    corta = np.kron(rng.random((H // 2, W // 2)), np.ones((2, 2)))
    quadros = []
    for k in range(N - 1):
        t = k / (N - 2)
        c = np.where(lam, np.where(d > larg - 1.6, 1.0, np.where(d < 1, .3, .7 - .22 * (X > 0))), 0)
        c = np.where(guarda, .88, c)
        brilho = np.abs(alt - (H + 10) * suave(0, .5, t)) < 4            # um reflexo sobe pela lâmina
        c = np.where(lam & brilho, 1, c)
        some = suave(.6, 1, t)
        quadros.append(pinta(np.where(corta < some * (.3 + alt / H), 0, np.where(c > 0, np.clip(c, .03, 1), 0)), pal))
    return quadros + [Image.new("RGBA", (W, H))]


def bandeira(N=8, W=64, H=112, seed=64):
    """estandarte: haste e pano rasgado que tremula; os quadros se repetem"""
    rng = np.random.default_rng(seed)
    y, x = np.mgrid[0:H, 0:W] + .5
    rasgo = 8 * rng.random(W) ** 2 + 5 * (np.sin(np.arange(W) / 3.4) > .2)
    quadros = []
    for k in range(N):
        f = k / N * 2 * np.pi
        p = (x - 13) / 46                                                 # 0 na haste, 1 na ponta
        o = np.sin(p * 5.2 - f) * 4.2 * np.clip(p, 0, 1) ** .7
        Y = y - o
        pano = (p > 0) & (p < 1) & (Y > 12) & (Y < 66 - rasgo[np.clip(x.astype(int), 0, W - 1)] * .9)
        dobra = np.cos(p * 5.2 - f)
        c = np.where(pano, .5 + .16 * dobra, 0)
        borda = pano & ((Y < 15.5) | (p > .93) | (p < .05))
        c = np.where(borda, .86, c)
        cx, cy = (p - .48) * 46, Y - 37
        r = np.hypot(cx, cy)
        emblema = pano & (((r < 13) & (r > 10.4)) | ((np.abs(cx) < 1.6) & (np.abs(cy) < 17)) | ((np.abs(cx) * np.abs(cy) < 7) & (r < 9)))
        c = np.where(emblema, 1, c)
        haste = (np.abs(x - 11.5) < 1.9) & (y > 6)
        ponta = (y <= 9) & (np.abs(x - 11.5) < np.maximum(0, y * .5 + .3))
        c = np.where(haste, .36 + .2 * (x < 11.5), np.where(ponta, .95, c))
        quadros.append(pinta(np.where(c > 0, np.clip(c, .03, 1), 0), OURO))
    return quadros


def explosao(N=13, T=96, seed=65):
    """bola de fogo em bolhas: estoura branca, vira brasa e sobra fuligem se abrindo"""
    rng = np.random.default_rng(seed)
    y, x = np.mgrid[0:T, 0:T] + .5
    dx, dy = (x - T / 2) / (T / 2), (y - T / 2) / (T / 2)
    B = [(rng.uniform(0, 6.28), rng.uniform(.12, .62), rng.uniform(.2, .36), rng.uniform(0, .3)) for _ in range(22)]
    corta = np.kron(rng.random((T // 2, T // 2)), np.ones((2, 2)))
    quadros = []
    for k in range(N - 1):
        t = k / (N - 2)
        c = np.zeros((T, T))
        for a, r, tam, at in B:
            g = suave(-.12, .3, t - at * .35)
            q = np.hypot(dx - np.cos(a) * r * (.35 + .75 * g), dy - np.sin(a) * r * (.35 + .75 * g) + .12 * t) / (tam * (.5 + .7 * g) + 1e-6)
            v = (1.12 - q * .42) * (1 - .92 * suave(.05, .85, t - at * .2)) + .05
            furo = suave(.45, 1, t) * 1.05
            c = np.maximum(c, np.where((q < 1) & (q > furo * .9), np.clip(v, .03, 1), 0))
        quadros.append(pinta(np.where(corta < suave(.6, 1, t), 0, c), BRASA))
    return quadros + [Image.new("RGBA", (T, T))]


def punhal(N=10, T=48, seed=66, pal=TREVAS):
    """punhal de sombra visto de cima, ponta para a frente, com o rastro se soltando atrás"""
    rng = np.random.default_rng(seed)
    y, x = np.mgrid[0:T, 0:T] + .5
    d = np.abs(x - T / 2)
    lam = (y < 24) & (d < np.minimum(y * .42, 4.2))
    guarda = (np.abs(y - 25) < 1.6) & (d < 7.5)
    cabo = (y >= 26) & (y < 33) & (d < 1.7)
    col = rng.random((T, T))
    quadros = []
    for k in range(N - 1):
        c = np.where(lam, np.where(d > np.minimum(y * .42, 4.2) - 1.4, 1, .5), np.where(guarda, .75, np.where(cabo, .3, 0)))
        rab = (y >= 30) & (d < 5 - (y - 30) * .2) & (col[(y.astype(int) - k * 5) % T, x.astype(int)] > .5 + (y - 30) / 45)
        quadros.append(pinta(np.where((c == 0) & rab, .42, c), pal))
    return quadros + [Image.new("RGBA", (T, T))]


def risco(N=9, W=128, H=20, pal=ACO, seed=81):
    """o corte que só aparece depois: um traço reto que nasce branco, abre no meio e se parte"""
    rng = np.random.default_rng(seed)
    y, x = np.mgrid[0:H, 0:W] + .5
    u, v = (x - W / 2) / (W / 2), np.abs(y - H / 2)
    falha = np.convolve(rng.random(W + 6), np.ones(7) / 7, "same")[3:-3]
    quadros = []
    for k in range(N - 1):
        t = k / (N - 2)
        frente = suave(0, .22, t + .1) * 2 - 1                       # o traço corre da esquerda para a direita
        larg = (H * .42) * np.clip(1 - u ** 2, 0, 1) * (.35 + .65 * suave(0, .3, t)) * (1 - .8 * suave(.35, 1, t))
        dentro = (v < np.maximum(larg, .6)) & (u < frente) & (np.abs(u) < .98)
        calor = np.clip(1 - v / np.maximum(larg, .6) * (.35 + .6 * t) - .45 * suave(.4, 1, t), .03, 1)
        some = falha[x.astype(int)] < suave(.5, 1, t) * .75 + .02
        quadros.append(pinta(np.where(dentro & ~some, calor, 0), pal))
    return quadros + [Image.new("RGBA", (W, H))]


def petalas(N=16, T=52, pal=FLOR, seed=82, n=30):
    """pétalas que estouram do centro, giram e caem devagar"""
    rng = np.random.default_rng(seed)
    a, r, fase, tom = rng.random(n) * 6.283, .3 + rng.random(n) * .68, rng.random(n) * 6.283, rng.random(n) * .5
    quadros = []
    for k in range(N - 1):
        t = k / (N - 2)
        c = np.zeros((T, T))
        for i in range(n):
            if t > .55 + .45 * ((i * 7) % n) / n: continue
            d = r[i] * (1 - (1 - t) ** 2.6)
            px, py = T / 2 + math.cos(a[i]) * d * T * .46, T / 2 - math.sin(a[i]) * d * T * .4 + t * t * T * .16
            g = fase[i] + t * 9
            for q in range(-2, 3):                                     # folha fina que mostra ora a face, ora o lado
                for w in range(2 if abs(math.sin(g * .7)) > .35 and abs(q) < 2 else 1):
                    X, Y = int(px + math.cos(g) * q - math.sin(g) * w), int(py + math.sin(g) * q + math.cos(g) * w)
                    if 0 <= X < T and 0 <= Y < T: c[Y, X] = max(c[Y, X], .97 - tom[i] - .12 * abs(q) - .25 * t)
        quadros.append(pinta(c, pal))
    return quadros + [Image.new("RGBA", (T, T))]


def espinhos(N=16, W=64, H=80, seed=101):
    """roseira que brota torcida, cheia de espinhos, abre botões vermelhos e seca"""
    rng = np.random.default_rng(seed)
    caule, claro, sangue = h("1d2a1c 2b3d26")[0], h("4c6a3a")[0], h("ff5a5a c4182c 6e0d1e")
    ramos = [(rng.uniform(.14, .86), rng.uniform(4, 10), rng.uniform(0, 6.28), rng.uniform(.6, 1), rng.uniform(1.4, 2.6)) for _ in range(7)]
    quadros = []
    for k in range(N - 1):
        t = k / (N - 2); im = np.zeros((H, W, 4), np.uint8)
        sobe, seca = suave(0, .3, t), suave(.78, 1, t)
        for i, (x0, amp, f, alto, gira) in enumerate(ramos):
            topo = int(H * alto * sobe)
            for y in range(topo):
                if rng.random() < seca * .9 and (y + i) % 2: continue
                x = int(x0 * W + math.sin(f + y / H * 6.28 * gira) * amp * (.4 + y / H))
                g = 2 if y < topo * .6 else 1
                for d in range(-g, g + 1):
                    if 0 <= x + d < W: im[H - 1 - y, x + d] = [*(claro if d <= -g + 1 and y % 9 else caule), 255]
                if y % 6 == i % 6:
                    s = 1 if (y // 6) % 2 else -1
                    for q in range(2, 7):
                        if 0 <= x + s * q < W and y + q // 2 < H: im[H - 1 - y - q // 2, x + s * q] = [*(sangue[2] if q < 4 else sangue[0]), 255]
            if t > .3 and topo > 10:                                       # botão na ponta
                x = int(x0 * W + math.sin(f + topo / H * 6.28 * gira) * amp * (.4 + topo / H)); r = 1 + 3.4 * suave(.3, .6, t) * (1 - seca * .5)
                for yy in range(-5, 6):
                    for xx in range(-5, 6):
                        q = math.hypot(xx, yy); Y, X = H - topo + yy, x + xx
                        if q <= r and 0 <= Y < H and 0 <= X < W and not (rng.random() < seca * .7): im[Y, X] = [*sangue[0 if q < 1.3 else 1 if int(q + math.atan2(yy, xx) * 1.2) % 2 else 2], 255]
        quadros.append(Image.fromarray(im))
    return quadros + [Image.new("RGBA", (W, H))]


def rosa(N=15, T=88, pal=SANGUE, seed=102):
    """rosa vista de cima: abre em camadas de pétalas e se solta em pedaços"""
    rng = np.random.default_rng(seed); y, x = np.mgrid[0:T, 0:T] + .5
    dx, dy = (x - T / 2) / (T / 2), (y - T / 2) / (T / 2); raio, ang = np.hypot(dx, dy), np.arctan2(dy, dx); ru = rng.random((T, T))
    quadros = []
    for k in range(N - 1):
        t = k / (N - 2); g = suave(0, .5, t); c = np.zeros((T, T))
        for i in range(5):
            R = (.96 - i * .19) * (.12 + .88 * g); a = ang + i * .63 + t * .7 * (1 if i % 2 else -1)
            borda = R * (.78 + .22 * np.abs(np.cos(a * 2.5)))
            d = raio < borda
            c = np.where(d, np.clip(.18 + i * .14 + .4 * (raio / np.maximum(borda, .01)) ** 4, .05, .98), c)
        c = np.where(raio < .1 * g, 1, c)
        quadros.append(pinta(np.where(ru < suave(.62, 1, t), 0, c), pal))
    return quadros + [Image.new("RGBA", (T, T))]


def jato(N=9, W=72, H=128, pal=BRASA, seed=103):
    """língua de fogo que sai de baixo (a boca) e se abre para cima (à frente)"""
    rng = np.random.default_rng(seed); y, x = np.mgrid[0:H, 0:W] + .5; ru = rng.random((H + 40, W))
    ru = (ru + np.roll(ru, 1, 0) + np.roll(ru, 2, 0) + np.roll(ru, 1, 1)) / 4
    quadros = []
    for k in range(N - 1):
        t = k / (N - 2); f = (H - y) / H; frente = .15 + 1.0 * suave(0, .5, t); cauda = suave(.4, 1, t) * 1.05
        larg = (.05 + .42 * f ** .8) * (1 + .12 * np.sin(f * 14 - k * 2.1)); u = np.abs(x / W - .5)
        r = ru[(y.astype(int) + k * 7) % (H + 40), x.astype(int)]
        c = (1 - u / larg) * .75 + (1 - f) * .3 - r * .55 + .25
        dentro = (u < larg) & (f < frente) & (f > cauda) & (r < .78 - .3 * suave(.6, 1, t))
        quadros.append(pinta(np.where(dentro, np.clip(c, .03, 1), 0), pal))
    return quadros + [Image.new("RGBA", (W, H))]


def caco(N=16, W=40, H=88, seed=104):
    """caco de espelho em pé: um reflexo branco corre por ele, e no fim ele estilhaça"""
    rng = np.random.default_rng(seed); y, x = np.mgrid[0:H, 0:W] + .5; u, f = x / W, y / H
    P = [(.5, .0), (.92, .2), (.78, .72), (.46, 1.0), (.1, .66), (.22, .16)]
    dentro = np.ones((H, W), bool); borda = np.full((H, W), 9.)
    for (x0, y0), (x1, y1) in zip(P, P[1:] + P[:1]):
        s = ((x1 - x0) * (f - y0) - (y1 - y0) * (u - x0)) / math.hypot(x1 - x0, y1 - y0); dentro &= s > 0; borda = np.minimum(borda, s)
    cel = rng.random((12, 6)); quadros = []
    for k in range(N - 1):
        t = k / (N - 2); luz = np.abs((u * .5 + f) - (t * 2.4 - .5))
        c = np.where(borda < .05, .55, np.where(luz < .07, 1, np.where(luz < .12, .85, .38 + .22 * (((u * 1.4 + f * 1.0) * 6).astype(int) % 2))))
        some = cel[(f * 11.9).astype(int), (u * 5.9).astype(int)] < suave(.72, 1, t)
        nasce = f > 1 - suave(0, .16, t)
        quadros.append(pinta(np.where(dentro & nasce & ~some, c, 0), ESPELHO))
    return quadros + [Image.new("RGBA", (W, H))]


def tentaculo(N=18, W=84, H=104, seed=105):
    """braço do fundo do mar: sobe, enrola a ponta e afunda"""
    rng = np.random.default_rng(seed); esc, med, cla, roxo, luz = h("0f2b35 1b5560 3f9d97 4a2b66 8ffcf0"); quadros = []
    for k in range(N - 1):
        t = k / (N - 2); im = np.zeros((H, W, 4), np.uint8); alto = suave(0, .22, t) * (1 - suave(.82, 1, t))
        n = int(170 * alto); X, Y, a = W * .56, H + 1., -90.
        for i in range(n):
            s = i / 170; a += (-.5 if s < .3 else 5.6 * (s - .3) ** 1.05) + .28 * math.sin(k * .75 + s * 6)
            X += math.cos(math.radians(a)) * .86; Y += math.sin(math.radians(a)) * .86; r = 9.5 * (1 - s) ** .7 + .9
            nx, ny = -math.sin(math.radians(a)), math.cos(math.radians(a))
            for q in np.arange(-r, r + .1, .6):
                xx, yy = int(X + nx * q), int(Y + ny * q)
                if 0 <= xx < W and 0 <= yy < H: im[yy, xx] = [*(roxo if q > r * .45 else esc if q < -r * .7 else cla if q < -r * .2 else med), 255]
            if i % 9 == 4:
                xx, yy = int(X + nx * r * .7), int(Y + ny * r * .7)
                if 0 <= xx < W and 0 <= yy < H: im[yy, xx] = [*luz, 255]
        quadros.append(Image.fromarray(im))
    return quadros + [Image.new("RGBA", (W, H))]


def feixe(N=10, W=40, H=128, seed=106):
    """acorde de luz: coluna branca com vitral nas bordas, que afina e se parte"""
    rng = np.random.default_rng(seed); y, x = np.mgrid[0:H, 0:W] + .5; u = np.abs(x / W - .5) * 2; ru = rng.random((H, W)); cor2 = [(214, 62, 72), (74, 128, 232), (250, 196, 84), (122, 78, 200)]
    quadros = []
    for k in range(N - 1):
        t = k / (N - 2); f = (H - y) / H; larg = (.3 + .7 * suave(0, .2, t)) * (1 - .75 * suave(.35, 1, t)) * (1 + .1 * np.sin(f * 40 + k * 2))
        c = np.where((u < larg) & (f < .1 + 1.2 * suave(0, .22, t)) & (ru > suave(.6, 1, t) * .9), np.clip(1.05 - u / larg * .7, .05, 1), 0)
        im = np.asarray(pinta(c, OURO)).copy(); b = (c > 0) & (u > larg * .62)
        idx = ((f * 16 + k * .5).astype(int) + (x > W / 2)) % 4; im[b, :3] = np.array(cor2, np.uint8)[idx[b]]
        quadros.append(Image.fromarray(im))
    return quadros + [Image.new("RGBA", (W, H))]


def do_concept(nome, y0, y1, x0=0, x1=None, gira=0, tinge=None, N=14):
    """pedaço de uma arma do arsenal (art/armas), em tamanho de gigante; no fim, racha e some"""
    im = Image.open(ADDON.parent / f"art/armas/{nome}_frente.png" if (ADDON.parent / "art/armas").exists() else Path(__file__).resolve().parents[2] / f"art/armas/{nome}_frente.png").convert("RGBA")
    im = im.crop((x0, y0, x1 or im.width, y1)).rotate(gira, expand=True); a = np.asarray(im).copy()
    a[..., :3] = np.clip(255 * (a[..., :3] / 255.) ** .72, 0, 255)   # o material brilha, mas a pedra é escura
    if tinge:
        l = a[..., :3].max(2) / 255.; a = np.asarray(pinta(np.where(a[..., 3] > 0, np.clip(l * 1.15, .04, 1), 0), tinge)).copy()
    H, W = a.shape[:2]; ru = np.random.default_rng(107).random((H // 3 + 1, W // 3 + 1)).repeat(3, 0).repeat(3, 1)[:H, :W]
    quadros = []
    for k in range(N - 1):
        q = a.copy(); q[ru < suave(.6, 1, k / (N - 2))] = 0; quadros.append(Image.fromarray(q))
    return quadros + [Image.new("RGBA", (W, H))]


def asa(T=24):
    """meia asa do pássaro do crepúsculo (a outra é espelhada)"""
    a = np.zeros((T, T))
    for i in range(T):
        for j in range(int(T * (.62 - .5 * (i / T) ** 1.5)) + (i % 4 < 2) * 2): a[min(T - 1, int(T * .22 + j + i * .12)), i] = .92 - .8 * (1 - i / T) - .1 * (j % 3 == 0)
    return [pinta(np.clip(a, 0, 1), CREPUSCULO)] * 2


def plano(nome, lado, tex, inclina=(0, 0, 0), y=0, pai=None):
    """folha deitada, vista dos dois lados; o alto da textura aponta para a frente da entidade"""
    uv = {"uv": [tex, tex], "uv_size": [-tex, -tex]}  # o Bedrock lê a face de cima girada 180°: sem isto o corte saía nas costas
    return {"name": nome, **({"parent": pai} if pai else {}), "pivot": [0, y, 0], "rotation": list(inclina),
            "cubes": [{"origin": [-lado / 2, y, -lado / 2], "size": [lado, 0, lado], "uv": {"up": uv}}]}  # uma face só: o material já mostra os dois lados


def aro(nome, raio, alto, y, W, H, lados=16, pai=None):
    """cilindro de placas com a cinta em volta"""
    w = 2 * raio * np.tan(np.pi / lados) * 1.01
    s = W / lados
    return {"name": nome, **({"parent": pai} if pai else {}), "pivot": [0, y, 0], "cubes": [
        {"origin": [round(-w / 2, 3), y, round(-raio, 3)], "size": [round(w, 3), alto, 0], "pivot": [0, y, 0], "rotation": [0, i * 360 / lados, 0],
         "uv": {"north": {"uv": [i * s, 0], "uv_size": [s, H]}}} for i in range(lados)]}


def pe(nome, larg, alt, W, H, giro_y=0, pos=(0, 0, 0), inclina=(0, 0, 0), pai="raiz"):
    """placa em pé, com a base em `pos`"""
    x, y, z = pos
    return {"name": nome, "parent": pai, "pivot": list(pos), "rotation": [inclina[0], giro_y, inclina[2]],
            "cubes": [{"origin": [x - larg / 2, y, z], "size": [larg, alt, 0], "uv": {"north": {"uv": [0, 0], "uv_size": [W, H]}}}]}


def giro(v): return {"rotation": [0, f"query.life_time * {v}", 0]}


def cresce(de, em_t): return {"scale": f"math.lerp({de}, 1.0, math.min(1.0, query.life_time / {em_t}))"}


FAIXA = (128, 20)
funil_r = [(9, 0), (13, 13), (19, 26), (27, 39), (36, 52)]
broca_r = [(26, 0), (21, 18), (16, 36), (11, 54), (7, 72), (3.5, 90)]
EFEITOS = {
    # corte: três folhas quase juntas dão espessura; `fendas:rola` tomba o corte
    "corte": dict(quadros=lua(), tam=(112, 112), dura=11, bones=[{"name": "raiz", "pivot": [0, 0, 0]}] + [
        plano("a", 92, 112, (0, 0, 0), 0, "raiz"), plano("b", 84, 112, (5, 0, 3), 1.5, "raiz"), plano("c", 76, 112, (-5, 0, -4), -1.5, "raiz")],
        anim={"raiz": {"rotation": [0, 0, "query.property('fendas:rola')"], "scale": "math.lerp(0.72, 1.06, math.min(1.0, query.life_time * 4.0))"}}),
    "funil": dict(quadros=faixa(), tam=FAIXA, dura=20, bones=[{"name": "raiz", "pivot": [0, 0, 0]}] + [
        b for i, (r, y) in enumerate(funil_r) for b in (aro(f"f{i}", r, 15, y, *FAIXA, pai="raiz"), aro(f"d{i}", r * .66, 15, y + 3, *FAIXA, pai="raiz"))],
        anim={"raiz": cresce(.25, .22), **{f"f{i}": giro(900 - i * 110) for i in range(5)}, **{f"d{i}": giro(1200 - i * 120) for i in range(5)}}),
    # broca: o mesmo vento num cone comprido, deitado para a frente
    "broca": dict(quadros=faixa(seed=8), tam=FAIXA, dura=13, bones=[{"name": "raiz", "pivot": [0, 0, 0]}, {"name": "deita", "parent": "raiz", "pivot": [0, 0, 0], "rotation": [90, 0, 0]}] + [
        aro(f"f{i}", r, 20, y, *FAIXA, pai="deita") for i, (r, y) in enumerate(broca_r)],
        anim={"raiz": {"scale": ["1.0", "1.0", "math.lerp(0.2, 1.0, math.min(1.0, query.life_time / 0.13))"]}, **{f"f{i}": giro(1100 + i * 160) for i in range(6)}}),
    "onda": dict(quadros=onda(), tam=(128, 128), dura=11, bones=[{"name": "raiz", "pivot": [0, 0, 0]}, plano("a", 128, 128, y=1, pai="raiz"), plano("b", 104, 128, (0, 40, 0), 5, "raiz")],
                 anim={"raiz": giro(90)}),
}
RAIZ = {"name": "raiz", "pivot": [0, 0, 0]}
for _s, _p in (("ceu", CEU), ("ouro", OURO), ("runa", RUNA)):
    EFEITOS[f"onda_{_s}"] = {**EFEITOS["onda"], "quadros": onda(pal=_p, seed=9 + len(_s))}
    EFEITOS[f"pilar_{_s}"] = dict(quadros=coluna(pal=_p, seed=len(_s) + 2), tam=(96, 64), dura=16, bones=[RAIZ, aro("a", 17, 120, 0, 96, 64, 12, "raiz"), aro("b", 10, 150, 0, 96, 64, 12, "raiz")],
                                  anim={"raiz": {"scale": ["math.lerp(1.25, 0.8, math.min(1.0, query.life_time * 1.6))", "1.0", "math.lerp(1.25, 0.8, math.min(1.0, query.life_time * 1.6))"]}, "a": giro(150), "b": giro(-260)})
EFEITOS["corte_ceu"] = {**EFEITOS["corte"], "quadros": lua(pal=CEU, seed=11)}
EFEITOS["corte_ouro"] = {**EFEITOS["corte"], "quadros": lua(pal=OURO, seed=14)}
EFEITOS["corte_runa"] = {**EFEITOS["corte"], "quadros": lua(pal=RUNA, seed=12)}
# fios: cortes finos dos golpes comuns, uma folha só
for _s, _p in (("vento", VENTO), ("ceu", CEU), ("runa", RUNA), ("ouro", OURO), ("aco", ACO)):
    EFEITOS[f"fio_{_s}"] = dict(quadros=lua(N=9, arco=190, seed=20 + len(_s), pal=_p, grosso=.26), tam=(112, 112), dura=8, bones=[RAIZ, plano("a", 92, 112, pai="raiz")], anim=EFEITOS["corte"]["anim"])
EFEITOS["broca_aco"] = {**EFEITOS["broca"], "quadros": faixa(seed=18, pal=ACO), "dura": 9}
# Cinzas de Guerra (0.13.24)
for _s, _p, _k in (("aco", ACO, 31), ("sangue", SANGUE, 32)):
    EFEITOS[f"corte_{_s}"] = {**EFEITOS["corte"], "quadros": lua(pal=_p, seed=_k)}
for _s, _p in (("aco", ACO), ("sangue", SANGUE), ("terra", TERRA)): EFEITOS[f"onda_{_s}"] = {**EFEITOS["onda"], "quadros": onda(pal=_p, seed=30 + len(_s))}
EFEITOS["broca_sangue"] = {**EFEITOS["broca"], "quadros": faixa(seed=33, pal=SANGUE)}
EFEITOS["funil_aco"] = {**EFEITOS["funil"], "quadros": faixa(seed=34, pal=ACO), "dura": 16}
EFEITOS["pilar_sangue"] = {**EFEITOS["pilar_ceu"], "quadros": coluna(pal=SANGUE, seed=35)}
EFEITOS["cutelo"] = dict(quadros=cutelo(), tam=(48, 112), dura=20, bones=[RAIZ, pe("a", 40, 94, 48, 112, 0), pe("b", 40, 94, 48, 112, 90)],
                         anim={"raiz": {"position": [0, "math.lerp(110.0, -8.0, math.pow(math.min(1.0, query.life_time / 0.2), 2.0))", 0]}})
# um só corpo com 18 flechas de luz, cada uma no seu tempo, num raio de 3 blocos
_rng = np.random.default_rng(36)
_fl = [(round(float(48 * math.sqrt(r) * math.cos(a)), 1), round(float(48 * math.sqrt(r) * math.sin(a)), 1), round(i * .075, 3)) for i, (r, a) in enumerate(zip(_rng.random(18), _rng.random(18) * 6.28))]
EFEITOS["chuva"] = dict(quadros=[cometa(pal=VENTO, seed=37)[1]] * 11 + [Image.new("RGBA", (32, 96))], tam=(32, 96), dura=34,
                        bones=[RAIZ] + [pe(f"f{i}{l}", 15, 66, 32, 96, g, (x, 0, z)) for i, (x, z, _) in enumerate(_fl) for l, g in (("a", 45), ("b", -45))],
                        anim={f"f{i}{l}": {"position": [0, f"math.lerp(190.0, -6.0, math.clamp((query.life_time - {t}) / 0.28, 0.0, 1.0))", 0], "scale": f"query.life_time > {round(t + .34, 3)} || query.life_time < {t} ? 0.0 : 1.0"}
                              for i, (_, _, t) in enumerate(_fl) for l in "ab"})
# Cinzas da 0.13.29
for _s, _p, _k in (("trevas", TREVAS, 41), ("mar", MAR, 42), ("lua", LUAR, 43)):
    EFEITOS[f"corte_{_s}"] = {**EFEITOS["corte"], "quadros": lua(pal=_p, seed=_k)}
    EFEITOS[f"onda_{_s}"] = {**EFEITOS["onda"], "quadros": onda(pal=_p, seed=_k + 3)}
EFEITOS["broca_trevas"] = {**EFEITOS["broca"], "quadros": faixa(seed=46, pal=TREVAS)}
EFEITOS["funil_mar"] = {**EFEITOS["funil"], "quadros": faixa(seed=47, pal=MAR)}
EFEITOS["pilar_trevas"] = {**EFEITOS["pilar_ceu"], "quadros": coluna(pal=TREVAS, seed=48)}
# voam: o script leva a entidade; o corpo só gira ou se desfaz no fim
EFEITOS["disco"] = dict(quadros=[lua(pal=ACO, seed=49, arco=300, grosso=.7)[3]] * 11 + [Image.new("RGBA", (112, 112))], tam=(112, 112), dura=36, bones=[RAIZ, plano("a", 44, 112, pai="raiz"), plano("b", 36, 112, (0, 180, 0), 1.2, "raiz")],
                        anim={"raiz": {"rotation": [0, "query.life_time * -1500", 12]}})
EFEITOS["lamina_lua"] = dict(quadros=crescente(), tam=(80, 80), dura=24, bones=[RAIZ, plano("a", 72, 80, pai="raiz"), plano("b", 60, 80, (0, 0, 0), 3, "raiz")], anim=EFEITOS["corte"]["anim"])
EFEITOS["lua_cheia"] = dict(quadros=cheia(), tam=(96, 96), dura=26, bones=[RAIZ, pe("a", 84, 84, 96, 96, 0, (0, 0, 0))], anim={"raiz": {"position": [0, "math.lerp(-14.0, 0.0, math.min(1.0, query.life_time * 3.0))", 0]}})
EFEITOS["vaga"] = dict(quadros=vaga(), tam=(112, 64), dura=22, bones=[RAIZ, pe("a", 92, 50, 112, 64, 0, (0, 0, 0), (-14, 0, 0)), pe("b", 74, 38, 112, 64, 0, (0, 0, 9), (-26, 0, 0)), pe("c", 60, 28, 112, 64, 0, (0, 0, -8), (4, 0, 0))],
                       anim={"b": {"position": ["math.sin(query.life_time * 500) * 2", 0, 0]}})
EFEITOS["sino"] = dict(quadros=sino(), tam=(80, 80), dura=22, bones=[RAIZ, {"name": "eixo", "parent": "raiz", "pivot": [0, 60, 0]}, pe("a", 60, 60, 80, 80, 0, (0, 0, 0), pai="eixo"), pe("b", 60, 60, 80, 80, 90, (0, 0, 0), pai="eixo")],
                       anim={"eixo": {"rotation": [0, 0, "math.sin(query.life_time * 900) * 20 * math.max(0.0, 1.0 - query.life_time * 1.2)"]}})
EFEITOS["estrela_sangue"] = dict(quadros=cometa(pal=SANGUE, seed=50), tam=(32, 96), dura=11, bones=[RAIZ, pe("a", 34, 102, 32, 96, 45), pe("b", 34, 102, 32, 96, -45)],
                                 anim={"raiz": {"position": [0, "math.lerp(90.0, -10.0, math.min(1.0, query.life_time / 0.2))", 0]}})
# cai do céu em 0,3 s e apaga no chão
EFEITOS["estrela"] = dict(quadros=cometa(), tam=(32, 96), dura=11, bones=[RAIZ, pe("a", 34, 102, 32, 96, 45), pe("b", 34, 102, 32, 96, -45)],
                          anim={"raiz": {"position": [0, "math.lerp(150.0, -10.0, math.min(1.0, query.life_time / 0.3))", 0]}})
EFEITOS["fenda"] = dict(quadros=fenda(), tam=(48, 48), dura=30, bones=[RAIZ, plano("a", 34, 48, y=.6, pai="raiz")], anim={"raiz": {"scale": 1.0}})
EFEITOS["fenda_terra"] = {**EFEITOS["fenda"], "quadros": fenda(seed=38, pal=TERRA)}
EFEITOS["picos"] = dict(quadros=pico(), tam=(24, 56), dura=18, bones=[RAIZ, pe("c1", 17, 46, 24, 56, 20), pe("c2", 17, 46, 24, 56, 110)] + [
    b for i in range(6) for b in [{"name": f"g{i}", "parent": "raiz", "pivot": [0, 0, 0], "rotation": [0, i * 60 + 15, 0]},
                                  pe(f"p{i}", 12, 30 + i % 3 * 6, 24, 56, 0, (0, 0, -13), (28, 0, 0), f"g{i}"), pe(f"q{i}", 12, 30 + i % 3 * 6, 24, 56, 90, (0, 0, -13), (0, 0, 28), f"g{i}")]],
    anim={"raiz": {"position": [0, "math.lerp(-44.0, 0.0, math.min(1.0, query.life_time / 0.11))", 0]}})
EFEITOS["picos_terra"] = {**EFEITOS["picos"], "quadros": pico(seed=39, pal=TERRA, pedra="8a7560 6f5c4a 57473a 42362d 2f2722")}
# o sol nasce em pé, atrás da cabeça da maça; os raios correm pelo chão
EFEITOS["sol"] = dict(quadros=sol(), tam=(96, 96), dura=13, bones=[RAIZ, pe("a", 52, 52, 96, 96, 0, (0, -26, 0)), pe("b", 40, 40, 96, 96, 90, (0, -20, 0))],
                      anim={"a": {"rotation": [0, 0, "query.life_time * 60"]}})
EFEITOS["raios"] = dict(quadros=sol(seed=17, raios=20, nasce=False), tam=(96, 96), dura=14, bones=[RAIZ, plano("a", 128, 96, y=1.4, pai="raiz")], anim={"raiz": {"scale": "math.lerp(0.6, 1.0, math.min(1.0, query.life_time * 4.0))"}})

# Cinzas da 0.13.32
for _s, _p, _k in (("raio", RAIO, 71), ("veneno", VENENO, 72)):
    EFEITOS[f"corte_{_s}"] = {**EFEITOS["corte"], "quadros": lua(pal=_p, seed=_k)}
    EFEITOS[f"onda_{_s}"] = {**EFEITOS["onda"], "quadros": onda(pal=_p, seed=_k + 3)}
EFEITOS["onda_brasa"] = {**EFEITOS["onda"], "quadros": onda(pal=BRASA, seed=77)}
EFEITOS["pilar_mar"] = {**EFEITOS["pilar_ceu"], "quadros": coluna(pal=MAR, seed=78)}
EFEITOS["relampago"] = dict(quadros=relampago(), tam=(48, 128), dura=9, bones=[RAIZ, pe("a", 60, 176, 48, 128, 45), pe("b", 60, 176, 48, 128, -45)], anim={"raiz": {"scale": 1.0}})
EFEITOS["martelo"] = dict(quadros=martelo(), tam=(80, 112), dura=22, bones=[RAIZ, pe("a", 80, 112, 80, 112, 0), pe("b", 46, 112, 80, 112, 90)],
                          anim={"raiz": {"position": [0, "math.lerp(170.0, -2.0, math.pow(math.min(1.0, query.life_time / 0.2), 2.0))", 0]}})
EFEITOS["brota"] = dict(quadros=brota(), tam=(32, 88), dura=20, bones=[RAIZ, pe("a", 18, 50, 32, 88, 20), pe("b", 18, 50, 32, 88, 110)],
                        anim={"raiz": {"position": [0, "math.lerp(-50.0, 0.0, math.min(1.0, query.life_time / 0.12))", 0]}})
EFEITOS["estandarte"] = dict(quadros=bandeira(), tam=(64, 112), dura=200, laco=10, bones=[RAIZ, pe("a", 40, 70, 64, 112, 0, (13, 0, 0))],
                             anim={"raiz": {"scale": "math.lerp(0.3, 1.0, math.min(1.0, query.life_time / 0.2))"}})
EFEITOS["explosao"] = dict(quadros=explosao(), tam=(96, 96), dura=14, bones=[RAIZ] + [pe(f"p{i}", 72, 72, 96, 96, i * 60, (0, -26, 0)) for i in range(3)],
                           anim={"raiz": {"scale": "math.lerp(0.55, 1.15, math.min(1.0, query.life_time * 3.0))"}})
EFEITOS["punhal"] = dict(quadros=punhal(), tam=(48, 48), dura=14, bones=[RAIZ, plano("a", 26, 48, pai="raiz"), plano("b", 26, 48, (0, 0, 90), 0, "raiz")], anim={"raiz": {"rotation": [0, 0, "query.life_time * 500"]}})
# a roda da alabarda, em pé diante de quem gira
EFEITOS["moinho"] = dict(quadros=[lua(pal=ACO, seed=79, arco=320, grosso=.6)[3]] * 13 + [Image.new("RGBA", (112, 112))], tam=(112, 112), dura=36,
                         bones=[RAIZ, {"name": "eixo", "parent": "raiz", "pivot": [0, 0, 0]}, plano("a", 58, 112, (90, 0, 0), 0, "eixo"), plano("b", 46, 112, (90, 0, 0), 0, "eixo")],
                         anim={"eixo": {"rotation": [0, 0, "query.life_time * 1150"]}})

# Katana (0.13.33)
for _s, _p, _k in (("aco", ACO, 81), ("noite", NOITE, 83), ("sangue", SANGUE, 84), ("flor", FLOR, 85)):
    EFEITOS[f"risco_{_s}"] = dict(quadros=risco(pal=_p, seed=_k), tam=(128, 20), dura=9, bones=[RAIZ, {"name": "eixo", "parent": "raiz", "pivot": [0, 0, 0]}, pe("a", 96, 9, 128, 20, 0, (0, -4.5, 0), pai="eixo"), pe("b", 96, 9, 128, 20, 0, (0, -4.5, 0), (90, 0, 0), "eixo")],
                                  anim={"eixo": {"rotation": [0, 0, "query.property('fendas:rola')"]}})
EFEITOS["petalas"] = dict(quadros=petalas(), tam=(52, 52), dura=26, bones=[RAIZ] + [pe(f"p{i}", 76, 76, 52, 52, i * 60, (0, -34, 0)) for i in range(3)], anim={"raiz": giro(26)})
EFEITOS["corte_noite"] = {**EFEITOS["corte"], "quadros": lua(pal=NOITE, seed=86)}
EFEITOS["corte_flor"] = {**EFEITOS["corte"], "quadros": lua(pal=FLOR, seed=87)}
EFEITOS["fio_noite"] = {**EFEITOS["fio_ceu"], "quadros": lua(N=9, arco=190, seed=88, pal=NOITE, grosso=.26)}
EFEITOS["onda_noite"] = {**EFEITOS["onda"], "quadros": onda(pal=NOITE, seed=89)}
for _s, _p, _k in (("noite", NOITE, 90), ("sangue", SANGUE, 91)): EFEITOS[f"lamina_{_s}"] = {**EFEITOS["lamina_lua"], "quadros": crescente(pal=_p, seed=_k)}

# Arsenal (0.13.34)
EFEITOS["espinhos"] = dict(quadros=espinhos(), tam=(64, 80), dura=30, bones=[RAIZ] + [pe(f"p{i}", 34, 42, 64, 80, i * 60 + 10) for i in range(3)], anim={"raiz": {"scale": 1.0}})
EFEITOS["rosa"] = dict(quadros=rosa(), tam=(88, 88), dura=22, bones=[RAIZ, plano("a", 96, 88, y=1, pai="raiz"), plano("b", 66, 88, (0, 30, 0), 6, "raiz"), plano("c", 38, 88, (0, 60, 0), 11, "raiz")], anim={"raiz": giro(40)})
EFEITOS["jato"] = dict(quadros=jato(), tam=(72, 128), dura=9, bones=[RAIZ, {"name": "deita", "parent": "raiz", "pivot": [0, 0, 0], "rotation": [90, 0, 0]}, {"name": "gira", "parent": "deita", "pivot": [0, 0, 0]}] + [pe(f"p{i}", 62, 112, 72, 128, i * 60, pai="gira") for i in range(3)],
                       anim={"gira": giro(220)})  # o giro vai num osso filho: somado ao osso deitado, ele varria o jato para a direita
EFEITOS["jato_gelo"] = {**EFEITOS["jato"], "quadros": jato(pal=GELO, seed=108)}
EFEITOS["caco"] = dict(quadros=caco(), tam=(40, 88), dura=26, bones=[RAIZ, pe("a", 17, 38, 40, 88)], anim={"raiz": {"position": [0, "math.sin(query.life_time * 200) * 1.5", 0]}})
EFEITOS["cristal"] = {**EFEITOS["picos"], "quadros": pico(seed=109, pal=GELO, pedra="dff7ff b4e4f2 7cc4dc 4896b8 2b6487"), "dura": 24}
EFEITOS["tentaculo"] = dict(quadros=tentaculo(), tam=(84, 104), dura=30, bones=[RAIZ, pe("a", 57, 70, 84, 104, 0), pe("b", 57, 70, 84, 104, 35), pe("c", 57, 70, 84, 104, -35)], anim={"raiz": {"rotation": [0, "math.sin(query.life_time * 160) * 14", 0]}})
EFEITOS["feixe"] = dict(quadros=feixe(), tam=(40, 128), dura=11, bones=[RAIZ, {"name": "deita", "parent": "raiz", "pivot": [0, 0, 0], "rotation": [90, 0, 0]}] + [pe(f"p{i}", 15, 288, 40, 128, i * 60, pai="deita") for i in range(3)], anim={"raiz": {"scale": 1.0}})
_q = do_concept("punho_colosso", 0, 27, gira=90)
EFEITOS["punho_cai"] = dict(quadros=_q, tam=_q[0].size, dura=26, bones=[RAIZ] + [pe(f"p{i}", 62 * _q[0].width / _q[0].height, 62, *_q[0].size, i * 45) for i in range(4)],
                            anim={"raiz": {"position": [0, "math.lerp(190.0, -3.0, math.pow(math.min(1.0, query.life_time / 0.2), 2.0))", 0]}})
_q = do_concept("punho_colosso", 0, 27, gira=-90)
EFEITOS["punho_sobe"] = dict(quadros=_q, tam=_q[0].size, dura=24, bones=[RAIZ] + [pe(f"p{i}", 56 * _q[0].width / _q[0].height, 56, *_q[0].size, i * 45) for i in range(4)],
                             anim={"raiz": {"position": [0, "math.lerp(-58.0, 0.0, math.min(1.0, query.life_time / 0.13)) - math.max(0.0, query.life_time - 0.9) * 160.0", 0]}})
# crânio do dragão: de frente e de perfil, para ter corpo de qualquer lado
_f, _l = do_concept("espinha_dragao", 24, 56, tinge=SANGUE), do_concept("goela_fornalha", 0, 34, tinge=SANGUE)
_T = (_f[0].width + _l[0].width, max(_f[0].height, _l[0].height))
_q = []
for _a, _b in zip(_f, _l):
    _im = Image.new("RGBA", _T); _im.paste(_a, (0, 0)); _im.paste(_b, (_f[0].width, 0)); _q.append(_im)
EFEITOS["cranio"] = dict(quadros=_q, tam=_T, dura=26, bones=[RAIZ,
    {"name": "frente", "parent": "raiz", "pivot": [0, 0, 0], "cubes": [{"origin": [-26, -22, z], "size": [52, 46, 0], "uv": {"north": {"uv": [0, 0], "uv_size": [_f[0].width, _f[0].height]}}} for z in (-8, 0)]},
    {"name": "perfil", "parent": "raiz", "pivot": [0, 0, 0], "cubes": [{"origin": [x, -20, -30], "size": [0, 44, 56], "uv": {"west": {"uv": [_f[0].width, 0], "uv_size": [_l[0].width, _l[0].height]}}} for x in (-6, 6)]}],
    anim={"raiz": {"rotation": ["math.sin(query.life_time * 700) * 5", 0, 0], "scale": "math.lerp(0.5, 1.0, math.min(1.0, query.life_time / 0.15))"}})
EFEITOS["passaro"] = dict(quadros=asa(), tam=(24, 24), dura=60, bones=[RAIZ] + [
    {"name": n, "parent": "raiz", "pivot": [0, 0, 0], "cubes": [{"origin": [0 if s > 0 else -13, 0, -6], "size": [13, 0, 13], "uv": {"up": {"uv": [0 if s > 0 else 24, 0], "uv_size": [24 * s, 24]}}}]} for n, s in (("d", 1), ("e", -1))],
    anim={"d": {"rotation": [0, 0, "math.sin(query.life_time * 1500) * 42"]}, "e": {"rotation": [0, 0, "-math.sin(query.life_time * 1500) * 42"]}})
EFEITOS["corte_gelo"] = {**EFEITOS["corte"], "quadros": lua(pal=GELO, seed=110)}
EFEITOS["onda_gelo"] = {**EFEITOS["onda"], "quadros": onda(pal=GELO, seed=111)}
EFEITOS["corte_brasa"] = {**EFEITOS["corte"], "quadros": lua(pal=BRASA, seed=112)}
EFEITOS["corte_espelho"] = {**EFEITOS["corte"], "quadros": lua(pal=ESPELHO, seed=113)}
EFEITOS["risco_espelho"] = {**EFEITOS["risco_aco"], "quadros": risco(pal=ESPELHO, seed=114)}
for _s, _p, _k in (("gelo", GELO, 115), ("brasa", BRASA, 116), ("sangue", SANGUE, 117), ("mar", MAR, 118), ("espelho", ESPELHO, 119)):
    EFEITOS[f"fio_{_s}"] = {**EFEITOS["fio_ceu"], "quadros": lua(N=9, arco=190, seed=_k, pal=_p, grosso=.26)}
EFEITOS["broca_mar"] = {**EFEITOS["broca"], "quadros": faixa(seed=120, pal=MAR)}


def lapide(N=16, W=40, H=60, seed=131):
    """lápide de arco quebrado, com rachaduras que brilham; no fim, se desfaz em blocos"""
    rng = np.random.default_rng(seed)
    pedra = h("dbe8ea a9bfc4 7f979e 5b7079 3e4f58")
    a = np.zeros((H, W, 4), np.uint8); d = np.zeros((H, W), int)
    for y in range(H):
        for x in range(W):
            u = abs(x + .5 - W / 2)
            borda = min(W / 2 - 2 - u, (y - 1) - max(0, u - 3) * 1.05 if y < 20 else 99)
            if borda < 0 or ((x * 7 + y // 3 * 5) % 23 == 0 and borda < 2): continue
            d[y, x] = 1 + int(borda)
            c = pedra[0 if borda < 2 and x < W / 2 else 1 if borda < 3 else 3 if borda < 5 else 2]
            if x > W * .66 and borda >= 1: c = pedra[min(4, [tuple(q) for q in pedra].index(tuple(c)) + 1)]
            a[y, x] = [*c[:3], 255]
    for y0, larg in ((24, 9), (29, 7), (34, 9)): a[y0:y0 + 2, W // 2 - larg:W // 2 + larg] = [*pedra[4][:3], 255]   # inscrição gasta
    a[24:26, W // 2 + 2:W // 2 + 5] = [*pedra[2][:3], 255]
    for x0, y0, dx in ((9, 58, 1), (30, 56, -1), (22, 44, 1)):     # rachaduras
        x, y = x0, y0
        for q in range(26):
            if 0 <= y < H and 0 < x < W - 1 and d[y, x]: a[y, x] = [*ESPECTRO[1 if q % 5 else 0][:3], 255]; a[y, x + 1] = [*ESPECTRO[3][:3], 255] if d[y, x + 1] else a[y, x + 1]
            y -= 1; x += int(rng.choice([0, dx, dx, -dx]))
    ru = rng.random((H // 4 + 1, W // 4 + 1)).repeat(4, 0).repeat(4, 1)[:H, :W]
    quadros = []
    for k in range(N - 1):
        q = a.copy(); q[ru < suave(.72, 1, k / (N - 2)) * 1.05 - .02] = 0; quadros.append(Image.fromarray(q))
    return quadros + [Image.new("RGBA", (W, H))]


def sol_negro(N=16, T=96, seed=132):
    """disco sem luz com a coroa viva em volta; nasce de um ponto e termina implodindo"""
    rng = np.random.default_rng(seed); y, x = np.mgrid[0:T, 0:T] + .5; X, Y = x - T / 2, y - T / 2
    r, th = np.hypot(X, Y), np.arctan2(Y, X)
    ondas = [(int(k), rng.random() * 6.28, rng.choice([-1, 1])) for k in (5, 7, 11, 16, 23)]
    quadros = []
    for k in range(N - 1):
        t = k / (N - 2); R = T * .2 * (suave(0, .16, t + .05)) * (1 - .55 * suave(.88, 1, t))
        lingua = sum(np.sin(n * th + f + s * k * 1.15) / (1 + i * .5) for i, (n, f, s) in enumerate(ondas)) / 2.6
        L = T * (.075 + .075 * np.clip(lingua, -.4, 1.4)) * (1 + .9 * suave(.88, 1, t))
        fora = (r - R) / np.maximum(L, 1)
        c = np.where((r >= R) & (fora < 1), np.clip(1.02 - fora * .95, .05, 1), 0)
        im = np.asarray(pinta(c, COROA)).copy()
        im[r < R] = [10, 7, 12, 255]; im[(r < R) & (r > R - 1.6)] = [70, 26, 14, 255]
        quadros.append(Image.fromarray(im))
    return quadros + [Image.new("RGBA", (T, T))]


# Espadona (0.13.35)
_SOBE = {"raiz": {"position": [0, "math.lerp(-34.0, 0.0, math.min(1.0, query.life_time * 6.0))", 0]}}
EFEITOS["lapide"] = dict(quadros=lapide(), tam=(40, 60), dura=32, bones=[RAIZ] + [pe(f"p{i}", 24, 36, 40, 60, 0, (0, 0, z)) for i, z in enumerate((-2.4, 0, 2.4))], anim=_SOBE)
EFEITOS["sol_negro"] = dict(quadros=sol_negro(), tam=(96, 96), dura=48, bones=[RAIZ, pe("a", 92, 92, 96, 96, 0, (0, -46, 0)), pe("b", 78, 78, 96, 96, 90, (0, -39, 0))], anim={"raiz": {"scale": 1.0}})
_q = do_concept("espadona_ferro", 0, 74, gira=180, tinge=ACO); _T = _q[0].size
EFEITOS["muralha"] = dict(quadros=_q, tam=_T, dura=46, bones=[RAIZ] + [pe(f"p{i}", 38 * _T[0] / _T[1], 38 - abs(x) * .3, *_T, 0, (x, -3, abs(x) * .22)) for i, x in enumerate((-26, -13, 0, 13, 26))],
                          anim={"raiz": {"position": [0, "math.lerp(-30.0, 0.0, math.min(1.0, query.life_time * 7.0))", 0]}})
for _s, _p, _k in (("espectro", ESPECTRO, 134), ("coroa", COROA, 138)):
    EFEITOS[f"corte_{_s}"] = {**EFEITOS["corte"], "quadros": lua(pal=_p, seed=_k)}
    EFEITOS[f"onda_{_s}"] = {**EFEITOS["onda"], "quadros": onda(pal=_p, seed=_k + 1)}
    EFEITOS[f"fio_{_s}"] = {**EFEITOS["fio_ceu"], "quadros": lua(N=9, arco=190, seed=_k + 2, pal=_p, grosso=.26)}
    EFEITOS[f"pilar_{_s}"] = {**EFEITOS["pilar_ceu"], "quadros": coluna(pal=_p, seed=_k + 3)}


# Projéteis das armas de fogo (0.13.39): nascem na boca do cano e o próprio cliente os leva, a `voo` blocos por segundo, até `fendas:longe`
def projetil(N=7, W=24, H=64):
    """de baixo (cauda) para cima (ponta)"""
    y, x = np.mgrid[0:H, 0:W] + .5; u, f = np.abs(x / W - .5) * 2, (H - y) / H; quadros = []
    for k in range(N):          # virote de luz do Órgão: ponta de lança, haste e vitral na borda
        larg = np.where(f > .6, (1 - f) / .4 * .95, np.where(f > .52, .95, .2 + .2 * np.sin(f * 26 - k * 1.8) ** 2)); d = u / np.maximum(larg, .02)
        im = np.asarray(pinta(np.where((d < 1) & (f > .04), np.clip(1.08 - d * .6, .05, 1), 0), OURO)).copy()
        b = (d < 1) & (d > .7) & (f > .5); vidro = np.array([(214, 62, 72), (74, 128, 232), (122, 70, 200)], np.uint8)
        im[b, :3] = vidro[((f * 14 + k * .5).astype(int) % 3)[b]]; im = Image.fromarray(im)
        quadros.append(im)
    return quadros


VOO = {"virote": (62, 13, 40)}   # blocos/s, largura e comprimento em px
for _n, (_v, _l, _c) in VOO.items():
    _anda = f"query.life_time * {_v * 16}"
    EFEITOS[f"tiro_{_n}"] = dict(quadros=projetil(), laco=18, tam=(24, 64), dura=int(46 / _v * 20) + 3, longo=True, bones=[
        RAIZ, {"name": "deita", "parent": "raiz", "pivot": [0, 0, 0], "rotation": [90, 0, 0]}, {"name": "voa", "parent": "deita", "pivot": [0, 0, 0]}]
        + [pe(f"p{i}", _l, _c, 24, 64, i * 60, pai="voa") for i in range(3)],
        anim={"deita": {"rotation": ["query.property('fendas:inclina')", 0, 0]},
              "voa": {"position": [0, _anda, 0], "scale": f"{_anda} < query.property('fendas:longe') * 16.0 ? 1.0 : 0.0"}})

# Flecha Estelar: a estrela voa pela mira, cabeça na frente e cauda atrás (a "estrela" comum cai do céu e só serve com a posição no chão)
VOO["estrela"] = (70, 22, 66)
EFEITOS["tiro_estrela"] = dict(quadros=[cometa(seed=160 + i)[0].transpose(Image.FLIP_TOP_BOTTOM) for i in range(5)], laco=18, tam=(32, 96), dura=17, longo=True, bones=[
    RAIZ, {"name": "deita", "parent": "raiz", "pivot": [0, 0, 0], "rotation": [90, 0, 0]}, {"name": "voa", "parent": "deita", "pivot": [0, 0, 0]}]
    + [pe(f"p{i}", 22, 66, 32, 96, i * 60, pai="voa") for i in range(3)],
    anim={"deita": {"rotation": ["query.property('fendas:inclina')", 0, 0]},
          "voa": {"position": [0, "query.life_time * 1120", 0], "scale": "query.life_time * 1120 < query.property('fendas:longe') * 16.0 ? 1.0 : 0.0"}})


# ---------------- espada curta e machadinha (0.13.48, prefixo cur_) ----------------
CUR_XIS = h("ffffff fff0ea dfe6e8 c9505a 8a1a28 3a0a14")
CUR_REI = h("ffffff d8fdff 7ff3ff 28cfe8 1479a8 0c3658")


def cur_arma(nome):
    """o desenho da própria machadinha, numa tela quadrada; some só no último quadro"""
    im = Image.open(Path(__file__).resolve().parents[2] / f"art/armas/{nome}_frente.png").convert("RGBA")
    L = max(im.size)
    q = Image.new("RGBA", (L, L))
    q.paste(im, ((L - im.width) // 2, (L - im.height) // 2))
    return [q, Image.new("RGBA", (L, L))]


def cur_xis(N=20, T=96, seed=171):
    """o X que fica no ar (10 quadros, engrossando) e estoura no décimo"""
    rng = np.random.default_rng(seed)
    y, x = np.mgrid[0:T, 0:T] + .5
    X, Y = x - T / 2, y - T / 2
    u, v = (X + Y) / math.sqrt(2), (X - Y) / math.sqrt(2)
    R = np.hypot(X, Y)
    ru = rng.random((T // 2, T // 2)).repeat(2, 0).repeat(2, 1)
    ang, vel = rng.random(46) * 6.283, .35 + rng.random(46) * .65
    quadros = []
    for k in range(N - 1):
        t = max(0, k - 10) / 8
        larg = 1.6 + .22 * k if k < 10 else 9 * (1 - t) + .8
        c = np.zeros((T, T))
        for ao, de_lado in ((u, v), (v, u)):
            w = larg * np.clip(1 - (ao / (T * .64)) ** 2, 0, 1)
            d = np.abs(de_lado) / np.maximum(w, .01)
            pisca = (k < 10) & ((k + (ao // 9).astype(int)) % 4 == 0)          # o brilho corre pelo X enquanto espera
            c = np.maximum(c, np.where((d < 1) & (np.abs(ao) < T * .64), np.clip(np.where(pisca, .8 - d * .5, 1.02 - d * .62), .05, 1), 0))
        if k >= 10:
            c = np.where(ru < t * .9, 0, np.clip(c - t * .35, 0, 1))
            if k < 13:
                c = np.maximum(c, np.where(R < (14 - (k - 10) * 3.5) * (1 + .7 * (np.abs(np.cos(np.arctan2(Y, X) * 4)) ** 6)), 1, 0))
            for a, s in zip(ang, vel):
                r = 8 + s * 40 * (1 - (1 - t) ** 2)
                px, py = T / 2 + math.cos(a) * r, T / 2 + math.sin(a) * r
                c = np.maximum(c, np.where((np.abs(x - px) + np.abs(y - py)) < 3.2 * (1 - t) + .6, max(.08, .9 - t * .7), 0))
        quadros.append(pinta(c, CUR_XIS))
    return quadros + [Image.new("RGBA", (T, T))]


def cur_impacto(N=8, T=64, seed=172, pal=ACO):
    """estrela de pancada de desenho animado: pontas longas que abrem e ficam ocas"""
    rng = np.random.default_rng(seed)
    y, x = np.mgrid[0:T, 0:T] + .5
    X, Y = (x - T / 2) / (T / 2), (y - T / 2) / (T / 2)
    r, th = np.hypot(X, Y), (np.arctan2(Y, X) / (2 * np.pi)) % 1
    n = 11
    comp = .5 + .5 * rng.random(n)
    s = th * n
    i = s.astype(int) % n
    meio = 1 - np.abs(s % 1 - .5) * 2
    quadros = []
    for k in range(N - 1):
        t = k / (N - 2)
        fora = suave(-.45, .4, t) * (.22 + .78 * comp[i] * meio ** 2.4)
        dentro = fora * suave(.15, 1.1, t)
        c = np.where((r < fora) & (r >= dentro), np.clip(1.1 - r / np.maximum(fora, .01) * .55 - t * .45, .05, 1), 0)
        quadros.append(pinta(c, pal))
    return quadros + [Image.new("RGBA", (T, T))]


def cur_marca(N=6, W=24, H=32):
    """a marca do duelo: duas lâminas cruzadas sobre uma ponta virada para o rival; pulsa"""
    y, x = np.mgrid[0:H, 0:W] + .5
    X = x - W / 2
    quadros = []
    for k in range(N):
        pulso = math.sin(k / N * 2 * math.pi)
        seta = (y > 19) & (y < 30) & (np.abs(X) < (30 - y) * .75)
        cruz = np.zeros((H, W), bool)
        punho = np.zeros((H, W), bool)
        for s in (1, -1):
            u, v = X * s * .6 + (y - 10) * .8, X * s * .8 - (y - 10) * .6
            cruz |= (np.abs(v) < 1.7) & (u > -11) & (u < 9)
            punho |= (np.abs(u - 6) < 1.1) & (np.abs(v) < 4)
        c = np.where(cruz, .86 + .14 * pulso, 0)
        c = np.where(punho, .5, c)
        c = np.where(seta, np.where(np.abs(X) < 1.5, 1.0, .6 + .1 * pulso), c)
        quadros.append(pinta(np.clip(c, 0, 1), SANGUE))
    return quadros


def cur_fantasma(N=16, W=40, H=128, seed=173):
    """a lâmina inteira do Rei Partido, em cristal ciano: sobe a partir da emenda, segura e se estilhaça"""
    rng = np.random.default_rng(seed)
    y, x = np.mgrid[0:H, 0:W] + .5
    X, alt = x - W / 2, H - y                                             # 0 na guarda, H na ponta
    f = alt / H
    larg = np.where(f > .78, np.clip((1 - f) / .22, 0, 1) * 13, 13 - 2.5 * np.sin(np.clip(f / .78, 0, 1) * np.pi))
    larg = larg + ((alt.astype(int) // 5) % 3) * 1.1 * (f < .86)            # gume lascado de cristal
    d = np.abs(X) / np.maximum(larg, .1)
    emenda = np.abs(alt - 34 - 4 * np.sign(np.sin(X / 2.3))) < 1.6
    bloco = rng.random((H // 4, W // 4)).repeat(4, 0).repeat(4, 1)
    lascas = [(rng.uniform(15, 18) * rng.choice([-1, 1]), rng.uniform(20, 116), rng.uniform(1.5, 3)) for _ in range(12)]
    quadros = []
    for k in range(N - 1):
        t = k / (N - 2)
        nasce = suave(0, .3, t + .06)
        c = np.where(d < 1, np.where(d > .76, .78, np.where(np.abs(X) < 1.6, 1.0, np.where(X < 0, .62, .44))), 0)
        c = np.where((d < .7) & (((alt + np.abs(X) * 2).astype(int) % 23) < 2), .92, c)       # veios
        c = np.where((d < 1) & emenda, 1, c)
        c = np.where((d < 1) & (np.abs(alt - (H + 14) * suave(.25, .65, t)) < 5), 1, c)      # um reflexo sobe
        for lx, la, r in lascas:
            c = np.maximum(c, np.where(np.abs(X - lx) / r + np.abs(alt - la - 10 * t) / (r * 2.2) < 1, .8, 0))
        c = np.where(f > nasce, 0, c)
        c = np.where(bloco < suave(.66, 1, t) * 1.05, 0, c)
        quadros.append(pinta(c, CUR_REI))
    return quadros + [Image.new("RGBA", (W, H))]


def cur_corvo():
    """atlas 80x48: corpo visto de cima (0..32, cabeça no alto) e asa direita (32..80, raiz à esquerda)"""
    from PIL import ImageDraw
    esc, med, cla, luz, olho = "#170a2b", "#331663", "#5a2aa6", "#9450e8", "#f7e9ff"
    a = Image.new("RGBA", (80, 48))
    D = ImageDraw.Draw(a)
    D.polygon([(10, 30), (4, 47), (11, 41), (16, 47), (21, 41), (28, 47), (22, 30)], fill=med, outline=luz)  # cauda
    D.ellipse((8, 13, 23, 36), fill=esc, outline=cla)
    D.ellipse((10, 6, 21, 18), fill=med, outline=cla)
    D.polygon([(13, 7), (16, 0), (19, 7)], fill=cla, outline=luz)                                            # bico
    for ox in (12, 18): D.rectangle((ox, 10, ox + 1, 11), fill=olho)
    D.line((16, 17, 16, 33), fill=cla)
    asa = [(32, 12), (50, 4), (68, 6), (79, 11), (71, 16), (78, 22), (67, 23), (72, 31), (61, 28), (62, 37), (52, 30), (48, 40), (42, 31), (32, 34)]
    D.polygon(asa, fill=med, outline=esc)
    D.line(asa[:4], fill=luz, width=2)
    for px, py in ((71, 16), (67, 23), (61, 28), (52, 30), (42, 31)):
        D.line((36, 15, px, py), fill=esc)
        D.line((38, 14, px - 4, py - 4), fill=cla)
    return [a, a.copy(), Image.new("RGBA", (80, 48))]


for _m in ("madeira", "pedra", "cobre", "ferro", "ouro", "diamante", "netherite", "corvo"):
    _q = cur_arma("asa_corvo" if _m == "corvo" else f"machadinha_{_m}")
    _L = _q[0].width
    # rola == 0: girando no ar; rola != 0: parada, cravada no alvo
    EFEITOS[f"cur_machado_{_m}"] = dict(quadros=_q, tam=(_L, _L), dura=44,
        bones=[RAIZ, {"name": "tomba", "parent": "raiz", "pivot": [0, 0, 0], "rotation": [0, 0, 32]}, plano("gira", 24, _L, pai="tomba"),
               pe("presa", 20, 20, _L, _L, 90, (0, -10, 0))],
        anim={"gira": {"rotation": [0, "query.life_time * -1700", 0], "scale": "query.property('fendas:rola') == 0.0 ? 1.0 : 0.0"},
              "presa": {"rotation": [35, 0, 0], "scale": "query.property('fendas:rola') == 0.0 ? 0.0 : 1.0"}})
EFEITOS["cur_xis"] = dict(quadros=cur_xis(), tam=(96, 96), dura=20, bones=[RAIZ, pe("a", 58, 58, 96, 96, 0, (0, -29, 0))], anim={"raiz": {"scale": 1.0}})
EFEITOS["cur_impacto"] = dict(quadros=cur_impacto(), tam=(64, 64), dura=8, bones=[RAIZ, pe("a", 30, 30, 64, 64, 0, (0, -15, 0)), pe("b", 24, 24, 64, 64, 90, (0, -12, 0))],
                              anim={"raiz": {"scale": "math.lerp(0.6, 1.15, math.min(1.0, query.life_time * 6.0))"}})
EFEITOS["cur_marca"] = dict(quadros=cur_marca(), tam=(24, 32), dura=244, laco=9, bones=[RAIZ, pe("a", 9, 12, 24, 32, 0, (0, -4, 0)), pe("b", 9, 12, 24, 32, 90, (0, -4, 0))],
                            anim={"raiz": {"rotation": [0, "query.life_time * 130", 0], "position": [0, "math.sin(query.life_time * 260) * 1.2", 0]}})
# nasce em pé atrás do golpe e tomba para a frente entre 0,27 s e 0,40 s (112 px = 7 blocos)
EFEITOS["cur_fantasma"] = dict(quadros=cur_fantasma(), tam=(40, 128), dura=20,
    bones=[RAIZ, {"name": "tomba", "parent": "raiz", "pivot": [0, 18, 0]}, pe("a", 35, 112, 40, 128, 0, (0, 18, 0), pai="tomba"), pe("b", 35, 112, 40, 128, 90, (0, 18, 0), pai="tomba")],
    anim={"tomba": {"rotation": ["math.lerp(-16.0, 87.0, math.pow(math.clamp((query.life_time - 0.27) / 0.13, 0.0, 1.0), 2.0))", 0, 0]}})


def _asa_uv(s):
    """asa direita do corvo (s=1) e a espelhada"""
    return {"up": {"uv": [32 if s > 0 else 80, 48], "uv_size": [48 * s, -48]}}


EFEITOS["cur_corvo"] = dict(quadros=cur_corvo(), tam=(80, 48), dura=44, bones=[RAIZ,
    {"name": "corpo", "parent": "raiz", "pivot": [0, 0, 0], "cubes": [{"origin": [-8, 0, -12], "size": [16, 0, 24], "uv": {"up": {"uv": [32, 48], "uv_size": [-32, -48]}}}]},
    {"name": "perfil", "parent": "raiz", "pivot": [0, 0, 0], "rotation": [0, 0, 90], "cubes": [{"origin": [-5, 0, -12], "size": [10, 0, 24], "uv": {"up": {"uv": [32, 48], "uv_size": [-32, -48]}}}]}]
    + [{"name": n, "parent": "raiz", "pivot": [s * 3, 0, 0], "cubes": [{"origin": [3 if s > 0 else -23, 0.3, -10], "size": [20, 0, 20], "uv": _asa_uv(s)}]} for n, s in (("d", 1), ("e", -1))],
    anim={"d": {"rotation": [0, 0, "math.sin(query.life_time * 1300) * 40"]}, "e": {"rotation": [0, 0, "-math.sin(query.life_time * 1300) * 40"]}})
EFEITOS["cur_fio_corvo"] = {**EFEITOS["fio_ceu"], "quadros": lua(N=9, arco=190, seed=174, pal=TREVAS, grosso=.3)}


# Luvas de combate (0.13.48): impactos desenhados em aço e terra; o Pistão em latão, vapor branco e ciano
LATAO = h("fff8df ffe09a dca74a a8752c 6e4a20 3a2812")
VAPOR = h("ffffff eef6f8 d3e3e8 adc4cc 86a0aa 5f7780")
CIANO = h("ffffff dffcff 8ef2ff 35d6ee 1892b8 0e4f6e")


def luv_estouro(N=8, T=64, pal=ACO, seed=201, pontas=11):
    """impacto de soco de anime: clarão em estrela de pontas desiguais, anel que foge e estilhaços"""
    rng = np.random.default_rng(seed)
    y, x = np.mgrid[0:T, 0:T] + .5
    dx, dy = (x - T / 2) / (T / 2), (y - T / 2) / (T / 2)
    raio, ang = np.hypot(dx, dy), (np.arctan2(dy, dx) / (2 * np.pi)) % 1
    s = (ang * pontas + .35 * np.sin(ang * 2 * np.pi * 3)) % pontas
    i = s.astype(int) % pontas
    meio = np.abs(s % 1 - .5) * 2
    comp = .55 + .45 * rng.random(pontas)
    comp[rng.integers(0, pontas, 3)] = 1.0
    corta = np.kron(rng.random((T // 2, T // 2)), np.ones((2, 2)))
    quadros = []
    for k in range(N - 1):
        t = k / (N - 2)
        abre = .45 + .53 * suave(0, .4, t)
        oco = .82 * suave(.12, .8, t)
        ponta = comp[i] * abre
        dentro = (raio < .16 + ponta * np.clip(1 - meio * 1.35, 0, 1) ** 1.7) & (raio >= oco)
        c = np.where(dentro, np.clip(1.12 - raio * .75 - suave(.4, 1, t) * .45, .05, 1), 0)
        anel = (np.abs(raio - (.3 + .62 * suave(0, .8, t))) < .06 * (1 - t) + .012) & (corta > t * .8)
        c = np.where(anel, np.maximum(c, .8 - t * .4), c)
        c = np.where(corta < suave(.55, 1, t) * .95, 0, c)
        quadros.append(pinta(c, pal))
    return quadros + [Image.new("RGBA", (T, T))]


def luv_argola(N=9, T=96, pal=ACO, fio=None, seed=202):
    """anel de pressão visto de frente: abre, engrossa e se parte em arcos"""
    rng = np.random.default_rng(seed)
    y, x = np.mgrid[0:T, 0:T] + .5
    dx, dy = (x - T / 2) / (T / 2), (y - T / 2) / (T / 2)
    raio, ang = np.hypot(dx, dy), (np.arctan2(dy, dx) / (2 * np.pi)) % 1
    arco = rng.random(36)[(ang * 36).astype(int) % 36]
    ondula = .018 * np.sin(ang * 2 * np.pi * 9)
    quadros = []
    for k in range(N - 1):
        t = k / (N - 2)
        R = .35 + .6 * (1 - (1 - t) ** 2.2)
        larg = .15 * (1 - t) + .03
        d = R + ondula - raio
        vivo = (d >= 0) & (d < larg) & (arco > suave(.35, 1, t) * .9)
        im = np.asarray(pinta(np.where(vivo, np.clip(1.05 - d / larg * .65 - t * .25, .05, 1), 0), pal)).copy()
        if fio is not None:      # segundo anel, fino, por dentro
            f = (np.abs(raio - R * .68) < .022) & (arco > .25 + t * .6)
            im[f] = (*fio[2 if t < .5 else 3], 255)
        quadros.append(Image.fromarray(im))
    return quadros + [Image.new("RGBA", (T, T))]


def luv_nuvem(N=10, T=64, seed=203):
    """baforada de vapor: bolhas que incham, sobem e se desmancham, com contorno azulado"""
    rng = np.random.default_rng(seed)
    y, x = np.mgrid[0:T, 0:T] + .5
    bolhas = [(rng.uniform(-13, 13), rng.uniform(-9, 11), rng.uniform(7, 13)) for _ in range(9)]
    corta = np.kron(rng.random((T // 2, T // 2)), np.ones((2, 2)))
    quadros = []
    for k in range(N - 1):
        t = k / (N - 2)
        cresce_ = .5 + .65 * suave(0, .7, t)
        c = np.zeros((T, T))
        for bx, by, r in bolhas:
            cx, cy, R = T / 2 + bx * cresce_, T / 2 + by * cresce_ - 8 * t, r * cresce_ * (1 - .45 * suave(.6, 1, t))
            d = np.hypot(x - cx, y - cy) / R
            luz = np.hypot(x - cx + R * .25, y - cy + R * .35) / R
            c = np.where(d < 1, np.where(d > .82, .3, np.clip(1.08 - luz * .55, .4, 1)), c)
        c = np.where(corta < suave(.45, 1, t) * 1.02, 0, c)
        quadros.append(pinta(c, VAPOR))
    return quadros + [Image.new("RGBA", (T, T))]


def luv_roda(N=14, T=64, seed=204):
    """engrenagem de latão com o miolo ciano que cresce"""
    y, x = np.mgrid[0:T, 0:T] + .5
    dx, dy = x - T / 2, y - T / 2
    raio, ang = np.hypot(dx, dy), np.arctan2(dy, dx)
    quadros = []
    for k in range(N - 1):
        t = k / (N - 2)
        dente = np.where(((ang * 10 / (2 * np.pi)) % 1) < .55, 30.0, 24.0)
        furo = (raio > 13) & (raio < 19) & (np.abs(np.sin(ang * 3)) > .45)
        corpo = (raio < dente) & (raio > 9) & ~furo
        c = np.where(corpo, np.clip(.62 - dx / 90 - dy / 70 + np.where(np.abs(raio - 22) < 1.2, .3, 0), .1, 1), 0)
        c = np.where(corpo & (raio > dente - 1.6), .9, c)
        im = np.asarray(pinta(c, LATAO)).copy()
        miolo = 4 + 9 * suave(0, .9, t)
        brilho = np.asarray(pinta(np.where(raio < miolo, np.clip(1.15 - raio / miolo * .7, .1, 1), np.where((np.abs(raio - miolo - 4) < 1) & (((ang * 6 / np.pi + k) % 2) < 1), .55 * t + .1, 0)), CIANO))
        im[brilho[..., 3] > 0] = brilho[brilho[..., 3] > 0]
        quadros.append(Image.fromarray(im))
    return quadros + [Image.new("RGBA", (T, T))]


def luv_parede_pedra(N=10, W=80, H=48, seed=205):
    """crista da onda de tremor: dentes de rocha que rompem o chão e desabam, com poeira no pé"""
    rng = np.random.default_rng(seed)
    y, x = np.mgrid[0:H, 0:W] + .5
    alt = H - y
    nos = np.linspace(0, W, 12)
    picos = rng.uniform(.45, 1.0, 12) * np.sin(np.linspace(.35, np.pi - .35, 12))
    picos[1::2] *= .5
    perfil = np.interp(x, nos, picos) * (H - 4)
    bloco = np.kron(rng.random((H // 4, W // 4)), np.ones((4, 4)))
    grao = rng.random((H, W))
    pedra = np.array(h("c9b08a a08566 7a634b 564536 392d24"), np.uint8)
    quadros = []
    for k in range(N - 1):
        t = k / (N - 2)
        topo = perfil * suave(-.15, .28, t) * (1 - .7 * suave(.55, 1, t))
        d = topo - alt
        dentro = d > 0
        tom = np.clip((1.2 + (x % 13) / 6 + grao * 1.1 + (1 - alt / H)).astype(int), 0, 4)
        tom = np.where(d < 2.2, 0, tom)
        im = np.zeros((H, W, 4), np.uint8)
        im[..., :3] = pedra[tom]
        im[..., 3] = np.where(dentro & (bloco > suave(.55, 1, t) * 1.05), 255, 0)
        po = (alt < 9 + 7 * t + 3 * np.sin(x / 5 + k)) & (grao < .8 - t * .7)
        im[po] = (*TERRA[1 if t < .4 else 2], 255)
        im[im[..., 3] == 0] = 0
        quadros.append(Image.fromarray(im))
    return quadros + [Image.new("RGBA", (W, H))]


def luv_placas(N=10, W=128, H=24, seed=206):
    """cinta de placas de aço rebitadas, para o aro da couraça"""
    rng = np.random.default_rng(seed)
    y, x = np.mgrid[0:H, 0:W] + .5
    u = (x % 16) / 16
    borda = 4 + 7 * np.abs(u - .5)                                      # placas em ponta
    placa = (y > borda * .6) & (y < H - borda * .6) & (np.abs(u - .5) < .44)
    rebite = np.hypot((u - .5) * 16, y - H / 2) < 2
    corta = np.kron(rng.random((H // 4, W // 4)), np.ones((4, 4)))
    quadros = []
    for k in range(N - 1):
        t = k / (N - 2)
        brilho = np.exp(-(((x / W - t * 1.3) % 1) - .15) ** 2 / .004)     # um reflexo corre pelas placas
        c = np.where(placa, np.clip(.62 - (y - H / 2) / 55 + brilho * .45 - np.abs(u - .5) * .3, .12, 1), 0)
        c = np.where(placa & ((y < borda * .6 + 1.6) | rebite), .92, c)
        c = np.where(corta < suave(.6, 1, t) * 1.05, 0, c)
        quadros.append(pinta(c, ACO))
    return quadros + [Image.new("RGBA", (W, H))]


_frente = {"rotation": [0, 0, "query.property('fendas:rola')"], "scale": "math.lerp(0.6, 1.05, math.min(1.0, query.life_time * 7.0))"}
for _n, _p, _s in (("impacto", ACO, 201), ("impacto_vapor", CIANO, 211)):
    # duas estrelas cruzadas: a da frente para quem bate, a de lado para quem vê de fora
    EFEITOS[f"luv_{_n}"] = dict(quadros=luv_estouro(pal=_p, seed=_s), tam=(64, 64), dura=7, bones=[RAIZ, pe("a", 28, 28, 64, 64, 0, (0, -14, 0)), pe("b", 22, 22, 64, 64, 90, (0, -11, 0))], anim={"raiz": _frente})
for _n, _p, _f, _s in (("argola", ACO, None, 202), ("argola_vapor", LATAO, CIANO, 212)):
    EFEITOS[f"luv_{_n}"] = dict(quadros=luv_argola(pal=_p, fio=_f, seed=_s), tam=(96, 96), dura=9, bones=[RAIZ, pe("a", 44, 44, 96, 96, 0, (0, -22, 0))],
                                anim={"raiz": {"scale": "math.lerp(0.5, 1.1, math.min(1.0, query.life_time * 3.0))"}})
EFEITOS["luv_vapor"] = dict(quadros=luv_nuvem(), tam=(64, 64), dura=12, bones=[RAIZ] + [pe(f"p{i}", 24, 24, 64, 64, i * 60, (0, -12, 0)) for i in range(3)],
                            anim={"raiz": {"position": [0, "query.life_time * 12", 0]}})
EFEITOS["luv_jato_vapor"] = {**EFEITOS["jato"], "quadros": jato(pal=VAPOR, seed=207), "dura": 11}
EFEITOS["luv_engrenagem"] = dict(quadros=luv_roda(), tam=(64, 64), dura=22, bones=[RAIZ, {"name": "gira", "parent": "raiz", "pivot": [0, 0, 0]}, pe("a", 14, 14, 64, 64, 0, (0, -7, 0), pai="gira")],
                                 anim={"raiz": {"scale": "math.lerp(0.55, 1.1, math.min(1.0, query.life_time))"}, "gira": {"rotation": [0, 0, "query.life_time * query.life_time * 620"]}})
EFEITOS["luv_crista"] = dict(quadros=luv_parede_pedra(), tam=(80, 48), dura=11, bones=[RAIZ, pe("a", 46, 27, 80, 48, 0, (0, -1, 0)), pe("b", 34, 20, 80, 48, 0, (0, -1, -6), (-14, 0, 0))], anim={"raiz": {"scale": 1.0}})
EFEITOS["luv_ascende"] = {**EFEITOS["pilar_ceu"], "quadros": coluna(pal=ACO, seed=208)}
EFEITOS["luv_couraca"] = dict(quadros=luv_placas(), tam=(128, 24), dura=14, bones=[RAIZ, aro("a", 11, 6, 3, 128, 24, 8, "raiz"), aro("b", 12.5, 6, 12, 128, 24, 8, "raiz")],
                              anim={"raiz": {"scale": "math.lerp(1.5, 1.0, math.min(1.0, query.life_time * 6.0))"}, "a": giro(140), "b": giro(-140)})


# ---------------- Encantamentos (enc_): aura na lâmina, corte e impacto de cada um ----------------
# Tudo desenhado com formas num mapa de calor (sem ruído), 6 tons e contorno no tom mais escuro. Dura no máximo 0,6 s.
ARCANO = h("ffffff e6dcff b39cff 7f66f0 5238b8 24165e")
SOMBRA = h("f0dcff b77cf0 7a3ec0 4c2282 2a1048 12061f")
VERDE = h("f2ffe0 b4f48c 63d45a 2f9a48 1c6636 0d3520")
T1, T2, T3, T4, T5 = 1.0, .75, .6, .45, .28      # tons do mapa de calor, do branco ao escuro


class Tela:
    def __init__(self, w, h_):
        self.w, self.h = w, h_
        self.im = Image.new("L", (w, h_), 0)
        self.d = ImageDraw.Draw(self.im)
        self.cor = []                                    # camadas com outra paleta (trevo, moeda)

    def poli(self, pts, v): self.d.polygon([(round(x), round(y)) for x, y in pts], fill=int(v * 255))
    def linha(self, pts, v, g=1): self.d.line([(round(x), round(y)) for x, y in pts], fill=int(v * 255), width=g)
    def disco(self, x, y, r, v):
        if r >= .6: self.d.ellipse([round(x - r), round(y - r), round(x + r), round(y + r)], fill=int(v * 255))
    def oval(self, x, y, rx, ry, v): self.d.ellipse([round(x - rx), round(y - ry), round(x + rx), round(y + ry)], fill=int(v * 255))

    def losango(self, x, y, rx, ry, v): self.poli([(x, y - ry), (x + rx, y), (x, y + ry), (x - rx, y)], v)

    def estrela(self, x, y, r, v=T2):
        """brilho de quatro pontas"""
        if r < 1: return
        f = max(.6, r * .22)
        self.poli([(x, y - r), (x + f, y - f), (x + r, y), (x + f, y + f), (x, y + r), (x - f, y + f), (x - r, y), (x - f, y - f)], v)
        self.disco(x, y, f, T1)

    def rgba(self, pal, borda=True):
        c = np.asarray(self.im).astype(float) / 255
        if borda:
            m = c > 0
            viz = np.zeros_like(m)
            viz[1:] |= m[:-1]; viz[:-1] |= m[1:]; viz[:, 1:] |= m[:, :-1]; viz[:, :-1] |= m[:, 1:]
            c = np.where(viz & ~m, .08, c)
        out = pinta(c, pal)
        for t, p in self.cor: out.alpha_composite(t.rgba(p))
        return out


def _fecha(q, w, h_): return q + [Image.new("RGBA", (w, h_))]


def lingua(c, x, y, larg, alt, torce, v=T4):
    """língua de chama: base redonda em (x, y), ponta para cima, com três miolos cada vez mais claros"""
    for k, val in ((1, v), (.68, T3 if v < T3 else T2), (.4, T2), (.2, T1)):
        if k < .3 and alt < 9: continue
        a, l = alt * (.35 + .65 * k), larg * k
        c.poli([(x + torce, y - a), (x + l * .35 + torce * .3, y - a * .55), (x + l, y - a * .22), (x + l * .7, y + 1), (x, y + 2),
                (x - l * .7, y + 1), (x - l, y - a * .2), (x - l * .45 + torce * .5, y - a * .5)], val)


def trevo(c, x, y, r):
    t = Tela(c.w, c.h)
    for ax, ay in ((0, -1), (-1, 0), (1, 0), (0, 1)):
        t.disco(x + ax * r, y + ay * r, r * .85, T3); t.disco(x + ax * r * 1.1, y + ay * r * 1.1, r * .4, T2)
    t.disco(x, y, r * .5, T1)
    c.cor.append((t, VERDE))


def moeda(c, x, y, r, giro):
    rx = max(1, r * abs(math.cos(giro)))
    c.oval(x, y, rx, r, T3)
    if rx > 2: c.oval(x, y, rx - 1.5, r - 1.5, T2); c.linha([(x, y - r + 3), (x, y + r - 3)], T4)
    c.linha([(x - rx * .5, y - r * .6), (x - rx * .2, y - r * .8)], T1)


GLIFOS = (  # traços soltos em 5x7: nenhum caminho contínuo que pareça número
    ((0, 0, 0, 2), (0, 0, 2, 0), (4, 4, 4, 6), (2, 6, 4, 6), (2, 3, 2, 3)),
    ((0, 2, 2, 0), (2, 0, 4, 2), (0, 6, 2, 4), (2, 4, 4, 6)),
    ((2, 0, 2, 1), (0, 3, 1, 3), (3, 3, 4, 3), (2, 5, 2, 6), (2, 3, 2, 3)),
    ((0, 0, 4, 0), (2, 2, 2, 4), (0, 6, 1, 6), (3, 6, 4, 6)),
)


def glifo(c, x, y, i, v, s=1):
    for x0, y0, x1, y1 in GLIFOS[i % len(GLIFOS)]:
        c.linha([(x + (x0 - 2) * s, y + (y0 - 3) * s), (x + (x1 - 2) * s, y + (y1 - 3) * s)], v, max(1, round(s)))


def zigue(a, b, n, amp, rng):
    """pontos de um arco elétrico de a até b"""
    dx, dy = b[0] - a[0], b[1] - a[1]
    l = math.hypot(dx, dy) or 1
    out = [a]
    for i in range(1, n):
        d = amp * (1 if i % 2 else -1) * rng.uniform(.4, 1)
        out.append((a[0] + dx * i / n - dy / l * d, a[1] + dy * i / n + dx / l * d))
    return out + [b]


def raio_(c, pts, g=1):
    c.linha(pts, T4, g + 3); c.linha(pts, T3, g + 1); c.linha(pts, T1, max(1, g - 1))


def gota(c, x, y, r, cauda):
    """gota grossa: cabeça redonda embaixo, pescoço subindo"""
    c.linha([(x, y - r - cauda), (x, y - r)], T4, 1)
    c.poli([(x, y - r * 2.1), (x + r * .92, y - r * .4), (x - r * .92, y - r * .4)], T4)
    c.disco(x, y, r, T4); c.poli([(x, y - r * 1.6), (x + r * .6, y - r * .2), (x - r * .6, y - r * .2)], T3); c.disco(x, y, r * .72, T3); c.disco(x - r * .3, y - r * .2, r * .3, T1)


def cristal(c, x, y, alt, larg, ang):
    """lasca de gelo com face clara e face escura; base em (x, y)"""
    ux, uy = math.sin(ang), -math.cos(ang)
    px, py = -uy, ux
    ponta = (x + ux * alt, y + uy * alt)
    om = (x + ux * alt * .6, y + uy * alt * .6)
    e, d = (om[0] - px * larg, om[1] - py * larg), (om[0] + px * larg, om[1] + py * larg)
    be, bd = (x - px * larg * .5, y - py * larg * .5), (x + px * larg * .5, y + py * larg * .5)
    c.poli([be, e, ponta, (x, y)], T2); c.poli([(x, y), ponta, d, bd], T4); c.linha([(x, y), ponta], T1)


# ---- 1. aura: 24x64, de pé = da empunhadura (embaixo) até a ponta; 8 quadros que fecham o ciclo ----
def enc_aura(estilo, forte):
    W, H, N = 24, 64, 8
    q = []
    for k in range(N):
        f = k / N
        c = Tela(W, H)
        rng = np.random.default_rng(700 + k // 2)
        if estilo == "fogo":
            c.linha([(12, 60), (12, 12)], T5, 1)
            for i in range(5 if forte else 3):
                u = (f + i / (5 if forte else 3)) % 1
                t = math.sin(u * math.pi)
                lingua(c, 12 + (-1) ** i * (3 - 2 * u), 60 - u * 44, 1.5 + 3.6 * t, 6 + 12 * t * (1.25 if forte else 1), (-1) ** (i + k // 2) * 3)
        elif estilo == "sagrado":
            c.linha([(12, 62), (12, 4)], T2, 3); c.linha([(12, 60), (12, 6)], T1, 1)
            if forte: c.linha([(6, 54), (6, 18)], T3); c.linha([(18, 46), (18, 8)], T3); c.linha([(6, 40 - k * 2), (6, 34 - k * 2)], T1); c.linha([(18, 28 - k * 2), (18, 22 - k * 2)], T1)
            y = 60 - f * 54
            c.linha([(12, y + 7), (12, y - 3)], T2, 3); c.estrela(12, y, 6 if forte else 4)
            if forte: c.estrela(6, 14 + 4 * (k % 3), 3 - (k % 3))
        elif estilo == "arcano":
            c.linha([(12, 62), (12, 58)], T4)
            n = 4 if forte else 3
            acesa = int(f * (n + 1))
            for i in range(n):
                y = 53 - i * (13 if forte else 18)
                on = i < acesa
                glifo(c, 12, y, i, T1 if i == acesa - 1 else T2 if on else T4, 1.8 if on else 1.4)
                if i == acesa - 1:
                    for lado in (-1, 1): c.linha([(12 + lado * 7, y - 2), (12 + lado * 10, y - 4)], T3); c.linha([(12 + lado * 7, y + 2), (12 + lado * 10, y + 4)], T3)
        elif estilo == "veneno":
            c.linha([(12, 60), (12, 8)], T5, 1)
            for i in range(4 if forte else 2):
                u = (f + i / (4 if forte else 2)) % 1
                r = 2 + (2.2 if forte else 1.6) * min(1, u * 2.2) * (1 - .5 * max(0, u - .75) * 4)
                gota(c, 12 + (-1) ** i * 3, 14 + u * u * 44, r, 4 + u * 7)
        elif estilo == "gelo":
            g = min(1, (f * 1.6 + .25))
            c.linha([(12, 60), (12, 20)], T3, 1)
            for i, (dx, alt, ang) in enumerate(((0, 17, 0), (-2, 11, -.75), (2, 11, .75)) + (((-3, 8, -1.6), (3, 8, 1.6)) if forte else ())):
                cristal(c, 12 + dx, 21 + abs(dx), alt * g, 1.6 + 1.1 * g, ang)
            for i, y in enumerate((50, 38) if not forte else (54, 44, 34)):
                cristal(c, 12, y, 3 + 4 * ((f + i * .4) % 1), 1.6, (-1) ** i * 1.0)
            if k % 4 == 0: c.estrela(12, 6, 4)
        elif estilo == "raio":
            a = zigue((12, 60), (12, 4), 9, 6 if forte else 4.5, rng) if k % 2 == 0 else zigue((12, 60), (12, 4), 7, 3, np.random.default_rng(800 + k))
            raio_(c, a)
            if forte: raio_(c, zigue((12, 58), (12, 6), 6, 9, np.random.default_rng(900 + k)), 0)
            c.disco(12, 60, 2, T2); c.estrela(12, 5, 5 if k % 2 == 0 else 3)
        elif estilo == "agua":
            voltas = 2.2
            for faixa_, val in ((0, None),) + (((math.pi, None),) if forte else ()):
                pts = [(12 + 8 * math.sin(i / 40 * voltas * 6.283 - f * 6.283 + faixa_), 60 - i * 1.35, math.cos(i / 40 * voltas * 6.283 - f * 6.283 + faixa_)) for i in range(41)]
                for (x0, y0, z0), (x1, y1, z1) in zip(pts, pts[1:]):
                    frente = z0 > 0
                    c.linha([(x0, y0), (x1, y1)], T3 if frente else T5, 3 if frente else 2)
                    if frente and z0 > .6: c.linha([(x0, y0 - 1), (x1, y1 - 1)], T1)
            gota(c, 12 + 6 * math.cos(f * 6.283), 10 + f * 10, 2, 4)
        elif estilo == "sombra":
            cy = 17
            for i in range(10 if forte else 6):
                u = (f * 1.0 + i * .37) % 1
                a = i * 2.4 + u * 1.6
                r0, r1 = 17 * (1 - u) + 4, 17 * (1 - u) + 9
                c.linha([(12 + math.cos(a) * r0 * .65, cy + math.sin(a) * r0), (12 + math.cos(a) * r1 * .65, cy + math.sin(a) * r1)], T3 if u > .5 else T4, 1)
            R = (8 if forte else 6) + math.sin(f * 6.283)
            c.disco(12, cy, R, T3); c.disco(12, cy, R - 1.5, T5); c.disco(12, cy, R - 4, .1)
            c.linha([(12, 60), (11, 46), (13, 38), (12, cy + R)], T4, 2)
        elif estilo == "vento":
            for i in range(3 if forte else 2):
                u = (f + i / (3 if forte else 2)) % 1
                y, rx = 54 - u * 44, 4 + 6 * math.sin(u * math.pi)
                ini = f * 360 * 2 + i * 120
                for a0, a1, val in ((0, 90, T5), (90, 170, T3), (170, 215, T1)):
                    pts = [(12 + rx * math.cos(math.radians(ini + a)), y + 3.5 * math.sin(math.radians(ini + a)) - (a / 360) * 7) for a in range(a0, a1 + 1, 15)]
                    c.linha(pts, val, 2 if val >= T3 else 1)
        elif estilo == "sorte":
            for i in range(3 if forte else 2):
                u = (f + i / (3 if forte else 2)) % 1
                x, y = 12 + 7 * math.sin(u * 6.283 + i * 2), 56 - u * 46
                if i % 2: trevo(c, x, y, 2.6 if forte else 2.1)
                else: moeda(c, x, y, 4.5 if forte else 3.6, f * 6.283)
            c.estrela(12 - 5 * math.cos(f * 6.283), 10 + 40 * ((f + .5) % 1), 3 if k % 2 else 2, T3)
        q.append(c.rgba(PAL_ENC[estilo]))
    return _fecha(q, W, H)


# ---- 2. corte: meia-lua fina com o material do encantamento; o alto da textura é a frente ----
def enc_corte(estilo, T=112, N=8):
    cx = cy = T / 2
    pt = lambda ang, r: (cx + math.cos(math.radians(ang)) * r, cy - math.sin(math.radians(ang)) * r)
    q = []
    for k in range(N):
        t = k / (N - 1)
        c = Tela(T, T)
        rng = np.random.default_rng(1100 + k)
        # o corte vai de -5 (direita) a 185 graus (esquerda): a frente corre, a cauda alcança
        a1 = -5 + 190 * min(1, .38 + t * 1.5)
        a0 = -5 + 190 * max(0, t - .3) * 1.25
        vida = 1 - max(0, t - .55) * 1.8
        u = lambda a: (a - a0) / max(1, a1 - a0)          # 0 na cauda, 1 na frente

        def lamina(rf, grosso, val, passo=4):
            angs = [a0 + (a1 - a0) * i / 30 for i in range(31)]
            c.poli([pt(a, rf) for a in angs] + [pt(a, rf - grosso * vida * math.sin(min(1, u(a)) * math.pi * .86) ** .8) for a in reversed(angs)], val)

        def em(passo, desloca=0):
            """pontos fixos do arco já desenhados neste quadro, com o tamanho de cada um"""
            for i in range(int(185 / passo) + 1):
                a = i * passo + desloca
                if a0 + 4 <= a <= a1 - 3: yield i, a, max(0, min(1, .35 + .75 * u(a))) * vida

        if estilo == "fogo":
            lamina(45, 11, T4); lamina(45, 7, T3); lamina(45.5, 3, T1)
            for i, a, s in em(17, 6):
                b, ponta = pt(a, 44), pt(a - 13, 44 + 13 * s)        # a chama fica para trás do golpe
                for k_, val in ((1, T4), (.65, T3), (.35, T2)):
                    m = pt(a - 3, 44 + 13 * s * k_ * .75)
                    c.poli([pt(a + 6 * k_, 43), m, (b[0] + (ponta[0] - b[0]) * k_, b[1] + (ponta[1] - b[1]) * k_), pt(a - 6 * k_, 43)], val)
        elif estilo == "sagrado":
            lamina(46, 4, T2); lamina(46, 1.8, T1); lamina(38, 2, T3)
            for i, a, s in em(38, 25):
                c.estrela(*pt(a, 46), 9 * s)
        elif estilo == "arcano":
            lamina(46.5, 3.5, T2); lamina(33, 1.8, T4)
            for i, a, s in em(27, 14):
                x, y = pt(a, 39.5)
                glifo(c, x, y, i, T1 if u(a) > .6 else T2 if u(a) > .3 else T4, 1.6)
            for i, a, s in em(27, 28): c.losango(*pt(a, 52), 2 * s, 3.5 * s, T3)
        elif estilo == "veneno":
            lamina(44, 8, T4); lamina(44.5, 4, T3); lamina(45, 1.5, T1)
            for i, a, s in em(29, 12):
                r = 46 + (5 + (i % 2) * 2.5) * min(1, t * 1.8)
                c.linha([pt(a, 43), pt(a, r)], T4, max(1, round(3 * s)))
                x, y = pt(a, r); c.disco(x, y, 4.2 * s, T4); c.disco(x, y, 2.8 * s, T3); c.disco(x - 1, y - 1, 1.1 * s, T1)
        elif estilo == "gelo":
            lamina(43, 8, T3); lamina(43.5, 3.5, T2); lamina(44, 1.4, T1)
            for i, a, s in em(15, 8):
                alt = (12 if i % 2 == 0 else 7) * s
                c.poli([pt(a + 4.5, 42), pt(a - 3, 42 + alt), pt(a - 1, 42)], T2)
                c.poli([pt(a - 1, 42), pt(a - 3, 42 + alt), pt(a - 5, 42)], T4)
            for i, a, s in em(31, 20): c.estrela(*pt(a, 31), 4.5 * s, T3)
        elif estilo == "raio":
            for amp, g, rr in ((5, 1, 45), (3.5, 0, 36)):
                angs = [a0 + (a1 - a0) * i / 12 for i in range(13)]
                pts = [pt(a, rr + (amp if i % 2 else -amp) * rng.uniform(.3, 1) * (i not in (0, 12))) for i, a in enumerate(angs)]
                if vida > .35 or g: raio_(c, pts, g if vida > .5 else 0)
                for j in (3, 8):
                    if vida > .3: raio_(c, zigue(pts[j], pt(angs[j] - 14, rr + 11 * vida * (1 if g else -1)), 3, 3, rng), 0)
        elif estilo == "agua":
            for rr, fase, val, g in ((45, 0, T3, 5), (39, 2.6, T4, 3)):
                pts = [pt(a, rr + 3.2 * math.sin(a / 11 + fase - k * 1.1)) for a in np.linspace(a0, a1, 40)]
                g2 = max(1, round(g * vida))
                c.linha(pts, val, g2)
                if rr == 45: c.linha(pts[12:], T1)
            for i, a, s in em(33, 18):
                x, y = pt(a - 6, 51 + 3 * t); c.disco(x, y, 3 * s, T3); c.disco(x - 1, y - 1, 1 * s, T1)
        elif estilo == "sombra":
            lamina(47, 17, T3); lamina(45.5, 14, T5); lamina(43, 9, .1); lamina(47, 1.6, T2)
            for i, a, s in em(34, 17):
                raiz = pt(a, 36)
                pts = zigue(raiz, pt(a - 9, 36 - 17 * s), 3, 3.5, np.random.default_rng(40 + i))
                c.linha(pts, T3, 2); c.linha(pts[:2], T2)
            for i, a, s in em(23, 9):
                r = 26 - 10 * t
                c.linha([pt(a, r), pt(a, r + 4)], T4, 1)
        elif estilo == "vento":
            for rr, atras, val, g in ((47, 0, T1, 1), (39, 22, T3, 2), (31, 44, T4, 1)):
                fim = a1 - atras
                if fim - a0 < 8: continue
                pts = [pt(a, rr) for a in np.linspace(a0 + atras * .4, fim, 26)]
                c.linha(pts, val, g)
                # a ponta enrola em espiral
                cxx, cyy = pt(fim, rr - 4)
                volta = [(cxx + math.cos(math.radians(fim + j * 24)) * 4 * (1 - j / 13) * vida, cyy - math.sin(math.radians(fim + j * 24)) * 4 * (1 - j / 13) * vida) for j in range(12)]
                c.linha(volta, val, 1)
        elif estilo == "sorte":
            lamina(45, 3.5, T3); lamina(45, 1.4, T1)
            for i, a, s in em(31, 13):
                x, y = pt(a - 3, 45 + 4 * ((i % 2) * 2 - 1) * t)
                if i % 2: trevo(c, x, y, 3.2 * s)
                else: moeda(c, x, y, 7.5 * s, t * 2 + i * .4)
            for i, a, s in em(31, 29): c.estrela(*pt(a, 51), 4 * s, T2)
        q.append(c.rgba(PAL_ENC[estilo]))
    return _fecha(q, T, T)


# ---- 3. impacto: N quadros, abre depressa e se desfaz ----
def _abre(t): return 1 - (1 - min(1, t * 1.7)) ** 2.2
def _some(t): return 1 - max(0, t - .5) * 1.7


def enc_hit(estilo, forte, N=9):
    W, H = {"fogo": (48, 80), "sagrado": (32, 96), "sombra": (128, 64), "vento": (128, 64)}.get(estilo, (64, 64))
    q = []
    for k in range(N):
        t = k / (N - 1)
        g, s = _abre(t), _some(t)
        c = Tela(W, H)
        rng = np.random.default_rng(1300 + k // 2)
        cx, cy = W / 2, H / 2
        if estilo == "fogo":
            base = H - 8 - 10 * max(0, t - .5)
            if k < 2: c.estrela(cx, H - 22, 18 if forte else 13)
            for i, (dx, alt, larg, atr) in enumerate(((0, 62, 13, 0), (-11, 40, 8, .08), (11, 46, 8, .14)) + (((-17, 24, 5, .2), (17, 28, 5, .05)) if forte else ())):
                v = max(0, _abre(max(0, t - atr) + .12))
                if s > 0: lingua(c, cx + dx, base - (i % 2) * 3, larg * s * (.75 + .25 * v) * (1 if forte else .85), alt * v * (.55 + .45 * s) * (1 if forte else .85), 4 * math.sin(k * 1.9 + i * 2))
            for i in range(9 if forte else 4):
                x = cx + math.sin(i * 2.7) * (8 + 14 * g)
                y = base - 14 - (t * 58 + i * 7) % 52
                c.losango(x, y, 2 * s, 4 * s, T2 if i % 2 else T3)
        elif estilo == "sagrado":
            alto = min(1, (t + .14) * 3.2)                         # a coluna cai de cima
            larg = (9 if forte else 6) * (1 if t < .45 else max(0, 1 - (t - .45) * 1.9))
            fundo = (H - 8) * alto
            if larg > .5:
                for m, val in ((1, T4), (.66, T3), (.4, T2), (.16, T1)):
                    c.poli([(cx - larg * m * .5, 0), (cx + larg * m * .5, 0), (cx + larg * m, fundo), (cx - larg * m, fundo)], val)
            for dx in ((-12, 12) if forte else (-10,)):
                y0 = ((t * 90 + dx * 3) % 60)
                if s > .2: c.linha([(cx + dx, y0), (cx + dx, min(H - 8, y0 + 18 * s))], T3)
            if alto >= 1:
                rx = 7 + 8 * g
                if s > 0:
                    c.d.ellipse([round(cx - rx), H - 14, round(cx + rx), H - 3], outline=int(T2 * 255), width=2)
                    c.estrela(cx, H - 9, (11 if forte else 8) * s)
            if forte and .15 < t < .8: c.estrela(cx, H * .42 + 12 * t, 11 * s)
        elif estilo == "arcano":
            if t < .45: c.estrela(cx, cy, (22 if forte else 15) * (1 - t))
            r = 8 + 19 * g
            for i in range(6 if forte else 4):
                a = i * 6.283 / (6 if forte else 4) + .6
                x, y = cx + math.cos(a) * r, cy + math.sin(a) * r + 6 * t * t
                if t < .72:
                    # estilhaço: a placa de runa se parte em cunhas com o glifo dentro
                    forma = (((-.5, -1.25), (.9, -.45), (.15, .15), (.45, 1.1), (-.85, .55)), ((0, -1.3), (.75, .9), (.1, .45), (-.65, .8)), ((-.95, -.7), (.95, -.95), (.5, .2), (-.3, 1.15)))[i % 3]
                    gira = i * 1.7 + t * 2.5
                    for m, val in ((10, T2), (8, T5)):
                        c.poli([(x + (px * math.cos(gira) - py * math.sin(gira)) * m * s, y + (px * math.sin(gira) + py * math.cos(gira)) * m * s) for px, py in forma], val)
                    if s > .6: glifo(c, x, y - 1, i, T1)
                for j in (-1, 1):
                    b = a + j * .5
                    r2 = r * (.55 + .2 * j)
                    if s > 0: c.poli([(cx + math.cos(b) * r2, cy + math.sin(b) * r2), (cx + math.cos(b + .13) * (r2 + 7 * s), cy + math.sin(b + .13) * (r2 + 7 * s)), (cx + math.cos(b - .13) * (r2 + 5 * s), cy + math.sin(b - .13) * (r2 + 5 * s))], T2)
        elif estilo == "veneno":
            if t < .5:
                R = (13 if forte else 9) * (g * .8 + .4) * (1 - t)
                c.poli([(cx + math.cos(i * .524) * R * (1.7 if i % 2 == 0 else .8), cy + math.sin(i * .524) * R * (1.7 if i % 2 == 0 else .8)) for i in range(12)], T4)
                c.disco(cx, cy, R * .7, T3); c.disco(cx, cy, R * .35, T1)
            for i in range(7 if forte else 4):
                a = i * 6.283 / (7 if forte else 4) - 1.2
                r = 7 + 19 * g
                x, y = cx + math.cos(a) * r, cy + math.sin(a) * r * .7 + 20 * t * t
                if s > 0: gota(c, x, y, (5.2 if i % 2 == 0 else 3.6) * s * (1 if forte else .9), (6 + 10 * t) * s)
        elif estilo == "gelo":
            sobe = min(1, (t + .16) * 2.6)
            quebra = max(0, t - .62) * 2.6
            base = H - 6
            for i, (dx, alt, ang) in enumerate(((-3, 44, -.08), (12, 30, .42), (-16, 27, -.5), (6, 22, .12)) + (((22, 20, .85), (-25, 18, -.95), (-9, 33, -.22)) if forte else ())):
                if quebra < .2: cristal(c, cx + dx, base, alt * sobe, 4.2 if alt > 25 else 3.2, ang)
                elif quebra < 1:
                    for j in range(3):
                        u = .25 + j * .28
                        x = cx + dx + math.sin(ang) * alt * u + (i % 3 - 1) * 9 * quebra
                        y = base - math.cos(ang) * alt * u + 12 * quebra * (j + 1) * .5
                        cristal(c, x, min(H - 4, y), 9 * (1 - quebra), 3 * (1 - quebra), ang + (j - 1) * 1.3 * quebra)
            if s > 0: c.linha([(cx - 24 * g, base + 2), (cx - 8, base), (cx + 8, base + 3), (cx + 24 * g, base + 1)], T3, 2)
            if .1 < t < .5: c.estrela(cx - 14, 18, 7); c.estrela(cx + 17, 27, 5)
        elif estilo == "raio":
            if t < .3: c.estrela(cx, cy, 24 if forte else 17)
            r = 14 + 14 * g
            n = 6 if forte else 4
            for i in range(n):
                a = i * 6.283 / n + (k // 2) * .7
                p0 = (cx + math.cos(a) * r * .25 * (1 + t), cy + math.sin(a) * r * .25 * (1 + t))
                p1 = (cx + math.cos(a + .3) * r, cy + math.sin(a + .3) * r)
                if s > .15: raio_(c, zigue(p0, p1, 4, 5 * s, rng), 1 if s > .7 else 0)
                if forte and s > .5: raio_(c, zigue(p1, (cx + math.cos(a + 1.15) * r * .8, cy + math.sin(a + 1.15) * r * .8), 3, 4, rng), 0)
            if t >= .3 and s > 0: c.disco(cx, cy, 4 * s, T2); c.disco(cx, cy, 2 * s, T1)
        elif estilo == "agua":
            base = cy + 15
            if s > 0:
                rx = 7 + 20 * g
                c.d.arc([round(cx - rx), round(base - rx * .3), round(cx + rx), round(base + rx * .3)], 10, 170, fill=int(T2 * 255), width=2)
                c.d.arc([round(cx - rx), round(base - rx * .3), round(cx + rx), round(base + rx * .3)], 200, 340, fill=int(T4 * 255), width=1)
                # fitas que saltam do ponto do golpe e caem em arco, cada uma de um tamanho
                jorros = ((-1, 27, 30, 5), (1, 20, 22, 4), (-1, 14, 13, 3), (1, 29, 12, 4)) + (((1, 8, 34, 4), (-1, 30, 17, 3), (1, 18, 8, 3)) if forte else ())
                fim = min(1, t * 1.7 + .22)
                for i, (lado, dist, alt, gr) in enumerate(jorros):
                    ini = max(0, t * 1.5 - .35)
                    if fim - ini < .05: continue
                    pts = [(cx + lado * dist * u, base - 5 - 4 * alt * u * (1 - u * .75) + 3 * u) for u in np.linspace(ini, fim, 16)]
                    w = max(1, round(gr * s))
                    c.linha(pts, T4, w + 1); c.linha(pts[5:], T3, w); c.linha(pts[9:], T2, max(1, w - 2))
                    gota(c, pts[-1][0] + lado * 2, pts[-1][1] + 1, max(1, gr * .65 * s), 4 * s)
                if t < .35: c.disco(cx, base - 6, 9 * (1 - t), T3); c.disco(cx, base - 7, 5 * (1 - t), T1)
        elif estilo == "sombra":
            # metade esquerda: rachaduras no chão; metade direita: o peso que puxa a poeira para dentro
            if s > 0:
                for i in range(7 if forte else 5):
                    a = i * 6.283 / (7 if forte else 5) + .3
                    r = 30 * min(1, (t + .2) * 2.6) * (1 if i % 2 else .75)
                    r0 = 30 * max(0, t - .6) * 1.8
                    if r > r0 + 3:
                        rg = np.random.default_rng(1400 + i)
                        pts = zigue((32 + math.cos(a) * r0, 32 + math.sin(a) * r0), (32 + math.cos(a) * r, 32 + math.sin(a) * r), 4, 4.5, rg)
                        c.linha(pts, T3, 4); c.linha(pts[:3], T4, 6); c.linha(pts, .1, 2); c.linha(pts[:2], T2, 1)
                        c.linha(zigue(pts[2], (pts[2][0] + math.cos(a + 1) * 9 * s, pts[2][1] + math.sin(a + 1) * 9 * s), 3, 2, rg), T3, 2)
                c.disco(32, 32, 10 * s, T4); c.disco(32, 32, 7 * s, .1)
            R = (18 if forte else 14) * math.sin(min(1, t + .25) * math.pi) ** .6
            for i in range(12 if forte else 8):
                a = i * 6.283 / (12 if forte else 8) + .2 * (i % 3)
                u = min(1, t * 1.4 + (i % 4) * .07)
                r0 = 30 * (1 - u) + R
                if u < 1:
                    x, y = 96 + math.cos(a) * r0, 32 + math.sin(a) * r0
                    r1 = min(31, r0 + 12 * (1 - u) + 3)
                    c.poli([(96 + math.cos(a) * r1, 32 + math.sin(a) * r1), (x - math.sin(a) * 2.2, y + math.cos(a) * 2.2), (x + math.sin(a) * 2.2, y - math.cos(a) * 2.2)], T4)
                    c.losango(x, y, 4.6 * (1 - u * .4), 3.8 * (1 - u * .4), T3 if i % 2 else T4); c.linha([(x - 2, y - 1), (x, y - 3)], T2)
            c.disco(96, 32, R, T2); c.disco(96, 32, R - 1.5, T4); c.disco(96, 32, R - 4, T5); c.disco(96, 32, R - 6.5, .1)
            if t < .3: c.linha([(96 - R - 5, 32), (96 + R + 5, 32)], T2, 1)
        elif estilo == "vento":
            # metade esquerda: o anel de pressão visto de frente; metade direita: espirais no sentido do empurrão (para cima)
            r = 10 + 20 * g
            if s > .05:
                for i in range(3):
                    a0 = i * 120 + t * 200
                    for rr, larg, val in ((r, 7 if forte else 5, T3), (r - 1, 3, T1)):
                        fora = [(32 + math.cos(math.radians(a0 + j * 5)) * rr, 32 + math.sin(math.radians(a0 + j * 5)) * rr) for j in range(21)]
                        dentro = [(32 + math.cos(math.radians(a0 + j * 5)) * (rr - larg * s * j / 20), 32 + math.sin(math.radians(a0 + j * 5)) * (rr - larg * s * j / 20)) for j in range(20, -1, -1)]
                        c.poli(fora + dentro, val)
                    c.d.arc([round(32 - r * .62), round(32 - r * .62), round(32 + r * .62), round(32 + r * .62)], a0 + 60, a0 + 60 + 70 * s, fill=int(T4 * 255), width=2)
            topo = 50 - 46 * min(1, t * 1.6 + .2)
            if s > 0:
                for fase, val, gr in ((0, T2, 3), (math.pi, T4, 2)) + (((math.pi / 2, T3, 2),) if forte else ()):
                    pts = [(96 + math.sin(j / 4.2 + fase + k * 1.2) * (7 + 14 * j / 30), topo + j * 1.7 * s) for j in range(31)]
                    c.linha(pts[:12], T1, gr); c.linha(pts[11:22], val, max(1, gr - 1)); c.linha(pts[21:], T4, 1)
        elif estilo == "sorte":
            if t < .4: c.estrela(cx, cy, 18 * (1 - t))
            n = 7 if forte else 4
            for i in range(n):
                a = i * 6.283 / n - 1.4
                r = 6 + 20 * g
                x, y = cx + math.cos(a) * r, cy + math.sin(a) * r * .75 - 10 * math.sin(t * math.pi) + 16 * t * t
                if s > 0:
                    if i % 2: trevo(c, x, y, 3.3 * s)
                    else: moeda(c, x, y, 6 * s, t * 7 + i)
                    if i % 3 == 0: c.estrela(x + 7, y - 7, 4 * s, T3)
        q.append(c.rgba(PAL_ENC[estilo]))
    return _fecha(q, W, H)


def enc_brilho(N=7):
    """Julgamento em quem não é morto-vivo: só um brilho pequeno"""
    q = []
    for k in range(N):
        c = Tela(32, 32)
        r = (6, 13, 14, 11, 8, 5, 3)[k]
        c.estrela(16, 16, r)
        if 1 <= k <= 4: c.estrela(25, 8, 5 - k); c.estrela(7, 23, k)
        q.append(c.rgba(OURO))
    return _fecha(q, 32, 32)


def enc_patas(N=10):
    """aranha desenhada sobre o artrópode: as patas cravam uma a uma em volta e encolhem"""
    q = []
    for k in range(N):
        t = k / (N - 1)
        g, s = min(1, (t + .14) * 2.4), _some(t)
        c = Tela(64, 64)
        if s > 0:
            for lado in (-1, 1):
                for i, (ja, pa) in enumerate((((10, -18), (20, -28)), ((17, -9), (29, -7)), ((18, 3), (27, 17)), ((10, 13), (16, 29)))):
                    u = max(0, min(1, g * 1.5 - i * .14))
                    if not u: continue
                    o, j, p = (32 + lado * 4, 31 + i * 2), (32 + lado * ja[0] * u, 32 + ja[1] * u), (32 + lado * pa[0] * u, 32 + pa[1] * u)
                    c.linha([o, j], T4, max(1, round(4 * s))); c.linha([j, p], T3, max(1, round(3 * s)))
                    c.disco(*j, 2.2 * s, T2); c.linha([o, j], T3, 1)
                    c.poli([(p[0] - 2, p[1] - 1), (p[0] + 2, p[1] - 1), (p[0], p[1] + 4 * s)], T1)
            c.oval(32, 36, 7 * s, 9 * s, T4); c.disco(32, 27, 5 * s, T3); c.oval(32, 37, 4 * s, 6 * s, T5)
            c.disco(29, 26, 1.3 * s, T1); c.disco(35, 26, 1.3 * s, T1)
        q.append(c.rgba(VENENO))
    return _fecha(q, 64, 64)


def enc_morte(N=10):
    """Pilhagem: o inimigo cai e vem um lampejo dourado com moedas subindo"""
    q = []
    for k in range(N):
        t = k / (N - 1)
        g, s = _abre(t), _some(t)
        c = Tela(64, 64)
        if t < .7:
            r = 30 * min(1, (t + .2) * 2) * (1 - max(0, t - .4) * 2.2)
            for i in range(8):
                a = i * .785 + t * .8
                rr = r * (1 if i % 2 == 0 else .62)
                if rr > 3: c.poli([(32 + math.cos(a - .16) * 4, 40 + math.sin(a - .16) * 4), (32 + math.cos(a) * rr, 40 + math.sin(a) * rr * .8), (32 + math.cos(a + .16) * 4, 40 + math.sin(a + .16) * 4)], T3)
            c.disco(32, 40, r * .3, T2); c.disco(32, 40, r * .18, T1)
        if s > 0:
            for i, dx in enumerate((-18, -6, 8, 19)):
                y = 44 - (30 + (i % 2) * 8) * g + 10 * t * t
                if i == 1: trevo(c, 32 + dx, y, 3.6 * s)
                else: moeda(c, 32 + dx * (.5 + g * .5), y, 6.5 * s, t * 8 + i)
            c.estrela(10, 14, 6 * s, T2); c.estrela(52, 9, 5 * s, T2)
        q.append(c.rgba(OURO))
    return _fecha(q, 64, 64)


ENC = ("fogo", "sagrado", "arcano", "veneno", "gelo", "raio", "agua", "sombra", "vento", "sorte")
PAL_ENC = dict(zip(ENC, (BRASA, OURO, ARCANO, VENENO, GELO, RAIO, MAR, SOMBRA, VENTO, OURO)))


def _cruz(larg, alt, W, H, y, n=2, pai="raiz"):
    return [pe(f"p{i}", larg, alt, W, H, i * 180 // n, (0, y, 0), pai=pai) for i in range(n)]


def _meio(nome, larg, alt, y, u, W, H, giro_y, pai):
    """placa em pé que usa um pedaço da folha (a partir da coluna u)"""
    return {"name": nome, "parent": pai, "pivot": [0, 0, 0], "rotation": [0, giro_y, 0],
            "cubes": [{"origin": [-larg / 2, y, 0], "size": [larg, alt, 0], "uv": {"north": {"uv": [u, 0], "uv_size": [W, H]}}}]}


for _e in ENC:
    # aura: o comprimento é 1 bloco x `fendas:tam`; o script leva a entidade junto da lâmina e a inclina com `fendas:inclina`
    for _s, _f in (("aura", False), ("auram", True)):
        EFEITOS[f"enc_{_s}_{_e}"] = dict(quadros=enc_aura(_e, _f), tam=(24, 64), dura=12, longo=True, bones=[
            RAIZ, {"name": "deita", "parent": "raiz", "pivot": [0, 0, 0], "rotation": [90, 0, 0]}] + [pe(f"p{i}", 6.5 if _f else 6, 16, 24, 64, i * 90, pai="deita") for i in range(2)],
            anim={"deita": {"rotation": ["query.property('fendas:inclina')", 0, 0]}})
    EFEITOS[f"enc_corte_{_e}"] = dict(quadros=enc_corte(_e), tam=(112, 112), dura=10, bones=[RAIZ, plano("a", 92, 112, pai="raiz")], anim=EFEITOS["corte"]["anim"])
    for _s, _f in (("hit", False), ("hitm", True)):
        _q = enc_hit(_e, _f)
        _E = dict(quadros=_q, tam=_q[0].size, dura=11, anim={"raiz": {"scale": 1.0}})
        if _e == "fogo": _E["bones"] = [RAIZ] + _cruz(18, 30, 48, 80, -12, 3)
        elif _e == "sagrado": _E["bones"] = [RAIZ] + _cruz(14, 42, 32, 96, -2)
        elif _e == "sombra":
            _E["bones"] = [RAIZ, {"name": "chao", "parent": "raiz", "pivot": [0, 0, 0], "cubes": [{"origin": [-18, .6, -18], "size": [36, 0, 36], "uv": {"up": {"uv": [64, 64], "uv_size": [-64, -64]}}}]},
                           _meio("p0", 30, 30, 1, 64, 64, 64, 0, "raiz"), _meio("p1", 30, 30, 1, 64, 64, 64, 90, "raiz")]
        elif _e == "vento":
            # deitado como os projéteis: o "para cima" do osso é a direção do empurrão
            _E["bones"] = [RAIZ, {"name": "deita", "parent": "raiz", "pivot": [0, 0, 0], "rotation": [90, 0, 0]}, {"name": "anda", "parent": "deita", "pivot": [0, 0, 0]},
                           {"name": "anel", "parent": "anda", "pivot": [0, 0, 0], "cubes": [{"origin": [-13, 0, -13], "size": [26, 0, 26], "uv": {"up": {"uv": [64, 64], "uv_size": [-64, -64]}}}]},
                           _meio("p0", 24, 24, -4, 64, 64, 64, 0, "anda"), _meio("p1", 24, 24, -4, 64, 64, 64, 90, "anda")]
            _E["anim"] = {"anda": {"position": [0, "query.life_time * 30", 0]}}
        else: _E["bones"] = [RAIZ] + _cruz(24, 24, 64, 64, -12)
        EFEITOS[f"enc_{_s}_{_e}"] = _E
EFEITOS["enc_brilho"] = dict(quadros=enc_brilho(), tam=(32, 32), dura=8, bones=[RAIZ] + _cruz(11, 11, 32, 32, -5.5), anim={"raiz": {"scale": 1.0}})
EFEITOS["enc_patas"] = dict(quadros=enc_patas(), tam=(64, 64), dura=12, bones=[RAIZ] + _cruz(28, 28, 64, 64, -14), anim={"raiz": {"scale": 1.0}})
EFEITOS["enc_morte"] = dict(quadros=enc_morte(), tam=(64, 64), dura=12, bones=[RAIZ] + _cruz(28, 28, 64, 64, -16), anim={"raiz": {"scale": 1.0}})


# Capitão Bandido (boss/capitao.ts): aço com fio laranja, areia e poeira de couro
CAP_ACO = h("ffffff ffe2b8 ff9d3c b9c3c8 6e7a82 3b3f44")
CAP_AREIA = h("fff6dc efd9a4 d3b173 ab854d 7d5c35 4f3a24")
CAP_COURO = h("f6e3c4 d8b98a b08d60 8a6840 5f4429 3a2a1b")
EFEITOS["cap_corte"] = {**EFEITOS["corte"], "quadros": lua(pal=CAP_ACO, seed=301, grosso=.4)}
EFEITOS["cap_estocada"] = {**EFEITOS["risco_aco"], "quadros": risco(pal=CAP_ACO, seed=302)}
EFEITOS["cap_areia"] = {**EFEITOS["jato"], "quadros": jato(pal=CAP_AREIA, seed=303), "dura": 11}
EFEITOS["cap_poeira"] = {**EFEITOS["onda"], "quadros": onda(pal=CAP_COURO, seed=304)}


# Clériga Corrompida (boss/cleriga.ts): trevas e violeta com um fio de ouro velho
CLE = h("fff2c0 d9b04a a566f0 6b2fb8 3d1670 170a2b")


def cle_elos(N=6, W=24, H=64):
    """corrente de elos violeta, o da frente de ouro; o brilho corre pelos elos"""
    y, x = np.mgrid[0:H, 0:W] + .5
    quadros = []
    for k in range(N - 1):
        c = np.zeros((H, W))
        for i in range(6):
            cy, larg = 6 + i * 10.4, (6.5 if i % 2 == 0 else 2.6)
            r = np.hypot((x - W / 2) / larg, (y - cy) / 7)
            tom = 1 if i == 0 else (.78 if (i + k) % 3 == 0 else .55)
            c = np.where((r <= 1) & (r >= .55), tom, c)
        quadros.append(pinta(c, CLE))
    return quadros + [Image.new("RGBA", (W, H))]


def _cle_voa(quadros, larg, alt, W, H, dura):
    """malha que o script leva pelo ar: a ponta aponta para onde vai, `fendas:inclina` dá o arfar"""
    return dict(quadros=quadros, laco=12, tam=(W, H), dura=dura, longo=True, bones=[
        RAIZ, {"name": "deita", "parent": "raiz", "pivot": [0, 0, 0], "rotation": [90, 0, 0]}]
        + [pe(f"p{i}", larg, alt, W, H, i * 60, (0, -alt / 2, 0), pai="deita") for i in range(3)],
        anim={"deita": {"rotation": ["query.property('fendas:inclina')", 0, 0]}})


_cle_cabeca = [cometa(pal=CLE, seed=401 + i)[0].transpose(Image.FLIP_TOP_BOTTOM) for i in range(5)]
EFEITOS["cle_lanca"] = _cle_voa(_cle_cabeca, 14, 42, 32, 96, 44)
EFEITOS["cle_corrente"] = _cle_voa(cle_elos(), 10, 30, 24, 64, 30)
# lança que cai no lugar marcado, em 0,7 s
EFEITOS["cle_cai"] = dict(quadros=cometa(pal=CLE, seed=407), tam=(32, 96), dura=17, bones=[RAIZ, pe("a", 22, 66, 32, 96, 45), pe("b", 22, 66, 32, 96, -45)],
                          anim={"raiz": {"position": [0, "math.lerp(150.0, -8.0, math.min(1.0, query.life_time / 0.7))", 0]}})
EFEITOS["cle_espinhos"] = {**EFEITOS["picos"], "quadros": pico(seed=402, pal=CLE, pedra="4a3a66 392b52 2b1f40 1e1530 140e22")}
EFEITOS["cle_varre"] = {**EFEITOS["corte"], "quadros": lua(pal=CLE, seed=403, grosso=.45, arco=250)}
EFEITOS["cle_veu"] = {**EFEITOS["funil"], "quadros": faixa(seed=404, pal=CLE), "dura": 14}
EFEITOS["cle_onda"] = {**EFEITOS["onda"], "quadros": onda(pal=CLE, seed=405), "dura": 22}
EFEITOS["cle_pilar"] = {**EFEITOS["pilar_ceu"], "quadros": coluna(pal=CLE, seed=406)}


# Porta de névoa (boss/nevoa.ts): cortina cinza-prateada com um fio dourado, 3 x 4 blocos, lenta e densa.
# Pixels duros (o material não faz meia transparência): a densidade vem do pontilhado, e duas folhas dão volume.
NEV = h("f4f7fb dbe2ea bcc6d2 9ba6b4 7d8797 646d7e")
NEV_OURO = h("fff6cf ffe08a d9a93f")


def nev_quadros(N=32, W=48, H=64, seed=601):
    """sobe 32 px (2 blocos) no ciclo e emenda: o ruído se repete a cada 32 px de altura"""
    rng = np.random.default_rng(seed)
    y, x = np.mgrid[0:H, 0:W]

    def ruido(cx, cy, px, py):
        g = rng.random((32 // cy, W // cx))
        u, v = px / cx, py / cy
        i, j = np.floor(u).astype(int), np.floor(v).astype(int)
        fu, fv = u - i, v - j
        fu, fv = fu * fu * (3 - 2 * fu), fv * fv * (3 - 2 * fv)
        a = lambda dj, di: g[(j + dj) % g.shape[0], (i + di) % g.shape[1]]
        return (a(0, 0) * (1 - fu) + a(0, 1) * fu) * (1 - fv) + (a(1, 0) * (1 - fu) + a(1, 1) * fu) * fv

    camadas = [(ruido, 12, 16), (ruido, 6, 8), (ruido, 4, 4)]
    bayer = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]])[y % 4, x % 4] / 16
    estado = rng.bit_generator.state
    quadros = []
    for k in range(N):
        rng.bit_generator.state = estado  # as mesmas grades em todos os quadros: só o deslocamento muda
        anda = 32 * k / N
        onda = 2.5 * np.sin(2 * np.pi * (y / 32 + k / N))
        n = sum(f(cx, cy, x + onda * (1 + i), y + anda) * p for i, ((f, cx, cy), p) in enumerate(zip(camadas, (.55, .3, .15))))
        n = np.clip((n - .2) / .6, 0, 1)
        base = y / H  # 0 no alto, 1 no chão: mais densa embaixo
        borda = np.minimum(x, W - 1 - x) / 3
        cheio = np.clip(.38 + .5 * n + .2 * base, 0, 1) * np.clip(.7 + borda, 0, 1) * np.clip(.35 + y / 8, 0, 1)
        tom = np.clip(((1 - n) * 5 + bayer).astype(int), 0, 5)
        q = np.zeros((H, W, 4), np.uint8)
        q[..., :3] = np.array(NEV, np.uint8)[tom]
        q[..., 3] = np.where(cheio > bayer + .04, 255, 0)
        # o fio de ouro: uma linha fina que ondula e sobe, com faíscas
        fx = W / 2 + 5 * np.sin(2 * np.pi * ((y + anda) / 32)) + 2 * np.sin(2 * np.pi * ((y + anda) / 16 + k / N))
        fio = np.abs(x - fx) < .75
        brilho = ((y + anda * 2).astype(int) % 16)
        for i, c in enumerate(NEV_OURO):
            q[fio & (((brilho < 3) if i == 0 else (brilho >= 3) & (brilho < 11) if i == 1 else (brilho >= 11)))] = (*c, 255)
        q[q[..., 3] == 0] = 0
        quadros.append(Image.fromarray(q))
    return quadros


def _nev_folha(nome, z, u, su):
    face = {"uv": [u, 0], "uv_size": [su, 64]}
    return {"name": nome, "parent": "raiz", "pivot": [0, 0, 0], "cubes": [{"origin": [-24, 0, z], "size": [48, 64, 0], "uv": {"north": face}}]}


# 32 quadros a 8 por segundo = 80 ticks: a cortina seguinte nasce no quadro 0 sem salto
EFEITOS["nev_cortina"] = dict(quadros=nev_quadros(), laco=8, tam=(48, 64), dura=80, bones=[RAIZ, _nev_folha("a", -3, 0, 48), _nev_folha("b", 3, 48, -48)], anim={"raiz": {"scale": 1.0}})


# Guardião de Gelo (boss/guardiao.ts)
EFEITOS["gua_cristal"] = {**EFEITOS["picos"], "quadros": pico(seed=701, pal=GELO, pedra="dff7ff b4e4f2 7cc4dc 4896b8 2b6487"), "dura": 24}
EFEITOS["gua_onda"] = {**EFEITOS["onda"], "quadros": onda(pal=GELO, seed=702), "dura": 14}
EFEITOS["gua_sopro"] = {**EFEITOS["jato"], "quadros": jato(pal=GELO, seed=703), "dura": 14}
EFEITOS["gua_bloco"] = _cle_voa([cometa(pal=GELO, seed=704 + i)[0].transpose(Image.FLIP_TOP_BOTTOM) for i in range(5)], 22, 40, 32, 96, 36)
EFEITOS["gua_varre"] = {**EFEITOS["corte"], "quadros": lua(pal=GELO, seed=710, grosso=.5, arco=280)}
EFEITOS["gua_racha"] = {**EFEITOS["fenda"], "quadros": fenda(seed=711, pal=GELO)}

# Devorador da Selva (boss/devorador.ts): verde de folha com seiva clara e casca escura
DEV = h("f6ffd8 c8ef6a 7fc23c 4a8028 2c4a1c 182a12")
EFEITOS["dev_cipo"] = _cle_voa([cometa(pal=DEV, seed=801 + i)[0].transpose(Image.FLIP_TOP_BOTTOM) for i in range(5)], 10, 60, 32, 96, 14)
EFEITOS["dev_mordida"] = {**EFEITOS["corte"], "quadros": lua(pal=DEV, seed=806, grosso=.7, arco=150)}
EFEITOS["dev_chicote"] = {**EFEITOS["corte"], "quadros": lua(pal=DEV, seed=807, grosso=.3, arco=290)}
EFEITOS["dev_raiz"] = {**EFEITOS["picos"], "quadros": pico(seed=808, pal=DEV, pedra="7a5a32 634828 4c3620 392819 281c12"), "dura": 24}
EFEITOS["dev_onda"] = {**EFEITOS["onda"], "quadros": onda(pal=DEV, seed=809), "dura": 14}
EFEITOS["dev_racha"] = {**EFEITOS["fenda"], "quadros": fenda(seed=810, pal=DEV)}


# Poderes de raça (src/races/poderes_*.ts): Shadar (sha_), Feérico (fee_) e Ventano (ven_). Poucos e leves.
SHA = h("f6f7fb d5d8e4 a9a6c0 8272a6 574a74 2c2740")      # prata, cinza e violeta desbotado
FEE = h("fffdf2 fff0b8 ffd0e2 e9a6cf bfe9ee 7fb9a8")      # ouro pálido, pétala e orvalho
VEN = h("ffffff e6f7ff bfe6ff 8ccbf5 5a9fd8 376a9c")      # azul-claro


def sha_vulto(N=6, W=32, H=64, seed=901):
    """a silhueta desbotada do Shadar: orelhas longas, manto e olhos violeta, se desfazendo em pontos"""
    rng = np.random.default_rng(seed)
    base = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(base)
    d.ellipse((11, 4, 20, 15), fill=150)
    d.polygon([(11, 9), (4, 4), (12, 12)], fill=150)
    d.polygon([(20, 9), (27, 4), (19, 12)], fill=150)
    d.polygon([(11, 16), (20, 16), (26, 56), (22, 52), (19, 62), (16, 50), (12, 62), (9, 52), (5, 56)], fill=120)
    d.line((15, 18, 15, 46), fill=235)
    d.line((11, 24, 20, 30), fill=220)
    d.point([(13, 10), (18, 10)], fill=100)
    a = np.array(base) / 255
    quadros = []
    for k in range(N):
        some = rng.random((H, W)) < .08 + .3 * (np.mgrid[0:H, 0:W][0] / H) ** 2
        quadros.append(pinta(np.where(some, 0, np.roll(a, (k % 3) - 1, 1)), SHA))
    return quadros


def chao_costura(N=8, T=64, seed=902):
    """os pontos de linha prateada em volta da sombra presa"""
    quadros = []
    for k in range(N):
        im = Image.new("L", (T, T), 0)
        d = ImageDraw.Draw(im)
        d.ellipse((14, 14, 50, 50), fill=70)
        for i in range(8):
            a = i * math.pi / 4 + .2
            r = 27 + ((i + k) % 2) * 2
            x, y = 32 + r * math.cos(a), 32 + r * math.sin(a)
            d.line((x, y, 32 + 14 * math.cos(a), 32 + 14 * math.sin(a)), fill=180 if (i + k) % 4 else 255)
            d.line((x - 3 * math.sin(a), y + 3 * math.cos(a), x + 3 * math.sin(a), y - 3 * math.cos(a)), fill=255)
        quadros.append(pinta(np.array(im) / 255, SHA))
    return quadros


def chao_roda(N=8, T=64):
    """roda de cogumelos vista de cima: chapéus de ouro pálido e rosa, com gotas de orvalho girando"""
    quadros = []
    for k in range(N):
        im = Image.new("L", (T, T), 0)
        d = ImageDraw.Draw(im)
        for i in range(10):
            a = i * math.pi / 5
            x, y, r = 32 + 24 * math.cos(a), 32 + 24 * math.sin(a), 5 if i % 2 else 4
            d.ellipse((x - r, y - r, x + r, y + r), fill=170 if i % 2 else 205)
            d.ellipse((x - 1, y - 2, x + 1, y), fill=255)
        for i in range(6):
            a = i * math.pi / 3 + k * math.pi / 24
            x, y = 32 + 13 * math.cos(a), 32 + 13 * math.sin(a)
            d.rectangle((x - 1, y - 1, x, y), fill=60 if (i + k) % 3 else 255)
        quadros.append(pinta(np.array(im) / 255, FEE))
    return quadros


EFEITOS["sha_vulto"] = dict(quadros=sha_vulto(), laco=8, tam=(32, 64), dura=42, bones=[RAIZ, pe("a", 18, 34, 32, 64, 0), pe("b", 18, 34, 32, 64, 90)], anim={"raiz": {"scale": 1.0}})
EFEITOS["sha_costura"] = dict(quadros=chao_costura(), laco=8, tam=(64, 64), dura=42, bones=[RAIZ, plano("a", 32, 64, y=.5, pai="raiz")], anim={"raiz": {"scale": 1.0}})
EFEITOS["sha_onda"] = {**EFEITOS["onda"], "quadros": onda(pal=SHA, seed=903), "dura": 13}
EFEITOS["fee_roda"] = dict(quadros=chao_roda(), laco=6, tam=(64, 64), dura=102, bones=[RAIZ, plano("a", 36, 64, y=.6, pai="raiz")], anim={"raiz": {"scale": 1.0}})
EFEITOS["fee_petalas"] = {**EFEITOS["petalas"], "quadros": petalas(pal=FEE, seed=904, n=18)}
EFEITOS["fee_promessa"] = {**EFEITOS["rosa"], "quadros": rosa(pal=FEE, seed=905)}
EFEITOS["ven_coluna"] = {**EFEITOS["funil"], "quadros": faixa(seed=906, pal=VEN), "dura": 22}
EFEITOS["ven_muralha"] = dict(quadros=faixa(seed=907, pal=VEN), tam=FAIXA, dura=22, bones=[RAIZ, aro("a", 64, 22, 2, *FAIXA, lados=20, pai="raiz"), aro("b", 62, 18, 26, *FAIXA, lados=20, pai="raiz")],
                              anim={"a": giro(220), "b": giro(-260)})
EFEITOS["ven_onda"] = {**EFEITOS["onda"], "quadros": onda(pal=VEN, seed=908), "dura": 13}

# Forjado (for_): pedra, cobre e a luz do Coração de Brisa. Herdeiro (her_): ferro, lona e poeira, nada de magia.
FOR = h("ffffff dffaff 8fe8ff c98a52 8a5a3a 4a4a46")
HER = h("fff3d6 e6c98a c49a5c 8f6f48 6a5138 453426")
EFEITOS["for_onda"] = {**EFEITOS["onda"], "quadros": onda(pal=FOR, seed=951), "dura": 13}
EFEITOS["for_jato"] = {**EFEITOS["jato"], "quadros": jato(pal=FOR, seed=952)}
EFEITOS["her_onda"] = {**EFEITOS["onda"], "quadros": onda(pal=HER, seed=953), "dura": 13}


def her_mandibulas(N=4, T=64):
    """armadilha de estrada vista de cima: dois arcos de ferro dentado abertos, o prato no meio e a corrente"""
    quadros = []
    for k in range(N):
        im = Image.new("L", (T, T), 0)
        d = ImageDraw.Draw(im)
        d.arc((10, 10, 54, 54), 200, 340, fill=150, width=4)
        d.arc((10, 10, 54, 54), 20, 160, fill=150, width=4)
        for i in range(12):
            a = math.radians((210 + (i % 6) * 24) if i < 6 else (30 + (i % 6) * 24))
            x, y = 32 + 20 * math.cos(a), 32 + 20 * math.sin(a)
            d.line((x, y, 32 + 12 * math.cos(a), 32 + 12 * math.sin(a)), fill=255 if (i + k) % 6 == 0 else 190, width=2)
        d.ellipse((25, 25, 39, 39), fill=90)
        d.rectangle((30, 30, 33, 33), fill=130)
        for i in range(5):
            d.ellipse((52 + i * 2, 30 + (i % 2) * 2, 55 + i * 2, 33 + (i % 2) * 2), outline=110)
        quadros.append(pinta(np.array(im) / 255, ACO))
    return quadros


EFEITOS["her_armadilha"] = dict(quadros=her_mandibulas(), laco=3, tam=(64, 64), dura=42, bones=[RAIZ, plano("a", 34, 64, y=.5, pai="raiz")], anim={"raiz": {"scale": 1.0}})
EFEITOS["her_estandarte"] = dict(quadros=[pinta(np.array(q.convert("L")) / 255 * (np.array(q)[..., 3] > 0), HER) for q in bandeira(seed=954)], laco=10, tam=(64, 112), dura=202,
                                 bones=[RAIZ, pe("a", 40, 70, 64, 112, 0)], anim={"raiz": {"scale": "math.lerp(0.3, 1.0, math.min(1.0, query.life_time / 0.2))"}})


def grava(p, d):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(d, indent=1) + "\n")


# ---------------- artefatos flutuantes: caixas com ossos e clipe próprio (art/artefatos), em vez de placas com quadros ----------------
# Entram em EFEITOS com "m3d": (função do modelo, nome do clipe, textura máxima). Frente do modelo = -Z = para onde a entidade olha.
import sys as _sys
_sys.path.append(str(Path(__file__).resolve().parents[2] / "art/artefatos"))
_sys.path.append(str(Path(__file__).resolve().parents[2] / "art/armas"))
import comum as ART
import tiros as ART_TIROS

for _el in ("fogo", "gelo", "raio", "sombra", "arcano"):
    EFEITOS[f"art_{_el}"] = dict(m3d=(ART.carrega(_el).ataque, "ataca", 256), dura=18)
    # 24 blocos/s = 1,2 por tick
    VOO[f"art_{_el}"] = (24, 0, 0)
    EFEITOS[f"tiro_art_{_el}"] = dict(m3d=(getattr(ART_TIROS, _el), "voa", 128), dura=int(46 / 24 * 20) + 3, longo=True, voo=24)


def modelo3d(n, E):
    """grava geometria, textura opaca + textura de brilho e clipe; devolve (render controllers, animação, descrição do cliente)"""
    faz, nome_clipe, tam = E["m3d"]
    d = faz()
    cor, luz, uv, lado, _ = ART.atlas(d, tam)
    geo = ART.geometria(d, uv, lado, n)
    g = geo["minecraft:geometry"][0]
    g["description"]["identifier"] = f"geometry.fendas.vfx_{n}"
    clipe = dict(d["clipes"][nome_clipe])
    if E.get("voo") or E.get("segue"):
        # o tiro anda para a frente (-z) até `fendas:longe`; a mira sobe e desce por `fendas:inclina` (negativo = para cima)
        anda = f"query.life_time * {E.get('voo', 0) * 16}"
        for b in g["bones"]:
            if b["name"] == "art_raiz": b["parent"] = "voa"
        g["bones"][:0] = [{"name": "mira", "pivot": [0, 0, 0]}, {"name": "voa", "parent": "mira", "pivot": [0, 0, 0]}]
        g["description"].update(visible_bounds_width=100, visible_bounds_height=100)
        clipe = {"loop": True, "animation_length": 10, "bones": {**clipe["bones"],
                 "mira": {"rotation": ["query.property('fendas:inclina')", 0, 0]},
                 **({"voa": {"position": [0, 0, f"-{anda}"], "scale": f"{anda} < query.property('fendas:longe') * 16.0 ? 1.0 : 0.0"}} if E.get("voo") else {})}}
    grava(RP / f"models/entity/fendas_vfx_{n}.geo.json", geo)
    cor.save(TEX / f"{n}.png"); luz.save(TEX / f"{n}_luz.png")
    grava(TEX / f"{n}_luz.texture_set.json", {"format_version": "1.16.100", "minecraft:texture_set": {"color": f"{n}_luz", "metalness_emissive_roughness": [0, 255, 255]}})
    rc = f"controller.render.fendas_vfx_{n}"
    rcs = {rc: {"geometry": "Geometry.default", "materials": [{"*": "Material.default"}], "textures": ["Texture.default"]},
           rc + "_luz": {"geometry": "Geometry.default", "materials": [{"*": "Material.luz"}], "textures": ["Texture.luz"], "ignore_lighting": True}}
    cliente = {"materials": {"default": "entity_alphatest", "luz": "entity_emissive_alpha"},
               "textures": {"default": f"textures/entity/vfx/{n}", "luz": f"textures/entity/vfx/{n}_luz"},
               "render_controllers": list(rcs)}
    return rcs, clipe, cliente


def modulos():
    """art/vfx/magia_*.py: cada um tem efeitos(V) -> {nome: efeito}, onde V é este módulo (paletas, desenhos e peças)"""
    import importlib.util, sys
    for m in sorted((ADDON.parent / "art/vfx").glob("magia_*.py")):
        e = importlib.util.spec_from_file_location(m.stem, m); mod = importlib.util.module_from_spec(e); e.loader.exec_module(mod)
        novos = mod.efeitos(sys.modules[__name__])
        assert not set(novos) & set(EFEITOS), f"{m.name}: nome repetido {set(novos) & set(EFEITOS)}"
        EFEITOS.update(novos)


modulos()

# 0.16.9: projéteis em caixas das armas à distância (art/armas/projeteis_vapor.py)
import projeteis_vapor
projeteis_vapor.liga(_sys.modules[__name__])


# ---------------- guardiões e conjuradores (gd_, 0.15.48): aviso no chão, clarão, corpo, rastro e impacto por elemento ----------------
GD_PAL = {"fogo": BRASA, "gelo": GELO, "sombra": TREVAS, "sangue": SANGUE, "natureza": VENENO, "sagrado": OURO, "vento": ESPECTRO,
          "alma": MAR, "feerico": FLOR, "alerta": CREPUSCULO, "raio": RAIO}


def gd_estrela(N, T, pal, seed, pontas=8, anel=False):
    """estrela de luz que estoura e se desfaz; com `anel`, o aro de choque abre junto"""
    rng = np.random.default_rng(seed)
    y, x = np.mgrid[0:T, 0:T] + .5
    dx, dy = x - T / 2, y - T / 2
    r, a = np.hypot(dx, dy) / (T / 2), np.arctan2(dy, dx)
    comp = .6 + .4 * rng.random(pontas)
    setor = ((a / (2 * np.pi) + .5) * pontas).astype(int) % pontas
    fino = np.abs(np.sin(a * pontas / 2 + .3))
    ruido = rng.random((T, T))
    quadros = []
    for k in range(N - 1):
        t = k / max(1, N - 2)
        abre, some = min(1, .35 + t * 1.4), suave(.4, 1, t)
        raio = comp[setor] * abre * (.3 + .7 * fino ** 2.5)
        calor = np.where(r < raio, np.clip(1.15 - r / np.maximum(raio, .01) * .8 - some * .5, .05, 1), 0)
        calor = np.maximum(calor, np.where(r < .24 * (1 - some), 1, 0))
        if anel:
            calor = np.maximum(calor, np.where(np.abs(r - abre * .9) < .07 * (1 - some * .6), .65 - some * .3, 0))
        quadros.append(pinta(np.where(ruido < some * .7, 0, calor), pal))
    return quadros + [Image.new("RGBA", (T, T))]


def gd_aro(pal, T=64, N=8):
    """aviso no chão: a borda de fora É o limite da área; dentro, um pontilhado que pulsa e marcas que giram"""
    y, x = np.mgrid[0:T, 0:T] + .5
    r = np.hypot(x - T / 2, y - T / 2) / (T / 2)
    a = np.arctan2(y - T / 2, x - T / 2) / (2 * np.pi)
    quadros = []
    for k in range(N):
        t = k / N
        calor = np.where((r <= 1) & (r > .9), .95, 0)                                   # a borda, sempre inteira
        calor = np.where((r <= .9) & (r > .84), .25, calor)                              # contorno escuro por dentro
        calor = np.maximum(calor, np.where((r < .84) & (r > .7) & (((a * 8 + t) % 1) < .28), .7, 0))
        pulso = np.abs(r - (.15 + .6 * t)) < .035
        calor = np.maximum(calor, np.where(pulso & (((a * 24) % 1) < .6), .55, 0))
        calor = np.maximum(calor, np.where((r < .12) & (((x.astype(int) + y.astype(int)) % 2) == 0), .9, 0))
        quadros.append(pinta(calor, pal))
    return quadros


def gd_lanca(N=5, W=24, H=96, seed=971):
    """lança de sombra: ponta em losango, haste e fiapos; de cima (ponta) para baixo (cauda)"""
    rng = np.random.default_rng(seed)
    y, x = np.mgrid[0:H, 0:W] + .5
    u = np.abs(x - W / 2)
    quadros = []
    for k in range(N):
        ponta = np.where(y < 16, y / 16 * 11, np.clip(11 * (1 - (y - 16) / 14), 0, 11))
        calor = np.where((u < ponta) & (y < 30), np.clip(1.1 - u / np.maximum(ponta, 1) * .75, .1, 1), 0)
        calor = np.maximum(calor, np.where((u < 2.2) & (y >= 26) & (y < 74), np.clip(.95 - (y - 26) / 90 - u * .18, .1, 1), 0))
        onda_ = np.abs(x - W / 2 - np.sin(y * .28 + k * 1.3) * 6)
        calor = np.maximum(calor, np.where((onda_ < 1.6) & (y > 30) & (rng.random((H, W)) > (y - 30) / 70), .5, 0))
        quadros.append(pinta(calor, TREVAS))
    return quadros


def gd_maos(N=12, T=64):
    """três mãos de sombra brotam do chão (a base é o chão), fecham e afundam"""
    quadros = []
    for k in range(N - 1):
        t = k / (N - 2)
        sobe = suave(0, .35, t + .08) * (1 - suave(.7, 1, t))
        fecha = suave(.3, .6, t)
        im = Image.new("L", (T, T), 0)
        d = ImageDraw.Draw(im)
        for cx, alt, inc in ((15, 40, -5), (33, 56, 2), (50, 36, 6)):
            topo = T - alt * sobe
            px = cx + inc * sobe
            d.line([(cx, T), (px, topo + 12)], fill=110, width=7)
            d.line([(cx, T), (px, topo + 12)], fill=190, width=3)
            d.ellipse([px - 6, topo + 6, px + 6, topo + 17], fill=150)
            for i, ang in enumerate((-1.0, -.35, .3, .95)):
                a = ang * (1 - .75 * fecha)
                meio = (px + math.sin(a) * 9, topo + 9 - math.cos(a) * 9)
                fim = (meio[0] + math.sin(a * (1 - 2 * fecha)) * 7, meio[1] - math.cos(a * (1 - 2 * fecha)) * 7)
                d.line([(px + (i - 1.5) * 3, topo + 9), meio], fill=170, width=3)
                d.line([meio, fim], fill=235, width=2)
        d.ellipse([3, T - 7, T - 4, T + 6], fill=int(120 * min(1, sobe * 2)))
        quadros.append(pinta(np.asarray(im) / 255.0, TREVAS))
    return quadros + [Image.new("RGBA", (T, T))]


def _gd_cruz(lado, T, n=3, y=None):
    y = -lado / 2 if y is None else y
    return [pe(f"p{i}", lado, lado, T, T, i * 180 / n, (0, y, 0)) for i in range(n)]


for _i, (_n, _p) in enumerate(GD_PAL.items()):
    EFEITOS[f"gd_bola_{_n}"] = _cle_voa([cometa(pal=_p, seed=900 + _i * 5 + j)[0].transpose(Image.FLIP_TOP_BOTTOM) for j in range(5)], 18, 52, 32, 96, 56)
    EFEITOS[f"gd_clarao_{_n}"] = dict(quadros=gd_estrela(7, 32, _p, 930 + _i), tam=(32, 32), dura=7, bones=[RAIZ] + _gd_cruz(18, 32), anim={"raiz": {"scale": 1.0}})
    EFEITOS[f"gd_estouro_{_n}"] = dict(quadros=gd_estrela(9, 48, _p, 950 + _i, 11, anel=True), tam=(48, 48), dura=10, bones=[RAIZ] + _gd_cruz(26, 48),
                                       anim={"raiz": {"scale": 1.0}})
for _n in ("raio", "vento", "sombra", "fogo", "gelo"):
    # lado 32 px = 2 blocos: com `tam` igual ao raio do golpe, a borda cai exatamente no limite
    EFEITOS[f"gd_aviso_{_n}"] = dict(quadros=gd_aro(GD_PAL[_n]), laco=10, tam=(64, 64), dura=80, bones=[RAIZ, plano("a", 32, 64, y=.4, pai="raiz")],
                                     anim={"raiz": {"scale": 1.0}})
EFEITOS["gd_lanca"] = _cle_voa(gd_lanca(), 16, 60, 24, 96, 56)
EFEITOS["gd_maos"] = dict(quadros=gd_maos(), tam=(64, 64), dura=22, bones=[RAIZ] + [pe(f"p{i}", 30, 30, 64, 64, i * 60, (0, -1, 0)) for i in range(3)],
                          anim={"raiz": {"scale": 1.0}})
EFEITOS["gd_onda_sombra"] = {**EFEITOS["onda"], "quadros": onda(pal=TREVAS, seed=972), "dura": 14}
EFEITOS["gd_veu"] = {**EFEITOS["funil"], "quadros": faixa(seed=973, pal=ESPECTRO), "dura": 12}
EFEITOS["gd_cai_gelo"] = {**EFEITOS["cle_cai"], "quadros": cometa(pal=GELO, seed=974)}
EFEITOS["gd_erupcao"] = dict(quadros=coluna(pal=BRASA, seed=975), tam=(96, 64), dura=12, bones=[RAIZ, aro("a", 22, 44, 0, 96, 64, 12, "raiz"), aro("b", 12, 58, 0, 96, 64, 12, "raiz")],
                             anim={"raiz": {"scale": 1.0}, "a": giro(160), "b": giro(-240)})



# ================ INÍCIO: As Três Irmãs (ir_, 0.15.49): caldeirão e gosma, água e lanterna, fogo verde e selos ================
IR_GOSMA = h("fcffd8 d4f066 98c22e 5e8a1c 36521a 1c2a10")
IR_OSSO = h("fffdf0 efe4c6 cdbd96 9a8766 62513c 332a20")
IR_LANT = h("ffffff eef6ff c4daf8 8fb0e0 5a74ae 2a3866")
IR_AGUA = h("f2fdff c2ecf8 7ac4e0 3f8cc0 27598c 16304f")
IR_FOGO = h("ffffff e8ffc0 90ff66 2edc58 128c46 073a2a")
IR_SELO = h("ffffff fff4bc e8d25a 8cd446 2c8c46 0e3c2c")


def _ir_vazio(W, H=None):
    return Image.new("RGBA", (W, H or W))


def ir_bolhas(N=10, T=48, pal=IR_GOSMA, seed=1101, n=11, laco=False):
    """bolhas que incham, sobem um pouco e estouram em respingos; com `laco`, o ciclo fecha"""
    rng = np.random.default_rng(seed)
    y, x = np.mgrid[0:T, 0:T] + .5
    cx, cy = rng.uniform(.14, .86, n) * T, rng.uniform(.35, .84, n) * T
    R, fase = rng.uniform(.06, .15, n) * T, rng.random(n)
    quadros = []
    for k in range(N if laco else N - 1):
        c = np.zeros((T, T))
        for i in range(n):
            t = (k / N + fase[i]) % 1 if laco else min(1, max(0, k / (N - 2) * 1.5 - fase[i] * .5))
            if t <= 0 or (not laco and t >= 1):
                continue
            r = R[i] * (.35 + .9 * min(1, t / .75))
            py = cy[i] - t * T * .18
            d = np.hypot(x - cx[i], y - py)
            if t < .75:
                c = np.where(d <= r, np.where(d > r - 1.6, .62, .3), c)
                c = np.where(np.hypot(x - cx[i] + r * .4, y - py + r * .4) <= max(1, r * .28), 1, c)
            else:  # estourou: respingos em volta
                a = np.arctan2(y - py, x - cx[i])
                c = np.where((np.abs(d - r * (1 + (t - .75) * 2.4)) < 1.2) & (((a * 6 / 6.283) % 1) < .45), .8, c)
        quadros.append(pinta(c, pal))
    return quadros if laco else quadros + [_ir_vazio(T)]


def ir_splash(N=9, T=64, pal=IR_GOSMA, seed=1102, gotas=14):
    """pancada de líquido: a coroa sobe do chão (base da textura) e as gotas caem em arco"""
    rng = np.random.default_rng(seed)
    vx, vy = rng.uniform(-1, 1, gotas), rng.uniform(.6, 1.25, gotas)
    y, x = np.mgrid[0:T, 0:T] + .5
    quadros = []
    for k in range(N - 1):
        t = k / (N - 2)
        c = np.zeros((T, T))
        alt = (1 - y / T)
        crista = (.34 * math.sin(math.pi * min(1, t * 1.25))) * (.6 + .4 * np.sin(x * .55 + k) ** 2)
        meio = np.abs(x - T / 2) / (T / 2)
        c = np.where((alt < crista * (1 - meio ** 2)) & (meio < .25 + t * .75), np.clip(.9 - alt * 1.6 - t * .35, .05, 1), 0)
        for i in range(gotas):
            gx = T / 2 + vx[i] * t * T * .46
            gy = T - 4 - (vy[i] * 2.1 * t - 1.7 * t * t) * T * .75
            r = 4.2 * (1 - t * .7)
            c = np.maximum(c, np.where(np.hypot(x - gx, (y - gy) * .75) < r, np.clip(.95 - np.hypot(x - gx + 1, y - gy + 1) / 9 - t * .2, .1, 1), 0))
        quadros.append(pinta(c, pal))
    return quadros + [_ir_vazio(T)]


def ir_ossos(N=10, T=64, seed=1103, n=7):
    """ossos que saltam da terra girando e se enterram de novo"""
    rng = np.random.default_rng(seed)
    vx, vy = rng.uniform(-1, 1, n), rng.uniform(.55, 1.15, n)
    ang, gira = rng.uniform(0, 6.28, n), rng.uniform(-7, 7, n)
    quadros = []
    for k in range(N - 1):
        t = k / (N - 2)
        im = Image.new("L", (T, T), 0)
        d = ImageDraw.Draw(im)
        for i in range(n):
            gx = T / 2 + vx[i] * (.15 + t * .8) * T * .42
            gy = T - 6 - (vy[i] * 2.3 * t - 2.0 * t * t) * T * .7
            a = ang[i] + gira[i] * t
            L = 9 if i % 3 else 12
            p, q = (gx - math.cos(a) * L / 2, gy - math.sin(a) * L / 2), (gx + math.cos(a) * L / 2, gy + math.sin(a) * L / 2)
            d.line([p, q], fill=200, width=3)
            for e in (p, q):
                for s in (-1, 1):
                    ex, ey = e[0] - math.sin(a) * 1.8 * s, e[1] + math.cos(a) * 1.8 * s
                    d.ellipse([ex - 2, ey - 2, ex + 2, ey + 2], fill=245)
        quadros.append(pinta(np.asarray(im) / 255.0 * (1 - max(0, t - .7) * 1.6), IR_OSSO))
    return quadros + [_ir_vazio(T)]


def ir_aro(pal, motivo, T=96, N=8):
    """aviso no chão: a borda de fora É o limite da área; o desenho de dentro diz de quem é o golpe"""
    y, x = np.mgrid[0:T, 0:T] + .5
    u, v = (x - T / 2) / (T / 2), (y - T / 2) / (T / 2)
    r = np.hypot(u, v)
    a = (np.arctan2(v, u) / (2 * np.pi)) % 1
    quadros = []
    for k in range(N):
        t = k / N
        c = np.where((r <= 1) & (r > .93), .92, 0)
        c = np.where((r <= .93) & (r > .89), .2, c)
        if motivo == "bolha":
            for i in range(10):
                ang = (i / 10 + t / 10) * 2 * np.pi
                R = .055 + .035 * ((i * 3 + k) % 4) / 3
                d = np.hypot(u - np.cos(ang) * .76, v - np.sin(ang) * .76)
                c = np.where(d < R, np.where(d > R - .03, .75, .35), c)
                c = np.where(np.hypot(u - np.cos(ang) * .76 + .02, v - np.sin(ang) * .76 + .02) < .022, 1, c)
            c = np.maximum(c, np.where((np.abs(r - .38 - .06 * np.sin(a * 37.7 + t * 6.283)) < .025), .55, 0))
        elif motivo == "agua":
            for i in range(3):
                R = ((i + t) / 3) * .84
                c = np.maximum(c, np.where((np.abs(r - R) < .016) & (((a * 16 + i * .5) % 1) < .7), .75 - R * .4, 0))
            for i in range(8):  # gotas caindo na roda
                ang = (i / 8 + .06) * 2 * np.pi
                q = .72 - .08 * ((t + i * .37) % 1)
                c = np.where(np.hypot(u - np.cos(ang) * q, v - np.sin(ang) * q) < .035, .95, c)
        else:  # selo nobre: dois aros, runas, estrela de sete pontas e a galhada no meio
            c = np.maximum(c, np.where((np.abs(r - .7) < .022) | (np.abs(r - .55) < .012), .7, 0))
            gl = ((a * 14 - t) % 1)
            c = np.maximum(c, np.where((r > .73) & (r < .86) & (gl > .3) & (gl < .62) & ((((r * 40).astype(int) + (a * 90).astype(int)) % 3) > 0), .6, 0))
            im = Image.new("L", (T, T), 0)
            d = ImageDraw.Draw(im)
            P = [(T / 2 + math.cos(i / 7 * 6.283 + t * .9) * T * .27, T / 2 + math.sin(i / 7 * 6.283 + t * .9) * T * .27) for i in range(7)]
            for i in range(7):
                d.line([P[i], P[(i + 3) % 7]], fill=120, width=1)
            m = T / 2
            for s in (-1, 1):
                d.line([(m, m + 10), (m + s * 6, m), (m + s * 8, m - 12)], fill=235, width=2)
                d.line([(m + s * 6, m), (m + s * 13, m - 4)], fill=235, width=2)
                d.line([(m + s * 7.5, m - 8), (m + s * 3, m - 13)], fill=235, width=1)
            c = np.maximum(c, np.asarray(im) / 255.0)
        quadros.append(pinta(c, pal))
    return quadros


def ir_trilho(pal, W, H, motivo, N=6):
    """aviso em faixa: as duas bordas SÃO os limites; marcas correm para a frente (alto da textura)"""
    y, x = np.mgrid[0:H, 0:W] + .5
    d = np.abs(x - W / 2) / (W / 2)
    quadros = []
    for k in range(N):
        c = np.where(d > 1 - 3 / W, .92, 0)
        c = np.where((d <= 1 - 3 / W) & (d > 1 - 5 / W), .2, c)
        seta = (y + k * 16 / N - np.abs(x - W / 2) * .8 * -1) % 16
        c = np.maximum(c, np.where((seta < 2.2) & (d < .62), .65, 0))
        if motivo == "brasa":
            c = np.maximum(c, np.where((d < .12) & (((x.astype(int) + y.astype(int) + k) % 3) == 0), .9, 0))
        quadros.append(pinta(c, pal))
    return quadros


def ir_chama(N=8, W=24, H=48, pal=IR_FOGO, seed=1104):
    """labareda que brota, ondula e se solta do chão"""
    rng = np.random.default_rng(seed)
    y, x = np.mgrid[0:H, 0:W] + .5
    alt = 1 - y / H
    corta = rng.random((H, W))
    quadros = []
    for k in range(N - 1):
        t = k / (N - 2)
        sobe = suave(0, .25, t + .1) * (1 - .25 * t)
        solta = suave(.55, 1, t)
        meio = W / 2 + np.sin(alt * 9 - k * 1.7) * 3.2 * alt
        larg = (W / 2 - 2) * np.clip(1 - alt / np.maximum(sobe, .01), 0, 1) ** .55
        dd = np.abs(x - meio)
        c = np.where((dd <= larg) & (alt >= solta * .6) & (corta >= solta * .75), np.clip(1.15 - dd / np.maximum(larg, 1) * .7 - alt * .7, .06, 1), 0)
        quadros.append(pinta(c, pal))
    return quadros + [_ir_vazio(W, H)]


def ir_galhos(N=10, W=64, H=64, seed=1105):
    """galhada e raízes que rompem o chão, abrem as pontas e afundam"""
    rng = np.random.default_rng(seed)
    ramos = []
    def ramo(x0, y0, a, L, g, ini):
        x1, y1 = x0 + math.sin(a) * L, y0 - math.cos(a) * L
        ramos.append((x0, y0, x1, y1, g, ini))
        if L > 9:
            for s in (-1, 1):
                ramo(x1, y1, a + s * rng.uniform(.35, .75), L * rng.uniform(.55, .72), max(1, g - 1), ini + .22)
    for x0, a in ((20, -.45), (32, .03), (44, .5)):
        ramo(x0, H, a, rng.uniform(20, 27), 5, 0)
    madeira, claro, verde = h("3a2614 6a4a28")[0], h("9a7440")[0], h("a8ff70")[0]
    quadros = []
    for k in range(N - 1):
        t = k / (N - 2)
        sobe = suave(0, .35, t + .12) * 1.5
        afunda = int(H * .8 * suave(.7, 1, t))
        im = Image.new("RGBA", (W, H))
        d = ImageDraw.Draw(im)
        for x0, y0, x1, y1, g, ini in ramos:
            p = min(1, max(0, (sobe - ini) / .4))
            if p <= 0:
                continue
            fim = (x0 + (x1 - x0) * p, y0 + (y1 - y0) * p + afunda)
            d.line([(x0, y0 + afunda), fim], fill=madeira + (255,), width=g)
            d.line([(x0 + 1, y0 + afunda), (fim[0] + 1, fim[1])], fill=claro + (255,), width=1)
            if g <= 3:
                d.rectangle([fim[0] - 1, fim[1] - 1, fim[0] + 1, fim[1] + 1], fill=verde + (255,))
        quadros.append(im)
    return quadros + [_ir_vazio(W, H)]


def ir_lanterna_luz(N=8, T=32):
    """a luz perdida: uma lanterna de papel apagado com chama fria e um rabicho; o ciclo fecha"""
    y, x = np.mgrid[0:T, 0:T] + .5
    quadros = []
    for k in range(N):
        f = k / N * 2 * np.pi
        dy = 1.5 * math.sin(f)
        r = np.hypot(x - T / 2, (y - 13 - dy) * .9)
        c = np.where(r < 9, np.where(r > 7.4, .42, .6 - r / 40), 0)
        c = np.maximum(c, np.where(np.hypot((x - T / 2) * 1.5, y - 13 - dy + math.sin(f * 2)) < 5.5, 1, 0))
        c = np.where((r < 9) & (np.abs(x - T / 2 - 4.5) < .8), .28, c)
        c = np.where((r < 9) & (np.abs(x - T / 2 + 4.5) < .8), .28, c)
        c = np.where((np.abs(y - 3.5 - dy) < 1.5) & (np.abs(x - T / 2) < 4), .2, c)
        rabo = (y > 22 + dy) & (np.abs(x - T / 2 - np.sin(y * .7 - f) * 3) < 2.4 * (1 - (y - 22) / 12))
        c = np.where(rabo, .55, c)
        quadros.append(pinta(c, IR_LANT))
    return quadros


def ir_garoa(N=8, W=128, H=96, seed=1106):
    """cortina de chuva em volta de um cilindro: riscos finos que caem (o ciclo fecha), bem vazada"""
    rng = np.random.default_rng(seed)
    y, x = np.mgrid[0:H, 0:W]
    ativo = np.arange(W) % 5 == 0
    fase, tam = rng.random(W), rng.integers(10, 22, W)
    quadros = []
    for k in range(N):
        p = (y - (k / N + fase[x]) * 48) % 48
        c = np.where(ativo[x] & (p < tam[x]), np.clip(p / tam[x], .2, 1), 0)
        c = np.where(ativo[x] & (y > H - 4), .9, c)
        quadros.append(pinta(c * .9, IR_AGUA))
    return quadros


def ir_nevoa_vulto(N=8, T=48, seed=1107):
    """o vulto de névoa: fiapos pálidos que rodam sem nunca fechar uma parede (o ciclo fecha)"""
    rng = np.random.default_rng(seed)
    y, x = np.mgrid[0:T, 0:T] + .5
    fios = [(rng.uniform(.1, .9) * T, rng.uniform(.2, .9) * T, rng.uniform(5, 11), rng.random()) for _ in range(9)]
    quadros = []
    for k in range(N):
        c = np.zeros((T, T))
        for cx, cy, r, fase in fios:
            f = (k / N + fase) * 2 * np.pi
            d = np.hypot((x - cx - math.cos(f) * 4) * .6, y - cy - math.sin(f) * 3)
            c = np.maximum(c, np.where((d < r * .55) & (((x.astype(int) + y.astype(int) * 2) % 3) > 0), .75 - d / r * .6, 0))
        quadros.append(pinta(c, IR_LANT))
    return quadros


def ir_pocao(N=8, T=64, seed=1109):
    """a poça: gosma cheia de borda irregular (até o limite da área), com bolhas estourando em cima (o ciclo fecha)"""
    rng = np.random.default_rng(seed)
    y, x = np.mgrid[0:T, 0:T] + .5
    r = np.hypot(x - T / 2, y - T / 2) / (T / 2)
    a = np.arctan2(y - T / 2, x - T / 2)
    borda = .93 + .07 * np.sin(a * 9 + 1) * np.sin(a * 4)
    bolhas = ir_bolhas(N, T, IR_GOSMA, seed + 1, 12, laco=True)
    quadros = []
    for k in range(N):
        f = k / N * 2 * np.pi
        mancha = np.sin(x * .33 + math.cos(f) * 1.5) * np.sin(y * .29 + math.sin(f) * 1.5)
        c = np.where(r <= borda, np.where(r > borda - .08, .72, np.where(mancha > .35, .42, .25)), 0)
        im = pinta(c, IR_GOSMA)
        cima = bolhas[k].copy()
        cima.putalpha(Image.fromarray(np.where(r < .78, np.asarray(cima)[..., 3], 0).astype(np.uint8)))
        im.alpha_composite(cima)
        quadros.append(im)
    return quadros


def ir_caldeirao(N=8, T=32):
    """o caldeirão: ferro preto, três pés, a borda cheia de gosma que borbulha (o ciclo fecha)"""
    bolhas = ir_bolhas(N, T, IR_GOSMA, 1108, 6, laco=True)
    quadros = []
    for k in range(N):
        im = Image.new("RGBA", (T, T))
        d = ImageDraw.Draw(im)
        d.pieslice([4, 6, T - 5, T - 4], 0, 180, fill=(34, 32, 40, 255))
        d.rectangle([4, 16, T - 5, 18], fill=(34, 32, 40, 255))
        d.rectangle([3, 15, T - 4, 17], fill=(88, 84, 96, 255))
        for px in (8, T // 2, T - 9):
            d.line([(px, T - 6), (px, T - 1)], fill=(52, 50, 60, 255), width=3)
        d.ellipse([5, 13, T - 6, 17], fill=(150, 196, 46, 255))
        im.alpha_composite(bolhas[k].resize((T - 10, 13), Image.NEAREST), (5, 1))
        quadros.append(im)
    return quadros


def ir_garrafa(N=8, W=32, H=32):
    """garrafa de gosma girando no ar"""
    base = Image.new("RGBA", (W, H))
    d = ImageDraw.Draw(base)
    d.ellipse([10, 13, 22, 27], fill=(120, 170, 40, 255), outline=(28, 42, 16, 255))
    d.rectangle([14, 7, 18, 14], fill=(170, 210, 190, 255), outline=(28, 42, 16, 255))
    d.rectangle([14, 4, 18, 7], fill=(150, 112, 70, 255))
    d.rectangle([13, 17, 15, 21], fill=(252, 255, 216, 255))
    return [base.rotate(-k * 360 / N, Image.NEAREST) for k in range(N)]


def ir_anel(pal, seed, T=128, N=8):
    """o anel que se abre: borda cheia na frente e fiapos atrás; quem faz crescer é a escala da entidade"""
    rng = np.random.default_rng(seed)
    y, x = np.mgrid[0:T, 0:T] + .5
    r = np.hypot(x - T / 2, y - T / 2) / (T / 2)
    a = (np.arctan2(y - T / 2, x - T / 2) / (2 * np.pi)) % 1
    ruido = rng.random((24, 180))
    quadros = []
    for k in range(N):
        n = ruido[(np.clip(r, 0, .999) * 24).astype(int), ((a + k / N / 9) % 1 * 180).astype(int)]
        c = np.where((r <= 1) & (r > .95), .95, 0)
        c = np.maximum(c, np.where((r <= .95) & (r > .82) & (n > (.95 - r) * 6), .55, 0))
        quadros.append(pinta(c, pal))
    return quadros


def _ir_chao(nome, larg, comp, W, H, y=.5, ini=0.0, pai="raiz"):
    """folha deitada que começa `ini` px à frente da entidade e vai `comp` px adiante (frente = -Z)"""
    return {"name": nome, "parent": pai, "pivot": [0, y, 0],
            "cubes": [{"origin": [-larg / 2, y, -ini - comp], "size": [larg, 0, comp], "uv": {"up": {"uv": [W, H], "uv_size": [-W, -H]}}}]}


def _ir_cruz(larg, alt, W, H, n=2, z=0, pre="p", y=0):
    return [pe(f"{pre}{i}", larg, alt, W, H, i * 180 / n, (0, y, z)) for i in range(n)]


_IR = {"raiz": {"scale": 1.0}}


def _ir(nome, quadros, tam, dura, bones, anim=None, laco=None, longo=False):
    E = dict(quadros=quadros, tam=tam, dura=dura, bones=[RAIZ] + bones, anim=anim or _IR)
    if laco:
        E["laco"] = laco
    if longo:
        E["longo"] = True
    EFEITOS[f"ir_{nome}"] = E


# clarão ao soltar, impacto e aviso redondo de cada irmã (aviso: lado 32 px = 2 blocos, então `tam` = raio do golpe)
_ir("clarao_hag", ir_bolhas(8, 48, IR_GOSMA, 1111, 9), (48, 48), 9, _ir_cruz(20, 20, 48, 48, 3, y=-10))
_ir("clarao_triste", gd_estrela(8, 32, IR_LANT, 1112, 6, anel=True), (32, 32), 9, _ir_cruz(22, 22, 32, 32, 3, y=-11))
_ir("clarao_maj", ir_chama(7, 24, 32, IR_FOGO, 1113), (24, 32), 9, _ir_cruz(14, 20, 24, 32, 3, y=-7))
_ir("splash_hag", ir_splash(9, 64, IR_GOSMA, 1114), (64, 64), 12, _ir_cruz(34, 34, 64, 64, 3))
_ir("splash_triste", ir_splash(9, 64, IR_AGUA, 1115, 18), (64, 64), 12, _ir_cruz(30, 34, 64, 64, 3))
_ir("splash_maj", coluna(N=9, W=96, H=64, seed=1116, pal=IR_FOGO), (96, 64), 12, [aro("a", 9, 30, 0, 96, 64, 12, "raiz"), aro("b", 15, 14, 0, 96, 64, 12, "raiz")],
    {"raiz": {"scale": 1.0}, "a": giro(220), "b": giro(-300)})
for _n, _p, _m in (("hag", IR_GOSMA, "bolha"), ("triste", IR_LANT, "agua"), ("maj", IR_SELO, "selo")):
    _ir(f"aviso_{_n}", ir_aro(_p, _m), (96, 96), 80, [plano("a", 32, 96, y=.4, pai="raiz")], laco=10)
    # o anel de lamento (e a onda do ritual): raio 1 bloco na malha, cresce 10 blocos por segundo, como o golpe
    _ir(f"anel_{_n}", ir_anel(_p, 1120 + len(_m)), (128, 128), 34,
        [_ir_chao("a", 32, 32, 128, 128, 1.0, -16), _ir_chao("b", 31, 31, 128, 128, 6.0, -15.5)],  # duas folhas dão corpo à onda
        {"raiz": {"scale": ["math.max(0.1, math.min(14.0, query.life_time * 10.0))", "1.0", "math.max(0.1, math.min(14.0, query.life_time * 10.0))"]}},
        laco=8, longo=True)
# ossos, garra e onda da Hag
_ir("ossos", ir_ossos(), (64, 64), 16, _ir_cruz(34, 34, 64, 64, 3))
_ir("garra", lua(N=9, T=112, arco=170, seed=1130, pal=IR_GOSMA, grosso=.5), (112, 112), 9,
    [plano("a", 62, 112, (0, 0, 0), 0, "raiz"), plano("b", 46, 112, (0, 0, 0), 3, "raiz"), plano("c", 31, 112, (0, 0, 0), 6, "raiz")])
_ir("onda_hag", onda(pal=IR_GOSMA, seed=1131), (128, 128), 12, [plano("a", 128, 128, y=1, pai="raiz"), plano("b", 100, 128, (0, 40, 0), 4, "raiz")], {"raiz": giro(80)})
_ir("caldeirao", ir_caldeirao(), (32, 32), 44, _ir_cruz(19, 19, 32, 32, 2, y=-2),
    {"raiz": {"scale": "math.min(1.0, 0.3 + query.life_time * 4.0)"}}, laco=10)
_ir("poca", ir_pocao(), (64, 64), 132, [plano("a", 32, 64, y=.3, pai="raiz")], laco=6)
_ir("bolhas", ir_bolhas(8, 48, IR_GOSMA, 1132, 9, laco=True), (48, 48), 132, _ir_cruz(22, 14, 48, 48, 3), laco=8)
_ir("garrafa", ir_garrafa(), (32, 32), 40, _ir_cruz(17, 17, 32, 32, 2, y=-8), laco=14)
_ir("caldo", ir_bolhas(8, 48, IR_GOSMA, 1133, 7, laco=True), (48, 48), 40, _ir_cruz(17, 17, 48, 48, 3, y=-8), laco=12)
# Triste: lanterna, lamento, chuva, véu, névoa
_ir("varre", lua(N=9, T=112, arco=230, seed=1140, pal=IR_LANT, grosso=.36), (112, 112), 10, [plano("a", 76, 112, pai="raiz"), plano("b", 62, 112, (5, 0, 3), 2, "raiz")])
_ir("luz", ir_lanterna_luz(), (32, 32), 200, _ir_cruz(16, 16, 32, 32, 2, y=-8), laco=10)
_ir("chuva", ir_garoa(), (128, 96), 182, [aro("a", 16, 56, 0, 128, 96, 16, "raiz"), aro("b", 9, 56, 4, 128, 96, 16, "raiz")],
    {"raiz": {"scale": 1.0}, "a": giro(20), "b": giro(-30)}, laco=14)
_ir("veu", faixa(seed=1141, pal=IR_LANT), FAIXA, 164, [aro("a", 13, 6, 2, *FAIXA, pai="raiz"), aro("b", 11, 5, 40, *FAIXA, pai="raiz")],
    {"raiz": {"scale": 1.0}, "a": giro(140), "b": giro(-200)}, laco=10)
_ir("nevoa", ir_nevoa_vulto(), (48, 48), 30, _ir_cruz(26, 36, 48, 48, 3), laco=14)
# Majestosa: fogo verde em faixa, galhada, selo
_ir("braco", ir_trilho(IR_FOGO, 24, 192, "brasa"), (24, 192), 36, [_ir_chao("a", 28.8, 216, 24, 192, .4, 8)], laco=8, longo=True)
_ir("labareda", ir_chama(9, 24, 48, IR_FOGO, 1150), (24, 48), 12,
    [b for i, z in enumerate(range(16, 224, 24)) for b in _ir_cruz(20, 30 - (i % 2) * 6, 24, 48, 2, -z, f"f{i}_")], longo=True)
_ir("trilho", ir_trilho(IR_SELO, 32, 32, "selo"), (32, 32), 34, [_ir_chao("a", 38.4, 32, 32, 32, .4, -16)], laco=8)
_ir("galhos", ir_galhos(), (64, 64), 22, _ir_cruz(46, 40, 64, 64, 3))
_ir("galhada", ir_galhos(N=8, seed=1151), (64, 64), 16, [pe("a", 30, 22, 64, 64, 0, (0, 30, -12)), pe("b", 30, 22, 64, 64, 90, (0, 30, -12))])
_ir("selo_cai", coluna(N=10, W=96, H=64, seed=1152, pal=IR_SELO), (96, 64), 14, [aro("a", 14, 60, 0, 96, 64, 12, "raiz"), aro("b", 7, 84, 0, 96, 64, 12, "raiz")],
    {"raiz": {"scale": 1.0}, "a": giro(150), "b": giro(-260)})
_ir("cetro", lua(N=9, T=112, arco=200, seed=1153, pal=IR_FOGO, grosso=.34), (112, 112), 10, [plano("a", 70, 112, pai="raiz"), plano("b", 56, 112, (5, 0, 3), 2, "raiz")])
EFEITOS["ir_raio"] = _cle_voa([cometa(pal=IR_FOGO, seed=1154 + j)[0].transpose(Image.FLIP_TOP_BOTTOM) for j in range(5)], 16, 52, 32, 96, 24)
# ================ FIM: As Três Irmãs (ir_) ================


# ================ INÍCIO: o Reitor (rt_, 0.15.49) — páginas, réguas de luz, ponteiros, giz, tinta e velas ================
VIOLETA = h("ffffff f1e4ff c9a2ff 9566e0 5f3aa6 2c1c55")
TINTA = h("efe3ff b98cf0 7c45c8 46208c 22104a 0c0620")
RT_PAL = {"luz": OURO, "arcano": VIOLETA, "gelo": GELO, "treva": TINTA}
# o arco da raiz e o alcance dele (boss/reitor_pontas.ts: ARCO e ALCANCE.reguada)
RT_ARCO = (100, -60)


def _rt_polar(T):
    y, x = np.mgrid[0:T, 0:T] + .5
    dx, dy = x - T / 2, y - T / 2
    # ângulo a partir da frente (alto da textura), positivo para a direita
    return np.hypot(dx, dy) / (T / 2), np.degrees(np.arctan2(dx, -dy)), x.astype(int), y.astype(int)


def rt_aro(pal, T=96, N=8):
    """aviso redondo: a borda de fora é o limite; riscos de relógio, um ponteiro que corre e o pontilhado de giz"""
    r, a, x, y = _rt_polar(T)
    quadros = []
    for k in range(N):
        t = k / N
        c = np.where((r <= 1) & (r > .92), .97, 0)
        c = np.where((r <= .92) & (r > .87), .22, c)
        c = np.maximum(c, np.where((r <= .86) & (r > .72) & ((a % 30) < 4), .75, 0))           # as doze marcas
        d = (a - 360 * t) % 360
        c = np.maximum(c, np.where((r < .84) & (d < 46) & ((x + y) % 2 == 0), .75 - d / 90, 0))  # o ponteiro varre
        c = np.maximum(c, np.where((np.abs(r - (.2 + .55 * t)) < .03) & ((a % 15) < 8), .55, 0))
        c = np.maximum(c, np.where(r < .09, .9, 0))
        quadros.append(pinta(c, pal))
    return quadros


def rt_arco(pal, T=96, N=8):
    """aviso do arco da raiz: o setor real (100° à direita até 60° à esquerda) e o miolo de perto (1,3 de 2,8)"""
    r, a, x, y = _rt_polar(T)
    setor = (a >= RT_ARCO[1]) & (a <= RT_ARCO[0])
    miolo = 1.3 / 2.8
    quadros = []
    for k in range(N):
        t = k / N
        borda = (setor & (r <= 1) & (r > .92)) | (~setor & (r <= miolo) & (r > miolo - .07))
        lados = (r > miolo) & (r <= 1) & (((a >= RT_ARCO[1] - 3) & (a < RT_ARCO[1] + 3)) | ((a > RT_ARCO[0] - 3) & (a <= RT_ARCO[0] + 3)))
        c = np.where(borda | lados, .97, 0)
        c = np.maximum(c, np.where(setor & (r < .92) & (r > .78) & ((a % 20) < 3), .7, 0))     # a régua curva
        # riscos de giz correndo da direita para a esquerda, como o golpe vem
        c = np.maximum(c, np.where(setor & (r < .76) & (r > .2) & (((a + 80 * t) % 40) < 7) & ((x + y) % 2 == 0), .55, 0))
        c = np.maximum(c, np.where((r <= miolo - .07) & ((x + 2 * y) % 5 == 0), .4, 0))
        quadros.append(pinta(c, pal))
    return quadros


def rt_regua(pal, W=32, H=128, N=8):
    """aviso em linha: duas réguas de luz nas bordas reais, com traços, e setas de giz que correm para a frente"""
    y, x = np.mgrid[0:H, 0:W]
    u = np.abs(x + .5 - W / 2) / (W / 2)
    quadros = []
    for k in range(N):
        c = np.where(u > .84, .96, 0)
        c = np.where((u <= .84) & (u > .72), .2, c)
        c = np.maximum(c, np.where((u <= .72) & (u > .45) & (y % 16 < 2), .7, 0))
        seta = ((y + u * 14 + k * 24 / N).astype(int) % 24)
        c = np.maximum(c, np.where((u <= .6) & (seta < 3), .6, 0))
        quadros.append(pinta(c, pal))
    return quadros


def rt_estrela4(pal, T=48, N=8):
    """o "agora!": um estalo em cruz, branco no meio, que fecha depressa"""
    y, x = np.mgrid[0:T, 0:T] + .5
    dx, dy = np.abs(x - T / 2) / (T / 2), np.abs(y - T / 2) / (T / 2)
    quadros = []
    for k in range(N - 1):
        t = k / (N - 2)
        alc = 1 - .65 * t
        cruz = ((dx < .09 * (1 - dy / alc)) & (dy < alc)) | ((dy < .09 * (1 - dx / alc)) & (dx < alc))
        c = np.where(cruz, 1 - np.maximum(dx, dy) * .5, 0)
        c = np.maximum(c, np.where(dx + dy < .3 * alc, 1, 0))
        c = np.maximum(c, np.where(np.abs(np.hypot(dx, dy) - (.3 + .6 * t)) < .04, .6, 0))
        quadros.append(pinta(c, pal))
    return quadros + [Image.new("RGBA", (T, T))]


def _rt_folha(d, cx, cy, ang, w, hh, papel=255, linha=110):
    ca, sa = math.cos(ang), math.sin(ang)
    p = lambda u, v: (cx + u * ca - v * sa, cy + u * sa + v * ca)
    d.polygon([p(-w, -hh), p(w, -hh), p(w, hh), p(-w, hh)], fill=papel)
    for i in range(3):
        v = -hh * .5 + i * hh * .5
        d.line([p(-w * .7, v), p(w * (.7 if i < 2 else .2), v)], fill=linha, width=1)


def rt_paginas(pal, T=64, N=12, seed=1001):
    """páginas soltas que saem girando do meio e somem"""
    rng = np.random.default_rng(seed)
    folhas = [(rng.uniform(0, 6.28), rng.uniform(.55, 1), rng.uniform(-3, 3), rng.uniform(-.25, .25)) for _ in range(9)]
    quadros = []
    for k in range(N - 1):
        t = k / (N - 2)
        im = Image.new("L", (T, T), 0)
        d = ImageDraw.Draw(im)
        for a, v, giro_, sobe in folhas:
            if t > v + .15: continue
            r = T * .42 * v * (1 - (1 - t) ** 2)
            _rt_folha(d, T / 2 + math.cos(a) * r, T / 2 + math.sin(a) * r * .7 - T * sobe * t, giro_ * t * 2 + a, 4 * (1 - t * .4), 5.5 * (1 - t * .4))
        quadros.append(pinta(np.asarray(im) / 255.0, pal))
    return quadros + [Image.new("RGBA", (T, T))]


def rt_bola_quadros(pal, forma, N=5, W=32, H=64, seed=1002):
    """corpo que voa (ponta no alto da textura, cauda embaixo): página, estilhaço, lâmina ou gota de tinta"""
    rng = np.random.default_rng(seed)
    quadros = []
    for k in range(N):
        im = Image.new("L", (W, H), 0)
        d = ImageDraw.Draw(im)
        for i in range(5):                                                   # a cauda, em riscos
            px = W / 2 + (i - 2) * 3.4
            ini = 26 + abs(i - 2) * 3
            fim = ini + rng.uniform(14, 34) - abs(i - 2) * 4
            d.line([(px, ini), (px + math.sin(k * 1.4 + i) * 2.5, fim)], fill=110 if i % 2 else 150, width=2)
        if forma == "pagina":
            _rt_folha(d, W / 2, 17, math.sin(k * 1.25) * .45, 9, 12)
            d.line([(W / 2 - 10, 4 + k % 3), (W / 2, 2), (W / 2 + 10, 4 + k % 3)], fill=190, width=1)
        elif forma == "lasca":
            d.polygon([(W / 2, 0), (W / 2 + 8, 18), (W / 2, 34), (W / 2 - 8, 18)], fill=170)
            d.polygon([(W / 2, 3), (W / 2 + 3, 18), (W / 2, 29), (W / 2 - 3, 18)], fill=255)
            d.line([(W / 2 - 12, 22 + k), (W / 2 - 8, 14 + k)], fill=220)
        elif forma == "lamina":
            d.chord([1, 2, W - 2, 40], 180, 360, fill=190)
            d.chord([4, 11, W - 5, 44], 180, 360, fill=0)
            d.arc([2, 3, W - 3, 41], 190, 350, fill=255, width=2)
        else:                                                                 # gota de tinta
            d.ellipse([W / 2 - 8, 8, W / 2 + 8, 26], fill=150)
            d.polygon([(W / 2 - 7, 20), (W / 2, 40 + k % 2 * 3), (W / 2 + 7, 20)], fill=150)
            d.ellipse([W / 2 - 3, 11, W / 2 + 2, 17], fill=255)
            d.arc([W / 2 - 10, 6, W / 2 + 10, 28], 200 + k * 30, 320 + k * 30, fill=220, width=2)
        quadros.append(pinta(np.asarray(im) / 255.0, pal))
    return quadros


def rt_marca_quadros(qual, T=32, N=6):
    """a resposta da pergunta, em giz sobre a cabeça: parado (duas barras), sair (setas para fora), abaixar (seta que desce)"""
    quadros = []
    for k in range(N):
        im = Image.new("L", (T, T), 0)
        d = ImageDraw.Draw(im)
        anda = k % 3
        if qual == "parado":
            for x in (9, 19):
                d.rectangle([x, 6, x + 5, 26], fill=170)
            d.rectangle([2, 2, 29, 29], outline=150 + anda * 35, width=2)
        elif qual == "sair":
            for a in range(4):
                ux, uy = math.cos(a * math.pi / 2), math.sin(a * math.pi / 2)
                p = (16 + ux * (8 + anda), 16 + uy * (8 + anda))
                d.line([(16 + ux * 3, 16 + uy * 3), p], fill=170, width=3)
                d.polygon([(p[0] + ux * 4, p[1] + uy * 4), (p[0] - uy * 4, p[1] + ux * 4), (p[0] + uy * 4, p[1] - ux * 4)], fill=170)
        else:
            y = 4 + anda * 2
            d.rectangle([13, y, 18, y + 11], fill=170)
            d.polygon([(6, y + 11), (25, y + 11), (16, y + 20)], fill=170)
            d.rectangle([4, 27, 27, 29], fill=190)
        quadros.append(pinta(np.asarray(im) / 255.0, OURO if qual != "abaixar" else GELO))
    return quadros


def rt_roda_quadros(pal, T=64, N=8, velas=False):
    """em pé, à volta dele: letras de giz e, se `velas`, chamas que sobem (o canto)"""
    r, a, x, y = _rt_polar(T)
    quadros = []
    for k in range(N):
        im = Image.new("L", (T, T), 0)
        d = ImageDraw.Draw(im)
        d.arc([2, 2, T - 3, T - 3], 0, 360, fill=120, width=1)
        d.arc([9, 9, T - 10, T - 10], 0, 360, fill=90, width=1)
        for i in range(10):
            ang = i * math.pi / 5 + k * math.pi / (5 * N)
            px, py = T / 2 + 25 * math.cos(ang), T / 2 + 25 * math.sin(ang)
            if velas:
                alt = 4 + (i * 3 + k) % 5
                d.polygon([(px - 2, py + 2), (px, py - alt), (px + 2, py + 2)], fill=255 if i % 2 else 200)
            else:
                d.line([(px - 2, py - 2), (px + 2, py + 1)], fill=255, width=1)
                d.line([(px - 1, py + 2), (px + 1, py - 3)], fill=170, width=1)
        quadros.append(pinta(np.asarray(im) / 255.0, pal))
    return quadros


def rt_tontos(T=32, N=6):
    """a brecha: três estrelas de giz girando (o desenho gira pela animação)"""
    im = Image.new("L", (T, T), 0)
    d = ImageDraw.Draw(im)
    for i in range(3):
        a = i * math.tau / 3
        px, py = 16 + 11 * math.cos(a), 16 + 11 * math.sin(a)
        d.polygon([(px, py - 5), (px + 1.6, py - 1.6), (px + 5, py), (px + 1.6, py + 1.6), (px, py + 5), (px - 1.6, py + 1.6), (px - 5, py), (px - 1.6, py - 1.6)], fill=255)
    q = pinta(np.asarray(im) / 255.0, OURO)
    return [q] * N


def _rt_chao(quadros, laco, T, lado, dura):
    return dict(quadros=quadros, laco=laco, tam=(T, T), dura=dura, bones=[RAIZ, plano("a", lado, T, y=.45, pai="raiz")], anim={"raiz": {"scale": 1.0}})


def _rt_faixa(quadros, dura):
    """régua deitada que começa na entidade e vai para a frente: meia largura = `fendas:tam`, comprimento = tam x `fendas:longe` blocos"""
    uv = {"uv": [32, 128], "uv_size": [-32, -128]}
    return dict(quadros=quadros, laco=10, tam=(32, 128), dura=dura, longo=True, bones=[
        RAIZ, {"name": "mira", "parent": "raiz", "pivot": [0, 0, 0]},
        {"name": "a", "parent": "mira", "pivot": [0, 0, 0], "cubes": [{"origin": [-16, .5, -16], "size": [32, 0, 16], "uv": {"up": uv}}]}],
        anim={"mira": {"rotation": ["query.property('fendas:inclina')", 0, 0]}, "a": {"scale": [1.0, 1.0, "query.property('fendas:longe')"]}})


def rt_fino(pal, T=256, N=8):
    """as bordas do vão do relógio: um aro fino, grande, com as marcas das horas por fora ou por dentro"""
    r, a, x, y = _rt_polar(T)
    quadros = []
    for k in range(N):
        c = np.where((r <= 1) & (r > .975), .97, 0)
        c = np.maximum(c, np.where((r <= .975) & (r > .94) & (((a + 30 * k / N) % 6) < 1.5), .7, 0))
        quadros.append(pinta(c, pal))
    return quadros


def _rt_cruz(lado, W, H, n=3, y=None):
    y = -lado / 2 if y is None else y
    return [pe(f"p{i}", lado, lado, W, H, i * 180 / n, (0, y, 0)) for i in range(n)]


for _i, (_n, _p) in enumerate(RT_PAL.items()):
    # 96 px = lado de 2 blocos (32 px do modelo): `tam` é o raio
    EFEITOS[f"rt_aviso_{_n}"] = _rt_chao(rt_aro(_p), 10, 96, 32, 200)
    EFEITOS[f"rt_arco_{_n}"] = _rt_chao(rt_arco(_p), 10, 96, 32, 90)
    EFEITOS[f"rt_regua_{_n}"] = _rt_faixa(rt_regua(_p), 190)
    EFEITOS[f"rt_clarao_{_n}"] = dict(quadros=gd_estrela(7, 32, _p, 1010 + _i, 6), tam=(32, 32), dura=7, bones=[RAIZ] + _gd_cruz(14, 32), anim={"raiz": {"scale": 1.0}})
    EFEITOS[f"rt_impacto_{_n}"] = dict(quadros=gd_estrela(9, 48, _p, 1020 + _i, 9, anel=True), tam=(48, 48), dura=10, bones=[RAIZ] + _gd_cruz(26, 48), anim={"raiz": {"scale": 1.0}})
    EFEITOS[f"rt_onda_{_n}"] = {**EFEITOS["onda"], "quadros": onda(pal=_p, seed=1030 + _i), "dura": 12}
    EFEITOS[f"rt_corte_{_n}"] = {**EFEITOS["corte"], "quadros": lua(pal=_p, seed=1040 + _i, arco=170, grosso=.42)}
    EFEITOS[f"rt_paginas_{_n}"] = dict(quadros=rt_paginas(_p, seed=1050 + _i), tam=(64, 64), dura=16, bones=[RAIZ] + [pe(f"p{i}", 44, 44, 64, 64, i * 60, (0, -22, 0)) for i in range(3)], anim={"raiz": giro(90)})
EFEITOS["rt_tique"] = dict(quadros=rt_estrela4(OURO), tam=(48, 48), dura=9, bones=[RAIZ] + _gd_cruz(30, 48, 2), anim={"raiz": {"scale": 1.0}})
for _i, (_n, _f, _p) in enumerate((("pagina", "pagina", OURO), ("lasca", "lasca", GELO), ("lamina", "lamina", GELO), ("tinta", "gota", TINTA))):
    EFEITOS[f"rt_{_n}"] = _cle_voa(rt_bola_quadros(_p, _f, seed=1060 + _i), 18 if _n != "lamina" else 34, 36, 32, 64, 80)
# o que cai no lugar marcado, em 0,6 s
for _n, _f, _p in (("cai_pagina", "pagina", OURO), ("cai_lasca", "lasca", GELO), ("cai_tinta", "gota", TINTA)):
    EFEITOS[f"rt_{_n}"] = dict(quadros=[q.transpose(Image.FLIP_TOP_BOTTOM) for q in rt_bola_quadros(_p, _f, seed=1070)], laco=10, tam=(32, 64), dura=13,
                               bones=[RAIZ, pe("a", 18, 36, 32, 64, 45), pe("b", 18, 36, 32, 64, -45)],
                               anim={"raiz": {"position": [0, "math.lerp(110.0, -6.0, math.min(1.0, query.life_time / 0.55))", 0]}})
EFEITOS["rt_coluna"] = dict(quadros=coluna(pal=OURO, seed=1080), tam=(96, 64), dura=12, bones=[RAIZ, aro("a", 24, 72, 0, 96, 64, 12, "raiz"), aro("b", 11, 96, 0, 96, 64, 12, "raiz")],
                            anim={"raiz": {"scale": 1.0}, "a": giro(140), "b": giro(-220)})
EFEITOS["rt_raiz"] = {**EFEITOS["picos"], "quadros": pico(seed=1081, pal=TINTA, pedra="3a2e4a 2e2440 241c34 1a1428 120e1e"), "dura": 16}
for _n in ("parado", "sair", "abaixar"):
    EFEITOS[f"rt_marca_{_n}"] = dict(quadros=rt_marca_quadros(_n), laco=10, tam=(32, 32), dura=60, bones=[RAIZ, pe("a", 13, 13, 32, 32, 0), pe("b", 13, 13, 32, 32, 90)], anim={"raiz": {"scale": 1.0}})
EFEITOS["rt_canto"] = dict(quadros=rt_roda_quadros(OURO, velas=True), laco=10, tam=(64, 64), dura=110, bones=[RAIZ, plano("a", 80, 64, y=1, pai="raiz"), plano("b", 56, 64, y=62, pai="raiz")],
                           anim={"a": giro(40), "b": giro(-70)})
EFEITOS["rt_brecha"] = dict(quadros=rt_tontos(), laco=6, tam=(32, 32), dura=44, bones=[RAIZ, plano("a", 22, 32, pai="raiz")], anim={"raiz": giro(220)})
# 256 px = 8 blocos de lado: `tam` é o raio / 4
# `longo`: o aro passa de 20 blocos e precisa da caixa de desenho grande
EFEITOS["rt_vao"] = {**_rt_chao(rt_fino(OURO), 10, 256, 128, 190), "longo": True}
# ================ FIM: o Reitor (rt_) ================


# ================ lugares de poder: o feixe (lp_) ================
# Arquivos próprios (não entram nos agregados dos outros efeitos) e sem relógio de sumiço: quem põe e tira é
# world/lugares_poder_feixe.ts. Quadro de 128x256: coluna de 48 px (ponta que se desfaz em cima, corpo que emenda embaixo),
# anel deitado de 80x80 e coroa de 80x16. Doze trechos de 8 blocos = 96 blocos de altura.
LP_N, LP_W, LP_H, LP_SEG = 8, 48, 128, 12
LP_LARG = 72  # largura no modelo (4,5 blocos): o desenho de 48 px estica, para se ler de longe
# do miolo à beira
LP_PAL = {"fogo": h("ffffff fff0b0 ffc04a f2702a c23a14 7a1c10"), "gelo": h("ffffff e9fbff b9ecf8 6fd6f0 2f9ac8 1c5a86"),
          "raio": h("ffffff efe0ff c59bff 9a4dff 6428d8 34189a"), "sombra": h("eef0ff b9a9e8 6b52b0 3d2478 22123f 0e0720")}


def _lp_pontilhado(calor, forca):
    """apaga pixels em trama 4x4 onde a força cai: a beira fica leve sem meia transparência"""
    B = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16 + 1 / 32
    y, x = np.indices(calor.shape)
    return np.where(forca > B[y % 4, x % 4], calor, 0)


def _lp_coluna(el, k):
    """um período vertical (emenda em cima com embaixo) do corpo, no quadro k; devolve (calor, força)"""
    H, W = LP_H, LP_W
    y, x = np.mgrid[0:H, 0:W] + .5
    dx = (x - W / 2) / (W / 2)
    f = k / LP_N
    tau = math.tau
    c, forca = np.zeros((H, W)), np.ones((H, W))
    ondas = lambda n, fase, v=1: np.sin((y / H * n + v * f + fase) * tau)
    if el == "fogo":
        # miolo branco, corpo que lambe para fora e línguas que sobem
        borda = .46 + .16 * ondas(2, 0) + .09 * ondas(5, .3, 2)
        d = np.abs(dx - .08 * ondas(3, .6))
        c = np.where(d < borda, np.clip(1 - d / borda * .75, .2, 1), 0)
        for s, fase in ((-1, 0.0), (1, .5), (-1, .27), (1, .77)):
            u = ((y / H * 2 + f * 2 + fase) % 1)          # sobe
            cx = s * (.42 + .4 * u + .08 * np.sin(u * tau))
            lg = .17 * np.sin(u * math.pi)
            m = np.abs(dx - cx) < lg
            c = np.where(m & (c < .5), .35 + .25 * u, c)
        c = np.where(d < .13, 1.0, c)
    elif el == "gelo":
        # haste reta de cristal, facetas inclinadas e lascas que caem devagar
        d = np.abs(dx)
        faceta = (((y / H * 4) + np.abs(dx) * .9) % 1)
        c = np.where(d < .5, np.where(faceta < .5, .62, .46), 0)
        c = np.where((d < .5) & (d > .42), .3, c)
        c = np.where((d < .5) & (faceta < .07), .85, c)
        c = np.where(d < .15, 1.0, c)
        for s, fase, raio in ((-1, .1, 5), (1, .45, 6), (-1, .7, 4), (1, .92, 4)):
            cy = ((fase - f * .5) % 1) * H
            cx = W / 2 + s * W * .39
            dist = np.abs(x - cx) * 1.7 + np.abs(((y - cy + H / 2) % H) - H / 2)
            c = np.where(dist < raio, np.where(dist < 2, 1.0, .7), c)
    elif el == "raio":
        # fio fino no meio e dois raios quebrados que pulam a cada quadro
        d = np.abs(dx)
        c = np.where(d < .1, 1.0, np.where(d < .2, .55, 0))
        for i, amp in ((0, .72), (1, .52)):
            r = np.random.default_rng(70 + k * 5 + i)
            n = 10
            xs = r.uniform(-amp, amp, n)
            xs = np.append(xs, xs[0])
            cx = np.interp(y / H * n, np.arange(n + 1), xs)
            e = np.abs(dx - cx)
            c = np.where((e < .17) & (c < .3), .3, c)
            c = np.where(e < .07, .92 if i == 0 else .75, c)
            for j in range(3):                                # garfos curtos
                y0 = r.uniform(8, H - 24)
                s = r.choice((-1, 1))
                m = (y >= y0) & (y < y0 + 16)
                alvo = np.interp(y0 / H * n, np.arange(n + 1), xs) + s * (y - y0) / 28
                c = np.where(m & (np.abs(dx - alvo) < .05) & (np.abs(alvo) < .95), .62, c)
    else:
        # fumaça escura em trança, com um filete de luar por dentro
        d = np.abs(dx)
        corpo = .5 + .1 * ondas(2, .1, -1)
        c = np.where(d < corpo, .24, 0)
        c = np.where((d < corpo) & (d > corpo - .12), .1, c)
        for fase in (0.0, 1 / 3, 2 / 3):
            a = (y / H * 2 + f + fase) * tau
            cx = .68 * np.sin(a)
            frente = np.cos(a)
            lg = .12 + .05 * frente
            m = np.abs(dx - cx) < lg
            c = np.where(m & (frente > 0), .55, np.where(m & (c == 0), .34, c))
            c = np.where((np.abs(dx - cx) < .07) & (frente > -.2), .82, c)
        c = np.where(d < .14 + .05 * ondas(4, .2, 2), .82, c)
        c = np.where(d < .07 + .03 * ondas(4, .2, 2), 1.0, c)
    forca = np.where(np.abs(dx) > .62, 1 - (np.abs(dx) - .62) * 1.6, 1.0)
    return c, forca


def _lp_anel(el, k):
    """anel deitado em volta da boca do feixe: chamas, floco, faíscas ou espiral"""
    T = 80
    y, x = np.mgrid[0:T, 0:T] + .5
    dx, dy = x - T / 2, y - T / 2
    r = np.hypot(dx, dy) / (T / 2)
    a = (np.arctan2(dy, dx) / math.tau) % 1
    f = k / LP_N
    c = np.where((r > .5) & (r < .58), .6, 0)
    c = np.where((r >= .58) & (r < .62), .35, c)
    if el == "fogo":
        p = (a * 9 + np.sin((a * 3 + f) * math.tau) * .3) % 1
        fim = .62 + .36 * np.clip(1 - np.abs(p - .5) * 2.6, 0, 1) * (.75 + .25 * math.sin(f * math.tau))
        c = np.where((r >= .6) & (r < fim), .9 - (r - .6) * 1.6, c)
    elif el == "gelo":
        p = np.abs(((a * 6 + f / 2) % 1) - .5) / 6 * math.tau * r * T / 2    # distância ao braço, em px
        c = np.where((r >= .58) & (r < .98) & (p < 2), .9, c)
        c = np.where((np.abs(r - .76) < .035) & (p < 7), .65, c)
        c = np.where((np.abs(r - .9) < .03) & (p < 5), .65, c)
    elif el == "raio":
        rr = np.random.default_rng(300 + k)
        n = 28
        rs = rr.uniform(.6, .94, n)
        rs = np.append(rs, rs[0])
        alvo = np.interp(a * n, np.arange(n + 1), rs)
        c = np.where(np.abs(r - alvo) < .035, .95, c)
        c = np.where((np.abs(r - alvo) < .08) & (c == 0), .35, c)
    else:
        for i in range(3):
            p = ((a + i / 3 + r * .9 - f / 3) % 1)
            c = np.where((r >= .6) & (r < .98) & (p < .09 * (1.1 - r) * 4), np.where(p < .03, .7, .3), c)
        c = np.where((r > .5) & (r < .55), .9, c)
    return c


def lp_quadro(el, k):
    pal = LP_PAL[el]
    im = Image.new("RGBA", (128, 256), (0, 0, 0, 0))
    c, forca = _lp_coluna(el, k)
    im.paste(pinta(_lp_pontilhado(c, forca), pal), (0, LP_H))
    ate = np.linspace(0, 1.15, LP_H)[:, None]             # a ponta: some para cima
    im.paste(pinta(_lp_pontilhado(c, np.minimum(forca, ate)), pal), (0, 0))
    anel = _lp_anel(el, k)
    im.paste(pinta(anel, pal), (LP_W, 0))
    a2 = _lp_anel(el, (k + 3) % LP_N)
    yy, xx = np.mgrid[0:16, 0:80] + .5                     # a coroa: o anel desenrolado, de pé
    ang = xx / 80 * math.tau
    raio = (1 - yy / 16 * .45) * 40
    px = np.clip((40 + np.cos(ang) * raio).astype(int), 0, 79)
    py = np.clip((40 + np.sin(ang) * raio).astype(int), 0, 79)
    coroa = a2[py, px]
    coroa[-3:] = .7
    im.paste(pinta(coroa, pal), (LP_W, 80))
    return im


def _lp_ossos(el):
    W = LP_W
    # a coluna é de blocos (gen_feixe.py, _lp_*): fica presa na torre e aparece até onde o cliente desenha o mundo
    anel = [{"origin": [-40, 1, -40], "size": [80, 0, 80], "uv": {"up": {"uv": [128, 80], "uv_size": [-80, -80]}}}]
    coroa = []
    n, raio = 16, 30
    w = 2 * raio * math.tan(math.pi / n) * 1.01
    for i in range(n):
        coroa.append({"origin": [round(-w / 2, 3), 0, -raio], "size": [round(w, 3), 16, 0], "pivot": [0, 0, 0], "rotation": [0, i * 360 / n, 0],
                      "uv": {"north": {"uv": [W + i * 5, 80], "uv_size": [5, 16]}}})
    return [{"name": "raiz", "pivot": [0, 0, 0]}, {"name": "anel", "parent": "raiz", "pivot": [0, 0, 0], "cubes": anel}, {"name": "coroa", "parent": "raiz", "pivot": [0, 0, 0], "cubes": coroa}]


# (quadros por segundo, giro do anel em graus por segundo)
LP_RITMO = {"fogo": (12, 20), "gelo": (6, 9), "raio": (14, 45), "sombra": (6, -24)}


def lp_gera():
    rcs, anims = {}, {}
    for el, (fps, gira) in LP_RITMO.items():
        n = f"lp_feixe_{el}"
        for k in range(LP_N):
            TEX.mkdir(parents=True, exist_ok=True)
            lp_quadro(el, k).save(TEX / f"{n}_{k}.png")
            grava(TEX / f"{n}_{k}.texture_set.json", {"format_version": "1.16.100", "minecraft:texture_set": {"color": f"{n}_{k}", "metalness_emissive_roughness": [0, 255, 255]}})
        grava(RP / f"models/entity/fendas_{n}.geo.json", {"format_version": "1.12.0", "minecraft:geometry": [{"description": {
            "identifier": f"geometry.fendas.{n}", "texture_width": 128, "texture_height": 256,
            "visible_bounds_width": 12, "visible_bounds_height": 110, "visible_bounds_offset": [0, 48, 0]}, "bones": _lp_ossos(el)}]})
        rcs[f"controller.render.fendas_{n}"] = {
            "arrays": {"textures": {"Array.q": [f"Texture.q{k}" for k in range(LP_N)]}}, "geometry": "Geometry.default",
            "materials": [{"*": "Material.default"}], "textures": [f"Array.q[math.mod(math.floor(query.life_time * {fps}), {LP_N})]"], "ignore_lighting": True}
        pulso = "1.0 + math.sin(query.life_time * 130.0) * 0.07"
        anims[f"animation.fendas.{n}"] = {"loop": True, "animation_length": 10, "bones": {
            "raiz": {"scale": [pulso, 1, pulso]},
            "anel": {"rotation": [0, f"query.life_time * {gira}", 0]}, "coroa": {"rotation": [0, f"query.life_time * {-gira * 2}", 0]}}}
        grava(RP / f"entity/{n}.entity.json", {"format_version": "1.10.0", "minecraft:client_entity": {"description": {
            "identifier": f"fendas:{n}", "materials": {"default": "entity_emissive_alpha"}, "textures": {f"q{k}": f"textures/entity/vfx/{n}_{k}" for k in range(LP_N)},
            "geometry": {"default": f"geometry.fendas.{n}"}, "animations": {"vive": f"animation.fendas.{n}"},
            "scripts": {"animate": ["vive"]}, "render_controllers": [f"controller.render.fendas_{n}"]}}})
        grava(BP / f"entities/{n}.json", {"format_version": "1.21.60", "minecraft:entity": {
            "description": {"identifier": f"fendas:{n}", "is_spawnable": False, "is_summonable": True, "is_experimental": False},
            "components": {"minecraft:type_family": {"family": ["fendas_lp", "inanimate"]}, "minecraft:collision_box": {"width": 0.01, "height": 0.01},
                           "minecraft:custom_hit_test": {"hitboxes": [{"width": 0.0, "height": 0.0, "pivot": [0, -60, 0]}]}, "minecraft:health": {"value": 1, "max": 1},
                           "minecraft:physics": {"has_gravity": False, "has_collision": False}, "minecraft:pushable": {"is_pushable": False, "is_pushable_by_piston": False},
                           "minecraft:damage_sensor": {"triggers": [{"cause": "all", "deals_damage": "no"}]}, "minecraft:fire_immune": {}}}})
    grava(RP / "render_controllers/fendas_lp.rc.json", {"format_version": "1.10.0", "render_controllers": rcs})
    grava(RP / "animations/fendas_lp.animation.json", {"format_version": "1.8.0", "animations": anims})
    print("gen_vfx lp_:", ", ".join(LP_RITMO))
# ================ FIM: o feixe (lp_) ================


# ================ INÍCIO: feitiços dos chefes (0.15.50 B): cl_ Clériga, ex_ Experimento, dv_ Devorador ================
EX_PAL = {"fogo": BRASA, "gelo": GELO, "raio": RAIO, "misto": ESPELHO}


def bx_aro(pal, motivo, T=96, N=8):
    """aviso redondo: a borda de fora É o limite; por dentro o sinal de quem lança, vazado"""
    r, a, x, y = _rt_polar(T)
    grande = T > 128
    quadros = []
    for k in range(N):
        t = k / N
        e = .972 if grande else .92
        c = np.where((r <= 1) & (r > e), .95, 0)
        c = np.where((r <= e) & (r > e - (.015 if grande else .045)), .2, c)
        dente = ((a + 360 * t / 12) % 30) / 30
        if motivo == "espinho":   # farpas viradas para dentro e uma roda de ouro
            c = np.maximum(c, np.where((r <= e - .04) & (r > e - .2) & (np.abs(dente - .5) < (r - (e - .2)) * 1.6), .62, 0))
            c = np.maximum(c, np.where((np.abs(r - .45) < (.006 if grande else .018)) & (((a + 90 * t) % 45) < 28), .9, 0))
        elif motivo == "frasco":  # traços de medida e um hexágono que gira
            c = np.maximum(c, np.where((r <= e - .04) & (r > e - .14) & (((a - 240 * t) % 20) < 8), .65, 0))
            ang = np.radians((a + 60 * t) % 60 - 30)
            c = np.maximum(c, np.where(np.abs(r * np.cos(ang) - .46) < .022, .75, 0))
        else:                     # raiz que ondula e folhas
            c = np.maximum(c, np.where(np.abs(r - .72 - .06 * np.sin(np.radians(a * 7 + 360 * t))) < .022, .6, 0))
            c = np.maximum(c, np.where((np.abs(r - .84) < .05 * (1 - np.abs(dente - .5) * 3)), .8, 0))
        quadros.append(pinta(c, pal))
    return quadros


def bx_trilho(pal, motivo, W=32, H=128, N=6):
    """aviso em faixa: as duas bordas são os limites; as setas correm para a frente"""
    y, x = np.mgrid[0:H, 0:W]
    u = np.abs(x + .5 - W / 2) / (W / 2)
    quadros = []
    for k in range(N):
        c = np.where(u > .86, .95, 0)
        c = np.where((u <= .86) & (u > .76), .2, c)
        seta = ((y + u * (12 if motivo != "folha" else -8) + k * 24 / N).astype(int) % 24)
        c = np.maximum(c, np.where((u <= .55) & (seta < 3), .6, 0))
        if motivo == "espinho":
            c = np.maximum(c, np.where((u <= .76) & (u > .5 + ((y % 12) / 12) * .26) & (y % 12 < 6), .7, 0))
        elif motivo == "folha":
            c = np.maximum(c, np.where(np.abs(x + .5 - W / 2 - np.sin(y * .25 + k) * 4) < 1.2, .7, 0))
        quadros.append(pinta(c, pal))
    return quadros


def bx_trapezio(pal, W=64, H=128, N=8):
    """o jato: meia largura 0,7 + 0,22 por bloco, de 0,3 a 8 (a mesma conta do golpe)"""
    y, x = np.mgrid[0:H, 0:W] + .5
    d = (H - y) / H * 8
    meia = (.7 + d * .22) / (.7 + 8 * .22) * (W / 2)
    u = np.abs(x - W / 2)
    quadros = []
    for k in range(N):
        dentro = (u <= meia) & (d >= .3)
        c = np.where(dentro & (u > meia - 2.4), .95, 0)
        c = np.where(dentro & ((y < 2.5) | (d < .55)), .95, c)
        c = np.maximum(c, np.where(dentro & (((y + u * .7 + k * 3) % 24) < 2.5) & (u < meia * .7), .55, 0))
        quadros.append(pinta(c, pal))
    return quadros


def bx_faisca(pal, seed, N=7, T=32):
    """rastro: cacos que se soltam e somem"""
    rng = np.random.default_rng(seed)
    y, x = np.mgrid[0:T, 0:T] + .5
    cx, cy, R = rng.uniform(.2, .8, 8) * T, rng.uniform(.2, .8, 8) * T, rng.uniform(2, 4.5, 8)
    quadros = []
    for k in range(N - 1):
        t = k / (N - 2)
        c = np.zeros((T, T))
        for i in range(8):
            d = np.abs(x - cx[i] - (cx[i] - T / 2) * t * .6) + np.abs(y - cy[i] - (cy[i] - T / 2) * t * .6) * .7
            c = np.maximum(c, np.where(d < R[i] * (1 - t * .7), .95 - d / 14 - t * .35, 0))
        quadros.append(pinta(c, pal))
    return quadros + [Image.new("RGBA", (T, T))]


def bx_fio(pal, seed, N=6, W=16, H=64, ramos=True):
    """raio ou fio entre dois pontos (o ciclo fecha): o comprimento é a escala"""
    rng = np.random.default_rng(seed)
    y, x = np.mgrid[0:H, 0:W] + .5
    quadros = []
    for k in range(N):
        nos = np.arange(0, H + 9, 8)
        cx = W / 2 + rng.uniform(-4, 4, len(nos))
        cx[0] = cx[-1] = W / 2
        d = np.abs(x - np.interp(y, nos, cx))
        c = np.where(d < 1.4, 1, np.where(d < 2.6, .62, 0))
        if ramos:
            c = np.maximum(c, np.where((np.abs(x - np.interp((y + 21) % H, nos, cx)) < .8) & (((y + k * 9) % 22) < 8), .45, 0))
        quadros.append(pinta(c, pal))
    return quadros


def bx_vinha(pal, N=6, W=16, H=64):
    y, x = np.mgrid[0:H, 0:W] + .5
    quadros = []
    for k in range(N):
        m = W / 2 + np.sin(y * math.pi / 16 + k * 2 * math.pi / N) * 3
        d = np.abs(x - m)
        c = np.where(d < 2.6, np.where(d < 1.2, .62, .36), 0)
        folha = ((y + k * 16 / N) % 16 < 5) & (d >= 2.6) & (d < 6 - np.abs((y + k * 16 / N) % 16 - 2.5) * 1.4)
        c = np.maximum(c, np.where(folha, .82, 0))
        quadros.append(pinta(c, pal))
    return quadros


def bx_elos(pal, N=8, W=128, H=16):
    """cinta de elos em volta de quem foi preso"""
    y, x = np.mgrid[0:H, 0:W] + .5
    quadros = []
    for k in range(N):
        c = np.zeros((H, W))
        for i in range(10):
            cx = (i * 12.8 + k * 12.8 / N * 2) % W
            larg, alt = (8, 6) if i % 2 == 0 else (6.5, 2.4)
            dx = np.minimum(np.abs(x - cx), W - np.abs(x - cx))
            r = np.hypot(dx / larg, (y - H / 2) / alt)
            c = np.where((r <= 1) & (r >= .55), .95 if i % 5 == 0 else .62, c)
        quadros.append(pinta(c, pal))
    return quadros


def bx_chao(pal, seed, T=64, N=8):
    """chão aceso ou gelado: borda cheia no raio que fere e manchas vazadas por dentro"""
    rng = np.random.default_rng(seed)
    r, a, x, y = _rt_polar(T)
    ru = rng.random((T // 4, T // 4)).repeat(4, 0).repeat(4, 1)
    quadros = []
    for k in range(N):
        n = np.roll(ru, k * 4, 0)
        c = np.where((r <= 1) & (r > .91), .8, 0)
        c = np.maximum(c, np.where((r <= .91) & (n > .62), n - .35, 0))
        c = np.maximum(c, np.where((r <= .91) & (n < .18) & ((x + y) % 2 == 0), .25, 0))
        quadros.append(pinta(c, pal))
    return quadros


def _bx(nome, quadros, tam, dura, bones, anim=None, laco=None, longo=False):
    E = dict(quadros=quadros, tam=tam, dura=dura, bones=[RAIZ] + bones, anim=anim or {"raiz": {"scale": 1.0}})
    if laco:
        E["laco"] = laco
    if longo:
        E["longo"] = True
    EFEITOS[nome] = E


def _bx_avisos(pre, pal, motivo, grande=False):
    _bx(f"{pre}_aviso", bx_aro(pal, motivo), (96, 96), 200, [plano("a", 32, 96, y=.45, pai="raiz")], laco=10)  # `tam` = raio (até 6)
    if grande:  # 256 px = 8 blocos de lado: `tam` = raio / 4
        _bx(f"{pre}_aviso_g", bx_aro(pal, motivo, 256), (256, 256), 200, [plano("a", 128, 256, y=.45, pai="raiz")], laco=10, longo=True)
    EFEITOS[f"{pre}_linha"] = _rt_faixa(bx_trilho(pal, motivo), 200)


def _bx_luzes(pre, pal, seed):
    _bx(f"{pre}_clarao", gd_estrela(7, 32, pal, seed, 7), (32, 32), 7, _gd_cruz(18, 32))
    _bx(f"{pre}_impacto", gd_estrela(9, 48, pal, seed + 1, 11, anel=True), (48, 48), 10, _gd_cruz(26, 48))


def _bx_anel(nome, pal, seed, raio):
    """o anel que abre a 10 blocos por segundo (o passo do dano) até `raio`"""
    e = f"math.max(0.1, math.min({float(raio)}, query.life_time * 10.0))"
    _bx(nome, ir_anel(pal, seed), (128, 128), int(raio * 2) + 2,
        [_ir_chao("a", 32, 32, 128, 128, 1.0, -16), _ir_chao("b", 31, 31, 128, 128, 6.0, -15.5)], {"raiz": {"scale": [e, "1.0", e]}}, laco=8, longo=True)


def _bx_fio(nome, quadros, larg, dura):
    """`longo`: 1 bloco por unidade de `fendas:longe` (vezes `tam`), na direção de `fendas:inclina`"""
    uv = {"uv": [16, 64], "uv_size": [-16, -64]}
    cubo = [{"origin": [-larg / 2, 0, -16], "size": [larg, 0, 16], "uv": {"up": uv}}]
    EFEITOS[nome] = dict(quadros=quadros, laco=12, tam=(16, 64), dura=dura, longo=True, bones=[
        RAIZ, {"name": "mira", "parent": "raiz", "pivot": [0, 0, 0]},
        {"name": "a", "parent": "mira", "pivot": [0, 0, 0], "cubes": cubo},
        {"name": "b", "parent": "mira", "pivot": [0, 0, 0], "rotation": [0, 0, 90], "cubes": cubo}],
        anim={"mira": {"rotation": ["query.property('fendas:inclina')", 0, 0]}, "a": {"scale": [1.0, 1.0, "query.property('fendas:longe')"]},
              "b": {"scale": [1.0, 1.0, "query.property('fendas:longe')"]}})


# Clériga: trevas violeta com o fio de ouro velho (os corpos cle_ de cima continuam)
_bx_avisos("cl", CLE, "espinho", grande=True)
_bx_luzes("cl", CLE, 1200)
_bx("cl_rastro", bx_faisca(CLE, 1203), (32, 32), 8, _gd_cruz(15, 32))
_bx_anel("cl_anel_requiem", CLE, 1204, 8)
_bx_anel("cl_anel_onda", CLE, 1205, 11)
_bx("cl_grilhao", bx_elos(CLE), (128, 16), 24, [aro("a", 9, 4, 4, 128, 16, 16, "raiz"), aro("b", 8, 4, 15, 128, 16, 16, "raiz")],
    {"raiz": {"scale": 1.0}, "a": giro(160), "b": giro(-200)}, laco=12)

# Experimento: um jogo por elemento
for _i, (_n, _p) in enumerate(EX_PAL.items()):
    _bx_avisos(f"ex_{_n}", _p, "frasco")
    _bx_luzes(f"ex_{_n}", _p, 1220 + _i * 4)
    _bx(f"ex_{_n}_rastro", bx_faisca(_p, 1240 + _i), (32, 32), 10, _gd_cruz(20, 32))
    _bx_fio(f"ex_{_n}_fio", bx_fio(_p, 1250 + _i), 9, 100)
    EFEITOS[f"ex_{_n}_onda"] = {**EFEITOS["onda"], "quadros": onda(pal=_p, seed=1260 + _i), "dura": 12}
_bx("ex_cone_jato", bx_trapezio(BRASA), (64, 128), 60, [_ir_chao("a", 16 * 2 * (.7 + 8 * .22), 128, 64, 128, .45)], laco=10, longo=True)
EFEITOS["ex_jato"] = {**EFEITOS["jato"], "quadros": jato(pal=BRASA, seed=1270)}
_bx("ex_chao_fogo", bx_chao(BRASA, 1271), (64, 64), 200,
    [plano("a", 32, 64, y=.3, pai="raiz")], laco=8)
_bx("ex_chao_gelo", bx_chao(GELO, 1272), (64, 64), 200, [plano("a", 32, 64, y=.35, pai="raiz")], laco=4)
_bx("ex_labareda", ir_chama(9, 24, 48, BRASA, 1273), (24, 48), 16, _ir_cruz(14, 24, 24, 48, 3))
EFEITOS["ex_espinho"] = {**EFEITOS["picos"], "quadros": pico(seed=1274, pal=GELO, pedra="dff7ff b4e4f2 7cc4dc 4896b8 2b6487"), "dura": 18}
EFEITOS["ex_lasca"] = _cle_voa(rt_bola_quadros(GELO, "lasca", seed=1275), 14, 30, 32, 64, 20)
_bx("ex_casca", faixa(seed=1276, pal=GELO), FAIXA, 250, [aro("a", 19, 7, 6, *FAIXA, pai="raiz"), aro("b", 21, 6, 30, *FAIXA, pai="raiz")],
    {"raiz": {"scale": 1.0}, "a": giro(60), "b": giro(-90)}, laco=8)

# Devorador: verde de folha, seiva e casca
_bx_avisos("dv", DEV, "folha")
_bx_luzes("dv", DEV, 1280)
_bx_fio("dv_vinha", bx_vinha(DEV), 11, 16)
_bx("dv_laco", bx_elos(DEV), (128, 16), 24, [aro("a", 9, 5, 1, 128, 16, 16, "raiz"), aro("b", 7, 4, 9, 128, 16, 16, "raiz")],
    {"raiz": {"scale": 1.0}, "a": giro(90), "b": giro(-130)}, laco=10)
_bx("dv_esporos", ir_bolhas(9, 64, DEV, 1283, 16), (64, 64), 16, _ir_cruz(44, 40, 64, 64, 3))
# ================ FIM: feitiços dos chefes (cl_, ex_, dv_) ================


# ================ INÍCIO: magias elementais com ideia própria (el_), 0.15.52 ================
# Tudo nasce no alvo, no chão ou longe do mago: em primeira pessoa nada fica sobre a mira.
EL_BRANCA = h("ffffff ffffff fff6cf ffd277 ff9a2a c23a14")


def el_carvao(N=8, T=32):
    """carvão aceso preso no corpo: miolo que pulsa, rachas e três labaredas curtas"""
    y, x = np.mgrid[0:T, 0:T] + .5
    quadros = []
    for k in range(N):
        t = k / N * math.tau
        c = np.zeros((T, T))
        dx, dy = x - T / 2, y - T * .62
        ang = np.arctan2(dy, dx)
        r = np.hypot(dx, dy)
        borda = 8 + 1.2 * np.sin(ang * 5) + .6 * math.sin(t)
        c = np.where(r < borda, .2, c)
        c = np.where(r < borda - 2, .32, c)
        racha = np.abs(np.sin(dx * .9 + np.sin(dy * .7 + t) * 1.6)) < .22
        c = np.where((r < borda - 1) & racha, .75 + .2 * math.sin(t * 2), c)
        c = np.where(r < 2.6 + math.sin(t), .98, c)
        for i, (px, alt) in enumerate(((-6, 9), (0, 14), (6, 8))):
            h_ = alt * (.75 + .25 * math.sin(t + i * 2.1))
            u = (T * .42 - y) / h_
            larg = 3.4 * np.clip(1 - u, 0, 1) ** .7
            meio = T / 2 + px + np.sin(u * 5 - t * 2 + i) * 1.8 * u
            m = (u >= 0) & (u <= 1) & (np.abs(x - meio) < larg)
            c = np.where(m, np.clip(.85 - u * .55, .15, 1), c)
        quadros.append(pinta(c, BRASA))
    return quadros


def el_lanca_cravada(N=6, W=32, H=64):
    """a lança de gelo fincada em diagonal, com um brilho que corre por ela"""
    quadros = []
    for k in range(N):
        im = Image.new("L", (W, H), 0)
        d = ImageDraw.Draw(im)
        d.polygon([(15, 60), (9, 30), (13, 6), (17, 1), (21, 8), (22, 32)], fill=150)
        d.polygon([(15, 60), (13, 28), (16, 4), (18, 30)], fill=215)
        d.polygon([(9, 34), (2, 24), (10, 27)], fill=120)
        d.polygon([(22, 36), (30, 24), (21, 29)], fill=120)
        d.line([(16, 6), (15, 54)], fill=240, width=1)
        y = 52 - k * 9
        d.polygon([(11, y), (16, y - 5), (21, y - 2), (16, y + 3)], fill=255)
        quadros.append(pinta(np.array(im) / 255.0, GELO))
    return quadros


def el_rachas(n, N=6, T=64):
    """a casca de gelo com rachas: `n` de 1 a 3, cada vez mais abertas e claras"""
    rng = np.random.default_rng(5201)
    linhas = []
    for i in range(9):
        pts = [(rng.uniform(20, 44), rng.uniform(14, 50))]
        ang = rng.uniform(0, math.tau)
        for _ in range(4):
            ang += rng.uniform(-.8, .8)
            pts.append((pts[-1][0] + math.cos(ang) * 7, pts[-1][1] + math.sin(ang) * 7))
        linhas.append(pts)
    quadros = []
    for k in range(N):
        im = Image.new("L", (T, T), 0)
        d = ImageDraw.Draw(im)
        d.polygon([(32, 2), (52, 14), (56, 46), (42, 62), (20, 61), (8, 44), (12, 16)], outline=110 + n * 20, width=2)
        for i, pts in enumerate(linhas[:n * 3]):
            d.line(pts, fill=255 if (i + k) % 4 == 0 else 190, width=2 if n == 3 and i < 4 else 1)
        for i in range(n * 3):
            cx, cy = linhas[i][-1]
            if (i + k) % 3 == 0:
                d.polygon([(cx, cy - 3), (cx + 2, cy), (cx, cy + 3), (cx - 2, cy)], fill=255)
        quadros.append(pinta(np.array(im) / 255.0, GELO))
    return quadros


def el_vagalhao(N=8, W=64, H=40):
    """a crista de água que corre rente ao chão: corpo, lábio de espuma e respingos"""
    y, x = np.mgrid[0:H, 0:W] + .5
    quadros = []
    for k in range(N):
        t = k / N * math.tau
        u = np.abs(x - W / 2) / (W / 2)
        crista = H * .34 + u ** 2 * H * .5 + np.sin(x * .33 + t) * 2.4 + np.sin(x * .12 - t * 2) * 1.6
        c = np.where((y >= crista) & (u < .97), np.clip(.72 - (y - crista) / H * 1.1, .16, .8), 0)
        c = np.where((y >= crista) & (y < crista + 3) & (u < .97), .98, c)
        veio = (np.sin((y - crista) * .9 + x * .2 - t * 2) > .75) & (y > crista + 4)
        c = np.where(veio & (c > 0), .7, c)
        rng = np.random.default_rng(5300 + k)
        for _ in range(16):
            px, py = rng.uniform(3, W - 3), rng.uniform(2, H * .45)
            c = np.where((np.abs(x - px) < 1.1) & (np.abs(y - py) < 1.6), .9, c)
        quadros.append(pinta(c, MAR))
    return quadros


def el_rocha(N=6, W=48, H=96):
    """meteoro que o mago guia: rocha rachada embaixo (à frente) e a cauda de fogo para cima"""
    y, x = np.mgrid[0:H, 0:W] + .5
    quadros = []
    for k in range(N):
        t = k / N * math.tau
        u = np.clip((H - 30 - y) / (H - 32), 0, 1)
        larg = 17 * (1 - u) ** .8
        meio = W / 2 + np.sin(u * 9 - t * 2) * 5 * u
        dd = np.abs(x - meio)
        c = np.where((y < H - 26) & (dd < larg), np.clip(.95 - dd / np.maximum(larg, 1) * .45 - u * .6, .14, 1), 0)
        dx, dy = x - W / 2, y - (H - 20)
        ang = np.arctan2(dy, dx)
        r = np.hypot(dx, dy)
        borda = 15 + 2 * np.sin(ang * 6 + 1)
        c = np.where((r < borda + 3) & (y > H - 30), .66, c)
        c = np.where(r < borda, .2, c)
        c = np.where(r < borda - 4, .3, c)
        racha = np.abs(np.sin(dx * .55 + np.sin(dy * .5 + t) * 2)) < .18
        c = np.where((r < borda - 1) & racha, .82, c)
        quadros.append(pinta(c, BRASA))
    return quadros


def _el(nome, quadros, tam, dura, bones, anim=None, laco=None):
    _bx(f"el_{nome}", quadros, tam, dura, bones, anim, laco)


def _el_luz(nome, pal, seed, lado, dura=10, pontas=11):
    _el(nome, gd_estrela(9, 48, pal, seed, pontas, anel=True), (48, 48), dura, _gd_cruz(lado, 48))


_el_pulsa = {"raiz": {"scale": "1.0 + math.sin(query.life_time * 420.0) * 0.08"}}
# fogo
_el("brasa_presa", el_carvao(), (32, 32), 400, _gd_cruz(15, 32), _el_pulsa, laco=10)
EFEITOS["el_salto"] = _cle_voa([cometa(pal=BRASA, seed=5210 + j)[0].transpose(Image.FLIP_TOP_BOTTOM) for j in range(5)], 12, 34, 32, 96, 30)
_el_luz("estouro_brasa", BRASA, 5220, 40, 11, 13)
_el_luz("branca", EL_BRANCA, 5221, 24, 8, 9)
_el("lambe", ir_chama(9, 24, 48, BRASA, 5222), (24, 48), 14, _ir_cruz(20, 40, 24, 48, 3))
_el_luz("cheio", EL_BRANCA, 5224, 52, 12, 15)
_el("meteoro", el_rocha(), (48, 96), 90, [pe(f"p{i}", 40, 80, 48, 96, i * 60, (0, -8, 0)) for i in range(3)], laco=12)
# gelo
_el("cravada", el_lanca_cravada(), (32, 64), 170, [pe("a", 14, 28, 32, 64, 0, (0, -12, 0), (38, 0, 0)), pe("b", 14, 28, 32, 64, 90, (0, -12, 0), (38, 0, 0))], laco=8)
_el_luz("estilhaco", GELO, 5230, 38, 11, 14)
for _n in (1, 2, 3):
    _el(f"racha{_n}", el_rachas(_n), (64, 64), 120, [pe(f"p{i}", 30, 30, 64, 64, i * 90, (0, -15, 7)) for i in range(4)], laco=8)
# água
_el_luz("baque", MAR, 5240, 36, 11, 12)
_el("onda", el_vagalhao(), (64, 40), 30, [pe("a", 40, 24, 64, 40, 0, (0, -1, -3), (-12, 0, 0)), pe("b", 32, 16, 64, 40, 0, (0, -1, 3), (10, 0, 0))], laco=12)
# raio
_el("carga", bx_elos(RAIO), (128, 16), 400, [aro("a", 9, 4, 2, 128, 16, 16, "raiz"), aro("b", 7, 3, 10, 128, 16, 16, "raiz")],
    {"raiz": {"scale": 1.0}, "a": giro(320), "b": giro(-420)}, laco=14)
_el("trovao", relampago(seed=5250), (48, 128), 10, [pe("a", 72, 192, 48, 128, 45), pe("b", 72, 192, 48, 128, -45)])
# ================ FIM: magias elementais (el_) ================


# ================ artefatos de história (at_), 0.15.53 ================
AT_AREIA = h("fffbe6 ffe27a ffc54a f29a22 c9701c 7a3f10")
AT_PRAGA = h("f4ffee c8ffc0 8dff8d 35c94a 1f7a35 123a22")
AT_SOM = h("ffffff e8f8ff bfe8ff 8fd0ff 4f8ed8 2c4a96")
AT_FLOR = h("ffffff ffe0f0 ffc2d8 ff6ab8 b8487c 4a5a24")
AT_ALMA = h("ffffff dffffb 8ff0ee 5fd8dc 2a8c98 123c48")
AT_NAIPES = [h("fff0d8 ffc04a ff5a1f e8361a a81c0c 4a0c08"), h("ffffff e0f8ff bfefff 4fc4ff 2878c8 123a6a"), h("ffffff fff6c0 ffe04a ffd83a b88a14 5a3c08"),
             h("ffffff ead8ff c87aff 9a3ae0 5a1ca8 25084a"), h("ffffff d8ffe4 7aff9a 25c065 12783c 083a1e")]


def _at_tela(N, W, H, desenha, pal):
    """N quadros + um vazio no fim; `desenha(d, t)` pinta o calor (0 a 255) numa tela em tons de cinza, t de 0 a 1"""
    quadros = []
    for i in range(N - 1):
        im = Image.new("L", (W, H))
        desenha(ImageDraw.Draw(im), i / (N - 2))
        quadros.append(pinta(np.asarray(im) / 255.0, pal))
    return quadros + [Image.new("RGBA", (W, H))]


def _at_disco(d, t):
    """anéis de areia que abrem do meio, com um ponteiro varrendo e grãos na borda"""
    r = 30 * min(1.0, .25 + t * 1.8)
    apaga = max(0.0, t - .65) / .35
    for k, q in enumerate((1.0, .8, .6, .42, .24)):
        v = int((150, 230, 170, 250, 205)[k] * (1 - apaga * .75))
        d.ellipse((32 - r * q, 32 - r * q, 32 + r * q, 32 + r * q), outline=v, width=3)
    a = t * math.tau * 1.4
    d.line((32, 32, 32 + r * math.cos(a), 32 + r * math.sin(a)), fill=255, width=2)
    for i in range(36):
        g = i * 2.4 + t * 3
        q = r * (1.0 - (i % 5) * .04) * (1 + apaga * .1)
        x, y = 32 + q * math.cos(g), 32 + q * math.sin(g)
        d.rectangle((x, y, x + 1, y + 1), fill=int(255 * (1 - apaga * .6)))


def _at_alfinetes(n, aperta=False):
    def f(d, t):
        for i in range(n):
            a = i * math.tau / n + .4
            r = 21 - 15 * min(1.0, t * 1.8)
            if aperta and t > .6:
                r = 6 + (t - .6) * 40
            c, s = math.cos(a), math.sin(a)
            v = int(255 * (1 - max(0, t - .7) * 2.6))
            if v <= 0:
                continue
            d.line((24 + c * r, 24 + s * r, 24 + c * (r + 9), 24 + s * (r + 9)), fill=int(v * .75), width=2)
            d.rectangle((24 + c * (r + 9) - 2, 24 + s * (r + 9) - 2, 24 + c * (r + 9) + 2, 24 + s * (r + 9) + 2), fill=v)
        if .4 < t < .75:
            q = 4 + 9 * math.sin((t - .4) / .35 * math.pi)
            d.line((24 - q, 24 - q, 24 + q, 24 + q), fill=255, width=2)
            d.line((24 - q, 24 + q, 24 + q, 24 - q), fill=255, width=2)
    return f


def _at_notas(d, t):
    for i, (x, fase) in enumerate(((10, 0), (25, .2), (38, .08))):
        u = max(0.0, t - fase) / (1 - fase)
        if u <= 0 or u > .95:
            continue
        y = 40 - u * 30
        x += math.sin(u * 7 + i * 2) * 3
        v = int(255 * (1 - max(0, u - .6) * 2))
        d.ellipse((x - 4, y - 1, x + 1, y + 3), fill=v)
        d.line((x + 1, y + 1, x + 1, y - 10), fill=v, width=1)
        d.line((x + 1, y - 10, x + 5, y - 7), fill=v, width=2)


def _at_palco(d, t):
    """roda no chão com notas girando: até onde a dança alcança (o quadro repete)"""
    d.ellipse((2, 2, 61, 61), outline=190, width=2)
    d.ellipse((8, 8, 55, 55), outline=110, width=1)
    for i in range(10):
        a = i * math.tau / 10 + t * math.tau / 10
        x, y = 32 + 26 * math.cos(a), 32 + 26 * math.sin(a)
        d.ellipse((x - 2, y - 1, x + 1, y + 2), fill=255)
        d.line((x + 1, y, x + 1, y - 5), fill=220)


def _at_espinhos(d, t):
    sobe = math.sin(min(1.0, t * 1.5) * math.pi / 2) * (1 - max(0, t - .7) * 2.4)
    for i, (x, alt, incl) in enumerate(((6, 26, -3), (13, 40, -2), (22, 52, 1), (31, 36, 3), (38, 24, 4))):
        a = alt * sobe
        if a < 2:
            continue
        d.polygon(((x - 3, 63), (x + 3, 63), (x + incl * sobe, 63 - a)), fill=130)
        d.line((x, 62, x + incl * sobe, 64 - a), fill=235, width=1)
        d.point((x + incl * sobe, 63 - a), fill=255)
        d.line((x, 63 - a * .45, x + (5 if i % 2 else -5), 63 - a * .65), fill=190, width=1)
    for i in range(10):
        y = 60 - ((t * 50 + i * 13) % 56)
        d.point(((i * 17) % 42 + 1, y), fill=int(255 * max(0, sobe)))


def _at_estouro(forma):
    """clarão que abre em raios; cada naipe tem o seu desenho no meio"""
    def f(d, t):
        r = 4 + 18 * min(1.0, t * 1.6)
        v = int(255 * (1 - max(0, t - .55) * 2.1))
        if v <= 0:
            return
        for i in range(8):
            a = i * math.tau / 8 + forma * .2 + t
            d.line((24 + math.cos(a) * r * .55, 24 + math.sin(a) * r * .55, 24 + math.cos(a) * r, 24 + math.sin(a) * r), fill=int(v * .7), width=2)
        q = 9 * (1 - max(0, t - .7) * 3)
        if q <= 1:
            return
        if forma == 0:    # chama
            d.polygon(((24 - q * .8, 24 + q * .7), (24 - q * .3, 24 - q * .2), (24, 24 - q * 1.3), (24 + q * .3, 24 - q * .2), (24 + q * .8, 24 + q * .7)), fill=v)
        elif forma == 1:  # floco
            for i in range(3):
                a = i * math.pi / 3
                d.line((24 - math.cos(a) * q, 24 - math.sin(a) * q, 24 + math.cos(a) * q, 24 + math.sin(a) * q), fill=v, width=2)
        elif forma == 2:  # sol
            d.ellipse((24 - q * .55, 24 - q * .55, 24 + q * .55, 24 + q * .55), fill=v)
        elif forma == 3:  # lua
            d.ellipse((24 - q * .8, 24 - q * .8, 24 + q * .8, 24 + q * .8), fill=v)
            d.ellipse((24 - q * .2, 24 - q, 24 + q * 1.2, 24 + q * .4), fill=0)
        else:             # folha em cruz
            d.rectangle((24 - q * .25, 24 - q * .9, 24 + q * .25, 24 + q * .9), fill=v)
            d.rectangle((24 - q * .9, 24 - q * .25, 24 + q * .9, 24 + q * .25), fill=v)
    return f


def _at_alma(d, t):
    v = int(255 * (1 - max(0, t - .6) * 2.4))
    r = 3 + 17 * t
    d.ellipse((24 - r, 24 - r, 24 + r, 24 + r), outline=int(v * .6), width=2)
    for i in range(7):
        a = i * math.tau / 7 - t * 2
        x, y = 24 + math.cos(a) * r, 24 + math.sin(a) * r - t * 8
        d.polygon(((x - 2, y), (x, y - 6), (x + 2, y)), fill=v)
        d.ellipse((x - 2, y - 2, x + 2, y + 2), fill=v)


def _at_face(qual):
    """o rosto que aparece e cresce: riso em arco, choro com lágrimas, fúria de sobrancelha caída"""
    def f(d, t):
        v = int(255 * (1 - max(0, t - .65) * 2.7))
        if v <= 0:
            return
        k = .55 + .45 * min(1.0, t * 2.2)
        P = lambda x, y: (24 + x * k, 24 + y * k)
        d.polygon([P(-15, -18), P(15, -18), P(17, -2), P(10, 14), P(0, 21), P(-10, 14), P(-17, -2)], fill=int(v * .55), outline=v)
        for l in (-1, 1):
            if qual == 2:
                d.polygon([P(l * 3, -3), P(l * 11, -9), P(l * 9, -2)], fill=0)
                d.line([P(l * 2, -5), P(l * 13, -14)], fill=v, width=3)
            elif qual == 1:
                d.ellipse([*P(min(l * 3, l * 11), -9), *P(max(l * 3, l * 11), -3)], fill=0)
                d.line([P(l * 2, -13), P(l * 12, -9)], fill=v, width=2)
                y = -1 + 14 * ((t * 2 + (l + 1) * .2) % 1)
                d.ellipse([*P(l * 7 - 2, y), *P(l * 7 + 2, y + 4)], fill=v)
            else:
                d.arc([*P(min(l * 2, l * 12), -12), *P(max(l * 2, l * 12), -1)], 200, 340, fill=0, width=3)
        if qual == 0:
            d.chord([*P(-10, -2), *P(10, 14)], 10, 170, fill=0)
        elif qual == 1:
            d.arc([*P(-8, 7), *P(8, 19)], 200, 340, fill=0, width=3)
        else:
            d.polygon([P(-9, 7), P(9, 7), P(6, 15), P(-6, 15)], fill=0)
            for x in (-4, 3):
                d.polygon([P(x, 7), P(x + 2, 11), P(x + 4, 7)], fill=v)
    return f


def _at_cruz(nome, quadros, lado, T, dura):
    _bx(nome, quadros, (T, T), dura, _gd_cruz(lado, T))


_at_cruz("at_prega", _at_tela(9, 48, 48, _at_alfinetes(3), AT_PRAGA), 20, 48, 10)
_at_cruz("at_aperta", _at_tela(12, 48, 48, _at_alfinetes(9, True), AT_PRAGA), 34, 48, 14)
_at_cruz("at_notas", _at_tela(12, 48, 48, _at_notas, AT_SOM), 24, 48, 16)
_at_cruz("at_alma_bate", _at_tela(10, 48, 48, _at_alma, AT_ALMA), 30, 48, 11)
for _i in range(5):
    _at_cruz(f"at_naipe_{_i}", _at_tela(10, 48, 48, _at_estouro(_i), AT_NAIPES[_i]), 28, 48, 12)
for _i, (_n, _p) in enumerate((("riso", AT_NAIPES[2]), ("choro", AT_NAIPES[1]), ("furia", AT_NAIPES[0]))):
    _at_cruz(f"at_face_{_n}", _at_tela(12, 48, 48, _at_face(_i), _p), 26, 48, 16)
_bx("at_disco", _at_tela(16, 64, 64, _at_disco, AT_AREIA), (64, 64), 22, [plano("a", 32, 64, y=.5, pai="raiz")])
_bx("at_palco", [pinta(np.asarray(q.convert("L")) / 255 * (np.asarray(q)[..., 3] > 0), AT_SOM) for q in _at_tela(9, 64, 64, _at_palco, AT_SOM)[:-1]], (64, 64), 122,
    [plano("a", 32, 64, y=.4, pai="raiz")], laco=10)
_bx("at_espinhos", _at_tela(11, 44, 64, _at_espinhos, AT_FLOR), (44, 64), 18, [pe(f"p{i}", 22, 32, 44, 64, i * 60, (0, 0, 0)) for i in range(3)])

# as formas de ataque (caixas), a bailarina e o fantasma que ficam, e o que voa
for _h in ("tempo", "maldicao", "musica", "vida", "destino", "almas", "mascara"):
    EFEITOS[f"at_forma_{_h}"] = dict(m3d=(ART.carrega(_h).ataque, "ataca", 256), dura=18)
EFEITOS["at_bailarina"] = dict(m3d=(ART.carrega("musica").dancarina, "danca", 256), dura=124)
EFEITOS["at_fantasma"] = dict(m3d=(ART.carrega("almas").cacador, "caca", 256), dura=124)
_AT_TIROS = {"tempo": ("tempo", "tiro"), "maldicao": ("maldicao", "tiro"), "musica": ("musica", "tiro"), "vida": ("vida", "tiro"), "almas": ("almas", "tiro"),
             **{f"carta{i}": ("destino", f"tiro_{i}") for i in range(5)}, **{f"face{i}": ("mascara", f"tiro_{i}") for i in range(3)}}
for _n, (_h, _f) in _AT_TIROS.items():
    VOO[f"at_{_n}"] = (24, 0, 0)
    EFEITOS[f"tiro_at_{_n}"] = dict(m3d=(getattr(ART.carrega(_h), _f), "voa", 128), dura=int(46 / 24 * 20) + 3, longo=True, voo=24)
# ================ FIM: artefatos de história (at_) ================


# ================ preparos da Alquimia (pr_): frascos no ar, áreas no chão, goles, óleo e os olhos de coruja ================
PR_NEVOA = h("f2f0fa d6d2e6 b4aecb 938daf 757093 5a5678")
PR_ACIDO = h("faffd8 dcf76a a8e034 6fb51f 3f7a18 22470f")
PR_LODO = h("e6f7a0 a7cf52 6f9a35 4a7028 2f4a1c 1c2c12")
PR_OURO = h("ffffff fff3c4 ffd76a e0a02c 9a6418 5c3a0e")
PR_BRUXA = h("fff0ff e3b0ff b266e0 7c38ac 4e1f75 2a0f45")


def _pr_alfa(quadros, a):
    """meia transparência de verdade (entity_alphablend)"""
    for q in quadros:
        q.putalpha(q.getchannel("A").point(lambda v: a if v else 0))
    return quadros


def _pr_tela(N, W, H, desenha, pal):
    return _at_tela(N + 1, W, H, desenha, pal)[:-1]  # sem o quadro vazio: estes dão a volta


def _pr_nuvem(seed):
    rng = np.random.default_rng(seed)
    bolhas = [(rng.uniform(12, 52), rng.uniform(22, 44), rng.uniform(7, 13), rng.uniform(0, 6.3)) for _ in range(9)]

    def f(d, t):
        for x, y, r, fase in bolhas:
            dx, dy = math.cos(t * 6.283 + fase) * 3, math.sin(t * 6.283 + fase) * 2
            for k, v in ((1.0, 110), (.68, 170), (.36, 230)):
                rr = r * k
                d.ellipse([x + dx - rr, y + dy - rr - r * (1 - k) * .4, x + dx + rr, y + dy + rr - r * (1 - k) * .4], fill=v)
    return f


def _pr_poca(seed, bolhas, rachas=False):
    """poça de 128 px (8 blocos): beira irregular, miolo com manchas e bolhas que estouram (ou rachaduras de gelo)"""
    rng = np.random.default_rng(seed)
    borda = [rng.uniform(.84, 1.0) for _ in range(28)]
    pts = [(rng.uniform(0, 6.283), rng.uniform(5, 52), rng.random(), rng.uniform(2, 5)) for _ in range(bolhas)]

    def f(d, t):
        fora = [(64 + math.cos(i / 28 * 6.283) * 63 * b, 64 + math.sin(i / 28 * 6.283) * 63 * b) for i, b in enumerate(borda)]
        d.polygon(fora, outline=150, width=3)
        for k in range(28):
            x, y = fora[k]
            d.line([x, y, 64 + (x - 64) * .82, 64 + (y - 64) * .82], fill=110, width=2)
        for a, r, fase, tam in pts:
            x, y = 64 + math.cos(a) * r, 64 + math.sin(a) * r
            u = (t + fase) % 1
            if rachas:
                px, py = x, y
                for k in range(3):
                    nx, ny = px + math.cos(a + (k % 2 - .5) * 1.3) * 7, py + math.sin(a + (k % 2 - .5) * 1.3) * 7
                    d.line([px, py, nx, ny], fill=200 if u < .8 else 255, width=1)
                    px, py = nx, ny
                if u > .8:
                    d.line([x - 2, y, x + 2, y], fill=255); d.line([x, y - 2, x, y + 2], fill=255)
            elif u < .75:
                rr = tam * (.3 + u)
                d.ellipse([x - rr, y - rr, x + rr, y + rr], outline=220, width=1)
                d.point((x - rr * .4, y - rr * .4), fill=255)
            else:
                for k in range(5):
                    q = k * 1.256
                    d.point((x + math.cos(q) * tam * 1.6, y + math.sin(q) * tam * 1.6), fill=255)
        # manchas do fundo, ralas, para o chão aparecer
        for k in range(150):
            x, y = 64 + math.cos(k * 2.4) * (k ** .5) * 4.3, 64 + math.sin(k * 2.4) * (k ** .5) * 4.3
            if (k + int(t * 6)) % 3 == 0:
                d.rectangle([x, y, x + 2, y + 1], fill=85 if k % 2 else 120)
    return f


def _pr_fumo(d, t):
    for k in range(4):
        u = (t + k / 4) % 1
        x, y, r = 5 + k * 7 + math.sin(u * 6 + k) * 2, 30 - u * 26, 1 + 2.5 * math.sin(u * math.pi)
        d.ellipse([x - r, y - r, x + r, y + r], fill=int(230 - u * 120))


def _pr_cristais(d, t):
    for x, alt, larg in ((7, 20, 4), (15, 30, 5), (24, 16, 4)):
        topo = 32 - alt
        d.polygon([(x - larg, 31), (x - larg * .5, topo + 6), (x, topo), (x + larg * .6, topo + 7), (x + larg, 31)], fill=150)
        d.line([x, topo, x - 1, 31], fill=235, width=1)
        if int(t * 8) % 4 == x % 4:
            d.line([x - 2, topo + 3, x + 2, topo + 3], fill=255); d.line([x, topo + 1, x, topo + 5], fill=255)


def _pr_estilhaco(d, t):
    for k in range(11):
        a = k * .571 + .2
        r = 4 + 26 * t * (1 + (k % 3) * .2)
        x, y = 32 + math.cos(a) * r, 32 + math.sin(a) * r + 18 * t * t
        s = 3.5 * (1 - t) + .5
        d.polygon([(x, y - s), (x + s * .7, y + s * .5), (x - s, y + s * .2)], fill=int(255 - 90 * t))
    if t < .3:
        d.ellipse([22, 22, 42, 42], outline=255, width=2)


def _pr_bolhas(d, t):
    for k in range(6):
        x, y = 4 + (k * 7) % 24, 26 - t * 18 - (k % 3) * 3
        r = 2.6 * math.sin(math.pi * min(1, t + .15 * (k % 2)))
        if r > .5:
            d.ellipse([x - r, y - r, x + r, y + r], outline=230)
            d.point((x, y - r - 2), fill=255)


def _pr_gole(subindo, seed):
    """cinta de 128x64 em volta do corpo: brilhos sobem e somem"""
    rng = np.random.default_rng(seed)
    pts = [(rng.uniform(0, 128), rng.uniform(0, .5), rng.uniform(.6, 1.0)) for _ in range(26)]

    def f(d, t):
        for x, atraso, forca in pts:
            u = (t - atraso * .6) / .7
            if not 0 <= u <= 1:
                continue
            y = 60 - 54 * u * forca if subindo else 4 + 54 * u * forca
            s = 1 + 3 * math.sin(math.pi * u)
            d.line([x, y - s, x, y + s], fill=int(255 * forca)); d.line([x - s * .6, y, x + s * .6, y], fill=int(230 * forca))
            d.point((x, y + s + 2), fill=130)
    return f


def _pr_toque_fogo(d, t):
    for k, x in enumerate((10, 16, 23)):
        alt = (16 - abs(k - 1) * 5) * math.sin(math.pi * min(1, t + .18))
        if alt > 1:
            d.polygon([(x - 4, 26), (x - 2, 26 - alt * .6), (x + 1 - k, 26 - alt), (x + 2, 26 - alt * .5), (x + 4, 26)], fill=150)
            d.polygon([(x - 2, 26), (x, 26 - alt * .5), (x + 2, 26)], fill=245)


def _pr_toque_gelo(d, t):
    r = 3 + 12 * min(1, t * 1.6)
    for k in range(6):
        a = k * 1.047
        x, y = 16 + math.cos(a) * r, 16 + math.sin(a) * r
        d.line([16 + math.cos(a) * r * .35, 16 + math.sin(a) * r * .35, x, y], fill=int(255 - 80 * t), width=2 if t < .6 else 1)
        d.line([x, y, x - math.cos(a + .7) * 4, y - math.sin(a + .7) * 4], fill=200)


def _pr_toque_sagrado(d, t):
    s = math.sin(math.pi * min(1, t + .12))
    d.polygon([(16, 16 - 15 * s), (18, 14), (16 + 11 * s, 16), (18, 18), (16, 16 + 15 * s), (14, 18), (16 - 11 * s, 16), (14, 14)], fill=170)
    d.line([16, 16 - 11 * s, 16, 16 + 11 * s], fill=255, width=2)
    d.line([16 - 8 * s, 16, 16 + 8 * s, 16], fill=255, width=2)


def _pr_adubo(d, t):
    for k in range(9):
        x, y = 5 + (k * 11) % 23, 28 - 20 * ((t + k * .11) % 1)
        d.rectangle([x, y, x + 2, y + 2], fill=120 if k % 2 else 230)


def _pr_cruz(larg, alt, W, H, y=0):
    return [pe("a", larg, alt, W, H, 0, (0, y, 0)), pe("b", larg, alt, W, H, 90, (0, y, 0))]


_pr_cresce = {"raiz": {"scale": "math.min(1.0, 0.3 + query.life_time * 2.0)"}}
# o frasco arremessado é o próprio modelo 3D (art/armas/frascos_gesto.py): gira, deixa rastro e segue o arco por `fendas:inclina`
for _n in ("nevoa", "acido", "gelo"):
    EFEITOS[f"pr_voa_{_n}"] = dict(frasco=_n, dura=70, longo=True)
_puffs = [pe(f"p{i}", 62, 46, 64, 48, i * 67, (round(math.cos(i * 1.047) * 38), -4 + (i % 3) * 3, round(math.sin(i * 1.047) * 38))) for i in range(6)]
_bx("pr_nevoa", _pr_alfa(_pr_tela(8, 64, 48, _pr_nuvem(541), PR_NEVOA), 150), (64, 48), 260, _puffs + [pe("c", 70, 52, 64, 48, 20, (0, 0, 0)), pe("c2", 70, 52, 64, 48, 110, (0, 0, 0))],
    {"raiz": {"scale": "math.min(1.0, 0.25 + query.life_time * 2.5)", "rotation": [0, "query.life_time * 8.0", 0]}}, laco=5)
EFEITOS["pr_nevoa"].update(material="entity_alphablend", mer=[0, 40, 255])
_bx("pr_acido", _pr_tela(8, 128, 128, _pr_poca(542, 34), PR_ACIDO), (128, 128), 200, [plano("a", 128, 128, y=.6, pai="raiz")], _pr_cresce, laco=8)
_bx("pr_gelo", _pr_tela(8, 128, 128, _pr_poca(543, 16, True), GELO), (128, 128), 180, [plano("a", 128, 128, y=.6, pai="raiz")], _pr_cresce, laco=6)
_bx("pr_lodo", _pr_tela(8, 128, 128, _pr_poca(544, 20), PR_LODO), (128, 128), 110, [plano("a", 128, 128, y=.55, pai="raiz")], _pr_cresce, laco=6)
EFEITOS["pr_lodo"]["mer"] = [0, 20, 90]
EFEITOS["pr_acido"]["mer"] = [0, 120, 90]
_bx("pr_corroi", _at_tela(7, 32, 32, _pr_bolhas, PR_ACIDO), (32, 32), 12, _pr_cruz(20, 20, 32, 32, -8))
_bx("pr_quebra", _at_tela(8, 64, 64, _pr_estilhaco, h("ffffff e6f6ff b9d8ee 8db4d4 6a90b4 4c6a8c")), (64, 64), 10, _pr_cruz(40, 40, 64, 64, -8))
for _n, _pal, _sobe, _seed in (("gole_elixir", PR_OURO, True, 545), ("gole_bruxa", PR_BRUXA, True, 546), ("unta_fogo", BRASA, False, 547), ("unta_gelo", GELO, False, 548), ("unta_sagrado", PR_OURO, False, 549)):
    _bx(f"pr_{_n}", _at_tela(11, 128, 64, _pr_gole(_sobe, _seed), _pal), (128, 64), 18, [aro("a", 11, 32, 0, 128, 64, pai="raiz")])
for _n, _f, _pal in (("fogo", _pr_toque_fogo, BRASA), ("gelo", _pr_toque_gelo, GELO), ("sagrado", _pr_toque_sagrado, PR_OURO)):
    _bx(f"pr_toque_{_n}", _at_tela(6, 32, 32, _f, _pal), (32, 32), 8, _pr_cruz(20, 20, 32, 32, -10))
_bx("pr_adubo", _at_tela(8, 32, 32, _pr_adubo, h("e6f7a0 a7cf52 8a9a4a 8a5a30 62341f 3a2418")), (32, 32), 14, _pr_cruz(16, 16, 32, 32))


def _pr_olho(d, t):
    """olho de coruja: abre, pisca e a pupila respira (6 poses de 16 px)"""
    ab = (1, 1, 1, .5, .15, .8)[min(5, int(t * 5.99))]
    d.ellipse([1, 8 - 6 * ab, 14, 8 + 6 * ab], fill=120, outline=215)
    if ab > .3:
        r = 2 + (int(t * 6) % 2)
        d.ellipse([8 - r, 8 - r * ab, 7 + r, 7 + r * ab], fill=255)
        d.rectangle([7, 8 - 2 * ab, 8, 8 + 2 * ab], fill=30)
    for x in (2, 13):
        d.line([x, 3, x + (1 if x < 8 else -1), 1], fill=215)


def _pr_bau(d, t):
    s = 1 if int(t * 6) % 2 else 0
    d.polygon([(8, 1 - s), (14 + s, 8), (8, 14 + s), (1 - s, 8)], outline=235)
    d.rectangle([4, 6, 11, 11], fill=140, outline=215)
    d.line([4, 8, 11, 8], fill=215); d.rectangle([7, 8, 8, 9], fill=255)


PR_OLHOS = {"pr_olho": (_pr_olho, PR_OURO, .42), "pr_olho_bau": (_pr_bau, VENTO, .34)}


def pr_particulas():
    """só quem bebeu as recebe (Player.spawnParticle)"""
    for n, (f, pal, tam) in PR_OLHOS.items():
        q = _at_tela(7, 16, 16, f, pal)[:-1]
        faixa = Image.new("RGBA", (16 * len(q), 16))
        for k, im in enumerate(q):
            faixa.paste(im, (16 * k, 0))
        (RP / "textures/particle").mkdir(parents=True, exist_ok=True)
        faixa.save(RP / f"textures/particle/fendas_{n}.png")
        grava(RP / f"particles/{n}.particle.json", {"format_version": "1.10.0", "particle_effect": {
            "description": {"identifier": f"fendas:{n}", "basic_render_parameters": {"material": "particles_alpha", "texture": f"textures/particle/fendas_{n}"}},
            "components": {"minecraft:emitter_rate_instant": {"num_particles": 1}, "minecraft:emitter_lifetime_once": {"active_time": 0.05},
                           "minecraft:emitter_shape_point": {}, "minecraft:particle_lifetime_expression": {"max_lifetime": 0.3},
                           "minecraft:particle_appearance_billboard": {"size": [tam, tam], "facing_camera_mode": "lookat_xyz",
                               "uv": {"texture_width": 16 * len(q), "texture_height": 16, "flipbook": {"base_UV": [0, 0], "size_UV": [16, 16], "step_UV": [16, 0], "max_frame": len(q), "frames_per_second": 20, "loop": True}}}}}})


def pr_folha(p):
    """um quadro de cada efeito por linha, com o fundo escuro, para conferir"""
    nomes = [n for n in EFEITOS if n.startswith("pr_")]
    cel, colunas = 96, 8
    S = Image.new("RGB", (cel * colunas + 110, cel * (len(nomes) + len(PR_OLHOS))), (44, 50, 62))
    d = ImageDraw.Draw(S)
    linhas = [(n, EFEITOS[n]["quadros"]) for n in nomes] + [(n, _at_tela(7, 16, 16, f, pal)[:-1]) for n, (f, pal, _t) in PR_OLHOS.items()]
    for y, (n, qs) in enumerate(linhas):
        d.text((4, y * cel + 40), n, fill=(255, 255, 255))
        vivos = [q for q in qs if q.getbbox()]
        for x, q in enumerate(vivos[:colunas]):
            e = (cel - 4) / max(q.size)
            im = q.resize((round(q.width * e), round(q.height * e)), Image.NEAREST)
            S.paste(im, (110 + x * cel + 2, y * cel + 2), im)
    S.save(p)
# ================ FIM: preparos da Alquimia (pr_) ================


# ================ FAMÍLIAS DE INIMIGOS (fm_, 0.16.10): tiros, aviso, onda, âncora, arpão e sinais de guarda ================
# Os corpos são caixas (mesmo kit dos artefatos; frente = -Z, 16 px = 1 bloco); o que fica no chão são folhas com quadros próprios.
# Desenho apenas: quem fere é world/familias.ts. Nas folhas do chão `tam` = raio real em blocos quando o desenho é feito para ele.
_fm_f, _fm_g = projeteis_vapor.fosco, projeteis_vapor.luz


def _fm_grao(*tons, semente=0, bloco=2):
    """3 ou 4 tons em manchas de pixel duro: o primeiro domina; a face de baixo escurece"""
    cores = [ART.hexc(t) for t in tons]

    def p(f, u, v, W, H):
        k = ((u // bloco) * 73 + (v // bloco) * 151 + len(f) * 37 + semente * 19) % 11
        i = 0 if k < 6 else 1 + (k - 6) % (len(cores) - 1)
        if f == "up": i = 1 if k < 7 else i
        if f == "down": i = min(len(cores) - 1, 2)
        return cores[i]
    return p


def _fm_3d(faz, dura, tam=128, segue=False):
    """`segue`: o script leva pelo ar e `fendas:inclina` dá o arfar"""
    E = dict(m3d=(faz, "vive", tam), dura=dura)
    if segue:
        E.update(longo=True, segue=True)
    return E


def _fm_forma(m, B, solto=False):
    """`solto`: peças que nascem no mesmo ponto e se separam (estouros, elos repetidos); não há o que descolar no repouso"""
    clipes = {"vive": {"loop": True, "animation_length": 10.0, "bones": B}}
    return {"ossos": m.ossos, "caixas": m.caixas, "clipes": clipes} if solto else m.forma(clipes)


def _fm_chaves(dur, n, fn):
    """quadros-chave lineares de 0 a `dur` segundos"""
    return {str(round(dur * k / n, 3)): [round(float(v), 3) for v in fn(k / n)] for k in range(n + 1)}


# ---------------- cuspe do abutre ----------------
def fm_cuspe():
    """gota escura, bojuda na frente e afinando atrás, com veios vermelhos acesos"""
    m, B = ART.Modelo(), {}
    n = m.osso("nucleo")
    C = _fm_grao("2a1216", "4a1a20", "17090c", semente=1)
    for z, l in ((-3.6, 2.2), (-2.3, 4.2), (-.4, 5.2), (1.6, 4.0), (3.2, 2.6), (4.6, 1.4)):
        m.cx(n, (0, 0, z), (l, l, 1.9), C)
    for s in (1, -1):
        m.cx(n, (s * 2.66, .5, -.8), (.2, .7, 2.6), _fm_g("b32a30"))
        m.cx(n, (s * 2.66, -.6, .9), (.2, .6, 1.4), _fm_g("e0454a"))
        m.cx(n, (.4 * s, s * 2.66, -.4), (.7, .2, 3.0), _fm_g("b32a30"))
        m.cx(n, (s * 1.3, s * .9, -3.4), (1.0, .8, 2.0), _fm_g("8a1a24"))
    B[n] = {"rotation": [0, 0, "query.anim_time * 260"], "scale": ["1.0 + math.sin(query.anim_time * 1100) * 0.12", "1.0 - math.sin(query.anim_time * 1100) * 0.12", 1]}
    for i, (x, y, z, t) in enumerate(((.8, -.4, 8.0, 2.0), (-.9, .6, 11.4, 1.5), (.3, -.9, 14.6, 1.0))):
        o = m.osso(f"gota{i}", pivo=(x, y, z))
        m.cx(o, (x, y, z), (t, t, t * 1.4), C)
        m.cx(o, (x, y + t / 2 + .1, z), (t * .5, .2, t * .7), _fm_g("8a1a24"))
        B[o] = {"position": [0, f"math.sin(query.anim_time * 1500 + {i * 110}) * 0.8", 0]}
    return _fm_forma(m, B)


# ---------------- grilhão do besteiro ----------------
_FM_COBRE = ("a8643c", "d08a58", "6e3c26", "4f7a68")


def _fm_elo(m, o, z, deitado, T, larg=2.6, comp=3.8, e=.7):
    """um elo vazado; alterna deitado e em pé"""
    ex, ey = (1, 0) if deitado else (0, 1)
    for s in (1, -1):
        m.cx(o, (s * ex * larg / 2, s * ey * larg / 2, z), (e, e, comp), T)
    for dz in (-comp / 2, comp / 2):
        m.cx(o, (0, 0, z + dz), (e + ex * (larg - .2), e + ey * (larg - .2), e), T)


def fm_grilhao():
    """argola quadrada de cobre aberta na frente, com os elos vindo atrás"""
    m, B = ART.Modelo(), {}
    n = m.osso("nucleo")
    C = _fm_grao(*_FM_COBRE, semente=2)
    for s in (1, -1):
        m.cx(n, (s * 4.0, 0, 0), (2.0, 10.0, 2.2), C)
        m.cx(n, (0, s * 4.0, 0), (6.2, 2.0, 2.2), C)
        m.cx(n, (s * 4.0, s * 4.0, -1.3), (1.1, 1.1, .6), _fm_g("ffd8a0"))       # rebites que pegam a luz
        m.cx(n, (s * 4.95, 0, -1.25), (.45, 7.0, .4), _fm_g("8a5430"))
        m.cx(n, (0, s * 4.95, -1.25), (7.0, .45, .4), _fm_g("a86a3a"))
    m.cx(n, (0, 0, 1.9), (2.0, 2.0, 1.8), C)
    B[n] = {"rotation": ["math.sin(query.anim_time * 900) * 16", "math.sin(query.anim_time * 700) * 22", "query.anim_time * 300"]}
    r = m.osso("elos")
    E = _fm_grao("7a5240", "a87252", "4a3028", semente=3)
    for i in range(7):
        o = m.osso(f"elo{i}", pai=r, pivo=(0, 0, 4.6 + i * 3.6))
        _fm_elo(m, o, 4.6 + i * 3.6, i % 2 == 0, E)
        m.cx(o, (0, .75 if i % 2 else 1.75, 4.6 + i * 3.6), (.4, .4, 1.4), _fm_g("8a5430"))
        B[o] = {"position": [f"math.sin(query.anim_time * 1300 + {i * 60}) * {round(.12 * i, 2)}", f"math.cos(query.anim_time * 1000 + {i * 75}) * {round(.1 * i, 2)}", 0]}
    B[r] = {"scale": [1, 1, "math.min(1.0, query.anim_time * 7.0)"]}            # os elos saem da arma, não de dentro dela
    return _fm_forma(m, B)


def fm_tornozelo():
    """grilhão que fecha nos tornozelos: duas metades que batem, elo pendurado e o estalo do fecho"""
    m, B = ART.Modelo(), {}
    C = _fm_grao(*_FM_COBRE, semente=4)
    E = _fm_grao("7a5240", "a87252", "4a3028", semente=5)
    for s, nome in ((1, "esq"), (-1, "dir")):
        o = m.osso(nome)
        m.cx(o, (s * 4.9, 3.0, 0), (1.4, 2.4, 6.6), C)
        m.cx(o, (s * 5.75, 4.0, 0), (.4, .5, 6.4), _fm_g("b8743e"))
        for z in (-3.75, 3.75):
            m.cx(o, (s * 2.5, 4.0, z), (4.0, .5, .3), _fm_g("b8743e"))
        for z in (-3.0, 3.0):
            m.cx(o, (s * 2.5, 3.0, z), (4.2, 2.2, 1.4), C)
        m.cx(o, (s * 5.75, 2.8, -1.4), (.3, 1.0, 1.0), _fm_g("ffd8a0"))
        B[o] = {"position": {"0.0": [s * 7, 4, 0], "0.12": [s * 6, 2, 0], "0.2": [0, 0, 0], "0.25": [s * .7, 0, 0], "0.3": [0, 0, 0]}}
    c = m.osso("corrente", pivo=(0, 2.4, 3.6))
    for i in range(3):
        m.cx(c, (i * .15, 2.2 - i * .55, 4.6 + i * 2.0), (2.0 if i % 2 else .8, .8 if i % 2 else 1.8, 2.4), E)
    B[c] = {"scale": {"0.0": [0, 0, 0], "0.2": [0, 0, 0], "0.28": [1, 1, 1]}, "rotation": [0, "math.sin(query.anim_time * 520) * 10", 0]}
    t = m.osso("estalo", pivo=(0, 3, -3.8))
    for x, y in ((-2.4, 4.8), (2.4, 4.8), (0, 5.8)):
        m.cx(t, (x, y, -3.8), (.8, 1.4, .5), _fm_g("ffc070"))
    B[t] = {"scale": {"0.0": [0, 0, 0], "0.18": [0, 0, 0], "0.22": [1.3, 1.3, 1], "0.42": [0, 0, 0]}}
    return _fm_forma(m, B)


# ---------------- brasa da catapulta ----------------
def fm_brasa():
    """bloco de carvão rachado em brasa, rolando, com as chamas sempre para cima"""
    m, B = ART.Modelo(), {}
    n = m.osso("nucleo")
    C = _fm_grao("241c1a", "3a2c26", "140f0e", "4a241a", semente=6)
    m.cx(n, (0, 0, 0), (9.0, 9.0, 9.0), C)
    for x, y, z, t in ((4.2, 3.6, -3.4, 3.0), (-4.0, -3.8, 3.2, 3.4), (-3.6, 4.0, 3.8, 2.6)):
        m.cx(n, (x, y, z), (t, t, t), C)
    for eixo in range(3):
        for s in (1, -1):
            u, v = [k for k in range(3) if k != eixo]
            for du, dv, lu, lv, cor in ((-2.4, 1.8, 1.0, 3.2, "d8501c"), (-.4, .2, 4.0, 1.0, "ffc04a"), (2.0, -1.8, 1.0, 3.0, "f2702a")):
                c, t = [0, 0, 0], [0, 0, 0]
                c[eixo], c[u], c[v] = s * 4.55, du * s, dv
                t[eixo], t[u], t[v] = .2, lu, lv
                m.cx(n, c, t, _fm_g(cor))
    B[n] = {"rotation": ["query.anim_time * 430", 0, "query.anim_time * 250"]}
    for i, (x, y, z, l, a) in enumerate(((0, 6.4, 1.0, 4.6, 6.0), (-3.2, 5.0, 2.0, 3.0, 4.4), (3.0, 5.2, -.6, 2.8, 4.0))):
        o = m.osso(f"chama{i}", pivo=(x, y - 1, z))
        m.cx(o, (x, y, z), (l, a * .45, l * .5), _fm_g("d8501c"))
        m.cx(o, (x * .9, y + a * .4, z + .6), (l * .65, a * .5, l * .4), _fm_g("f2702a"))
        m.cx(o, (x * .8, y + a * .8, z + 1.4), (l * .3, a * .4, l * .25), _fm_g("ffc04a"))
        B[o] = {"scale": [1, f"1.0 + math.sin(query.anim_time * 1900 + {i * 120}) * 0.35", 1], "rotation": [f"-10.0 + math.sin(query.anim_time * 1200 + {i * 80}) * 9", 0, 0]}
    for i, (x, y, z, t) in enumerate(((1.6, 4.0, 9.0, 1.8), (-2.0, 6.4, 13.0, 1.4), (.6, 7.6, 17.5, 1.0))):
        o = m.osso(f"fagulha{i}", pivo=(x, y, z))
        m.cx(o, (x, y, z), (t, t, t), _fm_g(("ffc04a", "f2702a", "a8301c")[i]))
        B[o] = {"position": [0, f"math.sin(query.anim_time * 1400 + {i * 130}) * 1.2", 0]}
    return _fm_forma(m, B)


def _fm_estouro(pecas, dur, seed):
    """cacos e lascas que saltam baixo para fora e assentam. `pecas` = [(n, raio px, altura px, tamanho, tinta)]"""
    def faz():
        rng = np.random.default_rng(seed)
        m, B = ART.Modelo(), {}
        i = 0
        for n, R, H, t, tinta in pecas:
            for k in range(n):
                ang = (k + rng.random() * .6) * 360 / n
                r, alto, lado = R * (.62 + .38 * rng.random()), H * (.5 + .5 * rng.random()), t * (.75 + .5 * rng.random())
                pai = m.osso(f"a{i}", giro=(0, ang, 0))
                o = m.osso(f"b{i}", pai=pai)
                m.cx(o, (0, lado / 2 + .3, 0), (lado, lado * .75, lado * 1.15), tinta)
                B[o] = {"position": _fm_chaves(dur, 7, lambda u: (0, alto * 4 * u * (1 - u), -r * (1 - (1 - u) ** 1.8))),
                        "rotation": _fm_chaves(dur, 7, lambda u: (u * 300 * (1 if k % 2 else -1), 0, 0)),
                        "scale": _fm_chaves(dur, 7, lambda u: [1 - max(0, u - .65) / .35] * 3)}
                i += 1
        return _fm_forma(m, B, solto=True)
    return faz


# ---------------- luz fria do lanterneiro ----------------
def fm_luz():
    """chaminha azul em camadas, com um rastro de cristais de gelo girando"""
    m, B = ART.Modelo(), {}
    n = m.osso("nucleo")
    for c, t, cor in (((0, 0, 0), (2.8, 2.8, 2.8), "b8ecf8"), ((0, 0, -1.9), (1.6, 1.6, 1.2), "e4f8ff"), ((0, 0, .9), (3.6, 1.2, 1.2), "7ccfec"), ((0, 0, .95), (1.2, 3.6, 1.2), "7ccfec")):
        m.cx(n, c, t, _fm_g(cor))
    B[n] = {"rotation": [0, 0, "query.anim_time * 380"]}
    f = m.osso("chama")
    for z, l, cor in ((1.8, 4.8, "7ccfec"), (4.0, 3.4, "3f9fd0"), (6.2, 2.0, "2a6fa8")):
        m.cx(f, (0, .3 * z, z), (l, .9, 2.4), _fm_g(cor))
        m.cx(f, (0, .3 * z, z + .1), (.9, l * 1.15, 2.2), _fm_g(cor))
    m.cx(f, (0, 3.6, .6), (1.6, 2.8, 1.6), _fm_g("7ccfec"))
    m.cx(f, (0, 5.6, 1.4), (.8, 1.8, .8), _fm_g("3f9fd0"))
    B[f] = {"scale": ["1.0 + math.sin(query.anim_time * 2100) * 0.18", "1.0 + math.cos(query.anim_time * 1700) * 0.22", 1]}
    r = m.osso("rasto")
    for i in range(5):
        x, y, z, t = (2.0, -1.6, .4, -1.2, .9)[i], (1.4, .2, -1.8, 1.8, -.4)[i], 8.5 + i * 3.8, 3.0 - i * .34
        o = m.osso(f"cristal{i}", pai=r, pivo=(x, y, z))
        m.cx(o, (x, y, z), (t, t, t * .5), _fm_grao("9fdcf0", "d8f4ff", "4f9cc4", semente=7 + i, bloco=1), giro=(0, 0, 45))
        m.cx(o, (x, y, z), (t * .6, t * .6, t * .62), _fm_g("5aa8d0"), giro=(0, 0, 45))
        m.cx(o, (x, y, z), (t * .3, t * 2.0, t * .3), _fm_g("b8ecf8"))
        B[o] = {"rotation": [0, f"query.anim_time * {500 + i * 70}", "query.anim_time * 300"]}
    B[r] = {"scale": [1, 1, "math.min(1.0, query.anim_time * 6.0)"]}
    return _fm_forma(m, B)


# ---------------- arpão do arpoador (parte da malha tiro_arpao da 0.16.9, enferrujado e com alga) ----------------
def fm_arpao():
    m, B = ART.Modelo(), {}
    n = m.osso("nucleo")
    F = _fm_grao("6e3a22", "94502c", "43231a", "5a5e5c", semente=8)
    P = _fm_grao("8a5a40", "b07a52", "5a3424", "767c7a", semente=9)
    m.cx(n, (0, 0, 2.0), (1.6, 1.6, 22.0), F)
    m.cx(n, (0, 0, -1.6), (2.6, 2.6, 1.6), _fm_f("3a1e14", "5a3020", "26120c"))
    for z, e in ((-10.0, 6.6), (-11.7, 4.8), (-13.4, 3.0), (-15.0, 1.3)):
        m.cx(n, (0, 0, z), (e, 1.1, 1.9), P)
        m.cx(n, (0, 0, z + .1), (.9, e * .9, 1.6), P)
    for s in (1, -1):
        m.cx(n, (s * 3.2, 0, -7.8), (1.1, 1.0, 3.4), P, giro=(0, s * -24, 0))
        m.cx(n, (0, s * 2.9, -7.8), (1.0, 1.1, 3.0), P, giro=(s * 24, 0, 0))
        m.cx(n, (s * 3.4, 0, -10.6), (.4, .5, 1.6), _fm_g("c8743a"))
        m.cx(n, (0, s * 3.1, -10.4), (.5, .4, 1.6), _fm_g("c8743a"))
        m.cx(n, (s * 1.0, 0, 3.0), (.45, .45, 13.0), _fm_g("8a4a26"))
    m.cx(n, (0, .7, -15.2), (.5, .4, 1.0), _fm_g("cfe8e0"))                    # o brilho molhado da ponta, que se vê à noite
    m.cx(n, (0, 0, 12.6), (2.6, 2.6, 1.4), _fm_f("3a1e14", "5a3020", "26120c"))
    B[n] = {"rotation": [0, 0, "math.sin(query.anim_time * 900) * 8"]}
    verde = (_fm_grao("3f6a3a", "5f8c48", "294a2c", semente=10, bloco=1), _fm_grao("55703a", "7a9a4c", "364a26", semente=11, bloco=1))
    for k, (x, y, z0, seg) in enumerate(((1.1, .4, -5.0, 4), (-1.0, -.6, 3.0, 5), (.2, 1.0, 10.0, 5))):
        pai = "art_raiz"
        for i in range(seg):
            z = z0 + i * 2.6
            o = m.osso(f"alga{k}_{i}", pai=pai, pivo=(x, y, z))
            m.cx(o, (x, y - i * .35, z + 1.5), (.45, 2.2 - i * .28, 3.0), verde[k % 2])
            m.cx(o, (x, y - i * .35 + 1.25 - i * .14, z + 1.5), (.5, .3, 2.2), _fm_g("4a7a3a"))
            B[o] = {"rotation": [f"math.sin(query.anim_time * 800 + {i * 65 + k * 90}) * 9", f"math.cos(query.anim_time * 700 + {i * 50 + k * 40}) * 13", 0]}
            pai = o
    for i, (x, y, z) in enumerate(((.9, -2.0, 6.0), (-1.3, -2.6, 16.0), (.4, -1.8, 21.0))):
        o = m.osso(f"pingo{i}", pivo=(x, y, z))
        m.cx(o, (x, y, z), (.9, 1.3, .9), _fm_g("8fd0d8"))
        B[o] = {"position": [0, f"-math.mod(query.anim_time * 14.0 + {i * 2}, 5.0)", 0]}
    return _fm_forma(m, B)


# ---------------- sino do guia: cristais na borda da onda e o contorno do sino no alto ----------------
_FM_SINO_R = 72.0                                                             # 4,5 blocos (`tam` = raio / 4,5)


def fm_onda_cristais():
    m, B = ART.Modelo(), {}
    cresce = "math.min(1.0, math.max(0.06, query.life_time / 0.4))"
    for i in range(20):
        pai = m.osso(f"a{i}", giro=(0, i * 18, 0))
        o = m.osso(f"b{i}", pai=pai)
        a = 6.0 if i % 2 == 0 else 4.0
        T = _fm_grao("9fdcf0", "d8f4ff", "4f9cc4", "2a6f98", semente=20 + i, bloco=1)
        m.cx(o, (0, a * .3, -_FM_SINO_R + 1.6), (3.2, a * .6, 2.4), T)
        m.cx(o, (0, a * .45, -_FM_SINO_R + 1.6), (1.0, a * .7, 2.7), _fm_g("4f9cc4"))
        m.cx(o, (0, a * .75, -_FM_SINO_R + 1.6), (1.8, a * .5, 1.4), T)
        m.cx(o, (0, a * 1.1, -_FM_SINO_R + 1.6), (.8, a * .3, .7), _fm_g("cdeffa"))
        B[o] = {"position": [0, 0, f"{_FM_SINO_R} * (1.0 - {cresce})"],
                "scale": [f"{cresce}", "query.life_time < 0.42 ? 1.0 : math.max(0.0, 1.0 - (query.life_time - 0.42) * 5.0)", 1]}
    return _fm_forma(m, B)


def fm_sino():
    """só o contorno do sino (duas silhuetas cruzadas e a boca), em luz de gelo, vibrando"""
    m, B = ART.Modelo(), {}
    s = m.osso("sino", pivo=(0, 14, 0))
    claro, meio = _fm_g("cdeffa"), _fm_g("7ccfec")
    perfil = ((2.6, 14.0), (3.6, 12.6), (4.2, 8.0), (5.2, 4.6), (7.6, 2.0), (8.6, .4))
    for eixo in (0, 1):
        for lado in (1, -1):
            for (x0, y0), (x1, y1) in zip(perfil, perfil[1:]):
                p0, p1 = ((lado * x0, y0, 0), (lado * x1, y1, 0))
                if eixo:
                    p0, p1 = (0, y0, lado * x0), (0, y1, lado * x1)
                m.barra(s, p0, p1, .8, .8, claro if y0 > 10 else meio, sobra=.3)
        d = (0, .9) if eixo else (.9, 0)
        m.cx(s, (0, 14.1 + eixo * .12, 0), (5.2 if not eixo else .8, .8, 5.2 if eixo else .8), claro)
    for lado in (1, -1):
        m.cx(s, (0, .5, lado * 8.5), (12.0, .9, .9), meio)
        m.cx(s, (lado * 8.5, .7, 0), (.9, .9, 12.0), meio)
        m.cx(s, (lado * 1.7, 16.0, 0), (.8, 2.8, .8), meio)
    m.cx(s, (0, 17.4, 0), (4.2, .8, .9), claro)
    bad = m.osso("badalo", pai=s, pivo=(0, 10, 0))
    m.cx(bad, (0, 6.0, 0), (.7, 8.0, .7), meio)
    m.cx(bad, (0, 1.6, 0), (2.4, 2.4, 2.4), claro)
    B[bad] = {"rotation": [0, 0, "math.sin(query.life_time * 1100) * 34.0 * math.max(0.0, 1.0 - query.life_time * 1.4)"]}
    B[s] = {"rotation": [0, 0, "math.sin(query.life_time * 2300) * 9.0 * math.max(0.0, 1.0 - query.life_time * 1.5)"],
            "scale": ["1.0 + math.sin(query.life_time * 2900) * 0.06", 1, "1.0 + math.sin(query.life_time * 2900) * 0.06"]}
    for i, lado in enumerate((1, -1)):
        o = m.osso(f"eco{i}", pivo=(0, 6, 0))
        for k, (dx, a) in enumerate(((11.0, 7.0), (13.6, 4.6))):
            m.cx(o, (lado * dx, 6, 0), (.6, a, .6), meio)
            for dy in (1, -1):
                m.cx(o, (lado * (dx - .9), 6 + dy * (a / 2 + .5), 0), (1.4, .6, .6), meio)
        B[o] = {"scale": ["0.8 + math.mod(query.life_time * 2.6, 0.5)", "0.8 + math.mod(query.life_time * 2.6, 0.5)", 1]}
    B["art_raiz"] = {"scale": {"0.0": [.6, .6, .6], "0.08": [1.1, 1.1, 1.1], "0.14": [1, 1, 1], "0.5": [1, 1, 1], "0.65": [0, 0, 0]}}
    return _fm_forma(m, B)


# ---------------- âncora do capitão ----------------
def fm_ancora():
    """âncora enferrujada de ponta à frente (-z): braços curvos com unhas, cepo atravessado e argola atrás"""
    m, B = ART.Modelo(), {}
    n = m.osso("nucleo")
    F = _fm_grao("7a4024", "a05a30", "4a2618", "5c6260", semente=12)
    E = _fm_grao("55372a", "7a4a32", "33201a", semente=13)
    m.cx(n, (0, 0, -.5), (2.6, 2.6, 19.0), F)
    m.cx(n, (0, 0, -10.6), (3.6, 3.6, 2.4), F)                                   # a coroa
    for s in (1, -1):
        for p0, p1, l in (((0, 0, -10.6), (s * 6.4, 0, -8.8), 2.8), ((s * 6.4, 0, -8.8), (s * 10.4, 0, -3.6), 2.6)):
            m.barra(n, p0, p1, l, l, F, sobra=1.2)
        m.cx(n, (s * 10.6, 0, -2.6), (5.0, 1.4, 2.8), _fm_grao("8a5236", "b87848", "5a3020", semente=14))
        m.cx(n, (s * 10.6, 0, -.4), (2.4, 1.6, 2.2), F)
        m.cx(n, (s * 10.6, .85, -3.9), (4.6, .35, .6), _fm_g("c8743a"))
        m.barra(n, (s * 1.0, 1.55, -11.4), (s * 6.4, 1.55, -9.8), .45, .45, _fm_g("a85c2c"))
        m.cx(n, (s * .9, 1.45, 0), (.45, .45, 16.0), _fm_g("8a4a26"))
        m.cx(n, (0, s * 4.2, 6.6), (1.9, 6.4, 1.9), E)                           # cepo
        m.cx(n, (1.1, s * 4.6, 6.0), (.4, 5.0, .4), _fm_g("8a4a26"))
        m.cx(n, (0, s * 7.8, 6.6), (2.8, 1.4, 2.8), F)
        m.cx(n, (s * 1.8, 0, 11.0), (1.1, 1.1, 3.8), E)
    for z in (9.2, 12.8):
        m.cx(n, (0, 0, z), (4.7, 1.0, 1.0), E)
        m.cx(n, (0, .65, z), (4.2, .3, .4), _fm_g("a86a3a"))
    m.cx(n, (.9, 1.5, -12.0), (.9, .5, .9), _fm_g("cfe8e0"))
    m.cx(n, (-8.9, .8, -3.4), (.9, .5, .9), _fm_g("8fd0d8"))
    m.cx(n, (8.9, .8, -3.4), (.9, .5, .9), _fm_g("8fd0d8"))
    a = m.osso("alga", pivo=(1.6, -1, 2))
    for i in range(3):
        m.cx(a, (1.7, -2.4 - i * 2.0, 2.0 + i * 1.2), (.4, 2.4, 1.8 - i * .4), _fm_grao("3f6a3a", "5f8c48", "294a2c", semente=15 + i, bloco=1))
    B[a] = {"rotation": ["math.sin(query.anim_time * 900) * 14", 0, 0]}
    B[n] = {"rotation": [0, 0, "45.0 + math.sin(query.anim_time * 620) * 14"]}
    return _fm_forma(m, B)


FM_ELOS = 11


def fm_corrente():
    """elos de um bloco cada, atrás da entidade para a frente (-z); aparecem até `fendas:longe` blocos"""
    m, B = ART.Modelo(), {}
    T = _fm_grao("6a564a", "9a806a", "3c3028", "7a4024", semente=16)
    for i in range(FM_ELOS):
        o = m.osso(f"trecho{i}", pivo=(0, 0, -i * 16))
        for k in range(4):
            _fm_elo(m, o, -i * 16 - 2.0 - k * 4.0, k % 2 == 0, T, larg=2.8, comp=4.4, e=.9)
            m.cx(o, (0, (.55 if k % 2 == 0 else 1.9), -i * 16 - 2.0 - k * 4.0), (.4, .35, 1.8), _fm_g("8a5a3a"))
        B[o] = {"scale": f"query.property('fendas:longe') > {i + .5} ? 1.0 : 0.0"}
    return _fm_forma(m, B)


def _fm_sobe(dur, nasce, vida):
    """0 -> 1 -> 0: sobe depressa em `nasce` e desaba até `nasce` + `vida` (frações de `dur`)"""
    def v(u):
        x = (u - nasce) / vida
        return [0.0, 0.0, 0.0] if x <= 0 or x >= 1 else [1.0, max(0.05, math.sin(math.pi * x ** .6)), 1.0]
    return _fm_chaves(dur, 16, v)


def fm_espuma():
    """cristas de água em pé que se levantam na volta da âncora, com a beira de espuma, na borda do raio de 4 blocos"""
    m, B = ART.Modelo(), {}
    for i in range(28):
        pai = m.osso(f"a{i}", giro=(0, 90 - i * 360 / 28, 0))
        o = m.osso(f"b{i}", pai=pai)
        a = (6.0, 8.5, 7.0, 10.0)[i % 4]
        m.cx(o, (0, a * .35, -62.6), (13.6, a * .7, 1.6), _fm_grao("3a8cb0", "6cc0d4", "24608c", semente=30 + i))
        m.cx(o, (1.4, a * .8, -62.9), (9.0, a * .25, 1.2), _fm_grao("6cc0d4", "b4e4e8", "3a8cb0", semente=31 + i))
        m.cx(o, (2.6, a * .98, -63.2), (5.0, 1.2, 1.3), _fm_g("8fc8d4"))
        m.cx(o, (-4.0, a + 1.8, -63.6), (1.6, 1.6, 1.6), _fm_g("b4e4e8"))
        B[o] = {"scale": _fm_sobe(.6, i / 28 * .42, .46)}
    return _fm_forma(m, B)


def fm_varre_lascas():
    """lascas de gelo que brotam na meia-volta da frente, na ordem da varrida (direita para a esquerda)"""
    m, B = ART.Modelo(), {}
    for i in range(15):
        pai = m.osso(f"a{i}", giro=(0, 90 - i * 180 / 14, 0))           # da direita de quem bate, como a folha
        o = m.osso(f"b{i}", pai=pai)
        a = (10.0, 7.0, 13.0)[i % 3]
        T = _fm_grao("9fdcf0", "d8f4ff", "4f9cc4", "2a6f98", semente=50 + i, bloco=1)
        m.cx(o, (0, a * .35, -60.0), (4.0, a * .7, 2.2), T)
        m.cx(o, (0, a * .8, -60.0), (2.0, a * .5, 1.3), T)
        m.cx(o, (0, a * .5, -60.0), (1.0, a * .8, 2.5), _fm_g("4f9cc4"))
        m.cx(o, (0, a * 1.12, -60.0), (.9, a * .25, .8), _fm_g("cdeffa"))
        B[o] = {"scale": _fm_sobe(.5, i / 15 * .22, .72)}
    return _fm_forma(m, B)


# ---------------- guarda dos protetores: um sinal por um ----------------
def fm_g_petala():
    """uma pétala do casulo se solta e cai balançando"""
    m, B = ART.Modelo(), {}
    for k, (x, atraso) in enumerate(((0.0, 0.0), (-4.5, .1))):
        o = m.osso(f"petala{k}", pivo=(x, 0, 0))
        e = 1.0 - k * .35
        for y, l, cor in ((3.6, 3.4, "8a5c98"), (1.6, 6.2, "6a4278"), (-.6, 7.0, "5a3566"), (-2.6, 5.0, "4a2a56"), (-4.2, 2.6, "3a2044")):
            m.cx(o, (x, y * e, 0), (l * e, 2.1 * e, .7), _fm_grao(cor, "9a6ca8", "3a2044", semente=40 + k, bloco=1))
            for lado in (1, -1):
                m.cx(o, (x + lado * (l * e / 2 - .35), y * e, -.5), (.6, 1.9 * e, .3), _fm_g("8a5c98"))
        m.cx(o, (x, 4.6 * e, -.5), (2.6 * e, .5, .3), _fm_g("b48ac4"))
        m.cx(o, (x, -.2 * e, -.55), (.5, 5.4 * e, .3), _fm_g("6a4278"))
        B[o] = {"position": _fm_chaves(.7, 7, lambda u: ((3 * math.sin(u * 7 + k) + u * (3 if k == 0 else -4)), 2.5 * math.sin(min(1, u * 3) * math.pi) - 15 * max(0, u - atraso) ** 1.4, -3 * u)),
                "rotation": _fm_chaves(.7, 7, lambda u: (25 * math.sin(u * 9), u * 70, 42 * math.sin(u * 8 + k * 2))),
                "scale": _fm_chaves(.7, 7, lambda u: [1 - max(0, u - .75) * 4] * 3)}
    return _fm_forma(m, B)


def fm_g_craca():
    """uma craca racha no casco: o cone se abre em duas e solta lascas"""
    m, B = ART.Modelo(), {}
    T = _fm_grao("b8b09a", "dcd4bc", "7a7466", "8a5a52", semente=50, bloco=1)
    for s, nome in ((1, "a"), (-1, "b")):
        o = m.osso(nome, pivo=(s * 1.0, -2, 0))
        for i, (l, z) in enumerate(((4.0, 0.0), (3.0, -1.4), (2.0, -2.6))):
            m.cx(o, (s * (l / 2 + .15), 0, z), (l, 6.6 - i * 1.7, 1.5), T)
        m.cx(o, (s * .5, 0, -3.3), (.7, 2.4, .4), _fm_g("8fe0e8"))
        for y, z in ((3.45, 0), (-3.45, 0)):
            m.cx(o, (s * 2.1, y, z - .4), (3.4, .35, .6), _fm_g("8a8470"))
        m.cx(o, (s * 4.35, 0, -.4), (.35, 6.0, .6), _fm_g("8a8470"))
        B[o] = {"rotation": _fm_chaves(.45, 5, lambda u: (0, 0, -s * 40 * min(1, u * 2.2))),
                "position": _fm_chaves(.45, 5, lambda u: (s * 2.6 * min(1, u * 2), -7 * u * u, 0)),
                "scale": _fm_chaves(.45, 5, lambda u: [1 - max(0, u - .6) * 2.5] * 3)}
    for i in range(6):
        a = i * 60 + 20
        o = m.osso(f"lasca{i}")
        m.cx(o, (0, 0, -3.4), (1.4, 1.1, .8), T)
        B[o] = {"position": _fm_chaves(.45, 5, lambda u: (math.cos(math.radians(a)) * 9 * u, math.sin(math.radians(a)) * 9 * u - 8 * u * u, -3 * u)),
                "scale": _fm_chaves(.45, 5, lambda u: [1 - u] * 3)}
    return _fm_forma(m, B)


def fm_quebrada():
    """guarda quebrada: o escudo de bronze racha em duas metades que se abrem e ficam rodando sobre a cabeça"""
    m, B = ART.Modelo(), {}
    T = _fm_grao("c88a3c", "e8b860", "8a5424", semente=60, bloco=1)
    borda, fio = _fm_grao("6a4420", "8a5a2c", "442a14", semente=61, bloco=1), _fm_g("ffd060")
    g = m.osso("giro")
    for s, nome in ((1, "a"), (-1, "b")):
        o = m.osso(nome, pai=g, pivo=(s * 1.0, -5, 0))
        for i, (y, l) in enumerate(((4.2, 6.0), (1.8, 6.0), (-.6, 5.2), (-3.0, 3.8), (-5.2, 2.0))):
            dente = (.0, .9, -.1, .8, .1)[i] if s > 0 else (.9, .0, .8, -.1, .7)[i]
            m.cx(o, (s * (l / 2 + dente / 2 + .1), y, 0), (l - dente, 2.4, 1.3), T)
            m.cx(o, (s * (l + .5), y, 0), (1.0, 2.4, 1.9), borda)
            m.cx(o, (s * (dente + .35), y, -.8), (.5, 2.4, .35), fio)
        m.cx(o, (s * 3.3, 5.9, 0), (6.8, 1.0, 1.9), borda)
        B[o] = {"rotation": {"0.0": [0, 0, 0], "0.08": [0, 0, s * 4], "0.18": [0, 0, -s * 24], "0.28": [0, 0, -s * 16]},
                "position": {"0.0": [0, 0, 0], "0.08": [0, 0, 0], "0.2": [s * 3.4, -.8, 0], "0.3": [s * 2.6, -.6, 0]}}
    B[g] = {"rotation": [0, "query.anim_time < 0.5 ? 0.0 : (query.anim_time - 0.5) * 130.0", 0], "position": [0, "math.sin(query.anim_time * 260) * 0.8", 0]}
    for i in range(7):
        a = i * 51
        o = m.osso(f"lasca{i}")
        m.cx(o, (0, 0, -1.4), (1.3, 1.3, .7), fio)
        B[o] = {"position": _fm_chaves(.4, 5, lambda u: (math.cos(math.radians(a)) * 13 * u, math.sin(math.radians(a)) * 13 * u - 7 * u * u, -2 * u)),
                "scale": _fm_chaves(.4, 5, lambda u: [0 if u == 0 else 1 - u] * 3)}
    B["art_raiz"] = {"scale": {"0.0": [.5, .5, .5], "0.08": [1.25, 1.25, 1.25], "0.18": [1, 1, 1]}}
    return _fm_forma(m, B)


# ---------------- folhas com quadros ----------------
FM_GOSMA = h("e0454a a82830 5a1820 3a1218 24090d 160508")
FM_FOGO = h("ffd27a f2902a d8501c a8301c 6a1c16 3a120e")
FM_FRIO = h("e4f8ff b8ecf8 7ccfec 3f9fd0 2a6fa8 16415e")
FM_AGUA = h("e2f4f2 b4e4e8 6cc0d4 3a8cb0 24608c 143a5c")


def _fm_polar(T):
    y, x = np.mgrid[0:T, 0:T] + .5
    dx, dy = x - T / 2, y - T / 2
    return np.hypot(dx, dy) / (T / 2), np.arctan2(dy, dx) / (2 * np.pi) % 1, x.astype(int), y.astype(int)


def fm_respingo(N=9, W=32, H=24):
    """a gota bate: coroa que abre, pingos em arco e tudo cai"""
    rng = np.random.default_rng(1801)
    pingos = [(rng.uniform(-1, 1), rng.uniform(.45, 1), rng.integers(2, 4)) for _ in range(9)]
    quadros = []
    for k in range(N - 1):
        t = k / (N - 2)
        c = Tela(W, H)
        abre = min(1, t * 2.6)
        alto = math.sin(math.pi * min(1, t * 1.5 + .12))
        for i in range(-3, 4):
            x = W / 2 + i * 3.6 * abre
            a = alto * (11 - abs(i) * 1.6) * (1 if i % 2 == 0 else .65)
            if a > 1:
                c.poli([(x - 2.2, H - 1), (x, H - 1 - a), (x + 2.2, H - 1)], .42 if i % 2 else .3)
        for vx, vy, r in pingos:
            x, y = W / 2 + vx * 15 * min(1, t * 1.3), H - 3 - (vy * 34 * t - 36 * t * t)
            if y < H - 1 and t < .92:
                c.d.rectangle([x, y, x + r - 1, y + r - 1], fill=int((.95 if vx > .3 else .65 if vx > -.3 else .4) * 255))
        if t < .35:
            c.oval(W / 2, H - 4, 5 * (1 - t), 2 * (1 - t), .55)
        c.oval(W / 2, H - 2, 12 * abre * (1 - .5 * t), 1.6, .32)
        quadros.append(c.rgba(FM_GOSMA))
    return _fecha(quadros, W, H)


# entity_emissive_alpha (sem Vibrant Visuals): o pixel brilha na proporção da transparência; 255 é superfície comum
FM_A_FIO, FM_A_BOLHA = 55, 100


def fm_poca(N=31, T=48):
    """poça do tamanho real (48 px = 3 blocos): a beira marca o limite até o fim; o miolo borbulha, racha e seca"""
    rng = np.random.default_rng(1802)
    r, a, x, y = _fm_polar(T)
    onda_b = np.convolve(np.tile(rng.random(40), 3), np.ones(5) / 5, "same")[40:80]
    beira = onda_b[(a * 40).astype(int) % 40]
    fora = .94 + .06 * np.clip(beira * 1.8 - .4, 0, 1)
    veio = np.zeros((T, T), bool)
    for i in range(6):
        ang, px, py = i * 1.05 + .3, T / 2, T / 2
        for _ in range(19):
            ang += rng.normal(0, .35)
            px, py = px + math.cos(ang), py + math.sin(ang)
            if 1 <= px < T - 1 and 1 <= py < T - 1:
                veio[int(py), int(px)] = True
    mancha = np.kron(rng.random((T // 3, T // 3)), np.ones((3, 3)))
    grao = rng.random((T, T))
    bolhas = [(rng.uniform(.15, .7), rng.uniform(0, 6.28), rng.uniform(0, 1), rng.uniform(.14, .26)) for _ in range(11)]
    faisca = np.convolve(np.tile(rng.random(72), 3), np.ones(3) / 3, "same")[72:144]
    faisca = faisca[(a * 72).astype(int) % 72]                                   # o fio varia em largura e tom
    quadros, mers = [], []
    for k in range(N - 1):
        t = k / (N - 2)
        abre = min(1, .45 + k * .19)
        seca = suave(.5, .95, t)
        dentro = r <= fora * abre
        calor = np.where(dentro, np.where(mancha > .62, .42, .28), 0)                 # dois tons de gosma
        calor = np.where(dentro & veio, .72 if k % 6 < 3 else .6, calor)
        aro = dentro & (r > fora * abre - .11)
        calor = np.where(aro, np.where(((a * 36).astype(int) % 3) == 0, .86, .52), calor)
        miolo_seco = dentro & ~aro & (mancha < seca * 1.15)
        calor = np.where(miolo_seco, np.where(grao < .22 * (1 - seca * .7), .2, 0), calor)
        calor = np.where(dentro & ~aro & (np.abs(r - fora * (1 - seca * .75)) < .04) & (seca > .05) & (grao < .7), .34, calor)
        acesas = np.zeros((T, T), bool)                                       # bolhas que brilham (uma em cada três)
        for n_bolha, (raio, ang, fase, dur) in enumerate(bolhas):
            u = ((k / 30 * 3 / 1.0 + fase) % 1.0) / (dur * 3)
            if u > 1 or t > .72:
                continue
            bx, by = T / 2 + math.cos(ang) * raio * T / 2, T / 2 + math.sin(ang) * raio * T / 2
            d = np.hypot(np.mgrid[0:T, 0:T][1] + .5 - bx, np.mgrid[0:T, 0:T][0] + .5 - by)
            tam = 1.2 + 2.2 * min(1, u * 1.4)
            if u < .72:
                calor = np.where((d < tam) & dentro, .48, calor)
                calor = np.where((np.abs(d - tam) < .7) & dentro, .8, calor)
                calor = np.where(np.hypot(d - d, 0) + (np.abs(np.mgrid[0:T, 0:T][1] + .5 - bx + tam * .4) < .8) * (np.abs(np.mgrid[0:T, 0:T][0] + .5 - by + tam * .4) < .8) > 0, 1, calor) if u > .3 else calor
            else:
                calor = np.where((np.abs(d - tam - 1) < .7) & dentro & (grao < .6), .95, calor)
            if n_bolha % 3 == 0:
                acesas |= (np.abs(d - (tam if u < .72 else tam + 1)) < .7) & dentro & (u >= .72) | (np.abs(d - tam) < .7) & dentro & (u < .72)
        if t > .86:
            calor = np.where(grao < (t - .86) / .14 * .8, 0, calor)
        im = np.asarray(pinta(np.clip(calor, 0, 1), FM_GOSMA)).copy()
        # o fio: 1 px (2 onde a faísca é forte), no limite da área; some junto com a poça
        fio = dentro & (r > fora * abre - (.05 + .045 * (faisca > .6)))
        if t > .86:
            fio &= grao >= (t - .86) / .14 * .8
            acesas &= im[..., 3] > 0
        forte = faisca > .45
        im[acesas] = (214, 40, 52, FM_A_BOLHA)
        im[fio & forte] = (255, 46, 58, FM_A_FIO)
        im[fio & ~forte] = (232, 30, 46, FM_A_FIO + 30)
        mer = np.zeros((T, T, 3), np.uint8)
        mer[..., 2] = 230
        mer[acesas, 1] = 140
        mer[fio, 1] = 215
        quadros.append(Image.fromarray(im))
        mers.append(Image.fromarray(mer))
    vazio = np.zeros((T, T, 3), np.uint8)
    vazio[..., 2] = 230
    return quadros + [Image.new("RGBA", (T, T))], mers + [Image.fromarray(vazio)]


def fm_aviso_brasa(N=8, T=80):
    """duas folhas lado a lado: à esquerda o aro do limite (80 px = raio 2,5), à direita o miolo que o script enche"""
    r, a, x, y = _fm_polar(T)
    xadrez = (x + y) % 2 == 0
    quadros = []
    for k in range(N):
        t = k / N
        aro = np.where((r <= 1) & (r > .935), np.where(((a * 16 + t) % 1) < .7, .82, .66), 0)
        aro = np.where((r <= .935) & (r > .89), .12, aro)
        risco = ((a * 8) % 1 < .07) & (r > .76) & (r <= .89)
        aro = np.where(risco, .55, aro)
        aro = np.where((r < .06) & xadrez, .82, aro)
        cheio = np.where((r <= 1) & (x % 4 < 2) & (y % 4 < 2), .34, 0)          # miolo vazado: o chão aparece
        cheio = np.where((r <= 1) & (r > .9), np.where(((a * 40 - t * 4) % 1) < .55, .95, .66), cheio)   # a frente que avança
        cheio = np.where((r <= .9) & (r > .82) & xadrez, .5, cheio)
        im = Image.new("RGBA", (T * 2, T))
        im.paste(pinta(aro, FM_FOGO), (0, 0)); im.paste(pinta(cheio, FM_FOGO), (T, 0))
        quadros.append(im)
    return quadros


def fm_aviso_sino(N=8, T=144):
    """onde o sino vai alcançar (144 px = raio 4,5): geada pontilhada que gira devagar e pulsa para dentro"""
    r, a, x, y = _fm_polar(T)
    quadros = []
    for k in range(N):
        t = k / N
        c = np.where((r <= 1) & (r > .955), np.where(((a * 48 + t) % 1) < .7, .82, .6), 0)
        c = np.where((r <= .955) & (r > .935), .14, c)
        dente = np.abs(((a * 24 + t / 2) % 1) - .5) * 2
        c = np.where((r <= .935) & (r > .935 - .08 * np.clip(1 - dente * 1.6, 0, 1)), .66, c)
        c = np.where((np.abs(r - (.9 - .5 * t)) < .008) & (((a * 60) % 1) < .35), .4, c)
        quadros.append(pinta(c, FM_FRIO))
    return quadros


def fm_onda(N=6, T=144, seed=1803):
    """a frente de gelo (a borda de fora é o limite do dano): cristas em lascas, três tons atrás"""
    rng = np.random.default_rng(seed)
    r, a, x, y = _fm_polar(T)
    alto = rng.random(72)
    quadros = []
    for k in range(N):
        s = (a * 72).astype(int) % 72
        meio = np.abs((a * 72) % 1 - .5) * 2
        comp = (.05 + .09 * alto[(s + k * 7) % 72]) * (1 - meio * .7)
        c = np.where((r <= 1) & (r > .962), np.where(meio < .5, .96, .76), 0)
        c = np.where((r <= .962) & (r > .962 - comp), np.where(r > .93, .62, .42), c)
        c = np.where((r <= .962 - comp) & (r > .93 - comp) & (((x // 2 + y // 2 + k) % 4) == 0), .25, c)
        quadros.append(pinta(c, FM_FRIO))
    return quadros


def fm_agua(N=13, T=128):
    """a âncora roda: arco de água que varre a volta toda (128 px = raio 4), com espuma na frente e na borda"""
    rng = np.random.default_rng(1804)
    r, a, x, y = _fm_polar(T)
    ruido = np.kron(rng.random((T // 2, T // 2)), np.ones((2, 2)))
    quadros = []
    for k in range(N - 1):
        t = k / (N - 2)
        frente = min(1.0, t * 1.9 + .1) * 1.15
        some = suave(.6, 1, t)
        atras = frente - (1 - a)                                                    # anda para a direita de quem bate
        vivo = (atras >= 0) & (atras < .62) & (r <= 1)
        cauda = np.clip(atras / .62, 0, 1)
        larg = .26 * (1 - cauda * .7)
        c = np.where(vivo & (r > 1 - larg * 1.3), .5 + .1 * np.sin(r * 30 + a * 20) - cauda * .2, 0)
        c = np.where(vivo & (r > 1 - .045 * (1.2 - cauda)), .82, c)                   # a borda é o limite
        c = np.where(vivo & (atras < .035) & (r > 1 - larg), .82, c)
        c = np.where(vivo & (np.abs(r - (.62 + .05 * np.sin(a * 37))) < .022 * (1 - cauda)), .66, c)
        c = np.where((c > 0) & (ruido < cauda * .42 + some * .85), 0, c)
        quadros.append(pinta(np.clip(c, 0, 1), FM_AGUA))
    return quadros + [Image.new("RGBA", (T, T))]


def fm_linha(N=4, W=32, H=128):
    """a faixa por onde a âncora vai: duas beiras (o limite) e elos marcados no chão correndo para a frente"""
    y, x = np.mgrid[0:H, 0:W]
    quadros = []
    for k in range(N):
        c = np.where((x < 3) | (x >= W - 3), .8, 0)
        c = np.where((x == 3) | (x == W - 4), .14, c)
        v = (y + k * 4) % 16                                                        # o alto da textura é a frente
        dx = np.abs(x + .5 - W / 2)
        elo = ((dx >= 3) & (dx < 5) & (v > 2) & (v < 12)) | ((dx < 4) & ((v == 2) | (v == 3) | (v == 11) | (v == 12)))
        c = np.where(elo, .58, c)
        c = np.where((dx < 1) & (v > 12), .5, c)
        dente = (x < 6) | (x >= W - 6)
        c = np.where(dente & (((y + k * 4 + np.abs(x + .5 - W / 2).astype(int)) % 16) < 2), .7, c)
        quadros.append(pinta(c, FM_AGUA))
    return quadros


def fm_varre(N=9, T=128):
    """o cajado varre a frente (128 px = raio 4): lâmina de geada em lascas, só na meia-volta que fere"""
    rng = np.random.default_rng(1805)
    y, x = np.mgrid[0:T, 0:T] + .5
    dx, dy = x - T / 2, T / 2 - y
    r = np.hypot(dx, dy) / (T / 2)
    ang = (np.degrees(np.arctan2(dy, dx)) + 12) / 204                              # 0 à direita, 1 à esquerda
    setor = np.clip((ang * 40).astype(int), 0, 39)
    ponta = rng.random(40)
    ruido = np.kron(rng.random((T // 2, T // 2)), np.ones((2, 2)))
    quadros = []
    for k in range(N - 1):
        t = k / (N - 2)
        frente = min(1.0, t * 2.2 + .15)
        some = suave(.45, 1, t)
        atras = frente - ang
        vivo = (ang >= 0) & (ang <= 1) & (atras >= 0) & (atras < .6) & (r <= 1)
        cauda = np.clip(atras / .6, 0, 1)
        larg = (.025 + .085 * ponta[setor]) * (1 - cauda * .6)
        c = np.where(vivo & (r > 1 - larg), np.where(r > .96, .7, .45) - cauda * .25, 0)
        c = np.where(vivo & (r > .96) & (atras < .06), .84, c)
        c = np.where(vivo & (np.abs(r - .7) < .012) & (cauda < .5), .42, c)
        c = np.where((c > 0) & (ruido < cauda * .4 + some * .9), 0, c)
        quadros.append(pinta(np.clip(c, 0, 1), FM_FRIO))
    return quadros + [Image.new("RGBA", (T, T))]


def fm_g_manto(N=9, W=32, H=40):
    """o golpe afunda no manto: ondulação em anéis quadrados de pano, com um fio roxo"""
    pano = h("b79ae0 8a6ab8 5a5e68 40444c 2a2d34 17191e")
    y, x = np.mgrid[0:H, 0:W] + .5
    d = np.maximum(np.abs(x - W / 2), np.abs(y - H / 2) * .8) + .35 * np.minimum(np.abs(x - W / 2), np.abs(y - H / 2) * .8)
    dobra = np.sin(x / 2.3) * 1.3
    quadros = []
    for k in range(N - 1):
        t = k / (N - 2)
        R = 3 + 14 * t ** .7
        c = np.zeros((H, W))
        for atraso, tom_ in ((0, .9), (4.5, .55), (8.5, .4)):
            e = np.abs(d + dobra - (R - atraso))
            c = np.where((R - atraso > 1) & (e < 1.25 - t * .5), tom_, c)
            c = np.where((R - atraso > 1) & (c == 0) & (e < 2.3 - t), .18, c)
        if t < .2:
            c = np.where(d < 2.6, .97, c)
        c = np.where(((x.astype(int) + y.astype(int) * 3) % 7) < suave(.45, 1, t) * 7, 0, c)
        quadros.append(pinta(c, pano))
    return quadros + [Image.new("RGBA", (W, H))]


# ---------------- registro ----------------
def _fm_folha(nome, quadros, tam, dura, bones, mer, anim=None, laco=None, longo=False):
    _bx(nome, quadros, tam, dura, bones, anim, laco, longo)
    EFEITOS[nome]["mer"] = [0, mer, 230]


def _fm_chao(nome, x0, lado, W, H, y, lado_px):
    """folha deitada que usa o pedaço de `lado_px` px a partir de x0 na textura"""
    return {"name": nome, "parent": "raiz", "pivot": [0, y, 0], "cubes": [
        {"origin": [-lado / 2, y, -lado / 2], "size": [lado, 0, lado], "uv": {"up": {"uv": [x0 + lado_px, lado_px], "uv_size": [-lado_px, -lado_px]}}}]}


# o que voa (o script leva)
for _n, _faz in (("cuspe", fm_cuspe), ("grilhao", fm_grilhao), ("luz", fm_luz), ("arpao", fm_arpao)):
    EFEITOS[f"fm_{_n}"] = _fm_3d(_faz, 60, segue=True)
EFEITOS["fm_brasa"] = _fm_3d(fm_brasa, 60, segue=True)
EFEITOS["fm_tornozelo"] = _fm_3d(fm_tornozelo, 60)
# impactos
_fm_cobre = _fm_grao(*_FM_COBRE, semente=70, bloco=1)
EFEITOS["fm_estouro_brasa"] = _fm_3d(_fm_estouro([(11, 38, 9, 3.6, _fm_grao("241c1a", "3a2c26", "140f0e", "a8301c", semente=71, bloco=1)),
                                                  (13, 36, 12, 1.9, _fm_g("f2702a")), (8, 24, 7, 1.5, _fm_g("ffc04a")), (6, 14, 4, 2.6, _fm_g("a8301c"))], .55, 1901), 13)
EFEITOS["fm_luz_bate"] = _fm_3d(_fm_estouro([(7, 11, 5, 2.0, _fm_grao("9fdcf0", "d8f4ff", "4f9cc4", semente=72, bloco=1)), (5, 7, 8, 1.2, _fm_g("7ccfec"))], .4, 1902), 9)
EFEITOS["fm_elo_bate"] = _fm_3d(_fm_estouro([(5, 10, 5, 2.0, _fm_cobre), (4, 7, 7, .9, _fm_g("ffc070"))], .4, 1903), 9)
EFEITOS["fm_arpao_bate"] = _fm_3d(_fm_estouro([(6, 10, 6, 1.7, _fm_grao("6e3a22", "94502c", "43231a", semente=73, bloco=1)), (8, 12, 9, 1.1, _fm_g("8fd0d8"))], .45, 1904), 10)
_fm_folha("fm_respingo", fm_respingo(), (32, 24), 9, [pe(f"p{i}", 18, 14, 32, 24, i * 60, (0, 0, 0)) for i in range(3)], 130)
# o que fica no chão: `tam` = raio real
_fm_q, _fm_m = fm_poca()
_fm_folha("fm_poca", _fm_q, (48, 48), 60, [plano("a", 32, 48, y=.3, pai="raiz")], 0)
EFEITOS["fm_poca"]["mers"] = _fm_m                                            # MER por pixel: só o fio e as bolhas emitem
# `tam` = raio; `fendas:longe` = segundos até o impacto, e o miolo (segunda metade da textura) cresce nesse tempo
_fm_folha("fm_aviso_brasa", fm_aviso_brasa(), (160, 80), 100, [
    _fm_chao("aro", 0, 32, 160, 80, .5, 80), {**_fm_chao("cheio", 80, 32, 160, 80, .35, 80), "name": "cheio"}], 175,
    {"cheio": {"scale": ["math.min(1.0, query.life_time / math.max(0.1, query.property('fendas:longe')))", "1.0",
                         "math.min(1.0, query.life_time / math.max(0.1, query.property('fendas:longe')))"]}}, laco=8, longo=True)
_fm_folha("fm_aviso_sino", fm_aviso_sino(), (144, 144), 60, [plano("a", 32, 144, y=.4, pai="raiz")], 210, laco=8)
# `tam` = raio / 4,5; cresce em 0,4 s, o mesmo passo do dano (ONDA.dura)
_fm_folha("fm_onda", fm_onda(), (144, 144), 13, [plano("a", 144, 144, y=.7, pai="raiz")], 175,
          {"raiz": {"scale": ["math.min(1.0, math.max(0.06, query.life_time / 0.4))", "1.0", "math.min(1.0, math.max(0.06, query.life_time / 0.4))"]}}, laco=12)
EFEITOS["fm_onda_cristais"] = _fm_3d(fm_onda_cristais, 13, 128)
EFEITOS["fm_sino"] = _fm_3d(fm_sino, 14)
# âncora
EFEITOS["fm_ancora"] = _fm_3d(fm_ancora, 24, segue=True)
EFEITOS["fm_corrente"] = _fm_3d(fm_corrente, 24, segue=True)
_fm_q = fm_linha()
EFEITOS["fm_linha"] = _rt_faixa(_fm_q, 60)
EFEITOS["fm_linha"]["mer"] = [0, 165, 230]
_fm_folha("fm_agua", fm_agua(), (128, 128), 12, [plano("a", 128, 128, y=5, pai="raiz")], 140)
EFEITOS["fm_espuma"] = _fm_3d(fm_espuma, 13, 256)
_fm_folha("fm_varre", fm_varre(), (128, 128), 10, [plano("a", 128, 128, y=0, pai="raiz")], 160)
EFEITOS["fm_varre_lascas"] = _fm_3d(fm_varre_lascas, 11, 128)
# guarda
_fm_folha("fm_g_manto", fm_g_manto(), (32, 40), 9, [{"name": "a", "parent": "raiz", "pivot": [0, 0, 0], "cubes": [
    {"origin": [-12, -15, 0], "size": [24, 30, 0], "uv": {"north": {"uv": [0, 0], "uv_size": [32, 40]}}}]}], 140)
EFEITOS["fm_g_petala"] = _fm_3d(fm_g_petala, 15)
EFEITOS["fm_g_gelo"] = _fm_3d(_fm_estouro([(5, 12, 6, 3.0, _fm_grao("9fdcf0", "d8f4ff", "4f9cc4", "2a6f98", semente=74, bloco=1)),
                                          (6, 9, 9, 1.4, _fm_g("b8ecf8"))], .45, 1905), 10)
EFEITOS["fm_g_craca"] = _fm_3d(fm_g_craca, 10)
EFEITOS["fm_quebrada"] = _fm_3d(fm_quebrada, 120)
# ================ FIM: famílias de inimigos (fm_) ================


# ================ INÍCIO: o Último Ator (at_, 0.16.11) — losangos de ouro (riso), água funda (choro), fogo carmim (fúria) ================
# Paletas do desenho aprovado, sem branco: o mais quente de cada uma ainda é a cor da máscara.
AT_PAL = {"riso": h("fff0a8 ffd454 f0a822 c0761a 7c400e 3c1c08"),
          "choro": h("a6c8ff 6a92e6 3f62bc 29427f 182858 0b1230"),
          "furia": h("ffc050 ff861e e04e1a b4162e 780a22 34040e")}
AT_PORCELANA = h("e8dfc8 d4c8ac b0a084 7c6c58 463a30 1a1210")
AT_CARAS = {"riso": AT_PORCELANA, "choro": h("d4e2f8 b4c8ec 8aa2d0 3f62bc 243466 0e1430"),
            "furia": h("d8402a b4261e 8c161a 640c16 3a0810 140406")}


def _at_im(W, H):
    im = Image.new("L", (W, H), 0)
    return im, ImageDraw.Draw(im)


def _at_q(im, pal):
    return pinta(np.asarray(im) / 255.0, pal)


def _at_polar(T):
    y, x = np.mgrid[0:T, 0:T] + .5
    dx, dy = x - T / 2, y - T / 2
    return np.hypot(dx, dy) / (T / 2), np.degrees(np.arctan2(dx, -dy)), x.astype(int), y.astype(int)


def _at_motivo(d, fase, x, y, ang, t, cheio=255):
    """a peça de cada máscara, apontando para `ang`: losango de arlequim, gota ou língua de fogo; `t` = tamanho"""
    ux, uy = math.cos(ang), math.sin(ang)
    p = lambda a, b: (x + ux * a - uy * b, y + uy * a + ux * b)
    if fase == "riso":
        d.polygon([p(t * 1.5, 0), p(0, t * .7), p(-t * 1.5, 0), p(0, -t * .7)], fill=int(cheio * .72))
        d.polygon([p(t * .7, 0), p(0, t * .3), p(-t * .7, 0), p(0, -t * .3)], fill=cheio)
    elif fase == "choro":
        d.polygon([p(-t * 2, 0), p(0, t * .75), p(0, -t * .75)], fill=int(cheio * .55))
        d.ellipse([x - t * .75, y - t * .75, x + t * .75, y + t * .75], fill=int(cheio * .7))
        d.ellipse([x - t * .3, y - t * .3, x + t * .2, y + t * .2], fill=cheio)
    else:
        d.polygon([p(t * 2.1, t * .25), p(t * .3, t * .35), p(t * .8, t * 1.0), p(-t, t * .5), p(-t * .4, 0), p(-t * 1.1, -t * .7), p(t * .4, -t * .45)], fill=int(cheio * .62))
        d.polygon([p(t, 0), p(-t * .3, t * .35), p(-t * .5, -t * .3)], fill=cheio)


def at_estouro(fase, T, n, N, seed, anel=False):
    """as peças saem do meio, abrem e se gastam; `anel` deixa um aro que cresce junto"""
    rng = np.random.default_rng(seed)
    pecas = [(math.tau * i / n + rng.uniform(-.25, .25), rng.uniform(.65, 1), rng.uniform(.8, 1.15)) for i in range(n)]
    quadros = []
    for k in range(N - 1):
        t = k / (N - 2)
        im, d = _at_im(T, T)
        r = T * .40 * (1 - (1 - t) ** 2)
        if t < .45:
            _at_motivo(d, fase, T / 2, T / 2, -math.pi / 2 if fase != "choro" else math.pi / 2, T * .14 * (1 - t))
        if anel and t < .8:
            d.ellipse([T / 2 - r, T / 2 - r, T / 2 + r, T / 2 + r], outline=int(170 - 90 * t), width=2 if t < .4 else 1)
        for a, v, s in pecas:
            if t > v + .1:
                continue
            _at_motivo(d, fase, T / 2 + math.cos(a) * r * v, T / 2 + math.sin(a) * r * v + (T * .18 * t * t if fase == "choro" else -T * .12 * t * t if fase == "furia" else 0),
                       a, max(1.2, T * .075 * s * (1 - t * .55)), int(255 - 70 * t))
        quadros.append(_at_q(im, AT_PAL[fase]))
    return quadros + [Image.new("RGBA", (T, T))]


def at_corte(fase, T=112, N=10, seed=2001):
    """o rastro da lâmina em meia lua (direita -> esquerda, frente no alto), rasgado com a peça da máscara"""
    rng = np.random.default_rng(seed)
    r, a, x, y = _at_polar(T)
    s = (100 - a) / 200  # 0 na direita, 1 na esquerda
    dentro = (s >= 0) & (s <= 1)
    solto = [(rng.uniform(.05, .95), rng.uniform(.55, .9), rng.uniform(.8, 1.3)) for _ in range(9)]
    quadros = []
    for k in range(N - 1):
        t = k / (N - 2)
        frente = min(1.0, .35 + t * 2.4)
        cauda = max(0.0, t * 1.5 - .5)
        vivo = dentro & (s <= frente) & (s >= cauda)
        forca = np.clip((s - cauda) / max(.05, frente - cauda), 0, 1)
        grosso = (.05 + .26 * forca) * (1 - .6 * t)
        c = np.where(vivo & (r <= .96) & (r > .96 - grosso * .35), .98, 0)
        c = np.maximum(c, np.where(vivo & (r <= .96 - grosso * .35) & (r > .96 - grosso), .62 - .2 * t, 0))
        if fase == "furia":
            serra = .05 * ((a % 13) / 13)
            c = np.maximum(c, np.where(vivo & (r <= .96 - grosso) & (r > .96 - grosso * 1.8 - serra * 3) & ((x + y) % 2 == 0), .4, 0))
        elif fase == "choro":
            c = np.maximum(c, np.where(vivo & (r <= .96 - grosso) & (r > .96 - grosso * 1.9) & ((a % 17) < 3), .38, 0))
        else:
            c = np.maximum(c, np.where(vivo & (np.abs(r - (.96 - grosso * 1.35)) < .016) & ((a % 9) < 6), .5, 0))
        im = Image.fromarray((c * 255).astype(np.uint8))
        d = ImageDraw.Draw(im)
        for pos, raio, tam in solto:
            if not cauda - .25 <= pos <= frente:
                continue
            ang = math.radians(100 - 200 * pos - 90)
            rr = T / 2 * (raio - .12 * t if fase != "furia" else raio + .1 * t)
            _at_motivo(d, fase, T / 2 + math.cos(ang) * rr, T / 2 + math.sin(ang) * rr, ang - 1.3, 3.2 * tam * (1 - t * .6), int(235 - 80 * t))
        quadros.append(_at_q(im, AT_PAL[fase]))
    return quadros + [Image.new("RGBA", (T, T))]


def at_estoque(fase, W=32, H=128, N=9):
    """a estocada: uma lança de luz com a ponta no alto e fitas atrás, que encolhe para a ponta"""
    quadros = []
    for k in range(N - 1):
        t = k / (N - 2)
        im, d = _at_im(W, H)
        fim = H * (1 - .6 * t)
        d.polygon([(W / 2, 1), (W / 2 + 6 * (1 - t), 22), (W / 2 + 1, fim), (W / 2 - 1, fim), (W / 2 - 6 * (1 - t), 22)], fill=170)
        d.polygon([(W / 2, 3), (W / 2 + 2, 22), (W / 2, fim * .7), (W / 2 - 2, 22)], fill=255)
        for lado in (-1, 1):
            pts = [(W / 2 + lado * (4 + 8 * (i / 8) + 3 * math.sin(i * 1.3 + k)), 20 + (fim - 20) * i / 8) for i in range(9)]
            d.line(pts, fill=int(120 - 40 * t), width=2)
        for i in range(4):
            _at_motivo(d, fase, W / 2 + (-1) ** i * (8 + 2 * t * 6), 30 + i * 20 + t * 14, math.pi / 2, 2.6 * (1 - t * .5), 200)
        quadros.append(_at_q(im, AT_PAL[fase]))
    return quadros + [Image.new("RGBA", (W, H))]


def at_sinal(T=48, N=8):
    """o "agora!" da finta: o brilho no gume, em ouro, um losango que gira e fecha"""
    quadros = []
    for k in range(N - 1):
        t = k / (N - 2)
        im, d = _at_im(T, T)
        a = 22 - 14 * t
        for i in range(4):
            ang = i * math.pi / 2 + t * .8
            d.polygon([(T / 2 + math.cos(ang) * a, T / 2 + math.sin(ang) * a), (T / 2 + math.cos(ang + 1.57) * 2.4, T / 2 + math.sin(ang + 1.57) * 2.4),
                       (T / 2 + math.cos(ang - 1.57) * 2.4, T / 2 + math.sin(ang - 1.57) * 2.4)], fill=255)
        r = 6 + 16 * t
        d.polygon([(T / 2, T / 2 - r), (T / 2 + r, T / 2), (T / 2, T / 2 + r), (T / 2 - r, T / 2)], outline=150)
        quadros.append(_at_q(im, AT_PAL["riso"]))
    return quadros + [Image.new("RGBA", (T, T))]


def at_brecha(T=32, N=6):
    """três losangos tontos sobre a máscara: a vez de quem bate"""
    quadros = []
    for k in range(N):
        im, d = _at_im(T, T)
        for i in range(3):
            a = i * math.tau / 3
            _at_motivo(d, "riso", 16 + 11 * math.cos(a), 16 + 11 * math.sin(a), -math.pi / 2, 3 + (i + k) % 2)
        quadros.append(_at_q(im, AT_PAL["riso"]))
    return quadros


def at_roda_chao(T=96, N=8):
    """a resposta: um aro de ouro que abre até o raio de 3,5, com losangos na beira"""
    quadros = []
    for k in range(N - 1):
        t = k / (N - 2)
        r = min(1.0, .4 + t * 1.6)
        im, d = _at_im(T, T)
        R = r * (T / 2 - 2)
        d.ellipse([T / 2 - R, T / 2 - R, T / 2 + R, T / 2 + R], outline=int(255 - 120 * t), width=3 if t < .5 else 1)
        d.ellipse([T / 2 - R * .72, T / 2 - R * .72, T / 2 + R * .72, T / 2 + R * .72], outline=int(130 - 70 * t))
        for i in range(12):
            a = i * math.tau / 12 + t * .6
            _at_motivo(d, "riso", T / 2 + math.cos(a) * R * .86, T / 2 + math.sin(a) * R * .86, a, 3.6 * (1 - t * .6), int(240 - 90 * t))
        quadros.append(_at_q(im, AT_PAL["riso"]))
    return quadros + [Image.new("RGBA", (T, T))]


def at_arrasto(T=96, N=10, seed=2007):
    """a varrida do choro: uma crista de água rente ao chão, da direita para a esquerda, 100 graus para cada lado"""
    rng = np.random.default_rng(seed)
    r, a, x, y = _at_polar(T)
    s = (100 - a) / 200
    dentro = (s >= 0) & (s <= 1)
    ruido = rng.random(360)
    n = ruido[(a.astype(int)) % 360]
    quadros = []
    for k in range(N - 1):
        t = k / (N - 2)
        frente, cauda = min(1.0, .45 + t * 2), max(0.0, t * 1.4 - .4)
        vivo = dentro & (s <= frente) & (s >= cauda)
        crista = .92 - .05 * np.sin(np.radians(a * 9 + k * 40))
        c = np.where(vivo & (np.abs(r - crista) < .045 * (1 - t * .5)), .96, 0)
        c = np.maximum(c, np.where(vivo & (r < crista) & (r > .3 + .35 * n + .2 * t) & ((x + y) % 2 == 0), .5 - .2 * t, 0))
        c = np.maximum(c, np.where(vivo & (r < crista - .12) & (r > .35) & ((a % 14) < 2), .7 - .3 * t, 0))
        c = np.maximum(c, np.where(vivo & (r > crista + .04) & (r <= 1) & (n > .72) & ((x + 2 * y) % 3 == 0), .66, 0))
        quadros.append(pinta(c, AT_PAL["choro"]))
    return quadros + [Image.new("RGBA", (T, T))]


def at_gota_marca(T=48, N=10):
    """onde a lágrima cai: o aro é o raio real; ondas fecham para o meio, onde a gota se desenha"""
    r, a, x, y = _at_polar(T)
    quadros = []
    for k in range(N):
        t = k / N
        c = np.where((r <= 1) & (r > .9), .95, 0)
        c = np.maximum(c, np.where(np.abs(r - (.86 - .7 * t)) < .05, .62, 0))
        c = np.maximum(c, np.where(np.abs(r - (.86 - .7 * ((t + .5) % 1))) < .035, .42, 0))
        c = np.maximum(c, np.where((r < .86) & (r > .2) & ((x + y) % 4 == 0), .25, 0))
        im = Image.fromarray((c * 255).astype(np.uint8))
        _at_motivo(ImageDraw.Draw(im), "choro", T / 2, T / 2 + 3, math.pi / 2, T * .11)
        quadros.append(_at_q(im, AT_PAL["choro"]))
    return quadros


def at_gota(W=32, H=64, N=5):
    """a lágrima grande que cai: corpo redondo embaixo, rastro de gotas em cima"""
    quadros = []
    for k in range(N):
        im, d = _at_im(W, H)
        d.polygon([(W / 2, 14 + k % 2 * 3), (W / 2 + 11, 45), (W / 2 - 11, 45)], fill=140)
        d.ellipse([W / 2 - 12, 36, W / 2 + 12, 61], fill=140)
        d.ellipse([W / 2 - 8, 41, W / 2 + 8, 58], fill=185)
        d.arc([W / 2 - 9, 39, W / 2 + 9, 58], 100, 190, fill=255, width=2)
        for i, px in enumerate((-6, 5, 0)):
            yy = (i * 13 + k * 5) % 30
            d.line([(W / 2 + px, yy), (W / 2 + px, yy + 7)], fill=110, width=2)
        quadros.append(_at_q(im, AT_PAL["choro"]))
    return quadros


def at_subida(T=64, N=11):
    """os braços sobem e a água vai junto"""
    rng = np.random.default_rng(2011)
    gotas = [(rng.uniform(6, T - 6), rng.uniform(0, .5), rng.uniform(.8, 1.4)) for _ in range(12)]
    quadros = []
    for k in range(N - 1):
        t = k / (N - 2)
        im, d = _at_im(T, T)
        for px, atraso, s in gotas:
            u = t - atraso
            if 0 <= u <= .6:
                _at_motivo(d, "choro", px, T - 6 - u / .6 * (T - 14), -math.pi / 2, 3.4 * s * (1 - u))
        quadros.append(_at_q(im, AT_PAL["choro"]))
    return quadros + [Image.new("RGBA", (T, T))]


# A poça é UMA folha do tamanho da arena (28 x 28 blocos, 8 px por bloco): sem ladrilho, nada se repete. As duas faixas
# (7 de largura, a cada 14) têm 7 posições, as mesmas de POCA.variantes em boss/ator_golpes.ts. Coluna = direita da
# entidade, alto da textura = frente dela (o lado da pessoa): a mesma convenção do rt_arco.
AT_POCA_S0 = (1.75, 3.5, 5.25, 7.0, 8.75, 10.5, 12.25)
AT_POCA_PX = 224


def _at_campo(seed, passo, px=AT_POCA_PX):
    """ruído liso 0..1, com manchas de uns `passo` px"""
    rng = np.random.default_rng(seed)
    n = int(px / passo) + 4
    g = Image.fromarray((rng.random((n, n)) * 255).astype(np.uint8)).resize((int(n * passo), int(n * passo)), Image.BICUBIC)
    return np.asarray(g, dtype=float)[:px, :px] / 255.0


def _at_silhueta(s0):
    """a área que molha: distância (px) até a beira, para dentro positiva; e o quanto a frente está adiante do meio"""
    S = AT_POCA_PX
    y, x = np.mgrid[0:S, 0:S] + .5
    u, t = (x - S / 2) / 8, (S / 2 - y) / 8
    l = np.mod(u - s0 + 3.5, 14)
    faixa = np.where(l < 7, np.minimum(l, 7 - l), -np.minimum(l - 7, 14 - l))
    return np.minimum(faixa, 14 - np.hypot(u, t)) * 8, t


def at_poca(s0, N=12):
    """água funda meio transparente: três tons em manchas grandes, ondulação lenta, brilhos raros e espuma na beira"""
    S = AT_POCA_PX
    y, x = np.mgrid[0:S, 0:S].astype(float)
    dist, _ = _at_silhueta(s0)
    a, b, crista = _at_campo(2101, 30), _at_campo(2102, 15), _at_campo(2103, 22)
    largura, torto, recorte = _at_campo(2104, 11), _at_campo(2105, 4), _at_campo(2107, 14)
    rng = np.random.default_rng(2106)
    brilhos = [(rng.integers(4, S - 8), rng.integers(4, S - 8), rng.uniform(0, 1), rng.integers(2, 5)) for _ in range(95)]
    quadros, mers = [], []
    for k in range(N):
        f = math.tau * k / N
        # a mesma ondulação desloca tudo: fecha o ciclo sem salto
        ix = np.clip(x + 4 * np.sin(y / 17 + f) + 2 * np.sin((x + y) / 29 - f), 0, S - 1).astype(int)
        iy = np.clip(y + 4 * np.sin(x / 21 - f) + 2 * np.sin(y / 33 + f), 0, S - 1).astype(int)
        m = a[iy, ix] * .72 + b[iy, ix] * .28
        im = np.zeros((S, S, 4), np.uint8)
        im[...] = (14, 34, 82, 168)
        im[m < .43] = (8, 20, 56, 180)
        im[m > .57] = (24, 56, 116, 164)
        im[(np.abs(crista[iy, ix] - .5) < .016) & (a[ix, iy] > .56)] = (34, 74, 136, 170)
        verde = np.full((S, S), 14, np.uint8)
        for bx, by, fase, comp in brilhos:
            u_ = (k / N + fase) % 1
            if u_ < .28 and dist[by, bx] > 6:
                im[by, bx:bx + comp] = (168, 214, 244, 225) if u_ > .07 else (96, 150, 204, 205)
                verde[by, bx:bx + comp] = 170
        # espuma: 1 a 3 px, serrilhada meio px, sem traço regular; um fio escuro por dentro a destaca
        d = dist + (recorte - .5) * 3 + (torto - .5) * 1.4
        w_ = np.clip(1.5 + (largura - .5) * 4 + .4 * np.sin(f + x / 13 + y / 19), 1, 3)
        im[(d >= w_) & (d < w_ + 2)] = (6, 14, 40, 190)
        espuma = (d >= 0) & (d < w_)
        im[espuma] = (214, 236, 250, 240)
        verde[espuma] = 120
        fora = d < 0
        im[fora] = 0
        verde[fora] = 0
        quadros.append(Image.fromarray(im))
        mers.append(Image.merge("RGB", (Image.new("L", (S, S), 0), Image.fromarray(verde), Image.new("L", (S, S), 40))))
    return quadros, mers


def at_poca_aviso(s0, N=11):
    """a mesma silhueta: contorno claro contínuo (com um fio escuro fora, para a pedra clara) e um enchimento fraco que
    avança do lado da pessoa para o fundo, isto é, de baixo para cima na tela dela"""
    S = AT_POCA_PX
    dist, t = _at_silhueta(s0)
    quadros = []
    for k in range(N):
        frente = 14 - 28 * (k + 1) / N
        dentro = dist >= 0
        im = np.zeros((S, S, 4), np.uint8)
        im[dentro] = (60, 120, 220, 34)
        cheio = dentro & (t >= frente)
        im[cheio] = (52, 118, 226, 92)
        im[dentro & (np.abs(t - frente) < .22)] = (150, 208, 255, 200)
        im[(dist < 0) & (dist >= -1.6)] = (6, 16, 48, 225)
        im[dentro & (dist < 2.4)] = (208, 240, 255, 255)
        quadros.append(Image.fromarray(im))
    return quadros


def at_alvo_furia(T=64, N=8):
    """onde o mergulho cai: aro do raio real, garras apontando para dentro, que apertam"""
    r, a, x, y = _at_polar(T)
    quadros = []
    for k in range(N):
        t = k / N
        c = np.where((r <= 1) & (r > .91), .93, 0)
        c = np.maximum(c, np.where((r <= .91) & (r > .84), .4, 0))
        im = Image.fromarray((c * 255).astype(np.uint8))
        d = ImageDraw.Draw(im)
        for i in range(8):
            ang = i * math.tau / 8
            rr = T * (.34 - .1 * t)
            _at_motivo(d, "furia", T / 2 + math.cos(ang) * rr, T / 2 + math.sin(ang) * rr, ang + math.pi, T * .07)
        d.ellipse([T / 2 - 4, T / 2 - 4, T / 2 + 4, T / 2 + 4], fill=200)
        quadros.append(_at_q(im, AT_PAL["furia"]))
    return quadros


def at_queda(T=96, N=11):
    """o impacto do mergulho: anel de línguas de fogo que abre até a beira e rachaduras em brasa"""
    rng = np.random.default_rng(2017)
    rachas = [(math.tau * i / 9 + rng.uniform(-.2, .2), rng.uniform(.6, .95), rng.uniform(-.35, .35)) for i in range(9)]
    quadros = []
    for k in range(N - 1):
        t = k / (N - 2)
        im, d = _at_im(T, T)
        R = T / 2 * min(.93, .35 + t * 1.5)
        for ang, comp, torto in rachas:
            m = (T / 2 + math.cos(ang + torto) * T * .2, T / 2 + math.sin(ang + torto) * T * .2)
            d.line([(T / 2, T / 2), m, (T / 2 + math.cos(ang) * T / 2 * comp, T / 2 + math.sin(ang) * T / 2 * comp)], fill=int(230 - 190 * t), width=2)
        if t < .75:
            for i in range(16):
                ang = i * math.tau / 16
                _at_motivo(d, "furia", T / 2 + math.cos(ang) * R * .86, T / 2 + math.sin(ang) * R * .86, ang, T * .055 * (1 - t * .7), int(255 - 120 * t))
        quadros.append(_at_q(im, AT_PAL["furia"]))
    return quadros + [Image.new("RGBA", (T, T))]


def at_trapos(T=64, N=9):
    """o rastro das asas do casaco no salto: retalhos carmim que ficam para trás"""
    rng = np.random.default_rng(2019)
    trapos = [(rng.uniform(8, T - 8), rng.uniform(10, T - 24), rng.uniform(-1, 1), rng.uniform(.7, 1.3)) for _ in range(9)]
    quadros = []
    for k in range(N - 1):
        t = k / (N - 2)
        im, d = _at_im(T, T)
        for px, py, g, s in trapos:
            w_, yy = 6 * s * (1 - t), py + 18 * t
            d.polygon([(px - w_, yy - w_ * g), (px + w_, yy + w_ * g * .5), (px + w_ * .2, yy + w_ * 1.8), (px - w_ * .3, yy + w_ * .8)], fill=int(150 - 60 * t))
            d.line([(px - w_, yy - w_ * g), (px + w_, yy + w_ * g * .5)], fill=int(230 - 90 * t))
        quadros.append(_at_q(im, AT_PAL["furia"]))
    return quadros + [Image.new("RGBA", (T, T))]


def at_leque(T=128, N=8):
    """o aviso do grito: o leque real de 70 graus, com as beiras marcadas e brasas que correm para a ponta"""
    r, a, x, y = _at_polar(T)
    setor = (np.abs(a) <= 35) & (r <= 1)
    quadros = []
    for k in range(N):
        beira = setor & ((r > .95) | ((np.abs(a) > 35 - 1.6 / np.maximum(r, .05)) & (r > .05)))
        c = np.where(beira, .93, 0)
        c = np.maximum(c, np.where(setor & (((r * 6 - k / N) % 1) < .16) & ((x + y) % 2 == 0), .55, 0))
        c = np.maximum(c, np.where(setor & ((x + 2 * y) % 7 == 0), .3, 0))
        quadros.append(pinta(c, AT_PAL["furia"]))
    return quadros


def at_labareda(W=32, H=96, N=6):
    """uma língua do grito: cabeça de fogo na ponta (o alto) e cauda que se rasga"""
    rng = np.random.default_rng(2023)
    quadros = []
    for k in range(N):
        im, d = _at_im(W, H)
        for i in range(5):
            px = W / 2 + (i - 2) * 4.4
            comp = rng.uniform(40, 88) - abs(i - 2) * 9
            d.polygon([(px - 4, 18), (px + 4, 18), (px + math.sin(k * 1.7 + i) * 5, comp)], fill=110 if i % 2 else 150)
        d.ellipse([W / 2 - 11, 4, W / 2 + 11, 30], fill=165)
        _at_motivo(d, "furia", W / 2, 16, -math.pi / 2 + math.sin(k) * .2, 8)
        d.ellipse([W / 2 - 4, 12, W / 2 + 4, 22], fill=255)
        quadros.append(_at_q(im, AT_PAL["furia"]))
    return quadros


def _at_cara(d, cx, cy, s, humor, racha=0.0):
    """a máscara de porcelana em `cx, cy` (s = meia largura): olhos e boca dizem qual é"""
    d.polygon([(cx - s, cy - s), (cx - s * .5, cy - s * 1.25), (cx + s * .5, cy - s * 1.25), (cx + s, cy - s), (cx + s * .9, cy + s * .5),
               (cx + s * .35, cy + s * 1.2), (cx - s * .35, cy + s * 1.2), (cx - s * .9, cy + s * .5)], fill=255)
    for lado in (-1, 1):
        ex = cx + lado * s * .45
        caida = {"riso": (0, -.22), "choro": (-.2, .14), "furia": (.3, -.16)}[humor]
        d.line([(ex - s * .28, cy - s * .35 + s * (caida[0] if lado > 0 else caida[1])), (ex + s * .28, cy - s * .35 + s * (caida[1] if lado > 0 else caida[0]))], fill=40, width=max(1, int(s * .22)))
        if humor == "choro":
            d.line([(ex, cy - s * .2), (ex, cy + s * .6)], fill=110, width=max(1, int(s * .16)))
    boca = [cx - s * .55, cy + s * .2, cx + s * .55, cy + s * .8]
    if humor == "riso":
        d.chord(boca, 0, 180, fill=40)
    elif humor == "choro":
        d.arc([boca[0], cy + s * .5, boca[2], cy + s * 1.0], 180, 360, fill=40, width=max(1, int(s * .2)))
    else:
        d.ellipse([cx - s * .4, cy + s * .25, cx + s * .4, cy + s * .95], fill=40)
    if racha:
        d.line([(cx + s * .1, cy - s * 1.25), (cx - s * .15, cy - s * .5), (cx + s * .2, cy), (cx - s * .1, cy + s * .6), (cx + s * .1, cy + s * 1.2)], fill=40, width=max(1, int(racha * s * .2)))


def at_mascara_quadros(humor, W=32, H=96, N=6):
    """em cima (32x32) a cara de frente; embaixo (32x64) as fitas que ela arrasta, na cor da fase"""
    quadros = []
    for k in range(N):
        cara, d = _at_im(W, 32)
        _at_cara(d, 16, 16, 12, humor)
        fitas, d2 = _at_im(W, H - 32)
        for i in range(3):
            pts = [(16 + (i - 1) * 6 + math.sin(j * .9 + k * 1.05 + i * 2) * (1 + j * .6), j * 8) for j in range(8)]
            d2.line(pts, fill=250 if i == 1 else 175, width=3 if i == 1 else 2)
        _at_motivo(d2, humor, 16 + math.sin(k) * 7, 30 + k * 5, -math.pi / 2, 3.5)
        im = Image.new("RGBA", (W, H))
        im.paste(_at_q(cara, AT_CARAS[humor]), (0, 0))
        im.paste(_at_q(fitas, AT_PAL[humor]), (0, 32))
        quadros.append(im)
    return quadros


def at_morte(T=64, N=18):
    """a máscara solta-se, racha, parte em cacos e os cacos viram brasa"""
    rng = np.random.default_rng(2029)
    quadros = []
    for k in range(5):
        im, d = _at_im(T, T)
        _at_cara(d, T / 2, T / 2 - 4, 16, "furia", racha=k / 4)
        quadros.append(_at_q(im, AT_CARAS["furia"]))
    base = quadros[-1]
    cacos = [(i, j, rng.uniform(-6, 6), rng.uniform(-3, 9)) for i in range(4) for j in range(4)]
    for k in range(1, N - 5):
        t = k / (N - 6)
        im = Image.new("RGBA", (T, T))
        for i, j, vx, vy in cacos:
            peca = base.crop((i * 16, j * 16, i * 16 + 16, j * 16 + 16))
            lado = max(1, round(16 * (1 - t * .85)))
            peca = peca.resize((lado, lado), 0)
            im.paste(peca, (int(i * 16 + vx * t * 2.2 + (16 - lado) / 2), int(j * 16 + vy * t * 2.2 + 14 * t * t + (16 - lado) / 2)), peca)
        po, d = _at_im(T, T)
        for i, j, vx, vy in cacos:
            _at_motivo(d, "furia", i * 16 + 8 + vy * t * 3, j * 16 + 8 - vx * t * 2 - 10 * t, -math.pi / 2, 3 * t * (1 - t) * 3 + .5, int(240 - 80 * t))
        im.alpha_composite(_at_q(po, AT_PAL["furia"]))
        quadros.append(im)
    return quadros + [Image.new("RGBA", (T, T))]


def _at(nome, quadros, tam, dura, bones, mer=200, **k):
    EFEITOS[f"at_{nome}"] = dict(quadros=quadros, tam=tam, dura=dura, bones=bones, mer=[0, mer, 220], **{"anim": {"raiz": {"scale": 1.0}}, **k})


def _at_chao(nome, quadros, lado_px, dura, T, mer=170, y=.45, **k):
    """deitado no chão; meio lado = lado_px/32 blocos por unidade de `tam`"""
    _at(nome, quadros, (T, T), dura, [RAIZ, plano("a", lado_px, T, y=y, pai="raiz")], mer, **k)


def _at_vivo(nome, quadros, larg, W, H, dura, placas=2, mer=200, **k):
    """em pé, centrado na entidade, em placas cruzadas"""
    alto = larg * H / W
    _at(nome, quadros, (W, H), dura, [RAIZ] + [pe(f"p{i}", larg, alto, W, H, i * 180 / placas, (0, -alto / 2, 0)) for i in range(placas)], mer, **k)


def _at_voa(nome, quadros, larg, alt, W, H, dura, mer=220, **k):
    """deitado no rumo (o alto da textura na frente), com `fendas:inclina`"""
    _at(nome, quadros, (W, H), dura, [RAIZ, {"name": "deita", "parent": "raiz", "pivot": [0, 0, 0], "rotation": [90, 0, 0]}]
        + [pe(f"p{i}", larg, alt, W, H, i * 60, (0, -alt / 2, 0), pai="deita") for i in range(3)], mer,
        longo=True, anim={"deita": {"rotation": ["query.property('fendas:inclina')", 0, 0]}}, **k)


for _i, _f in enumerate(("riso", "choro", "furia")):
    _at_vivo(f"clarao_{_f}", at_estouro(_f, 48, 7, 8, 2031 + _i), 20, 48, 48, 8, 3)
    _at_vivo(f"impacto_{_f}", at_estouro(_f, 64, 9, 10, 2041 + _i, anel=True), 30, 64, 64, 11, 3)
    _at(f"corte_{_f}", at_corte(_f, seed=2051 + _i), (112, 112), 10, [RAIZ, plano("a", 96, 112, pai="raiz"), plano("b", 84, 112, (5, 0, 3), 1.5, "raiz")],
        anim={"raiz": {"rotation": [0, 0, "query.property('fendas:rola')"], "scale": "math.lerp(0.8, 1.04, math.min(1.0, query.life_time * 5.0))"}})
    # a máscara atirada: a cara de frente para o rumo e as fitas deitadas atrás
    _uv = lambda y0, hh: {"uv": [0, y0], "uv_size": [32, hh]}
    _at(f"mascara_{_f}", at_mascara_quadros(_f), (32, 96), 66, [RAIZ, {"name": "mira", "parent": "raiz", "pivot": [0, 0, 0]},
        {"name": "cara", "parent": "mira", "pivot": [0, 0, 0], "cubes": [{"origin": [-6, -6, -3], "size": [12, 12, 0], "uv": {"north": _uv(0, 32)}}]},
        {"name": "f1", "parent": "mira", "pivot": [0, 0, 0], "cubes": [{"origin": [-6, 0, -3], "size": [12, 0, 24], "uv": {"up": {"uv": [32, 96], "uv_size": [-32, -64]}}}]},
        {"name": "f2", "parent": "mira", "pivot": [0, 0, 0], "rotation": [0, 0, 90], "cubes": [{"origin": [-6, 0, -3], "size": [12, 0, 24], "uv": {"up": {"uv": [32, 96], "uv_size": [-32, -64]}}}]}],
        170, laco=14, longo=True, anim={"mira": {"rotation": ["query.property('fendas:inclina')", 0, 0]}, "cara": {"rotation": [0, 0, "math.sin(query.life_time * 900) * 25"]}})
for _f in ("riso", "furia"):
    _at_voa(f"estoque_{_f}", at_estoque(_f), 14, 56, 32, 128, 9)
_at_vivo("sinal", at_sinal(), 24, 48, 48, 9, 2, 255)
_at_vivo("brecha", at_brecha(), 20, 32, 32, 60, 2, laco=6, anim={"raiz": giro(200)})
_at_chao("resposta", at_roda_chao(), 64, 9, 96, 200)
_at_chao("arrasto", at_arrasto(), 96, 11, 96, 150)
_at_chao("gota_marca", at_gota_marca(), 32, 22, 48, 190, laco=12)
_at_vivo("gota", at_gota(), 16, 32, 64, 13, 2, 140, laco=12, anim={"raiz": {"position": [0, "math.lerp(120.0, 16.0, math.min(1.0, query.life_time / 0.55))", 0]}})
_at_vivo("subida", at_subida(), 40, 64, 64, 14, 3, 150)
for _i, _s0 in enumerate(AT_POCA_S0):
    _folha = [RAIZ, plano("a", 448, AT_POCA_PX, y=.7, pai="raiz")]
    _q, _m = at_poca(_s0)
    _at(f"poca_{_i}", _q, (AT_POCA_PX, AT_POCA_PX), 106, _folha, laco=5, longo=True, material="entity_alphablend", claro=True, mers=_m)
    _at(f"poca_aviso_{_i}", at_poca_aviso(_s0), (AT_POCA_PX, AT_POCA_PX), 22, _folha, 150, longo=True, material="entity_alphablend", claro=True)
_at_chao("mergulho_aviso", at_alvo_furia(), 32, 34, 64, 200, laco=12)
_at_chao("mergulho", at_queda(), 32, 11, 96, 220, y=.6)
_at_vivo("asas", at_trapos(), 36, 64, 64, 10, 2, 90)
_at_chao("grito_aviso", at_leque(), 64, 32, 128, 190, laco=10)
_at_voa("labareda", at_labareda(), 16, 48, 32, 96, 10, 255, laco=14)
for _f, _seed in (("riso", 2061), ("choro", 2062), ("furia", 2063)):
    _at_vivo(f"troca_{_f}", at_estouro(_f, 96, 14, 16, _seed, anel=True), 52, 96, 96, 20, 3)
_at_vivo("morte", at_morte(), 20, 64, 64, 40, 2, 90, anim={"raiz": {"position": [0, "math.lerp(0.0, -34.0, math.min(1.0, query.life_time * query.life_time * 0.7))", 0]}})
# ================ FIM: o Último Ator (at_) ================


def main():
    lp_gera()
    pr_particulas()
    TEX.mkdir(parents=True, exist_ok=True)
    rcs, anims, dura = {}, {}, {}
    for n, E in EFEITOS.items():
        N = len(E.get("quadros", ()))
        for k, q in enumerate(E.get("quadros", ())):
            q.save(TEX / f"{n}_{k}.png")
            mer = E.get("mer", [0, 255, 255])
            if "mers" in E:                                                    # um MER por quadro, pixel a pixel
                E["mers"][k].save(TEX / f"{n}_{k}_mer.png")
                mer = f"{n}_{k}_mer"
            grava(TEX / f"{n}_{k}.texture_set.json", {"format_version": "1.16.100", "minecraft:texture_set": {"color": f"{n}_{k}", "metalness_emissive_roughness": mer}})
        seg = E["dura"] / 20
        dura[n] = E["dura"]
        if "frasco" in E:
            import frascos_gesto
            novos, anims[f"animation.fendas.vfx_{n}"], cliente = frascos_gesto.voo(E["frasco"], grava, RP, TEX)
            rcs.update(novos)
        elif "m3d" in E:
            novos, anims[f"animation.fendas.vfx_{n}"], cliente = modelo3d(n, E)
            rcs.update(novos)
        else:
            grava(RP / f"models/entity/fendas_vfx_{n}.geo.json", {"format_version": "1.12.0", "minecraft:geometry": [{"description": {
                "identifier": f"geometry.fendas.vfx_{n}", "texture_width": E["tam"][0], "texture_height": E["tam"][1],
                "visible_bounds_width": 100 if E.get("longo") else 14, "visible_bounds_height": 100 if E.get("longo") else 12, "visible_bounds_offset": [0, 2, 0]}, "bones": E["bones"]}]})
            rcs[f"controller.render.fendas_vfx_{n}"] = {
                "arrays": {"textures": {"Array.q": [f"Texture.q{k}" for k in range(N)]}}, "geometry": "Geometry.default", "materials": [{"*": "Material.default"}],
                "textures": [f"Array.q[math.mod(math.floor(query.life_time * {E['laco']}), {N})]" if "laco" in E else f"Array.q[math.min({N - 1}, math.floor(query.life_time * {round((N - 1) / (seg - .05), 2)}))]"],
                **({"ignore_lighting": True} if E.get("claro") else {})}
            anims[f"animation.fendas.vfx_{n}"] = {"loop": True, "animation_length": 10, "bones": E["anim"]}
            # `material`: o Véu de Aprendiz pede meia transparência de verdade (entity_alphablend); os demais, pixel duro aceso
            cliente = {"materials": {"default": E.get("material", "entity_emissive_alpha")}, "textures": {f"q{k}": f"textures/entity/vfx/{n}_{k}" for k in range(N)},
                       "render_controllers": [f"controller.render.fendas_vfx_{n}"]}
        grava(RP / f"entity/vfx_{n}.entity.json", {"format_version": "1.10.0", "minecraft:client_entity": {"description": {
            "identifier": f"fendas:vfx_{n}", "materials": cliente["materials"], "textures": cliente["textures"],
            "geometry": {"default": f"geometry.fendas.vfx_{n}"}, "animations": {"vive": f"animation.fendas.vfx_{n}"},
            "scripts": {"scale": "query.property('fendas:tam')", "animate": ["vive"]}, "render_controllers": cliente["render_controllers"]}}})
        grava(BP / f"entities/vfx_{n}.json", {"format_version": "1.21.60", "minecraft:entity": {"description": {
            "identifier": f"fendas:vfx_{n}", "is_spawnable": False, "is_summonable": True, "is_experimental": False, "properties": {
                "fendas:rola": {"type": "float", "range": [-180.0, 180.0], "default": 0.0, "client_sync": True},
                "fendas:tam": {"type": "float", "range": [0.1, 6.0], "default": 1.0, "client_sync": True},
                **({"fendas:inclina": {"type": "float", "range": [-90.0, 90.0], "default": 0.0, "client_sync": True},
                    "fendas:longe": {"type": "float", "range": [0.0, 64.0], "default": 40.0, "client_sync": True}} if E.get("longo") else {})}},
            "components": {"minecraft:type_family": {"family": ["fendas_vfx", "inanimate"]}, "minecraft:collision_box": {"width": 0.01, "height": 0.01}, "minecraft:custom_hit_test": {"hitboxes": [{"width": 0.0, "height": 0.0, "pivot": [0, -60, 0]}]}, "minecraft:health": {"value": 1, "max": 1},
                           "minecraft:physics": {"has_gravity": False, "has_collision": False}, "minecraft:pushable": {"is_pushable": False, "is_pushable_by_piston": False},
                           "minecraft:damage_sensor": {"triggers": [{"cause": "all", "deals_damage": "no"}]}, "minecraft:fire_immune": {},
                           "minecraft:timer": {"looping": False, "time": max(3, seg + 1), "time_down_event": {"event": "fendas:some"}}},
            "component_groups": {"fendas:some": {"minecraft:instant_despawn": {}}}, "events": {"fendas:some": {"add": {"component_groups": ["fendas:some"]}}}}})
    grava(RP / "render_controllers/fendas_vfx.rc.json", {"format_version": "1.10.0", "render_controllers": rcs})
    grava(RP / "animations/fendas_vfx.animation.json", {"format_version": "1.8.0", "animations": anims})
    (ADDON / "src/core/vfx_dados.ts").write_text("// gerado por scripts/gen_vfx.py: duração de cada efeito, em ticks\nexport const VFX_DURA = " + json.dumps(dura) + " as const;\n")
    with open(ADDON / "src/core/vfx_dados.ts", "a") as f: f.write("/** velocidade dos projéteis, em blocos por segundo */\nexport const VFX_VOO = " + json.dumps({n: v[0] for n, v in VOO.items()}) + " as const;\n")
    print("gen_vfx:", ", ".join(f"{n} {len(E['quadros'])} quadros" if "quadros" in E else f"{n} 3D" for n, E in EFEITOS.items()))


def folha(p):
    linhas = [[q.resize((round(q.width * 110 / max(q.size)), round(q.height * 110 / max(q.size))), 0) for q in E["quadros"][:-1][:12]] for n, E in EFEITOS.items() if "quadros" in E and (not SO or n in SO)]
    S = Image.new("RGB", (115 * 12, 115 * len(linhas)), (38, 44, 66)); y = 4
    for L in linhas:
        for i, q in enumerate(L): S.paste(q, (i * 115 + 2, y), q)
        y += L[0].height + 5
    S.crop((0, 0, S.width, y)).save(p)


# ================ PORTA DO CARREGADOR (fm_porta, 0.16.11): o chão racha em gelo onde a porta bate ================
# Origem = meio da borda da frente da porta caída (1,89 bloco à frente dele, medido no modelo); frente = -Z; 16 px = 1 bloco.
# A porta mede 22,7 px de largura e cobre 24 px para trás da origem. As rachaduras vão até 25,6 px: 3,5 blocos do corpo,
# o alcance do golpe. Lascas sobem até 0,8 bloco (12,8 px). A rachadura some dos ramos para o centro até 1,2 s.
FM_PORTA_RAMOS = (
    ((-10, 0), (-13, -6), (-11.5, -11), (-16, -16), (-17.5, -21.5)),
    ((-3, 0), (-1, -7), (-4, -13), (-2.5, -19), (-5, -25)),
    ((4, 0), (7, -5), (5.5, -12), (9, -18), (8, -23.5)),
    ((10, 0), (15, -3.5), (16, -9), (20.5, -12)),
)
FM_PORTA_GALHOS = ((1, 2, (1.5, -16.5)), (2, 1, (11.5, -7.5)))   # (ramo, nó, ponta)


def fm_porta():
    m, B = ART.Modelo(), {}
    DUR, ABRE, SOME = 1.2, .22, .6
    trechos = []                                                # (p, q, distância do centro em p, em q)
    nos = []
    for ramo in FM_PORTA_RAMOS:
        d = [0.0]
        for p, q in zip(ramo, ramo[1:]):
            d.append(d[-1] + math.dist(p, q))
            trechos.append((p, q, d[-2], d[-1]))
        nos.append(d)
    for r, k, q in FM_PORTA_GALHOS:
        p = FM_PORTA_RAMOS[r][k]
        trechos.append((p, q, nos[r][k], nos[r][k] + math.dist(p, q)))
    maior = max(t[3] for t in trechos)

    def ate(t):
        """até onde (distância do centro) a rachadura existe no instante t"""
        return min(maior * t / ABRE, maior * max(0.0, 1 - max(0.0, t - SOME) / (DUR - SOME)))

    for i, (p, q, d0, d1) in enumerate(trechos):
        L = d1 - d0
        o = m.osso(f"r{i}", pivo=(p[0], 0, p[1]), giro=ART.direcao_para_giro((q[0] - p[0], 0, q[1] - p[1])))
        larg = max(.9, 2.6 * (1 - d0 / maior))
        alto = .24 + .05 * (i % 3)
        meio = (p[0], alto / 2 + .05, p[1] - L / 2 - .2)
        m.cx(o, meio, (larg, alto, L + .5), _fm_grao("1f5a8a", "2a6f98", "174670", semente=80 + i, bloco=1))
        m.cx(o, (meio[0], alto + .1, meio[2]), (larg * .4, .14, L + .3), _fm_g("1c5288"))

        def escala(u, d0=d0, L=L):
            k = max(0.0, min(1.0, (ate(u * DUR) - d0) / L))
            return [1, 1, k] if k > 0 else [0, 0, 0]
        B[o] = {"scale": _fm_chaves(DUR, 24, escala)}
        # o fio claro anda só na ponta que avança
        h = m.osso(f"h{i}", pivo=(p[0], 0, p[1]), giro=ART.direcao_para_giro((q[0] - p[0], 0, q[1] - p[1])))
        f = m.osso(f"f{i}", pai=h, pivo=(p[0], 0, p[1]))
        m.cx(f, (p[0], alto + .3, p[1] - .2), (max(.7, larg * .55), .3, 2.2), _fm_g("cdeffa"))

        def anda(u, d0=d0, L=L):
            return (0, 0, -L * max(0.0, min(1.0, (maior * u * DUR / ABRE - d0) / L)))

        def aceso(u, d0=d0, d1=d1):
            d = maior * u * DUR / ABRE
            return [1, 1, 1] if d0 < d <= d1 + maior * .12 else [0, 0, 0]
        B[f] = {"position": _fm_chaves(DUR, 24, anda), "scale": _fm_chaves(DUR, 24, aceso)}

    # lascas de gelo e neve baixa: para a frente pela borda, para os lados pelas quinas e beiradas
    rng = np.random.default_rng(1611)
    gelo = _fm_grao("9fdcf0", "d8f4ff", "4f9cc4", "2a6f98", semente=90, bloco=1)
    neve = _fm_grao("e4f0f6", "f4fafc", "c4d8e4", semente=91, bloco=1)
    saidas = [((x, 0), (x * 2.2 + rng.uniform(-10, 10), -26)) for x in np.linspace(-10, 10, 9)]
    saidas += [((s * 11, z), (s * 20, -6 + z * .2 + rng.uniform(-5, 5))) for s in (1, -1) for z in (1, 8, 15, 21)]
    for n, ((x, z), rumo) in enumerate(saidas * 2):
        flocos = n >= len(saidas)
        v = np.array(rumo, float) / np.linalg.norm(rumo)
        alcance = rng.uniform(5, 10) if flocos else rng.uniform(7, 15)
        alto = rng.uniform(1.0, 2.8) if flocos else rng.uniform(4.5, 9.4)
        lado = rng.uniform(1.8, 3.0) if flocos else rng.uniform(1.2, 2.4)
        dura = rng.uniform(.45, .7)
        o = m.osso(f"l{n}", pivo=(x, lado / 2, z))
        m.cx(o, (x, lado / 2 + .3, z), (lado, lado * (.45 if flocos else .7), lado * (1.0 if flocos else 1.3)), neve if flocos else gelo)

        def voa(u, v=v, alcance=alcance, alto=alto, dura=dura):
            k = min(1.0, u * DUR / dura)
            r = alcance * (1 - (1 - k) ** 1.8)
            return (v[0] * r, alto * 4 * k * (1 - k), v[1] * r)

        def some(u, dura=dura):
            k = u * DUR / dura
            return [0, 0, 0] if k >= 1 or u <= 0 else [1 - max(0.0, k - .65) / .35] * 3
        B[o] = {"position": _fm_chaves(DUR, 24, voa), "scale": _fm_chaves(DUR, 24, some)}
        if not flocos:
            B[o]["rotation"] = _fm_chaves(DUR, 24, lambda u, s=(1 if n % 2 else -1), dura=dura: (s * 320 * min(1.0, u * DUR / dura), 0, 0))
    return _fm_forma(m, B, solto=True)


EFEITOS["fm_porta"] = _fm_3d(fm_porta, 24, 128)
# ================ FIM: porta do Carregador (fm_porta) ================


# ================ Verme das Dunas (boss/antiaereo.ts): o cuspe de areia contra quem voa (vm_) ================
# Só areia: grãos foscos, sem nada aceso. `vm_jorro` voa (frente = -Z), `vm_sopro` sai da boca e `vm_estouro` bate em quem é pego.
VM_AREIA = _fm_grao("c9ae72", "dcc48a", "a88c55", "8f7444", semente=1601, bloco=1)
VM_ESCURA = _fm_grao("8f7444", "a88c55", "6e5832", semente=1602, bloco=1)


def vm_jorro():
    """um bolo de areia compacta, bojudo na frente, soltando torrões atrás"""
    m, B = ART.Modelo(), {}
    n = m.osso("nucleo")
    for z, l in ((-5.0, 3.6), (-2.6, 7.0), (.6, 8.0), (3.6, 6.0), (6.0, 3.8)):
        m.cx(n, (0, 0, z), (l, l, 2.8), VM_AREIA)
    for x, y, z, t in ((3.8, 2.4, -1.0, 2.8), (-4.0, -1.6, .8, 3.0), (1.2, -4.0, 2.4, 2.4), (-2.0, 3.8, -2.6, 2.2)):
        m.cx(n, (x, y, z), (t, t, t), VM_ESCURA)
    B[n] = {"rotation": [0, 0, "query.anim_time * 540"], "scale": ["1.0 + math.sin(query.anim_time * 1300) * 0.1", "1.0 - math.sin(query.anim_time * 1300) * 0.1", 1]}
    for i, (x, y, z, t) in enumerate(((2.0, 1.0, 10.0, 3.0), (-2.4, -1.4, 13.6, 2.4), (.8, 2.6, 17.0, 1.8), (-.6, -2.4, 20.0, 1.4), (1.6, -.4, 23.0, 1.0))):
        o = m.osso(f"torrao{i}", pivo=(x, y, z))
        m.cx(o, (x, y, z), (t, t, t * 1.3), VM_AREIA if i % 2 else VM_ESCURA)
        B[o] = {"position": [f"math.cos(query.anim_time * 1100 + {i * 70}) * 1.1", f"math.sin(query.anim_time * 1400 + {i * 110}) * 1.1", 0]}
    return _fm_forma(m, B)


EFEITOS["vm_jorro"] = _fm_3d(vm_jorro, 30, 128, segue=True)
EFEITOS["vm_sopro"] = _fm_3d(_fm_estouro([(9, 11, 6, 2.6, VM_AREIA), (7, 7, 9, 1.6, VM_ESCURA)], .5, 1631), 12, 128)
EFEITOS["vm_estouro"] = _fm_3d(_fm_estouro([(9, 15, 10, 3.4, VM_AREIA), (12, 20, 6, 1.8, VM_ESCURA)], .75, 1632), 16, 128)


# ================ técnicas de tiro (0.16.13): um arquivo por equipe, para não disputarem o fim deste ================
import types as _types
sys_tiro = __import__("sys")
sys_tiro.path.insert(0, str(Path(__file__).resolve().parent))
for _arq in ("vfx_tiro_cordas", "vfx_tiro_polvora", "vfx_tiro_vapor", "vfx_sarca"):
    _m = __import__(_arq)
    _m.EFEITOS.clear()
    _m.registra(_types.SimpleNamespace(**globals()))
    _ruins = [n for n in _m.EFEITOS if not n.startswith(_m.PREFIXO) or n in EFEITOS]
    assert not _ruins, f"{_arq}: nomes sem o prefixo {_m.PREFIXO} ou repetidos: {_ruins}"
    EFEITOS.update(_m.EFEITOS)


if __name__ == "__main__":
    import sys
    SO = sys.argv[2:]
    if len(sys.argv) > 1: folha(sys.argv[1])
    else: main()
