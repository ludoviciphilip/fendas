"""Vassoura do vento (vassoura_vento_1, opção 2): o cabo é uma ave de rapina esculpida, com bico cinza e olho âmbar,
asas de madeira dos lados, garras embaixo e um leque de penas marrons atrás."""
import math
from comum import (Vassoura, acaso, bloco, chicote, derrubada, hexc, laco, mechas_parada, mechas_voo, molang, na_caixa, tom,
                   veio)

VINCO = hexc("1e130c")
MADEIRA = veio("4a3122", "5c3f2c", "6b4a34", "7c5a40", semente=3)
CLARA = veio("6b4a34", "7c5a40", "8e6a4a", "9c7a58", semente=7, passo=3)
ESCURA = veio("34221a", "432c20", "543828", semente=9)
BICO = veio("7a746e", "948e86", "aca69c", semente=2, passo=3)
PONTA_BICO = veio("4a4642", "5c5752", semente=4)


def talhado(a="6b4a34", semente=0):
    """peça esculpida: moldura escura em volta, veios dentro"""
    c = hexc(a)

    def p(f, u, v, W, H):
        if W > 2 and H > 2 and (u in (0, W - 1) or v in (0, H - 1)): return tom(c, -.55)
        r = acaso("t", semente, f, W, H, v // 2 if W >= H else u // 2, (u if W >= H else v) // 5)
        col = tom(c, .12) if r > .7 else tom(c, -.14) if r < .3 else c
        return tom(col, .14) if f == "up" else tom(col, -.3) if f == "down" else col
    return p


def olho(f, u, v, W, H):
    """olho âmbar pequeno, com pupila e pálpebra escura"""
    if v == 0 or v == H - 1: return VINCO
    if u == W // 2: return hexc("140c06")
    return (hexc("ffc040" if u < W // 2 else "e08a18"), True)


def pena(semente, clara=False):
    """pena larga: raque clara no meio, barbas em dois tons, borda escura e ponta recortada"""
    tons = ("5a3e2c", "6c4c36", "7e5c42") if clara else ("3e2a20", "4e3628", "614434")
    a, b, c = (hexc(t) for t in tons)

    def fn(f, t, s, u, v, W, H):
        largura = min(1.0, .5 + 1.6 * t) * (1.0 if t < .72 else max(.42, 1 - (t - .72) / .34))
        if f in ("up", "down"):
            if abs(s) > largura + .06: return None
            if abs(s) > largura - .34 and t > .08: col = tom(a, -.4)
            elif abs(s) < .26 and t < .86: col = hexc("a07a58" if clara else "8a684a")
            else: col = c if int(t * 9 - abs(s) * 2.2 + semente) % 3 == 0 else b
            return tom(col, -.2) if f == "down" else col
        if t > .74: return None
        return tom(b, -.2)
    return fn


SOBE = 6          # o leque inteiro arrebitado, como no concept


def modelo():
    m = Vassoura()
    m.osso("cabo", pivo=(0, 6, 0))
    # pescoço com duas dobras, descendo para a cabeça
    pts = [(0, 4.3, -11.2), (0, 4.6, -8.8), (0, 6.3, -6.4), (0, 5.8, -2.0), (0, 5.8, 3.0), (0, 6.0, 7.2)]
    m.cadeia("cabo", pts, [2.2, 2.0, 2.6, 2.5, 2.4], MADEIRA, sobra=.9)
    m.barra("cabo", (0, 5.6, -10.8), (0, 5.8, -8.6), 1.3, 1.0, CLARA, .4)                 # penugem do pescoço

    # cabeça: comprida e chata, abaixo da sela, com o bico à frente
    m.osso("cabeca", "cabo", (0, 4.4, -10.8))
    m.lim("cabeca", (-2.25, 2.7, -14.8), (2.25, 6.2, -10.8), talhado("77543a", 1))
    m.lim("cabeca", (-1.8, 5.9, -14.4), (1.8, 6.9, -11.4), talhado("8a6444", 2))         # testa
    for x in (-1, 1):
        a, b = sorted((x * 1.6, x * 2.65))
        m.lim("cabeca", (a, 5.5, -15.0), (b, 6.3, -12.5), MADEIRA)                         # sobrancelha
        c, d = sorted((x * 2.2, x * 2.45))
        m.lim("cabeca", (c, 3.8, -14.2), (d, 5.3, -12.7), olho)
        e, f_ = sorted((x * 1.5, x * 2.55))
        m.lim("cabeca", (e, 2.3, -12.4), (f_, 4.0, -10.2), CLARA)                         # tufo da bochecha
    m.lim("cabeca", (-1.4, 3.1, -16.9), (1.4, 5.0, -14.7), BICO)
    m.lim("cabeca", (-1.05, 4.85, -16.3), (1.05, 5.5, -14.75), BICO)
    m.lim("cabeca", (-.95, 1.7, -17.6), (.95, 4.2, -16.6), BICO)                          # gancho
    m.lim("cabeca", (-.65, 1.0, -17.2), (.65, 1.8, -16.4), PONTA_BICO)
    m.lim("cabeca", (-.9, 1.9, -16.1), (.9, 2.8, -14.3), PONTA_BICO)                      # mandíbula
    # topete: três penas viradas para trás
    for x, y, z, comp, sobe in ((0, 6.5, -12.9, 3.4, 24), (-1.6, 5.9, -12.4, 3.4, 14), (1.6, 5.9, -12.4, 3.4, 14)):
        m.cx("cabeca", (x, y, z + comp / 2), (1.5, .9, comp), CLARA, (sobe, -x * 7, 0), (x, y, z))

    # sela talhada
    m.osso("assento", pivo=(0, 7, 0))
    m.lim("assento", (-2.6, 5.6, -3.8), (2.6, 8.0, 3.6), talhado("80593c", 5))
    m.lim("assento", (-3.2, 3.9, -5.2), (3.2, 7.5, -3.7), talhado("75523a", 6))
    m.lim("assento", (-1.0, 7.4, -5.0), (1.0, 8.5, -3.8), talhado("8a6444", 7))
    for x in (-1, 1):
        a, b = sorted((x * 2.45, x * 3.1))
        m.lim("assento", (a, 4.8, -3.0), (b, 7.6, 3.0), talhado("5a3d2b", 8))
    m.lim("assento", (-2.9, 5.0, 3.3), (2.9, 9.6, 4.9), talhado("75523a", 9))
    m.lim("assento", (-2.3, 9.4, 3.9), (2.3, 11.4, 5.4), talhado("8a6444", 10))

    # asas: borda de ataque em dois ossos e penas em escada varridas para trás
    for lado, nome in ((-1, "asa_d"), (1, "asa_e")):
        m.osso(nome, pivo=(lado * 2.6, 5.0, -.5))
        P = lambda x, y, z: (lado * x, y, z)
        m.barra(nome, P(2.3, 4.8, -2.4), P(6.6, 6.0, -.9), 1.4, 1.35, CLARA, .5)
        m.barra(nome, P(6.4, 6.0, -1.0), P(10.6, 7.0, 2.0), 1.2, 1.1, CLARA, .4)
        penas = ((3.5, -1.6, 6.2, 2.0, 2), (5.3, -1.0, 7.4, 2.0, 10), (7.1, -.3, 7.2, 1.9, 22), (8.8, .6, 6.6, 1.8, 34), (10.2, 1.8, 5.2, 1.5, 48))
        for i, (x, z, comp, larg, ang) in enumerate(penas):
            y = (4.4, 4.9, 5.4, 5.9, 6.4)[i] + .14 * (i % 2)
            m.cx(nome, (lado * x, y, z + comp / 2), (larg + .1, .7, comp), bloco("888888"), (0, -lado * ang, 0), (lado * x, y, z))
            c = m.caixas[-1]
            fn = pena(i, i % 2 == 0)
            c["tinta"] = na_caixa(c, lambda f, q, u, v, W, H, c=c, fn=fn, x=x, z=z, comp=comp, larg=larg, lado=lado:
                                  fn(f, (q[2] - z) / comp, (q[0] - lado * x) / ((larg + .1) / 2), u, v, W, H))

    # garras: coxa, canela e três dedos
    for lado, nome in ((-1, "garra_d"), (1, "garra_e")):
        m.osso(nome, pivo=(lado * 1.4, 5.0, -4.4))
        P = lambda x, y, z: (lado * x, y, z)
        m.barra(nome, P(1.3, 5.0, -4.3), P(2.7, 2.7, -3.4), 1.5, 1.5, MADEIRA, .4)
        m.barra(nome, P(2.7, 2.8, -3.4), P(3.0, .9, -5.0), 1.0, 1.0, CLARA, .4)
        for dx, dz in ((-.9, -2.0), (.5, -2.2), (.2, 1.3)):
            m.barra(nome, P(3.0, .9, -5.0), P(3.0 + dx, .35, -5.0 + dz), .75, .7, ESCURA, .25)

    # amarração
    m.osso("cerdas", pivo=(0, 6, 7.5))
    m.lim("cerdas", (-2.2, 3.8, 6.0), (2.2, 8.2, 9.4), talhado("5a3d2b", 11))
    for z, t in ((5.9, "8a6444"), (8.0, "75523a")):
        m.lim("cerdas", (-2.6, 3.4, z), (2.6, 8.6, z + 1.1), talhado(t, 12))

    # cauda: leque de penas largas em três andares, cada ponta num comprimento
    eixo = (0, 6, 8.8)
    nomes, angulos = [], []
    #        ângulo p/ o voo, sobe, abre p/ o lado, deita, altura, comprimento, largura, clara
    leque = ((0, ((25, 0, 0, 1.5, 9.2, 2.8, True), (15, -9, -16, 1.2, 10.0, 2.6, False))),
             (60, ((19, -18, -38, .7, 8.8, 2.8, False), (8, -27, -55, .1, 7.8, 2.6, True))),
             (115, ((3, -20, -24, -.4, 9.8, 3.0, True), (-9, -13, -12, -1.1, 8.0, 2.6, False))),
             (180, ((10, 0, 0, .2, 10.4, 2.6, False), (-7, 2, 0, -1.0, 8.6, 2.8, True))),
             (245, ((3, 20, 24, -.45, 9.6, 3.0, True), (-9, 13, 12, -1.15, 8.2, 2.6, False))),
             (300, ((19, 18, 38, .75, 8.6, 2.8, False), (8, 27, 55, .15, 7.6, 2.6, True))),
             (30, ((25, 9, 16, 1.25, 9.6, 2.6, False),)))
    for i, (ang, penas_) in enumerate(leque):
        n = m.osso(f"mecha_{i}", "cerdas", eixo); nomes.append(n); angulos.append(ang)
        for k, (sobe, lado_, deita, alt, c_, larg, clara) in enumerate(penas_):
            x = -lado_ * .03
            m.cx(n, (x, 6 + alt, 8.8 + c_ / 2), (larg, .7, c_), bloco("888888"), (sobe + SOBE, lado_, deita), (x, 6 + alt, 8.8))
            c = m.caixas[-1]; fn = pena(i * 3 + k, clara)
            c["tinta"] = na_caixa(c, lambda f, q, u, v, W, H, fn=fn, c_=c_, larg=larg, x=x: fn(f, (q[2] - 8.8) / c_, (q[0] - x) / (larg / 2), u, v, W, H))

    pecas = ["garra_d", "garra_e"]
    asa = lambda amp, freq, base_=0: {"asa_d": {"rotation": [0, 0, molang(amp, freq, 0, base_)]},
                                      "asa_e": {"rotation": [0, 0, molang(-amp, freq, 0, -base_)]}}
    parada = {"corpo": {"position": [0, molang(.45, 90), 0], "rotation": [molang(1.2, 90, 60), 0, molang(1.6, 45)]},
              "cabeca": {"rotation": [molang(3, 90, 30), molang(9, 45), 0]},
              "garra_d": {"rotation": [molang(4, 90), 0, 0]}, "garra_e": {"rotation": [molang(4, 90, 70), 0, 0]},
              **asa(5, 135), **mechas_parada(nomes, 1.8)}
    voa = {"corpo": {"position": [0, molang(.3, 360), 0], "rotation": [molang(.8, 360, 90, 5), 0, molang(1.0, 180)]},
           "cabeca": {"rotation": [molang(1.5, 360, 140, -4), 0, 0]},
           "garra_d": {"rotation": [molang(4, 360, 0, 42), 0, 0]}, "garra_e": {"rotation": [molang(4, 360, 60, 42), 0, 0]},
           **asa(13, 360, 2), **mechas_voo(nomes, angulos, 5, 3.2, 1.11)}
    golpe = derrubada({**chicote(pecas + nomes, 18),
                       "cabeca": {"rotation": {"0.0": [0, 0, 0], "0.12": [-14, -28, 0], "0.3": [10, 20, 0], "0.6": [0, 0, 0]}},
                       "asa_d": {"rotation": {"0.0": [0, 0, 0], "0.14": [0, 0, 42], "0.3": [0, 0, -24], "0.45": [0, 0, 14], "0.6": [0, 0, 0]}},
                       "asa_e": {"rotation": {"0.0": [0, 0, 0], "0.14": [0, 0, 18], "0.3": [0, 0, -44], "0.45": [0, 0, -8], "0.6": [0, 0, 0]}}})
    return m.pronto({"parada": laco(8.0, parada), "voa": laco(2.0, voa), "derruba": golpe})


def rastro():
    return {"cores": ["#f4f6f8", "#c8d0d8", "#8a94a0"], "tamanho": .14, "quantidade": 9, "vida": .6, "forma": "risco", "brilha": False}
