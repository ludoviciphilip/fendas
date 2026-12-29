"""Foices (0.16.2): a comum nos sete materiais, a Colheita de Estrelas e a Foice do Sineiro (docs/concept/foices).

Cada foice é montada em camadas de pixel traçadas sobre o desenho (coordenadas do próprio concept) mais algumas caixas soltas.
Unidade: o "pixel de arte" (0,309 px do modelo), o mesmo das alabardas: punho na linha 82 de 118 e 25,5 px do punho ao topo.
Assim o cabo tem os mesmos pontos de pega da alabarda (-7,5 a 13 px do punho) e a lâmina aponta para -z, o lado do fio nos golpes.

Ligar em gen_armas.py: import foices; foices.liga(globals())"""
import json
import math

import numpy as np
from PIL import Image

from machado import COURO, FERRO
from materiais import M, h, rampa

PUNHO_LINHA, PONTA = 82, 25.5
U = PONTA / (PUNHO_LINHA + .5)
ALTO, ZMIN, LARGO = 120, -64, 112          # quadro das camadas, em pixels de arte; z = 0 é o meio do cabo
TAMANHO = 512                              # atlas


# ------------------------------------------------------------------ traçado
def tinta(cores):
    return [np.array(c, float) for c in h(cores)]


class Quadro:
    """converte coordenadas do concept (x, y) em pixels de arte e traça polígonos"""
    def __init__(self, x0, y0, s):
        self.x0, self.y0, self.s = x0, y0, s
        jj, ii = np.mgrid[0:ALTO, 0:LARGO]
        self.Z, self.J = ii + ZMIN + .0, jj + .5            # z do centro do pixel e linha do centro

    def pts(self, P):
        return np.array([((x - self.x0) / self.s, (y - self.y0) / self.s) for x, y in P])

    def poli(self, P):
        Q = self.pts(P)
        dentro = np.zeros(self.Z.shape, bool)
        for (ax, ay), (bx, by) in zip(Q, np.roll(Q, -1, 0)):
            if ay == by:
                continue
            cruza = (ay > self.J) != (by > self.J)
            dentro ^= cruza & (self.Z < ax + (self.J - ay) * (bx - ax) / (by - ay))
        return dentro

    def dist(self, P):
        """distância (px de arte) até a linha quebrada P, e quanto se andou nela (0..1)"""
        Q = self.pts(P)
        d, onde, andado = np.full(self.Z.shape, 1e9), np.zeros(self.Z.shape), 0.0
        total = sum(np.linalg.norm(b - a) for a, b in zip(Q, Q[1:]))
        for a, b in zip(Q, Q[1:]):
            v = b - a
            L = np.linalg.norm(v)
            t = np.clip(((self.Z - a[0]) * v[0] + (self.J - a[1]) * v[1]) / (L * L), 0, 1)
            k = np.hypot(self.Z - a[0] - t * v[0], self.J - a[1] - t * v[1])
            perto = k < d
            d[perto], onde[perto] = k[perto], (andado + t[perto] * L) / total
            andado += L
        return d, onde

    def ret(self, z0, z1, j0, j1):
        """retângulo em pixels de arte, bordas inclusivas"""
        return (self.Z >= z0) & (self.Z <= z1) & (self.J >= j0) & (self.J <= j1 + 1)


class Camada:
    def __init__(self, osso=None):
        self.osso = osso
        self.cor = np.zeros((ALTO, LARGO, 3))
        self.esp = np.zeros((ALTO, LARGO))          # meia espessura, px de arte; 0 = vazio
        self.luz = np.zeros((ALTO, LARGO))          # 0..255: quanto brilha
        self.metal = np.zeros((ALTO, LARGO))
        self.aspero = np.full((ALTO, LARGO), 215.0)

    def poe(self, m, cor, esp, metal=0, aspero=215, luz=0):
        self.cor[m] = np.asarray(cor, float)[m] if np.ndim(cor) == 3 else cor
        self.esp[m], self.metal[m], self.aspero[m], self.luz[m] = esp, metal, aspero, luz


def degrade(cores, t):
    """t (matriz 0..1) -> cor, em degraus"""
    C = np.array(cores, float)
    return C[np.clip(np.rint(t * (len(C) - 1)).astype(int), 0, len(C) - 1)]


