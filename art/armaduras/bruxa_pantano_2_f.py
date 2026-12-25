"""Bruxa do Pântano, visual 2, corte feminino: chapéu pontudo com uma cortina de ervas penduradas na aba, corpete preto
com frascos, ombros violeta, mangas de musgo e saia violeta em farrapos sobre outra verde, aberta na frente."""
from kit import *
from kit import _rot
from bruxa_pantano_f import *
from sol_morto_f import descola

VIOLETA, VIOLETA2, VIOLETA3 = "4c2a4e", "3a1f3e", "26142a"
OLIVA, OLIVA2, OLIVA3, OLIVAC = "424e2c", "313b20", "1f2615", "59683a"
FOLHA, FOLHA2, FOLHA3, TALO = "56662f", "404e22", "6f7f3c", "4a3c22"
PALHA, PALHA2, LILAS = "9a8440", "6e5c2a", "8a58a0"


def ramo(sem, cores=(FOLHA, FOLHA2, FOLHA3), talo=TALO, flor=None):
    """feixe de ervas amarrado, de ponta-cabeça: fio, amarra de corda e o maço cheio que abre, com a barra em pontas"""
    def t(f, u, v, W, H):
        if f not in ("north", "south") or W < 3: return None
        uu = u if f == "north" else W - 1 - u
        meio = (W - 1) / 2; d = uu - meio
        topo = max(2, round(H * .2))
        if v < topo: return hexc(CORDA) if uu == W // 2 else None
        if v < topo + 2: return tom(hexc("a8834a"), -.25 * (v - topo)) if abs(d) <= 1.1 else None      # a amarra
        k = (v - topo - 2) / max(1, H - topo - 3)
        if abs(d) > min(W / 2, .9 + k * W * .9) + .1: return None
        if v >= H - int(acaso("fx", sem, uu) * 3.4): return None
        col = int((uu + 9 - (d * .35 if d else 0) * k * 2) // 1)                     # hastes que se abrem
        c = hexc(cores[int(acaso("c", sem, col) * len(cores)) % len(cores)])
        if (v + col * 2) % 4 == 0: c = tom(c, .18)
        elif (v + col * 2) % 4 == 3: c = tom(c, -.3)
        if col % 3 == 0: c = tom(c, -.18)
        if flor and k > .55 and (uu + v) % 3: c = hexc(flor[(uu * 3 + v) % len(flor)])
        return c
    return t


def cortina(A, M, piv, lista, y=30.3):
    """ervas penduradas: (ângulo em graus a partir da frente, raio, largura, comprimento)"""
    piv = np.array(piv, float)
    for i, (ang, r, larg, comp) in enumerate(lista):
        a = math.radians(ang)
        p = piv + M @ (np.array([r * math.sin(a), y, -r * math.cos(a)]) - piv)
        for k, vira in enumerate((0, 90)):                                    # duas placas em cruz: o feixe tem volume
            e = .12 + .02 * k
            solto(A, "elmo", "head", (p[0] - larg / 2, p[1] - comp, p[2] - e), (p[0] + larg / 2, p[1] + .3, p[2] + e), ramo(i * 7 + 3 + k),
                  _rot(0, vira - ang * .7, 0), p)


def chapeu_ervas(A):
    piv = (0, 30.5, 0); M = _rot(-6, 0, 5)
    aba(A, M, piv, [10.6, 11.3, 10.2, 11.0, 10.0, 11.4, 10.4, 11.0, 10.2, 11.2], PRETO, CARVAO, y=30.2, gr=.8, sem=23)
    solto(A, "elmo", "head", (-6.4, 30.7, -6.4), (6.4, 31.6, 6.4), por(feltro(CARVAO, 29), up=lambda f, u, v, W, H:
          None if min(u, W - 1 - u) + min(v, H - 1 - v) < 6 else tom(hexc(CARVAO), .05 if (u + v) % 7 else -.2)), M, piv)
    pontos = [(0, 30.8, 0), (.1, 33.6, .2), (.3, 36.0, .5), (.8, 38.2, .9), (1.7, 40.0, 1.3), (3.1, 41.1, 1.6), (4.8, 41.0, 1.8),
              (6.1, 39.6, 1.8), (6.0, 37.4, 1.7)]
    largs = [10.0, 8.3, 6.8, 5.4, 4.2, 3.2, 2.3, 1.4]
    for i, (a, b, w) in enumerate(zip(pontos, pontos[1:], largs)):
        cor = OLIVA2 if i == 0 else CARVAO if i % 2 else "262028"
        vara(A, "elmo", "head", a, b, w, w - .07 * (i % 2), feltro(cor, i + 40, OLIVA if i == 0 else VIOLETA2 if i == 1 else None),
             M, piv, sobra=.25 if w > 2 else .1)
    cortina(A, M, piv, [(-26, 9.4, 2.6, 4.8), (26, 9.2, 2.6, 5.6), (-52, 10.2, 3.2, 7.4), (56, 10.0, 3.2, 6.2), (-84, 10.6, 3.4, 8.2),
                        (86, 10.6, 3.4, 8.4), (-116, 10.0, 3.2, 7.0), (118, 10.4, 3.2, 7.6), (-150, 10.0, 3.2, 7.8), (152, 10.2, 3.2, 6.8),
                        (180, 10.0, 3.4, 6.4)])


def corpete2(f, u, v, W, H):
    """espartilho preto com presilhas de prata na frente e cadarço nas costas"""
    c = hexc(PRETO)
    if f in ("up", "down"): return tom(c, .1)
    m = abs(u - (W - 1) / 2)
    if v == 0: return hexc(CARVAO)
    if f == "north":
        if m < 1: return hexc("8d8a96") if v % 3 == 1 else hexc(PRETO2)
        if m < 3 and v % 3 == 1: return hexc("55525c")
    if f == "south" and m < 2.5: return hexc("6a6470") if (v + int(m)) % 3 == 0 else hexc(PRETO2)
    return tom(c, .15) if u % 4 == 1 else tom(c, -.3) if u % 4 == 3 else c


def colo2(f, u, v, W, H):
    if f == "up": return tom(hexc(OLIVA), .1)
    if f == "down": return hexc(OLIVA3)
    if f != "north": return veludo(OLIVA2, 1)(f, u, v, W, H)
    m = abs(u - (W - 1) / 2)
    abre = (H - 3 - v) * 1.1
    if m < abre: return None if (u % 3 == 1 and v % 3 == 1) else hexc("2b1f2a")
    if m < abre + 1 or v == 0 and m < 7: return hexc(PRETO2)
    if m < 1 and v > H - 4: return hexc(OLIVA3)
    return veludo(OLIVA, 2, 4)(f, u, v, W, H)


def violeta(s, y, sem=0):
    k = pregas(s, y, sem, 2.7, .14)
    return hexc("603866" if k < .14 else VIOLETA if k < .58 else VIOLETA2 if k < .84 else VIOLETA3)


def oliva(s, y, sem=0):
    k = pregas(s, y, sem, 2.2, .1)
    return hexc(OLIVAC if k < .24 else OLIVA if k < .62 else OLIVA2 if k < .86 else OLIVA3)


def abertura(y):
    return max(0, (11.6 - y) * .36)


def saia_verde(lado, s, y, m):
    """saia de baixo: farrapos compridos de musgo"""
    fim = .5 + dente(s, 81 + (lado == "s"), 2.6, 3) + (dente(s, 82, .8, 1))
    if y < fim: return None
    if lado == "f" and abs(s) < abertura(y) + dente(y, 83, .7): return None
    if y > 8.5: return violeta(s, y, 3)
    c = oliva(s, y, 1)
    return tom(c, -.3) if y < fim + .5 else c


def saia_violeta(lado, s, y, m):
    """sobressaia violeta: pontas longas e desiguais, mais compridas atrás e nos lados"""
    q = abs(s) / max(1, m)
    base = {"f": 7.4 - 4.2 * q, "s": 3.9, "t": 3.4}[lado]
    fim = base + dente(s, 85 + (lado == "s") * 2 + (lado == "t") * 5, 3.0, 4) - (.9 if int((s + 40) * 2) % 4 in (1, 2) else 0)
    if y < fim: return None
    if lado == "f" and abs(s) < abertura(y) + dente(y, 86, .6): return None
    c = violeta(s, y, 0)
    if acaso("vv", lado, int((s + 40) * .8), int(y * .6)) > .88: c = tom(c, -.18)
    return tom(c, -.4) if y < fim + .5 else c


def bolsa(f, u, v, W, H):
    c = hexc("8a6428")
    if f == "up": return tom(c, .2)
    if (u in (0, W - 1) and v in (0, H - 1)): return None
    if v == 1: return hexc("3a2a14")
    return tom(c, .25) if u == 1 and v == 2 else tom(c, -.3) if v >= H - 2 or u >= W - 2 else c


def monta(A):
    c, p = A.caixa, A.par
    chapeu_ervas(A)
    # ---- tronco
    c("peito", "body", (-4.35, 19.6, -2.35), (4.35, 24.3, 2.35), renda(PRETO, 2, False))
    c("peito", "body", (-4.45, 18.6, -3.4), (4.45, 22.4, -2.4), colo2)
    c("peito", "body", (-4.45, 13.2, -2.55), (4.45, 19.4, 2.55), corpete2)
    c("peito", "body", (-4.6, 18.8, -3.55), (4.6, 19.7, 2.9), liso(PRETO2))
    p("peito", "body", (-4.6, 21.4, -2.95), (-2.6, 24.6, 2.9), veludo(VIOLETA2, 1))
    c("peito", "body", (-4.5, 18.4, 2.45), (4.5, 24.45, 3.0), veludo(OLIVA2, 2))
    c("peito", "body", (-2.2, 23.9, -2.75), (2.2, 24.55, -2.3), liso(PRETO2))
    c("peito", "body", (-.6, 22.7, -3.65), (.6, 23.6, -3.4), liso(OLIVAC))
    for x, y, liq in ((-3.7, 17.2, "9b3aa8"), (1.8, 16.5, "6f4a9e"), (3.9, 17.0, "a8306f")):
        pendura(A, "peito", "body", x, y + .2, -4.3, 1.8, 1.8, liq, 2.4)
    cintura(A, 12.6)
    # ---- braços: tufo violeta no ombro, manga de musgo justa até o punho
    p("peito", "rightArm", (-8.35, 13.2, -2.35), (-3.7, 23.7, 2.35), veludo(OLIVA, 3, 6))
    p("peito", "rightArm", (-9.2, 21.2, -2.8), (-3.9, 24.8, 2.8), por(farrapo(veludo(VIOLETA, 1, 4), 3, 91), up=veludo(VIOLETA, 2)))
    p("peito", "rightArm", (-8.7, 24.3, -2.3), (-4.4, 25.3, 2.3), veludo("5a3260", 3))
    p("peito", "rightArm", (-8.5, 12.8, -2.5), (-3.72, 14.0, 2.5), veludo(PRETO, 1))
    # ---- calça: meias escuras, forro e as duas saias
    p("calca", "rightLeg", (-4.2, .4, -2.3), (.16, 12.3, 2.3), veludo("4a4038", 1, 6))
    c("calca", "body", (-4.65, 11.4, -2.75), (4.65, 13.0, 2.75), veludo(VIOLETA2, 4))
    cone(A, "calca", (4.75, 2.85, 2.85), (9.0, 8.0, 8.2), saia_verde, 12.9, .4)
    cone(A, "calca", (5.0, 3.15, 3.15), (9.45, 8.4, 8.6), saia_violeta, 12.9, .4)
    # ervas, bolsa e palha penduradas no cinto
    for osso, x0, y0, larg, comp, sem, cores, flor in (("saia_r", -6.3, 5.4, 2.8, 6.8, 11, (FOLHA, FOLHA2, FOLHA3), (LILAS, "6a4080", "a070b8")),
                                                       ("saia_r", -3.6, 6.8, 3.0, 5.6, 17, (FOLHA, FOLHA2, FOLHA3), None),
                                                       ("saia_l", 2.6, 5.6, 2.8, 6.8, 23, (PALHA, PALHA2, PALHA), None)):
        c("calca", osso, (x0, y0, -3.85), (x0 + larg, y0 + comp, -3.6), ramo(sem, cores, TALO if flor is None else "3a2a30", flor),
          [-24, 0, 0], [x0, 12.9, -3.5])                          # inclinados como a saia
    c("calca", "saia_l", (.6, 11.0, -3.9), (1.1, 12.6, -3.5), liso(CORDA, False), [-24, 0, 0], [.85, 12.9, -3.5])
    c("calca", "saia_l", (-.2, 8.8, -4.4), (1.9, 11.1, -3.5), bolsa, [-24, 0, 0], [.85, 12.9, -3.5])
    c("calca", "saia_l", (5.3, 7.4, -4.0), (6.0, 12.2, -3.5), liso("8a7858"), [-24, 0, 12], [5.6, 12.2, -3.7])
    # ---- botins pretos
    p("bota", "rightLeg", (-4.35, .1, -2.55), (-.2, 3.8, 2.55), couro("2a2226"))
    p("bota", "rightLeg", (-4.55, 3.2, -2.75), (-.18, 4.4, 2.75), couro("3a2e30"))
    p("bota", "rightLeg", (-4.45, 0, -3.3), (-.22, 1.4, 2.7), liso(PRETO2))
    p("bota", "rightLeg", (-3.6, .15, -3.9), (-1.1, 1.1, -3.2), couro("2a2226"))
    realca(A)
    descola(A)
