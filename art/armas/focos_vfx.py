"""O que faz os catalisadores viverem: placas com quadros desenhados (nas paletas de gen_vfx.py) e movimento por quadros-chave.
Dois comportamentos por item: repouso (sempre) e conjuração (somada por cima, pelo peso v.fendas_conj).
Medidas em px do modelo a partir do meio da mão, como em focos_concept.py (z- = frente).

A troca de quadro NÃO usa query.life_time nem lista de texturas no render controller: cada quadro é uma placa num osso
próprio, e uma animação em laço (anim_time) liga um de cada vez pela escala. É o mesmo caminho do foco_lado, já visto no jogo."""
import math
import numpy as np
from PIL import Image
import gen_vfx as V

PX = 2          # texels por px do modelo
REP = 4.0       # s do laço de repouso
CONJ = 1.2      # s do laço de conjuração
CICLO = 2.4     # s do laço dos quadros (todo ciclo de camada divide isto)


# ------------------------------------------------------------------ desenhos (calor 0..1 -> paleta)

def _tela(w, h): return np.zeros((int(round(h * PX)), int(round(w * PX))))


def _ponto(c, x, y, v, r=0):
    """x, y em texels; r = meia largura"""
    H, W = c.shape
    for dy in range(-r, r + 1):
        for dx in range(-r, r + 1):
            if abs(dx) + abs(dy) <= max(r, 0) * 1.4 and 0 <= int(y) + dy < H and 0 <= int(x) + dx < W:
                c[int(y) + dy, int(x) + dx] = max(c[int(y) + dy, int(x) + dx], v)


def _linha(c, a, b, v, r=0):
    n = int(max(abs(b[0] - a[0]), abs(b[1] - a[1]))) + 1
    for t in range(n + 1): _ponto(c, a[0] + (b[0] - a[0]) * t / n, a[1] + (b[1] - a[1]) * t / n, v, r)


def _fim(qs, pal): return [V.pinta(np.clip(q, 0, 1), pal) for q in qs]


RUNAS = ("#.#/.#./#.#", "###/#../###", ".#./###/.#./.#.", "#../###/..#", "##./.#./.##", "#.#/###/..#/..#", ".##/#../.#./##.", "#.#/#.#/.#.")


def runas(w, h, n=12, pal=V.RUNA, seed=3, qtd=4):
    """letras que sobem da base e se desfazem no alto"""
    rng = np.random.default_rng(seed)
    T = _tela(w, h); H, W = T.shape
    G = [(rng.integers(0, len(RUNAS)), rng.integers(1, W - 4), (k + rng.random() * .4) / qtd, rng.random() * 6) for k in range(qtd)]
    qs = []
    for f in range(n):
        c = _tela(w, h)
        for g, x, fase, b in G:
            t = (f / n + fase) % 1
            y = H - 5 - t * (H - 5)
            dx = round(math.sin(t * 6 + b) * 2)
            some = np.random.default_rng(int(seed * 100 + g * 31 + f))
            for j, linha in enumerate(RUNAS[g].split("/")):
                for i, q in enumerate(linha):
                    if q != "#" or (t > .55 and some.random() < (t - .55) * 2): continue
                    espalha = max(0, t - .6) * 7
                    _ponto(c, x + dx + i + (i - 1) * espalha, y + j - j * espalha, max(.12, .9 - t * .7))
        qs.append(c)
    return _fim(qs, pal)


def raio(w, h, a, b, n=12, larg=0, ramos=1, faiscas=3, pal=V.RAIO, seed=7):
    """arco entre dois pontos (frações da placa), forma nova a cada quadro"""
    qs = []
    for f in range(n):
        rng = np.random.default_rng(seed * 50 + f)
        c = _tela(w, h); H, W = c.shape
        P = [np.array([a[0] * W, a[1] * H]), np.array([b[0] * W, b[1] * H])]
        amp = W * .24
        for _ in range(3):
            Q = [P[0]]
            for p, q in zip(P, P[1:]): Q += [(p + q) / 2 + rng.uniform(-amp, amp, 2), q]
            P, amp = Q, amp * .55
        for p, q in zip(P, P[1:]): _linha(c, p, q, .62, larg + 1) if larg else None
        for p, q in zip(P, P[1:]): _linha(c, p, q, 1.0, larg)
        for _ in range(ramos):
            p = P[rng.integers(1, len(P) - 1)]
            for _ in range(3):
                q = p + rng.uniform(-W * .16, W * .16, 2); _linha(c, p, q, .5); p = q
        for _ in range(faiscas):
            p = P[rng.integers(0, len(P))] + rng.uniform(-W * .22, W * .22, 2)
            _linha(c, p, p + rng.uniform(-2.5, 2.5, 2), .8)
        qs.append(c)
    return _fim(qs, pal)


