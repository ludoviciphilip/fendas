"""O laboratório alquímico em ruínas, arena do chefe Experimento.

Uma grade só, fatiada em peças de até 32x32x32 (laboratorio_<i>_<j>_<k>).
Desenho em (u, y, v): u = esquerda->direita da concept, v = frente->fundo;
y = G é o chão natural e o piso da arena. No arquivo: x = W-1-u, z = v.

Gera: peças .mcstructure, laboratorio_layout.json e laboratorio_marcos.json.
    /usr/bin/python3 art/vilas/laboratorio.py          # exporta e confere
    /usr/bin/python3 art/vilas/laboratorio_previas.py  # folhas de revisão
"""
import json, math, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from estr_comum import VIL, AIR
import alq_comum as A

W, D, H = 70, 68, 45
G = 6                           # chão natural e piso da arena (quem está de pé fica em G+1)
P = G + 8                       # passarelas, térreo do prédio e da casinha
CX, CZ = 35, 34
NOME = "laboratorio"

# piso livre 31x31; em volta, um aro de cobre marca a borda
AU0, AU1, AV0, AV1 = 20, 50, 9, 39
ACU, ACV = 35, 24
BOCA = (33, 37)                 # u da boca na borda da frente (v 5..7)
TU, TV, TR = 35, 49, 7.3        # tanque
TOPO_TANQUE = G + 25

ROCHA = {"deepslate": 34, "cobbled_deepslate": 26, "blackstone": 22, "tuff": 18}
ROCHA_ESC = {"deepslate": 45, "blackstone": 35, "cobbled_deepslate": 20}
PAREDE = {"deepslate_bricks": 46, "cracked_deepslate_bricks": 16, "cobbled_deepslate": 18, "tuff_bricks": 20}
ARDOSIA = [("deepslate_tile_stairs", "deepslate_tiles", 70), ("deepslate_brick_stairs", "deepslate_bricks", 18),
           ("polished_blackstone_brick_stairs", "polished_blackstone_bricks", 12)]
TIJOLO = {"nether_brick": 55, "red_nether_brick": 22, "brick_block": 13, "mud_bricks": 10}
COBRE = "waxed_weathered_cut_copper"
COBRE2 = "waxed_exposed_cut_copper"
OXI = "waxed_oxidized_copper"
CERCA = "mangrove_fence"
VIDRO_TANQUE = "light_blue_stained_glass"

# poças: elemento, vidro, luz embaixo, centro, raios
POCAS = [("neutro", "lime_stained_glass", "verdant_froglight", (26.5, 12.5), (5.6, 5.0)),
         ("fogo", "orange_stained_glass", "shroomlight", (47.5, 12.0), (5.4, 4.6)),
         ("gelo", "light_blue_stained_glass", "sea_lantern", (22.0, 36.5), (4.4, 4.8)),
         ("raio", "yellow_stained_glass", "ochre_froglight", (48.5, 35.5), (4.4, 5.4))]
# cristais: elemento -> (miolo, casca, ponta)
CRISTAL = {"fogo": ("red_concrete", "red_concrete", "red_stained_glass"),
           "gelo": ("sea_lantern", "light_blue_concrete", "light_blue_stained_glass"),
           "raio": ("ochre_froglight", "yellow_concrete", "yellow_stained_glass"),
           "arcano": ("pearlescent_froglight", "amethyst_block", "purple_stained_glass")}


class Lab(A.Grade):
    def __init__(self):
        super().__init__(NOME, W, H, D, 1543)
        self.m = {"cristais": [], "pocas": [], "fumaca": [], "luzes": [], "coberturas": []}

    def cai(self, u0, v0, y0, u1, v1, y1, b):
        for u in range(u0, u1 + 1):
            for y in range(y0, y1 + 1):
                for v in range(v0, v1 + 1):
                    self.set(u, y, v, b)

    def limpa(self, u0, y0, v0, u1, y1, v1):
        for u in range(u0, u1 + 1):
            for y in range(y0, y1 + 1):
                for v in range(v0, v1 + 1):
                    self.set(u, y, v, "air")

    def vela(self, u, y, v, n=2):
        self.set(u, y, v, "candle", candles=n, lit=True)

    def frascos(self, u, y, v):
        self.set(u, y, v, "brewing_stand", brewing_stand_slot_a_bit=True, brewing_stand_slot_b_bit=True,
                 brewing_stand_slot_c_bit=self.r.random() < .5)

    def barril(self, u, y, v, face=1):
        self.set(u, y, v, "barrel", facing_direction=face, open_bit=False)

    def cano(self, a, b, tipo="waxed_oxidized_lightning_rod"):
        """cano fino reto entre dois pontos alinhados"""
        eixo = next(i for i in range(3) if a[i] != b[i]) if a != b else 1
        face = {0: 4, 1: 1, 2: 3}[eixo]
        for k in range(min(a[eixo], b[eixo]), max(a[eixo], b[eixo]) + 1):
            p = list(a)
            p[eixo] = k
            self.set(*p, tipo, facing_direction=face, powered_bit=False)

    def junta(self, *ps):
        for p in ps:
            self.set(*p, "waxed_oxidized_chiseled_copper")

    def topo_de(self, u, v, ate=H - 1):
        for y in range(ate, -1, -1):
            if not self.vazio(u, y, v):
                return y
        return -1


# ====================================================================== terreno
def dentro_base(u, v, y=G):
    if not (0 <= u < W and 0 <= v < D):
        return False
    q = (abs(u - 34.5) / 35.0) ** 4 + (abs(v - 33.5) / 34.2) ** 4
    return q - (A.ruido(u, v, 3.5, 5) - .5) * .24 - (G - y) * .045 <= 1.0


def na_arena(u, v):
    return 19 <= u <= 51 and 8 <= v <= 40


def no_tanque(u, v, folga=0.0):
    return math.hypot(u - TU, v - TV) <= TR + folga


def altura(u, v):
    """topo da rocha em cada coluna"""
    n = A.ruido(u, v, 2.6, 11)
    n2 = A.ruido(u, v, 5.5, 12)
    if na_arena(u, v):
        return G
    h = G
    # bordas laterais: paredão liso por dentro, a passarela corre em cima
    if 14 <= u <= 18 and 5 <= v <= 41 or 52 <= u <= 56 and 5 <= v <= 41:
        h = P - 1
    elif (u in (12, 13) and 6 <= v <= 40):
        h = G + 3 + int(n * 4)
    elif (u in (10, 11) and 8 <= v <= 38):
        h = G + 1 + int(n * 3)
    elif 4 <= u <= 9 and 20 <= v <= 40:                       # o monte dos cristais, à esquerda
        h = G + int(max(0, 8 - math.hypot(u - 7, (v - 32) * .6)) * (.7 + n * .6))
    # borda da frente: baixa, para ver as poças
    if 19 <= u <= 51 and 5 <= v <= 7:
        h = G if BOCA[0] <= u <= BOCA[1] else G + 3 + (1 if n > .62 else 0)
    # serra do centro, na frente: fecha o vestíbulo da boca
    if 16 <= u <= 44 and v <= 1:
        pico = max(0, 1 - abs(u - 35) / 11)
        h = G + 3 + int(pico * 7.5 + n * 2) - (2 if v == 0 else 0)
    if 40 <= u <= 43 and 2 <= v <= 4:
        h = G + 3 + int(n * 2.5)
    if 16 <= u <= 18 and 2 <= v <= 4:
        h = P - 1
    # flancos do tanque e prédio
    if (19 <= u <= 27 or 43 <= u <= 56) and v == 41:
        h = P - 1
    if 28 <= u <= 42 and 41 <= v <= 46 and not no_tanque(u, v, .6):
        d = abs(u - TU)
        h = G if d <= 3 else G + 4 + int(n * 2) + (1 if d >= 6 else 0)
    if 3 <= u <= 27 and 42 <= v <= 58 and not no_tanque(u, v, .6):
        h = max(h, P - 1)
    # monte das chaminés
    if 43 <= u <= 64 and 42 <= v <= 58 and not no_tanque(u, v, .6):
        h = max(h, P - 1 + int(max(0, v - 45) * .45 + n * 2 - max(0, u - 58) * .7))
        if v <= 43 and u <= 51:
            h = G + 4 + int(n * 2)
    # pedestal da casinha
    if 55 <= u <= 69 and 14 <= v <= 35:
        d = max(max(57 - u, u - 68, 0), max(16 - v, v - 33, 0))
        h = max(h, P - 1 - int(d * 3 + (n * 2 if d else 0)))
    # o morro escuro atrás, mais alto à esquerda
    if v >= 53 and not no_tanque(u, v, 1.5):
        t = min(1.0, (v - 52) / 10.0)
        if v > 60:
            t = max(.12, 1.0 - (v - 60) * .12 - (n - .5) * .3)
        alto = 37 - abs(u - 14) * .42 + (n2 - .5) * 9 + (n - .5) * 3
        hm = G + int(t * max(6, alto))
        if not (3 <= u <= 27 and v <= 58):
            h = max(h, hm)
    return min(h, H - 2)


