"""Luz (lança solar, espelho, farol) e sombra (garra, manto, poço)."""
import importlib.util, math
from pathlib import Path
import numpy as np

_s = importlib.util.spec_from_file_location("mg_comum", Path(__file__).with_name("mg_comum.py"))
_c = importlib.util.module_from_spec(_s); _s.loader.exec_module(_c)
TAU = math.tau


def lanca(K):
    """lança com folha larga, guarda de raios e duas fitas de luz que correm pela haste"""
    q = []
    for k in range(4):
        f = k / 4
        t = K.tela(32, 96)
        # fitas enroladas na haste, desfiando na cauda
        for lado in (0, math.pi):
            pts = []
            for i in range(30):
                y = 30 + i * 2.1
                pts.append((16 + math.sin(i * .42 - f * TAU + lado) * (8 * (1 - i / 34)), y))
            for i in range(29):
                if i < 20 or (i + k) % 3:
                    t.linha(pts[i:i + 2], .62 - i * .012, 2 if i < 12 else 1)
        t.poli([(14, 30), (18, 30), (17, 86), (16, 95), (15, 86)], .72)
        t.linha([(16, 26), (16, 84)], 1.0, 2)
        # guarda: meia coroa de raios apontando para trás
        for s in (-1, 1):
            t.poli([(16, 30), (16 + s * 14, 40 + (k % 2) * 2), (16 + s * 5, 37)], .74)
            t.linha([(16, 31), (16 + s * 13, 39 + (k % 2) * 2)], .95)
            t.poli([(16, 34), (16 + s * 8, 52), (16 + s * 2, 43)], .55)
        # folha
        t.poli([(16, 0), (24, 18), (19, 32), (16, 28), (13, 32), (8, 18)], .7)
        t.poli([(16, 3), (20, 18), (16, 26), (12, 18)], .88)
        t.linha([(16, 2), (16, 30)], 1.0, 3)
        t.estrela(16, 31, 6 + (k % 2) * 2, .9)
        q.append(K.pinta(t, K.V.OURO))
    return q


def clarao(K, N=8):
    q = []
    for k in range(N - 1):
        u = k / (N - 2)
        t = K.tela(48, 48)
        r = 22 * (1 - (1 - min(1, u * 2)) ** 2) * (1 - .5 * max(0, u - .5))
        t.estrela(24, 24, r, .8)
        for i in range(4):
            a = i * math.pi / 2 + math.pi / 4
            d = 4 + 16 * u
            t.linha([(24 + math.cos(a) * d, 24 + math.sin(a) * d), (24 + math.cos(a) * (d + 6 * (1 - u)), 24 + math.sin(a) * (d + 6 * (1 - u)))], .7, 2)
        t.disco(24, 24, 5 * (1 - u), 1.0)
        q.append(K.pinta(t, K.V.OURO, some=max(0, u - .6) * 1.6, seed=k))
    return K.fim(q)


def estouro(K, N=12, pal=None):
    """a lança se parte: cruz de luz em pé, lascas que saltam e um miolo branco que se fecha"""
    pal = pal or K.V.OURO
    rng = np.random.default_rng(7)
    lascas = [(i * TAU / 11 + rng.uniform(-.2, .2), rng.uniform(.7, 1.1), rng.uniform(2.5, 4.5)) for i in range(11)]
    q = []
    for k in range(N - 1):
        u = k / (N - 2)
        abre = 1 - (1 - min(1, u * 2.2)) ** 2
        t = K.tela(64, 96)
        cx, cy = 32, 52
        fina = max(1, 7 * (1 - u))
        t.poli([(cx, cy - 50 * abre), (cx + fina, cy), (cx, cy + 40 * abre), (cx - fina, cy)], .75)
        t.poli([(cx - 30 * abre, cy), (cx, cy - fina * .8), (cx + 30 * abre, cy), (cx, cy + fina * .8)], .75)
        t.linha([(cx, cy - 46 * abre), (cx, cy + 34 * abre)], 1.0, max(1, round(3 * (1 - u))))
        for a, v, tam in lascas:
            d = 6 + 25 * abre * v
            K.caco(t, cx + math.cos(a) * d, cy + math.sin(a) * d + 12 * u * u, tam * (1 - .5 * u), a + math.pi / 2, .66)
        t.estrela(cx, cy, 15 * (1 - u), .92)
        q.append(K.pinta(t, pal, some=max(0, u - .55) * 1.8, seed=k))
    return K.fim(q)


