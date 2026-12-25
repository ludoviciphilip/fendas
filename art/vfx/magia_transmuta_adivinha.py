"""Transmutação (pele de pedra, trocar material, arma mudada) e adivinhação (olho distante, ler o inimigo)."""
import importlib.util, math
from pathlib import Path
import numpy as np
from PIL import Image

_s = importlib.util.spec_from_file_location("mg_comum", Path(__file__).with_name("mg_comum.py"))
_c = importlib.util.module_from_spec(_s); _s.loader.exec_module(_c)
TAU = math.tau


def _laje(t, ox, oy, v=.56):
    """placa de pedra chanfrada 32x40, com rachaduras"""
    P = [(ox + 6, oy + 2), (ox + 26, oy + 3), (ox + 30, oy + 12), (ox + 28, oy + 33), (ox + 20, oy + 38), (ox + 5, oy + 35), (ox + 2, oy + 16)]
    t.poli(P, v)
    t.poli([P[0], P[1], P[2], (ox + 22, oy + 10), (ox + 8, oy + 9), P[6]], v + .2)
    t.poli([P[3], P[4], P[5], (ox + 8, oy + 29), (ox + 23, oy + 30)], v - .2)
    t.linha([P[6], P[0], P[1], P[2]], .94, 2)
    t.linha([(ox + 19, oy + 11), (ox + 15, oy + 19), (ox + 18, oy + 25), (ox + 14, oy + 31)], .16)
    t.linha([(ox + 15, oy + 19), (ox + 9, oy + 22)], .16)


def lajes(K, N=18):
    """voam inteiras, batem no corpo (as frestas acendem em ouro) e viram pele"""
    q = []
    for k in range(N - 1):
        u = k / (N - 2)
        t = K.tela(32, 40)
        _laje(t, 0, 0)
        base = K.pinta(t, K.PEDRA, some=K.V.suave(.68, 1, u), seed=k, bloco=3)
        if .28 < u < .68:
            g = K.tela(32, 40)
            forte = math.sin((u - .28) / .4 * math.pi)
            g.linha([(19, 10), (15, 19), (18, 25), (14, 32)], .7, 1 + round(forte * 2))
            g.linha([(15, 19), (8, 22)], .7, 1 + round(forte))
            g.linha([(4, 17), (7, 4), (25, 4), (29, 13)], .9)
            g.estrela(17, 18, 9 * forte, .95)
            base.alpha_composite(K.pinta(g, K.V.OURO, borda=False))
        q.append(base)
    return K.fim(q)


def pedregulhos(K, N=8):
    q = []
    for k in range(N):
        t = K.tela(24, 24)
        t.poli([(6, 3), (17, 4), (21, 12), (16, 20), (6, 19), (2, 10)], .48)
        t.poli([(6, 3), (17, 4), (14, 9), (7, 10), (2, 10)], .76)
        t.linha([(2, 10), (6, 3), (17, 4)], .94)
        base = K.pinta(t, K.PEDRA)
        g = K.tela(24, 24)
        for i, (x, y) in enumerate(((11, 9), (10, 12), (13, 14), (11, 17))):
            if i <= k % 6:
                g.disco(x, y, 1, .8)
        base.alpha_composite(K.pinta(g, K.V.OURO, borda=False))
        q.append(base)
    return q


def pedra_quebra(K, N=12):
    rng = np.random.default_rng(91)
    P = [(rng.uniform(0, TAU), rng.uniform(.5, 1), rng.uniform(4, 8)) for _ in range(11)]
    q = []
    for k in range(N - 1):
        u = k / (N - 2)
        t = K.tela(64, 80)
        for a, v, r in P:
            d = 6 + 24 * (1 - (1 - u) ** 2) * v
            x, y = 32 + math.cos(a) * d, 34 + math.sin(a) * d * 1.1 + 34 * u * u
            pts = K.giro_pts(x, y, [(-r * .7, -r * .5), (r * .6, -r * .7), (r * .8, r * .4), (-r * .2, r * .8)], a + u * 5)
            t.poli(pts, .5)
            t.linha(pts[:3], .86)
        q.append(K.pinta(t, K.PEDRA, some=max(0, u - .6) * 2, seed=k))
    return K.fim(q)


