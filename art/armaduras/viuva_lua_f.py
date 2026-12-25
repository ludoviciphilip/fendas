"""Viúva da Lua, corte feminino: luto elegante. Vestido sereia preto com as fases da lua em prata descendo pela frente,
coroa de meia-lua com agulhas, toucado preto em bico e véu longo de filó.
A saia é justa até o joelho e abre em seis degraus; a prata é pintada pela posição no mundo, então continua de um
degrau ao outro. Os ajudantes `mundo`, `trilho`, `lua`, `descola`, `flanco` e `lados` servem aos outros conjuntos."""
import math
from kit import *

N, N2, NC, NL = "1d1c23", "111015", "2b2a34", "3b3a47"      # pretos do vestido
PR, PRE, PRC = "a9b0bf", "6f7688", "e6ebf5"                 # prata
MG, MGE = "343643", "262732"                                # manga


# ---------------------------------------------------------------- ajudantes
def mundo(x0, x1, y0, y1, base, arte, faces=("north",), z=None):
    """pinta `arte(x, y)` pela posição no mundo nas faces de frente/costas; None = usa a base; "" = furo.
    A face `up` entra em `faces` para o desenho subir pelo degrau (só x)."""
    def t(f, u, v, W, H):
        if f in faces:
            if f == "up": x, y = x0 + (u + .5) / PPU, y1
            else:
                x = x1 - (u + .5) / PPU if f == "north" else x0 + (u + .5) / PPU
                y = y1 - (v + .5) / H * (y1 - y0)
            q = arte(x, y)
            if q == "": return None
            if q: return q
        return base(f, u, v, W, H)
    return t


def trilho(x, y, pontos, larg=.3):
    """o ponto está a menos de `larg` da linha quebrada `pontos`?"""
    for (ax, ay), (bx, by) in zip(pontos, pontos[1:]):
        dx, dy = bx - ax, by - ay
        k = max(0, min(1, ((x - ax) * dx + (y - ay) * dy) / (dx * dx + dy * dy or 1)))
        if math.hypot(x - ax - k * dx, y - ay - k * dy) < larg: return True
    return False


def lua(x, y, cy, r, miolo=None, desce=None):
    """disco de raio r em (0, cy); com `miolo`, tira um disco deslocado `desce` para baixo e vira crescente"""
    if math.hypot(x, y - cy) > r: return False
    return miolo is None or math.hypot(x, y - cy + desce) > miolo


def descola(A):
    """afasta em .04 toda face no mesmo plano de outra do mesmo osso"""
    for _ in range(12):
        mudou = False
        for i, a in enumerate(A.cubos):
            for b in A.cubos[i + 1:]:
                if a["osso"] != b["osso"] or a["giro"] or b["giro"]: continue
                for k in range(3):
                    if not all(min(a["ate"][j], b["ate"][j]) - max(a["de"][j], b["de"][j]) > .05 for j in range(3) if j != k): continue
                    for lado, s in (("de", -1), ("ate", 1)):
                        if abs(a[lado][k] - b[lado][k]) < .035: b[lado][k] = a[lado][k] + s * .04; mudou = True
        if not mudou: return


def flanco(z0, z1, y0, y1, pinta):
    """pano visto de lado: `pinta(z, y)` devolve a cor ou None. Chame com `c` (no `par` o z sai invertido)."""
    def t(f, u, v, W, H):
        y = y1 - (v + .5) / H * (y1 - y0)
        if f == "east": z = z0 + (u + .5) / PPU
        elif f == "west": z = z1 - (u + .5) / PPU
        elif f == "north": z = z0 + .25
        elif f == "south": z = z1 - .25
        else: return None
        return pinta(z, y)
    return t


def lados(A, peca, osso, xtopo, xbase, y0, y1, z0, z1, pinta, esp=.6):
    """as duas paredes de um pano: caixas finas em z que abrem para fora até `xbase`; dão volume ao perfil"""
    ang = math.degrees(math.atan2(xbase - xtopo, y1 - y0))
    for s in (-1, 1):
        A.caixa(peca, osso, (s * xtopo - esp / 2, y0, z0), (s * xtopo + esp / 2, y1, z1), flanco(z0, z1, y0, y1, pinta), [0, 0, s * ang], [s * xtopo, y1, 0])


