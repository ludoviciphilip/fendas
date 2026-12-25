"""Vassoura da lua (vassoura_lua_1, opção 3): cabo de cristal azul-noite facetado com ponta lapidada, sela azul com
estribos de prata, seis luas em fases diferentes em volta da frente e cerdas que se desfazem em estrelas."""
import math
from comum import (Vassoura, acaso, bloco, chicote, derrubada, hexc, laco, mechas_parada, mechas_voo, molang, na_caixa, r2, tom)

ESCURO = hexc("16102e")


def cristal(semente):
    """facetas: células roxas e azul-noite com arestas claras; brilha, com as bordas escuras da caixa sem brilho"""
    cores = [hexc(c) for c in ("241a48", "33245e", "442f78", "2a2a62", "382a6a")]

    def p(f, q, u, v, W, H):
        a, b = q[2] * .9 + q[0] * .8 + q[1] * .5, (q[1] - 6) * 1.5 + q[0] * 1.2 - q[2] * .25
        melhor = sorted((math.hypot(a - (i + .2 + .6 * acaso("a", semente, i, j)) * 3.0, b - (j + .2 + .6 * acaso("b", semente, i, j)) * 2.6), i, j)
                        for i in range(math.floor(a / 3.0) - 1, math.floor(a / 3.0) + 2) for j in range(math.floor(b / 2.6) - 1, math.floor(b / 2.6) + 2))
        d1, i, j = melhor[0]
        if melhor[1][0] - d1 < .36: return (hexc("8c78cc"), True)
        c = cores[int(acaso("c", semente, i, j) * len(cores))]
        if f == "up": c = tom(c, .14)
        if f == "down": c = tom(c, -.25)
        if W > 3 and H > 3 and (v == H - 1): return ESCURO
        return (c, True)
    return p


def ponta(tom_):
    """face lapidada: metade clara, metade escura, moldura"""
    a, b, c = hexc("140c2c"), hexc("3a2870"), hexc("8a6ac8")

    def p(f, u, v, W, H):
        if W > 3 and H > 3 and (u in (0, W - 1) or v in (0, H - 1)): return a
        k = (u + .5) / W - (v + .5) / H
        col = c if k > .35 else tom(b, tom_) if k > -.15 else tom(b, -.3)
        return (col, True)
    return p


def sela(base_="2a3766", prata_="aab4cc", friso=True):
    azul, prata = hexc(base_), hexc(prata_)

    def p(f, u, v, W, H):
        c = tom(azul, .14) if f == "up" else tom(azul, -.3) if f == "down" else azul
        if friso and W > 3 and H > 3:
            if f == "up" and u in (0, W - 1): return prata
            if f != "up" and v >= H - 1: return tom(prata, -.25)
            if f != "up" and v >= H - 2 and u % 4 != 3: return prata
            if u in (0, W - 1): return tom(azul, -.35)
        if v == 0 and f not in ("up", "down"): return tom(c, .2)
        return c
    return p


def prata(f, u, v, W, H):
    c = hexc("aab4cc")
    if f == "up" or v == 0: return hexc("dce4f2")
    if f == "down" or v == H - 1: return hexc("5c6484")
    return c


