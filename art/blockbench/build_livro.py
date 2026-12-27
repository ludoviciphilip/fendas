#!/usr/bin/env python3
"""Livro Faminto (fendas:livro_faminto). Frente (boca) = -Z, +X = direita da criatura, pivô no centro de baixo.

Alvo: desenho "livro1". Clipes: idle, surge, voa, morde, fecha, estoura, some (fendas:estado 0..6). A gula
(fendas:gula 0..8) é um clipe em molang escrito por addon/scripts/livro_rp.py.
O repouso da geometria é a boca entreaberta do desenho (rotação dos ossos `cima` e `baixo`); os clipes somam.
Rodar: (ulimit -S -v 3000000; /usr/bin/python3 art/blockbench/build_livro.py)
"""
import json
import math
import sys
import uuid

sys.dont_write_bytecode = True
import build_dis_desbotados as D
from build_dis_desbotados import FACES, data_url, hexc
from PIL import Image

HERE = D.HERE
STEM = "livro_faminto"
SIZE = 128
FPS = 24
TAU = 2 * math.pi
S = math.sin
CLIPES = ("idle", "surge", "voa", "morde", "fecha", "estoura", "some")
DUR = {"idle": 3.0, "surge": .6, "voa": 1.2, "morde": .4, "fecha": .8, "estoura": .4, "some": .6}
LACO = {"idle", "voa"}
A0, B0 = 6.0, 11.0  # abertura de repouso da capa de cima e da de baixo (graus)
ASA_SW, ASA_DEITA = 22.0, 28.0  # asas varridas para trás e deitadas (aparecem de cima)

# ================================================================ paleta
CAPA = ["1a0e20", "2e1c36", "3e2546", "4b2e54", "634775"]       # fio, sombra, meio, luz, moldura
FOLHA = ["6e5c48", "9a876a", "b8a27f", "d2c09c"]
DENTE = ["67696c", "929496", "b4b5b7", "d2d3d4"]
VINHO = ["1c0612", "2e0b1c", "44112a", "5a1a36"]
LINGUA = ["5a1218", "7d1b20", "a42a2a", "c73a3a"]
ASA = ["1e1024", "321c3a", "4a2c50", "65415f"]
OLHO = ["2a1430", "9a728e", "dcc8d2", "f2e8ee", "130d16", "c8a0bc"]  # borda, anel, branco, luz, pupila, íris
CINZA = ["6f6d70", "a6a5a8", "c9c7c8", "dddbdc"]


def c(pal, i):
    return hexc(pal[i])


class Tinta:
    """um texel: face, coordenadas na face, ponto no modelo e nome da caixa."""
    def __init__(self, f, u, v, W, H, p, nome, frm, to):
        self.f, self.u, self.v, self.W, self.H, self.p, self.nome, self.frm, self.to = f, u, v, W, H, p, nome, frm, to


def borda(t):
    return t.u == 0 or t.v == 0 or t.u == t.W - 1 or t.v == t.H - 1


def capa(t):
    """capa roxa: contorno de 1 px, moldura clara recuada com os cantos cortados (como no desenho)."""
    f, u, v, W, H = t.f, t.u, t.v, t.W, t.H
    x, y, z = t.p
    if f in ("up", "down"):
        externo = (f == "up") == (t.nome == "capa_c")
        if borda(t):
            return c(CAPA, 1)
        if not externo:
            return c(CAPA, 1 if u in (1, W - 2) or v in (1, H - 2) else 2)
        du, dv = min(u, W - 1 - u), min(v, H - 1 - v)
        m = min(du, dv)
        if m == 3 and not (du == 3 and dv == 3):
            return c(CAPA, 4)
        if du == 4 and dv == 4:
            return c(CAPA, 4)
        return c(CAPA, 3 if m > 3 else 2)
    if v == H - 1:
        return c(CAPA, 0)
    if v == 0:
        return c(CAPA, 3)
    if u == 0 or u == W - 1:
        return c(CAPA, 1)
    return c(CAPA, 2 if f == "north" else 1)


def lombada(t):
    f, u, v, W, H = t.f, t.u, t.v, t.W, t.H
    x, y, z = t.p
    if f == "north":  # o fundo da boca: goela escura dentro da moldura da capa
        ax = abs(x)
        if ax > 5.9:
            return c(CAPA, 1 if ax < 6.45 else 2)
        if ax < 3.0 and 3.4 < y < 7.2:
            return c(VINHO, 0)
        return c(VINHO, 1 if ax < 4.6 else 2)
    if f == "up":
        return c(CAPA, 3 if not borda(t) else 1)
    if f == "down" or v == H - 1:
        return c(CAPA, 0)
    if u == 0 or u == W - 1:
        return c(CAPA, 1)
    if f == "south":
        du = min(u, W - 1 - u)
        if du == 3:
            return c(CAPA, 1)
        if du == 4:
            return c(CAPA, 3)
        return c(CAPA, 2)
    return c(CAPA, 3 if v == 0 else 1 if u in (1, W - 2) else 2)


