"""Rainha da Lua, corte feminino: a bruxa branca. Chapéu de aba larga caída em três anéis com a ponta dobrada para o
lado, gola e manto de neve em tufos que abre em asas, corpete gelo com faixa azul e saia em sino: anágua pregueada e
painéis soltos em quatro alturas."""
import math
from kit import *
from viuva_lua_f import prata_solida, mundo, descola, flanco, PR, PRE, PRC

BR, BR2, AZG, AZG2, AZF = "edf1f7", "d5dfec", "b7c8e0", "94a9ca", "6d81a6"     # brancos e azuis de gelo
NV, NV2, NVC = "1c2244", "11152d", "2e3765"                                    # fita do chapéu
NEVE = ("e3e9f2", "b9c5d8", "8c9bb6")


def folha(cor=BR, borda=AZG2):
    """painel de pano: luz no alto, contorno de gelo e a barra clara com sombra"""
    c, b = hexc(cor), hexc(borda)
    def t(f, u, v, W, H):
        if f == "up": return tom(c, .2)
        if f == "down": return b
        if H > 3 and v == H - 1: return tom(b, -.15)
        if H > 3 and v == H - 2: return tom(c, .35)
        if W > 2 and u in (0, W - 1): return b
        k = v / max(1, H - 1)
        return tom(c, .2) if k < .25 else c if k < .65 else tuple((2 * x + y) // 3 for x, y in zip(c, b))
    return t


def pelo(y1, sem=0, rasga=2):
    """neve felpuda: tufos irregulares de 2 a 4 px em três tons, com sombra embaixo de cada um e beiras rasgadas"""
    a, b, c = map(hexc, NEVE)
    def tufo(gx, gy):
        melhor = None
        for i in range(gx // 4 - 1, gx // 4 + 2):
            for j in range(gy // 5 - 1, gy // 5 + 2):
                d = abs(gx - (i * 4 + acaso("tx", i, j) * 4)) * 1.3 + abs(gy - (j * 5 + acaso("ty", i, j) * 5)) * .8
                if melhor is None or d < melhor[0]: melhor = (d, i, j)
        return melhor[1], melhor[2]
    def t(f, u, v, W, H):
        if f == "down": return c
        gx = u + sem * 13 + {"north": 0, "south": 37, "east": 71, "west": 113}.get(f, 151)
        gy = v + (int((33 - y1) * PPU) if f != "up" else 0)
        if rasga:
            if f != "up" and H > 3:
                if v >= H - int(acaso("pb", sem, f, u // 2) * (rasga + 1.6)): return None
                if v < int(acaso("pa", sem, f, u // 3) * 1.8): return None
            if W > 4 and H > 3 and u in (0, W - 1) and acaso("pl", sem, f, u, v // 3) > .55: return None
        k = tufo(gx, gy); r = acaso("tt", *k)
        tomk = 0 if r < .5 else 1 if r < .83 else 2
        if tufo(gx, gy + 1) != k: tomk += 1                      # sombra na base do tufo
        elif tufo(gx, gy - 1) != k: tomk -= 1                    # luz no alto
        if f == "up": tomk -= 1
        return (a, b, c)[max(0, min(2, tomk))]
    return t


def anagua(x, y):
    """pregas azul-gelo do meio da frente"""
    k = int(x * PPU + 40) % 6
    return hexc(AZF) if k == 0 else hexc(BR2) if k in (2, 3) else hexc(AZG2) if k == 5 else hexc(AZG)


def corpete(x, y):
    a = abs(x)
    if y > 20.6 + a * 1.9: return ""
    if y > 19.9 + a * 1.9: return hexc(BR)
    if a < .5 and y > 17: return hexc(AZG)


def aba(f, u, v, W, H):
    """aba branca; o avesso é claro, porque é o que mais se vê no jogo"""
    if f == "down": return hexc(AZG) if u in (0, W - 1) or v in (0, H - 1) else hexc(BR2) if (u // 2 + v // 2) % 5 else hexc(AZG)
    if f != "up": return hexc(AZG2) if v else hexc(BR)
    if u in (0, W - 1) or v in (0, H - 1): return hexc(AZG)
    return hexc(BR) if u % 5 else hexc(BR2)


def monta(A):
    c, p = A.caixa, A.par

    # ---- elmo: três anéis de aba, cada um maior e mais baixo que o de cima; copa e ponta caída para o lado
    c("elmo", "head", (-4.85, 31.6, -4.85), (4.85, 33.2, 4.85), liso(AZF))
    for largo, curto, meio, y0 in ((11.6, 5.8, 9.3, 31.9), (9.4, 4.8, 7.6, 32.65), (7.0, 3.6, 5.8, 33.4)):
        for i, (mx, mz) in enumerate(((largo, curto), (curto, largo), (meio, meio))):
            d = i * .06
            c("elmo", "head", (-mx, y0 + d, -mz), (mx, y0 + .75 + d, mz), aba)
    c("elmo", "head", (-4.4, 34.2, -4.4), (4.4, 36.2, 4.4), por(liso(NV), up=liso(NVC)))
    c("elmo", "head", (-1.2, 34.5, -4.8), (1.2, 36.0, -4.35), por(prata_solida, north=desenho(
        ["aaaaa", "abbba", "ab.ba", "abbba", "aaaaa"], {"a": PR, "b": PRC}, base=liso(NV2, False))))
    for i, (x0, x1, y0, y1, m) in enumerate(((-3.7, 3.7, 36.2, 37.8, 3.7), (-3.3, 2.7, 37.8, 39.3, 3.0), (-3.2, 1.5, 39.3, 40.7, 2.35), (-3.6, .2, 40.7, 41.9, 1.8))):
        c("elmo", "head", (x0, y0, -m), (x1, y1, m), folha(BR if i % 2 == 0 else BR2, AZG2))
    for de, ate in (((-5.2, 41.0, -1.4), (-2.4, 42.6, 1.4)), ((-6.6, 39.8, -1.15), (-4.4, 41.8, 1.15)), ((-7.4, 37.8, -.9), (-5.8, 40.4, .9)), ((-7.1, 36.8, -.6), (-6.0, 38.0, .6))):
        c("elmo", "head", de, ate, folha(BR2, AZG2))

    # ---- peito: colo, corpete, faixa azul e mangas
    c("peito", "body", (-4.3, 19.6, -2.32), (4.3, 24.3, 2.32), liso(BR2))
    c("peito", "body", (-4.3, 12.8, -2.6), (4.3, 22.4, 2.6), por(mundo(-4.3, 4.3, 12.8, 22.4, folha(BR2), corpete), up=lambda *a: None))
    c("peito", "body", (-4.45, 14.4, -2.85), (4.45, 17.0, 2.85), folha(AZG2, AZF))
    c("peito", "body", (-4.55, 16.6, -2.95), (4.55, 17.2, 2.95), prata_solida)
    c("peito", "body", (-4.5, 12.9, -2.9), (4.5, 14.0, 2.9), folha(AZG, AZF))
    c("peito", "body", (-.9, 14.9, -3.25), (.9, 16.7, -2.8), por(prata_solida, north=desenho([" aaa", "aa  ", "aa  ", " aaa"], {"a": PRC}, base=liso(NV))))
    p("peito", "rightArm", (-8.35, 13.8, -2.33), (-3.7, 24.3, 2.33), folha(AZG, AZG2))
    p("peito", "rightArm", (-8.6, 13.4, -2.6), (-3.72, 15.4, 2.6), pelo(15.4, 9, 1))

    # ---- gola grossa até o queixo e ombros
    p("peito", "body", (-5.6, 21.0, -4.3), (-2.2, 25.0, -2.3), pelo(25.0, 3, 1))
    p("peito", "body", (-4.3, 19.2, -3.9), (-2.4, 21.8, -2.4), pelo(21.8, 5, 2))
    p("peito", "body", (-6.4, 22.6, -2.8), (-4.3, 25.8, 3.0), pelo(25.8, 4, 1))
    c("peito", "body", (-5.8, 22.4, 2.4), (5.8, 26.4, 5.3), pelo(26.4, 6, 1))
    p("peito", "rightArm", (-9.5, 20.6, -3.7), (-4.4, 25.2, 3.7), pelo(25.2, 1, 2))
    p("peito", "rightArm", (-8.6, 24.6, -3.0), (-5.2, 26.3, 3.0), pelo(26.3, 2, 1))
    p("peito", "rightArm", (-10.0, 17.6, -3.0), (-8.0, 22.4, 2.2), pelo(22.4, 7, 2))
    p("peito", "rightArm", (-9.3, 19.0, -4.3), (-6.4, 22.0, -3.4), pelo(22.0, 8, 2))

    # ---- manto: três camadas nas costas e três asas de cada lado, em ângulos diferentes
    for i, (m, y0, y1, z0, z1, g) in enumerate(((8.6, 18.4, 24.8, 3.2, 5.6, 0), (9.6, 13.4, 20.0, 3.8, 6.4, 5), (9.0, 8.6, 15.2, 4.4, 7.0, 9))):
        c("peito", "capa", (-m, y0, z0), (m, y1, z1), pelo(y1, 11 + i, 3), [g, 0, 0], [0, y1, z0])
    c("peito", "capa", (-6.4, 7.6, 5.0), (5.6, 11.2, 7.4), pelo(11.2, 17, 3), [10, 0, 0], [0, 11.2, 5.0])
    for s, sem in ((-1, 21), (1, 27)):
        for k, (xa, xb, y0, y1, z0, z1, gy, gz) in enumerate(((8.2, 10.4, 15.0, 22.0, -.6, 4.4, 14, 4), (8.3, 10.6, 10.4, 17.6, .2, 5.4, 24, 8), (7.2, 9.4, 8.2, 13.0, 2.4, 6.6, 34, 6))):
            x0, x1 = sorted((s * xa, s * xb))
            c("peito", "capa", (x0, y0, z0), (x1, y1, z1), pelo(y1, sem + k, 3), [0, -s * gy, s * gz], [s * xa, y1, z0])

    # ---- calça: meia e anágua em sino
    p("calca", "rightLeg", (-4.2, .4, -2.3), (.16, 12.3, 2.3), folha(AZG2, AZF))
    c("calca", "body", (-4.55, 11.6, -2.75), (4.55, 12.9, 2.75), folha(AZG, AZF))
    for y1, y0, m, fr in ((13.0, 9.6, 4.5, 2.85), (9.6, 6.4, 5.5, 4.0), (6.4, 3.2, 6.9, 5.5), (3.2, .2, 8.3, 7.0)):
        for osso, x0, x1 in (("saia_r", -m, .08), ("saia_l", -.08, m)):
            t = mundo(x0, x1, y0, y1, folha(AZG, AZG2), anagua, ("north",))
            c("calca", osso, (x0, y0, -fr), (x1, y1, fr), por(t, south=folha(BR2), lados=folha(AZG)))

    # ---- painéis soltos: (alto, baixo, z em cima, z embaixo, x em cima, x embaixo)
    for i, (y1, y0, zt, zb, xt, xb) in enumerate(((13.1, 8.9, 2.9, 4.0, 4.6, 5.9), (10.4, 5.8, 3.6, 5.6, 5.2, 7.4), (7.4, 2.7, 5.0, 7.2, 6.4, 8.8), (4.4, .2, 6.6, 8.5, 7.8, 10.0))):
        def painel(osso, s, xa, xc, z, sobe, frente, cor, borda=None):
            """pano preso no alto e solto embaixo; `frente` = -1 na frente, +1 atrás; `borda` = (x alto, x baixo) do recorte"""
            h = y1 - (y0 + sobe); d = zb - zt
            comp = math.hypot(h, d); ang = math.degrees(math.atan2(d, h))
            x0, x1 = sorted((s * xa, s * xc)); z0, z1 = sorted((frente * z, frente * (z + .55)))
            base = folha(cor)
            def t(f, u, v, W, H):
                if borda and f in ("up", "down") and abs(x0 + (u + .5) / PPU) > borda[f == "down"]: return None
                if borda and f in ("east", "west"): return None
                if borda and f in ("north", "south"):
                    x = abs(x1 - (u + .5) / PPU if f == "north" else x0 + (u + .5) / PPU)
                    lim = borda[0] + (borda[1] - borda[0]) * (v + .5) / H
                    if x > lim: return None
                    if x > lim - .5: return hexc(AZG2)
                return base(f, u, v, W, H)
            c("calca", osso, (x0, y1 - comp, z0), (x1, y1, z1), t, [frente * ang, 0, 0], [0, y1, frente * z])
        for s, osso in ((-1, "saia_r"), (1, "saia_l")):
            meio = 1.0 + i * .45
            painel(osso, s, meio, meio + (xt - meio) * .52, zt + .12, .55, -1, BR)
            painel(osso, s, meio + (xt - meio) * .46, xb, zt, 0, -1, BR if i % 2 else BR2, (xt + .3, xb + .2))
            painel(osso, s, .1, xb, zt, .2, 1, BR if i % 2 else BR2, (xt + .3, xb + .2))
            # flanco em trapézio, que acompanha a frente e as costas
            h = y1 - y0; dx = xb - xt; comp = math.hypot(h, dx); ang = math.degrees(math.atan2(dx, h))
            x0, x1 = sorted((s * xt, s * (xt + .55)))
            def lado(z, y, y1=y1, comp=comp, zt=zt, zb=zb, base=BR2 if i % 2 else BR):
                k = (y1 - y) / comp
                lim = zt + .5 + (zb - zt) * k
                if abs(z) > lim: return None
                if y < y1 - comp + .5: return hexc(AZG2)
                if abs(z) > lim - .5 or y < y1 - comp + 1: return hexc(BR)
                if int(z * PPU + 40) % 7 == 0: return hexc(AZG)
                return hexc(base) if k < .65 else hexc(AZG)
            c("calca", osso, (x0, y1 - comp, -zb - 1), (x1, y1, zb + 1), flanco(-zb - 1, zb + 1, y1 - comp, y1, lado), [0, 0, s * ang], [s * xt, y1, 0])

    # ---- botas claras
    p("bota", "rightLeg", (-4.35, 1.2, -2.55), (-.3, 6.2, 2.55), folha(BR2))
    p("bota", "rightLeg", (-4.55, 5.6, -2.75), (-.22, 7.0, 2.75), pelo(7.0, 31, 1))
    p("bota", "rightLeg", (-4.45, 0, -3.3), (-.3, 1.4, 2.65), folha(AZG, AZF))
    descola(A)
