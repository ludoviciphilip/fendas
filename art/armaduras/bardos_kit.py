"""Ajudantes dos três conjuntos dos bardos (Ópera da Tempestade, Carrilhão, Fiandeira de Cordas).
Desenhos: docs/concept/folha_bardos.jpg (3 e 6) e folha_bardos_novos.jpg (1, 3, 4, 6). Não é um conjunto: só funções."""
import math
import numpy as np
from kit import *
from viuva_lua_f import descola, mundo, trilho
from bruxa_pantano_f import cone


def onda(s, passo, amp):
    """dente de serra simétrico: 0 .. amp"""
    k = (s / passo) % 1.0
    return amp * (2 * k if k < .5 else 2 - 2 * k)


def segmento(A, peca, osso, a, b, larg, esp, z, tinta):
    """caixa fina deitada entre dois pontos (x, y) no plano de trás"""
    (ax, ay), (bx, by) = a, b
    L = math.hypot(bx - ax, by - ay) + .5
    cx, cy = (ax + bx) / 2, (ay + by) / 2
    ang = math.degrees(math.atan2(-(bx - ax), by - ay))
    A.caixa(peca, osso, (cx - larg / 2, cy - L / 2, z - esp / 2), (cx + larg / 2, cy + L / 2, z + esp / 2), tinta,
            [0, 0, round(ang, 2)], [round(cx, 3), round(cy, 3), round(z, 3)])


def caminho(A, peca, osso, pontos, tinta, esp=.3):
    """fita ou corda em segmentos: pontos = [(x, y, z, largura)]"""
    for i, ((x0, y0, z0, w0), (x1, y1, z1, w1)) in enumerate(zip(pontos, pontos[1:])):
        segmento(A, peca, osso, (x0, y0), (x1, y1), (w0 + w1) / 2, esp, (z0 + z1) / 2 + (i % 2) * .06, tinta)


# ---------------------------------------------------------------- Ópera da Tempestade
PT, PT2, PTC = "131017", "0b090e", "231e2c"              # pretos
VI, VIE, VIC = "3c2263", "26153f", "7a58ae"              # violetas
PR, PRE, PRC = "b4bace", "6e758e", "f0f2fc"              # prata
RA = "c894ff"                                            # raio aceso


def preto(cor=PT, fio=True):
    c = hexc(cor)
    def t(f, u, v, W, H):
        if f == "up": return tom(c, .14)
        if f == "down": return hexc(PT2)
        if fio and v == 0: return hexc(PTC)
        k = (u + W) % 7
        return tom(c, .07) if k == 2 else tom(c, -.22) if k == 5 else c
    return t


