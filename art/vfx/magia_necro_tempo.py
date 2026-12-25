"""Necromancia (erguer ossos, osso guardião, último suspiro) e tempo (lento, retroceder, apressar)."""
import importlib.util, math
from pathlib import Path
import numpy as np
from PIL import Image

_s = importlib.util.spec_from_file_location("mg_comum", Path(__file__).with_name("mg_comum.py"))
_c = importlib.util.module_from_spec(_s); _s.loader.exec_module(_c)
TAU = math.tau


def _femur(t, a, b, g=3, v=.62):
    t.linha([a, b], v - .14, g + 2)
    t.linha([a, b], v + .14, g)
    dx, dy = b[0] - a[0], b[1] - a[1]
    l = math.hypot(dx, dy) or 1
    nx, ny = -dy / l * g * .7, dx / l * g * .7
    for x, y in (a, b):
        for s in (-1, 1):
            t.disco(x + nx * s, y + ny * s, g * .62, v + .18)
    t.linha([a, b], 1.0, 1)


def _caveira(t, x, y, r, v=.74):
    t.disco(x, y, r, v)
    t.poli([(x - r * .62, y + r * .4), (x + r * .62, y + r * .4), (x + r * .45, y + r * 1.45), (x - r * .45, y + r * 1.45)], v - .12)
    for s in (-1, 1):
        t.disco(x + s * r * .42, y + r * .05, r * .3, .1)
    t.poli([(x, y + r * .35), (x - r * .15, y + r * .7), (x + r * .15, y + r * .7)], .1)
    for i in (-1, 0, 1):
        t.linha([(x + i * r * .28, y + r * .95), (x + i * r * .28, y + r * 1.4)], .2)
    t.linha([(x - r * .55, y - r * .55), (x - r * .1, y - r * .85)], 1.0)


def cova(K, N=18):
    """a terra racha e levanta placas, a luz verde jorra e uma mão de ossos se agarra à borda para sair"""
    S = K.V.suave
    rng = np.random.default_rng(51)
    torroes = [(rng.uniform(10, 54), rng.uniform(.35, 1), rng.uniform(3, 6), rng.uniform(0, TAU)) for _ in range(10)]
    q = []
    for k in range(N - 1):
        u = k / (N - 2)
        luz = S(0, .25, u + .06) * (1 - S(.68, 1, u))
        g = K.tela(64, 80)
        for i, x in enumerate((14, 22, 31, 40, 49)):
            alto = (30 + 26 * ((i * 3) % 5) / 5) * luz * (.85 + .15 * math.sin(k * 1.7 + i))
            tor = math.sin(k * .9 + i * 2) * 5
            g.poli([(x - 5, 74), (x - 2 + tor * .5, 74 - alto * .6), (x + tor, 74 - alto), (x + 3 + tor * .4, 74 - alto * .5), (x + 5, 74)], .46)
            g.linha([(x, 73), (x + tor * .5, 74 - alto * .65)], .8, 2)
            y = 70 - ((u * 2.2 + i * .23) % 1) * 62 * luz
            g.estrela(x + tor, y, 3.5 * luz, .95)
        verde = K.pinta(g, K.SEIVA)
        o = K.tela(64, 80)
        mao = S(.14, .48, u) * (1 - S(.86, 1, u))
        if mao > .05:
            py = 74 - 30 * mao
            _femur(o, (32, 76), (31, py + 6), 4)
            agarra = S(.5, .7, u)
            for i, (ax, ay) in enumerate(((-15, -12), (-7, -19), (3, -21), (12, -16))):
                junta = (31 + ax * .75, py + ay * .75 * mao)
                ponta = (31 + ax * 1.15, py + ay * 1.25 * mao + agarra * 9)
                _femur(o, (31 + ax * .15, py + 3), junta, 2, .6)
                _femur(o, junta, ponta, 2, .66)
            _femur(o, (29, py + 6), (17, py + 2 + agarra * 6), 2, .6)
        osso = K.pinta(o, K.OSSO, some=S(.84, 1, u) * .8, seed=k)
        c = K.tela(64, 80)
        abre = S(0, .18, u + .05)
        for i, x in enumerate((9, 19, 45, 55)):
            s = -1 if x < 32 else 1
            alto = (10 if i in (1, 2) else 7) * abre * (1 - S(.8, 1, u))
            c.poli([(x - 8, 79), (x + s * 4 - 3, 76 - alto), (x + s * 8, 77 - alto * .6), (x + 7, 79)], .38)
            c.linha([(x + s * 4 - 3, 76 - alto), (x + s * 8, 77 - alto * .6)], .66)
        c.linha([(14, 77), (50, 77)], .14, 4)
        v = max(0, u - .02) * 1.7
        for x, forca, r, a in torroes:
            y = 74 - forca * 54 * v + 44 * v * v
            if v > 0 and y < 76:
                K.caco(c, x + (x - 32) * v * .5, y, r * (1 - u * .35), a + u * 6, .4, brilho=False)
        terra = K.pinta(c, K.V.TERRA)
        q.append(K.junta(verde, osso, terra))
    return K.fim(q)


