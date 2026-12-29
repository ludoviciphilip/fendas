"""0.15.60: o Diário e o Emblema do Andarilho em caixas (docs/concept/diario_emblema, opção da esquerda nas duas folhas).

Medidas em px do modelo, frente = -z, +x à direita de quem olha de frente. Diário: y = 0 no pé da capa. Emblema: o medalhão é
centrado em (0, 0) e a corrente sobe. Cada caixa tem um pintor que recebe a posição de cada texel no mundo: (face, x, y, z) ->
(cor, metal, emissivo, rugosidade) ou None (furo). Só blocos de cor em 3 ou 4 tons, sem ruído. Exportado por
addon/scripts/gen_andarilho.py."""
import math

import numpy as np
from PIL import Image, ImageDraw

FACES = ("north", "south", "east", "west", "up", "down")
LUZ_FACE = {"north": 1.0, "south": .96, "east": .84, "west": .9, "up": 1.1, "down": .72}


def h(s): return tuple(int(s[i:i + 2], 16) for i in (0, 2, 4))


def tons(s): return [h(c) for c in s.split()]   # linha, sombra, base, luz


COURO = tons("5a2c12 7e401e 98572b b4703c")
CINTA = tons("24140a 3a2314 57361f 75502f")
LATAO = tons("6b4710 a5761c dcad3c f8dc7a")
PAPEL = tons("8a7253 ad9576 d9c9a4 f0e6c8")
PENA = tons("8f8a80 b9b4aa e2ded4 faf8f2")
FITA = tons("5c0f10 8c1c1c b82c28 dc5044")
MAPA_V = tons("4e6434 6f8a46 93a860 b8c880")
MAPA_A = tons("3f5f70 5a8294 82a8b4 aecbd0")
OURO = tons("906719 c49a20 e7c835 fbe878")
ESMALTE = tons("040a28 071040 0d1a55 182a72")
FERRO = tons("222228 383840 55555e 7a7a86")


def m(cor, metal=0, emite=0, rug=200): return (cor, metal, emite, rug)


def liso(paleta, metal=0, rug=200, k=2):
    """caixa de uma cor só: a luz vem de cima e da esquerda (topo claro, fundo escuro)"""
    def f(face, x, y, z):
        i = {"up": 3, "down": 1, "east": 1}.get(face, k)
        return m(paleta[min(3, i)], metal, 0, rug)
    return f


class M:
    def __init__(self):
        self.C, self.ossos = [], {}

    def osso(self, n, pivo, pai):
        self.ossos[n] = {"pivot": pivo, "pai": pai}
        return n

    def b(self, x0, x1, y0, y1, z0, z1, pintor, osso, **k):
        c = {"x": x0, "y": y0, "z": z0, "e": x1 - x0, "h": y1 - y0, "w": z1 - z0, "p": pintor, "osso": osso, **k}
        self.C.append(c)
        return c


# ---------------------------------------------------------------- Diário


def capa_fora(x0, x1, y0, y1):
    """couro com a moldura funda do desenho: beira escura, filete sombreado a 1 px, luz no alto à esquerda"""
    def f(face, x, y, z):
        if face not in ("north", "south"):
            return m(COURO[3 if face == "up" else 1 if face == "down" else 2 if face == "west" else 1], rug=190)
        d = min(x - x0, x1 - x, y - y0, y1 - y)
        if d < .34: return m(COURO[1], rug=190)
        if .75 <= d < 1.12: return m(COURO[0] if (x1 - x < 1.2 or y - y0 < 1.2) else COURO[1], rug=190)
        if d >= 1.12:
            if y > y1 - 1.75 and x < x0 + 4.2: return m(COURO[3], rug=190)
            if x < x0 + 1.75 and y > y1 - 4.6: return m(COURO[3], rug=190)
            if y < y0 + 1.6 and x > x0 + 4.0: return m(COURO[1], rug=190)
        if d < .75 and y > y1 - .8: return m(COURO[3], rug=190)
        return m(COURO[2], rug=190)
    return f