def folhas(t):
    """bloco de páginas: riscas nas bordas; do lado da boca é a gengiva bege em volta do vinho."""
    f, u, v, W, H = t.f, t.u, t.v, t.W, t.H
    x, y, z = t.p
    boca = "down" if t.nome == "folhas_c" else "up"
    if f == boca:
        ax = abs(x)
        frente = z - t.frm[2]
        if ax > 5.0 or frente < 1.0:
            return c(FOLHA, 1 if (ax > 5.5 or frente < .5) else 2)
        if ax > 4.5 or frente < 1.5:
            return c(VINHO, 0)
        if z > 3.0:
            return c(VINHO, 1)
        return c(VINHO, 3 if ax < 2.2 else 2)
    if f in ("up", "down"):
        return c(FOLHA, 1)
    if u == 0 or u == W - 1:
        return c(FOLHA, 1)
    if v == H - 1:
        return c(FOLHA, 1)
    lado = f in ("east", "west")
    return c(FOLHA, 3 if v == 0 or lado and v % 3 == 1 else 2)


def dente(t):
    f, u, v, W, H = t.f, t.u, t.v, t.W, t.H
    x, y, z = t.p
    cima = t.nome.startswith("dc")
    ponta = v == (H - 1 if cima else 0)
    raiz = v == (0 if cima else H - 1)
    if f in ("up", "down"):
        return c(DENTE, 3 if (f == "down") == cima else 1)
    if raiz:
        return c(DENTE, 0)
    if ponta:
        return c(DENTE, 3)
    claro = f == "north"
    if u == W - 1 and W > 1:
        return c(DENTE, 1 if claro else 0)
    return c(DENTE, 2 if claro else 1)


def lingua(t):
    f, u, v, W, H = t.f, t.u, t.v, t.W, t.H
    x, y, z = t.p
    if t.nome == "lingua4" and z < t.frm[2] + 1.3 and abs(x) < .55:
        return None  # ponta rasgada
    if t.nome == "lingua4" and z < t.frm[2] + .5 and x > 1.0:
        return None
    if f in ("up", "down"):
        base = 0 if f == "down" else 0
        if abs(x) > .95:
            return c(LINGUA, 1 + base)
        if abs(x) < .3:
            return c(LINGUA, 2)
        return c(LINGUA, 3 if (f == "up" and x > 0) else 2)
    if f in ("north", "south"):
        return c(LINGUA, 1)
    return c(LINGUA, 0 if v == H - 1 else 1)


# meia-altura da lente do olho em cada x
def lente(x, z, folga=0.0):
    a, b, cz = 3.9 + folga, 2.55 + folga, -1.4
    if abs(x) >= a:
        return False
    return abs(z - cz) <= b * (1 - (abs(x) / a) ** 2) ** .75 + .15


def olho(t):
    if t.f != "up":
        return None
    x, y, z = t.p
    if not lente(x, z):
        return None
    passo = .5
    vizinhos = [lente(x + dx, z + dz) for dx, dz in ((passo, 0), (-passo, 0), (0, passo), (0, -passo))]
    if not all(vizinhos):
        return c(OLHO, 0)
    d = (abs(x) / 2.3) ** 2 + (abs(z + 1.4) / 1.9) ** 2
    if d < 1.0:  # só a íris acende
        return (c(OLHO, 5), True)
    if not all(lente(x + dx, z + dz) for dx, dz in ((1.0, 0), (-1.0, 0), (0, 1.0), (0, -1.0))):
        return c(OLHO, 1)
    return c(OLHO, 3 if z > -1.4 else 2)


def pupila(t):
    x, y, z = t.p
    if t.f == "up":
        if abs(x) > .75 and abs(z + 1.4) > .7:
            return None
        if .2 < x < .75 and -1.0 < z < -.45:  # o reflexo
            return (c(OLHO, 3), True)
        return c(OLHO, 4)
    return c(OLHO, 4)


def palpebra(t):
    x, y, z = t.p
    dentro = "north" if t.nome == "palp_tras" else "south"
    if t.f == dentro:
        return c(CAPA, 0) if abs(x) < 3.9 else None
    if t.f != "up":
        return None
    if abs(x) > 3.9 and abs(z + 1.4) > 1.2:
        return None
    fim = t.frm[2] if t.nome == "palp_tras" else t.to[2]
    if abs(z - fim) < .5 and abs(x) < 3.9:
        return c(CAPA, 0)
    if lente(x, z) and not lente(x, z, -.55):
        return c(CAPA, 1)
    return c(CAPA, 3)


# altura da barra rasgada da asa, por coluna de meio pixel a partir do ombro
ASA_BAIXO = (5.0, 4.6, 3.9, 3.9, 4.9, 5.6, 5.0, 4.2, 4.2, 5.4, 6.2, 5.6, 5.6, 6.8)


def membrana(t):
    if t.f not in ("north", "south"):
        return None
    x, y, z = t.p
    d = abs(x) - 6.8
    k = max(0, min(len(ASA_BAIXO) - 1, int(d * 2)))
    baixo = ASA_BAIXO[k]
    if y < baixo:
        return None
    if y < baixo + .5:
        return c(ASA, 0)
    # duas varetas que descem do braço até as pontas
    for x0, x1, yb in ((1.0, 1.4, 4.1), (2.6, 4.1, 4.4)):
        h = (8.0 - y) / (8.0 - yb)
        if abs(d - (x0 + (x1 - x0) * h)) < .3:
            return c(ASA, 1)
    return c(ASA, 3 if y > 6.9 else 2)


def osso(t):
    if t.f == "up":
        return c(ASA, 2)
    if t.f == "down" or t.v == t.H - 1:
        return c(ASA, 0)
    return c(ASA, 1)


