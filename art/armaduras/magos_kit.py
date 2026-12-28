"""Ajudantes dos três trajes de mago (0.15.53): pintura pela posição no mundo, chapéu pontudo, saia, mangas e botas.
Os cortes ficam em mago_<id>.py e mago_<id>_f.py; alvo em docs/concept/v1553/traje_mago_{m,f}_1.webp."""
import math
from kit import *
from kit import _rot
from bruxa_pantano_f import cone, solto
from sol_morto_f import descola

OURO, OUROC, OURO2 = "d8a432", "ffd966", "8c6416"
PRATA, PRATAC, PRATA2 = "c4cad8", "eef2fa", "737a90"


def mundo(de, ate, arte):
    """`arte(face, s, y)`: s = x nas faces da frente, de trás e nos topos; z nos flancos. Devolve cor, (cor, True) ou None."""
    def t(f, u, v, W, H):
        a = (u + .5) / W; b = (v + .5) / H
        if f in ("up", "down"):
            return arte(f, de[0] + a * (ate[0] - de[0]), ate[1] if f == "up" else de[1])
        y = ate[1] - b * (ate[1] - de[1])
        if f == "north": s = ate[0] - a * (ate[0] - de[0])
        elif f == "south": s = de[0] + a * (ate[0] - de[0])
        elif f == "east": s = ate[2] - a * (ate[2] - de[2])
        else: s = de[2] + a * (ate[2] - de[2])
        return arte(f, s, y)
    return t


def bloco(A, peca, osso, de, ate, arte, giro=None, pivo=None):
    A.caixa(peca, osso, de, ate, mundo(de, ate, arte), giro, pivo)


def dois(A, peca, osso, de, ate, arte, giro=None, pivo=None):
    """par espelhado pintado pela posição (o `s` chega espelhado, para o desenho sair igual dos dois lados)"""
    outro = {"rightArm": "leftArm", "rightLeg": "leftLeg", "saia_r": "saia_l"}.get(osso, osso)
    bloco(A, peca, osso, de, ate, arte, giro, pivo)
    d2, a2 = (-ate[0], de[1], de[2]), (-de[0], ate[1], ate[2])
    A.caixa(peca, outro, d2, a2, mundo(d2, a2, lambda f, s, y: arte(f, s if f in ("east", "west") else -s, y)),
            [giro[0], -giro[1], -giro[2]] if giro else None, [-pivo[0], pivo[1], pivo[2]] if pivo else None)


def mistura(a, b, k):
    k = max(0, min(1, k))
    return tuple(round(a[i] + (b[i] - a[i]) * k) for i in range(3))


# ---------------------------------------------------------------- tecido
def prega(c, s, y, larg=3.0, sem=0):
    """três tons em pregas que descem"""
    k = ((s + .06 * (12 - y) * (1 if s > 0 else -1) + sem) / larg) % 1
    return tom(c, .09) if k < .2 else tom(c, -.17) if k > .8 else c


def estrela(s, y, sem=0, passo=3.4, chance=.5, cores=("ffd966", "58e0ee")):
    """céu bordado: cruzes pequenas e pontos, um por casa da grade. Devolve (cor, True) ou None"""
    i, j = math.floor((s + 40 + sem) / passo), math.floor((y + 40) / passo)
    if acaso("e", sem, i, j) > chance: return None
    cs = (i + .25 + .5 * acaso("ex", sem, i, j)) * passo - 40 - sem
    cy = (j + .25 + .5 * acaso("ey", sem, i, j)) * passo - 40
    ds, dy = abs(s - cs), abs(y - cy)
    cor = hexc(cores[int(acaso("ec", sem, i, j) * len(cores) * .999)])
    if ds <= .3 and dy <= .3: return (tom(cor, .35), True)
    if acaso("eg", sem, i, j) > .45 and ((ds <= .3 and dy <= .8) or (dy <= .3 and ds <= .8)): return (cor, True)
    return None


def meia_lua(s, y, cs, cy, r=1.1, cor=OUROC):
    d = math.hypot(s - cs, y - cy)
    if d <= r and math.hypot(s - cs - r * .55, y - cy - r * .25) > r * .85: return (hexc(cor), True)


def fio(cor=OURO, claro=OUROC, brilha=True):
    """debrum: face inteira de metal; o alto pega a luz"""
    c, k = hexc(cor), hexc(claro)
    def t(f, s, y):
        q = k if f == "up" or int((s + 40) * 1.0 + y * 2) % 7 == 0 else tom(c, -.25) if f == "down" else c
        return (q, True) if brilha else q
    return t


def chapado(h, k=0):
    c = hexc(h)
    return lambda f, s, y: tom(c, .14 if f == "up" else -.35 if f == "down" else k)


def liso_pregas(h, larg=3.0, sem=0, sombra=None):
    c = hexc(h)
    def t(f, s, y):
        if f == "up": return tom(c, .13)
        if f == "down": return tom(c, -.4)
        q = prega(c, s, y, larg, sem)
        if sombra is not None and y > sombra: q = tom(q, -.3)
        return q
    return t


def remendos(base, lista):
    """(face ou '*', s0, y0, largura, altura, cor): pano costurado com pontos claros"""
    def t(f, s, y):
        q = base(f, s, y)
        if q is None: return q
        for face, s0, y0, w, h, cor in lista:
            if (face == "*" or f == face) and s0 <= s < s0 + w and y0 <= y < y0 + h:
                c = hexc(cor)
                if s < s0 + .5 or s >= s0 + w - .5 or y < y0 + .5 or y >= y0 + h - .5:
                    return hexc("c2ab82") if int((s + y + 40) * 2) % 4 == 0 else tom(c, -.4)
                return c
        return q
    return t


