"""Bruxa do Pântano, visual 3, corte masculino: chapéu cinzento partido em dois cornos grossos, rosto na sombra, largo manto
de penas de corvo em três voltas, veste de musgo esfarrapada com mangas que arrastam, faixa roxa e amuletos pendurados."""
from kit import *
from kit import _rot
from bruxa_pantano_f import *
from bruxa_pantano import tecido, debruado
from sol_morto_f import descola

CINZA, CINZA2, CINZA3, CINZAC = "34353c", "27282f", "17181d", "4b4d57"
LIMO, LIMO2, LIMO3, LIMOC = "48522f", "374023", "232a18", "5b663a"
VIO, VIO2, VIOC = "432c4c", "2f1f37", "5d3f68"


def chapeu(A):
    piv = (0, 30.5, 0); M = _rot(-6, 0, 6)
    aba(A, M, piv, [10.0, 10.8, 9.4, 10.4, 9.6, 10.6, 9.4, 10.8, 9.8, 10.4], CINZA2, CINZA, y=30.2, gr=1.1, sem=91)
    solto(A, "elmo", "head", (-6.0, 30.8, -5.6), (6.0, 32.4, 5.6), por(feltro(CINZA, 93), up=feltro(CINZA, 94)), M, piv)
    solto(A, "elmo", "head", (-5.4, 32.1, -4.9), (5.4, 34.0, 4.9), feltro(VIO, 95, VIOC), M, piv)
    for s, dz in ((-1, .1), (1, -.1)):
        pontos = [(2.4 * s, 33.4, 0), (3.2 * s, 36.6, dz), (4.3 * s, 39.2, 2 * dz), (6.0 * s, 41.2, 3 * dz), (8.2 * s, 41.4, 4 * dz),
                  (9.0 * s, 39.4, 4 * dz)]
        for i, (a, b, w) in enumerate(zip(pontos, pontos[1:], (6.0, 4.9, 3.9, 2.8, 1.4))):
            vara(A, "elmo", "head", a, b, w, w + .2 - .07 * (i % 2), feltro(CINZA if i % 2 == 0 else CINZAC, 100 + i + 10 * (s > 0), manchas=False),
                 M, piv, sobra=.3 if w > 2 else .1)


def capuz(A):
    c, p = A.caixa, A.par
    c("elmo", "head", (-4.4, 23.8, -4.4), (4.4, 31.4, 4.4), por(liso(CINZA3, False), north=lambda f, u, v, W, H:
      hexc("08060a" if 2 < u < W - 3 and v > 2 else "14141a")))
    p("elmo", "head", (-4.9, 23.6, -4.9), (-3.4, 31.0, -2.0), tecido(CINZA2, 4))
    c("elmo", "head", (-4.75, 30.0, -4.8), (4.75, 31.5, -3.6), tecido(CINZA2, 2))
    c("elmo", "head", (-5.0, 23.4, 3.6), (5.0, 30.9, 5.0), debruado(tecido(CINZA2, 1), CINZA3, 2, 103))


