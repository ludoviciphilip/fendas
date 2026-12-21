#!/usr/bin/python3
"""Shadar-kai r2 (missoes, sineiro), r3 (ferreiro) e r4 (mulher de veu), figuras 3, 4 e 5 de
docs/concept/ref_raw/shadar_lineup_1.webp. Geometria e pintura proprias sobre o kit de
build_bb_shadar.py (pintor, cabeca, orelhas, atlas), para manter escala e estilo da raca.
Rodar com /usr/bin/python3. Sobrescreve os tres modelos.

Convencao bbmodel: frente = -Z, +X = direita do personagem (esquerda de quem olha)."""
import math

from PIL import Image, ImageDraw

import build_bb_shadar as B
from build_bb_shadar import (M, P, mul, px, lit, rim, folds, ragged, stripes, band, rivets, diamond,
                             markings, ears, skeleton, chain2, SKIN, SILVER, MARK, BLACK, VIOLET,
                             LEGS, HEAD2, BODY2)

# amostrado do concept e levantado um a dois tons para as costas nao virarem um bloco preto
ROBE = (61, 63, 75); ROBE2 = (79, 82, 96); ROBE3 = (51, 53, 64)
BORDER = (142, 146, 162); EDGE = (108, 113, 130)
BELT = (66, 58, 58); BOOT = (50, 48, 54)
APRON = (68, 57, 51); APRON2 = (88, 75, 66); PANTS = (58, 62, 76); SBOOT = (76, 62, 54)
WOOD = (104, 78, 62); STEEL = (148, 152, 165)


def T():
    """espessura do friso em px."""
    return max(1, int(round(B.DENS * 0.55)))


