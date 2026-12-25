"""Viúva da Lua, corte feminino: luto elegante. Vestido sereia preto com as fases da lua em prata descendo pela frente,
coroa de meia-lua com agulhas, toucado preto em bico e véu longo de filó.
A saia é justa até o joelho e abre em degraus; a prata é pintada pela posição no mundo, então continua de um degrau ao outro.
Os ajudantes `mundo`, `trilho`, `lua` e `descola` servem aos outros conjuntos da lua."""
import math
from kit import *

N, N2, NC, NL = "1d1c23", "111015", "2b2a34", "3b3a47"      # pretos do vestido
PR, PRE, PRC = "a9b0bf", "6f7688", "e6ebf5"                 # prata
MG, MGE = "343643", "262732"                                # manga


# ---------------------------------------------------------------- ajudantes
def mundo(x0, x1, y0, y1, base, arte, faces=("north",), z=None):
    """pinta `arte(x, y)` pela posição no mundo nas faces de frente/costas; None = usa a base; "" = furo.
    `z` = (z0, z1) da caixa e a face `up` entra em `faces` para o desenho subir pelo degrau (só x)."""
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
    """tule do colo: escuro, poucos furos"""
    c = hexc("26212b")
    if f != "north": return c
    if (u % 4, v % 3) == (1, 1): return None
    return tom(c, .1) if (u + v) % 4 == 0 else c


def filo(corte=None, sem=0):
    """véu de filó: xadrez de 1 px (metade furo) com barra fechada; `corte(x_rel, y_rel)` de 0 a 1 recorta o contorno"""
    def t(f, u, v, W, H):
        if f in ("up", "down"): return None
        if corte and not corte((u + .5) / W, (v + .5) / H, f): return None
        borda = u < 1 or u >= W - 1 or v >= H - 1
        if not borda and (u + v + sem) % 2: return None
        if borda: return hexc("5b5964")
        k = (u + sem) % 9
        return hexc("5a5862") if k < 2 else hexc("2c2a32") if k in (5, 6) else hexc("403e48")
    return t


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


LUAS = ["  cccc  ",
        " ccccdp ",
        "ccccpppp",
        "cdccpppp",
        " ccdppp ",
        "  pppp  ",
        "        ",
        "  cccc  ",
        " cccccc ",
        "ccc  ppp",
        " c    p ",
        "        ",
        "  pppp  ",
        " p    p "]


def frente_saia(x, y):
    a = abs(x)
    # as três fases, texel a texel (2 por px): cheia, crescente gordo e crescente fino
    col, lin = int((x + 2) * PPU), int((12.5 - y) * PPU)
    if 0 <= col < 8 and 0 <= lin < len(LUAS) and LUAS[lin][col] != " ": return hexc({"c": PRC, "p": PR, "d": PRE}[LUAS[lin][col]])
    # um arabesco em cada quadril, longe das luas
    if trilho(a, y, [(5.0, 12.4), (3.6, 11.7), (3.2, 10.4), (3.9, 9.6), (4.5, 10.2), (4.1, 10.8)], .26): return hexc(PRE)
    if trilho(a, y, [(4.9, 8.6), (3.3, 7.7), (2.9, 6.4), (3.1, 5.6)], .24): return hexc(PRE)


def barra_saia(x, y):
    """as quatro curvas que se abrem pelos degraus"""
    a = abs(x)
    if trilho(a, y, [(.5, 5.6), (.7, 3.8), (1.4, 2.2), (2.9, .3)], .32): return hexc(PR)
    if trilho(a, y, [(1.5, 5.4), (2.6, 3.4), (4.6, 1.8), (7.4, .9), (8.8, .5)], .34): return hexc(PRC if y > 3 else PR)


def toucado(x, y):
    """abertura do rosto em bico: estreita na testa e larga nas faces"""
    meia = 4.15 if y < 28.4 else 4.15 - (y - 28.4) * 1.2
    if y < 31.3 and abs(x) < meia: return ""
    if y < 31.3 and abs(x) < meia + .5: return hexc(NL)


def crescente(x, y, fora=(38.0, 5.8), dentro=(39.7, 5.0)):
    return math.hypot(x, y - fora[0]) <= fora[1] and math.hypot(x, y - dentro[0]) > dentro[1]


