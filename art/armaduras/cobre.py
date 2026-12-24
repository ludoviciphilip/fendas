"""Cobre, 'o Artesão': elmo de balde rebitado com duas grades, peitoral de meias placas parafusadas, ombro remendado e couro escuro."""
from kit import *

COBRE, CLARO, FUNDO = "cf7544", "de8852", "b8623a"      # cobre avermelhado: nunca puxar para o amarelo (ouro)
VERDE, VERDE_E = "62a893", "46806f"                     # azinhavre, só em bordas e juntas
COURO, COURO_E, TIRA = "46291d", "341f17", "5e3a28"
ESCURO = "1c100b"


def chapa(h=COBRE, verde="bld", riv=(), semente=0, risco=True, faces=("north", "south", "east", "west")):
    """placa de cobre gasta: dois tons em manchas, contorno escuro, azinhavre irregular nas bordas pedidas (b, l, r, t) e rebites
    pintados. `riv` = (u, v) em texels; negativo conta do outro lado; só nas `faces`."""
    c, g, ge = hexc(h), hexc(VERDE), hexc(VERDE_E)
    def p(f, u, v, W, H):
        r = acaso("k", semente, f, W, H, u // 2, v // 2)
        col = tom(c, .07) if r > .86 else tom(c, -.09) if r < .14 else c
        if f == "up": col = tom(col, .10)
        elif f == "down": col = tom(col, -.34)
        else:
            t = v / max(1, H - 1)
            col = tom(col, .06) if t < .2 else tom(col, -.10) if t > .72 else col
        if risco and W >= 7 and H >= 7 and f not in ("up", "down"):
            ru, rv = 2 + int(acaso("s", semente, f, W) * (W - 6)), 2 + int(acaso("t", semente, f, H) * (H - 6))
            if (u - ru, v - rv) in ((0, 2), (1, 1), (2, 0)): col = tom(c, .24)
        if W > 2 and H > 2:
            if v == 0: col = tom(col, .17)
            elif v == H - 1 or u in (0, W - 1): col = tom(col, -.30)
        # azinhavre: faixa de 0 a 2 texels que muda a cada 2, com um canto mais tomado
        def larg(lado, i, escolhas):
            return escolhas[int(acaso("v", semente, f in ("north", "south"), lado, W, H, i // 2) * len(escolhas)) % len(escolhas)]
        verde_aqui = False
        if f in ("up", "down"):
            verde_aqui = f == "down" and r < .14 or (u in (0, W - 1)) and larg("u", v, (0, 0, 1))
        elif H > 2:
            if "b" in verde and H - 1 - v < larg("b", u, (1, 1, 1, 2) if H > 5 else (0, 1, 1)): verde_aqui = True
            if "t" in verde and v < larg("t", u, (0, 1, 1)): verde_aqui = True
            baixo = v > H * .45
            if "l" in verde and u < larg("l", v, (0, 1, 1) if baixo and W > 4 else (0, 0, 0, 1)): verde_aqui = True
            if "r" in verde and W - 1 - u < larg("r", v, (0, 1, 1) if baixo and W > 4 else (0, 0, 0, 1)): verde_aqui = True
            if "b" in verde and W > 6 and H > 6 and H - 1 - v < 3 and (u if acaso("q", semente, f) < .5 else W - 1 - u) < 2: verde_aqui = True
        if verde_aqui:
            col = ge if (u in (0, W - 1) or v == H - 1 or r < .25) else tom(g, .10) if r > .85 else g
        if f in faces:
            for a, b in riv:
                a, b = a % W, b % H
                if (u, v) == (a, b): col = hexc("eeb287")
                elif (u, v) in ((a + 1, b), (a, b + 1)): col = hexc("d38a60")
                elif (u, v) == (a + 1, b + 1): col = hexc("5a2a1a")
        return col
    return p


def tira(h=COURO, rebite=False):
    """couro liso em poucos tons, fio claro em cima"""
    c = hexc(h)
    def p(f, u, v, W, H):
        r = acaso("c", f, W, H, u // 3, v // 2)
        col = tom(c, .06) if r > .8 else tom(c, -.10) if r < .2 else c
        if f == "up": col = tom(col, .08)
        elif f == "down": col = tom(col, -.3)
        elif H > 1:
            if v == 0: col = tom(col, .12)
            elif v == H - 1: col = tom(col, -.35)
        if rebite and f in ("north", "south") and W > 3 and u in (W // 2 - 1, W // 2) and v in (H // 2 - 1, H // 2):
            col = hexc("c47a52" if v == H // 2 - 1 else "7a3f28")
        return col
    return p


def grade(f, u, v, W, H):
    """grade quadrada preta: 3 x 4 furos entre barras finas e escuras, moldura de cobre"""
    if f != "north": return hexc("4a2316")
    if u in (0, W - 1) or v in (0, H - 1): return hexc("9a5230")
    if u % 2 == 1 and v % 2 == 1: return hexc("050202")
    return hexc("95502f" if v < H // 2 else "804326")


def com_desenho(base, faces, pontos, cor, luz=None):
    """riscos por cima da base: `pontos(W, H)` = texels escuros (trinca), com um lábio claro logo abaixo"""
    c, l = hexc(cor), hexc(luz) if luz else None
    def p(f, u, v, W, H):
        if f in faces:
            P = pontos(W, H)
            if (u, v) in P: return c
            if l and (u, v - 1) in P: return l
        return base(f, u, v, W, H)
    return p


def trinca(W, H):
    """rachadura fina em zigue-zague descendo do alto, com um ramo"""
    u, P = W // 2, set()
    for v in range(0, max(2, H - 3)):
        u += (0, -1, 0, 1, 1, 0, -1, -1)[v % 8]
        P.add((u, v))
        if v == H // 3: P |= {(u + 1, v), (u + 2, v + 1), (u + 3, v + 1)}
    return P


def monta(A):
    c, p = A.caixa, A.par
    couro_b, couro_e, couro_t = tira(COURO), tira(COURO_E), tira(TIRA)

    # ---------------- elmo: balde em dois degraus, fechado em volta, grade dos dois lados
    balde = chapa(COBRE, "blr", ((2, 2), (-4, 2), (2, -4), (-4, -4)), 1)
    c("elmo", "head", (-4.55, 23.65, -4.55), (4.55, 31.25, 4.55), chapa(FUNDO, "b", semente=2, risco=False))
    c("elmo", "head", (-4.05, 31.15, -4.05), (4.05, 34.15, 4.05), chapa(COBRE, "lrt", ((2, 2), (5, 2), (-7, 2), (-4, 2)), 3))
    # frente: duas meias placas com a grade por cima
    p("elmo", "head", (-4.75, 23.55, -4.95), (-.35, 30.9, -4.45), chapa(COBRE, "bl", ((1, 1), (1, -3), (-3, -3)), 5, False))
    p("elmo", "head", (-4.25, 25.6, -5.15), (-.8, 30.1, -4.9), grade)
    # barra central, da testa ao queixo
    c("elmo", "head", (-.75, 23.45, -5.45), (.75, 31.35, -4.9), chapa(CLARO, "b", ((0, 1), (0, 6), (0, -3)), 6, False, ("north",)))
    c("elmo", "head", (-.75, 31.25, -4.75), (.75, 34.4, -3.9), chapa(CLARO, "", ((0, 1),), 7, False, ("north",)))
    # lados em duas chapas rebitadas e nuca fechada
    p("elmo", "head", (-4.85, 24.15, -4.3), (-4.45, 30.75, -.1), chapa(COBRE, "blr", ((2, 1), (-4, 1)), 8))
    p("elmo", "head", (-4.9, 23.9, .1), (-4.45, 30.55, 4.3), chapa(CLARO, "blr", ((2, 1), (-4, 1)), 9))
    c("elmo", "head", (-4.35, 23.9, 4.45), (4.35, 30.75, 4.95), balde)

    # ---------------- peito: couro por baixo, peitoral de duas metades parafusadas
    c("peito", "body", (-4.35, 14.05, -2.45), (4.35, 23.9, 2.45), couro_e)
    meia = chapa(COBRE, "bl", ((-3, 2), (-3, 6), (-3, -3), (1, -3)), 11)
    p("peito", "body", (-4.5, 16.1, -3.35), (-.1, 22.4, -2.4), meia)
    p("peito", "body", (-3.8, 22.3, -3.3), (-.16, 23.8, -2.4), chapa(CLARO, "l", ((-3, 0),), 12, False))
    c("peito", "body", (-.2, 16.3, -2.9), (.2, 23.4, -2.4), liso(ESCURO, False))
    # costas: uma placa, duas tiras que descem dos ombros e presilhas embaixo
    c("peito", "body", (-4.4, 16.05, 2.4), (4.4, 22.5, 3.3), chapa(COBRE, "blr", ((2, 2), (6, 2), (-8, 2), (-4, 2)), 13))
    p("peito", "body", (-3.6, 20.6, 3.25), (-2.3, 24.35, 3.65), tira(TIRA, True))
    p("peito", "body", (-3.55, 23.85, -2.9), (-2.35, 24.4, 3.3), couro_t)
    p("peito", "body", (-4.6, 16.0, 2.9), (-3.3, 17.6, 3.6), tira(TIRA, True))
    c("peito", "body", (-4.75, 14.5, -3.45), (4.75, 15.95, 3.45), tira(TIRA))                          # cinto alto
    c("peito", "body", (-1.0, 14.35, -3.7), (1.0, 16.1, -3.4), tira(COURO, True))
    c("peito", "body", (-2.4, 23.55, -2.75), (2.4, 24.55, 2.75), couro_b)                              # gola

    # ---- ombreiras caídas para fora: direita trincada, esquerda remendada
    cupula = chapa(COBRE, "blr", ((2, 2), (-4, -4)), 15)
    lab = chapa(CLARO, "blr", semente=16, risco=False)
    for lado, osso in ((-1, "rightArm"), (1, "leftArm")):
        x = lambda a, b: (min(lado * a, lado * b), max(lado * a, lado * b))
        g, pv = [0, 0, -8 * lado], [lado * 4.75, 25.6, 0]
        def om(x0, x1, y0, y1, z, tinta):
            a, b = x(x0, x1); c("peito", osso, (a, y0, -z), (b, y1, z), tinta, g, pv)
        topo = com_desenho(cupula, ("north", "up", "east", "west"), trinca, "3a190d") if lado < 0 else cupula
        om(4.8, 9.55, 21.9, 26.0, 3.15, topo)
        om(5.0, 9.0, 25.95, 26.6, 2.5, com_desenho(chapa(CLARO, "lr", semente=17), ("up", "north"), trinca, "3a190d") if lado < 0 else chapa(CLARO, "lr", semente=18))
        om(4.6, 9.9, 20.7, 22.15, 3.4, lab)
    # remendo: retalho escuro preso por quatro pregos no alto do ombro esquerdo
    def remendo(f, u, v, W, H):
        if u in (0, W - 1) and v in (0, H - 1): return hexc("eeb287")
        if v == H - 1 or u in (0, W - 1): return hexc("3a1c12")
        return hexc("6a3420" if acaso("rm", u // 2, v // 2) < .5 else "552a1c")
    c("peito", "leftArm", (6.7, 23.9, -3.45), (9.2, 26.2, -3.05), remendo, [0, 0, -8], [4.75, 25.6, 0])

    # ---- braços: manga de couro, tira, braçal no lado de fora, correias e luva
    p("peito", "rightArm", (-8.35, 14.6, -2.35), (-3.7, 23.9, 2.35), couro_e)
    p("peito", "rightArm", (-8.65, 19.6, -2.65), (-3.6, 20.7, 2.65), couro_t)
    p("peito", "rightArm", (-9.2, 14.95, -2.95), (-6.7, 19.2, 2.95), chapa(COBRE, "tblr", ((1, 2),), 21, False))
    p("peito", "rightArm", (-8.75, 16.6, -2.75), (-3.55, 17.7, 2.75), couro_t)
    p("peito", "rightArm", (-8.55, 11.75, -2.55), (-3.75, 14.8, 2.55), tira("4f3624"))
    p("peito", "rightArm", (-9.05, 12.0, -2.8), (-7.0, 14.6, 2.8), chapa(COBRE, "blr", semente=22, risco=False))

    # ---------------- calça: couro nas pernas (o esquerdo .07 maior, para não piscar no meio) e abas em degrau
    c("calca", "body", (-4.45, 11.55, -2.55), (4.45, 14.2, 2.55), couro_e)
    c("calca", "rightLeg", (-4.25, .4, -2.3), (.32, 12.15, 2.3), couro_b)
    c("calca", "leftLeg", (-.32, .45, -2.37), (4.25, 12.2, 2.37), couro_b)
    p("calca", "rightLeg", (-4.45, 6.5, -2.6), (-.2, 7.55, 2.6), tira(TIRA, True))              # correia da coxa (some sob a da joelheira)
    aba = chapa(COBRE, "bl", ((2, 1),), 31, False)
    for z0, z1, s in ((-3.25, -2.6, 0), (2.6, 3.2, 1)):
        p("calca", "saia_r", (-4.85, 10.6, z0), (-2.3, 14.0, z1), aba)
        p("calca", "saia_r", (-4.9, 9.5, z0 - .1), (-3.5, 10.75, z1 + .1), chapa(CLARO, "blr", semente=32 + s, risco=False))
    p("calca", "saia_r", (-5.1, 10.0, -2.65), (-4.35, 13.85, 2.7), chapa(FUNDO, "blr", ((2, 2), (-4, 2)), 34))

    # ---------------- bota: joelheira presa por correia, cano de cobre, correias atrás e biqueira
    c("bota", "rightLeg", (-4.33, .2, -2.45), (.4, 6.3, 2.45), couro_e)
    c("bota", "leftLeg", (-.4, .25, -2.52), (4.33, 6.35, 2.52), couro_e)
    p("bota", "rightLeg", (-4.6, 6.0, -2.8), (-.15, 7.7, 2.8), couro_t)
    p("bota", "rightLeg", (-3.85, 5.3, -3.6), (-.65, 8.8, -2.7), chapa(COBRE, "tblr", ((1, 1),), 41, False))
    p("bota", "rightLeg", (-4.55, .1, -2.75), (-.55, 5.15, 2.7), chapa(COBRE, "blr", semente=42))
    p("bota", "rightLeg", (-4.7, 0, -3.75), (-.45, 1.35, 2.85), chapa(CLARO, "tblr", semente=43, risco=False))
    for y in (1.75, 3.45):
        p("bota", "rightLeg", (-4.75, y, .3), (-.4, y + 1.05, 3.15), couro_t)
