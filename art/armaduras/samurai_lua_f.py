"""Samurai da Lua, corte feminino: quimono de guerra azul-noite de ombros à mostra com fenda, obi de placas prateadas com
laço grande na frente e atrás, UMA ombreira (ombro direito), coroa com as fases da lua e grevas de prata."""
from kit import *

NOITE, NOITE2, NOITE3, BRILHO = "1b234a", "121833", "0b0f24", "2b3870"
PRATA, PRATA2, LUA, DEBRUM = "868d99", "555b68", "c3c9d2", "6a769c"


def renda(cor, semente=0, aberta=False):
    """tule com poucos furos: a pele é de cada skin e não se pinta"""
    c = hexc(cor)
    def t(f, u, v, W, H):
        if f in ("up", "down"): return tom(c, -.1)
        a, b = (u + semente) % 6, (v + (u + semente) // 6 * 3) % 6
        if (a, b) == (2, 2): return tom(c, .32)
        if (a, b) in ((2, 1), (1, 2), (3, 2), (2, 3)): return tom(c, .18)
        if (a, b) == (5, 5): return None
        if aberta and (u + v) % 2 and v % 3 != 0: return None
        return tom(c, -.1) if (u + v) % 2 else c
    return t


def seda(sem=0, topo=None, base=NOITE):
    """seda pesada: dobras diagonais largas, contínuas entre os anéis (topo = y de cima da caixa)"""
    c, l, e, p = map(hexc, (base, BRILHO, NOITE2, NOITE3))
    def t(f, u, v, W, H):
        if f == "up": return tom(c, .05)
        if f == "down": return p
        g = v if topo is None else (13 - topo) * PPU + v
        k = (u + g // 3 + sem) % 8
        col = l if k == 1 else c if k in (0, 2, 3, 4) else e if k in (5, 7) else p
        return tom(col, -.25) if v == H - 1 else col
    return t


def pregas(sem, topo, debrum=False):
    """pregas em pé da cauda e das costas, com um vinco escuro entre os degraus"""
    c, l, e, p = map(hexc, (NOITE, BRILHO, NOITE2, NOITE3))
    def t(f, u, v, W, H):
        if f == "up": return tom(c, .12)
        if f == "down": return p
        k = (u + sem) % 6
        col = l if k == 1 else c if k in (0, 2, 3) else e if k == 4 else p
        if v == 0: col = tom(col, .12)
        if v == H - 1: col = tom(hexc(DEBRUM), -.3) if debrum else p
        return col
    return t


def painel(x0, x1, sem=0):
    """frente da saia: desenhada pela posição no mundo. A aba da esquerda cruza em diagonal e a fenda abre no lado direito."""
    c, l, e, p, d = map(hexc, (NOITE, BRILHO, NOITE2, NOITE3, DEBRUM))
    def t_de(y0, y1):
        def t(f, u, v, W, H):
            if f in ("up", "down"): return None
            x = x1 - (u + .5) / PPU if f == "north" else x0 + (u + .5) / PPU
            if f in ("east", "west"): return c
            y = y1 - (v + .5) / PPU
            # borda da aba cruzada: de (x -2.6, y 12.5) até (x 5.6, y 2)
            borda = -1.4 + (12.5 - y) * .7
            direita = -3.6 - (12.5 - y) * .2            # o pano do lado direito, atrás da fenda
            if x >= borda:
                q = x - borda
                if q < .8: return tom(d, .28) if int(y * 2) % 3 == 0 else tom(d, .1)
                if q < 1.4: return d
                k = int((x - y * .78) * 2 + sem) % 9
                return l if k == 1 else c if k in (0, 2, 3, 4) else e if k in (5, 6, 8) else p
            if x < direita:
                if x > direita - .55: return d
                k = int((x + y * .2) * 2) % 6
                return l if k == 1 else p if k == 5 else c
            return None
        return t
    return t_de


def prata(h=PRATA, sem=9):
    return placa(h, semente=sem)


def lamina(cor=PRATA):
    """lâmina de prata: fio claro embaixo e cravos"""
    c = hexc(cor)
    def t(f, u, v, W, H):
        if f == "down": return tom(c, -.45)
        if f == "up": return tom(c, .24) if u in (0, W - 1) or v in (0, H - 1) else tom(c, .04)
        if v == H - 1: return tom(hexc(LUA), .1)
        if v == H - 2 and H > 3: return tom(c, -.34)
        if u % 4 == 2: return tom(c, -.22)
        return tom(c, .14) if v == 0 else c
    return t


def cordoes(f, u, v, W, H):
    """placa do obi: grade de cordão prateado sobre aço escuro"""
    c = hexc(PRATA)
    if f in ("up", "down"): return tom(c, .15 if f == "up" else -.4)
    if v in (0, H - 1): return tom(hexc(LUA), 0)
    if v in (1, H - 2): return tom(c, -.42)
    m = abs(u - (W - 1) / 2)
    if f in ("north", "south") and m < 4.5:
        if m < 1: return hexc(LUA) if v % 2 else tom(c, -.2)
        return hexc(LUA) if (v + int(m)) % 3 == 0 else hexc(PRATA2)
    return tom(c, -.3) if u % 5 == 0 else tom(c, .12) if u % 5 == 1 else c


def disco(fase, x0=0):
    """fase da lua numa placa vazada: 'cheia', 'esq' e 'dir' (a metade acesa olha para o centro)"""
    def t(f, u, v, W, H):
        if f not in ("north", "south"): return None
        x = (u + .5) / W * 2 - 1
        y = (v + .5) / H * 2 - 1
        if f == "south": x = -x
        r = x * x + y * y
        if r > 1.08: return None
        if r > .55: return hexc(PRATA2) if y > 0 else hexc(PRATA)
        aceso = fase == "cheia" or (fase == "esq" and x < .05) or (fase == "dir" and x > -.05)
        return (hexc("eef1f6") if y < 0 else hexc(LUA)) if aceso else hexc("141a30")
    return t


def crescente(abre):
    """lua em foice; abre = +1 com as pontas para a direita da textura vista de frente"""
    def t(f, u, v, W, H):
        if f not in ("north", "south"): return None
        def d(i, j):
            if not (0 <= i < W and 0 <= j < H): return False
            x, y = (i + .5) / W * 2 - 1, (j + .5) / H * 2 - 1
            if (f == "south") != (abre < 0): x = -x
            return x * x + y * y <= 1.1 and (x - .65) ** 2 + (y + .1) ** 2 > .72
        if not d(u, v): return None
        return hexc("e4e8ee") if not d(u, v - 1) else hexc(PRATA) if not d(u, v + 1) else hexc(LUA)
    return t


def descola(A):
    """afasta em .05 toda face que ficou no mesmo plano de outra do mesmo osso (senão pisca no jogo)"""
    for _ in range(12):
        mudou = False
        for i, a in enumerate(A.cubos):
            for b in A.cubos[i + 1:]:
                if a["osso"] != b["osso"] or a["giro"] or b["giro"]: continue
                for k in range(3):
                    if not all(min(a["ate"][j], b["ate"][j]) - max(a["de"][j], b["de"][j]) > .05 for j in range(3) if j != k): continue
                    for lado, s in (("de", -1), ("ate", 1)):
                        if abs(a[lado][k] - b[lado][k]) < .045: b[lado][k] = a[lado][k] + s * .05; mudou = True
        if not mudou: return


def monta(A):
    c, p = A.caixa, A.par

    # ---- elmo: diadema fino por fora do cabelo, hastes, três discos, duas foices e os grampos
    aro = prata(PRATA2, 3)
    c("elmo", "head", (-4.9, 31.7, -5.05), (4.9, 32.15, -4.75), prata(PRATA2))
    p("elmo", "head", (-5.05, 31.72, -4.8), (-4.75, 32.12, 2.0), aro)
    c("elmo", "head", (-3.6, 32.75, -3.2), (3.6, 33.3, -2.4), liso(PRATA2))
    p("elmo", "head", (-4.95, 32.0, -3.1), (-3.5, 32.9, -2.5), liso(PRATA2))
    for x, h, fase in ((0, 36.5, "cheia"), (-3.3, 35.7, "dir"), (3.3, 35.7, "esq")):
        c("elmo", "head", (x - .25, 33.2, -2.95), (x + .25, h - 1.1, -2.6), liso(PRATA))
        c("elmo", "head", (x - 1.6, h - 1.6, -3.15), (x + 1.6, h + 1.6, -2.75), disco(fase))
    c("elmo", "head", (-7.6, 32.2, -3.45), (-4.6, 35.2, -3.05), crescente(-1))
    c("elmo", "head", (4.6, 32.2, -3.45), (7.6, 35.2, -3.05), crescente(1))
    # grampos compridos atravessados
    p("elmo", "head", (-8.3, 32.2, -2.2), (-3.6, 32.7, -1.7), prata(LUA, 2), [0, 0, -12], [-4.5, 32.4, -2])
    # coque preso: pente de prata na nuca (o cabelo é o da skin)
    c("elmo", "head", (-3.0, 29.6, 4.8), (3.0, 30.6, 5.3), prata(PRATA, 6))

    # ---- peito: ombros de tule, quimono cruzado abaixo dos ombros e gola dobrada
    c("peito", "body", (-4.32, 21.4, -2.32), (4.32, 24.3, 2.32), por(renda("2a3566", 2, True), up=renda("2a3566", 1, True)))
    c("peito", "body", (-4.45, 17.6, -2.55), (4.45, 21.9, 2.55), seda(1))
    # busto: as duas abas cruzadas do quimono, com debrum claro na borda de cima e na diagonal
    def aba(lado):
        def t(f, u, v, W, H):
            if f == "up": return tom(hexc(DEBRUM), .2)
            if f != "north": return seda(2)(f, u, v, W, H)
            d = u if lado < 0 else W - 1 - u                       # distância do meio do peito
            k = d - (H - 1 - v) * (1.0 if lado < 0 else .85)       # o V do decote
            if k < -.6: return renda("2a3566", 6, True)(f, u, v, W, H)
            if k < .5: return hexc(LUA)
            if k < 1.6: return hexc(DEBRUM)
            if v == 0: return tom(hexc(DEBRUM), .1)
            return seda(3 if lado < 0 else 0)(f, u, v, W, H)
        return t
    c("peito", "body", (-4.25, 18.7, -3.55), (-.05, 22.1, -2.45), aba(-1))
    c("peito", "body", (.05, 18.7, -3.45), (4.25, 22.15, -2.4), aba(1))
    # dobra caída da gola, na frente e nas costas
    c("peito", "body", (-4.6, 20.9, 2.4), (4.6, 22.2, 3.0), por(seda(4), up=liso(DEBRUM), south=franja(seda(4), DEBRUM)))

    # ---- obi: placas de prata em faixas, com frisos
    c("peito", "body", (-4.6, 13.3, -3.05), (4.6, 18.3, 3.0), cordoes)
    c("peito", "body", (-4.75, 17.75, -3.2), (4.75, 18.55, 3.15), lamina(PRATA))
    c("peito", "body", (-4.8, 15.45, -3.3), (4.8, 16.05, 3.25), prata(PRATA2, 1))
    c("peito", "body", (-4.85, 12.6, -3.35), (4.85, 13.6, 3.3), lamina(PRATA))
    # laço grande: nó, duas voltas redondas, duas pontas (frente e costas)
    voltas = ["   aaaaaa   ", "  abbbbbba  ", " abbccccbba ", "abcccccccdda", "abddcccccbda", "abccddddcbda", "abcccccccdda", " adccccccda ", "  addddddа  ".replace("а", "a"), "   aaaaaa   "]
    volta = por(prata(PRATA2), north=desenho(voltas, {"a": "262b3b", "b": "e8ebf0", "c": "a9b0bc", "d": "737b8a"}),
                south=desenho(voltas, {"a": "262b3b", "b": "e8ebf0", "c": "a9b0bc", "d": "737b8a"}))
    for s, za in ((-1, -4.6), (1, 3.55)):
        c("peito", "body", (-1.05, 12.5, za - .3 * (s < 0)), (1.05, 16.0, za + 1.05 + .3 * (s > 0)), por(lamina(LUA), north=cordoes, south=cordoes))
        p("peito", "body", (-4.9, 11.8, za + .1), (-.85, 16.6, za + .95), volta)
        zc = -4.35 if s < 0 else 3.8
        ponta = ["abba", "abba", "abba", "abba", "abba", "abba", "cccc", "c  c"]
        p("peito", "body", (-2.3, 8.6, zc), (-.45, 12.6, zc + .5), por(prata(PRATA2, 7), north=desenho(ponta, {"a": "3f4452", "b": LUA, "c": "e8ebf0"}), south=desenho(ponta, {"a": "3f4452", "b": PRATA, "c": LUA})), [0, 0, -8], [-1.3, 12.6, zc])

    # ---- mangas de quimono: ombro de tule, manga caída do braço, boca larga e a aba comprida atrás
    manga = por(seda(1), up=liso(DEBRUM))
    p("peito", "rightArm", (-8.3, 21.6, -2.3), (-3.7, 24.3, 2.3), renda("2a3566", 4, True))
    p("peito", "rightArm", (-8.62, 20.9, -2.55), (-3.55, 22.2, 2.55), por(seda(2), up=liso(DEBRUM), north=franja(seda(2), DEBRUM), south=franja(seda(2), DEBRUM)))
    p("peito", "rightArm", (-8.4, 16.4, -2.42), (-3.78, 21.1, 2.42), manga)
    p("peito", "rightArm", (-8.8, 14.1, -2.7), (-3.62, 16.7, 2.7), seda(3))
    p("peito", "rightArm", (-9.2, 12.4, -3.0), (-3.68, 14.4, 3.0), por(franja(seda(5), DEBRUM), down=liso(NOITE3)))
    p("peito", "rightArm", (-9.1, 7.6, 1.6), (-5.2, 13.0, 3.2), rasgado(pregas(1, 13), 4, 8, 3))

    # ---- a ombreira, só no ombro direito: capelo e lâminas que descem abrindo
    c("peito", "rightArm", (-9.3, 24.5, -2.7), (-5.0, 25.7, 2.7), lamina(PRATA), [0, 0, 8], [-5, 24.5, 0])
    for i in range(4):
        y = 23.2 - i * 1.25
        c("peito", "rightArm", (-9.9 - i * .28, y, -3.15 - (i % 2) * .2), (-5.2 - i * .3, y + 1.7, 3.15 + (i % 2) * .2),
          lamina((PRATA, "9aa1ad")[i % 2]), [0, 0, 16], [-7.5, y + 1.7, 0])
    c("peito", "rightArm", (-8.6, 22.6, -3.55), (-6.0, 25.0, -3.2), disco("cheia"))

    # ---- calça: meia de tule, cintura, abas de prata no quadril
    p("calca", "rightLeg", (-4.22, .4, -2.3), (.16, 12.3, 2.3), renda("3a3848", 3, True))
    c("calca", "body", (-4.7, 11.2, -2.8), (4.7, 12.9, 2.8), seda(2, 12.9))
    plissado = lambda s: (lambda f, u, v, W, H: None if f == "down" else tom(hexc(PRATA), .2) if f == "up" else
                          hexc(LUA) if v == H - 1 else tom(hexc(PRATA), (-.34, .16, 0, -.12)[(u + s) % 4]))
    for osso, s in (("saia_r", -1), ("saia_l", 1)):
        for i, (y0, y1, x, z) in enumerate(((11.2, 12.8, 5.5, 3.55), (10.1, 11.45, 5.9, 3.9))):
            a, b = sorted((s * x, s * (x - .7)))
            c("calca", osso, (a, y0, -z + .1 * i), (b, y1, z + .25), plissado(i + s))           # lados
            if i: continue
            a, b = sorted((s * (x - .65), s * 2.5))
            c("calca", osso, (a, y0 + .05, -z - .02), (b, y1 - .11, -z + .5), plissado(i))     # frente, deixa o laço
            a, b = sorted((s * .03, s * (x - .6)))
            c("calca", osso, (a, y0 + .1, z - .3), (b, y1 + .09, z + .32), plissado(i + 2))     # costas

    # ---- saia: cinco anéis; frente cortada em diagonal, costas em degraus
    aneis = [(12.4, 9.6, 5.15, 3.1, 3.3), (9.8, 7.0, 5.45, 3.25, 3.7), (7.2, 4.7, 5.9, 3.45, 4.3), (4.9, 2.4, 6.5, 3.7, 5.0), (2.6, .2, 7.3, 4.0, 5.6)]
    for i, (y1, y0, m, fr, co) in enumerate(aneis):
        g = .04 * (i % 2)
        for osso, x0, x1 in (("saia_r", -m, -.02), ("saia_l", .02, m)):
            c("calca", osso, (x0, y0 + g, -fr - g), (x1, y1 + g, -fr + .5), painel(x0, x1)(y0 + g, y1 + g))   # frente
        th = .65 if i == 0 else round(m - aneis[i - 1][2] + .5, 2)
        for osso, s in (("saia_r", -1), ("saia_l", 1)):
            a, b = sorted((s * (m - .05), s * (m - th - .05)))
            c("calca", osso, (a, y0 + .03, -fr + .5), (b, y1 - .03, co), seda(i * 3 + (s > 0), y1))       # lados
            a, b = sorted((s * .02, s * (m - .12)))
            c("calca", osso, (a, y0 + .06, co - max(.6, th)), (b, y1 - .06, co + .08 + g), pregas(i + 2 * (s > 0), y1))
    # ---- cauda: degraus atrás, do quadril ao chão, cada um mais largo
    for i, (m, y0, y1, z0, z1) in enumerate(((3.9, 8.0, 11.4, 3.2, 4.3), (4.9, 5.6, 8.4, 3.6, 5.2), (6.0, 3.6, 6.0, 4.2, 6.3),
                                             (7.2, 1.9, 4.0, 4.9, 7.4), (8.4, .25, 2.3, 5.5, 8.6))):
        c("calca", "cauda", (-m, y0, z0), (m, y1, z1), por(pregas(i * 2, y1, i == 4), up=pregas(i * 2 + 1, y1)))

    # ---- grevas de prata: sapato em degraus, canela em tubo, duas faixas e a joelheira alta
    greva = por(prata(PRATA, 4), north=desenho(["abccbbda", "abccbbda", "abccbbda", "abccbbda", "abcbbdda"], {"a": "3f4452", "b": PRATA, "c": LUA, "d": PRATA2}))
    p("bota", "rightLeg", (-4.35, 1.6, -2.6), (-.45, 6.6, 2.55), greva)
    p("bota", "rightLeg", (-4.5, 3.8, -2.8), (-.35, 6.0, 2.7), por(prata(PRATA2, 2), north=lamina(PRATA)))
    p("bota", "rightLeg", (-3.35, 5.4, -3.15), (-1.35, 7.8, -2.55), lamina(PRATA))         # joelheira
    p("bota", "rightLeg", (-4.45, 6.2, -2.75), (-.4, 6.85, 2.65), prata(LUA, 8))
    p("bota", "rightLeg", (-4.55, 1.5, -3.0), (-.3, 2.2, 2.7), prata(LUA, 1))
    p("bota", "rightLeg", (-4.4, 0, -3.3), (-.4, 1.6, 2.75), prata(PRATA, 11))
    p("bota", "rightLeg", (-4.0, 1.55, -3.7), (-.8, 2.5, -2.9), lamina(PRATA))
    p("bota", "rightLeg", (-4.2, .02, -4.5), (-.6, 1.0, -3.2), lamina(PRATA))
    descola(A)
