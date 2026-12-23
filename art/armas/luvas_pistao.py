"""Luvas especiais 'Pistão' (concept docs/concept/luvas/EP4_pistao.png): mão mecânica de latão com quatro dedos e polegar, cada um
em três segmentos com dobradiças de ferro, em punho meio fechado; engrenagem dentada nas costas da mão; núcleo de vapor ciano no
pulso; pistão no antebraço e punho em degraus. As costas da mão olham para a FRENTE (ficam para cima no soco), a palma para trás,
o polegar para o corpo. `monta(A)` veste as duas mãos com o kit das armaduras (peça "peito", ossos dos braços); a esquerda é o
espelho."""
import math

from kit import acaso, hexc, por

# escuro, médio, claro, fio
DEDO = ("5c4320", "a98743", "c6a355", "ecd58e")   # latão claro: dedos, engrenagem, moldura
MAO = ("42301a", "735828", "8f7033", "b8974c")    # latão médio: a mão e o punho
VELHO = ("281c10", "473318", "5e4420", "7d5f2e")  # latão envelhecido: o fundo do antebraço
F = ("161311", "2c2825", "433e39", "6b645c")      # ferro escuro
K = ("3d1c10", "6e3420", "965032", "be7450")      # cobre

CX = -6.0              # eixo do braço direito
GY = 10.75             # centro da engrenagem