def costela(K, N=6):
    """atlas 48x32: um fêmur cruzado (0..16) e uma caveira pequena (16..48), com um fio de alma verde"""
    q = []
    for k in range(N):
        t = K.tela(48, 32)
        _femur(t, (5, 26), (11, 7), 3)
        _caveira(t, 32, 12, 9)
        a = K.pinta(t, K.OSSO)
        g = K.tela(48, 32)
        for s in (-1, 1):
            g.disco(32 + s * 3.8, 12.5, 2 + (k % 3 == 0), .85)
        for i in range(5):
            y = 26 + i * 1.4
            g.disco(32 + math.sin(i + k) * 3, y, 2.2 - i * .4, .6)
        g.estrela(8 + (k % 2) * 6, 6 + k * 3.5, 4, .85)
        a.alpha_composite(K.pinta(g, K.V.ESPECTRO, borda=False))
        q.append(a)
    return q


def osso_quebra(K, N=10):
    q = []
    for k in range(N - 1):
        u = k / (N - 2)
        t = K.tela(48, 48)
        for i in range(6):
            a = i * TAU / 6 + .3
            d = 4 + 17 * (1 - (1 - u) ** 2)
            x, y = 24 + math.cos(a) * d, 24 + math.sin(a) * d + 14 * u * u
            g = a + u * 7
            _femur(t, (x - math.cos(g) * 4, y - math.sin(g) * 4), (x + math.cos(g) * 4, y + math.sin(g) * 4), 2)
        t.estrela(24, 24, 18 * (1 - u * 1.6), .9)
        q.append(K.pinta(t, K.OSSO, some=max(0, u - .55) * 1.8, seed=k))
    return K.fim(q)


def alma(K, N=6):
    """alma que foge: rosto oco de boca aberta, e o resto do corpo em fiapos (alto = frente)"""
    q = []
    for k in range(N):
        f = k / N
        t = K.tela(32, 80)
        for j, x0 in enumerate((8, 13, 19, 24)):
            pts = [(x0 + (16 - x0) * (i / 14) * .5 + math.sin(i * .6 - f * TAU + j * 1.7) * (1 + i * .22), 18 + i * (3.6 if j in (1, 2) else 2.7)) for i in range(15)]
            K.linha(t, pts, 6)
        t.disco(16, 13, 11, .72)
        t.disco(16, 11, 7, .86)
        for s in (-1, 1):
            t.poli([(16 + s * 2, 11), (16 + s * 7, 9), (16 + s * 6, 15), (16 + s * 3, 15)], .12)
        t.oval(16, 20, 3, 4 + (k % 2), .12)
        t.linha([(10, 6), (15, 3)], 1.0)
        q.append(K.pinta(t, K.V.ESPECTRO))
    return q


