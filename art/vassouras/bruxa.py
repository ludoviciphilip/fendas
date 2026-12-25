"""Vassoura da bruxa (vassoura_bruxa_1, opção 3): galho torto, assento de panos remendados, frascos verde e violeta,
maço de ervas e palha grossa amarrada com corda."""
import math
from comum import (Vassoura, acaso, bloco, chicote, cordas, derrubada, hexc, laco, luzente, mechas_parada, mechas_voo, molang,
                   tom, veio)

GALHO = veio("4a3b2c", "5e4c39", "705c46", "887258", semente=1)
TOCO = veio("5e4c39", "78644b", "9a8264", semente=2)
CORDA = cordas("cfae74", "8a6c42")
FIO = bloco("8a6c42", False)
MAD_SELA = veio("4d5a52", "62756d", "7c9488", semente=5, passo=3)


def _anel(f, u, v, W, H):
    if f != "north": return TOCO(f, u, v, W, H)
    d = min(u, v, W - 1 - u, H - 1 - v)
    return hexc("4a3b2c" if d == 0 else "a88e68" if d == 1 else "7a6448")


def remendo(semente):
    """retalhos verde-azulados e bege, com costura escura"""
    cores = ("5f8f8a", "cbb692", "42706c", "d8c6a0", "7fb0a4", "a98f66")

    def p(f, q, u, v, W, H):
        a, b = (q[2] + 4.5 + .35 * q[1], q[1] * 1.3 + q[0] * .6)
        i, j = math.floor(a / 2.7), math.floor(b / 2.6)
        c = hexc(cores[(i * 2 + j * 3 + semente) % len(cores)])
        ra, rb = a / 2.7 - i, b / 2.6 - j
        if ra < .17 or rb < .15: c = tom(c, -.42) if (u + v) % 2 else tom(c, -.18)
        if f == "up": return tom(c, .12)
        if f == "down": return tom(c, -.3)
        return c
    return p


def franjado(pintura, chao, semente):
    """barra esfarrapada: dentes de alturas diferentes"""
    def p(f, q, u, v, W, H):
        corte = chao + 1.6 * acaso("f", semente, math.floor(q[2] / 1.1))
        if f == "down" or (f != "up" and q[1] < corte): return None
        c = pintura(f, q, u, v, W, H)
        return tom(c, -.3) if q[1] < corte + .55 and f != "up" else c
    return p