# ---------------------------------------------------------------- materiais
def preto(cor=N, fio=True):
    """cetim preto: quase liso, beira de cima clara para os degraus lerem"""
    c = hexc(cor)
    def t(f, u, v, W, H):
        if f == "up": return hexc(NL) if fio else tom(c, .12)
        if f == "down": return hexc(N2)
        if fio and v == 0: return hexc(NC)
        k = (u + W) % 9
        return tom(c, .05) if k == 2 else tom(c, -.18) if k == 6 else c
    return t


def prata_solida(f, u, v, W, H):
    c = hexc(PR)
    if f == "up" or v == 0: return hexc(PRC)
    if f == "down" or (v == H - 1 and H > 1): return hexc(PRE)
    return hexc(PRC) if acaso("pv", u // 2, v // 2, W) > .7 else hexc(PRE) if u == W - 1 and W > 1 else c


def renda(f, u, v, W, H):
    """tule do colo: escuro e fechado, com o ponto da malha em tom claro (furo mostraria a camisa da skin)"""
    c = hexc("26212b")
    if f == "north" and (u % 4, v % 3) == (1, 1): return tom(c, .22)
    return tom(c, .1) if (u + v) % 4 == 0 else c


def malha(u, v):
    """filó escuro com furos regulares em losango; None no furo"""
    k = (u % 4, v % 4)
    if k in ((1, 0), (0, 1), (1, 1), (2, 1), (1, 2)): return None
    return hexc("34323c") if k in ((3, 2), (2, 3)) else hexc("232129")


def veu(corte):
    def t(f, u, v, W, H):
        if f not in ("north", "south"): return None
        d = corte((u + .5) / W, (v + .5) / H)
        if d < 0: return None
        if d < .5 or v >= H - 1: return hexc("3d3b45")
        return malha(u, v)
    return t


def luar(f, u, v, W, H):
    """prata da coroa: clara em cima e na quina, manchada como pedra da lua"""
    if f == "up" or v == 0: return hexc(PRC)
    if f == "down": return hexc(PRE)
    if u == 0: return hexc("c8cfdc")
    if u == W - 1: return hexc(PRE)
    return hexc("c8cfdc") if acaso("lr", u // 2, v // 2, W) > .66 else hexc(PR)


# ---------------------------------------------------------------- desenhos de prata
def frente_busto(x, y):
    """decote de coração com barra de prata em dentes"""
    a = abs(x)
    topo = 20.6 + min(a, 2.6) * .62
    if y > topo: return ""
    if y > topo - .55: return hexc(PRC)
    if y > topo - 1.05 and int(x * 2 + 40) % 2: return hexc(PR)


def frente_corpete(x, y):
    a = abs(x)
    if trilho(a, y, [(3.6, 19.0), (1.9, 17.6), (0, 17.0)], .28): return hexc(PR)
    r = math.hypot(x, y - 16.0)
    if y < 15.9 and 1.6 < r < 2.3: return hexc(PRC if a < 1 else PR)
    if trilho(a, y, [(4.4, 16.0), (3.5, 14.3), (2.6, 13.6)], .25): return hexc(PRE)


# as três fases, um caractere por texel: C claro, P prata, B borda cinza
# uma lista por trecho da saia justa, uma linha por texel (8 de largura, 4 para cada metade)
LUAS_ALTO = ["        ",
             "  BBBB  ",
             " BCCCCB ",
             "BCCCPCCB",
             "BCPCCCCB",
             " BCCPCB ",
             "  BBBB  "]
LUAS_BAIXO = ["  CCCC  ",
              " CCCCCC ",
              "CCB  BCC",
              "        ",
              "  CCCC  ",
              " C    C ",
              "C      C"]


def luas(base, arte, lado):
    """pinta as luas no próprio pano da frente, contando os texels a partir da emenda: placas soltas sumiam ao andar,
    porque a saia estica por anéis e o pano passava na frente delas"""
    def t(f, u, v, W, H):
        if f == "north" and v < len(arte):
            d = u if lado == "saia_r" else W - 1 - u                 # 0 = na emenda do meio
            if d < 4:
                q = arte[v][4 + d if lado == "saia_r" else 3 - d]
                if q != " ": return hexc({"C": PRC, "P": PR, "B": PRE}[q])
        return base(f, u, v, W, H)
    return t


def quadril(x, y):
    """um arabesco em cada quadril, longe das luas"""
    a = abs(x)
    if trilho(a, y, [(5.0, 12.4), (3.8, 11.7), (3.4, 10.5), (4.0, 9.7), (4.6, 10.2), (4.2, 10.8)], .26): return hexc(PRE)
    if trilho(a, y, [(4.6, 8.4), (3.2, 7.4), (2.7, 6.2), (2.9, 5.4)], .24): return hexc(PRE)


def quadril_costas(x, y):
    if trilho(abs(x), y, [(5.3, 11.6), (2.4, 10.4), (0, 10.1)], .28): return hexc(PRE)


# curvas da barra: (distância do meio, altura), na frente e atrás; e a do flanco
CURVAS = [[(.5, 3.9), (.9, 2.8), (1.8, 1.5), (3.4, .3)],
          [(2.3, 6.2), (2.9, 4.4), (4.3, 2.8), (6.4, 1.5), (9.0, .8), (10.0, .6)]]
CURVAS_LADO = [[(.8, 6.0), (1.8, 4.0), (3.4, 2.4), (5.6, 1.2), (8.6, .5)]]


def cruza(curva, y):
    """a distância do meio em que a curva passa na altura y"""
    for (a0, y0), (a1, y1) in zip(curva, curva[1:]):
        if y1 <= y <= y0: return a0 + (a1 - a0) * (y0 - y) / (y0 - y1)
    return curva[0][0] if y > curva[0][1] else curva[-1][0]


def degrau(x0, x1, y0, y1, z0, z1):
    """degrau da barra: preto com a beira acesa e os fios de prata, que dobram pelo topo para não se partirem"""
    base = preto(N, False)
    def t(f, u, v, W, H):
        if f == "down": return None
        if f == "up":
            a = abs(x0 + (u + .5) / PPU)
            for k in CURVAS:
                if y1 >= k[0][1]: continue
                p, q = sorted((cruza(k, y1), cruza(k, y1 + .9)))
                if p - .3 <= a <= q + .3: return hexc(PR)
            return hexc("2b2a33")
        y = y1 - (v + .5) / H * (y1 - y0)
        if f in ("north", "south"):
            a, curvas = abs(x1 - (u + .5) / PPU if f == "north" else x0 + (u + .5) / PPU), CURVAS
        else:
            a, curvas = abs(z0 + (u + .5) / PPU if f == "east" else z1 - (u + .5) / PPU), CURVAS_LADO
        for k in curvas:
            if trilho(a, y, k, .27): return hexc(PRC if y > 3 else PR)
        if y0 < .5 and v == H - 1: return hexc("45434d")     # beira rente ao chão
        if v == 0: return hexc("34333f")
        return base(f, u, v, W, H)
    return t


def toucado(x, y):
    """abertura do rosto em bico: estreita na testa e larga nas faces"""
    meia = 4.15 if y < 28.4 else 4.15 - (y - 28.4) * 1.2
    if y < 31.3 and abs(x) < meia: return ""
    if y < 31.3 and abs(x) < meia + .5: return hexc(NL)


def monta(A):
    c, p = A.caixa, A.par

    # ---- elmo: toucado preto
    tc = preto("17161c", False)
    c("elmo", "head", (-4.9, 24.4, -5.0), (4.9, 32.9, -4.75), mundo(-4.9, 4.9, 24.4, 32.9, tc, toucado, ("north", "south")))
    p("elmo", "head", (-4.95, 26.0, -4.75), (-4.75, 32.9, 4.75), tc)
    p("elmo", "head", (-4.95, 24.3, -1.0), (-4.75, 26.0, 4.75), tc)
    c("elmo", "head", (-4.9, 24.0, 4.75), (4.9, 32.9, 4.95), tc)
    c("elmo", "head", (-4.75, 32.6, -4.75), (4.75, 32.9, 4.75), tc)
    # tiara que dá a volta na cabeça, com pontas nas laterais e atrás
    c("elmo", "head", (-5.1, 32.7, -5.45), (5.1, 33.9, -4.5), prata_solida)
    p("elmo", "head", (-5.3, 32.75, -4.6), (-4.35, 33.75, 5.0), prata_solida)
    c("elmo", "head", (-5.1, 32.7, 4.55), (5.1, 33.7, 5.35), prata_solida)
    for x, z, h in ((-4.85, -2.6, 2.4), (-4.85, .4, 1.6), (-4.85, 3.4, 1.9), (-1.8, 4.9, 1.6)):
        p("elmo", "head", (x - .45, 33.6, z - .45), (x + .45, 33.6 + h, z + .45), luar)
        p("elmo", "head", (x - .22, 33.5 + h, z - .22), (x + .22, 34.3 + h, z + .22), luar)
    # meia-lua em degraus: cada fileira é o trecho entre o arco de fora e o de dentro
    for i in range(9):
        y0, y1 = 33.6 + i * .9, 34.5 + i * .9
        yc = (y0 + y1) / 2
        fora = round(math.sqrt(max(0, 5.8 ** 2 - (yc - 38.0) ** 2)) * 2) / 2
        dentro = min(round(math.sqrt(max(0, 5.0 ** 2 - (yc - 39.7) ** 2)) * 2) / 2, fora - 1.2)
        z0, z1 = -5.2 + (i % 2) * .04, -3.95 - (i % 2) * .04
        if dentro < .5: c("elmo", "head", (-fora, y0, z0), (fora, y1, z1), luar)
        else: p("elmo", "head", (-fora, y0, z0), (-dentro, y1, z1), luar)
    p("elmo", "head", (-4.7, 41.65, -4.95), (-3.7, 42.6, -4.2), luar)
    # agulhas de cristal na frente da meia-lua
    for x, h, w in ((0, 5.0, 1.2), (-1.55, 3.4, 1.0), (1.55, 3.7, 1.0), (-2.9, 2.2, .9), (2.9, 2.0, .9)):
        c("elmo", "head", (x - w / 2, 33.7, -6.2), (x + w / 2, 33.7 + h, -5.15), luar)
        c("elmo", "head", (x - w / 4, 33.6 + h, -5.95), (x + w / 4, 34.8 + h, -5.4), luar)

    # ---- véu: nasce atrás da coroa e cai aberto para os lados
    pv, tg = [0, 32.6, 5.4], math.tan(math.radians(7))
    def contorno(sx, sy):
        return 5.5 + 3.4 * sy - abs(sx - .5) * 17.8
    p("elmo", "head", (-5.6, 25.0, 2.0), (-5.1, 33.0, 5.4), flanco(2.0, 5.4, 25.0, 33.0, lambda z, y: malha(int(z * 2 + 40), int(y * 2))))
    c("elmo", "capa", (-8.9, 6.0, 5.4), (8.9, 32.6, 6.0), veu(contorno), [7, 0, 0], pv)
    def queda(z, y):
        atras = 5.6 + (32.6 - y) * tg
        frente = 2.6 - (29 - y) * .05
        if not frente <= z <= atras + .3 or (y < 8.5 and z < frente + 8.5 - y): return None
        if z < frente + .5 or y < 7: return hexc("3d3b45")
        return malha(int(z * 2 + 40), int(y * 2))
    lados(A, "elmo", "capa", 5.85, 8.7, 6.5, 29.0, .5, 9.0, queda)

    # ---- peito: colo de tule, corpete justo, busto em coração, ombreiras curtas e manga
    c("peito", "body", (-4.3, 19.4, -2.32), (4.3, 24.3, 2.32), renda)
    c("peito", "body", (-4.45, 12.8, -2.6), (4.45, 20.6, 2.6),
      mundo(-4.45, 4.45, 12.8, 20.6, preto(N, False), frente_corpete, ("north",)))
    p("peito", "body", (-4.3, 18.8, -3.55), (-.1, 22.6, -2.5), por(mundo(-4.3, -.1, 18.8, 22.6, preto(N, False), frente_busto), up=lambda *a: None))
    c("peito", "body", (-.5, 18.8, -3.3), (.5, 20.8, -2.55), preto(N2, False))
    c("peito", "body", (-4.55, 12.6, -2.75), (4.55, 13.4, 2.75), por(preto(N2), north=desenho(["aaaaaaaa", "bbbbbbbb"], {"a": PR, "b": N2})))
    # ombreiras em dois degraus, com fio de prata
    fio = lambda f, u, v, W, H: hexc(PRE) if v == H - 1 and f not in ("up", "down") else preto(N)(f, u, v, W, H)
    p("peito", "rightArm", (-8.9, 22.3, -2.95), (-4.1, 24.6, 2.95), fio)
    p("peito", "rightArm", (-9.6, 21.0, -2.7), (-7.2, 22.7, 2.7), fio)
    p("peito", "rightArm", (-8.4, 24.5, -2.3), (-5.2, 25.1, 2.3), preto(NC))
    def manga(f, u, v, W, H):
        c_ = hexc(MG)
        if f == "up": return hexc(N)
        if f == "down": return hexc(MGE)
        y = 24.3 - (v + .5) / PPU
        if y > 21.4 or y < 14.8: return hexc(N2 if y < 14.8 else N)
        if 17.6 < y < 18.2: return hexc(N)
        return tom(c_, -.3) if u in (0, W - 1) else tom(c_, .12) if u == 2 else c_
    p("peito", "rightArm", (-8.34, 14.0, -2.33), (-3.7, 24.3, 2.33), manga)

    # ---- calça: meia preta, saia justa até o joelho
    p("calca", "rightLeg", (-4.2, .4, -2.3), (.16, 12.3, 2.3), preto(N2, False))
    c("calca", "body", (-4.6, 11.6, -2.75), (4.6, 12.9, 2.75), preto(N, False))
    for y1, y0, m, fr in ((13.0, 9.5, 5.25, 3.2), (9.5, 6.0, 4.75, 3.05)):
        for osso, x0, x1 in (("saia_r", -m, .08), ("saia_l", -.08, m)):
            t = mundo(x0, x1, y0, y1, preto(N, False), quadril, ("north",))
            t = mundo(x0, x1, y0, y1, t, quadril_costas, ("south",))
            c("calca", osso, (x0, y0, -fr), (x1, y1, fr), luas(t, LUAS_ALTO if y1 > 10 else LUAS_BAIXO, osso))
    # sereia: seis degraus até 10 para os lados e quase 9 para a frente e para trás; duas caixas em cruz arredondam
    for i, (y1, y0, m, fr) in enumerate(((6.0, 5.0, 5.2, 3.5), (5.0, 4.0, 5.9, 4.3), (4.0, 3.0, 6.8, 5.3), (3.0, 2.05, 7.9, 6.4), (2.05, 1.1, 9.0, 7.6), (1.1, .15, 10.0, 8.6))):
        for mx, mz, d in ((m, fr * .72, 0), (m * .76, fr, .05)):
            for osso, x0, x1 in (("saia_r", -mx, .08 + d), ("saia_l", -.08 - d, mx)):
                c("calca", osso, (x0, y0 + d, -mz), (x1, y1 + d, mz + .3), degrau(x0, x1, y0 + d, y1 + d, -mz, mz + .3))

    # ---- botas: sapato preto com fivela de meia-lua
    p("bota", "rightLeg", (-4.35, .2, -2.55), (-.3, 5.0, 2.55), preto(N, False))
    p("bota", "rightLeg", (-4.45, 4.6, -2.65), (-.25, 5.4, 2.65), prata_solida)
    p("bota", "rightLeg", (-4.3, 0, -3.3), (-.4, 1.6, 2.6), preto(NC))
    p("bota", "rightLeg", (-3.0, 2.0, -2.85), (-1.5, 3.6, -2.45), por(preto(N), north=desenho([" aa", "a  ", " aa"], {"a": PR})))
    descola(A)