def terreno(c):
    for u in range(W):
        for v in range(D):
            h = altura(u, v)
            for y in range(h + 1):
                if y <= G and not dentro_base(u, v, y):
                    continue
                if y > G and not dentro_base(u, v):
                    continue
                estrato = A.ruido(u + y * 2, v - y, 4.0, 7)
                if y == h and h == G:
                    t = A.ruido(u, v, 3.0, 2)
                    b = "coarse_dirt" if t < .34 else "blackstone" if t < .6 else "tuff" if t < .76 else "cobbled_deepslate"
                elif estrato > .72:
                    b = "tuff"
                elif estrato < .28:
                    b = "blackstone"
                else:
                    b = "deepslate" if (y + int(estrato * 6)) % 4 == 0 else "cobbled_deepslate"
                c.set(u, y, v, b)
    # beiradas quebradas no alto do morro
    for u in range(W):
        for v in range(50, D):
            h = altura(u, v)
            if h > G + 6 and c.r.random() < .16 and c.get(u, h, v) and not (3 <= u <= 27 and v <= 58) and not no_tanque(u, v, 2):
                c.slab(u, h + 1, v, "cobbled_deepslate_slab" if c.r.random() < .6 else "blackstone_slab")


def arena(c):
    for u in range(19, 52):
        for v in range(8, 41):
            aro = u in (19, 51) or v in (8, 40)
            if aro:
                b = COBRE2 if (u + v) % 5 else "waxed_chiseled_copper"
            else:
                t = A.ruido(u, v, 3.0, 31)
                d = max(abs(u - ACU), abs(v - ACV))
                b = "polished_blackstone_bricks" if d in (15, 14) else \
                    "cracked_deepslate_tiles" if t > .66 else "polished_deepslate" if t < .28 else "deepslate_tiles"
            c.set(u, G, v, b)
    for u in range(BOCA[0], BOCA[1] + 1):                       # soleira da boca e apron do tanque
        for v in range(2, 8):
            c.set(u, G, v, "polished_blackstone_bricks")
    for u in range(32, 39):
        c.set(u, G, 41, "polished_blackstone_bricks")


def pocas(c):
    for elemento, vidro, luz, (cu, cv), (ru, rv) in POCAS:
        cel = []
        for u in range(19, 52):
            for v in range(8, 41):
                q = ((u - cu) / ru) ** 2 + ((v - cv) / rv) ** 2
                if q + (A.ruido(u, v, 2.0, 41) - .5) * .7 <= 1.0:
                    c.set(u, G, v, vidro)
                    c.set(u, G - 1, v, luz)
                    cel.append((u, G, v))
        c.m["pocas"].append(dict(elemento=elemento, bloco=vidro, luz=luz, celulas=cel))


def coberturas(c):
    def marca(u0, v0, u1, v1, alt):
        c.m["coberturas"].append(((u0, G + 1, v0), (u1, G + alt, v1)))
    # gomo de chaminé tombado (2 de altura)
    for u in range(24, 28):
        for v in (19, 20):
            c.set(u, G + 1, v, TIJOLO)
            if u < 26:
                c.set(u, G + 2, v, TIJOLO)
    marca(24, 19, 27, 20, 2)
    # caco do tanque de cobre (3)
    for y in (1, 2, 3):
        c.set(45, G + y, 19, COBRE if y < 3 else "waxed_chiseled_copper")
        if y < 3:
            c.set(45, G + y, 20, COBRE)
            c.set(46, G + y, 19, OXI)
    c.set(46, G + 1, 20, OXI)
    marca(45, 19, 46, 20, 3)
    # bloco de parede caído (2)
    for u in (24, 25):
        for v in (29, 30, 31):
            c.set(u, G + 1, v, PAREDE)
    c.set(24, G + 2, 30, PAREDE)
    c.set(24, G + 2, 31, PAREDE)
    marca(24, 29, 25, 31, 2)
    # toco de pilar com entulho (3)
    for y in (1, 2, 3):
        c.set(45, G + y, 30, "polished_blackstone_bricks")
    c.set(46, G + 1, 30, "blackstone")
    c.set(45, G + 1, 31, "cobbled_deepslate")
    marca(45, 30, 46, 31, 3)


# ====================================================================== passarelas e escadas
def deck(c, u, v):
    t = A.ruido(u, v, 2.0, 51)
    c.set(u, P, v, "waxed_cut_copper" if t < .38 else COBRE2 if t < .66 else "mangrove_planks" if t < .9 else COBRE)
    for y in (P + 1, P + 2, P + 3):
        c.set(u, y, v, "air")


def trilho(c, u, v):
    c.set(u, P + 1, v, CERCA)
    if (u * 3 + v) % 23 == 0:
        c.set(u, P + 2, v, CERCA)
        c.set(u, P + 3, v, "lantern", hanging=False)


def passarelas(c):
    cel = set()
    faixa = lambda u0, u1, v0, v1: cel.update((u, v) for u in range(u0, u1 + 1) for v in range(v0, v1 + 1))
    faixa(16, 18, 4, 41)          # esquerda
    faixa(52, 54, 11, 41)         # direita
    faixa(19, 22, 4, 7)           # frente: o que sobrou da ponte, um mirante
    faixa(16, 20, 2, 4)           # patamar da descida
    faixa(15, 31, 38, 40)         # fundo, diante do tanque
    faixa(29, 45, 38, 40)
    faixa(43, 55, 37, 39)
    faixa(49, 55, 9, 12)          # ponta partida do outro lado
    faixa(5, 27, 41, 42)          # alpendre do prédio
    faixa(55, 60, 11, 13)         # patamar da chegada
    faixa(54, 56, 22, 27)         # porta da casinha
    for u, v in sorted(cel):
        deck(c, u, v)
    for u, v in sorted(cel):
        fora = [(a, b) for a, b in ((u + 1, v), (u - 1, v), (u, v + 1), (u, v - 1)) if (a, b) not in cel]
        if not fora:
            continue
        aberto = (19 <= u <= 20 and v <= 3) or (58 <= u <= 60 and v == 11) or (u == 56 and 23 <= v <= 26) \
            or (20 <= u <= 22 and v >= 41) or (9 <= u <= 11 and v >= 41) or (u == 21 and v in (2, 3))
        if not aberto:
            trilho(c, u, v)
    for u, v in ((23, 5), (24, 5), (48, 10), (47, 10)):         # tábuas penduradas da ponte caída
        c.slab(u, P, v, "mangrove_slab", cima=True)
    # viga de cobre sob a beira e pés
    for u in range(19, 52):
        for v in (38,):
            c.slab(u, P - 1, v, "waxed_exposed_cut_copper_slab", cima=True)
    for u, v in ((20, 7), (51, 10)):
        for y in range(G + 1, P):
            if c.vazio(u, y, v) or y > altura(u, v):
                c.set(u, y, v, "mangrove_log", pillar_axis="y")
    for u in (28, 42):
        for y in range(G + 1, P):
            c.set(u, y, 40, "mangrove_log", pillar_axis="y")
    # mãos-francesas
    for u in (20,):
        c.stair(u, P - 2, 7, "waxed_exposed_cut_copper_stairs", "+u" if u % 2 else "-u", cima=True)