def capa_dentro(face, x, y, z):
    """a capa da frente por dentro: forro claro com um mapa dobrado preso"""
    if face != "south": return None
    d = min(x + 4.2, 3.55 - x, y - .85, 10.45 - y)
    if d < .7: return m(COURO[1], rug=200)
    if d < 1.05: return m(COURO[0])
    if -2.4 < x < 2.2 and 2.0 < y < 7.6:
        if abs(x + .1) < .2: return m(PAPEL[1])                     # a dobra do mapa
        if (x + 1.3) ** 2 + (y - 5.8) ** 2 < 1.0: return m(MAPA_V[2])
        if (x - 1.0) ** 2 / 1.4 + (y - 3.6) ** 2 / .8 < 1.0: return m(MAPA_A[2])
        return m(PAPEL[2], rug=235)
    return m(PAPEL[1], rug=235)


def capa_frente(face, x, y, z):
    if face == "south": return capa_dentro(face, x, y, z)
    return capa_fora(-4.2, 3.55, .85, 10.45)(face, x, y, z)


# traços soltos da folha: (x, y, comprimento). Comprimentos e recuos desiguais, nunca cruzados: não formam letra nem número
TRACOS = ((-2.9, 8.7, 2.3), (-.1, 8.7, .9), (-2.4, 7.4, 1.1), (-.7, 7.4, 2.7), (-2.9, 6.1, 3.1), (.9, 6.1, 1.3),
          (1.0, 2.9, 1.7), (-2.9, 2.9, 2.0), (-2.2, 1.6, 2.8), (1.4, 1.6, .8))


def folha_aberta(face, x, y, z):
    """o miolo: na frente a página com traços e um esboço de morro; nos cortes, folha sobre folha"""
    if face in ("north", "south"):
        if face == "north":
            for tx, ty, n in TRACOS:
                if tx <= x < tx + n and ty <= y < ty + .34: return m(PAPEL[0], rug=240)
            if 3.6 <= y < 5.3:                                       # o esboço: dois morros e um lago
                if -2.6 < x < .2 and y < 5.3 - abs(x + 1.3) * 1.15: return m(MAPA_V[2], rug=240)
                if .9 < x < 2.8 and y < 4.5: return m(MAPA_A[2], rug=240)
            if x < -3.25: return m(PAPEL[1], rug=240)                # sombra da costura
        return m(PAPEL[3], rug=240)
    t = z if face in ("east", "west") else z
    return m(PAPEL[2 if int((t + 4) / .4) % 2 else 1], rug=240)


def folha_solta(face, x, y, z):
    if face not in ("north", "south"): return None
    for tx, ty, n in ((-2.6, 8.0, 1.6), (-.4, 8.0, 2.4), (-2.9, 6.6, 2.9), (-1.8, 3.4, 1.0), (-.3, 3.4, 2.2)):
        if tx <= x < tx + n and ty <= y < ty + .34: return m(PAPEL[1], rug=240)
    if x < -3.0: return m(PAPEL[2], rug=240)
    return m(PAPEL[3], rug=240)


def mapa(cor, x0, x1, y0, y1, mx, my):
    """pedaço de mapa saindo das folhas: canto dobrado e uma mancha de mata ou água"""
    def f(face, x, y, z):
        if face in ("north", "south"):
            if (x - mx) ** 2 + (y - my) ** 2 * 1.5 < .75: return m(cor[2], rug=240)
            if (x - mx - .5) ** 2 + (y - my + .45) ** 2 < .2: return m(cor[1], rug=240)
            if x > x1 - .34 or y < y0 + .34: return m(PAPEL[1], rug=240)
            return m(PAPEL[3], rug=240)
        return m(PAPEL[2], rug=240)
    return f


