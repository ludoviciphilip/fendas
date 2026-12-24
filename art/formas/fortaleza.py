"""8. Fortaleza: o Forjado se fecha em placas e vira um bastião baixo e largo (27 px de largura, 22 de altura), com a fenda
dos olhos acesa entre as portas da frente e a tampa. O jogador inteiro sai de cena."""
from base import *
from pedra import *

ENTRA, SAI = .55, .5   # s


def monta(A):
    A.osso("t_root", None, (0, 0, 0))
    A.osso("t_base", "t_root", (0, 0, 0))
    A.par_osso("t_porta_r", "t_root", (-9, 3, -6.5))
    A.par_osso("t_lado_r", "t_root", (-10.5, 3, 0))
    A.osso("t_costas", "t_root", (0, 3, 6))
    A.osso("t_elmo", "t_root", (0, 18, 0))
    A.osso("t_olhos", "t_elmo", (0, 16, -6))

    A.box("t_base", (-9.5, 0, -6), (9.5, 3.6, 6.5), pedra(1, cor=JUNTA))
    A.par("t_base", (-12.6, 0, -9), (-7.6, 2.8, -3.6), pedra(2), [0, 24, 0])     # sapatas cravadas no chão
    A.par("t_base", (-12, 0, 4.2), (-7.8, 2.4, 8.8), pedra(3), [0, -24, 0])
    A.box("t_base", (-7.6, 3.4, -5), (7.6, 17.6, 4.6), pedra(4, cor=JUNTA, racha=False))     # o miolo: aparece na fenda
    # portas da frente: placa, barra de cima, cinta e meia moldura do coração
    A.par("t_porta_r", (-9.2, 2.6, -7.8), (-.15, 14.2, -5), pedra(5, veio=True))
    A.par("t_porta_r", (-9.6, 13, -8.4), (-.05, 15, -5), cobre(6))
    A.par("t_porta_r", (-9.4, 3.4, -8.2), (-6.8, 13, -7.6), cobre(7, patina=.2))
    A.par("t_porta_r", (-2.8, 6.6, -8.7), (-.1, 11.4, -7.8), nicho(8))
    A.box("t_porta_r", (-1.2, 7.8, -9.2), (0, 10.2, -8.6), cristal())
    A.box("t_porta_l", (0, 7.8, -9.2), (1.2, 10.2, -8.6), cristal())
    # flancos: torres de ombro, mais altas que as portas, com tampa de cobre inclinada
    A.par("t_lado_r", (-13, 2.6, -5.6), (-8.6, 15.6, 5.8), pedra(9, veio=True), [0, 0, -5])
    A.par("t_lado_r", (-14, 14.8, -6.2), (-7.6, 18.6, 6.4), cobre(10), [0, 0, -12])
    A.par("t_lado_r", (-13.6, 18, -3.4), (-9, 19.8, 3.6), pedra(11), [0, 0, -12])
    A.par("t_lado_r", (-12.4, 18.6, -1.6), (-9.6, 20.6, 2.4), musgo(12), [0, 0, -12])
    A.box("t_costas", (-9, 2.6, 4.8), (9, 16.6, 8), pedra(13, veio=True))
    A.box("t_costas", (-6.4, 6, 7.6), (6.4, 14, 9.4), cobre(14, patina=.22))
    # a tampa: elmo com aba, crista e a fenda acesa logo abaixo
    A.box("t_elmo", (-8, 17.4, -7.4), (8, 20.8, 6), pedra(15))
    A.box("t_elmo", (-8.6, 16.9, -8.6), (8.6, 18.4, -5.8), cobre(16))
    A.box("t_elmo", (-5.6, 20.6, -5), (5.6, 22.4, 4), pedra(17, veio=True))
    A.box("t_elmo", (-1.3, 18.2, -8.2), (1.3, 23.4, 4.6), cobre(18, patina=.15))
    A.par("t_olhos", (-6.6, 15.4, -6.2), (-2, 16.7, -5.2), cristal())
    A.box("t_olhos", (-.9, 15.2, -7), (.9, 17, -5.2), cobre(19, rebite=False))


# posição "aberta", na silhueta de uma pessoa: alta e estreita
ABERTA = {
    "t_porta_r": {"p": [1.5, 8, 1], "r": [0, 68, 0]}, "t_porta_l": {"p": [-1.5, 8, 1], "r": [0, -68, 0]},
    "t_lado_r": {"p": [4.5, 9, 0], "r": [0, 0, 24]}, "t_lado_l": {"p": [-4.5, 9, 0], "r": [0, 0, -24]},
    "t_costas": {"p": [0, 9, -2], "r": [-24, 0, 0]},
    "t_elmo": {"p": [0, 12, 0], "r": [-14, 0, 0]},
    "t_base": {"p": [0, 0, 0], "r": [0, 0, 0]},
}


def _mistura(n, c, f):
    return [round(v * f, 2) for v in ABERTA[n].get(c, [0, 0, 0])]


def clipes():
    # fecha de baixo para cima: flancos, portas, costas e por último a tampa bate
    ordem = {"t_lado_r": .24, "t_lado_l": .24, "t_porta_r": .31, "t_porta_l": .31, "t_costas": .28, "t_elmo": .40}
    entra = {}
    for n, t in ordem.items():
        k = {}
        for c in ("r", "p"):
            k[c] = {0: _mistura(n, c, 1), t - .14: _mistura(n, c, .9), t: _mistura(n, c, 0), t + .06: _mistura(n, c, .08), ENTRA: [0, 0, 0]}
        entra[n] = k
    entra["t_base"] = {"s": {0: [.55, 1, .7], .2: [1.08, 1, 1.05], .3: [1, 1, 1]}}
    entra["t_root"] = {"p": {0: [0, 0, 0], .40: [0, 0, 0], .44: [0, -.9, 0], ENTRA: [0, 0, 0]}}
    entra["t_olhos"] = {"s": {0: [0, 0, 0], .42: [0, 0, 0], .48: [1.4, 1.8, 1.2], ENTRA: [1, 1, 1]}}
    sai = {}
    for n, t in (("t_elmo", 0), ("t_porta_r", .06), ("t_porta_l", .06), ("t_costas", .1), ("t_lado_r", .12), ("t_lado_l", .12)):
        sai[n] = {c: {0: [0, 0, 0], t + .04: _mistura(n, c, -.06), t + .28: _mistura(n, c, 1.04), SAI: _mistura(n, c, 1)} for c in ("r", "p")}
    respira = clipe(3.0, {"t_elmo": {"p": onda(3.0, (0, .3, 0), 0, (0, .1, 0))},
                          "t_olhos": {"s": {0: [1, 1, 1], 1.4: [1, 1, 1], 1.5: [1, .25, 1], 1.6: [1, 1, 1], 3.0: [1, 1, 1]}}}, loop=True)
    # no jogador, quando ele volta a aparecer (a forma já sumiu)
    ergue = clipe(.4, {"root": {"p": {0: [0, -5, 0], .25: [0, .4, 0], .4: [0, 0, 0]}}, "body": {"r": {0: [26, 0, 0], .28: [-4, 0, 0], .4: [0, 0, 0]}},
                       "head": {"r": {0: [-18, 0, 0], .4: [0, 0, 0]}}, "rightArm": {"r": {0: [-30, 0, 18], .4: [0, 0, 0]}},
                       "leftArm": {"r": {0: [-30, 0, -18], .4: [0, 0, 0]}}})
    return {"laco": {"respira": respira}, "estado": {}, "golpe": {"entra": clipe(ENTRA, entra), "sai": clipe(SAI, sai), "ergue": ergue}}
