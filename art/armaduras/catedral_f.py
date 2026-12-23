"""Catedral, corte feminino: baile gótico. Saia em cúpula de vitral vermelho com traçado de ouro, corpete de arcos, mangas de
marfim, venda dourada e a rosácea redonda presa à nuca por uma haste."""
import math
import numpy as np
from kit import *

O, OE, OC = "8f7238", "57431f", "b39450"                  # ouro velho
CHUMBO, ESCURO, PEDRA = "240a10", "2e2620", "4a4035"
R1, R2, R3, R4 = "c4203e", "96102c", "e8424c", "6d0b22"  # vidro
oiro, oiro2 = placa(O, OE, .10, 7), placa(OC, O, .08, 9)
marfim = placa("d3c7a6", "a8987a", .05, 5)


def vidro(x, y, sem):
    """um caco de vidro: cor por retalho, para o chumbo ler; só o miolo de alguns brilha"""
    k = acaso("v", sem, x, y)
    cor = hexc(R1 if k < .42 else R2 if k < .72 else R3 if k < .9 else R4)
    return (cor, True) if k > .82 and k < .9 else cor


# ---- o vitral da saia, desenhado à mão (um gomo de largura; as linhas seguem a altura no mundo)
CORES = {"o": O, "O": OC, "d": OE, "k": "12090b", "R": "bc1a34", "V": "761026", "r": "dc5a76", "p": "2b221c", "P": "453a2e"}
CUPULA = (                      # (y de cima, y de baixo, desenho)
    (12.9, 10.5, ["OOOOOOOOOOO",                       # cinta: pedra escura com nervuras de ouro
                  "opPpokopPpo",
                  "opPpokopPpo",
                  "oppoOrOoppo",
                  "OOOOOOOOOOO"]),
    (10.5, 7.5,  ["dddoooooddd",                       # fileira pequena de arcos
                  "ddokkkkkodd",
                  "dokRRkRRkod",
                  "okRRRkRRRko",
                  "okRRRkRRRko",
                  "okVVVkVVVko",
                  "OOOOOOOOOOO"]),
    (7.5, 1.2,   ["dddddOddddd",                       # fileira grande: ogiva, rosa e duas lancetas
                  "ddddOkOdddd",
                  "ddOOkRkOOdd",
                  "dOkkRRRkkOd",
                  "OkRRRkRRRkO",
                  "okRRkrkRRko",
                  "okRRRkRRRko",
                  "okRRRkRRRko",
                  "okkkkkkkkko",
                  "okRRRkRRRko",
                  "okRRRkRRRko",
                  "okRRRkRRRko",
                  "okVRRkRRVko",
                  "okVVVkVVVko",
                  "okkkkkkkkko"]),
    (1.2, .25,   ["OOOOOOOOOOO",                       # soco de pedra
                  "opPPpOpPPpo"]),
)
PERFIL = ((12.9, 4.8), (10.5, 7.0), (7.5, 8.6), (4.0, 9.6), (.25, 10.0))     # (altura, meia-largura): a curva da cúpula
GOMOS = 12


def cor_cupula(t, y, gomo):
    """t = -1..1 através do gomo, y = altura no mundo"""
    for y1, y0, arte in CUPULA:
        if y >= y0 or y0 == .25: break
    l = arte[min(len(arte) - 1, max(0, int((y1 - y) / (y1 - y0) * len(arte))))]
    ch = l[min(10, max(0, int((t + 1) / 2 * 11)))]
    if abs(t) > .84: ch = "O" if t < 0 else "d"                    # a nervura entre dois gomos
    cor = hexc(CORES[ch])
    if ch in "RrV" and gomo % 2: cor = tom(cor, -.14)
    return (cor, True) if ch == "r" else cor