def nervura(t):
    if t.f == "up":
        return c(CAPA, 4)
    if t.f == "down" or t.v == t.H - 1:
        return c(CAPA, 0)
    if t.u == 0 or t.u == t.W - 1:
        return c(CAPA, 1)
    return c(CAPA, 4 if t.v == 0 else 3)


def correia(t):
    if t.f == "up":
        return c(CAPA, 3)
    if borda(t):
        return c(CAPA, 0)
    return c(CAPA, 3 if t.u == 1 else 2)


def fivela(t):
    x, y, z = t.p
    if t.f == "south":
        if abs(x) < .55 and abs(y - 5.4) < .55:
            return c(VINHO, 3)
        if t.v == t.H - 1 or t.u == t.W - 1:
            return c(DENTE, 0)
        return c(DENTE, 3 if t.v == 0 or t.u == 0 else 2)
    return c(DENTE, 1 if t.f == "up" else 0)


def recheio(t):
    """o miolo de quando fecha: camadas de páginas."""
    if t.f in ("up", "down"):
        return c(FOLHA, 1)
    if t.u == 0 or t.u == t.W - 1:
        return c(FOLHA, 1)
    return c(FOLHA, (3, 2, 0, 3, 3, 1)[t.v % 6] if t.v < t.H - 1 else 0)


def cinta(t):
    if t.f == "up":
        return c(CAPA, 3)
    if t.f == "down" or t.v == t.H - 1:
        return c(CAPA, 0)
    return c(CAPA, 3 if t.v == 0 else 2)


def folha(pal):
    def p(t):
        f, u, v, W, H = t.f, t.u, t.v, t.W, t.H
        if f not in ("up", "down"):
            return c(pal, 1)
        if (u == W - 1 and v % 3 == 1) or (u >= W - 2 and v == 0):
            return None  # borda rasgada e canto dobrado
        if u == 0 or v == 0 or u == W - 1 or v == H - 1:
            return c(pal, 1)
        if v in (2, 4, 6) and 1 < u < W - (2 if v != 4 else 4):
            return c(pal, 0)
        return c(pal, 3)
    return p


# ================================================================ modelo
PIVO_Z = 5.8