def pena(face, x, y, z):
    """pena branca deitada em diagonal: ponta no alto à direita, cálamo embaixo, barbas com dois dentes"""
    if face not in ("north", "south"): return None
    ax, ay, bx, by = -1.2, 4.4, 3.2, 10.25
    dx, dy = bx - ax, by - ay
    L = math.hypot(dx, dy)
    t = ((x - ax) * dx + (y - ay) * dy) / L                          # ao longo
    s = ((x - ax) * dy - (y - ay) * dx) / L                          # >0 do lado de baixo à direita
    if t < 0 or t > L: return None
    if t < 1.3: return m(PENA[1]) if abs(s) < .26 else None          # o cálamo
    u = (t - 1.3) / (L - 1.3)
    larg = 1.05 * math.sin(math.pi * min(1.0, u * .78 + .14)) ** .8
    if .30 < u < .38 and s > .35: return None                        # dentes das barbas
    if .62 < u < .69 and s < -.4: return None
    if abs(s) > larg: return None
    if abs(s) < .17: return m(PENA[1])
    if s > larg - .36: return m(PENA[1])
    return m(PENA[3] if s < 0 else PENA[2])


def cinta(face, x, y, z):
    if face == "up": return m(CINTA[3], rug=180)
    if face == "down": return m(CINTA[0], rug=180)
    if face in ("north", "south"):
        if y > 5.15: return m(CINTA[3], rug=180)
        if y < 3.95: return m(CINTA[1], rug=180)
        if abs(y - 4.55) < .2 and (abs(x + 1.3) < .2 or abs(x - 3.4) < .2): return m(CINTA[0], rug=180)   # furos
    return m(CINTA[2], rug=180)


def fita(face, x, y, z):
    if face in ("north", "south") and y < -1.55 and abs(x + 2.0) < .3: return None      # a ponta em V
    if face in ("east", "up"): return m(FITA[1], rug=160)
    return m(FITA[3 if x < -2.3 else 1 if x > -1.6 else 2], rug=160)


def fivela(face, x, y, z):
    k = 3 if face == "up" or (face in ("north", "south") and y > 5.6) else 1 if face in ("down", "east") or y < 3.45 else 2
    return m(LATAO[k], 200, 0, 75)


def diario():
    q = M()
    base = q.osso("di_corpo", (0, 3.0, 0), "di_ges")
    capa = q.osso("di_capa", (-3.95, 5.2, -1.3), base)
    cin = q.osso("di_cinta", (4.45, 4.55, -1.9), base)
    fit = q.osso("di_fita", (-1.9, .6, -.3), base)
    folha = q.osso("di_folha", (-3.7, 5.2, -1.0), base)
    B = q.b
    B(-4.2, 4.45, 0, 10.4, 1.0, 1.7, capa_fora(-4.2, 4.45, 0, 10.4), base)           # capa de trás
    B(-4.5, -3.7, -.06, 10.46, -1.25, 1.76, liso(COURO, k=1), base)                  # lombada
    B(-3.7, 3.95, .35, 9.95, -1.0, 1.0, folha_aberta, base)                             # miolo
    B(-4.2, 3.55, .85, 10.45, -1.7, -1.05, capa_frente, capa)                            # capa da frente
    B(-1.2, 3.3, 4.4, 10.3, -1.9, -1.72, pena, capa)                                  # pena
    B(-3.55, 3.2, 1.05, 9.55, -1.035, -1.015, folha_solta, folha)                     # a folha que vira
    # mapas
    B(-.6, 2.1, 9.2, 11.9, -.55, -.3, mapa(MAPA_V, -.6, 2.1, 9.2, 11.9, 1.0, 11.1), base)
    B(1.5, 3.3, 9.2, 11.1, .2, .45, mapa(MAPA_A, 1.5, 3.3, 9.2, 11.1, 2.3, 10.7), base)
    B(3.2, 5.2, 6.3, 8.5, -.5, -.25, mapa(MAPA_V, 3.2, 5.2, 6.3, 8.5, 4.6, 7.3), base)
    B(3.2, 4.85, 1.1, 3.1, .25, .5, mapa(MAPA_A, 3.2, 4.85, 1.1, 3.1, 4.4, 1.9), base)
    # fita vermelha
    B(-2.7, -1.3, -2.2, .7, -.55, -.15, fita, fit)
    # a cinta: atrás e na lombada fica; a frente e a volta da direita são a aba que solta
    B(-4.66, 4.82, 3.65, 5.45, 1.62, 2.12, cinta, base)
    B(-4.72, -4.42, 3.6, 5.5, -1.2, 1.9, cinta, base)
    B(-4.4, 4.75, 3.6, 5.5, -2.16, -1.66, cinta, cin)
    B(4.5, 4.92, 3.55, 5.55, -1.8, 1.8, cinta, cin)
    # fivela quadrada: quatro lados e o pino; a ponta da cinta cai embaixo
    B(-.2, 2.8, 5.55, 6.15, -2.55, -2.14, fivela, cin)
    B(-.2, 2.8, 2.95, 3.55, -2.55, -2.14, fivela, cin)
    B(-.2, .4, 3.55, 5.55, -2.52, -2.17, fivela, cin)
    B(2.2, 2.8, 3.55, 5.55, -2.52, -2.17, fivela, cin)
    # o pino atravessa a fivela inteira, fino e escuro: curto e claro, ele e o quadro liam como a letra E
    B(.35, 2.25, 4.42, 4.68, -2.47, -2.12, liso(LATAO, 200, 75, k=0), cin)
    B(-.05, .85, 1.75, 3.0, -2.04, -1.74, liso(CINTA, k=2), cin, rz=-28)
    return q


