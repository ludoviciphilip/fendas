"""Os sete catalisadores com concept (docs/concept/catalisadores): cinco cajados e dois selos.
Mesmas medidas de focos.py: px a partir do meio da mão, y ao longo do item, z- = frente, x+ = direita de quem olha de frente.
O desenho fica de frente (plano X-Y): silhuetas em escada são grades de caracteres, juntadas em caixas por `chapa`.
`OSSOS_*` são as peças que giram, sobem ou pulsam (ou só ficam inclinadas), em ordem pai -> filho."""
import math
from focos import caixa, confere
from materiais import h
from redondas import ESPECIAIS, LUZ, ruido


def mat(nome, cores, forca=.25, veio=0., luz=False):
    ESPECIAIS[nome] = ruido(h(cores), forca, veio)
    if luz: LUZ.add(nome)


# erudito
mat("er_haste", "8f8876 a49d89 b6ae99 c6bfaa", .2, .3); mat("er_pedra", "6f7775 87908c 9ca39d b0b5ad", .35)
mat("er_degrau", "aeb0a6 bcbeb3 c9cabf", .2); mat("er_capa", "252a30 323940 414a52 525b62", .3); mat("er_canto", "626c70 7d878a 98a09f b4b9b4", .3)
mat("er_pagina", "9a9c96 aaaca4 babbb3 c6c6bd", .15); mat("er_rebite", "8a7448 a88f5a c2a870", .25); mat("er_letra", "2e3236 3a3f44 464b50", .2)
mat("er_luz", "2c49c4 3b63e0 4d7cf0", .2, luz=True); mat("er_luzclara", "64c4f2 8fe0ff bff0ff", .2, luz=True); mat("er_luzfunda", "1f2f8a 2a3fa8 3650c0", .2, luz=True)
# tormenta
mat("to_lenho", "14100d 1f1914 2b231b 382e23", .35, .3); mat("to_casca", "251e17 342a20 43372a 544535", .35, .25)
mat("to_cobre", "7a4a30 9a5f3c b57448", .3); mat("to_verde", "2f6a55 3f856a 55a183", .35)
mat("to_raio", "ffe372 fff09a fff8c4", .2, luz=True); mat("to_nucleo", "fffbe0 fffef2 ffffff", .1, luz=True)
# ventania
mat("ve_bronze", "5e4329 755232 87603b 966b42", .25); mat("ve_verde", "356454 437866 4f8a74 5e9c84", .25)
mat("ve_cobre", "8a4f34 a8633f c27a50", .25); mat("ve_haste", "44311f 594129 6e5234 836440", .2, .35)
mat("ve_teal", "1d4a48 265c58 316f69", .25); mat("ve_creme", "b8ac82 cdc296 ddd3a9", .25)
mat("ve_corda", "7c8258 969a6c aaad7e", .3); mat("ve_escuro", "241a12 33251a", .2)
# ossos
mat("os_osso", "b5a882 cbbe96 dbcfa8 e8ddb8", .25); mat("os_junta", "857a5c 9c9070 b0a482", .3)
mat("os_pano", "141516 1f2022 2b2c2f 38393c", .35); mat("os_lua", "b4cbae c8dcc0 daead0", .3, luz=True)
mat("os_cratera", "7f9c86 93ae97 a7c0a8", .3, luz=True); mat("os_brilho", "eaf5e0 f6fcee", .2, luz=True)
# companheiros
mat("co_casca", "2e2014 41301e 55402a 6a5236", .35, .3); mat("co_musgo", "2f4019 41551f 556a28 6c8034", .4)
mat("co_folha", "3f6b2e 548a3a 6ea44a", .3); mat("co_cervo", "4a3520 62472b 7a5a37 8f6c44", .25)
mat("co_chifre", "55402a 70563a 8a6e4a a58a62", .25); mat("co_focinho", "8a6c48 a5855c bd9d72", .2)
mat("co_raposa", "97461c b95a22 d4702c e2863a", .25); mat("co_branco", "c4ad88 d8c4a0 e8d8b8", .2)
mat("co_coruja", "4d4628 625a33 787043 8d8552", .35); mat("co_pena", "7a6b45 948457 ab9a69", .3)
mat("co_preto", "140e0a 221810", .2); mat("co_olho", "ffa620 ffbf2e ffd24a", .2, luz=True)
# selos
mat("au_ouro", "a8761e c4902a dcaa36 ebc04a", .25); mat("au_claro", "e6bc48 f2d266 fbe488", .2)
mat("au_fundo", "4f3812 6b4c18 85601e", .3); mat("au_marfim", "cdb888 e2d2a6 f2e8c6", .2); mat("au_corrente", "3c2f18 524020 6a542a", .3)
mat("ec_preto", "121013 1c181e 27222a 342e38", .3); mat("ec_borda", "3a3440 4a4352 5b5364", .25)
mat("ec_ouro", "8c7430 ab9040 c6aa52 dcc36a", .25); mat("ec_ouroclaro", "d9c46c ebd985 f7eaa4", .2)
mat("ec_roxo", "7a22c8 9636e6 ac50f6", .2, luz=True); mat("ec_lilas", "c884ff dca8ff f0d0ff", .2, luz=True)


def bloco(x, y, z, sx, sy, sz, m, osso=None):
    """caixa pelo centro"""
    c = caixa(y - sy / 2, sy, z - sz / 2, sz, x - sx / 2, sx, m)
    if osso: c["osso"] = osso
    return c


def chapa(linhas, legenda, x0, topo, p=1.0, osso=None):
    """grade de caracteres no plano X-Y: cada letra é (matéria, z do centro, espessura). Junta retângulos iguais."""
    G = [list(l) for l in linhas]
    H, W = len(G), max(map(len, G))
    for l in G: l += "." * (W - len(l))
    C = []
    for j in range(H):
        for i in range(W):
            k = G[j][i]
            if k == ".": continue
            melhor, w = (0, 0, 0), 99
            for alt in range(1, H - j + 1):
                n = 0
                while n < w and i + n < W and G[j + alt - 1][i + n] == k: n += 1
                w = n
                if not w: break
                melhor = max(melhor, (w * alt, w, alt))
            _, w, alt = melhor
            for y in range(j, j + alt): G[y][i:i + w] = "." * w
            m, z, e = legenda[k]
            C.append(bloco(x0 + (i + w / 2) * p, topo - (j + alt / 2) * p, z, w * p, alt * p, e, m, osso))
    return C


