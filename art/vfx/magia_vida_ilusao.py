"""Vida (raízes, dom, florescer) e ilusão (miragens, véu, pavor)."""
import importlib.util, math
from pathlib import Path
import numpy as np
from PIL import Image

_s = importlib.util.spec_from_file_location("mg_comum", Path(__file__).with_name("mg_comum.py"))
_c = importlib.util.module_from_spec(_s); _s.loader.exec_module(_c)
TAU = math.tau


def _folha(K, t, x, y, ang, comp, v=.7):
    p = K.giro_pts(x, y, [(0, 0), (comp * .45, -comp * .34), (comp, 0), (comp * .45, comp * .34)], ang)
    t.poli(p, v)
    t.linha([p[0], p[2]], min(1, v + .3))


def raizes(K, cresce, murcha=0.0, fase=0.0, seed=0):
    """três raízes que saem do chão, se cruzam em hélice e se fecham em gancho; folhas e seiva por cima"""
    casca, verde = K.tela(64, 48), K.tela(64, 48)
    for j, (x0, lado, alto) in enumerate(((8, 1, 40), (34, -1, 30), (56, -1, 42), (20, 1, 24))):
        pts = []
        n = 26
        for i in range(n):
            s = i / (n - 1)
            if s > cresce:
                break
            x = x0 + lado * s * 22 + math.sin(s * 8 + j * 2) * 5 * (1 - s * .5) + lado * math.sin(s * math.pi) * 4
            y = 47 - alto * math.sin(min(1, s * 1.18) * math.pi / 2) * (1 - murcha * .6 * s) + max(0, s - .72) * alto * 1.1
            pts.append((x, y))
        if len(pts) < 2:
            continue
        K.linha(casca, pts, 9 if j < 3 else 6, miolo=False)
        casca.linha(pts[:-3] or pts, .86)
        for i in range(5, len(pts) - 1, 6):
            x, y = pts[i]
            casca.poli([(x - 2, y), (x + lado * -5, y - 4), (x + 1, y - 2)], .72)
            if murcha < .5:
                _folha(K, verde, x, y, -math.pi / 2 + (1 if i % 12 < 6 else -1) * .9, 8 * (1 - murcha * 2), .46)
        x, y = pts[int((len(pts) - 1) * ((fase + j * .27) % 1))]
        if not murcha:
            verde.estrela(x, y, 4, .95)
    base = K.pinta(casca, K.CASCA, some=murcha * .8, seed=seed)
    base.alpha_composite(K.pinta(verde, K.SEIVA))
    return base


def raiz_brota(K, N=12):
    return K.fim([raizes(K, K.V.suave(0, 1, (k + 1) / (N - 1)) * 1.02, fase=k * .08, seed=k) for k in range(N - 1)])


def raiz_seca(K, N=10):
    return K.fim([raizes(K, 1.02 - .35 * (k / (N - 2)) ** 2, murcha=.1 + .9 * k / (N - 2), seed=k) for k in range(N - 1)])


def rompe(K, N=14):
    """pontas de raiz que estouram da terra pela área: chicotes grossos com torrões"""
    S = K.V.suave
    rng = np.random.default_rng(71)
    torroes = [(rng.uniform(8, 40), rng.uniform(.4, 1), rng.uniform(2, 4), rng.uniform(0, TAU)) for _ in range(7)]
    q = []
    for k in range(N - 1):
        u = k / (N - 2)
        sobe = S(0, .25, u + .08) * (1 - S(.72, 1, u))
        t = K.tela(48, 64)
        pts = [(24 + math.sin(i * .38 + u * 3) * (3 + i * .5), 63 - i * 2.9 * sobe) for i in range(18)]
        K.linha(t, pts, 13, miolo=False)
        t.linha(pts[:-4], .88, 2)
        for i in (5, 9, 13):
            x, y = pts[i]
            s = 1 if i % 2 else -1
            t.poli([(x, y - 2), (x + s * 10 * sobe, y - 7 * sobe), (x, y + 3)], .6)
        c = K.tela(48, 64)
        v = u * 1.8
        for x, forca, r, a in torroes:
            y = 60 - forca * 40 * v + 36 * v * v
            if 0 < v and y < 62:
                K.caco(c, x + (x - 24) * v * .4, y, r, a + u * 6, .42, brilho=False)
        base = K.pinta(t, K.CASCA, some=S(.8, 1, u) * .8, seed=k)
        base.alpha_composite(K.pinta(c, K.V.TERRA))
        g = K.tela(48, 64)
        if sobe > .5:
            x, y = pts[-1]
            _folha(K, g, x, y, -2.2, 9, .5)
            _folha(K, g, x, y, -.9, 9, .6)
            g.estrela(x, y, 6 * max(0, 1 - u * 1.6), .95)
        base.alpha_composite(K.pinta(g, K.SEIVA))
        q.append(base)
    return K.fim(q)


