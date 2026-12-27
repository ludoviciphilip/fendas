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
from estr_comum import VIL, AIR, alturas
import alq_comum as A

W, D, H = 70, 70, 45
G = 6                           # chão natural e piso da arena (quem está de pé fica em G+1)
P = G + 8                       # passarelas, térreo do prédio e da casinha
CX, CZ = 35, 35
NOME = "laboratorio"

# piso livre 31x31; em volta, um aro de cobre marca a borda
AU0, AU1, AV0, AV1 = 20, 50, 9, 39
ACU, ACV = 35, 24
BOCA = (33, 37)                 # u da boca na borda da frente (v 5..7)
TU, TV, TR = 36, 49, 8.2        # tanque
TOPO_TANQUE = G + 30

ROCHA = {"deepslate": 34, "cobbled_deepslate": 26, "blackstone": 22, "tuff": 18}
ROCHA_ESC = {"deepslate": 45, "blackstone": 35, "cobbled_deepslate": 20}
PAREDE = {"deepslate_bricks": 46, "cracked_deepslate_bricks": 16, "cobbled_deepslate": 18, "tuff_bricks": 20}
ARDOSIA = [("deepslate_tile_stairs", "deepslate_tiles", 70), ("deepslate_brick_stairs", "deepslate_bricks", 18),
           ("polished_blackstone_brick_stairs", "polished_blackstone_bricks", 12)]
TIJOLO = {"brown_terracotta": 80, "mud_bricks": 12, "polished_blackstone_bricks": 8}
COBRE = "waxed_weathered_cut_copper"
COBRE2 = "waxed_exposed_cut_copper"
OXI = "waxed_oxidized_copper"
CERCA = "mangrove_fence"
VIDRO_TANQUE = "white_stained_glass"

# poças: elemento, vidro, luz embaixo, manchas (u, v, raio)
POCAS = [("neutro", "lime_stained_glass", "verdant_froglight", [(20, 18, 4.6), (24.5, 15, 3.2), (17, 23, 2.8)]),
         ("fogo", "orange_stained_glass", "shroomlight", [(48, 17, 4.4), (52, 21, 3.0), (44.5, 13.5, 3.0)]),
         ("gelo", "light_blue_stained_glass", "sea_lantern", [(20, 33, 4.2), (23, 38, 3.0), (17, 29, 2.4)]),
         ("raio", "yellow_stained_glass", "ochre_froglight", [(49, 33, 4.2), (53, 29, 2.8), (46, 38, 3.0)])]
# cristais: cor -> (corpo, face clara)
CRISTAL = {"fogo": ("red_concrete", "redstone_block"), "gelo": ("light_blue_concrete", "diamond_block"),
           "raio": ("yellow_concrete", "gold_block"), "arcano": ("amethyst_block", "purpur_block")}


def _trechos(lista):
    return [k for n, k in lista for _ in range(n)]


# quanto o piso passa do 31x31 em cada lado, ao longo do lado
ESQ = _trechos([(1, 1), (1, 2), (3, 3), (4, 5), (3, 3), (5, 6), (4, 2), (4, 4), (3, 5), (1, 3), (1, 2), (1, 1)])
DIR = _trechos([(1, 1), (1, 2), (4, 4), (3, 2), (5, 5), (4, 3), (5, 6), (3, 2), (3, 4), (1, 3), (1, 1)])
FRENTE = _trechos([(1, 1), (2, 2), (4, 3), (3, 1), (3, 2), (5, 3), (4, 1), (4, 3), (4, 2), (1, 1)])
FUNDO_ = _trechos([(1, 0), (3, 1), (4, 2), (2, 2), (3, 1), (5, 2), (2, 1), (3, 2), (3, 4), (3, 3), (1, 2), (1, 1)])


def _regiao():
    r = {(u, v) for u in range(AU0, AU1 + 1) for v in range(AV0, AV1 + 1)}
    for i, v in enumerate(range(AV0, AV1 + 1)):
        r |= {(AU0 - k, v) for k in range(1, ESQ[i] + 1)} | {(AU1 + k, v) for k in range(1, DIR[i] + 1)}
    for i, u in enumerate(range(AU0, AU1 + 1)):
        r |= {(u, AV0 - k) for k in range(1, FRENTE[i] + 1)} | {(u, AV1 + k) for k in range(1, FUNDO_[i] + 1)}
    return r


REGIAO = _regiao()


def _distancias():
    d = {p: 0 for p in REGIAO}
    fila = list(REGIAO)
    for u, v in fila:
        for q in ((u + 1, v), (u - 1, v), (u, v + 1), (u, v - 1)):
            if q not in d and 0 <= q[0] < W and 0 <= q[1] < D:
                d[q] = d[u, v] + 1
                fila.append(q)
    return d


DIST = _distancias()

# passarelas: (u0, u1, v0, v1, altura do tabuleiro)
TRECHOS = [(55, 60, 11, 13, P), (53, 55, 11, 14, P), (52, 54, 15, 20, P + 1), (52, 54, 21, 27, P), (54, 56, 22, 26, P),     # direita
           (53, 55, 28, 30, P), (54, 56, 31, 31, P + 1), (55, 57, 32, 37, P + 2), (54, 56, 38, 38, P + 1), (50, 55, 37, 39, P),
           (48, 49, 36, 38, P), (16, 22, 38, 40, P), (23, 23, 39, 40, P),      # fundo: partida diante do tanque
           (15, 17, 34, 37, P), (14, 16, 33, 33, P - 1), (12, 16, 31, 32, P - 2), (12, 14, 22, 30, P - 2),           # esquerda
           (12, 16, 20, 21, P - 2), (14, 16, 19, 19, P - 1), (15, 17, 16, 18, P), (16, 18, 4, 16, P),
           (16, 20, 2, 4, P), (19, 22, 4, 7, P),
           (5, 15, 40, 42, P), (16, 18, 41, 42, P), (19, 23, 40, 42, P)]


