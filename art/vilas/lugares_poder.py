"""Os quatro lugares de poder (concepts docs/concept/magia_mundo/lugar_fogo_gelo.webp e lugar_raio_sombra.webp).

Cada lugar é uma grade em (u, y, v): u = esquerda->direita do desenho, v = frente->fundo, (0, 0) = o centro do
SiteRecord; y = 0 é a camada do chão (quem está de pé fica em y = 1). No jogo: dx = -u, dz = v, dy = y - 1.

Gera: peças lugar_<nome>_<i>_<j>_<k>.mcstructure, src/world/lugares_poder_dados.ts (contrato com as regras) e
src/world/lugares_poder_obra_dados.ts (peças, luzes e efeitos).
    /usr/bin/python3 art/vilas/lugares_poder.py             # exporta e confere
    /usr/bin/python3 art/vilas/lugares_poder_previas.py     # folhas em art/vilas/previews
"""
import json, math, os, random, sys
from functools import lru_cache
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from estr_comum import AIR, ROOT, Build

ADDON = Path(os.environ.get("FENDAS_ADDON_ROOT") or ROOT / "addon")
RAIO_MANA = 20
ARENA = 10          # meia largura: 21x21
PASSO = 32
FOCO = "fendas:luz_foco_"
MEDIA_LAJE = "_slab"


def ruido(a, b, s, k=0):
    def h(i, j):
        q = math.sin(i * 127.1 + j * 311.7 + k * 74.7) * 43758.5453
        return q - math.floor(q)
    i, j = math.floor(a / s), math.floor(b / s)
    sm = lambda t: t * t * (3 - 2 * t)
    fx, fy = sm(a / s - i), sm(b / s - j)
    return (h(i, j) * (1 - fx) + h(i + 1, j) * fx) * (1 - fy) + (h(i, j + 1) * (1 - fx) + h(i + 1, j + 1) * fx) * fy


def acaso(*v):
    q = math.sin(sum(x * c for x, c in zip(v, (127.1, 311.7, 74.7, 19.19)))) * 43758.5453
    return q - math.floor(q)


class Lugar:
    def __init__(self, nome, dominio, semente, arena_v):
        self.nome, self.dominio = nome, dominio
        self.b = {}                      # (u, y, v) -> (nome, estados)
        self.r = random.Random(semente)
        self.arena_v = arena_v           # centro da arena em v
        self.guarda = (0, 1, arena_v + 5)
        self.soltos = set()              # pedras que flutuam de propósito
        self.pecas_luz = []
        self.efeitos = []

    def set(self, u, y, v, b, **st):
        if isinstance(b, dict):
            b = self.r.choices(list(b), list(b.values()))[0]
        if b == "air":
            self.b.pop((u, y, v), None)
            return
        n = b if b.startswith("fendas:") else "minecraft:" + b
        self.b[int(u), int(y), int(v)] = (n, tuple(sorted(st.items())))

    def fendas(self, u, y, v, b, fase=0):
        self.set(u, y, v, "fendas:" + b, **{"fendas:fase": fase % 4})

    def foco(self, u, y, v, cor):
        self.set(u, y, v, FOCO + cor)

    def laje(self, u, y, v, b):
        self.set(u, y, v, b, **{"minecraft:vertical_half": "bottom"})

    def get(self, u, y, v):
        c = self.b.get((u, y, v))
        return c and c[0].replace("minecraft:", "")

    def cheio(self, u, y, v):
        n = self.get(u, y, v)
        return n is not None and not n.startswith(FOCO)

    def na_arena(self, u, v):
        return abs(u) <= ARENA and abs(v - self.arena_v) <= ARENA

    def luz(self, id, u, y, v, alcance, alfa, frente=0, **vars):
        self.pecas_luz.append({"id": "fendas:poder_" + id, "u": u, "y": y, "v": v, "alcance": alcance, "alfa": alfa, "frente": frente, "vars": vars})

    def efeito(self, id, u, y, v, cor, cada, vida, fase=0):
        """partícula solta: uma a cada `cada` chamadas de 0,5 s, viva por `vida` segundos"""
        self.efeitos.append({"id": "fendas:poder_" + id, "u": u, "y": y, "v": v, "cor": cor, "cada": cada, "vida": vida, "fase": fase})


def disco(L, raio, cu, cv, pinta, serrilha=3.0, falhas=2.5):
    """chão de contorno irregular: perto da beira some aos pedaços, para se misturar ao terreno"""
    R = int(raio + serrilha + 2)
    for u in range(cu - R, cu + R + 1):
        for v in range(cv - R, cv + R + 1):
            d = math.hypot(u - cu, v - cv) + (ruido(u, v, 5, 7) - .5) * 2 * serrilha
            if d > raio or (d > raio - falhas and acaso(u, v, 3) < (d - raio + falhas) / falhas * .75):
                continue
            b = pinta(u, v, d)
            if b:
                if b.startswith("fendas:"):
                    L.fendas(u, 0, v, b[7:], int(acaso(u, v) * 4))
                else:
                    L.set(u, 0, v, b)


def mancha(u, v, k, faixas, escala=3.5):
    t = ruido(u, v, escala, k) * .72 + ruido(u, v, 1.4, k + 1) * .28
    for lim, b in faixas:
        if t < lim:
            return b
    return faixas[-1][1]


def morro(L, cu, cv, degraus, camada, k, achata=1.0):
    """patamares de contorno torto: degraus = ((raio, altura), ...) de dentro para fora; devolve {(u, v): altura}"""
    alturas = {}
    R = int(degraus[-1][0] + 3)
    for u in range(cu - R, cu + R + 1):
        for v in range(cv - R, cv + R + 1):
            d = math.hypot(u - cu, (v - cv) * achata) + (ruido(u, v, 3.2, k) - .5) * 3.0 + (ruido(u, v, 1.3, k + 1) - .5) * 1.2
            h = next((q for r, q in degraus if d < r), 0)
            if not h:
                continue
            if L.na_arena(u, v):
                continue
            alturas[u, v] = h
            for y in range(1, h + 1):
                L.set(u, y, v, camada(u, y, v, h))
    return alturas


