"""Coração do Bosque, corte feminino: galhada com musgo, coração de âmbar numa gaiola de raízes, galhos abrindo nos ombros,
saia de folhas gigantes em três camadas e raízes que se arrastam no chão. O masculino usa os ajudantes daqui."""
import math
from kit import *
from vidraca_f import descola, vara

CASCA, CASCA2, CASCAC, VEIO = "4a3625", "2b1f16", "6e5436", "17100b"
MUSGO, MUSGO2 = "4d5a26", "34401c"
FOLHAS = {  # (borda, sombra, meio, luz, nervura)
    "escura": ("070d06", "172a14", "223a1a", "2d4922", "6f8c48"),
    "media": ("0a1207", "243d1a", "335022", "43652c", "8aa852"),
    "oliva": ("0f1509", "374516", "4b5b1e", "607127", "a4b254"),
}


def quente(c, f):
    """clareia (f>0) ou escurece sem puxar para o azul"""
    return tuple(round(v + (a - v) * f) for v, a in zip(c, (214, 178, 124))) if f >= 0 else tuple(round(v * (1 + f * k)) for v, k in zip(c, (.9, 1.0, 1.1)))


def casca(tom_=CASCA, sem=0, musgo=.0):
    c = hexc(tom_)
    def t(f, u, v, W, H):
        if musgo and (f == "up" or acaso("m", sem, u // 2, v // 3, f) < musgo):
            return hexc(MUSGO) if acaso(sem, u, v // 2) < .6 else hexc(MUSGO2)
        r = acaso("k", sem, u, v // 6)
        base = quente(c, .08) if r > .8 else quente(c, -.22) if r < .2 else c
        if f == "up": return quente(c, .10)
        if f == "down": return quente(c, -.4)
        return base
    return t


raiz, raiz2, raizc = casca(CASCA, 1), casca("3a2a1c", 2), casca(CASCAC, 3)
raizs = casca("644a30", 6)      # as raízes do chão, um tom acima para não sumirem na terra
raizm = casca(CASCA, 4, .22)


def cadeia(A, peca, osso, pts, e, tinta=raiz, afina=.72, espelho=False):
    """raiz ou galho: segmentos de caixa de ponto a ponto, afinando"""
    for i, (a, b) in enumerate(zip(pts, pts[1:])):
        d = [q - r for q, r in zip(b, a)]; L = math.sqrt(sum(q * q for q in d))
        g = max(.45, e * afina ** i); k = min(.3, g * .4) / L
        a2 = [q - w * k for q, w in zip(a, d)]; b2 = [q + w * k for q, w in zip(b, d)]
        vara(A, peca, osso, a2, b2, g, tinta)
        if espelho:
            o = {"rightArm": "leftArm", "rightLeg": "leftLeg", "saia_r": "saia_l"}.get(osso, osso)
            vara(A, peca, o, (-a2[0], a2[1], a2[2]), (-b2[0], b2[1], b2[2]), g, tinta)


def lamina(cor, sem=0, faces=("north", "south")):
    """folha recortada na placa: base em cima, ponta embaixo, borda serrilhada, nervura e veios"""
    borda, somb, meio, luz, nerv = map(hexc, FOLHAS[cor])

    def dentro(u, v, W, H):
        if not (0 <= u < W and 0 <= v < H): return False
        t = (v + .5) / H
        larg = (.42 + 1.75 * t) if t < .33 else 1.0 if t < .46 else max(0., 1 - ((t - .46) / .54) ** 1.1)
        meia = larg * W / 2 - (1 if (v + sem) % 4 == 0 and t > .2 else 0)
        return abs(u + .5 - W / 2) <= max(meia, .55 if t > .9 else 0)

    def t_(f, u, v, W, H):
        if f not in faces: return None
        if not dentro(u, v, W, H): return None
        if not all(dentro(u + a, v + b, W, H) for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1))): return borda
        m = u + .5 - W / 2
        if v < H * .14: return somb                              # sombra da folha de cima
        if m < 0 and not dentro(u - 2, v, W, H): return luz
        if -.6 < m < .4 and .14 < v / H < .9: return nerv
        k = (v + int(abs(m) * .9) + sem) % 6
        if k == 0 and abs(m) < W * .36: return somb
        if k == 5 and 1 < abs(m) < W * .3 and m < 0: return luz
        if v > H * .78: return somb
        c = meio
        return c if m < 0 else tom(c, -.14)
    return t_


def folha(A, peca, osso, base, comp, larg, ang, inclina, cor, sem=0, lado=False):
    """folha pendurada pelo topo em `base`; ang>0 leva a ponta para +x; inclina<0 leva a ponta para a frente.
    `lado` = placa virada para o lado (flancos da saia)"""
    x, y, z = base
    if lado:
        A.caixa(peca, osso, (x - .3, y - comp, z - larg / 2), (x + .3, y, z + larg / 2), lamina(cor, sem, ("east", "west")), [0, 0, ang], [x, y, z])
    else:
        A.caixa(peca, osso, (x - larg / 2, y - comp, z - .3), (x + larg / 2, y, z + .3), lamina(cor, sem), [inclina, 0, ang], [x, y, z])


def coracao(A, cy, z, grande=1.0, x=0.):
    """âmbar em forma de coração: nicho escuro, gema acesa e a moldura de raízes em volta"""
    arte = ["..kkk...kkk..",
            ".kbbbk.kbbbk.",
            "kboyyokboooak",
            "kboyyyooooaak",
            "kbooyyoooaaak",
            ".kboooooaaak.",
            "..kboooaaak..",
            "...kboaaak...",
            "....kbaak....",
            ".....kak.....",
            "......k......"]
    cores = {"k": "1a0b05", "b": "a3430e", "a": "c4580f", "o": "f08a18", "y": "ffd058"}

    def gema(f, u, v, W, H):
        if f != "north": return None
        ch = arte[min(10, v * 11 // H)][min(12, u * 13 // W)]
        if ch == ".": return None
        return hexc(cores[ch]) if ch in "kb" else (hexc(cores[ch]), True)

    def nicho(f, u, v, W, H):
        if f != "north": return hexc(VEIO)
        dx, dy = (u + .5) / W * 2 - 1, (v + .5) / H * 2 - 1
        if dy > .1 and abs(dx) > 1 - (dy - .1) * .8: return None
        if abs(dx) > .8 and dy < -.75: return None
        return hexc("4a1c0a") if abs(dx) < .72 and abs(dy) < .7 else hexc(VEIO)
    w, h = 6.2 * grande, 5.6 * grande
    A.caixa("peito", "body", (x - w / 2 - .6, cy - h / 2 - .9, z + .1), (x + w / 2 + .6, cy + h / 2 + .5, z + .6), nicho)
    A.caixa("peito", "body", (x - w / 2, cy - h / 2, z - .25), (x + w / 2, cy + h / 2, z + .05), gema)
    # moldura: as raízes desenham o coração por fora
    k = grande
    pts = [(0, -4.3), (-3.8, .2), (-2.3, 3.5), (0, 2.2)]
    for s in (1, -1):
        L = [(x + s * a * k, cy + b * k, z - .3 - .04 * i) for i, (a, b) in enumerate(pts)]
        for i, (a, b) in enumerate(zip(L, L[1:])):
            cadeia(A, "peito", "body", [a, b], 1.05 - .05 * i + (.02 if s > 0 else 0), raizc if i in (1, 2) else raiz)


def fio(cor):
    """raiz fina de cor lisa: fio de luz numa borda, sombra na outra, nada de pontos soltos"""
    c = hexc(cor)
    def t(f, u, v, W, H):
        if f == "up": return quente(c, .14)
        if f == "down": return quente(c, -.4)
        return quente(c, .12) if u == 0 and W > 1 else quente(c, -.28) if u == W - 1 and W > 1 else c
    return t


def monta(A):
    c, p = A.caixa, A.par
    F1, F2, F3 = fio("745536"), fio("5a3f28"), fio("422d1c")

    # ---- elmo: aro trançado, coroa de folhas e a galhada ramificada
    aro = casca(CASCA, 7, .3)
    c("elmo", "head", (-5.3, 30.8, -5.45), (5.3, 32.0, -4.9), aro)
    p("elmo", "head", (-5.45, 30.85, -5.1), (-4.85, 31.95, 4.9), aro)
    c("elmo", "head", (-5.3, 30.75, 4.85), (5.3, 32.05, 5.4), aro)
    c("elmo", "head", (-4.9, 32.3, -4.9), (4.9, 32.75, 4.9), desenho(["  kk   kk ", " k  kkk  k", "k  k   k  ", " kk  k  kk", "  k kk k  ", "kk   k  kk", "  kkk  k  "], {"k": CASCA}))
    cadeia(A, "elmo", "head", [(-4.4, 31.9, -5.55), (0, 29.0, -5.65)], 1.0, F2, .85, True)
    for x, z, ang, cor, sem in ((-3.6, -5.65, 206, "media", 1), (3.4, -5.7, 158, "media", 3),
                                (-5.6, -2.6, 214, "escura", 5), (5.6, -2.6, 146, "escura", 6)):
        folha(A, "elmo", "head", (x, 31.6, z), 3.9, 2.6, ang, 0, cor, sem)
    chifre = casca("7a5c3a", 11)
    cadeia(A, "elmo", "head", [(-4.9, 31.6, .2), (-8.0, 33.8, .1), (-8.8, 37.2, -.1), (-7.2, 40.6, -.3)], 1.35, chifre, .85, True)
    cadeia(A, "elmo", "head", [(-8.0, 33.8, .2), (-11.2, 34.8, -2.0), (-11.8, 37.4, -2.8)], .85, chifre, .8, True)
    cadeia(A, "elmo", "head", [(-8.3, 35.6, -.1), (-6.4, 37.2, 1.8), (-6.0, 39.4, 2.6)], .75, chifre, .85, True)

    # ---- peito: fundo escuro liso, raízes em pé entrelaçadas, coração e galhos finos nos ombros
    def fundo(f, u, v, W, H):
        if f == "up": return hexc("3a2718")
        if f == "down": return hexc(VEIO)
        k = (u + (v // 5) % 2) % 4
        return hexc("3b2818") if k == 0 else hexc("140d08") if k == 2 else hexc("24180f")
    c("peito", "body", (-4.3, 12.8, -2.4), (4.3, 21.4, 2.4), fundo)

    def alto(f, u, v, W, H):
        """ombros e decote: o trançado fecha nos lados e abre em V no meio"""
        if f == "down": return None
        if f == "up": return hexc("3a2718")
        m = abs(u - (W - 1) / 2)
        if f == "north" and m < (H - v) * .75 - .5: return None
        k = (u + v * 2) % 6
        return hexc("5a3f28") if k == 0 else hexc("3b2818") if k < 3 else hexc("24180f")
    c("peito", "body", (-4.35, 21.0, -2.45), (4.35, 24.3, 2.45), alto)
    coracao(A, 19.8, -3.6, .82)
    # o corpete: três pares de raízes sobem do cinto, cruzam e abraçam o coração
    for pts, e, t in (([(-3.9, 12.4, -2.7), (-2.0, 14.8, -2.9), (-3.0, 17.0, -2.75), (-4.0, 20.6, -2.7)], .85, F1),
                      ([(-1.0, 12.2, -3.0), (-2.9, 14.6, -2.7), (-.8, 16.6, -3.25)], .8, F2)):
        cadeia(A, "peito", "body", pts, e, t, .97, True)
    for x0, x1, y, rz, t in ((-4.6, 4.6, 12.7, 7, F2), (-4.55, 4.55, 13.5, -8, F3)):
        c("peito", "body", (x0, y - .4, -3.05 - .05 * (rz > 0)), (x1, y + .4, -2.45), t, [0, 0, rz])

    def trancado(f, u, v, W, H):
        """as costas do corpete: raízes grossas em X, vazadas entre elas (vista de lado)"""
        if f != "south": return None
        for k0, inc, fase in ((2, .9, 0), (15, -.9, 0), (7, .45, 1), (12, -.55, 1), (-3, 1.3, 0)):
            d = u - (k0 + (v - 6) * inc + math.sin(v * .5 + k0) * 1.1)
            if 0 <= d < 2.4: return hexc("745536") if d < 1 else hexc("422d1c") if fase else hexc("5a3f28")
        return None
    c("peito", "body", (-4.7, 13.2, 2.75), (4.7, 24.2, 3.15), trancado)
    # galhos: três de cada lado, finos e bifurcados, subindo para fora
    for a, m, f1, f2, t in (((-3.0, 22.6, -2.9), (-6.6, 25.6, -2.8), (-10.4, 27.0, -2.6), (-7.4, 29.4, -2.8), F1),
                            ((-3.6, 23.6, -1.0), (-5.8, 27.4, -.8), (-9.4, 30.2, -.8), (-5.6, 30.8, -.9), F2),
                            ((-3.2, 22.4, 2.8), (-6.8, 24.8, 2.8), (-10.8, 26.4, 3.4), None, F2)):
        cadeia(A, "peito", "body", [a, m, f1], .9, t, .9, True)
        if f2: cadeia(A, "peito", "body", [m, f2], .7, t, 1, True)

    def enrola(f, u, v, W, H):
        if f in ("up", "down"): return None
        k = (v * 2 + u + {"north": 0, "east": 5, "south": 10, "west": 15}[f]) % 20
        return hexc("745536") if k in (0, 1) else hexc("422d1c") if k == 2 else None
    c("peito", "rightArm", (-8.35, 13.2, -2.35), (-3.65, 18.4, 2.35), enrola)

    # ---- calça: forro escuro em cone, três fileiras de folhas gigantes e as raízes no chão
    p("calca", "rightLeg", (-4.25, .4, -2.32), (.16, 12.3, 2.32), liso("1b140d", False))
    c("calca", "body", (-4.6, 11.4, -2.75), (4.6, 12.9, 2.75), casca(CASCA2, 13))

    def forro(f, u, v, W, H):
        if f == "down": return None
        k = (u + v // 3) % 6
        cor = hexc("16230f") if k < 3 else hexc("1d2e14") if k < 5 else hexc("0c1309")
        if f != "up" and v >= H - 2 and (u + v) % 5 < 2: return None
        return cor
    for y1, y0, m, fr, co in ((12.6, 7.0, 4.8, 3.0, 3.2), (7.2, .3, 7.4, 4.7, 5.0)):
        for osso, x0, x1 in (("saia_r", -m, .6), ("saia_l", -.6, m)):
            c("calca", osso, (x0, y0, -fr - .03 * (x0 < -1)), (x1, y1, -fr + .8), forro)
            c("calca", osso, (x0 + .1, y0 + .03, co - .8), (x1 - .1, y1 - .03, co + .06 * (x0 < -1)), forro)
        for osso, s in (("saia_r", -1), ("saia_l", 1)):
            a, b = sorted((s * m, s * (m - .9)))
            c("calca", osso, (a, y0 + .06, -fr + .6), (b, y1 - .06, co - .6), forro)

    def F(x, y, z, comp, larg, yaw, incl, cor, sem, ang=0):
        osso = "saia_r" if x < 0 else "saia_l"
        c("calca", osso, (x - larg / 2, y - comp, z - .3), (x + larg / 2, y, z + .3), lamina(cor, sem), [incl, yaw, ang], [x, y, z])

    def flanco(s, x, y, z, comp, larg, ang, cor, sem):
        folha(A, "calca", "saia_r" if s < 0 else "saia_l", (s * x, y, z), comp, larg, s * ang, 0, cor, sem, True)
    for s in (-1, 1):
        o = s > 0
        # fileira de baixo (ponta a uns 2 do chão)
        F(s * 3.9, 9.0, -5.1, 8.0, 7.0, 0, -21, "oliva", 1 + o, s * 14)
        F(s * 7.0, 9.0, -3.0, 8.4, 6.8, s * 50, -23, "media", 3 + o, s * 14)
        F(s * 4.2, 9.0, 5.2, 8.2, 7.2, 0, 21, "oliva", 7 + o, s * 16)
        flanco(s, 6.9, 8.6, 1.0, 8.4, 7.4, 36, "oliva", 5 + o)
        # fileira do meio
        F(s * 5.4, 11.6, -3.1, 9.0, 6.6, s * 42, -22, "escura", 9 + o, s * 16)
        F(s * 5.0, 11.6, 3.5, 9.0, 6.8, -s * 42, 22, "escura", 13 + o, s * 18)
        # fileira de cima
        F(s * 2.4, 13.0, -3.4, 7.6, 5.4, s * 12, -18, "media", 15 + o, s * 12)
        flanco(s, 4.8, 13.0, .2, 8.8, 6.6, 36, "media", 17 + o)
        F(s * 2.4, 13.0, 3.35, 8.2, 6.0, -s * 12, 19, "media", 19 + o, s * 10)
    F(.1, 11.4, -4.4, 9.4, 6.8, 0, -20, "media", 23)
    F(.15, 11.4, 4.5, 9.4, 7.0, 0, 20, "media", 24)
    # raízes que saem de baixo das folhas e se abrem no chão
    for pts in ([(-1.8, 5.2, -7.0), (-3.2, 1.6, -8.4), (-5.8, .65, -8.8)],
                [(2.0, 4.4, -7.2), (3.6, 1.2, -8.8), (2.4, .65, -9.4)],
                [(-6.6, 5.0, -4.2), (-8.6, 1.4, -5.4), (-10.2, .65, -7.6)],
                [(6.6, 4.8, -4.0), (9.0, 1.2, -4.4), (10.0, .65, -6.8)],
                [(-7.6, 5.0, 1.8), (-9.0, 1.4, 1.0), (-10.6, .65, 3.6)],
                [(7.6, 5.2, 1.6), (8.8, 1.5, 4.2), (10.6, .65, 3.6)],
                [(-2.8, 5.0, 7.0), (-5.0, 1.2, 8.6), (-7.8, .65, 8.2)],
                [(2.2, 4.6, 7.2), (2.0, 1.2, 8.8), (5.6, .65, 9.0)]):
        cadeia(A, "calca", "saia_r" if pts[0][0] < 0 else "saia_l", pts, 1.25, F2, .84)

    # ---- botas: troncos
    p("bota", "rightLeg", (-4.4, .1, -2.6), (-.3, 6.4, 2.6), casca(CASCA, 15, .08))
    p("bota", "rightLeg", (-4.6, 5.6, -2.75), (-.26, 6.6, 2.75), casca(CASCA2, 16, .3))
    descola(A)
