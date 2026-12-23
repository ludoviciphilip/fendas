"""Samurai da Lua: lamelas azul-noite amarradas com cordão prateado, grande crescente no elmo, máscara,
ombreiras em lâminas e hakama quase até o chão."""
from kit import *

NOITE, NOITE2, NOITE3 = "1a2138", "131828", "232c48"
PRATA, PRATA2, LUA = "666d79", "434954", "a6adb7"
PANO, PANO2 = "161a24", "212735"
cordao, forro = liso(PRATA2), pano(PANO, 4, 1)
ferro_n = placa(NOITE, semente=2)


def lamela(cor=NOITE, fio=True, lados=True, crava=True):
    """placa laqueada: fio prateado embaixo (e nas pontas) e pontos de amarração em fileiras"""
    c = hexc(cor)
    def t(f, u, v, W, H):
        if f == "down": return tom(c, -.45)
        borda = W > 2 and u in (0, W - 1)
        if f == "up": return tom(hexc(PRATA2), .05) if fio and (borda or v in (0, H - 1)) else tom(c, .14)
        if fio and H > 2 and v == H - 1: return tom(hexc(PRATA), .05)
        if fio and lados and borda and f in ("north", "south"): return tom(hexc(PRATA), -.14)
        col = tom(c, .14) if v == 0 else tom(c, -.08) if v > H * .65 else c
        if crava and u % 3 == 1 and 0 < v < H - 1: col = tom(col, -.38) if v % 2 else tom(col, .16)
        return col
    return t


def prega(cor, larg=4, sem=0):
    """hakama: pregas verticais fundas"""
    c = hexc(cor)
    def t(f, u, v, W, H):
        if f == "down": return tom(c, -.4)
        if f == "up": return tom(c, .1)
        k = (u + sem) % larg
        col = tom(c, .09) if k == 1 else tom(c, -.34) if k == larg - 1 else c
        if v == H - 1: col = tom(col, -.3)
        return col
    return t


def luar(f, u, v, W, H):
    """crescente desenhado pixel a pixel: um círculo menos outro, mais alto; o resto da placa é furo"""
    if f in ("east", "west"):                                   # o fio visto de lado, só na altura das pontas
        y = (H - v - .5) / PPU
        return tom(hexc(LUA), -.22) if 6 <= y <= (11.5 if f == "east" else 9.5) else None
    if f not in ("north", "south"): return None

    def dentro(i, j):
        if not (0 <= i < W and 0 <= j < H): return False
        x = (i + .5) / PPU - W / PPU / 2
        if f == "south": x = -x
        y = (H - j - .5) / PPU                                  # 0 = barriga da lua
        topo = 12 if x < 0 else 9.8                              # x aqui é o do arquivo invertido: a ponta em +X do arquivo sobe mais
        return x * x + (y - 7.6) ** 2 <= 7.6 ** 2 and x * x + (y - 9.9) ** 2 > 6.6 ** 2 and y <= topo
    if not dentro(u, v): return None
    base = hexc(LUA)
    if not dentro(u, v - 1): return tom(base, .25)
    if not (dentro(u, v + 1) and dentro(u - 1, v) and dentro(u + 1, v)): return tom(base, -.3)
    return tom(base, .07) if (u + v) % 7 == 0 else base


def prata(h=LUA):
    return placa(h, semente=9)