def escadas(c):
    # chegada: sobe do chão natural, à direita
    for k in range(8):
        v = 3 + k
        for u in (58, 59, 60):
            for y in range(G, G + 1 + k):
                c.set(u, y, v, ROCHA)
            c.stair(u, G + 1 + k, v, "polished_blackstone_brick_stairs", "+v")
            for y in range(G + 2 + k, G + 5 + k):
                c.set(u, y, v, "air")
        for u in (57, 61):
            for y in range(G, G + 2 + k):
                c.set(u, y, v, ROCHA_ESC)
            c.set(u, G + 2 + k, v, CERCA)
    for u in (57, 61):
        c.set(u, G + 2, 2, "polished_blackstone_brick_wall")
        c.set(u, G + 1, 2, "polished_blackstone_bricks")
        c.set(u, G + 3, 2, "lantern", hanging=False)
    for u in (58, 59, 60):
        c.set(u, G, 2, "polished_blackstone_bricks")
        for v in (0, 1):
            c.set(u, G, v, "polished_blackstone_bricks")
    # descida: do patamar da esquerda até o vestíbulo, atrás da serra
    for k in range(7):
        u, y = 21 + k, P - 1 - k
        for v in (2, 3):
            for q in range(G, y):
                c.set(u, q, v, ROCHA)
            c.stair(u, y, v, "polished_blackstone_brick_stairs", "-u")
            for q in range(y + 1, y + 5):
                c.set(u, q, v, "air")
        for q in range(G, min(P + 1, y + 3) + 1):                # parapeito do lado da arena
            c.set(u, q, 4, ROCHA_ESC)
        for q in range(G, y + 4):                                # e o lado de fora
            c.set(u, q, 1, ROCHA_ESC)
    for u in range(28, 40):
        for v in (2, 3, 4):
            c.set(u, G, v, "polished_blackstone_bricks")
            for y in range(G + 1, G + 6):
                c.set(u, y, v, "air")
    for u in (28, 29, 30, 31, 32, 38, 39):                       # v=4 liga o parapeito à borda
        for y in range(G + 1, G + 4):
            if u not in BOCA:
                c.set(u, y, 4, ROCHA_ESC)
    for u in range(BOCA[0], BOCA[1] + 1):
        c.limpa(u, G + 1, 4, u, G + 5, 7)
    for u in list(range(21, 33)) + [38, 39]:
        t = c.topo_de(u, 4, P)
        c.set(u, t + 1, 4, CERCA)
    # a serra da frente: um morrote por cima do vestíbulo, a boca vira um túnel
    for u in range(28, 45):
        for v in range(0, 5):
            pico = max(0.0, 1 - abs(u - 35.5) / 9.5 - abs(v - 2) * .09)
            topo = G + 6 + int(pico * 6 + A.ruido(u, v, 1.8, 81) * 2.2 - .6)
            if v >= 2 and not 40 <= u <= 43:
                base = G + 6 if u >= 30 else topo + 1
            else:
                base = c.topo_de(u, v, P) + 1
            for y in range(base, topo + 1):
                c.set(u, y, v, ROCHA)
    c.lanterna(35, G + 5, 3, True, "soul_lantern")
    # cerca na crista das bordas baixas: quem desce não pula por cima para a arena
    for u, v in [(u, 5) for u in range(19, 44) if not BOCA[0] - 1 <= u <= BOCA[1] + 1] + [(u, v) for u in (40, 41) for v in (2, 3, 4)]:
        t = c.topo_de(u, v, P - 2)
        c.set(u, t + 1, v, CERCA)
    # moldura da boca
    for u in (BOCA[0] - 1, BOCA[1] + 1):
        for v in (5, 6, 7):
            for y in range(G + 1, G + 5):
                c.set(u, y, v, "polished_blackstone_bricks")
        c.set(u, G + 5, 6, "waxed_chiseled_copper")
        c.set(u, G + 6, 6, "soul_lantern", hanging=False)
    c.set(30, G + 3, 3, "soul_lantern", hanging=False)
    c.set(30, G + 1, 3, "polished_blackstone_bricks")
    c.set(30, G + 2, 3, "polished_blackstone_brick_wall")


# ====================================================================== tanque
def tanque(c):
    def anel(r0, r1):
        return [(u, v) for u in range(TU - 9, TU + 10) for v in range(TV - 9, TV + 10) if r0 < math.hypot(u - TU, v - TV) <= r1]
    casca = anel(TR - 1.05, TR)
    miolo = anel(-1, TR - 1.05)
    for u, v in miolo + casca:
        for y in range(G + 1, TOPO_TANQUE + 4):
            c.set(u, y, v, "air")
    for u, v in miolo:
        t = A.ruido(u, v, 2.5, 61)
        c.set(u, G, v, "waxed_oxidized_cut_copper" if t > .62 else "polished_blackstone_bricks" if t > .3 else "lime_stained_glass")
        if c.get(u, G, v) == "lime_stained_glass":
            c.set(u, G - 1, v, "verdant_froglight")

    def brecha(u, y, v):
        if v > TV - 3:
            return False
        h = y - G
        meia = 2.6 if h <= 6 else {7: 2.0, 8: 1.4, 9: 2.2, 10: 3.2, 11: 4.2, 12: 4.6, 13: 5.0, 14: 4.2, 15: 4.6,
                                  16: 5.0, 17: 4.2, 18: 3.0, 19: 1.6}.get(h, -1)
        return abs(u - TU) <= meia + (.8 if h > 7 and A.ruido(u * 3, y * 3, 2, 62) > .6 else 0)

    for u, v in casca:
        ang = math.atan2(v - TV, u - TU)
        quebra = TOPO_TANQUE - int(max(0, A.ruido(ang * 9, 3, 2.0, 63) - .5) * 8)
        for y in range(G + 1, TOPO_TANQUE + 1):
            if brecha(u, y, v):
                continue
            h = y - G
            if h in (1, 2):
                b = OXI if h == 1 else COBRE2
            elif y in (TOPO_TANQUE - 2, G + 7) and v > TV - 3:
                b = COBRE2
            elif y == TOPO_TANQUE:
                b = COBRE2 if y <= quebra else None
            elif y > quebra:
                b = None
            elif v > TV + 1 and h <= 17 + int(A.ruido(u, 1, 2, 65) * 5):
                b = "polished_blackstone_bricks"
            else:
                borda = v < TV - 2 and any(brecha(u + a, y + q, v) for a, q in ((1, 0), (-1, 0), (0, 1), (0, -1)))
                b = "white_stained_glass" if borda or (abs(u - TU) == 5 and v < TV) else "glass" if (y + u) % 9 == 0 else VIDRO_TANQUE
            if b:
                c.set(u, y, v, b)
        # montantes de cobre
        if (abs(u - TU), abs(v - TV)) in ((7, 0), (0, 7), (5, 5), (6, 4), (4, 6)) and v >= TV - 3:
            for y in range(G + 1, TOPO_TANQUE + 1):
                c.set(u, y, v, COBRE2)
    # beirada de cima (aro mais largo, partido na frente)
    for u, v in anel(TR, TR + .9):
        if abs(u - TU) > 4 or v > TV:
            c.slab(u, TOPO_TANQUE - 2, v, "waxed_exposed_cut_copper_slab", cima=True)
    # borda viva da brecha: cobre nas quinas de baixo
    for u in (TU - 3, TU + 3):
        for y in range(G + 1, G + 7):
            for v in range(TV - 8, TV - 2):
                if math.hypot(u - TU, v - TV) <= TR and math.hypot(u - TU, v - TV) > TR - 1.05:
                    c.set(u, y, v, COBRE2 if y % 3 else OXI)
    # cacos no chão de dentro e a mesa de contenção partida
    for u, v in ((31, 52), (32, 53), (39, 52), (38, 54), (35, 55)):
        c.set(u, G + 1, v, "waxed_oxidized_copper")
    c.set(35, G + 2, 55, "waxed_oxidized_copper")
    for u in (33, 37):
        c.cano((u, G + 4, 55), (u, G + 18, 55), "waxed_oxidized_copper_chain") if False else None
        for y in range(G + 8, TOPO_TANQUE - 1):
            c.set(u, y, 55, "waxed_oxidized_copper_chain", pillar_axis="y")
        c.set(u, TOPO_TANQUE - 2, 55, "waxed_exposed_cut_copper")
    c.m["saida"] = ((TU - 2, G + 1, TV - 8), (TU + 2, G + 6, TV - 6))


def escorridos(c):
    """os líquidos que descem do tanque: colunas de vidro colorido presas ao tanque e à rocha"""
    for u, v, cor, alto in ((31, 41, "light_blue", 14), (30, 41, "light_blue", 12), (29, 41, "lime", 9), (39, 41, "yellow", 15), (40, 41, "yellow", 13), (41, 41, "orange", 10)):
        vidro = cor + "_stained_glass"
        for y in range(G + 1, G + alto + 1):
            c.set(u, y, v, vidro)
        k = v + 1
        while k < TV - 3 and not no_tanque(u, k):
            c.set(u, G + alto, k, vidro)
            k += 1
        c.set(u, G + alto, k, vidro)
    for u, v, cor in ((29, 41, "light_blue"), (28, 40, "light_blue"), (27, 40, "light_blue"), (26, 40, "light_blue"),
                      (30, 40, "lime"), (41, 41, "yellow"), (42, 40, "yellow"), (43, 40, "yellow"), (44, 40, "yellow")):
        c.set(u, G, v, cor + "_stained_glass")
        c.set(u, G - 1, v, "pearlescent_froglight")
    # degraus de rocha para o líquido "bater"
    for u, v, cor, y in ():
        for q in range(G + 1, G + y):
            c.set(u, q, v, cor + "_stained_glass")