def ligados(L):
    solidos = {p for p in L.b if L.cheio(*p)}
    visto = {p for p in solidos if p[1] == 0}
    fila = list(visto)
    while fila:
        u, y, v = fila.pop()
        for q in ((u + 1, y, v), (u - 1, y, v), (u, y + 1, v), (u, y - 1, v), (u, y, v + 1), (u, y, v - 1)):
            if q in solidos and q not in visto:
                visto.add(q)
                fila.append(q)
    return solidos, visto


def escora(L, chao):
    """chão debaixo de tudo o que está em pé; degrau na diagonal ganha o bloco de baixo"""
    for u, y, v in [p for p in L.b if p[1] == 1 and L.cheio(*p) and not L.cheio(p[0], 0, p[2])]:
        L.set(u, 0, v, chao)
    for _ in range(40):
        solidos, visto = ligados(L)
        soltos = [p for p in solidos - visto - L.soltos if p[1] > 0]
        if not soltos:
            return
        for u, y, v in sorted(soltos, key=lambda p: p[1]):
            if not L.cheio(u, y - 1, v):
                L.b[u, y - 1, v] = L.b[u, y, v]


# ====================================================================== fogo
# meia largura da pedra partida a cada bloco de altura, e o caminho torto da rachadura
PEDRA_LARG = (2, 3, 4, 4, 4, 5, 5, 5, 4, 4, 4, 4, 3, 3, 2, 1)
FENDA = ((0, 1), (0, 1), (1, 1), (1, 1), (0, 2), (-1, 1), (-1, 1), (0, 1), (0, 2), (1, 1), (0, 1), (-1, 2), (-1, 2), (-1, 2), (-1, 3), (-1, 3))


@lru_cache(maxsize=None)
def fogo():
    L = Lugar("fogo", "fogo", 1547, -9)
    escuro = [(.3, "blackstone"), (.45, "coarse_dirt"), (.6, "smooth_basalt"), (.72, "cobbled_deepslate"), (.84, "soul_soil"), (1, "blackstone")]

    def chao(u, v, d):
        dr = math.hypot(u, v - 2)
        if 17.2 < dr + (ruido(u, v, 2.5, 9) - .5) * 2.4 < 18.8 and ruido(u, v, 3, 10) > .3:
            return "black_concrete" if acaso(u, v, 1) < .5 else "blackstone"
        return mancha(u, v, 2, escuro)
    disco(L, 20.5, 0, 2, chao)
    for u in range(-19, 20):                                   # o anel em brasa, quebrado, rente ao chão
        for v in range(-17, 21):
            r = math.hypot(u, v - 2) + (ruido(u, v, 3, 25) - .5) * 1.8
            if 14.8 < r < 15.9 and ruido(u, v, 2.3, 26) > .5 and L.cheio(u, 0, v):
                L.fendas(u, 0, v, "brasa_fenda", u + v)
    # veios de brasa no chão: saem do pé do morro, tortos, e morrem antes do anel
    for k, (u, v, du, dv, n) in enumerate(((-7, 6, -1, -.55, 9), (7, 7, 1, -.35, 10), (-3, 2, -.45, -1, 6), (8, 14, 1, .4, 7), (-8, 14, -1, .35, 8), (4, 2, .3, -1, 5))):
        pu, pv = float(u), float(v)
        for i in range(n):
            pu += du + (acaso(k, i) - .5) * .9
            pv += dv + (acaso(k, i, 2) - .5) * .9
            if acaso(k, i, 3) > .16 and L.cheio(round(pu), 0, round(pv)):
                L.fendas(round(pu), 0, round(pv), "brasa_fenda", i + k)

    def rocha(u, y, v, h):
        if y == h:                                             # a borda de cada patamar, mais clara: lê os degraus
            return "cobbled_deepslate" if acaso(u, v, 5) < .45 else "basalt" if acaso(u, v, 5) < .65 else "deepslate"
        t = ruido(u + v * .5, y, 2.6, 21)
        return "blackstone" if t < .5 else "smooth_basalt" if t < .68 else "deepslate" if t < .82 else "coarse_dirt" if t < .88 else "blackstone"
    alt = morro(L, 0, 11, ((3.8, 9), (5.2, 7), (6.6, 6), (7.8, 4), (9.0, 3), (10.4, 1)), rocha, 31, achata=1.12)
    for u in range(-4, 5):                                     # o assento da pedra
        for v in range(9, 14):
            for y in range(1, 10):
                if y > alt.get((u, v), 0):
                    L.set(u, y, v, rocha(u, y, v, 9))
            alt[u, v] = max(9, alt.get((u, v), 0))
    for (u, v), h in alt.items():                              # lascas e degraus de meia laje
        k = acaso(u, v, 8)
        if h < 9 and k < .14 and abs(u) > 1:
            L.laje(u, h + 1, v, "blackstone_slab" if k < .07 else "cobbled_deepslate_slab")
        elif 2 < h < 8 and k > .95:
            L.set(u, h + 1, v, "blackstone_wall")
    # a pedra alta partida: duas metades claras, rachadas, com a fenda no meio
    base = 10

    def clara(u, y, v):
        t = ruido(u * 2.2 + v, y * .45, 2.0, 51)                # veios em pé
        return "polished_tuff" if t < .2 else "smooth_sandstone" if t < .42 else "diorite" if t < .68 else "polished_diorite"
    for i, meia in enumerate(PEDRA_LARG):
        y = base + i
        c, larg = FENDA[i]
        for u in range(-meia, meia + 1):
            for v in ((10, 11, 12) if abs(u) < meia else (11, 12)):
                L.set(u, y, v, clara(u, y, v))
        for u in range(c, c + larg):
            L.b.pop((u, y, 10), None)
            L.b.pop((u, y, 9), None)
            if i < 10:
                L.fendas(u, y, 11, "brasa_fenda", y + u)
            elif i < 12:                                       # daqui para cima a pedra se abre até o céu
                L.fendas(u, y, 12, "brasa_fenda", y + u)
                L.b.pop((u, y, 11), None)
            else:
                L.b.pop((u, y, 11), None)
                L.b.pop((u, y, 12), None)
        if i < 9 and i % 3 == 1:                               # a mesma fenda vista de trás, em lascas
            L.b.pop((c, y, 12), None)
    # rachas finas e pretas que saem da fenda, em diagonal, cada uma de um jeito (nada de contorno de olho)
    for linha in (((-1, 3), (-2, 3), (-2, 2), (-3, 2)), ((2, 8), (3, 8), (3, 9), (4, 9)), ((-2, 11), (-3, 12)), ((2, 2), (3, 1))):
        for u, i in linha:
            if L.cheio(u, base + i, 10):
                L.set(u, base + i, 10, "cracked_stone_bricks")
    # a fenda continua morro abaixo, funda, em zigue-zague
    u = 0
    desvio = {8: 1, 7: 1, 6: -1, 5: 0, 4: 1, 3: 1, 2: 1, 1: -1}
    for v in range(8, -1, -1):
        for passo in range(1):
            nu = u + desvio.get(v, 0)
            for q in sorted({u, nu}):
                h = max((y for y in range(1, 20) if L.cheio(q, y, v)), default=0)
                if h >= 1:
                    L.b.pop((q, h, v), None)
                    if h >= 2:
                        L.fendas(q, h - 1, v, "brasa_fenda", v + q)
                    else:
                        L.fendas(q, 0, v, "brasa_fenda", v + q)
                elif v > -1:
                    L.fendas(q, 0, v, "brasa_fenda", v + q)
            u = nu
    for u, y, v in ((-6, 0, 8), (6, 0, 9)):
        h = max((q for q in range(1, 12) if L.cheio(u, q, v)), default=0)
        if h >= 2:
            L.b.pop((u, h, v), None)
            L.fendas(u, h - 1, v, "brasa_fenda", u)
    # duas pedras caídas fora da arena
    for cu, cv, n in ((-15, -5, 3), (15, 1, 2), (-14, 16, 2)):
        for du, dv, h in ((0, 0, n), (1, 0, n - 1), (0, 1, 1), (-1, 0, 1)):
            for y in range(1, h + 1):
                L.set(cu + du, y, cv + dv, "blackstone" if y < h else "smooth_basalt")
    # luz forte: dentro da fenda (alto) e no pé dela
    L.foco(FENDA[5][0], base + 5, 9, "brasa")
    L.foco(1, 7, 3, "brasa")
    L.luz("halo", 0, base + 6, 9.2, 96, .30, frente=2.5, rx=5.5, rz=6.5, r=1, g=.42, b=.08)
    L.luz("halo", 0, 4, 3, 64, .18, frente=2, rx=5, rz=3.5, r=1, g=.3, b=.05)
    L.efeito("brasa", 0, base + 8, 10, [1, .5, .12], 2, 4)         # 4 vivas
    L.efeito("brasa", 0, 3, 4, [1, .35, .08], 4, 4, fase=1)        # 2 vivas
    L.efeito("brasa", -9, 1, 6, [1, .4, .1], 8, 4, fase=3)         # 1 viva
    escora(L, "blackstone")
    return L


