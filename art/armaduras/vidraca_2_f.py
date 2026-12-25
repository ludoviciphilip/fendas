"""Vidraça Partida, corte feminino (visual 2): rosácea atrás da cabeça, véu preto, tiara de ferro, vestido de coluna com
nervuras de ferro, abas de vitral no quadril e uma cauda de cacos partidos. A rosácea é um disco pintado pixel a pixel."""
import math
from kit import *
from vidraca_f import mundo, caco, poli, leque, cor_do_caco, vara, cristal, descola, tecido, pano_com_cacos, VIDRO, CHUMBO

PANO, PANO2 = "1c191f", "121015"
VIDRO.update(musgo=("823040", "622030", "441420", "c84a5a"), breu=("5c2448", "461a38", "301028", "a8487a"), anil=("344478", "263058", "181e3c", "6f8ad8"))
FERRO, FERRO2, FERROC = "504b57", "2b2731", "938c9e"


def vitral(sementes, chumbo=.34):
    def fn(x, y):
        d = sorted((math.hypot(x - a[0], y - a[1]), i) for i, a in enumerate(sementes))
        if d[1][0] - d[0][0] < chumbo: return hexc(CHUMBO)
        a = sementes[d[0][1]]; claro, meio, escuro, _ = map(hexc, VIDRO[a[2]])
        dx, dy = x - a[0], y - a[1]
        return claro if dy - dx > .45 else escuro if dy - dx < -.9 else meio
    return fn


def ferro(f, u, v, W, H):
    if f == "up": return hexc(FERROC)
    if f == "down" or v == H - 1: return hexc(FERRO2)
    return hexc(FERROC) if v == 0 else hexc(FERRO)


def vidro(cor, x, y, cx, cy, aceso=False):
    claro, meio, escuro, luz = map(hexc, VIDRO[cor])
    if aceso and math.hypot(x - cx, y - cy) < .42: return (luz, True)
    d = (y - cy) - (x - cx)
    return claro if d > .35 else escuro if d < -.7 else meio


def rosacea(R, cx, cy, aro=(FERRO, FERRO2)):
    """disco de vitral: aro de ferro, coroa de 16 janelas, coroa de 12 pétalas, miolo"""
    def cor(x, y):
        dx, dy = x - cx, y - cy
        r, a = math.hypot(dx, dy), math.atan2(dx, dy)
        if r > R: return None
        if r > R - .5: return hexc(aro[1] if r > R - .25 else aro[0])
        if r > R - .9: return hexc(CHUMBO)
        polar = lambda rr, aa: (cx + rr * math.sin(aa), cy + rr * math.cos(aa))

        def ogiva(n, r0, r1, fase=0.):
            """(índice, dentro?) da pétala em ogiva: estreita na raiz, larga perto da ponta, arco em cima"""
            p = 2 * math.pi / n; k = round((a - fase) / p); d = a - fase - k * p
            t = (r - r0) / (r1 - r0)
            if not 0 <= t <= 1: return k % n, False
            meia = r * math.sin(p / 2) * (1 if t < .68 else max(0., 1 - ((t - .68) / .34) ** 2))
            return k % n, meia - abs(r * math.sin(d)) > .3
        if r > R * .52:                                   # coroa de fora: 16 ogivas compridas e gotas entre as pontas
            k, dentro = ogiva(16, R * .52, R - 1.0)
            if dentro:
                c = ("rubi", "safira", "vinho", "safira")[k % 4] if abs(math.sin(a)) > .2 or math.cos(a) < 0 else "rubi"
                return vidro(c, x, y, *polar(R * .72, k * math.pi / 8), aceso=k % 4 == 1)
            k = round((a - math.pi / 16) / (math.pi / 8)); mx, my = polar(R - 1.55, k * math.pi / 8 + math.pi / 16)
            if math.hypot(x - mx, y - my) < .72: return vidro("ambar", x, y, mx, my, k % 4 == 0)
            return hexc(CHUMBO)
        if r > R * .47: return hexc(FERRO2)
        if r > R * .16:                                   # miolo: 10 pétalas, as do alto de âmbar
            k, dentro = ogiva(10, R * .16, R * .47)
            if not dentro: return hexc(CHUMBO)
            topo = k in (0, 1, 9)
            return vidro("ambar" if topo else ("safira", "rubi")[k % 2], x, y, *polar(R * .34, k * math.pi / 5), aceso=topo)
        if r > R * .11: return hexc(CHUMBO)
        return vidro("rubi", x, y, cx, cy, True)
    return cor


