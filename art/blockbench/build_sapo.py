#!/usr/bin/env python3
"""Sapo do Brejo (fendas:sapo_brejo), criatura conjurada de magia/sapo.ts. Frente = -Z, direita = +X.

Alvo: desenho "Luz do brejo". Contrato: clipes idle, surge, pulo, lingua, engole, cheio, cospe, some
(fendas:estado 0..7). A língua (ossos lingua e lingua_ponta) é esticada em molang por gen_sapo.py.
Rodar: (ulimit -S -v 3000000; /usr/bin/python3 art/blockbench/build_sapo.py)
"""
import json
import math
import sys

sys.dont_write_bytecode = True
import bandidos_kit as K
import build_dis_desbotados as D
from build_dis_desbotados import hexc, mmul, mt, mv, euler

TAU = 2 * math.pi
S, C = math.sin, math.cos
CLIPES = ("idle", "surge", "pulo", "lingua", "engole", "cheio", "cospe", "some")
DUR = {"idle": 4.0, "surge": .8, "pulo": .6, "lingua": .7, "engole": .6, "cheio": .8, "cospe": .7, "some": .8}
LACO = {"idle", "cheio"}


# ================================================================ rig com escala de osso
class Sapo(K.Rig):
    def world(self, pose):
        out = {}

        def get(n):
            if n in out:
                return out[n]
            b = self.bones[n]
            M, t = get(b["parent"]) if b["parent"] else (D.I3, [0, 0, 0])
            a = pose.get(n, {})
            R = euler([r + s for r, s in zip(b["rest"], a.get("r", (0, 0, 0)))])
            s = a.get("s", (1, 1, 1))
            R = [[R[i][j] * s[j] for j in range(3)] for i in range(3)]
            pos, piv = a.get("p", (0, 0, 0)), b["pivot"]
            rp = mv(R, piv)
            local = [piv[i] + pos[i] - rp[i] for i in range(3)]
            out[n] = (mmul(M, R), [x + y for x, y in zip(mv(M, local), t)])
            return out[n]
        for n in self.bones:
            get(n)
        return out


# ================================================================ pintura
PELE = ["0e1712", "1e2b23", "2b3b31", "384b3f", "5f806e"]  # contorno, sombra, meio, luz, brilho molhado
PINTA = ["8dba9a", "567562"]
CLARO = ["5c8558", "84b478", "aedc9c", "cdf4b4"]
BOCA = ["1c0609", "3a0e14", "5e1b23"]


def lit(c):
    return (c, True)