def coroa_lua(x0, x1, y0, y1):
    """meia-lua grande: placa vazada; de lado, o fio das pontas continua visível"""
    def t(f, u, v, W, H):
        y = y1 - (v + .5) / PPU
        if f in ("north", "south"):
            x = x1 - (u + .5) / PPU if f == "north" else x0 + (u + .5) / PPU
            if not crescente(x, y): return None
            if not crescente(x, y + .55): return hexc(PRC)
            if not crescente(x, y - .55) or not crescente(x * 1.14, y): return hexc(PRE)
            return hexc(PRC) if acaso("cl", int(x * 2 + 40) // 2, int(y * 2) // 2) > .72 else hexc(PR)
        if f in ("east", "west"): return hexc(PR) if 35.6 < y < 40.4 else None
        return None
    return t


def agulhas(x0, x1, y0, y1):
    """as agulhas de cristal no meio da meia-lua"""
    pontas = ((0, 5.2, .7), (-1.45, 3.5, .5), (1.5, 3.8, .5), (-2.6, 2.2, .45), (2.6, 2.0, .45), (-.75, 2.2, .45), (.8, 2.0, .45))
    def t(f, u, v, W, H):
        if f not in ("north", "south"): return None
        x = x1 - (u + .5) / PPU if f == "north" else x0 + (u + .5) / PPU
        y = y1 - (v + .5) / PPU - y0
        for px, alt, meia in pontas:
            if abs(x - px) <= meia * min(1, (alt - y) / 1.6 + .25) and y <= alt:
                return hexc(PRC) if y > alt - 1 or x < px - .1 else hexc(PRE) if x > px + .3 else hexc(PR)
        if y < .8 and abs(x) < 3.2: return hexc(PR)
        return None
    return t


def monta(A):
    c, p = A.caixa, A.par

    # ---- elmo: toucado preto, meia-lua, agulhas e véu
    tc = preto("17161c", False)
    c("elmo", "head", (-4.9, 24.4, -5.0), (4.9, 32.9, -4.75), mundo(-4.9, 4.9, 24.4, 32.9, tc, toucado, ("north", "south")))
    lateral = filo(None)
    def lado_toucado(f, u, v, W, H):
        if f in ("east", "west"):
            s = u / W if f == "west" else 1 - (u + .5) / W
            if v / H > .5 + .5 * min(1, max(u, W - 1 - u) / W) and 3 < u < W - 4: return None
        return tc(f, u, v, W, H)
    p("elmo", "head", (-4.95, 26.0, -4.75), (-4.75, 32.9, 4.75), tc)
    p("elmo", "head", (-4.95, 24.3, -1.0), (-4.75, 26.0, 4.75), tc)
    c("elmo", "head", (-4.9, 24.0, 4.75), (4.9, 32.9, 4.95), tc)
    c("elmo", "head", (-4.75, 32.6, -4.75), (4.75, 32.9, 4.75), tc)
    # aro da coroa e a meia-lua
    c("elmo", "head", (-4.4, 32.9, -5.25), (4.4, 34.0, -4.5), prata_solida)
    p("elmo", "head", (-4.9, 32.9, -4.5), (-4.2, 33.6, 3.0), prata_solida)
    c("elmo", "head", (-5.8, 32.2, -5.15), (5.8, 42.0, -4.65), coroa_lua(-5.8, 5.8, 32.2, 42.0))
    c("elmo", "head", (-4.0, 33.6, -5.55), (4.0, 39.0, -5.3), agulhas(-4.0, 4.0, 33.6, 39.0))
    for x, h in ((-4.75, 2.8), (-1.2, 2.0)):
        p("elmo", "head", (x - .3, 33.4, -4.3), (x + .3, 33.4 + h, -3.7), prata_solida)
    p("elmo", "head", (-4.85, 33.4, -1.6), (-4.35, 35.0, -1.0), prata_solida)
    # véu preso à cabeça: das têmporas até os ombros
    p("elmo", "head", (-5.45, 22.6, 1.4), (-5.25, 33.0, 5.2), filo(None, 1))
    c("elmo", "head", (-5.3, 29.0, 5.15), (5.3, 33.3, 5.35), filo(None, 0))
    # a queda do véu ao lado do rosto, que é o que se vê de frente
    def aba(f, u, v, W, H):
        if f not in ("north", "south"): return None
        fora = u if f == "north" else W - 1 - u
        if fora > 1 + v * .22: return None
        return filo(None, 1)(f, u, v, W, H)
    p("elmo", "head", (-7.4, 21.4, 2.2), (-5.3, 32.0, 2.4), aba)
    # véu longo nas costas: um pano trapezoidal que se afasta para baixo, mais duas abas
    pv = [0, 29.0, 5.3]
    def trap(sx, sy, f):
        meia = 6.0 + (9.6 - 6.0) * min(1, sy * 1.5)
        x = abs(sx - .5) * 19.2
        return x <= meia and not (sy > .93 and x % 2.4 > 1.5)
    c("elmo", "capa", (-9.6, 6.2, 5.3), (9.6, 29.2, 5.5), filo(trap, 0), [10, 0, 0], pv)
    p("elmo", "capa", (-9.0, 8.4, 3.3), (-8.8, 23.4, 5.3), filo(None, 1), [10, 0, 0], pv)
    p("elmo", "capa", (-8.8, 7.6, 4.9), (-6.0, 24.0, 5.1), filo(None, 1), [10, 0, 0], pv)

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

    # ---- calça: meia preta, saia justa e a barra em degraus (y de cima, y de baixo, meia-largura, frente, costas)
    p("calca", "rightLeg", (-4.2, .4, -2.3), (.16, 12.3, 2.3), preto(N2, False))
    c("calca", "body", (-4.6, 11.6, -2.75), (4.6, 12.9, 2.75), preto(N, False))
    degraus = [(13.0, 10.5, 5.25, 3.2, 3.35), (10.5, 8.0, 4.9, 3.1, 3.2), (8.0, 5.5, 4.55, 3.0, 3.1),
               (5.6, 4.4, 5.25, 3.45, 3.8), (4.6, 3.4, 6.2, 3.95, 4.6), (3.6, 2.4, 7.3, 4.5, 5.5), (2.6, 1.3, 8.5, 5.1, 6.4), (1.5, .2, 9.7, 5.7, 7.3)]
    for i, (y1, y0, m, fr, co) in enumerate(degraus):
        arte = frente_saia if i < 3 else barra_saia
        def costas(x, y, i=i):
            if i >= 3: return barra_saia(x, y)
            if trilho(abs(x), y, [(5.3, 11.6), (2.4, 10.4), (0, 10.1)], .28): return hexc(PRE)
        for osso, x0, x1 in (("saia_r", -m, .08), ("saia_l", -.08, m)):
            base = preto(N, i >= 2)
            def com_faixa(f, u, v, W, H, base=base, i=i):
                if i == 6 and f in ("east", "west") and v == 1: return hexc(PR)
                return base(f, u, v, W, H)
            t = mundo(x0, x1, y0, y1, com_faixa, arte, ("north",))
            t = mundo(x0, x1, y0, y1, t, costas, ("south",))
            if i >= 3:  # o desenho sobe pelo topo do degrau
                t = mundo(x0, x1, y0, y1, t, lambda x, y: barra_saia(x, y + .2), ("up",))
            c("calca", osso, (x0, y0, -fr), (x1, y1, co), t)
    # quinas: um segundo degrau mais estreito e fundo arredonda a barra
    for y1, y0, m, fr, co in ((3.0, 1.9, 6.2, 5.2, 6.6), (1.9, .2, 7.4, 6.4, 8.2)):
        for osso, x0, x1 in (("saia_r", -m, .1), ("saia_l", -.1, m)):
            t = mundo(x0, x1, y0, y1, preto(N), barra_saia, ("north", "south"))
            t = mundo(x0, x1, y0, y1, t, lambda x, y: barra_saia(x, y + .2), ("up",))
            c("calca", osso, (x0, y0 + .05, -fr), (x1, y1 - .05, co), t)

    # ---- botas: sapato preto com fivela de meia-lua
    p("bota", "rightLeg", (-4.35, .2, -2.55), (-.3, 5.0, 2.55), preto(N, False))
    p("bota", "rightLeg", (-4.45, 4.6, -2.65), (-.25, 5.4, 2.65), prata_solida)
    p("bota", "rightLeg", (-4.3, 0, -3.3), (-.4, 1.6, 2.6), preto(NC))
    p("bota", "rightLeg", (-3.0, 2.0, -2.85), (-1.5, 3.6, -2.45), por(preto(N), north=desenho([" aa", "a  ", " aa"], {"a": PR})))
    descola(A)