def violeta(f, u, v, W, H):
    if f == "up" or v == 0: return hexc(VIC)
    if f == "down": return hexc(VIE)
    k = (u + v // 3) % 5
    return hexc(VIC) if k == 1 else hexc(VIE) if k == 3 else hexc(VI)


def prata(f, u, v, W, H):
    if f == "up" or v == 0: return hexc(PRC)
    if f == "down" or (H > 1 and v == H - 1) or (W > 1 and u == W - 1): return hexc(PRE)
    return hexc(PR)


def raio(x, y, pontos, larg=.3):
    """traço do raio pela posição no mundo: miolo aceso"""
    return hexc(PRC if int(y * 2) % 5 else PR) if trilho(x, y, pontos, larg * .85) else None


RAIO_BARRA = [(-.5, .3), (.5, 2.1), (-.5, 2.5), (.6, 4.5), (0, 4.8), (.8, 6.8)]


def raio_barra(ds, y, base, k=1.0):
    """um raio grande e fino subindo da barra, centrado em ds = 0 (k = altura)"""
    pts = [(x, base + h * k) for x, h in RAIO_BARRA]
    if trilho(ds, y, pts, .27): return (hexc(PRC), True) if y > base + 4.2 * k else hexc(PRC)
    if trilho(ds, y, [pts[2], (-1.5, base + 3.6 * k), (-1.3, base + 4.1 * k)], .24): return hexc(PR)


def mascara(A):
    """meia máscara de prata com volume no lado direito (x negativo): testa, arco da sobrancelha, contorno do olho vazado,
    aresta do nariz e maçã afinando. Uma pintura só para todas as peças (pela posição no mundo): filete claro na silhueta e em
    volta do olho, prata no corpo e sombra embaixo e por fora"""
    pecas = (((-4.35, 29.2, -5.05), (.55, 31.2)), ((-4.0, 28.45, -5.4), (-.45, 29.25)), ((-4.45, 26.9, -5.12), (-3.15, 28.5)),
             ((-1.0, 26.9, -5.14), (-.2, 28.5)), ((-4.2, 26.15, -5.25), (-.5, 26.95)), ((-3.9, 25.45, -5.1), (-1.6, 26.2)),
             ((-3.4, 24.95, -5.02), (-2.3, 25.5)))
    cheio = lambda x, y: any(de[0] <= x <= ate[0] and de[1] <= y <= ate[1] for de, ate in pecas)
    for de, (x1, y1) in pecas:
        def t(f, u, v, W, H, de=de, x1=x1, y1=y1):
            if f == "south": return hexc("3a3e4e")
            if f == "down": return hexc(PRE)
            if f == "up": return hexc(PR)
            if f in ("east", "west"): return hexc(PRE)
            x, y = x1 - (u + .5) / PPU, y1 - (v + .5) / H * (y1 - de[1])
            # cantos cortados: a silhueta é curva, não um retângulo de óculos
            if (x < -3.85 and y > 30.7) or (x < -3.35 and y > 30.2 and x + (30.9 - y) * 1.0 < -3.6) or (x > .05 and y < 29.7) or (x < -3.9 and y < 26.6) or (x > -1.0 and y < 26.5):
                return None
            olho = lambda qx, qy: -3.15 < qx < -1.0 and 26.95 < qy < 28.45
            if olho(x - .5, y) or olho(x + .5, y) or olho(x, y - .5) or olho(x, y + .5): return hexc("434a62")   # a órbita funda
            if trilho(x, y, [(-3.2, 30.4), (-2.3, 29.9), (-2.8, 29.6), (-1.4, 29.3)], .26): return hexc(PRE)    # raio gravado na testa
            if not (cheio(x - .55, y) and cheio(x, y + .55)): return hexc(PRC)                               # filete claro na beira de cima e de fora
            if not (cheio(x + .55, y) and cheio(x, y - .55)) or y < 26.2: return hexc(PRE)
            return hexc(PRC) if y > 30.2 and x > -2.0 else hexc(PR)
        A.caixa("elmo", "head", de, (x1, y1, -4.75), t)
    A.caixa("elmo", "head", (-.45, 26.35, -5.65), (.35, 29.5, -4.95), lambda f, u, v, W, H: hexc(PRC) if f == "up" or (f == "north" and u == 0) else hexc(PR) if f == "north" else hexc(PRE))
    A.caixa("elmo", "head", (-4.95, 27.0, -4.95), (-4.45, 30.6, -3.6), lambda f, u, v, W, H: hexc(PRC) if v == 0 else hexc(PRE) if v > H * .6 else hexc(PR))


def gola(A, alto=30.0):
    """gola alta: duas abas em bico, giradas para abraçar a nuca por fora do giro da cabeça, forro violeta e fio de prata"""
    for s in (-1, 1):
        def aba(y0, y1, s=s):
            def t(f, u, v, W, H):
                if f not in ("north", "south"): return None
                k = v / max(1, H - 1)                                   # 0 = ponta
                fora = u if (s < 0) == (f == "south") else W - 1 - u
                fora = W - 1 - u if (f == "north") != (s > 0) else u    # 0 = beira de dentro
                corte = round((W - 2) * max(0, 1 - k * 2.6))
                if fora < corte: return None                            # a ponta sobe do lado de fora
                if fora in (corte, W - 1) or v == 0: return hexc(PRC if k < .5 else PR)
                if f == "north": return hexc(VI) if (u + v) % 7 else hexc(VIE)
                return hexc(PTC) if u % 3 == 0 else hexc(PT)
            return t
        x = s * 6.15
        A.caixa("peito", "body", (x - 2.3, 22.8, 2.9), (x + 2.3, alto + .6, 3.3), aba(22.8, alto), [0, -s * 34, -s * 17], [x, 22.8, 3.1])
        # bicos da frente, abertos para os lados
        def bico(f, u, v, W, H, s=s):
            if f not in ("north", "south"): return None
            fora = W - 1 - u if (f == "north") != (s > 0) else u
            if fora < round((W - 1) * max(0, 1 - v / max(1, H - 1) * 1.6)): return None
            return hexc(PRC) if v == 0 or fora == W - 1 else hexc(PT) if f == "north" else hexc(VIE)
        A.caixa("peito", "body", (s * 5.3 - .9, 22.6, -2.75), (s * 5.3 + .9, 25.6, -2.45), bico, [0, 0, -s * 22], [s * 5.0, 22.6, -2.6])
    A.caixa("peito", "body", (-4.7, 22.6, 2.45), (4.7, 24.2, 3.0), preto(PT2))


def _fita(A, nome, pontos, sem=0, vira=0.0):
    """fita larga em segmentos encostados: cada um é uma placa inclinada (z) com o trecho do S recortado na pintura, num osso
    filho do anterior (o primeiro, de `capa`). pontos = [(x, y, z, largura)]; a largura é medida atravessada à fita"""
    pai = "capa"
    # a fita inteira fica num plano virado `vira` graus em volta do ombro (a ponta de fora vai para trás): de lado ela tem corpo, e
    # as emendas continuam fechando porque todos os trechos giram no mesmo plano
    xr, zr, cb, sb = pontos[0][0], pontos[0][2], math.cos(math.radians(vira)), math.sin(math.radians(vira))
    no_plano = lambda x, y, z: (xr + (x - xr) * cb - (z - zr) * sb, y, zr + (x - xr) * sb + (z - zr) * cb)
    for i, ((x0, y0, z0, w0), (x1, y1, z1, w1)) in enumerate(zip(pontos, pontos[1:])):
        osso = f"fita_{nome}{i}"
        A.osso(osso, pai, no_plano(x0, y0, z0)); pai = osso
        alt, dz = y0 - y1, z1 - z0
        L = math.hypot(alt, dz)
        inc = math.hypot(x1 - x0, alt) / alt                        # trecho deitado precisa de mais largura na horizontal
        h0, h1 = min(6.6, w0 * inc), min(6.6, w1 * inc)
        a, b = min(x0 - h0 / 2, x1 - h1 / 2), max(x0 + h0 / 2, x1 + h1 / 2)
        a, b = math.floor(a * 2) / 2, math.ceil(b * 2) / 2
        ultimo = i == len(pontos) - 2

        def t(f, u, v, W, H, a=a, b=b, x0=x0, x1=x1, h0=h0, h1=h1, ultimo=ultimo, i=i):
            if f not in ("north", "south"): return None
            k = (v + .5) / H
            x = b - (u + .5) / W * (b - a) if f == "north" else a + (u + .5) / W * (b - a)
            meio, meia = x0 + (x1 - x0) * k, (h0 + (h1 - h0) * k) / 2
            d = x - meio
            if abs(d) > meia: return None
            if ultimo and k > .45 and abs(d) < meia * (k - .45) * 1.5: return None         # ponta em rabo de andorinha
            if abs(d) > meia - .55: return hexc(VIC) if (i + (d > 0)) % 2 else hexc("9c82cc")
            if f == "north": return hexc(VIE)
            if abs(d - meia * .25) < .45: return hexc("52327f")
            return hexc(VI) if d < 0 else hexc(VIE)
        g = math.degrees(math.asin(dz / L))
        px, _, pz = no_plano(x0, y0, z0 + (.05 if i % 2 else 0) + sem)
        A.caixa("peito", osso, (px + a - x0, y0 - L - .12, pz - .12), (px + b - x0, y0, pz + .12), t, [round(g, 2), vira, 0], [round(px, 3), y0, round(pz, 3)])


def fitas(A):
    """três fitas violeta: duas saem dos ombros, abrem em S por fora dos braços e descem até os joelhos; a terceira, mais curta,
    cruza as costas. Atrás de z 2.8, nada passa na frente do corpo nem acima dos ombros"""
    # presilhas de prata onde as fitas saem; no osso `capa`, que é o que diz ao jogo que há pano nas costas (asas, cabelo e braços)
    for s_ in (-1, 1):
        A.caixa("peito", "capa", (s_ * 3.6 - .75, 23.1, 2.55), (s_ * 3.6 + .75, 24.5, 3.45), prata)
    _fita(A, "d", [(-3.6, 23.8, 2.9, 2.6), (-8.0, 21.4, 3.5, 4.3), (-10.8, 17.8, 4.3, 4.8), (-9.0, 14.2, 5.2, 4.6),
                   (-8.6, 11.2, 5.9, 4.3), (-10.6, 8.2, 6.6, 3.4), (-11.4, 5.4, 7.1, 1.8)], vira=-28)
    _fita(A, "e", [(3.6, 23.8, 2.95, 2.6), (7.8, 20.8, 3.6, 4.2), (10.0, 16.8, 4.5, 4.7), (8.6, 13.0, 5.4, 4.5),
                   (9.4, 9.8, 6.3, 4.0), (11.6, 7.2, 7.0, 2.8), (11.2, 4.8, 7.4, 1.6)], .02, 28)
    _fita(A, "m", [(-2.4, 23.0, 3.3, 2.6), (1.4, 19.6, 4.1, 4.2), (2.4, 16.0, 5.0, 4.4), (-.8, 12.6, 6.0, 4.2),
                   (-2.6, 9.4, 7.0, 3.4), (-.6, 6.6, 7.8, 1.8)], -.02)


# ---------------------------------------------------------------- Carrilhão
BR, BRE, BRC = "745028", "38260f", "a67e42"              # bronze
VD, VDE, VDC = "2c5046", "172f29", "4c7a68"              # cobre esverdeado
FE, FEC = "4c4740", "8c857a"                             # corrente
ES, ESC = "22201e", "35312e"                             # pano escuro


def bronze(f, u, v, W, H):
    if f == "up" or v == 0: return hexc(BRC)
    if f == "down" or (H > 2 and v == H - 1) or (W > 2 and u == W - 1): return hexc(BRE)
    r = acaso("bz", u // 2, v // 2, W, H)
    return hexc(VD) if r < .14 else hexc(VDC) if r < .18 else hexc(BRC) if r > .86 else hexc(BR)


def verde(f, u, v, W, H):
    if f == "up" or v == 0: return hexc(VDC)
    if f == "down" or (H > 2 and v == H - 1) or (W > 2 and u == W - 1): return hexc(VDE)
    r = acaso("vd", u // 2, v // 2, W, H)
    return hexc(BR) if r < .14 else hexc(VDE) if r < .3 else hexc(VDC) if r > .9 else hexc(VD)


def escuro(f, u, v, W, H):
    c = hexc(ES)
    if f == "up" or v == 0: return hexc(ESC)
    return tom(c, .08) if (u + W) % 6 == 2 else tom(c, -.2) if (u + W) % 6 == 4 else c


def elo(s, y, x):
    """a corrente vertical passa em s = x? elos alternados"""
    if abs(s - x) > .5: return None
    k = int(y * PPU) % 4
    if k in (0, 1): return hexc(FEC) if abs(s - x) > .2 else hexc(ES)
    return hexc(FE) if abs(s - x) <= .2 else None


def ouro(f, u, v, W, H):
    if f == "down": return hexc("6a4a18")
    if f == "up" or v == 0 or u == 1: return hexc("ffe29a")
    return hexc("9a701f") if u == W - 1 else hexc("e0b04a")


def sino(A, peca, osso, x, y, z, k=1.0, metal=None):
    """sino pequeno: y = argola; desce"""
    B = lambda dy, h, l, t: A.caixa(peca, osso, (x - l * k / 2, y - dy * k, z - l * k / 2), (x + l * k / 2, y - (dy - h) * k, z + l * k / 2), t)
    B(.6, .6, .5, lambda *a: hexc(FE))
    B(1.7, 1.15, 1.3, metal or bronze)
    B(2.5, .85, 1.8, metal or bronze)
    B(3.0, .55, 2.4, metal or verde)


def campanario(A):
    """torre de sinos sobre a cabeça: base, quatro colunas, sino grande pendurado e a argola no alto"""
    A.caixa("elmo", "head", (-3.0, 32.75, -3.0), (3.0, 33.8, 3.0), verde)
    for x in (-2.55, 2.55):
        for z in (-2.55, 2.55):
            A.caixa("elmo", "head", (x - .3, 33.6, z - .3), (x + .3, 39.2, z + .3), bronze)
    for z in (-2.55, 2.55): A.caixa("elmo", "head", (-3.1, 39.0, z - .42), (3.1, 39.9, z + .42), bronze)
    for x in (-2.55, 2.55): A.caixa("elmo", "head", (x - .4, 39.05, -2.2), (x + .4, 39.82, 2.2), verde)
    A.caixa("elmo", "head", (-.45, 39.2, -2.9), (.45, 39.75, 2.9), verde)
    A.caixa("elmo", "head", (-.8, 39.6, -.8), (.8, 40.9, .8), bronze)
    sino(A, "elmo", "head", 0, 39.0, 0, 1.5, ouro)


def capacete(A):
    """elmo de bronze esverdeado que deixa o rosto à vista: aro, calota, protetor do nariz e faces"""
    def aro(f, u, v, W, H):
        if f in ("up", "down"): return hexc(VDE)
        if v == 0: return hexc(BRC)
        if v == H - 1: return hexc(BRE)
        if u % 5 == 2: return hexc(BRC) if v % 2 else hexc(BR)
        return verde(f, u, v, W, H)
    A.caixa("elmo", "head", (-5.0, 30.4, -5.05), (5.0, 32.85, 5.0), aro)
    A.caixa("elmo", "head", (-.55, 28.3, -5.3), (.55, 32.4, -5.0), bronze)
    A.par("elmo", "head", (-5.15, 25.0, -3.6), (-4.8, 30.6, -1.8), verde)
    A.par("elmo", "head", (-5.15, 27.0, -5.1), (-3.9, 30.5, -4.8), bronze)
    A.caixa("elmo", "head", (-4.9, 25.4, 4.75), (4.9, 30.6, 5.1), lambda f, u, v, W, H: hexc(FE) if (u % 3 == 1) else (None if v > H - 3 and u % 3 == 0 else verde(f, u, v, W, H)))


def ombreira(A):
    """ombreira grande rachada no ombro direito; a outra é menor"""
    def rachada(f, u, v, W, H):
        if f in ("north", "south") or f == "west" or f == "east":
            x, y = u / PPU, v / PPU
            if trilho(x, y, [(1.2, 0), (2.2, 1.2), (1.5, 1.8), (2.8, 3.2)], .3) or trilho(x, y, [(2.2, 1.2), (3.6, 1.0)], .25): return hexc("140e08")
        return bronze(f, u, v, W, H)
    A.caixa("peito", "rightArm", (-10.8, 21.2, -3.3), (-5.2, 26.0, 3.3), rachada, [0, 0, 16], [-5.5, 23.5, 0])
    A.caixa("peito", "rightArm", (-10.6, 19.6, -2.95), (-7.6, 22.0, 2.95), verde, [0, 0, 16], [-5.5, 23.5, 0])
    A.caixa("peito", "leftArm", (4.8, 22.2, -2.75), (8.9, 24.4, 2.75), verde, [0, 0, -7], [5.5, 23.5, 0])


# ---------------------------------------------------------------- Fiandeira de Cordas
LI, LIE, LIC = "d8cbb0", "a89878", "f2e9d4"              # linho cru
FR, FRE, FRC = "8e3a20", "561f10", "b85a36"              # ferrugem
MD, MDE, MDC = "5c3018", "361a0c", "8a5030"              # madeira
CO, COE = "33231c", "1e1410"                             # couro escuro


def linho(cor=LI):
    c = hexc(cor)
    def t(f, u, v, W, H):
        if f == "up": return tom(c, .14)
        if f == "down": return hexc(LIE)
        if v == 0: return hexc(LIC)
        col = tom(c, -.13) if (u + W) % 5 == 3 else tom(c, .08) if (u + W) % 5 == 1 else c
        return tom(col, -.06) if (v + u // 2) % 6 == 0 else col
    return t


def ferrugem(f, u, v, W, H):
    if f == "up" or v == 0: return hexc(FRC)
    if f == "down": return hexc(FRE)
    k = (u + W) % 5
    return hexc(FRC) if k == 1 else hexc(FRE) if k == 3 else hexc(FR)


def madeira(f, u, v, W, H):
    if f == "up": return hexc(MDC)
    if f == "down" or (W > 2 and u == W - 1): return hexc(MDE)
    if (u == 1 and W > 2) or v == 0: return hexc(MDC) if acaso("md", v // 3, W) > .35 else hexc(MD)
    return hexc(MDE) if acaso("mv", u, v // 4, W, H) > .82 else hexc(MD)


def franja(s, y, y0, comp, cor_a=LIC, cor_b=LIE):
    """barra desfiada: fios de 1 px separados, de comprimento desigual; devolve False fora da franja"""
    if y >= y0 + comp: return False
    k = int(math.floor((s + 40) * PPU))
    if k % 2: return None
    if y < y0 + acaso("fj", k) * comp * .45: return None
    return hexc(cor_a) if k % 4 == 0 else hexc(cor_b)


def tear(A):
    """tear de madeira nas costas, mais largo que o corpo (os braços passam por dentro): dois montantes, três travessas, a urdidura
    vazada e o pano começado embaixo. A travessa de cima fica acima da cabeça e o meio fica vazio onde a cabeça gira"""
    for s in (-1, 1):
        A.caixa("peito", "body", (s * 8.9 - .65, 11.6, 5.3), (s * 8.9 + .65, 36.4, 6.6), madeira)
        for y in (13.2, 22.0, 34.0):
            A.caixa("peito", "body", (s * 8.9 - .85, y - .2, 5.15), (s * 8.9 + .85, y + 1.0, 6.75), ferrugem)
    for y0, y1 in ((34.2, 35.3), (13.4, 14.5)):
        A.caixa("peito", "body", (-10.4, y0, 5.45), (10.4, y1, 6.45), madeira)
    def urdidura(f, u, v, W, H):
        if f not in ("north", "south"): return None
        x = 8.3 - (u + .5) / PPU if f == "north" else -8.3 + (u + .5) / PPU
        y = 34.2 - (v + .5) / PPU
        if 24.0 < y < 33.0 and abs(x) < 2.6: return None
        if y < 18.2:                                     # o pano já tecido
            if y > 17.4 - onda(x, 4.0, 1.2): return ferrugem(f, u, v, W, H)
            return hexc(FR) if int(y * PPU) % 6 == 0 else hexc(LI) if (u + v) % 2 else hexc(LIE)
        k = int(math.floor((x + 40) * PPU))
        if k % 4: return None
        return hexc(LIC) if k % 8 == 0 else hexc(FRC) if k % 16 == 4 else hexc(LIE)
    A.caixa("peito", "body", (-8.3, 14.4, 5.8), (8.3, 34.2, 6.05), urdidura)


def fios_dos_olhos(A):
    """fios que descem do tear por cima da testa e caem sobre os olhos"""
    A.caixa("elmo", "head", (-4.95, 30.9, -5.05), (4.95, 32.1, 5.0), lambda f, u, v, W, H: hexc(FRC) if v == 0 and f != "down" else (None if f == "down" else ferrugem(f, u, v, W, H)))
    def cortina(f, u, v, W, H):
        if f not in ("north", "south"): return None
        x = 4.5 - (u + .5) / PPU if f == "north" else -4.5 + (u + .5) / PPU
        y = 31.0 - (v + .5) / PPU
        k = int(math.floor((x + 40) * PPU))
        if k % 3 != 1: return None
        comp = 3.4 + 1.2 * acaso("ol", k // 3) + (2.6 if abs(x) > 3.3 else 0)
        if y < 31.0 - comp: return None
        return (hexc(FRC) if y < 31.0 - comp + .6 else hexc(LIC))
    A.caixa("elmo", "head", (-4.5, 24.6, -5.25), (4.5, 31.0, -5.05), cortina)
    for x, z in ((-3.2, 0.0), (-.8, .1), (1.6, -.1), (3.4, .05)):          # fios que vêm do alto do tear até a fita da testa
        L = math.hypot(2.6, 10.6)
        A.caixa("elmo", "body", (x - .09, 33.9, -5.0), (x + .09, 34.1, 5.7 + z), lambda *a: hexc(LIC), [round(-math.degrees(math.atan2(2.1, 10.6)), 2), 0, 0], [x, 34.0, 0])
