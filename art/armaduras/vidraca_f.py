"""Vidraça Partida, corte feminino (visual 1): vestido preto de coluna com cacos de vitral cravados, capuz com coroa de ferro
e um leque de cacos (rubi, âmbar, safira) em cada ombro. As peças de vidro são placas finas com o caco recortado na pintura:
chumbo de 1 px na borda, 2 ou 3 tons por caco. Os outros conjuntos de vidraça usam os ajudantes daqui."""
import math
from kit import *

PANO, PANO2, FUNDO = "1c181f", "131016", "0b090d"
FERRO, FERRO2, FERROC = "3d3945", "26232c", "6c6676"
CHUMBO = "150f16"
VIDRO = {  # (claro, meio, fundo, luz)
    "rubi": ("c42c46", "961738", "640e2a", "ff6a68"),
    "vinho": ("933052", "701c40", "4a102c", "e24a62"),
    "ambar": ("d08c2e", "a8601e", "743a18", "ffd66e"),
    "safira": ("3b55ac", "27378a", "1a2260", "6fa8ff"),
    "roxo": ("6c2f72", "4e1f58", "34143c", "c862c8"),
}


def mundo(x0, x1, y0, y1, fn, z0=0., z1=1.):
    """pinta pela posição no mundo: fn(face, x, y). Nas laterais o `x` é a profundidade z. Assim o desenho atravessa várias caixas."""
    def t(f, u, v, W, H):
        if f in ("up", "down"): return fn(f, None, None)
        y = y1 - (v + .5) * (y1 - y0) / H
        if f == "north": return fn(f, x1 - (u + .5) * (x1 - x0) / W, y)
        if f == "south": return fn(f, x0 + (u + .5) * (x1 - x0) / W, y)
        return fn(f, z0 + (u + .5) * (z1 - z0) / W, y)
    return t


def _dist(px, py, a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]; L = dx * dx + dy * dy
    t = max(0., min(1., ((px - a[0]) * dx + (py - a[1]) * dy) / L)) if L else 0.
    return math.hypot(px - a[0] - t * dx, py - a[1] - t * dy)


def _dentro(px, py, pts):
    d = False
    for a, b in zip(pts, pts[1:] + pts[:1]):
        if (a[1] > py) != (b[1] > py) and px < a[0] + (py - a[1]) / (b[1] - a[1]) * (b[0] - a[0]): d = not d
    return d


def caco(base, ponta, larg, cor, veio=False, barriga=.62, torto=.12):
    """um caco comprido: raiz estreita, barriga perto de `barriga`, ponta aguda"""
    bx, by = base; dx, dy = ponta[0] - bx, ponta[1] - by; L = math.hypot(dx, dy); nx, ny = -dy / L, dx / L
    q = lambda t, s: (bx + dx * t + nx * s * larg, by + dy * t + ny * s * larg)
    pts = [q(0, .28), q(barriga - torto, .52), q(1, 0), q(barriga + torto, -.48), q(0, -.28)]
    return dict(pts=pts, cor=cor, eixo=(base, ponta), veio=veio)


def poli(pts, cor, veio=False):
    """caco de forma livre; o eixo vai do primeiro ponto ao mais distante dele"""
    longe = max(pts, key=lambda p: math.dist(p, pts[0]))
    return dict(pts=list(pts), cor=cor, eixo=(pts[0], longe), veio=veio)


def cor_do_caco(cacos, x, y, chumbo=.5):
    """cor no ponto (x, y) da pilha de cacos (o último da lista fica por cima), ou None fora de todos"""
    for k in reversed(cacos):
        pts = k["pts"]
        if not _dentro(x, y, pts): continue
        if min(_dist(x, y, a, b) for a, b in zip(pts, pts[1:] + pts[:1])) < chumbo: return hexc(CHUMBO)
        claro, meio, escuro, luz = map(hexc, VIDRO[k["cor"]])
        a, b = k["eixo"]; dx, dy = b[0] - a[0], b[1] - a[1]; L2 = dx * dx + dy * dy
        t = ((x - a[0]) * dx + (y - a[1]) * dy) / L2; s = ((x - a[0]) * -dy + (y - a[1]) * dx) / math.sqrt(L2)
        if k["veio"] and abs(s) < .3 and .34 < t < .72: return (luz, True)
        if t < .26: return escuro
        return claro if s > 0 else meio
    return None