# ---------------------------------------------------------------- Emblema


def aro(face, x, y, z):
    """ouro do aro: claro em cima à esquerda, escuro embaixo à direita"""
    if face == "up": return m(OURO[3], 230, 0, 70)
    if face == "down": return m(OURO[0], 230, 0, 70)
    if face in ("east", "west"): return m(OURO[1 if face == "east" else 2], 230, 0, 70)
    d = y - x
    k = 3 if d > 3.6 else 1 if d < -3.6 else 2
    return m(OURO[k], 230, 0, 70)


# as fases em volta da estrela: (ângulo, forma)
LUAS = ((90, "cheia"), (0, "cheia"), (180, "cheia"), (270, "meia"), (45, "cresc_d"), (135, "cresc_e"), (315, "cresc_d"), (225, "cresc_e"))


def esmalte(face, x, y, z):
    if face not in ("north", "south"):
        return m(ESMALTE[2 if face == "up" else 0], 0, 0, 60)
    u = -x if face == "south" else x                                 # as costas espelham, para as luas lerem iguais
    for ang, f in LUAS:
        cx, cy = 2.9 * math.cos(math.radians(ang)), 2.9 * math.sin(math.radians(ang))
        dx, dy = u - cx, y - cy
        r = math.hypot(dx, dy)
        if r > (.5 if f == "cheia" else .7): continue
        dentro = (f == "cheia" or (f == "olho" and (r > .28)) or (f == "meia" and dy < .1)
                  or (f.startswith("cresc") and math.hypot(dx - (.45 if f == "cresc_d" else -.45), dy) > .55))
        if dentro: return m(OURO[3 if dy > .15 else 2], 230, 0, 70)
    # o esmalte: um só reflexo em faixa no alto à esquerda, sombra embaixo à direita
    d = y - x
    k = 3 if 4.0 < d < 4.8 else 1 if d < -3.0 else 2
    return m(ESMALTE[k], 0, 0, 40)


def pontas(longa, curta, vale):
    """os 16 vértices da estrela: quatro pontas longas, quatro curtas e os vales entre elas"""
    r = lambda k: longa if k % 4 == 0 else curta if k % 4 == 2 else vale
    return [(r(k) * math.cos(math.radians(k * 22.5)), r(k) * math.sin(math.radians(k * 22.5))) for k in range(16)]


