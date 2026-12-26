"""Ópera da Tempestade, corte feminino (folha_bardos.jpg, 3): vestido preto longo com fenda, corpete com raios de prata, gola alta,
meia máscara, mangas em sino forradas de violeta e fitas violeta que flutuam atrás."""
import math
import numpy as np
import kit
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
    if a < 1.1 - (y - 13.0) * .25: return hexc(VIE)


CHANFRO = .48          # parte de cada lado do octógono que é pano reto; o resto é a quina em diagonal
ANDARES = ((12.9, 6.0, 4.7, 6.5, 2.9, 4.25), (6.4, .15, 6.45, 9.7, 4.2, 7.3))   # y de cima e de baixo, meia-largura, meia-profundidade


def saia_cor(andar, quina, x, y, z):
    """pintada pela posição no mundo: continua de um pano ao outro"""
    th = math.atan2(x, -z)
    s = th * 8.0
    if andar == 1 and y < .15 + onda(s, 2.8, 1.1): return None                        # barra em pontas
    if z < -1.0:
        meio = -(1.5 + max(0, 10.4 - y) * .16)                                        # fenda na perna direita
        meia = max(0, 10.4 - y) * .2
        d = x - meio
        if y < 10.4 and abs(d) < meia: return None
        if y < 10.9:
            if abs(d) < meia + .45: return hexc(PRC)
            if -meia - 1.5 < d < 0: return hexc(VI) if d < -meia - 1.0 else hexc(VIE)  # o forro virado
        frente = 1.3 + (12.9 - y) * .12                                                # pano central com fio de prata
        if x > meio and abs(x) < 3.6:
            if abs(x - frente) < .25: return hexc(PRE)
            if abs(x) < frente and y < 3.4 - abs(x) * .9: return hexc(VIE)
    if andar == 1:
        for graus in (48, -62, 118, -118, 165, -165):
            q = raio_barra(s - math.radians(graus) * 8.0, y, .9, .85)
            if q: return q
        if y < .15 + onda(s, 2.8, 1.1) + .45: return hexc(PR)
    if quina: return hexc(PTC) if y > 1.5 else hexc("1a1622")                          # as quinas pegam mais luz
    k = (s + 40) % 3.2
    return hexc(PT2) if k < .9 else hexc("18141f") if k > 2.5 else hexc(PT)


def sino8(A, andar):
    """um andar do sino: frente e costas (cada uma em duas metades), flancos e quatro quinas em diagonal"""
    y1, y0, w1, w0, d1, d0 = ANDARES[andar]
    c = CHANFRO
    lerp = lambda a, b, y: a + (b - a) * (y1 - y) / (y1 - y0)
    Wd = lambda y: lerp(w1, w0, y)
    D = lambda y: lerp(d1, d0, y)
    wm, dm = (w1 + w0) / 2, (d1 + d0) / 2
    fi = math.degrees(math.atan2(dm, wm))
    panos = []                                     # (lado, azimute, meio(y), meia(y), afastamento(y), quina)
    for s in (-1, 1):
        panos += [(s, 0.0, lambda y, s=s: (s * c * Wd(y) / 2, -D(y)), lambda y: c * Wd(y) / 2, D, False),
                  (s, 180.0, lambda y, s=s: (s * c * Wd(y) / 2, D(y)), lambda y: c * Wd(y) / 2, D, False),
                  (s, s * 90.0, lambda y, s=s: (s * Wd(y), 0.0), lambda y: c * D(y), Wd, False)]
        for tras in (1, -1):
            def meio(y, s=s, tras=tras): return (s * (1 + c) / 2 * Wd(y), -tras * (1 + c) / 2 * D(y))
            def meia(y): return (1 - c) / 2 * math.hypot(Wd(y), D(y))
            def longe(y): return (1 + c) * Wd(y) * D(y) / math.hypot(Wd(y), D(y))
            panos.append((s, s * (fi if tras > 0 else 180 - fi), meio, meia, longe, True))
    for k, (s, az, meio, meia, longe, quina) in enumerate(panos):
        tau = math.atan2(longe(y0) - longe(y1), y1 - y0)
        alt = (y1 - y0) / math.cos(tau)
        L = max(meia(y1), meia(y0)) + .3
        x, z = meio(y1); giro = [-math.degrees(tau), az, 0]; pivo = [round(x, 3), y1, round(z, 3)]
        a, b = -L, L
        reto = az in (0.0, 180.0)
        if reto:
            m = max(meia(y1), meia(y0)); pivo[0] = round(s * m, 3); a, b = -m - .3, m + .3
        a0 = tuple(round(v + .006 * k, 3) for v in (pivo[0] + a, y1 - alt, pivo[2] - .12))
        a1 = tuple(round(v + .006 * k, 3) for v in (pivo[0] + b, y1, pivo[2] + .12))
        tang = (math.cos(math.radians(az)), math.sin(math.radians(az)))
        M, P = kit._rot(-giro[0], -giro[1], giro[2]), np.array(pivo, float)

        def t(f, u, v, W, H, a0=a0, a1=a1, M=M, P=P, meio=meio, meia=meia, tang=tang, s=s, reto=reto, quina=quina):
            if f not in ("north", "south"): return None
            lx = a0[0] + (u + .5) / W * (a1[0] - a0[0]) if f == "south" else a1[0] - (u + .5) / W * (a1[0] - a0[0])
            ly = a1[1] - (v + .5) / H * (a1[1] - a0[1])
            x, y, z = (float(q) for q in M @ (np.array((lx, ly, (a0[2] + a1[2]) / 2)) - P) + P)
            mx, mz = meio(y)
            if abs((x - mx) * tang[0] + (z - mz) * tang[1]) > meia(y) + .3: return None
            if reto and x * s < -.12: return None
            q = saia_cor(andar, quina, x, y, z)
            if q is None or f == "north": return q
            return hexc(VIE) if int((x + z + 40) * PPU) % 5 else hexc(VI)              # o forro violeta
        A.caixa("calca", "saia_r" if s < 0 else "saia_l", a0, a1, t, giro, pivo)


