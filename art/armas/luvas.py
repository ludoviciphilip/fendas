"""Luva de combate comum (concept docs/concept/luvas/P4_luva_comum.png): manopla com quatro dedos de três falanges e polegar,
meio fechados; placa e quatro cravos em losango na linha dos nós; pulso de couro e punho do antebraço em três degraus.
A mão do modelo aponta para baixo, com as costas para a frente (-Z), a palma para +Z e o polegar do lado do corpo.
`monta(A, material)` veste as duas mãos com o kit das armaduras (peça "peito", ossos dos braços)."""
from math import cos, radians, sin

from kit import acaso, hexc, tom

# couro (não muda com o material): claro, médio, escuro, vinco
CC, C, CE, CF = "8a5a38", "6b4229", "49291a", "2a170e"
# metal: contorno, médio, claro, fio de luz
MATERIAL = {
    "madeira": ("503619", "7a5a33", "9c7a4a", "c4a26c"),
    "pedra": ("3b3d3e", "656767", "858787", "adafae"),
    "cobre": ("6e3323", "a5533c", "cc735a", "eea98a"),
    "ferro": ("454a50", "737980", "979da3", "c9ced2"),
    "ouro": ("7a5a1e", "b58c2c", "e0bc50", "f9e79c"),
    "diamante": ("1f6670", "3a9ca6", "6bcccd", "c4f4f0"),
    "netherite": ("1b161a", "3b3239", "564a53", "887781"),
}
CENTRO = -6.1   # meio da mão em x (o braço vai de -8 a -4)


