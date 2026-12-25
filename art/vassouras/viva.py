"""Vassoura viva (vassoura_viva_1, opção 2, a da Floresta): galhada clara na frente, galho com musgo, sela de couro avermelhado
com musgo e cerdas de folhas de outono."""
import math
from comum import (Vassoura, acaso, bloco, chicote, derrubada, hexc, laco, mechas_parada, mechas_voo, molang, na_caixa, tom,
                   veio)

OSSO = veio("b4a27e", "c8b894", "d8caa8", "e8dcc0", semente=1, passo=4)
PONTA_OSSO = veio("d8caa8", "e8dcc0", "f4ecd6", semente=2)
CASCA = ("3e2a18", "52391f", "6a4a28")
MUSGO = ("4c5e22", "62782c", "7d9238")


def musgoso(semente, quanto=.45):
    """casca em veios com manchas grandes de musgo, mais no alto"""
    def p(f, q, u, v, W, H):
        cel = (math.floor((q[2] + q[0] * .5) / 1.7), math.floor((q[1] + q[0]) / 1.4))
        r = acaso("m", semente, *cel)
        lim = quanto + (.2 if f == "up" else -.3 if f == "down" else 0)
        if r < lim:
            c = hexc(MUSGO[int(acaso("g", semente, u // 2, v // 2, *cel) * 3)])
        else:
            c = hexc(CASCA[int(acaso("c", semente, math.floor(q[2] / 3.2), math.floor(q[1] * 1.6 + q[0] * 1.6)) * 3)])
        if f == "up": c = tom(c, .12)
        if f == "down": return tom(c, -.34)
        return tom(c, -.36) if H >= 4 and v == H - 1 else c
    return p


def _anel(f, u, v, W, H):
    if f != "north": return hexc(CASCA[(u + v) // 3 % 2])
    d = min(u, v, W - 1 - u, H - 1 - v)
    return hexc("3e2a18" if d == 0 else "a8865a" if d == 1 else "8a6a42" if d == 2 else "b89a6c")


def couro(a="8a3e22", semente=0, musgo=False):
    """couro avermelhado com costura clara e moldura; `musgo` = franja verde caindo das bordas"""
    c = hexc(a)

    def p(f, u, v, W, H):
        col = tom(c, .14) if f == "up" else tom(c, -.3) if f == "down" else c
        if W > 3 and H > 3:
            if u in (0, W - 1) or v == H - 1: col = tom(c, -.48)
            elif (u in (1, W - 2) and v % 3 == 1) or (v == H - 2 and u % 3 == 1): col = hexc("c8804a")
        if musgo and f not in ("down",):
            borda = (min(u, W - 1 - u) if f == "up" else v)
            if borda < 1 + 3 * acaso("s", semente, f, (u if f != "up" else v) // 2):
                return tom(hexc(MUSGO[int(acaso("g", semente, f, u // 2, v // 2) * 3)]), .1 if f == "up" else 0)
        return col
    return p


PALETAS = {"rubra": ("4e160c", "74220f", "9a3418", "c2521c"), "laranja": ("7a2c10", "ac4a18", "d2701e", "eca02c"),
           "ouro": ("7a4a12", "a87218", "d29c24", "f0c440")}


def folhas(paleta, semente):
    """folha serrilhada em quadrados de 2 tons, nervura escura no meio"""
    C = [hexc(c) for c in PALETAS[paleta]]

    def fn(f, t, s, u, v, W, H):
        fileira = math.floor(t * 7)
        largura = min(1.0, .35 + 1.9 * t) * (1.0 if t < .62 else max(.2, 1 - (t - .62) / .42))
        largura *= 1.0 if (fileira + (s > 0)) % 2 else .66                 # dentes
        if f in ("up", "down"):
            if abs(s) > largura + .04: return None
            i = 1 + int(acaso("f", semente, fileira, math.floor(s * 2.2)) * 2.6)
            if abs(s) < .2 and t < .75: i = 0
            if t < .12: i = 0
            c = C[min(3, i)]
            return tom(c, -.22) if f == "down" else c
        if t > .8 or acaso("l", semente, fileira) < .25: return None
        return C[1]
    return fn


def modelo():
    m = Vassoura()
    m.osso("cabo", pivo=(0, 6, 0))
    pts = [(0, 6.3, -15.6), (0, 6.2, -11.2), (.2, 5.1, -7.6), (0, 6.3, -3.8), (0, 5.8, 2.0), (0, 6.0, 7.4)]
    for i, (a, b) in enumerate(zip(pts, pts[1:])):
        g = (2.9, 2.6, 2.7, 2.55, 2.5)[i]
        m.barra("cabo", a, b, g, g - .12 * (i % 2), bloco("888888"), .9); m.pintar(musgoso(i))
    m.cx("cabo", (0, 6.3, -16.1), (3.4, 3.4, 1.8), _anel)                                  # corte com anéis
    for x, y, z, t in ((-.9, 7.7, -14.6, 1.3), (.9, 7.6, -11.8, 1.1), (1.0, 6.6, -6.0, 1.0), (-.8, 4.2, -8.4, .9)):
        m.cx("cabo", (x, y, z), (t, t * .8, t * 1.4), bloco("62782c"))
        m.pintar(lambda f, q, u, v, W, H: tom(hexc(MUSGO[(u + 2 * v) % 3]), .1 if f == "up" else -.15 if f != "north" else 0))

    # galhada: duas hastes abertas para os lados, o meio livre para quem monta
    for lado, nome in ((-1, "galho_d"), (1, "galho_e")):
        m.osso(nome, "cabo", (lado * .8, 7.0, -13.6))
        P = lambda x, y, z: (lado * (x if x < 2.5 else 2.5 + (x - 2.5) * 1.28), y, z)
        k = 1.7 * lado - .7                                             # uma haste à frente da outra, para abrir de lado também
        haste = [P(.7, 7.0, -13.6 - k), P(2.3, 9.4, -14.0 - k), P(4.3, 11.2, -13.9 - k), P(5.6, 13.6, -13.2 - k), P(5.6, 17.0, -13.6 - k)]
        m.cadeia(nome, haste, [1.8, 1.65, 1.45, 1.2], OSSO, sobra=.55)
        for a, b, g in ((haste[1], P(2.6, 11.6, -16.6 - k), 1.3), (P(2.6, 11.6, -16.6 - k), P(2.6, 14.4, -17.2 - k), 1.0),
                        (haste[2], P(6.4, 12.2, -16.0 - k), 1.15), (P(6.4, 12.2, -16.0 - k), P(6.8, 13.8, -16.8 - k), .85),
                        (haste[3], P(3.8, 15.8, -11.4 - k), 1.05), (haste[3], P(7.8, 15.4, -13.4 - k), .95)):
            m.barra(nome, a, b, g, g - .08, PONTA_OSSO, .4)

    # sela de couro com musgo
    m.osso("assento", pivo=(0, 7, 0))
    m.lim("assento", (-2.7, 4.9, -3.9), (2.7, 8.0, 3.6), couro("8a3e22", 1, True))
    for lado in (-1, 1):
        a, b = sorted((lado * 2.55, lado * 3.35))
        m.lim("assento", (a, 2.8, -3.0), (b, 7.6, 2.8), couro("7c3620", 2 + lado, True))
        c, d = sorted((lado * 3.25, lado * 3.75))
        m.lim("assento", (c, 3.9, -1.7), (d, 6.6, 1.5), couro("a04c28", 5 + lado))
    m.lim("assento", (-3.0, 4.4, -5.2), (3.0, 7.4, -3.7), couro("74301c", 8, True))
    m.lim("assento", (-1.0, 7.2, -5.0), (1.0, 8.5, -3.8), couro("9a4826", 9))
    m.lim("assento", (-3.0, 4.8, 3.4), (3.0, 9.8, 5.0), couro("8a3e22", 10))
    m.lim("assento", (-2.7, 9.6, 3.6), (2.7, 10.8, 5.4), couro("a85430", 11))

    # amarração de couro
    m.osso("cerdas", pivo=(0, 6, 7.5))
    m.lim("cerdas", (-2.3, 3.7, 6.0), (2.3, 8.3, 9.6), veio("5a3416", "6e421c", "845426", semente=4))
    for z, c in ((6.3, "9a5c2c"), (8.3, "7a4620")):
        m.lim("cerdas", (-2.75, 3.25, z), (2.75, 8.75, z + 1.0), couro(c, 12))

    # folhas: miolo cheio, sete mechas em cone e folhas soltas nas pontas
    eixo = (0, 6, 8.8)

    def folha(osso, ang, raio, comp, larg, abre, pal, sem, esp=.9):
        m.lamina(osso, eixo, ang, raio, comp, larg, esp, abre, lambda *a: None)
        c = m.caixas[-1]; fn = folhas(pal, sem)
        c["tinta"] = na_caixa(c, lambda f, q, u, v, W, H, fn=fn: fn(f, (q[2] - 8.8) / comp, q[0] / (larg / 2), u, v, W, H))

    n = m.osso("mecha_meio", "cerdas", eixo)
    m.lim(n, (-2.4, 3.6, 9.4), (2.4, 8.4, 14.4), bloco("888888"))
    m.pintar(lambda f, q, u, v, W, H: hexc(PALETAS[("rubra", "laranja", "ouro")[int(acaso("n", u // 2, v // 2) * 2.4)]][1 + (u // 2 + v // 2) % 2]))
    nomes, angulos = [], []
    for i, (a, comp, pal) in enumerate(((0, 8.6, "laranja"), (52, 7.4, "rubra"), (104, 9.0, "ouro"), (155, 7.0, "rubra"),
                                          (205, 8.0, "laranja"), (256, 8.8, "rubra"), (308, 7.6, "laranja"))):
        n = m.osso(f"mecha_{i}", "cerdas", eixo); nomes.append(n); angulos.append(a)
        folha(n, a, 2.3 - .11 * (i % 2), comp + .2, 4.8, 24 - 4 * (i % 2), pal, i)
        folha(n, a + 27, 1.7, comp - 2.4, 4.2, 37 - 5 * (i % 2), ("laranja", "rubra", "ouro", "rubra")[i % 4], 20 + i)
        folha(n, a + 13, .8, comp + .8, 3.4, 11, ("rubra", "laranja", "rubra", "ouro")[i % 4], 40 + i)
    soltas = []
    for i, (x, y, z, pal) in enumerate(((3.6, 10.6, 16.6, "ouro"), (-3.8, 8.2, 17.2, "laranja"), (2.6, 2.4, 17.0, "rubra"),
                                        (-1.4, 11.6, 16.2, "rubra"), (-2.8, 1.8, 15.6, "ouro"))):
        n = m.osso(f"folha_{i}", "cerdas", (x, y, z)); soltas.append(n)
        m.cx(n, (x, y, z), (1.9, .5, 2.4), bloco("888888"), (25 - 11 * i, 30 * (i - 2), 40 * i - 70))
        c = m.caixas[-1]; fn = folhas(pal, 60 + i)
        c["tinta"] = na_caixa(c, lambda f, q, u, v, W, H, fn=fn, x=x, z=z: fn(f, (q[2] - z + 1.2) / 2.4, (q[0] - x) / .95, u, v, W, H))

    solta = lambda f, a: {n: {"position": [molang(a * .7, f, i * 73), molang(a, f, i * 41), molang(a * .5, f, i * 29)],
                              "rotation": [molang(25, f, i * 59), molang(35, f, i * 83), 0]} for i, n in enumerate(soltas)}
    parada = {"corpo": {"position": [0, molang(.45, 90), 0], "rotation": [molang(1.2, 90, 60), 0, molang(1.6, 45)]},
              "galho_d": {"rotation": [0, 0, molang(1.2, 90)]}, "galho_e": {"rotation": [0, 0, molang(-1.2, 90, 40)]},
              **mechas_parada(nomes + ["mecha_meio"], 2.6), **solta(135, .5)}
    voa = {"corpo": {"position": [0, molang(.25, 360), 0], "rotation": [molang(.8, 360, 90, 5), 0, molang(1.1, 180)]},
           **mechas_voo(nomes, angulos, 6, 4.2, 1.13),
           "mecha_meio": {"scale": [.95, .95, molang(.04, 1440, 0, 1.1)]},
           **{n: {"position": [molang(.6, 720, i * 73), molang(.8, 540, i * 41), molang(2.0, 360, i * 72, 1.8)],
                  "rotation": [f"query.anim_time*{360 * (1 if i % 2 else -1)}", molang(40, 360, i * 83), 0]} for i, n in enumerate(soltas)}}
    return m.pronto({"parada": laco(8.0, parada), "voa": laco(2.0, voa), "derruba": derrubada(chicote(nomes + soltas, 20))})


def rastro():
    return {"cores": ["#e8781e", "#c23c18", "#f0b830"], "tamanho": .16, "quantidade": 7, "vida": 1.4, "forma": "folha", "brilha": False}
