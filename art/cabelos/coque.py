"""Coque baixo em camadas, preso com um grampo dourado, franja aberta ao meio e mechas finas soltas emoldurando o rosto."""
from pelo import *


def GRAMPO(f, u, v, W, H): return hexc("e8b04c" if v == 0 else "7d8a4a" if u % 5 == 2 else "c4822f")


def monta(A):
    c = A.cabeca
    # alto da cabeça, fofo e em degraus
    c((-4.9, 30.9, -4.7), (4.9, 33.0, 4.9), mecha(1, 4))
    c((-4.3, 32.8, -4.4), (4.3, 34.0, 4.4), mecha(3, 4))
    c((-3.1, 33.8, -3.3), (2.9, 34.7, 3.3), mecha(5, 3))
    c((-4.75, 26.4, 4.55), (4.75, 32.2, 5.35), mecha(0, 4, 1))                  # nuca, um tom atrás para o coque se destacar
    c((-3.9, 24.6, 4.45), (3.9, 26.8, 5.15), mecha(2, 3, 2))
    for k, e in ((-1, 0.0), (1, 0.12)):
        def cx(a, b, y0, y1, z0, z1, t, **g):
            x0, x1 = sorted((k * a, k * b)); c((x0, y0, z0), (x1, y1, z1), t, **g)
        cx(4.55, 5.2 + e, 28.0 - e, 32.4 - e, -3.9 - e, 5.0 + e, mecha(2 + k, 3))        # lado
        cx(4.5, 5.55 - e, 28.9 + e, 31.6 + e, -1.6 + e, 3.6 + e, mecha(7 + k, 3))        # volume
        cx(4.45, 5.05 + e, 24.9 + 3 * e, 28.5 - e, 1.3 + e, 4.7 - e, mecha(8 + k, 3, 1))  # atrás da orelha
        cx(4.6, 5.33 - e, 26.6 + 2 * e, 28.7 + e, -0.7 - e, 1.5 + e, mecha(9 + k, 3))
        # franja em cortina
        cx(0.9 + e, 2.9 + e, 31.0 + 3 * e, 33.3 - e, -5.15 - e, -4.3, mecha(10 + k, 3))
        cx(2.5 + e, 4.4 + e, 29.5 + 2 * e, 32.6 - e, -5.45 + e, -4.5 + e, mecha(12 + k, 3))
        cx(3.8 + e, 5.5 - e, 27.6 - 2 * e, 31.7 - e, -5.1 - e, -3.7 - e, mecha(14 + k, 3))
        # mechas finas do rosto, onduladas
        cx(4.0 + e, 4.95 + e, 25.2 - 3 * e, 28.0, -5.3 + e, -4.45 + e, mecha(16 + k, 2))
        cx(4.45 + e, 5.3 + e, 23.9 - 4 * e, 25.5 - e, -4.92 - e, -4.1 - e, mecha(18 + k, 2, 1))
        cx(3.8 + e, 4.6 + e, 22.9 + 3 * e, 24.3 + e, -4.8 + e, -4.0 + e, mecha(20 + k, 2, 1))
        cx(4.55, 5.15 - e, 25.4 + 4 * e, 29.0 - e, -3.0 + e, -1.8 + e, mecha(22 + k, 2), giro=[-22, 0, 0], pivo=[k * 4.8, 29.0, -2.4])  # costeleta
    # coque: sombra na base, gomo do meio claro e gomos em volta
    c((-2.9, 24.3, 5.0), (2.9, 29.1, 5.9), mecha(29, 3, 2))
    c((-2.6, 24.5, 5.8), (2.6, 28.8, 8.2), mecha(30, 3))
    c((-1.8, 25.15, 8.0), (1.8, 28.1, 9.25), mecha(31, 3, -1))                    # miolo saliente
    c((-1.8, 28.6, 5.6), (2.0, 29.75, 7.8), mecha(32, 3, -1))
    c((-1.9, 23.5, 5.3), (1.7, 24.75, 7.6), mecha(33, 3, 1))
    c((-3.4, 25.2, 5.3), (-2.45, 28.0, 7.6), mecha(34, 3, 1), [0, 0, 6], [-2.9, 26.6, 6.4])
    c((2.45, 25.5, 5.35), (3.35, 28.5, 7.45), mecha(35, 3), [0, 0, -8], [2.9, 27, 6.4])
    c((0.9, 27.3, 6.3), (2.9, 29.35, 8.45), mecha(36, 3), [0, 0, -30], [1.9, 28.3, 7.3])   # volta do coque
    c((-2.9, 24.0, 6.0), (-0.9, 25.7, 8.4), mecha(37, 3, 1), [0, 0, -25], [-1.9, 24.9, 7.2])
    # grampo atravessado
    c((-5.2, 26.45, 6.45), (5.2, 27.35, 7.3), GRAMPO, [0, 0, -9], [0, 26.9, 6.9])