def manga(f, u, v, W, H):
    if f == "down": return hexc(VIE)
    y = 19.4 - (v + .5) / PPU
    if y < 14.9: return hexc(PRC) if y < 14.4 else hexc(PRE)
    if f != "up" and abs(y - (16.2 + onda(u / PPU, 2.6, 1.2))) < .3: return hexc(PR)
    if y < 15.6 and f != "up": return hexc(VI)
    return preto()(f, u, v, W, H)


def monta(A):
    c, p = A.caixa, A.par
    mascara(A)
    # tira fina e escura atrás da asa, para o elmo ter costas (tira clara e larga lia como chapéu)
    p("elmo", "head", (-5.05, 31.5, -4.75), (-4.8, 32.0, 4.9), preto(PT2, False))
    c("elmo", "head", (-5.0, 31.5, 4.75), (5.0, 32.0, 5.05), preto(PT2, False))
    c("elmo", "head", (-4.9, 31.6, -4.9), (1.0, 32.0, -4.75), preto(PT2, False))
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
    p("peito", "rightArm", (-9.5, 23.6, -2.2), (-7.4, 24.9, 2.2), lambda f, u, v, W, H: hexc(PR) if v == 0 or f == "up" and u in (0, W - 1) else preto()(f, u, v, W, H), [0, 0, 22], [-7.4, 23.8, 0])
    p("peito", "rightArm", (-8.33, 18.8, -2.33), (-3.7, 23.0, 2.33), mundo(-8.33, -3.7, 18.8, 23.0, preto(), lambda x, y: raio(x, y, [(-7.4, 23.0), (-6.0, 21.4), (-6.6, 20.9), (-5.2, 19.0)], .28)))
    p("peito", "rightArm", (-8.85, 14.0, -2.75), (-3.75, 19.4, 2.75), manga)
    p("peito", "rightArm", (-9.45, 13.2, -2.45), (-8.1, 16.4, 2.45), violeta, [0, 0, -10], [-8.6, 16.4, 0])

    # ---- calça: meia preta e o sino do vestido
    p("calca", "rightLeg", (-4.2, .4, -2.3), (.16, 12.3, 2.3), preto(PT2, False))
    c("calca", "body", (-4.6, 11.6, -2.75), (4.6, 12.9, 2.75), preto())
    sino8(A, 0)
    sino8(A, 1)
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
        c("calca", "cauda", (x - w / 2, .2 + i * .05, 6.6), (x + w / 2, .7 + i * .05, z1), lingua(VI, i))

    # ---- botas de salto
    p("bota", "rightLeg", (-4.35, .2, -2.55), (-.3, 6.0, 2.55), preto(PT, False))
    p("bota", "rightLeg", (-4.45, 5.4, -2.65), (-.25, 6.2, 2.65), prata)
    p("bota", "rightLeg", (-4.3, 0, -3.3), (-.4, 1.6, 2.6), preto(PT2, False))
    p("bota", "rightLeg", (-3.0, 2.2, -2.85), (-1.5, 4.6, -2.5), mundo(-3.0, -1.5, 2.2, 4.6, preto(), lambda x, y: raio(x, y, [(-1.7, 4.6), (-2.7, 3.3), (-2.0, 3.3), (-2.8, 2.2)], .3)))
    descola(A)
