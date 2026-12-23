"""Sol Morto: ferro queimado rachado por ouro derretido, halo negro partido atrás da cabeça, raios nas
ombreiras e capa carmim."""
import math
from kit import *

F, FE, FC = "312e29", "221f1b", "46423b"
OURO, OURO2, BRASA, BRASA2 = "96703a", "c49a52", "f2b430", "b87716"
CARMIM, CARMIM2 = "3d1514", "2a0e0e"
aco, aco2, aco3 = placa(F, "3a2a1c", .08), placa(FE, "2e2015", .08, 3), placa(FC, "4a3522", .1, 5)
ouro, ouro2 = placa(OURO, "6a4a24", .14, 7), placa(OURO2, "8c6730", .1, 8)
forro = pano("1a1613", 4)


def rachado(base, semente, quantas=1):
    """veio de ouro de 1 px que serpenteia a face, com moldura escura dos dois lados"""
    memo = {}

    def veios(f, W, H):
        v_set = set()
        for n in range(quantas):
            u = int((.2 + .6 * acaso(semente, n, f, W, H)) * (W - 1))
            for v in range(H):
                r = acaso("v", semente, n, f, W, v // 2)
                passo = -1 if r < .4 else 1 if r > .6 else 0
                v_set.add((u, v))
                if passo and v % 3 == 1: u = min(W - 2, max(1, u + passo)); v_set.add((u, v))  # de vez em quando um degrau
                if H > 9 and W > 9 and v == H // 2 + n:                          # um ramo curto
                    s = 1 if acaso("s", semente, f) > .5 else -1
                    for k in range(1, 4):
                        if 0 <= u + s * k < W: v_set.add((u + s * k, max(0, v - k)))
        return v_set

    def t(f, u, v, W, H):
        if f in ("up", "down") or W < 4 or H < 4: return base(f, u, v, W, H)
        chave = (f, W, H)
        if chave not in memo: memo[chave] = veios(*chave)
        s = memo[chave]
        if (u, v) in s: return (hexc(BRASA if (u + v) % 5 else BRASA2), True)
        if (u - 1, v) in s or (u + 1, v) in s: return hexc("0d0a08")
        return base(f, u, v, W, H)
    return t


def brasa(f, u, v, W, H):
    return (hexc(BRASA if (u + v) % 4 else BRASA2), True)


def chama(f, u, v, W, H):
    """raio de sol: afina até a ponta em degraus"""
    if f in ("up", "down"): return None
    if f in ("north", "south") and W > 1:
        meio = (W - 1) / 2
        if abs(u - meio) > .4 + v * .22: return None
    elif v < 3: return None
    return tom(hexc(OURO2), .25 if v < 3 else 0 if v < H * .6 else -.3)


def moldura(miolo, borda=OURO2):
    """friso de ouro em volta da face inteira"""
    b = hexc(borda)
    def t(f, u, v, W, H):
        if f in ("north", "south") and (u in (0, W - 1) or v in (0, H - 1)): return tom(b, .1 if v == 0 else -.3 if v == H - 1 else -.08)
        return miolo(f, u, v, W, H)
    return t


def halo(f, u, v, W, H):
    if f not in ("north", "south"): return None
    x = (u + .5) / PPU - W / PPU / 2
    if f == "north": x = -x
    y = 41.6 - (v + .5) / PPU - 30.6                             # relativo ao centro do halo
    r, g = math.hypot(x, y), math.degrees(math.atan2(y, x)) % 360
    if 78 < g < 100 or (y > 0 and abs(x) < 1.1): return None      # partido no alto
    for ang, longo, meia in ((60, 2.6, .55), (122, 2.2, .5), (30, 1.7, .45), (152, 2.8, .55), (102, 1.4, .45), (200, 1.8, .45), (340, 1.8, .45)):
        d = math.radians(g - ang)
        if 9.4 <= r <= 9.4 + longo and abs(r * math.sin(d)) < meia and math.cos(d) > 0: return hexc("0b0908")
    if not 7.3 <= r <= 9.6: return None
    if r < 8.05:                                                  # fio de ouro que falha em alguns trechos
        return (hexc(BRASA if int(g // 9) % 3 else BRASA2), True) if not (228 > g > 212 or 318 < g < 330) else hexc("0b0908")
    return hexc("1d1713") if r > 9.1 else hexc("0b0908")


def manto(cor, sem=0):
    """pano de capa: pregas desencontradas, barra em dentes e rasgos"""
    c = hexc(cor)
    def t(f, u, v, W, H):
        if f == "down": return None
        if f == "up": return tom(c, .06)
        if v >= H - round(acaso("m", sem, u // 2) * H * .22): return None
        if H * .64 < v < H * .82 and u in (W // 5, W // 2 + 2, W - W // 4) and W > 8: return None
        k = (u + v // 9 + sem) % 7
        col = tom(c, -.28) if k == 0 else tom(c, .06) if k == 1 else c
        return tom(col, -.16) if v > H * .72 else col
    return t


def monta(A):
    c, p = A.caixa, A.par
    # ---- elmo redondo, fenda reta, nervura de bronze
    cinza, cinza2 = placa("55524c", "3c3833", .2, 12), placa("46423d", "312e2a", .2, 13)
    fenda = desenho([".................."] * 6 + ["oooooooooooooooooo", "okkkkkkkkkkkkkkkko", "kkkkkkkkkkkkkkkkkk", "okkkkkkkookkkkkkko",
                    "oooooooooooooooooo"] + ["........oo........"] * 4 + ["..................", ".................."],
                    {"k": "050403", "o": "6a5232"}, base=cinza)
    c("elmo", "head", (-4.6, 23.7, -4.6), (4.6, 31.4, 4.6), por(cinza, north=fenda))
    c("elmo", "head", (-4.15, 31.4, -4.15), (4.15, 32.5, 4.15), cinza)
    c("elmo", "head", (-3.1, 32.5, -3.1), (3.1, 33.2, 3.1), cinza2)
    p("elmo", "head", (-4.9, 24.0, -5.05), (-.7, 26.9, -4.5), cinza2)
    c("elmo", "head", (-.7, 29.0, -5.15), (.7, 31.8, -4.45), placa("6e5434"))
    c("elmo", "head", (-.65, 33.1, -4.5), (.65, 33.7, 4.4), placa("6e5434", "4a3722"))
    c("elmo", "head", (-4.9, 24.0, 3.0), (4.9, 25.4, 4.95), cinza2)
    # ---- halo negro partido, desenhado pixel a pixel numa placa: aro de ouro por dentro, espinhos por fora
    c("elmo", "head", (-10.5, 20.0, 5.35), (10.5, 41.6, 6.05), halo)
    p("elmo", "head", (-9.45, 27.0, 5.45), (-8.85, 34.0, 5.95), por(liso("0d0a09"), east=brasa, west=liso("0d0a09")))
    # ---- couraça rachada em camadas, gorjal e cintas de ouro
    PEITO = ["..................", ".......ky.........", "........y.........", ".......yk......ky.", "......ky......yk..",
             "ky....y......y....", ".ky..yk....ky.....", "..yyy.ky..yk......", "......k.yy........", ".......ky.........",
             "......ky.ky.......", ".....yk...ky......", "....y......yk.....", "...yk.......y....."]
    peito = desenho(PEITO, {"k": "0c0907", "y": BRASA}, "y", aco)
    c("peito", "body", (-4.45, 13.0, -2.65), (4.45, 24.35, 2.65), por(aco2, up=forro))
    c("peito", "body", (-4.35, 17.2, -3.4), (4.35, 23.4, -2.6), por(aco, north=peito))
    c("peito", "body", (-3.4, 14.4, -3.25), (3.4, 17.0, -2.55), rachado(aco3, 11))
    c("peito", "body", (-4.5, 16.7, -3.65), (4.5, 17.55, -2.55), ouro)
    c("peito", "body", (-3.0, 22.5, -4.2), (3.0, 24.4, -3.0), moldura(aco2))
    c("peito", "body", (-4.0, 14.4, 2.55), (4.0, 23.4, 3.2), rachado(aco, 5, 2))
    c("peito", "body", (-4.9, 12.6, -3.3), (4.9, 14.5, 3.3), moldura(aco2))
    # ---- ombreiras com disco solar e raios
    p("peito", "rightArm", (-10.0, 21.4, -3.4), (-3.9, 24.9, 3.4), rachado(aco, 21))
    p("peito", "rightArm", (-9.4, 24.9, -2.8), (-4.9, 26.2, 2.8), aco3)
    p("peito", "rightArm", (-10.4, 20.8, -3.8), (-4.0, 21.8, 3.8), ouro)
    p("peito", "rightArm", (-9.8, 24.6, -3.6), (-4.9, 25.3, 3.6), ouro2)
    p("peito", "rightArm", (-7.4, 21.7, -4.15), (-4.6, 24.5, -3.35), moldura(aco2))
    p("peito", "rightArm", (-6.6, 22.5, -4.45), (-5.4, 23.7, -4.1), brasa)
    for ang, longo, x, y, z in ((6, 4.8, -6.6, 25.3, -2.6), (32, 5.6, -8.2, 25.2, -.8), (60, 5.4, -9.4, 24.6, -1.9), (92, 3.8, -9.9, 22.9, .4), (20, 3.8, -7.2, 25.3, 1.4), (47, 4.4, -8.8, 24.8, 1.2)):
        p("peito", "rightArm", (x - .8, y, z), (x + .8, y + longo, z + .8), chama, [0, 0, ang], [x, y, z])
    p("peito", "body", (-5.9, 24.0, -3.5), (-4.85, 27.0, .4), moldura(ouro), [0, 0, -10], [-5.0, 24, 0])
    # braço
    p("peito", "rightArm", (-8.4, 16.4, -2.4), (-3.7, 24.4, 2.4), rachado(aco2, 31))
    p("peito", "rightArm", (-9.2, 13.0, -2.85), (-3.75, 17.6, 2.85), rachado(aco, 41, 2))
    p("peito", "rightArm", (-9.55, 17.0, -3.2), (-3.7, 18.0, 3.2), ouro2)
    p("peito", "rightArm", (-9.55, 13.2, -3.2), (-3.75, 14.2, 3.2), ouro)
    p("peito", "rightArm", (-8.8, 11.4, -2.55), (-3.8, 13.1, 2.55), placa("3b3832"))
    # ---- capa carmim
    c("peito", "capa", (-6.8, 2.4, 3.4), (6.8, 23.7, 3.9), manto(CARMIM, 2), [5, 0, 0], [0, 23.7, 3.4])
    p("peito", "capa", (-9.2, 2.0, 3.15), (-5.0, 19.8, 3.55), manto(CARMIM2, 5), [5, 0, -8], [-5, 19.8, 3.4])
    c("peito", "capa", (-5.6, 20.4, 3.95), (5.6, 23.9, 4.75), rasgado(pano(CARMIM, 4, 2), 4, 5, 2))
    p("peito", "capa", (-7.0, 22.4, 2.8), (-3.4, 24.6, 4.95), pano(CARMIM, 4))
    # ---- quadril: abas rachadas, pano do meio
    c("calca", "body", (-4.4, 11.5, -2.5), (4.4, 13.0, 2.5), forro)
    c("calca", "rightLeg", (-4.3, .4, -2.3), (.22, 12.35, 2.3), forro)
    c("calca", "leftLeg", (-.22, .45, -2.22), (4.3, 12.3, 2.22), forro)
    p("calca", "saia_r", (-5.0, 8.6, -3.5), (-2.0, 12.8, -2.75), moldura(rachado(aco, 51)), [0, 0, -5], [-3, 12.8, -3])
    p("calca", "saia_r", (-5.4, 8.0, -2.75), (-4.5, 12.6, 2.75), rachado(aco2, 61), [0, 0, -9], [-4.5, 12.6, 0])
    p("calca", "saia_r", (-4.6, 9.0, 2.65), (-1.6, 12.6, 3.2), moldura(aco2))
    p("calca", "saia_r", (-2.2, 5.6, -3.1), (-.02, 12.8, -2.65), rasgado(pano(CARMIM, 4, 1), 7, 9, 1))
    # ---- joelho, greva e bota
    p("bota", "rightLeg", (-4.45, 0, -2.55), (-.6, 5.6, 2.55), rachado(aco, 71))
    p("bota", "rightLeg", (-4.8, 5.3, -3.55), (-.45, 8.3, 2.75), moldura(aco3))
    p("bota", "rightLeg", (-4.65, 4.5, -3.15), (-.55, 5.45, 2.7), ouro2)
    p("bota", "rightLeg", (-4.5, 0, -4.3), (-.55, 1.5, 2.7), placa("3b3832"))
