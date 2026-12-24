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
# onde cada fileira de juntas dobra (y, z); o polegar dobra na raiz
JUNTAS = {"d1": (-6.1, 10.35, -2.05), "d2": (-6.1, 8.3, -2.05), "d3": (-6.1, 7.25, -.55), "pol": (-4.0, 13.1, -3.2)}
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
    parte = [None]   # peça móvel da vez (d1, d2, d3, pol, eng): gen_luvas.py faz um osso de cada
    def p(de, ate, tinta, giro=None, pivo=None):
        A.par("peito", "rightArm", de, ate, tinta, giro, pivo)
        for c in A.cubos[-2:]: c["parte"] = parte[0]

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

    def dedo(base, angulos, comps, larg, esps, vaos, polegar=False):
        """três falanges; antes de cada uma sobra um vão onde aparece o couro, mais estreito e fino"""
        fim, antes = base, angulos[0]
        for i, (ang, comp, esp, vao) in enumerate(zip(angulos, comps, esps, vaos)):
            parte[0] = "pol" if polegar else f"d{i + 1}"
            ini = anda(anda(fim, antes, vao / 2), ang, vao / 2)
            meio = tuple((a + b) / 2 for a, b in zip(antes, ang))
            peca(anda(fim, meio, -.25), meio, vao + .5, larg - .4, esp - .45, junta)
            fim, antes = peca(ini, ang, comp, larg - (.2 if i == 1 else 0), esp, falange(material, i == 2)), ang
        parte[0] = None

    # punho do antebraço: três degraus que abrem para cima e para fora; do lado do corpo quase não crescem
    def aro(x0, x1, y0, y1, meia_z, tinta): p((x0, y0, -meia_z), (x1, y1, meia_z), tinta)
    aro(-8.6, -3.65, 15.0, 16.4, 2.75, degrau(material, 4))
    aro(-8.95, -3.53, 16.3, 17.8, 3.05, degrau(material, 5))
    aro(-9.3, -3.4, 17.7, 19.3, 3.35, boca(material))
    # pulso de couro
    cx(-6, 2.35, 14.1, 15.2, -2.45, 2.45, couro)

    # mão: miolo (esconde a mão do jogador), placa das costas, barra dos nós
    cx(CENTRO, 2.74, 10.3, 12.8, -2.7, 2.7, palma(material))
    cx(CENTRO, 2.56, 12.7, 14.3, -2.57, 2.57, palma(material))
    cx(CENTRO, 1.95, 12.2, 14.0, -3.3, -2.5, metal(material, 1, True))
    cx(CENTRO, 2.3, 10.15, 11.3, 2.45, 3.05, metal(material, 7, True))   # reforço da palma na base dos dedos
    cx(CENTRO, 2.8, 10.1, 12.3, -3.5, -2.4, barra(material))

    # dedos, do mínimo (fora) ao indicador (dentro): largura e falanges; o punho fecha na direção da palma
    x = CENTRO - 2.8
    nos = []
    for larg, comps in ((1.12, (1.3, 1.1, .95)), (1.19, (1.55, 1.3, 1.05)), (1.26, (1.7, 1.4, 1.1)), (1.16, (1.55, 1.3, 1.05))):
        nos.append(round(x + larg / 2, 3))
        dedo((x + larg / 2, 10.35, -2.05), ((0, 0), (58, 0), (138, 0)), comps, larg, (1.65, 1.55, 1.4), (.25, .55, .6))
        x += larg + .29
    for x in nos:   # um losango em cima de cada dedo
        cx(x, .47, 10.75, 11.69, -3.95, -3.4, cravo(material), [0, 0, 45], [x, 11.22, -3.6])

    # polegar: todo à frente do corpo (z < -2.1), desce pelo lado de dentro e fecha sobre o indicador
    dedo((-4.0, 13.1, -3.2), ((0, 20), (0, -6), (4, -40)), (1.45, 1.3, 1.15), 1.2, (1.4, 1.25, 1.1), (.2, .45, .5), True)
