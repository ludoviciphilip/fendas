#!/usr/bin/python3
"""Constroi npc_shadar_r0/r1/r5 (.bbmodel + manifest + atlas color/glow/mer) do zero
via ferramentas headless do Blockbench. Geometria e pixel art proprias (nao usa os
geradores do addon). Rodar com /usr/bin/python3 (PIL). Sobrescreve os tres modelos:
edicoes a mao nos .bbmodel se perdem.

Convencao bbmodel: frente = -Z, +X = direita do personagem."""
import base64, io, json, random, subprocess, sys, tempfile, zlib
from pathlib import Path
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
ART = HERE.parent
TOOL = Path.home() / "Projects/tools/blockbench-mcp-plugin"
W = 256
FACES = ("north", "south", "east", "west", "up", "down")

# paleta amostrada do concept (lineup), levantada um tom para nao sumir a noite
SKIN = (124, 130, 148); SILVER = (162, 166, 178); MARK = (206, 210, 224)
CLOTH = (74, 75, 84); CLOTH2 = (92, 93, 103); DARK = (56, 57, 66); BLACK = (16, 15, 22)
LEATHER = (84, 70, 64); PLATE = (78, 80, 90); PLATE2 = (100, 103, 114); WOOD = (92, 72, 62)
YARN = (102, 96, 92); WRAP = (178, 170, 156)
VIOLET = (196, 112, 255)
# separacao de valor entre camadas (revisao v3): manto x tunica x borda
R0_CLOAK = (43, 43, 49); R0_TUNIC = (58, 59, 64); CORD = (110, 100, 88)
R1_HOOD = (53, 54, 60); R1_TUNIC = (34, 34, 39); VOID = (3, 4, 4)
EDGE = (85, 87, 92); STRAP = (74, 54, 42); SKIRT = (23, 24, 28)
R5_PLATE = (62, 64, 72); R5_PLATE2 = (80, 82, 91); PLATE_EDGE = (108, 109, 114)
WOOL_HI = (119, 112, 106); WOOL_LO = (74, 69, 64)
DENS = 4.0  # px de textura por unidade (definido em emit)


def mul(c, f):
    return tuple(max(0, min(255, int(round(v * f)))) for v in c)


