"""Astrônoma: venda azul, esfera armilar de latão em volta da cabeça dentro de um grande aro, manto de mapa estelar com
debrum de ouro caindo em sino dos ombros, e vestido azul-noite de pregas até o chão."""
import math
from kit import *
from viuva_lua_f import mundo, trilho, descola
from astronomo import aro, NV, NV2, NVC, NVL, LT, LTE, LTC

OURO = "c2a14c"


def _constelacoes():
    """linhas quebradas curtas espalhadas numa grade, sempre iguais"""
    linhas = []
    for i in range(-4, 4):
        for j in range(0, 7):
            x, y = i * 3.4 + 1.2 + acaso("cx", i, j) * 1.8 + (j % 2) * 1.6, j * 3.8 + acaso("cy", i, j) * 1.6
            pts = [(x, y)]
            for k in range(2 + (acaso("cn", i, j) > .5)):
                x += (acaso("dx", i, j, k) - .5) * 3.6; y += .5 + acaso("dy", i, j, k) * 1.1
                pts.append((x, y))
            if acaso("tem", i, j) > .18: linhas.append(pts)
    return linhas


LINHAS = _constelacoes()


def mapa(x, y, sem=0):
    x += sem
    for n, pts in enumerate(LINHAS):
        for k, (px, py) in enumerate(pts):
            if abs(x - px) < .36 and abs(y - py) < .36 and k in (0, len(pts) - 1):
                return (hexc("f4f7ff" if (n + k) % 3 else "ffe9a0"), True)
    for n, pts in enumerate(LINHAS):
        if trilho(x, y, pts, .27): return hexc(OURO) if n % 4 else hexc("aeb4c8")
    if acaso("pt", int(x * 2 + 99), int(y * 2)) > .975: return hexc("cfc79c")


def fundo(x, y):
    k = int(x * PPU + 99) % 9
    return hexc(NVC) if k == 1 else hexc(NV2) if k == 6 else hexc(NV)


def manto(x0, x1, y0, y1, contorno, sem=0, faces=("north", "south")):
    """pano do manto pintado pela posição no mundo. `contorno(x, y)` = distância até a borda (< 0: fora)"""
    def t(f, u, v, W, H):
        if f in ("up", "down"): return None
        if f not in faces: return None
        x = x1 - (u + .5) / PPU if f == "north" else x0 + (u + .5) / PPU
        y = y1 - (v + .5) / H * (y1 - y0)
        d = contorno(x, y)
        if d < 0: return None
        if d < .55: return hexc(OURO)
        if d < 1.0: return hexc(NV2)
        return mapa(x, y, sem) or fundo(x, y)
    return t


def mapa_caixa(x0, x1, y0, y1, debrum=True, sem=0):
    """caixa cheia do mapa: frente e costas pela posição; os lados usam o z como x"""
    def t(f, u, v, W, H):
        if f == "up": return mapa(x0 + u / PPU, v / PPU + 30, sem) or hexc(NVC)
        if f == "down": return hexc(NV2)
        if debrum and v >= H - 1: return hexc(OURO)
        y = y1 - (v + .5) / H * (y1 - y0)
        x = x1 - (u + .5) / PPU if f == "north" else x0 + (u + .5) / PPU if f == "south" else (u + .5) / PPU + (7 if f == "east" else -9)
        return mapa(x, y, sem) or fundo(x, y)
    return t


def pregas(sem, barra=False):
    """vestido azul liso: pregas fundas em pé"""
    def t(f, u, v, W, H):
        if f == "up": return hexc(NVL)
        if f == "down": return hexc(NV2)
        k = (u + sem) % 6
        col = hexc(NVC) if k == 1 else hexc("0d132b") if k == 4 else hexc(NV2) if k in (3, 5) else hexc(NV)
        return tom(col, .12) if v == 0 else col
    return t