def troca(K, N=18):
    """cubo de ouro que gira, se parte em oito, rodopia e se monta outra vez"""
    q = []
    cantos = [(x, y, z) for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)]
    for k in range(N - 1):
        u = k / (N - 2)
        t = K.tela(48, 48)
        parte = math.sin(min(1, max(0, (u - .15) / .6)) * math.pi)
        ang = u * 5.5
        lado = 9 * (1 - .5 * parte) * K.V.suave(0, .15, u + .05)
        pecas = []
        for x, y, z in cantos:
            esp = .5 + parte * .75
            a = ang + parte * 2
            px = (x * math.cos(a) - z * math.sin(a)) * 9 * esp
            pz = (x * math.sin(a) + z * math.cos(a)) * 9 * esp
            py = y * 9 * esp * .9 + pz * .35
            pecas.append((pz, 24 + px, 24 + py))
        for pz, x, y in sorted(pecas):
            r = lado * (.62 + .006 * pz)
            v = .5 + .012 * pz
            t.poli([(x - r, y - r * .4), (x, y - r * .9), (x + r, y - r * .4), (x, y + r * .1)], min(.95, v + .26))
            t.poli([(x - r, y - r * .4), (x, y + r * .1), (x, y + r), (x - r, y + r * .5)], v - .12)
            t.poli([(x + r, y - r * .4), (x, y + r * .1), (x, y + r), (x + r, y + r * .5)], v + .08)
        if u > .76:
            t.estrela(24, 24, 22 * math.sin((u - .76) / .24 * math.pi), .95)
        for i in range(3):
            a = -ang * 1.3 + i * TAU / 3
            t.linha([(24 + math.cos(a + j * .18) * 20, 24 + math.sin(a + j * .18) * 8) for j in range(6)], .7)
        q.append(K.pinta(t, K.V.OURO, some=K.V.suave(.9, 1, u), seed=k))
    return K.fim(q)


def forja(K, elemento, N=16):
    """o elemento sobe enrolando pela arma: chamas, cristais de gelo ou um raio em hélice"""
    S = K.V.suave
    pal = {"fogo": K.V.BRASA, "gelo": K.V.GELO, "tempestade": K.V.RAIO}[elemento]
    q = []
    for k in range(N - 1):
        u = k / (N - 2)
        alto = S(0, .45, u + .06)
        solta = S(.55, 1, u)
        t = K.tela(32, 80)
        topo = 76 - 70 * alto
        base = 76 - 66 * solta
        pts = []
        y, i = base, 0
        while y >= topo:
            x = 16 + math.sin(y * .15 - u * 9) * 7
            if elemento == "tempestade":
                x += (i % 2) * 9 - 4.5
            pts.append((x, y))
            y -= 6
            i += 1
        if len(pts) > 1:
            t.linha(pts, .4, 4)
            t.linha(pts, .74, 2)
            t.linha(pts, 1.0, 1)
        for i, (x, y) in enumerate(pts):
            if i % 2:
                continue
            s = 1 if i % 4 else -1
            if elemento == "fogo":                      # línguas grandes que lambem para fora
                K.V.lingua(t, x + s * 4, y + 3, 7, 19 + (k + i) % 3 * 3, s * 5)
            elif elemento == "gelo":                    # pingentes e um floco de seis braços
                K.V.cristal(t, x, y, 16, 4.5, s * 1.05)
                K.V.cristal(t, x, y, 8, 2.5, -s * 1.9)
                if i % 4 == 0:
                    for j in range(3):
                        a = j * math.pi / 3 + u * 3
                        t.linha([(x - s * 9 - math.cos(a) * 4, y - 6 - math.sin(a) * 4), (x - s * 9 + math.cos(a) * 4, y - 6 + math.sin(a) * 4)], .9)
            else:                                        # galhos de raio que saltam a cada quadro
                d = 1 if (i + k) % 2 else .6
                K.V.raio_(t, [(x, y), (x + s * 7 * d, y - 2), (x + s * 5 * d, y - 8), (x + s * 14 * d, y - 9), (x + s * 11 * d, y - 17)], 2)
        if .35 < u < .8:
            t.estrela(16, max(9, topo), 15 * math.sin((u - .35) / .45 * math.pi), .95)
        q.append(K.pinta(t, pal, some=solta * .5, seed=k))
    return K.fim(q)


