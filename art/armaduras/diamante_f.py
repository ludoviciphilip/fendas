"""Diamante, corte feminino: o mesmo elmo coroado; duas gemas moldando o peito, cinta de aço em V, três cristais pendendo de cada
quadril, manto azul partido em duas caudas, um cristal erguido em cada ombro e botas de cano fino."""
from kit import *
import diamante as orig
from diamante import pernas, cristal, losango, lapidado, estaca, aco, manto
from couro_f import elmo_de, talhe, bico


def monta(A):
    c, p = A.caixa, A.par
    cr, cr2, cr3 = cristal(), cristal(orig.CRE, 1, 3), cristal("9ccdc1", 1, 5)
    ferro, ferro2, roupa = aco(), aco(orig.ACOC, 3), pano(orig.ESC, 5)
    fundo = aco("2b3134", 7)
    elmo_de(A, orig)
    # ---- peito: aço escuro, uma gema de cada lado, cinta em V e gorjal alto
    c("peito", "body", (-4.3, 13.1, -2.35), (4.3, 24.2, 2.35), roupa)
    c("peito", "body", (-4.45, 18.2, -2.85), (4.45, 23.3, 2.85), fundo)
    p("peito", "body", (-4.6, 18.4, -3.55), (-.2, 22.7, -2.85), losango())
    c("peito", "body", (-4.4, 14.5, -2.75), (4.4, 18.4, 2.7), talhe(cr2, 18.4, 15.6, 3.6, 4, "0e1416", orig.ACOC))
    p("peito", "body", (-3.9, 15.9, -3.2), (.1, 16.9, -2.75), ferro2, [0, 0, -27], [0, 16.4, -3])
    c("peito", "body", (-1.0, 14.7, -3.6), (1.0, 17.0, -3.1), lapidado(2))
    c("peito", "body", (-4.58, 13.4, -3.05), (4.58, 14.4, 3.05), ferro)
    c("peito", "body", (-3.0, 22.8, -3.2), (3.0, 24.55, 3.15), cr3)
    # manto partido em duas caudas
    c("peito", "capa", (-4.3, 20.2, 3.2), (4.3, 23.9, 3.85), manto(orig.AZ, 0, 2))
    c("peito", "capa", (-4.5, 8.2, 3.25), (-.45, 20.4, 3.65), bico(manto(orig.AZ, 0, 1), 8, .9), [0, 0, -4], [-2.4, 20.4, 3.45])
    c("peito", "capa", (.45, 8.2, 3.25), (4.5, 20.4, 3.65), bico(manto(orig.AZ, 0, 4), 8, .9), [0, 0, 4], [2.4, 20.4, 3.45])
    # ---- ombros: placa inclinada e um cristal erguido
    p("peito", "rightArm", (-8.9, 22.2, -2.8), (-4.2, 24.6, 2.8), cr, [0, 0, 12], [-4.2, 23.6, 0])
    p("peito", "rightArm", (-8.8, 21.4, -3.0), (-4.3, 22.3, 3.0), ferro, [0, 0, 12], [-4.2, 23.6, 0])
    p("peito", "rightArm", (-8.1, 23.6, -1.0), (-6.5, 27.0, .9), estaca, [0, 0, 30], [-7.3, 23.8, 0])
    p("peito", "rightArm", (-8.2, 15.0, -2.25), (-3.68, 24.2, 2.25), roupa)
    p("peito", "rightArm", (-8.5, 17.8, -2.5), (-6.4, 20.8, 2.5), cr2)
    p("peito", "rightArm", (-8.35, 12.5, -2.4), (-3.66, 16.6, 2.4), cr)
    p("peito", "rightArm", (-8.6, 16.2, -2.62), (-3.6, 17.0, 2.62), ferro)
    p("peito", "rightArm", (-8.25, 11.45, -2.33), (-3.75, 12.6, 2.33), aco(orig.ACO, 11))
    # ---- calça: cinto, três prismas pendentes por quadril, tabardo azul em ponta
    c("calca", "body", (-4.35, 11.6, -2.4), (4.35, 14.0, 2.4), roupa)
    pernas(c, "calca", (-4.2, .4, -2.25), (.32, 12.1, 2.25), roupa)
    c("calca", "body", (-4.85, 12.0, -2.85), (4.85, 13.3, 2.85), ferro)
    for z, alto, giro, t in ((-1.85, 4.6, -15, cr), (0, 6.2, -19, cr3), (1.85, 4.6, -15, cr2)):
        p("calca", "saia_r", (-5.8, 12.8 - alto, z - 1.05), (-4.3, 12.8, z + 1.05), bico(t, 3), [0, 0, giro], [-4.6, 12.8, z])
    for z0, z1, s in ((-3.1, -2.55, -1), (2.55, 3.1, 1)):
        p("calca", "saia_r", (-4.9, 9.4, z0), (-2.2, 12.9, z1), bico(cr if s < 0 else ferro, 3), [4 * s, 0, -12], [-2.2, 12.9, (z0 + z1) / 2])
        p("calca", "saia_r", (-2.2, 6.6, z0 - .15), (-.03, 13.0, z1 + .1), bico(manto(orig.AZ, 0, 3), 6, .8))
    # ---- botas: greva fina, losango no joelho, salto
    pernas(c, "bota", (-4.25, -.08, -2.35), (.36, 6, 2.35), roupa)
    p("bota", "rightLeg", (-4.3, .8, -2.55), (-.4, 6.6, 2.55), cr2)
    p("bota", "rightLeg", (-3.55, 6.3, -3.4), (-1.15, 8.7, -2.6), lapidado(3), [0, 0, 45], [-2.35, 7.5, -3])
    p("bota", "rightLeg", (-4.48, 6.2, -2.72), (-.25, 6.95, 2.72), ferro)
    p("bota", "rightLeg", (-4.35, -.05, -3.6), (-.5, 1.3, 2.65), ferro)
