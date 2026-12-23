#!/usr/bin/python3
"""Arcos e armas de fogo (0.13.30), em caixas 3D como redondas.py.
y = ao longo da arma, a partir do punho; z- = para onde a flecha sai (arco) ou a barriga da coronha (arma de fogo); x = espessura."""
import math
from machado import COURO
from materiais import h
from redondas import ESPECIAIS, LUZ, caixa, meio, ruido

ESPECIAIS.update({
    "cobre": ruido(h("6e3522 954a2c bd6a3e df9561"), .3), "patina": ruido(h("2f6158 43857a 63a898 8cc7b4"), .35), "teixo": ruido(h("4a2c1a 6b4226 8a5a34 a87647"), .1, .4),
    "noz": ruido(h("33201a 4b3024 654331 7f5940"), .1, .4), "aco": ruido(h("4b5257 677077 88939a adb8be"), .2), "corda": ruido(h("b9ad93 d8cdb4 efe6d0"), .2),
    "pluma": ruido(h("a9b3b8 cfd7da f1f5f5"), .3), "raio": ruido(h("ffd84a fff08a fffbd8"), .4),
})
LUZ.add("raio")


def osso(nome, *cs):
    for c in cs: c["osso"] = nome
    return list(cs)


def arco(H, B, recurva, mad, grosso=3.0, metal="guarda"):
    """membros em degraus: o punho é o ponto mais à frente e as pontas voltam para o arqueiro"""
    def tras(y):
        t = max(0, (abs(y) - 4) / (H - 4))
        return B * t ** 1.5 - recurva * max(0, (t - .72) / .28) ** 1.6
    C = [meio(-4.5, 9, 3.4, "couro", 3.0), meio(-5.4, 1.2, 4.2, metal, 3.6), meio(4.2, 1.2, 4.2, metal, 3.6)]
    y = 5.0
    while y < H:
        t = (y - 4) / (H - 4); w = grosso * (1 - .5 * t); e = 2.4 * (1 - .4 * t)
        for s in (1, -1):
            z = tras(y + 1)
            C.append(caixa(y if s > 0 else -y - 2.05, 2.05, z - w / 2, w, -e / 2, e, mad if int(y) % 9 else metal))
        y += 2
    zt = tras(H) + .6
    for s in (1, -1): C.append(caixa(H if s > 0 else -H - 2, 2, zt - 1.2, 2, -.7, 1.4, metal))
    return C + cordas(H, zt), H, zt


def cordas(H, zt):
    """corda em duas metades e a flecha, em ossos próprios"""
    C = osso("corda_s", caixa(0, H, zt - .3, .6, -.3, .6, "corda")) + osso("corda_i", caixa(-H, H, zt - .3, .6, -.3, .6, "corda"))
    L = 27
    C += osso("flecha", caixa(-.45, .9, zt - L, L, 1.6, .9, "teixo"), caixa(-1, 2, zt - L - 2.4, 2.6, 1.05, 2, "aco"), caixa(-.5, 1, zt - L - 4, 1.8, 1.55, 1, "aco"),
              caixa(-1.4, 2.8, zt - 5, 4.4, 1.9, .3, "pluma"), caixa(-.15, .3, zt - 5, 4.4, .7, 2.8, "pluma"))
    return C


def arco_curto(): return arco(22, 7, 3.4, "noz", 3.0, "ourov")[0]
def arco_longo(): return arco(41, 10, 0, "teixo", 3.4, "couro")[0]
def arco_comum(): return arco(30, 9.5, 5, "madeira", 3.2, "guarda")[0]


CORDA = {"arco_curto": arco(22, 7, 3.4, "noz")[1:], "arco_longo": arco(41, 10, 0, "teixo")[1:], "arco_comum": arco(30, 9.5, 5, "madeira")[1:], "asa_osso": (42, 17)}