def monta(A):
    c, p = A.caixa, A.par
    # ---- kabuto: copa em degraus, aba e nuca
    c("elmo", "head", (-4.5, 23.7, -4.45), (4.5, 29.2, 4.6), liso("0e1019"))
    c("elmo", "head", (-4.9, 28.9, -4.9), (4.9, 31.7, 4.9), lamela(NOITE, lados=False))
    c("elmo", "head", (-4.0, 31.7, -4.0), (4.0, 33.0, 4.0), lamela(NOITE3, fio=False))
    c("elmo", "head", (-2.6, 33.0, -2.6), (2.6, 33.8, 2.6), lamela(NOITE, lados=False))
    c("elmo", "head", (-5.3, 28.5, -6.0), (5.3, 29.4, -4.6), lamela(NOITE2, lados=False, crava=False))  # pala
    # nuca: três lâminas, cada uma mais larga que a de cima
    for i, (y0, y1, x, z) in enumerate(((27.0, 29.1, 5.35, 5.4), (25.5, 27.3, 5.9, 5.9), (23.9, 25.8, 6.45, 6.4))):
        c("elmo", "head", (-x, y0, -1.7 + i * .25), (x, y1, z), lamela((NOITE3, NOITE, NOITE3)[i]))
    p("elmo", "head", (-6.6, 27.6, -5.0), (-4.6, 30.2, -4.0), lamela(NOITE3), [0, 0, -18], [-4.6, 28, -4.5])  # fukigaeshi
    # ---- máscara: olhos na sombra, nariz, bigode prateado e boca
    face = desenho(["kkkkkkkkkkkkkkkk", "kkkkkkkkkkkkkkkk", "kpppkkkkkkkkpppk", "mmmmmmmmmmmmmmmm", "mmmmmmmmmmmmmmmm",
                    "mppppmmmmmmppppm", "mmmmkkkkkkkkmmmm", "mmmmkppkkppkmmmm", "ddmmmmmmmmmmmmdd", "dddmmmmmmmmmmddd"],
                   {"k": "08090f", "p": PRATA, "m": "3a4157", "d": "262c3f"})
    c("elmo", "head", (-4.0, 24.3, -5.0), (4.0, 28.6, -4.4), por(placa("2c3248"), north=face))
    c("elmo", "head", (-.8, 25.9, -5.7), (.8, 28.2, -4.9), placa("4a5269"))       # nariz
    p("elmo", "head", (-3.4, 27.5, -5.45), (-1.1, 28.15, -4.9), prata(PRATA2), [0, 0, -10], [-2.2, 27.8, -5])
    c("elmo", "head", (-2.4, 23.5, -5.35), (2.4, 24.8, -4.3), lamela(NOITE3, crava=False))
    # ---- o crescente: ponta direita baixa, ponta esquerda alta
    c("elmo", "head", (-7.6, 29.9, -6.55), (7.6, 41.9, -5.95), luar)
    c("elmo", "head", (-1.0, 29.7, -6.75), (1.0, 31.2, -6.0), prata(PRATA))       # engaste
    # ---- couraça: lâminas sobrepostas de baixo para cima
    c("peito", "body", (-4.45, 13.0, -2.65), (4.45, 24.35, 2.65), por(lamela(NOITE2, fio=False), up=forro))
    c("peito", "body", (-4.2, 14.2, 2.5), (4.2, 18.1, 3.4), lamela(NOITE))
    c("peito", "body", (-4.3, 18.0, 2.5), (4.3, 22.1, 3.6), lamela(NOITE3))
    for i, y in enumerate((14.2, 16.15, 18.1, 20.05)):
        c("peito", "body", (-4.0 - i * .12, y, -3.9 + (i % 2) * .15), (4.0 + i * .12, y + 2.15, -2.5), lamela((NOITE, NOITE3)[i % 2]))
    c("peito", "body", (-4.2, 22.1, -3.6), (4.2, 23.3, -2.55), prata(PRATA))
    c("peito", "body", (-4.35, 22.15, 2.55), (4.35, 23.7, 3.8), prata(PRATA))      # a mesma faixa nas costas
    c("peito", "body", (-2.9, 21.7, -4.35), (2.9, 23.6, -3.4), lamela(NOITE3))
    c("peito", "body", (-2.2, 23.2, -4.65), (2.2, 24.4, -3.7), lamela(NOITE, crava=False))
    c("peito", "body", (-4.85, 12.4, -4.1), (4.85, 14.0, 3.6), placa(PRATA, semente=4))   # obi
    c("peito", "body", (-1.2, 12.0, -4.6), (1.2, 14.4, -4.0), prata(LUA))
    # ---- sode: quatro lâminas que descem abrindo
    for i in range(4):
        y = 22.9 - i * 1.95
        p("peito", "rightArm", (-9.7 - i * .45, y, -3.25 - (i % 2) * .2), (-5.4 - i * .5, y + 2.2, 3.25 + (i % 2) * .2),
          lamela((NOITE, NOITE3)[i % 2]), [0, 0, -9], [-7.5 - i * .45, y + 2.2, 0])
    p("peito", "rightArm", (-9.3, 24.7, -2.9), (-4.9, 25.8, 2.9), lamela(NOITE3))
    p("peito", "rightArm", (-8.4, 14.6, -2.35), (-3.7, 24.4, 2.35), forro)
    p("peito", "rightArm", (-9.0, 12.9, -2.75), (-3.75, 17.0, 2.75), lamela(NOITE))
    p("peito", "rightArm", (-9.3, 12.5, -3.05), (-3.7, 13.4, 3.05), placa(PRATA2))
    p("peito", "rightArm", (-8.7, 11.5, -2.45), (-3.8, 12.7, 2.45), liso(PANO2))
    # ---- quadril: kusazuri na frente, atrás e dos lados
    c("calca", "body", (-4.4, 11.4, -2.5), (4.4, 12.9, 2.5), forro)
    c("calca", "rightLeg", (-4.3, .4, -2.3), (.22, 12.35, 2.3), forro)   # passa do meio: a perna vai até x .1
    c("calca", "leftLeg", (-.22, .45, -2.22), (4.3, 12.3, 2.22), forro)
    for i, y in enumerate((10.6, 9.1, 7.6)):
        z = -4.0 - i * .25
        p("calca", "saia_r", (-3.3 - i * .15, y, z), (-.02 - i * .01, y + 1.85, z + .55), lamela((NOITE, NOITE3)[i % 2], lados=i == 2))
        p("calca", "saia_r", (-6.0 - i * .35, y + .2, -2.7 - i * .15), (-4.6 - i * .35, y + 2.05, 2.7 + i * .15), lamela((NOITE3, NOITE)[i % 2]))
    # ---- hakama: cada perna alarga para baixo
    for i, (y0, y1, x, z) in enumerate(((7.9, 12.3, 4.75, 3.0), (4.4, 8.1, 5.25, 3.35), (1.3, 4.6, 5.8, 3.75))):
        p("calca", "saia_r", (-x, y0, -z), (-.03 - i * .02, y1, z), prega(PANO, 5, i))
    p("calca", "saia_r", (-3.7, 1.5, -4.1), (-2.5, 8.0, -3.2), prega(PANO2, 3))
    p("calca", "saia_r", (-4.2, 7.6, 3.2), (-.06, 11.8, 4.0), lamela(NOITE))
    p("calca", "saia_r", (-4.4, 8.9, 3.55), (-.08, 10.9, 4.35), lamela(NOITE3, lados=False))
    # ---- caneleira e calçado
    p("bota", "rightLeg", (-4.45, 0, -2.55), (-.45, 6.2, 2.55), lamela(NOITE2, crava=True))
    p("bota", "rightLeg", (-4.7, 5.6, -2.8), (-.3, 6.6, 2.8), placa(PRATA2))
    p("bota", "rightLeg", (-4.7, 0, -4.4), (-.35, 1.5, 2.75), placa("161a26"))
    p("bota", "rightLeg", (-4.3, 1.5, -3.5), (-.7, 2.6, -2.4), lamela(NOITE))