def border(sides="lrb", color=BORDER, key=True, faces=("north", "south")):
    """friso de prata nas bordas (l/r/t/b na imagem) com dentes de grega na barra."""
    def f(img, glow, face):
        if face not in faces:
            return
        w, h = img.size
        t = T()

        def put(x, y, k):
            if 0 <= x < w and 0 <= y < h and img.getpixel((x, y))[3]:
                px(img, x, y, mul(color, k))
        for i in range(t):
            k = 1.14 - 0.2 * i
            for y in range(h):
                if "l" in sides:
                    put(i, y, k)
                if "r" in sides:
                    put(w - 1 - i, y, k)
            for x in range(w):
                if "t" in sides:
                    put(x, i, k)
                if "b" in sides:
                    put(x, h - 1 - i, k)
        if key and "b" in sides and h > 5 * t:
            for x in range(t * 2, w - t * 2):
                q = ((x - t * 2) // t) % 4
                put(x, h - 1 - (3 if q < 2 else 2) * t, 0.86)
                if q == 0:
                    put(x, h - 1 - 2 * t, 0.86)
    return f


def point(color=BORDER):
    """barra em V (tabardo) com friso."""
    def f(img, glow, face):
        w, h = img.size
        if face == "down":
            img.paste((0, 0, 0, 0), (0, 0, w, h))
            return
        if face not in ("north", "south"):
            return
        t = T()
        depth = max(3, int(w * 0.45))
        for x in range(w):
            d = abs((x + 0.5) / w - 0.5) * 2  # 0 no centro
            end = h - int(round(d * depth))
            for y in range(end, h):
                img.putpixel((x, y), (0, 0, 0, 0))
            for i in range(t):
                px(img, x, end - 1 - i, mul(color, 1.12 - 0.2 * i))
    return f


def sigil(color=BORDER, y_frac=0.6):
    """brasao fino: losango aberto com duas hastes curvas (nao parece letra)."""
    def f(img, glow, face):
        if face not in ("north", "south"):
            return
        w, h = img.size
        cx, cy = (w - 1) / 2, int(h * y_frac)
        r = max(2, w // 5)
        for y in range(h):
            for x in range(w):
                d = abs(x - cx) + abs(y - cy)
                if r - 0.6 <= d <= r + 0.6 or (abs(x - cx) < 1 and r < y - cy < 2 * r):
                    px(img, x, y, color)
        for i in range(r + 1):
            for x in (cx - r - 1 - i * 0.5, cx + r + 1 + i * 0.5):
                px(img, int(round(x)), cy + i, mul(color, 0.85))
    return f


def robe(c=ROBE, *deco, n=1):
    return P("soft", c, pleats(n), *deco, rim(EDGE, top=True, sides=False))


def panel(c=ROBE2, sides="lrb", *deco, key=True):
    return P("cloth", c, *deco, border(sides, key=key))


silver = P("metal", SILVER)


def links(img, glow, face):
    """corrente clara: elos alternados de prata, sem fundo preto (le de longe)."""
    w, h = img.size
    step = max(3, int(round(B.DENS * 1.15)))
    short = min(w, h)
    for i in range(max(w, h)):
        k, j = divmod(i, step)
        for t in range(short):
            c = mul(SILVER, 1.12) if k % 2 == 0 else mul(SILVER, 0.82)
            if k % 2 == 0 and 0 < j < step - 1 and short >= 3 and 0 < t < short - 1:
                c = mul(SILVER, 0.5)
            if j == 0:
                c = mul(SILVER, 0.46)
            x, y = (t, i) if h >= w else (i, t)
            px(img, x, y, c)


chain = P("chain", SILVER, links)


def pleats(n=2):
    """dobras suaves: sulco e crista de 1px, sem listras pretas."""
    def f(img, glow, face):
        if face in ("up", "down"):
            return
        w, h = img.size
        k = max(1, min(n, w // 6))
        for i in range(k):
            x = int((i + 1) * w / (k + 1))
            for y in range(h // 6, h):
                for dx, m_ in ((-1, 0.82), (0, 1.16)):
                    c = img.getpixel((x + dx, y))
                    if c[3]:
                        px(img, x + dx, y, mul(c[:3], m_))
    return f


def bar(m, bone, name, p1, p2, width, z, paint):
    """barra de p1 a p2 no plano XY (cubo vertical girado em Z em torno de p1)."""
    dx, dy = p2[0] - p1[0], p2[1] - p1[1]
    L = math.hypot(dx, dy)
    ang = math.degrees(math.atan2(dx, -dy))
    m.c(bone, name, (p1[0] - width / 2, p1[0] + width / 2), (p1[1] - L, p1[1] + 0.3), z, paint,
        rot=(0, 0, round(ang, 1)), org=(p1[0], p1[1], (z[0] + z[1]) / 2))
skin = P("flat", SKIN)


# ---------------------------------------------------------------- rostos
def face16(draw):
    """pintor de face norte em grade 16x16; draw(r, pt, eye)."""
    def f(img, glow, face):
        if face != "north":
            return
        g = Image.new("RGBA", (16, 16), SKIN + (255,))
        e = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
        d = ImageDraw.Draw(g)

        def r(x0, y0, x1, y1, c):
            d.rectangle([x0, y0, x1, y1], fill=tuple(c) + (255,))

        def pt(c, *pts):
            for x, y in pts:
                g.putpixel((x, y), tuple(c) + (255,))

        def eye(x, y, c):
            g.putpixel((x, y), tuple(c) + (255,))
            e.putpixel((x, y), tuple(c) + (255,))
        r(0, 0, 15, 0, mul(SKIN, 1.16)); r(0, 15, 15, 15, mul(SKIN, 0.68))
        r(0, 1, 0, 14, mul(SKIN, 0.82)); r(15, 1, 15, 14, mul(SKIN, 0.72))
        draw(r, pt, eye)
        img.paste(g.resize(img.size, Image.NEAREST))
        glow.paste(e.resize(img.size, Image.NEAREST))
    return f


def eyes(r, eye):
    r(2, 7, 6, 8, BLACK); r(9, 7, 13, 8, BLACK)
    for x0 in (3, 10):
        for x in range(x0, x0 + 3):
            for y in (7, 8):
                eye(x, y, VIOLET)
        eye(x0 + 1, 7, (236, 204, 255))


def nose(r):
    r(7, 8, 7, 10, mul(SKIN, 1.13)); r(8, 9, 8, 10, mul(SKIN, 0.76)); r(7, 11, 8, 11, mul(SKIN, 0.68))


def face_herald(r, pt, eye):
    r(1, 12, 2, 14, mul(SKIN, 0.86)); r(13, 12, 14, 14, mul(SKIN, 0.86))
    # marcas em esquadro nas temporas, como no concept
    for s in (lambda x: x, lambda x: 15 - x):
        pt(MARK, *[(s(x), y) for x, y in ((2, 1), (3, 1), (4, 1), (2, 2), (2, 3), (3, 3), (4, 3), (4, 4),
                                          (3, 9), (3, 10), (3, 11), (2, 11), (3, 12), (3, 13))])
    r(6, 1, 9, 1, mul(SKIN, 0.8)); r(7, 3, 8, 3, mul(SKIN, 0.78)); r(6, 4, 9, 4, mul(SKIN, 1.1))
    r(2, 5, 5, 5, BLACK); r(10, 5, 13, 5, BLACK); r(5, 6, 6, 6, BLACK); r(9, 6, 10, 6, BLACK)
    eyes(r, eye)
    nose(r)
    r(5, 13, 10, 13, BLACK); r(6, 14, 9, 14, mul(SKIN, 1.1))


def face_smith(r, pt, eye):
    r(1, 11, 2, 14, mul(SKIN, 0.8)); r(13, 11, 14, 14, mul(SKIN, 0.8))
    pt(MARK, (3, 0), (3, 1), (3, 2), (4, 2), (5, 2), (5, 3), (11, 1), (12, 1), (12, 2), (12, 3), (11, 3),
       (2, 10), (3, 10), (3, 11), (3, 12), (4, 12), (12, 11), (12, 12), (11, 12), (11, 13))
    # sobrancelhas grossas em V
    r(1, 4, 4, 5, BLACK); r(4, 5, 6, 6, BLACK); r(11, 4, 14, 5, BLACK); r(9, 5, 11, 6, BLACK)
    r(7, 5, 8, 5, mul(SKIN, 0.72))
    eyes(r, eye)
    nose(r)
    r(5, 13, 10, 13, BLACK); pt(BLACK, (4, 14), (11, 14)); r(6, 15, 9, 15, mul(SKIN, 0.95))
    r(6, 14, 9, 14, mul(SKIN, 1.08))


def skull(m, y, draw, paint=None):
    m.c("body", "neck", (-2.2, 2.2), (y - 1.6, y + 0.3), (-1.8, 2.0), P("flat", mul(SKIN, 0.8)))
    side = paint or P("flat", SKIN, markings(seed=4))
    m.c("head", "skull", (-4.5, 4.5), (y, y + 9), (-4.0, 4.0), side, faces={"north": P("flat", SKIN, face16(draw))})


def arm(side):
    bone = "rightArm" if side > 0 else "leftArm"
    sx = lambda a, b: (a, b) if side > 0 else (-b, -a)
    return bone, sx, ("_r" if side > 0 else "_l")


# ---------------------------------------------------------------- r2 missoes (sineiro)
def build_r2():
    m = M("shadar_r2")
    skeleton(m, 29, 29.5, 13, 6.4, 2.6)
    m.g("mantle", (0, 28.6, 3.0))
    m.g("cloak", (0, 17.4, 3.0))
    m.g("chains", (0, 24.0, -4.2))
    m.g("lantern", (10.6, 20.2, -6.2), "rightArm")
    skull(m, 29.5, face_herald)
    ears(m, 29.5, short=True)

    # tunica e gola alta
    m.c("body", "chest", (-5.0, 5.0), (20.0, 29.0), (-2.9, 2.9), robe())
    m.c("body", "waist", (-4.6, 4.6), (16.0, 20.4), (-2.7, 2.7), robe(ROBE3))
    m.c("body", "yoke", (-5.7, 5.7), (26.8, 29.4), (-3.25, 3.3), P("cloth", ROBE2, border("b", key=False, faces=("north", "south", "east", "west"))))
    m.pair(BODY2, "collar", (1.7, 3.5), (28.6, 30.8), (-3.1, 2.9), panel(ROBE2, "tl", key=False))
    m.c("body", "collarBack", (-2.6, 2.6), (28.8, 31.0), (2.0, 3.2), panel(ROBE2, "t", key=False))
    # estolas com friso descendo do ombro ate o cinto
    m.pair(BODY2, "stole", (1.5, 3.7), (18.8, 28.8), (-3.6, -2.8), panel(ROBE2, "lr"))
    m.c("body", "innerFront", (-1.5, 1.5), (19.0, 28.0), (-3.2, -2.8), P("cloth", ROBE3))
    # cinto com fivela quadrada
    m.c("body", "belt", (-5.0, 5.0), (17.2, 19.4), (-3.75, 3.3), P("leather", BELT, rim(EDGE, top=True, sides=False)))
    m.c("body", "buckle", (-1.5, 1.5), (16.9, 19.7), (-4.3, -3.6), P("metal", SILVER, border("lrtb", SILVER, False), band(BLACK, 0.42, 2, ("north",))))
    # saia: nucleo, paineis laterais com grega, tabardo em ponta
    m.c("body", "hips", (-4.7, 4.7), (10.0, 17.4), (-2.6, 2.7), robe(ROBE3))
    m.c("body", "skirtLow", (-5.2, 5.2), (1.6, 10.4), (-2.3, 2.4), P("soft", ROBE3, pleats(2), border("b", EDGE, False, ("north", "south", "east", "west"))))
    m.pair(BODY2, "robeFront", (2.0, 4.6), (3.2, 17.4), (-3.45, -2.3), panel(ROBE, "lrb"))
    m.pair(BODY2, "robeOuter", (4.3, 6.2), (2.2, 17.2), (-3.0, 0.2), P("cloth", ROBE2, border("lb", faces=("north", "east", "west", "south")), pleats(1)))
    m.pair(BODY2, "robeSideBack", (4.5, 6.4), (2.6, 17.0), (-0.2, 2.9), P("cloth", ROBE, pleats(1), border("b", faces=("east", "west", "south"))))
    m.c("body", "tabard", (-2.0, 2.0), (6.6, 17.4), (-3.85, -3.1), P("cloth", ROBE2, border("lr"), point()))
    m.c("body", "tabardUnder", (-2.4, 2.4), (3.4, 12.0), (-3.05, -2.3), P("cloth", ROBE3, border("lrb", EDGE)))
    # costas: peitilho do manto, faixa central e barra
    m.c("mantle", "capeUpper", (-5.6, 5.6), (21.6, 29.0), (2.9, 3.9), P("cloth", ROBE2, pleats(2), border("lrb", faces=("south",)), rim(EDGE, top=True)))
    m.c("mantle", "capeTip", (-2.6, 2.6), (18.8, 22.2), (3.0, 3.8), P("cloth", ROBE2, point()))
    m.c("mantle", "hoodFold", (-3.6, 3.6), (25.6, 28.6), (3.6, 4.7), P("cloth", (82, 86, 100), border("b", key=False), rim(EDGE, top=True)))
    m.c("mantle", "backSigil", (-2.0, 2.0), (22.4, 25.4), (3.6, 4.15), P("cloth", ROBE, sigil(SILVER, 0.34)))
    m.c("cloak", "backSkirt", (-4.6, 4.6), (2.4, 17.2), (2.5, 3.4), P("cloth", ROBE, pleats(2), border("lrb", faces=("south",)), rim(EDGE, sides=False)))
    m.c("cloak", "backStripe", (-1.4, 1.4), (5.0, 17.0), (3.2, 3.95), panel((82, 86, 100), "lr"))
    m.c("cloak", "backKnot", (-2.0, 2.0), (15.6, 17.8), (3.3, 4.2), P("leather", BELT, rivets()))
    # colar de corrente em U + placa
    for side, t in ((1, "_r"), (-1, "_l")):
        bar(m, "body", "neckChainHi" + t, (4.6 * side, 29.3), (3.6 * side, 25.4), 1.35, (-4.25, -3.4), chain)
        bar(m, "body", "neckChain" + t, (3.7 * side, 25.7), (1.5 * side, 22.9), 1.35, (-4.35, -3.5), chain)
    m.c("body", "neckChainLow", (-1.8, 1.8), (22.2, 23.5), (-4.45, -3.55), chain)
    m.pair(BODY2, "chainStud", (3.7, 5.5), (28.4, 30.0), (-4.45, -3.2), P("metal", SILVER, diamond()))
    m.c("chains", "pendantLink", (-0.55, 0.55), (20.8, 22.6), (-4.4, -3.6), chain)
    m.c("chains", "pendant", (-1.3, 1.3), (17.9, 21.2), (-4.95, -4.3), P("metal", mul(SILVER, 0.95), border("lrtb", (196, 200, 212), False), sigil((62, 64, 78), 0.42)))

    # bracos: ombreira de pano com grega, manga
    for side in (1, -1):
        bone, sx, t = arm(side)
        m.c(bone, "capelet" + t, sx(4.9, 9.4), (25.0, 29.6), (-2.7, 2.7), P("cloth", ROBE2, border("b", faces=("north", "south", "east", "west")), rim(EDGE, top=True, sides=False)))
        m.c(bone, "capTop" + t, sx(5.0, 8.6), (29.2, 30.2), (-2.3, 2.3), P("cloth", ROBE2, rim(EDGE, top=True)))
        m.c(bone, "upper" + t, sx(5.5, 9.3), (21.2, 25.6), (-1.95, 1.85), robe(ROBE2))
        m.c(bone, "armBand" + t, sx(5.35, 9.45), (21.8, 23.2), (-2.1, 2.0), P("leather", ROBE2, border("tb", key=False, faces=("north", "south", "east", "west"))))
    # direito (+x): antebraco a frente segurando o sino
    r2rot = dict(rot=(74, 0, 24), org=(7.4, 22.4, 0))
    m.c("rightArm", "forearm_r", (5.3, 9.3), (15.0, 22.6), (-2.0, 2.0), robe(ROBE2), **r2rot)
    m.c("rightArm", "cuff_r", (5.05, 9.55), (15.4, 17.6), (-2.25, 2.25), P("cloth", (96, 100, 116), border("tb", key=False, faces=("north", "south", "east", "west"))), **r2rot)
    m.c("rightArm", "hand_r", (8.9, 12.3), (19.2, 22.2), (-7.8, -4.8), P("flat", mul(SKIN, 1.1), stripes(mul(SKIN, 0.66), 4, ("north",)), rim(mul(SKIN, 0.6))))
    m.c("rightArm", "thumb_r", (8.2, 9.2), (19.6, 21.4), (-7.4, -5.4), P("flat", SKIN))
    # esquerdo: braco solto
    m.c("leftArm", "forearm_l", (-10.0, -6.4), (15.8, 22.0), (-2.4, 1.2), robe(ROBE2))
    m.c("leftArm", "cuff_l", (-10.25, -6.15), (15.4, 17.4), (-2.65, 1.45), P("cloth", (96, 100, 116), border("tb", key=False, faces=("north", "south", "east", "west"))))
    m.c("leftArm", "hand_l", (-9.8, -6.6), (12.2, 15.6), (-2.3, 1.0), P("flat", mul(SKIN, 1.1), band(mul(SKIN, 0.7), 0.5, 1)))

    # sino de prata em corrente
    cx, cz = 10.6, -6.2

    def bell(name, hw, y0, y1, paint):
        m.c("lantern", name, (cx - hw, cx + hw), (y0, y1), (cz - hw, cz + hw), paint)
    m.c("lantern", "bellChain", (cx - 0.65, cx + 0.65), (13.6, 19.8), (cz - 0.55, cz + 0.55), chain)
    all4 = ("north", "south", "east", "west")
    bell("bellLoop", 0.95, 13.2, 14.4, P("metal", mul(SILVER, 0.86)))
    bell("bellCrown", 1.55, 12.2, 13.4, P("metal", SILVER, rim((214, 218, 230), top=True)))
    bell("bellBody", 2.0, 9.2, 12.4, P("metal", mul(SILVER, 1.04), band((84, 86, 100), 0.2, 2, all4), sigil((92, 94, 110), 0.55)))
    bell("bellFlare", 2.45, 7.9, 9.4, P("metal", SILVER, border("t", (214, 218, 230), False, all4)))
    bell("bellLip", 2.85, 7.0, 8.1, P("metal", mul(SILVER, 1.14), border("b", (104, 107, 122), False, all4)))
    bell("clapper", 0.8, 5.9, 7.2, P("metal", mul(SILVER, 0.62)))

    # pernas e sapatos
    m.pair(LEGS, "leg", (0.6, 4.4), (2.0, 13.0), (-1.9, 1.9), P("cloth", ROBE3))
    m.pair(LEGS, "boot", (0.5, 5.0), (0.0, 2.6), (-3.0, 2.4), P("leather", BOOT, rim(EDGE, top=True, sides=False)))
    m.pair(LEGS, "toe", (0.8, 4.7), (0.0, 1.6), (-4.1, -2.9), P("leather", mul(BOOT, 1.15)))
    return m


# ---------------------------------------------------------------- r3 morador (ferreiro)
def tattoo(seed, faces=("north", "south", "east", "west"), sun=False):
    """veios angulares com nos quadrados; no ombro, um sol (anel de raios). Nada que pareca letra."""
    def f(img, glow, face):
        if face not in faces:
            return
        w, h = img.size
        col, dim = mul(MARK, 1.02), mul(MARK, 0.84)
        rnd = B.random.Random(seed * 29 + faces.index(face) * 7 + w)

        def put(x, y, c=col):
            if 1 <= x < w - 1 and 1 <= y < h - 1:
                px(img, x, y, c)
        if sun and w >= 9 and h >= 9:
            cx, cy = w // 2, h // 2
            r = min(w, h) // 2 - 3
            for y in range(h):
                for x in range(w):
                    d = math.hypot(x - cx, y - cy)
                    if abs(d - r) < 0.6 or d < 0.8:
                        put(x, y)
            for k in range(8):
                a = k * math.pi / 4
                for d in (r + 1.5, r + 2.4):
                    put(int(round(cx + d * math.cos(a))), int(round(cy + d * math.sin(a))), dim)
            return
        x = rnd.choice((w // 3, 2 * w // 3))
        y = 1
        step = 1 if x < w / 2 else -1
        while y < h - 2:
            for _ in range(rnd.randint(3, 5)):
                put(x, y); y += 1
            for _ in range(rnd.randint(2, 3)):
                put(x, y); x += step
            for dx, dy in ((0, 0), (1, 0), (0, 1), (1, 1)):
                put(x + step * dx, y + dy, dim)
            x -= step * rnd.randint(1, 2)
            y += 2
            step = -step
    return f


def worn(seed, color=APRON):
    """couro gasto: manchas claras nas bordas e arranhoes."""
    def f(img, glow, face):
        if face in ("down",):
            return
        rnd = B.random.Random(seed * 101 + img.width * 3 + img.height + len(face))
        w, h = img.size
        for _ in range(max(1, w * h // 90)):
            x, y = rnd.randrange(w), rnd.randrange(h)
            k = rnd.choice((0.7, 1.28, 1.5))
            for dx in range(rnd.randint(2, 4)):
                for dy in range(rnd.randint(1, 2)):
                    if x + dx < w and y + dy < h and img.getpixel((x + dx, y + dy))[3]:
                        px(img, x + dx, y + dy, mul(color, k))
    return f


def build_r3():
    m = M("shadar_r3")
    skeleton(m, 29, 29.5, 13, 6.8, 2.8)
    m.g("chains", (3.0, 18.6, -4.6))
    skull(m, 29.5, face_smith)
    ears(m, 29.5)

    bare = P("flat", SKIN, rim(mul(SKIN, 1.18), top=True, sides=False))
    # tronco nu: peitoral, costas, abdomen
    m.c("body", "chest", (-5.6, 5.6), (21.6, 28.8), (-2.9, 2.9), P("flat", SKIN, tattoo(1, ("south",))))
    m.pair(BODY2, "pec", (0.2, 5.2), (23.6, 27.6), (-3.35, -2.6), P("flat", mul(SKIN, 1.05), band(mul(SKIN, 0.68), 0.86, 2, ("north",))))
    m.pair(BODY2, "trap", (1.8, 5.0), (28.4, 29.9), (-2.2, 2.4), P("flat", mul(SKIN, 1.06)))
    m.pair(BODY2, "scapula", (0.6, 4.8), (23.0, 27.8), (2.6, 3.4), P("flat", mul(SKIN, 1.08), band(mul(SKIN, 0.7), 0.82, 2, ("south",)), tattoo(3, ("south",))))
    m.c("body", "abdomen", (-4.8, 4.8), (16.6, 22.0), (-2.6, 2.6), P("flat", mul(SKIN, 0.9), band(mul(SKIN, 0.66), 0.4, 1)))
    # calca e cinto
    m.c("body", "hips", (-5.0, 5.0), (12.0, 17.0), (-2.6, 2.7), P("cloth", PANTS))
    m.c("body", "waistband", (-5.2, 5.2), (16.0, 18.2), (-2.85, 3.0), P("leather", APRON, rivets(), rim(mul(APRON2, 1.3), top=True, sides=False)))
    m.pair(BODY2, "seatPocket", (0.8, 4.4), (12.6, 15.8), (2.5, 3.2), P("cloth", mul(PANTS, 1.16), band(mul(PANTS, 1.5), 0.08, 1, ("south",))))
    # avental: peitilho, saia em tres panos, bolso, alcas
    lea = lambda sd, c=APRON, *d: P("leather", c, worn(sd, c), *d, rim(mul(c, 1.45), top=True))
    m.c("body", "bib", (-3.5, 3.5), (18.6, 27.4), (-3.95, -3.1), lea(1))
    m.c("body", "bibHem", (-3.7, 3.7), (26.8, 27.8), (-4.1, -3.2), P("leather", APRON2, stripes(mul(APRON2, 1.4), 5, ("north",))))
    m.c("body", "pocket", (-2.6, 2.6), (21.2, 25.0), (-4.45, -3.8), lea(2, APRON2, band(BLACK, 0.12, 1, ("north",))))
    m.c("body", "apronWaist", (-4.9, 4.9), (15.0, 19.0), (-3.65, -2.7), lea(3))
    m.c("body", "apronSkirt", (-5.3, 5.3), (9.6, 15.4), (-3.85, -2.9), lea(4))
    m.c("body", "apronLow", (-5.0, 5.0), (6.0, 10.0), (-3.7, -2.9), P("leather", mul(APRON, 0.92), worn(5), ragged(0.18, 9), rim(mul(APRON, 1.6), sides=True)))
    m.c("body", "apronPatch", (0.6, 3.8), (8.2, 12.6), (-4.15, -3.7), lea(6, mul(APRON2, 0.95)))
    for side, t in ((1, "_r"), (-1, "_l")):
        sx = (lambda a, b: (a, b)) if side > 0 else (lambda a, b: (-b, -a))
        strap = P("leather", APRON2, rim(mul(APRON2, 1.4), top=True))
        m.c("body", "strapFront" + t, sx(2.3, 3.9), (26.6, 29.4), (-3.85, -2.8), strap)
        m.c("body", "strapTop" + t, sx(2.4, 3.8), (28.9, 30.1), (-3.5, 3.0), strap)
        m.c("body", "strapStud" + t, sx(2.5, 3.7), (26.4, 27.6), (-4.35, -3.8), P("metal", SILVER, diamond()))
    # alcas cruzadas nas costas
    for s_, nm, z in ((1, "crossA", 3.35), (-1, "crossB", 3.5)):
        m.c("body", nm, (-0.75, 0.75), (17.6, 30.0), (z, z + 0.4), P("leather", APRON2, rim(mul(APRON2, 1.4), top=True)), rot=(0, 0, 27 * s_), org=(0, 23.8, z))
    m.c("body", "crossBuckle", (-1.3, 1.3), (22.6, 25.0), (3.6, 4.3), P("metal", SILVER, diamond()))
    m.c("body", "apronTie", (-2.0, 2.0), (15.8, 18.0), (2.8, 3.6), lea(7, APRON2))
    m.pair(BODY2, "apronTail", (0.5, 1.6), (12.0, 16.4), (3.1, 3.7), P("leather", APRON2, rim(mul(APRON2, 1.4))), rot=(0, 0, 12), org=(1.0, 16.4, 3.4))
    # correntes enroladas na cintura (tres voltas)
    for i, (y, ang, hw) in enumerate(((19.3, -7, 5.5), (17.4, 6, 5.6), (15.5, -5, 5.55))):
        o = (0, y + 0.6, 0)
        m.c("body", f"wrapF{i}", (-hw, hw), (y, y + 1.25), (-4.7 + i * 0.04, -3.9), chain, rot=(0, 0, ang), org=(0, y + 0.6, -4.3))
        m.c("body", f"wrapB{i}", (-hw, hw), (y, y + 1.25), (2.9, 3.75 - i * 0.04), chain)
        m.pair(BODY2, f"wrapS{i}", (4.7, 5.6), (y, y + 1.25), (-4.2, 3.2), chain)
    m.c("chains", "chainEnd", (2.6, 3.8), (13.0, 16.4), (-4.75, -4.1), chain)

    # bracos musculosos com tatuagens
    for side in (1, -1):
        bone, sx, t = arm(side)
        k = 0 if side > 0 else 1
        m.c(bone, "shoulder" + t, sx(5.3, 10.2), (24.8, 29.4), (-2.5, 2.5), P("flat", mul(SKIN, 1.04), tattoo(k, sun=True), rim(mul(SKIN, 1.2), top=True)))
        m.c(bone, "upper" + t, sx(5.8, 9.8), (21.4, 25.2), (-2.1, 2.1), P("flat", SKIN, tattoo(k + 1)))
        m.c(bone, "elbow" + t, sx(6.1, 9.7), (20.2, 21.8), (-1.9, 1.9), P("flat", mul(SKIN, 0.82)))
        m.c(bone, "forearm" + t, sx(6.0, 10.2), (15.0, 20.6), (-2.25, 2.0), P("flat", SKIN, tattoo(k + 2), rim(mul(SKIN, 0.75), sides=False)))
        m.c(bone, "wrist" + t, sx(6.4, 9.8), (14.0, 15.4), (-1.85, 1.7), P("flat", mul(SKIN, 0.78)))
        m.c(bone, "fist" + t, sx(6.2, 10.0), (11.0, 14.4), (-2.4, 1.6), P("flat", SKIN, stripes(mul(SKIN, 0.64), 4, ("north",))))

    # marreta na mao direita: cabo inclinado, cabeca grande para dentro e para a frente
    o = (8.1, 12.6, -2.9)
    rot = (0, 0, -68)  # ponta de baixo vai para o centro
    wood = P("leather", WOOD, stripes(mul(WOOD, 0.7), 6))
    m.c("rightArm", "hammerHaft", (7.45, 8.75), (6.2, 17.4), (-3.55, -2.25), wood, rot=rot, org=o)
    m.c("rightArm", "hammerButt", (7.25, 8.95), (17.0, 18.2), (-3.75, -2.05), P("metal", mul(STEEL, 0.8)), rot=rot, org=o)
    m.c("rightArm", "hammerHead", (5.5, 10.7), (3.4, 7.2), (-5.0, -1.2), P("metal", STEEL, rim((198, 202, 214), top=True)), rot=rot, org=o)
    m.c("rightArm", "hammerCollar", (7.0, 9.2), (7.0, 8.0), (-3.9, -1.9), P("metal", mul(STEEL, 0.66)), rot=rot, org=o)
    m.c("rightArm", "hammerFace", (5.2, 5.7), (3.6, 7.0), (-4.8, -1.4), P("metal", mul(STEEL, 1.18)), rot=rot, org=o)
    m.c("rightArm", "hammerEye", (7.3, 8.9), (4.5, 6.1), (-5.35, -4.9), P("leather", WOOD, border("lrtb", (58, 46, 40), False, ("north",))), rot=rot, org=o)
    # tenaz na mao esquerda: cabos para cima/fora, pino, mandibulas abertas na frente do avental
    iron = P("metal", mul(STEEL, 0.8), rim((188, 192, 206), top=True))
    pivot = (-6.0, 10.6)
    bar(m, "leftArm", "tongHandleA", (-11.4, 15.2), pivot, 0.9, (-4.9, -4.1), iron)
    bar(m, "leftArm", "tongHandleB", (-11.6, 12.0), pivot, 0.9, (-4.6, -3.0), iron)
    bar(m, "leftArm", "tongNeckA", pivot, (-4.2, 11.0), 1.0, (-4.85, -4.15), iron)
    bar(m, "leftArm", "tongNeckB", pivot, (-4.8, 8.0), 1.0, (-4.75, -4.05), iron)
    bar(m, "leftArm", "tongJawA", (-4.2, 11.0), (-2.2, 9.6), 1.0, (-4.85, -4.15), iron)
    bar(m, "leftArm", "tongJawB", (-4.8, 8.0), (-2.4, 8.2), 1.0, (-4.75, -4.05), iron)
    m.c("leftArm", "tongRivet", (pivot[0] - 0.85, pivot[0] + 0.85), (pivot[1] - 0.85, pivot[1] + 0.85), (-5.2, -4.4), P("metal", mul(STEEL, 0.6), diamond()))

    # dedos fechados sobre os cabos
    for side, t in ((1, "_r"), (-1, "_l")):
        fx = (6.6, 9.4) if side > 0 else (-9.6, -6.8)
        m.c("rightArm" if side > 0 else "leftArm", "grip" + t, fx, (11.6, 13.8), (-5.2, -2.2), P("flat", mul(SKIN, 1.04), stripes(mul(SKIN, 0.62), 3, ("north",)), rim(mul(SKIN, 0.6))))

    # pernas e botas pesadas
    m.pair(LEGS, "leg", (0.7, 4.9), (4.6, 13.0), (-2.1, 2.1), P("cloth", PANTS, pleats(1)))
    m.pair(LEGS, "pantCuff", (0.55, 5.1), (5.2, 6.8), (-2.35, 2.35), P("cloth", mul(PANTS, 1.14)))
    m.pair(LEGS, "bootShaft", (0.6, 5.05), (2.4, 5.6), (-2.3, 2.3), P("leather", SBOOT, worn(11, SBOOT), rim(mul(SBOOT, 1.4), top=True)))
    m.pair(LEGS, "boot", (0.45, 5.4), (0.0, 3.0), (-3.2, 2.5), P("leather", mul(SBOOT, 0.95), worn(12, SBOOT), rim(mul(SBOOT, 1.4), top=True, sides=False)))
    m.pair(LEGS, "sole", (0.3, 5.55), (0.0, 0.8), (-3.5, 2.65), P("leather", mul(SBOOT, 0.55)))
    return m


# ---------------------------------------------------------------- r4 morador (mulher de veu)
VEIL = (68, 72, 87)


def sheer(img, glow, face):
    """pano fino (opaco): dobras que abrem para baixo e barra que clareia, como se passasse luz."""
    if face in ("up", "down"):
        return
    w, h = img.size
    n = max(1, w // 7)
    for y in range(h):
        t = y / max(1, h - 1)
        light = 1.0 + max(0.0, t - 0.55) * 1.3
        for x in range(w):
            c = img.getpixel((x, y))
            if not c[3]:
                continue
            k = light
            for i in range(n):
                fx = (i + 0.5) * w / n + ((i + 0.5) / n - 0.5) * 3 * t
                d = x - int(round(fx))
                if y > h // 6 and d in (0, 1):
                    k *= 0.8 if d == 0 else 1.14
            px(img, x, y, mul(c[:3], k))


def veil_face(img, glow, face):
    """veu sobre o rosto: rosto esfumado por tras do pano, olhos acesos e dobras."""
    if face != "north":
        return
    w, h = 18, 22
    g = Image.new("RGBA", (w, h), VEIL + (255,))
    e = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    for x in range(w):
        for y in range(h):
            f = (1.0, 1.0, 0.86, 1.0, 1.12, 1.0)[x % 6] * (1.0 + max(0, y - 13) * 0.09)
            c = VEIL
            if 3 <= x <= 14 and 4 <= y <= 15:  # rosto visto atraves do pano
                c = (94, 98, 115)
                if y in (4, 15) or x in (3, 14):
                    c = (82, 86, 102)
            if x in (8, 9) and 10 <= y <= 12:
                c = (110, 114, 130)
            if 7 <= x <= 10 and y == 14:
                c = (50, 52, 64)
            g.putpixel((x, y), mul(c, f) + (255,))
    for x0 in (4, 11):
        for x in range(x0 - 1, x0 + 4):
            for y in range(7, 11):
                g.putpixel((x, y), (38, 34, 52, 255))
        for x in range(x0, x0 + 3):
            for y in (8, 9):
                c = (232, 200, 255) if (x == x0 + 1 and y == 8) else VIOLET
                g.putpixel((x, y), c + (255,))
                e.putpixel((x, y), c + (255,))
    for x in range(w):  # barra do veu: um unico fio na borda
        g.putpixel((x, h - 1), BORDER + (255,))
    img.paste(g.resize(img.size, Image.NEAREST))
    glow.paste(e.resize(img.size, Image.NEAREST))


def diadem(img, glow, face):
    """filete de prata com pontas triangulares (diadema do veu)."""
    if face == "down":
        return
    w, h = img.size
    for y in range(h):
        for x in range(w):
            px(img, x, y, mul(VEIL, 0.86))
    for x in range(w):
        px(img, x, 0, mul(SILVER, 1.1))
        k = abs((x % 6) - 2.5)
        for y in range(1, max(2, h - int(k * 2.2))):
            px(img, x, y, mul(SILVER, 1.1 - 0.12 * y) if k < 2 else mul(SILVER, 0.8))


def build_r4():
    m = M("shadar_r4")
    hy = 28.5
    skeleton(m, 28, hy, 12.5, 5.6, 2.2)
    m.g("veil", (0, hy + 9, 0), "head")
    m.g("cloak", (0, 27.4, 3.0))
    m.g("chains", (0, 18.0, -4.3))
    all4 = ("north", "south", "east", "west")

    def face_r4(r, pt, eye):
        eyes(r, eye)
        nose(r)
        r(6, 13, 9, 13, BLACK)
    skull(m, hy, face_r4)
    ears(m, hy, short=True)
    # veu: coroa, frente, laterais, cauda nas costas
    vp = lambda *d: P("cloth", VEIL, *d, rim(EDGE, top=True, sides=False))
    m.c("veil", "veilFront", (-4.55, 4.55), (hy - 2.2, hy + 8.2), (-4.75, -4.2), P("flat", VEIL, veil_face))
    m.c("veil", "veilTop", (-4.85, 4.85), (hy + 8.6, hy + 10.0), (-4.9, 4.6), vp(folds(2)))
    m.c("veil", "veilCrown", (-3.8, 3.8), (hy + 9.8, hy + 10.8), (-3.8, 3.8), P("cloth", mul(VEIL, 1.08), rim(EDGE, top=True)))
    m.c("veil", "diadem", (-4.95, 4.95), (hy + 7.3, hy + 8.7), (-5.15, -4.55), P("metal", SILVER, diadem))
    m.pair(HEAD2, "diademDrop", (3.5, 4.5), (hy + 5.8, hy + 7.4), (-5.05, -4.6), P("metal", SILVER, diamond()))
    m.c("veil", "diademGem", (-0.65, 0.65), (hy + 6.3, hy + 7.4), (-5.2, -4.7), P("metal", SILVER, diamond()))
    m.pair(HEAD2, "veilEdge", (4.3, 4.95), (hy - 2.0, hy + 8.8), (-4.9, -3.4), P("cloth", VEIL, sheer, border("b", key=False, faces=all4)))
    m.pair(HEAD2, "veilSide", (4.35, 4.9), (hy + 6.6, hy + 8.8), (-3.6, 4.5), vp(sheer))
    m.pair(HEAD2, "veilSideRear", (4.35, 4.95), (hy - 2.4, hy + 6.8), (1.0, 4.6), P("cloth", VEIL, sheer, border("b", key=False, faces=all4)))
    m.c("veil", "veilBack", (-4.6, 4.6), (hy - 1.0, hy + 9.0), (3.9, 5.1), P("cloth", mul(VEIL, 1.06), sheer))
    m.c("veil", "veilTail", (-3.8, 3.8), (hy - 6.0, hy + 0.0), (4.4, 5.3), P("cloth", mul(VEIL, 1.14), sheer, border("b", key=False, faces=("south",))))
    m.c("veil", "veilTailTip", (-2.2, 2.2), (hy - 8.6, hy - 5.6), (4.5, 5.2), P("cloth", mul(VEIL, 1.14), point()))
    m.c("veil", "veilBand", (-4.75, 4.75), (hy + 6.4, hy + 7.6), (4.8, 5.35), P("metal", SILVER, diadem))

    # corpete e capelet: friso de prata so na borda de baixo
    m.c("body", "chest", (-4.3, 4.3), (19.6, 27.6), (-2.6, 2.6), robe())
    m.c("body", "waist", (-3.8, 3.8), (16.0, 20.0), (-2.4, 2.4), robe(ROBE3))
    cape = lambda *d: P("cloth", ROBE2, *d, border("b", key=False, faces=all4))
    m.c("body", "capeBack", (-6.8, 6.8), (22.6, 28.0), (0.4, 3.8), cape(folds(2)))
    m.pair(BODY2, "capeShoulder", (2.6, 7.0), (25.0, 28.4), (-3.3, 0.6), cape())
    m.pair(BODY2, "capeDrop", (4.8, 8.2), (23.0, 26.0), (-3.2, 3.5), P("cloth", ROBE2, rim(EDGE, top=True, sides=False)), rot=(0, 0, 18), org=(5.0, 26.2, 0))
    m.pair(BODY2, "lapel", (1.3, 3.0), (19.4, 25.6), (-3.05, -2.4), P("cloth", ROBE2))
    m.c("body", "collar", (-2.9, 2.9), (26.8, 28.8), (-3.1, 2.8), P("cloth", ROBE3, rim(EDGE, top=True, sides=False)))
    # corrente em V e pingente em cruz
    for side, t in ((1, "_r"), (-1, "_l")):
        bar(m, "body", "vChain" + t, (3.8 * side, 26.8), (0.4 * side, 23.6), 1.2, (-3.9, -3.2), chain)
    m.pair(BODY2, "vClasp", (2.9, 4.5), (25.9, 27.7), (-4.05, -3.2), P("metal", SILVER, diamond()))
    m.c("body", "vDrop", (-0.65, 0.65), (20.0, 23.9), (-3.95, -3.3), chain)
    m.c("body", "vCross", (-1.7, 1.7), (21.6, 22.8), (-4.15, -3.6), P("metal", mul(SILVER, 1.08)))
    # cinto
    m.c("body", "sash", (-4.2, 4.2), (17.0, 19.2), (-3.0, 2.9), P("leather", ROBE2, rim(EDGE, top=True, sides=False)))
    # saia evase em tres alturas + tabardo
    m.c("body", "skirtTop", (-4.6, 4.6), (12.0, 17.4), (-2.7, 2.8), robe(ROBE, n=2))
    m.c("body", "skirtMid", (-5.6, 5.6), (7.6, 12.4), (-2.95, 3.05), robe(ROBE, n=2))
    m.c("body", "skirtLow", (-6.8, 6.8), (3.6, 8.0), (-3.2, 3.3), robe(ROBE, n=3))
    m.c("body", "skirtHem", (-8.0, 8.0), (0.5, 4.0), (-3.45, 3.6), P("soft", ROBE, pleats(3), border("b", EDGE, False, all4)))
    m.pair(BODY2, "skirtFold", (3.6, 5.2), (0.7, 8.6), (-3.9, -3.0), P("soft", ROBE2, border("b", EDGE, False)))
    m.c("body", "tabardHi", (-2.1, 2.1), (11.2, 17.4), (-3.55, -2.9), P("cloth", ROBE2, border("lr", EDGE, False)))
    m.c("body", "tabardLow", (-2.3, 2.3), (3.4, 11.4), (-4.0, -3.35), P("cloth", ROBE2, border("lr", EDGE, False), point()))
    m.c("chains", "beltChain", (-0.6, 0.6), (11.4, 17.6), (-4.35, -3.8), chain)
    m.c("chains", "beltCharm", (-1.0, 1.0), (10.0, 11.8), (-4.5, -3.8), P("metal", SILVER, diamond()))
    # manto longo nas costas
    m.c("cloak", "cloakUpper", (-5.6, 5.6), (14.0, 26.0), (3.0, 3.9), P("cloth", ROBE, pleats(2)))
    m.c("cloak", "cloakLower", (-6.6, 6.6), (1.4, 14.6), (3.5, 4.4), P("cloth", ROBE, pleats(3), border("b", EDGE, False, ("south",))))
    m.c("cloak", "cloakPanel", (-1.8, 1.8), (6.0, 22.4), (4.2, 4.85), P("cloth", ROBE2, border("lr", EDGE, False), point(EDGE)))

    # mangas em sino: ombro estreito, abrindo ate uma boca larga que cai abaixo do punho.
    # A boca e as maos ficam no body (como nos Feericos) para nao se separarem no andar.
    mouth = (30, 32, 42)
    sleeve = (90, 94, 110)
    for side in (1, -1):
        bone, sx, t = arm(side)
        m.c(bone, "upper" + t, sx(4.3, 7.4), (20.8, 27.2), (-1.7, 1.7), robe(ROBE2))
        m.c(bone, "sleeve" + t, sx(4.2, 7.6), (17.6, 22.2), (-2.4, 1.3), robe(ROBE2), rot=(22, 0, 0), org=(5.8 * side, 22.2, 0))
        m.c("body", "bell" + t, sx(3.5, 7.2), (12.8, 19.0), (-4.5, -0.9), P("soft", sleeve, pleats(1)),
            rot=(0, 0, 9 * side), org=(5.4 * side, 19.0, -2.7))
        m.c("body", "cuff" + t, sx(3.6, 8.7), (10.6, 14.2), (-4.3, -1.0),
            P("soft", sleeve, pleats(2), border("b", BORDER, False, all4)), faces={"down": P("flat", mouth)})
    # maos entrelacadas: a clara (dorso) pousada sobre a escura; os dedos de uma descem sobre a
    # outra separados por frestas escuras
    hand = (176, 184, 206)
    under = (108, 114, 138)
    gap = (58, 62, 82)
    m.c("body", "hand_l", (-3.0, 0.2), (15.1, 18.0), (-5.3, -3.4), P("flat", under))
    m.c("body", "hand_r", (-0.2, 2.7), (17.1, 18.9), (-5.8, -3.6), P("flat", hand))
    m.c("body", "knuckle_shadow", (-0.2, 2.7), (16.0, 17.2), (-5.45, -5.0), P("flat", gap))
    for i, (x, y) in enumerate(((-0.1, 15.8), (1.0, 15.9), (2.1, 16.2))):
        m.c("body", f"finger{i}", (x, x + 0.75), (y, 17.3), (-5.95, -5.2), P("flat", hand))
    m.pair(LEGS, "leg", (0.4, 3.8), (1.6, 12.5), (-1.7, 1.7), P("cloth", ROBE3))
    m.pair(LEGS, "shoe", (0.6, 4.2), (0.0, 1.8), (-4.0, 2.0), P("leather", BOOT, rim(EDGE, top=True)))
    return m


if __name__ == "__main__":
    for b in (build_r2, build_r3, build_r4):
        B.emit(b())