# ====================================================================== gelo
# a onda: (u, y, meia largura) do eixo, do pé à ponta que dobra
ONDA = ((0, -1, 5.4), (0, 4, 5.1), (-.3, 10, 4.3), (0, 15, 3.6), (.8, 19, 3.0), (2.5, 22.5, 2.8), (5, 24.6, 2.7),
        (7.8, 24.4, 2.5), (9.8, 22.4, 2.1), (10.8, 19.5, 1.6), (11.1, 17, 1.0))
# colunas coladas no corpo e umas nas outras: (u, v, largura, fundo, altura), descendo em degraus para os lados
COLUNAS = ((-7, 8, 3, 3, 18), (-10, 7, 3, 3, 14), (-12, 9, 2, 3, 11), (-14, 7, 2, 3, 9), (-16, 8, 2, 2, 6), (-18, 7, 2, 2, 3),
           (5, 8, 3, 3, 16), (8, 8, 3, 3, 13), (11, 9, 2, 3, 10), (13, 7, 2, 3, 8), (15, 8, 2, 2, 5), (17, 7, 2, 2, 3),
           # alas que avançam dos dois lados da poça, fora da arena
           (-13, 4, 2, 3, 7), (-12, 1, 2, 3, 5), (-13, -2, 2, 3, 4), (-12, -5, 2, 3, 2),
           (11, 4, 3, 3, 6), (12, 1, 2, 3, 5), (11, -2, 2, 3, 3),
           # degraus curtos na frente do pé
           (-4, 5, 2, 2, 6), (-2, 4, 2, 2, 3), (1, 4, 2, 2, 8), (3, 5, 2, 2, 4), (-6, 6, 2, 2, 9), (5, 6, 2, 2, 7),
           # costas
           (-4, 12, 3, 2, 12), (2, 12, 3, 2, 14))


def eixo_da_onda(u, y):
    """(folga até a borda, desvio para o lado do eixo, meia largura) no ponto mais perto da onda"""
    melhor = None
    for (au, ay, al), (bu, by, bl) in zip(ONDA, ONDA[1:]):
        du, dy = bu - au, by - ay
        t = max(0, min(1, ((u - au) * du + (y - ay) * dy) / (du * du + dy * dy)))
        pu, py = au + du * t, ay + dy * t
        meia = al + (bl - al) * t
        d = math.hypot(u - pu, y - py)
        if melhor is None or d - meia < melhor[0]:
            lado = d if du * (y - py) - dy * (u - pu) >= 0 else -d
            melhor = (d - meia, lado, meia)
    return melhor


