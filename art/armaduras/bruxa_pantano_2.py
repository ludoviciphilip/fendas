"""Bruxa do Pântano, visual 2, corte masculino: chapéu roxo com maços de ervas pendurados, rosto na sombra, pelerine com
renda preta, velas no ombro esquerdo, bandoleira de frascos, túnica fechada até os pés e capa em farrapos."""
from kit import *
from kit import _rot
from bruxa_pantano_f import *
from bruxa_pantano import tecido, debruado, ROXO, ROXO2, ROXO3, ROXOC
from bruxa_pantano_2_f import ramo, OLIVA, OLIVA2, OLIVA3, OLIVAC
from sol_morto_f import descola

NOITE, NOITE2 = "171219", "0d0a10"
ERVAS = ("6d7430", "555c26", "858a3e")


def chapeu(A):
    piv = (0, 30.5, 0); M = _rot(-6, 0, 3)
    aba(A, M, piv, [10.4, 11.2, 10.0, 10.8, 9.8, 11.0, 10.2, 11.2, 10.0, 11.0], ROXO3, ROXO2, y=30.2, gr=1.0, sem=41)
    solto(A, "elmo", "head", (-6.6, 30.8, -6.6), (6.6, 31.7, 6.6), por(feltro(ROXO3, 43), up=lambda f, u, v, W, H:
          None if min(u, W - 1 - u) + min(v, H - 1 - v) < 6 else tom(hexc(ROXO2), .05 if (u + v) % 7 else -.2)), M, piv)
    pontos = [(0, 30.8, 0), (-.1, 34.2, .1), (-.4, 37.0, .4), (-1.1, 39.4, .8), (-2.4, 41.2, 1.1), (-4.2, 42.2, 1.3), (-6.2, 42.0, 1.4),
              (-8.2, 40.6, 1.4)]
    largs = [10.4, 8.6, 6.9, 5.4, 4.0, 2.8, 1.7]
    for i, (a, b, w) in enumerate(zip(pontos, pontos[1:], largs)):
        t = feltro(ROXO if i % 2 == 0 else ROXO2, i + 60, OLIVA if i == 0 else None)
        vara(A, "elmo", "head", a, b, w, w - .07 * (i % 2), t, M, piv, sobra=.25 if w > 2 else .1)
    mundo = lambda x, y, z: np.array(piv) + M @ (np.array([x, y, z], float) - np.array(piv))
    # maço pendurado na ponta da copa e três na aba
    for i, (pt, larg, comp) in enumerate(((mundo(-7.9, 40.6, 1.2), 3.8, 6.4), (mundo(-10.6, 30.4, -1.8), 3.8, 6.6), (mundo(-7.4, 30.4, -7.2), 3.0, 6.0),
                                          (mundo(10.4, 30.4, -1.8), 3.6, 6.2))):
        x, y, z = (float(q) for q in pt)
        z = min(z, -1.2 - .2 * i) if i else -1.0
        for k, ang in enumerate((0, 90) if i != 2 else (0,)):
            A.caixa("elmo", "head", (x - larg / 2, y - comp, z - .12 * (1 + k * .4)), (x + larg / 2, y + .1, z + .12 * (1 + k * .4)),
                    ramo(100 + i * 3, ERVAS), [0, ang, 0], [x, y, z])


def capuz(A):
    c, p = A.caixa, A.par
    c("elmo", "head", (-4.4, 23.8, -4.4), (4.4, 31.4, 4.4), por(liso(NOITE, False), north=lambda f, u, v, W, H:
      hexc("08060a" if 2 < u < W - 3 and v > 2 else "171019")))
    p("elmo", "head", (-4.9, 23.6, -4.85), (-3.5, 31.0, -2.0), tecido(ROXO3, 4))
    c("elmo", "head", (-4.75, 30.2, -4.75), (4.75, 31.5, -3.6), tecido(ROXO3, 2))
    c("elmo", "head", (-5.0, 23.4, 3.6), (5.0, 30.9, 5.0), debruado(tecido(ROXO3, 1), ROXO2, 2, 63))


