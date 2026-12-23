"""Longo solto: risca ao meio, cortina emoldurando o rosto, duas mechas na frente e cascata em V nas costas."""
from pelo import *


def monta(A):
    c, s = A.cabeca, A.solto
    # topo em degraus
    c((-5.1, 31.2, -4.9), (5.0, 32.8, 4.9), mecha(1, 4))
    c((-4.1, 32.6, -4.2), (4.1, 33.55, 4.3), mecha(3, 4))
    c((-.7, 29.75, -4.68), (.7, 32.1, -4.3), mecha(32, 2, 2))                       # fundo da risca
    c((-2.9, 33.3, -3.2), (2.9, 34.15, 3.3), mecha(6, 3))
    for k in (-1, 1):
        def m(de, ate, tinta, giro=None, pivo=None, f=c):  # espelha no lado k
            x0, x1 = sorted((k * de[0], k * ate[0]))
            f((x0, de[1], de[2]), (x1, ate[1], ate[2]), tinta, [giro[0], k * giro[1], k * giro[2]] if giro else None, [k * pivo[0], pivo[1], pivo[2]] if pivo else None)
        d = .12 if k > 0 else 0  # um lado um pouco mais comprido
        # cortina da risca ao meio, em degraus
        m((.25 + d, 29.9 + d, -5.25 - d), (4.6, 32.3 + d, -4.45), mecha(8 + k, 3))
        m((2.1, 29.1 - d / 2, -5.4 - d), (4.75 + d, 31.3, -4.6), mecha(11 + k, 3))
        m((3.6 + d, 26.5 - d, -5.15), (5.3, 29.9, -4.1), mecha(13 + k, 3))
        # lado da cabeça, barra em degraus para trás
        m((4.52, 28.6 - d, -4.55), (5.45, 32.55, -2.4), mecha(2 + k, 3))
        m((4.66, 26.9 - d, -3.1), (5.82, 30.4, -1.2), mecha(34 + k, 3))
        m((4.76, 24.4 - d, -1.45), (5.58 + d, 31.9, 2.0), mecha(4 + k, 3, 1))
        m((4.45, 22.9 - d, 1.85), (5.25, 31.6, 4.62), mecha(5 + k, 3))
        # mechas da frente, por fora do peito
        m((3.15, 19.2 - 2 * d, -5.0), (4.62, 26.9, -3.75), mecha(15 + k, 3))
        m((4.3, 21.6 + 2 * d, -4.7), (5.5, 27.3, -3.65), mecha(17 + k, 3, 1))
        m((3.35, 16.3 - 3 * d, -4.85), (4.35, 19.4, -3.9), mecha(19 + k, 2, 1), [0, 0, -4], [3.8, 19.4, -4.4])
        m((4.25, 18.7 + 2 * d, -4.55), (5.05, 21.8, -3.8), mecha(21 + k, 2), [0, 0, 7], [4.6, 21.8, -4.2])
    # costas: nuca, manto e pontas em V
    s((-4.9, 24.2, 4.5), (4.9, 32.5, 5.45), mecha(0, 4))
    s((-4.2, 25.6, 5.2), (4.2, 31.4, 5.95), mecha(7, 3))
    s((-5.4, 19.6, 4.0), (5.1, 25.0, 5.3), mecha(9, 4, 1))
    s((-3.6, 18.4, 4.6), (3.5, 26.4, 5.75), mecha(12, 3))
    s((-5.55, 16.9, 3.6), (-3.5, 22.3, 4.75), mecha(14, 2, 1), [0, 0, -3], [-4.5, 22.3, 4.2])
    s((3.4, 17.8, 3.7), (5.55, 22.6, 4.85), mecha(16, 2, 1), [0, 0, 4], [4.4, 22.6, 4.3])
    s((-4.3, 15.4, 3.85), (-1.7, 20.3, 5.05), mecha(18, 3))
    s((1.8, 16.1, 3.75), (4.15, 20.1, 5.15), mecha(20, 3))
    s((-2.6, 14.3, 4.15), (2.45, 19.8, 5.45), mecha(22, 3))
    s((-1.5, 13.2, 4.3), (.6, 15.0, 5.25), mecha(24, 2, 1))
    s((.5, 13.75, 4.05), (1.7, 15.2, 5.1), mecha(26, 2, 1))
    s((-3.6, 14.2, 4.0), (-2.45, 16.0, 4.9), mecha(28, 2, 1))
    s((2.7, 15.0, 3.9), (3.7, 16.6, 4.95), mecha(30, 2, 1))
