#!/usr/bin/python3
"""Forjado NPCs r2 (missoes), r3 e r4 (moradores), seguindo as figuras 3, 4 e 5 de
docs/concept/ref_raw/forjado_lineup_1.webp.

Reaproveita a pintura/atlas/rig de build_bb_forjado.py (mesma raca, escala e densidade).
Coordenadas do Blockbench: frente = -Z, braco DIREITO = +X (esquerda de quem olha de frente).

  /usr/bin/python3 art/blockbench/build_bb_forjado2.py [r2 r3 r4]
"""
import math, random, sys

sys.dont_write_bytecode = True
from build_bb_forjado import METAL, Model, mx, pal, rig, write

# cores amostradas dos recortes do concept
BASE = {"stone": (156, 153, 142), "stone2": (114, 110, 100), "dark": (58, 53, 47), "iron": (166, 164, 157),
        "copper": (176, 108, 72), "patina": (94, 142, 122), "teal": (106, 150, 130), "leather": (132, 98, 70),
        "leather2": (98, 76, 58), "wood": (124, 82, 52), "moss": (138, 162, 52), "moss2": (108, 134, 40),
        "gold": (186, 150, 96), "core": (79, 224, 232), "core_hi": (228, 255, 255), "cyan": (110, 240, 246), "cyan2": (220, 255, 255), "flask": (214, 126, 70), "tan": (178, 142, 90),
        "stain": [(132, 108, 84), (112, 120, 80)]}
P_R2 = dict(BASE)
P_R3 = dict(BASE, stone=(158, 161, 146), stone2=(110, 113, 100), dark=(46, 50, 40), iron=(158, 160, 156),
            stain=[(106, 122, 60), (92, 96, 66)])
P_R4 = dict(BASE, stone=(112, 114, 106), stone2=(84, 88, 82), dark=(50, 52, 48), iron=(150, 154, 148),
            teal=(116, 168, 146), copper=(198, 122, 78), stain=[(96, 132, 114), (128, 98, 76)])
METAL.update({"teal": (110, 140), "glass": (40, 50)})
P_R2.update(glass=(246, 204, 160), cork=(74, 52, 38), flask=(228, 138, 72))
P_R3.update(mosshi=(214, 232, 126), mossdk=(76, 96, 30))


def box(m, bone, name, x0, x1, y0, y1, z0, z1, mat, **kw):
    m.c(bone, name, (x0, y0, z0), (x1, y1, z1), mat, **kw)


def bar(m, bone, name, p0, p1, w, z0, z1, mat, **kw):
    """caixa inclinada no plano XY, de p0 ate p1 (rotacao em Z)."""
    (ax, ay), (bx, by) = p0, p1
    cx, cy, ln = (ax + bx) / 2, (ay + by) / 2, math.hypot(bx - ax, by - ay)
    ang = -math.degrees(math.atan2(bx - ax, by - ay))
    m.c(bone, name, (cx - w / 2, cy - ln / 2, z0), (cx + w / 2, cy + ln / 2, z1), mat,
        rot=[0, 0, round(ang, 2)], origin=[cx, cy, (z0 + z1) / 2], **kw)


# ---------------------------------------------------------------- decos
def merge(*fs):
    def f(px, gl, w, h, p):
        for g in fs:
            g(px, gl, w, h, p)
    return f


def blot(mat, rects):
    """manchas retangulares de outro metal (fracoes da face), com borda escura de 1 px."""
    def f(px, gl, w, h, p):
        hi, base, sh, out = pal(p[mat])
        for fx0, fy0, fx1, fy1 in rects:
            x0, y0 = round(fx0 * w), round(fy0 * h)
            x1, y1 = max(x0 + 2, round(fx1 * w)), max(y0 + 2, round(fy1 * h))
            for y in range(y0, y1):
                for x in range(x0, x1):
                    if x in (0, w - 1) or y in (0, h - 1):
                        continue
                    edge = (y == y1 - 1 and y1 < h) or (x == x1 - 1 and x1 < w)
                    px(x, y, out if edge else (hi if y == y0 else (sh if y > (y0 + y1) / 2 + 1 else base)))
    return f


def rivets(*pts):
    def f(px, gl, w, h, p):
        for fx, fy in pts:
            x, y = min(w - 2, max(1, round(fx * w))), min(h - 2, max(1, round(fy * h)))
            px(x, y, pal(p["iron"])[0])
            px(x, y + 1, pal(p["dark"])[1])
    return f


def moss(seed, depth=0.45, cover=1.0, mat="moss"):
    """musgo escorrendo: lobulos de alturas diferentes, pingos longos e sombra sob a barra."""
    def f(px, gl, w, h, p):
        rng = random.Random(seed)
        hi, base, sh, _ = pal(p[mat])
        under = pal(p["dark"])[1]
        d = max(2, round(h * depth))
        x, last = 0, -1
        while x < w:
            kind = rng.choice([k for k in (0, 1, 2, 3) if k != last])
            last = kind
            run = (2, 2, 3, 2)[kind]
            n = max(1, round(d * (.2, .6, 1.0, 1.75)[kind])) + rng.randrange(2)
            if rng.random() > cover:
                n = 0
            for i in range(min(run, w - x)):
                m = min(h - 1, n - (1 if kind == 3 and i == 1 else 0) - (1 if i == 2 else 0))
                for y in range(m):
                    px(x + i, y, hi if y == 0 else (base if y < m - 2 else sh))
                if m > 1:
                    px(x + i, m, under)
            x += run
    return f