def leque(cacos, x0, x1, y0, y1, chumbo=.5):
    """material de uma placa fina (z qualquer) que mostra os cacos, em coordenadas do mundo do lado direito"""
    def fn(f, x, y):
        if x is None or f in ("east", "west"): return None
        return cor_do_caco(cacos, x, y, chumbo)
    return mundo(x0, x1, y0, y1, fn)


def vara(A, peca, osso, a, b, e, tinta, e2=None):
    """caixa fina de a até b"""
    d = [q - r for q, r in zip(b, a)]; L = math.sqrt(sum(q * q for q in d)); m = [(q + r) / 2 for q, r in zip(a, b)]
    giro = [round(-math.degrees(math.asin(d[2] / L)), 2), 0, round(math.degrees(math.atan2(-d[0], d[1])), 2)]
    e2 = e2 or e
    A.caixa(peca, osso, (m[0] - e / 2, m[1] - L / 2, m[2] - e2 / 2), (m[0] + e / 2, m[1] + L / 2, m[2] + e2 / 2), tinta, giro, m)


def descola(A):
    """empurra .05 para fora a face que caia no mesmo plano de outra (mesmo osso, caixas sem giro)"""
    C = [c for c in A.cubos if not c["giro"]]
    for _ in range(12):
        mexeu = False
        for i, a in enumerate(C):
            for b in C[i + 1:]:
                if a["osso"] != b["osso"]: continue
                for k in range(3):
                    if not all(min(a["ate"][j], b["ate"][j]) - max(a["de"][j], b["de"][j]) > .05 for j in range(3) if j != k): continue
                    for lado, s in (("de", -1), ("ate", 1)):
                        if abs(a[lado][k] - b[lado][k]) < .045: b[lado][k] = a[lado][k] + s * .05; mexeu = True
        if not mexeu: return


def tecido(sem=0, base=PANO, dobra=6):
    """pano preto com pregas longas que seguem o x do mundo"""
    c = hexc(base)
    def fn(f, x, y):
        if x is None: return tom(c, .08 if f == "up" else -.4)
        k = int((x + 20 + sem) * 2) % dobra
        col = tom(c, .09) if k == 0 else tom(c, -.38) if k == dobra - 2 else tom(c, -.18) if k == dobra - 1 else c
        return col
    return fn


def pano_com_cacos(cacos, sem=0, base=PANO, chumbo=.45, trinca=()):
    """pano preto pintado por cima com cacos cravados e trincas acesas [(a, b, cor)]"""
    fundo = tecido(sem, base)
    def fn(f, x, y):
        if x is None: return fundo(f, x, y)
        q = cor_do_caco(cacos, x, y, chumbo)
        if q: return q
        for a, b, cor in trinca:
            if _dist(x, y, a, b) < .27: return (hexc(VIDRO[cor][3 if (x + y) % 1.6 < .8 else 0]), True)
        return fundo(f, x, y)
    return fn


def ferro(f, u, v, W, H):
    c = hexc(FERRO)
    if f == "up": return hexc(FERROC)
    if f == "down" or v == H - 1: return hexc(FERRO2)
    return tom(c, .12) if v == 0 else c


def espeto(f, u, v, W, H):
    if f == "up": return tom(hexc(FERROC), .25)
    t = v / max(1, H - 1)
    return tom(hexc(FERROC), .12) if t < .3 else hexc(FERRO) if t < .75 else hexc(FERRO2)


def cristal(cor):
    """ponta de vidro em caixa: chumbo na borda, dois tons"""
    claro, meio, escuro, _ = map(hexc, VIDRO[cor])
    def t(f, u, v, W, H):
        if f in ("up", "down"): return claro
        d = min(u, W - 1 - u)
        if v < 3 and d + v < 2: return None
        if (W > 2 and u in (0, W - 1)) or v == H - 1: return hexc(CHUMBO)
        return escuro if v > H * .66 else claro if u < W / 2 else meio
    return t