def ruido(semente, passo_j=1, passo_i=1):
    r = np.random.default_rng(semente).random((ALTO // passo_j + 1, LARGO // passo_i + 1))
    return r.repeat(passo_j, 0).repeat(passo_i, 1)[:ALTO, :LARGO]


def bordas(m):
    """(topo, base, esquerda, direita) da máscara"""
    p = np.pad(m, 1)
    return (m & ~p[:-2, 1:-1], m & ~p[2:, 1:-1], m & ~p[1:-1, :-2], m & ~p[1:-1, 2:])


def cabo(Q, c, cores, j0, j1, meia=2.5, esp=2.3, semente=3):
    """haste reta de 5 px: luz na frente, sombra atrás, veios ao comprido"""
    m = Q.ret(-meia + .4, meia - .4, j0, j1)
    r = ruido(semente, 5, 1)
    t = .56 - .13 * Q.Z + (r - .5) * .55
    c.poe(m, degrade(cores, t), esp, 0, 205)
    nos = m & (ruido(semente + 1, 3, 1) > .93)
    c.poe(nos, cores[0], esp, 0, 210)


def cinta(Q, c, cores, z0, z1, j0, j1, esp, metal=150, aspero=120):
    """anel de metal: chanfro claro em cima, escuro embaixo"""
    m = Q.ret(z0, z1, j0, j1)
    topo, base, esq, dir_ = bordas(m)
    t = .5 + .28 * topo - .3 * base + .14 * esq - .14 * dir_
    c.poe(m, degrade(cores, t), esp, metal, aspero)


# ------------------------------------------------------------------ foice comum (ferro, opção 2)
GASTA = h("2b231c 3b3027 4c3f33 5c4d3e 6b5b4a")


def comum(nome, lam, fio, gua, metal, aspero):
    Q = Quadro(773, 53, 5.42)
    lam, fio, gua = tinta_de(lam), tinta_de(fio), tinta_de(gua)
    mad, cou = tinta_de(GASTA), tinta_de(COURO)
    c = Camada()

    # lâmina larga: dorso em degraus, fio na borda de dentro da curva
    dentro = [(753, 166), (700, 167), (660, 170), (625, 176), (600, 183), (578, 192), (560, 201), (545, 213), (533, 228), (522, 246), (514, 262)]
    dorso = [(514, 262), (508, 232), (511, 205), (522, 184), (538, 163), (556, 143), (575, 127), (598, 113), (625, 103), (660, 95), (700, 88), (753, 82)]
    m = Q.poli(dentro + dorso[1:])
    df, onde = Q.dist(dentro)
    dd, _ = Q.dist(dorso)
    topo, base, esq, dir_ = bordas(m)
    t = .14 + .16 * (df < 8) - .1 * (dd < 4) + (ruido(11, 3, 9) - .5) * .18
    if nome == "madeira":
        t = .42 + (ruido(21, 2, 13) - .5) * .75
    elif nome == "pedra":
        t = .42 + (ruido(22, 3, 3) - .5) * .7
    elif nome in ("diamante", "ouro"):
        t = t + .3 * (((Q.Z + Q.J).astype(int) % 19) < 4)
    c.poe(m, degrade(lam, t), .95, metal, aspero)
    c.poe(m & (dd < 1.6), degrade(lam, .08 + .5 * (topo | esq)), 1.3, metal, aspero)     # dorso grosso, com o degrau iluminado
    largo = 4.6 * np.clip(1.15 - onde * .55, .55, 1)
    gume = m & (df < largo)
    c.poe(gume, degrade(fio, .45 + .5 * (df < 1.5) + (ruido(12, 2, 5) - .5) * .5), .65, metal, max(40, aspero - 45))
    c.poe(m & (df >= largo) & (df < largo + 1), degrade(lam, .0 + np.zeros_like(t)), .8, metal, aspero)   # sombra do bisel
    for z0, j0, n in ((-27, 13, 8), (-36, 22, 5), (-15, 10, 6)):                                        # riscos longos
        for q in range(n):
            risco = m & Q.ret(z0 + q - .5, z0 + q + .4, j0 - q // 3, j0 - q // 3) & (df > largo + 1) & (dd > 2)
            c.poe(risco, lam[min(len(lam) - 1, 3)], .95, metal, aspero)

    # ponta curta atrás do colar
    p = Q.poli([(798, 102), (832, 104), (832, 113), (861, 116), (861, 130), (832, 132), (832, 140), (798, 144)])
    tp, bs, _, _ = bordas(p)
    c.poe(p, degrade(gua, .45 + .35 * tp - .3 * bs + .15 * (Q.Z > 11)), 1.4, metal, aspero)

    cabo(Q, c, mad, 0, 117)
    cinta(Q, c, gua, -4.4, 5.4, 4, 21, 3.1, metal, aspero + 15)
    cinta(Q, c, gua, -3.6, 4.4, 23, 26, 2.8, metal, aspero + 15)
    c.poe(Q.ret(-3.6, 4.4, 22, 22), gua[0], 2.6, metal, aspero + 25)
    for j in (6, 11, 16):                                                   # rebites: brilho em cima, sombra embaixo
        for z in (-2.5, 3.5):
            c.poe(Q.ret(z - .9, z + .9, j, j), fio[0], 3.8, metal, aspero - 30)
            c.poe(Q.ret(z - .9, z + .9, j + 1, j + 1), gua[1], 3.8, metal, aspero)
            c.poe(Q.ret(z - .9, z + .9, j + 2, j + 2) & (c.esp < 3.5), gua[0], 3.1, metal, aspero)

    # couro no cabo, com as voltas e um fim amarrado
    m = Q.ret(-3.6, 3.6, 69, 91)
    volta = ((Q.J - .5 + Q.Z * .55).astype(int) % 6)
    t = np.select([volta == 0, volta == 1, volta < 5], [0.0, 1.0, .65], .3) - .22 * (Q.Z > 1.5)
    c.poe(m, degrade(cou, t), 3.0, 0, 190)
    c.poe(Q.ret(-3.6, 3.6, 69, 69) | Q.ret(-3.6, 3.6, 91, 91), cou[0], 3.2, 0, 200)
    cinta(Q, c, mad, -2.6, 2.6, 116, 117, 2.5, 0, 215)
    return [c], []


def tinta_de(cores):
    return [np.array(v, float) for v in cores]


# ------------------------------------------------------------------ Colheita de Estrelas (opção 3)
NOITE = tinta("0b0a1c 121130 1a1842 262257 37306f")
BORDA_NOITE = tinta("3b3576 55509a")
OURO = tinta("6e4a14 9a6e1f c8962e e8bd4c ffe08a")
PALIDA = tinta("e8c45c fbe491 fff2bd fffbe4")
AZUL = tinta("0f1530 17203f 1f2b52 2a3a69")


def vidro(Q, c, m, dorso, fio, largo_fio, semente, estrelas):
    """lâmina de vidro noturno: miolo escuro, borda violeta no dorso, fio de ouro claro dentro"""
    df, _ = Q.dist(fio)
    dd, onde = Q.dist(dorso)
    t = .28 + (ruido(semente, 4, 6) - .5) * .55 + .22 * (np.abs(dd - 7) < 2)
    c.poe(m, degrade(NOITE, t), .95, 40, 60)
    c.poe(m & (dd < 1.7), degrade(BORDA_NOITE, ruido(semente + 1, 2, 2)), 1.15, 60, 70, 45)
    gume = m & (df < largo_fio)
    c.poe(gume, degrade(OURO[2:] + PALIDA[1:3], .2 + .8 * (df < 1.3)), .7, 190, 70, 215)
    for z, j, grande in estrelas:                      # pontos de estrela presos no vidro
        p = m & ~gume & Q.ret(z - .4, z + .4, j, j)
        c.poe(p, PALIDA[2] if grande else np.array((150., 160, 235)), .95, 0, 50, 230 if grande else 130)
        if grande:
            for dz, dj in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                c.poe(m & ~gume & Q.ret(z + dz - .4, z + dz + .4, j + dj, j + dj), np.array((104., 108, 190)), .95, 0, 50, 70)


def colheita():
    Q = Quadro(328, 83, 5.3)
    lamina = Camada()
    # a lâmina grande manda na silhueta
    dorso = [(272, 133), (245, 108), (215, 96), (180, 101), (150, 113), (118, 138), (90, 168), (65, 206), (46, 246), (33, 300), (31, 348), (45, 390)]
    fio = [(45, 390), (53, 350), (68, 312), (90, 278), (118, 246), (150, 222), (185, 205), (218, 196), (265, 196)]
    m = Q.poli(dorso + fio[1:])
    vidro(Q, lamina, m, dorso, fio, 2.6, 31,
          [(-44, 30, True), (-30, 9, False), (-38, 19, False), (-20, 14, True), (-48, 41, False), (-27, 17, False), (-33, 25, False), (-16, 7, False), (-41, 37, False), (-52, 46, False)])
    # a pequena, do outro lado: um crescente curto, de ponta para cima
    dorso2 = [(385, 244), (398, 258), (428, 254), (455, 232), (469, 200), (470, 168), (464, 140), (450, 112), (447, 92)]
    fio2 = [(447, 92), (445, 125), (437, 158), (422, 180), (403, 188), (385, 188)]
    m2 = Q.poli(dorso2 + fio2[1:])
    vidro(Q, lamina, m2, dorso2, fio2, 1.8, 47, [(21, 25, False), (23, 12, False), (17, 30, True)])

    frente = Camada()
    cabo(Q, frente, AZUL, 32, 117, esp=2.3, semente=51)
    pontos = frente.esp > 0
    frente.poe(pontos & (ruido(53, 1, 1) > .965), np.array((88., 104, 180)), 2.3, 0, 90)
    # aro dourado vazio
    cz, cj = 0.0, (182 - 83) / 5.3
    r = np.hypot(Q.Z - cz, Q.J - cj)
    aro = (r <= 13.4) & (r >= 9.4)
    luz_aro = .55 - (Q.Z - cz) * .018 - (Q.J - cj) * .026 + .2 * (r > 12.4) - .24 * (r < 10.4)
    frente.poe(aro, degrade(OURO, luz_aro), 3.0, 200, 65, 110)
    frente.poe(aro & (((np.arctan2(Q.J - cj, Q.Z - cz) * 180 / math.pi + 360).astype(int) % 45) < 6) & (r > 10.4) & (r < 12.4), OURO[1], 3.3, 190, 90)
    cinta(Q, frente, OURO, -3.2, 3.2, 32, 33, 3.3, 200, 70)
    cinta(Q, frente, OURO, -3.6, 3.6, 46, 49, 3.3, 200, 70)
    cinta(Q, frente, OURO, -3.4, 3.4, 108, 111, 3.2, 200, 70)
    cinta(Q, frente, AZUL, -2.6, 2.6, 116, 117, 2.6, 60, 120)
    # espigas presas no colar, abrindo para os dois lados
    for lado in (-1, 1):
        for k in range(7):
            z, j = lado * (3.0 + k * 1.3), 45 - k * 1.55
            frente.poe(Q.ret(z - .7, z + .7, round(j), round(j) + 1), OURO[2], 1.6, 120, 100)
            if 1 <= k:                      # grãos em pares, um para cada lado da haste
                frente.poe(Q.ret(z - lado * 1.0 - .7, z - lado * 1.0 + .7, round(j) - 2, round(j) - 1), OURO[3], 2.0, 120, 90)
                frente.poe(Q.ret(z + lado * 1.4 - .7, z + lado * 1.4 + .7, round(j) + 1, round(j) + 1), OURO[4] if k % 2 else OURO[3], 2.0, 120, 90)

    estrela = Camada("estrela")
    P = []
    for k in range(10):
        a = -math.pi / 2 + k * math.pi / 5
        raio = 6.9 if k % 2 == 0 else 3.2
        P.append((328 + raio * math.cos(a) * 5.3, 182 + 1.5 + raio * math.sin(a) * 5.3))
    m = Q.poli(P)
    estrela.poe(m, degrade(PALIDA, 1.0 - np.hypot(Q.Z, Q.J - cj - .4) / 8), 1.7, 0, 60, 235)
    return [lamina, frente, estrela], []


# ------------------------------------------------------------------ Foice do Sineiro (opção 2)
# tons amostrados do alvo e aquecidos: o bronze dourado domina, o azinhavre verde-azulado fica em manchas
VERDETE = tinta("2b433c 3a564b 4c695a 607d69")
BRONZE = tinta("261d11 403219 5e4c26 7b6532 977f40 b59a55")
POLIDO = tinta("7e602a a48240 c5a455 e2c474")
FERRO_NEGRO = tinta("121215 1d1d22 2a2a31 3c3c45 55555f")
EBANO = tinta("100c0a 19130f 251c16 33271e")
FITA = tinta("3f2d55 544070 6c558a 846da3")
CERA = tinta("a8946c d8c69a f2e6c2")


def sineiro():
    Q = Quadro(400, 37, 5.93)
    lamina = Camada()
    dorso = [(392, 58), (340, 60), (305, 65), (260, 76), (222, 90), (188, 108), (160, 134), (138, 170), (123, 210), (115, 254), (112, 312)]
    fio = [(112, 312), (132, 300), (154, 272), (176, 238), (204, 212), (234, 196), (268, 184), (300, 179), (345, 178), (392, 204)]
    m = Q.poli(dorso + fio[1:])
    # caco: rachaduras que entram pelo dorso
    for trinca in ([(296, 58), (291, 84), (299, 96)], [(166, 120), (192, 142), (188, 150), (200, 162)]):
        d, onde = Q.dist(trinca)
        m &= ~(d < 2.4 * (1 - onde))
    dd, _ = Q.dist(dorso)
    df, _ = Q.dist(fio)
    tom = .6 + (ruido(61, 6, 9) - .5) * .22 + (ruido(67, 2, 2) - .5) * .1
    lamina.poe(m, degrade(BRONZE, tom), .9, 180, 120)
    verde = azinhavre(Q.Z, Q.J, 61, 15, (-52, 0), (4, 46)) & m
    lamina.poe(verde, degrade(VERDETE, .25 + ruido(64, 3, 3) * .7), .9, 90, 180)
    for desloca, forca in ((9.4, .18), (14.5, .55)):                  # duas faixas fundidas do sino, em relevo discreto e gasto
        anel = m & (np.abs(df - desloca) < .6) & (dd > 2.6) & (ruido(68, 2, 4) > forca)
        lamina.poe(anel, BRONZE[4], 1.25, 190, 100)
        lamina.poe(m & (np.abs(df - desloca - 1.1) < .55) & (dd > 2.6) & (ruido(68, 2, 4) > forca), BRONZE[2], .9, 160, 140)
    lamina.poe(m & (dd < 2.6), degrade(BRONZE[2:5], ruido(65, 2, 3)), .8, 190, 90, 45)                 # borda quebrada, fina
    # o fio é a borda grossa da boca do sino: bronze polido claro, contínuo da base à ponta, com uma luz fraca
    boca = m & (df < 5.4)
    lamina.poe(boca, BRONZE[1], 1.0, 190, 110)                                                  # o sulco atrás do aro
    for lim, cor, esp, luz in ((4.4, POLIDO[0], 1.7, 80), (3.6, POLIDO[1], 1.7, 160), (2.4, POLIDO[3], 1.2, 225)):
        lamina.poe(m & (df < lim), cor, esp, 220, 60, luz)
    lamina.poe(m & (df < 3.2) & (df >= 1.7) & (ruido(66, 2, 5) > .7), POLIDO[2], 1.7, 220, 60, 100)

    frente = Camada()
    cabo(Q, frente, EBANO, 0, 117, esp=2.3, semente=71)
    cinta(Q, frente, FERRO_NEGRO, -3.2, 3.2, 3, 29, 3.1, 160, 130)
    for j in (7, 24):
        frente.poe(Q.ret(-.9, .9, j, j), FERRO_NEGRO[4], 3.7, 180, 90)
        frente.poe(Q.ret(-.9, .9, j + 1, j + 1), FERRO_NEGRO[0], 3.7, 160, 120)
    cinta(Q, frente, FERRO_NEGRO, -3.6, 3.6, 110, 114, 3.3, 160, 130)
    cinta(Q, frente, FERRO_NEGRO, -2.6, 2.6, 116, 117, 2.6, 160, 130)
    # fita violeta desbotada: duas voltas e as pontas caídas do lado da lâmina
    volta = Q.ret(-4.4, 3.4, 31, 35)
    frente.poe(volta, degrade(FITA, .55 + .3 * (Q.J < 32) - .35 * (Q.J > 35) - .05 * Q.Z + (ruido(73, 2, 3) - .5) * .4), 3.2, 0, 220)
    for P, sem in ((([(384, 245), (368, 262), (361, 296), (350, 322), (352, 366), (357, 358), (361, 376), (366, 350), (370, 312), (380, 284), (390, 252)]), 74),
                   (([(386, 250), (380, 292), (370, 328), (372, 352), (377, 344), (382, 330), (391, 280)]), 75)):
        p = Q.poli(P) & (Q.Z < -2.4)
        esq = bordas(p)[2]
        frente.poe(p, degrade(FITA, .4 + .35 * esq + (ruido(sem, 4, 2) - .5) * .5), 1.0 if sem == 74 else .7, 0, 225)

    # sininho na corrente (osso próprio)
    sino = Camada("sino")
    z = -31.0
    topo = 28
    for k, j in enumerate(range(topo, 50, 4)):
        if k % 2 == 0:                                   # elo de frente: aro vazado
            aro = Q.ret(z - 1.6, z + 1.6, j, j + 4) & ~Q.ret(z - .4, z + .4, j + 1, j + 3)
            sino.poe(aro, degrade(BRONZE[1:4], .5 - (Q.Z - z) * .3), .6, 180, 110)
        else:                                            # elo de lado
            sino.poe(Q.ret(z - .6, z + .6, j + 1, j + 3), BRONZE[2], 1.5, 180, 110)
    for j0, j1, meia, tom in ((49, 50, 1.6, .5), (51, 52, 2.6, .75), (53, 56, 3.4, .55), (57, 58, 4.4, .8)):
        p = Q.ret(z - meia, z + meia, j0, j1)
        tp, bs, esq, dr = bordas(p)
        sino.poe(p, degrade(BRONZE, tom + .25 * esq - .3 * dr + .15 * tp), meia * .9, 200, 90)
    sino.poe(Q.ret(z - .9, z + .9, 59, 60), BRONZE[1], 1.0, 180, 110)

    return [lamina, frente, sino], coroa()


PERFIL = ((2, 4.0), (5, 6.0), (7, 8.0), (13, 7.0), (15, 9.4), (19, 8.6), (21, 10.8), (26, 13.0))   # (até s, raio)
OCO = ((9, 0.0), (15, 4.5), (21, 6.5), (26, 9.6))                                                  # (até s, raio do vão)
COROA_BASE = (0.0, 82 - 27.0, 4.5)     # (x, y acima do punho, z) do colar
COROA_GIRO = 45.0                      # o eixo do sino sobe e vai para +z
FALHA = (6, 9, 5, 7, 3)   # quanto falta da boca, de 14 em 14 graus a partir do lado da lâmina
TRINCA = ((8, -1.0), (11, .0), (12, 1.6), (15, 1.0), (16, -.4), (20, .2))


def raio(tabela, s):
    return next((r for ate, r in tabela if s < ate), tabela[-1][1])


def oitava(x, b):
    return np.maximum(np.maximum(np.abs(x), np.abs(b)), (np.abs(x) + np.abs(b)) / 1.42)


def boca_em(x, b):
    """até onde o sino chega nesse ângulo: inteiro atrás, partido irregular do lado de onde a lâmina se soltou"""
    a = math.degrees(math.atan2(abs(x), -b))
    k = int(a // 14)
    falta = FALHA[k] if k < len(FALHA) else 0
    if x < 0 and 1 <= k < len(FALHA): falta = FALHA[k - 1] - 2          # os dois lados não são espelho
    return 26 - max(0, falta)


def retangulos(m):
    m = m.copy()
    for j in range(m.shape[0]):
        for i in range(m.shape[1]):
            if not m[j, i]: continue
            w = 1
            while i + w < m.shape[1] and m[j, i + w]: w += 1
            h_ = 1
            while j + h_ < m.shape[0] and m[j + h_, i:i + w].all(): h_ += 1
            m[j:j + h_, i:i + w] = False
            yield i, j, w, h_


def coroa():
    """o sino partido atrás do cabo, inclinado, a boca para cima e para trás: perfil que abre em degraus, duas faixas,
    aro grosso, seção oitavada, oco, e a boca quebrada do lado de onde a lâmina saiu. A vela fica embaixo"""
    n = 13
    c = np.arange(-n, n) + .5
    bb, xx = np.meshgrid(c, c, indexing="ij")
    fim = np.array([[boca_em(x, b) for x in c] for b in c])
    fatias = []
    for s0 in range(26):
        m = (oitava(xx, bb) <= raio(PERFIL, s0)) & (s0 < fim)
        vao = raio(OCO, s0)
        if vao: m &= oitava(xx, bb) > vao
        if fatias and np.array_equal(fatias[-1][2], m) and s0 not in (5, 7, 13, 15, 21): fatias[-1][1] = s0 + 1
        else: fatias.append([s0, s0 + 1, m])
    caixas = []
    for s0, s1, m in fatias:
        for i, j, w, h_ in retangulos(m):
            o = (i - n, COROA_BASE[1] + s0, COROA_BASE[2] + j - n)
            caixas.append({"o": o, "t": (w, s1 - s0, h_), "rx": -COROA_GIRO, "pivo": COROA_BASE, "pinta": casco(i - n, s0, j - n, w, s1 - s0, h_)})
    # a vela: um toco só, de cera e chama comprida, sob o sino, atrás do colar (ponto redondo ou par leria como olho)
    caixas.append({"o": (-1.3, 82 - 34, 5.2), "t": (2.6, 6, 2.8), "pinta": cera})
    caixas.append({"o": (-.6, 82 - 28, 6.0), "t": (1.2, 3.4, 1.2), "pinta": chama})
    caixas.append({"o": (-1.7, 82 - 35.4, 4.8), "t": (3.4, 1.4, 3.8), "pinta": pires})
    return caixas


def azinhavre(U_, V, semente, quantas, faixa_u, faixa_v):
    """manchas irregulares com um escorrido para baixo (V cresce para baixo)"""
    r = np.random.default_rng(semente)
    borda = (ruido(semente + 1, 2, 2) - .5) * 2.6
    m = np.zeros(U_.shape, bool)
    for _ in range(quantas):
        u0, v0, raio_ = r.uniform(*faixa_u), r.uniform(*faixa_v), r.uniform(1.6, 4.6)
        ju = np.resize(borda, U_.shape)
        m |= np.hypot(U_ - u0, (V - v0) * 1.35) + ju < raio_
        for _ in range(2):
            du, L = r.uniform(-raio_ * .7, raio_ * .7), r.uniform(3, 11)
            m |= (np.abs(U_ - u0 - du) < .8) & (V > v0) & (V < v0 + L)
    return m


def casco(x0, s0, b0, w_, alto, fundo):
    """pintor das faces de uma caixa do sino: cada texel sabe onde está no sino, então as manchas passam de caixa em caixa"""
    x1, s1, b1 = x0 + w_, s0 + alto, b0 + fundo

    def pinta(face, w, altura, rng):
        jj, ii = np.mgrid[0:altura, 0:w] + .5
        topo = face in ("up", "down")
        if face == "west": x, b, s, dentro = np.full(ii.shape, x1 - .5), b0 + ii, s1 - jj, None
        elif face == "east": x, b, s = np.full(ii.shape, x0 + .5), b1 - ii, s1 - jj
        elif face == "north": x, b, s = x0 + ii, np.full(ii.shape, b0 + .5), s1 - jj
        elif face == "south": x, b, s = x1 - ii, np.full(ii.shape, b1 - .5), s1 - jj
        else: x, b, s = x0 + ii, b0 + jj, np.full(ii.shape, s1 - .5 if face == "up" else s0 + .5)
        re = np.array([[raio(PERFIL, v) for v in l] for l in s])
        dentro = (oitava(x, b) < re - 1.4) & (s > 8)
        volta = np.degrees(np.arctan2(x, b))                                       # 0 = costas do sino
        arco = volta / 180 * 26
        chanfro = np.abs(np.abs(x) - np.abs(b)) < re * .38                          # as quatro faces cortadas da oitava
        quina = np.abs(np.abs(np.abs(x) - np.abs(b)) - re * .42) < .7
        liso = np.sin(arco * .55 + s * .21) * .06 + np.sin(arco * .23 - s * .47) * .05
        t = .63 + liso * .6 - .1 * chanfro + .06 * quina
        cor = degrade(BRONZE, t)
        luz = np.zeros(ii.shape)
        verde = azinhavre(arco, 26 - s, 83, 8, (-26, 26), (6, 20))
        cor[verde] = degrade(VERDETE, .55 - .2 * chanfro + .2 * quina + liso * 2)[verde]
        for a, z in ((5, 7), (13, 15)):                                             # faixas em relevo
            f = (s >= a) & (s < z)
            cor[f & (s >= z - 1)] = BRONZE[5]
            cor[f & (s < z - 1)] = BRONZE[2]
            cor[(s >= a - 1) & (s < a)] = BRONZE[1]
        aro = s >= 21
        cor[aro] = degrade(POLIDO, .62 - .22 * chanfro + .12 * quina + liso)[aro]
        cor[aro & (s >= 25)] = POLIDO[3]
        cor[(s >= 20) & (s < 21)] = BRONZE[1]
        luz[aro] = 45
        luz[aro & (s >= 25)] = 110
        if face in ("west", "east"):                                                # a trinca acesa pela vela
            bt = np.interp(s, [p[0] for p in TRINCA], [p[1] for p in TRINCA])
            lado = (s >= TRINCA[0][0]) & (s < TRINCA[-1][0])  & (np.abs(x) > 4) & ~dentro
            fio = lado & (np.abs(b - bt) < .72)
            cor[lado & (b - bt >= .72) & (b - bt < 1.5)] = BRONZE[1]
            cor[fio] = (226, 132, 52)
            cor[fio & (s > 11) & (s < 17)] = (255, 184, 92)
            luz[fio] = 200
            luz[fio & (s > 11) & (s < 17)] = 240
        if topo:                                                                    # a borda: aro polido atrás, metal partido na falha
            a_ = np.degrees(np.arctan2(np.abs(x), -b))
            fim_ = (s > 14) & (face == "up")
            partida = fim_ & (a_ < 14 * len(FALHA)) & ~((s >= 25))
            cor[fim_ & ~partida] = POLIDO[3]
            luz[fim_ & ~partida] = 110
            cor[partida] = degrade(BRONZE[3:6], (np.floor(x * .7 + b * 1.3) % 3) / 2)[partida]
        cor[dentro] = degrade(tinta("140d08 1f150c 2d1f10 402c14"), np.clip((s - 9) / 17, 0, 1))[dentro]     # o oco escuro
        quente = dentro & (s < 13)
        cor[quente] = (74, 44, 18)
        luz[dentro] = 0
        luz[quente] = 35
        return cor, luz
    return pinta


def cera(face, w, altura, rng):
    cor = np.array([[CERA[2 if x == 0 else 1 if x < w - 1 else 0] for x in range(w)] for _ in range(altura)])
    if face == "up": cor[:] = CERA[2]
    return cor, np.full((altura, w), 70.0)


def chama(face, w, altura, rng):
    T = np.array([(255, 246, 200), (255, 196, 92), (226, 122, 44)], float)
    cor = np.array([[T[2 if y == 0 else 1 if y < altura - 1 else 0]] * w for y in range(altura)])
    return cor, np.full((altura, w), 200.0)


def pires(face, w, altura, rng):
    cor = np.array([[FERRO_NEGRO[3 if y == 0 else 2]] * w for y in range(altura)])
    return cor, np.zeros((altura, w))


# ------------------------------------------------------------------ montagem
def _comum(n):
    def faz():
        lam, fio, gua = paleta(n)
        m, a = MATERIAIS[n]
        return comum(n, lam, fio, gua, m, a)
    return faz


MATERIAIS = {"madeira": (0, 225), "pedra": (0, 205), "cobre": (150, 115), "ferro": (150, 110), "ouro": (200, 80), "diamante": (60, 50), "netherite": (130, 110)}
FOICES = {**{f"foice_{n}": _comum(n) for n in MATERIAIS}, "colheita_estrelas": colheita, "ultimo_sineiro": sineiro}
LENDARIAS = ("colheita_estrelas", "ultimo_sineiro")
# ossos que se mexem: pivô (x, y acima do punho, z) em pixels de arte
OSSOS = {"estrela": (0, PUNHO_LINHA - (182 - 83) / 5.3, 0), "sino": (0, PUNHO_LINHA - 28, -31)}
BALANCO = {
    "colheita_estrelas": {"estrela": {"position": [0, "math.sin(query.life_time * 100.0) * 0.4", 0], "rotation": ["math.sin(query.life_time * 55.0) * 9.0", 0, 0]}},
    "ultimo_sineiro": {"sino": {"rotation": ["math.sin(query.life_time * 130.0) * 7.0 + math.sin(query.life_time * 47.0) * 3.0", 0, "math.sin(query.life_time * 90.0) * 3.0"]}},
}


def pecas(nome):
    return FOICES[nome]()


def retrato(camadas, soltas, gordo=False):
    """vista de frente (de -x), em pixels de arte, tirada das próprias peças; `gordo` engrossa o cabo para o ícone"""
    O = np.zeros((ALTO, LARGO, 4), np.uint8)
    itens = []
    for c in camadas:
        for e in np.unique(c.esp[c.esp > 0]):
            itens.append((e, c.esp == e, c.cor))
    for b in soltas:                       # caixas: projeta a face east/west no plano (z, linha)
        a = math.radians(b.get("rx", 0))
        (x, y, z), (ex, ey, ez), p = b["o"], b["t"], b.get("pivo", (0, 0, 0))
        jj, ii = np.mgrid[0:ALTO, 0:LARGO]
        zz, yy = ii + ZMIN - p[2], PUNHO_LINHA + .5 - jj - .5 - p[1]
        z0, y0 = zz * math.cos(a) + yy * math.sin(a) + p[2], -zz * math.sin(a) + yy * math.cos(a) + p[1]     # desfaz o giro
        m = (z0 >= z) & (z0 <= z + ez) & (y0 >= y) & (y0 <= y + ey)
        cor, _ = b["pinta"]("west", max(1, round(ez)), max(1, round(ey)), None)
        iu = np.clip((z0 - z).astype(int), 0, cor.shape[1] - 1)
        iv = np.clip((y + ey - y0).astype(int), 0, cor.shape[0] - 1)
        itens.append((abs(x) + ex if x >= 0 else max(x + ex, -x), m, cor[iv, iu]))
    for _, m, cor in sorted(itens, key=lambda t: t[0]):
        O[m, :3] = np.clip(cor[m], 0, 255)
        O[m, 3] = 255
    if gordo:
        for dz in (-2, -1, 1, 2):      # cabo mais largo só no ícone, para não virar um fio
            zc = np.arange(LARGO) + ZMIN
            col = np.where(np.abs(zc) <= 2)[0]
            for i in col:
                k = i + dz
                m = (O[:, k, 3] == 0) & (O[:, i, 3] > 0) & (np.arange(ALTO) > 32)
                O[m, k] = O[m, i]
    return O


def icone(nome, F):
    """a arma em diagonal, como as outras; a cobertura mínima menor segura o fio e a corrente"""
    ys, xs = np.where(F[..., 3] > 0)
    F = F[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    g = Image.fromarray(F).resize((F.shape[1] * 6, F.shape[0] * 6), 0).rotate(-45, Image.NEAREST, expand=True)
    g = g.crop(g.getbbox())
    lado = max(g.size)
    s = Image.new("RGBA", (lado, lado))
    s.paste(g, ((lado - g.width) // 2, (lado - g.height) // 2))
    P = np.asarray(s).astype(float)
    k = lado / 32
    ic = np.zeros((32, 32, 4), np.uint8)
    for y in range(32):
        for x in range(32):
            b = P[int(y * k):int((y + 1) * k), int(x * k):int((x + 1) * k)].reshape(-1, 4)
            v = b[b[:, 3] > 0]
            if len(v) > .34 * len(b):
                q = v[:, :3]
                claro = q[q.mean(1) >= np.percentile(q.mean(1), 55)]     # a mediana da metade clara segura o fio
                ic[y, x] = [*np.median(claro, 0), 255]
    return Image.fromarray(ic)


def paleta(n):
    """(lâmina, fio, guarda) do material: as mesmas do modelo"""
    if n == "ferro":
        return FERRO[0], FERRO[1], h("4a4c50 5f6266 76797d 8f9396")
    lam, gua = M[n]
    return lam[:-1], h("857580 a596a0") if n == "netherite" else lam[-2:], gua


# contornos em pixels do ícone: o dorso sobe do colar, cruza o alto e despenca até a ponta; o fio volta por dentro
ICONE_DORSO = [(25.5, 5.5), (21, 2.4), (15, 1.4), (9.5, 2.8), (5.2, 6.2), (2.6, 10.5), (1.5, 15), (1.5, 20.5)]
ICONE_FIO = [(1.5, 20.5), (3.8, 15.5), (6, 12), (9, 9.6), (13.5, 8.2), (18, 8.6), (22.5, 10.8)]


def icone_comum(n):
    lam, fio, gua = paleta(n)
    lam, fio, gua = tinta_de(lam), tinta_de(fio), tinta_de(gua)
    mad, cou = tinta_de(GASTA), tinta_de(COURO)
    ic = np.zeros((32, 32, 4), np.uint8)

    def poe(x, y, c):
        if 0 <= x < 32 and 0 <= y < 32: ic[y, x] = [*(int(v) for v in c), 255]

    def dist(px, py, L):
        d = 99.0
        for a, b in zip(L, L[1:]):
            a, v = np.array(a, float), np.subtract(b, a)
            t = np.clip(np.dot((px - a[0], py - a[1]), v) / np.dot(v, v), 0, 1)
            d = min(d, float(np.hypot(*(np.array((px, py)) - a - t * v))))
        return d

    # cabo fino de 2 px em diagonal, com o couro no meio de baixo
    for k in range(24):
        x, y = 4 + k, 29 - k
        couro = 4 <= k <= 10
        claro, escuro = (cou[2 if k % 3 else 3], cou[0]) if couro else (mad[3 + (k % 7 == 0)], mad[1])
        poe(x, y, claro); poe(x + 1, y, escuro)
    poe(3, 30, gua[0]); poe(4, 30, gua[1]); poe(3, 29, gua[1])
    P = ICONE_DORSO + ICONE_FIO[1:]
    for y in range(32):
        for x in range(32):
            px, py = x + .5, y + .5
            dentro = False
            for (ax, ay), (bx, by) in zip(P, P[1:] + P[:1]):
                if (ay > py) != (by > py) and px < ax + (py - ay) * (bx - ax) / (by - ay): dentro = not dentro
            df, dd = dist(px, py, ICONE_FIO), dist(px, py, ICONE_DORSO)
            if not dentro: continue
            if df < 1.25: c = fio[-1 if (x + y) % 5 else 0]
            elif dd < 1.0: c = lam[0]
            elif df < 2.4: c = lam[min(3, len(lam) - 1)]
            else: c = lam[1 if n != "netherite" else 2]
            poe(x, y, c)
    # colar com rebite e a ponta curtinha do outro lado
    for x, y, c in ((24, 6, gua[3]), (25, 6, gua[2]), (26, 6, gua[1]), (23, 7, gua[3]), (24, 7, fio[-1]), (25, 7, gua[1]), (26, 7, gua[0]),
                    (23, 8, gua[2]), (24, 8, gua[1]), (25, 8, gua[0]), (24, 9, gua[0]), (25, 5, gua[2]), (26, 5, gua[2]),
                    (27, 6, gua[2]), (28, 6, gua[1]), (27, 7, gua[0]), (22, 9, gua[2]), (23, 9, gua[1])):
        poe(x, y, c)
    return Image.fromarray(ic)


def icone_sineiro():
    """a silhueta das foices com o que é do Sineiro: fio grosso de bronze polido, azinhavre, a coroa do sino aberta
    atrás do cabo, o sininho na corrente sob a lâmina, a fita violeta e o cabo de ébano"""
    ic = np.array(icone_comum("ferro"))
    br, po, vd, eb, fi = (tinta_de(c) for c in (BRONZE, POLIDO, VERDETE, EBANO, FITA))
    ic[:] = 0

    def poe(x, y, c):
        if 0 <= x < 32 and 0 <= y < 32: ic[y, x] = [*(int(v) for v in c), 255]

    def dentro(px, py, P):
        d = False
        for (ax, ay), (bx, by) in zip(P, P[1:] + P[:1]):
            if (ay > py) != (by > py) and px < ax + (py - ay) * (bx - ax) / (by - ay): d = not d
        return d

    def dist(px, py, L):
        d = 99.0
        for a, b in zip(L, L[1:]):
            a, v = np.array(a, float), np.subtract(b, a)
            t = np.clip(np.dot((px - a[0], py - a[1]), v) / np.dot(v, v), 0, 1)
            d = min(d, float(np.hypot(*(np.array((px, py)) - a - t * v))))
        return d

    for k in range(21):                                   # cabo
        poe(4 + k, 29 - k, eb[3]); poe(5 + k, 29 - k, eb[1])
    poe(3, 30, br[1]); poe(4, 30, br[2]); poe(3, 29, br[2])
    lam = ICONE_DORSO + ICONE_FIO[1:]
    for y in range(32):
        for x in range(32):
            px, py = x + .5, y + .5
            if not dentro(px, py, lam): continue
            df, dd = dist(px, py, ICONE_FIO), dist(px, py, ICONE_DORSO)
            c = br[3]
            if df < 1.15: c = po[3]
            elif df < 2.2: c = po[1]
            elif df < 3.0: c = br[1]
            elif dd < 1.0: c = br[4]
            elif (x * 3 + y * 5) % 17 < 5 or (x in (9, 10, 17) and y < 8): c = vd[2 if (x + y) % 3 else 1]
            poe(x, y, c)
    for x, y in ((12, 2), (12, 3), (13, 4), (4, 9), (5, 10)):      # o caco rachado
        ic[y, x] = 0 if y < 3 or x < 5 else [*(int(v) for v in br[0]), 255]
    # a coroa: estreita junto do cabo, abrindo para a boca, para cima e para fora
    coroa_ = [(23.5, 7), (26, 5.2), (27, 2.5), (28.5, 1), (31.8, 4.8), (30.5, 6), (29.5, 8.5), (27, 10.5)]
    for y in range(32):
        for x in range(32):
            px, py = x + .5, y + .5
            if not dentro(px, py, coroa_): continue
            longe = (px - 24) * .72 - (py - 9) * .7             # quanto se andou do colar para a boca
            c = po[3] if longe > 7.6 else po[1] if longe > 6.3 else br[1] if longe > 5.3 else po[0] if 2.4 < longe <= 3.5 else br[3] if (px - 24) * .7 + (py - 9) * .72 < 3 else br[2]
            poe(x, y, c)
    for x, y, c in ((29, 3, br[0]), (30, 4, br[0]), (27, 6, (255, 184, 92)), (27, 7, (226, 132, 52)), (23, 8, (70, 70, 82)), (24, 8, (45, 45, 54)),
                    (22, 9, (70, 70, 82)), (23, 9, (45, 45, 54)), (24, 7, (90, 90, 104)),
                    (21, 12, fi[3]), (22, 12, fi[2]), (20, 11, fi[2]), (21, 11, fi[3]), (22, 13, fi[1]), (21, 14, fi[2]), (21, 15, fi[1]), (21, 16, fi[0]),
                    (9, 11, br[4]), (9, 13, br[3]), (9, 14, br[4]), (9, 12, br[1]),
                    (8, 15, po[2]), (9, 15, po[3]), (10, 15, po[1]), (8, 16, po[1]), (9, 16, br[4]), (10, 16, br[2]),
                    (7, 17, po[2]), (8, 17, po[3]), (9, 17, po[1]), (10, 17, br[4]), (11, 17, br[2])):
        poe(x, y, c)
    return Image.fromarray(ic)


class Atlas:
    def __init__(self):
        self.cor = np.zeros((TAMANHO, TAMANHO, 4), np.uint8)
        self.mer = np.zeros((TAMANHO, TAMANHO, 3), np.uint8)
        self.glow = np.zeros_like(self.cor)
        self.x = self.y = self.alto = 0

    def poe(self, cor, alfa, metal, aspero, luz):
        h_, w = alfa.shape
        if self.x + w > TAMANHO:
            self.x, self.y, self.alto = 0, self.y + self.alto + 1, 0
        assert self.y + h_ <= TAMANHO, "atlas cheio"
        s = np.s_[self.y:self.y + h_, self.x:self.x + w]
        rgb = np.clip(cor, 0, 255)
        self.cor[s][..., :3], self.cor[s][..., 3] = rgb, np.where(alfa, 255, 0)
        self.mer[s][..., 0] = np.where(alfa, metal, 0)
        self.mer[s][..., 1] = np.where(alfa, luz * 0.9, 0)
        self.mer[s][..., 2] = np.where(alfa, aspero, 0)
        self.glow[s][..., :3] = np.where((alfa & (luz > 0))[..., None], rgb, 0)
        self.glow[s][..., 3] = np.where(alfa, luz, 0)
        uv = [self.x, self.y]
        self.x += w + 1
        self.alto = max(self.alto, h_)
        return uv


def _modelo(G, nome, A):
    camadas, soltas = pecas(nome)
    PUNHO, RP = G["PUNHO"], G["RP"]
    at = Atlas()
    r = lambda v: round(float(v), 4)
    ossos = {None: []}
    tudo = []
    for c in camadas:
        ys, xs = np.where(c.esp > 0)
        y0, x0 = ys.min(), xs.min()
        rec = np.s_[y0:ys.max() + 1, x0:xs.max() + 1]
        cor, alfa, metal, asp, luz, esp = c.cor[rec], c.esp[rec] > 0, c.metal[rec], c.aspero[rec], c.luz[rec], c.esp[rec]
        hh, w = alfa.shape
        uvF = at.poe(cor, alfa, metal, asp, luz)
        uvC = at.poe(cor[:, ::-1], alfa[:, ::-1], metal[:, ::-1], asp[:, ::-1], luz[:, ::-1])
        uvE = at.poe(cor * .72, alfa, metal, asp, luz)     # quinas: um tom abaixo
        uvT = at.poe(cor * 1.1, alfa, metal, asp, luz)
        S = np.dstack([np.zeros(alfa.shape + (3,)), alfa * 255])
        for i, j, cw, ch, e in G["caixas"](S, lambda S, j, i: float(esp[j, i])):
            z0 = (x0 + i + ZMIN - .5) * U
            yt = (PUNHO_LINHA + .5 - (y0 + j)) * U
            q = lambda uv, a, b, ta, tb: {"uv": [uv[0] + a, uv[1] + b], "uv_size": [ta, tb]}
            ossos.setdefault(c.osso, []).append({"origin": [r(PUNHO[0] - e * U), r(PUNHO[1] + yt - ch * U), r(PUNHO[2] + z0)], "size": [r(2 * e * U), r(ch * U), r(cw * U)], "uv": {
                "west": q(uvF, i, j, cw, ch), "east": q(uvC, w - i - cw, j, cw, ch),
                "north": q(uvE, i, j, 1, ch), "south": q(uvE, i + cw - 1, j, 1, ch),
                "up": q(uvT, i, j, 1, 1), "down": q(uvE, i, j + ch - 1, 1, 1)}})
    for b in soltas:
        (x, y, z), (ex, ey, ez) = b["o"], b["t"]
        uv = {}
        for face, (w, hh) in {"west": (ez, ey), "east": (ez, ey), "north": (ex, ey), "south": (ex, ey), "up": (ex, ez), "down": (ex, ez)}.items():
            w, hh = max(1, round(w)), max(1, round(hh))
            cor, luz = b["pinta"](face, w, hh, None)
            if face == "down": cor = cor * .7
            fosco = b["pinta"] is cera
            p = at.poe(cor, np.ones((hh, w), bool), 0 if fosco else 180, 210 if fosco else 100, luz)
            uv[face] = {"uv": p, "uv_size": [w, hh]}
        o = {"origin": [r(PUNHO[0] + x * U), r(PUNHO[1] + y * U), r(PUNHO[2] + z * U)], "size": [r(ex * U), r(ey * U), r(ez * U)], "uv": uv}
        if b.get("rx"):
            o["pivot"] = [r(PUNHO[k] + b["pivo"][k] * U) for k in range(3)]
            o["rotation"] = [b["rx"], 0, 0]
        ossos.setdefault(b.get("osso"), []).append(o)
    soltos = [{"name": o, "parent": "arma", "pivot": [r(PUNHO[k] + OSSOS[o][k] * U) for k in range(3)], "cubes": v} for o, v in ossos.items() if o]
    G["grava_geo"](nome, ossos[None], TAMANHO, TAMANHO, soltos)
    T = RP / "textures/entity/armas"
    T.mkdir(parents=True, exist_ok=True)
    Image.fromarray(at.cor).save(T / f"{nome}.png")
    Image.fromarray(at.mer).save(T / f"{nome}_mer.png")
    G["grava"](T / f"{nome}.texture_set.json", {"format_version": "1.16.100", "minecraft:texture_set": {"color": nome, "metalness_emissive_roughness": f"{nome}_mer"}})
    G["fim"](nome, A, at.glow if nome in LENDARIAS else None, retrato(camadas, soltas))
    if nome in BALANCO:
        anim = f"animation.fendas_foice.{nome}"
        G["grava"](RP / f"animations/fendas_foice_{nome}.animation.json", {"format_version": "1.8.0", "animations": {anim: {"loop": True, "bones": BALANCO[nome]}}})
        ap = RP / f"attachables/{nome}.json"
        a = json.loads(ap.read_text())
        d = a["minecraft:attachable"]["description"]
        d["animations"]["balanco"] = anim
        d["scripts"]["animate"].append("balanco")
        G["grava"](ap, a)
    print(nome, sum(len(v) for v in ossos.values()), "caixas")


def liga(G):
    """G = globals() de gen_armas: registra as nove foices e desvia `modelo` só para elas"""
    for nome in FOICES:
        metal, asp = MATERIAIS.get(nome.removeprefix("foice_"), (150, 100))
        G["ARMAS"][nome] = {"item": f"fendas:{nome}", "icone": nome, "metal": metal, "aspereza": asp, "punho": PUNHO_LINHA, "ponta": PONTA,
                            "primeira": "foice", "foice": True, **({"brilha": True} if nome in LENDARIAS else {}),
                            "icone_img": icone_sineiro if nome == "ultimo_sineiro" else (lambda n=nome: icone(n, retrato(*pecas(n), gordo=True))) if nome in LENDARIAS else (lambda n=nome: icone_comum(n.removeprefix("foice_")))}
    antes = G["modelo"]

    def modelo(nome, A):
        return _modelo(G, nome, A) if A.get("foice") else antes(nome, A)

    G["modelo"] = modelo