@lru_cache(maxsize=None)
def gelo():
    L = Lugar("gelo", "gelo", 1548, -9)

    def chao(u, v, d):
        dp = math.hypot(u * .92, v + 6) + (ruido(u, v, 3.5, 12) - .5) * 2.6
        if dp < 9.5:
            return "fendas:gelo_manso"
        dr = math.hypot(u, v - 2) + (ruido(u, v, 3, 13) - .5) * 2
        if 17 < dr < 19:
            return "packed_ice"
        return "snow" if ruido(u, v, 2.2, 14) < .8 else "calcite"
    disco(L, 20.5, 0, 2, chao)

    def poe(u, y, v, b):
        if b.startswith("fendas:"):
            L.fendas(u, y, v, b[7:], int(acaso(u, v, y // 3) * 4))
        else:
            L.set(u, y, v, b)

    def tom(fio, y, fenda=False):
        """claro por toda parte; o azul escuro só no fundo das fendas e no pé"""
        t = acaso(fio, 5, 9)
        if fenda:
            return "blue_ice" if t < .3 else "packed_ice"
        if y <= 1 and t < .35:
            return "blue_ice"
        return "packed_ice" if t < .2 else "fendas:gelo_alto"
    # o corpo: uma massa só, do pé à ponta da onda, com os fios acompanhando a curva
    for y in range(1, 28):
        for u in range(-7, 14):
            folga, lado, meia = eixo_da_onda(u, y)
            if folga > .25:
                continue
            fio = int(round(lado * .9))
            k = min(1, abs(lado) / (meia + .3))
            fundo = max(1.0, (1.0 + meia * .52) * math.sqrt(1 - .62 * k * k))
            ressalto = (-.6, .7, .1)[fio % 3]                   # caneluras: fio saliente, fio fundo
            v0, v1 = int(round(9.5 - fundo - ressalto)), int(round(9.5 + fundo))
            for v in range(v0, v1 + 1):
                poe(u, y, v, tom(fio, y, fenda=v == v0 and fio % 6 == 0))
    for k, (cu, cv, larg, prof, h) in enumerate(COLUNAS):
        for du in range(larg):
            for dv in range(prof):
                # o topo de cada coluna desce para os cantos, sem tampa reta
                hh = h - int(acaso(k, du, dv) * 2.6) - (1 if du in (0, larg - 1) and dv == prof - 1 else 0)
                for y in range(1, max(2, hh) + 1):
                    b = tom(k * 7 + du + 2 * dv, y)
                    if y == max(2, hh) and acaso(cu + du, cv + dv, 3) < .45:
                        b = "snow"
                    if not L.cheio(cu + du, y, cv + dv):
                        poe(cu + du, y, cv + dv, b)
    # borda da poça: lajes brancas soltas, baixas
    for u in range(-13, 14):
        for v in range(-17, 6):
            dp = math.hypot(u * .92, v + 6) + (ruido(u, v, 3.5, 12) - .5) * 2.6
            if 9.5 <= dp < 10.4 and ruido(u, v, 2, 15) > .62 and not L.cheio(u, 1, v):
                L.laje(u, 1, v, "quartz_slab")
    for u, y, v in list(L.b):
        if y and L.na_arena(u, v) and not L.get(u, y, v).endswith(MEDIA_LAJE):
            L.b.pop((u, y, v))

    def a_frente(u, y, v):
        while L.cheio(u, y, v):
            v -= 1
        return v
    # luz pontual nos pontos fortes; em volta, luz de apoio ciano espalhada pela massa inteira
    for u, y, cor in ((0, 5, "geada"), (0, 14, "geada"), (5, 23, "geada"), (-9, 8, "geada"),
                      (-3, 9, "geada_fraca"), (3, 11, "geada_fraca"), (-1, 20, "geada_fraca"), (9, 21, "geada_fraca"),
                      (9, 6, "geada_fraca"), (-14, 4, "geada_fraca"), (14, 4, "geada_fraca"), (-11, 11, "geada_fraca"), (10, 11, "geada_fraca")):
        L.foco(u, y, a_frente(u, y, 6) - 1, cor)
    L.luz("halo", 0, 9, 3, 96, .07, frente=3, rx=6.5, rz=8, r=.5, g=.92, b=1)
    L.luz("halo", 5, 23, 6, 96, .07, frente=3, rx=5, rz=4, r=.55, g=.95, b=1)
    for k, (u, v) in enumerate(((-9, 1), (9, 2), (-5, 3), (5, 3))):
        L.efeito("nevoa", u, 1, v, [.66, .9, 1], 16, 8, fase=k * 3)   # 1 viva cada
    L.efeito("nevoa", 0, 1, 2, [.75, .93, 1], 16, 8, fase=2)
    L.efeito("faisca", 2, 14, 3, [.8, .97, 1], 4, 1.2)
    escora(L, "snow")
    return L


# ====================================================================== raio
# (centro, largura) da racha a cada bloco de altura do tronco
RACHA = ((0, 1), (0, 1), (1, 1), (1, 2), (0, 2), (-1, 1), (-1, 2), (0, 2), (1, 2), (1, 1), (0, 2), (-1, 3), (-1, 2), (0, 2), (1, 3), (1, 2),
         (0, 3), (0, 3), (0, 3), (0, 5), (0, 5))
@lru_cache(maxsize=None)
def raio():
    L = Lugar("raio", "raio", 1549, -9)

    def chao(u, v, d):
        dr = math.hypot(u, v - 2) + (ruido(u, v, 3, 16) - .5) * 2.6
        if 15.5 < dr < 17.6 and ruido(u, v, 3, 17) > .35:
            return mancha(u, v, 18, [(.45, "cobblestone"), (.62, "andesite"), (1, "gravel")], 2) if False else mancha(u, v, 18, [(.45, "cobblestone"), (.62, "andesite"), (1, "stone")], 2)
        return mancha(u, v, 2, [(.36, "grass_block"), (.55, "coarse_dirt"), (.66, "podzol"), (.8, "stone"), (1, "cobblestone")])
    disco(L, 20.5, 0, 2, chao)

    def rocha(u, y, v, h):
        if y == h:                                             # a beira dos patamares: pedra clara e capim
            t = ruido(u, v, 2.4, 61)
            return "grass_block" if t < .3 else "cobblestone" if t < .55 else "andesite" if t < .85 else "stone"
        t = ruido(u + v * .4, y, 2.4, 62)
        return "dirt" if t < .42 else "coarse_dirt" if t < .6 else "cobblestone" if t < .76 else "mossy_cobblestone" if t < .84 else "dirt"
    alt = morro(L, 0, 11, ((4.6, 6), (6.6, 5), (8.4, 3), (10.0, 2), (11.6, 1)), rocha, 63, achata=1.1)
    for u in range(-3, 4):
        for v in range(9, 14):
            for y in range(1, 7):
                if y > alt.get((u, v), 0):
                    L.set(u, y, v, rocha(u, y, v, 6))
    casca = lambda u, y, v: "spruce_wood" if ruido(u * 2 + v, y, 3, 71) < .45 else "dark_oak_wood" if ruido(u * 2 + v, y, 3, 71) < .8 else "stripped_dark_oak_wood"
    madeira = lambda u, y, v, eixo="y": L.set(u, y, v, casca(u, y, v), pillar_axis=eixo)
    # raízes que descem o morro
    for du, dv, n in ((1, 0, 7), (-1, 0, 7), (.7, -.7, 6), (-.8, -.5, 6), (.5, 1, 5), (-.6, .9, 5)):
        for i in range(2, n + 1):
            u, v = round(du * i), round(11 + dv * i)
            h = max((y for y in range(1, 9) if L.cheio(u, y, v)), default=0)
            topo = max(h + 1, 9 - i)
            for y in range(h + 1, min(topo, h + 2) + 1):
                madeira(u, y, v, "x" if abs(du) > abs(dv) else "z")
    # o tronco: duas metades que se abrem de baixo para cima, com a luz no fundo da racha
    meio = {}
    for y in range(7, 28):
        t = (y - 7) / 20
        ext = 4.0 - 1.9 * min(1, t * 1.3)                      # espessura de cada lado da racha
        c, vao = RACHA[y - 7]                                   # a racha quebra como o raio caiu
        e, d_ = vao // 2, (vao + 1) // 2                        # quanto a racha abre para cada lado
        abre = t * 1.2
        meio[y] = (c, vao)
        for u in range(-9, 10):
            for v in range(9, 14):
                lado = u - c
                if -e <= lado < d_:
                    continue
                d = -lado - e if lado < 0 else lado - d_ + 1
                prof = 2.2 - 1.2 * t
                if d <= ext - .6 + abre * .3 and abs(v - 11) <= prof + (acaso(u, v, 5) - .5) * .9:
                    if y > 22 and lado < 0 and y > 26 - (abs(lado) % 3):      # a metade esquerda quebrou mais baixo
                        continue
                    madeira(u, y, v)
        if y < 23:
            for u in range(c - e, c + d_):
                L.fendas(u, y, 11, "veio_raio", y)
                L.set(u, y, 12, casca(u, y, 12), pillar_axis="y")
                L.b.pop((u, y, 10), None)
                L.b.pop((u, y, 9), None)
    for y in range(1, 9):                                       # a fenda chega ao pé, pelo morro
        u = round((ruido(y, 1, 2.5, 73) - .5) * 2)
        v = max((q for q in range(3, 10) if not L.cheio(u, y, q)), default=None)
        q = next((q for q in range(2, 12) if L.cheio(u, y, q)), None)
        if q is not None and y >= 3:
            L.fendas(u, y, q, "veio_raio", y)
            if y % 3:
                L.fendas(u + 1, y, q, "veio_raio", y) if L.cheio(u + 1, y, q) else None

    def galho(u, y, v, du, dv, n, sobe):
        """barra em degraus, sempre face a face, nascendo da casca do tronco"""
        cheias = [q for q in range(-5, 6) if (L.get(q, y, 11) or "").endswith("_wood")]
        if du and cheias:
            u = max(cheias) if du > 0 else min(cheias)
        for i in range(n):
            u, v = u + du, v + dv
            madeira(u, y, v, "x" if du else "z")
            if i % sobe == sobe - 1:
                y += 1
                madeira(u, y, v)
        L.set(u, y + 1, v, "dark_oak_fence")
        L.set(u, y + 2, v, "dark_oak_fence")
        L.set(u + du, y, v + dv, "dark_oak_fence")
    galho(-3, 14, 11, -1, 0, 6, 2)
    galho(3, 17, 11, 1, 0, 6, 2)
    galho(-3, 21, 11, -1, 0, 3, 1)
    galho(3, 22, 11, 1, 0, 3, 1)
    galho(-2, 18, 12, 0, 1, 3, 2)
    for u, y0, n in ((-3, 24, 4), (-2, 26, 3), (3, 27, 5), (2, 27, 3), (4, 27, 2)):     # pontas lascadas no alto
        y = y0
        while y > 8 and not L.cheio(u, y - 1, 11):
            y -= 1
        for q in range(y, y0 + n):
            madeira(u, q, 11) if q < y0 + n - 2 else L.set(u, q, 11, "dark_oak_fence")
    # tufos de capim no morro e no chão de fora
    for (u, y, v), (n, _) in list(L.b.items()):
        if n == "minecraft:grass_block" and (u, y + 1, v) not in L.b and not L.na_arena(u, v) and acaso(u, v, 13) < .5:
            L.set(u, y + 1, v, "short_grass" if acaso(u, v, 14) < .7 else "short_dry_grass")
    # pedras que flutuam
    for u, y, v, b in ((-9, 13, 8, "andesite"), (-8, 19, 13, "cobblestone"), (-11, 10, 12, "cobblestone"), (9, 11, 8, "andesite"),
                       (11, 16, 12, "cobblestone"), (8, 22, 9, "andesite"), (-6, 24, 8, "cobblestone"), (10, 8, 15, "cobblestone"), (-10, 17, 6, "andesite"), (7, 14, 5, "stone")):
        L.set(u, y, v, b)
        L.soltos.add((u, y, v))
    # luz: dentro da racha (no meio e no alto) e no pé
    for y in (13, 22):
        c = meio[y][0]
        L.foco(c, y, 9, "raio")
    L.luz("halo", 0, 16, 9, 96, .24, frente=2.5, rx=4.5, rz=10, r=.62, g=.3, b=1)
    L.luz("halo", 0, 8, 6, 64, .2, frente=2, rx=4.5, rz=3, r=.62, g=.36, b=1)
    for k, (u, y, v) in enumerate(((-7, 12, 9), (8, 15, 10), (-9, 18, 12), (9, 21, 9))):
        L.efeito("pedra", u, y, v, [1, 1, 1], 16, 8, fase=k * 4)     # 1 viva cada
    L.efeito("faisca", 0, 12, 8, [.8, .55, 1], 4, 1.2)
    L.efeito("faisca", 0, 20, 8, [.8, .55, 1], 4, 1.2, fase=2)
    escora(L, "coarse_dirt")
    return L


# ====================================================================== sombra
# pedras inclinadas: (graus a partir da frente, horário; raio; largura; fundo; altura; inclinação em blocos por nível)
PEDRAS = ((-70, 16.5, 4, 3, 14, .24), (-117, 17, 4, 3, 9, .2), (-158, 17.5, 3, 2, 11, .25), (163, 17, 3, 2, 8, -.2),
          (132, 17, 4, 3, 19, .18), (103, 16.5, 3, 2, 13, -.25), (68, 16, 3, 3, 10, .2), (36, 17.5, 2, 2, 6, -.3))
BLOCOS_BAIXOS = ((-38, 15.5, 2), (-95, 15, 1), (15, 18, 1), (86, 15.5, 1), (-20, 19, 1))
# o facho: pontos (u, y, v) por onde passa; o último é onde ele cai, na borda, longe do centro
FACHO = ((-13.0, 48.0, 9.0), (-3.0, 16.0, 3.0), (3.0, 7.0, 4.0), (11.0, 2.0, 7.0))


def polar(graus, r):
    a = math.radians(graus)
    return r * math.sin(a), -r * math.cos(a)


@lru_cache(maxsize=None)
def sombra():
    L = Lugar("sombra", "sombra", 1550, 0)
    L.guarda = (0, 1, 4)

    def chao(u, v, d):
        r = math.hypot(u, v) + (ruido(u, v, 3, 19) - .5) * 1.2
        if r <= 11.3:                                            # a lagoa seca: névoa escura em espiral
            a = math.atan2(v, u)
            k = math.sin(a * 2 + r * .72) + (ruido(u, v, 2.2, 20) - .5) * 1.3
            if r < 2.2:
                return "black_concrete"
            return "black_concrete" if k < -.3 else "black_terracotta" if k < .15 else "purple_terracotta" if k < .65 else "light_blue_terracotta" if k < 1.15 else "light_gray_concrete"
        if r <= 12.8:
            return "tuff" if acaso(u, v, 2) < .55 else "andesite"
        return mancha(u, v, 2, [(.3, "deepslate"), (.5, "cobbled_deepslate"), (.66, "tuff"), (.8, "blackstone"), (1, "coarse_dirt")])
    disco(L, 21, 0, 0, chao)
    # beirada: lajes em degrau, rentes
    for u in range(-14, 15):
        for v in range(-14, 15):
            r = math.hypot(u, v) + (ruido(u, v, 3, 19) - .5) * 1.2
            if 11.3 < r <= 12.6 and ruido(u, v, 1.6, 22) > .22:
                L.laje(u, 1, v, "tuff_slab" if ruido(u, v, 2, 23) > .5 else "cobbled_deepslate_slab")

    negra = lambda u, y, v: "black_concrete" if ruido(u + v, y, 3.2, 81) < .3 else "blackstone" if ruido(u + v, y, 3.2, 81) < .7 else "coal_block" if ruido(u + v, y, 3.2, 81) < .84 else "polished_blackstone"

    def eixo(u, v):
        return "x" if abs(u) > abs(v) else "z"
    for i, (g, r, larg, fundo, alto, incl) in enumerate(PEDRAS):
        cu, cv = polar(g, r)
        tu, tv = math.cos(math.radians(g)), math.sin(math.radians(g))     # tombam de lado, ao longo do anel
        nu, nv = -tv, tu
        cheias = []
        for y in range(0, alto + 1):
            t = y / alto
            l = larg * (1 - .45 * t * t)
            f = fundo * (1 - .4 * t)
            ou, ov = cu + tu * incl * y, cv + tv * incl * y
            for u in range(int(ou - larg - 3), int(ou + larg + 4)):
                for v in range(int(ov - larg - 3), int(ov + larg + 4)):
                    a = (u - ou) * tu + (v - ov) * tv
                    b = (u - ou) * nu + (v - ov) * nv
                    if abs(a) <= l / 2 + .15 and abs(b) <= f / 2 + .15 and not (y > alto - 3 and a * (1 if i % 2 else -1) > l / 2 - (y - alto + 3) * .55):
                        L.set(u, y, v, negra(u, y, v))
                        cheias.append((u, y, v))
        for du, dv in ((2, 0), (-2, 1), (0, 2), (1, -2), (-1, -2)):
            u, v = round(cu) + du, round(cv) + dv
            if math.hypot(u, v) > 14.6 and not L.cheio(u, 1, v) and acaso(u, v, 24) < .65:
                L.set(u, 1, v, negra(u, 1, v)) if acaso(u, v, 25) < .5 else L.laje(u, 1, v, "blackstone_slab")
    for g, r, h in BLOCOS_BAIXOS:
        cu, cv = (round(c) for c in polar(g, r))
        for du in range(-1, 2):
            for dv in range(-1, 2):
                if abs(du) + abs(dv) < 2 or acaso(du, dv, cu) < .4:
                    for y in range(1, h + 1 + (du == 0 and dv == 0)):
                        L.set(cu + du, y, cv + dv, negra(cu + du, y, cv + dv))
        L.laje(cu, h + 2, cv, "blackstone_slab")
    # moitas secas fora da lagoa
    for u in range(-20, 21):
        for v in range(-20, 21):
            if 14.5 < math.hypot(u, v) < 19.5 and L.cheio(u, 0, v) and not L.cheio(u, 1, v) and L.get(u, 0, v) == "coarse_dirt" and acaso(u, v, 26) < .35:
                L.set(u, 1, v, "short_dry_grass")
    # o pé do facho: uma pedra pálida na beirada, onde o luar cai
    fu, _, fv = (round(c) for c in FACHO[-1])
    for du, dv in ((0, 0), (1, 0), (0, 1), (-1, 0), (0, -1)):
        L.set(fu + du, 0, fv + dv, "calcite" if du == dv == 0 else "polished_diorite")
    L.foco(fu, 2, fv, "lua")
    L.foco(-3, 12, 3, "breu")
    L.foco(2, 7, -4, "breu")
    for u, v in ((-9, 6), (9, -2), (0, -11), (-11, -3), (7, 11)):
        L.foco(u, 5, v, "breu")
    L.foco(-9, 3, -9, "breu")
    L.foco(9, 3, -9, "breu")
    L.foco(0, 4, 13, "breu")
    # a beira: prata e violeta alternados, rente à borda da lagoa
    for i, g in enumerate(range(0, 360, 30)):
        u, v = (round(c) for c in polar(g + 8, 11.8))
        L.foco(u, 2, v, "lua_fraca" if i % 2 else "breu")
    # a face de cada pedra que olha para o centro
    for i, (g, r, larg, fundo, alto, incl) in enumerate(PEDRAS):
        u, v = (round(c) for c in polar(g, r - fundo / 2 - 1.6))
        for k, y in enumerate((max(3, int(alto * .35)), int(alto * .75))):
            while L.cheio(u, y, v):
                y += 1
            L.foco(u, y, v, "breu" if (i + k) % 2 else "lua_fraca")
    for k, (a, b) in enumerate(zip(FACHO, FACHO[1:])):
        d = [q - p for p, q in zip(a, b)]
        n = math.sqrt(sum(c * c for c in d))
        meio = [(p + q) / 2 for p, q in zip(a, b)]
        L.luz("facho", meio[0], meio[1], meio[2], 110, (.38, .46, .52)[k], meio=round(n / 2 + .35, 2), larg=(1.5, .9, .65)[k],
              dx=round(-d[0] / n, 3), dy=round(d[1] / n, 3), dz=round(d[2] / n, 3), r=.72, g=.8, b=1)
    L.luz("halo", fu, 1.6, fv, 64, .3, rx=2.6, rz=2, r=.7, g=.78, b=1)
    for k, (u, v) in enumerate(((-5, 3), (4, -4), (-3, -5), (6, 2))):
        L.efeito("nevoa", u, 1, v, [.52, .44, .78], 16, 8, fase=k * 4)   # 1 viva cada
    escora(L, "deepslate")
    return L


LUGARES = {"fogo": fogo, "gelo": gelo, "raio": raio, "sombra": sombra}


# ====================================================================== peças e checagens
def caixa(L):
    lo = [min(p[a] for p in L.b) for a in range(3)]
    hi = [max(p[a] for p in L.b) for a in range(3)]
    return lo, hi


def pecas(L):
    """fatias de até 32³ no eixo do arquivo (x = -u)"""
    g = {(-u, y, v): c for (u, y, v), c in L.b.items()}
    lo = [min(p[a] for p in g) for a in range(3)]
    baldes = {}
    for p in g:
        baldes.setdefault(tuple((p[a] - lo[a]) // PASSO for a in range(3)), []).append(p)
    for (i, j, k), cs in sorted(baldes.items()):
        m = [min(c[a] for c in cs) for a in range(3)]
        M = [max(c[a] for c in cs) for a in range(3)]
        b = Build(f"lugar_{L.nome}_{i}_{j}_{k}", *(M[a] - m[a] + 1 for a in range(3)))
        for c in cs:
            b.b[tuple(c[a] - m[a] for a in range(3))] = g[c]
        yield b, m


def checar(L):
    erros = []
    solidos = {p for p in L.b if L.cheio(*p)}
    visto = {p for p in solidos if p[1] == 0}
    fila = list(visto)
    while fila:
        u, y, v = fila.pop()
        for q in ((u + 1, y, v), (u - 1, y, v), (u, y + 1, v), (u, y - 1, v), (u, y, v + 1), (u, y, v - 1)):
            if q in solidos and q not in visto:
                visto.add(q)
                fila.append(q)
    soltos = sorted(solidos - visto - L.soltos)
    if soltos:
        erros.append(f"{len(soltos)} blocos soltos: {[(p, L.get(*p)) for p in soltos[:8]]}")
    for p in solidos:
        n = L.get(*p)
        u, y, v = p
        if n in ("short_grass", "short_dry_grass") and L.get(u, y - 1, v) not in ("grass_block", "coarse_dirt", "podzol", "dirt"):
            erros.append(f"planta sem chão {p}")
        if n in ("sand", "red_sand", "gravel") or "powder" in n:
            erros.append(f"bloco que cai {p}")
        if n in ("magma", "lava", "fire", "ice", "snow_layer"):
            erros.append(f"bloco proibido {n} {p}")
    ocup = [(u, y, v, L.get(u, y, v)) for u in range(-ARENA, ARENA + 1) for v in range(L.arena_v - ARENA, L.arena_v + ARENA + 1)
            for y in range(1, 6) if L.cheio(u, y, v) and not (y == 1 and L.get(u, y, v).endswith(MEDIA_LAJE))]
    if ocup:
        erros.append(f"arena ocupada em {len(ocup)}: {ocup[:8]}")
    u, y, v = L.guarda
    if L.cheio(u, y, v) or L.cheio(u, y + 1, v) or not L.na_arena(u, v):
        erros.append(f"guarda ocupado {L.get(u, y, v)}")
    lo, hi = caixa(L)
    if max(hi[0] - lo[0], hi[2] - lo[2]) + 1 > 45:
        erros.append(f"grande demais: {hi[0] - lo[0] + 1}x{hi[2] - lo[2] + 1}")
    # vivas: duas por peça de luz e vida/(cada*0,5) por efeito
    vivas = 2 * len(L.pecas_luz) + sum(e["vida"] / (e["cada"] * .5) for e in L.efeitos)
    if vivas > 14.01:
        erros.append(f"partículas demais: {vivas}")
    return erros, vivas


def resumo(L):
    lo, hi = caixa(L)
    erros, vivas = checar(L)
    n = sum(1 for p in L.b if L.cheio(*p))
    focos = sum(1 for p in L.b if not L.cheio(*p))
    return erros, f"{L.nome}: {hi[0] - lo[0] + 1}x{hi[1] - lo[1] + 1}x{hi[2] - lo[2] + 1} | {n} blocos, {focos} focos de luz | partículas vivas ~{vivas:.1f}"


def exportar(quais=None):
    pasta = ADDON / "BP/structures/fendas"
    obra, contrato, falhas = {}, {}, 0
    for nome, fn in LUGARES.items():
        L = fn()
        for velho in pasta.glob(f"lugar_{nome}_*.mcstructure"):
            velho.unlink()
        lista = []
        for b, (x0, y0, z0) in pecas(L):
            b.save(pasta / f"{b.name}.mcstructure")
            lista.append({"id": b.name, "dx": x0, "dy": y0 - 1, "dz": z0})
        lo, hi = caixa(L)
        obra["lugar_" + nome] = {
            "pecas": lista,
            # [dx, dy, dz, id]
            "luzes": [[-u, y - 1, v, L.b[u, y, v][0]] for u, y, v in sorted(L.b) if L.get(u, y, v).startswith(FOCO)],
            "soltos": [[-u, y - 1, v] for u, y, v in sorted(L.soltos)],
            "arena": {"dx": 0, "dz": L.arena_v, "meia": ARENA},
            "caixa": {"x0": -hi[0], "x1": -lo[0], "y1": hi[1] - 1, "z0": lo[2], "z1": hi[2]},
            "chegada": {"dx": 0, "dy": 0, "dz": -20},
            "pecasLuz": [{"id": q["id"], "dx": round(-q["u"], 2), "dy": round(q["y"] - 1, 2),
                          "dz": q["v"], "alcance": q["alcance"], "alfa": q["alfa"], "frente": q["frente"], "vars": q["vars"]} for q in L.pecas_luz],
            "efeitos": [{"id": e["id"], "dx": -e["u"], "dy": e["y"] - 1, "dz": e["v"], "cor": e["cor"], "cada": e["cada"], "fase": e["fase"], "vida": e["vida"]} for e in L.efeitos],
        }
        u, y, v = L.guarda
        contrato["lugar_" + nome] = {"dominio": L.dominio, "raio": RAIO_MANA, "guarda": {"dx": -u, "dy": y - 1, "dz": v}}
        erros, txt = resumo(L)
        print(txt, f"| peças: {len(lista)}")
        for e in erros:
            print("  ERRO", e)
        falhas += len(erros)
    topo = "// GERADO por art/vilas/lugares_poder.py: não editar à mão.\n"
    (ADDON / "src/world/lugares_poder_dados.ts").write_text(
        topo + 'import type { Dominio } from "../magia/formas";\n\n'
        "/** contrato com as regras: centro = center do SiteRecord; raio = onde o lugar age; guarda = onde o guardião fica em pé */\n"
        "export const LUGARES_PODER: Record<string, { dominio: Dominio; raio: number; guarda: { dx: number; dy: number; dz: number } }> = "
        + json.dumps(contrato, separators=(", ", ": ")) + ";\n")
    (ADDON / "src/world/lugares_poder_obra_dados.ts").write_text(
        topo + "/** tudo relativo ao centro (dy 0 = quem está de pé no chão) */\n"
        "export interface ObraDePoder {\n"
        "  pecas: { id: string; dx: number; dy: number; dz: number }[];\n"
        "  luzes: (number | string)[][];\n  soltos: number[][];\n"
        "  arena: { dx: number; dz: number; meia: number };\n"
        "  caixa: { x0: number; x1: number; y1: number; z0: number; z1: number };\n"
        "  chegada: { dx: number; dy: number; dz: number };\n"
        "  pecasLuz: { id: string; dx: number; dy: number; dz: number; alcance: number; alfa: number; frente: number; vars: Record<string, number> }[];\n"
        "  efeitos: { id: string; dx: number; dy: number; dz: number; cor: number[]; cada: number; fase: number; vida: number }[];\n}\n"
        "export const OBRAS: Record<string, ObraDePoder> = " + json.dumps(obra, separators=(",", ":")) + ";\n")
    print("RESULTADO:", "OK" if not falhas else f"{falhas} ERRO(S)")
    return falhas


if __name__ == "__main__":
    sys.exit(1 if exportar() else 0)