def faiscas(w, h, n=12, qtd=9, pal=V.RAIO, seed=9, raio0=.15, grosso=0):
    """riscos que saltam do meio para fora"""
    rng = np.random.default_rng(seed)
    P = [(rng.random() * 6.283, rng.random(), .55 + rng.random() * .45) for _ in range(qtd)]
    qs = []
    for f in range(n):
        c = _tela(w, h); H, W = c.shape
        for ang, fase, alc in P:
            t = (f / n * 2 + fase) % 1
            r0, r1 = raio0 + t * (alc - raio0), raio0 + max(0, t - .22) * (alc - raio0)
            d = np.array([math.cos(ang) * W / 2, math.sin(ang) * H / 2])
            o = np.array([W / 2, H / 2])
            _linha(c, o + d * r1, o + d * r0, 1.0 - t * .7, grosso)
        qs.append(c)
    return _fim(qs, pal)


def vento(w, h, olho, n=12, pal=V.VENTO, seed=4):
    """rastros que saem do olho (fração da placa) e correm para trás, contornando as asas"""
    qs = []
    for f in range(n):
        c = _tela(w, h); H, W = c.shape
        o = np.array([olho[0] * W, olho[1] * H])
        for k, (dy, curva, fase) in enumerate(((-.3, -.16, 0), (-.04, .1, .4), (.2, .16, .7), (-.42, -.04, .2))):
            t = (f / n * 2 + fase) % 1
            ant = None
            for s in range(15):
                u = t * 1.3 - .3 + s * .028
                if not 0 <= u <= 1: ant = None; continue
                p = o + np.array([u * (W - o[0] - 1), H * (dy * math.sin(u * 2.4) + curva * math.sin(u * 7 + k))])
                if ant is not None: _linha(c, ant, p, .2 + .8 * (s / 14) * (1 - u * .4), 1 if s > 9 else 0)
                ant = p
        qs.append(c)
    return _fim(qs, pal)


def brilho(w, h, centros, forcas, pal, cruz=True):
    """halo em cruz nos pontos (frações); forcas[f][i] 0..1 = força de cada ponto no quadro f"""
    qs = []
    for linha in forcas:
        c = _tela(w, h); H, W = c.shape
        y, x = np.mgrid[0:H, 0:W] + .5
        for (cx, cy, r), s in zip(centros, linha):
            if s <= .05: continue
            R = r * PX * (.45 + .55 * s)
            dx, dy = np.abs(x - cx * W), np.abs(y - cy * H)
            nucleo = np.hypot(dx, dy) <= R * .42
            v = np.where(nucleo, .72 + .28 * s, 0)
            if cruz:
                v = np.maximum(v, np.where((dy <= .8) & (dx <= R * 1.25), (1 - dx / (R * 1.4)) * s, 0))
                v = np.maximum(v, np.where((dx <= .8) & (dy <= R * 1.0), (1 - dy / (R * 1.2)) * s, 0))
            anel = (np.hypot(dx, dy) <= R * .8) & (((x + y).astype(int) % 2) == 0)
            v = np.maximum(v, np.where(anel & ~nucleo, .38 * s, 0))
            c = np.maximum(c, v)
        qs.append(c)
    return _fim(qs, pal)


