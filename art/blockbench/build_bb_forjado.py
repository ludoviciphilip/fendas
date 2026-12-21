#!/usr/bin/python3
"""Forjado NPCs r0 (mercador), r1 (mestre), r5 (guarda), modeled from scratch.

Ferramenta local (nao roda no build.sh). Monta cada modelo pelas ferramentas
headless do Blockbench (create/edit/add_texture) com atlas quadrado pintado a
mao (PIL), glow e MER. Coordenadas do Blockbench: frente = -Z, braco DIREITO = +X.

  /usr/bin/python3 art/blockbench/build_bb_forjado.py [r0 r1 r5]
"""
import base64, io, json, random, subprocess, sys, zlib
from pathlib import Path
from PIL import Image, ImageDraw

ART = Path(__file__).resolve().parent.parent
NPC = ART / "blockbench" / "npc"
TEX = ART / "blockbench" / "textures"
TOOL = Path.home() / "Projects/tools/blockbench-mcp-plugin"
FACES = ("north", "south", "east", "west", "up", "down")


def call(tool, args):
    tmp = Path(__import__("tempfile").gettempdir()) / "forjado_args.json"
    tmp.write_text(json.dumps(args))
    r = subprocess.run([str(TOOL / "node_modules/.bin/bun"), "run", "headless/call.ts", "--root", str(ART), tool,
                        "@" + str(tmp)], cwd=TOOL, capture_output=True, text=True, timeout=180)
    if r.returncode:
        raise RuntimeError(r.stdout + r.stderr)
    return r.stdout


# ---------------------------------------------------------------- materials
# 4 tone bands: highlight, base, shade, outline
def pal(base):
    f = lambda k: tuple(max(0, min(255, int(c * k))) for c in base)
    return (f(1.18), base, f(0.86), f(0.64))


# palettes sampled from the concept crops (docs/concept/ref_raw/forjado_lineup_1.webp)
MERC = {"shadowstone": (84, 89, 84), "core": (79, 224, 232), "core_hi": (228, 255, 255), "stone": (162, 164, 155), "stone2": (130, 131, 123), "copper": (172, 116, 80), "patina": (96, 140, 118),
        "leather": (132, 98, 72), "leather2": (96, 70, 53), "wood": (128, 92, 66), "iron": (170, 168, 160),
        "dark": (58, 57, 54), "moss": (112, 132, 66), "cyan": (130, 250, 250), "cyan2": (220, 255, 255),
        "gold": (190, 152, 96), "stain": [(134, 104, 74), (104, 120, 74)]}
MESTRE = dict(MERC, stone=(140, 146, 134), stone2=(108, 116, 108), rune=(140, 244, 238), gold=(190, 150, 90),
              stain=[(112, 138, 116), (140, 112, 80)])
GUARDA = dict(MERC, stone=(126, 128, 119), stone2=(96, 98, 91), teal=(100, 136, 120), copper=(180, 114, 76),
              stain=[(104, 142, 124), (138, 100, 74)])
METAL = {"copper": (190, 90), "patina": (90, 150), "iron": (210, 80), "gold": (220, 60), "teal": (110, 140)}
GLOWMATS = {"cyan", "cyan2"}
# cristal do mercador (corpo #4fe0e8, nucleo #e4ffff)
CORE_BODY, CORE_HOT = (79, 224, 232), (228, 255, 255)
RUNE, HALO = (127, 240, 238), (63, 140, 138)


class Model:
    def __init__(self, name, palette):
        self.name, self.pal = name, palette
        self.bones, self.cubes = [], []
        self.pose = None          # (rotation, origin) applied to unrotated cubes (bent forearms)

    def bone(self, name, parent, pivot):
        self.bones.append((name, parent, [round(v, 3) for v in pivot]))

    def c(self, bone, name, lo, hi, mat, rot=None, origin=None, deco=None, style=None):
        lo, hi = [min(a, b) for a, b in zip(lo, hi)], [max(a, b) for a, b in zip(lo, hi)]
        if self.pose and not rot:
            rot, origin = self.pose
        if rot and origin is None:
            origin = [(a + b) / 2 for a, b in zip(lo, hi)]
        self.cubes.append(dict(bone=bone, name=f"{name}_{len(self.cubes)}", lo=lo, hi=hi, mat=mat, rot=rot,
                               origin=origin, deco=deco or {}, style=style))


