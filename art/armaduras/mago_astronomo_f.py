"""Astrônomo da Meia-Noite, corte feminino: chapéu de céu bordado com véus de estrelas dos lados, ombros em babados
azul-névoa, corpete justo, mangas em sino e saia de três andares aberta na frente sobre o forro do mapa das estrelas."""
from magos_kit import *
from magos_f_kit import *
from mago_astronomo import AZ, AZ2, AZ3, FORRO, azul, mapa, chapeu_

NEVOA, NEVOA2 = "56679a", "3d4c7c"


def veu(f, s, y):
    """tule escuro salpicado de estrelas, de barra recortada"""
    if f in ("up", "down"): return hexc("151c3c")
    if y < 22.4 + abs(((s + 40) % 2.4) - 1.2): return None
    q = estrela(s, y, 61, 2.3, .55)
    if q: return q
    return hexc("2a3560") if int((s + 40) * 2 + y * 2) % 4 == 0 else hexc("151c3c")


def monta(A):
    chapeu_(A)
    # véus: presos à aba, por fora do cabelo
    dois(A, "elmo", "head", (-7.4, 22.2, 1.0), (-6.9, 30.6, 5.4), veu)
    dois(A, "elmo", "head", (-6.9, 22.6, 5.6), (-2.6, 30.5, 6.1), veu)
    dois(A, "elmo", "head", (-7.2, 23.6, -1.6), (-5.9, 30.6, -1.1), veu)
    busto(A, AZ2, AZ, lambda f, s, y: (hexc(OURO), True) if abs(s) < .45 and int(y * 2) % 3 == 0 else None)
    # ombros caídos: dois babados azul-névoa que dão a volta no colo e nos braços
    dois(A, "peito", "body", (-4.85, 21.3, -3.75), (-.7, 23.2, -2.6), babado(NEVOA, 21.3, 2))
    bloco(A, "peito", "body", (-1.4, 21.0, -3.6), (1.4, 22.2, -2.6), babado(NEVOA2, 21.0, 3))
    bloco(A, "peito", "body", (-4.9, 21.2, 2.5), (4.9, 23.3, 3.4), babado(NEVOA, 21.2, 4))
    dois(A, "peito", "rightArm", (-9.2, 20.7, -3.3), (-3.8, 23.4, 3.3), babado(NEVOA, 20.7, 5))
    dois(A, "peito", "rightArm", (-9.55, 19.5, -3.55), (-4.3, 21.5, 3.55), babado(NEVOA2, 19.5, 6))
    mangas_sino(A, azul(7, .12, 3.4), azul(8, .2, 3.2, AZ3), fio(PRATA2, PRATA, False))
    cintura(A, liso_pregas(AZ3, 1.6), fio())
    pernas(A, FORRO)
    botas(A, "2a1c30", "3a2a44", "150e1a", alto=4.0)

    def tier(y0, sem, sombra):
        def t(lado, x, y, m):
            if y < y0 + dente(x, sem, .35): return None
            abre = .7 + (12.9 - y) * .2
            if lado == "f":
                if abs(x) < abre: return mapa(9)("north", x, y)
                if abs(x) < abre + .7: return (hexc(OURO), True)
            if y < y0 + .9: return hexc("0f1634")
            q = prega(hexc(AZ), x + (7 if lado == "s" else 0), y, 2.8, sem)
            if y > sombra - .9: q = tom(q, -.4)
            return estrela(x, y, sem + 70, 4.6, .14, ("c9a24a",)) or q
        return t
    saia_baile(A, [((4.75, 2.85, 2.85), (6.0, 4.3, 4.4), 12.9, 7.4, tier(7.4, 1, 99)),
                   ((6.3, 5.1, 5.1), (7.7, 6.1, 6.3), 8.6, 3.8, tier(3.8, 2, 7.6)),
                   ((8.0, 6.9, 6.9), (9.4, 7.8, 8.0), 5.0, .3, tier(.3, 3, 4.0))], "121a3a")
    fecha(A)