def dentro(P, x, y):
    n = False
    for (ax, ay), (bx, by) in zip(P, P[1:] + P[:1]):
        if (ay > y) != (by > y) and x < ax + (y - ay) * (bx - ax) / (by - ay): n = not n
    return n


def estrela(raio, curto, emite, clara=False):
    """rosa de quatro pontas longas e quatro curtas, recortada"""
    P = pontas(raio, curto, raio * .36)

    def f(face, x, y, z):
        if face not in ("north", "south") or not dentro(P, x, y): return None
        k = 3 if (x < 0 and y >= 0) or abs(x) + abs(y) < .7 else 1 if (x > 0 and y < 0) else 2
        cor = OURO[k] if not clara else (h("fff6c8") if k >= 2 else h("ffe070"))
        return (cor, 230, emite, 60)
    return f


def nervura(emite):
    def f(face, x, y, z):
        k = 3 if face == "up" or (face in ("north", "south") and y > .2) else 1 if face in ("down", "east") else 2
        return (OURO[k], 230, emite, 60)
    return f


def elo(cor, plano):
    """um elo: placa vazada no meio. plano 'xy' ou 'zy' (os elos alternam o giro)"""
    metal = 230 if cor is OURO else 190

    def f(face, x, y, z):
        larga = ("north", "south") if plano == "xy" else ("east", "west")
        if face in larga:
            return None if f.miolo(y) and abs(x if plano == "xy" else z) < .28 else m(cor[2 if (x + z) < .2 else 1], metal, 0, 90)
        return m(cor[3 if face == "up" else 1], metal, 0, 90)
    f.miolo = lambda y: False
    return f


def emblema():
    q = M()
    corr = q.osso("em_corr", (0, 11.6, 0), "em_ges")   # o alto da corrente, onde a mão segura
    med = q.osso("em_med", (0, 6.6, 0), corr)          # o medalhão, pendurado no último elo
    cla = q.osso("em_clarao", (0, 0, 0), med)
    B = q.b
    # aro em degraus: quatro lados e três degraus em cada quarto
    B(-1.6, 1.6, 3.85, 4.6, -1.0, 1.0, aro, med)
    B(-1.6, 1.6, -4.6, -3.85, -1.0, 1.0, aro, med)
    B(-4.6, -3.85, -1.6, 1.6, -1.0, 1.0, aro, med)
    B(3.85, 4.6, -1.6, 1.6, -1.0, 1.0, aro, med)
    quarto = lambda s, a, b: (a, b) if s > 0 else (-b, -a)
    for sx in (-1, 1):
        for sy in (-1, 1):
            B(*quarto(sx, 1.6, 2.8), *quarto(sy, 3.35, 4.2), -.94, .94, aro, med)
            B(*quarto(sx, 2.8, 3.45), *quarto(sy, 2.8, 3.55), -.97, .97, aro, med)
            B(*quarto(sx, 3.35, 4.2), *quarto(sy, 1.6, 2.8), -.91, .91, aro, med)
    # esmalte azul-noite, recuado dentro do aro
    B(-1.6, 1.6, -3.85, 3.85, -.55, .55, esmalte, med)
    for sx in (-1, 1):
        B(*quarto(sx, 1.6, 2.8), -3.35, 3.35, -.55, .55, esmalte, med)
        B(*quarto(sx, 2.8, 3.35), -2.8, 2.8, -.55, .55, esmalte, med)
        B(*quarto(sx, 3.35, 3.85), -1.6, 1.6, -.55, .55, esmalte, med)
    # estrela em relevo, dos dois lados (quem joga se vê por trás)
    for s in (-1, 1):
        Z = lambda a, b: (a, b) if s > 0 else (-b, -a)
        B(-2.35, 2.35, -2.35, 2.35, *Z(.6, .85), estrela(2.35, 1.85, 52), med)
        B(-.22, .22, -1.45, 1.45, *Z(.8, 1.12), nervura(52), med)
        B(-1.45, 1.45, -.22, .22, *Z(.82, 1.1), nervura(52), med)
        B(-.45, .45, -.45, .45, *Z(.9, 1.3), nervura(52), med)
        B(-3.1, 3.1, -3.1, 3.1, *Z(1.33, 1.4), estrela(3.1, 2.4, 255, True), cla, luz=True)
    # argola de cima
    B(-1.15, 1.15, 6.0, 6.6, -.4, .4, aro, med)
    B(-1.15, -.55, 4.9, 6.0, -.37, .37, aro, med)
    B(.55, 1.15, 4.9, 6.0, -.37, .37, aro, med)
    B(-.75, .75, 4.4, 5.0, -.5, .5, aro, med)
    # corrente: ouro e ferro alternados, como no desenho
    for k, (y0, cor, plano) in enumerate(((6.15, OURO, "zy"), (7.65, FERRO, "xy"), (9.15, OURO, "zy"), (10.65, FERRO, "xy"))):
        f = elo(cor, plano)
        f.miolo = lambda y, y0=y0: y0 + .5 < y < y0 + 1.5
        if plano == "xy": B(-.72, .72, y0, y0 + 2.0, -.22, .22, f, corr)
        else: B(-.22, .22, y0, y0 + 2.0, -.72, .72, f, corr)
    return q


