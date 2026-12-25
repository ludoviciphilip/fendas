"""Barreiras (arcana, juramento) e selos: coluna de aurora, sudário, hino, sentença, lamento e último canto."""
import importlib.util, math
from pathlib import Path
import numpy as np
from PIL import Image

_s = importlib.util.spec_from_file_location("mg_comum", Path(__file__).with_name("mg_comum.py"))
_c = importlib.util.module_from_spec(_s); _s.loader.exec_module(_c)
TAU = math.tau


def paletas(h):
    return dict(
        ARCANA=h("ffffff ece6ff bcaaff 8a70ee 5a42c0 2a1a6a"),
        JURA=h("ffffff fff4cc ffd874 e8a63a a86a22 4a2a14"),
        AURORA=h("ffffff eafff2 9dffd0 45d4b4 4f86dc 6b3fae"),
        ROSA=h("ffffff ffe4f4 ffaee0 e06ac0 9a46b0 4a2070"),
        VEU=h("e9d2ff a070dc 653aa0 3f2268 26123f 100820"),
        PRANTO=h("ffffff dcfff8 8ff0e0 4fb8c4 3a6a98 1c2a50"),
        CEU=h("ffffff fff6dc f4d89a c8a8d8 7a70b8 2c2a5c"),
    )


def pontilhado(c, forte=.5):
    """apaga em xadrez o miolo fraco: dá para ver através sem meia transparência"""
    y, x = np.mgrid[0:c.shape[0], 0:c.shape[1]]
    return np.where((c > 0) & (c < forte) & (((x // 2) + (y // 2)) % 2 == 0), 0, c)


def calor(t):
    return np.asarray(t.im).astype(float) / 255


def racha(t, rng, n, x0, y0, comp):
    """trincas vazadas com um fio claro na borda: rachadura se lê pelo vão, não por mais brilho"""
    for i in range(n):
        ang = i * TAU / n + rng.uniform(-.4, .4)
        pts = [(x0, y0)]
        for _ in range(3):
            ang += rng.uniform(-.7, .7)
            d = comp * rng.uniform(.24, .4)
            pts.append((pts[-1][0] + math.cos(ang) * d, pts[-1][1] + math.sin(ang) * d))
        t.linha([(x - 1, y) for x, y in pts], .84, 1)
        t.linha(pts, 0, 2)


# ======================= BARREIRA ARCANA =======================
def placa_hex(K, P, fase, k, N=8, brilho=0.0, parte=0.0):
    t = K.tela(32, 48)
    H = [(16, 1), (30, 11), (30, 37), (16, 47), (2, 37), (2, 11)]
    cx, cy = 16, 24
    t.linha(H + [H[0]], .72, 3)
    t.linha(H + [H[0]], .95, 1)
    dentro = [(cx + (x - cx) * .55, cy + (y - cy) * .55) for x, y in H]
    t.linha(dentro + [dentro[0]], .5, 1)
    for i in (0, 2, 4):
        t.linha([dentro[i], H[i]], .5, 1)
    t.losango(cx, cy, 4, 6, .66)
    t.losango(cx, cy, 2, 3, 1.0)
    for x, y in H:
        t.disco(x, y, 2, .95)
    # um reflexo sobe pela placa
    y = 46 - (k / N) * 56
    for dy, v in ((0, .9), (4, .6)):
        t.linha([(5, y + dy + 5), (27, y + dy - 5)], v, 1)
    if fase >= 1:
        racha(t, np.random.default_rng(31), 3, 20, 16, 24)
    if fase >= 2:
        racha(t, np.random.default_rng(32), 4, 10, 33, 18)
        t.poli([(30, 11), (30, 27), (19, 20)], 0)
        t.poli([(2, 37), (12, 44), (11, 33)], 0)
        t.linha([(30, 11), (19, 20), (30, 27)], .9, 1)
    c = calor(t)
    if brilho:
        c = np.where(c > 0, np.clip(c + brilho, 0, 1), 0)
    return K.pinta(c, P, some=parte, seed=40 + k)


def anel(K, n, raio, larg, alt, y, W, H, anim_giro, bob=True, nome="g"):
    """placas em volta do mago; o miolo fica vazio para ver o combate"""
    ossos = [K.V.RAIZ, K.osso(nome)]
    anim = {nome: anim_giro} if anim_giro else {}
    for i in range(n):
        ossos.append(K.osso(f"r{i}", nome, (0, 0, 0), (0, i * 360 / n, 0)))
        ossos.append(K.placa(f"p{i}", larg, alt, (0, 0), (W, H), (0, y, -raio), 0, f"r{i}"))
        if bob:
            anim[f"p{i}"] = {"position": [0, f"math.sin(query.life_time * 150.0 + {i * 360 / n}) * 0.9", 0]}
    return ossos, anim


def barreira(K, E, P):
    for fase in range(3):
        ossos, anim = anel(K, 5, 15, 11, 17, 3, 32, 48, {"rotation": [0, "query.life_time * 45.0", 0]})
        anim["raiz"] = {"scale": "math.min(1.0, 0.35 + query.life_time * 4.0)"}
        E[f"mg_barr_{fase + 1}"] = dict(quadros=[placa_hex(K, P, fase, k) for k in range(8)], laco=8, tam=(32, 48), dura=250, bones=ossos, anim=anim)
    ossos, anim = anel(K, 5, 16, 12, 18, 3, 32, 48, {"rotation": [0, "query.life_time * 45.0", 0]}, False)
    E["mg_barr_golpe"] = dict(quadros=K.fim([placa_hex(K, P, 0, k, brilho=(.5, .35, .2, .05)[k], parte=(0, 0, .3, .65)[k]) for k in range(4)]), tam=(32, 48), dura=6, bones=ossos, anim=anim or {"raiz": {"scale": 1.0}})
    q = []
    for k in range(9):
        u = k / 8
        t = K.tela(32, 48)
        rng = np.random.default_rng(5)
        for i in range(9):
            x, y = 6 + (i % 3) * 10, 8 + (i // 3) * 15
            d = 1 + u * rng.uniform(.3, 1.0)
            K.caco(t, 16 + (x - 16) * d, 24 + (y - 24) * d + 14 * u * u, 6 * (1 - u * .7), rng.uniform(0, TAU) + u * 4 * (1 if i % 2 else -1), .66)
        if k < 2:
            t.estrela(16, 24, 15, .95)
        q.append(K.pinta(t, P, some=max(0, u - .55) * 1.7, seed=k))
    ossos, anim = anel(K, 5, 15, 13, 20, 2, 32, 48, None, False)
    for i in range(5):
        anim[f"p{i}"] = {"position": [0, 0, "-query.life_time * 26.0"]}
    E["mg_barr_estoura"] = dict(quadros=K.fim(q), tam=(32, 48), dura=12, bones=ossos, anim=anim)


# ======================= JURAMENTO DA LUZ =======================
def ogiva(K, P, fase, k, N=8, brilho=0.0, parte=0.0):
    """arco de capela: ponta em ogiva, um raio no meio e duas asas pequenas no alto"""
    t = K.tela(40, 64)
    contorno = [(5, 63), (5, 30), (8, 18), (14, 9), (20, 2), (26, 9), (32, 18), (35, 30), (35, 63)]
    t.linha(contorno, .66, 4)
    t.linha(contorno, .95, 1)
    t.linha([(10, 62), (10, 30), (13, 20), (20, 11), (27, 20), (30, 30), (30, 62)], .48, 1)
    t.linha([(20, 12), (20, 60)], .62, 2)
    t.linha([(11, 36), (29, 36)], .62, 2)
    t.estrela(20, 36, 9 + (k % 4 == 0) * 2, .92)
    for s in (-1, 1):
        for j in range(3):
            t.poli([(20 + s * 12, 19 + j * 4), (20 + s * (19 - j), 10 + j * 6), (20 + s * 15, 23 + j * 4)], .74 - j * .1)
    t.estrela(20, 3, 4, 1.0)
    # conta de luz que sobe pelos dois montantes
    y = 62 - (k / N) * 44
    for x in (5, 35):
        t.disco(x, y, 2.2, 1.0)
    if fase >= 1:
        racha(t, np.random.default_rng(51), 3, 9, 26, 20)
        racha(t, np.random.default_rng(52), 2, 30, 48, 18)
    if fase >= 2:
        racha(t, np.random.default_rng(53), 4, 21, 36, 26)
        t.poli([(14, 0), (27, 0), (29, 17), (23, 11), (19, 19), (16, 8)], 0)
        t.linha([(15, 9), (19, 19), (23, 11), (29, 17)], 1.0, 1)
        t.poli([(33, 40), (40, 36), (40, 54), (33, 50)], 0)
    c = calor(t)
    if brilho:
        c = np.where(c > 0, np.clip(c + brilho, 0, 1), 0)
    return K.pinta(c, P, some=parte, seed=60 + k)


def juramento(K, E, P):
    giro = {"rotation": [0, "query.life_time * -22.0", 0]}
    for fase in range(3):
        ossos, anim = anel(K, 4, 18, 15, 23, 0, 40, 64, giro)
        anim["raiz"] = {"scale": [1.0, "math.min(1.0, query.life_time * 3.5)", 1.0]}
        E[f"mg_jura_{fase + 1}"] = dict(quadros=[ogiva(K, P, fase, k) for k in range(8)], laco=8, tam=(40, 64), dura=330, bones=ossos, anim=anim)
    ossos, anim = anel(K, 4, 19, 16, 24, 0, 40, 64, giro, False)
    E["mg_jura_golpe"] = dict(quadros=K.fim([ogiva(K, P, 0, k, brilho=(.5, .35, .2, .05)[k], parte=(0, 0, .3, .65)[k]) for k in range(4)]), tam=(40, 64), dura=6, bones=ossos, anim=anim)
    q = []
    for k in range(11):
        u = k / 10
        t = K.tela(40, 64)
        rng = np.random.default_rng(9)
        for i in range(12):
            x, y = 8 + (i % 3) * 12, 10 + (i // 3) * 15
            d = 1 + u * rng.uniform(.3, .9)
            K.caco(t, 20 + (x - 20) * d, 32 + (y - 32) * d + 22 * u * u, 6 * (1 - u * .6), rng.uniform(0, TAU) + u * 5, .66)
        if k < 3:
            t.linha([(20, 2), (20, 62)], 1.0, 5 - k)
            t.linha([(2, 34), (38, 34)], 1.0, 5 - k)
        q.append(K.pinta(t, P, some=max(0, u - .6) * 2, seed=k))
    ossos, anim = anel(K, 4, 18, 17, 27, 0, 40, 64, None, False)
    for i in range(4):
        anim[f"p{i}"] = {"position": [0, 0, "-query.life_time * 22.0"]}
    E["mg_jura_estoura"] = dict(quadros=K.fim(q), tam=(40, 64), dura=14, bones=ossos, anim=anim)


# ======================= COLUNA DE AURORA =======================
def cortina(K, pals, fase, larg=1.0, ate=128, de=0, denso=1.0):
    """fitas verticais que ondulam, com vãos largos entre elas; `de`..`ate` = trecho aceso (0 = topo)"""
    y = np.mgrid[0:128, 0:64][0]
    out = Image.new("RGBA", (64, 128))
    for j, (x0, g, amp, f0, pal) in enumerate(((8, 3, 4, 0, 0), (20, 2, 6, .3, 1), (32, 5, 3, .55, 0), (45, 2, 6, .8, 1), (56, 3, 4, .15, 0))):
        t = K.tela(64, 128)
        pts = [(32 + (x0 - 32) * larg + math.sin(yy * .075 + (fase + f0) * TAU) * amp * larg, yy) for yy in range(0, 129, 4)]
        for i in range(len(pts) - 1):
            pisca = .5 + .5 * math.sin((i * 4 / 128 + fase + f0) * TAU * 2)
            t.linha(pts[i:i + 2], .34 + .3 * pisca, max(1, round(g * 2.2 * larg * denso)))
            t.linha(pts[i:i + 2], .62 + .36 * pisca, max(1, round(g * .8 * larg)))
        for i in range(3):
            yy = 126 - ((fase + f0 + i / 3) % 1) * 120
            t.estrela(32 + (x0 - 32) * larg + math.sin(yy * .075 + (fase + f0) * TAU) * amp * larg, yy, 4, .95)
        c = pontilhado(calor(t), .55)
        c = np.where((y >= de) & (y < ate), c, 0)
        out.alpha_composite(K.pinta(c, pals[pal], borda=False))
    return out


def aurora(K, E, A, R):
    R3 = [K.V.RAIZ] + [K.placa(f"p{i}", 40, 112, (0, 0), (64, 128), (0, 0, 0), i * 60) for i in range(3)]
    E["mg_aurora"] = dict(quadros=[cortina(K, (A, R), k / 10) for k in range(10)], laco=12, tam=(64, 128), dura=400, bones=R3,
                          anim={"raiz": {"rotation": [0, "query.life_time * 25.0", 0]}})
    q = []
    for k in range(6):
        u = k / 5
        im = cortina(K, (A, R), u, larg=.12 + .88 * max(0, u - .4) / .6, ate=int(128 * min(1, u * 2 + .2)))
        t = K.tela(64, 128)
        if u < .8:
            t.estrela(32, min(124, 128 * min(1, u * 2 + .2)), 12, 1.0)
        im.alpha_composite(K.pinta(t, A))
        q.append(im)
    E["mg_aurora_nasce"] = dict(quadros=K.fim(q), tam=(64, 128), dura=9, bones=R3, anim={"raiz": {"scale": 1.0}})
    q = [cortina(K, (A, R), k / 8, larg=1 - .9 * k / 7, ate=int(128 * (1 - .7 * k / 7))) for k in range(8)]
    E["mg_aurora_fim"] = dict(quadros=K.fim(q), tam=(64, 128), dura=10, bones=R3, anim={"raiz": {"scale": 1.0}})


# ======================= SUDÁRIO =======================
def pano(K, P, fase, some=0.0, seed=71):
    """pano de mortalha: barra esfarrapada, rasgos que deixam ver o outro lado e uma costura clara"""
    rng = np.random.default_rng(seed)
    t = K.tela(48, 64)
    topo = [(x, 7 + math.sin(x * .2 + fase * TAU) * 4) for x in range(0, 49, 6)]
    barra = []
    for i, x in enumerate(range(48, -1, -6)):
        barra.append((x, (62 if i % 2 else 44) + math.sin(x * .3 - fase * TAU) * 4 - rng.uniform(0, 6)))
    t.poli(topo + barra, .34)
    for x in (7, 19, 31, 42):
        pts = [(x + math.sin(y * .13 + fase * TAU + x) * 3, y) for y in range(8, 56, 5)]
        t.linha(pts, .52, 3)
        t.linha(pts, .2, 1)
    for x, y, larg_, alto in ((8, 14, 3, 17), (19, 30, 4, 23), (35, 12, 3, 14), (43, 29, 3, 19), (28, 44, 3, 12), (9, 40, 2, 9)):
        dx = math.sin(fase * TAU + y) * 2
        t.poli([(x + dx + 5, y), (x + dx + larg_, y + alto * .45), (x + dx + larg_ + 1, y + alto * .55), (x + dx - 4, y + alto), (x + dx - 1, y + alto * .5), (x + dx - 2, y + alto * .4)], 0)
    t.linha(topo, .86, 2)
    for i in range(0, 8, 2):
        t.linha([topo[i], (topo[i][0] + 2, topo[i][1] + 5)], 1.0, 1)
    return K.pinta(t, P, rim=.66, some=some, seed=seed)


def sudario(K, E, P):
    quadros = [pano(K, P, k / 8) for k in range(8)]

    def arco(dura, nasce):
        ossos, anim = [K.V.RAIZ], {"raiz": {"scale": [1.0, nasce, 1.0]}}
        for i, (x, z, a) in enumerate(((-36, 12, -34), (-19, 3, -18), (0, 0, 0), (19, 3, 18), (36, 12, 34))):
            ossos.append(K.placa(f"p{i}", 21, 30, (0, 0), (48, 64), (x, 0, z), a))
            anim[f"p{i}"] = {"rotation": [f"math.sin(query.life_time * 300.0 + {i * 70}) * 9.0 - 8.0", 0, 0]}
        return ossos, anim
    ossos, anim = arco(40, "math.min(1.0, 0.2 + query.life_time * 4.0)")
    E["mg_sudario"] = dict(quadros=quadros, laco=10, tam=(48, 64), dura=40, bones=ossos, anim=anim)
    ossos, anim = arco(14, "math.max(0.3, 1.0 - query.life_time)")
    E["mg_sudario_fim"] = dict(quadros=K.fim([pano(K, P, k / 8, some=(k / 8) * .95) for k in range(8)]), tam=(48, 64), dura=14, bones=ossos, anim=anim)
    q = []
    for k in range(8):
        t = K.tela(128, 16)
        pts = [(x, 6 + math.sin(x / 128 * TAU * 3 + k / 8 * TAU) * 3) for x in range(0, 129, 4)]
        t.linha(pts, .4, 5)
        t.linha([(x, y - 2) for x, y in pts], .86, 1)
        for x in range(10, 128, 32):
            t.poli([(x, 8), (x + 5, 8), (x + 2 + math.sin(k / 8 * TAU + x) * 3, 15)], .34)
        q.append(K.pinta(t, P, rim=.6))
    E["mg_sudario_cego"] = dict(quadros=q, laco=8, tam=(128, 16), dura=85, bones=[K.V.RAIZ, K.V.aro("a", 7, 5, 0, 128, 16, 8, "raiz")],
                                anim={"a": {"rotation": [8, "query.life_time * -140.0", 0]}})


# ======================= HINO =======================
def sino(K, P, k, N=8, some=0.0):
    t = K.tela(32, 32)
    g = math.sin(k / N * TAU)
    dx = g * 3
    t.poli([(16, 5), (21, 8), (23, 18), (27 + dx * .4, 23), (5 + dx * .4, 23), (9, 18), (11, 8)], .7)
    t.linha([(12, 10), (11, 19), (8 + dx * .4, 22)], .95, 2)
    t.linha([(5 + dx * .4, 23), (27 + dx * .4, 23)], .5, 2)
    t.disco(16 + dx, 27, 3, .86)
    t.disco(16, 4, 2.5, .6)
    for s in (-1, 1):  # asinhas: um sino do coro, não um sino de porta
        for j in range(2):
            t.poli([(16 + s * 8, 9 + j * 4), (16 + s * (16 - j * 2), 2 + j * 6 - g), (16 + s * 10, 14 + j * 3)], .92 - j * .2)
    return K.pinta(t, P, some=some, seed=k)


def vozes(K, ossos, anim, raio, y, lado, conta):
    ossos.append(K.osso("gira"))
    anim["gira"] = {"rotation": [0, "query.life_time * 70.0", 0]}
    for i in range(6):
        ossos.append(K.osso(f"r{i}", "gira", (0, 0, 0), (0, i * 60, 0)))
        ossos.append(K.placa(f"p{i}", lado, lado, (0, 0), (32, 32), (0, y, -raio), 0, f"r{i}"))
        a = {"position": [0, f"math.sin(query.life_time * 260.0 + {i * 60}) * 1.3", 0]}
        if conta:
            a["scale"] = f"(query.property('fendas:longe') > {i + .5}) ? 1.0 : 0.0"
        anim[f"p{i}"] = a
    return ossos, anim


def onda_som(K, P, k, N, arcos=3):
    """meias-luas de som que se abrem para os lados e sobem"""
    u = k / (N - 1)
    t = K.tela(64, 64)
    for j in range(arcos):
        v = u * 1.5 - j * .22
        if not 0 < v < 1:
            continue
        r = 8 + 24 * v
        for s in (-1, 1):
            pts = [(32 + s * math.cos(a) * r, 40 - 14 * v + math.sin(a) * r * .8) for a in np.linspace(-.9, .9, 12)]
            t.linha(pts, .95 - v * .45, max(1, round(4 * (1 - v))))
    for i in range(6):
        x, y = 10 + i * 9, 56 - u * (30 + (i * 13) % 22)
        t.estrela(x, y, 4 * (1 - u), .85)
    return K.pinta(t, P, some=max(0, u - .6) * 1.8, seed=k)


def hino(K, E, P):
    E["mg_hino_canta"] = dict(quadros=K.fim([onda_som(K, P, k, 11) for k in range(11)]), tam=(64, 64), dura=16,
                              bones=[K.V.RAIZ] + K.cruz(52, 52, 64, 64, 6), anim={"raiz": {"scale": 1.0}})
    ossos, anim = vozes(K, [K.V.RAIZ], {}, 9, 36, 7, True)
    E["mg_hino_coro"] = dict(quadros=[sino(K, P, k) for k in range(8)], laco=10, tam=(32, 32), dura=400, longo=True, bones=ossos, anim=anim)
    q = []
    for k in range(10):
        u = k / 9
        t = K.tela(48, 64)
        for x, atraso in ((8, 0), (40, .12), (24, .24)):
            v = min(1, max(0, u * 1.8 - atraso))
            topo = 62 - 46 * v
            t.poli([(x - 3, 63 - 40 * max(0, u - .45)), (x, topo), (x + 3, 63 - 40 * max(0, u - .45))], .6)
            t.linha([(x, topo), (x, min(62, topo + 18))], .95, 1)
        y = 52 - 40 * K.V.suave(0, .8, u)
        for i in range(12):  # louro: folhas em volta de um aro que sobe
            a_ = i * TAU / 12
            x, yy = 24 + math.cos(a_) * 19, y + math.sin(a_) * 7
            lado = -1 if x < 24 else 1
            t.poli([(x - 2, yy + 1), (x + lado, yy - 6), (x + 2, yy + 1), (x, yy + 3)], .9 if math.sin(a_) > 0 else .7)
        t.estrela(24, max(8, y - 14), 10 * math.sin(math.pi * u), 1.0)
        q.append(K.pinta(t, P, some=max(0, u - .65) * 2.4, seed=k))
    E["mg_hino_sobe"] = dict(quadros=K.fim(q), tam=(48, 64), dura=12, bones=[K.V.RAIZ] + K.cruz(24, 36, 48, 64, 4), anim={"raiz": {"scale": 1.0}})
    ossos, anim = vozes(K, [K.V.RAIZ], {}, 9, 36, 7, False)
    for i in range(6):
        anim[f"p{i}"] = {"position": [0, "-query.life_time * query.life_time * 30.0", "-query.life_time * 12.0"]}
    E["mg_hino_fim"] = dict(quadros=K.fim([sino(K, P, 0, some=k / 9) for k in range(9)]), tam=(32, 32), dura=14, bones=ossos, anim=anim)


# ======================= SENTENÇA =======================
def espada(t, x=16, y=0):
    """lâmina de ponta para baixo, guarda em arco e punho no alto"""
    t.poli([(x - 5, y + 20), (x + 5, y + 20), (x + 4, y + 52), (x, y + 63), (x - 4, y + 52)], .66)
    t.poli([(x, y + 20), (x + 5, y + 20), (x + 4, y + 52), (x, y + 63)], .42)
    t.linha([(x, y + 21), (x, y + 58)], 1.0, 1)
    t.linha([(x - 13, y + 23), (x - 8, y + 18), (x, y + 17), (x + 8, y + 18), (x + 13, y + 23)], .84, 3)
    t.linha([(x, y + 6), (x, y + 17)], .55, 4)
    t.losango(x, y + 4, 4, 4, .9)


def sentenca(K, E, P):
    q = []
    for k in range(8):
        t = K.tela(32, 80)
        espada(t, 16, 14)
        g = k / 8 * TAU
        t.linha([(16, 0), (16, 14)], .45, 1)
        for yy in range(1 + k % 4, 14, 4):
            t.disco(16, yy, 1.4, .8)
        t.estrela(16, 31, 5 + math.sin(g) * 2, .95)
        yy = 34 + (k / 8) * 34
        t.linha([(12, yy), (20, yy - 3)], 1.0, 1)
        q.append(K.pinta(t, P, rim=.55))
    ossos = [K.V.RAIZ, K.osso("pende", pivot=(0, 30, 0)), K.placa("a", 9, 23, (0, 0), (32, 80), (0, 0, 0), 0, "pende"), K.placa("b", 9, 23, (0, 0), (32, 80), (0, 0, 0), 90, "pende"), K.osso("gira")]
    anim = {"pende": {"rotation": ["math.sin(query.life_time * 130.0) * 4.0", 0, "math.cos(query.life_time * 100.0) * 4.0"]}, "gira": {"rotation": [0, "query.life_time * 90.0", 0]}}
    # o peso guardado: cinco lascas acesas na guarda, uma a uma
    for i in range(5):
        ossos.append(K.osso(f"r{i}", "gira", (0, 0, 0), (0, i * 72, 0)))
        ossos.append(K.placa(f"s{i}", 3, 6, (10, 62), (12, 18), (0, 9, -7), 0, f"r{i}"))
        anim[f"s{i}"] = {"scale": f"(query.property('fendas:longe') > {i + .5}) ? 1.0 : 0.0"}
    E["mg_sent_marca"] = dict(quadros=q, laco=8, tam=(32, 80), dura=205, longo=True, bones=ossos, anim=anim)
    q = []
    for k in range(6):
        t = K.tela(32, 64)
        espada(t)
        t.linha([(4, 4 + k * 3), (4, 22 + k * 3)], .5, 1)
        t.linha([(28, 14 - k), (28, 30 - k)], .5, 1)
        q.append(K.pinta(t, P, rim=.55))
    E["mg_sent_voa"] = K.voa(q, 10, 20, 32, 64, 20, ponta=.5, laco=14, n=2)
    q = []
    for k in range(13):
        t = K.tela(96, 64)
        if k < 9:
            espada(t)
        v = (k - 5) / 7
        if v >= 0:
            cx, cy = 64, 40
            abre = 1 - (1 - min(1, v * 1.8)) ** 2
            fina = max(1, 6 * (1 - v))
            t.poli([(cx, cy - 39 * abre), (cx + fina, cy), (cx, cy + 23 * abre), (cx - fina, cy)], .8)
            t.poli([(cx - 30 * abre, cy), (cx, cy - fina), (cx + 30 * abre, cy), (cx, cy + fina)], .8)
            for i in range(8):
                a = i * TAU / 8 + .4
                K.caco(t, cx + math.cos(a) * 26 * abre, cy + math.sin(a) * 18 * abre + 10 * v * v, 4 * (1 - v), a + v * 3, .6)
            t.estrela(cx, cy, 14 * (1 - v), 1.0)
        c = calor(t)
        if k >= 5:
            r = np.random.default_rng(k).random((32, 48)).repeat(2, 0).repeat(2, 1)
            c = np.where(r < max(0, (k - 8) / 5), 0, c)
        q.append(K.pinta(c, P, rim=.5))
    ossos = [K.V.RAIZ, K.osso("desce"), K.osso("abre")]
    ossos += [dict(K.placa(f"a{i}", 12, 24, (0, 0), (32, 64), (0, 6, 0), i * 90, "desce")) for i in range(2)]
    ossos += [K.placa(f"b{i}", 36, 36, (32, 0), (64, 64), (0, 0, 0), i * 90 + 45, "abre") for i in range(2)]
    E["mg_sent_cai"] = dict(quadros=K.fim(q), tam=(96, 64), dura=18, bones=ossos,
                            anim={"desce": {"position": [0, "math.lerp(34.0, 0.0, math.pow(math.min(1.0, query.life_time / 0.34), 2.0))", 0]}, "abre": {"scale": "query.life_time > 0.32 ? 1.0 : 0.0"}})


# ======================= LAMENTO =======================
def alma(K, P, k, N):
    """figura de capuz, rosto erguido e boca aberta, braços caídos para fora e a mortalha que se desfaz"""
    u = k / (N - 1)
    t = K.tela(64, 96)
    on = math.sin(u * TAU * 2)
    t.poli([(22, 32), (42, 32), (48, 60), (44 + on * 3, 80), (38, 70), (34 - on * 3, 95), (30, 72), (22 + on * 3, 86), (16, 60)], .45)
    for s in (-1, 1):
        braco = [(32 + s * 9, 36), (32 + s * 20, 46), (32 + s * 26, 38 - on * 4)]
        t.linha(braco, .6, 5)
        for j in range(3):
            t.linha([braco[-1], (braco[-1][0] + s * (5 - j), braco[-1][1] - 6 + j * 5)], .78, 1)
        for j in range(3):
            t.linha([(braco[1][0] - s * j * 4, braco[1][1] - j * 3), (braco[1][0] - s * j * 3 + on * s * 2, braco[1][1] + 14 - j * 2)], .36, 3)
    t.poli([(32, 3), (45, 12), (46, 32), (32, 38), (18, 32), (19, 12)], .56)
    t.poli([(32, 10), (40, 16), (38, 32), (32, 35), (26, 32), (24, 16)], .9)
    for s in (-1, 1):
        t.linha([(32 + s * 2, 19), (32 + s * 7, 17)], .08, 2)
        for j in range(5):
            y = 20 + j * 5 + (k * 3) % 5
            t.disco(32 + s * (5 + j * .8), y, 1.3, .7)
    t.oval(32, 28, 3, 4 + 2 * abs(on), .08)
    c = pontilhado(np.where(np.mgrid[0:96, 0:64][0] > 58, calor(t), 0), .5) + np.where(np.mgrid[0:96, 0:64][0] <= 58, calor(t), 0)
    return K.pinta(c, P, some=max(0, u - .65) * 2.4 + max(0, .12 - u) * 4, seed=k)


def lamento(K, E, P):
    E["mg_lamento"] = dict(quadros=K.fim([alma(K, P, k, 16) for k in range(16)]), tam=(64, 96), dura=30,
                           bones=[K.V.RAIZ, K.placa("a", 32, 48, (0, 0), (64, 96), (0, 0, 0))],
                           anim={"raiz": {"position": [0, "14.0 + math.min(1.0, query.life_time * 2.0) * 16.0", 0]}})
    q = []
    for k in range(10):
        u = k / 9
        t = K.tela(48, 32)
        for j, (dy, v) in enumerate(((0, .95), (8, .66), (15, .45))):
            pts = [(2 + i * 4, 6 + dy + ((i - 5.5) / 5.5) ** 2 * 8) for i in range(12)]
            t.linha(pts, v, 3 - j)
        for i in (8, 24, 40):
            t.poli([(i, 20), (i + 3, 27), (i, 31), (i - 3, 27)], .7)
        q.append(K.pinta(t, P, some=max(0, u - .45) * 1.6, seed=k))
    ossos, anim = [K.V.RAIZ], {}
    for i in range(10):
        ossos.append(K.osso(f"r{i}", "raiz", (0, 0, 0), (0, i * 36, 0)))
        ossos.append(K.osso(f"v{i}", f"r{i}"))
        ossos.append(K.placa(f"p{i}", 24, 16, (0, 0), (48, 32), (0, 8, -6), 0, f"v{i}"))
        anim[f"v{i}"] = {"position": [0, 0, "-math.min(106.0, query.life_time * 190.0)"], "scale": "math.min(2.6, 0.5 + query.life_time * 4.0)"}
    E["mg_lamento_onda"] = dict(quadros=K.fim(q), tam=(48, 32), dura=13, bones=ossos, anim=anim)
    q = []
    for k in range(10):
        u = k / 9
        t = K.tela(48, 32)
        d = 1 + 12 * u
        for s in (-1, 1):
            metade = [(24 + s * d, 4 + u * 4), (24 + s * (14 + d), 7 + u * 8), (24 + s * (11 + d), 20 + u * 8), (24 + s * d, 29 + u * 3), (24 + s * (4 + d), 21), (24 + s * d, 14)]
            t.poli(metade, .5)
            t.poli([metade[0], metade[1], metade[5]], .7)
            t.poli([metade[2], metade[3], metade[4]], .34)
            t.linha(metade + [metade[0]], .92, 1)
        if k < 4:
            t.linha([(25, 0), (20, 10), (28, 17), (23, 31)], 1.0, 3 - k // 2)
        q.append(K.pinta(t, P, some=max(0, u - .5) * 1.8, seed=k))
    E["mg_lamento_quebra"] = dict(quadros=K.fim(q), tam=(48, 32), dura=16, bones=[K.V.RAIZ] + K.cruz(18, 12, 48, 32, 2), anim={"raiz": {"scale": 1.0}})


# ======================= ÚLTIMO CANTO =======================
def pluma(t, K, x, y, comp, ang, v):
    p = K.giro_pts(x, y, [(0, 0), (comp * .3, -comp * .13), (comp * .8, -comp * .1), (comp, 0), (comp * .75, comp * .12), (comp * .25, comp * .1)], ang)
    t.poli(p, v)
    t.linha([p[0], p[3]], min(1.0, v + .22), 1)


def anjo(K, P, k, N):
    """anjo que canta de cabeça erguida: uma asa inteira, a outra partida, penas caindo e o halo aberto"""
    u = k / (N - 1)
    abre = K.V.suave(0, .28, u)
    on = math.sin(u * TAU * 2)
    t = K.tela(128, 96)
    for i in range(10):  # asa inteira
        a = math.pi + .95 - i * .2 * abre - .1 + on * .03 * i / 3
        pluma(t, K, 56, 40, (25 + i * 3.4 if i < 7 else 52 - (i - 7) * 7) * (.45 + .55 * abre), a, .5 + .04 * i)
    # asa partida: o osso sobe, quebra e a ponta pende
    for i in range(3):
        pluma(t, K, 74 + i * 5, 36 - i * 3, 17 - i * 2, 1.0 + i * .12, .56 + .06 * i)
    t.linha([(71, 40), (88, 24)], .84, 4)
    t.linha([(94, 29 + on), (98, 46 + on)], .84, 3)
    for i in range(4):
        pluma(t, K, 95 + i, 31 + i * 5 + on, 20 - i * 2, 1.45 - i * .12, .5 + .06 * i)
    for x, y in ((88, 24), (94, 29)):
        t.estrela(x, y + on, 4, 1.0)
    for i in range(6):
        v = (u * 1.4 + i * .17) % 1
        pluma(t, K, 94 + (i * 11) % 28 + math.sin(v * 9) * 3, 30 + v * 62, 8, 1.9 + math.sin(v * 7 + i), .66)
    t.poli([(56, 38), (72, 38), (76, 64), (84, 90), (70, 84), (64, 95), (57, 84), (44, 90), (52, 64)], .6)
    for x in (58, 64, 70):
        t.linha([(x, 48), (x + (x - 64) * .9, 86)], .34, 2)
    for s in (-1, 1):  # mãos juntas no peito
        t.linha([(64 + s * 8, 40), (64 + s * 11, 52), (64 + s * 2, 49)], .76, 4)
    t.disco(64, 49, 3, .9)
    t.poli([(55, 26), (59, 19), (69, 19), (73, 26), (76, 47), (69, 40), (59, 40), (52, 47)], .46)  # cabelo
    t.poli([(58, 25), (64, 21), (70, 25), (69, 36), (64, 41), (59, 36)], .92)
    for s in (-1, 1):  # olhos fechados
        t.linha([(64 + s * 1.5, 30), (64 + s * 3, 31), (64 + s * 4.5, 30)], .2, 1)
    t.oval(64, 36, 1.5, 1.5 + abs(on), .2)
    halo = [(64 + math.cos(a) * 13, 16 + math.sin(a) * 5) for a in np.linspace(-.9, TAU - 1.7, 30)]
    t.linha(halo, .95, 2)
    for i, a in enumerate((-2.5, -1.57, -.65)):
        d = 18 + 6 * ((k + i * 2) % 6) / 6
        t.linha([(64 + math.cos(a) * d, 26 + math.sin(a) * d), (64 + math.cos(a) * (d + 7), 26 + math.sin(a) * (d + 7))], .84, 2)
    return K.pinta(t, P, rim=.72, some=max(0, u - .72) * 3 + max(0, .1 - u) * 5, seed=k)


def queda(K, P):
    """pena-lâmina que desce; à direita, o estouro de penugem no chão"""
    q = []
    for k in range(13):
        t = K.tela(64, 96)
        if k < 9:
            t.poli([(16, 95), (9, 72), (6, 40), (11, 14), (18, 1), (22, 20), (27, 44), (23, 74)], .66)
            t.linha([(16, 95), (17, 4)], 1.0, 2)
            for y in range(22, 74, 9):
                t.linha([(17, y + 10), (9, y)], .4, 2)
                t.linha([(17, y + 10), (25, y)], .84, 1)
            t.linha([(3, 8 + k * 2), (3, 34 + k * 2)], .5, 1)
            t.linha([(30, 2 + k * 2), (30, 24 + k * 2)], .5, 1)
        v = (k - 5) / 7
        if v >= 0:
            abre = 1 - (1 - min(1, v * 2)) ** 2
            t.estrela(48, 34, 15 * (1 - v), 1.0)
            for i in range(7):
                a = math.pi + i * math.pi / 6
                pluma(t, K, 48 + math.cos(a) * 4 * abre, 40 + math.sin(a) * 4 * abre + 14 * v * v, 13 * abre * (1 - .4 * v), a, .7)
        r = np.random.default_rng(k).random((48, 32)).repeat(2, 0).repeat(2, 1)
        q.append(K.pinta(np.where(r < max(0, (k - 8) / 5), 0, calor(t)), P, rim=.55))
    return K.fim(q)


def graca(K, P):
    q = []
    for k in range(14):
        u = k / 13
        abre = K.V.suave(0, .3, u) * (1 - .55 * K.V.suave(.5, .9, u))
        t = K.tela(64, 64)
        for s in (-1, 1):
            for i in range(6):
                a = -1.25 + i * .34 * abre
                a = a if s > 0 else math.pi - a
                pluma(t, K, 32 + s * 5, 40 - 10 * u, 26 - i * 2.4, a, .84 - i * .07)
        for i in range(5):
            t.estrela(10 + i * 11, 58 - ((u * 1.6 + i * .23) % 1) * 50, 3.5, .95)
        q.append(K.pinta(t, P, some=max(0, u - .65) * 2.6, seed=k))
    return K.fim(q)


def canto(K, E, P):
    E["mg_canto_anjo"] = dict(quadros=K.fim([anjo(K, P, k, 24) for k in range(24)]), tam=(128, 96), dura=62,
                              bones=[K.V.RAIZ, K.placa("a", 72, 54, (0, 0), (128, 96), (0, 0, 0))],
                              anim={"raiz": {"position": [0, "math.min(1.0, query.life_time) * 8.0 - 8.0", 0]}})
    ossos = [K.V.RAIZ, K.osso("desce"), K.osso("chao")]
    ossos += [K.placa(f"a{i}", 14, 42, (0, 0), (32, 96), (0, 0, 0), i * 90, "desce") for i in range(2)]
    ossos += [K.placa(f"b{i}", 24, 36, (32, 0), (32, 48), (0, -2, 0), i * 90 + 45, "chao") for i in range(2)]
    E["mg_canto_pena"] = dict(quadros=queda(K, P), tam=(64, 96), dura=18, bones=ossos,
                              anim={"desce": {"position": [0, "math.lerp(70.0, 0.0, math.pow(math.min(1.0, query.life_time / 0.34), 2.0))", 0]}, "chao": {"scale": "query.life_time > 0.32 ? 1.0 : 0.0"}})
    # atrás de quem recebe: as asas abraçam sem tapar a vista
    E["mg_canto_graca"] = dict(quadros=graca(K, P), tam=(64, 64), dura=28, bones=[K.V.RAIZ, K.placa("a", 34, 34, (0, 0), (64, 64), (0, 6, 6))], anim={"raiz": {"scale": 1.0}})


def efeitos(V):
    K = _c.carrega(V)
    P = paletas(V.h)
    E = {}
    barreira(K, E, P["ARCANA"])
    juramento(K, E, P["JURA"])
    aurora(K, E, P["AURORA"], P["ROSA"])
    sudario(K, E, P["VEU"])
    hino(K, E, P["JURA"])
    sentenca(K, E, P["CEU"])
    lamento(K, E, P["PRANTO"])
    canto(K, E, P["CEU"])
    return E
