"""Anfiteatro em ruínas na floresta (alvo docs/concept/chefe_rostos/teatro_aberto.jpg).

Uma grade só, fatiada em peças de até 32x32x32 (anfiteatro_<i>_<j>_<k>).
Desenho em (u, y, v): u = esquerda->direita de quem entra, v = entrada->muro, (0, 0) = centro da arena;
y = G é a camada do chão (quem está de pé fica em G+1). No arquivo/jogo: x = C-u, z = C+v.
Coordenadas locais do jogo: x = -u, z = v, y = 0 para quem está de pé no centro.

Gera: peças .mcstructure e addon/src/world/anfiteatro_dados.ts.
    /usr/bin/python3 art/vilas/anfiteatro.py            # exporta e confere
    /usr/bin/python3 art/vilas/anfiteatro_previas.py    # folhas em art/vilas/previews
"""
import json, math, random, sys, time
from functools import lru_cache
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from estr_comum import AIR, ROOT, Build, checar_peca, finalizar

C = 34                      # célula do centro
W = D = 2 * C + 1
H = 32
G = 2                       # camada do chão
PLANO = 34                  # raio que o jogo deixa plano; todo o desenho cabe nele
CHAO_R = 16.0               # piso da arena: células com distância menor que isto
RAIO = 15                   # raio livre anunciado
R_ARQ = 16.0                # a arquibancada começa onde o piso acaba, no mesmo centro
ANEIS = 7                   # degraus de 2 de fundo e 1 de altura
FORA = R_ARQ + 2 * ANEIS    # borda de fora
BRECHAS = ((-112, -92), (56, 72))    # graus a partir da entrada (0) rumo ao muro (180)
RADIAIS = (-50, 44)         # as duas escadas radiais, de 2 blocos
PALCO_Y = 3                 # altura do palco acima do chão
PALCO_V = 19                # fundo do palco
MURO_V = (20, 22)
ENTRADA_MEIA = 2            # 5 blocos de vão
ASSENTO_V = 15              # o ator espera sentado, de costas para a face do palco

# luz de cada máscara apagada e acesa (scripts/gen_atmos.py cria os três blocos)
APAGADA = "polished_blackstone"
ACESAS = {"riso": "fendas:mascara_riso", "choro": "fendas:mascara_choro", "furia": "fendas:mascara_furia"}

# 11 x 15, máscara de teatro: testa baixa em degraus (5, 7, 9), 11 dos olhos às bochechas, queixo de 3 recuado.
# 1ª matriz, material: C face (calcita), D sombra (andesito polido), K rachadura (tufo), B miolo da boca (preto),
#                      G vão que acende (olhos, sulcos de lágrima, contorno da boca), nunca na beirada do rosto
# 2ª matriz, profundidade: blocos à frente da parede (0 a 4)
MATERIAL = {"C": "calcite", "D": "polished_andesite", "K": "tuff", "B": "black_concrete"}
DESENHO = {
    "riso": (
        ("...CCCKC...",
         "..CCCCKCC..",
         ".CCCCKCCCC.",
         "CDDDCCCDDDC",
         "CCGGCCCGGCC",
         "CGCCGCGCCGC",
         "CCCCCCCCCCC",
         "CCCCCCCCCCC",
         "CDDCCDCCDDC",
         ".CGCCCCCGC.",
         ".CGGGGGGGC.",
         "..CGBBBGC..",
         "..CCGGGCC..",
         "...CCCCC...",
         "....CCC...."),
        ("...00000...",
         "..0111110..",
         ".011111110.",
         "02221112220",
         "01111211110",
         "11111211111",
         "11111211111",
         "12211311221",
         "12211211221",
         ".110111011.",
         ".111111111.",
         "..1100011..",
         "..1111111..",
         "...11111...",
         "....000....")),
    "choro": (
        ("...CKCCC...",
         "..CCKCCCC..",
         ".CCCCCCCCC.",
         "CCCCDCDCCCC",
         "CDDDCCCDDDC",
         "CCCGGCGGCCC",
         "CCGCCCCCGCC",
         "CCCCCCCCCCC",
         "CCGCCDCCGCC",
         ".CGCCCCCGC.",
         ".CCCGGGCCC.",
         "..CGDDDGC..",
         "..CGCCCGC..",
         "...CCCCC...",
         "....CCC...."),
        ("...00000...",
         "..0111110..",
         ".011111110.",
         "01112121110",
         "02221212220",
         "11111211111",
         "11111211111",
         "11111211111",
         "11111211111",
         ".111111111.",
         ".111111111.",
         "..1100011..",
         "..1100011..",
         "...11111...",
         "....000....")),
    "furia": (
        ("...CCKCC...",
         "..CCCKCCC..",
         ".CCCCCKCCC.",
         "CDDCCCCCDDC",
         "CCCDDCDDCCC",
         "CGGCCCCCGGC",
         "CCGGCCCGGCC",
         "CCCCCCCCCCC",
         "CDDCCDCCDDC",
         ".CCCGGGCCC.",
         ".CCGCBCGCC.",
         "..CGGGGGC..",
         "..CCCCCCC..",
         "...CCCCC...",
         "....CCC...."),
        ("...00000...",
         "..0111110..",
         ".011111110.",
         "02211111220",
         "11122222110",
         "11111211111",
         "11111211111",
         "12111311121",
         "12211211221",
         ".111111111.",
         ".111101111.",
         "..1111111..",
         "..1111111..",
         "...11111...",
         "....000....")),
}
# (nome, u do meio, altura da fileira de baixo acima do chão)
MASCARAS = (("riso", -14, 7), ("choro", 0, 9), ("furia", 14, 7))


def ruido(a, b, s, k=0):
    def h(i, j):
        q = math.sin(i * 127.1 + j * 311.7 + k * 74.7) * 43758.5453
        return q - math.floor(q)
    i, j = math.floor(a / s), math.floor(b / s)
    sm = lambda t: t * t * (3 - 2 * t)
    fx, fy = sm(a / s - i), sm(b / s - j)
    return (h(i, j) * (1 - fx) + h(i + 1, j) * fx) * (1 - fy) + (h(i, j + 1) * (1 - fx) + h(i + 1, j + 1) * fx) * fy


def patch(a, b, s, k):
    """mancha grande de contorno irregular"""
    return ruido(a, b, s, k) * .75 + ruido(a, b, s * .38, k + 1) * .25


class Mundo:
    def __init__(self):
        self.g = Build("anfiteatro", W, H, D)
        self.g.marcos, self.g.soltos = [], set()
        self.r = random.Random(1611)
        self.luzes = []                 # (u, y, v, cor) 0 = luar, 1 = âmbar
        self.mascaras = {}              # nome -> [(u, y, v)] que acendem
        self.braseiros = []             # fogo à vista em volta do piso

    def ok(self, u, y, v):
        return -C <= u <= C and 0 <= y < H and -C <= v <= C

    def set(self, u, y, v, b, **st):
        if not self.ok(u, y, v):
            return
        if isinstance(b, dict):
            b = self.r.choices(list(b), list(b.values()))[0]
        if b.endswith("leaves"):
            st = {"persistent_bit": True, "update_bit": False}
        self.g.set(C - u, y, C + v, b, **st)

    def get(self, u, y, v):
        n = self.g.get(C - u, y, C + v)
        return n[10:] if n and n.startswith("minecraft:") else n

    def vazio(self, u, y, v):
        return self.get(u, y, v) in (None, "air")


