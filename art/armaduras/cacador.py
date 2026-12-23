"""Caçador: capuz fundo com a máscara de crânio de pássaro, gola de penas, placas de osso, casaco de abas longas
e uma única asa roxa de pontas laranja pendurada no ombro direito (x negativo).

A asa fica no osso `body`: acima do ombro ela passa por cima do braço (y > 25.6) e, dali para baixo, fica toda em
x <= -9.3. O braço só gira dentro de x -9.0..-3.7, então não a atravessa nem andando nem golpeando."""
from kit import *

CAPUZ, COURO1, COURO2 = "241c1f", "33282a", "453633"
OSSO, OSSO2, OSSO3 = "c3b497", "9c8b70", "d9cdb2"
ROXO, ROXO2, ROXO3, LARANJA = "46285e", "2f1b42", "593878", "a8502a"
forro, casaco = pano("1b1517", 4), pano(COURO1, 6, 1)
capuz = placa(CAPUZ, "2e2226", .16, 2)
osso, osso2 = placa(OSSO, "a8957a", .14, 3), placa(OSSO2, "7a6a55", .14, 4)


def penas(cor=ROXO, sem=0, ponta=.3, dente=7, larg=2):
    """fileira de penas lado a lado: risco escuro entre elas, ponta laranja e barra em degraus"""
    tons = [hexc(ROXO), hexc(cor), hexc(ROXO3), hexc(cor)]
    def t(f, u, v, W, H):
        if f == "down": return None                        # senão sobra um fio solto embaixo dos dentes
        k = (u + sem) // larg
        c = tons[int(acaso("p", sem, k) * 4) % 4] if f != "up" else hexc(cor)
        if f == "up":
            return tom(hexc(LARANJA), -.1) if acaso("t", sem, u // larg, v // 3) > .86 else tom(c, .08 if (u + sem) % larg == 0 else -.14)
        corte = round(acaso("c", sem, f in ("east", "west"), k) * min(dente, H * .45))
        fim = H - corte
        if v >= fim: return None
        m = acaso("m", sem, k, (v + k * 2) // 4)
        if m > .78: c = tom(c, .09)
        elif m < .22: c = tom(c, -.16)
        if H > 5 and v >= fim - max(2, H * ponta * (.5 + acaso("l", sem, k))):
            c = hexc(LARANJA)
            if v >= fim - 2: c = tom(c, .14)
        if larg > 1 and (u + sem) % larg == larg - 1: c = tom(c, -.34)
        if v < 2: c = tom(c, -.2)
        return c
    return t


def monta(A):
    c, p = A.caixa, A.par
    # ---- capuz: paredes abertas na frente, rosto fundo na sombra
    c("elmo", "head", (-4.55, 23.8, -4.3), (4.55, 31.9, 4.55), liso("08060a"))
    c("elmo", "head", (-5.3, 31.8, -5.6), (5.3, 33.4, 5.0), capuz)
    p("elmo", "head", (-5.4, 24.4, -5.5), (-4.1, 32.0, 4.9), capuz)
    c("elmo", "head", (-5.1, 24.0, 4.0), (5.1, 31.9, 5.3), capuz)
    c("elmo", "head", (-3.9, 32.9, -2.6), (3.9, 34.0, 4.0), capuz)
    p("elmo", "head", (-4.3, 30.6, -5.75), (-2.4, 32.0, -5.0), capuz)             # cantos da abertura
    p("elmo", "head", (-4.8, 23.6, -5.3), (-2.8, 25.4, -3.0), capuz)
    # ---- crânio de pássaro: testa, órbitas e o bico que desce para a frente
    cranio = desenho([".lllllllll.", "lllllllllll", "kkkbbbbbkkk", "kkkkbbbkkkk", "kkkkbbbkkkk", "bkkbbbbbkkb",
                      "bbbbbbbbbbb", " bdbbbbbdb ", "  bbbbbbb  ", "  b b b b  "],
                     {"k": "0b080a", "l": OSSO3, "b": OSSO, "d": OSSO2}, base=osso2)
    c("elmo", "head", (-3.3, 25.0, -5.2), (3.3, 31.2, -4.3), por(osso2, north=cranio))
    c("elmo", "head", (-2.0, 29.7, -5.7), (2.0, 31.0, -5.1), osso)
    c("elmo", "head", (-1.25, 26.3, -6.6), (1.25, 29.6, -5.1), osso)
    c("elmo", "head", (-.95, 25.9, -8.1), (.95, 28.6, -6.5), placa(OSSO3, OSSO, .1, 5))
    c("elmo", "head", (-.7, 25.4, -9.3), (.7, 27.6, -8.0), osso)
    c("elmo", "head", (-.45, 24.3, -9.6), (.45, 26.2, -8.9), osso2)
    # ---- casaco e costelas de osso
    c("peito", "body", (-4.45, 13.0, -2.65), (4.45, 24.35, 2.65), por(casaco, up=forro))
    for i, (y, x) in enumerate(((20.6, 3.0), (18.7, 2.8), (16.8, 2.5), (14.9, 2.1))):
        c("peito", "body", (-x, y, -3.45 + i * .1), (x, y + 1.35, -2.55), osso)
    c("peito", "body", (-.6, 14.8, -3.7), (.6, 22.4, -3.0), osso2)
    p("peito", "body", (-4.6, 14.0, -3.15), (-3.0, 21.0, -2.55), placa(COURO2, CAPUZ, .1, 6))
    c("peito", "body", (-4.9, 12.5, -3.35), (4.9, 14.3, 3.35), couro("2c2022"))
    c("peito", "body", (-.9, 12.3, -3.85), (.9, 14.5, -3.2), placa("78706c"))
    # ---- gola de penas, em três voltas
    c("peito", "body", (-4.9, 22.4, -3.6), (4.9, 24.6, 3.8), penas(ROXO2, 3, .25, 3))
    c("peito", "body", (-4.8, 20.6, -4.5), (-.2, 24.0, -3.5), penas(ROXO, 1, .4, 4), [0, 0, -12], [-2.5, 24, -4])
    c("peito", "body", (.2, 20.9, -4.4), (4.8, 24.0, -3.4), penas(ROXO, 5, .4, 4), [0, 0, 12], [2.5, 24, -4])
    c("peito", "body", (-4.6, 17.8, 3.3), (4.6, 24.0, 4.3), penas(ROXO2, 9, .3, 6))
    # manto do ombro esquerdo (acompanha o braço)
    c("peito", "leftArm", (3.9, 23.3, -3.6), (9.6, 25.4, 3.6), penas(ROXO, 11, .3, 2))
    c("peito", "leftArm", (4.4, 20.2, -4.0), (10.2, 24.0, -3.0), penas(ROXO3, 13, .45, 5), [0, 0, 8], [7, 24, -3.5])
    c("peito", "leftArm", (8.6, 19.8, -3.1), (10.0, 24.2, 3.4), penas(ROXO, 15, .4, 5), [0, 0, 10], [8.8, 24.2, 0])
    # braços
    p("peito", "rightArm", (-8.5, 15.6, -2.4), (-3.7, 24.2, 2.4), casaco)
    p("peito", "rightArm", (-9.0, 12.8, -2.75), (-3.75, 17.2, 2.75), placa(COURO2, CAPUZ, .12, 8))
    p("peito", "rightArm", (-8.8, 11.5, -2.5), (-3.8, 13.0, 2.5), couro("241b1d"))
    c("peito", "leftArm", (8.6, 13.4, -1.5), (9.45, 18.6, 1.5), osso)
    # ---- a asa: raiz sobre o ombro e três andares de penas, cada vez mais compridos e abertos
    c("peito", "body", (-12.4, 25.6, -2.8), (-4.9, 27.6, 3.8), penas(ROXO, 21, .2, 0))
    c("peito", "body", (-11.2, 27.4, -1.8), (-5.4, 28.8, 3.0), penas(ROXO3, 23, .2, 0))
    # telhas sobrepostas (x de dentro, x de fora, y de baixo, y de cima, z0, z1, abertura): cada andar cobre o
    # começo do de baixo e recua um pouco, para a asa varrer para trás vista de lado
    andares = ((-9.35, -13.4, 20.8, 26.8, -3.8, .8, -10), (-9.35, -13.0, 21.6, 26.4, .5, 5.0, -8),
               (-9.35, -13.8, 14.8, 23.2, -2.9, 1.6, -5), (-9.35, -13.2, 16.0, 23.8, 1.3, 6.6, -7),
               (-9.35, -13.0, 9.4, 17.8, -1.4, 2.9, -3), (-9.35, -12.6, 10.6, 18.6, 2.6, 7.8, -5),
               (-9.35, -12.2, 4.6, 12.4, .4, 4.6, -2), (-9.35, -12.0, 6.4, 13.6, 4.3, 8.6, -4),
               (-9.35, -11.4, 1.8, 7.8, 2.6, 7.0, -2))
    for i, (x1, x0, y0, y1, z0, z1, rz) in enumerate(andares):
        c("peito", "body", (x0, y0, z0), (x1, y1, z1), penas((ROXO, ROXO3, ROXO2, ROXO)[i % 4], 31 + i * 2, .24, 6), [0, 0, rz], [x1, y1, z0])
    # dobra da asa que aparece de frente e de costas (sempre por fora de x -9.3: o braço passa ali)
    for i, (x0, x1, y0, y1, z, rz) in enumerate((
            (-14.4, -10.6, 17.6, 25.6, -3.9, -12), (-14.0, -10.4, 10.6, 19.6, -2.8, -7),
            (-14.0, -10.0, 16.0, 26.0, 4.6, -11), (-13.4, -10.2, 8.0, 18.6, 6.4, -6))):
        c("peito", "body", (x0, y0, z), (x1, y1, z + .65), penas((ROXO3, ROXO, ROXO, ROXO2)[i], 41 + i * 3, .24, 8), [0, 0, rz], [x1, y1, z])
    # pontas soltas da gola
    c("peito", "body", (-4.3, 18.8, -4.95), (-2.6, 22.2, -4.45), penas(ROXO3, 61, .55, 4), [0, 0, -22], [-3.4, 22.2, -4.7])
    c("peito", "body", (2.6, 19.2, -4.9), (4.3, 22.2, -4.4), penas(ROXO3, 63, .55, 4), [0, 0, 22], [3.4, 22.2, -4.6])
    # ---- abas longas do casaco, abertas na frente
    c("calca", "body", (-4.4, 11.4, -2.5), (4.4, 12.9, 2.5), forro)
    c("calca", "rightLeg", (-4.3, .4, -2.3), (.22, 12.35, 2.3), forro)
    c("calca", "leftLeg", (-.22, .45, -2.22), (4.3, 12.3, 2.22), forro)
    p("calca", "saia_r", (-4.8, 5.0, -3.3), (-1.7, 12.8, -2.8), rasgado(pano(COURO1, 6), 6, 3, 2), [0, 0, -4], [-3, 12.8, -3])
    p("calca", "saia_r", (-1.9, 6.8, -3.0), (-.1, 12.4, -2.65), rasgado(pano("241c1e", 4), 6, 5, 1))
    p("calca", "saia_r", (-5.35, 3.0, -2.9), (-4.7, 12.6, 3.0), rasgado(pano(COURO1, 5, 2), 8, 7, 2), [0, 0, -8], [-4.7, 12.6, 0])
    p("calca", "saia_r", (-5.0, 2.0, 2.85), (-.04, 12.5, 3.3), rasgado(pano(COURO2, 7), 9, 12, 2))
    p("calca", "saia_r", (-5.9, 1.6, -.6), (-5.4, 10.4, 2.4), penas(ROXO2, 81, .3, 6), [0, 0, -7], [-5.4, 10.4, 1])
    # ---- joelheiras de osso e bota
    p("bota", "rightLeg", (-4.45, 0, -2.55), (-.6, 5.8, 2.55), placa(COURO1, CAPUZ, .14, 9))
    p("bota", "rightLeg", (-4.8, 5.4, -3.7), (-.45, 8.6, 2.75), placa(COURO2, CAPUZ, .1))
    p("bota", "rightLeg", (-4.6, 5.6, -4.45), (-.65, 8.4, -3.6), osso)
    p("bota", "rightLeg", (-4.0, 8.2, -4.2), (-1.2, 9.3, -3.3), osso2)
    p("bota", "rightLeg", (-3.6, 4.6, -4.1), (-1.6, 5.8, -3.2), osso2)
    p("bota", "rightLeg", (-4.6, 0, -4.2), (-.55, 1.5, 2.7), couro("241b1c"))
