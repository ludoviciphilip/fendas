#!/usr/bin/env python3
"""Famílias de inimigos (0.16.10), arte D: Tripulação da maré (mare_marujo, mare_arpoador, mare_casco,
mare_capitao). Alvos: familias1610/vistas/ref_costa_*.png (forma) e vista_costa_*_1.jpg (cor da pele).

Frente = -Z, direita do personagem = +X, 16 unidades = 1 bloco, 2 px por unidade, atlas 256.
A pose de repouso é a própria geometria (idle quase parado, porque o jogo soma idle com a ação).
De build_dis_desbotados.py vêm só a matemática de ossos/Euler; geometria, pintura e clipes são daqui.
Clipes cozidos a 100 quadros/s em chaves lineares (snapping 100).
Rodar: /usr/bin/python3 art/blockbench/build_dis_familias_d.py [id ...]
"""
import base64
import io
import json
import math
import sys
import uuid
from pathlib import Path

sys.dont_write_bytecode = True

from PIL import Image  # noqa: E402

from build_dis_desbotados import FACES, Model, euler, frame, hexc, mmul, mt, mv, to_euler, unit  # noqa: E402

HERE = Path(__file__).resolve().parent
SIZE, PPU, FPS = 256, 2, 100
TAU = 2 * math.pi
SIDES = (("right", 1, "r"), ("left", -1, "l"))


# ================================================================ pintura: regiões chapadas, emendas de 1 px
def pal(*h):
    """(escuro, sombra, base, luz)."""
    return tuple(hexc(x) for x in h)


SKIN = pal("4c606c", "66808c", "86a0ac", "a3bac4")     # cinza-azulada pálida, sem verde
NAVY = pal("191e30", "272f49", "39436a", "546088")
NAVY_C = pal("1d2336", "2f3857", "435075", "606e98")   # casaco do capitão
BROWN = pal("20150f", "33231a", "49321f", "63462c")
OLIVE = pal("24261d", "373a2c", "4d513d", "686c52")
VEST = pal("1b110d", "2b1b13", "3f291b", "573b26")
ROPE = pal("4a3d28", "6e5c3c", "9a845a", "c0aa7c")
RUST = pal("321910", "552a18", "7e4128", "a9623c")
IRON = pal("2b2522", "463c36", "66574a", "8d7a66")
BRASS = pal("3f3014", "69521f", "9a7c34", "c6a85a")
WOOD = pal("22160f", "382518", "513822", "6f4f31")
STAVE = pal("2e170d", "4c2715", "6e3a1e", "90532c")
ALGA = pal("1e2710", "303b17", "47551f", "66742c")
BOOT = pal("140f0d", "221a15", "33271e", "46372a")
PINK = pal("8a2f52", "b8446c", "e06890", "f49ab6")
ORANGE = pal("8a4018", "b85a24", "e87f34", "f8a860")
SHELL = pal("5c5a52", "8f8c80", "c4c0b0", "eae6d6")

# dobras desenhadas à mão: (u fração, v fração, largura px, comprimento fração, tom)
FOLDS = (
    ((.12, .12, 2, .62, 1), (.46, .34, 1, .60, 0), (.68, .06, 2, .34, 3), (.86, .50, 1, .42, 1)),
    ((.22, .46, 1, .50, 0), (.56, .10, 2, .72, 1), (.80, .18, 1, .30, 3), (.04, .58, 1, .30, 1)),
    ((.10, .24, 1, .34, 3), (.36, .02, 2, .54, 1), (.72, .48, 1, .48, 0), (.90, .08, 1, .40, 1)),
    ((.28, .18, 1, .66, 0), (.52, .60, 2, .36, 1), (.78, .10, 2, .38, 3), (.06, .06, 1, .50, 1)),
)
# manchas de pele desenhadas à mão (a claro, b sombra)
BLOTCH = ((".aa.", "aaa.", ".aaa", "..a."), ("bb..", "bbb.", ".bb."), ("aaa", ".aa"), ("b.", "bb", "bb", ".b"),
          ("..bb", "bbbb", "bb.."), ("aa", "aa", "a."))


def cloth(p, seed=0, folds=True):
    def paint(f, u, v, W, H):
        if f == "up":
            return p[2] if (W > 3 and (u in (0, W - 1) or v in (0, H - 1))) else p[3]
        if f == "down":
            return p[0]
        col = p[2]
        if folds and W >= 4 and H >= 4:
            tile = min(W, 16)
            k, uu = u // tile, u % tile
            for mx, my, mw, ml, ti in FOLDS[(seed + FACES.index(f) + k) % len(FOLDS)]:
                u0, v0 = int(mx * tile), int(my * H)
                vn = v0 + max(2, int(ml * H))
                if u0 <= uu < u0 + mw and v0 <= v < vn and not (mw > 1 and v >= vn - 2 and uu > u0):
                    col = p[ti]
        if H > 3 and v == 0:
            col = p[3]
        elif H > 3 and v == H - 1:
            col = p[0]
        elif W > 3 and u == 0:
            col = p[3] if col == p[2] else col
        elif W > 3 and u == W - 1:
            col = p[1] if col != p[0] else col
        return col
    return paint