def fio_vida(K, N=8):
    """um bloco do fio: duas gavinhas verdes trançadas com um pulso de luz e folhinhas"""
    q = []
    for k in range(N):
        t = K.tela(16, 32)
        for fase in (0, math.pi):
            pts = [(8 + math.sin(y / 32 * TAU + fase) * 4, y) for y in range(-2, 36, 2)]
            t.linha(pts, .5, 3)
            t.linha(pts, .8, 1)
        for y in (7, 23):
            s = 1 if y < 16 else -1
            _folha(K, t, 8 + s * 2, y, 0 if s > 0 else math.pi, 6, .56)
        y = (k / N) * 32
        for yy in (y - 32, y, y + 32):
            t.estrela(8, yy, 7, .9)
        q.append(K.pinta(t, K.SEIVA))
    return q


def floracao(K, N=18):
    """uma flor de luz que se abre em três voltas de pétalas, de frente, e solta o pólen"""
    S = K.V.suave
    q = []
    for k in range(N - 1):
        u = k / (N - 2)
        t = K.tela(64, 64)
        for volta, (n, raio, v, atraso) in enumerate(((8, 29, .46, 0), (7, 21, .66, .1), (5, 13, .84, .2))):
            ab = S(atraso, atraso + .32, u)
            for i in range(n):
                a = -math.pi / 2 + i * TAU / n + volta * .35 + u * .5
                c = raio * ab
                if c < 3:
                    continue
                p = K.giro_pts(32, 32, [(1, 0), (c * .5, -c * .28), (c * .85, -c * .2), (c, 0), (c * .85, c * .2), (c * .5, c * .28)], a)
                t.poli(p, v)
                t.linha(p[1:] + [p[0]], min(1, v + .22))
        t.disco(32, 32, 5 * S(.2, .5, u), 1.0)
        cai = S(.6, 1, u)
        for i in range(9):
            a = i * TAU / 9 + u * 2
            d = 8 + 24 * S(.3, 1, u)
            if u > .3:
                t.estrela(32 + math.cos(a) * d, 32 + math.sin(a) * d + 8 * cai, 4 * (1 - cai * .6), .9)
        q.append(K.pinta(t, K.V.FLOR, some=cai * .9, seed=k))
    return K.fim(q)


def broto(K, N=16):
    """o broto sobe, abre duas folhas e uma flor, e tudo vira pólen"""
    S = K.V.suave
    q = []
    for k in range(N - 1):
        u = k / (N - 2)
        sobe = S(0, .35, u + .05)
        some = S(.7, 1, u)
        t = K.tela(32, 48)
        pts = [(16 + math.sin(i * .5) * 3 * (i / 10), 47 - i * 3.2 * sobe) for i in range(11)]
        K.linha(t, pts, 4)
        ab = S(.2, .55, u)
        x, y = pts[4]
        if ab > .1:
            _folha(K, t, x, y, -.35, 13 * ab, .6)
            _folha(K, t, x, y, math.pi + .35, 13 * ab, .5)
        x, y = pts[-1]
        f = K.tela(32, 48)
        r = 8 * S(.35, .6, u)
        if r > 1:
            for i in range(5):
                a = i * TAU / 5 - math.pi / 2 + u
                f.disco(x + math.cos(a) * r * .7, y + math.sin(a) * r * .7, r * .55, .6)
            f.estrela(x, y, r * .9, .95)
        base = K.pinta(t, K.SEIVA, some=some * .9, seed=k)
        base.alpha_composite(K.pinta(f, K.V.FLOR, some=some * .9, seed=k + 3))
        p = K.tela(32, 48)
        if u > .55:
            for i in range(6):
                p.estrela(16 + math.sin(i * 2.4) * 11, 40 - ((u - .55) * 70 + i * 7) % 38, 4 * (1 - some * .5), .9)
        base.alpha_composite(K.pinta(p, K.SEIVA, borda=False))
        q.append(base)
    return K.fim(q)


