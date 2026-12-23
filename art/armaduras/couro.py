"""Couro: andarilho. Capuz fundo, gola de pele em bicos, correias tachadas e capa curta rasgada."""
from kit import *

M, ME, MC = "453222", "30231a", "58422c"       # couro, couro escuro, couro claro
TAN, PANO = "776045", "221b16"                  # pele clara, roupa de baixo
TIRA, TACHA, AP = "211a15", "746449", "9a9a94"  # correia, tacha, fivela


def trapo(base, barra=None, fundo=4, semente=0, passo=2, esp=2):
    """barra em farrapos, com uma orla de outra cor acompanhando o corte"""
    c = hexc(barra) if barra else None
    def p(f, u, v, W, H):
        if f == "down": return None
        if f != "up":
            corte = round(acaso("t", semente, f in ("east", "west"), u // passo) * fundo)
            if v >= H - corte: return None
            if c and v >= H - corte - esp: return tom(c, -.30 if v == H - corte - 1 else .02)
        return base(f, u, v, W, H)
    return p


def tira(linha=1):
    """correia escura com uma tacha a cada 3 pixels"""
    base, t = couro(TIRA), hexc(TACHA)
    return lambda f, u, v, W, H: t if f not in ("up", "down") and v == min(linha, H - 1) and u % 3 == 1 else base(f, u, v, W, H)


def pernas(c, peca, de, ate, tinta):
    """forro das duas pernas até passar do meio (a skin não aparece andando); o esquerdo .07 maior, para não piscar"""
    c(peca, "rightLeg", de, ate, tinta)
    c(peca, "leftLeg", (-ate[0], de[1] + .05, de[2] - .07), (-de[0], ate[1] + .05, ate[2] + .07), tinta)


def monta(A):
    c, p = A.caixa, A.par
    cm, ce, cc, pele, roupa = couro(M), couro(ME), couro(MC), couro(TAN), pano(PANO, 5)
    sombra = lambda f, u, v, W, H: hexc("060403") if v < H * .62 or u < 3 or u > W - 4 else hexc("120c09")
    # ---- capuz: fundo preto recuado e a boca em degraus
    c("elmo", "head", (-4.6, 23.9, -4.5), (4.6, 32.6, 4.7), por(cm, north=sombra))
    c("elmo", "head", (-4.9, 31, -5.9), (4.9, 33.1, -4.4), por(cc, down=ce))        # testa
    p("elmo", "head", (-5, 24.1, -5.8), (-3.4, 31.1, -4.4), cc)                      # laterais da boca
    p("elmo", "head", (-3.5, 29.8, -5.7), (-2.2, 31.1, -4.4), cc)                    # canto em degrau
    p("elmo", "head", (-3.5, 24.2, -5.5), (-2.6, 26, -4.4), ce)
    c("elmo", "head", (-3.9, 33.1, -4.2), (3.9, 33.9, 3.9), cm)                      # calota
    c("elmo", "head", (-5.3, 24.5, -2.9), (5.3, 28.6, 5.3), ce)                      # dobra de baixo
    c("elmo", "head", (-4.95, 28.4, -3.6), (4.95, 29.2, 5.05), cm)
    # ---- colete, gola de pele, correia atravessada e cintos
    COLETE = ["ee....ll....ee", "e.....ll.....e", "e....dttd....e", "e.....ll.....e", "e....dttd....e", "e.....ll.....e",
              "e....dttd....e", "e.....ll.....e", "e....dttd....e", "e.....ll.....e", "ee....ll....ee"]
    colete = desenho(COLETE, {"e": "2c2017", "l": "1f1610", "d": "1a120c", "t": "9a7c55"}, base=cm)
    c("peito", "body", (-4.4, 13, -2.5), (4.4, 24.2, 2.5), roupa)
    c("peito", "body", (-3.7, 13.4, -3), (3.7, 23.4, -2.4), colete)
    p("peito", "body", (-5, 20.6, -3.7), (-1.5, 24.5, -2.7), trapo(pele, None, 4, 3, 2))   # lapelas em bico
    p("peito", "body", (-4.6, 19.4, -3.5), (-2.8, 21, -2.75), trapo(pele, None, 2, 8, 2))
    c("peito", "body", (-3.6, 23.3, -3.2), (3.6, 24.6, 3.2), ce)                           # gola
    c("peito", "body", (-.6, 15.5, -4.0), (.6, 24.3, -3.55), tira(1) if False else couro(TIRA, TACHA), [0, 0, 43], [0, 19.7, -3.7])
    c("peito", "body", (-.9, 17.9, -4.35), (.9, 19.7, -3.9), desenho(["aaaa", "a..a", "a..a", "aaaa"], {"a": AP}, base=ce), [0, 0, 43], [0, 19.7, -3.7])
    c("peito", "body", (-4.75, 14.2, -3.4), (4.75, 15.6, 3.1), tira(1))
    c("peito", "body", (-4.9, 13, -3.55), (4.9, 14.25, 3.25), tira(1), [0, 0, -3], [0, 13.6, 0])
    fivela = desenho(["aaaa", "a..a", "aaaa"], {"a": AP}, base=couro(TIRA))
    c("peito", "body", (-2.7, 14.1, -3.9), (-.9, 15.7, -3.35), fivela)
    c("peito", "body", (1.7, 12.9, -4), (3.3, 14.3, -3.45), fivela)
    # ---- ombreiras em camadas, manga escura, punho de pele e braçadeira
    p("peito", "rightArm", (-9.3, 22, -3.1), (-4.4, 25, 3.1), pele)
    p("peito", "rightArm", (-8.6, 25, -2.5), (-4.9, 26, 2.5), cc)
    p("peito", "rightArm", (-10, 20.3, -3.4), (-4.1, 22.4, 3.4), trapo(cc, ME, 1, 5, 2, 1))
    p("peito", "rightArm", (-8.5, 16.8, -2.45), (-3.7, 24.3, 2.45), roupa)
    p("peito", "rightArm", (-9.2, 16.6, -3), (-3.75, 18.5, 3), trapo(pele, None, 2, 4, 2))
    p("peito", "rightArm", (-8.8, 13.6, -2.75), (-3.8, 16.9, 2.75), cm)
    p("peito", "rightArm", (-9, 15.9, -2.95), (-3.72, 16.8, 2.95), tira(1))
    p("peito", "rightArm", (-9.1, 13.9, -3.05), (-3.74, 14.9, 3.05), tira(1))
    p("peito", "rightArm", (-8.7, 11.6, -2.6), (-3.9, 13.7, 2.6), desenho(["......", "......", "..kk..", "..kk..", "......"], {"k": ME}, base=cm))
    # ---- capa curta rasgada, mais larga embaixo, e o bico de pele nas costas
    CAPA = ["..............", "..............", "..............", "..............", "....s.........", "....s.....s...",
            "....s.....s...", "..............", ".........h....", "..............", "...h..........", "..... ........"]
    capa = desenho(CAPA, {"s": "3f2e20", "h": "0c0806"}, base=couro("4b3725"))
    c("peito", "capa", (-5.3, 7.4, 3.45), (5.3, 24, 3.95), trapo(capa, None, 5, 11, 3))
    ASA = ["......", "......", "......", ".  ...", ".  ...", "......", "......", "......"]
    asa = desenho(ASA, {}, base=couro("442f20"))
    p("peito", "capa", (-8.9, 6.6, 3.55), (-5.0, 16.5, 3.9), trapo(asa, None, 3, 21, 3), [0, 0, -4], [-5.3, 16.5, 3.7])
    BICO = ["..............", "..............", "..............", "..............", " ............ ", "  ..........  ",
            "   ........   ", "    ......    ", "     ....     ", "      ..      "]
    bico = desenho(BICO, {}, base=pele)
    c("peito", "capa", (-5, 16.6, 3.95), (5, 24.2, 4.45), por(pele, south=bico, north=bico))
    # ---- cintura e abas do casaco, com orla clara
    c("calca", "body", (-4.3, 11.6, -2.4), (4.3, 13.2, 2.4), roupa)
    pernas(c, "calca", (-4.25, 6, -2.35), (.35, 12.1, 2.35), roupa)
    pernas(c, "calca", (-4.2, .4, -2.3), (.32, 6, 2.3), roupa)
    p("calca", "saia_r", (-4.6, 8, -3.2), (-1.7, 13.1, -2.65), trapo(cm, TAN, 4, 2, 2))
    p("calca", "saia_r", (-5, 7.9, -2.8), (-4.35, 13, 2.8), trapo(ce, "5c472f", 3, 6, 2))
    p("calca", "saia_r", (-4.4, 8.4, 2.5), (-.4, 13, 3.05), trapo(ce, None, 3, 9, 2))
    p("calca", "rightLeg", (-4.4, 8.6, -2.6), (-.01, 9.4, 2.6), tira(9))              # correia da coxa
    # ---- joelheira, bota com pele dobrada e correia
    pernas(c, "bota", (-4.3, .15, -2.45), (.38, 5.6, 2.45), pano("1d1712", 5))
    p("bota", "rightLeg", (-3.3, 5.4, -3.3), (-1.1, 9, -2.45), couro("66492f"))
    p("bota", "rightLeg", (-4.4, 6.5, -2.55), (-.2, 7.3, 2.55), tira(9))
    p("bota", "rightLeg", (-4.45, 0, -2.7), (-.55, 4.4, 2.7), cm)
    p("bota", "rightLeg", (-4.9, 3.8, -3.1), (-.4, 6.4, 3.1), trapo(pele, None, 4, 13, 2))
    p("bota", "rightLeg", (-4.7, 1.8, -2.95), (-.45, 2.7, 2.95), tira(1))
    p("bota", "rightLeg", (-4.35, 0, -4.1), (-.65, 1.7, -2.6), cc)
    p("bota", "rightLeg", (-4.4, -.05, -4.2), (-.6, .6, 2.8), ce)                     # sola
