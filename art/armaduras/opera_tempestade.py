"""Ópera da Tempestade, corte masculino (folha_bardos.jpg, 6): casaca preta longa aberta na frente, lapelas e gola alta com prata,
raios violeta na barra, meia máscara de prata e fitas que flutuam atrás."""
import math
from bardos_kit import *


def peitilho(x, y):
    a = abs(x)
    v = .5 + max(0, y - 14.0) * .27                      # abertura em V: a camisa violeta-escura por baixo
    if a < v:
        if a < .35: return hexc(PR) if int(y * 2) % 3 else hexc(PRE)
        return hexc("2a1c40") if int(y * 2) % 4 else hexc("382650")
    if a < v + .55: return hexc(PRC if y > 21 else PR)
    if a < v + 1.25: return hexc(VIE)
    r = raio(a, y, [(4.4, 21.5), (3.0, 19.6), (3.6, 19.2), (2.2, 16.8), (2.8, 16.4), (1.4, 14.0)], .28)
    if r: return r


def costas(x, y):
    r = raio(abs(x), y, [(3.6, 22.6), (1.4, 20.4), (2.2, 20.0), (0, 17.4)], .3)
    if r: return r
    if abs(x) < .3 and y < 17.4: return hexc(PRE)


def aba(largura_frente):
    """casaca: pano que desce do quadril. s = x (costas) ou z (flanco)"""
    def t(frente, ate):
        def p(f, u, v, W, H, y1=12.6, y0=3.4):
            y = y1 - (v + .5) / H * (y1 - y0)
            s = (u + .5) / PPU
            if y < y0 + .1 + onda(s, 2.6, 1.3) - .2: return None
            q = raio_barra(s - W / PPU / 2, y, y0 + .3, .9 if W > 6 else .7) if W > 3 else None
            if q: return q
            if y < y0 + .1 + onda(s, 2.6, 1.3) + .25: return hexc(PR)
            if frente and f == "north" and (u if ate < 0 else W - 1 - u) < 2: return hexc(PR)
            if u in (0, W - 1): return hexc(PTC)
            return hexc(PT2) if (u + 1) % 5 == 3 else hexc(PTC) if (u + 1) % 5 == 1 else hexc(PT)
        return p
    return t


def monta(A):
    c, p = A.caixa, A.par
    mascara(A)
    c("elmo", "head", (-4.9, 31.6, -4.9), (1.0, 32.0, -4.75), preto(PT2, False))
    p("elmo", "head", (-5.05, 31.65, -4.75), (-4.75, 32.25, 4.9), preto())
    c("elmo", "head", (-5.0, 31.65, 4.75), (5.0, 32.25, 5.05), preto())

    c("peito", "body", (-4.45, 12.6, -2.6), (4.45, 24.3, 2.6), mundo(-4.45, 4.45, 12.6, 24.3, mundo(-4.45, 4.45, 12.6, 24.3, preto(), costas, ("south",)), peitilho, ("north",)))
    p("peito", "body", (-4.3, 19.0, -3.25), (-1.6, 23.0, -2.55), mundo(-4.3, -1.6, 19.0, 23.0, violeta, lambda x, y: "" if x > -3.6 + (23 - y) * .5 else (hexc(PRC) if x > -4.0 + (23 - y) * .5 else None)))
    c("peito", "body", (-4.6, 12.3, -2.8), (4.6, 13.4, 2.8), por(preto(PT2), north=desenho(["bbbbbbbaaaabbbbbbb", "bbbbbbbaccabbbbbbb"], {"a": PR, "b": VIE, "c": RA}, brilho="c")))
    gola(A, 30.4)
    fitas(A)
    p("peito", "rightArm", (-9.0, 22.0, -2.8), (-4.1, 24.6, 2.8), mundo(-9.0, -4.1, 22.0, 24.6, preto(), lambda x, y: hexc(PR) if y < 22.6 else None, ("north", "south")))
    p("peito", "rightArm", (-9.7, 23.6, -2.3), (-7.4, 24.9, 2.3), lambda f, u, v, W, H: hexc(PR) if v == 0 or f == "up" and u in (0, W - 1) else preto()(f, u, v, W, H), [0, 0, 24], [-7.4, 23.8, 0])
    p("peito", "rightArm", (-8.33, 15.6, -2.33), (-3.7, 23.0, 2.33), mundo(-8.33, -3.7, 15.6, 23.0, preto(), lambda x, y: raio(x, y, [(-7.6, 22.2), (-6.0, 20.0), (-6.8, 19.5), (-5.0, 17.0)], .28)))
    p("peito", "rightArm", (-8.75, 14.4, -2.7), (-3.72, 16.6, 2.7), lambda f, u, v, W, H: hexc(PRC) if v == 0 else hexc(PR) if v == H - 1 else violeta(f, u, v, W, H) if f == "down" else preto()(f, u, v, W, H))

    # ---- calça e a casaca até abaixo do joelho (cada aba acompanha a sua perna)
    p("calca", "rightLeg", (-4.2, .4, -2.3), (.16, 12.3, 2.3), preto(PT2, False))
    c("calca", "body", (-4.6, 11.6, -2.75), (4.6, 12.8, 2.75), preto())
    pano = aba(0)
    def so(faces, t):
        return lambda f, u, v, W, H: t(f, u, v, W, H) if f in faces else (hexc(VIE) if f in ("north", "south", "east", "west") else hexc(PTC))
    for osso, s in (("saia_r", -1), ("saia_l", 1)):
        x0, x1 = sorted((s * .05, s * 5.0))
        c("calca", osso, (x0, 3.4, 2.5), (x1, 12.6, 2.95), so(("south",), pano(False, s)), [7, 0, 0], [0, 12.6, 2.6])
        x0, x1 = sorted((s * 4.45, s * 4.9))
        c("calca", osso, (x0, 3.4, -2.6), (x1, 12.6, 2.9), so(("east", "west"), pano(False, s)), [0, 0, s * 7], [s * 4.45, 12.6, 0])
        x0, x1 = sorted((s * 2.3, s * 4.9))             # as frentes da casaca, abertas
        c("calca", osso, (x0, 3.4, -3.05), (x1, 12.6, -2.65), so(("north",), pano(True, s)), [-4, 0, 0], [0, 12.6, -2.7])

    p("bota", "rightLeg", (-4.35, .2, -2.55), (-.3, 6.6, 2.55), preto(PT, False))
    p("bota", "rightLeg", (-4.5, 6.0, -2.7), (-.22, 7.0, 2.7), lambda f, u, v, W, H: hexc(PR) if v == 0 else preto()(f, u, v, W, H))
    p("bota", "rightLeg", (-4.3, 0, -3.3), (-.4, 1.6, 2.6), preto(PT2, False))
    p("bota", "rightLeg", (-3.2, 2.0, -2.85), (-1.4, 5.4, -2.5), mundo(-3.2, -1.4, 2.0, 5.4, prata, lambda x, y: raio(x, y, [(-1.6, 5.4), (-2.8, 3.8), (-2.0, 3.8), (-3.0, 2.0)], .3)))
    descola(A)
