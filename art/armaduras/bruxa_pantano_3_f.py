"""Bruxa do Pântano, visual 3, corte feminino: chapéu partido em duas pontas tortas, manto de penas de corvo nos ombros,
saia de tiras de musgo aberta na frente sobre forro violeta e uma cauda comprida no mesmo desenho."""
from kit import *
from kit import _rot
from bruxa_pantano_f import *
from bruxa_pantano_2_f import bolsa
from sol_morto_f import descola

CORVO, CORVO2, CORVO3, CORVOC = "20252f", "171b23", "10131a", "343d4c"
FELTRO, FELTRO2 = "232630", "1a1c24"
LIMO, LIMO2, LIMO3, LIMOC = "46502f", "353d24", "232a18", "5c6a3c"
VIO, VIO2, VIO3 = "33223c", "26182e", "190f20"


def pena(sem, claro=0.):
    """uma pena de corvo: raque azulada, um lado mais escuro, ponta afilada e a borda comida"""
    def t(f, u, v, W, H):
        if f not in ("north", "south"): return None
        uu = u if f == "north" else W - 1 - u
        meio = (W - 1) / 2; d = uu - meio
        k = (v + .5) / H
        larg = W / 2 * min(1, .55 + k * 1.6) * (1 if k < .62 else max(.12, 1 - (k - .62) / .38))
        if abs(d) > larg + .1: return None
        if W > 3 and k > .25 and acaso("pn", sem, v // 2, d > 0) > .72 and abs(d) > larg - 1: return None
        c = hexc(CORVO if d < 0 else CORVO2)
        if acaso("pt", sem) > .66: c = hexc(CORVOC if d < 0 else CORVO)
        if abs(d) < .6: c = hexc(CORVOC)
        elif abs(d) > larg - 1: c = hexc(CORVO3)
        elif (v + int(abs(d))) % 4 == 0: c = tom(c, -.2)
        return tom(c, claro) if claro else c
    return t


def de_lado(sem):
    """a mesma pena numa placa virada para o flanco"""
    q = pena(sem)
    return lambda f, u, v, W, H: q("north", u, v, W, H) if f in ("east", "west") else None


def plumas(A, peca, osso, lista, sem=0):
    """(x, y, z da raiz, largura, comprimento, giro z, giro x): cada pena pende da sua raiz"""
    for i, (x, y, z, w, comp, rz, rx) in enumerate(lista):
        A.caixa(peca, osso, (x - w / 2, y - comp, z - .15), (x + w / 2, y, z + .15), pena(sem + i, .03 if i % 3 == 0 else 0),
                [rx, 0, rz], [x, y, z])


def manto(A, sem=0):
    """o xale de penas: três voltas na frente e atrás, e um leque sobre cada ombro"""
    c, p = A.caixa, A.par
    def base(f, u, v, W, H):
        if f == "down": return hexc(CORVO3)
        k = (u + (v // 3) * 2) % 5
        col = hexc(CORVOC if k == 0 else CORVO if k < 3 else CORVO2)
        if v % 3 == 2: col = tom(col, -.35)
        if f != "up" and v >= H - 1 - int(acaso("mb", sem, u // 2) * 3): return None
        return col
    c("peito", "body", (-4.9, 22.0, -3.5), (-1.3, 24.8, 3.7), base)
    c("peito", "body", (1.3, 22.0, -3.5), (4.9, 24.8, 3.7), base)
    c("peito", "body", (-4.6, 20.6, 2.4), (4.6, 24.6, 3.9), base)
    frente = [(-4.4, 24.9, -3.9, 2.4, 7.6, -22, -6), (4.4, 24.9, -3.95, 2.4, 7.4, 22, -6), (-3.0, 24.6, -4.2, 2.4, 6.8, -10, -5),
              (3.0, 24.6, -4.25, 2.4, 6.6, 12, -5), (-1.9, 23.6, -4.5, 1.8, 6.0, 3, -4), (1.9, 23.6, -4.55, 1.8, 5.6, -3, -4),
              (-5.0, 25.2, -3.45, 2.2, 5.4, -44, -3), (5.0, 25.2, -3.5, 2.2, 5.6, 44, -3)]
    costas = [(-3.8, 25.0, 4.2, 2.8, 8.0, -18, 6), (3.8, 25.0, 4.25, 2.8, 7.6, 18, 6), (-1.4, 25.0, 4.5, 2.8, 9.2, -5, 7),
              (1.4, 25.0, 4.55, 2.8, 8.6, 6, 7), (0, 24.8, 4.85, 2.4, 7.0, 0, 9), (-5.0, 25.2, 3.9, 2.4, 5.8, -42, 4), (5.0, 25.2, 3.95, 2.4, 6.2, 42, 4)]
    plumas(A, "peito", "body", [(x, y, z, w * 1.3, h, rz, rx) for x, y, z, w, h, rz, rx in frente + costas], sem)
    # ombros: penas deitadas para fora, em três alturas, mais as que escorrem pela frente e por trás
    for i, (x, y, z, w, comp, rz) in enumerate(((-5.4, 25.9, -1.7, 2.8, 6.0, -68), (-5.6, 25.7, .5, 3.0, 6.8, -60), (-5.4, 25.9, 2.2, 2.6, 5.6, -74),
                                                (-6.2, 25.0, -3.1, 2.4, 5.6, -36), (-6.4, 24.9, 3.2, 2.4, 5.4, -34), (-7.4, 24.4, -.6, 2.8, 5.0, -24))):
        for osso, s in (("rightArm", 1), ("leftArm", -1)):
            c("peito", osso, (s * x - w * .65, y - comp - i * .02, z - .15 + .03 * (s < 0)), (s * x + w * .65, y, z + .15 + .03 * (s < 0)),
              pena(sem + 40 + i * 2 + (s < 0), .06 if i % 2 else 0), [0, 0, s * rz], [s * x, y, z])
    p("peito", "rightArm", (-8.6, 23.6, -2.8), (-3.9, 25.4, 2.8), base)
    for osso, s in (("rightArm", -1), ("leftArm", 1)):                    # penas de lado, para o manto ter volume visto do flanco
        for i, (z, comp, rx) in enumerate(((-1.6, 6.2, -16), (1.5, 6.8, 14))):
            x = s * (8.9 + .15 * i)
            c("peito", osso, (x - .15, 25.4 - comp, z - 1.6), (x + .15, 25.4, z + 1.6),
              de_lado(sem + 90 + i), [rx, 0, s * 16], [x, 25.4, z])


def chapeu_fendido(A):
    piv = (0, 30.5, 0); M = _rot(-6, 0, 6)
    aba(A, M, piv, [10.4, 11.6, 10.0, 11.0, 10.2, 11.2, 10.0, 11.8, 10.4, 11.0], FELTRO2, FELTRO, y=30.2, gr=.9, sem=71)
    solto(A, "elmo", "head", (-6.2, 30.7, -5.8), (6.2, 32.2, 5.8), por(feltro(FELTRO, 73), up=feltro(FELTRO, 74)), M, piv)
    solto(A, "elmo", "head", (-5.1, 31.9, -4.7), (5.1, 34.2, 4.7), feltro(FELTRO2, 75, CORVOC), M, piv)
    for s, dz, extra in ((-1, .1, 0), (1, -.1, .6)):
        pontos = [(2.0 * s, 33.0, 0), (3.2 * s, 36.0, dz), (4.8 * s, 38.6 + extra, 2 * dz), (6.8 * s, 40.4 + extra, 3 * dz),
                  (8.9 * s, 40.6 + extra, 4 * dz), (10.3 * s, 39.2 + extra, 5 * dz), (10.5 * s, 36.8 + extra, 5 * dz)]
        for i, (a, b, w) in enumerate(zip(pontos, pontos[1:], (5.4, 4.3, 3.4, 2.6, 1.8, 1.0))):
            vara(A, "elmo", "head", a, b, w, w + .2 - .07 * (i % 2), feltro(FELTRO if i % 2 == 0 else "2c303c", 80 + i + 10 * (s > 0)),
                 M, piv, sobra=.3 if w > 2 else .1)


def tiras(cores, sem=0):
    """tiras compridas como penas, que descem abrindo para fora: cada uma num tom, com fio escuro de um lado e claro do outro"""
    def q(s, y):
        p = (s + 40) / 2.0 - (12.9 - y) * .13 * (1 if s > 0 else -1)
        k = int(math.floor(p)); f = p - k
        c = hexc(cores[int(acaso("tr", sem, k) * len(cores)) % len(cores)])
        if f < .24: c = hexc("151a0f")
        elif f > .7: c = tom(c, .12)
        if (y + acaso("tr2", sem, k) * 9) % 6.0 < .5: c = tom(c, -.4)                 # onde uma tira acaba sobre a outra
        return c
    return q


def pontas(s, sem, amp):
    """barra em pontas: cada tira acaba num bico em altura própria"""
    k = int((s + 40) / 2.0)
    return acaso("pt", sem, k) * amp + abs(((s + 40) / 2.0) % 1 - .5) * 2.4


def abre_frente(y):
    return .5 + (12.9 - y) * .34


def saia_limo(lado, s, y, m):
    fim = .3 + pontas(s, 5 + (lado == "s") + 2 * (lado == "t"), 2.0)
    if y < fim: return None
    if lado == "f" and abs(s) < abre_frente(y) + dente(y, 6, 1.0): return None
    c = tiras((LIMO, LIMO, LIMO2, LIMOC, LIMO3), 7 + (lado == "t"))(s, y)
    if y < fim + 2.6 and lado != "f": c = tiras((VIO, LIMO2, LIMO3), 9)(s, y)
    return tom(c, -.3) if y < fim + .5 else c


def saia_de_cima(lado, s, y, m):
    """segunda volta de tiras, curta, que sai da cintura"""
    fim = 5.2 + pontas(s + .6, 11 + (lado == "s") + 2 * (lado == "t"), 3.2)
    if y < fim: return None
    if lado == "f" and abs(s) < abre_frente(y) + .9 + dente(y, 12, 1.0): return None
    c = tiras((LIMO, LIMOC, LIMO2, LIMO), 13)(s + .6, y)
    return tom(c, -.42) if y < fim + .6 else c


def forro(lado, s, y, m):
    """saia de baixo violeta: curta na frente, deixando as pernas"""
    fim = .9 + pontas(s, 15, 2.2)
    if lado == "f":
        if abs(s) < .4 + (8.6 - y) * .55: return None
        fim += .8
    if y < fim: return None
    return tiras((VIO, VIO2, VIO, "402a48"), 17)(s, y)


def cauda_pano(cores, sem, m1, m0, fundo=3.5):
    """pano da cauda: tiras que alargam e acabam em bicos"""
    q = tiras(cores, sem)
    def t(f, u, v, W, H):
        if f not in ("north", "south"): return None
        x = (u + .5) / PPU - W / PPU / 2
        if f == "north": x = -x
        k = (v + .5) / H
        m = m1 + (m0 - m1) * k
        if abs(x) > m: return None
        resto = (H - v - .5) / PPU
        if resto < pontas(x, sem, fundo): return None
        c = q(x * 5.5 / m, (H - v) / PPU)
        if resto < pontas(x, sem, fundo) + .5: c = tom(c, -.3)
        return tom(c, -.4) if f == "north" else c
    return t


def cauda_lado(comp, alto, sem):
    """flanco da cauda: tiras que caem em diagonal até o chão; sem ele a cauda some de lado"""
    q = tiras((LIMO, LIMO2, LIMO3, VIO, LIMOC), sem)
    def t(f, u, v, W, H):
        if f not in ("east", "west"): return None
        d = (W - u - .5 if f == "east" else u + .5) / PPU
        y = alto - (v + .5) / PPU
        topo = alto * (1 - .93 * (min(d, comp) / comp) ** 1.25)
        if y > topo - dente(d, sem, 1.0): return None
        if y < .5 + pontas(d, sem + 1, 1.6) * max(0, 1 - d / comp): return None
        return q(d * .8 + y * .7 - 30, y)
    return t


def cauda(A):
    comp = 5.8
    for x, ang, sem in ((-7.0, -14, 31), (6.8, 14, 33), (-2.6, -5, 35), (2.4, 5, 37)):
        alto = 11.4 if abs(x) > 3 else 9.0
        A.caixa("calca", "cauda", (x, .25, 3.2), (x + .2, alto, 9.0), cauda_lado(comp, alto, sem), [0, ang, 0], [x, .25, 3.2])
    for y1, z1, comp, ang, m1, m0, cores, sem, fundo in (
            (12.6, 3.4, 13.4, 23, 4.6, 9.6, (VIO, VIO2, LIMO3), 21, 4.0),
            (12.8, 3.9, 9.6, 29, 4.4, 8.2, (LIMO, LIMO2, LIMO3, LIMOC), 23, 3.8),
            (5.0, 4.8, 5.4, 46, 7.4, 9.9, (LIMO2, LIMO3, VIO), 25, 3.0)):
        A.caixa("calca", "cauda", (-m0, y1 - comp, z1), (m0, y1, z1 + .35), cauda_pano(cores, sem, m1, m0, fundo), [ang, 0, 0], [0, y1, z1])


def corpete3(f, u, v, W, H):
    """corpete preto com painel de musgo e cadarço"""
    c = hexc("1c181f")
    if f in ("up", "down"): return tom(c, .1)
    m = abs(u - (W - 1) / 2)
    if f == "north" and m < 1.4 + (H - v) * .2:
        if m < 1 and v % 3 == 0: return hexc(VIO3)
        return hexc(LIMO2 if int(m) % 2 else LIMO3)
    if f == "south" and m < 2.5: return hexc(LIMO) if (v + int(m)) % 3 == 0 else tom(c, -.4)
    return tom(c, .14) if u % 4 == 1 else tom(c, -.3) if u % 4 == 3 else c


def monta(A):
    c, p = A.caixa, A.par
    chapeu_fendido(A)
    # ---- tronco e mangas escuras justas
    c("peito", "body", (-4.35, 19.6, -2.35), (4.35, 24.3, 2.35), renda("1c181f", 2, False))
    c("peito", "body", (-4.4, 17.8, -3.1), (4.4, 21.6, -2.4), renda("241c2a", 3, False))
    c("peito", "body", (-4.45, 13.0, -2.55), (4.45, 20.0, 2.55), corpete3)
    c("peito", "body", (-4.7, 12.3, -2.95), (4.7, 13.7, 2.95), veludo(LIMO3, 3, 3))
    c("peito", "body", (-.8, 12.2, -3.3), (.8, 13.8, -2.9), liso(CORVOC))
    p("peito", "rightArm", (-8.35, 15.6, -2.35), (-3.7, 24.3, 2.35), veludo("231d27", 1, 5))
    p("peito", "rightArm", (-8.55, 13.6, -2.55), (-3.72, 16.4, 2.55), farrapo(veludo("2c2230", 2, 4), 2, 5))
    p("peito", "rightArm", (-8.3, 12.6, -2.3), (-3.74, 14.2, 2.3), veludo(CORVO3, 1))
    manto(A)
    # ---- calça: meias, forro violeta, tiras de musgo e a cauda
    p("calca", "rightLeg", (-4.2, .4, -2.3), (.16, 12.3, 2.3), veludo("3e3632", 1, 6))
    c("calca", "body", (-4.65, 11.4, -2.75), (4.65, 12.9, 2.75), veludo(LIMO3, 4))
    cone(A, "calca", (4.7, 2.8, 2.8), (7.4, 3.8, 3.9), forro, 12.9, .5)
    cone(A, "calca", (5.0, 3.15, 3.15), (9.0, 4.8, 4.6), saia_limo, 12.9, .5)
    cone(A, "calca", (5.25, 3.45, 3.45), (8.6, 4.8, 4.5), saia_de_cima, 12.9, 4.6)
    cauda(A)
    # ---- botins de salto
    p("bota", "rightLeg", (-4.35, .1, -2.55), (-.2, 3.6, 2.55), couro("241f22"))
    p("bota", "rightLeg", (-4.55, 3.0, -2.75), (-.18, 4.2, 2.75), couro("332b2e"))
    p("bota", "rightLeg", (-4.45, 0, -3.4), (-.22, 1.4, 2.7), liso(CORVO3))
    p("bota", "rightLeg", (-3.6, .15, -4.0), (-1.1, 1.1, -3.3), couro("241f22"))
    descola(A)