def _tabuleiro():
    cel = {}
    for u0, u1, v0, v1, h in TRECHOS:
        for u in range(u0, u1 + 1):
            for v in range(v0, v1 + 1):
                cel[u, v] = h
    # a diagonal que cruza o canto da frente, partida no meio
    (au, av), (bu, bv) = (17.0, 18.0), (34.5, 5.5)
    du, dv = bu - au, bv - av
    for u in range(16, 37):
        for v in range(5, 28):
            t = ((u - au) * du + (v - av) * dv) / (du * du + dv * dv)
            if 0 <= t <= 1 and math.hypot(u - au - du * t, v - av - dv * t) <= 1.55 and not .42 < t < .62:
                cel.setdefault((u, v), P)
    return cel


TABULEIRO = _tabuleiro()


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
PROTEGIDO = [(3, 30, 40, 58), (42, 64, 41, 60), (55, 69, 14, 35), (55, 63, 0, 14), (6, 16, 0, 6), (15, 45, 0, 8), (3, 26, 60, 68)]


def borda_q(u, v):
    q = (abs(u - 34.5) / 36.5) ** 2.5 + (abs(v - 34.5) / 36.5) ** 2.5
    return q - (A.ruido(u, v, 5.0, 5) - .5) * .5 - (A.ruido(u, v, 2.0, 6) - .5) * .25


def protegido(u, v):
    if DIST.get((u, v), 99) <= 3 or (u, v) in TABULEIRO:
        return True
    folga = A.ruido(u, v, 2.2, 8) * 3.4 - .8
    return any(math.hypot(max(a - u, u - b, 0), max(c - v, v - d, 0)) <= folga for a, b, c, d in PROTEGIDO)


def dentro_base(u, v, y=G):
    if not (0 <= u < W and 0 <= v < D):
        return False
    return protegido(u, v) or borda_q(u, v) - (G - y) * .05 <= 1.0


def na_arena(u, v):
    return (u, v) in REGIAO


def no_tanque(u, v, folga=0.0):
    return math.hypot(u - TU, v - TV) <= TR + folga


