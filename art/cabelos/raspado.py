"""Raspado: laterais e nuca rentes e escuras (placa fina quase lisa), volume claro só em cima, passando por cima delas, com uma mecha longa caindo para a direita."""
from pelo import *


def rente(sem):
    """cabelo raspado: T[4] liso com pontos isolados de T[3] e T[5] (uns 8%)"""
    def t(f, u, v, W, H):
        r = acaso("rente", sem, f, u, v)
        return T[3] if r < .04 else T[5] if r > .96 else T[4]
    return t


def monta(A):
    c = A.cabeca
    for s in (-1, 1):                              # degraus encostados (sem sobrepor) no mesmo plano
        def placa(y0, y1, z0, z1, sem):
            x = sorted((s * 4.55, s * 4.65)); c((x[0], y0, z0), (x[1], y1, z1), rente(sem + (s > 0)))
        placa(29.4, 31.9, -4.72, 4.55, 1)          # têmpora
        placa(27.9, 29.4, -4.6, 4.55, 3)
        placa(26.4, 27.9, -2.6, 4.55, 5)
        placa(25.0, 26.4, -.6, 4.55, 7)
    c((-4.65, 25.0, 4.55), (4.65, 31.8, 4.67), rente(9))          # nuca raspada, curta
    c((-1.2, 30.0, -4.62), (4.5, 31.8, -4.53), rente(12))         # linha da testa raspada
    # volume de cima, claro, em camadas
    c((-4.85, 31.3, -4.85), (4.8, 33.1, 4.8), mecha(11, 3, -1, True))
    c((-4.3, 32.9, -4.3), (3.6, 33.9, 3.9), mecha(12, 3, -1, True))
    c((-3.6, 33.7, -3.7), (2.4, 34.5, 2.7), mecha(13, 3, -1, True))
    # borda irregular por cima das laterais: baixa e cheia à direita, curta à esquerda
    c((-5.25, 30.7, -4.5), (-3.9, 32.7, -1.2), mecha(15, 2, -2, True))
    c((-5.45, 29.5, -4.6), (-4.4, 31.75, -2.3), mecha(16, 2, -2))
    c((-5.15, 30.6, -1.4), (-4.2, 32.5, 1.3), mecha(17, 2, -2))
    c((-5.3, 29.7, .9), (-4.3, 32.2, 2.6), mecha(18, 2, -2))
    c((-5.05, 31.0, 2.4), (-4.1, 32.4, 4.9), mecha(19, 2, -2))
    c((3.9, 31.0, -4.98), (5.1, 32.6, -1.9), mecha(14, 2, -2, True))
    c((3.8, 31.45, -2.1), (4.95, 32.4, .8), mecha(29, 2, -2, True))
    c((3.9, 29.9, .6), (5.05, 32.2, 2.3), mecha(30, 2, -2, True))
    c((3.7, 30.4, 2.1), (4.9, 32.3, 4.95), mecha(31, 2, -2, True))
    # franja penteada: diagonal que desce para a direita, sem tocar os olhos
    c((-1.0, 31.0, -5.3), (3.9, 33.0, -4.5), mecha(20, 3, -1, True), (0, 0, 8))
    c((-3.2, 30.2, -5.55), (1.0, 33.2, -4.6), mecha(21, 2, -1), (0, 0, 20))
    c((-4.9, 29.4, -5.4), (-2.4, 33.0, -4.4), mecha(22, 2, -1), (0, 0, 14))
    # mecha longa ao lado do rosto, só na frente, afinando até a ponta
    c((-5.35, 27.6, -5.2), (-3.75, 31.4, -4.4), mecha(23, 2, -1))
    c((-5.25, 25.8, -5.05), (-4.1, 28.2, -4.3), mecha(24, 2, -1))
    c((-4.85, 24.3, -4.95), (-3.9, 26.3, -4.2), mecha(25, 2, -1), (0, 0, -7))
    # atrás: só o tufo do alto desce um pouco, do lado direito
    c((-4.95, 30.4, 3.6), (2.4, 32.6, 5.3), mecha(26, 3, -1, True))
    c((-4.85, 29.1, 4.45), (.9, 30.9, 5.45), mecha(27, 2, -1))
    c((-3.6, 27.9, 4.75), (-.8, 29.5, 5.2), mecha(28, 2, -1))
    c((1.6, 31.0, 4.4), (4.5, 32.15, 5.1), mecha(32, 2, -1))
