"""Catedral, corte feminino: baile gótico. Saia em cúpula de vitral vermelho com traçado de ouro, corpete de arcos, mangas de
marfim, venda dourada e a rosácea redonda presa à nuca por uma haste."""
import math
from kit import *

O, OE, OC = "ab8a38", "6b5320", "d8b95c"                  # ouro velho
CHUMBO, ESCURO, PEDRA = "240a10", "2e2620", "4a4035"
R1, R2, R3, R4 = "c4203e", "96102c", "e8424c", "6d0b22"  # vidro
oiro, oiro2 = placa(O, OE, .10, 7), placa(OC, O, .08, 9)
marfim = placa("d3c7a6", "a8987a", .05, 5)


def vidro(x, y, sem):
    """um caco de vidro: cor por retalho, para o chumbo ler; só o miolo de alguns brilha"""
    k = acaso("v", sem, x, y)
    cor = hexc(R1 if k < .42 else R2 if k < .72 else R3 if k < .9 else R4)
    return (cor, True) if k > .82 and k < .9 else cor


def janelas(n, sem=0, rosa=True, rodape=1):
    """face de um pano da saia: `n` janelas ogivais altas; fio de ouro na moldura e vidro vermelho no resto"""
    def p(f, u, v, W, H):
        if f == "up": return tom(hexc(O), .1 if (u + v) % 3 else -.25)
        if f == "down": return hexc(ESCURO)
        if f in ("east", "west"): return hexc(O) if v in (0, H - 1) else hexc(OE)
        if v == 0: return hexc(OC)
        if v >= H - rodape: return hexc(O)
        lw = W / n
        i = min(n - 1, int(u / lw))
        a, b = round(i * lw), round((i + 1) * lw)
        x, w = u - a, b - a
        d = min(x, w - 1 - x)
        if d == 0: return hexc(OC) if x == 0 else hexc(OE)
        arco = max(0, 3 - d)                                # ogiva: os cantos de cima são de ouro
        if v <= arco: return hexc(O)
        meio = (w - 1) / 2
        if abs(x - meio) < .6:                              # mainel: fio de ouro embaixo do losango
            return hexc(O) if rosa and v < 6 else hexc(CHUMBO)
        if rosa:
            if abs(x - meio) + abs(v - 3) <= 1.6: return hexc(O)
            if v == 7: return hexc(O)
            if v == 8 or (v == 6 and d == 1): return hexc(CHUMBO)
        return vidro(int(x > meio), (v + 1) // 4, sem + i)
    return p


def telhado(sem=0):
    """faixa de cima da cúpula: pedra escura com nervuras de ouro em pé"""
    def p(f, u, v, W, H):
        if f == "up": return tom(hexc(O), -.1)
        if f == "down": return hexc(ESCURO)
        if v in (0, H - 1): return hexc(OC) if v == 0 else hexc(O)
        k = (u + sem) % 4
        if k == 0: return hexc(O)
        if k == 1: return hexc(OE)
        return hexc(CHUMBO) if H > 4 and v == H // 2 else hexc(ESCURO if v > H // 2 else PEDRA)
    return p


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
        if v == 0: return hexc("f0d57c")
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

    def corpo(f, u, v, W, H):
        if f in ("up", "down"): return hexc(OE)
        m = abs(u - (W - 1) / 2)
        if v == 0: return hexc(OC)
        if m < 1: return hexc(O)
        if int(m) % 4 == 3 or u in (0, W - 1): return hexc(O) if v > 2 else hexc(OC)
        return hexc(CHUMBO) if (int(m) % 4 == 1 and v % 5 != 4) else hexc(PEDRA if v < H * .5 else ESCURO)
    c("peito", "body", (-4.45, 12.9, -2.6), (4.45, 20.9, 2.6), corpo)
    ARCO = ["  OOOO  ", " OOkkOO ", "OOkrrkOO", "OkkrrkkO", "OkkkkkkO", "OOooooOO", "oooooooo"]
    p("peito", "body", (-4.5, 18.0, -3.55), (-.35, 22.2, -2.65), por(oiro, north=desenho(ARCO, {"O": OC, "o": O, "k": CHUMBO, "r": R2})))
    c("peito", "body", (-.6, 17.0, -3.7), (.6, 21.0, -2.75), oiro2)
    c("peito", "body", (-2.3, 13.2, -3.2), (2.3, 17.6, -2.7), por(oiro, north=desenho(
        ["OOOOOOOOO", "OkkkOkkkO", " OkkOkkO ", " OkkOkkO ", " OkOrOkO ", "  OrrrO  ", "  OOrOO  ", "   OOO   "], {"O": O, "k": CHUMBO, "r": R1}, base=corpo)))
    c("peito", "body", (-.7, 13.5, -3.55), (.7, 15.3, -3.15), desenho([" OO ", "OrrO", "OrrO", " OO "], {"O": OC, "r": R3}, "r"))
    p("peito", "body", (-4.3, 14.0, -3.0), (-3.2, 20.0, -2.55), oiro)                # nervuras do flanco
    c("peito", "body", (-3.4, 15.0, 2.55), (3.4, 23.0, 3.05), por(oiro, south=desenho(
        ["OOOOOOOOOOOO", "O.....O....O", "OkkO..O..OkO", "  OkO.O.OkO ", "   OkOOOkO  ", "    OkOkO   ", "     OOO    ", "     OOO    ", "    OOOOO   "],
        {"O": O, "k": CHUMBO}, base=corpo)))
    c("peito", "body", (-5.0, 12.4, -3.05), (5.0, 13.6, 3.05), oiro2)                # cinto

    # ---- braços: ombreira de marfim com friso, gola alta de ouro, manga de marfim e punhos
    p("peito", "rightArm", (-8.4, 22.6, -2.6), (-4.4, 24.7, 2.6), por(marfim, down=oiro))
    p("peito", "rightArm", (-8.8, 21.8, -2.9), (-4.3, 22.7, 2.9), oiro)
    p("peito", "rightArm", (-8.55, 24.6, -2.75), (-5.6, 25.3, 2.75), oiro2)
    p("peito", "rightArm", (-8.35, 20.4, -2.45), (-4.0, 21.9, 2.45), por(liso(ESCURO), north=telhado(0), south=telhado(0), west=telhado(2), east=telhado(2)))
    p("peito", "rightArm", (-8.2, 12.9, -2.3), (-3.7, 20.5, 2.3), marfim)
    p("peito", "rightArm", (-8.32, 16.7, -2.42), (-3.64, 17.4, 2.42), oiro)
    p("peito", "rightArm", (-8.36, 12.4, -2.46), (-3.6, 13.6, 2.46), oiro2)
    ASA = desenho(["  O", " OO", " Ok", "OOk", "Okk", "Okk", "OOO", "OOO"], {"O": OC, "k": OE})
    p("peito", "body", (-5.75, 23.0, -2.2), (-4.9, 27.6, -1.0), por(oiro, north=ASA, west=ASA, east=ASA), [0, 0, 7], [-5.3, 23, -1.6])

    # ---- calça: cúpula de oito lados; metade em cada perna
    p("calca", "rightLeg", (-4.25, .4, -2.32), (.16, 12.3, 2.32), liso("2a1116", False))
    c("calca", "body", (-4.75, 11.4, -2.9), (4.75, 12.6, 2.9), oiro)

    def andar(y1, y0, hw, d, th, tinta_frente, tinta_canto, tinta_lado, g):
        a, b = round(hw * .56, 2), round(d * .5, 2)              # onde a face reta vira o chanfro
        ang = math.degrees(math.atan2(d - b, hw - a)); L = math.hypot(hw - a, d - b)
        for osso, s, sem in (("saia_r", -1, 0), ("saia_l", 1, 1)):
            x0, x1 = sorted((s * .03, s * (a + .15)))
            c("calca", osso, (x0, y0, -d - g), (x1, y1, -d + th), tinta_frente(sem))
            c("calca", osso, (x0, y0 + .02, d - th), (x1, y1 - .02, d + g), tinta_frente(sem + 2))
            x0, x1 = sorted((s * hw, s * (hw - th)))
            c("calca", osso, (x0 - g, y0 + .04, -b - .15), (x1 + g, y1 - .04, b + .15), por(tinta_lado(sem), east=_de_lado(tinta_lado(sem)), west=_de_lado(tinta_lado(sem))))
            for z, giro, face in ((-(d + b) / 2, s * ang, "n"), ((d + b) / 2, -s * ang, "s")):
                mx = s * (a + hw) / 2
                # caixa fina deitada ao longo do chanfro, com a face de fora na linha do octógono
                zi = z + (th / 2) * (1 if face == "n" else -1) * math.cos(math.radians(ang))
                xi = mx - s * (th / 2) * math.sin(math.radians(ang))
                c("calca", osso, (xi - L / 2 - .1, y0 + .06, zi - th / 2), (xi + L / 2 + .1, y1 - .06, zi + th / 2),
                  tinta_canto(sem + (face == "s") * 2), [0, round(giro, 2), 0], [xi, (y0 + y1) / 2, zi])

    andar(12.35, 10.6, 5.35, 3.6, 1.2, lambda s: telhado(s), lambda s: telhado(s + 1), lambda s: telhado(s + 2), 0)
    andar(10.8, 7.2, 7.5, 5.1, 2.4, lambda s: janelas(1, 10 + s, False, 0), lambda s: janelas(1, 20 + s, False, 0), lambda s: janelas(2, 30 + s, False, 0), .03)
    andar(7.4, 1.2, 9.9, 6.8, 2.8, lambda s: janelas(1, 40 + s), lambda s: janelas(1, 50 + s), lambda s: janelas(2, 60 + s), 0)

    def rodape(s):
        def p_(f, u, v, W, H):
            if f == "up": return hexc(O)
            if v == 0 or u % 7 == 0: return hexc(OC)
            if v == 1: return hexc(O)
            return hexc(PEDRA) if (u // 3 + v) % 2 else hexc(ESCURO)
        return p_
    andar(1.35, .2, 10.0, 7.0, 1.1, rodape, rodape, rodape, .05)
    # contrafortes nos vértices do andar de baixo e pináculos curtos no de cima
    for x, z in ((-9.8, -3.4), (-5.5, -6.85), (-9.8, 3.4), (-5.5, 6.85)):
        for osso, s in (("saia_r", 1), ("saia_l", -1)):
            c("calca", osso, (s * x - .45, .25, z - .45), (s * x + .45, 7.9, z + .45), oiro)

    # ---- botas: sapato de marfim e ouro, quase todo sob a saia
    p("bota", "rightLeg", (-4.45, .1, -2.6), (-.16, 5.0, 2.6), marfim)
    p("bota", "rightLeg", (-4.6, 4.4, -2.75), (-.12, 5.4, 2.75), oiro)
    p("bota", "rightLeg", (-4.4, 0, -4.0), (-.35, 1.6, -2.45), oiro)
    _desencontra(A)


def _de_lado(t):
    """o pano do lado usa nas faces east/west o desenho que os outros usam na frente"""
    return lambda f, u, v, W, H: t("north", u, v, W, H)