def ramada(K, N=16, W=128, H=40):
    """cinta de vinha florida que dá a volta no canteiro e sobe"""
    S = K.V.suave
    q = []
    for k in range(N - 1):
        u = k / (N - 2)
        abre = S(0, .5, u + .05)
        t, f = K.tela(W, H), K.tela(W, H)
        pts = [(x, H - 10 - math.sin(x / W * TAU * 4 + u * 4) * 6 - u * 10) for x in range(0, int(W * abre) + 1, 4)]
        if len(pts) > 1:
            t.linha(pts, .5, 3)
            t.linha(pts, .8, 1)
        for i, (x, y) in enumerate(pts):
            if i % 3 == 1:
                _folha(K, t, x, y, -math.pi / 2 + (.8 if i % 2 else -.8), 9, .56)
            if i % 8 == 4:
                for j in range(5):
                    a = j * TAU / 5 + u * 3
                    f.disco(x + math.cos(a) * 3.5, y - 6 + math.sin(a) * 3.5, 2.5, .6)
                f.estrela(x, y - 6, 4, .95)
        some = S(.7, 1, u) * .9
        base = K.pinta(t, K.SEIVA, some=some, seed=k)
        base.alpha_composite(K.pinta(f, K.V.FLOR, some=some, seed=k + 5))
        q.append(base)
    return K.fim(q)


# ---------------- ilusão ----------------
def _cacos(K, seed):
    """a silhueta cortada em lascas: cada pixel pertence à semente mais próxima"""
    rng = np.random.default_rng(seed)
    base = K.tela(32, 64)
    K.vulto(base, .5)
    a = np.asarray(base.im).astype(float) / 255
    y, x = np.mgrid[0:64, 0:32]
    S = np.stack([rng.uniform(4, 28, 18), rng.uniform(2, 62, 18)], 1)
    dono = np.argmin((x[..., None] - S[:, 0]) ** 2 + (y[..., None] - S[:, 1]) ** 2, -1)
    borda = (dono != np.roll(dono, 1, 0)) | (dono != np.roll(dono, 1, 1))
    tom = np.array([.36, .52, .66])[rng.integers(0, 3, 18)][dono]
    return a, np.where(a > 0, np.where(borda, .92, tom), 0), dono, S, rng


def _espalha(c, dono, S, d, cai, W=64, H=96):
    out = np.zeros((H, W))
    for i, (sx, sy) in enumerate(S):
        ys, xs = np.nonzero((dono == i) & (c > 0))
        if not len(ys):
            continue
        dx = int(round((sx - 16) * d * 1.3 + math.sin(i * 7) * 9 * d))
        dy = int(round((sy - 32) * d * .45 + cai * (18 + (i % 4) * 6)))
        nx, ny = xs + 16 + dx, ys + 16 + dy
        ok = (nx >= 0) & (nx < W) & (ny >= 0) & (ny < H)
        out[ny[ok], nx[ok]] = c[ys[ok], xs[ok]]
    return out


def miragem(K, N=14):
    """lascas de vidro voam e se encaixam numa silhueta, que brilha e some (a cópia fica)"""
    a, c, dono, S, rng = _cacos(K, 81)
    y, x = np.mgrid[0:96, 0:64]
    q = []
    for k in range(N - 1):
        u = k / (N - 2)
        junta = K.V.suave(0, .55, u)
        p = _espalha(c, dono, S, (1 - junta) * 1.1, -(1 - junta) * .3)
        luz = np.abs((x * .8 + y) - (u - .5) * 260)
        p = np.where((p > 0) & (luz < 6), 1.0, p)
        q.append(K.pinta(p, K.LILAS, some=K.V.suave(.66, 1, u), seed=k))
    return K.fim(q)


def quebra(K, N=14):
    """o vidro racha a partir de um ponto e desaba"""
    a, c, dono, S, rng = _cacos(K, 81)
    q = []
    for k in range(N - 1):
        u = k / (N - 2)
        d = K.V.suave(.18, 1, u)
        p = _espalha(c, dono, S, d * 1.2, d * d * 1.6)
        im = Image.fromarray((p * 255).astype(np.uint8), "L")
        t = K.tela(64, 96)
        t.im.paste(im)
        t.d = __import__("PIL.ImageDraw", fromlist=["Draw"]).Draw(t.im)
        if u < .3:
            for i in range(8):
                ang = i * TAU / 8 + .3
                L = 8 + 90 * u * (1 if i % 2 else .7)
                meio = (32 + math.cos(ang + .25) * L * .5, 38 + math.sin(ang + .25) * L * .5)
                t.linha([(32, 38), meio, (32 + math.cos(ang) * L, 38 + math.sin(ang) * L)], 1.0)
            t.estrela(32, 38, 16 * (1 - u * 2.5), 1.0)
        q.append(K.pinta(t, K.LILAS, some=K.V.suave(.7, 1, u) * .9, seed=k))
    return K.fim(q)