# ====================================================================== planta
def zona(u, v):
    """parede | entrada | chao | palco | divisa | arquibancada | fora"""
    r = math.hypot(u, v)
    if abs(u) <= 20 and MURO_V[0] <= v <= MURO_V[1]:
        return "parede"
    if v < 0 and abs(u) <= ENTRADA_MEIA and r >= CHAO_R and v >= -33:
        return "entrada"
    if r < CHAO_R and v <= PALCO_V:
        return "chao"
    if abs(u) in ESCADA_U and 6 <= v < 15 and r >= CHAO_R:
        return "chao"                               # o pé das escadas é piso
    if _palco(u, v):
        return "palco"
    if v < 0 and abs(u) <= 9 and r >= FORA - 4:
        return "fora"                               # recuo da frente: o arco fica solto
    if r < FORA and v <= PALCO_V:
        # parede maciça em volta do palco: sem ela se saltaria do palco para os degraus
        if any(_palco(u + a, v + b) for a in range(-2, 3) for b in range(-2, 3) if a * a + b * b <= 5) or (abs(u) in (19, 20) and v >= 6):
            return "divisa"
        return "arquibancada"
    return "fora"
ESCADA_U = (7, 8, 9)        # as duas escadas cavadas no palco


def _palco(u, v):
    if abs(u) > 18 or not 6 <= v <= PALCO_V or math.hypot(u, v) < CHAO_R:
        return False
    return not (abs(u) in ESCADA_U and v < 15)