def espelho(K, N=24):
    """placa facetada: nasce de lascas que se encaixam, um brilho corre por ela e no fim estilhaça"""
    E = K.V.ESPELHO
    P = [(24, 1), (44, 14), (44, 46), (24, 63), (4, 46), (4, 14)]
    C = (24, 30)
    y, x = np.mgrid[0:64, 0:48]
    q = []
    for k in range(N - 1):
        junta = min(1, k / 4)
        parte = max(0, (k - 18) / 4)
        t = K.tela(48, 64)
        for i in range(6):
            a, b = P[i], P[(i + 1) % 6]
            mx, my = (a[0] + b[0] + C[0]) / 3, (a[1] + b[1] + C[1]) / 3
            fora = (1 - junta) * .9 + parte * 1.1
            dx, dy = (mx - C[0]) * fora, (my - C[1]) * fora + parte * parte * 14
            enc = 1 - parte * .45
            tri = [(mx + dx + (px - mx) * enc, my + dy + (py - my) * enc) for px, py in (C, a, b)]
            t.poli(tri, (.42, .56, .34, .48, .62, .38)[i])
            t.linha(tri + [tri[0]], .88)
        if junta >= 1 and not parte:
            t.linha(P + [P[0]], 1.0, 2)
            dentro = [(C[0] + (px - C[0]) * .5, C[1] + (py - C[1]) * .5) for px, py in P]
            t.linha(dentro + [dentro[0]], .72)
            t.estrela(C[0], C[1], 8 + 2 * (k % 2), .92)
        c = np.asarray(t.im).astype(float) / 255
        luz = np.abs((x * .6 + y) - ((k - 4) % 9) * 13)
        if junta >= 1:
            c = np.where((c > 0) & (luz < 4), np.where(luz < 2, 1.0, .84), c)
        q.append(K.pinta(c, E, some=parte * .5, seed=k))
    return K.fim(q)


def reflexo(K, N=10):
    q = []
    for k in range(N - 1):
        u = k / (N - 2)
        abre = 1 - (1 - u) ** 2
        t = K.tela(64, 64)
        hexa = [(32 + math.cos(i * TAU / 6 + math.pi / 6) * (8 + 22 * abre), 32 + math.sin(i * TAU / 6 + math.pi / 6) * (8 + 22 * abre)) for i in range(6)]
        for i in range(6):
            a, b = hexa[i], hexa[(i + 1) % 6]
            m = .5 * u
            t.linha([(a[0] + (b[0] - a[0]) * m, a[1] + (b[1] - a[1]) * m), (b[0] - (b[0] - a[0]) * m, b[1] - (b[1] - a[1]) * m)], .85, 2)
        t.estrela(32, 32, 28 * (1 - u), .8)
        for i in range(6):
            a = i * TAU / 6
            K.caco(t, 32 + math.cos(a) * 24 * abre, 32 + math.sin(a) * 24 * abre, 3 * (1 - u), a, .6)
        q.append(K.pinta(t, K.V.ESPELHO, some=max(0, u - .5) * 1.6, seed=k))
    return K.fim(q)


def farol(K, N=8):
    """estrela de oito pontas presa num aro inclinado, com uma conta que dá a volta"""
    q = []
    for k in range(N):
        f = k / N
        t = K.tela(48, 48)
        aro = [(24 + math.cos(a) * 19, 25 + math.sin(a) * 7 + math.cos(a) * 4) for a in np.linspace(0, TAU, 40)]
        t.linha(aro, .5, 1)
        pulsa = math.sin(f * TAU)
        t.estrela(24, 23, 19 + 3 * pulsa, .72)
        for i in range(4):
            a = math.pi / 4 + i * math.pi / 2
            t.poli([(24 + math.cos(a) * (11 - 2 * pulsa), 23 + math.sin(a) * (11 - 2 * pulsa)), (24 + math.cos(a + .5) * 4, 23 + math.sin(a + .5) * 4), (24 + math.cos(a - .5) * 4, 23 + math.sin(a - .5) * 4)], .68)
        t.disco(24, 23, 5.5, .84)
        t.disco(24, 23, 3.2, 1.0)
        a = f * TAU
        cx, cy = 24 + math.cos(a) * 19, 25 + math.sin(a) * 7 + math.cos(a) * 4
        t.estrela(cx, cy, 5, .86)
        q.append(K.pinta(t, K.V.OURO))
    return q