def olho(K, N=36):
    """olho celestial: um risco de luz, as pálpebras se abrem, a íris gira com uma estrela, pisca e fecha"""
    S = K.V.suave
    q = []
    for k in range(N - 1):
        u = k / (N - 2)
        ab = S(.04, .2, u) * (1 - S(.82, .94, u))
        ab *= 1 - math.exp(-((u - .55) / .03) ** 2)
        linha = S(0, .06, u + .03) * (1 - S(.95, 1, u))
        t = K.tela(96, 56)
        cx, cy = 48, 28
        alto = 16 * ab
        larg = 34 * linha
        cima = [(cx - larg + i * larg / 8, cy - math.sin(i / 16 * math.pi) * alto) for i in range(17)]
        baixo = [(cx - larg + i * larg / 8, cy + math.sin(i / 16 * math.pi) * alto * .8) for i in range(17)]
        if ab > .15:
            t.poli(cima + baixo[::-1], .14)
            r = 12 * min(1, ab * 1.2)
            t.disco(cx, cy, r, .5)
            t.disco(cx, cy, r * .66, .72)
            for i in range(8):
                a = i * math.pi / 4 + u * 4
                t.linha([(cx + math.cos(a) * r * .4, cy + math.sin(a) * r * .4), (cx + math.cos(a) * r, cy + math.sin(a) * r)], .9)
            t.disco(cx, cy, r * .34, .1)
            t.estrela(cx, cy, r * .75, .95)
        K.linha(t, [(cx, cy - alto)] + cima[8::-1], 4)
        K.linha(t, [(cx, cy - alto)] + cima[8:], 4)
        t.linha(baixo, .66, 2)
        # cílios de raios e as pontas laterais
        for i in range(2, 15, 2):
            x, y = cima[i]
            a = -math.pi / 2 + (i - 8) * .13
            c = (6 + (5 if i % 4 == 0 else 0)) * ab
            if c > 1:
                t.linha([(x + math.cos(a) * 3, y + math.sin(a) * 3), (x + math.cos(a) * (3 + c), y + math.sin(a) * (3 + c))], .76, 2)
        for s in (-1, 1):
            t.poli([(cx + s * larg, cy - 2), (cx + s * (larg + 12 * linha), cy), (cx + s * larg, cy + 2)], .8)
        if ab > .5:
            t.linha([(cx, cy + alto * .8 + 2), (cx, cy + alto * .8 + 9)], .7, 2)
            t.estrela(cx, cy + alto * .8 + 10, 4, .9)
        q.append(K.pinta(t, K.LILAS))
    return K.fim(q)


def lente(K, N=18):
    """um losango com olho desce sobre o alvo entre duas cantoneiras, e no fim as cantoneiras travam"""
    S = K.V.suave
    q = []
    for k in range(N - 1):
        u = k / (N - 2)
        desce = S(.05, .62, u)
        some = S(.82, 1, u)
        t = K.tela(64, 96)
        fecha = 1 - S(0, .3, u)
        meia = 25 + fecha * 6
        for s in (-1, 1):
            for yy, d in ((12, 1), (84, -1)):
                t.linha([(32 + s * (meia - 10), yy), (32 + s * meia, yy), (32 + s * meia, yy + d * 12)], .74, 3)
                t.linha([(32 + s * (meia - 9), yy), (32 + s * meia, yy)], 1.0)
        y = 16 + 64 * desce
        for x in range(10, 55, 3):
            t.linha([(x, y), (x + 1, y)], .9 if (x + k) % 2 else .6, 2)
        t.poli([(32, y - 9), (42, y), (32, y + 9), (22, y)], .34)
        t.linha([(32, y - 9), (42, y), (32, y + 9), (22, y), (32, y - 9)], .84, 2)
        t.disco(32, y, 3, .9)
        t.estrela(32, y, 7, 1.0)
        if .64 < u:
            t.estrela(32, 48, 20 * math.sin(min(1, (u - .64) / .3) * math.pi), .9)
        q.append(K.pinta(t, K.LILAS, some=some * .9, seed=k))
    return K.fim(q)


def marca(K, N=8):
    """olhinho em losango que fica sobre quem está sendo lido"""
    q = []
    for k in range(N):
        t = K.tela(32, 32)
        p = math.sin(k / N * TAU)
        t.poli([(16, 3 + p), (27, 14), (16, 28 - p), (5, 14)], .36)
        t.linha([(16, 3 + p), (27, 14), (16, 28 - p), (5, 14), (16, 3 + p)], .8, 2)
        t.oval(16, 14, 6, 3 if k != 5 else 1, .7)
        if k != 5:
            t.disco(16, 14, 2, 1.0)
        q.append(K.pinta(t, K.LILAS))
    return q