def coroa(A, pontas, y=32.3, r=5.3):
    """aro de ferro e espetos; `pontas` = [(x, z, altura, grossura)]"""
    c = A.caixa
    aro = lambda f, u, v, W, H: hexc(FERROC) if v == 0 or f == "up" else hexc(FERRO2) if v == H - 1 or (u % 5 == 2) else hexc(FERRO)
    c("elmo", "head", (-r - .15, y, -r - .35), (r + .15, y + 1.3, -r + .25), aro)
    c("elmo", "head", (-r - .15, y, r - .25), (r + .15, y + 1.3, r + .35), aro)
    A.par("elmo", "head", (-r - .35, y + .03, -r + .1), (-r + .25, y + 1.27, r - .1), aro)
    for x, z, h, e in pontas:
        c("elmo", "head", (x - e / 2, y + 1.0, z - e / 2), (x + e / 2, y + h, z + e / 2), espeto)
        if e >= .8: c("elmo", "head", (x - .22, y + h - .05, z - .22), (x + .22, y + h + 1.1, z + .22), espeto)


# ---------------------------------------------------------------- o vestido
# cacos cravados na saia, (x, y) do mundo na frente; x negativo = direita da personagem
def _lasca(x, y, w, h, cor, incl=0., veio=False):
    """caco solto, irregular"""
    w, h = w * 1.18, h * 1.15
    return poli([(x + incl, y + h), (x + w * .6, y + h * .25), (x + w * .15 - incl, y - h * .6), (x - w * .55, y + h * .1)], cor, veio)


SAIA_F = [
    _lasca(-3.1, 10.6, 2.0, 2.1, "rubi", .2, True), _lasca(-1.9, 9.0, 1.6, 1.4, "vinho"), _lasca(-4.6, 7.4, 1.8, 2.4, "vinho", -.3),
    _lasca(-2.3, 6.0, 1.9, 2.5, "rubi", .4, True), _lasca(-3.9, 3.4, 1.7, 2.9, "rubi", -.2), _lasca(-5.8, 4.4, 1.4, 1.7, "ambar", .2),
    _lasca(3.3, 11.2, 1.8, 1.8, "ambar", -.3), _lasca(4.2, 9.6, 1.6, 2.0, "rubi", .2), _lasca(2.6, 8.6, 1.5, 1.3, "safira"),
    _lasca(3.2, 6.2, 2.1, 2.8, "rubi", -.4, True), _lasca(4.6, 3.9, 2.0, 2.6, "vinho", .3), _lasca(5.9, 6.4, 1.3, 1.6, "rubi"),
]
TRINCAS_F = (((-3.0, 10.0), (-1.7, 9.4), "rubi"), ((-1.9, 8.4), (-2.3, 7.4), "rubi"), ((3.1, 10.4), (4.0, 10.2), "ambar"),
             ((2.7, 8.0), (3.3, 7.3), "rubi"), ((-4.4, 6.0), (-3.8, 5.0), "rubi"))
SAIA_T = [_lasca(-3.4, 9.0, 1.6, 2.0, "vinho", -.2), _lasca(-1.6, 6.6, 1.5, 1.8, "rubi", .3, True), _lasca(2.6, 8.0, 1.7, 2.2, "rubi", -.3),
          _lasca(4.2, 4.4, 1.6, 2.2, "ambar", .2), _lasca(-4.6, 3.6, 1.8, 2.3, "vinho", .2), _lasca(1.0, 3.2, 1.3, 1.7, "safira")]
SAIA_L = [_lasca(-1.2, 9.6, 1.9, 2.4, "rubi", .2, True), _lasca(1.3, 7.6, 1.6, 2.0, "vinho", -.2), _lasca(-.6, 4.4, 2.0, 3.0, "rubi", .3),
          _lasca(1.8, 3.2, 1.4, 1.8, "ambar", -.2),
          _lasca(-4.4, 5.4, 1.8, 2.6, "vinho", -.3), _lasca(-5.6, 2.4, 1.6, 2.0, "rubi", .2), _lasca(4.2, 6.0, 1.7, 2.6, "rubi", .3, True),
          _lasca(5.6, 2.6, 1.6, 2.2, "vinho", -.2), _lasca(-3.4, 8.4, 1.3, 1.8, "safira")]


