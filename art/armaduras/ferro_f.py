"""Ferro, corte feminino (soldado raso): o mesmo elmo; peitoral de duas conchas com nervura, três lâminas que afinam a cintura,
escarcelas em degraus abrindo nos quadris, tabardo estreito em ponta, espaldeiras de lâminas pequenas e grevas finas."""
from kit import *
import ferro as orig
from couro import pernas
from couro_f import elmo_de, talhe, bico

TAB = ["rbbbbbr", "rvbbbvr", "rvvbvvr", "rbvvvbr", "rbbvbbr", "rvbbbvr", "rvvbvvr", "rbvvvbr", "rbbvbbr"]


def monta(A):
    c, p = A.caixa, A.par
    aco, aco2, aba, forro, tira = orig.aco, orig.aco2, orig.aba, orig.forro, orig.tira
    elmo_de(A, orig)
    # ---- peitoral moldado: placa alta com nervura, duas conchas e três lâminas articuladas
    c("peito", "body", (-4.3, 13.1, -2.35), (4.3, 24.2, 2.35), forro)
    c("peito", "body", (-4.5, 18.4, -2.85), (4.5, 23.3, 2.85), aco)
    p("peito", "body", (-4.6, 18.6, -3.65), (-.25, 21.7, -2.75), bico(aba, 2))
    c("peito", "body", (-.3, 18.0, -3.95), (.3, 23.4, -2.8), aba)
    for y0, y1, z, t in ((17.0, 18.5, 2.95, aco2), (15.7, 17.15, 2.85, aco), (14.5, 15.85, 2.95, aco2)):
        c("peito", "body", (-4.42 - (y0 % 1) * .1, y0, -z), (4.42 + (y0 % 1) * .1, y1, z - .05), talhe(t, y1, 15.6, 3.8, 4, "15141a"))
    pano_t = desenho(TAB + TAB[:3], orig.T)
    c("peito", "body", (-1.8, 14.0, -3.45), (1.8, 18.6, -3.0), pano_t)
    c("peito", "body", (-2.3, 14.2, 2.95), (2.3, 23.4, 3.35), pano_t)
    c("peito", "body", (-4.6, 13.4, -3.2), (4.6, 14.6, 3.2), tira)
    c("peito", "body", (-.9, 13.25, -3.55), (.9, 14.75, -3.1), bico(placa("9b8a5c"), 2))
    c("peito", "body", (-3.0, 22.9, -3.25), (3.0, 24.45, 3.2), aba)
    # ---- espaldeiras: três lâminas pequenas, cada uma um pouco mais fora e mais baixa
    p("peito", "rightArm", (-8.4, 23.3, -2.6), (-4.2, 25.1, 2.6), aco, [0, 0, 8], [-4.2, 24, 0])
    p("peito", "rightArm", (-8.85, 21.9, -2.85), (-4.1, 23.4, 2.85), aba, [0, 0, 8], [-4.2, 22.6, 0])
    p("peito", "rightArm", (-8.95, 20.4, -2.7), (-4.3, 22.0, 2.7), aco2, [0, 0, 6], [-4.3, 21.2, 0])
    p("peito", "rightArm", (-8.2, 15.9, -2.25), (-3.7, 24.1, 2.25), forro)
    p("peito", "rightArm", (-8.6, 16.6, -2.55), (-3.62, 17.7, 2.55), aba)
    p("peito", "rightArm", (-8.35, 12.8, -2.42), (-3.66, 15.9, 2.42), aco)
    p("peito", "rightArm", (-8.6, 15.2, -2.65), (-3.58, 16.0, 2.65), aba)
    p("peito", "rightArm", (-8.25, 11.5, -2.33), (-3.75, 12.9, 2.33), tira)
    # ---- calça: cintura, escarcelas em três degraus que abrem, tabardo estreito em ponta
    c("calca", "body", (-4.35, 11.6, -2.45), (4.35, 14.0, 2.45), forro)
    pernas(c, "calca", (-4.25, 4.6, -2.35), (.32, 12.1, 2.35), malha("56565a"))
    pernas(c, "calca", (-4.15, .4, -2.25), (.3, 4.6, 2.25), forro)
    p("calca", "saia_r", (-5.25, 11.0, -3.1), (-4.2, 13.45, 3.1), aba, [0, 0, -18], [-4.2, 13.2, 0])
    p("calca", "saia_r", (-5.75, 9.2, -3.0), (-4.55, 11.5, 3.0), aco, [0, 0, -18], [-4.2, 13.2, 0])
    p("calca", "saia_r", (-6.2, 7.2, -2.85), (-4.85, 9.7, 2.85), aco2, [0, 0, -18], [-4.2, 13.2, 0])
    for z0, z1, s in ((-3.2, -2.6, -1), (2.6, 3.15, 1)):
        p("calca", "saia_r", (-4.9, 9.6, z0), (-2.3, 12.9, z1), bico(aco, 2), [3 * s, 0, -12], [-2.3, 12.9, (z0 + z1) / 2])
        p("calca", "saia_r", (-2.3, 6.2, z0 - .15), (-.03, 13.0, z1 + .1), bico(desenho(TAB, orig.T), 6, .7))
    # ---- grevas esguias, joelheira em bico e sapato pontudo
    pernas(c, "bota", (-4.2, -.08, -2.3), (.3, 6, 2.3), forro)
    p("bota", "rightLeg", (-4.3, 0, -2.4), (-.35, 6.4, 2.4), aco)
    p("bota", "rightLeg", (-4.48, 6.0, -2.6), (-.25, 6.75, 2.6), aba)
    p("bota", "rightLeg", (-2.65, 1.5, -2.85), (-1.95, 6.0, -2.35), aba)
    p("bota", "rightLeg", (-3.85, 6.4, -3.25), (-.85, 8.6, -2.4), aco)
    p("bota", "rightLeg", (-3.1, 8.4, -3.45), (-1.6, 9.8, -2.9), aba, [0, 0, 45], [-2.35, 8.9, -3.2])
    p("bota", "rightLeg", (-4.48, 3.2, -2.6), (-.25, 3.85, 2.6), tira)
    p("bota", "rightLeg", (-4.35, -.05, -3.6), (-.5, 1.4, 2.6), aco2)
    p("bota", "rightLeg", (-3.4, .05, -4.5), (-1.4, .9, -3.55), aba)
