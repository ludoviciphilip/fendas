"""Ópera da Tempestade, corte feminino (folha_bardos.jpg, 3): vestido preto longo com fenda, corpete com raios de prata, gola alta,
meia máscara, mangas em sino forradas de violeta e fitas violeta que flutuam atrás."""
import math
from bardos_kit import *


def busto(x, y):
    a = abs(x)
    topo = 20.2 + min(a, 2.6) * .7
    if y > topo: return ""
    if y > topo - .55: return hexc(PRC)


def corpete(x, y):
    a = abs(x)
    r = raio(a, y, [(3.9, 20.0), (2.4, 18.6), (3.0, 18.0), (1.2, 16.6), (1.8, 16.0), (.4, 14.4)], .3)
    if r: return r
    if a < .35 and 14.0 < y < 19.5: return hexc(PR)
    if trilho(a, y, [(4.4, 16.4), (3.0, 14.8), (3.4, 14.4), (2.2, 13.2)], .24): return hexc(PRE)
    if a < 1.1 - (y - 13.0) * .25: return hexc(VI)


def saia_tinta(lado, s, y, meia):
    a = abs(s)
    if lado == "f":                                       # fenda na perna direita, com a beira de prata
        larg = max(0, 10.2 - y) * .34
        d = -s - (1.1 + (10.2 - y) * .1)
        if y < 10.2 and abs(d) < larg / 2: return None
        if y < 10.6 and abs(d) < larg / 2 + .45: return hexc(PR)
        if a < 1.5 - (13 - y) * .06 and s > -.4: return violeta("north", int((s + 8) * 2), int((13 - y) * 2), 9, 9)
    if y < .8 + onda(s, 2.4, 1.3) - .55 and y < 1.5: return None          # barra em pontas
    b = barra_raios(s, y, .6)
    if b: return b
    if a > meia - .45: return hexc(VI)
    if y > 4.6:                                           # raios finos descendo pelos quadris
        for x0 in (3.3, -3.3):
            if trilho(s, y, [(x0, 12.4), (x0 * 1.18, 10.4), (x0 * .98, 10.0), (x0 * 1.34, 7.8), (x0 * 1.14, 7.4), (x0 * 1.45, 5.2)], .2): return hexc(PRE)
    k = (s + 40) % 2.6
    return hexc(PT2) if k < .7 else hexc(PTC) if k > 2.15 else hexc(PT)


def manga(f, u, v, W, H):
    if f == "down": return hexc(VIE)
    y = 19.4 - (v + .5) / PPU
    if y < 14.9: return hexc(PRC) if y < 14.4 else hexc(PRE)
    if f != "up" and abs(y - (16.2 + onda(u / PPU, 2.6, 1.2))) < .3: return (hexc(RA), True)
    if y < 15.6 and f != "up": return hexc(VI)
    return preto()(f, u, v, W, H)