def montado():
    m = D.Model(STEM)
    m.bone("root", None, (0, 0, 0))
    m.bone("corpo", "root", (0, 5.3, 0))
    m.bone("lombada", "corpo", (0, 5.3, 6.7))
    m.bone("cima", "corpo", (0, 9.6, PIVO_Z), rest=(A0, 0, 0))
    m.bone("baixo", "corpo", (0, 1.2, PIVO_Z), rest=(-B0, 0, 0))
    m.bone("folhas_c", "cima", (0, 8.0, 0))
    m.bone("folhas_b", "baixo", (0, 2.5, 0))
    m.bone("miolo", "corpo", (0, 5.25, 6.6))
    m.bone("palp_tras", "cima", (0, 10.3, 1.3))
    m.bone("palp_frente", "cima", (0, 10.3, -4.1))
    m.bone("pupila", "cima", (0, 10.9, -1.4))
    m.bone("lingua1", "baixo", (0, 3.15, 4.4))
    m.bone("lingua2", "lingua1", (0, 3.35, -1.0))
    m.bone("lingua3", "lingua2", (0, 3.35, -8.3), rest=(-90 + B0, 0, 0))
    m.bone("lingua4", "lingua3", (0, 3.35, -11.8))
    for s, n in ((1, "r"), (-1, "l")):
        m.bone("asa_" + n, "corpo", (s * 6.8, 7.6, 7.2), rest=(-ASA_DEITA, -s * ASA_SW, 0))

    def b(bone, nome, x0, x1, y0, y1, z0, z1, paint, ppu=2):
        m.box(bone, nome, (x0, y0, z0), (x1, y1, z1), paint)
        m.cubes[-1]["ppu"] = ppu

    # ---------------- lombada, com nervuras e fecho (as costas não são um quadrado liso)
    b("lombada", "lombada", -6.95, 6.95, .05, 10.75, 5.5, 8.0, lombada)
    b("corpo", "nervura_baixo", -7.25, 7.25, 1.5, 2.7, 6.6, 8.55, nervura)
    b("corpo", "nervura_alto", -7.25, 7.25, 8.2, 9.4, 6.6, 8.55, nervura)
    b("corpo", "correia", -1.5, 1.5, 3.4, 7.5, 7.9, 8.45, correia)
    b("corpo", "fivela", -1.15, 1.15, 4.3, 6.5, 8.35, 8.95, fivela)
    # ---------------- capas e blocos de páginas
    b("cima", "capa_c", -7.0, 7.0, 9.0, 10.8, -8.0, 5.6, capa)
    b("folhas_c", "folhas_c", -6.0, 6.0, 7.45, 9.05, -7.0, 5.55, folhas)
    b("baixo", "capa_b", -7.0, 7.0, 0.0, 1.55, -8.0, 5.6, capa)
    b("folhas_b", "folhas_b", -6.0, 6.0, 1.5, 3.05, -7.0, 5.55, folhas)
    # ---------------- dentes: pontas desencontradas, nunca mais compridos que o vão fechado (3,3)
    k = [0]

    def d(bone, cx, cz, alto, larg=1.2):
        k[0] += 1
        cima = bone == "cima"
        y0, y1 = (7.45 - alto, 7.5) if cima else (3.0, 3.05 + alto)
        nome = ("dc" if cima else "db") + str(k[0])
        b(bone, nome, cx - larg / 2, cx + larg / 2, y0, y1, cz - larg / 2, cz + larg / 2, dente)

    for x, alto, larg in ((5.25, 2.8, 1.35), (2.85, 1.8, 1.2), (.9, 1.35, 1.2), (-1.05, 1.55, 1.2), (-3.05, 1.9, 1.2),
                          (-5.25, 2.6, 1.35)):
        d("cima", x, -6.25, alto, larg)
    for s in (1, -1):
        for z, alto in ((-4.1, 2.0), (-1.9, 1.6), (.3, 1.4), (2.5, 1.1)):
            d("cima", s * 5.3, z + (.15 if s < 0 else 0), alto)
    for x, alto, larg in ((5.3, 2.2, 1.3), (2.55, 1.15, 1.15), (-2.65, 1.3, 1.15), (-5.3, 2.0, 1.3)):
        d("baixo", x, -6.45, alto, larg)
    for s in (1, -1):
        for z, alto in ((-4.6, 1.3), (-2.6, 1.55), (-.6, 1.2), (1.4, 1.15)):
            d("baixo", s * 5.35, z - (.15 if s < 0 else 0), alto)
    # ---------------- olho na capa de cima, pupila e pálpebras (guardadas dentro da capa)
    b("cima", "olho", -4.0, 4.0, 10.72, 10.88, -4.2, 1.4, olho)
    b("pupila", "pupila", -1.25, 1.25, 10.8, 11.02, -2.5, -.3, pupila)
    b("palp_tras", "palp_tras", -4.25, 4.25, 10.0, 10.3, -1.45, 1.55, palpebra)
    b("palp_frente", "palp_frente", -4.25, 4.25, 10.0, 10.3, -4.35, -1.35, palpebra)
    # ---------------- língua: fita em quatro trechos
    b("lingua1", "lingua1", -1.5, 1.5, 3.0, 3.6, -1.2, 4.6, lingua)
    b("lingua2", "lingua2", -1.5, 1.5, 3.05, 3.65, -8.6, -1.0, lingua)
    b("lingua3", "lingua3", -1.5, 1.5, 3.03, 3.63, -12.0, -8.2, lingua)
    b("lingua4", "lingua4", -1.5, 1.5, 3.05, 3.61, -15.8, -11.8, lingua)
    # ---------------- asinhas de morcego
    for s, n in ((1, "r"), (-1, "l")):
        def x(a, z, s=s):
            return sorted((s * a, s * z))
        b("asa_" + n, "braco_" + n, *x(6.6, 11.2), 7.5, 8.6, 6.7, 7.7, osso)
        b("asa_" + n, "dedo_" + n, *x(10.6, 13.6), 8.0, 8.95, 6.75, 7.65, osso)
        b("asa_" + n, "garra_" + n, *x(9.0, 10.0), 8.5, 9.6, 6.9, 7.5, osso)
        b("asa_" + n, "membrana_" + n, *x(6.8, 13.4), 3.9, 8.1, 7.0, 7.4, membrana)
    # ---------------- recheio de páginas de quando a boca fecha (escondido dentro da lombada nos clipes)
    b("miolo", "miolo", -6.05, 6.05, 2.95, 7.55, -7.45, 5.55, recheio, ppu=1.5)
    b("miolo", "miolo_cinta", -6.7, 6.5, 4.1, 4.75, -7.8, 5.5, cinta, ppu=1)
    b("miolo", "miolo_cinta2", -6.45, 6.75, 5.85, 6.45, -7.7, 5.45, cinta, ppu=1)
    # ---------------- folhas da gula (dentro dos blocos de páginas até a gula subir)
    for nome, pai, cx, cy, cz, pal in (
            ("pag1", "baixo", 3.3, 2.0, -3.4, FOLHA), ("pag2", "cima", -3.3, 8.1, -3.0, CINZA),
            ("pag3", "baixo", -3.3, 2.5, .4, FOLHA), ("pag4", "cima", 3.3, 7.9, .2, CINZA),
            ("pag5", "baixo", -3.3, 2.1, -4.5, CINZA), ("pag6", "cima", 3.3, 8.5, -4.5, FOLHA),
            ("pag7", "baixo", 3.3, 2.4, 2.6, CINZA), ("pag8", "cima", -3.3, 8.4, 2.6, FOLHA)):
        m.bone(nome, pai, (cx, cy, cz))
        b(nome, nome, cx - 2.5, cx + 2.5, cy - .2, cy + .2, cz - 2.2, cz + 2.2, folha(pal))
    # ---------------- folhas do estouro (dentro do bloco de baixo até o clipe soltar)
    for nome, cx, cz, pal in (("sol1", 2.7, -4.0, FOLHA), ("sol2", -2.7, -3.8, CINZA), ("sol3", 2.6, .2, CINZA),
                              ("sol4", -2.6, .4, FOLHA), ("sol5", 0.0, -2.0, CINZA), ("sol6", 0.2, 2.6, FOLHA)):
        m.bone(nome, "baixo", (cx, 2.27, cz))
        b(nome, nome, cx - 2.2, cx + 2.2, 2.07, 2.47, cz - 1.9, cz + 1.9, folha(pal))
    clipes(m)
    return m


# ================================================================ clipes
REPOUSO = dict(y=0.0, z=0.0, rx=0.0, ry=0.0, rz=0.0, sx=1.0, sy=1.0, sz=1.0, A=A0, B=B0,
               l1=0.0, l2=0.0, l3=0.0, l4=0.0, lr=0.0, lz2=1.0, lz=1.0, kc=0.0, kf=0.0, px=0.0, pz=0.0, pe=1.0,
               asa=0.0, asw=0.0, sol=0.0, ss=1.0, mf=0.0)


