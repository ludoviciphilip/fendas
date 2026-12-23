"""Colosso: blocos de pedra com musgo empilhados, faixas de bronze rebitadas, elmo afundado e fenda âmbar no peito."""
from kit import *

S, SE, SC, ST = "6e7660", "52594a", "858d74", "33372d"       # pedra verde-acinzentada, sombra, luz, rejunte
MUSGO, MUSGOC = "566b2c", "768a3a"
B, BE, BC = "8a5530", "5a3520", "b47a44"                     # bronze
F = "372a20"                                                 # forro de couro escuro


def pedra(cor, semente=0, fiada=6, bloco=10, musgo=.17):
    """blocos grandes: bisel claro em cima, junta escura fina, um tom por bloco e poucos tufos de musgo nascendo nas juntas"""
    c = hexc(cor)
    def p(f, u, v, W, H):
        n = max(1, round(H / fiada)); alt = H / n; linha = min(n - 1, int(v / alt))
        topo, fim = round(linha * alt), round((linha + 1) * alt) - 1
        # juntas verticais: uma face estreita é um bloco só; a larga é dividida em blocos de ~`bloco` texels
        k = max(1, round(W / bloco)); passo = W / k; desl = round(passo / 2) if linha % 2 else 0
        juntas = [j for j in (round(i * passo) + desl for i in range(k)) if 3 <= j <= W - 4]
        col = tom(c, (.07, -.07, .02, -.03)[int(acaso("b", semente, f, linha, sum(u > j for j in juntas)) * 4)])
        if f == "down": return tom(col, -.4)
        if f == "up": col = tom(col, .13)
        na_junta = u in juntas or (v == fim and H > 4)
        if v == topo: col = tom(col, .34)
        elif v == topo + 1 and alt >= 5: col = tom(col, .12)
        elif v == fim - 1 and alt >= 5: col = tom(col, -.12)
        if u - 1 in juntas or u == 0: col = tom(col, .12)
        elif u + 1 in juntas or u == W - 1: col = tom(col, -.22)
        if na_junta: col = hexc(ST)
        # tufo: só em alguns trechos de junta, escorrendo um ou dois texels
        t = acaso("t", semente, f, linha, u // 4)
        if t < musgo and H > 3:
            fundo = v - (fim - 1)
            escorre = acaso("u", semente, f, u) > .55
            if fundo in (0, 1) or (v == topo and linha > 0) or (escorre and v == topo + 1 and linha > 0):
                col = hexc(MUSGOC if acaso("n", u, v, semente) > .55 else MUSGO)
        return col
    return p


def bronze(semente=0, passo=5):
    """faixa batida com rebites"""
    base = placa(B, BE, .12, semente)
    def p(f, u, v, W, H):
        if f not in ("up", "down") and H >= 3 and W >= 4:
            x, y = (u - 1) % passo, v - (H - 1) // 2
            if x < 2 and 0 <= y < 2 and u < W - 1: return tom(hexc(BC), .35 if (x, y) == (0, 0) else -.25 if (x, y) == (1, 1) else .05)
        return base(f, u, v, W, H)
    return p


s1, s2, s3, s4 = pedra(S, 1), pedra(SC, 2), pedra(SE, 3), pedra(S, 4)
br, br2 = bronze(1), bronze(2, 6)
forro = couro(F)
vao = couro("1f160f")                                          # manga quase preta: é o vão entre tronco e braço

AMBAR = {"y": "ffe27a", "a": "ffb025", "o": "d9640c", "k": "1c120a"}
# a fenda: (altura, centro, meia largura). Sai fina do pescoço, abre no núcleo e desce em zigue-zague até o cinto
EIXO = ((23.5, -.2, .7), (22.2, -.25, .8), (20.6, 0, 2.2), (19.2, .3, 1.3), (17.9, 1.35, 1.2), (16.7, .4, 1.0),
        (15.6, -1.25, 1.2), (14.6, -.6, .9), (14.0, 0, .7))


def fenda(f, u, v, W, H):
    x, y = 3.3 - (u + .5) / 2, 23.5 - (v + .5) / 2
    for (ya, ca, wa), (yb, cb, wb) in zip(EIXO, EIXO[1:]):
        if y >= yb: break
    t = min(1, max(0, (ya - y) / (ya - yb))); d = abs(x - ca - (cb - ca) * t); w = wa + (wb - wa) * t
    if d < w * .5: return (hexc(AMBAR["y"]), True)
    if d < w: return (hexc(AMBAR["a"]), True)
    if d < w + .4: return (hexc(AMBAR["o"]), True)
    return hexc(AMBAR["k"]) if d < w + 1 else forro(f, u, v, W, H)


NUCLEO = [" oaao ", "oayyao", "ayyyya", "oayyao", " oaao "]


ELMO = ["ssssssssssssssss",
        "ssssssssssssssss",
        "ssssssssssssssss",
        "cccccccssccccccc",
        "cccccccssccccccc",
        "cccccccssccccccc",
        "tttttttsstttttttt",
        "sttttttsstttttts",
        "sskkkkkkkkkkkkss",
        "sskkkkkkkkkkkkss",
        "cctttkkkkkktttcc",
        "cccsstkkkktsscc",
        "cccsstkkkktssccc",
        "cccsstkkkktssccc",
        "ssssstkkkktsssss",
        "ssssttttttttssss"]
CORES = {"s": S, "c": SC, "t": ST, "k": "100b07"}


def monta(A):
    c, p = A.caixa, A.par
    # ---- elmo pequeno de pedra, sem enfeite: viseira funda
    c("elmo", "head", (-4.3, 23.9, -4.3), (4.3, 32.3, 4.3), por(s1, north=desenho(ELMO, CORES)))
    c("elmo", "head", (-3.5, 32.3, -3.6), (3.5, 33.4, 3.6), s2)
    c("elmo", "head", (-1, 29.4, -5), (1, 32.8, -4.3), s2)                        # nervura
    p("elmo", "head", (-4.6, 29.2, -4.9), (-1, 30.6, -3.8), s3)                   # sobrancelha
    p("elmo", "head", (-4.55, 24, -4.8), (-2.6, 28, -4.25), s4)                   # faces
    # ---- peito: manga de baixo, fenda ao fundo e quatro fiadas de dois blocos, com as bordas em zigue-zague
    c("peito", "body", (-4.45, 13.6, -3), (4.45, 23.75, 2.8), por(s3, north=forro))
    c("peito", "body", (-3.3, 14, -4.15), (3.3, 23.5, -3.05), por(s3, north=fenda, up=forro, down=forro, east=forro, west=forro))
    c("peito", "body", (-1.5, 19.25, -4.75), (1.5, 21.85, -4.1),
      por(desenho(NUCLEO, AMBAR, "yao"), up=brilha("d9640c"), down=brilha("d9640c"), east=brilha("d9640c"), west=brilha("d9640c")))
    for de_y, ate_y, z, x0, x1, w, t in ((21.9, 24.05, -4.6, -1.05, .65, 4.95, s2), (19.1, 22.1, -5.3, -2.05, 2.05, 5.15, s1),
                                          (16.7, 19.3, -5.0, -.05, 2.45, 4.7, s2), (14.3, 16.9, -4.5, -2.3, .1, 4.4, s4)):
        c("peito", "body", (-w, de_y, z), (x0, ate_y, -2.8 + de_y % 1 * .2), t)
        c("peito", "body", (x1, de_y + .1, z + .13), (w - .1, ate_y - .13, -2.65), s1 if t is s2 else s2)
    # costas em três fiadas e a cinta de bronze
    c("peito", "body", (-5.3, 19.8, 2.6), (5.3, 23.9, 4.7), s1)
    c("peito", "body", (-4.9, 17, 2.65), (4.9, 19.95, 5.1), s2)
    c("peito", "body", (-4.4, 14.2, 2.55), (4.4, 17.15, 4.3), s3)
    c("peito", "body", (-6.6, 22.5, 4.45), (6.6, 24.6, 5.5), bronze(10))
    # cinturão de bronze
    c("peito", "body", (-5.1, 12.2, -4), (5.1, 14.6, 3.8), br)
    c("peito", "body", (-2.3, 11.6, -4.7), (2.3, 14.9, -3.9), bronze(5, 4))
    # ---- ombros: blocos que passam da base do elmo, cinta de bronze; embaixo sobra o braço escuro
    p("peito", "rightArm", (-12.5, 20.6, -3.9), (-5.7, 24.2, 3.9), pedra(S, 10))
    p("peito", "rightArm", (-13.4, 23.6, -4.45), (-8.4, 25.7, 4.45), bronze(6))
    p("peito", "rightArm", (-13, 25.5, -3.7), (-8, 28.1, 3.7), pedra(SC, 11))
    p("peito", "rightArm", (-12, 27.9, -2.7), (-8.3, 29.9, 2.7), pedra(S, 13))
    p("peito", "rightArm", (-8.6, 23.9, -3.4), (-5.1, 28.9, 3.4), pedra(SE, 12))
    # arco de bronze sobre o ombro: três degraus que sobem para dentro, na frente e atrás, e a chave em cima
    for lado in (-1, 1):
        for (xa, xb), (ya, yb), (za, zb), semente in (((-10.3, -7.9), (22.9, 28.2), (4.2, 5.6), 3), ((-9.1, -6.6), (27.6, 30.4), (2.9, 4.8), 4),
                                                    ((-7.9, -5.3), (29.8, 31.7), (1.4, 3.45), 5)):
            if lado < 0: za, zb = -zb, -za
            p("peito", "rightArm", (xa, ya, za), (xb, yb, zb), bronze(semente, 4))
    p("peito", "rightArm", (-7.4, 30.8, -1.7), (-4.9, 32.4, 1.7), bronze(2, 4))
    # ---- braço de couro escuro (o vão) e antebraço enorme, afastado do tronco
    p("peito", "rightArm", (-8.35, 11.75, -2.45), (-3.72, 24.3, 2.45), vao)
    p("peito", "rightArm", (-11.9, 15.6, -3.4), (-6.3, 17.6, 3.4), pedra(SC, 16))
    p("peito", "rightArm", (-12.7, 11.2, -3.9), (-6, 15.8, 3.9), pedra(S, 15))
    p("peito", "rightArm", (-13.1, 13.9, -4.35), (-5.85, 15.4, 4.35), bronze(7))
    p("peito", "rightArm", (-12.95, 10.6, -4.2), (-5.9, 12.2, 4.2), bronze(8))
    p("peito", "rightArm", (-11.4, 7.8, -3), (-6.8, 10.9, 3), pedra(SC, 17))
    # ---- calca: couro escuro e escarcelas de pedra
    c("calca", "body", (-4.4, 11.4, -2.5), (4.4, 12.6, 2.5), forro)
    c("calca", "rightLeg", (-4.2, .4, -2.35), (.15, 12.1, 2.35), forro)
    c("calca", "leftLeg", (-.15, .52, -2.3), (4.2, 12.05, 2.3), forro)
    c("calca", "body", (-1.9, 9.6, -3.5), (1.9, 12.4, -2.7), s3)
    p("calca", "saia_r", (-5.2, 9, -4.15), (-2.3, 12.6, -2.6), pedra(SC, 20, 3, 4))
    p("calca", "saia_r", (-6, 9.2, -3), (-4.4, 12.8, 3), pedra(S, 21, 3, 4), [0, 0, -8], [-4.6, 12.8, 0])
    p("calca", "saia_r", (-4.9, 9.2, 2.6), (-.4, 12.5, 3.9), pedra(SE, 22, 3, 4))
    # ---- botas: pilar de pedra, joelheira e cinta de bronze
    p("bota", "rightLeg", (-4.9, 0, -2.9), (-.65, 5.2, 2.9), pedra(S, 30))
    p("bota", "rightLeg", (-5.1, 5, -3.1), (-.55, 6.8, 3.1), bronze(9))
    p("bota", "rightLeg", (-4.3, 5.8, -4.1), (-1.3, 8.4, -2.5), pedra(SC, 31, 3, 4))
    p("bota", "rightLeg", (-5, 0, -4.7), (-.6, 2, -2.9), pedra(SC, 32, 3, 4))
    p("bota", "rightLeg", (-4.6, 2, -3.9), (-.9, 3.2, -2.8), pedra(S, 33, 3, 4))