# ---------------------------------------------------------------- atlas


def pinta(c, face, tx):
    du, dv = {"north": (c["e"], c["h"]), "south": (c["e"], c["h"]), "east": (c["w"], c["h"]), "west": (c["w"], c["h"]),
              "up": (c["e"], c["w"]), "down": (c["e"], c["w"])}[face]
    w, a = max(1, int(round(du * tx))), max(1, int(round(dv * tx)))
    cor, mer = np.zeros((a, w, 4), np.uint8), np.zeros((a, w, 3), np.uint8)
    for j in range(a):
        for i in range(w):
            u, v = (i + .5) / w, (j + .5) / a
            x, y, z = c["x"] + u * c["e"], c["y"] + (1 - v) * c["h"], c["z"] + u * c["w"]
            if face == "north": z = c["z"]
            elif face == "south": x, z = c["x"] + (1 - u) * c["e"], c["z"] + c["w"]
            elif face == "east": x, z = c["x"], c["z"] + (1 - u) * c["w"]
            elif face == "west": x = c["x"] + c["e"]
            else:
                y, z = c["y"] + (c["h"] if face == "up" else 0), c["z"] + (1 - v) * c["w"]
            r = c["p"](face, x, y, z)
            if r is None: continue
            rgb, metal, emite, rug = r
            cor[j, i] = (*rgb, 255); mer[j, i] = (metal, emite, rug)
    return cor, mer


def atlas(C, escalas=(3.6, 3.2, 3.0, 2.6, 2.3, 2.0)):
    """retalhos iguais dividem lugar; devolve cor, mer, brilho, uv de cada caixa, lado e texels por px"""
    for lado, tx in ((128, t) for t in escalas):
        vistos, chaves = {}, []
        for c in C:
            for f in FACES:
                cor, mer = pinta(c, f, tx)
                k = (cor.shape[1], cor.shape[0], cor.tobytes(), mer.tobytes())
                vistos.setdefault(k, (cor, mer)); chaves.append(k)
        lugar, x, y, alt = {}, 0, 0, 0
        for k in sorted(vistos, key=lambda k: (-k[1], -k[0])):
            w, a = k[0], k[1]
            if x + w > lado: x, y, alt = 0, y + alt, 0
            if y + a > lado or w > lado: break
            lugar[k] = (x, y); x += w; alt = max(alt, a)
        else:
            break
    else:
        raise AssertionError("atlas cheio")
    cor, mer = np.zeros((lado, lado, 4), np.uint8), np.zeros((lado, lado, 3), np.uint8)
    mer[..., 2] = 255
    for k, (x, y) in lugar.items():
        cor[y:y + k[1], x:x + k[0]], mer[y:y + k[1], x:x + k[0]] = vistos[k]
    # passe de brilho: no entity_emissive_alpha brilha na proporção da transparência (12 cheio, 255 apagado)
    e = mer[..., 1].astype(int)
    glow = np.where(((e > 0) & (cor[..., 3] > 0))[..., None], cor, 0).astype(np.uint8)
    glow[..., 3] = np.where((e > 0) & (cor[..., 3] > 0), np.clip(255 - e, 12, 235), 0)
    uvs = [{f: {"uv": list(lugar[chaves[i * 6 + j]]), "uv_size": [chaves[i * 6 + j][0], chaves[i * 6 + j][1]]}
            for j, f in enumerate(FACES)} for i in range(len(C))]
    return cor, mer, glow, uvs, lado, tx