def suave(k):
    k = max(0.0, min(1.0, k))
    return k * k * (3 - 2 * k)


def trilha(t, chaves):
    """chaves: (t, {o que muda}, curva). Cada chave parte da anterior."""
    cheias, atual = [], dict(REPOUSO)
    for ch in chaves:
        atual = {**atual, **ch[1]}
        cheias.append((ch[0], atual, ch[2] if len(ch) > 2 else "io"))
    if t <= cheias[0][0]:
        return dict(cheias[0][1])
    for (t0, a, _), (t1, b, e) in zip(cheias, cheias[1:]):
        if t <= t1 + 1e-9:
            x = min(1.0, (t - t0) / (t1 - t0))
            k = x ** 2 if e == "in" else 1 - (1 - x) ** 2 if e == "out" else suave(x)
            return {n: a[n] + (b[n] - a[n]) * k for n in a}
    return dict(cheias[-1][1])


def recheado(q):
    """quanto o recheio aparece: só com a boca quase fechada."""
    return q["mf"] * suave((5.0 - q["A"] - q["B"]) / 5.0)


def pose_de(q):
    cheio = recheado(q)
    s = .05 + .95 * cheio
    pose = {"root": {"p": [0, q["y"], q["z"]]},
            "corpo": {"r": [q["rx"], q["ry"], q["rz"]], "s": [q["sx"], q["sy"], q["sz"]]},
            "cima": {"r": [q["A"] - A0, 0, 0]},
            "baixo": {"r": [-(q["B"] - B0), 0, 0]},
            "miolo": {"s": [s, s, s]},
            "lingua1": {"r": [q["l1"], 0, 0]},
            "lingua2": {"r": [q["l2"], q["lr"], 0], "s": [1, 1, q["lz2"]]},
            "lingua3": {"r": [q["l3"], q["lr"], 0], "s": [q["lz"]] * 3},
            "lingua4": {"r": [q["l4"], q["lr"], 0]},
            "pupila": {"p": [q["px"], 0, q["pz"]], "s": [q["pe"], 1, q["pe"]]}}
    # a pálpebra mora dentro da capa: sobe e estica sobre o olho
    for nome, k in (("palp_tras", q["kc"]), ("palp_frente", q["kf"])):
        k = max(0.0, min(1.0, k))
        pose[nome] = {"p": [0, .9 if k > .02 else 0.0, 0], "s": [1, 1, k if k > .02 else 1.0]}
    for sn, n in ((1, "r"), (-1, "l")):
        pose["asa_" + n] = {"r": [0, -sn * q["asw"], sn * q["asa"]]}
    e = q["sol"]
    for nome, d, r in (("sol1", (6, 5, -9), (50, 130, 30)), ("sol2", (-7, 4, -10), (-40, -160, -35)),
                       ("sol3", (4, 11, -13), (75, -60, 25)), ("sol4", (-5, 9, -15), (-60, 40, -60)),
                       ("sol5", (1, 8, -17), (100, 200, 15)), ("sol6", (7, 14, -10), (-90, -40, 70))):
        d = (d[0] * 1.25, d[1] * 1.15, d[2] * 1.15)
        k = q["ss"] if e > 0 else 1.0
        pose[nome] = {"p": [v * e for v in d], "r": [v * e for v in r], "s": [k] * 3}
    return pose


def pisca(t, t0, dura=.16):
    x = (t - t0) / dura
    return max(0.0, 1 - abs(2 * x - 1)) if 0 < x < 1 else 0.0


def q_idle(t):
    """paira de boca entreaberta, respirando, com a língua balançando; pisca e espia."""
    a = TAU * t / DUR["idle"]
    q = trilha(t, ((0, {}), (.9, {}), (1.15, {"px": .9, "pz": -.3}, "out"), (1.6, {}), (1.85, {"px": -.9}, "out"),
                   (2.2, {}), (2.45, {"px": 0, "pz": 0}), (3.0, {})))
    q["y"] = .7 * S(a)
    q["rz"] = 2.0 * S(a)
    q["A"] = A0 + 2.0 * S(a - .6)
    q["B"] = B0 + 2.5 * S(a - .6)
    q["l2"] = -1.5 + 1.5 * S(a * 2)
    q["l3"] = 6 * S(a * 2 - .9)
    q["l4"] = 10 * S(a * 2 - 1.8)
    q["lr"] = 3 * S(a)
    q["l2"] = max(0.0, 1.5 * S(a * 2))
    q["asa"] = 14 * S(a * 2)
    q["asw"] = 4 * S(a * 2 - 1.0)
    p = pisca(t, 2.55, .25)
    q["kc"] = q["kf"] = min(1.0, p * 1.6)
    return q


