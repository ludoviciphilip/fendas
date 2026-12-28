"""Astrônomo da Meia-Noite, corte masculino: chapéu de céu bordado, murça de fios de ouro com dois fechos de prata,
túnica até o pé, casaco aberto na frente e manto longo com o mapa das estrelas no forro."""
from magos_kit import *

AZ, AZ2, AZ3, FORRO, FAIXA = "1e2c5e", "172248", "2b3f7c", "101a44", "2f6aa0"
ceu = hexc(AZ)


def azul(sem=0, chance=.42, passo=3.4, base=AZ, larg=3.2):
    c = hexc(base)
    def t(f, s, y):
        if f == "up": return tom(c, .12)
        if f == "down": return tom(c, -.4)
        return estrela(s, y, sem, passo, chance) or prega(c, s, y, larg, sem)
    return t


def mapa(sem=7):
    """o forro: constelações ligadas por fios"""
    c = hexc(FORRO)
    def t(f, s, y):
        q = estrela(s, y, sem, 2.4, .75, ("ffe28a", "7ff0ff", "ffffff"))
        if q: return q
        if abs(((s * .8 + y * .55 + 40) % 6.5) - 3) < .28 and acaso("ln", int((s + 40) / 3), int(y / 3)) > .45: return hexc("5668a8")
        return prega(c, s, y, 3.6)
    return t


def chapeu_(A, lado=-1):
    chapeu(A, azul(3, .55, 2.9), lambda f, s, y: hexc("4a331f") if f in ("up", "down") else hexc("7a5830" if int((s + 40) * 2) % 9 == 0 else "5a3e26"), lado)


def monta(A):
    chapeu_(A)
    # ---- tronco, fechos e faixa
    def peito(f, s, y):
        if f in ("north",) and abs(s) < 1.6: return estrela(s, y, 9, 2.6, .5) or hexc(FORRO)
        if f == "north" and abs(s) < 2.3: return (hexc(OURO), True)
        return azul(1, .3)(f, s, y)
    bloco(A, "peito", "body", (-4.45, 12.6, -2.6), (4.45, 24.3, 2.6), peito)
    bloco(A, "peito", "body", (-4.6, 12.9, -2.85), (4.6, 15.2, 2.85), chapado(FAIXA, -.02))
    bloco(A, "peito", "body", (-1.2, 12.4, -3.15), (1.2, 15.0, -2.8), lambda f, s, y: hexc("24507e") if abs(s) < .5 else hexc(FAIXA))
    # murça: dois panos caídos dos ombros, com o fio de ouro na barra, e os fechos de prata
    dois(A, "peito", "body", (-4.9, 20.6, -3.7), (-1.0, 24.6, -2.7), azul(4, .3), [0, 0, 9], [-3, 24.4, -3])
    dois(A, "peito", "body", (-5.05, 19.95, -3.85), (-1.0, 20.75, -2.75), fio(), [0, 0, 9], [-3, 24.4, -3])
    bloco(A, "peito", "body", (-4.9, 20.8, 2.55), (4.9, 24.5, 3.3), azul(5, .35))
    bloco(A, "peito", "body", (-5.0, 20.25, 2.6), (5.0, 20.95, 3.4), fio())
    dois(A, "peito", "body", (-3.0, 21.6, -4.45), (-1.0, 23.6, -3.75), lambda f, s, y: (hexc(PRATAC if y > 22.9 else PRATA), False)[0] if abs(s + 2) < .8 else hexc(PRATA2))
    bloco(A, "peito", "body", (-1.1, 22.3, -4.15), (1.1, 22.95, -3.9), chapado(PRATA2))
    # ---- mangas: sino com a boca bordada, e a meia capa do ombro
    dois(A, "peito", "rightArm", (-8.35, 17.0, -2.4), (-3.7, 24.3, 2.4), azul(11, .35, 2.8))
    dois(A, "peito", "rightArm", (-8.85, 13.9, -2.8), (-3.72, 18.2, 2.8), azul(12, .5, 2.6, AZ3))
    dois(A, "peito", "rightArm", (-9.0, 15.7, -2.95), (-3.74, 16.5, 2.95), chapado(FAIXA, .05))
    dois(A, "peito", "rightArm", (-9.05, 13.5, -3.0), (-3.7, 14.3, 3.0), fio())
    dois(A, "peito", "rightArm", (-9.3, 22.0, -3.3), (-3.9, 25.0, 3.3), azul(13, .3))
    dois(A, "peito", "rightArm", (-9.7, 20.6, -3.5), (-5.2, 22.5, 3.5), azul(14, .3, 3.0, AZ2))
    dois(A, "peito", "rightArm", (-9.85, 19.95, -3.65), (-5.15, 20.75, 3.65), fio())
    # ---- manto longo (balança com o passo): fora azul, dentro o mapa
    def manto(f, s, y):
        if f == "north": return mapa()(f, s, y)
        if y < 1.7 or abs(s) > 6.2 + (23 - y) * .13 - .7: return (hexc(OURO), True)
        return azul(21, .3, 3.8)(f, s, y)
    def pano_capa(y0, y1, meia, z0):
        bloco(A, "peito", "capa", (-meia, y0, z0), (meia, y1, z0 + .55), lambda f, s, y: manto(f, s, y) if abs(s) <= 6.2 + (23 - y) * .13 else None)
    pano_capa(.9, 23.6, 9.3, 3.45)
    for l in (-1, 1):   # as duas dobras das pontas: de lado, o manto tem corpo
        for x0, x1, topo, z0 in ((5.2, 6.8, 22.0, 2.2), (6.8, 8.2, 14.0, 2.6), (8.0, 9.2, 7.6, 3.0)):
            xs = sorted((l * x0, l * x1))
            bloco(A, "peito", "capa", (xs[0], .9 + .1 * z0, z0), (xs[1], topo, 3.55), lambda f, s, y: (hexc(OURO), True) if y < 2.0 else azul(22, .3)(f, s, y))
    # ---- túnica até o pé: por dentro o azul escuro estrelado, por fora o casaco aberto
    pernas(A, FORRO)
    def tunica(lado, x, y, m):
        if y < .5: return None
        if y < 1.4: return (hexc(OURO), True)
        if lado == "f": return estrela(x, y, 31, 2.7, .6) or prega(hexc(FORRO), x, y, 2.6)
        return prega(hexc(AZ2), x, y, 3.0)
    cone(A, "calca", (4.7, 2.85, 2.8), (6.0, 3.8, 4.0), tunica, 12.9, .3)
    def casaco(lado, x, y, m):
        abre = 1.7 + (12.9 - y) * .09
        if y < .9: return None
        if lado == "f":
            if abs(x) < abre: return None
            if abs(x) < abre + .9: return (hexc(OUROC if abs(x) < abre + .45 else OURO), True)
        if y < 1.8: return (hexc(OURO), True)
        if lado == "f":
            q = meia_lua(abs(x), y, abre + 2.2, 6.4, 1.2)
            if q: return q
        sem = 41 if lado == "s" else 43
        return estrela(x, y, sem, 3.0, .55) or prega(hexc(AZ), x, y, 3.3, sem)
    cone(A, "calca", (5.0, 3.15, 3.1), (7.1, 4.5, 4.8), casaco, 12.9, .5)
    botas(A, alto=3.6)
    fecha(A)
