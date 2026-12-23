"""Rosa Negra, corte feminino: vestido sereia de pétalas vinho, corpete preto, rosa gigante no ombro direito, coroa de espinhos e véu.
Exemplo dos cortes femininos. Três truques que valem para todos:
- a pele não é pintada (cada skin tem a sua): decote, braços e fenda são RENDA vazada, que deixa ver o que houver embaixo;
- a cintura não pode afinar mais que o tronco da skin; ela parece fina porque o quadril e o busto passam dela;
- a saia é uma pilha de anéis, metade em saia_r e metade em saia_l, com a fenda entre elas; o que arrasta atrás fica em `cauda`."""
from kit import *
from kit import _rot

PRETO, PRETO2, FERRO = "1d1a20", "121015", "38333c"
VINHO, VINHO2, CLARO, FUNDO = "7d1428", "560d1c", "a8233b", "2a0710"
CIPO, FOLHA, ESPINHO = "5a5522", "343f1e", "b9a765"


def renda(cor, semente=0, denso=False):
    """tule com flores: malha vazada; `denso` fecha mais (véu)"""
    c = hexc(cor)
    def t(f, u, v, W, H):
        if f in ("up", "down"): return tom(c, -.1)
        a, b = (u + semente) % 7, (v + (u + semente) // 7 * 3) % 6
        if v in (0, H - 1): return tom(c, .14)
        if (a, b) == (2, 2): return tom(c, .34)
        if (a, b) in ((2, 1), (1, 2), (3, 2), (2, 3)): return tom(c, .20)
        if (a, b) in ((5, 4), (5, 0)) or (not denso and (a, b) in ((0, 5), (4, 5))): return None
        return tom(c, -.12) if (u + v) % 2 else c
    return t


def drapeado(lado, topo=12.7, base=VINHO):
    """dobras que descem do quadril para a fenda; `topo` = y de cima da caixa, para as dobras continuarem de um anel ao outro"""
    c, l, e, p = hexc(base), hexc(CLARO), hexc(VINHO2), hexc(FUNDO)
    def t(f, u, v, W, H):
        if f == "up": return tom(c, -.1)
        if f == "down": return p
        g = (12.7 - topo) * PPU + v
        if f == "north":
            d = u if lado > 0 else W - 1 - u              # distância do quadril
            k = (g - d * .62 - .035 * d * d) % 5
        else: k = (g + (1.2 if f == "south" else 0) * math.sin(u / max(1, W - 1) * math.pi)) % 5
        return l if k < 1 else c if k < 2.7 else e if k < 4 else p
    return t


def barra(sem):
    """anéis de baixo: pregas em pé que se abrem, com fundo preto entre elas"""
    c, l, e, p = map(hexc, (VINHO, CLARO, VINHO2, FUNDO))
    def t(f, u, v, W, H):
        if f == "up": return tom(c, .1)
        if f == "down": return p
        k = (u + sem) % 7
        q = l if k == 1 else c if k in (0, 2, 3) else e if k in (4, 6) else p
        return tom(q, -.32) if v == H - 1 else q
    return t


def corpete(f, u, v, W, H):
    """barbatanas em pé, cadarço nas costas e brilho de cetim"""
    c = hexc(PRETO)
    if f in ("up", "down"): return tom(c, .1)
    m = abs(u - (W - 1) / 2)
    if f == "south" and m < 2.6: return hexc("6b2433") if (v + int(m)) % 3 == 0 else tom(c, -.4)
    if u % 4 == 0: return tom(c, .24) if v < H * .6 else tom(c, .12)
    return tom(c, -.3) if u % 4 == 3 else tom(c, .07) if v % 5 == 0 else c


def petala(cor, borda):
    c, b = hexc(cor), hexc(borda)
    def t(f, u, v, W, H):
        if f in ("north", "south"):
            d, n = min(u, W - 1 - u), max(2, W // 3)
            if d + v < n: return None
            if v <= 1 or (v <= n and d + v < n + 2): return b
            if u < max(1, W // 5): return tom(c, -.45)
            return tom(c, .1) if v < H * .4 else c if v < H * .7 else tom(c, -.4)
        return b if f == "up" else tom(c, -.4)
    return t


def cipo(f, u, v, W, H):
    c = hexc(CIPO); k = (u + v) % 5
    return tom(c, .2) if k == 0 or f == "up" else tom(c, -.35) if k == 3 or f == "down" else c


def monta(A):
    c, p = A.caixa, A.par

    def vara(peca, osso, a, b, e, tinta):
        d = [q - r for q, r in zip(b, a)]; L = math.sqrt(sum(q * q for q in d)); m = [(q + r) / 2 for q, r in zip(a, b)]
        giro = [round(-math.degrees(math.asin(d[2] / L)), 2), 0, round(math.degrees(math.atan2(-d[0], d[1])), 2)]
        c(peca, osso, (m[0] - e / 2, m[1] - L / 2, m[2] - e / 2), (m[0] + e / 2, m[1] + L / 2, m[2] + e / 2), tinta, giro, m)

    # ---- elmo: véu de tule por fora do cabelo da skin e coroa de espinhos
    veu = renda("3b1d28", 1, True)
    c("elmo", "head", (-4.8, 26.6, -4.95), (4.8, 32.4, -4.75), veu)
    p("elmo", "head", (-5.0, 24.2, -4.7), (-4.8, 32.4, 4.8), veu)
    c("elmo", "head", (-5.1, 20.4, 4.8), (5.1, 32.4, 5.0), rasgado(veu, 7, 3, 1))
    c("elmo", "head", (-4.7, 32.45, -4.7), (4.7, 32.6, 4.7), renda("3b1d28", 4, True))
    for y, e, k in ((31.2, .8, 0), (32.3, .7, 1)):
        q = 5.35 - .12 * k
        for x0, x1, z0, z1 in ((-q, q, -q - .4, -q + e - .4), (-q, q, q - e + .4, q + .4), (-q - .4, -q + e - .4, -q, q), (q - e + .4, q + .4, -q, q)):
            c("elmo", "head", (x0, y - .07 * (x0 < -q), z0), (x1, y + e - .07 * (x0 < -q), z1), cipo)
    for x, z, dx, dz, h in ((-4.6, -5.6, -.9, -.7, 2.6), (-2.2, -5.6, .5, -.6, 1.9), (.4, -5.7, -.3, -.5, 3.2), (2.8, -5.6, .8, -.6, 2.0), (4.8, -5.4, 1.1, -.5, 2.7),
                            (5.6, -1.6, 1.0, .3, 2.0), (5.6, 2.4, .9, .8, 2.6), (-5.6, -1.4, -1.0, -.4, 2.1), (-5.6, 2.6, -.9, .7, 2.7), (-2.0, 5.6, -.5, .8, 2.3), (2.4, 5.6, .6, .8, 2.7)):
        vara("elmo", "head", (x, 32.2, z), (x + dx, 32.2 + h, z + dz), .6, lambda f, u, v, W, H: hexc(ESPINHO) if v < H * .5 else tom(hexc(CIPO), -.1))

    # ---- peito: tule no colo, corpete com busto e bico na frente
    c("peito", "body", (-4.35, 19.6, -2.35), (4.35, 24.3, 2.35), renda("2a1a22", 2))
    c("peito", "body", (-4.45, 12.6, -2.55), (4.45, 20.2, 2.55), corpete)
    p("peito", "body", (-4.1, 18.4, -3.65), (-.15, 21.5, -2.5), por(liso(PRETO), north=desenho(
        ["  aaaa  ", " abbbba ", "abccccba", "abccccba", "accccccd", "dccccccd", " dddddd "], {"a": "4a434e", "b": "2f2a33", "c": PRETO, "d": PRETO2})))
    c("peito", "body", (-1.0, 17.6, -3.25), (1.0, 19.6, -2.5), liso(FERRO))
    p("peito", "body", (-5.0, 11.6, -2.95), (-2.0, 13.4, 2.95), liso(PRETO), [0, 0, 7])
    c("peito", "body", (-2.1, 10.9, -3.1), (2.1, 13.2, -2.6), por(liso(PRETO), north=desenho(["aaaaaaaa", "bccccccb", ".bccccb.", "  bccb  ", "   bb   "], {"a": "4a434e", "b": FERRO, "c": PRETO}, base=liso(PRETO))))
    # mangas de tule e luvas pretas até o cotovelo
    p("peito", "rightArm", (-8.35, 18.2, -2.35), (-3.7, 24.35, 2.35), renda("2a1a22", 5))
    p("peito", "rightArm", (-8.32, 11.65, -2.32), (-3.68, 18.6, 2.32), por(liso("201c23"), north=pano("201c23", 5), south=pano("201c23", 5, 2)))
    p("peito", "rightArm", (-8.5, 17.9, -2.5), (-3.72, 18.7, 2.5), liso(FERRO))
    c("peito", "leftArm", (3.9, 22.6, -2.7), (8.7, 23.5, 2.7), cipo)
    # ---- a rosa: três voltas de pétalas viradas para a frente e para fora
    piv, base = [-8.7, 25.6, -1.6], _rot(8, 34, 0)

    def petalas(ang, r0, r1, meia, z, tinta, abre=0.):
        M = base @ _rot(0, 0, ang) @ _rot(abre, 0, 0)
        giro = [-math.degrees(math.atan2(M[2, 1], M[2, 2])), -math.degrees(math.asin(-M[2, 0])), math.degrees(math.atan2(M[1, 0], M[0, 0]))]
        c("peito", "rightArm", (piv[0] - meia, piv[1] + r0, piv[2] + z), (piv[0] + meia, piv[1] + r1, piv[2] + z + .9), tinta, [round(g, 2) for g in giro], piv)
    for i in range(6): petalas(i * 60 + 20, .5, 4.6 + .25 * (i % 2), 2.5, 1.5 - .13 * i, petala(VINHO2, "8e1d33"), 26)
    for i in range(6): petalas(i * 60 - 8, .6, 4.5 - .2 * (i % 2), 2.3, .1 - .16 * i, petala("6d1123" if i % 2 else VINHO, "b02a43"), -6)
    for i in range(5): petalas(i * 72 + 14, .4, 3.4, 1.9, -1.3 - .18 * i, petala("8a1930" if i % 2 else "6d1123", "c23450"), -14)
    for i in range(3): petalas(i * 120 + 40, .1, 2.1, 1.3, -2.6 - .2 * i, petala("5a0e1e", "a8233b"), -16)
    petalas(20, -.8, .8, .8, -3.3, petala(FUNDO, VINHO2))
    c("peito", "rightArm", (-9.6, 21.6, -2.9), (-6.4, 22.4, .6), liso(FOLHA), [0, 18, 20])
    c("peito", "rightArm", (-11.6, 23.0, 1.0), (-7.6, 23.8, 3.6), liso(FOLHA), [0, -20, -24])

    # ---- calça: meia de renda, e a saia em anéis (y de cima, meia-largura, frente, costas)
    p("calca", "rightLeg", (-4.25, .4, -2.32), (.16, 12.3, 2.32), renda("1f151b", 3))
    c("calca", "body", (-4.75, 11.3, -2.85), (4.75, 12.9, 2.85), drapeado(1, 12.9))
    aneis = [(12.7, 10.4, 5.35, 3.35, 3.4), (10.6, 8.2, 5.5, 3.5, 3.55), (8.4, 6.0, 5.2, 3.3, 3.4), (6.2, 4.4, 5.5, 3.45, 3.9),
             (4.6, 3.0, 6.5, 3.9, 4.8), (3.2, 1.7, 7.8, 4.5, 6.0), (1.9, .25, 9.3, 5.1, 7.3)]
    for i, (y1, y0, m, fr, co) in enumerate(aneis):
        t = drapeado(1, y1) if i < 5 else barra(0)
        td = drapeado(-1, y1) if i < 5 else barra(3)
        th = .6 if i < 3 else round(max(.6, m - aneis[i - 1][2] + .45), 2)      # o degrau de baixo entra sob o de cima, sem vão
        g = .03 * (i % 2)
        # a fenda abre do lado esquerdo e alarga para baixo
        ab = 0.05 if i < 1 else .5 + .55 * i
        for osso, x0, x1, tinta in (("saia_r", -m, -.05 if i < 2 else .15 - .1 * i, t), ("saia_l", ab if i < 3 else ab + .3, m, td)):
            c("calca", osso, (x0, y0, -fr - g), (x1, y1, -fr + max(.55, th * .7)), tinta)                      # frente
        for osso, s in (("saia_r", -1), ("saia_l", 1)):
            a, b = sorted((s * m, s * (m - th)))
            c("calca", osso, (a - g, y0 + .04, -fr + .55), (b + g, y1 - .04, co), t if s < 0 else td)    # lados
            a, b = sorted((s * .02, s * (m - .1)))
            c("calca", osso, (a, y0 + .02, co - max(.5, th * .9)), (b, y1 - .02, co + .1 + g), t if s < 0 else td)      # costas
    # borda de dentro da fenda: preta, dá espessura ao pano
    c("calca", "saia_r", (-.2, 1.0, -3.6), (.12, 10.2, -2.6), liso(FUNDO, False))
    # cauda curta: três panos sobrepostos que partem da saia e abrem para trás
    for i, (m, y0, y1, z0, r) in enumerate(((4.4, 6.0, 12.4, 3.5, -7), (5.6, 2.6, 7.6, 4.0, -20), (7.2, .5, 4.2, 5.4, -40))):
        c("calca", "cauda", (-m, y0, z0), (m, y1, z0 + .5), rasgado(drapeado(1, y1) if i < 2 else barra(2), 3, 31 + i, 3), [r, 0, 0], [0, y1, z0])

    # ---- botas de cano alto com cadarço
    laco = desenho(["abbbbbba", "bbcddcbb", "bbdccdbb", "bbcddcbb", "bbdccdbb", "abbbbbba"], {"a": FERRO, "b": PRETO, "c": "6b2433", "d": PRETO2})
    p("bota", "rightLeg", (-4.5, .1, -2.6), (-.12, 6.8, 2.6), por(liso(PRETO), north=laco))
    p("bota", "rightLeg", (-4.7, 6.2, -2.8), (-.16, 7.2, 2.8), liso(FERRO))
    p("bota", "rightLeg", (-4.55, 0, -4.0), (-.18, 1.7, 2.75), liso("3a1118"))