def q_voa(t):
    """bate as asas três vezes por volta e mastiga duas."""
    a = TAU * t / DUR["voa"]
    asa = S(a * 3)
    mast = S(a * 2)
    q = dict(REPOUSO)
    q.update(y=-.8 * S(a * 3 - .7), rx=-3 + 2.5 * S(a * 2 - .8), rz=2.5 * S(a),
             A=A0 + 1.0 + 5.0 * mast, B=B0 + 6.0 * mast,
             l1=1.0 * S(a * 2 - .4), l2=2.5 + 2.5 * S(a * 2 - 1.0), l3=4 + 16 * S(a * 2 - 1.9),
             l4=6 + 22 * S(a * 2 - 2.8), lr=5 * S(a - .5),
             asa=6 + 34 * asa, asw=10 * S(a * 3 - 1.3), px=.35 * S(a), pz=-.3)
    q["sy"] = 1.0 + .02 * S(a * 3 - 1.5)
    p = pisca(t, .8, .2)
    q["kc"] = max(q["kc"], min(1.0, p * 1.6))
    q["kf"] = min(1.0, p * 1.6)
    return q


def q_surge(t):
    """cai aberto, sacode e acorda."""
    fim = q_idle(0)
    q = trilha(t, (
        (0, {"A": 0, "B": 0, "kc": 1, "kf": 1, "y": 3.5, "rx": 14, "lz": .05, "lz2": .75, "mf": 1,
             "sx": .7, "sy": .7, "sz": .7, "asa": 55}),
        # POF: despenca e abre no baque
        (.125, {"A": 24, "B": 20, "y": -3.0, "rx": -8, "sx": 1.12, "sy": .86, "sz": 1.1, "lz": 1, "lz2": 1,
                "l3": 45, "l4": 30, "asa": -30, "mf": 0}, "in"),
        (.21, {"A": 9, "B": 12, "y": .8, "rx": 4, "sx": .95, "sy": 1.08, "sz": .96, "l3": -10, "l4": 35, "asa": 35}, "out"),
        (.29, {"A": 17, "B": 16, "y": -.6, "sx": 1.03, "sy": .97, "sz": 1.02, "l3": 20, "l4": -10, "asa": -20}),
        # abre o olho devagar, assusta e volta ao prumo
        (.42, {"A": 10, "B": 12, "y": .3, "kc": .5, "kf": .4, "sx": 1, "sy": 1, "sz": 1, "asa": 30, "l3": -6}),
        (.5, {"kc": 0, "kf": 0, "pe": 1.25, "A": 15, "B": 17, "asa": -10}, "out"),
        (.6, {k: fim[k] for k in REPOUSO})))
    forca = max(0.0, 1 - abs(t - .3) / .17)
    sinal = 1 if int(round(t * FPS)) % 2 else -1
    q["rz"] += 11 * forca * sinal
    q["ry"] += 7 * forca * -sinal
    return q


def q_morde(t):
    """arma para trás, escancara e fecha em 0,15 s com tranco."""
    fim = q_voa(0)
    return trilha(t, (
        (0, {k: fim[k] for k in REPOUSO}),
        (.0833, {"z": 1.6, "rx": 8, "A": 21, "B": 18, "l3": -20, "l4": 25, "l2": 8, "kc": .35, "asa": 42,
                 "sy": 1.04}, "out"),
        (.125, {"z": 1.8, "A": 23, "B": 20, "l3": -28, "kc": .4}),
        # NHAC
        (.25, {"z": -4.5, "rx": -7, "A": 0, "B": 0, "l1": 0, "l2": 0, "l3": 12, "l4": -35, "lr": 0, "kc": .7,
               "kf": .55, "asa": -30, "asw": 14, "sx": 1.08, "sy": .9, "sz": 1.04, "pz": -.6, "y": 0}, "in"),
        (.2917, {"z": -4.0, "rz": -7, "sx": .97, "sy": 1.05, "l3": -18, "l4": 20}, "out"),
        (.3333, {"z": -2.8, "rz": 5, "sx": 1.02, "sy": .98}),
        (.4, {k: fim[k] for k in REPOUSO})))


def q_fecha(t):
    """fecha a boca e incha, tremendo cada vez mais, de olho semicerrado."""
    ini = q_voa(0)
    q = trilha(t, (
        (0, {k: ini[k] for k in REPOUSO}),
        (.0833, {"A": 14, "B": 14, "lz": .5, "l3": 40, "mf": 1}, "out"),
        (.1667, {"A": 0, "B": 0, "lz": .05, "lz2": .7, "l1": 0, "l2": 0, "l3": 70, "l4": 0, "lr": 0, "rx": 0,
                 "y": -.6, "rz": 0, "sx": 1.05, "sy": .92, "sz": 1.03, "kc": .72, "kf": .62, "asa": -15, "px": 0,
                 "pz": 0}, "in"),
        (.3333, {"y": 0, "sx": 1.02, "sy": 1.04, "sz": 1.02, "asa": 5}),
        (.8, {"y": 1.2, "sx": 1.15, "sy": 1.17, "sz": 1.07, "kc": .74, "kf": .66, "asa": 25, "asw": 14,
              "pe": .8}, "in")))
    forca = suave((t - .17) / .55)
    sinal = 1 if int(round(t * FPS)) % 2 else -1
    q["rz"] += 5.5 * forca * sinal
    q["ry"] += 3.0 * forca * -sinal
    q["z"] += .25 * forca * sinal
    return q


