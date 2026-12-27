"""Véu de Aprendiz (magia/veu.ts): pano fino, claro e remendado, com uma fita por golpe que ainda segura.
mg_veu_1..3 (laço), mg_veu_golpe (uma fita se desfia) e mg_veu_estoura (o pano se rasga e o fio vira vidro)."""
import importlib.util, math
from pathlib import Path
import numpy as np
from PIL import Image

_s = importlib.util.spec_from_file_location("mg_comum", Path(__file__).with_name("mg_comum.py"))
_c = importlib.util.module_from_spec(_s); _s.loader.exec_module(_c)
TAU = math.tau

# atlas 48x48: pano em 0..32, fita em 32..48
W, H, PANO, FITA = 48, 48, 32, 16
N = 8
LADOS = 6
# altura, base e inclinação de cada pano: torto de propósito
CORTE = [(15, 2.0, 0), (13, 3.0, 5), (16, 1.5, -3), (12, 2.5, 4), (15, 2.0, -5), (13, 1.0, 2)]


def paletas(h):
    return dict(
        LINHO=h("ffffff f2f6ff dbe6fb bccdf0 9fb0d8 7f8cb4"),
        FITA=h("fffbe8 ffe08a ffad3d e2702a a8451f 3a1808"),
    )


def pano(K, P, k, brilho=0.0, some=0.0):
    """pano ralo de verdade: trama pontilhada (o "translúcido" sem meia transparência), dobras que caem,
    barra torta e um remendo"""
    rng = np.random.default_rng(7)
    fase = k / N * TAU
    y, x = np.mgrid[0:H, 0:PANO].astype(float)
    topo = 6 + 2.6 * np.sin(x * .21 + 1.1) + 1.1 * np.sin(x * .83)
    barra = 41 + 3.5 * np.sin(x * .36 + .4) + 2 * np.sin(x * 1.3)
    dentro = (y >= topo) & (y <= barra)
    yi, xi = y.astype(int), x.astype(int)
    c = np.zeros((H, PANO))
    # as dobras balançam: cada uma é uma faixa um pouco mais fechada
    dobra = np.sin(x * .52 + np.sin(y * .11 + fase) * 1.4)
    ralo = dentro & (xi % 3 == 0) & (yi % 3 == 0)
    cheio = dentro & (dobra > .68) & (((xi + yi) % 4 == 0) | ((xi % 2 == 0) & (yi % 4 == 1)))
    c[ralo] = .45
    c[cheio] = .62
    c[dentro & (np.abs(dobra - .97) < .03)] = .72
    # debruns: o de cima é contínuo e claro, o de baixo desfiado
    c[dentro & (y < topo + 1.6)] = .86
    c[dentro & (y > barra - 1.4) & (((xi // 3) + 1) % 3 != 0)] = .74
    # o reflexo que corre em diagonal pelo pano
    onda = (x + y * .6 - (k / N) * 64) % 64
    c = np.where((c > 0) & (onda < 5), 1.0, c)
    # remendo com pontos tortos: trabalho de aprendiz
    r = (xi >= 17) & (xi <= 24) & (yi >= 22 + (xi - 17) // 4) & (yi <= 29 + (xi - 17) // 5)
    c[r & ((xi + yi) % 2 == 0)] = .66
    for px, py in ((17, 22), (21, 22), (24, 24), (24, 28), (20, 30), (17, 27)):
        c[py:py + 2, px] = 1.0
    if brilho:
        c = np.where(c > 0, np.clip(c + brilho, 0, 1), 0)
    return K.pinta(c, P, some=some, seed=60 + k, borda=False, bloco=2)


def fita(K, F, k, brilho=0.0, some=0.0):
    """faixa amarrada num nó, que ondula e desfia na ponta: cada uma é um golpe"""
    t = K.tela(FITA, H)
    fase = k / N * TAU
    meio = lambda y: 8 + math.sin(y * .17 - fase) * 2.4 * min(1.0, y / 18)
    pts = [(meio(y), y) for y in range(9, 41, 2)]
    t.linha(pts, .6, 8)
    t.linha([(x - 1, y) for x, y in pts], .76, 4)
    for y in range(14, 40, 7):  # pontos da costura
        t.linha([(meio(y) - 2, y), (meio(y) + 2, y + 1)], .45, 1)
    fim = meio(40)
    t.linha([(fim - 2, 40), (fim - 4, 47)], .7, 3)
    t.linha([(fim + 2, 40), (fim + 4, 45)], .7, 3)
    t.losango(8, 8, 5, 6, .6)
    t.losango(8, 8, 3, 4, .84)
    t.losango(8, 8, 1, 2, 1.0)
    c = np.asarray(t.im).astype(float) / 255
    if brilho:
        c = np.where(c > 0, np.clip(c + brilho, 0, 1), 0)
    return K.pinta(c, F, some=some, seed=80 + k, borda=True, bloco=2)


def atlas(esq, dir_):
    q = Image.new("RGBA", (W, H))
    q.paste(esq, (0, 0)); q.paste(dir_, (PANO, 0))
    return q


def panos(K, ossos, anim, raio=13.5, ondula=True):
    for i in range(LADOS):
        alt, y, rola = CORTE[i]
        ossos.append(K.osso(f"r{i}", "g", (0, 0, 0), (0, i * 360 / LADOS + 7 * math.sin(i * 2.1), 0)))
        ossos.append(K.placa(f"p{i}", 12.5, alt, (0, 0), (PANO, H), (0, y, -raio - (i % 2) * .8), 0, f"r{i}", espelha=bool(i % 2), rola=rola))
        if ondula:
            anim[f"p{i}"] = {"position": [0, f"math.sin(query.life_time * 90.0 + {i * 97}) * 0.6", f"math.sin(query.life_time * 130.0 + {i * 61}) * 0.5"]}


def fitas(K, ossos, anim, n, raio=17.0):
    for i in range(n):
        ossos.append(K.osso(f"f{i}", "g", (0, 0, 0), (0, 30 + i * 360 / n, 0)))
        ossos.append(K.osso(f"t{i}", f"f{i}", (0, 0, -raio)))
        ossos += [K.placa(f"t{i}_{j}", 5.5, 17.5, (PANO, 0), (FITA, H), (0, 2, -raio), j * 90, f"t{i}") for j in range(2)]
        anim[f"t{i}"] = {"position": [0, f"math.sin(query.life_time * 110.0 + {i * 137}) * 0.8", 0]}


def efeitos(V):
    K = _c.carrega(V)
    P = paletas(V.h)
    E = {}
    vazio_f, vazio_p = Image.new("RGBA", (FITA, H)), Image.new("RGBA", (PANO, H))
    roda = {"rotation": [0, "query.life_time * 22.0", 0]}
    for n in (1, 2, 3):
        ossos, anim = [K.V.RAIZ, K.osso("g")], {"g": roda}
        panos(K, ossos, anim)
        fitas(K, ossos, anim, n)
        anim["raiz"] = {"scale": "math.min(1.0, 0.7 + query.life_time * 1.5)"}
        E[f"mg_veu_{n}"] = dict(quadros=[atlas(pano(K, P["LINHO"], k), fita(K, P["FITA"], k)) for k in range(N)], laco=6, tam=(W, H), dura=420, bones=ossos, anim=anim)

    # golpe: o pano acende e uma fita cai se desfiando
    ossos, anim = [K.V.RAIZ, K.osso("g")], {}
    panos(K, ossos, anim, 14.5, False)
    ossos.append(K.osso("f0", "g", (0, 0, 0), (0, 40, 0)))
    ossos.append(K.placa("t0", 6.5, 21, (PANO, 0), (FITA, H), (0, 2.5, -18), 0, "f0"))
    anim["t0"] = {"position": [0, "-query.life_time * 16.0", "-query.life_time * 12.0"], "rotation": [0, 0, "query.life_time * 110.0"]}
    E["mg_veu_golpe"] = dict(quadros=K.fim([atlas(pano(K, P["LINHO"], k, brilho=(.45, .3, .15, .05, 0)[k], some=(0, 0, .15, .45, .7)[k]),
                                             fita(K, P["FITA"], k * 2, brilho=(.4, .25, .1, 0, 0)[k], some=(0, .1, .3, .55, .8)[k])) for k in range(5)]),
                             tam=(W, H), dura=9, bones=ossos, anim=anim)

    # estouro: o pano se abre em trapos e o fio vira lasca de vidro
    q = []
    for k in range(9):
        u = k / 8
        t = K.tela(PANO, H)
        rng = np.random.default_rng(9)
        for i in range(12):
            x, y = 5 + (i % 3) * 11, 6 + (i // 3) * 11
            d = 1 + u * rng.uniform(.1, .5)
            cx, cy = 16 + (x - 16) * d, y + (y - 24) * u * .2 + 12 * u * u
            ang = rng.uniform(0, TAU) + u * 4 * (1 if i % 2 else -1)
            if i % 3:
                K.caco(t, cx, cy, 3.6 * (1 - u * .6), ang, .7)
            else:  # fiapo solto
                t.linha(K.giro_pts(cx, cy, [(-5, 0), (-1, 2), (2, -1), (5, 1)], ang), .55, 1)
        if k < 2:
            t.estrela(16, 22, 11, 1.0)
        c = np.asarray(t.im).astype(float) / 255
        q.append(atlas(K.pinta(c, P["LINHO"], some=max(0, u - .5) * 1.6, seed=k, borda=False), vazio_f))
    ossos, anim = [K.V.RAIZ, K.osso("g")], {}
    panos(K, ossos, anim, 14.0, False)
    for i in range(LADOS):
        anim[f"p{i}"] = {"position": [0, "-query.life_time * 6.0", "-query.life_time * 18.0"]}
    E["mg_veu_estoura"] = dict(quadros=K.fim(q), tam=(W, H), dura=13, bones=ossos, anim=anim)
    anim_golpe = E["mg_veu_golpe"]["anim"]
    anim_golpe.setdefault("raiz", {"scale": 1.0})
    return E
