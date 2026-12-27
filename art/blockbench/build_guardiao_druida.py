#!/usr/bin/env python3
"""Aroeira, a guardiã do círculo druida: mulher-árvore, atlas 256 pintado à mão, clipes idle/conversa/trabalha.

Alvo: o desenho 3/4 aprovado pelo Luis (guardia2) e as vistas guardia2_vistas_1 (o 3/4 vence). Frente = -Z, direita dela = +X.
2 px por unidade. Cabeça até 31,2; copa até ~36. Metade direita dela verde (musgo e botões), esquerda nua com neve.
Rodar: (ulimit -S -v 3000000; /usr/bin/python3 art/blockbench/build_guardiao_druida.py)
"""
import json
import math
import sys

sys.dont_write_bytecode = True
import bandidos_kit as K
import build_dis_desbotados as D
from build_dis_desbotados import hexc, mt, mv
from PIL import Image

NOME = "guardiao_druida"
CLIPES = ("idle", "conversa", "trabalha")
DURA = {"idle": 8.0, "conversa": 6.0, "trabalha": 8.0}
FPS = 12
TAU = 2 * math.pi


# ================================================================ pintura
def rampa(*tons):
    return [hexc(t) for t in tons]


# 4 tons cada: sombra, meio-escuro, base, luz
ROSTO_TOM = rampa("6a4b37", "96704f", "b58a6b", "c49b7c")
PELE = rampa("5c402e", "856048", "a57c60", "b79073")
CASCA = rampa("35231a", "4a3224", "604532", "73563f")
GALHO = rampa("3f2a1c", "574030", "6d4f3a", "866349")
VERDE = rampa("455a1c", "587224", "6b8930", "7f9c3a")
FOLHA = rampa("3a4d18", "486021", "5c7526", "749432")
MUSGO = rampa("46631b", "5b7f22", "72992d", "8db33d")
ROSA = rampa("b4567c", "d2739a", "e893b4", "f7bacf")
LINHO = rampa("b3aa90", "d2cab2", "e8e2ce", "f5f1e0")
NEVE = rampa("c3d6df", "e6f0f3", "f7fbfc", "ffffff")


def luz(f):
    return 3 if f == "up" else 0 if f == "down" else 2


def lado_mundo(f, u, W):
    return W - 1 - u if f in ("south", "west") else u


def casca(r=PELE, manchas=(), seed=0):
    """madeira lisa com veios verticais curtos e manchas de casca (face, fu, fv, largura, altura)."""
    def p(f, u, v, W, H):
        if f == "up":
            return r[3]
        if f == "down":
            return r[0]
        t = 2
        if W > 2 and u in (0, W - 1):
            t = 1
        # veios: traços de 3 px em colunas alternadas, sempre nos mesmos lugares
        if W > 2 and (u * 5 + seed) % 7 == 2 and (v + u * 3 + seed) % 8 < 3:
            t = 1
        cor = r[t]
        for mf, fu, fv, mw, mh in manchas:
            if mf in (f, "*"):
                du, dv = u - int(fu * W), v - int(fv * H)
                if 0 <= du < mw and 0 <= dv < mh:
                    cor = CASCA[2 if (du + dv) % 3 else 3]
        return cor
    return p


def madeira(seed=0):
    """galho: casca com fio claro em cima e risco escuro a cada poucos px."""
    def p(f, u, v, W, H):
        if f == "up":
            return GALHO[3 if (u + seed) % 5 else 2]
        if f == "down":
            return GALHO[0]
        t = 2 if v == 0 else 1
        if (u * 2 + v + seed) % 7 == 0:
            t = 0
        if v == 0 and (u + seed) % 5 == 1:
            t = 3
        return GALHO[t]
    return p