def q_estoura(t):
    ini = q_fecha(DUR["fecha"])
    return trilha(t, (
        (0, {k: ini[k] for k in REPOUSO}),
        (.0833, {"A": 27, "B": 23, "mf": 0, "y": 2.0, "z": 1.8, "rx": 10, "rz": 0, "ry": 0, "sx": 1.2, "sy": 1.05,
                 "sz": 1.1, "kc": 0, "kf": 0, "pe": 1.3, "lz": 1, "lz2": 1, "l2": 6, "l3": 85, "l4": 10,
                 "asa": 55, "asw": 0, "sol": .3}, "out"),
        (.1667, {"A": 26, "B": 22, "rx": 6, "sx": .94, "sy": 1.04, "sz": .97, "l3": 55, "l4": 45, "asa": -35,
                 "sol": .72}, "out"),
        (.25, {"A": 26, "B": 22, "sx": 1.03, "sy": .98, "sz": 1, "l3": 70, "l4": -15, "asa": 25, "sol": .92, "ss": .7},
         "out"),
        (.4, {"A": 20, "B": 18, "y": .4, "z": .6, "rx": 2, "sx": 1, "sy": 1, "sz": 1, "pe": 1, "l2": 3, "l3": 30,
              "l4": 15, "asa": 0, "sol": 1.1, "ss": .0})))


def q_some(t):
    """engole em seco, fecha os olhos e encolhe."""
    ini = q_estoura(DUR["estoura"])
    return trilha(t, (
        (0, {k: ini[k] for k in REPOUSO}),
        (.125, {"A": 24, "B": 21, "kc": .3, "l3": 40, "mf": 1}, "out"),
        (.25, {"A": 0, "B": 0, "l2": 0, "l3": 70, "l4": 0, "lz": .05, "lz2": .7, "kc": 1, "kf": 1, "y": -.4,
               "z": 0, "rx": 0, "sx": 1.06, "sy": .92, "asa": -25}, "in"),
        (.375, {"y": 1.6, "sx": 1.1, "sy": 1.14, "sz": 1.06, "asa": 40, "ry": 25}, "out"),
        (.6, {"y": 4.5, "sx": .02, "sy": .02, "sz": .02, "asa": -30, "ry": 200}, "in")))


QFN = {"idle": q_idle, "surge": q_surge, "voa": q_voa, "morde": q_morde, "fecha": q_fecha, "estoura": q_estoura,
       "some": q_some}


def tempos(dura):
    n = int(round(dura * FPS))
    return [round(i / FPS, 4) for i in range(n)] + [dura]


def clipes(m):
    for nome in CLIPES:
        dura = DUR[nome]
        m.clips[nome] = (dura, "loop" if nome in LACO else "hold", [(t, pose_de(QFN[nome](t))) for t in tempos(dura)])


# ================================================================ pintura e atlas
def dims(cub, f):
    dx, dy, dz = (cub["to"][i] - cub["frm"][i] for i in range(3))
    w, h = {"north": (dx, dy), "south": (dx, dy), "east": (dz, dy), "west": (dz, dy), "up": (dx, dz), "down": (dx, dz)}[f]
    ppu = cub["ppu"]
    return max(1, round(w * ppu)), max(1, round(h * ppu))


def ponto(cub, f, u, v, W, H):
    """ponto do modelo no centro do texel (convenção do Blockbench para UV por face)."""
    (x0, y0, z0), (x1, y1, z1) = cub["frm"], cub["to"]
    a, b = (u + .5) / W, (v + .5) / H
    if f == "north":
        return (x1 - a * (x1 - x0), y1 - b * (y1 - y0), z0)
    if f == "south":
        return (x0 + a * (x1 - x0), y1 - b * (y1 - y0), z1)
    if f == "east":
        return (x1, y1 - b * (y1 - y0), z1 - a * (z1 - z0))
    if f == "west":
        return (x0, y1 - b * (y1 - y0), z0 + a * (z1 - z0))
    if f == "up":
        return (x0 + a * (x1 - x0), y1, z0 + b * (z1 - z0))
    return (x0 + a * (x1 - x0), y0, z1 - b * (z1 - z0))


def coberto(m, cub, p, f):
    """o texel está enterrado em outra caixa opaca do MESMO osso (nunca aparece)."""
    eixo, s = {"north": (2, -1), "south": (2, 1), "east": (0, 1), "west": (0, -1), "up": (1, 1), "down": (1, -1)}[f]
    q = list(p)
    q[eixo] += s * .02
    return any(o is not cub and o["bone"] == cub["bone"] and o["paint"] not in (olho, membrana) and
               all(o["frm"][i] < q[i] < o["to"][i] for i in range(3)) for o in m.cubes)


def texel(col):
    if col is None:
        return None
    if len(col) == 2:
        return (col[0], True)
    return (col, False)


def pinta(m):
    """faces iguais dividem o mesmo lugar no atlas."""
    blocos, onde = {}, {}
    for i, cub in enumerate(m.cubes):
        for f in FACES:
            W, H = dims(cub, f)
            if all(coberto(m, cub, ponto(cub, f, u, v, W, H), f) for v in range(H) for u in range(W)):
                W, H = 1, 1
                px = ((hexc(CAPA[1]), False),)
            else:
                px = tuple(texel(cub["paint"](Tinta(f, u, v, W, H, ponto(cub, f, u, v, W, H), cub["name"],
                                                    cub["frm"], cub["to"])))
                           for v in range(H) for u in range(W))
            if all(t is None for t in px):
                W, H, px = 1, 1, (None,)
            chave = (W, H, px)
            blocos.setdefault(chave, None)
            onde[(i, f)] = chave
    return blocos, onde


