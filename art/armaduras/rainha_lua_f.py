"""Rainha da Lua, corte feminino (desenho aprovado docs/concept/rainha_modos/rainha_modos_a_1.jpg): leque de cristais atrás da
cabeça e dos ombros, tiara, corpete com cinto de cristais, manga larga, saia em sino de três camadas aberta num geodo e cauda.
Um desenho, três peles: `radiante` (este arquivo), `sangue` (rainha_lua_sangue_f.py) e `cristal` (rainha_lua_cristal_f.py),
trocadas no cliente por fendas:lua (scripts/gen_modos.py). A saia tem as mesmas caixas nas três, para a mesma animação."""
import math
import numpy as np
import kit
from kit import *
from viuva_lua_f import descola

# pano: luz, base, sombra, fundo; cristal: claro, médio, escuro, contorno, fio
CORES = {
    "radiante": dict(pano="f4f6fc e4e9f4 d4dbeb a3b0cc", baixo="e6ebf6 d3dbec c2cce1 8f9cbc", meio="d8d6e8 bfbdd6 a5a2c0 87849f",
                     debrum="b8dcf4", conta="ffffff", cris="f2fbff bfe0f6 7fabd8 486a9c", fio="ffffff", brilho="e8fbff", geo="ffffff d9f2ff 9fd2f2 5e8fc4 3a5c8c"),
    "sangue": dict(pano="352a36 261e28 1c161e 0b080d", baixo="641f2d 511825 41121d 200811", meio="5c1c29 441520 2f0e17 1b080e",
                   debrum="6a1c28", conta="d0323c", cris="85818e 55505f 2b2732 100d15", fio="a7a3b2", brilho="ff4048", geo="ffb0a0 ff4a48 c21f30 741222 2a070e"),
}
CORES["cristal"] = dict(CORES["radiante"], pano="ffffff e3f4ff bfe0f6 86b4de", baixo="f2fcff cbeafc a3d0f0 6d9fd0", meio="e6f2ff c7dcf8 a8c3ec 7f9bd0",
                        debrum="d8f4ff")


def mundo3(de, ate, pinta):
    """`pinta(f, x, y, z, u, v, W, H)` com a posição no modelo: o desenho continua de uma caixa à outra"""
    (x0, y0, z0), (x1, y1, z1) = de, ate
    def t(f, u, v, W, H):
        x, y, z = x0 + (u + .5) / PPU, y1 - (v + .5) / H * (y1 - y0), z0 + (v + .5) / PPU
        if f == "north": x, z = x1 - (u + .5) / PPU, z0
        elif f == "south": z = z1
        elif f == "east": x, z = x1, z0 + (u + .5) / PPU
        elif f == "west": x, z = x0, z1 - (u + .5) / PPU
        return pinta(f, x, y, z, u, v, W, H)
    return t


