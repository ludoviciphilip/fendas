"""As quatro varinhas (docs/concept/varinhas_vassouras, opção 1 de cada). Mesmo formato de focos_concept.py: px a partir do
meio da mão, y ao longo do item, z- = frente, x+ = direita de quem olha de frente; `OSSOS_*` são as peças com movimento.
Pega-se no terço de baixo (y -5 .. 11).

Ligar no gerador (addon/scripts/gen_armas.py), antes do `if __name__ == "__main__":`:
    import varinhas; varinhas.liga(globals())
O atlas é próprio (64x64, desenhado face a face), por isso `liga` troca o modelo3d só para as varinhas."""
import json
import math
import numpy as np
from PIL import Image
from focos_concept import bloco, chapa

TOPO = 11.0
FOLGA = .1


def h(s): return [tuple(int(c[i:i + 2], 16) for i in (0, 2, 4)) for c in s.split()]


# matéria: (4 tons: linha, sombra, base, luz), desenho, metal, aspereza, brilha
MATS = {}


def mat(nome, cores, desenho="liso", metal=0, aspereza=200, luz=0): MATS[nome] = (h(cores), desenho, metal, aspereza, luz)


mat("av_lenho", "2e1c10 5a3c25 7a5232 a17649", "veio")
mat("av_casca", "22140b 3f2a19 563823 6f4c30", "veio")
mat("av_cobre", "55281a 9a4c30 c96f47 f0a277", "liso", 180, 100)
mat("av_cristal", "3a66a0 5590cc 7ab8e8 d9f4ff", "cristal", 60, 40, 170)
mat("av_ponta", "4a7cc0 7fbcea b4e2fa ffffff", "cristal", 60, 40, 210)
mat("lu_prata", "465264 7688a0 a3b3c6 e2ecf4", "metal", 170, 80)
mat("lu_fio", "65748a 9aabc0 c6d4e2 f6fbff", "metal", 170, 70)
mat("lu_anel", "333e4e 56667c 8395ac bccbda", "metal", 170, 90)
mat("lu_lua", "5d6d84 8a9db6 aabacd d4e0ec", "chapado", 170, 75)
mat("lu_borda", "7488a2 a9bbd0 cfdcea f8fcff", "chapado", 170, 65)
mat("lu_perola", "8495c0 bccbee e2ecff ffffff", "perola", 0, 40, 190)
mat("br_raiz", "0b0906 1c1810 2d281a 474028", "veio")
mat("br_no", "080605 16110f 231c17 372d22", "veio")
mat("br_musgo", "1d2c10 34491c 4d6a28 739238", "musgo")
mat("br_fundo", "050703 070b05 0b1108 132010", "liso")
mat("br_olho", "0b3c22 157040 2aa250 7fe08c", "perola", 0, 60, 150)
mat("br_iris", "24863a 45c556 7ee878 c4ffb4", "cristal", 0, 50, 220)
mat("br_pupila", "020602 041005 071a09 0c2a10", "liso")
mat("br_brilho", "d8ffd0 eaffe4 f6fff2 ffffff", "liso", 0, 40, 255)
mat("es_latao", "3f2a12 7d5c2a b08a43 e8c878", "metal", 180, 90)
mat("es_claro", "634718 a27c34 d0a850 fbe39a", "metal", 180, 80)
mat("es_escuro", "261808 4a3318 6b4c24 8f6c36", "metal", 140, 130)
mat("es_nucleo", "c98a20 ffd45a fff0ac ffffff", "cristal", 0, 40, 255)


def barra(a, b, grossura, m, z=0.0, fundo=None, sobra=.3, osso=None):
    """barra no plano X-Y entre dois pontos (o mesmo `rz` de focos_concept: topo para +x)"""
    (ax, ay), (bx, by) = a, b
    c = bloco((ax + bx) / 2, (ay + by) / 2, z, grossura, math.hypot(bx - ax, by - ay) + sobra, fundo or grossura, m, osso)
    ang = math.degrees(math.atan2(bx - ax, by - ay))
    if abs(ang) > .5: c["rz"] = round(ang, 1)
    return c


# ---------------------------------------------------------------- folga entre faces