def paredoes(c):
    """as faces da arena: pilastras, faixas e um friso de cobre, sem avançar no piso livre"""
    faces = [(18, v) for v in range(8, 41)] + [(52, v) for v in range(8, 41)] + [(u, 41) for u in list(range(19, 28)) + list(range(43, 52))]
    for u, v in faces:
        i = v if u in (18, 52) else u
        for y in range(G + 1, P):
            t = A.ruido(i * 1.3, y * 1.6, 2.4, 91)
            b = "deepslate_bricks" if t > .62 else "cracked_deepslate_bricks" if t > .52 else "cobbled_deepslate" if t > .34 else "tuff" if t > .22 else "blackstone"
            if i % 6 == 2:
                b = "polished_blackstone_bricks" if y != G + 4 else "waxed_chiseled_copper"
            if y == P - 1:
                b = "waxed_exposed_cut_copper" if t > .4 else "waxed_oxidized_cut_copper"
            c.set(u, y, v, b)


def cascata(c):
    """o morro partido sob o tanque: degraus dos dois lados da boca, com o líquido escorrendo por cima"""
    luz = {"lime": "verdant_froglight", "light_blue": "sea_lantern", "yellow": "ochre_froglight", "orange": "shroomlight"}
    degraus = {27: (2, 4, None), 28: (3, 6, "light_blue"), 29: (4, 9, "light_blue"), 30: (3, 8, "lime"), 31: (2, 5, None), 32: (0, 3, None),
               38: (0, 3, None), 39: (2, 5, None), 40: (4, 9, "yellow"), 41: (3, 8, "yellow"), 42: (2, 6, "orange"), 43: (1, 3, None)}
    for u, (h0, h1, cor) in degraus.items():
        for v, h in ((40, h0), (41, h1)):
            for y in range(G + 1, G + h + 1):
                c.set(u, y, v, cor + "_stained_glass" if cor else ROCHA_ESC)
            if h and cor:
                c.set(u, G, v, cor + "_stained_glass")
                c.set(u, G - 1, v, luz[cor])


# ====================================================================== prédio
def piso(c, u0, u1, v0, v1, y):
    for u in range(u0, u1 + 1):
        for v in range(v0, v1 + 1):
            c.set(u, y, v, {"dark_oak_planks": 60, "spruce_planks": 40} if y > P else {"polished_deepslate": 55, "deepslate_tiles": 45})


def paredes(c, u0, u1, v0, v1, y0, y1):
    for u in range(u0, u1 + 1):
        for v in range(v0, v1 + 1):
            beira = u in (u0, u1) or v in (v0, v1)
            for y in range(y0, y1 + 1):
                if not beira:
                    c.set(u, y, v, "air")
                elif u in (u0, u1) and v in (v0, v1):
                    c.set(u, y, v, "dark_oak_log", pillar_axis="y")
                else:
                    c.set(u, y, v, PAREDE)


def janela(c, u, y, v, alt=3):
    for k in range(alt):
        c.set(u, y + k, v, "glass_pane" if not (k == alt - 1 and (u + v) % 3 == 0) else "air")


def predio(c):
    # ala A (torre com a empena de frente)
    a0, a1, av0, av1 = 5, 15, 43, 55
    piso(c, a0, a1, av0, av1, P)
    paredes(c, a0, a1, av0, av1, P + 1, P + 11)
    piso(c, a0 + 1, a1 - 1, av0 + 1, av1 - 1, P + 6)
    for u in range(a0, a1 + 1):                                   # travessa de madeira na altura do andar
        c.set(u, P + 6, av0, "dark_oak_log", pillar_axis="x")
    for v in range(av0 + 1, av1):
        c.set(a0, P + 6, v, "dark_oak_log", pillar_axis="z")
    # nave B (salão), cumeeira de lado
    b0, b1, bv0, bv1 = 15, 27, 45, 57
    piso(c, b0 + 1, b1, bv0, bv1, P)
    paredes(c, b0, b1, bv0, bv1, P + 1, P + 9)
    # porão de pedra visível: a base do prédio aparece na frente
    for u in range(5, 28):
        for y in range(G + 1, P):
            v = 42 if u <= 18 else None
            if v and u <= 13:
                c.set(u, y, 42, PAREDE)
    for u in (8, 9, 12, 13):
        for y in (G + 3, G + 4):
            c.set(u, y, 42, "iron_bars")
    # portas e passagem entre as alas
    c.porta(10, P + 1, av0, "north")
    c.set(10, P + 3, av0, "dark_oak_log", pillar_axis="x")
    for u in (20, 21):
        c.limpa(u, P + 1, bv0, u, P + 3, bv0)
    c.set(19, P + 4, bv0, "dark_oak_log", pillar_axis="x")
    c.set(20, P + 4, bv0, "dark_oak_log", pillar_axis="x")
    c.set(21, P + 4, bv0, "dark_oak_log", pillar_axis="x")
    c.set(22, P + 4, bv0, "dark_oak_log", pillar_axis="x")
    for u in (20, 21):
        for v in (43, 44):
            c.set(u, P, v, COBRE)
            c.limpa(u, P + 1, v, u, P + 3, v)
    for v in (49, 50):
        c.limpa(15, P + 1, v, 15, P + 3, v)
    # montantes e janelas
    for u in (8, 12):
        for y in range(P + 1, P + 12):
            c.set(u, y, av0, "stripped_dark_oak_log", pillar_axis="y")
    for u, y in ((6, P + 2), (14, P + 2), (6, P + 8), (7, P + 8), (13, P + 8), (14, P + 8), (10, P + 8)):
        janela(c, u, y, av0)
    for v in (47, 51):
        janela(c, a0, P + 2, v)
        janela(c, a0, P + 8, v)
    for u in (17, 18, 24, 25):
        janela(c, u, P + 3, bv0)
    for y in range(P + 1, P + 10):
        for u in (19, 23):
            if y > P + 4:
                c.set(u, y, bv0, "stripped_dark_oak_log", pillar_axis="y")

    # ---- telhado A: empena de frente, 2 por 1
    cu, meio, beiral = 10, 5, P + 12
    for d in range(meio + 2):
        topo = beiral + 2 * (meio - d) if d <= meio else beiral - 1
        for u in {cu - d, cu + d}:
            for v in range(av0 - 1, av1 + 1):
                ponta = v == av0 - 1
                furo = v >= 49 and u > cu and A.ruido(u * 1.3, v, 3.0, 71) > .5 and 1 <= d <= 4
                if furo:
                    continue
                b = "polished_blackstone_bricks" if ponta else {"deepslate_tiles": 72, "cracked_deepslate_tiles": 14, "cobbled_deepslate": 14}
                c.set(u, topo, v, b)
                if d <= meio:
                    c.set(u, topo - 1, v, b)
    for v in range(av0 - 1, av1 + 1):
        c.slab(cu, beiral + 2 * meio + 1, v, "waxed_exposed_cut_copper_slab")
    for v in (av0, av1):                                          # tímpano
        for d in range(meio):
            for u in {cu - d, cu + d}:
                for y in range(P + 12, beiral + 2 * (meio - d) - 1):
                    c.set(u, y, v, PAREDE)
        for y in range(P + 12, beiral + 2 * meio - 1):
            c.set(cu, y, v, "stripped_dark_oak_log", pillar_axis="y")
    for u in (cu - 2, cu + 2):
        c.set(u, P + 14, av0, "glass_pane")
        c.set(u, P + 15, av0, "glass_pane")
    for u in range(a0 + 1, a1):                                   # forro escuro
        for v in range(av0 + 1, av1):
            c.slab(u, P + 11, v, "dark_oak_slab", cima=True)

    # ---- telhado B: duas águas 1 por 1, desabado junto do tanque
    base = P + 10
    meio = 6
    vm = (bv0 + bv1) // 2
    for d in range(meio + 2):
        y = base + (meio - d)
        for v in {vm - d, vm + d}:
            for u in range(a1 + 1, b1 + 2):
                fundo = (u - 23.5) ** 2 / 14 + (v - 47) ** 2 / 12 + (A.ruido(u, v, 2.0, 72) - .5) * 1.4
                if fundo < 1.0:
                    continue
                if u > 24 and A.ruido(u * 2, v * 2, 3.0, 73) > .7:
                    continue
                est, cheio, _ = c.r.choices(ARDOSIA, [t[2] for t in ARDOSIA])[0]
                if d == 0:
                    c.slab(u, y + 1, v, "waxed_exposed_cut_copper_slab")
                    c.set(u, y, v, cheio)
                    continue
                c.stair(u, y, v, est, "+v" if v < vm else "-v")
                if d <= meio:
                    c.set(u, y - 1, v, cheio)
    for u in (b0, b1):                                            # empenas laterais
        for d in range(meio):
            for v in {vm - d, vm + d}:
                for y in range(P + 10, base + meio - d - 1):
                    c.set(u, y, v, PAREDE)
    # costelas de cobre subindo a água da frente (como no desenho) e caibros no rombo
    for u in (18, 22, 26):
        for d in range(meio + 1):
            y = base + (meio - d) + (1 if u != 22 or d > 3 else -1)
            c.set(u, y, vm - d, COBRE2)
            c.set(u, y - 1, vm - d, COBRE2)
    for v in (47, 50):
        for u in range(b0 + 1, b1):
            c.set(u, P + 10, v, "dark_oak_log", pillar_axis="x")
    # cumes quebrados das paredes
    for u in range(22, 28):
        for y in range(P + 9, P + 6, -1):
            if A.ruido(u * 2, y * 2, 2, 74) > .45 + (P + 9 - y) * .18:
                c.set(u, y, bv0, "air")
    # escoras de cobre na fachada
    for u in (5, 15, 27):
        v = av0 - 1 if u < 16 else bv0 - 1
        for y in range(P + 1, P + 8):
            c.set(u, y, v, COBRE2 if y % 4 else "waxed_chiseled_copper")