def moss_top(seed, amount=0.7):
    def f(px, gl, w, h, p):
        rng = random.Random(seed)
        cols = pal(p["moss"])[:3]
        for _ in range(int(w * h * amount / 4) + 1):
            x, y, c = rng.randrange(w), rng.randrange(h), rng.choice(cols)
            for dx, dy in ((0, 0), (1, 0), (0, 1), (1, 1)):
                px(x + dx, y + dy, c)
    return f


def mouth(px, gl, w, h, p):
    for x in range(1, w - 1):
        px(x, h // 2, pal(p["dark"])[3])


def facets(px, gl, w, h, p):
    """rachaduras curtas saindo do cristal (placas facetadas em volta do nucleo)."""
    dk, hi = pal(p["stone2"])[3], pal(p["stone"])[0]
    for sx, sy, dx, dy in ((0, 0, 1, 1), (w - 1, 0, -1, 1), (0, h - 1, 1, -1), (w - 1, h - 1, -1, -1)):
        for k in range(1, max(2, min(w, h) // 3)):
            px(sx + dx * k, sy + dy * k, dk)
            px(sx + dx * k + dx, sy + dy * k, hi)


def halo(fy, rx, ry):
    """engaste escuro em volta do nucleo, anel fino de luz e quatro frestas acesas (rx/ry em px)."""
    def f(px, gl, w, h, p):
        cx, cy = (w - 1) / 2, fy * h - .5
        for y in range(h):
            for x in range(w):
                e = math.hypot((x - cx) / rx, (y - cy) / ry)
                if e < 1:
                    px(x, y, (30, 52, 52))
                elif e < 1.22:
                    gl(x, y, (96, 222, 228))
                elif e < 1.45:
                    px(x, y, (76, 112, 108))
        for dx, dy in ((1, 1), (-1, 1), (1, -1), (-1, -1)):
            for k in range(1, 4):
                gl(round(cx + dx * (rx * .95 + k)), round(cy + dy * (ry * .72 + k)), (96, 222, 228))
    return f


def glass(px, gl, w, h, p):
    """vidro: faixa clara vertical, ponto de brilho e nivel do liquido."""
    hi = (255, 236, 208)
    for x in range(1, w - 1):
        px(x, max(1, round(h * .3)), pal(p["flask"])[0])
    for y in range(1, h - 1):
        px(1, y, hi)
        px(2, y, (250, 186, 128))
    for x, y in ((2, 1), (2, 2), (3, 1)):
        px(x, y, (255, 250, 240))


def crystal(m, y, z, w, h, mat="core"):
    """cristal hexagonal: corpo + losango + nucleo quente, saltado a frente do peito."""
    k = w / 1.414
    box(m, "core", "crystal", -w / 2, w / 2, y - h / 2, y + h / 2, z, z + 1.2, mat)
    box(m, "core", "crystal_pt", -k / 2, k / 2, y + h / 2 - k / 2, y + h / 2 + k / 2, z + .15, z + 1.1, mat,
        rot=[0, 0, 45])
    box(m, "core", "crystal_pb", -k / 2, k / 2, y - h / 2 - k / 2, y - h / 2 + k / 2, z + .15, z + 1.1, mat,
        rot=[0, 0, 45])
    box(m, "core", "crystal_hot", -w * .24, w * .24, y - h * .24, y + h * .3, z - .45, z + .1, "core_hi")


# ================================================================ r2 MISSOES
def build_r2():
    """Crisol (fig. 3): operario esguio, bracos ate o joelho, gancho, mochila com rolo, frascos."""
    m = Model("r2", P_R2)
    rig(m, body_y1=31, head_y0=30, shoulder_x=6.4, arm_y1=30, leg_x=3.7, leg_y1=17, core_y=25, core_z=-4.6)
    for s in (1, -1):
        b = "rightLeg" if s > 0 else "leftLeg"
        stain = blot("moss2", [(.1, .55, .45, .75)] if s > 0 else [(.6, .2, .9, .34)])
        mx(m, s, b, "thigh", 2.2, 5.4, 10.4, 17.2, -3, 2.8, "stone", style="nobolt", deco={"north": stain})
        mx(m, s, b, "thighband", 2, 5.6, 12.4, 13.8, -3.3, 3.1, "leather2")
        mx(m, s, b, "knee", 2.7, 4.9, 8.6, 10.8, -2, 2, "dark")
        mx(m, s, b, "kneepin", 4.6, 5.6, 9, 10.4, -1.1, 1.1, "leather")
        mx(m, s, b, "shin", 2.1, 5.7, 1.8, 9, -3.3, 3, "stone", style="nobolt",
           deco={"north": merge(rivets((.25, .12), (.75, .12)), blot("stone2", [(0, .62, 1, .72)]))})
        mx(m, s, b, "foot", 1.9, 6.1, 0, 2, -4.6, 3.2, "stone2")
        mx(m, s, "body", "hipside", 3.4, 5.6, 16.4, 19, -3.1, 3, "leather2", rz=10, origin=[4, 18, 0])
    # cintura fina e tronco em cunha
    box(m, "body", "pelvis", -4.2, 4.2, 16.4, 19.2, -3.1, 3, "stone", style="nobolt",
        deco={"north": blot("stone2", [(.32, .3, .68, 1)])})
    box(m, "body", "waist", -2.2, 2.2, 19, 21.4, -1.8, 1.8, "dark")
    box(m, "body", "belly", -3.6, 3.6, 20.4, 22.4, -2.8, 2.6, "stone2")
    box(m, "body", "chest", -5.8, 5.8, 22, 30.6, -3.4, 3.2, "stone", style="nobolt", deco={"north": merge(facets, halo(.65, 5.6, 7.4))})
    for s in (1, -1):
        mx(m, s, "body", "pec", 1.9, 5.4, 25.2, 29.8, -4, -3.2, "stone", style="nobolt",
           deco={"north": blot("stone2", [(0, .75, 1, 1)])})
        # alcas de couro com fivela
        mx(m, s, "body", "strap", 3.1, 4.7, 22.8, 31.2, -4.6, -3.9, "leather", rz=-13, origin=[3.9, 27, -4], style="nobolt")
        mx(m, s, "body", "buckle", 2.7, 5.1, 26, 28.2, -5.1, -4.5, "iron", rz=-13, origin=[3.9, 27, -4])
        mx(m, s, "body", "strap_top", 3.2, 4.6, 30.4, 31.4, -4.2, 4, "leather2")
    crystal(m, 25, -4.6, 3, 2.6)
    for s in (1, -1):
        mx(m, s, "body", "bezel", 1.7, 2.6, 23.6, 26.4, -4.1, -3.4, "stone2")
    # mochila + rolo (rolo aparece sobre o ombro -X, direita de quem olha)
    box(m, "body", "pack", -5, 3.4, 22.4, 30.4, 3.2, 6.2, "leather", style="nobolt",
        deco={"south": blot("leather2", [(.1, .45, .9, .9)])})
    box(m, "body", "packflap", -4.4, 2.8, 26.6, 29.8, 6, 6.8, "leather2", deco={"south": rivets((.2, .7), (.8, .7))})
    box(m, "body", "roll", -9.6, 3, 30.6, 34.2, 2.2, 5.8, "tan", style="nobolt")
    for x in (-6.4, -1):
        box(m, "body", "rollband", x, x + 1.4, 30.3, 34.5, 1.9, 6.1, "leather2")
    box(m, "body", "rollend", -10.1, -9.5, 31.4, 33.4, 3, 5, "leather")
    # ombreiras e bracos longos
    for s in (1, -1):
        b = "rightArm" if s > 0 else "leftArm"
        mx(m, s, b, "pauldron", 5.7, 10.6, 27.2, 31.6, -3, 3, "leather", rz=-14, origin=[7, 30, 0], style="nobolt",
           deco={f: rivets((.2, .25), (.75, .25), (.2, .75), (.75, .75)) for f in ("north", "south")})
        mx(m, s, b, "joint", 6, 8, 26.4, 28.6, -1.9, 1.9, "dark")
        mx(m, s, b, "upperarm", 7.2, 10, 19.6, 28, -2.4, 2.4, "stone", style="nobolt")
        mx(m, s, b, "upperband", 7, 10.2, 21.2, 22.6, -2.7, 2.7, "leather2")
        mx(m, s, b, "elbow", 8, 10, 17.8, 20.2, -1.7, 1.7, "dark")
        mx(m, s, b, "forearm", 7.6, 11, 9, 18.2, -2.9, 2.9, "stone", style="nobolt",
           deco={"north": blot("moss2", [(.15, .62, .5, .8)]) if s > 0 else blot("stone2", [(.5, .2, 1, .3)])})
        mx(m, s, b, "bandhi", 7.3, 11.3, 15, 16.4, -3.2, 3.2, "leather2")
        mx(m, s, b, "bandlo", 7.3, 11.3, 10, 11.4, -3.2, 3.2, "leather2")
        mx(m, s, b, "wrist", 8.3, 10.3, 7.8, 9.2, -1.6, 1.6, "dark")
    # gancho na mao direita (+X, esquerda de quem olha)
    box(m, "rightArm", "hook_socket", 7.9, 10.9, 6.4, 8.2, -2.2, 2.2, "stone2", style="nobolt")
    box(m, "rightArm", "hook_shank", 8.6, 10.2, 3, 6.6, -.9, .7, "iron")
    box(m, "rightArm", "hook_bend", 9.4, 13.2, 2, 3.6, -.9, .7, "iron")
    box(m, "rightArm", "hook_tip", 11.8, 13.2, 3.4, 5.8, -.9, .7, "iron")
    # mao articulada (-X)
    box(m, "leftArm", "palm", -11, -7.6, 5.6, 8.2, -2.3, 2.1, "stone2", style="nobolt")
    for k in range(3):
        x = -11 + k * 1.2
        box(m, "leftArm", "finger", x, x + 1.05, 3.2, 5.8, -2.2, .6, "stone")
    box(m, "leftArm", "thumb", -7.8, -6.6, 4.4, 6.8, -2.8, -1.2, "stone")
    # frascos de vidro ambar no braco -X: bojo, ombro, gargalo claro e rolha
    for y0, x0 in ((20.8, -12.8), (10.4, -13.8)):
        cx = x0 + 1.5
        box(m, "leftArm", "flask", x0, x0 + 3, y0, y0 + 3.4, -2.6, .6, "flask", style="nobolt",
            deco={f: glass for f in ("north", "south", "east", "west")})
        box(m, "leftArm", "flaskshoulder", cx - 1, cx + 1, y0 + 3.4, y0 + 4.1, -2, 0, "glass")
        box(m, "leftArm", "flaskneck", cx - .6, cx + .6, y0 + 4.1, y0 + 5.2, -1.6, -.4, "glass")
        box(m, "leftArm", "flaskcork", cx - .85, cx + .85, y0 + 5.2, y0 + 6.3, -1.85, -.15, "cork")
        box(m, "leftArm", "flaskband", x0 - .2, x0 + 3.2, y0 + .7, y0 + 1.5, -2.8, .8, "dark")
    # cabeca alta e estreita, faixa de couro, nariz comprido
    box(m, "head", "neck", -1.8, 1.8, 29.8, 31.4, -2.4, 1.6, "dark")
    box(m, "head", "skull", -3.4, 3.4, 31, 38, -4.6, 1.8, "stone", style="nobolt")
    box(m, "head", "crown", -3, 3, 37.8, 39, -4.2, 1.4, "stone", style="nobolt")
    box(m, "head", "headband", -3.6, 3.6, 35.8, 37.2, -4.9, 2.1, "leather2")
    box(m, "head", "socket", -3, 3, 33.2, 35.8, -4.8, -4.4, "dark")
    for s in (1, -1):
        mx(m, s, "head", "eye", .9, 2.7, 33.6, 35.4, -5.1, -4.6, "cyan")
        mx(m, s, "head", "cheek", 2.2, 3.6, 31, 33.4, -5, -3.8, "stone2")
        mx(m, s, "head", "earbolt", 3.3, 4, 33, 35, -2.4, -.4, "leather2")
    box(m, "head", "nose", -.8, .8, 30.6, 35.9, -6, -4.4, "stone", style="nobolt")
    box(m, "head", "chin", -2.2, 2.2, 30.6, 32.4, -4.9, -4, "stone2", deco={"north": mouth})
    box(m, "head", "nape", -2.4, 2.4, 32, 35, 1.6, 2.4, "stone2")
    return m


# ================================================================ r3 MORADOR (minerador)
def build_r3():
    """Ressoa (fig. 4): bloco de rocha coberto de musgo, cabeca afundada, picareta no ombro."""
    m = Model("r3", P_R3)
    rig(m, body_y1=28, head_y0=26, shoulder_x=7.4, arm_y1=27, leg_x=4.4, leg_y1=13, core_y=21, core_z=-5.6)
    for s in (1, -1):
        b = "rightLeg" if s > 0 else "leftLeg"
        mx(m, s, b, "thigh", 1.8, 7, 8, 13.6, -3.2, 3.2, "stone", style="nobolt",
           deco={"north": moss(10 + s, .6), "east": moss(12 + s, .4), "west": moss(14 + s, .4), "up": moss_top(3)})
        mx(m, s, b, "knee", 2.6, 6, 6.4, 8.4, -2.4, 2.4, "dark")
        mx(m, s, b, "kneerock", 2.6, 6.2, 6.6, 9.4, -4.2, -2.3, "stone2", style="nobolt",
           deco={"north": moss(16 + s, .4)})
        mx(m, s, b, "shin", 1.6, 7.4, 2, 7, -3.5, 3.5, "stone", style="nobolt",
           deco={"north": moss(18 + s, .35, .7), "south": moss(19 + s, .5)})
        mx(m, s, b, "foot", 1.4, 7.8, 0, 2.6, -4.8, 3.9, "stone2", style="nobolt",
           deco={"up": moss_top(4 + s, .5), "north": moss(20 + s, .35, .6)})
        mx(m, s, b, "toecrack", 4.4, 4.9, 0, 1.6, -5, -4.6, "dark")
        mx(m, s, b, "tuft_foot", 6.4, 8, 2.4, 4, -2, -.4, "moss2")
    box(m, "body", "pelvis", -4.8, 4.8, 12.4, 15.4, -3, 3, "stone2", style="nobolt", deco={"north": moss(21, .4, .6)})
    box(m, "body", "belt", -5.2, 5.2, 14.8, 17, -3.6, 3.6, "stone", style="nobolt", deco={"north": moss(22, .5, .5)})
    box(m, "body", "belly", -4.4, 4.4, 16.8, 18.4, -3, 3, "dark")
    box(m, "body", "chest", -7, 7, 18, 27.4, -4.4, 4, "stone", style="nobolt",
        deco={"north": merge(facets, halo(.66, 5, 6.6)), "south": moss(23, .6), "east": moss(24, .5), "west": moss(25, .5), "up": moss_top(6)})
    for s in (1, -1):
        mx(m, s, "body", "pec", 2.3, 6.8, 20, 25.4, -5.4, -4.2, "stone", style="nobolt",
           deco={"north": moss(26 + s, .45, .8)})
        mx(m, s, "body", "bezel", 1.8, 2.9, 19.4, 22.8, -5.1, -4.3, "stone2")
    crystal(m, 21.2, -5.7, 3.2, 2.8)
    # colar de musgo quebrado em tufos de alturas diferentes (tom escuro: a barba fica na frente)
    for x0, x1, y0, y1, mat in ((-5.6, -2.6, 23.2, 26, "moss2"), (-2.8, .4, 24.6, 25.8, "moss2"),
                                (.2, 2.8, 22.8, 25.4, "moss2"), (2.6, 5.6, 24.4, 26.8, "moss")):
        box(m, "body", "collar", x0, x1, y0, y1, -5.8, -3.4, "mossdk")
    for x, y0, y1, w in ((-5.4, 20.2, 23.6, 1.1), (-4.0, 22.2, 23.6, .9), (4.5, 19.6, 24.8, 1.1)):
        box(m, "body", "drip", x, x + w, y0, y1, -5.9, -4.9, "moss" if y0 < 21 else "moss2")
    box(m, "body", "hump", -5.6, 5.6, 21.6, 28.6, 3.6, 6.2, "stone2", style="nobolt",
        deco={"south": moss(30, .55), "up": moss_top(7, 1)})
    box(m, "body", "moss_back", -4, 2.4, 28.4, 29.6, 2.6, 5.6, "moss", deco={"south": moss(31, .5)})
    # franjas penduradas e tufos (volume organico)
    for bone, x, y0, y1, z in (("rightArm", 6.8, 20.8, 23.4, -3.9), ("rightArm", 11, 21.6, 23.4, -3.9),
                               ("leftArm", -8, 21, 23.2, -3.5), ("body", 4.6, 12.8, 15, -4), ("body", -5.2, 13.4, 15, -4)):
        box(m, bone, "hang", x, x + 1.3, y0, y1, z, z + 1.2, "moss2" if y0 % 2 > 1 else "moss")
    for s in (1, -1):
        b = "rightLeg" if s > 0 else "leftLeg"
        mx(m, s, b, "tuft_knee", 3, 4.6, 8.8, 10.6, -4.5, -3, "moss")
    # pedra soldada numa haste (ferramenta velha), atras do ombro +X
    box(m, "body", "peg", 6, 7.2, 27, 34, 3.4, 4.6, "stone2")
    box(m, "body", "pegrock", 5, 8.2, 33.4, 36.4, 2.4, 5.6, "stone", style="nobolt")
    # ombros: penedos
    box(m, "rightArm", "boulder", 6.2, 13.4, 23, 30.8, -3.8, 3.8, "stone", style="nobolt",
        deco={"north": moss(32, .5), "south": moss(33, .5), "east": moss(34, .45), "west": moss(35, .45),
              "up": moss_top(8)})
    box(m, "rightArm", "boulder_top", 7.2, 11.6, 30.4, 32.6, -2.6, 2.8, "stone", style="nobolt",
        deco={"north": moss(36, .6), "up": moss_top(9, 1)})
    box(m, "rightArm", "upperarm", 8, 11.6, 18.6, 24, -2.9, 2.9, "stone2", style="nobolt", deco={"north": moss(37, .5)})
    box(m, "rightArm", "elbow", 8.8, 11, 17.4, 19, -2.1, 2.1, "dark")
    box(m, "rightArm", "forearm", 7.8, 13, 11, 18, -3.5, 3.4, "stone", style="nobolt",
        deco={"north": moss(38, .5), "east": moss(39, .6), "west": moss(40, .4), "up": moss_top(10)})
    box(m, "rightArm", "wrist", 9, 11.6, 9.8, 11.4, -2, 2, "dark")
    box(m, "rightArm", "palm", 8.4, 12.4, 7.8, 10.2, -2.2, 1.8, "stone2", style="nobolt")
    for k in range(3):
        x = 8.4 + k * 1.38
        box(m, "rightArm", "finger", x, x + 1.22, 5.4, 8, -2.2, -.2, "stone")
    box(m, "rightArm", "thumb", 7.2, 8.6, 6.8, 9.4, -2.6, -1, "stone")
    box(m, "rightArm", "drip_arm", 11.9, 13.3, 8.6, 12, -3.9, -2.6, "moss2")
    # braco -X dobrado segurando a picareta no ombro
    box(m, "leftArm", "boulder_l", -13, -6.2, 22.8, 29.8, -3.4, 3.8, "stone2", style="nobolt",
        deco={"north": moss(41, .5), "south": moss(42, .5), "east": moss(43, .45), "west": moss(44, .45),
              "up": moss_top(11)})
    bar(m, "leftArm", "upperarm_l", (-8.8, 24.6), (-11.8, 18.4), 3.4, -2.6, 2.6, "stone2", style="nobolt")
    box(m, "leftArm", "elbow_l", -13.6, -10, 16.8, 19.8, -3.4, 2.2, "dark")
    bar(m, "leftArm", "forearm_l", (-12.4, 17.6), (-11, 24.4), 4.4, -5.4, -1.6, "stone", style="nobolt",
        deco={"north": moss(45, .45), "east": moss(46, .5), "west": moss(47, .5)})
    box(m, "leftArm", "fist", -13.2, -8.8, 23.2, 27.2, -4.8, -.4, "stone", style="nobolt")
    for k in range(3):
        y = 23.5 + k * 1.18
        box(m, "leftArm", "knuckle", -12.6, -9, y, y + 1.05, -5.8, -4.6, "iron")
    box(m, "leftArm", "drip_fore", -13.6, -12.4, 14.6, 18, -4.6, -3.4, "moss2")
    # picareta: cabo do punho ate acima da cabeca; lamina curva perpendicular
    bar(m, "leftArm", "pick_haft", (-16, 20.2), (1.6, 39.4), 1.8, -2.5, -.8, "wood")
    bar(m, "leftArm", "pick_collar", (-.5, 37.1), (1.8, 39.6), 2.6, -2.9, -.5, "iron", style="bolt")
    bar(m, "leftArm", "pick_blade_a", (.2, 37.6), (-2.9, 40.8), 3, -2.3, -1.1, "iron",
        deco={"north": blot("copper", [(.1, .3, .6, .55)])})
    bar(m, "leftArm", "pick_blade_b", (-2.4, 40.4), (-6, 42), 2, -2.2, -1.2, "iron")
    bar(m, "leftArm", "pick_blade_c", (.6, 38.4), (3.2, 34.8), 3, -2.3, -1.1, "iron",
        deco={"north": blot("copper", [(.3, .2, .8, .45)])})
    bar(m, "leftArm", "pick_blade_d", (3.1, 35.4), (4.2, 31.4), 2, -2.2, -1.2, "iron")
    # cabeca afundada entre os ombros
    box(m, "head", "skull", -3.3, 3.3, 26.2, 32.4, -5, 1.4, "stone", style="nobolt",
        deco={"up": moss_top(12, .6), "south": moss(48, .5), "east": moss(49, .35), "west": moss(50, .35)})
    box(m, "head", "socket", -2.8, 2.8, 28.4, 30.4, -5.3, -4.8, "dark")
    for s in (1, -1):
        mx(m, s, "head", "eye", .8, 2.4, 28.8, 30, -5.6, -5.1, "cyan")
        mx(m, s, "head", "cheek", 2.6, 3.6, 26.4, 28.6, -5.5, -4.6, "stone2")
    box(m, "head", "brow", -3.6, 3.6, 30.3, 31.9, -5.9, -4.4, "stone", style="nobolt")
    box(m, "head", "nose", -.6, .6, 28.2, 30.5, -5.8, -5, "stone2")
    box(m, "head", "jaw", -2.6, 2.6, 26, 28.4, -5.5, -4.4, "stone2", deco={"north": mouth})
    # barba de musgo em mechas desiguais, na frente do colar
    for x0, x1, y0, y1, z, mat in ((-2.4, 2.4, 25.9, 26.9, -6.9, "mosshi"), (-2.6, -1.5, 24.4, 26.0, -6.7, "mosshi"),
                                   (-1.5, -.5, 23.0, 26.0, -6.9, "mosshi"), (-.5, .5, 22.2, 26.0, -6.7, "moss"),
                                   (.5, 1.5, 23.8, 26.0, -6.9, "mosshi"), (1.5, 2.3, 25.0, 26.0, -6.6, "moss")):
        box(m, "head", "beard", x0, x1, y0, y1, z, -5.3, mat)
    box(m, "head", "mosscap", -1.2, 3.6, 32.1, 33.2, -5.2, -.4, "moss", deco={"north": moss(52, .9)})
    box(m, "head", "tuft_head", -3, -1.6, 32.2, 33.8, -1, .4, "moss2")
    for bone, x, y0, y1, z, mat in (("rightArm", 9.2, 21.6, 23.2, -4.1, "moss"), ("leftArm", -11.6, 20.4, 23, -3.7, "moss"),
                                    ("leftArm", -7.6, 21.8, 23, -3.7, "moss2"), ("rightArm", 8.2, 9.4, 11.3, -3.8, "moss")):
        box(m, bone, "drip_edge", x, x + 1.1, y0, y1, z, z + .9, mat)
    box(m, "rightArm", "tuft_sh", 10, 11.6, 32.4, 34.2, -.8, .8, "moss2")
    return m


# ================================================================ r4 MORADOR (estudante)
def build_r4():
    """Bigorna (fig. 5): esguio, mosaico de cobre e verdete, peito aberto com cristal grande, cabeca inclinada."""
    m = Model("r4", P_R4)
    rig(m, body_y1=30, head_y0=30.4, shoulder_x=5.8, arm_y1=29.4, leg_x=3.9, leg_y1=16, core_y=24, core_z=-3.8)
    for s in (1, -1):
        b = "rightLeg" if s > 0 else "leftLeg"
        a = [(0, .0, .55, .45)] if s > 0 else [(.45, .5, 1, 1)]
        c = [(.4, .55, 1, 1)] if s > 0 else [(0, 0, .6, .4)]
        mx(m, s, b, "hipjoint", 2.4, 4.4, 14.2, 16.4, -1.1, 1.1, "dark")
        mx(m, s, b, "thigh", 2.2, 5.6, 9.6, 14.6, -2.1, 1.9, "teal", style="nobolt",
           deco={"north": merge(blot("copper", a), rivets((.75, .8))), "east": blot("copper", c),
                 "west": blot("copper", c), "south": blot("copper", a)})
        mx(m, s, b, "knee", 2.9, 4.9, 7.8, 10, -1.1, 1.1, "dark")
        mx(m, s, b, "kneedisc", 2.7, 5.1, 8, 9.8, -1.6, -.9, "iron")
        mx(m, s, b, "shin", 2.1, 5.9, 2.4, 8.2, -2.4, 2.1, "teal", style="nobolt",
           deco={"north": merge(blot("copper", c), rivets((.2, .15))), "east": blot("copper", a),
                 "west": blot("copper", a), "south": blot("copper", c)})
        mx(m, s, b, "ankle", 3.1, 4.7, 1.4, 2.8, -.9, .9, "dark")
        mx(m, s, b, "foot", 2.1, 6.3, 0, 1.8, -3.2, 2, "stone", style="nobolt")
    box(m, "body", "pelvis", -4, 4, 14.8, 17.4, -2.4, 2.4, "teal", style="nobolt",
        deco={"north": blot("copper", [(.55, 0, 1, .7)]), "south": blot("copper", [(0, 0, .4, 1)])})
    box(m, "body", "pelvis_tip", -1.8, 1.8, 13.4, 15, -2.6, 1.6, "teal", style="nobolt")
    box(m, "body", "spine", -1.4, 1.4, 17.2, 20.2, -.8, 1.4, "dark")
    box(m, "body", "vertebra", -2.2, 2.2, 18, 19.2, -1.4, 1.8, "stone2")
    # caixa toracica aberta: costas + moldura em degraus ao redor do cristal
    box(m, "body", "chestback", -5.2, 5.2, 20.2, 29.4, -1.4, 3, "stone", style="nobolt")
    box(m, "body", "cavity", -3.6, 3.6, 20.8, 28, -2, -1.3, "dark", deco={"north": halo(.5, 8.4, 10)})
    box(m, "body", "frame_b", -3.2, 3.2, 19.4, 21, -3.6, -1, "stone", style="nobolt")
    box(m, "body", "frame_t", -3.6, 3.6, 28, 30, -3.6, -1, "stone", style="nobolt")
    for s in (1, -1):
        mx(m, s, "body", "frame_s", 3.4, 5.6, 21.4, 28.4, -3.6, -1, "stone", style="nobolt")
        mx(m, s, "body", "frame_stepb", 2.4, 3.6, 20.6, 22.2, -4, -2, "stone2")
        mx(m, s, "body", "frame_stept", 2.6, 3.8, 26.6, 28.4, -4, -2, "stone2")
    crystal(m, 24.4, -3.4, 4, 3.6)
    box(m, "core", "shard_a", -2.9, -1.4, 22.4, 25, -2.9, -1.8, "core", rot=[0, 0, 14])
    box(m, "core", "shard_b", 1.3, 2.8, 23.6, 26.6, -2.9, -1.8, "core", rot=[0, 0, -18])
    box(m, "core", "facet_a", -1.6, -.2, 22.8, 24.4, -4.3, -3.4, "core_hi", rot=[0, 0, 30])
    box(m, "core", "facet_b", .4, 1.6, 25, 26.4, -4.2, -3.4, "core_hi", rot=[0, 0, -25])
    # placas soltas sobre o peito (+X) e costas
    box(m, "body", "plate_hi", 2.4, 6.4, 27, 30.2, -4.8, -3.4, "copper", style="nobolt",
        deco={"north": merge(blot("teal", [(.5, 0, 1, .5)]), rivets((.15, .2), (.8, .72)))})
    box(m, "body", "plate_lo", 4, 6.2, 24.4, 27.4, -4.6, -3.3, "copper", deco={"north": rivets((.5, .6))})
    box(m, "body", "plate_back", -4, 4, 22, 29, 2.6, 3.8, "teal", style="nobolt",
        deco={"south": merge(blot("copper", [(0, 0, .45, .5), (.55, .55, 1, 1)]), rivets((.8, .15), (.15, .8)))})
    for y in (18.2, 20.6):
        box(m, "body", "backbone", -1, 1, y, y + 1.6, 2.2 if y > 20 else 1.4, 4.4 if y > 20 else 2.6, "stone2")
    # ombros desiguais
    box(m, "rightArm", "shoulder_r", 5.6, 10, 26.2, 30.4, -2.8, 2.8, "teal", style="nobolt",
        rot=[0, 0, -10], origin=[6, 29, 0],
        deco={"north": merge(blot("copper", [(.5, .5, 1, 1)]), rivets((.15, .2), (.15, .7))),
              "up": blot("copper", [(0, 0, .5, 1)]), "south": blot("copper", [(0, 0, .5, .5)]),
              "east": blot("copper", [(.4, 0, 1, .5)]), "west": blot("copper", [(.4, 0, 1, .5)])})
    box(m, "leftArm", "shoulder_l", -10, -5.4, 27.4, 32, -3, 3, "copper", style="nobolt",
        rot=[0, 0, 14], origin=[-6, 29, 0],
        deco={"north": merge(blot("teal", [(0, .65, .55, 1)]), rivets((.2, .2), (.75, .2))),
              "south": blot("teal", [(.4, .4, 1, 1)]), "east": blot("teal", [(0, .5, 1, 1)]),
              "west": blot("teal", [(0, .5, 1, 1)])})
    # bracos segmentados, finos e longos
    for s in (1, -1):
        b = "rightArm" if s > 0 else "leftArm"
        a = [(0, 0, 1, .38)] if s > 0 else [(0, .55, .6, 1)]
        c = [(.35, .5, 1, 1)] if s > 0 else [(0, 0, .65, .4)]
        mx(m, s, b, "joint", 5, 7.4, 26, 28.4, -1.2, 1.2, "dark")
        mx(m, s, b, "upperarm", 6.4, 9.2, 20.8, 27, -1.5, 1.5, "teal", style="nobolt",
           deco={f: blot("copper", a) for f in ("north", "south", "east", "west")})
        mx(m, s, b, "elbow", 7.2, 9.2, 19, 21.2, -1.1, 1.1, "dark")
        mx(m, s, b, "elbowdisc", 9, 9.9, 19.3, 20.9, -.8, .8, "iron")
        mx(m, s, b, "forearm", 6.8, 10.4, 11.4, 19.4, -1.9, 1.9, "teal", style="nobolt",
           deco={"north": merge(blot("copper", c), rivets((.2, .12))), "east": blot("copper", a),
                 "west": blot("copper", a), "south": blot("copper", c)})
        mx(m, s, b, "cuff", 6.6, 10.6, 17.6 if s > 0 else 12.2, 19 if s > 0 else 13.6, -2.1, 2.1, "copper",
           style="bolt")
        mx(m, s, b, "wrist", 7.6, 9.6, 10.2, 11.6, -1, 1, "dark")
        mx(m, s, b, "palm", 7, 10.2, 8.4, 10.4, -1.5, 1.2, "iron")
        for k in range(3):
            x = 7 + k * 1.12
            mx(m, s, b, "finger", x, x + .98, 6, 8.6, -1.6, 0, "stone")
        mx(m, s, b, "thumb", 6, 7.2, 7.2, 9.6, -2.1, -.7, "stone")
    # cabeca inclinada em mosaico (sobe para -X, direita de quem olha)
    tilt, o = [0, 0, -12], [0, 31.4, -1]

    def h(name, x0, x1, y0, y1, z0, z1, mat, **kw):
        box(m, "head", name, x0, x1, y0, y1, z0, z1, mat, rot=tilt, origin=o, **kw)
    box(m, "head", "neck", -1.3, 1.3, 29.4, 32, -1.6, 1, "dark")
    h("skull", -3.4, 3.4, 31.6, 38.2, -3.8, 2, "teal", style="nobolt",
      deco={"north": blot("copper", [(0, .72, .3, 1)]), "up": blot("copper", [(.5, 0, 1, 1)]),
            "south": blot("copper", [(0, 0, .5, .45), (.55, .6, 1, 1)]),
            "east": blot("copper", [(.3, .55, 1, 1)]), "west": blot("copper", [(0, 0, .7, .5)])})
    h("cap_copper", -3.8, -.4, 36.4, 39.6, -4.3, 2.3, "copper", style="nobolt")
    h("crest_teal", -.6, 2.2, 37.9, 39.2, -4, 1.2, "teal", style="nobolt")
    for s in (1, -1):
        h("socket", .4 if s > 0 else -3, 3 if s > 0 else -.4, 33.8, 36.4, -4.1, -3.7, "dark")
        h("eye", .8 if s > 0 else -2.6, 2.6 if s > 0 else -.8, 34.2, 36, -4.45, -4, "cyan")
    h("bridge", -.5, .5, 33.4, 37.4, -4.6, -3.7, "teal", style="nobolt")
    h("jaw", -2.6, 2.6, 31.2, 33.2, -4.6, -2.6, "copper", style="nobolt", deco={"north": mouth})
    h("ear_l", -4.2, -3.2, 33.2, 36, -2.2, .4, "stone2")
    h("ear_r", 3.2, 4.2, 33.6, 35.8, -2.2, .4, "stone2")
    return m


if __name__ == "__main__":
    for role in (sys.argv[1:] or ["r2", "r3", "r4"]):
        write({"r2": build_r2, "r3": build_r3, "r4": build_r4}[role](), role)
