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
PT, PT2, PTC = "1a1522", "100d16", "2c2438"              # pretos
VI, VIE, VIC = "4a2678", "2e1850", "8a54c8"              # violetas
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
    return (hexc(RA), True) if trilho(x, y, pontos, larg) else None


def barra_raios(s, y, base):
    """barra da saia e da casaca: dois raios em zigue-zague e o fio de prata rente ao chão"""
    z1 = base + 2.0 + onda(s, 3.4, 1.9) - (.9 if int((s + 40) / 3.4) % 2 else 0)
    if abs(y - z1) < .34: return (hexc(RA), True)
    if 0 < y - z1 - .34 < .45: return hexc(VIE)
    z2 = base + .9 + onda(s + 1.7, 2.6, .9)
    if abs(y - z2) < .26: return hexc(PR)
    if y < z2 - .26: return hexc(VIE) if int((s + 40) * 2) % 3 else hexc(PT)


def mascara(A):
    """meia máscara de prata no lado direito do rosto, a .75 da cabeça, com o olho vazado e uma asa na têmpora"""
    contorno = ("..####....",        # 10 x 11 texels, de x +1 (no meio do rosto) a -4; do alto (31.2) para baixo
                ".######...",
                "#########.",
                "##########",
                "##...#####",
                "##...#####",
                "##########",
                ".#########",
                ".....#####",
                "......###.",
                ".......#..")
    cheio = lambda i, j: 0 <= j < 11 and 0 <= i < 10 and contorno[j][i] == "#"

    def m(f, u, v, W, H):
        if f != "north": return None
        i, j = u, v
        if not cheio(i, j): return None
        x, y = 1.0 - (u + .5) / PPU, 31.2 - (v + .5) / PPU
        if (j == 3 and 1 <= i <= 6) : return hexc(PRE)                                   # sobrancelha
        if not (cheio(i - 1, j) and cheio(i + 1, j) and cheio(i, j - 1)) and j not in (4, 5): return hexc(PRC)
        if trilho(x, y, [(-3.8, 30.2), (-2.4, 29.6), (-2.9, 29.2), (-1.0, 28.8)], .25) and j < 3: return (hexc(RA), True)
        return hexc(PRE) if j >= 8 else hexc(PR)
    A.caixa("elmo", "head", (-4.6, 25.6, -5.0), (1.0, 31.2, -4.75), m)
    # asa de prata na têmpora, em três lâminas que sobem
    for i, (y, h, z, g) in enumerate(((28.6, 3.6, -3.6, 18), (28.2, 3.0, -2.4, 36), (27.8, 2.4, -1.4, 56))):
        A.caixa("elmo", "head", (-5.15 - i * .04, y, z - .35), (-4.8 - i * .04, y + h, z + .35), prata, [-g, 0, 0], [-4.9, y, z])
    A.caixa("elmo", "head", (-5.2, 28.0, -4.9), (-4.6, 29.4, -3.4), prata)


def gola(A, alto=27.6):
    """gola alta: duas abas que sobem pelos lados do pescoço, fora do giro da cabeça (|x| + |z| > 6,6)"""
    for s in (-1, 1):
        def t(f, u, v, W, H, s=s):
            if f == "down": return None
            borda = v <= 0 or (u == (0 if (f == "north") == (s > 0) else W - 1) and f in ("north", "south"))
            if f in ("north", "south") and v < 4 and (u if (f == "north") != (s > 0) else W - 1 - u) < 3 - v: return None     # bico
            if borda or (f == "north" and v == 1): return hexc(PR)
            return hexc(VI) if f == "north" else hexc(PT)
        A.caixa("peito", "body", (s * 5.0 - .9, 23.0, 2.0), (s * 5.0 + .9, alto, 2.6), t, [0, 0, -s * 16], [s * 4.6, 23.0, 2.3])
        A.caixa("peito", "body", (s * 4.4 - .25, 22.6, -2.5), (s * 4.4 + .25, 24.9, 2.0), prata, [0, 0, -s * 24], [s * 4.4, 22.6, 0])
    A.caixa("peito", "body", (-4.7, 22.6, 2.45), (4.7, 24.2, 3.0), preto(PT2))


def fitas(A):
    """fitas violeta que saem dos ombros e flutuam atrás, em onda (osso `capa`: o jogo balança com o passo)"""
    def fita(claro, escuro):
        def t(f, u, v, W, H):
            if f in ("up", "down"): return hexc(claro)
            if f in ("east", "west"): return hexc(escuro)
            if u == 0: return (hexc(RA), True) if (v // 3) % 3 == 0 else hexc(VIC)
            if u == W - 1: return hexc(escuro)
            return hexc(claro) if (v // 5) % 3 == 0 else hexc(VIE)
        return t
    for s, dy in ((-1, 0.0), (1, -1.4)):
        caminho(A, "peito", "capa", [(s * 3.0, 22.8, 3.1, 1.9), (s * 7.2, 20.4 + dy, 3.6, 2.1), (s * 9.6, 16.6 + dy, 4.3, 2.0),
                                     (s * 8.4, 12.4 + dy, 5.0, 1.8), (s * 10.4, 8.6 + dy, 5.7, 1.5), (s * 9.2, 5.0 + dy, 6.3, 1.1),
                                     (s * 10.6, 2.6 + dy, 6.8, .6)], fita(VI, PT2))
    caminho(A, "peito", "capa", [(-2.0, 21.6, 3.3, 1.4), (1.8, 17.4, 3.9, 1.6), (-1.4, 12.8, 4.7, 1.5), (2.0, 8.6, 5.6, 1.1), (.6, 5.4, 6.2, .6)], fita(VIE, PT2))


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
    A.caixa("peito", "rightArm", (-10.4, 21.2, -3.3), (-4.2, 26.0, 3.3), rachada, [0, 0, 16], [-5.5, 23.5, 0])
    A.caixa("peito", "rightArm", (-10.6, 19.6, -2.95), (-7.6, 22.0, 2.95), verde, [0, 0, 16], [-5.5, 23.5, 0])
    A.caixa("peito", "leftArm", (3.9, 22.2, -2.75), (8.7, 24.55, 2.75), verde, [0, 0, -7], [5.5, 23.5, 0])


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
        A.caixa("elmo", "body", (x - .09, 33.0, -5.0), (x + .09, 33.2, 5.7 + z), lambda *a: hexc(LIC), [round(-math.degrees(math.atan2(2.1, 10.6)), 2), 0, 0], [x, 33.1, 0])
