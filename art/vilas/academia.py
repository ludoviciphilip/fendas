"""Academia de magia (concept docs/concept/magia_mundo/academia_1_1.webp; o anel partido vem da academia_2_1).

Desenhada inteira numa grade só e fatiada em peças de até 32³ (academia_<i>_<j>_<k>).
Coordenadas do desenho: (u, y, v) com u = esquerda->direita da concept, v = frente->fundo, y = 0 camada do chão.
No arquivo/jogo: x = W-1-u, z = v. O pátio fica no alto do penhasco, em y = P.

Gera: peças .mcstructure, academia_layout.json, academia_marcos.json e src/world/academia_dados.ts.
    /usr/bin/python3 art/vilas/academia.py            # exporta e confere
    /usr/bin/python3 art/vilas/academia.py previas    # + folhas em art/vilas/previews
"""
import json, math, random, sys
from functools import lru_cache
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from estr_comum import AIR, ROOT, VIL, Build, andar, checar_peca, finalizar, girar

W, H, D = 96, 74, 88                    # W = largura do desenho original
MG, MD = 24, 6                          # margens: esquerda (agulhas e pontes) e direita (rocha da ruína)
GW = W + MG + MD                        # largura da grade no arquivo
U0 = W + MD - 1                         # x do arquivo = U0 - u
P = 19                                  # piso do pátio
CX, CZ = GW // 2, 44                    # célula do centro do sítio (x, z do arquivo)

LADO = {"L": "e", "R": "w", "F": "n", "B": "s"}
CARD = {"L": "east", "R": "west", "F": "north", "B": "south"}
TINTA = {"L": (1, 0), "R": (-1, 0), "F": (0, -1), "B": (0, 1)}   # (du, dv)

WALL = {"tuff_bricks": 70, "deepslate_bricks": 18, "stone_bricks": 12}
ROCK = {"deepslate": 46, "cobbled_deepslate": 28, "blackstone": 18, "tuff": 8}
ROOF = {"blue_concrete": 85, "blue_wool": 15}
RUIN = {"deepslate_bricks": 45, "cracked_deepslate_bricks": 25, "cobbled_deepslate": 12, "polished_blackstone_bricks": 18}
TRIM = "polished_deepslate"
LUZ = "shroomlight"


class Mundo:
    def __init__(self):
        self.g = Build("academia", GW, H, D)
        self.r = random.Random(1518)
        self.soltos = set()      # blocos que flutuam de propósito (anel, destroços)
        self.marcos = []         # (tipo, u, y, v, extra)
        self.rocha = set()       # (u, y, v) do penhasco
        self.oco = set()         # (x, y, z) do miolo vazio do rochedo

    # ---------- primitivas em (u, y, v) ----------
    def x(self, u):
        return U0 - u

    def ok(self, u, y, v):
        return -MG <= u < W + MD and 0 <= y < H and 0 <= v < D

    def set(self, u, y, v, b, **st):
        if not self.ok(u, y, v):
            return
        if isinstance(b, dict):
            b = self.r.choices(list(b), list(b.values()))[0]
        self.g.set(self.x(u), y, v, b, **st)

    def get(self, u, y, v):
        n = self.g.get(self.x(u), y, v)
        return n[10:] if n else None

    def box(self, u0, y0, v0, u1, y1, v1, b, **st):
        for u in range(u0, u1 + 1):
            for y in range(y0, y1 + 1):
                for v in range(v0, v1 + 1):
                    self.set(u, y, v, b, **st)

    def ar(self, u0, y0, v0, u1, y1, v1):
        self.box(u0, y0, v0, u1, y1, v1, "air")

    def stair(self, u, y, v, b, alto, top=False):
        if self.ok(u, y, v):
            self.g.stair(self.x(u), y, v, b, LADO[alto], top)

    def slab(self, u, y, v, b, top=False):
        if self.ok(u, y, v):
            self.g.slab(self.x(u), y, v, b, top)

    def lantern(self, u, y, v, pend=False):
        self.set(u, y, v, "lantern", hanging=pend)

    def pendente(self, u, teto, v, comp):
        """corrente do teto (y = teto é o bloco de apoio) até a lanterna"""
        for k in range(1, comp):
            self.set(u, teto - k, v, "iron_chain", pillar_axis="y")
        self.lantern(u, teto - comp, v, True)

    def poste(self, u, y, v, h=2):
        for k in range(h):
            self.set(u, y + k, v, "deepslate_brick_wall")
        self.lantern(u, y + h, v)

    def bau(self, u, y, v, face, tipo="chest"):
        self.set(u, y, v, "chest", **{"minecraft:cardinal_direction": CARD[face]})
        self.marco(tipo, u, y, v)

    def marco(self, tipo, u, y, v, extra=None):
        self.marcos.append((tipo, u, y, v, extra))


# ====================================================================== penhasco
def dist_poly(u, v, poly):
    """0 dentro do polígono; fora, distância até a borda"""
    dentro = False
    best = 1e9
    for i in range(len(poly)):
        (ax, ay), (bx, by) = poly[i], poly[(i + 1) % len(poly)]
        if (ay > v) != (by > v) and u < (bx - ax) * (v - ay) / (by - ay) + ax:
            dentro = not dentro
        dx, dy = bx - ax, by - ay
        t = max(0, min(1, ((u - ax) * dx + (v - ay) * dy) / (dx * dx + dy * dy)))
        best = min(best, math.hypot(u - ax - t * dx, v - ay - t * dy))
    return 0 if dentro else best


PRINCIPAL = [(3, 19), (22, 18), (30, 22), (40, 15), (50, 12.5), (61, 14), (64, 20), (62.5, 28), (62.5, 56), (65, 70), (65, 84), (56, 86), (26, 86), (10, 76), (3, 62), (2, 40)]
RUINA = [(67, 27), (80, 24), (92, 26), (95, 34), (95, 86), (84, 87), (68, 86), (67, 60), (68, 44)]


def ruido(a, b, s, k=0):
    def h(i, j):
        q = math.sin(i * 127.1 + j * 311.7 + k * 74.7) * 43758.5453
        return q - math.floor(q)
    i, j = math.floor(a / s), math.floor(b / s)
    sm = lambda t: t * t * (3 - 2 * t)
    fx, fy = sm(a / s - i), sm(b / s - j)
    return (h(i, j) * (1 - fx) + h(i + 1, j) * fx) * (1 - fy) + (h(i, j + 1) * (1 - fx) + h(i + 1, j + 1) * fx) * fy


def borda(u, v):
    """distância com sinal até a beira do platô (negativa = dentro)"""
    s = 1e9
    for poly in (PRINCIPAL, RUINA):
        d = dist_poly(u, v, poly)
        if d == 0:
            d = -1e9
            for i in range(len(poly)):
                (ax, ay), (bx, by) = poly[i], poly[(i + 1) % len(poly)]
                dx, dy = bx - ax, by - ay
                t = max(0, min(1, ((u - ax) * dx + (v - ay) * dy) / (dx * dx + dy * dy)))
                d = max(d, -math.hypot(u - ax - t * dx, v - ay - t * dy))
        s = min(s, d)
    return s


# (altura, quanto a rocha sai da beira): pé aberto, garganta funda no meio, borda saliente no alto
PERFIL = ((0, 3.5), (2, 2.0), (4, -1.5), (6, -3.2), (8, -1.0), (9, 2.2), (10, 2.0), (12, -3.6), (14, -3.8),
          (15.5, 1.4), (17, 2.4), (30, 1.6))
# fendas verticais fundas e esporões grandes, em (u, v, raio, força): é o que quebra a silhueta de longe
TALHOS = ((27, 14, 5, -7), (44, 11, 4, -6), (66, 24, 4, -5), (83, 23, 4.5, -7), (97, 46, 6, -8), (97, 70, 5, -7),
          (1, 74, 6, -5), (58, 87, 6, -5),
          (8, 22, 5, 3), (36, 12, 5, 4), (55, 11, 4, 3), (74, 24, 5, 5), (93, 27, 5, 4), (99, 58, 6, 5), (97, 83, 6, 4))


def perfil(y):
    for (a, va), (b, vb) in zip(PERFIL, PERFIL[1:]):
        if y <= b:
            return va + (vb - va) * max(0, y - a) / (b - a)
    return PERFIL[-1][1]


def pedra(u, y, v, fundo=False):
    """estratos escuros e claros alternados, com divisas onduladas; reentrância = pedra escura (sombra)"""
    yy = y + (ruido(u, v, 9, 31) - .5) * 3 + (ruido(u + v, y, 3, 32) - .5) * 1.4
    k = ruido(u + y * .7, v - y * .7, 3, 33)
    if fundo or yy < 4:
        return "blackstone" if k < .42 else "cobbled_deepslate" if k > .68 else "deepslate"
    if yy < 7:
        return "tuff" if k > .42 else "deepslate"
    if yy < 8.5:
        return "cobbled_deepslate"
    if yy < 11:
        return "andesite" if k > .6 else "stone" if k > .4 else "tuff"
    if yy < 13.5:
        return "deepslate" if k < .5 else "cobbled_deepslate" if k < .7 else "tuff"
    if yy < 15:
        return "blackstone" if k < .4 else "deepslate"
    return "stone" if k > .58 else "andesite" if k > .42 else "mossy_cobblestone" if k < .3 else "tuff"


def rochar(m, u, y, v, b=None):
    m.set(u, y, v, b or pedra(u, y, v, borda(u, v) < -1.6 and y < P - 2))
    m.rocha.add((u, y, v))


def penhasco(m):
    for u in range(-6, W + MD):
        for v in range(D):
            s = borda(u, v)
            if s > 12:
                continue
            big = (ruido(u, v, 10, 1) - .5) * 7          # contrafortes
            med = (ruido(u, v, 3, 2) - .5) * 2.5
            fenda = -3 if ruido(u, v, 3.2, 9) < .22 else 0
            talho = sum(f * max(0, 1 - (math.hypot(u - a, v - b) / r) ** 2) for a, b, r, f in TALHOS)
            for y in range(P + 1):
                if y == P:
                    ok = s <= 0
                else:
                    off = (perfil(y + (ruido(u, v, 11, 11) - .5) * 4) + big + med + fenda + talho
                           + (ruido(u - v, y * 1.7, 4, 6) - .5) * 2.5)
                    if u < 3 and 14 < v < 62:            # sob as pontes da esquerda o vão é aberto
                        off = min(off, -.5)
                    ok = s <= off or (y >= P - 2 and s <= 0)
                if ok and s > 0 and 62 < u < 68 and 24 < v < 86 and y > 1 + int(ruido(u, v, 3, 3) * 4):
                    ok = False                             # a fenda entre a escola e a ruína
                if ok:
                    rochar(m, u, y, v)
            # cocurutos de rocha passando do nível do pátio, só por fora: quebram a linha reta do topo
            if s > .6 and m.get(u, P - 1, v) not in (None, "air") and not (62 < u < 68):
                alto = max((c[3] * max(0, 1 - math.hypot(u - c[0], v - c[1]) / (c[2] + 1.5))) for c in TALHOS)
                for y in range(P, P + int(alto * (.6 + ruido(u, v, 2, 41) * .9))):
                    rochar(m, u, y, v)


