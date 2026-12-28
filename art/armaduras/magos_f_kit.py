"""O que os três cortes femininos dos trajes de mago têm em comum: busto, cintura, mangas em sino e a saia de baile.
A pele nunca é pintada: o decote é renda da cor do vestido."""
from magos_kit import *
from bruxa_pantano_f import renda, dente


def busto(A, renda_cor, corpo_cor, enfeite=None):
    """renda no colo, corpete justo e o busto um pouco saliente"""
    A.caixa("peito", "body", (-4.35, 19.6, -2.35), (4.35, 24.3, 2.35), renda(renda_cor, 2, False))
    c = hexc(corpo_cor)
    def corpete(f, s, y):
        if f == "up": return tom(c, .1)
        if f == "down": return tom(c, -.4)
        if f in ("north", "south") and 2.5 < abs(s) < 3.2: return tom(c, -.3)        # barbatanas: a cintura fina é contraste
        q = enfeite(f, s, y) if enfeite and f == "north" else None
        if q: return q
        return tom(c, -.22) if abs(s) > 3.2 else tom(c, .08 if y > 18.5 else -.04)
    bloco(A, "peito", "body", (-4.45, 13.4, -2.55), (4.45, 20.2, 2.55), corpete)
    def colo(f, s, y):
        if f == "up": return tom(c, .1)
        if f == "north":
            v = (y - 19.4) * .75                                                     # decote em V, de renda
            if abs(s) < v: return hexc("241c30") if int((s + 40) * 2 + y * 2) % 3 else tom(c, -.3)
            if abs(s) < v + .55: return tom(c, .24)
        q = enfeite(f, s, y) if enfeite and f == "north" else None
        return q or tom(c, .05 if y > 20.6 else -.2)
    bloco(A, "peito", "body", (-4.5, 18.6, -3.3), (4.5, 22.2, -2.4), colo)


def cintura(A, faixa, debrum):
    bloco(A, "peito", "body", (-4.7, 12.7, -2.9), (4.7, 14.0, 2.9), faixa)
    bloco(A, "peito", "body", (-4.8, 13.8, -3.0), (4.8, 14.45, 3.0), debrum)


def babado(h, y0, sem):
    c = hexc(h)
    def t(f, s, y):
        if f == "up": return tom(c, .14)
        if f == "down": return tom(c, -.35)
        k = ((s + 40 + sem * .4) / 1.4) % 1
        if y < y0 + .9 * abs(k - .5): return None
        if y < y0 + .9: return tom(c, .22)
        return tom(c, -.25 if k < .2 else .06)
    return t


def mangas_sino(A, justo, sino, punho):
    """justa em cima, abrindo em sino do cotovelo ao pulso"""
    dois(A, "peito", "rightArm", (-8.3, 17.6, -2.3), (-3.7, 24.3, 2.3), justo)
    dois(A, "peito", "rightArm", (-8.75, 15.9, -2.75), (-3.72, 18.3, 2.75), sino)
    dois(A, "peito", "rightArm", (-9.4, 13.9, -3.2), (-3.75, 16.4, 3.2), sino)
    dois(A, "peito", "rightArm", (-9.55, 13.4, -3.35), (-3.65, 14.25, 3.35), punho)


def saia_baile(A, andares, tampo):
    """andares = [(topo, base, y1, y0, tinta)]; o degrau de baixo entra sob o de cima, com tampo para não se ver por dentro"""
    for topo, base, y1, y0, tinta in andares:
        cone(A, "calca", topo, base, tinta, y1, y0)
    for (_, (x, f, t), _, y0, _) in andares[:-1]:
        y = y0 + 1.1
        for osso, a, b in (("saia_r", -x, .2), ("saia_l", -.2, x)):
            tinta = lambda face, u, v, W, H: hexc(tampo) if face == "up" else None
            e = .06 * (osso == "saia_l")
            A.caixa("calca", osso, (a, y - .15, -f), (b, y + e, -f + 2.6), tinta)
            A.caixa("calca", osso, (a, y - .13, t - 2.6), (b, y + .02 + e, t), tinta)