def cupula(A):
    """doze gomos planos por andar, cada um inclinado na curva; o furo da textura recorta o trapézio"""
    def anel(y, r, ang):                                   # vértice do dodecágono (achatado em z) no ângulo `ang`
        R = r / math.cos(math.pi / GOMOS); kz = .72 if y < 10 else .66
        return np.array([R * math.sin(ang), y, -R * kz * math.cos(ang)])
    faixas = [(a, b, cor_cupula, 0) for a, b in zip(PERFIL, PERFIL[1:])]
    faixas += [((7.9, 8.5), (7.1, 8.9), moldura, .3), ((1.2, 9.99), (.25, 10.15), moldura, .3)]    # duas cornijas em relevo
    for (y1, r1), (y0, r0), arte, saliencia in faixas:
        for g in range(GOMOS):
            a0, a1 = (g - .5) * 2 * math.pi / GOMOS, (g + .5) * 2 * math.pi / GOMOS
            Q = [anel(y1, r1 + saliencia, a0), anel(y1, r1 + saliencia, a1), anel(y0, r0 + saliencia, a1), anel(y0, r0 + saliencia, a0)]
            cx = sum(q[0] for q in Q) / 4
            lados = [("saia_r", None)] if cx < -.5 else [("saia_l", None)] if cx > .5 else [("saia_r", 1), ("saia_l", -1)]
            for osso, meio in lados:
                facho(A, osso, Q, g, meio, .07 if meio == -1 else 0, arte)


def moldura(t, y, gomo):
    """cornija saliente: fio claro, fio escuro"""
    return hexc(OE) if int((t + 1) * 4) % 4 == 0 else hexc(OC if (y % 1) > .5 else O)


def facho(A, osso, Q, gomo, meio, folga, arte=cor_cupula):
    """caixa fina no plano do gomo Q. `meio` = 1 ou -1: o gomo do meio dividido em dois, com 1,5 px de sobreposição"""
    ex = Q[2] - Q[3]; ex /= np.linalg.norm(ex)
    fora = np.cross(Q[3] - Q[0], ex); fora /= np.linalg.norm(fora)
    centro = sum(Q) / 4
    if np.dot(fora, centro - [0, centro[1], 0]) < 0: fora = -fora
    ez = -fora; ey = np.cross(ez, ex)
    if ey[1] < 0: ex, ey = -ex, -ey
    pts = [(float(np.dot(q - centro, ex)), float(np.dot(q - centro, ey))) for q in Q]
    amin, amax = min(p[0] for p in pts) - .12, max(p[0] for p in pts) + .12
    bmin, bmax = min(p[1] for p in pts) - .12, max(p[1] for p in pts) + .12
    cima, baixo = (pts[0], pts[1]), (pts[3], pts[2])
    htop, hbot = sum(p[1] for p in cima) / 2, sum(p[1] for p in baixo) / 2
    bordas = [sorted((cima[0][0], cima[1][0])), sorted((baixo[0][0], baixo[1][0]))]
    if meio:                                               # corta pela coordenada x do mundo, para cobrir o outro lado
        xs = [float((centro + a * ex)[0]) for a in (amin, amax)]
        lim = [(-.75 * meio - centro[0]) / ex[0], 0]
        if meio == 1: keep = lambda x: x <= .75
        else: keep = lambda x: x >= -.75
    def pintar(f, u, v, W, H):
        if f not in ("north", "south"): return None
        a = amax - (u + .5) * (amax - amin) / W if f == "north" else amin + (u + .5) * (amax - amin) / W
        b = bmax - (v + .5) * (bmax - bmin) / H
        k = min(1., max(0., (htop - b) / (htop - hbot)))
        e = bordas[0][0] + (bordas[1][0] - bordas[0][0]) * k
        d = bordas[0][1] + (bordas[1][1] - bordas[0][1]) * k
        if a < e - .24 or a > d + .24: return None
        P = centro + a * ex + b * ey
        if meio and not keep(P[0]): return None
        if f == "south": return hexc("2a1116")
        t = 2 * (a - e) / max(.01, d - e) - 1              # ex aponta para +x na frente: t cresce com o x
        return arte(t, float(P[1]), gomo)
    if meio:
        lim = sorted(((-9 * meio - centro[0]) / ex[0], (.75 * meio - centro[0]) / ex[0]))
        amin, amax = max(amin, lim[0]), min(amax, lim[1])
    o = centro + fora * folga
    R = np.column_stack([ex, ey, ez])
    rx = math.atan2(R[2, 1], R[2, 2]); ry = math.asin(max(-1, min(1, -R[2, 0]))); rz = math.atan2(R[1, 0], R[0, 0])
    giro = [round(-math.degrees(rx), 2), round(-math.degrees(ry), 2), round(math.degrees(rz), 2)]
    A.caixa("calca", osso, (o[0] + amin, o[1] + bmin, o[2] - .1), (o[0] + amax, o[1] + bmax, o[2] + .1), pintar,
            giro, [float(o[0]), float(o[1]), float(o[2])])