def veu(K, N=16, W=128, H=56, sobe=False):
    """pano de névoa lilás que desce em dobras: barra bordada, olhos fechados e o resto em pontilhado"""
    y, x = np.mgrid[0:H, 0:W]
    bayer = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]])[y % 4, x % 4] / 16
    q = []
    for k in range(N - 1):
        u = k / (N - 2)
        cai = K.V.suave(0, .6, u)
        some = K.V.suave(.6, 1, u)
        onda = np.sin(x / W * TAU * 8 + u * 5) * 3
        barra = cai * (H - 6) + onda
        topo = barra - 30
        dentro = (y <= barra) & (y >= topo)
        denso = np.clip((y - topo) / 30, 0, 1) * (1 - some)
        c = np.where(dentro & (denso * .85 > bayer), .34 + .18 * (np.sin(x / W * TAU * 16 + onda * .4) > .3), 0)
        c = np.where((np.abs(y - barra) < 1.2) & (bayer < 1 - some), .9, c)
        t = K.tela(W, H)
        for i in range(4):
            cx = i * 32 + 16
            cy = cai * (H - 6) + math.sin(cx / W * TAU * 8 + u * 5) * 3 - 9
            if cy > 4 and some < .5:
                t.linha([(cx - 6, cy - 1), (cx - 3, cy + 2), (cx, cy + 3), (cx + 3, cy + 2), (cx + 6, cy - 1)], .8)
                for dx in (-4, 0, 4):
                    t.linha([(cx + dx, cy + 3), (cx + dx * 1.3, cy + 6)], .66)
        c = np.maximum(c, np.asarray(t.im).astype(float) / 255)
        q.append(K.pinta(c, K.MUDEZ, borda=False))
    if sobe:
        q = q[::-1]
    return K.fim(q)


def pavor(K, N=18):
    """um rosto que surge do nada: chifres, olhos em brasa e a mandíbula que se abre — só traços, para ver através"""
    S = K.V.suave
    q = []
    for k in range(N - 1):
        u = k / (N - 2)
        olhos = S(0, .14, u + .05)
        traco = S(.1, .34, u)
        grita = S(.3, .55, u)
        some = S(.68, 1, u)
        t = K.tela(96, 96)
        for s in (-1, 1):
            X = lambda x: 48 + s * x
            if traco > 0:
                chifre = [(X(20), 28), (X(34), 20), (X(43), 8), (X(41), -1 + 14 * (1 - traco))]
                K.linha(t, chifre, 10 * traco, miolo=False)
                t.linha(chifre, .88)
                K.linha(t, [(X(5), 20), (X(18), 26), (X(31), 24), (X(36), 40), (X(27), 58)], 6 * traco, miolo=False)
                t.linha([(X(8), 40), (X(20), 36), (X(34), 30)], .9, 2)
                K.linha(t, [(X(27), 58), (X(20), 66 + 10 * grita), (X(8), 80 + 12 * grita), (X(0), 82 + 12 * grita)], 5 * traco, miolo=False)
        boca_y = 62
        abre = 4 + 18 * grita
        if traco > .3:
            for i in range(-3, 4):
                x = 48 + i * 7
                t.poli([(x - 3, boca_y + abs(i)), (x, boca_y + 9 + abs(i) - (3 if i % 2 else 0)), (x + 3, boca_y + abs(i))], .82)
                t.poli([(x - 3, boca_y + abre + 8 - abs(i) * 2), (x, boca_y + abre - abs(i) * 2 + (3 if i % 2 else 0)), (x + 3, boca_y + abre + 8 - abs(i) * 2)], .74)
        base = K.pinta(t, K.V.SOMBRA, some=some * .95, seed=k)
        o = K.tela(96, 96)
        for s in (-1, 1):
            X = lambda x: 48 + s * x
            a = 9 * olhos * (1 - some)
            o.poli([(X(5), 46), (X(14), 46 - a), (X(29), 40 - a * .9), (X(23), 48 + a * .3), (X(12), 50)], .66)
            o.poli([(X(10), 46), (X(17), 46 - a * .6), (X(25), 42 - a * .5), (X(17), 48)], .86)
            o.linha([(X(17), 46 - a * .7), (X(16), 48)], .16, 2)
        base.alpha_composite(K.pinta(o, K.ELO, some=some * .5, seed=k + 7))
        q.append(base)
    return K.fim(q)


