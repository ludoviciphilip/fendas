"""Bênçãos (força, amparo, vigília) e maldições (peso, silêncio, elo)."""
import importlib.util, math
from pathlib import Path
import numpy as np
from PIL import Image

_s = importlib.util.spec_from_file_location("mg_comum", Path(__file__).with_name("mg_comum.py"))
_c = importlib.util.module_from_spec(_s); _s.loader.exec_module(_c)
TAU = math.tau


def forca(K, N=16):
    """espadão da alvorada: brota do chão, as labaredas sobem pelo fio e um sol estoura na ponta antes de partir"""
    q = []
    for k in range(N - 1):
        u = k / (N - 2)
        sobe = K.V.suave(0, .3, u + .08)
        vai = K.V.suave(.66, 1, u)
        t = K.tela(40, 80)
        d = (1 - sobe) * 56 - vai * 14                   # quanto a espada ainda está enterrada
        # labaredas dos dois lados do fio
        for i in range(8):
            s = -1 if i % 2 else 1
            v = (u * 2.4 + i * .137) % 1
            y = 62 + d - v * 50
            x = 20 + s * (6 + 3 * math.sin(v * 5 + i))
            t.poli([(x, y - 13 * (1 - v)), (x + s * 5, y - 3), (x + s * 2, y + 3), (x - s * 2, y + 1), (x + s * 1, y - 4)], .34 + .2 * (1 - v))
        t.poli([(20, 2 + d), (26, 13 + d), (24, 52 + d), (16, 52 + d), (14, 13 + d)], .72)
        t.linha([(20, 6 + d), (20, 52 + d)], 1.0, 3)
        t.poli([(5, 50 + d), (13, 53 + d), (27, 53 + d), (35, 50 + d), (33, 58 + d), (25, 57 + d), (15, 57 + d), (7, 58 + d)], .56)
        t.linha([(5, 51 + d), (13, 54 + d), (27, 54 + d), (35, 51 + d)], .9)
        t.linha([(20, 57 + d), (20, 68 + d)], .4, 5)
        for i in range(3):
            t.linha([(18, 60 + d + i * 3), (22, 59 + d + i * 3)], .66)
        t.disco(20, 71 + d, 3.5, .8)
        t.estrela(20, 54 + d, 5, .95)
        if .34 < u:
            t.estrela(20, max(12, 6 + d), 17 * math.sin(min(1, (u - .34) / .6) * math.pi), .9)
        q.append(K.pinta(t, K.ALVORADA, some=vai * .8, seed=k))
    return K.fim(q)


def escudo(K, N=18):
    """broquel pontudo: surge de estilhaços, um brilho passa, e se desfaz de baixo para cima"""
    y, x = np.mgrid[0:56, 0:40] + .5
    q = []
    for k in range(N - 1):
        u = k / (N - 2)
        ab = K.V.suave(0, .22, u + .05)
        t = K.tela(40, 56)
        P = [(20, 3), (37, 10), (35, 32), (20, 53), (5, 32), (3, 10)]
        P = [(20 + (a - 20) * ab, 26 + (b - 26) * ab) for a, b in P]
        t.poli(P, .34)
        dentro = [(20 + (a - 20) * .74, 26 + (b - 26) * .74) for a, b in P]
        t.poli(dentro, .5)
        t.linha(P + [P[0]], .9, 3)
        t.linha(dentro + [dentro[0]], .62)
        t.estrela(20, 25, 14 * ab, .78)
        t.linha([(20, 8), (20, 46)], .7)
        c = np.asarray(t.im).astype(float) / 255
        luz = np.abs((x + y * .7) - (u * 120 - 25))
        c = np.where((c > 0) & (luz < 4), np.maximum(c, .92), c)
        some = K.V.suave(.7, 1, u)
        c = np.where(y > 56 * (1 - some * 1.05), 0, c)
        q.append(K.pinta(c, K.AMPARO, some=(1 - ab) * .6, seed=k))
    return K.fim(q)


def _pena(K, t, x, y, ang, comp, larg, v):
    p = K.giro_pts(x, y, [(0, 0), (comp * .25, -larg), (comp * .75, -larg * .8), (comp, 0), (comp * .7, larg * .7), (comp * .2, larg * .7)], ang)
    t.poli(p, v)
    t.linha([p[1], p[2], p[3]], min(1, v + .26))
    t.linha(K.giro_pts(x, y, [(0, 0), (comp * .85, 0)], ang), min(1, v + .34))