def pulso(w, h, pal, n=12, r=.9, anel=True):
    """respiração: um halo que incha e um anel que sai"""
    qs = []
    for f in range(n):
        c = _tela(w, h); H, W = c.shape
        y, x = np.mgrid[0:H, 0:W] + .5
        d = np.hypot((x - W / 2) / (W / 2), (y - H / 2) / (H / 2))
        s = .5 - .5 * math.cos(f / n * 6.283)
        nuc = d < .16 + .2 * s
        v = np.where(nuc, .75 + .25 * s - d, 0)
        v = np.maximum(v, np.where((d < .3 + .28 * s) & (((x + y).astype(int) % 2) == 0), .35 + .2 * s, 0))
        if anel:
            t = f / n
            a = .3 + t * (r - .3)
            fura = ((np.arctan2(y - H / 2, x - W / 2) * 5).astype(int) % 3) > 0
            v = np.maximum(v, np.where((np.abs(d - a) < .055) & fura, .75 * (1 - t) + .1, 0))
        qs.append(c + v)
    return _fim(qs, pal)


def fios(w, h, pal, n=12, qtd=6, seed=8, grosso=0, alc=1.0):
    """fios de luz tortos que saem do centro, crescendo e recuando"""
    rng = np.random.default_rng(seed)
    P = [(k / qtd * 6.283 + rng.random() * .4, rng.random(), rng.uniform(-.6, .6)) for k in range(qtd)]
    qs = []
    for f in range(n):
        c = _tela(w, h); H, W = c.shape
        for ang, fase, curva in P:
            s = .5 + .5 * math.sin((f / n + fase) * 6.283)
            ant = None
            for k in range(9):
                u = k / 8 * (.35 + .65 * s) * alc
                a = ang + curva * u + math.sin(u * 8 + f / n * 6.283) * .12
                p = (W / 2 + math.cos(a) * u * W / 2, H / 2 + math.sin(a) * u * H / 2)
                if ant and u > .2: _linha(c, ant, p, 1.0 - u * .7, grosso)
                ant = p
        qs.append(c)
    return _fim(qs, pal)


def pontos(w, h, pal, n=12, qtd=8, seed=2, pisca=True, gordo=1):
    """vaga-lumes, poeira: pontos que sobem ondulando"""
    rng = np.random.default_rng(seed)
    P = [(rng.uniform(.1, .9), (k + rng.random()) / qtd, rng.random() * 6, rng.integers(0, 3)) for k in range(qtd)]
    qs = []
    for f in range(n):
        c = _tela(w, h); H, W = c.shape
        for x, fase, b, tam in P:
            t = (f / n + fase) % 1
            px, py = x * W + math.sin(t * 6.283 + b) * W * .09, H - 2 - t * (H - 4)
            forte = 1.0 - t * .5 if not pisca or math.sin(t * 19 + b) > -.3 else .3
            r = gordo if tam and t < .75 else 0
            _ponto(c, px, py, forte * .68, r); _ponto(c, px, py, forte)
        qs.append(c)
    return _fim(qs, pal)


def nevoa(w, h, pal, n=12, seed=6):
    """névoa que roda dentro de um disco"""
    qs = []
    for f in range(n):
        c = _tela(w, h); H, W = c.shape
        y, x = np.mgrid[0:H, 0:W] + .5
        dx, dy = (x - W / 2) / (W / 2), (y - H / 2) / (H / 2)
        d, a = np.hypot(dx, dy), np.arctan2(dy, dx)
        t = f / n * 6.283
        v = np.sin(2 * a + d * 7 - t * 2) + np.sin(3 * a - d * 5 + t) * .6
        q = np.where((d < .96) & (v > .8), .15 + .3 * (v - .8) + .2 * (1 - d), 0)
        q = np.maximum(q, np.where((d < .96) & (v > 1.15), .9, 0))
        qs.append(q)
    return _fim(qs, pal)


def fogo_fatuo(w, h, pal, n=12, qtd=5, seed=11):
    """chamas em gota que escapam para cima, deixando rabo"""
    rng = np.random.default_rng(seed)
    P = [(rng.uniform(.14, .86), (k + rng.random() * .6) / qtd, rng.random() * 6) for k in range(qtd)]
    qs = []
    for f in range(n):
        c = _tela(w, h); H, W = c.shape
        for x, fase, b in P:
            t = (f / n + fase) % 1
            for k in range(7):
                u = max(0, t - k * .035)
                px = x * W + math.sin(u * 9 + b) * W * .09 + (x - .5) * u * W * .3
                _ponto(c, px, H - 3 - u * (H - 6), max(.1, (1 - k / 7) * (1 - t * .6)), max(0, int(4.4 * (1 - t * .7) - k * .6)))
        qs.append(c)
    return _fim(qs, pal)