def grade(W, H): return [["."] * W for _ in range(H)]


def pinta(G, x, y, k):
    if 0 <= y < len(G) and 0 <= x < len(G[0]): G[y][x] = k


def traco(G, pts, k, larg=1):
    """linha em escada por pontos (col, linha); `larg` células para a direita e para baixo"""
    for (ax, ay), (bx, by) in zip(pts, pts[1:]):
        n = max(abs(bx - ax), abs(by - ay), 1)
        for t in range(n + 1):
            x, y = round(ax + (bx - ax) * t / n), round(ay + (by - ay) * t / n)
            for dx in range(larg):
                for dy in range(larg): pinta(G, x + dx, y + dy, k)


def txt(G): return ["".join(l) for l in G]


def _cantos(c):
    """os quatro cantos no plano X-Y, com o giro `rz` (topo para +x)"""
    cx, cy, a = c["x"] + c["e"] / 2, c["y"] + c["h"] / 2, math.radians(c.get("rz", 0))
    co, se = math.cos(a), math.sin(a)
    return [(cx + x * co + y * se, cy - x * se + y * co) for x, y in ((-c["e"] / 2, -c["h"] / 2), (c["e"] / 2, -c["h"] / 2), (c["e"] / 2, c["h"] / 2), (-c["e"] / 2, c["h"] / 2))]


def _cruzam(a, b):
    for P in (a, b):
        for i in range(4):
            nx, ny = P[i][1] - P[(i + 1) % 4][1], P[(i + 1) % 4][0] - P[i][0]
            A, B = [x * nx + y * ny for x, y in a], [x * nx + y * ny for x, y in b]
            if min(max(A), max(B)) - max(min(A), min(B)) < 1e-6: return False
    return True


# peças que em repouso estão no mesmo referencial de outra: comparam-se junto com ela
MESMO = {"luz": None, "orbe": None, "fitas": None, "raio": None, "motes": "pend"}


def giradas(C, folga=.06):
    """faces da frente/de trás quase coladas onde entra uma caixa girada em `rz` (o confere só vê as retas)"""
    d = lambda c: MESMO.get(c.get("osso"), c.get("osso"))
    ruins = []
    for i, a in enumerate(C):
        for j in range(i + 1, len(C)):
            b = C[j]
            if d(a) != d(b) or not (a.get("rz") or b.get("rz")): continue
            if any(abs(p - q) < folga - 1e-9 for p, q in ((a["z"], b["z"]), (a["z"] + a["w"], b["z"] + b["w"]))) and _cruzam(_cantos(a), _cantos(b)):
                ruins.append((i, j))
    return ruins


def fecha(C, folga=.06):
    """afasta faces quase coladas entre peças do mesmo referencial"""
    for dono in dict.fromkeys(MESMO.get(c.get("osso"), c.get("osso")) for c in C):
        G = [c for c in C if MESMO.get(c.get("osso"), c.get("osso")) == dono and not c.get("rz")]
        for _ in range(3000):
            ruins = confere(G, folga)
            if not ruins: break
            _, j, eixo, *_ = ruins[0]
            k, t = {"x": ("x", "e"), "y": ("y", "h"), "z": ("z", "w")}[eixo]
            G[j][k] -= .07; G[j][t] += .14
        else:
            raise AssertionError((dono, confere(G, folga)[:5]))
    for _ in range(3000):
        ruins = giradas(C, folga)
        if not ruins: return C
        i, j = ruins[0]
        c = C[j] if C[j].get("rz") else C[i]
        c["z"] -= .07; c["w"] += .14
    raise AssertionError(giradas(C, folga)[:5])


def onda(amp, vel, fase=0): return f"math.sin(query.life_time * {vel} + {fase}) * {amp}"


# ---------------------------------------------------------------- cajados

OSSOS_ERUDITO = {
    "livro": {"pivot": (0, 12.6, 0), "rot": [-16, 0, 0]},
    "pag_e": {"pai": "livro", "pivot": (0, 12.6, 0), "rot": [0, 0, 17]},
    "pag_d": {"pai": "livro", "pivot": (0, 12.6, 0), "rot": [0, 0, -17]},
    "luz": {"pivot": (0, 17, -2.2), "anim": {"position": [0, onda(.45, 90), 0]}},
}