def asa(K, N=28):
    """asa direita (raiz à esquerda): fechada, abre num golpe, bate uma vez e se solta em penas"""
    S = K.V.suave
    rng = np.random.default_rng(31)
    desv = [(rng.uniform(-6, 26), rng.uniform(8, 44), rng.uniform(-1.6, 1.6)) for _ in range(30)]
    q = []
    for k in range(N - 1):
        u = k / (N - 2)
        abre = S(0, .2, u + .04)
        bate = math.sin(min(1, max(0, (u - .28) / .34)) * math.pi)
        cai = S(.66, 1, u)
        t = K.tela(96, 96)
        ox, oy = 4, 54
        sobe = .25 + .75 * abre - .45 * bate
        ombro = (ox + 22 * abre + 6, oy - 26 * sobe)
        punho = (ox + 42 * abre + 10, oy - 46 * sobe)
        ponta = (ox + 66 * abre + 6, oy - 40 * sobe + 2 + 8 * bate)
        n = 0
        # três fileiras: as longas primeiro, as curtas claras por cima
        for fileira, (qtd, escala, v) in enumerate(((11, 1.0, .46), (10, .66, .6), (8, .38, .76))):
            for i in range(qtd):
                s = (i + .5) / qtd
                if s < .45:
                    a, b, f = (ox, oy - 4), ombro, s / .45
                elif s < .7:
                    a, b, f = ombro, punho, (s - .45) / .25
                else:
                    a, b, f = punho, ponta, (s - .7) / .3
                x, y = a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f
                dx, dy, giro = desv[n % 30]
                n += 1
                ang = (1.55 - s * 1.35) * abre + (1 - abre) * 1.5 - .2 * bate * s
                comp = (20 + 30 * math.sin(s * 2.3 + .35)) * escala * (.55 + .45 * abre)
                if cai:
                    x += dx * cai
                    y += dy * cai * cai
                    ang += giro * cai
                    comp *= 1 - .45 * cai
                _pena(K, t, x, y, ang, comp, max(2, 4.6 * (.6 + escala * .4) * (1 - .4 * cai)), v)
        if not cai:
            t.linha([(ox, oy - 3), ombro, punho, ponta], .92, 4)
            t.linha([(ox, oy - 3), ombro, punho, ponta], 1.0, 2)
            t.estrela(ombro[0], ombro[1], 7 + 5 * (1 - abre), .9)
        q.append(K.pinta(t, K.V.OURO if u < .09 else K.AMPARO, some=cai * cai * .55, seed=k))
    return K.fim(q)


def halo(K, N=16):
    """coroa de raios atrás da cabeça, que se acende em sequência"""
    q = []
    for k in range(N - 1):
        u = k / (N - 2)
        ab = K.V.suave(0, .25, u + .05) * (1 - K.V.suave(.8, 1, u))
        t = K.tela(64, 64)
        for i in range(12):
            a = -math.pi / 2 + i * TAU / 12
            longo = (30 if i % 3 == 0 else 23 if i % 2 == 0 else 18) * ab
            if i == 0 or (i + k) % 5 == 0:
                longo = min(31, longo * 1.15)
            t.poli([(32 + math.cos(a - .09) * 15 * ab, 32 + math.sin(a - .09) * 15 * ab), (32 + math.cos(a) * longo, 32 + math.sin(a) * longo), (32 + math.cos(a + .09) * 15 * ab, 32 + math.sin(a + .09) * 15 * ab)], .72)
        aro = [(32 + math.cos(a) * 13 * ab, 32 + math.sin(a) * 13 * ab) for a in np.linspace(0, TAU, 32)]
        t.linha(aro, .9, 3)
        t.linha(aro, 1.0, 1)
        q.append(K.pinta(t, K.V.OURO, some=K.V.suave(.75, 1, u) * .7, seed=k))
    return K.fim(q)


