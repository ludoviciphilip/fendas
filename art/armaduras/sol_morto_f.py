"""Sol Morto, corte feminino: vestido preto justo rachado de ouro aceso, corpete de couro com barbatanas de cobre, meia
máscara dourada, disco de eclipse com raios encostado na nuca e capa vermelho-escura que se abre em cauda."""
import math
from kit import *

PRETO, PRETO2, LUZP = "1d1a1c", "121012", "2c2729"
CARMIM, CARMIM2, CARMIM3, CARMIMC = "4a0f17", "350a10", "230609", "651a24"
OURO, OURO2, BRASA, BRASA2, CLARO = "96703a", "c49a52", "f2b430", "b87716", "ffe27a"
COURO, COBRE, COBRE2 = "301d13", "92592f", "bf8350"

# ---- rachaduras: traços no mundo, para continuarem de uma caixa à outra
FRENTE = [  # (x, y); x negativo = direita da personagem
    [(-4.3, 22.6), (-3.2, 21.4), (-3.4, 20.0), (-2.2, 18.9)], [(-3.3, 21.4), (-4.3, 20.3)],
    [(4.2, 23.6), (3.5, 22.0), (3.9, 20.8), (2.6, 19.3)],
    [(-1.0, 12.8), (-1.9, 10.8), (-1.4, 9.2), (-3.0, 6.9), (-2.7, 5.4), (-3.8, 3.6)], [(-1.4, 9.2), (-.5, 7.6), (-.8, 5.8)],
    [(1.6, 12.8), (1.4, 11.2), (2.8, 9.4), (2.4, 7.8), (3.3, 6.0)], [(2.8, 9.4), (4.4, 8.4)],
    [(-5.0, 11.4), (-4.0, 10.4), (-4.4, 9.0)]]
MANGA = [(-1.6, 23.8), (.2, 22.0), (-.4, 20.8), (1.1, 19.4)], [(.2, 22.0), (1.5, 22.6)], [(1.4, 16.6), (-.5, 15.4), (.2, 14.2), (-1.0, 12.8)]   # (desvio do meio do braço, y)
LADO = [(-1.2, 12.6), (.6, 10.2), (-.2, 8.4), (1.4, 5.6), (.8, 4.0)]                                 # (z, y)


def _dist(px, py, linhas):
    d = 99.
    for l in linhas:
        for (ax, ay), (bx, by) in zip(l, l[1:]):
            dx, dy = bx - ax, by - ay
            k = max(0, min(1, ((px - ax) * dx + (py - ay) * dy) / (dx * dx + dy * dy)))
            d = min(d, math.hypot(px - ax - k * dx, py - ay - k * dy))
    return d