def erudito():
    C = []
    for y0, y1, e, m in ((-11.6, -10.4, 3.0, "er_pedra"), (-10.4, -9.2, 2.3, "er_canto"), (-9.2, 9.0, 1.6, "er_haste"), (-7.4, -6.4, 2.3, "er_pedra"),
                         (8.2, 9.4, 2.5, "er_canto"), (9.4, 10.6, 2.0, "er_pedra"), (10.6, 11.8, 2.9, "er_pedra")):
        C.append(bloco(0, (y0 + y1) / 2, 0, e, y1 - y0, e, m))
    # degraus em espiral subindo pela haste, em dois lances
    roda = ((-1.45, -.5), (-1.0, -1.2), (-.3, -1.5), (.4, -1.4), (1.1, -1.1), (1.45, -.4), (1.45, .4), (1.1, 1.1), (.4, 1.4), (-.3, 1.5), (-1.0, 1.2), (-1.45, .5))
    for base, n in ((-6.2, 11), (1.6, 11)):
        for k in range(n):
            x, z = roda[k]
            C.append(bloco(x, base + k * .46, z, 1.2, .62, 1.2, "er_degrau"))
    # o livro: duas metades abertas em V, páginas de pedra viradas para a frente
    for s, osso in ((-1, "pag_e"), (1, "pag_d")):
        lx = lambda a, b: (s * (a + b) / 2, b - a)
        def b(x0, x1, y0, y1, z0, z1, m):
            cx, w = lx(x0, x1)
            C.append(bloco(cx, (y0 + y1) / 2, (z0 + z1) / 2, w, y1 - y0, z1 - z0, m, osso))
        b(.12, 7.2, 12.0, 20.4, -.1, 1.1, "er_capa")                  # capa
        b(.22, 6.2, 12.7, 19.7, -1.15, .02, "er_pagina")              # miolo
        b(.5, 5.7, 19.55, 20.0, -.85, -.2, "er_canto")                # borda das folhas
        for y0, x0, x1 in ((18.3, 1.3, 5.2), (16.9, 1.8, 4.9), (15.5, 1.1, 4.4), (14.1, 2.0, 5.3)):
            b(x0, x1, y0, y0 + .5, -1.28, -1.02, "er_letra")
        for y0 in (11.75, 18.75):                                     # cantoneiras
            b(5.7, 7.55, y0, y0 + 1.9, -.75, 1.35, "er_canto")
            b(6.55, 7.75, y0 + .35, y0 + 1.55, -1.0, 1.5, "er_capa")
        for y0 in (12.9, 18.9):
            b(5.3, 6.0, y0, y0 + .7, -1.4, -1.05, "er_rebite")
    C += [bloco(0, 12.2, .4, 1.7, 1.3, 1.9, "er_capa", "livro"), bloco(0, 11.6, -.2, 3.6, .8, 2.4, "er_capa", "livro")]
    # coluna de luz e cubinhos que sobem
    C += [bloco(0, 17.4, -1.5, .7, 8.8, .5, "er_luz", "luz"), bloco(0, 15.4, -1.5, 1.2, 3.6, .34, "er_luzfunda", "luz")]
    for x, y, z, e, m in ((-1.1, 16.0, -2.2, 1.0, "er_luzclara"), (1.2, 17.6, -1.9, .9, "er_luzfunda"), (-.3, 19.2, -2.5, 1.1, "er_luz"), (1.5, 20.6, -1.2, .7, "er_luz"),
                          (-1.6, 21.2, -1.4, .8, "er_luzfunda"), (.2, 22.6, -1.8, 1.0, "er_luzclara"), (-.9, 24.0, -1.3, .6, "er_luz"), (1.0, 24.6, -1.6, .9, "er_luzfunda"),
                          (-.2, 26.2, -1.5, .6, "er_luz"), (.9, 14.6, -2.3, .7, "er_luzclara"), (.1, 27.6, -1.5, .5, "er_luzfunda")):
        C.append(bloco(x, y, z, e, e, e, m, "luz"))
    return fecha(C)


OSSOS_TORMENTA = {"raio": {"pivot": (0, 18, 0), "anim": {"scale": [f"1.0 + {onda(.09, 900)}", f"1.0 + {onda(.03, 1300, 40)}", 1]}}}


def tormenta():
    C = []
    # tronco queimado: trechos torcidos com lascas de casca em relevo
    for y0, y1, x, z, e in ((-12.0, -9.4, -.15, .1, 1.25), (-9.6, -5.6, .15, -.05, 1.7), (-5.8, -1.0, -.1, .1, 1.45), (-1.2, 3.6, .1, -.1, 1.55), (3.4, 7.2, -.1, .05, 1.85), (7.0, 9.6, .05, 0, 2.3)):
        C.append(bloco(x, (y0 + y1) / 2, z, e, y1 - y0, e, "to_lenho"))
    for x, y, z, sy in ((-.9, -8, -.3, 3.2), (.85, -4.4, .2, 3.8), (-.75, -1.2, -.4, 4.6), (.8, 2.6, -.5, 3.4), (-.85, 5.4, .3, 3.0), (.55, 6.4, -.85, 3.4), (-.3, -6.6, -.9, 2.6), (.35, .8, .85, 3.8)):
        C.append(bloco(x, y, z, .55, sy, .55, "to_casca"))
    for y in (-5.6, -3.9, 5.4, 7.1):
        e = 2.45 if y < 0 else 2.75
        C.append(bloco(0, y, 0, e, .95, e, "to_verde"))
        C += [bloco(.45, y + .1, -e / 2, .75, .7, .34, "to_cobre"), bloco(-e / 2, y - .08, .3, .34, .62, .9, "to_cobre")]
    # a forquilha em escada
    G = grade(15, 19)
    traco(G, [(6, 18), (5, 15), (3, 13), (2, 10), (2, 8)], "a", 2)             # galho esquerdo
    traco(G, [(7, 18), (8, 15), (10, 13), (12, 10), (12, 6), (11, 4)], "a", 2)  # galho direito, curvando para dentro
    traco(G, [(2, 8), (1, 7), (0, 6)], "a", 2)                                  # ponta que abre
    traco(G, [(2, 8), (3, 5), (3, 2), (2, 0)], "a", 1)                          # farpa alta
    traco(G, [(3, 5), (4, 3), (5, 2)], "c", 1)
    traco(G, [(3, 10), (4, 7), (5, 5)], "c", 1)
    traco(G, [(12, 6), (14, 4), (14, 2)], "c", 1)                               # toco direito
    traco(G, [(5, 18), (8, 18)], "a", 1)
    traco(G, [(4, 13), (5, 14), (6, 16)], "c", 1)
    traco(G, [(11, 12), (10, 13), (8, 16)], "c", 1)
    for x, y in ((5, 16), (4, 14), (2, 11), (2, 9), (1, 7), (8, 17), (9, 15), (11, 13), (12, 11), (13, 9), (12, 7), (7, 18), (6, 17)):
        if G[y][x] == "a": G[y][x] = "r"
    C += chapa(txt(G), {"a": ("to_lenho", 0, 2.0), "r": ("to_casca", 0, 2.8), "c": ("to_casca", 0, 1.2)}, -7.5, 27.0)
    # o raio preso entre as pontas
    R = [".......bb", "......bbb", "......bb.", ".....bnb.", "....bnnb.", "...bnnbbb", "..bbbbnb.", ".....bnb.", "....bnb..", "...bnb...", "...bb....", "..bb.....", "..b......"]
    C += chapa(R, {"b": ("to_raio", 0, .7), "n": ("to_nucleo", 0, .95)}, -4.1, 28.2, osso="raio")
    return fecha(C)


