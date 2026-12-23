"""Catedral: marfim e ouro velho, elmo-agulha com halo de raios, três vitrais vermelhos no peito e vestes longas gastas."""
import math
from kit import *

M, ME, MC = "bdaf8d", "978a6e", "d3c7a6"          # marfim, marfim na sombra, marfim claro
O, OE, OC = "ab8a38", "735a24", "d2b257"          # ouro velho
MANCHA, JUNTA, PRETO = "7d6c4c", "3c271d", "0b0807"
mar, mar2, mar3 = placa(M, MANCHA, .09), placa(ME, MANCHA, .12, 3), placa(MC, MANCHA, .06, 5)
oiro, oiro2 = placa(O, OE, .12, 7), placa(OC, O, .10, 9)
junta = couro(JUNTA)
vazio = lambda f, u, v, W, H: None
CORES = {"o": O, "O": OC, "e": OE, "m": M, "c": MC, "s": ME, "k": PRETO, "j": JUNTA,
         "r": "a82844", "R": "d2405a", "a": "34508f", "y": "f4cf55"}

# ---- vitrais: moldura de ouro, chumbo escuro e vidro aceso
VITRAL = ["    OO    ",
          "   OkkO   ",
          "  OkrrkO  ",
          " OkraarkO ",
          "OkarkkrakO",
          "OkrkyykrkO",
          "OkayyyyakO",
          "OkrkyykrkO",
          "OkakRRkakO",
          "OkrkrrkrkO",
          "OkakRRkakO",
          "OkrkrrkrkO",
          "OkkkkkkkkO",
          "oooooooooo"]
VITRALP = ["   OO   ",
           "  OkkO  ",
           " OkrakO ",
           "OkrkkrkO",
           "OkayyakO",
           "OkrkkrkO",
           "OkaRRakO",
           "OkrkkrkO",
           "OkaRRakO",
           "OkkkkkkO",
           "oooooooo"]
def vitral(l):
    return por(vazio, north=desenho(l, CORES, "rRy"))

ARCO = ["    oo    ",
        "   oOOo   ",
        "  oOssOo  ",
        " oOsjjsOo ",
        " oOsjjsOo ",
        " oOsjjsOo ",
        " oOsjjsOo ",
        " oooooooo "]
arco = desenho(ARCO, CORES)
def arcado(base):
    """arco de ouro desenhado por cima de uma face de marfim"""
    def p(f, u, v, W, H):
        q = desenho(["".join("." if ch == " " else ch for ch in l) for l in ARCO], CORES, base=base)
        return q(f, u, v, W, H)
    return p

JANELAS = ["mmmmmmmmmm",
           "mmmmmmmmmm",
           "mssmmssmms",
           "sjjssjjssj",
           "sjjssjjssj",
           "sjjssjjssj",
           "mmmmmmmmmm",
           "oooooooooo"]
FRENTE = ["mmmmmmmmmmmmmmmmmm",
          "mmmmmmmmmmmmmmmmmm",
          "mmmmmmmmmmmmmmmmmm",
          "mmmmmmmmmmmmmmmmmm",
          "mmmmmmmmmmmmmmmmmm",
          "mmmmmmmmmmmmmmmmmm",
          "mmmmmmmmmmmmmmmmmm",
          "OOOOOOOOOOOOOOOOOO",
          "mOkkkkkkkkkkkkkkOm",
          "mOkkkkkkkkkkkkkkOm",
          "mmOooOOkkkkOOooOmm",
          "mmmmmmOkkkkOmmmmmm",
          "mssmsmOkkkkOmsmssm",
          "mssmsmOkkkkOmsmssm",
          "mssmsmOkkkkOmsmssm",
          "mmmmmmOkkkkOmmmmmm",
          "mmmmmmooooooommmmm"]
PEITO = ["mmmmmmmmmmmmmmmmmm"] * 12 + [
         "OoommmmmmmmmmmoooO",
         "moOommOooOmmoOomm.",
         "mmmoOmmoOmmoOmmmmm",
         "mmmmoOmooomOommmmm",
         "mmmmmoOoOOoOommmmm",
         "mmmmmmooOOoommmmmm",
         "mmmmmmmoOOommmmmmm",
         "mmmmmmmoOOommmmmmm",
         "mmmmmmmoOOommmmmmm"]
EMBLEMA = ["OOOOOOOOOOOO",
           "oOooooooooOo",
           "koOoOooOoOok",
           " koOoOOoOok ",
           "  koOOOOok  ",
           "   koOOok   ",
           "    koOk    "]
JANELA = ["  OO  ", " OooO ", "OoccoO", "OcssmO", "OcssmO", "OcssmO", "OcssmO", "OcssmO", "OOOOOO"]
# metade direita do tabardo dourado (a esquerda é o espelho)
TABARDO = ["eoomO", "eoomO", "eoOmO", "eomoO", "eomoO", "eomoO", "eomoO", "eomoO", "eomoO", "eomoO", "eomoO", "eomoO", "eomoO",
           "eomoO", "eomoO", "eoOoO", "eooOm", "eoooO", " eooo", "  eoo", "   eo"]