def escamas(sem, comp=3, larg=5):
    """volta do manto: penas curtas deitadas umas sobre as outras, em alturas desencontradas, cada uma com bico e sombra"""
    def t(f, u, v, W, H):
        if f == "down": return None
        if f == "up":
            k = (u + v // 2 + sem) % larg
            return hexc(CINZAC if k == 1 else CINZA2 if k == 0 else CINZA)
        col = (u + sem) // larg; i = (u + sem) % larg
        bico = (2, 1, 0, 1, 2)[i % 5]                                              # as bordas da pena sobem
        fim = H - int(acaso("es", sem, f in ("east", "west"), col) * comp) - bico
        if v >= fim: return None
        passo = 7
        desl = v + bico + int(acaso("ed", sem, col) * passo)                     # cada coluna começa numa altura
        fileira, dentro = desl // passo, desl % passo
        c = hexc((CINZA, CINZA2, CINZAC, CINZA)[int(acaso("et", sem, col, fileira) * 4) % 4])
        if dentro == passo - 1 or v >= fim - 1: return tom(c, .2) if i in (1, 2, 3) else hexc(CINZA3)   # bico claro
        if dentro == 0: return hexc(CINZA3)                                      # sombra da pena de cima
        if i == 0 and dentro > 1: c = tom(c, -.35)
        elif i == 2: c = tom(c, .1)                                             # raque
        return c
    return t


def manto(A):
    c, p = A.caixa, A.par
    # voltas do tronco: a de cima curta e saliente pouco, as de baixo mais compridas e abertas
    for i, (y1, y0, z, x) in enumerate(((25.0, 21.8, 4.3, 5.3), (23.2, 19.4, 4.1, 5.2), (21.2, 16.2, 3.7, 4.9))):
        g = 14 - 3 * i
        for lado, s in (("f", -1), ("t", 1)):
            if i == 2 and s < 0:
                for a, b in ((-x, -1.2), (1.2, x)):
                    c("peito", "body", (a, y0, s * z - .3), (b, y1, s * z + .3), escamas(11, 3), [-s * g, 0, 0], [0, y1, s * z])
                continue
            c("peito", "body", (-x - .6 * (s > 0), y0 - (1.0 if s > 0 else 0), s * z - .3), (x + .6 * (s > 0), y1, s * z + .3),
              escamas(3 * i + (s > 0) * 7, 3), [-s * g, 0, 0], [0, y1, s * z])
    c("peito", "body", (-5.0, 23.6, -3.6), (5.0, 24.9, 3.8), escamas(31, 1))
    # ombros: três voltas em degraus, cada uma mais aberta que a de cima
    for i, (x0, x1, y0, y1, z) in enumerate(((-9.4, -3.9, 22.4, 26.0, 3.8), (-11.2, -5.0, 19.6, 23.8, 4.4), (-12.2, -6.0, 16.6, 21.2, 4.0))):
        p("peito", "rightArm", (x0, y0, -z), (x1, y1, z), escamas(41 + 5 * i, 4), [0, 0, -7 * i - 4], [x1, y1, 0])


def veste(lado, s, y, m):
    """musgo rasgado em pontas fundas, aberto sobre um pano roxo"""
    barra = .8 + dente(s, 111 + (lado == "t") * 2 + (lado == "s"), 3.2, 3)
    abre = .8 + (12.9 - y) * .2
    if lado == "f" and abs(s) < abre + dente(y, 112, .8):
        if y < 3.6 + dente(s, 113, 2.0, 2) or abs(s) < max(0, (6.5 - y) * .35): return None
        return hexc(VIOC if pregas(s, y, 0, 1.9) < .25 else VIO if pregas(s, y, 0, 1.9) < .7 else VIO2)
    if lado == "t" and abs(s) < 3.6 - .25 * y + dente(y, 114, 1.2) + 1.2 and y > 3.0 + dente(s, 115, 2.6, 3):   # pano roxo nas costas
        return hexc(VIOC if pregas(s, y, 1, 2.1) < .25 else VIO if pregas(s, y, 1, 2.1) < .7 else VIO2)
    if y < barra: return None
    if y < barra + .6: return hexc(LIMO3)
    if acaso("fu", lado, int((s + 40) * .8), int(y * .55)) > .93 and y < 7: return None
    k = pregas(s, y, 2, 2.9, .12)
    c = hexc(LIMOC if k < .18 else LIMO if k < .6 else LIMO2 if k < .85 else LIMO3)
    if lado == "f" and abs(s) < abre + 1.0: c = tom(c, .12)
    return c


def tiras_de_manga(sem, fundo):
    """farrapos que pendem do punho"""
    def t(f, u, v, W, H):
        if f in ("up", "down"): return None
        k = (u + sem) // 2
        fim = H - int(acaso("tm", sem, f, k) * fundo)
        if v >= fim or (v > H * .45 and acaso("tn", sem, f, k) > .8): return None
        c = hexc((LIMO, LIMO2, LIMOC, LIMO3)[int(acaso("to", sem, f, k) * 4) % 4])
        return tom(c, -.3) if v >= fim - 1 else c
    return t


def amuleto(tipo):
    cores = {"v": "6f9a62", "k": "17120f", "r": "7c3a68", "o": "7c6a34", "m": "7a5a4a", "c": "c8b890"}
    l = {"vidro": [" c  ", " k  ", "kvvk", "kvvk", " kk "], "boneco": [" c ", "mmm", " r ", "rrr", " r ", "m m"],
         "raiz": ["  c  ", "  o  ", "o o o", " ooo ", "  o  ", " o o ", "o   o"], "placa": [" c ", " k ", "mmm", "mcm", "mmm"]}[tipo]
    return desenho(l, cores)


def monta(A):
    c, p = A.caixa, A.par
    chapeu(A)
    capuz(A)
    # ---- tronco: veste cruzada sobre o roxo, corrente e faixa
    def frente(f, u, v, W, H):
        base = tecido(LIMO, 2)
        if f != "north": return base(f, u, v, W, H)
        m = abs(u - (W - 1) / 2)
        abre = max(0, 5 - v * .45)
        if m < abre: return hexc(VIO if u % 3 else VIO2)
        if m < abre + 1.3: return hexc(LIMOC)
        return base(f, u, v, W, H)
    c("peito", "body", (-4.45, 12.8, -2.6), (4.45, 24.2, 2.6), frente)
    c("peito", "body", (-2.2, 22.6, -4.9), (2.2, 23.4, -4.6), desenho(["c      c", " cc  cc ", "   cc   "], {"c": "77706a"}))
    c("peito", "body", (-4.75, 12.9, -2.95), (4.75, 15.4, 2.95), desenho(["cccc", "vvvv", "kkkk", "vvvv"], {"c": VIOC, "v": VIO, "k": VIO2}))
    c("peito", "body", (-1.9, 12.4, -3.45), (.1, 14.4, -2.95), tecido(VIO, 1, 3))
    for x, y0, larg, alto, tipo in ((-3.6, 7.6, 1.6, 5.6, "boneco"), (-2.0, 9.6, 1.8, 3.6, "vidro"), (-.6, 10.2, 1.3, 3.0, "placa"),
                                    (2.6, 9.4, 1.6, 3.8, "placa"), (3.8, 6.6, 3.0, 6.6, "raiz")):
        c("peito", "body", (x, y0, -4.65 - .06 * x), (x + larg, y0 + alto, -4.45 - .06 * x), amuleto(tipo))
    manto(A)
    # ---- braços: manga larga com farrapos compridos, luvas escuras
    p("peito", "rightArm", (-8.4, 16.0, -2.4), (-3.7, 24.3, 2.4), tecido(LIMO2, 1, 5))
    p("peito", "rightArm", (-8.7, 14.6, -3.0), (-3.72, 18.6, 3.0), debruado(tecido(LIMO, 3), LIMO3, 3, 121, 1))
    p("peito", "rightArm", (-9.6, 8.2, -2.9), (-8.9, 15.4, 2.9), tiras_de_manga(123, 7))
    p("peito", "rightArm", (-9.0, 9.4, 2.4), (-4.4, 15.2, 2.9), tiras_de_manga(127, 6))
    p("peito", "rightArm", (-8.35, 11.6, -2.35), (-3.72, 16.7, 2.35), couro("1e1b22"))
    # ---- calça: pernas escuras e a veste em abas
    p("calca", "rightLeg", (-4.2, .4, -2.32), (.16, 12.3, 2.32), tecido("221f27", 2, 4))
    c("calca", "body", (-4.6, 11.4, -2.75), (4.6, 12.9, 2.75), tecido(VIO2, 4))
    cone(A, "calca", (4.75, 2.85, 2.85), (7.6, 5.8, 6.2), veste, 12.9, .6)
    # ---- botas
    bota = couro("24222a", "45424c")
    p("bota", "rightLeg", (-4.4, .1, -2.65), (-.14, 5.6, 2.65), bota)
    p("bota", "rightLeg", (-4.6, 4.8, -2.85), (-.18, 6.2, 2.85), couro(CINZA2))
    p("bota", "rightLeg", (-4.5, 0, -3.4), (-.2, 1.6, 2.8), couro(CINZA3))
    realca(A)
    descola(A)
