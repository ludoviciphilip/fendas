#!/usr/bin/env python3
"""Fonte dos NPCs do Santuario: Mercador (npc_herdeiro_r0) e Oraculo (npc_ventano_r1),
seguindo as figuras de docs/concept/ref_raw/{herdeiro,ventano}_lineup_1.webp.

Geometria propria (nao usa o nucleo humanoide dos geradores) + pintura pixel a pixel,
gravadas direto no .bbmodel. Frente = -Z, direita do personagem = -X, 2 px por unidade.
Rodar: /usr/bin/python3 art/blockbench/build_npc_santuario.py
"""
import base64, io, json, math, uuid
from pathlib import Path

from PIL import Image

HERE = Path(__file__).resolve().parent
SIZE, PPU = 256, 2
FACES = ("north", "south", "east", "west", "up", "down")


def hexc(h):
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def tone(c, f):
    """f<0 escurece puxando para o azul/roxo; f>0 clareia puxando para o amarelo."""
    if f >= 0:
        t = (255, 244, 214)
    else:
        t, f = (22, 14, 30), -f
    return tuple(round(c[i] + (t[i] - c[i]) * f) for i in range(3))


# ---------------------------------------------------------------- materiais
# cada material: f(face, u, v, W, H) -> (r,g,b) | ((r,g,b), True=brilha)

def _band(c, face, u, v, W, H, outline=True):
    if face == "up":
        col = tone(c, .14)
    elif face == "down":
        col = tone(c, -.30)
    else:
        t = v / max(1, H - 1)
        col = tone(c, .12) if t < .22 else (c if t < .68 else tone(c, -.14))
    if outline and W > 3 and H > 3:
        if v == H - 1 or u in (0, W - 1):
            col = tone(col, -.26)
        elif v == 0:
            col = tone(col, .12)
    return col


def flat(h, outline=True):
    c = hexc(h)
    return lambda f, u, v, W, H: _band(c, f, u, v, W, H, outline)


def cloth(h):
    """pano: dobras verticais largas e regulares."""
    c = hexc(h)
    def p(f, u, v, W, H):
        col = _band(c, f, u, v, W, H)
        if f not in ("up", "down") and W > 5 and v > H * .25 and 0 < u < W - 1:
            if u % 6 == 3:
                col = tone(col, -.16)
            elif u % 6 == 4:
                col = tone(col, .08)
        return col
    return p


def linen(h):
    c = hexc(h)
    def p(f, u, v, W, H):
        col = _band(c, f, u, v, W, H)
        if v % 3 == 2 and 0 < u < W - 1:
            col = tone(col, -.07)
        return col
    return p


def leather(h, stitch="d9b878"):
    """couro com costura tracejada a 1 px da borda."""
    c, s = hexc(h), hexc(stitch)
    def p(f, u, v, W, H):
        col = _band(c, f, u, v, W, H)
        if W > 6 and H > 6 and f not in ("up", "down"):
            if (u in (2, W - 3) and 2 <= v <= H - 3 and v % 3) or (v in (2, H - 3) and 2 <= u <= W - 3 and u % 3):
                col = tone(s, -.1 if v > H * .6 else .0)
        return col
    return p


def metal(h):
    c = hexc(h)
    def p(f, u, v, W, H):
        col = _band(c, f, u, v, W, H)
        if W > 2 and H > 2 and (u + v) in (2, 3):
            col = tone(c, .55)
        return col
    return p


def wood(h):
    c = hexc(h)
    def p(f, u, v, W, H):
        col = _band(c, f, u, v, W, H, outline=W > 3)
        if (v + (u % 2) * 3) % 7 == 0:
            col = tone(col, -.24)
        elif u == 0:
            col = tone(col, .14)
        return col
    return p