def altura(u, v):
    """topo da rocha em cada coluna"""
    n = A.ruido(u, v, 2.6, 11)
    n2 = A.ruido(u, v, 5.5, 12)
    col = A.ruido(u // 3, v // 3, 1.0, 13)                      # um valor por coluna de 3x3
    if na_arena(u, v):
        return G
    d = DIST.get((u, v), 20)
    h = G + 4 + int(col * 4) + 2 * min(d - 1, 2)                # paredões em degraus
    if d > 3:
        h -= int((d - 3) * 1.4)
    h = max(h, G + 1 + int(n * 3))
    if v < 9:                                                   # borda da frente: baixa, para ver as poças
        h = G + 4 + (1 if col > .55 else 0) - max(0, d - 3)
        if 16 <= u <= 44 and v <= 1:
            pico = max(0, 1 - abs(u - 35) / 11)
            h = G + 3 + int(pico * 7.5 + n * 2) - (2 if v == 0 else 0)
        if 40 <= u <= 43 and 2 <= v <= 4:
            h = G + 3 + int(n * 2.5)
    if 16 <= u <= 18 and 2 <= v <= 4:
        h = P - 1
    if (19 <= u <= 24 or 48 <= u <= 56) and v == 41:
        h = P - 1
    if 28 <= u <= 44 and 40 <= v <= 46 and not no_tanque(u, v, .6):
        h = G if abs(u - TU) <= 2 else G + 3 + int(col * 5)
    if 3 <= u <= 27 and 42 <= v <= 57 and not no_tanque(u, v, .6):
        h = max(h, P - 1)
    if 43 <= u <= 64 and 42 <= v <= 58 and not no_tanque(u, v, .6):
        h = max(G + 1, P - 1 + int(n * 2) - int(max(0, u - 58) * 1.2) - max(0, v - 56) * 3)
    if 55 <= u <= 69 and 14 <= v <= 35:                         # pedestal da casinha
        dp = max(max(57 - u, u - 68, 0), max(16 - v, v - 33, 0))
        h = max(h, P - 1 - int(dp * 3 + (n * 2 if dp else 0)))
    if v >= 58 and not no_tanque(u, v, 1.2):
        h = G + 1 + int(n * 3)                                  # o vão entre o prédio e o morro
        if v >= 60:
            if u <= 38:                                         # o morro: pirâmide de colunas
                pico = 40 - abs(u - 11) * 1.35 - max(0, 65 - v) * 2.4 - max(0, v - 64) * 5.0 + (col - .5) * 9
                h = max(h, G + int(pico))
            else:
                h = G + 2 + int(col * 5) - max(0, v - 65)
    if abs(u - TU) <= 2 and 40 <= v <= 46:                      # o corredor da saída do tanque
        h = G
    if 25 <= u <= 47 and 39 <= v <= 43 and not no_tanque(u, v, .6):      # nada alto diante do tanque
        h = min(h, G + 4)
    if (u, v) in TABULEIRO:
        h = min(h, TABULEIRO[u, v] - (1 if v <= 4 or 3 <= u <= 27 and v >= 40 else 4))
    elif DIST.get((u, v), 9) <= 4 and not (3 <= u <= 27 and 42 <= v <= 57):
        viz = [TABULEIRO[u + a, v + b] for a in (-1, 0, 1) for b in (-1, 0, 1) if (u + a, v + b) in TABULEIRO]
        if viz:
            h = min(h, min(viz) - 4)
    if not protegido(u, v):                                     # a encosta se desfaz para fora
        q = borda_q(u, v)
        if q > .72:
            h = min(h, G + int((.93 - q) * 34))
    if DIST.get((u, v), 9) <= 2 and not (abs(u - TU) <= 2 and 40 <= v <= 46) and not (BOCA[0] <= u <= BOCA[1] and v < 9):
        h = max(h, G + 4)                                       # à beira do piso: não se desce a pé para a arena
    return max(0, min(h, H - 2))


def terreno(c):
    for u in range(W):
        for v in range(D):
            h = altura(u, v)
            for y in range(h + 1):
                if y <= G and not dentro_base(u, v, y):
                    continue
                if y > G and not dentro_base(u, v):
                    continue
                estrato = A.ruido(u + y * 2, v - y, 4.0, 7) if v < 58 else A.ruido(u, v + y * .25, 2.5, 7)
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
    for u, v in sorted(REGIAO):
        t = A.ruido(u, v, 3.0, 31)
        if AU0 <= u <= AU1 and AV0 <= v <= AV1:
            d = max(abs(u - ACU), abs(v - ACV))
            b = "polished_blackstone_bricks" if d in (15, 14) else \
                "cracked_deepslate_tiles" if t > .66 else "polished_deepslate" if t < .28 else "deepslate_tiles"
        else:
            b = "cobbled_deepslate" if t > .56 else "blackstone" if t < .34 else "tuff" if t < .42 else "cracked_deepslate_tiles"
        c.set(u, G, v, b)
    for u in range(BOCA[0], BOCA[1] + 1):                       # soleira da boca
        for v in range(2, 8):
            c.set(u, G, v, "polished_blackstone_bricks")


def pocas(c):
    for elemento, vidro, luz, manchas in POCAS:
        cel = []
        for u, v in sorted(REGIAO):
            q = min(math.hypot(u - a, v - b) / r for a, b, r in manchas)
            if q + (A.ruido(u, v, 1.8, 41) - .5) * .8 <= 1.0:
                c.set(u, G, v, vidro)
                c.set(u, G - 1, v, luz)
                cel.append((u, G, v))
        pts = {(u, v) for u, _, v in cel}
        for u, v in pts:                                        # beirada de rocha, rente ao chão
            for q in ((u + 1, v), (u - 1, v), (u, v + 1), (u, v - 1)):
                if q in REGIAO and q not in pts and "glass" not in c.get(q[0], G, q[1]):
                    c.set(q[0], G, q[1], {"cobbled_deepslate": 50, "blackstone": 30, "deepslate": 20})
        # colunas de bolhas, só fora do 31x31 (entre as poças e a parede)
        fora = sorted((p for p in pts if not (AU0 <= p[0] <= AU1 and AV0 <= p[1] <= AV1)), key=lambda p: (p[1], p[0]))
        usadas = []
        for k, alt in enumerate((7, 5, 5)):
            opc = [p for p in fora if all(math.dist(p, q) >= 3 for q in usadas)]
            if not opc:
                break
            u, v = opc[len(opc) * (2 * k + 1) // 7 % len(opc)]
            usadas.append((u, v))
            for y in range(G + 1, G + 1 + alt):
                c.set(u, y, v, vidro if (y - G) % 2 else vidro + "_pane")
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
DECK = {"dark_oak_slab": 38, "waxed_weathered_cut_copper_slab": 8, "mud_brick_slab": 34, "waxed_oxidized_cut_copper_slab": 3,
        "waxed_exposed_cut_copper_slab": 17}


def trilho(c, u, v, h):
    c.set(u, h + 1, v, "dark_oak_fence")
    if (u * 3 + v) % 38 == 0:
        c.set(u, h + 2, v, "lantern", hanging=False)


def pernas(c, u, v, h):
    base = c.topo_de(u, v, h - 2)
    for y in range(base + 1, h):
        c.set(u, y, v, "dark_oak_fence")
    return base


def passarelas(c):
    cel = TABULEIRO
    escada = {}
    for (u, v), h in cel.items():
        for dq, alto in (((1, 0), "-u"), ((-1, 0), "+u"), ((0, 1), "-v"), ((0, -1), "+v")):
            if cel.get((u + dq[0], v + dq[1])) == h - 1:
                escada[u, v] = alto                              # degrau: o lado alto é o oposto ao vizinho baixo
    for (u, v), h in sorted(cel.items()):
        if (u, v) in escada:
            c.stair(u, h, v, "dark_oak_stairs", escada[u, v])
            c.slab(u, h - 1, v, "waxed_weathered_cut_copper_slab", cima=True)     # longarina sob o degrau
        else:
            b = c.r.choices(list(DECK), list(DECK.values()))[0]
            c.slab(u, h, v, b, cima=True)
        for y in (h + 1, h + 2, h + 3):
            c.set(u, y, v, "air")
    anda = set(cel)

    def ligados(de, para):
        visto, fila = {de}, [de]
        while fila and not para <= visto:
            x, z = fila.pop()
            for q in ((x + 1, z), (x - 1, z), (x, z + 1), (x, z - 1)):
                if q in anda and q not in visto:
                    visto.add(q)
                    fila.append(q)
        return para <= visto

    for (u, v), h in sorted(cel.items()):
        viz = ((u + 1, v), (u - 1, v), (u, v + 1), (u, v - 1))
        fora = [q for q in viz if q not in cel and c.vazio(q[0], h + 1, q[1])]        # parede ao lado já segura
        if not fora:
            continue
        aberto = (19 <= u <= 20 and v <= 3) or (u == 16 and 2 <= v <= 4) or (58 <= u <= 60 and v == 11) or (u == 56 and 23 <= v <= 26) \
            or (20 <= u <= 22 and v >= 41) or (9 <= u <= 11 and v >= 41) or (u == 21 and v in (2, 3))
        if aberto:
            continue
        anda.discard((u, v))
        junto = {q for q in viz if q in anda}
        if junto and not ligados(min(junto), junto):
            anda.add((u, v))
            continue
        trilho(c, u, v, h)
    # pernas de treliça: sempre fora do 31x31
    pares = [((15, 8), (15, 14)), ((11, 22), (11, 30)), ((14, 36), (14, 39)), ((56, 11), (56, 16)),
             ((58, 33), (58, 37)), ((48, 40), (51, 40)), ((20, 40), (23, 40)), ((30, 7), (30, 8)),
             ((60, 14), (55, 14)), ((20, 7), (19, 7))]
    for a, b in pares:
        hs = []
        for u, v in (a, b):
            viz = [h for (x, z), h in cel.items() if abs(x - u) + abs(z - v) <= 1]
            if not viz:
                continue
            h = min(viz)
            if (u, v) not in cel:                                # mão-francesa que sai da beira
                c.set(u, h, v, "waxed_weathered_cut_copper_slab", **{"minecraft:vertical_half": "top"})
            pernas(c, u, v, h)
            hs.append(h)
        if len(hs) == 2 and (a[0] == b[0] or a[1] == b[1]):
            for y in range(G + 3, min(hs) - 1, 4):
                for u in range(min(a[0], b[0]), max(a[0], b[0]) + 1):
                    for v in range(min(a[1], b[1]), max(a[1], b[1]) + 1):
                        if c.vazio(u, y, v):
                            c.set(u, y, v, "dark_oak_fence")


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


def acesso_esquerdo(c):
    """a segunda escada, na frente à esquerda, e a trilha de chão que liga as duas rente à serra"""
    chao = {"polished_blackstone_bricks": 60, "cobbled_deepslate": 25, "tuff": 15}
    trilha = [(u, 0) for u in range(6, 59)] + [(u, v) for u in (6, 7) for v in range(1, 6)]
    for u, v in trilha:
        for y in range(G):
            if c.vazio(u, y, v):
                c.set(u, y, v, ROCHA)
        c.set(u, G, v, chao)
        for y in range(G + 1, G + 5):
            c.set(u, y, v, "air")
    for u in range(16, 57):                                       # o pé da serra: da trilha não se trepa nela
        for y in range(G, G + 4):
            c.set(u, y, 1, ROCHA_ESC)
    for k in range(8):
        u = 8 + k
        for v in (2, 3, 4):
            for y in range(G, G + 1 + k):
                c.set(u, y, v, ROCHA)
            c.stair(u, G + 1 + k, v, "polished_blackstone_brick_stairs", "+u")
            for y in range(G + 2 + k, G + 6 + k):
                c.set(u, y, v, "air")
        for v in (1, 5):
            for y in range(G, G + 2 + k):
                c.set(u, y, v, ROCHA_ESC)
            c.set(u, G + 2 + k, v, CERCA)
    for v in (1, 5):
        c.set(7, G + 1, v, "polished_blackstone_bricks")
        c.set(7, G + 2, v, "polished_blackstone_brick_wall")
        c.set(7, G + 3, v, "lantern", hanging=False)


# ====================================================================== tanque
def tanque(c):
    def anel(r0, r1):
        return [(u, v) for u in range(TU - 10, TU + 11) for v in range(TV - 10, TV + 11) if r0 < math.hypot(u - TU, v - TV) <= r1]
    casca = anel(TR - 1.1, TR)
    miolo = anel(-1, TR - 1.1)
    for u, v in miolo + casca:
        for y in range(G + 1, min(H, TOPO_TANQUE + 5)):
            c.set(u, y, v, "air")
    for u, v in miolo:
        t = A.ruido(u, v, 2.5, 61)
        c.set(u, G, v, "waxed_oxidized_cut_copper" if t > .66 else "polished_blackstone_bricks")

    def brecha(u, y, v):
        if v > TV - 2:
            return False
        h = y - G
        if h <= 6:
            meia = 2.6
        else:
            meia = {7: 3.0, 8: 3.8, 9: 4.8, 10: 5.8, 11: 5.2, 12: 6.2, 13: 7.0, 14: 7.4, 15: 6.8, 16: 7.4, 17: 7.2, 18: 6.2,
                    19: 6.8, 20: 6.0, 21: 4.8, 22: 5.0, 23: 3.6, 24: 2.4, 25: 1.2}.get(h, -1)
            if meia > 0:
                meia += round((A.ruido(u * 3.1, y * 2.3, 1.6, 62) - .5) * 3.4)      # borda serrilhada
        return abs(u - TU) <= meia

    for u, v in casca:
        ang = math.atan2(v - TV, u - TU)
        quebra = TOPO_TANQUE - int(max(0, A.ruido(ang * 9, 3, 2.0, 63) - .55) * 9)
        for y in range(G + 1, TOPO_TANQUE + 1):
            if brecha(u, y, v):
                continue
            h = y - G
            if h <= 2:
                b = OXI if h == 1 else "waxed_exposed_copper"
            elif y == TOPO_TANQUE or h == TOPO_TANQUE - G - 1 and y <= quebra:
                b = "waxed_exposed_copper" if y <= quebra else None
            elif y > quebra:
                b = None
            elif h == 14 and v >= TV - 2:
                b = "waxed_exposed_cut_copper"
            elif v > TV + 3 and h <= 24 + int(A.ruido(u, 1, 2, 65) * 3):
                b = "deepslate_tiles"                            # o fundo vazio e escuro
            else:
                b = VIDRO_TANQUE
            if b:
                c.set(u, y, v, b)
        if (abs(u - TU), abs(v - TV)) in ((8, 0), (7, 4)) and v >= TV - 2:
            for y in range(G + 1, TOPO_TANQUE + 1):
                if y <= quebra:
                    c.set(u, y, v, "waxed_exposed_cut_copper")
    for u, v in anel(TR, TR + .9):                               # beirada de cima
        if y_ok := (abs(u - TU) > 3 or v > TV):
            c.slab(u, TOPO_TANQUE, v, "waxed_exposed_cut_copper_slab", cima=True)
    for u, v in ((TU - 4, TV + 3), (TU - 3, TV + 4), (TU + 4, TV + 3), (TU + 3, TV + 2), (TU, TV + 6)):
        c.set(u, G + 1, v, "waxed_oxidized_copper")
    c.set(TU, G + 2, TV + 6, "waxed_oxidized_copper")
    for u in (TU - 2, TU + 2):                                   # correntes do que estava preso
        for y in range(G + 8, TOPO_TANQUE):
            c.set(u, y, TV + 3, "waxed_oxidized_copper_chain", pillar_axis="y")
        c.set(u, TOPO_TANQUE, TV + 3, "waxed_exposed_cut_copper")
        for v in range(TV + 3, TV + 9):
            if math.hypot(u - TU, v - TV) <= TR - 1.1:
                c.set(u, TOPO_TANQUE, v, "waxed_exposed_cut_copper")
    c.m["saida"] = ((TU - 2, G + 1, TV - 8), (TU + 2, G + 6, TV - 6))


def cascatas(c):
    """o líquido que endureceu ao vazar: duas cortinas largas da brecha até a beira da arena"""
    lados = ((-1, ("cyan", "cyan", "cyan", "light_blue", "cyan", "cyan"), "sea_lantern", (16, 18, 17, 14, 11, 7)),
             (1, ("orange", "orange", "yellow", "orange", "orange", "orange"), "ochre_froglight", (14, 17, 16, 13, 10, 6)))
    for sinal, cores, luz, labios in lados:
        for i, cor in enumerate(cores):
            du = 3 + i
            u = TU + sinal * du
            face = min(43, int(math.ceil(TV - math.sqrt(max(0, TR * TR - du * du)))))
            labio = labios[i]
            vidro = cor + "_stained_glass"
            perfil = {face + 1: labio, face: labio, face - 1: labio * 2 // 3, face - 2: labio // 2, face - 3: labio // 4}
            for v, alt in perfil.items():
                if v < 40:
                    continue
                if v == 40:
                    alt = min(alt, 5 - i % 2)          # alto demais para virar escada
                for y in range(G + 1, G + alt + 1):
                    c.set(u, y, v, vidro)
                c.set(u, G, v, vidro)
                c.set(u, G - 1, v, luz)
                if alt > 6 and i in (1, 2) and v < face:
                    c.set(u, G + alt // 2, v, luz)
            for v in (40, 39):                                   # poça rente onde o líquido parou
                if v == 40 or A.ruido(u, v, 1.5, 66) > .45:
                    if c.vazio(u, G + 1, v):
                        c.set(u, G, v, vidro)
                        c.set(u, G - 1, v, luz)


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
    for cu, cv, topo, passo, para in ((49, 59, G + 37, 11, 1), (58, 52, G + 34, 10, -1), (63, 43, G + 29, 11, 1)):
        base = P - 4
        for y in range(base, topo + 1):
            u = cu + para * (max(0, y - P) // passo)
            offs = range(-1, 3)
            boca = y >= topo - 1
            if boca:
                offs = range(-2, 4)
            a0, a1 = offs[0], offs[-1]
            for a in offs:
                for b in offs:
                    if boca and a in (a0, a1) and b in (a0, a1):
                        continue
                    if boca and a0 < a < a1 and a0 < b < a1:
                        c.set(u + a, y, cv + b, "air" if y == topo else "blackstone")
                        continue
                    if y == topo and c.r.random() < .08:
                        continue
                    c.set(u + a, y, cv + b, "polished_blackstone_bricks" if y == topo - 3 else TIJOLO)
        c.m["fumaca"].append((u + 1, topo + 1, cv + 1))


def canos(c):
    # tronco que sai do tanque para as chaminés e para o prédio
    c.cano((45, G + 12, 50), (53, G + 12, 50))
    c.junta((53, G + 12, 50))
    c.cano((53, P + 2, 50), (53, G + 11, 50))
    for u, v, topo in ((51, 45, G + 21), (22, 43, G + 20)):
        for y in range(P, topo):
            c.set(u, y, v, "waxed_oxidized_copper" if y % 5 else "waxed_exposed_chiseled_copper")
        c.junta((u, topo, v))
    # raízes de cano: saem do paredão e entram no chão
    lados = [(v, ESQ[v - AV0], -1) for v in (14, 20, 27)] + [(v, DIR[v - AV0], 1) for v in (17, 23, 32)]
    for v, k, s_ in lados:
        parede = (AU0 - k - 1) if s_ < 0 else (AU1 + k + 1)
        u = parede - s_
        if k < 2 or c.get(u, G, v) and "glass" in c.get(u, G, v):
            continue
        alto = G + 2 + (v % 3)
        for y in range(G + 1, alto + 1):
            c.set(u, y, v, "waxed_oxidized_copper" if y < alto else "waxed_exposed_copper")
        c.set(parede, alto, v, "waxed_oxidized_copper")
    # entulho no pé dos paredões
    for u, v in sorted(REGIAO):
        if AU0 - 1 <= u <= AU1 + 1 and AV0 - 1 <= v <= AV1 + 1 or (30 <= u <= 42 and v < 10) or (27 <= u <= 45 and v > 38):
            continue
        if c.get(u, G, v) and "glass" not in c.get(u, G, v) and c.vazio(u, G + 1, v) and c.r.random() < .2:
            if any((u + a, v + b) not in REGIAO for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                c.slab(u, G + 1, v, "cobbled_deepslate_slab" if c.r.random() < .6 else "blackstone_slab")


def lamina(c, u, y, v, du, dv, alto, base, cor):
    """prisma reto: uma direção só, seção que só diminui (3x3, 2x2) e ponta de 1 bloco com 2 de altura.
    A face esquerda num tom, o resto no vizinho. Devolve as células."""
    corpo, clara = CRISTAL[cor]
    cel, ant = {}, []
    for k in range(alto - 2):
        lado = 3 if base == 3 and k < (alto - 2) * .7 else 2
        x0 = int(math.floor(u + du * k - (lado - 1) / 2 + .5))
        z0 = int(math.floor(v + dv * k - (lado - 1) / 2 + .5))
        ant = [(x, z) for x in range(x0, x0 + lado) for z in range(z0, z0 + lado)]
        for x, z in ant:
            cel[x, y + k, z] = clara if x == x0 else corpo
    xs, zs = sorted({p[0] for p in ant}), sorted({p[1] for p in ant})
    px, pz = xs[0] if du < 0 else xs[-1], zs[0] if dv < 0 else zs[-1]      # a ponta segue para o lado da inclinação
    for k in range(alto - 2, alto):
        cel[px, y + k, pz] = corpo
    for p, b in cel.items():
        c.set(*p, b)
    return cel


def feixe(c, u, y, v, cor, laminas):
    """lâminas do mesmo pé, muito abertas e de alturas bem diferentes; a maior por último"""
    pe = {(a, b) for a in (-1, 0, 1) for b in (-1, 0, 1)}
    for x, z, *_ in laminas:                                     # o calço de rocha até o pé de cada lâmina
        pe |= {(a, 0) for a in range(min(0, x), max(0, x) + 2)} | {(x, b) for b in range(min(0, z), max(0, z) + 1)}
    for a, b in sorted(pe):
        t = c.topo_de(u + a, v + b, y - 1)
        for q in range(max(t + 1, y - 5), y):
            c.set(u + a, q, v + b, ROCHA_ESC)
        if abs(a) <= 1 and abs(b) <= 1:
            c.set(u + a, y, v + b, ROCHA_ESC)
    fins = [lamina(c, u + x, y, v + z, du, dv, alto, base, cor) for x, z, du, dv, alto, base in laminas]
    # folga entre as metades de cima (para conferir)
    altos = [[p for p in f if p[1] >= y + (max(q[1] for q in f) - y) * .5 + 1] for f in fins]
    folga = min(max(abs(a[i] - b[i]) for i in range(3)) for n, f in enumerate(altos) for g in altos[n + 1:] for a in f for b in g)
    tudo = [p for f in fins for p in f]
    c.m["cristais"].append(dict(elemento="raio" if cor == "arcano" else cor, cor=cor, folga=folga,
                                de=(min(p[0] for p in tudo), y, min(p[2] for p in tudo)),
                                ate=(max(p[0] for p in tudo), max(p[1] for p in tudo), max(p[2] for p in tudo))))


def leque(alto, k=1.0):
    n = lambda f: max(6, int(round(f * alto)))
    return [(-4, -3, -.8 * k, -.25, n(.5), 2), (4, -3, .85 * k, -.25, n(.46), 2), (-4, 1, -.45 * k, .15, n(.77), 3),
            (4, 1, .5 * k, .15, n(.66), 3), (0, 0, 0, 0, alto, 3)]


def cristais(c):
    feixe(c, 6, P + 14, 48, "arcano", leque(14, .9))                # roxo no telhado da torre
    feixe(c, 15, P + 14, 54, "fogo", leque(13, .9))                 # vermelho no meio do prédio
    feixe(c, 25, P + 13, 60, "gelo", leque(13, .85))                 # ciano junto do tanque
    for y in range(P - 1, G + 17):                                   # agulha de rocha à direita do tanque
        r = 2 if y < G + 13 else 1
        for a in range(-r, r + 1):
            for b in range(-r, r + 1):
                if abs(a) + abs(b) <= r + 1 and c.vazio(56 + a, y, 43 + b):
                    c.set(56 + a, y, 43 + b, ROCHA_ESC)
    feixe(c, 56, G + 17, 43, "raio", leque(14, 1.0))
    feixe(c, 6, c.topo_de(6, 29) + 1, 29, "arcano", leque(12, .8))   # encosta da esquerda
    feixe(c, 7, c.topo_de(7, 17) + 1, 17, "gelo", leque(11, .7))


def brotos(c):
    """um feixe pequeno ao pé do paredão junto de cada poça: anuncia o elemento na própria arena"""
    for v, lado, cor in ((24, -1, "arcano"), (25, 1, "fogo"), (36, -1, "gelo"), (36, 1, "raio")):
        k = (ESQ if lado < 0 else DIR)[v - AV0]
        u = (AU0 - k) if lado < 0 else (AU1 + k)
        u += 1 if lado < 0 else -1
        u = min(u, AU0 - 2) if lado < 0 else max(u, AU1 + 2)
        feixe(c, u, G + 1, v, cor, [(0, -2, 0, -.75, 4, 2), (0, 2, 0, .75, 5, 2), (0, 0, 0, 0, 9, 2)])


def mato(c):
    """árvores escuras e troncos secos na borda, fora do caminho"""
    def base_de(u, v):
        for y in range(G + 30, -1, -1):
            if not c.vazio(u, y, v):
                return y
        return -1
    for u, v, alt in ((3, 9, 9), (2, 24, 11), (4, 37, 8), (66, 6, 9), (67, 47, 12), (63, 62, 10), (52, 65, 8),
                      (43, 67, 11), (64, 56, 7), (4, 15, 8)):
        base = base_de(u, v)
        if base < 0 or base > P:
            continue
        for k in range(1, alt):
            c.set(u, base + k, v, "dark_oak_log", pillar_axis="y")
        for k in range(alt // 3, alt + 2):
            r = max(0, int(round((alt + 1 - k) * .36 + (.7 if k % 2 else 0))))
            r = min(r, 3)
            for a in range(-r, r + 1):
                for b in range(-r, r + 1):
                    if abs(a) + abs(b) <= r + (r > 1) and c.vazio(u + a, base + k, v + b) and (u + a, v + b) not in TABULEIRO:
                        c.set(u + a, base + k, v + b, "spruce_leaves")
    for u, v, alt in ((9, 9, 6), (1, 31, 8), (68, 9, 7), (49, 3, 4), (66, 63, 9), (47, 63, 6)):
        base = base_de(u, v)
        if base < 0 or base > P:
            continue
        for k in range(1, alt):
            c.set(u, base + k, v, "dark_oak_log", pillar_axis="y")
        for dx, dz, k in ((1, 0, alt - 2), (-1, 0, alt - 1), (0, 1, alt - 3)):
            c.set(u + dx, base + k, v + dz, "dark_oak_fence")
            c.set(u + 2 * dx, base + k, v + 2 * dz, "dark_oak_fence")


def furos(c):
    """três rombos no telhado, com os caibros à mostra"""
    for cu, cv, ru, rv, ymin in ((19.5, 47.5, 2.6, 2.8, P + 11), (25.0, 49.0, 2.4, 3.4, P + 11), (12.8, 46.8, 2.6, 2.6, P + 13)):
        for u in range(int(cu - ru - 1), int(cu + ru + 2)):
            for v in range(int(cv - rv - 1), int(cv + rv + 2)):
                if ((u - cu) / ru) ** 2 + ((v - cv) / rv) ** 2 + (A.ruido(u, v, 1.4, 77) - .5) * .9 > 1.0:
                    continue
                tops = [y for y in range(ymin, H) if not c.vazio(u, y, v)]
                for y in tops:
                    c.tira(u, y, v)
                if tops and v % 3 == 0:
                    c.set(u, max(tops) - 1, v, "dark_oak_log", pillar_axis="x")


def livra_passarelas(c):
    """nada do que veio depois (cristais, rocha) fica na altura de quem anda no tabuleiro"""
    for (u, v), h in sorted(TABULEIRO.items()):
        if 16 <= u <= 20 and v <= 4 or u >= 55 and v <= 13:      # ali as escadas já desenharam o próprio vão
            continue
        for y in (h + 1, h + 2):
            n = c.get(u, y, v)
            if n not in (None, "air") and not n.endswith(("fence", "lantern", "door", "leaves")):
                c.set(u, y, v, "air")


def guarda(c):
    """fecha com restos de parapeito (cerca) todo ponto por onde se desceria ou subiria a pé entre a arena e o entorno,
    fora a boca. Devolve quantos colocou."""
    fecha = {(u, v) for u in range(BOCA[0], BOCA[1] + 1) for v in (5, 6, 7)}

    def zona(u, h, v):
        return ((u, v) in REGIAO or no_tanque(u, v, .5)) and h <= G + 5 or 27 <= u <= 45 and 39 <= v <= 45 and h <= G + 5

    total = 0
    for _ in range(40):
        pos, escadas = alturas(A.vista_a_pe(c))
        ruins = set()
        for ini, de_dentro in ((c.m["entrada"], False), ((ACU, G + 1, ACV), True)):
            a = (ini[0], float(ini[1]), ini[2])
            visto, fila = {a}, [a]
            for x, h, z in fila:
                viz = [(x + dx, g, z + dz) for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)) if (x + dx, z + dz) not in fecha
                       for g in pos.get((x + dx, z + dz), ()) if -3 <= g - h <= 1.25]
                viz += [(x, g, z) for g in pos.get((x, z), ()) if abs(g - h) <= 1.01 and ((x, int(h), z) in escadas or (x, int(g), z) in escadas)]
                for q in viz:
                    if zona(*q) != de_dentro:          # atravessou a fronteira
                        par = (q, (x, h, z)) if de_dentro else ((x, h, z), q)
                        # nunca em cima da passarela: aí a cerca vai do outro lado do desnível
                        ruins.add(par[1] if (par[0][0], par[0][2]) in TABULEIRO and par[0][1] >= TABULEIRO[par[0][0], par[0][2]] else par[0])
                    elif q not in visto:
                        visto.add(q)
                        fila.append(q)
        ruins = {(u, int(h), v) for u, h, v in ruins if not (AU0 <= u <= AU1 and AV0 <= v <= AV1 and h <= G + 4)}
        if not ruins:
            break
        print("  guarda em", sorted(ruins))
        for u, y, v in sorted(ruins):
            if 25 <= u <= 47 and 39 <= v <= 43:
                vidro = "cyan_stained_glass" if u < TU else "orange_stained_glass"
                for k in (0, 1):
                    c.set(u, y + k, v, vidro)
            else:
                c.set(u, y, v, "dark_oak_fence")
            total += 1
    c.m["guarda"] = total
    return total


# ====================================================================== montagem
def montar():
    c = Lab()
    terreno(c)
    arena(c)
    pocas(c)
    predio(c)
    furos(c)
    passarelas(c)
    escadas(c)
    acesso_esquerdo(c)
    casinha(c)
    interiores(c)
    c.vela(6, P + 1, 44, 2)
    tanque(c)
    cascatas(c)
    chamines(c)
    canos(c)
    cristais(c)
    brotos(c)
    coberturas(c)
    mato(c)
    livra_passarelas(c)
    c.m.update(entrada=(7, G + 1, 3))
    print("parapeitos partidos colocados pela guarda:", guarda(c))
    A.abrir_ar(c, dentro_base, G + 1, P + 8)
    A.ligar(c)
    c.m.update(entrada=(7, G + 1, 3), entrada_casinha=(59, G + 1, 1), centro=(ACU, G + 1, ACV), chefe=(TU, G + 1, TV), casinha_porta=(57, P + 1, 24),
               mirante=(21, P + 1, 5), mirante_fundo=(20, P + 1, 39), sala_torre=(10, P + 1, 47), escritorio=(10, P + 7, 49),
               oficina=(21, P + 1, 49), escondido=(24, P + 1, 55))
    return c


# ====================================================================== checagens e exportação
def checar(c):
    erros = A.checar_base(c, NOME, G)
    m = c.m
    # arena: piso cheio e plano; livre fora das coberturas
    cob = {(u, y, v) for a, b in m["coberturas"] for u in range(a[0], b[0] + 1) for y in range(a[1], b[1] + 1) for v in range(a[2], b[2] + 1)}
    buracos = [(u, v) for u in range(AU0, AU1 + 1) for v in range(AV0, AV1 + 1) if not A.cheio(c.get(u, G, v))]
    obst = [(u, y, v, c.get(u, y, v)) for u in range(AU0, AU1 + 1) for v in range(AV0, AV1 + 1) for y in range(G + 1, P)
            if (u, y, v) not in cob and not c.vazio(u, y, v)]
    print(f"arena {AU1 - AU0 + 1}x{AV1 - AV0 + 1}: buracos {len(buracos)}, obstáculos {len(obst)}", buracos[:4], obst[:8])
    erros += len(buracos) + len(obst)
    retos = {}
    for nome, lista in (("esquerda", ESQ), ("direita", DIR), ("frente", FRENTE), ("fundo", FUNDO_)):
        maior = atual = 0
        for i, k in enumerate(lista):
            atual = atual + 1 if i and k == lista[i - 1] else 1
            maior = max(maior, atual)
        retos[nome] = (maior, min(lista), max(lista))
    print("contorno (maior trecho reto, menor e maior recuo):", retos)
    erros += sum(r[0] > 8 for r in retos.values())
    a, b = m["saida"]
    tapa = [(u, y, v, c.get(u, y, v)) for u in range(a[0], b[0] + 1) for y in range(a[1], b[1] + 1) for v in range(a[2], TV + 1) if not c.vazio(u, y, v)]
    print("saída do tanque 5x6 livre:", not tapa, tapa[:6])
    erros += len(tapa)
    print("cristais, folga entre as pontas:", [(g["cor"], g["folga"]) for g in m["cristais"]])
    # caminho a pé
    alc = A.alcance(c, m["entrada"])
    alvos = {k: m[k] for k in ("entrada_casinha", "centro", "chefe", "casinha_porta", "mirante", "mirante_fundo", "sala_torre", "escritorio", "oficina", "escondido")}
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
    saiu = [(u, h, v) for u, h, v in dentro if not (((u, v) in REGIAO or no_tanque(u, v, .5) or 27 <= u <= 45 and 39 <= v <= 45) and h <= G + 5)]
    print(f"boca fechada: entra por outro lado {len(entrou)}, sai {len(saiu)}", entrou[:4], sorted(saiu)[:8])
    erros += len(entrou) + len(saiu)
    # sem passar pela descida não se chega à boca
    desce = {(u, v) for u in (21, 22) for v in (2, 3)}
    alt = A.andar(vista, (m["entrada"][0], float(m["entrada"][1]), m["entrada"][2]), bloqueio=desce)
    atalho = (ACU, float(G + 1), ACV) in alt
    print("arena alcançável sem a descida da passarela:", atalho)
    erros += atalho
    # nada na frente do tanque, de cima a baixo (só as cascatas)
    frente = [(u, y, v, c.get(u, y, v)) for u in range(25, 48) for v in range(AV1 + 1, TV - 8) for y in range(G + 6, TOPO_TANQUE + 1)
              if not c.vazio(u, y, v) and "glass" not in c.get(u, y, v) and "froglight" not in c.get(u, y, v) and c.get(u, y, v) != "sea_lantern"]
    deck = [(u, v) for u, v in TABULEIRO if 25 <= u <= 47 and v >= 30]
    print(f"frente do tanque: blocos na frente {len(frente)}, passarela no trecho {len(deck)}", frente[:8])
    erros += len(frente) + len(deck)
    # luz nos interiores
    caixas = [(6, P + 1, 44, 14, P + 4, 54), (6, P + 7, 44, 14, P + 9, 54), (16, P + 1, 46, 26, P + 3, 52), (17, P + 1, 54, 26, P + 3, 56),
              (58, P + 1, 18, 67, P + 5, 30)]
    escuros = A.cantos_escuros(c, caixas, minimo=7)
    print("cantos escuros (<7) no interior:", len(escuros), escuros[:8])
    erros += len(escuros)
    soltos_luz = luzes_invisiveis(c, alc)
    m["luzes_invisiveis"] = soltos_luz
    print("pontos de luz invisível para o código:", len(soltos_luz))
    ocupadas = [p for p in soltos_luz + [q for q, _ in luzes_cristais(c)] if not c.vazio(*p)]
    crus = sorted({n for n, _ in c.g.b.values() if ("copper" in n or "lightning_rod" in n) and "waxed" not in n})
    neve = [n for n, _ in c.g.b.values() if "snow" in n]
    print("luz em célula ocupada:", len(ocupadas), "| cobre sem cera:", crus, "| neve:", len(neve))
    erros += len(ocupadas) + len(crus) + len(neve)
    return erros


def luzes_cristais(c):
    """duas células de ar à frente de cada feixe, para o código pôr fendas:luz_* (os cristais não emitem luz sozinhos)"""
    out = []
    for g in c.m["cristais"]:
        (u0, y0, v0), (u1, y1, v1) = g["de"], g["ate"]
        for a in (.25, .75):
            u, y, v = int(u0 + (u1 - u0) * a), int(y0 + (y1 - y0) * .5), v0
            while v > 0 and not c.vazio(u, y, v):
                v -= 1
            while v < D - 1 and c.vazio(u, y, v + 1):
                v += 1
            out.append(((u, y, v), g["cor"]))
    return out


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
    for p in m["pocas"]:                       # a cascata pode ter coberto a beira de uma poça
        p["celulas"] = [q for q in p["celulas"] if c.get(*q) == p["bloco"]]
    marcos = {
        "chests": [rel(c.baus["escondido"]), rel(c.baus["casinha"])], "boss": rel(m["chefe"]), "guards": [], "entrance": rel(m["entrada"]), "entrada_casinha": rel(m["entrada_casinha"]),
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
            ((19, G + 2, 11), "verde"), ((50, G + 2, 11), "laranja"), ((18, G + 2, 35), "gelo"), ((52, G + 2, 34), "ambar"),
            ((TU, G + 8, TV), "verde"), ((TU - 4, G + 6, 41), "gelo"), ((TU + 4, G + 6, 41), "ambar"), ((61, P + 4, 24), "ambar"))],
        "luzes_invisiveis": [rel(p) for p in m["luzes_invisiveis"]],
        "luzes_cristais": [{**rel(p), "cor": cor} for p, cor in luzes_cristais(c)],
        "coberturas": [caixa(a, b) for a, b in m["coberturas"]],
        "mirantes": [rel(m["mirante"]), rel(m["mirante_fundo"])],
    }
    (VIL / f"{NOME}_marcos.json").write_text(json.dumps(marcos, ensure_ascii=False, separators=(",", ":")) + "\n")
    A.gravar_layout(NOME, lay, 47)
    A.resumo(c, NOME, pecas)
    print("RESULTADO:", "OK" if not erros else f"{erros} ERRO(S)")
    return erros


if __name__ == "__main__":
    sys.exit(1 if exportar() else 0)
