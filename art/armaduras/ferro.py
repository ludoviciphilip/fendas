"""Ferro: soldado raso. Placas gastas com ferrugem, elmo de fenda em T e tabardo azul e vinho desbotado."""
from kit import *

F, FE, FC = "7f7d7b", "5f5e61", "989692"      # placa, placa escura, placa clara
R = "71503c"                                  # ferrugem
AZUL, VINHO, COURO, FORRO = "30303f", "5b3135", "4b3d33", "3a3734"
aco, aco2, aba = placa(F, R, .13), placa(FE, R, .16, 3), placa(FC, R, .08, 5)
forro, tira = pano(FORRO, 4), couro(COURO)

VISOR = ["................"] * 4 + ["cccccccccccccccc"] + ["ckkkkkkkkkkkkkkc"] * 4 + [".....ckkkkc....."] * 6 + ["......cccc......"]
TABARDO = ["rbbbbbbbbbbbbr", "rbbvbbbbbbvbbr", "rbbvvbbbbvvbbr", "rbbbvvbbvvbbbr", "rbvbbvvvvbbvbr", "rbvvbbvvbbvvbr", "rbbvvbbbbvvbbr", "rbbbvvbbvvbbbr",
           "rbbbbvvvvbbbbr", "rbbbbbvvbbbbbr", "rbvbbbvvbbbvbr", "rbbbbvvvvbbbbr", "rbbbbbvvbbbbbr"]
T = {"b": AZUL, "v": VINHO, "r": "4a2a2e"}


def monta(A):
    c, p = A.caixa, A.par
    # ---- elmo: balde com calota, viseira saliente e gola
    visor = desenho(VISOR, {"k": "08080b", "c": "b4b4b1"}, base=aco)
    c("elmo", "head", (-4.6, 24.4, -4.6), (4.6, 32.4, 4.6), por(aco, north=visor))
    c("elmo", "head", (-3.8, 32.4, -3.8), (3.8, 33.1, 3.8), aba)
    c("elmo", "head", (-1, 29.6, -5.1), (1, 33.4, -4.5), aba)                     # nervura da testa
    p("elmo", "head", (-5.1, 29.7, -5.1), (-.9, 30.5, -2.2), aba)                 # sobrancelha
    p("elmo", "head", (-4.9, 24.1, -5.1), (-1.25, 27.5, -4.5), aco)                # faces da viseira
    p("elmo", "head", (-5.2, 26.4, -1.4), (-4.5, 28.8, 1.4), aba)                 # rebite lateral
    c("elmo", "head", (-4.9, 24, 3), (4.9, 25.2, 5), aco2)
    # ---- peitoral, gola e tabardo
    c("peito", "body", (-4.5, 13.2, -2.6), (4.5, 24.2, 2.6), por(aco2, up=forro))
    c("peito", "body", (-3.1, 22.9, -3.4), (3.1, 24.3, -2.5), aba)
    c("peito", "body", (-3.4, 14, -3.1), (3.4, 23.2, -2.55), desenho(TABARDO, T))
    c("peito", "body", (-3.4, 14, 2.55), (3.4, 23.6, 3.1), desenho(TABARDO, T))
    c("peito", "body", (-4.9, 12.7, -3.3), (4.9, 14.2, 3.3), tira)                # cinto
    c("peito", "body", (-1, 12.6, -3.6), (1, 14.3, -3.2), placa("9b8a5c"))
    # ---- ombros e braços
    p("peito", "rightArm", (-9.3, 20.4, -3), (-3.9, 24.9, 3), aco)
    p("peito", "rightArm", (-8.8, 24.9, -2.4), (-4.3, 25.6, 2.4), aba)
    p("peito", "rightArm", (-10, 19.8, -3.4), (-4.2, 20.8, 3.4), aba)
    p("peito", "rightArm", (-9.2, 18.2, -2.8), (-4.4, 19.8, 2.8), aco2)
    p("peito", "rightArm", (-9.6, 17.7, -3.1), (-4.4, 18.5, 3.1), aba)
    p("peito", "rightArm", (-8.4, 15.6, -2.4), (-3.7, 18.2, 2.4), forro)
    p("peito", "rightArm", (-9.1, 13, -2.8), (-3.7, 16, 2.8), aco)
    p("peito", "rightArm", (-9.7, 13.1, -3.2), (-3.8, 13.9, 3.2), aba)
    p("peito", "rightArm", (-8.6, 11.7, -2.5), (-3.8, 13.1, 2.5), tira)
    # ---- saia: malha, abas de placa e o resto do tabardo, preso às pernas
    c("calca", "body", (-4.4, 11.6, -2.5), (4.4, 13.2, 2.5), forro)
    p("calca", "rightLeg", (-4.3, 4.6, -2.4), (-.02, 12.1, 2.4), malha("56565a"))
    p("calca", "rightLeg", (-4.2, .4, -2.3), (-.05, 4.6, 2.3), forro)
    p("calca", "saia_r", (-5.1, 7.6, -2.6), (-4.4, 12.6, 2.6), aco, [0, 0, -7], [-4.4, 12.6, 0])
    saia = rasgado(desenho([l[:7] for l in TABARDO[4:]], T), 6, 9)
    for z in ((-3.3, -2.8), (2.8, 3.3)):
        p("calca", "saia_r", (-3.2, 5.6, z[0]), (-.02, 12.8, z[1]), saia)
    # ---- joelho e bota: um vão entre as pernas, para lerem como duas
    p("bota", "rightLeg", (-4.6, 0, -2.6), (-.3, 5.4, 2.6), aco)
    p("bota", "rightLeg", (-4.8, 5.2, -2.75), (-.25, 6, 2.75), aba)
    p("bota", "rightLeg", (-4.3, 5.8, -3.8), (-.6, 8, -2.35), aco)
    p("bota", "rightLeg", (-4.5, 5.5, -4), (-.5, 6.2, -2.35), aba)
    p("bota", "rightLeg", (-4.6, 0, -4.2), (-.3, 1.6, -2.4), aco)
    p("bota", "rightLeg", (-4.3, 1.6, -3.5), (-.6, 2.4, -2.4), aba)
