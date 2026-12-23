"""Diamante: placas de cristal verde-azulado em molduras de aço escuro, coroa de pontas e manto azul."""
from kit import *

CR, CRE, CRC = "90c7ba", "669b93", "d0ece2"   # cristal: base, sombra, faceta
ACO, ACOC, ESC = "3d4446", "656e70", "202526"  # moldura, fio da moldura, roupa de baixo
AZ, AZE = "4a6e88", "34506a"                   # pano azul


CRB, CRM = "eefcf7", "b6dfd3"                  # canto quase branco, plano claro
TONS = {"B": CRB, "c": CRM, "m": CR, "e": CRE}
# facetas desenhadas à mão: quinas retas entre planos, luz vindo de cima à esquerda
FACETAS = (
    ["BBBcccmm", "BBcccmmm", "Bcccmmmm", "cccmmmme", "ccmmmmee", "cmmmmeee", "mmmeeeee", "mmeeeeee"],
    ["BBccccmm", "Bccccmmm", "cBcmmmme", "cccBmmee", "ccmmmeee", "cmmmeeee", "mmmeemme", "meeeemee"],
    ["cccBBmmm", "ccBBmmmm", "cBBcmmme", "BBccmmee", "Bcccmeee", "cccmeeee", "ccmeeeem", "cmeeeemm"],
)