def susto(K, N=12):
    """dois olhos que se abrem sobre a cabeça de quem viu"""
    S = K.V.suave
    q = []
    for k in range(N - 1):
        u = k / (N - 2)
        a = 6 * S(0, .3, u + .06) * (1 - S(.78, 1, u)) + .5
        t = K.tela(48, 24)
        for s in (-1, 1):
            X = lambda x: 24 + s * x
            tr = (k % 2) * (u > .3)
            t.poli([(X(3), 13 + tr), (X(9), 13 - a + tr), (X(20), 9 - a * .8 + tr), (X(15), 14 + a * .5 + tr), (X(8), 16 + tr)], .68)
            t.linha([(X(11), 12 - a * .4 + tr), (X(10), 14 + tr)], 1.0, 2)
        q.append(K.pinta(t, K.ELO))
    return K.fim(q)


def efeitos(V):
    K = _c.carrega(V)
    R = V.RAIZ
    E = {}
    # raízes em volta de quem foi preso: nasce, fica (laço) e seca
    presas = [K.placa(f"p{i}", 20, 15, (0, 0), (64, 48), (0, 0, -8), 0, f"o{i}") for i in range(4)]
    roda = [R] + [K.osso(f"o{i}", "raiz", (0, 0, 0), (0, i * 90 + 45, 0)) for i in range(4)] + presas
    E["mg_raiz_brota"] = dict(quadros=raiz_brota(K), tam=(64, 48), dura=12, bones=roda, anim={"raiz": {"scale": 1.0}})
    E["mg_raiz"] = dict(quadros=[raizes(K, 1.02, fase=k / 6) for k in range(6)], laco=8, tam=(64, 48), dura=82, bones=roda, anim={"raiz": {"scale": 1.0}})
    E["mg_raiz_seca"] = dict(quadros=raiz_seca(K), tam=(64, 48), dura=12, bones=roda, anim={"raiz": {"scale": 1.0}})
    chicotes = [R]
    for i, (ang, d, tam) in enumerate(((0, 38, 1.0), (60, 22, .8), (125, 40, .9), (190, 26, 1.1), (250, 42, .8), (310, 30, 1.0))):
        chicotes += [K.osso(f"o{i}", "raiz", (0, 0, 0), (0, ang, 0)), K.placa(f"p{i}", 18 * tam, 24 * tam, (0, 0), (48, 64), (0, 0, -d), 40 if i % 2 else -40, f"o{i}")]
    E["mg_rompe"] = dict(quadros=rompe(K), tam=(48, 64), dura=24, bones=chicotes, anim={"raiz": {"scale": 1.0}})
    E["mg_fio_vida"] = K.liame(fio_vida(K), 5, 16, 32, 20, n=11)
    E["mg_floracao"] = dict(quadros=floracao(K), tam=(64, 64), dura=28, bones=[R, K.placa("a", 26, 26, (0, 0), (64, 64), (0, -13, 0))], anim={"raiz": {"scale": 1.0}})
    E["mg_broto"] = dict(quadros=broto(K), tam=(32, 48), dura=16, bones=[R] + K.cruz(14, 21, 32, 48, 0), anim={"raiz": {"scale": 1.0}})
    E["mg_ramada"] = dict(quadros=ramada(K), tam=(128, 40), dura=40, bones=[R, V.aro("a", 40, 16, 0, 128, 40, 16, "raiz")], anim={"a": V.giro(45)})

    E["mg_miragem"] = dict(quadros=miragem(K), tam=(64, 96), dura=18, bones=[R] + K.cruz(32, 48, 64, 96, -8), anim={"raiz": {"scale": 1.0}})
    E["mg_vidro"] = dict(quadros=quebra(K), tam=(64, 96), dura=18, bones=[R] + K.cruz(32, 48, 64, 96, -8), anim={"raiz": {"scale": 1.0}})
    for nome, sobe in (("mg_veu", False), ("mg_veu_fim", True)):
        E[nome] = dict(quadros=veu(K, sobe=sobe), tam=(128, 56), dura=26, bones=[R, V.aro("a", 12, 36, 0, 128, 56, 8, "raiz")], anim={"a": V.giro(60)})
    E["mg_pavor"] = dict(quadros=pavor(K), tam=(96, 96), dura=30, bones=[R, K.placa("a", 58, 58, (0, 0), (96, 96), (0, -29, 0))],
                         anim={"raiz": {"scale": "math.lerp(0.45, 1.1, math.min(1.0, query.life_time / 0.7))"}})
    E["mg_susto"] = dict(quadros=susto(K), tam=(48, 24), dura=24, bones=[R, K.placa("a", 16, 8, (0, 0), (48, 24), (0, -4, 0))], anim={"raiz": {"scale": 1.0}})
    return E