def sol(w, h, pal, n=12, raios=11, disco=0.0, meio=True, seed=15, centro=(.5, .5), baixo=False):
    """raios que crescem e recuam; `disco` pinta o miolo; `baixo` = só a metade de baixo (o resto do sol que nasce)"""
    rng = np.random.default_rng(seed)
    fase = rng.random(raios)
    qs = []
    for f in range(n):
        c = _tela(w, h); H, W = c.shape
        o = np.array([centro[0] * W, centro[1] * H])
        for k in range(raios):
            a = math.pi + (k + .5) / raios * math.pi if meio else k / raios * 6.283 + f / n * 6.283 / raios
            s = .5 + .5 * math.sin((f / n + fase[k]) * 6.283)
            d = np.array([math.cos(a), math.sin(a)]) * W / 2
            _linha(c, o + d * .5, o + d * (.66 + .34 * s), .9 - .2 * (k % 2), k % 2 == 0)
        if disco:
            y, x = np.mgrid[0:H, 0:W] + .5
            d = np.hypot(x - o[0], y - o[1]) / (W / 2)
            m = (d < disco) & ((y >= o[1]) if baixo else True)
            c = np.where(m, np.where(d < disco * .6, .85, np.where(d < disco * .86, .66, .45)), c)
        qs.append(c)
    return _fim(qs, pal)


def coroa(w, h, pal, n=12, dentro=.5, alc=.42, seed=17, eclipse=False):
    """anel de labaredas; com `eclipse`, o disco negro no meio e o anel que estoura"""
    rng = np.random.default_rng(seed)
    A = 36
    alto, fase = rng.random(A), rng.random(A)
    qs = []
    for f in range(n):
        c = _tela(w, h); H, W = c.shape
        y, x = np.mgrid[0:H, 0:W] + .5
        dx, dy = (x - W / 2) / (W / 2), (y - H / 2) / (H / 2)
        d = np.hypot(dx, dy)
        giro = (np.arctan2(dy, dx) / 6.283 + (d - dentro) * .25 - f / n / 6) % 1
        k = (giro * A).astype(int) % A
        topo = dentro + alc * (.25 + .75 * alto[k]) * (.55 + .45 * np.sin((f / n * 2 + fase[k]) * 6.283))
        v = np.where((d >= dentro) & (d < topo), np.clip(1.0 - (d - dentro) / alc * .9, .1, 1), 0)
        if eclipse:
            r = dentro + (f % 6) / 6 * (.98 - dentro)
            v = np.maximum(v, np.where((np.abs(d - r) < .04) & (k % 3 > 0), .9 - (r - dentro), 0))
        q = V.pinta(np.clip(v, 0, 1), pal)
        if eclipse:
            a = np.array(q)
            a[d < dentro - .02] = (12, 8, 16, 255)
            a[(d < dentro) & (d >= dentro - .09)] = (255, 244, 220, 255)
            q = Image.fromarray(a)
        qs.append(q)
    return qs


# ------------------------------------------------------------------ camadas: (quadros, onde)

def camada(nome, pai, em, tam, quadros, dt=.1, planos="f", conj=False, rot=None, pivo=None):
    """planos: f = de frente (X-Y), l = de lado (Z-Y), t = outra de frente atrás (z espelhado em volta de `pivo`)"""
    return dict(nome=nome, pai=pai, em=em, tam=tam, quadros=quadros, dt=dt, planos=planos, conj=conj, rot=rot, pivo=pivo)