def farol_nasce(K, N=12, volta=False):
    q = []
    for k in range(N - 1):
        u = k / (N - 2)
        if volta:
            u = 1 - u
        t = K.tela(48, 64)
        for i in range(10):
            a = i * TAU / 10 + u * 4
            d = 22 * (1 - u)
            x, y = 24 + math.cos(a) * d, 30 + math.sin(a) * d + (1 - u) * (14 if i % 2 else -6)
            t.linha([(x, y), (24 + math.cos(a - .55) * (d + 7 * (1 - u)), 30 + math.sin(a - .55) * (d + 7 * (1 - u)) + (1 - u) * (14 if i % 2 else -6))], .55)
            t.estrela(x, y, 3.5, .85)
        t.estrela(24, 30, 22 * u * u, .78)
        t.disco(24, 30, 6 * u, 1.0)
        q.append(K.pinta(t, K.V.OURO, some=.45 * max(0, k / (N - 2) - .7) * 3 if volta else 0, seed=k))
    return K.fim(q)


def revelado(K, N=10):
    """um olho de luz se abre sobre quem se escondia"""
    q = []
    for k in range(N - 1):
        u = k / (N - 2)
        ab = K.V.suave(0, .3, u) * (1 - K.V.suave(.75, 1, u))
        t = K.tela(48, 32)
        alto = 1 + 10 * ab
        olho = [(5, 16), (14, 16 - alto), (24, 16 - alto * 1.25), (34, 16 - alto), (43, 16), (34, 16 + alto), (24, 16 + alto * 1.25), (14, 16 + alto)]
        t.poli(olho, .24)
        t.linha(olho + [olho[0]], .84, 2)
        t.disco(24, 16, 6 * ab, .8)
        t.estrela(24, 16, 8 * ab, .95)
        for s in (-1, 1):
            t.linha([(24, 16 + s * (alto * 1.25 + 2)), (24, 16 + s * (alto * 1.25 + 6 * ab))], .7, 2)
        q.append(K.pinta(t, K.V.OURO))
    return K.fim(q)


