"""Longo solto: risca ao meio, cortina emoldurando o rosto, duas mechas na frente e cascata em V nas costas."""
from pelo import *


def fio(sem, base):
    """mecha corrida: riscos só na vertical, sem nada que atravesse de lado a lado"""
    def t(f, u, v, W, H):
        if f == "up": return T[base - 1]
        if f == "down": return T[5]
        a = v / max(1, H - 1); r = acaso("fio", sem, f, u)
        n = base + (1 if u == 0 or r > .78 else 0) - (1 if u and r < .2 else 0)
        if u and .08 + .3 * r < a < .34 + .4 * r and r < .55: n -= 1        # brilho comprido
        if a > .8 + .17 * r: n += 1
        return T[max(0, min(5, n))]
    return t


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
        m((2.1, 29.1 - d / 2, -5.4 - d), (4.77 + d, 31.3, -4.6), mecha(11 + k, 3))
        # lado da cabeça: a borda junto ao rosto recua em três degraus
        m((4.55, 29.5 - d, -5.15), (5.42, 32.55, .95), mecha(2 + k, 3))
        m((4.67, 26.8 - d, -4.6), (5.52, 30.3, .8), mecha(34 + k, 3))
        m((4.565, 24.6 - d, -2.6), (5.36, 28.0, 2.2), mecha(4 + k, 3, 1))
        m((4.45, 23.4 - d, .7), (5.22, 31.6, 4.6), mecha(5 + k, 3))
        # mechas da frente, finas na vista de lado, por fora do peito
        m((3.15, 19.2 - 2 * d, -4.95), (4.65, 29.4, -4.1), mecha(15 + k, 3))
        m((3.35, 16.3 - 3 * d, -4.85), (4.35, 19.4, -3.9), mecha(19 + k, 2, 1), [0, 0, -4], [3.8, 19.4, -4.4])
        m((4.1, 21.6 + 2 * d, -4.7), (5.1, 25.6, -3.75), mecha(21 + k, 2, 1), [0, 0, 6], [4.6, 25.6, -4.2])
    # costas: mechas inteiras, da nuca à ponta, abrindo para trás conforme descem (volume cresce para baixo)
    for i, (x0, x1, y0, y1, z, abre, tom) in enumerate([
            (-5.6, -3.9, 18.3, 31.9, 5.15, 4.8, 3), (-4.05, -2.2, 14.9, 32.45, 5.6, 5.5, 2), (-2.35, .1, 16.6, 32.8, 5.2, 4.9, 3),
            (-.05, 1.55, 13.3, 32.6, 5.75, 5.3, 2), (1.4, 3.0, 15.8, 32.9, 5.3, 4.7, 3), (2.85, 4.4, 14.1, 32.35, 5.65, 5.6, 2),
            (4.25, 5.75, 19.4, 31.7, 5.05, 5.0, 3)]):
        s((x0, y0, 2.7 + .1 * (i % 3)), (x1, y1, z), fio(i, tom), [abre, 0, 0], [(x0 + x1) / 2, y1, 3.0])
    # pano de fios por trás das mechas: quando elas se afastam ao correr, aparece cabelo, e não as costas
    s((-5.0, 17.6, 3.35), (5.0, 31.2, 4.05), mecha(6, 3, 1), [5.0, 0, 0], [0, 31.2, 3.0])