OSSOS_VENTANIA = {
    "fitas": {"pivot": (1.5, 12.8, -.9), "anim": {"rotation": [onda(5, 110), 0, onda(4, 80, 60)]}},
}


def ventania():
    C = []
    for y0, y1, e, m in ((-12.4, -11.2, 1.7, "ve_cobre"), (-11.2, 13.0, 1.05, "ve_haste"), (-9.6, -8.8, 1.7, "ve_cobre"), (-4.0, -3.0, 1.75, "ve_cobre"),
                         (2.8, 3.8, 1.75, "ve_cobre"), (8.8, 9.6, 1.7, "ve_cobre"), (12.4, 13.6, 1.8, "ve_bronze"), (13.0, 19.0, .85, "ve_bronze")):
        C.append(bloco(0, (y0 + y1) / 2, 0, e, y1 - y0, e, m))
    # cordão claro enrolado embaixo
    for k in range(15):
        y = -10.0 + k * .62
        a = k * 1.05
        C.append(bloco(.82 * math.sin(a), y, -.82 * math.cos(a), .72, .8, .72, "ve_corda"))
    # a flecha do cata-vento: ponta à esquerda, penas à direita
    F = ["...c..............bbbb", "..cc.............bvbb.", ".ccc............bbbb..", "ccccbbbbbbbbbbbbvvv...", "cccc............bbbb..", ".ccc.............bvbb.", "..cc..............bbbb"]
    F[3] = "cccccbbbbbbbbbbbvvv..."
    C += chapa(F, {"b": ("ve_bronze", 0, .8), "c": ("ve_cobre", 0, 1.0), "v": ("ve_verde", 0, .95)}, -8.8, 16.3, .8)
    # o pássaro, de perfil: asa de trás alta, corpo, e a asa da frente por cima, as duas com penas em degraus
    G = grade(30, 24)
    def poli(pts, k):
        for y in range(len(G)):
            for x in range(len(G[0])):
                px, py, dentro = x + .5, y + .5, False
                for (ax, ay), (bx, by) in zip(pts, pts[1:] + pts[:1]):
                    if (ay > py) != (by > py) and px < ax + (py - ay) * (bx - ax) / (by - ay): dentro = not dentro
                if dentro: G[y][x] = k
    poli([(11, 15), (11, 8), (16, 3), (24, 0), (25, 2), (23, 3), (25, 5), (22, 6), (24, 8), (21, 9), (22, 11), (18, 15)], "a")   # asa de trás
    traco(G, [(17, 5), (21, 5)], "s"); traco(G, [(15, 8), (20, 8)], "s")
    poli([(3, 11), (5, 9), (8, 9), (10, 12), (13, 14), (20, 15), (29, 14), (29, 17), (21, 18), (18, 21), (10, 21), (5, 18), (3, 14)], "e")  # corpo
    poli([(0, 13), (3, 12), (3, 15)], "c")
    for x, y in ((5, 11), (6, 11), (5, 12), (6, 12)): G[y][x] = "o"
    poli([(10, 17), (12, 12), (18, 9), (30, 6), (30, 9), (27, 10), (29, 11), (28, 13), (24, 13), (25, 15), (21, 17), (15, 19), (12, 19)], "w")   # asa da frente
    traco(G, [(19, 11), (27, 11)], "s"); traco(G, [(17, 14), (24, 14)], "s")
    traco(G, [(14, 16), (19, 16)], "t"); traco(G, [(15, 12), (18, 12)], "t")
    traco(G, [(11, 8), (16, 3), (23, 0)], "l")
    traco(G, [(10, 17), (12, 12), (18, 9), (29, 6)], "l")
    for x, y in ((8, 16), (9, 16), (9, 17), (17, 19), (6, 14)): G[y][x] = "v"
    C += chapa(txt(G), {"e": ("ve_bronze", 0, 1.6), "o": ("ve_escuro", 0, 1.85), "c": ("ve_cobre", 0, 1.1),
                        "a": ("ve_bronze", .6, .7), "s": ("ve_verde", -.35, 1.95), "w": ("ve_bronze", -1.0, .8), "t": ("ve_verde", -1.0, .9), "l": ("ve_cobre", -.55, 1.3),
                   "v": ("ve_verde", 0, 1.68)}, -8.2, 29.6, .56)
    # presilhas e tiras de pano
    C += [bloco(x, 14.0, 0, 1.1, 1.3, 1.35, "ve_teal") for x in (1.6, 4.2)]
    for pts, m, z in (([(2, 0), (2, 4), (5, 8), (9, 10), (13, 13), (16, 16), (16, 19), (17.6, 19.6)], "ve_teal", -1.05),
                      ([(3, 0), (3.5, 3), (7, 6), (12, 8), (16, 9), (19, 13), (20.5, 12.5)], "ve_creme", -1.4),
                      ([(8, 0), (9, 5), (12, 10), (14.5, 14), (14, 17)], "ve_teal", -.7),
                      ([(6, 0), (6.5, 6), (8, 12), (11, 15), (11.5, 19), (13, 20)], "ve_creme", -1.75)):
        P = [(-.2 + x * .66, 13.7 - y * .66) for x, y in pts]
        for k, ((ax, ay), (bx, by)) in enumerate(zip(P, P[1:])):
            c = bloco((ax + bx) / 2, (ay + by) / 2, z + (k % 2) * .03, .7, math.hypot(bx - ax, by - ay) + .3, .26, m, "fitas")
            c["rz"] = round(math.degrees(math.atan2(bx - ax, by - ay)), 1)
            C.append(c)
    return fecha(C)


OSSOS_OSSOS = {"orbe": {"pivot": (-2.8, 21.4, .9), "anim": {"scale": [f"1.0 + {onda(.07, 120)}"] * 3}}}