def penas(K, N=20):
    rng = np.random.default_rng(41)
    P = [(rng.uniform(8, 42), rng.uniform(-26, 40), rng.uniform(13, 20), rng.uniform(0, TAU)) for _ in range(7)]
    q = []
    for k in range(N - 1):
        u = k / (N - 2)
        t = K.tela(64, 80)
        for i, (x, y, comp, f) in enumerate(P):
            px, py = x + math.sin(u * 7 + f) * 6, y + u * 46
            if 2 < py < 76:
                _pena(K, t, px, py, .6 + math.sin(u * 7 + f + 1.6) * .8, comp, 4.6, .56)
                if (i + k) % 4 == 0:
                    t.estrela(px, py - 6, 4, .85)
        q.append(K.pinta(t, K.AMPARO, some=K.V.suave(.7, 1, u) * .8, seed=k))
    return K.fim(q)


# ---------------- maldições ----------------
def _elo(t, x, y, rx, ry, deitado, v=.56):
    if deitado:                                           # elo visto de lado: uma barra
        t.linha([(x, y - ry), (x, y + ry)], v - .2, max(3, round(rx)))
        t.linha([(x, y - ry + 1), (x, y + ry - 1)], v + .25, 1)
        return
    pts = [(x + math.cos(a) * rx, y + math.sin(a) * ry) for a in np.linspace(0, TAU, 14)]
    t.linha(pts, v - .2, 3)
    t.linha(pts[5:12], v + .3, 1)


def praga(K, tipo):
    """o que voa até o alvo: peso = bigorninha arrastando corrente; silêncio = agulha e linha; elo = gancho de corrente"""
    q = []
    for k in range(4):
        t = K.tela(32, 80)
        f = k / 4
        if tipo == "peso":
            t.poli([(6, 6), (26, 6), (22, 12), (19, 14), (19, 20), (25, 26), (7, 26), (13, 20), (13, 14), (10, 12)], .42)
            t.linha([(6, 6), (26, 6)], .92, 2)
            t.linha([(8, 25), (24, 25)], .7)
            for i in range(6):
                _elo(t, 16 + math.sin(i * 1.3 + f * TAU) * 3, 32 + i * 8, 4, 5, (i + k) % 2, .6)
            pal = K.V.SOMBRA
        elif tipo == "silencio":
            t.poli([(16, 0), (19, 14), (17, 30), (15, 30), (13, 14)], .78)
            t.linha([(16, 2), (16, 28)], 1.0)
            t.linha([(16, 24), (16, 27)], .2, 2)
            pts = [(16 + math.sin(i * .55 - f * TAU) * min(10, i * .9), 28 + i * 2.6) for i in range(20)]
            t.linha(pts, .5, 2)
            for i in range(3, 18, 4):
                x, y = pts[i]
                t.linha([(x - 4, y - 3), (x + 4, y + 3)], .92)
                t.linha([(x + 4, y - 3), (x - 4, y + 3)], .92)
            pal = K.MUDEZ
        else:
            t.linha([(16, 24), (7, 14), (10, 3), (22, 3), (26, 13), (21, 17)], .66, 4)
            t.linha([(16, 24), (7, 14), (10, 3), (22, 3), (26, 13), (21, 17)], 1.0, 1)
            t.estrela(16, 12, 6 + (k % 2) * 2, .8)
            for i in range(6):
                _elo(t, 16 + math.sin(i + f * TAU) * 2, 29 + i * 8.4, 4.5, 5.5, (i + k) % 2, .66)
            pal = K.ELO
        q.append(K.pinta(t, pal))
    return q


def bigorna(K, N=18):
    """a bigorna de sombra despenca, para sobre a cabeça e as correntes descem até o chão"""
    S = K.V.suave
    q = []
    for k in range(N - 1):
        u = k / (N - 2)
        cai = S(0, .2, u + .04) ** 2
        y = -30 + 34 * cai + (3 if .2 < u < .28 else 0)
        some = S(.72, 1, u)
        t = K.tela(64, 96)
        t.poli([(10, y + 2), (56, y + 2), (54, y + 8), (44, y + 10), (41, y + 15), (41, y + 19), (52, y + 27), (12, y + 27), (23, y + 19), (23, y + 15), (18, y + 11), (6, y + 6)], .36)
        t.linha([(10, y + 2), (56, y + 2)], .9, 3)
        t.linha([(6, y + 6), (10, y + 2)], .9, 2)
        t.linha([(14, y + 25), (50, y + 25)], .62, 2)
        for x0, x1 in ((20, 8), (44, 56)):
            alto = max(0, y + 27)
            n = int(S(.18, .46, u) * 9)
            for i in range(n):
                v = i / 8
                _elo(t, x0 + (x1 - x0) * v + math.sin(v * math.pi) * (4 if x1 > 32 else -4), alto + 3 + i * 7.6, 4, 5, i % 2, .62)
        if .18 < u < .5:
            r = (u - .18) * 100
            for s in (-1, 1):
                t.linha([(32 + s * (20 + r * .4), y + 30), (32 + s * (26 + r * .6), y + 34)], .9, 2)
                t.linha([(32 + s * (22 + r * .4), y + 14), (32 + s * (29 + r * .6), y + 13)], .9, 2)
        q.append(K.pinta(t, K.V.SOMBRA, rim=.66, some=some, seed=k))
    return K.fim(q)


