#!/usr/bin/env python3
"""Gera modelos, texturas, animações e entidades (RP+BP) dos mobs do Arquipélago Celeste.
Rodar: /usr/bin/python3 addon/scripts/art_mobs.py   (idempotente, seed fixa).
Escreve SOMENTE em addon/RP/{models,textures,animations,animation_controllers,entity,render_controllers}/...,
addon/BP/{entities,loot_tables}/... e addon/art_previews/...
"""
import json, math, random
from pathlib import Path
from PIL import Image

import os
ROOT = Path(os.environ["FENDAS_ADDON_ROOT"]) if os.environ.get("FENDAS_ADDON_ROOT") else Path(__file__).resolve().parent.parent
RP, BP = ROOT / "RP", ROOT / "BP"
PREV = ROOT / "art_previews"

import sys as _sys
_sys.path.insert(0, str(Path(__file__).resolve().parent))
import anim_lib  # noqa: E402 -- bb_manifest() (ver build_zefira)

# ---------------------------------------------------------------- IO ----
def w(path: Path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

def wpng(path: Path, img: Image.Image):
    path.parent.mkdir(parents=True, exist_ok=True)
    img.save(path)

# ----------------------------------------------------- cor / sombra ----
def clamp(v):
    return max(0, min(255, int(round(v))))

def shade(c, f):
    a = c[3] if len(c) > 3 else 255
    return (clamp(c[0] * f), clamp(c[1] * f), clamp(c[2] * f), a)

def with_alpha(c, a):
    return (c[0], c[1], c[2], a)

def lerp(c1, c2, t):
    a1 = c1[3] if len(c1) > 3 else 255
    a2 = c2[3] if len(c2) > 3 else 255
    return (clamp(c1[0] + (c2[0] - c1[0]) * t), clamp(c1[1] + (c2[1] - c1[1]) * t),
            clamp(c1[2] + (c2[2] - c1[2]) * t), clamp(a1 + (a2 - a1) * t))

def noise(rng, amt=0.08):
    return 1 + rng.uniform(-amt, amt)

# ------------------------------------------------- pintores de face ----
def solid(rng, color, amt=0.06):
    def f(x, y, w_, h_):
        return shade(color, noise(rng, amt))
    return f

def vgrad(rng, top, bottom, amt=0.05):
    def f(x, y, w_, h_):
        t = y / max(1, h_ - 1)
        return shade(lerp(top, bottom, t), noise(rng, amt))
    return f

def hgrad(rng, left, right, amt=0.05):
    def f(x, y, w_, h_):
        t = x / max(1, w_ - 1)
        return shade(lerp(left, right, t), noise(rng, amt))
    return f

def outlined(fn, outline_color, edge=1, sides="tblr"):
    def f(x, y, w_, h_):
        if ("t" in sides and y < edge) or ("b" in sides and y >= h_ - edge) or \
           ("l" in sides and x < edge) or ("r" in sides and x >= w_ - edge):
            return outline_color
        return fn(x, y, w_, h_)
    return f

def speckle(rng, base, spot, density=0.12, amt=0.07):
    def f(x, y, w_, h_):
        if rng.random() < density:
            return spot
        return shade(base, noise(rng, amt))
    return f

def planks(rng, c1, c2, period=3, amt=0.06):
    def f(x, y, w_, h_):
        base = c1 if (y // period) % 2 == 0 else c2
        if y % period == 0:
            base = shade(base, 0.82)
        return shade(base, noise(rng, amt))
    return f

def brick(rng, mortar, stone, bw=3, bh=2, amt=0.08):
    def f(x, y, w_, h_):
        row = y // bh
        off = (bw // 2) if row % 2 else 0
        col = (x + off) % bw
        if col == 0 or y % bh == 0:
            return shade(mortar, noise(rng, 0.05))
        return shade(stone, noise(rng, amt))
    return f

def feather_rows(rng, base, tip, rows=4, amt=0.06):
    def f(x, y, w_, h_):
        t = y / max(1, h_ - 1)
        col = lerp(base, tip, t)
        band = max(1, h_ // rows)
        if y % band == 0:
            col = shade(col, 0.82)
        if abs(x - w_ / 2) < max(0.6, w_ * 0.1):
            col = shade(col, 0.86)
        return shade(col, noise(rng, amt))
    return f

def rune_strip(rng, base, glow, density=0.45, amt=0.06):
    """linha de runas cíclicas: alpha baixo no glow para brilhar (entity_emissive_alpha)."""
    def f(x, y, w_, h_):
        cy = h_ / 2
        on = abs(y - cy) < max(0.6, h_ * 0.18) and (x % 3 != 2) and rng.random() < density + 0.4
        if on:
            return with_alpha(glow, 140)
        return with_alpha(base, 0)
    return f

def eye_slit(rng, glow, w_, h_):
    def f(x, y, ww, hh):
        cy = (hh - 1) / 2  # v0.7: centro da face real (faces de 1 px ficavam apagadas)
        if abs(y - cy) < max(0.6, hh * 0.14):
            return with_alpha(glow, 150)
        return (0, 0, 0, 0)
    return f

def face_paint(rng, skin, brow, eye_white, iris, pupil, mouth, blush=None, brow_y=0.18, eye_y=0.42, mouth_y=0.74):
    """Rosto completo numa face plana (usado no cubo da cabeca): sobrancelhas,
    olhos com esclera+iris+pupila, sombra de nariz e boca. Pensado para faces
    pequenas (6-9 px) tipo Minecraft: usa proporcoes, nao pixels fixos."""
    def f(x, y, w_, h_):
        fx = x / max(1, w_ - 1)
        fy = y / max(1, h_ - 1)
        # sobrancelhas: duas barras finas acima dos olhos
        if abs(fy - brow_y) < 0.07 and (0.14 < fx < 0.40 or 0.60 < fx < 0.86):
            return shade(brow, noise(rng, 0.05))
        # olhos: esclera + iris central + pupila, dois olhos simetricos
        if abs(fy - eye_y) < 0.11:
            for cxf in (0.27, 0.73):
                if abs(fx - cxf) < 0.14:
                    if abs(fx - cxf) < 0.045 and abs(fy - eye_y) < 0.055:
                        return shade(pupil, noise(rng, 0.04))
                    if abs(fx - cxf) < 0.09:
                        return shade(iris, noise(rng, 0.05))
                    return eye_white
        # nariz: leve sombra vertical central
        if abs(fx - 0.5) < 0.05 and 0.50 < fy < 0.66:
            return shade(skin, 0.9)
        # boca: linha curva fina
        if abs(fy - mouth_y) < 0.045 and 0.36 < fx < 0.64:
            return shade(mouth, noise(rng, 0.08))
        if blush and 0.60 < fy < 0.74 and (0.08 < fx < 0.22 or 0.78 < fx < 0.92):
            return shade(blush, noise(rng, 0.1))
        return shade(skin, noise(rng, 0.05))
    return f

def moss_patch(rng, base, moss, density=0.3, amt=0.07):
    def f(x, y, w_, h_):
        if y < h_ * 0.4 and rng.random() < density:
            return shade(moss, noise(rng, amt))
        return shade(base, noise(rng, amt))
    return f

def cloth_weave(rng, c1, c2, amt=0.06):
    def f(x, y, w_, h_):
        base = c1 if (x + y) % 2 == 0 else c2
        return shade(base, noise(rng, amt))
    return f

def cloth_folds(rng, base, dark, period=3, amt=0.05):
    """dobras verticais sutis de tecido: faixas mais escuras periodicas + leve
    gradiente vertical de luz (mais claro no topo)."""
    def f(x, y, w_, h_):
        t = y / max(1, h_ - 1)
        col = lerp(base, dark, 0.25 * t)
        if x % period == 0:
            col = shade(col, 0.86)
        elif x % period == 1:
            col = shade(col, 1.06)
        return shade(col, noise(rng, amt))
    return f

def ragged_bottom(fn, w_total, h_total, jag=2):
    """corta pixels transparentes no fundo para efeito de pano rasgado."""
    def f(x, y, w_, h_):
        cut = (x * 37 + 11) % (jag + 1)
        if y >= h_ - cut:
            return (0, 0, 0, 0)
        return fn(x, y, w_, h_)
    return f

# ------------------------------------------------------------- atlas ----
class Atlas:
    """Empacotador de UV tipo 'shelf'; cresce sob demanda, recorta no final.
    Se with_glow=True, mantém uma segunda imagem (mesmo layout de UV) para a
    camada emissiva (entity_emissive_alpha) — cada cubo é definido UMA vez na
    geometria e as duas imagens compartilham a mesma região de UV."""
    def __init__(self, start=1024, with_glow=False):
        self.img = Image.new("RGBA", (start, start), (0, 0, 0, 0))
        self.glow = Image.new("RGBA", (start, start), (0, 0, 0, 0)) if with_glow else None
        self.cx = 0
        self.cy = 0
        self.shelf = 0
        self.max_x = 0
        self.max_y = 0

    def _alloc(self, fw, fh):
        if self.cx + fw > self.img.width:
            self.cx = 0
            self.cy += self.shelf
            self.shelf = 0
        u, v = self.cx, self.cy
        self.cx += fw
        self.shelf = max(self.shelf, fh)
        self.max_x = max(self.max_x, u + fw)
        self.max_y = max(self.max_y, v + fh)
        return u, v

    def _paint_box(self, img, u, v, wd, hgt, dep, faces):
        rects = {
            "up": (u + dep, v, wd, dep), "down": (u + dep + wd, v, wd, dep),
            "east": (u, v + dep, dep, hgt), "north": (u + dep, v + dep, wd, hgt),
            "west": (u + dep + wd, v + dep, dep, hgt), "south": (u + 2 * dep + wd, v + dep, wd, hgt),
        }
        for name, (x0, y0, ww, hh) in rects.items():
            fn = faces.get(name, faces.get("all"))
            if fn is None:
                continue
            for yy in range(hh):
                for xx in range(ww):
                    col = fn(xx, yy, ww, hh) if callable(fn) else fn
                    if col is None:
                        continue
                    img.putpixel((x0 + xx, y0 + yy), col)

    def add_cube(self, wd, hgt, dep, faces, glow_faces=None):
        wd, hgt, dep = max(1, int(round(wd))), max(1, int(round(hgt))), max(1, int(round(dep)))
        fw, fh = 2 * wd + 2 * dep, dep + hgt
        u, v = self._alloc(fw, fh)
        self._paint_box(self.img, u, v, wd, hgt, dep, faces)
        if self.glow is not None:
            gf = glow_faces or {"all": lambda x, y, w_, h_: (0, 0, 0, 0)}
            self._paint_box(self.glow, u, v, wd, hgt, dep, gf)
        return [u, v]

    def finish(self):
        tw = max(16, self.max_x)
        th = max(16, self.max_y)
        base = self.img.crop((0, 0, tw, th))
        glow = self.glow.crop((0, 0, tw, th)) if self.glow is not None else None
        return base, tw, th, glow

# -------------------------------------------------------- geometria ----
class Geo:
    def __init__(self, ident, vis_w, vis_h, vis_off):
        self.ident = ident
        self.vis_w, self.vis_h, self.vis_off = vis_w, vis_h, vis_off
        self.bones = []
        self.cube_count = 0

    def bone(self, name, parent=None, pivot=(0, 0, 0), rotation=None):
        b = {"name": name, "pivot": [round(v, 3) for v in pivot]}
        if parent:
            b["parent"] = parent
        if rotation:
            b["rotation"] = [round(v, 3) for v in rotation]
        b["cubes"] = []
        self.bones.append(b)
        return b

    def cube(self, bone, atlas, origin, size, faces, rotation=None, pivot=None, inflate=0, mirror=False, glow_faces=None):
        wd, hgt, dep = size
        uv = atlas.add_cube(wd, hgt, dep, faces, glow_faces=glow_faces)
        if rotation and pivot is None:
            # Bedrock: pivot da ROTACAO DO CUBO, se omitido, e (0,0,0) do bone (nao o centro do cubo!).
            # Por padrao, giramos em torno do proprio centro do cubo (comportamento esperado em quase todo caso de arte).
            pivot = (origin[0] + wd / 2, origin[1] + hgt / 2, origin[2] + dep / 2)
        c = {"origin": [round(v, 3) for v in origin], "size": [round(v, 3) for v in size], "uv": uv}
        if rotation:
            c["rotation"] = [round(v, 3) for v in rotation]
        if pivot:
            c["pivot"] = [round(v, 3) for v in pivot]
        if inflate:
            c["inflate"] = inflate
        if mirror:
            c["mirror"] = True
        bone["cubes"].append(c)
        self.cube_count += 1
        return c

    def to_json(self, tw, th):
        return {
            "format_version": "1.12.0",
            "minecraft:geometry": [{
                "description": {
                    "identifier": self.ident, "texture_width": tw, "texture_height": th,
                    "visible_bounds_width": self.vis_w, "visible_bounds_height": self.vis_h,
                    "visible_bounds_offset": list(self.vis_off),
                },
                "bones": self.bones,
            }],
        }

# --------------------------------------------------------- paletas -----
STONE = (142, 148, 156, 255)
STONE_D = (96, 101, 110, 255)
STONE_MOSS = (88, 128, 96, 255)
COPPER = (118, 168, 140, 255)
COPPER_RAW = (190, 128, 92, 255)
CYAN_GLOW = (120, 240, 255, 255)
SKY_WHITE = (236, 243, 250, 255)
STORM_BLUE = (58, 86, 132, 255)
STORM_BLUE_D = (34, 54, 92, 255)
BONE_WHITE = (218, 214, 198, 255)
BONE_GREY = (170, 165, 150, 255)
RAG_BLUE = (74, 104, 150, 255)
VOID = (18, 16, 26, 255)
BRONZE = (168, 126, 70, 255)
BRONZE_D = (120, 88, 48, 255)
GULL_GREY = (198, 205, 214, 255)
GULL_DARK = (90, 96, 108, 255)

OUTLINE = (24, 24, 30, 255)

# --------------------------------------------------- escritor comum ----
LOOT_EMPTY_PATH = "loot_tables/empty.json"

def write_loot_empty():
    w(BP / "loot_tables" / "empty.json", {"pools": []})

def write_rp(name, geo: Geo, atlas: Atlas, animations: dict, extra_anim_names: list,
             scale="1.0", spawn_egg=("#7fb0e0", "#2b4a7a")):
    img, tw, th, glow_img = atlas.finish()
    wpng(RP / "textures" / "entity" / f"{name}.png", img)
    w(RP / "models" / "entity" / f"{name}.geo.json", geo.to_json(tw, th))

    anim_ids = {}
    for short, mname in extra_anim_names:
        anim_ids[short] = f"animation.fendas.{name}.{mname}"
    w(RP / "animations" / f"{name}.animation.json", {
        "format_version": "1.8.0",
        "animations": {anim_ids[k]: v for k, v in [(k, animations[k]) for k in animations]},
    })

    textures = {"default": f"textures/entity/{name}"}
    render_controllers = ["controller.render.default"]
    materials = {"default": "entity_alphatest"}
    if glow_img is not None:
        wpng(RP / "textures" / "entity" / f"{name}_glow.png", glow_img)
        textures["glow"] = f"textures/entity/{name}_glow"
        # Vibrant Visuals/RTX: texture_set com MER derivado do canal alpha do glow
        # (onde o glow acende => emissive alto; sem metal; rugosidade media).
        mer_img = Image.new("RGB", (tw, th), (0, 0, 170))
        glow_px = glow_img.load()
        mer_px = mer_img.load()
        for yy in range(th):
            for xx in range(tw):
                _, _, _, a = glow_px[xx, yy]
                mer_px[xx, yy] = (0, a, 170)
        wpng(RP / "textures" / "entity" / f"{name}_mer.png", mer_img)
        w(RP / "textures" / "entity" / f"{name}.texture_set.json", {
            "format_version": "1.16.100",
            "minecraft:texture_set": {"color": name, "metalness_emissive_roughness": f"{name}_mer"},
        })
        w(RP / "render_controllers" / f"{name}.rc.json", {
            "format_version": "1.10.0",
            "render_controllers": {
                f"controller.render.{name}_base": {
                    "geometry": "Geometry.default", "materials": [{"*": "Material.default"}],
                    "textures": ["Texture.default"],
                },
                f"controller.render.{name}_glow": {
                    "geometry": "Geometry.default", "materials": [{"*": "Material.glow"}],
                    "textures": ["Texture.glow"],
                },
            },
        })
        materials = {"default": "entity_alphatest", "glow": "entity_emissive_alpha"}
        render_controllers = [f"controller.render.{name}_base", f"controller.render.{name}_glow"]

    w(RP / "entity" / f"{name}.entity.json", {
        "format_version": "1.10.0",
        "minecraft:client_entity": {
            "description": {
                "identifier": f"fendas:{name}",
                "materials": materials,
                "textures": textures,
                "geometry": {"default": geo.ident},
                "animations": anim_ids,
                "scripts": {"scale": scale, "animate": list(anim_ids.keys())},
                "render_controllers": render_controllers,
                "spawn_egg": {"base_color": spawn_egg[0], "overlay_color": spawn_egg[1]},
            },
        },
    })
    return tw, th

def write_bp(name, components: dict, extra_desc: dict = None, extra_entity: dict = None):
    desc = {"identifier": f"fendas:{name}", "is_spawnable": True, "is_summonable": True, "is_experimental": False}
    if extra_desc:
        desc.update(extra_desc)
    w(BP / "entities" / f"{name}.json", {
        "format_version": "1.26.0",
        "minecraft:entity": {"description": desc, **(extra_entity or {}), "components": components},
    })

def base_targeting(radius=24, max_dist=24):
    return {
        "minecraft:behavior.nearest_attackable_target": {
            "priority": 2, "reselect_targets": True, "must_see": False, "within_radius": radius,
            "entity_types": [{"filters": {"test": "is_family", "subject": "other", "value": "player"}, "max_dist": max_dist}],
        },
        "minecraft:behavior.hurt_by_target": {"priority": 1},
    }

def render_preview(name, geo_file=None, tex_file=None, pose=None):
    import subprocess
    geo_file = geo_file or RP / "models" / "entity" / f"{name}.geo.json"
    tex_file = tex_file or RP / "textures" / "entity" / f"{name}.png"
    out = PREV / f"{name}.png"
    PREV.mkdir(parents=True, exist_ok=True)
    cmd = ["/usr/bin/python3", str(ROOT / "scripts" / "render_geo.py"), str(geo_file), str(tex_file), str(out)]
    if pose:
        cmd += ["--pose", pose]
    subprocess.run(cmd, check=True)
    return out

# limb helpers reutilizados por vários mobs -------------------------------
def build_biped_leg(geo, atlas, bone_name, parent, side, pivot, thigh_size, shin_size, foot_size,
                     thigh_fn, shin_fn, foot_fn, toe_fn=None, toes=2):
    leg = geo.bone(bone_name, parent, pivot=pivot)
    x = pivot[0]
    tw_, th_, td_ = thigh_size
    geo.cube(leg, atlas, (x - tw_ / 2, pivot[1] - th_, pivot[2] - td_ / 2), thigh_size, {"all": thigh_fn})
    sw_, sh_, sd_ = shin_size
    geo.cube(leg, atlas, (x - sw_ / 2, pivot[1] - th_ - sh_, pivot[2] - sd_ / 2), shin_size, {"all": shin_fn})
    fw_, fh_, fd_ = foot_size
    geo.cube(leg, atlas, (x - fw_ / 2, pivot[1] - th_ - sh_ - fh_, pivot[2] - fd_ / 2 - fd_ * 0.3), foot_size, {"all": foot_fn})
    if toe_fn:
        toe_w = fw_ / toes * 0.7
        for i in range(toes):
            tx = x - fw_ / 2 + (i + 0.5) * (fw_ / toes)
            geo.cube(leg, atlas, (tx - toe_w / 2, pivot[1] - th_ - sh_ - fh_ * 0.4, pivot[2] - fd_ * 1.1),
                     (toe_w, fh_ * 0.4, fd_ * 0.8), {"all": toe_fn})
    return leg

# ===================================================== 1) GAIVOTO =======
def build_gaivoto():
    rng = random.Random(101)
    H = 25.6  # 1.6 blocos
    geo = Geo("geometry.fendas.gaivoto", 3, 3, (0, 1.3, 0))
    atlas = Atlas()

    root = geo.bone("root", pivot=(0, 0, 0))
    body = geo.bone("body", "root", pivot=(0, 14, 0), rotation=(22, 0, 0))
    skin = speckle(rng, GULL_GREY, shade(GULL_GREY, 1.12), 0.1, 0.06)
    geo.cube(body, atlas, (-3.5, 11, -3), (7, 9, 6), {"all": outlined(skin, OUTLINE, 1, "tb")})
    geo.cube(body, atlas, (-3, 10, -4), (6, 3, 2), {"all": outlined(skin, OUTLINE, 1, "tb")})  # peito saliente
    geo.cube(body, atlas, (-2.5, 20, -2.5), (5, 2, 4), {"all": solid(rng, shade(GULL_GREY, 0.9))})  # corcunda
    geo.cube(body, atlas, (-3, 10, 1), (6, 2, 3), {"all": moss_patch(rng, GULL_DARK, (70, 96, 70, 255), 0.2)})

    head = geo.bone("head", "body", pivot=(0, 22, -3), rotation=(10, 0, 0))

    def head_front(x, y, w_, h_):
        if y >= h_ - 2 and 1 <= x <= 4:
            return (120, 240, 255, 255) if y == h_ - 1 and (x == 1 or x == 4) else shade(VOID, 1.4)
        return shade(GULL_GREY, noise(rng, 0.05))
    geo.cube(head, atlas, (-3, 20, -5), (6, 6, 5), {"north": head_front, "all": solid(rng, GULL_GREY)})
    geo.cube(head, atlas, (-2, 19.5, -8), (4, 2, 3), {"all": outlined(solid(rng, (235, 200, 90, 255)), OUTLINE, 1, "b")})  # bico sup
    geo.cube(head, atlas, (-1.6, 18.8, -7.2), (3.2, 1, 2.6), {"all": solid(rng, (200, 165, 70, 255))})  # bico inf
    for i, dx in enumerate((-3.6, 3.6)):
        geo.cube(head, atlas, (dx, 24, -4 + i * 0), (1, 3, 1), {"all": feather_rows(rng, GULL_GREY, GULL_DARK, 3)}, rotation=(0, 0, -20 if dx < 0 else 20))
    geo.cube(head, atlas, (-0.5, 25.6, -4.5), (1, 2, 2), {"all": feather_rows(rng, GULL_GREY, GULL_DARK, 2)})  # crista central

    def wing_set(side):
        sx = -1 if side == "right" else 1
        shoulder_piv = (sx * 3.5, 19, 0)
        wing = geo.bone(f"{side}Wing", "body", pivot=shoulder_piv)
        geo.cube(wing, atlas, (shoulder_piv[0] - (0 if sx > 0 else 3), 16.5, -1.5), (3, 7, 3),
                 {"all": outlined(solid(rng, shade(GULL_GREY, 0.95)), OUTLINE, 1, "tb")})
        tip = geo.bone(f"{side}WingTip", f"{side}Wing", pivot=(sx * 6, 17, 0))
        fw = 9
        ox = sx * 6 if sx > 0 else sx * 6 - fw
        geo.cube(tip, atlas, (ox, 10, -1), (fw, 7, 2), {"north": feather_rows(rng, SKY_WHITE, STORM_BLUE, 5),
                                                          "south": feather_rows(rng, SKY_WHITE, STORM_BLUE, 5),
                                                          "all": solid(rng, SKY_WHITE)})
        cov = geo.bone(f"{side}WingCov", f"{side}Wing", pivot=(sx * 2, 18, 0))
        ox2 = sx * 2 if sx > 0 else sx * 2 - 5
        geo.cube(cov, atlas, (ox2, 15, -1.5), (5, 4, 3), {"all": feather_rows(rng, GULL_GREY, GULL_DARK, 3)})
        return wing
    build_wL = wing_set("right")
    build_wR = wing_set("left")

    tail = geo.bone("tail", "body", pivot=(0, 12, 4))
    for i, ang in enumerate((-18, -6, 6, 18)):
        geo.cube(tail, atlas, (-0.5, 10.5, 4), (1, 5, 1), {"all": feather_rows(rng, GULL_DARK, GULL_GREY, 3)},
                 rotation=(55, ang, 0))

    foot_fn = solid(rng, (210, 185, 90, 255))
    toe_fn = solid(rng, (190, 160, 70, 255))
    build_biped_leg(geo, atlas, "rightLeg", "body", "r", (-2, 10, 0), (1.6, 3, 1.6), (1, 3, 1), (2, 1, 3),
                     solid(rng, shade(GULL_GREY, 0.85)), solid(rng, (210, 185, 90, 255)), foot_fn, toe_fn, 3)
    build_biped_leg(geo, atlas, "leftLeg", "body", "l", (2, 10, 0), (1.6, 3, 1.6), (1, 3, 1), (2, 1, 3),
                     solid(rng, shade(GULL_GREY, 0.85)), solid(rng, (210, 185, 90, 255)), foot_fn, toe_fn, 3)

    anims = {
        "idle": {"loop": True, "bones": {
            "root": {"position": [0, "math.sin(query.life_time * 100) * 1.4 + 1.5", 0]},
            "rightWing": {"rotation": [0, 0, "8 + math.sin(query.life_time * 300) * 22"]},
            "leftWing": {"rotation": [0, 0, "-8 - math.sin(query.life_time * 300) * 22"]},
            "tail": {"rotation": ["math.sin(query.life_time * 90) * 5", 0, 0]},
        }},
        "move": {"loop": True, "bones": {
            "rightWing": {"rotation": [0, 0, "20 + math.sin(query.modified_distance_moved * 40) * 45"]},
            "leftWing": {"rotation": [0, 0, "-20 - math.sin(query.modified_distance_moved * 40) * 45"]},
            "body": {"rotation": ["22 + query.modified_move_speed * 10", 0, 0]},
        }},
        "look": {"loop": True, "bones": {"head": {"rotation": ["10 + query.target_x_rotation", "query.target_y_rotation", 0]}}},
        "attack": {"loop": True, "bones": {
            "body": {"rotation": ["22 - math.sin(variable.attack_time * 180) * 35", 0, 0]},
            "head": {"rotation": ["10 - math.sin(variable.attack_time * 180) * 20", 0, 0]},
        }},
    }
    write_rp("gaivoto", geo, atlas, anims, [("idle", "idle"), ("move", "move"), ("look", "look"), ("attack", "attack")],
             scale="1.0", spawn_egg=("#c7ced8", "#5a6678"))

    comps = {
        **base_targeting(28, 28),
        "minecraft:attack": {"damage": 4},
        "minecraft:behavior.circle_around_anchor": {"priority": 3, "goal_radius": 1, "height_offset_range": {"min": -2, "max": 3}, "height_above_target_range": {"min": 6, "max": 14}},
        "minecraft:behavior.swoop_attack": {"priority": 2},
        "minecraft:breathable": {"breathes_air": True, "total_supply": 15},
        "minecraft:collision_box": {"width": 0.7, "height": 1.6},
        "minecraft:movement": {"value": 0.5},
        "minecraft:movement.glide": {"start_speed": 0.1, "speed_when_turning": 0.2},
        "minecraft:health": {"value": 20, "max": 20},
        "minecraft:nameable": {},
        "minecraft:physics": {"has_gravity": False},
        "minecraft:pushable": {"is_pushable": True, "is_pushable_by_piston": True},
        "minecraft:follow_range": {"value": 40, "max": 40},
        "minecraft:persistent": {},
        "minecraft:loot": {"table": LOOT_EMPTY_PATH},
        "minecraft:type_family": {"family": ["monster", "gaivoto"]},
    }
    write_bp("gaivoto", comps)
    print(f"gaivoto: {geo.cube_count} cubos")
    return geo.cube_count


# ===================================================== 2) BRISANTE ======
def build_brisante():
    rng = random.Random(202)
    geo = Geo("geometry.fendas.brisante", 4, 4, (0, 1.8, 0))
    atlas = Atlas(with_glow=True)

    root = geo.bone("root", pivot=(0, 0, 0))
    core = geo.bone("core", "root", pivot=(0, 22, 0))
    crystal_fn = vgrad(rng, (170, 230, 245, 230), (80, 170, 220, 230), 0.05)
    geo.cube(core, atlas, (-2.5, 19.5, -2.5), (5, 5, 5), {"all": crystal_fn}, rotation=(45, 45, 0),
             glow_faces={"all": lambda x, y, w_, h_: with_alpha((120, 220, 255), 90 if (x + y) % 3 else 170)})
    geo.cube(core, atlas, (-1.5, 20.5, -1.5), (3, 3, 3), {"all": solid(rng, (210, 245, 255, 210))}, rotation=(20, 20, 20),
             glow_faces={"all": lambda x, y, w_, h_: with_alpha((230, 250, 255), 200)})

    transparent = lambda x, y, w_, h_: (0, 0, 0, 0)
    geo.cube(core, atlas, (-2, 21.5, -3.2), (4, 1.4, 1), {"all": transparent},
             glow_faces={"north": eye_slit(rng, CYAN_GLOW, 4, 1.4), "all": transparent})

    stone_fn = speckle(rng, SKY_WHITE, shade(SKY_WHITE, 0.85), 0.12, 0.05)
    ribbon_fn = vgrad(rng, (210, 230, 245, 170), (150, 190, 225, 60), 0.05)

    def ring(idx, radius, n, tilt, speed_phase):
        ring_b = geo.bone(f"ring{idx}", "core", pivot=(0, 22, 0), rotation=(tilt, 0, 0))
        for i in range(n):
            ang = 360 / n * i
            rad = math.radians(ang)
            px, pz = radius * math.cos(rad), radius * math.sin(rad)
            shard = geo.bone(f"ring{idx}_shard{i}", f"ring{idx}", pivot=(px, 22, pz), rotation=(0, -ang, 0))
            geo.cube(shard, atlas, (px - 0.6, 21, pz - 2.2), (1.2, 2.5, 4.4), {"all": stone_fn}, rotation=(0, 0, 20))
        return ring_b
    ring(1, 5.5, 5, 8, 0)
    ring(2, 7.2, 5, -10, 120)
    ring(3, 4.2, 4, 18, 240)

    trail = geo.bone("trail", "root", pivot=(0, 18, 0))
    for i in range(6):
        y = 18 - i * 2.4
        s = max(0.6, 2.6 - i * 0.35)
        a = max(40, 200 - i * 28)
        geo.cube(trail, atlas, (-s / 2, y - s, -s / 2), (s, s, s), {"all": vgrad(rng, with_alpha(SKY_WHITE, a), with_alpha(STORM_BLUE, a), 0.08)})

    anims = {
        "idle": {"loop": True, "bones": {
            "root": {"position": [0, "math.sin(query.life_time * 110) * 1.6 + 2", 0]},
            "core": {"rotation": [0, "query.life_time * 40", 0]},
        }},
        "move": {"loop": True, "bones": {
            "trail": {"rotation": [0, "query.modified_move_speed * 60", 0]},
            "root": {"rotation": [0, 0, "math.sin(query.modified_distance_moved * 30) * 6"]},
        }},
        "spin": {"loop": True, "bones": {
            "ring1": {"rotation": [0, "query.life_time * -70", 0]},
            "ring2": {"rotation": [0, "query.life_time * 55", 0]},
            "ring3": {"rotation": [0, "query.life_time * -95", 0]},
        }},
        "look": {"loop": True, "bones": {"core": {"rotation": ["query.target_x_rotation * 0.4", "query.target_y_rotation * 0.4 + query.life_time * 40", 0]}}},
        "attack": {"loop": True, "bones": {
            "core": {"position": [0, "math.sin(variable.attack_time * 180) * 2", 0]},
        }},
    }
    # v0.11: se art/blockbench/brisante.bbmodel + manifest existirem, Blockbench e'
    # dono de geo/textura/idle/move/spin (ver anim_lib.bb_manifest / art/blockbench/
    # README.md, mesmo padrao do build_zefira()) -- "look"/"attack" dependem de
    # query.target_x/y_rotation e variable.attack_time (avaliados pelo motor a
    # cada frame), entao continuam escritos a mao, num arquivo separado
    # (brisante_procedural.animation.json) pra nao colidir com o que bb_import.py
    # escreve em brisante.animation.json (convencao de arquivos disjuntos).
    bb = anim_lib.bb_manifest("brisante")
    if bb is not None:
        bb_anim_ids = {short: f"animation.fendas.brisante.{short}" for short in bb["animations"]}
        geo_ident = bb.get("geometry_identifier", geo.ident)
        tex = bb.get("textures", {"color": "brisante"})
        has_glow = bool(tex.get("glow"))

        w(RP / "animations" / "brisante_procedural.animation.json", {
            "format_version": "1.8.0",
            "animations": {
                "animation.fendas.brisante.look": anims["look"],
                "animation.fendas.brisante.attack": anims["attack"],
            },
        })

        all_anim_ids = dict(bb_anim_ids)
        all_anim_ids["look"] = "animation.fendas.brisante.look"
        all_anim_ids["attack"] = "animation.fendas.brisante.attack"
        animate_list = ["idle", "move", "spin", "look", "attack"]  # EXATAMENTE como antes

        textures = {"default": f"textures/entity/{tex.get('color', 'brisante')}"}
        render_controllers = ["controller.render.default"]
        materials = {"default": "entity_alphatest"}
        if has_glow:
            textures["glow"] = f"textures/entity/{tex['glow']}"
            render_controllers = ["controller.render.brisante_base", "controller.render.brisante_glow"]
            materials = {"default": "entity_alphatest", "glow": "entity_emissive_alpha"}
            w(RP / "render_controllers" / "brisante.rc.json", {
                "format_version": "1.10.0",
                "render_controllers": {
                    "controller.render.brisante_base": {
                        "geometry": "Geometry.default", "materials": [{"*": "Material.default"}],
                        "textures": ["Texture.default"],
                    },
                    "controller.render.brisante_glow": {
                        "geometry": "Geometry.default", "materials": [{"*": "Material.glow"}],
                        "textures": ["Texture.glow"],
                    },
                },
            })

        w(RP / "entity" / "brisante.entity.json", {
            "format_version": "1.10.0",
            "minecraft:client_entity": {
                "description": {
                    "identifier": "fendas:brisante",
                    "materials": materials,
                    "textures": textures,
                    "geometry": {"default": geo_ident},
                    "animations": all_anim_ids,
                    "scripts": {"scale": "1.0", "animate": animate_list},
                    "render_controllers": render_controllers,
                    "spawn_egg": {"base_color": "#bfe9f5", "overlay_color": "#3a6690"},
                },
            },
        })
        print(f"brisante: {geo.cube_count} cubos (Blockbench e' dono de geo/textura/idle/move/spin; so RP)")
    else:
        write_rp("brisante", geo, atlas, anims, [("idle", "idle"), ("move", "move"), ("spin", "spin"), ("look", "look"), ("attack", "attack")],
                 scale="1.0", spawn_egg=("#bfe9f5", "#3a6690"))

    comps = {
        **base_targeting(26, 26),
        "minecraft:attack": {"damage": 5},
        "minecraft:behavior.float": {"priority": 0},
        "minecraft:behavior.ranged_attack": {"priority": 2, "attack_interval_min": 2, "attack_interval_max": 4, "attack_radius": 16, "charge_shoot_trigger": 1.0, "set_persistent": True},
        "minecraft:behavior.random_look_around": {"priority": 6},
        "minecraft:behavior.random_stroll": {"priority": 5, "speed_multiplier": 1.0},
        "minecraft:can_climb": {},
        "minecraft:can_fly": {},
        "minecraft:damage_sensor": {"triggers": [{"cause": "fall", "deals_damage": "no"}]},  # quem voa não se fere ao pousar
        "minecraft:collision_box": {"width": 0.7, "height": 1.8},
        "minecraft:jump.static": {},
        "minecraft:movement": {"value": 0.24},
        "minecraft:movement.basic": {},
        "minecraft:navigation.walk": {"can_path_over_water": True, "is_amphibious": True},
        "minecraft:nameable": {},
        "minecraft:physics": {},
        "minecraft:pushable": {"is_pushable": True, "is_pushable_by_piston": True},
        "minecraft:shooter": {"def": "minecraft:arrow"},
        "minecraft:health": {"value": 24, "max": 24},
        "minecraft:follow_range": {"value": 40, "max": 40},
        "minecraft:persistent": {},
        "minecraft:loot": {"table": LOOT_EMPTY_PATH},
        "minecraft:type_family": {"family": ["monster", "brisante"]},
    }
    write_bp("brisante", comps)
    print(f"brisante: {geo.cube_count} cubos")
    return geo.cube_count


# =================================================== 3) SENTINELA =======
def build_sentinela():
    rng = random.Random(303)
    geo = Geo("geometry.fendas.sentinela", 5, 5, (0, 2.3, 0))
    atlas = Atlas(with_glow=True)
    transparent = lambda x, y, w_, h_: (0, 0, 0, 0)

    stone = speckle(rng, STONE, STONE_D, 0.14, 0.06)
    stone_moss = moss_patch(rng, STONE, STONE_MOSS, 0.28, 0.06)
    copper = speckle(rng, COPPER, COPPER_RAW, 0.2, 0.06)

    root = geo.bone("root", pivot=(0, 0, 0))
    body = geo.bone("body", "root", pivot=(0, 24, 0))
    geo.cube(body, atlas, (-6, 20, -4), (12, 12, 8), {"all": outlined(stone, OUTLINE, 1, "tb")})
    geo.cube(body, atlas, (-6.3, 23, -4.3), (12.6, 3, 8.6), {"all": copper})  # faixa de cobre no peito
    geo.cube(body, atlas, (-6.2, 20, -4.2), (12.4, 11.8, 0.3), {"all": transparent},
              glow_faces={"north": rune_strip(rng, STONE, CYAN_GLOW, 0.5), "all": transparent})  # runas no peito (face frontal, north)
    geo.cube(body, atlas, (-5, 31, -3), (10, 2, 7), {"all": stone_moss})  # ombros com musgo

    head = geo.bone("head", "body", pivot=(0, 33, -2), rotation=(0, 0, 0))
    geo.cube(head, atlas, (-3.5, 33, -5.5), (7, 7, 6), {"all": outlined(stone, OUTLINE, 1, "tb")})
    geo.cube(head, atlas, (-3.7, 33, -5.7), (7.4, 1.6, 0.4), {"all": transparent},
              glow_faces={"north": eye_slit(rng, CYAN_GLOW, 7.4, 1.6), "all": transparent}, pivot=(0, 36, -5.5))
    geo.cube(head, atlas, (-2, 39.5, -4.5), (4, 1.5, 5), {"all": stone_moss})  # musgo na cabeça

    def arm(side):
        sx = -1 if side == "right" else 1
        shoulder = geo.bone(f"{side}Shoulder", "body", pivot=(sx * 6.3, 31, 0))
        geo.cube(shoulder, atlas, (sx * 6.3 - (0 if sx > 0 else 4), 27, -3), (4, 4, 6), {"all": copper})
        arm_b = geo.bone(f"{side}Arm", f"{side}Shoulder", pivot=(sx * 8, 27, 0))
        geo.cube(arm_b, atlas, (sx * 8 - (0 if sx > 0 else 5), 16, -3.5), (5, 11, 7), {"all": stone})
        geo.cube(arm_b, atlas, (sx * 8 - (0 if sx > 0 else 5.4), 20, -3.7), (5.4, 2, 7.4), {"all": copper})
        fist = geo.bone(f"{side}Fist", f"{side}Arm", pivot=(sx * 8, 14, 0))
        geo.cube(fist, atlas, (sx * 8 - (0 if sx > 0 else 6), 9, -4), (6, 7, 8), {"all": outlined(stone, OUTLINE, 1, "tb")})
        geo.cube(fist, atlas, (sx * 8 - (0 if sx > 0 else 5.6), 9, -3.6), (5.6, 1.6, 7.2), {"all": copper})
    arm("right")
    arm("left")

    def leg(side):
        sx = -1 if side == "right" else 1
        piv = (sx * 3.2, 20, 0)
        leg_b = geo.bone(f"{side}Leg", "body", pivot=piv)
        geo.cube(leg_b, atlas, (piv[0] - 2.5, 10, -3), (5, 10, 6), {"all": stone})
        geo.cube(leg_b, atlas, (piv[0] - 2.7, 11.5, -3.2), (5.4, 1.6, 6.4), {"all": copper})
        foot = geo.bone(f"{side}Foot", f"{side}Leg", pivot=(sx * 3.2, 10, 0))
        geo.cube(foot, atlas, (piv[0] - 3, 7, -4), (6, 3, 8), {"all": outlined(stone, OUTLINE, 1, "tb")})
    leg("right")
    leg("left")

    anims = {
        "idle": {"loop": True, "bones": {
            "body": {"rotation": ["math.sin(query.life_time * 40) * 1.2", 0, 0]},
        }},
        "move": {"loop": True, "bones": {
            "rightLeg": {"rotation": ["math.sin(query.modified_distance_moved * 18) * 22", 0, 0]},
            "leftLeg": {"rotation": ["-math.sin(query.modified_distance_moved * 18) * 22", 0, 0]},
            "rightArm": {"rotation": ["-math.sin(query.modified_distance_moved * 18) * 14", 0, 0]},
            "leftArm": {"rotation": ["math.sin(query.modified_distance_moved * 18) * 14", 0, 0]},
        }},
        "look": {"loop": True, "bones": {"head": {"rotation": ["query.target_x_rotation", "query.target_y_rotation", 0]}}},
        "attack": {"loop": True, "bones": {
            "rightArm": {"rotation": ["-140 * math.sin(variable.attack_time * 180)", 0, 0]},
            "leftArm": {"rotation": ["-140 * math.sin(variable.attack_time * 180)", 0, 0]},
            "body": {"rotation": ["10 * math.sin(variable.attack_time * 180)", 0, 0]},
        }},
    }
    write_rp("sentinela", geo, atlas, anims, [("idle", "idle"), ("move", "move"), ("look", "look"), ("attack", "attack")],
             scale="1.0", spawn_egg=("#9aa2ac", "#5c7a63"))

    comps = {
        **base_targeting(20, 20),
        "minecraft:attack": {"damage": 9},
        "minecraft:annotation.break_door": {},
        "minecraft:behavior.look_at_player": {"priority": 7, "look_distance": 10},
        "minecraft:behavior.melee_attack": {"priority": 3, "speed_multiplier": 1.0, "track_target": True},
        "minecraft:behavior.random_look_around": {"priority": 8},
        "minecraft:behavior.random_stroll": {"priority": 9, "speed_multiplier": 0.6},
        "minecraft:breathable": {"breathes_air": True, "total_supply": 15},
        "minecraft:can_climb": {},
        "minecraft:collision_box": {"width": 1.4, "height": 2.7},
        "minecraft:jump.static": {},
        "minecraft:knockback_resistance": {"value": 0.9},
        "minecraft:movement": {"value": 0.18},
        "minecraft:movement.basic": {},
        "minecraft:navigation.walk": {"can_path_over_water": True, "avoid_water": True},
        "minecraft:nameable": {},
        "minecraft:physics": {},
        "minecraft:pushable": {"is_pushable": False, "is_pushable_by_piston": True},
        "minecraft:health": {"value": 40, "max": 40},
        "minecraft:follow_range": {"value": 32, "max": 32},
        "minecraft:persistent": {},
        "minecraft:loot": {"table": LOOT_EMPTY_PATH},
        "minecraft:type_family": {"family": ["monster", "sentinela"]},
    }
    write_bp("sentinela", comps)
    print(f"sentinela: {geo.cube_count} cubos")
    return geo.cube_count


# ================================================== 4) ANDARILHO =========
def build_andarilho():
    rng = random.Random(404)
    geo = Geo("geometry.fendas.andarilho", 3, 3, (0, 1.6, 0))
    atlas = Atlas(with_glow=True)
    transparent = lambda x, y, w_, h_: (0, 0, 0, 0)

    plate = speckle(rng, (150, 155, 160, 255), (110, 114, 120, 255), 0.14, 0.06)
    plate_crack = speckle(rng, (150, 155, 160, 255), VOID, 0.1, 0.06)
    cloth = cloth_weave(rng, RAG_BLUE, shade(RAG_BLUE, 0.8))

    root = geo.bone("root", pivot=(0, 0, 0))
    body = geo.bone("body", "root", pivot=(0, 12, 0))
    geo.cube(body, atlas, (-4, 12, -2.5), (8, 10, 5), {"north": plate_crack, "all": outlined(plate, OUTLINE, 1, "tb")})
    geo.cube(body, atlas, (-3, 14, -3), (6, 4, 1), {"north": solid(rng, VOID, 0.1), "all": transparent})  # vazio sob a rachadura
    geo.cube(body, atlas, (-4.3, 20.5, -2.8), (8.6, 1.5, 5.6), {"all": speckle(rng, (90, 95, 102, 255), (60, 63, 70, 255), 0.2)})  # ombreira quebrada
    geo.cube(body, atlas, (-2.5, 10, -2), (5, 2.5, 4), {"all": solid(rng, (90, 72, 40, 255))})  # cinto

    head = geo.bone("head", "body", pivot=(0, 23, 0), rotation=(0, 0, 0))
    geo.cube(head, atlas, (-3, 23, -3), (6, 6, 6), {"all": outlined(plate, OUTLINE, 1, "tb")})
    geo.cube(head, atlas, (-3.2, 25.3, -3.2), (6.4, 1, 0.3), {"all": transparent},
             glow_faces={"north": eye_slit(rng, CYAN_GLOW, 6.4, 1), "all": transparent}, pivot=(0, 25.8, -3))
    geo.cube(head, atlas, (-0.6, 29, -3.6), (1.2, 2, 1.2), {"all": solid(rng, (120, 125, 132, 255))})  # crista do elmo

    capes = []
    piv = (0, 20, 2.5)
    cape1 = geo.bone("cape1", "body", pivot=piv)
    geo.cube(cape1, atlas, (-4, 12, 2.5), (8, 8, 1), {"all": outlined(ragged_bottom(cloth, 8, 10, 2), OUTLINE, 1, "t")})
    cape2 = geo.bone("cape2", "cape1", pivot=(0, 12, 3.5))
    geo.cube(cape2, atlas, (-4, 6, 3.5), (8, 7, 1), {"all": ragged_bottom(cloth, 8, 7, 3)})

    def arm(side, holds_sword):
        sx = -1 if side == "right" else 1
        shoulder_piv = (sx * 5, 21, 0)
        arm_b = geo.bone(f"{side}Arm", "body", pivot=shoulder_piv)
        geo.cube(arm_b, atlas, (sx * 5 - (0 if sx > 0 else 3), 13, -1.5), (3, 9, 3), {"all": outlined(plate, OUTLINE, 1, "tb")})
        geo.cube(arm_b, atlas, (sx * 5 - (0 if sx > 0 else 3.3), 12.5, -1.8), (3.3, 1.5, 3.6), {"all": speckle(rng, (90, 95, 102, 255), VOID, 0.15)})  # gauntlet
        if holds_sword:
            sword = geo.bone("sword", f"{side}Arm", pivot=(sx * 5, 12, 0))
            geo.cube(sword, atlas, (sx * 5 - 0.5, 4, -0.5), (1, 10, 1), {"all": speckle(rng, (205, 210, 215, 255), (150, 155, 160, 255), 0.2)})
            geo.cube(sword, atlas, (sx * 5 - 1.6, 10.5, -1), (3.2, 1, 2), {"all": solid(rng, (120, 100, 70, 255))})  # guarda
            geo.cube(sword, atlas, (sx * 5 - 0.6, 2, -0.6), (1.2, 2.2, 1.2), {"all": solid(rng, (90, 75, 50, 255))})  # cabo
            geo.cube(sword, atlas, (sx * 5 - 0.6, 7, -0.5), (1.2, 0.6, 1), {"all": solid(rng, VOID)})  # entalhe/nó
        return arm_b
    arm("right", True)
    arm("left", False)

    build_biped_leg(geo, atlas, "rightLeg", "body", "r", (-1.6, 12, 0), (2.4, 5, 2.6), (2.2, 4, 2.4), (2.6, 1.4, 4.4),
                     solid(rng, (80, 84, 92, 255)), speckle(rng, (90, 95, 102, 255), (60, 64, 70, 255), 0.15), solid(rng, (50, 50, 56, 255)))
    build_biped_leg(geo, atlas, "leftLeg", "body", "l", (1.6, 12, 0), (2.4, 5, 2.6), (2.2, 4, 2.4), (2.6, 1.4, 4.4),
                     solid(rng, (80, 84, 92, 255)), speckle(rng, (90, 95, 102, 255), (60, 64, 70, 255), 0.15), solid(rng, (50, 50, 56, 255)))

    anims = {
        "idle": {"loop": True, "bones": {
            "body": {"rotation": ["math.sin(query.life_time * 35) * 1.5", 0, 0]},
            "cape1": {"rotation": ["4 + math.sin(query.life_time * 55) * 6", 0, "math.sin(query.life_time * 40) * 3"]},
            "cape2": {"rotation": ["6 + math.sin(query.life_time * 55 + 40) * 8", 0, 0]},
        }},
        "move": {"loop": True, "bones": {
            "rightLeg": {"rotation": ["math.sin(query.modified_distance_moved * 20) * 28", 0, 0]},
            "leftLeg": {"rotation": ["-math.sin(query.modified_distance_moved * 20) * 28", 0, 0]},
            "cape1": {"rotation": ["10 + query.modified_move_speed * 25", 0, 0]},
        }},
        "look": {"loop": True, "bones": {"head": {"rotation": ["query.target_x_rotation", "query.target_y_rotation", 0]}}},
        "attack": {"loop": True, "bones": {
            "rightArm": {"rotation": ["-100 * math.sin(variable.attack_time * 180)", 0, "20 * math.sin(variable.attack_time * 180)"]},
            "body": {"rotation": [0, "15 * math.sin(variable.attack_time * 180)", 0]},
        }},
    }
    write_rp("andarilho", geo, atlas, anims, [("idle", "idle"), ("move", "move"), ("look", "look"), ("attack", "attack")],
             scale="1.0", spawn_egg=("#9aa0a8", "#3f5a86"))

    comps = {
        **base_targeting(24, 24),
        "minecraft:attack": {"damage": 7},
        "minecraft:behavior.float": {"priority": 0},
        "minecraft:behavior.look_at_player": {"priority": 7, "look_distance": 10},
        "minecraft:behavior.melee_attack": {"priority": 3, "track_target": True},
        "minecraft:behavior.random_stroll": {"priority": 8, "speed_multiplier": 1.0},
        "minecraft:breathable": {"breathes_air": True, "total_supply": 15},
        "minecraft:collision_box": {"width": 0.7, "height": 2.0},
        "minecraft:jump.static": {},
        "minecraft:movement": {"value": 0.3},
        "minecraft:movement.basic": {},
        "minecraft:navigation.walk": {"can_path_over_water": True},
        "minecraft:nameable": {},
        "minecraft:physics": {},
        "minecraft:pushable": {"is_pushable": True, "is_pushable_by_piston": True},
        "minecraft:health": {"value": 30, "max": 30},
        "minecraft:follow_range": {"value": 36, "max": 36},
        "minecraft:persistent": {},
        "minecraft:loot": {"table": LOOT_EMPTY_PATH},
        "minecraft:type_family": {"family": ["monster", "andarilho"]},
    }
    write_bp("andarilho", comps)
    print(f"andarilho: {geo.cube_count} cubos")
    return geo.cube_count


# ============================================ 5) ARQUEIRO PARTIDO =======
def build_arqueiro():
    rng = random.Random(505)
    geo = Geo("geometry.fendas.arqueiro_partido", 3, 3, (0, 1.6, 0))
    atlas = Atlas()

    bone_fn = speckle(rng, BONE_WHITE, BONE_GREY, 0.14, 0.06)
    hood_fn = cloth_weave(rng, (70, 90, 110, 255), (54, 72, 90, 255))

    root = geo.bone("root", pivot=(0, 0, 0))
    body = geo.bone("body", "root", pivot=(0, 12, 0))
    geo.cube(body, atlas, (-2.5, 12, -1.8), (5, 9, 3.6), {"all": bone_fn})  # caixa toracica
    for i, y in enumerate((14, 16.5, 19)):
        geo.cube(body, atlas, (-2.7, y, -2), (5.4, 1, 4), {"all": solid(rng, shade(BONE_WHITE, 0.9))})  # costelas
    geo.cube(body, atlas, (-0.7, 12, -1.6), (1.4, 9, 1.2), {"all": solid(rng, shade(BONE_GREY, 0.8))})  # espinha

    head = geo.bone("head", "body", pivot=(0, 21, 0), rotation=(0, 0, 0))
    geo.cube(head, atlas, (-2.2, 21, -2.2), (4.4, 4.4, 4.4), {"all": bone_fn})
    geo.cube(head, atlas, (-1, 21.3, -2.4), (0.7, 0.7, 0.3), {"all": solid(rng, (20, 20, 24, 255))})
    geo.cube(head, atlas, (0.3, 21.3, -2.4), (0.7, 0.7, 0.3), {"all": solid(rng, (20, 20, 24, 255))})
    geo.cube(head, atlas, (-2.6, 21.5, -2.6), (5.2, 4, 5.2), {"all": ragged_bottom(hood_fn, 5.2, 4, 2)}, inflate=0.3)
    geo.cube(head, atlas, (-3, 19, -2), (6, 2, 2), {"all": ragged_bottom(hood_fn, 6, 2, 2)})  # cachecol

    def arm(side, holds_bow):
        sx = -1 if side == "right" else 1
        shoulder_piv = (sx * 3, 20, 0)
        arm_b = geo.bone(f"{side}Arm", "body", pivot=shoulder_piv)
        geo.cube(arm_b, atlas, (sx * 3 - (0 if sx > 0 else 1.4), 14, -1), (1.4, 7, 2), {"all": bone_fn})
        geo.cube(arm_b, atlas, (sx * 3 - (0 if sx > 0 else 1.2), 13, -0.8), (1.2, 2, 1.6), {"all": solid(rng, shade(BONE_WHITE, 0.95))})  # mao
        if holds_bow:
            bow = geo.bone("bow", f"{side}Arm", pivot=(sx * 3, 13, 0))
            for i, yy in enumerate((6, 10, 14, 18, 20)):
                geo.cube(bow, atlas, (sx * 3 - 0.4, yy, -0.4), (0.8, 3, 0.8), {"all": solid(rng, shade(BONE_WHITE, 0.85))}, rotation=(0, 0, (yy - 13) * 6))
            geo.cube(bow, atlas, (sx * 3 - 0.2, 7, -0.2), (0.4, 12, 0.4), {"all": solid(rng, (235, 230, 220, 230))})  # corda
        return arm_b
    arm("right", False)
    arm("left", True)

    quiver = geo.bone("quiver", "body", pivot=(2.4, 18, 1.5))
    geo.cube(quiver, atlas, (1.4, 13, 1.5), (2, 6, 2), {"all": solid(rng, (120, 90, 55, 255))})
    for i, dx in enumerate((-0.4, 0.3, 1.0)):
        geo.cube(quiver, atlas, (1.8 + dx, 18, 1.8), (0.5, 4, 0.5), {"all": feather_rows(rng, (200, 60, 60, 255), (230, 200, 90, 255), 2)},
                 rotation=(20, 0, (i - 1) * 10))

    build_biped_leg(geo, atlas, "rightLeg", "body", "r", (-1.2, 12, 0), (1.6, 5, 2), (1.3, 4, 1.6), (1.8, 1.2, 3),
                     bone_fn, solid(rng, shade(BONE_WHITE, 0.9)), solid(rng, shade(BONE_GREY, 0.8)))
    build_biped_leg(geo, atlas, "leftLeg", "body", "l", (1.2, 12, 0), (1.6, 5, 2), (1.3, 4, 1.6), (1.8, 1.2, 3),
                     bone_fn, solid(rng, shade(BONE_WHITE, 0.9)), solid(rng, shade(BONE_GREY, 0.8)))

    anims = {
        "idle": {"loop": True, "bones": {
            "body": {"rotation": ["math.sin(query.life_time * 35) * 1.3", 0, 0]},
            "head": {"rotation": [0, "math.sin(query.life_time * 24) * 6", 0]},
        }},
        "move": {"loop": True, "bones": {
            "rightLeg": {"rotation": ["math.sin(query.modified_distance_moved * 22) * 26", 0, 0]},
            "leftLeg": {"rotation": ["-math.sin(query.modified_distance_moved * 22) * 26", 0, 0]},
        }},
        "look": {"loop": True, "bones": {"head": {"rotation": ["query.target_x_rotation", "query.target_y_rotation", 0]}}},
        "draw": {"loop": True, "bones": {
            "leftArm": {"rotation": [0, 0, "10 * query.is_charging"]},
            "rightArm": {"rotation": [0, "-35 * query.is_charging", "10 * query.is_charging"]},
            "bow": {"scale": [1, 1, "1 + 0.15 * query.is_charging"]},
        }},
    }
    write_rp("arqueiro_partido", geo, atlas, anims, [("idle", "idle"), ("move", "move"), ("look", "look"), ("draw", "draw")],
             scale="1.0", spawn_egg=("#d8d2c0", "#4a6278"))

    comps = {
        **base_targeting(26, 26),
        "minecraft:behavior.look_at_player": {"priority": 6, "look_distance": 10},
        "minecraft:behavior.random_look_around": {"priority": 7},
        "minecraft:behavior.random_stroll": {"priority": 8, "speed_multiplier": 1.0},
        "minecraft:behavior.ranged_attack": {"priority": 3, "attack_interval_min": 1, "attack_interval_max": 3, "attack_radius": 18, "set_persistent": True},
        "minecraft:breathable": {"breathes_air": True, "total_supply": 15},
        "minecraft:can_climb": {},
        "minecraft:collision_box": {"width": 0.6, "height": 1.95},
        "minecraft:jump.static": {},
        "minecraft:movement": {"value": 0.25},
        "minecraft:movement.basic": {},
        "minecraft:navigation.walk": {"can_path_over_water": True},
        "minecraft:nameable": {},
        "minecraft:physics": {},
        "minecraft:pushable": {"is_pushable": True, "is_pushable_by_piston": True},
        "minecraft:shooter": {"def": "minecraft:arrow"},
        "minecraft:health": {"value": 20, "max": 20},
        "minecraft:follow_range": {"value": 36, "max": 36},
        "minecraft:persistent": {},
        "minecraft:loot": {"table": LOOT_EMPTY_PATH},
        "minecraft:type_family": {"family": ["monster", "arqueiro_partido"]},
    }
    write_bp("arqueiro_partido", comps)
    print(f"arqueiro_partido: {geo.cube_count} cubos")
    return geo.cube_count


# ============================================ 6) GUARDIAO DAS RUINAS ====
def build_guardiao():
    rng = random.Random(606)
    geo = Geo("geometry.fendas.guardiao_ruinas", 6, 6, (0, 2.7, 0))
    atlas = Atlas(with_glow=True)
    transparent = lambda x, y, w_, h_: (0, 0, 0, 0)

    stone = speckle(rng, STONE, STONE_D, 0.14, 0.06)
    bronze = speckle(rng, BRONZE, BRONZE_D, 0.18, 0.06)

    root = geo.bone("root", pivot=(0, 0, 0))
    body = geo.bone("body", "root", pivot=(0, 26, 0))
    geo.cube(body, atlas, (-7, 20, -5), (14, 16, 10), {"all": outlined(stone, OUTLINE, 1, "tb")})
    geo.cube(body, atlas, (-7.3, 24, -5.3), (14.6, 4, 10.6), {"all": bronze})
    geo.cube(body, atlas, (-7.2, 20, -5.2), (14.4, 15.6, 0.3), {"all": transparent},
             glow_faces={"north": rune_strip(rng, STONE, CYAN_GLOW, 0.5), "all": transparent})
    geo.cube(body, atlas, (-5, 14, -4), (10, 6, 8), {"all": stone})  # cintura/base

    head = geo.bone("head", "body", pivot=(0, 36, -2), rotation=(0, 0, 0))
    geo.cube(head, atlas, (-4, 36, -6), (8, 8, 7), {"all": outlined(stone, OUTLINE, 1, "tb")})
    geo.cube(head, atlas, (-4.2, 36, -6.2), (8.4, 7.6, 0.3), {"all": transparent},
             glow_faces={"north": eye_slit(rng, CYAN_GLOW, 8.4, 7.6), "all": transparent}, pivot=(0, 40, -6))
    geo.cube(head, atlas, (-1, 44, -6.4), (2, 2, 2), {"all": bronze})  # crista central
    for i, dx in enumerate((-3.5, 3.5)):
        geo.cube(head, atlas, (dx, 43, -5), (1, 2.5, 1), {"all": bronze}, rotation=(0, 0, -16 if dx < 0 else 16))
    geo.cube(head, atlas, (-5, 44.5, -3), (10, 1.2, 9), {"all": bronze})  # coroa

    def arm(side, holds):
        sx = -1 if side == "right" else 1
        shoulder = geo.bone(f"{side}Shoulder", "body", pivot=(sx * 8, 34, 0))
        geo.cube(shoulder, atlas, (sx * 8 - (0 if sx > 0 else 5), 29, -4), (5, 5, 8), {"all": bronze})
        arm_b = geo.bone(f"{side}Arm", f"{side}Shoulder", pivot=(sx * 10.5, 29, 0))
        geo.cube(arm_b, atlas, (sx * 10.5 - (0 if sx > 0 else 6), 15, -4), (6, 14, 8), {"all": stone})
        geo.cube(arm_b, atlas, (sx * 10.5 - (0 if sx > 0 else 6.4), 19, -4.3), (6.4, 2.4, 8.6), {"all": bronze})
        fist = geo.bone(f"{side}Fist", f"{side}Arm", pivot=(sx * 10.5, 13, 0))
        geo.cube(fist, atlas, (sx * 10.5 - (0 if sx > 0 else 7), 7, -4.5), (7, 7, 9), {"all": outlined(stone, OUTLINE, 1, "tb")})
        if holds == "halberd":
            hb = geo.bone("halberd", f"{side}Fist", pivot=(sx * 10.5, 7, 0))
            geo.cube(hb, atlas, (sx * 10.5 - 0.8, -8, -0.8), (1.6, 35, 1.6), {"all": speckle(rng, (120, 90, 55, 255), (90, 68, 40, 255), 0.15)})
            geo.cube(hb, atlas, (sx * 10.5 - 0.9, 27, -0.9), (1.8, 1.4, 1.8), {"all": bronze})
            geo.cube(hb, atlas, (sx * 10.5 - 0.5, 27, -5.5), (1, 9, 5.2), {"all": speckle(rng, (190, 195, 200, 255), (140, 145, 150, 255), 0.2)})  # lamina do machado
            geo.cube(hb, atlas, (sx * 10.5 - 0.5, 36, -0.5), (1, 3, 1), {"all": speckle(rng, (190, 195, 200, 255), (140, 145, 150, 255), 0.2)})  # ponta
        elif holds == "shield":
            sh = geo.bone("shield", f"{side}Fist", pivot=(sx * 10.5, 7, 0))
            ox = sx * 10.5 - (1 if sx > 0 else -1) * 0  # keep centered offset handled below
            geo.cube(sh, atlas, (sx * 10.5 - (1.2 if sx > 0 else -1.2 - 2.4) + (0 if sx > 0 else 0), -2, -6), (2.4, 20, 12), {"all": bronze})
            geo.cube(sh, atlas, (sx * 10.5 - 1.6 + (0 if sx > 0 else -0.8), 4, -2), (3.2, 6, 4), {"all": transparent},
                     glow_faces={"west" if sx > 0 else "east": eye_slit(rng, CYAN_GLOW, 3.2, 6), "all": transparent})
            for cx, cy in ((-5.5, 16), (5.5, 16), (-5.5, -1), (5.5, -1)):
                geo.cube(sh, atlas, (sx * 10.5 - 1.8 + (0 if sx > 0 else -0.6), cy, cx - 2), (3.6, 1.6, 1.6), {"all": bronze})
    arm("right", "halberd")
    arm("left", "shield")

    def leg(side):
        sx = -1 if side == "right" else 1
        piv = (sx * 4, 14, 0)
        leg_b = geo.bone(f"{side}Leg", "body", pivot=piv)
        geo.cube(leg_b, atlas, (piv[0] - 3, 2, -3.5), (6, 12, 7), {"all": stone})
        geo.cube(leg_b, atlas, (piv[0] - 3.3, 4, -3.8), (6.6, 2, 7.6), {"all": bronze})
        foot = geo.bone(f"{side}Foot", f"{side}Leg", pivot=(sx * 4, 2, 0))
        geo.cube(foot, atlas, (piv[0] - 3.5, -2, -4.5), (7, 4, 9), {"all": outlined(stone, OUTLINE, 1, "tb")})
    leg("right")
    leg("left")

    anims = {
        "idle": {"loop": True, "bones": {"body": {"rotation": ["math.sin(query.life_time * 32) * 1", 0, 0]}}},
        "move": {"loop": True, "bones": {
            "rightLeg": {"rotation": ["math.sin(query.modified_distance_moved * 16) * 18", 0, 0]},
            "leftLeg": {"rotation": ["-math.sin(query.modified_distance_moved * 16) * 18", 0, 0]},
        }},
        "look": {"loop": True, "bones": {"head": {"rotation": ["query.target_x_rotation", "query.target_y_rotation", 0]}}},
        "attack": {"loop": True, "bones": {
            "rightArm": {"rotation": ["-110 * math.sin(variable.attack_time * 180)", 0, 0]},
            "body": {"rotation": ["8 * math.sin(variable.attack_time * 180)", 0, 0]},
        }},
    }
    write_rp("guardiao_ruinas", geo, atlas, anims, [("idle", "idle"), ("move", "move"), ("look", "look"), ("attack", "attack")],
             scale="1.0", spawn_egg=("#8e94a0", "#9c7a44"))

    comps = {
        **base_targeting(24, 24),
        "minecraft:attack": {"damage": 14},
        "minecraft:behavior.look_at_player": {"priority": 7, "look_distance": 12},
        "minecraft:behavior.melee_attack": {"priority": 3, "speed_multiplier": 0.9, "track_target": True},
        "minecraft:behavior.random_stroll": {"priority": 9, "speed_multiplier": 0.5},
        "minecraft:breathable": {"breathes_air": True, "total_supply": 15},
        "minecraft:collision_box": {"width": 1.6, "height": 3.2},
        "minecraft:jump.static": {},
        "minecraft:knockback_resistance": {"value": 1.0},
        "minecraft:movement": {"value": 0.2},
        "minecraft:movement.basic": {},
        "minecraft:navigation.walk": {"can_path_over_water": True, "avoid_water": True},
        "minecraft:nameable": {},
        "minecraft:physics": {},
        "minecraft:pushable": {"is_pushable": False, "is_pushable_by_piston": False},
        "minecraft:health": {"value": 60, "max": 60},
        "minecraft:follow_range": {"value": 32, "max": 32},
        "minecraft:persistent": {},
        "minecraft:loot": {"table": LOOT_EMPTY_PATH},
        "minecraft:type_family": {"family": ["monster", "guardiao"]},
    }
    write_bp("guardiao_ruinas", comps)
    print(f"guardiao_ruinas: {geo.cube_count} cubos")
    return geo.cube_count


# ======================================== 7) ZEFIRA (upgrade visual) ====
def build_zefira():
    """Mantem os nomes de bone root/body/head/rightArm/leftArm/rightWing/leftWing/robe
    (compatibilidade), adiciona cabelo, tiara, halo e nuvem. NAO escreve BP (já existe)."""
    rng = random.Random(808)
    geo = Geo("geometry.fendas.zefira", 5, 6, (0, 2.6, 0))
    atlas = Atlas(with_glow=True)
    transparent = lambda x, y, w_, h_: (0, 0, 0, 0)

    SKIN = (222, 233, 246, 255)
    HAIR = (220, 224, 235, 255)
    HAIR_D = (180, 186, 205, 255)
    ROBE = (43, 74, 122, 255)
    TRIM = (111, 168, 220, 255)
    GOLD = (242, 209, 92, 255)

    root = geo.bone("root", pivot=(0, 0, 0))
    body = geo.bone("body", "root", pivot=(0, 26, 0))
    geo.cube(body, atlas, (-4.5, 14, -2.5), (9, 13, 5), {"all": outlined(cloth_folds(rng, ROBE, shade(ROBE, 0.7), 3, 0.05), OUTLINE, 1, "tb")})
    geo.cube(body, atlas, (-4.7, 24, -2.7), (9.4, 2.4, 5.4), {"all": speckle(rng, TRIM, shade(TRIM, 0.85), 0.12, 0.05)})
    geo.cube(body, atlas, (-0.8, 14, -2.7), (1.6, 13, 0.3), {"all": solid(rng, GOLD, 0.08)})

    head = geo.bone("head", "body", pivot=(0, 27, 0))
    BROW = (150, 158, 178, 255)
    IRIS = (110, 220, 250, 255)
    PUPIL = (20, 30, 55, 255)
    LIP = (190, 120, 130, 255)
    BLUSH = (236, 160, 170, 255)
    skin_face = face_paint(rng, SKIN, BROW, (245, 248, 252, 255), IRIS, PUPIL, LIP, blush=BLUSH)
    geo.cube(head, atlas, (-3.5, 27, -3.5), (7, 7.5, 7),
             {"north": skin_face, "all": speckle(rng, SKIN, shade(SKIN, 0.92), 0.08, 0.04)},
             glow_faces={"north": lambda x, y, w_, h_: (
                 with_alpha(CYAN_GLOW, 190) if (abs(y / max(1, h_ - 1) - 0.42) < 0.09 and
                     (abs(x / max(1, w_ - 1) - 0.27) < 0.09 or abs(x / max(1, w_ - 1) - 0.73) < 0.09)) else (0, 0, 0, 0)),
                 "all": lambda x, y, w_, h_: (0, 0, 0, 0)})
    geo.cube(head, atlas, (-3.6, 32, -3.6), (7.2, 2.5, 7.2),
             {"north": vgrad(rng, HAIR, HAIR_D, 0.06), "all": speckle(rng, HAIR, HAIR_D, 0.15, 0.05)})  # franja

    tiara = geo.bone("tiara", "head", pivot=(0, 34.5, -3.5))
    geo.cube(tiara, atlas, (-3.8, 34, -3.8), (7.6, 1, 7.6), {"all": solid(rng, GOLD, 0.06)})
    for dx in (-2.5, 0, 2.5):
        geo.cube(tiara, atlas, (dx - 0.4, 34.8, -4), (0.8, 2.6, 0.8), {"all": solid(rng, GOLD, 0.08)}, rotation=(0, 0, dx * 4))

    hair1 = geo.bone("hairBack1", "head", pivot=(0, 32, 3.3))
    geo.cube(hair1, atlas, (-3.2, 25, 3.3), (6.4, 8, 2), {"north": vgrad(rng, HAIR, HAIR_D, 0.06), "south": vgrad(rng, HAIR, HAIR_D, 0.06), "all": speckle(rng, HAIR, HAIR_D, 0.1, 0.06)})
    hair2 = geo.bone("hairBack2", "hairBack1", pivot=(0, 24, 4.6))
    geo.cube(hair2, atlas, (-2.6, 16, 4), (5.2, 9, 1.6), {"north": vgrad(rng, HAIR_D, shade(HAIR_D, 0.75), 0.07), "all": speckle(rng, HAIR_D, shade(HAIR_D, 0.8), 0.12, 0.06)})
    hair3 = geo.bone("hairBack3", "hairBack2", pivot=(0, 15, 5.2))
    geo.cube(hair3, atlas, (-1.8, 8, 4.6), (3.6, 8, 1.2), {"all": ragged_bottom(vgrad(rng, HAIR_D, shade(HAIR_D, 0.65), 0.08), 3.6, 8, 3)})

    def wing(side):
        """asa ampla e em camadas (coberteiras + secundarias + primarias em leque),
        legivel de frente e de lado -- nada de placa de 1px."""
        sx = -1 if side == "right" else 1
        wing_b = geo.bone(f"{side}Wing", "body", pivot=(sx * 2.5, 24, 2), rotation=(0, 25 * sx, 6 * -sx))
        # coberteiras: placa curta e larga junto ao corpo (plano XY, fina em Z -> legivel de frente)
        cx0 = sx * 2.5 - (0 if sx > 0 else 6)
        geo.cube(wing_b, atlas, (cx0, 17, 1.5), (6, 9, 1.4), {"all": feather_rows(rng, SKY_WHITE, (176, 206, 236, 255), 3)})
        # secundarias: placa media, um pouco mais baixa e para fora
        sec = geo.bone(f"{side}WingSec", f"{side}Wing", pivot=(sx * 7.5, 18, 2.2), rotation=(0, 0, 8 * -sx))
        sx0 = sx * 7.5 - (0 if sx > 0 else 8)
        geo.cube(sec, atlas, (sx0, 9, 1.8), (8, 10, 1.3), {"all": feather_rows(rng, SKY_WHITE, STORM_BLUE, 5)})
        # primarias: leque de 4 penas compridas tipo "dedos", cada uma com angulo proprio
        tip = geo.bone(f"{side}WingTip", f"{side}WingSec", pivot=(sx * 15, 9, 2.4))
        for i in range(4):
            fx = sx * (15 + i * 0.2)
            fy = 10 - i * 1.4
            fw, fh = 3.6, 11 - i * 0.6
            ang = -14 + i * 9  # leque abrindo
            geo.cube(tip, atlas, (fx - (0 if sx > 0 else fw), fy - fh, 2 - 0.6), (fw, fh, 1.1),
                     {"all": feather_rows(rng, SKY_WHITE, STORM_BLUE_D, 4)}, rotation=(ang * 0.4, 0, ang * -sx),
                     pivot=(fx - (0 if sx > 0 else fw) + fw / 2, fy, 2))
        return wing_b
    wing("right")
    wing("left")

    def arm(side):
        sx = -1 if side == "right" else 1
        arm_b = geo.bone(f"{side}Arm", "body", pivot=(sx * 5, 24, 0))
        geo.cube(arm_b, atlas, (sx * 5 - (0 if sx > 0 else 3), 13, -2), (3, 12, 4), {"all": cloth_folds(rng, ROBE, shade(ROBE, 0.65), 2, 0.06)})
        geo.cube(arm_b, atlas, (sx * 5 - (0 if sx > 0 else 3.2), 13, -2.2), (3.2, 2, 4.4), {"all": solid(rng, GOLD, 0.07)})
        return arm_b
    arm("right")
    arm("left")

    robe = geo.bone("robe", "root", pivot=(0, 14, 0))
    geo.cube(robe, atlas, (-5, 4, -3), (10, 10, 6), {"all": cloth_folds(rng, ROBE, shade(ROBE, 0.68), 3, 0.06)})
    geo.cube(robe, atlas, (-5.3, 3, -3.3), (10.6, 2, 6.6), {"all": solid(rng, GOLD, 0.06)})  # barra dourada
    geo.cube(robe, atlas, (-3, 0, -3), (6, 4, 6), {"all": cloth_folds(rng, shade(ROBE, 0.85), shade(ROBE, 0.55), 2, 0.08)})

    cloud = geo.bone("cloudSwirl", "root", pivot=(0, -1, 0))
    for i in range(6):
        ang = 60 * i
        rad = math.radians(ang)
        px, pz = 3.4 * math.cos(rad), 3.4 * math.sin(rad)
        s = 2.4
        geo.cube(cloud, atlas, (px - s / 2, -2 - (i % 2), pz - s / 2), (s, s * 0.7, s),
                 {"all": vgrad(rng, with_alpha(SKY_WHITE, 220), with_alpha(STORM_BLUE, 120), 0.08)}, rotation=(0, -ang, 0))

    halo = geo.bone("halo", "root", pivot=(0, 38, 0))
    for i in range(10):
        ang = 36 * i
        rad = math.radians(ang)
        px, pz = 5.2 * math.cos(rad), 5.2 * math.sin(rad)
        shard = geo.bone(f"halo_s{i}", "halo", pivot=(px, 38, pz), rotation=(0, -ang, 0))
        geo.cube(shard, atlas, (px - 1.1, 37.5, pz - 0.5), (2.2, 1.2, 1), {"all": transparent},
                 glow_faces={"all": lambda x, y, w_, h_: with_alpha(CYAN_GLOW, 220)})

    anims = {
        "idle": {"loop": True, "bones": {
            "root": {"position": [0, "math.sin(query.life_time * 90) * 1.2 + 2", 0]},
            "robe": {"rotation": ["math.sin(query.life_time * 120) * 4", 0, "math.cos(query.life_time * 100) * 3"]},
            "rightWing": {"rotation": [0, "-25 - math.sin(query.life_time * 160) * 18", 0]},
            "leftWing": {"rotation": [0, "25 + math.sin(query.life_time * 160) * 18", 0]},
            "rightArm": {"rotation": ["math.sin(query.life_time * 80) * 6", 0, "10 + math.sin(query.life_time * 70) * 4"]},
            "leftArm": {"rotation": ["-math.sin(query.life_time * 80) * 6", 0, "-10 - math.sin(query.life_time * 70) * 4"]},
            "hairBack1": {"rotation": ["4 + math.sin(query.life_time * 60) * 5", 0, "math.sin(query.life_time * 45) * 4"]},
            "hairBack2": {"rotation": ["4 + math.sin(query.life_time * 60 + 30) * 6", 0, 0]},
            "hairBack3": {"rotation": ["4 + math.sin(query.life_time * 60 + 60) * 7", 0, 0]},
            "halo": {"rotation": [0, "query.life_time * 30", 0]},
            "cloudSwirl": {"rotation": [0, "query.life_time * -45", 0]},
        }},
        "move": {"loop": True, "bones": {
            "body": {"rotation": ["query.modified_move_speed * 15", 0, 0]},
            "robe": {"rotation": ["query.modified_move_speed * 25", 0, 0]},
            "cloudSwirl": {"rotation": [0, "query.life_time * -90", 0]},
        }},
        "look": {"loop": True, "bones": {"head": {"rotation": ["query.target_x_rotation", "query.target_y_rotation", 0]}}},
        "attack": {"loop": True, "bones": {
            "rightArm": {"rotation": ["-math.sin(variable.attack_time * 180) * 120", 0, 0]},
            "leftArm": {"rotation": ["-math.sin(variable.attack_time * 180) * 120", 0, 0]},
        }},
    }

    # v0.11: se art/blockbench/zefira.bbmodel + manifest existirem, Blockbench
    # e' dono de geo/textura/idle/move (ver anim_lib.bb_manifest / art/blockbench/
    # README.md) -- o geo/atlas acima ainda e' CONSTRUIDO em memoria (custo de
    # CPU, sem efeito; mantem geo.cube_count pro print), mas NAO escrevemos
    # geometry/texture/idle/move aqui: bb_import.py (roda logo depois no
    # build.sh) escreve esses arquivos a partir do .bbmodel. "look" e "attack"
    # dependem de query.target_x/y_rotation e variable.attack_time (avaliados
    # pelo motor a cada frame) -- um clipe de keyframes fixos do Blockbench NAO
    # reproduz isso, entao continuam escritos a mao aqui, só que num arquivo
    # separado (zefira_procedural.animation.json) pra nao colidir com o que
    # bb_import.py escreve em zefira.animation.json (convencao de arquivos
    # disjuntos do README).
    bb = anim_lib.bb_manifest("zefira")
    if bb is not None:
        bb_anim_ids = {short: f"animation.fendas.zefira.{short}" for short in bb["animations"]}
        geo_ident = bb.get("geometry_identifier", geo.ident)
        tex = bb.get("textures", {"color": "zefira"})
        has_glow = bool(tex.get("glow"))

        w(RP / "animations" / "zefira_procedural.animation.json", {
            "format_version": "1.8.0",
            "animations": {
                "animation.fendas.zefira.look": anims["look"],
                "animation.fendas.zefira.attack": anims["attack"],
            },
        })

        all_anim_ids = dict(bb_anim_ids)
        all_anim_ids["look"] = "animation.fendas.zefira.look"
        all_anim_ids["attack"] = "animation.fendas.zefira.attack"
        animate_list = ["idle", "move", "look", "attack"]  # EXATAMENTE como antes (contrato com a IA/BP)

        textures = {"default": f"textures/entity/{tex.get('color', 'zefira')}"}
        render_controllers = ["controller.render.default"]
        materials = {"default": "entity_alphatest"}
        if has_glow:
            textures["glow"] = f"textures/entity/{tex['glow']}"
            render_controllers = ["controller.render.zefira_base", "controller.render.zefira_glow"]
            materials = {"default": "entity_alphatest", "glow": "entity_emissive_alpha"}
            w(RP / "render_controllers" / "zefira.rc.json", {
                "format_version": "1.10.0",
                "render_controllers": {
                    "controller.render.zefira_base": {
                        "geometry": "Geometry.default", "materials": [{"*": "Material.default"}],
                        "textures": ["Texture.default"],
                    },
                    "controller.render.zefira_glow": {
                        "geometry": "Geometry.default", "materials": [{"*": "Material.glow"}],
                        "textures": ["Texture.glow"],
                    },
                },
            })

        w(RP / "entity" / "zefira.entity.json", {
            "format_version": "1.10.0",
            "minecraft:client_entity": {
                "description": {
                    "identifier": "fendas:zefira",
                    "materials": materials,
                    "textures": textures,
                    "geometry": {"default": geo_ident},
                    "animations": all_anim_ids,
                    "scripts": {"scale": "1.7", "animate": animate_list},
                    "render_controllers": render_controllers,
                    "spawn_egg": {"base_color": "#cfe8ff", "overlay_color": "#2b4a7a"},
                },
            },
        })
        print(f"zefira: {geo.cube_count} cubos (Blockbench e' dono de geo/textura/idle/move; so RP)")
    else:
        write_rp("zefira", geo, atlas, anims, [("idle", "idle"), ("move", "move"), ("look", "look"), ("attack", "attack")],
                 scale="1.7", spawn_egg=("#cfe8ff", "#2b4a7a"))
        print(f"zefira: {geo.cube_count} cubos (sem BP, so RP)")
    return geo.cube_count


if __name__ == "__main__":
    write_loot_empty()
    counts = {}
    counts["gaivoto"] = build_gaivoto()
    counts["brisante"] = build_brisante()
    counts["sentinela"] = build_sentinela()
    counts["andarilho"] = build_andarilho()
    counts["arqueiro_partido"] = build_arqueiro()
    counts["guardiao_ruinas"] = build_guardiao()
    counts["zefira"] = build_zefira()
    print("OK", counts)