def _rot(c):
    """matriz e centro de giro da caixa, na convenção do arquivo (rot_matrix(-x, y, -z))"""
    ry = c.get("gira", 0)
    if ry: ang, pivo = (0, ry, 0), np.zeros(3)
    else:
        pivo = np.array([c["x"] + c["e"] / 2, c["y"] + c["h"] / 2, c["z"] + c["w"] / 2])
        ang = (c.get("rx", 0), 0, c.get("rz", 0))
        if c.get("rx"): pivo = np.array(c["em"], float)
    a, b, g = (math.radians(v) for v in (-ang[0], ang[1], -ang[2]))
    X = np.array([[1, 0, 0], [0, math.cos(a), -math.sin(a)], [0, math.sin(a), math.cos(a)]])
    Y = np.array([[math.cos(b), 0, math.sin(b)], [0, 1, 0], [-math.sin(b), 0, math.cos(b)]])
    Z = np.array([[math.cos(g), -math.sin(g), 0], [math.sin(g), math.cos(g), 0], [0, 0, 1]])
    return Z @ Y @ X, pivo


def _faces(c):
    M, piv = _rot(c)
    lo = np.array([c["x"], c["y"], c["z"]]); tam = np.array([c["e"], c["h"], c["w"]])
    out = []
    for k in range(3):
        u, v = [i for i in range(3) if i != k]
        for s in (0, 1):
            q = []
            for du, dv in ((0, 0), (1, 0), (1, 1), (0, 1)):
                p = lo.copy(); p[k] += s * tam[k]; p[u] += du * tam[u]; p[v] += dv * tam[v]
                q.append(M @ (p - piv) + piv)
            out.append((k, M[:, k] * (1 if s else -1), np.array(q)))
    return out


def _sobrepoe(A, B, n):
    e1 = A[1] - A[0]; e1 /= np.linalg.norm(e1); e2 = np.cross(n, e1)
    a, b = [np.array([[p @ e1, p @ e2] for p in Q]) for Q in (A, B)]
    for P in (a, b):
        for i in range(4):
            d = P[(i + 1) % 4] - P[i]; eixo = np.array([-d[1], d[0]])
            x, y = a @ eixo, b @ eixo
            if min(x.max(), y.max()) - max(x.min(), y.min()) < .05 * np.linalg.norm(eixo): return False
    return True


def coladas(C, folga=FOLGA):
    """pares (i, j, eixo de j) com faces de mesma direção a menos de `folga` e sobrepostas, no mesmo osso ou entre osso e `arma`"""
    F = [_faces(c) for c in C]
    ruins = []
    for i in range(len(C)):
        for j in range(i + 1, len(C)):
            a, b = C[i].get("osso"), C[j].get("osso")
            if a != b and a and b: continue
            for _, na, qa in F[i]:
                for k, nb, qb in F[j]:
                    if na @ nb > .9999 and abs((qb[0] - qa[0]) @ na) < folga - 1e-6 and _sobrepoe(qa, qb, na):
                        ruins.append((i, j, k))
    return ruins


def fecha(C):
    """desencontra faces mexendo o mínimo: tenta engrossar ou afinar um pouco uma das duas caixas do par"""
    F = [_faces(c) for c in C]

    def com(j):
        n = 0
        for i in range(len(C)):
            if i == j: continue
            a, b = C[i].get("osso"), C[j].get("osso")
            if a != b and a and b: continue
            for _, na, qa in F[i]:
                for _, nb, qb in F[j]:
                    if na @ nb > .9999 and abs((qb[0] - qa[0]) @ na) < FOLGA - 1e-6 and _sobrepoe(qa, qb, na): n += 1
        return n

    for _ in range(400):
        ruins = coladas(C)
        if not ruins: return C
        i, j, eixo = ruins[0]
        melhor = None
        for d in (.055, -.055, .11, -.11, .165, -.165, .22, -.22, .3, -.3):
            for quem in (j, i):
                for ax in (eixo, (eixo + 1) % 3, (eixo + 2) % 3):
                    if quem == i and ax != eixo: continue
                    k, t = (("x", "e"), ("y", "h"), ("z", "w"))[ax]
                    for move in (False, True):
                        antes, n0 = (C[quem][k], C[quem][t]), com(quem)
                        if not move and antes[1] + 2 * d < .18: continue
                        C[quem][k] -= d
                        if not move: C[quem][t] += 2 * d
                        F[quem] = _faces(C[quem])
                        ganho = n0 - com(quem)
                        if ganho > 0:
                            melhor = (quem, ganho)
                            break
                        C[quem][k], C[quem][t] = antes; F[quem] = _faces(C[quem])
                    if melhor: break
                if melhor: break
            if melhor: break
        if not melhor: raise AssertionError((C[i], C[j], eixo))
    raise AssertionError(coladas(C)[:6])


