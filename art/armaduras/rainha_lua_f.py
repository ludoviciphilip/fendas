"""Rainha da Lua, corte feminino: a bruxa branca. Chapéu de aba larga caída em três anéis com a ponta dobrada para o
lado, gola e manto de neve em tufos que abre em asas, corpete gelo com faixa azul e saia em sino: anágua pregueada e
painéis soltos em quatro alturas."""
import math
from kit import *
from viuva_lua_f import prata_solida, mundo, descola, flanco, PR, PRE, PRC

BR, BR2, AZG, AZG2, AZF = "edf1f7", "d5dfec", "b7c8e0", "94a9ca", "6d81a6"     # brancos e azuis de gelo
NV, NV2, NVC = "1c2244", "11152d", "2e3765"                                    # fita do chapéu
NEVE = ("eef2f8", "d3dcea", "ccd6e7", "f9fbfe")    # base, beira da mecha, sombra sob a mecha, luz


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


def pelo(x0, x1, y1, sem=0, barra=True, sob=99):
    """neve em mechas que apontam para baixo e um pouco para fora, em fileiras desencontradas. O desenho segue a posição
    no mundo, então continua de uma caixa à outra; `barra` recorta a beira de baixo em pontas."""
    base, beira, sombra, luz = map(hexc, NEVE)
    LARG, PASSO, LONGO = 5, 7, 8               # texels: mecha de 2,5 px; fileira a cada 3,5 px
    def fim(col, fila):
        """texel onde acaba a mecha que passa pela coluna `col` na fileira `fila` (ponta em V)"""
        c = col + (fila % 2) * 2 + sem
        m, k = c // LARG, c % LARG
        return fila * PASSO + LONGO - (2, 1, 0, 1, 2)[k] + int(acaso("mc", m, fila) * 2), k
    def t(f, u, v, W, H):
        if f == "down": return None if barra or sob < 99 else sombra
        x = x1 - (u + .5) / PPU if f == "north" else x0 + (u + .5) / PPU
        if f in ("east", "west"): x = (u + .5) / PPU + (20 if x0 + x1 > 0 else -20)
        gy = int((36 - y1) * PPU) + v
        col = int(x * PPU + 200) - (1 if x > 0 else -1) * (gy // 7)          # inclina para fora
        if f == "up": return luz if (col // LARG + v // 3) % 3 else base
        if barra and H > 3:
            corte = (3, 2, 0, 2, 3)[(col + sem) % LARG] + int(acaso("bc", sem, (col + sem) // LARG) * 2)
            if v >= H - corte: return None
            if v == H - 1 - corte: return beira
        fila = gy // PASSO - 2
        while fim(col, fila)[0] < gy: fila += 1
        e, k = fim(col, fila)
        if sob - .3 - .5 * (col % LARG in (1, 2, 3)) < y1 - (v + .5) / PPU < sob + .4: return sombra     # sombra da camada de cima
        if gy >= e - (k in (0, 4)): return beira
        if k == 0 and gy > e - 4: return beira
        acima, _ = fim(col, fila - 1)
        if gy == acima + 1 and k in (1, 2, 3): return sombra
        return luz if gy <= acima + 3 and k == 2 else base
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
    """aba branca: fio azul na beirada, avesso claro"""
    if f == "down": return hexc(AZG) if u in (0, W - 1) or v in (0, H - 1) else hexc(BR2)
    if f != "up": return hexc(AZF) if v == H - 1 else hexc(BR)
    if u in (0, W - 1) or v in (0, H - 1): return hexc(AZG)
    return hexc(BR2) if u in (1, W - 2) or v in (1, H - 2) else hexc(BR)


def monta(A):
    c, p = A.caixa, A.par

    # ---- elmo: três anéis de aba, finos, cada um mais baixo que o de dentro; copa e ponta caída para o lado
    c("elmo", "head", (-4.85, 32.9, -4.85), (4.85, 34.3, 4.85), liso(AZF))
    for largo, curto, meio, y0 in ((6.8, 3.6, 5.7, 32.8), (9.3, 4.7, 7.6, 31.9), (11.6, 5.8, 9.3, 31.0)):
        for i, (mx, mz) in enumerate(((largo, curto), (curto, largo), (meio, meio))):
            d = i * .05
            c("elmo", "head", (-mx, y0 + d, -mz), (mx, y0 + .95 + d, mz), aba)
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
    def tufo(osso, de, ate, sem, barra=True, par=False, giro=None, pivo=None, sob=99):
        t = pelo(de[0], ate[0], ate[1], sem, barra, sob)
        (p if par else c)("peito", osso, de, ate, t, giro, pivo)
    tufo("rightArm", (-8.6, 13.4, -2.6), (-3.72, 15.4, 2.6), 9, par=True)

    # ---- gola grossa até o queixo e ombros
    tufo("body", (-5.8, 21.0, -4.3), (-2.2, 25.2, -2.3), 3, par=True)
    tufo("body", (-4.3, 19.2, -3.9), (-2.4, 21.8, -2.4), 5, par=True)
    tufo("body", (-5.6, 22.4, 2.4), (5.6, 26.4, 5.4), 6, False)
    tufo("rightArm", (-9.5, 20.6, -3.7), (-4.4, 25.2, 3.7), 1, par=True)
    tufo("rightArm", (-8.6, 24.6, -3.0), (-5.2, 26.3, 3.0), 2, False, par=True)
    tufo("rightArm", (-9.4, 18.0, -3.0), (-7.8, 22.4, 2.2), 7, par=True)
    tufo("rightArm", (-9.3, 19.0, -4.3), (-6.4, 22.0, -3.4), 8, par=True)

    # ---- manto nas costas: estreito na nuca, largo nos ombros, afinando até a barra; três camadas em degraus
    camadas = (  # (z de dentro, z de fora, abertura, [(meia-largura, y de baixo, y de cima)])
        (3.4, 7.2, 0, ((4.8, 24.0, 26.2), (7.6, 22.0, 24.0), (10.2, 18.8, 22.0))),
        (4.4, 6.6, 6, ((9.8, 16.6, 19.6), (8.6, 14.6, 16.6), (7.0, 13.0, 14.6))),
        (5.0, 6.2, 10, ((7.6, 11.2, 14.0), (5.6, 9.4, 11.2), (3.4, 7.6, 9.4))))
    for n, (z0, z1, g, fatias) in enumerate(camadas):
        topo = fatias[0][2]
        for i, (m, y0, y1) in enumerate(fatias):
            d = i * .04
            tufo("capa", (-m, y0, z0 + d), (m, y1 + (.8 if i else 0), z1 - d), 11 + n, i == 2, giro=[g, 0, 0], pivo=[0, topo, z0], sob=(99, 18.8, 13.0)[n])
    # asas de neve: descem dos ombros pelos lados e aparecem de frente
    for s, sem in ((-1, 21), (1, 27)):
        for k, (xa, xb, y0, y1, z0, z1, gy, gz) in enumerate(((7.6, 9.6, 14.6, 21.0, .2, 4.4, 14, 5), (6.0, 8.0, 10.4, 16.0, 1.4, 5.0, 26, 5))):
            x0, x1 = sorted((s * xa, s * xb))
            tufo("capa", (x0, y0, z0), (x1, y1, z1), sem + k, giro=[0, -s * gy, s * gz], pivo=[s * xa, y1, z0])

    # ---- calça: meia e anágua em sino
    p("calca", "rightLeg", (-4.2, .4, -2.3), (.16, 12.3, 2.3), folha(AZG2, AZF))
    c("calca", "body", (-4.55, 11.6, -2.75), (4.55, 12.9, 2.75), folha(AZG, AZF))
    for y1, y0, m, fr in ((13.0, 8.8, 4.6, 2.85), (8.8, 4.4, 6.2, 4.6), (4.4, .2, 8.2, 6.8)):
        for osso, x0, x1 in (("saia_r", -m, .08), ("saia_l", -.08, m)):
            t = mundo(x0, x1, y0, y1, folha(AZG, AZG2), anagua, ("north",))
            c("calca", osso, (x0, y0, -fr), (x1, y1, fr), por(t, south=folha(BR2), lados=folha(AZG), down=lambda *a: None))

    # ---- painéis soltos em volta toda: (alto, baixo, z em cima, z embaixo, x em cima, x embaixo)
    for i, (y1, y0, zt, zb, xt, xb) in enumerate(((13.1, 8.9, 2.9, 4.2, 4.6, 6.0), (10.4, 5.8, 3.7, 5.8, 5.3, 7.5), (7.4, 2.7, 5.1, 7.3, 6.5, 8.9), (4.4, .2, 6.7, 8.6, 7.9, 10.0))):
        def painel(osso, s, xa, xc, z, sobe, frente, cor, borda=None):
            """pano preso no alto e solto embaixo; `frente` = -1 na frente, +1 atrás; `borda` = (x alto, x baixo) do recorte"""
            h = y1 - (y0 + sobe); d = zb - zt
            comp = math.hypot(h, d); ang = math.degrees(math.atan2(d, h))
            x0, x1 = sorted((s * xa, s * xc)); z0, z1 = sorted((frente * z, frente * (z + .55)))
            base = folha(cor)
            def t(f, u, v, W, H):
                if f == "down": return None
                if borda and f == "up" and abs(x0 + (u + .5) / PPU) > borda[0]: return None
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
            for frente in (-1, 1):
                m0 = meio if frente < 0 else .1
                corte = m0 + (xt - m0) * .5
                painel(osso, s, m0, corte + .15, zt + .14, .55 if frente < 0 else .1, frente, BR)
                painel(osso, s, corte - .1, xb, zt, 0 if frente < 0 else .6, frente, BR2, (xt + .3, xb + .2))
            # dois panos de flanco sobrepostos, o de trás mais curto e por fora
            for meia_z, fora, sobe, cor in ((-1, 0, 0, BR2), (1, .3, .6, BR)):
                h = y1 - (y0 + sobe); dx = (xb - xt) * h / (y1 - y0); comp = math.hypot(h, dx); ang = math.degrees(math.atan2(dx, h))
                x0, x1 = sorted((s * (xt + fora), s * (xt + fora + .55)))
                z0, z1 = sorted((-meia_z * 1.6, meia_z * (zb + .6)))
                def lado(z, y, y1=y1, comp=comp, zt=zt, zb=zb, m=meia_z, base=hexc(cor)):
                    k = (y1 - y) / comp
                    lim = zt + .55 + (zb - zt) * k
                    if m * z > lim: return None
                    if y < y1 - comp + .5: return tom(hexc(AZG2), -.12)
                    if y < y1 - comp + 1: return hexc(BR)
                    if m * z > lim - .5 or m * z < -1.1: return hexc(AZG2)
                    return tom(base, .1) if k < .25 else base if k < .65 else hexc(AZG)
                c("calca", osso, (x0, y1 - comp, z0), (x1, y1, z1), flanco(z0, z1, y1 - comp, y1, lado), [0, 0, s * ang], [s * (xt + fora), y1, 0])

    # ---- botas claras
    p("bota", "rightLeg", (-4.35, 1.2, -2.55), (-.3, 6.2, 2.55), folha(BR2))
    p("bota", "rightLeg", (-4.55, 5.6, -2.75), (-.22, 7.0, 2.75), pelo(-4.55, -.22, 7.0, 31))
    p("bota", "rightLeg", (-4.45, 0, -3.3), (-.3, 1.4, 2.65), folha(AZG, AZF))
    descola(A)