# ---------------- sombra ----------------
def garra(K, N=18):
    """mão enorme que rasga o chão, abre os dedos, fecha e afunda"""
    S = K.V.suave
    rng = np.random.default_rng(11)
    torroes = [(rng.uniform(14, 82), rng.uniform(.3, 1), rng.uniform(2, 4.5), rng.uniform(0, TAU)) for _ in range(12)]
    q = []
    for k in range(N - 1):
        u = k / (N - 2)
        sobe = S(0, .22, u + .05) * (1 - S(.78, 1, u))
        fecha = S(.3, .55, u)
        desce = (1 - sobe) * 68
        t = K.tela(96, 96)
        cy = 60 + desce
        # braço e palma
        t.poli([(36, 96), (40, cy + 14), (33, cy), (35, cy - 10), (60, cy - 10), (64, cy + 2), (55, cy + 14), (60, 96)], .34)
        # quatro dedos em três falanges, curvando ao fechar; o polegar sai de lado
        for i, (bx, ang, comp) in enumerate(((33, -.62, 16), (43, -.26, 20), (53, .16, 20), (62, .56, 16))):
            pts = [(bx, cy - 8)]
            s_ = -1 if ang < 0 else 1
            # abertos: quase retos; fechando, continuam afastados e só as pontas viram ganchos para dentro
            for j, (c, dobra) in enumerate(((comp, .0), (comp * .82, .3), (comp * .7, 1.25))):
                a = ang * 1.15 - s_ * fecha * dobra
                px, py = pts[-1]
                pts.append((px + math.sin(a) * c, py - math.cos(a) * c))
            for j in range(3):
                t.linha(pts[j:j + 2], .34, 12 - j * 3)
                t.disco(pts[j + 1][0], pts[j + 1][1], 5 - j * 1.3, .34)
                t.linha(pts[j:j + 2], .56, 2)
                t.disco(pts[j][0], pts[j][1], 2.2 - j * .4, .7)
            (ax, ay), (ex, ey) = pts[2], pts[3]
            l = math.hypot(ex - ax, ey - ay) or 1
            dx, dy = (ex - ax) / l, (ey - ay) / l
            ponta = (ex + dx * 12 - s_ * 4, ey + dy * 12 + 3)
            t.poli([(ex - dy * 3, ey + dx * 3), (ex + dy * 3, ey - dx * 3), ponta], .88)
            t.linha([(ex, ey), ponta], 1.0)
        pts = [(35, cy + 4), (18 + fecha * 4, cy - 6), (15 + fecha * 12, cy - 21)]
        for j in range(2):
            t.linha(pts[j:j + 2], .34, 10 - j * 3)
            t.disco(*pts[j + 1], 4 - j, .34)
            t.linha(pts[j:j + 2], .56, 2)
        t.poli([(pts[2][0] - 3, pts[2][1] + 1), (pts[2][0] + 3, pts[2][1] + 1), (pts[2][0] + 4 + fecha * 5, pts[2][1] - 11)], .9)
        # veias acesas na palma
        for vx in (41, 48, 55):
            t.linha([(48, cy + 16), (vx - 2, cy + 3), (vx, cy - 7)], .72)
        q_mao = K.pinta(t, K.V.SOMBRA, rim=.72, some=S(.82, 1, u) * .7, seed=k)
        # o chão rasgado: dentes escuros e torrões que voam
        c = K.tela(96, 96)
        rasga = S(0, .12, u + .04) * (1 - S(.8, 1, u))
        for i, x in enumerate(range(8, 90, 9)):
            alto = (8 + 13 * ((i * 5) % 7) / 7) * rasga
            c.poli([(x - 6, 96), (x + (x - 48) * .12, 96 - alto), (x + 6, 96)], .4)
            c.linha([(x, 95), (x + (x - 48) * .09, 96 - alto * .8)], .9 if i % 3 == 0 else .62)
        v = max(0, u - .04) * 1.5
        for x, forca, r, a in torroes:
            y = 92 - forca * 66 * v + 52 * v * v
            if v > 0 and y < 94:
                K.caco(c, x + (x - 48) * v * .4, y, r * (1 - u * .4), a + u * 5, .4)
        q.append(K.junta(q_mao, K.pinta(c, K.V.TREVAS, rim=.6)))
    return K.fim(q)


def manto(K, N=12, W=128, H=32, volta=False):
    """cinta de pano rasgado: a barra é um fio violeta e as tiras sobem em pontas"""
    rng = np.random.default_rng(21)
    alto = rng.uniform(.45, 1, 16)
    q = []
    for k in range(N - 1):
        u = k / (N - 2)
        sobe = K.V.suave(0, .35, u + .08)
        solta = K.V.suave(.55, 1, u)
        t = K.tela(W, H)
        for i in range(16):
            x = i * 8 + 4
            a = alto[i] * H * sobe
            tor = math.sin(k * .8 + i) * 4
            t.poli([(x - 5, H - 1), (x - 4, H - a * .55), (x + tor, H - a), (x + 2, H - a * .5), (x + 5, H - 1)], .3)
            t.linha([(x - 1, H - 2), (x + tor * .7, H - a * .8)], .6 if i % 3 else .86)
        t.linha([(0, H - 3), (W, H - 3)], .66, 2)
        c = np.asarray(t.im).astype(float) / 255
        if solta:
            y = np.mgrid[0:H, 0:W][0]
            c = np.where(y > H * (1 - solta * .9), 0, c)
        q.append(K.pinta(c, K.V.SOMBRA, rim=.62, some=solta * .5, seed=k))
    return K.fim(q)


def vortice(K, N=8, W=112, H=40):
    """asa do poço: fios que descem em curva para o centro (x = 0) e correm para dentro"""
    q = []
    for k in range(N):
        f = k / N
        t = K.tela(W, H)
        for j, (alt0, fase, g) in enumerate(((2, 0, 3), (13, .37, 4), (24, .7, 3), (8, .55, 2), (19, .15, 2))):
            pts = []
            for i in range(29):
                s = i / 28                                   # 0 fora, 1 no centro
                x = W - 2 - s * (W - 6)
                y = alt0 + (H - 6 - alt0) * s ** 1.6 + math.sin(s * 7 + j) * 2 * (1 - s)
                pts.append((x, y))
            for i in range(28):
                v = (i / 28 - f - fase) % 1 * 2 % 1           # pedaços que andam para o centro
                if v < .62:
                    t.linha(pts[i:i + 2], .28 + v * .75, max(1, round(g * 1.7 * (v + .25) * (1 - i / 42))))
            x, y = pts[int(((f + fase) % 1) * 28)]
            t.estrela(x, y, 3, .9)
        q.append(K.pinta(t, K.V.SOMBRA))
    return q


