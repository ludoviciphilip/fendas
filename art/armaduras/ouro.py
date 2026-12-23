"""Ouro: guarda de honra. Placas gravadas, crista branca alta em leque e pano branco rasgado."""
from kit import *

O, OE, OC = "8d702f", "6b5222", "b09244"        # ouro velho: base, sombra, fio
PANO, DOBRA, SOMBRA = "c3bba7", "a2977f", "2a2117"  # pano branco, dobra, roupa de baixo

ARABESCO = ["........", "..c..e..", ".cec.c..", "..c..ece", ".....c..", ".e.c....", "ece..cc.", ".c..c..e"]


def gravado(h=O, semente=0):
    """placa lavrada: arabesco em claro e escuro dentro de um friso"""
    c = hexc(h)
    def p(f, u, v, W, H):
        base = tom(c, -.10) if acaso("g", semente, f, u // 3, v // 3, W) < .28 else c
        if 1 < u < W - 2 and 1 < v < H - 2:
            ch = ARABESCO[(v + semente) % 8][(u + semente) % 8]
            base = tom(c, .24) if ch == "c" else tom(c, -.30) if ch == "e" else base
        col = _face(base, f, v, H)
        if W > 3 and H > 2:
            if v == H - 1 or u in (0, W - 1): col = tom(col, -.45)
            elif v == 0: col = tom(col, .25)
        return col
    return p


def _face(c, f, v, H):
    return tom(c, .16) if f == "up" else tom(c, -.36) if f == "down" else tom(c, .08) if v < H * .25 else tom(c, -.18) if v > H * .72 else c


def trapo(h=PANO, fundo=0, semente=0, dobra=5):
    """pano branco: pregas verticais, barra suja e rasgada"""
    c, d = hexc(h), hexc(DOBRA)
    def p(f, u, v, W, H):
        if fundo and f == "down": return None
        if fundo and f != "up":
            lado = f in ("east", "west")
            if v >= H - round(acaso("t", semente, lado, u // 2) * fundo) - (1 if acaso("u", semente, lado, u) < .4 else 0): return None
        k = (u + semente + (v // 9)) % dobra
        col = tom(c, .12) if k == 1 else d if k == dobra - 1 else c
        q = acaso("s", semente, u // 2, v // 3, W)
        if q < .2 + .2 * v / H: col = tuple((3 * a + b) // 4 for a, b in zip(col, hexc("7a6440" if q < .1 else "8d836c")))
        if v > H * .68: col = tom(col, -.12)
        return _face(col, f, v, H) if f in ("up", "down") else col
    return p


def pernas(c, peca, de, ate, tinta):
    """forro das duas pernas até passar do meio (a skin não aparece andando); o esquerdo .07 maior, para não piscar"""
    c(peca, "rightLeg", de, ate, tinta)
    c(peca, "leftLeg", (-ate[0], de[1] + .05, de[2] - .07), (-de[0], ate[1] + .05, ate[2] + .07), tinta)


def monta(A):
    c, p = A.caixa, A.par
    ouro, ouro2, ouro3 = gravado(), gravado(OE, 3), gravado(OC, 5)
    fio, roupa, cinto = placa(OC, None, 0, 2), pano(SOMBRA, 5), couro("43311f")
    # ---- elmo fechado: fenda em T, nariz, faces salientes
    VISOR = ["." * 18]*7 + ["..kkkkk....kkkkk.."]*5 + ["......kkkkkk......"]*6
    c("elmo", "head", (-4.6, 23.9, -4.5), (4.6, 32.6, 4.6), por(ouro2, north=desenho(VISOR, {"k": "070504"}, base=ouro)))
    p("elmo", "head", (-4.9, 24, -5.2), (-1.55, 27.3, -4.4), ouro)                  # faces
    p("elmo", "head", (-4.95, 30, -5.1), (-.8, 32.7, -4.45), ouro3)                 # testa
    p("elmo", "head", (-4.95, 29.3, -5.3), (-1.1, 30.1, -3.6), fio)                 # sobrancelha
    c("elmo", "head", (-.85, 27.6, -5.55), (.85, 33, -4.8), fio)                    # nasal
    c("elmo", "head", (-3.7, 32.6, -3.9), (3.7, 33.4, 3.9), ouro)
    c("elmo", "head", (-1.25, 33.3, -3.6), (1.25, 34.3, 3.4), fio)                  # trilho da crista
    c("elmo", "head", (-4.9, 24, 3.4), (4.9, 25.1, 5.1), fio)                       # aba da nuca
    # leque de penas: da testa até a nuca, girando em volta do alto da cabeça
    for i, (ang, alto) in enumerate(((20, 37.4), (0, 38.1), (-20, 38.4), (-40, 38.4), (-60, 38.1), (-80, 37.7), (-100, 37.2), (-118, 36.5))):
        meia = 1 - .08 * (i % 2)
        c("elmo", "head", (-meia, 33.2, -1.05), (meia, alto, 1.05), trapo("cfc7b0" if i % 2 else "beb59d", 0, i, 3), [ang, 0, 0], [0, 31.2, .2])
    # ---- couraça em duas placas, gola de pano e cinto
    c("peito", "body", (-4.45, 13, -2.55), (4.45, 24.2, 2.55), roupa)
    c("peito", "body", (-4.6, 18.7, -3.15), (4.6, 23.6, 3.1), ouro)
    p("peito", "body", (-4.2, 19.3, -3.6), (-.1, 22.6, -3.1), ouro3)
    c("peito", "body", (-3.6, 15.3, -3), (3.6, 18.9, 2.95), ouro2)
    c("peito", "body", (-2.4, 15.7, -3.45), (2.4, 18.6, -2.9), ouro)
    c("peito", "body", (-4.75, 13.3, -3.3), (4.75, 15.4, 3.3), cinto)
    c("peito", "body", (-1.6, 12.9, -3.9), (1.6, 15.7, -3.25), ouro3)
    c("peito", "body", (-4.3, 21.9, -4.1), (4.3, 23.9, -3.2), trapo(PANO, 2, 4, 6))     # lenço em pregas
    c("peito", "body", (-3.1, 20.9, -3.95), (3.1, 22.2, -3.4), trapo(DOBRA, 2, 7, 4))
    c("peito", "body", (-4.6, 23.6, -3.6), (4.6, 24.75, 3.6), trapo(PANO, 0, 2, 4))
    c("peito", "body", (-4.2, 21, 3.15), (4.2, 23.9, 3.8), trapo(PANO, 3, 9, 6))
    # ---- ombreiras em dois degraus, pano caído, braçais com frisos
    p("peito", "rightArm", (-8.9, 23, -3), (-4.9, 25.6, 3), ouro3)
    p("peito", "rightArm", (-9.8, 21, -3.4), (-4.35, 23.2, 3.4), ouro)
    p("peito", "rightArm", (-10.25, 20.3, -3.6), (-4.25, 21.1, 3.6), fio)
    p("peito", "rightArm", (-6.2, 21.3, -4.1), (-4.1, 23.6, -3.35), ouro3)              # broche
    p("peito", "rightArm", (-5.4, 25.4, -2.6), (-4.85, 26.5, 2.6), fio)
    p("peito", "rightArm", (-9.1, 16.8, -3.05), (-3.7, 20.5, 3.05), trapo(PANO, 4, 5, 4))
    p("peito", "rightArm", (-8.5, 15, -2.4), (-3.58, 24.3, 2.4), roupa)
    p("peito", "rightArm", (-9.2, 13, -2.85), (-3.46, 17, 2.85), ouro)
    p("peito", "rightArm", (-9.55, 16.2, -3.2), (-3.52, 17.1, 3.2), fio)
    p("peito", "rightArm", (-9.45, 13.2, -3.1), (-3.58, 14.1, 3.1), fio)
    p("peito", "rightArm", (-8.8, 11.4, -2.6), (-3.85, 13.1, 2.6), ouro2)
    # ---- pano branco rasgado em quatro lados, preso às pernas
    c("calca", "body", (-4.4, 11.6, -2.45), (4.4, 14, 2.45), roupa)
    pernas(c, "calca", (-4.2, .4, -2.25), (.32, 12.1, 2.25), roupa)
    p("calca", "saia_r", (-5.1, 3.4, -3.25), (-1.05, 13.2, -2.7), trapo(PANO, 10, 1), [0, 0, -4], [-1.05, 13.2, -3])
    p("calca", "saia_r", (-2.5, 8.6, -3.55), (-.55, 13.1, -3.2), trapo("d0c9b6", 7, 4, 4))
    p("calca", "saia_r", (-5.15, 3.6, -2.95), (-4.5, 13.1, 2.95), trapo(PANO, 10, 8), [0, 0, -7], [-4.5, 13.1, 0])
    p("calca", "saia_r", (-5.2, 3.6, 2.65), (.02, 13.2, 3.2), trapo(PANO, 10, 12))
    # ---- grevas lavradas, joelheira e sapato em degraus
    pernas(c, "bota", (-4.3, .15, -2.4), (.38, 6, 2.4), roupa)
    p("bota", "rightLeg", (-4.5, .8, -2.75), (-.4, 6.6, 2.75), ouro)
    p("bota", "rightLeg", (-4.3, 5.4, -3.45), (-.7, 8.6, -2.35), ouro3)
    p("bota", "rightLeg", (-4.65, 6, -2.9), (-.3, 6.9, 2.9), fio)
    p("bota", "rightLeg", (-4.6, 0, -3.4), (-.35, 1.9, 3), ouro2)
    p("bota", "rightLeg", (-4.45, -.05, -4.4), (-.5, 1.1, -3.3), ouro)
    p("bota", "rightLeg", (-4.6, 1.8, -3), (-.3, 2.5, 3.05), fio)
