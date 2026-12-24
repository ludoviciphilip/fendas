"""4. Pele de couraça: placas de casco e chifres curvos sobre o corpo do jogador; silhueta larga. Fica por fora da armadura
(que vai até ~1,3 px do corpo nas peças grandes)."""
from base import *

CASCO = ("5b4a36", "3a2e22", "8a7554")


def casco(semente=0, borda="c9b98e"):
    """um escudo de casco por face: anéis de crescimento tortos, quilha clara no meio e beira de osso só embaixo"""
    c, s, l, b = (hexc(h) for h in (*CASCO, borda))

    def p(f, u, v, W, H):
        if f == "down": return tom(s, -.2)
        if f in ("north", "south", "up") and W > 7:   # placas largas: dois escudos lado a lado
            meio = W // 2
            if u == meio or u == meio - 1: return tom(l, .08 if u < meio else -.18)
            u, W = (u, meio - 1) if u < meio else (u - meio - 1, W - meio - 1)
        dx, dy = (u + .5) / W * 2 - 1, (v + .5) / H * 2 - 1.3
        r = (dx * dx + (dy * .8) ** 2) ** .5 + .16 * acaso("h", semente, u // 2, v // 2)
        col = l if r < .28 else c if r < .62 else s if r < .8 else tom(c, .05) if r < 1.08 else s
        if f == "up": col = tom(col, .14)
        elif v >= H - 1 and H > 2: col = b if u % 4 else tom(b, -.3)
        elif v == 0: col = tom(col, .12)
        return col
    return p


corno = chifre("3a2b1f", "e0d2ac")
osso_ = osso("d2c39c", semente=5)
musgo = pelo("2c3a1e 3d5028 546b34 7f9a4c", barra=3, semente=31, ponta=.35)
couro = pelo("3b2a1d 4d3723 62462c 7d5d3a", barra=2, semente=17, ponta=.15)


def monta(A):
    A.osso("root", None, (0, 0, 0))
    A.osso("waist", "root", (0, 12, 0))
    A.osso("body", "waist", (0, 24, 0))
    A.osso("head", "body", (0, 24, 0))
    A.par_osso("rightArm", "body", (-5, 22, 0))
    A.par_osso("rightLeg", "root", (-1.9, 12, 0))

    # ---- costas: carapaça em três placas sobrepostas, a de cima maior
    A.box("body", (-7, 19, 2.6), (7, 26.4, 6.2), casco(1), [10, 0, 0])
    A.box("body", (-6.2, 15, 3), (6.2, 20.6, 7), casco(2), [-4, 0, 0])
    A.box("body", (-5, 11.6, 2.6), (5, 16.4, 6.2), casco(3), [-16, 0, 0])
    A.box("body", (-4.4, 24.6, 1.4), (4.4, 27.6, 5), casco(4), [24, 0, 0])          # gola de casco atrás da nuca
    for y, z, h in ((24, 6, 6), (19, 7.2, 5), (14.4, 6.6, 4)):                         # espinhos de osso na linha do meio
        A.seg("body", (0, y, z - .8), (0, y + h * .55, z + h * .6), 2, 2, corno, .4)
    A.par("body", (-7.6, 22.4, 2.2), (-3.6, 25.6, 4.4), musgo, [0, 0, 12])
    # peito: placa dupla e uma correia de couro
    A.box("body", (-5.8, 18.4, -4.5), (5.8, 23.8, -3), casco(5), [-6, 0, 0])
    A.box("body", (-4.4, 14.8, -3.9), (4.4, 19.2, -2.9), casco(6))
    A.box("body", (-6, 9.4, -3.6), (6, 13.8, 3.6), couro)

    # ---- ombreiras enormes e braçadeiras
    A.par("rightArm", (-12.4, 21, -4.2), (-4.6, 26.4, 4.2), casco(7), [0, 0, 14])
    A.par("rightArm", (-12.8, 18.2, -3.6), (-8.2, 22.4, 3.6), casco(8), [0, 0, 8])
    A.par_seg("rightArm", (-9.4, 25.4, 0), (-12.2, 29.4, 1), 2.4, 2.4, corno, .5)
    A.par_seg("rightArm", (-12.1, 29.2, 1), (-12.6, 32.4, 1.4), 1.3, 1.3, corno, .2)
    A.par("rightArm", (-9.8, 11.4, -3.4), (-6.6, 17.2, 3.4), casco(9))
    A.par_seg("rightArm", (-9.2, 16.4, 1.4), (-11.4, 19.2, 3.4), 1.4, 1.4, corno, .3)

    # ---- pernas
    A.par("rightLeg", (-4.8, 3, -4), (-.9, 8.4, -2.9), casco(10))
    A.par("rightLeg", (-6, 7.6, -2.6), (-4.2, 13, 2.6), casco(11), [0, 0, -10])
    A.par("rightLeg", (-4.4, 8.4, -4.4), (-1.6, 10.8, -3.6), osso_)

    # ---- cabeça: testeira de osso e chifres de carneiro, grossos, que descem e voltam para a frente
    A.par("head", (-5.4, 30.6, -5.6), (-.2, 33, -4.4), osso_, [0, 0, -13])
    A.box("head", (-1.2, 29.2, -6), (1.2, 34.6, -4.8), pontudo(face(osso_, north=osso("d2c39c", semente=9))))
    A.box("head", (-4, 32.6, -5.2), (4, 34, 3), casco(12))
    A.par_seg("head", (-3.8, 31.6, -2.2), (-8.6, 32, -1.4), 3.8, 3.8, corno)      # chifres de touro antigo: para fora, sobem e apontam à frente
    A.par_seg("head", (-8.6, 32, -1.4), (-11.8, 34.6, -2.6), 3.2, 3.2, corno)
    A.par_seg("head", (-11.8, 34.6, -2.6), (-12.4, 38.4, -4.8), 2.4, 2.4, corno)
    A.par_seg("head", (-12.4, 38.4, -4.8), (-11.2, 40.6, -7.8), 1.4, 1.4, corno, .3)


def clipes():
    # o resto do corpo é o do jogador, com as animações dele; aqui só a cabeça baixa da investida
    investida = clipe(.6, {"head": {"r": {0: [0, 0, 0], .08: [30, 0, 0], .42: [32, 0, 0], .6: [0, 0, 0]}}})
    respira = clipe(3.2, {"rightArm": {"r": onda(3.2, (0, 0, 2.2), 0, (0, 0, 3))}, "leftArm": {"r": onda(3.2, (0, 0, -2.2), 0, (0, 0, -3))}}, loop=True)
    return {"laco": {"respira": respira}, "estado": {}, "golpe": {"investida": investida}}