def palha(semente, base_=True):
    """feixe de palha: fios claros e escuros ao longo, ponta em dentes"""
    cores = [hexc(c) for c in ("8a6c3e", "a98a52", "c4a566", "dcc182")]

    def fn(f, t, s, u, v, W, H):
        lado = f in ("east", "west")
        col = u if f in ("up", "down", "north", "south") else v
        compr = v if f in ("up", "down") else u
        if f == "north": return tom(cores[0], -.25)
        if f == "south": return cores[1 + int(acaso("s", semente, u) * 2)]
        # dentes na ponta
        d = acaso("d", semente, f, col)
        if t > 1 - .26 * d: return None
        if base_ and abs(s) > .8 and t > .72 and f in ("up", "down"): return None
        i = int(acaso("p", semente, col, lado) * 4)
        if acaso("q", semente, col, compr // 4) > .78: i = min(3, i + 1)
        c = cores[i]
        if t < .14: c = tom(c, -.25)
        elif t > .86: c = tom(c, .12)
        return tom(c, .08) if f == "up" else tom(c, -.28) if f == "down" else c
    return fn


def modelo():
    m = Vassoura()
    m.osso("cabo", pivo=(0, 6, 0))
    # galho torto: a ponta da frente sobe e o meio afunda sob o assento
    pts = [(0, 7.7, -16.2), (-.2, 7.9, -12.4), (.2, 6.6, -10.4), (.1, 8.0, -7.8), (-.1, 5.9, -5.0), (0, 5.6, -.5), (0, 5.8, 3.5), (0, 6.0, 7.6)]
    m.cadeia("cabo", pts, [2.5, 2.3, 2.5, 2.35, 2.45, 2.25, 2.4], GALHO, sobra=.9)
    m.cx("cabo", (0, 7.65, -16.9), (2.8, 2.8, 1.5), _anel)                                     # ponta serrada
    m.barra("cabo", (.6, 8.2, -9.2), (2.3, 10.0, -8.2), 1.0, .9, TOCO, .2)                     # nó quebrado
    m.barra("cabo", (-.6, 6.4, -11), (-2.0, 5.6, -10.0), .9, .8, TOCO, .2)
    for z, y in ((-14.6, 7.8), (-12.0, 7.6), (-8.2, 7.7)):
        m.cx("cabo", (0, y, z), (3.0, 3.0, .8), CORDA)
    m.cadeia("cabo", [(1.6, 6.6, -12.0), (1.75, 5.4, -11.0), (1.7, 5.2, -9.6), (1.6, 6.6, -8.3)], .55, CORDA, sobra=.2)

    # frascos pendurados (verde atrás, violeta na frente)
    for nome, x, z, ytopo, tam, cores in (("frasco_verde", -1.2, -15.2, 6.4, 2.6, ("1f5a3a", "54c878", "c8ffd2")),
                                          ("frasco_violeta", 1.35, -12.4, 6.3, 2.5, ("3a1c6a", "9a4ae0", "e6baff"))):
        curto = 0 if nome == "frasco_verde" else .6
        m.osso(nome, pivo=(x, ytopo, z))
        topo = 4.4 - curto
        m.lim(nome, (x - .25, topo, z - .25), (x + .25, ytopo, z + .25), FIO)
        m.lim(nome, (x - .6, topo - .7, z - .6), (x + .6, topo + .1, z + .6), bloco("8a5634"))          # rolha
        m.lim(nome, (x - .85, topo - 1.25, z - .85), (x + .85, topo - .6, z + .85), bloco("c8e4e0", False))  # gargalo de vidro
        m.lim(nome, (x - tam / 2, topo - 1.15 - tam, z - tam / 2), (x + tam / 2, topo - 1.15, z + tam / 2), luzente(*cores))

    # maço de ervas
    m.osso("ervas", pivo=(0, 6.4, -8.10))
    m.lim("ervas", (-.25, 4.5, -8.35), (.25, 6.5, -7.85), FIO)
    m.lim("ervas", (-.8, 3.7, -8.90), (.8, 4.6, -7.30), CORDA)
    hastes = (((0, 4.0, -8.10), (.1, .7, -7.90), "55752f"), ((-.4, 4.0, -8.40), (-1.6, 1.4, -10.00), "6c8c3c"),
              ((.4, 4.0, -7.80), (1.5, 1.6, -6.00), "476428"), ((.3, 4.0, -8.40), (1.8, 2.4, -9.70), "7c9a48"),
              ((-.3, 4.0, -7.80), (-1.6, 2.2, -6.20), "5f8034"))
    for i, (a, b, c) in enumerate(hastes):
        m.barra("ervas", a, b, .85, .8, veio(c, tom_hex(c, .18), semente=i), .2)
        cor = "8f6cb0" if i % 2 == 0 else "b296c8"
        m.cx("ervas", (b[0], b[1] - .3, b[2]), (1.05, 1.15, 1.05), bloco(cor), (10 * i, 25 * i, 0))
    m.cx("ervas", (0, 5.0, -8.10), (1.5, .9, 1.3), veio("55752f", "7c9a48", semente=8))

    # assento de retalhos com dois santantônios de madeira
    m.osso("assento", pivo=(0, 7, 0))
    m.lim("assento", (-2.7, 6.3, -3.7), (2.7, 8.0, 3.5), bloco("888888")); m.pintar(remendo(0))
    for i, lado in enumerate((-1, 1)):
        a, b = sorted((lado * 2.55, lado * 3.25))
        m.lim("assento", (a, 2.1, -3.3 + .2 * i), (b, 7.7, 2.9 + .2 * i), bloco("888888")); m.pintar(franjado(remendo(1 + i * 2), 2.2, i))
        m.lim("assento", (a + .35 * lado, 3.6, -1.4), (b + .35 * lado, 6.4, 1.2), bloco("888888")); m.pintar(franjado(remendo(3 + i), 3.6, 7 + i))
    m.lim("assento", (-2.9, 4.4, -5.1), (2.9, 7.3, -3.6), MAD_SELA)                              # frente baixa: as pernas passam por cima
    m.lim("assento", (-1.0, 7.2, -4.9), (1.0, 8.4, -3.8), MAD_SELA)
    m.lim("assento", (-3.2, 4.8, 3.3), (3.2, 9.8, 4.9), MAD_SELA)
    m.lim("assento", (-2.4, 9.7, 3.5), (2.4, 10.8, 5.2), MAD_SELA)

    # amarração da palha
    m.osso("cerdas", pivo=(0, 6, 7.5))
    m.lim("cerdas", (-1.8, 4.2, 6.2), (1.8, 7.8, 10.6), bloco("888888")); m.pintar(lambda f, q, u, v, W, H: palha(9, False)(f, .3, 0, u, v, W, H))
    for z in (7.0, 8.7):
        m.lim("cerdas", (-2.25, 3.75, z), (2.25, 8.25, z + .8), CORDA)

    # oito mechas em cone: estreitas na corda, abertas na ponta, três comprimentos
    eixo = (0, 6, 8.4)
    nomes, angulos = [], []
    comps = (9.6, 8.0, 10.0, 7.4, 8.8, 9.8, 7.8, 8.6)
    for i in range(8):
        a = i * 45
        n = m.osso(f"mecha_{i}", "cerdas", eixo); nomes.append(n); angulos.append(a)
        m.lamina(n, eixo, a, 1.55 - .12 * (i % 2), comps[i], 3.1 - .25 * (i % 2), 1.3, 17 - 3 * (i % 2), palha(20 + i))
        m.lamina(n, eixo, a + 21, 1.0, comps[(i + 3) % 8] + .4, 2.0, 1.0, 10, palha(40 + i))
    n = m.osso("mecha_meio", "cerdas", eixo)
    m.lim(n, (-2.0, 4.0, 11.4), (2.0, 8.0, 15.6), bloco("888888"))
    m.pintar(lambda f, q, u, v, W, H: hexc(("6a5030", "8a6c3e", "a98a52")[int(acaso("m", u, v // 2) * 3)]))
    # dois fios soltos caídos
    m.barra(nomes[4], (.8, 2.4, 11.5), (1.4, .4, 15.6), .65, .55, veio("a98a52", "c4a566", semente=3), .2)
    m.barra(nomes[0], (-.6, 9.6, 12.0), (-1.3, 12.0, 15.6), .65, .55, veio("c4a566", "dcc182", semente=4), .2)

    pecas = ["frasco_verde", "frasco_violeta", "ervas"]
    parada = {"corpo": {"position": [0, molang(.45, 90), 0], "rotation": [molang(1.4, 90, 60), 0, molang(1.8, 45)]},
              "frasco_verde": {"rotation": [molang(8, 180), 0, molang(6, 135, 40)]},
              "frasco_violeta": {"rotation": [molang(9, 180, 110), 0, molang(5, 135, 200)]},
              "ervas": {"rotation": [molang(5, 135, 70), 0, molang(4, 90, 10)]},
              **mechas_parada(nomes)}
    voa = {"corpo": {"position": [0, molang(.25, 360), 0], "rotation": [molang(.8, 360, 90, 5), 0, molang(1.2, 180)]},
           "frasco_verde": {"rotation": [molang(9, 540, 0, 32), 0, molang(6, 360)]},
           "frasco_violeta": {"rotation": [molang(10, 540, 120, 36), 0, molang(6, 360, 150)]},
           "ervas": {"rotation": [molang(6, 720, 40, 40), 0, molang(3, 360)]},
           **mechas_voo(nomes, angulos, 6, 4.0, 1.13)}
    return m.pronto({"parada": laco(8.0, parada), "voa": laco(2.0, voa), "derruba": derrubada(chicote(pecas + nomes[::2], 22))})


def tom_hex(h, f):
    return "%02x%02x%02x" % tom(hexc(h), f)


def rastro():
    return {"cores": ["#9ff5dc", "#5fd2b8", "#d8fff2"], "tamanho": .09, "quantidade": 10, "vida": .9, "forma": "faisca", "brilha": True}