def lacado(sem=0, fundo=3, alto=3):
    """renda preta rasgada: arcos claros e barra em dentes"""
    def t(f, u, v, W, H):
        if f == "down": return None
        c = hexc(NOITE)
        if f == "up": return c
        corte = round(acaso("lc", sem, f in ("east", "west"), u // 2) * fundo)
        if v >= H - corte: return None
        a, b = (u + sem) % 4, v % 3
        if (a, b) in ((1, 0), (2, 0), (0, 1), (3, 1)): return tom(c, .24)
        if (a, b) == (1, 2): return tom(c, .15)
        return c
    return t


def tunica(lado, s, y, m):
    """túnica roxa aberta sobre um pano preto, com faixas de renda que sobem até o meio"""
    meio = .9 + (12.9 - y) * .16
    barra = .35 + dente(s, 91 + (lado == "t"), .9, 3)
    if y < barra: return None
    if lado == "f" and abs(s) < meio:
        k = pregas(s, y, 1, 2.0)
        c = hexc("241d28" if k < .25 else NOITE if k < .7 else NOITE2)
        return c
    if lado == "f" and abs(s) < meio + 1.1: return hexc(ROXOC if abs(s) < meio + .55 else ROXO3)
    q = abs(s) / max(1, m)
    renda_y = 6.4 - 3.4 * q if lado == "f" else 4.6 + .7 * math.sin(s * 1.1)
    if renda_y - 1.7 - dente(s, 93, 1.0) < y < renda_y + .3:
        if y > renda_y - .2: return hexc("0a080c")
        return hexc("2a222e" if (int((s + 40) * PPU) + int(y * PPU) * 2) % 5 < 2 else NOITE)
    if y < barra + .9: return hexc(ROXO3)
    k = pregas(s, y, 3, 3.0, .12)
    return hexc("5a3760" if k < .14 else "432a48" if k < .6 else "351f3a" if k < .86 else ROXO3)


def capa(f, u, v, W, H):
    """capa em um pano só: alarga para baixo e termina em tiras"""
    if f not in ("north", "south"): return None
    x = (u + .5) / PPU - W / PPU / 2
    if f == "north": x = -x
    k = (v + .5) / H
    if abs(x) > 6.0 + 3.6 * k: return None
    fim = (v + .5) / PPU
    if fim > H / PPU - .3 - dente(x, 95, 4.0, 3) - (1.6 if int((x + 40) * 1.3) % 4 == 0 else 0): return None
    p = ((x / (6.0 + 3.6 * k)) * 4.2 + 9) % 1
    c = hexc("3a2442" if p < .2 else "31203a" if p < .65 else "2a1a32")
    if fim > H / PPU - 4.6 and dente(x, 96, 1.0) > .5: c = hexc(NOITE)
    return tom(c, -.2) if f == "north" else c


def monta(A):
    c, p = A.caixa, A.par
    chapeu(A)
    capuz(A)
    # ---- tronco, gola e pelerine de duas voltas
    c("peito", "body", (-4.45, 12.6, -2.6), (4.45, 24.2, 2.6), lambda f, u, v, W, H:
      hexc(NOITE) if f == "north" and abs(u - (W - 1) / 2) < 2 else tecido(ROXO2, 3)(f, u, v, W, H))
    p("peito", "body", (-4.9, 22.2, -3.3), (-1.4, 24.9, -2.6), debruado(tecido(ROXO, 3), ROXOC, 1, 3, 1), [0, 0, 10], [-3, 23, -3])
    c("peito", "body", (-5.2, 22.3, -3.0), (5.2, 24.7, -2.55), debruado(tecido(ROXO2, 2), ROXOC, 1, 5, 1))
    c("peito", "body", (-5.5, 19.8, 2.4), (5.5, 24.6, 3.6), debruado(tecido(ROXO, 5), ROXOC, 2, 7, 1))
    c("peito", "body", (-5.3, 18.3, 2.7), (5.3, 20.6, 3.4), lacado(9, 4))
    # bandoleira em diagonal, do ombro esquerdo à cintura, com cinco frascos
    piv = (0, 19.2, -3.8); Z = _rot(0, 0, 36)
    solto(A, "peito", "body", (-8.0, 18.3, -3.75), (7.6, 20.1, -3.15), por(couro("4a2f20"), up=couro("5a3c28")), Z, piv)
    for i, liq in enumerate(("8a3ab0", "8a3ab0", "7b4aa8", "3f9a62", "3f9a62")):
        q = np.array(piv) + Z @ np.array([-5.8 + 2.75 * i, -.1, 0])
        x, y = float(q[0]), float(q[1])
        c("peito", "body", (x - .8, y - 1.5, -4.75), (x + .8, y + .9, -3.95), frasco(liq), [0, 0, 36], [x, y, -4.3])
        c("peito", "body", (x - .45, y + .85, -4.6), (x + .45, y + 1.7, -4.1), rolha, [0, 0, 36], [x, y, -4.3])
    # cinto com fivela
    c("peito", "body", (-4.75, 12.9, -2.95), (4.75, 14.7, 2.95), couro("34231b", "6b4a30"))
    c("peito", "body", (-1.4, 12.6, -3.4), (1.4, 15.0, -2.9), desenho(["aaaaa", "akkka", "akaaa", "akkka", "aaaaa"], {"a": LATAO, "k": "2a1c14"}))
    # ---- braços: ombreira em camadas, manga larga e punho de renda
    p("peito", "rightArm", (-8.4, 15.8, -2.4), (-3.7, 24.3, 2.4), tecido(ROXO2, 1, 5))
    p("peito", "rightArm", (-9.4, 21.8, -3.0), (-3.95, 24.9, 3.0), debruado(tecido(ROXO, 3), ROXOC, 2, 21, 1))
    p("peito", "rightArm", (-9.9, 19.3, -3.3), (-4.6, 22.6, 3.3), lacado(23, 4))
    p("peito", "rightArm", (-8.6, 14.6, -2.85), (-3.72, 18.2, 2.85), debruado(tecido(ROXO, 2), ROXOC, 1, 25, 1))
    p("peito", "rightArm", (-8.75, 13.0, -3.1), (-3.75, 15.6, 3.1), lacado(27, 3))
    p("peito", "rightArm", (-8.35, 11.6, -2.35), (-3.72, 14.2, 2.35), couro(NOITE))
    # velas sobre o ombro esquerdo
    for x, z, h in ((6.4, -1.4, 3.0), (8.2, .2, 2.0)):
        vela(A, x, 25.0, z, h, None, (0, 0, 0), 1.3, "peito", "leftArm")
    # capa
    comp = math.hypot(21.6, 5.2)
    c("peito", "capa", (-9.6, 23.8 - comp, 3.75), (9.6, 23.8, 4.05), capa, [round(math.degrees(math.atan2(5.2, 21.6)), 2), 0, 0], [0, 23.8, 3.75])
    # ---- calça: túnica fechada até o pé
    p("calca", "rightLeg", (-4.2, .4, -2.32), (.16, 12.3, 2.32), tecido(NOITE, 2, 4))
    c("calca", "body", (-4.6, 11.4, -2.75), (4.6, 12.9, 2.75), tecido(ROXO3, 4))
    cone(A, "calca", (4.75, 2.85, 2.85), (7.9, 7.6, 7.8), tunica, 12.9, .3)

    def abas(lado, s, y, m):
        """abas de renda nos quadris"""
        fim = 8.2 - dente(s, 97 + (lado == "s"), 2.6, 3)
        if y < fim or (lado == "f" and abs(s) < 1.8 + (12.9 - y) * .25): return None
        if y < fim + 1.6: return hexc("2a222e" if (int((s + 40) * PPU) + int(y * PPU) * 2) % 5 < 2 else NOITE)
        return hexc("432a48" if pregas(s, y, 5, 2.6) < .5 else "351f3a")

    cone(A, "calca", (5.0, 3.1, 3.1), (6.8, 6.4, 6.6), abas, 12.9, 5.4)
    # ---- botas
    bota = couro("2a1f20", "4a3a3a")
    p("bota", "rightLeg", (-4.4, .1, -2.6), (-.14, 5.4, 2.6), bota)
    p("bota", "rightLeg", (-4.65, 4.8, -2.85), (-.18, 6.4, 2.85), lacado(31, 2))
    p("bota", "rightLeg", (-4.5, 0, -3.3), (-.2, 1.6, 2.75), liso(NOITE2))
    realca(A)
    descola(A)
