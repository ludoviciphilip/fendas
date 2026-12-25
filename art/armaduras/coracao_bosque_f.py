"""Coração do Bosque, corte feminino: galhada com musgo, coração de âmbar numa gaiola de raízes, galhos abrindo nos ombros,
saia de folhas gigantes em três camadas e raízes que se arrastam no chão. O masculino usa os ajudantes daqui."""
import math
from kit import *
from vidraca_f import descola, vara

CASCA, CASCA2, CASCAC, VEIO = "4a3625", "2b1f16", "6e5436", "17100b"
MUSGO, MUSGO2 = "4d5a26", "34401c"
FOLHAS = {  # (borda, sombra, meio, luz, nervura)
    "escura": ("080f07", "172a14", "213819", "2b4621", "486334"),
    "media": ("0b1308", "233b19", "314d20", "3f5e29", "5d7c38"),
    "oliva": ("10160a", "354215", "47561c", "5b6b25", "7e8a38"),
}


def casca(tom_=CASCA, sem=0, musgo=.0):
    c = hexc(tom_)
    def t(f, u, v, W, H):
        if musgo and (f == "up" or acaso("m", sem, u // 2, v // 3, f) < musgo):
            return hexc(MUSGO) if acaso(sem, u, v // 2) < .6 else hexc(MUSGO2)
        r = acaso("k", sem, f, u, v // 4)
        base = tom(c, .10) if r > .72 else tom(c, -.28) if r < .22 else c
        if f == "up": return tom(c, .16)
        if f == "down": return tom(c, -.4)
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
        larg = (.42 + 1.75 * t) if t < .33 else 1.0 if t < .48 else max(0., 1 - ((t - .48) / .52) ** 1.5)
        meia = larg * W / 2 - (1 if (v + sem) % 4 == 0 and t > .2 else 0)
        return abs(u + .5 - W / 2) <= max(meia, .55 if t > .9 else 0)

    def t_(f, u, v, W, H):
        if f not in faces: return None
        if not dentro(u, v, W, H): return None
        if not all(dentro(u + a, v + b, W, H) for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1))): return borda
        m = u + .5 - W / 2
        if v < H * .14: return somb                              # sombra da folha de cima
        if m < 0 and not dentro(u - 2, v, W, H): return luz
        if abs(m) < .6 and .14 < v / H < .86: return nerv
        k = (v + int(abs(m) * .9) + sem) % 6
        if k == 0 and abs(m) < W * .36: return somb
        if v > H * .78: return somb
        c = meio
        return c if m < 0 else tom(c, -.14)
    return t_


def folha(A, peca, osso, base, comp, larg, ang, inclina, cor, sem=0, lado=False):
    """folha pendurada pelo topo em `base`; ang>0 leva a ponta para +x; inclina<0 leva a ponta para a frente.
    `lado` = placa virada para o lado (flancos da saia)"""
    x, y, z = base
    if lado:
        A.caixa(peca, osso, (x - .12, y - comp, z - larg / 2), (x + .12, y, z + larg / 2), lamina(cor, sem, ("east", "west")), [0, 0, ang], [x, y, z])
    else:
        A.caixa(peca, osso, (x - larg / 2, y - comp, z - .12), (x + larg / 2, y, z + .12), lamina(cor, sem), [inclina, 0, ang], [x, y, z])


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
    pts = [(0, -4.3), (-3.8, .0), (-3.6, 2.7), (-1.9, 3.6), (0, 2.2)]
    for s in (1, -1):
        L = [(x + s * a * k, cy + b * k, z - .3 - .04 * i) for i, (a, b) in enumerate(pts)]
        for i, (a, b) in enumerate(zip(L, L[1:])):
            cadeia(A, "peito", "body", [a, b], 1.05 - .05 * i + (.02 if s > 0 else 0), raizc if i in (1, 2) else raiz)


def monta(A):
    c, p = A.caixa, A.par

    # ---- elmo: aro de raízes, galhos com musgo e a galhada
    aro = casca(CASCA, 7, .3)
    c("elmo", "head", (-5.3, 30.9, -5.45), (5.3, 32.1, -4.9), aro)
    p("elmo", "head", (-5.45, 30.95, -5.1), (-4.85, 32.05, 4.9), aro)
    c("elmo", "head", (-5.3, 30.85, 4.85), (5.3, 32.15, 5.4), aro)
    c("elmo", "head", (-4.9, 32.3, -4.9), (4.9, 32.75, 4.9), desenho(["  kk   kk ", " k  kkk  k", "k  k   k  ", " kk  k  kk", "  k kk k  ", "kk   k  kk", "  kkk  k  "],
                                                                     {"k": CASCA}))
    # o V de raízes que desce pela testa
    cadeia(A, "elmo", "head", [(-4.4, 32.0, -5.5), (0, 29.0, -5.6)], 1.0, raiz, .85, True)
    verde = casca(MUSGO, 9, .65)
    cadeia(A, "elmo", "head", [(-3.4, 31.6, -5.3), (-4.4, 34.4, -5.6), (-3.6, 35.8, -5.5)], .8, verde, .85, True)
    cadeia(A, "elmo", "head", [(-5.2, 31.4, -2.4), (-7.0, 34.6, -3.6)], .8, verde, .85, True)
    cadeia(A, "elmo", "head", [(0, 31.7, -5.4), (.4, 34.2, -5.6), (-.6, 36.0, -5.5)], .85, verde, .85)
    # galhada: sai das têmporas, abre e volta para cima
    chifre = casca("7a5c3a", 11)
    cadeia(A, "elmo", "head", [(-4.9, 31.4, .3), (-8.4, 33.4, .1), (-9.4, 37.2, -.1), (-7.4, 40.4, -.3)], 1.55, chifre, .83, True)
    cadeia(A, "elmo", "head", [(-8.2, 33.3, .2), (-11.4, 34.0, -.5), (-12.0, 36.0, -.8)], .9, chifre, .75, True)
    cadeia(A, "elmo", "head", [(-9.2, 36.2, 0), (-6.2, 38.0, -.7)], .9, chifre, .75, True)

    # ---- peito: tronco de raízes, coração, galhos dos ombros
    def tronco(f, u, v, W, H):
        """casca escura com raízes grossas que sobem em V até o coração"""
        if f == "up": return hexc(CASCA)
        if f == "down": return hexc(VEIO)
        m = abs(u - (W - 1) / 2)
        for k0, k in ((3, 1.5), (9, 1.2), (15, .9)):
            d = v - (k0 + 7 - m * k)
            if 0 <= d < 1: return hexc(CASCAC)
            if 1 <= d < 2: return hexc(CASCA)
            if 2 <= d < 3: return hexc(VEIO)
        return hexc("2f2115") if (u + v // 5) % 4 else hexc("261a10")
    c("peito", "body", (-4.35, 12.8, -2.45), (4.35, 21.0, 2.45), tronco)

    def cipo(f, u, v, W, H):
        """renda escura fechada com o cipó em espiral; poucos furos, pequenos"""
        if f == "down": return None
        if f == "up": return hexc(CASCA)
        k = (v + u + (0 if f in ("north", "south") else 4)) % 9
        if k == 0: return hexc(CASCAC)
        if k == 1: return hexc(CASCA)
        if u % 4 == 2 and v % 4 == 2 and 3 < v < H - 3: return None
        return hexc("564231") if k < 6 else hexc("483626")
    c("peito", "body", (-4.35, 20.7, -2.38), (4.35, 24.3, 2.38), cipo)
    coracao(A, 19.9, -3.45, .82)
    cadeia(A, "peito", "body", [(-.4, 16.4, -3.2), (-4.6, 12.6, -2.6)], 1.2, raiz, .9, True)
    cadeia(A, "peito", "body", [(-4.2, 17.8, -2.8), (.6, 12.2, -3.2)], .9, raiz2, .9, True)
    for y, e, tinta in ((13.4, 1.0, raiz), (12.0, 1.2, raiz2)):
        c("peito", "body", (-4.75, y - e / 2, -3.0), (4.75, y + e / 2, -2.4), tinta, [0, 0, 4 if e > 1 else -5])
    c("peito", "body", (-4.7, 12.2, 2.4), (4.7, 13.4, 2.95), raiz2, [0, 0, 5])
    # galhos: sobem do esterno por cima dos ombros
    cadeia(A, "peito", "body", [(-2.6, 22.2, -3.0), (-6.4, 25.4, -2.6), (-11.8, 28.0, -1.6)], 2.0, raizm, .75, True)
    cadeia(A, "peito", "body", [(-5.4, 24.4, -2.6), (-6.4, 27.8, -2.4), (-8.6, 30.0, -2.4)], 1.35, raiz, .75, True)
    cadeia(A, "peito", "body", [(-8.0, 26.0, -2.2), (-12.8, 24.4, -2.0)], 1.15, raiz2, .75, True)
    cadeia(A, "peito", "body", [(-3.4, 22.4, 2.8), (-9.8, 28.2, 2.4)], 1.6, raiz, .75, True)
    # cipós que se enrolam no braço, com a pele à mostra
    p("peito", "rightArm", (-8.35, 14.0, -2.32), (-3.7, 24.3, 2.32), cipo)
    p("peito", "rightArm", (-8.5, 13.4, -2.45), (-3.72, 14.6, 2.45), raiz2)

    # ---- calça: saia de folhas sobre um forro escuro, da cintura ao chão
    p("calca", "rightLeg", (-4.25, .4, -2.32), (.16, 12.3, 2.32), liso("1f170f", False))
    c("calca", "body", (-4.6, 11.2, -2.75), (4.6, 12.9, 2.75), casca(CASCA2, 13))

    def forro(f, u, v, W, H):
        if f == "down": return None
        k = (u + v // 2) % 6
        cor = hexc("1b2a14") if k < 3 else hexc("223519") if k < 5 else hexc("101a0c")
        if f != "up" and v >= H - 2 and (u % 4 == 0): return None
        return cor
    for i, (y1, y0, m, fr, co) in enumerate(((12.6, 8.6, 4.7, 2.95, 3.1), (8.8, 4.6, 5.9, 3.3, 3.6), (4.8, .3, 7.4, 3.7, 4.3))):
        for osso, x0, x1 in (("saia_r", -m, .6), ("saia_l", -.6, m)):
            c("calca", osso, (x0, y0, -fr - .03 * (x0 < -1)), (x1, y1, -fr + .8), forro)
            c("calca", osso, (x0 + .1, y0 + .03, co - .8), (x1 - .1, y1 - .03, co + .06 * (x0 < -1)), forro)
        for osso, s in (("saia_r", -1), ("saia_l", 1)):
            a, b = sorted((s * m, s * (m - .9)))
            c("calca", osso, (a, y0 + .06, -fr + .6), (b, y1 - .06, co - .6), forro)

    def F(x, y, z, comp, larg, ang, incl, cor, sem):
        folha(A, "calca", "saia_r" if x < 0 else "saia_l", (x, y, z), comp, larg, ang, incl, cor, sem)
    # frente: a camada de baixo abre mais; cada folha se sobrepõe à de baixo
    F(-7.6, 5.6, -3.8, 6.2, 5.6, -36, -17, "escura", 1); F(7.7, 5.8, -3.85, 6.4, 5.6, 36, -17, "escura", 2)
    F(-3.2, 5.8, -4.2, 6.0, 5.8, -10, -16, "oliva", 3); F(3.3, 6.0, -4.25, 6.2, 5.8, 12, -16, "oliva", 9)
    F(-5.0, 9.6, -3.6, 7.0, 6.0, -30, -14, "media", 4); F(5.2, 9.4, -3.65, 7.0, 6.0, 30, -14, "media", 5)
    F(-3.6, 12.6, -3.2, 6.4, 5.0, -26, -13, "escura", 6); F(3.6, 12.7, -3.25, 6.4, 5.0, 26, -13, "escura", 7)
    F(-.2, 12.9, -3.45, 9.4, 7.0, -2, -12, "media", 8)
    # costas
    F(-6.6, 6.2, 4.4, 6.4, 6.4, -30, 20, "media", 11); F(6.6, 6.2, 4.45, 6.4, 6.4, 30, 20, "escura", 12); F(.2, 6.8, 4.6, 6.6, 6.6, 0, 18, "oliva", 13)
    F(-3.4, 10.4, 3.8, 7.4, 6.6, -20, 16, "escura", 14); F(3.4, 10.2, 3.85, 7.4, 6.6, 20, 16, "media", 15)
    F(.0, 13.0, 3.2, 7.4, 6.8, 0, 14, "media", 16)
    # flancos
    for s, osso in ((-1, "saia_r"), (1, "saia_l")):
        for x, y, z, comp, larg, ang, cor, sem in ((4.85, 12.7, -.2, 6.6, 5.6, 34, "media", 21), (6.0, 9.2, 1.0, 6.6, 5.8, 40, "escura", 23),
                                                    (7.4, 6.0, -.6, 6.0, 6.2, 42, "media", 25)):
            folha(A, "calca", osso, (s * x, y, z), comp, larg, s * ang, 0, cor, sem + (s > 0), True)
    # raízes que descem por fora das folhas e se arrastam no chão
    for pts, e in (([(-2.6, 7.0, -4.6), (-4.2, 1.8, -6.4), (-6.0, 1.15, -7.6)], 1.5),
                   ([(2.2, 6.0, -4.7), (2.8, 1.8, -6.4), (4.4, 1.15, -8.0)], 1.45),
                   ([(-5.4, 5.6, -2.2), (-8.2, 1.3, -3.8), (-10.2, 1.15, -4.8)], 1.4),
                   ([(5.4, 6.0, -1.4), (8.2, 1.3, -3.6), (10.2, 1.15, -3.6)], 1.4),
                   ([(-5.4, 4.4, 2.6), (-9.0, 1.15, 4.4)], 1.3), ([(5.4, 4.2, 2.8), (8.8, 1.15, 5.6)], 1.3),
                   ):
        cadeia(A, "calca", "saia_r" if pts[0][0] < 0 else "saia_l", pts, e * 1.12, raizs, .82)

    # ---- botas: pernas de tronco com dedos de raiz
    p("bota", "rightLeg", (-4.4, .1, -2.6), (-.3, 6.4, 2.6), casca(CASCA, 15, .08))
    p("bota", "rightLeg", (-4.6, 5.6, -2.75), (-.26, 6.6, 2.75), casca(CASCA2, 16, .3))
    p("bota", "rightLeg", (-4.5, 0, -3.8), (-.34, 1.3, 2.7), raiz2)
    descola(A)