def _fam(i, total=12):
    """qual totem está acordado em cada quadro (revezamento): acende, segura, apaga"""
    return [[({0: .6, 1: 1.0, 2: 1.0, 3: .5}[f % 4] if f // 4 == i else 0)] * 2 for f in range(total)]


def camadas(nome):
    C = camada
    if nome == "cajado_aprendiz":
        return [C("halo", "lasca", (0, 17, -1.2), (7, 8), pulso(7, 8, V.NOITE, anel=False), .2),
                C("fagulha", "arma", (0, 19.5, -.9), (8, 10), pontos(8, 10, V.NOITE, qtd=4, seed=5, gordo=0), .2),
                C("clarao", "lasca", (0, 17, -1.6), (11, 11), faiscas(11, 11, qtd=11, pal=V.NOITE, raio0=.1, grosso=1), .1, conj=True)]
    if nome == "selo_sagrado":
        em = (0, -4.1, -3.3)
        return [C("alma", "arma", em, (7, 7), pulso(7, 7, V.CEU, r=.95), .2, rot=34, pivo=(0, -4.1, -2.3)),
                C("fio", "arma", em, (9, 9), fios(9, 9, V.OURO, qtd=5), .2, rot=34, pivo=(0, -4.1, -2.3)),
                C("clarao", "arma", (0, -4.1, -3.5), (12, 12), fios(12, 12, V.OURO, qtd=9, seed=3), .1, conj=True, rot=34, pivo=(0, -4.1, -2.3))]
    if nome == "cajado_erudito":
        return [C("runa", "arma", (0, 27.0, -2.4), (9, 14), runas(9, 14), .2),
                C("runab", "arma", (0, 27.0, -1.9), (9, 14), runas(9, 14, seed=11, qtd=3), .2, planos="l"),
                C("surto", "arma", (0, 28.5, -2.9), (12, 17), runas(12, 17, seed=23, qtd=9), .1, conj=True),
                C("raiz", "arma", (0, 14.6, -3.0), (9, 9), faiscas(9, 9, qtd=8, pal=V.RUNA), .1, conj=True)]
    if nome == "cajado_tormenta":
        a, b = (.04, .72), (.9, .06)
        return [C("arco", "forq", (.2, 21.6, -.2), (13, 13), raio(13, 13, a, b, faiscas=2), .1),
                C("tronco", "forq", (.2, 21.6, .4), (13, 13), raio(13, 13, (.14, .34), (.93, .46), ramos=0, faiscas=0, seed=19), .2),
                C("grosso", "forq", (.2, 21.8, -.7), (14, 14), raio(14, 14, a, b, larg=1, ramos=3, faiscas=6, seed=31), .1, conj=True),
                C("salta", "forq", (.2, 21.6, -1.2), (17, 17), faiscas(17, 17, qtd=12, raio0=.3), .1, planos="f", conj=True)]
    if nome == "cajado_ventania":
        olho = (-4.84, 22.9)
        forca = [[.75 + .25 * math.sin(f / 12 * 6.283)] for f in range(12)]
        return [C("olho", "passaro", (olho[0], olho[1], -1.3), (5, 4), brilho(5, 4, [(.5, .5, 1.7)], forca, V.VENTO), .2, planos="ft", pivo=(0, 0, 0)),
                C("rastro", "passaro", (olho[0] + 6.6, olho[1] + .6, -1.6), (14, 10), vento(14, 10, (.03, .54)), .1),
                C("mirada", "passaro", (olho[0], olho[1], -1.7), (8, 6), brilho(8, 6, [(.5, .5, 2.9)], [[1.0 if f % 2 else .8] for f in range(12)], V.VENTO), .1, planos="ft", conj=True, pivo=(0, 0, 0)),
                C("vendaval", "arma", (0, 22, -2.0), (19, 14), faiscas(19, 14, qtd=14, pal=V.VENTO, raio0=.55, seed=12), .1, conj=True)]
    if nome == "cajado_ossos":
        return [C("bruma", "orbe", (-2.8, 21.4, -1.65), (6, 6), nevoa(6, 6, V.ESPECTRO), .2, planos="ft", pivo=(0, 0, .9)),
                C("fatuo", "arma", (-1.2, 26.4, -2.6), (13, 14), fogo_fatuo(13, 14, V.ESPECTRO, qtd=4), .2),
                C("aura", "orbe", (-2.8, 21.4, -2.0), (12, 12), coroa(12, 12, V.ESPECTRO, dentro=.52, alc=.45), .1, conj=True),
                C("almas", "arma", (-1.8, 27.5, -2.4), (13, 15), fogo_fatuo(13, 15, V.ESPECTRO, qtd=8, seed=4), .1, conj=True)]
    if nome == "cajado_familiares":
        olhos = (("cervo", (0, 12.5, -2.55), 2.5), ("raposa", (0, 17.9, -2.4), 2.2), ("coruja", (0, 26.15, -2.95), 2.4))
        L = []
        for i, (osso, em, meio) in enumerate(reversed(olhos)):
            osso, em, meio = olhos[2 - i]
            cs = [(.5 - meio / 2 / 8, .5, 1.45), (.5 + meio / 2 / 8, .5, 1.45)]
            L.append(C("vigia" + osso, osso, em, (8, 5), brilho(8, 5, cs, _fam(i), V.OURO), .2))
            L.append(C("desperta" + osso, osso, (em[0], em[1], em[2] - .2), (9, 5), brilho(9, 5, [(.5 - meio / 2 / 9, .5, 1.9), (.5 + meio / 2 / 9, .5, 1.9)], [[1.0, 1.0] if f % 3 else [.8, .8] for f in range(12)], V.OURO), .1, conj=True))
        L.append(C("lume", "arma", (0, 19, -3.4), (15, 22), pontos(15, 22, V.OURO, qtd=8, seed=3), .2))
        L.append(C("enxame", "arma", (0, 21, -3.8), (19, 24), pontos(19, 24, V.OURO, qtd=20, seed=13), .1, conj=True))
        return L
    if nome == "selo_aurora":
        return [C("raios", "sol", (-.18, -11.2, -1.75), (11, 11), sol(11, 11, V.OURO), .2),
                C("po", "pend", (0, -8.4, -3.9), (10, 11), pontos(10, 11, V.OURO, qtd=9, gordo=0, seed=8), .2),
                C("nascer", "sol", (-.18, -11.4, -3.0), (7, 7), sol(7, 7, V.OURO, raios=0, disco=.95, meio=False, baixo=True), .2, conj=True),
                C("aurora", "sol", (-.18, -11.4, -1.5), (17, 17), sol(17, 17, V.OURO, raios=15, seed=5), .1, conj=True)]
    if nome == "selo_eclipse":
        return [C("corona", "pend", (0, -8.2, -1.7), (13, 13), coroa(13, 13, V.TREVAS, dentro=.55, alc=.38), .2),
                C("eclipse", "pend", (0, -8.2, -3.8), (8, 8), coroa(8, 8, V.COROA, dentro=.6, alc=.38, eclipse=True, seed=2), .1, conj=True),
                C("estouro", "pend", (0, -8.2, -1.4), (19, 19), coroa(19, 19, V.TREVAS, dentro=.36, alc=.62, seed=29, eclipse=False), .1, conj=True)]
    raise KeyError(nome)


# ------------------------------------------------------------------ movimento (quadros-chave)

def s(t, periodo, amp, fase=0.0): return amp * math.sin(6.283185 * (t / periodo + fase))


def tri(t, periodo, fase=0.0): return .5 - .5 * math.cos(6.283185 * (t / periodo + fase))


def movimentos(nome):
    """(repouso, conjuracao, giro): {osso: {canal: f(t) -> [x, y, z]}}. O repouso dura REP s; a conjuração soma por cima em laço de CONJ s;
    `giro` é a parte do repouso que para quando se conjura."""
    R, K, G = {}, {}, {}
    if nome == "cajado_aprendiz":
        R["lasca"] = {"scale": lambda t: [1 + .16 * tri(t, 2)] * 3, "position": lambda t: [0, s(t, 4, .5), 0]}
        K["lasca"] = {"scale": lambda t: [1 + .22 * tri(t, .4)] * 3, "rotation": lambda t: [0, 360 * t / CONJ, 0]}
    elif nome == "selo_sagrado":
        R["arma"] = {"rotation": lambda t: [s(t, 4, 4), 0, s(t, 2, 3)]}
        K["arma"] = {"position": lambda t: [0, s(t, .6, .5), 0]}
    elif nome == "cajado_erudito":
        # o livro balança aberto (parte que para ao conjurar: aí ele fica escancarado para as folhas passarem)
        capa = lambda t: 38 * tri(t, 4)
        G["pag_e"] = {"rotation": lambda t: [0, -capa(t), 0]}
        G["pag_d"] = {"rotation": lambda t: [0, capa(t), 0]}
        R["livro"] = {"position": lambda t: [0, s(t, 4, .8, .25), 0], "rotation": lambda t: [s(t, 4, 5), 0, s(t, 4, 5, .3)]}
        R["luz"] = {"position": lambda t: [0, s(t, 2, 1.4), 0], "scale": lambda t: [1 + s(t, 1, .2), 1 + s(t, 2, .1), 1]}
        for i, (lado, base) in enumerate(((1, 14), (1, 26), (-1, 14), (-1, 26))):
            R[f"folha{i}"] = {"rotation": (lambda lado, base: lambda t: [0, base if lado > 0 else 180 - base, 0])(lado, base)}
            # em repouso a folha acompanha a capa do seu lado, com a ponta atrasada e tremendo
            G[f"folha{i}"] = {"rotation": (lambda lado, i: lambda t: [0, lado * (capa(t - .25) + 5 + s(t, 2, 5, i * .3)), 0])(lado, i)}
            # ao conjurar: cada folha passa da direita para a esquerda, uma atrás da outra, e no máximo duas estão no ar
            def vira(i, lado, base):
                def f(t):
                    v = min(1, ((t / 1.2 + i * .25) % 1) / .45)
                    v = v * v * (3 - 2 * v)
                    return [0, 10 + 160 * v - (base if lado > 0 else 180 - base), 30 * math.sin(2 * math.pi * v)]
                return f
            # de frente a folha passa de fio e some: por isso ela se ergue acima do livro e tomba enquanto vira
            no_ar = (lambda i: lambda t: math.sin(math.pi * min(1, ((t / 1.2 + i * .25) % 1) / .45)))(i)
            K[f"folha{i}"] = {"rotation": vira(i, lado, base), "position": (lambda a: lambda t: [0, 4.2 * a(t), -1.6 * a(t)])(no_ar), "scale": (lambda a: lambda t: [1 + .2 * a(t), 1 + .12 * a(t), 1])(no_ar)}
        K["luz"] = {"scale": lambda t: [1.5 + s(t, .3, .2), 1.45, 1.5], "position": lambda t: [0, 1.5, 0]}
        K["livro"] = {"position": lambda t: [0, .9 + s(t, .4, .3), 0]}
    elif nome == "cajado_tormenta":
        R["forq"] = {"rotation": lambda t: [0, s(t, 4, 7), s(t, 2, 1.6)]}
        K["forq"] = {"rotation": lambda t: [s(t, .2, 2.5), 0, s(t, .15, 5)], "position": lambda t: [s(t, .12, .35), 0, 0]}
    elif nome == "cajado_ventania":
        R["passaro"] = {"rotation": lambda t: [0, s(t, 4, 38), 0]}
        R["asa_t"] = {"rotation": lambda t: [0, 0, s(t, 2, 7)]}
        R["asa_f"] = {"rotation": lambda t: [0, 0, s(t, 2, 6, .12)]}
        R["fita_a"] = {"rotation": lambda t: [s(t, 2, 9), 0, s(t, 1, 8)]}
        R["fita_b"] = {"rotation": lambda t: [s(t, 2, 9, .35), 0, s(t, 1, 8, .4)]}
        K["passaro"] = {"rotation": lambda t: [0, 360 * t / CONJ, 0]}
        K["asa_t"] = {"rotation": lambda t: [s(t, .3, 10), 0, s(t, .3, 30)]}
        K["asa_f"] = {"rotation": lambda t: [-s(t, .3, 10), 0, s(t, .3, 26, .08)]}
        K["fita_a"] = {"rotation": lambda t: [0, 0, 18 + s(t, .3, 12)]}
        K["fita_b"] = {"rotation": lambda t: [0, 0, 14 + s(t, .3, 12, .4)]}
    elif nome == "cajado_ossos":
        for i, z in enumerate((1, .7, -.6, -1, 1.1)):          # sentido em que cada dedo abre (z+ = para a esquerda de quem olha)
            R[f"dedo{i}"] = {"rotation": (lambda i, z: lambda t: [s(t, 2, 3, i * .17), 0, z * (1.5 + s(t, 2, 6, i * .17))])(i, z)}
            K[f"dedo{i}"] = {"rotation": (lambda i, z: lambda t: [-20, 0, z * (-38 - s(t, .4, 6, i * .2))])(i, z)}
        R["orbe"] = {"position": lambda t: [0, s(t, 4, .7), 0], "scale": lambda t: [1 + s(t, 2, .08)] * 3}
        K["orbe"] = {"position": lambda t: [0, 4 + s(t, .6, .5), 0], "scale": lambda t: [1.14 + s(t, .3, .06)] * 3}
    elif nome == "cajado_familiares":
        R["coruja"] = {"rotation": lambda t: [0, s(t, 4, 12), 0], "position": lambda t: [0, .35 * tri(t, 2), 0]}
        R["raposa"] = {"rotation": lambda t: [0, 0, s(t, 4, 5, .33)]}
        R["cervo"] = {"rotation": lambda t: [s(t, 4, 4, .66), 0, 0]}
        K["coruja"] = {"rotation": lambda t: [0, s(t, CONJ, 42), 0], "position": lambda t: [0, .8, 0]}
        K["raposa"] = {"rotation": lambda t: [0, s(t, CONJ, -36), 0]}
        K["cervo"] = {"rotation": lambda t: [0, s(t, CONJ, 30), 0]}
    elif nome == "selo_aurora":
        R["pend"] = {"rotation": lambda t: [s(t, 4, 3), 0, s(t, 4, 5, .25)]}
        R["sol"] = {"position": lambda t: [0, .9 * tri(t, 2), 0]}
        R["raios"] = {"scale": lambda t: [1 + .1 * tri(t, 1)] * 2 + [1]}
        K["sol"] = {"position": lambda t: [0, 2.6 + s(t, .6, .2), 0]}
        K["raios"] = {"scale": lambda t: [1.34 + s(t, .3, .1)] * 2 + [1]}
    elif nome == "selo_eclipse":
        R["pend"] = {"rotation": lambda t: [s(t, 4, 3), 0, s(t, 4, 4, .25)]}
        R["motes"] = {"position": lambda t: [0, s(t, 2, .6), 0], "rotation": lambda t: [0, 360 * t / REP, 0]}
        G["gira_ouro"] = {"rotation": lambda t: [0, 0, 360 * t / REP]}
        G["gira_preta"] = {"rotation": lambda t: [0, 0, -360 * t / REP]}
        K["lua_ouro"] = {"rotation": lambda t: [0, -26, 0], "scale": lambda t: [1.12 + s(t, .4, .05)] * 3}
        K["lua_preta"] = {"rotation": lambda t: [0, 26, 0], "scale": lambda t: [1.12 + s(t, .4, .05)] * 3}
        K["motes"] = {"scale": lambda t: [1.5 + s(t, .3, .3)] * 3}
    return R, K, G


def animacao(mov, dur, passo):
    """quadros-chave lineares; o último repete o primeiro (ou completa a volta)"""
    n = round(dur / passo)
    bones = {}
    for osso, canais in mov.items():
        bones[osso] = {c: {f"{k * passo:.2f}": [round(float(v), 2) for v in f(k * passo if k < n else dur - 1e-4)] for k in range(n + 1)} for c, f in canais.items()}
    return {"loop": True, "animation_length": dur, "bones": bones}


def espelha_mov(mov):
    """o mesmo movimento para a mão esquerda (modelo espelhado em x)"""
    def esp(c, f):
        if c == "rotation": return lambda t: [f(t)[0], -f(t)[1], -f(t)[2]]
        if c == "position": return lambda t: [-f(t)[0], f(t)[1], f(t)[2]]
        return f
    return {o + "_l": {c: esp(c, f) for c, f in cs.items()} for o, cs in mov.items()}


def quadros_chave(n, dt, i):
    """escala em degrau: o quadro i aparece em [i*dt, (i+1)*dt) a cada n*dt"""
    um, zero = [1, 1, 1], [0, 0, 0]
    k = {"0.0": um if i == 0 else zero}
    for v in range(round(CICLO / (n * dt))):
        a, b = v * n * dt + i * dt, v * n * dt + (i + 1) * dt
        if a > 1e-6: k[f"{a:.2f}"] = {"pre": zero, "post": um}
        if b < CICLO - 1e-6: k[f"{b:.2f}"] = {"pre": um, "post": zero}
    return k