def monta(A):
    c, p = A.caixa, A.par

    # ---- elmo: venda, o grande aro, dois aros cruzados e o meridiano
    venda = lambda f, u, v, W, H: hexc("1d2750") if v == H // 2 else hexc("2b3868") if v == 0 else hexc("141c3d")
    c("elmo", "head", (-4.95, 27.0, -5.1), (4.95, 29.6, -4.75), venda)
    p("elmo", "head", (-5.1, 27.05, -4.8), (-4.75, 29.55, 4.8), venda)
    c("elmo", "head", (-4.95, 27.0, 4.75), (4.95, 29.6, 5.1), venda)
    c("elmo", "head", (-11.0, 18.5, 5.9), (11.0, 40.5, 6.35), aro(10.8, 1.15))
    for gy, gz in ((55, 42), (-55, -42)):
        c("elmo", "head", (-8.5, 22.0, -.2), (8.5, 39.0, .2), aro(8.4, 1.15), [0, gy, gz], [0, 30.5, 0])
    # meridiano em pé: só por cima e por trás, para não riscar o rosto
    def meridiano(f, u, v, W, H):
        if f not in ("east", "west"): return None
        z = (u + .5) / PPU - W / PPU / 2
        if f == "west": z = -z
        y = H / PPU / 2 - (v + .5) / PPU
        r = math.hypot(z, y)
        if not 8.5 <= r <= 9.6 or (y < 4.2 and z < 4): return None
        return hexc(LTC) if y > 0 and r > 9.0 else hexc(LT)
    c("elmo", "head", (-.25, 19.3, -9.7), (.25, 38.7, 9.7), meridiano)
    c("elmo", "head", (-.4, 38.4, -.5), (.4, 40.2, .5), liso(LT))
    c("elmo", "head", (-.5, 24.6, 4.6), (.5, 25.6, 6.0), liso(LTE))                  # hastes na nuca
    c("elmo", "head", (-.55, 18.7, 5.6), (.55, 25.0, 6.0), liso(LTE))

    # ---- peito: corpete, faixas, broche, murça, mangas e o manto em sino
    c("peito", "body", (-4.4, 12.8, -2.55), (4.4, 24.2, 2.55), pregas(2))
    c("peito", "body", (-4.6, 16.2, -2.9), (4.6, 17.4, 2.9), liso(NV2))
    c("peito", "body", (-4.55, 14.6, -2.8), (4.55, 15.6, 2.8), liso(NVC))
    p("peito", "body", (-4.9, 20.9, -3.8), (-1.6, 24.5, -2.4), mapa_caixa(-4.9, -1.6, 20.9, 24.5, True, 2))
    c("peito", "body", (-4.9, 22.2, 2.2), (4.9, 24.8, 4.0), mapa_caixa(-4.9, 4.9, 22.2, 24.8, False, 5))
    broche = desenho([" aa ", "abba", "abba", " aa "], {"a": LTC, "b": LTE})
    p("peito", "body", (-2.6, 21.9, -4.3), (-.8, 23.7, -3.75), por(liso(LT), north=broche))
    c("peito", "body", (-.85, 22.4, -4.1), (.85, 23.2, -3.7), liso(LT))
    p("peito", "rightArm", (-9.5, 20.6, -3.4), (-4.3, 24.8, 3.4), mapa_caixa(-9.5, -4.3, 20.6, 24.8, False, 9))
    p("peito", "rightArm", (-8.4, 24.6, -2.7), (-4.9, 25.6, 2.7), mapa_caixa(-8.4, -4.9, 24.6, 25.6, False, 4))
    p("peito", "rightArm", (-8.36, 13.4, -2.34), (-3.7, 24.3, 2.34), pregas(5))
    p("peito", "rightArm", (-9.3, 15.8, -2.9), (-8.0, 21.0, 2.9), mapa_caixa(-9.3, -8.0, 15.8, 21.0, True, 11))
    p("peito", "rightArm", (-8.6, 13.2, -2.6), (-3.72, 14.2, 2.6), liso(LT))
    # as abas da frente: caem dos ombros pelos lados do vestido, abrindo em sino
    def aba_f(x, y):
        a = abs(x)
        dentro = 2.1 + max(0, 21 - y) * .17
        fora = 5.2 + (21.5 - y) * .42
        base = 6.0 + max(0, a - 5.2) * .9
        return min(a - dentro, fora - a, y - base, 21.6 - y if a < 4.6 else 9)
    p("peito", "body", (-10.0, 11.4, -3.55), (-1.9, 21.6, -3.15), manto(-10.0, -1.9, 11.4, 21.6, aba_f, 0))
    # abaixo da cintura o pano segue na capa, por fora dos braços
    def asa(x, y):
        a = abs(x)
        fora = min(12.2, 8.6 + (20 - y) * .33)
        base = 5.4 + max(0, 10.6 - a) * .9 + max(0, a - 11.2) * 1.2
        return min(a - 7.4, fora - a, y - base)
    p("peito", "capa", (-12.2, 5.4, 1.3), (-8.6, 18.0, 1.7), manto(-12.2, -8.6, 5.4, 18.0, asa, 3))
    p("peito", "capa", (-12.3, 6.2, 1.5), (-11.9, 16.0, 4.6), mapa_caixa(-12.3, -11.9, 6.2, 16.0, True, 6), [0, 0, -4], [-11.9, 16, 0])
    # costas: o mapa inteiro num pano em sino
    def costas(x, y):
        a = abs(x)
        fora = min(12.0, 5.6 + (23.6 - y) * .36)
        base = 5.0 + (a / 12) ** 2 * 1.6
        return min(fora - a, y - base)
    c("peito", "capa", (-12.0, 5.0, 4.3), (12.0, 23.8, 4.75), manto(-12.0, 12.0, 5.0, 23.8, costas, 1), [5, 0, 0], [0, 23.8, 4.3])
    p("peito", "capa", (-6.0, 22.0, 2.6), (-4.0, 23.9, 4.5), mapa_caixa(-6.0, -4.0, 22.0, 23.9, False, 8))

    # ---- calça: meia e vestido de pregas que abre em degraus
    p("calca", "rightLeg", (-4.2, .4, -2.3), (.16, 12.3, 2.3), pregas(1))
    c("calca", "body", (-4.65, 11.5, -2.75), (4.65, 12.9, 2.75), pregas(3))
    for i, (y1, y0, m, fr) in enumerate(((13.0, 9.6, 4.8, 2.95), (9.6, 6.6, 5.1, 3.15), (6.6, 4.2, 5.7, 3.5), (4.2, 2.2, 6.6, 4.0), (2.2, .2, 7.6, 4.6))):
        for osso, x0, x1 in (("saia_r", -m, .08), ("saia_l", -.08, m)):
            c("calca", osso, (x0, y0, -fr), (x1, y1, fr), pregas(i + (0 if osso == "saia_r" else 3)))
    # pregas salientes na frente
    for x, y1, z, g in ((-3.4, 8.6, 3.5, 5), (-1.2, 6.2, 3.8, 2)):
        p("calca", "saia_r", (x - .5, .25, -z - .55), (x + .5, y1, -z), pregas(1), [-5, 0, -g], [x, y1, -z])

    # ---- botas
    p("bota", "rightLeg", (-4.3, 1.2, -2.55), (-.35, 5.6, 2.55), pregas(4))
    p("bota", "rightLeg", (-4.45, 5.2, -2.7), (-.25, 6.0, 2.7), liso(LT))
    p("bota", "rightLeg", (-4.45, 0, -3.3), (-.3, 1.4, 2.65), couro("151b35"))
    descola(A)
