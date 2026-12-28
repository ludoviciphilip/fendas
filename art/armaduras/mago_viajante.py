"""Mago Viajante, corte masculino: chapéu roxo remendado de aba roída, pelerine em farrapos, capa curta, túnica costurada
com pano de outras cores, cinto com bolsas e pergaminho."""
from magos_kit import *

ROXO, ROXO2, ROXO3, ROXOC, AZROXO = "4b2673", "36195a", "251040", "67388f", "3c2c6c"
RM = ("6e4668", "55503a", "3b4f74", "7c4f86")      # remendos: vinho, oliva, azul, lilás


def roxo(h=ROXO, sem=0, larg=3.0, ouro=0.0):
    c = hexc(h)
    def t(f, s, y):
        if f == "up": return tom(c, .12)
        if f == "down": return tom(c, -.4)
        if ouro:
            q = estrela(s, y, sem + 5, 3.6, ouro, ("d9a640", "e8bc55"))
            if q: return q
        q = prega(c, s, y, larg, sem)
        return tom(q, -.1) if acaso("m", sem, int((s + 40) / 1.5), int(y / 1.5)) > .82 else q
    return t


def roido(base, borda, fundo=1.8, sem=0, debrum=None):
    """corta dentes desiguais na barra que fica em `borda`"""
    def t(f, s, y):
        d = acaso("r", sem, int((s + 40) * 1.0), f in ("east", "west")) * fundo
        if f == "down": return None
        if y < borda + d: return None
        if debrum and y < borda + d + .6: return hexc(debrum)
        return base(f, s, y)
    return t


def chapeu_(A, lado=-1, enfeite=None):
    feltro = remendos(roxo(ROXO, 2, 2.6), [("north", -3.6, 33.3, 2.4, 2.2, RM[0]), ("*", 1.0, 36.4, 2.2, 2.0, RM[3]), ("north", 2.0, 32.0, 2.4, 1.8, RM[0]),
                                            ("up", -8.0, -3.0, 3.0, 2.6, RM[0]), ("south", -2.0, 33.5, 3.0, 2.2, RM[1]), ("east", -1, 34, 2.5, 2.2, RM[2]), ("west", -2, 32.5, 2.5, 2.2, RM[3])])
    chapeu(A, feltro, chapado(ROXO3, .06), lado, aba=9.6, enfeite=enfeite)
    # aba roída: farrapos pendurados
    for x, z, l, h in ((-9.4, -4.6, 1.2, 1.4), (-7.2, -6.6, 1.6, .9), (-3.0, -9.6, 1.0, 1.1), (4.6, -9.7, 1.4, 1.7), (7.8, -6.3, 1.0, 1.0), (9.0, 1.0, .8, 1.5), (-9.6, 3.0, .8, 1.0), (2.0, 9.0, 1.4, 1.3)):
        bloco(A, "elmo", "head", (x, 30.5 - h, z), (x + l, 30.55, z + .6), roxo(ROXO2, 8))