def ossos():
    C = []
    # duas canelas (dois ossos lado a lado) com cabeças duplas
    for y0, y1 in ((-9.8, -2.2), (.2, 9.4)):
        for x in (-.55, .55):
            C.append(bloco(x, (y0 + y1) / 2, 0, .85, y1 - y0, 1.2, "os_osso"))
    for y, s in ((-9.6, -1), (-2.2, 1), (.3, -1), (9.3, 1)):
        C += [bloco(0, y, 0, 2.3, 1.1, 1.7, "os_osso")]
        C += [bloco(x, y + s * .95, 0, 1.2, 1.3, 1.45, "os_osso") for x in (-.8, .8)]
    C += [bloco(-.6, -12.0, -.1, 1.1, 1.0, 1.2, "os_junta"), bloco(0, -1.0, 0, 1.0, .7, 1.0, "os_junta")]
    # ataduras pretas
    for y, a, e in ((-7.2, 1.5, 2.25), (-5.4, 1.4, 2.4), (4.0, 1.6, 2.35), (5.7, 1.5, 2.5), (7.2, 1.0, 2.2)):
        C.append(bloco(0, y, 0, e, a, e * .8, "os_pano"))
    C += [bloco(1.45, 3.0, -.5, .5, 2.4, .5, "os_pano"), bloco(-.5, -6.2, -1.2, .9, .5, .36, "os_junta")]
    # a mão: cada dedo é uma corrente de falanges; na profundidade, abraçam a lua pela frente
    def dedo(pts, zs, grossura):
        for (ax, ay), (bx, by), z, g in zip(pts, pts[1:], zs, grossura):
            c = bloco((ax + bx) / 2, (ay + by) / 2, z, g, math.hypot(bx - ax, by - ay) + .2, g, "os_osso")
            c["rz"] = round(math.degrees(math.atan2(bx - ax, by - ay)), 1)     # topo para +x
            C.append(c)
            C.append(bloco(bx, by, z - .03, g + .26, .62, g + .26, "os_junta"))
    g = (1.25, 1.1, .95, .8)
    dedo([(-.8, 12.6), (-2.2, 16.8), (-2.8, 21.2), (-4.4, 24.6), (-6.4, 25.6)], (-.7, -1.5, -1.9, -1.4), g)    # indicador
    dedo([(-.1, 12.8), (-.1, 17.8), (-.4, 22.8), (-1.6, 26.0), (-3.8, 27.4)], (-.5, -1.2, -1.5, -.8), g)       # médio
    dedo([(.6, 12.6), (2.1, 17.2), (2.2, 21.8), (1.4, 24.8), (-.2, 26.0)], (-.3, -.7, -.8, -.2), g)            # anelar
    dedo([(1.2, 12.2), (3.4, 15.2), (4.8, 18.4), (4.7, 21.4), (3.7, 23.0)], (-.2, -.4, -.3, .1), g)            # mínimo
    dedo([(-1.0, 11.6), (-3.8, 13.6), (-6.0, 16.0), (-7.2, 19.0), (-6.4, 21.0)], (-.8, -1.4, -1.6, -1.2), g)   # polegar
    C += [bloco(0, 10.6, -.3, 2.6, 1.5, 1.6, "os_osso"), bloco(.1, 11.9, -.45, 3.0, 1.3, 1.5, "os_osso"), bloco(0, 10.0, -.35, 1.6, .5, 1.9, "os_junta")]
    # a lua: bola em camadas
    cx, cy, cz = -2.8, 21.4, .9
    for sx, sy, sz, m in ((6.4, 3.8, 3.0, "os_lua"), (3.8, 6.4, 2.8, "os_lua"), (5.4, 5.4, 2.6, "os_lua"), (4.2, 4.2, 4.0, "os_lua"), (2.4, 2.4, 4.6, "os_lua")):
        C.append(bloco(cx, cy, cz, sx, sy, sz, m, "orbe"))
    for dx, dy, e in ((-1.4, .9, 1.1), (.9, -1.2, 1.3), (.2, 1.7, .7), (-1.9, -1.1, .7)):
        C.append(bloco(cx + dx, cy + dy, cz - 1.9, e, e, .8, "os_cratera", "orbe"))
    C += [bloco(cx - .5, cy - .2, cz - 2.2, .9, .9, .5, "os_brilho", "orbe"), bloco(cx + 1.8, cy + 1.2, cz - 1.55, .8, .8, .5, "os_brilho", "orbe")]
    return fecha(C, .06)


OSSOS_FAMILIARES = {}


