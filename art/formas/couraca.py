"""4. Pele de couraça: casco em placas sobrepostas, como de tatu, por cima do corpo do jogador: larga nos ombros e afinando até a
cintura, com chifres de touro (saem dos lados da testa, abrem para fora e curvam para cima e para a frente, base escura e grossa,
ponta clara). Fica por fora da armadura (que vai até ~1,3 px do corpo nas peças grandes)."""
from base import *

CASCO = ("5f4d38", "46372a", "7a6447", "2a2019")
LABIO = "b9a67c"


def casco(semente=0, curva=.42, quina=False):
    """uma escama: abaulada (clara no alto do meio, escura nas beiras), manchas tortas e a barra de baixo recortada em curva,
    com um lábio de osso fosco. `curva` = quanto da altura o recorte come nos cantos; `quina` arredonda também em cima"""
    c, s, l, fundo = (hexc(h) for h in CASCO)
    lab = hexc(LABIO)

    def p(f, u, v, W, H):
        if f == "down": return None
        if f == "up":
            return tom(l if acaso("t", semente, u // 2, v // 2) > .66 else c, .06)
        x = abs((u + .5) / W * 2 - 1)                                  # 0 no meio, 1 na beira
        fim = H - int(round(curva * H * x * x))                         # a barra sobe para os cantos
        if v >= fim: return None
        if quina and v < int(round(.3 * H * x * x)): return None
        r = acaso("h", semente, (u + v // 3) // 2, v // 3)
        col = l if x < .34 and v < H * .5 else s if x > .72 else c
        col = tom(col, -.07) if r < .25 else tom(col, .05) if r > .82 else col
        if v == fim - 1 and H > 3: return tom(lab, -.05 - .3 * x)
        if v == fim - 2 and H > 4: return fundo
        if v == 0: col = tom(col, -.3)                                  # enfiada debaixo da escama de cima
        return col
    return p


corno = chifre("3a2b1f", "d8c99f")   # a quilha das costas
# chifre de touro em quatro trechos da raiz à ponta: (cor de perto, cor de longe, grossura, sobra na emenda)
TOURO = [(chifre("2e2016", "58422d"), 3.0, .4), (chifre("58422d", "9c8661"), 2.4, .35), (chifre("9c8661", "dccda4"), 1.8, .3),
         (chifre("dccda4", "f6edd4"), 1.15, .2)]
osso_ = osso("cbbb94", semente=5)
musgo = pelo("2c3a1e 3d5028 546b34 7f9a4c", barra=3, semente=31, ponta=.35)
couro = pelo("3b2a1d 4d3723 62462c 7d5d3a", barra=3, semente=17, ponta=.15)


def monta(A):
    A.osso("root", None, (0, 0, 0))
    A.osso("waist", "root", (0, 12, 0))
    A.osso("body", "waist", (0, 24, 0))
    A.osso("head", "body", (0, 24, 0))
    A.par_osso("rightArm", "body", (-5, 22, 0))
    A.par_osso("rightLeg", "root", (-1.9, 12, 0))

    # ---- costas: quatro fileiras que afinam, cada uma com a escama do meio e duas abas viradas para os flancos
    A.box("body", (-3.8, 20, 3.4), (3.8, 26.6, 5.8), casco(1, .3, quina=True), [14, 0, 0])
    A.par("body", (-7.4, 20.6, 2), (-2.8, 25.8, 4.2), casco(2, .55, quina=True), [8, -28, -10])
    A.box("body", (-3.3, 16.6, 3.8), (3.3, 22, 6), casco(3), [2, 0, 0])
    A.par("body", (-6.4, 17.2, 2.4), (-2.4, 21.4, 4.4), casco(4, .55), [0, -30, -6])
    A.box("body", (-2.8, 13.4, 3.4), (2.8, 18.4, 5.4), casco(5), [-10, 0, 0])
    A.par("body", (-5.2, 14, 2.2), (-1.8, 17.8, 4), casco(6, .6), [-8, -32, -4])
    A.box("body", (-2.1, 10.4, 2.8), (2.1, 15, 4.6), casco(7, .7), [-18, 0, 0])
    A.box("body", (-4, 24.4, 1.6), (4, 27.2, 4.4), casco(8, .5, quina=True), [30, 0, 0])      # a gola atrás da nuca
    for y, z, h, lado in ((24.4, 5.8, 3.2, 1.9), (20.4, 6, 2.8, 1.7), (16.6, 5.6, 2.2, 1.4)):      # quilha de ossos curtos
        A.seg("body", (0, y - 1, z - .6), (0, y + h * .45, z + h * .75), lado, lado, afia(corno), .2)
    # peito: dois peitorais abaulados e duas lâminas na barriga
    A.par("body", (-5.2, 18.6, -4.3), (-.1, 24, -3), casco(9, .5), [-6, 16, 0])
    A.box("body", (-3.6, 15.8, -4), (3.6, 19.6, -2.9), casco(10, .55), [-4, 0, 0])
    A.box("body", (-2.8, 13, -3.8), (2.8, 16.8, -2.7), casco(11, .65))
    A.box("body", (-5, 10, -3.4), (5, 13.4, 3.4), couro)

    # ---- ombros: três lâminas que descem pelo braço, cada uma mais caída e menor que a de cima
    A.par("rightArm", (-9.8, 22.6, -4), (-3.8, 26, 4), casco(12, .5, quina=True), [0, 0, -10])
    A.par("rightArm", (-10.6, 20.2, -3.5), (-6, 23.6, 3.5), casco(13, .55), [0, 0, -24])
    A.par("rightArm", (-10.6, 17.8, -2.9), (-7, 21, 2.9), casco(14, .6), [0, 0, -38])
    A.par("rightArm", (-9.5, 11.6, -3.1), (-7.4, 17, 3.1), casco(15, .5))
    A.box("leftArm", (4.6, 25.2, -2.6), (8.4, 26.8, 2.6), musgo, [0, 0, 12])

    # ---- pernas: só a aba da coxa e a caneleira
    A.par("rightLeg", (-5.6, 7.6, -2.4), (-3.8, 13, 2.4), casco(16, .55), [0, 0, -12])
    A.par("rightLeg", (-4.4, 2.8, -3.6), (-1, 8.6, -2.7), casco(17, .5, quina=True))

    # ---- cabeça: casquete em escamas, testeira de osso e chifres de touro
    A.box("head", (-3, 32.2, -5), (3, 34.2, 1.2), casco(18, .4), [6, 0, 0])
    A.box("head", (-2.6, 31.6, .6), (2.6, 33.6, 5), casco(19, .5), [18, 0, 0])
    A.par("head", (-5, 31.2, -4.4), (-2.2, 33.2, 3.4), casco(20, .4), [0, 0, 24])
    A.par("head", (-4.8, 30.4, -5.4), (-.2, 32.2, -4.4), osso_, [0, 0, -12])
    A.box("head", (-.9, 29.6, -5.8), (.9, 34, -4.8), pontudo(face(osso_, north=osso("cbbb94", semente=9))))
    curva = [(-3.6, 31.4, -2.3), (-6.5, 31.6, -2.5), (-8.4, 33.0, -3.1), (-9.0, 35.2, -4.1), (-8.6, 36.9, -5.2)]
    for (tinta, g, sobra), perto, longe in zip(TOURO, curva, curva[1:]):
        A.par_seg("head", longe, perto, g, g, tinta, sobra)   # o primeiro ponto é o topo da textura: a cor clara fica na ponta


def clipes():
    # o resto do corpo é o do jogador, com as animações dele; aqui só a cabeça baixa da investida
    investida = clipe(.6, {"head": {"r": {0: [0, 0, 0], .08: [30, 0, 0], .42: [32, 0, 0], .6: [0, 0, 0]}}})
    respira = clipe(3.2, {"rightArm": {"r": onda(3.2, (0, 0, 2.2), 0, (0, 0, 3))}, "leftArm": {"r": onda(3.2, (0, 0, -2.2), 0, (0, 0, -3))}}, loop=True)
    return {"laco": {"respira": respira}, "estado": {}, "golpe": {"investida": investida}}