def chapa(cores, semente=0):
    """bloco de metal: fio claro em cima, contorno escuro embaixo e nas quinas, poucas manchas de 2x2"""
    e, b, c, l = map(hexc, cores)
    def p(f, u, v, W, H):
        lado = W > 3 and u in (0, W - 1)
        if f == "up": return l if lado or (H > 3 and v in (0, H - 1)) else c
        if f == "down": return e if lado or (H > 3 and v in (0, H - 1)) else b
        if v == 0: return l
        if H > 2 and v == H - 1: return e
        if lado: return b
        r = acaso(semente, f, W, H, u // 2, v // 2)
        return l if r > .9 else b if r < .2 else c
    return p


def vidro(f, u, v, W, H):
    """núcleo de vapor: ciano que brilha, miolo claro"""
    if f != "north": return (hexc("35c4cc"), True)
    if u in (0, W - 1) or v in (0, H - 1): return (hexc("4fe0e4"), True)
    claro = (u in (1, 2) and v in (1, 2)) or (u, v) == (W - 2, H - 2)
    return (hexc("eaffff" if claro else "a4fcfa"), True)


def monta(A):
    def p(de, ate, tinta, giro=None, pivo=None): A.par("peito", "rightArm", de, ate, tinta, giro, pivo)
    def cx(x, y0, y1, z0, z1, larg, tinta, giro=None, pivo=None): p((x - larg / 2, y0, z0), (x + larg / 2, y1, z1), tinta, giro, pivo)

    ferro, cobre = chapa(F, 2), chapa(K, 3)

    # ---------------- a mão: bloco de latão (esconde a mão do jogador) e a chapa da palma
    p((-9.3, 8.2, -2.5), (-2.7, 13.0, 2.45), por(chapa(MAO, 4), north=chapa(VELHO, 4)))     # costas escuras: a engrenagem salta
    p((-8.7, 8.7, 2.35), (-3.3, 12.3, 2.95), chapa(VELHO, 5))

    # ---------------- engrenagem: 4 barras atravessadas dão os 8 dentes; aro de 8 lados, miolo escuro, cruz de cobre e eixo
    dente = chapa((DEDO[1], DEDO[1], DEDO[2], DEDO[3]), 6)
    for g, z in ((0, -3.7), (90, -3.6), (45, -3.5), (-45, -3.4)):
        p((CX - .6, GY - 3.15, z), (CX + .6, GY + 3.15, -2.4), dente, [0, 0, g], [CX, GY, z])
    cx(CX, GY - 1.1, GY + 1.1, -3.82, -2.45, 2.2, chapa((F[0], "1f1810", "2a2014", "2a2014"), 7))
    for i in range(8):
        cx(CX, GY + 1.05, GY + 1.85, -4.05 + i % 2 * .1, -2.6, 1.55, chapa(DEDO, 8), [0, 0, i * 45], [CX, GY, -3.2])
    cx(CX, GY - .3, GY + .3, -4.1, -3.0, 2.5, cobre)
    cx(CX, GY - 1.3, GY + 1.3, -4.2, -3.0, .6, cobre)
    cx(CX, GY - .45, GY + .45, -4.5, -3.0, .85, chapa(F, 9))
    for x in (-8.65, -3.35):
        for y in (8.65, 12.75):
            cx(x, y - .35, y + .35, -2.95, -2.3, .7, cobre if y > 10 else chapa(F, 10))

    # ---------------- quatro dedos, de fora (mindinho) para dentro (indicador); o médio é o maior
    p((-9.15, 7.85, -1.85), (-2.85, 8.65, -.75), ferro)                                    # eixo dos nós
    ESP = (1.8, 1.6, 1.5)                                                                # espessura de cada segmento
    x = -9.45
    for i, (larg, compr) in enumerate(((1.3, (2.0, 1.65, 1.45)), (1.4, (2.45, 1.95, 1.65)), (1.45, (2.75, 2.15, 1.8)), (1.4, (2.45, 1.95, 1.65)))):
        m = x + larg / 2; x += larg + .45
        y, z = 8.3, -1.4
        for k, (L, ang) in enumerate(zip(compr, (2, 45, 100))):
            t = ESP[k]
            w = larg - (.2 if k == 1 else 0)
            if k: cx(m, y - .45, y + .45, z - t / 2 + .12, z + t / 2 - .12, larg - .5, ferro, [ang - 25, 0, 0], [m, y, z])
            cx(m, y - L + .16, y - .22, z - t / 2, z + t / 2, w, chapa(DEDO, 20 + i * 3 + k), [ang, 0, 0], [m, y, z])
            y -= L * math.cos(math.radians(ang)); z += L * math.sin(math.radians(ang))

    # ---------------- polegar, por dentro: abre para o lado e fecha sobre a palma
    x, y, z = -3.1, 11.3, -1.5
    for k, (L, fora, ang, larg) in enumerate(((2.3, 40, 0, 1.85), (1.95, 8, 18, 1.6), (1.65, -20, 42, 1.5))):
        giro, pv = [ang, 0, fora], [x, y, z]
        cx(x, y - .5, y + .5, z - .6, z + .6, larg - .45, ferro, giro, pv)
        cx(x, y - L + .1, y - .35, z - (.9 - k * .1), z + (.9 - k * .1), larg, chapa(DEDO, 40 + k), giro, pv)
        a, c = math.radians(ang), math.radians(fora)
        x += L * math.sin(c) * math.cos(a); y -= L * math.cos(c) * math.cos(a); z += L * math.sin(a)

    # ---------------- pulso: aro de latão claro e o núcleo de vapor na moldura
    p((-9.1, 12.85, -2.85), (-2.9, 13.75, 2.85), chapa(DEDO, 50))
    cx(CX, 13.6, 16.5, -3.9, -2.5, 3.8, chapa(DEDO, 51))
    cx(CX, 14.25, 15.85, -4.15, -2.6, 4.8, chapa(DEDO, 52))
    cx(CX, 13.85, 16.25, -4.4, -3.0, 2.4, vidro)

    # ---------------- antebraço: fundo envelhecido, cintas de ferro e o punho que abre em três degraus
    p((-8.65, 13.35, -2.65), (-3.35, 17.3, 2.65), chapa(VELHO, 60))
    p((-8.95, 15.1, -2.95), (-3.05, 15.75, 2.95), ferro)
    for y0, y1, meio, zf, cor in ((16.9, 18.1, 2.95, 2.95, MAO), (17.95, 19.2, 3.2, 3.2, VELHO), (19.05, 20.3, 3.5, 3.45, MAO)):
        p((CX - meio, y0, -zf), (CX + meio, y1, zf), por(chapa(cor, int(y0)), north=chapa(VELHO, int(y0))))
    # ---------------- pistão vertical, na frente: haste, cilindro de latão com colar, hastes gêmeas e a presilha
    cx(CX, 16.2, 17.3, -4.25, -3.3, .9, ferro)
    cx(CX, 17.0, 17.6, -4.75, -2.8, 2.2, chapa(DEDO, 70))
    cx(CX, 17.45, 19.5, -4.55, -2.8, 1.6, chapa(DEDO, 71))
    for x in (-6.35, -5.65):
        cx(x, 19.35, 20.45, -4.35, -3.25, .6, ferro)
    cx(CX, 20.15, 21.1, -4.6, -3.1, 2.4, chapa(DEDO, 72))