def cubos(C, uvs, base):
    """caixas no formato do .geo.json; `base` = onde fica o (0, 0, 0) do modelo"""
    r = lambda v: round(float(v), 4)
    out = []
    for c, uv in zip(C, uvs):
        o = {"origin": [r(base[0] + c["x"]), r(base[1] + c["y"]), r(base[2] + c["z"])], "size": [r(c["e"]), r(c["h"]), r(c["w"])], "uv": uv}
        if c.get("rz"):
            o.update(pivot=[r(base[0] + c["x"] + c["e"] / 2), r(base[1] + c["y"] + c["h"] / 2), r(base[2] + c["z"] + c["w"] / 2)], rotation=[0, 0, c["rz"]])
        out.append(o)
    return out


# ---------------------------------------------------------------- ícones 32x32 (contorno de 1 px, luz do alto à esquerda)

CONTORNO = (0x18, 0x0c, 0x22, 255)


def _contorna(im):
    a = np.array(im)
    cheio = a[..., 3] > 0
    viz = np.zeros_like(cheio)
    viz[1:] |= cheio[:-1]; viz[:-1] |= cheio[1:]; viz[:, 1:] |= cheio[:, :-1]; viz[:, :-1] |= cheio[:, 1:]
    a[viz & ~cheio] = CONTORNO
    return Image.fromarray(a)


