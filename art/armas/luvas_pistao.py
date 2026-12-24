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
HX = -6.2              # eixo da mão: um pouco para fora, para não entrar na perna
GY = 12.15             # centro da engrenagem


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


def costas(cores, semente=0):
    """atrás do antebraço: chapa de dois tons de latão, poucas manchas de 2x2 e rebites nos cantos"""
    e, b, c, l = map(hexc, cores)
    ve, vb = hexc(VELHO[1]), hexc(VELHO[2])
    def p(f, u, v, W, H):
        if v == 0: return l
        if H > 2 and v == H - 1: return e
        if W > 7 and H > 3:
            ru = u in (1, W - 2)
            if ru and v == 1: return hexc(DEDO[3])                    # rebite: ponto claro com sombra
            if ru and v == 2: return e
        meio = W // 4 <= u < W - W // 4                              # painel do meio num tom acima das laterais
        col = c if meio else b
        if meio and u in (W // 4, W - W // 4 - 1): col = vb if col != vb else ve
        r = acaso("costas", semente, u // 2, v // 2)
        return ve if r > .9 else l if r < .06 else col
    return p


JUNTAS = {"d1": (-6.2, 10.0, -1.4), "d2": (-6.2, 7.86, -1.4), "d3": (-6.2, 7.27, .08), "pol": (-3.45, 12.1, -2.75), "eng": (HX, GY, -3.2)}


def monta(A):
    parte = [None]   # peça móvel da vez (d1, d2, d3, pol, eng): gen_luvas.py faz um osso de cada
    def p(de, ate, tinta, giro=None, pivo=None):
        A.par("peito", "rightArm", de, ate, tinta, giro, pivo)
        for c in A.cubos[-2:]: c["parte"] = parte[0]
    def cx(x, y0, y1, z0, z1, larg, tinta, giro=None, pivo=None): p((x - larg / 2, y0, z0), (x + larg / 2, y1, z1), tinta, giro, pivo)

    ferro, cobre = chapa(F, 2), chapa(K, 3)

    # ---------------- a mão: bloco de latão (esconde a mão do jogador) e a chapa da palma
    p((-9.1, 9.75, -2.5), (-3.3, 13.3, 2.45), por(chapa(MAO, 4), north=chapa(VELHO, 4), south=costas(MAO, 4)))   # costas da mão escuras: a engrenagem salta
    p((-8.6, 9.95, 2.35), (-3.7, 12.8, 2.95), por(chapa(VELHO, 5), south=costas(MAO, 5)))

    # ---------------- engrenagem: 4 barras atravessadas dão os 8 dentes; aro de 8 lados, miolo escuro, cruz de cobre e eixo
    parte[0] = "eng"
    dente = chapa((DEDO[1], DEDO[1], DEDO[2], DEDO[3]), 6)
    for g, z in ((0, -3.7), (90, -3.6), (45, -3.5), (-45, -3.4)):
        p((HX - .52, GY - 2.7, z), (HX + .52, GY + 2.7, -2.4), dente, [0, 0, g], [HX, GY, z])
    cx(HX, GY - .95, GY + .95, -3.82, -2.45, 1.9, chapa((F[0], "1f1810", "2a2014", "2a2014"), 7))
    for i in range(8):
        cx(HX, GY + .9, GY + 1.65, -4.05 + i % 2 * .1, -2.6, 1.34, chapa(DEDO, 8), [0, 0, i * 45], [HX, GY, -3.2])
    cx(HX, GY - .27, GY + .27, -4.1, -3.0, 2.2, cobre)
    cx(HX, GY - 1.15, GY + 1.15, -4.2, -3.0, .54, cobre)
    cx(HX, GY - .4, GY + .4, -4.5, -3.0, .76, chapa(F, 9))
    parte[0] = None
    for x in (HX - 2.45, HX + 2.35):
        for y in (10.2, 12.83):
            cx(x, y - .32, y + .32, -2.95, -2.3, .64, cobre if y > 11 else chapa(F, 10))

    # ---------------- quatro dedos, de fora (mindinho) para dentro (indicador), em punho fechado; o médio é o maior
    p((-9.2, 9.6, -1.85), (-3.2, 10.35, -.75), ferro)                                  # eixo dos nós
    ESP = (1.8, 1.55, 1.4)                                                               # espessura de cada segmento
    x = -9.22
    for i, (larg, compr) in enumerate(((1.25, (1.95, 1.45, 1.25)), (1.3, (2.15, 1.6, 1.35)), (1.35, (2.3, 1.7, 1.45)), (1.25, (2.15, 1.6, 1.35)))):
        m = x + larg / 2; x += larg + .29
        y, z = 10.0, -1.4
        for k, (L, ang) in enumerate(zip(compr, (0, 68, 138))):
            t = ESP[k]; parte[0] = f"d{k + 1}"
            w = larg - (.2 if k == 1 else 0)
            if k: cx(m, y - .4, y + .4, z - t / 2 + .12, z + t / 2 - .12, larg - .45, ferro, [ang - 34, 0, 0], [m, y, z])
            cx(m, y - L + .14, y - .2, z - t / 2, z + t / 2, w, chapa(DEDO, 20 + i * 3 + k), [ang, 0, 0], [m, y, z])
            y -= L * math.cos(math.radians(ang)); z += L * math.sin(math.radians(ang))

    # ---------------- polegar: sai do lado de dentro e desce pela frente, dobrando sobre o indicador
    x, y, z = -3.45, 12.1, -2.75; parte[0] = "pol"
    for k, (L, fora, larg) in enumerate(((1.45, 8, 1.35), (1.25, -14, 1.2), (1.1, -42, 1.1))):
        giro, pv = [0, 0, fora], [x, y, z]
        cx(x, y - .35, y + .35, z - .4 + k * .03, z + .4 - k * .03, larg - .4, ferro, giro, pv)
        cx(x, y - L + .1, y - .24, z - (.62 - k * .07), z + (.62 - k * .07), larg, chapa(DEDO, 40 + k), giro, pv)
        x += L * math.sin(math.radians(fora)); y -= L * math.cos(math.radians(fora))

    # ---------------- pulso: aro de latão claro e o núcleo de vapor na moldura
    parte[0] = None
    p((-9.25, 13.2, -2.85), (-3.4, 14.05, 2.85), por(chapa(DEDO, 50), south=costas(DEDO, 50)))
    cx(CX, 14.1, 16.55, -3.9, -2.5, 3.8, chapa(DEDO, 51))
    cx(CX, 14.65, 16.0, -4.15, -2.6, 4.8, chapa(DEDO, 52))
    cx(CX, 14.35, 16.3, -4.35, -3.0, 2.4, vidro)

    # ---------------- antebraço: fundo envelhecido, cinta de ferro e o punho que abre em três degraus (cresce só para fora)
    p((-8.65, 13.9, -2.65), (-3.5, 17.35, 2.65), por(chapa(VELHO, 60), south=costas(MAO, 60)))
    p((-8.95, 15.55, -2.95), (-3.4, 16.15, 2.95), ferro)
    for x0, x1, y0, y1, zf, cor, tras in ((-8.9, -3.62, 17.05, 18.15, 2.95, MAO, MAO), (-9.2, -3.51, 18.0, 19.1, 3.2, VELHO, VELHO), (-9.5, -3.4, 18.95, 19.86, 3.45, MAO, MAO)):
        p((x0, y0, -zf), (x1, y1, zf), por(chapa(cor, int(y0)), north=chapa(VELHO, int(y0)), south=costas(tras, int(y0))))
    # ---------------- pistão vertical, na frente: haste, cilindro de latão com colar, hastes gêmeas e a presilha
    cx(CX, 16.4, 17.15, -4.25, -3.3, .9, ferro)
    cx(CX, 16.9, 17.45, -4.75, -2.7, 2.2, chapa(DEDO, 70))
    cx(CX, 17.3, 18.95, -4.55, -2.8, 1.6, chapa(DEDO, 71))
    for x in (-6.35, -5.65):
        cx(x, 18.8, 19.5, -4.35, -3.25, .5, ferro)
    cx(CX, 19.3, 20.0, -4.6, -3.1, 2.4, chapa(DEDO, 72))