def rosacea(f, u, v, W, H):
    """a rosácea: aro de ouro, coroa de vidros redondos e doze pétalas vermelhas"""
    if f in ("east", "west"): return None if v < H * .22 or v > H * .78 else hexc(O)      # espessura, vista de lado
    if f not in ("north", "south"): return None
    R = 8.8
    x, y = (u + .5) / W * 2 * R - R, R - (v + .5) / H * 2 * R
    r, a = math.hypot(x, y), math.atan2(x, y)
    if r > R: return None
    passo = math.pi / 6
    if r > 8.1: return hexc(OC) if y > 0 else hexc(O)
    if r > 7.7: return hexc(CHUMBO)
    if r > 5.9:                                                # coroa de vidros separados por raios
        g = (a + passo / 2) % passo - passo / 2                # zero entre duas pétalas
        g = a % passo - passo / 2
        lado = abs(r * math.sin(g))
        if r < 6.45 or r * math.sin(passo / 2) - lado < .5: return hexc(O)
        return hexc(CHUMBO) if r > 7.25 and lado > .7 else (hexc(R1), True) if lado < .5 else hexc(R2)
    if r < 1.2: return hexc(ESCURO)
    if r < 1.9: return hexc(OC)
    k = round(a / passo); d = a - k * passo
    lado = abs(r * math.sin(d)); meia = r * math.sin(passo / 2)
    if meia - lado < .27: return hexc(O)
    if r > 5.4: return hexc(O) if lado > meia * .7 else (hexc(R1), True)
    if r > 3.2 and lado < .45: return (hexc(R3), True)
    return hexc(R1) if k % 2 else hexc(R2)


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

    def vara(peca, osso, a, b, e, tinta):
        d = [q - r for q, r in zip(b, a)]; L = math.sqrt(sum(q * q for q in d)); m = [(q + r) / 2 for q, r in zip(a, b)]
        giro = [round(-math.degrees(math.asin(d[2] / L)), 2), 0, round(math.degrees(math.atan2(-d[0], d[1])), 2)]
        c(peca, osso, (m[0] - e / 2, m[1] - L / 2, m[2] - e / 2), (m[0] + e / 2, m[1] + L / 2, m[2] + e / 2), tinta, giro, m)

    # ---- elmo: venda de ouro, rosácea e haste na nuca
    def venda(f, u, v, W, H):
        if f in ("up", "down"): return hexc(O)
        if v == 0: return hexc("d2b368")
        if v == H - 1: return hexc(OE)
        return hexc(OC) if v < H * .55 else hexc(O)
    c("elmo", "head", (-5.05, 26.8, -5.2), (5.05, 29.3, -4.8), venda)
    p("elmo", "head", (-5.15, 26.85, -4.85), (-4.8, 29.25, 4.85), venda)
    c("elmo", "head", (-5.05, 26.9, 4.75), (5.05, 29.2, 5.1), venda)
    c("elmo", "head", (-8.8, 21.4, 5.85), (8.8, 39.0, 6.45), rosacea)
    c("elmo", "head", (-.9, 27.2, 5.0), (.9, 29.0, 6.0), oiro2)                    # haste que sai da venda
    c("elmo", "head", (-1.1, 29.2, 6.3), (1.1, 31.2, 6.8), desenho([" OO ", "OrrO", "OrrO", " OO "], {"O": OC, "r": R4}))  # miolo de trás
    c("elmo", "head", (-1.0, 29.3, 5.5), (1.0, 31.1, 5.95), oiro2)                 # miolo da frente

    # ---- peito: colo de renda, colar, corpete de arcos
    def colo(f, u, v, W, H):
        if f in ("up", "down"): return hexc("3a2a20")
        if (u + v) % 3 == 0 and v % 2 == 0: return None
        return hexc("4a3226") if (u + v) % 2 else hexc(OE)
    c("peito", "body", (-4.35, 20.4, -2.35), (4.35, 24.3, 2.35), colo)
    c("peito", "body", (-2.6, 23.0, -2.95), (2.6, 24.45, -2.4), desenho(["OOOOOOOO", "o.OOOO.o", "  oOOo  "], {"O": OC, "o": O}, base=oiro))

    def justo(f, u, v, W, H):
        """corpete de ouro velho: barbatanas, flanco na sombra (afina a cintura) e arco sob o busto"""
        if f in ("up", "down"): return hexc(OE)
        if v == 0: return hexc(OC)
        if f in ("east", "west"): return hexc("3a2c18") if u % 3 else hexc(OE)
        m = abs(u - (W - 1) / 2)
        cintura = 3.6 + abs(v / max(1, H - 1) - .68) * 6.5          # meia-largura clara em texels: ampulheta
        if m > cintura: return hexc("3a2c18") if int(m) % 2 else hexc("2a1c14")
        if m > cintura - 1: return hexc(OC)
        if f == "south" and m < 1.2: return hexc("4a1018") if v % 2 else hexc(OE)
        if int(m) % 3 == 2: return hexc(OE)
        return hexc(O) if v < H * .75 else tom(hexc(O), -.15)
    c("peito", "body", (-4.4, 12.9, -2.55), (4.4, 21.2, 2.55), justo)
    p("peito", "body", (-4.3, 18.6, -3.3), (-.3, 21.6, -2.6), desenho(
        ["OOOOOOOO", "OooooooO", "oodooodo", "doodddoo", " ddddddd"], {"O": OC, "o": O, "d": OE}))
    c("peito", "body", (-1.7, 15.6, -3.0), (1.7, 19.0, -2.62), por(oiro, north=desenho(
        ["  OOO  ", " OkRkO ", "OkRrRkO", "ORrOrRO", "OkRrRkO", " OkRkO ", "  OOO  "], {"O": OC, "k": "12090b", "R": R2, "r": R3}, "r", base=justo)))
    c("peito", "body", (-4.75, 12.5, -3.2), (4.75, 13.5, 3.2), oiro)                  # cinto

    # ---- braços: manga de marfim lisa e colada, punho e um fio de ouro no alto
    def manga(f, u, v, W, H):
        if f == "up": return hexc(OC)
        if f == "down": return hexc(OE)
        if v in (1, H - 4): return hexc(O)
        if v >= H - 3: return hexc(OE if v == H - 1 else O)
        return tom(hexc("d3c7a6"), -.16 if u in (0, W - 1) else .06 if u == 2 else 0)
    p("peito", "rightArm", (-8.35, 12.9, -2.35), (-3.7, 24.35, 2.35), manga)

    # ---- calça: forro escuro e a cúpula de vitral, da cintura ao chão
    p("calca", "rightLeg", (-4.25, .4, -2.32), (.16, 12.3, 2.32), liso("2a1116", False))
    cupula(A)

    # ---- botas: sapato de marfim e ouro, quase todo sob a saia
    p("bota", "rightLeg", (-4.45, .1, -2.6), (-.16, 5.0, 2.6), marfim)
    p("bota", "rightLeg", (-4.6, 4.4, -2.75), (-.12, 5.4, 2.75), oiro)
    p("bota", "rightLeg", (-4.4, 0, -4.0), (-.35, 1.6, -2.45), oiro)
    _desencontra(A)


def _de_lado(t):
    """o pano do lado usa nas faces east/west o desenho que os outros usam na frente"""
    return lambda f, u, v, W, H: t("north", u, v, W, H)
