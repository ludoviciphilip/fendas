"""Sol Morto, corte feminino: vestido preto justo rachado de ouro aceso, corpete de couro com barbatanas de cobre, meia
máscara dourada, disco de eclipse com raios encostado na nuca e capa vermelho-escura que se abre em cauda."""
import math
from kit import *

PRETO, PRETO2, LUZP = "1d1a1c", "121012", "2c2729"
CARMIM, CARMIM2, CARMIM3, CARMIMC = "4a0f17", "350a10", "230609", "651a24"
OURO, OURO2, BRASA, BRASA2, CLARO = "96703a", "c49a52", "f2b430", "b87716", "ffe27a"
COURO, COBRE, COBRE2 = "301d13", "92592f", "bf8350"

# ---- rachaduras da saia, traçadas no mundo: (x, y); x negativo = direita da personagem
FRENTE = [
    [(-3.7, 12.9), (-2.8, 9.2), (-1.0, 8.2), (-.3, 4.6), (1.5, 3.6), (2.0, 1.0)],     # a principal: do quadril em diagonal
    [(-2.8, 9.2), (-3.5, 7.0)],                                                       # ramos curtos
    [(-1.0, 8.2), (.6, 7.6), (1.1, 6.6)],
    [(-.3, 4.6), (-1.6, 2.8)],
    [(3.6, 10.6), (3.0, 7.6)]]                                                        # a pequena, do outro lado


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


def rachado(de, ate, base, linhas=FRENTE, faces=("north",), meio=None, fina=False):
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
            if fina:                                                  # 1 px: o texel mais próximo do traço, linha a linha
                d = 99.
                for l in linhas:
                    for (ax, ay), (bx, by) in zip(l, l[1:]):
                        if min(ay, by) - .01 <= y < max(ay, by) - .01 and ay != by:
                            cx = ax + (bx - ax) * (y - ay) / (by - ay)
                            if -.25 <= x - cx < .25: return (hexc(CLARO if v % 9 == 4 else BRASA), True)
                            d = min(d, abs(x - cx))
                return hexc("070506") if d < .7 else base(f, u, v, W, H)
            if d < .27: return (hexc(CLARO if (u * 3 + v) % 11 == 0 else BRASA2 if (u + v) % 4 == 0 else BRASA), True)
            if d < .66: return hexc("070506")
        return base(f, u, v, W, H)
    return t


def veludo(q, escuro=0.):
    """capa: dobras verticais largas, com a sombra ocupando um bom pedaço de cada uma"""
    c, e, p, l = map(hexc, (CARMIM, CARMIM2, CARMIM3, CARMIMC))
    k = int(q * PPU + 205) % 14
    col = l if k in (0, 1) else c if k in (2, 3, 4, 13) else e if k in (5, 6, 11, 12) else p
    return tom(col, -escuro)


def capa_pano(y1, y0, m1, m0, gola=False):
    """pano inclinado da capa, de (y1, meia-largura m1) até (y0, m0); o contorno é recortado na pintura"""
    def t(f, u, v, W, H):
        if f not in ("north", "south"): return None
        x = (u + .5) / PPU - W / PPU / 2
        if f == "north": x = -x
        k = (v + .5) / H
        h = m1 + (m0 - m1) * k
        if abs(x) > h: return None
        y = y1 + (y0 - y1) * k
        if y < .8: return hexc(CARMIMC)
        return veludo(x * 6.5 / h, .3 if f == "north" else 0)
    return t


def capa_lado(comp, alto):
    """lado da cauda: triângulo que cai em diagonal até o chão"""
    def t(f, u, v, W, H):
        if f not in ("east", "west"): return None
        d = (W - u - .5 if f == "east" else u + .5) / PPU
        y = alto - (v + .5) / PPU
        topo = alto * (1 - .9 * (d / comp) ** .9)
        if y > topo: return None
        if y > topo - .5 or y < .8: return hexc(CARMIMC)
        return veludo(d + y * .2)
    return t