# ---------------------------------------------------------------- aprendiz: galho de aveleira, cristal e três voltas de cobre

OSSOS_APRENDIZ = {"cristal": {"pivot": (0, 8.6, 0)}}


def aprendiz():
    C = []
    B = lambda *a, **k: C.append(bloco(*a, **k))
    # galho em trechos deslocados, cada junta um degrau
    for y0, y1, x, z, e in ((-5.0, -3.0, .12, .0, 1.5), (-3.2, -.7, -.3, .12, 1.34), (-.9, 1.3, .25, -.12, 1.46),
                            (1.1, 2.9, .62, .08, 1.26), (2.7, 4.6, .02, .22, 1.42), (4.4, 6.5, -.3, -.02, 1.3)):
        B(x, (y0 + y1) / 2, z, e, y1 - y0, e, "av_lenho")
    for x, y, z, sx, sy, sz in ((-.68, -3.1, .1, .7, .9, 1.0), (.78, -.8, -.2, .6, .8, .9), (.98, 2.8, .1, .7, .7, 1.0),
                                (-.62, 4.5, -.25, .65, 1.0, .8), (.55, -4.5, -.55, .6, .8, .6), (-.6, .5, .5, .6, 1.3, .6)):
        B(x, y, z, sx, sy, sz, "av_casca")
    B(.12, -5.1, 0, 1.18, .3, 1.18, "av_casca")
    # três voltas de fio de cobre, frouxas, na metade de baixo do cristal
    for y, e, rz in ((6.4, 2.5, 6), (7.15, 2.36, -5), (7.9, 2.22, 4)):
        c = bloco(0, y, 0, e, .46, e, "av_cobre"); c["rz"] = rz; C.append(c)
    C.append(barra((-.95, 5.2), (-.55, 6.6), .34, "av_cobre", z=-.72))
    # cristal facetado: dois prismas cruzados e a ponta comprida em degraus
    n = len(C)
    B(0, 7.95, 0, 1.56, 3.1, 1.56, "av_cristal")
    c = bloco(0, 8.0, 0, 1.42, 2.8, 1.42, "av_cristal"); c["gira"] = 45; C.append(c)
    B(0, 9.75, 0, 1.3, .6, 1.3, "av_ponta")
    B(0, 10.25, 0, .92, .55, .92, "av_cristal")
    B(0, 10.75, 0, .5, .55, .5, "av_ponta")
    B(-.3, 9.2, -.74, .4, .9, .3, "av_ponta")
    B(.74, 9.1, .26, .3, .7, .4, "av_ponta")
    for c in C[n:]: c["osso"] = "cristal"
    return fecha(C)


# ---------------------------------------------------------------- lua: prata, crescente e pérola solta

PEROLA = (.65, 8.6)
OSSOS_LUA = {"perola": {"pivot": (PEROLA[0], PEROLA[1], 0)}}


