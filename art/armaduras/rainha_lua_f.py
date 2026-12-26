"""Rainha da Lua, corte feminino (desenho aprovado docs/concept/rainha_modos/rainha_modos_a_1.jpg): leque de cristais atrás da
cabeça e dos ombros, tiara, corpete com cinto de cristais, manga larga, saia em sino de três camadas aberta num geodo e cauda.
Um desenho, três peles: `radiante` (este arquivo), `sangue` (rainha_lua_sangue_f.py) e `cristal` (rainha_lua_cristal_f.py),
trocadas no cliente por fendas:lua (scripts/gen_modos.py). A saia tem as mesmas caixas nas três, para a mesma animação."""
import math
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

    # ---- pano: pregas pela posição no mundo; no modo cristal vira faceta ----
    def cor(self, tom_, s, y):
        L, B, S, F = self.T[tom_]
        if self.modo == "cristal":
            a, b = (s * 1.0 + y * .75) % 4.6, (s * 1.0 - y * .75) % 4.6
            cel = acaso("fc", int((s * 1.0 + y * .75) // 4.6), int((s * 1.0 - y * .75) // 4.6), tom_)
            if acaso("fg", int(s * 2 + 60), int(y * 2)) > .988: return ((255, 255, 255), True)
            if a < .5 or b < .5: return L
            if a > 4.1 and b > 4.1: return F
            return L if cel > .72 else B if cel > .42 else S if cel > .1 else F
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


# luas de cristal da tiara (Radiante)
# fases: a parte acesa é clara e o resto do disco fica em azul fundo, para a forma ler contra os cristais claros
# fases em cristal: só a forma acesa e o contorno; o resto é vazio, para o crescente ler como lua
CRESCENTE = ["    bbbbb ",
             "  bbaaab  ",
             " baaabb   ",
             "baaab     ",
             "baaab     ",
             "baaab     ",
             "baaab     ",
             " baaabb   ",
             "  bbaaab  ",
             "    bbbbb "]
CHEIA = ["   bbbb   ",
         " bbaaaabb ",
         " baaacaab ",
         "baacaaaaab",
         "baaaaaacab",
         "bacaaaaaab",
         "baaaacaaab",
         " baaaaaab ",
         " bbacaabb ",
         "   bbbb   "]
# crescente deitado (Sangue): pontas para cima
DEITADA = ["b                    b",
           "ab                  ba",
           "aab                baa",
           "caab              baac",
           " caaab          baaac ",
           "  caaaabbbbbbbbaaaac  ",
           "    ccaaaaaaaaaacc    ",
           "       cccccccc       "]


def elmo(A, p):
    c = A.caixa
    sg = p.modo == "sangue"
    def aro(f, u, v, W, H):
        if f == "down": return None
        L, B, S, F = p.T["cris"]
        if v == 0: return p.fio
        if v == H - 1: return F
        if u % 5 == 2: return (p.brilho, True)
        return B if (u // 2) % 2 else S
    c("elmo", "head", (-5.0, 31.3, -5.15), (5.0, 32.8, -4.8), aro)
    # tiara aberta atrás: uma volta inteira entraria no leque quando a cabeça vira
    c("elmo", "head", (-5.1, 31.35, -4.85), (-4.8, 32.75, 2.9), aro)
    c("elmo", "head", (4.8, 31.35, -4.85), (5.1, 32.75, 2.9), aro)
    if not sg:
        # fileira de cristais desiguais em cima da testa e três fases da lua em cristal
        for i, (x, z, h, w, gz) in enumerate(((0, -4.6, 6.4, 2.4, 0), (-2.2, -4.7, 3.6, 1.7, 8), (2.2, -4.7, 4.0, 1.7, -8), (-4.1, -4.4, 4.8, 1.8, 17), (4.1, -4.4, 4.4, 1.8, -17),
                                              (-4.8, -.8, 3.4, 1.5, 22), (4.8, -1.4, 3.8, 1.5, -22), (-4.6, 2.2, 2.6, 1.4, 26), (4.6, 2.0, 2.4, 1.4, -26))):
            haste(A, p, "elmo", "head", (x, 32.4, z), h, w, .9, 0, gz, i)
        L, B, S, F = p.T["cris"]
        def luazinha(arte, espelha):
            # a forma acesa ("a", "c") ganha contorno escuro em volta, ou some contra os cristais claros
            linhas = [l[::-1] for l in arte] if espelha else arte
            aceso = {(x, y) for y, l in enumerate(linhas) for x, ch in enumerate(l) if ch != " "}
            W0, H0 = len(linhas[0]) + 2, len(linhas) + 2
            def cel(x, y):
                if (x - 1, y - 1) in aceso: return {"a": "f8fcff", "b": "f8fcff", "c": "a9cdec"}[linhas[y - 1][x - 1]]
                if any((x - 1 + a, y - 1 + b) in aceso for a in (-1, 0, 1) for b in (-1, 0, 1)): return "274672"
            def t(f, u, v, W, H):
                if f != "north": return None
                q = cel(min(W0 - 1, u * W0 // W), min(H0 - 1, v * H0 // H))
                return q and (hexc(q), True) if q == "f8fcff" else q and hexc(q)
            return t
        c("elmo", "head", (-6.2, 35.4, -5.75), (-1.9, 39.7, -5.35), luazinha(CRESCENTE, False))
        c("elmo", "head", (-2.5, 38.6, -5.9), (2.5, 43.6, -5.45), luazinha(CHEIA, False))
        c("elmo", "head", (1.9, 35.4, -5.7), (6.2, 39.7, -5.3), luazinha(CRESCENTE, True))
    else:
        base = desenho(DEITADA, {"a": "a8202c", "b": "ef4650", "c": "560c18"}, brilho="b")
        c("elmo", "head", (-5.5, 31.8, -5.8), (5.5, 36.2, -5.2), lambda f, u, v, W, H: base(f, u, v, W, H) if f in ("north", "south") else None)
        def gota(f, u, v, W, H):
            if f == "up": return hexc("5a0e18")
            if f == "down": return hexc("8a1622")
            if v < H * .25: return hexc("9a9aa8")
            if W > 2 and (u in (0, W - 1) and (v > H - 2 or v < H * .5)): return None
            return (hexc("ff5a60"), True) if (u, v) == (1, H // 2) else hexc("b01c2a") if v < H - 1 else hexc("5a0e18")
        c("elmo", "head", (-.75, 29.4, -5.45), (.75, 31.9, -4.85), gota)
        c("elmo", "head", (-2.9, 30.2, -5.35), (-1.7, 31.9, -4.85), gota)
        c("elmo", "head", (1.7, 30.2, -5.35), (2.9, 31.9, -4.85), gota)
        for i, (x, z, h, gz) in enumerate(((-4.8, -2.2, 3.0, 24), (4.8, -2.2, 3.0, -24), (-4.7, 1.8, 2.4, 30), (4.7, 1.8, 2.4, -30))):
            haste(A, p, "elmo", "head", (x, 32.3, z), h, 1.4, .9, 0, gz, i)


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
    # raiz do leque: o que segura os cristais nas costas
    def engaste(f, u, v, W, H):
        L, B, S, F = p.T["cris"]
        if f in ("down", "north"): return None
        if f == "south":
            x, y = (u + .5) / W - .5, (v + .5) / H
            if abs(x) > .5 - max(0, y - .55) * .8: return None
            d = abs(x) * 1.6 + y
            if abs(x) < .05 or .7 < d < .78: return p.fio
            return (L if d < .45 else B) if x < 0 else (B if d < .45 else S)
        return F if u in (0, W - 1) or v in (0, H - 1) else S
    A.caixa("peito", "body", (-4.4, 21.0, 6.2), (4.4, 30.0, 6.9), engaste)
    A.caixa("peito", "body", (-1.6, 19.5, 2.75), (1.6, 23.5, 6.2), engaste)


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
    c("peito", "body", (-4.3, 19.4, -2.34), (4.3, 24.3, 2.34), mundo3((-4.3, 19.4, -2.34), (4.3, 24.3, 2.34), colo))

    def corpete(f, x, y, z, u, v, W, H):
        if f == "down": return None
        if f == "up": return None if abs(x) < 3.6 and abs(z) < 1.8 else L
        if f in ("north", "south"):
            a = abs(x)
            if f == "north" and a < .5 and 13.6 < y < 17.2: return p.conta if int(y * 2) % 3 == 0 else p.debrum
            if abs(a - (1.4 + (y - 13) * .42)) < .3 and y < 18: return S if sg else F
            if f == "south" and a < 1.0: return p.debrum if int(y * 2) % 2 else F
            return p.cor("pano", x, y) if a < 3.6 else S
        return B if (v + u) % 6 else S
    c("peito", "body", (-4.4, 12.8, -2.62), (4.4, 20.6, 2.62), mundo3((-4.4, 12.8, -2.62), (4.4, 20.6, 2.62), corpete))

    def busto(f, x, y, z, u, v, W, H):
        if f in ("up", "south"): return None
        if f == "down": return F
        a = abs(x)
        if f == "north":
            topo = 21.0 + min(a, 2.4) * .34
            if y > topo: return None
            if y > topo - .55: return p.conta if int(a * 2) % 2 == 0 else p.debrum
        return L if y > 20.2 else B if y > 19.4 else S
    for x0, x1 in ((-4.3, -.15), (.15, 4.3)):
        c("peito", "body", (x0, 18.6, -3.5), (x1, 22.0, -2.55), mundo3((x0, 18.6, -3.5), (x1, 22.0, -2.55), busto))

    def cinto(f, u, v, W, H):
        if f == "down": return None
        if f == "up": return p.debrum
        if v == 0 or v == H - 1: return F if sg else p.T["cris"][3]
        return (p.brilho, True) if u % 4 == 1 else p.conta if u % 4 == 2 and not sg else p.debrum
    c("peito", "body", (-4.6, 17.5, -2.95), (4.6, 18.6, 2.95), cinto)
    c("peito", "body", (-4.65, 12.6, -2.9), (4.65, 13.9, 2.9), cinto)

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

    # ombros: cristais, capa curta e manga larga aberta no antebraço
    def manga(y0, y1, z, barra=False, boca=False):
        def t(f, u, v, W, H):
            if f == "down": return None
            if f == "up": return L if min(u, W - 1 - u, v, H - 1 - v) < 3 else B
            s = (u + .5) / PPU
            y = y1 - (v + .5) / H * (y1 - y0)
            if boca and v >= H - 1: return None if u % 4 == 1 else p.debrum if sg and u % 4 > 1 else p.conta
            if barra:
                if v >= H - 2: return p.debrum
                alto = y0 + 1.1 + (1.5, .4, 2.3, .9, 1.9)[(u // 2) % 5]
                if y < alto:          # cristais nascendo da boca da manga
                    C = p.T["cris"]
                    if sg: return (p.brilho, True) if u % 4 == 0 and y < alto - .6 else C[2] if u % 2 else C[1]
                    return (p.brilho, True) if u % 4 == 0 and y < alto - .9 else C[1] if u % 2 else C[2]
            if v == 0: return L
            if v == H - 1: return F
            return p.cor("pano", s, y)
        return t
    for s, br, arm in ((-1, "rightArm", 0), (1, "leftArm", 1)):
        X = lambda a, b: (min(s * a, s * b), max(s * a, s * b))
        def cx(xa, xb, y0, y1, z, tinta):
            x0, x1 = X(xa, xb); c("peito", br, (x0, y0, -z), (x1, y1, z), tinta)
        cx(3.75, 8.34, 17.6, 24.3, 2.34, manga(17.6, 24.3, 2.34))
        cx(3.9, 9.1, 22.0, 24.8, 3.0, manga(22.0, 24.8, 3.0, boca=True))
        cx(3.72, 9.0, 16.2, 18.4, 2.85, manga(16.2, 18.4, 2.85, boca=True))
        cx(3.68, 9.9, 13.5, 16.5, 3.4, manga(13.5, 16.5, 3.4, barra=True))
        for i, (xx, yy, zz, h, w, gz) in enumerate(((6.6, 23.9, -.2, 5.0, 2.0, 34), (8.2, 23.4, .9, 3.8, 1.7, 68), (7.2, 23.6, -1.6, 3.2, 1.4, 52))):
            haste(A, p, "peito", br, (s * xx, yy, zz), h * (1.25 if sg else 1), w, 1.1, 0, -s * gz, i + arm)
        if sg:
            haste(A, p, "peito", br, (s * 9.5, 15.8, 1.2), 3.4, 1.4, 1.0, 0, -s * 58, 3)


# ---------------------------------------------------------------- saia
def abertura(y, alto, passo):
    """meia-largura da fenda da frente na altura y"""
    return max(0.0, min(5.0, (alto - y) * passo))


def renda_barra(p, tom_, y0, y1, fenda, fr, barra=True, centro=False):
    """um degrau de babado: pregas, luz no alto, barra de contas em festão e a fenda da frente recortada"""
    L, B, S, F = p.T[tom_]
    sg = p.modo == "sangue"
    def t(f, x, y, z, u, v, W, H):
        if f == "down": return None
        if f == "up":
            if fenda and z < 0 and abs(x) < fenda(y1): return None
            return B if min(u, W - 1 - u) < 4 or v < 4 or v > H - 5 else None
        s = x if f in ("north", "south") else z
        if f == "north" and fenda:
            g = fenda(y)
            if abs(x) < g: return None
            if abs(x) < g + .55: return p.T["cris"][2] if not sg else p.conta
        if barra:
            if v == H - 1: return F
            if v == H - 2 and not sg: return p.conta if int((s + 40) * PPU) % 3 == 0 else p.debrum
            if sg:          # festão fino de contas vermelhas acima da barra, com uma gota no meio
                q = ((s + 41.5) % 5.0) / 2.5 - 1
                k = y0 + 1.2 + .7 * q * q
                if abs(y - k) < .26 and int((s + 40) * PPU) % 2 == 0: return (p.brilho, True) if abs(q) < .2 else hexc("9c2630")
            elif v == H - 3: return S
        if v == 0: return S if barra else B
        if centro and f == "north" and abs(x) < 3.2:
            return p.cor("meio", s, y)
        return p.cor(tom_, s, y)
    return t


def geodo(p):
    """parede de cristais que brilha no fundo da fenda"""
    g = p.T["geo"]
    def t(f, x, y, z, u, v, W, H):
        if f != "north": return None
        # células tortas: cada uma é um cristal com o miolo aceso
        cx, cy = int((x + y * .45 + 40) / 1.7), int((y * 1.15 - x * .3 + 40) / 1.9)
        fx, fy = ((x + y * .45 + 40) / 1.7) % 1, ((y * 1.15 - x * .3 + 40) / 1.9) % 1
        r = acaso("geo", cx, cy)
        if fx < .18 or fy < .15: return g[4]
        if r > .55 and .3 < fx < .75 and .3 < fy < .8: return (g[0] if r > .8 else g[1], True)
        if r > .35: return (g[1], True) if fx + fy < .9 else g[2]
        return g[2] if fx < .6 else g[3]
    return t


def saia(A, p):
    c = A.caixa
    sg = p.modo == "sangue"

    def par_de_caixas(y1, y0, mx, mz, tinta_de, d=0.0, mz2=None):
        for osso, x0, x1 in (("saia_r", -mx, .08 + d), ("saia_l", -.08 - d, mx)):
            a, b = (x0, y0, -mz), (x1, y1, mz if mz2 is None else mz2)
            c("calca", osso, a, b, mundo3(a, b, tinta_de))

    # anágua: o miolo que aparece pela fenda dos babados
    f_alta = lambda y: abertura(y, 11.6, .55)
    for i, (y1, y0, m, fr) in enumerate(((13.0, 10.2, 5.0, 3.05), (10.2, 7.4, 6.0, 4.0), (7.4, 4.9, 7.2, 5.2))):
        par_de_caixas(y1, y0, m, fr, renda_barra(p, "baixo" if sg else "meio", y0, y1, f_alta, fr, barra=False), .01 * i)

    # terceiro babado: a barra do sino, até o chão; duas caixas em cruz arredondam
    fenda = lambda y: abertura(y, 10.6, .6)
    for i, (y1, y0, m, fr) in enumerate(((5.2, 2.7, 9.6, 7.6), (2.7, .2, 11.0, 8.8))):
        par_de_caixas(y1, y0, m, fr * .8, renda_barra(p, "baixo", .2, y1, fenda, fr * .8, barra=i == 1), .02 * i)
        par_de_caixas(y1 - .06, y0 + .06, m * .82, fr, renda_barra(p, "baixo", .2, y1, fenda, fr, barra=i == 1), .05 + .02 * i)

    # primeiro e segundo babados: abertos na frente, cada um saindo por cima do de baixo
    g1, g2 = (lambda y: abertura(y, 15.0, .46)), (lambda y: abertura(y, 13.4, .58))
    par_de_caixas(13.15, 11.0, 5.9, 4.0, renda_barra(p, "pano", 11.0, 13.15, g1, 4.0, barra=False), .03)
    par_de_caixas(11.05, 8.7, 7.2, 5.1, renda_barra(p, "pano", 8.7, 11.05, g1, 5.1), .06)
    par_de_caixas(8.9, 6.9, 8.2, 6.0, renda_barra(p, "pano", 4.6, 8.9, g2, 6.0, barra=False), .04)
    par_de_caixas(6.95, 4.6, 9.6, 7.2, renda_barra(p, "pano", 4.6, 6.95, g2, 7.2), .07)

    # geodo: parede acesa no fundo da fenda e pontas de cristal nascendo do chão
    for y1, y0, m, z in ((9.6, 4.9, 3.2, 4.4), (5.2, 2.7, 4.9, 6.35), (2.7, .2, 5.8, 7.3)):
        for osso, x0, x1 in (("saia_r", -m, .12), ("saia_l", -.12, m)):
            a, b = (x0, y0 + .02, -z), (x1, y1 - .02, -z + .4)
            c("calca", osso, a, b, mundo3(a, b, geodo(p)))
    brasa = Pele(p.modo)
    g = p.T["geo"]
    brasa.T = dict(p.T, cris=[g[0], g[1], g[2], g[3]]); brasa.fio, brasa.brilho = g[0], g[0]
    for i, (x, z, h, w, gz) in enumerate(((-3.6, -8.0, 2.6, 1.9, 24), (-.9, -8.5, 3.8, 2.4, 6), (2.8, -8.2, 2.9, 2.1, -20))):
        haste(A, brasa, "calca", "saia_r" if x < 0 else "saia_l", (x, .25, z), h, w, 1.2, 0, gz, i, veia=False)

    if sg:      # gotas grandes penduradas nos festões
        def gota(f, u, v, W, H):
            if f == "down": return None
            if v == 0: return hexc("8a8794")
            if W > 2 and u in (0, W - 1) and v > H - 2: return None
            return (hexc("ff5058"), True) if (u, v) == (W // 2, H // 2) else hexc("9c1826") if u < W - 1 else hexc("5a0c16")
        for osso, s in (("saia_r", -1), ("saia_l", 1)):
            for x, y, z in ((4.6, 7.5, 6.05), (6.8, 3.4, 8.8), (4.4, 3.6, 8.8)):
                c("calca", osso, (s * x - .55, y, -z - .35), (s * x + .55, y + 1.7, -z + .1), gota)
    else:       # cauda: desce da cintura por trás e se espalha no chão
        def cauda(borda, meia0, meia1, y_cima, y_baixo):
            L, B, S, F = p.T["pano"]
            def t(f, u, v, W, H):
                if f in ("east", "west"): return p.debrum if v % 3 else p.conta
                if f not in ("north", "south"): return None
                x = (u + .5) / PPU - W / PPU / 2; k = (v + .5) / H
                h = meia0 + (meia1 - meia0) * k
                if abs(x) > h: return None
                if abs(x) > h - .6: return p.debrum
                if borda and v >= H - 2: return None if u % 5 == 0 and v == H - 1 else p.conta if u % 2 else p.debrum
                c_ = p.cor("pano", x * (1.9 - k), y_cima - k * (y_cima - y_baixo))
                return c_
            return t
        c("calca", "cauda", (-6.0, 6.2, 3.9), (6.0, 14.6, 4.35), cauda(False, 3.4, 6.0, 14.6, 7.6), [34, 0, 0], [0, 14.6, 3.9])
        c("calca", "cauda", (-8.0, -.3, 8.5), (8.0, 8.1, 8.95), cauda(False, 5.8, 8.0, 7.6, .6), [27, 0, 0], [0, 8.1, 8.5])
        def chao(meia0, meia1, z0, z1, borda):
            def t(f, u, v, W, H):
                if f not in ("up",): return None
                x = (u + .5) / PPU - W / PPU / 2; k = (v + .5) / H
                h = meia0 + (meia1 - meia0) * math.sin(k * math.pi / 2)
                if borda: h = meia0 * math.cos(k * 1.25) + .6
                if abs(x) > h: return None
                if abs(x) > h - .6: return p.debrum
                if borda and v >= H - 2: return p.conta if u % 2 else p.debrum
                return p.cor("pano", x * (1.5 - k * .5), z0 + k * (z1 - z0))
            return t
        c("calca", "cauda", (-9.0, .25, 11.4), (9.0, .55, 15.2), chao(7.6, 8.8, 11.4, 15.2, False))
        c("calca", "cauda", (-9.0, .2, 15.1), (9.0, .5, 18.6), chao(8.4, 8.4, 15.1, 18.6, True))


def botas(A, p):
    def bota(f, u, v, W, H):
        L, B, S, F = p.T["pano"]
        if f == "up": return L
        if v == 0: return p.conta
        if v == H - 1: return F
        return S if u % 4 == 0 else B
    A.par("bota", "rightLeg", (-4.35, .15, -2.55), (-.3, 5.0, 2.55), bota)
    A.par("bota", "rightLeg", (-4.45, 4.6, -2.65), (-.25, 5.5, 2.65), lambda f, u, v, W, H: p.conta if v == 0 else p.debrum)
    A.par("bota", "rightLeg", (-4.3, 0, -3.3), (-.4, 1.6, 2.6), bota)


def monta(A, modo="radiante"):
    p = Pele(modo)
    elmo(A, p)
    peito(A, p)
    A.par("calca", "rightLeg", (-4.2, .4, -2.3), (.16, 12.3, 2.3), lambda f, u, v, W, H: p.T["meio"][3] if f != "down" else None)
    c = A.caixa
    c("calca", "body", (-4.75, 11.5, -2.8), (4.75, 12.95, 2.8), lambda f, u, v, W, H: p.debrum if v == 0 else p.T["pano"][1])
    saia(A, p)
    botas(A, p)
    descola(A)