def interiores(c):
    y = P + 1
    # ---- A térreo: laboratório
    for v in range(45, 54):
        o = ("barrel", "crafting_table", "cauldron", "barrel", "smoker", "barrel", "brewing", "barrel", "smithing_table")[v - 45]
        if o == "barrel":
            c.barril(6, y, v)
        elif o == "cauldron":
            c.set(6, y, v, "cauldron", cauldron_liquid="water", fill_level=4)
        elif o == "smoker":
            c.set(6, y, v, "smoker", **{"minecraft:cardinal_direction": "west"})
        elif o == "brewing":
            c.set(6, y, v, "polished_deepslate")
        else:
            c.set(6, y, v, o)
        if o != "cauldron":
            if v % 2:
                c.frascos(6, y + 1, v)
            else:
                c.set(6, y + 1, v, "flower_pot")
        c.slab(6, y + 3, v, "dark_oak_slab", cima=True)
        if v % 3 == 0:
            c.vela(6, y + 4, v, 2)
    for u in (9, 10, 11):                                          # mesa do meio com frascos
        c.slab(u, y, 50, "dark_oak_slab", cima=True)
    c.frascos(9, y + 1, 50)
    c.vela(10, y + 1, 50, 3)
    c.frascos(11, y + 1, 50)
    for u in (7, 8, 11, 12, 13):                                   # tubos: colunas de vidro com cano
        if u % 2:
            c.set(u, y, 54, "waxed_oxidized_copper")
            c.set(u, y + 1, 54, "lime_stained_glass" if u == 7 else "orange_stained_glass" if u == 11 else "light_blue_stained_glass")
            c.set(u, y + 2, 54, "waxed_oxidized_copper")
            c.set(u, y + 3, 54, "waxed_oxidized_lightning_rod", facing_direction=1, powered_bit=False)
    c.cano((7, y + 4, 54), (13, y + 4, 54))
    c.set(13, y, 47, "bookshelf")
    c.set(14, y, 45, "composter")
    c.set(8, y, 45, "decorated_pot")
    for u, v in ((8, 47), (8, 52), (12, 46), (13, 52)):
        c.set(u, P + 5, v, "lantern", hanging=True)
    # escada de mão para o escritório
    for k in range(P + 1, P + 7):
        c.set(14, k, 53, "ladder", facing_direction=5)
        c.set(15, k, 53, "deepslate_bricks")
    # ---- A andar de cima: escritório
    y = P + 7
    for v in range(45, 50):
        for k in (0, 1, 2):
            c.set(6, y + k, v, "bookshelf")
    for u in (9, 10, 11):
        c.slab(u, y, 46, "spruce_slab", cima=True)
    c.set(9, y + 1, 46, "white_carpet")
    c.set(10, y + 1, 46, "white_carpet")
    c.vela(11, y + 1, 46, 2)
    c.stair(10, y, 47, "spruce_stairs", "+v")
    c.set(12, y, 45, "lectern", **{"minecraft:cardinal_direction": "west"})
    for u in (8, 9, 11, 12):                                       # quadros: molduras na parede do fundo
        for k in (1, 2):
            c.set(u, y + k, 55, "stripped_spruce_log" if (u + k) % 2 else "brown_terracotta", **({"pillar_axis": "z"} if (u + k) % 2 else {}))
    for u in (9, 10, 11):
        c.slab(u, y, 52, "dark_oak_slab", cima=True)
    c.frascos(9, y + 1, 52)
    c.set(10, y + 1, 52, "white_carpet")
    c.frascos(11, y + 1, 52)
    for v in (48, 49, 50):
        c.set(14, y, v, "bookshelf")
        c.set(14, y + 1, v, "bookshelf") if v != 49 else c.set(14, y + 1, v, "decorated_pot")
    for u in range(8, 13):
        for v in (49, 50, 51):
            c.set(u, y, v, "red_carpet" if u in (8, 12) or v in (49, 51) else "brown_carpet")
    c.barril(6, y, 54)
    c.barril(6, y, 53)
    c.vela(6, y + 1, 53, 1)
    c.set(8, y, 54, "enchanting_table")
    c.set(13, y, 54, "cauldron", cauldron_liquid="water", fill_level=2)
    c.set(13, y, 45, "decorated_pot")
    for u, v in ((7, 46), (8, 52), (12, 47), (12, 52)):
        c.set(u, P + 10, v, "lantern", hanging=True)

    # ---- B: a oficina dos tanques
    y = P + 1
    for u in (25, 26):                                             # tanque pequeno de cobre e vidro
        for v in (49, 50):
            c.set(u, y, v, OXI)
            c.set(u, y + 1, v, "lime_stained_glass")
            c.set(u, y + 2, v, "lime_stained_glass")
            c.set(u, y + 3, v, COBRE2)
    for k in range(P + 5, P + 9):
        c.set(25, k, 49, "waxed_oxidized_copper_chain", pillar_axis="y")
    c.cano((17, P + 6, 47), (26, P + 6, 47))
    c.cano((25, P + 4, 47), (25, P + 5, 47))
    c.junta((25, P + 6, 47), (17, P + 6, 47))
    c.cano((17, P + 2, 47), (17, P + 5, 47))
    c.set(17, y, 47, "cauldron", cauldron_liquid="water", fill_level=6)
    for u in (19, 20, 21):                                         # mesa longa
        c.slab(u, y, 51, "dark_oak_slab", cima=True)
    c.frascos(19, y + 1, 51)
    c.set(20, y + 1, 51, "white_carpet")
    c.vela(21, y + 1, 51, 3)
    c.stair(20, y, 52, "dark_oak_stairs", "-v", cima=True)         # cadeira virada
    for v in (46, 47, 48):
        c.barril(26, y, v)
    c.barril(26, y + 1, 47)
    c.set(23, y, 46, "crafting_table")
    c.set(16, y, 46, "smithing_table")
    # a parede falsa: estantes, e o quartinho escondido atrás (passagem atrás dos barris)
    for u in range(17, 27):
        for k in range(5):
            c.set(u, y + k, 53, "bookshelf" if k < 3 else "dark_oak_planks")
    for k in range(5, 9):
        for u in range(17, 27):
            c.set(u, y + k, 53, PAREDE)
    c.limpa(16, y, 53, 16, y + 1, 53)                               # o vão de um bloco, no canto
    c.set(16, y + 2, 53, "bookshelf")
    c.barril(16, y, 52)                                             # o barril solto na frente disfarça
    c.set(16, y, 52, "air")
    c.barril(17, y, 52)
    c.barril(17, y + 1, 52)
    c.barril(17, y + 2, 52)
    for u in range(17, 27):
        for v in (54, 55, 56):
            for k in range(4):
                c.set(u, y + k, v, "air")
    for u in range(16, 27):
        for v in (54, 55, 56):
            c.set(u, y + 4, v, "dark_oak_planks")
    c.bau(25, y, 56, "north", "escondido")
    c.set(24, y, 56, "decorated_pot")
    c.barril(23, y, 56)
    c.vela(23, y + 1, 56, 2)
    c.set(18, y, 56, "bookshelf")
    c.set(18, y + 1, 56, "skeleton_skull", facing_direction=1)
    c.set(20, y + 3, 55, "soul_lantern", hanging=True)
    c.set(25, y + 3, 55, "lantern", hanging=True)
    for u, v, t in ((18, 49, "lantern"), (23, 50, "lantern"), (19, 46, "soul_lantern")):
        for k in range(P + 6, P + 10):
            c.set(u, k, v, "iron_chain", pillar_axis="y")
        c.set(u, P + 5, v, "lantern" if t == "lantern" else t, hanging=True)
        c.set(u, P + 10, v, "dark_oak_log", pillar_axis="x")
    for u, v in ((17, 51), (22, 52), (25, 46), (22, 46), (25, 52), (17, 45)):    # lampiões de chão e de mesa
        if c.vazio(u, P + 1, v):
            c.barril(u, P + 1, v)
        c.set(u, P + 2, v, "lantern", hanging=False)
    c.set(17, P + 1, 55, "lantern", hanging=False)


