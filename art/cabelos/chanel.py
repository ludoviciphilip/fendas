"""Chanel reto com franja: capacete de fios lisos, barra reta no queixo e franja reta acima dos olhos."""
from pelo import *


def monta(A):
    c = A.cabeca
    c((-4.9, 31.0, -4.9), (4.9, 33.0, 4.9), mecha(1, 5))                       # topo
    c((-4.1, 32.9, -4.1), (4.1, 33.5, 4.1), mecha(3, 5))
    c((-4.85, 28.7, -5.2), (4.85, 32.2, -4.4), mecha(0, 4))                    # franja, livre dos olhos
    for s in (-1, 1):
        x = lambda a, b: tuple(sorted((s * a, s * b)))
        a, b = x(4.55, 5.35); c((a, 23.6, -4.6), (b, 32.3, 4.7), mecha(2, 5))  # lados
        a, b = x(3.7, 5.5); c((a, 23.2, -5.35), (b, 29.4, -4.0), mecha(4, 4))  # pontas que emolduram o rosto
        a, b = x(4.6, 5.5); c((a, 22.9, -4.1), (b, 24.6, 4.9), mecha(2, 5, 1))     # barra, quase rente
    c((-4.9, 23.6, 4.5), (4.9, 32.3, 5.4), mecha(0, 5))                        # nuca
    c((-5.0, 22.9, 4.4), (5.0, 24.6, 5.55), mecha(0, 5, 1))