def lua():
    C = []
    B = lambda *a, **k: C.append(bloco(*a, **k))
    B(0, -4.6, 0, 1.85, .8, 1.85, "lu_anel"); B(0, -3.95, 0, 1.4, .6, 1.4, "lu_prata")
    B(0, .2, 0, 1.08, 8.2, 1.08, "lu_prata")
    for y, e, a, m in ((-2.7, 1.75, .6, "lu_anel"), (-2.0, 1.4, .34, "lu_fio"), (1.7, 1.8, .55, "lu_anel"), (2.4, 1.42, .34, "lu_fio"),
                       (4.0, 1.75, .6, "lu_anel"), (4.75, 2.3, .6, "lu_fio")):
        B(0, y, 0, e, a, e, m)
    B(0, 5.3, 0, 1.3, .7, 1.3, "lu_anel")
    # crescente aberto para o alto à direita; miolo (m) grosso e borda fina (cunha, não lâmina)
    p, W = .5, 13
    cx, cy = 0.0, 8.3
    linhas = ("......ccc....",
              "....ccccc....",
              "...ccaa......",
              "..cama.......",
              ".cam.........",
              ".cmm.........",
              ".cmm.........",
              ".cmma......cc",
              ".camma....ccc",
              "..cammaaaaaa.",
              "...caammaaa..",
              "....aaaaaa...",
              "......aaa....")
    # a espessura cai do meio do arco (embaixo, à esquerda) para as duas pontas: 1,8 -> .7
    fundo = {"0": 1.8, "1": 1.25, "2": .7}

    def zona(i, j):
        x, y = i - 6, 6 - j
        d = abs((math.degrees(math.atan2(y, x)) - 232 + 180) % 360 - 180)      # graus a partir do meio
        z = 0 if d < 55 else 1 if d < 100 else 2
        return str(max(z, {11: 1, 12: 2}.get(j, 0)))      # a barriga também afina: de lado vira lente, não bloco
    G2, leg = [], {}
    for j, l in enumerate(linhas):
        s2 = ""
        for i, q in enumerate(l):
            if q == ".": s2 += "."; continue
            z = zona(i, j)
            k = "abcdef"["acm".index(q.replace("m", "a")) * 3 + int(z)]
            leg[k] = ("lu_borda" if q == "c" else "lu_lua", 0, fundo[z])
            s2 += k
        G2.append(s2)
    n = len(C)
    C += chapa(G2, leg, cx - W * p / 2, cy + W * p / 2, p)
    for c in C[n:]: c["grade"] = (linhas, cx - W * p / 2, cy + W * p / 2, p)
    # pérola: três caixas cruzadas (redonda de qualquer lado), sem tocar na lua
    x, y = PEROLA
    n = len(C)
    B(x, y, 0, 1.96, 1.2, 1.2, "lu_perola"); B(x, y, 0, 1.44, 1.96, 1.44, "lu_perola"); B(x, y, 0, 1.2, 1.44, 1.96, "lu_perola")
    for c in C[n:]: c["osso"] = "perola"
    return fecha(C)


# ---------------------------------------------------------------- bruxa: raiz negra, musgo, nó em volta do olho

OLHO = (0.0, 7.9)
OSSOS_BRUXA = {"olho": {"pivot": (OLHO[0], OLHO[1], 0)}}


