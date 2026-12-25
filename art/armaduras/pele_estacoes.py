"""Pele das Estações, corte masculino: capuz de musgo com o rosto na sombra e um manto de folhas que atravessa o ano dos
ombros à barra: verde, ouro, fogo, terra, geada e casca."""
from kit import *
from bruxa_pantano_f import cone, dente, pregas
from pele_estacoes_f import *
from sol_morto_f import descola

BROTO = ("7ab836", "5c9428", "8fc648", "4e8424")
MUSGO_ = ("6c8a2a", "58761f", "7c9632", "4a6a20")
FOGO2 = ("b4421a", "98280f", "c4541c", "862414")
AZUL = ("9ab4c6", "7a94a8", "b2c8d6", "66808e")
PALHA = ("6e5e50", "54463a", "80705e", "43372e")
MANTO = ("5d6230", "4a4f26", "6d7038", "3a3f1e")


def ano(y):
    """a paleta da folha pela altura do mundo"""
    return (BROTO if y > 21.8 else MUSGO_ if y > 19.9 else OURO if y > 16.8 else FOGO if y > 14.6 else FOGO2 if y > 11.6
            else TERRA if y > 9.2 else GELO if y > 6.0 else AZUL if y > 3.6 else PALHA)


def pano_de_musgo(sem=0, manchas=("6a5a30",)):
    """o tecido por baixo das folhas: verde-oliva manchado"""
    base = hexc("555a2a")
    def t(f, u, v, W, H):
        if f == "up": return tom(base, .12)
        if f == "down": return tom(base, -.45)
        r = acaso("pm", sem, f, u // 3, v // 3)
        c = hexc(MANTO[int(r * 4) % 4])
        if acaso("pm2", sem, f, u // 2, v // 4) > .86: c = hexc(manchas[0])
        if u in (0, W - 1) or v == H - 1: c = tom(c, -.35)
        return c
    return t


def folhas_no_mundo(de, ate, sem, sx=2.3, sy=1.9, fundo=None, barra=None):
    """caixa coberta de folhas com a cor da altura em que estão no corpo; `barra` recorta a parte de baixo nas próprias folhas"""
    def t(f, u, v, W, H):
        if f == "down": return None
        if f == "up":
            q = folhagem(u / PPU, v / PPU, lambda _: ano(ate[1]), sem + 5, sx, sy)
            return q if q else tom(hexc(ano(ate[1])[0]), -.4)
        s = de[0] + (u + .5) / PPU if f in ("north", "south") else de[2] + (u + .5) / PPU + 13
        y = ate[1] - (v + .5) / PPU
        if barra is None: q = folhagem(s, y, ano, sem, sx, sy)
        else: q = folhagem(s, y, ano, sem, sx, sy, lambda x: barra + dente(x, sem, 1.4, 3))
        if q: return q
        if barra is not None and y < barra + 1.6: return None
        return tom(hexc(ano(y)[1]), -.45)
    return t


def meio_aberto(y):
    return max(0, (8.6 - y) * .32)


def saia_base(lado, s, y, m):
    d = 30 if lado == "t" else 60 if lado == "s" else 0
    fim = lambda x: .1 + acaso("sb", lado, int((x - d + 40) / 2.1)) * 1.5
    if lado == "f" and abs(s) < meio_aberto(y) + dente(y, 171, .8): return None
    q = folhagem(s + d, y, ano, 173, 2.3, 2.0, fim)
    if q: return q
    return None if y < 2.2 else tom(hexc(ano(y)[1]), -.45)


def volta(alto, baixo, amp, sem):
    """uma volta solta de folhas, entre duas alturas: dá relevo por cima da saia"""
    def q(lado, s, y, m):
        d = 30 if lado == "t" else 60 if lado == "s" else 0
        if y > alto: return None
        if lado == "f" and abs(s) < meio_aberto(y) + .8 + dente(y, sem, .8): return None
        return folhagem(s + d + sem, y, ano, sem, 2.4, 2.0, lambda x: baixo + acaso("vt", sem, lado, int((x - d - sem + 40) / 2.2)) * amp)
    return q


def monta(A):
    c, p = A.caixa, A.par
    # ---- capuz quadrado de musgo, rosto na sombra
    def capuz(sem=0):
        base = pano_de_musgo(sem, ("7a7030",))
        return lambda f, u, v, W, H: tom(base(f, u, v, W, H), .08)
    c("elmo", "head", (-4.4, 23.8, -4.3), (4.4, 31.8, 4.4), por(liso("040303", False)))
    c("elmo", "head", (-5.2, 31.6, -5.6), (5.2, 33.4, 5.2), capuz(1))
    p("elmo", "head", (-5.35, 23.6, -5.3), (-3.3, 31.7, 4.9), capuz(2))
    c("elmo", "head", (-3.35, 29.9, -5.2), (3.35, 31.65, -4.3), capuz(3))
    c("elmo", "head", (-5.1, 23.4, 4.3), (5.1, 31.9, 5.6), capuz(4))
    p("elmo", "head", (-3.4, 29.2, -5.45), (-2.4, 30.3, -4.5), capuz(5))
    c("elmo", "head", (-3.35, 23.8, -5.15), (3.35, 24.9, -4.3), capuz(6))
    # ---- tronco: peito de folhas e o manto dos ombros
    c("peito", "body", (-4.4, 12.6, -2.55), (4.4, 24.3, 2.55), pano_de_musgo(7))
    de, ate = (-4.5, 14.8, -3.15), (4.5, 21.6, -2.6)
    c("peito", "body", de, ate, folhas_no_mundo(de, ate, 181, 2.2, 1.8, barra=13.8))
    de, ate = (-3.9, 12.2, -3.55), (3.9, 17.0, -2.75)
    c("peito", "body", de, ate, folhas_no_mundo(de, ate, 183, 2.2, 1.8, barra=11.2))
    de, ate = (-4.6, 13.4, 2.6), (4.6, 21.4, 3.3)
    c("peito", "body", de, ate, folhas_no_mundo(de, ate, 185, 2.2, 1.8, barra=12.6))
    for y1, y0, z, x, sem in ((24.9, 21.6, 4.2, 5.2, 191), (22.6, 18.8, 3.8, 4.8, 193)):
        for s in (-1, 1):
            de, ate = (-x, y0, min(s * z, s * (z - .6))), (x, y1, max(s * z, s * (z - .6)))
            c("peito", "body", de, ate, folhas_no_mundo(de, ate, sem + s, 2.1, 1.7, barra=y0 - 1.0))
    # ombros em três voltas
    for i, (x0, x1, y0, y1, z) in enumerate(((3.9, 10.2, 23.0, 25.8, 3.4), (4.8, 11.4, 20.8, 24.0, 3.9), (5.6, 11.8, 18.6, 22.0, 3.5))):
        for osso, s in (("rightArm", -1), ("leftArm", 1)):
            a, b = sorted((s * x0, s * x1))
            def t(f, u, v, W, H, i=i, s=s, y0=y0, y1=y1):
                pal = BROTO if i < 2 else MUSGO_
                return manto_de_folhas(pal, 201 + 3 * i + s, 1.6, 2.2, 1.8, "34501a")(f, u, v, W, H)
            c("peito", osso, (a, y0, -z), (b, y1, z), t, [0, 0, -s * (3 + 5 * i)], [s * x0, y1, 0])
    for osso, s in (("rightArm", -1), ("leftArm", 1)):
        folhas(A, "peito", osso, [(s * 6.6, 25.4, -4.0, 4.0, 4.4, -s * 14, -5), (s * 9.8, 24.8, -4.15, 4.0, 4.6, -s * 34, -4),
                                  (s * 11.0, 23.0, .4, 3.6, 4.8, -s * 26, 0), (s * 9.4, 24.6, 4.1, 4.0, 4.6, -s * 28, 5),
                                  (s * 8.4, 22.2, -4.3, 3.6, 4.2, -s * 26, -5)], VERDE, 13)
    # mangas lisas de musgo e punhos de casca
    p("peito", "rightArm", (-8.35, 14.4, -2.35), (-3.7, 24.3, 2.35), pano_de_musgo(9))
    p("peito", "rightArm", (-8.55, 11.8, -2.55), (-3.72, 15.0, 2.55), casca(11))
    # ---- calça: saia de folhas aberta no meio, acompanhando as pernas
    p("calca", "rightLeg", (-4.2, .4, -2.32), (.16, 12.3, 2.32), pano_de_musgo(13, ("4a3a28",)))
    c("calca", "body", (-4.65, 11.3, -2.8), (4.65, 12.9, 2.8), folhas_no_mundo((-4.65, 11.3, -2.8), (4.65, 12.9, 2.8), 211))
    cone(A, "calca", (4.75, 2.85, 2.85), (8.6, 4.5, 4.8), saia_base, 12.9, .8)
    cone(A, "calca", (5.0, 3.15, 3.15), (8.9, 4.8, 5.1), volta(12.9, 2.8, 1.8, 221), 12.9, .8)
    cone(A, "calca", (5.25, 3.45, 3.45), (7.6, 4.6, 4.9), volta(12.9, 9.0, 1.8, 223), 12.9, 6.6)
    # ---- botas de casca
    p("bota", "rightLeg", (-4.4, .1, -2.6), (-.14, 5.0, 2.6), casca(15))
    p("bota", "rightLeg", (-4.6, 4.4, -2.8), (-.18, 5.6, 2.8), pano_de_musgo(17, ("4a3a28",)))
    p("bota", "rightLeg", (-4.5, 0, -3.4), (-.2, 1.6, 2.75), casca(19))
    descola(A)