def saia(A, aneis, cacos_f=SAIA_F, cacos_t=SAIA_T, cacos_l=SAIA_L, trincas=TRINCAS_F, nervura=True):
    """anéis sobrepostos, metade em cada perna; o desenho segue o mundo. anéis = (y1, y0, meia-largura, frente, costas)"""
    c = A.caixa
    ff, ft, fl = pano_com_cacos(cacos_f, 0, chumbo=.34, trinca=trincas), pano_com_cacos(cacos_t, 2), pano_com_cacos(cacos_l, 4, PANO2)

    def nerv(fn):
        def t(f, x, y):
            if x is not None and nervura:
                # o pano do meio da frente: duas costuras que se abrem para a barra
                d = abs(x) - (.55 + (12.6 - y) * .2)
                if abs(d) < .28: return hexc("2e2933")
                if -.75 < d <= -.28: return hexc(FUNDO)
            return fn(f, x, y)
        return t
    for i, (y1, y0, m, fr, co) in enumerate(aneis):
        th = .7 if i == 0 else round(max(.7, m - aneis[i - 1][2] + .5), 2)
        g = .03 * (i % 2)
        ef = max(.6, th * .7, fr - (aneis[i - 1][3] if i else fr) + .45)     # o degrau de baixo entra sob o de cima, também em z
        ec = max(.6, th * .9, co - (aneis[i - 1][4] if i else co) + .45)
        for osso, x0, x1 in (("saia_r", -m, .75), ("saia_l", -.75, m)):
            z = -fr - g - (.06 if osso == "saia_l" else 0)
            c("calca", osso, (x0, y0, z), (x1, y1, z + ef), mundo(x0, x1, y0, y1, nerv(ff)))
            zc = co + .1 + g + (.06 if osso == "saia_l" else 0)
            a, b = (x0, .7) if osso == "saia_r" else (-.7, x1)
            c("calca", osso, (a + (.12 if a < 0 else 0), y0 + .02, zc - ec), (b - (.12 if b > 0 else 0), y1 - .02, zc), mundo(a, b, y0, y1, ft))
        for osso, s in (("saia_r", -1), ("saia_l", 1)):
            a, b = sorted((s * (m + .05), s * (m - th)))
            c("calca", osso, (a - g, y0 + .04, -fr + .55), (b + g, y1 - .04, co - .4), mundo(a, b, y0 + .04, y1 - .04, fl, -fr + .55, co - .4))


# a saia é funda como larga na barra: de perfil vai de z -7.6 a 7.5
ANEIS = [(12.8, 10.6, 4.75, 3.0, 3.1), (10.8, 8.2, 5.0, 3.5, 3.7), (8.4, 5.8, 5.35, 4.3, 4.4),
         (6.0, 3.6, 5.8, 5.3, 5.4), (3.8, 1.6, 6.35, 6.45, 6.4), (1.8, .2, 7.0, 7.6, 7.45)]