def bruxa():
    C = []
    B = lambda *a, **k: C.append(bloco(*a, **k))
    pts = ((.15, -5.0), (-.6, -2.9), (.55, -.7), (-.45, 1.4), (.55, 3.4), (-.05, 5.2))
    for k, (a, b) in enumerate(zip(pts, pts[1:])):
        C.append(barra(a, b, (1.4, 1.52, 1.34, 1.5, 1.38)[k], "br_raiz", z=(.3, -.32, .26, -.28, .08)[k]))
    # segundo veio, enroscado: passa pela frente e por trás
    C.append(barra((-.7, -4.2), (.5, -2.6), .6, "br_no", z=-.66))
    C.append(barra((.75, -1.6), (-.55, .6), .6, "br_no", z=.68))
    C.append(barra((-.8, 1.7), (.7, 3.2), .62, "br_no", z=-.66))
    C.append(barra((.7, 3.6), (-.5, 5.0), .56, "br_no", z=.66))
    # raminhos da haste
    C.append(barra((-.6, -2.7), (-2.0, -1.7), .55, "br_raiz", sobra=.2)); C.append(barra((-1.8, -1.85), (-2.1, -.8), .42, "br_no", sobra=.15))
    C.append(barra((.6, 1.0), (1.8, 2.4), .52, "br_raiz", sobra=.2))
    # nó: aro retorcido e irregular em volta do olho (fundo em z alternado para não coincidir)
    aro = ((-.05, 5.15), (-1.9, 5.9), (-2.45, 7.9), (-1.85, 9.8), (-.1, 10.45), (1.7, 9.7), (2.45, 8.1), (1.95, 6.2), (-.05, 5.15))
    for k, (a, b) in enumerate(zip(aro, aro[1:])):
        C.append(barra(a, b, (1.15, 1.0, 1.1, .92)[k % 4], "br_raiz" if k % 3 else "br_no", fundo=(1.7, 1.42)[k % 2], sobra=.45))
    # galhos que saem do nó
    for a, b, g, z in (((-2.3, 8.8), (-3.4, 10.2), .56, .1), ((-1.2, 10.1), (-1.5, 11.0), .5, -.1), ((1.3, 9.9), (2.5, 10.9), .55, .15),
                       ((2.35, 7.4), (3.5, 8.0), .48, -.15), ((-2.2, 6.3), (-3.3, 6.2), .45, .2)):
        C.append(barra(a, b, g, "br_no", z=z, sobra=.2))
    # duas garras que abraçam o olho pela frente e por trás
    B(-1.75, 9.15, -1.05, .5, .5, 1.3, "br_no"); B(-1.45, 8.85, -1.6, .5, .9, .42, "br_raiz")
    B(1.6, 6.85, 1.05, .5, .5, 1.3, "br_no"); B(1.3, 7.15, 1.6, .5, .9, .42, "br_raiz")
    # musgo em tufos e fiapos pendurados
    for x, y, z, sx, sy, sz in ((-1.7, 10.15, -.55, 1.1, .7, .8), (1.85, 6.35, -.6, .8, .9, .8), (-2.45, 6.95, .35, .6, 1.1, 1.2),
                                (-.55, .7, -.72, .8, 1.0, .4), (-1.6, 5.2, -.3, .36, 1.4, .4),
                                (-2.25, 5.5, -.5, .34, 1.1, .34)):
        B(x, y, z, sx, sy, sz, "br_musgo")
    # órbita escura (aparece quando o olho fecha) e o olho, com pupila vertical na frente e atrás
    x, y = OLHO
    B(x, y, 0, 3.3, 3.3, .5, "br_fundo")
    n = len(C)
    B(x, y, 0, 2.3, 2.3, 1.9, "br_olho"); B(x, y, 0, 2.8, 1.4, 1.5, "br_olho"); B(x, y, 0, 1.4, 2.8, 1.5, "br_olho")
    for s in (-1, 1):
        B(x, y, s * 1.0, 1.6, 1.9, .3, "br_iris")
        B(x, y, s * 1.19, .5, 1.6, .26, "br_pupila")
        B(x - s * .55, y + .55, s * 1.24, .34, .34, .2, "br_brilho")
    for c in C[n:]: c["osso"] = "olho"
    return fecha(C)


# ---------------------------------------------------------------- estrelas: latão, esfera armilar e o cubo de luz

ARM = 7.75
OSSOS_ESTRELAS = {n: {"pivot": (0, ARM, 0)} for n in ("aro_a", "aro_b", "aro_c", "nucleo")}


def _aro(C, plano, diametro, t, m, osso):
    """aro fino de 8 lados; `diametro` = por fora, `t` = seção. Barras alternadas desencontradas em .11 na espessura,
    para as quinas não piscarem."""
    ap = diametro / 2 - t / 2
    lado = 2 * ap * math.tan(math.radians(22.5)) + t * .45
    for k in range(8):
        a, d = k * 45, .056 if k % 2 else -.056
        if plano == "xy":        # em pé, de frente
            c = bloco(ap * math.cos(math.radians(a)), ARM + ap * math.sin(math.radians(a)), d, t, lado, t, m, osso)
            if a % 180: c["rz"] = -a
        elif plano == "xz":      # deitado: gira em volta do eixo da varinha
            c = bloco(0, ARM + d, -ap, lado, t, t, m, osso)
            if a: c["gira"] = a
        else:                    # "yz": em pé, de lado; gira em x em volta do centro
            c = bloco(d, ARM + ap, 0, t, t, lado, m, osso)
            if a: c.update(rx=a, em=(0, ARM, 0))
        C.append(c)


def estrelas():
    C = []
    B = lambda *a, **k: C.append(bloco(*a, **k))
    B(0, -4.65, 0, 1.8, .7, 1.8, "es_latao"); B(0, -3.95, 0, 1.3, .7, 1.3, "es_escuro")
    B(0, -1.35, 0, 1.38, 4.8, 1.38, "es_escuro")
    for y, e, a, m in ((-3.35, 1.72, .5, "es_claro"), (-1.9, 1.66, .4, "es_latao"), (-.45, 1.72, .4, "es_latao"), (1.2, 1.85, .6, "es_claro")):
        B(0, y, 0, e, a, e, m)
    B(0, 2.8, 0, 1.08, 3.0, 1.08, "es_latao")
    B(0, 3.95, 0, 1.9, .55, 1.9, "es_claro"); B(0, 4.6, 0, 1.35, .8, 1.35, "es_latao")
    _aro(C, "xy", 6.6, .58, "es_latao", "aro_a")
    _aro(C, "yz", 6.0, .5, "es_claro", "aro_b")
    _aro(C, "xz", 5.4, .5, "es_escuro", "aro_c")
    B(0, ARM + 3.5, 0, .7, .5, .7, "es_claro", osso="aro_a")
    c = bloco(0, ARM, 0, 2.0, 2.0, 2.0, "es_nucleo", "nucleo"); c["gira"] = 45; C.append(c)
    return fecha(C)