# ---------------------------------------------------------------- chapéu pontudo
def chapeu(A, pano_, faixa, lado=-1, aba=9.4, y=30.5, faixa_brilha=False, enfeite=None, beira=None, alto=1.0):
    """aba em três caixas cruzadas (contorno em degraus, como no desenho), faixa, copa em degraus e a ponta que dobra
    para `lado` (-1 = esquerda de quem olha) e cai em gancho. `pano_(f, s, y)` pinta o feltro."""
    def aba_(f, s, z):
        q = pano_(f, s, y + 1)
        if f == "down": return tom(q[0] if len(q) == 2 else q, -.45)
        return q
    a, m = aba, aba * .66
    for k, (x, z) in enumerate(((a, m * .78), (m * .78, a), (m * 1.1, m * 1.1))):
        d = .06 * k
        bloco(A, "elmo", "head", (-x, y - d, -z), (x, y + .75 - d * .5, z), aba_)
    if beira:
        bloco(A, "elmo", "head", (-a - .3, y - .2, -m * .55), (-a + .5, y + .55, m * .55), beira)
        bloco(A, "elmo", "head", (a - .5, y - .2, -m * .55), (a + .3, y + .55, m * .55), beira)
        bloco(A, "elmo", "head", (-m * .55, y - .24, -a - .3), (m * .55, y + .5, -a + .5), beira)
        bloco(A, "elmo", "head", (-m * .55, y - .24, a - .5), (m * .55, y + .5, a + .3), beira)
    # copa: (meia-largura, y0, y1, desvio x, desvio z)
    H = lambda h: y + (h - 30.5) * (alto if h > 33 else 1)
    degraus = [(5.0, 30.9, 34.2, 0, 0), (4.0, 33.2, 36.6, .4, .2), (3.05, 35.9, 38.8, 1.2, .5), (2.2, 38.2, 40.6, 2.3, .9)]
    for i, (w, y0, y1, dx, dz) in enumerate(degraus):
        bloco(A, "elmo", "head", (lado * dx - w, H(y0) + (y - 30.5) * 0, -w + dz), (lado * dx + w, H(y1), w + dz), pano_)
    for x0, x1, y0, y1, z0, z1 in ((2.0, 5.6, 39.6, 42.1, .1, 2.5), (4.6, 7.4, 40.0, 41.8, .4, 2.3), (6.4, 8.2, 37.7, 40.5, .6, 2.1), (7.0, 8.0, 36.4, 38.1, .9, 1.8)):
        xs = sorted((lado * x0, lado * x1))
        bloco(A, "elmo", "head", (xs[0], H(y0), z0), (xs[1], H(y1), z1), pano_)
    bloco(A, "elmo", "head", (-5.2, y + .7, -5.2), (5.2, y + 2.0, 5.2), faixa)
    if enfeite: enfeite(A)


def anel(A, yc, raio=7.6, cx=0.0, inclina=(9, 0, -7)):
    """o anel dourado que flutua na ponta do chapéu (16 gomos, inclinado)"""
    n, piv = 16, (cx, yc, 0)
    T = _rot(*inclina)
    meio = math.tan(math.pi / n) * raio + .25
    for i in range(n):
        M = T @ _rot(0, i * 360 / n, 0)
        g = .02 * (i % 2)
        tinta = lambda f, u, v, W, H, i=i: (hexc(OUROC if f == "up" or i % 4 == 0 else OURO), True)
        solto(A, "elmo", "head", (cx - meio, yc - .35 + g, -raio - .4), (cx + meio, yc + .35 + g, -raio + .4), tinta, M, piv)
    for x, dy, z in ((-raio - 1.2, .9, -1.5), (raio + 1.0, -.6, 2.0), (2.5, 1.4, -raio - .6)):
        solto(A, "elmo", "head", (cx + x - .3, yc + dy - .3, z - .3), (cx + x + .3, yc + dy + .3, z + .3), lambda f, u, v, W, H: (hexc(OUROC), True), T, piv)


# ---------------------------------------------------------------- corpo
def pernas(A, cor="17131f"):
    """forro das pernas (a skin não aparece sob a túnica) e o cós"""
    dois(A, "calca", "rightLeg", (-4.2, .4, -2.32), (.16, 12.3, 2.32), liso_pregas(cor, 2.4))
    bloco(A, "calca", "body", (-4.6, 11.4, -2.72), (4.6, 12.9, 2.72), chapado(cor, .05))


def botas(A, cor="3b2519", cano="4e3423", sola="23160f", alto=4.6, bico=-3.4, fivela=PRATA):
    dois(A, "bota", "rightLeg", (-4.45, .1, -2.65), (-.14, alto, 2.65), chapado(cor))
    dois(A, "bota", "rightLeg", (-4.65, alto - .5, -2.85), (-.18, alto + .9, 2.85), chapado(cano, .02))
    dois(A, "bota", "rightLeg", (-4.55, 0, bico), (-.2, 1.7, 2.8), chapado(sola, .08))
    dois(A, "bota", "rightLeg", (-3.3, alto - .25, -3.2), (-1.3, alto + .65, -2.8), lambda f, s, y: hexc(cano) if abs(s + 2.3) < .45 else hexc(fivela))


def fecha(A):
    descola(A)