def asas(A):
    """os leques: duas placas por ombro, a de trás mais aberta para trás, mais cacos soltos na raiz"""
    r = (-3.0, 23.0)
    fundo = [caco(r, (-8.4, 34.4), 3.4, "vinho"), caco((-5, 23.0), (-15.6, 34.6), 3.0, "vinho"), caco((-6, 22.4), (-19.6, 28.6), 3.4, "vinho"),
             caco((-6, 21.4), (-17.0, 18.6), 3.6, "vinho"), caco((-4, 21), (-9.6, 13.8), 3.4, "vinho")]
    frente = [caco((-4, 24.0), (-11.2, 33.2), 3.2, "rubi"), caco((-4.5, 23.8), (-20.0, 33.0), 4.4, "rubi", True), caco((-5.0, 21.8), (-17.4, 20.8), 3.8, "rubi"),
              caco((-5.0, 21.0), (-12.6, 13.6), 3.8, "ambar", True), caco((-5.0, 21.4), (-15.4, 17.0), 3.4, "rubi"),
              caco((-4.6, 23.0), (-14.6, 29.4), 3.6, "ambar"),
              caco((-5.0, 22.4), (-19.6, 25.0), 3.8, "ambar", True), caco((-5.0, 22.0), (-13.6, 23.0), 2.6, "vinho"),
              poli([(-3.4, 25.2), (-8.0, 26.8), (-10.4, 23.6), (-6.4, 20.8), (-3.0, 21.8)], "rubi", True),
              poli([(-3.6, 24.4), (-6.6, 29.0), (-8.6, 26.6), (-6.0, 24.0)], "ambar")]
    for lista, z, yaw in ((fundo, 5.3, -21), (frente, 4.25, -9)):
        A.par("peito", "body", (-20.5, 13.0, z), (-2.4, 35.5, z + .3), leque(lista, -20.5, -2.4, 13.0, 35.5), [0, yaw, 0], [-2.4, 23, z])
    # volume na raiz: três cristais saindo das costas
    for a, b, e, cor in (((-2.6, 21.5, 3.0), (-7.0, 26.6, 6.6), 1.3, "rubi"), ((-2.8, 20.8, 3.0), (-8.4, 18.0, 6.2), 1.2, "vinho"),
                         ((-2.2, 22.5, 3.0), (-4.6, 29.6, 5.4), 1.1, "ambar")):
        for s in (1, -1):
            vara(A, "peito", "body", (a[0] * s, a[1], a[2]), (b[0] * s, b[1], b[2]), e, cristal(cor), .7)
    A.caixa("peito", "body", (-3.4, 19.8, 2.4), (3.4, 23.6, 4.45), por(ferro, south=desenho(
        ["kkkkkkkkkkkkk", "kRrkAAkBBkRRk", "kRRkAakBbkrRk", "kkRRkaakbkRkk", "kkkRkkrkkkRkk", "kkkkkkkkkkkkk"],
        {"k": CHUMBO, "R": "b5253f", "r": "8a1532", "A": "d39434", "a": "ad6a24", "B": "3b55ac", "b": "27378a"})))