VARINHAS = {
    "varinha_aprendiz": (aprendiz, OSSOS_APRENDIZ),
    "varinha_lua": (lua, OSSOS_LUA),
    "varinha_bruxa": (bruxa, OSSOS_BRUXA),
    "varinha_estrelas": (estrelas, OSSOS_ESTRELAS),
}


# ---------------------------------------------------------------- textura: cada face desenhada em 4 tons, sem ruído

def contorno(c, w, h_, face):
    """frente e costas de uma caixa de `chapa`: cada texel olha a sua célula; na beira da silhueta vai a linha escura"""
    linhas, x0, topo, p = c["grade"]
    cores = MATS[c["mat"]][0]
    cheia = lambda i, j: 0 <= j < len(linhas) and 0 <= i < len(linhas[j]) and linhas[j][i] != "."
    out = np.zeros((h_, w, 4), np.uint8); out[..., 3] = 255
    meio = min(max(c["x"] + c["e"] / 2, x0), x0 + len(linhas[0]) * p)
    for v in range(h_):
        for u in range(w):
            fx = (u + .5) / w if face == "north" else 1 - (u + .5) / w
            x, y = c["x"] + fx * c["e"], c["y"] + c["h"] * (1 - (v + .5) / h_)
            gx, gy = (min(max(x, meio - 99), meio + 99) - x0) / p, (topo - y) / p
            i, j = int(gx), int(gy)
            fx_, fy_ = gx - i, gy - j
            beira = (fx_ < .7 and not cheia(i - 1, j)) or (fx_ > .3 and not cheia(i + 1, j)) or (fy_ < .7 and not cheia(i, j - 1)) or (fy_ > .3 and not cheia(i, j + 1))
            k = 0 if beira and cheia(i, j) else 3 if cheia(i, j) and linhas[j][i] == "c" else 2
            out[v, u, :3] = np.array(cores[k]) if k else (np.array(cores[0]) + np.array(cores[1])) // 2
    return out


