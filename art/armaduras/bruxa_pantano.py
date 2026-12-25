"""Bruxa do Pântano, visual 1, corte masculino: chapéu roxo torto com velas e frascos pendurados na aba, rosto na sombra,
gola alta, pelerine em farrapos, casaco musgo comprido e aberto na frente, debrum roxo, remendos e botas de couro."""
from kit import *
from kit import _rot
from bruxa_pantano_f import *
from sol_morto_f import descola

ROXO, ROXO2, ROXO3, ROXOC = "4a2e4c", "38213b", "261628", "62405f"
VERDE, VERDE2, VERDE3, VERDEC = "485630", "374324", "232b18", "5d6c3c"


def remendos(base, lista, linha="a89a78"):
    """remendos costurados sobre uma face: (u0, v0, largura, altura em frações, cor)"""
    def t(f, u, v, W, H):
        if f in ("north", "south", "east", "west"):
            for u0, v0, w, h, cor in lista:
                a, b, l, a2 = int(u0 * W), int(v0 * H), max(3, round(w * W)), max(3, round(h * H))
                if a <= u < a + l and b <= v < b + a2:
                    borda = u in (a, a + l - 1) or v in (b, b + a2 - 1)
                    if borda: return hexc(linha) if v == b and u % 3 == 1 else tom(hexc(cor), -.42)
                    return tom(hexc(cor), .1 if v == b + 1 else 0)
        return base(f, u, v, W, H)
    return t