def _meio(a, b): return tuple((x + y) // 2 for x, y in zip(a, b))


def metal(m, semente=0, cravos=False):
    """chapa: fio claro em cima e à esquerda, contorno embaixo e à direita, uma ou outra mancha; `cravos` = dois rebites"""
    e, b, c, l = map(hexc, MATERIAL[m]); meio = _meio(e, b)
    def p(f, u, v, W, H):
        if f == "down": return e
        if f == "up": return (l if v == H - 1 else c) if 0 < u < W - 1 else b
        if cravos and W >= 8 and u in (1, W - 2):
            if v == H // 2: return e
            if v == H // 2 - 1: return l
        if v == H - 1 and H > 2: return meio if 0 < u < W - 1 else e
        if v == 0: return l if u < W - 1 else c
        if u == 0: return c
        if u == W - 1: return meio
        if acaso(semente, f, u // 2, v // 2) > .84: return meio
        return c if H > 3 and v == 1 else b
    return p


def degrau(m, semente=0):
    """punho: chapa larga e calma, um fio claro em cima, contorno embaixo, manchas de desgaste e rebites escuros"""
    e, b, c, l = map(hexc, MATERIAL[m]); meio = _meio(e, b)
    def p(f, u, v, W, H):
        if f == "down": return e
        if f == "up": return c if 0 < u < W - 1 and 0 < v < H - 1 else l
        if v == H - 1: return e
        if v == 0: return c
        if u in (0, W - 1): return meio
        if v == 1 and W >= 8 and u in (2, W - 3): return e
        if acaso(semente, f, u // 3, v // 2) > .8: return meio
        return b
    return p


def falange(m, ponta=False):
    """pedaço de dedo, 3 px de largura: coluna clara, coluna média, coluna escura, para cada dedo se ler sozinho"""
    e, b, c, l = map(hexc, MATERIAL[m]); meio = _meio(e, b)
    def p(f, u, v, W, H):
        if f == "up": return c
        if f == "down": return b if ponta else e
        if f in ("east", "west"): return e if v == H - 1 else c if v == 0 else b if u < W - 1 else meio
        if v == 0: return l if u < W - 1 else c
        if v == H - 1 and H > 2: return meio if u < W - 1 else e
        return c if u == 0 else meio if u == W - 1 else b
    return p


def junta(f, u, v, W, H):
    """couro escuro entre as chapas"""
    if f in ("up", "down"): return hexc(CF)
    return hexc(C if u == 0 else CF if u == W - 1 and W > 2 else CE)


def couro(f, u, v, W, H):
    """pulso: couro com duas voltas, claro em cima"""
    if f == "down": return hexc(CF)
    if f == "up": return hexc(CE)
    col = hexc(CC if v == 0 else CF if v == H - 1 else C)
    return tom(col, -.18) if u in (0, W - 1) else col


def palma(m):
    """+Z de couro emoldurado pela chapa; o resto da mão é chapa"""
    chapa = metal(m, 3)
    def p(f, u, v, W, H):
        if f == "down": return hexc(CF)
        if f != "south": return chapa(f, u, v, W, H)
        if u in (0, W - 1): return chapa(f, u, v, W, H)
        if u in (1, W - 2) or v == H - 1: return hexc(CF)
        if v == H - 4: return hexc(CE)
        return hexc(CC if v == 0 else C)
    return p


def boca(m):
    """degrau de cima do punho: por cima, aro de metal e o escuro de dentro"""
    chapa = degrau(m, 6); e, b, c, l = map(hexc, MATERIAL[m])
    def p(f, u, v, W, H):
        if f != "up": return chapa(f, u, v, W, H)
        borda = min(u, v, W - 1 - u, H - 1 - v)
        return (l if v == H - 1 else c) if borda == 0 else b if borda == 1 else hexc(CF)
    return p


def barra(m):
    """barra dos nós: mais escura que os cravos que ficam sobre ela"""
    e, b, c, l = map(hexc, MATERIAL[m]); meio = _meio(e, b)
    def p(f, u, v, W, H):
        if f == "up": return c
        if f == "down": return e
        if v == 0: return c
        if v == H - 1 or u in (0, W - 1): return e
        return meio
    return p


def cravo(m):
    """losango: caixa girada 45 graus, com um canto claro e o oposto escuro"""
    e, b, c, l = map(hexc, MATERIAL[m])
    def p(f, u, v, W, H):
        if f in ("up", "west"): return b
        if f in ("down", "east"): return e
        a, s = u >= W / 2, v >= H / 2
        return l if not a and not s else b if a and s else c
    return p


def monta(A, material="ferro"):
    def p(de, ate, tinta, giro=None, pivo=None): A.par("peito", "rightArm", de, ate, tinta, giro, pivo)

    def cx(x, meia, y0, y1, z0, z1, tinta, giro=None, pivo=None):
        p((round(x - meia, 3), y0, z0), (round(x + meia, 3), y1, z1), tinta, giro, pivo)

    def anda(ini, ang, d):
        """ang = (dobra para a palma, abertura para o lado do corpo), em graus; 0, 0 = para baixo"""
        a, g = map(radians, ang)
        return ini[0] + d * cos(a) * sin(g), ini[1] - d * cos(a) * cos(g), ini[2] + d * sin(a)

    def peca(ini, ang, comp, larg, esp, tinta):
        """caixa que sai de `ini` na direção `ang`; devolve a outra ponta"""
        x, y, z = (round(v, 3) for v in ini)
        cx(x, larg / 2, round(y - comp, 3), y, round(z - esp / 2, 3), round(z + esp / 2, 3), tinta, [ang[0], 0, ang[1]], [x, y, z])
        return anda(ini, ang, comp)

    def dedo(base, angulos, comps, larg, esps, vaos):
        """três falanges; antes de cada uma sobra um vão onde aparece o couro, mais estreito e fino"""
        fim, antes = base, angulos[0]
        for i, (ang, comp, esp, vao) in enumerate(zip(angulos, comps, esps, vaos)):
            ini = anda(anda(fim, antes, vao / 2), ang, vao / 2)
            meio = tuple((a + b) / 2 for a, b in zip(antes, ang))
            peca(anda(fim, meio, -.25), meio, vao + .5, larg - .4, esp - .45, junta)
            fim, antes = peca(ini, ang, comp, larg, esp, falange(material, i == 2)), ang

    # punho do antebraço: três degraus que abrem para cima, por fora da manga das armaduras
    cx(-6, 2.75, 13.9, 15.5, -2.8, 2.8, degrau(material, 4))
    cx(-6, 3.05, 15.4, 17.1, -3.1, 3.1, degrau(material, 5))
    cx(-6, 3.35, 17.0, 19.0, -3.4, 3.4, boca(material))
    # pulso de couro
    cx(-6, 2.45, 12.7, 14.1, -2.45, 2.45, couro)

    # mão: miolo (esconde a mão do jogador), placa das costas, barra dos nós
    cx(CENTRO, 2.86, 8.7, 11.5, -2.7, 2.7, palma(material))
    cx(CENTRO, 2.68, 11.4, 13.0, -2.57, 2.57, palma(material))
    cx(CENTRO, 2.3, 8.55, 9.9, 2.45, 3.05, metal(material, 7, True))   # reforço da palma na base dos dedos
    cx(CENTRO, 2.05, 10.6, 12.5, -3.3, -2.5, metal(material, 1, True))
    cx(CENTRO, 3.22, 8.5, 10.8, -3.5, -2.4, barra(material))

    # dedos, do mínimo (fora) ao indicador (dentro): largura, falanges, altura da base
    x = CENTRO - 3.19
    nos = []
    for larg, comps, y in ((1.28, (1.55, 1.2, 1.1), 8.75), (1.32, (1.95, 1.5, 1.3), 8.7),
                           (1.40, (2.2, 1.65, 1.4), 8.65), (1.36, (1.95, 1.5, 1.3), 8.72)):
        nos.append(round(x + larg / 2, 3))
        dedo((x + larg / 2, y, -2.0), ((2, 0), (48, 0), (100, 0)), comps, larg, (1.65, 1.55, 1.4), (.4, .65, .7))
        x += larg + .34
    for x in nos:   # um losango em cima de cada dedo
        cx(x, .55, 9.1, 10.2, -3.95, -3.4, cravo(material), [0, 0, 45], [x, 9.65, -3.6])

    # polegar: sai do lado de dentro, em diagonal, e fecha na direção da palma
    dedo((-3.45, 11.9, -1.75), ((0, 30), (16, 10), (38, -10)), (1.85, 1.5, 1.35), 1.55, (1.65, 1.55, 1.4), (.45, .55, .6))