def grilhao(K, N=8):
    """corrente em volta dos tornozelos (cinta de um cilindro)"""
    q = []
    for k in range(N):
        t = K.tela(128, 24)
        for i in range(16):
            x = i * 8 + 4
            y = 9 + math.sin(i / 16 * TAU * 2 + k / N * TAU) * 3
            if i % 2:
                t.linha([(x - 6, y), (x + 6, y)], .4, 3)
                t.linha([(x - 4, y - 1), (x + 4, y - 1)], .82)
            else:
                pts = [(x + math.cos(a) * 5, y + math.sin(a) * 6) for a in np.linspace(0, TAU, 12)]
                t.linha(pts, .44, 3)
                t.linha(pts[6:11], .86)
        q.append(K.pinta(t, K.V.SOMBRA))
    return q


def selo(K, N=18):
    """uma boca de sombra é costurada ponto por ponto; o último aperta a linha e o selo brilha"""
    S = K.V.suave
    q = []
    for k in range(N - 1):
        u = k / (N - 2)
        t = K.tela(64, 48)
        ab = 1 - S(.05, .55, u)
        alto = 3 + 9 * ab
        boca = [(5, 24), (18, 24 - alto), (32, 24 - alto * .6), (46, 24 - alto), (59, 24), (46, 24 + alto), (32, 24 + alto * 1.15), (18, 24 + alto)]
        t.poli(boca, .2)
        t.linha(boca + [boca[0]], .66, 2)
        pontos = min(5, int(S(.05, .55, u) * 6))
        for i in range(pontos):
            x = 14 + i * 9
            h = alto + 6
            t.linha([(x - 3, 24 - h), (x + 3, 24 + h)], 1.0, 2)
            t.linha([(x + 3, 24 - h), (x - 3, 24 + h)], 1.0, 2)
        if .05 < u < .58:
            x = 14 + min(4, pontos) * 9
            t.poli([(x + 3, 2), (x + 6, 3), (x - 1, 22)], .9)
            t.linha([(x + 4, 3), (x + 14, 1), (x + 18, 8)], .5)
        if .56 < u < .84:
            t.estrela(32, 24, 22 * math.sin((u - .56) / .28 * math.pi), .9)
        q.append(K.pinta(t, K.MUDEZ, some=S(.8, 1, u) * .85, seed=k))
    return K.fim(q)


def corrente(K, N=6):
    """um bloco de corrente rubra (emenda em cima e embaixo); um clarão corre por ela"""
    q = []
    for k in range(N):
        t = K.tela(16, 32)
        for i in range(-1, 4):
            y = i * 10.67 + 2
            _elo(t, 8, y + 4, 5, 6.5, i % 2, .62)
        y = (k / N) * 32
        for yy in (y - 32, y, y + 32):
            t.estrela(8, yy, 7, .92)
        q.append(K.pinta(t, K.ELO))
    return q


def estala(K, N=10):
    q = []
    for k in range(N - 1):
        u = k / (N - 2)
        t = K.tela(48, 48)
        t.estrela(24, 24, 20 * (1 - u), .85)
        for i in range(6):
            a = i * TAU / 6 + .4
            d = 6 + 16 * u
            x, y = 24 + math.cos(a) * d, 24 + math.sin(a) * d + 8 * u * u
            pts = [(x + math.cos(b) * 4, y + math.sin(b) * 5) for b in np.linspace(a, a + 4.2, 9)]
            t.linha(pts, .6, 2)
        q.append(K.pinta(t, K.ELO, some=max(0, u - .5) * 1.7, seed=k))
    return K.fim(q)