# ---------------------------------------------------------------- painting
def paint_face(img, glow, mer, rect, mat, palette, face, style, deco, seed):
    x0, y0, w, h = rect
    rng = random.Random(seed)
    hi, base, sh, out = pal(palette[mat])
    d = ImageDraw.Draw(img)
    if face == "up":
        base_, top_, bot_ = hi, pal(hi)[0], base
    elif face == "down":
        base_, top_, bot_ = sh, sh, pal(sh)[2]
    elif face in ("east", "west", "south"):
        base_, top_, bot_ = pal(base)[1], hi, sh
    else:
        base_, top_, bot_ = base, hi, sh
    for yy in range(h):
        t = (yy + 0.5) / h
        col = top_ if t < 0.24 else (bot_ if t > 0.70 else base_)
        d.line([(x0, y0 + yy), (x0 + w - 1, y0 + yy)], fill=col + (255,))

    def px(xx, yy, col):
        if 0 <= xx < w and 0 <= yy < h:
            img.putpixel((x0 + xx, y0 + yy), tuple(col) + (255,))

    if mat in ("core", "core_hi"):
        for yy in range(h):
            for xx in range(w):
                hot = mat == "core_hi" or (w * .22 <= xx < w * .78 and h * .22 <= yy < h * .78)
                col = CORE_HOT if hot else CORE_BODY
                px(xx, yy, col)
                glow.putpixel((x0 + xx, y0 + yy), col + (255,))
                mer.putpixel((x0 + xx, y0 + yy), (0, 255, 80))
        return

    if mat in GLOWMATS:
        core = pal(palette[mat])[0]
        for yy in range(h):
            for xx in range(w):
                edge = xx in (0, w - 1) or yy in (0, h - 1)
                col = sh if edge and min(w, h) > 3 else (core if xx + yy < (w + h) // 2 else base)
                px(xx, yy, col)
                glow.putpixel((x0 + xx, y0 + yy), col + (255,))
                mer.putpixel((x0 + xx, y0 + yy), (0, 255, 80))
        if min(w, h) > 4:
            for k in range(min(w, h) // 2):
                px(1 + k, 1 + k, (255, 255, 255))
        return

    # grain / wear: deliberate small flecks, never per-pixel noise
    area = w * h
    for _ in range(area // 22):
        xx, yy = rng.randrange(w), rng.randrange(h)
        col = sh if rng.random() < 0.6 else hi
        px(xx, yy, col)
        if rng.random() < 0.5:
            px(xx + 1, yy, col)
    if mat.startswith("stone") and min(w, h) >= 6:
        for _ in range(1 + area // 260):            # cracks
            xx, yy = rng.randrange(1, w - 1), rng.randrange(1, max(2, h // 2))
            for _k in range(rng.randrange(3, 7)):
                px(xx, yy, out)
                px(xx + 1, yy, hi)
                xx += rng.choice((-1, 0, 1))
                yy += 1
    if (mat.startswith("stone") or mat == "teal") and min(w, h) >= 5:   # rust / verdigris blotches
        for k in range(area // 90 + (rng.random() < .5)):
            col = palette["stain"][rng.randrange(2)] if mat != "teal" else rng.choice(
                [palette["stone"], (150, 108, 74)])
            xx, yy = rng.randrange(w), rng.randrange(h)
            for _k in range(rng.randrange(3, 8)):
                px(xx, yy, col)
                xx += rng.choice((-1, 0, 1))
                yy += rng.choice((0, 0, 1))
    if mat == "copper" and min(w, h) >= 3:            # patina creeping from the bottom
        ph, pb, ps, _ = pal(palette["patina"])
        for xx in range(w):
            depth = rng.choice((0, 0, 1, 1, 2, 3)) if h > 5 else rng.choice((0, 0, 1))
            for k in range(depth):
                px(xx, h - 1 - k, pb if k else ps)
        for _ in range(area // 60):
            px(rng.randrange(w), rng.randrange(h), ph)
    if mat in ("leather", "leather2", "cloth") and min(w, h) >= 5:
        for xx in range(1, w - 1, 3):                  # stitching
            stitch = palette.get("stitch") if mat == "leather" else None
            px(xx, 1, stitch or pal(palette[mat])[0])
            px(xx, h - 2, stitch or pal(palette[mat])[0])
    if mat == "wood":
        if h >= w:
            for xx in range(1, w, 3):
                d.line([(x0 + xx, y0), (x0 + xx, y0 + h - 1)], fill=sh + (255,))
        else:
            for yy in range(1, h, 3):
                d.line([(x0, y0 + yy), (x0 + w - 1, y0 + yy)], fill=sh + (255,))
    if mat in ("iron", "gold") and min(w, h) >= 4:
        for k in range(min(w, h) - 2):
            px(1 + k, h - 2 - k, hi)

    # outline + top-left bevel
    if min(w, h) >= 3:
        d.rectangle([x0, y0, x0 + w - 1, y0 + h - 1], outline=out + (255,))
    if min(w, h) >= 5:
        for xx in range(1, w - 1):
            px(xx, 1, pal(top_)[0])
        for yy in range(1, h - 1):
            px(1, yy, top_)
    if style != "nobolt" and (mat.startswith("stone") or mat == "teal") or style == "bolt":
        if w >= 11 and h >= 9 and face != "down":
            cp = pal(palette["iron"])
            for bx in (2, w - 4):
                for by in (2, h - 4):
                    px(bx, by, cp[0]); px(bx + 1, by, cp[1]); px(bx, by + 1, cp[1]); px(bx + 1, by + 1, cp[3])
    if style == "moss" and face != "down":
        mp = pal(palette["moss"])
        if face == "up":
            for _ in range(area // 7):
                xx, yy = rng.randrange(w), rng.randrange(h)
                if xx < w * 0.6 or yy < 2:
                    c = rng.choice(mp[:3]); px(xx, yy, c); px(xx + 1, yy, c)
        else:
            for xx in range(w):
                depth = rng.choice((0, 1, 1, 2, 3)) if xx < w * 0.7 else rng.choice((0, 0, 1))
                for k in range(min(depth, h)):
                    px(xx, k, mp[0] if k == 0 else (mp[1] if k < 2 else mp[2]))

    if style in ("shade", "moss") and palette.get("shadow") and mat == "stone":
        # valor: sombra funda no pe e face de baixo, luz no topo
        sc = palette["shadow"]
        if face == "down":
            d.rectangle([x0, y0, x0 + w - 1, y0 + h - 1], fill=sc + (255,))
        elif face != "up" and h >= 6:
            for xx in range(w):
                px(xx, h - 1, sc)
                px(xx, h - 2, sc)
    if face in deco:
        def gl(xx, yy, col):
            if 0 <= xx < w and 0 <= yy < h:
                px(xx, yy, col)
                glow.putpixel((x0 + xx, y0 + yy), tuple(col) + (255,))
                mer.putpixel((x0 + xx, y0 + yy), (0, 230, 100))
        deco[face](px, gl, w, h, palette)


def pack(cubes, density, size=256):
    items = []
    for i, cu in enumerate(cubes):
        dx, dy, dz = (cu["hi"][k] - cu["lo"][k] for k in range(3))
        for f in FACES:
            a, b = {"north": (dx, dy), "south": (dx, dy), "east": (dz, dy), "west": (dz, dy),
                    "up": (dx, dz), "down": (dx, dz)}[f]
            items.append((max(2, round(a * density)), max(2, round(b * density)), i, f))
    items.sort(key=lambda t: (-t[1], -t[0]))
    shelves, y, rects = [], 0, {}
    for w, h, i, f in items:
        for s in shelves:
            if s[1] >= h and s[2] + w <= size:
                rects[i, f] = (s[2], s[0], w, h)
                s[2] += w
                break
        else:
            if y + h > size:
                return None
            shelves.append([y, h, w])
            rects[i, f] = (0, y, w, h)
            y += h
    return rects


def data_url(img):
    b = io.BytesIO()
    img.save(b, "PNG")
    return "data:image/png;base64," + base64.b64encode(b.getvalue()).decode()


# hidden or redundant pieces, dropped to keep each model within 90 cubes
DROP = {"r0": ("backlow", "pauldron_edge", "upperplate", "elbowpin", "bib_corner", "kneejoint", "earbolt", "h_peg", "side"),
        "r5": ("upperplate", "elbowpin", "kneejoint", "kneeframe", "toe", "hinge", "helmridge", "groin", "flank",
               "boss_tip", "crystal_hi", "gorget", "hipblock")}


def write(m, role):
    m.cubes = [c for c in m.cubes if c["name"].rsplit("_", 1)[0] not in DROP.get(role, ())
               and not (role == "r5" and c["name"].startswith("frame_") and c["lo"][2] > 4)]
    name = f"npc_forjado_{role}"
    for dens in (3.0, 2.5, 2.25, 2.0, 1.75, 1.5):
        rects = pack(m.cubes, dens)
        if rects:
            break
    img = Image.new("RGBA", (256, 256), (255, 0, 255, 255))
    glow = Image.new("RGBA", (256, 256), (0, 0, 0, 0))
    mer = Image.new("RGB", (256, 256), (0, 0, 220))
    for (i, f), rect in rects.items():
        cu = m.cubes[i]
        metal, rough = METAL.get(cu["mat"], (0, 220))
        x, y, w, h = rect
        ImageDraw.Draw(mer).rectangle([x, y, x + w - 1, y + h - 1], fill=(metal, 0, rough))
        paint_face(img, glow, mer, rect, cu["mat"], m.pal, f, cu["style"], cu["deco"],
                   zlib.crc32(f"{name}/{cu['name']}/{f}".encode()))
    TEX.mkdir(exist_ok=True)
    for suffix, t in (("", img), ("_glow", glow), ("_mer", mer)):
        t.save(TEX / f"{name}{suffix}.png")

    rel = f"blockbench/npc/{name}.bbmodel"
    call("bbmodel_create", {"file": rel, "format": "bedrock", "overwrite": True})
    ops = [{"op": "set_model_properties", "name": name, "model_identifier": f"geometry.fendas.{name}",
            "resolution": {"width": 256, "height": 256}}]
    for bname, parent, pivot in m.bones:
        op = {"op": "add_group", "name": bname, "origin": pivot}
        if parent:
            op["parent"] = parent
        ops.append(op)
    for i, cu in enumerate(m.cubes):
        faces = {}
        for f in FACES:
            x, y, w, h = rects[i, f]
            faces[f] = {"uv": [x, y, x + w, y + h]}
        op = {"op": "add_cube", "name": cu["name"], "from": [round(v, 3) for v in cu["lo"]],
              "to": [round(v, 3) for v in cu["hi"]], "parent": cu["bone"], "box_uv": False, "faces": faces}
        if cu["rot"]:
            op["rotation"] = cu["rot"]
            op["origin"] = [round(v, 3) for v in cu["origin"]]
        ops.append(op)
    call("bbmodel_edit", {"file": rel, "ops": ops}) if False else call("bbmodel_edit", {"file": rel, "operations": ops})
    for suffix, t in (("", img), ("_glow", glow), ("_mer", mer)):
        call("bbmodel_edit", {"file": rel, "operations": [
            {"op": "add_texture", "name": name + suffix, "source": data_url(t), "width": 256, "height": 256}]})
    path = ART / rel
    doc = json.loads(path.read_text())
    for t in doc["textures"]:
        t["uv_width"] = t["uv_height"] = 256
    tid = 0
    for e in doc["elements"]:
        for f in e["faces"].values():
            f["texture"] = tid
    path.write_text(json.dumps(doc))
    (NPC / f"{name}.json").write_text(json.dumps({
        "entity": name, "generator": "art_npcs", "geometry_identifier": f"geometry.fendas.{name}",
        "animations": [], "textures": {"color": f"npc/forjado_{role}", "glow": f"npc/forjado_{role}_glow",
                                       "mer": f"npc/forjado_{role}_mer"}}, indent=2) + "\n")
    # magenta check inside every textured face rect
    bad = 0
    px = img.load()
    for e in doc["elements"]:
        for f in e["faces"].values():
            u0, v0, u1, v1 = f["uv"]
            bad += sum(px[x, y][:3] == (255, 0, 255) for x in range(int(u0), int(u1)) for y in range(int(v0), int(v1)))
    ymin = min(cu["lo"][1] for cu in m.cubes)
    print(f"{name}: cubes={len(doc['elements'])} density={dens} magenta={bad} ymin={ymin}")


# ---------------------------------------------------------------- shared anatomy
def rig(m, body_y1, head_y0, shoulder_x, arm_y1, leg_x, leg_y1, core_y, core_z):
    m.bone("root", None, (0, 0, 0))
    m.bone("body", "root", (0, body_y1, 0))
    m.bone("head", "body", (0, head_y0, 0))
    m.bone("rightArm", "body", (shoulder_x, arm_y1, 0))
    m.bone("leftArm", "body", (-shoulder_x, arm_y1, 0))
    m.bone("rightLeg", "root", (leg_x, leg_y1, 0))
    m.bone("leftLeg", "root", (-leg_x, leg_y1, 0))
    m.bone("core", "body", (0, core_y, core_z))


def mx(m, s, bone, name, x0, x1, y0, y1, z0, z1, mat, rz=None, **kw):
    """box mirrored in X by side s (+1 = model's right)."""
    if rz is not None:
        kw["rot"] = [0, 0, rz * s]
    if kw.get("origin"):
        o = kw["origin"]
        kw["origin"] = [o[0] * s, o[1], o[2]]
    m.c(bone, name, (s * x0, y0, z0), (s * x1, y1, z1), mat, **kw)


def leg(m, s, cx, w, top, plate="stone", knee_mat="stone2", trim=None, style=None, deco=None):
    """blocky leg as drawn: thigh slab, dark knee, square knee cap, flared shin boot, two-step foot."""
    b = "rightLeg" if s > 0 else "leftLeg"
    h = w / 2
    knee = top * 0.53
    deco = deco or {}
    mx(m, s, b, "hip", cx - h + 1, cx + h - 1, top - 1.6, top + 1, -2, 2, "dark")
    mx(m, s, b, "thigh", cx - h + .3, cx + h - .3, knee + .8, top - 1, -h + .3, h - .3, plate,
       style="bolt", deco=deco.get("thigh"))
    mx(m, s, b, "kneejoint", cx - h + 1.2, cx + h - 1.2, knee - .8, knee + 1.2, -h + 1.2, h - 1.2, "dark")
    mx(m, s, b, "kneecap", cx - h + .9, cx + h - .9, knee - 1.6, knee + 1.8, -h - .8, -h + 1.2, knee_mat,
       style="bolt")
    mx(m, s, b, "shin", cx - h - .2, cx + h + .2, 2.4, knee - .5, -h + .1, h - .1, plate, style=style or "bolt",
       deco=deco.get("shin"))
    if trim:
        mx(m, s, b, "ankle", cx - h - .5, cx + h + .5, 2.4, 3.4, -h - .2, h + .2, trim)
    mx(m, s, b, "foot", cx - h - .5, cx + h + .5, 0, 2.5, -h - 1, h + .6, "stone2")
    mx(m, s, b, "toe", cx - h + .1, cx + h - .1, 0, 1.6, -h - 2.4, -h - 1, "stone")


def hand(m, s, bone, cx, y_top, size):
    """palm + three jointed fingers + thumb, hanging below y_top."""
    h = size / 2
    mx(m, s, bone, "palm", cx - h, cx + h, y_top - 2.8, y_top, -h, h, "stone2", style="nobolt")
    fw = (size - .4) / 3
    for k in range(3):
        z = -h + k * (fw + .2)
        mx(m, s, bone, "finger", cx - .3, cx + h, y_top - 4.8, y_top - 2.8, z, z + fw, "stone")
    mx(m, s, bone, "thumb", cx - h - .1, cx - h + 1.7, y_top - 4.4, y_top - 1.4, -h - .5, -h + 1.3, "stone")


def arm(m, s, sx, y1, elbow, wrist, up_w, fore_w, hand_w, fore_mat="stone", band="copper", style=None,
        bend=0, yaw=0, fore_deco=None):
    """segmented arm: ball joint, upper, elbow, big forearm block with a riveted band, fist."""
    b = "rightArm" if s > 0 else "leftArm"
    cx = sx + fore_w / 2 + .3
    u, f = up_w / 2, fore_w / 2
    mx(m, s, b, "shoulderball", sx - .4, cx + u - .6, y1 - 4, y1 - .5, -2.2, 2.2, "dark")
    mx(m, s, b, "upperarm", cx - u, cx + u, elbow + 1, y1 - 3, -u, u, "stone2", style="nobolt")
    mx(m, s, b, "upperplate", cx + u - .5, cx + u + .7, elbow + 2, y1 - 3.5, -u + .4, u - .4, "stone")
    mx(m, s, b, "elbow", cx - u + .7, cx + u - .7, elbow - 1, elbow + 1.2, -u + .7, u - .7, "dark")
    mx(m, s, b, "elbowpin", cx + u - .9, cx + u + .5, elbow - .9, elbow + 1.1, -1, 1, "gold")
    if bend or yaw:
        m.pose = ([bend, yaw * s, 0], [cx * s, elbow, 0])
    mx(m, s, b, "forearm", cx - f, cx + f, wrist + .8, elbow - .4, -f, f, fore_mat, style=style or "bolt",
       deco=fore_deco)
    mx(m, s, b, "band", cx - f - .4, cx + f + .4, wrist + 2.2, wrist + 3.8, -f - .4, f + .4, band, style="bolt")
    mx(m, s, b, "wrist", cx - 1.6, cx + 1.6, wrist - .2, wrist + 1, -1.6, 1.6, "dark")
    hand(m, s, b, cx, wrist, hand_w)
    m.pose = None
    return cx


# ---------------------------------------------------------------- face helpers
def mouth_deco(px, gl, w, h, p):
    dk = pal(p["dark"])[3]
    y = h // 2
    for x in range(1, w - 1):
        px(x, y, dk)
        px(x, y + 1, pal(p["stone2"])[0])


# glifos 5x5 angulares, assimetricos: tracos retos, ganchos e pontos (nada de letra ou numero)
GLYPHS = (
    ("..#..",     # asa dupla com pontos
     ".#.#.",
     "#...#",
     ".....",
     "##.#."),
    ("##...",     # canto quebrado, ponto e contra-gancho
     "#..#.",
     "....#",
     ".#.##",
     ".#..."),
    ("#...#",     # pinca aberta
     ".#.#.",
     ".....",
     "##..#",
     ".#.##"),
    ("#..##",     # ganchos opostos
     ".#..#",
     ".....",
     "#..#.",
     "##..#"),
    (".#...",     # losango com rabicho
     "#.#..",
     ".#..#",
     "....#",
     "##.##"),
)


def rune(gl, ox, oy, kind, k=1):
    """glifo com halo de 1 px; gl(x, y, cor) pinta cor + emissivo."""
    on = {(ox + i * k + a, oy + j * k + b) for j, row in enumerate(GLYPHS[kind % len(GLYPHS)])
          for i, ch in enumerate(row) if ch == "#" for a in range(k) for b in range(k)}
    for x, y in on:
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            q = (x + dx, y + dy)
            # vaos internos ficam escuros para os tracos nao virarem borrao
            if q not in on and sum((q[0] + a, q[1] + b) in on for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1))) < 2:
                gl(q[0], q[1], HALO)
    for x, y in on:
        gl(x, y, RUNE)


def runes(*spots, big=False):
    def f(px, gl, w, h, p):
        k = 2 if big and min(w, h) >= 12 else 1
        for fx, fy, kind in spots:
            ox = max(0, min(w - 5 * k, round(fx * w - 2.5 * k)))
            oy = max(0, min(h - 5 * k, round(fy * h - 2.5 * k)))
            rune(gl, ox, oy, kind, k)
    return f


# ================================================================ r0 MERCADOR
def build_r0():
    """Brosk (concept fig. 1): muralha baixa de pedra, ombreiras em dois degraus, avental longo, martelo na mao."""
    m = Model("r0", dict(MERC, leather=(124, 80, 55), stitch=(56, 30, 18), shadow=(64, 69, 65)))
    rig(m, body_y1=26, head_y0=27, shoulder_x=8, arm_y1=25, leg_x=4.4, leg_y1=11, core_y=23.2, core_z=-5)
    for s in (1, -1):
        leg(m, s, 4.4, 6.2, 11, style="moss" if s < 0 else "bolt", knee_mat="stone")
    m.c("body", "pelvis", (-6, 10.5, -3.5), (6, 13.5, 3.5), "stone2")
    m.c("body", "waist", (-5.4, 13, -3.4), (5.4, 16, 3.4), "dark")
    m.c("body", "belly", (-7, 15, -4.4), (7, 20, 4.4), "stone")
    m.c("body", "chest", (-8, 19.4, -4.8), (8, 27, 4.8), "stone", style="moss")
    for s in (1, -1):
        mx(m, s, "body", "pec", 2.2, 7.6, 22.4, 26.4, -5.7, -4.6, "stone", style="shade")
        mx(m, s, "body", "collar", 2.4, 7, 26, 28.2, -4.6, 3.6, "stone2", rz=-8)
        mx(m, s, "body", "side", 7.4, 8.8, 15.5, 21, -3.4, 3.4, "stone2")
        mx(m, s, "body", "backplate", .5, 7.4, 19.8, 26.4, 4.6, 5.6, "stone2", style="bolt")
        mx(m, s, "body", "backlow", .6, 6, 14, 19, 4, 5, "stone")
    # core in a V notch above the apron
    for s in (1, -1):
        mx(m, s, "body", "notch", 1.0, 2.4, 20.9, 25.6, -5.9, -4.6, "stone2", rz=-32)
    # cristal a frente dos notch, cerca de 4x4, emissivo
    m.c("core", "crystal", (-1.5, 21.6, -6.5), (1.5, 24.6, -4.6), "core", rot=[0, 0, 45])
    m.c("core", "crystal_hi", (-.75, 22.35, -6.8), (.75, 23.85, -6.4), "core_hi", rot=[0, 0, 45])
    def pocket(px, gl, w, h, p):
        hi, base, sh, out = pal(p["leather"])
        x0, x1, y0, y1 = w // 4, w - w // 4, h // 5, h * 3 // 5
        for x in range(x0, x1):
            px(x, y0, out); px(x, y0 + 1, hi); px(x, y1, out)
        for y in range(y0, y1):
            px(x0, y, out); px(x1, y, out)
        for x in range(x0 + 1, x1, 2):
            px(x, y0 + 3, hi)

    def worn(px, gl, w, h, p):
        hi, base, sh, out = pal(p["leather2"])
        for x, y in ((2, 3), (w - 5, 5), (w // 2, h - 5), (4, h - 7)):
            px(x, y, sh); px(x + 1, y, sh); px(x + 1, y + 1, sh); px(x + 2, y + 1, out)
    m.c("body", "apron_bib", (-4.8, 14, -6.3), (4.8, 21, -4.5), "leather", deco={"north": pocket})
    for s in (1, -1):
        mx(m, s, "body", "bib_corner", 3.0, 5.0, 20.4, 22.4, -6.35, -5.2, "leather")
        mx(m, s, "body", "strap", 3.3, 5.0, 21.6, 27.6, -6.2, -5.4, "leather")
        mx(m, s, "body", "strapover", 3.3, 5.0, 27, 28.6, -5.6, 1.5, "leather2")
        mx(m, s, "body", "rivet", 3.5, 4.8, 21, 22.3, -6.75, -6.2, "gold")
    m.c("body", "belt", (-7.2, 13.6, -5), (7.2, 15.4, 4.7), "leather2")
    m.c("body", "apron_skirt", (-6.6, 6.2, -6.4), (6.6, 14.4, -5.2), "leather", rot=[-4, 0, 0], origin=[0, 14.4, -5.8],
        deco={"north": worn})
    for x0, x1, y in ((-6.6, -3.8, 4.4), (-2.4, .4, 5), (2, 4, 4), (4.8, 6.6, 5.4)):
        m.c("body", "apron_tatter", (x0, y, -6.4), (x1, 6.4, -5.3), "leather", rot=[-4, 0, 0],
            origin=[0, 14.4, -5.8], style="nobolt")
    # merchant touch: rolled ledger / pouch at the hip
    m.c("body", "pouch", (-9.2, 10.6, -3.6), (-6.8, 14.2, -.8), "leather2")
    m.c("body", "pouchflap", (-9.4, 13, -3.9), (-6.6, 14.4, -.6), "leather")
    # two-step pauldrons
    for s in (1, -1):
        b = "rightArm" if s > 0 else "leftArm"
        mx(m, s, b, "pauldron", 7.6, 15.8, 22.6, 27.4, -4.6, 4.6, "stone", rz=-8, origin=[9, 26, 0],
           style="moss")
        mx(m, s, b, "pauldron_lip", 8.2, 16.2, 21.6, 23, -4.9, 4.9, "shadowstone", rz=-8, origin=[9, 26, 0])
        mx(m, s, b, "pauldron_top", 9.4, 15, 27.2, 30.2, -3.4, 3.4, "stone", rz=-8, origin=[9, 26, 0],
           style="shade")
        mx(m, s, b, "pauldron_edge", 9.2, 15.2, 27, 28, -3.7, 3.7, "stone2", rz=-8, origin=[9, 26, 0])
    cx = arm(m, 1, 8, 25, 17.4, 9.4, 4.4, 6.6, 5.4, bend=40)
    arm(m, -1, 8, 25, 17.4, 9.4, 4.4, 6.6, 5.4, bend=12, style="moss")
    # the hammer, held across the front by the right fist
    hp = [cx, 9.4, -6.4]
    r = [0, 0, -36]

    def h(name, x0, x1, y0, y1, z0, z1, mat, **kw):
        m.c("rightArm", name, (x0, y0, z0), (x1, y1, z1), mat, rot=r, origin=hp, **kw)
    h("h_shaft", 5.5, cx + 4.4, 8.4, 10.4, -7.6, -5.6, "wood")
    h("h_pommel", cx + 4, cx + 6, 8, 10.8, -8, -5.2, "dark")
    h("h_grip", cx + 2.4, cx + 4, 8.1, 10.7, -7.9, -5.3, "leather2")
    h("h_collar", 8.4, 9.6, 8, 10.8, -8, -5.2, "copper")
    h("h_head", 3.6, 8.6, 5.9, 12.9, -10.6, -6.1, "iron", style="bolt")
    h("h_cap_t", 3.2, 9.0, 12.4, 14.0, -10.85, -5.85, "stone2", style="bolt")
    h("h_cap_b", 3.2, 9.0, 4.8, 6.4, -10.85, -5.85, "stone2", style="bolt")
    h("h_peg", 3.8, 5.6, 8.6, 10.4, -11.6, -10.6, "copper")
    # small head with the split crest
    m.c("head", "neck", (-2.6, 26.4, -2.4), (2.6, 29, 2.4), "dark")
    m.c("head", "skull", (-4.2, 28.6, -3.8), (4.2, 36, 3.8), "stone", style="nobolt")
    m.c("head", "brow", (-4.6, 33.4, -4.9), (4.6, 35.2, -3.4), "stone", style="nobolt")
    for s in (1, -1):
        mx(m, s, "head", "ridge", 1.6, 4.2, 35.6, 37, -4.2, 3.6, "stone2", style="nobolt")
        mx(m, s, "head", "cheek", 2.8, 4.6, 29, 33.4, -4.8, -3.4, "stone2", style="nobolt")
        mx(m, s, "head", "eye", .8, 2.8, 31.6, 33.3, -4.2, -3.5, "cyan")
        mx(m, s, "head", "earbolt", 4, 5, 30.6, 33.4, -1.4, 1.4, "stone2")
    m.c("head", "crest", (-1.2, 33.6, -5.2), (1.2, 37.6, 3.8), "stone", style="nobolt")
    m.c("head", "nose", (-.8, 29.4, -5.3), (.8, 33.8, -3.6), "stone", style="nobolt")
    m.c("head", "chin", (-2.8, 28.4, -4.6), (2.8, 30.8, -3.4), "stone2", deco={"north": mouth_deco}, style="nobolt")
    m.c("head", "nape", (-3, 30, 3.6), (3, 34.4, 4.8), "stone2", style="bolt")
    return m


# ================================================================ r1 MESTRE
def build_r1():
    """Vigilia (concept fig. 2): runas ciano, ombreiras com friso dourado, antebracos erguidos com a tabua."""
    m = Model("r1", dict(MESTRE, gold=(138, 110, 62), slate=(78, 78, 71), pale=(144, 139, 124),
                           tab=(99, 115, 108)))
    rig(m, body_y1=31, head_y0=32, shoulder_x=7, arm_y1=30, leg_x=4, leg_y1=16, core_y=26, core_z=-4.6)
    for s in (1, -1):
        leg(m, s, 4, 5.4, 16, knee_mat="stone2",
            deco={"thigh": {"north": runes((.5, .5, 1 if s > 0 else 3), big=True),
                            "east": runes((.5, .5, 2)), "west": runes((.5, .5, 0))},
                  "shin": {"north": runes((.5, .42, 4 if s > 0 else 0), big=True),
                           "south": runes((.5, .5, 1))}})
        mx(m, s, "body", "hipplate", 4, 6.6, 15.6, 18.6, -3, 3, "stone2", rz=10, origin=[4, 18, 0])
    m.c("body", "pelvis", (-4.4, 15, -2.8), (4.4, 17.8, 2.8), "stone2")
    m.c("body", "groin", (-2.6, 13.6, -3.8), (2.6, 17.4, -2.6), "stone", style="bolt")
    m.c("body", "groin_tip", (-1.4, 12.6, -3.7), (1.4, 14, -2.7), "stone2")
    m.c("body", "waist", (-3, 17.6, -2.4), (3, 21, 2.4), "dark")
    m.c("body", "belt", (-4.8, 17.2, -3.2), (4.8, 18.4, 3.2), "gold")
    m.c("body", "ribs", (-5.6, 20, -3.4), (5.6, 23.6, 3.4), "stone2", style="bolt")
    m.c("body", "chest", (-7, 23, -3.8), (7, 31.2, 3.8), "stone",
        deco={"south": runes((.3, .5, 1), (.72, .5, 4), big=True),
              "east": runes((.5, .5, 2)), "west": runes((.5, .5, 3))})
    for s in (1, -1):
        mx(m, s, "body", "pec", .3, 6.6, 23.8, 30.4, -5, -3.6, "slate", rz=-5, style="nobolt",
           deco={"north": runes((.5, .5, 1 if s > 0 else 2), big=True)})
        mx(m, s, "body", "pec_base", 1, 5.6, 22.6, 24, -5.2, -3.6, "stone2", rz=14)
        mx(m, s, "body", "backplate", .4, 6, 24, 30, 3.6, 4.8, "stone2", style="bolt",
           deco={"south": runes((.5, .5, 0 if s > 0 else 2), big=True)})

    def inscription(px, gl, w, h, p):
        # entalhe: losangos e tracos, sem forma de escrita
        y = h // 2
        for x in range(3, w - 3, 6):
            for dx, dy in ((0, 0), (1, -1), (1, 1), (2, 0)):
                gl(x + dx, y + dy, HALO)
            gl(x + 4, y, RUNE)
    m.c("body", "gorget", (-5, 30, -5.2), (5, 33, -2), "stone2", deco={"north": inscription}, style="nobolt")
    m.c("body", "gorget_trim", (-5.4, 29.4, -5.4), (5.4, 30.4, -2), "gold")
    m.c("body", "collar_back", (-5, 30.4, 1.6), (5, 32.6, 4.4), "stone2")
    m.c("core", "crystal", (-.9, 22.4, -5.6), (.9, 24.2, -4.8), "cyan", rot=[0, 0, 45])
    # wide trimmed pauldrons
    for s in (1, -1):
        b = "rightArm" if s > 0 else "leftArm"
        o = [8, 30, 0]
        side_rune = runes((.5, .45, 0 if s > 0 else 4), big=True)
        mx(m, s, b, "pauldron", 6.8, 14.2, 27.4, 33, -4.2, 4.2, "pale", rz=-12, origin=o, style="nobolt",
           deco={"north": runes((.55, .5, 0 if s > 0 else 2), big=True), "south": runes((.5, .5, 4), big=True),
                 "east": side_rune, "west": side_rune})
        # friso dourado so nas bordas
        for z0, z1 in ((-4.5, -3.3), (3.3, 4.5)):
            mx(m, s, b, "pauldron_trim_t", 6.6, 14.6, 32.6, 33.7, z0, z1, "gold", rz=-12, origin=o)
        mx(m, s, b, "pauldron_trim_e", 13.4, 14.6, 32.6, 33.6, -3.3, 3.3, "gold", rz=-12, origin=o)
        mx(m, s, b, "pauldron_trim_o", 13.8, 14.5, 27.4, 28.6, -4.4, 4.4, "gold", rz=-12, origin=o)
        mx(m, s, b, "pauldron_low", 8.4, 15.2, 26, 27.6, -3.8, 3.8, "stone2", rz=-12, origin=o)
        arm(m, s, 7, 30, 22.4, 14.4, 3.8, 5.4, 4.2, band="gold", bend=68 if s > 0 else 78,
            yaw=44 if s > 0 else 36,
            fore_deco={"up": runes((.5, .5, 2)), "north": runes((.5, .4, 3), big=True),
                       "east": runes((.5, .4, 1)), "west": runes((.5, .4, 1))})

    def page(px, gl, w, h, p):
        k = 2 if w >= 12 and h >= 22 else 1
        ox = (w - 5 * k) // 2
        rune(gl, ox, h // 2 - 5 * k - 1, 3, k)
        rune(gl, ox, h // 2 + 2, 0, k)

    def edge_glow(px, gl, w, h, p):
        for x in range(w):
            gl(x, 0, HALO); gl(x, h - 1, HALO)
        for y in range(h):
            gl(0, y, HALO); gl(w - 1, y, HALO)
    # tabua de pedra com cantos chanfrados (dois cubos cruzados), sobre as duas maos
    TX, TY, TZ = -1.0, 17.8, -10.2
    tr, to = [10, 0, 6], [TX, TY, TZ]
    m.c("leftArm", "tablet", (TX - 2.3, TY, TZ - 1), (TX + 2.3, TY + 7.5, TZ + 1), "tab", rot=tr, origin=to,
        deco={"north": page}, style="nobolt")
    m.c("leftArm", "tablet_wide", (TX - 3, TY + .8, TZ - .9), (TX + 3, TY + 6.7, TZ + .9), "tab", rot=tr, origin=to,
        deco={"north": edge_glow}, style="nobolt")
    # head: banded helm, long nose piece, no mouth
    m.c("head", "neck", (-2, 31, -2), (2, 34, 2), "dark")
    m.c("head", "skull", (-3.8, 33.4, -3.4), (3.8, 41, 3.6), "stone", style="nobolt",
        deco={"east": runes((.5, .5, 3)), "west": runes((.5, .5, 0))})
    m.c("head", "band", (-4.3, 39.2, -4.6), (4.3, 40.2, 4.1), "gold")
    m.c("head", "brow", (-4, 37, -4.4), (4, 38.4, -3), "stone2", style="nobolt")
    for s in (1, -1):
        mx(m, s, "head", "cheek", 2.5, 4.1, 33.8, 37.2, -4.3, -3, "stone", style="nobolt")
        mx(m, s, "head", "eye", .7, 2.5, 35.5, 37.1, -3.8, -3.2, "cyan")
        mx(m, s, "head", "earpiece", 3.6, 4.8, 34.6, 38, -1.4, 1.4, "stone2")
        mx(m, s, "head", "earstud", 4.6, 5.3, 35.6, 37, -.6, .6, "gold")
    m.c("head", "nose", (-.8, 31.8, -5.2), (.8, 37.4, -3.6), "stone", style="nobolt")
    m.c("head", "chin", (-2.6, 33, -4), (2.6, 35, -3), "stone2", style="nobolt")
    m.c("head", "cap", (-3.9, 40.2, -3.5), (3.9, 42.4, 3.7), "stone2", style="nobolt")
    m.c("head", "nape", (-3, 34, 3.4), (3, 38.4, 4.6), "stone2", deco={"south": runes((.5, .5, 1))})
    return m


# ================================================================ r5 GUARDA
def build_r5():
    """Orvan (concept fig. 6): verdete e cobre, gaiola no peito, ombreiras enormes, escudo de torre."""
    m = Model("r5", GUARDA)
    rig(m, body_y1=34, head_y0=34, shoulder_x=9, arm_y1=32, leg_x=5.6, leg_y1=15, core_y=26.5, core_z=-6)
    for s in (1, -1):
        leg(m, s, 5.6, 6.8, 15, knee_mat="teal", trim="dark")
        b = "rightLeg" if s > 0 else "leftLeg"
        mx(m, s, b, "kneeframe", 3.6, 7.6, 8.4, 9.4, -4.8, -3.8, "copper")
        mx(m, s, "body", "hipblock", 4.6, 8.2, 14.4, 18.4, -3.6, 3.6, "stone2", rz=8, origin=[5, 18, 0])
    m.c("body", "pelvis", (-5, 14.2, -3.8), (5, 17.5, 3.8), "stone2", style="bolt")
    m.c("body", "groin", (-2.8, 12.4, -4.8), (2.8, 16.6, -3.6), "stone", style="bolt")
    m.c("body", "waist", (-4, 17.2, -3), (4, 20, 3), "dark")
    m.c("body", "belly", (-6.4, 19, -4.4), (6.4, 22, 4.4), "stone2", style="bolt")
    m.c("body", "chest", (-9, 21.4, -5), (9, 33.6, 5.2), "stone")
    # big cage over the heart
    m.c("body", "cage_back", (-5.2, 23, -5.4), (5.2, 30.4, -5), "dark")
    m.c("core", "crystal", (-3.2, 23.6, -5.9), (3.2, 29.6, -5.3), "cyan")
    m.c("core", "crystal_hi", (-1.7, 24.9, -6.3), (1.7, 28.3, -5.8), "cyan2", rot=[0, 0, 45])
    for x in (-4.3, -2.2, -.4, 1.4, 3.5):
        m.c("body", "bar_v", (x, 23, -7.1), (x + .8, 30.4, -6.3), "stone2", style="nobolt")
    m.c("body", "cage_t", (-6.4, 30, -7.4), (6.4, 31.8, -4.8), "copper", style="bolt")
    m.c("body", "cage_b", (-6.4, 21.8, -7.4), (6.4, 23.6, -4.8), "copper", style="bolt")
    for s in (1, -1):
        mx(m, s, "body", "cage_side", 4.6, 6.4, 23.4, 30.2, -7.2, -4.8, "copper")
        mx(m, s, "body", "flank", 6.2, 9.4, 23, 30, -5.6, -4.6, "stone2", style="bolt")
        mx(m, s, "body", "yoke", 3, 9.4, 31.6, 36, -5.4, 4.6, "teal", rz=-10, style="bolt")
        mx(m, s, "body", "backplate", .5, 8.2, 23, 32, 5, 6.2, "teal", style="bolt")
    m.c("body", "backspine", (-1.2, 18, 4), (1.2, 34, 7), "copper")
    m.c("body", "backbar", (-8.4, 26.6, 5.8), (8.4, 28.4, 6.8), "copper", style="bolt")
    m.c("body", "gorget", (-4.6, 33, -5), (4.6, 34.6, 4.4), "stone2")
    # huge verdigris pauldrons framed in copper
    for s in (1, -1):
        b = "rightArm" if s > 0 else "leftArm"
        o = [11, 33, 0]
        mx(m, s, b, "pauldron", 9, 18.4, 29.4, 37.6, -5.4, 5.4, "teal", rz=-12, origin=o, style="bolt")
        for z0, z1 in ((-5.9, -4.9), (4.9, 5.9)):
            mx(m, s, b, "frame_top", 9.4, 18.8, 36.6, 38.2, z0, z1, "copper", rz=-12, origin=o)
            mx(m, s, b, "frame_out", 17.4, 18.8, 29.6, 36.8, z0, z1, "copper", rz=-12, origin=o)
        mx(m, s, b, "pauldron_lip", 10, 19.2, 28, 30, -5.8, 5.8, "copper", rz=-12, origin=o, style="bolt")
        mx(m, s, b, "pauldron_cap", 11, 16.6, 37.4, 40, -3.6, 3.6, "teal", rz=-12, origin=o)
    arm(m, 1, 9, 32, 22.6, 13.4, 5, 7.6, 6.2, fore_mat="teal", bend=8)
    cx = arm(m, -1, 9, 32, 22.6, 14.6, 5, 6.6, 5, fore_mat="teal", bend=10)

    def cracks(px, gl, w, h, p):
        dk, hi = pal(p["stone2"])[3], pal(p["stone"])[0]
        for x, y, dx in ((5, 6, 1), (w - 7, h // 2 + 6, -1), (w - 9, 9, 1), (7, h - 14, 1)):
            for k in range(8):
                px(x, y, dk); px(x + 1, y, hi)
                y += 1
                x += dx if k % 3 else 0
    piv = [-14, 18, -6]
    yaw = [0, -16, -4]

    def sh(name, x0, x1, y0, y1, z0, z1, mat, **kw):
        m.c("leftArm", name, (x0, y0, z0), (x1, y1, z1), mat, rot=yaw, origin=piv, **kw)
    m.c("leftArm", "shield_clamp", (-cx - 2, 15, -7), (-cx + 2, 21, -2), "dark")
    X0, X1, Y0, Y1, XC, YC = -20.4, -7.4, 3.6, 30, -13.9, 17.4
    sh("shield", X0 + 1, X1 - 1, Y0 + 1, Y1 - 1, -8, -6, "stone2", deco={"north": cracks}, style="nobolt")
    sh("rim_l", X0, X0 + 2, Y0 + 1.4, Y1, -8.8, -5.8, "teal", style="bolt")
    sh("rim_r", X1 - 2, X1, Y0 + 1.4, Y1, -8.8, -5.8, "teal", style="bolt")
    sh("rim_t", X0, X1, Y1 - 1.2, Y1 + 1, -9, -5.7, "teal", style="bolt")
    sh("rim_b", X0 + 1.4, X1 - 1.4, Y0, Y0 + 2.2, -9, -5.7, "teal")
    sh("strap_v", XC - .9, XC + .9, Y0 + 2, Y1 - 1, -8.6, -8, "copper")
    sh("strap_h", X0 + 1.6, X1 - 1.6, YC - .9, YC + .9, -8.7, -8, "copper")
    sh("boss_frame", XC - 3, XC + 3, YC - 3, YC + 3, -9.4, -8.4, "copper", style="bolt")
    sh("boss", XC - 2, XC + 2, YC - 2, YC + 2, -10.2, -9.4, "teal")
    sh("boss_tip", XC - 1, XC + 1, YC - 1, YC + 1, -10.8, -10.2, "patina")
    # helm: copper cross frame over a dark face
    m.c("head", "neck", (-3, 33.4, -2.8), (3, 36, 2.8), "dark")
    m.c("head", "skull", (-4.4, 35.4, -4), (4.4, 44, 4.2), "stone", style="nobolt")
    m.c("head", "visor", (-3.6, 39.4, -4.3), (3.6, 42, -3.8), "dark")
    m.c("head", "brow", (-5, 41.6, -5.4), (5, 43.2, -3.6), "copper")
    for s in (1, -1):
        mx(m, s, "head", "cheek", 3.2, 4.8, 35.6, 41.8, -5.1, -3.6, "stone2", style="nobolt")
        mx(m, s, "head", "cheekframe", 1.8, 3.2, 35.8, 39.8, -5.3, -3.8, "copper")
        mx(m, s, "head", "eye", .8, 3.1, 40, 41.5, -4.8, -4.2, "cyan")
        mx(m, s, "head", "hinge", 4.2, 5.6, 38.6, 42, -1.8, 1.8, "stone2")
        mx(m, s, "head", "helmridge", 2.2, 4.4, 43.6, 45.2, -3.8, 4, "stone2")
    m.c("head", "jaw", (-1.8, 35.6, -4.6), (1.8, 39.4, -3.6), "stone2", deco={"north": mouth_deco}, style="nobolt")
    m.c("head", "crest", (-1.1, 41.4, -5.8), (1.1, 46.4, 4.6), "copper")
    m.c("head", "dome", (-2.4, 43.6, -3), (2.4, 45.6, 3.2), "stone")
    m.c("head", "nape", (-3.6, 36.4, 4), (3.6, 42.6, 5.4), "stone2", style="bolt")
    return m


if __name__ == "__main__":
    for role in (sys.argv[1:] or ["r0", "r1", "r5"]):
        write({"r0": build_r0, "r1": build_r1, "r5": build_r5}[role](), role)