def colhida(K, N=10):
    """a alma entra: fios que se enrolam para dentro e um coração de luz"""
    q = []
    for k in range(N - 1):
        u = k / (N - 2)
        t = K.tela(48, 48)
        for i in range(3):
            pts = [(24 + math.cos(i * TAU / 3 + j * .28 + u * 4) * (22 * (1 - u) + j * .9 * (1 - u)), 24 + math.sin(i * TAU / 3 + j * .28 + u * 4) * (22 * (1 - u) + j * .9 * (1 - u))) for j in range(10)]
            K.linha(t, pts, 4)
        t.estrela(24, 24, 18 * math.sin(u * math.pi), .9)
        q.append(K.pinta(t, K.V.ESPECTRO, some=max(0, u - .7) * 2, seed=k))
    return K.fim(q)


def vigia_almas(K, N=14, W=128, H=40):
    """cinta de pequenas almas que sobem em volta de quem abre o Último Suspiro"""
    q = []
    for k in range(N - 1):
        u = k / (N - 2)
        t = K.tela(W, H)
        sobe = K.V.suave(0, .45, u + .08)
        for i in range(4):
            x = i * 32 + 16
            y = H - 8 - (H - 18) * sobe * (.6 + .4 * ((i * 3) % 4) / 4)
            pts = [(x + math.sin(j * .7 + k * .8 + i) * (2 + j * .5), y + j * 3.4) for j in range(int(3 + 7 * sobe))]
            K.linha(t, pts, 11)
            cx = x + math.sin(k * .8 + i) * 2
            t.disco(cx, y, 8, .76)
            t.disco(cx, y - 1, 5, .9)
            for s in (-1, 1):
                t.disco(cx + s * 3, y - 1, 1.8, .1)
            t.disco(cx, y + 4, 1.6, .1)
        q.append(K.pinta(t, K.V.ESPECTRO, some=K.V.suave(.65, 1, u) * .9, seed=k))
    return K.fim(q)


# ---------------- tempo ----------------
def _engrenagem(t, x, y, r, ang, dentes=8, v=.66):
    pts = []
    for i in range(dentes):
        a = ang + i * TAU / dentes
        for da, rr in ((0, r), (.3, r), (.45, r * .76), (.85, r * .76)):
            pts.append((x + math.cos(a + da * TAU / dentes) * rr, y + math.sin(a + da * TAU / dentes) * rr))
    t.poli(pts, v)
    t.linha(pts + [pts[0]], .9)
    t.disco(x, y, r * .5, .1)
    for i in range(3):
        a = ang + i * TAU / 3
        t.linha([(x, y), (x + math.cos(a) * r * .55, y + math.sin(a) * r * .55)], v + .2, 2)
    t.disco(x, y, r * .16, 1.0)


def _ponteiro(t, x, y, comp, ang, larg=3, v=.82):
    ux, uy = math.sin(ang), -math.cos(ang)
    px, py = -uy, ux
    ponta = (x + ux * comp, y + uy * comp)
    om = (x + ux * comp * .7, y + uy * comp * .7)
    t.poli([(x - ux * comp * .18, y - uy * comp * .18), (om[0] - px * larg, om[1] - py * larg), ponta, (om[0] + px * larg, om[1] + py * larg)], v)
    t.linha([(x, y), ponta], 1.0)