def familiares():
    C = []
    B = lambda x, y, z, sx, sy, sz, m: C.append(bloco(x, y, z, sx, sy, sz, m))
    par = lambda x, y, z, sx, sy, sz, m: [B(s * x, y, z, sx, sy, sz, m) for s in (-1, 1)]
    # cabo com musgo e pé
    B(0, -10.9, 0, 2.3, 2.4, 2.3, "co_casca"); B(0, -9.4, 0, 2.0, .9, 2.0, "co_musgo")
    B(0, -.6, 0, 1.45, 17.6, 1.45, "co_casca")
    for x, y, z, sx, sy in ((-.45, -7, -.62, .7, 3.4), (.4, -3, -.64, .8, 2.6), (-.3, 2.6, -.66, .9, 4.2), (.35, 6.6, -.62, .7, 2.0), (.62, -5.4, .2, .4, 2.8), (-.64, 4.8, .1, .4, 3.0)):
        B(x, y, z, sx, sy, .42, "co_musgo")
    # cervo (y 8..15): cabeça, focinho, galhada, folhas e raízes
    B(0, 11.4, 0, 4.6, 5.4, 3.8, "co_cervo"); B(0, 8.6, -.2, 3.2, 1.8, 3.0, "co_casca")
    B(0, 10.6, -2.6, 2.6, 2.3, 2.0, "co_cervo"); B(0, 9.9, -3.0, 2.2, 1.1, 1.9, "co_focinho"); B(0, 11.0, -3.75, 1.4, .9, .5, "co_preto")
    par(1.25, 12.5, -2.0, .95, .85, .4, "co_olho"); par(1.25, 13.15, -2.02, 1.3, .4, .5, "co_casca")
    par(3.0, 12.4, .2, 1.6, 1.0, .9, "co_cervo"); par(3.2, 12.4, -.3, 1.0, .5, .3, "co_focinho")
    B(0, 14.3, -.1, 3.6, .6, 4.1, "co_musgo"); B(0, 9.0, -1.9, 1.6, 1.6, .5, "co_focinho")
    for x, y, sx, sy in ((2.4, 14.6, 1.6, .9), (3.6, 15.2, 1.2, 1.3), (4.6, 16.3, 1.0, 2.2), (5.5, 18.0, .9, 2.2), (3.5, 17.2, .8, 2.4), (6.2, 15.4, 2.0, .8), (4.5, 18.6, .8, 1.6), (6.4, 19.4, .8, 1.2), (6.8, 16.4, .7, 1.4)):
        par(x, y, .5, sx, sy, .9, "co_chifre")
    for x, y, z in ((-2.4, 9.8, -1.6), (-2.8, 8.6, -1.0), (-2.2, 7.6, -1.3), (2.6, 9.0, -1.2)):
        B(x, y, z, 1.7, .8, 1.2, "co_folha")
    for x, y, sx, sy in ((-2.9, 10.4, 1.4, .5), (-3.7, 9.3, .5, 2.4), (-4.4, 8.3, 1.2, .5), (2.7, 7.6, .5, 2.2), (3.3, 6.8, 1.0, .5)):
        B(x, y, .2, sx, sy, .6, "co_casca")
    # raposa (y 14.6..20.5)
    B(0, 17.2, .15, 4.2, 4.2, 3.6, "co_raposa"); B(0, 15.3, -.2, 3.0, 1.4, 3.2, "co_branco")
    par(2.35, 16.6, .1, .9, 2.4, 2.8, "co_branco"); par(1.75, 17.9, .5, 1.6, 3.0, 3.6, "co_raposa")
    B(0, 16.4, -2.4, 2.0, 1.6, 2.0, "co_raposa"); B(0, 15.75, -2.55, 1.7, .7, 2.1, "co_branco"); B(0, 16.95, -3.55, .9, .7, .5, "co_preto")
    par(1.1, 17.9, -1.85, .9, .6, .4, "co_olho")
    par(1.6, 19.9, -1.3, 1.4, 1.5, 1.0, "co_raposa"); par(1.75, 21.0, -1.3, .7, 1.0, .8, "co_casca"); par(1.55, 19.8, -1.88, .7, 1.0, .3, "co_branco")
    n = len(C)
    # poleiro de galho com musgo
    B(0, 20.4, -.2, 5.4, .8, 3.6, "co_musgo")
    for x, y, sx, sy in ((3.3, 20.3, 1.8, .7), (4.4, 21.0, .7, 1.4), (4.8, 19.6, .7, 1.0)):
        par(x, y, -.6, sx, sy, .7, "co_casca")
    par(5.0, 21.9, -.6, .8, .6, .8, "co_folha")
    # coruja (y 20.8..29)
    B(0, 22.6, .1, 4.4, 3.6, 3.4, "co_coruja"); B(0, 22.5, -1.55, 2.9, 2.8, .7, "co_pena")
    for x, y in ((-.8, 23.2), (.8, 23.2), (0, 22.4), (-.8, 21.6), (.8, 21.6)): B(x, y, -1.95, .7, .35, .3, "co_coruja")
    par(2.45, 22.4, .25, .9, 3.2, 2.8, "co_coruja"); par(2.6, 20.9, .5, .6, .9, 1.8, "co_casca")
    par(1.0, 20.75, -1.8, .8, .8, 1.0, "co_chifre")
    B(0, 26.2, -.05, 4.8, 3.8, 3.8, "co_coruja"); B(0, 28.3, .2, 3.6, .6, 3.0, "co_musgo")
    par(1.25, 26.2, -2.0, 1.9, 1.9, .5, "co_pena"); par(1.2, 26.15, -2.3, 1.1, 1.1, .34, "co_olho"); par(1.15, 26.15, -2.52, .4, .5, .2, "co_preto")
    B(0, 25.4, -2.3, .7, 1.2, .9, "co_focinho"); par(1.6, 27.35, -2.05, 1.8, .55, .7, "co_chifre")
    par(2.3, 28.5, -.3, 1.0, 1.2, 1.2, "co_chifre"); par(2.8, 29.4, -.3, .6, 1.0, .7, "co_casca")
    for c in C[n:]: c["y"] += 1.1
    return fecha(C)


# ---------------------------------------------------------------- selos (pingentes abaixo da mão: a mão fecha em y -2)

def volta(m):
    """a volta da corrente na mão (some em 1ª pessoa) e o elo que desce pela frente"""
    b = lambda x, y, z, sx, sy, sz: bloco(x, y, z, sx, sy, sz, m, "laco")
    return [b(0, -.7, -2.25, 4.5, .55, .4), b(0, -.6, 2.25, 4.4, .48, .4), b(2.25, -.66, 0, .4, .42, 4.2), b(-2.25, -.66, 0, .4, .6, 4.3)]


def corrente(x, y0, y1, z, m, osso, passo=.8):
    """elos alternados: de frente e de lado"""
    C, y, k = [], y0, 0
    while y > y1:
        sx, sz = (.85, .34) if k % 2 == 0 else (.34, .72)
        C.append(bloco(x + (0 if k % 2 == 0 else .02), y - .5, z, sx, 1.0, sz, m, osso))
        y -= passo; k += 1
    return C


OSSOS_AURORA = {"pend": {"pivot": (0, -1.2, -2.4), "rot": [14, 0, 0], "anim": {"rotation": [onda(2.5, 70), 0, onda(3, 55, 30)]}}}