def anel(u, v):
    return max(0, min(ANEIS - 1, int((math.hypot(u, v) - R_ARQ) // 2)))


def angulo(u, v):
    return math.degrees(math.atan2(u, -v))


def nivel(u, v):
    """altura (blocos acima do chão) da arquibancada nesta coluna: o anel inteiro, menos nas brechas e nas pontas"""
    i, a = anel(u, v), angulo(u, v)
    h = cheio = 2 + i
    if i == 0:
        return h
    if v < 0:
        # o corredor de entrada abre em V: as três máscaras se veem desde o arco
        h = min(h, 3 + max(0, abs(u) - 6) * 2 // 3)
    dente = ruido(u, v, 2.2, 61)
    for a0, a1 in BRECHAS:
        dentro = min(a - a0, a1 - a) + (dente - .5) * 12
        if dentro > 0:
            h = min(h, max(3, cheio - 1 - int(dentro / 2.5) - (dente > .6)))
    return max(3, h)


# ====================================================================== chão
def chao(m):
    for u in range(-C, C + 1):
        for v in range(-C, C + 1):
            z = zona(u, v)
            if z == "fora":
                continue
            m.set(u, 0, v, "stone")
            m.set(u, 1, v, "stone")
            if z not in ("chao", "entrada"):
                continue
            r = math.hypot(u, v)
            musgo = patch(u, v, 5.5, 7)
            if musgo > .64:
                b = "moss_block" if musgo > .73 else "mossy_cobblestone"
            elif r > 14.6 and z == "chao":
                b = {"tuff_bricks": 85, "chiseled_tuff_bricks": 15}
            else:
                k = patch(u, v, 3.6, 17)
                b = ({"andesite": 85, "cobblestone": 15} if k < .34 else {"stone": 80, "andesite": 20} if k < .55
                     else {"stone_bricks": 80, "cracked_stone_bricks": 20} if k < .72 else {"polished_andesite": 70, "stone": 30})
            m.set(u, G, v, b)
            for y in range(G + 1, G + 8):
                m.set(u, y, v, "air")


# ====================================================================== arquibancada
def pedra_de(u, y, v):
    """uma pedra só por mancha: o musgo entra em áreas grandes; o corpo dos degraus é escuro e o assento, claro"""
    musgo = patch(u * 1.0 + y * .4, v - y * .9, 6.0, 23)
    if musgo > .66:
        return "moss_block" if musgo > .76 else "mossy_stone_bricks"
    k = patch(u + y * .6, v + y * .4, 5.0, 29)
    return "deepslate_bricks" if k < .38 else "tuff_bricks" if k < .78 else "stone_bricks"


def alto_de(u, v):
    """weirdo_direction com o lado alto para fora do centro (no jogo x = -u)"""
    x, z = -u, v
    if abs(x) >= abs(z):
        return 0 if x > 0 else 1
    return 2 if z > 0 else 3


def na_radial(u, v):
    r, a = math.hypot(u, v), angulo(u, v)
    return any(abs(r * math.sin(math.radians(a - a0))) <= 1.0 and abs(a - a0) < 60 for a0 in RADIAIS)


def degraus_abaixo(u, v, i):
    """vizinhos (du, dv) que ficam um degrau mais para o centro"""
    return [(du, dv) for du, dv in ((1, 0), (-1, 0), (0, 1), (0, -1))
            if zona(u + du, v + dv) == "chao" or math.hypot(u + du, v + dv) < R_ARQ + 2 * i]


# um tom por RAIO: anéis pares e ímpares diferem pouco (menos de 10% em valor) e nada no topo foge disso
TONS = (("polished_andesite", "polished_andesite_stairs", "polished_andesite_slab"),
        ("stone_bricks", "stone_brick_stairs", "stone_brick_slab"))


def arquibancada(m):
    """anéis concêntricos: cada anel tem o topo inteiro de um tom; a quina é escada ou laje do MESMO tom, virada para o
    centro. O espelho escuro é só a sombra da face do degrau, que de cima não aparece."""
    for u in range(-C, C + 1):
        for v in range(-C, C + 1):
            z = zona(u, v)
            if z == "arquibancada":
                h, i = nivel(u, v), anel(u, v)
                cheio, escada, laje = TONS[i % 2]
                for y in range(1, h):
                    m.set(u, G + y, v, pedra_de(u, y, v))
                m.set(u, G, v, "stone")
                quina = degraus_abaixo(u, v, i)
                diagonal = not quina and any(math.hypot(u + a, v + b) < R_ARQ + 2 * i for a in (-1, 1) for b in (-1, 1))
                if h < 2 + i and not (v < 0 and abs(u) < 10):    # desabado
                    m.set(u, G + h, v, "mossy_cobblestone" if patch(u, v, 3, 31) > .52 else "cobblestone")
                elif i == 0:                        # a mureta em volta do piso
                    m.set(u, G + h, v, cheio)
                elif na_radial(u, v):
                    if quina:
                        m.set(u, G + h, v, escada, weirdo_direction=alto_de(u, v), upside_down_bit=False)
                    else:
                        m.set(u, G + h, v, cheio)
                        if i < ANEIS - 1:           # meio degrau
                            m.set(u, G + h + 1, v, laje, **{"minecraft:vertical_half": "bottom"})
                elif quina:                         # escada com o lado alto para fora
                    du, dv = quina[0]
                    lado = (0 if du > 0 else 1) if du else (3 if dv > 0 else 2)
                    if any(a for a, _ in quina) and any(b for _, b in quina):
                        lado = alto_de(u, v)
                    m.set(u, G + h, v, escada, weirdo_direction=lado, upside_down_bit=False)
                elif diagonal:                      # quina da curva: meia laje
                    m.set(u, G + h, v, laje, **{"minecraft:vertical_half": "bottom"})
                else:
                    m.set(u, G + h, v, cheio)
            elif z == "divisa":
                k = ruido(u, v, 2.4, 71)
                h = max(6, 3 + anel(u, v)) + (1 if k > .6 else 0)
                ombreira = abs(u) in (19, 20) and v >= 16
                if ombreira:
                    h = 13 + (v - 16) + (1 if k > .5 else 0)          # ombreiras que sobem até o muro
                for y in range(0, h + 1):
                    m.set(u, G + y, v, pedra_de(u, y, v))
                if not ombreira:                    # o anel continua por cima da parede até encostar no palco
                    m.set(u, G + h, v, TONS[anel(u, v) % 2][0])
                if k > .62:
                    m.set(u, G + h + 1, v, "stone_brick_wall")


def borda_de_fora(m):
    """contrafortes por fora e o toco de torre que sobrou à esquerda de quem entra"""
    for g in range(-150, 151, 25):
        a = math.radians(g)
        if abs(g) < 20:
            continue
        for passo in (FORA + .4, FORA + 1.2):
            u, v = round(passo * math.sin(a)), round(-passo * math.cos(a))
            if zona(u, v) != "fora" or v > 14:
                continue
            h = 5 if passo < FORA + 1 else 3
            for y in range(1 - G, h + 1):
                m.set(u, G + y, v, pedra_de(u, y, v) if y < h else "stone_brick_wall")
    for du in range(-1, 3):
        for dv in range(-2, 3):
            u, v = -28 + du, -12 + dv
            h = 17 if (du <= 0 and dv >= 0) else 15 if du <= 1 else 12 + (dv > 0)
            if du in (0, 1) and abs(dv) < 2:
                h -= 1
            for y in range(0, h + 1):
                m.set(u, G + y, v, pedra_de(u, y, v))
    for du, dv in ((-1, -1), (-1, 1), (0, 2)):
        m.set(-28 + du, G + (18 if dv >= 0 else 16), -12 + dv, "stone_brick_wall")


# ====================================================================== palco e muro
def pedra_muro(u, y, v):
    musgo = patch(u + v, y * 1.1, 6.5, 41)
    if musgo > .68:
        return "mossy_stone_bricks" if musgo > .73 else "green_terracotta"
    k = patch(u, y, 5.5, 43)
    return "tuff_bricks" if k < .4 else "deepslate_bricks" if k < .68 else "polished_tuff" if k < .8 else "stone_bricks"


def palco(m):
    for u in range(-18, 19):
        for v in range(6, PALCO_V + 1):
            if not _palco(u, v):
                continue
            frente = any(zona(u + a, v + b) == "chao" for a, b in ((1, 0), (-1, 0), (0, -1)))
            for y in range(0, PALCO_Y + 1):
                m.set(u, G + y, v, pedra_muro(u, y, v) if y < PALCO_Y else
                      ("stone_bricks" if frente else
                       "mossy_stone_bricks" if patch(u, v, 5, 47) > .63 else "andesite" if patch(u, v, 4, 49) > .55 else "tuff_bricks"))
            for y in range(PALCO_Y + 1, PALCO_Y + 4):
                m.set(u, G + y, v, "air")
    # as duas escadas
    for lado in (-1, 1):
        for k in ESCADA_U:
            u = lado * k
            for degrau, v in enumerate((15, 16)):
                for y in range(1, degrau + 1):
                    m.set(u, G + y, v, "stone_bricks")
                m.set(u, G + degrau + 1, v, "stone_brick_stairs", weirdo_direction=2, upside_down_bit=False)
                for y in range(degrau + 2, 7):
                    m.set(u, G + y, v, "air")
    # panos curtos na face do palco
    for u in (-12, -11, -4, -3, 3, 4, 11, 12):
        v = next(v for v in range(0, 20) if _palco(u, v))
        for y in (3, 2) + ((1,) if u % 2 else ()):
            m.set(u, G + y, v, "nether_wart_block" if y > 1 else "red_nether_brick")


# arcada de cima: (meio, topo do vão, lado que ruiu: 0 = inteiro). Inteira à esquerda do centro, caindo para os dois lados.
ARCOS = ((-15, 25, -1), (-10, 26, 0), (-5, 27, 0), (0, 27, 0), (5, 26, 0), (10, 25, 1), (15, 25, 0))
PEITORIL = 19               # primeira fileira aberta dos arcos


def topo_muro(u):
    """altura do coroamento nesta coluna: cada arco tem a sua lombada; as pontas descem em degraus"""
    for cu, ot, _ in ARCOS:
        if abs(u - cu) <= 2:
            return ot + (2, 2, 1)[abs(u - cu)]
    if u < -17:
        return (23, 21, 20)[min(2, -18 - u)]
    if u > 17:
        return (22, 20, 19)[min(2, u - 18)]
    return min(ot for cu, ot, _ in ARCOS if abs(u - cu) <= 3)


def muro(m):
    v0, v1 = MURO_V
    for u in range(-20, 21):
        for v in range(v0, v1 + 1):
            for y in range(-G, PEITORIL):
                m.set(u, G + y, v, pedra_muro(u, y, v))
        t = topo_muro(u)
        arco = next(((cu, ot, ruiu) for cu, ot, ruiu in ARCOS if abs(u - cu) <= 1), None)
        for y in range(PEITORIL, t + 1):
            # o arco em pedra clara sobre o muro escuro, para as curvas se lerem de longe
            aro = any(abs(u - c) <= 1 and o - 1 <= y <= o + 1 or abs(u - c) == 2 and o - 3 <= y <= o for c, o, _ in ARCOS)
            bloco, st = ("polished_andesite" if aro else "deepslate_bricks" if y >= PEITORIL else pedra_muro(u, y, v0)), {}
            if arco:
                cu, ot, _ = arco
                if y <= ot - 2 or (u == cu and y <= ot - 1):
                    continue
                if y == ot - 1:                  # os ombros do arco, em escada invertida
                    bloco, st = "stone_brick_stairs", {"weirdo_direction": 1 if u < cu else 0, "upside_down_bit": True}
                elif y == ot and u == cu:
                    bloco, st = "stone_brick_slab", {"minecraft:vertical_half": "top"}
            for v in (v0, v0 + 1):
                m.set(u, G + y, v, bloco, **st)
    # dois arcos partidos ao meio: a metade de fora caiu, a de dentro fica no ar até o fecho
    for cu, ot, ruiu in ARCOS:
        if not ruiu:
            continue
        for du, sobra in ((0, ot + 1), (1, PEITORIL + 4), (2, PEITORIL + 2)):
            u = cu + du * ruiu
            corte = sobra if du else ot + 9
            for y in range(corte, ot + 4):
                for v in (v0, v0 + 1):
                    m.set(u, G + y, v, "air")
    # colunetas finas na frente dos pilares, com capitel
    for cu, ot, ruiu in ARCOS:
        for lado in (-1, 1):
            alto = PEITORIL + 2 if lado == ruiu else ot - 3
            u = cu + 2 * lado
            for y in range(PEITORIL, alto + 1):
                m.set(u, G + y, v0 - 1, "stone_brick_wall")
            if lado != ruiu:
                m.set(u, G + alto + 1, v0 - 1, "stone_brick_slab", **{"minecraft:vertical_half": "bottom"})
    # cornija que separa as máscaras da arcada
    for u in range(-19, 20):
        m.set(u, G + PEITORIL - 1, v0 - 1, "stone_brick_slab", **{"minecraft:vertical_half": "top"})
    for u in (-18, -12, -6, 0, 6, 12, 18):      # contrafortes nas costas, para não ser uma tábua por trás
        h = 17 if u % 12 == 0 else 12
        for y in range(-G, h + 1):
            m.set(u, G + y, v1 + 1, pedra_muro(u, y, v1 + 1))
            if y <= h // 2:
                m.set(u, G + y, v1 + 2, pedra_muro(u, y, v1 + 2))
    for u in (-19, 19):                     # pilastras das pontas
        for y in range(PALCO_Y + 1, PEITORIL):
            m.set(u, G + y, PALCO_V, pedra_muro(u, y, 19))
    # vãos cegos escuros atrás, como nichos, sob o riso e a fúria
    for cu in (-13, 13):
        for u in range(cu - 1, cu + 2):
            for y in range(PALCO_Y + 1, PALCO_Y + (4 if u == cu else 3)):
                m.set(u, G + y, v0, "air")
                m.set(u, G + y, v0 + 1, "polished_blackstone_bricks")


def nicho(m):
    """o vão do meio, sob o choro: entra-se e vira-se para a esquerda da imagem; o baú não aparece do centro"""
    for u in (-1, 0, 1):
        for y in range(PALCO_Y + 1, PALCO_Y + (4 if u == 0 else 3)):
            for v in (20, 21):
                m.set(u, G + y, v, "air")
            m.set(u, G + y, 22, "polished_blackstone_bricks")
    for u in range(2, 6):
        for y in range(PALCO_Y + 1, PALCO_Y + 3):
            m.set(u, G + y, 21, "air")
    m.g.set(C - 4, G + PALCO_Y + 1, C + 21, "chest", **{"minecraft:cardinal_direction": "east"})
    m.bau = (4, G + PALCO_Y + 1, 21)
    m.set(5, G + PALCO_Y + 1, 21, "lantern", hanging=False)
    for u in (-2, 2):                       # ombreiras claras do vão
        for y in range(PALCO_Y + 1, PALCO_Y + 4):
            m.set(u, G + y, PALCO_V, "chiseled_stone_bricks" if y == PALCO_Y + 3 else "stone_brick_wall")
    for u in range(-2, 3):
        m.set(u, G + PALCO_Y + 4, PALCO_V, "stone_brick_slab", **{"minecraft:vertical_half": "bottom" if abs(u) == 2 else "top"})


def mascaras(m):
    """a profundidade 0 fica na face do muro (v 19); cada ponto de fundura avança um bloco para o centro"""
    for nome, cu, base in MASCARAS:
        linhas, fundura = DESENHO[nome]
        meia = len(linhas[0]) // 2
        acende = []
        # atrás e em volta da peça o muro fica fechado em pedra escura: nada de céu nas beiradas do rosto
        for u in range(cu - meia - 1, cu + meia + 2):
            for y in range(G + PEITORIL, G + base + len(linhas)):
                for v in MURO_V[0], MURO_V[0] + 1:
                    if m.vazio(u, y, v):
                        m.set(u, y, v, "deepslate_bricks")
        for i, linha in enumerate(linhas):
            y = G + base + len(linhas) - 1 - i
            for col, ch in enumerate(linha):
                if ch == ".":
                    continue
                u, d = cu - meia + col, int(fundura[i][col])
                for v in range(15, 19 - d):                 # nada na frente da peça
                    m.set(u, y, v, "air")
                for v in range(19 - d, 20):
                    m.set(u, y, v, MATERIAL.get(ch, "calcite"))
                if ch == "G":                               # à flor do rosto, visível também de baixo
                    m.set(u, y, 19 - d, APAGADA)
                    acende.append((u, y, 19 - d))
        m.mascaras[nome] = sorted(acende)


def panos(m):
    """estandartes vinho por baixo das bochechas, onde as máscaras afinam"""
    for u0, fundo, topo in ((-19, (7, 6), 12), (-7, (6, 8), 15), (6, (8, 6), 15), (18, (6, 8), 12)):
        for k, u in enumerate((u0, u0 + 1)):
            for y in range(fundo[k], topo + 1):
                if y == fundo[k] + 2 and ruido(u, y, 1.0, 91) > .55:
                    continue
                m.set(u, G + y, PALCO_V, "red_nether_brick" if y < fundo[k] + 2 or y == topo else "nether_wart_block")


BRASEIROS = (-102, -80, -58, -36, -16, 16, 36, 58, 80, 102)     # graus, na mureta


def braseiro(m, u, y, v):
    m.set(u, y, v, "campfire", extinguished=False, **{"minecraft:cardinal_direction": "north"})
    m.braseiros.append((u, y, v))


def luzeiros(m):
    """as luzes que se veem: braseiros na mureta em toda a volta do piso, postes sob os panos, fogo no palco"""
    for g in BRASEIROS:
        a = math.radians(g)
        for passo in (16.4, 16.8, 17.2):
            u, v = round(passo * math.sin(a)), round(-passo * math.cos(a))
            if zona(u, v) == "arquibancada" and math.hypot(u, v) >= R_ARQ:
                m.set(u, G + 2, v, "chiseled_tuff_bricks")
                braseiro(m, u, G + 3, v)
                break
    for u in (-18, -7, 7, 18):              # postes nos vãos, entre as máscaras
        for y in (4, 5):
            m.set(u, G + y, 18, "stone_brick_wall")
        m.set(u, G + 6, 18, "lantern", hanging=False)
    for u in (-13, -5, 5, 13):              # na beira do palco
        v = next(v for v in range(0, 20) if _palco(u, v))
        if abs(u) == 13:
            m.set(u, G + PALCO_Y, v, "chiseled_tuff_bricks")
            braseiro(m, u, G + PALCO_Y + 1, v)
        else:
            m.set(u, G + PALCO_Y + 1, v, "lantern", hanging=False)
    for u in (-1, 0, 1):                    # o assento do ator, ao pé do muro do palco
        m.set(u, G + 1, ASSENTO_V, "stone_brick_slab", **{"minecraft:vertical_half": "bottom"})
    for u in (-2, 2):                       # as duas lanternas que o iluminam
        m.set(u, G + PALCO_Y + 1, ASSENTO_V + 1, "lantern", hanging=False)
    for u in (-15, 15):                     # braseiros com fumaça
        m.set(u, G + PALCO_Y + 1, 12, "chiseled_tuff_bricks")
        m.set(u, G + PALCO_Y + 2, 12, "campfire", extinguished=False, **{"minecraft:cardinal_direction": "north"})


def entrada(m):
    """o arco solto na frente da arquibancada: vão de 5 x 7, pilares de 3, cornija e o topo partido"""
    frente, fundo = -32, -31
    pedra = lambda u, y: "mossy_stone_bricks" if patch(u, y, 3.5, 77) > .7 else "deepslate_bricks" if patch(u, y, 3, 79) > .45 else "polished_tuff"
    for v in (frente, fundo):
        for u in range(-5, 6):
            m.set(u, 0, v, "stone"); m.set(u, 1, v, "stone")
        for lado in (-1, 1):
            for k in (3, 4, 5):
                u = lado * k
                for y in range(1, 8):
                    if k == 4 and v == frente and 1 < y < 7:
                        m.set(u, G + y, v, "stone_brick_wall")          # o meio do pilar é recuado: duas colunetas
                    else:
                        m.set(u, G + y, v, "chiseled_stone_bricks" if y == 5 else pedra(u, y))
            # o arco: ombros em escada invertida
            m.set(lado * 2, G + 6, v, "stone_brick_stairs", weirdo_direction=1 if lado < 0 else 0, upside_down_bit=True)
            m.set(lado * 2, G + 7, v, pedra(lado * 2, 7))
            m.set(lado, G + 7, v, "stone_brick_stairs", weirdo_direction=1 if lado < 0 else 0, upside_down_bit=True)
        for u in range(-5, 6):
            m.set(u, G + 8, v, "chiseled_stone_bricks" if u == 0 else pedra(u, 8))
        for u in range(-6, 7):                                            # cornija em balanço, fina
            m.set(u, G + 9, v, "polished_andesite_slab", **{"minecraft:vertical_half": "top" if abs(u) == 6 else "bottom"})
    # o que sobrou do ático: inteiro à esquerda, partido à direita
    for u, h in zip(range(-5, 6), (2, 2, 1, 1, 1, 0, 0, 0, 1, 0, 0)):
        for k in range(h):
            for v in (frente, fundo) if k == 0 else (fundo,):
                m.set(u, G + 10 + k, v, pedra(u, 10 + k))
        if h:
            m.set(u, G + 9, fundo, pedra(u, 9))
        if h and u % 2:
            m.set(u, G + 10 + h, fundo, "stone_brick_slab", **{"minecraft:vertical_half": "bottom"})
    for u in (-4, 4):                       # as lanternas ao pé do arco
        m.set(u, 0, -33, "stone"); m.set(u, 1, -33, "stone")
        m.set(u, G, -33, "stone_bricks")
        m.set(u, G + 1, -33, "chiseled_stone_bricks")
        m.set(u, G + 2, -33, "lantern", hanging=False)


def ruina(m):
    """mato nas brechas e nas pontas, entulho baixo do lado de fora"""
    for u in range(-C, C + 1):
        for v in range(-C, C + 1):
            if zona(u, v) != "arquibancada":
                continue
            h, i = nivel(u, v), anel(u, v)
            if h >= 2 + i or i < 1 or (v < 0 and abs(u) < 14):
                continue
            k = patch(u, v, 3.4, 53)
            if k > .6:
                m.set(u, G + h + 1, v, "azalea_leaves" if patch(u, v, 3, 55) > .5 else "spruce_leaves")
                if k > .74:
                    m.set(u, G + h + 2, v, "spruce_leaves")
    for u in range(-C, C + 1):
        for v in range(-C, C + 1):
            d = math.hypot(u, v)
            if zona(u, v) != "fora" or not FORA <= d < FORA + 3 or (v < -18 and abs(u) < 9):
                continue
            if abs(u) <= 21 and 18 <= v <= 25:
                continue
            k = patch(u, v, 2.6, 57)
            if k > .72:
                m.set(u, 0, v, "stone"); m.set(u, 1, v, "stone")
                m.set(u, G, v, "mossy_cobblestone")
                if m.vazio(u, G + 1, v):
                    m.set(u, G + 1, v, "mossy_cobblestone" if k > .78 else "cobblestone")


def na_mascara(u, y, folga=0):
    """a peça e um bloco de respiro em volta: ali não entra hera"""
    return any(abs(u - cu) <= len(DESENHO[n][0][0]) // 2 + 1 + folga and base - 1 - folga <= y < base + len(DESENHO[n][0]) + 1 + folga
               for n, cu, base in MASCARAS)


def heras(m):
    """hera pendurada em massas: copa de folhas no alto e cortinas de cipó descendo"""
    r = random.Random(41)
    for cu, topo, queda, meia in ((-18, 23, 11, 2), (-8, 26, 8, 1), (8, 27, 11, 1), (18, 22, 12, 2)):
        for du in range(-meia - 1, meia + 2):
            u = cu + du
            alto = min(topo, max((y for y in range(PEITORIL - 1, 30) if not m.vazio(u, G + y, 20)), default=topo) + 1)
            n = int(queda * (1 - abs(du) / (meia + 2))) + r.randint(-1, 2)
            for k in range(max(1, n)):
                y = alto - k
                if na_mascara(u, y) or y <= PALCO_Y + 1:
                    break
                if not m.vazio(u, G + y, 19):
                    continue
                if k < 3 and abs(du) <= meia and not m.vazio(u, G + y, 20):
                    m.set(u, G + y, 19, "azalea_leaves" if (u + y) % 3 else "dark_oak_leaves")
                elif not m.vazio(u, G + y, 20):
                    m.set(u, G + y, 19, "vine", vine_direction_bits=1)     # presa ao bloco de +z
        for du in range(-meia, meia + 1):
            y = max((k for k in range(PEITORIL - 1, 30) if not m.vazio(cu + du, G + k, 20)), default=0)
            if y and y >= topo - 4:
                if du <= 0:
                    m.set(cu + du, G + y + 1, 20, "azalea_leaves")


def mata(m):
    """árvores plantadas em volta, para a floresta fechar a cena mesmo num bioma ralo"""
    r = random.Random(77)
    postas = []
    for _ in range(900):
        g, raio = r.uniform(-180, 180), r.uniform(FORA + 1.6, FORA + 3.6)
        u, v = round(raio * math.sin(math.radians(g))), round(-raio * math.cos(math.radians(g)))
        if (v < 0 and abs(u) < 12) or (abs(u) <= 23 and 15 <= v <= 25) or any(math.hypot(u - a, v - b) < 5.5 for a, b in postas):
            continue
        postas.append((u, v))
        escura = r.random() < .45
        tronco, folha = ("dark_oak_log", "dark_oak_leaves") if escura else ("spruce_log", "spruce_leaves")
        alt = r.randint(7, 10) if v < 0 else r.randint(10, 15)
        m.set(u, 0, v, "dirt"); m.set(u, 1, v, "dirt"); m.set(u, G, v, "podzol")
        for y in range(1, alt):
            m.set(u, G + y, v, tronco, pillar_axis="y")
        copa = ((-4, 2.4), (-3, 2.0), (-2, 2.6), (-1, 1.5), (0, 1.8), (1, 1.0), (2, .5)) if not escura else ((-3, 2.0), (-2, 3.0), (-1, 3.0), (0, 2.2), (1, 1.2))
        for dy, rf in copa:
            for du in range(-3, 4):
                for dv in range(-3, 4):
                    a, b = u + du, v + dv
                    if math.hypot(du, dv) <= rf and zona(a, b) == "fora" and FORA + .6 < math.hypot(a, b) <= PLANO and m.vazio(a, G + alt + dy, b):
                        m.set(a, G + alt + dy, b, folha)


@lru_cache(maxsize=None)
def mundo():
    m = Mundo()
    chao(m)
    arquibancada(m)
    borda_de_fora(m)
    palco(m)
    muro(m)
    nicho(m)
    panos(m)
    mascaras(m)
    luzeiros(m)
    entrada(m)
    ruina(m)
    heras(m)
    mata(m)
    finalizar(m.g)
    acende_o_chao(m)
    return m


# ====================================================================== caminho a pé
MOLE = ("air", "vine", None)


def faixa(n):
    """altura ocupada pelo bloco dentro da célula (0 = nada)"""
    if n in MOLE:
        return 0
    if n.endswith("_slab"):
        return .5
    if n.endswith(("_wall", "_fence")):
        return 1.5
    if n == "lantern":
        return .56
    if n == "campfire":
        return .44
    if n == "chest":
        return .87
    return 1


class Caminho:
    """busca a pé, com pulo: sobe até 1,25; desce o que for; salta vãos de até 4 blocos.
    Fora da grade é terreno plano na altura G."""

    def __init__(self, m, bloqueio=()):
        self.cols = {}
        for (x, y, z), (n, st) in m.g.b.items():
            n = n[10:] if n.startswith("minecraft:") else n
            st = dict(st)
            f = faixa(n)
            if not f:
                continue
            lo, hi = 0.0, f
            if n.endswith("_slab") and st.get("minecraft:vertical_half") == "top":
                lo, hi = .5, 1.0
            self.cols.setdefault((C - x, z - C), []).append((y + lo, y + hi, n))
        self.bloqueio = set(bloqueio)
        self.sup = {}
        self.cache = {}

    def ocupado(self, u, v):
        r = self.cache.get((u, v))
        if r is None:
            r = self.cols.get((u, v), [])
            # fora da obra (ou numa coluna que não desce ao chão) vale o terreno plano
            if not (self.dentro(u, v) and zona(u, v) != "fora") and not any(a < G + 1 for a, _, _ in r):
                r = r + [(0, G + 1, "terreno")]
            self.cache[u, v] = r
        return r

    @staticmethod
    def dentro(u, v):
        return abs(u) <= C and abs(v) <= C

    def livre(self, u, v, h0, h1):
        return not any(a < h1 - 1e-6 and b > h0 + 1e-6 for a, b, _ in self.ocupado(u, v))

    def superficies(self, u, v):
        s = self.sup.get((u, v))
        if s is None:
            s = self.sup[u, v] = sorted({b for _, b, _ in self.ocupado(u, v) if self.livre(u, v, b, b + 1.8)})
        return s

    def alcance(self, inicios):
        visto = set(inicios)
        self.pai = {}
        fila = list(visto)
        lim = C + 3
        passos = [(du, dv) for du in range(-4, 5) for dv in range(-4, 5) if 0 < math.hypot(du, dv) <= 4.01]
        while fila:
            u, v, h = fila.pop()
            for du, dv in passos:
                a, b = u + du, v + dv
                if abs(a) > lim or abs(b) > lim or (a, b) in self.bloqueio:
                    continue
                dist = abs(du) + abs(dv)
                teto = 1.25 if dist == 1 else 1.0
                for s in self.superficies(a, b):
                    if s - h > teto or (a, b, s) in visto:
                        continue
                    alto = max(h, s)
                    if dist == 1:
                        # subir pede folga sobre a cabeça; descer pede a passagem livre na altura de quem sai
                        if s > h and not self.livre(u, v, h + 1.8, s + 1.8):
                            continue
                        if s < h and not self.livre(a, b, h, h + 1.8):
                            continue
                    else:
                        # salto: tudo entre os dois pontos precisa estar abaixo dos pés no alto do pulo
                        pe = h + (1.25 if s > h else .6)
                        n = max(abs(du), abs(dv)) * 3
                        meio = {(round(u + du * i / n), round(v + dv * i / n)) for i in range(1, n)} - {(u, v), (a, b)}
                        if any(q in self.bloqueio or not self.livre(*q, max(alto, pe) + .001, max(alto, pe) + 1.8) for q in meio):
                            continue
                    visto.add((a, b, s))
                    self.pai[a, b, s] = (u, v, h)
                    fila.append((a, b, s))
        return visto


CENTRO = (0, 0, G + 1)
CERCADO = lambda u, v: math.hypot(u, v) < CHAO_R and v <= PALCO_V        # o piso da arena


def vao_da_entrada():
    """a fileira do vão, na borda do piso: é ali que a névoa fecha"""
    return [(u, v) for u in range(-ENTRADA_MEIA, ENTRADA_MEIA + 1) for v in range(-20, -15)]


def fora_de(alc):
    return [p for p in alc if math.hypot(p[0], p[1]) > FORA + 4]


def longe_inicios():
    lim = C + 3
    return [(u, v, G + 1) for u in range(-lim, lim + 1) for v in (-lim, lim)] + [(u, v, G + 1) for v in range(-lim, lim + 1) for u in (-lim, lim)]


# ====================================================================== luz
def opaco(n):
    return n not in MOLE and not (n.endswith(("_slab", "_stairs", "_wall", "_fence", "_leaves")) or n in ("lantern", "campfire", "chest"))


def grade_opaca(m):
    op = np.zeros((W, H, D), bool)
    for (x, y, z), (n, _) in m.g.b.items():
        if opaco(n[10:] if n.startswith("minecraft:") else n):
            op[C - x + C, y, z] = True
    return op


def espalha(op, fontes, luz):
    """soma as fontes [((u, y, v), força)] ao mapa de luz de bloco (índices u+C, y, v+C)"""
    for (u, y, v), e in fontes:
        sl = tuple(slice(max(0, c - e), c + e + 1) for c in (u + C, y, v + C))
        a = np.zeros((W, H, D), np.int8)[sl]
        a[u + C - sl[0].start, y - sl[1].start, v + C - sl[2].start] = e
        livre = ~op[sl]
        for _ in range(e - 1):
            viz = a.copy()
            for eixo in range(3):
                ida = [slice(None)] * 3
                volta = [slice(None)] * 3
                ida[eixo], volta[eixo] = slice(1, None), slice(None, -1)
                np.maximum(viz[tuple(ida)], a[tuple(volta)] - 1, out=viz[tuple(ida)])
                np.maximum(viz[tuple(volta)], a[tuple(ida)] - 1, out=viz[tuple(volta)])
            a = np.where(livre, viz, a)
        np.maximum(luz[sl], a, out=luz[sl])
    return luz


def fontes_visiveis(m):
    out = []
    for (x, y, z), (n, _) in m.g.b.items():
        if n in ("minecraft:lantern", "minecraft:campfire"):
            out.append(((C - x, y, z - C), 15))
    return out


def celulas(m, caminho):
    """células de ar onde alguém fica de pé: (alcançáveis da arena, todas as da obra)"""
    alc = caminho.alcance([CENTRO])
    dentro = {(u, int(math.floor(s + 1e-6)), v) for u, v, s in alc if math.hypot(u, v) <= FORA + 1 and v >= -30}
    todas = set()
    for u in range(-C, C + 1):
        for v in range(-C, C + 1):
            if zona(u, v) == "fora":
                continue
            for s in caminho.superficies(u, v):
                if s >= G + 1:
                    todas.add((u, int(math.floor(s + 1e-6)), v))
    ok = lambda p: m.ok(*p) and not opaco(m.get(*p))
    return {p for p in dentro if ok(p)}, {p for p in todas if ok(p)}


def acende_o_chao(m):
    """luz sem lâmpada: luar frio sobre a arena e reforço quente junto das lanternas, até o piso ter 7 ou mais"""
    cam = Caminho(m)
    piso, todas = celulas(m, cam)
    op = grade_opaca(m)
    luz = np.zeros((W, H, D), np.int8)
    espalha(op, fontes_visiveis(m), luz)
    # reforço colado em cada braseiro da volta, um passo para o lado do piso
    for u, y, v in m.braseiros:
        k = 1 - 1.3 / max(1.3, math.hypot(u, v))
        q = (round(u * k), y + 1, round(v * k))
        if m.vazio(*q):
            m.luzes.append((*q, 1))
            espalha(op, [(q, 15)], luz)
    m.reforco = len(m.luzes)
    # as máscaras apagadas também precisam ser lidas de noite
    m.luzes.append((0, G + 4, ASSENTO_V - 2, 1))        # o ator sentado: luz quente de frente e de cima
    espalha(op, [((0, G + 4, ASSENTO_V - 2), 13)], luz)
    for u in (-14, 0, 14):
        m.luzes.append((u, G + 14, 13, 0))
        espalha(op, [((u, G + 14, 13), 13)], luz)
    for alvo, minimo, fontes_y in ((piso, 7, (3, 4)), (todas, 1, (0, 1, 2))):
        alvo = sorted(alvo)
        T = np.array(alvo)
        idx = (T[:, 0] + C, T[:, 1], T[:, 2] + C)
        while True:
            escuras = T[luz[idx] < minimo]
            if not len(escuras):
                break
            # começa pela célula mais escura e mais longe do centro
            ln = luz[escuras[:, 0] + C, escuras[:, 1], escuras[:, 2] + C]
            u, y, v = (int(k) for k in escuras[np.lexsort((-np.hypot(escuras[:, 0], escuras[:, 2]), ln))[0]])
            cands = []
            for du in range(-5, 6):
                for dv in range(-5, 6):
                    for dy in fontes_y:
                        q = (u + du, y + dy, v + dv)
                        if m.ok(*q) and m.vazio(*q) and not (q[1] <= G + 2 and CERCADO(q[0], q[2])) and 15 - (abs(du) + dy + abs(dv)) >= minimo:
                            cands.append(q)
            if cands:
                d = np.abs(np.array(cands)[:, None, :] - escuras[None]).sum(2)
                melhor = cands[int((d <= 15 - minimo).sum(1).argmax())]
            else:
                melhor = (u, y, v)
            def poe(q):
                m.luzes.append((*q, 0 if math.hypot(q[0], q[2]) < 12 else 1))
                espalha(op, [(q, 15)], luz)
            poe(melhor)
            if luz[u + C, y, v + C] < minimo:          # parede no meio: acende na própria célula
                if m.vazio(u, y, v) and melhor != (u, y, v):
                    poe((u, y, v))
                if luz[u + C, y, v + C] < minimo:
                    keep = ~((T == (u, y, v)).all(1))
                    T, idx = T[keep], tuple(i[keep] for i in idx)
            if len(m.luzes) % 25 == 0:
                print(f"  luzes: {len(m.luzes)}, escuras: {len(escuras)}", flush=True)
            if len(m.luzes) > 600:
                raise SystemExit("luz demais")
    m.luz = {p: int(luz[p[0] + C, p[1], p[2] + C]) for p in piso | todas}
    m.luz_de = lambda p: int(luz[p[0] + C, p[1], p[2] + C])


# ====================================================================== checagens
def checar(m):
    erros = 0

    def diz(rotulo, ruins):
        nonlocal erros
        print(f"{rotulo}: {len(ruins)}", list(ruins)[:6] if ruins else "")
        erros += len(ruins)

    g = m.g.b
    cheios = {p for p, (n, _) in g.items() if n != AIR}
    visto = {p for p in cheios if p[1] == 0}
    fila = list(visto)
    while fila:
        x, y, z = fila.pop()
        for q in ((x + 1, y, z), (x - 1, y, z), (x, y + 1, z), (x, y - 1, z), (x, y, z + 1), (x, y, z - 1)):
            if q in cheios and q not in visto:
                visto.add(q)
                fila.append(q)
    diz("blocos soltos", sorted((C - x, y, z - C, g[x, y, z][0][10:]) for x, y, z in cheios - visto if g[x, y, z][0] != "minecraft:vine"))
    erros += checar_peca(type("P", (), {"b": {}, "soltos": set(), "marcos": [], "get": lambda *a: None, "name": "x"})())
    r14 = [(u, v) for u in range(-15, 16) for v in range(-15, 16) if math.hypot(u, v) <= RAIO]
    assento = lambda u, y, v: y == G + 1 and v == ASSENTO_V and abs(u) <= 1 and m.get(u, y, v).endswith("_slab")
    diz(f"piso livre até o raio {RAIO} (só o assento, meia laje): ocupados",
        [(u, y, v, m.get(u, y, v)) for u, v in r14 for y in range(G + 1, G + 8) if not m.vazio(u, y, v) and not assento(u, y, v)])
    diz("assento: frente e altura livres", [(u, y, v) for u in (-1, 0, 1) for v in range(ASSENTO_V - 3, ASSENTO_V + 1)
                                           for y in range(G + (2 if v == ASSENTO_V else 1), G + 5) if not m.vazio(u, y, v)])
    diz("assento sem luz quente (< 9)", [p for p in ((0, G + 2, ASSENTO_V), (0, G + 3, ASSENTO_V)) if m.luz.get(p, m.luz_de(p)) < 9])
    diz("piso sem chão", [(u, v) for u, v in r14 if m.vazio(u, G, v)])

    aberto = Caminho(m)
    a = aberto.alcance([CENTRO])
    diz("aberto: do centro não sai", [] if fora_de(a) else ["preso"])
    b = aberto.alcance(longe_inicios())
    diz("aberto: de fora não chega ao centro", [] if CENTRO in b else ["sem caminho"])
    fechado = Caminho(m, vao_da_entrada())
    a = fechado.alcance([CENTRO])
    if fora_de(a):                                   # mostra por onde vazou
        p, rota = min(fora_de(a), key=lambda p: math.hypot(p[0], p[1])), []
        while p in fechado.pai:
            rota.append(p)
            p = fechado.pai[p]
        print("rota de fuga (u, v, altura):", [(u, v, round(h - G, 2)) for u, v, h in rota[::-1]][-30:])
    diz("vão fechado: do centro sai", sorted(fora_de(a))[:8])
    b = fechado.alcance(longe_inicios())
    diz("vão fechado: de fora entra", sorted(p for p in b if CERCADO(p[0], p[1]))[:8])
    a = aberto.alcance([CENTRO])
    u, y, v = m.bau
    diz("baú fora de alcance", [] if (u - 1, v, float(y)) in a else ["bau"])
    diz("baú tampado", [] if m.vazio(u, y + 1, v) else ["bau"])
    diz("baú visível do centro", [] if any(not m.vazio(k, y, 20) for k in (u, u - 1)) else ["à vista"])

    piso, todas = celulas(m, aberto)
    diz("piso alcançável com luz < 7", sorted(p for p in piso if m.luz.get(p, 0) < 7))
    diz("célula da obra sem luz nenhuma (nasceria monstro)", sorted(p for p in todas if m.luz.get(p, 0) < 1))
    for nome, lista in m.mascaras.items():
        ys = [G + base for n, _, base in MASCARAS if n == nome][0]
        alt = len(DESENHO[nome][0])
        print(f"máscara {nome}: {len(DESENHO[nome][0][0])} x {alt}, de {ys - G} a {ys - G + alt - 1} acima do chão, {len(lista)} blocos que acendem")
        diz(f"máscara {nome}: vão tapado", [p for p in lista if not all(m.vazio(p[0], p[1], v) for v in range(15, p[2]))])
    fora = [p for p in g if math.hypot(C - p[0], p[2] - C) > PLANO]
    diz("blocos além do raio plano", fora)
    n = len({(x, z) for x, y, z in cheios if y > G + 1 and math.hypot(x - C, z - C) <= RAIO})
    diz("algo acima do piso dentro da arena", ["x"] * n)
    print(f"braseiros: {len(m.braseiros)} | luzes sem lâmpada: {len(m.luzes)} ({m.reforco} coladas nos braseiros, "
          f"{sum(1 for u, y, v, c in m.luzes if c == 0 and math.hypot(u, v) < 12)} de luar sobre o piso)")
    return erros


# ====================================================================== peças e dados
PASSO = 32


@lru_cache(maxsize=None)
def pecas():
    g = mundo().g.b
    baldes = {}
    for p in g:
        baldes.setdefault(tuple(k // PASSO for k in p), []).append(p)
    out = []
    for (i, j, k), cs in sorted(baldes.items()):
        lo = [min(c[a] for c in cs) for a in range(3)]
        hi = [max(c[a] for c in cs) for a in range(3)]
        b = Build(f"anfiteatro_{i}_{j}_{k}", *(hi[a] - lo[a] + 1 for a in range(3)))
        for c in cs:
            b.b[tuple(c[a] - lo[a] for a in range(3))] = g[c]
        out.append((b, lo))
    return out


def local(u, y, v):
    return {"dx": -u, "dy": y - (G + 1), "dz": v}


def dados():
    m = mundo()
    return {
        "raio": RAIO, "plano": PLANO, "altura": H,
        "chefe": local(0, G + 1, ASSENTO_V - 3),
        # sentado, o quadril fica a meio bloco do chão; vira = rotação y (180 = olhando a entrada, -z)
        "assento": {"dx": 0, "dy": 0.5, "dz": ASSENTO_V, "vira": 180},
        "entrada": {"de": local(ENTRADA_MEIA, G + 1, -16), "ate": local(-ENTRADA_MEIA, G + 4, -16)},
        "chegada": local(0, G + 1, -33),
        "mascaras": {n: [local(*p) for p in m.mascaras[n]] for n in ("riso", "choro", "furia")},
        "bau": local(*m.bau),
        "arco": local(0, G + 1, -31),
        # o que se vê aceso (lanternas e braseiros): se cair, o sim acusa
        "fontes": sorted([local(*p) for p, _ in fontes_visiveis(m)], key=lambda p: (p["dx"], p["dy"], p["dz"])),
        "luzes": [[-u, y - (G + 1), v, cor] for u, y, v, cor in m.luzes],
        "pecas": [{"id": b.name, "dx": lo[0] - C, "dy": lo[1] - (G + 1), "dz": lo[2] - C, "tam": list(b.size)} for b, lo in pecas()],
    }


def exportar():
    m = mundo()
    for velho in (ROOT / "addon/BP/structures/fendas").glob("anfiteatro_*.mcstructure"):
        velho.unlink()
    for b, _ in pecas():
        assert max(b.size) <= PASSO, b.size
        b.save(ROOT / f"addon/BP/structures/fendas/{b.name}.mcstructure")
    d = dados()
    (ROOT / "addon/src/world/anfiteatro_dados.ts").write_text(
        "// GERADO por art/vilas/anfiteatro.py: não editar à mão.\n"
        "/** posição local: dx e dz em blocos a partir do centro da arena; dy = 0 para quem está de pé nele */\n"
        "export interface Local { dx: number; dy: number; dz: number }\n"
        "export const ANFITEATRO: { raio: number; plano: number; altura: number; chefe: Local; assento: Local & { vira: number }; entrada: { de: Local; ate: Local }; chegada: Local; "
        "mascaras: { riso: Local[]; choro: Local[]; furia: Local[] }; bau: Local; arco: Local; fontes: Local[]; luzes: number[][]; "
        "pecas: (Local & { id: string; tam: number[] })[] } = "
        + json.dumps(d, separators=(",", ":")) + ";\n")
    erros = checar(m)
    cont = sum(1 for n, _ in m.g.b.values() if n != AIR)
    tam = sum((ROOT / f"addon/BP/structures/fendas/{b.name}.mcstructure").stat().st_size for b, _ in pecas())
    print(f"peças: {len(pecas())} ({tam / 1e6:.2f} MB) | blocos: {cont} | ar explícito: {len(m.g.b) - cont}")
    print("RESULTADO:", "OK" if not erros else f"{erros} ERRO(S)")
    return erros


if __name__ == "__main__":
    T0 = time.time()
    mundo()
    print(f"mundo montado em {time.time() - T0:.0f} s")
    sys.exit(1 if exportar() else 0)