def disco(R, cx, cy, aro=(FERRO, FERRO2)):
    q = rosacea(R, cx, cy, aro)
    def fn(f, x, y):
        if x is None: return None
        if f in ("east", "west"): return None if abs(y - cy) > R * .45 else hexc(aro[1])
        return q(x, y)
    return mundo(cx - R, cx + R, cy - R, cy + R, fn)


def lasca(z0, y0, z1, y1, larg, cor, veio=False):
    """caco grande e alongado da raiz à ponta"""
    return caco((z0, y0), (z1, y1), larg, cor, veio, .55, .16)


def monta(A):
    c, p = A.caixa, A.par

    # ---- elmo: rosácea na nuca, tiara de ferro com gema roxa e véu comprido
    R, CY = 10.6, 32.6
    c("elmo", "head", (-R, CY - R, 6.1), (R, CY + R, 6.6), disco(R, 0, CY))
    c("elmo", "head", (-1.0, 27.6, 4.9), (1.0, 29.6, 6.2), ferro)                        # haste até a nuca

    veu = tecido(2, "34303c", 4)

    def veu_t(x0, x1, y0, y1, z0, z1, sem):
        return rasgado(mundo(x0, x1, y0, y1, veu, z0, z1), 4, sem, 2)
    c("elmo", "head", (-5.2, 19.5, 4.75), (5.2, 32.6, 5.15), veu_t(-5.2, 5.2, 19.5, 32.6, 4.7, 5.2, 3))
    p("elmo", "head", (-5.5, 22.4, -2.6), (-5.05, 32.5, 4.8), veu_t(-5.5, -5.05, 22.4, 32.5, -2.6, 4.8, 5), [0, 0, -6], [-5.1, 32.5, 0])
    p("elmo", "head", (-6.3, 19.0, .8), (-5.7, 27.0, 4.6), veu_t(-6.3, -5.7, 19.0, 27.0, .8, 4.6, 9), [0, 0, -5], [-6, 27, 0])
    p("elmo", "head", (-5.3, 23.0, -5.15), (-4.3, 31.6, -4.75), veu_t(-5.3, -4.3, 23.0, 31.6, -5.2, -4.7, 7))   # cortina do rosto
    p("elmo", "head", (-7.6, 16.8, 3.0), (-6.0, 24.6, 3.4), veu_t(-7.6, -6.0, 16.8, 24.6, 3.0, 3.4, 13), [0, 0, -9], [-6, 24.6, 3.2])
    p("elmo", "head", (-6.4, 25.4, -2.8), (-5.45, 26.0, 4.6), liso(FERRO2))
    c("elmo", "head", (-4.9, 32.4, -4.9), (4.9, 32.9, 5.1), liso(PANO))
    aro = lambda f, u, v, W, H: hexc(FERROC) if v == 0 or f == "up" else hexc(FERRO2) if v == H - 1 or u % 4 == 1 else hexc(FERRO)
    c("elmo", "head", (-5.45, 30.9, -5.65), (5.45, 32.1, -5.15), aro)
    p("elmo", "head", (-5.65, 30.93, -5.4), (-5.2, 32.07, 4.6), aro)
    tiara = desenho(["         cc         ", "        cPPc        ", "  c    cfPpfc    c  ", " cfc  cffPpffc  cfc ", "cfkfccfkffkkffkfccfk"
                     , "ffffffffffffffffffff"],
                    {"c": FERROC, "f": FERRO, "k": FERRO2, "P": "c862c8", "p": "6c2f72"}, "P")
    c("elmo", "head", (-5.0, 31.6, -5.75), (5.0, 35.4, -5.4), tiara)
    pend = desenho(["cfffffffffffffffffc", " k f k cffc k f k ", "       kPpk       ", "        kk        "], {"c": FERROC, "f": FERRO, "k": FERRO2, "P": "c862c8", "p": "6c2f72"}, "P")
    c("elmo", "head", (-4.7, 29.2, -5.55), (4.7, 31.1, -5.3), pend)

    # ---- peito: corpete preto, gola e colar de ferro, listra de vitral na cintura
    faixa = [poli([(-.95, 18.6), (.95, 18.2), (.3, 15.8), (-.8, 16.4)], "rubi", True), poli([(-.8, 16.0), (.9, 15.2), (.6, 13.6), (-.9, 14.0)], "vinho"),
             poli([(-.7, 20.8), (.8, 20.4), (.8, 18.8), (-.9, 18.9)], "vinho")]

    def corpo(f, x, y):
        if x is not None and f == "north":
            if abs(x) < 1.15 and 13.6 < y < 20.6: return cor_do_caco(faixa, x, y, .24) or hexc(CHUMBO)
            if 1.15 <= abs(x) < 1.6 and y < 20.8: return hexc(FERROC if y % 2 > 1.2 else FERRO)
            if y < 19 and abs(abs(x) - (2.0 + (y - 13) * .24)) < .27: return hexc(FERRO)
        return tecido(3)(f, x, y)
    c("peito", "body", (-4.4, 12.7, -2.5), (4.4, 24.3, 2.5), mundo(-4.4, 4.4, 12.7, 24.3, corpo))
    p("peito", "body", (-4.2, 18.4, -3.1), (-1.5, 20.8, -2.4), mundo(-4.2, -1.5, 18.4, 20.8, corpo))
    colar = desenho(["cffffffffffffffc", "f.k.ffffffff.k.f", "fk..kfPPPPfk..kf", " fffk.fPpf.kfff ", "   kfffkkfffk   ", "  c   kffk   c  ", "       cc       "],
                    {"c": FERROC, "f": FERRO, "k": FERRO2, "P": "e24a62", "p": "8a1532", ".": PANO}, "P", base=liso(PANO, False))
    c("peito", "body", (-4.3, 20.2, -3.45), (4.3, 23.9, -3.0), por(liso(PANO), north=colar))
    c("peito", "body", (-4.2, 23.4, -3.2), (4.2, 24.6, 2.9), por(couro(PANO2, FERROC)))
    for y, m in ((17.2, 4.5), (12.4, 4.7)):
        c("peito", "body", (-m, y, -m + 1.7), (m, y + .9, m - 1.7), ferro)
    p("peito", "body", (-4.6, 12.9, -3.2), (-1.6, 14.2, -2.7), ferro, [0, 0, -16])
    c("peito", "body", (-1.1, 11.6, -3.65), (1.1, 13.9, -3.15), desenho([" cc ", "cPpc", "cppc", " cc "], {"c": FERROC, "P": "e24a62", "p": "8a1532"}, "P"))

    # ---- ombros e mangas pretas, punho de ferro; a mão fica de fora
    p("peito", "rightArm", (-8.9, 22.6, -2.9), (-4.2, 24.6, 2.9), couro(PANO, FERRO))
    p("peito", "rightArm", (-9.1, 22.1, -3.0), (-4.2, 22.8, 3.0), ferro)
    manga = mundo(-8.35, -3.7, 13.6, 22.6, tecido(6, "262129"))
    p("peito", "rightArm", (-8.35, 13.6, -2.33), (-3.7, 22.6, 2.33), manga)
    p("peito", "rightArm", (-8.9, 15.2, -2.7), (-3.72, 17.6, 2.7), mundo(-8.9, -3.72, 15.2, 17.6, tecido(1, PANO)))
    p("peito", "rightArm", (-9.1, 14.5, -2.85), (-3.74, 15.4, 2.85), ferro)

    # ---- calça: coluna preta com nervuras de ferro
    p("calca", "rightLeg", (-4.25, .4, -2.32), (.16, 12.3, 2.32), liso(PANO2, False))
    base = tecido(0)

    def coluna(f, x, y):
        if x is None: return base(f, x, y)
        if f in ("north", "south"):
            for x0, k in ((1.15, .02), (3.2, .11)):
                d = abs(x) - (x0 + (12.6 - y) * k)
                if abs(d) < .3: return hexc(FERROC if int(y * 2) % 7 == 0 else FERRO)
                if -.8 < d < 0: return hexc("0a080c")
        if y < 1.2: return hexc(FERRO if int((x + 20) * 2) % 3 else FERRO2)
        return base(f, x, y)
    # flancos: vidro escuro em pedaços grandes; as costas são pano preto, o vão entre os cacos da cauda
    grandes = [lasca(-3.6, 12.6, -1.6, 5.4, 3.2, "vinho"), lasca(.0, 11.8, 2.2, 4.6, 3.4, "musgo", True), lasca(-4.2, 6.6, -2.4, .4, 3.4, "anil"),
               lasca(-.8, 5.0, 1.6, -.2, 3.2, "vinho"), lasca(2.8, 9.0, 5.0, 2.4, 3.2, "rubi"), lasca(3.0, 4.0, 5.8, .4, 3.0, "breu"),
               lasca(-6.6, 3.8, -5.4, .2, 2.6, "musgo")]

    def mosaico(f, x, y):
        if x is None: return hexc(PANO2)
        return cor_do_caco(grandes, x, y, .42) or hexc(PANO2)
    c("calca", "body", (-4.6, 11.2, -2.8), (4.6, 12.9, 2.8), couro(PANO, FERRO))
    aneis = [(12.8, 10.6, 4.6, 3.0, 3.1), (10.8, 8.4, 4.8, 3.6, 3.8), (8.6, 6.2, 5.0, 4.4, 4.6), (6.4, 4.2, 5.25, 5.4, 5.5),
             (4.4, 2.2, 5.45, 6.5, 6.5), (2.4, .25, 5.7, 7.6, 7.5)]
    for i, (y1, y0, m, fr, co) in enumerate(aneis):
        g = .03 * (i % 2)
        esp = max(.7, fr - (aneis[i - 1][3] if i else fr) + .5)        # o degrau de baixo entra sob o de cima
        espc = max(.7, co - (aneis[i - 1][4] if i else co) + .5)
        for osso, x0, x1 in (("saia_r", -m, .75), ("saia_l", -.75, m)):
            z = -fr - g - (.06 if osso == "saia_l" else 0)
            c("calca", osso, (x0, y0, z), (x1, y1, z + esp), mundo(x0, x1, y0, y1, coluna))
            a, b = (x0 + .12, .7) if osso == "saia_r" else (-.7, x1 - .12)
            zc = co + g + (.16 if osso == "saia_l" else .1)
            c("calca", osso, (a, y0 + .02, zc - espc), (b, y1 - .02, zc), mundo(a, b, y0, y1, tecido(4, PANO2)))
        for osso, s in (("saia_r", -1), ("saia_l", 1)):
            a, b = sorted((s * (m + .05), s * (m - .9)))
            c("calca", osso, (a - g, y0 + .04, -fr + .55), (b + g, y1 - .04, co - .4), mundo(a, b, y0 + .04, y1 - .04, mosaico, -fr + .55, co - .4))

    # ---- abas de vitral no quadril: dois gumes compridos de cada lado, na frente e de lado
    ab = [caco((-3.2, 13.0), (-3.9, 4.6), 2.6, "vinho", False, .3), caco((-4.6, 12.8), (-6.4, 5.8), 2.6, "rubi", True, .35),
          caco((-2.6, 12.9), (-2.3, 7.4), 1.8, "safira", False, .3)]
    for s, osso in ((1, "saia_r"), (-1, "saia_l")):
        x0, x1 = sorted((-8.0 * s, -1.2 * s))
        for y0, y1, z in ((4.2, 6.4, -5.85), (6.4, 8.6, -4.85), (8.6, 10.8, -4.05), (10.8, 13.6, -3.5)):   # acompanham a frente de cada anel
            fn = leque(ab, -8.0, -1.2, y0, y1, .34)
            t = fn if s == 1 else (lambda g: lambda f, u, v, W, H: g(f, W - 1 - u, v, W, H))(fn)
            c("calca", osso, (x0, y0, z), (x1, y1, z + .4), t)

    # ---- cauda: cacos grandes em leque, do quadril ao chão, com vãos escuros
    def pano_cacos(x0, x1, y0, y1, z, lista, giro, pivo):
        def fn(f, x, y):
            if x is None or f in ("east", "west"): return None
            return cor_do_caco(lista, x, y, .42)
        c("calca", "cauda", (x0, y0, z), (x1, y1, z + .5), mundo(x0, x1, y0, y1, fn), giro, pivo)

    L = lasca
    # costas, por cima: estreito na cintura
    pano_cacos(-7.5, 7.5, -.4, 13.0, 3.45, [
        L(-2.6, 13.0, -3.9, 6.6, 3.4, "musgo"), L(.2, 13.0, .1, 5.6, 3.6, "vinho", True), L(2.9, 13.0, 4.2, 6.8, 3.4, "anil"),
        L(-4.0, 7.4, -6.0, .2, 3.8, "vinho"), L(-1.4, 5.6, -2.1, -.2, 3.4, "rubi", True), L(1.6, 6.0, 2.4, -.1, 3.6, "musgo"),
        L(4.2, 7.6, 6.4, .4, 3.8, "breu")], [20.8, 0, 0], [0, 13.0, 3.45])
    # costas, por fora e mais baixo: abre para os lados e chega ao chão lá atrás
    pano_cacos(-11.5, 10.5, 0, 8.6, 5.8, [
        L(-4.6, 8.4, -9.8, .8, 4.4, "musgo", True), L(-2.0, 6.0, -4.4, .1, 4.0, "anil"), L(1.8, 6.4, 3.8, .1, 4.0, "vinho"),
        L(4.6, 8.4, 9.2, 1.0, 4.2, "rubi")], [22, 0, 0], [0, 8.0, 5.8])
    # leques dos lados, vistos de frente
    pano_cacos(-12.6, -3.8, .2, 15.4, 3.0, [
        L(-4.6, 15.2, -9.6, 9.4, 3.6, "vinho"), L(-5.0, 12.0, -11.4, 5.4, 4.0, "musgo", True), L(-5.0, 9.4, -9.2, 1.4, 3.8, "anil"),
        L(-7.4, 6.0, -12.4, .8, 3.6, "rubi")], [0, -8, 0], [-4.0, 6, 3.0])
    pano_cacos(3.8, 11.8, .2, 14.2, 3.2, [
        L(4.6, 14.0, 8.8, 8.6, 3.4, "musgo"), L(5.0, 11.0, 10.6, 4.8, 3.8, "vinho", True), L(5.2, 8.4, 8.4, 1.2, 3.6, "breu"),
        L(7.0, 5.0, 11.4, .8, 3.0, "anil")], [0, 8, 0], [4.0, 6, 3.2])
    # paredes de lado: a cauda de perfil
    for s, cores in ((-1, ("vinho", "musgo", "anil", "rubi")), (1, ("musgo", "breu", "vinho", "anil"))):
        lista = [L(3.6, 12.6, 4.8, 5.6, 3.0, cores[0]), L(3.6, 7.0, 5.2, .5, 3.4, cores[1], True), L(5.0, 8.8, 7.8, 2.0, 3.2, cores[2]),
                 L(6.0, 4.0, 9.0, .5, 3.0, cores[3])]

        def fn(f, z, y, lista=lista):
            if z is None or f in ("north", "south"): return None
            return cor_do_caco(lista, z, y, .42)
        x = s * 6.0
        c("calca", "cauda", (x - .25, .3, 2.6), (x + .25, 12.6, 9.0), mundo(0, 0, .3, 12.6, fn, 2.6, 9.0), [0, 0, s * 7], [x, 12.6, 4])
    # fitas compridas de cacos: saem do quadril, descem em curva e arrastam longe no chão
    def fita(cor, sem):
        claro, meio, escuro, _ = map(hexc, VIDRO[cor])

        def t(f, u, v, W, H):
            if f == "down": return hexc(CHUMBO)
            if f == "up": return claro
            k = (v + sem) % 9
            if k == 0: return hexc(CHUMBO)
            if k in (1, 8) and W > 2 and u in (0, W - 1): return None
            if k in (1, 8) or (W > 2 and u in (0, W - 1)): return hexc(CHUMBO)
            return claro if k < 4 else meio if k < 6 else escuro
        return t
    for s in (-1, 1):
        for pts, larg, cores in ((((5.0, 21.0, 3.2), (8.8, 14.6, 3.6), (11.4, 8.0, 4.8), (12.8, 2.6, 6.4), (13.0, 1.2, 8.2)), 1.9, ("musgo", "vinho", "anil", "rubi")),
                                 (((4.6, 13.0, 2.8), (6.8, 6.4, 5.8), (8.4, 1.8, 7.2), (9.4, 1.1, 8.2)), 1.7, ("vinho", "anil", "musgo"))):
            for i, (a, b) in enumerate(zip(pts, pts[1:])):
                d = [q - w for q, w in zip(b, a)]; n = math.sqrt(sum(q * q for q in d))
                a2 = [w - q * .2 / n for w, q in zip(a, d)]; b2 = [w + q * .2 / n for w, q in zip(b, d)]
                vara(A, "calca", "cauda", (s * a2[0], a2[1], a2[2]), (s * b2[0], b2[1], b2[2]), larg, fita(cores[i], i * 3 + (s > 0)), 1.0)
    # cacos grandes caídos na ponta da cauda
    for x, z, a, cor in ((-9.6, 4.6, 25, "musgo"), (-5.6, 6.7, -35, "vinho"), (8.8, 5.0, -20, "anil"), (4.6, 6.9, 30, "musgo")):
        claro, meio, escuro, _ = VIDRO[cor]
        chao = desenho(["    kk    ", "  kkcmkk  ", " kcccmmek ", "kcccmmeek ", " kkcmmkk  ", "   kkk    "], {"k": CHUMBO, "c": claro, "m": meio, "e": escuro})
        c("calca", "cauda", (x - 2.0, .22, z - 1.2), (x + 2.0, .7, z + 1.2), por(liso(CHUMBO), up=chao), [0, a, 0], [x, .4, z])

    # ---- sapatos
    p("bota", "rightLeg", (-4.4, .1, -2.6), (-.18, 5.0, 2.6), couro(PANO, FERRO))
    p("bota", "rightLeg", (-4.55, 4.5, -2.75), (-.14, 5.4, 2.75), ferro)
    p("bota", "rightLeg", (-4.3, 0, -4.0), (-.35, 1.6, -2.45), couro(PANO2))
    descola(A)
