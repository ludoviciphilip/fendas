"""Netherite: quase preta, legível pelo fio claro das bordas. Chifres em degraus, fendas em brasa e capa rasgada."""
from kit import *

N, NE, NC = "352f2e", "272222", "453d3b"      # metal, sombra, fio
ESC, CAPA = "231b19", "29231f"                 # roupa de baixo, capa
BRASA, FAISCA = "a8461c", "e07a2c"


def breu(h=N, semente=0, fio=.14):
    """metal escuro: manchas largas, fio claro em cima e dos lados para a silhueta ler de noite, um pouco de queimado"""
    c = hexc(h)
    def p(f, u, v, W, H):
        r = acaso("n", semente, f, W, H, u // 3, v // 2)
        col = tom(c, .07) if r > .78 else tom(c, -.14) if r < .24 else c
        if acaso("z", semente, f, u // 2, v // 2, W) < .05: col = hexc("47291f")
        col = tom(col, .10) if f == "up" else tom(col, -.34) if f == "down" else tom(col, -.14) if v > H * .7 else col
        if W > 2 and H > 2:
            if v == 0: col = tom(col, fio)
            elif v == H - 1: col = tom(col, -.45)
            elif u in (0, W - 1): col = tom(col, -.28)
        return col
    return p


def fenda(base, linhas):
    """brasa de 1 pixel desenhada à mão: 'b' brilha, 'f' é a faísca clara, 'k' a moldura escura"""
    def p(f, u, v, W, H):
        l = linhas[min(v * len(linhas) // H, len(linhas) - 1)]
        ch = l[min(u * len(l) // W, len(l) - 1)]
        if ch == "b": return (hexc(BRASA), True)
        if ch == "f": return (hexc(FAISCA), True)
        if ch == "k": return hexc("0e0a0a")
        return base(f, u, v, W, H)
    return p


def farrapo(h=CAPA, fundo=0, semente=0, passo=2):
    """capa: pregas quase apagadas e barra em dentes compridos"""
    c = hexc(h)
    def p(f, u, v, W, H):
        if fundo and f == "down": return None
        if fundo and f != "up":
            lado = f in ("east", "west")
            corte = round(acaso("t", semente, lado, u // passo) * fundo) + round(acaso("u", semente, lado, u) * 3)
            if v >= H - corte: return None
        k = (u + semente + v // 8) % 5
        col = tom(c, .06) if k == 1 else tom(c, -.20) if k == 4 else c
        if acaso("s", semente, u // 3, v // 3, W) < .15: col = tom(col, .05)
        return col
    return p


def pernas(c, peca, de, ate, tinta):
    """forro das duas pernas até passar do meio (a skin não aparece andando); o esquerdo .07 maior, para não piscar"""
    c(peca, "rightLeg", de, ate, tinta)
    c(peca, "leftLeg", (-ate[0], de[1] + .05, de[2] - .07), (-de[0], ate[1] + .05, ate[2] + .07), tinta)


def monta(A):
    c, p = A.caixa, A.par
    m, m2, m3 = breu(), breu(NE, 3), breu(NC, 5)
    roupa = pano(ESC, 5)
    # ---- elmo: fechado, fenda em T, crista baixa e brasa nas faces
    VISOR = ["." * 18] * 7 + ["..kkkkkkkkkkkkkk.."] * 5 + [".....kkkkkkkk....."] * 6
    LADO = ["..........", "..........", "..........", "..........", "......b...", ".....bf...", "....bb....", "....b.....", "..........", ".........."]
    c("elmo", "head", (-4.55, 23.9, -4.45), (4.55, 32.4, 4.55), por(m2, north=desenho(VISOR, {"k": "050303"}, base=m2), lados=fenda(m2, LADO)))
    p("elmo", "head", (-5, 24, -5.1), (-1.75, 27.8, -4), m)                          # faces
    p("elmo", "head", (-2.2, 24.12, -5.35), (-1.4, 28.6, -4.6), m3)                     # borda da fenda
    p("elmo", "head", (-4.95, 28.5, -5.2), (-.7, 29.6, -4.4), m3)                    # sobrancelha
    c("elmo", "head", (-4.3, 29.5, -5), (4.3, 32.2, -4.4), m)                        # testa
    c("elmo", "head", (-.8, 27.8, -5.65), (.8, 33, -4.9), m3)                        # nasal
    c("elmo", "head", (-3.8, 32.4, -4), (3.8, 33.3, 4), m)
    c("elmo", "head", (-1.2, 33.2, -5.1), (1.2, 34.1, 4.9), m3)                      # crista
    c("elmo", "head", (-.8, 24.2, 4.4), (.8, 33, 5.15), m)
    # ---- chifres: cinco degraus que saem da têmpora, sobem e viram para dentro
    chifre = lambda s: breu(N, s, .20)
    p("elmo", "head", (-6.1, 28.2, -1.9), (-4.4, 31.4, 1.7), chifre(1))
    p("elmo", "head", (-7.6, 29.7, -1.5), (-5.8, 33, 1.3), chifre(2))
    p("elmo", "head", (-8, 32.6, -1.15), (-6.3, 35, .95), chifre(3))
    p("elmo", "head", (-7.5, 34.8, -.9), (-6, 36.6, .7), chifre(4))
    p("elmo", "head", (-6.7, 36.4, -.6), (-5.6, 38.2, .4), breu(NC, 6, .26))
    # ---- couraça em três placas com brasa nas juntas, colar e fivela
    PEITO = ["..................", "b................b", ".b..............b.", "..bf..........fb..", "....bb......bb....",
             "......bbbfbb......", "........b.........", "........b.........", "..................", ".................."]
    VENTRE = ["...bbbbffbbbb...", "................", "................", "................", "................", "..bb........bb..", "................", "................"]
    BAIXO = ["............", "..........b.", ".........b..", "b.......bf..", ".b......b...", "..b........."]
    c("peito", "body", (-4.45, 13, -2.55), (4.45, 24.2, 2.55), roupa)
    c("peito", "body", (-4.6, 18.4, -3.2), (4.6, 23.6, 3.1), por(m, north=fenda(m, PEITO)))
    c("peito", "body", (-.65, 18.6, -3.6), (.65, 20.8, -3.15), m3)
    c("peito", "body", (-3.5, 15.8, -3.45), (3.5, 18.5, 2.95), por(m2, north=fenda(breu(N, 8), VENTRE)))
    c("peito", "body", (-4.1, 14.4, -2.95), (4.1, 17.2, 2.9), por(m2, north=fenda(m2, BAIXO)))
    c("peito", "body", (-4.75, 12.9, -3.35), (4.75, 14.9, 3.3), m)
    c("peito", "body", (-1.9, 12.4, -4), (1.9, 15.6, -3.3), m3)
    c("peito", "body", (-1.1, 13, -4.35), (1.1, 14.9, -3.95), m2)
    c("peito", "body", (-4.3, 23.4, -3.7), (4.3, 24.8, 3.7), m2)
    # ---- capa: cai dos ombros, abre para os lados e termina em dentes
    c("peito", "capa", (-6.4, 3.4, 3.75), (6.4, 23.9, 4.25), farrapo(CAPA, 9, 1))
    c("peito", "capa", (-6.8, 21, 3.2), (6.8, 24.4, 5), farrapo(CAPA, 2, 4))
    p("peito", "capa", (-9.6, 3.2, 3.4), (-5.6, 20, 3.85), farrapo("221d1a", 11, 7), [0, 0, -9], [-5.8, 20, 3.6])
    p("peito", "capa", (-12.2, 3.6, 3.2), (-8.6, 14, 3.6), farrapo("1d1917", 9, 12), [0, 0, -9], [-8.6, 14, 3.4])
    # ---- ombreiras pesadas em três degraus, braçais em anéis
    p("peito", "rightArm", (-9, 23.4, -3), (-4.9, 26.1, 3), m)
    p("peito", "rightArm", (-10.1, 21.2, -3.5), (-4.35, 23.8, 3.5), m)
    p("peito", "rightArm", (-10.6, 20, -3.8), (-4.25, 21.5, 3.8), m2)
    p("peito", "rightArm", (-5.6, 23.7, -3.3), (-4.85, 26.6, 3.3), m3)
    p("peito", "rightArm", (-6.8, 20.3, -4.4), (-4.1, 23.4, -3.55), m3)
    p("peito", "rightArm", (-8.5, 15, -2.4), (-3.78, 24.3, 2.4), roupa)
    p("peito", "rightArm", (-9.3, 17.6, -2.95), (-3.58, 19.4, 2.95), m2)
    p("peito", "rightArm", (-9.2, 13.2, -2.85), (-3.46, 17, 2.85), m2)
    p("peito", "rightArm", (-9.6, 15.7, -3.2), (-3.7, 17.2, 3.2), m3)
    p("peito", "rightArm", (-9.5, 13, -3.1), (-3.58, 14.4, 3.1), m3)
    p("peito", "rightArm", (-9.9, 14.2, -1.2), (-9.1, 16.6, 1.2), fenda(m, ["....", ".bb.", ".bk.", "...."]))
    p("peito", "rightArm", (-8.8, 11.4, -2.6), (-3.85, 13.1, 2.6), m)
    # ---- calça: pano rasgado na frente, escarcelas com filete de brasa
    c("calca", "body", (-4.4, 11.6, -2.45), (4.4, 14, 2.45), roupa)
    pernas(c, "calca", (-4.2, .4, -2.25), (.32, 12.1, 2.25), roupa)
    ESCARCELA = ["......", "......", "......", "......", "......", "b.....", "b.....", "bk....", "bfbbk.", "......"]
    p("calca", "saia_r", (-2, 6.4, -3.3), (-.02, 13.2, -2.75), farrapo("332c28", 5, 3))
    p("calca", "saia_r", (-5.2, 7.6, -3.55), (-1.8, 13.2, -2.5), por(m2, north=fenda(m, ESCARCELA)), [0, 0, -5], [-1.8, 13.2, -3])
    p("calca", "saia_r", (-5.35, 7.6, -2.45), (-4.45, 13.1, 2.6), m2, [0, 0, -6], [-4.45, 13.1, 0])
    p("calca", "saia_r", (-5.5, 7.55, -1.8), (-5.2, 8, 2), (lambda f, u, v, W, H: (hexc(BRASA), True)), [0, 0, -6], [-4.45, 13.1, 0])
    p("calca", "saia_r", (-4.9, 8, 2.5), (-.8, 13, 3.1), m2)
    # ---- joelho, greva e sapato pesado
    pernas(c, "bota", (-4.3, .15, -2.4), (.38, 6, 2.4), roupa)
    p("bota", "rightLeg", (-4.5, .8, -2.85), (-.4, 5.6, 2.7), m)
    p("bota", "rightLeg", (-4.3, 6, -3.6), (-.7, 9, -2.35), m3)
    p("bota", "rightLeg", (-4.65, 5.3, -3.15), (-.3, 6.3, 2.95), por(m2, north=fenda(m2, ["........", ".....bbk", "........"])))
    p("bota", "rightLeg", (-4.75, 2.6, -1.2), (-4.4, 4, 2.9), m3)
    p("bota", "rightLeg", (-4.6, 0, -3.4), (-.35, 1.9, 3), m2)
    p("bota", "rightLeg", (-4.45, -.05, -4.5), (-.5, 1.2, -3.3), m3)