def skin(seed=0, p=SKIN):
    """pele: base chapada, manchas claras e escuras, sombra embaixo."""
    def paint(f, u, v, W, H):
        if f == "down":
            return p[1]
        col = p[3] if f == "up" else p[2]
        if W >= 3 and H >= 3:
            for k in range(1 + (W * H) // 45):
                st = BLOTCH[(seed + FACES.index(f) * 2 + k * 3) % len(BLOTCH)]
                x = (seed * 5 + FACES.index(f) * 7 + k * 11) % max(1, W - 1)
                y = (seed * 3 + FACES.index(f) * 5 + k * 13) % max(1, H - 1)
                du, dv = u - x, v - y
                if 0 <= dv < len(st) and 0 <= du < len(st[0]) and st[dv][du] != ".":
                    col = p[3] if st[dv][du] == "a" else p[1]
        if f not in ("up", "down"):
            if H > 4 and v == H - 1:
                col = p[1]
            elif W > 3 and u == W - 1 and col == p[2]:
                col = p[1]
        return col
    return paint


def hem(base, teeth, seed=0, edge=None):
    """barra rasgada: dentes de 2 px desenhados (lista de profundidades)."""
    def paint(f, u, v, W, H):
        if f == "up":
            return base(f, u, v, W, H)
        if f == "down":
            return None
        d = min(teeth[(u // 2 + seed + FACES.index(f) * 3) % len(teeth)], max(0, H - 3))
        if v >= H - d:
            return None
        if edge is not None and v == H - d - 1:
            return edge
        return base(f, u, v, W, H)
    return paint


def solid(c):
    c = hexc(c) if isinstance(c, str) else c
    return lambda f, u, v, W, H: c


def per(default, **faces):
    return lambda f, u, v, W, H: faces.get(f, default)(f, u, v, W, H)


def over(base, patches):
    """manchas/rasgos desenhados por cima, por face: {face: [(u0,v0,u1,v1 frações, cor)]}."""
    def paint(f, u, v, W, H):
        for x0, y0, x1, y1, c in patches.get(f, ()):
            if x0 * W <= u < x1 * W and y0 * H <= v < y1 * H:
                return c(f, u, v, W, H) if callable(c) else c
        return base(f, u, v, W, H)
    return paint


def pixmap(rows, colors, base, glow=""):
    """desenho por caracteres ('.' = material de baixo)."""
    def paint(f, u, v, W, H):
        row = rows[min(len(rows) - 1, v * len(rows) // H)]
        ch = row[min(len(row) - 1, u * len(row) // W)]
        if ch == ".":
            return base(f, u, v, W, H)
        col = hexc(colors[ch])
        return (col, True) if ch in glow else col
    return paint


def planks(p, seed=0, seam=5):
    """madeira: veios verticais, emendas e pregos."""
    def paint(f, u, v, W, H):
        if f in ("up", "down"):
            return p[3] if f == "up" else p[0]
        if W > 2 and u == 0:
            return p[3]
        if W > 2 and u == W - 1:
            return p[0]
        if H > 10 and (v + seed * 7) % 23 == 11:
            return p[0]
        if H > 10 and (v + seed * 7) % 23 == 12:
            return p[3]
        if W >= 4 and u == 2 and ((v + seed * 5) % 17) < 9:
            return p[1]
        if W >= 4 and u == W - 3 and ((v + seed * 11) % 13) < 4:
            return p[3]
        if H > 10 and u == W // 2 and (v + seed * 7) % 23 == 14:
            return hexc("8d7a66")
        return p[2]
    return paint


def rope(p=ROPE, phase=0):
    def paint(f, u, v, W, H):
        k = (u + v + phase) % 4
        return p[0] if k == 3 else p[3] if k == 0 else p[2]
    return paint


def rusty(p=RUST, seed=0):
    def paint(f, u, v, W, H):
        if f == "up":
            return p[3]
        if f == "down":
            return p[0]
        col = p[2]
        k = (u * 3 + v * 5 + seed * 7) % 23
        if ((u // 2) * 3 + (v // 3) * 5 + seed) % 7 == 0:
            col = p[1]
        elif k < 2:
            col = p[3]
        if H > 3 and v == 0:
            col = p[3]
        if H > 3 and v == H - 1:
            col = p[0]
        return col
    return paint


BARN = ("aaaa", "abka", "akba", "bbbb")


def barn_paint():
    """craca: anel claro e buraco escuro na face de fora."""
    def paint(f, u, v, W, H):
        if W >= 3 and H >= 3:
            if 0 < u < W - 1 and 0 < v < H - 1:
                return hexc("2c3236")
            return SHELL[3] if (v == 0 or u == 0) else SHELL[1]
        return SHELL[3] if v == 0 else SHELL[2]
    return paint


def strand(p=ALGA, seed=0, notch=True):
    """tira de alga: claro de um lado, pontas irregulares."""
    def paint(f, u, v, W, H):
        if f in ("up", "down"):
            return p[2]
        col = p[3] if u == 0 and W > 1 else p[1] if W > 1 else p[2]
        if (v + seed) % 7 < 2:
            col = p[2]
        if notch and W > 1 and H > 6 and (v + seed * 3) % 9 == 4 and u == W - 1:
            return None
        if v == H - 1 and W > 1 and u == (seed % 2):
            return None
        return col
    return paint


# ================================================================ modelo, atlas e gravação
def skyline(blocks):
    order = sorted(range(len(blocks)), key=lambda i: (-blocks[i][1], -blocks[i][0], i))
    top = [0] * SIZE
    pos = [None] * len(blocks)
    for i in order:
        w, h = blocks[i]
        best = None
        for x in range(0, SIZE - w + 1):
            y = max(top[x:x + w])
            if best is None or y < best[0]:
                best = (y, x)
        y, x = best
        assert y + h <= SIZE, f"atlas cheio ({w}x{h})"
        pos[i] = (x, y)
        for c in range(x, min(SIZE, x + w + 1)):
            top[c] = y + h + 1
    return pos, max(top)


def bone_rot(b, a):
    return a["R"] if "R" in a else euler([x + y for x, y in zip(b["rest"], a.get("r", (0, 0, 0)))])


def data_url(img):
    b = io.BytesIO()
    img.save(b, "PNG")
    return "data:image/png;base64," + base64.b64encode(b.getvalue()).decode()


class Rig(Model):
    """Model + clipes cozidos {nome: (dur, loop, quadros[(t, pose)])}."""

    def world(self, pose):
        out = {}

        def get(n):
            if n in out:
                return out[n]
            b = self.bones[n]
            M, t = get(b["parent"]) if b["parent"] else ([[1, 0, 0], [0, 1, 0], [0, 0, 1]], [0, 0, 0])
            a = pose.get(n, {})
            R = bone_rot(b, a)
            pos, piv = a.get("p", (0, 0, 0)), b["pivot"]
            rp = mv(R, piv)
            out[n] = (mmul(M, R), add(mv(M, [piv[i] + pos[i] - rp[i] for i in range(3)]), t))
            return out[n]
        for n in self.bones:
            get(n)
        return out

    def faces_px(self, c):
        dx, dy, dz = (c["to"][i] - c["frm"][i] for i in range(3))
        out = {}
        for f in FACES:
            w, h = {"north": (dx, dy), "south": (dx, dy), "east": (dz, dy), "west": (dz, dy),
                    "up": (dx, dz), "down": (dx, dz)}[f]
            W, H = max(1, round(w * PPU)), max(1, round(h * PPU))
            px = []
            for v in range(H):
                for u in range(W):
                    col = c["paint"](f, u, v, W, H)
                    px.append(None if col is None else (col[0], True) if len(col) == 2 else (tuple(col), False))
            if all(p is None for p in px):
                W = H = 1
                px = [None]
            out[f] = (W, H, tuple(px))
        return out


def write(m, metals=()):
    stem = m.stem
    uid = lambda *a: str(uuid.uuid5(uuid.NAMESPACE_URL, "/".join((stem,) + a)))
    faces, uniq, blocks = [], {}, []
    for c in m.cubes:
        metal = bool(metals) and c["name"].startswith(metals)
        fs = m.faces_px(c)
        faces.append({})
        for f, (W, H, px) in fs.items():
            key = (W, H, px, metal)
            if key not in uniq:
                uniq[key] = len(blocks)
                blocks.append(key)
            faces[-1][f] = uniq[key]
    pos, used = skyline([(b[0], b[1]) for b in blocks])
    color, glow = (Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0)) for _ in range(2))
    mer = Image.new("RGBA", (SIZE, SIZE), (0, 0, 225, 255))
    for (W, H, px, metal), (x, y) in zip(blocks, pos):
        for i, p in enumerate(px):
            if p is None:
                continue
            xy = (x + i % W, y + i // W)
            col, on = p
            color.putpixel(xy, col + (255,))
            if on:
                glow.putpixel(xy, col + (255,))
            mer.putpixel(xy, (120 if metal else 0, 255 if on else 0, 130 if metal else 225, 255))

    elements, names = [], set()
    for c, fc in zip(m.cubes, faces):
        assert c["name"] not in names, c["name"]
        names.add(c["name"])
        fd = {}
        for f in FACES:
            W, H = blocks[fc[f]][0], blocks[fc[f]][1]
            x, y = pos[fc[f]]
            fd[f] = {"uv": [x, y, x + W, y + H], "texture": 0}
        e = {"uuid": uid("cube", c["name"]), "name": c["name"], "type": "cube", "color": 0, "from": c["frm"],
             "to": c["to"], "origin": c["pivot"] or m.bones[c["bone"]]["pivot"], "box_uv": False, "faces": fd}
        if c["rot"]:
            e["rotation"] = c["rot"]
        elements.append(e)

    groups = [{"uuid": uid("bone", n), "name": n, "origin": b["pivot"], "rotation": [round(v, 2) for v in b["rest"]],
               "color": 0, "export": True, "visibility": True, "isOpen": False} for n, b in m.bones.items()]

    def node(n):
        kids = [node(k) for k, b in m.bones.items() if b["parent"] == n]
        kids += [uid("cube", c["name"]) for c in m.cubes if c["bone"] == n]
        return {"uuid": uid("bone", n), "isOpen": False, "children": kids}

    anims = []
    for name, (length, loop, frames) in m.clips.items():
        animators = {}
        for bone in m.bones:
            kfs = []
            for ch, channel, zero in (("r", "rotation", 0), ("p", "position", 0), ("s", "scale", 1)):
                vals = [(t, [round(v, 2) for v in ps.get(bone, {}).get(ch, (zero,) * 3)]) for t, ps in frames]
                if all(v == [zero] * 3 for _, v in vals):
                    continue
                keep = [vals[0]]  # tira as chaves que a reta entre as vizinhas já dá
                for i in range(1, len(vals) - 1):
                    (t0, a), (t1, b), (t2, c_) = keep[-1], vals[i], vals[i + 1]
                    k = (t1 - t0) / (t2 - t0)
                    tol = .012 if ch == "s" else .06
                    if any(abs(a[j] + (c_[j] - a[j]) * k - b[j]) > tol for j in range(3)) or i % 20 == 0:
                        keep.append(vals[i])
                keep.append(vals[-1])
                for k, (t, v) in enumerate(keep):
                    jump = ch == "r" and k + 1 < len(keep) and max(abs(x - y) for x, y in zip(v, keep[k + 1][1])) > 200
                    kfs.append({"uuid": uid("kf", name, bone, ch, str(k)), "channel": channel, "time": t, "color": -1,
                                "interpolation": "step" if jump else "linear", "data_points": [dict(zip("xyz", (str(a) for a in v)))]})
            if kfs:
                animators[uid("bone", bone)] = {"name": bone, "type": "bone", "keyframes": kfs}
        anims.append({"uuid": uid("anim", name), "name": name, "loop": loop, "length": length, "snapping": 100,
                      "override": False, "selected": False, "anim_time_update": "", "blend_weight": "",
                      "start_delay": "", "loop_delay": "", "animators": animators})

    (HERE / "textures").mkdir(exist_ok=True)
    textures = []
    for k, (img, suffix) in enumerate(((color, ""), (glow, "_glow"), (mer, "_mer"))):
        img.save(HERE / "textures" / f"{stem}{suffix}.png")
        textures.append({"uuid": uid("tex", suffix), "name": stem + suffix, "id": str(k), "width": SIZE,
                         "height": SIZE, "uv_width": SIZE, "uv_height": SIZE, "source": data_url(img),
                         "render_mode": "emissive" if suffix == "_glow" else "default", "render_sides": "auto",
                         "visible": True, "internal": True, "saved": False, "particle": False,
                         "use_as_default": k == 0, "path": "", "relative_path": ""})
    doc = {"meta": {"format_version": "5.0", "model_format": "bedrock", "box_uv": False}, "name": stem,
           "model_identifier": f"geometry.fendas.{stem}", "visible_box": [8, 4, 1.5],
           "resolution": {"width": SIZE, "height": SIZE}, "elements": elements, "groups": groups,
           "outliner": [node("root")], "textures": textures, "animations": anims}
    (HERE / f"{stem}.bbmodel").write_text(json.dumps(doc, separators=(",", ":")))
    (HERE / f"{stem}.json").write_text(json.dumps({
        "entity": stem, "generator": "art_enemies", "geometry_identifier": f"geometry.fendas.{stem}",
        "animations": list(m.clips),
        "textures": {"color": stem, "glow": f"{stem}_glow", "mer": f"{stem}_mer"}}, indent=2) + "\n")
    top = max(p[1] for c in m.cubes for p in m.corners(c))
    print(stem, "cubos:", len(elements), "topo:", round(top, 1), "atlas: linhas usadas", used, "blocos", len(blocks))


# ================================================================ geometria comum
def add(a, b, k=1):
    return [x + k * y for x, y in zip(a, b)]


def lerp(a, b, k):
    return [x + (y - x) * k for x, y in zip(a, b)]


def rotx(p, ang, piv):
    """ponto girado em torno de um eixo X que passa por piv (ang < 0 inclina o alto para a frente)."""
    return add(piv, mv(euler((ang, 0, 0)), add(p, piv, -1)))


class Body:
    """tronco inclinado já na geometria."""

    def __init__(self, m, ang, waist):
        self.m, self.ang, self.waist = m, ang, (0, waist, 0)

    def P(self, p):
        return rotx(p, self.ang, self.waist)

    def box(self, bone, name, frm, to, paint):
        if bone in ("barril",):
            frm, to = [a + b for a, b in zip(frm, (3.9, 1.0, 0))], [a + b for a, b in zip(to, (3.9, 1.0, 0))]
        self.m.box(bone, name, frm, to, paint, rot=[self.ang, 0, 0] if self.ang else None,
                   pivot=list(self.waist) if self.ang else None)

    def seg(self, bone, name, p0, p1, w, d, paint, ext=.3):
        self.m.seg(bone, name, self.P(p0), self.P(p1), w, d, paint, ext)


def biped(m, hips, knees, ankles, waist, neck, stagger=None):
    """hips/knees/ankles: (x, y, z) do lado direito. stagger: {side: (z do joelho, z do tornozelo)}."""
    m.bone("root", None, (0, 0, 0))
    m.bone("cai", "root", (0, 0, 0))
    m.bone("hips", "cai", (0, hips[1], hips[2]))
    m.bone("body", "hips", (0, waist, 0))
    m.bone("head", "body", neck)
    for side, s, _ in SIDES:
        h, k, a = ([hips[0] * s, hips[1], hips[2]], [knees[0] * s, knees[1], knees[2]],
                   [ankles[0] * s, ankles[1], ankles[2]])
        if stagger:
            k[2], a[2] = stagger[side]
        m.bone(f"{side}Leg", "hips", h, tip=k)
        m.bone(f"{side}Shin", f"{side}Leg", k, tip=a)
        m.bone(f"{side}Foot", f"{side}Shin", a)


def arms(m, rest):
    """rest: {side: (ombro, cotovelo, mão)}."""
    m.arm_rest = rest
    for side, s, _ in SIDES:
        sh, el, ha = rest[side]
        m.bone(f"{side}Arm", "body", sh, tip=el)
        m.bone(f"{side}Forearm", f"{side}Arm", el, tip=ha)


def coral(m, bone, name, at, out, pa=PINK, h=2.2):
    """raminho de coral: caule e dois galhos; out = direção para fora do corpo."""
    o = unit(out)
    up = unit([o[0] * .7, 1.0, o[2] * .7])
    tip = add(at, up, h)
    paint = per(cloth(pa, 0, False), up=solid(pa[3]))
    m.seg(bone, f"coral_{name}a", add(at, o, -.2), tip, .8, .8, paint, .2)
    side = unit([o[2] + .3 * o[0], .5, -o[0] + .3 * o[2]])
    mid = lerp(at, tip, .45)
    m.seg(bone, f"coral_{name}b", mid, add(mid, side, h * .6), .65, .65, paint, .2)
    mid = lerp(at, tip, .25)
    end = add(mid, [-side[0] * .6 + o[0], .55, -side[2] * .6 + o[2]], h * .5)
    m.seg(bone, f"coral_{name}c", mid, end, .65, .65, paint, .2)
    m.cbox(bone, f"coral_{name}n", tip, (1.25, 1.0, 1.25), per(cloth(pa, 0, False), up=solid(pa[3])))
    m.cbox(bone, f"coral_{name}m", end, (.95, .95, .95), solid(pa[3]))


def barnacles(m, bone, name, pts, axis):
    """cracas em cacho; axis = eixo para onde olham (0 x, 1 y, 2 z)."""
    for i, p in enumerate(pts):
        sz = (1.45, 1.0, 1.2)[i % 3]
        d = [sz, sz, sz]
        d[axis] = .7
        m.cbox(bone, f"craca_{name}{i}", p, d, barn_paint())


EYES = {"k": "1d2b34", "E": "fff6b0", "e": "e8d470", "n": "3a4e58", "m": "18242c", "s": "5e7884", "l": "a3bac4"}
FACE = [
    "................",
    "................",
    "................",
    "................",
    "...ll.....ll....",
    ".sssss....sssss.",
    ".kkkkks..skkkkk.",
    ".kEEEks..skEEEk.",
    ".kEEEk....kEEEk.",
    ".keeek.ss.keeek.",
    "..kkk..nn..kkk..",
    ".......nn.......",
    "....mmmmmmmm....",
    "....mkkkkkkm....",
    "...ms......sm...",
    ".....ssssss.....",
]


def head_cube(m, bone, name, frm, to, seed, side_patches=None, rot=None, pivot=None):
    base = skin(seed)
    paint = per(over(base, side_patches or {}), north=pixmap(FACE, EYES, base, glow="Ee"))
    m.box(bone, name, frm, to, paint, rot, pivot)


# ================================================================ pose: braços e pernas
def arm_solve(m, pose, side, hand, pole):
    """IK de dois ossos no referencial do tronco (repouso); torção presa ao plano do cotovelo."""
    sh, el, ha = m.arm_rest[side]
    l1, l2 = math.dist(sh, el), math.dist(el, ha)
    d = add(hand, sh, -1)
    n = math.sqrt(sum(v * v for v in d))
    n2 = min(max(n, abs(l1 - l2) + .05), l1 + l2 - .02)
    rn = math.dist(sh, ha)
    if rn >= l1 + l2 - .02:
        n2 = min(n2, rn)
    u = unit(d)
    a = (l1 * l1 - l2 * l2 + n2 * n2) / (2 * n2)
    h = math.sqrt(max(0, l1 * l1 - a * a))
    dot = sum(p * q for p, q in zip(pole, u))
    q = unit([p - dot * v for p, v in zip(pole, u)])
    E = [s + v * a + w * h for s, v, w in zip(sh, u, q)]
    T = [s + v * n2 for s, v in zip(sh, u)]

    def bend(s0, e0, h0):
        # normal do plano ombro-cotovelo-mão
        a_, b_ = add(e0, s0, -1), add(h0, s0, -1)
        c = [a_[1] * b_[2] - a_[2] * b_[1], a_[2] * b_[0] - a_[0] * b_[2], a_[0] * b_[1] - a_[1] * b_[0]]
        return unit(c)

    n_rest, n_new = bend(sh, el, ha), bend(sh, E, T)
    R1 = mmul(frame(add(E, sh, -1), n_new), mt(frame(add(el, sh, -1), n_rest)))
    R2w = mmul(frame(add(T, E, -1), n_new), mt(frame(add(ha, el, -1), n_rest)))
    pose.setdefault(f"{side}Arm", {})["R"] = R1
    pose.setdefault(f"{side}Forearm", {})["R"] = mmul(mt(R1), R2w)
    return R2w


def leg(m, pose, side, z, y, splay=0):
    """planta o tornozelo em (z, y) relativo ao repouso; o pé fica chato. Plano sagital."""
    th, sh, ft = f"{side}Leg", f"{side}Shin", f"{side}Foot"
    hip, knee, ank = m.bones[th]["pivot"], m.bones[sh]["pivot"], m.bones[ft]["pivot"]
    l1 = math.hypot(knee[1] - hip[1], knee[2] - hip[2])
    l2 = math.hypot(ank[1] - knee[1], ank[2] - knee[2])
    ang = lambda a, b: math.degrees(math.atan2(-(b[2] - a[2]), -(b[1] - a[1])))
    r1, r2 = ang(hip, knee), ang(knee, ank)
    M, t = m.world(pose)[m.bones[th]["parent"]]
    T = [ank[0], ank[1] + y, ank[2] + z]
    loc = mv(mt(M), [a - b for a, b in zip(T, t)])
    H = [hip[i] + pose.get(th, {}).get("p", (0, 0, 0))[i] for i in range(3)]
    dz, dy = loc[2] - H[2], loc[1] - H[1]
    D = min(max(math.hypot(dz, dy), abs(l1 - l2) + .05), l1 + l2 - .005)
    base = math.degrees(math.atan2(-dz, -dy))
    c = lambda v: math.degrees(math.acos(max(-1, min(1, v))))
    a1 = base + c((l1 * l1 + D * D - l2 * l2) / (2 * l1 * D))
    a2 = base - c((l2 * l2 + D * D - l1 * l1) / (2 * l2 * D))
    pitch = math.degrees(math.atan2(M[2][1], M[2][2]))
    pose.setdefault(th, {})["r"] = [a1 - r1, 0, splay]
    pose.setdefault(sh, {})["r"] = [(a2 - r2) - (a1 - r1), 0, 0]
    pose.setdefault(ft, {})["r"] = [-(a2 - r2) - pitch, 0, -splay]


def peg(m, pose, side, z, y, splay=0):
    """perna de pau: não dobra; gira no quadril e encolhe para dentro do casaco."""
    th, ft = f"{side}Leg", f"{side}Foot"
    hip, ank = m.bones[th]["pivot"], m.bones[ft]["pivot"]
    M, t = m.world(pose)[m.bones[th]["parent"]]
    T = [ank[0], ank[1] + y, ank[2] + z]  # tornozelo (a ponta fica embaixo, o pé é contra-girado)
    loc = mv(mt(M), [a - b for a, b in zip(T, t)])
    dz, dy = loc[2] - hip[2], loc[1] - hip[1]
    a = math.degrees(math.atan2(-dz, -dy))
    u = unit([0, dy, dz])
    short = math.hypot(dz, dy) - (hip[1] - ank[1])
    pos = [0, u[1] * short, u[2] * short]
    pose.setdefault(th, {}).update(r=[a, 0, splay], p=pos)
    pose.setdefault(f"{side}Shin", {})["r"] = [0, 0, 0]
    pitch = math.degrees(math.atan2(M[2][1], M[2][2]))
    pose.setdefault(ft, {})["r"] = [-a - pitch, 0, -splay]


def gait(ph, stride, lift, duty=.5):
    """apoiado durante `duty` do ciclo (o pé recua em velocidade constante, z+), depois no ar."""
    ph %= 1
    if ph < duty:
        return -stride / 2 + stride * ph / duty, 0.0
    k = (ph - duty) / (1 - duty)
    # parte do ar começa e acaba na velocidade do apoio (sem tranco na emenda)
    slope = (1 - duty) / duty
    z = (stride / 2) * (2 * k ** 3 - 3 * k ** 2 + 1) - (stride / 2) * (-2 * k ** 3 + 3 * k ** 2) \
        + stride * slope * (k ** 3 - 2 * k ** 2 + k) + stride * slope * (k ** 3 - k ** 2)
    return z, lift * math.sin(math.pi * k)


EASE = {"lin": lambda u: u, "io": lambda u: u * u * (3 - 2 * u), "in": lambda u: u * u * u,
        "out": lambda u: 1 - (1 - u) ** 3, "back": lambda u: 1 + 2.4 * (u - 1) ** 3 + 1.4 * (u - 1) ** 2}


def track(rest, keys):
    """keys: [(t, {param: valor}, ease)] -> f(t). Cada chave é completa sobre o repouso."""
    full = [(t, {**rest, **p}, e) for t, p, e in keys]

    def at(t):
        if t <= full[0][0]:
            return dict(full[0][1])
        for (t0, a, _), (t1, b, e) in zip(full, full[1:]):
            if t <= t1 + 1e-9:
                k = EASE[e](max(0, min(1, (t - t0) / (t1 - t0))))
                return {n: a[n] + (b[n] - a[n]) * k for n in a}
        return dict(full[-1][1])
    return at


def nearest(e, ref):
    cands = (e, (e[0] + 180, 180 - e[1], e[2] + 180))
    fit = [[v + 360 * round((r - v) / 360) for v, r in zip(c, ref)] for c in cands]
    return min(fit, key=lambda c: sum(abs(a - b) for a, b in zip(c, ref)))


def bake(m, pose_fn, specs):
    """specs: [(nome, dur, loop, f(t), clipe anterior)] na ordem de encadeamento.
    O pose_fn devolve {osso: {'r' (graus a somar ao repouso) | 'R' (matriz), 'p', 's'}}."""
    last = {}
    for name, length, loop, fn, after in specs:
        n = round(length * FPS)
        assert abs(n - length * FPS) < 1e-6, (name, length)
        frames, prev = [], last.get(after, {})
        for i in range(n + 1):
            t = i / FPS
            pose = pose_fn(fn(length if i == n else t))
            for bone, ch in pose.items():
                rest = m.bones[bone]["rest"]
                ref = [a + b for a, b in zip(rest, prev.get(bone, {}).get("r", (0, 0, 0)))]
                if "R" in ch:
                    ch["r"] = [a - b for a, b in zip(to_euler(ch.pop("R"), ref), rest)]
                if "r" in ch and not bone.startswith("elo"):
                    full = nearest([a + b for a, b in zip(rest, ch["r"])], ref)
                    ch["r"] = [a - b for a, b in zip(full, rest)]
            frames.append((round(t, 4), pose))
            prev = pose
        last[name] = prev
        m.clips[name] = (length, loop, frames)
    # swipe_attack e attack acabam na mesma pose (os dois seguem para a mesma recovery): mesmos números
    if "swipe_attack" in m.clips:
        fim, outro = m.clips["attack"][2][-1][1], m.clips["swipe_attack"][2][-1][1]
        for bone, ch in fim.items():
            if "r" in ch and not bone.startswith("elo"):
                outro[bone]["r"] = list(ch["r"])
    # quem acaba em idle acaba com os MESMOS números: a volta inteira vira um salto de um quadro no meio
    idle0 = m.clips["idle"][2][0][1]
    for name in ("recovery", "special_recovery", "hit", "guard_out"):
        if name not in m.clips:
            continue
        frames = m.clips[name][2]
        for bone, ch in frames[-1][1].items():
            if "r" not in ch or bone.startswith("elo"):
                continue
            for k in range(3):
                turn = 360 * round((ch["r"][k] - idle0.get(bone, {}).get("r", (0, 0, 0))[k]) / 360)
                if not turn:
                    continue
                vals = [f[1][bone]["r"][k] for f in frames]
                half = vals[-1] - turn / 2
                j = max(range(len(vals)), key=lambda i: (abs(vals[i] - vals[-1]) > 180 * 0 and -abs(vals[i] - half), i))
                for i in range(j, len(frames)):
                    frames[i][1][bone]["r"] = [v - (turn if a == k else 0) for a, v in enumerate(frames[i][1][bone]["r"])]


def lows(m, pose, pred):
    w = m.world(pose)
    out = 1e9
    for c in m.cubes:
        if not pred(c):
            continue
        chain, b = [], c["bone"]
        while b:
            chain.append(b)
            b = m.bones[b]["parent"]
        if not any("s" in pose.get(b, {}) for b in chain):
            M, t = w[c["bone"]]
            out = min(out, min(sum(M[1][k] * p[k] for k in range(3)) for p in m.corners(c)) + t[1])
            continue
        for p in m.corners(c):
            for bone in chain:  # do filho para a raiz, com escala
                a, piv = pose.get(bone, {}), m.bones[bone]["pivot"]
                q = [(p[i] - piv[i]) * a.get("s", (1, 1, 1))[i] for i in range(3)]
                q = mv(bone_rot(m.bones[bone], a), q)
                p = [q[i] + piv[i] + a.get("p", (0, 0, 0))[i] for i in range(3)]
            if any(pose.get(b, {}).get("s") == [0, 0, 0] for b in chain):
                continue
            out = min(out, p[1])
    return out


def inv_point(m, pose, bone, W):
    """ponto do mundo no referencial de repouso do osso."""
    M, t = m.world(pose)[bone]
    return mv(mt(M), [a - b for a, b in zip(W, t)])


# parâmetros comuns
BASE = dict(sx=0, lift=0, adv=0, ry=0, crouch=0, hipz=0, bx=0, by=0, bz=0, hx=0, hy=0, hr=0,
            rfz=0, rfy=0, lfz=0, lfy=0, splay=0, fx=0, fz=0, ik=1, t=0, amp=0)


def hand_rest(m):
    out = {}
    for side, s, tag in SIDES:
        sh, el, ha = m.arm_rest[side]
        for k, ax in enumerate("xyz"):
            out[f"{tag}h{ax}"] = ha[k]
            out[f"{tag}p{ax}"] = el[k] - (sh[k] + ha[k]) / 2
    return out


def H(tag, x, y, z, px=None, py=None, pz=None):
    d = {f"{tag}hx": x, f"{tag}hy": y, f"{tag}hz": z}
    if px is not None:
        d.update({f"{tag}px": px, f"{tag}py": py, f"{tag}pz": pz})
    return d


def common_pose(m, P, pegleg=None):
    pose = {"root": {"p": [P["sx"], P["lift"], -P["adv"]], "r": [0, P["ry"], 0]},
            "cai": {},
            "hips": {"p": [0, -P["crouch"], P["hipz"]]},
            "body": {"r": [P["bx"], P["by"], P["bz"]]},
            "head": {"r": [P["hx"], P["hy"], P["hr"]]}}
    for side, s, t in SIDES:
        if pegleg == side:
            peg(m, pose, side, P[f"{t}fz"], P[f"{t}fy"], P["splay"] * s)
        else:
            leg(m, pose, side, P[f"{t}fz"], P[f"{t}fy"], P["splay"] * s)
    return pose


def arm_pose(m, pose, P, hands=None, poles=None):
    """hands: {side: ponto} substitui o alvo; poles: {side: (cotovelo, peso)} mistura o lado do cotovelo."""
    for side, s, t in SIDES:
        hand = (hands or {}).get(side) or [P[f"{t}h{a}"] for a in "xyz"]
        pole = [P[f"{t}p{a}"] for a in "xyz"]
        if poles:
            pole = lerp(unit(pole), unit(poles[side][0]), poles[side][1])
        arm_solve(m, pose, side, hand, pole)


def arm_frame(pose, side):
    """rotação acumulada do antebraço no referencial do tronco."""
    return mmul(pose[f"{side}Arm"]["R"], pose[f"{side}Forearm"]["R"])


def ground(m, pose, P, skip):
    """queda (osso 'cai') e correção para nada do corpo atravessar o chão."""
    pose["cai"] = {"r": [P["fx"], 0, P["fz"]]}
    core = lambda c: not c["bone"].startswith(skip)
    low = lows(m, pose, core)
    if low < -.03 or (P["fx"] or P["fz"]) and low > .03:
        pose["root"]["p"][1] -= low


def windup_from(fn, start, blend=.1):
    def at(t):
        P = fn(t)
        if t < blend:
            k = EASE["io"](t / blend)
            P = {n: start[n] + (P[n] - start[n]) * k for n in P}
        return P
    return at


def to_idle(fn, end, length, blend):
    def at(t):
        P = fn(t)
        if t > length - blend:
            k = EASE["io"](min(1, (t - (length - blend)) / blend))
            P = {n: P[n] + (end[n] - P[n]) * k for n in P}
        return P
    return at


def sway(pose, names, base, amp, t, per_, phase=.9):
    """balanço de algas/cabelos: soma ao giro do osso."""
    for i, n in enumerate(names):
        a = math.sin(TAU * t / per_ + i * phase)
        b = math.cos(TAU * t / per_ + i * phase * 1.7)
        pose[n] = {"r": [base[0] + amp * a, 0, base[1] + amp * .5 * b]}


# ================================================================ 1. MARUJO
def build_marujo():
    m = Rig("mare_marujo")
    biped(m, (2.3, 12.0, 0), (2.5, 6.9, -.35), (2.8, 2.0, 0), 12.4, (0, 21.3, -2.3),
          stagger={"right": (-2.0, -2.6), "left": (.7, 2.8)})
    B = Body(m, -13, 12.2)
    rs, ls = B.P((5.3, 21.0, 0)), B.P((-5.3, 21.0, 0))
    arms(m, {"right": (rs, (7.2, 15.6, -.3), (7.8, 12.4, -4.0)),
             "left": (ls, (-7.0, 15.4, -.2), (-7.4, 10.8, -1.4))})
    ha = m.arm_rest["right"][2]
    m.bone("gancho", "rightForearm", ha, tip=(ha[0] + 4, ha[1], ha[2] - 6))
    ALG = [("alga_a", (-7.6, 18.2, -1.8), 9.0), ("alga_b", (-9.4, 17.8, .0), 10.8), ("alga_c", (-8.0, 16.4, 1.5), 8.0),
           ("alga_d", (-6.8, 14.0, -2.4), 7.0), ("alga_e", (-10.8, 17.0, -1.2), 7.6)]
    for name, p, ln in ALG:
        m.bone(name, "leftForearm", p)
        m.bone(name + "2", name, (p[0] - .5, p[1] - ln * .55, p[2]))
    m.bone("nos", "body", B.P((2.4, 13, -2.6)))

    # ---- cabeça: gorro azul com nó atrás
    ear = {"east": [(.55, .45, .85, .75, SKIN[0])], "west": [(.55, .45, .85, .75, SKIN[0])]}
    head_cube(m, "head", "cabeca", (-4, 21.3, -6.2), (4, 29.3, 1.3), 1, ear, rot=[0, 0, 7], pivot=[0, 21.3, -2.3])
    cap = cloth(NAVY, 2, False)
    fita = over(cap, {f: [(0, .72, 1, 1, NAVY[1])] for f in ("north", "east", "west", "south")})
    m.box("head", "gorro", (-4.3, 27.6, -6.0), (4.3, 30.2, 2.1), fita)
    m.box("head", "gorro_nuca", (-4.2, 25.6, 1.3), (4.2, 28.0, 2.15), hem(cloth(NAVY, 1, False), (0, 2, 1, 3, 1, 0), 2))
    m.cbox("head", "gorro_no", (0, 26.8, 2.6), (2.0, 2.0, 1.2), cloth(NAVY_C, 0, False))
    m.seg("head", "gorro_ponta_r", (.6, 26.6, 2.7), (1.9, 23.2, 3.2), 1.3, .7, hem(cloth(NAVY, 1, False), (0, 2), 0), .2)
    m.seg("head", "gorro_ponta_l", (-.6, 26.6, 2.7), (-1.4, 23.8, 3.1), 1.3, .7, hem(cloth(NAVY, 3, False), (2, 0), 0), .2)

    # ---- tronco: camisa azul-marinho com decote em V e cintura
    vee = ["................", "....ssssssss....", ".....sssssss....", "......ssss......", ".......ss......."]
    front = pixmap(vee + ["................"] * 11, {"s": "66808c"}, cloth(NAVY, 0))
    B.box("body", "peito", (-4.3, 15.6, -2.5), (4.3, 22.0, 2.5), per(cloth(NAVY, 0), north=front))
    B.box("body", "barriga", (-3.9, 12.0, -2.25), (3.9, 16.0, 2.25), cloth(NAVY, 2))
    B.box("body", "gola", (-2.4, 21.6, -2.0), (2.4, 22.6, 2.0), skin(4))
    B.box("body", "ombro_r", (3.4, 19.6, -2.7), (5.6, 22.4, 2.7), cloth(NAVY, 3))
    B.box("body", "ombro_l", (-5.6, 19.6, -2.7), (-3.4, 22.4, 2.7), cloth(NAVY, 1))
    # corda cruzada no peito e nas costas, duas voltas na cintura, pontas soltas
    r = rope()
    B.seg("body", "corda_f", (-4.0, 22.2, -2.95), (3.6, 14.0, -2.75), .95, .7, r)
    B.seg("body", "corda_f2", (3.3, 22.2, -2.9), (2.2, 17.4, -2.95), .8, .6, rope(phase=2))
    B.seg("body", "corda_b", (-4.0, 22.2, 2.95), (3.6, 14.0, 2.75), .95, .7, r)
    B.seg("body", "corda_b2", (4.0, 22.2, 2.9), (-3.6, 14.4, 2.75), .95, .7, rope(phase=1))
    B.box("body", "corda_ombro", (-4.6, 21.9, -2.9), (-3.4, 22.8, 2.9), r)
    B.box("body", "corda_cinto1", (-4.35, 13.6, -2.75), (4.35, 14.6, 2.75), rope(phase=1))
    B.box("body", "corda_cinto2", (-4.25, 12.2, -2.65), (4.25, 13.1, 2.65), r)
    k = B.P((2.4, 12.6, -2.9))
    m.cbox("nos", "corda_no", k, (1.8, 1.8, 1.0), rope(phase=3))
    m.seg("nos", "corda_ponta1", k, (k[0] + .5, 7.4, k[2] - .5), .8, .6, r, .2)
    m.seg("nos", "corda_ponta2", k, (k[0] - 1.3, 8.8, k[2] - .4), .7, .6, rope(phase=2), .2)

    # ---- quadril, calça marrom rasgada, canelas e sapatos
    m.box("hips", "quadril", (-3.9, 10.4, -2.15), (3.9, 12.6, 2.15), cloth(BROWN, 0, False))
    for side, s, t in SIDES:
        h, k, a = (m.bones[f"{side}{n}"]["pivot"] for n in ("Leg", "Shin", "Foot"))
        x, z = a[0], a[2]
        m.seg(f"{side}Leg", f"coxa_{t}", h, k, 3.6, 3.8, cloth(BROWN, 1 + s), .5)
        m.seg(f"{side}Shin", f"calca_{t}", add(k, (0, .2, 0)), lerp(k, a, .66), 3.7, 3.8,
              hem(cloth(BROWN, 2 + s), (0, 2, 3, 1, 0, 2), s + 1, BROWN[0]), .2)
        m.seg(f"{side}Shin", f"canela_{t}", lerp(k, a, .3), a, 2.8, 2.7, skin(3 + s), .25)
        m.box(f"{side}Foot", f"sapato_{t}", (x - 1.75, 0, z - 3.1), (x + 1.75, 2.2, z + 1.7), cloth(BOOT, 1 + s, False))
        m.box(f"{side}Foot", f"sapato_sola_{t}", (x - 1.85, 0, z - 3.3), (x + 1.85, .7, z + 1.8), solid(BOOT[0]))

    # ---- braços
    for side, s, t in SIDES:
        sh, el, hand = m.arm_rest[side]
        a, fa = f"{side}Arm", f"{side}Forearm"
        m.seg(a, f"braco_{t}", sh, el, 3.2, 3.4, cloth(NAVY, 1 + s), .7)
        if s > 0:
            m.seg(fa, f"manga_{t}", el, lerp(el, hand, .72), 3.0, 3.1, cloth(NAVY, 3), .5)
            m.seg(fa, f"corda_pulso_{t}", lerp(el, hand, .55), lerp(el, hand, .8), 3.45, 3.55, rope(), .1)
            m.cbox(fa, f"mao_{t}", add(hand, (0, -.2, 0)), (2.8, 2.8, 2.8), skin(7))
            m.cbox(fa, f"polegar_{t}", add(hand, (-1.3, .5, -1.1)), (1.0, 1.4, 1.1), skin(2))
        else:
            m.seg(fa, f"manga_{t}", el, lerp(el, hand, .3), 3.3, 3.4, hem(cloth(NAVY, 0), (2, 4, 1, 3, 0, 2), 1), .4)
            m.seg(fa, f"antebraco_{t}", lerp(el, hand, .2), hand, 2.3, 2.4, skin(5), .3)
            m.cbox(fa, f"mao_{t}", add(hand, (0, -.5, 0)), (2.5, 2.6, 2.5), skin(1))
    # algas abrindo da manga esquerda (dois elos cada)
    for i, (name, p, ln) in enumerate(ALG):
        mid = (p[0] - .5, p[1] - ln * .55, p[2])
        m.seg(name, f"{name}_1", p, mid, 1.15, .7, strand(ALGA, i, False), .25)
        m.seg(name + "2", f"{name}_2", mid, (mid[0] + (.7 if i % 2 else -.9), p[1] - ln, mid[2]), .95, .6, strand(ALGA, i + 2), .25)
    m.seg("leftForearm", "alga_tufo", (-6.8, 17.6, -.4), (-8.6, 14.2, -.8), 3.6, 3.4, strand(ALGA, 1), .2)
    m.seg("leftArm", "alga_ombro", (ls[0] - .4, ls[1] + 1.4, ls[2]), (-8.2, 17.0, -.6), 2.0, 3.9, strand(ALGA, 4), .2)

    # ---- gancho enferrujado: punho, haste, curva e farpa
    d = unit((.8, .1, -.6))
    p0, p1 = add(ha, d, -2.8), add(ha, d, 7.8)
    m.seg("gancho", "gancho_cabo", add(ha, d, -2.0), add(ha, d, 1.6), 1.3, 1.3, planks(WOOD, 1), .2)
    m.seg("gancho", "gancho_guarda", add(add(ha, d, 1.9), (0, -1.5, 0)), add(add(ha, d, 1.9), (0, 1.5, 0)), 1.0, 1.0, rusty(RUST, 2), 0)
    m.seg("gancho", "gancho_haste", add(ha, d, 1.2), p1, 1.45, 1.45, rusty(RUST, 0), .4)
    m.seg("gancho", "gancho_punho", add(p0, d, .2), add(p0, d, .9), 1.7, 1.7, rusty(IRON, 1), 0)
    q = add(p1, (0, -4.4, 0))
    m.seg("gancho", "gancho_curva", add(p1, (0, .6, 0)), q, 1.45, 1.45, rusty(RUST, 1), .1)
    q2 = add(q, d, -3.3)
    m.seg("gancho", "gancho_volta", q, q2, 1.25, 1.25, rusty(RUST, 3), .4)
    m.seg("gancho", "gancho_farpa", q2, add(q2, (0, 2.3, 0)), 1.0, 1.0, rusty(RUST, 4), .1)

    # ---- coral (braço direito, orelha, quadril) e cracas (ombro esquerdo, têmpora, coxa)
    coral(m, "rightArm", "ombro", (rs[0] + 1.3, rs[1] - .6, rs[2] - .4), (1, 0, -.3), ORANGE, 2.6)
    coral(m, "rightArm", "braco", (7.9, 17.0, -1.0), (1, 0, -.4), PINK, 2.4)
    coral(m, "head", "orelha", (-4.1, 23.6, .2), (-1, 0, .2), ORANGE, 2.0)
    coral(m, "leftLeg", "coxa", (-4.0, 9.0, .6), (-1, 0, .3), PINK, 1.6)
    barnacles(m, "body", "ombro", [B.P((-4.6, 22.7, -1.4)), B.P((-3.4, 22.8, .2)), B.P((-5.4, 21.2, -2.9))], 2)
    barnacles(m, "head", "temp", [(4.1, 24.6, -.6), (4.1, 23.2, -2.0), (4.1, 23.0, .4)], 0)
    barnacles(m, "body", "peito", [B.P((-1.6, 16.4, -2.8)), B.P((-.2, 15.6, -2.8))], 2)
    barnacles(m, "rightLeg", "perna", [(3.6, 9.4, -2.1), (2.4, 8.4, -2.3)], 2)

    anim_marujo(m)
    write(m, metals=("gancho_",))


def marujo_rest(m):
    return dict(BASE, **hand_rest(m), gw=0, gyaw=0, gpitch=0, groll=0, al=0)


def marujo_pose(m):
    def fn(P):
        pose = common_pose(m, P)
        arm_pose(m, pose, P)
        g = mmul(mt(arm_frame(pose, "right")), mmul(euler((0, P["gyaw"], 0)), euler((P["gpitch"], 0, P["groll"]))))
        e = to_euler(g, (0, 0, 0))
        pose["gancho"] = {"r": [v * P["gw"] for v in e]}
        lean = P["bx"]
        for i, n in enumerate(("alga_a", "alga_b", "alga_c", "alga_d", "alga_e")):
            a = math.sin(TAU * P["t"] + i * 1.3)
            F = arm_frame(pose, "left")
            F = mmul(euler((lean, 0, 0)), F)
            e = to_euler(mt(F), (0, 0, 0))  # as algas tendem a ficar penduradas na vertical
            k = .75
            pose[n] = {"r": [e[0] * k + P["amp"] * a + P["al"], e[1] * k, e[2] * k + P["amp"] * .6 * math.cos(TAU * P["t"] + i)]}
            pose[n + "2"] = {"r": [P["amp"] * 1.4 * math.sin(TAU * P["t"] + i * 1.3 - 1.0) + P["al"] * .5, 0, 0]}
        pose["nos"] = {"r": [max(0, pose["rightLeg"]["r"][0]) * .8 - P["bx"] * .5 + P["al"] * .3, 0, 0]}
        ground(m, pose, P, ("alga", "gancho", "nos"))
        low = lows(m, pose, lambda c: c["bone"] == "gancho")
        if low < .05:
            pose["gancho"]["p"] = mv(mt(m.world(pose)["rightForearm"][0]), (0, .05 - low, 0))
        return pose
    return fn


def anim_marujo(m):
    R = marujo_rest(m)

    def idle(t):
        a = TAU * t / 3.0
        br = math.sin(a)
        return dict(R, bx=-.8 * br, hy=4 * math.sin(a), hx=.8 * br, rhy=R["rhy"] + .25 * br, lhy=R["lhy"] + .2 * br,
                    t=t / 3.0, amp=4)

    def move(t):
        T = .64
        ph = t / T
        a = TAU * ph
        P = dict(R, crouch=1.5 - .45 * math.cos(2 * a), bx=-17, by=6 * math.sin(a), hx=13, hy=-4 * math.sin(a),
                 splay=0, t=ph, amp=13, al=-20, gw=1, gyaw=58, gpitch=-6, **H("r", 8.6, 14.2, 3.0, 2.0, -.5, -1.0))
        P["rfz"], P["rfy"] = gait(ph, 12.0, 3.6, .46)
        P["lfz"], P["lfy"] = gait(ph + .5, 12.0, 3.6, .46)
        P["rfz"] += 2.6  # tira o passo parado do repouso
        P["lfz"] -= 2.8
        # braço esquerdo em oposição à perna esquerda
        sw = math.cos(a)  # +1: perna direita na frente
        P.update(H("l", -7.6, 12.6 + 1.6 * max(0, sw), -1.4 - 4.6 * sw, -1.6, -.2, 1.2))
        return P

    w0 = idle(0)
    # preparo: gancho no alto e atrás da cabeça, corpo torcido, mão esquerda à frente
    cock = dict(H("r", 9.6, 29.0, 2.6, 2.0, -1.0, .8), **H("l", -4.4, 17.4, -8.0, -2.0, -1.0, .8),
                by=-26, bx=4, hy=24, hx=-2, crouch=2.0, rfz=3.0, lfz=-3.4, splay=5, gw=1, gyaw=20, gpitch=55, groll=20, al=14)
    w_end = dict(cock, by=-30, **H("r", 10.0, 29.6, 3.0, 2.0, -1.0, .8))
    windup = track(R, [(0, {}, "lin"), (.3, cock, "out"), (.5, w_end, "io")])
    mid = dict(cock, **H("r", 7.0, 26.0, -7.0, 2.0, -.5, .5), by=0, bx=-10, crouch=2.4, adv=1.0, gpitch=8, gyaw=55)
    hit_ = dict(H("r", .0, 19.6, -12.0, 2.0, -.6, .8), **H("l", -9.4, 14.0, 1.6, -1.5, -.5, 1.0),
                by=26, bx=-22, hy=-22, hx=14, crouch=3.0, adv=5.0, rfz=-2.4, lfz=4.4, splay=5, gw=1, gyaw=72, gpitch=-14, groll=-10, al=-26)
    follow = dict(hit_, **H("r", -2.0, 14.6, -9.6, 2.0, -.6, .8), by=32, gpitch=-48)
    atk = track(R, [(0, w_end, "lin"), (.06, mid, "in"), (.12, hit_, "lin"), (.18, hit_, "lin"), (.25, follow, "out")])
    stuck = dict(follow, bx=-28, crouch=3.6, hx=16, al=10, **H("r", -1.6, 11.0, -8.4, 2.0, -.6, .8))
    back = dict(H("r", 7.6, 12.4, -6.0, 1.5, -.4, .9), bx=-10, crouch=1.6, gw=1, gyaw=10, gpitch=-20, al=6)
    rec = track(R, [(0, follow, "lin"), (.18, stuck, "out"), (.32, dict(stuck, bx=-25, hx=20), "io"),
                    (.48, back, "io"), (.6, {}, "io")])
    flinch = dict(bx=17, by=-14, hx=-20, hr=-8, hipz=1.4, crouch=1.2, rfz=2.0, gw=.4, gpitch=40, al=22,
                  **H("r", 10.4, 16.0, -1.0, 2.0, 0, 1.0), **H("l", -10.4, 16.0, 0, -2.0, 0, 1.0))
    hit = track(R, [(0, {}, "lin"), (.08, flinch, "out"), (.17, dict(flinch, bx=11, hr=-4), "io"), (.35, {}, "io")])
    knee = dict(crouch=5.6, rfz=3.0, lfz=4.6, bx=-14, hx=-18, by=8, gw=.8, gpitch=-30, al=16, splay=3,
                **H("r", 8.0, 11.0, -3.0, 2.0, 0, 1.0), **H("l", -7.6, 10.0, -3.0, -2.0, 0, 1.0))
    down = dict(knee, crouch=6.4, fx=-83, bx=-6, hx=26, hr=16, hy=20, al=40,
                **H("r", 9.6, 23.0, -5.0, 2.0, 0, 1.0), **H("l", -8.6, 13.0, .4, -2.0, 0, 1.0), gpitch=10, rfz=2.0, lfz=3.0)
    death = track(R, [(0, {}, "lin"), (.2, dict(flinch, bx=20, hx=-24), "out"), (.56, knee, "in"), (.7, dict(knee, bx=-9), "io"),
                      (1.06, down, "in"), (1.13, dict(down, fx=-80), "out"), (1.2, down, "in")])
    bake(m, marujo_pose(m), [("idle", 3.0, "loop", idle, None), ("move", .64, "loop", move, "idle"),
                             ("windup", .5, "hold", windup_from(windup, w0), "idle"),
                             ("attack", .25, "hold", atk, "windup"), ("recovery", .6, "once", to_idle(rec, w0, .6, .14), "attack"),
                             ("hit", .35, "once", to_idle(windup_from(hit, w0), w0, .35, .12), "idle"),
                             ("death", 1.2, "hold", windup_from(death, w0), "idle")])


# ================================================================ 2. ARPOADOR
HARP_C = (.6, 13.6, -5.6)
HARP_D = unit((-1.0, .34, -.10))


def harpoon_cubes(m, bone, prefix, butt, d, length, seed=0, head=RUST):
    """haste de madeira escura, cabeça de ferro com farpas; d = direção do cabo para a ponta."""
    tip = add(butt, d, length)
    m.seg(bone, f"{prefix}haste", butt, tip, 1.05, 1.05, planks(STAVE, seed), .2)
    m.seg(bone, f"{prefix}conto", add(butt, d, -.6), add(butt, d, .8), 1.5, 1.5, rusty(RUST, seed + 1), 0)
    side = unit((-d[1], d[0], 0)) if abs(d[2]) < .9 else (1, 0, 0)
    if side[1] < 0:
        side = [-v for v in side]
    m.seg(bone, f"{prefix}ponta", add(tip, d, -.4), add(tip, d, 2.6), 1.2, 1.2, rusty(head, seed + 2), .1)
    for k, sg in enumerate((1, -1)):
        base = add(tip, d, 2.2)
        end = add(add(tip, side, 1.9 * sg), d, -.5)
        m.seg(bone, f"{prefix}farpa{k}", base, end, .95, .95, rusty(head, seed + 3 + k), .15)
    m.seg(bone, f"{prefix}amarra", add(tip, d, -2.0), add(tip, d, -.7), 1.55, 1.55, rope(), 0)


def build_arpoador():
    m = Rig("mare_arpoador")
    biped(m, (2.2, 13.0, .9), (2.25, 7.4, -1.1), (2.3, 2.0, .2), 13.4, (0, 22.3, -4.3))
    B = Body(m, -20, 13.2)
    rs, ls = B.P((4.5, 22.4, 0)), B.P((-4.5, 22.4, 0))
    hr_ = add(HARP_C, HARP_D, -6.0)
    hl_ = add(HARP_C, HARP_D, 6.4)
    arms(m, {"right": (rs, (7.0, 16.4, -1.0), hr_), "left": (ls, (-6.9, 17.2, -2.6), hl_)})
    m.bone("arpao", "body", HARP_C)
    BAR = B.P((0, 18.5, 4.8))
    m.bone("barril", "body", BAR)
    m.bone("reserva", "barril", B.P((2.0, 23.5, 4.8)))
    m.bone("aljava", "barril", B.P((-1.0, 23.5, 4.8)))

    ear = {"east": [(.5, .45, .8, .75, SKIN[0])], "west": [(.5, .45, .8, .75, SKIN[0])],
           "up": [(.55, .1, .9, .45, SKIN[1])], "south": [(.1, .15, .45, .4, SKIN[1]), (.5, .55, .85, .8, SKIN[3])]}
    tilt, piv = [0, 0, -9], [0, 22.3, -4.3]
    head_cube(m, "head", "cabeca", (-4.8, 21.6, -8.6), (3.2, 29.6, -1.2), 6, ear, rot=tilt, pivot=piv)

    B.box("body", "pescoco", (-1.7, 21.8, -2.2), (1.7, 24.6, 1.0), skin(2))
    torn = over(cloth(OLIVE, 1), {"north": [(.12, .55, .4, .72, SKIN[2]), (.55, .72, .88, .92, SKIN[1]), (.3, 0, .7, .18, SKIN[2]),
                                            (.38, .18, .62, .3, SKIN[1])],
                                  "south": [(.2, .6, .5, .8, SKIN[2])]})
    B.box("body", "peito", (-3.4, 16.6, -1.9), (3.4, 23.0, 1.9), torn)
    B.box("body", "ventre", (-2.9, 13.0, -1.7), (2.9, 16.8, 1.7), over(skin(3), {"north": [(0, .7, 1, 1, OLIVE[2]), (.0, .5, .3, .7, OLIVE[1])]}))
    lapel = lambda s: over(cloth(VEST, 1 + s), {"north": [(.62 if s < 0 else 0, 0, 1 if s < 0 else .38, 1, VEST[3]),
                                                          (.42, .3, .6, .4, BRASS[2]), (.42, .62, .6, .72, BRASS[1])]})
    for s, t in ((1, "r"), (-1, "l")):
        x0, x1 = sorted((1.5 * s, 4.3 * s))
        B.box("body", f"colete_{t}", (x0, 15.4, -2.5), (x1, 23.2, -1.5), lapel(s))
        x0, x1 = sorted((3.2 * s, 4.2 * s))
        B.box("body", f"colete_lado_{t}", (x0, 15.6, -1.5), (x1, 21.0, 2.3), cloth(VEST, 2 + s))
        x0, x1 = sorted((1.2 * s, 4.4 * s))
        B.box("body", f"colete_ombro_{t}", (x0, 22.6, -2.4), (x1, 23.7, 2.4), cloth(VEST, s + 1, False))
    B.box("body", "colete_costas", (-4.2, 15.4, 1.7), (4.2, 23.2, 2.4), hem(cloth(VEST, 0), (0, 2, 1, 0, 3, 1), 1))
    B.box("body", "cinto", (-3.2, 12.8, -2.0), (3.2, 14.0, 2.0), rope())
    m.box("hips", "quadril", (-3.3, 11.2, -.9), (3.3, 13.6, 2.6), cloth(OLIVE, 0, False))

    for side, s, t in SIDES:
        h, k, a = m.bones[f"{side}Leg"]["pivot"], m.bones[f"{side}Shin"]["pivot"], m.bones[f"{side}Foot"]["pivot"]
        x = h[0]
        m.seg(f"{side}Leg", f"coxa_{t}", h, k, 3.0, 3.2, over(cloth(OLIVE, 1 + s), {"north": [(.15, .5, .6, .68, SKIN[1])]}), .45)
        m.seg(f"{side}Shin", f"calca_{t}", add(k, (0, .3, 0)), lerp(k, a, .5), 3.2, 3.4, hem(cloth(OLIVE, 2 + s), (0, 3, 1, 2, 0, 1), s + 1), .2)
        m.seg(f"{side}Shin", f"canela_{t}", k, a, 2.3, 2.4, skin(4 + s), .3)
        m.box(f"{side}Foot", f"pe_{t}", (x - 1.5, 0, -2.9), (x + 1.5, 2.0, 1.5), skin(1 + s))
        m.box(f"{side}Foot", f"dedos_{t}", (x - 1.65, 0, -3.8), (x + 1.65, 1.1, -2.7), over(skin(2), {"north": [(.3, 0, .4, 1, SKIN[0]), (.62, 0, .72, 1, SKIN[0])]}))
        sh, el, hand = m.arm_rest[side]
        m.seg(f"{side}Arm", f"braco_{t}", sh, el, 2.4, 2.6, skin(5 + s), .6)
        m.seg(f"{side}Forearm", f"antebraco_{t}", el, hand, 2.1, 2.2, skin(2 + s), .4)
        m.seg(f"{side}Forearm", f"pulso_{t}", lerp(el, hand, .66), lerp(el, hand, .82), 2.6, 2.7, rope(phase=s), 0)
        m.cbox(f"{side}Forearm", f"mao_{t}", hand, (2.7, 2.5, 2.6), skin(6 + s))

    harpoon_cubes(m, "arpao", "arpao_", add(HARP_C, HARP_D, -12.0), HARP_D, 22.0, 0,
                  pal("3a3634", "5c5854", "8c877f", "bcb6aa"))

    # barril de arpões nas costas: aduelas, três aros, boca escura e tiras
    st = lambda k: planks(STAVE, k)
    B.box("barril", "barril_corpo", (-3.5, 14.2, 2.6), (3.5, 23.6, 7.4), st(1))
    for i, x in enumerate((-4.0, -1.9, .2, 2.3)):
        B.box("barril", f"aduela_b{i}", (x, 13.8, 7.1), (x + 1.7, 23.9, 7.9), st(i))
    for s, t in ((1, "r"), (-1, "l")):
        x0, x1 = sorted((3.3 * s, 4.1 * s))
        B.box("barril", f"aduela_l{t}", (x0, 13.9, 3.2), (x1, 23.7, 6.8), st(3 + s))
    for i, y in enumerate((14.4, 18.4, 22.2)):
        B.box("barril", f"aro{i}", (-4.3, y, 2.4), (4.3, y + 1.0, 8.1), rusty(RUST, i))
    B.box("barril", "barril_boca", (-3.0, 23.55, 3.1), (3.0, 24.0, 6.9), solid("140c08"))
    for i, (x0, z0, x1, z1) in enumerate(((-4.1, 2.4, 4.1, 3.2), (-4.1, 6.9, 4.1, 7.9), (-4.1, 3.2, -3.0, 6.9), (3.0, 3.2, 4.1, 6.9))):
        B.box("barril", f"barril_borda{i}", (x0, 23.4, z0), (x1, 24.6, z1), planks(STAVE, i + 2))
    # arpões de reserva (um deles é o que ele puxa na recuperação)
    for i, (bone, x, lean_x, lean_z, ln, z) in enumerate((("aljava", -1.8, -1.6, .6, 12.4, 4.6), ("aljava", .2, 1.4, 1.8, 13.8, 5.6),
                                                          ("reserva", 2.0, 5.2, 1.2, 12.8, 4.8))):
        b0 = B.P((x + 3.9, 21.0, z))
        d = unit((lean_x, ln, lean_z))
        harpoon_cubes(m, bone, f"res{i}_", b0, d, ln - 1.0, i + 1)

    coral(m, "head", "topo", (-3.4, 29.3, -3.2), (-.5, 0, 0), PINK, 2.2)
    coral(m, "head", "lado", (-3.9, 26.2, -3.0), (-1, 0, 0), ORANGE, 1.8)
    coral(m, "rightArm", "cotovelo", (7.6, 16.8, -.8), (1, 0, .2), ORANGE, 2.2)
    coral(m, "leftArm", "braco", (-6.6, 19.6, -1.6), (-1, 0, 0), PINK, 2.0)
    coral(m, "rightShin", "perna", (3.6, 6.4, -.6), (1, 0, 0), PINK, 1.8)
    barnacles(m, "rightArm", "ombro", [(rs[0] + 1.4, rs[1] - 1.4, rs[2]), (rs[0] + 1.3, rs[1] - 3.0, rs[2] + .4)], 0)
    barnacles(m, "leftLeg", "coxa", [(-3.9, 10.2, .2), (-3.95, 8.8, -.6)], 0)
    barnacles(m, "rightLeg", "joelho", [(3.0, 8.4, -2.4), (1.9, 7.2, -2.7)], 2)

    anim_arpoador(m)
    write(m, metals=("res0_ponta", "res1_ponta", "res2_ponta", "arpao_ponta", "aro"))


def arpoador_rest(m):
    return dict(BASE, **hand_rest(m), ax=HARP_C[0], ay=HARP_C[1], az=HARP_C[2], dx=HARP_D[0], dy=HARP_D[1], dz=HARP_D[2],
                shk=1, rgrip=1, lgrip=1, gr=-6.0, gl=6.4, res=1, rx_=0, ry_=0, rz_=0, rs=0)


def aim_rot(d0, d1):
    """menor rotação d0 -> d1, contínua para d1 longe de -d0."""
    a, b = unit(d0), unit(d1)
    v = [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]]
    c = max(-1, min(1, sum(x * y for x, y in zip(a, b))))
    s = math.sqrt(sum(x * x for x in v))
    if s < 1e-7:
        return [[1, 0, 0], [0, 1, 0], [0, 0, 1]]
    k = [x / s for x in v]
    K = [[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]]
    KK = mmul(K, K)
    return [[(1 if i == j else 0) + s * K[i][j] + (1 - c) * KK[i][j] for j in range(3)] for i in range(3)]


def arpoador_pose(m):
    def fn(P):
        pose = common_pose(m, P)
        C = [P["ax"], P["ay"], P["az"]]
        d = unit([P["dx"], P["dy"], P["dz"]])
        hands = {}
        for side, s, t in SIDES:
            own = [P[f"{t}h{a}"] for a in "xyz"]
            grip = add(C, d, P[f"g{t}"])
            hands[side] = lerp(own, grip, P[f"{t}grip"])
        arm_pose(m, pose, P, hands)
        pose["arpao"] = {"R": aim_rot(HARP_D, d), "p": [a - b for a, b in zip(C, HARP_C)], "s": [P["shk"]] * 3}
        pose["reserva"] = {"s": [P["res"]] * 3, "r": [P["rs"], 0, P["rs"] * .3]}
        pose["barril"] = {"r": [P["rx_"], 0, P["rz_"]]}
        pose["aljava"] = {"r": [P["rs"], 0, P["rs"] * .5]}
        ground(m, pose, P, ("arpao", "reserva", "aljava"))
        if P["shk"] > .05:
            low = lows(m, pose, lambda c: c["bone"] == "arpao")
            if low < .05:
                M = m.world(pose)["body"][0]
                pose["arpao"]["p"] = add(pose["arpao"]["p"], mv(mt(M), (0, .05 - low, 0)))
        return pose
    return fn


def anim_arpoador(m):
    R = arpoador_rest(m)

    def idle(t):
        a = TAU * t / 3.0
        br = math.sin(a)
        return dict(R, bx=-.9 * br, hx=1.2 * br, hy=5 * math.sin(a), ay=R["ay"] + .25 * br, rs=.6 * br)

    def move(t):
        T = .9
        ph = t / T
        a = TAU * ph
        P = dict(R, crouch=1.1 - .35 * math.cos(2 * a), bx=-5, by=5 * math.sin(a), hy=-4 * math.sin(a), hx=2 + 2 * math.cos(2 * a),
                 ay=R["ay"] + .45 * math.cos(2 * a), az=R["az"] + .9 * math.cos(a), ax=R["ax"], rs=3 * math.sin(2 * a), rz_=2.5 * math.sin(a))
        P["rfz"], P["rfy"] = gait(ph, 10.0, 2.6, .55)
        P["lfz"], P["lfy"] = gait(ph + .5, 10.0, 2.6, .55)
        return P

    w0 = idle(0)
    # preparo de dardo: arpão acima do ombro direito apontado para o alvo, braço esquerdo estendido à frente
    d_aim = unit((-.86, .14, -.5))
    up = dict(ax=9.2, ay=30.4, az=-4.6, dx=d_aim[0], dy=d_aim[1], dz=d_aim[2], gr=-2.0, lgrip=0,
              by=-16, bx=12, hy=14, hx=-4, crouch=2.8, rfz=3.6, lfz=-4.6, splay=7, rx_=24, rs=42,
              **H("l", -13.6, 22.0, -4.0, -.5, -2.5, .6))
    up["rpx"], up["rpy"], up["rpz"] = 2.5, -.4, .6
    lift = dict(ax=8.0, ay=21.0, az=-6.0, dx=-.55, dy=.25, dz=-.8, gr=-3.0, lgrip=.45, by=-16, bx=6, hy=12, crouch=1.6,
                rpx=2.2, rpy=-1.0, rpz=1.0, rfz=2.0, lfz=-2.6, splay=3)
    pulled = dict(up, ax=10.0, ay=30.6, az=-2.4, by=-24, bx=18, hx=-8, crouch=3.6)
    windup = track(R, [(0, {}, "lin"), (.24, lift, "io"), (.55, up, "out"), (.82, dict(up, az=.2), "lin"), (1.0, pulled, "io")])
    thrown = dict(up, ax=3.4, ay=24.0, az=-15.4, dx=-.03, dy=-.03, dz=-1.0, by=20, bx=-20, hy=-16, hx=16, crouch=3.0, adv=1.8,
                  rfz=-.6, lfz=1.0, rx_=-6, rs=10, **H("l", -8.6, 16.0, 1.6, -2.0, .4, -1.2))
    empty = dict(thrown, shk=0, rgrip=0, **H("r", 1.6, 18.0, -10.6, 2.6, -.6, .4))
    after = dict(empty, bx=-30, by=28, adv=2.4, crouch=3.6, rs=-6, **H("r", -3.0, 11.6, -7.6, 2.0, -.4, .8))
    mid = dict(up, ax=6.6, ay=29.6, az=-9.0, dx=-.3, dy=.06, dz=-.95, by=-4, bx=0, adv=.8, **H("l", -12.0, 19.0, -3.0))
    atk = track(R, [(0, pulled, "lin"), (.06, mid, "in"), (.12, thrown, "lin"), (.19, empty, "out"), (.3, after, "out")])

    def attack(t):
        P = atk(t)
        if t > .1201:
            P["shk"] = 0.0
        return P

    # recuperação: aberto e curvado; leva a mão direita ao barril e puxa outro arpão
    reach = dict(shk=0, rgrip=0, lgrip=0, by=-22, bx=-14, hy=18, hx=6, crouch=2.6, rfz=1.6, lfz=-2.0, splay=3,
                 **H("r", 5.6, 28.6, 4.6, 3.0, .4, -.2), **H("l", -8.0, 14.6, -3.0, -1.5, -.2, 1.2))
    grab = dict(reach, **H("r", 3.6, 29.6, 5.6, 3.0, .4, -.2), res=1, bx=-18, rs=4)
    drawn = dict(reach, res=0, shk=1, rgrip=1, ax=7.4, ay=28.0, az=1.0, dx=-.3, dy=.9, dz=-.35, gr=-2.0, by=-14, bx=-6,
                 rpx=.6, rpy=-.6, rpz=1.6)
    bring = dict(rpx=.3, rpy=-.8, rpz=1.6, rgrip=1, lgrip=.7, ax=4.0, ay=18.0, az=-7.4, dx=-.9, dy=.45, dz=-.3, by=-4, bx=-6, crouch=1.4, res=0)
    rec = track(R, [(0, after, "lin"), (.14, dict(after, bx=-33), "out"), (.36, reach, "io"), (.46, grab, "io"),
                    (.62, drawn, "io"), (.76, bring, "io"), (.9, {}, "io")])

    def recovery(t):
        P = to_idle(rec, w0, .9, .1)(t)
        P["shk"] = 0.0 if t < .47 else 1.0
        P["res"] = 1.0 if t < .47 or t > .86 else 0.0
        return P

    flinch = dict(bx=19, by=-16, hx=-22, hr=-9, hipz=1.4, crouch=1.4, rfz=2.0, ay=16.6, az=-3.0, dx=-.8, dy=.6, rs=14, lgrip=0,
                  **H("l", -10.0, 18.0, -1.0, -2.0, 0, 1.0))
    hit = track(R, [(0, {}, "lin"), (.08, flinch, "out"), (.17, dict(flinch, bx=12, rs=-9), "io"), (.35, {}, "io")])
    knee = dict(crouch=6.0, rfz=3.4, lfz=4.4, bx=-6, hx=-14, rgrip=0, lgrip=0, ax=8.5, ay=8.0, az=-9.0, dx=-.9, dy=.0, dz=-.4, rs=10,
                **H("r", 6.0, 11.0, -5.0, 2.0, 0, 1.0), **H("l", -6.0, 11.0, -5.0, -2.0, 0, 1.0))
    down = dict(knee, crouch=6.6, fx=-80, bx=4, hx=28, hy=24, hr=14, ax=11.0, ay=14.0, az=-9.0, dx=-.3, dy=1.0, dz=.05, rs=-22, rx_=8,
                **H("r", 9.0, 26.0, -6.0, 2.0, 0, 1.0), **H("l", -8.0, 14.0, -1.0, -2.0, 0, 1.0))
    death = track(R, [(0, {}, "lin"), (.2, dict(flinch, bx=24, hx=-26), "out"), (.58, knee, "in"), (.72, dict(knee, bx=0), "io"),
                      (1.06, down, "in"), (1.13, dict(down, fx=-76), "out"), (1.2, down, "in")])
    bake(m, arpoador_pose(m), [("idle", 3.0, "loop", idle, None), ("move", .9, "loop", move, "idle"),
                               ("windup", 1.0, "hold", windup_from(windup, w0), "idle"),
                               ("attack", .3, "hold", attack, "windup"), ("recovery", .9, "once", recovery, "attack"),
                               ("hit", .35, "once", to_idle(windup_from(hit, w0), w0, .35, .12), "idle"),
                               ("death", 1.2, "hold", windup_from(death, w0), "idle")])


# ================================================================ 3. CASCO
HULL_C = (-11.6, 17.8, -2.6)
HULL_ROT = (0, 30, 11)   # virado um pouco para fora, alto do casco para o lado esquerdo
# braço esquerdo atrás das tábuas (parâmetro "back"; 0 na guarda e no impacto):
HULL_FWD = 5.0       # o casco vai para a frente só em profundidade (a silhueta de frente não muda)
GRIP_BACK = 6.0      # pega da mão esquerda atrás das tábuas
POLE_BACK = (-0.8, -0.5, 1.0)  # cotovelo para trás


def hull_point(local):
    R = mmul(mmul(euler((0, 0, HULL_ROT[2])), euler((0, HULL_ROT[1], 0))), euler((HULL_ROT[0], 0, 0)))
    return add(HULL_C, mv(R, local))


def build_casco():
    m = Rig("mare_casco")
    biped(m, (3.6, 14.4, .4), (3.7, 8.2, -.3), (3.8, 2.6, .2), 15.0, (0, 28.4, -2.4))
    B = Body(m, -8, 14.6)
    rs, ls = B.P((8.2, 26.4, 0)), B.P((-8.2, 26.4, 0))
    arms(m, {"right": (rs, (11.4, 19.6, .2), (11.6, 12.6, -1.8)),
             "left": (ls, (-10.4, 20.0, 1.6), hull_point((1.0, .5, 3.0)))})
    m.bone("casco", "root", HULL_C)
    ALG = [("alga_a", (-3.6, 9.0, -1.4), 6.6), ("alga_b", (3.2, -2.0, -1.4), 7.6), ("alga_c", (-1.0, -9.0, -1.4), 5.4)]
    for name, p, _ in ALG:
        m.bone(name, "casco", hull_point(p))

    ear = {"east": [(.5, .45, .8, .75, SKIN[0])], "west": [(.5, .45, .8, .75, SKIN[0])],
           "up": [(.1, .15, .4, .45, SKIN[1])], "south": [(.15, .2, .35, .4, SKIN[1]), (.6, .5, .8, .7, SKIN[1])]}
    head_cube(m, "head", "cabeca", (-4, 28.2, -6.4), (4, 36.4, 1.0), 9, ear)

    # ---- tronco largo com gola de marinheiro
    torn = lambda seed: over(cloth(NAVY, seed), {"north": [(.1, .42, .26, .56, SKIN[1]), (.14, .56, .2, .66, SKIN[2])],
                                                 "south": [(.7, .6, .84, .74, SKIN[2])]})
    neck = ["............................", "......ssssssssssssssss......", "........ssssssssssss........", "..........ssssssss..........",
            "............ssss............", ".............ss............."]
    chest = pixmap(neck + ["............................"] * 16, {"s": "66808c"}, torn(0))
    B.box("body", "peito", (-7.2, 19.6, -3.9), (7.2, 28.0, 3.9), per(torn(1), north=chest))
    B.box("body", "tronco_meio", (-6.2, 17.0, -3.5), (6.2, 20.0, 3.5), hem(cloth(NAVY, 2), (0, 2, 3, 0, 1, 4, 0, 1), 0, NAVY[0]))
    B.box("body", "barriga", (-5.4, 14.0, -3.1), (5.4, 18.2, 3.1), over(skin(2), {"north": [(.0, .0, .3, .45, NAVY[1]), (.75, .0, 1, .7, NAVY[1])]}))
    B.box("body", "pescoco", (-2.6, 27.4, -3.0), (2.6, 29.4, 1.8), skin(5))
    white = solid("c9cfd8")
    for s, t in ((1, "r"), (-1, "l")):
        B.seg("body", f"gola_{t}", (5.6 * s, 28.2, -4.1), (.5 * s, 22.6, -4.35), 2.4, .8, cloth(NAVY_C, 1 + s, False))
        B.seg("body", f"gola_friso_{t}", (5.0 * s, 28.0, -4.65), (.45 * s, 23.2, -4.85), .5, .4, white)
        x0, x1 = sorted((2.6 * s, 6.6 * s))
        B.box("body", f"gola_ombro_{t}", (x0, 27.8, -4.2), (x1, 28.9, 4.2), cloth(NAVY_C, 0, False))
    B.seg("body", "laco_a", (-.8, 22.8, -4.6), (-1.8, 20.4, -4.6), 1.1, .6, cloth(NAVY_C, 3, False))
    B.seg("body", "laco_b", (.8, 22.8, -4.6), (1.6, 20.8, -4.6), 1.1, .6, cloth(NAVY_C, 3, False))
    flap = over(cloth(NAVY_C, 0, False), {"south": [(.06, .08, .12, .9, hexc("c9cfd8")), (.88, .08, .94, .9, hexc("c9cfd8")),
                                                    (.06, .82, .94, .9, hexc("c9cfd8"))]})
    B.box("body", "gola_costas", (-6.0, 21.6, 3.9), (6.0, 28.6, 4.7), flap)
    B.box("body", "cinto", (-5.7, 13.6, -3.4), (5.7, 15.4, 3.4), cloth(VEST, 0, False))
    m.box("hips", "quadril", (-5.4, 11.6, -2.8), (5.4, 14.6, 3.2), cloth(NAVY, 3, False))

    for side, s, t in SIDES:
        x = 3.7 * s
        m.seg(f"{side}Leg", f"coxa_{t}", (x - .1 * s, 13.8, .4), (x, 8.2, -.3), 4.8, 5.0, cloth(NAVY, 1 + s), .5)
        m.box(f"{side}Shin", f"calca_{t}", (x - 2.55, 4.4, -2.9), (x + 2.55, 8.8, 2.3), hem(cloth(NAVY, 2 + s), (0, 3, 1, 4, 0, 2), s + 1, NAVY[0]))
        m.box(f"{side}Shin", f"canela_{t}", (x - 1.9, 2.4, -1.7), (x + 1.9, 7.4, 1.9), skin(6 + s))
        m.box(f"{side}Foot", f"pe_{t}", (x - 2.4, 0, -3.2), (x + 2.4, 2.8, 2.6), skin(3 + s))
        m.box(f"{side}Foot", f"dedos_{t}", (x - 2.6, 0, -4.7), (x + 2.6, 1.7, -3.0),
              over(skin(4), {"north": [(.2, 0, .28, 1, SKIN[0]), (.46, 0, .54, 1, SKIN[0]), (.72, 0, .8, 1, SKIN[0])]}))
        sh, el, hand = m.arm_rest[side]
        a, fa = f"{side}Arm", f"{side}Forearm"
        x0, x1 = sorted((6.4 * s, 11.4 * s))
        B.box(a, f"ombreira_{t}", (x0, 23.4, -3.7), (x1, 28.6, 3.7), hem(cloth(NAVY, 3 + s), (0, 1, 2, 0, 3, 1), s + 1))
        m.seg(a, f"braco_{t}", sh, el, 4.4, 4.8, cloth(NAVY, 1 + s), .6)
        m.seg(a, f"manga_{t}", lerp(sh, el, .6), lerp(sh, el, 1.04), 5.0, 5.4, hem(cloth(NAVY, 2 + s), (2, 0, 3, 1, 4, 0), 2 + s), .2)
        m.seg(fa, f"antebraco_{t}", el, lerp(el, hand, .92), 5.0, 5.2, skin(7 + s), .5)
        if s > 0:
            m.box(fa, "punho", (hand[0] - 3.0, hand[1] - 3.8, hand[2] - 2.7), (hand[0] + 3.0, hand[1] + .9, hand[2] + 2.6), skin(8))
            for i, dx in enumerate((-2.0, 0, 2.0)):
                m.cbox(fa, f"dedo{i}", (hand[0] + dx, hand[1] - 2.3, hand[2] - 2.9), (1.75, 3.0, 1.3), skin(1 + i))
            m.cbox(fa, "polegar", (hand[0] - 3.1, hand[1] - .7, hand[2] - 1.3), (1.5, 2.6, 2.1), skin(5))
        else:
            m.cbox(fa, "mao_l", hand, (4.2, 4.0, 4.2), skin(2))

    # ---- o casco: seis tábuas de alturas diferentes, curvas, costelas atrás
    rot = list(HULL_ROT)
    hb = lambda name, frm, to, paint, bone="casco": m.box(bone, name, add(HULL_C, frm), add(HULL_C, to), paint, rot, list(HULL_C))
    boards = ((-7.8, -13.0, 14.0, .5), (-4.7, -15.6, 18.0, -.5), (-1.6, -14.0, 15.6, -.9), (1.5, -16.2, 19.0, -.5),
              (4.6, -13.6, 14.4, .6))
    for i, (x, y0, y1, z) in enumerate(boards):
        tone = pal("2a221c", "3d3028", "544236", "6e5848") if i % 2 == 0 else pal("30271f", "473a2f", "61503f", "7d6852")
        flat = over(cloth(tone, i, False), {"north": [(0, 0, .17, 1, tone[3]), (.83, 0, 1, 1, tone[0]), (0, .24 + .11 * (i % 3), 1, .27 + .11 * (i % 3), tone[0]),
                                                      (.45, .5, .62, .68, tone[1]), (.3, .12, .46, .2, tone[1])]})
        hb(f"tabua{i}", (x, y0 + 1.6, z), (x + 3.15, y1 - 1.8, z + 1.5), flat)
        hb(f"tabua{i}_t", (x + .1 + .9 * (i % 2), y1 - 2.0, z + .1), (x + 2.2 + .9 * (i % 2), y1 - .2, z + 1.4), planks(tone, i + 1))
        hb(f"tabua{i}_b", (x + 1.2 - .8 * (i % 2), y0, z + .1), (x + 2.8 - .8 * (i % 2), y0 + 1.8, z + 1.4), planks(tone, i + 2))
    for i, y in enumerate((-9.0, 6.4)):
        hb(f"costela{i}", (-7.2, y, 1.6), (7.0, y + 2.2, 2.9), planks(VEST, i + 3))
    for i, y in enumerate((-7.0, 8.2)):
        hb(f"cinta{i}", (-6.95, y - 5.2 * (i == 0) * 0, -1.3), (6.95, y + .9, -.85), rusty(IRON, i + 2))
    hb("alca", (-.2, -2.0, 1.4), (1.8, 2.8, 3.8), rope())
    # cracas em cachos irregulares
    k = 0
    for x, y, z in ((3.0, 11.6, -.7), (4.9, 10.0, .1), (2.0, 9.2, -.7), (-5.8, 3.4, .1), (-4.0, 1.6, -.9), (-6.4, .6, .1),
                    (-3.6, 4.2, -.9), (.6, -5.0, -1.3), (2.4, -6.8, -.7), (-.4, -7.4, -1.3), (5.8, -2.4, .2), (-2.6, 12.6, -1.3),
                    (-.8, 11.0, -1.3)):
        sz = (2.1, 1.5, 1.8)[k % 3]
        hb(f"craca_casco{k}", (x - sz / 2, y - sz / 2, z - .5), (x + sz / 2, y + sz / 2, z + .25), barn_paint())
        k += 1
    for name, p, ln in ALG:
        hb(f"{name}_1", (p[0] - .9, p[1] - ln, p[2] - .4), (p[0] + .4, p[1] + .4, p[2] + .2), strand(ALGA, k), name)
        hb(f"{name}_2", (p[0] + .5, p[1] - ln * .6, p[2] - .3), (p[0] + 1.4, p[1], p[2] + .2), strand(ALGA, k + 2), name)
        k += 1
    hb("alga_topo", (-7.4, 9.0, -.3), (-3.6, 13.0, .4), strand(ALGA, 3))
    hb("alga_meio", (1.6, -1.6, -1.2), (5.2, 1.4, -.45), strand(ALGA, 5))

    coral(m, "head", "lado", (3.9, 33.4, -2.4), (1, 0, 0), PINK, 2.0)
    coral(m, "rightForearm", "braco", (13.5, 16.4, -.8), (1, 0, .3), ORANGE, 2.6)
    coral(m, "rightArm", "ombro", (10.8, 28.2, 1.0), (.6, 1, .2), PINK, 2.0)
    barnacles(m, "rightArm", "ombro", [B.P((9.2, 27.4, -3.9)), B.P((10.4, 26.2, -3.9)), B.P((8.6, 25.8, -3.9))], 2)
    barnacles(m, "rightForearm", "braco", [(13.6, 14.6, -.6), (13.5, 13.4, -2.0)], 0)

    anim_casco(m)
    write(m, metals=("cinta",))


def casco_rest(m):
    return dict(BASE, **hand_rest(m), cx=HULL_C[0], cy=HULL_C[1], cz=HULL_C[2] - HULL_FWD, back=1, rfix=HULL_FWD, crx=HULL_ROT[0], cry=HULL_ROT[1], crz=HULL_ROT[2],
                lhold=1, rhold=0)


def casco_pose(m):
    R_rest = mmul(mmul(euler((0, 0, HULL_ROT[2])), euler((0, HULL_ROT[1], 0))), euler((HULL_ROT[0], 0, 0)))

    def rot_of(rx, ry, rz):
        return mmul(mmul(euler((0, 0, rz)), euler((0, ry, 0))), euler((rx, 0, 0)))

    def fn(P):
        pose = common_pose(m, P)
        C = [P["cx"], P["cy"], P["cz"]]
        Rw = rot_of(P["crx"], P["cry"], P["crz"])
        pose["casco"] = {"R": mmul(Rw, mt(R_rest)), "p": [a - b for a, b in zip(C, HULL_C)]}
        probe = dict(pose, casco={"r": to_euler(pose["casco"]["R"]), "p": pose["casco"]["p"]})
        low = lows(m, probe, lambda c: c["bone"] == "casco")
        if low < .05:
            pose["casco"]["p"][1] += .05 - low
            C = add(C, (0, .05 - low, 0))
        # mãos na alça (atrás do casco)
        rootM = m.world(pose)["root"]
        hands = {}
        back = P["back"]
        for side, s, t, off in (("left", -1, "l", (1.0, .5, 3.0 + (GRIP_BACK - 3.0) * back)), ("right", 1, "r", (4.4, .0, 6.4))):
            own = [P[f"{t}h{a}"] for a in "xyz"]
            W = add(C, mv(Rw, off))
            if side == "right":
                W = add(W, (0, 0, P["rfix"]))  # o preparo não muda
            W = add(mv(rootM[0], W), rootM[1])
            grip = inv_point(m, pose, "body", W)
            hands[side] = lerp(own, grip, P[f"{t}hold"])
        away = max(back, min(1.0, math.dist(C, HULL_C) / 6 + abs(P["cry"] - HULL_ROT[1]) / 40))
        arm_pose(m, pose, P, hands, {"right": ((.3, -1.0, .5), min(1, P["rhold"] * 2)),
                                     "left": (lerp((-.8, -.7, .5), POLE_BACK, back), min(1, P["lhold"]) * away)})
        for i, n in enumerate(("alga_a", "alga_b", "alga_c")):
            a = math.sin(TAU * P["t"] + i * 2.1)
            # as algas pendem na vertical mesmo com o casco inclinado
            e = to_euler(mmul(mt(Rw), rot_of(0, P["cry"], 0)), (0, 0, 0))
            e0 = to_euler(mmul(mt(R_rest), rot_of(0, HULL_ROT[1], 0)), (0, 0, 0))
            pose[n] = {"r": [(e[0] - e0[0]) * .8 + P["amp"] * a, 0, (e[2] - e0[2]) * .8 + P["amp"] * .5 * math.cos(TAU * P["t"] + i)]}
        ground(m, pose, P, ("alga", "casco"))
        return pose
    return fn


def anim_casco(m):
    R = casco_rest(m)

    def idle(t):
        a = TAU * t / 3.0
        br = math.sin(a)
        return dict(R, bx=-.9 * br, hy=4 * math.sin(a), hx=.8 * br, rhy=R["rhy"] + .3 * br, t=t / 3.0, amp=3)

    def move(t):
        T = 1.2
        ph = t / T
        a = TAU * ph
        P = dict(R, crouch=1.2 - .5 * math.cos(2 * a), bx=-4, bz=4 * math.sin(a), by=6 * math.sin(a), hy=-5 * math.sin(a), hr=-3 * math.sin(a),
                 cy=R["cy"] + .9 + .7 * math.cos(2 * a + .6), cz=R["cz"] - 1.4 * math.cos(a), crz=R["crz"] + 3 * math.sin(a), t=ph, amp=9)
        P["rfz"], P["rfy"] = gait(ph, 10.6, 2.8, .58)
        P["lfz"], P["lfy"] = gait(ph + .5, 10.6, 2.8, .58)
        sw = math.cos(a)
        P.update(H("r", 12.0, 12.8 + 1.0 * max(0, -sw), -1.8 + 5.0 * sw, 1.6, -.2, 1.2))
        return P

    w0 = idle(0)
    # preparo: agarra o casco com as duas mãos e o puxa para trás, ao lado, agachado e torcido
    pull = dict(cx=-13.5, cy=20.0, cz=1.0 - HULL_FWD, crx=-6, cry=58, crz=16, rhold=1, by=38, bx=-6, hy=-34, crouch=3.6,
                rfz=-4.0, lfz=4.6, splay=6, amp=10, t=.3, rpx=2.0, rpy=-1.5, rpz=-.5)
    loaded = dict(pull, cx=-14.0, cz=2.4 - HULL_FWD, by=44, crouch=4.2, cry=64, hx=6)
    windup = track(R, [(0, {}, "lin"), (.45, pull, "io"), (.9, loaded, "io")])
    shove = dict(back=0, rfix=0, cx=-1.6, cy=19.6, cz=-19.0, crx=-8, cry=0, crz=2, rhold=1, by=-10, bx=-18, hy=8, hx=14, crouch=3.4, adv=4.6,
                 rfz=3.4, lfz=-2.0, splay=6, amp=16, t=.6)
    mid = dict(shove, cx=-9.0, cz=-10.0, cry=32, by=14, bx=-10, adv=2.0)
    settle = dict(shove, cz=-18.2, bx=-16, amp=10, t=.9)
    atk = track(R, [(0, loaded, "lin"), (.09, mid, "in"), (.18, shove, "lin"), (.26, dict(shove, t=.75), "lin"), (.35, settle, "out")])
    # recuperação: o casco cai torto ao lado, ele fica aberto
    open_ = dict(cx=-15.6, cy=15.0, cz=-11.0, crx=-20, cry=20, crz=26, rhold=0, lhold=1, by=-14, bx=-22, hx=18, hy=10, crouch=4.0, adv=2.6,
                 rfz=2.6, lfz=-1.4, splay=6, amp=8, t=.2, **H("r", 8.0, 10.0, -7.0, 2.0, -.3, 1.0))
    rec = track(R, [(0, settle, "lin"), (.24, open_, "out"), (.52, dict(open_, bx=-25, hx=22, t=.5), "io"), (.9, {}, "io")])
    guard = dict(back=0, rfix=0, cx=-.6, cy=18.0, cz=-13.0, crx=0, cry=0, crz=0, rhold=1, by=0, bx=-13, hx=4, crouch=3.6,
                 rfz=3.0, lfz=-3.0, splay=7, rpx=3.0, rpy=-1.0, rpz=.5, lpx=-3.0, lpy=-1.0, lpz=.5)
    gmid = dict(guard, back=.4, cx=-8.0, cy=20.6, cz=-10.0, cry=24, crz=8, crouch=2.0, bx=-6, rhold=.5)
    guard_in = track(R, [(0, {}, "lin"), (.18, gmid, "io"), (.34, dict(guard, cz=-13.8, crouch=4.2), "out"), (.4, guard, "io")])

    def guard_loop(t):
        a = TAU * t / 2.0
        return dict({**R, **guard}, bx=guard["bx"] - .8 * math.sin(a), cy=guard["cy"] + .25 * math.sin(a), hy=6 * math.sin(a), t=t / 2.0, amp=4)

    g0, g1 = guard_loop(0), guard_loop(2.0)
    gin = lambda t: guard_in(t) if t < .34 else {n: guard_in(t)[n] + (g0[n] - guard_in(t)[n]) * EASE["io"]((t - .34) / .06) for n in g0}
    gout = track(R, [(0, g1, "lin"), (.2, gmid, "io"), (.4, {}, "io")])
    flinch = dict(bx=13, by=-10, hx=-18, hr=-7, hipz=1.4, crouch=1.4, rfz=1.8, cx=-13.4, cz=0 - HULL_FWD, crz=20, amp=14, t=.5,
                  **H("r", 14.4, 17.0, -1.0, 2.0, 0, 1.0))
    hit = track(R, [(0, {}, "lin"), (.08, flinch, "out"), (.17, dict(flinch, bx=8, hr=-3), "io"), (.35, {}, "io")])
    knee = dict(crouch=6.6, rfz=3.0, lfz=4.6, bx=-12, hx=-16, by=10, cx=-26.0, cy=15.0, cz=-9.0, crz=30, crx=-10, splay=5, lhold=0,
                **H("r", 10.0, 10.0, -5.0, 2.0, 0, 1.0), **H("l", -10.0, 12.0, -4.0, -2.0, 0, 1.0))
    down = dict(knee, crouch=7.4, fx=-82, bx=0, hx=30, hr=12, hy=20, cx=-31.0, cy=1.8, cz=-12.0, crx=-90, cry=20, crz=10,
                **H("r", 14.0, 30.0, -5.0, 2.0, 0, 1.0), **H("l", -13.0, 20.0, 0, -2.0, 0, 1.0))
    death = track(R, [(0, {}, "lin"), (.22, dict(flinch, bx=17, hx=-22, lhold=.6), "out"), (.6, knee, "in"), (.74, dict(knee, bx=-6), "io"),
                      (1.08, down, "in"), (1.14, dict(down, fx=-79), "out"), (1.2, down, "in")])
    bake(m, casco_pose(m), [("idle", 3.0, "loop", idle, None), ("move", 1.2, "loop", move, "idle"),
                            ("windup", .9, "hold", windup_from(windup, w0), "idle"),
                            ("attack", .35, "hold", atk, "windup"), ("recovery", .9, "once", to_idle(rec, w0, .9, .14), "attack"),
                            ("guard_in", .4, "hold", windup_from(gin, w0), "idle"), ("guard", 2.0, "loop", guard_loop, "guard_in"),
                            ("guard_out", .4, "once", to_idle(gout, w0, .4, .08), "guard"),
                            ("hit", .35, "once", to_idle(windup_from(hit, w0), w0, .35, .12), "idle"),
                            ("death", 1.2, "hold", windup_from(death, w0), "idle")])


# ================================================================ 4. CAPITÃO
ANC_A = (12.6, 15.4, -3.6)        # argola (pivô) da âncora em repouso
ANC_ROT = (0, 0, -16)             # alto inclinado para o corpo, braços no chão
N_CH = 22


def anc_R():
    return euler(ANC_ROT)


def anc_point(local):
    return add(ANC_A, mv(anc_R(), local))


def chain_points(hl, hr, ring, fly, dead=0.0):
    """pontos de controle: mão esquerda -> chão -> frente -> pé da âncora -> argola -> mão direita."""
    rest = [hl, [hl[0] - .6, .6, hl[2] - .6], [-4.0, .6, -9.0], [5.0, .6, -9.4], [10.6, .9, -6.4], ring, hr]
    straight = [hl] + [lerp(hl, ring, k) for k in (.22, .45, .68, .9)] + [ring, hr]
    for i, k in enumerate((.22, .45, .68, .9)):
        straight[i + 1][1] -= 3.0 * math.sin(math.pi * k)
    return [lerp(a, b, fly) for a, b in zip(rest, straight)]


def resample(pts, n):
    seg = [math.dist(a, b) for a, b in zip(pts, pts[1:])]
    total = sum(seg)
    out, i, acc = [], 0, 0.0
    for k in range(n + 1):
        d = total * k / n
        while i < len(seg) - 1 and acc + seg[i] < d:
            acc += seg[i]
            i += 1
        out.append(lerp(pts[i], pts[i + 1], (d - acc) / max(1e-6, seg[i])))
    return out


def link_euler(d):
    """giro que leva (0,-1,0) até d, sem torção (mesma conta do seg)."""
    x, y, z = unit(d)
    return [math.degrees(math.asin(max(-1, min(1, -z)))), 0, math.degrees(math.atan2(x, -y))]


def build_capitao():
    m = Rig("mare_capitao")
    biped(m, (2.5, 17.4, 0), (2.5, 9.8, -.35), (2.5, 2.6, 0), 18.0, (0, 30.6, -.6))
    B = Body(m, -4, 17.6)
    rs, ls = B.P((5.8, 28.6, 0)), B.P((-5.8, 28.6, 0))
    arms(m, {"right": (rs, (8.8, 22.2, .2), (9.6, 16.4, -2.4)),
             "left": (ls, (-8.8, 22.2, .2), (-9.6, 16.2, -2.2))})
    for s, t in ((1, "r"), (-1, "l")):
        m.bone(f"saia_f{t}", "hips", (3.0 * s, 18.0, -2.9))
    m.bone("saia_b", "hips", (0, 18.0, 2.8))
    HAIR = [("cab_f1", (3.4, 37.8, -4.9)), ("cab_f2", (-3.3, 37.8, -4.9)), ("cab_r", (4.4, 37.6, -1.0)),
            ("cab_l", (-4.4, 37.6, -1.0)), ("cab_b", (0, 37.4, 3.6))]
    for name, p in HAIR:
        m.bone(name, "head", p)
    m.bone("punho_corrente", "leftForearm", m.arm_rest["left"][2])
    m.bone("ancora", "root", ANC_A)

    # ---- cabeça e cabelo de algas
    ear = {"east": [(.5, .45, .8, .75, SKIN[0])], "west": [(.5, .45, .8, .75, SKIN[0])]}
    head_cube(m, "head", "cabeca", (-4, 30.6, -4.6), (4, 39.0, 3.0), 12, ear)
    hair = lambda k: strand(ALGA, k)
    top = over(cloth(ALGA, 1, False), {"up": [(.1, .0, .2, 1, ALGA[1]), (.38, .0, .5, 1, ALGA[3]), (.7, .0, .8, 1, ALGA[1])]})
    m.box("head", "cabelo_topo", (-4.4, 38.3, -4.9), (4.4, 40.0, 3.4), top)
    m.box("head", "cabelo_nuca", (-4.3, 30.4, 2.6), (4.3, 38.6, 3.5), hem(over(cloth(ALGA, 2, False), {"south": [
        (.2, 0, .28, 1, ALGA[0]), (.47, 0, .55, 1, ALGA[0]), (.74, 0, .82, 1, ALGA[0])]}), (0, 4, 1, 6, 2, 3), 0))

    def fios(bone, defs):
        for i, (x0, z0, x1, z1, y1, w, d) in enumerate(defs):
            m.seg(bone, f"{bone}_{i}", (x0, 39.0, z0), (x1, y1, z1), w, d, hair(i + len(bone)), .2)

    # frente: passam entre e ao lado dos olhos, sem cobri-los
    fios("cab_f1", ((3.9, -4.9, 4.9, -5.6, 27.0, 1.1, .6), (.9, -5.0, .7, -5.4, 33.6, .9, .5), (2.6, -5.0, 3.6, -5.5, 35.4, 1.0, .5)))
    fios("cab_f2", ((-3.9, -4.9, -5.2, -5.6, 28.4, 1.1, .6), (-.7, -5.0, -1.0, -5.6, 26.6, 1.0, .5), (-2.4, -5.0, -3.2, -5.5, 35.2, 1.1, .5),
                    (-4.2, -4.2, -6.2, -5.2, 31.4, .9, .8)))
    fios("cab_r", ((4.5, -3.2, 5.4, -3.8, 28.6, .9, 1.4), (4.6, -1.2, 5.3, -.8, 26.4, .9, 1.6), (4.5, 1.2, 5.0, 2.4, 28.0, .9, 1.6),
                   (4.3, -.2, 7.4, .2, 32.0, .9, 1.0)))
    fios("cab_l", ((-4.5, -3.0, -5.6, -3.6, 29.6, .9, 1.4), (-4.6, -1.0, -5.2, -.6, 26.0, .9, 1.6), (-4.5, 1.4, -5.0, 2.6, 27.4, .9, 1.6),
                   (-4.3, .4, -7.2, .8, 33.0, .9, 1.0)))
    fios("cab_b", ((-3.0, 3.5, -3.8, 5.0, 26.0, 1.8, .7), (-.8, 3.7, -1.0, 5.6, 23.4, 1.9, .7), (1.4, 3.7, 1.6, 5.4, 24.8, 1.9, .7),
                   (3.2, 3.4, 4.2, 4.8, 27.2, 1.6, .7)))

    # ---- tronco: peito nu, faixa, cinto de fivela e casaco aberto
    bare = over(skin(4), {"north": [(.0, .0, .18, 1, NAVY_C[0]), (.82, .0, 1, 1, NAVY_C[0]), (.3, .42, .7, .46, SKIN[1]),
                                    (.48, .1, .54, .42, SKIN[1])]})
    B.box("body", "peito", (-4.3, 18.6, -2.5), (4.3, 30.0, 2.5), per(cloth(NAVY_C, 1), north=bare))
    B.box("body", "pescoco", (-2.0, 29.6, -2.4), (2.0, 31.2, 1.6), skin(3))
    B.seg("body", "faixa", (3.6, 27.0, -2.8), (-3.4, 20.0, -2.8), 1.9, .6, cloth(VEST, 2, False))
    B.box("body", "cinto", (-4.5, 17.8, -2.9), (4.5, 20.0, 2.9), cloth(VEST, 0, False))
    B.box("body", "fivela", (-1.4, 17.6, -3.4), (1.4, 20.2, -2.8),
          pixmap([".....", ".ooo.", ".ooo.", ".ooo.", "....."], {"o": "2b1b13"}, cloth(BRASS, 0, False)))
    brass_edge = lambda s: over(cloth(NAVY_C, 1 + s), {"north": [(0 if s > 0 else .62, 0, .38 if s > 0 else 1, 1, BRASS[2]),
                                                               (.5 if s > 0 else .2, .12, .8 if s > 0 else .5, .2, BRASS[3]),
                                                               (.5 if s > 0 else .2, .4, .8 if s > 0 else .5, .48, BRASS[3]),
                                                               (.5 if s > 0 else .2, .68, .8 if s > 0 else .5, .76, BRASS[1])]})
    for s, t in ((1, "r"), (-1, "l")):
        x0, x1 = sorted((2.0 * s, 4.9 * s))
        B.box("body", f"lapela_{t}", (x0, 18.0, -3.15), (x1, 30.2, -2.2), brass_edge(s))
        x0, x1 = sorted((2.0 * s, 4.4 * s))
        B.box("body", f"gola_{t}", (x0, 29.4, -2.8), (x1, 31.4, 2.8), cloth(NAVY_C, 3 + s, False))
        # dragonas com franja
        x0, x1 = sorted((3.8 * s, 9.0 * s))
        B.box("body", f"dragona_{t}", (x0, 29.0, -3.0), (x1, 30.5, 3.0), over(cloth(BRASS, 0, False), {"up": [(.25, .25, .75, .75, BRASS[1])]}))
        x0, x1 = sorted((7.2 * s, 9.2 * s))
        B.box("body", f"franja_{t}", (x0, 26.6, -3.1), (x1, 29.1, 3.1), hem(cloth(BRASS, 1, False), (0, 2, 1, 3), s + 1))
    B.box("body", "casaco_costas", (-4.7, 18.0, 2.2), (4.7, 30.2, 3.2), over(cloth(NAVY_C, 2), {"south": [(.47, .35, .53, 1, NAVY_C[0]),
                                                                                                         (.12, .12, .24, .2, SHELL[1])]}))
    B.box("body", "casaco_faixa_costas", (-4.9, 18.2, 2.9), (4.9, 20.2, 3.6), cloth(VEST, 1, False))
    m.box("hips", "quadril", (-4.1, 15.4, -2.2), (4.1, 18.4, 2.2), cloth(OLIVE, 0, False))
    # saia do casaco: duas frentes abertas com friso, lados e costas
    for s, t in ((1, "r"), (-1, "l")):
        trim = over(cloth(NAVY_C, 2 + s), {"north": [(0 if s > 0 else .72, 0, .28 if s > 0 else 1, 1, BRASS[2]),
                                                     (.55 if s > 0 else .1, .78, .85 if s > 0 else .4, .9, BROWN[2])],
                                           "south": [(.2, .7, .55, .85, BROWN[1])]})
        x0, x1 = sorted((2.1 * s, 5.2 * s))
        m.box(f"saia_f{t}", f"saia_f_{t}", (x0, 5.6, -3.4), (x1, 18.2, -2.4), hem(trim, (0, 1, 3, 1, 2, 4, 0), 1 + s, BRASS[0]),
              rot=[4, 0, 8 * s], pivot=[3.0 * s, 18.2, -2.9])
        x0, x1 = sorted((4.3 * s, 5.4 * s))
        m.box(f"saia_f{t}", f"saia_lado_{t}", (x0, 6.4, -2.6), (x1, 18.0, 2.8), hem(cloth(NAVY_C, s + 1), (1, 3, 0, 2, 4, 1), 2 + s),
              rot=[0, 0, 12 * s], pivot=[4.8 * s, 18.0, 0])
    m.box("saia_b", "saia_b", (-5.0, 5.0, 2.4), (5.0, 18.2, 3.4),
          hem(over(cloth(NAVY_C, 0), {"south": [(.47, .2, .53, 1, NAVY_C[0]), (.1, .76, .3, .86, BROWN[2]), (.66, .68, .82, .76, BROWN[1])]}),
              (1, 0, 4, 1, 3, 0, 2), 0, NAVY_C[0]), rot=[-6, 0, 0], pivot=[0, 18.2, 2.9])

    # ---- pernas: bota na direita, perna de pau na esquerda
    for side, s, t in SIDES:
        x = 2.5 * s
        m.seg(f"{side}Leg", f"coxa_{t}", (x, 16.8, 0), (x, 9.8, -.35), 3.5, 3.7, cloth(OLIVE, 1 + s), .5)
    m.box("rightShin", "bota_cano", (.7, 2.4, -2.2), (4.3, 8.2, 1.8), cloth(BOOT, 1))
    m.box("rightShin", "bota_dobra", (.4, 7.6, -2.6), (4.6, 10.2, 2.1), cloth(VEST, 2, False))
    m.box("rightFoot", "bota_pe", (.6, 0, -3.8), (4.4, 2.8, 1.9), cloth(BOOT, 2, False))
    m.box("rightFoot", "bota_sola", (.5, 0, -4.0), (4.5, .8, 2.0), solid(BOOT[0]))
    m.box("leftLeg", "coto", (-4.1, 8.4, -2.0), (-.9, 10.6, 1.6), hem(cloth(OLIVE, 3), (0, 2, 1, 3), 1))
    m.box("leftShin", "pau_copo", (-3.9, 7.0, -1.7), (-1.1, 9.0, 1.1), cloth(VEST, 0, False))
    m.box("leftShin", "pau_cinta", (-4.1, 8.0, -1.9), (-.9, 8.8, 1.3), rusty(IRON, 1))
    m.box("leftShin", "pau", (-3.4, 2.4, -1.1), (-1.6, 7.4, .7), planks(WOOD, 2))
    m.box("leftFoot", "pau_ponta", (-3.25, .8, -.95), (-1.75, 2.8, .55), planks(WOOD, 4))
    m.box("leftFoot", "pau_aro", (-3.45, 0, -1.15), (-1.55, .9, .75), rusty(IRON, 3))

    # ---- braços com punhos de latão
    for side, s, t in SIDES:
        sh, el, hand = m.arm_rest[side]
        a, fa = f"{side}Arm", f"{side}Forearm"
        m.seg(a, f"braco_{t}", sh, el, 3.4, 3.6, cloth(NAVY_C, 1 + s), .6)
        m.seg(fa, f"manga_{t}", el, lerp(el, hand, .8), 3.2, 3.4, cloth(NAVY_C, 2 + s), .5)
        m.seg(fa, f"punho_{t}", lerp(el, hand, .58), lerp(el, hand, .8), 4.2, 4.4,
              over(cloth(NAVY_C, 0, False), {f: [(0, 0, 1, .34, BRASS[2]), (0, .72, 1, 1, BRASS[1])] for f in ("north", "south", "east", "west")}), .25)
        m.cbox(fa, f"mao_{t}", add(hand, (0, -.3, 0)), (2.9, 2.9, 2.9), skin(9 + s))
    lh = m.arm_rest["left"][2]
    for i, y in enumerate((-.9, -.3, .3)):
        m.cbox("punho_corrente", f"volta{i}", add(lh, (0, y, 0)), (2.6 + .2 * (i % 2), .46, 2.7),
               rusty(pal("4a423b", "7a6c5e", "a8957c", "d0bea0"), i))

    # ---- âncora enferrujada
    R = list(ANC_ROT)
    ab = lambda name, frm, to, paint: m.box("ancora", name, add(ANC_A, frm), add(ANC_A, to), paint, R, list(ANC_A))
    ab("anc_argola_t", (-1.7, 1.1, -.55), (1.7, 2.1, .55), rusty(RUST, 1))
    ab("anc_argola_r", (.8, -1.0, -.55), (1.7, 1.2, .55), rusty(RUST, 2))
    ab("anc_argola_l", (-1.7, -1.0, -.55), (-.8, 1.2, .55), rusty(RUST, 3))
    ab("anc_haste", (-.85, -14.2, -.8), (.85, -.2, .8), rusty(RUST, 0))
    ab("anc_cepo", (-4.6, -4.4, -.65), (4.6, -2.9, .65), rusty(RUST, 4))
    ab("anc_cepo_r", (4.4, -4.7, -.9), (5.6, -2.6, .9), rusty(RUST, 5))
    ab("anc_cepo_l", (-5.6, -4.7, -.9), (-4.4, -2.6, .9), rusty(RUST, 6))
    ab("anc_coroa", (-1.6, -15.4, -1.1), (1.6, -13.4, 1.1), rusty(RUST, 7))
    for s, t in ((1, "r"), (-1, "l")):
        pts = ((.8 * s, -14.6, 0), (3.8 * s, -13.6, 0), (5.8 * s, -11.4, 0), (6.6 * s, -8.8, 0))
        for k, (a, b) in enumerate(zip(pts, pts[1:])):
            p0, p1 = anc_point(a), anc_point(b)
            m.seg("ancora", f"anc_braco_{t}{k}", p0, p1, 1.7 - .15 * k, 1.4, rusty(RUST, k + s), .5)
        m.seg("ancora", f"anc_pata_{t}", anc_point((6.5 * s, -9.6, 0)), anc_point((6.9 * s, -6.6, 0)), 2.9, 1.0, rusty(RUST, 8 + s), 0)

    # ---- corrente: um osso por elo, todos presos à raiz
    pts = resample(chain_points(list(m.arm_rest["left"][2]), list(m.arm_rest["right"][2]), list(ANC_A), 0.0), N_CH)
    pts = [[p[0], max(.85, p[1]), p[2]] for p in pts]
    m.chain_len = []
    for i, (a, b) in enumerate(zip(pts, pts[1:])):
        L = max(.6, math.dist(a, b))
        m.chain_len.append(L)
        m.bone(f"elo{i}", "root", a, rest=link_euler(add(b, a, -1)))
        w, d = (1.45, .65) if i % 2 == 0 else (.65, 1.45)
        m.box(f"elo{i}", f"elo_{i}", (a[0] - w / 2, a[1] - L - .25, a[2] - d / 2), (a[0] + w / 2, a[1] + .25, a[2] + d / 2),
              cloth(pal("2b2522", "4c423b", "76685a", "9c8c78") if i % 2 == 0 else IRON, 0, False))

    coral(m, "head", "topo_r", (4.3, 37.8, -3.0), (1, -.2, -.3), PINK, 1.5)
    coral(m, "head", "topo_l", (-4.3, 36.4, -.6), (-1, -.2, -.2), ORANGE, 1.4)
    coral(m, "rightArm", "braco", (8.8, 24.6, .4), (1, 0, 0), PINK, 1.8)
    coral(m, "body", "dragona", B.P((-8.0, 30.3, 1.0)), (-.3, 1, 0), ORANGE, 1.8)
    barnacles(m, "leftArm", "braco", [(-9.1, 24.2, -.6), (-9.0, 22.8, .6), (-9.0, 25.4, .8)], 0)
    barnacles(m, "saia_b", "casaco", [(2.6, 11.0, 4.0), (3.6, 9.8, 3.9)], 2)

    anim_capitao(m)
    write(m, metals=("anc_", "fivela", "elo_", "volta", "dragona", "pau_aro", "pau_cinta"))


def capitao_rest(m):
    return dict(BASE, **hand_rest(m), qx=ANC_A[0], qy=ANC_A[1], qz=ANC_A[2], qrx=ANC_ROT[0], qry=ANC_ROT[1], qrz=ANC_ROT[2],
                fly=0, shk=1, wrap=1, chs=1, coat=0, qsp=0)


def capitao_pose(m):
    def fn(P):
        pose = common_pose(m, P, pegleg="left")
        arm_pose(m, pose, P)
        ring = [P["qx"], P["qy"], P["qz"]]
        Rw = mmul(mmul(mmul(euler((0, P["qry"], 0)), euler((P["qrx"], 0, 0))), euler((0, 0, P["qrz"]))),
                  euler((0, P["qsp"], 0)))
        pose["ancora"] = {"R": mmul(Rw, mt(anc_R())), "p": [a - b for a, b in zip(ring, ANC_A)], "s": [P["shk"]] * 3}
        if P["shk"] > .05:
            probe = dict(pose, ancora={"r": to_euler(pose["ancora"]["R"]), "p": pose["ancora"]["p"]})
            low = lows(m, probe, lambda c: c["bone"] == "ancora")
            if low < 0:
                pose["ancora"]["p"][1] -= low
                ring = add(ring, (0, -low, 0))
        legs = (pose["rightLeg"]["r"][0], pose["leftLeg"]["r"][0])
        pose["saia_fr"] = {"r": [max(0, legs[0]) * .6 + P["coat"] * .3, 0, max(0, P["splay"]) * .5]}
        pose["saia_fl"] = {"r": [max(0, legs[1]) * .6 + P["coat"] * .3, 0, -max(0, P["splay"]) * .5]}
        pose["saia_b"] = {"r": [min(0, min(legs)) * .6 - P["coat"] * .4, 0, 0]}
        lean = P["bx"] + P["hx"]
        for i, n in enumerate(("cab_f1", "cab_f2", "cab_r", "cab_l", "cab_b")):
            a = math.sin(TAU * P["t"] + i * 1.4)
            hang = -lean * (.8 if n != "cab_b" else 1.0)
            if n == "cab_b":
                hang = min(hang, 6)
            pose[n] = {"r": [hang * .7 + P["amp"] * a, 0, -P["bz"] * .6 + P["amp"] * .5 * math.cos(TAU * P["t"] + i)]}
        pose["punho_corrente"] = {"s": [P["wrap"]] * 3}
        ground(m, pose, P, ("ancora", "elo", "cab", "punho"))
        # corrente: mãos no mundo -> pontos -> um elo por osso
        w = m.world(pose)

        def hand_world(side):
            fa = f"{side}Forearm"
            tmp = dict(pose)
            for b in (f"{side}Arm", fa):
                tmp[b] = {"r": to_euler(pose[b]["R"])}
            M, t = m.world(tmp)[fa]
            return add(mv(M, m.arm_rest[side][2]), t)

        hl, hr_ = hand_world("left"), hand_world("right")
        rootM, rootT = w["root"]
        ring_w = add(mv(rootM, ring), rootT)
        pts = resample(chain_points(hl, hr_, ring_w, P["fly"]), N_CH)
        pts = [mv(mt(rootM), add(p, rootT, -1)) for p in pts]
        for i, (a, b) in enumerate(zip(pts, pts[1:])):
            a, b = [a[0], max(.85, a[1]), a[2]], [b[0], max(.85, b[1]), b[2]]
            d = add(b, a, -1)
            L = math.sqrt(sum(v * v for v in d))
            rest = m.bones[f"elo{i}"]["rest"]
            piv = m.bones[f"elo{i}"]["pivot"]
            e = link_euler(d) if L > 1e-4 else rest
            pose[f"elo{i}"] = {"r": [x - y for x, y in zip(e, rest)], "p": [x - y for x, y in zip(a, piv)],
                               "s": [P["chs"], P["chs"] * L / m.chain_len[i], P["chs"]]}
        return pose
    return fn


def capitao_anims(m):
    pass


def anim_capitao(m):
    R = capitao_rest(m)

    def idle(t):
        a = TAU * t / 3.0
        br = math.sin(a)
        return dict(R, bx=-.7 * br, hy=4 * math.sin(a), hx=.8 * br, rhy=R["rhy"] + .25 * br, lhy=R["lhy"] + .25 * br,
                    t=t / 3.0, amp=3)

    def move(t):
        T = 1.1
        ph = t / T
        a = TAU * ph
        stride, duty_r, duty_l = 10.0, .60, .40
        rfz, rfy = gait(ph, stride * duty_r / .5, 2.8, duty_r)
        # perna de pau: apoio curto, mesma velocidade, sai do chão dando a volta por fora
        lfz, lfy = gait(ph - duty_r, stride * duty_l / .5, 2.2, duty_l)
        limp = math.sin(math.pi * min(1, max(0, ((ph - duty_r) % 1) / duty_l))) if ((ph - duty_r) % 1) < duty_l else 0
        P = dict(R, rfz=rfz, rfy=rfy, lfz=lfz, lfy=lfy, crouch=1.0 + 1.3 * limp, bz=9 * limp, bx=-5 - 4 * limp, by=5 * math.sin(a),
                 hr=-7 * limp, hy=-4 * math.sin(a), t=ph * 1, amp=7, coat=3 * math.sin(a))
        sw = math.cos(a)
        P.update(H("r", 9.0, 16.4 + .5 * math.sin(2 * a), -.6 + 1.6 * sw, 1.4, -.2, 1.0))
        P.update(H("l", -9.0, 16.4, -.6 - 2.4 * sw, -1.4, -.2, 1.0))
        # âncora arrastada atrás, aos trancos
        jerk = .5 - .5 * math.cos(2 * a)
        P.update(qx=13.0, qy=13.6 + .5 * jerk, qz=2.2 + 1.4 * jerk, qrx=26 + 3 * jerk, qrz=-16)
        return P

    w0 = idle(0)
    # ---- attack: âncora em volta. Armada atrás à ESQUERDA, varre pela frente e acaba à direita.
    # E = pose final comum ao attack e ao swipe_attack (os dois seguem para a mesma recovery)
    E = dict(R, qx=15.0, qy=12.0, qz=-6.0, qrz=-30, by=-34, bx=-18, hy=24, hx=14, crouch=4.0, adv=1.6, rfz=2.0, lfz=-1.6,
             splay=6, coat=6, amp=8, t=.9, **H("r", 12.0, 17.0, -6.0, 2.0, -.5, .8), **H("l", .0, 17.0, -10.0, -2.5, -.5, .4))
    spin0 = dict(qx=-27.0, qy=20.0, qz=10.0, qrx=20, qry=-40, qrz=-78, fly=1, by=36, bx=-10, hy=-34, hx=4, crouch=4.4, rfz=-3.0,
                 lfz=3.4, splay=7, amp=8, t=.3, coat=8, **H("l", -15.0, 26.0, 4.0, -1.5, -1.0, .8), **H("r", -2.0, 24.0, -10.0, 2.5, -1.0, .2))
    pick = dict(spin0, qx=4.0, qy=24.0, qz=-18.0, qrz=-30, fly=.6, by=8, hy=-8, crouch=2.4, **H("r", 3.0, 24.0, -11.0, 2.5, -1, .2),
                **H("l", -8.0, 24.0, -7.0, -2.0, -1, .5))
    spin1 = dict(spin0, qx=-31.0, qy=23.0, qz=12.0, by=42, crouch=5.0, t=.6)
    windup = track(R, [(0, {}, "lin"), (.38, pick, "io"), (.72, spin0, "out"), (1.0, spin1, "io")])

    def circle(ang, rad, y, hands, turn, extra):
        """âncora num raio `rad`, ângulo `ang` (0 = frente, 90 = direita), braços na tangente."""
        a = math.radians(ang)
        out = dict(extra)
        out.update(qx=math.sin(a) * rad, qy=y, qz=-math.cos(a) * rad, qrx=52, qry=-ang, qrz=0, qsp=0, by=turn)
        out.update(hands)
        return out

    base_a = dict(fly=1, bx=-16, crouch=4.0, rfz=1.0, lfz=-1.0, splay=8, amp=14, coat=14)
    keys = [(-70, 48.0, 15.0, 16, H("r", -1.0, 22.0, -10.0, 2.0, -1, .8), H("l", -13.0, 22.0, -5.0, -1.5, -1, .8)),
            (0, 50.0, 13.0, -10, H("r", 4.0, 20.0, -11.0, 2.0, -1, .8), H("l", -4.0, 20.0, -10.0, -2.0, -1, .2)),
            (75, 40.0, 11.0, -36, H("r", 12.4, 22.0, -5.0, 1.5, -1, .8), H("l", 1.0, 21.0, -9.0, -2.0, -1, .2))]

    def spin_path(t):
        ts = (.0, .11, .22, .34, .45)
        seq = [{**R, **spin1}] + [{**R, **circle(ang, rad, y, {**hr_, **hl}, turn, dict(base_a, hy=-turn * .8, t=.6 + i * .1))}
                                  for i, (ang, rad, y, turn, hr_, hl) in enumerate(keys)] + [E]
        polar = [(math.degrees(math.atan2(spin1["qx"], -spin1["qz"])), math.hypot(spin1["qx"], spin1["qz"]))]
        polar += [(k[0], k[1]) for k in keys] + [(math.degrees(math.atan2(E["qx"], -E["qz"])), math.hypot(E["qx"], E["qz"]))]
        for i in range(len(seq) - 1):
            if t <= ts[i + 1] + 1e-9:
                k = max(0.0, min(1.0, (t - ts[i]) / (ts[i + 1] - ts[i])))
                e = EASE["in"](k) if i == 0 else EASE["lin"](k) if i < 3 else EASE["out"](k)
                A, Bv = seq[i], seq[i + 1]
                P = {n: A[n] + (Bv[n] - A[n]) * e for n in A}
                ang = polar[i][0] + (polar[i + 1][0] - polar[i][0]) * e
                rad = polar[i][1] + (polar[i + 1][1] - polar[i][1]) * e
                P["qx"], P["qz"] = rad * math.sin(math.radians(ang)), -rad * math.cos(math.radians(ang))
                return P
        return dict(E)

    def attack(t):
        if .22 < t < .27:
            t = .22 + (t - .22) * .25  # segura o impacto
        elif t >= .27:
            t = .2325 + (t - .27) * (.45 - .2325) / (.45 - .27)
        return spin_path(t)

    slump = dict(E, qx=17.0, qy=5.0, qz=-10.0, qrx=10, qrz=-62, bx=-30, hx=22, crouch=5.2, adv=1.2, amp=6, coat=0,
                 **H("r", 11.0, 13.0, -8.0, 2.0, -.5, .8), **H("l", -6.0, 13.0, -8.0, -2.0, -.5, .6))
    haul = dict(qx=14.0, qy=11.0, qz=-6.0, qrz=-30, by=-10, bx=-12, hx=8, crouch=2.6,
                **H("r", 10.0, 17.0, -1.0, 1.5, -.5, 1.0), **H("l", -7.0, 17.0, -6.0, -2.0, -.5, .8), rfz=1.4, lfz=-1.4, splay=4)
    rec = track(R, [(0, E, "lin"), (.24, slump, "out"), (.48, dict(slump, bx=-33, hx=25), "io"), (.7, haul, "io"), (.9, {}, "io")])

    # ---- swipe: soco com o punho enrolado na corrente (punho esquerdo armado ao lado da orelha, braço direito apontando)
    cock = dict(wrap=1.85, by=22, bx=6, bz=10, hy=-20, hr=-8, crouch=3.2, rfz=-3.0, lfz=4.0, splay=8, amp=4,
                **H("l", -17.0, 34.0, -1.0, -.5, -3.0, .6), **H("r", 2.0, 22.0, -12.0, 2.0, -1.5, .4))
    cocked = dict(cock, by=28, bz=13, **H("l", -17.4, 35.0, .6, -.5, -3.0, .6))
    sw_w = track(R, [(0, {}, "lin"), (.3, cock, "out"), (.55, cocked, "io")])
    punch = dict(wrap=1.85, by=-34, bx=-16, hy=30, hx=12, crouch=3.0, adv=3.4, rfz=3.0, lfz=-2.4, splay=6, coat=10,
                 **H("l", 1.0, 26.0, -15.0, -3.0, -.5, .5), **H("r", 11.0, 19.0, 4.0, 1.5, -.5, 1.0))
    pmid = dict(punch, by=6, adv=1.4, **H("l", -8.0, 30.0, -8.0, -3.0, -.5, .5))
    psettle = dict(punch, by=-38, **H("l", 2.0, 24.0, -13.6, -3.0, -.5, .5))
    sw_a = track(R, [(0, cocked, "lin"), (.09, pmid, "in"), (.18, punch, "lin"), (.26, psettle, "out"), (.4, E, "io")])

    # ---- special: ergue a âncora acima da cabeça com as duas mãos e lança em linha
    d_up = dict(qx=1.0, qy=50.0, qz=3.0, qrx=190, qry=0, qrz=0, fly=1, bx=14, hx=-12, crouch=2.0, rfz=3.0, lfz=-3.4, splay=8, amp=6,
                coat=4, **H("r", 4.6, 39.0, 1.0, 4.0, 0, -.6), **H("l", -4.6, 39.0, 1.0, -4.0, 0, -.6))
    heave = dict(d_up, qx=13.0, qy=26.0, qz=-4.0, qrx=60, fly=.75, bx=0, crouch=3.4,
                 **H("r", 10.0, 24.0, -6.0, 3.0, -1, .2), **H("l", -2.0, 24.0, -8.0, -3.0, -1, .2))
    d_back = dict(d_up, bx=19, qz=8.0, qy=51.0, crouch=3.0, hx=-16, t=.5)
    sp_w = track(R, [(0, {}, "lin"), (.36, heave, "io"), (.8, d_up, "back"), (1.2, d_back, "io")])
    thrown = dict(qx=.5, qy=20.0, qz=-40.0, qrx=90, qry=0, qrz=0, fly=1, bx=-24, hx=20, crouch=3.6, adv=3.0, rfz=4.0, lfz=-2.0, splay=8,
                  coat=12, amp=14, **H("r", 3.0, 24.0, -13.0, 3.0, -1, .2), **H("l", -3.0, 24.0, -13.0, -3.0, -1, .2))
    over_ = dict(thrown, qy=38.0, qz=-18.0, qrx=130, bx=-4, adv=1.0, **H("r", 5.0, 36.0, -9.0, 4.0, 0, -.2), **H("l", -5.0, 36.0, -9.0, -4.0, 0, -.2))
    gone = dict(thrown, shk=0, qz=-44.0, bx=-28)
    sp_a = track(R, [(0, d_back, "lin"), (.1, over_, "in"), (.2, thrown, "lin"), (.28, gone, "out"), (.5, dict(gone, bx=-30, crouch=4.2), "out")])

    def special_attack(t):
        P = sp_a(t)
        P["shk"] = 1.0 if t <= .2001 else 0.0
        return P

    sp_end = special_attack(.5)
    pull1 = dict(sp_end, bx=-14, by=-20, hx=10, adv=2.0, **H("r", 8.0, 22.0, -4.0, 2.0, -.5, .8), **H("l", 2.0, 21.0, -11.0, -3.0, -.5, .5))
    pull2 = dict(sp_end, bx=12, by=26, hx=-4, adv=0, crouch=3.0, qx=6.0, qy=9.0, qz=-24.0, qrx=80,
                 **H("r", 4.0, 21.0, -9.0, 3.0, -.5, .2), **H("l", -10.4, 20.0, 3.0, -1.5, -.5, 1.0))
    back = dict(qx=14.0, qy=12.0, qz=-7.0, qrx=20, qrz=-18, fly=.3, shk=1, bx=-6, by=6, crouch=1.6, rfz=1.6, lfz=-1.6, splay=3)
    sp_r = track(R, [(0, sp_end, "lin"), (.24, pull1, "io"), (.5, pull2, "io"), (.82, back, "io"), (1.1, {}, "io")])

    def special_recovery(t):
        P = to_idle(sp_r, w0, 1.1, .12)(t)
        P["shk"] = min(1.0, max(0.0, (t - .34) / .1))
        return P

    flinch = dict(bx=15, by=-13, hx=-18, hr=-7, hipz=1.4, crouch=1.2, rfz=2.2, amp=14, t=.5, coat=10, qx=13.4, qz=-2.0, qrz=-8,
                  **H("r", 11.4, 20.0, -1.0, 2.0, 0, 1.0), **H("l", -11.4, 20.0, -1.0, -2.0, 0, 1.0))
    hit = track(R, [(0, {}, "lin"), (.08, flinch, "out"), (.17, dict(flinch, bx=9, hr=-3), "io"), (.35, {}, "io")])
    knee = dict(crouch=7.0, rfz=3.4, lfz=4.4, bx=-12, hx=-18, by=-8, splay=4, amp=5, t=.4, qx=14.0, qy=9.0, qz=-5.0, qrz=-55,
                **H("r", 9.0, 15.0, -4.0, 2.0, 0, 1.0), **H("l", -9.0, 14.0, -4.0, -2.0, 0, 1.0))
    down = dict(knee, crouch=9.0, fx=-84, bx=0, hx=22, hr=14, hy=-16, qx=17.0, qy=2.0, qz=-8.0, qrx=88, qry=20, qrz=-30, fly=0,
                **H("r", 10.0, 32.0, -6.0, 2.0, 0, 1.0), **H("l", -11.0, 21.0, 0, -2.0, 0, 1.0))
    death = track(R, [(0, {}, "lin"), (.22, dict(flinch, bx=20, hx=-22), "out"), (.6, knee, "in"), (.74, dict(knee, bx=-6), "io"),
                      (1.08, down, "in"), (1.14, dict(down, fx=-81), "out"), (1.2, down, "in")])
    bake(m, capitao_pose(m), [
        ("idle", 3.0, "loop", idle, None), ("move", 1.1, "loop", move, "idle"),
        ("windup", 1.0, "hold", windup_from(windup, w0), "idle"), ("attack", .45, "hold", attack, "windup"),
        ("recovery", .9, "once", to_idle(rec, w0, .9, .14), "attack"),
        ("swipe_windup", .55, "hold", windup_from(sw_w, w0), "idle"), ("swipe_attack", .4, "hold", sw_a, "swipe_windup"),
        ("special_windup", 1.2, "hold", windup_from(sp_w, w0), "idle"), ("special_attack", .5, "hold", special_attack, "special_windup"),
        ("special_recovery", 1.1, "once", special_recovery, "special_attack"),
        ("hit", .35, "once", to_idle(windup_from(hit, w0), w0, .35, .12), "idle"),
        ("death", 1.2, "hold", windup_from(death, w0), "idle")])


BUILDERS = {"mare_marujo": build_marujo, "mare_arpoador": build_arpoador, "mare_casco": build_casco, "mare_capitao": build_capitao}

if __name__ == "__main__":
    for name in (sys.argv[1:] or BUILDERS):
        BUILDERS[name]()
