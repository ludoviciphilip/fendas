"""Raspado: laterais e nuca rentes (placa fina pontilhada), volume só em cima, jogado para a direita do personagem com uma mecha longa."""
from pelo import *


def rente(sem):
    """fios curtíssimos: pontilhado de 1 pixel nos tons escuros"""
    def t(f, u, v, W, H):
        r = acaso("rente", sem, f, u, v); g = acaso("g", sem, f, u // 3, v // 3)
        n = 4 if g > .12 else 3
        if r > .86: n -= 1
        elif r < .3: n += 1
        return T[max(3, min(5, n))]
    return t


def monta(A):
    c = A.cabeca
    for s in (-1, 1):                              # degraus encostados (sem sobrepor) no mesmo plano
        def placa(y0, y1, z0, z1, sem):
            x = sorted((s * 4.55, s * 4.65)); c((x[0], y0, z0), (x[1], y1, z1), rente(sem + (s > 0)))
        placa(29.4, 31.9, -4.72, 4.55, 1)          # têmpora
        placa(27.9, 29.4, -4.6, 4.55, 3)
        placa(26.4, 27.9, -2.6, 4.55, 5)
        placa(24.3, 26.4, -.6, 4.55, 7)
    c((-4.65, 24.3, 4.55), (4.65, 31.8, 4.67), rente(9))           # nuca raspada
    c((-1.2, 30.0, -4.62), (4.87, 31.8, -4.53), rente(12))        # linha da testa raspada
    # volume de cima, em camadas; as claras (claro<0) pegam a luz
    c((-4.8, 31.3, -4.85), (4.75, 33.1, 4.8), mecha(11, 3, -1, True))
    c((-4.3, 32.9, -4.3), (3.6, 33.9, 3.9), mecha(12, 3, -1, True))
    c((-3.6, 33.7, -3.7), (2.4, 34.5, 2.7), mecha(13, 3, -1, True))
    c((3.3, 30.9, -4.98), (5.05, 32.4, 4.35), mecha(14, 3, 0, True))        # borda do lado esquerdo
    c((-5.25, 30.2, -4.5), (-3.9, 32.7, 3.4), mecha(15, 3, 0, True))       # degraus caindo para a direita
    c((-5.65, 28.9, -4.6), (-4.75, 31.5, 1.3), mecha(16, 3, 0))
    c((-6.0, 27.6, -5.05), (-4.85, 30.4, -1.5), mecha(17, 2, 0))
    # franja penteada: diagonal que desce para a direita, sem tocar os olhos
    c((-1.0, 31.0, -5.3), (3.9, 33.0, -4.5), mecha(18, 3, -1, True), (0, 0, 8))
    c((-3.2, 30.2, -5.55), (1.0, 33.2, -4.6), mecha(19, 2, -1), (0, 0, 20))
    c((-4.9, 29.1, -5.4), (-2.4, 33.0, -4.4), mecha(20, 2, 0), (0, 0, 14))
    # mecha longa ao lado do rosto, em três pontas
    c((-5.4, 26.4, -5.2), (-3.75, 31.4, -4.25), mecha(21, 2, 0))
    c((-5.75, 24.9, -4.9), (-4.35, 29.3, -3.6), mecha(22, 2, 1))
    c((-4.9, 23.3, -5.05), (-3.7, 26.8, -4.1), mecha(23, 2, 0), (0, 0, -6))
    # atrás: o topo desce em ponta do lado direito
    c((-4.95, 29.6, 3.6), (2.4, 32.6, 5.3), mecha(24, 3, -1, True))
    c((-5.15, 28.3, 4.7), (.9, 30.3, 5.45), mecha(25, 3, -1))
    c((-4.3, 27.0, 4.8), (-.6, 28.6, 5.2), mecha(26, 2, -1))
    c((-3.2, 25.6, 4.9), (-1.5, 27.2, 5.05), mecha(27, 2, -1))
    c((1.6, 30.7, 4.4), (4.5, 32.2, 5.1), mecha(28, 2, 0))