def monta(A):
    chapeu_(A)
    costura = [("north", -4.0, 20.0, 2.4, 2.6, RM[0]), ("north", 1.3, 17.0, 2.2, 2.4, RM[1]), ("north", -3.0, 15.4, 1.8, 1.8, RM[3]),
               ("south", -3.0, 16.0, 3.0, 3.0, RM[1]), ("south", .8, 20.0, 2.6, 2.4, RM[2])]
    def tronco(f, s, y):
        if f == "north" and abs(s) < .5: return hexc(ROXO3)
        if f == "north" and abs(s) < 1.3: return hexc(ROXOC)
        return remendos(roxo(AZROXO, 1, ouro=.12), costura)(f, s, y)
    bloco(A, "peito", "body", (-4.45, 12.6, -2.6), (4.45, 24.3, 2.6), tronco)
    # pelerine em duas voltas roídas
    bloco(A, "peito", "body", (-4.9, 21.8, -3.35), (4.9, 24.55, 3.35), roxo(ROXO, 4))
    dois(A, "peito", "body", (-5.3, 19.4, -3.75), (-.6, 23.2, -2.85), remendos(roido(roxo(ROXO2, 6), 19.4, 1.5, 3, ROXOC), [("north", -3.8, 20.8, 2.0, 1.8, RM[3])]), [0, 0, 11], [-3, 23, -3])
    bloco(A, "peito", "body", (-5.1, 18.2, 2.7), (5.1, 23.0, 3.3), roido(roxo(ROXO2, 7), 18.2, 2.0, 5, ROXOC))
    # cinto, fivela, bolsas e o pergaminho
    bloco(A, "peito", "body", (-4.75, 13.0, -2.95), (4.75, 14.8, 2.95), lambda f, s, y: hexc("4a2e1e" if y < 13.4 or y > 14.4 else "63402a"))
    bloco(A, "peito", "body", (-.2, 12.8, -3.3), (2.0, 15.0, -2.9), lambda f, s, y: hexc(PRATA2) if .4 < s < 1.4 and 13.4 < y < 14.4 else hexc(PRATAC))
    bloco(A, "peito", "body", (2.6, 11.0, -4.4), (5.2, 14.4, -2.9), lambda f, s, y: hexc(PRATAC) if f == "north" and abs(s - 3.9) < .4 and 12.3 < y < 13 else hexc("4a2b1e" if y > 13.1 else "62392a"))
    bloco(A, "peito", "body", (-4.9, 10.8, -4.3), (-2.6, 13.6, -2.9), lambda f, s, y: hexc("4f3173" if y > 12.5 else "6a4690"))
    bloco(A, "peito", "body", (-1.95, 9.6, -4.05), (-.55, 14.0, -3.0), lambda f, s, y: hexc("8a5a2c") if 11.6 < y < 12.4 else hexc("e6d09a" if y < 13.4 else "b89458"))
    bloco(A, "peito", "body", (-2.15, 13.45, -4.2), (-.35, 14.1, -2.9), chapado("a87c42"))
    bloco(A, "peito", "body", (-2.15, 9.3, -4.2), (-.35, 9.95, -2.9), chapado("a87c42"))
    bloco(A, "peito", "body", (4.6, 10.4, -1.4), (5.5, 14.0, 1.0), chapado("55351f"))
    # capa curta, de barra roída
    bloco(A, "peito", "capa", (-5.6, 7.0, 3.45), (5.6, 23.4, 3.95), remendos(roido(roxo(ROXO3, 9, 3.6), 7.0, 3.2, 9), [("south", -3.6, 11.0, 2.8, 2.8, RM[0]), ("south", 1.4, 16.0, 2.4, 2.4, RM[2])]))
    bloco(A, "peito", "capa", (-6.3, 9.6, 3.0), (-4.9, 23.0, 3.6), roido(roxo(ROXO2, 10), 9.6, 2.6, 11))
    bloco(A, "peito", "capa", (4.9, 10.6, 3.05), (6.3, 23.0, 3.65), roido(roxo(ROXO2, 12), 10.6, 2.6, 13))
    # mangas: largas, com punho dobrado e remendos
    dois(A, "peito", "rightArm", (-8.35, 17.0, -2.4), (-3.7, 24.3, 2.4), remendos(roxo(AZROXO, 3, 2.8), [("north", -7.2, 18.6, 2.0, 2.2, RM[0]), ("east", -1.2, 20, 2.2, 2.2, RM[2])]))
    dois(A, "peito", "rightArm", (-8.8, 13.9, -2.75), (-3.72, 18.0, 2.75), remendos(roxo(AZROXO, 4, 2.6, .15), [("south", -7.0, 14.6, 2.2, 2.0, RM[1])]))
    dois(A, "peito", "rightArm", (-9.0, 13.5, -2.95), (-3.7, 15.0, 2.95), roxo(ROXO2, 2))
    dois(A, "peito", "rightArm", (-9.1, 21.6, -3.15), (-3.9, 24.9, 3.15), roido(roxo(ROXO, 5), 21.6, 1.2, 15, ROXOC))
    # túnica: escura por dentro, aberta na frente, com remendos e a barra roída
    pernas(A, ROXO3)
    def dentro(lado, x, y, m):
        if y < .4: return None
        return prega(hexc(ROXO3 if lado == "f" else ROXO2), x, y, 2.6)
    cone(A, "calca", (4.7, 2.85, 2.8), (5.8, 3.7, 3.9), dentro, 12.9, .4)
    def manto(lado, x, y, m):
        if y < 1.0 + acaso("tb", int((x + 40) * 1.0), lado) * 1.8: return None
        if lado == "f":
            abre = .5 + max(0, 9 - y) * .3
            if abs(x) < abre: return None
            if abs(x) < abre + .6: return hexc(ROXOC)
        for l, x0, y0, w, h, cor in (("f", -4.6, 6.6, 2.2, 2.4, RM[0]), ("f", 2.0, 2.8, 2.4, 2.6, RM[3]), ("f", 2.4, 8.6, 1.8, 1.8, RM[2]),
                                      ("t", -3.4, 3.4, 3.0, 2.8, RM[1]), ("t", 1.4, 7.0, 2.4, 2.4, RM[0]), ("s", -2.4, 4.2, 2.6, 2.6, RM[3])):
            if l == lado and x0 <= x < x0 + w and y0 <= y < y0 + h:
                if x < x0 + .5 or x >= x0 + w - .5 or y < y0 + .5 or y >= y0 + h - .5: return hexc("c2ab82") if int((x + y + 40) * 2) % 4 == 0 else tom(hexc(cor), -.4)
                return hexc(cor)
        q = estrela(x, y, 23, 3.8, .22, ("d9a640", "e8bc55"))
        if q: return q
        return prega(hexc(AZROXO if y > 6 else ROXO), x, y, 3.0, 2)
    cone(A, "calca", (5.0, 3.15, 3.1), (6.7, 4.4, 4.6), manto, 12.9, .8)
    botas(A, alto=3.8)
    fecha(A)