def aurora():
    C = volta("au_corrente")
    for s in (-1, 1):   # corrente em V até a argola
        for k in range(5):
            x, y = s * (1.9 - k * .36), -1.2 - k * .62
            C.append(bloco(x, y, -2.4, .7 if k % 2 == 0 else .42, .85, .34 if k % 2 == 0 else .7, "au_corrente", "pend"))
    C += [bloco(0, -4.6, -2.4, 1.6, 1.4, 1.1, "au_ouro", "pend"), bloco(0, -4.6, -3.0, .6, .6, .3, "au_fundo", "pend")]
    W, H = 33, 22
    G = grade(W, H)
    traco(G, [(15, 0), (17, 3), (15, 6), (15, 11)], "o", 2)                      # raio do meio, torto, até a argola
    for s in (-1, 1):
        mx = lambda pts: [(16 + s * (x - 16), y) for x, y in pts]
        for pts, k in (([(8, 3), (13, 12)], "m"), ([(3, 8), (6, 10), (11, 14)], "o"), ([(0, 14), (9, 17)], "m")):
            for dx in (-1, 0, 1):
                traco(G, mx([(x + dx, y) for x, y in pts]), k)
            traco(G, mx([(x - 1, y + 1) for x, y in pts]), "f")
            x, y = mx(pts[:1])[0]
            for dx in (-1, 0, 1): pinta(G, x + dx, y, "f")
        traco(G, mx([(4, 2), (7, 7), (11, 11)]), "f"); traco(G, mx([(5, 2), (8, 7), (12, 11)]), "o", 1)
    for y in range(H):
        for x in range(W):
            d = math.hypot((x - 16) / 9.0, (y - 19) / 8.6)
            if y <= 18 and d <= 1.0: G[y][x] = "O" if d < .66 and x <= 17 else "d" if d > .86 else "D"
    traco(G, [(1, 19), (31, 19)], "p"); traco(G, [(0, 20), (32, 20)], "b"); traco(G, [(1, 21), (31, 21)], "d")
    C += chapa(txt(G), {"o": ("au_ouro", -2.4, .7), "m": ("au_marfim", -2.4, .85), "f": ("au_fundo", -2.4, .72), "d": ("au_ouro", -2.55, 1.25),
                        "D": ("au_ouro", -2.6, 1.5), "O": ("au_claro", -2.6, 1.75), "p": ("au_marfim", -2.5, 2.0), "b": ("au_fundo", -2.45, 2.2)},
               -16.5 * .36, -4.6, .36, "pend")
    return fecha(C, .06)


OSSOS_ECLIPSE = {
    "pend": {"pivot": (0, -1.2, -2.6), "rot": [10, 0, 0], "anim": {"rotation": [onda(2, 65), 0, 0]}},
    "lua_ouro": {"pai": "pend", "pivot": (0, -8.0, -2.6), "rot": [0, 26, 0], "anim": {"rotation": [0, onda(22, 45), 0]}},
    "lua_preta": {"pai": "pend", "pivot": (0, -8.0, -2.6), "rot": [0, -26, 0], "anim": {"rotation": [0, onda(-22, 45), 0]}},
    "motes": {"pai": "pend", "pivot": (0, -8.0, -2.6), "anim": {"position": [0, onda(.3, 100), 0], "rotation": [0, "query.life_time * 40", 0]}},
}


def aro(partes, R=12, roxo=()):
    """arcos em grade: (de, até em graus, raio no começo, raio no fim, largura no começo, largura no fim); `roxo` = arco da borda acesa"""
    n = 2 * R + 1
    G = grade(n, n)
    for j in range(n):
        for i in range(n):
            x, y = i - R, R - j
            d, ang = math.hypot(x, y), math.degrees(math.atan2(y, x))
            for de, ate, r0, r1, l0, l1 in partes:
                t = ((ang - de) % 360) / (ate - de)
                if t > 1: continue
                r, l = r0 + (r1 - r0) * t, l0 + (l1 - l0) * t
                if r - l < d <= r:
                    G[j][i] = "i" if roxo and (ang - roxo[0]) % 360 <= roxo[1] - roxo[0] and d <= r - l + 1.2 else "a"
    return G


def eclipse():
    C = volta("ec_preto")
    C += corrente(0, -1.0, -3.4, -2.6, "ec_preto", "pend")
    R, p = 12, .42
    x0, topo = -(R + .5) * p, -8.3 + (R + .5) * p
    # cada crescente é um aro e duas pontas que saem dele: ouro no alto à direita e embaixo à esquerda, preto nos outros dois cantos
    ouro = [(95, 285, 8.6, 8.6, 2.2, 2.2), (135, 245, 8.8, 8.8, 4.0, 4.0), (285, 455, 8.6, 8.6, 1.6, 1.6),
            (12, 85, 12.3, 9.0, .8, 2.8), (195, 265, 9.0, 12.3, 2.8, .8)]
    preto = [(0, 360, 8.6, 8.6, 2.2, 2.2), (95, 168, 9.0, 12.3, 2.8, .8), (275, 348, 9.0, 12.3, 2.8, .8)]
    C += chapa(txt(aro(ouro, R, (100, 280))), {"a": ("ec_ouro", -2.6, 1.25), "i": ("ec_roxo", -2.6, .95)}, x0 - .35, topo, p, "lua_ouro")
    C += chapa(["".join({"a": "a", "i": "b"}.get(k, ".") for k in l) for l in aro(preto, R, (90, 270))],
               {"a": ("ec_preto", -2.6, 1.4), "b": ("ec_borda", -2.6, 1.1)}, x0 + .35, topo, p, "lua_preta")
    C += [bloco(0, -3.7, -2.6, 1.4, .9, 1.0, "ec_ouroclaro", "pend")]
    for x, y, z, e, m in ((-.6, -7.4, -2.6, .7, "ec_roxo"), (.9, -8.8, -2.2, .55, "ec_lilas"), (.2, -9.8, -3.1, .45, "ec_roxo"), (1.2, -7.0, -3.0, .38, "ec_lilas"),
                          (-1.4, -9.1, -2.9, .4, "ec_lilas"), (0, -8.3, -2.6, .85, "ec_lilas"), (4.6, -7.2, -2.6, .42, "ec_roxo"), (-4.8, -9.6, -2.6, .46, "ec_roxo")):
        C.append(bloco(x, y, z, e, e, e, m, "motes"))
    return fecha(C, .06)


