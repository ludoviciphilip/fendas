#!/usr/bin/env python3
"""Nuvem de Estimação (fendas:nuvem_estimacao). Frente = -Z, +X = direita da criatura, pivô no centro de baixo.

Alvo: desenho "nuvenzinha emburrada". Clipes: idle, surge, chove, incha, raio, some (fendas:estado 0..5) e
cansada (somado por cima quando fendas:cansada). Texturas normal, pálida e furiosa, cada uma com o seu brilho.
Rodar: (ulimit -S -v 3000000; /usr/bin/python3 art/blockbench/build_nuvem.py)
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
STEM = "nuvem_estimacao"
SIZE = 128
FPS = 24
TAU = 2 * math.pi
S = math.sin
ESC = (1.0, 1.02, .9)  # aplicado às caixas e pivôs no fim; a pintura usa as medidas do desenho
CLIPES = ("idle", "surge", "chove", "incha", "raio", "some", "cansada")
DUR = {"idle": 4.0, "surge": .6, "chove": 1.5, "incha": .6, "raio": .4, "some": .8, "cansada": 2.0}
LACO = {"idle", "chove", "cansada"}
VARIANTES = ("", "_palida", "_furiosa")

# ================================================================ paleta
# fio (contorno), sombra, meio, luz, topo; `azul*` = a banda azulada dos lados e de baixo
PAL = {
    "": dict(fio="20232f", sombra="272a37", meio="30333e", luz="3b3e4d", topo="474b60", azul="323857", azul2="2a2f4b",
             gota="5b8fd6", buraco="141019", olheira="2a121c", boca="0c0a10", sobr="3a3e50", sobr_luz="51566d",
             palp="3a3d4b", iris="e2262c", iris2="9c1420", miolo="ffd838", brilho="fff3a0"),
    "_palida": dict(fio="72757f", sombra="9b9ea9", meio="b7b9c2", luz="ccced5", topo="e0e1e6", azul="a7abc0", azul2="9195aa",
                    gota="a9c4e8", buraco="b5626c", olheira="bb8e98", boca="79505c", sobr="b9bbc3", sobr_luz="dcdde2",
                    palp="c6c8cf", iris="8e3440", iris2="6e2630", miolo="d98f8c", brilho="ecc4bc"),
    "_furiosa": dict(fio="151621", sombra="1c1e2a", meio="242632", luz="2f3141", topo="3c4057", azul="2a2e55", azul2="1f2241",
                     gota="7fc4ff", buraco="26050a", olheira="8a1018", boca="030205", sobr="353849", sobr_luz="5a607c",
                     palp="2d2f3d", iris="ff3a26", iris2="d81420", miolo="ffee50", brilho="ffffe0"),
}


class Tinta:
    """contexto de um texel: face, coordenadas na face, ponto no modelo e nome da caixa."""
    def __init__(self, pal, var, f, u, v, W, H, p, nome=""):
        self.nome = nome
        self.pal, self.var, self.f, self.u, self.v, self.W, self.H, self.p = pal, var, f, u, v, W, H, p

    def c(self, nome):
        return hexc(self.pal[nome])


def degrau(a, passo=1.6):
    """número 0..2 que muda em degraus ao longo de um eixo: borda dentada sem ruído."""
    return (0, 1, 1, 0, 2, 1, 0, 0, 1, 2, 0, 1)[int(math.floor(a / passo)) % 12]


def nuvem(t):
    """um tom por face, fio de 1 px embaixo e à direita, fio de luz em cima; banda azulada nos lados."""
    x, y, z = t.p
    f, u, v, W, H = t.f, t.u, t.v, t.W, t.H
    fino = W > 2 and H > 2
    claro = t.nome in CLARAS
    if f == "up":
        if fino and (v == H - 1 or u == W - 1):
            return t.c("meio")
        return t.c("topo" if claro or y > 11 else "luz")
    if f == "down":  # a barriga vista pelo inimigo: clara na borda, sombra no miolo, gomos acesos num canto só
        anel = max(abs(x) / 9.0, abs(z) / 6.0)
        if fino and v == H - 1:
            return t.c("sombra")
        if fino and (u == 0 or v == 0) and y < 1.0:
            return t.c("luz")
        return t.c("azul" if anel > .8 else "meio" if y < 1.0 else "azul2" if anel > .45 else "sombra")
    if fino and (v == H - 1 or u == W - 1):
        return t.c("fio" if f == "north" and y < 3.0 else "sombra")
    if fino and v == 0 and claro:
        return t.c("topo")
    lado = f in ("east", "west")
    a = z if lado else x
    limite = 4.6 - degrau(a + (0 if lado else .7)) * .65
    if y < limite:
        if lado or abs(x) > 6.6:
            return t.c("azul" if y > 2.2 + degrau(a + 3) * .4 else "azul2")
        return t.c("sombra")
    return t.c("luz" if claro else "meio")


# caixas um tom mais claras: separam os blocos sem riscar o corpo de listras
CLARAS = {"andar3_l", "cume", "g_a", "g_d", "g_e", "g_g", "g_i", "g_k", "g_n", "calombo_r", "calombo_f", "l_c", "l_f",
          "r_c", "r_f", "costas_alto"}


# pontinhos d'água presos no corpo (ponto no modelo)
GOTAS = ((10.4, 3.6, -.6), (-10.4, 5.1, 1.2), (-9.3, 6.6, -.4), (6.3, 3.0, -7.0), (-5.6, 3.6, -7.0), (-7.0, 2.4, -6.8),
         (7.6, 8.2, -.8), (-6.4, 8.6, 2.0), (-10.1, 2.6, -2.8), (3.6, 4.6, 8.0), (-4.2, .35, -2.0), (4.6, .2, 1.6))


def molhado(t):
    x, y, z = t.p
    for g in GOTAS:
        if abs(x - g[0]) <= .34 and abs(y - g[1]) <= .34 and abs(z - g[2]) <= .34:
            return t.c("gota")
    return nuvem(t)


def rosto(t):
    """a frente: órbitas fundas, olheiras, as sombras dos lados do queixo."""
    if t.f != "north":
        return nuvem(t)
    x, y, _ = t.p
    ax = abs(x)
    if 1.0 < ax < 4.8 and 4.0 < y < 6.8:  # órbita com os cantos cortados
        canto = (ax < 1.5 or ax > 4.3) and (y < 4.5 or y > 6.3)
        if not canto:
            if y < 4.5:
                return t.c("olheira")
            return t.c("buraco")
    if t.var == "_palida" and 1.3 < ax < 4.4 and 3.4 < y <= 4.0:
        return t.c("olheira")
    return molhado(t)


def sobrancelha(t):
    f, u, v, W, H = t.f, t.u, t.v, t.W, t.H
    if f == "up":
        return t.c("sobr_luz")
    if f == "down":
        return t.c("fio")
    if W > 2 and H > 2 and (v == H - 1 or u == W - 1):
        return t.c("fio")
    if v == 0:
        return t.c("sobr_luz")
    return t.c("sobr")


def palpebra(t):
    if t.f == "down" or t.v == t.H - 1:
        return t.c("fio")
    if t.v == t.H - 2:
        return t.c("sobr_luz")
    return t.c("palp")


def pupila(lado):
    """íris vermelha com o miolo amarelo no canto de cima, virado para o nariz. Acende (camada de brilho)."""
    mapa = ("rMMrrr",
            "rMBMrr",
            "rMMMrr",
            "rrMMrr",
            "drrrrd",
            "dddddd")

    def p(t):
        if t.f != "north":
            return t.c("buraco")
        u = min(5, t.u * 6 // t.W)
        if lado < 0:
            u = 5 - u
        ch = mapa[min(5, t.v * 6 // t.H)][u]
        cor = t.c({"r": "iris", "d": "iris2", "M": "miolo", "B": "brilho"}[ch])
        if t.var == "_palida":
            return cor
        return (cor, True)
    return p


def boca(t):
    """boca pequena virada para baixo, recortada."""
    mapas = {"": (".XXXX.", "XX..XX", "X....X"), "_palida": ("..XX..", ".XooX.", "......"),
             "_furiosa": (".XXXX.", "XXXXXX", "X....X")}
    if t.f != "north":
        return None
    m = mapas[t.var]
    ch = m[min(2, t.v * 3 // t.H)][min(5, t.u * 6 // t.W)]
    return None if ch == "." else t.c("boca" if ch == "X" else "iris2")


# ================================================================ modelo
def montado():
    m = D.Model(STEM)
    m.bone("root", None, (0, 0, 0))
    m.bone("corpo", "root", (0, 5.0, 0))
    m.bone("topo", "corpo", (0, 9.2, 0))
    m.bone("lobo_r", "corpo", (8.0, 4.2, 0))
    m.bone("lobo_l", "corpo", (-8.0, 4.2, 0))
    for s, n in ((1, "r"), (-1, "l")):
        m.bone("sobr_" + n, "corpo", (s * 3.05, 6.85, -7.4), rest=(0, 0, s * 18))
        m.bone("pupila_" + n, "corpo", (s * 2.85, 5.2, -7.0))
        m.bone("palp_" + n, "corpo", (s * 2.9, 8.2, -6.7))
    m.bone("boca", "corpo", (0, 3.3, -7.1))

    def b(bone, nome, x0, x1, y0, y1, z0, z1, paint=molhado, ppu=2):
        m.box(bone, nome, (x0, y0, z0), (x1, y1, z1), paint)
        m.cubes[-1]["ppu"] = ppu

    # ---------------- miolo em andares: degraus de pelo menos 1 px, para o contorno e não em fatias
    b("corpo", "nucleo", -8.0, 8.0, 2.0, 7.9, -5.9, 5.9)
    b("corpo", "rosto", -7.2, 7.2, 1.7, 8.4, -7.0, -5.8, rosto)
    b("corpo", "base", -8.7, 8.7, 1.1, 3.0, -6.1, 5.6)
    b("corpo", "cinta", -9.6, 9.6, 2.4, 4.9, -4.7, 4.7)
    b("corpo", "meio", -8.9, 8.9, 4.7, 6.5, -5.0, 4.9)
    b("corpo", "ombro", -7.7, 7.7, 6.3, 8.1, -5.8, 6.1)
    b("corpo", "andar3_r", 1.6, 6.5, 6.9, 9.3, -4.6, 5.2)
    b("corpo", "andar3_l", -6.6, -2.2, 6.9, 10.0, -5.3, 4.2)
    b("corpo", "testa", -3.0, 2.4, 7.4, 9.5, -6.5, -3.4)
    b("corpo", "costas", -5.8, 5.6, 2.3, 7.5, 5.7, 7.4)
    b("corpo", "costas_baixo", -8.0, 8.0, 1.5, 4.2, 4.9, 6.6)
    b("corpo", "costas_meio", -3.6, 3.2, 3.2, 6.6, 7.2, 8.2)
    b("corpo", "costas_alto", -1.0, 6.6, 6.0, 8.8, 4.6, 6.8)
    b("corpo", "queixo", -2.2, 2.2, 0.0, 2.3, -7.6, -4.8)
    b("corpo", "bochecha_r", 5.0, 8.1, 1.4, 3.9, -6.6, -4.9)
    b("corpo", "bochecha_l", -8.1, -5.0, 1.4, 3.3, -6.6, -4.9)
    # ---------------- barriga (o jogador vê de baixo): gomos de alturas diferentes
    b("corpo", "barriga", -7.4, 7.4, .7, 1.3, -5.0, 4.8)
    b("corpo", "gomo1", -6.6, -2.5, .3, 1.0, -3.9, .5)
    b("corpo", "gomo2", 2.4, 7.0, .25, 1.05, -1.6, 3.9)
    b("corpo", "gomo3", -3.2, 2.0, .1, .95, 1.0, 4.4)
    b("corpo", "gomo4", -1.3, 3.1, .4, 1.15, -4.6, -1.9)
    b("corpo", "gomo5", -7.9, -5.3, .55, 1.4, 1.4, 4.0)
    # ---------------- topo
    b("topo", "andar4", -3.6, 3.8, 8.2, 11.0, -3.9, 3.6)
    b("topo", "cume", -2.2, 2.4, 10.7, 12.5, -3.2, 2.2)
    b("topo", "cume_tras", -1.2, 3.7, 10.6, 11.6, 1.4, 4.0)
    b("topo", "calombo_r", 4.3, 6.2, 9.0, 10.5, -3.0, .2)
    b("topo", "calombo_l", -6.0, -4.2, 9.0, 10.1, -1.0, 3.0)
    b("topo", "calombo_f", -4.0, -1.6, 9.4, 10.3, -5.0, -3.4)
    # ---------------- gomos de couve-flor: quebram as linhas compridas dos andares
    for bone, nome, caixa in (
            ("corpo", "g_a", (-8.0, -5.6, 7.4, 9.2, -3.6, -1.0)), ("topo", "g_b", (-6.5, -4.1, 9.2, 10.6, -2.6, -.4)),
            ("corpo", "g_c", (-8.8, -6.5, 6.4, 8.5, .4, 2.8)), ("topo", "g_d", (-3.9, -1.7, 10.4, 11.7, .0, 2.4)),
            ("corpo", "g_e", (-7.3, -4.9, 8.2, 10.0, 1.9, 4.6)), ("corpo", "g_f", (-9.3, -7.4, 5.4, 7.5, 2.8, 5.2)),
            ("corpo", "g_g", (5.4, 7.7, 7.5, 9.1, -4.4, -2.0)), ("corpo", "g_h", (6.8, 8.7, 6.5, 8.3, 1.4, 4.0)),
            ("topo", "g_i", (3.1, 5.6, 9.4, 11.3, -1.3, 1.3)), ("corpo", "g_j", (-6.6, -3.9, 5.8, 8.7, 5.2, 7.5)),
            ("corpo", "g_k", (.8, 3.5, 8.5, 10.2, 3.2, 5.6)), ("corpo", "g_l", (-3.0, .2, 1.1, 3.6, 6.4, 8.5)),
            ("topo", "g_m", (-3.1, -1.0, 9.4, 10.8, -4.9, -2.8)), ("corpo", "g_n", (3.6, 6.4, 4.0, 5.9, 6.0, 7.9))):
        x0, x1, y0, y1, z0, z1 = caixa
        b(bone, nome, x0, x1, y0, y1, z0, z1)
    # ---------------- cachos dos lados (o lado -X é o mais encaroçado no desenho)
    b("lobo_r", "r_a", 8.4, 10.1, 2.9, 6.0, -3.8, 2.6)
    b("lobo_r", "r_b", 8.2, 10.6, 2.0, 4.1, -1.2, 4.4)
    b("lobo_r", "r_c", 7.7, 9.5, 5.6, 7.1, -1.0, 3.6)
    b("lobo_r", "r_d", 8.6, 10.3, 1.7, 3.2, -4.6, -1.8)
    b("lobo_r", "r_e", 7.4, 9.1, 1.1, 2.5, 2.2, 5.6)
    b("lobo_r", "r_f", 6.8, 8.4, 7.0, 8.7, -3.2, .6)
    b("lobo_l", "l_a", -10.2, -8.4, 2.8, 6.2, -3.4, 2.2)
    b("lobo_l", "l_b", -10.8, -8.2, 2.1, 4.3, -.8, 4.2)
    b("lobo_l", "l_c", -9.7, -7.7, 5.7, 7.4, -2.6, 1.4)
    b("lobo_l", "l_d", -10.4, -8.6, 1.6, 3.1, -4.8, -2.0)
    b("lobo_l", "l_e", -9.2, -7.4, 1.0, 2.6, 2.4, 5.4)
    b("lobo_l", "l_f", -8.6, -6.6, 7.1, 8.8, .4, 4.0)
    b("lobo_l", "l_g", -10.0, -8.5, 4.4, 5.6, 2.0, 5.0)
    b("lobo_l", "l_h", -8.8, -7.2, 5.9, 8.0, -4.8, -2.4)
    # ---------------- rosto
    for s, n in ((1, "r"), (-1, "l")):
        cx = s * 3.05
        b("sobr_" + n, "sobr_" + n, cx - 2.2, cx + 2.2, 5.95, 7.75, -8.25, -6.8, sobrancelha)
        px = s * 2.85
        b("pupila_" + n, "pupila_" + n, px - .8, px + .8, 4.45, 5.95, -7.12, -6.9, pupila(s), ppu=4)
        a, z = sorted((s * 1.1, s * 4.7))
        b("palp_" + n, "palp_" + n, a, z, 6.2, 8.3, -6.95, -6.45, palpebra)
    b("boca", "boca", -1.8, 1.8, 2.45, 4.25, -7.12, -7.02, boca)
    for c in m.cubes:
        c["frm"] = [round(v * e, 3) for v, e in zip(c["frm"], ESC)]
        c["to"] = [round(v * e, 3) for v, e in zip(c["to"], ESC)]
    for osso in m.bones.values():
        osso["pivot"] = [round(v * e, 3) for v, e in zip(osso["pivot"], ESC)]
    clipes(m)
    return m


# ================================================================ clipes
REPOUSO = dict(y=0.0, x=0.0, sx=1.0, sy=1.0, sz=1.0, rx=0.0, rz=0.0, ry=0.0,
               raiva=0.0, sr=0.0, sl=0.0, px=0.0, py=0.0, pe=1.0, lr=0.0, ll=0.0, bx=1.0, by=1.0, bdy=0.0,
               lob=0.0, loby=0.0, lobs=1.0, topo=0.0)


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


def pose_de(q):
    pose = {"root": {"p": [q["x"], q["y"], 0]},
            "corpo": {"r": [q["rx"], q["ry"], q["rz"]], "s": [q["sx"], q["sy"], q["sz"]]},
            "topo": {"p": [0, q["topo"], 0]},
            "lobo_r": {"p": [q["lob"], q["loby"], 0], "s": [q["lobs"]] * 3},
            "lobo_l": {"p": [-q["lob"], q["loby"], 0], "s": [q["lobs"]] * 3},
            "boca": {"s": [q["bx"], q["by"], 1], "p": [0, q["bdy"], 0]}}
    for s, n, sobe, palp in ((1, "r", q["sr"], q["lr"]), (-1, "l", q["sl"], q["ll"])):
        pose["sobr_" + n] = {"r": [0, 0, s * q["raiva"]], "p": [0, sobe, 0]}
        pose["pupila_" + n] = {"p": [q["px"], q["py"], -.04 * (q["pe"] - 1)], "s": [q["pe"], q["pe"], 1]}
        # a pálpebra mora dentro do rosto: sai para a frente e desce
        pose["palp_" + n] = {"p": [0, -2.2 * palp, -.32 * min(1.0, max(0.0, palp) * 6)]}
    return pose


def q_idle(t):
    a = TAU * t / DUR["idle"]
    q = trilha(t, ((0, {}),
                   (.45, {}),
                   # uma sobrancelha sobe, a outra vem atrás, desconfiada
                   (.62, {"sr": 1.7, "raiva": -8, "py": .1}, "out"), (.95, {}),
                   (1.1, {"sl": 1.5}, "out"), (1.4, {}),
                   (1.6, {"sr": 0, "sl": 0, "raiva": 0, "py": 0}),
                   # revira os olhos: para o lado, para cima, volta pelo outro, sem pressa nenhuma
                   (1.78, {"px": .85, "lr": .12, "ll": .12}),
                   (1.98, {"px": .55, "py": .7, "sr": 1.5, "sl": 1.5, "raiva": -12}),
                   (2.22, {"px": -.55, "py": .75}),
                   (2.42, {"px": -.85, "py": 0, "sr": 0, "sl": 0}),
                   (2.6, {"px": 0, "raiva": 0, "lr": 0, "ll": 0}),
                   # BUFA: enche, segura, solta de uma vez e murcha
                   (2.95, {"sx": 1.09, "sy": 1.1, "sz": 1.09, "lob": .25, "bx": .7, "by": .8, "bdy": .2, "raiva": 8, "y": .7,
                           "lr": .2, "ll": .2, "topo": .3}),
                   (3.08, {"sy": 1.12}),
                   (3.2, {"sx": 1.08, "sy": .84, "sz": 1.0, "lob": .4, "loby": -.4, "bx": 1.35, "by": 1.55, "bdy": -.2,
                          "raiva": -4, "y": -.7, "lr": .7, "ll": .7, "topo": -.5}, "in"),
                   (3.45, {"sx": .98, "sy": 1.02, "sz": 1.0, "lob": -.1, "loby": .1, "y": .1, "topo": .2}, "out"),
                   (3.75, {"sx": 1.0, "sy": 1.0, "lob": 0, "loby": 0, "bx": 1, "by": 1, "bdy": 0, "raiva": 0, "lr": 0,
                           "ll": 0, "y": 0, "topo": 0}),
                   (4.0, {})))
    q["y"] += .55 * S(a * 2)
    q["sy"] += .018 * S(a * 3)
    q["sx"] -= .012 * S(a * 3)
    q["rz"] += 1.6 * S(a)
    q["topo"] += .15 * S(a * 2 - .8)
    q["loby"] += .12 * S(a * 2 - 1.3)
    return q


def q_chove(t):
    """faz por obrigação: meio de olho fechado, olhando o relógio, espremendo a água em dois tempos."""
    a = TAU * t / DUR["chove"]
    aperto = max(0.0, S(a * 2)) ** 1.5  # duas espremidas por volta
    q = dict(REPOUSO)
    q.update(rx=-7 + 1.5 * aperto, y=.35 * S(a), rz=2.2 * S(a),
             sx=1.0 + .045 * aperto, sy=1.0 - .075 * aperto, sz=1.0 + .03 * aperto,
             raiva=-7 + 5 * aperto, lr=.36 + .12 * aperto, ll=.36 + .12 * aperto,
             px=.55 * S(a), py=-.15, bx=1.0 + .2 * aperto, by=1.0 - .25 * aperto,
             lob=.45 * aperto, loby=-.25 * aperto + .15 * S(a), topo=-.3 * aperto, sr=.15 * S(a), sl=-.15 * S(a))
    return q


def q_surge(t):
    fim = q_idle(0)
    q = trilha(t, ((0, {"sx": .08, "sy": .08, "sz": .08, "y": 1.0, "lr": 1, "ll": 1, "lob": -3.5, "lobs": .2, "topo": -2.0}),
                   # POF: estoura grande e achatada
                   (.13, {"sx": 1.3, "sy": .78, "sz": 1.25, "y": -.4, "lob": .4, "lobs": 1.2, "topo": .2}, "out"),
                   (.23, {"sx": .86, "sy": 1.22, "sz": .9, "y": 1.6, "lob": -.3, "lobs": .9, "topo": .4}),
                   (.33, {"sx": 1.07, "sy": .94, "sz": 1.04, "y": -.3, "lob": .2, "lobs": 1.05, "topo": -.2}),
                   # abre os olhos, pisca de surpresa... e lembra que está emburrada
                   (.39, {"sx": 1.0, "sy": 1.0, "sz": 1.0, "y": 0, "lob": 0, "lobs": 1, "topo": 0,
                          "lr": 0, "ll": 0, "sr": 1.1, "sl": 1.1, "raiva": -14, "pe": .8}, "out"),
                   (.46, {}),
                   (.53, {"sr": -.45, "sl": -.45, "raiva": 10, "pe": 1.0, "sy": .95, "sx": 1.03}, "in"),
                   (.6, {**{k: fim[k] for k in REPOUSO}})))
    return q


def q_incha(t):
    q = trilha(t, ((0, {}),
                   (.1, {"sx": 1.04, "sy": .86, "sz": 1.02, "y": -.8, "raiva": 8, "sr": -.2, "sl": -.2, "lr": .2, "ll": .2}, "out"),
                   (.27, {"sx": 1.18, "sy": 1.17, "sz": 1.17, "y": .7, "lob": .3, "lobs": 1.1, "topo": .25, "raiva": 12,
                          "sr": -.3, "sl": -.3, "lr": 0, "ll": 0, "pe": 1.45, "bx": 1.35, "by": .9}, "out"),
                   (.42, {"sx": 1.22, "sy": 1.21, "sz": 1.21, "y": 1.1, "lob": .4, "lobs": 1.15, "topo": .3, "pe": 1.55}),
                   (.6, {"sx": 1.3, "sy": 1.28, "sz": 1.27, "y": 1.5, "lob": .45, "lobs": 1.2, "topo": .4, "raiva": 14,
                         "pe": 1.65, "bx": 1.5}, "in")))
    # treme cada vez mais, um quadro para cada lado
    forca = suave((t - .1) / .45)
    sinal = 1 if int(round(t * FPS)) % 2 else -1
    q["x"] += .75 * forca * sinal
    q["rz"] += 3.0 * forca * sinal
    q["topo"] += .12 * forca * -sinal
    return q


def q_raio(t):
    ini = q_incha(DUR["incha"])
    fim = q_chove(0)
    return trilha(t, ((0, ini),
                      # COICE: dispara para cima, achatada, de olho fechado e boca aberta
                      (.083, {"x": 0, "rz": 0, "y": 6.2, "rx": 16, "sx": 1.34, "sy": .68, "sz": 1.28, "lob": .45, "loby": -.6,
                              "lr": 1.0, "ll": 1.0, "pe": 1.0, "bx": 1.1, "by": 2.1, "bdy": -.3, "topo": -1.0, "raiva": -8,
                              "sr": .9, "sl": .9}, "out"),
                      (.17, {"y": 7.0, "rx": 9, "sx": .8, "sy": 1.02, "sz": .82, "lob": -.7, "loby": .4, "lobs": .9,
                             "topo": .35}),
                      (.27, {"y": 2.6, "rx": -3, "sx": .87, "sy": .84, "sz": .87, "lob": -.6, "loby": -.3, "lobs": .9,
                             "lr": .65, "ll": .3, "bx": .9, "by": 1.1, "bdy": 0, "raiva": -12, "sr": .3, "sl": -.2}),
                      (.4, {**{k: fim[k] for k in REPOUSO}})))


def q_some(t):
    return trilha(t, ((0, {}),
                      # um último suspiro de quem já vai tarde
                      (.2, {"sx": 1.08, "sy": 1.12, "sz": 1.08, "y": 1.2, "raiva": -28, "sr": .5, "sl": .5, "lr": .4, "ll": .4,
                            "py": .4, "bx": .8}),
                      (.42, {"sx": 1.14, "sy": .66, "sz": 1.08, "y": -.8, "lob": .2, "loby": -1.3, "topo": -1.0, "lr": .8,
                             "ll": .8, "sr": -.5, "sl": -.5, "raiva": -34, "py": 0, "by": 1.3, "bdy": -.3}, "in"),
                      (.62, {"sx": .82, "sy": .36, "sz": .8, "y": -2.4, "lob": -1.6, "loby": -2.2, "lobs": .7, "topo": -2.2,
                             "lr": 1, "ll": 1}),
                      (.8, {"sx": .02, "sy": .02, "sz": .02, "y": -3.4, "lob": -4, "lobs": .1}, "in")))


def q_cansada(t):
    """somada por cima de idle/chove: menor, caída, sobrancelhas viradas e pálpebra pesada."""
    a = TAU * t / DUR["cansada"]
    q = dict(REPOUSO)
    q.update(sx=.87 + .012 * S(a), sy=.85 - .015 * S(a), sz=.87, y=-.9 + .25 * S(a), rz=1.5 * S(a),
             raiva=-34, sr=-.1, sl=-.25, lr=.24, ll=.24, py=-.2, loby=-.7, lob=-.15, topo=-.6, bx=.9, bdy=-.1)
    return q


QFN = {"idle": q_idle, "surge": q_surge, "chove": q_chove, "incha": q_incha, "raio": q_raio, "some": q_some,
       "cansada": q_cansada}


def tempos(dura):
    n = int(round(dura * FPS))
    return [round(i / FPS, 4) for i in range(n)] + [dura]


def clipes(m):
    for nome in CLIPES:
        dura = DUR[nome]
        m.clips[nome] = (dura, "loop" if nome in LACO else "hold", [(t, pose_de(QFN[nome](t))) for t in tempos(dura)])


# ================================================================ pintura e atlas
def dims(c, f):
    dx, dy, dz = (c["to"][i] - c["frm"][i] for i in range(3))
    w, h = {"north": (dx, dy), "south": (dx, dy), "east": (dz, dy), "west": (dz, dy), "up": (dx, dz), "down": (dx, dz)}[f]
    ppu = c["ppu"]
    return max(1, round(w * ppu)), max(1, round(h * ppu))


def ponto(c, f, u, v, W, H):
    """ponto do modelo no centro do texel (convenção do Blockbench para UV por face)."""
    (x0, y0, z0), (x1, y1, z1) = c["frm"], c["to"]
    a, b = (u + .5) / W, (v + .5) / H
    x0, x1 = x0 / ESC[0], x1 / ESC[0]
    y0, y1 = y0 / ESC[1], y1 / ESC[1]
    z0, z1 = z0 / ESC[2], z1 / ESC[2]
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


def coberto(m, c, p, f):
    """o texel está enterrado em outra caixa do MESMO osso (nunca aparece)."""
    p = [v * e for v, e in zip(p, ESC)]
    eixo, s = {"north": (2, -1), "south": (2, 1), "east": (0, 1), "west": (0, -1), "up": (1, 1), "down": (1, -1)}[f]
    q = list(p)
    q[eixo] += s * .02
    return any(o is not c and o["bone"] == c["bone"] and o["paint"] is not boca and
               all(o["frm"][i] < q[i] < o["to"][i] for i in range(3)) for o in m.cubes)


def pinta(m):
    """cada face vira um bloco (normal, pálida, furiosa); faces iguais dividem o mesmo lugar no atlas."""
    blocos, onde = {}, {}
    for i, c in enumerate(m.cubes):
        for f in FACES:
            W, H = dims(c, f)
            if all(coberto(m, c, ponto(c, f, u, v, W, H), f) for v in range(H) for u in range(W)):
                W, H = 2, 2
                px = tuple(tuple((hexc(PAL[var]["sombra"]), False) for _ in range(4)) for var in VARIANTES)
            else:
                px = tuple(tuple(texel(c["paint"](Tinta(PAL[var], var, f, u, v, W, H, ponto(c, f, u, v, W, H), c["name"])))
                                 for v in range(H) for u in range(W)) for var in VARIANTES)
            chave = (W, H, px)
            blocos.setdefault(chave, None)
            onde[(i, f)] = chave
    return blocos, onde


def texel(col):
    if col is None:
        return None
    if len(col) == 2:
        return (col[0], True)
    return (col, False)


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
    """tenta a densidade cheia e vai baixando só a do corpo até caber."""
    for ppu_corpo in (2, 1.75, 1.5, 1.25, 1):
        for c in m.cubes:
            if c["paint"] in (molhado,):
                c["ppu"] = ppu_corpo
        blocos, onde = pinta(m)
        usado = empacota(blocos)
        if usado is not None:
            return blocos, onde, usado, ppu_corpo
    raise SystemExit("não coube no atlas")


# ================================================================ gravação
def write(m):
    uid = lambda *a: str(uuid.uuid5(uuid.NAMESPACE_URL, "/".join((STEM,) + a)))
    blocos, onde, usado, ppu = atlas(m)
    imgs = {}
    for k, var in enumerate(VARIANTES):
        color, glow = (Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0)) for _ in range(2))
        mer = Image.new("RGBA", (SIZE, SIZE), (0, 0, 230, 255))
        for (W, H, px), (x, y) in blocos.items():
            for n, t in enumerate(px[k]):
                if t is None:
                    continue
                pos = (x + n % W, y + n // W)
                color.putpixel(pos, t[0] + (255,))
                if t[1]:
                    glow.putpixel(pos, t[0] + (255,))
                    mer.putpixel(pos, (0, 230, 230, 255))
        imgs[var] = (color, glow, mer)

    (HERE / "textures").mkdir(exist_ok=True)
    for var, (color, glow, mer) in imgs.items():
        color.save(HERE / "textures" / f"{STEM}{var}.png")
        glow.save(HERE / "textures" / f"{STEM}{var}_glow.png")
        mer.save(HERE / "textures" / f"{STEM}{var}_mer.png")

    elements = []
    for i, c in enumerate(m.cubes):
        faces = {}
        for f in FACES:
            W, H, _ = onde[(i, f)]
            x, y = blocos[onde[(i, f)]]
            faces[f] = {"uv": [x, y, x + W, y + H], "texture": 0}
        elements.append({"uuid": uid("cube", c["name"]), "name": c["name"], "type": "cube", "color": 0,
                         "from": c["frm"], "to": c["to"], "origin": m.bones[c["bone"]]["pivot"],
                         "box_uv": False, "faces": faces})
    groups = [{"uuid": uid("bone", n), "name": n, "origin": b["pivot"], "rotation": b["rest"], "color": 0,
               "export": True, "visibility": True, "isOpen": False} for n, b in m.bones.items()]

    def node(n):
        kids = [node(k) for k, b in m.bones.items() if b["parent"] == n]
        kids += [uid("cube", c["name"]) for c in m.cubes if c["bone"] == n]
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
    for k, (img, suf) in enumerate(zip(imgs[""], ("", "_glow", "_mer"))):
        textures.append({"uuid": uid("tex", suf), "name": STEM + suf, "id": str(k), "width": SIZE, "height": SIZE,
                         "uv_width": SIZE, "uv_height": SIZE, "source": data_url(img),
                         "render_mode": "emissive" if suf == "_glow" else "default", "render_sides": "auto",
                         "visible": True, "internal": True, "saved": False, "particle": False,
                         "use_as_default": k == 0, "path": "", "relative_path": ""})
    doc = {"meta": {"format_version": "5.0", "model_format": "bedrock", "box_uv": False}, "name": STEM,
           "model_identifier": f"geometry.fendas.{STEM}", "visible_box": [3, 3, .5],
           "resolution": {"width": SIZE, "height": SIZE}, "elements": elements, "groups": groups,
           "outliner": [node("root")], "textures": textures, "animations": anims}
    (HERE / f"{STEM}.bbmodel").write_text(json.dumps(doc, indent=1))
    (HERE / f"{STEM}.json").write_text(json.dumps({
        "entity": STEM, "generator": "art_enemies", "geometry_identifier": f"geometry.fendas.{STEM}",
        "animations": list(CLIPES),
        "textures": {"color": STEM, "glow": f"{STEM}_glow", "mer": f"{STEM}_mer"}}, indent=2) + "\n")
    lo = [min(c["frm"][i] for c in m.cubes) for i in range(3)]
    hi = [max(c["to"][i] for c in m.cubes) for i in range(3)]
    print(f"{STEM}: {len(elements)} caixas, {hi[0] - lo[0]:.1f} x {hi[1] - lo[1]:.1f} x {hi[2] - lo[2]:.1f} px "
          f"(larg x alt x fundo), base y={lo[1]}, atlas {usado}/{SIZE}, corpo {ppu} px/unidade")


if __name__ == "__main__":
    write(montado())