def icone_diario():
    im = Image.new("RGBA", (32, 32), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    P = lambda pts, c: d.polygon(pts, fill=(*c, 255))
    L = lambda pts, c, w=1: d.line(pts, fill=(*c, 255), width=w)
    # mapas saindo por cima e pela direita
    P([(14, 2), (21, 1), (22, 8), (15, 9)], PAPEL[3]); P([(17, 2), (19, 2), (20, 4), (17, 4)], MAPA_V[2])
    P([(21, 3), (25, 3), (26, 9), (21, 9)], PAPEL[2]); P([(23, 4), (24, 4), (24, 5), (23, 5)], MAPA_A[2])
    P([(25, 11), (30, 11), (30, 16), (25, 17)], PAPEL[3]); P([(27, 12), (29, 12), (29, 14), (27, 14)], MAPA_V[2])
    # capa de trás, miolo e lombada
    P([(8, 6), (28, 7), (25, 30), (5, 28)], COURO[1])
    P([(24, 7), (27, 8), (24, 28), (21, 27)], PAPEL[2])
    for y in (12, 17, 22):
        L([(23, y), (26, y)], PAPEL[1])
    P([(5, 26), (22, 27), (22, 29), (6, 28)], PAPEL[1])
    # capa da frente com a moldura
    P([(7, 5), (25, 6), (22, 27), (3, 26)], COURO[2])
    L([(7, 5), (25, 6)], COURO[3]); L([(7, 5), (3, 26)], COURO[3])
    L([(9, 7), (23, 8), (20, 25), (6, 24), (9, 7)], COURO[1])
    P([(9, 8), (14, 8), (13, 11), (9, 12)], COURO[3])
    # cinta, fivela quadrada e a ponta
    P([(4, 17), (24, 18), (23, 22), (3, 21)], CINTA[2]); L([(4, 17), (24, 18)], CINTA[3]); L([(3, 21), (23, 22)], CINTA[1])
    P([(24, 18), (26, 19), (25, 23), (23, 22)], CINTA[0])
    P([(12, 15), (20, 16), (19, 24), (11, 23)], LATAO[2])
    P([(14, 18), (17, 18), (17, 21), (14, 21)], CINTA[2])
    L([(12, 15), (20, 16)], LATAO[3]); L([(12, 15), (11, 23)], LATAO[3]); L([(11, 23), (19, 24)], LATAO[1]); L([(20, 16), (19, 24)], LATAO[1])
    L([(13, 20), (16, 20)], LATAO[3])
    L([(12, 24), (10, 26)], CINTA[2], 2)
    # pena em diagonal
    P([(14, 15), (15, 11), (19, 7), (23, 5), (22, 9), (19, 12), (17, 15)], PENA[2])
    L([(14, 15), (22, 6)], PENA[1]); L([(15, 11), (19, 7)], PENA[3]); L([(19, 7), (22, 5)], PENA[3])
    # fita vermelha
    P([(7, 27), (11, 27), (10, 31), (9, 29), (6, 31)], FITA[2]); L([(7, 27), (6, 30)], FITA[3]); L([(10, 28), (10, 30)], FITA[1])
    return _contorna(im)


def icone_emblema():
    """o medalhão com a argola, sem corrente"""
    im = Image.new("RGBA", (32, 32), (0, 0, 0, 0))
    a = np.array(im)
    cx, cy, R = 15.5, 17.5, 13.4
    for y in range(32):
        for x in range(32):
            dx, dy = x - cx, y - cy
            r = math.hypot(dx, dy)
            luz = -dx - dy
            if r <= R:
                if r > R - 2.3:
                    k = 3 if luz > 9 else 0 if luz < -13 else 1 if luz < -4 else 2
                    a[y, x] = (*OURO[k], 255)
                else:
                    k = 3 if (luz > 8 and r > R - 3.7) else 1 if luz < -7 else 2
                    a[y, x] = (*ESMALTE[k], 255)
    im = Image.fromarray(a)
    d = ImageDraw.Draw(im)
    P = lambda pts, c: d.polygon(pts, fill=(*c, 255))
    pt = lambda x, y, c: im.putpixel((x, y), (*c, 255))
    # estrela: quatro pontas longas e quatro curtas, cheia no miolo, clara em cima à esquerda
    P8 = pontas(8.4, 6.8, 3.3)
    for y in range(32):
        for x in range(32):
            dx, dy = x + .5 - 16.0, 18.0 - (y + .5)
            if dentro(P8, dx, dy):
                pt(x, y, OURO[3] if dx - dy < -2 else OURO[1] if dx - dy > 4 else OURO[2])
    for p in ((15, 17), (15, 16), (14, 17), (14, 16)):
        pt(*p, h("fff6c8"))
    # fases: ponto em cima, discos aos lados, meia embaixo, crescentes nas diagonais
    for x, y in ((15, 7), (16, 7), (6, 17), (6, 18), (25, 17), (25, 18), (15, 28), (16, 28)):
        pt(x, y, OURO[2])
    for x, y, s in ((8, 10, 1), (23, 10, -1), (8, 25, 1), (23, 25, -1)):
        pt(x, y, OURO[2]); pt(x, y - 1, OURO[3]); pt(x, y + 1, OURO[1]); pt(x + s, y - 1, OURO[3]); pt(x + s, y + 1, OURO[1])
    # argola
    d.rectangle([13, 1, 18, 5], outline=(*OURO[2], 255))
    d.line([(13, 1), (18, 1)], fill=(*OURO[3], 255))
    d.line([(18, 2), (18, 5)], fill=(*OURO[1], 255))
    return _contorna(im)