# ---------------------------------------------------------------- ícones 16x16

def icone(linhas, cores):
    import numpy as np
    from PIL import Image
    im = np.zeros((16, 16, 4), np.uint8)
    cores = {"k": "17130f", **cores}
    for y, l in enumerate(linhas):
        assert len(l) == 16, (y, l)
        for x, q in enumerate(l):
            if q in cores: im[y, x] = [*(int(cores[q][i:i + 2], 16) for i in (0, 2, 4)), 255]
    return Image.fromarray(im)


ICONES = {
    "cajado_aprendiz": ([
        ".........kkkk...", "........kwWWwk..", ".......kwkkkkWk.", ".......kWk.kkkk.", ".......kwkkbBk..", "........kwkBcBk.",
        "........kwwkBbk.", ".......krrrkkk..", ".......kwwk.....", "......kwWk......", ".....kwwk.......", "....krrk........",
        "....kwWk........", "...kwwk.........", "..kwWk..........", "..kkk..........."],
        {"w": "8a6440", "W": "b58a5a", "r": "d8c9a0", "b": "5fb8e8", "B": "2f7fc4", "c": "e6fbff"}),
    "cajado_erudito": ([
        "........B.......", "......b.BB......", ".kk....B...kk...", "kcCk..bB..kcCk..", "kCpppk.B.kpppCk.", "kCplllpBkplllCk.",
        "kCppppkBkppppCk.", "kCplllpkplllpCk.", ".kCppppkppppCk..", "..kCCCkskCCCk...", "....kkkSkkk.....", "......kssk......",
        ".....kSsk.......", "....kssk........", "...kSSk.........", "...kkk.........."],
        {"c": "98a09f", "C": "414a52", "p": "a9aaa3", "l": "464b50", "B": "4d7cf0", "b": "8fe0ff", "s": "b6ae99", "S": "87908c"}),
    "cajado_tormenta": ([
        "..........kk..k.", "......kk.kYk.kwk", "......kwkYYk.kwk", "......kwYYk..kwk", ".kk....kYYYkkwk.", ".kwk..kYYkkwWk..",
        "..kwkkYYk.kwk...", "..kwwkYkkkwk....", "...kwwkkwwk.....", "....kwwwwk......", "....kgcgk.......", "....kwwk........",
        "...kwWk.........", "..kgcgk.........", ".kwWk...........", ".kkk............"],
        {"w": "2b231b", "W": "544535", "Y": "fff09a", "g": "3f856a", "c": "b57448"}),
    "cajado_ventania": ([
        ".........kk.....", "........kgvk.kk.", ".......kvgbkkgvk", "....kk.kgbkvvbk.", "...kbbkkbbbgbk..", "..ccbbbbbbbkk...",
        "...kkbbggbk.....", ".....kkbkk......", "....ccbbbcbbck..", "......kskTkYk...", ".....ksk.kTkYk..", "....ksk..kTkYk..",
        "...ksk...kTk.Yk.", "..ksk.....k..kk.", ".kck............", ".kk............."],
        {"b": "825c39", "g": "4a826b", "v": "3a6b59", "c": "c27a50", "s": "6e5234", "T": "316f69", "Y": "ddd3a9"}),
    "cajado_ossos": ([
        "...kk..kk..kk...", "..kook.kok.kok..", "..kok.kkok.kok..", "...kokLLokkok...", "...koLLwLoLok.k.", "..kkoLLLloLokkok",
        ".kookoLlooooook.", "..kookooooook...", "...kookoooook...", "....kkkoook.....", "......kppk......", ".....koo k......",
        "....kook........", "...kppk.........", "..kook..........", "..kkk..........."],
        {"o": "dbcfa8", "p": "2b2c2f", "L": "c8dcc0", "w": "f6fcee", "l": "93ae97"}),
    "cajado_familiares": ([
        ".....kk...kk....", ".....ktkkktk....", "....kttttttk....", "....ktAttAtk....", "....kttbbttk....", "...kkmmmmmmkk...",
        "...krkrrrrkrk...", "...krrArrArrk...", "..kh.krwwrk.hk..", "..khhkddddkhhk..", "...kkdAddAdkk...", ".....kdffdk.....",
        "......kffk......", "......kmsk......", "......ksmk......", "......kkkk......"],
        {"t": "787043", "A": "ffbf2e", "b": "bd9d72", "m": "556a28", "r": "d4702c", "w": "e8d8b8", "h": "a58a62", "d": "7a5a37", "f": "bd9d72", "s": "55402a"}),
    "selo_aurora": ([
        "....k......k....", ".....k....k.....", "......k..k......", ".......kk.......", "......kook......", ".k.....ok....k..",
        "kok.m..ok..m.kok", ".kok.m.oo.m.kok.", "..komkooookmok..", "kmm.kOOOOook.mmk", ".kmmOOOOOooommk.", "kookOOOOOoookook",
        ".kkOOOOOOooookk.", "kmmmmmmmmmmmmmmk", "kffffffffffffffk", ".kkkkkkkkkkkkkk."],
        {"o": "c4902a", "O": "f2d266", "m": "f2e8c6", "f": "85601e"}),
    "selo_eclipse": ([
        ".......kk.......", ".......kpk......", ".......kk.......", ".......kpk......", "....kkkGGkkk....", "...kGGkppkppk...",
        "..kGGkPkkPkppk..", ".kGGkP..L..Pkppk", ".kGGk..LL...kppk", ".kGGk....L..kppk", ".kGGkP.L...Pkppk", "..kGGkP..P.kppk.",
        "..kGGGkPPkkppk..", "...kGGGkkpppk...", "....kkGGppkk....", "......kkkk......"],
        {"G": "c6aa52", "p": "342e38", "P": "9636e6", "L": "dca8ff"}),
}
