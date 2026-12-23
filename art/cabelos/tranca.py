"""Trança: cabelo volumoso repartido de lado, juntado atrás da orelha esquerda, trança grossa em espinha sobre o ombro esquerdo (+X)."""
from pelo import *

OURO, OURO_E = hexc("e0b040"), hexc("9a7224")


def fita(f, u, v, W, H): return OURO_E if v == H - 1 or f == "down" or u == 0 else OURO


def monta(A):
    c = A.cabeca
    # volume em degraus
    c((-5.0, 30.9, -4.7), (5.0, 33.0, 4.9), mecha(1, 4))
    c((-4.4, 32.8, -4.2), (4.3, 33.8, 4.4), mecha(3, 4))
    c((-3.0, 33.6, -2.9), (2.6, 34.45, 3.2), mecha(5, 3))
    # franja repartida à esquerda dela: varre para os dois lados, sempre acima dos olhos
    c((-4.7, 30.2, -5.45), (.9, 32.6, -4.5), mecha(7, 3), [0, 0, 9], [.9, 32.4, -5.0])
    c((.75, 30.7, -5.25), (4.6, 32.75, -4.4), mecha(9, 3), [0, 0, -13], [.9, 32.6, -4.8])
    c((-5.2, 28.8, -5.3), (-3.3, 31.4, -4.3), mecha(11, 3))
    c((3.45, 28.7, -5.15), (5.15, 31.2, -4.2), mecha(13, 3, 1))
    c((-5.45, 26.4, -5.0), (-3.75, 29.4, -3.7), mecha(15, 2))
    c((3.85, 26.8, -4.85), (5.35, 29.1, -3.55), mecha(17, 2))
    # lados em gomos desencontrados
    for k in (-1, 1):
        def m(de, ate, tinta, k=k):
            x0, x1 = sorted((k * de[0], k * ate[0])); c((x0, de[1], de[2]), (x1, ate[1], ate[2]), tinta)
        d = .13 if k > 0 else 0
        m((4.55, 28.2 + d, -4.4), (5.55 + d, 32.3 + d, -.9), mecha(19 + k, 3))
        m((4.77, 25.0 - d, -3.0 - d), (5.3 + d, 28.6, -.4), mecha(21 + k, 3, 1))
        m((4.66, 27.0 - d, -1.1), (5.8 + d, 31.4 - d, 2.7), mecha(23 + k, 3))
        m((4.46, 24.3 + d, -.6), (5.42 + d, 27.4, 3.3), mecha(25 + k, 3, 1))
        m((4.56, 25.2 + d, 2.4), (5.2 + d, 31.9, 4.65), mecha(27 + k, 3))
    # costas: massa e mechas torcidas descendo para a orelha esquerda
    c((-4.9, 25.0, 4.5), (4.9, 32.4, 5.5), mecha(2, 4))
    c((-4.0, 28.2, 5.2), (3.6, 31.6, 6.05), mecha(4, 3))
    c((-4.3, 24.4, 4.9), (.2, 27.2, 5.85), mecha(6, 3, 1))
    c((-1.6, 26.8, 5.35), (4.4, 28.8, 6.3), mecha(8, 3, deitado=True), [0, 0, -24], [1.4, 27.8, 5.8])
    c((.4, 24.6, 5.1), (5.3, 26.6, 6.15), mecha(10, 3, deitado=True), [0, 0, -30], [2.8, 25.6, 5.6])
    c((2.9, 23.7, 3.4), (5.6, 26.2, 5.4), mecha(12, 3, 1), [0, 0, 14], [4.2, 25, 4.4])
    # raiz da trança: atrás e abaixo da orelha, vindo para a frente
    c((3.6, 23.5, .6), (5.85, 25.9, 3.9), mecha(14, 3))
    c((3.3, 22.9, -2.4), (5.65, 25.3, 1.1), mecha(16, 3, 1), [14, 0, 0], [4.5, 24.1, -.6])
    c((2.6, 22.4, -4.75), (5.6, 24.9, -2.0), mecha(18, 3))
    # gomos em espinha: pares cruzados, cada vez mais finos
    for i, (x, y, w) in enumerate([(3.7, 22.45, 1.0), (3.4, 20.85, .95), (3.15, 19.3, .88), (3.0, 17.85, .8)]):
        for k in (-1, 1):
            cx, cy = x + k * .95 * w, y - (.35 if k > 0 else -.35)
            z = (-5.55, -5.8, -5.6, -5.2)[i] + (.3 if k > 0 else 0)
            c((cx - 1.4 * w, cy - .8 * w, z), (cx + 1.4 * w, cy + .8 * w, (-3.65, -3.77, -3.71, -3.63)[i] - (0 if k > 0 else .14)),
              mecha(30 + 2 * i + k, 3, 0 if k < 0 else 1, deitado=True), [0, 0, k * 38], [cx, cy, -4.4])
    c((1.95, 15.7, -5.05), (3.85, 17.0, -3.7), fita)
    c((2.05, 14.2, -4.9), (3.1, 15.85, -3.85), mecha(40, 2), [0, 0, -8], [2.6, 15.85, -4.4])
    c((2.85, 14.6, -4.75), (3.75, 15.8, -3.75), mecha(42, 2, 1), [0, 0, 11], [3.3, 15.8, -4.2])
    c((2.35, 13.4, -4.65), (3.25, 14.5, -3.95), mecha(44, 2, 1))