def raio(f, u, v, W, H):
    """raio do segundo anel: afina para a ponta de cima"""
    if f in ("north", "south") and abs(u - (W - 1) / 2) > .4 + v * (W / 2) / max(2, H * .8): return None
    if f == "down" or (f in ("east", "west") and v < H * .3): return None
    return (hexc("ffd23e" if v > H * .5 else BRASA), True)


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
    CY, R = 29.0, 7.85
    def fundo(f, u, v, W, H):
        if f not in ("north", "south"): return None
        r2 = math.hypot((u + .5) / PPU - W / PPU / 2, H / PPU / 2 - (v + .5) / PPU)
        if r2 > 8.35: return None
        return (hexc(BRASA), True) if r2 > 7.3 else hexc("070506")
    c("elmo", "head", (-8.5, CY - 8.5, 5.75), (8.5, CY + 8.5, 5.95), fundo)
    for k in range(8):                                             # aro octogonal: dá 1.2 de espessura ao disco
        a = k * 45
        c("elmo", "head", (-3.3, CY + R - .35, 4.85 + .02 * (k % 2)), (3.3, CY + R + .25, 5.9 + .02 * (k % 2)), brilha(BRASA2, BRASA), [0, 0, a], [0, CY, 5.3])
    for k in range(10):                                            # segundo anel de raios, girado 9 graus e mais grosso
        longo = 3.6 if k % 2 == 0 else 2.6
        c("elmo", "head", (-.55, CY + R + .1, 4.95), (.55, CY + R + .1 + longo, 6.15), raio, [0, 0, k * 36 + 9], [0, CY, 5.3])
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
    # mangas justas até o punho, com um fio de ouro apagado
    def manga(sem, meio):
        fio = [[(-1.0, 22.6), (.4, 20.4), (-.4, 18.0), (.6, 15.4)]]
        def t(f, u, v, W, H):
            if f == "down" or v >= H - 1: return hexc(PRETO2)
            if f in ("north", "south"):
                x = meio + 2.325 - (u + .5) / PPU if f == "north" else meio - 2.325 + (u + .5) / PPU
                if _dist((x - meio) * (1 if meio < 0 else -1), 24.35 - (v + .5) / PPU, fio) < .26: return hexc(OURO)
            return tecido(sem)(f, u, v, W, H)
        return t
    c("peito", "rightArm", (-8.35, 12.8, -2.33), (-3.7, 24.35, 2.33), manga(1, -6.02))
    c("peito", "leftArm", (3.7, 12.8, -2.33), (8.35, 24.35, 2.33), manga(3, 6.02))
    # ---- capa: gola nos ombros, um pano liso nas costas (balança) e a cauda que se abre até o chão
    p("peito", "body", (-5.0, 21.6, 1.6), (-2.6, 24.55, 3.3), liso(CARMIM))
    def inclinado(osso, y1, y0, z1, z0, m1, m0):
        comp = math.hypot(y1 - y0, z0 - z1)
        c("peito", osso, (-m0, y1 - comp, z1), (m0, y1, z1 + .4), capa_pano(y1, y0, m1, m0),
          [math.degrees(math.atan2(z0 - z1, y1 - y0)), 0, 0], [0, y1, z1])
    inclinado("capa", 23.9, 9.6, 3.0, 4.9, 5.4, 8.9)
    inclinado("cauda", 11.4, .3, 4.3, 8.4, 8.5, 10.0)
    lt, g = math.hypot(1.4, 5.4), math.degrees(math.atan2(1.4, 5.4))
    c("peito", "cauda", (-8.3, .25, 3.2), (-8.0, 11.2, 3.2 + lt), capa_lado(lt, 11.0), [0, g, 0], [-8.15, .25, 3.2])
    c("peito", "cauda", (8.0, .25, 3.2), (8.3, 11.2, 3.2 + lt), capa_lado(lt, 11.0), [0, -g, 0], [8.15, .25, 3.2])
    # ---- calça: forro e vestido sereia em anéis (justo até o joelho, abre no chão)
    p("calca", "rightLeg", (-4.2, .4, -2.3), (.16, 12.3, 2.3), tecido(1))
    c("calca", "body", (-4.75, 11.2, -2.85), (4.75, 12.9, 2.85), rachado((-4.75, 11.2, 0), (4.75, 12.9, 0), tecido(2), fina=True))
    aneis = [(12.7, 10.0, 5.2, 3.1), (10.2, 7.4, 4.8, 2.92), (7.6, 4.9, 4.5, 2.8), (5.1, 3.2, 4.45, 2.78), (3.4, 1.7, 5.6, 3.4), (1.9, .2, 7.6, 4.3)]
    for i, (y1, y0, m, fr) in enumerate(aneis):
        th = .6 if i < 4 else round(m - aneis[i - 1][2] + .5, 2)
        g = .04 * (i % 2)
        for osso, s in (("saia_r", -1), ("saia_l", 1)):
            a, b = sorted((s * .02, s * m))
            de, ate = (a, y0 + g, -fr - g), (b, y1 + g, -fr + max(.6, th * .8))
            c("calca", osso, de, ate, rachado(de, ate, tecido(i + s), fina=True))                             # frente
            a, b = sorted((s * m, s * (m - th)))
            de, ate = (a - g, y0 + .05, -fr + .5), (b + g, y1 - .05, fr - .4)
            c("calca", osso, de, ate, tecido(i * 2 + s))                                                      # lado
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
