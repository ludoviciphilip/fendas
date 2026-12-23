#!/usr/bin/python3
"""Armas redondas, montadas em caixas 3D (0.13.23): Lança dos Ventos (L2), Maça da Aurora (M1 com sol) e a maça comum.
Medidas em pixels do desenho: y = altura a partir do punho, r = distância do eixo, z = para o lado, x = espessura.
Cada caixa diz a matéria de cada face; gen_armas.py (modelo3d) converte e pinta o atlas."""
import math
import numpy as np
from materiais import M, h, rampa
from machado import COURO, FERRO, MADEIRA

CLARA = h("7d756a 958d80 aca395 c2b9aa")
PRATA = h("6f7c82 8d9ba1 abb9be c6d2d5 e2eaeb")
SOMBRA = h("4f5a60 647177 7b898f 93a1a6")
MENTA = h("2f8a78 4db59c 7fdcc0 b9f7e2")
PANO = h("2c5f5c 3b7a75 4f968e 69b0a6")
MARFIM = h("a3977e bbae92 d0c5aa e4dbc5")
OUROV = h("7a5a22 a07a30 c49a42 e2bd62")
ESCURO = h("231f22 322d30 433d40 575053")
BRASA = h("d8681c f59a2e ffcc5a fff2b8")
NUCLEO = [h("2c333d 3b444f 4d5863 66727c 8b979f"), h("23272e 31373f 424a53 5a646d")]


def ruido(cs, forca=.3, veio=0):
    def f(y, x, rng):
        t = .5 + rng.choice([-forca, 0, 0, forca]) + (veio * math.sin(x * 2.3 + y * .13) if veio else 0)
        return rampa(cs, t)
    return f