def monta(A):
    c, p = A.caixa, A.par
    v = lambda *a: vara(A, *a)

    # ---- elmo: capuz fundo, aberto no rosto, e a coroa de ferro
    cap = tecido(1, PANO)
    boca = desenho(["                  ", "     dddddddd     ", "...dddddddddddd...", "...ddd      ddd...", "...dd        dd...",
                    "...dd        dd...", "...d          d...", "...d          d...", "...d          d...", "...d          d...",
                    "...d          d...", "...dd         d...", "...dd        dd...", "....d        d....", "....dd      dd....",
                    "....dd      dd....", "....dd      dd....", ".....d      d....."], {"d": "332d3a"}, base=couro(PANO))
    def frente(f, u, v, W, H):
        if f == "down": return None
        if f in ("north", "south") and min(u, W - 1 - u) + v < 3: return None
        return por(liso(PANO), north=boca, south=boca)(f, u, v, W, H)
    c("elmo", "head", (-4.9, 23.6, -5.25), (4.9, 32.6, -4.85), frente)

    def aba(f, u, v, W, H):
        """lateral do capuz: o alto da frente é chanfrado, para não ler como caixote"""
        if f in ("east", "west"):
            if v < 4 and min(u, W - 1 - u) + v < 4: return None
        return mundo(-5.35, -4.8, 23.6, 32.2, cap, -4.9, 4.9)(f, u, v, W, H)
    p("elmo", "head", (-5.35, 23.6, -4.9), (-4.8, 32.2, 4.9), aba)
    c("elmo", "head", (-5.3, 22.6, 4.8), (5.3, 31.8, 5.35), mundo(-5.3, 5.3, 22.6, 31.8, cap))
    c("elmo", "head", (-4.6, 31.8, 4.6), (4.6, 32.6, 5.6), liso(PANO))
    c("elmo", "head", (-4.95, 32.15, -5.15), (4.95, 32.95, 5.1), liso(PANO))
    c("elmo", "head", (-3.6, 32.9, -3.6), (3.6, 33.7, 3.8), liso(PANO2))
    c("peito", "body", (-4.3, 22.9, -3.35), (4.3, 24.45, -2.5), por(liso(PANO2), north=desenho(
        ["dddddd......dddddd", "..ddd........ddd..", "....dd......dd....", "......dddddd......"], {"d": "332d3a"}, base=liso(PANO2))))
    coroa(A, [(-5.1, -5.2, 6.4, .9), (-3.3, -5.4, 3.0, .6), (-1.7, -5.4, 4.6, .6), (.1, -5.55, 6.4, .9), (1.8, -5.4, 3.2, .6),
              (3.4, -5.4, 5.0, .7), (5.1, -5.2, 6.0, .9), (-5.4, -2.0, 3.4, .7), (5.4, -1.6, 4.4, .7), (-5.4, 1.4, 5.0, .7),
              (5.4, 2.0, 3.0, .6), (-5.2, 4.8, 5.4, .9), (5.2, 4.8, 4.2, .9), (-1.6, 5.4, 3.6, .7), (1.8, 5.4, 5.0, .7)], y=30.9)
    c("elmo", "head", (-.6, 30.7, -6.0), (.6, 32.5, -5.5), cristal("rubi"))

    # ---- peito: corpete preto de gola alta, decote em V de renda com cacos
    def renda(f, x, y):
        if x is None: return hexc(PANO)
        if f == "north":
            meio = (y - 19.2) * .62
            if abs(x) < meio - .45:   # o colo: renda escura com poucos furos
                if (int(x * 2 + 20) + int(y * 2)) % 4 == 0 and int(y * 2) % 2 == 0: return None
                return hexc("3b2a35") if (int(x * 2 + 20) + int(y * 2)) % 2 else hexc("2a1f29")
            if abs(x) < meio: return hexc("332d3a")
        return tecido(3)(f, x, y)
    cacos_peito = [poli([(-3.2, 24.2), (-1.7, 23.0), (-1.2, 20.4), (-3.1, 22.0)], "rubi"), poli([(-1.7, 21.8), (.1, 20.2), (-.3, 18.0), (-1.9, 20.0)], "vinho"),
                   poli([(3.2, 24.2), (1.7, 22.8), (1.2, 20.6), (3.1, 22.0)], "rubi", True), poli([(1.6, 21.6), (-.1, 20.0), (.4, 17.9), (2.0, 19.8)], "rubi", True),
                   poli([(-3.9, 18.6), (-2.0, 17.4), (-2.2, 14.8), (-3.9, 16.4)], "vinho"), poli([(-2.8, 15.6), (-1.0, 14.6), (-1.8, 12.8)], "rubi"),
                   poli([(3.9, 18.2), (2.0, 17.0), (2.3, 14.8), (3.9, 16.2)], "safira"), poli([(2.8, 15.2), (.9, 14.2), (1.9, 12.6), (3.2, 13.5)], "rubi", True),
                   poli([(-.9, 17.8), (.9, 17.2), (.1, 14.6)], "ambar")]

    def corpo(f, x, y):
        if x is not None and f == "north":
            q = cor_do_caco(cacos_peito, x, y, .22)
            if q: return q
            if y < 18.8 and abs(abs(x) - (.9 + (y - 13) * .22)) < .27: return hexc("332d3a")    # costuras que afinam a cintura
            if y > 19 or abs(x) < (y - 19.2) * .62: return renda(f, x, y)
        return renda(f, x, y) if x is None or f == "north" and y > 19 else tecido(3)(f, x, y)
    c("peito", "body", (-4.4, 12.7, -2.5), (4.4, 24.3, 2.5), mundo(-4.4, 4.4, 12.7, 24.3, corpo))
    p("peito", "body", (-4.2, 18.4, -3.15), (-.6, 20.8, -2.4), mundo(-4.2, -.6, 18.4, 20.8, corpo))   # busto
    p("peito", "body", (-4.7, 23.2, -3.0), (-2.5, 24.7, -2.0), liso(PANO), [0, 0, 18])             # lapela da gola
    c("peito", "body", (-4.0, 23.3, 1.9), (4.0, 25.4, 2.9), liso(PANO2))                            # gola atrás
    c("peito", "body", (-4.6, 12.3, -2.95), (4.6, 13.6, 2.95), couro(FERRO2, FERROC))
    c("peito", "body", (-1.0, 11.9, -3.5), (1.0, 14.0, -2.9), por(ferro, north=desenho(["kkkk", "kRrk", "kRrk", "kkkk"], {"k": FERRO, "R": "c8324c", "r": "8a1532"})))

    # ---- ombreiras de ferro com vidro e mangas justas
    ombro = desenho(["ffffffffff", "fkRkBBkRkf", "fkRrkBkrRf", "kkkkkkkkkk"], {"f": FERROC, "k": CHUMBO, "R": "b5253f", "r": "8a1532", "B": "3b55ac"})
    p("peito", "rightArm", (-9.2, 23.3, -3.0), (-4.3, 24.9, 3.0), por(ferro, north=ombro, south=ombro, west=ombro, east=ombro), [0, 0, 8], [-4.3, 24, 0])
    p("peito", "rightArm", (-8.4, 24.6, -2.3), (-5.0, 25.7, 2.3), por(ferro, up=desenho(["kRrk", "kRRk", "kBbk", "kbbk"], {"k": CHUMBO, "R": "b5253f", "r": "8a1532", "B": "3b55ac", "b": "27378a"})), [0, 0, 8], [-4.3, 24, 0])
    manga = mundo(-8.35, -3.7, 13.6, 23.6, pano_com_cacos([poli([(-7.8, 22.2), (-6.0, 20.8), (-6.8, 18.0), (-8.0, 19.8)], "rubi")], 5, "2b2531"))
    p("peito", "rightArm", (-8.35, 13.6, -2.33), (-3.7, 23.6, 2.33), manga)
    p("peito", "rightArm", (-8.55, 13.4, -2.55), (-3.72, 15.6, 2.55), por(couro(PANO2), up=liso(FERRO)))
    p("peito", "rightArm", (-8.65, 15.3, -2.65), (-3.74, 15.9, 2.65), ferro)
    asas(A)

    # ---- calça: forro, cintura e a saia de coluna com cacos; lascas soltas nos lados
    p("calca", "rightLeg", (-4.25, .4, -2.32), (.16, 12.3, 2.32), liso(PANO2, False))
    c("calca", "body", (-4.65, 11.2, -2.85), (4.65, 12.9, 2.85), mundo(-4.65, 4.65, 11.2, 12.9, tecido()))
    saia(A, ANEIS)
    # lascas que escapam da saia pelos lados (placas em pé, um pouco abertas)
    for s, osso in ((1, "saia_r"), (-1, "saia_l")):
        for x, y, z, w, h, cor, rz in ((-5.5, 10.2, -1.6, 2.6, 4.6, "vinho", -16), (-6.6, 7.0, -2.6, 2.8, 5.8, "rubi", -12), (-7.1, 4.6, .8, 2.6, 5.4, "rubi", -18)):
            k = [caco((x + .6, y + h * .75), (x - .5, y - h * .5), w, cor, cor == "rubi" and y < 8, .45)]
            fn = leque(k, x - w / 2 - .3, x + w / 2 + .3, y - h * .55, y + h * .8)
            a, b = sorted((s * (x - w / 2 - .3), s * (x + w / 2 + .3)))
            t = fn if s == 1 else (lambda g: lambda f, u, v, W, H: g(f, W - 1 - u, v, W, H))(fn)
            c("calca", osso, (a, y - h * .55, z), (b, y + h * .8, z + .3), t, [0, 0, rz * s], [s * x, y + h * .5, z])

    # ---- botas: pretas, com um caco no peito do pé
    p("bota", "rightLeg", (-4.45, .1, -2.6), (-.16, 6.4, 2.6), couro(PANO, FERRO))
    p("bota", "rightLeg", (-4.6, 5.8, -2.75), (-.12, 6.8, 2.75), ferro)
    p("bota", "rightLeg", (-4.4, 0, -4.0), (-.3, 1.7, -2.4), couro(PANO2))
    p("bota", "rightLeg", (-3.3, 1.6, -3.0), (-1.3, 4.4, -2.55), cristal("rubi"))
    descola(A)
