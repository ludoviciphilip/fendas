"""Mago Viajante, corte feminino: chapéu remendado com a lua de prata, capa curta nos ombros presa por uma meia-lua,
corpete trançado, mangas fofas e luvas compridas, cinto com bolsas e pergaminho e saia de andares roídos."""
from magos_kit import *
from magos_f_kit import *
from mago_viajante import ROXO, ROXO2, ROXO3, ROXOC, AZROXO, RM, roxo, roido, chapeu_


def lua_prata(cs, cy, r, z, peca, osso, A, e=.45):
    def t(f, s, y):
        d = math.hypot(s - cs, y - cy)
        if f in ("north", "south") and (d > r or math.hypot(s - cs - r * .6, y - cy - r * .15) < r * .8): return None
        if f in ("up", "down", "east", "west"): return None
        return (hexc(PRATAC if y > cy else PRATA), True)
    bloco(A, peca, osso, (cs - r, cy - r, z), (cs + r, cy + r, z + e), t)


def monta(A):
    chapeu_(A, -1, lambda A: lua_prata(3.0, 32.6, 1.7, -5.85, "elmo", "head", A))
    def trancado(f, s, y):
        if abs(s) < 1.9 and y < 19.2:
            if abs(s) > 1.3: return hexc(ROXOC)
            return hexc("c9b48a") if abs(abs(s) - (y * 1.4 % 2.4 - 1.2) ** 2) < .35 else hexc("150c22")
    busto(A, ROXO2, ROXO, trancado)
    # capa curta dos ombros, com a meia-lua no peito
    dois(A, "peito", "body", (-5.0, 20.3, -3.65), (-.9, 24.5, -3.0), roido(roxo(ROXO2, 6), 20.3, 1.2, 3, ROXOC), [0, 0, 7], [-3, 24.3, -3])
    bloco(A, "peito", "body", (-5.0, 19.4, 2.55), (5.0, 24.55, 3.45), roido(roxo(ROXO2, 7), 19.4, 1.6, 5, ROXOC))
    dois(A, "peito", "rightArm", (-9.3, 20.8, -3.25), (-3.8, 25.0, 3.25), remendos(roido(roxo(ROXO2, 5), 20.8, 1.3, 15, ROXOC), [("north", -7.6, 22.4, 1.8, 1.8, RM[0])]))
    lua_prata(0, 23.2, 1.25, -4.15, "peito", "body", A)
    # mangas fofas no alto, justas e as luvas compridas
    dois(A, "peito", "rightArm", (-8.3, 16.8, -2.3), (-3.7, 24.3, 2.3), roxo(ROXO, 3, 2.4))
    dois(A, "peito", "rightArm", (-9.1, 17.2, -2.95), (-3.72, 20.2, 2.95), roido(roxo(ROXO, 4, 2.2), 17.2, .7, 21, ROXOC))
    dois(A, "peito", "rightArm", (-8.45, 12.6, -2.45), (-3.72, 17.6, 2.45), lambda f, s, y: hexc("37283f") if y > 17.0 or f == "up" else prega(hexc("1d1524"), s, y, 2.0))
    # cinto, bolsas e pergaminho
    cintura(A, lambda f, s, y: hexc("4a2e1e" if y < 13.2 else "63402a"), chapado("7a5236"))
    bloco(A, "peito", "body", (-.7, 12.6, -3.35), (.9, 14.5, -2.95), lambda f, s, y: hexc(PRATA2) if abs(s - .1) < .35 and 13.1 < y < 14 else hexc(PRATAC))
    bloco(A, "peito", "body", (3.0, 9.9, -5.0), (5.6, 13.2, -3.5), lambda f, s, y: hexc(PRATAC) if f == "north" and abs(s - 4.3) < .4 and 11.2 < y < 11.9 else hexc("4a2b1e" if y > 12.0 else "62392a"))
    bloco(A, "peito", "body", (-5.4, 10.2, -4.9), (-3.4, 12.8, -3.4), lambda f, s, y: hexc("6a4690" if y < 11.8 else "4f3173"))
    bloco(A, "peito", "body", (-3.1, 8.9, -5.1), (-1.8, 13.0, -4.1), lambda f, s, y: hexc("8a5a2c") if 10.7 < y < 11.5 else hexc("e6d09a" if y < 12.4 else "b89458"))
    pernas(A, ROXO3)
    botas(A, "3b2519", "4e3423", "1d1109", alto=4.0)

    def tier(y0, sem, h, sombra, manchas):
        def t(lado, x, y, m):
            corte = y0 + dente(x, sem, .9)
            if y < corte: return None
            if y < corte + .6: return tom(hexc(h), .2)
            for l, x0, a0, w, a, cor in manchas:
                if l == lado and x0 <= x < x0 + w and a0 <= y < a0 + a:
                    if x < x0 + .5 or x >= x0 + w - .5 or y < a0 + .5 or y >= a0 + a - .5: return hexc("c2ab82") if int((x + y + 40) * 2) % 4 == 0 else tom(hexc(cor), -.4)
                    return hexc(cor)
            q = prega(hexc(h), x + (5 if lado == "s" else 0), y, 2.6, sem)
            return tom(q, -.38) if y > sombra - .8 else q
        return t
    saia_baile(A, [((4.75, 2.85, 2.85), (5.9, 4.2, 4.3), 12.9, 8.2, tier(8.2, 1, ROXO, 99, [("f", -3.4, 9.6, 2.4, 2.2, RM[0])])),
                   ((6.1, 4.8, 4.8), (7.1, 5.6, 5.8), 9.4, 5.2, tier(5.2, 2, "421f68", 8.6, [("f", 1.8, 5.8, 2.4, 2.0, RM[2]), ("t", -3.0, 5.8, 2.6, 2.2, RM[1])])),
                   ((7.2, 6.2, 6.2), (8.2, 7.0, 7.2), 6.4, .3, tier(.3, 3, "351856", 5.6, [("f", -5.4, 1.4, 2.6, 2.4, RM[3]), ("s", -1.6, 1.8, 2.4, 2.4, RM[0]), ("t", 2.4, 1.6, 2.6, 2.4, RM[3])]))], "1c0c32")
    fecha(A)