def noite(semente, inicio, fim):
    """cerda azul-escura que clareia e se desfaz em quadrados na ponta"""
    cores = [hexc(c) for c in ("161a40", "222858", "333a74", "4a4890", "7078b8", "aab0e0")]

    def p(f, q, u, v, W, H):
        k = max(0.0, min(1.0, (q[2] - inicio) / (fim - inicio)))
        col = u if f in ("up", "down", "north", "south") else v
        i = int(k * 3.2 + acaso("n", semente, col) * 1.6)
        r = acaso("r", semente, f, u // 2, v // 2)
        if k > .5 and r < (k - .5) * 1.15: return None
        if k > .72 and acaso("s", semente, f, u // 2, v // 2) > .8: return (cores[5], True)
        c = cores[min(4, i)]
        return tom(c, .1) if f == "up" else tom(c, -.25) if f == "down" else c
    return p


def estrela(f, u, v, W, H):
    return (hexc("e8eaff" if 0 < u < W - 1 or W <= 2 else "8a90d8"), True)


def pixel(cor, borda):
    a, b = hexc(cor), hexc(borda)
    return lambda f, u, v, W, H: (b if W > 2 and H > 2 and (u in (0, W - 1) and v in (0, H - 1)) else a, True)


def lua_fase(fase, plano):
    """disco em pixel art numa placa fina: cantos vazados, aro escuro e o miolo aceso conforme a fase"""
    claro, sombra, escuro, aro = hexc("f6f8ff"), hexc("bcc8f0"), hexc("46529c"), hexc("20264e")

    def p(f, u, v, W, H):
        largo = {"x": ("east", "west"), "z": ("north", "south")}[plano]
        if f not in largo:                                        # espessura da placa: só o aro
            return None if (W > H and (u < 2 or u > W - 3)) or (H > W and (v < 2 or v > H - 3)) else aro
        if fase == "fina":                                        # crescente vazado, desenhado à mão
            linhas = (".aaaa.", "aCCCCa", "aCCaa.", "aCCaa.", "aCCCCa", ".aaaa.")
            col = min(5, u * 6 // W)
            if f in ("west", "north"): col = 5 - col
            ch = linhas[min(5, v * 6 // H)][col]
            return None if ch == "." else aro if ch == "a" else (claro, True)
        k = min(u, W - 1 - u) + min(v, H - 1 - v)                 # distância do canto: disco em octógono
        if k < 2: return None
        if k == 2 or u in (0, W - 1) or v in (0, H - 1): return aro
        h = (u - 1 + .5) / (W - 2)                                # 0..1 no miolo, da esquerda para a direita
        if f in ("west", "north"): h = 1 - h
        meio = 0 < v - 1 < H - 3
        if fase == "cheia": return (sombra if (u, v) in ((1, 3), (3, 4), (4, 2), (2, 1)) else claro, True)
        aceso = {"meia": h > .5, "meia_inv": h < .5, "gibosa": h > .3, "nova": h > .66 and meio}[fase]
        return (claro if v < H - 2 else sombra, True) if aceso else (escuro, True) if fase == "nova" else escuro
    return p


RX, RY = 4.8, 4.7


def orbita(ang):
    """ponto da órbita das luas no plano x-y, em volta do cabo: aberta embaixo das pernas, estreita entre elas"""
    a = math.radians(ang)
    return r2(.62 * RX * math.cos(a) + .38 * RX * math.cos(3 * a)), r2(4.5 + RY * math.sin(a) - 1.5 * math.cos(2 * a))


def modelo():
    m = Vassoura()
    m.osso("cabo", pivo=(0, 6, 0))
    # haste de oito facetas: duas caixas cruzadas a 45 graus
    m.cx("cabo", (0, 6, -3.8), (2.3, 2.3, 19.4), bloco("888888")); m.pintar(cristal(1))
    m.cx("cabo", (0, 6, -3.4), (1.9, 1.9, 18.2), bloco("888888"), (0, 0, 45)); m.pintar(cristal(2))
    # ponta lapidada: colar largo e três degraus que afinam
    for z, w, h_, t in ((-13.0, 3.7, 1.7, .0), (-14.6, 2.9, 1.6, .2), (-16.0, 1.9, 1.3, .05), (-17.1, 1.0, 1.1, .35)):
        m.cx("cabo", (0, 6, z), (w, w, h_), ponta(t), (0, 0, 45))
    m.cx("cabo", (0, 6, -13.2), (3.0, 3.0, 1.1), ponta(-.1))

    m.osso("assento", pivo=(0, 7, 0))
    m.lim("assento", (-2.8, 4.9, -3.9), (2.8, 8.0, 3.6), sela())
    for lado in (-1, 1):
        a, b = sorted((lado * 2.6, lado * 3.35))
        m.lim("assento", (a, 3.2, -2.9), (b, 6.9, 2.7), sela("222c54"))
    m.lim("assento", (-3.0, 4.6, -5.1), (3.0, 7.4, -3.7), sela("35477e"))
    m.lim("assento", (-.95, 7.3, -5.0), (.95, 8.5, -3.9), sela("35477e"))
    m.lim("assento", (-3.0, 5.0, 3.4), (3.0, 10.2, 4.8), sela("35477e"))
    m.lim("assento", (-2.0, 10.1, 3.6), (2.0, 10.9, 5.0), prata)
    for lado, nome in ((-1, "estribo_d"), (1, "estribo_e")):
        x = lado * 3.75
        m.osso(nome, pivo=(x, 5.6, 0))
        m.lim(nome, (x - .3, 2.2, -.45), (x + .3, 5.9, .45), sela("2a3766", friso=False))
        m.lim(nome, (x - .4, 1.7, -1.45), (x + .4, 2.35, 1.45), prata)       # arco de cima
        m.lim(nome, (x - .5, -.35, -1.55), (x + .5, .4, 1.55), prata)        # pisante
        for z in (-1.5, .85):
            m.lim(nome, (x - .35, .3, z), (x + .35, 1.8, z + .65), prata)

    # anéis: cristal escuro entre dois aros de prata
    m.osso("cerdas", pivo=(0, 6, 7.5))
    m.lim("cerdas", (-2.2, 3.8, 5.6), (2.2, 8.2, 9.2), ponta(-.2))
    for z in (6.2, 8.4):
        m.lim("cerdas", (-2.55, 3.45, z), (2.55, 8.55, z + .75), prata)
    eixo = (0, 6, 8.6)
    nomes, angulos = [], []
    comps = (8.2, 6.8, 8.8, 6.2, 7.6, 8.6, 6.6, 7.2)
    for i in range(8):
        a = i * 45
        n = m.osso(f"mecha_{i}", "cerdas", eixo); nomes.append(n); angulos.append(a)
        fn = noite(10 + i, 9.0, 8.6 + comps[i])
        m.lamina(n, eixo, a, 1.5 - .12 * (i % 2), comps[i], 2.7 - .2 * (i % 2), 1.2, 15 - 3 * (i % 2), lambda f, t, s, u, v, W, H: None)
        c = m.caixas[-1]; c["tinta"] = na_caixa(c, fn)
        m.lamina(n, eixo, a + 22, .9, comps[(i + 3) % 8] + .5, 1.6, .9, 9, lambda f, t, s, u, v, W, H: None)
        c = m.caixas[-1]; c["tinta"] = na_caixa(c, noite(30 + i, 9.0, 17.4))
    # estrelas soltas na ponta
    estrelas = ((1.4, 10.0, 16.0, .9), (-2.6, 8.4, 17.2, .7), (3.2, 5.6, 17.0, .8), (-.8, 3.0, 17.4, .9), (.2, 8.0, 18.2, .7), (-3.4, 4.4, 15.2, .8))
    soltas = []
    for i, (x, y, z, t) in enumerate(estrelas):
        n = m.osso(f"estrela_{i}", "cerdas", (x, y, z)); soltas.append(n)
        m.cx(n, (x, y, z), (t, t, t), estrela, (45, 0, 45) if i % 2 else None)

    # seis luas: três por cima e três por baixo da metade da frente, numa órbita em estrela que passa por entre as pernas
    fases = ("fina", "meia", "cheia", "fina", "meia_inv", "nova")
    luas = ((122, -13.4), (90, -10.6), (58, -8.0), (238, -13.0), (270, -10.2), (302, -7.6))
    for i, (ang, z) in enumerate(luas):
        x, y = orbita(ang)
        c = (x, y, z); n = m.osso(f"lua_{i}", pivo=c)
        # uma placa só, virada em diagonal: o disco se vê de lado, de frente e pela câmera de trás
        m.cx(n, c, (.5, 3.2, 3.2), lua_fase(fases[i], "x"), (0, 38 if i % 2 else -38, 0))

    def orbitas(vel, comp):
        B = {}
        for i, (ang, z) in enumerate(luas):
            x, y = orbita(ang); t = f"query.anim_time*{vel}+{ang}"
            B[f"lua_{i}"] = {"position": [f"math.cos({t})*{r2(RX * .62)}+math.cos(query.anim_time*{3 * vel}+{3 * ang})*{r2(RX * .38)}+{r2(-x)}",
                                          f"math.sin({t})*{RY}-math.cos(query.anim_time*{2 * vel}+{2 * ang})*1.5+{r2(4.5 - y)}", 0],
                             "scale": [molang(.06, 360 / comp * 4, i * 60, 1)] * 3}
        return B

    estr = lambda f: {n: {"position": [molang(.4, f, i * 73), molang(.5, f, i * 41), 0],
                          "scale": [molang(.35, f * 2, i * 97, 1)] * 3} for i, n in enumerate(soltas)}
    parada = {"corpo": {"position": [0, molang(.45, 90), 0], "rotation": [molang(1.2, 90, 60), 0, molang(1.4, 45)]},
              "estribo_d": {"rotation": [molang(6, 135), 0, 0]}, "estribo_e": {"rotation": [molang(6, 135, 80), 0, 0]},
              **mechas_parada(nomes), **estr(180), **orbitas(45, 8.0)}
    voa = {"corpo": {"position": [0, molang(.25, 360), 0], "rotation": [molang(.8, 360, 90, 5), 0, molang(1.2, 180)]},
           "estribo_d": {"rotation": [molang(7, 540, 0, 26), 0, 0]}, "estribo_e": {"rotation": [molang(7, 540, 100, 26), 0, 0]},
           **mechas_voo(nomes, angulos, 6, 3.6, 1.14),
           **{n: {"position": [molang(.5, 720, i * 73), molang(.6, 540, i * 41), molang(1.6, 720, i * 60, 1.6)],
                  "scale": [molang(.4, 1080, i * 97, 1)] * 3} for i, n in enumerate(soltas)},
           **orbitas(180, 2.0)}
    golpe = derrubada({**chicote(["estribo_d", "estribo_e"] + nomes[::2], 22),
                       **{f"lua_{i}": {"position": {"0.0": [0, 0, 0], "0.15": [-1.6 if i % 2 else 1.6, 1.2, 1.4], "0.34": [.9, -.6, -.5], "0.6": [0, 0, 0]}}
                          for i in range(6)}})
    return m.pronto({"parada": laco(8.0, parada), "voa": laco(2.0, voa), "derruba": golpe})


def rastro():
    return {"cores": ["#b48cff", "#6f8cff", "#e8eaff"], "tamanho": .11, "quantidade": 12, "vida": 1.2, "forma": "estrela", "brilha": True}
