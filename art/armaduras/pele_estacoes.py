"""Pele das Estações, corte masculino: capuz de musgo com o rosto na sombra e um manto de folhas em escamas que atravessa o
ano dos ombros à barra: verde, ouro, fogo, terra, geada e casca. Os ombros são folhas caídas, sem blocos."""
from kit import *
from bruxa_pantano_f import cone, dente
from pele_estacoes_f import *
from sol_morto_f import descola

BROTO = ("7ab836", "5c9428", "8fc648", "4e8424")
MUSGO_ = ("6c8a2a", "58761f", "7c9632", "4a6a20")
AMARELO = ("e8b830", "d29a1e", "f0c844", "c8a024")
FOGO2 = ("c4501a", "a8300f", "d8641c", "962a14")
BARRO = ("8c3416", "70301a", "7a2414", "5e3018")
NEVE = ("e6eef2", "c2d2de", "f4f7f8", "a6bccc")
AZUL = ("8aa6bc", "6a879e", "a2bccd", "58717f")
PALHA = ("6e6258", "544a42", "7e7268", "443c36")


def _liso_ruido(a, b, escala, sem):
    """ruído suave: valores em grade interpolados, para manchas grandes sem quadriculado"""
    a, b = a / escala + 40, b / escala + 40
    i, j = int(a), int(b); fa, fb = a - i, b - j
    v = lambda x, y: acaso("lr", sem, x, y)
    return (v(i, j) * (1 - fa) + v(i + 1, j) * fa) * (1 - fb) + (v(i, j + 1) * (1 - fa) + v(i + 1, j + 1) * fa) * fb


def musgo_suave(de, ate, sem=0, claro=0.):
    """musgo em manchas grandes, calculadas no mundo para continuarem de uma caixa à outra"""
    tons = [hexc(h) for h in ("444a24", "565c2c", "677034", "737a38")]
    def t(f, u, v, W, H):
        x = de[0] + (u + .5) / PPU if f not in ("east", "west") else de[0]
        y = ate[1] - (v + .5) / PPU if f not in ("up", "down") else ate[1]
        z = de[2] + (u + .5) / PPU if f in ("east", "west") else de[2] + (v + .5) / PPU if f in ("up", "down") else (de[2] if f == "north" else ate[2])
        n = _liso_ruido(x + z * .8, y + z * .5, 2.6, 7) * .7 + _liso_ruido(x - z, y, 1.3, 9) * .3
        k = max(0, min(2.999, (n - .22) * 5.4)); i = int(k); q = k - i
        c = tuple(round(tons[i][n_] * (1 - q) + tons[i + 1][n_] * q) for n_ in range(3))
        if f == "up": return tom(c, .1)
        if f == "down": return tom(c, -.45)
        if v == H - 1: c = tom(c, -.3)
        return tom(c, claro) if claro else c
    return t


def estacao_em_folhas(pal, seguinte, sem, y1, y0, larg=3.1, ponta=2.2, desl=0.):
    """fileira de folhas em que algumas já mudaram para a estação seguinte: a fronteira sai irregular"""
    a, b = renque(pal, sem, y1, y0, larg, ponta, desl), renque(seguinte, sem, y1, y0, larg, ponta, desl)
    def q(s, y):
        k = int(math.floor((s + 60 + desl) / larg))
        return (b if acaso("mud", sem, k) < .32 else a)(s, y)
    return q


def meio_aberto(y):
    return max(0, (9.4 - y) * .3)