def efeitos(V):
    K = _c.carrega(V)
    R = V.RAIZ
    E = {}
    # ---- bênçãos ----
    espadas = []
    for i in range(3):
        espadas += [K.osso(f"b{i}", "raiz", (0, 0, 0), (0, i * 120 + 60, 0)), K.placa(f"e{i}", 14, 28, (0, 0), (40, 80), (0, 0, -13), 0, f"b{i}")]
    E["mg_forca"] = dict(quadros=forca(K), tam=(40, 80), dura=30, bones=[R] + espadas, anim={"raiz": V.giro(150)})
    broqueis, anim = [], {"raiz": V.giro(110)}
    for i in range(3):
        broqueis += [K.osso(f"b{i}", "raiz", (0, 0, 0), (0, i * 120, 0)), K.placa(f"e{i}", 10, 14, (0, 0), (40, 56), (0, 8, -11), 0, f"b{i}")]
        anim[f"e{i}"] = {"position": [0, 0, "math.lerp(-12.0, 1.5, math.min(1.0, query.life_time / 0.45))"]}
    E["mg_amparo"] = dict(quadros=escudo(K), tam=(40, 56), dura=34, bones=[R] + broqueis, anim=anim)

    # vigília: as asas nascem nas costas de quem foi salvo (+z é atrás)
    asas = [R]
    anim = {}
    for nome, lado in (("d", 1), ("e", -1)):
        asas += [K.osso(f"o{nome}", "raiz", (lado * 2, 20, 6), (0, -lado * 16, 0)),
                 K.placa(f"a{nome}", 46, 46, (0, 0), (96, 96), (lado * 25, -2, 6), 0, f"o{nome}", espelha=lado < 0)]
        anim[f"o{nome}"] = {"rotation": [0, f"{lado} * math.sin(math.clamp(query.life_time - 0.8, 0.0, 0.9) * 200.0) * 34.0", 0]}
    E["mg_asas"] = dict(quadros=asa(K), tam=(96, 96), dura=60, bones=asas, anim={"raiz": {"scale": 1.0}, **anim})
    E["mg_halo"] = dict(quadros=halo(K), tam=(64, 64), dura=48, bones=[R, K.placa("a", 22, 22, (0, 0), (64, 64), (0, -11, 0))], anim={"raiz": {"scale": 1.0}})
    E["mg_penas"] = dict(quadros=penas(K), tam=(64, 80), dura=56, bones=[R] + [K.placa(f"p{i}", 36, 45, (0, 0), (64, 80), (x, 6, z), g) for i, (x, z, g) in enumerate(((17, 0, 90), (-17, 0, 90), (0, 16, 0)))], anim={"raiz": {"scale": 1.0}})

    # ---- maldições ----
    for tipo in ("peso", "silencio", "elo"):
        E[f"mg_praga_{tipo}"] = K.voa(praga(K, tipo), 14, 35, 32, 80, 24, ponta=.15)
    E["mg_bigorna"] = dict(quadros=bigorna(K), tam=(64, 96), dura=30, bones=[R] + [K.placa(f"p{i}", 32, 48, (0, 0), (64, 96), (0, 0, 0), i * 90) for i in range(2)], anim={"raiz": {"scale": 1.0}})
    E["mg_grilhao"] = dict(quadros=grilhao(K), laco=8, tam=(128, 24), dura=22, bones=[R, V.aro("a", 7, 5, 2, 128, 24, 8, "raiz")], anim={"a": V.giro(90)})
    E["mg_selo"] = dict(quadros=selo(K), tam=(64, 48), dura=30, bones=[R, K.placa("a", 18, 13.5, (0, 0), (64, 48), (0, -6.75, 0))], anim={"raiz": {"scale": 1.0}})
    fechado = selo(K)[10]
    E["mg_selo_marca"] = dict(quadros=[fechado], laco=1, tam=(64, 48), dura=22, bones=[R, K.placa("a", 12, 9, (0, 0), (64, 48), (0, -4.5, 0))],
                              anim={"raiz": {"position": [0, "math.sin(query.life_time * 260.0) * 0.8", 0]}})
    E["mg_corrente"] = K.liame(corrente(K), 6, 16, 32, 202, n=10)
    E["mg_estala"] = dict(quadros=estala(K), tam=(48, 48), dura=10, bones=[R] + K.cruz(20, 20, 48, 48, -10), anim={"raiz": {"scale": 1.0}})
    return E