# ====================================================================== agulhas e pontes em arco
AGULHAS = ((-16, 18, P + 15, 11), (-16, 58, P + 23, 13))      # (u, v, topo da torre, telhado)
RAIOS = ((0, 7.0), (3, 4.8), (7, 3.6), (10, 5.2), (12, 3.6), (15, 4.4), (P - 2, 5.6), (P, 6.2))


def agulhas(m):
    for cu, cv, topo, tel in AGULHAS:
        for y in range(P + 1):
            for (a, ra), (b, rb) in zip(RAIOS, RAIOS[1:]):
                if y <= b:
                    r = ra + (rb - ra) * (y - a) / (b - a)
                    break
            for u, v, d in disco(cu, cv, 9):
                if d <= r + (ruido(u + y * .5, v, 2.5, 51) - .5) * (2.6 if y < P - 1 else 0):
                    rochar(m, u, y, v)
        for u, v, d in disco(cu, cv, 6):
            m.set(u, P, v, "polished_tuff" if d > 4.6 else "stone_bricks")
            if d > 5.2:
                m.set(u, P + 1, v, "stone_brick_wall")
        torre(m, cu, cv, topo, 3, tel)
    m.marco("mirante", -12, P + 1, 18)


def arco(m, eixo, a, b, c, y, flecha):
    """ponte de pedra em arco: corre em `eixo` de a até b (apoios), centrada em c; passagem de 3, guarda-corpo nos lados"""
    pos = (lambda i, k: (i, c + k)) if eixo == "u" else (lambda i, k: (c + k, i))
    for i in range(a, b + 1):
        e = min(1, abs(2 * (i - a) / (b - a) - 1))
        q = 1 + int(round(flecha * (1 - math.sqrt(1 - e * e * .97))))
        for k in range(-2, 3):
            u, v = pos(i, k)
            face = abs(k) == 2
            m.set(u, y, v, "polished_andesite" if face else {"stone_bricks": 75, "cracked_stone_bricks": 10, "andesite": 15})
            for j in range(1, q + 1):
                if y - j < 0:
                    break
                # aduelas claras na borda de baixo: o desenho do arco lê de longe
                m.set(u, y - j, v, ("smooth_stone" if j >= q - 1 else "stone_bricks") if face
                      else {"tuff_bricks": 70, "stone_bricks": 30})
            if face:
                m.set(u, y + 1, v, "stone_brick_wall")
                if (i - a) % 5 == 2:
                    m.set(u, y + 2, v, "stone_brick_wall")
                    m.lantern(u, y + 3, v)
            else:
                m.ar(u, y + 1, v, u, y + 4, v)
    for i in (a + (b - a) // 2, ):                         # lampiões sob a chave do arco: o vão lê de noite
        for k in (-2, 2):
            u, v = pos(i, k)
            q = 1
            if m.get(u, y - q - 1, v) in (None, "air"):
                m.lantern(u, y - q - 1, v, True)
    for i in (a, b):                                       # contrafortes nos apoios
        for k in (-3, 3):
            u, v = pos(i, k)
            for j in range(max(0, y - flecha - 2), y + 2):
                m.set(u, j, v, "deepslate_tiles" if j < y else "polished_deepslate")
            m.set(u, y + 2, v, "stone_brick_wall")
            m.lantern(u, y + 3, v)


def pontes_arco(m):
    arco(m, "u", -11, 3, 18, P, 12)             # agulha da frente -> alto da escadaria (a pé), à vista de quem chega
    for u in range(4, 11):                      # patamar até a escada
        for v in range(16, 21):
            for y in range(P - 5 + abs(v - 18), P + 1):
                m.set(u, y, v, "stone_bricks" if y == P else {"tuff_bricks": 60, "deepslate_bricks": 40})
            if 17 <= v <= 19:
                m.ar(u, P + 1, v, u, P + 4, v)
            elif u < 8:
                m.set(u, P + 1, v, "stone_brick_wall")
    arco(m, "u", -13, 8, 58, P + 11, 10)        # agulha de trás -> observatório
    arco(m, "v", 21, 38, -16, P + 9, 8)         # entre as duas agulhas: dois arcos e um pilar no meio
    arco(m, "v", 38, 55, -16, P + 9, 8)
    for u in range(-18, -13):
        for v in range(36, 41):
            for y in range(P + 9):
                canto = abs(u + 16) == 2 and abs(v - 38) == 2
                if y < 4 or not canto:
                    rochar(m, u, y, v) if y < 4 else m.set(u, y, v, {"tuff_bricks": 60, "deepslate_bricks": 40})
    for du, dv, cu, cv, y in ((0, 1, 9, 58, P + 11), (0, 1, -13, 58, P + 11), (1, 0, -16, 21, P + 9), (1, 0, -16, 55, P + 9)):
        for k in (-1, 0, 1):                    # portas fechadas nas cabeceiras
            for j in (1, 2, 3):
                m.set(cu + k * du, y + j, cv + k * dv, "dark_oak_planks" if k == 0 and j < 3 else "polished_blackstone_bricks")


# ====================================================================== acabamento do rochedo
def rocha_viva(m, u, y, v):
    return (u, y, v) in m.rocha and m.get(u, y, v) not in (None, "air")


def soltar_blocos(m):
    """o ruído do rochedo pode deixar caroços sem ligação: somem"""
    cheios = {p for p, (n, _) in m.g.b.items() if n != AIR}
    visto = {p for p in cheios if p[1] == 0}
    fila = list(visto)
    while fila:
        x, y, z = fila.pop()
        for q in ((x + 1, y, z), (x - 1, y, z), (x, y + 1, z), (x, y - 1, z), (x, y, z + 1), (x, y, z - 1)):
            if q in cheios and q not in visto:
                visto.add(q)
                fila.append(q)
    for u, y, v in list(m.rocha):
        q = (m.x(u), y, v)
        if q in cheios and q not in visto:
            del m.g.b[q]
            m.oco.add(q)
            m.rocha.discard((u, y, v))


def enfeitar_rocha(m):
    """pontas penduradas, raízes, musgo e neve; só ocupa célula que ninguém desenhou"""
    r = random.Random(203)
    livre = lambda u, y, v: m.ok(u, y, v) and m.get(u, y, v) is None
    rocha = sorted(m.rocha)
    # pontas sob as saliências, mais longas onde o ruído manda (saem em grupos)
    for u, y, v in rocha:
        if not (4 <= y <= P - 1 and rocha_viva(m, u, y, v) and livre(u, y - 1, v)):
            continue
        g = ruido(u, v, 3.5, 61)
        if g < .5 or r.random() > .3:
            continue
        n = r.randint(2, 4) + int((g - .5) * 14)
        for k in range(1, n + 1):
            if y - k < 2 or not livre(u, y - k, v):
                break
            rochar(m, u, y - k, v)
            if k <= n // 2:                                 # ponta grossa em cima, fina embaixo
                for a, b in ((1, 0), (0, 1), (-1, 0)):
                    if livre(u + a, y - k, v + b) and r.random() < .5:
                        rochar(m, u + a, y - k, v + b)
    # raízes em tufos, tortas, saindo de debaixo da borda
    cand = []
    for u, y, v in rocha:
        if y in (P - 2, P - 3) and rocha_viva(m, u, y, v):
            for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                if livre(u + a, y, v + b):
                    cand.append((u + a, y, v + b, a, b))
    r.shuffle(cand)
    feitas = []
    for u, y, v, a, b in cand:
        if len(feitas) >= 20:
            break
        if any(math.hypot(u - c, v - d) < 9 for c, d in feitas) or not livre(u, y, v):
            continue
        feitas.append((u, v))
        for fio in (-1, 0, 1):
            p = [u + abs(b) * fio, y - abs(fio), v + abs(a) * fio]
            if not livre(*p) or not (rocha_viva(m, p[0] - a, p[1], p[2] - b) or fio):
                continue
            for k in range(r.randint(3, 7) + (3 if fio == 0 else 0)):
                m.set(*p, "mangrove_roots" if k > 2 else "dark_oak_wood")
                fim = p
                prox = [p[0], p[1] - 1, p[2]]
                if r.random() < .3:                          # entorta para o lado (ligado por face)
                    lado = [p[0] + abs(b) * r.choice((-1, 1)), p[1], p[2] + abs(a) * r.choice((-1, 1))]
                    if livre(*lado):
                        m.set(*lado, "mangrove_roots")
                        prox = [lado[0], lado[1] - 1, lado[2]]
                if prox[1] < 2 or not livre(*prox):
                    break
                p = prox
            if livre(fim[0], fim[1] - 1, fim[2]):
                m.set(fim[0], fim[1] - 1, fim[2], "hanging_roots")
    # musgo e neve nos patamares (fora do platô): manchas largas, não salpicos
    for u, y, v in sorted(m.rocha):
        if not (3 <= y < P and rocha_viva(m, u, y, v) and livre(u, y + 1, v)) or borda(u, v) <= -1:
            continue
        q = ruido(u, v, 8, 7)
        if y >= 13 and q > .64:
            m.set(u, y, v, "snow")
        elif q < .42:
            m.set(u, y, v, "moss_block")
        if y >= 9 and q > .56 and ruido(u, v, 2, 8) > .45 and livre(u, y + 1, v):
            m.set(u, y + 1, v, "snow_layer", height=0, covered_bit=False)


def ocar(m):
    """o miolo do rochedo, que ninguém vê, vira vazio (casca de 3): menos blocos para assentar"""
    s = {p for p in m.rocha if m.get(*p) not in (None, "air")}
    a = {(u, y, v) for u, y, v in s if 1 <= y <= P - 3 and all((u + k, y, v) in s for k in (-3, -2, -1, 1, 2, 3))}
    b = {(u, y, v) for u, y, v in a if all((u, y, v + k) in a for k in (-3, -2, -1, 1, 2, 3))}
    for u, y, v in b:
        if all((u, y + k, v) in s for k in (-2, -1, 1, 2)):
            m.set(u, y, v, "air")
            m.oco.add((m.x(u), y, v))


def pinheiro(m, u, v, alt):
    base = 0
    while m.get(u, base, v) not in (None, "air"):
        base += 1
    if base > P - 4 or base + alt + 2 >= H or any(m.get(u, y, v) is not None for y in range(base, base + alt + 3)):
        return
    for y in range(base, base + alt):
        m.set(u, y, v, "spruce_log", pillar_axis="y")
    for k in range(alt - 1):
        r = (alt - k) * .34 + (.9 if k % 2 == 0 else 0)
        for a, b, d in disco(u, v, min(r, 3)):
            y = base + 2 + k
            if m.get(a, y, b) in (None, "air"):
                m.set(a, y, b, "spruce_leaves", persistent_bit=True, update_bit=False)
    for y in (base + alt + 1, base + alt + 2):
        m.set(u, y, v, "spruce_leaves", persistent_bit=True, update_bit=False)


def mata(m):
    r = random.Random(77)
    feitos = []
    for _ in range(2400):
        u, v = r.randrange(2, W - 2), r.randrange(3, D - 2)
        d = min(dist_poly(u, v, PRINCIPAL), dist_poly(u, v, RUINA))
        if not .5 < d < 10 or (v < 22 and u < 56) or (58 <= u <= 70 and 28 <= v <= 37) or (u > 70 and v < 30 and 72 < u < 92):
            continue
        if any(math.hypot(u - a, v - b) < 3.8 for a, b in feitos):
            continue
        feitos.append((u, v))
        pinheiro(m, u, v, r.randint(6, 11))


def fendas_rochedo(m):
    """sulcos verticais nas faces do penhasco (o topo fica inteiro, então nada se solta)"""
    for u in range(W):
        for v in range(D):
            perto = any(min(dist_poly(u + a, v + b, PRINCIPAL), dist_poly(u + a, v + b, RUINA)) > 0 or not (0 <= u + a < W and 0 <= v + b < D)
                        for a in (-2, 0, 2) for b in (-2, 0, 2))
            dentro = min(dist_poly(u, v, PRINCIPAL), dist_poly(u, v, RUINA)) == 0
            q = ruido(u, v, 2.3, 9)
            if not (perto and dentro) or q > .46:
                continue
            fundo = 1 if q < .3 else 4 + int(ruido(u, v, 3, 10) * 6)
            for y in range(fundo, P - 2):
                if m.get(u, y, v) in ("deepslate", "cobbled_deepslate", "blackstone", "moss_block"):
                    m.set(u, y, v, "air")


def parapeito(m):
    """mureta clara na beira do platô principal, com lampiões"""
    n = 0
    for u in range(W):
        for v in range(D):
            if dist_poly(u, v, PRINCIPAL) != 0 or m.get(u, P + 1, v) not in (None, "air") or (10 <= u <= 16 and v < 22) or (u >= 58 and 30 <= v <= 35):
                continue
            if any(dist_poly(u + a, v + b, PRINCIPAL) > 0 for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                n += 1
                if n % 7 == 0:
                    m.poste(u, P + 1, v, 2)
                else:
                    m.set(u, P + 1, v, "stone_brick_wall")


# ====================================================================== escadaria de entrada
ROTA = [(48, 0), (45, 4), (36, 6), (24, 6), (16, 10), (13, 14), (13, 19)]


def escadaria(m):
    seg, total = [], 0
    for a, b in zip(ROTA, ROTA[1:]):
        L = math.dist(a, b)
        seg.append((a, b, total, L))
        total += L
    cel = {}
    for u in range(2, 56):
        for v in range(0, 19):      # para na soleira: a ponta redonda murava a passagem
            best = None
            for a, b, s0, L in seg:
                dx, dy = b[0] - a[0], b[1] - a[1]
                t = max(0, min(1, ((u - a[0]) * dx + (v - a[1]) * dy) / (L * L)))
                d = math.hypot(u - a[0] - t * dx, v - a[1] - t * dy)
                if best is None or d < best[0]:
                    best = (d, s0 + t * L, (dx / L, dy / L))
            if best[0] <= 2.9:
                cel[u, v] = best
    alt = lambda s: max(0, min(P, int((s - 2) * P / (total - 9))))
    for (u, v), (d, s, (tx, tv)) in sorted(cel.items()):
        h = alt(s)
        sobe = alt(s + 1) > h or alt(s) > alt(s - 1)
        alto = ("L" if tx < 0 else "R") if False else (("R" if tx > 0 else "L") if abs(tx) >= abs(tv) else ("B" if tv > 0 else "F"))
        # pilares com arcos por baixo
        vao = 2.5 < (s % 9) < 7.5
        for y in range(0, h):
            if vao and h >= 6 and y < h - 3 - (1 if 3.5 < (s % 9) < 6.5 else 2):
                continue
            m.set(u, y, v, {"tuff_bricks": 60, "deepslate_bricks": 40})
        if d <= 1.9:
            if alt(s) > alt(s - 1):
                m.stair(u, h, v, "stone_brick_stairs", alto)
            else:
                m.set(u, h, v, {"stone_bricks": 70, "smooth_stone": 20, "cracked_stone_bricks": 10})
            m.ar(u, h + 1, v, u, h + 5, v)
        else:
            m.set(u, h, v, "polished_andesite")
            m.ar(u, h + 1, v, u, h + 5, v)
            m.set(u, h + 1, v, "stone_brick_wall")
            if int(s) % 7 == 0 and d > 2.3:
                m.set(u, h + 2, v, "stone_brick_wall")
                m.lantern(u, h + 3, v)
    # a boca da escada (frente) fica livre
    for u in range(46, 51):
        for v in range(0, 3):
            if m.get(u, 1, v) == "stone_brick_wall" and abs(u - 48) <= 2:
                m.ar(u, 1, v, u, 4, v)
    m.marco("entrance", 48, 1, 0)


# ====================================================================== torres, alas, pontes
def disco(cu, cv, r):
    R = int(r) + 1
    for u in range(cu - R, cu + R + 1):
        for v in range(cv - R, cv + R + 1):
            d = math.hypot(u - cu, v - cv)
            if d <= r + .35:
                yield u, v, d


def cone(m, cu, y, cv, r, alt):
    for k in range(alt):
        rr = r * (1 - k / alt) + .1
        for u, v, d in disco(cu, cv, rr):
            if d > rr - 1.4 or k >= alt - 2:
                m.set(u, y + k, v, ROOF)
            else:
                m.set(u, y + k, v, "deepslate")
    m.set(cu, y + alt, cv, "deepslate_brick_wall")
    m.set(cu, y + alt + 1, cv, "deepslate_brick_wall")


def torre(m, cu, cv, topo, r=3, telhado=12, y0=P):
    """torre fina maciça (sem vão escuro por dentro), com janelas acesas e telhado cônico"""
    for y in range(max(0, y0 - 2), topo + 1):
        for u, v, d in disco(cu, cv, r):
            m.set(u, y, v, WALL if d > r - 1 else "deepslate")
    for y in range(y0 + 4, topo - 2, 6):
        for du, dv in ((r, 0), (-r, 0), (0, r), (0, -r)):
            m.set(cu + du, y, cv + dv, LUZ)
            m.set(cu + du, y + 1, cv + dv, "orange_stained_glass")
    for u, v, d in disco(cu, cv, r + 1):
        if d > r - .2:
            m.set(u, topo, v, TRIM)
    cone(m, cu, topo + 1, cv, r + .5, telhado)


def ponte(m, a, b, y, larg=1):
    """passarela em arco entre duas torres"""
    (au, av), (bu, bv) = a, b
    L = math.dist(a, b)
    n = int(L * 3)
    nu, nv = -(bv - av) / L, (bu - au) / L
    for i in range(n + 1):
        t = i / n
        fundo = int(round(5.5 * abs(2 * t - 1) ** 2.6))
        for k in (-larg, 0, larg):
            u, v = int(round(au + (bu - au) * t + nu * k)), int(round(av + (bv - av) * t + nv * k))
            if math.hypot(u - TU, v - TV) < TR:       # nunca atravessa o poço da escada do observatório
                continue
            if m.get(u, y, v) in (None, "air"):
                m.set(u, y, v, "polished_tuff")
            if k:
                if m.get(u, y + 1, v) in (None, "air"):
                    m.set(u, y + 1, v, "tuff_brick_wall")
                    if i % 18 == 9:
                        m.lantern(u, y + 2, v)
            for q in range(1, fundo + 1):
                if m.get(u, y - q, v) in (None, "air"):
                    m.set(u, y - q, v, {"tuff_bricks": 70, "deepslate_bricks": 30})


def janela(m, u, y, v):
    m.set(u, y, v, LUZ)
    m.set(u, y + 1, v, "orange_stained_glass")


def ala(m, u0, v0, u1, v1, alt, eixo, piso="spruce_planks", janelas=(2,), mansardas=True):
    """ala comprida: paredes com pilastras e janelas quentes, telhado azul em degraus (cumeeira em `eixo`)"""
    topo = P + alt
    for u in range(u0, u1 + 1):
        for v in range(v0, v1 + 1):
            m.set(u, P, v, piso)
            borda = u in (u0, u1) or v in (v0, v1)
            for y in range(P + 1, topo + 1):
                if borda:
                    m.set(u, y, v, WALL if y != topo else TRIM)
                else:
                    m.set(u, y, v, "air")
    # janelas e pilastras
    for lado, fixo, a, b, fora in (("u", u0, v0, v1, -1), ("u", u1, v0, v1, 1), ("v", v0, u0, u1, -1), ("v", v1, u0, u1, 1)):
        for i in range(a + 2, b - 1):
            u, v = (fixo, i) if lado == "u" else (i, fixo)
            if (i - a) % 3 == 2:
                for yj in janelas:
                    janela(m, u, P + yj, v)
            elif (i - a) % 6 == 0:
                ou, ov = (u + fora, v) if lado == "u" else (u, v + fora)
                for y in range(P + 1, topo):
                    if m.get(ou, y, ov) in (None, "air"):
                        m.set(ou, y, ov, "deepslate_tiles" if y < topo - 1 else "deepslate_tile_wall")
    # telhado
    meio = (u1 - u0 if eixo == "v" else v1 - v0) / 2
    for u in range(u0 - 1, u1 + 2):
        for v in range(v0 - 1, v1 + 2):
            q = u if eixo == "v" else v
            lo, hi = (u0, u1) if eixo == "v" else (v0, v1)
            k = min(q - (lo - 1), (hi + 1) - q)
            y = topo + k
            fora_comp = (v < v0 or v > v1) if eixo == "v" else (u < u0 or u > u1)
            if m.get(u, y, v) in (None, "air"):
                m.set(u, y, v, "deepslate_tiles" if fora_comp or k == 0 else ROOF)
            if k > 0 and m.get(u, y - 1, v) in (None, "air") and not fora_comp:
                m.set(u, y - 1, v, ROOF)
            ponta = v in (v0, v1) if eixo == "v" else u in (u0, u1)
            if ponta:       # empena
                for yy in range(topo + 1, y - (1 if k else 0)):
                    m.set(u, yy, v, WALL)
    # olho-de-boi nas empenas
    if eixo == "v":
        for v in (v0, v1):
            janela(m, (u0 + u1) // 2, topo + 1, v)
    else:
        for u in (u0, u1):
            janela(m, u, topo + 1, (v0 + v1) // 2)
    # mansardas
    if mansardas:
        a, b = (v0, v1) if eixo == "v" else (u0, u1)
        for i in range(a + 3, b - 2, 5):
            for fora, base in ((-1, u0 if eixo == "v" else v0), (1, u1 if eixo == "v" else v1)):
                pos = lambda prof, des: (base - fora * prof, i + des) if eixo == "v" else (i + des, base - fora * prof)
                for des in (-1, 0, 1):
                    for y in range(topo + 2, topo + 4):
                        uu, vv = pos(1, des)
                        m.set(uu, y, vv, "tuff_bricks")
                    for prof in (1, 2, 3):
                        uu, vv = pos(prof, des)
                        m.set(uu, topo + 4 - (0 if des == 0 else 1), vv, ROOF)
                    if des == 0:
                        for prof in (1, 2, 3):
                            uu, vv = pos(prof, 0)
                            m.set(uu, topo + 3, vv, "tuff_bricks" if prof > 1 else LUZ)
                        uu, vv = pos(1, 0)
                        m.set(uu, topo + 2, vv, LUZ)


def porta(m, u0, v0, u1, v1, alt=3):
    """vão em arco (aberto) no retângulo dado"""
    m.ar(u0, P + 1, v0, u1, P + alt, v1)
    ao_longo_u = u1 - u0 >= v1 - v0
    if ao_longo_u:
        for v in range(v0, v1 + 1):
            m.stair(u0, P + alt, v, "polished_deepslate_stairs", "R", True)
            m.stair(u1, P + alt, v, "polished_deepslate_stairs", "L", True)
    else:
        for u in range(u0, u1 + 1):
            m.stair(u, P + alt, v0, "polished_deepslate_stairs", "F", True)
            m.stair(u, P + alt, v1, "polished_deepslate_stairs", "B", True)


# ====================================================================== portaria
def portaria(m):
    # corpo com passagem de 5 entre as duas torres
    m.box(8, P, 20, 18, P, 28, "stone_bricks")
    for u in range(9, 18):
        for v in range(21, 28):
            for y in range(P + 1, P + 11):
                m.set(u, y, v, WALL)
    m.ar(11, P + 1, 20, 15, P + 6, 28)
    for v in range(20, 29):
        for u, lado in ((11, "R"), (15, "L")):
            m.stair(u, P + 6, v, "polished_deepslate_stairs", lado, True)
        m.set(10, P + 1, v, "polished_deepslate")
        m.set(16, P + 1, v, "polished_deepslate")
    for v in (21, 27):
        m.pendente(13, P + 7, v, 2)
    for u in range(9, 18):
        m.set(u, P + 11, 21, "polished_tuff")
        m.set(u, P + 11, 27, "polished_tuff")
        if u % 2:
            m.set(u, P + 12, 21, "tuff_brick_wall")
    for u in (11, 15):
        janela(m, u, P + 8, 21)
    janela(m, 13, P + 8, 21)
    for u in range(9, 18):
        k = min(u - 8, 18 - u)
        for v in range(22, 27):
            m.set(u, P + 10 + k, v, ROOF)
            for y in range(P + 11, P + 10 + k):
                m.set(u, y, v, "deepslate")
    torre(m, 4, 23, P + 22, 2, 11)
    torre(m, 20, 23, P + 19, 2, 11)
    for u in (10, 16):
        m.poste(u, P + 1, 19, 3)


# ====================================================================== salão principal
def salao(m):
    ala(m, 6, 29, 19, 52, 9, "v", "dark_oak_planks", janelas=(3, 6))
    porta(m, 11, 29, 15, 29, 5)            # da portaria
    porta(m, 19, 40, 19, 42, 4)            # para o pátio
    for v in range(30, 52):                # passadeira azul
        for u in (12, 13, 14):
            m.set(u, P + 1, v, "blue_carpet")
    for u in (9, 16):                      # duas mesas compridas com bancos
        for v in range(33, 48):
            m.set(u, P + 1, v, "dark_oak_fence") if v % 3 == 0 else None
            m.slab(u, P + 1, v, "spruce_slab", True) if v % 3 else m.set(u, P + 2, v, "spruce_pressure_plate")
            m.stair(u - 1, P + 1, v, "spruce_stairs", "R")
            m.stair(u + 1, P + 1, v, "spruce_stairs", "L") if not (u == 9 and v % 6 == 0) else None
        for v in (35, 41, 45):
            m.set(u, P + 2, v, "candle", candles=2, lit=True)
    for v in (34, 42, 48):                 # lustres no fio da cumeeira
        for u in (9, 16):
            teto = next(y for y in range(P + 9, H) if m.get(u, y, v) not in (None, "air"))
            m.pendente(u, teto, v, teto - (P + 6))
    for v in range(33, 52, 6):             # vigas
        for u in range(7, 19):
            m.set(u, P + 9, v, "stripped_dark_oak_log", pillar_axis="x")
    # lareira no fundo, à esquerda
    m.box(7, P + 1, 50, 10, P + 4, 51, "deepslate_bricks")
    m.ar(8, P + 1, 50, 9, P + 2, 50)
    for u in (8, 9):
        m.set(u, P + 1, 50, "campfire", extinguished=False, **{"minecraft:cardinal_direction": "north"})
    for u in range(12, 17):
        m.set(u, P + 1, 50, "spruce_slab", **{"minecraft:vertical_half": "bottom"})
        m.set(u, P + 1, 51, "dark_oak_planks")
        m.stair(u, P + 2, 51, "dark_oak_stairs", "B") if u % 2 == 0 else None
    m.set(17, P + 1, 50, "lectern", **{"minecraft:cardinal_direction": "north"})
    for v in (33, 39, 45):
        for y in range(P + 4, P + 8):
            for u in (7, 18):
                if not (u == 18 and 39 <= v <= 43):
                    m.set(u, y, v, "blue_wool" if y > P + 4 else "yellow_wool")
    m.marco("npc", 14, P + 1, 37, "aluno3")


# ====================================================================== torre do observatório
TU, TV, TR = 18, 61, 9
TOPO = P + 32


def observatorio(m):
    for u, v, d in disco(TU, TV, TR):
        m.set(u, P, v, "polished_deepslate" if d > 5 else "polished_tuff")
        for y in range(P + 1, TOPO + 5):
            m.set(u, y, v, WALL if d > TR - 1.1 else "air")
    # contrafortes e cornijas
    for k in range(12):
        a = k * math.pi / 6 + .26
        u, v = round(TU + math.cos(a) * (TR + .9)), round(TV + math.sin(a) * (TR + .9))
        for y in range(P - 1, TOPO - 1):
            if m.get(u, y, v) in (None, "air"):
                m.set(u, y, v, "deepslate_tiles")
    for y in (P + 12, TOPO - 1, TOPO + 5):
        for u, v, d in disco(TU, TV, TR + 1):
            if d > TR - .2:
                m.set(u, y, v, TRIM)
    for k in range(12):                              # janelas altas em três andares
        a = k * math.pi / 6
        u, v = round(TU + math.cos(a) * (TR - .2)), round(TV + math.sin(a) * (TR - .2))
        for y in (P + 6, P + 16, P + 25):
            if (k + y) % 3 != 1:
                janela(m, u, y, v)
        janela(m, u, TOPO + 1, v)
        m.set(u, TOPO + 3, v, LUZ) if k % 3 == 0 else None
    # escada em caracol, encostada na parede (menos de uma volta)
    A0, VOLTA, SOBE = math.radians(-20), 5.2, TOPO - P
    degraus = {}
    for u, v, d in disco(TU, TV, TR - 1.1):
        if d < 5.4:
            continue
        a = (math.atan2(v - TV, u - TU) - A0) % (2 * math.pi)
        if a > VOLTA:
            continue
        degraus[u, v] = (min(SOBE, int(a / VOLTA * SOBE) + 1), a + A0)
    for u, v, d in disco(TU, TV, TR - 1.1):                       # piso do observatório
        h = degraus.get((u, v), (0, 0))[0]
        m.set(u, TOPO, v, "air" if h >= SOBE - 3 else ("dark_oak_planks" if d > 3.6 else "polished_blackstone"))
    for (u, v), (h, a) in degraus.items():
        tu, tv = -math.sin(a), math.cos(a)
        alto = ("L" if tu > 0 else "R") if abs(tu) >= abs(tv) else ("B" if tv > 0 else "F")
        alto = {"L": "L", "R": "R"}.get(alto, alto)
        m.stair(u, P + h, v, "deepslate_tile_stairs", alto)
        if h > 1:
            m.set(u, P + h - 1, v, "deepslate_tiles")
    porta(m, 15, 52, 17, 54, 3)                                   # vem do salão
    porta(m, 25, 55, 28, 57, 3)                                   # sai para o pátio
    # térreo: sala de estudo
    for u, v, d in disco(TU, TV, 4.4):
        m.set(u, P + 1, v, "blue_carpet") if 1.5 < d else None
    m.set(TU, P + 1, TV, "cartography_table")
    m.set(TU, P + 2, TV, "lantern", hanging=False)
    for du, dv in ((-3, 2), (3, -1), (0, 4)):
        m.set(TU + du, P + 1, TV + dv, "bookshelf")
    # o vazio de 5x5 no meio (futuro Grimório) e a moldura no piso
    for du in range(-3, 4):
        for dv in range(-3, 4):
            if max(abs(du), abs(dv)) == 3:
                m.set(TU + du, TOPO, TV + dv, "chiseled_deepslate")
            else:
                m.set(TU + du, TOPO, TV + dv, "polished_blackstone_bricks" if (du + dv) % 2 else "polished_blackstone")
                m.ar(TU + du, TOPO + 1, TV + dv, TU + du, TOPO + 7, TV + dv)
    for du, dv in ((3, 3), (-3, 3), (3, -3), (-3, -3)):
        m.set(TU + du, TOPO + 1, TV + dv, "candle", candles=3, lit=True)
    m.marco("centro", TU, TOPO + 1, TV)
    # móveis junto à parede
    for k in range(16):
        a = k * math.pi / 8 + .2
        u, v = round(TU + math.cos(a) * 6.8), round(TV + math.sin(a) * 6.8)
        if m.get(u, TOPO, v) != "dark_oak_planks" or (u, v) in degraus:
            continue
        movel = ["bookshelf", "lectern", "bookshelf", "cartography_table"][k % 4]
        if movel == "lectern":
            m.set(u, TOPO + 1, v, "lectern", **{"minecraft:cardinal_direction": "north"})
        else:
            m.set(u, TOPO + 1, v, movel)
            if movel == "bookshelf":
                m.set(u, TOPO + 2, v, "bookshelf")
    m.bau(TU - 5, TOPO + 1, TV + 3, "F") if m.get(TU - 5, TOPO, TV + 3) == "dark_oak_planks" else m.bau(TU, TOPO + 1, TV + 6, "F")
    for k, (du, dv, dy) in enumerate(((-4, -3, 1), (-4, -3, 2), (-4, -3, 3), (-5, -3, 3), (-5, -4, 3), (-5, -4, 4), (-6, -4, 4), (-6, -4, 5))):
        m.set(TU - du, TOPO + dy, TV + dv, "waxed_copper" if dy < 3 else "waxed_cut_copper")
    # cúpula de vidro nervurada
    base, alt = TOPO + 6, 11.0
    for y in range(base, base + int(alt) + 1):
        for u in range(TU - TR, TU + TR + 1):
            for v in range(TV - TR, TV + TR + 1):
                d = math.hypot(u - TU, v - TV)
                q = (d / (TR - .2)) ** 2 + ((y - base) / alt) ** 2
                qi = (d / (TR - 1.45)) ** 2 + ((y - base) / (alt - 1.25)) ** 2
                if q <= 1.04 and qi > 1:
                    a = math.atan2(v - TV, u - TU)
                    nerv = abs(((a / (math.pi / 4)) + .5) % 1 - .5) * (math.pi / 4) * d < .62
                    anel = y in (base, base + 5) or d < 2.3
                    m.set(u, y, v, "polished_tuff" if nerv or anel else "glass")
                elif qi <= 1:
                    m.set(u, y, v, "air")
    m.set(TU, base + int(alt) + 1, TV, "deepslate_brick_wall")
    m.pendente(TU, base + int(alt) - 1, TV, 3)


# ====================================================================== pátio, árvore
def patio(m):
    for u in range(20, 63):
        for v in range(27, 65):
            if dist_poly(u, v, PRINCIPAL) == 0 and m.get(u, P + 1, v) in (None, "air"):
                d = math.hypot(u - 34, v - 46)
                trilha = abs(v - 41) <= 1 or abs(u - 37) <= 1 or 6 < d <= 8 or (59 <= u <= 62) or (26 <= u <= 30 and 54 <= v <= 58)
                m.set(u, P, v, {"stone_bricks": 40, "cobblestone": 35, "cracked_stone_bricks": 10, "tuff_bricks": 15} if trilha
                      else {"grass_block": 80, "moss_block": 12, "podzol": 8})
                if not trilha and ruido(u, v, 2, 11) > .7:
                    if m.get(u, P, v) in ("grass_block", "moss_block", "podzol"):
                        m.set(u, P + 1, v, "fern" if ruido(u, v, 3, 12) > .5 else "short_grass")
    # mureta na frente do pátio e da estufa, com lampiões
    for u in range(21, 44):
        if not 36 <= u <= 38:
            m.set(u, P + 1, 26, "stone_brick_wall")
            m.set(u, P, 26, "stone_bricks")
        if u in (21, 27, 35, 39, 43):
            m.poste(u, P + 1, 26, 2)
    for u, v in ((23, 34), (23, 50), (31, 31), (44, 46), (44, 60), (30, 61), (50, 40), (60, 40), (60, 55)):
        if m.get(u, P + 1, v) in (None, "air", "fern", "short_grass"):
            m.poste(u, P + 1, v, 2)
    for u, v, lado in ((29, 37, "F"), (30, 37, "F"), (40, 55, "B"), (41, 55, "B"), (25, 45, "R"), (25, 46, "R")):
        m.set(u, P, v, "stone_bricks")
        m.stair(u, P + 1, v, "spruce_stairs", lado)
    arvore(m, 34, 46)
    # banca do mercador de magia
    for u, v in ((45, 52), (49, 52), (45, 55), (49, 55)):
        for y in range(P + 1, P + 4):
            m.set(u, y, v, "dark_oak_fence")
        m.set(u, P, v, "stone_bricks")
    for u in range(45, 50):
        for v in range(52, 56):
            m.set(u, P + 4, v, "blue_wool" if (u + v) % 2 else "purple_wool")
            m.set(u, P, v, "stone_bricks")
    for u, b in ((46, "barrel"), (47, "crafting_table"), (48, "bookshelf")):
        m.set(u, P + 1, 52, b, **({"facing_direction": 1, "open_bit": False} if b == "barrel" else {}))
    m.set(46, P + 2, 52, "candle", candles=2, lit=True)
    m.set(48, P + 2, 52, "brewing_stand")
    m.pendente(47, P + 4, 54, 1)
    m.marco("npc", 47, P + 1, 54, "mercador")
    m.marco("npc", 39, P + 1, 39, "aluno1")


def linha3(a, b):
    n = int(max(abs(b[i] - a[i]) for i in range(3))) * 2 or 1
    ant = None
    for i in range(n + 1):
        p = tuple(round(a[k] + (b[k] - a[k]) * i / n) for k in range(3))
        if ant:           # sem quinas soltas: um passo de cada eixo por vez
            q = list(ant)
            for k in range(3):
                if q[k] != p[k]:
                    q[k] = p[k]
                    yield tuple(q)
        else:
            yield p
        ant = p


def arvore(m, cu, cv):
    """árvore morta, grande e retorcida"""
    tronco = lambda u, y, v, ax="y": m.set(u, y, v, "dark_oak_wood", pillar_axis=ax)
    for y in range(P, P + 16):
        t = y - P
        du, dv = round(math.sin(t * .33) * 1.6), round(math.sin(t * .21) * 1.0)
        r = 2.3 if t < 2 else 1.6 if t < 11 else 1.0
        for u, v, d in disco(cu + du, cv + dv, r):
            tronco(u, y, v)
    for k, (du, dv) in enumerate(((5, 2), (-4, 4), (1, -5), (-6, -1), (3, 5))):     # raízes
        for p in linha3((cu, P + 1, cv), (cu + du, P + 1, cv + dv)):
            tronco(p[0], p[1], p[2])
    galhos = [
        ((0, 8, 0), (-6, 12, -1), (-10, 17, 1)), ((0, 9, 0), (5, 13, 2), (10, 16, 0)),
        ((1, 12, 0), (6, 19, -3), (8, 24, -4)), ((0, 13, 0), (-5, 19, 3), (-7, 25, 4)),
        ((1, 15, 0), (1, 21, 2), (3, 28, 3)), ((0, 14, 0), (-1, 19, -5), (-4, 23, -8)),
        ((0, 11, 0), (2, 14, 6), (4, 18, 9)),
    ]
    for g in galhos:
        pts = [(cu + a, P + h, cv + b) for a, h, b in g]
        for i, (a, b) in enumerate(zip(pts, pts[1:])):
            for p in linha3(a, b):
                tronco(*p)
                if i == 0:
                    tronco(p[0] + 1, p[1], p[2])
                    tronco(p[0], p[1] - 1, p[2])
        u, y, v = pts[-1]
        for d in ((2, 2, 1), (-2, 1, -1), (0, 3, -2)):
            for p in linha3((u, y, v), (u + d[0], y + d[1], v + d[2])):
                tronco(*p)


# ====================================================================== estufa
def estufa(m):
    u0, u1, v0, v1 = 45, 59, 15, 37
    cu, R = 52, 7
    for u in range(u0, u1 + 1):
        for v in range(v0, v1 + 1):
            m.set(u, P, v, "stone_bricks")
            for y in range(P + 1, P + 14):
                dy = y - (P + 4)
                q = math.hypot(u - cu, max(dy, 0))
                if q > R + .4:
                    continue
                casca = u in (u0, u1) if dy <= 0 else q > R - .75
                frente = v in (v0, v1)
                nerv = (v - v0) % 4 == 0
                if casca or (dy > 0 and math.hypot(u - cu, dy + 1) > R + .4):
                    m.set(u, y, v, "polished_tuff" if nerv or y == P + 4 or y == P + 1 else "glass")
                elif frente:
                    m.set(u, y, v, "polished_tuff" if (u - cu) % 3 == 0 or y == P + 4 or y == P + 1 else "glass")
                else:
                    m.set(u, y, v, "air")
    for v in (v0, v1):               # portais em arco
        m.ar(51, P + 1, v, 53, P + 3, v)
        m.stair(51, P + 3, v, "polished_tuff_stairs", "R", True)
        m.stair(53, P + 3, v, "polished_tuff_stairs", "L", True)
        for u in (50, 54):
            for y in range(P + 1, P + 5):
                m.set(u, y, v, "polished_tuff")
    plantas = ["allium", "blue_orchid", "azalea", "flowering_azalea", "fern", "poppy", "azure_bluet", "cornflower"]
    for v in range(v0 + 2, v1 - 1):
        for u in (46, 47, 57, 58):
            if (v - v0) % 7 == 0:
                continue
            m.set(u, P, v, "moss_block")
            m.set(u, P + 1, v, m.r.choice(plantas))
        for u in (48, 56):
            m.set(u, P + 1, v, "spruce_trapdoor", direction=0 if u == 48 else 1, open_bit=True, upside_down_bit=False) if (v - v0) % 7 else None
    for v in (23, 30):
        for u in (46, 47, 57, 58):
            m.set(u, P + 1, v, "composter" if u in (46, 58) else "cauldron")
    for v in range(19, 35, 4):
        for u in (50, 54):
            teto = next(y for y in range(P + 5, H) if m.get(u, y, v) not in (None, "air"))
            m.pendente(u, teto, v, teto - (P + 6))
    for v in range(20, 34):
        m.set(52, P, v, "water", liquid_depth=0)
        m.set(52, P - 1, v, "stone_bricks")
        for u in (51, 53):
            m.set(u, P, v, "moss_block")
            m.set(u, P + 1, v, m.r.choice(plantas))
    for v in (19, 34):
        m.set(52, P, v, "stone_bricks")
    for v in range(v0 + 2, v1 - 1, 2):
        if (v - v0) % 4:
            for u in (u0, u1):
                m.set(u, P + 1, v, "ochre_froglight")
    for v in range(v0 + 2, v1 - 1, 4):
        teto = next(y for y in range(P + 13, P, -1) if m.get(52, y, v) not in (None, "air"))
        m.set(52, teto, v, "ochre_froglight")
    m.marco("npc", 50, P + 1, 27, "jardineira")
    for u in (50, 54):
        m.poste(u, P + 1, v0 - 1, 2)


# ====================================================================== biblioteca (2 andares)
def estante(m, u, y, v, h=3):
    for k in range(h):
        if m.get(u, y + k, v) in (None, "air"):
            m.set(u, y + k, v, "bookshelf")


def biblioteca(m):
    u0, u1, v0, v1 = 29, 48, 65, 78
    ala(m, u0, v0, u1, v1, 12, "u", "dark_oak_planks", janelas=(2, 8))
    porta(m, 37, v0, 39, v0, 4)
    A = P + 6
    for u in range(u0 + 1, u1):                      # mezanino em U sobre a sala
        for v in range(v0 + 1, v1):
            if v >= v1 - 5 or u <= u0 + 4 or u >= u1 - 3:
                m.set(u, A, v, "spruce_planks")
            if (v == v1 - 5 and u0 + 4 < u < u1 - 3) or (u in (u0 + 4, u1 - 3) and v < v1 - 5):
                m.set(u, A + 1, v, "dark_oak_fence")
    for k in range(6):                               # escada do térreo ao mezanino, junto à parede direita
        v = v0 + 2 + k
        for u in (u1 - 1, u1 - 2):
            m.stair(u, P + 1 + k, v, "spruce_stairs", "B")
            m.ar(u, P + 2 + k, v, u, P + 5 + k, v)
            for y in range(P + 1, P + 1 + k):
                m.set(u, y, v, "spruce_planks")
    for u in (u1 - 1, u1 - 2):
        m.set(u, A, v0 + 8, "spruce_planks")
        m.ar(u, A + 1, v0 + 6, u, A + 3, v0 + 8)
    m.ar(u1 - 3, A + 1, v0 + 7, u1 - 3, A + 1, v0 + 8)
    for v in range(v0 + 2, v1 - 1):                  # estantes nas paredes laterais
        if (v - v0) % 3 != 2:
            estante(m, u0 + 1, P + 1, v)
            estante(m, u0 + 1, A + 1, v)
            estante(m, u1 - 1, A + 1, v) if v > v0 + 8 else None
            estante(m, u1 - 1, P + 1, v) if v > v0 + 9 else None
    for u in range(u0 + 2, u1 - 1):
        if (u - u0) % 3 != 2:
            estante(m, u, P + 1, v1 - 1)
            estante(m, u, A + 1, v1 - 1)
    for v in (v0 + 5, v0 + 9):                       # corredores de estantes e mesas de leitura
        for u in (u0 + 3, u0 + 4):
            estante(m, u, P + 1, v, 2)
    for u in (35, 36, 41, 42):
        m.slab(u, P + 1, 71, "spruce_slab", True)
        m.stair(u, P + 1, 72, "spruce_stairs", "B")
        m.stair(u, P + 1, 70, "spruce_stairs", "F")
    for u in (35, 42):
        m.set(u, P + 2, 71, "candle", candles=2, lit=True)
    for u in (38, 39):
        for v in range(v0 + 1, v1 - 1):
            if m.get(u, P + 1, v) == "air":
                m.set(u, P + 1, v, "purple_carpet" if u == 38 else "blue_carpet")
    m.set(33, A + 1, 75, "lectern", **{"minecraft:cardinal_direction": "north"})
    m.set(44, A + 1, 75, "enchanting_table")
    for u in (33, 45):
        for v in (68, 74):
            m.pendente(u, A, v, 1)
    for u in (35, 42):
        teto = next(y for y in range(P + 13, H) if m.get(u, y, 71) not in (None, "air"))
        m.pendente(u, teto, 71, teto - (P + 10))
    m.bau(u0 + 2, A + 1, v1 - 2, "F")
    m.marco("npc", 39, P + 1, 68, "bibliotecaria")
    m.marco("andar2", 31, A + 1, 70)


# ====================================================================== sala de aula
def aula(m):
    ala(m, 49, 65, 62, 78, 8, "v", "oak_planks", janelas=(2, 5))
    porta(m, 54, 65, 56, 65, 3)
    for u in range(50, 62):
        for v in (75, 76, 77):
            m.set(u, P + 1, v, "spruce_slab", **{"minecraft:vertical_half": "bottom"})
    for u in range(52, 60):
        for y in range(P + 2, P + 5):
            m.set(u, y, 77, "black_concrete")
    m.set(55, P + 2, 75, "lectern", **{"minecraft:cardinal_direction": "south"}) if False else None
    m.set(57, P + 2, 76, "lectern", **{"minecraft:cardinal_direction": "north"})
    for v in (68, 70, 72):
        for u in (51, 52, 53, 57, 58, 59):
            m.slab(u, P + 1, v + 1, "spruce_slab", True)
            m.stair(u, P + 1, v, "spruce_stairs", "F")
    for u in (50, 61):
        for v in (72, 73, 74):
            estante(m, u, P + 1, v, 2)
    for u in (52, 59):
        for v in (68, 74):
            teto = next(y for y in range(P + 8, H) if m.get(u, y, v) not in (None, "air"))
            m.pendente(u, teto, v, teto - (P + 6))
    m.marco("npc", 55, P + 1, 74, "mestre")


# ====================================================================== dormitório
def dormitorio(m):
    u0, u1, v0, v1 = 50, 61, 44, 63
    ala(m, u0, v0, u1, v1, 7, "v", "spruce_planks", janelas=(2, 4))
    porta(m, u0, 49, u0, 51, 3)
    for v in (46, 49, 53, 56, 59):
        for lado in ("L", "R"):
            cab, pe = (u0 + 1, u0 + 2) if lado == "L" else (u1 - 1, u1 - 2)
            if lado == "L" and v == 49:
                continue
            dirc = 3 if lado == "L" else 1          # cabeceira na parede (x cresce para a esquerda da concept)
            dirc = 3 if lado == "L" else 1
            m.set(cab, P + 1, v, "bed", direction=dirc, head_piece_bit=True, occupied_bit=False)
            m.set(pe, P + 1, v, "bed", direction=dirc, head_piece_bit=False, occupied_bit=False)
            m.set(cab, P + 1, v + 1, "barrel", facing_direction=1, open_bit=False)
            m.set(cab, P + 2, v + 1, "candle", candles=1, lit=True) if v % 2 else None
    for v in range(v0 + 1, v1):
        for u in (55, 56):
            m.set(u, P + 1, v, "light_blue_carpet")
    for v in (47, 54, 60):
        for y in range(P + 7, P + 8):
            for u in range(u0 + 1, u1):
                m.set(u, y, v, "stripped_spruce_log", pillar_axis="x")
        m.pendente(55, P + 7, v, 2)
    m.bau(58, P + 1, v1 - 1, "F")
    m.marco("npc", 55, P + 1, 57, "aluno2")


# ====================================================================== ala em ruínas
RU0, RU1 = 67, 95
FUNDO = 85


def ruina_parede(m, u, v, alt, janelas=True):
    transversal = v in (28, 39, 49, 77, FUNDO)
    i = u if transversal else v
    quebra = ruido(i, v if transversal else u, 4, 22)
    topo = P + max(1, int(alt * (.55 + .9 * quebra) + ruido(u, v, 1.5, 21) * 3 - 1.5))
    if v in (39, 49, 77) and 76 <= u <= 86:
        topo = max(topo, P + 7)
    for y in range(P + 1, topo + 1):
        vao = (janelas and i % 6 in (2, 3, 4) and P + 3 <= y <= P + 9 and not (y == P + 9 and i % 6 != 3)
               and not (v in (39, 49, 77) and (75 <= u <= 87 or u <= 69 or u >= 93)))
        if not vao:
            m.set(u, y, v, RUIN)


def ruina(m):
    for u in range(RU0, RU1 + 1):
        for v in range(27, FUNDO + 1):
            m.set(u, P, v, {"deepslate_tiles": 55, "cracked_deepslate_tiles": 30, "polished_blackstone": 15})
            for y in range(P + 1, P + 12):
                m.set(u, y, v, "air")
    for u in range(RU0, RU1 + 1):
        if not 74 <= u <= 88:       # rombo na frente: é por ele que se vê o brilho
            ruina_parede(m, u, 28, 3 + 3 * (u < 70 or u > 92), False)
        ruina_parede(m, u, 39, 4)
        ruina_parede(m, u, 49, 5)
        ruina_parede(m, u, 77, 8)
        ruina_parede(m, u, FUNDO, 13 if u >= 84 else 6)
    for v in range(28, FUNDO + 1):
        ruina_parede(m, RU0, v, 5 + 4 * (v > 60) + 4 * (v > 76))
        ruina_parede(m, RU1, v, 5 + 5 * (v > 60) + 3 * (v > 76))
    # pináculos quebrados (a silhueta da concept): finos, subindo do fundo
    for cu, cv, h, lg in ((68, 77, 11, 1), (94, 77, 20, 1), (70, FUNDO, 11, 1), (94, FUNDO, 30, 1), (81, FUNDO, 19, 0), (75, FUNDO, 10, 0), (88, FUNDO, 25, 1), (95, 61, 17, 0), (68, 49, 8, 0), (94, 28, 14, 0), (68, 28, 9, 0)):
        for du in range(-lg, lg + 1):
            topo = P + h - abs(du) * 5
            for y in range(P + 1, topo + 1):
                if not (du == 0 and lg and (y - P) % 8 in (5, 6, 7) and y < topo - 8):
                    m.set(cu + du, y, cv, RUIN)
        for y in range(P + h + 1, P + h + 4):
            m.set(cu, y, cv, "deepslate_brick_wall")
    for u in range(75, 88):                                   # empena do fundo com rosácea
        for y in range(P + 11, P + 24 - int(abs(u - 81) * 1.6)):
            d = math.hypot(u - 81, y - (P + 18))
            if 3.4 < d <= 4.6:
                m.set(u, y, FUNDO, "polished_blackstone_bricks")
            elif d > 4.6:
                m.set(u, y, FUNDO, RUIN)
    # passagens entre as salas
    for v in (39, 49, 77):
        m.ar(79, P + 1, v, 83, P + 5, v)
        m.stair(79, P + 5, v, "deepslate_brick_stairs", "R", True)
        m.stair(83, P + 5, v, "deepslate_brick_stairs", "L", True)
        for u in (78, 84):
            m.set(u, P + 3, v, "crying_obsidian")
    m.ar(RU0, P + 1, 31, RU0, P + 5, 34)                      # porta da ponte
    for v in (30, 35):
        for y in range(P + 1, P + 6):
            m.set(RU0, y, v, "polished_blackstone_bricks")
        m.set(RU0, P + 6, v, "crying_obsidian")
    # sala 1: vestíbulo com colunas caídas
    for u, v, h in ((73, 32, 7), (89, 32, 3), (73, 36, 2), (89, 36, 6)):
        for y in range(P + 1, P + 1 + h):
            m.set(u, y, v, "polished_blackstone_bricks")
    for u in range(74, 78):
        m.set(u, P + 1, 36, "deepslate_brick_wall")
    for v in (30, 37):
        for u in (69, 93):
            m.set(u, P + 1, v, "cobbled_deepslate")
            m.set(u, P + 2, v, "amethyst_cluster", **{"minecraft:block_face": "up"})
    # sala 2: galeria de estantes queimadas
    for u in (70, 71, 74, 75, 87, 88, 91, 92):
        for v in (43, 46):
            h = 1 + int(ruido(u, v, 1.5, 41) * 3)
            for y in range(P + 1, P + 1 + h):
                m.set(u, y, v, "bookshelf" if ruido(u + y, v, 1, 42) > .5 else "stripped_dark_oak_wood")
    m.set(81, P + 1, 44, "enchanting_table")
    m.bau(93, P + 1, 41, "F")
    # salão do fundo (futura arena): vazio; a luz roxa sai de nichos nas paredes
    for v in (53, 59, 67, 73):
        for u in (RU0, RU1):
            for y in (P + 2, P + 3):
                m.set(u, y, v, "crying_obsidian")
    for u in (71, 75, 87, 91):
        m.set(u, P + 3, 77, "crying_obsidian")
        m.set(u, P + 3, 49, "crying_obsidian")
    m.set(81, P + 8, 77, "amethyst_block")
    for u in range(68, 95):
        for v in range(50, 77):
            d = math.hypot(u - 81, v - 63)
            if 10.2 < d <= 11.3 or 4.6 < d <= 5.4:
                m.set(u, P, v, "crying_obsidian" if (u + v) % 9 == 0 else "polished_blackstone_bricks")
    # santuário do fundo: o melhor baú
    for u in range(77, 86):
        for v in (83, 84):
            m.set(u, P + 1, v, "polished_blackstone_brick_slab", **{"minecraft:vertical_half": "bottom"}) if v == 83 else m.set(u, P + 1, v, "polished_blackstone_bricks")
    m.bau(81, P + 2, 84, "F", "best")
    for u in (78, 84):
        for y in range(P + 2, P + 5):
            m.set(u, y, 84, "amethyst_block" if y < P + 4 else "crying_obsidian")
        m.set(u, P + 5, 84, "amethyst_cluster", **{"minecraft:block_face": "up"})
    # entulho junto às paredes (fora do salão do fundo)
    for u in range(RU0 + 1, RU1):
        for v in (29, 30, 38, 40, 48, 78, 79):
            if ruido(u, v, 2, 51) > .7 and m.get(u, P + 1, v) == "air" and not 76 <= u <= 86:
                m.set(u, P + 1, v, {"cobbled_deepslate": 60, "cracked_deepslate_bricks": 40})
    # monte de destroços na frente, com brilho roxo
    for u in range(70, 93):
        for v in range(24, 28):
            h = int(6 - abs(u - 83) * .55 - (27 - v) * 1.2 + ruido(u, v, 2, 61) * 3)
            for y in range(P + 1, P + 1 + max(0, h)):
                m.set(u, y, v, {"deepslate_bricks": 45, "cobbled_deepslate": 30, "amethyst_block": 15, "crying_obsidian": 10})
    for u, v, h in ((78, 29, 4), (79, 29, 6), (80, 30, 3), (84, 29, 5), (85, 29, 2), (83, 30, 7), (76, 29, 2), (87, 30, 3)):
        for y in range(P + 1, P + 1 + h):
            m.set(u, y, v, "amethyst_block" if (y + u) % 3 else "crying_obsidian")
        m.set(u, P + 1 + h, v, "amethyst_cluster", **{"minecraft:block_face": "up"})
    for u, y, v in ((77, 9, 27), (82, 11, 28), (86, 8, 26), (80, 13, 29), (84, 15, 27), (74, 12, 30), (89, 12, 31)):
        for a, b, c in ((0, 0, 0), (1, 0, 0), (0, 1, 0)) if u % 2 else ((0, 0, 0), (0, 0, 1)):
            m.set(u + a, P + y + b, v + c, "amethyst_block" if (u + a) % 3 == 0 and y < 14 else "deepslate_bricks")
            m.soltos.add((u + a, P + y + b, v + c))
    # guardas: magos e espectros
    for u, v, k in ((77, 34, "mago"), (86, 33, "espectro"), (78, 44, "mago"), (85, 45, "mago"), (81, 80, "espectro")):
        m.marco("guard", u, P + 1, v, k)
    # destroços parados no ar (acima do pé-direito livre)
    r = random.Random(7)
    for _ in range(34):
        u, v = r.randint(69, 92), r.randint(30, 80)
        y = r.randint(P + 14, P + 21)
        forma = r.choice(([(0, 0, 0)], [(0, 0, 0), (1, 0, 0), (0, 1, 0)], [(0, 0, 0), (0, 0, 1), (1, 0, 0), (1, 1, 0)], [(0, 0, 0), (0, 1, 0)]))
        for a, b, c in forma:
            if m.get(u + a, y + b, v + c) in (None, "air"):
                m.set(u + a, y + b, v + c, r.choice(("deepslate_bricks", "cobbled_deepslate", "polished_blackstone", "cracked_deepslate_bricks")))
                m.soltos.add((u + a, y + b, v + c))


def ponte_quebrada(m):
    """passagem para a ruína: metade do tabuleiro caiu; postes com luz roxa avisam"""
    for u in range(60, 68):
        for v in range(31, 35):
            caiu = (u in (63, 64) and v >= 33) or (u == 65 and v == 34)
            if caiu:
                m.ar(u, P, v, u, P + 4, v)
                continue
            m.set(u, P, v, {"stone_bricks": 30, "cracked_stone_bricks": 45, "cobbled_deepslate": 25})
            m.ar(u, P + 1, v, u, P + 4, v)
            if 62 <= u <= 66:
                d = 1 + int(3 * abs(u - 64) / 2)
                for q in range(1, d + 1):
                    m.set(u, P - q, v, "deepslate_bricks")
        for v in (30, 35):
            if ruido(u, v, 1.3, 71) > .45:
                m.set(u, P, v, "deepslate_bricks")
                m.set(u, P + 1, v, "deepslate_brick_wall")
    for u, v in ((61, 30), (61, 35), (66, 30), (66, 35)):
        m.set(u, P, v, "polished_blackstone_bricks")
        m.set(u, P - 1, v, "polished_blackstone_bricks")
        for y in range(P + 1, P + 4):
            m.set(u, y, v, "polished_blackstone_brick_wall")
        m.set(u, P + 4, v, "crying_obsidian")
    m.marco("passagem", 64, P + 1, 31)


# ====================================================================== o anel partido
def anel(m):
    cu, cy, cv, R = 61, P + 37, 42, 13.0
    r = random.Random(11)
    arcos = [(2, 55, 0, 0), (61, 118, 1, .4), (124, 173, -1, -.3), (180, 236, 0, .3), (242, 297, 1, -.2), (303, 356, -1, .3)]
    for a0, a1, dv, dr in arcos:
        for u in range(cu - 16, cu + 17):
            for y in range(cy - 16, min(H, cy + 17)):
                d = math.hypot(u - cu, y - cy)
                a = math.degrees(math.atan2(y - cy, u - cu)) % 360
                if a0 <= a <= a1 and R + dr - 2.4 <= d <= R + dr + 1.8:
                    quina = min(a - a0, a1 - a) < 2.5 and (d > R + dr + .4 or d < R + dr - .8)
                    if quina:
                        continue
                    for v in (cv + dv - 1, cv + dv, cv + dv + 1):
                        if v != cv + dv and (d > R + dr + .5 or d < R + dr - .8):
                            continue
                        b = "tuff_bricks" if abs(d - R - dr) < .9 else "deepslate_bricks" if d > R + dr else "polished_tuff"
                        m.set(u, y, v, "chiseled_polished_blackstone" if v == cv + dv - 1 and int(a) % 17 < 4 else b)
                        m.soltos.add((u, y, v))
    for _ in range(26):                      # lascas em volta
        a = r.uniform(0, 2 * math.pi)
        d = R + r.choice((-4.0, 3.5, 4.5, 3.0))
        u, y, v = round(cu + math.cos(a) * d), round(cy + math.sin(a) * d), cv + r.randint(-3, 3)
        for p in [(u, y, v)] + ([(u + 1, y, v)] if r.random() < .5 else []) + ([(u, y + 1, v)] if r.random() < .4 else []):
            if m.ok(*p) and m.get(*p) in (None, "air"):
                m.set(*p, r.choice(("deepslate_tiles", "polished_blackstone_bricks", "cobbled_deepslate")))
                m.soltos.add(p)


# ====================================================================== luz, ar, montagem
OPACO_NAO = ("air", "glass", "fence", "wall", "slab", "stairs", "lantern", "chain", "carpet", "candle", "trapdoor", "fern", "grass", "bed",
             "allium", "orchid", "azalea", "poppy", "bluet", "cornflower", "hanging_roots", "snow_layer", "campfire", "chest", "pressure", "lectern", "cauldron", "composter", "brewing", "enchanting", "cluster", "water")
EMITE = {"lantern": 15, "shroomlight": 15, "campfire": 15, "crying_obsidian": 10, "amethyst_cluster": 5, "ochre_froglight": 15}
ATRAVESSA = ("hanging_roots", "carpet", "button", "short_grass", "fern", "allium", "orchid", "azalea", "poppy", "bluet", "cornflower", "candle", "ladder", "pressure")


def opaco(n):
    if n is None:
        return False
    if "grass_block" in n or n.endswith("_wool") and False:
        return True
    return not any(k in n for k in OPACO_NAO)


def emissor(n, st):
    if n is None:
        return 0
    if n.endswith("candle"):
        return 3 * (dict(st).get("candles", 0) + 1) if dict(st).get("lit") else 0
    if n.endswith("lantern"):
        return 15
    return EMITE.get(n, 0)


def espalha(luz, solido, fontes):
    fila = [[] for _ in range(16)]
    for p, l in fontes:
        if l > luz.get(p, 0):
            luz[p] = l
            fila[l].append(p)
    for l in range(15, 1, -1):
        for p in fila[l]:
            if luz[p] != l:
                continue
            x, y, z = p
            for q in ((x + 1, y, z), (x - 1, y, z), (x, y + 1, z), (x, y - 1, z), (x, y, z + 1), (x, y, z - 1)):
                if q not in solido and luz.get(q, 0) < l - 1 and 0 <= q[0] < GW and 0 <= q[1] < H and 0 <= q[2] < D:
                    luz[q] = l - 1
                    fila[l - 1].append(q)


def na_ruina(x, z):
    """(coordenadas do arquivo) dentro da ala em ruínas"""
    u = U0 - x
    return u >= RU0 and 27 <= z <= FUNDO


def pisaveis(v):
    """células onde um bicho poderia nascer: ar com bloco cheio embaixo e ar em cima"""
    out = []
    cheio = lambda n: n is not None and opaco(n) and "slab" not in n
    for (x, y, z), (n, _) in v.items():
        if y + 2 < H and cheio(n[10:]):
            a, b = v.get((x, y + 1, z)), v.get((x, y + 2, z))
            if all(c is None or c[0] == AIR or any(k in c[0] for k in ATRAVESSA) for c in (a, b)):
                out.append((x, y + 1, z))
    return out


def iluminar(m, alcanca):
    """luzes invisíveis (postas pelo script) até não sobrar chão escuro na área pacífica"""
    g = m.g.b
    solido = {p for p, (n, _) in g.items() if opaco(n[10:])}
    fontes = [(p, emissor(n[10:], st)) for p, (n, st) in g.items() if emissor(n[10:], st)]
    luz = {}
    espalha(luz, solido, fontes)
    extras = []
    # degraus e lajes também são caminho: entra tudo o que se alcança a pé
    alvos = [p for p in set(pisaveis(g)) | {p for p in alcanca if p[1] > 1} if not na_ruina(p[0], p[2]) and p not in m.oco]
    for minimo, lista in ((8, sorted(p for p in alvos if p in alcanca)), (1, sorted(alvos))):
        for p in lista:
            if luz.get(p, 0) >= minimo:
                continue
            x, y, z = p
            q = next((c for c in ((x, y + 3, z), (x, y + 2, z), (x, y + 1, z), p) if c[1] < H and g.get(c, (AIR,))[0] == AIR and c != (x, y, z)), p)
            cur = g.get(q, (AIR,))[0]
            if cur != AIR:
                q = p
            if g.get(q, (AIR,))[0] != AIR:
                continue
            extras.append(q)
            espalha(luz, solido, [(q, 15)])
    escuros = [p for p in alvos if luz.get(p, 0) < 1]
    fracos = [p for p in alvos if p in alcanca and luz.get(p, 0) < 8 and g.get(p, (AIR,))[0] == AIR]
    return extras, luz, escuros, fracos


def podar_ruina(m):
    """tira os cacos que as janelas rasgadas deixaram sem apoio (os destroços no ar são marcados em soltos)"""
    cheios = {p for p, (n, _) in m.g.b.items() if n != AIR}
    visto = {p for p in cheios if p[1] == 0}
    fila = list(visto)
    while fila:
        x, y, z = fila.pop()
        for q in ((x + 1, y, z), (x - 1, y, z), (x, y + 1, z), (x, y - 1, z), (x, y, z + 1), (x, y, z - 1)):
            if q in cheios and q not in visto:
                visto.add(q)
                fila.append(q)
    fica = {(m.x(u), y, v) for u, y, v in m.soltos}
    for q in cheios - visto - fica:
        if na_ruina(q[0], q[2]):
            m.g.b[q] = (AIR, ())


def limpar(m):
    """ar explícito sobre o desenho (e 2 blocos em volta): o terreno natural não atravessa as salas"""
    cols = {(x, z) for (x, y, z) in m.g.b}
    cols |= {(x + a, z + b) for x, z in cols for a in range(-2, 3) for b in range(-2, 3) if 0 <= x + a < GW and 0 <= z + b < D}
    for x, z in cols:
        for y in range(1, H):
            if (x, y, z) not in m.g.b:
                m.g.b[x, y, z] = (AIR, ())


@lru_cache(maxsize=None)
def mundo():
    m = Mundo()
    penhasco(m)
    patio(m)
    portaria(m)
    salao(m)
    observatorio(m)
    biblioteca(m)
    aula(m)
    dormitorio(m)
    estufa(m)
    for cu, cv, h, r, t in ((23, 29, P + 16, 2, 10), (3, 50, P + 24, 2, 12), (31, 82, P + 24, 2, 11), (39, 83, P + 29, 2, 13),
                            (48, 82, P + 24, 2, 11), (56, 83, P + 18, 2, 11), (63, 61, P + 9, 2, 8)):
        torre(m, cu, cv, h, r, t)
    ponte(m, (4, 26), (3, 48), P + 16)
    ponte(m, (3, 52), (9, 58), P + 21)
    ponte(m, (25, 67), (31, 80), P + 22)
    ponte(m, (41, 83), (56, 83), P + 17)
    ponte(m, (57, 81), (63, 63), P + 9)
    agulhas(m)
    ponte_quebrada(m)
    escadaria(m)
    ruina(m)
    parapeito(m)
    pontes_arco(m)
    anel(m)
    soltar_blocos(m)
    enfeitar_rocha(m)
    mata(m)
    m.marco("npc", 15, P + 1, 22, "porteiro")
    podar_ruina(m)
    ocar(m)
    soltar_blocos(m)        # ilhas que o vazio deixou dentro do miolo
    finalizar(m.g)
    limpar(m)
    # quem anda a pé, do começo da escada
    ent = next((m.x(u), y, v) for t, u, y, v, _ in m.marcos if t == "entrance")
    alc = andar_academia(m.g.b, ent)
    celulas = {(x, int(math.ceil(h - 1e-6)), z) for x, h, z in alc}
    m.luzes, m.luz, m.escuros, m.fracos = iluminar(m, celulas)
    m.alcance = alc
    return m


def andar_academia(v, ini):
    """estr_comum.andar, com plantas e tapetes passáveis"""
    w = {k: c for k, c in v.items() if not any(a in c[0] for a in ("allium", "orchid", "azalea", "poppy", "bluet", "cornflower", "candle", "pressure"))}
    return andar(w, ini)


# ====================================================================== peças
PASSO = 32


def pecas_grade():
    for i, x0 in enumerate(range(0, GW, PASSO)):
        for j, y0 in enumerate(range(0, H, PASSO)):
            for k, z0 in enumerate(range(0, D, PASSO)):
                yield f"academia_{i}_{j}_{k}", x0, y0, z0, min(PASSO, GW - x0), min(PASSO, H - y0), min(PASSO, D - z0)


@lru_cache(maxsize=None)
def peca(nome, x0, y0, z0, w, h, d):
    g = mundo().g.b
    b = Build(nome, w, h, d)
    for x in range(w):
        for y in range(h):
            for z in range(d):
                c = g.get((x0 + x, y0 + y, z0 + z))
                if c:
                    b.b[x, y, z] = c
    return b


def _tudo():
    return [(lambda q=q: peca(*q)) for q in pecas_grade() if not vazia(q)]


def vazia(q):
    return not peca(*q).b


TUDO = _tudo()


# ====================================================================== exportação
def rel(m, u, y, v):
    return {"dx": m.x(u) - CX, "dy": y, "dz": v - CZ}


def caixa(m, u0, y0, v0, u1, y1, v1):
    a, b = rel(m, u1, y0, v0), rel(m, u0, y1, v1)
    return {"x0": a["dx"], "y0": y0, "z0": a["dz"], "x1": b["dx"], "y1": y1, "z1": b["dz"]}


def coberto(m, x, y, z):
    return any(m.g.b.get((x, q, z), (AIR,))[0] != AIR for q in range(y + 1, min(H, y + 14)))


def exportar():
    m = mundo()
    lay, erros = [], 0
    for q in pecas_grade():
        if vazia(q):
            continue
        nome, x0, y0, z0, w, h, d = q
        peca(*q).save(ROOT / f"addon/BP/structures/fendas/{nome}.mcstructure")
        e = {"id": nome, "dx": x0 - CX + w // 2, "dz": z0 - CZ + d // 2, "facing": 0}
        if y0:
            e["dy"] = y0
        lay.append(e)
    layout = {"footprint": 62, "ground": [{"block": "minecraft:grass_block", "weight": 1}], "paths": [], "buildings": [], "props": lay}
    (VIL / "academia_layout.json").write_text(json.dumps(layout, indent=1) + "\n")

    de = lambda t: [(rel(m, u, y, v), e) for tt, u, y, v, e in m.marcos if tt == t]
    marcos = {"chests": [p for p, _ in de("best")] + [p for p, _ in de("chest")], "boss": None,
              "guards": [p for p, _ in de("guard")], "entrance": de("entrance")[0][0]}
    (VIL / "academia_marcos.json").write_text(json.dumps(marcos, indent=1) + "\n")

    dados = {
        "tamanho": [GW, H, D], "piso": P,
        "entrada": de("entrance")[0][0],
        "npcs": {e: p for p, e in de("npc")},
        "guardas": [e for _, e in de("guard")],
        "centroObservatorio": de("centro")[0][0],
        "andar2": de("andar2")[0][0],
        "passagem": de("passagem")[0][0],
        "ruina": caixa(m, RU0, P - 2, 27, RU1, P + 22, FUNDO),
        "arena": caixa(m, 68, P + 1, 50, 94, P + 10, 76),
        # cor: 0 = âmbar (sob teto), 1 = violeta (ruína), 2 = fria (ao relento, a noite azul)
        "luzes": [[x - CX, y, z - CZ, 1 if na_ruina(x, z) else 0 if coberto(m, x, y, z) else 2] for x, y, z in m.luzes]
                 + [[*rel(m, u, y, v).values(), 1] for u, y, v in LUZ_ROXA],
    }
    (ROOT / "addon/src/world/academia_dados.ts").write_text(
        "// GERADO por art/vilas/academia.py: não editar à mão.\n"
        "/** ponto relativo ao centro; dy = camada do desenho (0 = chão natural) */\n"
        "export interface Ponto { dx: number; dy: number; dz: number }\n"
        "export interface Caixa { x0: number; y0: number; z0: number; x1: number; y1: number; z1: number }\n"
        "export const ACADEMIA: { tamanho: number[]; piso: number; entrada: Ponto; npcs: Record<string, Ponto>; guardas: string[]; centroObservatorio: Ponto; andar2: Ponto; passagem: Ponto; ruina: Caixa; arena: Caixa; luzes: number[][] } = "
        + json.dumps(dados, separators=(",", ":")) + ";\n")

    # ------------- checagens
    cheios = {p for p, (n, _) in m.g.b.items() if n != AIR}
    visto = {p for p in cheios if p[1] == 0}
    fila = list(visto)
    while fila:
        x, y, z = fila.pop()
        for q in ((x + 1, y, z), (x - 1, y, z), (x, y + 1, z), (x, y - 1, z), (x, y, z + 1), (x, y, z - 1)):
            if q in cheios and q not in visto:
                visto.add(q)
                fila.append(q)
    soltos = {(m.x(u), y, v) for u, y, v in m.soltos}
    ruins = sorted(cheios - visto - soltos)
    print("blocos soltos:", len(ruins), [(U0 - x, y, z, m.g.b[x, y, z][0][10:]) for x, y, z in ruins[:12]])
    erros += len(ruins)

    # apoios (lanternas, tapetes, cristais) conferidos no sítio montado, sem as emendas das peças
    m.g.soltos, m.g.marcos = soltos | (cheios - visto), [("chest" if t == "best" else t, m.x(u), y, v) for t, u, y, v, _ in m.marcos if t in ("best", "chest")]
    erros += checar_peca(m.g)

    rot = []
    for f in range(4):
        w, d, g = girar(m.g, f)
        pos = [lambda x, z: (x, z), lambda x, z: (z, GW - 1 - x), lambda x, z: (GW - 1 - x, D - 1 - z), lambda x, z: (D - 1 - z, x)][f]
        def em(u, y, v):
            x, z = pos(m.x(u), v)
            return x, y, z
        ent = next(em(u, y, v) for t, u, y, v, _ in m.marcos if t == "entrance")
        alc = andar_academia(g, ent)
        falta = []
        for t, u, y, v, e in m.marcos:
            x, yy, z = em(u, y, v)
            if t in ("npc", "guard", "andar2", "passagem", "centro", "mirante"):
                if (x, float(yy), z) not in alc:
                    falta.append((t, e, u, y, v))
                elif any(g.get((x, yy + k, z), (AIR,))[0] != AIR and "carpet" not in g[x, yy + k, z][0] for k in (0, 1)):
                    falta.append(("sem espaço", t, e, u, y, v))
            if t in ("chest", "best"):
                if not any((x + a, float(yy + b), z + c) in alc for a, c in ((1, 0), (-1, 0), (0, 1), (0, -1)) for b in (0, -1)):
                    falta.append(("baú inalcançável", u, y, v))
        rot.append(len(falta))
        if falta:
            print("rotação", f, "inalcançável:", falta)
    print("caminho a pé nas 4 rotações, falhas:", rot)
    erros += sum(rot)

    arena = [(m.x(u), y, v) for u in range(68, 94 + 1) for v in range(50, 76 + 1) for y in range(P + 1, P + 11)]
    ocup = [p for p in arena if m.g.b.get(p, (AIR,))[0] != AIR]
    print("arena 27x27x10: ocupados", len(ocup), ocup[:5])
    erros += len(ocup)
    vazio = [(u, v) for u in range(TU - 2, TU + 3) for v in range(TV - 2, TV + 3) for y in range(TOPO + 1, TOPO + 6) if m.get(u, y, v) != "air"]
    print("vazio 5x5 do observatório: ocupados", len(vazio))
    print("chão escuro na área pacífica:", len(m.escuros), "| caminho com luz < 8:", len(m.fracos), [(U0 - x, y, z) for x, y, z in m.fracos[:8]])
    erros += len(vazio) + len(m.escuros) + len(m.fracos)

    cont = sum(1 for n, _ in m.g.b.values() if n != AIR)
    print(f"peças: {len(lay)} | blocos: {cont} | ar explícito: {len(m.g.b) - cont} | luzes do script: {len(m.luzes)} | tamanho {GW}x{H}x{D}")
    print("RESULTADO:", "OK" if not erros else f"{erros} ERRO(S)")
    return erros


LUZ_ROXA = [(u, P + 4, v) for u in (70, 92) for v in (30, 37, 42, 47, 52, 60, 68, 75)] + [(u, P + 4, v) for u in (76, 86) for v in (31, 46, 51, 75, 81)]

if __name__ == "__main__":
    e = exportar()
    if "previas" in sys.argv:
        import academia_previas
        academia_previas.tudo(mundo())
    sys.exit(1 if e else 0)