def _faceta(n, u, v, W, H):
    l = FACETAS[n % len(FACETAS)]
    return hexc(TONS[l[min(v * 8 // H, 7)][min(u * 8 // W, 7)]])


def cristal(h=CR, moldura=1, semente=0):
    """faceta desenhada em quatro tons e aro de aço escuro em volta; `h` mais escuro rebaixa a peça inteira"""
    a, baixa = hexc(ACO), h == CRE
    def p(f, u, v, W, H):
        if moldura and W > 3 and H > 3:
            if u == 0 or v == 0 or u == W - 1 or v == H - 1:
                return tom(a, .22 if v == 0 else -.3 if v == H - 1 else 0)
            u, v, W, H = u - 1, v - 1, W - 2, H - 2
        col = _faceta(semente, u, v, W, H)
        if baixa: col = tom(col, -.14)
        return tom(col, .2) if f == "up" else tom(col, -.35) if f == "down" else col
    return p


def lapidado(semente=0):
    """gema de cantos cortados, aro de aço e facetas em X"""
    def p(f, u, v, W, H):
        if f not in ("north", "south"): return cristal(CR, 1, semente)(f, u, v, W, H)
        x, y = min(u, W - 1 - u), min(v, H - 1 - v)
        if x + y < 1: return None
        if x == 0 or y == 0: return hexc(ACO)
        a, b = u / max(1, W - 1), v / max(1, H - 1)
        if x + y == 2 and a < .5 and b < .5: return hexc(CRB)
        return hexc(CRM if b <= a and b <= 1 - a else CR if a < b and a <= 1 - b else CRE)
    return p


# gema em losango na moldura de aço: B c m e = planos; a = aro claro em cima, k = aro escuro embaixo
LOSANGO = ["    aa    ", "   assa   ", "  asBBsa  ", " asBBccsa ", "asBBcccmsa", "asBccmmmsa", " kscmmesk ", "  ksmesk  ", "   kssk   ", "    kk    "]


def losango():
    cores = dict(TONS, a="7e8889", k="596264", s=ACO)
    return por(lambda f, u, v, W, H: None, north=desenho(LOSANGO, cores))


def estaca(f, u, v, W, H):
    """prisma de cristal: quina quase branca, plano claro, plano médio e plano escuro"""
    if f == "up": return hexc(CRB) if u + v < (W + H) / 2 else hexc(CRM)
    if f == "down": return hexc(CRE)
    t = (u + .5) / W
    if f in ("north", "south"):
        col = hexc(CRB if u == 0 else CRM if t < .55 else CR if t < .8 else CRE)
    else:
        col = hexc(CR if u == 0 else CRE) if t < .55 else tom(hexc(CRE), -.14)
    if v > H * .55 and f in ("north", "south") and u > 0: col = hexc(CR if t < .55 else CRE)
    if v == 0: col = hexc(CRB) if t < .6 else hexc(CRM)
    elif v >= H - 2 and H > 4: col = tom(col, -.16)
    if u == W - 1 and W > 2: col = tom(hexc(CRE), -.3)        # quina na sombra: separa um cristal do outro
    return col


def aco(h=ACO, semente=0):
    return placa(h, None, 0, semente)


def manto(h=AZ, fundo=0, semente=0):
    """pano azul em pregas; `fundo` rasga a barra"""
    c, d = hexc(h), hexc(AZE)
    def p(f, u, v, W, H):
        if fundo and f == "down": return None
        if fundo and f != "up":
            if v >= H - round(acaso("t", semente, f in ("east", "west"), u // 2) * fundo): return None
        k = (u + semente + v // 6) % 6
        col = tom(c, .11) if k == 1 else d if k == 5 else c
        if acaso("s", semente, u // 2, v // 3, W) < .18: col = tom(col, -.12)
        if v > H * .7: col = tom(col, -.14)
        return tom(col, .14) if f == "up" else tom(col, -.3) if f == "down" else col
    return p


def pernas(c, peca, de, ate, tinta):
    """forro das duas pernas até passar do meio (a skin não aparece andando); o esquerdo .07 maior, para não piscar"""
    c(peca, "rightLeg", de, ate, tinta)
    c(peca, "leftLeg", (-ate[0], de[1] + .05, de[2] - .07), (-de[0], ate[1] + .05, ate[2] + .07), tinta)


def monta(A):
    c, p = A.caixa, A.par
    cr, cr2, cr3 = cristal(), cristal(CRE, 1, 3), cristal("9ccdc1", 1, 5)
    ferro, ferro2 = aco(), aco(ACOC, 3)
    roupa = pano(ESC, 5)
    gema = lapidado(2)
    fundo = aco("2b3134", 7)                                                      # aço escuro atrás das gemas
    # ---- elmo: fechado com fenda em T, aro escuro, gema na testa e coroa de cristais
    VISOR = ["." * 18] * 7 + ["..kkkkkkkkkkkkkk.."] * 5 + [".....kkkkkkkk....."] * 6
    c("elmo", "head", (-4.55, 23.9, -4.45), (4.55, 32.4, 4.55), por(cr2, north=desenho(VISOR, {"k": "05090a"}, base=cr2)))
    p("elmo", "head", (-5, 24, -5.15), (-1.9, 27.8, -3.9), cr)                     # faces
    p("elmo", "head", (-5.15, 24.6, -3.2), (-4.5, 29.4, 2.6), cr)                 # placa lateral
    p("elmo", "head", (-2.3, 24.12, -5.35), (-1.45, 28.6, -4.6), ferro)              # borda da fenda
    p("elmo", "head", (-4.9, 28.5, -5.15), (-.6, 29.5, -4.4), ferro)              # sobrancelha
    c("elmo", "head", (-4.95, 30.2, -4.95), (4.95, 31.5, 4.95), ferro)            # aro da coroa
    c("elmo", "head", (-1.25, 29.2, -5.45), (1.25, 32.2, -4.8), gema)
    c("elmo", "head", (-3.7, 32.4, -3.7), (3.7, 33.3, 3.7), cr3)
    c("elmo", "head", (-.8, 31.4, -5.1), (.8, 33.8, 5.1), ferro)                  # tira do alto
    c("elmo", "head", (-.85, 24.2, 4.4), (.85, 30.3, 5.15), ferro)
    # coroa: sete prismas grossos (corpo + ponta menor fora do centro), base enterrada no aro
    for x, z, l, alto, giro in ((-3.25, -3, 2.1, 1.9, 7), (-4.25, .2, 2.5, 3, 17), (-2.4, 3.3, 2.3, 3.7, 9)):
        pv = [x, 31.2, z]
        p("elmo", "head", (x - l / 2, 31.2, z - l / 2), (x + l / 2, 31.2 + alto, z + l / 2), estaca, [0, 0, -giro], pv)
        p("elmo", "head", (x - l / 2 + .12, 31.2 + alto, z - l / 2 + .3), (x + .28, 32.4 + alto, z + l / 2 - .3), estaca, [0, 0, -giro], pv)
    c("elmo", "head", (-1.45, 31.3, 2.75), (1.45, 36.4, 4.95), estaca, [-8, 0, 0], [0, 31.3, 4])
    c("elmo", "head", (-.95, 36.4, 3.05), (.55, 38, 4.65), estaca, [-8, 0, 0], [0, 31.3, 4])
    # ---- peitoral: três gemas em molduras, abdômen, cinto, lenço e manto
    c("peito", "body", (-4.45, 13, -2.55), (4.45, 24.2, 2.55), roupa)
    c("peito", "body", (-4.6, 18.6, -3.05), (4.6, 23.4, 3.05), fundo)
    p("peito", "body", (-4.95, 18.3, -3.55), (-.1, 23.3, -3.15), losango())
    c("peito", "body", (-3.8, 15.4, -3), (3.8, 18.8, 2.95), fundo)
    c("peito", "body", (-2.5, 14.8, -3.7), (2.5, 19.8, -3.3), losango())
    c("peito", "body", (-4.75, 13.4, -3.3), (4.75, 15.3, 3.3), ferro)
    c("peito", "body", (-1.78, 12.5, -4), (1.78, 15.45, -3.25), cristal("9ccdc1", 1, 8))
    c("peito", "body", (-4.2, 23, -4.1), (4.2, 24.35, -3), manto(AZ, 1, 4))             # lenço
    c("peito", "body", (-1.4, 21.9, -3.95), (1.4, 22.9, -3.6), manto(AZE, 1, 7))
    c("peito", "body", (-4.5, 23.7, -3.4), (4.5, 24.8, 3.6), manto(AZ, 0, 2))
    # manto rasgado nas costas
    c("peito", "capa", (-4.7, 6, 3.7), (4.7, 23.8, 4.2), manto(AZ, 9, 1))
    c("peito", "capa", (-4.2, 18.6, 4.2), (4.2, 23.9, 4.7), por(manto(AZ, 0, 8), south=desenho(["aaaaaaaaaaaa", "baaaaaaaaaab", ".baaaaaaaab.", "..bbaaaabb..", "    baab    ", "     bb     "], {"a": AZ, "b": "2a4157"}, base=manto(AZ, 0, 8)), north=desenho(["aaaaaaaaaaaa", "baaaaaaaaaab", ".baaaaaaaab.", "..bbaaaabb..", "    baab    ", "     bb     "], {"a": AZ, "b": "2a4157"}, base=manto(AZ, 0, 8))))
    p("peito", "capa", (-5.7, 7.2, 3.45), (-4.3, 19, 3.9), manto(AZE, 7, 13))
    # ---- ombreiras de cristal, rebite, pano caído, braçais
    p("peito", "rightArm", (-8.9, 23.2, -2.9), (-4.9, 25.9, 2.9), cr3)
    p("peito", "rightArm", (-9.9, 21.1, -3.4), (-4.35, 23.6, 3.4), cr)
    p("peito", "rightArm", (-10.3, 20.7, -3.65), (-4.25, 21.35, 3.65), ferro)
    p("peito", "rightArm", (-5.5, 23.4, -3.28), (-4.85, 26.3, 3.28), ferro2)
    p("peito", "rightArm", (-6.6, 20.4, -4.3), (-4.1, 22.9, -3.45), gema)
    p("peito", "rightArm", (-9.4, 18.1, -3.12), (-3.7, 20.4, 3.12), manto(AZ, 3, 5))
    p("peito", "rightArm", (-8.5, 15, -2.4), (-3.58, 24.3, 2.4), roupa)
    p("peito", "rightArm", (-9.2, 13.2, -2.85), (-3.46, 17, 2.85), cr)
    p("peito", "rightArm", (-9.55, 16.75, -3.2), (-3.7, 17.35, 3.2), ferro)
    p("peito", "rightArm", (-9.85, 14.2, -1.2), (-9.1, 16.4, 1.2), gema)
    p("peito", "rightArm", (-8.8, 11.4, -2.6), (-3.85, 13.1, 2.6), aco(ACO, 11))
    # ---- calça: tabardo azul na frente, escarcelas de cristal nos quadris
    c("calca", "body", (-4.4, 11.6, -2.45), (4.4, 14, 2.45), roupa)
    pernas(c, "calca", (-4.2, .4, -2.25), (.32, 12.1, 2.25), roupa)
    p("calca", "saia_r", (-1.7, 6.6, -3.4), (-.02, 13.3, -2.8), manto(AZ, 6, 3))
    p("calca", "saia_r", (-5.2, 8.2, -3.3), (-1.9, 13.2, -2.45), cristal(CR, 1, 6), [0, 0, -5], [-1.9, 13.2, -3])
    p("calca", "saia_r", (-4.6, 7.4, -3), (-2.6, 8.4, -2.5), ferro, [0, 0, -5], [-1.9, 13.2, -3])
    p("calca", "saia_r", (-5.35, 8, -2.4), (-4.45, 13.1, 2.6), cristal(CRE, 1, 9), [0, 0, -5], [-4.45, 13.1, 0])
    p("calca", "saia_r", (-4.9, 8.6, 2.55), (-1, 13, 3.1), aco(ACO, 13))
    # ---- joelho, greva de cristal e sapato em degraus
    pernas(c, "bota", (-4.3, .15, -2.4), (.38, 6, 2.4), roupa)
    p("bota", "rightLeg", (-4.5, .8, -2.95), (-.4, 5.6, 2.6), cristal(CR, 1, 4))
    p("bota", "rightLeg", (-4.22, 6, -3.55), (-.7, 8.8, -2.35), cristal("9ccdc1", 1, 7))
    p("bota", "rightLeg", (-4.65, 5.2, -3.1), (-.3, 6.3, 2.9), ferro)
    p("bota", "rightLeg", (-4.75, 2.4, -1), (-4.4, 4.6, 2.9), ferro2)
    p("bota", "rightLeg", (-4.65, 2.8, 1.2), (-.3, 3.8, 3.1), ferro)
    p("bota", "rightLeg", (-4.6, 0, -3.4), (-.35, 1.8, 3), ferro)
    p("bota", "rightLeg", (-4.45, -.05, -4.5), (-.5, 1.3, -3.3), cristal(CR, 1, 2))