def veste(cor, semente, fio=True, fundo=7):
    base = pano(cor, 4, semente)
    def p(f, u, v, W, H):
        c = base(f, u, v, W, H)
        if f in ("north", "south", "east", "west"):
            r = acaso("s", semente, u // 2, v // 3)
            if v > H * .68 and r < .42: c = tom(hexc(MANCHA), -.05 if r < .2 else .14)
            if fio and W > 3 and H - 9 <= v < H - 7: c = tom(hexc(O), -.1)
        return c
    return rasgado(p, fundo, semente, 1)


def halo(f, u, v, W, H):
    x, y = (u + .5) / W * 19 - 9.5, 9.5 - (v + .5) / H * 19
    r, a = math.hypot(x, y), math.atan2(y, x)
    k = round(a / (math.pi / 10))
    d = abs(r * math.sin(a - k * math.pi / 10))
    if 4.9 <= r <= 5.7: return hexc(OC) if r < 5.3 else hexc(O)
    if 5.7 < r <= ((9.5 if k % 4 == 1 else 8.8) if k % 2 else 7.3) and d < .33: return hexc(OC) if r > 7.6 else hexc(O)
    return None


def monta(A):
    c, p = A.caixa, A.par
    # ---- elmo: cela com fenda em T, frontão, agulha com cruz e halo
    frente = desenho(FRENTE, CORES)
    lado = desenho(JANELAS, CORES)
    c("elmo", "head", (-4.4, 23.9, -4.4), (4.4, 32.2, 4.4), por(mar, north=frente, east=lado, west=lado, south=lado))
    p("elmo", "head", (-4.7, 29.1, -4.9), (-.9, 29.9, -3.4), oiro)                 # sobrancelha
    p("elmo", "head", (-5, 23.8, -5), (-3.9, 29, -3.9), mar3)                      # colunas da frente
    p("elmo", "head", (-4.8, 31.9, -4.8), (-3.3, 34.6, -3.3), mar)                 # pináculos da frente
    p("elmo", "head", (-4.35, 34.6, -4.35), (-3.75, 36.8, -3.75), mar3)
    p("elmo", "head", (-4.55, 31.9, 3.2), (-3.2, 34, 4.55), mar2)                    # pináculos de trás
    c("elmo", "head", (-4.7, 31.7, -4.7), (4.7, 32.5, 4.7), oiro)                  # cornija
    # frontão: triângulo em degraus com rosácea
    GABLE = ["    OO    ", "   OoOo   ", "  OomsoO  ", " OomjjmoO ", "OomsjjsmoO", "OmmsjjsmmO"]
    c("elmo", "head", (-2.7, 31.2, -5.2), (2.7, 35.4, -4.75), por(mar, north=desenho(GABLE, CORES)))
    c("elmo", "head", (-2.7, 32.3, -3), (2.7, 35, 3), por(mar, lados=lado, south=lado, up=mar2))
    p("elmo", "head", (-3.25, 32.5, -1.8), (-2.6, 35.6, 1.8), por(mar, west=desenho(GABLE, CORES, base=mar), east=desenho(GABLE, CORES, base=mar)))
    c("elmo", "head", (-1.8, 35, -1.8), (1.8, 37.2, 1.8), por(mar3, north=desenho(["mmom", "moko", "okko", "okko"], CORES), lados=lado))
    c("elmo", "head", (-1.15, 37.2, -1.15), (1.15, 38.8, 1.15), mar)
    c("elmo", "head", (-.65, 38.8, -.65), (.65, 40.2, .65), mar3)
    c("elmo", "head", (-.35, 40.1, -.35), (.35, 43, .35), oiro2)                   # cruz
    c("elmo", "head", (-1.1, 41.5, -.25), (1.1, 42.1, .25), oiro2)
    c("elmo", "head", (-9.5, 23.5, 4.9), (9.5, 42.5, 5.4), por(vazio, north=halo, south=halo))
    # ---- peito: corpo, três vitrais, traceria e gola
    c("peito", "body", (-4.5, 13.3, -2.6), (4.5, 24.1, 2.6), por(mar, north=desenho(PEITO, CORES, base=mar), south=desenho(PEITO, CORES, base=mar)))
    c("peito", "body", (-4.8, 22.6, -3.2), (4.8, 23.9, -2.4), mar3)                # gola
    p("peito", "body", (-4.6, 22.4, -3.4), (-1.8, 22.9, -2.7), oiro)
    c("peito", "body", (-2.8, 16, -3.75), (2.8, 23.4, -3.3), vitral(VITRAL))
    c("peito", "body", (-2.6, 16, -3.3), (2.6, 21, -2.5), por(mar2, north=oiro))
    c("peito", "body", (-4.9, 12.5, -3), (4.9, 13.9, 3), oiro)                     # cinto
    p("peito", "body", (-4.9, 14, -3.15), (-3.3, 16.2, 3), mar2)
    # costas (turnaround): vitral alto ao centro, janelas cegas dos lados, traceria em V
    c("peito", "body", (-2.3, 17, 3.1), (2.3, 23.6, 3.6), por(vazio, south=desenho(VITRAL, CORES, "rRy")))
    c("peito", "body", (-2.4, 16.8, 2.55), (2.4, 21.5, 3.1), por(mar2, south=oiro))
    p("peito", "body", (-4.4, 17.2, 2.5), (-2.6, 23, 3.25), por(mar, south=desenho(JANELA, CORES)))
    # ---- ombros: telhado em degraus com arcos de ouro
    p("peito", "rightArm", (-10, 20.6, -3.3), (-3.9, 24.4, 3.3), por(mar, north=arcado(mar), west=arcado(mar), south=arcado(mar)))
    p("peito", "rightArm", (-9.5, 24.4, -2.9), (-4.9, 25.3, 2.9), mar3)
    p("peito", "rightArm", (-8.9, 25.3, -2.2), (-5, 26.1, 2.2), mar)
    p("peito", "rightArm", (-5.6, 22, -3.6), (-4.85, 26.5, 3.6), oiro)             # borda alta junto do elmo
    p("peito", "rightArm", (-10.4, 19.8, -3.75), (-4.4, 20.7, 3.75), oiro)
    p("peito", "rightArm", (-8.3, 18, -4.05), (-4, 24.2, -3.55), vitral(VITRALP))
    p("peito", "rightArm", (-7.7, 18.4, -3.6), (-4.1, 22, -2.9), mar2)             # caixilho atrás do vitral
    p("peito", "rightArm", (-9, 18.2, -2.7), (-4, 19.9, 2.7), mar2)
    p("peito", "rightArm", (-8.5, 16.6, -2.4), (-3.82, 18.3, 2.4), junta)
    p("peito", "rightArm", (-9.7, 16.3, -2.9), (-7.8, 18.4, 2.9), oiro)            # cotoveleira
    TRI = ["OOOOOOOO", "mOooooOm", "mmOmmOmm", "mmmOOmmm", "mmmmmmmm"]
    p("peito", "rightArm", (-9, 12.6, -2.7), (-3.7, 16.8, 2.7), por(mar, west=desenho(TRI, CORES)))
    p("peito", "rightArm", (-9.4, 15.6, -3.05), (-3.75, 16.5, 3.05), oiro)
    p("peito", "rightArm", (-9.5, 12.9, -3.1), (-3.75, 14, 3.1), oiro2)
    p("peito", "rightArm", (-8.5, 11.5, -2.4), (-4, 12.7, 2.4), mar2)
    # ---- calca: forro, emblema, tabardo partido e vestes até o tornozelo
    c("calca", "body", (-4.4, 11.5, -2.45), (4.4, 12.9, 2.45), mar2)
    c("calca", "body", (-3, 10, -4.3), (3, 13.4, -3.75), por(vazio, north=desenho(EMBLEMA, CORES)))
    c("calca", "rightLeg", (-4.2, .4, -2.35), (.15, 12.1, 2.35), pano("4a3f33", 4))  # forro até a face de dentro da perna
    c("calca", "leftLeg", (-.15, .4, -2.3), (4.2, 12.05, 2.3), pano("4a3f33", 4))
    tab = [l for l in TABARDO]
    p("calca", "saia_r", (-1.6, 1.6, -4), (-.03, 11.8, -3.45), por(oiro, north=desenho(tab, CORES), south=pano(ME, 4)))
    p("calca", "saia_r", (-5.2, 1.2, -3.25), (-2.15, 12.4, -2.65), veste(M, 2), [0, 0, -4], [-2, 12.4, 0])
    p("calca", "saia_r", (-5.8, 1.6, -2.7), (-4.4, 12.3, 2.7), veste(ME, 5), [0, 0, -9], [-4.4, 12.3, 0])
    c("calca", "body", (-3, 9.6, 3.3), (3, 13, 3.8), por(vazio, south=desenho(EMBLEMA, CORES)))
    p("calca", "saia_r", (-4.8, 1, 2.6), (-.03, 12.4, 3.2), veste(M, 8))
    p("calca", "saia_r", (-6.3, 7.2, -3.6), (-4.5, 12.8, 3.4), rasgado(mar3, 3, 4), [0, 0, -9], [-4.5, 12.8, 0])   # aba lateral
    p("calca", "saia_r", (-5, 8.3, -3.65), (-3, 12.6, -3.15), rasgado(mar, 3, 1))
    # ---- botas
    p("bota", "rightLeg", (-4.5, 1.4, -2.6), (-.35, 5.6, 2.6), mar)
    p("bota", "rightLeg", (-4.7, 3.4, -2.8), (-.25, 4.3, 2.8), oiro)
    p("bota", "rightLeg", (-4.3, 5.6, -2.55), (-.45, 6.3, 2.55), mar3)
    p("bota", "rightLeg", (-4.8, 0, -4.4), (-.25, 1.2, 2.85), mar2)
    p("bota", "rightLeg", (-4.6, 1.2, -3.9), (-.4, 2.3, -2.5), mar3)
    p("bota", "rightLeg", (-4.4, 2.3, -3.2), (-.6, 3.1, -2.5), mar)