def coronha(mad, tras=26, cai=7):
    """punho e coronha que descem para o ombro"""
    C = [meio(-3, 9, 3, mad)]
    for i in range(tras // 3):
        t = i / (tras // 3)
        C.append(caixa(-6 - i * 3, 3.05, -2.2 - cai * t, 3.6 + 4.2 * t, -1.5, 3, mad))
    C.append(caixa(-6 - (tras // 3 - 1) * 3 - 1.4, 1.5, -2.4 - cai * .92, 8, -1.6, 3.2, "ourov"))
    return C


def gatilho(y=1): return [caixa(y, 6, -5.4, .8, -.5, 1, "ourov"), caixa(y, .8, -5.4, 3.2, -.5, 1, "ourov"), caixa(y + 5.4, .8, -5.4, 3.2, -.5, 1, "ourov"), caixa(y + 2.4, .9, -4.4, 2.2, -.4, .8, "aco")]


def fecho(y=4):
    """pederneira do lado direito: chapa, cão e pedra"""
    return [caixa(y, 9, -1.4, 2.8, 1.5, .8, "ourov"), caixa(y - .5, 1.6, .6, 3.4, 1.8, 1.2, "aco"), caixa(y - .5, 2.6, 3.2, 1.6, 1.8, 1.2, "aco"), caixa(y + 2, 1.4, 3.2, 1, 1.9, 1, "marfim"),
            caixa(y + 5, 1, 1, 3, 1.8, 1.2, "aco")]


def mosquete():
    C = coronha("noz") + gatilho() + fecho()
    C += [caixa(6, 47, -2.4, 2.8, -1.4, 2.8, "noz"), caixa(6, 62, .3, 2.6, -1.3, 2.6, "aco"), caixa(66.6, 1.8, .1, 3, -1.5, 3, "aco"), caixa(8, 56, -2.9, .8, -.4, .8, "teixo"), caixa(64.6, 1.2, 2.8, 1, -.3, .6, "ourov")]
    C += [caixa(y, 1.8, -2.7, 5.8, -1.7, 3.4, "ourov") for y in (16, 33, 50)]
    return C + [caixa(-2, 5, -1.6, 3.2, -1.7, 3.4, "couro")]


def bacamarte():
    C = coronha("teixo", 22, 7) + gatilho() + fecho()
    C += [caixa(6, 20, -2.6, 3, -1.6, 3.2, "teixo"), caixa(6, 26, .2, 3.2, -1.6, 3.2, "ourov")]
    for i, r in enumerate((3.8, 4.4, 5.2, 6.2, 7.4)): C.append(caixa(32 + i * 2, 2.05, 1.8 - r / 2, r, -r / 2, r, "ourov"))
    C += [caixa(41.9, .3, 1.8 - 2.6, 5.2, -2.6, 5.2, "escuro"), caixa(18, 1.8, -2.9, 6.6, -1.9, 3.8, "aco"), caixa(12, 7, -2.8, 3.2, -1.8, 3.6, "couro")]
    return C


def pistola():
    C = [caixa(-2, 6, -2.8, 4, -1.4, 2.8, "noz"), caixa(-4, 4, -6, 4.6, -1.4, 2.8, "noz"), caixa(-6, 4, -9.4, 4.6, -1.4, 2.8, "noz"), caixa(-7.4, 4.4, -12, 3.2, -1.7, 3.4, "ourov")] + gatilho(3) + fecho(3)
    C += [caixa(4, 16, -2.2, 2.6, -1.3, 2.6, "noz"), caixa(4, 24, .3, 2.4, -1.2, 2.4, "aco"), caixa(26.6, 1.6, .1, 2.8, -1.4, 2.8, "ourov"), caixa(14, 1.4, -2.5, 5.4, -1.6, 3.2, "ourov")]
    return C


def rifle_bobina():
    """Forjado: dois trilhos de ferro, bobinas de cobre e o arco elétrico preso entre elas"""
    C = [caixa(-3, 9, -2, 4, -1.5, 3, "escuro"), caixa(-22, 19, -4.6, 2.2, -1.2, 2.4, "aco"), caixa(-22, 19, .2, 1.8, -1.2, 2.4, "aco"), caixa(-25, 4, -8, 10.4, -1.7, 3.4, "cobre"), caixa(-14, 5, -3, 4, -1, 2, "patina")]
    C += gatilho() + [caixa(6, 10, -3.2, 7, -2.2, 4.4, "cobre"), caixa(8, 6, -1.6, 4, -2.5, 5, "raio"), caixa(15.6, 1.4, -3.6, 7.8, -2.6, 5.2, "aco")]
    C += [caixa(17, 45, -2.8, 1.7, -1, 2, "escuro"), caixa(17, 45, 2.2, 1.7, -1, 2, "escuro"), caixa(17, 43, .1, .9, -.45, .9, "raio")]
    for i in range(6): C += [caixa(20 + i * 7, 2.6, -3.7, 8.4, -2.3, 4.6, "cobre" if i % 3 else "patina"), caixa(20.7 + i * 7, 1.2, -4.1, 9.2, -.8, 1.6, "aco")]
    C += [caixa(61, 4, -3.6, 2.4, -1.4, 2.8, "aco"), caixa(61, 4, 2.4, 2.4, -1.4, 2.8, "aco"), caixa(10, 3, 3.8, 2.4, -.8, 1.6, "aco"), caixa(12, 7, 5.6, 1.8, -1, 2, "patina")]
    return C


def repetidor():
    """Forjado: seis canos em volta do eixo, caldeira de cobre e a brasa aparecendo pela grade"""
    C = [caixa(-3, 9, -2, 4, -1.5, 3, "escuro"), caixa(-18, 15, -4.8, 4.4, -1.4, 2.8, "noz"), caixa(-20, 2.4, -6.4, 8, -1.7, 3.4, "aco")] + gatilho()
    C += [meio(6, 15, 7, "cobre"), meio(7.4, 1.6, 8, "aco"), meio(18, 1.6, 8, "aco"), caixa(10, 6, -2, 4, -3.9, 7.8, "brasa"), caixa(11.4, .9, -2.2, 4.4, -4.1, 8.2, "escuro"), caixa(13.6, .9, -2.2, 4.4, -4.1, 8.2, "escuro")]
    C += [caixa(9, 3, 3.4, 3.2, -.9, 1.8, "patina"), caixa(11, 1.8, 5.6, 4.6, -.9, 1.8, "patina"), caixa(8, 5, 9.6, 1.4, -1.6, 3.2, "patina")]
    C += [caixa(19, 28, -1, 2, 1.7, 1.9, "aco", gira=i * 60) for i in range(6)] + [meio(19, 27, 2.6, "escuro")]
    C += [meio(y, 1.7, 7.8, "cobre") for y in (24, 43)] + [caixa(20, 9, -8.4, 4.6, -2.2, 4.4, "aco"), caixa(21, 7, -9.2, 1, -1.6, 3.2, "cobre")]
    return C
