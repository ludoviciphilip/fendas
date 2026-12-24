"""Netherite, corte feminino: o mesmo elmo chifrudo; gorjal alto, lâminas negras em V com brasa na junta, ombreiras em lâmina
apontando para cima, escarcelas compridas em ponta, capa fendida em três tiras e joelho com espigão."""
from kit import *
import netherite as orig
from netherite import pernas, breu, fenda, farrapo
from couro_f import elmo_de, talhe, bico


def monta(A):
    c, p = A.caixa, A.par
    m, m2, m3, roupa = breu(), breu(orig.NE, 3), breu(orig.NC, 5), pano(orig.ESC, 5)
    elmo_de(A, orig)
    PEITO = ["b................b", "bb..............bb", ".bb............bb.", "..fb..........bf..", "...bb........bb...",
             "....bbf....fbb....", "......bbffbb......", "........bb........"]
    CINTA = ["....b....", "....b....", "...fbf...", "....b....", ".........", "........."]
    # ---- peito: placa alta com o V em brasa, cinta afunilada, gorjal
    c("peito", "body", (-4.3, 13.1, -2.35), (4.3, 24.2, 2.35), roupa)
    c("peito", "body", (-4.5, 18.2, -3.05), (4.5, 23.4, 2.95), por(m, north=fenda(m, PEITO)))
    p("peito", "body", (-4.62, 19.0, -3.5), (-2.4, 22.6, -3.0), bico(m3, 4))
    c("peito", "body", (-4.4, 14.4, -2.75), (4.4, 18.4, 2.7), talhe(por(m2, north=fenda(m2, CINTA)), 18.4, 15.6, 3.6, 4, "0c0808", orig.NC))
    c("peito", "body", (-4.6, 13.2, -3.1), (4.6, 14.55, 3.1), m)
    c("peito", "body", (-1.3, 12.5, -3.65), (1.3, 14.8, -3.05), bico(m3, 3))
    c("peito", "body", (-3.3, 23.0, -3.3), (3.3, 24.75, 3.3), m3)
    p("peito", "body", (-4.4, 23.2, .9), (-3.4, 26.6, 3.2), bico(m, 0), [0, 0, 16], [-3.9, 23.4, 2])
    # capa fendida
    c("peito", "capa", (-4.6, 19.0, 3.35), (4.6, 23.9, 4.0), farrapo(orig.CAPA, 0, 4))
    c("peito", "capa", (-1.5, 7.0, 3.4), (1.5, 19.2, 3.8), bico(farrapo(orig.CAPA, 0, 1), 7, .8))
    p("peito", "capa", (-5.0, 4.6, 3.45), (-2.0, 19.3, 3.85), bico(farrapo("221d1a", 4, 7), 9, .8), [0, 0, -7], [-3.4, 19.2, 3.6])
    # ---- ombreiras em lâmina
    p("peito", "rightArm", (-8.6, 22.4, -2.8), (-4.2, 24.5, 2.8), m, [0, 0, 6], [-4.2, 23.4, 0])
    p("peito", "rightArm", (-9.0, 21.1, -3.0), (-4.3, 22.5, 3.0), m2, [0, 0, 6], [-4.2, 22, 0])
    p("peito", "rightArm", (-9.2, 24.0, -2.0), (-5.2, 25.3, 2.0), m3, [0, 0, -26], [-5.2, 24.2, 0])
    p("peito", "rightArm", (-10.4, 24.2, -1.2), (-8.9, 25.1, 1.2), breu(orig.NC, 6, .26), [0, 0, -26], [-5.2, 24.2, 0])
    p("peito", "rightArm", (-8.2, 15.0, -2.25), (-3.68, 24.2, 2.25), roupa)
    p("peito", "rightArm", (-8.5, 18.2, -2.55), (-3.62, 19.4, 2.55), m2)
    p("peito", "rightArm", (-8.35, 12.5, -2.4), (-3.66, 16.8, 2.4), m)
    p("peito", "rightArm", (-8.65, 15.8, -2.66), (-3.6, 17.0, 2.66), m3)
    p("peito", "rightArm", (-9.3, 14.6, -.5), (-8.2, 18.4, .5), m3, [0, 0, -18], [-8.4, 15, 0])
    p("peito", "rightArm", (-8.25, 11.45, -2.33), (-3.75, 12.6, 2.33), m2)
    # ---- calça: escarcelas em ponta, filete de brasa na borda, pano estreito na frente e atrás
    c("calca", "body", (-4.35, 11.6, -2.4), (4.35, 14.0, 2.4), roupa)
    pernas(c, "calca", (-4.2, .4, -2.25), (.32, 12.1, 2.25), roupa)
    c("calca", "body", (-4.8, 11.9, -2.85), (4.8, 13.25, 2.85), m2)
    p("calca", "saia_r", (-5.4, 5.6, -2.4), (-4.45, 12.9, 2.4), bico(m, 8), [0, 0, -18], [-4.45, 12.9, 0])
    p("calca", "saia_r", (-5.65, 9.0, -3.0), (-4.5, 13.3, 3.0), bico(m3, 4), [0, 0, -28], [-4.5, 13.1, 0])
    ESC = ["......", "......", "......", "......", "b.....", "bk....", "bfbk..", ".kbbk.", "..kbb."]
    p("calca", "saia_r", (-5.1, 7.4, -3.4), (-2.0, 12.9, -2.6), bico(por(m2, north=fenda(m, ESC)), 6), [-5, 0, -13], [-3.4, 12.9, -2.9])
    p("calca", "saia_r", (-1.8, 7.0, -3.1), (-.04, 12.8, -2.6), bico(farrapo("332c28", 0, 3), 4))
    p("calca", "saia_r", (-4.9, 7.4, 2.5), (-.3, 12.9, 3.05), bico(m2, 6), [6, 0, -9], [-2.5, 12.9, 2.75])
    # ---- botas finas, espigão no joelho, sapato pontudo
    pernas(c, "bota", (-4.25, -.08, -2.35), (.36, 6, 2.35), roupa)
    p("bota", "rightLeg", (-4.3, .7, -2.55), (-.4, 6.6, 2.55), m)
    p("bota", "rightLeg", (-3.8, 6.2, -3.3), (-.9, 8.8, -2.5), bico(m3, 3))
    p("bota", "rightLeg", (-2.95, 8.2, -3.5), (-1.75, 10.8, -2.9), m2, [-10, 0, 0], [-2.35, 8.4, -3.1])
    p("bota", "rightLeg", (-4.48, 5.9, -2.7), (-.25, 6.8, 2.7), por(m2, north=fenda(m2, ["........", "..bbfbb.", "........"])))
    p("bota", "rightLeg", (-4.35, -.05, -3.6), (-.5, 1.35, 2.65), m2)
    p("bota", "rightLeg", (-3.3, .05, -4.55), (-1.5, .85, -3.55), m3)
