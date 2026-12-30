#!/usr/bin/env python3
"""O Último Ator (fendas:ator), 0.16.11. Modelo, atlas e clipes, do zero.

48 px (3 blocos) em pé, 40 curvado no choro. Frente = -Z, direita do personagem = +X, 16 px = 1 bloco.
Cada clipe é a POSE INTEIRA (o controlador não deve somar idle/move às ações); só `hit` é aditivo.

Peças por fase (render controller; use curinga nos ossos com filhos: casaco_fechado*, casaco_asas*, agua*):
  riso: mascara_riso, casaco_fechado*      choro: mascara_choro, casaco_fechado*, agua*
  fúria: mascara_furia, casaco_asas*       reserva_a/reserva_b sempre (o arremesso as esconde por escala).
  troca_choro/troca_furia: mostrar TUDO durante o clipe; as escalas do próprio clipe escondem o que não vale.

Do kit dos bandidos vêm só a matemática, o IK, o cozimento e a gravação; geometria, pintura e poses são daqui.
Rodar: (ulimit -S -v 3000000; nice -n 19 /usr/bin/python3 art/blockbench/build_ator.py)
"""
import json
import math
import sys

sys.dont_write_bytecode = True
from PIL import Image

import bandidos_kit as K
import build_dis_desbotados as D
from build_dis_desbotados import FACES, I3, euler, hexc, mmul, mt, mv, unit

STEM = "ator"
K.SIZE = D.SIZE = 256
K.FPS = 20  # todos os impactos do contrato caem em quadro inteiro de 1/20 s
TAU = math.tau

CLIPES = ("idle_riso", "idle_choro", "idle_furia", "move_riso", "move_choro", "move_furia", "espera", "intro", "duplo",
          "finta_prep", "finta_corte", "estocada", "mesura", "resposta", "arrasto", "lagrimas", "poca", "tres",
          "mergulho", "arremesso", "grito", "troca_choro", "troca_furia", "abalo", "morte", "hit",
          "estocada_furia", "arremesso_furia")
DURA = dict(idle_riso=3.0, idle_choro=3.2, idle_furia=1.6, move_riso=1.0, move_choro=1.6, move_furia=.8, intro=4.0,
            duplo=1.8, finta_prep=.8, finta_corte=1.0, estocada=1.6, mesura=1.0, resposta=1.2, arrasto=2.0,
            lagrimas=2.0, poca=2.2, tres=2.4, mergulho=2.4, arremesso=1.5, grito=2.0, troca_choro=3.0,
            troca_furia=3.0, abalo=2.6, morte=4.0, hit=.3, espera=3.0,
            estocada_furia=1.6, arremesso_furia=1.5)
IMPACTOS = dict(duplo=(.75, 1.25), finta_corte=(.25,), estocada=(.85,), resposta=(.4,), arrasto=(.95,),
                lagrimas=(1.0,), poca=(1.1,), tres=(.55, 1.05, 1.65), mergulho=(1.45,), arremesso=(.5,),
                grito=(.95,), troca_choro=(1.6,), troca_furia=(1.6,),
                estocada_furia=(.85,), arremesso_furia=(.5,))
LACOS = CLIPES[:7]
ASSENTO = 8.0  # altura do assento na espera e no começo da intro (0,5 bloco)
SEGURA = ("finta_prep", "mesura", "morte")
# marcha: (curso do pé no apoio em px, fração do ciclo no chão, altura do passo)
PASSADA = dict(move_riso=(19.0, .55, 4.0), move_choro=(13.0, .65, 1.8), move_furia=(21.0, .45, 6.0))


def hx(*h):
    return [hexc(x) for x in h]


# ================================================================ paleta (amostrada do alvo)
VINHO = hx("1c040b", "2c0812", "3e0d1b", "511425", "661c30")
OURO = hx("4a3814", "755b22", "a68638", "d2b35c")
PRETO = hx("070608", "0f0d11", "1a171d", "29252e", "3b3642")
CINTO = hx("3a1a24", "5a2a38", "7a4050")
LAMINA = hx("22232a", "363843", "50535f", "767b89", "a2a8b6")
BRANCO = hx("9c9ca8", "ccccd6", "f4f4f7", "ffffff")
GELO = hx("8494b6", "b8c8e2", "e4eeff", "ffffff")
RUBRO = hx("3d0806", "6e120b", "9c2014", "c4361f", "e25a36")
AGUA = hx("0c1c44", "163474", "2457b4", "4a93ee")
BOCA = hexc("0a0507")
BRILHO_RISO = hx("ffd45a", "fff6c0")
BRILHO_CHORO = hx("2f7dff", "a8e4ff")
BRILHO_FURIA = hx("ff6a10", "ffd250")


def rnd(*k):
    return D.rnd(*k)


# ================================================================ pintores
def chapado(tons, seed=0, base=2):
    """pano/couro: topo claro, lado em sombra, dobras verticais largas; sem ruído."""
    ondas = (0, 0, 0, -1, -1, 0, 0, 1, 1, 0, 0, 0, -1, 0, 1, 0)

    def p(f, u, v, W, H):
        if f == "down":
            return tons[0]
        if f == "up":
            return tons[min(len(tons) - 1, base + 1)]
        t = base + ondas[(u + seed * 5 + FACES.index(f) * 7) % len(ondas)]
        if f in ("east", "west"):
            t -= 1
        if H > 4 and v == 0:
            t += 1
        if H > 6 and v == H - 1:
            t -= 1
        return tons[max(0, min(len(tons) - 1, t))]
    return p


def solido(c):
    return lambda f, u, v, W, H: c


def couro(seed=0):
    """luva preta: quina de luz para a mão não sumir no corpo."""
    def p(f, u, v, W, H):
        if f == "down":
            return PRETO[1]
        if f == "up" or v == 0:
            return PRETO[4]
        if u == 0:
            return PRETO[3]
        return PRETO[2] if f in ("north", "south") else PRETO[1]
    return p


def costelas(f, u, v, W, H):
    if f == "north":
        meio = abs(u - (W - 1) / 2)
        if meio < 1:
            return PRETO[3] if v % 3 else PRETO[2]
        if v % 3 == 1 and meio < W / 2 - 1:
            return PRETO[3]
        return PRETO[0] if v % 3 == 2 else PRETO[1]
    if f in ("east", "west"):
        return PRETO[2] if v % 3 == 1 else PRETO[1]
    return PRETO[2] if f == "up" else PRETO[1]


def cranio(f, u, v, W, H):
    """cabeça sem rosto: frente é o vazio; lados e nuca com a tira de couro da máscara."""
    if f == "north":
        return PRETO[0]
    if f == "down":
        return PRETO[0]
    if f == "up":
        return PRETO[3] if (u in (0, W - 1) or v in (0, H - 1)) else PRETO[2]
    tira = int(H * .42)
    if tira <= v < tira + 2:
        return CINTO[1] if v == tira else CINTO[0]
    if f == "south":
        if abs(u - (W - 1) / 2) < 1.6 and tira - 1 <= v < tira + 3:
            return OURO[1]
        t = 2 if (2 <= u < W - 2 and 2 <= v < H - 4) else 1
        if v == 1 and 3 <= u < W - 3:
            t = 3
        return PRETO[t]
    t = 2 if v < H * .7 else 1
    if v == 0 or (v == 1 and 2 < u < W - 3):
        t = 3
    return PRETO[t]


def ouro(seed=0):
    def p(f, u, v, W, H):
        if f == "down":
            return OURO[0]
        if f == "up" or v == 0:
            return OURO[3]
        if v >= H - 1:
            return OURO[1]
        return OURO[1] if (u + seed) % 4 == 3 else OURO[2]
    return p


def punho(seed=0):
    def p(f, u, v, W, H):
        if f in ("up", "down"):
            return OURO[1] if (u in (0, W - 1) or v in (0, H - 1)) else VINHO[1]
        if v == 0:
            return OURO[3]
        if v == H - 1:
            return OURO[2] if u % 3 else OURO[0]
        return OURO[2] if (u + v + seed) % 4 == 0 else OURO[1]
    return p