# ====================================================================== casinha
def casinha(c):
    u0, u1, v0, v1 = 57, 68, 17, 31
    y0 = P
    piso(c, u0, u1, v0, v1, y0)
    for u in range(u0, u1 + 1):
        for v in range(v0, v1 + 1):
            c.set(u, y0, v, {"spruce_planks": 70, "dark_oak_planks": 30})
            beira = u in (u0, u1) or v in (v0, v1)
            for y in range(y0 + 1, y0 + 7):
                if not beira:
                    c.set(u, y, v, "air")
                elif u in (u0, u1) and v in (v0, v1) or (v in (v0, v1) and u in (60, 65)) or (u in (u0, u1) and v == 25):
                    c.set(u, y, v, "stripped_dark_oak_log", pillar_axis="y")
                elif y <= y0 + 2:
                    c.set(u, y, v, {"stone_bricks": 50, "cobbled_deepslate": 30, "tuff_bricks": 20})
                elif y == y0 + 3:
                    c.set(u, y, v, "stripped_dark_oak_log", pillar_axis="x" if v in (v0, v1) else "z")
                else:
                    c.set(u, y, v, "spruce_planks")
    # janelas acesas
    for u, v in ((58, v0), (59, v0), (62, v0), (63, v0), (u0, 28), (u0, 29), (u0, 20), (u0, 19), (u1, 22), (u1, 28)):
        for y in (y0 + 4, y0 + 5):
            c.set(u, y, v, "orange_stained_glass_pane")
    for u, v in ((58, v0 + 1), (63, v0 + 1), (u0 + 1, 29), (u0 + 1, 19)):     # o que está aceso atrás do vidro
        c.barril(u, y0 + 1, v)
        c.barril(u, y0 + 2, v)
        c.barril(u, y0 + 3, v)
        c.set(u, y0 + 4, v, "lantern", hanging=False)
    # porta aberta, largada
    c.set(u0, y0 + 1, 24, "air")
    c.porta(u0, y0 + 1, 24, "west")
    c.set(u0, y0 + 1, 24, "dark_oak_door", upper_block_bit=False, open_bit=True, door_hinge_bit=False, **{"minecraft:cardinal_direction": "west"})
    c.set(u0, y0 + 2, 24, "dark_oak_door", upper_block_bit=True, open_bit=True, door_hinge_bit=False, **{"minecraft:cardinal_direction": "west"})
    # telhado 2 por 1 com a empena de frente
    meio, beiral = 6, y0 + 6
    for d in range(meio + 1):
        topo = beiral + (meio - d) * 2 if d < meio else beiral
        for u in (62 - d, 63 + d):
            if not 0 <= u < W:
                continue
            for v in range(v0 - 1, v1 + 2):
                ponta = v in (v0 - 1, v1 + 1)
                b = "stripped_spruce_wood" if ponta else {"dark_oak_planks": 30, "deepslate_tiles": 55, "polished_blackstone_bricks": 15}
                c.set(u, topo, v, b)
                if d < meio:
                    c.set(u, topo - 1, v, b)
    for v in range(v0 - 1, v1 + 2):
        for u in (62, 63):
            c.slab(u, beiral + 2 * meio + 1, v, "dark_oak_slab")
    for v in (v0, v1):
        for d in range(meio):
            for u in (62 - d, 63 + d):
                for y in range(y0 + 7, beiral + (meio - d) * 2 - 1):
                    c.set(u, y, v, "spruce_planks" if y != y0 + 7 else "stripped_dark_oak_log", **({"pillar_axis": "x"} if y == y0 + 7 else {}))
        c.set(62, y0 + 9, v, "orange_stained_glass_pane")
        c.set(63, y0 + 9, v, "orange_stained_glass_pane")
        c.set(62, y0 + 10, v, "orange_stained_glass_pane")
        c.set(63, y0 + 10, v, "orange_stained_glass_pane")
    for u in range(u0 + 1, u1):
        for v in range(v0 + 1, v1):
            c.slab(u, y0 + 7, v, "spruce_slab")
    for u in (62, 63):                                            # o postigo do sótão também aceso
        for v in (v0 + 1, v1 - 1):
            c.set(u, y0 + 8, v, "lantern", hanging=False)
    # chaminé de pedra da casa
    for y in range(P, P + 19):
        c.set(67, y, 32, {"cobbled_deepslate": 60, "stone_bricks": 40})
    c.set(67, P + 19, 32, "cobblestone_wall")
    c.m["fumaca"].append((67, P + 20, 32))
    # ---- dentro: quem morava saiu às pressas
    y = y0 + 1
    for v, cabeca in ((29, False), (30, True)):
        c.set(67, y, v, "bed", direction=0, head_piece_bit=cabeca, occupied_bit=False, )
    c.bau(67, y, 27, "west", "casinha")
    c.barril(66, y, 30)
    c.vela(66, y + 1, 30, 1)
    for u in (59, 60):
        c.slab(u, y, 29, "dark_oak_slab", cima=True)
    c.set(59, y + 1, 29, "white_carpet")
    c.vela(60, y + 1, 29, 2)
    c.stair(61, y, 27, "spruce_stairs", "-u", cima=True)           # cadeira caída
    for u, v in ((60, 27), (62, 25), (59, 23), (60, 22), (63, 28)):
        c.set(u, y, v, "white_carpet")                              # papéis no chão
    for v in (21, 22, 23):
        c.set(67, y, v, "bookshelf")
    c.set(67, y + 1, 21, "bookshelf")
    c.set(67, y + 1, 22, "decorated_pot")
    for u in (62, 63):
        c.slab(u, y, 21, "spruce_slab", cima=True)
    c.set(62, y + 1, 21, "cake", bite_counter=2)
    c.set(63, y + 1, 21, "flower_pot")
    c.set(62, y, 22, "air")
    c.set(59, y, 20, "crafting_table")
    c.barril(58, y, 20)
    c.frascos(58, y + 1, 20)
    c.set(58, y, 30, "furnace", **{"minecraft:cardinal_direction": "north"})
    for u in range(61, 64):
        for v in (24, 25, 26):
            if (u, v) != (62, 25):
                c.set(u, y, v, "brown_carpet")
    for u, v in ((59, 22), (65, 22), (59, 28), (65, 28), (62, 25), (66, 18), (65, 25)):
        c.set(u, y0 + 6, v, "lantern", hanging=True)
    for u in (61, 62, 63):                                        # lareira apagada, panela ainda no fogo
        c.set(u, y + 1, 30, "cobblestone_slab")
        c.slab(u, y + 1, 30, "cobblestone_slab", cima=True)
    for u in (61, 63):
        c.set(u, y, 30, "stone_bricks")
        c.set(u, y + 1, 30, "stone_bricks")
    c.set(62, y, 30, "campfire", extinguished=True, **{"minecraft:cardinal_direction": "north"})
    for k in (2, 3, 4, 5):
        c.set(62, y + k, 30, "stone_brick_wall" if k > 2 else "stone_bricks")
    for u in (60, 61):                                            # a mesa posta que ninguém terminou
        c.slab(u, y, 24, "spruce_slab", cima=True)
    c.vela(60, y + 1, 24, 0)
    c.set(61, y + 1, 24, "flower_pot")
    c.stair(60, y, 23, "spruce_stairs", "-v")
    c.stair(62, y, 24, "spruce_stairs", "+u")
    for v in (18, 19):                                            # armário escancarado
        for k in (0, 1, 2):
            c.barril(67, y + k, v - 0, 4) if not (k == 1 and v == 19) else c.set(67, y + k, v, "bookshelf")
    # escoras de madeira sob a casa (a rocha já segura; as escoras são o desenho)
    for v in (19, 25, 31):
        for y in range(G + 1, P):
            c.set(56, y, v, "mangrove_log", pillar_axis="y")
    for u in (59, 64):
        for y in range(G + 1, P):
            c.set(u, y, 17, "mangrove_log", pillar_axis="y")
        c.set(u, y0, 18, COBRE)
        c.set(u, y0, 17, COBRE)
    c.set(56, P + 1, 19, CERCA)
    c.set(56, P + 2, 19, "lantern", hanging=False)