def weave(h, band):
    """aba/copa de palha trancada com fita."""
    c = hexc(h)
    def p(f, u, v, W, H):
        col = _band(c, f, u, v, W, H)
        if ((u // 2 + v // 2) % 2 == 0) and 0 < u < W - 1:
            col = tone(col, -.13)
        return col
    return p


def roll(h, strap="3a2618"):
    """rolo de cobertor: listras + correias; pontas em espiral."""
    c, s = hexc(h), hexc(strap)
    def p(f, u, v, W, H):
        if f in ("east", "west"):
            r = min(u, v, W - 1 - u, H - 1 - v)
            return tone(c, (.16, -.3, .06, -.22, .1)[min(r, 4)])
        col = _band(c, f, u, v, W, H)
        if W > 12:
            if u in (5, 6, W - 7, W - 6):
                return tone(s, .1 if u in (5, W - 7) else -.1)
            if u % 9 == 1:
                col = tone(col, .22)
        return col
    return p


def hair(h, gray=None):
    c = hexc(h)
    g = hexc(gray) if gray else None
    def p(f, u, v, W, H):
        col = _band(c, f, u, v, W, H)
        k = (u * 3 + (v // 3)) % 7
        if k == 0:
            col = tone(col, -.22)
        elif k == 3:
            col = tone(g, -.05) if g else tone(col, .18)
        if v == H - 1 and u % 2:
            col = tone(col, -.3)
        return col
    return p


def feathers(h, tip=None):
    """fileiras escalonadas de penas com ponta clara e raque."""
    c = hexc(h)
    t = hexc(tip) if tip else tone(c, .35)
    def p(f, u, v, W, H):
        if f == "up":
            return tone(c, .15 if (u // 3 + v // 2) % 2 else .02)
        row = v // 4
        x = (u + (row % 2) * 2) % 4
        y = v % 4
        col = tone(c, .10 if row % 2 == 0 else -.04)
        if y == 3:
            col = t if x in (1, 2) else tone(c, -.42)
        elif y == 2:
            col = tone(col, -.30) if x == 0 else tone(t, -.22) if x == 1 else col
        elif x == 0:
            col = tone(col, -.30)
        elif x == 2:
            col = tone(col, .14)
        if f == "down":
            col = tone(col, -.25)
        return col
    return p


def plume(h, tipc):
    """pena isolada: raque clara no meio, barbas em diagonal."""
    c, t = hexc(h), hexc(tipc)
    def p(f, u, v, W, H):
        base = t if v < H * .28 else c
        col = base
        mid = (W - 1) / 2
        if W > 3 and abs(u - mid) < .6:
            col = tone(base, .45)
        elif (v + int(abs(u - mid))) % 3 == 0:
            col = tone(base, -.24)
        if u in (0, W - 1) and W > 3:
            col = tone(base, -.38)
        if v == H - 1:
            col = tone(col, -.3)
        return col
    return p


def back_feather(h, tipc, body):
    """pena das costas: base lisa, haste clara de 1 px, faixa e ponta creme."""
    c, t = hexc(h), hexc(tipc)

    def p(f, u, v, W, H):
        base = c if body and v < H - 2 else t
        col = tone(base, -.12) if u in (0, W - 1) and W > 2 else base
        if body and u == W // 2:
            col = tone(t, -.08) if v < H - 2 else tone(t, -.3)
        return tone(col, .1) if f == "up" else col
    return p


def pixmap(rows, pal, glow="", base=None):
    """arte desenhada a mao; '.' = material base."""
    def p(f, u, v, W, H):
        ch = rows[min(v * len(rows) // H, len(rows) - 1)]
        ch = ch[min(u * len(ch) // W, len(ch) - 1)]
        if ch == ".":
            return base(f, u, v, W, H)
        col = hexc(pal[ch])
        return (col, True) if ch in glow else col
    return p


def per(default, **faces):
    return lambda f, u, v, W, H: faces.get(f, default)(f, u, v, W, H)


# ---------------------------------------------------------------- modelo
class Model:
    def __init__(self):
        self.bones, self.cubes = {}, []

    def bone(self, name, parent, pivot):
        self.bones[name] = (parent, list(pivot))

    def box(self, bone, name, frm, to, paint, rot=None, pivot=None):
        assert all(b > a for a, b in zip(frm, to)), name
        self.cubes.append(dict(bone=bone, name=name, frm=list(frm), to=list(to), paint=paint,
                               rot=rot, pivot=pivot))

    def pair(self, bones, name, frm, to, paint, rot=None, pivot=None):
        """cubo do lado direito (x<0) + espelho no esquerdo."""
        self.box(bones[0], name + "_r", frm, to, paint, rot, pivot)
        self.box(bones[1], name + "_l", (-to[0], frm[1], frm[2]), (-frm[0], to[1], to[2]), paint,
                 [rot[0], -rot[1], -rot[2]] if rot else None,
                 [-pivot[0], pivot[1], pivot[2]] if pivot else None)


def face_px(c, f):
    dx, dy, dz = (c["to"][i] - c["frm"][i] for i in range(3))
    w, h = {"north": (dx, dy), "south": (dx, dy), "east": (dz, dy), "west": (dz, dy),
            "up": (dx, dz), "down": (dx, dz)}[f]
    return max(1, round(w * PPU)), max(1, round(h * PPU))


def pack(m):
    rects = sorted(((face_px(c, f), i, f) for i, c in enumerate(m.cubes) for f in FACES),
                   key=lambda r: (-r[0][1], -r[0][0], r[1], r[2]))
    free = [[0, 0, SIZE]]  # skyline: x, y, largura
    out = {}
    for (w, h), i, f in rects:
        pw, ph = w + 1, h + 1
        best = None
        for k, (x, _, _) in enumerate(free):
            if x + pw > SIZE:
                continue
            y, left, j = 0, pw, k
            while left > 0:
                y = max(y, free[j][1]); left -= free[j][2]; j += 1
            if y + ph <= SIZE and (best is None or (y, x) < best[:2]):
                best = (y, x, k)
        if best is None:
            raise SystemExit(f"atlas cheio em {m.cubes[i]['name']}")
        y, x, k = best
        out[(i, f)] = (x, y, w, h)
        new, end = [x, y + ph, pw], x + pw
        rest = []
        for sx, sy, sw in free:
            if sx + sw <= x or sx >= end:
                rest.append([sx, sy, sw])
                continue
            if sx < x:
                rest.append([sx, sy, x - sx])
            if sx + sw > end:
                rest.append([end, sy, sx + sw - end])
        free = sorted(rest + [new])
    return out


def data_url(img):
    b = io.BytesIO(); img.save(b, "PNG")
    return "data:image/png;base64," + base64.b64encode(b.getvalue()).decode()


def write(m, stem, metals=()):
    path = HERE / "npc" / f"{stem}.bbmodel"
    old = json.loads(path.read_text())
    uid = lambda *a: str(uuid.uuid5(uuid.NAMESPACE_URL, "/".join((stem,) + a)))
    rects = pack(m)
    color = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    glow = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    mer = Image.new("RGBA", (SIZE, SIZE), (0, 0, 200, 255))
    elements, names = [], set()
    for i, c in enumerate(m.cubes):
        assert c["name"] not in names, c["name"]
        names.add(c["name"])
        faces = {}
        for f in FACES:
            x, y, w, h = rects[(i, f)]
            for v in range(h):
                for u in range(w):
                    col = c["paint"](f, u, v, w, h)
                    lit = len(col) == 2
                    if lit:
                        col = col[0]
                    color.putpixel((x + u, y + v), col + (255,))
                    if lit:
                        glow.putpixel((x + u, y + v), col + (255,))
                    is_metal = c["name"].startswith(metals) if metals else False
                    mer.putpixel((x + u, y + v), (170 if is_metal else 0, 255 if lit else 0,
                                                  90 if is_metal else 200, 255))
            faces[f] = {"uv": [x, y, x + w, y + h], "texture": 0}
        e = {"uuid": uid("cube", c["name"]), "name": c["name"], "type": "cube",
             "origin": c["pivot"] or m.bones[c["bone"]][1], "color": 0, "from": c["frm"], "to": c["to"],
             "box_uv": False, "faces": faces}
        if c["rot"]:
            if c["pivot"] is None:
                e["origin"] = [(a + b) / 2 for a, b in zip(c["frm"], c["to"])]
            e["rotation"] = c["rot"]
        elements.append(e)

    tmpl = old["groups"][0]
    groups = [dict(tmpl, uuid=uid("bone", n), name=n, origin=p) for n, (_, p) in m.bones.items()]

    def node(n):
        kids = [node(k) for k, (par, _) in m.bones.items() if par == n]
        kids += [uid("cube", c["name"]) for c in m.cubes if c["bone"] == n]
        return {"uuid": uid("bone", n), "isOpen": False, "children": kids}

    old["elements"], old["groups"], old["outliner"] = elements, groups, [node("root")]
    old["resolution"] = {"width": SIZE, "height": SIZE}
    old["visible_box"] = [3, 4, 1.5]
    for t, img, suffix in zip(old["textures"], (color, glow, mer), ("", "_glow", "_mer")):
        t.update(width=SIZE, height=SIZE, uv_width=SIZE, uv_height=SIZE, source=data_url(img))
        img.save(HERE / "textures" / f"{stem}{suffix}.png")
    path.write_text(json.dumps(old, indent=1))
    print(stem, "cubos:", len(elements), "altura do atlas usada:",
          max(y + h for _, y, _, h in rects.values()))


# ---------------------------------------------------------------- pecas comuns
def skeleton(m):
    m.bone("root", None, (0, 0, 0))
    m.bone("body", "root", (0, 22.5, 0))
    m.bone("head", "body", (0, 23, 0))
    m.bone("rightArm", "body", (-6, 21, 0))
    m.bone("leftArm", "body", (6, 21, 0))
    m.bone("rightLeg", "root", (-2.5, 11, 0))
    m.bone("leftLeg", "root", (2.5, 11, 0))


def worn(base, dark=-.16, light=.10):
    """manchas de uso em blocos 2x2, posicionadas a mao (padrao fixo)."""
    spots = {(1, 2): dark, (4, 0): light, (2, 5): light, (6, 4): dark, (0, 7): dark, (5, 8): light}
    def p(f, u, v, W, H):
        col = base(f, u, v, W, H)
        k = spots.get(((u // 2) % 7, (v // 2) % 9))
        if k and len(col) == 3 and 0 < u < W - 1 and v < H - 1:
            col = tone(col, k)
        return col
    return p


def laces(h, lace="d8b47a"):
    base, l = leather(h), hexc(lace)
    def p(f, u, v, W, H):
        if f == "north" and W >= 7:
            m = W // 2
            if 1 <= v <= H - 3 and abs(u - m) == abs((v % 4) - 2):
                return l
        return base(f, u, v, W, H)
    return p


def bracer(h):
    base = leather(h)
    def p(f, u, v, W, H):
        if v % 4 == 1 and f not in ("up", "down"):
            return tone(hexc(h), .22)
        if v % 4 == 2 and f not in ("up", "down"):
            return tone(hexc(h), -.35)
        return base(f, u, v, W, H)
    return p


def hide_apron(h, light):
    """couro continuo do avental: sem contorno horizontal nem costura, so as bordas laterais."""
    c, l = hexc(h), hexc(light)
    lit = {(1, 1), (2, 1), (1, 2), (8, 5), (9, 5), (4, 8), (5, 8)}

    def p(f, u, v, W, H):
        if f in ("up", "down"):
            return tone(c, .1 if f == "up" else -.3)
        col = l if (u % 13, v % 11) in lit else c
        if u in (0, W - 1):
            col = tone(c, -.26)
        elif u == 1:
            col = tone(col, .08)
        return col
    return p


# ================================================================ MERCADOR
def mercador():
    m = Model()
    skeleton(m)
    m.bone("lantern", "body", (3.5, 15, 10.2))
    legs = ("rightLeg", "leftLeg")

    SKIN, HAIR = "c89674", "3f2a1e"
    skin = flat(SKIN)
    shirt = worn(linen("b89678"))
    apron = hide_apron("7c5640", "9c6e50")
    apron_d = hide_apron("70492f", "9c6e50")
    belt = leather("4a2c1c", "a8804c")
    brass = metal("b9a77a")
    canvas = worn(leather("80694f", "b8a472"))
    canvas_d = worn(leather("66533e", "a08c5c"))
    pants = cloth("3f3a28")
    boot = worn(leather("6e4a30", "b08456"))

    # pernas curtas e grossas, botas pesadas
    m.pair(legs, "calca", (-4.6, 5, -2.2), (-0.4, 11.4, 2.2), pants)
    m.pair(legs, "bota", (-4.8, 0, -2.5), (-0.3, 4, 2.5), boot)
    m.pair(legs, "biqueira", (-4.7, 0, -3.8), (-0.5, 2.6, -2.5), worn(leather("5e3d28")))
    m.pair(legs, "cano", (-5.0, 3.6, -2.7), (-0.2, 5.4, 2.7), leather("8a6040"))

    # tronco largo
    m.box("body", "quadril", (-5, 10.4, -2.6), (5, 13.4, 2.6), pants)
    lace_v = pixmap([".v...v.", ".v.k.v.", "..v.v..", "..vkv..", "...v...", ".......", ".......", "......."],
                    {"v": "8e6a57", "k": "413028"}, base=flat("b89678", False))
    m.box("body", "camisa", (-5.2, 13, -2.8), (5.2, 22.6, 2.8), shirt)
    m.box("body", "gola_cordao", (-1.8, 18.8, -3.1), (1.8, 22.6, -2.8), lace_v)
    m.pair(("body", "body"), "ombro", (-6.0, 20.2, -2.6), (-4.6, 22.8, 2.6), shirt)

    # avental de couro: peitilho, bolso, alcas, cinto, saia longa esfarrapada
    m.box("body", "av_peito", (-3.6, 13.4, -3.6), (3.6, 19.4, -2.8), apron)
    m.box("body", "av_bolso", (-2.4, 15.2, -4.0), (2.4, 18.2, -3.6), leather("875b40", "c8986a"))
    m.pair(("body", "body"), "av_alca", (-3.6, 19.4, -3.45), (-2.3, 22.8, -2.75), belt)
    m.pair(("body", "body"), "av_rebite", (-3.5, 18.6, -3.95), (-2.5, 19.6, -3.55), brass)
    m.box("body", "av_saia", (-4.6, 8.2, -4.0), (4.6, 13.4, -2.9), apron)
    m.box("body", "av_barra", (-4.4, 5.4, -4.1), (4.4, 8.2, -3.3), apron_d)
    for n, x, w, y in (("a", -4.4, 1.8, 4.4), ("b", -1.4, 1.4, 4.8), ("c", 1.2, 2.2, 4.2)):
        m.box("body", f"av_rasgo_{n}", (x, y, -4.05), (x + w, 5.4, -3.4), apron_d)
    m.box("body", "cinto", (-5.5, 12.6, -4.35), (5.5, 14.3, 3.1), belt)
    m.box("body", "fivela", (-1.1, 12.1, -4.85), (1.5, 14.7, -4.35),
          pixmap(["bbbbb", "bdddb", "bdbbb", "bdddb", "bbbbb"], {"b": "c9b88a", "d": "3a2616"}))
    m.box("body", "cinto_ponta", (-2.8, 10, -4.6), (-1.6, 12.8, -4.0), belt)
    m.box("body", "bolsa", (-6.0, 9.4, -3.9), (-3.6, 13, -2.2), leather("5a3822", "a8804c"))
    m.box("body", "bolsa_tampa", (-6.1, 11.8, -4.1), (-3.5, 13.4, -2.2), leather("6e482c", "c09a60"))

    # bracos: manga arregacada, antebraco, bracadeira, mao grande
    for bone, sx, fx in (("rightArm", -1, 40), ("leftArm", 1, 24)):
        def X(a, b):
            return (min(a * sx, b * sx), max(a * sx, b * sx))
        side = "r" if sx < 0 else "l"
        def box(n, a, b, y0, y1, z0, z1, paint, rot=None, pivot=None):
            x0, x1 = X(a, b)
            m.box(bone, f"{n}_{side}", (x0, y0, z0), (x1, y1, z1), paint, rot, pivot)
        piv = [sx * 7.4, 17.4, 0]
        box("manga", 5.3, 8.8, 18, 22.2, -1.9, 1.9, shirt)
        box("manga_dobra", 5.2, 9.2, 16.6, 18.4, -2.1, 2.1, linen("cbb092"))
        box("antebraco", 6.2, 8.8, 14.2, 17, -1.3, 1.3, skin, [fx, 0, 0], piv)
        box("bracadeira", 6.0, 9.0, 12, 14.8, -1.6, 1.6, bracer("5a3620"), [fx, 0, 0], piv)
        box("mao", 6.0, 9.0, 9.6, 12.2, -1.8, 1.6, flat("dca884"), [fx, 0, 0], piv)

    # cajado de caminhada na mao direita do personagem
    wd = wood("5c3c24")
    m.box("rightArm", "cajado_baixo", (-8.4, 0, -5.9), (-7.3, 7, -4.8), wd)
    m.box("rightArm", "cajado_meio", (-8.2, 6.6, -5.8), (-7.1, 13, -4.7), wd)
    m.box("rightArm", "cajado_cabo", (-8.4, 12.6, -6), (-7, 15.4, -4.6), wd)

    # cesto de cobre pendurado ao lado
    copper = worn(metal("a9592c"), -.22, .16)
    hole = pixmap(["cccccccc", "cddddddc", "cdkkkkdc", "cdkkkkdc", "cddddddc", "cccccccc"],
                  {"c": "d98a50", "d": "6a3418", "k": "3a1c0e"})
    m.box("body", "cesto", (6.5, 4.6, -2.6), (11.9, 9.0, 2.4), per(copper, up=hole))
    m.box("body", "cesto_borda", (6.3, 8.2, -2.8), (12.1, 9.0, -2.4), metal("c9784a"))
    wire = metal("6c6860")
    m.box("body", "alca_fora", (11.1, 9, -0.4), (11.6, 14.4, 0.2), wire)
    m.box("body", "alca_dentro", (7.0, 9, -0.4), (7.5, 14.4, 0.2), wire)
    m.box("body", "alca_topo", (7.0, 14.4, -0.4), (11.6, 15, 0.2), wire)
    m.box("body", "alca_gancho", (7.0, 14.4, -0.2), (7.6, 15, 4.0), leather("4a2c1c"))

    # mochila alta verde-oliva, rolo por cima
    m.box("body", "moc", (-6.6, 11.4, 3), (6.6, 25, 9), canvas)
    m.box("body", "moc_tampa", (-6.9, 21.2, 3.1), (6.9, 25.6, 9.5), canvas_d)
    m.box("body", "moc_bolso_tras", (-4, 12.4, 9), (4, 18, 10.4), canvas_d)
    for n, x in (("a", 6.6), ("b", -9.0)):
        m.box("body", f"moc_bolso_{n}", (x, 12.6, 3.6), (x + 2.4, 18.6, 8.2), canvas)
        m.box("body", f"moc_bolso_{n}_tampa", (x - .15, 17.2, 3.4), (x + 2.55, 19.4, 8.4), canvas_d)
    m.box("body", "rolo", (-8.2, 25.4, 3.4), (10.4, 30, 8), roll("9a8458", "4a3018"))
    m.box("body", "rolo_ponta", (10.4, 26.2, 4.2), (11.2, 29.2, 7.2), roll("b09a6a"))
    m.pair(("body", "body"), "moc_alca", (-5.0, 14, -3.35), (-3.5, 23.3, -2.75), leather("6c5c38", "b8a472"))
    m.pair(("body", "body"), "moc_alca_cima", (-5.0, 22.4, -3.1), (-3.5, 23.6, 3.3), leather("6c5c38", "b8a472"))
    # lanterna pequena atras da mochila (balanca)
    glass = pixmap(["kkkk", "koyk", "kywk", "koyk", "kkkk"], {"k": "3a2a1c", "o": "ff9a2c", "y": "ffd24a",
                                                             "w": "fff6c8"}, glow="oyw")
    m.box("lantern", "lan_argola", (3.1, 13.2, 10.1), (3.9, 15.2, 10.9), metal("6c6860"))
    m.box("lantern", "lan_teto", (2.0, 12.4, 9.9), (5.0, 13.4, 12.5), metal("4a3c2c"))
    m.box("lantern", "lan_vidro", (2.3, 9.4, 10.2), (4.7, 12.4, 12.2), glass)

    # cabeca grande: cabelo curto escuro, barba rala
    m.box("body", "pescoco", (-2.6, 22.2, -2.2), (2.6, 23.4, 2.2), flat("a87656"))
    face = pixmap([
        "hhhhhhhhhhhhhhhhhh",
        "hhhhhhhhhhhhhhhhhh",
        "hhhsssssssssssshhh",
        "hhsssssssssssssShh",
        "hhsssssssssssssshh",
        "hsBBBBBBssBBBBBBsh",
        "hssSSSSSssSSSSSssh",
        "hssWEEsssssSEEWssh",
        "hssWEEsssssSEEWssh",
        "hsssssssssssssssSh",
        "htssssssssssssssth",
        "tttssssssssssssttt",
        "tdtttMMMMMMMMtttdt",
        "ttdtttLLLLLLtttdtt",
        "tttdtttttttttttdtt",
        "dtttttdtttdtttttdt",
    ], {"h": HAIR, "s": SKIN, "S": "a8745a", "B": "2a180e", "W": "e8dccc", "E": "24140c",
        "t": "7c5a48", "d": "5e4032", "M": "4a241a", "L": "a86a56"})
    m.box("head", "cabeca", (-4.5, 23.2, -4.2), (4.5, 31.2, 4.2), per(skin, north=face, south=hair(HAIR), up=hair(HAIR)))
    m.box("head", "queixo", (-3.4, 22.9, -4.55), (3.4, 24.3, -3.6), hair("6a4a38"))
    m.box("head", "nariz", (-1.4, 25.6, -5.2), (1.4, 28.0, -4.2), flat("c4826a"))
    m.box("head", "cabelo_tras", (-4.9, 24.4, 3.4), (4.9, 31.3, 4.9), hair(HAIR))
    m.pair(("head", "head"), "cabelo_lado", (-5.0, 26.8, -2.2), (-4.3, 31.3, 3.6), hair(HAIR))
    m.pair(("head", "head"), "orelha", (-5.6, 26.4, -1.0), (-4.9, 28.8, 0.8), flat("b88064"))

    # chapeu de palha de aba larga e reta, copa baixa com fita de couro
    m.box("head", "aba", (-7.6, 30.4, -7.0), (7.6, 31.5, 7.2), worn(weave("9c8454", ""), -.18, .1))
    m.box("head", "fita", (-5.0, 31.5, -4.8), (5.0, 33.0, 5.0), leather("5e3e26", "a8804c"))
    m.box("head", "copa", (-4.7, 33.0, -4.5), (4.7, 34.8, 4.7), worn(weave("a89060", ""), -.15, .1))
    m.box("head", "copa_topo", (-3.9, 34.8, -3.7), (3.9, 35.5, 3.9), weave("b49c6a", ""))
    write(m, "npc_herdeiro_r0", metals=("fivela", "av_rebite", "cesto", "alca_", "lan_"))


# ================================================================ ORACULO
def oraculo():
    m = Model()
    skeleton(m)
    m.bone("cloak", "body", (0, 22.5, 3))
    m.bone("mantle", "body", (0, 22.5, 2.5))
    m.bone("core", "body", (7.5, 33.5, 5.5))
    legs = ("rightLeg", "leftLeg")

    SKIN, HAIR, PAINT = "b07c58", "553626", "bfe4da"
    TEAL, TEAL_D, SAGE, CREAM, RUST = "3f7472", "2c5456", "6f8b78", "d6c9a4", "a85636"
    skin = flat(SKIN)
    teal = worn(cloth(TEAL), -.14, .08)
    belt = leather("5a3a24", "b89058")
    strap = leather("6a462c", "c09a60")
    gold = metal("c99a46")
    boot = worn(leather("6e4a30", "b08456"))
    pants = cloth("4c3c2e")

    def tattoo(pat, base=SKIN):
        return pixmap([r.replace("s", ".") for r in pat], {"p": PAINT}, base=flat(base))

    def trimmed(h, motif=True, ragged=False):
        """tabardo: barra creme + bordado em curvas."""
        base, cr = cloth(h), hexc(CREAM)
        art = ["........", "..c..c..", ".c.cc.c.", ".c.cc.c.", "..c..c..", "...cc...", "..c..c..", "...cc..."]
        def p(f, u, v, W, H):
            if f in ("north", "south"):
                if u in (0, W - 1) or v == H - 1:
                    col = tone(cr, -.18)
                    if ragged and v == H - 1 and u % 3 == 1:
                        col = tone(col, -.45)
                    return col
                if motif and W >= 7 and H >= 8:
                    x, y = (u - (W - 8) // 2), v - (H - 8) // 2
                    if 0 <= x < 8 and 0 <= y < 8 and art[y][x] == "c":
                        return tone(cr, -.1)
            return base(f, u, v, W, H)
        return p

    # pernas curtas e grossas
    m.pair(legs, "calca", (-4.4, 4.6, -2.1), (-0.5, 11.4, 2.1), pants)
    m.pair(legs, "bota", (-4.3, 0, -2.3), (-0.6, 3.8, 2.3), boot)
    m.pair(legs, "biqueira", (-4.2, 0, -3.6), (-0.7, 2.4, -2.3), laces("66442c"))
    m.pair(legs, "cano", (-4.6, 3.6, -2.6), (-0.4, 5.2, 2.6), leather("855c3c"))

    # tronco largo: tunica sage com painel creme
    m.box("body", "quadril", (-4.6, 10.4, -2.4), (4.6, 13.4, 2.4), pants)
    m.box("body", "torso", (-5.0, 13, -2.6), (5.0, 22.6, 2.6), worn(cloth(SAGE), -.14, .08))
    bib = pixmap(["cccccccccc", "cgccccccgc", "ccgccccgcc", "cccggggccc", "cccccccccc", "cgccccccgc",
                  "ccgccccgcc", "cccgccgccc", "ccccggcccc"], {"c": CREAM, "g": "9a8a5c"})
    m.box("body", "peitilho", (-3.0, 14.2, -3.0), (3.0, 21.4, -2.6), bib)
    m.pair(("body", "body"), "alca", (-4.4, 14.2, -3.5), (-3.0, 22.8, -2.6), strap)
    m.pair(("body", "body"), "alca_fivela", (-4.6, 19.8, -3.85), (-2.8, 21.4, -3.5),
           pixmap(["gggg", "gddg", "gddg", "gggg"], {"g": "d8a850", "d": "4a2c1c"}))
    # cinto, bolsas e tabardo
    m.box("body", "cinto", (-5.4, 12.6, -3.6), (5.4, 14.5, 3.0), belt)
    m.box("body", "fivela", (-1.4, 12.2, -4.2), (1.4, 14.9, -3.6),
          pixmap(["ggggg", "gdddg", "gdggg", "gdddg", "ggggg"], {"g": "e0b054", "d": "4a2c1c"}))
    m.pair(("body", "body"), "bolsa", (-6.6, 9.4, -3.5), (-4.0, 13.2, -0.8), leather("704a2e", "b89058"))
    m.pair(("body", "body"), "bolsa_tampa", (-6.7, 11.8, -3.8), (-3.9, 13.6, -0.8), leather("82582f", "d0a868"))
    m.box("body", "tabardo", (-2.3, 7.4, -3.7), (2.3, 12.8, -2.9), trimmed(SAGE))
    m.box("body", "tabardo_ponta", (-1.4, 5.9, -3.65), (1.4, 7.4, -3.0), trimmed(SAGE, False))
    m.pair(("body", "body"), "saia_lado", (-5.0, 7.0, -3.2), (-2.3, 12.8, -2.4), trimmed(TEAL, False, True),
           rot=[0, 0, -7], pivot=[-3.6, 12.8, -2.8])

    # colar de penas
    m.box("body", "colar", (-3.2, 20.6, -3.45), (3.2, 21.3, -2.95), leather("4a2c1c"))
    for n, x, y, a in (("a", -2.4, 18.2, -12), ("b", -.7, 16.8, 0), ("c", 1.0, 18.0, 12)):
        m.box("body", f"colar_pena_{n}", (x, y, -4.0), (x + 1.5, 21.0, -3.4), pixmap(["ccc", "cwc", "cwc", "twt", "twt", "ttt", ".t."], {"c": "e8e0c8", "w": "fffaf0", "t": "3f8a8c"},
                     base=flat("2c6466", False)), rot=[0, 0, a], pivot=[x + .75, 21, -3.7])

    # cachecol/capuz caido no pescoco
    m.box("body", "pescoco", (-2.4, 22.2, -2.0), (2.4, 23.4, 2.0), flat("8a5c40"))
    m.pair(("body", "body"), "gola", (-5.6, 21.0, -3.4), (-1.6, 23.3, 2.6), teal,
           rot=[0, 0, 7], pivot=[-1.6, 22.2, 0])
    m.box("body", "gola_meio", (-2.0, 21.1, -3.3), (2.0, 22.3, -2.4), cloth(TEAL_D))
    m.box("body", "gola_tras", (-4.8, 21.0, 1.6), (4.8, 24.0, 3.8), teal)

    # capa presa nas costas, abre para um lado (cloak_sway)
    def folds(hem, n=3):
        """pano com n dobras verticais (sombra, meio, luz) continuas entre os degraus."""
        dark, mid, light = hexc("1f4446"), hexc("2f6466"), hexc("3f7a78")

        def p(f, u, v, W, H):
            if f in ("up", "down"):
                return tone(mid, .08 if f == "up" else -.3)
            if hem and v in (H - 2, H - 3):
                return tone(hexc(CREAM), -.25)
            col = mid
            if W > 3:
                t = (u + .5) / W * n % 1
                col = dark if t < .28 else light if .46 <= t < .72 else mid
                if u in (0, W - 1):
                    col = tone(mid, -.3)
            return col
        return p
    m.box("cloak", "capa_alta", (-6.0, 15.6, 3.0), (5.8, 22.6, 4.0), folds(False))
    m.box("cloak", "capa_meio", (-7.8, 10.6, 3.4), (5.6, 16.0, 4.4), folds(False))
    m.box("cloak", "capa_baixo", (-8.9, 6.0, 3.8), (4.4, 11.0, 4.8), folds(True))
    m.box("cloak", "capa_aba", (-7.4, 6.4, 3.0), (-4.8, 19.0, 4.0), folds(True, 1), rot=[0, 0, -15], pivot=[-7, 18, 3.5])
    # manto de penas em camadas (mantle_flutter)
    m.box("mantle", "penas_cima", (-6.2, 18.8, 3.6), (6.2, 23.2, 5.0), feathers(TEAL, CREAM))
    m.box("mantle", "penas_meio", (-5.4, 15.6, 3.9), (5.4, 19.4, 5.2), feathers("2f6466", "cfc4a8"))
    for i, (x, y, a, col) in enumerate(((-4, 11.6, -10, RUST), (-1.4, 10.4, -3, "2f6466"), (1.4, 10.4, 3, "2f6466"),
                                        (4, 11.6, 10, RUST))):
        # corpo + ponta creme em dois degraus
        for n, w, y0, y1 in (("", 1.3, y + 1.8, 16.4), ("_ponta", .8, y + .7, y + 1.8), ("_bico", .35, y, y + .7)):
            z = 4.7 + .08 * (i % 2) + (.04 if n == "_ponta" else 0)
            m.box("mantle", f"pena_costas{i}{n}", (x - w, y0, z), (x + w, y1, z + .7),
                  back_feather(col, "cfc4a8", not n), rot=[0, 0, a], pivot=[x, 16.4, 5])
    m.pair(("mantle", "mantle"), "ombreira_pena", (-7.2, 20.4, -0.2), (-4.8, 22.8, 4.4), feathers(TEAL_D, CREAM),
           rot=[0, 0, 16], pivot=[-5, 22.6, 2])

    # bracos nus com pintura, braceletes; antebracos sobem ate as alcas
    swirl = ["ssssss", "spppss", "spsssp", "sspssp", "ssspps", "ssssss", "sppsss", "sssppp", "ssssss"]
    for bone, sx, side in (("rightArm", -1, "r"), ("leftArm", 1, "l")):
        def box(n, a, b, y0, y1, z0, z1, paint, rot=None, pivot=None):
            m.box(bone, f"{n}_{side}", (min(a * sx, b * sx), y0, z0), (max(a * sx, b * sx), y1, z1), paint, rot, pivot)
        piv = [sx * 7, 16.6, -0.2]
        rot = [134, 0, 50 * sx]
        box("braco", 5.4, 8.4, 16, 21.8, -1.6, 1.6, tattoo(swirl))
        box("braco_cinta", 5.2, 8.6, 18.4, 19.6, -1.8, 1.8, strap)
        box("antebraco", 5.7, 8.3, 13.6, 17.0, -1.4, 1.2, tattoo(swirl[::-1]), rot, piv)
        box("bracadeira", 5.5, 8.5, 11.8, 14.8, -1.7, 1.5, bracer("6a442a"), rot, piv)
        box("mao", 2.7, 5.5, 17.4, 20.4, -5.4, -3.3,
            pixmap(["....", "kkk.", "....", "kkk.", "....", "kkk.", "...."], {"k": "7a5038"}, base=flat("c48e66")))

    # cabeca grande, pintura facial, cabelo penteado para tras
    face = pixmap([
        "hhhhhhhssssshhhhhh",
        "hhhhhhssqqsshhhhhh",
        "hhhsssshqshsssshhh",
        "hhsspppsssssssSshh",
        "hspsssssssssssssSh",
        "hssssssssssssssssh",
        "hsssssssssssssssSh",
        "hsssssssssssssssSh",
        "hsssssssssssssssSh",
        "hsssssssSSssssppsh",
        "hssssssssssssppssh",
        "hsssssssssssspsssh",
        "hssssssMMMMsspssph",
        "hsssssssssssssppsh",
        "hSssssssssssssssSh",
        "SSSSSSSSSSSSSSSSSS",
    ], {"h": HAIR, "s": SKIN, "S": "96664a", "p": PAINT, "q": "d8e4dc", "M": "5a2e24"})
    locks = hair(HAIR, "7c5436")
    m.box("head", "cabeca", (-4.5, 23.2, -4.2), (4.5, 31.2, 4.2), per(skin, north=face, south=locks, up=locks))
    m.box("head", "nariz", (-.9, 26.0, -4.8), (.9, 27.6, -4.2), flat("a06c4c", False))
    m.box("head", "cabelo_topo", (-4.9, 30.4, -3.8), (4.9, 32.4, 4.6), locks)
    for n, x, y1, z0, z1, rz in (("a", -4.7, 32.8, -3.4, 4.0, 12), ("b", -2.4, 34.4, -4.4, 3.0, 8),
                                 ("c", 0.1, 33.8, -4.8, 3.4, -6), ("d", 2.4, 32.9, -4.0, 4.4, -16)):
        m.box("head", f"mecha_{n}", (x, 31.6, z0), (x + 2.1, y1, z1), locks, rot=[-6, 18, rz], pivot=[x + 1.1, 32, 0])
    m.box("head", "franja", (.6, 29.8, -4.6), (4.6, 31.2, -3.8), locks)
    m.box("head", "cabelo_tras", (-5.0, 25.0, 2.8), (5.0, 31.6, 5.0), locks)
    m.pair(("head", "head"), "cabelo_lado", (-5.1, 27.6, -1.6), (-4.3, 31.6, 3.0), locks)
    m.pair(("head", "head"), "tranca", (-4.6, 22.8, 2.6), (-2.8, 25.4, 4.6), locks)
    m.pair(("head", "head"), "orelha", (-5.2, 26.2, -1.4), (-4.5, 27.9, .4), flat("a06c4c"))

    # oculos de latao grandes com lentes ciano acesas
    lens = pixmap(["ggggggg", "gGGGGGg", "gGwwccg", "gGwcccg", "gGccctg", "gGccttg", "ggggggg"],
                  {"g": "e0b054", "G": "8a6228", "w": "e8ffff", "c": "5ce8ee", "t": "2aa6b4"}, glow="wct")
    frame = per(gold, north=lens)
    m.pair(("head", "head"), "oculo", (-4.3, 26.9, -5.5), (-.7, 30.3, -4.2), frame)
    m.box("head", "oculo_ponte", (-.8, 28.2, -5.0), (.8, 29.2, -4.2), gold)
    m.pair(("head", "head"), "oculo_tira", (-5.35, 28.0, -4.5), (-4.3, 29.4, .2), strap)
    m.pair(("head", "head"), "oculo_tira_tras", (-5.35, 28.0, .2), (-4.9, 29.4, 5.2), strap)
    m.box("head", "oculo_tira_nuca", (-5.0, 28.0, 4.9), (5.0, 29.4, 5.3), strap)

    # penas presas na tira (lado do espectador direito)
    for n, ang, ln, col, tip, z in (("alta", 28, 8.0, CREAM, "3f8a8c", -.2), ("media", 60, 6.6, TEAL, CREAM, .5),
                                    ("ferrugem", 94, 5.0, RUST, CREAM, 1.0)):
        kw = dict(rot=[0, 0, ang], pivot=[-5.1, 29.2, z])
        m.box("head", f"pena_{n}", (-6.2, 29, z), (-4.2, 29 + ln * .72, z + .6), plume(col, col), **kw)
        m.box("head", f"pena_{n}_ponta", (-5.7, 29 + ln * .72, z + .05), (-4.7, 29 + ln, z + .55), flat(tip), **kw)
    # extra: cajado curto com cristal de vento preso as costas
    m.box("body", "cajado", (6.9, 9, 5.0), (7.9, 30.5, 6.0), wood("7a5232"))
    m.box("body", "cajado_tira", (4.6, 18.4, 4.4), (7.9, 19.6, 5.4), strap)
    m.box("body", "cajado_anel", (6.6, 30.0, 4.7), (8.2, 31.2, 6.3), gold)
    crystal = pixmap(["cccc", "cwcb", "ccbb", "cbbb"], {"c": "6ff2f4", "w": "f4ffff", "b": "2fb0c8"}, glow="cwb")
    m.box("core", "cristal", (6.4, 32.2, 4.4), (8.6, 34.8, 6.6), crystal, rot=[0, 0, 45], pivot=[7.5, 33.5, 5.5])
    m.box("core", "cristal_haste", (7.1, 30.8, 5.1), (7.9, 32.6, 5.9), crystal)
    write(m, "npc_ventano_r1", metals=("fivela", "alca_fivela", "oculo_l", "oculo_r", "oculo_ponte", "cajado_anel"))


if __name__ == "__main__":
    mercador()
    oraculo()