def lapela(lado, seed=0):
    """frente do casaco: vinho com o galão dourado em degraus na borda que abre."""
    base = chapado(VINHO, seed, 2)

    def p(f, u, v, W, H):
        if f in ("north", "south"):
            d = u if ((lado > 0) == (f == "south")) else W - 1 - u
            # no lado direito (+X) a borda de dentro fica no u alto da face norte
            desl = (v // 4) % 2
            if d == desl or (d == desl + 1 and v % 4 == 3):
                return OURO[2] if v % 5 else OURO[3]
        if f in ("east", "west") and v % 4 == 0:
            return OURO[1]
        return base(f, u, v, W, H)
    return p


def gola(seed=0):
    base = chapado(VINHO, seed, 2)

    def p(f, u, v, W, H):
        if f == "up":
            return OURO[2]
        if v == 0 or (v == 1 and (u // 2 + seed) % 2):
            return OURO[3] if (u + seed) % 3 else OURO[2]
        if f in ("north", "south") and u == 0 and v % 4 < 3:
            return OURO[1]
        return base(f, u, v, W, H)
    return p


DENTES = (0, 3, 7, 2, 9, 4, 1, 6, 11, 3, 5, 0, 8, 2, 6, 1, 10, 4)


def pano(x0, x1, y0, y1, plano="xy", barra=False, galao=None, seed=0, rasgo=1.0):
    """aba do casaco (placa fina). barra = rasgada; galao = coordenada (x ou z) da borda dourada."""
    largo = x1 - x0

    def p(f, u, v, W, H):
        faces = ("north", "south") if plano == "xy" else ("east", "west")
        if f not in faces:
            if barra or f in ("up", "down"):
                return None
            return VINHO[1]
        # coordenada horizontal no mundo, igual nas duas faces para os recortes baterem
        if plano == "xy":
            h = x1 - (u + .5) / W * largo if f == "north" else x0 + (u + .5) / W * largo
        else:
            h = x1 - (u + .5) / W * largo if f == "east" else x0 + (u + .5) / W * largo
        i = int((h - x0) * 2)
        y = y1 - (v + .5) / H * (y1 - y0)
        if barra:
            corte = y0 + DENTES[(i + seed) % len(DENTES)] * .5 * rasgo
            if y < corte:
                return None
            if y < y0 + 6 * rasgo and rnd(i // 2, int(y * 1.3), seed) > .93:
                return None
        if galao is not None:
            degrau = .5 * ((int(y) // 2) % 2)
            d = abs(h - galao) - degrau
            if -.6 < d < .85 and (not barra or y > y0 + 2.5 + (int(y * 2) % 3)):
                return OURO[2] if int(y * 2) % 6 else OURO[3]
        dobra = (1, 0, -1, 0, 0, 1, 0, -1, -1, 0)[(i // 2 + seed * 3) % 10]
        t = 2 + dobra
        if f == "south" and plano == "xy" and x0 >= -6:
            t = t if t > 0 else 1
        if barra and y < y0 + 8:
            t -= 1
        return VINHO[max(0, min(4, t))]
    return p


def poligono(pts, x, y):
    dentro = False
    for (ax, ay), (bx, by) in zip(pts, pts[1:] + pts[:1]):
        if (ay > y) != (by > y) and x < ax + (y - ay) / (by - ay) * (bx - ax):
            dentro = not dentro
    return dentro


# contorno da asa direita (x, y no repouso): a borda de cima sobe até a ponta, o resto é rasgado
ASA = [(2.0, 28.5), (5.0, 29.0), (9.0, 31.5), (13.0, 34.0), (17.0, 36.5), (21.0, 38.5), (18.2, 34.6), (20.0, 33.0),
       (16.2, 30.0), (18.4, 26.8), (14.6, 26.0), (16.0, 21.0), (12.8, 22.0), (13.4, 17.0), (10.4, 19.0), (10.6, 12.6),
       (8.2, 16.0), (6.8, 10.8), (5.2, 16.0), (3.2, 12.0), (2.0, 17.0)]
ASA2 = [(2.0, 26.0), (8.0, 27.0), (15.0, 24.0), (12.6, 21.0), (14.0, 15.0), (10.8, 16.5), (10.2, 8.5), (7.8, 13.0),
        (6.0, 6.0), (4.6, 12.0), (2.0, 8.0)]


def asa(lado, x0, x1, y0, y1, contorno, escuro=0, seed=0):
    def p(f, u, v, W, H):
        if f not in ("north", "south"):
            return None
        ax = x1 - (u + .5) / W * (x1 - x0) if f == "north" else x0 + (u + .5) / W * (x1 - x0)
        x = ax * lado
        y = y1 - (v + .5) / H * (y1 - y0)
        xx = x + (rnd(int(y * 1.4), seed) - .5) * (1.6 if y < 27 else .3)
        if not poligono(contorno, xx, y):
            return None
        if not escuro and not poligono(contorno, x - .1, y + 1.05) and y > 27 + (x - 5) * .45:
            return OURO[3] if int(x * 2) % 5 == 0 else OURO[2]
        ang = math.atan2(y - 29, x - 1.5)
        gomo = int((ang + 2) * 6.5)
        t = 2 + (1 if gomo % 3 == 0 else -1 if gomo % 3 == 1 else 0) - escuro
        if y < 18:
            t -= 1
        return VINHO[max(0, min(4, t))]
    return p


# ---------------------------------------------------------------- máscaras
# meia máscara (9 colunas, da borda ao meio), espelhada; 3 px por unidade; linha 0 = y 48.4
# 1..4 = tons da louça (escuro -> luz), k = vão preto, E/e = olho aceso, a/A = água, o = brasa
RISO = (
    "233333333", "234444444", "234444444", "233444444", "233444444", "233333443",
    "233222233", "232333323", "233kkkk33", "23kEEEEk3", "2kEEeeEEk", "2kk3333kk",
    "233333333", "234433332", "233333322", "233333322",
    "2k3333333", "2kk333333", "23kk33333", "233kkkkkk", "2333kkkkk", "233333333",
    "223333333", "223333222", "122333333", "112222222")
CHORO = (
    "233333333", "234444444", "234444444", "233444444", "233333422", "233332244",
    "233322333", "232233333", "23223kkk3", "233kkkkkk", "23kEEEeek", "233kaAaak",
    "2333aAa33", "233aAa333", "233aA3332", "233aa3322",
    "233aA3333", "2333a3333", "2333akkkk", "233kkkkkk", "23kkk3333", "23kk33333",
    "22k333333", "223333333", "122233333", "112222222")
FURIA = (
    "233333333", "234433333", "233444433", "23k333443", "23kk33344", "233kkk333",
    "2333kkk33", "23333kkkk", "23kEEkkk3", "23kEEEE33", "233keek33", "233322333",
    "23k333333", "233k33332", "2333k3322", "23333kk2k",
    "23333kkkk", "2333kkkkk", "233kkkkkk", "233kkkkkk", "233kkkkkk", "233kkkkoo",
    "2233kkkoo", "223333kkk", "122333333", "112222222")
# rachaduras da fúria (mapa inteiro 18x26, assimétricas): 'k' fenda, 'o' brasa
RACHA = ((0, 6), (1, 6), (2, 7), (3, 7), (4, 8), (5, 8), (6, 7), (0, 7), (13, 4), (14, 3), (15, 2), (12, 5),
         (16, 13), (15, 14), (15, 15), (14, 16), (14, 17), (2, 14), (1, 15), (1, 16), (14, 1), (13, 0))
BRASA = ((2, 6), (3, 8), (13, 5), (15, 15), (1, 14))


# riso e choro: oval de porcelana. CONTORNO = (linha inicial, linha final, meia largura em px de 9), de cima para baixo;
# a largura máxima pega os olhos e o queixo afina em quatro degraus, sem peça solta.
CONTORNO = ((0, 2, 5), (2, 4, 7), (4, 6, 8), (6, 15, 9), (15, 18, 8), (18, 21, 7), (21, 24, 5), (24, 26, 3))
PORC = hx("e4d8c6", "fbf4e6", "ffffff")  # branco quente: sombra, base, luz
SOBRANCELHA = hexc("4a3a36")


def meia_largura(lin):
    return next(w for a, b, w in CONTORNO if a <= lin < b)


def mapa_oval(qual):
    """26 linhas x 18 colunas (coluna 0 = +X). s/b/l = tons da louça; o resto como nos outros mapas."""
    g = [["b"] * 18 for _ in range(26)]

    def par(ch, lin, *cols):
        for c in cols:
            g[lin][c] = g[lin][17 - c] = ch

    for lin in (1, 2, 3):
        par("l", lin, 6, 7, 8)
    par("l", 2, 4, 5)
    par("l", 3, 5)
    for lin in range(14, 26):  # só a borda de baixo escurece, seguindo o contorno
        par("s", lin, 9 - meia_largura(lin))
    par("s", 25, 6, 7, 8)
    for lin in range(8, 15):  # dorso do nariz claro e sombra de um lado só
        par("l", lin, 8)
        if lin > 8:
            g[lin][10] = "s"
    g[15][9] = g[15][10] = "s"
    if qual == "riso":
        par("B", 5, 3, 4, 5)  # sobrancelha fina em arco
        par("B", 6, 2, 6)
        par("k", 8, 3, 4, 5)  # meia-lua sorrindo: a pálpebra de baixo sobe no meio
        par("k", 9, 2, 6)
        par("E", 9, 3, 4, 5)
        par("k", 10, 1, 4)
        par("E", 10, 2, 3, 5, 6)
        par("k", 11, 2, 6)
        par("l", 12, 2, 3, 4)  # maçã do rosto
        par("l", 13, 2, 3)
        par("s", 14, 2, 3, 4)
        par("k", 16, 2)  # lábio fino fechado, cantos erguidos
        par("k", 17, 3)
        par("k", 18, 4, 5)
        par("k", 19, 6, 7, 8)
        par("s", 20, 6, 7, 8)
        par("l", 23, 7, 8)
    else:
        par("B", 5, 6, 7)  # ponta de dentro mais alta
        par("B", 6, 4, 5)
        par("B", 7, 2, 3)
        # olhos e lágrimas: os mesmos pixels de antes
        for lin, meia in ((9, "kkkkk"), (10, "kEEEee"), (11, "kaAaa"), (12, "aAa"), (13, "aAa"), (14, "aA"), (15, "aa"),
                          (16, "aA"), (17, "a")):
            ini = {9: 3, 10: 2, 11: 3, 12: 4, 13: 3, 14: 3, 15: 3, 16: 3, 17: 4}[lin]
            for i, ch in enumerate(meia[:8 - ini]):
                par(ch, lin, ini + i)
        par("a", 18, 4)
        par("k", 19, 7, 8)  # boca em arco para baixo
        par("k", 20, 5, 6, 7, 8)
        par("k", 21, 4, 5)
        par("k", 22, 3, 4)
        par("k", 23, 3)
        par("s", 22, 7, 8)
    return ["".join(x) for x in g]


def louca(qual):
    mapa, tons, brilho = {"riso": (RISO, BRANCO, BRILHO_RISO), "choro": (CHORO, GELO, BRILHO_CHORO),
                          "furia": (FURIA, RUBRO, BRILHO_FURIA)}[qual]

    oval = mapa_oval(qual) if qual != "furia" else None

    def em(col, lin):
        col, lin = max(0, min(17, col)), max(0, min(25, lin))
        if oval:
            c = oval[lin][col]
            if c in "sbl":
                t = PORC if qual == "riso" else GELO[1:]
                return t["sbl".index(c)]
            if c == "B":
                return SOBRANCELHA if qual == "riso" else hexc("34406a")
        if qual == "furia":
            if (col, lin) in BRASA:
                return (BRILHO_FURIA[0], True)
            if (col, lin) in RACHA:
                return RUBRO[0]
        if not oval:
            c = mapa[lin][col if col < 9 else 17 - col]
        if c == "k":
            return BOCA
        if c == "E":
            return (brilho[1], True)
        if c == "e":
            return (brilho[0], True)
        if c == "a":
            return (AGUA[2], True)
        if c == "A":
            return (AGUA[3], True)
        if c == "o":
            return (BRILHO_FURIA[0 if lin < 22 else 1], True)
        i = int(c) - 1
        return tons[min(len(tons) - 1, i + (1 if qual == "furia" else 0))]
    return em


def name_nariz(x0, x1):
    return x1 - x0 < .8


def mascara(qual, x0, x1, y0, y1, relevo=0):
    """cada caixa da máscara lê o mesmo desenho pela posição no mundo; o relevo só muda a luz."""
    em = louca(qual)
    tons = {"riso": [PORC[0], PORC[0], PORC[1], PORC[2]], "choro": GELO, "furia": RUBRO}[qual]

    def p(f, u, v, W, H):
        lin = int((48.4 - (y1 - (v + .5) / H * (y1 - y0))) * 3)
        if f == "north":
            col = int((3.0 - (x1 - (u + .5) / W * (x1 - x0))) * 3)
            return em(col, lin)
        if f == "south":
            return tons[0]
        if f == "up":
            return tons[-1]
        if f == "down":
            return tons[0]
        if qual != "furia" and name_nariz(x0, x1) and f == "west":
            return tons[0]  # o nariz tem sombra de um lado só
        return tons[2]  # lados no mesmo tom: o relevo não vira contorno de caveira
    return p


def halo(f, u, v, W, H):
    """só a moldura aparece em volta da máscara; dentes irregulares, sem virar quadro liso."""
    if f != "north":
        return None
    # labaredas curtas e desiguais nas bordas, com vãos: cada número é o comprimento em px
    topo = (0, 1, 3, 1, 0, 0, 2, 1, 0, 1, 4, 2, 0, 0, 1, 2, 0, 3, 1, 0, 0)
    lado = (0, 0, 1, 3, 2, 0, 0, 0, 2, 1, 0, 0, 3, 1, 0, 0, 0, 1, 2, 0, 0, 0, 0, 0, 0, 0)
    for dist, comp in ((v, topo[u % len(topo)]), (u, lado[v % len(lado)]), (W - 1 - u, lado[(v + 9) % len(lado)])):
        if comp and 3 - comp <= dist < 3 and v < H - 7:
            return (BRILHO_FURIA[1 if dist == 2 else 0], True)
    return None


# peças do casaco que seguram a silhueta de noite (as da fúria, asa_/cauda_/saiote_, ficam como foram aprovadas)
CASACO_NOITE = ("ombreira_", "gola_", "peito_casaco_", "lapela_", "aba_", "pelerine", "costas")
FRISO = ("gola_", "peito_casaco_", "lapela_", "aba_")
ALFA_FRISO = 229  # entity_emissive_alpha: brilho = 1 - alpha; os olhos saem do brilho.py em 109, isto é 18% deles
VERDE_FRISO = 29  # MER: 18% dos 160 dos olhos


def realca(paint, frente):
    """vinho um degrau mais claro no que olha para cima, na beira de cima e, na frente, na crista das dobras."""
    claro = VINHO + hx("7e2439")

    def p(f, u, v, W, H):
        c = paint(f, u, v, W, H)
        if c in VINHO and f != "down":
            i = VINHO.index(c)
            if f == "up" or v <= 1 or (frente and f == "north" and i >= 3):
                return claro[i + 1]
        return c
    return p


def mascarinha(triste):
    mapa = ("bbbbbb", "bbbbbb", "bkbbkb", "bbbbbb", "bbssbb", "bbbbbb",
            "kbbbbk" if not triste else "bbkkbb", "bkkkkb" if not triste else "bkbbkb", "bbbbbb")

    def p(f, u, v, W, H):
        if f != "north":
            return BRANCO[1] if f in ("up", "east") else BRANCO[0]
        c = mapa[min(8, v * 9 // H)][min(5, u * 6 // W)]
        return {"b": BRANCO[3] if v < H * .6 else BRANCO[2], "k": BOCA, "s": BRANCO[1]}[c]
    return p


def lamina(seed=0, ponta=False):
    def p(f, u, v, W, H):
        if f in ("up", "down"):
            return LAMINA[3]
        if f in ("east", "west"):
            return LAMINA[3] if f == "east" else LAMINA[1]
        d = u if f == "north" else W - 1 - u  # u = 0 no norte é o lado +X (o fio)
        if d == 0:
            return LAMINA[4]
        if d == W - 1:
            return LAMINA[1]
        return LAMINA[3] if d == 1 else LAMINA[2]
    return p


def cabo(f, u, v, W, H):
    if f in ("up", "down"):
        return LAMINA[1]
    return CINTO[2] if (v + u) % 3 == 0 else CINTO[0] if (v - u) % 3 == 0 else CINTO[1]


def manga_molhada(seed=0):
    def p(f, u, v, W, H):
        if f == "up":
            return None
        if f == "down":
            return AGUA[0]
        d = (0, 2, 4, 1, 5, 3, 0, 4)[(u + seed + FACES.index(f) * 3) % 8]
        if v < d:
            return None
        if v >= H - 2:
            return AGUA[2] if v == H - 2 else AGUA[1]
        return AGUA[2] if rnd(u, v // 2, seed) > .8 else AGUA[1] if (u + seed) % 3 else AGUA[0]
    return p


def gota(f, u, v, W, H):
    if f == "up":
        return (AGUA[3], True)
    return (AGUA[3], True) if (v == 0 and u == 0) else AGUA[2]


# ================================================================ modelo
SH, EL, HA = (5.0, 38.0, .3), (6.0, 30.4, 1.1), (6.7, 22.8, .2)
HP, KN, AN = (2.4, 26.0, .2), (2.9, 14.4, -.5), (3.2, 2.6, .2)
MAO = (6.8, 21.2, .1)          # centro da mão (repouso)
LAM_PTS = ((0.0, -2.6), (.1, -6.6), (.55, -10.8), (1.45, -15.0), (2.8, -18.8), (4.8, -22.2))  # a partir da mão
MASC_C = (0.0, 44.0, -2.1)     # centro das máscaras
PAINEIS = (  # nome, plano, x0, x1, z, lado, galão, topo, meio, fim, repouso
    ("fd", "xy", 1.8, 4.9, -2.95, 1, 2.1, 28.6, 17.0, 3.6, (5, -15, 6)),
    ("fe", "xy", -4.9, -1.8, -2.95, -1, -2.1, 28.6, 17.0, 3.6, (5, 15, -6)),
    ("ld", "zy", -2.9, 3.0, 4.8, 1, None, 28.6, 17.0, 4.6, (0, 0, 7)),
    ("le", "zy", -2.9, 3.0, -4.8, -1, None, 28.6, 17.0, 4.6, (0, 0, -7)),
    ("bd", "xy", 0.0, 5.0, 3.0, 1, None, 28.6, 16.0, 2.4, (-10, 14, 2)),
    ("be", "xy", -5.0, 0.0, 3.05, -1, None, 28.6, 16.0, 2.4, (-10, -14, -2)),
)


class Ator(K.Rig):
    def B(self, bone, name, x0, x1, y0, y1, z0, z1, paint, ppu=2, rot=None, pivot=None):
        self.box(bone, name, (x0, y0, z0), (x1, y1, z1), paint, rot, pivot)
        self.cubes[-1]["ppu"] = ppu


def lx(x0, x1, s):
    return (x0, x1) if s > 0 else (-x1, -x0)


def modelo():
    m = Ator(STEM)
    m.bone("root", None, (0, 0, 0))
    m.bone("quadril", "root", (0, 26, 0))
    m.bone("tronco", "quadril", (0, 28.4, .2))
    m.bone("peito", "tronco", (0, 33.0, .2))
    m.bone("pescoco", "peito", (0, 39.2, .4))
    m.bone("cabeca", "pescoco", (0, 40.6, .4))

    # ---------------------------------------------- corpo preto e esguio
    m.B("quadril", "bacia", -3.3, 3.3, 24.8, 28.4, -1.5, 1.7, chapado(PRETO, 1, 2))
    m.B("tronco", "ventre", -2.3, 2.3, 28.0, 33.4, -1.5, 1.4, costelas)
    m.B("peito", "caixa", -3.5, 3.5, 33.0, 39.2, -2.1, 1.7, costelas)
    for i, (y, w) in enumerate(((34.2, 2.7), (35.9, 3.0), (37.6, 2.8))):
        m.B("peito", f"costela_{i}", -w, w, y, y + .7, -2.45, -2.1, solido(PRETO[3]))
    m.B("pescoco", "gogo", -1.2, 1.2, 38.8, 41.4, -.6, 1.6, chapado(PRETO, 2, 2))
    m.B("cabeca", "cranio", -2.8, 2.8, 40.6, 47.8, -1.65, 3.5, cranio)

    # ---------------------------------------------- casaco: parte do tronco (sempre visível)
    for s, n in ((1, "d"), (-1, "e")):
        m.B("tronco", f"aba_frente_{n}", *lx(1.5, 4.2, s), 27.6, 33.4, -2.6, -1.8, lapela(s, 1))
        m.B("tronco", f"aba_lado_{n}", *lx(3.3, 4.4, s), 27.6, 33.4, -1.8, 2.4, chapado(VINHO, 3 + s))
        m.B("peito", f"peito_casaco_{n}", *lx(1.9, 4.3, s), 33.2, 39.4, -2.9, -2.0, lapela(s, 2))
        m.B("peito", f"flanco_{n}", *lx(3.5, 4.5, s), 33.2, 39.2, -2.0, 2.4, chapado(VINHO, 5 + s))
        # pontas da lapela viradas para fora
        m.B("peito", f"lapela_{n}", *lx(2.6, 4.3, s), 37.0, 39.6, -3.35, -2.9, gola(3 + s),
            rot=[0, 0, -18 * s], pivot=[3.0 * s, 39.0, -3.1])
    m.B("tronco", "costas_baixo", -4.0, 4.0, 27.6, 33.4, 1.5, 2.8, chapado(VINHO, 7))
    m.B("peito", "costas", -4.4, 4.4, 33.2, 39.6, 1.6, 3.0, chapado(VINHO, 9))
    m.B("peito", "pelerine", -3.8, 3.8, 35.8, 39.9, 2.9, 3.6, chapado(VINHO, 11, 3))
    for s, n in ((1, "d"), (-1, "e")):
        m.B("peito", f"gola_{n}", *lx(2.7, 4.0, s), 38.8, 42.6, -2.3, 2.6, gola(1 + s),
            rot=[0, 0, -19 * s], pivot=[3.0 * s, 39.0, 0])
        m.B("peito", f"gola_ponta_{n}", *lx(3.1, 3.9, s), 42.4, 43.8, .4, 2.5, gola(6 + s),
            rot=[0, 0, -19 * s], pivot=[3.0 * s, 39.0, 0])
    m.B("peito", "gola_tras", -3.4, 3.4, 39.0, 43.4, 2.5, 3.4, gola(5), rot=[13, 0, 0], pivot=[0, 39.0, 2.9])

    # ---------------------------------------------- cinto e máscaras de reserva (lado esquerdo dele = -X)
    m.B("quadril", "cinto", -4.5, 4.5, 27.0, 28.5, -3.3, 2.9, chapado(CINTO, 1, 1))
    m.B("quadril", "tira", -4.4, .6, 27.3, 28.4, -3.55, -3.3, chapado(CINTO, 2, 1), rot=[0, 0, -14],
        pivot=[-1.9, 27.8, -3.4])
    m.bone("reserva_a", "quadril", (-2.7, 26.6, -3.8))
    m.B("reserva_a", "reserva_a_m", -4.4, -1.4, 23.6, 28.2, -4.9, -4.1, mascarinha(False), ppu=2)
    m.bone("reserva_b", "quadril", (-5.2, 26.8, -3.0))
    m.B("reserva_b", "reserva_b_m", -6.9, -4.5, 24.0, 28.4, -4.4, -3.6, mascarinha(True), ppu=2,
        rot=[0, 38, -8], pivot=[-5.7, 26.2, -4.0])

    # ---------------------------------------------- pernas finas e botas
    for s, side in ((1, "right"), (-1, "left")):
        sh, el, ha, hp, kn, an = ([p[0] * s, p[1], p[2]] for p in (SH, EL, HA, HP, KN, AN))
        n = side[0]
        m.bone(f"{side}Leg", "root", hp, tip=kn)
        m.bone(f"{side}Shin", f"{side}Leg", kn, tip=an)
        m.bone(f"{side}Foot", f"{side}Shin", an)
        m.seg(f"{side}Leg", f"coxa_{n}", hp, kn, 2.7, 2.7, chapado(PRETO, 3 + s, 2), .5)
        m.seg(f"{side}Shin", f"canela_{n}", kn, an, 2.2, 2.2, chapado(PRETO, 5 + s, 2), .4)
        m.B(f"{side}Foot", f"bota_{n}", an[0] - 1.6, an[0] + 1.6, 0.0, 3.6, -1.6, 1.9, couro(1))
        m.B(f"{side}Foot", f"bico_{n}", an[0] - 1.4, an[0] + 1.4, 0.0, 1.8, -4.4, -1.6, couro(2))
        m.limbs[side] = dict(sh=sh, el=el, ha=ha, hp=hp, kn=kn, an=an,
                             pa=K.rest_pole(sh, el, ha), pl=K.rest_pole(hp, kn, an))

        # ------------------------------------------ braços longos
        m.bone(f"{side}Arm", "peito", sh, tip=el)
        m.bone(f"{side}Forearm", f"{side}Arm", el, tip=ha)
        m.bone(f"{side}Hand", f"{side}Forearm", ha)
        m.seg(f"{side}Arm", f"braco_{n}", sh, el, 2.7, 2.8, chapado(VINHO, 2 + s), .5)
        m.B(f"{side}Arm", f"ombreira_{n}", *lx(3.7, 6.3, s), 36.6, 39.7, -1.7, 2.3, chapado(VINHO, 8 + s, 3))
        m.seg(f"{side}Forearm", f"antebraco_{n}", el, ha, 2.4, 2.5, chapado(VINHO, 4 + s), .4)
        m.seg(f"{side}Forearm", f"punho_{n}", [a + (b - a) * .70 for a, b in zip(el, ha)],
              [a + (b - a) * .98 for a, b in zip(el, ha)], 3.6, 3.6, punho(1 + s), .1)

    # ---------------------------------------------- mãos com dedos
    x, y, z = MAO
    m.B("rightHand", "palma_d", x - 1.3, x + 1.3, y - 1.2, y + 1.6, z - 1.2, z + 1.3, couro(3))
    m.B("rightHand", "dedos_d0", x - 1.6, x + 1.0, y - 1.1, y - .2, z - 1.8, z - 1.2, couro(4))
    m.B("rightHand", "dedos_d1", x - 1.6, x + 1.0, y + .1, y + 1.0, z - 1.8, z - 1.2, couro(5))
    m.B("rightHand", "polegar_d", x - 2.0, x - 1.3, y - .4, y + 1.4, z - 1.0, z + .3, couro(6))
    x = -x
    m.B("leftHand", "palma_e", x - 1.25, x + 1.25, y - .9, y + 1.6, z - .8, z + .8, couro(7))
    for i, (dx, ln, ang) in enumerate(((-1.05, 2.0, -18), (-.25, 2.6, -5), (.55, 2.5, 8), (1.2, 2.0, 22))):
        # ângulo positivo abre a ponta para +X (para o meio do corpo, na mão esquerda)
        m.B("leftHand", f"dedo_e{i}", x + dx - .3, x + dx + .3, y - .7 - ln, y - .7, z - .45, z + .45, couro(8 + i),
            rot=[0, 0, ang], pivot=[x + dx, y - .7, z])
    m.B("leftHand", "polegar_e", x + 1.0, x + 1.7, y - 1.3, y + .9, z - .9, z + .1, couro(13),
        rot=[0, 0, 38], pivot=[x + 1.2, y + .6, z - .4])

    # ---------------------------------------------- lâmina fina e curva
    mx, my, mz = MAO
    m.bone("lamina", "rightHand", MAO)
    m.B("lamina", "cabo", mx - .55, mx + .55, my - 2.0, my + 3.0, mz - .55, mz + .55, cabo)
    m.B("lamina", "pomo", mx - .8, mx + .8, my + 3.0, my + 4.0, mz - .8, mz + .8, chapado(LAMINA, 1, 2))
    m.B("lamina", "guarda", mx - 1.9, mx + 1.9, my - 2.9, my - 2.0, mz - .9, mz + .9, chapado(LAMINA, 2, 2))
    larg = (1.7, 1.75, 1.7, 1.45, 1.0)
    for i, (a, b) in enumerate(zip(LAM_PTS, LAM_PTS[1:])):
        cx, cy = mx + (a[0] + b[0]) / 2, my + (a[1] + b[1]) / 2
        ln = math.dist(a, b) + .5
        ang = math.degrees(math.atan2(b[0] - a[0], -(b[1] - a[1])))
        w = larg[i]
        m.B("lamina", f"fio_{i}", cx - w / 2, cx + w / 2, cy - ln / 2, cy + ln / 2, mz - .3 - .002 * i,
            mz + .3 + .002 * i, lamina(i), rot=[0, 0, round(ang, 2)], pivot=[cx, cy, mz])

    # ---------------------------------------------- três máscaras com volume
    for qual in ("riso", "choro", "furia"):
        b = f"mascara_{qual}"
        m.bone(b, "cabeca", MASC_C)

        def cx(nome, x0, x1, y0, y1, z0, z1):
            m.B(b, f"{nome}_{qual}", x0, x1, y0, y1, z0, z1, mascara(qual, x0, x1, y0, y1), ppu=3)
        if qual != "furia":
            for i, (l0, l1, meia) in enumerate(CONTORNO):
                frente = -2.65 if 4 <= l0 < 18 else -2.5
                cx(f"face_{i}", -meia / 3, meia / 3, 48.4 - l1 / 3, 48.4 - l0 / 3, frente, -1.65)
            cx("nariz", -1 / 3, 1 / 3, 48.4 - 15 / 3, 48.4 - 8 / 3, -3.15, -2.65)
        else:
            cx("face", -3.0, 3.0, 42.4, 47.0, -2.65, -1.65)
            cx("testa", -2.4, 2.4, 47.0, 48.4, -2.55, -1.6)
            cx("queixo", -2.4, 2.4, 40.9, 42.4, -2.6, -1.65)
            cx("mento", -1.4, 1.4, 39.8, 40.9, -2.66, -1.8)
            cx("nariz", -.5, .5, 43.0, 45.4, -3.45, -2.65)
            m.B(b, "halo_furia", -3.45, 3.45, 40.3, 48.8, -1.9, -1.7, halo, ppu=3)
            cx("sobr_d", .3, 1.6, 45.7, 46.6, -3.2, -2.65)
            cx("sobr_e", -1.6, -.3, 45.7, 46.6, -3.2, -2.65)
            cx("sobr_fd", 1.6, 2.9, 46.3, 47.2, -3.2, -2.65)
            cx("sobr_fe", -2.9, -1.6, 46.3, 47.2, -3.2, -2.65)
            cx("labio", -1.2, 1.2, 39.8, 40.6, -3.0, -2.6)

    for i, (x0, x1, y0, y1, ang) in enumerate(((-.2, .2, 45.4, 48.2, 24), (.3, 2.6, 44.9, 45.3, 32),
                                               (-2.5, -.3, 43.0, 43.4, 38))):
        b = f"mascara_choro_racha{i}"
        m.bone(b, "mascara_choro", MASC_C)
        m.B(b, f"racha_{i}", x0, x1, y0, y1, -2.45, -2.25, solido(BOCA), ppu=3, rot=[0, 0, ang],
            pivot=[(x0 + x1) / 2, (y0 + y1) / 2, -2.35])

    # ---------------------------------------------- casaco fechado: seis abas em dois gomos
    m.bone("casaco_fechado", "quadril", (0, 28.4, 0))
    for i, (n, plano, a, b, c, s, galao, topo, meio, fim, rep) in enumerate(PAINEIS):
        p1, p2 = f"casaco_fechado_{n}", f"casaco_fechado_{n}2"
        if plano == "xy":
            pv1, pv2 = ((a + b) / 2, topo, c), ((a + b) / 2, meio, c)
        else:
            pv1, pv2 = (c, topo, (a + b) / 2), (c, meio, (a + b) / 2)
        m.bone(p1, "casaco_fechado", pv1, rest=rep)
        m.bone(p2, p1, pv2)
        for bone, y0, y1, barra, q in ((p1, meio - .6, topo, False, 1), (p2, fim, meio, True, 2)):
            esp = .3 - .004 * i - .002 * q
            b0 = b
            b = 6.6 if plano == "zy" and q == 2 else b0  # o lado abre para trás: o perfil não vira tábua
            paint = pano(a, b, y0, y1, plano, barra, galao, i * 7 + q, .45 if plano == "zy" else 1.0)
            if plano == "xy":
                m.B(bone, f"aba_{n}{q}", a, b, y0, y1, c - esp, c + esp, paint, ppu=2)
            else:
                m.B(bone, f"aba_{n}{q}", c - esp, c + esp, y0, y1, a, b, paint, ppu=2)
            b = b0

    # ---------------------------------------------- casaco em asas (fúria)
    m.bone("casaco_asas", "quadril", (0, 28.4, 1.0))
    for s, n in ((1, "d"), (-1, "e")):
        a1, a2 = f"casaco_asas_{n}", f"casaco_asas_{n}2"
        m.bone(a1, "casaco_asas", (2.2 * s, 28.4, 1.6), rest=(0, -20 * s, 0))
        m.bone(a2, a1, (10.0 * s, 28.4, 1.6), rest=(0, -19 * s, 0))
        for bone, x0, x1, q in ((a1, 2.0, 10.4, 1), (a2, 9.8, 21.2, 2)):
            m.B(bone, f"asa_{n}{q}", *lx(x0, x1, s), 10.0, 39.0, 1.5 + .05 * q, 1.95 + .05 * q,
                asa(s, *lx(x0, x1, s), 10.0, 39.0, ASA, 0, 3 + q), ppu=1.5)
        m.B(a1, f"asa_{n}_forro", *lx(2.0, 15.2, s), 5.5, 27.5, 3.1, 3.5, asa(s, *lx(2.0, 15.2, s), 5.5, 27.5, ASA2, 1, 9),
            ppu=1.5)
        # aba da frente curta: a borda dourada que sai da cintura
        t = f"casaco_asas_c{n}"
        m.bone(t, "casaco_asas", (2.8 * s, 28.4, 3.0), rest=(-14, 0, 3 * s))
        m.B(t, f"cauda_{n}", *lx(0.0, 5.4, s), 5.0, 28.4, 3.0, 3.5, pano(*lx(0.0, 5.4, s), 5.0, 28.4, "xy", True,
                                                                        None, 5 + s), ppu=1.5)
        f = f"casaco_asas_f{n}"
        m.bone(f, "casaco_asas", (3.6 * s, 28.4, -2.8), rest=(2, 0, 24 * s))
        m.B(f, f"saiote_{n}", *lx(1.8, 5.4, s), 17.0, 28.6, -3.15, -2.65, pano(*lx(1.8, 5.4, s), 17.0, 28.6, "xy", True,
                                                                               2.0 * s, 9 + s), ppu=2)

    # ---------------------------------------------- água do choro: punhos encharcados e gotas
    for s, side, n in ((1, "right", "d"), (-1, "left", "e")):
        el, ha = m.limbs[side]["el"], m.limbs[side]["ha"]
        b = f"agua_punho_{n}"
        m.bone(b, f"{side}Forearm", el, tip=ha)
        m.seg(b, b, [a + (c - a) * .42 for a, c in zip(el, ha)], [a + (c - a) * 1.03 for a, c in zip(el, ha)],
              3.5, 3.5, manga_molhada(2 + s), .1)
        g = f"agua_{n}"
        m.bone(g, f"{side}Forearm", ha)
        for i, (dx, dy, dz) in enumerate(((1.9, -1.5, -.4), (2.4, -6.0, .6), (.8, -9.5, -1.2), (1.8, -13.4, .2))):
            px, py, pz = ha[0] + s * dx, ha[1] + dy, ha[2] + dz
            m.B(g, f"gota_{n}{i}", px - .45, px + .45, py - .9, py + .5, pz - .45, pz + .45, gota, ppu=2)
    m.bone("agua", "root", MASC_C)
    for i, (dx, dy) in enumerate(((1.9, -6.0), (-1.4, -9.0), (1.1, -13.0))):
        px, py, pz = dx, MASC_C[1] + dy, -3.6
        m.B("agua", f"gota_m{i}", px - .4, px + .4, py - .9, py + .4, pz - .4, pz + .4, gota, ppu=2)
    for c in m.cubes:
        if c["name"].startswith(CASACO_NOITE):
            c["paint"] = realca(c["paint"], c["name"].startswith(("aba_frente_", "aba_fd", "aba_fe", "lapela_")))
    return m


def acende_friso(m):
    """brilho fraco e contínuo do friso dourado: entra no _glow, no _mer e nas texturas embutidas no .bbmodel."""
    rects, _ = D.pack(m)
    pasta = K.HERE / "textures"
    cor, glow, mer = (Image.open(pasta / f"{STEM}{s}.png").convert("RGBA") for s in ("", "_glow", "_mer"))
    for i, c in enumerate(m.cubes):
        if not c["name"].startswith(FRISO):
            continue
        for f in FACES:
            x, y, w, h = rects[(i, f)]
            for v in range(y, y + h):
                for u in range(x, x + w):
                    px = cor.getpixel((u, v))
                    if px[3] and px[:3] in OURO:
                        glow.putpixel((u, v), px[:3] + (ALFA_FRISO,))
                        r, _, b, a = mer.getpixel((u, v))
                        mer.putpixel((u, v), (r, VERDE_FRISO, b, a))
    bb = K.HERE / f"{STEM}.bbmodel"
    doc = json.loads(bb.read_text())
    for k, (img, s) in ((1, (glow, "_glow")), (2, (mer, "_mer"))):
        img.save(pasta / f"{STEM}{s}.png")
        doc["textures"][k]["source"] = D.data_url(img)
    bb.write_text(json.dumps(doc, separators=(",", ":")))


# ================================================================ parâmetros de pose (espaço do personagem)
def n3(v):
    return list(unit(v))


RISO_Q = dict(
    p=[0, 0, 0], rr=[0, 0, 0], h=[.4, -.2, 0], hr=[0, -3, 0], t=[0, 0, 2], c=[0, -3, -1], n=[0, 0, 0], hd=[-2, -5, 7],
    md=[10.6, 24.4, -2.6], pd=[1, -.2, .6], mrd=[0, 0, 0], ld=[.52, -.82, -.25], le=[.85, .5, -.1],
    me=[-13.2, 32.6, -4.5], pe=[-.3, -1, .3], mre=[62, 0, -20],
    fd=[.2, 0, 1.4], fe=[.8, 0, -2.4], fyd=-6.0, fye=10.0, fpd=0.0, fpe=0.0, kd=[.1, 0, -1], ke=[-.1, 0, -1],
    asa=0.0, sobe=0.0, vento=0.0, assento=0.0)

CHORO_Q = dict(
    RISO_Q, h=[0, -5.2, 2.4], hr=[0, 0, 0], t=[-29, 0, 1], c=[-29, 0, 2], n=[6, 0, 0], hd=[39, 4, -11],
    md=[10.6, 15.6, -9.0], pd=[1, .2, .5], ld=[-.76, -.62, -.2], le=[-.62, .78, 0],
    me=[-10.6, 15.4, -9.2], pe=[-1, .2, .5], mre=[6, 0, 8],
    fd=[1.0, 0, -.6], fe=[-.8, 0, 1.4], fyd=-4.0, fye=6.0, kd=[.15, 0, -1], ke=[-.15, 0, -1])

FURIA_Q = dict(
    RISO_Q, h=[0, -3.0, .3], hr=[0, 0, 0], t=[-5, 0, 0], c=[-4, 0, 0], n=[-3, 0, 0], hd=[6, 0, 0],
    md=[12.4, 44.2, -4.0], pd=[.8, -1, .2], ld=[-.9, .43, -.12], le=[.43, .9, 0],
    me=[-12.8, 41.8, -5.0], pe=[-.8, -1, .2], mre=[150, 0, 16],
    fd=[4.6, 0, -.6], fe=[-4.6, 0, -.6], fyd=-16.0, fye=16.0, kd=[.45, 0, -1], ke=[-.45, 0, -1])

# guarda comum aos clipes que servem a qualquer fase
NEUTRO_Q = dict(
    RISO_Q, h=[0, -1.4, .6], hr=[0, 0, 0], t=[-9, 0, 0], c=[-7, 0, 0], n=[0, 0, 0], hd=[10, 0, 0],
    md=[10.4, 24.0, -5.0], ld=[.3, -.85, -.42], le=[.9, .35, -.1], me=[-10.4, 24.4, -5.0], pe=[-1, -.3, .5],
    mre=[10, 0, -6], fd=[2.0, 0, 0], fe=[-2.0, 0, 0], fyd=-8.0, fye=8.0)

BASES = {"riso": RISO_Q, "choro": CHORO_Q, "furia": FURIA_Q}


def tk(base, keys, t):
    """keys: [(t, mudanças sobre a base, easing do trecho que CHEGA nela)]; o pé que muda de lugar sai do chão."""
    base = {**RISO_Q, **base}
    full = [(k[0], {**base, **k[1]}, k[2] if len(k) > 2 else "io") for k in keys]
    if t <= full[0][0]:
        return dict(full[0][1])
    for (t0, a, _), (t1, b, e) in zip(full, full[1:]):
        if t <= t1 + 1e-9:
            x = min(1.0, (t - t0) / (t1 - t0))
            k = K.ease(x, e)
            q = {n: K.mixv(a[n], b[n], k) for n in a}
            for n in ("fd", "fe"):
                if math.dist((a[n][0], a[n][2]), (b[n][0], b[n][2])) > 1.0:
                    alto = 2.4 * min(1.0, math.sin(math.pi * x) * 2.2)
                    q[n] = [q[n][0], q[n][1] + max(0.0, alto), q[n][2]]
            return q
    return dict(full[-1][1])


def q_idle_riso(t):
    k = TAU * t / DURA["idle_riso"]
    s, c = math.sin(k), math.sin(k - .9)
    q = dict(RISO_Q)
    q.update(h=[.4 + .35 * s, -.2 - .25 * (1 - math.cos(k)) / 2, 0], c=[1.2 * c, -3, -1 - s],
             hd=[-2 + 1.5 * c, -5 + 4 * math.sin(k - .5), 7 + 3 * s],
             md=[10.6 + .3 * c, 24.4 + .4 * c, -2.6], me=[-13.2 - .5 * s, 32.6 + .9 * c, -4.5], mre=[62, 0, -20 + 8 * c],
             vento=2 * s)
    return q


def q_idle_choro(t):
    k = TAU * t / DURA["idle_choro"]
    s = math.sin(k)
    solu = max(0.0, math.sin(3 * k)) * max(0.0, math.sin(k))
    q = dict(CHORO_Q)
    def zero(fase):  # seno atrasado que parte de zero
        return math.sin(k + fase) - math.sin(fase)
    q.update(h=[0, -5.2 - .35 * solu, 2.4], c=[-29 - 2.2 * s - 1.5 * solu, 0, 2 + 1.2 * zero(-1)],
             hd=[39 + 2 * zero(-.7) - 3 * solu, 4 + 3 * zero(1), -11 - 2 * s],
             md=[10.6 + .4 * zero(-1.2), 15.6 - .3 * s, -9.0 - .5 * s],
             me=[-10.6 - .4 * zero(-1.5), 15.4 - .3 * s, -9.2 - .6 * zero(-.5)])
    return q


def q_idle_furia(t):
    k = TAU * t / DURA["idle_furia"]
    s = math.sin(k)
    q = dict(FURIA_Q)
    q.update(h=[0, -3.0 - .6 * (1 - math.cos(k)) / 2, .3], c=[-4 + 2.5 * s, 2 * math.sin(k - .5), 0],
             hd=[6 - 2 * s, 3 * math.sin(2 * k), 2 * math.sin(k)],
             md=[12.4 + .5 * s, 44.2 + .9 * math.sin(k - .7), -4.0], me=[-12.8 - .5 * s, 41.8 + 1.1 * math.sin(k - 1.3), -5],
             mre=[150 + 12 * math.sin(2 * k), 0, 16], asa=7 * s, sobe=2.5 * math.sin(k - .8), vento=3 * s)
    return q


def q_move(nome, t):
    u = (t / DURA[nome]) % 1.0
    curso, apoio, alt = PASSADA[nome]
    fase = nome.split("_")[1]
    q = dict(BASES[fase])
    k = TAU * u
    for n, desl in (("d", 0.0), ("e", .5)):
        z, y, pitch = K.gait(u + desl, curso, alt, apoio)
        base = q["f" + n]
        lado = 1 if n == "d" else -1
        x = {"riso": .2, "choro": .6, "furia": 1.6}[fase] * lado
        q["f" + n] = [x, y, z]
        q["fy" + n] = -lado * 5.0
        q["fp" + n] = pitch * (.5 if fase == "choro" else .8)
    b = math.cos(2 * k - TAU * apoio)
    if fase == "riso":
        q.update(h=[.7 * math.sin(k), -2.6 + .8 * b, 0], hr=[0, 6 * math.cos(k), 0], t=[-3, -4 * math.cos(k), 2],
                 c=[-2 + b, -4 * math.cos(k), -1], hd=[0 - b, 5 * math.cos(k), 6 + 2 * math.sin(k)],
                 md=[10.8, 25.0 + .6 * b, -2.6 + 2.0 * math.cos(k)], me=[-13.0, 32.0 + .9 * b, -4.5 - 2.0 * math.cos(k)],
                 vento=-10 + 3 * b)
    elif fase == "choro":
        q.update(h=[1.2 * math.sin(k), -6.2 + .9 * b, 2.4], hr=[0, 4 * math.cos(k), 3 * math.sin(k)],
                 c=[-29 - 2.5 * b, -3 * math.cos(k), 2], t=[-29, 0, 1], hd=[39 + 3 * b, 4, -11 + 4 * math.sin(k)],
                 md=[12.6, 16.2 - .5 * b, -8.6 + 2.0 * math.cos(k)], ld=[-.66, -.6, -.45], me=[-12.6, 16.0 - .5 * b, -8.8 - 2.2 * math.cos(k)],
                 vento=-5 + 2 * b)
    else:
        q.update(h=[.8 * math.sin(k), -5.0 + 1.5 * b, -.6], hr=[0, 8 * math.cos(k), 0], t=[-13, -5 * math.cos(k), 0],
                 c=[-9 - 2 * b, -5 * math.cos(k), 0], hd=[18 + 2 * b, 6 * math.cos(k), 0],
                 md=[12.6, 43.0 + 1.6 * b, -4.0 + 2.4 * math.cos(k)], me=[-13.0, 39.0 + 1.6 * b, -6.0 - 3 * math.cos(k)],
                 asa=10 * math.cos(2 * k), sobe=4 * math.sin(2 * k - 1), vento=-18 + 4 * b)
    return q


def q_move_riso(t):
    return q_move("move_riso", t)


def q_move_choro(t):
    return q_move("move_choro", t)


def q_move_furia(t):
    return q_move("move_furia", t)


# ---------------------------------------------------------------- espera (acao 20) e intro
# sentado na beira do palco: o assento tem o topo em y = ASSENTO; o quadril assenta nele, os pés no chão à frente
SENTA = dict(
    RISO_Q, p=[0, 0, 0], h=[0, ASSENTO + 1.2 - 26.0, 3.6], hr=[0, 0, 0], t=[-17, 0, 1], c=[-22, -3, 0], n=[-6, 0, 0],
    hd=[42, 0, 7], md=[10.4, 16.6, -8.6], pd=[1, .1, .6], ld=[.3, -.69, -.66], le=[.91, 0, .41],
    me=[-6.6, 15.6, -10.4], pe=[-1, -.1, .4], mre=[24, 0, 12], fd=[1.6, 0, -11.6], fe=[-1.0, 0, -13.0], fyd=-12.0,
    fye=9.0, fpd=0.0, fpe=0.0, kd=[.35, .7, -1], ke=[-.35, .7, -1], assento=ASSENTO)


def q_espera(t):
    k = TAU * t / DURA["espera"]
    ar = (1 - math.cos(k)) / 2
    q = dict(SENTA)
    q.update(c=[-22 + 2.4 * ar, -3, 0], t=[-17 + .8 * ar, 0, 1], hd=[42 - 2.2 * ar, 3.0 * math.sin(k), 7 + 6.0 * ar])
    return q
REVERENCIA = dict(
    h=[0, -3.0, 2.6], hr=[0, -6, 0], t=[-22, 0, 0], c=[-24, -4, 0], n=[-4, 0, 0], hd=[24, 6, 9],
    md=[14.5, 24.0, 2.0], pd=[.4, .2, 1], ld=[.7, -.55, .45], le=[.5, .8, 0], me=[-16.0, 30.0, -7.0], pe=[-.3, -.6, 1],
    mre=[55, 0, -40], fd=[1.0, 0, 5.0], fe=[.4, 0, -4.0], fyd=-20.0, fye=8.0, kd=[.3, 0, -1], ke=[0, 0, -1])


def q_intro(t):
    respira = dict(SENTA, c=[-18, -3, 0], hd=[36, 4, -4])
    olha = dict(SENTA, hd=[30, 0, -8], c=[-12, 0, 0], t=[-12, 0, 0], me=[-13.0, 18.4, -8.6])
    impulso = dict(SENTA, h=[0, -14.0, .4], t=[-28, 0, 0], c=[-22, 0, 0], hd=[44, 0, 0], me=[-12.4, 16.4, -11.0],
                   md=[11.2, 17.0, -9.0])
    sobe = dict(NEUTRO_Q, h=[0, -.2, .4], t=[2, 0, 0], c=[4, 0, 0], hd=[0, 0, 4], fd=[1.0, 0, 1.0], fe=[0, 0, -3.0],
                me=[-12.0, 30.0, -6.0], md=[11.0, 25.0, -3.0])
    abre = dict(sobe, me=[-16.5, 40.0, -3.0], pe=[-.2, -1, .2], md=[14.0, 30.0, -2.0], ld=[.75, -.6, -.2], hd=[6, 0, 6])
    return tk(SENTA, [(0, {}), (.55, respira), (1.0, olha), (1.35, impulso, "io"), (1.95, sobe, "out"), (2.35, abre, "io"),
                      (2.85, dict(NEUTRO_Q, **REVERENCIA), "io"),
                      (3.3, dict(NEUTRO_Q, **dict(REVERENCIA, hd=[20, -8, 12], me=[-16.4, 31.0, -6.0]))),
                      (4.0, RISO_Q, "io")], t)


# ---------------------------------------------------------------- riso
# duplo: a lâmina deitada na altura do ombro, apontada toda para a direita dele
DUPLO_ARMA = dict(
    h=[.8, -2.4, .4], hr=[0, -16, 0], t=[-4, -18, 0], c=[-2, -22, 0], hd=[2, 30, 3],
    md=[15.0, 37.0, 1.4], pd=[.2, -1, .6], ld=[1, .06, .05], le=[0, 1, 0], me=[-4.6, 33.5, -12.0], pe=[-1, -.6, 0],
    mre=[78, 0, 0], fd=[2.6, 0, 3.0], fe=[-.6, 0, -5.0], fyd=-24.0, fye=4.0)
CORTE1 = dict(
    h=[-.8, -3.4, -1.4], hr=[0, 14, 0], t=[-9, 16, 0], c=[-8, 20, 0], hd=[9, -24, 2],
    md=[-3.6, 30.0, -13.6], pd=[1, -.8, -.2], ld=[-.86, -.1, -.5], le=[-.5, 0, .86], me=[-14.0, 30.0, 3.0],
    pe=[-.4, -1, .6], mre=[20, 0, -30], fd=[2.0, 0, 3.4], fe=[-.6, 0, -6.4], fyd=-20.0, fye=2.0)


def q_duplo(t):
    meio1 = dict(DUPLO_ARMA, md=[8.6, 34.0, -12.0], pd=[1, -.8, .2], ld=[.3, -.02, -.95], le=[-.95, .2, -.3],
                 hr=[0, -2, 0], t=[-6, 0, 0], c=[-5, 0, 0], me=[-12.0, 33.0, -6.0], hd=[5, 0, 3])
    fim1 = dict(CORTE1, md=[-6.4, 28.0, -10.6], ld=[-.95, -.2, .12], le=[.1, 0, 1], c=[-9, 26, 0], hd=[9, -30, 2])
    arma2 = dict(fim1, md=[-5.4, 26.0, -11.0], ld=[-.9, -.4, .1], c=[-10, 24, 0], pd=[.6, -1, -.4])
    meio2 = dict(meio1, md=[5.4, 33.5, -13.6], ld=[-.1, .2, -.97], le=[.95, .25, -.1], me=[-13.0, 31.0, -2.0])
    corte2 = dict(DUPLO_ARMA, h=[.6, -2.6, -1.0], hr=[0, -12, 0], t=[-6, -14, 0], c=[-4, -16, 0], hd=[6, 20, 2],
                  md=[14.6, 39.0, -7.4], pd=[.4, -1, .4], ld=[.8, .42, -.42], le=[.5, -.2, .86], me=[-13.6, 30.0, 1.0])
    fim2 = dict(corte2, md=[15.0, 41.0, -3.0], ld=[.7, .7, .1], le=[.3, -.3, .9])
    return tk(RISO_Q, [(0, {}), (.2, dict(DUPLO_ARMA, md=[13.6, 34.0, -1.0], ld=[.95, -.25, -.15]), "io"),
                       (.45, DUPLO_ARMA, "out"), (.62, dict(DUPLO_ARMA, c=[-2, -26, 0]), "io"), (.70, meio1, "in"),
                       (.75, CORTE1, "lin"), (.85, fim1, "out"), (1.05, arma2), (1.20, meio2, "in"), (1.25, corte2, "lin"),
                       (1.40, fim2, "out"), (1.8, RISO_Q, "io")], t)


# finta: a lâmina vai a pino, o corpo fica na ponta dos pés
FINTA = dict(
    h=[0, -.4, .2], hr=[0, -6, 0], t=[3, 0, 0], c=[6, -6, -3], hd=[-6, 8, 6],
    md=[7.6, 52.0, -1.0], pd=[1, -.3, .1], ld=[.03, 1, -.06], le=[1, 0, 0], me=[-9.4, 27.0, 5.6], pe=[-1, .2, .5],
    mre=[0, 0, 0], fd=[.2, 0, 2.0], fe=[.6, 0, -3.0])


def q_finta_prep(t):
    sobe = dict(FINTA, md=[14.0, 40.0, -5.0], pd=[1, -.8, .2], ld=[.75, .6, -.25], c=[1, -10, -1], me=[-12.0, 30.0, 2.0])
    return tk(RISO_Q, [(0, {}), (.22, sobe, "in"), (.5, dict(FINTA, md=[7.6, 52.6, -.6], c=[8, -6, -3]), "out"),
                       (.66, FINTA, "io"), (.8, FINTA)], t)


FINTA_BATE = dict(
    h=[0, -4.6, -2.4], hr=[0, 8, 0], t=[-18, 6, 0], c=[-16, 8, 0], hd=[24, -8, 0],
    md=[3.2, 27.0, -15.6], pd=[1, -.2, .2], ld=[-.16, -.46, -.88], le=[0, -.88, .46], me=[-15.0, 27.0, 4.0],
    pe=[-.3, -.4, 1], mre=[30, 0, -20], fd=[1.6, 0, 4.6], fe=[-.2, 0, -7.0], fyd=-18.0, fye=4.0)


def q_finta_corte(t):
    meio = dict(FINTA_BATE, h=[0, -2.0, -1.2], t=[-4, 2, 0], c=[-2, 2, 0], md=[5.4, 45.0, -12.0], ld=[0, .35, -.94],
                le=[0, -.94, -.35], hd=[8, 0, 0], me=[-13.0, 30.0, 4.0])
    baixo = dict(FINTA_BATE, md=[3.4, 22.4, -14.4], ld=[-.3, -.75, -.6], h=[0, -5.0, -2.4], c=[-19, 10, 0])
    return tk(FINTA, [(0, {}), (.1, dict(FINTA, md=[8.0, 52.8, .4], c=[9, -8, -3]), "out"), (.2, meio, "in"),
                      (.25, FINTA_BATE, "lin"), (.34, baixo, "out"), (.55, baixo), (1.0, RISO_Q, "io")], t)


# estocada: agacha de lado, punho recolhido no quadril, o outro braço esticado na horizontal
ESTOQUE_ARMA = dict(
    p=[0, 0, 2.0], h=[1.4, -7.6, 1.0], hr=[0, -30, 0], t=[-6, -14, 0], c=[-6, -18, -4], hd=[8, 50, 6],
    md=[12.6, 27.0, 5.0], pd=[.8, -.2, 1], ld=[.12, .05, -1], le=[1, 0, .12], me=[-19.0, 36.0, -1.0], pe=[-.1, -1, .3],
    mre=[0, 0, -84], fd=[5.6, 0, 6.0], fe=[-4.4, 0, -6.0], fyd=-52.0, fye=2.0, kd=[.8, 0, -1], ke=[-.4, 0, -1],
    asa=-6.0)
ESTOQUE = dict(
    p=[0, 0, -7.0], h=[-.6, -8.4, -2.0], hr=[0, 22, 0], t=[-16, 10, 0], c=[-14, 14, 0], hd=[24, -38, 0],
    md=[3.4, 29.4, -18.6], pd=[1, -.8, 0], ld=[-.05, .04, -1], le=[1, 0, -.05], me=[-13.0, 26.0, 11.0], pe=[-.2, -.4, 1],
    mre=[0, 0, -50], fd=[1.4, 0, 9.0], fe=[-.4, 0, -10.0], fyd=-34.0, fye=0.0, kd=[.3, 0, -1], ke=[-.1, 0, -1],
    asa=10.0, vento=-26.0)


def q_estocada(t, fase="riso"):
    base = BASES[fase]
    enrola = dict(ESTOQUE_ARMA, md=[13.0, 27.0, 5.8], c=[-6, -23, -4], p=[0, 0, 2.6])
    estica = dict(ESTOQUE, md=[3.0, 29.4, -19.0], p=[0, 0, -8.0])
    solto = dict(base)
    return tk(base, [(0, {}), (.34, ESTOQUE_ARMA, "io"), (.68, enrola, "io"), (.85, ESTOQUE, "in"), (.95, estica, "out"),
                     (1.12, estica), (1.6, solto, "io")], t)


MESURA = dict(
    h=[0, -8.0, 4.4], hr=[0, -4, 0], t=[-36, 0, 0], c=[-34, -6, 0], n=[-6, 0, 0], hd=[46, 10, 10],
    md=[14.6, 27.0, -3.0], pd=[.4, .4, 1], ld=[.82, -.57, .06], le=[.57, .82, 0], me=[-17.6, 29.0, -7.0], pe=[-.2, -.3, 1],
    mre=[50, 0, -60], fd=[2.6, 0, 7.0], fe=[.2, 0, -5.0], fyd=-30.0, fye=8.0, kd=[.45, 0, -1], ke=[0, 0, -1])


def q_mesura(t):
    abre = dict(MESURA, h=[0, -.6, 1.0], t=[2, 0, 0], c=[3, -4, 0], n=[0, 0, 0], hd=[0, 8, 10], me=[-17.0, 41.0, -3.0],
                md=[15.0, 34.0, -2.0], ld=[.85, -.45, -.25], pe=[-.2, -1, .2], fd=[1.0, 0, 3.0], fe=[.4, 0, -3.0])
    return tk(RISO_Q, [(0, {}), (.36, abre, "io"), (.82, dict(MESURA, c=[-37, -6, 0]), "io"), (1.0, MESURA, "out")], t)


RESP_ARMA = dict(
    h=[0, -4.6, 0], t=[-8, 0, 0], c=[-8, 24, 0], hd=[10, -20, 0], md=[-7.6, 27.0, -9.6], pd=[.8, -1, -.4],
    ld=[-.9, -.3, .3], le=[.3, 0, .95], me=[-12.0, 27.0, 7.0], pe=[-.5, -.6, 1], fd=[3.0, 0, 1.0], fe=[-3.0, 0, -1.0],
    kd=[.5, 0, -1], ke=[-.5, 0, -1])
RESP_CORTA = dict(
    RESP_ARMA, h=[0, -4.0, 0], t=[-10, 0, 0], c=[-10, -14, 0], hd=[12, 8, 0], md=[14.8, 32.6, -7.0], pd=[.2, -1, .6],
    ld=[.9, -.04, -.44], le=[-.44, 0, -.9], me=[-15.0, 34.0, 2.0], pe=[-.2, -1, .4], mre=[30, 0, -40], vento=-12.0,
    asa=12.0)


def q_resposta(t):
    enche = dict(RESP_ARMA, md=[-8.2, 28.0, -9.0], c=[-10, 30, 0], h=[0, -5.6, 0])
    q = tk(RISO_Q, [(0, {}), (.16, RESP_ARMA, "out"), (.26, enche), (.4, RESP_CORTA, "in"),
                    (.7, dict(RESP_CORTA, md=[14.0, 30.0, -3.0], ld=[.95, -.2, .2], le=[.2, 0, -1])),
                    (1.2, RISO_Q, "io")], t)
    # o giro inteiro: meia volta até o impacto, o resto depois; sai pelo lado da lâmina
    giro = [(0, 0), (.15, 24), (.4, -300), (.55, -348), (.7, -360), (1.2, -360)]
    for (t0, a), (t1, b) in zip(giro, giro[1:]):
        if t0 - 1e-9 <= t <= t1 + 1e-9:
            q["rr"] = [0, a + (b - a) * (t - t0) / (t1 - t0), 0]
    return q


# ---------------------------------------------------------------- choro
# arrasto: tudo para um lado só, rente ao chão
ARRASTO_ARMA = dict(
    h=[2.6, -8.6, .6], hr=[0, -18, 0], t=[-18, -12, -10], c=[-12, -16, -10], hd=[20, 26, -4],
    md=[17.6, 18.4, 2.0], pd=[.1, .3, 1], ld=[.95, -.3, .1], le=[.3, .95, 0], me=[-3.0, 17.6, -14.2], pe=[-1, .3, 0],
    fd=[6.6, 0, 2.0], fe=[-3.0, 0, -3.0], fyd=-30.0, fye=10.0, kd=[.8, 0, -1], ke=[-.5, 0, -1])
ARRASTO_BATE = dict(
    h=[0, -10.0, -2.0], hr=[0, 4, 0], t=[-26, 4, 0], c=[-20, 6, 0], hd=[36, -6, 0],
    md=[3.0, 15.0, -17.0], pd=[1, .1, .1], ld=[-.34, -.36, -.87], le=[-.92, .1, .34], me=[-15.0, 20.0, -2.0],
    pe=[-.5, .2, 1], fd=[3.6, 0, 3.0], fe=[-3.6, 0, -6.0], fyd=-12.0, fye=6.0, kd=[.5, 0, -1], ke=[-.4, 0, -1])


def q_arrasto(t):
    carrega = dict(ARRASTO_ARMA, md=[18.0, 17.4, 3.4], c=[-13, -22, -11], h=[3.0, -9.2, .8])
    meio = dict(ARRASTO_BATE, md=[13.6, 15.6, -13.0], ld=[.66, -.3, -.69], le=[-.72, .1, -.69], h=[1.6, -10.0, -1.4],
                hr=[0, -8, 0], c=[-18, -8, -5], me=[-9.0, 19.0, -10.0], hd=[30, 8, 0])
    segue = dict(ARRASTO_BATE, md=[-9.6, 22.0, -15.6], pd=[.6, -.2, -.8], ld=[-.96, -.24, -.1], le=[-.1, .1, 1],
                 hr=[0, 18, 0], c=[-20, 24, 2], hd=[34, -26, 0], me=[-16.0, 22.0, 6.0])
    return tk(CHORO_Q, [(0, {}), (.24, dict(CHORO_Q, me=[-11.0, 19.0, -13.4])), (.36, dict(ARRASTO_ARMA, me=[-6.0, 18.4, -15.2])), (.45, ARRASTO_ARMA, "io"), (.72, carrega), (.84, meio, "in"), (.95, ARRASTO_BATE, "lin"),
                        (1.1, segue, "out"), (1.45, segue),
                        (1.74, dict(CHORO_Q, md=[7.6, 27.0, -18.0], ld=[-.5, -.6, -.62], le=[-.7, .72, 0])), (2.0, CHORO_Q, "io")], t)


# lágrimas: os dois braços erguidos em V, rosto para o alto
LAGR_ALTO = dict(
    h=[0, -.8, .4], t=[3, 0, 0], c=[7, 0, 0], n=[0, 0, 0], hd=[14, 0, -5],
    md=[12.6, 50.4, -3.0], pd=[1, -.4, .1], ld=[.95, -.3, -.1], le=[.3, .95, 0], me=[-12.6, 50.4, -3.0], pe=[-1, -.4, .1],
    mre=[180, 0, 14], fd=[1.4, 0, -.6], fe=[-1.4, 0, .6], asa=0.0)


def q_lagrimas(t):
    junta = dict(CHORO_Q, c=[-30, 0, 0], hd=[20, 0, -6], md=[9.4, 24.0, -13.4], me=[-9.4, 24.0, -13.4],
                 h=[0, -6.0, 1.6], ld=[.2, -.8, -.55], pe=[-1, -.3, .3], pd=[1, -.3, .3])
    abre = dict(LAGR_ALTO, md=[16.0, 36.0, -5.0], me=[-16.0, 36.0, -5.0], hd=[8, 0, -5], c=[-6, 0, 0], h=[0, -2.6, .6],
                ld=[.9, -.4, -.2])
    cai = dict(CHORO_Q, h=[0, -7.0, 1.0], t=[-20, 0, 0], c=[-26, 0, 0], hd=[14, 0, -8], md=[13.0, 20.0, -9.0],
               me=[-13.0, 20.0, -9.0], ld=[.7, -.65, -.3], le=[.65, .75, 0], mre=[20, 0, 20])
    q = tk(CHORO_Q, [(0, {}), (.26, junta, "io"), (.5, abre, "io"), (.72, LAGR_ALTO, "out"),
                     (.86, dict(LAGR_ALTO, md=[12.0, 51.4, -2.6], me=[-12.0, 51.4, -2.6], c=[10, 0, 0])),
                     (1.0, cai, "in"), (1.35, cai), (2.0, CHORO_Q, "io")], t)
    if .7 < t < .92:
        q["hd"] = [q["hd"][0], q["hd"][1] + 4 * math.sin(t * 60), q["hd"][2]]
    return q


# poça: braços abertos em cruz, depois as duas mangas no chão
POCA_ARMA = dict(
    h=[0, -1.6, .2], t=[-2, 0, 0], c=[-2, 0, 0], n=[0, 0, 0], hd=[2, 0, -3],
    md=[20.0, 37.6, -1.0], pd=[0, -1, .5], ld=[.55, -.83, 0], le=[.83, .55, 0], me=[-20.0, 37.6, -1.0], pe=[0, -1, .5],
    mre=[0, 0, -10], fd=[4.0, 0, 0], fe=[-4.0, 0, 0], fyd=-18.0, fye=18.0, kd=[.6, 0, -1], ke=[-.6, 0, -1])
POCA_BATE = dict(
    h=[0, -13.5, 1.0], t=[-28, 0, 0], c=[-26, 0, 0], n=[-4, 0, 0], hd=[46, 0, 0],
    md=[12.4, 6.0, -13.6], pd=[1, .3, .3], ld=[.86, -.12, -.5], le=[.5, .2, .86], me=[-12.4, 4.4, -14.0], pe=[-1, .3, .3],
    mre=[50, 0, 0], fd=[5.0, 0, 2.0], fe=[-5.0, 0, 2.0], fyd=-22.0, fye=22.0, kd=[.8, 0, -1], ke=[-.8, 0, -1])


def q_poca(t):
    sai = dict(POCA_ARMA, md=[14.0, 26.0, -8.0], me=[-14.0, 26.0, -8.0], c=[-20, 0, 0], h=[0, -4.0, 1.0], hd=[18, 0, -6],
               pd=[1, -.4, .3], pe=[-1, -.4, .3], ld=[.5, -.85, -.1])
    topo = dict(POCA_ARMA, md=[19.4, 41.0, -1.4], me=[-19.4, 41.0, -1.4], c=[3, 0, 0], h=[0, -.8, .2])
    meio = dict(POCA_BATE, md=[14.0, 28.0, -13.0], me=[-14.0, 28.0, -13.0], h=[0, -6.0, .6], c=[-16, 0, 0], t=[-14, 0, 0],
                ld=[.9, -.3, -.3], hd=[24, 0, 0])
    q = tk(CHORO_Q, [(0, {}), (.3, sai, "io"), (.66, POCA_ARMA, "out"), (.9, topo, "io"), (1.0, meio, "in"),
                     (1.1, POCA_BATE, "lin"), (1.55, dict(POCA_BATE, h=[0, -13.0, 1.0])), (1.85, dict(CHORO_Q, me=[-13.6, 17.0, -11.0])),
                     (2.2, CHORO_Q, "io")], t)
    return q


# ---------------------------------------------------------------- fúria
# tres: a lâmina aponta para o alto e para a direita dele, a outra mão baixa e aberta
TRES_ARMA = dict(
    h=[2.0, -4.6, 1.0], hr=[0, -12, 0], t=[-2, -8, -8], c=[0, -12, -10], hd=[8, 18, 6],
    md=[15.6, 45.0, 1.0], pd=[.4, -1, .3], ld=[.64, .76, .05], le=[.76, -.64, 0], me=[-15.6, 24.0, -7.0], pe=[-.6, .2, 1],
    mre=[20, 0, -30], fd=[6.0, 0, 1.6], fe=[-4.6, 0, -3.0], asa=-4.0, sobe=-4.0)


def q_tres(t):
    c1 = dict(h=[-1.0, -6.6, -2.4], hr=[0, 10, 0], t=[-14, 8, 4], c=[-14, 14, 6], hd=[22, -14, -2],
              md=[-4.8, 23.6, -13.4], pd=[1, -.4, -.3], ld=[-.76, -.5, -.42], le=[-.5, .86, -.1], me=[-16.0, 30.0, 4.0],
              pe=[-.3, -1, .5], mre=[20, 0, -20], fd=[5.0, 0, 3.0], fe=[-4.4, 0, -6.0], asa=10.0, sobe=6.0, vento=-10.0)
    m1 = dict(c1, md=[7.0, 36.0, -14.0], ld=[.05, .2, -.98], le=[-.95, -.3, 0], c=[-9, -2, -2], h=[.6, -5.6, -1.4],
              hr=[0, -2, 0], me=[-16.0, 27.0, -5.0])
    a2 = dict(c1, md=[-6.4, 22.0, -11.0], ld=[-.9, -.4, .1], c=[-14, 22, 6], h=[-1.2, -7.4, -2.2])
    m2 = dict(c1, md=[5.0, 33.0, -15.0], ld=[0, .25, -.97], le=[.95, .25, 0], c=[-10, 0, 0], h=[.2, -6.0, -3.0])
    c2 = dict(c1, h=[1.4, -4.4, -3.6], hr=[0, -10, 0], t=[-6, -10, -2], c=[-4, -16, -4], hd=[8, 18, 2],
              md=[14.4, 43.0, -8.0], pd=[.4, -1, .4], ld=[.7, .62, -.36], le=[.3, .2, .93], me=[-14.0, 24.0, 0.0],
              fd=[5.0, 0, -3.0], fe=[-4.4, 0, -5.0])
    alto = dict(h=[0, -1.6, .6], hr=[0, 0, 0], t=[4, 0, 0], c=[8, -4, 0], hd=[-2, 2, 0], md=[5.0, 53.4, -.6],
                pd=[1, -.4, .2], ld=[-.08, .72, .69], le=[1, 0, 0], me=[-6.6, 50.0, -3.6], pe=[-1, -.5, .1],
                mre=[150, 0, -10], fd=[4.4, 0, -4.0], fe=[-4.4, 0, -2.0], asa=18.0, sobe=10.0)
    m3 = dict(alto, md=[3.4, 46.0, -12.4], ld=[0, .4, -.92], le=[1, 0, 0], c=[-4, 0, 0], h=[0, -4.0, -2.6],
              me=[-12.0, 40.0, -8.0])
    c3 = dict(h=[0, -9.4, -4.6], hr=[0, 0, 0], t=[-24, 0, 0], c=[-20, 2, 0], hd=[34, 0, 0], md=[2.6, 17.6, -16.0],
              pd=[1, 0, .2], ld=[-.1, -.62, -.78], le=[1, 0, 0], me=[-17.0, 29.0, -3.0], pe=[-.6, -.2, 1],
              mre=[30, 0, -30], fd=[5.4, 0, 2.0], fe=[-4.4, 0, -8.0], asa=-16.0, sobe=14.0, vento=-18.0)
    return tk(FURIA_Q, [(0, {}), (.3, TRES_ARMA, "io"), (.42, dict(TRES_ARMA, c=[1, -15, -11])), (.5, m1, "in"),
                        (.55, c1, "lin"), (.72, a2, "out"), (.9, dict(a2, c=[-14, 26, 7])), (1.0, m2, "in"),
                        (1.05, c2, "lin"), (1.2, dict(c2, md=[14.6, 45.0, -4.0], ld=[.6, .8, 0]), "out"),
                        (1.44, alto, "io"), (1.56, dict(alto, c=[11, -4, 0])), (1.61, m3, "in"), (1.65, c3, "lin"),
                        (1.95, c3), (2.14, dict(FURIA_Q, md=[14.0, 30.0, -12.0], me=[-18.0, 33.0, -9.0])),
                        (2.4, FURIA_Q, "io")], t)


def q_mergulho(t):
    coca = dict(h=[0, -11.6, 1.6], t=[-20, 0, 0], c=[-18, 0, 0], hd=[36, 0, 0], md=[16.0, 15.0, -9.0], pd=[1, .4, .3],
                ld=[.9, -.1, -.42], le=[0, 1, 0], me=[-16.0, 16.0, -9.0], pe=[-1, .4, .3], mre=[0, 0, 0], fd=[6.6, 0, 0],
                fe=[-6.6, 0, 0], fyd=-24.0, fye=24.0, kd=[.8, 0, -1], ke=[-.8, 0, -1], asa=-6.0, sobe=-26.0)
    salta = dict(p=[0, 14.0, -2.0], h=[0, -.4, 0], t=[0, 0, 0], c=[4, 0, 0], hd=[6, 0, 0], md=[15.6, 46.0, -2.0],
                 pd=[.4, -1, .2], ld=[.5, .86, 0], le=[.86, -.5, 0], me=[-15.6, 46.0, -2.0], pe=[-.4, -1, .2],
                 mre=[150, 0, 16], fd=[3.0, 8.0, 3.0], fe=[-3.0, 5.0, 5.0], fpd=-30.0, fpe=-40.0, kd=[.4, 0, -1],
                 ke=[-.4, 0, -1], asa=16.0, sobe=14.0)
    topo = dict(salta, p=[0, 22.0, -5.0], c=[8, 0, 0], md=[6.0, 52.0, -1.0], ld=[-.1, .3, .95], le=[1, 0, 0],
                me=[-14.0, 46.0, -4.0], fd=[3.0, 10.0, -2.0], fe=[-3.0, 8.0, 3.0], sobe=20.0, asa=8.0)
    desce = dict(topo, p=[0, 12.0, -8.0], md=[4.4, 40.0, -13.0], ld=[0, -.5, -.87], c=[-14, 0, 0], hd=[24, 0, 0],
                 sobe=30.0, asa=-6.0, fd=[4.0, 6.0, -3.0], fe=[-4.0, 4.0, 1.0])
    bate = dict(p=[0, 0, -9.0], h=[0, -12.6, -.6], t=[-24, 0, 0], c=[-20, 0, 0], hd=[38, 0, 0], md=[3.0, 14.8, -17.4],
                pd=[1, .1, .3], ld=[-.05, -.86, -.5], le=[1, 0, 0], me=[-14.0, 14.0, -5.0], pe=[-.8, .2, .8],
                mre=[0, 0, -30], fd=[6.0, 0, -2.0], fe=[-6.0, 0, 4.0], fpd=0.0, fpe=0.0, fyd=-20.0, fye=20.0,
                kd=[.8, 0, -1], ke=[-.8, 0, -1], asa=12.0, sobe=8.0)
    return tk(FURIA_Q, [(0, {}), (.42, coca, "io"), (.62, dict(coca, h=[0, -12.4, 1.8], sobe=-28.0)), (.8, salta, "out"),
                        (1.1, topo, "out"), (1.3, desce, "in"), (1.45, bate, "in"), (1.85, dict(bate, h=[0, -12.0, -.6])),
                        (2.4, FURIA_Q, "io")], t)


GRITO_ARMA = dict(
    p=[0, 0, 0], h=[0, -1.2, -1.6], t=[8, 0, 0], c=[13, 0, 0], n=[4, 0, 0], hd=[8, 0, 0],
    md=[17.6, 24.6, -3.0], pd=[.6, .2, 1], ld=[.72, -.66, -.2], le=[.66, .72, 0], me=[-17.6, 24.6, -3.0], pe=[-.6, .2, 1],
    mre=[0, 0, -40], fd=[5.0, 0, -1.0], fe=[-5.0, 0, -1.0], asa=8.0, sobe=-14.0)
GRITO = dict(
    h=[0, -5.6, -1.6], t=[-14, 0, 0], c=[-10, 0, 0], n=[-14, 0, 0], hd=[34, 0, 0],
    md=[18.0, 30.0, -1.0], pd=[.6, -.2, 1], ld=[.86, -.45, .2], le=[.45, .9, 0], me=[-18.0, 30.0, -1.0], pe=[-.6, -.2, 1],
    mre=[30, 0, -46], fd=[5.6, 0, 3.0], fe=[-5.0, 0, -6.0], asa=16.0, sobe=18.0, vento=-14.0)


def q_grito(t):
    q = tk(FURIA_Q, [(0, {}), (.45, GRITO_ARMA, "io"), (.74, dict(GRITO_ARMA, c=[16, 0, 0]), "io"), (.95, GRITO, "in"),
                     (1.45, dict(GRITO, h=[0, -5.2, -1.6])), (2.0, FURIA_Q, "io")], t)
    if .95 <= t <= 1.45:
        q["hd"] = [q["hd"][0] + 1.5 * math.sin(t * 70), 3 * math.sin(t * 47), 0]
    return q


# ---------------------------------------------------------------- arremesso (choro e fúria)
def q_arremesso(t, fase="choro"):
    base = BASES[fase]
    saca = dict(base, h=[0, -4.0, .6], t=[-12, 14, 0], c=[-12, 16, 0], hd=[14, -12, 0], me=[-5.0, 26.0, -10.6],
                pe=[-1, .1, -.2], mre=[20, 0, 0], md=[14.0, 26.0, 1.0], pd=[.6, .1, 1], ld=[.6, -.75, .28], le=[.75, .6, 0],
                fd=[3.0, 0, -4.0], fe=[-3.0, 0, 3.0])
    arma = dict(saca, h=[-1.4, -3.0, 1.0], t=[2, 20, 6], c=[4, 24, 8], hd=[0, -30, -6], me=[-16.4, 45.0, 3.0],
                pe=[-.5, -1, 0], mre=[160, 0, 0], md=[14.6, 25.0, -5.0], ld=[.7, -.68, -.2], fd=[3.6, 0, -5.0],
                fe=[-3.6, 0, 4.0], asa=-4.0)
    solta = dict(saca, h=[1.0, -5.0, -3.0], t=[-10, -12, -2], c=[-10, -18, -2], hd=[16, 22, 0], me=[-4.4, 37.0, -17.0],
                 pe=[-1, -.5, .1], mre=[88, 0, 0], md=[15.0, 28.0, 6.0], ld=[.7, -.5, .5], le=[.5, .85, 0],
                 fd=[3.0, 0, 5.0], fe=[-2.0, 0, -7.0], asa=8.0, vento=-8.0)
    cai = dict(solta, me=[1.0, 29.0, -17.0], mre=[30, 0, 20], c=[-18, -26, -2])
    entra = [(.07, dict(base, me=[-11.0, 19.0, -12.0]), "io")] if fase == "choro" else []
    return tk(base, [(0, {}), *entra, (.16, saca, "io"), (.36, arma, "out"), (.42, dict(arma, c=[5, 28, 9])), (.5, solta, "in"),
                     (.64, cai, "out"), (.9, cai), (1.22, dict(base, me=[-9.0, 27.0, -17.0], pe=[-1, -.2, .1])), (1.5, base, "io")], t)


def abre_asas(q, t, dura):
    """a mão da lâmina recua por onde a asa está: a asa recolhe para trás e baixa durante o golpe."""
    k = min(1.0, 2.2 * math.sin(math.pi * min(1.0, t / dura)))
    q.update(asa=q["asa"] * (1 - k) + 34.0 * k, sobe=q["sobe"] * (1 - k) - 20.0 * k)
    return q


def q_estocada_furia(t):
    return abre_asas(q_estocada(t, "furia"), t, DURA["estocada_furia"])


def q_arremesso_furia(t):
    return abre_asas(q_arremesso(t, "furia"), t, DURA["arremesso_furia"])


# ---------------------------------------------------------------- trocas, abalo, morte, hit
def q_troca_choro(t):
    leva = dict(RISO_Q, hd=[-6, 0, 0], c=[-4, 0, 0], me=[-7.6, 37.4, -9.0], pe=[-1, -.8, 0], mre=[150, 0, -20],
                md=[11.0, 25.0, -3.0])
    tira = dict(leva, me=[-14.4, 36.0, -9.0], hd=[14, 16, 8], c=[-6, -8, 0])
    olha = dict(tira, me=[-15.4, 30.0, -8.0], hd=[20, 26, 6], mre=[110, 0, -20], c=[-10, -8, 0], h=[0, -2.0, .8])
    pega = dict(olha, me=[-9.6, 28.0, -12.0], hd=[2, 0, -4], mre=[120, 0, 0], c=[-14, 0, 0], t=[-8, 0, 0])
    poe = dict(CHORO_Q, h=[0, -2.0, .8], t=[-10, 0, 0], c=[-10, 0, 0], hd=[12, 0, -5], me=[-7.4, 37.0, -10.4],
               pe=[-1, -.8, 0], mre=[150, 0, -20])
    q = tk(RISO_Q, [(0, {}), (.55, leva, "io"), (.72, leva), (1.0, tira, "out"), (1.18, olha), (1.34, pega, "io"),
                    (1.6, poe, "io"), (1.9, dict(poe, hd=[20, 0, -9], c=[-16, 0, 0], h=[0, -3.0, 1.2])), (2.5, dict(CHORO_Q, me=[-12.6, 22.0, -10.0])), (3.0, CHORO_Q, "io")], t)
    q["_troca"] = "choro"
    return q


def q_troca_furia(t):
    agarra = dict(CHORO_Q, h=[0, -6.0, 1.6], c=[-30, 0, 0], hd=[14, 0, -4], md=[13.4, 22.0, -9.0], me=[-13.4, 22.0, -9.0],
                  mre=[40, 0, -20], pd=[1, .3, .4], pe=[-1, .3, .4], ld=[.3, -.85, -.42], le=[.9, .35, -.1])
    fecha = dict(agarra, h=[0, -9.0, 1.6], c=[-36, 0, 0], t=[-26, 0, 0], hd=[20, 0, 0], md=[10.0, 17.0, -13.0],
                 me=[-10.0, 17.0, -13.0])
    estoura = dict(FURIA_Q, h=[0, -1.4, -.4], t=[6, 0, 0], c=[11, 0, 0], hd=[-6, 0, 0], md=[18.6, 40.0, 0.0],
                   me=[-18.6, 40.0, 0.0], pd=[.2, -1, .3], pe=[-.2, -1, .3], ld=[.8, .55, -.22], le=[.55, -.8, 0],
                   mre=[0, 0, -30], asa=20.0, sobe=16.0)
    q = tk(CHORO_Q, [(0, {}), (.6, agarra, "io"), (1.45, fecha, "io"), (1.6, estoura, "in"), (2.2, estoura),
                     (3.0, FURIA_Q, "io")], t)
    if .25 < t < 1.55:
        j = min(1.0, (t - .25) / 1.0)
        q["hd"] = [q["hd"][0], q["hd"][1] + 9 * j * math.sin(t * 44), q["hd"][2] + 5 * j * math.sin(t * 37)]
        q["p"] = [.35 * j * math.sin(t * 52), 0, 0]
    q["_troca"] = "furia"
    return q


def q_abalo(t):
    tranco = dict(NEUTRO_Q, h=[0, -2.0, 4.0], t=[10, 0, -5], c=[14, 8, -6], hd=[-14, -10, 12], md=[16.0, 33.0, 0.0],
                  me=[-15.0, 38.0, -2.0], ld=[.85, -.4, -.3], pd=[.3, -1, .5], pe=[-.3, -1, .5], fd=[3.0, 0, 6.0],
                  fe=[-2.4, 0, -1.0])
    joelho = dict(NEUTRO_Q, h=[0, -13.6, 2.0], t=[-16, 0, 6], c=[-20, -6, 6], hd=[-8, 8, -12], md=[13.0, 9.6, -10.0],
                  pd=[1, .4, .4], ld=[.55, -.22, -.8], le=[.8, .3, .5], me=[-12.0, 14.4, -12.0], pe=[-1, -.1, .5],
                  mre=[10, 0, 0], fd=[3.0, 0, 9.0], fe=[-3.4, 0, -6.0], kd=[.3, -.4, -1], ke=[-.3, 0, -1])
    return tk(NEUTRO_Q, [(0, {}), (.22, tranco, "out"), (.66, joelho, "in"), (.84, dict(joelho, h=[0, -12.6, 2.0]), "out"),
                         (1.45, dict(joelho, c=[-23, -6, 6], hd=[-14, 4, -10])), (1.85, dict(joelho, hd=[30, 0, 0], c=[-14, 0, 0])),
                         (2.6, NEUTRO_Q, "io")], t)


def q_morte(t):
    tranco = dict(FURIA_Q, h=[0, -2.0, 2.4], c=[13, 0, -6], t=[8, 0, -3], hd=[-10, 8, 14], md=[17.0, 40.0, -1.0],
                  me=[-17.0, 36.0, -1.0], pd=[.2, -1, .3], pe=[-.2, -1, .3], ld=[.9, .3, -.3], le=[.3, -.9, 0], asa=16.0,
                  sobe=10.0, fd=[4.0, 0, 3.0])
    cambaleia = dict(tranco, h=[-1.0, -5.0, 1.0], c=[-8, 0, 6], t=[-6, 0, 3], hd=[14, -6, -8], md=[14.0, 27.0, -6.0],
                     me=[-12.0, 29.0, -9.0], ld=[.5, -.8, -.34], le=[.85, .5, 0], asa=-6.0, sobe=-16.0)
    joelhos = dict(h=[0, -14.2, 2.0], t=[-8, 0, 0], c=[-10, 0, 0], hd=[4, 0, 0], md=[11.4, 11.0, -6.0], pd=[1, 0, .5],
                   ld=[.62, -.3, -.72], le=[.76, .25, .6], me=[-9.6, 12.6, -7.0], pe=[-1, -.1, .5], mre=[10, 0, 0],
                   fd=[3.0, 0, 9.4], fe=[-3.0, 0, 9.4], fyd=0.0, fye=0.0, kd=[.3, -.5, -1], ke=[-.3, -.5, -1], asa=-10.0,
                   sobe=-34.0, p=[0, 0, 0])
    cabeca = dict(joelhos, hd=[14, 0, 0], c=[-12, 0, 0], me=[-12.0, 16.0, -8.0])
    fim = dict(joelhos, h=[0, -15.0, 2.6], t=[-16, 0, 0], c=[-20, 0, 2], n=[-8, 0, 0], hd=[-14, 4, 6],
               md=[12.0, 8.6, -5.4], me=[-10.4, 8.6, -7.0], sobe=-44.0, asa=-14.0)
    q = tk(FURIA_Q, [(0, {}), (.3, tranco, "out"), (.9, cambaleia, "io"), (1.5, joelhos, "in"),
                     (1.7, dict(joelhos, h=[0, -13.4, 2.0]), "out"), (2.2, cabeca, "io"), (2.9, cabeca), (4.0, fim, "io")], t)
    q["_morte"] = t
    return q


def q_hit(t):
    s = math.sin(math.pi * min(1.0, t / .3)) ** 1.0
    a = math.sin(math.pi * min(1.0, t / .3) ** .6)
    return dict(_hit=a)


# ================================================================ pose
def chest_space(w, nome="peito"):
    M, t = w[nome]
    return M, t


def pose_de(m, q, prev, nome, t):
    if "_hit" in q:
        a = q["_hit"]
        return {"tronco": {"r": [4 * a, 0, 0]}, "peito": {"r": [8 * a, 6 * a, -3 * a]}, "cabeca": {"r": [-13 * a, -5 * a, 8 * a]}}
    pose = {"root": {"r": list(q["rr"]), "p": list(q["p"])},
            "quadril": {"r": list(q["hr"]), "p": list(q["h"])},
            "tronco": {"r": list(q["t"])}, "peito": {"r": list(q["c"])},
            "pescoco": {"r": list(q["n"])}, "cabeca": {"r": list(q["hd"])}}
    local = {k: v for k, v in pose.items() if k != "root"}  # espaço do personagem
    w = m.world(local)
    # ------------------------------------------------ pernas
    for side, k in (("right", "d"), ("left", "e")):
        L = m.limbs[side]
        hip = K.xform(w["quadril"], L["hp"])
        foot = K.add(L["an"], q["f" + k])
        pose[f"{side}Leg"] = {"p": K.sub(hip, L["hp"])}
        M2, _ = K.two_bone(m, pose, prev, f"{side}Leg", f"{side}Shin", hip, foot, unit(q["k" + k]), L["kn"], L["an"], L["pl"])
        quer = euler((q["fp" + k], q["fy" + k], 0))
        K.set_rot(m, pose, f"{side}Foot", mmul(mt(M2), quer), prev)
    # ------------------------------------------------ braços (alvo no espaço do personagem)
    CM, Ct = w["peito"]
    for side, k in (("right", "d"), ("left", "e")):
        L = m.limbs[side]
        alvo = mv(mt(CM), K.sub(q["m" + k], Ct))
        polo = unit(mv(mt(CM), q["p" + k]))
        S = list(L["sh"])
        alcance = math.dist(L["sh"], L["el"]) + math.dist(L["el"], L["ha"]) - .1
        falta = math.dist(S, alvo) - alcance
        if falta > 0:
            S = K.add(S, unit(K.sub(alvo, S)), min(3.0, falta))
        pose[f"{side}Arm"] = {"p": K.sub(S, L["sh"])}
        Ml, _ = K.two_bone(m, pose, prev, f"{side}Arm", f"{side}Forearm", S, alvo, polo, L["el"], L["ha"], L["pa"])
        mr = euler(q["mr" + k])
        K.set_rot(m, pose, f"{side}Hand", mr, prev)
        if k == "d":
            ld = list(unit(q["ld"]))
            for _ in range(40):
                quer = K.orient((0, -1, 0), (1, 0, 0), unit(mv(mt(CM), ld)), unit(mv(mt(CM), q["le"])))
                K.set_rot(m, pose, "lamina", mmul(mt(mmul(Ml, mr)), quer), prev)
                if K.low_of(m, pose, lambda c: c["bone"] == "lamina") >= -.3:
                    break
                ld = list(unit([ld[0], ld[1] + .05, ld[2]]))
    # ------------------------------------------------ casaco fechado: segue as pernas, cai, não fura o chão
    w = m.world({k: v for k, v in pose.items() if k != "root"})
    frente, tras = {}, {}
    HM, _ = w["quadril"]
    incl = math.degrees(math.atan2(HM[2][1], HM[2][2]))
    for side, k in (("right", "d"), ("left", "e")):
        hip = K.xform(w["quadril"], m.limbs[side]["hp"])
        joelho = K.xform(w[f"{side}Leg"], m.limbs[side]["kn"])
        pe = K.xform(w[f"{side}Shin"], m.limbs[side]["an"])
        frente[k] = max(0.0, math.degrees(math.atan2(hip[2] - joelho[2], max(2.0, hip[1] - joelho[1]))))
        tras[k] = max(0.0, math.degrees(math.atan2(pe[2] - hip[2], max(8.0, hip[1] - pe[1]))),
                      math.degrees(math.atan2(joelho[2] - hip[2], max(2.0, hip[1] - joelho[1]))))
        # joelho de lado abre as abas laterais
        lado = 1 if k == "d" else -1
        frente["l" + k] = max(0.0, math.degrees(math.atan2((joelho[0] - hip[0]) * lado, max(3.0, hip[1] - joelho[1]))))
    vento = q["vento"]
    for n, k in (("fd", "d"), ("fe", "e")):
        a = min(80.0, max(0.0, frente[k] - 8.0) * 1.15 + min(frente[k], 8.0) * .4)
        pose[f"casaco_fechado_{n}"] = {"r": [a - incl + max(0, vento) * .3, 0, 0]}
        pose[f"casaco_fechado_{n}2"] = {"r": [-min(55.0, max(0.0, a - 30)), 0, 0]}
    for n, k in (("bd", "d"), ("be", "e")):
        a = min(70.0, tras[k] * .95)
        pose[f"casaco_fechado_{n}"] = {"r": [-a - incl + vento * .7 - max(0.0, q["c"][0] * -.12), 0, 0]}
        pose[f"casaco_fechado_{n}2"] = {"r": [vento * .5, 0, 0]}
    for n, k, lado in (("ld", "d", 1), ("le", "e", -1)):
        a = min(22.0, frente["l" + k] * .45)
        pose[f"casaco_fechado_{n}"] = {"r": [-incl + vento * .3, 0, lado * a]}
        pose[f"casaco_fechado_{n}2"] = {"r": [vento * .3, 0, lado * max(0, -vento) * .15]}
    # ------------------------------------------------ asas
    for s, n, k in ((1, "d", "d"), (-1, "e", "e")):
        pose[f"casaco_asas_{n}"] = {"r": [0, -s * q["asa"] * .55, s * q["sobe"]]}
        pose[f"casaco_asas_{n}2"] = {"r": [0, -s * q["asa"], s * q["sobe"] * .45]}
        pose[f"casaco_asas_c{n}"] = {"r": [-min(60.0, tras[k]) * .8 - incl + vento * .6, 0, 0]}
        pose[f"casaco_asas_f{n}"] = {"r": [min(75.0, frente[k]) - incl, 0, s * max(0.0, q["sobe"]) * .5]}

    # chão: abas e asas sobem o quanto for preciso
    pose["root"].setdefault("p", [0, 0, 0])
    senta = min(1.0, q["assento"] / ASSENTO)
    if senta > 0:  # sentado: a cauda deita no palco, os lados dobram, a frente escorre por fora dos joelhos
        for n, r1, r2, s1 in (("bd", (-64, 0, 4), (-16, 0, 0), 1.0), ("be", (-64, 0, -4), (-16, 0, 0), 1.0),
                              ("ld", (-12, 0, 24), (0, 0, 30), .34), ("le", (-12, 0, -24), (0, 0, -30), .34),
                              ("fd", (34, 0, 20), (-30, 0, 6), .9), ("fe", (34, 0, -20), (-30, 0, -6), .9)):
            for bone, alvo in ((f"casaco_fechado_{n}", r1), (f"casaco_fechado_{n}2", r2)):
                pose[bone] = {"r": K.lerp(pose[bone]["r"], alvo, senta)}
            if s1 < 1:
                pose[f"casaco_fechado_{n}"]["s"] = [1.0, round(1 + (s1 - 1) * senta, 3), 1.0]
    for n in [f"casaco_fechado_{p[0]}" for p in PAINEIS]:
        if senta > .6 and n.endswith(("_bd", "_be", "_ld", "_le")):
            continue  # já assentadas no topo do palco
        if n.endswith(("_ld", "_le")):
            dobra(m, pose, n)  # o lado não vira vara esticada: o pano encurta, como dobrado no chão
        else:
            assenta(m, pose, n, n + "2")
    for n in ("casaco_asas_cd", "casaco_asas_ce", "casaco_asas_fd", "casaco_asas_fe"):
        assenta(m, pose, n)
    for n in ("casaco_asas_d", "casaco_asas_e"):
        s = 1 if n.endswith("_d") else -1
        for _ in range(30):
            if baixo(m, pose, {n, n + "2"}) >= -.05:
                break
            pose[n]["r"][2] += 3 * s

    # ------------------------------------------------ água
    w = m.world(pose)
    ciclo = DURA[nome]
    voltas = max(1, round(ciclo * 1.3))
    queda = -((t / ciclo * voltas) % 1.0) * 3.6
    for side, n in (("right", "d"), ("left", "e")):
        FM, _ = w[f"{side}Forearm"]
        RM, _ = w["root"]
        K.set_rot(m, pose, f"agua_{n}", mmul(mt(FM), RM), prev)
        pose[f"agua_{n}"]["p"] = mv(mt(FM), mv(RM, [0, queda, 0]))
    cab = K.xform(w["cabeca"], MASC_C)
    PM, Pt = w["root"]
    cab = mv(mt(PM), K.sub(cab, Pt))
    pose["agua"] = {"p": K.add(K.sub(cab, MASC_C), [0, queda, 0])}

    especiais(m, q, pose, prev, nome, t)
    return pose


def baixo(m, pose, grupo):
    return K.low_of(m, pose, lambda c: c["bone"] in grupo)


def dobra(m, pose, bone):
    grupo = {bone, bone + "2"}
    s = list(pose.get(bone, {}).get("s", (1.0, 1.0, 1.0)))
    while s[1] > .2 and baixo_s(m, pose, grupo) < -.05:
        s[1] = round(s[1] - .03, 3)
        pose.setdefault(bone, {})["s"] = list(s)


def baixo_s(m, pose, grupo):
    """ponto mais baixo contando a escala y dos gomos (o pai é o quadril, quase sempre em pé)."""
    w = m.world(pose)
    low = 1e9
    for c in m.cubes:
        if c["bone"] in grupo:
            raiz = c["bone"][:-1] if c["bone"].endswith("2") else c["bone"]
            sy = pose.get(raiz, {}).get("s", (1, 1, 1))[1]
            topo = w[raiz][1][1] + mv(w[raiz][0], m.bones[raiz]["pivot"])[1]
            M, t = w[c["bone"]]
            for p in m.corners(c):
                y = sum(M[1][k] * p[k] for k in range(3)) + t[1]
                low = min(low, topo + (y - topo) * sy)
    return low


def assenta(m, pose, bone, filho=None, piso=0.0):
    """piso: altura mínima das pontas."""
    """aba que entraria no chão (ou no assento) levanta a ponta: a da frente para a frente, a de trás para trás."""
    grupo = {bone, filho} if filho else {bone}
    if baixo(m, pose, grupo) >= piso - .05:
        return
    sinal = -1 if bone.endswith(("_bd", "_be", "_cd", "_ce")) else 1  # trás levanta para trás
    r = pose.setdefault(bone, {}).setdefault("r", [0, 0, 0])
    lateral = bone.endswith(("_ld", "_le"))
    eixo, s = (2, 1 if bone.endswith("_ld") else -1) if lateral else (0, sinal)
    r2 = pose.setdefault(filho, {}).setdefault("r", [0, 0, 0]) if filho else None
    for _ in range(40):
        if baixo(m, pose, grupo) >= piso - .05:
            return
        if r2 is not None:  # primeiro dobra o gomo de baixo
            if abs(r2[eixo]) < 66:
                r2[eixo] += 6 * s
                continue
        r[eixo] += 4 * s


def especiais(m, q, pose, prev, nome, t):
    """máscaras que saem da cara, reservas arremessadas e peças que as trocas escondem."""
    nada = [.001, .001, .001]
    if nome.startswith("arremesso"):
        w = m.world(pose)
        HM, _ = w["leftHand"]
        mao = K.xform(w["leftHand"], (-MAO[0], MAO[1], MAO[2]))
        RM, Rt = w["root"]
        for b, dy in (("reserva_a", 1.6), ("reserva_b", -1.8)):
            piv = m.bones[b]["pivot"]
            if .15 <= t < .5:
                k = min(1.0, (t - .15) / .1)
                casa = K.xform(w["quadril"], piv)
                alvo = K.add(mao, mv(RM, [-.6, dy, -2.4]))
                K.place(m, pose, prev, b, RM, K.lerp(casa, alvo, k))
            elif .5 <= t < 1.3:
                pose[b] = {"s": list(nada)}
            elif t >= 1.3:
                k = min(1.0, (t - 1.3) / .2)
                pose[b] = {"s": [round(max(.001, k), 3)] * 3}
    troca = q.get("_troca")
    if troca == "choro":
        w = m.world(pose)
        RM, Rt = w["root"]
        mao = K.xform(w["leftHand"], (-MAO[0], MAO[1], MAO[2]))
        naquela = K.add(mao, mv(RM, [1.8, 4.2, -2.0]))
        cara = K.xform(w["cabeca"], MASC_C)
        CM = w["cabeca"][0]
        # riso: presa na cara até a mão chegar, vai embora com a mão e some no lado
        if .62 <= t:
            k = K.ease(min(1.0, (t - .62) / .2), "io")
            K.place(m, pose, prev, "mascara_riso", RM if k >= 1 else CM, K.lerp(cara, naquela, k))
        if t >= 1.18:
            pose["mascara_riso"] = {"s": list(nada)}
        if t < 1.2:
            pose["mascara_choro"] = {"s": list(nada)}
        elif t < 1.6:
            k = K.ease(min(1.0, max(0.0, (t - 1.42) / .18)), "io")
            frente = K.add(cara, mv(CM, [0, 0, -2.2]))
            K.place(m, pose, prev, "mascara_choro", CM if k > .5 else RM, K.lerp(naquela, frente if k < .8 else cara, k))
        for b in ("mascara_furia", "casaco_asas"):
            pose[b] = {"s": list(nada)}
        for n in ("d", "e", "cd", "ce", "fd", "fe", "d2", "e2"):
            pose.setdefault(f"casaco_asas_{n}", {})["s"] = list(nada)
        if t < 1.6:
            for b in ("agua", "agua_d", "agua_e", "agua_punho_d", "agua_punho_e"):
                pose.setdefault(b, {})["s"] = list(nada)
    elif troca == "furia":
        antes = t < 1.6
        pose["mascara_riso"] = {"s": list(nada)}
        for i, quando in enumerate((.55, .95, 1.3)):
            pose[f"mascara_choro_racha{i}"] = {"p": [0, 0, round(-.7 * min(1.0, max(0.0, (t - quando) / .1)), 3)]} if antes else {
                "s": list(nada)}
        pose["mascara_choro"] = {} if antes else {"s": list(nada)}
        pose["mascara_furia"] = {"s": list(nada)} if antes else {}
        abre = 0.001 if antes else min(1.0, .35 + (t - 1.6) / .3 * .65)
        for n in ("d", "e"):
            pose.setdefault(f"casaco_asas_{n}", {})["s"] = [round(abre, 3), round(abre, 3), 1.0 if not antes else .001]
        for n in ("cd", "ce", "fd", "fe", "d2", "e2"):
            if antes:
                pose.setdefault(f"casaco_asas_{n}", {})["s"] = list(nada)
        if not antes:
            for p in PAINEIS:
                for suf in ("", "2"):
                    pose.setdefault(f"casaco_fechado_{p[0]}{suf}", {})["s"] = list(nada)
            for b in ("agua", "agua_d", "agua_e", "agua_punho_d", "agua_punho_e"):
                pose.setdefault(b, {})["s"] = list(nada)
    if "_morte" in q and t >= 1.95:
        w = m.world(pose)
        cara = K.xform(w["cabeca"], MASC_C)
        CM = w["cabeca"][0]
        RM, _ = w["root"]
        k = min(1.0, (t - 1.95) / .6)
        deitada = mmul(RM, euler((-90, 0, 14)))  # caída de costas, o rosto para cima
        onde = [cara[0] + 2.4 * k, max(.85, cara[1] + (.85 - cara[1]) * k ** 2), cara[2] - 9.5 * min(1, k * 1.25)]
        for b in ("mascara_riso", "mascara_choro", "mascara_furia"):
            K.place(m, pose, prev, b, CM if k < .3 else mmul(RM, euler((-90 * min(1, (k - .3) / .7), 0, 14 * k))) if k < 1
                    else deitada, onde)


FUNCOES = {n: globals()["q_" + n] for n in CLIPES}
# fase em que o clipe começa (medições e folhas)
FASE = dict(espera="riso", idle_riso="riso", idle_choro="choro", idle_furia="furia", move_riso="riso", move_choro="choro",
            move_furia="furia", intro="riso", duplo="riso", finta_prep="riso", finta_corte="riso", estocada="riso",
            mesura="riso", resposta="riso", arrasto="choro", lagrimas="choro", poca="choro", tres="furia",
            mergulho="furia", arremesso="choro", grito="furia", troca_choro="riso", troca_furia="choro", abalo="riso",
            morte="furia", hit="riso", estocada_furia="furia", arremesso_furia="furia")


def assar(m, nome):
    frames, prev = [], {}
    if m.clips:
        ref = {"riso": "idle_riso", "choro": "idle_choro", "furia": "idle_furia"}[FASE[nome]]
        if nome == "finta_corte":
            ref = "finta_prep"
        ref = ref if ref in m.clips else "idle_riso"
        prev = dict(m.clips[ref][2][-1 if nome == "finta_corte" else 0][1])
    if nome == "intro" and "espera" in m.clips:
        prev = dict(m.clips["espera"][2][0][1])
    for t in K.times(DURA[nome]):
        q = FUNCOES[nome](t)
        pose = pose_de(m, q, prev, nome, t)
        if nome == "intro" and t == 0 and "espera" in m.clips:
            pose = m.clips["espera"][2][0][1]  # o mesmo quadro, número por número
        frames.append((t, pose, q))
        prev = pose
    if nome in LACOS:
        frames[-1] = (DURA[nome], frames[0][1], frames[0][2])
    m.clips[nome] = (DURA[nome], "loop" if nome in LACOS else "hold" if nome in SEGURA else "once", frames)


def montado(nomes=CLIPES):
    m = modelo()
    for nome in nomes:
        assar(m, nome)
    return m


def velocidade(nome):
    """(blocos/s naturais, fator do anim_time_update)."""
    curso, apoio, _ = PASSADA[nome]
    ciclo = curso / apoio / 16
    return round(ciclo / DURA[nome], 2), round(DURA[nome] / (ciclo * 4), 3)


def enxuga(kfs):
    """tira chaves lineares redundantes e marca salto de volta inteira como degrau."""
    out = []
    for canal in ("rotation", "position", "scale"):
        seq = sorted((k for k in kfs if k["channel"] == canal), key=lambda k: k["time"])
        if not seq:
            continue
        val = [[float(k["data_points"][0][e]) for e in "xyz"] for k in seq]
        fica = [0]
        for i in range(1, len(seq) - 1):
            a, t0 = val[fica[-1]], seq[fica[-1]]["time"]
            b, t1 = val[i + 1], seq[i + 1]["time"]
            erro = 0.0
            for j in range(fica[-1] + 1, i + 1):
                f = (seq[j]["time"] - t0) / (t1 - t0)
                erro = max(erro, max(abs(x + (y - x) * f - z) for x, y, z in zip(a, b, val[j])))
            if erro > .04:
                fica.append(i)
        if len(seq) > 1:
            fica.append(len(seq) - 1)
        for i, j in zip(fica, fica[1:] + [None]):
            if canal == "rotation" and j is not None and max(abs(a - b) for a, b in zip(val[i], val[j])) > 250:
                seq[i]["interpolation"] = "step"
            out.append(seq[i])
    return out


def gravar(m, nomes):
    K.write(m, nomes, metals=("fio_", "guarda", "pomo"))
    bb = K.HERE / f"{STEM}.bbmodel"
    doc = json.loads(bb.read_text())
    doc["visible_box"] = [8, 6, 1.5]
    for anim in doc["animations"]:
        for a in anim["animators"].values():
            a["keyframes"] = enxuga(a["keyframes"])
    bb.write_text(json.dumps(doc, separators=(",", ":")))
    acende_friso(m)
    p = K.HERE / f"{STEM}.json"
    man = json.loads(p.read_text())
    man["generator"] = "gen_ator"
    man["anim_time_update"] = {n: f"query.modified_distance_moved * {velocidade(n)[1]}" for n in PASSADA if n in nomes}
    p.write_text(json.dumps(man, indent=2) + "\n")


def main():
    nomes = tuple(a for a in sys.argv[1:] if a in CLIPES) or CLIPES
    m = montado(nomes)
    gravar(m, nomes)
    for n in PASSADA:
        print(n, velocidade(n)[0], "blocos/s naturais, fator", velocidade(n)[1])


if __name__ == "__main__":
    main()