# ====================================================================== chaminés, canos, cristais
def chamines(c):
    for cu, cv, base, topo, incl in ((43, 59, P, G + 37, 7), (53, 52, P, G + 35, -5), (60, 41, P, G + 29, 5)):
        for y in range(base - 3, topo + 1):
            frac = (y - base) / (topo - base)
            r = 2 if frac < .4 else 1
            u = cu + (int((y - base) / abs(incl)) * (1 if incl > 0 else -1) if y > base else 0)
            for a in range(-r, r + 1):
                for b in range(-r, r + 1):
                    if r == 2 and abs(a) == 2 and abs(b) == 2:
                        continue
                    if y >= topo - 1 and a == 0 and b == 0:
                        c.set(u, y, cv + b, "air")
                        continue
                    c.set(u + a, y, cv + b, "waxed_exposed_copper" if y == base + 7 else TIJOLO)
            if y in (topo - 3, base + 11):                        # aro saliente
                for a in range(-r - 1, r + 2):
                    for b in range(-r - 1, r + 2):
                        if max(abs(a), abs(b)) == r + 1 and abs(a) + abs(b) <= 2 * r + 1:
                            c.slab(u + a, y, cv + b, "nether_brick_slab", cima=True)
        for a, b in ((1, 1), (-1, -1), (1, -1)):
            if c.r.random() < .8:
                c.set(u + a, topo + 1, cv + b, "nether_brick")
        c.m["fumaca"].append((u, topo + 2, cv))


def canos(c):
    # tronco que sai do tanque para as chaminés e para o prédio
    c.cano((43, G + 12, 50), (52, G + 12, 50))
    c.cano((52, G + 12, 45), (52, G + 12, 49))
    c.junta((52, G + 12, 50), (52, G + 12, 45))
    c.cano((52, P + 2, 45), (52, G + 11, 45))
    c.cano((28, G + 17, 49), (27, G + 17, 49))
    for u, v, topo in ((43, 46, G + 21), (27, 43, G + 20)):
        for y in range(P, topo):
            c.set(u, y, v, "waxed_exposed_copper" if y % 5 else "waxed_chiseled_copper")
        c.junta((u, topo, v))
    c.cano((43, G + 21, 47), (43, G + 21, 48), "waxed_exposed_lightning_rod")
    # canos pendurados nas paredes da arena (finos, rentes à borda)
    for u in (18, 52):
        c.cano((u, G + 4, 16), (u, G + 4, 27))
        c.junta((u, G + 4, 16), (u, G + 4, 27))
        c.cano((u, G + 5, 16), (u, P - 1, 16))
    # tubos descendo na borda da frente
    for u in (26, 44):
        for y in range(G + 1, P - 1):
            c.set(u, y, 4 if u == 26 else 5, "waxed_oxidized_copper")
    # na encosta da esquerda
    c.cano((9, G + 10, 36), (13, G + 10, 36))
    for y in range(G + 1, G + 10):
        c.set(9, y, 36, "waxed_oxidized_copper")


def cristal(c, u, y, v, du, dv, alto, grosso, elemento):
    miolo, casca, ponta = CRISTAL[elemento]
    a, b = u, v
    for k in range(alto):
        na, nb = u + int(round(du * k)), v + int(round(dv * k))
        if k and (na, nb) != (a, b):
            c.set(na, y + k - 1, b, casca)
            c.set(na, y + k - 1, nb, casca)
        a, b = na, nb
        f = k / max(1, alto - 1)
        if grosso >= 3 and f < .6:
            cel = [(0, 0), (1, 0), (0, 1), (1, 1), (-1, 0), (0, -1)]
        elif grosso >= 2 and f < .84:
            cel = [(0, 0), (1, 0), (0, 1), (1, 1)]
        else:
            cel = [(0, 0)]
        for i, (x, z) in enumerate(cel):
            bloco = ponta if k == alto - 1 else miolo if (i * 3 + k) % (4 if elemento == "gelo" else 7 if elemento == "arcano" else 6) == 0 else casca
            c.set(a + x, y + k, b + z, bloco)
    return (a, y + alto - 1, b)


def grupo(c, u, v, elemento, hastes, y=None):
    """hastes = (du, dv, inclinação u, inclinação v, altura, grossura)"""
    base = c.topo_de(u, v) if y is None else y
    cel = []
    for x, z, du, dv, alto, gr in hastes:
        # pé de cada haste cravado no que houver embaixo
        t = c.topo_de(u + x, v + z, base + 2)
        for q in range(max(t + 1, base - 4), base):
            c.set(u + x, q, v + z, CRISTAL[elemento][1])
        fim = cristal(c, u + x, base, v + z, du, dv, alto, gr, elemento)
        cel.append(fim)
    us = [u + h[0] for h in hastes] + [p[0] for p in cel]
    vs = [v + h[1] for h in hastes] + [p[2] for p in cel]
    c.m["cristais"].append(dict(elemento="raio" if elemento == "arcano" else elemento, cor=elemento,
                                de=(min(us), base, min(vs)), ate=(max(us), max(p[1] for p in cel), max(vs))))


def cristais(c):
    big = [(0, 0, -.12, -.1, 12, 3), (-3, 0, -.62, -.05, 9, 2), (3, 0, .5, -.15, 9, 2), (1, -2, .2, -.55, 6, 2)]
    med = [(0, 0, .05, -.1, 10, 2), (-2, 0, -.55, 0, 7, 2), (3, 0, .5, -.1, 7, 2), (0, -2, .1, -.5, 4, 1)]
    peq = [(0, 0, 0, -.1, 6, 2), (-1, 1, -.55, 0, 4, 1), (2, 0, .55, 0, 4, 1)]
    grupo(c, 6, 49, "arcano", big, y=P + 15)          # roxo no telhado da torre
    grupo(c, 19, 51, "fogo", big, y=P + 16)           # vermelho no meio do prédio
    grupo(c, 26, 54, "gelo", big, y=P + 15)           # ciano junto do tanque
    grupo(c, 6, 33, "arcano", med)                    # encosta da esquerda
    grupo(c, 11, 28, "fogo", med)
    grupo(c, 11, 19, "raio", peq)
    grupo(c, 11, 37, "gelo", med)
    grupo(c, 13, 42, "gelo", peq, y=P + 1)            # ciano ao pé da fachada
    grupo(c, 46, 49, "raio", med, y=G + 20)           # amarelo atrás do tanque
    for y in range(P - 1, G + 20):
        for a in (45, 46, 47):
            for b in (47, 48, 49, 50):
                if c.vazio(a, y, b):
                    c.set(a, y, b, ROCHA_ESC)
    grupo(c, 66, 40, "arcano", peq)


def brotos(c):
    """um grupo baixo junto de cada poça, na parede da borda: anuncia o elemento na própria arena"""
    for u, v, e, du in ((18, 13, "arcano", .0), (52, 12, "fogo", .0), (18, 35, "gelo", .0), (52, 35, "raio", .0)):
        miolo, casca, ponta = CRISTAL[e]
        for y in range(G + 1, G + 6):
            c.set(u, y, v, miolo)
        for a, b, h0, h1 in ((0, 1, 1, 4), (0, -1, 2, 3), (0, 2, 1, 2), (0, -2, 1, 1)):
            for y in range(G + h0, G + h1 + 1):
                c.set(u + a, y, v + b, casca)
            c.set(u + a, G + h1 + 1, v + b, ponta)
        c.m["cristais"].append(dict(elemento="raio" if e == "arcano" else e, cor=e, de=(u, G + 1, v - 2), ate=(u, G + 5, v + 2)))


def mato(c):
    """raízes e troncos secos na encosta, fora do caminho"""
    for u, v, alt in ((3, 8, 7), (8, 4, 5), (66, 8, 8), (65, 50, 9), (4, 18, 6), (66, 56, 7), (50, 2, 4)):
        base = c.topo_de(u, v)
        if base < 0:
            continue
        for k in range(1, alt):
            c.set(u, base + k, v, "dark_oak_log", pillar_axis="y")
        for dx, dz, k in ((1, 0, alt - 2), (-1, 0, alt - 1), (0, 1, alt - 3)):
            c.set(u + dx, base + k, v + dz, "dark_oak_fence")
            c.set(u + 2 * dx, base + k, v + 2 * dz, "dark_oak_fence")


# ====================================================================== montagem
def montar():
    c = Lab()
    terreno(c)
    arena(c)
    pocas(c)
    predio(c)
    passarelas(c)
    escadas(c)
    casinha(c)
    interiores(c)
    tanque(c)
    escorridos(c)
    paredoes(c)
    cascata(c)
    chamines(c)
    canos(c)
    cristais(c)
    brotos(c)
    coberturas(c)
    mato(c)
    A.abrir_ar(c, dentro_base, G + 1, P + 8)
    A.ligar(c)
    c.m.update(entrada=(59, G + 1, 1), centro=(ACU, G + 1, ACV), chefe=(TU, G + 1, TV), casinha_porta=(57, P + 1, 24),
               mirante=(21, P + 1, 5), mirante_fundo=(35, P + 1, 39), sala_torre=(10, P + 1, 47), escritorio=(10, P + 7, 49),
               oficina=(21, P + 1, 49), escondido=(24, P + 1, 55))
    return c


