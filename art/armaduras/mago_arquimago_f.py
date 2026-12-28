"""Arquimago da Corte, corte feminino: chapéu com o anel flutuante, gola em leque alta, corpete de galões de ouro,
mangas em sino de punho dourado, saia em sino do azul ao violeta sobre um painel escuro e cauda curta."""
from magos_kit import *
from magos_f_kit import *
from mago_arquimago import AZUL, VIOLETA, ESCURO, corte, chapeu_

OU = lambda: (hexc(OURO), True)


def monta(A):
    chapeu_(A, -1, 7.2)
    # gola em leque: atrás e dos lados, abrindo para fora
    bloco(A, "peito", "body", (-4.6, 23.6, 5.0), (4.6, 28.0, 5.6), corte(3, 2.4, -.12))
    bloco(A, "peito", "body", (-4.8, 27.8, 4.9), (4.8, 28.55, 5.7), fio())
    bloco(A, "peito", "body", (-4.6, 22.6, 2.4), (4.6, 24.6, 5.3), corte(4))
    def pena(f, s, y):
        return (hexc("7a34b0") if int((s + 40) * 1.2) % 3 else hexc("5a2490"))
    dois(A, "peito", "body", (-7.9, 23.4, -.4), (-4.9, 29.2, .3), pena, [0, 0, 24], [-4.9, 23.6, 0])
    dois(A, "peito", "body", (-8.15, 28.8, -.5), (-4.85, 29.85, .4), fio(), [0, 0, 24], [-4.9, 23.6, 0])
    dois(A, "peito", "body", (-8.25, 23.4, -.55), (-7.35, 29.5, .45), fio(), [0, 0, 24], [-4.9, 23.6, 0])
    dois(A, "peito", "body", (-6.4, 23.2, 2.0), (-5.0, 27.2, 4.9), corte(6, 2.2), [0, 0, 24], [-5.0, 23.4, 3])
    def galao(f, s, y):
        a = abs(s)
        v = max(.5, (y - 13.6) * .42)
        if v < a < v + .6: return (hexc(OURO), True)
        if a < v and y < 18.8: return (hexc(OUROC), True) if a < .4 and int(y * 2) % 4 == 0 else hexc(ESCURO)
    busto(A, ESCURO, "283498", galao)
    dois(A, "peito", "rightArm", (-8.9, 22.4, -2.9), (-3.85, 24.9, 2.9), corte(9))
    dois(A, "peito", "rightArm", (-9.05, 22.0, -3.05), (-4.4, 22.8, 3.05), fio())
    mangas_sino(A, corte(7, 2.6), corte(8, 2.4), lambda f, s, y: (hexc(OUROC if y > 14.0 else OURO), True))
    cintura(A, lambda f, s, y: hexc("431e86"), fio())
    pernas(A, ESCURO)
    botas(A, "2a1430", "3c1c48", "1a0c20", alto=3.6, fivela=OURO)

    a_, v_ = hexc(AZUL), hexc(VIOLETA)
    def saia(y0):
        def t(lado, x, y, m):
            if y < y0: return None
            if y < y0 + .8: return (hexc(OUROC if y < y0 + .4 else OURO), True)
            if lado == "f":
                abre = .9 + (12.9 - y) * .22
                if abs(x) < abre: return prega(hexc(ESCURO if y > 7 else "3c1668"), x, y, 2.4)
                if abs(x) < abre + .8: return (hexc(OURO), True)
            if lado != "s" and abs(abs(x) - m * .72) < .3: return (hexc("c49030"), True)          # os galões que descem com o pano
            return prega(mistura(v_, a_, (y - 2) / 10), x + (3 if lado == "s" else 0), y, 3.2)
        return t
    cone(A, "calca", (4.75, 2.85, 2.85), (6.4, 4.6, 4.8), saia(5.4), 12.9, 5.4)
    cone(A, "calca", (6.2, 4.4, 4.6), (9.0, 7.4, 7.6), saia(.3), 7.0, .3)
    # cauda: curta, para não entrar no chão nem nos degraus
    def cauda(f, s, y):
        if f == "up": return corte(13)("north", s, y)
        lim = 6.2 - .5 * max(0, abs(s) - 4)
        if y < .9 or abs(s) > lim: return (hexc(OURO), True) if y < .9 and abs(s) <= lim + .6 else None
        if abs(s) > lim - .7: return (hexc(OURO), True)
        return prega(mistura(v_, a_, (y - 2) / 10), s, y, 3.0)
    bloco(A, "peito", "cauda", (-6.2, 1.9, 7.3), (6.2, 6.2, 7.75), cauda)
    # o pano que liga a cauda à cintura: parado fica dentro da saia; montado, é o que impede a ponta de ficar solta no ar
    def liga(f, s, y):
        if abs(s) > 2.6 + (12.6 - y) * .42: return None
        return prega(mistura(v_, a_, (y - 2) / 10), s, y, 3.0)
    bloco(A, "peito", "cauda", (-5.6, .9, 2.5), (5.6, 12.7, 2.9), liga, [24, 0, 0], [0, 12.7, 2.7])
    for i, (z0, z1, y1, l) in enumerate(((6.8, 7.9, 3.4, 6.6), (7.7, 8.5, 1.9, 6.0))):
        bloco(A, "peito", "cauda", (-l, .45 + .05 * i, z0), (l, y1, z1), cauda)
    fecha(A)