class Pele:
    def __init__(self, modo):
        self.modo = modo; C = CORES[modo]
        self.T = {k: [hexc(h) for h in C[k].split()] for k in ("pano", "baixo", "meio", "cris", "geo")}
        self.debrum, self.conta, self.fio, self.brilho = (hexc(C[k]) for k in ("debrum", "conta", "fio", "brilho"))

    # ---- pano: pregas pela posição no mundo; no modo cristal vira faceta grande ----
    def cor(self, tom_, s, y):
        L, B, S, F = self.T[tom_]
        if self.modo == "cristal":
            a, b = (s + y * .75) % 7.0, (s - y * .75) % 7.0
            if a < .5: return L
            cel = acaso("fc", int((s + y * .75) // 7.0), int((s - y * .75) // 7.0), tom_)
            return L if cel > .68 else B if cel > .3 else S
        k = int((s + 40) * PPU) % 8
        return L if k in (2, 3) else S if k in (6, 7) else B

    def liso(self, tom_="pano"):
        def p(f, x, y, z, u, v, W, H):
            if f == "down": return None
            s = x if f in ("north", "south", "up") else z
            if f == "up": return self.T[tom_][0]
            if v == 0 and H > 2: return self.T[tom_][0]
            if v == H - 1 and H > 2: return self.T[tom_][3]
            return self.cor(tom_, s, y)
        return p

    # ---- cristal pontudo, uma caixa só: a ponta é recorte ----
    def cristal(self, sem=0, ponta=1.0, veia=True):
        L, B, S, F = self.T["cris"]
        def t(f, u, v, W, H):
            if f == "down": return None
            P = max(1, round(W * ponta))
            if f == "up": return None
            if f in ("east", "west"):
                if v < P * .7: return None
                return S if f == "east" else B
            d = abs(u + .5 - W / 2); meia = W / 2 * min(1, (v + 1) / (P + .001)) + .25
            if d > meia: return None
            if (d > meia - 1 or v == 0) and W > 3: return F
            x = (u + .5) / W
            faceta = v > P * .8 + (x if x < .5 else 1 - x) * P * .9          # as duas facetas se encontram em bico
            if self.modo == "sangue":
                zig = int(W * .45 + math.sin((v + sem * 3) * .7) * W * .2)
                if veia and u == zig and v > H * .3: return (self.brilho, True)
                if v > H - 4: return (hexc("8a1a26"), True) if (u + v) % 3 == 0 else hexc("4a121c")
                if not faceta: return self.fio if x < .5 else L
                return B if x < .5 else S
            if abs(u + .5 - W * .5) < .6 and v > P * .8: return (self.fio, True) if v < H * .5 else self.fio
            if not faceta: return (L, True) if x < .5 else L
            if x < .5: return L if v < H * .45 else B
            return B if x < .7 and v < H * .35 else S
        return t


def haste(A, p, peca, osso, base, comp, larg, fundo, gx=0, gz=0, sem=0, ponta=1.0, veia=True):
    x, y, z = base
    A.caixa(peca, osso, (x - larg / 2, y, z - fundo / 2), (x + larg / 2, y + comp, z + fundo / 2), p.cristal(sem, ponta, veia), [gx, 0, gz], [x, y, z])


# tiara (Radiante): um caractere por texel; "a" aceso, "c" sombra da lua
CRESCENTE = ["  aaa ",
             " aa   ",
             "aa    ",
             "aa    ",
             " aa   ",
             "  aaa "]
CHEIA = ["  aa  ",
         " aaaa ",
         "aacaaa",
         "aaaaca",
         " acaa ",
         "  aa  "]
# crescente deitado (Sangue): fino, pontas para cima
DEITADA = ["b              b",
           "ab            ba",
           "aab          baa",
           " aaabb    bbaaa ",
           "  caaaaaaaaaac  ",
           "    cccccccc    "]


def elmo(A, p):
    """tiara fina na testa: o cabelo aparece, e quem sobe alto é o leque. Nada acima de y 36 (4 px sobre a cabeça)"""
    c = A.caixa
    sg = p.modo == "sangue"
    fio = hexc("6a1c28") if sg else hexc("eef6ff")
    sombra = hexc("3a0a12") if sg else hexc("7fabd8")
    def aro(f, u, v, W, H):
        if f == "down": return None
        if v == 0: return fio
        if f == "north" and u % 4 == 1: return (p.brilho, True)
        return sombra
    c("elmo", "head", (-4.9, 30.55, -5.2), (4.9, 31.15, -4.9), aro)
    # fio curto pelas têmporas: atrás é aberto, para o cabelo sair
    c("elmo", "head", (-5.05, 30.6, -4.9), (-4.8, 31.1, -.8), aro)
    c("elmo", "head", (4.8, 30.6, -4.9), (5.05, 31.1, -.8), aro)

    def peca(arte, espelha, cores, contorno):
        linhas = [l[::-1] for l in arte] if espelha else arte
        aceso = {(x, y) for y, l in enumerate(linhas) for x, ch in enumerate(l) if ch != " "}
        W0, H0 = len(linhas[0]) + 2, len(linhas) + 2
        def t(f, u, v, W, H):
            if f not in ("north", "south"): return None
            x, y = min(W0 - 1, u * W0 // W), min(H0 - 1, v * H0 // H)
            if f == "south": x = W0 - 1 - x
            if (x - 1, y - 1) in aceso:
                q = cores[linhas[y - 1][x - 1]]
                return (hexc(q), True) if linhas[y - 1][x - 1] in "ab" else hexc(q)
            if any((x - 1 + a, y - 1 + b) in aceso for a in (-1, 0, 1) for b in (-1, 0, 1)): return hexc(contorno)
        return t
    if not sg:
        lc = {"a": "f8fcff", "c": "a9cdec"}
        c("elmo", "head", (-1.45, 30.8, -5.75), (1.45, 33.7, -5.4), peca(CHEIA, False, lc, "5b86b8"))
        c("elmo", "head", (-4.35, 30.75, -5.65), (-2.05, 33.0, -5.35), peca(CRESCENTE, False, lc, "5b86b8"))
        c("elmo", "head", (2.05, 30.75, -5.6), (4.35, 33.0, -5.3), peca(CRESCENTE, True, lc, "5b86b8"))
    else:
        lc = {"a": "b01c2a", "b": "ef4650", "c": "70101c"}
        c("elmo", "head", (-3.9, 30.5, -5.75), (3.9, 33.4, -5.35), peca(DEITADA, False, lc, "1a0408"))
        def gota(f, u, v, W, H):
            if f == "up": return hexc("5a0e18")
            if f == "down": return hexc("8a1622")
            if v == 0: return hexc("9a9aa8")
            if W > 1 and v == H - 1 and u == W - 1: return None
            return (hexc("ff5a60"), True) if (u, v) == (0, H // 2) else hexc("b01c2a") if v < H - 1 else hexc("5a0e18")
        c("elmo", "head", (-.55, 29.2, -5.55), (.55, 31.1, -5.0), gota)
        c("elmo", "head", (-2.6, 29.7, -5.45), (-1.7, 31.0, -5.0), gota)
        c("elmo", "head", (1.7, 29.7, -5.45), (2.6, 31.0, -5.0), gota)


def leque(A, p):
    """duas fileiras de cristais abertas como raios atrás da nuca e dos ombros; alturas desiguais"""
    cx, cy = 0.0, 27.0
    frente = ((0, 4.5, 14.5, 5.4), (-25, 4.5, 10.5, 4.4), (25, 4.5, 11.2, 4.4), (-48, 4.5, 12.4, 5.0), (48, 4.5, 11.8, 5.0), (-77, 4.0, 8.4, 4.2), (77, 4.0, 9.0, 4.2),
              (-106, 4.0, 7.0, 3.6), (106, 4.0, 6.4, 3.6))
    atras = ((-12, 7.0, 9.4, 3.6), (12, 7.0, 8.6, 3.6), (-37, 6.5, 8.0, 3.6), (37, 6.5, 8.8, 3.6), (-63, 6.0, 7.8, 3.4), (63, 6.0, 7.0, 3.4), (-92, 5.0, 6.6, 3.0), (92, 5.0, 7.0, 3.0))
    for fila, (z, lista) in enumerate(((6.7, frente), (8.1, atras))):
        for i, (ang, r0, comp, larg) in enumerate(lista):
            a = math.radians(ang)
            base = (round(cx + r0 * math.sin(a), 2), round(cy + r0 * math.cos(a), 2), z + (i % 3) * .12)
            haste(A, p, "peito", "body", base, comp, larg, 2.2 - fila * .6, -7, -ang * .92, i + fila * 5, ponta=.85)
    # base do leque: um cacho de cristais curtos saindo de um botão nas costas, preso por uma haste fina
    def no(f, u, v, W, H):
        L, B, S, F = p.T["cris"]
        if f == "down": return None
        if u in (0, W - 1) or v in (0, H - 1): return F
        d = abs(u + .5 - W / 2) / W + abs(v + .5 - H / 2) / H
        return (p.brilho, True) if d < .2 else B if u < W / 2 else S
    A.caixa("peito", "body", (-.7, 21.7, 2.7), (.7, 23.1, 6.1), lambda f, u, v, W, H: p.T["cris"][3 if f == "down" or v == H - 1 else 2])
    A.caixa("peito", "body", (-1.9, 20.6, 5.9), (1.9, 24.4, 7.1), no, [0, 0, 45], [0, 22.5, 6.5])
    for i, (ang, comp, larg) in enumerate(((118, 5.6, 2.4), (-118, 5.2, 2.4), (146, 4.6, 2.2), (-146, 5.0, 2.2), (180, 4.0, 2.0))):
        a = math.radians(ang)
        base = (round(.9 * math.sin(a), 2), round(22.5 + .9 * math.cos(a), 2), 6.35 + (i % 3) * .12)
        haste(A, p, "peito", "body", base, comp, larg, 1.0, 0, -ang, i + 2, ponta=.85)


def peito(A, p):
    c = A.caixa
    sg = p.modo == "sangue"
    leque(A, p)
    L, B, S, F = p.T["pano"]

    def colo(f, x, y, z, u, v, W, H):
        corte = 21.6 + abs(x) * 1.05
        if f == "up": return None if abs(x) < 2.6 and z < .6 else L
        if f == "down": return None
        if f == "north":
            if y > corte: return None
            if y > corte - .55: return p.debrum
        return p.cor("pano", x if f in ("north", "south") else z, y)
    c("peito", "body", (-4.2, 19.4, -2.32), (4.2, 24.3, 2.32), mundo3((-4.2, 19.4, -2.32), (4.2, 24.3, 2.32), colo))

    def corpete(f, x, y, z, u, v, W, H):
        if f == "down": return None
        if f == "up": return None if abs(x) < 3.6 and abs(z) < 1.8 else L
        if f in ("north", "south"):
            a = abs(x)
            cava = 2.2 + abs(y - 15.0) * .36                # ampulheta: fora dela o pano fica na sombra e a cintura afina
            if a > cava + .55: return F
            if a > cava: return p.debrum
            if f == "north" and a < .5 and 13.6 < y < 17.2: return p.conta if int(y * 2) % 3 == 0 else p.debrum
            if f == "south" and a < .9: return p.debrum if int(y * 2) % 2 else F
            return p.cor("pano", x, y)
        return S if 14 < y < 17 else F if 13.9 < y < 15.6 else B
    c("peito", "body", (-4.2, 12.8, -2.5), (4.2, 20.6, 2.5), mundo3((-4.2, 12.8, -2.5), (4.2, 20.6, 2.5), corpete))

    def busto(f, x, y, z, u, v, W, H):
        if f in ("up", "south"): return None
        if f == "down": return F
        a = abs(x)
        if f == "north":
            topo = 21.0 + min(a, 2.4) * .34
            if y > topo: return None
            if y > topo - .55: return p.conta if int(a * 2) % 2 == 0 else p.debrum
        return L if y > 20.2 else B if y > 19.4 else S
    for x0, x1 in ((-3.9, -.15), (.15, 3.9)):
        c("peito", "body", (x0, 18.6, -3.5), (x1, 22.0, -2.55), mundo3((x0, 18.6, -3.5), (x1, 22.0, -2.55), busto))

    def cinto(f, u, v, W, H):
        if f == "down": return None
        if f == "up": return p.debrum
        if v == 0 or v == H - 1: return F if sg else p.T["cris"][3]
        return (p.brilho, True) if u % 4 == 1 else p.conta if u % 4 == 2 and not sg else p.debrum
    c("peito", "body", (-4.25, 17.6, -2.75), (4.25, 18.5, 2.75), cinto)
    c("peito", "body", (-4.55, 13.8, -3.15), (4.55, 14.9, 3.15), cinto)

    def joia(cores):
        base = desenho(["  aa  ", " abba ", "abccba", "abccba", " abba ", " abba ", "  aa  ", "  aa  "], cores, brilho="c")
        return lambda f, u, v, W, H: base(f, u, v, W, H) if f in ("north", "south") else None
    pedra = {"a": "6a1018", "b": "b81e2c", "c": "ff6a70"} if sg else {"a": "6d8fbe", "b": "bfe4fa", "c": "ffffff"}
    c("peito", "body", (-1.5, 14.6, -3.85), (1.5, 18.4, -3.45), joia(pedra))

    # colar/corrente de um ombro ao outro, em duas voltas
    def corrente(f, u, v, W, H):
        if f not in ("north",): return None
        x = (W / 2 - u - .5) / PPU; a = abs(x); y = 22.6 - (v + .5) / PPU
        for base, fundo in ((21.3, 1.5), (22.4, 1.1)):
            k = base - fundo * (1 - (a / 4.4) ** 2)
            if abs(y - k) < .28: return (p.brilho, True) if int(a * 2) % 4 == 0 else p.conta
            if base < 22 and y < k and y > k - 1.1 and int(a * 2) % 4 == 2: return p.conta if sg else p.debrum
        return None
    c("peito", "body", (-4.4, 17.6, -3.75), (4.4, 22.6, -3.55), corrente)

    # ombros com cristais, manga justa e sino só no antebraço, com cristais na borda
    def manga(y0, y1, barra=False, dentro=1):
        def t(f, u, v, W, H):
            if f == "down": return None
            if f == "up": return L if min(u, W - 1 - u, v, H - 1 - v) < 2 else B
            s = (u + .5) / PPU
            y = y1 - (v + .5) / H * (y1 - y0)
            if barra:
                if v >= H - 2: return p.conta if sg and u % 3 == 0 else p.debrum
                alto = y0 + 1.0 + (1.3, .3, 1.9, .7)[(u // 2) % 4]
                if y < alto:          # cristais nascendo da boca da manga
                    C = p.T["cris"]
                    if sg: return (p.brilho, True) if u % 4 == 0 and y < alto - .6 else C[2] if u % 4 < 2 else C[1]
                    return (p.brilho, True) if u % 4 == 0 and y < alto - .7 else C[1] if u % 4 < 2 else C[2]
            if v == 0: return L
            if v == H - 1: return F
            if f in ("north", "south") and not barra:
                k = u / max(1, W - 1)
                if f == "north": k = 1 - k
                if dentro > 0: k = 1 - k
                if k < .25: return S                    # k = 0 junto do tronco
                return L if .5 < k < .75 else B
            return p.cor("pano", s, y)
        return t
    for s, br, arm in ((-1, "rightArm", 0), (1, "leftArm", 1)):
        X = lambda a, b: (min(s * a, s * b), max(s * a, s * b))
        def cx(xa, xb, y0, y1, z, barra=False):
            x0, x1 = X(xa, xb); c("peito", br, (x0, y0, -z), (x1, y1, z), manga(y0, y1, barra, s))
        cx(3.75, 8.3, 16.8, 24.3, 2.32)
        cx(3.68, 8.7, 15.0, 17.0, 2.7)
        cx(3.62, 9.2, 13.2, 15.2, 3.15, barra=True)
        for i, (xx, zz, h, w, gz) in enumerate(((8.6, -1.8, 2.2, 1.2, 156), (8.7, 1.4, 2.8, 1.4, 152))):
            haste(A, p, "peito", br, (s * xx, 14.6, zz), h, w, 1.0, 0, -s * gz, i + arm)
        for i, (xx, yy, zz, h, w, gz) in enumerate(((6.4, 23.9, -.2, 4.8, 2.0, 30), (7.8, 23.4, .9, 3.6, 1.7, 62), (7.0, 23.6, -1.6, 3.0, 1.4, 50))):
            haste(A, p, "peito", br, (s * xx, yy, zz), h * (1.25 if sg else 1), w, 1.1, 0, -s * gz, i + arm)


# ---------------------------------------------------------------- saia em sino
# cada babado é um anel de oito panos inclinados (frente e costas em metades, lados e quatro quinas); o recorte em arcos da
# barra, a fenda em V e as pregas são pintados pela posição no mundo, então continuam de um pano para o outro.
# (y alto, y baixo, meia-largura alta e baixa, meia-fundura alta e baixa, barra na frente, barra atrás, tom)
BABADOS = ((14.4, 8.5, 4.4, 9.25, 2.9, 6.3, 11.0, 8.5, "pano"),
           (10.4, 4.5, 7.0, 10.2, 4.5, 8.1, 7.0, 4.5, "pano"),
           (6.2, .15, 8.3, 10.2, 6.1, 8.9, -1.0, -1.0, "baixo"))
CHANFRO = .5   # parte de cada lado do octógono que é pano reto; o resto é a quina


def fenda(y):
    """meia-largura do V invertido da frente"""
    return max(0.0, min(4.3, .35 + (14.2 - y) * .29))


def barra_de(i, x, z):
    """altura da barra recortada do babado `i` no ponto (x, z): mais alta na frente, em arcos"""
    y1, y0, w1, w0, d1, d0, frente, atras, _ = BABADOS[i]
    th = abs(math.atan2(x, -z))
    base = atras + (frente - atras) * max(0.0, math.cos(th)) ** 1.5
    s = (th * 8.6 / 5.4 + .5) % 1
    return base + (.95 * (1 - math.sin(math.pi * s)) if i < 2 else 0)


def pano_saia(p, i, meio, tang, meia, lado):
    """tinta de um pano do babado `i`: `meio(y)` = (x, z) do meio dele, `tang` = direção ao longo do pano, `meia(y)` = meia-largura"""
    y1, y0, *_, tom_ = BABADOS[i]
    sg = p.modo == "sangue"
    L, B, S, F = p.T[tom_]
    def t(x, y, z):
        mx, mz = meio(y)
        if abs((x - mx) * tang[0] + (z - mz) * tang[1]) > meia(y) + .3: return None
        if lado and x * lado < -.12: return None
        borda = barra_de(i, x, z)
        if y < borda or y < y0 - .1: return None
        if z < 0:
            g = fenda(y)
            if abs(x) < g: return None
            if abs(x) < g + .5: return p.debrum if sg else p.T["cris"][2]
        th = abs(math.atan2(x, -z))
        s = th * 8.6
        if i < 2 and y < borda + .5: return p.debrum if sg else p.T["cris"][1]    # a beira do babado
        if i < 2 and y < borda + 1.0: return B if sg else L
        if i == 2 and y < y0 + .55: return F
        if i and y > barra_de(i - 1, x, z) - 1.0: return F   # sombra do babado de cima
        if sg and i < 2:                          # uma corrente fina acompanhando os arcos, com uma conta no fundo de cada um
            k = borda + 1.9
            u_ = (th * 8.6 / 5.4 + .5) % 1
            if abs(y - k) < .26: return (p.brilho, True) if abs(u_ - .5) < .05 else p.debrum
        if p.modo == "cristal": return p.cor(tom_, s, y)
        k = (s / 5.4 + .5) % 1                    # uma prega larga por arco: sombra entre os arcos, luz no meio
        return S if k < .16 or k > .88 else L if .38 < k < .62 else B
    return t


def no_mundo(de, ate, giro, pivo, pinta):
    """tinta só nas duas faces grandes, chamando `pinta(x, y, z)` com a posição já girada"""
    M = kit._rot(-giro[0], -giro[1], giro[2]); P = np.array(pivo, float)
    def t(f, u, v, W, H):
        if f not in ("north", "south"): return None
        x = de[0] + (u + .5) / W * (ate[0] - de[0]) if f == "south" else ate[0] - (u + .5) / W * (ate[0] - de[0])
        y = ate[1] - (v + .5) / H * (ate[1] - de[1])
        q = M @ (np.array((x, y, (de[2] + ate[2]) / 2)) - P) + P
        return pinta(float(q[0]), float(q[1]), float(q[2]))
    return t


def babado(A, p, i):
    y1, y0, w1, w0, d1, d0 = BABADOS[i][:6]
    c = CHANFRO
    lerp = lambda a, b, y: a + (b - a) * (y1 - y) / (y1 - y0)
    W = lambda y: lerp(w1, w0, y)
    D = lambda y: lerp(d1, d0, y)
    wm, dm = (w1 + w0) / 2, (d1 + d0) / 2
    fi = math.degrees(math.atan2(dm, wm))                       # azimute da quina
    panos = []                                                   # (lado, azimute, meio(y), meia(y), afastamento(y))
    for s in (-1, 1):
        panos += [(s, 0.0, lambda y, s=s: (s * c * W(y) / 2, -D(y)), lambda y: c * W(y) / 2, D),
                  (s, 180.0, lambda y, s=s: (s * c * W(y) / 2, D(y)), lambda y: c * W(y) / 2, D),
                  (s, s * 90.0, lambda y, s=s: (s * W(y), 0.0), lambda y: c * D(y), W)]
        for tras in (1, -1):                                     # -1 = quina de trás
            def meio(y, s=s, tras=tras): return (s * (1 + c) / 2 * W(y), -tras * (1 + c) / 2 * D(y))
            def meia(y): return (1 - c) / 2 * math.hypot(W(y), D(y))
            def longe(y): return (1 + c) * W(y) * D(y) / math.hypot(W(y), D(y))
            panos.append((s, s * (fi if tras > 0 else 180 - fi), meio, meia, longe))
    for k, (s, az, meio, meia, longe) in enumerate(panos):
        tau = math.atan2(longe(y0) - longe(y1), y1 - y0)
        alt = (y1 - y0) / math.cos(tau)
        L = max(meia(y1), meia(y0)) + .3
        x, z = meio(y1); giro = [-math.degrees(tau), az, 0]; pivo = [round(x, 3), y1, round(z, 3)]
        reto = az in (0.0, 180.0)
        a, b = -L, L
        if reto:                      # metade da frente ou de trás: a emenda fica no meio do vestido
            meiaW = max(meia(y1), meia(y0))
            x = s * meiaW; pivo[0] = round(x, 3)
            a, b = -meiaW - .3, meiaW + .3
        a0, a1 = (pivo[0] + a, y1 - alt, pivo[2] - .12), (pivo[0] + b, y1, pivo[2] + .12)
        a0 = tuple(round(v + .006 * k, 3) for v in a0); a1 = tuple(round(v + .006 * k, 3) for v in a1)
        tang = (math.cos(math.radians(az)), math.sin(math.radians(az)))
        tinta = pano_saia(p, i, meio, tang, meia, s if reto else 0)
        A.caixa("calca", "saia_r" if s < 0 else "saia_l", a0, a1, no_mundo(a0, a1, giro, pivo, tinta), giro, pivo)


def anagua(A, p):
    """o pano liso que aparece dentro do V, três trechos; embaixo, a gruta do geodo com poucas faces grandes"""
    sg = p.modo == "sangue"
    L, B, S, F = p.T["meio"]
    g = p.T["geo"]
    def arte(x, y, z):
        topo = 5.6 - abs(x) * .75 + (0, 1.0, .3, 1.4, .1)[int((x + 12) / 1.5) % 5]
        if y < topo:
            if y > topo - .45: return g[1]
            cx, cy = int((x + y * .5 + 40) / 2.4), int((y - x * .35 + 40) / 2.2)
            r = acaso("geo", cx, cy)
            if (x + y * .5 + 40) / 2.4 % 1 < .17: return g[4]
            return (g[1], True) if r > .72 else g[2] if r > .36 else g[3]
        k = abs(x)
        return S if 1.5 < k < 2.3 or k > 4.4 else F if k < .2 else L if 2.3 <= k < 2.9 else B
    pontos = ((14.2, 2.7), (9.5, 4.2), (4.8, 5.9), (.2, 7.9))
    for n, ((ya, da), (yb, db)) in enumerate(zip(pontos, pontos[1:])):
        tau = math.atan2(db - da, ya - yb); alt = (ya - yb) / math.cos(tau) + .25
        meia = (3.2, 4.3, 5.2)[n]
        for osso, x0, x1 in (("saia_r", -meia, .06), ("saia_l", -.06, meia)):
            a0, a1 = (x0, ya - alt, -da - .1 + n * .01), (x1, ya, -da + .1 + n * .01)
            giro, pivo = [-math.degrees(tau), 0, 0], [0, ya, -da]
            A.caixa("calca", osso, a0, a1, no_mundo(a0, a1, giro, pivo, arte), giro, pivo)


def saia(A, p):
    c = A.caixa
    sg = p.modo == "sangue"
    for i in range(3):
        babado(A, p, i)
    anagua(A, p)
    # pontas de cristal de tamanhos diferentes nascendo do chão, só na parte de baixo da fenda
    brasa = Pele(p.modo)
    g = p.T["geo"]
    brasa.T = dict(p.T, cris=[g[1], g[2], g[3], g[4]] if sg else [g[0], g[1], g[2], g[3]]); brasa.fio = brasa.T["cris"][0]; brasa.brilho = g[1] if sg else g[0]
    for i, (x, z, h, w, gz) in enumerate(((-3.4, -7.9, 1.8, 1.1, 34), (-2.0, -7.85, 3.8, 1.5, 14), (-.9, -7.6, 2.2, 1.2, -6), (.5, -7.35, 5.6, 1.8, 3),
                                          (1.9, -7.7, 3.2, 1.3, -18), (3.2, -7.95, 2.0, 1.2, -36))):
        haste(A, brasa, "calca", "saia_r" if x < 0 else "saia_l", (x, .2, z), h, w, 1.0, 0, gz, i, veia=False)

    if sg:      # gotas grandes penduradas nos festões
        def gota(f, u, v, W, H):
            if f == "down": return None
            if v == 0: return hexc("5a0e18")
            if W > 2 and u in (0, W - 1) and v > H - 2: return None
            return (hexc("ff5058"), True) if (u, v) == (W // 2, H // 2) else hexc("9c1826") if u < W - 1 else hexc("5a0c16")
        for osso, s in (("saia_r", -1), ("saia_l", 1)):
            for x, y, z in ((3.2, 9.4, -5.85), (4.2, 5.2, -7.55)):
                c("calca", osso, (s * x - .45, y, z - .25), (s * x + .45, y + 1.6, z + .25), gota)
    else:
        cauda(A, p)


def cauda(A, p):
    """cauda de tecido: sai da cintura, cai por cima dos babados e se espalha no chão, em três panos grossos e a ponta"""
    L, B, S, F = p.T["pano"]
    def tinta(W0, escuro=0, arredonda=False, chao=False):
        def t(f, u, v, W, H):
            if f == "down": return None
            if f in ("east", "west"): return p.debrum
            if f == "up" and not chao: return L
            if chao and f in ("north", "south"): return p.debrum
            x = (u + .5) / W * W0 - W0 / 2
            if arredonda and abs(x) > W0 / 2 * math.sqrt(max(0, 1 - ((v + .5) / H) ** 2 * .75)): return None
            a = abs(x)
            if a > W0 / 2 - .6: return p.debrum
            if a > W0 / 2 - 1.1: return S
            k = a / W0
            return L if .12 < k < .24 else S if .33 < k < .38 or k < .04 else B
        return t
    pontos = ((14.3, 3.5), (10.6, 5.9), (6.8, 8.0), (3.4, 9.3), (.9, 11.2))
    for n, (((ya, za), (yb, zb)), w) in enumerate(zip(zip(pontos, pontos[1:]), (5.4, 6.8, 8.4, 10.0))):
        tau = math.atan2(zb - za, ya - yb); alt = math.hypot(ya - yb, zb - za) + .5
        A.caixa("calca", "cauda", (-w / 2 - n * .02, ya - alt, za - .6), (w / 2 + n * .02, ya, za + .6), tinta(w), [math.degrees(tau), 0, 0], [0, ya, za])
    def linha(y):
        for (ya, za), (yb, zb) in zip(pontos, pontos[1:]):
            if yb <= y <= ya: return za + (zb - za) * (ya - y) / (ya - yb)
        return pontos[-1][1] if y < pontos[-1][0] else pontos[0][1]
    def caimento(z0, z1, y0, y1):
        def t(f, u, v, W, H):
            if f not in ("east", "west"): return None
            z = z1 - (u + .5) / W * (z1 - z0) if f == "east" else z0 + (u + .5) / W * (z1 - z0)
            y = y1 - (v + .5) / H * (y1 - y0)
            fora = linha(y)
            # de fora para dentro: o fio da borda, a prega na sombra e o pano; por baixo, um arco recortado até o sino
            dentro = 2.4 + (14.4 - y) * .34 + 1.2 * math.sin(math.pi * min(1, y / 9.0))
            if z > fora or z < dentro or y > 14.3: return None
            if z > fora - .7: return p.debrum
            k = (fora - z) % 2.6
            return S if k < 1.1 else L if k > 2.1 else B
        return t
    for s_ in (-1, 1):
        x = s_ * 3.7
        A.caixa("calca", "cauda", (x - .15, .2, 3.0), (x + .15, 14.4, 11.2), caimento(3.0, 11.2, .2, 14.4), [0, 0, s_ * 7], [s_ * 2.7, 14.4, 3.0])
    A.caixa("calca", "cauda", (-5.7, .15, 10.6), (5.7, 1.15, 13.0), tinta(11.4, chao=True))
    A.caixa("calca", "cauda", (-4.8, .12, 12.9), (4.8, .9, 15.2), tinta(9.6, arredonda=True, chao=True))


def botas(A, p):
    def bota(f, u, v, W, H):
        L, B, S, F = p.T["pano"]
        if f == "up": return L
        if v == 0: return p.conta
        if v == H - 1: return F
        return S if u % 4 == 0 else B
    A.par("bota", "rightLeg", (-4.35, .15, -2.55), (-.3, 5.0, 2.55), bota)
    A.par("bota", "rightLeg", (-4.45, 4.6, -2.65), (-.25, 5.5, 2.65), lambda f, u, v, W, H: p.conta if v == 0 else p.debrum)
    # a sola passa um fio abaixo e para dentro do pé: montada, a boca da saia vira para a frente e o que se vê é a sola
    A.par("bota", "rightLeg", (-4.3, -.08, -3.3), (.14, 1.6, 2.6), bota)


def monta(A, modo="radiante"):
    p = Pele(modo)
    elmo(A, p)
    peito(A, p)
    A.par("calca", "rightLeg", (-4.2, .4, -2.3), (.16, 12.3, 2.3), lambda f, u, v, W, H: p.T["meio"][3] if f != "down" else None)
    c = A.caixa
    c("calca", "body", (-4.3, 11.5, -2.7), (4.3, 12.95, 2.7), lambda f, u, v, W, H: p.debrum if v == 0 else p.T["pano"][1])
    saia(A, p)
    botas(A, p)
    descola(A)