# ====================================================================== checagens e exportação
def checar(c):
    erros = A.checar_base(c, NOME, G)
    m = c.m
    # arena: piso cheio e plano; livre fora das coberturas
    cob = {(u, y, v) for a, b in m["coberturas"] for u in range(a[0], b[0] + 1) for y in range(a[1], b[1] + 1) for v in range(a[2], b[2] + 1)}
    buracos = [(u, v) for u in range(AU0, AU1 + 1) for v in range(AV0, AV1 + 1) if not A.cheio(c.get(u, G, v))]
    obst = [(u, y, v, c.get(u, y, v)) for u in range(AU0, AU1 + 1) for v in range(AV0, AV1 + 1) for y in range(G + 1, P - 1)
            if (u, y, v) not in cob and not c.vazio(u, y, v)]
    print(f"arena {AU1 - AU0 + 1}x{AV1 - AV0 + 1}: buracos {len(buracos)}, obstáculos {len(obst)}", buracos[:4], obst[:8])
    erros += len(buracos) + len(obst)
    a, b = m["saida"]
    tapa = [(u, y, v, c.get(u, y, v)) for u in range(a[0], b[0] + 1) for y in range(a[1], b[1] + 1) for v in range(a[2], TV + 1) if not c.vazio(u, y, v)]
    print("saída do tanque 5x6 livre:", not tapa, tapa[:6])
    erros += len(tapa)
    # caminho a pé
    alc = A.alcance(c, m["entrada"])
    alvos = {k: m[k] for k in ("centro", "chefe", "casinha_porta", "mirante", "mirante_fundo", "sala_torre", "escritorio", "oficina", "escondido")}
    for k, (u, y, v) in alvos.items():
        if (u, float(y), v) not in alc:
            print("ERRO sem caminho até", k, (u, y, v), sorted(h for x, h, z in alc if (x, z) == (u, v)))
            erros += 1
    for nome, (u, y, v) in c.baus.items():
        if not any((u + du, float(y), v + dv) in alc for du, dv in ((1, 0), (-1, 0), (0, 1), (0, -1))):
            print("ERRO baú inalcançável", nome, (u, y, v))
            erros += 1
    # uma boca só: com ela fechada, a arena não se alcança de fora; e quem está dentro não sai
    vista = A.vista_a_pe(c)
    fecha = {(u, v) for u in range(BOCA[0], BOCA[1] + 1) for v in (5, 6, 7)}
    fora = A.andar(vista, (m["entrada"][0], float(m["entrada"][1]), m["entrada"][2]), bloqueio=fecha)
    entrou = [(u, h, v) for u, h, v in fora if AU0 <= u <= AU1 and AV0 <= v <= AV1 and h < P]
    dentro = A.andar(vista, (ACU, float(G + 1), ACV), bloqueio=fecha)
    saiu = [(u, h, v) for u, h, v in dentro if not (19 <= u <= 51 and 8 <= v <= 40 or no_tanque(u, v, .5) or h <= G + 3 and 28 <= u <= 42 and 41 <= v <= 43)]
    print(f"boca fechada: entra por outro lado {len(entrou)}, sai {len(saiu)}", entrou[:4], sorted(saiu)[:8])
    erros += len(entrou) + len(saiu)
    # sem passar pela descida não se chega à boca
    desce = {(u, v) for u in (21, 22) for v in (2, 3)}
    alt = A.andar(vista, (m["entrada"][0], float(m["entrada"][1]), m["entrada"][2]), bloqueio=desce)
    atalho = (ACU, float(G + 1), ACV) in alt
    print("arena alcançável sem a descida da passarela:", atalho)
    erros += atalho
    # luz nos interiores
    caixas = [(6, P + 1, 44, 14, P + 4, 54), (6, P + 7, 44, 14, P + 9, 54), (16, P + 1, 46, 26, P + 3, 52), (17, P + 1, 54, 26, P + 3, 56),
              (58, P + 1, 18, 67, P + 5, 30)]
    escuros = A.cantos_escuros(c, caixas, minimo=7)
    print("cantos escuros (<7) no interior:", len(escuros), escuros[:8])
    erros += len(escuros)
    soltos_luz = luzes_invisiveis(c, alc)
    m["luzes_invisiveis"] = soltos_luz
    print("pontos de luz invisível para o código:", len(soltos_luz))
    ocupadas = [p for p in soltos_luz if not c.vazio(*p)]
    crus = sorted({n for n, _ in c.g.b.values() if ("copper" in n or "lightning_rod" in n) and "waxed" not in n})
    neve = [n for n, _ in c.g.b.values() if "snow" in n]
    print("luz em célula ocupada:", len(ocupadas), "| cobre sem cera:", crus, "| neve:", len(neve))
    erros += len(ocupadas) + len(crus) + len(neve)
    return erros


def luzes_invisiveis(c, alc):
    """pontos para fendas:luz_* (o kit não grava bloco do mod): deixam arena, caminhos e telhados sem luz 0"""
    luz = A.mapa_luz(c)
    alvos = sorted((u, int(math.ceil(h)), v) for u, h, v in alc if dentro_base(u, v) and 1 <= u < W - 1 and 1 <= v < D - 1)
    pontos = []
    escuro = [p for p in alvos if luz.get(p, 0) < 2]
    while escuro:
        u, y, v = escuro[len(escuro) // 2]
        p = (u, y + 3, v) if c.vazio(u, y + 3, v) else (u, y + 1, v)
        pontos.append(p)
        escuro = [q for q in escuro if abs(q[0] - p[0]) + abs(q[1] - p[1]) + abs(q[2] - p[2]) > 10 and q != (u, y, v)]
    return pontos


def exportar():
    c = montar()
    erros = checar(c)
    pecas, lay = A.fatiar(c, NOME, G, CX, CZ)
    rel = lambda p: {"dx": (W - 1 - p[0]) - CX, "dy": p[1] - G, "dz": p[2] - CZ}

    def caixa(a, b):
        x, y = rel(a), rel(b)
        return {"de": {k: min(x[k], y[k]) for k in x}, "ate": {k: max(x[k], y[k]) for k in x}}
    m = c.m
    marcos = {
        "chests": [rel(c.baus["escondido"]), rel(c.baus["casinha"])], "boss": rel(m["chefe"]), "guards": [], "entrance": rel(m["entrada"]),
        "arena": {"centro": rel(m["centro"]), **caixa((AU0, G + 1, AV0), (AU1, P - 1, AV1)), "piso_dy": 0},
        "saida_tanque": caixa(*m["saida"]),
        "bocas": [caixa((BOCA[0], G + 1, 6), (BOCA[1], G + 5, 6))],
        "tanque": {"centro": rel((TU, G + 1, TV)), "raio": TR, "topo_dy": TOPO_TANQUE - G},
        "casinha": {**caixa((57, P, 17), (68, P + 6, 31)), "porta": rel(m["casinha_porta"]), "bau": rel(c.baus["casinha"])},
        "bau_escondido": rel(c.baus["escondido"]),
        "pocas": [{"elemento": p["elemento"], "bloco": p["bloco"], "luz": p["luz"],
                   **caixa((min(q[0] for q in p["celulas"]), G, min(q[2] for q in p["celulas"])),
                           (max(q[0] for q in p["celulas"]), G, max(q[2] for q in p["celulas"]))),
                   "celulas": [rel(q) for q in p["celulas"]]} for p in m["pocas"]],
        "cristais": [{"elemento": g["elemento"], "cor": g["cor"], **caixa(g["de"], g["ate"])} for g in m["cristais"]],
        "fumaca": [rel(p) for p in m["fumaca"]],
        "luzes": [{**rel(p), "cor": cor} for p, cor in (
            ((22, G + 2, 12), "verde"), ((47, G + 2, 12), "laranja"), ((22, G + 2, 36), "gelo"), ((48, G + 2, 35), "ambar"),
            ((TU, G + 8, TV), "verde"), ((61, P + 4, 24), "ambar"))],
        "luzes_invisiveis": [rel(p) for p in m["luzes_invisiveis"]],
        "coberturas": [caixa(a, b) for a, b in m["coberturas"]],
        "mirantes": [rel(m["mirante"]), rel(m["mirante_fundo"])],
    }
    (VIL / f"{NOME}_marcos.json").write_text(json.dumps(marcos, ensure_ascii=False, separators=(",", ":")) + "\n")
    A.gravar_layout(NOME, lay, 46)
    A.resumo(c, NOME, pecas)
    print("RESULTADO:", "OK" if not erros else f"{erros} ERRO(S)")
    return erros


if __name__ == "__main__":
    sys.exit(1 if exportar() else 0)