def empacota(blocos):
    """linha do horizonte (melhor ponto mais baixo), 1 px de folga entre blocos."""
    alt = [0] * SIZE
    for chave in sorted(blocos, key=lambda k: (-k[1], -k[0])):
        W, H = chave[0], chave[1]
        melhor = None
        for x in range(0, SIZE - W + 1):
            y = max(alt[x:x + W + 1])
            if melhor is None or y < melhor[0]:
                melhor = (y, x)
        y, x = melhor
        if y + H > SIZE:
            return None
        blocos[chave] = (x, y)
        for k in range(x, min(SIZE, x + W + 1)):
            alt[k] = y + H + 1
    return max(alt)


def atlas(m):
    blocos, onde = pinta(m)
    usado = empacota(blocos)
    if usado is None:
        raise SystemExit(f"não coube no atlas: {sum((w + 1) * (h + 1) for w, h, _ in blocos)} texels")
    return blocos, onde, usado


# ================================================================ gravação
def write(m):
    uid = lambda *a: str(uuid.uuid5(uuid.NAMESPACE_URL, "/".join((STEM,) + a)))
    blocos, onde, usado = atlas(m)
    color, glow = (Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0)) for _ in range(2))
    mer = Image.new("RGBA", (SIZE, SIZE), (0, 0, 225, 255))
    for (W, H, px), (x, y) in blocos.items():
        for n, t in enumerate(px):
            if t is None:
                continue
            pos = (x + n % W, y + n // W)
            color.putpixel(pos, t[0] + (255,))
            if t[1]:
                glow.putpixel(pos, t[0] + (255,))
                mer.putpixel(pos, (0, 140, 225, 255))  # brilho discreto
    (HERE / "textures").mkdir(exist_ok=True)
    for img, suf in ((color, ""), (glow, "_glow"), (mer, "_mer")):
        img.save(HERE / "textures" / f"{STEM}{suf}.png")

    elements = []
    for i, cub in enumerate(m.cubes):
        faces = {}
        for f in FACES:
            W, H, _ = onde[(i, f)]
            x, y = blocos[onde[(i, f)]]
            faces[f] = {"uv": [x, y, x + W, y + H], "texture": 0}
        elements.append({"uuid": uid("cube", cub["name"]), "name": cub["name"], "type": "cube", "color": 0,
                         "from": cub["frm"], "to": cub["to"], "origin": m.bones[cub["bone"]]["pivot"],
                         "box_uv": False, "faces": faces})
    groups = [{"uuid": uid("bone", n), "name": n, "origin": b["pivot"], "rotation": b["rest"], "color": 0,
               "export": True, "visibility": True, "isOpen": False} for n, b in m.bones.items()]

    def node(n):
        kids = [node(k) for k, b in m.bones.items() if b["parent"] == n]
        kids += [uid("cube", cub["name"]) for cub in m.cubes if cub["bone"] == n]
        return {"uuid": uid("bone", n), "isOpen": False, "children": kids}

    anims = []
    for name in CLIPES:
        length, loop, frames = m.clips[name]
        animators = {}
        for bone in m.bones:
            kfs = []
            for ch, longo, zero in (("r", "rotation", 0.0), ("p", "position", 0.0), ("s", "scale", 1.0)):
                vals = [[round(v, 3) + 0.0 for v in p.get(bone, {}).get(ch, (zero,) * 3)] for _, p in frames]
                if all(v == [zero] * 3 for v in vals):
                    continue
                for k, ((t, _), v) in enumerate(zip(frames, vals)):
                    kfs.append({"uuid": uid("kf", name, bone, ch, str(k)), "channel": longo, "time": t, "color": -1,
                                "interpolation": "linear", "data_points": [dict(zip("xyz", (str(a) for a in v)))]})
            if kfs:
                animators[uid("bone", bone)] = {"name": bone, "type": "bone", "keyframes": kfs}
        anims.append({"uuid": uid("anim", name), "name": name, "loop": loop, "length": length, "snapping": 120,
                      "override": False, "selected": False, "anim_time_update": "", "blend_weight": "",
                      "start_delay": "", "loop_delay": "", "animators": animators})
    textures = []
    for k, (img, suf) in enumerate(((color, ""), (glow, "_glow"), (mer, "_mer"))):
        textures.append({"uuid": uid("tex", suf), "name": STEM + suf, "id": str(k), "width": SIZE, "height": SIZE,
                         "uv_width": SIZE, "uv_height": SIZE, "source": data_url(img),
                         "render_mode": "emissive" if suf == "_glow" else "default", "render_sides": "auto",
                         "visible": True, "internal": True, "saved": False, "particle": False,
                         "use_as_default": k == 0, "path": "", "relative_path": ""})
    doc = {"meta": {"format_version": "5.0", "model_format": "bedrock", "box_uv": False}, "name": STEM,
           "model_identifier": f"geometry.fendas.{STEM}", "visible_box": [4, 3, .5],
           "resolution": {"width": SIZE, "height": SIZE}, "elements": elements, "groups": groups,
           "outliner": [node("root")], "textures": textures, "animations": anims}
    (HERE / f"{STEM}.bbmodel").write_text(json.dumps(doc, indent=1))
    (HERE / f"{STEM}.json").write_text(json.dumps({
        "entity": STEM, "generator": "art_enemies", "geometry_identifier": f"geometry.fendas.{STEM}",
        "animations": list(CLIPES),
        "textures": {"color": STEM, "glow": f"{STEM}_glow", "mer": f"{STEM}_mer"}}, indent=2) + "\n")
    print(f"{STEM}: {len(elements)} caixas, atlas {usado}/{SIZE}")


if __name__ == "__main__":
    write(montado())
