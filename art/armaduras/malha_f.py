"""Malha, corte feminino (guarda de vigia): o mesmo chapéu; murça de malha curta nos ombros, gibão acolchoado cintado por um
cinturão largo de couro, saia de malha rodada até o meio da coxa e caneleiras compridas."""
from kit import *
import malha as orig
from malha import pernas, anel, acolchoado
from couro_f import elmo_de, talhe, bico


def monta(A):
    c, p = A.caixa, A.par
    ferro, ferro2, ferro3 = placa(orig.F, "4a3c30", .06), placa(orig.FE, "4a3c30", .08, 3), placa(orig.FC, None, 0, 5)
    gomo, roupa, couro_t = acolchoado(orig.PANO, 3, 4), pano(orig.ESC, 5), couro(orig.TIRA)
    fio = couro(orig.TIRA, "57402f")
    elmo_de(A, orig)
    # ---- gibão de gomos miúdos, peito moldado em duas metades e gola
    c("peito", "body", (-4.3, 13.1, -2.35), (4.3, 24.2, 2.35), roupa)
    c("peito", "body", (-4.42, 17.0, -2.75), (4.42, 23.4, 2.75), talhe(gomo, 23.4, 15.6, 5.0, 4, "241a14"))
    p("peito", "body", (-4.2, 18.8, -3.5), (-.3, 21.6, -2.65), bico(acolchoado("b4a78c", 4, 3), 2))
    c("peito", "body", (-.3, 18.9, -3.15), (.3, 22.8, -2.7), couro_t)
    c("peito", "body", (-2.5, 23.3, -3.0), (2.5, 24.55, 3.05), roupa)
    # cinturão largo: sobe em bico na frente, duas fivelas, flancos escuros
    c("peito", "body", (-4.5, 14.0, -3.0), (4.5, 17.2, 2.95), talhe(couro("5a4434"), 17.2, 15.5, 3.2, 3, "17100c"))
    fivela = desenho(["aaaa", "a..a", "aaaa"], {"a": "a9a8a2"}, base=couro_t)
    for y in (14.55, 16.0):
        c("peito", "body", (-2.55, y, -3.3), (2.55, y + .7, -2.95), couro_t)
        c("peito", "body", (-.85, y - .15, -3.6), (.85, y + .95, -3.25), fivela)
    # uma correia só, do ombro ao cinto, na frente e nas costas
    c("peito", "body", (-.55, 16.8, -3.85), (.55, 24.6, -3.55), fio, [0, 0, 38], [0, 20.6, -3.7])
    c("peito", "body", (-.55, 16.8, 2.95), (.55, 24.6, 3.3), fio, [0, 0, -38], [0, 20.6, 3.1])
    # ---- murça de malha com debrum, caída nos ombros
    p("peito", "rightArm", (-8.75, 22.3, -2.85), (-3.95, 24.7, 2.85), anel("6a665e", orig.BARRA, 0, 3, False))
    p("peito", "rightArm", (-9.05, 20.7, -3.0), (-4.05, 22.4, 3.0), anel("5a564f", orig.BARRA, 1, 5, False))
    c("peito", "body", (-4.6, 21.9, -3.45), (4.6, 24.1, 3.4), bico(anel("6a665e", orig.BARRA, 0, 7, False), 3, 1.0))
    # ---- manga justa acolchoada e braçal de ferro comprido
    p("peito", "rightArm", (-8.25, 16.2, -2.3), (-3.7, 24.25, 2.3), gomo)
    p("peito", "rightArm", (-8.5, 15.8, -2.55), (-3.6, 16.6, 2.55), couro_t)
    p("peito", "rightArm", (-8.4, 12.3, -2.42), (-3.66, 15.9, 2.42), ferro2)
    p("peito", "rightArm", (-8.65, 13.6, -1.0), (-8.35, 15.6, 1.0), ferro3)
    p("peito", "rightArm", (-8.3, 11.45, -2.35), (-3.75, 12.4, 2.35), couro(orig.BARRA))
    # ---- calça: saia de malha rodada em quatro panos inclinados, com vão em V na frente
    c("calca", "body", (-4.35, 11.6, -2.4), (4.35, 14.2, 2.4), anel())
    pernas(c, "calca", (-4.2, .4, -2.25), (.32, 12.1, 2.25), roupa)
    c("calca", "body", (-4.75, 12.3, -2.85), (4.75, 13.55, 2.85), couro_t)
    saia = anel("6e6a62", orig.BARRA, 0, 2, False)
    p("calca", "saia_r", (-5.0, 6.8, -2.95), (-4.4, 13.0, 2.95), anel("66625b", orig.BARRA, 1, 4, False), [0, 0, -20], [-4.4, 13, 0])
    p("calca", "saia_r", (-5.1, 7.2, -3.1), (-1.5, 13.1, -2.6), bico(saia, 3, .8), [-6, 0, -14], [-3.2, 13.1, -2.85])
    p("calca", "saia_r", (-5.05, 7.0, 2.55), (.02, 13.1, 3.05), saia, [7, 0, -12], [-2.5, 13.1, 2.8])
    p("calca", "saia_r", (-1.7, 10.4, -2.9), (-.04, 13.0, -2.5), anel("5a564f", orig.BARRA))
    # ---- caneleira comprida esguia, joelheira em gota e sapato
    pernas(c, "bota", (-4.25, -.08, -2.35), (.36, 6, 2.35), roupa)
    p("bota", "rightLeg", (-4.3, .9, -2.55), (-.4, 6.9, 2.55), placa("4a4947", "6e6a62", .2, 11))
    p("bota", "rightLeg", (-4.45, 6.5, -2.68), (-.28, 7.25, 2.68), couro_t)
    p("bota", "rightLeg", (-3.6, 6.2, -3.3), (-1.1, 9.2, -2.55), bico(ferro3, 3))
    for y in (2.3, 4.4):
        p("bota", "rightLeg", (-4.45, y, -2.68), (-.28, y + .6, 2.68), couro_t)
    p("bota", "rightLeg", (-2.65, 1.6, -2.9), (-1.95, 6.2, -2.5), ferro3)
    p("bota", "rightLeg", (-4.35, -.05, -3.8), (-.55, 1.45, 2.65), ferro)