# ---------------------------------------------------------------- pintura
class P:
    """Pintor de uma face: mat = material, deco = funcoes extras."""

    def __init__(self, mat, color, *deco):
        self.mat, self.color, self.deco = mat, color, deco

    def __call__(self, img, glow, face, rnd):
        w, h = img.size
        d = ImageDraw.Draw(img)
        tint = {"up": 1.16, "down": 0.74, "east": 0.9, "west": 0.9, "south": 0.95, "north": 1.0}[face]
        c = mul(self.color, tint)
        # faixas de tom (luz de cima)
        bands = (1.14, 1.02, 0.92, 0.82)
        if self.mat == "soft":  # pano macio: sem faixas nem contorno, degraus se fundem
            bands = (1.02, 1.0, 1.0, 0.96)
        for y in range(h):
            f = bands[min(3, y * 4 // h)] if h >= 6 else 1.0
            d.line([(0, y), (w - 1, y)], fill=mul(c, f) + (255,))
        m = self.mat
        if m == "cloth" and w >= 6 and face not in ("up", "down"):
            x = rnd.randint(2, 4)
            while x < w - 2:
                for y in range(h // 6, h - 1):
                    px(img, x, y, mul(img.getpixel((x, y))[:3], 0.86))
                    px(img, x + 1, y, mul(img.getpixel((x + 1, y))[:3], 1.07))
                x += rnd.randint(8, 12)
        elif m == "hair":
            for x in range(w):
                f = (1.0, 1.08, 0.86, 1.0, 0.93)[x % 5]
                off = rnd.randint(0, 3)
                for y in range(h):
                    g = f * (1.12 if (y + off) % 13 in (3, 4) else 1.0)
                    px(img, x, y, mul(img.getpixel((x, y))[:3], g))
        elif m == "metal":
            for y in range(h):
                for x in range(w):
                    k = (x + y) % 11
                    f = 1.22 if k == 2 else (1.1 if k == 3 else 1.0)
                    px(img, x, y, mul(img.getpixel((x, y))[:3], f))
        elif m == "leather":
            for _ in range(w * h // 18):
                x, y = rnd.randrange(w), rnd.randrange(h)
                px(img, x, y, mul(img.getpixel((x, y))[:3], 0.86))
        elif m == "mail":
            for y in range(h):
                for x in range(w):
                    f = 1.3 if (x % 3 == 0 and y % 3 == 0) else (0.66 if (x + y) % 3 == 1 else 1.0)
                    px(img, x, y, mul(img.getpixel((x, y))[:3], f))
        elif m == "yarn":
            for y in range(h):
                for x in range(w):
                    a = (x + y) % 4 if (x < w // 2) == (y < h // 2) else (x - y) % 4
                    px(img, x, y, mul(img.getpixel((x, y))[:3], (1.3, 1.05, 0.9, 0.55)[a]))
        elif m == "chain":
            d.rectangle([0, 0, w, h], fill=BLACK + (255,))
            vert = h >= w
            long_, short = (h, w) if vert else (w, h)
            i = 0
            k = 0
            while i < long_:
                inset = 0 if k % 2 == 0 else max(0, short // 4)
                box = [inset, i, short - 1 - inset, i + 3]
                if not vert:
                    box = [box[1], box[0], box[3], box[2]]
                d.rectangle(box, fill=mul(SILVER, 1.14 if k % 2 == 0 else 0.86) + (255,))
                if k % 2 == 0 and short >= 4:
                    hole = [short // 2 - 1, i + 1, short // 2, i + 2]
                    if not vert:
                        hole = [hole[1], hole[0], hole[3], hole[2]]
                    d.rectangle(hole, fill=mul(SILVER, 0.42) + (255,))
                i += 4
                k += 1
        # contorno 1px
        if w >= 4 and h >= 4 and m not in ("chain", "soft"):
            edge = 0.55 if m in ("metal", "plate") else 0.72
            for x in range(w):
                px(img, x, 0, mul(img.getpixel((x, 0))[:3], 1.22 if m in ("metal", "plate") else 1.05))
                px(img, x, h - 1, mul(img.getpixel((x, h - 1))[:3], edge))
            for y in range(1, h - 1):
                px(img, 0, y, mul(img.getpixel((0, y))[:3], 0.82))
                px(img, w - 1, y, mul(img.getpixel((w - 1, y))[:3], edge))
        for fn in self.deco:
            fn(img, glow, face)


def px(img, x, y, c):
    if 0 <= x < img.width and 0 <= y < img.height:
        img.putpixel((x, y), tuple(c[:3]) + (255,))


def lit(img, glow, x, y, c):
    px(img, x, y, c)
    px(glow, x, y, c)


def trim(color=SILVER, rows=2, from_bottom=1, dots=True):
    """friso bordado perto da barra."""
    def f(img, glow, face):
        if face in ("up", "down"):
            return
        w, h = img.size
        y0 = h - from_bottom - rows
        for x in range(w):
            for r in range(rows):
                px(img, x, y0 + r, mul(color, 1.05 - 0.25 * r))
            if dots and x % 4 == 1:
                px(img, x, y0 - 2, mul(color, 0.8))
    return f


def runes(color, faces=("north", "south"), n=3, soft=True):
    """glifos verticais brilhantes."""
    glyphs = (((1, 0), (1, 1), (1, 2), (0, 1), (2, 3), (1, 4)),
              ((0, 0), (1, 1), (2, 0), (1, 2), (1, 3), (0, 4), (2, 4)),
              ((2, 0), (1, 1), (0, 2), (1, 2), (2, 2), (1, 3), (0, 4)))

    def f(img, glow, face):
        if face not in faces:
            return
        w, h = img.size
        for i in range(n):
            gx = int((i + 0.5) * w / n) - 1
            gy = max(1, h // 2 - 2 + (i % 2) * 3 - 1)
            for dx, dy in glyphs[(i + len(face)) % 3]:
                lit(img, glow, gx + dx, gy + dy, mul(color, 0.92 if soft else 1.0))
    return f


def band(color, y_frac, rows=2, faces=("north", "south", "east", "west")):
    def f(img, glow, face):
        if face not in faces:
            return
        y0 = int(img.height * y_frac)
        for x in range(img.width):
            for r in range(rows):
                px(img, x, y0 + r, mul(color, 1.1 - 0.3 * r))
    return f


def rivets(color=SILVER, faces=("north", "south", "east", "west")):
    def f(img, glow, face):
        if face not in faces or img.width < 7 or img.height < 7:
            return
        for x in (2, img.width - 3):
            for y in (2, img.height - 3):
                px(img, x, y, mul(color, 1.25))
                px(img, x, y + 1, mul(color, 0.5))
    return f


def laces(color=SILVER):
    def f(img, glow, face):
        if face != "north":
            return
        cx = img.width // 2
        for y in range(2, img.height - 2, 4):
            for k in range(3):
                px(img, cx - 2 + k, y + k, color)
                px(img, cx + 2 - k, y + k, color)
    return f


def stripes(color, step=4, faces=("north", "south", "east", "west")):
    """bandagens diagonais."""
    def f(img, glow, face):
        if face not in faces:
            return
        for y in range(img.height):
            for x in range(img.width):
                if (y + x // 2) % step == 0:
                    px(img, x, y, color)
    return f


def tattoo(color, faces=("north", "east", "west", "south")):
    def f(img, glow, face):
        if face not in faces:
            return
        cx = img.width // 2
        for y in range(1, img.height - 1):
            x = cx + (-1, 0, 1, 0)[(y // 2) % 4]
            lit(img, glow, x, y, color)
            if y % 5 == 2:
                lit(img, glow, x - 1, y, color)
                lit(img, glow, x + 1, y, color)
    return f


def gem(color):
    def f(img, glow, face):
        if face != "north":
            return
        cx, cy = img.width // 2, img.height // 2
        for y in range(img.height):
            for x in range(img.width):
                dist = abs(x - cx + 0.5) + abs(y - cy + 0.5)
                if dist <= min(img.size) / 2 - 1:
                    lit(img, glow, x, y, mul(color, 1.0 if dist > 1.5 else 1.25))
        lit(img, glow, cx - 1, cy - 1, (246, 230, 255))
    return f


def ragged(depth=0.22, seed=3):
    """barra esfarrapada: recorta (alpha 0) o pe das faces laterais."""
    def f(img, glow, face):
        w, h = img.size
        if face == "down":
            img.paste((0, 0, 0, 0), (0, 0, w, h))
            return
        if face == "up":
            return
        rnd = random.Random(seed * 31 + w * 7 + h + len(face))
        mx = max(2, int(h * depth))
        x = 0
        while x < w:
            seg = rnd.randint(2, 4)
            cut = rnd.randint(0, mx)
            for xx in range(x, min(w, x + seg)):
                c = cut + (1 if xx in (x, x + seg - 1) else 0)
                for y in range(h - c, h):
                    img.putpixel((xx, y), (0, 0, 0, 0))
                if h - c - 1 >= 0:
                    px(img, xx, h - c - 1, mul(img.getpixel((xx, h - c - 1))[:3], 0.6))
            x += seg
    return f


def blade_cut(tip="down", teeth=True):
    """ponta afilada e dentes serrilhados na lamina."""
    def f(img, glow, face):
        if face not in ("north", "south"):
            return
        w, h = img.size
        tl = max(3, h // 3)
        for y in range(h):
            yy = y if tip == "down" else h - 1 - y
            k = yy - (h - tl)
            cut = int((k + 1) / tl * (w - 1)) if k >= 0 else 0
            if teeth and k < 0 and y % 4 == 0:
                cut = 1
            for x in range(cut):
                img.putpixel((x if face == "north" else w - 1 - x, y), (0, 0, 0, 0))
        for y in range(h):
            px_ = w // 2
            if img.getpixel((px_, y))[3]:
                px(img, px_, y, mul(SILVER, 0.66))
    return f


def crescent():
    """machado em meia-lua: recorta o quadrado; fio claro na borda de fora.
    Imagem norte: coluna 0 = lado de fora (+x)."""
    def f(img, glow, face):
        w, h = img.size
        if face not in ("north", "south"):
            img.paste((0, 0, 0, 0), (0, 0, w, h))
            return
        for y in range(h):
            v = (y + 0.5) / h
            for x in range(w):
                u = (x + 0.5) / w
                if face == "south":
                    u = 1 - u
                outer = 0.30 * ((v - 0.45) / 0.55) ** 2  # curva de fora
                inner_neck = 1.0 if 0.22 <= v <= 0.52 else (0.55 - (0.22 - v) * 1.0 if v < 0.22 else 0.60 - (v - 0.52) * 0.55)
                if u < outer or u > inner_neck:
                    img.putpixel((x, y), (0, 0, 0, 0))
                    continue
                k = u - outer
                c = mul(SILVER, 1.3) if k < 0.13 else mul(SILVER, 0.55) if k < 0.19 else mul(SILVER, 0.92 if (x + y) % 7 else 1.05)
                if u > inner_neck - 0.07:
                    c = mul(SILVER, 0.6)
                px(img, x, y, c)
    return f


def chevrons():
    def f(img, glow, face):
        if face != "north":
            return
        w, h = img.size
        for base in (h // 3, 2 * h // 3):
            for x in range(1, w - 1):
                y = base + int((1 - abs(x - (w - 1) / 2) / (w / 2)) * h * 0.24) - 1
                px(img, x, y, mul(SILVER, 0.9))
                px(img, x, y + 1, mul(PLATE, 0.55))
    return f


def diamond():
    """fecho losango de prata."""
    def f(img, glow, face):
        if face != "north":
            return
        w, h = img.size
        for y in range(h):
            for x in range(w):
                dist = abs((x + 0.5) / w - 0.5) + abs((y + 0.5) / h - 0.5)
                c = BLACK if dist > 0.56 else mul(SILVER, 0.55) if dist < 0.2 else mul(SILVER, 1.3 if x + y < (w + h) / 2 else 0.95)
                px(img, x, y, c)
    return f


def markings(faces=("east", "west", "south", "up"), seed=1):
    """veios de prata angulares (como circuito) na pele."""
    def f(img, glow, face):
        if face not in faces:
            return
        w, h = img.size
        rnd = random.Random(seed * 13 + len(face) + w)
        for bx in (w // 4, 3 * w // 4):
            x, y = bx, 1
            while y < h * 0.7:
                for _ in range(rnd.randint(3, 6)):
                    px(img, x, y, MARK); y += 1
                step = rnd.choice((-1, 1))
                for _ in range(rnd.randint(2, 3)):
                    x += step; px(img, x, y - 1, MARK)
    return f


def rim(color, sides=True, top=False):
    """borda clara 1px no pe (segue a barra rasgada) e nas laterais; aplicar DEPOIS de ragged."""
    def f(img, glow, face):
        if face in ("up", "down"):
            return
        w, h = img.size
        op = lambda x, y: 0 <= x < w and 0 <= y < h and img.getpixel((x, y))[3] > 0
        hits = []
        for x in range(w):
            for y in range(h):
                if not op(x, y):
                    continue
                edge = not op(x, y + 1) or (top and not op(x, y - 1))
                if 0 < x < w - 1:
                    edge = edge or not op(x - 1, y) or not op(x + 1, y)
                elif sides:
                    edge = True
                if edge:
                    hits.append((x, y))
        for x, y in hits:
            px(img, x, y, color)
    return f


def folds(n=2):
    """dobras verticais: sulco escuro + crista clara (cerca de 1 unidade cada)."""
    def f(img, glow, face):
        if face in ("up", "down"):
            return
        w, h = img.size
        u = max(2, int(round(DENS * 0.7)))
        if w < 3 * u:
            return
        k = n if w >= 8 * u else 1
        for i in range(k):
            x0 = int((i + 1) * w / (k + 1)) - u
            for dx in range(2 * u):
                for y in range(h // 8, h):
                    c = img.getpixel((x0 + dx, y))
                    if c[3]:
                        px(img, x0 + dx, y, mul(c[:3], 0.78 if dx < u else 1.3))
    return f


def steps(seed=1):
    """barra rasgada em degraus largos de 1 a 3 unidades."""
    def f(img, glow, face):
        w, h = img.size
        if face == "down":
            img.paste((0, 0, 0, 0), (0, 0, w, h))
            return
        if face == "up":
            return
        rnd = random.Random(seed * 17 + w + len(face))
        x, last = 0, 0
        while x < w:
            seg = max(2, int(round(DENS * rnd.uniform(1.3, 2.4))))
            cut = rnd.choice([c for c in (0, 1, 2, 3) if c != last])
            last = cut
            for xx in range(x, min(w, x + seg)):
                for y in range(h - int(round(cut * DENS * 0.9)), h):
                    img.putpixel((xx, y), (0, 0, 0, 0))
            x += seg
    return f


def drape(color, seed, *deco, edge=None, n=2):
    return P("cloth", color, folds(n), *deco, steps(seed), rim(edge or mul(color, 1.45), sides=False))


def wool(seed=0):
    """novelo de la: listras curvas em duas cores + fio solto."""
    def f(img, glow, face):
        w, h = img.size
        cx, cy = ((-0.2, 1.1), (1.2, -0.1), (-0.1, -0.2))[(len(face) + seed) % 3]
        step = max(2.0, DENS * 0.75)
        for y in range(h):
            for x in range(w):
                dist = ((x - cx * w) ** 2 + (y - cy * h) ** 2) ** 0.5
                c = WOOL_HI if int(dist / step) % 2 == 0 else WOOL_LO
                if x in (0, w - 1) or y in (0, h - 1):
                    c = mul(c, 0.75)
                px(img, x, y, c)
        if face == "north":
            for x in range(w):
                t = x / max(1, w - 1)
                y = int(h * (0.25 + 0.5 * t * t))
                px(img, x, y, mul(WOOL_HI, 1.3))
    return f


def chain2(img, glow, face):
    """elos alternados claro/escuro (vertical)."""
    w, h = img.size
    long_ = max(w, h)
    step = max(3, int(round(DENS * 1.25)))
    for i in range(long_):
        k, j = divmod(i, step)
        for t in range(min(w, h)):
            c = (134, 134, 135) if k % 2 == 0 else (44, 44, 48)
            inner = 0 < t < min(w, h) - 1 and 1 <= j < step - 1
            if k % 2 == 0 and inner and min(w, h) >= 4 and min(w, h) // 3 <= t < min(w, h) - min(w, h) // 3:
                c = (44, 44, 48)
            if j == 0:
                c = mul(c, 0.7)
            x, y = (t, i) if h >= w else (i, t)
            px(img, x, y, c)


def spike_tip(img, glow, face):
    """so a ponta do espinho e clara."""
    w, h = img.size
    if face == "down":
        return
    rows = h if face == "up" else max(2, h * 2 // 5)
    for y in range(rows):
        for x in range(w):
            px(img, x, y, (168, 168, 172))


def face_art(kind):
    """rosto numa grade 16x16 do concept, ampliada com NEAREST."""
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
            g.putpixel((x, y), c + (255,)); e.putpixel((x, y), c + (255,))
        if kind == "void":
            r(0, 0, 15, 15, VOID)
            for side in (0, 1):
                cells = [(2, 7), (3, 7), (3, 8), (4, 8), (5, 8), (4, 9), (5, 9), (6, 9)]
                for x, y in cells:
                    xx = x if side == 0 else 15 - x
                    eye(xx, y, (232, 196, 255) if (x, y) in ((4, 8), (5, 8)) else VIOLET)
        else:
            r(0, 0, 15, 0, mul(SKIN, 1.14)); r(0, 15, 15, 15, mul(SKIN, 0.7))
            r(0, 1, 0, 14, mul(SKIN, 0.8)); r(15, 1, 15, 14, mul(SKIN, 0.72))
            r(1, 12, 2, 14, mul(SKIN, 0.86)); r(13, 12, 14, 14, mul(SKIN, 0.86))
            # veios de prata
            pt(MARK, (3, 1), (3, 2), (4, 2), (4, 3), (4, 4), (3, 4), (3, 5))
            pt(MARK, (12, 1), (12, 2), (11, 2), (11, 3), (11, 4), (12, 4), (12, 5))
            pt(MARK, (3, 10), (3, 11), (4, 11), (4, 12), (4, 13), (12, 10), (12, 11), (11, 11), (11, 12))
            # testa vincada
            r(6, 2, 9, 2, mul(SKIN, 0.78)); r(7, 4, 8, 4, mul(SKIN, 0.84))
            # sobrancelhas pesadas
            if kind == "guard":
                r(1, 5, 4, 5, BLACK); r(3, 6, 6, 6, BLACK); r(11, 5, 14, 5, BLACK); r(9, 6, 12, 6, BLACK)
            else:
                r(2, 6, 6, 6, BLACK); r(9, 6, 13, 6, BLACK)
            # olhos: orbita preta + quadrado violeta aceso
            r(2, 7, 6, 8, BLACK); r(9, 7, 13, 8, BLACK)
            for x0 in (3, 10):
                for x in (x0, x0 + 1, x0 + 2):
                    for y in (7, 8):
                        eye(x, y, VIOLET)
                eye(x0 + 1, 7, (236, 204, 255))
            # nariz e boca
            r(7, 7, 7, 10, mul(SKIN, 1.12)); r(8, 9, 8, 10, mul(SKIN, 0.78)); r(7, 11, 8, 11, mul(SKIN, 0.7))
            r(6, 13, 9, 13, BLACK); r(6, 14, 9, 14, mul(SKIN, 1.1))
            if kind == "guard":  # cicatriz sobre o olho esquerdo dele + rachaduras
                pt((204, 176, 196), (11, 3), (11, 4), (12, 5), (11, 9), (11, 10), (12, 11), (12, 12))
                pt(mul(SKIN, 0.55), (12, 3), (12, 4), (13, 5), (12, 9), (12, 10), (5, 1), (6, 2), (6, 3))
        img.paste(g.resize(img.size, Image.NEAREST))
        glow.paste(e.resize(img.size, Image.NEAREST))
    return f


skin = P("flat", SKIN)
silver = P("metal", SILVER)
chain = P("chain", SILVER)


# ---------------------------------------------------------------- modelo
class M:
    def __init__(self, name):
        self.name = name
        self.groups = []  # (name, pivot, parent)
        self.cubes = []
        self.g("root", (0, 0, 0), None)

    def g(self, name, pivot, parent="body"):
        self.groups.append((name, pivot, parent))

    def c(self, bone, name, x, y, z, paint, faces=None, rot=None, org=None, inflate=0):
        self.cubes.append(dict(bone=bone, name=name, f=(x[0], y[0], z[0]), t=(x[1], y[1], z[1]),
                               paint=paint, faces=faces or {}, rot=rot, org=org, inflate=inflate))

    def pair(self, bones, name, x, y, z, paint, **kw):
        """cubo espelhado em X (direita +x, esquerda -x)."""
        self.c(bones[0], name + "_r", x, y, z, paint, **kw)
        rot, org = kw.get("rot"), kw.get("org")
        if rot:
            kw["rot"] = (rot[0], -rot[1], -rot[2])
        if org:
            kw["org"] = (-org[0], org[1], org[2])
        self.c(bones[1], name + "_l", (-x[1], -x[0]), y, z, paint, **kw)


def skeleton(m, neck_y, head_y, hip, sx, lx):
    m.g("body", (0, neck_y, 0), "root")
    m.g("head", (0, head_y, 0), "body")
    m.g("rightArm", (sx, neck_y - 0.7, 0), "body")
    m.g("leftArm", (-sx, neck_y - 0.7, 0), "body")
    m.g("rightLeg", (lx, hip, 0), "root")
    m.g("leftLeg", (-lx, hip, 0), "root")


LEGS = ("rightLeg", "leftLeg")
ARMS = ("rightArm", "leftArm")
HEAD2 = ("head", "head")
BODY2 = ("body", "body")


def rag(color, *deco, depth=0.2, seed=3, mat="cloth"):
    return P(mat, color, *deco, ragged(depth, seed))


def bare_head(m, y, face, nape=True):
    """cabeca grande e quadrada do concept (9x9x8), veios de prata atras e nos lados."""
    m.c("body", "neck", (-2.2, 2.2), (y - 1.6, y + 0.3), (-1.8, 2.0), P("flat", mul(SKIN, 0.8)))
    side = P("flat", SKIN, markings())
    m.c("head", "skull", (-4.5, 4.5), (y, y + 9), (-4.0, 4.0), side, faces={"north": P("flat", SKIN, face_art(face))})


def ears(m, y, short=False):
    """orelhas longas serrilhadas, saindo quase na horizontal."""
    m.pair(HEAD2, "earBase", (4.4, 6.2), (y + 2.6, y + 6.0), (-1.0, 0.6), P("flat", SKIN))
    m.pair(HEAD2, "earMid", (6.1, 7.8), (y + 3.6, y + 6.3), (-0.8, 0.5), P("flat", mul(SKIN, 1.05)))
    if short:
        m.pair(HEAD2, "earTip", (7.6, 8.2), (y + 4.6, y + 6.4), (-0.6, 0.4), P("flat", mul(SKIN, 1.12)))
    else:
        m.pair(HEAD2, "earTip", (7.7, 9.0), (y + 4.6, y + 6.5), (-0.6, 0.4), P("flat", mul(SKIN, 1.12)))
        m.pair(HEAD2, "earPoint", (8.9, 9.9), (y + 5.5, y + 6.6), (-0.5, 0.3), P("flat", mul(SKIN, 1.18)))
    m.pair(HEAD2, "earNotch", (5.6, 6.8), (y + 1.8, y + 3.8), (-0.6, 0.4), P("flat", mul(SKIN, 0.82)))
    m.pair(HEAD2, "earInner", (4.5, 7.4), (y + 4.0, y + 5.0), (-1.15, -0.9), P("flat", mul(SKIN, 0.62)))


def skel(m, hip):
    skeleton(m, hip + 16, hip + 16.5, hip, 6.6, 2.7)


# ---------------------------------------------------------------- r0 mercador
def build_r0():
    m = M("shadar_r0")
    H = 13
    skel(m, H)
    m.g("mantle", (0, 28.5, 3.0))
    m.g("chains", (-2.35, 18.6, -3.7))
    bare_head(m, 29.5, "calm")
    ears(m, 29.5, short=True)
    # tronco largo + tunica
    m.c("body", "chest", (-5.2, 5.2), (21.0, 29.0), (-3.0, 3.0), P("cloth", R0_TUNIC))
    m.c("body", "lapel_r", (0.3, 2.6), (19.5, 27.6), (-3.35, -2.8), P("cloth", CLOTH2))
    m.c("body", "lapel_l", (-2.6, -0.3), (19.5, 27.6), (-3.3, -2.8), P("cloth", CLOTH))
    m.c("body", "waist", (-4.8, 4.8), (15.0, 21.2), (-2.8, 2.8), P("cloth", R0_TUNIC))
    m.c("body", "sash", (-5.1, 5.1), (18.0, 19.8), (-3.3, 3.2), P("yarn", CORD))
    m.c("body", "sashFold", (-5.0, 5.0), (16.6, 18.2), (-3.15, 3.1), P("cloth", DARK, band(CORD, 0.3, 1)))
    # cowl grosso em dobras
    m.c("body", "cowlBack", (-6.6, 6.6), (25.6, 29.8), (0.2, 4.2), P("cloth", R0_CLOAK, rim(EDGE, top=True)))
    m.pair(BODY2, "cowlShoulder", (3.4, 8.6), (26.2, 29.3), (-3.6, 1.0), P("cloth", R0_CLOAK, rim(EDGE)))
    m.pair(BODY2, "cowlDrape", (4.4, 8.9), (23.4, 26.6), (-3.8, 3.6), P("cloth", R0_CLOAK, ragged(0.35, 3), rim(EDGE)))
    m.c("body", "cowlFront", (-4.2, 4.2), (27.0, 29.0), (-3.8, -2.6), P("cloth", R0_CLOAK, rim(EDGE)))
    m.c("body", "cowlFold", (-2.6, 2.6), (25.8, 27.2), (-3.65, -2.8), P("cloth", R0_CLOAK))
    m.pair(BODY2, "cowlRim", (2.0, 4.4), (28.7, 30.6), (-3.0, 3.2), P("cloth", R0_CLOAK, rim(EDGE, top=True)))
    # correntes em X com fechos losango
    for s_, nm, z in ((1, "chainA", -4.15), (-1, "chainB", -4.05)):
        m.c("body", nm, (-0.85, 0.85), (17.8, 29.0), (z, z + 0.45), chain, rot=(0, 0, 41 * s_), org=(0, 23.4, z))
    m.pair(BODY2, "clasp", (2.7, 5.1), (26.4, 28.8), (-4.55, -3.9), P("metal", SILVER, diamond()))
    m.c("chains", "chainHang", (-3.0, -1.7), (10.4, 18.6), (-4.15, -3.65), chain)
    # tunica esfarrapada e manto
    m.c("body", "hips", (-4.9, 4.9), (11.8, 15.4), (-2.6, 2.8), P("cloth", DARK))
    m.pair(BODY2, "tunicFront", (0.4, 4.7), (6.4, 16.8), (-3.0, -2.3), P("cloth", R0_TUNIC, ragged(0.22, 5), rim((84, 85, 90), sides=False)))
    m.c("body", "tabard", (-1.9, 1.9), (8.6, 17.0), (-3.3, -2.8), rag(CLOTH2, seed=9, depth=0.3))
    m.pair(BODY2, "cloakFront", (4.6, 6.9), (3.6, 24.2), (-2.6, -1.7), drape(R0_CLOAK, 2, edge=EDGE, n=1))
    m.pair(BODY2, "cloakSide", (5.2, 6.4), (4.4, 23.8), (-1.8, 2.6), drape(R0_CLOAK, 4, edge=EDGE))
    m.c("mantle", "cloakUpper", (-6.4, 6.4), (16.0, 28.0), (2.8, 3.7), drape(R0_CLOAK, 6, edge=mul(R0_CLOAK, 1.35)))
    m.c("mantle", "cloakLower", (-8.0, 8.0), (2.4, 17.0), (3.3, 4.2), drape(R0_CLOAK, 7, edge=EDGE))
    m.c("mantle", "cloakPatch", (-4.0, 1.5), (6.4, 14.0), (4.0, 4.55), drape((34, 34, 39), 11, edge=EDGE, n=1))
    m.c("mantle", "hoodDown", (-4.4, 4.4), (21.6, 26.4), (3.4, 5.0), drape((50, 50, 57), 8, edge=EDGE))
    # bracos abertos a frente, mangas largas, maos segurando cordas
    for side, bone in ((1, "rightArm"), (-1, "leftArm")):
        sx = lambda a, b: (a, b) if side > 0 else (-b, -a)
        t = "_r" if side > 0 else "_l"
        m.c(bone, "upper" + t, sx(5.4, 8.9), (21.4, 28.0), (-1.8, 1.8), P("cloth", CLOTH))
        m.c(bone, "sleeve" + t, sx(5.6, 9.8), (17.4, 23.0), (-2.2, 2.0), P("cloth", CLOTH2, band(DARK, 0.7, 2)),
            rot=(38, 0, 14 * side), org=(7.4 * side, 23.0, 0))
        m.c(bone, "sleeveHang" + t, sx(7.6, 9.9), (13.8, 19.4), (-2.7, -0.9), rag(CLOTH, depth=0.35))
        m.c(bone, "wrist" + t, sx(7.7, 9.9), (17.2, 19.2), (-4.3, -2.4), P("leather", DARK, stripes(mul(CLOTH2, 1.2), 4)))
        m.c(bone, "hand" + t, sx(7.3, 10.3), (16.2, 18.9), (-6.0, -3.8), skin)
        m.c(bone, "fingers" + t, sx(7.5, 10.1), (15.6, 16.4), (-6.05, -4.6), P("flat", mul(SKIN, 0.9), stripes(BLACK, 3, ("north",))))
        m.c(bone, "loop" + t, sx(7.1, 10.5), (17.2, 18.0), (-6.15, -3.65), P("yarn", mul(YARN, 1.12)))
        m.c(bone, "string" + t, sx(9.5, 10.2), (10.4, 17.6), (-5.2, -4.5), P("yarn", YARN))
        cy = 7.4 if side < 0 else 7.0
        m.c(bone, "ball" + t, sx(7.7, 12.3), (cy, cy + 4.2), (-6.6, -2.6), P("yarn", WOOL_LO, wool(0)))
        m.c(bone, "ballRound" + t, sx(8.3, 11.7), (cy - 0.5, cy + 4.7), (-6.1, -3.1), P("yarn", WOOL_LO, wool(1)))
        m.c(bone, "ballBand" + t, sx(7.3, 12.7), (cy + 0.9, cy + 3.3), (-6.2, -3.0), P("yarn", WOOL_LO, wool(2)))
        # fio solto pendurado no novelo
        m.c(bone, "tail" + t, sx(10.3, 11.0), (cy - 2.4, cy + 0.2), (-5.0, -4.3), P("yarn", WOOL_HI))
    # corda frouxa cruzando a cintura ate as maos
    m.c("body", "cordMid", (-3.0, 3.0), (14.6, 15.4), (-4.4, -3.7), P("yarn", mul(YARN, 1.15)))
    m.pair(BODY2, "cordSlope", (2.6, 8.2), (15.6, 16.4), (-4.45, -3.75), P("yarn", mul(YARN, 1.15)),
           rot=(0, 0, 20), org=(2.8, 15.4, -4.1))
    m.pair(BODY2, "cordDrop", (2.5, 3.3), (15.0, 18.4), (-4.25, -3.2), P("yarn", YARN))
    # pernas grossas curtas, sandalias com tiras
    m.pair(LEGS, "leg", (0.6, 4.6), (2.6, 13.0), (-2.0, 2.0), P("cloth", DARK))
    m.pair(LEGS, "shinWrap", (0.45, 4.75), (2.6, 6.0), (-2.15, 2.15), P("leather", mul(CLOTH, 0.95), stripes(LEATHER, 4)))
    m.pair(LEGS, "foot", (0.3, 5.0), (0.0, 2.8), (-2.6, 2.3), P("flat", mul(SKIN, 0.86), band(LEATHER, 0.3, 3)))
    m.pair(LEGS, "toes", (0.5, 4.8), (0.0, 1.8), (-3.7, -2.5), P("flat", SKIN, stripes(BLACK, 5, ("north", "up"))))
    m.pair(LEGS, "sole", (0.15, 5.15), (0.0, 0.7), (-3.85, 2.45), P("leather", mul(LEATHER, 0.7)))
    return m


# ---------------------------------------------------------------- r1 mestre
def build_r1():
    m = M("shadar_r1")
    H = 13
    skel(m, H)
    m.g("daggers", (0, 24, 3.6))
    m.g("chains", (-2.7, 17.0, -3.6))
    void = P("flat", VOID)
    m.c("head", "skull", (-4.5, 4.5), (29.5, 38.5), (-4.0, 4.0), void, faces={"north": P("flat", VOID, face_art("void"))})
    hood = P("soft", R1_HOOD)
    lip = P("cloth", EDGE)
    m.c("head", "hoodTop", (-5.3, 5.3), (38.0, 40.0), (-5.0, 4.8), hood)
    # capuz em ponta macia: tres degraus centrados, recuando
    for i, (hw, y0, y1, z0) in enumerate(((4.3, 40.0, 41.4, -3.8), (3.0, 41.4, 42.6, -2.2), (1.5, 42.6, 43.8, -0.6))):
        m.c("head", f"hoodStep{i}", (-hw, hw), (y0, y1), (z0, 4.8 + 0.1 * i), hood)
    m.c("head", "hoodBrim", (-4.2, 4.2), (37.3, 38.4), (-5.4, -4.0), hood, faces={"north": lip})
    m.pair(HEAD2, "hoodNotch", (2.4, 4.4), (36.3, 37.5), (-5.3, -4.1), hood, faces={"north": lip})
    m.pair(HEAD2, "hoodSide", (4.2, 5.7), (29.0, 38.6), (-4.9, 4.6), hood, faces={"north": lip})
    m.pair(HEAD2, "hoodJaw", (3.2, 4.4), (29.2, 32.0), (-5.1, -3.9), hood, faces={"north": lip})
    # abas escalonadas descendo ate os ombros
    m.pair(HEAD2, "hoodFlare", (5.4, 6.7), (29.0, 33.6), (-4.6, 4.4), P("soft", R1_HOOD))
    m.pair(HEAD2, "hoodFoot", (5.6, 7.8), (27.8, 30.6), (-4.2, 4.0), P("soft", R1_HOOD, ragged(0.35, 41), rim(EDGE, sides=False)))
    m.c("head", "hoodBack", (-4.8, 4.8), (29.0, 38.4), (3.8, 5.3), hood)
    m.c("head", "hoodTip", (-2.6, 2.6), (30.5, 36.5), (5.1, 6.3), P("cloth", mul(R1_HOOD, 1.1), rim(EDGE, sides=False)))
    # cowl e manto curto esfarrapado
    m.c("body", "chinWrap", (-4.6, 4.6), (27.6, 30.0), (-4.7, -3.0), P("cloth", R1_TUNIC))
    m.c("body", "chinFold", (-3.0, 3.0), (26.4, 28.0), (-4.3, -3.0), P("cloth", R1_HOOD))
    m.c("body", "mantleBack", (-6.6, 6.6), (24.6, 29.6), (0.0, 4.5), P("cloth", R1_HOOD, folds(2), ragged(0.35, 12), rim(EDGE, sides=False)))
    m.pair(BODY2, "mantleShoulder", (3.0, 8.4), (26.2, 29.4), (-3.7, 0.4), P("cloth", R1_HOOD, rim(EDGE, sides=False)))
    m.pair(BODY2, "mantleRag", (4.0, 9.0), (22.8, 27.0), (-3.85, 3.4), P("cloth", R1_HOOD, ragged(0.4, 14), rim(EDGE, sides=False)))
    m.c("body", "mantleBib", (-4.4, 4.4), (24.8, 27.4), (-3.55, -2.8), P("cloth", R1_HOOD, ragged(0.4, 15), rim(EDGE, sides=False)))
    # tronco, alca e correntes
    m.c("body", "chest", (-4.9, 4.9), (20.8, 29.0), (-2.9, 2.9), P("cloth", R1_TUNIC, stripes(mul(R1_TUNIC, 1.2), 7)))
    m.c("body", "waist", (-4.4, 4.4), (15.2, 21.0), (-2.6, 2.6), P("cloth", R1_TUNIC))
    m.c("body", "baldric", (-0.8, 0.8), (17.6, 28.2), (-3.75, -3.3), P("leather", LEATHER, rivets()), rot=(0, 0, -40), org=(0, 23, -3.5))
    m.c("body", "chainDiag", (-0.8, 0.8), (17.4, 29.0), (-4.2, -3.75), chain, rot=(0, 0, 41), org=(0, 23, -4))
    m.c("body", "strapBuckle", (-3.9, -2.1), (20.4, 22.2), (-4.3, -3.5), P("metal", SILVER, diamond()))
    m.c("body", "belt", (-4.8, 4.8), (16.4, 19.2), (-3.0, 3.0), P("leather", mul(LEATHER, 0.85), rivets()))
    m.c("body", "beltChain", (-5.05, 5.05), (17.6, 18.9), (-3.4, 3.3), chain)
    m.c("body", "beltChain2", (-4.6, 4.2), (15.4, 16.7), (-3.55, -3.0), chain, rot=(0, 0, 8), org=(0, 16, -3.2))
    m.c("body", "chainHang", (-3.4, -2.0), (9.8, 17.0), (-3.85, -3.35), chain)
    # saia longa esfarrapada e calca bufante
    m.c("body", "hips", (-4.5, 4.5), (11.6, 16.6), (-2.4, 2.4), P("cloth", R1_TUNIC))
    m.pair(BODY2, "coatFront", (0.3, 5.0), (6.0, 16.8), (-3.05, -2.3), P("cloth", R1_TUNIC, ragged(0.22, 21), rim(EDGE, sides=False)))
    m.pair(BODY2, "coatFlap", (1.9, 4.6), (9.2, 16.4), (-3.35, -2.9), P("cloth", R1_HOOD, ragged(0.35, 22), rim(EDGE, sides=False)))
    m.pair(BODY2, "coatSide", (4.4, 6.0), (6.8, 16.8), (-2.4, 2.6), drape(R1_TUNIC, 23, edge=EDGE, n=1))
    m.pair(BODY2, "coatStrap", (5.7, 6.4), (12.6, 14.0), (-2.7, 2.9), P("leather", STRAP, rivets()))
    m.c("body", "coatBack", (-5.0, 5.0), (5.8, 16.8), (2.3, 3.1), P("cloth", R1_TUNIC, folds(2), ragged(0.22, 24), rim(EDGE, sides=False)))
    # espadas em X nas costas
    for s_, nm, z in ((1, "A", 4.2), (-1, "B", 5.0)):
        o = (0, 25.0, z + 0.4)
        r = (0, 0, 43 * s_)
        m.c("daggers", "sheath" + nm, (-1.0, 1.0), (18.0, 31.4), (z, z + 0.8), P("metal", mul(SILVER, 0.9), band(BLACK, 0.5, 2)), rot=r, org=o)
        m.c("daggers", "guard" + nm, (-2.3, 2.3), (31.2, 32.8), (z - 0.2, z + 1.0), silver, rot=r, org=o)
        m.c("daggers", "grip" + nm, (-0.85, 0.85), (32.6, 37.2), (z - 0.05, z + 0.85), P("leather", LEATHER, stripes(BLACK, 3)), rot=r, org=o)
        m.c("daggers", "pommel" + nm, (-1.3, 1.3), (37.0, 39.2), (z - 0.2, z + 1.0), P("metal", SILVER, diamond()), rot=r, org=o)
    # bracos com faixas, adagas nas maos
    for side, bone in ((1, "rightArm"), (-1, "leftArm")):
        sx = lambda a, b: (a, b) if side > 0 else (-b, -a)
        t = "_r" if side > 0 else "_l"
        m.c(bone, "upper" + t, sx(5.1, 8.5), (21.6, 27.8), (-1.7, 1.7), P("cloth", R1_HOOD))
        m.c(bone, "elbow" + t, sx(5.0, 8.9), (20.8, 22.6), (-2.0, 2.0), rag(CLOTH2, depth=0.4))
        m.c(bone, "forearm" + t, sx(5.6, 8.9), (15.4, 21.0), (-1.65, 1.65), P("leather", LEATHER, stripes(BLACK, 4)))
        m.c(bone, "bracer" + t, sx(5.4, 9.1), (17.2, 19.0), (-1.85, 1.85), P("leather", mul(LEATHER, 1.15), stripes(BLACK, 5)))
        m.c(bone, "hand" + t, sx(5.7, 8.9), (12.8, 15.5), (-1.7, 1.5), P("flat", SKIN, band(BLACK, 0.55, 1)))
        px_ = 7.3 * side
        o = (px_, 14.0, -2.0)
        r = (0, 0, 26 * side)
        m.c(bone, "knifeGuard" + t, (px_ - 1.7, px_ + 1.7), (11.8, 12.9), (-2.45, -1.45), silver, rot=r, org=o)
        m.c(bone, "knifeGrip" + t, (px_ - 0.55, px_ + 0.55), (12.8, 16.4), (-2.3, -1.6), P("leather", LEATHER), rot=r, org=o)
        m.c(bone, "knifeBlade" + t, (px_ - 1.1, px_ + 1.1), (5.2, 12.0), (-2.2, -1.7), P("metal", mul(SILVER, 1.16), blade_cut()), rot=r, org=o)
    # pernas: calca bufante e botas enfaixadas
    m.pair(LEGS, "leg", (0.5, 4.7), (6.4, 13.0), (-2.1, 2.1), P("cloth", DARK))
    m.pair(LEGS, "pantPuff", (0.35, 5.0), (5.4, 8.6), (-2.4, 2.4), P("cloth", mul(DARK, 1.12)))
    m.pair(LEGS, "bootShaft", (0.55, 4.75), (2.6, 5.8), (-2.15, 2.15), P("leather", CLOTH, stripes(BLACK, 4)))
    m.pair(LEGS, "boot", (0.35, 5.0), (0.0, 3.0), (-2.6, 2.4), P("leather", CLOTH, band(BLACK, 0.3, 1)))
    m.pair(LEGS, "toe", (0.5, 4.85), (0.0, 1.9), (-3.6, -2.5), P("leather", CLOTH2))
    return m


# ---------------------------------------------------------------- r5 guarda
def build_r5():
    m = M("shadar_r5")
    skeleton(m, 30, 30.5, 16, 7.2, 3.0)
    m.g("cloak", (3.5, 29, 3.2))
    m.g("chains", (0, 18.0, -3.6))
    hx, hz = 11.6, -4.0
    m.g("halberd", (hx, 19.8, hz), "rightArm")
    bare_head(m, 31.0, "guard")
    ears(m, 31.0)
    m.cubes = [c for c in m.cubes if not c["name"].startswith("earInner")]
    light = rim(PLATE_EDGE, top=True)
    plate = P("plate", R5_PLATE, light)
    plate2 = P("plate", R5_PLATE2, light, rivets())
    mail = P("mail", R5_PLATE)
    # couraca
    m.c("body", "chest", (-5.4, 5.4), (22.8, 30.0), (-3.0, 3.0), plate)
    m.c("body", "breast", (-4.4, 4.4), (24.4, 29.4), (-3.75, -2.8), P("plate", R5_PLATE2, light, chevrons()))
    m.c("body", "keel", (-2.2, 2.2), (22.6, 24.8), (-3.6, -2.8), plate2)
    m.c("body", "gorget", (-3.6, 3.6), (29.0, 31.2), (-3.5, 3.4), P("plate", R5_PLATE, light, band(SILVER, 0.1, 2)))
    m.c("body", "abdomen", (-4.4, 4.4), (19.6, 23.0), (-2.6, 2.6), mail)
    m.c("body", "plackart", (-3.0, 3.0), (20.4, 23.2), (-3.2, -2.4), plate)
    m.c("body", "belt", (-5.0, 5.0), (17.8, 20.0), (-3.2, 3.1), P("leather", STRAP, rivets(), rim((104, 80, 62), sides=False, top=True)))
    m.c("body", "buckle", (-1.6, 1.6), (17.4, 20.4), (-3.8, -3.1), P("metal", SILVER, diamond()))
    m.c("body", "hips", (-4.6, 4.6), (15.4, 18.0), (-2.5, 2.5), P("leather", mul(STRAP, 0.8)))
    # escarcelas em tres lamelas
    for i, (y0, y1, x0, x1) in enumerate(((15.2, 18.2, 1.8, 6.0), (12.8, 15.6, 2.1, 6.4), (10.4, 13.2, 2.4, 6.8))):
        m.pair(BODY2, f"tasset{i}", (x0, x1), (y0, y1), (-3.45 + i * 0.12, -2.3), plate2 if i % 2 == 0 else plate)
    m.pair(BODY2, "tassetSide", (4.9, 6.2), (11.8, 18.0), (-2.4, 2.4), plate)
    m.c("body", "tabard", (-2.2, 2.2), (9.0, 18.0), (-3.05, -2.4), P("cloth", SKIRT, ragged(0.3, 31), rim((52, 54, 60), sides=False)))
    m.c("body", "rearCloth", (-6.0, 6.0), (9.0, 17.6), (2.3, 3.0), drape(SKIRT, 32, edge=(52, 54, 60)))
    # saia de pano escura sob as escarcelas
    skirt = lambda sd: P("cloth", SKIRT, folds(1), ragged(0.28, sd), rim((52, 54, 60), sides=False))
    m.pair(BODY2, "skirtFront", (1.9, 6.6), (8.6, 15.6), (-2.75, -2.2), skirt(35))
    m.pair(BODY2, "skirtSide", (5.2, 6.0), (8.8, 16.0), (-2.3, 2.5), skirt(37))
    # correntes
    for s_, nm, z in ((1, "chestChainA", -4.35), (-1, "chestChainB", -4.25)):
        m.c("body", nm, (-0.8, 0.8), (20.4, 31.4), (z, z + 0.5), P("chain", SILVER, chain2), rot=(0, 0, 58 * s_), org=(0, 25.9, z))
    m.c("body", "chainKnot", (-1.1, 1.1), (24.8, 27.0), (-4.8, -4.2), P("metal", SILVER, gem(VIOLET)))
    m.pair(BODY2, "clasp", (3.6, 6.0), (27.2, 29.6), (-4.6, -3.8), P("metal", SILVER, diamond()))
    m.c("chains", "beltChainHang_r", (0.6, 1.5), (13.4, 17.8), (-3.95, -3.45), chain)
    m.c("chains", "beltChainHang_l", (-1.5, -0.6), (13.4, 17.8), (-3.95, -3.45), chain)
    # ombreiras com espinhos
    for side, bone in ((1, "rightArm"), (-1, "leftArm")):
        sx = lambda a, b: (a, b) if side > 0 else (-b, -a)
        t = "_r" if side > 0 else "_l"
        m.c(bone, "pauldron" + t, sx(5.0, 11.0), (25.7, 29.7), (-3.5, 3.5), plate2)
        m.c(bone, "pauldronCap" + t, sx(5.8, 10.0), (29.5, 30.9), (-2.8, 2.8), plate)
        m.c(bone, "lame" + t, sx(6.0, 11.4), (23.8, 26.2), (-3.0, 3.0), plate)
        m.c(bone, "pauldronStrap" + t, sx(7.4, 8.8), (26.0, 29.8), (-3.75, 3.7), P("leather", STRAP, rivets()))
        # tres espinhos grossos: base 3x2.5x3 embutida 1, ponta 1.8x2.5x1.8
        metal = (78, 78, 81)
        for i, (x, y, ang) in enumerate(((10.3, 28.7, -52), (8.8, 29.9, -20), (10.6, 25.0, -90))):
            o = (x * side, y + 1.0, 0)
            r = (0, 0, ang * side)
            m.c(bone, f"spike{i}" + t, sx(x - 1.5, x + 1.5), (y, y + 2.5), (-1.5, 1.5), P("metal", metal), rot=r, org=o)
            m.c(bone, f"spikeTip{i}" + t, sx(x - 0.9, x + 0.9), (y + 2.5, y + 5.0), (-0.9, 0.9), P("metal", metal, spike_tip), rot=r, org=o)
        m.c(bone, "upper" + t, sx(5.6, 9.4), (21.8, 27.6), (-1.9, 1.9), mail)
        m.c(bone, "elbow" + t, sx(5.6, 9.8), (20.8, 23.0), (-2.2, 2.2), P("leather", STRAP, rivets()))
    # braco direito dobrado, punho na alabarda
    m.c("rightArm", "forearm_r", (6.4, 9.6), (16.8, 22.0), (-1.6, 1.6), P("leather", R5_PLATE, band(STRAP, 0.55, 4)),
        rot=(44, 0, 30), org=(8.0, 22.0, 0))
    m.c("rightArm", "gauntlet_r", (9.6, 13.0), (18.4, 21.4), (-5.6, -2.4), P("plate", R5_PLATE, light, rivets(), stripes(BLACK, 4, ("north",))))
    # braco esquerdo com bracal grande
    m.c("leftArm", "forearm_l", (-9.6, -6.0), (16.6, 21.4), (-1.8, 1.8), P("leather", DARK))
    m.c("leftArm", "vambrace_l", (-10.4, -5.8), (15.6, 21.0), (-2.3, 2.1), P("plate", R5_PLATE2, light, trim(SILVER, 2, 1, False), rivets()))
    m.c("leftArm", "gauntlet_l", (-9.7, -6.1), (12.4, 15.8), (-1.9, 1.7), P("plate", R5_PLATE, light, rivets()))
    m.c("leftArm", "thumb_l", (-6.3, -5.4), (13.0, 15.0), (-1.9, -0.6), plate)

    # alabarda
    def hb(name, x, y, z, paint, **kw):
        m.c("halberd", name, (hx + x[0], hx + x[1]), y, (hz + z[0], hz + z[1]), paint, **kw)
    hb("shaft", (-0.6, 0.6), (1.4, 41.0), (-0.6, 0.6), P("leather", WOOD))
    hb("butt", (-1.0, 1.0), (0.0, 1.8), (-1.0, 1.0), silver)
    for i, y in enumerate((14.6, 22.4)):
        hb(f"wrap{i}", (-0.8, 0.8), (y, y + 3.0), (-0.8, 0.8), P("yarn", WRAP))
    hb("socket", (-1.0, 1.0), (36.6, 46.4), (-0.85, 0.85), P("plate", PLATE2, rivets()))
    blade = P("metal", mul(SILVER, 1.02))
    edge = P("metal", mul(SILVER, 1.25))
    hb("bladeNeck", (0.8, 2.0), (39.0, 44.6), (-0.4, 0.4), blade)
    hb("bladeMoon", (1.0, 7.4), (30.6, 48.6), (-0.3, 0.3), P("metal", SILVER, crescent()))
    hb("hook", (-3.2, -0.8), (43.0, 45.4), (-0.35, 0.35), blade)
    hb("hookTip", (-3.9, -2.7), (41.0, 44.0), (-0.3, 0.3), edge)
    hb("spikeBase", (-0.8, 0.8), (46.2, 48.2), (-0.5, 0.5), blade)
    hb("spike", (-0.45, 0.45), (48.0, 51.0), (-0.35, 0.35), edge)
    # capa curta so no ombro direito (atras)
    m.c("cloak", "cloakShort", (-5.0, 5.0), (19.0, 29.0), (3.1, 3.9), drape(R0_CLOAK, 33, edge=EDGE))
    # pernas: coxotes, joelheiras grandes, grevas e botas pesadas
    m.pair(LEGS, "thigh", (0.8, 5.2), (10.6, 16.0), (-2.1, 2.1), mail)
    m.pair(LEGS, "knee", (0.6, 5.6), (8.0, 11.8), (-3.1, -1.6), P("plate", R5_PLATE2, light, rivets(), trim(SILVER, 1, 1, False)))
    m.pair(LEGS, "greave", (0.7, 5.4), (3.6, 10.8), (-2.3, 2.3), plate)
    m.pair(LEGS, "greaveBand", (0.55, 5.6), (4.0, 5.4), (-2.5, 2.5), P("leather", STRAP, rivets()))
    m.pair(LEGS, "boot", (0.45, 5.7), (0.0, 3.8), (-2.9, 2.7), plate)
    m.pair(LEGS, "toe", (0.65, 5.5), (0.0, 2.4), (-4.1, -2.8), plate2)
    return m


# ---------------------------------------------------------------- atlas + bbmodel
def face_dims(c):
    dx, dy, dz = (c["t"][i] - c["f"][i] for i in range(3))
    return {"north": (dx, dy), "south": (dx, dy), "east": (dz, dy), "west": (dz, dy), "up": (dx, dz), "down": (dx, dz)}


def pack(m, density):
    rects = []
    for ci, c in enumerate(m.cubes):
        for face, (a, b) in face_dims(c).items():
            if c["name"] == "skull" and face == "north":
                rects.append((32, 32, ci, face))
            else:
                rects.append((max(1, round(b * density)), max(1, round(a * density)), ci, face))
    rects.sort(key=lambda r: (-r[0], -r[1], r[2], r[3]))
    shelves, y, out = [], 0, {}
    for h, w, ci, face in rects:
        for s in shelves:
            if h <= s[1] and s[2] + w <= W:
                out[ci, face] = (s[2], s[0], w, h)
                s[2] += w
                break
        else:
            shelves.append([y, h, w])
            out[ci, face] = (0, y, w, h)
            y += h
    return out, y


def data_url(img):
    b = io.BytesIO()
    img.save(b, "PNG")
    return "data:image/png;base64," + base64.b64encode(b.getvalue()).decode()


def call(tool, args):
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as fh:
        json.dump(args, fh)
    r = subprocess.run([str(TOOL / "node_modules/.bin/bun"), "run", "headless/call.ts", "--root", str(ART), tool, "@" + fh.name],
                       cwd=TOOL, capture_output=True, text=True)
    Path(fh.name).unlink()
    if r.returncode:
        sys.exit(f"{tool}: {r.stdout}{r.stderr}")
    return r.stdout


def emit(m):
    global DENS
    density = 4.0
    while True:
        rects, used = pack(m, density)
        if used <= W:
            break
        density -= 0.1
    DENS = density
    color = Image.new("RGBA", (W, W), (0, 0, 0, 0))
    glow = Image.new("RGBA", (W, W), (0, 0, 0, 0))
    mer = Image.new("RGB", (W, W), (0, 0, 190))
    for (ci, face), (x, y, w, h) in sorted(rects.items()):
        c = m.cubes[ci]
        paint = c["faces"].get(face, c["paint"])
        img = Image.new("RGBA", (w, h), (255, 0, 255, 255))
        g = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        paint(img, g, face, random.Random(zlib.crc32(f"{m.name}{c['name']}{face}".encode())))
        color.paste(img, (x, y))
        glow.paste(g, (x, y))
        metal = paint.mat in ("metal", "chain", "plate")
        mm = Image.new("RGB", (w, h), ((150 if paint.mat != "plate" else 90) if metal else 0, 0, 90 if metal else 200))
        for yy in range(h):
            for xx in range(w):
                if g.getpixel((xx, yy))[3]:
                    mm.putpixel((xx, yy), (0, 255, 190))
        mer.paste(mm, (x, y))
    stem = f"npc_{m.name}"
    tdir = HERE / "textures"
    color.save(tdir / f"{stem}.png")
    glow.save(tdir / f"{stem}_glow.png")
    mer.save(tdir / f"{stem}_mer.png")

    rel = f"blockbench/npc/{stem}.bbmodel"
    call("bbmodel_create", {"file": rel, "format": "bedrock", "overwrite": True})
    ops = [{"op": "set_model_properties", "name": stem, "model_identifier": f"geometry.fendas.{stem}",
            "resolution": {"width": W, "height": W}}]
    for name, img in ((stem, color), (stem + "_glow", glow), (stem + "_mer", mer)):
        ops.append({"op": "add_texture", "name": name, "source": data_url(img), "width": W, "height": W})
    for name, pivot, parent in m.groups:
        op = {"op": "add_group", "name": name, "origin": list(pivot)}
        if parent:
            op["parent"] = parent
        ops.append(op)
    for ci, c in enumerate(m.cubes):
        faces = {}
        for face in FACES:
            x, y, w, h = rects[ci, face]
            faces[face] = {"uv": [x, y, x + w, y + h], "texture": 0}
        op = {"op": "add_cube", "name": c["name"], "from": [round(v, 3) for v in c["f"]], "to": [round(v, 3) for v in c["t"]],
              "parent": c["bone"], "box_uv": False, "faces": faces,
              "origin": list(c["org"]) if c["org"] else [0, 0, 0]}
        if c["rot"]:
            op["rotation"] = list(c["rot"])
        if c["inflate"]:
            op["inflate"] = c["inflate"]
        ops.append(op)
    call("bbmodel_edit", {"file": rel, "operations": ops})
    # add_texture deixa uv_width/height em 16 (ver skill): corrigir no JSON
    path = ART / rel
    doc = json.loads(path.read_text())
    for t in doc["textures"]:
        t["uv_width"] = t["uv_height"] = W
    path.write_text(json.dumps(doc))
    (HERE / "npc" / f"{stem}.json").write_text(json.dumps({
        "entity": stem, "generator": "art_npcs", "geometry_identifier": f"geometry.fendas.{stem}", "animations": [],
        "textures": {"color": f"npc/{m.name}", "glow": f"npc/{m.name}_glow", "mer": f"npc/{m.name}_mer"}}, indent=2) + "\n")
    bad = sum(1 for x, y, w, h in rects.values() for p in color.crop((x, y, x + w, y + h)).get_flattened_data() if p[:3] == (255, 0, 255) and p[3])
    print(f"{stem}: cubos={len(m.cubes)} densidade={density:.1f} usado={used}px magenta={bad} ymin={min(c['f'][1] for c in m.cubes)}")
    print(call("bbmodel_validate", {"file": rel})[:1500])


if __name__ == "__main__":
    for b in (build_r0, build_r1, build_r5):
        emit(b())
