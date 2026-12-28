"""Arquimago da Corte, corte masculino: chapéu roxo com o anel de ouro flutuando na ponta, gola alta, estola de bordas
douradas em V, casaco do azul ao violeta aberto na frente sobre a túnica escura, punhos de ouro."""
from magos_kit import *

AZUL, VIOLETA, ESCURO, CHAPEU = "22369c", "70289a", "2a1256", "2f1458"


def corte(sem=0, larg=3.4, k=0.0):
    """o pano muda de azul, no alto, para violeta, na barra"""
    a, b = hexc(AZUL), hexc(VIOLETA)
    def t(f, s, y):
        c = mistura(b, a, (y - 4) / 17)
        if f == "up": return tom(c, .14)
        if f == "down": return tom(c, -.4)
        return tom(prega(c, s, y, larg, sem), k)
    return t


def chapeu_(A, lado=1, raio=7.4):
    chapeu(A, liso_pregas(CHAPEU, 3.2, 1), chapado("1e0c3c", .05), lado, aba=9.4)
    anel(A, 37.6, raio, cx=lado * .7)


def gola(A, frente_z=-2.6):
    """gola alta em leque, atrás e dos lados da cabeça (fora do cabelo), de borda dourada"""
    bloco(A, "peito", "body", (-5.2, 23.4, 4.9), (5.2, 27.6, 5.6), corte(3, 2.6, -.1))
    bloco(A, "peito", "body", (-5.4, 27.4, 4.8), (5.4, 28.2, 5.7), fio())
    bloco(A, "peito", "body", (-5.0, 22.6, 2.4), (5.0, 24.6, 5.2), corte(4))
    dois(A, "peito", "body", (-6.5, 23.6, -.6), (-5.4, 27.8, 4.9), corte(5, 2.4), [0, 0, 16], [-5.4, 23.8, 2])
    dois(A, "peito", "body", (-6.65, 27.6, -.75), (-5.25, 28.4, 5.0), fio(), [0, 0, 16], [-5.4, 23.8, 2])
    dois(A, "peito", "body", (-6.6, 23.6, -1.15), (-5.3, 27.8, -.45), fio(), [0, 0, 16], [-5.4, 23.8, 2])


def monta(A):
    chapeu_(A)
    # as pontas da gola, de frente, emoldurando o rosto
    dois(A, "peito", "body", (-8.2, 24.2, -.9), (-5.0, 29.6, -.2), corte(5, 2.0, .2), [0, 0, 17], [-5.0, 24.4, -.5])
    dois(A, "peito", "body", (-8.5, 29.2, -1.0), (-4.95, 30.3, -.1), fio(), [0, 0, 17], [-5.0, 24.4, -.5])
    dois(A, "peito", "body", (-8.6, 24.2, -1.05), (-7.6, 29.9, -.05), fio(), [0, 0, 17], [-5.0, 24.4, -.5])
    dois(A, "peito", "body", (-5.3, 24.2, -1.1), (-4.75, 29.4, -.0), fio(), [0, 0, 17], [-5.0, 24.4, -.5])
    def tronco(f, s, y):
        a = abs(s)
        if f == "north" and a < 1.7: return prega(hexc(ESCURO), s, y, 2.2)
        if f == "north" and a < 2.5: return (hexc(OUROC if a < 2.1 else OURO), True)
        return corte(1)(f, s, y)
    bloco(A, "peito", "body", (-4.45, 12.6, -2.6), (4.45, 24.3, 2.6), tronco)
    bloco(A, "peito", "body", (-4.6, 13.0, -2.8), (4.6, 14.8, 2.8), lambda f, s, y: hexc("4a2080" if y > 13.9 else "3a1668"))
    gola(A)
    # estola: duas abas largas em V, cada uma com a borda de ouro e o fio de dentro
    def aba_(x0, x1, y0, y1, z, ang, piv):
        def t(f, s, y):
            if s < x0 + .65 or y < y0 + .65: return (hexc(OUROC if y < y0 + .35 else OURO), True)
            if s > x1 - .55: return (hexc(OURO), True)
            if abs(y - (y0 + 1.7)) < .28 and x0 + 1.5 < s < x1 - 1: return (hexc("c49030"), True)
            return corte(2)(f, s, y)
        dois(A, "peito", "body", (x0, y0, z), (x1, y1, z + .7), t, [0, 0, ang], piv)
    aba_(-5.6, -1.4, 21.0, 24.7, -3.75, 0, None)
    aba_(-4.2, -.55, 18.6, 22.0, -3.45, 0, None)
    bloco(A, "peito", "body", (-.75, 17.6, -3.5), (.75, 18.9, -2.9), fio())
    bloco(A, "peito", "body", (-4.9, 20.4, 2.55), (4.9, 24.4, 3.3), lambda f, s, y: (hexc(OURO), True) if y < 21.1 else corte(6)(f, s, y))
    # mangas
    dois(A, "peito", "rightArm", (-8.35, 17.0, -2.4), (-3.7, 24.3, 2.4), corte(7, 2.8))
    dois(A, "peito", "rightArm", (-8.85, 14.0, -2.8), (-3.72, 18.0, 2.8), corte(8, 2.6))
    dois(A, "peito", "rightArm", (-9.05, 13.5, -3.0), (-3.7, 15.4, 3.0), lambda f, s, y: (hexc("b07818" if 14.3 < y < 14.7 and f != "up" else OUROC if y > 15.0 else OURO), True))
    dois(A, "peito", "rightArm", (-9.4, 22.0, -3.3), (-3.9, 25.1, 3.3), corte(9))
    dois(A, "peito", "rightArm", (-9.55, 21.5, -3.45), (-5.6, 22.3, 3.45), fio())
    dois(A, "peito", "rightArm", (-9.55, 24.5, -3.45), (-5.6, 25.3, -2.7), fio())
    # casaco comprido: frente aberta com duas bordas douradas
    pernas(A, ESCURO)
    def dentro(lado, x, y, m):
        if y < .5: return None
        if y < 1.3: return (hexc(OURO), True)
        return prega(hexc(ESCURO), x, y, 2.4)
    cone(A, "calca", (4.7, 2.85, 2.8), (5.8, 3.7, 3.9), dentro, 12.9, .3)
    def casaco(lado, x, y, m):
        abre = 1.6 + (12.9 - y) * .07
        if y < .6: return None
        if lado == "f":
            if abs(x) < abre: return None
            if abs(x) < abre + 1.1: return (hexc(OUROC if abs(x) < abre + .55 else OURO), True)
        if y < 1.7: return (hexc(OUROC if y > 1.15 else OURO), True)
        return corte(11)(lado, x, y)
    cone(A, "calca", (5.0, 3.15, 3.1), (6.9, 4.5, 4.9), casaco, 12.9, .5)
    botas(A, "2a1430", "3c1c48", "1a0c20", alto=3.4, fivela=OURO)
    fecha(A)