def tecido(sem=0, dobra=7):
    """cetim preto: dobras em pé quase apagadas"""
    c, l, e = map(hexc, (PRETO, LUZP, PRETO2))
    def t(f, u, v, W, H):
        if f == "up": return tom(c, .08)
        if f == "down": return tom(e, -.3)
        k = (u + sem + v // 9) % dobra
        col = l if k == 1 else e if k == dobra - 1 else c
        return tom(col, -.3) if v == H - 1 and H > 3 else col
    return t


def rachado(de, ate, base, linhas=FRENTE, faces=("north",), meio=None):
    """pinta as rachaduras pela posição no mundo sobre a caixa de..ate; `meio` = centro do braço (rachadura da manga)"""
    def t(f, u, v, W, H):
        if f in faces:
            y = ate[1] - (v + .5) / PPU
            if f in ("north", "south"):
                x = ate[0] - (u + .5) / PPU if f == "north" else de[0] + (u + .5) / PPU
                if meio is not None: x = (x - meio) * (1 if meio < 0 else -1)
                if f == "south" and meio is None: x = -x
            else: x = de[2] + (u + .5) / PPU if f == "west" else ate[2] - (u + .5) / PPU
            d = _dist(x, y, linhas)
            if d < .21: return (hexc(CLARO if (u * 3 + v) % 11 == 0 else BRASA2 if (u + v) % 4 == 0 else BRASA), True)
            if d < .58: return hexc("070506")
        return base(f, u, v, W, H)
    return t


def capa(sem=0):
    """veludo vinho em degraus: pregas largas, barra de cada degrau com um fio mais claro"""
    c, e, p, l = map(hexc, (CARMIM, CARMIM2, CARMIM3, CARMIMC))
    def t(f, u, v, W, H):
        if f == "down": return p
        if f == "up": return tom(c, .06)
        k = int(u - W // 2 + 66 + (sem % 2) * .5) % 11                # pregas que descem de um degrau ao outro
        col = l if k == 2 else e if k in (1, 6, 7) else c
        if f == "north": col = tom(col, -.3)
        if v == H - 1: return p
        if v == H - 2 and f != "north": return tom(l, -.12)
        return col
    return t


def ouro(sem=0):
    return placa(OURO2, semente=sem)


def mascara(f, u, v, W, H):
    """meia máscara: sobrancelhas altas, olhos fundos e ponte do nariz"""
    if f in ("up", "down"): return tom(hexc(OURO2), .2 if f == "up" else -.3)
    if f in ("east", "west"): return hexc(OURO)
    linhas = [" aaaaaa  aaaaaa ", "abbbbbbaabbbbbba", "bbkkkkbbbbkkkkbb", "bkkkkkkbbkkkkkkb", "cbkkkkbccbkkkkbc", "cccccccbbccccccc", " cccc  cc  cccc "]
    l = linhas[min(v * len(linhas) // H, len(linhas) - 1)]
    ch = l[min((u if f == "north" else W - 1 - u) * len(l) // W, len(l) - 1)]
    if ch == " ": return None
    if ch == "k": return hexc("120a08")
    return (hexc({"a": CLARO, "b": BRASA, "c": BRASA2}[ch]), True) if ch != "c" else hexc(OURO2)


def eclipse(f, u, v, W, H):
    """disco preto, coroa acesa e raios finos de vários tamanhos"""
    y = H / PPU / 2 - (v + .5) / PPU
    if f not in ("north", "south"): return None
    x = (u + .5) / PPU - W / PPU / 2
    if f == "north": x = -x
    r, g = math.hypot(x, y), math.degrees(math.atan2(y, x)) % 360
    if r <= 7.2: return hexc("070506") if r < 6.7 else hexc("1c0f06")
    if r <= 7.7: return (hexc("fff3b0"), True)
    if r <= 8.35: return (hexc("ffd23e"), True)
    n = round((g - 90) / 18) % 20
    alcance = (12.8, 10.2, 11.6, 9.8)[n % 4]
    dg = math.radians(g - 90 - round((g - 90) / 18) * 18)
    meia = .85 * max(0, 1 - (r - 8.3) / (alcance - 8.3)) + .16
    if r <= alcance and abs(r * math.sin(dg)) < meia: return (hexc("ffd23e" if r < 9.2 else BRASA if r < 10.8 else BRASA2), True)
    return None


def espartilho(f, u, v, W, H):
    c = hexc(COURO)
    if f in ("up", "down"): return tom(c, .1 if f == "up" else -.3)
    m = abs(u - (W - 1) / 2)
    if v == 0: return hexc(COBRE2)
    if v == H - 1: return hexc(COBRE)
    if f == "south": return hexc(COBRE) if (v + int(m)) % 3 == 0 and m < 2 else tom(c, -.35)
    if m < 1: return hexc(COBRE2) if v % 3 else hexc(COBRE)
    if int(m - v * .25) == 3 or int(m) == 6: return hexc(COBRE if v < H * .6 else COBRE2)
    return tom(c, .1) if u % 4 == 1 else tom(c, -.2) if u % 4 == 3 else c


def colo(f, u, v, W, H):
    """busto com decote em V: tule aberto no meio, fio de ouro na borda"""
    if f != "north": return tecido(2)(f, u, v, W, H)
    m = abs(u - (W - 1) / 2)
    abre = (H - 1 - v) * .9 - .4
    if m < abre - .6:
        return None if (u + v) % 2 or v % 2 else hexc("4a3030")
    if m < abre + .5: return hexc(OURO)
    if v == 0: return hexc(OURO) if m < abre + 2.4 else hexc(LUZP)
    return tecido(2)(f, u, v, W, H)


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

    def cr(peca, osso, de, ate, base, linhas=FRENTE, faces=("north",), meio=None):
        c(peca, osso, de, ate, rachado(de, ate, base, linhas, faces, meio))

    # ---- elmo: meia máscara, hastes nas têmporas, o eclipse encostado na nuca
    c("elmo", "head", (-4.5, 26.4, -5.2), (4.5, 29.9, -4.75), mascara)
    p("elmo", "head", (-5.1, 27.6, -4.9), (-4.6, 29.2, -3.0), ouro(1))
    p("elmo", "head", (-5.05, 28.0, -3.0), (-4.75, 28.7, 4.8), liso(OURO))
    p("elmo", "head", (-5.3, 29.0, -5.15), (-4.4, 30.5, -4.8), ouro(2))
    c("elmo", "head", (-.6, 29.6, -5.35), (.6, 30.9, -4.8), brilha(BRASA, CLARO))
    c("elmo", "head", (-13.0, 16.0, 4.75), (13.0, 42.0, 5.15), eclipse)
    p("elmo", "head", (-7.9, 26.2, 4.8), (-7.45, 31.8, 5.1), brilha(BRASA2))   # espessura do disco, vista de lado
    c("elmo", "head", (-2.8, 36.4, 4.8), (2.8, 36.85, 5.1), brilha(BRASA2))
    c("elmo", "head", (-2.0, 27.0, 4.2), (2.0, 31.0, 4.8), liso(PRETO2))       # encaixe na nuca
    # ---- peito: corpo do vestido, busto com decote, espartilho
    def tronco(f, u, v, W, H):
        if f == "north" and abs(u - (W - 1) / 2) < 5.2 - v * .9: return None if (u + v) % 2 or v % 2 else hexc("4a3030")
        return tecido(1)(f, u, v, W, H)
    cr("peito", "body", (-4.3, 17.0, -2.4), (4.3, 24.3, 2.4), tronco)
    c("peito", "body", (-4.45, 19.0, -3.35), (4.45, 22.6, -2.3), rachado((-4.45, 19.0, 0), (4.45, 22.6, 0), colo))
    p("peito", "body", (-4.4, 22.3, -2.85), (-2.1, 24.45, -2.3), rachado((-4.4, 22.3, 0), (-2.1, 24.45, 0), tecido(3)))
    c("peito", "body", (-4.4, 14.6, -2.75), (4.4, 19.3, 2.75), espartilho)
    c("peito", "body", (-4.55, 18.9, -3.0), (4.55, 19.6, 2.95), liso(COURO))
    c("peito", "body", (-1.0, 15.6, -3.3), (1.0, 17.8, -2.7), por(liso(COBRE), north=desenho([" aa ", "abba", "abba", " aa "], {"a": COBRE2, "b": "5a3520"})))
    c("peito", "body", (-4.7, 12.6, -2.95), (4.7, 14.9, 2.95), espartilho)
    c("peito", "body", (-4.8, 12.35, -3.1), (4.8, 13.1, 3.05), liso(PRETO2))
    # mangas justas até o punho, rachadas na frente, atrás e por fora
    for osso, s in (("rightArm", -1), ("leftArm", 1)):
        def caixa(x0, x1, y0, y1, d, base):
            a, b = sorted((s * x0, s * x1))
            c("peito", osso, (a, y0, -d), (b, y1, d), rachado((a, y0, -d), (b, y1, d), base, list(MANGA), ("north", "south", "east", "west"), s * 6))
        caixa(3.7, 8.35, 19.6, 24.35, 2.35, tecido(s + 2))
        caixa(3.72, 8.3, 14.6, 19.9, 2.28, tecido(s + 4))
        caixa(3.68, 8.45, 12.6, 15.0, 2.45, tecido(s + 3))
        a, b = sorted((s * 3.66, s * 8.55))
        c("peito", osso, (a, 12.3, -2.55), (b, 12.95, 2.55), liso(PRETO2))
        a, b = sorted((s * 8.3, s * 8.6))
        c("peito", osso, (a, 23.6, -2.0), (b, 24.6, 2.0), liso(OURO))
    # ---- capa: gola nos ombros e degraus que se abrem (em cima balança; embaixo é a cauda)
    p("peito", "body", (-5.0, 21.6, 1.6), (-2.6, 24.55, 3.3), capa(3))
    for i, (m, y0, y1, z0, z1) in enumerate(((5.2, 19.6, 23.8, 3.0, 4.35), (6.8, 16.4, 20.0, 3.05, 4.3), (7.9, 13.2, 16.8, 3.1, 4.45), (8.7, 10.0, 13.6, 3.2, 4.7))):
        c("peito", "capa", (-m, y0, z0), (m, y1, z1), capa(i * 2))
    p("peito", "capa", (-6.7, 11.0, 2.7), (-4.9, 19.0, 3.6), capa(5))
    p("peito", "capa", (-9.4, 10.2, 2.9), (-7.7, 15.0, 3.9), capa(1))
    for i, (m, y0, y1, z0, z1) in enumerate(((9.0, 7.8, 11.0, 3.3, 5.0), (9.3, 5.7, 8.3, 3.7, 5.7), (9.6, 3.8, 6.1, 4.2, 6.5), (9.9, 2.0, 4.2, 4.8, 7.4), (10.0, .25, 2.4, 5.4, 8.8))):
        c("peito", "cauda", (-m, y0, z0), (m, y1, z1), capa(i * 2 + 1))
    # ---- calça: forro e vestido sereia em anéis (justo até o joelho, abre no chão)
    p("calca", "rightLeg", (-4.2, .4, -2.3), (.16, 12.3, 2.3), tecido(1))
    c("calca", "body", (-4.75, 11.2, -2.85), (4.75, 12.9, 2.85), rachado((-4.75, 11.2, 0), (4.75, 12.9, 0), tecido(2)))
    aneis = [(12.7, 10.0, 5.3, 3.15), (10.2, 7.4, 4.95, 2.95), (7.6, 4.9, 4.7, 2.85), (5.1, 2.9, 4.95, 3.1), (3.1, 1.5, 5.45, 3.55), (1.7, .2, 6.1, 4.05)]
    for i, (y1, y0, m, fr) in enumerate(aneis):
        th = .6 if i < 3 else round(m - aneis[i - 1][2] + .5, 2)
        g = .04 * (i % 2)
        for osso, s in (("saia_r", -1), ("saia_l", 1)):
            a, b = sorted((s * .02, s * m))
            de, ate = (a, y0 + g, -fr - g), (b, y1 + g, -fr + max(.6, th * .8))
            c("calca", osso, de, ate, rachado(de, ate, tecido(i + s)))                                        # frente
            a, b = sorted((s * m, s * (m - th)))
            de, ate = (a - g, y0 + .05, -fr + .5), (b + g, y1 - .05, fr - .4)
            c("calca", osso, de, ate, rachado(de, ate, tecido(i * 2 + s), [LADO], ("east", "west")))          # lado
            a, b = sorted((s * .02, s * (m - .1)))
            c("calca", osso, (a, y0 + .03, fr - max(.6, th * .8)), (b, y1 - .03, fr + g), tecido(i + 3))     # costas
    # ---- botas pretas com o mesmo ouro
    bota = por(tecido(4), up=liso(PRETO))
    p("bota", "rightLeg", (-4.3, 1.2, -2.5), (-.3, 6.4, 2.5), bota)
    p("bota", "rightLeg", (-4.45, 5.9, -2.65), (-.2, 6.7, 2.62), ouro(4))
    p("bota", "rightLeg", (-4.4, 0, -3.0), (-.25, 1.4, 2.65), liso(PRETO2))
    p("bota", "rightLeg", (-4.0, .02, -4.3), (-.65, 1.1, -2.9), liso(PRETO))
    p("bota", "rightLeg", (-3.6, .9, -4.45), (-1.1, 1.25, -3.4), ouro(5))
    p("bota", "rightLeg", (-2.75, 2.0, -2.8), (-2.15, 5.6, -2.45), brilha(BRASA2, BRASA))
    descola(A)