def pele(seed=0, pinta=True, brilho=True, barriga=0, frente_clara=0.0, tom=0):
    """pele verde quase preta: um tom por face, contorno de 1 px, fio molhado em cima, poucas pintas 2x2.
    `barriga` = linhas claras no pé das faces laterais, com a borda em degraus."""
    def p(f, u, v, W, H):
        i = {"up": 3, "north": 2, "south": 2, "east": 2, "west": 2, "down": 1}[f]
        if barriga and f in ("east", "west", "north"):
            # u=0 da face leste é o fundo (+Z); da oeste é a frente
            k = u / max(1, W - 1)
            perto = (k if f == "east" else 1 - k) if f != "north" else 1.0
            alto = barriga + round(frente_clara * barriga * max(0, perto - .45) * 2)
            dente = (0, 1, 1, 0, 2, 1, 0, 0)[(u // 2 + seed) % 8]
            d = H - 1 - v
            if d < alto - dente:
                return hexc(CLARO[0 if d == 0 else 2 if d > 1 else 1])
            if d == alto - dente:
                return hexc(PELE[1])
        if W > 3 and H > 3:
            if f != "up" and (v == H - 1 or u == W - 1):
                return hexc(PELE[0])
            if f == "up" and (v == H - 1 or u == W - 1):
                return hexc(PELE[2])
            if f == "up":
                # reflexo molhado: dois traços curtos
                if brilho and W > 7 and H > 5 and (v == 2 and 2 <= u < W // 2 or v == 4 and 2 <= u < 4):
                    return hexc(PELE[4])
                if v == 0 or u == 0:
                    return hexc(PELE[3])
            elif v == 0:
                return hexc(PELE[3])
            elif f != "down" and v > H * .7:
                i = 1
        if pinta and W > 4 and H > 4 and f != "down":
            r = D.rnd(u // 2, v // 2, seed, D.FACES.index(f))
            if r < .07 and 0 < u < W - 2 and 1 < v < H - 2:
                return hexc(PINTA[0 if r < .03 else 1])
            if r > .93:
                i = max(1, i - 1)
        return hexc(PELE[min(4, i + tom)])
    return p


def claro(seed=0, aceso=False):
    """barriga e queixo: verde pálido, três tons e contorno."""
    def p(f, u, v, W, H):
        if W > 3 and H > 3 and (u in (0, W - 1) or v == H - 1):
            return hexc(CLARO[0 if v == H - 1 else 1])
        if f == "down":
            return hexc(CLARO[1])
        if f == "up" or v == 0:
            return hexc(CLARO[3])
        return hexc(CLARO[1 if v > H * .72 else 2])
    return p


def ventre(clara, a=.5, b=.5, faixa=2, seed=30):
    """pele escura que desce pelos lados: o claro só entra pela frente (em degraus) e numa faixa estreita embaixo."""
    escura = pele(seed, brilho=False)

    def p(f, u, v, W, H):
        if f in ("east", "west"):
            k = u / max(1, W - 1)
            k = k if f == "east" else 1 - k  # 1 = frente
            d = H - 1 - v
            lim = a + b * (d // 2 * 2) / H
            if d < faixa:
                return hexc(CLARO[0 if d == 0 else 1])
            if k < lim:
                return hexc(PELE[1]) if k > lim - 1.5 / W else escura(f, u, v, W, H)
        return clara(f, u, v, W, H)
    return p


def queixo():
    base = claro()

    def p(f, u, v, W, H):
        if f == "up":  # o assoalho da boca: vinho, com a garganta escura no fundo (v=0 é o fundo)
            if u in (0, W - 1) or v == H - 1:
                return hexc(CLARO[1])
            if v < H * .35:
                return hexc(BOCA[0])
            return hexc(BOCA[2 if abs(u - (W - 1) / 2) < W * .22 else 1])
        if f in ("north", "east", "west") and v == 0:
            return hexc(CLARO[3])
        return base(f, u, v, W, H)
    return p


def focinho():
    base = pele(4)

    def p(f, u, v, W, H):
        if f == "down":  # céu da boca
            if u in (0, W - 1) or v in (0, H - 1):
                return hexc(CLARO[1])
            return hexc(BOCA[1 if (u // 4 + v // 4) % 2 else 2] if 2 < u < W - 3 else BOCA[0])
        if f in ("north", "east", "west"):
            if v == H - 1:
                return hexc(BOCA[0])
            if v == H - 2:
                return hexc(BOCA[1])
        if f == "north" and v == 1 and (W * .36 <= u < W * .36 + 2 or W * .6 <= u < W * .6 + 2):
            return hexc(PELE[0])  # narinas
        return base(f, u, v, W, H)
    return p


def goela(f, u, v, W, H):
    if f != "north":
        return hexc(BOCA[0])
    d = math.hypot((u - (W - 1) / 2) / (W / 2), (v - H * .55) / (H / 2))
    return hexc(BOCA[0 if d < .55 else 1 if d < .9 else 2])


def chato(h):
    return lambda f, u, v, W, H: hexc(h)


def olho():
    """torre do olho: íris amarelo-esverdeada com pupila deitada na frente."""
    base = pele(7, pinta=False, brilho=False)
    mapa = ("oooooooooo",
            "oooooooooo",
            "oYYYYYYYYo",
            "oyyPPPPyyo",
            "oyyyyyyyyo",
            "oggggggggo")
    pal = {"o": "0a120c", "Y": "eef27e", "y": "cbdc4c", "g": "8c9e2e", "P": "10170a"}

    def p(f, u, v, W, H):
        if f in ("east", "west"):
            frente = u >= W - 2 if f == "east" else u <= 1
            if frente and 2 <= v <= 4:
                return lit(hexc("8c9e2e" if v == 4 else "eef27e" if v == 2 else "cbdc4c"))
        if f != "north":
            return base(f, u, v, W, H)
        ch = mapa[min(len(mapa) - 1, v * len(mapa) // H)][min(9, u * 10 // W)]
        if ch == ".":
            return base(f, u, v, W, H)
        return lit(hexc(pal[ch])) if ch in "Yyg" else hexc(pal[ch])
    return p


def palpebra(f, u, v, W, H):
    if f == "down" or (v == H - 1 and f != "up"):
        return hexc(PELE[4])
    if f == "up":
        return hexc(PELE[3])
    if v == H - 2:
        return hexc(PELE[0])
    return hexc(PELE[2])


def verruga(topo=False):
    def p(f, u, v, W, H):
        borda = u in (0, W - 1) or v in (0, H - 1)
        if f == "down":
            return hexc("07140c")
        if not topo:  # base: anel escuro em volta, miolo verde
            if f == "up":
                if W > 2 and H > 2 and borda:
                    return hexc("0c2615")
                return lit(hexc("3f9e55"))
            if H > 1 and v == H - 1 or W > 3 and u in (0, W - 1):
                return hexc("0c2615")
            return lit(hexc("3f9e55"))
        if f == "up":
            if 0 < u <= max(1, W * .45) and 0 < v <= max(1, H * .45):
                return lit(hexc("e8ffd8"))
            if W > 3 and H > 3 and u in (0, W - 1) and v in (0, H - 1):
                return lit(hexc("58c26c"))
            return lit(hexc("9cfa9e"))
        if W > 3 and u == W - 1:
            return lit(hexc("58c26c"))
        return lit(hexc("8aee8e" if v == 0 else "68d678"))
    return p


def redondo(u, v, W, H, cy=.5):
    """0 no centro, 1 na borda: meio caminho entre círculo e quadrado."""
    a, b = (u - (W - 1) / 2) / (W / 2), (v - (H - 1) * cy) / (H / 2)
    return .4 * max(abs(a), abs(b)) + .6 * math.hypot(a, b)


def papo_frente(f, u, v, W, H):
    """a luz do brejo: degradê em degraus, moldura fosca."""
    if W > 3 and H > 3 and (u in (0, W - 1) or v in (0, H - 1)):
        return hexc(CLARO[1 if v == H - 1 or u == W - 1 else 3])
    if f != "north":
        return hexc(CLARO[2])
    d = redondo(u, v, W, H, .54)
    for lim, cor in ((.2, "e2ffae"), (.34, "cffc9c"), (.5, "bdf690"), (.68, "adec8a"), (.84, "a6e08c")):
        if d < lim:
            return lit(hexc(cor))
    return hexc(CLARO[2])


def bolha(x0, x1, y0, y1):
    """pinta pela posição: miolo aceso caindo para as bordas, igual em todos os degraus da bolha."""
    faixas = ((.2, "fbffe2"), (.34, "ecffbc"), (.5, "d8fca2"), (.66, "c2f492"), (.82, "a8e282"), (.98, "8ecc72"))

    def p(f, u, v, W, H):
        x = (x1 - (u + .5) / W * (x1 - x0)) if f in ("north", "up", "down") else x1
        if f == "south":
            x = x1
        y = y1 if f == "up" else y0 if f == "down" else y1 - (v + .5) / H * (y1 - y0)
        d = math.hypot(x / 6.8, (y - 4.0) / 3.9)
        for lim, cor in faixas:
            if d < lim:
                return lit(hexc(cor))
        return hexc("74ac60")
    return p


def recorte(mapa, pal):
    """figura recortada só na face da frente (o resto some no alphatest)."""
    def p(f, u, v, W, H):
        if f != "north":
            return None
        ch = mapa[min(len(mapa) - 1, v * len(mapa) // H)][min(len(mapa[0]) - 1, u * len(mapa[0]) // W)]
        return None if ch == "." else lit(hexc(pal[ch]))
    return p


# rosto esmagado na pele, como num vidro: olhos apertados, nariz achatado e claro, boca amassada
ROSTO = ("..lllll..",
         ".lmmmmml.",
         "lXXmmmXXl",
         "lmmXmXmml",
         "lXXmmmXXl",
         "lmmlllmml",
         "lmlXlXlml",
         "lmmlllmml",
         ".mXXXXXm.",
         "..lllll..")
MAO = ("m.m.m",
       "m.m.m",
       "mmmmm",
       "lmmml",
       ".lll.")
ENGOLIDO = {"l": "f4ffd4", "m": "8f9c62", "X": "243018", "r": "8c3a46"}


def bochecha(f, u, v, W, H):
    if W > 3 and H > 3 and (u in (0, W - 1) or v == H - 1):
        return hexc(CLARO[1])
    if f == "up" or v == 0:
        return hexc(CLARO[3])
    if 1 < u < W - 2 and 1 < v < H - 2:
        return lit(hexc("a3dd8c"))
    return hexc(CLARO[2])


def lingua(f, u, v, W, H):
    if f in ("up", "down"):
        meio = abs(u - (W - 1) / 2) < 1
        if u in (0, W - 1):
            return lit(hexc("8c3244"))
        return lit(hexc("a84456" if meio else "d86a76" if f == "up" else "b44e60"))
    return lit(hexc("de7c86" if v == 0 else "863042" if v == H - 1 else "c05666"))


def ponta(f, u, v, W, H):
    if W > 3 and H > 3 and (u in (0, W - 1) or v == H - 1):
        return lit(hexc("a23f52"))
    if (f == "up" or f == "north") and u < W * .45 and v < H * .45:
        return lit(hexc("f49aa2"))
    return lit(hexc("cc606e" if f != "down" else "a84456"))


def gosma(f, u, v, W, H):
    return lit(hexc("d8ee6a" if f == "up" or (u == 0 and v == 0) else "a9c83c" if f != "down" else "6f8a22"))


def dedo(seed=0):
    def p(f, u, v, W, H):
        if f == "up":
            return hexc(PELE[3] if v < H - 1 else PELE[4])
        if f == "north":
            return hexc(PELE[3] if v == 0 else PELE[2])
        return hexc(PELE[1] if f != "down" else PELE[0])
    return p


def membrana(f, u, v, W, H):
    return hexc(PELE[3] if f == "up" and (u // 2) % 2 == 0 else PELE[1])


# ================================================================ modelo
# pontos do lado direito (+X): (raiz, junta, ponta) das pernas
FRENTE = ((6.8, 7.2, -4.4), (10.1, 4.7, -3.4), (8.9, 1.1, -7.0))
TRAS = ((7.0, 6.2, 5.8), (9.0, 9.0, 1.4), (9.3, 1.3, 6.4))
BOCA_P = (0, 8.9, -5.0)  # raiz da língua


def montado():
    K.SIZE = D.SIZE = 256
    D.PPU = 2
    m = Sapo("sapo_brejo")
    m.bone("root", None, (0, 0, 0))
    m.bone("body", "root", (0, 2.0, 1.0))
    m.bone("head", "body", (0, 9.2, -1.5))
    m.bone("jaw", "body", (0, 9.0, -1.0))
    m.bone("papo", "body", (0, 4.0, -3.0))
    m.bone("palp_r", "head", (4.8, 15.0, -9.0))
    m.bone("palp_l", "head", (-4.8, 15.0, -9.0))
    m.bone("boch_r", "body", (4.2, 5.0, -5.0))
    m.bone("boch_l", "body", (-4.2, 5.0, -5.0))
    m.bone("aceso", "papo", (0, 3.8, -11.2))
    m.bone("calombo", "papo", (0, 3.8, -11.0))
    m.bone("mao_r", "papo", (3.4, 4.4, -13.2))
    m.bone("mao_l", "papo", (-3.4, 3.6, -13.2))
    m.bone("lingua", "root", BOCA_P)
    m.bone("lingua_ponta", "root", BOCA_P)
    m.bone("cuspe", "root", (0, 8.0, -10.0))
    b = m.box

    # ---------------- tronco: corcova em degraus, barriga clara
    b("body", "tronco", (-7.3, 3.2, -2.6), (7.3, 11.2, 6.8), pele(1))
    b("body", "lombo", (-6.4, 11.0, -2.2), (6.4, 13.8, 5.8), pele(2))
    b("body", "ombro_dorso", (-7.0, 11.0, -1.8), (7.0, 12.4, 4.6), pele(14, brilho=False))
    b("body", "cume", (-5.2, 13.6, -1.8), (5.2, 15.3, 4.6), pele(3))
    b("body", "cume_alto", (-4.0, 15.1, -1.2), (4.0, 15.9, 3.2), pele(18))
    b("body", "cume_tras", (-4.4, 13.6, 4.4), (4.4, 14.5, 6.6), pele(19))
    b("body", "garupa", (-6.2, 3.0, 6.6), (6.2, 10.0, 8.8), pele(5))
    b("body", "anca", (-4.8, 3.2, 8.6), (4.8, 8.0, 10.2), pele(6))
    b("body", "garupa_alta", (-5.6, 9.8, 5.6), (5.6, 12.2, 7.8), pele(8))
    b("body", "barriga", (-6.6, .9, -3.6), (6.6, 3.4, 8.0), ventre(claro(1), a=.75, b=.4, faixa=2))
    for s, n in ((1, "r"), (-1, "l")):
        x0, x1 = sorted((s * 7.1, s * 8.2))
        b("body", "flanco_" + n, (x0, 2.6, -1.8), (x1, 10.0, 5.6), pele(9 + s))
    b("body", "goela", (-6.2, 5.6, -3.2), (6.2, 11.0, -2.4), goela)

    # ---------------- cabeça de cima: focinho largo, torres dos olhos
    b("head", "focinho", (-7.3, 9.1, -10.0), (7.3, 11.6, -2.0), focinho())
    b("head", "testa", (-6.6, 11.4, -8.4), (6.6, 13.0, -1.8), pele(11))
    b("head", "nuca", (-6.0, 12.8, -6.0), (6.0, 13.5, -1.6), pele(17))
    for s, n in ((1, "r"), (-1, "l")):
        x0, x1 = sorted((s * 2.3, s * 7.4))
        b("head", "olho_" + n, (x0, 11.5, -10.5), (x1, 14.5, -6.4), olho())
        x0, x1 = sorted((s * 2.7, s * 7.0))
        b("head", "olho_tras_" + n, (x0, 12.8, -6.6), (x1, 14.0, -4.6), pele(13 + s, brilho=False))
        x0, x1 = sorted((s * 7.2, s * 8.1))
        b("head", "olho_lado_" + n, (x0, 11.2, -9.6), (x1, 13.2, -5.4), pele(15 + s, brilho=False))
        x0, x1 = sorted((s * 2.0, s * 7.7))
        b("palp_" + n, "palpebra_" + n, (x0, 13.7, -11.0), (x1, 15.1, -7.8), palpebra)
        x0, x1 = sorted((s * 6.1, s * 7.55))
        b("head", "canto_" + n, (x0, 7.9, -10.15), (x1, 9.2, -8.6), chato(BOCA[0]))

    # ---------------- queixo
    b("jaw", "queixo", (-7.0, 6.8, -9.6), (7.0, 9.05, -2.0), ventre(queixo(), a=.4, b=.45, faixa=0))
    for s, n in ((1, "r"), (-1, "l")):
        x0, x1 = sorted((s * 6.9, s * 7.6))
        b("jaw", "beico_" + n, (x0, 7.2, -8.6), (x1, 8.7, -3.0), pele(31, brilho=False))

    # ---------------- papo luminoso
    b("papo", "papo", (-6.0, .7, -10.3), (6.0, 7.2, -3.0), ventre(claro(4), a=.3, b=.6, faixa=2))
    b("papo", "papo_frente", (-5.2, 1.2, -11.2), (5.2, 6.6, -10.1), papo_frente)
    b("papo", "papo_fundo", (-4.2, .15, -9.4), (4.2, .9, -4.0), claro(5))
    for s, n in ((1, "r"), (-1, "l")):
        x0, x1 = sorted((s * 5.8, s * 6.8))
        b("papo", "papo_lado_" + n, (x0, 1.8, -9.4), (x1, 6.0, -3.0), ventre(claro(6), a=.3, b=.6, faixa=1))
        x0, x1 = sorted((s * 3.8, s * 5.2))
        b("boch_" + n, "bochecha_" + n, (x0, 3.6, -8.2), (x1, 6.9, -3.2), bochecha)
    # três fatias (z), cada uma com uma caixa larga e outra alta: cantos em degraus
    fatias = ((-11.2, -5.0, ((6.8, 2.4, 5.6), (5.8, 1.4, 6.7), (4.4, .6, 7.6))),
              (-12.3, -11.2, ((5.6, 2.4, 5.6), (4.4, 1.5, 6.5), (3.2, 1.0, 7.0))),
              (-13.2, -12.3, ((4.8, 2.5, 5.5), (3.0, 1.8, 6.2))))
    for i, (z0, z1, caixas) in enumerate(fatias):
        for j, (mx, y0, y1) in enumerate(caixas):
            d = .04 * j
            b("aceso", f"aceso{i}{j}", (-mx, y0, z0 - d), (mx, y1, z1 - d), bolha(-mx, mx, y0, y1))
    b("calombo", "rosto", (-2.25, 1.6, -13.55), (2.25, 6.6, -13.2), recorte(ROSTO, ENGOLIDO))
    b("mao_r", "mao_r", (2.2, 3.2, -13.45), (4.7, 5.7, -13.0), recorte(MAO, ENGOLIDO))
    b("mao_l", "mao_l", (-4.7, 2.3, -13.45), (-2.2, 4.8, -13.0), recorte(MAO, ENGOLIDO))

    # ---------------- verrugas: dois degraus, tamanhos variados, sem alinhar
    def calo(bone, nome, c, t, eixo, sai):
        """c = ponto na pele; sai = sentido no eixo (0=x, 1=y, 2=z)."""
        for k, (tam, ini, fim) in enumerate(((t, -.35, .7), (t * .62, .6, .7 + max(.6, t * .3)))):
            frm = [c[i] - tam / 2 for i in range(3)]
            to = [c[i] + tam / 2 for i in range(3)]
            frm[eixo], to[eixo] = sorted((c[eixo] + ini * sai, c[eixo] + fim * sai))
            m.box(bone, f"{nome}_{k}", frm, to, verruga(k == 1))

    calo("body", "v_a", (1.7, 15.9, .5), 3.4, 1, 1)
    calo("body", "v_b", (-3.6, 15.3, 3.0), 2.8, 1, 1)
    calo("body", "v_c", (-2.4, 15.9, -.1), 1.7, 1, 1)
    calo("body", "v_d", (3.4, 14.5, 5.3), 2.1, 1, 1)
    calo("head", "v_e", (-1.0, 13.5, -4.0), 1.5, 1, 1)
    calo("body", "v_f", (-1.8, 6.0, 10.2), 3.2, 2, 1)
    calo("body", "v_g", (2.6, 9.0, 8.8), 2.4, 2, 1)
    calo("body", "v_h", (-2.9, 11.0, 7.8), 1.8, 2, 1)
    calo("body", "v_r1", (6.4, 12.7, .4), 3.1, 0, 1)
    calo("body", "v_r2", (7.3, 10.5, -1.4), 1.6, 0, 1)
    calo("body", "v_r3", (6.4, 12.0, 4.6), 1.9, 0, 1)
    calo("body", "v_l1", (-6.4, 12.3, 2.8), 3.3, 0, -1)
    calo("body", "v_l2", (-6.4, 13.0, -.6), 1.7, 0, -1)

    # ---------------- pernas
    for s, n in ((1, "r"), (-1, "l")):
        for pre, pts in (("f", FRENTE), ("t", TRAS)):
            a, j, c = ([p[0] * s, p[1], p[2]] for p in pts)
            up, lo, pe = f"{pre}up_{n}", f"{pre}lo_{n}", f"{pre}pe_{n}"
            m.bone(up, "root", a)
            m.bone(lo, up, j)
            m.bone(pe, lo, c)
            tras = pre == "t"

            def lado(bone, nome, x0, x1, y0, y1, z0, z1, pintura, s=s):
                xa, xb = sorted((s * x0, s * x1))
                m.box(bone, f"{nome}_{n}", (xa, y0, z0), (xb, y1, z1), pintura)

            if tras:  # a coxa é uma massa dobrada colada ao corpo, quase na altura do dorso
                lado(up, "coxa", 6.0, 10.5, 4.0, 10.4, .8, 7.4, pele(20, tom=1))
                lado(up, "coxa_topo", 6.2, 9.8, 10.4, 11.6, 1.9, 6.2, pele(27))
                lado(up, "coxa_fora", 10.5, 11.3, 5.0, 9.4, 1.8, 6.4, pele(28, tom=1))
                lado(up, "coxa_tras", 6.0, 10.0, 4.6, 9.2, 7.4, 8.8, pele(29))
                calo(up, f"v_coxa_{n}", (s * (11.3 if s > 0 else 10.5), 8.0 if s > 0 else 7.2, 4.4 if s > 0 else 3.4),
                     2.2 if s > 0 else 1.6, 0, s) if s > 0 else calo(up, f"v_coxa_{n}", (-11.3, 7.4, 3.6), 1.8, 0, -1)
                m.seg(lo, lo, j, c, 3.2, 3.8, pele(23, brilho=False, tom=1), ext=-.3)
                m.cbox(lo, f"tjunta_{n}", j, (3.4, 3.2, 3.6), pele(24, pinta=False, tom=1))
            else:
                m.seg(up, up, a, j, 3.9, 4.0, pele(20, tom=1), ext=.9)
                m.seg(lo, lo, j, c, 3.2, 3.4, pele(22, brilho=False, tom=1), ext=-.6)
                m.cbox(lo, f"fjunta_{n}", j, (3.8, 3.2, 3.6), pele(24, pinta=False, tom=1))
            x, z = c[0], c[2]
            zt, zf = (z - 6.0, z + 1.2) if tras else (z - 1.6, z + 1.4)
            larg = 1.8 if tras else 2.15
            m.box(pe, f"{pre}palma_{n}", (x - larg, 0, zt), (x + larg, 1.6 if tras else 1.5, zf), pele(26, pinta=False, tom=1))
            for i, (dx, comp) in enumerate(((-1.6, 1.9), (0, 2.5), (1.6, 1.9))):
                m.box(pe, f"{pre}dedo{i}_{n}", (x + dx - .6, 0, zt - comp), (x + dx + .6, 1.05, zt + .2), dedo(i))
            m.box(pe, f"{pre}memb_{n}", (x - 2.0, .08, zt - 1.3), (x + 2.0, .45, zt + .3), membrana)

    # ---------------- língua (1 bloco de comprimento: a escala z é o número de blocos) e ponta grossa
    y, z = BOCA_P[1], BOCA_P[2]
    m.box("lingua", "lingua", (-1.9, y - 1.2, z - 16), (1.9, y + .9, z), lingua)
    m.cbox("lingua_ponta", "lingua_bola", (0, y, z - 2.0), (5.6, 4.2, 4.4), ponta)

    # ---------------- cusparada
    for i, (x, yy, zz, t) in enumerate(((0, 8.0, -12.2, 2.4), (1.8, 8.9, -14.6, 1.6), (-2.2, 7.4, -15.0, 1.8), (.6, 6.3, -17.4, 1.3),
                                        (-1.0, 9.6, -18.2, 1.1), (3.2, 7.2, -18.8, 1.0))):
        m.cbox("cuspe", f"gosma{i}", (x, yy, zz), (t, t * .85, t), gosma)
    m.cbox("cuspe", "gosma_fio", (0, 8.1, -10.6), (1.4, 1.1, 2.6), gosma)
    clipes(m)
    return m


# ================================================================ clipes
REPOUSO = dict(rooty=0.0, rootz=0.0, by=0.0, bz=0.0, rx=0.0, rz=0.0, ry=0.0, sx=1.0, sy=1.0, sz=1.0,
               cab=0.0, cabz=0.0, qx=0.0, papo=1.0, boch=1.0, pr=0.0, pl=0.0,
               fx=0.0, fy=0.0, fz=0.0, fp=0.0, tx=0.0, ty=0.0, tz=0.0, tp=0.0, aceso=0.0, cal=0.0, cusp=0.0, cuspz=0.0)


def suave(k):
    k = max(0.0, min(1.0, k))
    return k * k * (3 - 2 * k)


def trilha(t, chaves):
    """chaves: (t, {parâmetros que mudam}, curva). Cada chave parte da anterior (não do repouso)."""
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


def pose_de(m, q, prev, chao=True):
    pose = {"root": {"p": [0, q["rooty"], q["rootz"]]},
            "body": {"r": [q["rx"], q["ry"], q["rz"]], "p": [0, q["by"], q["bz"]], "s": [q["sx"], q["sy"], q["sz"]]},
            "head": {"r": [q["cab"], 0, q["cabz"]]}, "jaw": {"r": [q["qx"], 0, 0]},
            "papo": {"s": [q["papo"], q["papo"], q["papo"]]},
            "palp_r": {"s": [1, 1 + 1.6 * q["pr"], 1]}, "palp_l": {"s": [1, 1 + 1.6 * q["pl"], 1]},
            "boch_r": {"s": [q["boch"]] * 3, "p": [max(0, q["boch"] - 1) * 2.2, 0, 0]},
            "boch_l": {"s": [q["boch"]] * 3, "p": [-max(0, q["boch"] - 1) * 2.2, 0, 0]}}
    if chao:  # o papo e a barriga não entram no chão: o tronco sobe o que faltar
        baixo = K.low_of(m, pose, lambda c: c["name"] in ("papo", "papo_frente", "papo_fundo", "barriga")) - q["rooty"]
        if baixo < .1:
            pose["body"]["p"][1] += .1 - baixo
    pose["aceso"] = {"s": [q["aceso"]] * 3}
    if q["aceso"] > .3:  # a bolha também não entra no chão
        baixo = K.low_of(m, pose, lambda c: c["bone"] == "aceso") - q["rooty"]
        if chao and baixo < .1:
            pose["body"]["p"][1] += .1 - baixo
    c, fase = min(q["cal"], max(0.0, (q["aceso"] - .6) / .4)), q.get("fase", 0.0)
    # o engolido: o rosto esfrega de um lado para o outro e as mãozinhas batem na pele, uma de cada vez
    pose["calombo"] = {"s": [c * (1 + .1 * S(fase * 2)), c * (1 - .1 * S(fase * 2)), c],
                       "p": [1.1 * S(fase), .5 * S(fase * 2 + 1), -.15 * abs(S(fase))], "r": [0, 0, 14 * S(fase)]}
    for n, sg, f0 in (("mao_r", 1, 0.0), ("mao_l", -1, math.pi)):
        bate = max(0.0, S(fase * 2 + f0))
        pose[n] = {"s": [c * (1 + .18 * bate)] * 2 + [c], "p": [sg * .2 * S(fase + f0), .55 * S(fase * 2 + f0 + 1.2), -.2 * bate],
                   "r": [0, 0, -sg * (16 + 18 * S(fase * 2 + f0))]}
    u = q["cusp"]
    pose["cuspe"] = {"s": [u] * 3, "p": [0, -q["cuspz"] * .35, -q["cuspz"]]}

    # pernas por IK: a raiz segue o tronco, a ponta fica onde o parâmetro manda
    mundo = m.world(pose)
    Mb, tb = mundo["body"]
    for s, n in ((1, "r"), (-1, "l")):
        for pre, pts, chave in (("f", FRENTE, "f"), ("t", TRAS, "t")):
            a, j, cc = ([p[0] * s, p[1], p[2]] for p in pts)
            up, lo, pe = f"{pre}up_{n}", f"{pre}lo_{n}", f"{pre}pe_{n}"
            quadril = K.sub([x + y for x, y in zip(mv(Mb, a), tb)], [0, q["rooty"], q["rootz"]])
            pose[up] = {"p": K.sub(quadril, a)}
            alvo = [cc[0] + s * q[chave + "x"], cc[1] + q[chave + "y"], cc[2] + q[chave + "z"]]
            polo = K.rest_pole(a, j, cc)
            Ml, _ = K.two_bone(m, pose, prev, up, lo, quadril, alvo, polo, j, cc, polo)
            K.set_rot(m, pose, pe, mmul(mt(Ml), K.rot(q[chave + "p"], 0, 0)), prev)

    # a língua sai da boca onde quer que ela esteja (entre os dois queixos), sempre reta
    Mh, th = m.world(pose)["body"]
    boca = [x + y for x, y in zip(mv(Mh, BOCA_P), th)]
    d = K.sub(K.sub(boca, BOCA_P), [0, q["rooty"], q["rootz"]])
    abre = q["cab"] + q["qx"]  # o meio da abertura sobe ou desce com os dois queixos
    d[1] += .045 * abre
    pose["lingua"] = {"p": list(d)}
    pose["lingua_ponta"] = {"p": list(d)}
    return pose


def clipes(m):
    def cozinha(nome, qfn, chao=True):
        dura = DUR[nome]
        quadros, prev = [], {}
        for t in K.times(dura):
            pose = pose_de(m, qfn(t), prev, chao if isinstance(chao, bool) else chao(t))
            quadros.append((t, pose, {}))
            prev = pose
        m.clips[nome] = (dura, "loop" if nome in LACO else "hold", quadros)

    def piscada(t, ini):
        """piscada lenta: fecha, segura, abre."""
        return trilha(t, ((ini, {}), (ini + .14, {"pr": 1}), (ini + .26, {"pr": 1}), (ini + .42, {"pr": 0})))["pr"]

    def idle(t):
        a = TAU * t / 4.0
        q = trilha(t, ((0, {}), (.9, {}), (1.25, {"cabz": 4, "rz": 1.2}), (2.3, {"cabz": 4, "rz": 1.2}), (2.7, {"cabz": 0, "rz": 0}),
                       # coaxo seco: o papo estufa de uma vez e murcha devagar
                       (3.0, {}), (3.12, {"papo": 1.2, "cab": 5, "sy": 1.03}, "out"), (3.55, {"papo": 1.0, "cab": 0, "sy": 1.0}), (4.0, {})))
        q["sy"] += .022 * S(a * 3)
        q["papo"] += .035 * S(a * 3 + .9) + .0
        q["cab"] += .8 * S(a * 3 - .6)
        # um olho, depois o outro (cedo, para aparecer na pausa do olhar; e de novo no meio do ciclo)
        q["pr"] = max(piscada(t, .04), piscada(t, 2.45))
        q["pl"] = max(piscada(t, .26), piscada(t, 2.85))
        return q

    def surge(t):
        q = trilha(t, ((0, {"rooty": -31, "rx": 28, "sy": 1.2, "sx": .88, "sz": .88, "fz": 2, "tz": 3}),
                       (.1, {"rooty": -19}, "in"),
                       (.28, {"rooty": 6.0, "rx": 16, "sy": 1.22, "sx": .9, "sz": .92, "fy": 1.5, "fz": -1.5, "fp": 25,
                              "ty": -3.0, "tz": 4.5, "tp": -55, "qx": -16, "cab": 10, "pr": 0, "pl": 0}, "out"),
                       (.44, {"rooty": 0, "rx": 0, "sy": .72, "sx": 1.18, "sz": 1.12, "by": -1.2, "fy": 0, "fz": -.6, "fp": 0,
                              "ty": 0, "tz": 0, "tp": 0, "tx": .8, "qx": 0, "cab": -7, "papo": 1.22, "pr": 1, "pl": 1}, "in"),
                       (.56, {"sy": 1.08, "sx": .96, "sz": .97, "by": 0, "cab": 4, "papo": .94, "tx": 0}, "out"),
                       (.68, {"sy": .97, "sx": 1.01, "sz": 1.0, "cab": 0, "papo": 1.03, "pr": 0}),
                       (.8, {"sy": 1.0, "sx": 1.0, "fz": 0, "papo": 1.0, "pl": 0})))
        return q

    def pulo(t):
        return trilha(t, ((0, {}),
                          (.08, {"sy": .8, "sx": 1.1, "sz": 1.08, "by": -.9, "cab": -4, "papo": 1.1}, "out"),
                          (.18, {"sy": 1.12, "sx": .93, "sz": 1.1, "by": 2.2, "rx": 17, "cab": 5, "fy": 2.8, "fz": .5, "fp": 30,
                                 "ty": -2.4, "tz": 5.0, "tp": -60, "papo": .92}, "out"),
                          (.32, {"rx": 4, "by": 2.8, "fy": 2.0, "fz": -2.0, "fp": 25, "ty": -.5, "tz": 5.5, "pr": .8, "pl": .8}),
                          (.46, {"rx": -9, "by": 1.2, "sy": 1.06, "sz": 1.02, "sx": .97, "fy": -.4, "fz": -2.4, "fp": -8, "ty": .8, "tz": .5,
                                 "tp": -10}),
                          (.56, {"rx": 0, "by": -1.4, "sy": .72, "sx": 1.2, "sz": 1.12, "fy": 0, "fz": -1.0, "fp": 0, "ty": 0, "tz": 0, "tp": 0,
                                 "tx": 1.0, "fx": .6, "cab": -8, "papo": 1.25, "pr": 1, "pl": 1}, "in"),
                          (.6, {"by": -1.3, "sy": .75})))

    def boca_aberta(mais=0.0):
        return {"cab": 24 + mais, "qx": -22 - mais * .6}

    def lingua_q(t):
        q = trilha(t, ((0, {}),
                       (.083, {**boca_aberta(4), "rx": 6, "bz": 1.0, "sz": .95, "sy": 1.05, "papo": .85}, "out"),
                       (.25, {**boca_aberta(), "rx": -5, "bz": -2.6, "sz": 1.1, "sy": .93, "sx": 1.02, "fz": -.5, "papo": .8,
                              "pr": -.1, "pl": -.1}, "out"),
                       (.34, {"bz": -2.9}),
                       (.5, {**boca_aberta(-3), "rx": 7, "bz": 1.4, "sz": .94, "sy": 1.06, "pr": .7, "pl": .7}),
                       (.7, {**boca_aberta(-4), "rx": 5, "bz": 1.0, "sz": .96, "sy": 1.03})))
        return q

    def cheio_base():
        return {"papo": 1.34, "boch": 1.55, "sx": 1.06, "sy": 1.02, "cab": 7, "pr": .85, "pl": .85, "aceso": 1.0, "cal": 1.0, "by": .3}

    def engole(t):
        ini = lingua_q(DUR["lingua"])
        q = trilha(t, ((0, ini),
                       # NHAC: a boca fecha batendo e os olhos se espremem
                       (.083, {"cab": -5, "qx": 2, "rx": -4, "bz": -.6, "sy": .84, "sx": 1.12, "sz": 1.04, "pr": 1, "pl": 1, "boch": 1.25, "papo": 1.0}, "in"),
                       (.2, {"cab": 18, "qx": 0, "rx": 9, "bz": .6, "sy": 1.14, "sx": .94, "sz": .97, "boch": 1.6, "papo": .9}),
                       # o bolo desce para o papo
                       (.34, {"cab": 2, "rx": -2, "sy": .86, "sx": 1.12, "papo": 1.5, "boch": 1.3, "cal": .0, "aceso": .65, "by": -.6}),
                       (.46, {"papo": 1.26, "sy": 1.05, "sx": 1.02, "boch": 1.62, "aceso": 1.0, "cal": 1.0}),
                       (.6, {**cheio_base(), "rx": 0, "bz": 0, "sz": 1.0})))
        q["fase"] = 0.0
        return q

    def cheio(t):
        a = TAU * t / DUR["cheio"]
        q = {**REPOUSO, **cheio_base()}
        q["fase"] = a
        q["papo"] += .07 * S(a * 2)
        q["boch"] += .09 * S(a * 2 + math.pi)
        q["rz"] = 3.2 * S(a)
        q["cabz"] = -2.5 * S(a)
        q["sy"] += .03 * S(a * 2 + 1)
        q["sx"] -= .025 * S(a * 2 + 1)
        q["pr"] = .85 - .75 * max(0, S(a)) ** 3  # um olho arregala quando o bicho chuta
        q["pl"] = .85 - .75 * max(0, -S(a)) ** 3
        return q

    def cospe(t):
        ini = cheio(0)
        q = trilha(t, ((0, ini),
                       (.167, {"rx": 15, "bz": 2.6, "sz": .88, "sy": 1.12, "cab": 12, "papo": 1.55, "boch": 1.75, "pr": 1, "pl": 1, "rz": 0, "cabz": 0}, "out"),
                       # PTUÁ: o corpo inteiro vai para a frente
                       (.25, {**boca_aberta(6), "rx": -11, "bz": -4.2, "sz": 1.16, "sy": .9, "sx": 1.0, "papo": .84, "boch": .95, "fz": -.6,
                              "pr": -.15, "pl": -.15, "aceso": 0, "cal": 0, "cusp": .55, "cuspz": 0}, "in"),
                       (.33, {"cusp": 1.0, "cuspz": 3.0, "papo": .8, "bz": -4.6}, "out"),
                       (.46, {**boca_aberta(-2), "cusp": .85, "cuspz": 9.0, "bz": -3.4, "rx": -7}),
                       (.54, {"cusp": 0, "cuspz": 13.0}),
                       (.7, {"cab": 0, "qx": 0, "rx": 0, "bz": 0, "sz": 1.0, "sy": 1.0, "papo": 1.0, "boch": 1.0, "fz": 0, "pr": .5, "pl": 0})))
        q["fase"] = 0.0
        return q

    def some(t):
        q = trilha(t, ((0, {}),
                       (.14, {"sy": .76, "sx": 1.14, "sz": 1.08, "by": -1.0, "pr": 1, "cab": -3}, "out"),
                       (.34, {"rooty": 7.0, "rx": 2, "sy": 1.16, "sx": .92, "sz": .95, "by": 0, "pl": 1, "fy": 1.0, "ty": -2.0, "tz": 3.0, "tp": -40}, "out"),
                       # mergulha de cabeça
                       (.48, {"rooty": 3.0, "rx": -40, "sz": 1.12, "sy": 1.05, "fz": 3.0, "fy": 3.0, "ty": 2.0, "tz": 4.0, "tp": -70}),
                       (.62, {"rooty": -15.0, "rx": -62}, "in"),
                       (.8, {"rooty": -40.0, "rx": -70, "sx": .8, "sz": .9})))
        return q

    cozinha("idle", idle)
    cozinha("surge", surge, chao=lambda t: t >= .42)
    cozinha("pulo", pulo, chao=lambda t: t < .1 or t > .5)
    cozinha("lingua", lingua_q)
    cozinha("engole", engole)
    cozinha("cheio", cheio)
    cozinha("cospe", cospe)
    cozinha("some", some, chao=lambda t: t < .2)


def medidas(m):
    for nome, (dura, laco, quadros) in m.clips.items():
        pes = lambda c: "pe_" in c["bone"]
        baixo = [K.low_of(m, p, pes) for _, p, _ in quadros]
        giro, onde = 0, ""
        for (_, a, _), (t, b, _) in zip(quadros, quadros[1:]):
            for bone in m.bones:
                g = K.angle(K.rot(*a.get(bone, {}).get("r", (0, 0, 0))), K.rot(*b.get(bone, {}).get("r", (0, 0, 0))))
                if g > giro:
                    giro, onde = g, f"{bone}@{t}"
        print(f"  {nome}: {dura}s, pés {min(baixo):.2f}..{max(baixo):.2f}, maior giro/quadro {giro:.0f} {onde}")
    p = m.clips["idle"][2][0][1]
    w = m.world(p)
    pts = [[a + b for a, b in zip(mv(w[c["bone"]][0], v), w[c["bone"]][1])] for c in m.cubes
           if c["bone"] not in ("lingua", "lingua_ponta", "cuspe", "aceso", "calombo", "mao_r", "mao_l") for v in m.corners(c)]
    print("  corpo parado (px):", " x ".join(f"{max(q[i] for q in pts) - min(q[i] for q in pts):.1f}" for i in range(3)), "(larg x alt x fundo)")


def main():
    m = montado()
    K.write(m, CLIPES)
    bb = D.HERE / "sapo_brejo.bbmodel"
    doc = json.loads(bb.read_text())
    doc["visible_box"] = [20, 5, 1.5]  # a língua chega a 9 blocos: sem isto o jogo corta o sapo fora da tela
    bb.write_text(json.dumps(doc, indent=1))
    medidas(m)


if __name__ == "__main__":
    main()