def neve(seed=0):
    def p(f, u, v, W, H):
        if f == "up":
            return NEVE[2 if ((u // 2 + v // 2 + seed) % 4 == 0) else 3]
        if f == "down":
            return NEVE[0]
        return NEVE[2 if v == 0 else 1]
    return p


def moita(seed=0, pontos=(), recorte=()):
    """musgo em tufos de 2 px; pontos = (face, u, v) de florzinha."""
    mapa = ("2312", "1223", "3121", "2031")

    def p(f, u, v, W, H):
        k = int(mapa[(v // 2 + seed) % 4][(lado_mundo(f, u, W) // 2 + seed + (v // 2) // 3) % 4])
        if f == "up":
            k = min(3, k + 1)
        elif f == "down":
            k = 0
        elif v == H - 1 and H > 2:
            k = max(0, k - 1)
        if f == "north" and any(abs(u / W - a) < .34 and abs(v / H - b) < .14 for a, b in recorte):
            return None
        if (f, u, v) in pontos:
            return ROSA[2]
        return MUSGO[k]
    return p


def folha(seed=0):
    def p(f, u, v, W, H):
        if f == "down":
            return FOLHA[1]
        k = 3 if f == "up" else 2
        if (u + v + seed) % 3 == 0:
            k = 2 if f == "up" else 1
        return MUSGO[k]
    return p


def botao(seed=0, brilha=True):
    """botão: xadrez rosa do desenho; miolo claro, com brilho suave, na frente e no alto."""
    def p(f, u, v, W, H):
        if f == "down":
            return ROSA[0]
        q = ((u * 2 // max(1, W)) + (v * 2 // max(1, H)) + seed) % 2
        cor = ROSA[(3 if q else 2) if f == "up" else (2 if q else 1)]
        if f != "up" and not q and v >= H / 2:
            cor = MUSGO[2 if seed % 2 else 1]
        if brilha and f in ("north", "up") and W >= 3 and u == W // 2 and v == H // 2:
            return ((250, 214, 196), True)
        return cor
    return p


def pano(r, dobras=(), barra=0, seed=0, trama=False):
    """tecido: contorno de 1 px, dobras (fração da largura, de, até); barra = px de folhas no pé."""
    def p(f, u, v, W, H):
        cu = lado_mundo(f, u, W)
        if f == "up":
            return r[3]
        if f == "down":
            return r[0]
        t = 2
        for fu, de, ate in dobras:
            if cu == int(fu * W) and de * H <= v < ate * H:
                t = 1
            if cu == int(fu * W) + 1 and de * H <= v < ate * H:
                t = 3
        if trama and (cu * 3 + seed) % 11 == 4 and (v + cu) % 9 < 4:
            t = 1
        if H > 4 and v == 0:
            t = 3
        if W > 4 and u in (0, W - 1):
            t = 1
        if v == H - 1 and H > 2:
            t = 1
        cor = r[t]
        if barra:
            # folhas do pé: fileira de dentes e folhinhas soltas acima
            alto = barra + (2, 0, 1, 0, 2, 1, 0, 1)[(cu // 2 + seed) % 8]
            if v >= H - alto:
                mapa = ("12021", "20112", "11201", "02110")
                cor = FOLHA[int(mapa[(v // 2) % 4][(cu // 2 + (v // 2) // 4) % 5])]
                if v == H - 1:
                    cor = FOLHA[0]
            elif v == H - alto - 2 and (cu // 2 + seed) % 3 == 1:
                cor = FOLHA[2]
        return cor
    return p


def mapa_face(linhas, pal, base, so=("north",)):
    def p(f, u, v, W, H):
        if f not in so:
            return base(f, u, v, W, H)
        ch = linhas[min(len(linhas) - 1, v * len(linhas) // H)]
        ch = ch[min(len(ch) - 1, u * len(ch) // W)]
        if ch == ".":
            return base(f, u, v, W, H)
        return hexc(pal[ch])
    return p


# rosto 13 x 15 px (u = 0 é a direita dela): olhos semicerrados (pálpebra baixa, 1 px de branco), boca pequena
ROSTO = [
    ".............",
    ".............",
    ".............",
    ".............",
    ".............",
    ".............",
    ".............",
    "..bbb...bbb..",
    "..ppp...ppp..",
    "..wii...iiw..",
    ".............",
    "c...........c",
    "c....mmm....c",
    "cc.........cc",
    "dc.........cd",
]
PAL_ROSTO = {"b": "714e37", "p": "a37a5d", "w": "dcc8ac", "i": "4a3020", "m": "835844",
             "c": "96714f", "d": "7e5b41"}

# decote 14 x 13 px: quadrado, debrum de linho com o biquinho do desenho
DECOTE = [
    "..LkssssssskL.",
    "..LksssksssdL.",
    "..LksssssssdL.",
    "..LksskssssdL.",
    "..LLksssssdLL.",
    "...LLLLLLLLL..",
    "......LL......",
]
PAL_DECOTE = {"L": "f5f1e0", "s": "a57c60", "k": "97704f", "d": "856048"}


# ================================================================ modelo
def modelo():
    m = D.Model(NOME)
    m.bone("root", None, (0, 0, 0))
    for lado, s in (("right", 1), ("left", -1)):
        m.bone(lado + "Leg", "root", (s * 2.0, 8, 0))
    m.bone("saia", "root", (0, 7.5, 0))
    m.bone("barra", "saia", (0, 7.6, 0))
    m.bone("cintura", "saia", (0, 15.0, 0))
    m.bone("lombar", "cintura", (0, 16.2, 0))
    m.bone("body", "lombar", (0, 17.2, 0))
    m.bone("pescoco", "body", (0, 22.6, 0))
    m.bone("head", "pescoco", (0, 23.6, 0))
    # panturrilhas sob a saia: guardadas dentro da barra, saem para trás quando ela se ajoelha
    m.bone("dobra", "root", (0, 4.6, 0))
    m.bone("dobra_alta", "root", (0, 5.8, 0))
    m.bone("cauda", "root", (0, 5.5, .15))
    m.bone("avental", "saia", (0, 15.0, -3.4))
    for lado, s in (("right", 1), ("left", -1)):
        m.bone(lado + "Arm", "body", (s * 4.3, 21.6, 0), (0, 0, s * 12))
        m.bone(lado + "Forearm", lado + "Arm", (s * 4.8, 16.8, 0))
        m.bone(lado + "Hand", lado + "Forearm", (s * 4.8, 12.0, 0))

    def B(osso, nome, a, b, tinta, rot=None, piv=None):
        m.box(osso, nome, a, b, tinta, rot, piv)

    def L(osso, nome, s, x0, x1, y0, y1, z0, z1, tinta, rot=None, piv=None):
        lo, hi = sorted((s * x0, s * x1))
        B(osso, nome, (lo, y0, z0), (hi, y1, z1), tinta, rot, piv)

    # ---------------- pernas e pés descalços
    for lado, s, n in (("right", 1, "d"), ("left", -1, "e")):
        perna = lado + "Leg"
        L(perna, f"perna_{n}", s, .95, 3.05, 1.2, 8.0, -.95, 1.15,
          casca(PELE, (("north", 0, .72, 2, 3), ("south", .4, .6, 2, 3), ("*", .5, .88, 2, 2)), 2 + s))
        L(perna, f"pe_{n}", s, .85, 3.25, 0, 1.4, -2.0, 1.25,
          casca(PELE, (("up", .5, 0, 2, 2), ("north", 0, 0, 2, 2), ("*", .6, .4, 2, 2)), 4 + s))

    # ---------------- saia em dois andares, barra de folhas, avental
    B("barra", "saia_barra", (-4.3, 3.3, -3.35), (4.3, 7.9, 3.6),
      pano(VERDE, ((.18, 0, .5), (.52, 0, .45), (.84, 0, .5)), barra=4, seed=1))
    B("saia", "saia_alta", (-3.8, 7.6, -3.0), (3.8, 15.2, 3.25),
      pano(VERDE, ((.12, .15, 1), (.36, .45, 1), (.66, .3, 1), (.86, .1, 1))))
    B("avental", "avental", (-2.75, 5.4, -3.95), (2.75, 15.0, -2.95),
      pano(LINHO, ((.22, .2, .9), (.68, .4, 1)), seed=3, trama=True))
    B("cintura", "miolo", (-3.05, 13.8, -2.45), (3.05, 17.2, 2.7), pano(VERDE))
    B("lombar", "lombo", (-3.0, 14.9, -2.4), (3.0, 18.3, 2.65), pano(VERDE, ((.3, 0, 1), (.7, 0, 1))))
    B("dobra", "saia_dobra", (-4.0, 3.5, -2.6), (4.0, 6.1, 3.2), pano(VERDE, ((.2, 0, 1), (.55, 0, 1), (.82, 0, 1)), barra=2, seed=4))
    B("dobra_alta", "saia_dobra_alta", (-3.6, 4.8, -2.4), (3.6, 6.8, 3.0), pano(VERDE, ((.3, 0, 1), (.66, 0, 1))))
    B("cauda", "saia_cauda", (-3.7, 4.2, -3.1), (3.7, 6.8, 3.4), pano(VERDE, ((.25, 0, 1), (.7, 0, 1))))
    B("saia", "faixa", (-3.85, 14.8, -3.2), (3.85, 16.4, 3.45), pano(LINHO, ((.3, 0, 1), (.72, 0, 1)), seed=5))
    # ---------------- corpete, ombros, pescoço
    verde_peito = pano(VERDE, ((.14, .55, 1), (.82, .55, 1)))

    def corpete(f, u, v, W, H):
        if f == "north":
            ch = DECOTE[v][u] if v < len(DECOTE) and u < len(DECOTE[v]) else "."
            if ch != ".":
                return hexc(PAL_DECOTE[ch])
        if f in ("north", "south", "east", "west") and v >= H - 4:
            c = verde_peito(f, u, v, W, H)
            return VERDE[0] if (lado_mundo(f, u, W) // 2 + v // 2) % 4 == 0 else (VERDE[1] if c == VERDE[2] else c)
        if f == "south" and v < 2:
            return LINHO[2 if v else 3]
        if f == "up" and (u < 3 or u > W - 4):
            return VERDE[3]
        return verde_peito(f, u, v, W, H)

    B("body", "corpete", (-3.25, 16.3, -2.7), (3.25, 22.8, 2.85), corpete)
    for s, n in ((1, "d"), (-1, "e")):
        L("body", f"alca_{n}", s, 1.8, 3.3, 22.5, 23.3, -2.8, 2.95, pano(VERDE))
    B("pescoco", "pescoco", (-1.35, 22.3, -1.3), (1.35, 24.0, 1.2), casca(PELE, (), 4))

    # ---------------- braços: manga curta de linho, casca, mãos de galho
    for lado, s, n in (("right", 1, "d"), ("left", -1, "e")):
        a, f, h = lado + "Arm", lado + "Forearm", lado + "Hand"
        L(a, f"manga_{n}", s, 3.15, 5.65, 18.6, 23.0, -1.75, 1.75, pano(LINHO, ((.55, .2, 1),), seed=s))
        L(a, f"braco_{n}", s, 3.75, 5.75, 16.4, 19.0, -1.0, 1.0,
          casca(PELE, (("north", 0, .2, 2, 3), ("*", .55, .55, 2, 2)), 3 + s))
        L(f, f"antebraco_{n}", s, 3.7, 5.9, 11.8, 17.0, -1.1, 1.1,
          casca(PELE, (("north", .45, .05, 2, 4), ("north", 0, .55, 2, 3), ("south", .2, .3, 2, 4),
                       ("east", .4, .5, 2, 3), ("west", .1, .2, 2, 3), ("*", .5, .85, 2, 2)), 5 + s))
        L(h, f"palma_{n}", s, 3.85, 5.85, 10.6, 12.2, -.9, .9, casca(PELE, (("*", 0, 0, 2, 2),), 1))
        # dedos de galho grossos, em alturas diferentes: o de fora dobra para o lado, como no desenho
        dedo = casca(PELE, (("*", 0, .65, 3, 3),), 2)
        L(h, f"dedo_{n}0", s, 5.4, 6.4, 9.9, 11.0, -.7, .15, dedo)
        L(h, f"dedo_ponta_{n}0", s, 6.3, 7.4, 8.7, 10.6, -.65, .1, dedo)
        L(h, f"dedo_{n}1", s, 4.6, 5.45, 8.4, 10.9, -.2, .65, dedo)
        L(h, f"dedo_{n}2", s, 3.6, 4.35, 9.2, 10.9, .1, .95, dedo)
        L(h, f"polegar_{n}", s, 3.2, 4.1, 9.8, 11.2, -1.6, -.65, dedo)

    # ---------------- cabeça
    pele = casca(ROSTO_TOM, (("east", .1, .55, 3, 4), ("west", .5, .6, 3, 4)), 0)
    B("head", "cabeca", (-3.25, 23.7, -3.25), (3.25, 31.2, 2.9), mapa_face(ROSTO, PAL_ROSTO, pele))
    B("head", "nariz", (-.4, 25.8, -3.65), (.4, 27.1, -3.15),
      mapa_face(["la", "la", "aa"], {"l": "c49b7c", "a": "96704f"}, casca(ROSTO_TOM)))

    # nuca: madeira com veios
    B("head", "nuca", (-3.55, 24.4, 2.5), (3.55, 31.4, 3.45), casca(GALHO, (("south", .15, .2, 2, 6), ("south", .6, .45, 2, 6), ("south", .42, .1, 2, 3)), 6))

    # metade verde (+X): musgo no alto, escorrendo pela lateral em degraus
    B("head", "musgo_topo", (.1, 30.7, -3.6), (3.8, 32.3, 3.6), moita(0, (("up", 2, 4), ("up", 5, 10))))
    B("head", "musgo_crista", (.8, 32.1, -2.8), (2.8, 32.75, -.4), moita(1, (("north", 1, 0),)))
    B("head", "musgo_franja2", (-.1, 28.7, -4.05), (2.8, 31.7, -3.15), moita(1, (("north", 1, 3),), ((.08, .92), (.55, .99))))
    B("head", "musgo_franja3", (2.6, 26.9, -3.85), (3.95, 31.9, -2.6), moita(3, (("north", 0, 5),), ((.9, .72), (.9, .95), (.05, .97))))
    B("head", "musgo_lado", (3.2, 27.0, -2.9), (4.05, 31.4, 1.2), moita(2, (("east", 2, 3), ("east", 6, 6))))
    B("head", "musgo_lado_tras", (3.1, 28.4, 1.0), (3.9, 31.6, 3.3), moita(0))
    B("head", "musgo_cacho", (3.15, 24.9, -2.5), (3.95, 27.3, -1.0), moita(1, (("east", 1, 2),)))
    B("head", "musgo_nuca", (.5, 27.2, 3.2), (3.7, 31.6, 3.95), moita(3, (("south", 2, 3), ("south", 4, 7))))
    for i, c in enumerate(((1.4, 32.9, -2.1), (3.75, 30.3, -3.65))):
        m.cbox("head", f"florzinha{i}", c, (.9, .9, .9), botao(i, i < 1))

    # metade nua (-X): casca, e neve só por cima
    B("head", "casca_topo", (-3.75, 29.0, -3.5), (.2, 31.7, 3.4), casca(GALHO, (), 1))
    B("head", "casca_testa", (-3.65, 28.1, -3.65), (-1.9, 29.3, -3.0), casca(GALHO, (), 3))
    B("head", "casca_lado", (-3.85, 26.8, -2.6), (-3.2, 30.6, 3.1), casca(GALHO, (("west", .2, .1, 2, 4), ("west", .7, .4, 2, 3)), 4))
    B("head", "neve_topo", (-3.85, 31.65, -3.6), (.15, 32.55, 2.4), neve(0))
    B("head", "neve_monte", (-2.6, 32.45, -2.6), (-.2, 33.0, .4), neve(1))
    B("head", "neve_beira", (-3.9, 30.1, -3.75), (-2.3, 31.75, -2.6), neve(2))
    B("head", "neve_testa", (-2.4, 30.8, -3.75), (.15, 31.75, -3.0), neve(3))

    # neve na nuca (lado nu): beirais, só o que está por cima
    B("head", "neve_nuca", (-3.6, 31.25, 2.3), (.1, 32.05, 3.75), neve(1))
    B("head", "beiral_nuca", (-3.3, 27.9, 3.2), (-1.3, 28.5, 4.1), casca(CASCA, (), 1))
    B("head", "neve_beiral", (-3.35, 28.45, 3.35), (-1.25, 29.05, 4.15), neve(2))
    B("head", "musgo_nuca3", (.2, 24.4, 3.2), (1.9, 27.4, 3.75), moita(2, (("south", 1, 2),)))

    copa(m)
    return m


# ---------------------------------------------------------------- copa
GALHOS = {}  # osso -> (fase do balanço, amplitude)


def galho(m, osso, pontos, grosso=1.1, nevado=False):
    """galho em degraus (ou diagonal) pelos pontos; nevado = neve só na face de cima."""
    for i, (a, b) in enumerate(zip(pontos, pontos[1:])):
        w = max(.68, grosso * (.96 if nevado else .84) - .08 * i)
        nome = f"{osso}_t{sum(c['name'].startswith(osso + '_t') for c in m.cubes)}"
        muda = [k for k in range(3) if abs(a[k] - b[k]) > 1e-6]
        if len(muda) == 1:
            lo = [min(a[k], b[k]) - w / 2 for k in range(3)]
            hi = [max(a[k], b[k]) + w / 2 for k in range(3)]
            m.box(osso, nome, lo, hi, madeira(i))
            if nevado and muda[0] != 1 and abs(b[muda[0]] - a[muda[0]]) >= 1.3:
                lo2, hi2 = list(lo), list(hi)
                lo2[1], hi2[1] = hi[1] - .02, hi[1] + .5
                k = muda[0]
                # a neve não vai até a quina: fica um filete de galho aparecendo
                if hi[k] - lo[k] > 2.0:
                    fora = .3 * (hi[k] - lo[k])
                    if b[k] > a[k]:
                        lo2[k] += fora
                    else:
                        hi2[k] -= fora
                lo2[2 if k == 0 else 0] -= .07
                hi2[2 if k == 0 else 0] += .07
                m.box(osso, "neve_" + nome, lo2, hi2, neve(i))
        else:
            m.seg(osso, nome, a, b, w, w, madeira(i), ext=w / 3)
            if nevado:
                d = D.unit([b[k] - a[k] for k in range(3)])
                cima = D.unit([-d[0] * d[1], 1 - d[1] * d[1], -d[2] * d[1]])
                p0 = [a[k] + cima[k] * w * .62 + (b[k] - a[k]) * .28 for k in range(3)]
                p1 = [b[k] + cima[k] * w * .62 for k in range(3)]
                m.seg(osso, "neve_" + nome, p0, p1, w * .72, w + .1, neve(i), ext=w / 4)


def broto(m, osso, i, c, t=1.9, folhas=(-1, -1, 0), brilha=True, com_folha=True):
    """botão rosa com um tufo de folha encostado."""
    t *= .82
    m.cbox(osso, f"botao_{i}", c, (t, t, t), botao(i, brilha))
    f = [c[k] + folhas[k] * t * .55 for k in range(3)]
    if com_folha:
        m.cbox(osso, f"folha_{i}", f, (t * .66, t * .66, t * .66), folha(i))


def ponta_neve(m, osso, i, c, t=1.15):
    m.cbox(osso, f"neve_ponta_{i}", (c[0], c[1] + .3, c[2]), (t, t * .8, t), neve(i))


def copa(m):
    def osso(nome, pivo, fase, amp):
        m.bone(nome, "head", pivo)
        GALHOS[nome] = (fase, amp)
        return nome

    # -------- verde, à direita dela
    g = osso("g_alto", (2.0, 31.8, .6), .0, 2.2)
    galho(m, g, ((2.0, 31.6, .6), (4.1, 31.6, .6), (4.1, 33.7, .6), (5.7, 33.7, .6), (5.7, 35.0, .6)), 1.15)
    broto(m, g, 0, (5.7, 35.6, .6), 2.0, (.35, -.95, 0))
    g = osso("g_frente", (1.2, 32.0, -1.2), .9, 2.0)
    galho(m, g, ((1.2, 31.8, -1.6), (1.2, 33.3, -1.6), (2.5, 33.3, -1.6), (2.5, 34.0, -1.6)), .95)
    broto(m, g, 2, (2.6, 34.6, -1.6), 1.7, (.85, -.55, 0))
    g = osso("g_lado", (3.2, 30.6, .8), 1.7, 1.8)
    galho(m, g, ((3.0, 30.6, .8), (5.9, 30.6, .8), (5.9, 32.0, .8), (8.2, 32.0, .8), (8.2, 33.0, .8)), 1.2)
    broto(m, g, 3, (8.7, 33.5, .8), 1.9, (.7, -.75, 0))
    g = osso("g_meio", (3.6, 28.2, -.2), 2.6, 1.7)
    galho(m, g, ((3.4, 28.1, -.2), (6.3, 28.1, -.2), (6.3, 27.3, -.2), (9.1, 27.3, -.2)), 1.15)
    broto(m, g, 5, (9.8, 27.3, -.2), 1.9, (.1, -.9, 0))
    galho(m, g, ((5.3, 28.1, -.2), (5.3, 29.6, -.8)), .85)
    broto(m, g, 6, (5.5, 29.9, -1.0), 1.6, (.9, -.35, 0))
    g = osso("g_baixo", (3.4, 25.5, 1.0), 3.4, 2.0)
    galho(m, g, ((3.0, 25.6, 1.0), (5.4, 25.6, 1.0), (5.4, 24.6, 1.0), (7.3, 24.6, 1.0), (7.3, 25.4, 1.0)), 1.05)
    broto(m, g, 7, (7.8, 25.9, 1.0), 1.8, (.5, -1.0, 0))
    g = osso("g_tras", (1.8, 30.0, 3.0), 4.2, 2.2)
    galho(m, g, ((1.8, 29.9, 2.9), (1.8, 29.9, 4.4), (4.2, 29.9, 4.4), (4.2, 31.2, 4.4)), 1.05)
    broto(m, g, 8, (4.3, 31.6, 4.4), 1.6, (.8, -.6, 0))

    # -------- nua, à esquerda dela, com neve
    g = osso("n_cima", (-1.4, 31.8, .2), .4, 1.6)
    galho(m, g, ((-1.3, 31.6, .2), (-1.3, 33.4, .2), (-.6, 33.4, .2), (-.6, 34.8, .2)), 1.0, True)
    ponta_neve(m, g, 0, (-.6, 35.1, .2))
    g = osso("n_grande", (-2.8, 31.6, .6), 1.2, 1.3)
    galho(m, g, ((-2.4, 31.4, .6), (-6.9, 34.6, .6)), 1.35, True)
    galho(m, g, ((-3.7, 32.6, .6), (-3.7, 35.3, .6)), 1.0, True)
    ponta_neve(m, g, 1, (-3.7, 35.7, .6))
    g = osso("n_lado", (-3.6, 29.8, -.4), 2.2, 1.4)
    galho(m, g, ((-3.0, 29.2, -.4), (-5.6, 31.2, -.4), (-8.8, 31.2, -.4), (-8.8, 32.4, -.4)), 1.2, True)
    ponta_neve(m, g, 2, (-8.8, 32.8, -.4))
    g = osso("n_meio", (-3.6, 27.6, .9), 3.0, 1.3)
    galho(m, g, ((-3.1, 27.4, .9), (-6.4, 27.4, .9), (-8.1, 28.6, .9)), 1.15, True)
    ponta_neve(m, g, 3, (-8.4, 28.8, .9))
    g = osso("n_baixo", (-3.6, 25.4, .0), 3.9, 1.6)
    galho(m, g, ((-3.0, 25.6, .0), (-5.8, 25.6, .0), (-8.2, 24.5, .0)), 1.15, True)
    ponta_neve(m, g, 4, (-8.5, 24.5, .0), 1.25)
    galho(m, g, ((-5.6, 25.6, .0), (-5.6, 23.6, .0), (-6.8, 23.6, .0)), .9, True)
    g = osso("n_tras", (-1.8, 29.4, 3.0), 4.7, 1.7)
    galho(m, g, ((-1.8, 28.8, 2.9), (-1.8, 28.8, 4.4), (-4.4, 30.0, 4.4)), 1.1, True)
    ponta_neve(m, g, 5, (-4.4, 29.8, 4.4))
    g = osso("n_coroa", (-.8, 31.4, 2.4), 5.4, 1.8)
    galho(m, g, ((-.8, 31.2, 2.8), (-.8, 32.9, 4.0)), 1.0, True)
    ponta_neve(m, g, 6, (-.8, 33.0, 4.1), 1.1)

    # -------- galhos curtos na nuca
    g = osso("g_toco", (1.2, 29.2, 3.6), 2.2, 1.6)
    galho(m, g, ((1.2, 29.2, 3.4), (1.2, 29.2, 4.4), (2.6, 28.4, 4.4)), .9)
    broto(m, g, 11, (2.9, 28.2, 4.4), 1.35, (-.85, -.3, 0), False, False)
    g = osso("g_toco2", (.9, 25.2, 3.4), 3.1, 1.6)
    galho(m, g, ((.9, 25.4, 3.0), (.9, 25.4, 4.3), (2.4, 25.4, 4.3)), .9)
    broto(m, g, 12, (2.8, 25.2, 4.4), 1.3, (-.8, -.3, 0), False, False)
    g = osso("n_toco", (-1.0, 26.6, 3.4), 1.5, 1.4)
    galho(m, g, ((-1.0, 26.6, 3.0), (-1.0, 26.6, 4.4), (-2.8, 26.6, 4.4), (-2.8, 27.4, 4.4)), .9, True)
    ponta_neve(m, g, 7, (-2.8, 27.7, 4.4), 1.0)

    # -------- o botão que abre e fecha, na frente do lado verde
    g = osso("g_flor", (3.6, 26.7, -1.6), 2.0, 1.5)
    galho(m, g, ((3.2, 26.6, -1.4), (5.2, 26.6, -1.4), (5.2, 26.6, -2.6)), .9)
    cx, cy, z0 = 5.2, 26.6, -2.8  # base das pétalas
    m.cbox(g, "flor_taca", (cx, cy, z0 - .05), (1.45, 1.45, .7), folha(4))
    m.cbox(g, "flor_folha", (cx + .9, cy - 1.1, z0 + .3), (1.2, 1.0, 1.0), folha(1))

    def miolo(f, u, v, W, H):
        return (((255, 222, 150), True) if f in ("north", "up") else (232, 176, 104))
    m.cbox(g, "flor_miolo", (cx, cy, z0 - .7), (.7, .7, .9), miolo)
    for nome, dx, dy, tam in (("cima", 0, .55, (1.6, .5, 1.5)), ("baixo", 0, -.55, (1.6, .5, 1.5)),
                              ("dir", .58, 0, (.5, 1.1, 1.5)), ("esq", -.58, 0, (.5, 1.1, 1.5))):
        m.bone("petala_" + nome, g, (cx + dx, cy + dy, z0 - .2))
        m.cbox("petala_" + nome, "petala_" + nome, (cx + dx, cy + dy, z0 - .9), tam, botao(len(nome), False))


# ================================================================ clipes
def curva(t, chaves):
    if t <= chaves[0][0]:
        return chaves[0][1]
    for (t0, a), (t1, b) in zip(chaves, chaves[1:]):
        if t <= t1:
            k = (t - t0) / (t1 - t0)
            k = k * k * (3 - 2 * k)
            return a + (b - a) * k
    return chaves[-1][1]


def copa_pose(pose, t, forca=1.0, periodo=4.0):
    """galhos balançam atrasados em relação ao fôlego, cada um na sua fase."""
    for nome, (fase, amp) in GALHOS.items():
        a = TAU * t / periodo - .9 - fase
        pose[nome] = {"r": [amp * .55 * forca * math.sin(a - 1.1), amp * .3 * forca * math.sin(a - .5),
                            amp * forca * math.sin(a)]}


def flor_pose(pose, abre):
    """abre em graus: cada pétala gira na base, para fora."""
    pose["petala_cima"] = {"r": [abre, 0, 0]}
    pose["petala_baixo"] = {"r": [-abre, 0, 0]}
    pose["petala_dir"] = {"r": [0, -abre, 0]}
    pose["petala_esq"] = {"r": [0, abre, 0]}


def idle(m, t, prev):
    a = TAU * t / 4
    r = math.sin(a)
    olha = curva(t, [(.8, 0), (2.2, 1), (3.6, 1), (5.0, 0), (6.0, -.7), (6.9, -.7), (7.7, 0)])
    pose = {"body": {"p": [0, .2 * r, 0], "r": [.9 * math.sin(a - .4), .8 * olha, 0]},
            "head": {"r": [1.2 * math.sin(a - .8), 9 * olha, 1.4 * math.sin(a / 2)]}}
    for lado, s in (("right", 1), ("left", -1)):
        pose[lado + "Arm"] = {"r": [1.2 * math.sin(a - .7), 0, s * 1.1 * r]}
        pose[lado + "Forearm"] = {"r": [3 + 1.4 * math.sin(a - 1.2), 0, 0]}
        pose[lado + "Hand"] = {"r": [2 * math.sin(a - 1.7), 0, 0]}
    copa_pose(pose, t)
    flor_pose(pose, curva(t, [(1.0, 4), (3.6, 34), (4.8, 34), (7.2, 4)]))
    return pose


def conversa(m, t, prev):
    a = TAU * t / 3
    # a direita abre primeiro; a esquerda responde; ao fim as duas voltam
    d = curva(t, [(.2, 0), (1.5, 1), (2.6, .9), (3.6, .25), (4.6, .65), (5.8, 0)])
    e = curva(t, [(1.6, 0), (3.0, .85), (4.4, 1), (5.7, 0)])
    pose = {"body": {"p": [0, .12 * math.sin(a), 0], "r": [-1.6 * (d + e) / 2, 3.5 * (e - d), 0]},
            "head": {"r": [-3 - 4 * math.sin(TAU * t / 2) * max(d, e) * .8, 5 * (e - d), 4 * (d - .5 * e)]}}
    for lado, s, k in (("right", 1, d), ("left", -1, e)):
        onda = math.sin(a + (0 if s > 0 else 1.4))
        pose[lado + "Arm"] = {"r": [3 + 25 * k + 2 * k * onda, -s * 16 * k, s * (2 + 15 * k)]}
        pose[lado + "Forearm"] = {"r": [5 + 50 * k + 5 * k * onda, -s * 18 * k, s * 6 * k]}
        pose[lado + "Hand"] = {"r": [14 * k + 6 * k * onda, -s * 35 * k, s * 14 * k]}
    copa_pose(pose, t, .8, 3.0)
    flor_pose(pose, 14 + 6 * math.sin(TAU * t / 6))
    return pose


def braco(m, pose, prev, lado, alvo, polo):
    """IK do braço até a mão chegar em `alvo` (mundo)."""
    a, f = lado + "Arm", lado + "Forearm"
    s = 1 if lado == "right" else -1
    M, t = m.world(pose)["body"]
    local = mv(mt(M), [alvo[i] - t[i] for i in range(3)])
    K.two_bone(m, pose, prev, a, f, list(m.bones[a]["pivot"]), local, polo, list(m.bones[f]["pivot"]),
               [s * 4.85, 10.4, -.1], [0, 0, 1], D.I3)


def trabalha(m, t, prev):
    """de joelhos sob a saia, cuida da terra: a direita afofa, a esquerda ampara; uma pausa para olhar."""
    a = TAU * t / 2
    pausa = curva(t, [(4.8, 0), (5.7, 1), (6.6, 1), (7.6, 0)])
    mexe = 1 - pausa
    queda = 6.1 - .3 * pausa
    sopro = math.sin(a - .5)
    pose = {"saia": {"p": [0, -queda, 0]},
            "barra": {"s": [1.2, (7.6 - queda) / 4.3, 1.14], "p": [0, 0, .4]},  # a barra assenta no chão
            "avental": {"r": [1.5, 0, 0], "s": [1, (15.0 - queda - .15) / (9.6 * .99), 1]},
            "cauda": {"r": [48, 0, 0], "p": [0, .7, 3.0], "s": [1.08, 1, 1.05]},
            "dobra": {"p": [0, -3.5, 4.3], "s": [1.22, 1, 1]},
            "dobra_alta": {"p": [0, -2.3, 3.4], "s": [1.14, 1.5, 1]},
            # a curva das costas é repartida: quadril, lombo, peito e pescoço
            "cintura": {"r": [-15 + 4 * pausa - .5 * math.sin(a), 0, 0]},
            "lombar": {"r": [-19 + 6 * pausa - .7 * sopro, 0, 0]},
            "body": {"r": [-24 + 8 * pausa - 1.2 * sopro, 2.5 * math.sin(a / 2) * mexe, 0]},
            "pescoco": {"r": [-9 + 3 * pausa, 0, 0]},
            "head": {"r": [35 - 13 * pausa + 2 * math.sin(a - 1.0), -4 * math.sin(a / 2) + 6 * pausa, 4 * pausa]}}
    for lado, s in (("right", 1), ("left", -1)):
        ang = a + (0 if s > 0 else math.pi)
        sobe = max(0, math.sin(ang))
        alvo = [s * (2.3 - .5 * math.cos(ang) * mexe), 2.3 + 1.8 * sobe * mexe + .8 * pausa,
                -9.2 - .8 * math.cos(ang) * mexe + .6 * pausa]
        # o ombro acompanha o gesto (1,6 px para baixo e para a frente): a mão chega à terra
        M = m.world(pose)["body"][0]
        desce = mv(mt(M), [0, -1.3, -.9])
        braco(m, pose, prev, lado, [alvo[k] - mv(M, desce)[k] for k in range(3)], [s * 1.0, .1, .6])
        pose[lado + "Arm"]["p"] = desce
        # mão: dedos descem para a terra, qualquer que seja o braço
        solto = m.world(pose)[lado + "Forearm"][0]
        quer = K.rot(18 - 30 * sobe * mexe, -s * 8, 0)
        K.set_rot(m, pose, lado + "Hand", D.mmul(mt(solto), quer), prev)
    copa_pose(pose, t, .9)
    flor_pose(pose, 12 + 8 * math.sin(TAU * t / 8))
    return pose


FUNCOES = {"idle": idle, "conversa": conversa, "trabalha": trabalha}


def clipes(m):
    for nome in CLIPES:
        dura = DURA[nome]
        ts = [round(i / FPS, 4) for i in range(int(dura * FPS))] + [dura]
        prev, poses = {}, []
        for t in ts[:-1]:
            prev = FUNCOES[nome](m, t, prev)
            poses.append(prev)
        poses.append(poses[0])
        m.clips[nome] = (dura, "loop", [(t, p, {}) for t, p in zip(ts, poses)])


def montado():
    K.SIZE = D.SIZE = 256
    GALHOS.clear()
    m = modelo()
    clipes(m)
    return m


# ================================================================ Vibrant Visuals
def aspereza(nome):
    if "neve" in nome:
        return 135
    if nome.startswith(("botao", "petala", "florzinha", "folha", "flor_", "musgo")):
        return 215
    return 242  # madeira e linho


def acabamento(m):
    """MER por material (sem metal, emissivo só no miolo) e brilho suave: no emissive_alpha, alpha alto = pouco."""
    rects, _ = D.pack(m)
    pasta = K.HERE / "textures"
    glow = Image.open(pasta / f"{NOME}_glow.png").convert("RGBA")
    mer = Image.new("RGBA", glow.size, (0, 0, 242, 255))
    for i, c in enumerate(m.cubes):
        for f in D.FACES:
            x, y, w, h = rects[(i, f)]
            mer.paste((0, 0, aspereza(c["name"]), 255), (x, y, x + w, y + h))
    px = glow.load()
    for y in range(glow.height):
        for x in range(glow.width):
            if px[x, y][3]:
                px[x, y] = px[x, y][:3] + (178,)
                mer.putpixel((x, y), (0, 26, 215, 255))
    glow.save(pasta / f"{NOME}_glow.png")
    mer.save(pasta / f"{NOME}_mer.png")
    arq = K.HERE / f"{NOME}.bbmodel"
    doc = json.loads(arq.read_text())
    for tex, img in ((doc["textures"][1], glow), (doc["textures"][2], mer)):
        tex["source"] = D.data_url(img)
    doc["visible_box"] = [3, 3.5, 1.25]
    arq.write_text(json.dumps(doc, indent=1))


def main():
    m = montado()
    K.write(m, CLIPES)
    acabamento(m)


if __name__ == "__main__":
    main()