def couro(y, x, rng): return rampa(COURO, .15 + .7 * (((y * 2 + x) // 3) % 3) / 2)


def caixa(y0, alto, z0, larg, x0, esp, mat, gira=0, **faces):
    """faces: frente/tras/lados/cima/baixo com outra matéria; dentro = face virada para o eixo"""
    return dict(y=y0, h=alto, z=z0, w=larg, x=x0, e=esp, mat=mat, gira=gira, faces=faces)


def meio(y0, alto, larg, mat, esp=None, **k):
    esp = larg if esp is None else esp
    return caixa(y0, alto, -larg / 2, larg, -esp / 2, esp, mat, **k)


def lanca_ventos():
    C = [meio(-34, 56, 3, "clara"), meio(-8, 16, 3.5, "couro"), meio(-9, 1.4, 4.2, "prata"), meio(8, 1.4, 4.2, "prata"), meio(21, 1.6, 4.2, "prata"),
         meio(-37, 4, 4.2, "prata"), meio(-39, 2, 2.6, "sombra"), meio(-36, 1.4, 4.5, "menta")]
    # pano rasgado: faixa e tiras que caem de um lado
    C += [meio(24, 3.4, 5.2, "pano"), caixa(18, 7, 1.6, 2.6, -1.4, .7, "pano"), caixa(12, 8, 2.8, 2.4, -1.2, .7, "pano"), caixa(8, 6, 4.4, 1.3, -1, .7, "pano"), caixa(14, 7, 1.2, 1.6, .7, .7, "pano")]
    # colar e asas da guarda
    C += [meio(22, 9, 3.4, "sombra"), meio(28, 3, 5, "sombra"), meio(31, 3, 6.4, "prata"), meio(33.4, 1.2, 7.4, "prata", 5)]
    for s in (-1, 1):
        lado = lambda y, a, z, w, e=2.2: caixa(y, a, z if s > 0 else -z - w, w, -e / 2, e, "prata")
        C += [lado(33, 1.8, 3.4, 4.4), lado(33.6, 1.5, 7.6, 3), lado(34.6, 1.5, 10.2, 1.4), lado(35.8, 1.5, 11.2, 1.2)]
    C += [meio(34, 3.4, 1.8, "menta"), meio(37, 1, 1, "menta")]
    # duas lâminas em hélice em volta do vazio; a primeira chega mais alto
    alt = np.array([0, 8, 17, 28, 36, 43, 48]); raio = np.array([3.4, 3.6, 7.2, 4.4, 4.6, 2.2, .4])
    passo = 1.0
    for k, fim in ((0, 48), (1, 43)):
        y = 0.
        while y < fim:
            r = float(np.interp(y, alt, raio)); a = 180 * (y - 8) / 20.5 + 90 + 180 * k
            fino = 1 - max(0, (y - fim + 14) / 14) * .55
            larg = 3.6 * fino
            esp = 1.7 * fino + .2
            C.append(caixa(35 + y, passo * 1.25, -larg / 2, larg, r - esp / 2, esp, "prata" if (int(y) + k) % 5 else "brilho", gira=a, dentro="menta" if 5 < y < 31 else "sombra", lados="sombra"))
            y += passo
    # cristal solto no vazio
    C += [meio(49, 7, 1.8, "menta"), meio(50.4, 4.2, 3.2, "menta")]
    return C


def abas(C, base, niveis, dentro, esp, fora, faixa, n=6, giro0=30):
    """n abas em volta do eixo. niveis: (meia altura até, raio)"""
    for i in range(n):
        ant = 0
        for m, r in niveis:
            for lo, hi in (((-m, m),) if ant == 0 else ((-m, -ant), (ant, m))):
                g = min(1.6, (r - dentro) * .4)
                C.append(caixa(base + lo, hi - lo, -esp / 2, esp, dentro + g, r - dentro - g, fora, gira=giro0 + i * 360 / n))
                C.append(caixa(base + lo, hi - lo, -esp / 2 - .15, esp + .3, dentro, g, faixa, gira=giro0 + i * 360 / n))
            ant = m


def maca_aurora():
    C = [meio(-9, 33, 4, "madeira"), meio(-7, 14, 4.4, "couro"), meio(7, 1.6, 5, "ourov"), meio(-9, 2, 5, "ourov"), meio(-13, 4, 6, "ourov"), meio(-14.4, 1.6, 4, "ourov"),
         meio(22, 6.5, 6.4, "escuro"), meio(24, 2.2, 8.2, "ourov", 2), meio(24, 2.2, 2, "ourov", 8.2), meio(28, 7, 4.2, "escuro"), meio(47, 5.5, 4.6, "escuro")]
    abas(C, 41, [(5.2, 11.6), (7.2, 9.6), (9, 7.6), (10.4, 6.8)], 4.4, 2.3, "marfim", "ourov")
    # gaiola de ferro atrás das abas e o amanhecer dentro dela
    for i in range(6): C += [caixa(41 + s - 2, 4, -1.4, 2.8, 2.4, 2.6, "escuro", gira=30 + i * 60) for s in (-7, 7)]
    C += [meio(35.5, 11, 3.8, "brasa"), meio(37.5, 7, 5, "brasa")]
    # sol pequeno no topo
    C += [meio(52, 1.6, 7, "sol", 2.4), meio(53.6, 2, 6, "sol", 2), meio(55.6, 1.4, 3.6, "sol", 2), meio(57.6, 3, 1.1, "sol", 1.2)]
    for s in (-1, 1):
        for y, z in ((56.4, 3.2), (57.6, 4.4)): C.append(caixa(y, 1.2, z if s > 0 else -z - 1.2, 1.2, -.6, 1.2, "sol"))
        C.append(caixa(52.8, 1.1, 3.8 if s > 0 else -6.6, 2.8, -.6, 1.2, "sol"))
    return C


def maca():
    C = [meio(-9, 36, 3.8, "madeira"), meio(-7, 14, 4.2, "couro"), meio(7, 1.4, 4.8, "guarda"), meio(-9, 1.6, 4.8, "guarda"), meio(-12.6, 3.8, 5.6, "guarda"), meio(-13.8, 1.4, 3.6, "guarda"),
         meio(22, 4, 5.4, "guarda"), meio(26, 15, 4.4, "guarda"), meio(41, 2, 5, "lamina"), meio(43, 2, 3, "lamina"), meio(45, 1.6, 1.4, "lamina")]
    abas(C, 33.5, [(3, 8.2), (5, 6.8), (6.8, 5)], 2, 1.7, "lamina", "guarda", giro0=0)
    return C


ESPECIAIS = {"clara": ruido(CLARA, .15, .35), "madeira": ruido(MADEIRA, .1, .35), "couro": couro, "prata": ruido(PRATA, .22), "brilho": ruido(PRATA[2:], .3), "sombra": ruido(SOMBRA, .25),
             "menta": ruido(MENTA, .35), "pano": ruido(PANO, .35, .25), "marfim": ruido(MARFIM, .3), "ourov": ruido(OUROV, .3), "escuro": ruido(ESCURO, .3), "brasa": ruido(BRASA, .4), "sol": ruido(OUROV[1:] + BRASA[2:3], .3)}
LUZ = {"menta", "brasa"}


def do_material(nome):
    lam, gua = (FERRO[0], h("4a4c50 5f6266 76797d 8f9396")) if nome == "ferro" else NUCLEO if nome == "nucleo" else M[nome]
    return {**ESPECIAIS, "lamina": ruido(lam, .24), "guarda": ruido(gua, .24)}