def tecido(cor, sem=0, dobra=6):
    """lã grossa: pregas em pé e manchas gastas em blocos"""
    c = hexc(cor)
    def t(f, u, v, W, H):
        if f == "up": return tom(c, .12)
        if f == "down": return tom(c, -.4)
        k = (u + sem) % dobra
        col = tom(c, .1) if k == 0 else tom(c, -.2) if k == dobra - 1 else c
        r = acaso("t", sem, f, u // 3, v // 3)
        if r > .84: col = tom(col, .08)
        elif r < .14: col = tom(col, -.14)
        return tom(col, -.3) if v == H - 1 and H > 3 else col
    return t


def debruado(base, cor, fundo=3, sem=0, larg=2):
    """barra em farrapos com um debrum de outra cor acima do corte"""
    c = hexc(cor)
    def t(f, u, v, W, H):
        if f == "down": return None
        if f == "up": return base(f, u, v, W, H)
        corte = round(acaso("db", sem, f in ("east", "west"), u // 2) * fundo)
        if v >= H - corte: return None
        if v >= H - corte - larg: return tom(c, .12 if v == H - corte - larg else -.08)
        return base(f, u, v, W, H)
    return t


def casaco(lado, s, y, m):
    """casaco comprido: musgo em pregas, debrum roxo na abertura e na barra, remendos costurados"""
    abre = 1.0 + (12.9 - y) * .11
    barra = 1.5 + dente(s, 51 + (lado == "t") * 3 + (lado == "s"), 1.6, 3)
    if y < barra: return None
    if lado == "f" and abs(s) < abre: return None
    if y < barra + 1.0: return hexc(ROXOC if y < barra + .5 else ROXO)
    if lado == "f" and abs(s) < abre + 1.0: return hexc(ROXO if abs(s) < abre + .5 else ROXOC)
    for l, x0, x1, y0, y1, cor in (("f", -5.6, -3.4, 5.6, 8.2, ROXOC), ("f", 3.0, 4.8, 3.6, 5.6, VERDEC), ("t", -3.6, -1.0, 3.4, 6.0, ROXOC),
                                   ("t", 2.0, 4.4, 7.6, 9.6, VERDE3), ("s", -2.0, .8, 4.4, 7.0, ROXO)):
        if l == lado and x0 <= s < x1 and y0 <= y < y1:
            if s < x0 + .5 or s >= x1 - .5 or y < y0 + .5 or y >= y1 - .5:
                return hexc("9c8f70" if y >= y1 - .5 and int(s * 2) % 3 == 0 else "17120f")
            return hexc(cor)
    k = pregas(s, y, 2, 3.2, .1)
    c = hexc(VERDEC if k < .18 else VERDE if k < .62 else VERDE2 if k < .86 else VERDE3)
    if acaso("c", int((s + 40) * .9), int(y * .7), lado) > .85: c = tom(c, -.16)
    return c


# ---------------------------------------------------------------- chapéu
def chapeu(A):
    piv = (0, 30.5, 0); M = _rot(-6, 0, 5)
    aba(A, M, piv, [11.2, 12.2, 10.6, 12.0, 11.0, 11.6, 10.8, 12.4, 10.8, 11.8], ROXO2, ROXO, y=30.2, gr=1.0, sem=7)
    solto(A, "elmo", "head", (-7.2, 30.8, -7.2), (7.2, 31.7, 7.2), por(feltro(ROXO3, 3), up=lambda f, u, v, W, H:
          None if min(u, W - 1 - u) + min(v, H - 1 - v) < 6 else tom(hexc(ROXO2), .06 if (u + v) % 7 else -.2)), M, piv)
    pontos = [(0, 30.8, 0), (-.1, 34.0, .1), (-.5, 36.6, .4), (-1.5, 39.0, .8), (-3.0, 40.9, 1.1), (-5.4, 42.0, 1.3),
              (-8.4, 41.0, 1.4), (-9.0, 37.2, 1.2)]
    largs = [10.6, 9.0, 7.4, 6.0, 4.6, 3.2, 1.7]
    for i, (a, b, w) in enumerate(zip(pontos, pontos[1:], largs)):
        t = feltro(ROXO if i % 2 == 0 else ROXOC if i == 3 else ROXO2, i, ROXO3 if i == 0 else None)
        if i == 1: t = remendos(t, [(.55, .15, .35, .6, VERDE)])
        if i == 0: t = remendos(t, [(.08, .0, .3, .42, ROXOC)])
        vara(A, "elmo", "head", a, b, w, w - .07 * (i % 2), t, M, piv, sobra=.25 if w > 2 else .1)
    for x, z, h in ((-7.6, -5.4, 2.4), (-4.6, -7.8, 2.9), (4.4, -7.8, 2.2), (8.2, -4.6, 2.7), (-8.4, 4.6, 1.8)):
        vela(A, x, 31.4, z, h, M, piv, 1.3)
    # frascos pendurados nas pontas da aba
    for x, liq, desce in ((-11.0, "9b3aa8", 1.9), (10.9, "6f8a2c", 1.4)):
        p = np.array(piv) + M @ (np.array([x, 30.5, -1.6]) - np.array(piv))
        pendura(A, "elmo", "head", float(p[0]), float(p[1]) - desce, -2.0, 2.4, 2.4, liq, desce + .2)


def capuz(A):
    """a sombra que esconde o rosto, com nuca e gola por trás"""
    c, p = A.caixa, A.par
    c("elmo", "head", (-4.4, 23.8, -4.4), (4.4, 31.4, 4.4), por(liso("0e0a10", False), north=lambda f, u, v, W, H:
      hexc("08060a" if 2 < u < W - 3 and v > 2 else "171019")))
    p("elmo", "head", (-4.9, 23.6, -4.85), (-3.5, 31.0, -2.0), tecido(ROXO3, 4))
    c("elmo", "head", (-4.75, 30.2, -4.75), (4.75, 31.5, -3.6), tecido(ROXO3, 2))
    c("elmo", "head", (-5.0, 23.4, 3.6), (5.0, 30.9, 5.0), debruado(tecido(ROXO3, 1), ROXO2, 2, 61))


def monta(A):
    c, p = A.caixa, A.par
    chapeu(A)
    capuz(A)
    # ---- tronco: casaco com abotoamento e a gola alta aberta
    def frente(f, u, v, W, H):
        base = tecido(VERDE, 2)
        if f != "north": return base(f, u, v, W, H)
        m = abs(u - (W - 1) / 2)
        if m < 1: return hexc(VERDE3)
        if v % 4 == 2 and m < 3: return hexc("1c140f" if m < 2 else CORDA)
        if m < 2: return hexc(VERDE2)
        if 2 <= m < 3.5: return hexc(ROXO if m < 3 else ROXO3)
        return base(f, u, v, W, H)
    c("peito", "body", (-4.45, 12.6, -2.6), (4.45, 24.2, 2.6), frente)
    p("peito", "body", (-5.9, 22.4, -3.3), (-2.4, 27.0, -2.6), debruado(tecido(VERDE2, 3), VERDEC, 1, 3, 1), [0, 0, 14], [-2.0, 22.4, -3])
    # pelerine em duas voltas rasgadas
    p("peito", "body", (-5.4, 19.8, -3.6), (-1.6, 23.4, -2.55), debruado(tecido(VERDE, 4), ROXO, 3, 11), [0, 0, 6], [-3, 23.4, -3])
    p("peito", "body", (-5.1, 22.0, -3.9), (-2.0, 24.6, -2.9), debruado(tecido(VERDEC, 1), ROXOC, 2, 13), [0, 0, 8], [-3, 24.6, -3])
    c("peito", "body", (-5.0, 18.8, 2.6), (5.0, 24.5, 3.5), remendos(debruado(tecido(VERDE, 5), ROXO, 4, 15), [(.15, .2, .22, .4, ROXOC)]))
    # corrente e botão
    c("peito", "body", (-2.6, 21.8, -4.25), (2.6, 23.0, -3.9), desenho(["b        b", " b      b ", "  bbbbbb  "], {"b": "a08a5a"}))
    # cinto de pano com frascos e ervas
    c("peito", "body", (-4.75, 12.9, -2.95), (4.75, 14.6, 2.95), desenho(["aaaa", "bbbb", "aaaa"], {"a": VERDEC, "b": CORDA}))
    pendura(A, "peito", "body", -3.6, 11.9, -4.3, 2.3, 2.3, "9b3aa8", 1.6)
    pendura(A, "peito", "body", -1.5, 13.0, -3.95, 1.9, 1.9, "6f8a2c", .9)
    pendura(A, "peito", "body", 3.0, 12.6, -4.2, 1.8, 2.3, "8c3f8a", 1.2)
    c("peito", "body", (3.7, 9.4, -4.45), (6.0, 14.2, -3.9), maco, [0, 0, 10], [4.8, 14.2, -4.2])
    # ---- braços: mangas, pelerine no ombro, punhos largos roxos e luvas
    p("peito", "rightArm", (-8.4, 15.4, -2.4), (-3.7, 24.3, 2.4), remendos(tecido(VERDE, 1, 5), [(.2, .55, .5, .25, ROXO)]))
    p("peito", "rightArm", (-9.3, 21.9, -2.9), (-3.95, 24.9, 2.9), debruado(tecido(VERDEC, 3), ROXOC, 2, 21))
    p("peito", "rightArm", (-9.8, 19.8, -3.2), (-4.6, 22.8, 3.2), debruado(tecido(VERDE, 2), ROXO, 3, 23))
    p("peito", "rightArm", (-8.6, 14.6, -2.85), (-3.72, 17.8, 2.85), debruado(tecido(ROXO, 2), VERDE, 2, 25, 1))
    p("peito", "rightArm", (-8.35, 11.6, -2.35), (-3.72, 14.2, 2.35), couro("231a22"))
    # ---- calça: pernas escuras e as abas do casaco, que acompanham cada perna
    p("calca", "rightLeg", (-4.2, .4, -2.32), (.16, 12.3, 2.32), tecido("2a2320", 2, 4))
    c("calca", "body", (-4.6, 11.4, -2.75), (4.6, 12.9, 2.75), tecido(VERDE2, 4))
    cone(A, "calca", (4.75, 2.85, 2.85), (8.2, 5.8, 6.2), casaco, 12.9, .9)

    def aba_de_cima(lado, s, y, m):
        """segunda camada curta nos quadris, roxa na barra"""
        fim = 8.0 - dente(s, 71 + (lado == "s"), 2.0, 3) - (lado == "t")
        if y < fim or (lado == "f" and abs(s) < 2.3 + (12.9 - y) * .3): return None
        if y < fim + .9: return hexc(ROXO if y > fim + .4 else ROXOC)
        return tom(hexc(VERDE), .08 if pregas(s, y, 4, 2.6) < .3 else -.06)

    cone(A, "calca", (5.0, 3.15, 3.15), (7.2, 5.2, 5.6), aba_de_cima, 12.9, 6.0)
    # ---- botas de couro com a boca dobrada
    bota = couro("3a2a20", "6b543c")
    p("bota", "rightLeg", (-4.45, .1, -2.65), (-.14, 5.8, 2.65), bota)
    p("bota", "rightLeg", (-4.7, 5.2, -2.9), (-.18, 6.8, 2.9), couro("4a3426"))
    p("bota", "rightLeg", (-4.55, 0, -3.5), (-.2, 1.7, 2.8), couro("2a1d17"))
    realca(A)
    descola(A)