def efeitos(V):
    K = _c.carrega(V)
    R = V.RAIZ
    E = {}
    E["mg_lanca"] = K.voa(lanca(K), 20, 56, 32, 96, 24, ponta=.12)
    E["mg_clarao"] = dict(quadros=clarao(K), tam=(48, 48), dura=8, bones=[R] + K.cruz(18, 18, 48, 48, -9), anim={"raiz": {"scale": 1.0}})
    E["mg_lanca_estoura"] = dict(quadros=estouro(K), tam=(64, 96), dura=14, bones=[R] + K.cruz(44, 66, 64, 96, -30), anim={"raiz": {"scale": 1.0}})
    E["mg_espelho"] = dict(quadros=espelho(K), tam=(48, 64), dura=52, bones=[R, K.placa("a", 18, 24, (0, 0), (48, 64))], anim={"raiz": {"scale": 1.0}})
    E["mg_reflexo"] = dict(quadros=reflexo(K), tam=(64, 64), dura=10, bones=[R] + K.cruz(30, 30, 64, 64, -15), anim={"raiz": {"scale": 1.0}})
    E["mg_farol"] = dict(quadros=farol(K), laco=9, tam=(48, 48), dura=1200, bones=[R] + K.cruz(14, 14, 48, 48, -7),
                         anim={"raiz": {"scale": K.nasce_morre(1200, .5, .5), "position": [0, "math.sin(query.life_time * 120.0) * 1.5", 0]}})
    E["mg_farol_nasce"] = dict(quadros=farol_nasce(K), tam=(48, 64), dura=12, bones=[R] + K.cruz(18, 24, 48, 64, -11), anim={"raiz": {"scale": 1.0}})
    E["mg_farol_fim"] = dict(quadros=farol_nasce(K, volta=True), tam=(48, 64), dura=12, bones=[R] + K.cruz(18, 24, 48, 64, -11), anim={"raiz": {"scale": 1.0}})
    E["mg_revela"] = dict(quadros=revelado(K), tam=(48, 32), dura=20, bones=[R] + K.cruz(18, 12, 48, 32, 0), anim={"raiz": {"scale": 1.0}})

    E["mg_garra"] = dict(quadros=garra(K), tam=(96, 96), dura=30, bones=[R, K.placa("a", 50, 50, (0, 0), (96, 96), (0, 0, -9)), K.placa("b", 36, 38, (0, 0), (96, 96), (0, 0, -15), 55, espelha=True)], anim={"raiz": {"scale": 1.0}})
    E["mg_garra_racha"] = {**V.EFEITOS["fenda"], "quadros": V.fenda(seed=611, pal=V.SOMBRA), "dura": 26}
    for nome, qs in (("mg_manto", manto(K)), ("mg_manto_fim", manto(K, volta=True)[-2::-1] + [K.vazio(128, 32)])):
        E[nome] = dict(quadros=qs, tam=(128, 32), dura=18, bones=[R, V.aro("a", 11, 24, 0, 128, 32, 8, "raiz"), V.aro("b", 9, 18, 1, 128, 32, 8, "raiz")],
                       anim={"a": V.giro(230), "b": V.giro(-310)})
    vanes = []
    for i in range(6):
        vanes.append({"name": f"v{i}", "parent": "gira", "pivot": [0, 0, 0], "rotation": [0, i * 60, 0],
                      "cubes": [{"origin": [3, 1, 0], "size": [60, 22, 0], "uv": {"north": {"uv": [0, 0], "uv_size": [112, 40]}}}]})
    E["mg_poco"] = dict(quadros=vortice(K), laco=12, tam=(112, 40), dura=110, bones=[R, K.osso("gira")] + vanes,
                        anim={"raiz": {"scale": K.nasce_morre(110, .4, .35)}, "gira": V.giro(-55)})
    return E