def monta(A):
    c, p = A.caixa, A.par

    def bloco(peca, osso, de, ate, sem=0, claro=0.):
        c(peca, osso, de, ate, musgo_suave(de, ate, sem, claro))

    # ---- capuz quadrado de musgo, rosto na sombra
    c("elmo", "head", (-4.4, 23.8, -4.3), (4.4, 31.8, 4.4), por(liso("040303", False)))
    bloco("elmo", "head", (-5.2, 31.6, -5.6), (5.2, 33.4, 5.2), claro=.08)
    for a, b in ((-5.35, -3.3), (3.3, 5.35)): bloco("elmo", "head", (a, 23.6, -5.3), (b, 31.7, 4.9))
    bloco("elmo", "head", (-3.35, 29.9, -5.2), (3.35, 31.65, -4.3))
    bloco("elmo", "head", (-5.1, 23.4, 4.3), (5.1, 31.9, 5.6))
    for a, b in ((-3.4, -2.4), (2.4, 3.4)): bloco("elmo", "head", (a, 29.2, -5.45), (b, 30.3, -4.5), claro=-.15)
    bloco("elmo", "head", (-3.35, 23.8, -5.15), (3.35, 24.9, -4.3))
    # ---- tronco: forro de musgo e quatro fileiras de folhas na frente e nas costas, cada uma saindo na ponta
    bloco("peito", "body", (-4.4, 12.6, -2.55), (4.4, 24.3, 2.55), 3, -.2)
    for i, (pal, seg, y1, y0, z1, z0, meia) in enumerate((
            (BROTO, MUSGO_, 24.6, 20.4, 3.0, 4.2, 5.0), (MUSGO_, AMARELO, 22.4, 18.4, 2.8, 3.95, 4.7),
            (AMARELO, FOGO, 20.4, 14.6, 2.75, 3.75, 4.5), (FOGO, FOGO2, 16.4, 12.0, 2.75, 3.65, 4.6))):
        q = estacao_em_folhas(pal, seg, 301 + i, y1, y0, 3.1, 2.2, 1.55 * (i % 2))
        alt = y1 - y0; comp = math.hypot(alt, z0 - z1); g = math.degrees(math.atan2(z0 - z1, alt))
        for s in (-1, 1):
            def t(f, u, v, W, H, q=q, y1=y1, alt=alt, s=s):
                if f not in ("north", "south"): return None
                r = q((u + .5) / PPU + (0 if s < 0 else 40), y1 - (v + .5) / H * alt)
                return r if r is None or (f == "north") == (s < 0) else tom(r, -.45)
            z = s * z1
            c("peito", "body", (-meia, y1 - comp, min(z, z + .25 * s)), (meia, y1, max(z, z + .25 * s)), t, [g, 0, 0] if s > 0 else [-g, 0, 0], [0, y1, z])
    # ---- ombros: folhas caídas em três camadas, sobre uma almofada baixa de musgo
    for osso, s in (("rightArm", -1), ("leftArm", 1)):
        a, b = sorted((s * 3.9, s * 8.7))
        bloco("peito", osso, (a, 22.8, -2.8), (b, 24.8, 2.8), 5)
        for n, (x, y, z, giro, tomba, w, h, pal) in enumerate((
                (6.6, 25.6, -2.2, 35, 62, 3.6, 4.4, BROTO), (8.0, 25.7, -.6, 78, 70, 3.8, 4.4, BROTO),
                (7.8, 25.55, 1.4, 112, 66, 3.8, 4.4, BROTO), (6.4, 25.45, 2.4, 148, 60, 3.6, 4.4, BROTO),
                (7.8, 24.2, -2.9, 40, 30, 4.0, 4.8, BROTO), (9.2, 24.4, 0, 90, 42, 4.2, 4.8, MUSGO_), (7.8, 24.1, 2.9, 140, 30, 4.0, 4.8, MUSGO_),
                (6.2, 22.2, -3.5, 14, 18, 3.6, 4.6, MUSGO_), (8.9, 22.0, -.9, 80, 22, 3.8, 4.8, MUSGO_), (8.6, 22.2, 1.7, 105, 24, 3.8, 4.8, BROTO))):
            folha_em_volta(A, "peito", osso, (s * x, y, z), -s * giro, tomba, w, h, pal, 331 + n * 3 + (s > 0))
    # mangas de musgo e punhos de casca, um tom abaixo do peito
    for osso, a, b in (("rightArm", -8.35, -3.7), ("leftArm", 3.7, 8.35)):
        bloco("peito", osso, (a, 14.4, -2.35), (b, 24.3, 2.35), 11, -.08)
        c("peito", osso, (a - .2 if a < 0 else a + .02, 11.8, -2.55), (b - .02 if a < 0 else b + .2, 15.0, 2.55), casca(11 + (a > 0)))
    # ---- calça: saia de folhas aberta no meio, acompanhando as pernas
    p("calca", "rightLeg", (-4.2, .4, -2.32), (.16, 12.3, 2.32), musgo_suave((-4.2, .4, -2.32), (.16, 12.3, 2.32), 13, -.3))
    bloco("calca", "body", (-4.65, 11.3, -2.8), (4.65, 12.9, 2.8), 15, -.2)

    def miolo(lado, s, y, m):
        if y < 4.6 + dente(s, 171, 1.2) or (lado == "f" and abs(s) < meio_aberto(y) + .4): return None
        return hexc("33301a" if _liso_ruido(s, y, 1.8, 17) < .5 else "3e3a20")

    cone(A, "calca", (4.6, 2.7, 2.7), (7.2, 3.6, 3.9), miolo, 12.8, 4.4)

    def fileira(topo, base, pal, seg, sem, y1, y0, desl=0.):
        q = estacao_em_folhas(pal, seg, sem, y1, y0, 3.1, 2.4, desl)
        def tinta(lado, s, y, m):
            if lado == "f" and abs(s) < meio_aberto(y) + dente(y, sem, .7): return None
            return q(s + {"f": 0, "s": 31, "t": 63}[lado], y)
        cone(A, "calca", topo, base, tinta, y1, y0)

    fileira((5.0, 3.2, 3.2), (6.8, 4.7, 5.0), FOGO2, BARRO, 351, 13.3, 8.8)
    fileira((5.0, 3.15, 3.15), (7.5, 4.9, 5.2), BARRO, NEVE, 353, 11.0, 6.4, 1.55)
    fileira((5.4, 3.3, 3.3), (8.2, 5.1, 5.4), NEVE, AZUL, 355, 8.8, 3.6)
    fileira((5.9, 3.5, 3.5), (8.8, 5.2, 5.6), AZUL, PALHA, 357, 6.4, .5, 1.55)
    # ---- botas de casca
    p("bota", "rightLeg", (-4.4, .1, -2.6), (-.14, 5.0, 2.6), casca(15))
    p("bota", "rightLeg", (-4.6, 4.4, -2.8), (-.18, 5.6, 2.8), musgo_suave((-4.6, 4.4, -2.8), (-.18, 5.6, 2.8), 19, -.2))
    p("bota", "rightLeg", (-4.5, 0, -3.4), (-.2, 1.6, 2.75), casca(19))
    descola(A)