def alerta(K, N=12):
    """o aviso: um losango de ouro com um traço, que pulsa duas vezes"""
    q = []
    for k in range(N - 1):
        u = k / (N - 2)
        r = (10 + 5 * abs(math.sin(u * math.pi * 2))) * K.V.suave(0, .1, u + .05)
        t = K.tela(48, 48)
        P = [(24, 24 - r * 1.3), (24 + r, 24), (24, 24 + r * 1.3), (24 - r, 24)]
        t.poli(P, .4)
        t.linha(P + [P[0]], .9, 2)
        t.poli([(21, 24 - r * .8), (27, 24 - r * .8), (25, 24 + r * .2), (23, 24 + r * .2)], 1.0)
        t.disco(24, 24 + r * .65, 2.5, 1.0)
        for i in range(8):
            a = i * math.pi / 4
            t.linha([(24 + math.cos(a) * (r + 6), 24 + math.sin(a) * (r + 6)), (24 + math.cos(a) * (r + 10), 24 + math.sin(a) * (r + 10))], .7, 2)
        q.append(K.pinta(t, K.V.OURO, some=K.V.suave(.8, 1, u), seed=k))
    return K.fim(q)


def efeitos(V):
    K = _c.carrega(V)
    R = V.RAIZ
    E = {}
    # oito placas que vêm de fora e se encaixam no corpo (o osso filho anda no eixo do pai, já girado)
    ossos, anim = [R], {}
    for i, (ang, y) in enumerate(((0, 14), (90, 14), (180, 14), (270, 14), (45, 3), (135, 3), (225, 3), (315, 3))):
        ossos += [K.osso(f"o{i}", "raiz", (0, 0, 0), (0, ang, 0)), K.placa(f"p{i}", 8, 10, (0, 0), (32, 40), (0, y, -6), 0, f"o{i}")]
        atraso = .02 * i
        anim[f"p{i}"] = {"position": [0, 0, f"math.lerp(-22.0, 0.0, math.clamp((query.life_time - {atraso:.2f}) * 3.2, 0.0, 1.0))"]}
    E["mg_placas"] = dict(quadros=lajes(K), tam=(32, 40), dura=22, bones=ossos, anim=anim)
    pedras = [R, K.osso("gira")]
    anim = {"raiz": {"scale": K.nasce_morre(160, .4, .3)}, "gira": V.giro(75)}
    for i, (tam, y) in enumerate(((6, 8), (4, 15), (5, 3))):
        pedras += [K.osso(f"o{i}", "gira", (0, 0, 0), (0, i * 120, 0)), K.placa(f"p{i}", tam, tam, (0, 0), (24, 24), (0, y, -13), 0, f"o{i}")]
        anim[f"o{i}"] = {"position": [0, f"math.sin(query.life_time * 130.0 + {i * 120}) * 1.5", 0]}
    E["mg_pedrinhas"] = dict(quadros=pedregulhos(K), laco=4, tam=(24, 24), dura=160, bones=pedras, anim=anim)
    E["mg_pedra_quebra"] = dict(quadros=pedra_quebra(K), tam=(64, 80), dura=14, bones=[R] + K.cruz(32, 40, 64, 80, -2), anim={"raiz": {"scale": 1.0}})
    E["mg_troca"] = dict(quadros=troca(K), tam=(48, 48), dura=20, bones=[R] + K.cruz(12, 12, 48, 48, -6), anim={"raiz": {"scale": 1.0}})
    for el in ("fogo", "gelo", "tempestade"):
        E[f"mg_forja_{el}"] = dict(quadros=forja(K, el), tam=(32, 80), dura=20, bones=[R] + K.cruz(9, 22, 32, 80, 0), anim={"raiz": {"scale": 1.0}})
    E["mg_olho"] = dict(quadros=olho(K), tam=(96, 56), dura=82, bones=[R, K.placa("a", 40, 23, (0, 0), (96, 56), (0, -11.5, 0))],
                        anim={"raiz": {"position": [0, "math.sin(query.life_time * 90.0) * 1.0", 0]}})
    E["mg_olho_fecha"] = dict(quadros=K.fim([olho(K)[i] for i in (27, 29, 30, 31, 32, 33, 34)]), tam=(96, 56), dura=10, bones=[R, K.placa("a", 40, 23, (0, 0), (96, 56), (0, -11.5, 0))], anim={"raiz": {"scale": 1.0}})
    E["mg_lente"] = dict(quadros=lente(K), tam=(64, 96), dura=20, bones=[R] + K.cruz(24, 36, 64, 96, 0), anim={"raiz": {"scale": 1.0}})
    E["mg_leitura"] = dict(quadros=marca(K), laco=6, tam=(32, 32), dura=200, bones=[R] + K.cruz(8, 8, 32, 32, 0), anim={"raiz": {"scale": 1.0}})
    E["mg_alerta"] = dict(quadros=alerta(K), tam=(48, 48), dura=20, bones=[R, K.placa("a", 16, 16, (0, 0), (48, 48), (0, -8, 0))], anim={"raiz": {"scale": 1.0}})
    return E
