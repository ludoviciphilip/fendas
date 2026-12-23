"""Dragão, corte feminino: vestido de escamas vermelho-escuras com fenda, corpete de costelas, meia máscara de crânio,
ombreiras de osso, a espinha em brasa nas costas, uma única asa de osso (lado direito) e a cauda de pano em farrapos."""
import math
from kit import *

O, OE, OC, OT = "c9bd9e", "998e78", "e0d7bc", "4f463c"      # osso, sombra, luz, cova
V, VE, VC, PRETO = "601019", "330b11", "84161f", "140a0d"   # escama
BRASA, BRASA2 = "ff8a1e", "ffc04a"


def osso(cor, semente=0):
    """osso liso e velho: luz em cima, sombra embaixo, manchas largas"""
    c = hexc(cor)
    def p(f, u, v, W, H):
        r = acaso("o", semente, f, u // 2, v // 2)
        col = tom(c, .09) if r > .78 else tom(c, -.09) if r < .22 else c
        if f == "up": return tom(col, .14)
        if f == "down": return tom(col, -.36)
        if H > 2 and v == H - 1: return tom(col, -.32)
        if v == 0: return tom(col, .16)
        if W > 3 and u in (0, W - 1): return tom(col, -.18)
        return col
    return p


def escama(topo, sem=0, borda=True):
    """escamas em meia-lua presas à altura do mundo (`topo` = y de cima da caixa): o desenho continua de um anel ao outro"""
    def p(f, u, v, W, H):
        g = round((24 - topo) * PPU) + v
        linha = g // 4; x = u + (linha % 2) * 3
        k, j = x % 6, g % 4
        r = acaso("e", sem, linha, x // 6)
        col = hexc(VC if r > .86 else "56101a" if r < .25 else V)
        if (j == 3 and k in (2, 3)) or (j == 2 and k in (1, 4)) or (j == 1 and k in (0, 5)): col = hexc("2c0a10")
        elif j == 0 and k in (2, 3): col = tom(col, .09)
        if topo - v / PPU < 2.6: col = tom(col, -.24)
        if f == "down": col = hexc(PRETO)
        if f == "up": col = hexc(VE)
        if borda and W > 3 and u in (0, W - 1) and f != "up": col = tom(col, -.25)
        return col
    return p


def farrapo(y1, sem=0, dente=0, furos=.07):
    """pano de cauda: quase preto em cima, vinho queimado embaixo, línguas desiguais e buracos"""
    def p(f, u, v, W, H):
        if f == "down": return None
        if f == "up":
            if H > 3 and v >= H - round(acaso("u", sem, u // 2) * 3): return None
            return hexc("3b1418" if y1 < 3 else "2a0b10")
        y = y1 - v / PPU
        i = int((u - W / 2 + 40) // 2) if f in ("north", "south") else u // 2
        if dente:
            corte = round(acaso("r", sem, f in ("east", "west"), i) * dente) + (u % 2) * 2
            if v >= H - corte: return None
        if y < 7 and acaso("h", sem, i, v // 3) < furos: return None
        k = acaso("k", sem, i)
        col = hexc("2e0c11" if y > 9 else "3b1418" if y > 4 else "451a1d")
        col = tom(col, .08) if k > .72 else tom(col, -.25) if k < .25 else col
        return col
    return p


def renda(cor, sem=0):
    c = hexc(cor)
    def p(f, u, v, W, H):
        if f in ("up", "down"): return tom(c, -.1)
        a, b = (u + sem) % 5, (v + (u + sem) // 5 * 2) % 5
        if (a, b) in ((0, 0), (1, 1)): return None
        if (a, b) in ((2, 3), (3, 2), (3, 3)): return tom(c, .22)
        return tom(c, -.12) if (u + v) % 2 else c
    return p


def brasa(f, u, v, W, H):
    k = acaso("b", u, v)
    return (hexc(BRASA2 if k > .7 else BRASA if k > .3 else "c2410f"), True)


def _desencontra(A):
    """empurra .05 para fora toda face que caia no mesmo plano de outra (mesmo osso, caixas sem giro), para não piscar"""
    C = [c for c in A.cubos if not c["giro"]]
    for _ in range(12):
        mexeu = False
        for i, a in enumerate(C):
            for b in C[i + 1:]:
                if a["osso"] != b["osso"]: continue
                for k in range(3):
                    if not all(min(a["ate"][j], b["ate"][j]) - max(a["de"][j], b["de"][j]) > .05 for j in range(3) if j != k): continue
                    for lado, s in (("de", -1), ("ate", 1)):
                        if abs(a[lado][k] - b[lado][k]) < .045: b[lado][k] = a[lado][k] + s * .05; mexeu = True
        if not mexeu: return


def monta(A):
    c, p = A.caixa, A.par
    o1, o2, o3 = osso(O, 1), osso(OE, 2), osso(OC, 3)
    vazio = lambda f, u, v, W, H: None

    def vara(peca, osso_, a, b, e, tinta):
        d = [q - r for q, r in zip(b, a)]; L = math.sqrt(sum(q * q for q in d)); m = [(q + r) / 2 for q, r in zip(a, b)]
        giro = [round(-math.degrees(math.asin(d[2] / L)), 2), 0, round(math.degrees(math.atan2(-d[0], d[1])), 2)]
        c(peca, osso_, (m[0] - e / 2, m[1] - L / 2, m[2] - e / 2), (m[0] + e / 2, m[1] + L / 2, m[2] + e / 2), tinta, giro, m)

    # ---- elmo: meia máscara de crânio só na metade de cima do rosto, puxada para o lado esquerdo do personagem
    CORES = {"o": O, "c": OC, "e": OE, "t": OT, "k": PRETO, "y": "b3261c"}
    testa = desenho(["    cccccc      ",                       # coluna 0 = x maior (lado esquerdo do personagem)
                     "  cccccccccc    ",
                     " cccccccccccc   ",
                     "cttccccccccttcc ",
                     "kkkttccccttkkkcc",
                     "kykkocccokkykooc",
                     "okkkoocoookkkooo",
                     " oooooocoooooo  "], CORES)
    c("elmo", "head", (-2.0, 28.4, -5.35), (5.1, 32.7, -4.8), por(o1, north=testa, south=testa))
    c("elmo", "head", (2.0, 30.9, -5.8), (5.3, 31.8, -5.05), o3, [0, 0, 16], [3.6, 31.3, -5.3])   # sobrancelhas
    c("elmo", "head", (-1.9, 30.9, -5.75), (1.1, 31.8, -5.0), o3, [0, 0, -16], [-.4, 31.3, -5.3])
    c("elmo", "head", (.4, 28.7, -6.7), (3.0, 30.6, -5.3), por(o1, up=o3))         # focinho curto
    c("elmo", "head", (.75, 28.0, -7.5), (2.65, 29.6, -6.4), por(o3, north=desenho(["cccc", "kcck", "oooo", "c oc"], CORES)))
    c("elmo", "head", (1.2, 30.4, -6.0), (2.2, 33.6, -5.25), o3)                   # crista
    c("elmo", "head", (4.5, 27.9, -5.2), (5.35, 30.0, -3.6), o2)                   # aba da máscara na têmpora
    # um chifre grande do lado da máscara e um toco do outro
    pts = ((3.8, 32.4, -4.9), (5.8, 35.6, -4.2), (6.8, 37.8, -2.2), (6.6, 39.0, .4))
    for a, b, e, t in zip(pts, pts[1:], (1.7, 1.2, .7), (o1, o1, o3)):
        vara("elmo", "head", a, b, e, t)
    vara("elmo", "head", (-1.0, 32.4, -4.9), (-2.3, 34.4, -4.4), 1.0, o2)
    tira = liso("3a1a17")
    p("elmo", "head", (-5.1, 29.5, -4.85), (-4.8, 30.5, 4.9), tira)
    c("elmo", "head", (-5.05, 29.55, 4.8), (5.05, 30.45, 5.1), tira)
    c("elmo", "head", (-4.9, 29.55, -5.15), (-3.3, 30.45, -4.87), tira)

    # ---- peito: decote de renda, corpete de escama e costelas
    c("peito", "body", (-4.35, 20.6, -2.35), (4.35, 24.3, 2.35), renda("2b0d12", 1))
    c("peito", "body", (-4.45, 12.6, -2.55), (4.45, 21.2, 2.55), escama(21.2, 3))
    p("peito", "body", (-4.25, 18.9, -3.5), (-.35, 21.7, -2.55), escama(21.7, 5))           # busto
    vara("peito", "body", (-4.5, 23.9, -3.0), (-.4, 21.2, -3.75), .75, o3)                  # clavículas
    vara("peito", "body", (4.5, 23.9, -3.0), (.4, 21.2, -3.75), .75, o3)
    c("peito", "body", (-.55, 16.0, -3.9), (.55, 21.6, -3.1), o3)                           # esterno
    for y, x, g in ((18.9, 4.5, 9), (17.0, 4.2, 12), (15.2, 3.7, 15)):
        p("peito", "body", (-x, y - .4, -3.3), (-.4, y + .45, -2.5), o1, [0, 0, -g], [-.5, y, -2.9])
    # cinto de osso em V
    p("peito", "body", (-5.0, 12.9, -3.15), (-1.1, 14.1, -2.55), o1, [0, 0, -12], [-1.1, 13.1, -2.9])
    c("peito", "body", (-1.35, 11.9, -3.45), (1.35, 13.6, -2.8), por(o3, north=desenho([" cc ", "ceec", "cttc", " cc "], CORES)))
    p("peito", "body", (-5.05, 12.8, -2.6), (-4.35, 14.0, 3.0), o2)
    c("peito", "body", (-4.4, 12.75, 2.5), (4.4, 13.95, 3.15), o1)
    # costas: brasa, espinha e costelas
    c("peito", "body", (-2.9, 15.2, 2.5), (2.9, 21.4, 2.75), desenho(
        ["b....bb....b", "............", ".bb.bbbb.bb.", "............", "bbb.bbbb.bbb", "............", ".bb.bbbb.bb.", "............", "..bbbbbbbb..", "....bbbb...."],
        {"b": BRASA}, "b", base=escama(21.4, 9)))
    p("peito", "body", (-.35, 15.4, 2.75), (-.1, 22.8, 3.0), brasa)
    for i, y in enumerate((13.9, 15.6, 17.3, 19.0, 20.7, 22.4)):
        c("peito", "body", (-.85 + .02 * i, y, 3.0), (.85 - .02 * i, y + 1.2, 4.1 - .03 * i), o3)
    for y, x in ((15.7, 3.6), (17.4, 4.3), (19.1, 4.4), (20.8, 4.1)):
        p("peito", "body", (-x, y, 2.7), (-.7, y + .75, 3.45), o1, [0, 0, -7], [-.7, y + .4, 3])

    # ---- ombreiras de osso em três camadas
    p("peito", "rightArm", (-9.6, 22.2, -3.1), (-4.0, 24.9, 3.1), o1)
    p("peito", "rightArm", (-8.9, 24.8, -2.5), (-4.6, 25.9, 2.5), o3)
    p("peito", "rightArm", (-10.1, 20.6, -2.7), (-7.4, 22.4, 2.7), o2)
    # manga justa de escama até o pulso, com o punho pintado
    def manga(f, u, v, W, H):
        if f not in ("up", "down") and v >= H - 2: return hexc("2a0b10" if v == H - 1 else O)
        return escama(24.35, 11)(f, u, v, W, H)
    p("peito", "rightArm", (-8.35, 13.0, -2.35), (-3.7, 24.35, 2.35), manga)

    # ---- a asa: um lado só (direito). Ombro, braço, antebraço e quatro dedos abertos
    raiz, cot, pulso = (-1.6, 20.6, 4.1), (-9.6, 25.4, 4.9), (-13.6, 33.4, 5.4)
    vara("peito", "body", raiz, cot, 1.15, o2)
    vara("peito", "body", cot, pulso, 1.0, o1)
    c("peito", "body", (pulso[0] - .85, pulso[1] - .85, pulso[2] - .7), (pulso[0] + .85, pulso[1] + .85, pulso[2] + .7), o3)
    vara("peito", "body", pulso, (-12.4, 36.8, 5.2), .6, o3)                                # polegar
    for i, (meio, fim) in enumerate((((-18.4, 33.0, 5.6), (-21.0, 28.4, 5.8)), ((-18.2, 28.8, 5.5), (-19.4, 22.6, 5.7)),
                                     ((-15.8, 27.2, 5.4), (-15.8, 18.8, 5.6)), ((-12.6, 27.4, 5.2), (-11.8, 19.8, 5.4)))):
        vara("peito", "body", (pulso[0], pulso[1], pulso[2] + .03 * i), meio, .75, o1)
        vara("peito", "body", meio, fim, .5, o3)

    # ---- calça: meia de renda, saia de escama em anéis com fenda do lado esquerdo
    c("calca", "rightLeg", (-4.25, .4, -2.32), (.16, 12.3, 2.32), renda("24090e", 3))
    def perna(f, u, v, W, H):
        """perna clara de osso, com tiras de couro vermelho-escuro"""
        if f == "up": return hexc("3a0f12")
        if v % 6 == 5: return hexc("6d1c1e")
        col = hexc("b4a88c" if u in (0, W - 1) else "d3c8a8")
        return tom(col, -.14) if v % 6 == 4 else col
    c("calca", "leftLeg", (-.16, .4, -2.34), (4.3, 12.3, 2.34), perna)
    osso_perna = lambda f, u, v, W, H: tom(hexc(OC), -.36) if v == H - 1 or u in (0, W - 1) else hexc(OC) if u in (1, 2) or v == 0 else hexc(O)
    c("calca", "leftLeg", (.4, 8.9, -2.95), (4.1, 11.0, -2.3), osso_perna)         # placa da coxa
    c("calca", "leftLeg", (.8, 6.3, -3.3), (3.7, 8.3, -2.3), osso_perna)           # joelheira
    c("calca", "leftLeg", (1.1, 2.6, -3.0), (3.4, 6.0, -2.3), osso_perna)          # canela
    c("calca", "body", (-4.7, 11.3, -2.8), (4.7, 12.8, 2.8), escama(12.8, 1))
    aneis = [(12.6, 9.0, 5.3, 3.25, 3.2, 2.6, 0), (9.8, 6.0, 5.6, 3.4, 3.4, 4.0, 0), (6.8, 3.0, 6.1, 3.55, 3.7, 4.6, 1), (3.8, .3, 6.8, 3.8, 4.1, 5.2, 2)]
    for i, (y1, y0, m, fr, co, fenda, dente) in enumerate(aneis):
        g = .05 * (i % 2)
        tinta = escama(y1, 20 + i)
        if dente: tinta = rasgado(tinta, dente + 1, 40 + i, 2)
        # frente: a fenda fica entre x = .2 e x = fenda (lado esquerdo do personagem)
        c("calca", "saia_r", (-m - g, y0, -fr - g), (.25, y1, -fr + .8), tinta)
        c("calca", "saia_l", (fenda + .25, y0 + .04, -fr + g), (m + g, y1 - .04, -fr + .85), tinta)
        for osso_, s in (("saia_r", -1), ("saia_l", 1)):
            a, b = sorted((s * (m + .04), s * (m - .9)))
            c("calca", osso_, (a, y0 + .06, -fr + .75), (b, y1 - .06, co - .75), tinta)
            a, b = sorted((s * .04, s * m))
            c("calca", osso_, (a, y0 + .02, co - .8), (b, y1 - .02, co + g), tinta)
        # ourela preta da fenda
        c("calca", "saia_l", (fenda, y0 + .1, -fr - .15), (fenda + .45, y1 - .1, -fr + .4), liso(PRETO, False))
    # placas de osso nos quadris
    p("calca", "saia_r", (-5.95, 9.2, -2.4), (-5.2, 12.9, -.6), o1, [0, 0, -6], [-5.4, 12.9, -1.5])

    # ---- cauda: pano em farrapos da cintura ao chão, abrindo para trás, e duas pontas nos lados
    c("calca", "cauda", (-4.4, 6.4, 3.6), (4.4, 12.4, 4.15), farrapo(12.4, 61, 1), [7, 0, 0], [0, 12.4, 3.6])
    c("calca", "cauda", (-6.8, 2.6, 4.3), (6.8, 8.0, 4.85), farrapo(8.0, 63, 5), [16, 0, 0], [0, 8.0, 4.3])
    c("calca", "cauda", (-8.4, .3, 5.6), (8.4, 4.4, 6.15), farrapo(4.4, 65, 4), [26, 0, 0], [0, 4.4, 5.6])
    c("calca", "cauda", (-9.4, .2, 6.9), (9.4, 1.9, 8.9), farrapo(1.9, 67, 0, .0))
    p("calca", "cauda", (-8.3, 1.2, 3.4), (-5.6, 11.6, 3.9), farrapo(11.6, 71, 9, .12), [0, 0, -12], [-6.0, 11.6, 3.6])
    p("calca", "cauda", (-10.0, .4, 4.6), (-7.6, 7.6, 5.1), farrapo(7.6, 73, 8, .16), [0, 0, -10], [-8.0, 7.6, 4.8])
    # ---- sapatos escuros
    p("bota", "rightLeg", (-4.45, .1, -2.6), (-.14, 4.2, 2.6), couro("1d1013"))
    c("bota", "rightLeg", (-4.55, 3.7, -2.7), (-.12, 4.6, 2.7), o2)
    p("bota", "rightLeg", (-4.3, 0, -4.4), (-.3, 1.6, -2.5), couro("261216"))
    _desencontra(A)
