#!/usr/bin/python3
"""Efeitos em entidade (0.13.21): malhas grandes com textura desenhada quadro a quadro, no estilo dos cortes de anime.
Cada efeito = modelo + N quadros PNG + entidade que troca de quadro pelo tempo de vida e some sozinha (src/core/vfx.ts).
Pixels duros e emissivos (entity_emissive_alpha); o último quadro é vazio. Chamado no build.sh."""
import json, math, os
from pathlib import Path
import numpy as np
from PIL import Image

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
def projetil(nome, N=7, W=24, H=64, seed=150):
    """de baixo (cauda) para cima (ponta)"""
    rng = np.random.default_rng(seed); y, x = np.mgrid[0:H, 0:W] + .5; u, f = np.abs(x / W - .5) * 2, (H - y) / H; quadros = []
    for k in range(N):
        if nome == "bala":      # chumbo em brasa com a cauda que se desfaz
            larg = np.where(f > .86, np.sqrt(np.clip(1 - ((f - .86) / .14) ** 2, 0, 1)) * .85, .85 * (f / .86) ** 1.3)
            c = np.where((u < larg) & (rng.random((H, W)) < .25 + f * 1.1), np.clip(.12 + f * .95 - u * .3, .03, 1), 0); im = pinta(c, BRASA)
        elif nome == "raio":    # ziguezague que muda a cada quadro
            z = np.interp(f, np.linspace(0, 1, 9), np.r_[0, rng.uniform(-.55, .55, 7), 0]); d = np.abs((x / W - .5) * 2 - z)
            im = pinta(np.where(d < .34, np.clip(1.05 - d * 2.4, .05, 1), 0), RAIO)
        else:                   # virote de luz do Órgão: ponta de lança, haste e vitral na borda
            larg = np.where(f > .6, (1 - f) / .4 * .95, np.where(f > .52, .95, .2 + .2 * np.sin(f * 26 - k * 1.8) ** 2)); d = u / np.maximum(larg, .02)
            im = np.asarray(pinta(np.where((d < 1) & (f > .04), np.clip(1.08 - d * .6, .05, 1), 0), OURO)).copy()
            b = (d < 1) & (d > .7) & (f > .5); vidro = np.array([(214, 62, 72), (74, 128, 232), (122, 70, 200)], np.uint8)
            im[b, :3] = vidro[((f * 14 + k * .5).astype(int) % 3)[b]]; im = Image.fromarray(im)
        quadros.append(im)
    return quadros


VOO = {"bala": (150, 3.4, 26), "estilha": (90, 2.4, 14), "raio": (170, 7, 48), "virote": (62, 13, 40)}   # blocos/s, largura e comprimento em px
for _n, (_v, _l, _c) in VOO.items():
    _anda = f"query.life_time * {_v * 16}"
    EFEITOS[f"tiro_{_n}"] = dict(quadros=projetil({"estilha": "bala"}.get(_n, _n)), laco=18, tam=(24, 64), dura=int(46 / _v * 20) + 3, longo=True, bones=[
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


def grava(p, d):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(d, indent=1) + "\n")


def main():
    TEX.mkdir(parents=True, exist_ok=True)
    rcs, anims, dura = {}, {}, {}
    for n, E in EFEITOS.items():
        N = len(E["quadros"])
        for k, q in enumerate(E["quadros"]):
            q.save(TEX / f"{n}_{k}.png")
            grava(TEX / f"{n}_{k}.texture_set.json", {"format_version": "1.16.100", "minecraft:texture_set": {"color": f"{n}_{k}", "metalness_emissive_roughness": [0, 255, 255]}})
        seg = E["dura"] / 20
        dura[n] = E["dura"]
        grava(RP / f"models/entity/fendas_vfx_{n}.geo.json", {"format_version": "1.12.0", "minecraft:geometry": [{"description": {
            "identifier": f"geometry.fendas.vfx_{n}", "texture_width": E["tam"][0], "texture_height": E["tam"][1],
            "visible_bounds_width": 100 if E.get("longo") else 14, "visible_bounds_height": 100 if E.get("longo") else 12, "visible_bounds_offset": [0, 2, 0]}, "bones": E["bones"]}]})
        rcs[f"controller.render.fendas_vfx_{n}"] = {
            "arrays": {"textures": {"Array.q": [f"Texture.q{k}" for k in range(N)]}}, "geometry": "Geometry.default", "materials": [{"*": "Material.default"}],
            "textures": [f"Array.q[math.mod(math.floor(query.life_time * {E['laco']}), {N})]" if "laco" in E else f"Array.q[math.min({N - 1}, math.floor(query.life_time * {round((N - 1) / (seg - .05), 2)}))]"]}
        anims[f"animation.fendas.vfx_{n}"] = {"loop": True, "animation_length": 10, "bones": E["anim"]}
        grava(RP / f"entity/vfx_{n}.entity.json", {"format_version": "1.10.0", "minecraft:client_entity": {"description": {
            "identifier": f"fendas:vfx_{n}", "materials": {"default": "entity_emissive_alpha"}, "textures": {f"q{k}": f"textures/entity/vfx/{n}_{k}" for k in range(N)},
            "geometry": {"default": f"geometry.fendas.vfx_{n}"}, "animations": {"vive": f"animation.fendas.vfx_{n}"},
            "scripts": {"scale": "query.property('fendas:tam')", "animate": ["vive"]}, "render_controllers": [f"controller.render.fendas_vfx_{n}"]}}})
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
    print("gen_vfx:", ", ".join(f"{n} {len(E['quadros'])} quadros" for n, E in EFEITOS.items()))


def folha(p):
    linhas = [[q.resize((round(q.width * 110 / max(q.size)), round(q.height * 110 / max(q.size))), 0) for q in E["quadros"][:-1][:12]] for n, E in EFEITOS.items() if not SO or n in SO]
    S = Image.new("RGB", (115 * 12, 115 * len(linhas)), (38, 44, 66)); y = 4
    for L in linhas:
        for i, q in enumerate(L): S.paste(q, (i * 115 + 2, y), q)
        y += L[0].height + 5
    S.crop((0, 0, S.width, y)).save(p)


if __name__ == "__main__":
    import sys
    SO = sys.argv[2:]
    if len(sys.argv) > 1: folha(sys.argv[1])
    else: main()
