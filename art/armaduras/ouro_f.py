"""Ouro, corte feminino (guarda de honra): o mesmo elmo com o leque; couraça moldada em V, faixa de pano branco amarrada no quadril com
nó e pontas de lado, escarcelas em pétalas, espaldeiras em folha e grevas lavradas em bico."""
from kit import *
import ouro as orig
from ouro import pernas, gravado, trapo
from couro_f import elmo_de, talhe, bico


def monta(A):
    c, p = A.caixa, A.par
    ouro, ouro2, ouro3 = gravado(), gravado(orig.OE, 3), gravado(orig.OC, 5)
    fio, roupa = placa(orig.OC, None, 0, 2), pano(orig.SOMBRA, 5)
    elmo_de(A, orig)
    # ---- couraça: duas conchas, bico em V até a cintura, gola de pano
    c("peito", "body", (-4.3, 13.1, -2.35), (4.3, 24.2, 2.35), roupa)
    c("peito", "body", (-4.45, 18.3, -2.9), (4.45, 23.4, 2.9), ouro2)
    p("peito", "body", (-4.6, 18.8, -3.6), (-.2, 22.3, -2.8), bico(ouro, 2))
    c("peito", "body", (-4.4, 14.6, -2.8), (4.4, 18.5, 2.75), talhe(ouro, 18.5, 15.7, 3.6, 4, "1c1509", orig.OC))
    c("peito", "body", (-1.2, 16.0, -3.3), (1.2, 19.6, -2.8), bico(ouro3, 4))
    c("peito", "body", (-.3, 16.6, -3.75), (.3, 22.6, -3.2), fio)
    # faixa branca na cintura
    c("peito", "body", (-4.58, 13.5, -3.1), (4.58, 15.2, 3.1), talhe(trapo(orig.PANO, 0, 2, 4), 15.2, 14.4, 2, 1, "8d836c"))
    c("peito", "body", (-3.1, 22.6, -3.25), (3.1, 24.6, 3.2), trapo(orig.PANO, 0, 6, 4))
    c("peito", "body", (-4.0, 18.8, 2.95), (4.0, 23.8, 3.55), bico(trapo(orig.PANO, 0, 9, 4), 5))
    # ---- espaldeiras em folha: três pontas sobrepostas subindo para fora
    p("peito", "rightArm", (-8.65, 22.4, -2.75), (-4.3, 24.8, 2.75), ouro, [0, 0, -10], [-4.3, 23.4, 0])
    p("peito", "rightArm", (-9.0, 20.9, -2.95), (-4.4, 22.7, 2.95), ouro3, [0, 0, 8], [-4.4, 22, 0])
    p("peito", "rightArm", (-8.6, 24.5, -1.5), (-5.6, 25.9, 1.5), bico(fio, 1), [0, 0, -28], [-5.6, 24.7, 0])
    p("peito", "rightArm", (-6.1, 21.8, -3.5), (-4.4, 23.6, -2.9), ouro3)
    p("peito", "rightArm", (-8.2, 16.0, -2.25), (-3.68, 24.2, 2.25), roupa)
    p("peito", "rightArm", (-8.4, 18.0, -2.45), (-3.64, 19.0, 2.45), fio)
    p("peito", "rightArm", (-8.38, 12.7, -2.42), (-3.66, 16.6, 2.42), ouro)
    p("peito", "rightArm", (-8.62, 15.9, -2.66), (-3.58, 16.75, 2.66), fio)
    p("peito", "rightArm", (-8.5, 12.6, -2.54), (-3.62, 13.3, 2.54), fio)
    p("peito", "rightArm", (-8.25, 11.45, -2.33), (-3.75, 12.7, 2.33), ouro2)
    # ---- calça: faixa de quadril branca, pétalas de ouro, pano curto nas costas; nó e ponta comprida só do lado esquerdo
    c("calca", "body", (-4.35, 11.6, -2.4), (4.35, 14.0, 2.4), roupa)
    pernas(c, "calca", (-4.2, .4, -2.25), (.32, 12.1, 2.25), roupa)
    c("calca", "body", (-4.9, 11.9, -2.9), (4.9, 13.45, 2.9), trapo(orig.PANO, 0, 3, 3), [0, 0, 5], [0, 12.7, 0])
    p("calca", "saia_r", (-5.5, 7.4, -2.6), (-4.6, 12.8, 2.6), bico(ouro, 6), [0, 0, -18], [-4.6, 12.8, 0])
    p("calca", "saia_r", (-5.3, 9.6, -3.15), (-4.5, 13.0, 3.15), bico(ouro3, 3), [0, 0, -27], [-4.5, 12.9, 0])
    p("calca", "saia_r", (-5.0, 8.0, -3.2), (-2.1, 12.8, -2.55), bico(ouro3, 6, .9), [-5, 0, -11], [-3.4, 12.8, -2.85])
    p("calca", "saia_r", (-2.4, 7.0, -3.05), (-.1, 12.7, -2.6), bico(trapo(orig.PANO, 2, 1), 4))
    p("calca", "saia_r", (-5.0, 6.4, 2.5), (.02, 12.9, 3.05), bico(trapo(orig.PANO, 2, 12), 5), [6, 0, -10], [-2.5, 12.9, 2.75])
    c("calca", "saia_l", (2.1, 11.6, -3.85), (4.0, 13.5, -3.0), trapo(orig.DOBRA, 0, 4, 3), [0, 0, 20], [3.0, 12.5, -3.4])
    c("calca", "saia_l", (3.0, 4.6, -3.55), (4.9, 12.2, -3.2), trapo(orig.PANO, 3, 4, 3), [0, 0, 9], [3.9, 12.2, -3.4])
    c("calca", "saia_l", (4.4, 6.2, -3.35), (5.8, 12.0, -3.05), trapo(orig.DOBRA, 3, 7, 3), [0, 0, 17], [5.1, 12, -3.2])
    # ---- grevas finas lavradas, topo em bico, sapato
    pernas(c, "bota", (-4.25, -.08, -2.35), (.36, 6, 2.35), roupa)
    p("bota", "rightLeg", (-4.3, .7, -2.55), (-.4, 6.8, 2.55), ouro)
    p("bota", "rightLeg", (-3.8, 6.0, -3.2), (-.9, 8.8, -2.5), bico(ouro3, 3))
    p("bota", "rightLeg", (-3.1, 8.3, -3.35), (-1.6, 9.8, -2.95), fio, [0, 0, 45], [-2.35, 8.8, -3.1])
    p("bota", "rightLeg", (-4.48, 6.3, -2.7), (-.25, 7.0, 2.7), fio)
    p("bota", "rightLeg", (-2.65, 1.5, -2.85), (-1.95, 6.2, -2.5), fio)
    p("bota", "rightLeg", (-4.35, -.05, -3.6), (-.5, 1.4, 2.65), ouro2)
    p("bota", "rightLeg", (-3.4, .05, -4.45), (-1.4, .9, -3.55), ouro3)