def monta(A):
    c, p = A.caixa, A.par
    mascara(A)
    # tiara fina atrás da asa, para o elmo ter costas
    c("elmo", "head", (-5.0, 31.6, -5.1), (5.0, 32.4, -4.75), prata)
    p("elmo", "head", (-5.05, 31.65, -4.75), (-4.75, 32.35, 4.9), prata)
    c("elmo", "head", (-5.0, 31.6, 4.75), (5.0, 32.4, 5.05), prata)
    c("elmo", "head", (-.6, 32.2, -5.15), (.6, 33.5, -4.8), lambda f, u, v, W, H: (hexc(RA), True) if f == "north" and v > 0 else prata(f, u, v, W, H))

    # ---- peito
    c("peito", "body", (-4.3, 19.0, -2.32), (4.3, 24.3, 2.32), lambda f, u, v, W, H: hexc(PTC) if (u + v) % 4 == 0 else hexc("221b2e"))
    c("peito", "body", (-4.45, 12.8, -2.6), (4.45, 20.2, 2.6), mundo(-4.45, 4.45, 12.8, 20.2, preto(), corpete, ("north", "south")))
    p("peito", "body", (-4.3, 18.6, -3.5), (-.1, 22.4, -2.5), por(mundo(-4.3, -.1, 18.6, 22.4, preto(), lambda x, y: busto(x, y) or corpete(x, y), ("north",)), up=lambda *a: None))
    c("peito", "body", (-4.6, 12.5, -2.8), (4.6, 13.5, 2.8), por(preto(PT2), north=desenho(["aaaaaaaaaaaaaaaaaa", "bbbbbbbbbbbbbbbbbb"], {"a": PR, "b": VIE})))
    c("peito", "body", (-.9, 12.2, -3.15), (.9, 13.9, -2.75), lambda f, u, v, W, H: (hexc(RA), True) if 0 < u < W - 1 and 0 < v < H - 1 else hexc(PRC))
    gola(A)
    fitas(A)
    # ombros em bico e mangas: justas até o cotovelo, sino forrado de violeta no punho
    p("peito", "rightArm", (-8.8, 22.2, -2.75), (-4.1, 24.6, 2.75), lambda f, u, v, W, H: hexc(PR) if v == H - 1 and f not in ("up", "down") else preto()(f, u, v, W, H))
    p("peito", "rightArm", (-9.5, 23.6, -2.2), (-7.4, 24.9, 2.2), violeta, [0, 0, 22], [-7.4, 23.8, 0])
    p("peito", "rightArm", (-8.33, 18.8, -2.33), (-3.7, 23.0, 2.33), mundo(-8.33, -3.7, 18.8, 23.0, preto(), lambda x, y: raio(x, y, [(-7.4, 23.0), (-6.0, 21.4), (-6.6, 20.9), (-5.2, 19.0)], .28)))
    p("peito", "rightArm", (-8.85, 14.0, -2.75), (-3.75, 19.4, 2.75), manga)
    p("peito", "rightArm", (-9.45, 13.2, -2.45), (-8.1, 16.4, 2.45), violeta, [0, 0, -10], [-8.6, 16.4, 0])

    # ---- calça: meia preta e o sino do vestido
    p("calca", "rightLeg", (-4.2, .4, -2.3), (.16, 12.3, 2.3), preto(PT2, False))
    c("calca", "body", (-4.6, 11.6, -2.75), (4.6, 12.9, 2.75), preto())
    cone(A, "calca", (4.7, 2.9, 2.85), (7.9, 5.4, 6.4), saia_tinta, 12.9, .2)
    # cauda violeta: três línguas de pano que se arrastam atrás
    def lingua(cor, sem):
        def t(f, u, v, W, H):
            if f == "down": return None
            k = v / max(1, H - 1)
            if f == "up":
                if k < .5 and (u + v + sem) % 5 == 0: return None
                return hexc(VIC) if u in (0, W - 1) else hexc(cor)
            return hexc(VIE)
        return t
    for i, (x, w, z1) in enumerate(((-4.6, 3.6, 8.6), (0, 4.4, 9.0), (4.6, 3.6, 8.4))):
        c("calca", "cauda", (x - w / 2, .2 + i * .05, 5.2), (x + w / 2, .7 + i * .05, z1), lingua(VI, i))

    # ---- botas de salto
    p("bota", "rightLeg", (-4.35, .2, -2.55), (-.3, 6.0, 2.55), preto(PT, False))
    p("bota", "rightLeg", (-4.45, 5.4, -2.65), (-.25, 6.2, 2.65), prata)
    p("bota", "rightLeg", (-4.3, 0, -3.3), (-.4, 1.6, 2.6), preto(PT2, False))
    p("bota", "rightLeg", (-3.0, 2.2, -2.85), (-1.5, 4.6, -2.5), mundo(-3.0, -1.5, 2.2, 4.6, preto(), lambda x, y: raio(x, y, [(-1.7, 4.6), (-2.7, 3.3), (-2.0, 3.3), (-2.8, 2.2)], .3)))
    descola(A)