def relogio(K, N=12):
    """atlas 160x128: aro de relógio (0..128, o meio vazio), engrenagem (128,0) e dois ponteiros (128,32 16x64)"""
    q = []
    for k in range(N):
        f = k / N
        t = K.tela(160, 128)
        c = 63.5
        for raio, v, g in ((61, .62, 1), (52, .4, 1)):
            t.linha([(c + math.cos(a) * raio, c + math.sin(a) * raio) for a in np.linspace(0, TAU, 90)], v, g)
        for i in range(48):
            a = i * TAU / 48
            if i % 4 == 0:
                t.linha([(c + math.cos(a) * 51, c + math.sin(a) * 51), (c + math.cos(a) * 62, c + math.sin(a) * 62)], .88, 3)
                t.disco(c + math.cos(a) * 46, c + math.sin(a) * 46, 1.6, .66)
            elif i % 2 == 0:
                t.linha([(c + math.cos(a) * 56, c + math.sin(a) * 56), (c + math.cos(a) * 61, c + math.sin(a) * 61)], .6)
        for h_ in range(2):
            a = f * TAU / 4 + h_ * math.pi                       # um quarto de volta por ciclo: emenda nas 4 marcas
            t.estrela(c + math.cos(a) * 57, c + math.sin(a) * 57, 6, .95)
        _engrenagem(t, 143.5, 15.5, 15, f * TAU / 8)
        _ponteiro(t, 136, 82, 46, 0, 5)
        _ponteiro(t, 152, 82, 34, 0, 6, .7)
        q.append(K.pinta(t, K.BRONZE))
    return q


def relogio_fim(K, N=12):
    q = []
    for k in range(N - 1):
        u = k / (N - 2)
        t = K.tela(96, 96)
        abre = 1 - (1 - u) ** 2
        for i in range(6):
            a = i * TAU / 6 + .2
            d = 8 + 34 * abre
            _engrenagem(t, 48 + math.cos(a) * d, 48 + math.sin(a) * d + 10 * u * u, 9 * (1 - .5 * u), u * 5 * (1 if i % 2 else -1))
            _ponteiro(t, 48 + math.cos(a + .5) * d * .6, 48 + math.sin(a + .5) * d * .6, 16 * (1 - u * .6), a + u * 6, 3)
        t.estrela(48, 48, 34 * (1 - u * 1.7), .95)
        q.append(K.pinta(t, K.BRONZE, some=max(0, u - .5) * 1.8, seed=k))
    return K.fim(q)


def eco(K, N=14):
    """o corpo que ficou: as fatias deslizam de volta para o lugar (ao contrário) e se apagam de cima para baixo"""
    q = []
    rng = np.random.default_rng(61)
    desvio = rng.uniform(-9, 9, 16)
    base = K.tela(32, 64)
    K.vulto(base, .42)
    a = np.asarray(base.im).astype(float) / 255
    y = np.mgrid[0:64, 0:32][0]
    for k in range(N - 1):
        u = k / (N - 2)
        junta = K.V.suave(0, .42, u)
        some = K.V.suave(.55, 1, u)
        c = np.zeros_like(a)
        for i in range(16):
            d = int(round(desvio[i] * (1 - junta) * (1.3 if i % 2 else -1)))
            c[i * 4:i * 4 + 4] = np.roll(a[i * 4:i * 4 + 4], d, 1)
        c = np.where((c > 0) & ((y + k * 3) % 8 < 2), .72, c)
        c = np.where(y < some * 66, 0, c)
        c = np.where((c > 0) & (np.abs(y - some * 66 - 2) < 2), 1.0, c)
        q.append(K.pinta(c, K.ECO, rim=.86, some=some * .25, seed=k))
    return K.fim(q)


def rebobina(K, N=16):
    """relógio pequeno acima da cabeça: os ponteiros giram para trás e param"""
    q = []
    for k in range(N - 1):
        u = k / (N - 2)
        ab = K.V.suave(0, .2, u + .06)
        giro = -TAU * 2.6 * (1 - (1 - u) ** 2)
        t = K.tela(64, 64)
        t.linha([(32 + math.cos(a) * 27 * ab, 32 + math.sin(a) * 27 * ab) for a in np.linspace(0, TAU, 40)], .7, 2)
        for i in range(12):
            a = i * TAU / 12
            t.linha([(32 + math.cos(a) * 21 * ab, 32 + math.sin(a) * 21 * ab), (32 + math.cos(a) * 26 * ab, 32 + math.sin(a) * 26 * ab)], .9, 2 if i % 3 == 0 else 1)
        _ponteiro(t, 32, 32, 22 * ab, giro, 4)
        _ponteiro(t, 32, 32, 14 * ab, giro / 6 - 1, 4, .66)
        # seta curva no sentido contrário
        arco = [(32 + math.cos(a) * 31 * ab, 32 + math.sin(a) * 31 * ab) for a in np.linspace(-.3 + giro * .4, 1.6 + giro * .4, 12)]
        t.linha(arco, .84, 2)
        x, y = arco[0]
        a = -.3 + giro * .4
        t.poli([(x + math.sin(a) * 6, y - math.cos(a) * 6), (x + math.cos(a) * 4, y + math.sin(a) * 4), (x - math.cos(a) * 4, y - math.sin(a) * 4)], .9)
        q.append(K.pinta(t, K.ECO, some=K.V.suave(.75, 1, u) * .9, seed=k))
    return K.fim(q)


