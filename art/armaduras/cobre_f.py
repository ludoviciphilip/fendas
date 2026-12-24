"""Cobre, corte feminino (a Artesã): o mesmo elmo de balde; duas meias placas curtas aparafusadas sobre um espartilho de couro com
três correias, um ombro grande remendado e o outro pequeno, cinto de ferramentas com bolsa e martelo, saiote de couro e botas altas."""
from kit import *
import cobre as orig
from cobre import chapa, tira, com_desenho, trinca
from couro_f import elmo_de, talhe, bico


def monta(A):
    c, p = A.caixa, A.par
    couro_b, couro_e, couro_t = tira(orig.COURO), tira(orig.COURO_E), tira(orig.TIRA)
    elmo_de(A, orig)
    # ---- espartilho de couro, peito moldado em cobre e três correias com fivela
    c("peito", "body", (-4.3, 13.1, -2.35), (4.3, 24.0, 2.35), couro_e)
    c("peito", "body", (-4.42, 13.6, -2.75), (4.42, 19.6, 2.7), talhe(tira("7a4a30"), 19.6, 16.0, 4.0, 4, orig.ESCURO, orig.TIRA))
    meia = chapa(orig.COBRE, "bl", ((-3, 1), (1, 1)), 11)
    p("peito", "body", (-4.55, 18.9, -3.5), (-.2, 22.4, -2.5), bico(meia, 2))
    p("peito", "body", (-3.7, 22.3, -3.2), (-.2, 23.7, -2.4), chapa(orig.CLARO, "l", ((-3, 0),), 12, False))
    c("peito", "body", (-4.4, 17.6, 2.4), (4.4, 22.6, 3.2), bico(chapa(orig.COBRE, "blr", ((2, 2), (-4, 2)), 13), 3))
    for y in (14.6, 16.1, 17.6):
        c("peito", "body", (-2.6, y, -3.05), (2.6, y + .75, -2.7), couro_t)
        c("peito", "body", (-.6, y - .15, -3.35), (.6, y + .95, -3.0), chapa(orig.CLARO, "", semente=int(y), risco=False))
    c("peito", "body", (-2.4, 23.5, -2.75), (2.4, 24.6, 2.75), couro_b)
    p("peito", "body", (-3.4, 22.0, -3.45), (-2.5, 24.45, -3.1), couro_t)
    # ---- ombro direito grande e trincado; esquerdo pequeno, só um retalho
    om = chapa(orig.COBRE, "blr", ((2, 2), (-4, -4)), 15)
    c("peito", "rightArm", (-9.1, 22.0, -2.95), (-4.5, 25.6, 2.95), com_desenho(om, ("north", "up", "east", "west"), trinca, "3a190d"), [0, 0, 10], [-4.75, 25, 0])
    c("peito", "rightArm", (-9.35, 20.8, -3.15), (-4.4, 22.1, 3.15), chapa(orig.CLARO, "blr", semente=16, risco=False), [0, 0, 10], [-4.75, 25, 0])
    c("peito", "rightArm", (-8.2, 25.4, -2.2), (-5.0, 26.2, 2.2), chapa(orig.CLARO, "lr", semente=17), [0, 0, 10], [-4.75, 25, 0])
    c("peito", "leftArm", (4.3, 22.9, -2.6), (8.45, 24.6, 2.6), couro_t)
    c("peito", "leftArm", (5.0, 23.8, -2.75), (7.9, 24.85, 2.75), chapa(orig.FUNDO, "blr", ((1, 0),), 18, False))
    # ---- mangas justas; braçal comprido de um lado, luva de ferreiro do outro
    p("peito", "rightArm", (-8.25, 14.6, -2.3), (-3.7, 23.9, 2.3), couro_e)
    p("peito", "rightArm", (-8.5, 19.4, -2.52), (-3.62, 20.4, 2.52), couro_t)
    p("peito", "rightArm", (-8.35, 11.6, -2.4), (-3.66, 14.9, 2.4), tira("4f3624"))
    c("peito", "rightArm", (-8.6, 13.8, -2.62), (-3.6, 18.6, 2.62), chapa(orig.COBRE, "tblr", ((1, 2),), 21, False))
    c("peito", "leftArm", (6.5, 15.7, -2.85), (8.85, 20.2, 2.85), chapa(orig.COBRE, "tblr", ((1, 2),), 23, False))
    c("peito", "leftArm", (3.6, 14.6, -2.65), (8.6, 15.9, 2.65), chapa(orig.CLARO, "blr", semente=22, risco=False))
    # ---- calça: cinto torto de ferramentas, bolsa de um lado, martelo do outro, saiote de couro com plaquetas
    c("calca", "body", (-4.35, 11.55, -2.45), (4.35, 14.2, 2.45), couro_e)
    c("calca", "rightLeg", (-4.2, .4, -2.25), (.3, 12.15, 2.25), couro_b)
    c("calca", "leftLeg", (-.3, .45, -2.32), (4.2, 12.2, 2.32), couro_b)
    c("calca", "body", (-4.95, 11.8, -2.95), (4.95, 13.1, 2.95), tira(orig.TIRA), [0, 0, -7], [0, 12.5, 0])
    p("calca", "saia_r", (-5.3, 7.4, -3.05), (-4.45, 12.6, 3.05), bico(tira("6a3f2a"), 3), [0, 0, -18], [-4.45, 12.6, 0])
    p("calca", "saia_r", (-5.0, 8.2, -3.15), (-2.0, 12.6, -2.6), bico(tira("6a3f2a"), 4), [-4, 0, -12], [-3.2, 12.6, -2.85])
    p("calca", "saia_r", (-5.1, 6.8, 2.55), (-.3, 12.7, 3.1), bico(chapa(orig.FUNDO, "blr", ((2, 1), (-3, 1)), 36), 4), [5, 0, -10], [-2.5, 12.7, 2.8])
    p("calca", "saia_r", (-4.95, 9.2, -3.45), (-2.2, 12.4, -3.05), chapa(orig.COBRE, "bl", ((1, 1),), 31, False), [-4, 0, -12], [-3.2, 12.6, -2.85])
    c("calca", "saia_r", (-6.6, 8.6, -2.0), (-5.0, 11.8, 1.0), tira("8a5a38", True), [0, 0, -12], [-5.0, 12, 0])      # bolsa
    c("calca", "saia_r", (-6.75, 10.9, -2.15), (-4.95, 12.1, 1.15), couro_t, [0, 0, -12], [-5.0, 12, 0])
    c("calca", "saia_l", (5.25, 6.6, -.9), (5.95, 12.2, -.2), tira("9a7248"), [0, 0, 15], [5.6, 12, -.5])             # cabo
    c("calca", "saia_l", (4.85, 6.1, -2.1), (6.35, 7.9, 1.0), chapa(orig.FUNDO, "tblr", semente=34, risco=False), [0, 0, 15], [5.6, 12, -.5])
    # ---- botas altas: cano justo, joelheira pequena, três correias e biqueira
    c("bota", "rightLeg", (-4.25, -.08, -2.35), (.36, 6.3, 2.35), couro_e)
    c("bota", "leftLeg", (-.36, -.03, -2.42), (4.25, 6.35, 2.42), couro_e)
    p("bota", "rightLeg", (-4.35, .1, -2.52), (-.35, 6.9, 2.52), tira("5a3522"))
    p("bota", "rightLeg", (-3.6, 6.0, -3.25), (-1.0, 9.2, -2.5), bico(chapa(orig.COBRE, "tblr", ((1, 1),), 41, False), 2))
    for y in (2.0, 3.8, 5.6):
        p("bota", "rightLeg", (-4.48, y, -2.68), (-.25, y + .65, 2.68), couro_t)
    p("bota", "rightLeg", (-4.4, -.05, -3.7), (-.5, 1.4, 2.7), chapa(orig.CLARO, "tblr", semente=43, risco=False))