def pinta(m, w, h_, face):
    """retalho w x h de uma face: planos limpos, luz de um lado, sombra do outro e linha escura nas bordas"""
    cores, desenho, _, _, luz = MATS[m]
    linha, sombra, base, claro = cores
    a = np.zeros((h_, w), int) + 2
    if desenho == "cristal":
        for y in range(h_):
            for x in range(w):
                d = x / max(1, w - 1) + y / max(1, h_ - 1) * .6
                a[y, x] = 3 if d < .45 else 2 if d < 1.05 else 1
        if w >= 4 and h_ >= 4: a[-1, :] = 0; a[:, -1] = 0; a[0, :-1] = 3
    elif desenho == "perola":
        if w >= 3: a[:, -1] = 1
        if h_ >= 3: a[-1, :] = 1
        if w >= 3 and h_ >= 3: a[-1, -1] = 0
        a[:max(1, h_ // 3), :max(1, w // 3)] = 3
    elif desenho == "chapado":
        pass
    elif desenho == "musgo":
        a[:max(1, h_ // 3), :] = 3
        if h_ >= 3:
            for x in range(w): a[h_ - 1 - (x % 3 == 1):, x] = 0 if x % 3 != 1 else 1
    else:
        if w >= 3:
            a[:, -1] = 1
            a[:, 1 if w >= 4 else 0] = 3 if desenho in ("metal", "veio") else 2
        if desenho == "veio" and w >= 4:
            a[: max(1, h_ * 2 // 3), w * 2 // 3] = 1
            if h_ >= 7: a[h_ // 2, 1] = 2
        if desenho == "metal" and w >= 5: a[:, 0] = 2
        if h_ >= 3: a[-1, :] = 0
        if w >= 6: a[:, -1] = 0
        if h_ >= 5 and desenho == "metal": a[0, :] = 3
    if desenho == "chapado" and face not in ("north", "south"):
        a[:] = 2
        if face in ("east", "west"):
            a[:, w // 2] = 3
            if w >= 4: a[:, 0] = 0; a[:, -1] = 0
        else:
            a[h_ // 2, :] = 3
            if h_ >= 4: a[0, :] = 0; a[-1, :] = 0
    k = {"north": 1.0, "south": .95, "east": .86, "west": .86, "up": 1.12, "down": .7}[face]
    if luz: k = {"up": 1.05, "down": .85, "east": .94, "west": .94}.get(face, 1.0)
    rgb = np.clip(np.array(cores, float)[a] * k, 0, 255).astype(np.uint8)
    return np.dstack([rgb, np.full((h_, w), 255, np.uint8)])


FACES = ("north", "south", "east", "west", "up", "down")


def _pedidos(C, tx):
    for c in C:
        e, a, w = c["e"], c["h"], c["w"]
        for f, (du, dv) in zip(FACES, ((e, a), (e, a), (w, a), (w, a), (e, w), (e, w))):
            yield max(1, int(round(du * tx))), max(1, int(round(dv * tx))), f


def atlas(C):
    """empacota os retalhos (iguais são divididos) num quadrado de 64; devolve cor, mer, brilho e o uv de cada caixa"""
    for tx in (3.0, 2.6, 2.3, 2.0, 1.7, 1.45, 1.2):
        vistos, chaves = {}, []
        for i, (w, a, f) in enumerate(_pedidos(C, tx)):
            c = C[i // 6]; m = c["mat"]
            px = contorno(c, w, a, f) if "grade" in c and f in ("north", "south") else pinta(m, w, a, f)
            k = (w, a, MATS[m][2:], px.tobytes())
            vistos.setdefault(k, px); chaves.append(k)
        lugar, x, y, alt = {}, 0, 0, 0
        for k in sorted(vistos, key=lambda k: (-k[1], -k[0])):
            w, a = k[0], k[1]
            if x + w > 64: x, y, alt = 0, y + alt, 0
            if y + a > 64: break
            lugar[k] = (x, y); x += w; alt = max(alt, a)
        else:
            break
    else:
        raise AssertionError("não cabe em 64x64")
    cor = np.zeros((64, 64, 4), np.uint8); mer = np.zeros((64, 64, 3), np.uint8); glow = np.zeros_like(cor)
    for k, (x, y) in lugar.items():
        w, a, (metal, asp, luz) = k[:3]
        cor[y:y + a, x:x + w] = vistos[k]
        mer[y:y + a, x:x + w] = (metal, luz * 9 // 10, asp)
        if luz:
            glow[y:y + a, x:x + w] = vistos[k]
            glow[y:y + a, x:x + w, 3] = luz
    uvs = [{f: {"uv": list(lugar[chaves[i * 6 + j]]), "uv_size": [chaves[i * 6 + j][0], chaves[i * 6 + j][1]]} for j, f in enumerate(FACES)} for i in range(len(C))]
    return cor, mer, glow, uvs, tx


def monta(nome, punho, u=1.0):
    """(caixas da `arma`, ossos soltos, cor, mer, brilho) no formato do .geo.json"""
    fn, OSSOS = VARINHAS[nome]
    C = fn()
    cor, mer, glow, uvs, _ = atlas(C)
    r4 = lambda v: round(float(v), 4)
    P = lambda p: [r4(punho[k] + p[k] * u) for k in range(3)]
    cubos = []
    for c, uv in zip(C, uvs):
        o = {"origin": P((c["x"], c["y"], c["z"])), "size": [r4(c["e"] * u), r4(c["h"] * u), r4(c["w"] * u)], "uv": uv}
        if c.get("gira"): o.update(pivot=list(punho), rotation=[0, r4((c["gira"] + 180) % 360 - 180), 0])
        if c.get("rz"): o.update(pivot=P((c["x"] + c["e"] / 2, c["y"] + c["h"] / 2, c["z"] + c["w"] / 2)), rotation=[0, 0, c["rz"]])
        if c.get("rx"): o.update(pivot=P(c["em"]), rotation=[r4((c["rx"] + 180) % 360 - 180), 0, 0])
        cubos.append(o)
    soltos = []
    for n, d in OSSOS.items():
        b = {"name": n, "parent": d.get("pai", "arma"), "pivot": P(d["pivot"]), "cubes": [q for q, c in zip(cubos, C) if c.get("osso") == n]}
        if "rot" in d: b["rotation"] = d["rot"]
        if not b["cubes"]: del b["cubes"]
        soltos.append(b)
    return [q for q, c in zip(cubos, C) if not c.get("osso")], soltos, cor, mer, glow


# ---------------------------------------------------------------- ligação no gerador

# em 3ª pessoa os clipes de conjurar erguem o braço e a varinha apontaria para o próprio rosto: ela tomba para a frente junto
APONTA = 90
ANIM_APONTA = "animation.fendas_varinha.aponta"


def _aponta(G, nome):
    G["grava"](G["RP"] / "animations/fendas_varinha.animation.json", {"format_version": "1.8.0", "animations": {
        ANIM_APONTA: {"loop": True, "bones": {o: {"rotation": [APONTA, 0, 0]} for o in ("arma", "arma_l")}}, **gv.animacao()}})
    ap = G["RP"] / f"attachables/{nome}.json"
    if not ap.exists(): return
    a = json.loads(ap.read_text())
    d = a["minecraft:attachable"]["description"]
    d["animations"]["aponta"] = ANIM_APONTA
    d["scripts"]["animate"].append({"aponta": "context.is_first_person == 1.0 ? 0.0 : (v.fendas_conj ?? 0.0)"})
    gv.liga_attachable(G, nome, d)
    G["grava"](ap, a)

def _modelo(G, nome, A):
    """o papel do modelo3d, com o atlas próprio"""
    cubos, soltos, cor, mer, glow = monta(nome, G["PUNHO"], A["ponta"] / A["topo"])
    G["grava_geo"](nome, cubos, 64, 64, soltos, G["deita"](A))
    # os ossos do gesto entram antes de `duas_maos` e `efeitos`, que copiam o esqueleto
    gp = G["RP"] / f"models/entity/fendas_arma_{nome}.geo.json"
    g = json.loads(gp.read_text())
    g["minecraft:geometry"][0]["bones"] = gv.ossos(G, A, g["minecraft:geometry"][0]["bones"])
    G["grava"](gp, g)
    T = G["RP"] / "textures/entity/armas"
    T.mkdir(parents=True, exist_ok=True)
    Image.fromarray(cor).save(T / f"{nome}.png"); Image.fromarray(mer).save(T / f"{nome}_mer.png")
    G["grava"](T / f"{nome}.texture_set.json", {"format_version": "1.16.100", "minecraft:texture_set": {"color": nome, "metalness_emissive_roughness": f"{nome}_mer"}})
    G["fim"](nome, A, glow, cor)
    G["duas_maos"](nome, A)
    print(nome, len(cubos) + sum(len(b.get("cubes", ())) for b in soltos), "caixas")


def liga(G):
    """G = globals() de gen_armas: registra as quatro e desvia modelo3d/efeitos só para elas"""
    global gv
    import varinhas_icones as ico, varinhas_vfx as fx, varinhas_gesto as gv
    for n, (fn, ossos) in VARINHAS.items():
        G["ARMAS"][n] = {"item": f"fendas:{n}", "icone": n, "metal": 0, "aspereza": 160, "caixas": fn, "ossos": ossos, "topo": TOPO, "ponta": TOPO,
                         "foco": True, "primeira": "varinha", "varinha": True, "icone_img": lambda n=n: ico.icone(n)}
    G["DEITA"]["varinha"] = 62
    G["POSE1"]["varinha"] = ((8.8, 14.6, 14.5), (-.3, .82, .48), (.9, 0, .45), 1, 1.35)
    modelo3d, efeitos = G["modelo3d"], G["efeitos"]

    def m3d(nome, A):
        return _modelo(G, nome, A) if A.get("varinha") else modelo3d(nome, A)

    def efx(nome, A):
        if not A.get("varinha"): return efeitos(nome, A)
        antes, G["_fx"] = G["_fx"], fx
        try: efeitos(nome, A)
        finally: G["_fx"] = antes
        _aponta(G, nome)

    G["modelo3d"], G["efeitos"] = m3d, efx