def pressa(K, N=8):
    """atlas 128x64: fitas com divisas que correm (0..32 de altura) e uma asinha de tornozelo (0,32 32x32)"""
    q = []
    for k in range(N):
        f = k / N
        t = K.tela(128, 64)
        for j in range(4):
            x0 = (j * 32 + f * 32) % 128
            for dx in (-128, 0, 128):
                pts = [(x0 + dx - i * 3.4, 26 - j % 2 * 6 - 16 + i * 1.2 + 4) for i in range(12)]
                K.linha(t, pts, 4)
                x, y = pts[0]
                t.linha([(x - 6, y - 5), (x + 1, y), (x - 6, y + 5)], .95, 2)
        for i, (comp, ang) in enumerate(((26, -.75), (24, -.4), (20, -.05), (14, .3))):
            a = ang - .28 * math.sin(f * TAU)
            x, y = 4, 52
            p = K.giro_pts(x, y, [(0, 0), (comp * .5, -3), (comp, 0), (comp * .55, 3)], a)
            t.poli(p, .58 + i * .06)
            t.linha(p[:3], .95)
        t.estrela(5, 52, 5, .95)
        q.append(K.pinta(t, K.BRONZE))
    return q


def efeitos(V):
    K = _c.carrega(V)
    R = V.RAIZ
    E = {}
    E["mg_cova"] = dict(quadros=cova(K), tam=(64, 80), dura=34, bones=[R] + [K.placa(f"p{i}", 30, 37.5, (0, 0), (64, 80), (0, 0, 0), i * 60) for i in range(3)], anim={"raiz": {"scale": 1.0}})
    E["mg_cova_racha"] = {**V.EFEITOS["fenda"], "quadros": V.fenda(seed=621, pal=K.SEIVA)}

    # cinco peças em volta: `fendas:longe` conta quantas ainda existem
    ossos = [R, K.osso("gira")]
    anim = {"raiz": {"scale": K.nasce_morre(300, .35, .35)}, "gira": V.giro(130)}
    for i in range(5):
        ossos.append(K.osso(f"o{i}", "gira", (0, 0, 0), (0, i * 72, 0)))
        if i % 2 == 0:
            ossos.append(K.placa(f"p{i}", 10, 10, (16, 0), (32, 32), (0, 14, -16), 0, f"o{i}"))
        else:
            ossos.append(K.placa(f"p{i}", 6, 12, (0, 0), (16, 32), (0, 11, -16), 0, f"o{i}", rola=20))
        anim[f"o{i}"] = {"scale": f"(query.property('fendas:longe') > {i + .5}) ? 1.0 : 0.0", "position": [0, f"math.sin(query.life_time * 220.0 + {i * 72}) * 2.0", 0]}
    E["mg_ossos"] = dict(quadros=costela(K), laco=8, tam=(48, 32), dura=300, longo=True, bones=ossos, anim=anim)
    E["mg_osso_quebra"] = dict(quadros=osso_quebra(K), tam=(48, 48), dura=12, bones=[R] + K.cruz(20, 20, 48, 48, -10), anim={"raiz": {"scale": 1.0}})
    E["mg_alma"] = K.voa(alma(K), 13, 32, 32, 80, 24, ponta=.25)
    E["mg_alma_entra"] = dict(quadros=colhida(K), tam=(48, 48), dura=12, bones=[R] + K.cruz(16, 16, 48, 48, -8), anim={"raiz": {"scale": 1.0}})
    E["mg_suspiro"] = dict(quadros=vigia_almas(K), tam=(128, 40), dura=28, bones=[R, V.aro("a", 14, 20, 0, 128, 40, 8, "raiz")], anim={"a": V.giro(120)})

    # ---- tempo ----
    face = lambda uv, tam: {"uv": list(uv), "uv_size": list(tam)}
    ossos = [R, K.osso("esfera", "raiz"), K.osso("horas", "raiz", (0, 62, 0)), K.osso("minutos", "raiz", (0, 62, 0)), K.osso("gira", "raiz")]
    for i, g in enumerate((0, 60, 120)):
        ossos.append({"name": f"a{i}", "parent": "esfera", "pivot": [0, 0, 0], "rotation": [0, g, 0], "cubes": [{"origin": [-72, -72, 0], "size": [144, 144, 0], "uv": {"north": face((0, 0), (128, 128))}}]})
    for osso, u, comp in (("minutos", 128, 36), ("horas", 144, 28)):
        ossos.append({"name": osso + "_p", "parent": osso, "pivot": [0, 62, 0], "cubes": [{"origin": [-comp / 8, 62 - comp * .12, 0], "size": [comp / 4, comp, 0], "uv": {"north": face((u, 32), (16, 64))}}]})
    anim = {"raiz": {"scale": K.nasce_morre(122, .45, .3)}, "esfera": V.giro(14), "gira": V.giro(-24),
            "horas": {"rotation": [0, 0, "query.life_time * 20"]}, "minutos": {"rotation": [0, 0, "query.life_time * 90"]}}
    for i, (ang, y, tam) in enumerate(((20, 14, 14), (110, 34, 10), (200, 8, 11), (290, 26, 16))):
        ossos += [K.osso(f"g{i}", "gira", (0, 0, 0), (0, ang, 0)),
                  {"name": f"r{i}", "parent": f"g{i}", "pivot": [0, y, -60], "cubes": [{"origin": [-tam / 2, y - tam / 2, -60], "size": [tam, tam, 0], "uv": {"north": face((128, 0), (32, 32))}}]}]
        anim[f"r{i}"] = {"rotation": [0, 0, f"query.life_time * {40 if i % 2 else -40}"]}
    E["mg_relogio"] = dict(quadros=relogio(K), laco=8, tam=(160, 128), dura=122, bones=ossos, anim=anim)
    E["mg_relogio_fim"] = dict(quadros=relogio_fim(K), tam=(96, 96), dura=16, bones=[R] + K.cruz(72, 72, 96, 96, -36), anim={"raiz": {"scale": 1.0}})
    E["mg_eco"] = dict(quadros=eco(K), tam=(32, 64), dura=22, bones=[R] + K.cruz(16, 32, 32, 64, 0), anim={"raiz": {"scale": 1.0}})
    E["mg_rebobina"] = dict(quadros=rebobina(K), tam=(64, 64), dura=26, bones=[R, K.placa("a", 18, 18, (0, 0), (64, 64), (0, -9, 0))], anim={"raiz": {"scale": 1.0}})
    asinhas = [K.placa(f"w{n}", 11, 11, (0, 32), (32, 32), (l * 10, 1, 1), -l * 25, "raiz", espelha=l < 0) for n, l in (("d", 1), ("e", -1))]
    cinta = V.aro("a", 9, 8, 4, 128, 32, 8, "raiz")
    E["mg_pressa"] = dict(quadros=pressa(K), laco=14, tam=(128, 64), dura=34, bones=[R, cinta] + asinhas,
                          anim={"raiz": {"scale": K.nasce_morre(34, .15, .3)}, "a": {"rotation": [0, "query.life_time * 620", 0], "position": [0, "math.min(1.0, query.life_time / 1.4) * 20.0", 0]}})
    return E
